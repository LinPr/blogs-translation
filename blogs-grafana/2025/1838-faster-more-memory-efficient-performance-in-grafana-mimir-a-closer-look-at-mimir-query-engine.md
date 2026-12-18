# Grafana Mimir 更快、更省内存：深入解析 Mimir Query Engine

> 原文标题：Faster, more memory-efficient performance in Grafana Mimir: a closer look at Mimir Query Engine
> 原文链接：https://grafana.com/blog/faster-more-memory-efficient-performance-in-grafana-mimir-a-closer-look-at-mimir-query-engine/
> 发布日期：2025-09-17

---


## 核心要点

- 如果它需要加载 10 个 series，它就会把这些都加载进内存
- 同理，如果第一个 selector 匹配到 100 万个 series，它就会一次性把它们的全部样本都加载进内存
- 需要强调的是，MQE 与所有稳定的 PromQL 功能 100% 兼容
- 如上所述，Mimir Query Engine 现在已经可用，并自 Grafana Mimir 2.17 起成为默认引擎
- MQE 随 Grafana Mimir 2.17 推出，同时也是即将到来的 Mimir 3.0 的一项基础性功能，为用户带来更快、更省内存的性能表现

## 导读

直到不久之前，[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)——我们开源、可水平扩展、多租户的时间序列数据库（TSDB）——一直**只**使用 [Prometheus 的 PromQL 引擎](https://github.com/prometheus/prometheus/tree/main/promql)来评估查询。PromQL 引擎工作得很好，但它有时需要占用大量内存，尤其是在 Mimir 的 querier 组件里。为了解决这个内存消耗问题，我们最近引入了 **Mimir Query Engine（MQE）**。（全文分 4 个小节展开。）

---

MQE 随 [Grafana Mimir 2.17](https://grafana.com/?pg=blog&plcmt=body-txt) 推出，同时也是即将到来的 Mimir 3.0 的一项基础性功能，为用户带来更快、更省内存的性能表现。

本文会带你看进 MQE 的内部，了解它与 PromQL 引擎的差异，以及我们是如何开发它的。你也可以在下面这场 GrafanaCON 2025 演讲中了解更多关于 MQE 以及 Mimir 3.0 其他计划功能的内容。

> **注意**：虽然自 Grafana Mimir 2.17 起 MQE 已是默认查询引擎，但我们**并没有**移除对 Prometheus 查询引擎的支持。你仍然可以通过命令行参数或配置项[使用这个引擎](https://grafana.com/docs/mimir/latest/configure/about-configurations/?pg=blog&plcmt=body-txt)。

## Mimir 的内存消耗与 PromQL 引擎：概览

要理解我们为什么开发 MQE，先了解一些关于 Mimir 内存消耗与 PromQL 引擎的基础知识会很有帮助。

在 Mimir 里，[querier](https://grafana.com/docs/mimir/latest/references/architecture/components/querier/?pg=blog&plcmt=body-txt) 是评估查询的组件。在 Grafana Labs 内部，我们运行着多个大型 Mimir 集群。我们注意到 querier 的内存占用经常在**大幅波动**，因为不同查询会加载不同数量的样本。我们必须设置足够的内存 request 与 limit，以尽量降低「实际内存使用超过 limit 导致 querier pod 被 Kubernetes 调度器杀掉」的概率。

上面的可视化展示了 querier 内存使用量与 memory request、memory limit 的对比曲线。虽然把 limit 与 request 都设得很高确实能用，但如果 querier 并没有真的用掉申请的那么多内存，这样做就是低效的。尽管时不时出现不少使用量尖峰，但在不同的时间点上，内存使用率也会跌到远低于 request 的水平。**Grafana Mimir 的运维方按那条黄色虚线（memory request）付费，但实际使用量往往低于它**。

现在，让我们深入看看 Prometheus 的引擎如何评估查询，从而理解上面描述的这种内存使用行为。

考虑这个查询：`sum by(namespace) (http_requests_total{method="GET")`。Prometheus 的引擎会把它拆成两个操作：一个是针对 metric selector `http_requests_total{method="GET"}` 的操作，另一个是针对 `sum by` 聚合操作符、消费第一个操作结果的操作。引擎先评估第一个操作：**对每个被选中的 series、每个时间步，把样本从第一个 selector 里加载进内存**。之后，它在这个中间结果上应用 `sum by` 操作符，并把最终结果返回给用户。

![一张图展示内存使用随时间的变化，标注了 memory limit、memory request 以及使用量尖峰。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1288x433%2Ff45c8911aa%2Fmqe_memory-request-and-limit-3.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

可以看到，**一次查询的峰值内存消耗，与「被选中的 series 数」乘以「被评估的时间步数」成正比**。如果它需要加载 10 个 series，它就会把这些都加载进内存。同理，如果第一个 selector 匹配到 100 万个 series，它就会一次性把它们的全部样本都加载进内存。这导致了上图那种忽高忽低的内存利用率。在一个高频使用的时间序列数据库里，用户会跑各种各样的查询，有的只取几个样本，有的要取海量样本。

![一张表格，展示按 namespace 与 pod 分组的 HTTP GET 请求数，以及按 namespace 汇总的合计。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1080x475%2Ffaab18641e%2Fmqe_sum-by-operator-2.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 初期对 Mimir 内存消耗的改进

这些年里，我们在 Mimir 中引入了多种技术，用于降低 querier 评估查询时的峰值内存消耗。例如：

- **时间拆分（time splitting）**：这个做法减少了单个 querier 需要评估的时间步数量。范围查询会被拆成多个以一天为单位的查询，由不同的 querier 独立评估，再由 [query frontend](https://grafana.com/docs/mimir/latest/references/architecture/components/query-frontend/?pg=blog&plcmt=body-txt) 拼装回来。
- **分片（sharding）**：这个做法减少了单个 querier 需要选中的 series 数量——它把查询的输入 series 拆成多个分片，每片由 querier 独立评估，再由 query frontend 合并。
- **Chunks 流式读取（chunks streaming）**：这个做法降低了 chunk 在 querier 中按需从 ingester 与 store-gateway 读出时所占的内存。

想了解更多关于时间拆分与查询分片的内容，请查看[这篇博客](https://grafana.com/blog/2022/07/20/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/?pg=faster-more-memory-efficient-performance-in-grafana-mimir-a-closer-look-at-mimir-query-engine&plcmt=in-text)。

下图把这两种"把大查询切小"的手段叠在一起，可以看到它们各自削减的是乘积里的哪一项：

```
   一个巨大的 range query： Σ  series(100万) × timeSteps(30天/15s)
                    │
      ┌─────────────┴─────────────┐
      │ ① 时间拆分 time splitting  │  切时间维 → 切成 N 个 "1 天" 子查询
      └─────────────┬─────────────┘
                    ▼
       子查询1(1天)   子查询2(1天)   …   子查询N(1天)
                    │
      ┌─────────────┴─────────────┐
      │ ② 分片 query sharding     │  切 series 维 → 每片只拿一部分 series
      └─────────────┬─────────────┘
                    ▼
   querier-1  querier-2  …  querier-M    每个只算 (series/M)×(steps/N)
                    │
                    ▼
        query-frontend 负责拼装 / 合并 / 去重
                    │
                    ▼
                最终结果
```

注意这两项技术削减的都是**乘积中的因子**，而**没有改变「必须先算完子结果再聚合」这个前提**——这正是 MQE 要动的地方。

这里还有一点我们没提到，就是 limit（限制项）：可以设置它来**拦截**那些加载太多 series 或时间范围太宽的查询。但 limit 只是最后一道防线。我们尽可能希望用户不要撞到它，因为撞到 limit 令人沮丧、往往无从下手，而且会阻止用户运行他们本来预期能跑的查询。

话虽如此，**尽管有以上所有技术，这些改进仍然没有完全解决我们看到的那些内存使用问题**。

## MQE：用流式查询换取更高效率

我们发现，要解决基于 Prometheus 引擎的 Mimir 中这种不可预测的内存消耗，最好的办法是**以流式方式处理查询、而不是一次性加载全部样本**。这就是 Mimir Query Engine 的核心前提。

引擎做到这一点的关键方式是：**不一次性把所有输入 series 加载进内存，而是只在需要时把它们逐个加载进来**。

让我们回到前面那个示例查询：`sum by(namespace) (http_requests_total{method="GET")`。MQE 会执行同样的 selector `http_requests_total{method="GET")`，但它不会一次性拿到所有结果，而是**逐个加载 series，同时用流式模型完成累加求和与分组**。

![一张图展示按 namespace 与 pod 分列的 HTTP GET 请求表，箭头指向按 namespace 汇总的结果表。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1105x574%2Facee91111c%2Fmqe_queries-by-streaming-model-2.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

MQE 执行查询的输入是**匹配一个或多个查询 selector 的 series 及其样本**。这些 series 会被送进零个或多个操作符。在上例中，在内存使用的峰值时刻，MQE **同时只持有一个输入 series 的样本加上唯一一个输出 series 的样本**——相比于 Prometheus 的 PromQL 引擎，这是一次显著的削减，尤其当 selector 选中大量 series 时。

下图对比了同样这段负载在两种引擎下的内存形态，可以看到 11:00 切换引擎后的落差：

```
  内存 ▲           PromQL 引擎（全量加载）        │  MQE（流式）
       │              ╱╲    ╱╲                   │
       │        ╱╲   ╱  ╲  ╱  ╲   ╱╲            │
       │   ╱╲  ╱  ╲ ╱    ╲╱    ╲ ╱  ╲           │      ╭────────────────
       │  ╱  ╲╱    ╲╱            ╲╱    ╲╱╲       │  ╱╲╱
       │ ╱                                  ╲     │ ╱
       └──────────────────────────────────┬──┴──────────────────────▶ 时间
                                          11:00
                                       「切换引擎」
       ← 峰值 = series 数 × 时间步数 →        ← 峰值 ≈ 1 个 series + 1 个输出 →
```

上图展示了 querier 内存消耗，以及 11:00 之后把引擎从 Prometheus 切换到 MQE 后内存消耗的显著下降。MQE 已经证明它能降低 querier 的内存波动。

![一张图对比 Prometheus 引擎与 MQE 随时间的数据用量，11:00 处标注「切换引擎」并出现明显下降。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1465x548%2F63295391e0%2Fmqe-toggle-the-engine-3.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

MQE 现在也被用在了 **Mimir 的 query-frontend** 中——这是帮助加速查询的组件。在 query-frontend 里使用 MQE 带来了与 querier 类似的改进，比如降低内存消耗与延迟。此外，MQE 的**公共子表达式消除（common subexpression elimination）**也应用到了 query-frontend 中，从而消除不必要的重复工作。不展开太多细节地说：公共子表达式消除已经在一些常见用例中生效，并正在改进以在查询分片场景下覆盖更多情况。

### 更详细的结果

除了内存消耗的明显下降，MQE 在大规模场景下表现也更好。例如，在评估包含 10 万个输入 series、`group` 有 10 个不同取值的 `sum by (group) (metric{...})` 时，相比 Prometheus 的 PromQL 引擎，**峰值内存降低 92%、运行速度快 39%**：**75 MB 对 954 MB**，**4.2 秒对 7 秒**。

除此之外，随着输入 series 数量增加，这个引擎的峰值内存占用**扩展性要好得多**。下图展示了评估 `sum by (group) (metric{...})` 时，不同输入 series 数量下的峰值内存消耗：

![一张折线图，对比 Prometheus 引擎与 Mimir Query Engine 在不同 series 数量下的内存使用，Prometheus 用得多。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1159x745%2Fd6e85f6888%2Fmqe_number-of-series-selected-chart-2.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

需要强调的是，**MQE 与所有稳定的 PromQL 功能 100% 兼容**。这意味着我们仍然可以用 Mimir Query Engine 运行全部已有的查询、dashboard 和 alert，同时享受更快的执行速度和更好的内存利用率。

### 测试正确性

一个好的查询引擎最重要的性质是**正确性**——也就是它产生的结果准确且完整的能力。毕竟，如果一个查询引擎更快、更省内存却给出错误结果，那又有什么意义？

在构建 MQE 的过程中，我们**把现有的查询引擎（PromQL 引擎）作为正确性的参照**。我们清楚，任何发给 MQE 的查询，其结果都必须与 Prometheus 引擎的输出一致。

我们以两种方式测试正确性。第一种，用不同的单元测试把同一个查询分别跑在两个引擎上，确保结果一致。Prometheus 提供了 [PromQL 测试脚本语言](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/)，这是一个非常有用的工具，可以精确地搭建不同的时间序列与样本，帮我们精准地测试查询引擎的正确性。

第二种，我们在 Grafana Cloud 的 staging 环境中用 [Mimir query-tee](https://grafana.com/docs/mimir/latest/references/architecture/components/query-tee/?pg=blog&plcmt=body-txt) 跑了一条**并行查询路径**，对真实的、线上流量中的查询结果做对比。这帮助我们捕获那些仅靠单元测试可能遗漏的正确性问题与边界情况。

![一张流程图，顶层是 "query-tee"，连到两个 "query-frontend" 方框，各自再连到 "querier"。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F763x612%2F0d6ad320c4%2Fmqe_query-tee-diagram.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

上图展示这条并行查询路径如何工作。同一个查询到达 query-tee 后，被扇出（fan out）到一条 Prometheus 读路径与一条 MQE 读路径。每个 query-frontend 会把请求继续向下转发，并把各自的结果返回给 query-tee，由 query-tee 做比对，把两个引擎之间的差异告警出来。

```
                    同一个查询（线上真实流量）
                              │
                              ▼
                    ┌──────────────────┐
                    │    query-tee     │   影子流量分流器
                    └───┬──────────┬───┘
            50% 同时发到 │          │ 同时发到 50%
                        ▼          ▼
              ┌──────────────┐  ┌──────────────┐
              │query-frontend│  │query-frontend│
              │  (PromQL)    │  │    (MQE)     │
              └──────┬───────┘  └──────┬───────┘
                     ▼                 ▼
              ┌──────────────┐  ┌──────────────┐
              │  querier     │  │  querier     │
              │ PromQL 引擎  │  │  MQE 引擎    │
              └──────┬───────┘  └──────┬───────┘
                     │ 结果 A          │ 结果 B
                     └────────┬────────┘
                              ▼
                    ┌──────────────────┐
                    │  逐条比对 A vs B  │
                    │  不一致 → 告警    │
                    └──────────────────┘
```

**关键点在于：用户看到的仍然是主路径的返回，MQE 那条路径只做影子比对**——所以即使新引擎有问题，也不会影响线上用户的实际查询结果。

## 了解更多

如上所述，Mimir Query Engine 现在已经可用，并自 Grafana Mimir 2.17 起成为默认引擎。想了解更多，请查看我们的[技术文档](https://grafana.com/docs/mimir/latest/references/architecture/query-engine/?pg=blog&plcmt=body-txt)以及 [GrafanaCON 2025 的这场演讲](https://grafana.com/go/grafanacon/2025/mimir-query-engine/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

> 💡 **译注**：**「峰值内存 ∝ series 数 × 时间步数」这个公式是全文的主线，值得牢牢记在心里**，因为它是理解整个 PromQL 引擎内存模型的钥匙。**为什么是这个乘积**？因为 PromQL 的求值是**「向量化」**的：它把一个时间步上所有 series 的样本当作一个向量，一次性处理；要算完整个 range query，就得**把所有 series 在所有时间步上的样本都准备好**，于是内存需求就是两者的乘积。**这个模型有个隐含假设：「结果需要先完整算出来，再交给下一个操作符」**——也就是**每一步操作都物化（materialize）中间结果**。**问题在于，对于 `sum by(namespace) (...)` 这样的聚合，物化整个中间结果完全是浪费**：你最终只要 N 个 namespace 的 N 条时间序列，却要先把 100 万个 series × 30 天 × 每个时间步的样本全部摊在内存里。**这就是文中所说的"峰值与乘积成正比"的代价来源**。**而 MQE 的洞察正是针对这个浪费**：**聚合操作在数学上是「可折叠的」**——`sum` 满足结合律，所以**你不需要先拿到全部输入再求和，你可以边读边加**。**只要保持一个"运行中的累加器"，逐个 series 吃进来、加完就丢，峰值内存就只与「series 数」无关，而与「累加器大小（即输出 series 数）」有关**。**这个思路在数据库领域叫「流水线化执行」（pipelined execution）或「火山模型」（Volcano/iterator model），是执行引擎的经典设计**——**它的对立面是「物化执行」（materialization），即每个操作符先把完整结果写出来再交给下一个**。**现代分析型数据库（DuckDB、ClickHouse 等）几乎都是流水线化的**，**而 Prometheus 的引擎在设计之初更偏向物化，因为它面对的查询规模原本没这么大**。**所以 MQE 本质上是「把数据库执行引擎的经典优化搬到 TSDB 上」**——这也解释了为什么它能同时做到"更快"和"更省内存"（少做工作自然两头都受益），**而不是通常那种"用内存换速度"的取舍**。

> 💡 **译注**：**"运维方按 memory request 付费，实际使用量往往低于它"这句话，是这篇文章真正的商业动机，也是理解为什么会有 MQE 的关键**。这句话背后是 Kubernetes 的资源管理机制：**`requests` 决定调度（这个 pod 需要多少资源才能被放到某个节点上）**，**`limits` 决定上限（超过就被 OOM kill 或限流）**。**问题在于，`requests` 一旦设高了，那些资源就被"预留"了——即使 pod 根本用不到，它们也不能被别的 pod 使用**（因为调度器认为它们已经被占用）。**所以对 Mimir 运维方来说，这是一笔实打实的浪费**：**你为了让"偶尔出现的峰值"不被 OOM kill，必须按峰值设 request；但峰值只在一天中的少数时刻出现，其余时间你付了钱却没用到**。**这个现象在云原生领域有个专门的词：资源利用率低（low utilization），而它导致的就是成本虚高**。**文中给出的数字很有说服力**：上图里那条黄色虚线（request）与实际曲线之间的巨大空隙，**就是"付了但没用"的部分**。**这引出一个重要的产品判断：为什么 Grafana 要花大力气做 MQE，而不是简单地"让用户多买点内存"**？因为**Mimir 是他们的托管服务（Grafana Cloud）的核心组件**——**内存成本直接就是他们的边际成本**，**降低 92% 的峰值内存意味着同样的硬件能服务更多租户，或者在同样租户量下少买一大批机器**。**而从用户视角看，这件事的价值还更直接**：**内存波动小的引擎意味着「你不需要为极端查询预留大量内存」**，也就是**在同样资源下能跑更多并发查询、更少出现"某个大查询把 querier 打挂，导致其他人的查询也超时"的连锁故障**。**注意后者——这是多租户系统里最恶劣的故障模式之一："噪音邻居"（noisy neighbor）**。**MQE 减少的不只是成本，还有这种跨租户的相互干扰**。

> 💡 **译注**：**"limit 是最后一道防线，我们尽可能不想让用户撞到它"这段话，讲的是一个所有平台都会遇到的困境：保护机制与可用性的矛盾**。**从平台方视角**，设一个 `max_series_per_query` 之类的限制是**最省事**的做法——**超了就拒绝**，集群安全了。**但从用户视角，这个体验极差**：**（1）报错信息往往没说清"为什么"**（只说超限，不说你的查询为什么选了这么多 series）；**（2）无从下手**——用户可能并不知道该加 `method` 还是加 `namespace` 来缩小范围；**（3）最坏的后果是"查询根本跑不了"**，而这个查询可能是某个关键 dashboard 的一部分，**于是整个 dashboard 挂了，而用户不知道为什么昨天还好今天就不行**（可能是某天 series 数量刚好越过了阈值）。**文中用了一个很精准的说法："often non-actionable"——限制项给出的报错，用户往往无法据此采取行动。** **这就是为什么 MQE 的意义不只是"性能优化"，而是"减少了对限制项的依赖"**：**当引擎的内存需求不再随 series 数线性膨胀时，你就能把 limit 设得更宽松，甚至在某些场景下不再需要它**。**这是一种更好的产品形态：不是"拦住你做不了的事"，而是"让你做得了原本做不了的事"**。**这个道理可以推广到很多地方**：**限流、配额、超时这些保护机制，本质上都是"因为系统扛不住，所以不让你用"**；**真正的改进方向应该是"让系统扛得住"，而不是"把拒绝做得更礼貌"**。**当然，保护机制永远需要保留作为兜底（不可能让系统面对任意查询都不崩）**，**但它的定位应该是"防止恶意/极端情况"，而不是"日常就拦正常用户"**。

> 💡 **译注**：**"100% 兼容所有稳定的 PromQL 功能"这句话的分量，被严重低估了，它是 MQE 能成为默认引擎的前提**。**想象一下如果不兼容会怎样**：**Mimir 里存着成千上万个 dashboard、成千上万条 alert rule、以及无数写在代码里的查询**——它们都是按 PromQL 的语义写的。**换引擎如果改了语义，哪怕只在某个边缘函数上差一点点，后果就是"告警不再触发"或"告警误触发"**，而**这类问题极难在迁移时被发现**——因为它不会报错，只会静默地给出不同的数。**所以查询引擎的替换，本质上是一次"语义兼容性证明"，而不是一次"性能优化"**。**注意 PromQL 的兼容性为什么这么难保证**：**（1）PromQL 有大量语义微妙的函数**（`rate()` 如何处理 counter reset、`increase()` 的外推、`histogram_quantile()` 的插值方式、lookback delta 的边界……），**每一个都可能有历史遗留的、文档里写不清楚的实际行为**；**（2）浮点运算的顺序会影响结果**（文中提到 4.2 秒 vs 7 秒，但没说"结果完全相同"——**流式累加与批量求和的浮点舍入顺序不同，理论上结果会有极小的差异**，所以"兼容"在实践中往往指"在容差内一致"）；**（3）PromQL 的语义本身在演进**，**你不是在追一个静止的目标**。**这解释了文中那套"双路验证"的设计为什么重要，而且为什么两路都要做**：**单测（用 PromQL 测试脚本语言）能覆盖"你想到的边界情况"，但它无法覆盖"你想不到的"**；**query-tee 的影子流量能覆盖"真实用户的真实查询"，因为真实流量的分布往往超出测试作者的全部想象**。**两者是互补的，缺一不可**——**这几乎是所有"重写核心组件"项目的标准验收手段**：**既有精确的、可复现的用例，也有大规模的真实流量对比**。**顺带一提，query-tee 这种"把同一请求扇出到新旧两套、比对结果"的手法，在可观测性平台自身就是常见工具（比如 Prometheus/Mimir 的 query-tee 就是为此而生的）**，**所以这里其实是"用可观测性工具来验证可观测性系统自己的改造"**——一种很漂亮的自我应用。

> 💡 **译注**：**最后那段"公共子表达式消除（common subexpression elimination）"虽然只是一句带过，但它是 MQE 架构价值的另一个佐证，值得点一下**。**什么是公共子表达式消除**？**如果同一个查询里有两个地方计算了完全相同的子表达式，那这个子表达式只应该算一次**。**举个常见例子**：`sum(rate(http_requests_total[5m])) by (ns) / sum(rate(http_requests_total[5m]))`——**这里 `rate(http_requests_total[5m]))` 出现了两次，算一遍就够了**。**在传统的 PromQL 引擎里，这几乎不可能优化**，因为**引擎是"逐个操作物化结果"的**，**它在算第二个 `rate()` 的时候，早就不知道第一个算出来的东西还在不在、能不能重用了**。**而 MQE 的架构天生适合做这件事**：**它把查询表示成一个"操作符图"，数据流式地经过各个节点**，**那么"识别出两个节点的输入相同"这件事就变得静态可分析、可优化**——**你可以在执行前重写这张图，把重复的子树合并成一个**。**这揭示了一个更普遍的道理：架构决定了优化空间的上限**。**物化执行（Prometheus 的引擎）能做的优化很有限，因为它的执行模型里没有"表达查询结构"这个东西**；**而流水线/图式执行（MQE）把查询结构显式化了，于是"改写查询"这类高级优化才有立足之地**。**这也暗示 MQE 后续的优化路线可能远不止于此**——**一旦有了可分析的算子图，谓词下推、常量折叠、算子融合这些都是顺理成章的事**。**所以这篇文章表面上讲的是"内存优化"，实际上是在讲 Mimir 的查询引擎从"一个专用的 PromQL 解释器"进化成了"一个可优化的通用执行引擎"**——**后者才是 Mimir 3.0 把它作为基础功能的原因**。

---

## 总结

**关键结论**

- 如果它需要加载 10 个 series，它就会把这些都加载进内存
- 同理，如果第一个 selector 匹配到 100 万个 series，它就会一次性把它们的全部样本都加载进内存
- 需要强调的是，MQE 与所有稳定的 PromQL 功能 100% 兼容

**行文脉络**

- Mimir 的内存消耗与 PromQL 引擎：概览
- 初期对 Mimir 内存消耗的改进
- MQE：用流式查询换取更高效率
- 了解更多

*（本段由正文结构与核心要点自动整理。）*
