# 上手 ClickHouse？13 个常见错误与规避方法

> 原文标题：Getting started with ClickHouse? 13 mistakes and how to avoid them
> 原文链接：https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse
> 发布日期：2026-02-28
> 原文作者：Dale McDiarmid, Tom Schreiber and Geoff Genz

---

## 核心要点

- **「Too many parts」几乎全部来自写入形态，而不是配置问题**：分区键基数大于 1000、单次 INSERT 行数太少、物化视图过多都会推高 part 数量，超过 `parts_to_throw_insert` 与 `max_parts_in_total` 就报错。
- **先纵向、再横向**：ClickHouse 天生能吃满一台机器的全部核数与内存，`max_threads` 默认等于核数，两台机器足以覆盖绝大多数场景；过早分片会让 JOIN 数据上网络，反而更慢。
- **改数据有两条路**：经典 `ALTER TABLE ... UPDATE` 重写整个 part，适合低频批量；**lightweight update** 只写 patch part，官方实测在某些负载下快 **1000 倍**，且删除也走同一机制（`_row_exists = 0`）。
- **稀疏主索引决定一切**：主键列控制在 2–3 个以内，并按**基数升序**排列，才能同时拿到好的过滤效果与压缩率；跳过索引不该是第一选择。
- **`LIMIT` 不保证提前终止**：只有当查询能流式执行时才短路。示例里 `optimize_aggregation_in_order=0` 扫了 2755 万行 209 MB 用了 3.028 秒，设为 1 后只读 481 万行 36.48 MB，0.999 秒返回。
- **物化视图不是免费的**：每个增量视图在每次 INSERT 时都要跑一遍 SELECT 并在目标表产生新 part，单表超过 50 个视图通常已经过多；源表被 mutation 或 drop partition 改动后，目标表不会自动同步。

## 导读

这是一篇面向新用户的「踩坑总目录」，作者把支持团队最常遇到的 13 类问题按出现频率和杀伤力排开，从 part 膨胀、过早横向扩展到 mutation 痛苦、Nullable 滥用、去重语义、主键选错、跳过索引误用、`LIMIT` 不短路、表变只读、内存超限、物化视图、生产环境开实验特性。它回答的不是「ClickHouse 怎么用」，而是「为什么我用着用着就出问题」——每一条都给出了机制层面的解释与正确的做法。读完你会拿到一份可用于代码评审与容量规划的检查清单，也能判断某个报错到底该调参数还是该改数据模型。

---

在 ClickHouse，我们一直在琢磨新用户的上手体验。ClickHouse 是一个复杂而强大的软件，它为很多人引入了新的概念，也因此容易出错。这篇文章里，我们挑出最常看到的 13 个新用户错误，讲清它们为什么会发生，以及正确的做法是什么。

