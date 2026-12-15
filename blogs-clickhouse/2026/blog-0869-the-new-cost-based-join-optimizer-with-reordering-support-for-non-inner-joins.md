# 全新的基于成本的 Join 优化器：支持非 inner join 的重排序

> 原文标题：The new cost-based join optimizer with reordering support for non-inner joins
> 原文链接：https://clickhouse.com/blog/the-new-cost-based-join-optimizer-with-reordering-support-for-non-inner-joins
> 发布日期：2026-11-02
> 原文作者：Fisnik Kastrati

---

## 核心要点

- ClickHouse 新的基于成本的 join 优化器（CBO）建立在 **DPsub**（子集驱动的穷举动态规划）的高效实现之上，**26.11** 版本起默认开启。
- 此前 join 重排只作用于 inner join，其他 join 类型都是**优化屏障**；新优化器把 `LEFT`、`RIGHT`、`FULL` 外连接以及 `SEMI`、`ANTI` join 也纳入重排。
- 安全性由**冲突检测器**（conflict detector）保证：只接受不改变结果的变换（正确性），且不漏掉搜索空间里的任何有效计划（完备性），两条性质都有证明。
- 在 **90,000+ 棵 join 树**、**280 万个**候选计划上验证，非法计划 0 个、缺失计划 0 个；1,200 条随机多路 join 查询与基准结果比对，0 处不一致。
- 搜索空间显著变大：7 表时冲突检测器让 DPsub 能看到 **11.5 倍**多的有效计划。
- 一个 `LEFT SEMI JOIN` 下推的例子里，最大中间结果从 **5.03 亿行**降到 **101 万行**（约 **496 倍**）；TPC-H Q2 耗时下降 **55%**。

## 导读

这是一篇讲查询优化器内部机理的文章，回答两个问题：为什么 join 顺序对性能影响如此之大，以及为什么直到现在 ClickHouse 只能对 inner join 做重排。结论是新实现的 DPsub 加一个来自 SIGMOD 2013 论文的冲突检测器，既能把半连接、反连接、外连接一起放进同一个搜索空间，又能在数学上保证不产出错误结果。读者可以从中拿到三样东西：DPsub 用位掩码穷举为什么足够快、冲突检测器的四条代数规则怎么读、以及如何用两个 setting 打开或关闭这项优化。

---

> **TL;DR：** ClickHouse 新的基于成本的 join 优化器（CBO）建立在对 DPsub 的高效实现之上——DPsub 是一种穷举式动态规划算法。对最多 12 张表的查询，它在现有代价模型下找出最便宜的计划，并将在即将发布的 26.11 版本中默认启用。
>
> 在此之前，join 重排只在 inner join 范围内生效，其他每一种 join 类型都充当优化屏障。新优化器同样能重排 `LEFT`、`RIGHT`、`FULL` 外连接，以及 `SEMI` 和 `ANTI` join。一个**冲突检测器**让这件事变得安全：它只放行那些保持查询结果不变的变换（**正确性**），并且能找到搜索空间里的每一个有效计划（**完备性**）。这两条性质都有证明；在超过 90,000 棵 join 树和 280 万个候选计划上实测，没有发现非法计划，也没有发现缺失计划。

---

## 为什么数据库需要查询优化器

SQL 是声明式的：查询只说它想要*什么*结果，不说*怎么*算出来。夹在两者之间的就是查询优化器。它把查询变成执行计划——一棵由扫描、过滤、join、聚合等算子构成的树——而对任何不那么平凡的查询，都存在大量逻辑等价、计算结果完全相同的计划。过滤条件可以放在 join 之前也可以放在之后，join 可以用左侧也可以用右侧输入来构建哈希表，多个 join 可以按不同顺序、用不同算法执行。

这些计划返回同样的行，代价却可能相差好几个数量级，因为它们让差别极大的数据量流经管线。优化器的任务是找到一个便宜的计划，而为此它需要三样东西：

- 一个**搜索空间**：与该查询等价的那些计划；
- 一个**代价模型**：估计每个计划有多贵，它建立在「每个算子产出多少行」的估计之上（依据表统计信息、索引或启发式规则）；
- 一个**搜索策略**：一种不必把每个计划都试一遍就能在空间里找到便宜计划的方法。

