# 我们如何为 ClickHouse 列式存储打造快速 UPDATE（一）：专用引擎

> 原文标题：How we built fast UPDATEs for the ClickHouse column store – Part 1: Purpose-built engines
> 原文链接：https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines
> 发布日期：2025-07-21
> 原文作者：Tom Schreiber

---

## 核心要点

- ClickHouse 不实现原地行级更新，而是**把更新当作插入**：写入一条新版本行，由后台 merge 决定谁留下。
- 三个专用引擎各管一类语义：`ReplacingMergeTree` 按排序键保留最新版本，`CoalescingMergeTree` 支持只写变更列的**部分更新**，`CollapsingMergeTree` 用 `+1`/`-1` 两行相消实现删除，并且**可以改排序键**。
- 这套机制之所以便宜，是因为 part 是**不可变且已按排序键排好**的，两个 part 归并只需一次线性扫描——不重排、不随机读、不用临时缓冲。
- 代价是**最终一致**：merge 落后于写入时，查询要加 `FINAL` 在内存里即时归并；`FINAL` 经过多年优化，但仍是额外开销。
- 三个引擎天然支持 UPSERT，并省掉了 `MERGE` 语句的啰嗦；但用户必须自己理解 merge、排序键与引擎行为，这正是 Part 2 引入 SQL 式 UPDATE 的动机。

## 导读

列式存储天生不擅长行级更新：每个列单独成文件，改一行要碰多个文件。ClickHouse 的解法是绕开这个问题——不修改旧行，而是插入新版本，把清理推迟到后台 merge。这篇文章是第一篇，讲 `ReplacingMergeTree`、`CoalescingMergeTree`、`CollapsingMergeTree` 三个专用引擎各自如何表达更新、部分更新和删除，以及为什么它们在高吞吐写入场景下依然是最优选择。读完你会理解 part 与 merge 的基本模型、`FINAL` 为什么必要，以及这套「插入即更新」的语义和传统行存更新究竟差在哪里。

---

> **TL;DR**
>
> ClickHouse 通过把更新当作插入，绕开了行级更新的性能难题。在这轮更新深潜的第一篇里，我们探索让这条路变快的专用引擎。
>
> 在第二篇中，我们会展示如何在不牺牲性能的前提下，把 SQL 式 UPDATE 带给 ClickHouse。

**本系列文章：**

- **本篇：专用引擎**——了解 ClickHouse 如何借助 ReplacingMergeTree、CollapsingMergeTree、CoalescingMergeTree 这类基于插入的引擎，绕开缓慢的行级更新。

- **[第 2 部分：声明式 SQL 式 UPDATE](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)**——探索我们如何用 patch part 以极小的开销把标准 UPDATE 语法带给 ClickHouse。

- **[第 3 部分：基准测试](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)**——看它到底有多快。我们对每种方案都做了基准测试，包括声明式 UPDATE，最高达到 **1,000 倍加速**。

- **[附加篇：ClickHouse vs PostgreSQL](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql)**——我们在相同硬件与数据上把 ClickHouse 新的 SQL UPDATE 与 PostgreSQL 正面对比：点更新持平，批量变更最高快 **4,000 倍**。

## 不用 UPDATE 也能让更新很快

**列式存储本来就不是为行级更新设计的。**

ClickHouse 也不例外：它为规模化的速度而生，针对快速插入和极快的分析做了优化，而不是为修改单行。

但真实世界的负载并不总按规矩出牌。

ClickHouse 用户经常要处理快速变化的数据：**IoT（传感器读数）**、**电商（订单与库存）**、**金融（支付状态）**、**游戏（玩家状态）**、**CRM/HR（用户或员工档案）**——这些数据需要被更正、更新或删除。与其把缓慢的 UPDATE 操作硬塞进一个为大读取设计的系统，我们走了另一条路：

> **我们把更新问题绕开了：把更新当作插入来处理。**

