# 如何在 ClickHouse 中更新数据

> 原文标题：How to Update Data in ClickHouse
> 原文链接：https://clickhouse.com/blog/how-to-update-data-in-click-house
> 发布日期：2022-07-11
> 原文作者：ClickHouse Editor

---

## 核心要点

- 写这篇文章时 ClickHouse 还没有 `UPDATE` / `DELETE` 命令，修改数据只有两条路：**分区级操作**和**增量日志（Incremental Log）**。
- MergeTree 家族按 `partition_key` 切分数据，文中示例按月分区，6 个分区每个约 **600 GB**，单分区内是若干 part（LSM 树节点）。
- 分区级替换四步：在另一张表生成新分区 → 拷进 `detached` 目录 → `DROP PARTITION` → `ATTACH PARTITION`；`ATTACH`/`DETACH` 几乎瞬时，对客户端近乎无感。
- 实时更新走 CRDT 式的增量日志：不改旧行，而是追加 `Sign = -1` 的“删除行”和 `Sign = +1` 的新值行，聚合表达式从 `count()` 改成 `sum(Sign)`。
- `CollapsingMergeTree` 会在后台 merge 时把 ±1 成对的行折叠掉，通常数天内消失，存储开销可控；`FINAL` 能让查询直接看到折叠结果，但会带来巨大的性能下降。
- 该方案不能计算 `min` / `max`，也影响 `uniq` 类计算，且需要在外部系统记住旧值才能生成删除行。

## 导读

这篇文章来自 ClickHouse 早期（2022 年）的官方博客，回答的是一个当年的高频问题：一张只支持追加写入的列式数据库，怎么处理“数据要改”的需求。答案是绕开逐行修改——要么在分区粒度上整块换掉，要么把更新表达成带符号的追加行，再让聚合函数把符号算进去。文中用一个 Yandex.Metrica 的真实表（`hits`，按 `EventDate` 按月分区）演示分区统计与四步替换，再用一个用户会话表的例子把 `PageViews` 从 5 改成 6，逐步推导出 `sum(Sign * PageViews)` 这类改写规则。读完你会理解为什么 ClickHouse 当初不做 `UPDATE`，以及这套“以写代改”的模型在什么场景够用、在什么场景会失效。

