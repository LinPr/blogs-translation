# ClickHouse 2022 年 5 月通讯：EXPLAIN 语句与查询优化

> 原文标题：ClickHouse Newsletter May 2022: Explain Statement – Query Optimization
> 原文链接：https://clickhouse.com/blog/clickhouse-newsletter-may-2022-explain-statement-query-optimization
> 发布日期：2022-07-11
> 原文作者：Christoph Wurm

---

## 核心要点

- ClickHouse Cloud 进入私有预览（private preview）阶段，采用 serverless 托管形态，用户可通过 waitlist 申请试用。
- ClickHouse 22.4 发布，带来 7 项值得注意的更新：实验性事务（`BEGIN TRANSACTION` / `COMMIT` / `ROLLBACK`）、Keeper 负载均衡、表元数据缓存、Kafka 引擎指标、结果集缺口填充、`toLastDayOfMonth`、以及 H3 地理索引函数补齐。
- 表元数据缓存（`use_metadata_cache`）在 parts 数量达到 70 万的极端实例上，把启动时间从 **75 分钟压到 20 秒**。
- 文档站全面改版：新增 Quick Start、Tutorial、UI 连接指南（Grafana / Metabase / Superset / Tableau）、8 种集成文档，以及 Keeper 部署、分片再平衡、JSON 处理、跳数索引与稀疏主键等用户指南。
- 查询优化的入门钥匙是 `EXPLAIN`：`EXPLAIN SYNTAX` 看语法层改写结果，`EXPLAIN PLAN` 看实际读取了多少 granule——同一份 10 亿行数据，排序后建表读 1 个 granule，未排序读全部 122071 个，耗时从 0.688 秒降到 0.007 秒。

## 导读

这是 ClickHouse 2022 年 5 月的月度通讯，把产品进展、社区活动、文档改版、版本发布与一篇技术教学打包在一起。技术主线是「查询优化」：作者用两个 `EXPLAIN` 变体说明 ClickHouse 在执行前后各做了什么改写，以及为什么建表时的 `ORDER BY` 会直接决定查询要读 1 个还是 122071 个 granule。如果你是刚开始用 ClickHouse 的人，这一篇能让你建立起「先看 EXPLAIN、再谈调优」的习惯；如果你关心版本变化，22.4 的功能清单可以直接对照升级。

---

