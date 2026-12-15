# 基准测试与蒙昧主义：一条不该越过的「红线」

> 原文标题：Benchmarks and Obscurantism: A “red” line that should not be crossed
> 原文链接：https://clickhouse.com/blog/databricks-reyden-benchmark-transparency-clickhouse
> 发布日期：2026-06-30

---

## 核心要点

- Databricks 在主题演讲中展示了 ClickHouse 在 Reyden 基准测试里「崩溃」的画面，但没有披露硬件规格、成本、配置、缓存设置，也没有披露足够的方法论，Databricks 之外的人无法复现或验证这个结果。
- 用唯一被明确指出的设定（TPC-H SF1 与 Q6 查询）复现：ClickHouse 没有崩溃。单个 30 vCPU 节点在 P90 延迟低于一秒的情况下稳定跑到约 **420 QPS**。
- 想上 **15,000 QPS** 只需要算术：`15000 / 420 = 35` 个节点，实测 30–40 个未调优节点即可，不做任何额外优化。
- 反过来推算 Databricks 自己的测试规模：他们称 ClickHouse 在 1200–1500 QPS 之间崩溃，按单节点 420 QPS 折算约等于 **3 个节点、约 90 vCPU**。
- 两个数据集都极小——TPC-H SF1 和约 2.2 万行的 NYC Taxi 样本可以整个塞进 iPhone 的内存，这测的是「已缓存数据查得多快」，不是引擎在规模下的表现。
- 结论不是「ClickHouse 更快」，而是：基准测试只有开放、可复现、细节足够才成立；否则它只是一个需要你凭信仰接受的声明。

## 导读

这是一篇带点火气的回应文章。Databricks 在 Data and AI Summit 的主题演讲里发布了低延迟计算产品 Reyden，并用一张图展示 ClickHouse 在基准测试中「崩溃」，却几乎没给出任何可供外部验证的细节。ClickHouse 产品经理 Melvyn Peignon 因此做了一件最朴素的事：拿原文唯一说得清的两件事——TPC-H SF1 数据集和 TPC-H Q6 查询——自己跑一遍，看能不能把 ClickHouse 弄崩。答案是不能，而且在完全不调优的情况下，15,000 QPS 只需要 30–40 个节点。文章真正的落点不在数字，而在方法论：为什么「不透明 + 不可复现」的基准测试会退化成 benchmarketing，以及一份合格的基准测试至少应该公开哪些东西。读完你能判断任何一张性能对比图的可信度，也能知道 ClickHouse 自己是怎么交作业的。

---

> **TL;DR**
>
> Databricks 在主题演讲中展示 ClickHouse 在一项针对 Reyden（其新的、需要申请才能使用的低延迟计算产品）的基准测试中「崩溃」。但该基准测试没有披露硬件、成本、配置、缓存设置，也没有披露足够的方法论，让 Databricks 之外的人能够复现或验证这个结果。
>
> 我们用唯一被清楚指出的设置细节——TPC-H SF1 与 Q6——尝试复现所声称的 ClickHouse 故障。ClickHouse 没有崩溃。单个 30 vCPU 节点在亚秒级 P90 延迟下维持了约 420 QPS，而要扩展到 15,000 QPS，归根到底只是一个直白的容量估算问题：大约 30 到 40 个未调优节点。
>
> 这正是本文真正的观点：基准测试结果只有在开放、可复现、细节足够供人检查时才有用。否则，它们只是一些你必须凭信仰接受的声明。

## 为什么基准测试的透明度很重要

在 ClickHouse，我们热衷于在各种数据集和基准测试上检验产品的表现。我们坚信，以透明、可复现的方式对产品做基准测试，是向最终用户提供高质量信息的关键，也能促成公平、透明的竞争格局，最终推动不同技术持续创新。

