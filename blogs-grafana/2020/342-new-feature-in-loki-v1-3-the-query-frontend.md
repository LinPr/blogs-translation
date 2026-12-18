# Loki v1.3 新特性：Query Frontend

> 原文标题：New Feature in Loki v1.3: the Query Frontend
> 原文链接：https://grafana.com/blog/new-feature-in-loki-v1-3-the-query-frontend/
> 发布日期：2020-02-06

---

## 核心要点

- `query frontend` 是 Loki v1.3.0 引入的一个**可插拔**组件：它既不产新 API 也不改旧 API，而是自己既当服务端又当客户端——对外暴露 Loki API，对内又调用同一个 Loki API，所以「加不加它」对调用方完全透明。
- 首要作用是**按时间并行化**：把一次 24 小时的查询拆成 24 个 1 小时子查询并发下发，再由 frontend 合并结果，加速比与拆分因子成正比。
- 第二个作用是**按租户隔离的抗 DoS 能力**：内部为每个 tenant 维护独立队列并公平调度，某个租户发太多查询只会压满自己的队列，不会拖累别人。
- 与下游 querier 之间采用**拉模型（pull）而非推模型**，并顺带实现了自动重试与 metric 查询的 step 对齐。
- v1.3 之后的两项规划：**结果缓存**（复用整个查询结果，难点在于只把「差量」下发给 querier）与 **query sharding**（把 `average` 改写成可并行的 `sum`/`count`）。

## 导读

这篇回答的是「Loki 已经能查日志了，为什么还要在中间塞一个新组件」。结论是 query frontend 买的不是新功能，而是两个非功能属性：延迟和公平性——它把一次大查询拆成时间片并发跑，再按租户排队，让单个租户的高压只伤到自己。读完你会理解这个组件为什么能做成「落地即用、不加也行」，以及并行化和结果缓存之间那层不太显然的矛盾：拆得越细，合并和差量计算的成本就越高。

---

