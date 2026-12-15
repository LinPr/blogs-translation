# ClickHouse 26.4 发布：LIKE 走倒排索引、JSONAllValues、COUNT DISTINCT 大幅提速

> 原文标题：ClickHouse Release 26.4
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-04
> 发布日期：2026-07-24
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.4 包含 **39** 个新功能、**45** 项性能优化、**238** 个 bug 修复。
- SQL 兼容性继续补齐：`VALUES` 可作为表表达式使用并**支持列别名**、`EXTRACT` 支持 PostgreSQL 风格单位（`EPOCH`/`DOW`/`ISODOW`/`WEEK`/`MILLENNIUM` 等）、新增标准写法 `SET TIME ZONE`。
- **`LIKE`/`ILIKE` 用上了文本索引**：当 pattern 形如 `%<无空格的字母数字>%` 且分词器是 `splitByNonAlpha` 时，ClickHouse 改为扫描倒排索引字典，HackerNews 数据集上从 624 ms 降到 208 ms（约 3 倍），扫描的 granule 少 1000 多个。
- `uniqExact`（即 `COUNT(DISTINCT ...)`）在高核机器上合并阶段去掉了冗余线程与 `O(N × threads)` 的线程池初始化，实测在 **288 核机器上快 3–15 倍**，但在 12 核笔记本上**没有任何提升**。
- 新增 `JSONAllValues` 函数，把 JSON 列的所有叶子值返回成 `Array(String)`，可在其上建文本索引；StatsBomb 数据集上过滤 `json.player.name` 的扫描数据量降到约 1/5。
- `EXPLAIN PLAN pretty=1` 现在以人类可读形式打印表达式，并给 JOIN 标注估算行数与局部性。

## 导读

26.4 有两条主线。一条是「让 ClickHouse 说得更标准 SQL」——`VALUES` 能当表用、能起列名，`EXTRACT` 认 PostgreSQL 的单位名，时区也有标准写法了，这些改动对从 PostgreSQL 迁移过来的团队最直接。另一条是「让已有的索引结构被更多查询形态用上」：`LIKE` 终于能走倒排索引，`JSONAllValues` 让 JSON 子列的过滤也能搭上文本索引。读完之后你应该能判断：哪些查询在 26.4 上会自动变快、`COUNT DISTINCT` 的提速什么时候跟你无关，以及 JSON 上建索引的正确姿势。

---

又过了一个月，又到了发布新版本的时候！

ClickHouse 26.4 版本包含 39 个新功能 🌷、45 项性能优化 🐇、238 个 bug 修复 🐝。

本次发布见证更多功能变得 SQL 兼容、更快的 COUNT DISTINCT、更漂亮的 EXPLAIN，以及更多内容！

## 新贡献者

特别欢迎 26.4 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Alexander Kuleshov, Alsu, Anton Frost, Aruj Bansal, Asya, ClickGap AI Bot, Denys Melnyk, Diego Gomes Tome, Dustin Healy, Evgeny Kuzin, Farid Adam, Francisco Garcia Florez, Gagan Dhakrey, Gleb Popov, Groene AI, Ivan Mantova, Jaap Elst, Jack Knudson, James Cunningham, JingYanchao, K, Kc Balusu, Matheus Nerone, Michael Russell, MukundaKatta, Nikita Semenov, Pavel Kravtsov, Peng, RenzoMXD, Sergey Veletskiy, Takumi Hara, Timothy Kurniawan, Wenyu Chen, XiaoBinMu, Yuri Fedoseev, ashrithb, asyablue22, dwagner-decix, egor romanov, groeneai, liuguangliang, manerone, nerve-bot, simonhammes, sourcelliu, xiaobin*

提示：如果你好奇我们是怎么生成这份名单的……[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=9lSVy7k2EoI)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.4/)。

## SQL 兼容性：VALUES 作为表表达式、EXTRACT、SET TIME ZONE

