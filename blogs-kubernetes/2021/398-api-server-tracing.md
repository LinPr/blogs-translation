# Kubernetes v1.22 中的 Alpha 特性：API Server Tracing

> 原文标题：Alpha in Kubernetes v1.22: API Server Tracing
> 原文链接：https://kubernetes.io/blog/2021/09/03/api-server-tracing/
> 发布日期：2021-09-03

---

## 核心要点

- Kubernetes v1.22 中 API Server 的分布式追踪进入 alpha：受 `APIServerTracing` feature gate 控制，通过 `--tracing-config-file` 指定 `TracingConfiguration` 配置。
- 采样在配置里用 `samplingRatePerMillion` 表达，例如 `10000` 即百万分之 10000 = **1%** 的请求被采样，避免全量采集压垮后端。
- 选 OpenTelemetry 而不是某个厂商 SDK，是为了让 API Server 的追踪数据能进任意后端；文中示例用了 Jaeger + OpenTelemetry Collector 的组合。
- API Server 适合被追踪的三个理由是：符合标准 RPC 模型、用户对延迟敏感（超过 10 秒多数客户端就会超时）、服务拓扑复杂（一个请求可能打到十几个 webhook 或多次 etcd）。
- 即使 webhook 自己没有埋点，API Server 发往 webhook 的那段 span 依然存在；埋点之后会补上 webhook 侧的 span，trace 才完整。

## 导读

排查分布式系统最费时的一步，往往不是修 bug，而是先弄清楚请求到底经过了哪些组件、在哪一段慢下来。日志只能给你单点视角，还得靠 grep 和层层开 debug 日志去拼。这篇文章介绍 Kubernetes 1.22 里 API Server 的分布式追踪 alpha：为什么要做、为什么选 OpenTelemetry、怎么打开、以及在 Jaeger 里看到的 trace 长什么样。作者用「List Nodes」和「创建 Pod 带 mutating webhook」两个例子，展示了 API Server 与 etcd、webhook 之间的 span 关系。读者读完能自己搭一套最小可用的控制平面追踪链路。

---

在分布式系统里，很难弄清问题到底出在哪里。你在一个组件的日志里翻来翻去，结果发现问题的源头在另一个组件；于是你去那边搜，又发现得先打开 debug 日志才能搞清楚真正出了什么事……如此反复。请求经过的路径越复杂，回答「它到底走了哪条路」就越困难。我自己就曾在各种 Kubernetes 组件上花过很多小时跳这支舞。分布式追踪正是为这类场景设计的工具，而 Kubernetes API Server 也许是最值得被调试的那个 Kubernetes 组件。在 Kubernetes 的 Sig Instrumentation，我们的使命是让你更容易理解集群里正在发生什么；我们很高兴地宣布，Kubernetes API Server 中的分布式追踪在 1.22 中进入了 alpha。

## 什么是追踪（Tracing）？

分布式追踪把来自多个不同来源的一堆超详细信息串联起来，并把这份遥测数据组织成属于该请求的一棵树。与日志不同——日志通过日志级别来限制写入的数据量——追踪会收集所有细节，然后用采样只保留一小部分请求。这意味着，一旦你拿到一条能复现问题的 trace，你手上就应该已经有定位根因所需的全部信息了——不需要再去 grep 对象 UID！不过我最喜欢的一点，是 trace 的可视化有多么好用。即使你不了解 API Server 的内部运作，也完全不知道 etcd 的 "Transaction" 是什么，我敢打赌你（对，就是你！）也能大致告诉我事件发生的顺序，以及哪些组件参与了这个请求。如果某一步耗时很长，很容易就能看出问题在哪。

## 为什么是 OpenTelemetry？

Kubernetes 必须对所有人都能良好工作，无论你的基础设施由谁管理、你选择集成哪些厂商。对 Kubernetes 与遥测方案的集成来说尤其如此。OpenTelemetry 作为 CNCF 项目，与这些核心价值一致，并且正在打造 Kubernetes 恰好需要的东西：一套针对追踪客户端库 API 的开放标准，以及一种标准的 trace 格式。通过使用 OpenTelemetry，我们能确保用户自由选择后端，也能确保厂商之间站在同一起跑线上。时机再好不过：OpenTelemetry 的 golang API 与 SDK 非常接近它们的 1.0 发布，很快就会为这些开放标准提供向后兼容性。

## 为什么要给 API Server 埋点？

Kubernetes API Server 是追踪的绝佳候选，原因有几点：

- 它遵循标准的 "RPC" 模型（通过向下游组件发起请求来服务一个请求），因此很容易埋点。
- 用户对延迟敏感：如果一个请求耗时超过 10 秒，很多客户端就会超时。
- 它的服务拓扑很复杂：一个请求可能需要咨询十几个 webhook，或者涉及多次对 etcd 的请求。

下图展示了一个请求在追踪视图里被打成的 span 结构：

{{< figure src="/images/posts/kubernetes/398-api-server-tracing/01-span-tree.svg"
    caption="一次 kubectl 请求形成的 span 树：API Server 是根 span，向 etcd 的 Range RPC 与向 admission webhook 的调用各是一个子 span。" >}}

## 用一个 webhook 试用 APIServer Tracing

### 启用 API Server Tracing