对于在大规模场景下管理 ClickHouse 遇到挑战的用户，[ClickHouse Cloud](https://clickhouse.cloud/signUp) 会自动处理许多常见的上手与后续扩缩容难题。

## 1. part 太多

一个很常见的 ClickHouse 报错：

```
DB::Exception: Too many parts
```

这个错误通常出现在插入数据时，会出现在 ClickHouse 日志里，或者作为 INSERT 请求的响应返回。要理解这个错误，用户需要先理解 ClickHouse 里 part 这个概念。

ClickHouse 中的一张表由若干 data part 组成，这些 part 按用户指定的主键排序（默认就是建表时的 ORDER BY 子句，细节见[索引设计](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design)）。当我们往表里插入数据时，会创建独立的 [data part](https://clickhouse.com/docs/parts)，每个 part 都按主键做字典序排序。举例来说，如果主键是 `(CounterID, Date)`，那么 part 内的数据先按 `CounterID` 排序，在每个 `CounterID` 取值内部再按 `Date` 排序。后台，ClickHouse 会合并 data part 以获得更高的存储效率，思路类似[日志结构合并树](https://en.wikipedia.org/wiki/Log-structured_merge-tree)。每个 part 都有自己的主索引，用于高效扫描并定位值落在 part 内的什么位置。part 被合并时，其主索引也会一并合并。

![sins-01-parts.png](https://clickhouse.com/uploads/sins_01_parts_db7108e636.png)

随着 part 数量增长，查询必然变慢，因为要评估更多索引、读取更多文件。part 数很高时，用户还可能遇到启动变慢。因此，创建过多 part 会导致内部合并变多，形成一种「必须把 part 数压低、把查询性能保住」的压力。合并虽然并发进行，但在误用或配置不当的情况下，part 数量会超出内部可配置的上限（[parts_to_throw_insert](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings/#parts_to_throw_insert)、[max_parts_in_total](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings/#max_parts_in_total)）。虽然可以调整这些上限——代价是查询性能——但往往需要调整本身就已经说明你的用法模式有问题。高 part 数除了让查询退化，在副本配置下还会给 ClickHouse Keeper 带来更大压力。

那么，part 到底怎么会多起来？

### 分区键选得不好

一个常见原因是使用了[基数](https://en.wikipedia.org/wiki/Cardinality)过高的分区键。建表时用户可以选择一列作为分区键，数据会按它分隔。每个键值都会创建一个新的文件系统目录。这本来是一种数据管理技巧，让用户能在逻辑上干净地把表内数据切开，配合 DROP PARTITION 之类的操作可以快速删除某个子集。但这项强大的功能很容易被误用——用户把它当成一种简单的查询优化手段。

{{< figure src="/images/posts/clickhouse/blog-0418-common-getting-started-issues-with-clickhouse/01-flow.svg" caption="part 的生命周期：一次 INSERT 攒成批、按主键排序生成 data part，只有同一分区内的 part 才会被后台合并，因此分区键的基数直接决定了合并能否收敛。" >}}

关键在于：**属于不同分区的 part 永远不会被合并**。如果选了 `date_time_ms` 这种高基数的键做分区键，那么散落在几千个目录里的 part 就永远不可能是合并候选，于是突破预设上限，并在后续 INSERT 时报出「Too many inactive parts (N). Parts cleaning are processing significantly slower than inserts」。解决很简单：选一个[基数小于 1000 的分区键](https://clickhouse.com/docs/optimize/partitioning-key)。

![sins-02-partitioning.png](https://clickhouse.com/uploads/sins_02_partitioning_14b984c2bf.png)

> 💡 **译注**：为什么分区键的基数会成为 hard limit 而不是「性能调优项」？因为合并的候选集被分区**物理隔开**：MergeTree 的合并调度以分区为单位，跨分区的 part 没有可比区间，连比较都不会做。这与「索引没选好导致查询慢」是两种性质的问题——后者可以调参缓解，前者让后台进程根本无法回收小 part，最终表现为写入被拒绝。所以基数小于 1000 不是经验值，而是「1 个分区 = 1 个独立合并域」这条结构约束的推论。

### 大量小批量插入

除了分区键选得不好，这个问题也会由大量小插入引发。每次 INSERT 都会把一个插入块转换成一个 part。因此为了让 part 数可控，用户应该在客户端缓冲数据，以[批](https://clickhouse.com/docs/optimize/bulk-inserts)的方式写入——每次插入至少 1000 行，而 10000 到 100000 行是最佳区间。如果客户端没法缓冲，可以把这件事交给 ClickHouse，即使用[异步插入](https://clickhouse.com/docs/optimize/asynchronous-inserts)。此时 ClickHouse 会先在内存中缓冲插入，再把它们作为一个批式 part 刷进底层表。刷盘在满足某个可配置阈值时触发：缓冲区大小上限（`async_insert_max_data_size`，默认 1MB）、时间阈值（`async_insert_busy_timeout_ms`，默认 1 秒）或排队查询数上限（`async_insert_max_query_number`，默认 100）。由于数据在刷盘前一直放在内存里，把 `wait_for_async_insert=1`（默认值）设好很重要——这样客户端只有在数据安全落盘之后才收到确认，避免在刷盘前服务器崩溃导致静默丢数据。

![sins-03-async_inserts.png](https://clickhouse.com/uploads/sins_03_async_inserts_f51b9d0035.png)

[Buffer 表](https://clickhouse.com/docs/en/engines/table-engines/special/buffer/)是历史上的替代方案。它独特的优点是数据还在缓冲区、尚未刷到目标表时就可以被查询。但 Buffer 表有显著缺点：不参与复制、不兼容 FINAL 与 SAMPLE、服务器异常重启会丢数据。在采用 SharedMergeTree 的 ClickHouse Cloud 里，每个节点维护独立的缓冲状态，复杂度更高。几乎所有场景下都推荐异步插入；只有在「必须在刷盘前查询缓冲区数据」是硬需求时，才应考虑 Buffer 表。

### 物化视图过多

这个错误的另一个可能来源是物化视图过多。物化视图本质上是一个触发器，在块被插入表时执行。它先对数据做变换（比如一次 GROUP BY），再把结果插入另一张表。这种手法常用于在 INSERT 时预计算聚合，从而加速特定查询。用户创建的这些物化视图可能产生大量 part。一般来说，我们建议在创建视图时清楚其中的成本，并在可能的情况下合并它们。

![sins-04-mvs.png](https://clickhouse.com/uploads/sins_04_mvs_1f872af2fa.png)

上面这份清单并没有穷尽这个错误的所有成因。例如 mutation（下面会讨论）也会造成合并压力与 part 堆积。最后要说明：这个错误虽然最常见，但它只是上述误配置的一种表现形式。比如糟糕的分区键还会带来别的问题，包括但不限于「文件系统 inode 耗尽」、备份耗时过长、复制延迟（以及 ClickHouse Keeper 高负载）。

## 2. 过早横向扩展

我们经常遇到自管理的新用户来问编排方案，以及怎么扩到几十甚至上百个节点。虽然 Kubernetes 这类技术让无状态应用的多实例部署变得相对简单，但在几乎所有情况下，ClickHouse 都不需要这种模式。不同于其他可能受固有上限（例如 JVM 堆大小）而限制机器规格的数据库，ClickHouse 是从底层开始就为吃满整机资源而设计的。我们经常看到把 ClickHouse 部署在数百核、数 TB 内存、数 PB 磁盘的服务器上的成功案例。大多数分析查询都有排序、过滤、聚合阶段，每个阶段都能独立并行，并且默认会使用[与核数相同的线程数](https://clickhouse.com/docs/operations/settings/settings#max_threads)，从而为单条查询吃满整机资源。

![sins-05-vertical_scale.png](https://clickhouse.com/uploads/sins_05_vertical_scale_d36926028c.png)

先纵向扩展有若干好处：主要是成本效率更高、运维拥有成本更低，以及因为 JOIN 这类操作要在网络上搬运的数据更少而带来更好的查询性能。当然，基础设施需要有冗余，但除最大规模的场景外，两台机器就足够了。

ClickHouse Cloud 同时支持纵向扩展（增大副本规格）与横向扩展（增加副本数），其存算分离架构（[SharedMergeTree](https://clickhouse.com/docs/cloud/reference/shared-merge-tree)）让两种方式都很顺滑。扩缩容选项的细节见 [Cloud 扩缩容文档](https://clickhouse.com/docs/manage/scaling)。我们强烈建议先考虑纵向扩展，再考虑横向。一句话：先纵向，再横向。

---

## 立即开始

对于在大规模场景下管理 ClickHouse 遇到挑战的用户，ClickHouse Cloud 会自动处理许多常见的上手与后续扩缩容难题。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-87-get-started-today-sign-up&utm_blogctaid=87)

---

## 3. mutation 的痛苦

虽然在 OLAP 场景里很少见，但修改数据的需求有时无法避免。ClickHouse [在不可变数据上表现最好](https://clickhouse.com/docs/optimize/avoid-mutations)，任何要求写入后再更新数据的设计模式都应仔细审视。话虽如此，ClickHouse 提供了两种原地修改数据的机制：

* 通过 [ALTER TABLE ... UPDATE](https://clickhouse.com/docs/en/sql-reference/statements/alter/update/) 的**经典 mutation**——它会重写整个 data part，适合低频、批量的修改。
* 由 **patch part** 支撑的 [UPDATE](https://clickhouse.com/docs/sql-reference/statements/update) **轻量更新**——它只把变更的列值写成紧凑的增量 part，对频繁或点状的更新效率高得多。

### 经典 mutation

经典 mutation 的做法是重写包含受影响列的整个 data part。这个过程依赖与合并相同的线程池。在自管理的副本环境里，每个副本都必须独立应用该 mutation。因此 mutation 既耗 CPU 又耗 IO，应当谨慎调度，并把执行权限限制给管理员。mutation 带来的资源压力会以多种方式显现：通常会看到原本按计划进行的合并堆积起来，进而引发前面说的「part 太多」；此外用户还可能遇到复制延迟。[system.mutations](https://clickhouse.com/docs/en/operations/system-tables/mutations#system_tables-mutations) 表可以让管理员了解当前已调度的 mutation。注意 mutation 可以用 [KILL MUTATION](https://clickhouse.com/docs/en/sql-reference/statements/kill#kill-mutation) 查询取消，但**不能回滚**。

![sins-06-mutations.png](https://clickhouse.com/uploads/sins_06_mutations_647f7d67d9.png)

### 用 patch part 做轻量更新

[轻量更新](https://clickhouse.com/docs/sql-reference/statements/update)走的是完全不同的路线。它不重写整个 data part，而是创建一个小的、紧凑的「patch part」，其中只包含变更的列值以及用于定位受影响行的元数据。这些 patch 在读取时即时生效（因此变更立即可见），并在常规后台合并中高效物化——搭的是 ClickHouse 本来就要做的活。对许多负载来说，它比经典 mutation [快达 1000 倍](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)。同一机制也能用于删除：通过 patch part 设置 `_row_exists = 0` 掩码，而不是重写列。想深入了解 patch part 的工作原理，可以看我们关于 ClickHouse 快速 UPDATE 的系列文章：[第 1 部分——专用引擎](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)与[第 2 部分——SQL 风格更新](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)。

### ClickHouse Cloud 中的 mutation

在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 中，表使用 [SharedMergeTree](https://clickhouse.com/docs/cloud/reference/shared-merge-tree) 引擎，数据存在共享对象存储里，元数据通过 ClickHouse Keeper 协调。这个架构改变了 mutation 的图景：由于副本之间不直接通信、所有数据都在共享存储里，mutation 无需在每个副本上独立应用——被重写的 part 写入共享存储，通过元数据更新对所有副本可见。这带来更快的 mutation 执行，也消除了自管理集群在重 mutation 负载下可能遇到的复制延迟。经典 mutation 与基于 patch part 的轻量更新在 ClickHouse Cloud 中都可用。

### 去重

我们经常看到用户因为重复数据而需要调度合并。通常我们建议用户在上游解决这个问题，在插入 ClickHouse 之前先去重。如果做不到，用户有几个选项：查询时去重，或者使用 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree/)。

查询时去重可以这样实现：按能唯一标识一行的字段分组，用 [argMax](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/argmax/) 函数配合日期字段来确定其他字段的最新取值。[ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree/) 则允许排序键（ORDER BY 键）相同的行在合并时被去重。注意这只是「尽力而为」：有时 part 不会被合并，因为合并进程的调度间隔并不确定，因此它**不保证**没有重复。用户也可以使用 [FINAL](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree#query-time-de-duplication--final) 修饰符，在 `SELECT` 时强制去重。FINAL 确实有额外开销，但在近几个版本里性能已有显著改进，包括多线程处理，对许多生产负载已经适用。

在需要从 ClickHouse 删除数据的场景（例如合规或去重），用户也可以用轻量删除代替 mutation。它的形式是 [DELETE 语句](https://clickhouse.com/docs/en/sql-reference/statements/delete/)，接受 WHERE 子句来筛选行。这只把行标记为已删除，这些标记会在查询时把行过滤掉，并在 part 合并时被移除。

![sins-07-lightweight_deletes.png](https://clickhouse.com/uploads/sins_07_lightweight_deletes_e11f6a6988.png)

轻量删除是可用于生产的功能，在多数情况下比 mutation 更高效——除非你要做大规模批量删除。注意轻量删除目前不兼容带 projection 的表。

## 4. 处理复杂与半结构化数据

除了常见的原始类型，ClickHouse 对复杂类型有丰富支持，例如 [Nested](https://clickhouse.com/docs/en/sql-reference/data-types/nested-data-structures/nested/#nestedname1-type1-name2-type2-)、[Tuple](https://clickhouse.com/docs/en/sql-reference/data-types/tuple)、[Map](https://clickhouse.com/docs/en/sql-reference/data-types/map) 和 [JSON](https://clickhouse.com/docs/en/sql-reference/data-types/json)。总的原则很简单：如果你清楚自己的数据结构，显式定义的列总能给你最好的压缩、插入性能与查询速度。但当数据确实是半结构化、schema 会演化时，ClickHouse 的原生 JSON 类型就是为此而生的。

### 面向半结构化数据的 JSON 类型

ClickHouse 提供[原生 JSON 数据类型](https://clickhouse.com/docs/en/sql-reference/data-types/json)，专门为[优化 JSON 数据的存储与处理](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql)而构建。在底层，ClickHouse 把 JSON 路径存成专门的子列——透明地把你的 JSON 展平成真实列，享受完整压缩与向量化处理。

[默认情况下，最多 1024 条不重复路径会被存成专门子列](https://clickhouse.com/docs/sql-reference/data-types/newjson#reaching-the-limit-of-dynamic-paths-inside-json)。超出这个上限的路径会[存进一种高效的共享数据结构](https://clickhouse.com/blog/json-data-type-gets-even-better)。

JSON 子列可以用于排序键表达式与数据跳过索引，从而获得普通列可用的同等查询优化。

不过，JSON 类型不能替代 schema 设计。对于结构已知且稳定的列，显式列定义始终提供最佳性能。正确的做法是：你理解的那部分数据用显式列，真正动态的那部分用 JSON 类型。

## 5. 滥用 Nullable

我们经常看到用户伸手去用 [Nullable](https://clickhouse.com/docs/sql-reference/data-types/nullable) 类型，它允许列存储 Null 值。在底层，这会额外创建一个 UInt8 类型的列。每次使用 Nullable 列时，这个额外的列都要参与处理。这既多占存储空间，也几乎总会对性能产生负面影响。

大多数情况下，我们建议[完全避免使用 Nullable 列](https://clickhouse.com/docs/optimize/avoid-nullable-columns)。改用某种能代表 Null 的默认值，例如 String 列用空字符串。

## 6. 插入时去重

新用户常常对 ClickHouse 的[去重策略](https://clickhouse.com/docs/guides/developer/deduplication)感到意外。典型情形是同样的插入看起来毫无效果。例如下面这段：

```sql
CREATE TABLE temp
(
   `timestamp` DateTime,
   `value` UInt64
)
ENGINE = MergeTree
ORDER BY tuple()

INSERT INTO temp VALUES ('2022-10-21', 10), ('2022-10-22', 20), ('2022-10-23', 15), ('2022-10-24', 18)
INSERT INTO temp VALUES ('2022-10-21', 10), ('2022-10-22', 20), ('2022-10-23', 15), ('2022-10-24', 18)

clickhouse-cloud :) SELECT * FROM temp

SELECT *
FROM temp

┌───────────timestamp─┬─value─┐
│ 2022-10-21 00:00:00 │    10 │
│ 2022-10-22 00:00:00 │    20 │
│ 2022-10-23 00:00:00 │    15 │
│ 2022-10-24 00:00:00 │    18 │
└─────────────────────┴───────┘
```

注意上面的例子里插入了 8 行，但 SELECT 只显示 4 行。新用户可能会对此感到意外。这个行为来自 [`replicated_deduplication_window`](https://clickhouse.com/docs/operations/settings/merge-tree-settings#replicated_deduplication_window) 设置。

数据插入 ClickHouse 时，会创建一个或多个[块](https://clickhouse.com/docs/operations/settings/settings#max_insert_block_size)（part）。在副本环境里（例如 [ClickHouse Cloud](https://clickhouse.cloud/signUp)），还会把哈希写进 ClickHouse Keeper。后续插入的块会与这些哈希比对，若匹配就被忽略。这很有用，因为它让客户端在没收到 ClickHouse 确认（比如网络中断）时可以安全地重试插入。但这要求块完全一致，即大小相同、行相同、顺序也相同。这些哈希只保留最近的 100 个块，虽然这个值可以[修改](https://clickhouse.com/docs/operations/settings/merge-tree-settings#replicated_deduplication_window)；注意数值越大，插入会越慢，因为要做更多比对。

![sins-08-deduplication.png](https://clickhouse.com/uploads/sins_08_deduplication_c9f39896d5.png)

同样的行为可以通过 [`non_replicated_deduplication_window`](https://clickhouse.com/docs/operations/settings/merge-tree-settings#non_replicated_deduplication_window) 设置作用于非副本实例。此时哈希存在本地磁盘上。

## 7. 主键选得不好

ClickHouse 的新用户常常难以完全理解它的主键概念。不同于基于 [B(+)-Tree](https://en.wikipedia.org/wiki/B%2B_tree) 的 OLTP 数据库——它们为快速定位特定行而优化——[ClickHouse 使用稀疏索引](https://clickhouse.com/docs/optimize/sparse-primary-indexes)，为每秒数百万行插入与 PB 级数据集而设计。与 OLTP 数据库不同，这个索引依赖磁盘上的数据是有序的，以便快速识别**可能**匹配查询的行组——这在分析查询里是常见需求。索引实际上让 part 文件中匹配的区段在处理引擎流式读入之前就被快速定位。关于数据在磁盘上的布局细节，我们强烈[推荐这篇指南](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design/#data-is-stored-on-disk-ordered-by-primary-key-columns)。

![sins-09-primary_index.png](https://clickhouse.com/uploads/sins_09_primary_index_d3f166fa7d.png)

这种做法在查询性能与压缩率上的效果，取决于用户在建表时通过 ORDER BY 子句[选出了好的主键列](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)。一般来说，用户应该选那些经常用于过滤表的列，超过 2 到 3 个列很少有必要。这些列的顺序至关重要，会影响压缩以及对首列之后各列的过滤。为了让查询中对次级键列也能高效过滤、同时兼顾表列文件的压缩率，最优做法是把主键里的列**按基数升序排列**。完整的原因解释见[这里](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-cardinality)。

> 💡 **译注**：为什么「基数升序」比「最常用的列放前面」更重要？稀疏索引的粒度是 granule（默认 8192 行），而一个 granule 能否被跳过，取决于索引里记录的边界值与查询条件是否相交。把低基数列放在前面，相当于先把数据切成少数几个大片（例如按天），在每个大片内部再按高基数列有序——这样「按天 + 按用户」这类组合条件能同时把两级剪枝都用上。反过来把高基数列放前面，低基数列在大片内部已经无序，第二个条件就退化成「在剩余 granule 里逐块检查」，而压缩也会因为相邻行不再相似而变差。这也是为什么「按基数升序」同时改善过滤与压缩——两者都由「相邻行的相似度」决定。

---

## 立即开始

对于在大规模场景下管理 ClickHouse 遇到挑战的用户，ClickHouse Cloud 会自动处理许多常见的上手与后续扩缩容难题。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-88-get-started-today-sign-up&utm_blogctaid=88)

---

## 8. 滥用数据跳过索引

需要加速查询时，主键理所当然地是用户的第一件工具。但一张表只能有一个主键，而查询的访问模式可能让它失效——即对多样的使用场景来说，总会有无法有效利用主键的查询。这时应用 WHERE 条件时 ClickHouse 可能被迫对每一列做全表扫描。通常这仍然足够快，但在某些情况下用户会伸手去用[数据跳过索引](https://clickhouse.com/docs/en/guides/improving-query-performance/skipping-indexes)，希望轻松加速这些查询。

这些索引会新增一些数据结构，让 ClickHouse 能跳过那些保证不含匹配值的大块数据。更具体地说，它们为[数据块（granule）建立索引](https://clickhouse.com/docs/en/guides/improving-query-performance/skipping-indexes/#basic-operation)（实际上就是 mark），从而在 WHERE 条件不满足时把这些块跳过。

![sins-10-skipping_index.png](https://clickhouse.com/uploads/sins_10_skipping_index_21ace4e3eb.png)

在某些情况下它们确实能加速特定查询，但通常被过度使用、并不直观，而且[需要精心设计才有效](https://clickhouse.com/docs/en/guides/improving-query-performance/skipping-indexes/#skip-index-types)。结果就是，我们经常看到它们只是把表设计搞复杂、拖慢插入性能，[却很少改善查询性能](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-multiple#note-about-data-skipping-index)。我们始终鼓励用户去读相关概念与[最佳实践](https://clickhouse.com/docs/en/guides/improving-query-performance/skipping-indexes/#skip-best-practices)。

大多数情况下，只有在其他替代方案都用尽之后才应考虑跳过索引——具体来说，这项高级功能应当在考察过其他方案之后再用，例如[修改主键](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-multiple#options-for-creating-additional-primary-indexes)、使用 projection 或物化视图。总的来说，只有当主键与目标非主键列/表达式之间存在强相关时，才考虑跳过索引。若没有任何真实的关联，跳过索引会对大部分块都判定「匹配」——结果所有 granule 仍被读进内存并逐个评估。此时索引的成本白白付出，实际上还拖慢了全表扫描。

## 9. LIMIT 不总能短路，以及点查

我们经常发现从 OLTP 过来的新用户用 LIMIT 子句限制返回行数来优化查询。如果来自 OLTP 数据库，这直觉上应该能优化查询：返回的数据更少，结果肯定更快？答案是既对也不对。

这种手法的效果取决于查询能否完全以[流式方式](https://clickhouse.com/docs/en/sql-reference/statements/select/#implementation-details)执行。某些查询，例如 `SELECT * FROM table LIMIT 10`，只会扫描最前面几个 part 的少数 [granule](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design)，凑够 10 行就返回结果。如果用户按主键字段排序 SELECT，由于 [`optimize_read_in_order`](https://clickhouse.com/docs/en/sql-reference/statements/select/order-by/#optimization-of-data-reading) 设置默认为 1，也同样成立。但如果用户执行 `SELECT a from table ORDER BY b LIMIT N`，而表是按 `a` 而不是 `b` 排序的，ClickHouse 就无法避免读取整张表——也就是说查询不可能提前终止。

对于聚合，情况更复杂一些。除非用户按主键分组并设置 [`optimize_aggregation_in_order=1`](https://clickhouse.com/docs/en/operations/settings/settings/#optimize_aggregation_in_order)，否则同样需要全表扫描。在这个设置下，一旦取得足够的结果就会发出传播信号。只要查询的前序步骤能够流式输出数据（例如过滤），这个机制就会生效，查询会提前终止。但通常情况下，聚合必须消费完全部表数据之后才能返回，并把 LIMIT 作为最后一步应用。

举个例子，我们用 [UK Property Price Paid 教程](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)里的表，共 2755 万行。这个数据集在我们的 play.clickhouse.com 环境里可用。

在 `optimize_aggregation_in_order=0` 下，这个按主键分组的聚合查询会先做全表扫描，再应用 LIMIT 1：

```sql
clickhouse-cloud :) SELECT
    postcode1, postcode2,
    formatReadableQuantity(avg(price)) AS avg_price
FROM uk_price_paid
GROUP BY postcode1, postcode2
LIMIT 1;

┌─postcode1─┬─postcode2─┬─avg_price───────┐
│ AL4       │ 0DE       │ 335.39 thousand │
└───────────┴───────────┴─────────────────┘

Elapsed: 3.028 sec, read 27.55 million rows, 209.01 MB.
```

在 `optimize_aggregation_in_order=1` 下，查询能够走捷径，从而处理更少的数据：

```sql
clickhouse-cloud :) SELECT
       postcode1, postcode2,
       formatReadableQuantity(avg(price))  AS avg_price
FROM uk_price_paid
GROUP BY postcode1, postcode2
LIMIT 1
SETTINGS optimize_aggregation_in_order = 1;

┌─postcode1─┬─postcode2─┬─avg_price───────┐
│ AL4       │ 0DE       │ 335.39 thousand │
└───────────┴───────────┴─────────────────┘

Elapsed: 0.999 sec, read 4.81 million rows, 36.48 MB.
```

我们也看到即使是经验丰富的用户，也会在表有很多分片的多节点环境里被 LIMIT 不太明显的行为绊住。[分片](https://clickhouse.com/docs/shards)让用户能把数据切分或复制到多个 ClickHouse 实例上。当带 LIMIT N 子句的查询被发到分片表（例如通过 distributed 表），这个子句会被下推到每个分片。每个分片接着都要汇总出前 N 个结果并返回给协调节点。当用户跑需要全表扫描的查询时，这一点会特别吃资源。这类查询通常是「点查」，目标只是识别出几行。虽然[在 ClickHouse 里可以通过精心设计索引来实现](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-uuids)，但一个未优化的版本加上 LIMIT 子句，可能会极其耗资源。

## 10. 表变成只读

在自管理的副本环境里，当某个节点与协调服务的连接断开时，表可能意外变成只读。这时受影响的节点无法再参与复制，并会拒绝写入，直到连接恢复。最常见的原因是协调服务资源不足——在生产环境把它和 ClickHouse 放在同一台机器上，或者分配的内存与 CPU 不够。通常通过确保协调服务运行在资源充足的专用硬件上来解决。

[ClickHouse Keeper](https://clickhouse.com/docs/en/guides/sre/keeper/clickhouse-keeper) 是自管理部署推荐的协调服务。它为 ClickHouse 专门打造，用 C++ 编写（所以不需要 JVM 调优），并且比 ZooKeeper 与 ClickHouse 的元数据模式兼容性更好。对于仍在跑 ZooKeeper 的部署，建议迁移到 ClickHouse Keeper。

这个问题不影响 ClickHouse Cloud，那里的协调是完全托管的。

## 11. 查询内存超限

作为新用户，ClickHouse 常常显得像魔法——每条查询都超快，哪怕是在最大的数据集和最有野心的查询上。但真实世界的使用终究会测试 ClickHouse 的极限。查询超出内存可能有多种原因。最常见的是在高基数字段上做大的 JOIN 或聚合。如果性能关键、而这些查询又必须支持，我们常建议用户干脆扩容——[ClickHouse Cloud](https://clickhouse.cloud/signUp) 会自动、毫不费力地做到这一点，保证你的查询保持响应。在自管理集群里这有时不那么容易，用户有几个选项：

### 聚合

对内存密集的聚合或排序场景，用户可以使用 [`max_bytes_before_external_group_by`](https://clickhouse.com/docs/operations/settings/settings#max_bytes_before_external_group_by) 与 [`max_bytes_before_external_sort`](https://clickhouse.com/docs/operations/settings/settings#max_bytes_before_external_sort) 设置。前者在[这里](https://clickhouse.com/docs/en/sql-reference/statements/select/group-by/#group-by-in-external-memory)有详细讨论。概括地说，这保证在超出内存阈值时聚合可以「溢写」到磁盘。这会影响查询性能，但有助于避免查询耗尽内存。后一个排序设置解决的是内存密集排序的类似问题。这在分布式环境里尤其重要——协调节点要从子分片接收已排序的响应。此时协调服务器可能被要求对一个比可用内存更大的数据集排序。用 [`max_bytes_before_external_sort`](https://clickhouse.com/docs/en/sql-reference/statements/select/order-by/#implementation-details)，排序可以被允许溢写到磁盘。当用户在 `GROUP BY` 之后跟 `ORDER BY` 再跟 `LIMIT`，尤其查询是分布式的时候，这个设置也很有帮助。

### JOIN

ClickHouse 有[完整的 JOIN 支持](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)，包含所有标准 SQL join 类型，还有 `ANY`、`ASOF`、`SEMI`、`ANTI` 这类专用变体，能显著改善常见分析模式的性能。话虽如此，JOIN 天生是内存密集的操作，理解不同做法之间的取舍是避免内存问题的关键。

在 ClickHouse 里做高效 JOIN 的一般原则：

* **为你的数据选对算法。** ClickHouse 通过 [`join_algorithm`](https://clickhouse.com/docs/operations/settings/settings#join_algorithm) 设置提供多种 [join 算法](https://clickhouse.com/docs/guides/joining-tables)，各自在内存占用与性能之间取舍。Hash join 快，但受内存约束。Grace hash 把数据分区进多个桶，内存耗尽时溢写到磁盘。排序合并类变体（`partial_merge`、`full_sorting_merge`）在数据已预排序、或两侧都大到放不进内存时表现良好。当右表由字典或小的内存表支撑时，`direct` 算法相当于一次快速的键值查找。设置 `join_algorithm = 'auto'` 让 ClickHouse 在运行时根据可用资源自适应地选最优算法。
* **使用专用 join 类型。** `ANY JOIN` 只返回右表的第一条匹配行，对查找式富化查询来说快得多、也省内存。`ASOF JOIN` 专为时序数据而造，适用的场景是「需要最近匹配」而不是精确匹配。
* **尽早过滤。** 尽可能在 join 之前应用 WHERE 条件，以减少进入 join 操作的数据量。
* **把较小的表放在右边。** 对基于哈希的 join（默认）来说，ClickHouse 会用右侧构建内存哈希表。把较小的表放在右边能把内存占用降到最低。[ClickHouse 的查询规划器在判断出更优顺序时会自动重排 join 表](https://clickhouse.com/blog/clickhouse-release-25-12#join-reordering-primer)，但理解这条原则依然重要。

![sins-11-joins.png](https://clickhouse.com/docs/assets/ideal-img/joins-2.423394e.1600.png)

### 失控查询

内存问题的另一个成因是不受限制的用户。在这种情况下，我们看到用户发出失控查询，既没有[配额](https://clickhouse.com/docs/en/operations/quotas/)也没有[查询复杂度限制](https://clickhouse.com/docs/en/operations/settings/query-complexity/)。如果要把 ClickHouse 实例开放给广泛而多样的用户，这些控制手段对于提供健壮的服务是必不可少的。我们自己的 [play.clickhouse.com](https://play.clickhouse.com/play?user=play) 环境就有效利用它们来限制用量、提供稳定环境。

ClickHouse 还提供[内存超配（memory overcommit）能力](https://clickhouse.com/docs/en/operations/settings/memory-overcommit/)。历史上查询受 [`max_memory_usage`](https://clickhouse.com/docs/operations/settings/settings#max_memory_usage) 设置限制（默认 10GB），这是一个硬性且相当粗糙的上限。用户可以为此上调，代价是影响单条查询、并可能波及他人。内存超配允许更多内存密集的查询运行，只要资源条件允许。当[触及服务器内存上限](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#max_server_memory_usage)时，ClickHouse 会判断哪些查询超配最严重并尝试杀掉它。被杀的可能并不是触发这一状况的那条查询。如果不是，该查询会等待一段时间，让那条高内存查询被杀掉，然后再继续运行。这样一来，低内存查询总能运行，而更密集的查询可以在服务器空闲、资源可用时运行。这一行为可以在[服务器和用户](https://clickhouse.com/docs/en/operations/settings/memory-overcommit)两个层级调优。

## 12. 与物化视图相关的问题

[物化视图](https://clickhouse.com/docs/en/materialized-view)是 ClickHouse 最强大的特性之一。它让用户在插入时预计算变换与聚合，把工作量从查询时挪到摄取时。这通常用来加速特定查询模式、把数据按[不同的主键](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-multiple#option-2-materialized-views)重排，或为下游汇总表供数。

ClickHouse 支持两类物化视图。**增量（连续）物化视图**相当于插入触发器：数据插入源表时，视图的 SELECT 查询在新插入的块上运行，并把结果写入目标表。这提供近实时的变换，无需人工调度。**[可刷新物化视图](https://clickhouse.com/docs/en/materialized-view/refreshable-materialized-view)**走另一条路，按计划重建整个结果集（例如 `REFRESH EVERY 1 HOUR`）。它支持用 `DEPENDS ON` 串起视图链、可执行复杂的多表查询，且不给每次插入增加开销。需要实时结果时选增量视图；能接受周期性更新、并想避免插入时开销时选可刷新视图。

### 理解触发器模型

一个常见的误解是把增量物化视图当成「了解整张源表」。事实并非如此。增量 MV 只由新插入触发，只作用于新插入的数据块。它看不到源表上的合并、分区删除或 mutation。这意味着如果你通过 mutation 或分区操作改动了源表数据，物化视图的目标表**不会**被更新以反映这些变化——不存在自动同步。用户必须显式处理：要么重建 MV 的目标表，要么对「允许全表重算」的场景改用可刷新物化视图。

### 单表上视图过多

物化视图不是免费的。挂在表上的每个增量视图都必须在每次插入时跑一遍它的 SELECT，而每次执行都会在目标表里创建一个新 part。挂太多视图——通常超过 50 个就算过多——会显著拖慢插入，既因为运行每个视图的计算开销，也因为所有目标表上产生的 part 压力。这会级联到前面讨论过的「Too Many Parts」问题。可能的话，把做相似变换的视图合并，并考虑设置 [`parallel_view_processing`](https://clickhouse.com/docs/en/operations/settings/settings/#parallel_view_processing) 能否通过并行而非串行执行视图来帮上忙。

### CPU 密集的 state 函数

[State 函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators/#-state)是个很有吸引力的特性，它让数据可以被增量摘要，供后续用[聚合函数](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction/)查询。然而，计算大量 state 函数（尤其是 quantile state）的物化视图可能很吃 CPU，导致插入变慢。要有意识地决定预计算哪些聚合，并确保查询时省下的时间值得付出插入时的成本。

### 视图与目标表 schema 不匹配

一个常见的错误来源是物化视图的列与其目标 [AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree) 或 [SummingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/summingmergetree/) 表的列不匹配。目标表的 ORDER BY 子句必须与物化视图 SELECT 子句的 GROUP BY 一致。此外，视图 SELECT 里的列名必须与目标表的列名一致——不要依赖列的顺序。用别名来保证名字对齐。目标表可以有默认值，所以视图的列可以是目标表列的子集。正确的例子如下：

```sql
CREATE MATERIALIZED VIEW test.basic
ENGINE = AggregatingMergeTree() ORDER BY (CounterID, StartDate)
AS SELECT
    CounterID,
    StartDate,
    sumState(Sign)    AS Visits,
    uniqState(UserID) AS Users
FROM test.visits
GROUP BY CounterID, StartDate;
```

```sql
CREATE MATERIALIZED VIEW test.summing_basic
ENGINE = SummingMergeTree
ORDER BY (CounterID, StartDate)
AS SELECT CounterID, StartDate, count() AS cnt
FROM source
GROUP BY CounterID, StartDate;
```

注意下面的例子里需要用别名 `count() as counter` 来匹配目标表的列名：

```sql
CREATE MATERIALIZED VIEW
test.mv1 (timestamp Date, id Int64, counter Int64)
ENGINE = SummingMergeTree
ORDER BY (timestamp, id)
AS
SELECT timestamp, id, count() as counter
FROM source
GROUP BY timestamp, id;
```

## 13. 在生产环境用实验特性

在 ClickHouse，我们经常发布新特性。某些情况下，新特性会被标记为[「experimental」或「beta」](https://clickhouse.com/docs/beta-and-experimental-features)，意思是它们需要一段真实世界的使用与社区反馈。**Beta** 特性由 ClickHouse 团队正式支持，正走在成为生产可用的路上。**Experimental** 特性是早期原型，由 ClickHouse 团队或社区驱动，不提供正式支持。最终，这些特性会演化到被认定为「生产可用」，或者在发现并不普适、或已有别的办法达成原目标时被弃用。

我们鼓励用户试用 beta 与 experimental 特性，但也要提醒：不要把应用的核心功能建立在 experimental 特性之上，也不要在生产环境依赖它们。两者都需要用户通过设置显式启用，例如 `SET allow_experimental_variant_type = 1`。在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 上，experimental 特性需要通过支持渠道申请。

## 结语

如果你读到了这里，应该已经为在生产环境管理 ClickHouse 集群做好了充分准备——至少能避开很多常见陷阱！管理 PB 级数据的 ClickHouse 集群必然带来挑战，哪怕对最有经验的运维者也是如此。想避开这些挑战、同时享受 ClickHouse 的速度与能力，可以试试 [ClickHouse Cloud](https://clickhouse.cloud/signUp)。

---

## 立即开始

对于在大规模场景下管理 ClickHouse 遇到挑战的用户，ClickHouse Cloud 会自动处理许多常见的上手与后续扩缩容难题。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-89-get-started-today-sign-up&utm_blogctaid=89)

---

## 总结

- **先用「part 数」这个指标自检。** 分区键基数控制在 1000 以内、单批插入 1000 行以上（理想 1 万到 10 万行）、单表物化视图别超过 50 个，这三条能消掉绝大多数「Too many parts」。
- **扩展顺序是先纵向后横向。** ClickHouse 为吃满单机而设计，`max_threads` 默认为核数，两台机器足以覆盖多数场景；过早分片会把 JOIN 数据推上网络，反而更慢。
- **改数据优先用 lightweight update 而不是经典 mutation。** patch part 只写变更列，官方称部分负载下快达 1000 倍；删除同理，但注意轻量删除不支持带 projection 的表。
- **主键是唯一真正的索引调优手段。** 2–3 列、按基数升序排列；跳过索引应当在改主键、projection、物化视图都试过之后再考虑，缺乏相关性时它只会白付成本还拖慢全表扫描。
- **`LIMIT` 与 OOM 都要回到「能否流式执行」。** `optimize_aggregation_in_order` 能把示例查询从 3.028 秒 / 209 MB 降到 0.999 秒 / 36.48 MB；内存不够时优先用 `max_bytes_before_external_*` 溢写磁盘，并给用户加配额与复杂度限制。
- **别在生产环境依赖 experimental 特性。** 它们需要显式 `SET allow_experimental_*`，在 Cloud 上还要走支持渠道申请；beta 有正式支持，experimental 没有。
