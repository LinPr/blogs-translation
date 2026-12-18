# 我们如何为 ClickHouse 列式存储打造快速 UPDATE（二）：SQL 式 UPDATE

> 原文标题：How we built fast UPDATEs for the ClickHouse column store – Part 2: SQL-style UPDATEs
> 原文链接：https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates
> 发布日期：2026-07-30
> 原文作者：Tom Schreiber

---

## 核心要点

- ClickHouse 用三段式演进把标准 `UPDATE` 做快：重型 mutation（重写整列）→ on-the-fly mutation（表达式留在内存、读时套用）→ **patch part**（只写增量）。
- patch part 是一条「差分」：只写**变更列的新值**加上 `_part`、`_part_offset`、`_block_number`、`_block_offset`、`_data_version` 五个定位元数据，不改源 part。
- 提交后更新**立刻对查询可见**，靠的是 patch-on-read：查询时在内存里按数据区间叠加 patch，不需要等 merge。
- 快路径按 `_part_offset` 做单趟线性 merge；若源 part 在 patch 应用前就被 merge 掉，会自动回落到按 `(_block_number, _block_offset)` 的 hash join——更慢、更吃内存，但正确。
- patch part 本身也是普通 part：用 `ReplacingMergeTree` + `_data_version` 互相去重，物化完成后自动清理，并按「被更新的列集合」分到独立分区以缓解 `TOO_MANY_PARTS`。
- 25.7 里这个能力仍是实验特性，需 `SET allow_experimental_lightweight_update = 1` 并开启 `enable_block_number_column`/`enable_block_offset_column`，预期 25.8 进入 beta。

## 导读

列式存储长期被认为做不了快的行级更新，ClickHouse 上一代方案（mutation）也确实如此：每次 `ALTER TABLE ... UPDATE` 都要重写受影响的整列，还得排在已有 merge 后面等。这篇是三部曲的第二篇，讲 ClickHouse 如何在不破坏列存优势的前提下把标准 SQL `UPDATE` 做快——核心机制是 patch part：把一次更新写成一枚几十字节的增量，让查询在内存里即时叠加，真正的物化交给本来就在跑的后台 merge。读完你会理解 patch part 的定位元数据、快路径与 join 回落的区别、patch-on-read 为什么不会破坏并行度，以及并发更新是怎么被编排的。

---

> **TL;DR**
> 我们从零重新构想了 ClickHouse 列式存储上的 SQL 式 UPDATE。这篇文章走一遍我们是怎么做的：从重型的 mutation，到由可扩展的 patch part 驱动的轻量更新。基准测试在第 3 部分。

**本系列文章：**

- **[第 1 部分：专用引擎](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)**——了解 ClickHouse 如何借助 ReplacingMergeTree、CollapsingMergeTree、CoalescingMergeTree 这类基于插入的引擎，绕开缓慢的行级更新。

- **本篇：声明式 SQL 式 UPDATE**——探索我们如何用 patch part 以极小的开销把标准 UPDATE 语法带给 ClickHouse。

- **[第 3 部分：基准测试](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)**——看它到底有多快。我们对每种方案都做了基准测试，包括声明式 UPDATE，最高达到 **1,000 倍加速**。

- **[附加篇：ClickHouse vs PostgreSQL](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql)**——我们在相同硬件与数据上把 ClickHouse 新的 SQL UPDATE 与 PostgreSQL 正面对比——点更新持平，批量变更最高快 **4,000 倍**。

## 那个「说是不可能」的更新

**列式存储本不该有快速更新。**

多年来，为分析而生的系统都用更新性能去换读取速度。行级变更被认为与高吞吐、面向扫描的架构不相容。

ClickHouse 也不例外，直到我们通过*重新思考更新的本质*打破了这条规则。

在[第 1 部分](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)里，我们展示了 ClickHouse 如何采用一个截然不同的模型：把更新变成插入。借助 ReplacingMergeTree、CollapsingMergeTree 这类专用引擎，我们让 merge 稍后、异步地去解析更新，同时保持惊人的写入速度。

但不是每个人都愿意用 merge 语义来思考。很多用户只想写：

```sql
UPDATE orders
SET discount = 0.2
WHERE quantity >= 40;
```

于是我们着手让它成为可能，同时不丢掉 ClickHouse 快的原因。

**这篇文章讲的就是我们怎么做到的。**

我们会走一遍 ClickHouse 中 SQL 式更新的演进：

1. 经典的 **mutation**：简单但重型。

2. 向前一步：**on-the-fly 更新**，不必等 mutation 跑完。

