# 在 ClickHouse 里瞬间克隆巨表，安全地做实验

> 原文标题：Clone massive tables instantly and experiment safely in ClickHouse
> 原文链接：https://clickhouse.com/blog/table-cloning
> 发布日期：2026-02-24
> 原文作者：Tom Schreiber

---

## 核心要点

- `CREATE TABLE staging CLONE AS production;` **不复制任何一个字节**，克隆耗时只与表的 part 数量相关，与行数、数据量无关——百万行和 PB 级的表一样是「瞬间」完成。
- 之所以能做到零拷贝，是因为 ClickHouse 的 [data part](https://clickhouse.com/docs/parts) **不可变（immutable）**：既然 part 永远不会被原地修改，其内容就可以被安全共享。
- 克隆时 ClickHouse 为源表的每个 part 建立对应的 part 目录，目录内所有文件（列文件、稀疏主索引、跳数索引、列统计、checksums、min-max 索引）通过 **POSIX 硬链接**（本地盘）或元数据间接（S3 等对象存储）指向源文件。
- 写入后两边**各自独立演化**：任何修改（`INSERT` / `DELETE` / `UPDATE`）都只写出新的 part，只覆盖被命中的那个 part，其余 part 继续共享——这是 **part 级 copy-on-write**，也是 ClickHouse 所有数据修改的通用机制，不是克隆专有的。
- 只要两边都不修改共享数据，克隆**几乎不占额外磁盘**；源表克隆之后不再特殊，甚至可以直接 `DROP` 源表，只要克隆的 part 还引用着这些文件，字节就留在磁盘上。
- 文件只会在**没有任何表（也没有运行中的查询）引用它**时被真正删除。

## 导读

这是一篇讲「ClickHouse 存储模型长什么样，于是它能免费送你什么功能」的短文。它回答的问题是：在生产环境有一张巨表的情况下，怎么安全地做删改、改 schema、改索引这类破坏性实验，而完全不碰生产数据、也不花几个小时复制一份。答案只有一行 SQL——`CLONE`——但作者花了大半篇幅讲清它为什么成立：part 天生不可变、可以被硬链接共享，而修改永远是写新 part。读完之后你会知道这个特性在什么前提下安全、什么时候会真的开始吃磁盘，以及为什么它「感觉像魔法但其实是必然结果」。

---

> **TL;DR**
>
> `CREATE TABLE staging CLONE AS prod;`
> → 立刻建出一个克隆，**不复制任何一个字节**。
>
> 它本质上是表的 Git fork：起始状态完全相同，写入时才分叉（copy-on-write）。可以放心用来做破坏性测试。

## 一种安全的实验方式 {#a_safe_way_to_experiment}

你有一张巨型的 ClickHouse 生产表。

现在你想在 staging 里测试破坏性变更：删除、更新、调 schema，甚至激进的优化。

但你绝对不想冒险碰生产数据。

如果能把那张巨表**瞬间**、**可重复地**复制出一份**完全一致的副本**，然后想测什么破坏性变更就测什么，那该多好？完全不碰生产数据，而且**不复制一个字节**。

在 ClickHouse 里，可以。

这属于那种「感觉像魔法」的功能。但它其实是 ClickHouse 存储数据方式的非常干净的推论。

尽管这个功能在 ClickHouse 文档里[已有记载](https://clickhouse.com/docs/sql-reference/statements/create/table#with-a-schema-and-data-cloned-from-another-table)，实践中仍然出人意料地少被使用。

> 在 [ClickHouse Cloud](https://clickhouse.com/cloud) 里，这个模式还能再延伸一步：
> 克隆生产表，然后在[算力资源隔离的独立服务](https://clickhouse.com/blog/introducing-warehouses-compute-compute-separation-in-clickhouse-cloud)上跑测试。

这篇我们就往深处看：表克隆在底层是怎么实现的，以及为什么是不可变的 data part 让它成为可能。

**更想看快速演示？**

Mark 录了一段关于表克隆的简短讲解（视频地址：`https://www.youtube.com/embed/y_9Q_Us-yhA`）。

## 回顾：不可变的 data part 模型 {#reminder_the_immutable_data_part_model}

每一次向 ClickHouse 表插入数据，都会在磁盘上产生一个新的、自包含的、不可变的 [data part](https://clickhouse.com/docs/parts)。

为了示意，我们用一个 orders 表跟踪每个客户的总收入：

```sql
CREATE TABLE orders
(
    order_id UInt32,
    customer String,
    total UInt32
)
ENGINE = MergeTree
ORDER BY order_id;
```

对 orders 表执行这次插入：

```sql
INSERT INTO orders VALUES
    (1001, 'Liam', 31000),
    (1002, 'Ben',   7500),
    (1003, 'Anna', 12000);
```

ClickHouse 会在磁盘上创建一个新的 part：

![](https://clickhouse.com/uploads/clone_tables_feb2026_image2_521b2b8d25.png)

在底层，这个 part 是磁盘上的一个**目录**，里面装着压缩过的**列文件**，表中每一列一个：order_id、customer、total。part 内的行按表的排序键物理有序——在这个例子里就是 order_id。

data part 是完全自包含的。它们包含解释自身内容所需的全部元数据，不依赖任何中心化的 catalog。上图中没有画出来，但 part 里还有额外的元数据文件，比如稀疏主索引、二级跳数索引、列统计、checksums、min-max 索引（如果用了分区）等等。

新数据到来时，ClickHouse 从不原地修改已有的 part，它永远写**新的 part**。

后台会把 part [合并](https://clickhouse.com/docs/merges)成更大的 part，以控制 part 数量并整理数据，但即便合并也产出**全新的 part**。

*（这个设计也是 ClickHouse 能做到[极高插入吞吐](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-concurrent-inserts-are-isolated-from-each-other)的原因：数据可以作为独立的 part 写入、无需全局同步，之后再在后台合并时[统一整理](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-merge-time-computation)。）*

同理，删除行……

```sql
DELETE FROM orders WHERE order_id = 1001;
```

……或者更新行……

```sql
UPDATE orders
SET total = 3600
WHERE order_id = 36043;
```

……的[实现方式](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)是：定位包含受影响行的那个 part，把改动应用后写出一个**新的 part**（或者 [part 片段](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates#stage-3-patch-parts--updates-the-clickhouse-way)），最终再移除旧的 part。

这种**严格不可变性**，正是「瞬时、零拷贝表克隆」得以成立的架构前提。

## 从不可变的 part 到瞬时克隆 {#from_immutable_parts_to_instant_clones}

当你执行……

```sql
CREATE TABLE staging CLONE AS production;
```

……ClickHouse **不会**复制生产表的数据。

### 不复制任何数据

因为 data part 是不可变的、永不原地修改，它们的内容可以被安全共享。

ClickHouse 不复制数据，而是为源表的每一个 part 在克隆表里建一个对应的 part 目录。如果源表有 142 个 part，克隆也会有 142 个 part。

克隆表 part 目录里的文件**硬链接**到源表 part 目录里的对应文件（本地文件系统上通过 [POSIX 硬链接](https://en.wikipedia.org/wiki/Hard_link)，S3 这类对象存储上通过元数据间接）。

这适用于 part 目录内的所有文件，既包括列数据文件，也包括稀疏主索引、二级跳数索引、列统计、checksums、min-max 索引这类元数据文件。

*为清楚起见，下文聚焦在列文件上解释机制。实际上，同一种硬链接行为作用于 part 目录内的每一个文件。*

### 克隆的行为与源表完全一致

在克隆的那一刻，新表拥有与源表完全相同数量的 data part，每个 data part 里拥有同样的列文件和索引。

因此克隆表的行为与原表完全一致：查询、mutation、后台合并、存储布局都按同样方式工作。没有「轻量模式」或降级模式——克隆从第一刻起就是一张功能完整的表。

> 如果你熟悉 Git，这本质上就是一个 fork：克隆表起始与原表相同，只有当你修改它时才分叉。

### 靠不可变性实现安全共享

生产表与克隆表之间共享列文件是安全的，因为任何修改（插入、删除、更新）永远产生包含新列文件的新 data part。

**如果你修改克隆表**：ClickHouse 只为克隆写新 part。原生产表继续引用那些未被改动的 part。

反过来，**如果生产表被修改**：它同样产生包含新列文件的新 part，而此前被引用的列文件只要克隆表的 data part 还引用着，就仍然留在原处（下文会解释，列文件只在没有任何表引用时才被删除）。

### copy-on-write 与存储效率

因此，只要两张表都不修改共享数据，**克隆几乎不占用额外的数据磁盘空间**。两张表所引用的对应 data part 目录，只不过共享同一批底层列文件。

只有当其中一张表的数据被修改时才会写出新 part，而且即便那时，也只写受影响的那部分数据。

> **part 级 copy-on-write**
> 即使在一张 PB 级的表里，更新一行也只重写包含它的那个 data part，**而不是整个数据集**。其他所有 part 保持共享、不被触碰。

这是存储设计的基本属性：修改被隔离在 part 级，而不是表级。

注意，**part 级 copy-on-write 并不是克隆特有的东西**。它是 ClickHouse 中所有数据修改都在用的基础机制，源表自己也是如此。

如前面解释的，数据修改的实现方式是：定位包含受影响行的 part，写出应用了改动的新 part，最终移除旧 part。

这**就是** part 级 copy-on-write。克隆没有引入新的写入路径，它复用的正是支撑所有数据修改的那套存储机制。

{{< figure src="/images/posts/clickhouse/blog-0858-table-cloning/01-flow.svg" caption="克隆只建立 part 目录并通过硬链接共享文件，不复制字节；对克隆执行 UPDATE 只重写被命中的那个 part，其余 part 与源表继续共享同一批列文件。" >}}

### 源表不再特殊

因为 part 是各自独立共享的，**克隆之后源表就不再特殊了**——它只是另一张引用同样列文件的表。你可以把源表 drop 掉，只要克隆表的 data part 还在引用，列文件就会留在磁盘上。底层列文件只有在没有任何表（以及没有任何运行中的查询）引用它们之后才会被移除。

### 瞬时克隆，与表大小无关

克隆耗时实际上与表大小无关。

无论源表是几百万行还是几万亿行、哪怕是 PB 级数据，**克隆都近乎瞬时完成**。

严格来说，克隆耗时正比于 data part 的数量（而不是行数或字节数），因为 ClickHouse 只是建立对应的 part 目录和对已有文件的硬链接。这些都是轻量的文件系统操作，所以实践中即便对非常大的表，克隆依然极快。

为了看清它在实践中如何发生，我们图解一遍。

## copy-on-write 实战（图解） {#copy_on_write_in_action}

下面的图示意前面描述的 part 级 copy-on-write 行为。

第一张图画的是：克隆表 data part 里的列文件，如何硬链接到源表 data part 的列文件。

![](https://clickhouse.com/uploads/clone_tables_feb2026_image3_d323c0323d.png)

*为简化起见，图中只标出了列文件。实际上 data part 还包含稀疏主索引、二级跳数索引、列统计、checksums、min-max 索引等元数据文件。part 目录内的整套文件都是硬链接的。*

而当克隆表被更新……

```sql
UPDATE cloned_orders
SET total = 3600
WHERE order_id = 36043;
```

……就发生了一次 copy-on-write：

![](https://clickhouse.com/uploads/clone_tables_feb2026_image4_0b8375336b.png)

如前所述，这次重写发生在 **part 级**：只有包含受影响行的那个 data part 被替换掉，其他所有 part 保持共享、不被触碰。

克隆表中受影响的 data part 被重写为一个新的物理 part，包含更新后的行。克隆表现在引用这个新写出的 part 目录，而不再引用它此前那个列文件硬链接自源表的目录。

克隆表原来那个 part 目录（含指向源表 part 列文件的硬链接）被移除——因为它已被新写出的 part 替换。

原生产表继续引用它那未被改动的 part 目录。

由于原表仍然引用着它那未改动的 part 目录（其列文件是从克隆表此前的 part 目录硬链接过来的），底层文件仍然留在磁盘上。

列文件只有在再没有任何表依赖它们时才会被移除。

这就是 ClickHouse 表克隆的核心机制。

不可变性让共享变得安全。part 级 copy-on-write 保证了隔离，**而无需重写整张表**。

现在我们已经看清底层如何运作，退一步看看它在实践中能带来什么。

## 把一切串起来 {#putting_it_all_together}

ClickHouse 的表克隆是一个出人意料地强大又实用的功能。

每当你需要一张表的**精确副本**：

* 用于 staging 环境
* schema 或索引实验
* 回填（backfill）
* 迁移
* 测试破坏性变更

你都能**瞬间**创建它，而不必冒生产数据的风险。

克隆起始是一份精确副本，之后独立演化；只要没有数据被修改，它几乎**不占额外存储**。

克隆感觉像魔法。

但它是 ClickHouse 存储数据方式的自然结果：不可变的 part 可以被安全共享，再叠加 part 级 copy-on-write 语义。

因为 part 永不原地修改，所以可以被复用。因为修改永远产生新 part，所以隔离得到保证。

结果就是一个简单、安全、存储高效、且实际上与表大小无关的功能。

而在 ClickHouse Cloud 里，克隆出来的表还可以选择在隔离的算力服务上查询，这样你的生产数据**和**生产算力都不会被打扰。

> 💡 **译注**：为什么说这不是 ClickHouse 的「特殊功能」，而是一个必然结果？关键在于区分「数据结构不可变」和「数据不可变」：part 不可变意味着任何一个 part 的内容在其生命周期内是常量，于是「引用它」和「复制它」在语义上等价——只要修改永远产生新的常量，就不需要为了让一方改动不影响另一方而预先拷贝。反过来看，任何依赖「原地更新」的存储引擎都做不到零拷贝克隆，因为克隆一旦要承受写入，就必须提前物化一份独立的字节。理解这一点之后，你会发现 limit 也很清楚：这个机制省的是**数据**拷贝，不省 part 目录和硬链接的开销，所以 part 数量极多的表（比如没有做好合并、part 数上万）克隆会变慢；另外在 S3 上「硬链接」是靠元数据间接模拟的，因此它省的是对象存储的重复写入，而不是把延迟降到零。

---

## Ready to get cloning?

想看看 ClickHouse 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-78-ready-to-get-cloning-sign-up&utm_blogctaid=78)

---

## 总结

- **零拷贝的根源是不可变性，不是某个特殊情况优化**：part 一旦写出就不再改变内容，所以「共享」与「复制」在语义上等价。克隆只是建目录 + 硬链接，因此耗时正比于 part 数量而非数据量。
- **copy-on-write 发生在 part 级，不在表级**：改一行只重写包含它的那个 part，其余 part 继续共享。这既是克隆安全的保证，也是 ClickHouse 所有数据修改（`INSERT`/`DELETE`/`UPDATE`/合并）的统一机制——克隆没有引入新写入路径。
- **克隆之后源表不再特殊**：两张表只是指向同一批文件的平级引用，源表可以被 `DROP` 而数据仍在。文件真正被回收的条件是「没有任何表、也没有任何运行中的查询引用它」。
- **省的是数据，不省元数据**：每个 part 都要建目录和硬链接，所以 part 数量爆炸（合并不及时）的表克隆会变慢；在 S3 上硬链接是靠元数据间接模拟的，省的是重复写入而不是延迟。
- **适用边界**：staging 环境、schema/索引实验、backfill、迁移、破坏性变更测试都直接可用；配合 ClickHouse Cloud 的独立 compute 服务，还能把「数据隔离」升级成「数据和算力都隔离」。
- 一句话概括：这个功能「感觉像魔法」，但只是把「part 永不原地修改」这条设计原则的价格兑现出来而已。
