# Grafana Labs 如何让 OpenTelemetry Collector 的尾部采样支持水平扩展

> 原文标题：How Grafana Labs enables horizontally scalable tail sampling in the OpenTelemetry Collector
> 原文链接：https://grafana.com/blog/how-grafana-labs-enables-horizontally-scalable-tail-sampling-in-the-opentelemetry-collector/
> 发布日期：2020-06-19

---

## 核心要点

- 原生 tail sampling processor 只在单实例内聚合，Collector 一旦水平扩容，同一条 trace 的 span 会被打散到多个实例，每个实例只能对残缺 trace 做决策，导致部分 span 被错误丢弃或错误保留。
- Grafana Labs 的解法是新增 aggregate processor，在 tail sampling 之前按 traceID 把 span 转发到同一个 Collector 实例，让决策基于完整 trace。
- 选 peer 用两级哈希：先对 traceID 做 FNV hash（防止客户端 traceID 没用满 128 位键空间），再做 jumphash（扩容时只重分布约 1/N 的 trace）。
- peer 发现靠 DNS，原文说这套机制很容易扩展成 etcd、Consul 等插件。
- 内部实测吞吐约每秒 14k span、平均每条 trace 约 60 个 span，运行正常。
- 附带收益是写入量被钉住：流量尖峰时采样后的 trace 数量几乎不变，后端存储不会被冲垮。

## 导读

分布式追踪要存全量数据太贵，所以要做采样；但头部采样按概率在请求开始时决定，天然会漏掉最该看的那些慢请求和报错请求。尾部采样把决策推迟到整条 trace 收齐之后，问题随之变成「怎么在多个 Collector 实例之间把同一条 trace 凑齐」。这篇文章给出了 Grafana Labs 的工程答案：在 pipeline 里插一个 aggregate processor，用 FNV + jumphash 把 span 路由到归属实例，再用 DNS 做 peer 发现。读完你会明白为什么简单取模不行、为什么必须先 FNV 再 jumphash，以及这套方案在什么样的规模上被验证过。

---