![查询优化器把一条 SQL 查询变成物理计划](https://clickhouse.com/uploads/join_optimizer_query_to_physical_plan_dark_9957570454.png)

## Join 顺序：不试遍所有计划，却在数十亿计划里搜索

没有任何决策比 join 的顺序更重要。不同顺序产生的中间结果大小截然不同。先把最大的两张表 join 起来，可能要物化数十亿行；而先把一张大表与一张小而高选择性的表 join，可能在做那个昂贵的 join 之前就把结果缩小到几千行。中间结果越小，要做的工作越少、内存占用越少，所以优化器的目标就是把这些中间结果压到最小。

也没有任何其他决策的搜索空间更大。把 *n* 张表一个接一个 join，光顺序就有 *n*! 种。一旦允许 join 组合两个中间结果（即 *bushy* 计划，丛生计划），不同 join 树的数量就变成 *n*! · C(*n*−1)，其中 C 是统计树形的 Catalan 数。化简后为 (2*n*−2)! / (*n*−1)!。对 10 张表来说，左深树有 3,628,800 种顺序，但 join 树**超过** 176 亿棵。到 12 张表，已经是大约 **28 万亿**棵。

搜索这个空间有两种经典方法。

**贪心优化。** 贪心优化器反复选择「结果最便宜的那两个输入」做 join。它快，通常也够好，但它早早做决定、从不回头，所以一次局部看起来很划算的 join，可能把整个计划锁死在糟糕的形态上。ClickHouse 此前默认使用贪心优化器。

**动态规划。** 自底向上的 DP 优化器能精确找出最便宜的顺序。它依赖一个观察：join 一个表集合的最优计划，是由两个更小的、互不相交子集的最优计划构建出来的。它不去枚举每一棵 join 树——那个数字按阶乘增长，十几张表就到几十亿——而是把每个子问题只解一次并复用答案。整个过程按子集大小递增的顺序进行：

1. **基础情况。** 对每张单表，最优计划就是对它做一次扫描并应用其过滤条件。
2. **合并。** 对每个更大的表集合，考虑把它切成两个非空、互不相交部分的每一种切法。每种切法给出一个候选计划：把左部分的最优计划与右部分的最优计划 join 起来，再根据估计的输出行数和两个子计划的代价估计它的总代价。
3. **留下赢家。** 为该集合存下最便宜的候选。两部分都比集合本身小，所以它们的最优计划早已存好。
4. **收尾。** 当处理到包含全部表的那个集合时，它的条目就是最优 join 顺序。

这一族枚举器的差别主要在如何遍历搜索空间。**DPsub** 是子集驱动的变体。它把表的每个子集表示成一个位掩码，每张表一位，于是每个子集就是一个 1 到 2ⁿ−1 之间的整数；枚举所有子集就变成了数这些整数。对每个子集，一次切分的候选左侧是它自己的子子集，可以用「减一后再与子集做 AND」的技巧反复生成，这样既不跳过一个也不重复一个。右侧是剩下的部分，只需要与左侧做一次 XOR。

真正吸引人的地方是枚举本身的廉价。自增计数器、减一、两个掩码相 AND、两个掩码相 XOR、统计置位数（popcount）——这些都是 CPU 上最简单的操作，每个通常编译成一条指令，大约一个周期完成，而一个子集完全住在寄存器里。没有指针要追，没有集合要分配，也没有哈希。每个子集的最优计划可以存进一个以位掩码为下标的数组，12 张表时该数组只有 4,096 个条目，能舒舒服服地放进 CPU 缓存。搜索空间本身仍然很大——切分方式的数量大致按 3ⁿ 增长，12 张表时约五十万种——但生成每一种切分的开销只有几个周期。这就是为什么优化器能对不同子集、不同切分做彻底穷举，而不必激进地剪枝。

简单是有代价的。DPsub 也会生成两侧之间没有任何 join 谓词相连的切分，所以实用实现会跳过这些，以免产生笛卡尔积。又因为工作量指数增长，穷举 DP 只在有限表数内可行：ClickHouse 里的 DPsub 枚举最多 12 张表的子集。

> **Note**：ClickHouse 新的 Join 重排算法建立在 DPsub 的高效实现之上。对最多 10 张表（若调高 `query_plan_optimize_join_order_limit` 则最多 12 张）的查询，它在现有代价模型下找出最便宜的计划。

我们用 TPC-H [数据集](https://clickhouse.com/docs/get-started/sample-datasets/tpch)看一个例子，比较同一条 TPC-H 查询在两种 join 顺序下的中间结果大小。可以看到「先接选择性高的表」（Selective table first）这一做法让该查询的中间结果小了约 100 倍。

![同一条 TPC-H 查询的两种 join 顺序及其中间结果大小](https://clickhouse.com/uploads/join_optimizer_tpch_join_orders_dark_468d7a69c4.png)

## 越过 inner join：冲突检测器

然而，穷举搜索能有多好，取决于它被允许搜索的空间有多大——而对大多数真实查询来说，这个空间曾经缺失了一整类 join！

#### 问题所在

join 顺序能让查询运行时间相差几个数量级。inner join 让这件事很容易利用：它们可交换（`A ⋈ B` 等于 `B ⋈ A`）、可结合（`(A ⋈ B) ⋈ C` 等于 `A ⋈ (B ⋈ C)`），所以任何顺序都返回相同结果，优化器只需找到最便宜的那个。

许多真实查询还会用到其他 join 类型，它们的行为取决于「哪些行在另一侧没有匹配」：

| Join 类型 | 返回什么 |
| --- | --- |
| **Left outer** | 左表的每一行。若右侧无匹配，右侧列填 `NULL`（当 `join_use_nulls = 1` 时） |
| **Full outer** | 两张表的每一行。无匹配的行在缺失的一侧补 `NULL`。 |
| **Semi** | 每个匹配的左行出现一次，带上它第一个匹配的右侧列，没有右侧列也没有重复。这就是 `WHERE EXISTS (...)` 或 `IN (...)` 的含义。 |
| **Anti** | 只保留在右侧没有匹配的左行。这就是 `WHERE NOT EXISTS (...)` 的含义。 |

左外连接、半连接和反连接都不满足交换律：`A LEFT JOIN B` 保留 `A` 的所有行，而 `B LEFT JOIN A` 保留 `B` 的所有行。它们通常也不满足结合律。看 `(A LEFT JOIN B) JOIN C ON B.x = C.x`：`A` 中在 `B` 里没有伙伴的行会得到 `B.x` 为 `NULL`，于是与 `C` 的 inner join 把它们丢掉了。如果优化器改为先算 `B JOIN C`，再把 `A` 左连接到结果上，`A` 的这些行就会存活下来。两个计划返回不同结果，所以第二种不是合法的重排。

要重排这类 join，优化器必须对它考虑的每个候选 join 回答一个问题：*这次重排合法吗？* 负责回答的组件叫**冲突检测器**。它从两个方向改变搜索空间。与「把每个 join 都当作可自由重排」相比，它让空间变小：每排除一个非法重排，就少一块不必再探索的区域。而与 ClickHouse 此前「把每个非 inner join 当作屏障」的做法相比，它让空间变大：被屏障挡住的所有合法重排都回来了。优化器探索的计划比之前更多，而且每一个都返回正确结果。

## 我们补上的缺口

在此之前，ClickHouse 在一个独立阶段里优化半连接和反连接，位于 inner join 图之外：

- 优化器把 join 树压平成一张待重排的表图，但只接纳普通 join：半连接或反连接子节点从不被压平进去。
- 顶部的半连接或反连接会把图限制在两张表以内：不能重新结合，只能交换它的两个输入。
- 于是每个半连接或反连接都是**优化屏障**。查询被切成若干 inner join 孤岛，各自独立优化，半连接和反连接被钉在查询写下的位置。

后果是：一个高选择性的半连接或反连接无法被推到馈送给它的那些 inner join 之前，计划只能先构建完整的中间结果。

看这条查询：

```sql
SELECT sum(big.v + mid.v)
FROM big
INNER JOIN mid ON big.k = mid.k
LEFT SEMI JOIN tiny ON big.k = tiny.k
```

`big` 与 `mid` 共享 join key，所以 `big JOIN mid` 巨大；`tiny` 只持有很少几个 key，因此半连接会丢掉其中几乎全部。半连接被钉在顶部时，计划先构建 `big JOIN mid`。而把半连接放进 join 顺序搜索后，优化器可以先过滤 `big`：

![把半连接下推到 inner join 之下，把中间结果缩小约 496 倍](https://clickhouse.com/uploads/join_optimizer_semi_join_496x_dark_4295238c90.png)

| | 计划 | 最大中间结果 |
| --- | --- | --- |
| 无冲突检测器 | (big ⋈ mid) ⋉ tiny | 503,768,186 行 |
| 有冲突检测器 | mid ⋈ (big ⋉ tiny) | 1,015,092 行 |

也就是说中间结果小了约 **496 倍**，而两次用的是同一个 join 枚举器——唯一区别是半连接参与了搜索。结果完全相同。

## 建立在研究之上

我们的冲突检测器基于 [**On the Correct and Complete Enumeration of the Core Search Space**](https://dl.acm.org/doi/10.1145/2463676.2465314)（SIGMOD 2013）。那篇论文指出，早期方法可能漏掉有效计划，也可能放进非法计划，并给出了一个可证明既正确又完备的冲突检测器。

论文定义了*核心搜索空间*（core search space）：从原始 join 树出发，通过对其算子合法的代数变换所能到达的所有计划。它的冲突检测器恰好生成这个空间，不多不少。我们实现的就是这个检测器，覆盖 inner join、左/右/全外连接，以及左/右半连接与反连接。

## 检测器如何工作

### 四条规则

相邻两个 join 能否在不改变结果的前提下交换或重新分组，取决于它们的类型，某些情况下还取决于它们的谓词是否会拒绝 NULL。检测器检查四个性质来判断哪些变换是安全的。下面的表达式里，∘ᵃ 与 ∘ᵇ 表示 join 算子，e₁、e₂、e₃ 是它们的输入。comm 属性描述的是单个算子类型，其余三个则存放在以算子类型对为下标的矩阵里：

- **comm**：该算子可交换吗？（`a ⋈ b = b ⋈ a`）
- **assoc**：`(e₁ ∘ᵃ e₂) ∘ᵇ e₃ = e₁ ∘ᵃ (e₂ ∘ᵇ e₃)` 是否成立？
- **l-asscom**：`(e₁ ∘ᵃ e₂) ∘ᵇ e₃ = (e₁ ∘ᵇ e₃) ∘ᵃ e₂` 是否成立？
- **r-asscom**：`e₁ ∘ᵃ (e₂ ∘ᵇ e₃) = e₂ ∘ᵇ (e₁ ∘ᵃ e₃)` 是否成立？

考虑这条针对 `customers`、`orders`、`payments` 的查询：

```sql
SELECT customers.id, orders.id, payments.order_id
FROM customers
LEFT JOIN orders ON customers.id = orders.customer_id
INNER JOIN payments ON orders.id = payments.order_id
SETTINGS join_use_nulls = 1
```

在 `join_use_nulls = 1` 下，未匹配的行会用 NULL 补齐。下面 Plan A 遵循查询写下的 join 顺序；Plan B 是一个提议的重排，检测器必须拒绝它。这些是简化后的逻辑计划，只展示 join 与扫描，省略了最后的投影。它们**并不等价**。

**Plan A——原始**

```text
Inner join [orders.id = payments.order_id]
├── Left outer join [customers.id = orders.customer_id]
│   ├── Scan customers
│   └── Scan orders
└── Scan payments
```

**Plan B——Plan A 的非法重排**

```text
Left outer join [customers.id = orders.customer_id]
├── Scan customers
└── Inner join [orders.id = payments.order_id]
    ├── Scan orders
    └── Scan payments
```

对一个没有订单的客户，Plan A 先造出一行订单字段为 NULL 的记录，然后在 inner join 处因为匹配不上任何支付而丢弃它。Plan B 先把订单与支付 join 起来，然后在外连接处保留了这个客户。检测器必须拒绝把 Plan B 当作 Plan A 的替代，因为它改变了结果：assoc(⟕, ⋈) 为假。

现在换一条查询，把 join 类型的顺序倒过来：

```sql
SELECT customers.id, orders.id, payments.order_id
FROM customers
INNER JOIN orders ON customers.id = orders.customer_id
LEFT JOIN payments ON orders.id = payments.order_id
SETTINGS join_use_nulls = 1
```

对这条查询，Plan C 遵循写下的顺序，而 Plan D 是合法重排：

**Plan C——原始**

```text
Left outer join [orders.id = payments.order_id]
├── Inner join [customers.id = orders.customer_id]
│   ├── Scan customers
│   └── Scan orders
└── Scan payments
```

**Plan D——Plan C 的合法重排**

```text
Inner join [customers.id = orders.customer_id]
├── Scan customers
└── Left outer join [orders.id = payments.order_id]
    ├── Scan orders
    └── Scan payments
```

Plan C 与 Plan D 都只保留有订单的客户，并且在每个匹配的订单没有支付时也保留该订单：assoc(⋈, ⟕) 为真。因此检测器可以接纳 Plan D 作为 Plan C 的替代。

如果两个 join 都是左连接，在同样的等值条件下重新分组也是安全的。缺失的订单不可能匹配到支付，因为 `orders.id = payments.order_id` 会拒绝 NULL。而一个可能匹配到 NULL 补齐订单的条件就会破坏这一保证：assoc(⟕, ⟕) 只在拒绝 NULL 时成立。这就是为什么规则同时依赖 join 类型和它们的条件如何处理 NULL。

我们的实现把这些规则存成静态数据——comm 一行，另外三个矩阵——让检测器逐个检查每次提议的变换，而不是假定所有重分组都安全。

### 从矩阵到合法性测试

枚举开始之前，检测器会走一遍查询的原始 join 树。对每个算子，它记录左右输入子树、ON 子句引用了哪些表、以及该子句在哪些表上拒绝 NULL。然后，对每一对「矩阵禁止其变换」的算子，记录一条冲突。

每个算子在每一侧只要求其 ON 子句在该侧引用的表，而每条冲突都单独记成一条规则——*「如果 T₁ 中已有任一表被 join，则 T₂ 也必须全部被 join」*。例如在 Plan A 里，inner join 得到的规则是*「如果 **`orders`** 已被 join，则 **`customers`** 也必须被 join」*，这条规则拒绝 Plan B 的 `orders ⋈ payments`。把冲突保留为独立的、带条件的规则，而不是把它们全部折进必需表集合，正是检测器完备的原因：只有当某条冲突确实适用于某个计划时，它才拒绝该计划。枚举器每次考虑把表集合 S₁ 与 S₂ join 起来时，都要跑一次合法性测试：

```text
required_left ⊆ S₁  ∧  required_right ⊆ S₂   (or mirrored, with LEFT ↔ RIGHT)
∧  every conflict rule of the operator is obeyed by S₁ ∪ S₂
```

> 💡 **译注**：这一步是整个设计的枢纽。如果优化器把「必须一起 join 的表」简单合并成一个必需集合，那么这个集合会过大——很多本来合法的计划会因为某条冲突规则其实根本不起作用而被误杀。保留为「条件规则」意味着拒绝只在触发条件成立时发生，完备性才有保证；代价只是几次位掩码运算，相对于枚举本身可以忽略。

如果测试通过，那么在该切分处应用的那个算子就决定了结果 join 的类型与严格性（strictness）。这个测试只是几次位掩码运算，对枚举几乎不带来额外开销。

### 接进 DPsub

DPsub 把表的子集当作位掩码枚举，并为每个子集找出「用两个更小的连通子集构建它」的最便宜方式。检测器就位后，整棵 join 树作为一张表图进入 DPsub：每个外连接、半连接、反连接的两侧，以及 `FULL` join，全都在里面。还需要几块补充：

- **笛卡尔积。** `CROSS JOIN` 在什么上都不 join，因此不给图增加边。我们显式把它的两侧连起来，当作选择性为 1 的 join，这样图保持连通，DPsub 就能把笛卡尔积挪到最便宜的位置，同时它仍然作为 `CROSS JOIN` 执行并报告。
- **构建侧。** DPsub 的代价模型对 join 两侧方向一视同仁地计费，所以在搜索结束后，我们把较小的输入放到哈希 join 的构建侧；对外连接做 `LEFT` ↔ `RIGHT` 的镜像，但对 `ANY`、`SEMI`、`ANTI` join 从不动手，因为它们语义依赖于侧。
- **有界搜索。** 带检测器的 DPsub 能对最多 12 张表的 join 树做计划，半连接、反连接、外连接都算在内。更大的 join 树交给贪心优化器。

{{< figure src="/images/posts/clickhouse/blog-0869-the-new-cost-based-join-optimizer-with-reordering-support-for-non-inner-joins/01-flow.svg" caption="DPsub 搜索流程：join 树压平成一张表图后，冲突检测器先把代数约束转成必需集合与条件规则，枚举器每提出一次切分就用位掩码测试校验，只有通过校验的候选才进入代价比较。" >}}

## 验证 I：对着理论验

一个检测器只要错一次就会返回错误结果，所以我们按论文的方式来验证它。给定表数 *n*，一个 harness 会：

- 生成所有初始 join 树：所有树形 × 所有算子分配 × 所有二元等值谓词；
- 枚举每棵树的核心搜索空间；
- 并用三种独立方式检查每个候选计划：上线用的检测器、一个独立实现（它的定义就是核心搜索空间）、以及在带 NULL 的随机数据库上真实执行。

它统计三类数字：生成到核心搜索空间之外的计划（**invalid**，必须为 0）、核心计划中没能生成的（**missing**），以及执行失败的（必须为 0）。

### 小算子集

inner join、左外连接、反连接：

| 表数 | join 树 | 核心计划 | invalid | missing |
| --- | --- | --- | --- | --- |
| 3 | 30 | 94 | 0 | 0 |
| 4 | 495 | 4,696 | 0 | 0 |
| 5 | 11,010 | 377,434 | 0 | 0 |
| 6 | 2,000 | 145,657 | 0 | 0 |
| 7 | 2,000 | 618,710 | 0 | 0 |

### 大算子集

inner join、左/全外连接、半连接、反连接：

| 表数 | join 树 | 核心计划 | invalid | missing |
| --- | --- | --- | --- | --- |
| 3 | 80 | 243 | 0 | 0 |
| 4 | 2,080 | 16,207 | 0 | 0 |
| 5 | 72,320 | 1,615,294 | 0 | 0 |
| 6 | 2,000 | 77,194 | 0 | 0 |
| 7 | 2,000 | 228,662 | 0 | 0 |

（6 表和 7 表那几行的 join 树是抽样得到的。）在所有实验中，**检测器生成了全部 280 万个核心计划，没有一个非法的，也没有任何计划执行失败**。

## 验证 II：在真实引擎上验

### 差分模糊测试

一个 fuzzer 生成随机的多路 join 查询，混合 `INNER`、`LEFT`、`RIGHT`、`FULL`、`SEMI`、`ANTI`，包括只引用一侧的 ON 子句，跑在带有 NULL、重复 key 与不匹配 key 的真实数据上。每条查询用三种方式执行，结果与一个在 ClickHouse 内部计算的、与顺序无关且对 NULL 安全的校验和比对：

- **base**：按写下的顺序、不做重排，作为基准真值；
- **greedy**：现有的默认优化器；
- **DPsub**：带冲突检测器的 DPsub。

1,200 条最多 7 张表的查询：**0 处不一致**。

### 搜索空间

检测器在真实优化器上到底打开了多大一块搜索空间？统计 DPsub 探索的有效计划数，样本是 1,200 条 3 到 7 张表的查询：

| 表数 | 查询数 | 无检测器 | 有冲突检测器 | 增益 |
| --- | --- | --- | --- | --- |
| 3 | 389 | 757 | 757 | 1.00× |
| 4 | 403 | 1,283 | 1,583 | 1.23× |
| 5 | 396 | 1,633 | 2,883 | 1.77× |
| 6 | 407 | 3,228 | 8,868 | 2.75× |
| 7 | 405 | 2,678 | 30,816 | 11.51× |

到 7 张表时，**冲突检测器让 DPsub 能考虑的有效计划多了 11.5 倍**：一条查询的 join 越多，旧屏障藏起来的好计划就越多。

![DPsub 在有无冲突检测器时探索的有效计划数](https://clickhouse.com/uploads/join_optimizer_dpsub_search_space_e0355c483a.png)

### 测试

CI 里的无状态测试（stateless tests）会检查（包括但不限于）：每一对 join 类型都能作为一张图进入 DPsub 且结果不变、`ANY`/`SEMI`/`ANTI` 的严格性被保留、`join_use_nulls`、退化谓词以及笛卡尔积。

## 结果

回到我们那条半连接查询：

```sql
SELECT sum(big.v + mid.v)
FROM big
INNER JOIN mid ON big.k = mid.k
LEFT SEMI JOIN tiny ON big.k = tiny.k
```

但现在把它与之前的默认实现比较，也就是贪心优化器。在 `big` 与 `mid` 各 300 万行、`tiny` 有 100 个 key 的数据集上，贪心把半连接留在 `big JOIN mid` 之上：

```text
Join (left semi)
├── Join (inner)
│   ├── ReadFromMergeTree (big)
│   └── ReadFromMergeTree (mid)
└── ReadFromMergeTree (tiny)
```

带冲突检测器的 DPsub 把它移到 inner join 之下：

```text
Join (inner)
├── ReadFromMergeTree (mid)
└── Join (left semi)
    ├── ReadFromMergeTree (big)
    └── ReadFromMergeTree (tiny)
```

| | greedy | DPsub + 冲突检测器 | 加速 |
| --- | --- | --- | --- |
| 关闭 runtime join filters | 0.133 s | 0.035 s | 3.8× |
| 开启 runtime join filters（默认） | 0.044 s | 0.037 s | 1.2× |

ClickHouse 的 runtime join filters 会把哈希表的 key 下推到另一侧的扫描上，它在这条查询上已经挽回了一部分糟糕顺序带来的损失；而更好的计划并不依赖它。

在我们的性能测试所用的 TPC-DS（SF1）与 TPC-H（SF1/SF10）查询上，与贪心默认实现相比：

| 查询 | greedy | DPsub + 冲突检测器 | 变化 |
| --- | --- | --- | --- |
| TPC-H Q2 | 143 ms | 65 ms | −55% |
| TPC-DS Q73 | 260 ms | 143 ms | −45% |
| TPC-H Q5 | 574 ms | 320 ms | −44% |
| TPC-DS Q86 | 93 ms | 57 ms | −39% |
| TPC-DS Q65 | 302 ms | 227 ms | −25% |

## 怎么用

从 26.11 版本起，我们新的带冲突检测器的 DPsub 就是 join 的默认基于成本的优化器（CBO）：

```sql
SET query_plan_optimize_join_order_algorithm = 'dpsub,greedy';  -- greedy is the fallback for large Joins
SET query_plan_optimize_join_order_conflict_detector = 'c';     -- setting to'' turns it off
```

如果你想和之前的行为对比，可以按查询关掉它。要看每次 join 的更多细节，以及 join 顺序、类型与严格性，用 `EXPLAIN actions = 1`：

```sql
EXPLAIN actions = 1
SELECT ...
SETTINGS query_plan_optimize_join_order_algorithm = 'greedy',
         query_plan_optimize_join_order_conflict_detector = ''
```

## 总结

- **收益来自搜索半径，而不是新算法。** join 枚举器 DPsub 早就存在，真正的变化是把外连接、半连接、反连接从「屏障」变成「可搜索」。同一个例子从中获得约 496 倍的中间结果缩小，靠的只是让半连接参与搜索。
- **正确性是靠代数性质证明的，不是靠测试兜出来的。** 四条规则（comm / assoc / l-asscom / r-asscom）里有三条依赖「谓词是否拒绝 NULL」，所以 `join_use_nulls` 会直接决定哪些重排合法；这也是这类优化最容易写错的地方。
- **完备性和正确性会互相拉扯。** 把冲突折进必需表集合会让检查更简单，但会误杀合法计划；保留为条件规则才能既正确又完备，代价是每次切分多几次位掩码判断。
- **适用边界是 12 张表。** 超过就退回贪心优化器；再叠加 `query_plan_optimize_join_order_limit` 的控制，真正参与重排的表数可能只有 10 张。
- **升级后不必担心运行时变慢。** runtime join filters 已经能挽回部分糟糕顺序的损失，新计划是在此之上额外获得的收益；怀疑回归时可以用两个 setting 按查询回退到 `greedy` 并关闭检测器来对比。