话虽如此，比较两个软件产品并不是一件轻松的事，尤其当没有人对参与评估的所有系统都同样精通时。每个产品都有自己的架构、配置模型、优化手段和取舍，这意味着即便是最善意、最严谨的基准测试也**可能**漏掉重要的东西。所以我们认为基准测试应当是开放、透明、可复现的。至少，它提供了一个可以开启对话、凸显系统之间细微差异的共同基线。如果某个系统的专家在基准测试中发现了配置问题，他们应该能够指出来，而这份基准测试也应该易于更新和重跑。Snowflake 最近发生的事正是如此：在[我们最初的基准测试结果](https://clickhouse.com/blog/write-side-cost-performance-snowflake-clickhouse)发布后，[Snowflake 给出了反馈](https://www.snowflake.com/en/blog/engineering/efficient-snowflake-ingestion-query-ready/)。我们采纳了他们的意见，按他们的全部建议更新了配置，并[重跑了对比](https://clickhouse.com/blog/real-time-analytics-cost-performance-snowflake-vs-clickhouse)。接下来，由基准测试的读者根据数据和方法论自行判断，什么对他们最重要，他们想从中提取什么洞见。

> 要有用，基准测试必须可复现，并且是在清晰的方法论下执行的。做不到这一点，我们就会慢慢滑向欺骗与[蒙昧主义](https://en.wikipedia.org/wiki/Obscurantism)——或者，像有些人喜欢说的那样，「benchmarketing」（用基准测试做营销）。

> 💡 **译注**：为什么「不可复现」比「结论错误」更严重？结论错了可以被证伪并修正，而不可复现的结论在传播环节是不可证伪的——它只留下一个印象（「X 崩溃了」），却抽掉了让人去查证的所有把手（硬件、配置、数据、脚本）。一旦这种形式被接受，性能对比就退化成公关素材：谁的发布会声量大，谁的图就赢，工程判断随之失效。这也是为什么「披露足够细节」不是礼貌，而是让基准测试具备成为论据的资格。

## Databricks 的 Reyden 基准测试

我想写基准测试透明度这个话题，是因为我刚从旧金山回来，在那里参加了 Databricks Data and AI Summit——Databricks 用来展示新产品发布的会议。其中最让我感兴趣的是 Reyden 的发布。如果你没看过，一句话概括：Databricks 开发了一个新的计算组，目标是应对低延迟查询负载。主题演讲中 ClickHouse 被提到和引用了好几次。

![unnamed.png](https://clickhouse.com/uploads/unnamed_70ab69925d.png)

这对实时分析领域是个好消息：意味着有更多人在攻克这个问题，我们也许会看到更多创新。但在我看主题演讲时，有一张基准测试图引起了我的注意。

![unnamed (1).png](https://clickhouse.com/uploads/unnamed_1_f49bd032dd.png)

黄绿那条线是 ClickHouse（顺便说一句，那是我们的旧配色，新配色是 `#FAFF69`），蓝色线是 Snowflake，红色线是 Databricks。作为 ClickHouse 的产品经理，看到 ClickHouse 在基准测试中「崩溃」，对我来说是个大问题，所以主题演讲一结束，我立刻着手复现这个基准测试，想看看 ClickHouse 究竟怎么会在这点负载下崩溃。

## 数据集的选择

在 Reyden 的发布中，他们至少透露了用了两个数据集：

- TPC-H 基准测试（重点强调 TPC-H SF 1——该基准测试中最小的 scale factor），方便的是，这也是 Databricks 提供的一个示例数据集。

![unnamed (2).png](https://clickhouse.com/uploads/unnamed_2_dfc06bf074.png)

- NYC Taxi 数据集。这个数据集有多种规模，但 Databricks 提供的样本恰好落在主题演讲中高亮那张图对应的查询范围里；他们提供的样本大约是 2.2 万行。

![unnamed (3).png](https://clickhouse.com/uploads/unnamed_3_ddc2fc29ec.png)

总体而言，这个选择挺有意思，主要原因是：

> 这些数据集太小了。小到可以整个放进一台 iPhone 的内存里。
>
> 在这种规模下，你测的不是引擎在规模下的表现，而是它查询「已经在内存缓存里的数据」有多快。
>
> 对于一个宣称能在任意规模下工作的查询引擎，我会期待 Databricks 使用 TB 级别的真实数据集，而不是这么小的数据集。

这又是一个说明开放透明的基准测试为何关键的例证。不过，唯一我们确切知道规模的数据集是 TPC-H——他们在某张图中标明使用了 scale factor 1。那就用这个数据集来尝试复现 Databricks 的基准测试，看看能不能让 ClickHouse[「崩溃」](https://en.wikipedia.org/wiki/Crash_(computing))。

## 复现这次「崩溃」

数据集是 Databricks 就这次基准测试提供的唯一一条信息。我们不知道用了多少硬件、实验期间应用了哪些设置、启用了哪类缓存、运行测试的基础设施花了多少钱，甚至不知道 ClickHouse 是自托管还是云上部署。

我本来想直接拿 ClickHouse 和 Reyden 做正面对比，所以理想情况下至少应该知道用的是什么硬件、基准测试的成本是多少。我们有一个 Databricks 账号，用来测试我们与 Databricks 生态的各种集成（Unity Catalog、Delta 表、Iceberg 表、Spark connector 等）。由于 Reyden 是需要申请才能使用的（gated），我联系了 Databricks 的客户经理申请访问权限，好自己测一下 Reyden。截至本文发布，我仍未收到回复；我的申请卡在「仍在等待产品团队审批」。

所以这次基准测试里我没法用 Reyden，这让测试变得复杂。考虑到关于这项基准测试如何执行的信息完全缺失，我只有一个选择：与其把 ClickHouse 和 Reyden 做对比，不如去复现 Databricks 声称发生在 ClickHouse 上的那次崩溃，看看能不能让 ClickHouse 承载超过 Databricks 报告的 1500 QPS。

在开始基准测试之前，有几点需要说明：

- ClickHouse 单节点最多支持 1000 个并发查询，这是一个[可配置项](https://clickhouse.com/docs/operations/settings/settings#max_concurrent_queries_for_all_users)，可以根据你运行的负载调整。
- 这次基准测试用的查询是 TPC-H 的 Q6，一个非常简单的查询，主要考验软件的过滤和简单聚合能力。如下所示：

```sql
SELECT sum(l_extendedprice * l_discount) AS revenue
FROM lineitem
WHERE l_shipdate >= '1994-01-01'
  AND l_shipdate < '1995-01-01'
  AND l_discount BETWEEN 0.05 AND 0.07
  AND l_quantity < 24
```

先把这个数据集加载进 ClickHouse。使用我们与 [Databricks Unity Catalog](https://clickhouse.com/docs/use-cases/data-lake/unity-catalog) 的原生连接器，我可以直接连到自己的 Databricks 环境，把 TPC-H 数据加载进 ClickHouse。

第一步是评估单个 ClickHouse 节点能处理多少查询。这次测试我用一个 30 vCPU、120 GB 的 ClickHouse 节点。鉴于这些查询非常简单，可以预期它们在单节点上执行得极快。我不打算花时间去调整 ClickHouse 的任何设置，直接把 Vegeta 脚本指向 ClickHouse 发查询。

![unnamed (4).png](https://clickhouse.com/uploads/unnamed_4_aef952de14.png)

橙色虚线是 Databricks 声称 ClickHouse 崩溃的 QPS 阈值。黄色线是 ClickHouse（单节点）在不同 QPS 负载下的表现。

从图上可以看到，单个 ClickHouse 节点在保持 P90 延迟低于一秒的前提下可以稳定承受最高 420 QPS。如果你继续提高 QPS，ClickHouse 就没有足够的 CPU 来处理进来的查询。每个查询都要等 CPU，延迟不可避免地上升；延迟上升意味着越来越多查询被并发处理，ClickHouse 最终会撞上我们在云上定义的 [1000 并发查询阈值](https://clickhouse.com/docs/operations/server-configuration-parameters/settings#max_concurrent_queries)，开始拒绝新的入站查询。没有崩溃——尽管我们把 ClickHouse 压得相当狠。拒绝查询是为了保护系统。在这种情况下，客户端只需重试查询，或者为 ClickHouse 集群增加计算资源。

你可以在下面看到这个行为的实际表现：

![unnamed (5).png](https://clickhouse.com/uploads/unnamed_5_fe84c5680a.png)

随着并发查询数上升，ClickHouse 开始拒绝新查询以保护系统。整个基准测试本质上只衡量一件事：一个系统能多有效地利用 CPU 尽可能快地处理查询。如果你能把这项指标优化好，任何像样的分布式系统都能在增加节点时线性扩展。

现在我们知道了单节点能扛 420 QPS，那么要处理 15,000 QPS 需要多少节点就只是简单算术，**而且不做任何其他优化**：

`15000 / 420 = 35 nodes`

> 注意，还有很多别的方式可以提高 ClickHouse 能承受的 QPS。例如，我们可以用 `max_threads = 1` 来限制 CPU 饥饿，或者启用查询缓存（[在 Databricks 里默认开启](https://docs.databricks.com/aws/en/sql/user/queries/query-caching)）。再说一遍，我们完全不知道 Databricks 基准测试选了什么配置，所以我们假设 ClickHouse 那一侧没有做任何优化。无论如何，本文讨论的不是如何优化 ClickHouse，而是基准测试的透明度。

这也让推算 Databricks 自己那次基准测试用了多少 ClickHouse 节点变得容易：主题演讲中他们提到 ClickHouse 在 1200 到 1500 QPS 之间崩溃，那就意味着 3 个节点，约 90 vCPU。

为了好玩，我们测几组不同配置，看它们表现如何：

![unnamed (6).png](https://clickhouse.com/uploads/unnamed_6_b72a465e81.png)

正如预期，要在不做任何额外优化的情况下承受 15K 并发查询并把 P90 延迟保持在亚秒级，我们需要 30 到 40 个节点。

我们还可以监控查询被拒绝的比例：

![unnamed (7).png](https://clickhouse.com/uploads/unnamed_7_cbaf1fd2f9.png)

所以只有 1 节点和 10 节点的配置，才会出现并发查询过多的情况。

不过，我们仍然可以把上面的指标拼到 Databricks 那张图上，就得到下面这张图：

![unnamed (8).png](https://clickhouse.com/uploads/unnamed_8_249c698e17.png)

当然，这是在拿苹果比……汽车——但这大致就是上周被展示出来的东西。如果你拿这张图去宣称 ClickHouse 比 Reyden 更好，那就错了，因为你依然缺少关于对方那些基准测试是怎么跑出来的关键信息。Reyden 的成本如何？当数据集增长、你不是反复跑同一条查询时，它表现如何？基于数据湖的方案能满足你[所有实时需求](https://clickhouse.com/blog/selecting-a-real-time-analytical-database)吗？

这次小小的基准测试练习凸显了几件事：

1. 在我跑的这些基准测试中，我没能让 ClickHouse 崩溃。
2. 做一次恰当的容量估算、不加其他优化，ClickHouse 就能毫不费力地承受 15,000 QPS，且无需任何调优。
3. 很多性能问题可以通过加算力解决。一个重要的问题是：哪个系统在解决同一问题时[成本效率更高](https://clickhouse.com/blog/costbench-data-warehouse-cost-performance)。
4. 调几个设置还能进一步提高 QPS：
   - 线程数
   - 启用查询缓存
   - 创建 projection
   - 等等

## 结论

基准测试很棒（而且也很好玩）。做得好时，它们能给工程团队提供真正有价值的改进信号。但 Databricks 在主题演讲中展示的那份基准测试，以及他们 [LakeHouse//RT 发布](https://www.databricks.com/blog/introducing-lakehousert-real-time-performance-unified-lakehouse)博客里的那份，都没有达到这个标准。它们不开放、不可复现，细节也不足以提供有意义的信息或可执行的判断。

这正是这件事令人意外的地方。Databricks 长期以来把自己定位在「开放」之上，直到今天仍在把这一点作为自身叙事的核心。正是这家公司在 [2021 年庆祝废除 DeWitt 条款](https://www.databricks.com/blog/2021/11/08/eliminating-the-dewitt-clause-for-database-benchmarking.html)，而当时厂商们还在用许可条款阻止公开基准测试。五年之后，他们却在主题演讲里，用一个竞争对手无法获取的产品，展示了一份不透明的基准测试，细节少到没人能验证结果。

最终，我们建议你自己去测这个产品。我们相信开放，会把跑过的一切都发布在一个[公开的 GitHub 仓库](https://github.com/ClickHouse/CostBench)里，连同数据、查询、配置和复现结果所需的步骤。我们相信这是让基准测试变得有用的唯一途径：不是作为主题演讲里的一张幻灯片，而是作为客户、工程师和竞争对手都能检查、质疑并从中学习的东西。

---

## 总结

- **「崩溃」这个说法要先被定义**。ClickHouse 在压测到极限时的行为是拒绝新查询（回压保护），而不是进程崩溃；把「拒绝」画成「崩溃」再配上不可复现的图，是最容易误导读者的一类表达。
- **容量估算是算术题，不是玄学**。440 QPS/节点这类单节点基线一旦测出来，15,000 QPS 就等价于 30–40 个节点；反推 Databricks 那侧「1200–1500 QPS 就崩」，也是同样的算术：约 3 个节点、90 vCPU。
- **数据集规模决定结论能推广的范围**。TPC-H SF1 与 2.2 万行 NYC Taxi 都能放进内存，这类测试衡量的是缓存命中与 CPU 效率，不能推出「在 TB 级真实数据上谁更快」。
- **不调优就跑，是刻意的保守假设**。作者明确假设 ClickHouse 侧没做任何优化（不开查询缓存、不限 `max_threads`、不建 projection），这样才能在最不利条件下回答「会不会崩」。
- **可复现的门槛是具体的**：数据、查询、配置、硬件、成本、复现脚本。缺任何一项，读者就只能把结论当声明接受——而这份声明最终会变成幻灯片上的一条线，而不是一个可以挑战的论据。
- 一句话：基准测试的价值不在「谁赢了」，而在「别人能不能照着跑一遍，然后和你争论」。