追踪（tracing）是给分布式应用做性能分析时被广泛采用的方案。它让开发者能查看服务调用图、在细粒度上跟踪服务延迟，也是值班工程师在故障期间下钻排查问题服务时的顺手工具。市面上的开源分布式追踪框架不少，包括 [Jaeger](https://github.com/jaegertracing/jaeger)、[Zipkin](https://zipkin.io/) 和 [OpenTelemetry](https://opentelemetry.io/)。这些项目既提供给客户端应用做埋点的库，也提供处理、存储和查询追踪数据的组件。

在 Grafana Labs，我们[大量使用 Jaeger](/blog/2019/09/09/how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/?pg=how-grafana-labs-enables-horizontally-scalable-tail-sampling-in-the-opentelemetry-collector&plcmt=in-text) 和 OpenTelemetry 来跟踪生产环境里包括 Cortex、Metrictank 和 Loki 在内的多个项目的性能。

## 采样：应对大数据量

健康应用里绝大多数 trace 几乎一模一样，因此把应用产生的所有 trace 都存下来往往既多余又抬高运维成本。采样是把数据量压下来、只存有代表性 trace 的好办法；在多数实现里，采样决策是提前做出并且随机的（概率采样）。但这种常被称为*头部采样*（head-based sampling）的方式，会漏掉我们真正关心的重要 trace——比如带错误的、或者高延迟的——它们恰恰因为足够罕见（但愿如此）而永远抽不到。

为了解决这个问题，OpenTelemetry 团队在 Collector 组件里实现了一个做*尾部采样*（tail-based sampling）的 processor。在这种采样方式下，采样决策不必提前做出，而是基于对完整 trace 求值的条件——这些 trace 在 Collector 层的内存里被聚合起来。条件例如：

- http.status\_code > 201
- error = true
- service = "cortex-gateway" && duration > 10s

这为「采样出有代表性的 trace」带来了急需的灵活性，因为它让我们可以在应用处理完成之后，利用完整的 trace 数据做判断。可以按集群的流量情况和期望的 trace 存储容量，把头部采样与尾部采样组合使用。

## 问题

OpenTelemetry Collector 在水平扩容后无法做尾部采样。当部署了多个 Collector 实例时，属于同一条 trace 的 span 可能落到不同的 Collector 上。由于这些实例彼此无法通信，每个实例只能对到达自己这里的那部分 trace——也就是 span 的一个子集——做尾部采样决策。这会产生意料之外的结果：一条满足采样条件的 trace，最终只有一部分 span 被存进后端。

## 解决方案

为了让尾部采样 processor 具备水平扩展能力，我们设计了一个新的 processor，称为 *aggregate processor*。它的做法是在 Collector 之间转发 span，使同一 traceID 的所有 span 最终都落到同一个 Collector 上，从而解决问题。这样每个 Collector 实例都能对整条 trace 做采样决策，不会再有残缺 trace 被刷到后端。

aggregate processor 的工作方式是：通过 DNS 发现 Collector 的 peer 实例（这个机制很容易扩展，加上 etcd、Consul 等插件即可），然后依据 traceID 把 span 转发给 peer。为了确定某个 span 该转发给哪个 peer，每个 Collector 实例会先对 traceID 做一次 *fnv* hash，再做一次 [jumphash](https://github.com/dgryski/go-jump/blob/master/jump.go)。这解决了两个问题：

- FNV hash 用于防范客户端应用的错误埋点——这类埋点在生成 traceID 时没有用满 128 位的键空间。
- Jumphash 保证在 Collector 数量伸缩时，traceID 的重新分布被降到最低。在简单的取模哈希下，Collector 发生变动（churn）期间大量 span 会变成「孤儿」，因为每个 Collector 都会重新划分整个键空间；而用 jumphash，最多只有 1/N 的 trace 会被重新分配，N 是实例数量。

把 aggregate processor 放在处理 pipeline 中 tail sampling processor 之前，就能确保单条 trace 的所有 span 都被转发到同一个 Collector 实例。一旦一条 trace 能在内存里拼装完整，就可以应用上面讨论的那些条件来做采样决策。

下图示意这条处理链路：

{{< figure src="/images/posts/grafana/440-how-grafana-labs-enables-horizontally-scalable-tail-sampling-in-the-opentelemetry-collector/01-aggregate-route.svg" caption="aggregate processor 位于 tail sampling processor 之前：先按 traceID 把 span 路由到归属实例，凑齐整条 trace 后才做采样决策，只有命中的 trace 才落盘。" >}}

这两种 hash 的分工值得展开一层，因为它们回答的是两个不同层面的不确定性问题：

{{< figure src="/images/posts/grafana/440-how-grafana-labs-enables-horizontally-scalable-tail-sampling-in-the-opentelemetry-collector/02-modulo-vs-jumphash.svg" caption="取模哈希在扩容时会把几乎整个键空间重新划分，jumphash 只重新分配约 1/N 的 trace，把 collector churn 造成的孤儿 span 控制在可接受范围。" >}}

> 💡 **译注**：为什么要先 FNV 再 jumphash，而不是直接对 traceID 做 jumphash？因为 jumphash 假定输入在桶之间大致均匀分布，而很多 SDK 生成的 traceID 高位熵不足（比如只用时间戳或自增计数器填充），直接拿去做跳跃哈希会让某些实例分到远超平均的 span，聚合节点变成热点。FNV 那一步的作用是先把质量不佳的输入「打散」成均匀的 64 位值，再交给 jumphash 决定归属——hash 在这里不是为了抗碰撞，而是为了把分布拉平。另外，jumphash 的「只迁移 1/N」这一性质依赖所有实例对节点列表看到同一个视图；DNS 记录更新有传播延迟，扩容窗口里短暂的不一致会让少量 trace 被分到两个实例，这是这套设计固有的代价，而不是 bug。

## 结果

我们已经在内部基础设施上使用带 aggregate 与 tail sampling processor 的 Collector。目前每秒摄入约 14k 个 span、平均每条 trace 约 60 个 span，运行正常。当时我们从内部 OpenTelemetry Collector 的部署里重点看了两类指标：

1. 在 thrift endpoint 上从应用收到的 span。
2. 在 peer 之间转发、并在 OpenCensus endpoint 上收到的 span。

运行可水平扩展的尾部采样 processor 还有一个好处：当流入流量出现尖峰时，存储后端不会被压垮，因为被采样的 trace 数量几乎保持恒定。实际观感就是：即使流量出现尖峰，我们采样到的 trace 依然很少且平稳。

> 💡 **译注**：这条性质是尾部采样相对头部采样在容量规划上的真正优势。头部采样按固定比例放行，上游 QPS 翻十倍，写入后端就跟着翻十倍；尾部采样放行的是「满足条件的那部分」，而条件（错误、慢请求）在尖峰时通常不会同比增长，于是写入量被钉在原地，后端只需按稳态容量规划。反过来说，如果尖峰本身就是因为大量报错引起的，采样条件会同时命中更多 trace，这个「恒定」假设就会失效——容量上仍要留余量。

## 来试试

aggregate processor 在我们的 [GitHub 仓库](https://github.com/grafana/opentelemetry-collector/tree/scale-tail-sampling)里可用。基于该分支构建的 Docker 镜像也可以在[这里](https://hub.docker.com/layers/annanay25/otelcol-tail-sampling/e7a518e/images/sha256-6f541bd6b79daab07a3813926cd68dd566ee8e0397bb0bf01fb5ffe97c08a3c5)拿到。欢迎试用，并告诉我们你的想法。

---

## 总结

- **问题的本质是「决策需要完整输入，而数据被分区打散了」**：尾部采样要求先看到整条 trace，水平扩容却按 RPC 而不是按 trace 分布 span，两者天然冲突。aggregate processor 的做法是在采样之前，按 traceID 重新做一次分区。
- **两级哈希各管一件事**：FNV 解决输入分布不均（埋点质量差），jumphash 解决节点变动时的迁移范围。少任何一步，方案都会在扩容或热点上出问题。
- **适用边界**：这套做法要求 Collector 之间能互相转发 span，多一跳网络开销，且每个实例的内存要能容纳「归属自己」的那部分 trace 直到超时刷出；集群规模越大、trace 越长，内存压力越明显。
- **peer 发现是薄弱环节**：DNS 简单但不保证强一致，扩容/缩容窗口里会遇到节点视图不一致，需要接受少量 trace 被分裂，或额外做一致性协调。
- **采样策略要跟着流量形态设计**：写入量恒定这个收益，前提是采样条件（错误率、慢请求比例）本身不与流量同比例增长。
