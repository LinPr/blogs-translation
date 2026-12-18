# 你找不到的行，就更新不了：ClickHouse vs PostgreSQL

> 原文标题：You can’t UPDATE what you can’t find: ClickHouse vs PostgreSQL
> 原文链接：https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql
> 发布日期：2025-08-13

---

## 核心要点

- 在相同硬件、相同数据（TPC-H lineitem，scale factor 100，约 **6 亿行**）上，ClickHouse **25.7** 的 SQL 标准 UPDATE 在批量更新上比 PostgreSQL **17.5** 快最多 **4,000×**，单行点更新达到**持平**，缓存命中的点更新也保持**竞争力**。
- 冷跑（清空 OS page cache）批量更新：PostgreSQL 需要 **380–390 秒**才能让变更对查询可见，ClickHouse 只需 **0.09–5.23 秒**；唯一例外是能用主键索引的 update ⑤，差距收窄到 **26×**。
- 热跑（数据全在内存）结论反转：PostgreSQL 在单行点更新上领先，因为 B-tree 每行一个条目可以直接定位；ClickHouse 稀疏主索引每次都要扫完整个 **8,192** 行的 granule，只落后几毫秒。
- 热跑批量更新：PostgreSQL 仍要花几十秒找行，ClickHouse 保持在亚秒级，本数据集上快最多 **700×**。
- 两者的差距根源不是「谁写得更快」，而是**找行的成本**：批量更新的 WHERE 子句过滤的不是主键列，两边都只能全表扫，此时 ClickHouse 的并行扫描 + 列式布局（只读 WHERE 用到的列、只写被更新的列）占绝对优势。
- 对比不是同口径：PostgreSQL 默认把每条语句包进事务上下文、commit 时刷 WAL（`fsync=on`、`synchronous_commit=on`）；ClickHouse 默认不包事务、`fsync_after_insert=false`。结果反映的是各自的默认执行模型，不是事务与持久性的等价比较。

## 导读

这篇要回答一个具体问题：ClickHouse 在 25.7 版本引入高性能的 SQL 标准 UPDATE 之后，它和 PostgreSQL 的 UPDATE 性能到底谁更强。作者没有笼统下结论，而是把测试拆成四格——单行/批量 × 冷跑/热跑，因为胜负在这四格之间会互换：批量更新是 ClickHouse 的主场（找行靠并行全扫），点更新在热缓存下是 PostgreSQL 的主场（B-tree 直接定位）。文章同时对「不是同口径」这件事相当坦诚，明确点出 PostgreSQL 为每条语句付出的隐式事务开销。读完你能得到一个可操作的判断：如果你的更新总是能命中主键、且数据大量驻留内存，Postgres 依然是对的；如果更新是按业务列过滤的大批量变更，找行成本会主导一切。

> **TL;DR**
>
> · 在相同硬件和数据上，ClickHouse 的批量 UPDATE 快最多 **4,000×**，单行更新达到**持平**，缓存命中的点更新保持**竞争力**。
>
> · 为什么重要：批量更新在 OLTP 负载中很常见，ClickHouse 的列式设计 + 并行能力让它们快得多。
>
> · 注意事项：PostgreSQL 默认完全事务化，ClickHouse 不是。结果反映的是各自的默认执行模型，而非相同的保证。

