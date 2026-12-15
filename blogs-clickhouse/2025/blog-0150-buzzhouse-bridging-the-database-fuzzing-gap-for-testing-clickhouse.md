# BuzzHouse：补齐 ClickHouse 数据库模糊测试的缺口

> 原文标题：BuzzHouse: Bridging the database fuzzing gap for testing ClickHouse
> 原文链接：https://clickhouse.com/blog/buzzhouse-bridging-the-database-fuzzing-gap-for-testing-clickhouse
> 发布日期：2025-01-20
> 原文作者：Pedro Ferreira

---

## 核心要点

- ClickHouse 工程师 Pedro Ferreira 用 **5 个月**写出新模糊测试器 **BuzzHouse**，补上既有 fuzzer（SQLancer、SQLsmith、AST fuzzer、WINGFUZZ）的共同缺口：**没有一款能在保证查询正确性的同时生成足够复杂的查询**。
- BuzzHouse 上线后已在 ClickHouse 仓库里找出**约 100 个新 issue**，且大量不是崩溃类，而是「跑得通但结果错」的静默错误（wrong results）。
- 核心设计取舍是**不追求完全随机、也不追求完全合法**：用 catalog 快照记录表/列的真实状态，保证大部分查询可执行，同时保留少量随机回退，以避免缩小搜索域。
- 找错误结果的四条策略：dump 后回读、oracle 比对等价查询、换不同的 setting 重跑（线程数、外部排序/聚合、join 算法）、跨数据库换表后下推谓词。
- BuzzHouse 明确**没有采用 AFL/libFuzzer 那套代码覆盖率引导**——数据库语义太多、很多 bug 需要多客户端或重启才能触发、覆盖率模式每次只做微小变异，查询多样性反而更低。
- 规划中的定位分工：AFL/libFuzzer 管覆盖率，SQLsmith 管复杂查询，SQLancer 管正确性，Pstress/Sysbench 管重负载，BuzzHouse 管**基于随机 catalog 的随机查询**，AST fuzzer 管从测试用例变异。

## 导读

数据库模糊测试真正难的地方不是「怎么随机生成 SQL」，而是「怎么在随机生成的同时不让查询因为语法或语义错误而提前失败」——一旦查询全部报错，再大的随机性也只是在测试错误处理器。这篇文章由 BuzzHouse 的作者拆解了这道题：先讲为什么数据库 fuzzing 比编译器 fuzzing 难，再讲 catalog 语义、语句概率分布、代码覆盖率这三个具体陷阱，最后给出 BuzzHouse 的设计取舍。读完你能拿走一套「写领域 fuzzer 该在哪些维度上做决策」的清单，以及一个真实的静默错误案例——`LowCardinality` 类型在 dump/reload 后排序结果变了。

---

模糊测试（fuzzing）在过去几年成了一个火热的研究话题，用于发现软件中的问题，包括崩溃、错误输出与安全漏洞。数据库也不例外，已经有大量研究工具被开发出来。