热烈欢迎大家。过去几周阿姆斯特丹的 ClickHouse 办公室非常忙碌——我们已经启动了 ClickHouse Cloud 服务的私有预览阶段！在接下来的数周和数月里，加入预览的勇敢用户会帮我们发现并修复各种 bug 和细节问题，这些都是我们希望在年底正式对外开放之前处理好的。如果你对 ClickHouse 的 serverless 托管服务感兴趣，可以[在这里](https://clickhouse.com/cloud/)加入 waitlist。

我们还发布了 ClickHouse 22.4、[新版文档页面](https://clickhouse.com/docs/)，以及全新的 [ClickHouse 官方 Grafana 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)。[ClickHouse 22.5 的发布时间](https://clickhouse.com/company/events/v22-5-release-webinar/)也定了，另外还有几场 meetup 即将举行，别忘了把日历空出来！

## 即将举行的活动

把这些活动记到你的日历上：

**ClickHouse v22.5 版本发布会（Webinar）**
 * **什么时候？** 5 月 19 日（周四）太平洋夏令时上午 9 点 / 格林尼治时间下午 5 点
 * **怎么参加？** 在[这里](https://clickhouse.com/company/events/v22-5-release-webinar/)注册。

**ClickHouse 美洲线上 Meetup**
 * **_讲什么？_** Gigasheet 正在用 ClickHouse 打造一个简单、无代码的分析产品，前端是网页版电子表格界面。终于有什么东西能取代 Excel 了？！此外我们自己的 Geoff Genz 会分享他在 Comcast 大规模落地 ClickHouse 的历程。不容错过！
 * **_什么时候？_** 5 月 12 日（周四）太平洋标准时间上午 11 点 / 美国东部标准时间下午 2 点
 * **_怎么参加？_** 在 [New York](https://www.meetup.com/clickhouse-new-york-user-group/events/285565903/) 或 [Seattle](https://www.meetup.com/clickhouse-seattle-user-group/events/285568527/) 的 meetup 小组里报名。

**ClickHouse EMEA 线上 Meetup**
 * **_讲什么？_** 金融科技公司 Opensee 会讲他们如何用 ClickHouse 为金融机构提供覆盖海量数据的自助式分析。之后，ClickHouse 的创造者 Alexey 会深入讲解让 ClickHouse 变快的内部机制。带着问题来！
 * **_什么时候？_** 5 月 12 日（周四）英国夏令时下午 1 点 / 中欧夏令时下午 2 点 / 东欧夏令时下午 3 点 \
 * **_怎么参加？_** 在 [Netherlands](https://www.meetup.com/clickhouse-netherlands-user-group/events/285565831/)、[France](https://www.meetup.com/clickhouse-france-user-group/events/285568216/)、[London](https://www.meetup.com/clickhouse-london-user-group/events/285567041/)、[Germany](https://www.meetup.com/clickhouse-berlin-user-group/events/285568230/)、[Bangalore](https://www.meetup.com/clickhouse-bangalore-user-group/events/285569477/) 的 meetup 小组里报名——或者全都报一遍，如果你愿意的话！

## 新版文档

我们给 ClickHouse 文档页面换了新面貌！左侧导航结构是新的，同时也增加了大量新内容。我们确信至少有一条新东西是你还没学过的：

* **[Quick Start](https://clickhouse.com/docs/en/quick-start/)** 上手 ClickHouse 最快的方式。下载、运行、建表、插数据、查询，就这么几步！
* **[Tutorial](https://clickhouse.com/docs/en/tutorial/)** 带你把纽约市出租车行程数据集导入 ClickHouse，跑几个有趣的聚合查询，以及如何使用字典、如何做 join。
* **[Connect a UI](https://clickhouse.com/docs/en/connect-a-ui)** 逐步讲解如何把 [Grafana](https://clickhouse.com/docs/en/connect-a-ui/grafana-and-clickhouse)、[Metabase](https://clickhouse.com/docs/en/connect-a-ui/metabase-and-clickhouse)、[Superset](https://clickhouse.com/docs/en/connect-a-ui/superset-and-clickhouse) 和 [Tableau](https://clickhouse.com/docs/en/connect-a-ui/tableau-and-clickhouse) 连接到 ClickHouse。
* **[Integrations](https://clickhouse.com/docs/en/integrations)** 更多逐步指南，讲如何把 ClickHouse 与 [Airbyte](https://clickhouse.com/docs/en/integrations/airbyte-and-clickhouse)、[dbt](https://clickhouse.com/docs/en/integrations/dbt)、[JDBC](https://clickhouse.com/docs/en/integrations/jdbc)、[Kafka](https://clickhouse.com/docs/en/integrations/kafka)、[MySQL](https://clickhouse.com/docs/en/integrations/mysql)、[PostgreSQL](https://clickhouse.com/docs/en/integrations/postgresql)、[S3](https://clickhouse.com/docs/en/integrations/s3) 和 [Vector](https://clickhouse.com/docs/en/integrations/vector-to-clickhouse) 集成。
* **[User Guides](https://clickhouse.com/docs/en/guides/)** 大量新用户指南，包括如何搭建 [ClickHouse Keeper](https://clickhouse.com/docs/en/guides/sre/clickhouse-keeper)、[再平衡分片](https://clickhouse.com/docs/en/guides/sre/scaling-clusters)、[处理 JSON](https://clickhouse.com/docs/en/guides/developer/working-with-json)，以及用[数据跳过索引（data skipping indexes）](https://clickhouse.com/docs/en/guides/improving-query-performance/skipping-indexes)和[稀疏主键索引](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes)提升查询性能。这正是很多人一直在等的！

## ClickHouse v22.4

我们 4 月的常规月度发布里有什么：

1. **[事务（Transactions）](https://github.com/ClickHouse/ClickHouse/pull/24258)** 作为（高度实验性的）预览特性提供。`BEGIN TRANSACTION`、`COMMIT` 和 `ROLLBACK` 语句支持对多张表和物化视图的原子插入，以及从单一快照进行一致且隔离的读取。这里还有更多内容，敬请期待！
2. **[Keeper 负载均衡](https://github.com/ClickHouse/ClickHouse/pull/30325)** 现在你可以指定 ClickHouse 实例如何选择一个（ClickHouse）Keeper 或（Apache）ZooKeeper 实例来连接。新的 `config.xml` 配置项是 `<zookeeper_load_balancing>`，可选值为 `random`（默认）、`in_order`、`nearest_hostname`、`first_or_random` 和 `round_robin`。当你的 Keeper 节点分布在相距很远的不同位置时，这有助于确保 ClickHouse 与 Keeper 之间的低延迟。
3. **[表元数据缓存（Table metadata cache）](https://github.com/ClickHouse/ClickHouse/pull/32928)** 新的表级设置 `use_metadata_cache` 使用内置的 RocksDB 引擎缓存表元数据。ClickHouse 启动时会尝试从这个缓存读取，必要时回退到磁盘上的表文件。当你拥有非常多的 data part 时（通常由大量数据库、表和／或分区导致，或者由极高的插入量产生大量 part 导致），这个功能很有用。在一个极端案例中（70 万个 part），元数据缓存把启动时间从 75 分钟缩短到了 20 秒。
4. **[Kafka 指标](https://github.com/ClickHouse/ClickHouse/pull/35916)** Kafka 表引擎现在会暴露一些指标，例如已处理消息数、错误数、解析失败的消息数。你可以在 `system.metrics` 和 `system.events` 表中找到它们。
5. **[缺口填充（Gap filling）](https://github.com/ClickHouse/ClickHouse/pull/35349)** 现在可以用插值填充结果集中的空缺。例如，当你拥有按分钟的数据，但某一分钟的值有时会缺失（完全缺失，或者还在写入管道里、迟到抵达），你可以让 ClickHouse 用前一个值代替，写法是 `ORDER BY toStartOfMinute(timestamp) WITH FILL INTERPOLATE (c AS c)`。更复杂的表达式同样可行。
6. **[当月最后一天](https://github.com/ClickHouse/ClickHouse/pull/34394)** 到目前为止，ClickHouse 的日期函数都是把时间对齐到某个时间段的**开始**（`toStartOf[Year|Month|Week|Day|Hour|Minute|etc.`）。现在我们还多了 `toLastDayOfMonth`，用于对齐到某月的最后一天（对财务和会计数据很有用）。
7. **[H3](https://github.com/ClickHouse/ClickHouse/pull/34568)** 我们补齐了对 H3 的支持——这是由 Uber 最初开发并开源的「六边形层级地理空间索引系统」。如果你还不了解它，可以看看它的[官网](https://h3geo.org/)，以及与 [S2](https://h3geo.org/docs/comparisons/s2)、[Geohash](https://h3geo.org/docs/comparisons/geohash) 等其他系统的对比。

可以看看[版本发布会幻灯片](https://presentations.clickhouse.com/release_22.4/)，并请升级（除非你想留在 LTS 版本上）。

## 本月查询：EXPLAIN 语句——查询优化

作为 ClickHouse 用户，你能掌握的最重要技能之一就是查询优化。下面这些内容可以帮你入门。

**EXPLAIN SYNTAX**

如果你还不熟悉 EXPLAIN 语句，先去看[文档](https://clickhouse.com/docs/en/sql-reference/statements/explain/)。这是你在 ClickHouse 里调试查询时最好的朋友。你应该掌握的第一个用法是 EXPLAIN SYNTAX，可以这样写：

```
EXPLAIN SYNTAX
SELECT sum(number)
FROM (SELECT * FROM numbers(10000))
WHERE number <= 10
```

它会展示经过语法层优化之后，实际要执行的查询是什么。输出是：

```
┌─explain─────────────────┐
│ SELECT sum(number)      │
│ FROM                    │
│ (                       │
│     SELECT number       │
│     FROM numbers(10000) │
│     WHERE number <= 10  │
│ )                       │
│ WHERE number <= 10      │
└─────────────────────────┘
```

你能看到两件事：

1. 子查询里的通配符投影（wildcard projection）被替换成了实际的列名 `number`。
2. 尽管 WHERE 条件只出现在外层，ClickHouse 也能判断出它可以同时下推到子查询中执行，从而大幅减少被选中的行数。

**EXPLAIN PLAN**

它会展示查询计划。当查询很慢时，这往往是你第一个要看的东西，因为它会告诉你在读多少数据。比如，想象两张 MergeTree 表各有 10 亿行，一张无序、一张有序：

```
CREATE TABLE numbers (number int) ENGINE = MergeTree ORDER BY tuple()
AS SELECT number FROM numbers(1e9)

CREATE TABLE numbers_sorted (number int) ENGINE = MergeTree ORDER BY number
AS SELECT number FROM numbers(1e9)
```

两者的查询速度会差别巨大：

```
SELECT sum(number) FROM numbers WHERE number <= 10

1 rows in set. Elapsed: 0.688 sec. Processed 1.00 billion rows, 4.00 GB (1.45 billion rows/s., 5.81 GB/s.)

SELECT sum(number) FROM numbers_sorted WHERE number <= 10

1 rows in set. Elapsed: 0.007 sec. Processed 8.19 thousand rows, 32.77 KB (1.23 million rows/s., 4.90 MB/s.)
```

两个查询都只需要 10 个值就能算出结果，但第一个查询必须读取整张表的 10 亿行，而第二个查询只读了 8192 行（即表的 `index_granularity` 默认大小）。用 EXPLAIN PLAN 跑一遍就能看出原因（输出有裁剪）：

```
EXPLAIN PLAN actions = 1, indexes = 1 SELECT [...] numbers [...]
┌─explain────────────┐
│ [...]              |
│ ReadFromMergeTree  │
│ ReadType: Default  │
│ Parts: 1           │
│ Granules: 122071   │
└────────────────────┘


EXPLAIN PLAN actions = 1, indexes = 1 SELECT [...] numbers_sorted [...]


┌─explain───────────────────────────────┐
│ [...]                                 │
│ ReadFromMergeTree                     │
│ ReadType: Default                     │
│ Parts: 1                              │
│ Granules: 1                           │
│ Indexes:                              │
│   PrimaryKey                          │
│     Keys:                             │
│       number                          │
│     Condition: (number in (-Inf, 10]) │
│     Parts: 1/1                        │
│     Granules: 1/122071                │
└───────────────────────────────────────┘
```

两个查询返回同样的结果（55，即 1 到 10 的和），但第一个查询要读全部 122071 个 granule（每个 granule 含 8192 行，合起来就是 10 亿行的整个数据集），而第二个查询只读包含那十个数字的单个 granule，就足以算出正确结果。

> 💡 **译注**：这里的关键不是「索引让查询变快」，而是 **MergeTree 的主键索引是稀疏索引**——它不给每一行建条目，而是每 `index_granularity`（默认 8192）行记一个标记。所以查询计划里衡量的单位是 granule 而不是行。正因为稀疏，主键索引可以被完整常驻内存（10 亿行也只有 122071 个标记），代价是它只能做粗粒度的区间裁剪：`ORDER BY number` 让 `number <= 10` 的数据在物理上连续，裁剪才可能把范围收缩到一个 granule；`ORDER BY tuple()` 则让数据物理无序，任何条件都必须全表扫描。这也是为什么「建表时选对 `ORDER BY`」比事后调参重要得多。

每当你遇到慢查询，把它过一遍 EXPLAIN，你可能很快就能找出为什么它这么慢、以及该怎么做。

## 值得补看的录像

这些录像不像 TikTok 短视频那么短，但对 ClickHouse 用户来说很值得花时间看。欢迎用 2 倍速播放，让它更有社交媒体的感觉：

* [ClickHouse 22.4 版本发布会](https://youtu.be/aFQs_zoYoXY)。你知道 [17:13](https://youtu.be/aFQs_zoYoXY?t=1033) 那个脑筋急转弯的答案吗？
* 旧金山湾区 meetup [讲了](https://youtu.be/Sg7I2GHYmtg) ClickHouse combinators、Hydrolix，以及如何从 Apache Pulsar 流式写入 ClickHouse。

## 阅读角

我们最近在读的：

1. [响应时间改善 10 倍、运维更便宜、存储减少 30%](https://clickhouse.com/blog/10x-improved-response-times-cheaper-to-operate-and-30-storage-reduction-why-instabug-chose-clickhouse-for-apm/)：Instabug 解释了他们为什么选择 ClickHouse 作为 APM 数据的数据库。说实话，这个决定并不难做！
2. [Two sizes fit most: PostgreSQL and Clickhouse](https://about.gitlab.com/blog/2022/04/29/two-sizes-fit-most-postgresql-and-clickhouse/)：Gitlab 写了一篇关于 ClickHouse 与 PostgreSQL 的文章，还[做了一些基准测试](https://gitlab.com/gitlab-org/incubation-engineering/apm/apm/-/issues/4#results)，ClickHouse 在其中表现很好！
3. [ClickHouse Keeper](https://pradeepchhetri.xyz/clickhousekeeper/)：有人用 Kafka、Solr 和 Mesos 测试了 ClickHouse Keeper——全都能跑！Keeper 不只是给 ClickHouse 用的。
4. [介绍 ClickHouse 官方 Grafana 插件](https://grafana.com/blog/2022/05/05/introducing-the-official-clickhouse-plugin-for-grafana/)：了解这个新插件，并看看你能用它做出多漂亮的仪表盘。
5. [ClickHouse 文档换了新面貌！](https://clickhouse.com/blog/clickhouse-docs-have-a-new-look-and-feel/)：Rich 介绍了改版后的 ClickHouse 文档页面里有哪些新内容。
6. [新的 ClickHouse 采用者](https://clickhouse.com/docs/en/introduction/adopters/)：欢迎 [Better Stack](https://betterstack.com/)、[PingCAP](https://github.com/pingcap/tiflash)、[Synapse](https://synpse.net/)、[Piwik](https://piwik.pro/)、[Marfeel](https://www.marfeel.com/)、[Datafold](https://www.datafold.com/)、[Kaiko](https://www.kaiko.com/) 和 [Improvado](https://improvado.io/)。也把你自己的公司加进去吧！

感谢阅读。下个月见！

ClickHouse 团队

## 总结

- 这是一期月度通讯，把产品进展、社区活动、文档改版、版本发布和一篇技术教学混编在一起；信息密度最高的是 22.4 的功能清单。
- 22.4 里真正会改变运维体验的两项是 `use_metadata_cache`（70 万 part 时启动时间 75 分钟 → 20 秒）和 `zookeeper_load_balancing`（跨地域 Keeper 部署时能显著降延迟），其余多为能力补齐。
- 事务（`BEGIN TRANSACTION` / `COMMIT` / `ROLLBACK`）在 22.4 仍是**高度实验性**的预览特性，不要把它当成生产级的多表原子写入能力。
- 技术主线是 `EXPLAIN`：`EXPLAIN SYNTAX` 回答「语句被改写成了什么」，`EXPLAIN PLAN` 回答「实际要读多少数据」，两者的用途完全不同，排查慢查询时应该先跑后者。
- 想真正理解 granule 与稀疏索引的关系，可以顺着文档里的[稀疏主键索引指南](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes)往下读，那是本期新文档里最有价值的一篇。
- 一句话概括：一次月度例会级别的更新，但「先 EXPLAIN 再调优」这个习惯值得从第一天就建立。
