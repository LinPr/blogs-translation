# ClickHouse 2022 年 12 月简报：让 Projection 带走你所有烦恼

> 原文标题：ClickHouse Newsletter December 2022: Project all your troubles away
> 原文链接：https://clickhouse.com/blog/newsletter_2022_december
> 发布日期：2022-12-13

---

## 核心要点

- ClickHouse Cloud 正式 GA（generally available），可上生产：新增 SOC 2 Type II 合规、可用性状态页与 SLA、AWS Marketplace 上架、交互式 SQL 控制台，并启用了 PostgreSQL / MySQL 引擎、字典与 SQL UDF。
- 新增 Development 档专门承载非生产环境，价格低至每月 50 美元。
- v22.11 带来复合时间间隔、路径里的递归 glob（`**`）、插入期 Keeper 重试设置 `insert_keeper_max_retries`、Hudi / DeltaLake 引擎与表函数等六项更新。
- 本月查询演示 Projection：同一个 `GROUP BY` 查询从 0.902 秒、扫描 2.2 亿行/6.08 GB，降到 0.007 秒、只读 255 行/156 KB，**查询语句一个字都不用改**。
- 有 Projection 时 ClickHouse 会自动比较「读原始数据」与「读投影数据」哪边更省，选代价低的那条路。
- 假期阅读清单里最硬核的一篇是 25 页的 ClickHouse JIT 编译长文。

## 导读

这份月报的主线是「ClickHouse Cloud 从 beta 走到 GA」：从合规、SLA、计费档位到 Marketplace 上架，补齐的是托管服务真正敢上生产的那些前提。技术部分给了两件事——v22.11 的六项新特性，以及一篇把 projection 讲透的实战。投影之所以值得关注，是因为它解决的是「同一张表上反复跑的聚合查询」这一最常见的性能瓶颈，而代价只是加一条 DDL，查询和表结构都不用动。读完你会知道什么时候该用 projection 而不是物化视图，以及投影为什么能自动被优化器挑中。

---