3. 最终闭环：快速的声明式 SQL 更新，由 **patch part** 驱动——一种为高频负载专门打造、可扩展、列存原生的更新机制。

> 好奇 patch part 更新到底多快？
>
> 在[第 3 部分](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)里我们对它做了基准测试，看到最高 1,000 倍的加速，有时甚至 1,600 倍或更多。

先看 ClickHouse 支持多年的、最初基于 mutation 的 UPDATE。

## 阶段 1：经典 mutation 与整列重写

自 2018 年起，ClickHouse 就通过 [ALTER TABLE ... UPDATE](https://clickhouse.com/docs/sql-reference/statements/alter/update) 语句支持 SQL 式更新。

我们用[第 1 部分示例](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#replacingmergetree-replace-rows-by-inserting-new-ones)中的同一张 orders 表来说明 UPDATE 如何通过 mutation 实现：

```sql
CREATE TABLE orders (
    order_id   Int32,
    item_id    String,
    quantity   UInt32,
    price      Decimal(10,2),
    discount   Decimal(5,2)
)
ENGINE = MergeTree
ORDER BY (order_id, item_id);
```

我们从一次初始插入开始，看一个简单的 UPDATE 如何在幕后触发一次 mutation。

### 初始插入

先从一个包含同一订单两个条目的 part 开始：

```sql
INSERT INTO orders VALUES
    (1001, 'kbd',  10, 45.00, 0.00),
    (1001, 'mouse', 6, 25.00, 0.00);
```

这会创建一个[名为](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#how-to-read-a-part-name) `all_1_1_0` 的数据 part：

![Blog-updates Part 2.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_001_8013fe2a98.png)

### UPDATE 触发 mutation

我们更新 mouse 条目的数量和折扣：

```sql
ALTER TABLE orders
UPDATE quantity = 60, discount = 0.20
WHERE order_id = 1001 AND item_id = 'mouse';
```

> `ALTER TABLE ... UPDATE` 的语法与[标准 SQL UPDATE](https://www.w3schools.com/sql/sql_update.asp) 刻意不同，用来反映幕后的实际动作：ClickHouse 不是原地修改行，而是重写（「mutate」）数据 part。

**因为这条 UPDATE，ClickHouse 现在会在幕后跑一次 [mutation](https://clickhouse.com/docs/sql-reference/statements/alter#mutations)。** 这会触发三个内部步骤：

1. 为这次更新[分配](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#how-blocks-make-up-a-part)一个**新的 block 号**（例如 `2`），ClickHouse 用它来追踪哪些 part 需要被重写。

2. 在磁盘上创建一个新的、已完成 mutation 的 part，命名为 `all_1_1_0_2`，其中 2 是**mutation 版本号**。

3. mutation 只作用于 block 号小于 2 的 part，例如原始 part `all_1_1_0`。

下图展示了变化之处：被更新的列（`quantity`、`discount`）被**完整重写**，而未变的列（`order_id`、`item_id`、`price`）则被**[硬链接](https://en.wikipedia.org/wiki/Hard_link)**。这些列没有任何数据被复制，新 part 只是通过磁盘上的硬链接复用了同一批底层文件：

![Blog-updates Part 2.002.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_002_e61e7d0c11.png)

mutation 一旦完成，被 mutate 的 part `all_1_1_0_2` 就替换掉原来的 `all_1_1_0`，原 part 随即被删除。虽然这删掉了原来的[文件夹](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#whats-inside-a-part)及其文件条目，但新 part `all_1_1_0_2` 硬链接到的那些列文件仍安全地留在磁盘上——硬链接保证只要还有 part 引用这份数据，它就不会被删除。

### 小结与取舍

经典 mutation 模型可靠，但有代价：

- **更新是重型的**：每次 UPDATE 都重写受影响的列，规模一大就很贵。
- **可见性延迟**：后台 mutation 完成之前，改动不会出现在查询结果里。

- **依赖 merge**：mutation 必须等先前的 merge 和 mutation 完成才能开始。*（我们这里没有详述这一行为，但它确实存在，有时还会让人意外。）*

> [默认](https://clickhouse.com/docs/operations/settings/settings#mutations_sync)情况下，`ALTER TABLE … UPDATE` 语句是异步执行的，ClickHouse 因此可以把多次更新融合成一次 mutation。这有助于摊薄重写成本。

在进入 on-the-fly mutation 之前，先停下来看看建立在这个模型上的另一个过渡性优化：**lightweight delete**。

## 阶段 1.5：Lightweight DELETE（仍是 mutation，但更快）

在 on-the-fly mutation 之前，ClickHouse 先引入了一个更简单的优化，让 DELETE 在经典 mutation 模型下变快。

DELETE 不再立即移除行，而是被改写为一条 ALTER TABLE ... UPDATE，把特殊的掩码列 `_row_exists` 置为 0。这会触发一次**轻量 mutation**，只（重）写 `_row_exists` 列，**其余所有列都走硬链接**，从而避免不必要的 I/O。

*如果这是某个 part 上的**第一次删除 mutation**，`_row_exists` 列会在被 mutate 的 part 里**创建**出来。如果这是**后续的删除 mutation**（在该 part 被 merge 之前），`_row_exists` 会被**重写**。*

下一张图展示了原始 part 与[lightweight DELETE](https://clickhouse.com/docs/guides/developer/lightweight-delete) 的 mutation 结果。下面我们逐步走一遍：

![Blog-updates Part 2.003.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_003_96fff00c29.png)
*（为了清晰，我们在原始 part 里画出了 _row_exists，但如前面所说，这一列此时还不存在，是由第一次删除 mutation 添加的。）*

1. **初始插入**：复用阶段 1 中同一个精简 orders 示例，插入两行，创建原始 part `all_1_1_0`：

```sql
INSERT INTO orders VALUES
    (1001, 'kbd',  10, 45.00, 0.00),
    (1001, 'mouse', 6, 25.00, 0.00);
```

2. **发出 DELETE**：删除 mouse 条目：

```sql
DELETE FROM orders WHERE order_id = 1001 AND item_id = 'mouse';
```

在内部，ClickHouse 执行的是更新 `_row_exists = 0`：

```sql
ALTER TABLE orders
UPDATE _row_exists = 0
WHERE order_id = 1001 AND item_id = 'mouse';
```

3. **创建 mutation**：生成新 part `all_1_1_0_2`，只重写 `_row_exists`。

4. **查询行为**：`_row_exists = 0` 的行被排除在结果之外。

5. **清理**：在下一次常规后台 merge 中，该行被永久丢弃。

### 小结与取舍

这种做法让 DELETE 明显变快，且没有改动核心的 mutation 模型，但它仍然需要后台重写。

下一个阶段并没有消除后台重写，但它让更新**立刻可见**，不必等 mutation 跑完。

## 阶段 2：on-the-fly 更新，让改动即时可见

经典 mutation 是重型的：它重写整个数据列，在大数据集上要花不少时间。为了缩短从发出 UPDATE 到看到结果之间的延迟，ClickHouse 引入了 [on-the-fly mutation](https://clickhouse.com/docs/concepts/features/operations/update/on-fly-mutations)——一个让更新在任何 part 被重写之前就可见的优化。

> 这是通往 patch part 路上自然的第一步。它没有避开重写，但让更新感觉是即时的。

下图说明了这一机制：UPDATE 被存在内存里、在读取时套用，而真正的 mutation 在后台异步执行：

![Blog-updates Part 2.004.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_004_e4bdb4f086.png)

1. **插入**：和之前一样，① 两行被插入 orders 表，② 创建初始 part `all_1_1_0`。

2. **发出 UPDATE**：我们 ③ 更新 mouse 那一行。ClickHouse 把更新表达式存在内存里。

3. **发出 SELECT**：④ 查询读取原始数据 part，但 ClickHouse ⑤ 在内存里即时套用更新。

4. **结果**：更新后的行 ⑥ 立刻出现在查询结果中。

5. **mutation 执行**：在后台，ClickHouse ⑦ 把该 part 重写为 `all_1_1_0_2` 并丢弃旧的。

### 小结与取舍

on-the-fly mutation 改善了响应性，但没有消除后台重写。如果积压了很多更新，它也可能拖慢 SELECT，并且[对子查询与非确定性函数的支持有限](https://clickhouse.com/docs/concepts/features/operations/update/on-fly-mutations#support-for-subqueries-and-non-deterministic-functions)。

这是一个实用的过渡方案——一个更简单、更快的优化，给了我们喘息空间去造更好的东西。真正的突破还在后面：**patch part**，一个为高效处理规模化频繁更新而设计的、根本不同的机制。

## 阶段 3：patch part——ClickHouse 式的更新

之前的方案不够好，所以我们从零造了更好的东西。

### 为什么经典 mutation 还不够

即使有了 on-the-fly 更新这样的优化，核心模型仍有局限：

- 即便只有几行变了，也要重写整列，规模一大就是浪费。

- 要排在先前的 merge 和 mutation 后面，带来延迟和不确定性。

这就是为什么我们从零造了一个新机制——**patch part**——名字就说明了它做什么：**它们在 merge 期间给源 part 打补丁，只应用发生变化的数据。**

### 一个建立在已验证能力上的模型

patch part 从我们的[专用引擎](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)借来两个久经验证的想法——**快速插入**和**后台 merge**——并把它们泛化、完全封装，以支撑灵活的 SQL 式更新：

1. **快速插入**：ClickHouse 以[高吞吐](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#inserts-are-so-fast-we-turned-updates-into-inserts)处理插入（例如某生产环境里[每秒超过 10 亿行](https://clickhouse.com/blog/how-tesla-built-quadrillion-scale-observability-platform-on-clickhouse#proving-the-system-at-scale)）。我们用它把更新和删除建模成轻量插入。

2. **后台 merge**：MergeTree 本来就在扫描并重写数据。在这个过程里套用更新或删除行只增加[近乎为零的开销](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#merges-are-fast-thanks-to-sorted-parts)。

我们用一个简单例子走一遍，理解它如何工作。（*我们先从小处入手建立直觉，下一节再讲内部实现。*）

## patch part 如何工作

先理解 patch part 的行为方式，以及它为什么这么高效。

我们复用前面那张小 orders 表来走一次简单更新：

```sql
CREATE TABLE orders (
    order_id   Int32,
    item_id    String,
    quantity   UInt32,
    price      Decimal(10,2),
    discount   Decimal(5,2)
)
ENGINE = MergeTree
ORDER BY (order_id, item_id);
```

> **patch part 驱动的 UPDATE 在 25.7 里仍是实验特性**
>
> 要在 ClickHouse 25.7 里试用，需要手动开启：
>
> ```sql
> SET allow_experimental_lightweight_update = 1;
> ALTER TABLE orders MODIFY SETTING enable_block_number_column = 1, enable_block_offset_column = 1;
> ```
>
> *（预计在 25.8 进入 beta）*

我们也复用前面那个初始订单：两个条目（kbd、mouse）。这些行被插入一个名为 `all_1_1_0` 的数据 part（见下方示意图）：

```sql
INSERT INTO orders VALUES
    (1001, 'kbd',  10, 45.00, 0.00),
    (1001, 'mouse', 6, 25.00, 0.00);
```

假设后来 mouse 的数量增加到 60 件，达到了 20% 的批量折扣。我们更新这一行：

```sql
UPDATE orders
SET quantity = 60, discount = 0.20
WHERE order_id = 1001 AND item_id = 'mouse';
```

这条 UPDATE 会触发一次 **lightweight update**，由 patch part 驱动。

> [基于 patch part 的更新使用标准 SQL UPDATE 语法](https://www.w3schools.com/sql/sql_update.asp)。这个新特性在 ClickHouse 里叫作 [lightweight update](https://clickhouse.com/docs/sql-reference/statements/update)。与经典 mutation 不同，它更像行级更新：小而频繁的改动既高效又有良好性能。

此时更新后的值**已经对查询可见**，不需要等任何后台工作完成。我们[稍后](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#how-patch-on-read-works)解释这是怎么做到的。

### patch part 是增量，不是替换

与经典 mutation 不同，ClickHouse 不重写整列或整个 part。相反，它创建一个新的、紧凑的 **patch part**，只包含：

- **变更后的列值**（quantity = 60，discount = 0.20）

- 用于在源 part 里**定位原始行的元数据**

> 把 patch part 想成一份「diff」：一条小增量，意思是「只更新这一行、只更新这些列」。这就是我们在 ClickHouse 里称它为 **lightweight update** 的原因：**紧凑而高效**。

### 直观演示：patch part 如何更新行

我们把上面那次更新的过程可视化：

*（我们对真实实现做了轻微简化，以突出核心概念；完整细节在下一节。）*

![Blog-updates Part 2.005.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_005_1842c7cbff.png)

**① 原始数据 part**：同时包含键盘和鼠标两个订单条目，已按表的排序键 `(order_id, item_id)` 显式排好。每行还带有一个*[虚拟](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#virtual-columns)*系统列 `_part_offset`，反映它在 part 内的位置，因此 part 也隐式地按 `_part_offset` 有序。

**② patch part**：由这次 UPDATE 创建。它只包含源 part `all_1_1_0` 第二行被变更的值（`quantity`、`discount`），加上元数据系统列：`_part` = `all_1_1_0`、`_part_offset` = `1`。

**③ 合并结果**：在后台 merge 中，ClickHouse 把原始 part 与 patch part 合并，用更新后的值替换匹配的行。

### 它们很紧凑

patch part 在设计上就把「写什么」压到最少：

- 只写**变更后的值**。

- **未变更的列**（例如 `order_id`、`item_id`、`price`）被完全跳过，根本不出现在 patch part 里。
*（用 ReplacingMergeTree 这样的专用引擎，更新必须重插整行，包括未变更的值。）*

### 它们很高效

patch part **搭在[本来就在后台发生的 merge](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#merges-happen-in-the-background) 上**——它们钩进 ClickHouse 已经在持续运行的过程，几乎零开销：

- **所有 part 天然对齐**：原始 part 按表的排序键有序（并且隐式按 `_part_offset` 有序），patch 则按 `(_part, _part_offset)` 有序。

- **这意味着 merge 可以用 `_part_offset` 无缝对齐行**，不需要额外建索引、重排或重写。

- **更新就这么自然落位**，在单趟高效的 merge 中完成：引擎只是*对 part 做一次线性扫描、把数据交错写出*，没有临时缓冲、没有随机访问。

*（这与专用引擎的思路一致，但 patch part 依赖的是 `_part_offset` 而不是排序键。）*

我们刻意做了简化，聚焦在单次更新下 patch part 的原理。

现在把整个图景展开，看它们如何扩展。

## 规模化下的 patch part：追踪、定位、合并

要理解 ClickHouse 如何支持**可扩展、生产级**的更新，我们得走一遍支撑 patch part 的内部系统列与元数据结构。

> 真实世界的更新依赖这些内部机制在多 part 之间高效定位行，并支撑规模化的**非阻塞**更新。

我们放大来看。

假设我们要给所有数量大于等于 40 的订单条目打 20% 折扣：

```sql
UPDATE orders
SET discount = 0.2
WHERE quantity >= 40;
```

这类 SQL 语句可能影响**跨多个 part 的大量行**。但你不需要操心它怎么做到，它就是能用。

> **声明式更新很重要**
> 与 [ReplacingMergeTree 这类专用引擎](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)不同——在那种方案里，你得为每一行被更新的行插入一条新行——声明式 SQL 更新替你处理了这些机制。你只需表达意图。

为了展示 patch part 如何高效地在**多个 part** 之间定位行，下图用了一个扩展例子，插入了更多数据，并执行上面的更新。

> **Note**
>
> 为保持聚焦，我们把*本例未用到*的所有系统列和结构都**淡化**了。
>
> - **橙色**高亮被用到的系统列。
> - **蓝色**高亮被用到的索引。
> - **浅灰**表示未使用的结构。
>
> 这样既能突出要点，又让你看到底层真实存在哪些东西。

![Blog-updates Part 2.006.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_006_326f03e9ec.png)

**① 初始订单**：我们的基础例子，两个条目。

**② 另一张订单**：一个新的 `order_id`，单独插入。

**③ 扩展订单**：给初始订单再加两个条目。

这些都是普通插入，随时间推移产生**三个数据 part**。

**④ patch part**：由 UPDATE 创建。只包含新的列值（两行的 discount = 0.2），以及足以精确定位被改行的元数据。

**⑤ 合并后的数据 part**：把旧行和 patch 值合成一个输出 part。

**清理**：merge 之后，原始 part ① 到 ③（最终也包括 ④）被丢弃，只剩下 ⑤ 这个合并结果。

现在我们走一遍上图勾出的系统列与内部数据结构。

### 原始行中的系统列

为支撑 patch part 机制，原始数据 part 里的每一行都携带**三个系统列**：

| 系统列 | 描述与用途 |
|--------|-----------|
| `_part_offset` | 该行在所属 part 内的序数位置；用于 merge 期间对齐行并高效套用 patch。 |
| `_block_number`、`_block_offset` | 插入时的 [block 号](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#how-blocks-make-up-a-part) 与该行在 block 内的偏移；用于在 merge 之后 `_part_offset` 已失效时定位该行。（*本例未使用*） |

*（这些系统列[默认是虚拟的](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#virtual-columns)。和前面那个简化例子一样，我们为了清晰在此把它们画成物化列；实际上它们只有在一次 merge 之后才会被物理存储。）*

### patch part 中用于精确定位的元数据

patch part 的每一行都带有**刚好够用**的元数据，用来找到它要更新的行：

| 系统列 | 用途 |
|--------|------|
| `_part`、`_part_offset` | 标识原始行 |
| `_block_number`、`_block_offset` | 支持穿越 merge 的追踪（*此处未使用*） |
| `_data_version` | 追踪更新版本：用于跳过已应用的 patch，以及在 patch part 之间互相合并（*后文解释*） |

其余就只是：

| `<被更新的列>` | 用来替换旧值的新值（例如 `discount = 0.2`） |
|----------------|--------------------------------------------|

### patch part 的索引

patch part 一旦存在，ClickHouse 就需要知道何时、往哪里应用它。为此它为每个 patch part 建两个轻量索引，一正一反：

| 索引名 | 用途 |
|--------|------|
| `Source part index` | 把每个受影响的源 part 映射到最小/最大 data version。用来回答：*我该把这个 patch 应用到那个 part 吗？* |
| `Reverse index` | 把 patch 的 data version 映射到所有需要它的 part 与 block。用于在 merge 之后仍能找到 patch 的目标。 |

即使数据 part 在后台被 merge，这两个索引也能实现**高效定位**。

### 通过索引快速匹配源 part

ClickHouse 用 patch part 的 `source part index` 快速判断这次更新作用于哪些源 part。在我们的例子里，只有 `all_1_1_0` 和 `all_3_3_0` 匹配，更新不碰 `all_2_2_0`。

### 通过系统列驱动的排序快速合并 patch

如前所述，**[patch part 搭在后台已在运行的 merge 上](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#theyre-efficient)**。因为所有 part 都按 `_part_offset` 有序（隐式或显式），ClickHouse 能在**单趟高效的 merge** 中应用 patch。

### 在 merge 期间保持行身份

在合并后的 part（⑤）里，`_part_offset` 的值被**重新生成**，以反映每行的新位置。但 `_block_number` 和 `_block_offset` 则从原始 part **原样复制**。

> 这个细节对于支持**与受影响 part 的 merge 并发执行**的更新**至关重要**。

下一节我们来看它是怎么做到的。

## 更新不必等 merge

ClickHouse 的更新是**非阻塞**的：它们不等 merge 完成。每次更新都针对 UPDATE 开始时已存在的那些 part 的[快照](https://clickhouse.com/blog/clickhouse-release-25-06#single-snapshot-for-select)运行。

> 经典 mutation 必须先等先前的 merge 和 mutation 完成。

大多数情况下，等 patch part 稍后被应用时，那个快照仍然有效。但如果那些 part 在那之前就**被 merge 掉了**，ClickHouse 会自动回落到另一种匹配策略。

我们看看这个回落是怎么工作的。

### 如果 part 在 patch 应用之前就被 merge 了会怎样？

下一张图接着上一节的扩展例子，但展示的是 part 在 patch 应用**之前**就被 merge 掉的情况。

> 上一张图里我们淡化了 `_block_number` 和 `_block_offset`。这次我们淡化（标为浅灰）`_part`、`_part_offset` 以及 patch 的 `source part index`；它们在这里用不上。

![Blog-updates Part 2.007.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_007_4ed2800064.png)

**这个场景里什么变了？**

**①–③**：**同样的插入**，以及 ⑤ 的 UPDATE，都和之前一样执行，这些步骤没有变化。

**④**：但这一次，**一次后台 merge** 在 patch 来得及应用之前，把原始 part 合成了一个 part。随后源 part（①–③）按 merge 的惯例被移除。

**⑤**：patch part 引用的原始 `_part` 和 `_part_offset` 值不再有效。于是 ClickHouse 回落到 `_block_number` 和 `_block_offset`，它们在 merge 期间被保留下来。

**⑥–⑧**：**ClickHouse 基于这些被保留的值，用 hash join 应用 patch**，产出已应用 patch 的合并数据 part。

我们仔细看看这条回落的打补丁路径。

### 通过反向索引匹配源 part

反向索引显示，这个 patch 作用于 **data version 4**，目标是 part `all_1_1_0` 和 `all_3_3_0`——根据它们的[名称](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#how-to-read-a-part-name)，这两个 part 包含 **block 号 1 和 3**。

合并后的 part `all_1_3_1`（从其名称可知）跨越 **block 号 1 到 3**，因此是有效匹配。同时它的 data version 是 `1`（由最小 block 号推出），小于 patch 的版本 `4`，所以 patch 可以应用。

这个反向映射让 ClickHouse 即使在 merge 让原始 part 名称失效之后，仍能匹配并打补丁。

### 通过在基于 block 的系统列上做 join 来应用 patch

既然源 part 已经不在了、它们的原始值也不再对应合并输出里的行，我们就不能再用 `_part` 和 `_part_offset` 在 merge 中高效应用 patch。

于是 ClickHouse 改用**基于 hash join 的算法**：把 patch part 载入内存作为哈希表，键为 `(_block_number, _block_offset)`，再用同样的键与合并后的 part 做 join 来更新行。

这条回落路径比上一节的快路径更慢、更吃内存。patch 必须完全放得进内存；不过未来 ClickHouse 可能支持不受内存限制的 `full merge join`，只是目前还没实现。

好在实践中这很少发生，因为源数据 part 通常活得足够久，能让快速打补丁完成。

现在我们已经看到了 ClickHouse 如何处理 UPDATE（即使在 merge 期间），接下来聊聊 DELETE 是怎么变得同样高效的。

## 轻量删除现在更轻了

在[阶段 1.5](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#stage-15-lightweight-deletes-still-mutations-but-faster) 里，**lightweight DELETE** 已经带来了一次胜利：它只通过一次 ALTER UPDATE 重写 `_row_exists` 删除掩码，避免了整行重写。

但我们还能更轻。

当 [`lightweight_delete_mode`](https://clickhouse.com/docs/operations/settings/settings#lightweight_delete_mode) = `lightweight_update` 时，DELETE 根本不是 ALTER。ClickHouse 只是创建一个 patch part，为被删除的行把 `_row_exists` 置为 0。这些行随后在下一次后台 merge 中被丢弃。

下图复用阶段 1.5 的同一个例子：我们从初始订单中删除 mouse 条目。（*为清晰起见，省略 `_block_number`、`_block_offset` 等未使用的系统列。*）

![Blog-updates Part 2.008.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_008_1825514794.png)

① 初始 part 含两行。

② 一个 patch part 为被删除的行（mouse）把 `_row_exists` 置为 0。

③ 在下一次 merge 中，该行消失。

ClickHouse 会立即应用 patch。在 merge 发生之前，查询只需忽略 `_row_exists = 0` 的行。这就是 **patch-on-read 查询执行**的核心。

## patch-on-read 如何工作

ClickHouse 不会等 patch part 物化完成才返回更新后的结果。相反：

> patch part 在查询执行期间被自动、即时地在内存中应用，[就像一次隐式的 FINAL](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#getting-up-to-date-results-with-final)。

**patch-on-read 机制的设计目标就是把性能影响降到最低。**

通常，一次查询选中的数据（经过[索引分析](https://clickhouse.com/docs/primary-indexes)之后）分布在多个数据 part 中的若干**数据区间**（连续的行 block）里。这些区间由[查询引擎](https://clickhouse.com/docs/academic_overview#4-query-processing-layer)动态分配到 ① 相互独立且**并行的流阶段**（数据流），再由 ② **[并行处理通道](https://clickhouse.com/docs/optimize/query-parallelism#distributing-work-across-processing-lanes)** 过滤、聚合、排序、截断，产出最终结果：

![Blog-updates Part 2.009.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_updates_Part_2_009_bfefb2e8c3.png)

尚未 merge 的 patch part 会被 ③ 在每个数据流里**针对每个数据区间独立匹配并应用**，确保更新被正确套用，同时不打乱并行度。

*（如有需要，可以用 `ALTER TABLE … APPLY PATCHES` 把所有累积的、尚未 merge 的变更完全物化，但这是可选的。）*

要完整理解 patch part，还得看它的生命周期：ClickHouse 如何在后台合并、去重并清理它们。

![patch part 的生命周期：UPDATE 只在磁盘上留一枚增量，查询时在内存叠加，物化交给本来就在跑的后台 merge。](/images/posts/clickhouse/blog-0894-updates-in-clickhouse-2-sql-style-updates/01-flow.svg)

## patch part 随时间会怎样

patch part 看着特殊，但在底层，它们只是 ClickHouse 里的普通 part。这意味着：

- 它们用 *[ReplacingMergeTree](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#replacingmergetree-replace-rows-by-inserting-new-ones)* 算法互相合并，以 `_data_version` 为[版本列](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree#replacingmergetree-parameters)。这保证每个 patch part 只保存每个被更新行的最新版本。

- 一旦变更被完全物化进所有受影响的数据 part，或与另一个 patch part 合并，它们就**被自动清理**。后台清理线程会安全地处理这件事。

- **[它们计入 TOO_MANY_PARTS 阈值](https://clickhouse.com/docs/operations/settings/merge-tree-settings#parts_to_throw_insert)**，该阈值**按分区**生效。为缓解这一点，patch part 按**被更新列的集合**存到**不同的分区**里。所以如果你跑多条影响不同列的 UPDATE，比如 `SET x = …`、`SET y = …`、`SET x = …, y = …`，你会得到不同的 patch 分区，各自有独立的 part 计数。

这个设计让 patch part 保持快速、高效，并与 MergeTree 机制深度集成。

到目前为止，我们关注的是 patch part 单独运作时的行为。但如果多个更新同时到达呢？我们来看看 ClickHouse 如何安全地协调并发更新。

## 协调并发更新

**ClickHouse 默认并行执行更新。** 如果两个更新触及相同的列，它会自动按正确顺序执行。你不需要配置任何东西，它就是能用。

你可以用几个设置微调这一行为：

- **[`update_parallel_mode`](https://clickhouse.com/docs/operations/settings/settings#update_parallel_mode)**：

    - `auto`（默认）：把有依赖的更新串行化（例如 `UPDATE a=3 WHERE b=2` 和 `UPDATE b=2 WHERE a=1`），其余并行执行。

    - `sync`：所有更新逐个执行。

    - `async`：所有更新无协调地执行。

- **[`update_sequential_consistency`](https://clickhouse.com/docs/operations/settings/settings#update_sequential_consistency)**（默认关闭）：保证每个更新都能看到最新的可见状态，代价是性能损失。

但对大多数负载，默认配置既快又安全，做的正是对的事。

所有协调都发生在幕后，所以从外部看，更新就只是 SQL。它就是能用。

文章接近尾声，退后一步看看更大的图景。

## 从引擎专属技巧到熟悉的 SQL

patch part 把高效的 SQL 式 UPDATE 带给了 ClickHouse——不是靠打破列式存储的规则，而是靠顺着它们来。

我们拥抱了让 ClickHouse 变快的东西：

**插入快。merge 持续。part 不可变且有序。**

而因为**插入太快**，我们把更新变成了插入。
ClickHouse 在幕后插入紧凑的 **patch part**，并在 merge 期间高效地应用它们。

**merge 本来就在发生，所以我们让它多做一点，却又没有真的多做。**
既然引擎本来就在后台合并数据 part，现在它顺便以极小开销应用更新。

**patch part 即时滑入，对查询性能影响极小。**
更新立刻可见，未 merge 的 patch 以一种保持并行度的方式被应用。

这就是如今驱动 ClickHouse *lightweight update* 的核心机制。

它们建立在 ReplacingMergeTree 这类引擎的同一套原理上，但完全泛化、封装在灵活的标准 SQL 语法之后：

```sql
UPDATE orders
SET discount = 0.2
WHERE quantity >= 40;
```

结果是：更新立即呈现，查询依然很快，什么都不阻塞。这就是 UPDATE 的 ClickHouse 方式，全在熟悉的 SQL 里。

> 💡 **译注**：这里的关键不是「又实现了一个 UPDATE」，而是**把行定位的负担从用户转移到系统**。ReplacingMergeTree 的用户必须自己保证「按排序键重建整行」，而 patch part 由引擎自己算出 `_part_offset` / `_block_offset`，用户只写 `WHERE`。也正因为定位信息由引擎掌握，它才能在 merge 之后用反向索引 + hash join 兜底——这是专用引擎做不到的。

**在[第 3 部分](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)里，我们会把它放到测试里。**
我们对每种更新方式做基准测试——mutation、on-the-fly mutation、以及基于 patch part 的轻量更新——展示 ClickHouse 里标准 SQL UPDATE 究竟能有多快。

**剧透：不只是更快，而是最高快 1,000 倍，有时还更多。**

## 总结

- **演进逻辑清晰**：mutation 解决「能改」，on-the-fly 解决「立刻看见」，patch part 才同时解决「快」和「省」——前两代的核心问题都是必须重写整列。
- **patch part 的本质是 diff**：变更列 + 五个定位元数据（`_part`、`_part_offset`、`_block_number`、`_block_offset`、`_data_version`），单行更新通常只有几十字节。
- **快路径与慢路径**：源 part 还在时按 `_part_offset` 单趟归并；源 part 被 merge 掉时回落 hash join，后者要求 patch 全量驻留内存。
- **可见性是即时的，但一致性仍是最终一致**：patch-on-read 相当于隐式 `FINAL`，读到最新值，但物化仍要等 merge；需要强制收敛时用 `ALTER TABLE … APPLY PATCHES`。
- **运维注意点**：patch part 计入 `parts_to_throw_insert`，靠按「被更新列集合」分区来摊薄；`update_parallel_mode` 默认 `auto` 已能处理有依赖关系的更新。
- **版本状态**：25.7 需显式开启实验开关，25.8 计划进入 beta；生产使用前先确认当前版本的默认值。
