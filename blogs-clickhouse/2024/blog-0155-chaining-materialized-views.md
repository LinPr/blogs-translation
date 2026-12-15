# 在 ClickHouse 中串联 Materialized View

> 原文标题：Chaining Materialized Views in ClickHouse
> 原文链接：https://clickhouse.com/blog/chaining-materialized-views
> 发布日期：2024-04-16

---

## 核心要点

- ClickHouse 的 Materialized View 本质是「源表写入一批行时触发的查询」，它处理这批行并可能变换数据后写入目标表。
- 串联的核心思路：不要让两个 MV 都从 Kafka 引擎表读，而是让第二个 MV 从**已经落地的明细表**读，减少重复解析与重复摄入。
- 用 `AggregateFunction(uniq, String)` 和 `AggregateFunction(sum, UInt32)` 存中间态，配合 `-State` / `-Merge` / `-MergeState` 三组组合器做增量聚合。
- 从 `byMinute` 再聚合到 `byTenMinutes` 时，必须用 `-MergeState` 而不是 `-Merge`：前者返回聚合状态（可继续存进 `AggregatingMergeTree`），后者返回最终值。
- 新加的一环**只处理新数据**，历史数据需要一条 `INSERT INTO ... SELECT` 手工回填，回填时同样用 `-MergeState`。
- 实测结果：每分钟约 2000 次更新、1300 个页面、400 个用户；60 次 1 分钟桶聚合成 10 分钟桶后，查询结果与直接查 `byMinute` 完全一致。

## 导读

这篇文章回答一个很具体的工程问题：当你需要同时保留原始明细和聚合结果时，应该让两个 Materialized View 各自去读 Kafka，还是让它们串成一条链？作者用 Wikimedia 的 recent changes 流做完整演示——建 Kafka 引擎表、建明细表、建 `byMinute` 聚合表，再把 `byTenMinutes` 接到 `byMinute` 后面。关键是 `-State` → `-MergeState` → `-Merge` 这套组合器的职责划分，以及新链路上的历史数据回填。读完可以直接照搬这套模式：一条链只从 Kafka 读一次，后续每一跳都在上一跳的聚合结果上继续压缩。

---

ClickHouse 中的 [Materialized View](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)是一类查询：每当一批行到达源表时就会被触发。它们会处理这些行，可能对数据做变换，然后写入目标表。

下图给出了这一机制的高层视图：