![projector.jpg](https://clickhouse.com/uploads/projector_0f1ea9ef72.jpg)

我们非常高兴地宣布：ClickHouse 的官方托管服务 ClickHouse Cloud 现已正式可用（generally available），可用于生产环境。如果你想把精力放在「用 ClickHouse」而不是「管 ClickHouse」上，不妨试一试。和以往一样，我们随时为你提供帮助！

继续往下读，你会看到 ClickHouse Cloud 的新功能、未来几天到几周内的活动、ClickHouse 22.11 有什么新东西，以及 projection 如何在不改动查询的前提下加速查询。

另外别错过我们的假期阅读清单。如果你只读最硬核的技术文章，我们也为你备好了：这篇 [25 页的博客](https://clickhouse.com/blog/clickhouse-just-in-time-compiler-jit)，讲 ClickHouse 里的 JIT 编译！

顺便说一句，如果你是在我们网站上读这篇文章的——你知道每月简报也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html)订阅。

## ClickHouse Cloud 正式可用

我们一贯喜欢快速交付。于是它来了：ClickHouse Cloud 托管服务的 GA 版本，正好赶在圣诞节前。我们新增了一批功能，包括 SOC 2 Type II 合规、可用性状态页与 SLA、在 AWS Marketplace 上架、价格更低的开发档、交互式 SQL 控制台、免费的 [ClickHouse Academy](https://clickhouse.com/learn) 培训，并启用了 PostgreSQL 与 MySQL 引擎、字典（dictionaries）和 SQL UDF。

如果你刚开始用 ClickHouse，或者需要一个地方承载非生产的开发、预发和 QA 环境，可以看看我们新增的、价格友好的 Development 档——价格低至每月 50 美元。

到这里看[价格](https://clickhouse.com/pricing)，读[发布博客](https://clickhouse.com/blog/clickhouse-cloud-generally-available)，并在 [https://clickhouse.cloud/signUp](https://clickhouse.cloud/signUp) 注册免费试用。

**即将举行的活动**

把这些线上和线下活动记进日历：

**6 小时 ClickHouse 工作坊（2 × 3 小时）**

**讲什么？** 如果你是 ClickHouse 新手，这场就是为你准备的。连续两天、每天 3 小时，我们会带你过一遍全部基础内容，从数据建模到查询优化。

**什么时候？**
1. 在[这里](https://clickhouse.com/company/events/clickhouse-workshop)注册 12 月 14 日（周三）8 am PST / 5 pm CET 与 12 月 15 日（周四）8 am PST / 5 pm CET 的场次。
2. 在[这里](https://clickhouse.com/company/events/2023-01-04-clickhouse-workshop)注册 1 月 4 日（周三）9 am PST 与 1 月 5 日（周四）9 am PST 的场次。
3. 在[这里](https://clickhouse.com/company/events/2023-01-18-clickhouse-workshop)注册 1 月 18 日（周三）10 am GMT 与 1 月 19 日（周四）10 am GMT 的场次。

**ClickHouse v22.12 发布网络研讨会**
 * **_什么时候？_** 12 月 15 日（周四）9 am PST / 6 pm CET
 * **_怎么参加？_** 在[这里](https://clickhouse.com/company/events/v22-12-release-webinar)注册。

**特拉维夫 Meetup**
 * **什么时候？** 1 月 16 日（周一）6 pm（在[这里](https://www.meetup.com/clickhouse-tel-aviv-user-group/events/289599423/)注册）
 * **_演讲者：_** ServiceNow、Contentsquare、CHEQ、ClickHouse

**西雅图 Meetup**
 * **什么时候？** 1 月 18 日（周三）11 am（在[这里](https://www.meetup.com/clickhouse-seattle-user-group/events/290310025/)注册）
 * **_演讲者：_** 待公布

## ClickHouse v22.11

我们常规的月度版本里塞进了大量新特性——这个月还配了一篇[专门的博客](https://clickhouse.com/blog/clickhouse-release-22-11)。

1. **[复合时间间隔](https://github.com/ClickHouse/ClickHouse/pull/42195)** 现在可以把不同的 interval 一次性组合起来，例如 `INTERVAL '1 HOUR 1 MINUTE 1 SECOND'`，或者 `SELECT '2023-01-30'::Date + (INTERVAL 1 MONTH - INTERVAL 2 DAY)`。你能猜出第二条语句的结果吗？
2. **[路径里的递归 glob](https://github.com/ClickHouse/ClickHouse/pull/42376)** 在文件系统或 S3 里用 `**` 做递归的目录遍历。例如要读取 S3 bucket 里所有 Parquet 文件，可以写 `FROM s3('https://mybucket.s3.us-east-1.amazonaws.com/**/*.parquet')`。
3. **[插入期间重试 keeper](https://github.com/ClickHouse/ClickHouse/pull/42607)** 长跑插入有时会因为 ClickHouse 到 ClickHouse Keeper 或 ZooKeeper 的连接短暂中断而失败。我们新增了设置 `insert_keeper_max_retries`，让 keeper 操作可以重试，避免整个插入查询因此失败。
4. **Hudi 与 DeltaLake** 的[表引擎](https://github.com/ClickHouse/ClickHouse/pull/41054)和[表函数](https://github.com/ClickHouse/ClickHouse/pull/43080)，可以从「数据湖」里查询和摄取数据。
5. **[只读 S3 磁盘](https://github.com/ClickHouse/ClickHouse/pull/42628)** 你可以把 MergeTree 表以只读模式直接从 S3 上挂载。这是实验性特性。
6. **[嵌套在其它类型里的 Object (JSON) 类型](https://github.com/ClickHouse/ClickHouse/pull/36969)** 实验性的 Object（也叫 JSON）类型现在可以被其它类型包裹，例如 `Array(JSON)`。

看看[发布网络研讨会的幻灯片](https://presentations.clickhouse.com/release_22.11/)和[录像](https://youtu.be/LR-fckOOaFo)，然后请升级（除非你想留在长期支持版 LTS 上）。

## 本月查询：让 Projection 带走你所有烦恼

今天我们来看一个非常有用、但你多半用得不够多的 ClickHouse 特性：Projection（投影）。

当所有数据都来自同一张表时，projection 是物化视图（materialized view）之外更方便的一种替代方案。物化视图的查询里可以包含子查询或字典查找，因此目标表会包含来自多个数据源的数据。和物化视图一样，projection 也是用一条查询来定义的，但这条查询的结果会保存在同一张表里（只是被隐藏起来）。

当 ClickHouse 收到一条查询，而目标表上带有 projection 时，它会先分析应该用原始数据还是投影数据来回答这条查询。哪一边需要读取和处理的数据更少，就选哪一边。

举个例子，考虑一张简单的表，存放指标名和指标值：

```
CREATE TABLE metrics
(
	timestamp DateTime64 CODEC(Delta, Default),
	name LowCardinality(String),
	value Float64
) ENGINE = MergeTree()
ORDER BY (name, timestamp)
```

注意这里对数据类型做了两处优化：

1. 我们没有原样存储 `timestamp`，而是用了 delta 编码，只存相邻两个值之间的差。我们预期大部分值彼此相当接近（同年、同月、同日、同小时等等），所以这能大幅降低这一列所需的存储。
2. 类似地，我们没有原样存储指标名，而是用 `LowCardinality` 字典编码，存一份名字到「它在数据中出现位置」的指针映射。我们预期唯一的指标数量有限，所以这同样能大幅降低存储。

还要注意我们先把数据按指标名排序、再按时间戳排序。这会让「查找单个指标」的查询变得非常快。下面这条查询找出最近一次温度读数：

```
SELECT name, argMax(value, timestamp) val_max FROM metrics
WHERE symbol = 'TEMP' GROUP BY symbol

┌─name───┬─val_max─┐
│ TEMP   │     179 │
└────────┴─────────┘

1 row in set. Elapsed: 0.009 sec. Processed 73.73 thousand rows, 1.38 MB (8.01 million rows/s., 150.32 MB/s.)
```

而请求「所有指标的最新值」要慢 100 倍：

```
SELECT name, argMax(value, timestamp) val_max
FROM metrics GROUP BY symbol
255 rows in set. Elapsed: 0.902 sec. Processed 220.01 million rows, 6.08 GB (259.38 million rows/s., 6.74 GB/s.)
```

要加速这条查询，我们可以加一个 projection，让它始终存着每个指标的最新值：

```
ALTER TABLE metrics ADD PROJECTION latest_values
(SELECT argMax(value, timestamp) GROUP BY name)
```

而要让它立刻生效，我们可以这样把 projection 物化出来：

```
ALTER TABLE metrics MATERIALIZE PROJECTION latest_values
SETTINGS mutations_sync = 1
```

现在再跑一遍同样的查询：

```
SELECT name, argMax(value, timestamp) val_max
FROM metrics GROUP BY symbol
255 rows in set. Elapsed: 0.007 sec. Processed 255 rows, 156.13 KB (1.42 million rows/s., 84.33 MB/s.)
```

现在拿「所有指标的最新值」比之前拿「单个指标的最新值」还快！我们做的只是加了一个 projection，查询语句和表结构一个字节都不用改。

> 💡 **译注**：投影之所以有效，关键在「代价比较」这一步是优化器**自动**做的，而不是让用户手动改查询去命中某张表。它把「读多少数据」变成了唯一的判据：原始表要按 `name` 全量扫 2.2 亿行才能算出每个指标的最大时间戳，而投影里每个 `name` 已经只剩一行（255 行），读完即可返回。这也解释了为什么投影不能替代物化视图解决所有问题——投影的数据源被限制在**同一张表**内，一旦需要 join 别的表或做字典查找，就只能退回物化视图。另外 `MATERIALIZE PROJECTION` 是同步重写历史数据的 mutation，必须加 `mutations_sync = 1` 才能保证命令返回时数据已经就绪，否则后续查询仍可能读不到投影。

> **Note**：原文示例代码在查询里写的是 `WHERE symbol = 'TEMP' GROUP BY symbol`，而建表语句里定义的列名是 `name`。为了忠实保留原文的运行输出，这里未作改写；实际执行时请按你的表结构把 `symbol` 换成 `name`。

不妨试试 projection！我们相信你的数据上一定有几个用得着的地方。

## 假期阅读清单

给你准备的一些阅读材料：

1. [ClickHouse Cloud 正式可用](https://clickhouse.com/blog/clickhouse-cloud-generally-available) 对 ClickHouse 用户来说这是激动人心的时刻：官方 ClickHouse 托管服务已经正式可用、完全可用于生产。这篇博客里讲了全部细节。

2. [ClickHouse Cloud 中的用户自定义函数](https://clickhouse.com/blog/user-defined-functions-clickhouse-udfs) 既然 UDF 已经在 ClickHouse Cloud 里可用，我们团队重新梳理了一遍 UDF 的基础知识。

3. [用字典加速查询](https://clickhouse.com/blog/faster-queries-dictionaries-clickhouse) 一篇深入讲解，配了在 ClickHouse 中用字典加速查询的实例。

4. [ClickHouse 里的 JIT](https://clickhouse.com/blog/clickhouse-just-in-time-compiler-jit) 这是我们近期读过的最技术的一篇，我们自己的 Maksim Kita 深入剖析了 JIT 编译以及它在 ClickHouse 中的实现。

5. [用窗口函数与数组函数分析 Git 提交序列](https://clickhouse.com/blog/clickhouse-window-array-functions-git-commits) 这篇分析 Git 提交的博客里，对窗口函数和数组函数有非常出色的可视化讲解。

6. [我们如何用 ClickHouse 分析数百万次构建的趋势](https://www.buildbuddy.io/blog/clickhouse-build-trends/) BuildBuddy 把他们的 Trends 页面从 MySQL 迁到了 ClickHouse——同一条查询从耗时 24 分钟（！）降到 0.317 秒。

7. [在 ClickHouse 中使用分区](https://medium.com/datadenys/using-partitions-in-clickhouse-3ea0decb89c4) 一篇关于分区用法以及分区如何加速查询的快速入门。也去看看[其它文章](https://medium.com/datadenys)。

感谢阅读，明年见。

ClickHouse 团队

---

## 总结

- **投影的收益来自「读得更少」，而不是「算得更快」**：它把聚合结果预先按 `GROUP BY` 键折叠成一行，查询时直接读折叠后的数据，因此毫秒级返回是数据量下降的自然结果。
- **投影和物化视图的边界很清楚**：数据全部来自同一张表时优先用投影，因为不引入额外表、不破坏表结构；需要 join、子查询或字典查找时才用物化视图。
- **优化器会自动在原始数据与投影之间二选一**，这是投影最实用的地方——历史查询不用改，新加的 DDL 就能让它们变快。
- **`MATERIALIZE PROJECTION` 是 mutation**，历史数据要重写一遍，大表上代价不低；配合 `mutations_sync = 1` 才能保证命令返回时投影已可用。
- **ClickHouse Cloud 的 GA 意义在合规与运维边界**：SOC 2 Type II、SLA、Marketplace 上架、托管备份与升级，这些才是「敢上生产」的判据，而不是某个新语法。
- **不要指望照抄示例里的列名**：原文查询中的 `symbol` 与建表时的 `name` 并不一致，迁移到自己环境时先对齐列名。

