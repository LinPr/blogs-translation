# Grafana Labs 如何用 Prometheus 与 Envoy 大规模运行 Jaeger

> 原文标题：How Grafana Labs Is Running Jaeger at Scale with Prometheus and Envoy
> 原文链接：https://grafana.com/blog/how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/
> 发布日期：2019-09-10

---

## 核心要点

- 在 Grafana Cloud 的数百 QPS 并发查询压力下，引入 Jaeger 分布式追踪后查询性能最多提升 10 倍——此前只能靠不断加指标、凭猜测验证假设。
- 关键做法是用 Prometheus 的 RED 仪表盘先定位「哪个服务、哪个环境慢」，再带着 `namespace` + `cluster` 标签跳到 Jaeger 查具体 trace，而不是直接在 Jaeger UI 里翻。
- 部署形态与多数团队不同：7+ 个集群各放 2 个 agent，全部发送到一个中央 Jaeger collector 池。
- 早期用 TChannel 时 agent 与 collector 是长连接、无法负载均衡，某个集群发送量一大就会把少数 collector 压垮并丢 span；换成 gRPC 加 Envoy 做负载均衡后解决。
- 排查丢数据问题期间自建了 Jaeger mixin（recording rules + dashboard + 告警），后来捐给了社区。
- 请求量从「几十 rps」涨到「几百 rps」后，采样率从 100% 降到 1/4；下一步关注 Prometheus exemplar 与可水平扩展的 tail-based sampling。

## 导读

这是一篇把「追踪系统怎么用起来」讲透的实战记录，而不是 Jaeger 的入门介绍。它回答两个问题：一是在你并不知道自己要找什么的时候，怎么让 Jaeger 真正可用；二是当 agent 到 collector 这一段扛不住时，故障会长什么样、怎么修。作者的答案是「指标先行」——用 RED 仪表盘把范围缩到某个环境某个服务，再用 trace 标签下钻；以及「用 Envoy 解耦连接」，把长连接改成可负载均衡的短连接语义。读完你能拿到一套可复用的排查流程、一个具体的 Jaeger 部署拓扑，以及关于采样率随规模下调的取舍判断。

---