这不是权宜之计，而是刻意的设计选择。**ReplacingMergeTree**、**CoalescingMergeTree**、**CollapsingMergeTree** 这类引擎让 ClickHouse 通过写入新行而不是修改已有行来处理更新和删除。它们利用了 ClickHouse 的高插入吞吐和后台 merge 过程，避开了原地更新的性能惩罚。

这些引擎**至今仍在规模化场景中解决真实问题，往往也是高写入、快速变更负载的最佳选择**。它们同时启发了下一代更新机制，所以理解它们如何工作，也有助于解释 ClickHouse 如何让 SQL 式更新同样变快。

**本系列的内容**

- **本篇（第 1 部分）**，我们探索专用引擎如何工作，以及它们为什么仍然如此有效。

- **[第 2 部分](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)**，转向声明式的标准 SQL UPDATE，由一种叫 **patch part** 的新机制驱动。

- **[第 3 部分](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)**，我们对所有方案做基准测试，看它们各自的排名。

要理解 ClickHouse 如何让更新变快，最好先搞清楚：为什么更新在列式存储里本来就难。

## 为什么更新在列式存储里很难

在数据库系统里，更新与分析是两股相反方向的力；对一边快的东西，对另一边往往就慢。

**在行存里**（比如 PostgreSQL 或 MySQL）：

- 每一行在磁盘上连续存储。

- 这让**更新很容易**，你可以原地覆写一行。

