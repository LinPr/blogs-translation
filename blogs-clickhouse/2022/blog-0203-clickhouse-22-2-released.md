# ClickHouse 22.2 发布

> 原文标题：ClickHouse 22.2 Released
> 原文链接：https://clickhouse.com/blog/clickhouse-22-2-released
> 发布日期：2022-07-12

---

## 核心要点

- 22.2 包含 **2,140** 个新提交、**118** 位贡献者，其中 **41** 位是首次贡献。
- **Projections 转正**：同一张表可以有多份数据表示（不同排序、不同聚合），ClickHouse 自动为查询挑选最合适的 projection；它和主表在同一个 data part 里原子一致更新，这是它与 Materialized View 的本质区别。
- 数据导出可控：`INSERT INTO TABLE FUNCTION` 写 `file` / `s3` / `hdfs` 时，目标文件已存在可以选择追加、覆盖或新建文件，对应 5 个新 setting（如 `s3_truncate_on_insert`、`s3_create_new_file_on_insert`）。
- 新增 `insert_deduplication_token`，允许用外部系统已有的批次 ID 替代自动计算的块哈希，从而精确控制块级去重。
- 新列类型 `EPHEMERAL`：可以写入数据但不落盘，专门用来给 `DEFAULT` / `MATERIALIZED` 列提供计算输入。
- 内存限制拆成硬限额与软限额：`max_memory_usage` 是硬线，`max_guaranteed_memory_usage` 是软线，内存紧张时按"超用比例"杀掉超得最多的查询。

## 导读

这是 22.2 的发布说明，由项目负责人 Alexey Milovidov 以第一人称写就。文章回答的是"这个月度版本里哪些变化值得你升级"——它没有逐条念 changelog，而是挑出 8 个主题讲清楚动机：Projections 从实验特性转正、导出文件的重写策略、自定义去重令牌、`DEFAULT` 关键字、`EPHEMERAL` 列、多磁盘自动修复、软硬内存限额、SQL 里的 shell 风格注释。读完之后你会知道哪些特性可以放心上生产（Projections）、哪些还标着 experimental（软内存限额），以及每项能力背后的设计取舍。

---

我们准备了新的 ClickHouse 版本 22.2。如果你在 2022-02-22 就试过它，那很好；如果没试过，今天就可以试试。这个最新版本包含来自 **118** 位贡献者的 **2,140** 个新提交，其中 **41** 位是新增贡献者：

Aaron Katz, Andre Marianiello, Andrew, Andrii Buriachevskyi, Brian Hunter, CoolT2, Federico Rodriguez, Filippov Denis, Gaurav Kumar, Geoff Genz, HarryLeeIBM, Heena Bansal, ILya Limarenko, Igor Nikonov, IlyaTsoi, Jake Liu, JaySon-Huang, Lemore, Leonid Krylov, Michail Safronov, Mikhail Fursov, Nikita, RogerYK, Roy Bellingan, Saad Ur Rahman, W, Yakov Olkhovskiy, alexeypavlenko, cnmade, grantovsky, hanqf-git, liuneng1994, mlkui, s-kat, tesw yew isal, vahid-sohrabloo, yakov-olkhovskiy, zhifeng, zkun, zxealous, 박동철。

下面说说 22.2 里最有意思的部分……

## Projections 已可用于生产

Projections 允许同一张表里有多种数据表示。例如，你可以把聚合结果和原始数据放在一起；用哪些聚合函数没有限制——`count distinct`、quantile，随便什么都可以。你也可以有多种不同的排序顺序。ClickHouse 会自动为你的查询挑选最合适的 projection，查询因此被自动优化。

Projections 在某种程度上类似于 Materialized Views，后者同样能提供增量聚合和多种排序顺序。但与 Materialized View 不同，projections 与主表是原子、一致地更新的。projection 的数据存在表的同一批 "data part" 里，并与主数据以同样的方式合并。

