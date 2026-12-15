# ClickHouse Cloud：用 Join 表引擎做快速、可更新的查找

> 原文标题：ClickHouse Cloud: Fast, Updatable Lookups with the Join Table Engine
> 原文链接：https://clickhouse.com/blog/join-table-engine
> 发布日期：2026-05-12
> 原文作者：Hellmar Becker

---

## 核心要点

- `Join` 表引擎把一张表预计算成内存哈希表，查询时走 Direct Join；`joinGet` 则像 `dictGet` 一样按键取值，省掉 JOIN 算子。
- 用 `Join(ANY, LEFT, id)` 时，**每次 `INSERT` 就是一次按 key 的 `UPSERT`**：插入相同 key 的新行即可更新维度，天然适合 Type 1 缓慢变化维。
- 开源版有两个硬伤：表**不分布式**（每个节点各存一份），持久层也**不为频繁写入设计**——每次 INSERT 生成一个编号 `.bin` 文件，没有后台合并，长期会退化。
- ClickHouse Cloud 里 `Join` 被透明实现为 `SharedJoin`，底层挂 MergeTree 家族：`ALL` 对应 `MergeTree`，`ANY` 对应 `ReplacingMergeTree`，合并去重交给后台 merge。
- 底层兄弟表命名固定为 `.inner_id.SharedJoin.<Join 表的 uuid>`，可在 `system.tables` 里查到，`engine` 列显示 `SharedJoin`。
- Cloud 版会忽略 `join_any_take_last_row` 设置，但语义上永远取最新一行，因为加载内存时带了 `FINAL`。

## 导读

维度建模里维度表是会变的（所谓缓慢变化维），而 ClickHouse 的 Dictionary 虽然在内存里查得快，却要靠 `LIFETIME` 周期刷新，没法像普通表那样直接 `INSERT` 一行就生效。这篇短文介绍另一条路：`Join` 表引擎——它同样把数据摊成内存哈希表，但底下有持久层，而且在 `ANY` 模式下插入即 upsert。文章先讲 `Join` 表必须声明的三个参数（join 严格度、join 类型、key 列），再讲开源实现的两个真实缺陷（不分布式、持久层不合并），最后用一段可复现的 `id_val` / `id_val_join` 示例演示 ClickHouse Cloud 如何用 `SharedJoin` + `ReplacingMergeTree` 把这两个缺陷补上。想用 ClickHouse Cloud 做维度富化的人，这篇给出了可以直接照抄的建表姿势。

---

## ClickHouse 里的 Dictionary {#dictionaries-in-clickhouse}

