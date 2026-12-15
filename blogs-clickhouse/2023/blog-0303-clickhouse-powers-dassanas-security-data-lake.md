# ClickHouse 驱动 Dassana 的安全数据湖

> 原文标题：ClickHouse Powers Dassana's Security Data Lake
> 原文链接：https://clickhouse.com/blog/clickhouse-powers-dassanas-security-data-lake
> 发布日期：2023-01-23
> 原文作者：Gaurav Kumar

---

## 核心要点

- 传统 SIEM 只存不可变的时间序列事件，而安全数据里有一条告警从 `open` 变成 `closed` 这类**状态变更**，用追加写模型表达只能靠反复插入新版本再取「最后一点」，在 append-only 系统上代价极高。
- Dassana 的做法是把 CSPM、IDS 等十几类安全工具的数据统一归一化（例如把 AWS 的 account id、GCP 的 project id、Azure 的 subscription id 统一成 `AssetContainerId`），再用 SQL 查询，不必为每个数据源单独建模。
- 选型对比了十几种大数据系统，胜出的五个具体能力是：多种表引擎、异步插入、内置查询成本计量、自动分层存储加行级/列级 TTL、可从 Postgres 与 HTTP 服务加载的外部字典。
- 早期用 `ReplacingMergeTree` 存可变数据、配合 `GROUP BY` 去重，数据量涨上来后性能崩了；换成 `AggregatingMergeTree` 物化视图后，最终稳定在**字典 + 最后一点查询**的方案上。
- 字典方案的核心是把 `cityHash64(tenant, record_id)` 作为 key，用 `max(insert_ts)` 记录每行最新版本，再据此回查主表；32GB 内存可承载数亿个不同 `record_id`。
- 代价是 5 秒的字典刷新窗口内会读到稍旧的数据，但作者认为这对「趋势与近似」类分析在精度预算之内。

## 导读

这是一篇客户投稿：Dassana 的创始人解释为什么把安全数据湖建在 ClickHouse 上。文章先讲清了问题的本质——安全数据的「可变性」与 SIEM 的「只追加」模型天然冲突，再给出 Dassana 的演进路径：从 ReplacingMergeTree 去重，到 AggregatingMergeTree 物化视图，最后落到字典做最后一点查询。中间给出了完整的建表 DDL 和字典定义，能直接照着改。最后三条「踩坑教训」也值得一提，尤其是「别在 Apple Silicon 上测完就上 Intel 生产」。

---

_今天我们欢迎 Dassana 创始人兼 CEO Gaurav Kumar 做客我们的博客。听他讲讲为什么他们的安全数据湖选择了 ClickHouse——这个数据湖把分散的数据源整合起来，提供带上下文的数据洞察。_

## SIEM 的困境

近年来，由于网络风险上升及其对业务的影响，现代企业在安全产品上投入巨大。从几乎没有可见性，到现在客户拥有的可见性已经多到管不过来。今天一家典型的大型企业会用到十几种以上的安全技术。这些工具产生的数据形态各异、大小不一，让人更难理解数据的含义。

举例来说，如果你被要求做一个简单的高管看板，展示各业务部门的网络安全态势，你会怎么做？也许你想展示每个业务部门解决安全问题需要多长时间（平均修复时间，mean-time-to-remediation）？或者按 SLA 违规次数给业务部门排名？