这个特性由知名 ClickHouse 贡献者 **Amos Bird** 开发。[原型](https://github.com/ClickHouse/ClickHouse/pull/20202)自 2021 年 2 月就有了，2021 年 5 月由 **Nikolai Kochetov** 合入主干代码，当时藏在 experimental flag 后面。在 21 个后续 PR 之后，我们确认它通过了完整的测试集，于是默认启用。

如何用 projections 优化查询的示例见[文档](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid/#speedup-with-projections)。

> 💡 **译注**：投影和物化视图的关键差别在"一致性由谁保证"。物化视图是一条独立的写入链路，主表写入和视图写入是两件事，出问题时会出现主表有新数据而视图没有的窗口；投影则和主表共用同一个 data part，合并时一起被合并，所以要么都生效要么都不生效。代价是投影会放大写入与合并的开销，投影越多，后台 merge 的压力越大。

## 导出数据时控制文件创建与重写

当你用 `INSERT INTO TABLE FUNCTION` 把数据导出到 `file`、`s3` 或 `hdfs`，而目标文件已经存在时，你现在可以控制怎么处理：可以往文件里追加新数据（如果可行）、用新数据覆盖它，或者创建一个名字相近的新文件，比如 `data.1.parquet.gz`。

某些存储系统（如 `s3`）和某些格式（如 `Parquet`）不支持数据追加。在之前的 ClickHouse 版本里，如果你用 Parquet 格式多次往同一个文件插入，最终得到的文件其他系统认不出来。现在你可以在"后续插入直接抛异常"和"多创建几个文件"之间做选择。

因此新增了这些 setting：

```
s3_truncate_on_insert
s3_create_new_file_on_insert
hdfs_truncate_on_insert
hdfs_create_new_file_on_insert
engine_file_allow_create_multiple_files
```

这个特性由 **Pavel Kruglov** [开发](https://github.com/ClickHouse/ClickHouse/pull/33302)。

## 自定义去重令牌

`ReplicatedMergeTree` 和 `MergeTree` 类型的表实现了块级去重。插入一个数据块时会计算它的密码学哈希，如果同一个块此前已经插入过，重复块会被跳过，插入查询仍然算成功。这让插入的 exactly-once 语义成为可能。

在 ClickHouse 22.2 中，你可以提供自己的去重令牌，而不用自动计算的哈希。如果你已经从别的系统拿到了批次 ID 并希望复用，这很有意义。当数据块内容相同、但实际上应该被插入多次时，它也有意义；反过来也一样——当数据块里含随机数据、而你只想按有意义的列去重时同样适用。

这是通过新增 setting `insert_deduplication_token` 实现的。该特性由 **Igor Nikonov** 贡献。

## INSERT 的 DEFAULT 关键字

一个为了 SQL 兼容性的小补充——现在我们允许在 `INSERT INTO ... VALUES` 语句里用 `DEFAULT` 关键字代替具体的值。看起来是这样：

```
INSERT INTO test VALUES (1, 'Hello', DEFAULT)
```

感谢 **Andrii Buriachevskyi** 带来这个特性。

## EPHEMERAL 列

表里的列可以有 `DEFAULT` 表达式，比如 `c INT DEFAULT a + b`。在 ClickHouse 里你也可以用 `MATERIALIZED` 代替 `DEFAULT`，那样这一列总是按给定表达式计算，不允许用户插入数据。而如果你完全不希望这一列被存储、只在被引用时即时计算，可以用 `ALIAS`。

从 22.2 版本开始，新增了一种列类型：`EPHEMERAL` 列。用户可以往这一列插入数据，但列不会存进表里——它是"朝生暮死"的。这种列的用途是为计算其他列提供数据：别的列可以在 `DEFAULT` 或 `MATERIALIZED` 表达式里引用它。

这个特性由 **Yakov Olkhovskiy** 完成。

> 💡 **译注**：`EPHEMERAL` 解决的是"写入时才能算、算完就不必留"的场景。比如上游送来一个 `ts_str String`，你需要把它转成 `ts DateTime64` 存下来，原始字符串没有保留价值；用 `EPHEMERAL` 声明 `ts_str`，再让 `ts` 用 `MATERIALIZED parseDateTime64BestEffort(ts_str)` 引用它，就既能在 `INSERT` 里传字符串，又不会在磁盘上多占一列。

## 多磁盘配置的改进

你可以配置多块磁盘来存 ClickHouse 数据，而不用自己管 RAID，ClickHouse 会自动管理数据放置。

从 22.2 版本开始，ClickHouse 可以在不重启服务的情况下自动修复损坏的磁盘——从副本下载缺失的 part 并放到健康的磁盘上。

这个特性由 **Amos Bird** 实现，并且已经在快手的生产环境使用了超过 1.5 年。

另一项改进是可以给 TTL 的 `MOVE TO DISK/VOLUME` 指定 **IF EXISTS**。这允许副本之间的磁盘配置不一致：一个副本把旧数据移到冷存储，另一个副本则把所有数据都放在热存储上。数据只会在拥有指定磁盘或卷的副本上被移动，所以是 _if exists_。这由 **Anton Popov** 开发。

## 灵活的内存限制

我们把按查询和按用户的内存限制拆成了一对硬限额与软限额。`max_memory_usage` 和 `max_memory_usage_for_user` 是硬限额，内存消耗接近硬限额时会抛异常。另外两个 setting：`max_guaranteed_memory_usage` 和 `max_guaranteed_memory_usage_for_user` 是软限额。

如果还有可用内存，查询被允许使用超过软限额的内存。但一旦出现内存短缺（相对按用户硬限额或服务器总内存消耗），我们就会计算"超用比例"——每个查询相对软限额多用了多少内存——然后杀掉超用最多的查询，让其他查询能跑下去。

简单说，如果你有几百 GB 可用内存，你的查询不会被限制在几 GB RAM 以内。

这个实验性特性由 **Dmitry Novik** 实现，仍在继续开发。

## SQL 里的 shell 风格注释

现在我们允许以 `# ` 或 `#!` 开头的注释，类似 MySQL。带 `#!` 的那种允许编写由 `clickhouse-local` 解释的 "shebang" shell 脚本。

这个特性由 **Aaron Katz** 贡献。非常好。

## 以及更多……

Maxim Kita、Danila Kutenin、Anton Popov、zhanglistar、Federico Rodriguez、Raúl Marín、Amos Bird 和 Alexey Milovidov 为这个版本贡献了大量性能优化。和往常一样，我们对高性能很执着。

22.2 版本的[完整 changelog](https://github.com/ClickHouse/ClickHouse/blob/master/CHANGELOG.md) 见这里，也欢迎跟进[路线图](https://github.com/ClickHouse/ClickHouse/issues/32513)。

---

## 总结

- **Projections 是本次最值得升级的理由。** 它把"多份排序/预聚合表示"做成表的一部分，与主表在同一 data part 内原子一致，查询自动选路；但它会放大写入与合并成本，投影数量要克制。
- **导出行为从"写不进去就报错"变成可配置。** 面对 S3、Parquet 这类不支持追加的组合，`*_truncate_on_insert` 与 `*_create_new_file_on_insert` 决定了是覆盖还是分片；默认行为仍需按你的下游读取方确认。
- **去重不再只能靠自动哈希。** `insert_deduplication_token` 让你复用外部批次 ID，代价是重试语义的责任转移到调用方——令牌给错就会误去重。
- **`EPHEMERAL` 是列定义的第四种形态**，与 `DEFAULT`、`MATERIALIZED`、`ALIAS` 并列：可写入、不落盘、只供其他列计算引用。
- **软内存限额还是 experimental。** `max_guaranteed_memory_usage*` 的行为（按超用比例杀查询）在大集群上需要自己压测，别在生产直接放开。
- 一句话：22.2 的主线是让 ClickHouse 更容易被自动化系统驱动——可编程的去重、可编程的文件落地策略、可编程的内存预算。