当你把数据从事务型或事件型数据源搬到 ClickHouse 这样的分析型数据库时，大概率会考虑按 [Kimball 方法论](https://en.wikipedia.org/wiki/Dimensional_modeling)建一个维度模型。

> [维度建模](https://en.wikipedia.org/wiki/Dimensional_modeling)始终围绕事实（度量）与维度（上下文）这两个概念。事实通常（但不总是）是可以聚合的数值；维度则是定义这些事实的层次结构和描述符的集合。

由此可以推出：事实表通常不可变，数据只追加；而维度表更小，并且会被（不频繁地）更新（即[缓慢变化维](https://en.wikipedia.org/wiki/Slowly_changing_dimension)）。当你跑分析查询时，必须把这些维度 join 到事实表上。

在 ClickHouse 里做这件事的一个常见办法，是在内存里保留一份维度数据的副本——也就是[字典（Dictionary）](https://clickhouse.com/docs/engines/table-engines/special/dictionary)。这个办法能启用 [Direct Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-direct-join-part4#direct-join)，也是[优化 join 性能的推荐做法](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips-v2#optimizing-joins)。

建一个 Dictionary 需要指定 `SOURCE`、`LIFETIME` 等属性。ClickHouse 会从源拉取新数据，并用 `LIFETIME` 决定刷新字典的频率。但有客户问我：难道没有办法像操作普通表那样更新 Dictionary 吗？办法确实有，用另一个特殊的表引擎就能做到。

## `Join` 表引擎 {#the-join-table-engine}

[`Join` 表引擎](https://clickhouse.com/docs/engines/table-engines/special/join)正是我们这里需要的。它是一个内存结构，按**特定类型**的 join 组织数据（join 类型必须在建表时声明），并且背后有一层持久化存储。建 `Join` 表时，你需要配置：

- *join 严格度（join strictness）*
- *join 类型（join type）*
- 你想在 join 里使用的*键列（key column(s)）*

### Join 严格度 {#join-strictness}

取值可以是 `ANY` 或 `ALL`。`ALL` 会从 `Join` 表里取出所有匹配行；`ANY` 只取最新的一行。

这意味着在 `ANY` 模式下，*一次 **`INSERT`** 就变成了一次按 key 的 **`UPSERT`***：你插入一行相同 key 的新数据，就更新了那条维度行。

### Join 类型 {#join-type}

可选 ClickHouse [支持的 join 类型](https://clickhouse.com/docs/sql-reference/statements/select/join#supported-types-of-join)之一，例如 `INNER`、`LEFT`、`RIGHT`。做维度建模时，你多半会用 `LEFT`。

## 查询 `Join` 表 {#querying-a-join-table}

`Join` 表可以像普通表一样用 `SELECT` 查询，但除此之外还有两种用法：

1. 如果你把 `Join` 表放进 `JOIN` 查询，且 join 参数与表定义里的参数一致，ClickHouse 会自动知道该用 Direct Join 算法。
2. 你可以用 `joinGet` 按 key 查值。它的用法和 Dictionary 的 `dictGet` 完全一样。

## 开源实现里的缺陷 {#drawbacks-in-the-open-source-implementation}

那么，一个带 `ANY LEFT` join 条件的 `Join` 表，不正好可以实现 [Type 1 缓慢变化维](https://en.wikipedia.org/wiki/Slowly_changing_dimension#Type_1:_overwrite)吗？你可以更新给定 key 的值，同时还能享受到高性能 join。那我们为什么不一直用它？

答案是：开源版 ClickHouse 里 `Join` 表引擎的实现有几个缺陷，使它不太适合这个场景：

1. **`Join` 表不是分布式的**；集群里每个节点都得自己维护一份表副本/版本。
2. **持久层不是为频繁插入/更新设计的**。Join 表引擎把数据以压缩的 Native 格式 `.bin` 文件落在表的数据目录里（一批 INSERT 一个文件）。服务启动时，这些文件被顺序读回，内存里的 HashJoin 哈希表由它们重建。这意味着每次更新都会产生一个新的编号 `.bin` 文件。**没有后台 compaction 进程**——文件永远不会被自动合并。时间一长，性能就会退化。

## ClickHouse Cloud 中的实现 {#implementation-in-clickhouse-cloud}

**这些问题在 ClickHouse Cloud 里被非常优雅地解决了。** 在 ClickHouse Cloud 中，`Join` 表实际上被透明地实现为 `SharedJoin` 表，底层挂一张 MergeTree 家族的表：

- 对 `ALL` join，底层是 `MergeTree` 表
- 对 `ANY` join，底层是 `ReplacingMergeTree` 表

你可以在 `system.tables` 里找到这些表。底层表的命名规则是 `.inner_id.SharedJoin.<Join 表的 uuid>`。

> **Note**：有一个设置 [`join_any_take_last_row`](https://clickhouse.com/docs/operations/settings/settings#join_any_take_last_row)，在这里是**不生效的**。

内存表通过一次查询从持久（底层）表加载——`ANY` join 时这次查询带 `FINAL`——触发时机有两个：向 Join 表插入数据时（查询带过滤，只选最新数据），以及启动时加载表。

> 💡 **译注**：为什么 Cloud 版不自己维护内存哈希表，而要绕一层 `MergeTree`？关键在于「可恢复」和「可合并」这两件事都需要持久层的语义。`Join` 表的内存结构一旦节点重启就得重建，重建的依据只能是磁盘上的文件；开源版的文件是每次 INSERT 追加一个、永不合并，重建时间随写入次数线性增长。而 `ReplacingMergeTree` 天生具备两件开源版缺的能力：后台 merge 会把同一 key 的多个版本压成一个，启动时只需回放合并后的少量 part；`FINAL` 则保证无论 merge 是否完成，查询语义都是「只看最新版本」。换句话说，Cloud 版把「内存哈希表 + 增量文件」换成了「内存哈希表 + 会自我收敛的 LSM 结构」，代价是插入路径多了写 part 的开销，收益是更新可以无限次发生而不会退化。

{{< figure src="/images/posts/clickhouse/blog-0599-join-table-engine/01-flow.svg" caption="开源版 Join 表把每次插入堆成独立的 .bin 文件、没有后台合并；ClickHouse Cloud 把它改写成 SharedJoin + MergeTree/ReplacingMergeTree，更新与去重交给后台 merge。" >}}

## 示例：数据富化 {#example-data-enrichment}

最有意义的用例大概就是 `ANY LEFT` join 做的富化 / 维度建模。为了说清这个具体场景，我们拿 ClickHouse [文档](https://clickhouse.com/docs/engines/table-engines/special/join#example)里的示例来稍作修改：

```sql
-- Create the fact table and insert some data
CREATE OR REPLACE TABLE id_val (
    `id` UInt32,
    `val` UInt32
) ENGINE = MergeTree
ORDER BY (id);

INSERT INTO id_val VALUES
    (1, 11), (2, 12), (3, 13);

-- Creating the right-side Join table:
CREATE OR REPLACE TABLE id_val_join (
    `id` UInt32,
    `val` UInt8
) ENGINE = Join(ANY, LEFT, id);

-- Insert some values
INSERT INTO id_val_join VALUES
    (1, 21), (1, 22), (3, 23);

-- Enrichment query
SELECT *
FROM id_val
ANY LEFT JOIN id_val_join USING (id);
```

```shell
   ┌─id─┬─val─┬─id_val_join.val─┐
1. │  1 │  11 │              22 │
2. │  2 │  12 │               0 │
3. │  3 │  13 │              23 │
   └────┴─────┴─────────────────┘
```

现在看看当我们为 key `1` upsert 一条记录时，`Join` 表和底层表里各发生了什么。

```sql
-- And another insert
INSERT INTO id_val_join VALUES (1,42);
```

查一下底层表：

```sql
SELECT database, name, uuid, engine
FROM system.tables
WHERE name = 'id_val_join'
FORMAT Vertical;
```

```shell
database:                         default
name:                             id_val_join
uuid:                             64f169ee-977d-46c2-b067-580fdf8c1d4b
engine:                           SharedJoin
```

`Join` 表做了去重，只保留最新的一条：

```sql
SELECT * FROM id_val_join;
```

```shell
   ┌─id─┬─val─┐
1. │  3 │  23 │
2. │  1 │  42 │
   └────┴─────┘
```

用这个 UUID 拼出底层 `ReplacingMergeTree` 表，可以看到它会保留重复行，直到 merge 把它们消掉：

```sql
SELECT * FROM default.`.inner_id.SharedJoin.64f169ee-977d-46c2-b067-580fdf8c1d4b`;
```

```shell
   ┌─id─┬─val─┐
1. │  1 │  22 │
2. │  3 │  23 │
3. │  1 │  42 │
   └────┴─────┘
```

最后再跑一遍富化查询，可以看到更新后的维度行已经反映在结果里：

```sql
SELECT *
FROM id_val
ANY LEFT JOIN id_val_join USING (id);
```

```shell
   ┌─id─┬─val─┬─id_val_join.val─┐
1. │  1 │  11 │              42 │
2. │  2 │  12 │               0 │
3. │  3 │  13 │              23 │
   └────┴─────┴─────────────────┘
```

每次你插入一行或一批行时：

- 数据被插入底层的 `ReplacingMergeTree` 表。
- 内存里的表示会在两个时机被更新：向 Join 表插入时（用 block ID 过滤，只取最新数据），以及启动时加载表。
- 这次加载查询同时应用了 `FINAL`，所以内存里的 `Join` 表永远不会出现重复行。
- `join_any_take_last_row` 被忽略，你总是拿到最新的那条记录。

## 结论 {#conclusion}

- ClickHouse 里的 `Join` 表引擎提供了一张预计算的哈希表，可用来加速 JOIN。
- 和字典一样，`Join` 表常驻内存。但它背后有一层持久化存储（以文件形式保存）。
- 在 ClickHouse Cloud 里，`Join` 表会被自动做成集群化、并由完整的 `MergeTree` 表支撑，因而适合频繁更新。
- 特别是在 ClickHouse Cloud 里做维度建模时，用 `Join(ANY, LEFT, id)`——upsert、去重和数据合并都由底层的 `ReplacingMergeTree` 自动处理！

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-560-get-started-today-sign-up&utm_blogctaid=560)

---

## 总结

- **`Join` 表与 Dictionary 的定位差异**：两者都是内存里的 lookup 结构；Dictionary 靠 `LIFETIME` 周期刷新、适合相对静态的维度，`Join` 表有持久层、`ANY` 模式下 `INSERT` 即 upsert，适合会被改写的维度。
- **`Join(ANY, LEFT, id)` 是维度建模的推荐写法**：`ANY` 让它取最新一行（等价 upsert），`LEFT` 保证事实表左连接时未匹配的行不丢（右侧补默认值 `0`/空），`id` 声明 join key。
- **开源版的坑**：表不分布式（每节点一份，且各节点可能不一致），持久层每次 INSERT 生成新的 `.bin` 文件且永不合并，写入频繁后启动回放会越来越慢——所以「能不能用」取决于写入频率。
- **Cloud 版把这两个坑都堵上了**：`SharedJoin` 让表透明地跨节点共享，底层 `MergeTree`/`ReplacingMergeTree` 负责持久化与后台合并，`FINAL` 保证内存视图无重复。
- **注意 `join_any_take_last_row` 在 Cloud 里无效**：不要指望靠这个设置控制「取最旧一行」，语义被固定为「总取最新」。
- 在 ClickHouse Cloud 上做维度富化，`ENGINE = Join(ANY, LEFT, key)` 就是那个「既快又能更新」的答案；在自建集群上则要掂量写入频率和节点一致性。