PostgreSQL 是世界上最流行的开源 [OLTP 数据库](https://clickhouse.com/resources/engineering/oltp-vs-olap)。

一个合理的假设是：当开发者考虑 UPDATE 性能时，他们想到的基准大概就是 PostgreSQL 立下的那条线。

相比之下，ClickHouse 是世界上最流行的开源 OLAP 数据库。

ClickHouse 定义了 OLAP 性能的预期，但它的 OLTP 潜力常被低估。

2025 年 7 月，[ClickHouse v25.7 为 ClickHouse 带来了高性能的 SQL 标准 UPDATE](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)。

很自然地，我们想知道 ClickHouse 与最强的对手相比处在什么位置。**ClickHouse 的 UPDATE 能跟 Postgres 的 UPDATE 打成平手吗？**

本文先看冷跑——那是没有任何数据被缓存时的压力测试场景，然后再用热跑补齐，因为热跑更能反映索引和缓存命中率都很高的日常负载。

## 拿 PostgreSQL 和 ClickHouse 比较并不是同类对比

在上一篇文章里，[我们对新的高性能 SQL 标准 UPDATE 和其它 ClickHouse 更新方式做了基准测试](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)。这次出于好奇，我们在相同硬件和相同数据上，对 PostgreSQL 跑了同一套基准。

我们聚焦两件 OLTP 里的常见事：单行更新，以及在经典 orders 数据集上的批量变更。这些测试揭示出更新速度在多大程度上取决于「能否高效地找到行」——而这正是 ClickHouse 从分析型基因里继承来的强项。

在进入数字之前，我们要先承认一件事：PostgreSQL 与 ClickHouse 的对比不是同类对比。

两者都能执行 UPDATE，但它们的执行模型存在差异，而这些差异在解读结果时很关键。

> **TL;DR：** PostgreSQL 默认把每条语句包进完全事务化的上下文，并在 commit 时刷 WAL；ClickHouse 不这么做。这意味着这些结果并不是事务性能或持久性性能的精确度量。不过，它们仍然是观察两个系统在各自原生执行模型下如何处理更新负载的一次有趣且相关的尝试。

PostgreSQL 和 ClickHouse 也许都执行 UPDATE 语句，但方式并不相同。它们在隔离性上思路相近，都用 **Multi-Version Concurrency Control（MVCC）**，但在事务处理、提交语义和持久性保证上不同。

这个差异在解读基准结果时很重要。

### Multi-Version Concurrency Control（MVCC）

PostgreSQL 和 ClickHouse 都用 [MVCC](https://en.wikipedia.org/wiki/Multiversion_concurrency_control)，让读和写可以并行而不互相阻塞。每个查询看到的都是它开始那一刻数据的**一致快照**，这意味着：

* 读方永远看不到并发更新产生的部分变更。

* 读方和写方不会互相阻塞。

* 数据永远不会被原地覆盖；系统创建新版本，旧版本会保留到不再有查询需要它为止。

具体表现如下：

**PostgreSQL**

1. 创建一个包含更新后数据的**新行版本**。

2. 保留旧版本，直到所有读旧版本的查询结束。

3. 稍后通过 **[VACUUM](https://www.postgresql.org/docs/current/sql-vacuum.html)** 清除旧版本。

**ClickHouse**

1. 创建一个包含更新值的**新 [data part](https://clickhouse.com/docs/parts)（[patch](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-parts-work)）**。

2. [保留旧 data part，直到所有读旧 part 的查询结束](https://clickhouse.com/blog/clickhouse-release-25-06#single-snapshot-for-select)。

3. 在[后台 merge](https://clickhouse.com/docs/merges) 期间把更新合并进源 data part，并丢弃旧版本。

> 单就隔离性而言，PostgreSQL 和 ClickHouse 的行为非常相似；两者都确保更新进行中时读方看到一致的快照。

### 事务、提交与回滚

分歧从这里开始：

**PostgreSQL**

* *每一条*语句，哪怕只是单个 UPDATE，都在**[事务上下文](https://www.postgresql.org/docs/current/tutorial-transactions.html)**中运行。

* 如果你没有显式开启事务，它仍然会把语句包进一个**隐式事务**（BEGIN → 执行 → COMMIT）。

* 为了持久性和崩溃恢复，在触碰表之前先把所有变更写入**预写日志（[WAL](https://www.postgresql.org/docs/current/wal-intro.html)）**。

* **COMMIT** 让变更可见；**ROLLBACK** 在提交前丢弃变更，并把旧行版本标记为无效、等待后续清理。

**ClickHouse**

* MergeTree 表上的单条 insert 和 update [是](https://clickhouse.com/docs/guides/developer/transactional#case-1-insert-into-one-partition-of-one-table-of-the-mergetree-family)**原子、一致、隔离且持久的**，只要它们被打包成单个 block 插入，就作为整体生效。

* 默认不会把每条语句包进事务。

* 支持**实验性**的[多语句事务](https://clickhouse.com/docs/guides/developer/transactional#transactions-commit-and-rollback)，带显式的 BEGIN、COMMIT 和 ROLLBACK（ClickHouse Cloud 中尚不可用）。

> PostgreSQL 默认完全事务化，这带来**每条更新语句的额外开销**。ClickHouse 不做额外的记账，除非你显式开启事务（实验特性，ClickHouse Cloud 中尚不可用）。

### 持久性与刷盘策略

系统在这里再次分道，这次是在如何保证持久性、如何处理刷盘上。

PostgreSQL：

* 默认 `fsync` = `on`、`synchronous_commit` = `on` → 每次 commit 都把 WAL 刷到磁盘。

* 增加延迟，但即使操作系统崩溃也能保证持久性。

ClickHouse：

* 默认 `fsync_after_insert` = `false` → 依赖 OS page cache，part 是原子的但没有立即刷盘。

* 插入/更新更快，但即时持久性更弱；可以设置 `fsync_after_insert = 1` 获得更强的保证。

> 对基准的影响：结果反映的是默认的持久性/刷盘设置。你可以调整这些开关来改变绝对耗时，但相对模式（按行更新与按列更新的成本）才是主导因素。

> 💡 **译注**：这三节（MVCC、事务、刷盘）不是背景铺垫，而是读这张成绩单的「使用说明」。PostgreSQL 的每条 UPDATE 都要额外付出 BEGIN、WAL 写入、commit 时 fsync 三类固定成本，这些成本在单行更新上占比很大；ClickHouse 走的是「写一个新 part，靠 MVCC 让读者看到新值，物理合并留给后台」的路径，所以它把成本结构从「每语句固定开销」换成了「定位行 + 写列文件」。换句话说，你看到的倍数差异里，有相当一部分不是算法快慢，而是两套耐久性契约的价差。要严格同口径比较，得让 ClickHouse 开 `fsync_after_insert=1`、并让 PostgreSQL 关掉 `synchronous_commit`，而原文没有做这个实验，作者也如实说明了。

在理解了关键的执行模型差异之后，我们来看看如何把两套系统放到测试台上。

## 数据集与基准设置

在我们上一篇关于 ClickHouse 快速更新的[博客](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)中，我们详细介绍了数据集、schema 和设置。这里快速回顾要点，以便把重点放在新的 ClickHouse–PostgreSQL 对比上。

### 数据集

我们使用 [TPC-H](https://clickhouse.com/docs/getting-started/example-datasets/tpch) 的 lineitem 表，它建模的是客户订单中的明细项。对更新而言这是经典的 [OLTP](https://clickhouse.com/resources/engineering/oltp-vs-olap) 风格场景，因为数量、价格或折扣在初次插入之后都可能变化。

#### ClickHouse

```sql
CREATE TABLE lineitem (
    l_orderkey       Int32,
    l_partkey        Int32,
    l_suppkey        Int32,
    l_linenumber     Int32,
    l_quantity       Decimal(15,2),
    l_extendedprice  Decimal(15,2),
    l_discount       Decimal(15,2),
    l_tax            Decimal(15,2),
    l_returnflag     String,
    l_linestatus     String,
    l_shipdate       Date,
    l_commitdate     Date,
    l_receiptdate    Date,
    l_shipinstruct   String,
    l_shipmode       String,
    l_comment        String)
ORDER BY (l_orderkey, l_linenumber);
```

#### PostgreSQL

```sql
CREATE TABLE lineitem
(
  l_orderkey          INT,
  l_partkey           INT,
  l_suppkey           INT,
  l_linenumber        INT,
  l_quantity          DECIMAL(15,2),
  l_extendedprice     DECIMAL(15,2),
  l_discount          DECIMAL(15,2),
  l_tax               DECIMAL(15,2),
  l_returnflag        CHAR(1),
  l_linestatus        CHAR(1),
  l_shipdate          DATE,
  l_commitdate        DATE,
  l_receiptdate       DATE,
  l_shipinstruct      CHAR(25),
  l_shipmode          CHAR(10),
  l_comment           VARCHAR(44),
  PRIMARY KEY (l_orderkey, l_linenumber)
);
```

#### 主键与索引

两个数据库都使用 [TPC-H 官方复合主键](https://www.tpc.org/TPC_Documents_Current_Versions/pdf/TPC-H_v3.0.1.pdf) `(l_orderkey, l_linenumber)`。

* 在 **PostgreSQL** 中，这会默认创建一个 **[B-tree 索引](https://www.postgresql.org/docs/current/indexes-types.html#INDEXES-TYPES-BTREE)**。

* 在 **ClickHouse** 中，它会在相同列上创建一个**[稀疏主索引](https://clickhouse.com/docs/primary-indexes)**。

两种情况下，索引都确保所有在这两列上带谓词的查询能快速定位到匹配行，从而同时加快更新和读取。

#### 数据规模

我们使用该表的 **scale factor 100** 版本，约 **6 亿行**（来自约 **1.5 亿**订单的约 6 亿明细项），在 ClickHouse 中占磁盘 **约 30 GiB**，在 PostgreSQL 中占 **约 85 GiB**。

### 测试环境

#### 硬件与操作系统

我们使用一台 **AWS m6i.8xlarge** EC2 实例（32 核、128 GB 内存），配 **gp3 EBS 卷**（16k IOPS，最大吞吐 1000 MiB/s），运行 **Ubuntu 24.04 LTS**。

#### ClickHouse 版本

所有测试都使用 **ClickHouse 25.7**，默认安装，未做任何优化调整。

#### PostgreSQL 版本

我们使用 **PostgreSQL 17.5**，并[以优化过的配置安装](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/scripts/benchmark.sh#L15)。

### 基准方法

我们通过在每个更新之前清空 OS 级 page cache 来测量**冷更新耗时**。这迫使数据库从存储加载受影响的行并从头应用变更，不借助缓存数据或先前的读取。结果得到的是**上界（最坏情况）延迟**数字。热缓存测量更难公平比较，因为 PostgreSQL 和 ClickHouse 缓存与复用数据的方式不同。

**更新**：为了给出更完整的图景，我们现在同时报告**冷跑**和**热跑**。冷跑压 I/O、突出最坏情况延迟；热跑则模拟数据已在内存中的典型负载。

### 自己动手复现

你可以在 GitHub 上用[基准脚本](https://github.com/ClickHouse/examples/tree/main/blog-examples/UPDATEBench)复现全部结果。

我们先从小处开始，看点更新——一次改一行——然后再推进到多行批量变更。

## 单行（点）更新

我们从 [10 条标准 SQL UPDATE 语句](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/scripts/updates-point.sql)开始，每条都通过[主键](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql#primary-key-and-indexing)定位单行。这些更新在 ClickHouse 和 PostgreSQL 中都按顺序依次执行。

### 更新延迟

对每条更新，图表展示从发出 UPDATE 到变更对查询可见的[冷跑](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql#benchmark-methodology)时间。`Cols upd` 列表示该语句更新了 16 个表列中的多少列。

![Blog-updates Part 4.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_4_001_1ee0bc6501.png)

*（上图背后的原始基准结果见 [PostgreSQL](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/results/cold_point.json) 与 [ClickHouse](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/clickhouse/results/update_timings_sequential_lightweight_p20_COLD_POINT.json)。）*

在这些点更新中，ClickHouse 始终更快完成，这是个非常令人满意的结果。不过我们要再次强调，Postgres 承担了把每条语句包进事务上下文的额外开销，而 ClickHouse 没有。

基于此，我们的主要结论是：

1. Postgres 真的很快！

2. ClickHouse 的 UPDATE 开局强劲，在不需要事务的场景下表现很好。

3. 当前性能已经足够好，以至于如果 ClickHouse 将来把事务投入生产支持，在一个更严格同口径的比较中我们很有希望与 Postgres 持平。

另一个有意思的点是，两个系统定位单行的方式不同：PostgreSQL 用每行一个条目的 B-tree 索引直接定位目标行。ClickHouse 的稀疏主索引先找出可能包含目标的[行块](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing)（默认 **8,192** 行），然后[并行搜索块内所有行](https://clickhouse.com/docs/optimize/query-parallelism)。

![PostgreSQL 的 B-tree 每行一个条目可直接定位目标行，ClickHouse 的稀疏主索引只能先定位 8192 行的 granule 再并行扫描——这就是点更新与批量更新胜负手互换的根本原因。](/images/posts/clickhouse/blog-0892-update-performance-clickhouse-vs-postgresql/01-compare.svg)

对大多数负载来说，更新本身不是终点，真正的关键在于接下来发生什么。在真实的仪表盘和报表里，更新后的值必须立刻反映到下游查询中。所以接下来我们看两个数据库在这些更新之后立即执行的分析查询上表现如何。

### 更新后的查询延迟

我们使用 **[10 条典型分析查询](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/scripts/analytical_queries.sql)**，它们都会立刻受益于更新后的数据。这些查询覆盖常见的仓库式模式，例如：

* **收入与毛利重算** —— 比如计算某个给定发货模式的净收入。

* **过滤子集上的聚合** —— 比如统计带特定注释或状态的订单的平均折扣与税额。

* **运营计数** —— 比如统计以特定方式或特定指示发货的订单数。

* **即席排查** —— 比如抽样匹配某个注释子串的行。

这些查询代表了用户期望变更后立刻反映到事实数据上的那类**实时仪表盘与分析报表**。

这些查询与那 10 条更新一一配对：每次更新之后，运行它配对的查询。每个查询至少会触碰被更新的行与列，但为了贴近真实分析，很多查询会扫描更大范围的数据。

下图展示在每次单行 UPDATE 之后，全部 10 个查询的[冷跑](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql#benchmark-methodology)查询耗时：

![Blog-updates Part 4.002.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_4_002_d6353471d4.png)

*（上图背后的原始基准结果见 [PostgreSQL](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/results/cold_point.json) 与 [ClickHouse](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/clickhouse/results/update_timings_sequential_lightweight_p20_COLD_POINT.json)。）*

对 ClickHouse，我们展示的是**物化之前（Before materialization）**的状态——查询通过 *[patch-on-read](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-on-read-works)* 立刻看到更新值，不必等待后台 merge。

ClickHouse 在这里始终快得多，这并不太意外：这些是*大数据集上的分析查询*，正是 ClickHouse 的主场。关键结论是更新阶段对它的拖累极小：无论更新是刚应用还是已完全合并，查询性能都保持高且可预测。

![ClickHouse UPDATE 的执行路径：新值写成 patch part 后立即通过 patch-on-read 对查询可见，与源 data part 的物理合并由后台 merge 异步完成。](/images/posts/clickhouse/blog-0892-update-performance-clickhouse-vs-postgresql/02-flow.svg)

单行更新是 OLTP 的基准线，它衡量每个引擎定位并修改单条记录的速度。但很多运营变更触及的数据片要大得多，所以接下来我们看批量更新。

## 批量更新（多行变更）

我们用与单行更新测试相同的 [10 条标准 SQL UPDATE 语句](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/scripts/updates-bulk.sql)，但修改了谓词，使它们不再按主键定位单行，而是匹配**几十、几百乃至几十万行**——这是 orders 表中非常常见的 OLTP 模式。

这类批量更新的典型原因包括：

* **修正数据录入错误** —— 修正某日某数量范围内所有订单的折扣、税额或价格。

* **调整订单状态** —— 响应业务事件，修改退货标记、发货方式或行状态。

* **应用策略或价格变更** —— 为某个供应商、合同或活动重新定价。

* **处理特例批量动作** —— 基于 commit date、数量等过滤条件，把订单标记为「优先」「延保」或「退货」。

这些场景在生产 OLTP 负载中很常见：运营变更往往要作用在大批被过滤出的子集上，而不是一次一行。

### 更新延迟

对 10 条批量 UPDATE 中的每一条（我们在 ClickHouse 和 PostgreSQL 中都按顺序执行），图表测量从发出 UPDATE 到其变更对查询可见的[冷跑](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql#benchmark-methodology)时间。`Rows upd` 和 `Cols upd` 列表示每条语句更新了多少行、以及 16 个表列中的多少列。

![Blog-updates Part 4.003.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_4_003_7338308ff0.png)

*（上图背后的原始基准结果见 [PostgreSQL](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/results/cold_bulk.json) 与 [ClickHouse](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/clickhouse/results/update_timings_sequential_lightweight_p20_COLD_BULK.json)。）*

一开始这些结果看起来有点怪……但它们其实说得通。除了 update ⑤，[这些批量更新](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/scripts/updates-bulk.sql)没有一条能用上[主键索引](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql#primary-key-and-indexing)，因为它们的 WHERE 子句过滤的是主键之外的列。（两个系统都可以加额外索引，但 16 个列的情况下要覆盖所有组合并不现实，尤其是即席的批量更新——建索引可能比更新本身还慢。）

在这些情况下，真正的成本不是写变更，而是找行。也就是说要端到端扫表。

对 PostgreSQL，在这个数据集上要让变更可见需要 **380–390 秒**。ClickHouse 扫描同样的数据只需 **0.09–5.23 秒**，快最多 **4,000×**。这个优势来自[高度并行的处理](https://clickhouse.com/docs/optimize/query-parallelism)和[列式布局](https://clickhouse.com/docs/intro#row-oriented-vs-column-oriented-storage)——只读 UPDATE 的 WHERE 子句用到的列，并且只为被更新的列写值。

[update ⑤](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/scripts/updates-bulk.sql#L5) 是唯一的例外：两个系统都用索引直接跳到匹配行，差距收窄到「只有」**26×**。但在其它所有情况下，当两边都必须全扫时，ClickHouse 的原始扫描速度把「更新可见」的延迟压在低位，即使变更量巨大。

> 在 OLTP 负载中，你无法更新你没能定位到的行，而快速定位大量行需要分析型引擎的马力。

不过，应用更新只是第一步。第二步是你多快能对更新后的数据跑分析——而这往往正是你做出变更的全部理由。我们来看看在批量更新之后立即跑代表性分析查询时，两套系统的表现。

### 更新后的查询延迟

我们使用与之前相同的 **[10 条典型分析查询](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/scripts/analytical_queries.sql)**，同样与 10 条更新一一配对：每次更新之后，运行它配对的查询。每个查询至少会触碰被更新的行与列，但为了贴近真实分析，很多查询会扫描更大范围的数据。

下一张图展示在每次批量行 UPDATE 之后，全部 10 个查询的[冷跑](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql#benchmark-methodology)查询耗时：

![Blog-updates Part 4.004.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_4_004_da3420b9b0.png)

*（上图背后的原始基准结果见 [PostgreSQL](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/results/cold_bulk.json) 与 [ClickHouse](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/clickhouse/results/update_timings_sequential_lightweight_p20_COLD_BULK.json)。）*

和前面一样，不出意外，在相同硬件、相同数据集上，对那些会立刻受益于更新数据的典型分析查询，ClickHouse 始终比 PostgreSQL 快得多。

但冷跑只讲了故事的一半。为了完整，我们来看热跑：数据已在缓存中的更新，会浮现出不同的取舍。

## 热跑结果：故事的另一面

本文的第一个版本聚焦**冷跑**：在没有缓存数据的情况下执行查询。冷跑结果作为压力测试很有价值，因为它突出了系统在 I/O 和大批量更新处理上的差异。

不过我们也收到了有价值的反馈：在典型的 **OLTP 负载**中，冷跑很少见。索引和缓存命中率常常高于 **99%**，这意味着大多数更新是在数据已在内存中的**热条件**下运行的。

为了给出更完整的图景，我们也把**热跑结果**加进了基准。这样既能比较诊断性的「最坏情况」，也能比较日常负载的「现实基线」。

为了保持可比性，我们沿用之前的图表顺序：先单行（点）更新，再批量更新，这次看热条件。

### 单行（点）更新 —— 更新延迟与更新后的查询延迟

对每条更新，图表展示从发出 UPDATE 到变更对查询可见的*热*延迟，此时所有数据已缓存在内存中。和之前一样，**Cols upd** 列表示该语句更新了 16 个表列中的多少列。

![Blog-updates Part 4.005.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_4_005_4a7fed56c6.png)

*（上图背后的原始基准结果见 [PostgreSQL](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/results/hot_point.json) 与 [ClickHouse](https://github.com/ClickHouse/examples/blob/main/blog-examples/UPDATEBench/clickhouse/results/update_timings_sequential_lightweight_p20_HOT_POINT.json)。）*

在热跑中数据已缓存到内存，PostgreSQL 领先。尽管每条语句仍然要付出被包进完整事务的代价，它的行级 B-tree 索引给了它决定性优势：可以直接定位并更新行，不必扫描一个行块。

ClickHouse 依然很快，更新稳定在个位数毫秒内完成，但在这些内存场景下略落后于 PostgreSQL。这个差距反映了执行模型的不同：ClickHouse 的稀疏主索引每次都必须扫完整个行块（默认 **8,192** 行），即使数据已热在内存里。

主要结论是：

* PostgreSQL 在热点更新上胜出，尽管有事务开销。数据一旦缓存，它的索引结构让行查找极其高效。

* ClickHouse 只落后几毫秒，仍提供出色的 OLTP 风格延迟。

* 两者在这里都表现很好，但架构取舍看得很清楚：PostgreSQL 为事务型点更新做了优化，ClickHouse 的设计偏向分析型负载，却仍能紧咬比分。

下图展示每次单行 UPDATE 之后全部 10 个查询的热跑耗时：

![Blog-updates Part 4.006.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_4_006_fa62020526.png)

*（上图背后的原始基准结果见 [PostgreSQL](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/results/hot_point.json) 与 [ClickHouse](https://github.com/ClickHouse/examples/blob/main/blog-examples/UPDATEBench/clickhouse/results/update_timings_sequential_lightweight_p20_HOT_POINT.json)。）*

对 PostgreSQL 和 ClickHouse 来说，热跑查询耗时都低于冷跑，因为数据已缓存。但相对表现不变：和冷跑结果一样，在相同硬件与数据集上跑那些立刻消费更新数据的典型分析查询时，ClickHouse 始终比 PostgreSQL 快得多。

### 批量更新 —— 更新延迟与更新后的查询延迟

对 10 条批量 UPDATE 中的每一条，图表展示从发出 UPDATE 到其变更对查询可见的热跑时间。Rows upd 和 Cols upd 列表示每条语句更新了多少行、以及 16 个表列中的多少列。

![Blog-updates Part 4.007.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_4_007_8910a82d40.png)

*（上图背后的原始基准结果见 [PostgreSQL](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/results/hot_bulk.json) 与 [ClickHouse](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/clickhouse/results/update_timings_sequential_lightweight_p20_HOT_BULK.json)。）*

在数据已缓存的热跑中，PostgreSQL 和 ClickHouse 完成批量更新都比冷跑更快。但相对图景没有变化：PostgreSQL 仍要花几十秒定位行，而 ClickHouse 的并行扫描把更新保持在亚秒级，在这个数据集上快最多 **700×**。

下图展示每次批量行 UPDATE 之后全部 10 个查询的热跑耗时：

![Blog-updates Part 4.008.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_4_008_951839272d.png)

*（上图背后的原始基准结果见 [PostgreSQL](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/postgresql/results/hot_bulk.json) 与 [ClickHouse](https://github.com/ClickHouse/examples/blob/ec031e87ec602da81fb844d81757ee9f1e912b57/blog-examples/UPDATEBench/clickhouse/results/update_timings_sequential_lightweight_p20_HOT_BULK.json)。）*

数据缓存之后，两套系统的查询耗时都比冷跑更快。模式依然成立：在相同硬件上，对那些立刻使用更新数据的分析查询，ClickHouse 始终比 PostgreSQL 快得多。

综合来看，这些测试表明 ClickHouse 不仅能快速应用变更，还能让变更立刻对分析查询有用——在偏 OLTP 的场景里，这是个少见的组合。

## 结论

高性能的 SQL 标准 UPDATE 在列式存储和分析型数据库中是个罕见特性。它们对分析型负载极为有益，也是迈向支持 OLTP 风格负载最难的一道台阶之一。

当我们开始为 ClickHouse 构建 UPDATE 时，目标并不是「打败 Postgres」。现在也不是。但我们非常自豪这份努力得到了如此有说服力的回报：单行更新与 PostgreSQL 持平，批量更新最高快 **4,000×**。

冷跑暴露了两个系统处理大扫描时的巨大差异：ClickHouse 在批量更新上快最多 **4,000×**。热跑确认了取舍：凭借 B-tree 索引，PostgreSQL 在缓存点更新上胜出，但 ClickHouse 在分析查询上仍快得多，甚至在单行 OLTP 风格更新上也能守住阵地。

我们知道 Postgres 提供了 ClickHouse 目前尚不具备的完整事务语义，但话别说死。我们看不出 ClickHouse 未来不支持事务的任何理由。

而且我们学到了一个也许本该显而易见的事实：
你找不到的行，就更新不了——而 ClickHouse 找得快。

## 总结

- **胜负取决于「找行」而非「写值」**：批量更新的 WHERE 过滤的不是主键列时，两边都得全表扫，这是 ClickHouse 并行 + 列式布局拿到 4,000× 的地方；一旦能命中索引（update ⑤），差距立刻收窄到 26×。
- **四格结论要分开记**：单行冷跑 ClickHouse 略胜、单行热跑 PostgreSQL 胜（几毫秒级）、批量冷跑 4,000×、批量热跑 700×。笼统说「ClickHouse 比 Postgres 快」是不准确的。
- **不是同口径**：PostgreSQL 每条语句都付隐式事务 + commit 刷 WAL 的固定成本，ClickHouse 默认不包事务、`fsync_after_insert=false`。倍数差异里有一部分是耐久性契约的价差，不是纯算法差异。
- **稀疏索引的固有代价**：ClickHouse 稀疏主索引粒度是 8192 行的 granule，即使数据在内存里也要扫完整个块，所以点更新永远不可能像 B-tree 那样「一击命中」。这是设计选择，不是待修 bug。
- **适用边界**：更新总是命中主键、数据高度驻留内存的纯 OLTP 场景，PostgreSQL 仍是对的；按业务列做大批量变更的场景，找行成本会主导一切，ClickHouse 优势明显。
- **一句话**：`patch-on-read` 让 ClickHouse 的更新无需等待后台 merge 就对查询可见，这是它能同时做到「更新快」和「更新后查询也快」的关键机制。