ClickHouse 同样在用 fuzzer 主动测试——这些年来，SQLancer、SQLsmith、[AST fuzzer](https://clickhouse.com/blog/fuzzing-click-house)，以及更近的 [WINGFUZZ](https://clickhouse.com/blog/fuzzing-wingfuzz) fuzzer 都被用来测试 ClickHouse。

加入 ClickHouse 之后，我一直在审视现有的测试基础设施，并注意到他们的 fuzzer 有一个明显的缺口：**没有一款能在生成高度复杂查询的同时，把查询正确性放在心上**。

于是在过去 5 个月里，我开发了 BuzzHouse——一款新 fuzzer，用来补上现有测试基础设施中的这个缺口。BuzzHouse 已经在 ClickHouse 里找出[约 100 个新 issue](https://github.com/ClickHouse/ClickHouse/issues?q=is%3Aopen+label%3Afuzz+author%3APedroTadim)。本文要讲的，就是给数据库做模糊测试时需要考虑什么。

![Fuzz_01.png](https://cms.clickhouse-dev.com:1337/uploads/Fuzz_01_2f5ac9f93f.png)

## 什么是对 fuzzing（模糊测试）？

在讨论「为什么给数据库做模糊测试很难」之前，先简单定义一下 fuzzing。Fuzzing，或称模糊测试，是一种软件测试技术：向程序输入随机、意外或非法的数据，以暴露 bug、崩溃或漏洞。通过模拟不可预测的用户行为，fuzzing 能帮助发现标准测试中容易被忽略的边界情况。从操作系统到编译器再到数据库，它被广泛用于提升软件的健壮性与安全性。

## 为什么给数据库做模糊测试很难

数据库是一个复杂系统，囊括查询处理与优化、数据存储、缓冲区管理，而对于 ClickHouse 这类系统，还包括跨多个节点的分布式处理。在如此复杂度的前提下，构建一个能测试数据库的 fuzzer 绝非易事。同时，试图覆盖数据库系统的所有层次会愈发困难，因为需要更多样化的输入。

### 如何生成查询？

我们可以从最上层看起，也就是客户端的查询解析与处理。包括 ClickHouse 在内，大多数数据库以 SQL 作为输入语言，因此多数数据库 fuzzer 都是为生成 SQL 查询而写的。第一个设计问题就是：**查询怎么生成？** 有些 fuzzer 完全随机生成，另一些则采用「积压/回放」（backlog）策略。两种做法都没错，但取决于你选哪一种，某些用例根本不会被生成，某些 bug 也就永远找不到。

以 [TPC-H](https://clickhouse.com/docs/en/getting-started/example-datasets/tpch) 的 Q5 为例：

```sql
SELECT
    n_name,
    sum(l_extendedprice * (1 - l_discount)) AS revenue
FROM
    customer,
    orders,
    lineitem,
    supplier,
    nation,
    region
WHERE
    c_custkey = o_custkey
    AND l_orderkey = o_orderkey
    AND l_suppkey = s_suppkey
    AND c_nationkey = s_nationkey
    AND s_nationkey = n_nationkey
    AND n_regionkey = r_regionkey
    AND r_name = 'ASIA'
    AND o_orderdate >= DATE '1994-01-01'
    AND o_orderdate < DATE '1994-01-01' + INTERVAL '1' year
GROUP BY
    n_name
ORDER BY
    revenue DESC;
```

用户写这样的查询时，期望所有表与列都是有效的。但如果 fuzzer 只生成合法的标识符，那么来自「不存在的表与列」的 bug 就永远不会被发现。

这里另一个有意思的点是分组。SQL 的语义很复杂，这让随机生成查询更困难。在这个例子里，我们必须确保投影要么使用 `n_name` 列，要么使用聚合函数内部的列，才算正确。还会有其他规则，比如聚合不能出现在 WHERE 子句里、窗口函数不能出现在聚合函数内部。把这些语义放在心上之后，随机生成正确查询就变得很困难。而如果为了满足这些限制去收缩生成集合，被生成的查询域会缩小，能发现的 bug 数量也随之减少。

有些语句——比如 DROP 和 DETACH——会让表变得不可用。fuzzer 最好能感知这一点，才能在查询中使用有效的表。我们可以跟踪这些语句造成的变更，但随着特性增加（比如可能依赖这些表的 SQL 视图），维护这份信息会越来越复杂。

随着被测特性增多——SQL 函数、查询子句、数据类型、表/列/数据库的数量、ClickHouse 里的 INSERT 或 OPTIMIZE 这类其他语句、更多表引擎——组合数量会急剧膨胀。当我们想在 fuzzer 里生成正确查询、或测试一个新特性时，这就成了一个现实问题。如我前面所说，要么尽量规避这些错误、收缩生成域，要么忽略它们、去提升查询正确性。**在 BuzzHouse 里，我选择在大多数场景下生成正确输出，同时保留少量随机回退。**

### 发现错误结果

以当前最前沿的研究水平，我们在 BuzzHouse 里能发现「结果错误」的查询，而 SQLsmith 之类的 fuzzer 做不到。具体策略包括：

- dump 一张表再读回来，这样也顺带测试了各种格式。
- 用 oracle 执行并比对等价查询。这个策略由 SQLancer 首创。
- 用不同 setting 跑同一条查询，比如线程数、开启/关闭外部排序或外部聚合、换一种 join 算法。
- 把表替换成另一个关系型数据库里的表，然后下推谓词，再用相同的 ORDER BY 或全局聚合查询比对计算结果。

下面这个 issue 是在 dump 并重新插入数据之后发现的。插入之后 block 顺序变了，从而影响了 `LowCardinality` 类型的排序。

```sql
SET allow_suspicious_low_cardinality_types = 1;
CREATE TABLE t0 (c0 LowCardinality(Nullable(Int))) ENGINE = MergeTree()
ORDER BY (c0) SETTINGS allow_nullable_key = 1;
INSERT INTO TABLE t0 (c0) VALUES (1);
INSERT INTO TABLE t0 (c0) VALUES (0), (NULL);
SELECT c0 FROM t0 ORDER BY c0 DESC NULLS LAST;
-- 1
-- NULL
-- 0
```

> 💡 **译注**：上面这段复现为什么能成立？`LowCardinality` 并不是「每行存一个字符串」，而是把列值编码成**字典 ID + 字典**，扫描时按字典序解码。写盘时如果两个 part 的字典顺序不同，merge 阶段按字典 ID 比较就等于按「各自 part 里的字典序」比较，而不是按真实值比较。dump 再 reload 会触发 part 重建，字典顺序可能变，于是 `ORDER BY` 的结果就跟单次写入时不一样。这类 bug 不会崩溃、不会报错，只有「同一份数据、两种路径、结果不一致」的比对才能抓到——这正是 BuzzHouse 把「dump 后回读」列为第一策略的原因。

### 用代码覆盖率吗？

AFL、libFuzzer 这类当前最前沿的 fuzzer 技术会用代码覆盖率在 fuzzing 过程中寻找新代码路径。乍听很诱人，但以数据库的复杂度，寻找新路径会越来越难。原因有三：第一，SQL 语言要遵守的语义很多，如上所述；第二，很多 issue 需要更多输入才能触发，比如多客户端或服务端重启；第三，覆盖率引导的 fuzzing 会慢得多，而且由于每次循环只对查询做很小的变异，生成查询的多样性反而更低。同时，你还得备份生成的语料库，以便之后继续同一轮会话。**在 BuzzHouse 里，我们目前决定不使用代码覆盖率**，而是把这一能力留给现有 fuzzer 去补。

### 事件发生频率

下一个重要决策是事件的随机性。fuzzer 做的每一个决定都基于概率。一旦概率定下来，fuzzer 能生成的事件可能性就被限制住了。假设 fuzzer 要决定下一条生成什么查询：

- 10% 的概率建表。
- 50% 的概率跑 SELECT（分析型数据库里 SELECT 更常见，所以应该生成得更多）。
- 20% 的概率往表里插入。
- 5% 的概率删表。
- 5% 的概率从表里删除（ClickHouse 里的 lightweight delete）。
- 10% 的概率执行 ALTER。

这张概率表听起来合理，然而**每 20 条查询就会生成一条 DROP**。后果是什么？由于组合数量，一条 DROP 语句成功的概率比 CREATE TABLE 高得多。甚至有可能把 catalog 里的表全删掉，而一张新表都没建。更进一步，当大量 INSERT/UPDATE/DELETE 随时间不断发出时，要对一张长期驻留在服务端的表做长周期测试就变得很困难。**这些看似微小的决策，会决定 fuzzer 最终能做到什么。**

## 为 ClickHouse 设计 fuzzer

除上述几点之外，构建 fuzzer 还有其他设计决策。以下是问题清单与已实现的选择：

- 要不要让多个客户端并行跑？如果要，客户端之间怎么同步？目前 BuzzHouse 只用一个客户端。
- 所有 fuzzer 都跑在客户端侧。那服务端怎么 fuzz？用另一个专门的 fuzzer 去测服务端。
- 不是所有 issue 都是崩溃。我们还要看查询的错误结果、错误消息的质量，以及性能。BuzzHouse 能检测出部分错误结果；性能方面，之后可以连续跑查询并做基准对比。
- 从 TPC-H Q5 看，fuzzer 生成的查询该多大？该 join 多少张表？注意笛卡尔积会生成巨大的中间结果，把 fuzzer 拖慢。BuzzHouse 为此提供了可调的 `depth` 与 `width` 参数。
- 平均而言，一张表该在 catalog 里保留多久？表元数据怎么更新？BuzzHouse 始终保证 catalog 里至少留着 3 张表。ALTER 语句会对每张表执行，但与其他数据库里存在同名对等表的表除外。
- 错误消息也要看：有些 bug 不崩服务端，而是输出奇怪的错误消息。有时错误消息可能是对的，也可能是错的。未来我们可以维护一份「服务端应当抛出的错误消息」清单。
- 慢查询里，哪些是真的合法变慢、哪些不是？这个问题很难回答。不过我们可以拿其他数据库的性能做对比。

把上面这些点合起来看，要构建一个覆盖所有场景、进而找出所有已存在问题的 fuzzer，是非常困难的。**一个简单的设计决策就会影响 fuzzer 能生成什么。**

BuzzHouse 通过一系列语法假设，尽力生成尽可能正确的查询：

- 始终为函数生成正确数量的参数。
- 只使用查询中已存在表的列。
- 用 CREATE/ALTER/DROP 变更同步备份 catalog。
- 始终保持查询语法正确。

但代码库为了处理这些假设会变得更复杂，而且每当新增特性都必须跟着更新。另外别忘了，像 `SELECT 1 FROM idontexist;` 这种平凡查询是不会被生成的。

{{< figure src="/images/posts/clickhouse/blog-0150-buzzhouse-bridging-the-database-fuzzing-gap-for-testing-clickhouse/01-flow.svg" caption="BuzzHouse 的单轮循环：先维护 catalog 快照，再按概率挑选语句类型，只生成参数与列都真实存在的 SQL，最后用 oracle 与多 setting 重跑校验结果而不是只看是否崩溃。" >}}

## 小结

BuzzHouse 的诞生是为了解决 ClickHouse 所用 fuzzing 体系中关键的缺口。

它专注于生成复杂但正确的查询、并识别崩溃之外的各类问题，从而与现有测试数据库的工具链形成互补：

- 用 AFL 和 libFuzzer 做代码覆盖率引导的 fuzzing。
- 用 SQLsmith（[https://github.com/anse1/sqlsmith](https://github.com/anse1/sqlsmith)）做复杂查询生成。
- 用 SQLancer（[https://github.com/sqlancer/sqlancer](https://github.com/sqlancer/sqlancer)）做查询正确性验证。
- 用 Pstress（[https://github.com/Percona-QA/pstress](https://github.com/Percona-QA/pstress)）施加高负载。计划之后可能集成进 ClickHouse CI。
- 用 Sysbench（[https://github.com/akopytov/sysbench](https://github.com/akopytov/sysbench)）跑持续负载（1 小时以上）。也在 CI 的计划里。
- 用 BuzzHouse 跑基于随机 catalog 的随机查询。
- 用 AST fuzzer 变异来自测试的查询，也可能变异其他 fuzzer 的输出。
- 用一个自定义脚本 fuzz 服务端，并把其他现有 fuzzer 插进去。

BuzzHouse 已经找出超过 100 个新 issue，这印证了它的价值，也说明多样化的 fuzzing 手段对于提升 ClickHouse 这类数据库的健壮性与可靠性有多重要。

BuzzHouse 即将合入 ClickHouse 源码。如果你好奇，可以去看这个 [pull request](https://github.com/ClickHouse/ClickHouse/pull/71085)。

## 总结

- **数据库 fuzzer 的第一道难题是「生成合法输入」，不是「生成随机输入」**。一旦查询因语法或语义错误提前失败，随机性再大也只是在测错误处理器。catalog 快照 + 语法假设是 BuzzHouse 的核心解法。
- **catalog 状态必须跟着 DDL 走**。DROP、DETACH、视图依赖都会让「表存在」这个前提失效；维护这份状态的代码会随特性增加而变复杂，但不维护就只能生成平凡查询。
- **概率分布是隐式契约**。给 DROP 5% 的概率，等于承诺每 20 条查询删一张表——最终可能表全被删光，长周期测试也就无从谈起。
- **覆盖率引导不适合这个场景**。SQL 语义约束多、多客户端/重启类 bug 难以覆盖、变异粒度太细导致多样性下降，这三点让 AFL 式方案在数据库上性价比不高。
- **真正值钱的是「静默错误」**。崩溃会被 CI 拦住，结果错不会。dump/回读、oracle 比对、换 setting 重跑、跨库换表下推这四条策略，本质都是在制造「同一份数据的第二条计算路径」。
- **fuzzer 之间是分工关系而非替代关系**：覆盖率、复杂查询、正确性、重负载、随机 catalog 各管一段，缺一段就有一类 bug 永远躺在那里。