![mv-chain-1.png](https://clickhouse.com/uploads/mv_chain_1_38edba9eb7.png)

过去几周我一直在学习[聚合状态（aggregation states）](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states)。我做了一个小 demo，让两个 Materialized View 从同一张 Kafka 引擎表读取：一个存原始事件数据，另一个存聚合状态。

我把这个例子拿给 [Tom](https://www.linkedin.com/in/schreibertom1/) 看，他建议与其让两个 Materialized View 都从 Kafka 引擎表读，不如把它们**串联**起来。下图就是他的想法：

![mv-chain-2.png](https://clickhouse.com/uploads/mv_chain_2_0bb3236041.png)

换句话说，与其让聚合状态的那个 Materialized View 从 Kafka 引擎表读，不如让它从已经从 Kafka 抽出来的原始事件里读。

本文余下部分，我们会走一遍串联 Materialized View 的实操例子。

我们使用 [Wiki 最近更改流（recent changes feed）](https://stream.wikimedia.org/v2/stream/recentchange)，它提供了一串事件，代表对各类 Wikimedia 资产所做的更改。数据以 Server Side Events 形式提供，下面是一条示例消息中 `data` 属性的内容：

```json
{
  "$schema": "/mediawiki/recentchange/1.0.0",
  "meta": {
    "uri": "https://en.wiktionary.org/wiki/MP3%E6%92%AD%E6%94%BE%E5%99%A8",
    "request_id": "ccbbbe2c-6e1b-4bb7-99cb-317b64cbd5dc",
    "id": "41c73232-5922-4484-82f3-34d45f22ee7a",
    "dt": "2024-03-26T09:13:09Z",
    "domain": "en.wiktionary.org",
    "stream": "mediawiki.recentchange",
    "topic": "eqiad.mediawiki.recentchange",
    "partition": 0,
    "offset": 4974797626
  },
  "id": 117636935,
  "type": "edit",
  "namespace": 0,
  "title": "MP3播放器",
  "title_url": "https://en.wiktionary.org/wiki/MP3%E6%92%AD%E6%94%BE%E5%99%A8",
  "comment": "clean up some labels; add missing space after *; {{zh-noun}} -> {{head|zh|noun}}, {{zh-hanzi}} -> {{head|zh|hanzi}} per [[WT:RFDO#All templates in Category:Chinese headword-line templates except Template:zh-noun]], [[WT:RFDO#Template:zh-noun]]; fix some lang codes (manually assisted)",
  "timestamp": 1711444389,
  "user": "WingerBot",
  "bot": true,
  "notify_url": "https://en.wiktionary.org/w/index.php?diff=78597416&oldid=50133194&rcid=117636935",
  "minor": true,
  "patrolled": true,
  "length": {
    "old": 229,
    "new": 234
  },
  "revision": {
    "old": 50133194,
    "new": 78597416
  },
  "server_url": "https://en.wiktionary.org",
  "server_name": "en.wiktionary.org",
  "server_script_path": "/w",
  "wiki": "enwiktionary",
  "parsedcomment": "clean up some labels; add missing space after *; {{zh-noun}} -&gt; {{head|zh|noun}}, {{zh-hanzi}} -&gt; {{head|zh|hanzi}} per <a href=\"/wiki/Wiktionary:RFDO#All_templates_in_Category:Chinese_headword-line_templates_except_Template:zh-noun\" class=\"mw-redirect\" title=\"Wiktionary:RFDO\">WT:RFDO#All templates in Category:Chinese headword-line templates except Template:zh-noun</a>, <a href=\"/wiki/Wiktionary:RFDO#Template:zh-noun\" class=\"mw-redirect\" title=\"Wiktionary:RFDO\">WT:RFDO#Template:zh-noun</a>; fix some lang codes (manually assisted)"
}
```

设想我们要构建一个看板来追踪正在发生的更改。我们对单条更改不感兴趣，而是想按分钟统计：去重后的改动用户数、去重后的被改页面数，以及更改总数。

我们先创建并使用 `wiki` 数据库：

```sql
CREATE DATABASE wiki;
```

```sql
USE wiki;
```

## 创建 Kafka 表引擎

接下来创建一个名为 `wikiQueue` 的表，从 Kafka 消费消息。broker 在本地运行，端口 9092，topic 名为 `wiki_events`。

> 注意：如果你使用的是 ClickHouse Cloud，则需要改用 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 来处理来自 Kafka 的数据摄入。

```sql
CREATE TABLE wikiQueue(
    id UInt32,
    type String,
    title String,
    title_url String,
    comment String,
    timestamp UInt64,
    user String,
    bot Boolean,
    server_url String,
    server_name String,
    wiki String,
    meta Tuple(uri String, id String, stream String, topic String, domain String)
)
ENGINE = Kafka(
  'localhost:9092',
  'wiki_events',
  'consumer-group-wiki',
  'JSONEachRow'
);
```

`rawEvents` 表存放 `dateTime`、`title_url`、`topic` 和 `user`。

```sql
CREATE TABLE rawEvents (
    dateTime DateTime64(3, 'UTC'),
    title_url String,
    topic String,
    user String
)
ENGINE = MergeTree
ORDER BY dateTime;
```

然后我们写下面这个 Materialized View 把数据写进 `rawEvents`：

```sql
CREATE MATERIALIZED VIEW rawEvents_mv TO rawEvents AS
SELECT toDateTime(timestamp) AS dateTime,
       title_url,
       tupleElement(meta, 'topic') AS topic,
       user
FROM wikiQueue
WHERE title_url <> '';
```

我们用 `toDateTime` 函数把 epoch 秒的时间戳转成 DateTime 对象，用 `tupleElement` 函数从 `meta` 对象中取出 `topic` 属性。

## 存储聚合状态

接下来创建一张表来存储聚合状态，以实现[增量聚合](https://www.youtube.com/watch?v=QDAJTKZT8y4)。

聚合状态存放在类型为 `AggregateFunction(<aggregationType>, <dataType>)` 的列里。

要对 `String` 值做去重计数——追踪唯一用户和唯一页面需要这么做——我们使用 `AggregateFunction(uniq, String)` 类型。要做累计求和——统计总更新数需要——我们使用 `AggregateFunction(sum, UInt32)` 类型。`UInt32` 的最大值是 `4294967295`，远超我们一分钟内收到的更新数。

我们把这张表叫作 `byMinute`，定义如下：

```sql
CREATE TABLE byMinute
(
    dateTime DateTime64(3, 'UTC') NOT NULL,
    users AggregateFunction(uniq, String),
    pages AggregateFunction(uniq, String),
    updates AggregateFunction(sum, UInt32)
)
ENGINE = AggregatingMergeTree()
ORDER BY dateTime;
```

填充这张表的 Materialized View 会从 `rawEvents` 读取，并使用 `-State` 组合器来提取中间状态。users 和 pages 用 `uniqState`，updates 用 `sumState`。

```sql
CREATE MATERIALIZED VIEW byMinute_mv TO byMinute AS
SELECT toStartOfMinute(dateTime) AS dateTime,
       uniqState(user) as users,
       uniqState(title_url) as pages,
       sumState(toUInt32(1)) AS updates
FROM rawEvents
GROUP BY dateTime;
```

下图展示了我们目前创建的 Materialized View 与表组成的链条：

![mv-chain-3.png](https://clickhouse.com/uploads/mv_chain_3_9e1060bbc4.png)

目前还没有数据流入 Kafka，所以这张表不会有数据。我们用下面的命令来解决。

```bash
curl -N https://stream.wikimedia.org/v2/stream/recentchange  |
awk '/^data: /{gsub(/^data: /, ""); print}' |
jq -cr --arg sep ø '[.meta.id, tostring] | join($sep)' |
kcat -P -b localhost:9092 -t wiki_events -Kø
```

这条命令从最近更改流中取出 `data` 属性，用 jq 构造 `key:value` 对，再通过 kcat 灌进 Kafka。

让它跑上一会儿，然后我们就可以写查询看看正在发生多少更改：

```sql
SELECT
    dateTime AS dateTime,
    uniqMerge(users) AS users,
    uniqMerge(pages) AS pages,
    sumMerge(updates) AS updates
FROM byMinute
GROUP BY dateTime
ORDER BY dateTime DESC
LIMIT 10;
```

```text
    ┌────────────────dateTime─┬─users─┬─pages─┬─updates─┐
 1. │ 2024-03-26 15:53:00.000 │   248 │   755 │    1002 │
 2. │ 2024-03-26 15:52:00.000 │   429 │  1481 │    2164 │
 3. │ 2024-03-26 15:51:00.000 │   406 │  1417 │    2159 │
 4. │ 2024-03-26 15:50:00.000 │   392 │  1240 │    1843 │
 5. │ 2024-03-26 15:49:00.000 │   418 │  1346 │    1910 │
 6. │ 2024-03-26 15:48:00.000 │   422 │  1388 │    1867 │
 7. │ 2024-03-26 15:47:00.000 │   423 │  1449 │    2015 │
 8. │ 2024-03-26 15:46:00.000 │   409 │  1420 │    1933 │
 9. │ 2024-03-26 15:45:00.000 │   402 │  1348 │    1824 │
10. │ 2024-03-26 15:44:00.000 │   432 │  1642 │    2142 │
    └─────────────────────────┴───────┴───────┴─────────┘
```

看起来一切正常。

## 往链条上再加一个 MV

跑了一段时间后，我们决定：如果能按 10 分钟而不是仅按 1 分钟分桶聚合和切分数据，会更有用。可以对 `byMinute` 表写下面这个查询：

```sql
SELECT
    toStartOfTenMinutes(dateTime) AS dateTime,
    uniqMerge(users) AS users,
    uniqMerge(pages) AS pages,
    sumMerge(updates) AS updates
FROM byMinute
GROUP BY dateTime
ORDER BY dateTime DESC
LIMIT 10;
```

这会返回类似下面的结果，`dateTime` 列的取值现在以 10 分钟为步长。

```
    ┌────────────dateTime─┬─users─┬─pages─┬─updates─┐
 1. │ 2024-03-26 15:50:00 │   977 │  4432 │    7168 │
 2. │ 2024-03-26 15:40:00 │  1970 │ 12372 │   20555 │
 3. │ 2024-03-26 15:30:00 │  1998 │ 11673 │   20043 │
 4. │ 2024-03-26 15:20:00 │  1981 │ 12051 │   20026 │
 5. │ 2024-03-26 15:10:00 │  1996 │ 11793 │   19392 │
 6. │ 2024-03-26 15:00:00 │  2092 │ 12778 │   20649 │
 7. │ 2024-03-26 14:50:00 │  2062 │ 12893 │   20465 │
 8. │ 2024-03-26 14:40:00 │  2028 │ 12798 │   20873 │
 9. │ 2024-03-26 14:30:00 │  2020 │ 12169 │   20364 │
10. │ 2024-03-26 14:20:00 │  2077 │ 11929 │   19797 │
    └─────────────────────┴───────┴───────┴─────────┘
```

在我们处理的小数据量下这没问题，但数据量变大时，我们可能希望另有一张表按 10 分钟区间存数据。创建这张表：

```sql
CREATE TABLE byTenMinutes
(
    dateTime DateTime64(3, 'UTC') NOT NULL,
    users AggregateFunction(uniq, String),
    pages AggregateFunction(uniq, String),
    updates AggregateFunction(sum, UInt32)
)
ENGINE = AggregatingMergeTree()
ORDER BY dateTime;
```

接着创建一个 Materialized View 来填充这张表。这个 Materialized View 会查询 `byMinute` 表，用的查询与上面计算 10 分钟桶的那个类似。唯一的改动是：我们不用 `-Merge` 组合器，而要改用 `-MergeState` 组合器，从而返回对 `byMinute` 数据聚合后的**聚合状态**，而不是最终结果。

理论上我们能省下一些计算时间，因为 `byMinute` 这个 MV 已经把数据按 1 分钟桶聚合过了。现在不再是拿原始的按秒粒度数据从头聚合到 10 分钟桶，而是复用已有的 1 分钟桶。

这个 Materialized View 如下：

```sql
CREATE MATERIALIZED VIEW byTenMinutes_mv TO byTenMinutes AS
SELECT toStartOfMinute(dateTime) AS dateTime,
       uniqMergeState(users) as users,
       uniqMergeState(pages) as pages,
       sumMergeState(updates) AS updates
FROM byMinute
GROUP BY dateTime;
```

> 💡 **译注**：原文这一段的 `SELECT` 用的是 `toStartOfMinute(dateTime)`，而后面回填用的 `INSERT` 用的是 `toStartOfTenMinutes(dateTime)`。因为这里的目标是 10 分钟桶，实际部署时应写 `toStartOfTenMinutes`——否则写进 `byTenMinutes` 的仍是 1 分钟粒度的行，只是表名叫「十分钟」。之所以强调这点，是因为 MV 的错误不会报错：它只会安静地把细粒度数据写进粗粒度表，等到查询结果对不上时才发现。

下图展示了我们此时创建出的 Materialized View 链条：

![mv-chain-4.png](https://clickhouse.com/uploads/mv_chain_4_ce03e98bd7.png)

如果我们查询 `byTenMinutes` 表，它还没有任何数据；等它开始有数据后，也只会接收新摄入到 `byMinute` 表的数据。但并非无路可走——我们仍然可以写一条查询来回填旧数据：

```sql
INSERT INTO byTenMinutes
SELECT toStartOfTenMinutes(dateTime),
       uniqMergeState(users) AS users, uniqMergeState(pages) AS pages,
       sumMergeState(updates) AS updates
FROM byMinute
GROUP BY dateTime;
```

然后我们就可以对 `byTenMinutes` 写下面这个查询，返回按 10 分钟桶分组的数据：

```sql
SELECT
    dateTime AS dateTime,
    uniqMerge(users) AS users,
    uniqMerge(pages) AS pages,
    sumMerge(updates) AS updates
FROM byTenMinutes
GROUP BY dateTime
ORDER BY dateTime DESC
LIMIT 10;
```

我们会得到与查询 `byMinute` 表时相同的结果：

```
    ┌────────────dateTime─┬─users─┬─pages─┬─updates─┐
 1. │ 2024-03-26 15:50:00 │   977 │  4432 │    7168 │
 2. │ 2024-03-26 15:40:00 │  1970 │ 12372 │   20555 │
 3. │ 2024-03-26 15:30:00 │  1998 │ 11673 │   20043 │
 4. │ 2024-03-26 15:20:00 │  1981 │ 12051 │   20026 │
 5. │ 2024-03-26 15:10:00 │  1996 │ 11793 │   19392 │
 6. │ 2024-03-26 15:00:00 │  2092 │ 12778 │   20649 │
 7. │ 2024-03-26 14:50:00 │  2062 │ 12893 │   20465 │
 8. │ 2024-03-26 14:40:00 │  2028 │ 12798 │   20873 │
 9. │ 2024-03-26 14:30:00 │  2020 │ 12169 │   20364 │
10. │ 2024-03-26 14:20:00 │  2077 │ 11929 │   19797 │
    └─────────────────────┴───────┴───────┴─────────┘
```

{{< figure src="/images/posts/clickhouse/blog-0155-chaining-materialized-views/01-flow.svg" caption="串联后的完整链路：Kafka 引擎表只被第一个 MV 读一次，随后每一跳都从上一跳落地的表继续读取，聚合状态逐级压缩。" >}}

---

## 总结

- **串联的本质是「只从 Kafka 读一次」**。让两个 MV 都读 Kafka 引擎表意味着消息被解析两遍、行被重复摄入两次；改成链式后，第二个 MV 读的是已落地的明细表，代价更低且语义更清晰。
- **三组组合器各有分工**：`-State` 产出聚合中间态（写入 `AggregatingMergeTree`）；`-Merge` 把中间态合并成最终值（读的时候用）；`-MergeState` 合并中间态但**仍返回中间态**（链式下一跳写入时用）。
- 三条容易踩的坑：`byTenMinutes_mv` 里 `toStartOfMinute` 少打了一个 `Ten`（原文如此，按 10 分钟取桶时应为 `toStartOfTenMinutes`）；MV 只处理新建之后到达的数据，历史必须手工 `INSERT ... SELECT` 回填；聚合状态列不能直接 `SELECT`，必须套对应的 `-Merge` 函数才能看到可读结果。
- 链式结构节省的是**计算**而不是存储：`byMinute` 依然完整保留，`byTenMinutes` 只是在其上再压一层，两者可以并存、可以各自设 TTL。
- 适用边界：链式适合「逐级降采样」的场景（秒 → 分 → 时 → 天）。如果下游不是同一聚合的粗粒度版本，而是不同的维度组合，链式反而会限制你——那种情况应该从明细表并行分叉出多个 MV。