在 Grafana Labs，我们一直在优化 [Grafana Cloud 托管指标平台](https://grafana.com/cloud?pg=how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy&plcmt=in-text)的查询耗时，这个平台包含我们那套兼容 Graphite 的 [Metrictank 指标服务](https://github.com/grafana/metrictank)，以及 [Cortex](https://github.com/cortexproject/cortex)——一个多租户、可水平扩展的 Prometheus-as-a-Service 开源项目。

我参与 Cortex 的开发，也帮着在生产环境运行它。但随着规模上来——我们经常要处理每秒数百个并发查询——我们注意到查询性能很差。于是每次发布我们都加一些新指标来验证猜想，很多时候是瞎打，结果做了大量实验之后假设还是被推翻了。

之后我们决定转向 [Jaeger](https://github.com/jaegertracing/jaeger)，一个 CNCF 的分布式追踪项目。情况立刻好转，[查询性能提升](https://medium.com/jaegertracing/grafana-labs-teams-observed-query-performance-improvements-up-to-10x-with-jaeger-cec84b0e3609)最多达到 10 倍。本文会深入讲我们如何部署和使用 Jaeger 以获得最大收益。

## 把几根柱子并起来！

可观测性的「三大支柱」是 metrics、logs、traces。这一节讲的是把其中的 metrics 与 traces 真正接起来用，而不是各看各的。

Jaeger 往往会把大量数据一股脑倒给你，而你并不确切知道自己在找什么。举个例子：如果只有一个环境里的查询慢，Jaeger UI 其实没法告诉你到底是哪个环境里的哪些 tag 慢。

我们用 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy&plcmt=in-text) 来实现对具体 trace 的下钻。我们有 [RED 仪表盘](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy&plcmt=in-text)，能高亮出哪些服务慢；一旦看到尖刺，就能判断它发生在哪个环境。接着我们到 Jaeger UI，在特定的时间范围和环境下（对我们来说由 namespace + cluster 标识）挑出对应的 trace，进一步查是哪些函数耗时过长、是不是调用次数太多、能不能合并成批量调用等等。改完上线之后，我们还能回过头用 Jaeger 和 Prometheus 验证效果。

下图把这条「先看指标、再下钻 trace」的路径画出来：

![Jaeger 单独使用时噪音很大，必须先由 Prometheus 的 RED 指标把范围收敛到具体服务与环境，再由 namespace + cluster 标签在 Jaeger 里精准筛出对应 trace。](/images/posts/grafana/258-how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/02-drilldown.svg)

为了做到这一点，我们把 namespace 和 cluster 这两个 tag 加到环境变量里。我们甚至[公开了用来添加这些 tag 的 jsonnet](https://github.com/grafana/jsonnet-libs/blob/918277932b7e058481e4f227ca4f0e5237d1c2db/ksonnet-util/jaeger.libsonnet#L16)：

```
querier_container+::
  $.jaeger_mixin,
```

如果你在用 [jaeger-operator](https://github.com/jaegertracing/jaeger-operator/)，下个版本你也能拿到同样的能力 ;)

这样我们只需一行就能挂上正确的 tag；再配合告警里拿到的 Prometheus label，就能直接跳到对应的 trace。

在我们当时的规模下，99 分位表现很好，但个别用户偶尔会遇到慢查询，而这些 trace 很难找。为了抓住它们，我们开始在日志里打印 trace id，然后定期生成「最慢查询」的表格，这样就可以从表里直接跳到 Jaeger 中最慢的那些查询。

> 💡 **译注**：为什么要费劲打印 trace id、做「最慢查询」表格？因为尾部延迟天然是稀疏的：99 分位好看并不代表没有人在受苦，而慢请求散落在几百 QPS 里，靠人眼在 Jaeger UI 里翻几乎不可能命中。先按「耗时最长的查询」做一次离线排行榜，等于把「大海捞针」变成「按名单点名」——这是一个成本极低但常被忽略的技巧。注意它依赖日志与 trace 的关联，所以 Map/Log/Trace 三者必须共享同一个 trace id。

## 我们如何扩展 Jaeger

我们运行 Jaeger 的方式和多数组织略有不同。我们有一个中央 Jaeger 集群收集所有 span，而在 7 个以上集群里各放 2 个 agent 发送给中央 collector。

下图示意这个拓扑：

![7+ 个业务集群各跑 2 个 agent，统一发往中央 Jaeger 集群；是否丢 span 取决于 agent 到 collector 之间能否负载均衡，而不是 collector 的绝对数量。](/images/posts/grafana/258-how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/01-topology.svg)

刚上 Jaeger 时，Agent 与 Collector 之间默认用 TChannel 通信，这种方式无法对流量做负载均衡。每个 agent 与单个 collector 维持一条长连接，把所有 span 都发给它。这意味着如果某个集群发送的 span 太多，agent 只会连上少几个 collector 并把它们压垮，造成 span 被丢弃。加更多 collector 也没用，因为已经过载的 agent 根本不会去连新的 collector。

我们通过采用 Jaeger 新的 gRPC 改动，并配合 [Envoy](https://github.com/envoyproxy/envoy)（另一个 CNCF 项目）做负载均衡，解决了这些问题。

## 我们如何监控 Jaeger

搭起 Jaeger 并开始运行后，我们想知道它是否正常工作。在原来的负载不均衡问题下，高负载时我们实际上在丢数据（span）。我们想知道是在哪儿丢的、哪个服务产生了多少数据等等，但当时没有任何仪表盘或告警能做这件事。

于是我写了一个 [Jaeger mixin](https://github.com/jaegertracing/jaeger/tree/master/monitoring/jaeger-mixin)，包含 recording rules、仪表盘和告警，让我们一下子有了很强的可观测性。后来我们把这个 Jaeger mixin 捐给了社区。

## 下一步

围绕追踪生态我们有很多计划，也非常期待把它们实现。比较近期的事情之一是 Prometheus 中的 exemplar。目前还无法从仪表盘直接跳到 Jaeger。举例来说，如果看到 99 分位在尖刺期间跳到 5 秒，你理想中只想点一下那个尖刺，就跳到造成这次延迟尖刺的那条请求 trace。我们正在 Prometheus 里实现这件事：Prometheus 也会存储与某个 histogram bucket 关联的 trace id。一旦落地，这将是 exemplar 最早的开源实现之一。

另一件我们感兴趣的事是可扩展的 tail-based sampling 和 trace 的动态过滤。最初我们对 100% 的请求都做追踪，以避免漏掉任何有趣的东西；但随着查询负载从几十 rps 的高位涨到几百 rps 的高位，我们开始只存储四分之一的查询。我们对 [OpenTelemetry Service](https://github.com/open-telemetry/opentelemetry-service) 非常感兴趣，它允许我们根据请求耗时和特定 tag 设置采样频率（即 tail-based sampling）。我们正在探索如何在 tail-based 采样模式下让它水平扩展，并把这些工作回馈给社区。

## 总结

- 追踪系统要能用，前提是先有指标把范围收敛；「在 Jaeger UI 里乱翻」不是可用性差，而是缺少入口。
- 让指标与 trace 对齐的成本极低（加 `namespace`、`cluster` 两个 tag），却决定了下钻能不能一次命中，值得优先做。
- 长连接 + 无负载均衡是 agent/collector 架构的典型陷阱：症状是丢 span 而不是报错，加机器也不会缓解，必须换到能负载均衡的传输方式（gRPC + Envoy）。
- 自己建的监控资产（这里指 Jaeger mixin）往往比追踪系统自带的能力更贴合真实排障路径，捐回上游能让它长期存活。
- 采样率不是一次定死的常量：请求量增长一个数量级后，从 100% 降到 1/4 是合理的成本取舍，但前提是你有办法确认「丢掉的那部分里没有你要找的东西」。
- 稀疏的尾部延迟必须专门去捞，日志里打印 trace id、再按耗时排行，是成本最低的一种捞法。