1. 启用 `APIServerTracing` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。
2. 让 kube-apiserver 的 `--tracing-config-file` 参数指向我们的配置文件，以设置追踪配置，文件内容为：

```
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: TracingConfiguration
# 1% sampling rate
samplingRatePerMillion: 10000
```

### 启用 Etcd Tracing

*更新：以下内容在博客发布之后追加*

给 etcd 加上 `--experimental-enable-distributed-tracing`、`--experimental-distributed-tracing-address=0.0.0.0:4317`、`--experimental-distributed-tracing-service-name=etcd` 这几个参数即可启用追踪。注意它会追踪每一个请求，所以一旦启用很可能会产生大量 trace。所需的 etcd 版本是 [3.5 到 3.5.4](https://etcd.io/docs/v3.5/op-guide/monitoring/#distributed-tracing)。

从 3.5.5 到 3.5.10 版本，trace 的默认采样率被设为 0%，也就是说默认不采集任何 trace。遗憾的是，当时没有提供配置更高采样率的选项。（[详见](https://github.com/etcd-io/etcd/pull/16951)）

在 [3.5.11](https://github.com/etcd-io/etcd/blob/main/CHANGELOG/CHANGELOG-3.5.md#v3511-2023-12-07) 版本中，可以用新引入的 `--experimental-distributed-tracing-sampling-rate=1000000` 参数来配置每百万个 span 采集多少个样本。

### 示例 Trace：List Nodes

我本可以使用任何 trace 后端，但最终选了 Jaeger，因为它是最流行的开源追踪项目之一。我在自己的集群里部署了 [Jaeger All-in-one 容器](https://hub.docker.com/r/jaegertracing/all-in-one)，在控制平面节点上部署了 [OpenTelemetry collector](https://github.com/open-telemetry/opentelemetry-collector)（[示例](https://github.com/dashpole/dashpole_demos/tree/master/otel/controlplane)），并采集到了一条从 `/api/v1/nodes` 请求开始的 trace：其中青色线条来自 API Server，记录了它服务该请求、并向 ETCD 发出 gRPC `Range` RPC 的过程；偏黄色的线条来自 ETCD，对应它处理这次 `Range` RPC 的过程。

### 示例 Trace：带 Mutating Webhook 创建 Pod

我给[示例 webhook](https://github.com/kubernetes-sigs/controller-runtime/tree/master/examples/builtins) 做了 OpenTelemetry 埋点（我不得不给 controller-runtime 打了个[补丁](https://github.com/dashpole/controller-runtime/commit/85fdda7ba03dd2c22ef62c1a3dbdf5aa651f90da)，但它确实是个漂亮的 demo），并把它的 trace 也送到了 Jaeger。与上一条 trace 相比，这条多了两个 span：一个来自 API Server，对应它向 admission webhook 发起的请求；另一个是棕色的、来自 admission webhook，对应它服务该请求的过程。即使你没有给 webhook 埋点，你仍然能拿到 API Server 向 webhook 发起请求的那个 span。

> 💡 **译注**：为什么「没给 webhook 埋点也能看到 span」这件事很重要？因为分布式追踪的价值恰恰在于**跨边界的可观测性**。API Server 知道自己调用了谁、花了多久、返回了什么状态，即使对端完全没有插桩，这段「客户端视角」的 span 也能暴露 webhook 是否成了瓶颈。反过来，只有双方都埋点，才能把耗时拆成「网络 + 对端处理」两段。这也是为什么 OTel 强调 context propagation（通过 traceparent 头传递上下文）：没有它，下游的 span 只能另起一棵树，永远拼不回同一条 trace。

## 参与进来！

由于这是我们第一次为 Kubernetes 组件添加分布式追踪，肯定还有很多可以改进的地方！如果我的挣扎让你感同身受，或者你只是想试试 Kubernetes 最新的东西，请试用这个特性，并把遇到的任何问题、以及你认为可以改进的地方都提成 issue。

这只是 Kubernetes 分布式追踪之路的开端。如果你认为还有其它组件会从分布式追踪中受益，或者想帮忙把 API Server Tracing 推进到 GA，欢迎来参加 sig-instrumentation 的[例会](https://github.com/kubernetes/community/tree/master/sig-instrumentation#instrumentation-special-interest-group)一起参与！

---

## 总结

- **1.22 的可观测性进展**：API Server 追踪进入 alpha，能力虽小但方向明确——把控制平面最关键的组件先纳入 trace 体系，为后续 etcd、kubelet、scheduler 的接入打样。
- **采样是必选项而非可选项**：API Server 请求量大，`samplingRatePerMillion: 10000`（1%）是文中的示例起点；调高会显著增加后端压力，调低则可能采不到偶发慢请求。
- **两个已知边界**：etcd 侧的追踪在 3.5 早期版本是全量采集，3.5.5–3.5.10 又默认 0% 且不可配置，直到 3.5.11 才有 `--experimental-distributed-tracing-sampling-rate` 可用；因此在那个时间点做端到端追踪，etcd 版本必须对齐。
- **不埋点也有收获**：webhook 侧即使未插桩，API Server 的客户端 span 仍能定位「慢在哪个下游」；要拆开网络与处理耗时，则必须双方都埋点并传递 context。
- **落地建议**：先在非生产集群跑通 `TracingConfiguration` + OTel Collector + Jaeger 的链路，确认采样率与后端容量，再考虑放到生产控制平面。