- 但**分析查询会受损**：哪怕你只需要两列，整行也必须被[加载](https://en.wikipedia.org/wiki/Page_(computer_memory))进内存。

**在列存里**（比如 ClickHouse）：

- 每一列存在单独的文件里。

- 这让**分析快得惊人**，只读你查询涉及的列。

- 但**更新更难**，因为每列单独存储，修改一行意味着碰到多个文件并重写其中的片段。

这个取舍长期使高效的行级更新成为列式系统的难题。

先看 ClickHouse 的第一个解法：用专用引擎换一种方式处理更新——干脆避开更新。

## 插入太快了，于是我们把更新变成插入

核心想法很简单：ClickHouse 特别针对插入负载做了优化。**因为没有需要加锁或更新的全局结构**（例如全局的 B++ 索引），[插入是完全隔离的](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-concurrent-inserts-are-isolated-from-each-other)，可以并行执行而互不干扰，并以全速落盘（在某套生产环境里达到[每秒超过 10 亿行](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse#proving-the-system-at-scale)）。这也意味着**无论表增长到多大，插入性能都保持不变**。此外，插入保持**轻量**：所有额外工作，比如解析记录更新，都被**解耦**并[推迟到后台 merge](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-merge-time-computation)。

> **诀窍在于：** 因为插入又快又高效，ClickHouse 可以把更新（甚至删除）当作又一批插入来处理。

在 IoT 这类高吞吐场景里，经典的 SQL 式 UPDATE 可能很低效：即使在典型的 RDBMS 中，一次 UPDATE 也需要定位到旧状态所在的行、重写它，而且常常要锁定或重写超出必要范围的数据。

有了 `ReplacingMergeTree`、`CoalescingMergeTree`、`CollapsingMergeTree` 这类专用引擎，ClickHouse 改用一种更高效的「只插入」模型，完全跳过「定位旧状态所在行」这一步。**连更新和删除都表达为快速、轻量的插入**，真正的数据修改稍后由后台 merge 完成。

> **为什么效果这么好**：ClickHouse 本来就在持续把较小的[数据 part](https://clickhouse.com/docs/parts) 在后台[合并](https://clickhouse.com/docs/merges)成更大的 part——名字里就写着，*MergeTree*。这些 merge 把相关数据读进内存、合并、再写出一个新的 part。既然引擎本来就在做这件事，在 merge 期间处理更新或删除只增加极小的开销。只保留一行最新版本、或删掉一个已取消的行，几乎不花钱。

这条轻量的*插入加合并*路径之所以可行，完全取决于 ClickHouse 如何在磁盘上组织数据：划分成有序、不可变的数据 part，并在后台持续合并。

![把 UPDATE 变成 INSERT 的写入路径：写入侧不定位旧行、不加锁，版本选择与清理全部推迟到后台 merge。](/images/posts/clickhouse/blog-0893-updates-in-clickhouse-1-purpose-built-engines/01-flow.svg)

## 理解 part 与 merge

要理解 ClickHouse 如何让更新变快，也想跟得上本篇（以及下一篇）的图和机制，你需要知道一切建立在什么之上：**part**。

### 插入会创建有序且不可变的 part

每次向 ClickHouse 表插入数据，都会在磁盘上写成一个自包含的、**不可变**的[数据 part](https://clickhouse.com/docs/parts)。

每个 part 都包含行（按列存储），命名则反映它在插入与合并历史中的位置。例如，下面这次插入写入一张初始为空的 `orders` 表，列包括 `order_id`、`item_id`、`quantity`、`price` 和 `discount`：

```sql
INSERT INTO orders VALUES
    (1001, 'kbd',   10, 45.00, 0.00),
    (1001, 'mouse',  6, 25.00, 0.00);
```

ClickHouse 会创建一个名为 `all_1_1_0` 的新 part：

![Blog-updates Part 1.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_1_001_89d48bf1d2.png)

在 part 内部，**行在磁盘上是按表的排序键物理有序的**，本例中是 `(order_id, item_id)`。MergeTree 表里的每个 part 都是如此，这对 ClickHouse 能在没有随机 I/O、无需重新排序的情况下高效 merge part 至关重要。

### 如何读懂 part 名称

每个 part 名称都遵循 `partition_minBlock_maxBlock_mergeLevel` 格式。本例中：

- all —— [分区](https://clickhouse.com/docs/partitions) ID（此处是默认值）

- 1 —— part 中的**最小 block 号**（下文解释）

- 1 —— part 中的**最大 block 号**（同样下文解释）

- 0 —— [merge level](https://clickhouse.com/docs/merges#what-are-part-merges-in-clickhouse)（0 = 初始插入，数值越大表示经过合并）

### part 里面是什么

在底层，这个 part 是磁盘上一个名为 `all_1_1_0` 的文件夹。它包含表中每列一个文件：`order_id`、`item_id`、`quantity`、`price` 和 `discount`。这些文件各自压缩，存储该 part 内各行在该列上的值。

*我们在上面的图里画出了这些列文件，用来展示 part 内部的数据布局。*

### block 如何组成 part

ClickHouse 按**行 block** 插入数据，每个 block 被分配一个**单调递增的 block 号**。一个 part 包含一个或多个这样的 block，可能来自单次插入，也可能来自多个 part 的合并。part 名称里的 `minBlock` 和 `maxBlock` 反映该 part 覆盖的 block 范围。

### merge 在后台发生

随着新插入到来，ClickHouse 不修改已有的 part，而只是继续写新的。在后台，它把这些 part [合并](https://clickhouse.com/docs/merges)成更大的 part，以控制 part 数量并整合数据。

### 因为 part 有序，merge 才快

ClickHouse 能极其高效地 merge part，是因为**所有 part 都已按相同的列排好序**。合并两个 part 时，引擎只需对两个 part 做一次线性扫描、把数据交错写出，**不需要重排序、不需要随机访问、也不需要临时缓冲**。

> 这就是所谓的**单趟 merge**：ClickHouse 按顺序读两个 part，边读边比较行，然后写出一个新的、合并后的 part。这是 merge 又快又轻量的核心原因之一。

正是这种效率，使得在 merge 期间处理更新和删除只增加极小开销——它们只是变成同一个「扫描并写出」过程的一部分。

现在基础清楚了，来看看实际运行，从最直白的引擎开始：ReplacingMergeTree。

## ReplacingMergeTree：用插入新行来替换旧行

为了演示 [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)，我们用一个五金店场景里的简单订单表：

```sql
CREATE TABLE orders (
    order_id   Int32,
    item_id    String,
    quantity   UInt32,
    price      Decimal(10,2),
    discount   Decimal(5,2)
)
ENGINE = ReplacingMergeTree
ORDER BY (order_id, item_id);
```

要更新一行，只需插入一条排序键 `(order_id, item_id)` 相同的新版本。在后台 merge 期间，ClickHouse 会保留最近的版本（也就是最后插入的那条）。
例如，设想一位客户 ① 起初以全价订购了 10 个键盘和 6 个鼠标：

```sql
INSERT INTO orders VALUES
    (1001, 'kbd',   10, 45.00, 0.00),
    (1001, 'mouse',  6, 25.00, 0.00);
```

后来，他们把鼠标的订购量提高到 60 件，达到了 20% 的批量折扣。我们不去修改旧行，而是 ② 插入一条带新数量和折扣的新行：

```sql
INSERT INTO orders VALUES
    (1001, 'mouse', 60, 25.00, 0.20);
```

下图展示了初始插入（①）和更新插入（②）所创建的[数据 part](https://clickhouse.com/docs/parts)。在下一次[后台 merge](https://clickhouse.com/docs/merges) ③ 中，ClickHouse 自动保留最新版本，丢弃过时的那个：

![Blog-updates Part 1.002.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_1_002_47c8be6dff.png)

merge 之后，**part ① 和 ② 被丢弃**，part ③ 成为该表的**活跃数据 part**。

那如果你只想改几列呢？这就是 CoalescingMergeTree 的用武之地。

## CoalescingMergeTree：自动整合部分更新

[CoalescingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/coalescingmergetree) 的工作方式和 ReplacingMergeTree 一样，但有一个关键区别：它支持**部分更新**。你不必提供整行，可以只插入发生变化的列。

我们仍用同一张 orders 表：

```sql
CREATE TABLE orders (
    order_id   Int32,
    item_id    String,
    quantity   Nullable(UInt32),
    price      Nullable(Decimal(10,2)),
    discount   Nullable(Decimal(5,2))
)
ENGINE = CoalescingMergeTree
ORDER BY (order_id, item_id);
```

*注意：非键列被标记为 Nullable，以便在部分更新时跳过它们。这样我们只插入发生变化的字段，其余留作 NULL。*

同样，客户 ① 起初以全价订购了 10 个键盘和 6 个鼠标：

```sql
INSERT INTO orders VALUES
    (1001, 'kbd',   0, 45.00, 0.00),
    (1001, 'mouse', 6, 25.00, 0.00);
```

② 我们插入一条带部分更新（数量和折扣）的新行：

```sql
INSERT INTO orders VALUES
    (1001, 'mouse', 60, NULL, 0.20);
```

对 ① 初始插入和 ② 更新插入做一次后台 merge，产出 ③ 一个新的活跃数据 part，其中 **ClickHouse 为每一列保留最新的非空值**，把稀疏的更新整合成完整的一行。merge 之后 part ① 和 ② 被丢弃，和 ReplacingMergeTree 一样：

![Blog-updates Part 1.003.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_1_003_28e32ad9b9.png)

> 想了解典型用例，以及 **[CoalescingMergeTree 内部在做什么](https://clickhouse.com/blog/clickhouse-25-6-coalescingmergetree)**。

那删除呢？CollapsingMergeTree 用一个巧妙的手法来处理。

## CollapsingMergeTree：插入一行来删除一行

[CollapsingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/collapsingmergetree) 让你无需发出 DELETE 就能删除数据。相反，你插入一条特殊的「抵消」行，把原行标记为无效。

还是那张简单的 orders 表，这次多了一个 `is_valid` 列，用作引擎的 [sign 参数](https://clickhouse.com/docs/engines/table-engines/mergetree-family/collapsingmergetree#parameters)：

```sql
CREATE TABLE orders (
    order_id   Int32,
    item_id    String,
    quantity   UInt32,
    price      Decimal(10,2),
    discount   Decimal(5,2),
    is_valid   UInt8 -- only required for CollapsingMergeTree
)
ENGINE = CollapsingMergeTree(is_valid)
ORDER BY (order_id, item_id);
```

① 初始订单：
```sql
INSERT INTO orders VALUES
    (1001, 'kbd',  10, 45.00, 0.00, 1),
    (1001, 'mouse', 6, 25.00, 0.00, 1);
```

② 我们通过插入一条匹配行（只有排序键列有意义，其余可以是 NULL）并令 `is_valid` = `-1` 来删除一个条目：

```sql
INSERT INTO orders VALUES
    (1001, 'mouse', NULL, NULL, NULL, -1);
```

在 ③ 下一次 merge 期间，ClickHouse 找到同一排序键 `(order_id, item_id)` 上的 `+1` 和 `-1` 两行并让它们相消，两行一起被移除，同时丢弃 part ① 和 ②：

![Blog-updates Part 1.004.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_1_004_e809409678.png)

> 同一机制也支持**更新**：要更新一行，先插入一条抵消行，再插入一条带新值的新行。在下一次后台 merge 中，ClickHouse 把旧行和抵消行相消，只保留新版本。
>
> **这甚至允许你更新排序键的值**——这是 CollapsingMergeTree 独有的能力，ReplacingMergeTree 和 CoalescingMergeTree 都做不到。

而且不只是更新和删除，这三个引擎都支持 UPSERT。

## 附加能力：内建的 UPSERT 语义

ReplacingMergeTree、CoalescingMergeTree、CollapsingMergeTree 三个引擎都支持事实上的 **UPSERT**（插入或更新）操作：插入一条新行，如果（按排序键）存在匹配，引擎就会套用正确的逻辑完成更新。

这种「有则更新、无则插入」的模式是一项强大能力，而标准 UPDATE 并不直接支持。

SQL 确实为此定义了 [MERGE](https://en.wikipedia.org/wiki/Merge_(SQL)) 命令，但它相当啰嗦，实践中效率也更低。在 ClickHouse 里，它只是一次快速的插入。

这套基于插入的模型给了我们高效的更新、删除和 upsert。但如果你需要查询侧在 merge 追上之前就看到正确结果呢？

## 用 FINAL 拿到最新结果

上面三个引擎都用 merge 在后台整合数据。这让基于插入的更新和删除非常高效，但也意味着**最终一致**：写入很重时 **merge 可能落后**（也就是说，merge 在持续运行，但插入可能跑得比它快，可以把它理解为一个有滞后的整合窗口）。

为了保证查询结果的准确性，ClickHouse 让你用 [FINAL](https://clickhouse.com/docs/sql-reference/statements/select/from#final-modifier) 修饰符**即时套用引擎的 merge 逻辑**：

```sql
SELECT * FROM orders FINAL;
```

这不会在磁盘上触发真正的 merge；它在查询开始时所看到的那些数据 part 基础上，做一次内存内的整合，返回完全合并后的行。

它对三个引擎都一致生效：

- 对 ReplacingMergeTree，它保留每行的最新版本。
- 对 CoalescingMergeTree，它把稀疏更新合并成完整行。
- 对 CollapsingMergeTree，它套用相消逻辑来折叠删除并提供更新结果。

`FINAL` 在你需要时给到可预期的最新结果，同时保留基于插入的处理方式的原始速度。

> **不必害怕 FINAL**
> ClickHouse 用智能的内存内算法、选择性的 part 处理（跳过不必要的合并）以及向量化执行来[优化](https://clickhouse.com/blog/clickhouse-release-23-12#optimizations-for-final) `FINAL`，使即时整合在大型数据集上依然很快。ClickHouse 会避免合并那些不含冲突行的 part 范围，跳过不必要的工作。各列[是](https://clickhouse.com/blog/clickhouse-release-24-01#vertical-algorithm-for-final-with-replacingmergetree)被独立并行处理的，从而降低内存占用、提升性能，宽表上尤其明显。

所以你能拿到正确答案。但这真的算一次 UPDATE 吗？我们退后一步看看。

## 这和「真正的」更新差多远？

把视角拉远，你会发现某种熟悉的东西。ClickHouse 的更新遵循与传统的行存相同的节奏：**写入新版本**，然后**读到新版本**：

| **传统行存**                          | **ClickHouse**                                  |
|---------------------------------------|--------------------------------------------------|
| 原地覆写旧行                          | 在旧行旁边追加一个新版本                          |
| 查询立刻读到新版本                    | 查询立刻读到新版本                                |
| 写入提交后旧版本就消失                | 旧版本稍后在后台 merge 时被移除                   |

所以尽管机制不同，尤其在清理被推迟这一点上，更新的语义却惊人地相似。

然而：要拿到这个熟悉的结果，你必须像 ClickHouse 工程师那样思考。这意味着理解后台 merge、知道什么时候该用 `FINAL`、并选对引擎。你还必须把每次更新建模成一次新行插入，并且常常要围绕引擎的具体行为来设计表结构。例如，ReplacingMergeTree 只允许你按排序键更新行，如果这个键本身要变，你就得重建表。

这不是从传统 SQL 数据库过来的用户所预期的更新方式。

> 💡 **译注**：这句话点出了整个系列的动机。ClickHouse 把「更新」拆成「写新版本 + 后台合并」两步，省掉了随机定位与原地覆写，代价是语义从「立即生效的行级写入」变成「最终一致的追加写入」。对分析负载这很划算，但对习惯了 `UPDATE ... WHERE pk = ?` 的应用代码，就得由开发者自己承担引擎选择、合并窗口与 `FINAL` 的心智负担——Part 2 要解决的正是这个落差。

## 从引擎语义回到 SQL 的简单

这些专用引擎极其高效，但它们带着取舍。它们提供了速度与灵活性，却没有标准 SQL 的那种简单。用户必须自己推理 merge、排序键与引擎特有的行为。

于是 ClickHouse 演进了。

在[第 2 部分](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)中，我们会展示如何把**快速的 SQL 式 UPDATE** 带给 ClickHouse，同时不牺牲性能。

我们会走完整条演进路径：从经典的「重型」mutation，到轻量的即时更新，最后到由 **patch part** 驱动的快速声明式更新——这个可扩展的新机制**受我们刚刚探索的这些引擎启发，但被完全泛化，并包装进熟悉的 SQL 语法**。

这就是用户对 UPDATE 所期待的一切，只是按 ClickHouse 的方式做了优化。

## 总结

- **模型的根**：ClickHouse 的 part 不可变、按排序键有序，插入因此可以完全并行、性能与表大小无关；所有更新/删除语义都建立在这个前提上。
- **三个引擎的分工**：`ReplacingMergeTree` 整行替换、`CoalescingMergeTree` 只合并变更列（需 `Nullable`）、`CollapsingMergeTree` 用 `+1`/`-1` 相消实现删除，并且是三者中唯一能改排序键的。
- **成本在哪**：写入侧几乎免费，代价转移到读取侧与时间维度——merge 未完成时数据是「最终一致」的，要用 `FINAL` 才能读到最新。
- **适用边界**：高写入、行级变更频繁、且能接受「稍后收敛」的场景，这些引擎仍是首选；但它们要求你自己设计表结构和迁移策略。
- **演进方向**：patch part 借用了同样的「快速插入 + 后台 merge」两块基石，只是把定位行的工作交给系统，从而把选择权还给用户。

阅读顺序建议：本篇是基础，第 2 部分解释 patch part 的机制，第 3 部分给出三者（mutation、on-the-fly、patch part）的实测对比。