26.4 版本有更多功能变得[与标准 SQL 语法兼容](https://presentations.clickhouse.com/2026-release-26.4/?full#16)。我们这里只看其中几个，更多的可以去看[演讲幻灯片](https://presentations.clickhouse.com/2026-release-26.4/?full#16)。

> 功能演示视频：[YouTube](https://www.youtube.com/watch?v=VE2DHww-Z_k)

### VALUES 作为表表达式

#### 由 Desel72 贡献

先说 `VALUES`。在这个版本之前，你只能这样调用它：

```sql
SELECT *
FROM VALUES((1, 'a'), (2, 'b'), (3, 'c'));
```

```shell
   ┌─c1─┬─c2─┐
1. │  1 │ a  │
2. │  2 │ b  │
3. │  3 │ c  │
   └────┴────┘
```

而现在，我们也可以把它当作表表达式来调用，如下所示：

```sql
SELECT *
FROM (VALUES (1, 'a'), (2, 'b'), (3, 'c'));
```

```shell
   ┌─c1─┬─c2─┐
1. │  1 │ a  │
2. │  2 │ b  │
3. │  3 │ c  │
   └────┴────┘
```

现在还可以给列起别名，这在 join 查询中使用 `VALUES` 时很有用。比如，不必写成下面这样：

```sql
SELECT
    c.c2,
    o.c2
FROM VALUES((1, 'Alice'), (2, 'Bob')) AS c
INNER JOIN VALUES((1, 250), (2, 100), (1, 75)) AS o
ON c.c1 = o.c1;
```

```shell
   ┌─c2────┬─o.c2─┐
1. │ Alice │  250 │
2. │ Alice │   75 │
3. │ Bob   │  100 │
   └───────┴──────┘
```

我们可以给列起名字，让查询更容易理解：

```sql
SELECT c.name, o.amount
  FROM (VALUES (1, 'Alice'), (2, 'Bob')) AS c(id, name)
  JOIN (VALUES (1, 250), (2, 100), (1, 75)) AS o(customer_id, amount)
  ON c.id = o.customer_id;
```

```shell
   ┌─name──┬─amount─┐
1. │ Alice │    250 │
2. │ Alice │     75 │
3. │ Bob   │    100 │
   └───────┴────────┘
```

### EXTRACT

#### 由 Alexey Milovidov 贡献

`EXTRACT` 操作符（处理日期时使用）现在支持 PostgreSQL 风格的单位，如下面这条查询所示：

```sql
SELECT
  EXTRACT(EPOCH      FROM now())   AS epoch,
  EXTRACT(DOW        FROM today()) AS dayOfWeek,
  EXTRACT(DOY        FROM today()) AS dayOfYear,
  EXTRACT(ISODOW     FROM today()) AS isoDOW,
  EXTRACT(ISOYEAR    FROM today()) AS isoYear,
  EXTRACT(WEEK       FROM today()) AS isoWeek,
  EXTRACT(CENTURY    FROM today()) AS century,
  EXTRACT(DECADE     FROM today()) AS decade,
  EXTRACT(MILLENNIUM FROM today()) AS millennium;
```

```shell
Row 1:
──────
epoch:      1777992683
dayOfWeek:  2
dayOfYear:  125
isoDOW:     2
isoYear:    2026
isoWeek:    19
century:    21
decade:     202
millennium: 3
```

### SET TIME ZONE

#### 由 phulv94 贡献

还有一个设置时区的 SQL 标准别名。先看一下我当前的时区：

```sql
SELECT timezone(), formatDateTime(now(), '%Y-%m-%d %H:%M:%S %z');
```

```shell
   ┌─timezone()────┬─formatDateTim⋯H:%M:%S %z')─┐
1. │ Europe/London │ 2026-05-05 15:May:47 +0100 │
   └───────────────┴────────────────────────────┘
```

现在把它改成阿姆斯特丹：

```sql
SET TIME ZONE 'Europe/Amsterdam';
```

再跑一遍上面的查询：

```shell
   ┌─timezone()───────┬─formatDateTim⋯H:%M:%S %z')─┐
1. │ Europe/Amsterdam │ 2026-05-05 16:May:59 +0200 │
   └──────────────────┴────────────────────────────┘
```

### 其他兼容性改进

还不止这些——现在还支持 [NATURAL JOIN](https://presentations.clickhouse.com/2026-release-26.4/?full#17)，[OVERLAY](https://presentations.clickhouse.com/2026-release-26.4/?full#18) 做到了可直接替换的兼容，支持[复合 INTERVAL 字面量](https://presentations.clickhouse.com/2026-release-26.4/?full#22)，以及更多！

> 💡 **译注**：为什么这些「语法糖」在 ClickHouse 里值得专门做一轮？因为迁移成本的大头不在性能，而在 SQL 方言。从 PostgreSQL 或标准 BI 工具切过来的团队，往往卡在 `VALUES` 不能当 FROM 的子查询、`EXTRACT(DOW FROM x)` 报未知单位这类地方——改写虽然只是几行，但当它散落在成百上千条仪表盘查询里时，就成了拦路虎。补齐这些写法后，同一条 SQL 可以在两套系统上跑通，A/B 对拍才可行。

## LIKE 使用文本索引

### 由 Elmi Ahmadov 贡献

从 ClickHouse 25.4 起，当 `LIKE`/`ILIKE` 的查询 pattern 是 `%<不含空格的字母数字字符>%`，且文本索引分词器为 `splitByNonAlpha` 时，ClickHouse 会用[倒排索引](https://clickhouse.com/blog/clickhouse-full-text-search-object-storage)来加速这些查询。做法是扫描倒排索引字典，而不是做全表扫描来查找匹配的 pattern。

我们来看看这在常用的 HackerNews 数据集上如何工作。先用 [clickhousectl](https://clickhouse.com/blog/getting-started-clickhousectl) 在本机跑起 ClickHouse 26.4：

```bash
chctl local install 26.4
```

然后启动它：

```bash
chctl local server start --version 26.4
```

再用 ClickHouse client 连上去：

```bash
chctl local client --name default -mn
```

接下来创建 HackerNews 表：

```sql
CREATE TABLE hackernews
(
    `id` Int64,
    `deleted` Int64,
    `type` String,
    `by` String,
    `time` DateTime64(9),
    `text` String,
    `dead` Int64,
    `parent` Int64,
    `poll` Int64,
    `kids` Array(Int64),
    `url` String,
    `score` Int64,
    `title` String,
    `parts` Array(Int64),
    `descendants` Int64
)
ORDER BY time;
```

然后插入数据：

```sql
INSERT INTO hackernews
SELECT *
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz', 'CSVWithNames')
```

接着用 `splitByNonAlpha` 分词器给 `text` 列加一个文本索引：

```sql
ALTER TABLE hackernews
ADD INDEX text_tokens_idx text
TYPE text(tokenizer='splitByNonAlpha')
GRANULARITY 1;
```

并把这个索引物化：

```sql
ALTER TABLE hackernews
(MATERIALIZE INDEX text_tokens_idx)
SETTINGS mutations_sync = 1;
```

这个优化在 26.4 中已经启用，但可以用 `use_text_index_like_evaluation_by_dictionary_scan` 设置控制。下面这条查询统计有多少 Hacker News 帖子提到了 Kubernetes：

```sql
SELECT count()
FROM hackernews
WHERE text LIKE '%Kubernetes%'
SETTINGS use_text_index_like_evaluation_by_dictionary_scan=0;
```

```shell
   ┌─count()─┐
1. │   20070 │
   └─────────┘

1 row in set. Elapsed: 0.832 sec. Processed 18.25 million rows, 6.29 GB (21.93 million rows/s., 7.56 GB/s.)
Peak memory usage: 88.18 MiB.

1 row in set. Elapsed: 0.624 sec. Processed 18.25 million rows, 6.29 GB (29.23 million rows/s., 10.08 GB/s.)
Peak memory usage: 87.93 MiB.

1 row in set. Elapsed: 0.638 sec. Processed 18.25 million rows, 6.29 GB (28.60 million rows/s., 9.86 GB/s.)
Peak memory usage: 86.01 MiB.
```

现在打开这个优化：

```sql
SELECT count()
FROM hackernews
WHERE text LIKE '%Kubernetes%'
SETTINGS use_text_index_like_evaluation_by_dictionary_scan=1;
```

```shell
   ┌─count()─┐
1. │   20070 │
   └─────────┘

1 row in set. Elapsed: 0.208 sec. Processed 18.25 million rows, 18.25 MB (87.53 million rows/s., 87.53 MB/s.)
Peak memory usage: 2.07 MiB.

1 row in set. Elapsed: 0.225 sec. Processed 18.25 million rows, 18.25 MB (80.98 million rows/s., 80.98 MB/s.)
Peak memory usage: 2.07 MiB.

1 row in set. Elapsed: 0.234 sec. Processed 18.25 million rows, 18.25 MB (77.83 million rows/s., 77.83 MB/s.)
Peak memory usage: 2.07 MiB.
```

处理的行数相同，但使用优化的查询最好成绩是 208 毫秒，对比 624 毫秒，快了 3 倍多一点。

如果再比较查询计划，可以看到用上优化的那条查询少扫了 1000 多个 granule。

不使用倒排索引：

```shell
    ┌─explain─────────────────────────────────────────────────────────┐
 1. │ Output: count()                                                 │
 2. │                                                                 │
 3. │ Aggregating                                                     │
 4. │ └──Filter ((WHERE + Change column names to column identifiers)) │
 5. │    └──ReadFromMergeTree (default.hackernews)                    │
 6. │          Indexes:                                               │
 7. │            PrimaryKey                                           │
 8. │              Condition: true                                    │
 9. │              Parts: 6/6                                         │
10. │              Granules: 3533/3533                                │
11. │            Skip                                                 │
12. │              Name: text_tokens_idx                              │
13. │              Description: text GRANULARITY 100000000            │
14. │              Condition: (mode: All; tokens: [])                 │
15. │              Parts: 6/6                                         │
16. │              Granules: 3533/3533                                │
17. │            Ranges: 6                                            │
    └─────────────────────────────────────────────────────────────────┘
```

使用倒排索引：

```shell
    ┌─explain──────────────────────────────────────────────┐
 1. │ Output: count()                                      │
 2. │                                                      │
 3. │ Aggregating                                          │
 4. │ └──Filter                                            │
 5. │    └──ReadFromMergeTree (default.hackernews)         │
 6. │          Indexes:                                    │
 7. │            PrimaryKey                                │
 8. │              Condition: true                         │
 9. │              Parts: 6/6                              │
10. │              Granules: 3533/3533                     │
11. │            Skip                                      │
12. │              Name: text_tokens_idx                   │
13. │              Description: text GRANULARITY 100000000 │
14. │              Condition: (mode: All; tokens: [])      │
15. │              Parts: 6/6                              │
16. │              Granules: 2247/3533                     │
17. │            Ranges: 190                               │
    └──────────────────────────────────────────────────────┘
```

## 更快的 COUNT DISTINCT

### 由 Jiebin Sun 贡献

在高核数机器上，`uniqExact`（`COUNT(DISTINCT ...)` 背后的实现）有两处改进：

- ClickHouse 在合并阶段不再启动多余线程。`uniqExact` 使用带 256 个桶的两级哈希表，但此前无论需要多少，ClickHouse 都会启动最多 `max_threads` 个线程，其中很多无事可做、随即退出。
- 合并 N 个中间哈希表（每个聚合线程一个）时，线程池被初始化了 N 次，导致总共 `O(N × threads)` 次线程创建和严重的锁竞争。现在这 N 个哈希表在一次遍历中合并——每个线程一次性在所有哈希表上处理同一个桶，把线程池初始化次数从 `O(N)` 降到 `O(1)`。

在我们的一些基准测试中，288 核机器上看到了 3 到 15 倍的加速。

不过，这很大程度上是给多核机器准备的优化——我在 Mac M2 Max（12 核）上用 HackerNews 数据集试了一下，完全没有看到提升！

{{< figure src="/images/posts/clickhouse/blog-0347-clickhouse-release-26-04/01-flow.svg" caption="合并中间哈希表的两种方式：旧路径每个线程只处理一张表、线程池要初始化 N 次；新路径全线程池在一轮里跨表处理同一个桶，初始化降到 1 次。" >}}

## 更漂亮的 EXPLAIN

### 由 Kirill Kopnev 贡献

`EXPLAIN PLAN pretty=1` 现在会以人类可读的形式打印表达式，显示顶层输出列和每一步的输出列，并给 JOIN 标注估算行数和局部性。

我们用一个查询看看它是怎么工作的：

```sql
EXPLAIN pretty = 1
SELECT by, count()
FROM hackernews
WHERE (text LIKE '%OpenAI%') AND (text LIKE '%Google%')
GROUP BY ALL
ORDER BY count() DESC, by
LIMIT 10;
```

26.3

```shell
   ┌─explain────────────────────────────────────────────────────────────────────────────┐
1. │ Expression (Project names)                                                         │
2. │ └──Limit (preliminary LIMIT)                                                       │
3. │    └──Sorting (Sorting for ORDER BY)                                               │
4. │       └──Expression ((Before ORDER BY + Projection))                               │
5. │          └──Aggregating                                                            │
6. │             └──Expression (Before GROUP BY)                                        │
7. │                └──Expression ((WHERE + Change column names to column identifiers)) │
8. │                   └──ReadFromMergeTree (default.hackernews)                        │
   └────────────────────────────────────────────────────────────────────────────────────┘
```

26.4

```shell
    ┌─explain─────────────────────────────────────────────────────┐
 1. │ Output: by, count()                                         │
 2. │                                                             │
 3. │ Expression (Project names)                                  │
 4. │ └──Limit (preliminary LIMIT)                                │
 5. │    └──Sorting (Sorting for ORDER BY)                        │
 6. │       └──Expression ((Before ORDER BY + Projection))        │
 7. │          └──Aggregating                                     │
 8. │             └──Expression (Before GROUP BY)                 │
 9. │                └──Expression                                │
10. │                   └──ReadFromMergeTree (default.hackernews) │
    └─────────────────────────────────────────────────────────────┘
```

## JSONAllValues + 文本索引

### 由 Anton Popov 贡献

ClickHouse 26.4 新增 `JSONAllValues`，它把 JSON 列的每一个叶子值返回成 `Array(String)`。我们可以在这之上创建文本索引，从而对 JSON 子列做更高效的过滤。

我们借助 [StatsBomb 数据集](https://github.com/statsbomb/open-data/tree/master)来看看它是怎么工作的。先用下面的命令把数据的一个子集拿到本机：

```bash
git clone --filter=blob:none --sparse https://github.com/statsbomb/open-data.git
cd open-data
git sparse-checkout set data/events
```

我们用 clickhouse-local 创建下面这张表：

```sql
 CREATE TABLE events (
      match_id UInt32,
      json JSON(id String, index UInt32),
      INDEX vals JSONAllValues(json) TYPE text(tokenizer = 'ngrams') GRANULARITY 1
  )
  ENGINE = MergeTree
  ORDER BY (match_id, json.index);
```

然后插入数据：

```sql
INSERT INTO events
SELECT
  toUInt32(replaceRegexpOne(_file, '\\.json$', '')) AS match_id,
  json
FROM file('open-data/data/events/*.json', JSONAsObject);
```

```shell
12188949 rows in set. Elapsed: 1275.404 sec. Processed 12.19 million rows, 10.48 GB (9.56 thousand rows/s., 8.22 MB/s.)
Peak memory usage: 1.87 GiB.
```

为了理解这个索引怎么工作，我们先看看 `JSONAllValues` 函数返回什么：

```sql
SELECT JSONAllValues(json) FROM events LIMIT 1
FORMAT Vertical;
```

```shell
JSONAllValues(json): ['[36.4,21.7]','1.013174','000000b5-8156-429d-9088-e62a6ac2ea0d','2529','[36.8,20]','60','2','4','From Throw In','10958','Chris Smalling','5','Left Center Back','123','39','Manchester United','[\'5fbbde9b-74ab-48e9-9873-ef956db384de\',\'fd43cc18-c37b-438a-8a40-a8bb50e59469\']','18','39','Manchester United','00:15:18.727','43','Carry']
```

这个数据集只有略多于 1200 万条记录，不太足以看出索引的影响，所以我们把数据复制上一大堆：

```sql
ALTER TABLE events
ATTACH PARTITION ID 'all'
FROM events;
```

```shell
0 rows in set. Elapsed: 3.892 sec.
0 rows in set. Elapsed: 7.957 sec.
0 rows in set. Elapsed: 15.894 sec.
0 rows in set. Elapsed: 33.655 sec.
0 rows in set. Elapsed: 68.870 sec.
```

现在我们有了多得多的记录：

```sql
SELECT count()
FROM events;
```

```shell
   ┌───count()─┐
1. │ 390046368 │ -- 390.05 million
   └───────────┘
```

下面这条查询返回与 Lionel Messi 相关的行数：

```sql
SELECT count()
FROM events
WHERE json.player.name = 'Lionel Andrés Messi Cuccittini'
SETTINGS use_skip_indexes = 1;
```

我们可以通过设置 `use_skip_indexes = 0` 来禁用文本索引。运行这条查询得到如下结果：

```shell
   ┌─count()─┐
1. │ 4268960 │ -- 4.27 million
   └─────────┘
```

我们在不带索引的情况下跑三次：

```shell
1 row in set. Elapsed: 1.505 sec. Processed 390.05 million rows, 13.87 GB (259.20 million rows/s., 9.22 GB/s.)
Peak memory usage: 48.23 MiB.

1 row in set. Elapsed: 1.666 sec. Processed 390.05 million rows, 13.87 GB (234.12 million rows/s., 8.32 GB/s.)
Peak memory usage: 48.23 MiB.

1 row in set. Elapsed: 1.668 sec. Processed 390.05 million rows, 13.87 GB (233.88 million rows/s., 8.32 GB/s.)
Peak memory usage: 48.23 MiB.
```

再带索引跑三次：

```shell
1 row in set. Elapsed: 1.139 sec. Processed 80.64 million rows, 3.23 GB (70.80 million rows/s., 2.84 GB/s.)
Peak memory usage: 69.25 MiB.

1 row in set. Elapsed: 1.096 sec. Processed 80.64 million rows, 3.23 GB (73.61 million rows/s., 2.95 GB/s.)
Peak memory usage: 68.93 MiB.

1 row in set. Elapsed: 1.087 sec. Processed 80.64 million rows, 3.23 GB (74.21 million rows/s., 2.97 GB/s.)
Peak memory usage: 74.13 MiB.
```

从处理行数可以看出，索引把需要扫描的数据量减少了接近 5 倍。不用索引的最好成绩是 1,505 毫秒，用索引是 1,087 毫秒，提升约 50%。

> 💡 **译注**：为什么「扫描行数降了 5 倍、耗时只降 50%」？因为 `JSONAllValues` 建的是 skip index，它只负责跳掉那些确定不含目标值的 granule，剩下的 granule 仍要逐行求值 `json.player.name = ...` 这个动态子列表达式。也就是说省下来的是 IO 与解压，而不是 CPU 上的 JSON 路径求值——后者在这个查询里成了新瓶颈。想让耗时也同比例下降，得让被过滤的子列本身变成真正的列（`JSON` 类型下可以按路径做类型提示），而不是在运行时逐行解析。

---

## 总结

- **`LIKE` 走倒排索引是「有条件」的优化**：pattern 必须是 `%<无空格字母数字>%`，分词器必须是 `splitByNonAlpha`；像 `%Kubernetes 集群%` 这种含空格的 pattern 拿不到这个加速，因为倒排索引的 token 就是按非字母数字切的。
- **`COUNT DISTINCT` 的提速只在核多时成立**：原文作者自己在 12 核 Mac 上测不出差别，288 核才有 3–15 倍；如果你的机器核数不多，别指望升级到这个版本能解决 `uniqExact` 的瓶颈。
- **`JSONAllValues` 是给 JSON 子列补索引能力的桥**：它把叶子值摊平成字符串数组，从而可以套用已有的文本索引；代价是额外一列索引空间，以及索引只能做「跳 granule」这一级过滤。
- **SQL 兼容性改动集中在「迁移友好」上**：`VALUES` 的列别名、`EXTRACT` 的 PostgreSQL 单位、`SET TIME ZONE` 都是为了让同一条 SQL 在 PostgreSQL 与 ClickHouse 上都跑得通，便于对拍。
- **`EXPLAIN pretty=1` 的实用价值在于压缩噪音**：`compact=1` 折叠 Expression 步骤后，一条多层嵌套子查询的计划从十几行缩到六七行，排查性能问题时更容易看出哪一层在做实际工作。