> ⚠️ 2022 年的原文已过时：ClickHouse 现在提供了 `UPDATE`、`DELETE`、轻量级 `DELETE` 与 `Lightweight UPDATE` 等能力，官方另有一篇更新后的文章 [Handling updates and deletes in ClickHouse](https://clickhouse.com/blog/handling-updates-and-deletes-in-clickhouse) 专门讲这些新特性。本文仍值得读，因为它把底下那套分区与折叠机制讲得最清楚。

---

## 当年为什么没有 UPDATE 和 DELETE

当时 ClickHouse 里没有 `UPDATE` 或 `DELETE` 命令。这并不是出于什么信仰上的洁癖。ClickHouse 是一个以性能为导向的系统；而数据修改在性能层面很难做到既存得好又处理得快。

但有时候我们不得不修改数据，有时候数据还必须实时更新。不用担心，这些情况我们都覆盖到了。

## 用分区来工作

MergeTree 引擎家族的数据按引擎参数 `partition_key` 分区。MergeTree 把所有数据按这个分区键切开。分区大小是一个月。

这在很多方面都非常有用，尤其是当我们谈论数据修改的时候。

> 💡 **译注**：分区之所以能充当“更新”的抓手，是因为 ClickHouse 的分区是一个**物理目录**，每个分区由一组不可变的 part 文件构成，删除或替换一个分区只需要改元数据、移动目录，不需要逐行扫描重写。这也解释了为什么分区粒度选得越粗（月），一次性批量修改的代价越低，但单次可修改的精度也越差——想改一天的几行数据，也不得不重写整个月的分区。

## Yandex.Metrica 的 `hits` 表

我们来看一个例子。在 Yandex.Metrica 的服务器 `mtlog02-01-1` 上存着 2013 年的一些 Yandex.Metrica 数据。我们要看的这张表存的是我们称为 “hits” 的用户事件。下面是 `hits` 表的引擎描述：

``` text
ENGINE = ReplicatedMergeTree(
    '/clickhouse/tables/{layer}-{shard}/hits', -- zookeeper path
    '{replica}', -- settings in config describing replicas
    EventDate, -- partition key column
    intHash32(UserID), -- sampling key
    (CounterID, EventDate, intHash32(UserID), WatchID), -- index
    8192 -- index granularity
)
```

可以看到分区键列是 `EventDate`。这意味着所有数据都会按这一列、按月切分。

用下面这段 SQL 可以得到分区列表以及当前分区的一些统计信息：

```sql
SELECT
    partition,
    count() as number_of_parts,
    formatReadableSize(sum(bytes)) as sum_size
FROM system.parts
WHERE
    active
    AND database = 'merge'
    AND table = 'hits'
GROUP BY partition
ORDER BY partition;
```
```text
┌─partition─┬─number_of_parts─┬─sum_size───┐
│ 201306    │               1 │ 191.34 GiB │
│ 201307    │               4 │ 537.86 GiB │
│ 201308    │               6 │ 608.77 GiB │
│ 201309    │               5 │ 658.68 GiB │
│ 201310    │               5 │ 768.74 GiB │
│ 201311    │               5 │ 654.61 GiB │
└───────────┴─────────────────┴────────────┘
```
一共 6 个分区，每个分区里各有几个 part。每个分区大约 600 GB 数据。分区是分区键上严格的一段数据，这里可以看出它是按月切的。part 是分区内部的一段数据。基本上它就是 LSM 结构中的一个节点，所以 part 的数量不会太多，尤其对老数据而言。如果 part 太多，它们会合并、形成更大的 part。

## 分区操作

有一组很好用的分区操作：

-   `DETACH PARTITION` —— 把分区移到 `detached` 目录并“遗忘”它。
-   `DROP PARTITION` —— 删除一个分区。
-   `ATTACH PART|PARTITION` —— 从 `detached` 目录把新的 part 或分区挂到表上。
-   `FREEZE PARTITION` —— 为分区创建备份。
-   `FETCH PARTITION` —— 从另一台服务器下载一个分区。

我们可以在分区这一层做任何数据管理操作：移动、复制和删除。此外还专门提供了 `DETACH` 和 `ATTACH` 来简化数据操作。`DETACH` 把分区从表上摘下，所有数据移到 detached 目录。数据仍然在，你可以把它拷到任何地方，但 detached 的数据在查询层面是不可见的。`ATTACH` 正相反：把 detached 目录里的数据挂上去，于是它变得可见。

这些 attach-detach 命令执行起来几乎不耗时，因此你可以做到对数据库客户端几乎透明的更新。

下面是使用分区更新数据的方案：

-   在另一张表上创建包含更新后数据的、修改过的分区
-   把这个分区的数据拷到 detached 目录
-   在主表上 `DROP PARTITION`
-   在主表上 `ATTACH PARTITION`

{{< figure src="/images/posts/clickhouse/blog-0546-how-to-update-data-in-click-house/01-flow.svg" caption="分区替换的四步：新数据先在副表里生成一个完整分区，拷进 detached 目录后用 ATTACH 顶替主表上的旧分区——因为只改目录与元数据，对客户端近乎瞬时。" >}}

分区替换对于**低频的大批量更新**尤其有用。但当你需要实时更新大量数据时，它就没那么顺手了。

## 在线更新数据

在 Yandex.Metrica 里我们有一张用户会话表。每一行是网站上的一个会话：看了哪些页面、停留了多久、点过哪些 banner。这些数据每秒都在更新：用户在网站上多看几个页面、多按几个按钮、做点别的事情。网站主可以在 Yandex.Metrica 界面里实时看到这些行为。

那我们是怎么做到的？

我们不通过修改数据来更新数据，而是**追加更多描述“发生了什么变化”的数据**。这通常被称为 CRDT 方法，Wikipedia 上有一篇讲它的文章。

它原本是为解决事务中的冲突问题而创造的，但这个概念同样允许更新数据。我们用这种方法构建了自己的数据模型，称之为 Incremental Log（增量日志）。

## Incremental Log

来看一个例子。

这里有一条会话信息，包含用户标识 `UserID`、浏览页面数 `PageViews`、在站点停留的秒数 `Duration`。还有一个 `Sign` 字段，我们稍后解释它。

``` text
┌──────────────UserID─┬─PageViews─┬─Duration─┬─Sign─┐
│ 4324182021466249494 │         5 │      146 │    1 │
└─────────────────────┴───────────┴──────────┴──────┘
```
假设我们在这份数据上计算一些指标。

-   `count()` —— 会话数
-   `sum(PageViews)` —— 所有用户浏览过的页面总数
-   `avg(Duration)` —— 平均会话时长，即用户通常在网站上停留多久

现在假设来了一次更新：用户又看了一个页面，所以我们要把 `PageViews` 从 5 改成 6，`Duration` 从 146 改成 185。

我们插入两行新数据：

``` text
┌──────────────UserID─┬─PageViews─┬─Duration─┬─Sign─┐
│ 4324182021466249494 │         5 │      146 │   -1 │
│ 4324182021466249494 │         6 │      185 │    1 │
└─────────────────────┴───────────┴──────────┴──────┘
```

第一行是删除行。它和我们已经存在的那一行完全一样，只是把 `Sign` 设为 -1。第二行是更新后的行，所有数据都是新值。

这样我们就有三行数据：

``` text
┌──────────────UserID─┬─PageViews─┬─Duration─┬─Sign─┐
│ 4324182021466249494 │         5 │      146 │    1 │
│ 4324182021466249494 │         5 │      146 │   -1 │
│ 4324182021466249494 │         6 │      185 │    1 │
└─────────────────────┴───────────┴──────────┴──────┘
```

最重要的部分是指标计算方式的改变。我们需要这样改写查询：

``` text
 -- number of sessions
count() -> sum(Sign)
 -- total number of pages all users checked
sum(PageViews) -> sum(Sign * PageViews)
 -- average session duration, how long user usually spent on the website
avg(Duration) -> sum(Sign * Duration) / sum(Sign)
```

可以看到，它在这份数据上如预期那样工作。被删除的行“隐藏”了旧行：相同的值带着 + 和 - 两个符号进入聚合，彼此抵消。

更进一步，它在更换分组键时也完全没问题。如果我们想按 `PageViews` 分组，那么这些行中 `PageView = 5` 的数据都会被“隐藏”。

这种方法有一些限制：

-   它只对能通过这种 `Sign` 运算表达的指标有效。这覆盖了大多数情况，但无法计算 `min` 或 `max`。对 `uniq` 类计算也有影响。不过至少对 Yandex.Metrica 的场景来说够用，而那里有大量各种各样的分析计算；
-   你需要在做更新的外部系统里以某种方式记住旧值，这样才能插入这些“删除”行；
-   还有一些其它副作用；Google Groups 上有一个[很好的回答](https://groups.google.com/forum/#!msg/clickhouse/VixyOUD-K68/Km8EpkCyAQAJ)。

> 💡 **译注**：之所以要“保留旧值 + 插入带符号的副本”，而不是简单地插一条新记录，是为了让**所有聚合函数在任意时间窗口上都可加**。因为 ClickHouse 的聚合是按 part 并行、局部先算再合并的，只有运算满足结合律与可交换律，才能保证后台 merge 重新组织数据时结果不变。`min`/`max` 不满足这种可消去性——你没法用一条“负的最小值”去抵消旧的最小值，所以这套模型自然算不了它们。

## CollapsingMergeTree

ClickHouse 在 Collapsing 引擎家族里支持 Incremental Log 模型。

如果你使用 Collapsing 家族，“删除行”和“被删除的旧行”会在 merge 过程中被折叠掉。merge 是把数据合并成更大块的背景过程。这里有一篇讲 merge 和 LSM 结构的好文章。

大多数情况下，“删除行”和“被删除的行”会在数天内被移除。这里重要的是你不会在数据量上承担明显开销。在 select 里仍然需要使用 `Sign` 字段。

此外，Collapsing 家族还提供 `FINAL` 修饰符。使用 `FINAL` 可以保证用户看到的是已经折叠过的数据，因此不再需要使用 `Sign` 字段。`FINAL` 通常会造成巨大的性能下降，因为 ClickHouse 必须在 `SELECT` 执行期间按键分组并删除行。但当你想要校验查询，或者想以最终形态查看原始、未聚合的数据时，它很有用。

## 未来的计划

我们知道当前的功能集合还不够。有些情况不符合这些限制。但我们有宏大的计划，以下是我们正在准备的一些内容：

-   按自定义键分区：当前的分区方案只绑定到月。我们会移除这个限制，届时可以用任意键创建分区。所有像 `FETCH PARTITION` 这样的分区操作都仍然可用。
-   `UPDATE` 和 `DELETE`：支持更新和删除有一堆问题要解决。性能下降、一致性保证、分布式查询等等。但我们相信，如果你需要更新数据集里的少数几行，那不应该是一件痛苦的事。它会实现的。

## 总结

-   **2022 年的 ClickHouse 没有 `UPDATE`/`DELETE`**，因为逐行修改破坏了列式存储 + 后台 merge 的性能模型；官方给的替代路径是分区操作与增量日志两条。
-   **分区替换是低频大批量更新的正确工具**：新分区在副表构建好、`DETACH` 到 detached 目录、`DROP` 旧分区、再 `ATTACH` 回来。四步几乎瞬时生效，但对实时高频更新无能为力。
-   **高频实时更新走 Incremental Log**：追加 `Sign = -1` 的删除行与 `Sign = +1` 的新行，把所有聚合改写成 `sum(Sign * x)` 形式，靠符号抵消实现“改”。
-   **代价是聚合函数的可消去性**：`min`/`max`/部分 `uniq` 算不了，且必须在外部保存旧值才能生成删除行——这是这套模型最容易被忽略的实施成本。
-   **`CollapsingMergeTree` 负责后台清理**，±1 成对的行通常在数天内于 merge 中折叠消失，存储不会无限膨胀；`FINAL` 能让查询免写 `Sign`，但要付出巨大性能代价，只适合校验与调试。
-   这套机制是理解今天 ClickHouse `UPDATE`/`DELETE`（尤其是 mutation 与 lightweight update）设计取舍的底稿：它们本质上仍是在“不可变 part”这一约束下做裁剪与重写。