![Dasana_Dashboard.png](https://clickhouse.com/uploads/Dasana_Dashboard_9f343960e6.png)

_上图截图中 Dassana 给出了一个有意思的洞察：中等严重级别问题的 SLA 违规出现了一个尖峰。我们还能看到哪个团队可能为此负责（Finance 团队）。Dassana 里所有可视化都是可下钻的，因此我们能找出背后的原因。没有 Dassana，安全团队要花无数小时从不同数据源取数并做归一化。_

这些看起来简单的问题，今天回答起来却相当痛苦：得写复杂的 SIEM 查询（前提是你运气好，所有数据都发到了 SIEM）。可即便是现代 SIEM，也是为不可变的时间序列事件数据（例如日志）设计的，而安全数据远不止日志。举例来说，一条告警的状态可以是「open」也可以是「closed」。假设你想知道有多少告警处于「open」状态，你会怎么做？如果这条告警一小时前是「open」状态，你把该事件发给了 SIEM，但现在状态已经变成「closed」，你能不能向 SIEM 发一个更新请求，把告警状态从「open」改成「closed」？当然不能，它叫「不可变」是有原因的。所以这个问题的解法是重新插入更新后的数据，然后只查最新的数据。这类查询叫 last point query（最后一点查询），在 SIEM 这类只追加系统上跑起来相当出名地难。

不仅安全数据这种根本上的「可变」特性让 SIEM 难以运维，SIEM 厂商也早就不再创新、不再投入解决数据归一化这类基础问题。AWS 叫「account」id 的东西，GCP 叫「project」id，Azure 叫「subscription」id。如果我们能把这些东西归一化，统一叫成类似「AssetContainerId」的名字，那该多好。这样一来，只要系统支持 SQL，你就可以直接写这样的查询：

```
select count(*) as count,assetContainerID from findings where status='open' group by assetContainerID
```

![Dasana_Query.png](https://clickhouse.com/uploads/Dasana_Query_5637ad20fe.png)

_上例中我们展示的是按归一化后的资产类型分组的资产计数。_

这个梦想就是 Dassana。Dassana 从 CSPM 工具、IDS 等各种安全数据源摄取数据并做归一化——这让你可以用无 schema 的方式查询和可视化它，这一切都归功于 ClickHouse 的能力。

## 我们为什么选择 ClickHouse

在定下 ClickHouse 之前，我们评估了十几种不同的大数据系统。就 ClickHouse 提供的灵活性而言，没有哪个系统能接近它。具体来说，是以下特性和架构优势说服了我们：

* 不同的表引擎让我们能以适合具体用例的格式存储数据。
* 能通过异步插入频繁写入数据。大多数大数据系统强制你攒批，这会在应用侧引入大量复杂度。
* 内置的成本核算系统，可跟踪查询开销，例如读取的行数等。
* 能自动把数据迁移到不同的存储层级。这是数据归档的关键能力，内置的存储分层体系为我们省下了宝贵的开发时间。锦上添花的是，ClickHouse 还支持行级和列级 TTL（time to live）。
* 高级的外部字典选项，例如可以从 Postgres 数据库和 HTTP 服务器填充（并刷新）字典。

作为一家种子轮创业公司，我们也仔细评估了成本节省，发现 ClickHouse 的成本只有其他大数据系统的零头。

## Dassana 如何使用 ClickHouse

起步时，Dassana 在底层大量使用 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree/) 表引擎来存储可变数据。当某条 finding（告警）的状态需要更新时，我们为同一条告警插入一行新数据、带上更新后的状态值，让表引擎去处理去重逻辑。但当我们想将近实时的去重结果返回时，这并不能解决问题。这时像 [AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree/) 结合物化视图这样的高级特性就派上了用场。

如果你在想数据是不是被存了两遍——先存在 ReplacingMergeTree，再存进 [AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree/)——答案是并没有，这归功于 ClickHouse 的 [TTL](https://clickhouse.com/docs/en/sql-reference/statements/alter/ttl/) 特性。

为了查询重复数据，我们用了「group by」聚合查询。这个做法管用了一阵，但随着数据增长，我们开始遇到性能问题。关于这种去重做法的更多内容可以读[这里：行级去重策略（用于 Upsert 与频繁更新）](https://clickhouse.com/docs/en/guides/developer/deduplication)。

所有建议的做法在规模化之后都不奏效，就在那时我们意识到了 ClickHouse 字典特性的魔力。

举个例子。考虑下面的 schema：

```
CREATE TABLE default.foo (
   tenant UUID,
   record_id UInt64,
   insert_ts UInt64,
   data String,
   insert_ts_dt DateTime MATERIALIZED toDateTime(divide(insert_ts,1000))
)
Engine = ReplacingMergeTree(insert_ts)
ORDER BY (tenant, record_id);
```

这里 ```record_id``` 是唯一的「资产 id」或实体 id，我们想针对它查询去重后的数据。「data」只是 `record_id` 对应的一个任意值。

现在，我们创建一个这样的字典：

```
CREATE OR REPLACE DICTIONARY default.foo_last_point_dict
(
   `record_id_hash` UInt64,
   `insert_ts` UInt64
)
PRIMARY KEY record_id_hash
SOURCE(CLICKHOUSE(
   QUERY '
           SELECT cityHash64(tenant, record_id) as record_id_hash, max(insert_ts)
           FROM table_x
           WHERE {condition}
           GROUP BY record_id_hash
           ORDER BY record_id_hash
       '
   update_field 'insert_ts_dt'
   update_lag 120
))
LIFETIME(5)
LAYOUT(SPARSE_HASHED(PREALLOCATE 0));
```

这里最重要的一点是这段查询：

```
SELECT cityHash64(tenant, record_id) as record_id_hash, max(insert_ts)
           FROM table_x
           WHERE {condition}
           GROUP BY record_id_hash
           ORDER BY record_id_hash
```

ClickHouse 会按 `LIFETIME`（上面是 5 秒）周期性执行这段查询。通过 `update_field` 配置的 `insert_ts_dt` 值会被注入到 `WHERE` 子句里，用来决定返回哪些数据。这段查询为每个 `record_id_hash` 返回最大的 `insert_ts`，用于填充字典。

要查询数据时，我们跑这样一条 SQL：

```
SELECT * FROM foo
WHERE equals(insert_ts, dictGet('default.foo_last_point_dict, 'insert_ts', cityHash64(tenant, record_id)))
```
这条查询选出主表中 `insert_ts` 等于字典里最后一点（最新）值的那些行。

和任何系统一样，总复杂度是不变的——你只能把它挪个位置。这里我们想要极佳的性能，但它带来了以下几个必须心里有数的挑战：

* 如果 `record_id` 的基数非常高，内存消耗会更大。所幸我们发现，在一台 32GB 内存的机器上可以存放数亿个资产（不同的 `record_id`）的数据。
* 存在一个 5 秒的短窗口（字典加载频率），在此期间查询会命中陈旧数据。这在我们可接受的精度预算之内，因为数据本来就是流式装载的，而且我们这个用例里大多数分析查询关注的是趋势与近似值。

> 💡 **译注**：为什么字典能替代 `GROUP BY` 去重？关键在于「去重」这件事被拆成了两步。字典的 `SOURCE(CLICKHOUSE(...))` 会周期性在 ClickHouse 内部跑一次 `max(insert_ts) GROUP BY record_id_hash`，把「每个实体最新版本的时间戳」物化成一张哈希表常驻内存——这一步的代价只在刷新时付一次，与查询次数无关。真正的查询则退化成 `dictGet`（一次哈希查找）+ 一次等值过滤，不再需要扫描并聚合某个实体的全部历史版本。代价也随之而来：字典是内存结构，容量受基数限制；`LIFETIME(5)` 决定了它最多能有多新。换言之，这是**用内存和一点新鲜度换掉聚合开销**的经典取舍。

值得一提的是，我们也试过「Join」表引擎，但发现基于字典的方案性能要好得多。

## 经验教训

本篇展示了 ClickHouse 的一些强大特性，我们也想强调一些我们自己的心得。ClickHouse 固然强大，但它是一股需要小心谨慎、注重细节去驾驭的力量。我们的一些心得如下：

1. 与生产环境保持一致。很可能你的 ClickHouse 跑在 Intel CPU 上。不要在 Apple Silicon 上测完就指望它在 Intel CPU 上表现一样。在 ClickHouse 的所有构建版本中，Intel 构建是最稳定的。同样，尽量给测试集群分配与生产集群相同的资源。这听起来可能很贵，但测试集群不用时可以关掉。有些问题只有在系统高负载时才会暴露。
2. 不要手工运维 ClickHouse。如果你没用 ClickHouse Cloud，那简直是罪过，因为它免掉了大量扩缩容和数据复制的复杂度。
3. 不要在生产环境用实验性特性。这道理显而易见，但实验性特性有时确实诱人。例如我们在 projections 快进入正式版本时就开始用了，其实应该再等等。等辅助轮拆掉再说。

### 关于 Dassana

我们由一支成功的连续创业者和云安全老兵组成的团队创立，正在构建一个安全数据湖，整合分散的数据源并提供带上下文的数据洞察。我们的目标是简化大规模的数据访问，同时不牺牲性能，并优化成本，让客户能专注于战略性的业务优先事项。

了解更多关于 Dassana 的信息，见[此处](https://dassana.io/)。

---

## 总结

- **问题的根子是数据模型不匹配**：SIEM 的不可变时间序列模型擅长存日志，但安全数据里大量是「状态会被改写」的实体（告警、资产、finding）。用追加写表达状态变更，就只能靠 last point query 从多个版本里挑最新的一条，而这类查询在 append-only 系统上恰恰是最贵的。
- **演进方向是「把去重从查询时挪到写入时」**：`ReplacingMergeTree` + `GROUP BY` 是查询时去重，数据一多就撑不住；`AggregatingMergeTree` 物化视图把聚合提前；最终稳定在字典方案——用 `cityHash64(tenant, record_id)` 做 key、`max(insert_ts)` 做版本，把「哪一行是最新的」预先算好，查询时退化成一次哈希查找。
- **字典方案的边界很清晰**：内存随 `record_id` 基数线性增长（32GB 可撑数亿），并且有 `LIFETIME` 那么长的陈旧窗口（示例里 5 秒）。只要业务能接受「近似 + 稍有滞后」，这就是性价比最高的做法；若是强一致场景，就不该走这条路。
- **异步插入是这个场景的隐形刚需**：安全事件天然高频小批量，如果数据库强制应用侧攒批，复杂度会全部堆到业务代码里。这一条和第 4 条给出的「行级/列级 TTL」一起，解释了为什么选型时「能不能自动分层归档」会被列为核心能力。
- **三条教训值得直接抄**：测试环境要和生产的 CPU 架构与资源量级对齐（Intel 构建最稳），不要手工运维（用托管服务），不要在生产上用实验特性（作者用 projections 踩过）。