最近 [Loki v1.3.0 发布了](https://grafana.com/blog/2020/01/22/loki-1.3.0-released/?pg=new-feature-in-loki-v1-3-the-query-frontend&plcmt=in-text)。这次改动很多，但我想专门讲讲其中一个：*query frontend*。这个 Loki 架构里的新组件是一个 drop-in 式的新增——什么意思呢？Loki 有没有它都能跑。

事实上，query frontend 既生产 Loki API 又消费 Loki API，也就是说对调用方而言没有任何区别。如果把这层关系写成代码，我们会说：frontend 接收一个 Loki API 作为参数，返回另一个实现了同一套 API 的东西。

既然行为已经实现过了，为什么还要多一个组件？要回答这个问题，得先看看 query frontend 缓解的几个问题。

## 并行化

Loki 主要处理几类查询，从过滤类查询（例如*把应用 X 的日志取出来、筛出匹配 Y 的日志行*）到指标类查询（例如*算一下我服务里 400 状态码在过去一小时的速率*）。

最终，两类查询都需要翻检可能非常大量的日志数据并做过滤等等。幸运的是，这些操作很容易按时间并行化。这就是 frontend 的职责之一：把进来的请求拆成更小的时间范围，并行执行，再重新合并。

拆分查询能带来与拆分因子成正比的加速。如果我们要查 24 小时内 X 出现次数的计数，frontend 可以把它转换成 24 个一小时区间内出现次数之和。每个更小的查询被发往下游 Loki API，再由 frontend 合并。当你面对高吞吐的日志流时，这是一个无价的工具。

> 💡 **译注**：为什么按时间拆分对 Loki 特别有效，而对 Prometheus 那类预聚合指标效果一般？因为 Loki 的存储层（chunk + 对象存储上的索引）天生按时间分片组织，一个 24 小时的查询本来就要扫 24 个小时的 chunk，拆开只是把串行的扫描变成并行的扫描，边际成本几乎为零。但也正因为如此，拆分的收益有明显的天花板：子查询数量受 querier 并发度限制，而且拆得越细、单个子查询的固定开销（HTTP 往返、索引查找、结果序列化）占比越高。这也解释了后面「结果缓存」的难点——既然拆分是并行的，缓存就必须能命中「部分时间范围」并把缺失的那段作为差量下发。

## 调度与拒绝服务

除了性能，新的 query frontend 还通过**按租户的查询调度**提供了对拒绝服务攻击的防护。Loki 从底层设计上就是多租户的。租户可以是公司、公司内的团队，或者你的使用场景决定的任何划分方式。frontend 清楚这一点，并在内部用一组按租户划分的队列来组织进来的查询。它公平地从这些队列里取查询，分发给下游 Loki API——在我们的场景里就是 querier 组件。

设想有个不守规矩的租户发了太多查询：其他租户的查询依旧能不受阻碍地继续，因为这个问题租户只是压满了自己的队列，压不到别人的。这套机制对我们很有效，保证了在负载之下，租户请求被公平地分配给下游 querier。

下图是 query frontend 在读写路径上的位置：

![Query frontend 夹在客户端与 querier 之间：入向查询按租户进队、按时间切片后并发下发，querier 拉取任务并返回部分结果，frontend 负责合并。](/images/posts/grafana/342-new-feature-in-loki-v1-3-the-query-frontend/01-query-frontend.svg)

## 接下来

为了简洁，我不细讲 frontend 实现的一些较小功能，比如自动重试、metric 查询的 step 对齐，以及它与下游 querier 之间用的是拉（而不是推）模型。

接下来 Loki frontend 的方向是：

- **结果缓存**：Loki 已经在用多级缓存，结果缓存是下一个要加的东西。这很大程度上受 [Cortex 同名特性](https://github.com/cortexproject/cortex/blob/master/docs/configuration/config-file-reference.md#queryrange_config)启发，但它要让我们能计算并存储整个查询结果，以便复用而不必重算。听起来简单，但魔鬼在细节里。这里最大的挑战是能够合并部分结果，然后只把差量作为一个更小的工作单元下发给下游 querier。Cyril Tovena 和我一直在讨论这件事，实现还处在早期阶段。
- **Query sharding**：这是一种把进来的查询映射成等价但更可并行的形式的技术。一个简单的例子是*平均值*。与其在一个地方算平均值、需要遍历那里的全部数据，我们可以把这个查询变成 *sum/count*，它与*平均值*等价，却能被高度并行化。

## 上手

一定要看看我们整理的 [readme](https://grafana.com/docs/loki/latest/configuration/query-frontend?pg=new-feature-in-loki-v1-3-the-query-frontend&plcmt=in-text)，里面有怎么上手，自己试一下 query frontend，然后告诉我们你的想法。

---

## 总结

- **它是透明代理，不是新 API**：query frontend 消费 Loki API 又暴露 Loki API，所以接入时客户端和 Grafana 数据源配置都不用动，回滚也只是把它摘掉。
- **并行化收益有天花板**：按时间切片能让 24 小时查询变成 24 个并发子查询，但子查询数量受 querier 并发度约束，切片越细、单片的固定开销占比越高。
- **租户队列是抗 DoS 的真正机制**：单个租户打满自己的队列不会波及他人，这是「公平调度」而非「限流」——它不拒绝请求，只是不让某一家独占下游。
- **拉模型决定了扩缩容方式**：frontend 与 querier 之间是 pull，意味着 querier 可以独立增减而不需要 frontend 知道具体实例，代价是多一次队列中转的延迟。
- **结果缓存与查询拆分是一对矛盾**：缓存要复用整段结果，就必须能只把缺失的时间段作为差量下发给 querier，这也是当时实现卡住的地方。
- 一句话：query frontend 把 Loki 的查询从「一个请求扫一遍数据」变成「一张可调度、可合并的任务图」。
