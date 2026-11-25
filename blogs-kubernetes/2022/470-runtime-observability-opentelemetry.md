# 用 OpenTelemetry 增强 Kubernetes 容器运行时的可观测性

> 原文标题：Boosting Kubernetes container runtime observability with OpenTelemetry
> 原文链接：https://kubernetes.io/blog/2022/12/01/runtime-observability-opentelemetry/
> 发布日期：2022-12-01
> 原文作者：Sascha Grunert

---

## 核心要点

- Kubernetes 的可观测性现状是分层的：`kube-apiserver` 自 v1.22 起有 Alpha 的 tracing，kubelet 的 `KubeletTracing` 自 v1.25 起 Alpha，两者都**没赶上 v1.26 的 beta**。
- CRI-O 自 v1.23.0 起支持 OpenTelemetry tracing，containerd 自 v1.6.0 起通过插件提供，OCI 层（`runc`、`crun`）完全没有也不打算做。
- kubelet 与 CRI-O 的 span 能连成同一条 trace，覆盖 `RunPodSandbox`、`CreateContainer` 这些 CRI RPC，让「跨组件拼日志」变成「看一条链路」。
- 打开方式很轻：kubelet 侧 `KubeletTracing: true` + `samplingRatePerMillion: 1000000`，CRI-O 侧一个 drop-in 配置，默认导出到 `localhost:4317` 的 OTLP gRPC 端点。
- 用 conmon-rs（Rust 重写的 conmon）可以拿到最底层的 span，例如容器与外界之间 IO 的 `read_loop`、报告退出码的 `wait_for_exit_code`。
- 代价要说清：相比解析日志，这套方案要额外维护 Collector 与持久化后端（如 Elasticsearch）和 Jaeger UI，并承担可观的性能开销。

## 导读

容器起不来的时候，我们习惯的排查方式是「抓日志、过滤、跨组件拼时间线」——组件越多，这条人工时间线越不可靠。这篇文章展示的是另一条路：让 kubelet、CRI-O、conmon-rs 各自把工作记成 span，用同一个 trace ID 串起来，再用 Jaeger 按链路过滤。文章不只讲「怎么开」，也老实交代了每一层的现状（谁支持、谁不支持、哪个 beta 没赶上）和代价——这对决定「值不值得上」比配置片段更有用。

---

在云原生领域谈可观测性，几乎每个人在对话中都会提到 [OpenTelemetry（OTEL）](https://opentelemetry.io)。这很好，因为社区需要标准来依靠，才能让所有集群组件朝同一个方向演进。OpenTelemetry 让我们能够把日志、指标、trace 以及其他上下文信息（称为 baggage）合并成单一资源。集群管理员或软件工程师可以用这个资源，获得一段时间内集群里正在发生什么的视口。但 Kubernetes 自身可以怎样用上这套技术栈呢？

Kubernetes 由多个组件构成，有些彼此独立，有些层层堆叠。从容器运行时的视角看架构，自上而下是：

- **kube-apiserver**：校验并配置 API 对象的数据
- **kubelet**：运行在每个节点上的 agent
- **CRI 运行时**：兼容容器运行时接口（CRI）的容器运行时，例如 [CRI-O](https://cri-o.io) 或 [containerd](https://containerd.io)
- **OCI 运行时**：更低层的 [Open Container Initiative（OCI）](https://opencontainers.org) 运行时，例如 [runc](https://github.com/opencontainers/runc) 或 [crun](https://github.com/containers/crun)
- **Linux 内核**或 **Microsoft Windows**：底层操作系统

下图把这几个组件与各自的 tracing 支持状态放在一起：

{{< figure src="/images/posts/kubernetes/470-runtime-observability-opentelemetry/01-runtime-stack.svg"
    caption="容器运行时视角的组件栈与各自的 tracing 支持情况：apiserver、kubelet、CRI 运行时都有 span，而 OCI 运行时（runc/crun）完全没有 OpenTelemetry 支持，可观测性在这一层断掉。" >}}

也就是说，如果我们在 Kubernetes 中运行容器遇到问题，就会去看这些组件中的某一个。在当今集群配置日益增加的架构复杂度下，找出问题的根因是我们面临的最耗时的动作之一。即使知道看似是哪个组件导致问题，我们仍然必须把其他组件也考虑进来，才能在心里维护一条事件时间线。怎么做到？大多数人大概还是靠抓日志、过滤日志，再跨组件边界把它们拼起来。我们也有指标，对吧？没错，但把指标值与纯文本日志关联起来，会更难追踪正在发生什么。有些指标本来也不是为调试而设计的：它们基于集群最终用户的视角定义，用于关联可用的告警，而不是给开发者调试集群用。

OpenTelemetry 来救场：这个项目旨在把 [traces](https://opentelemetry.io/docs/concepts/signals/traces)、[metrics](https://opentelemetry.io/docs/concepts/signals/metrics) 和 [logs](https://opentelemetry.io/docs/concepts/signals/logs) 等信号结合起来，以维持对集群状态的正确视口。

Kubernetes 中 OpenTelemetry tracing 的现状如何？从 API server 的视角看，自 Kubernetes v1.22 起我们有了 Alpha 支持的 tracing，它将在后续某个版本晋升为 beta。遗憾的是，beta 晋升错过了 v1.26 这个 Kubernetes 版本。设计方案见 [*API Server Tracing* Kubernetes Enhancement Proposal（KEP）](https://github.com/kubernetes/enhancements/issues/647)，其中有更多信息。

kubelet 的 tracing 部分在[另一个 KEP](https://github.com/kubernetes/enhancements/issues/2831) 中跟踪，已在 Kubernetes v1.25 中以 Alpha 状态实现。撰写本文时没有 beta 晋升计划，但 v1.27 发布周期可能会有更多进展。除了这两个 KEP，还有别的并行工作在推进，例如 [klog 正在考虑支持 OTEL](https://github.com/kubernetes/klog/issues/356)，这会把日志消息与已有 trace 关联起来，从而提升可观测性。在 SIG Instrumentation 与 SIG Node 里，我们也在讨论[如何把 kubelet 的 trace 串起来](https://github.com/kubernetes/kubernetes/issues/113414)，因为目前它们聚焦于 kubelet 与 CRI 容器运行时之间的 [gRPC](https://grpc.io) 调用。

CRI-O [自 v1.23.0 起](https://github.com/cri-o/cri-o/pull/4883)具备 OpenTelemetry tracing 支持，并持续改进，例如[把日志附加到 trace](https://github.com/cri-o/cri-o/pull/6294)、[把 span 扩展到应用的逻辑部分](https://github.com/cri-o/cri-o/pull/6343)。这帮助 trace 的使用者获得与解析日志相同的信息，但在作用域界定与过滤其他 OTEL 信号方面能力更强。CRI-O 维护者还在做一个 [conmon](https://github.com/containers/conmon) 的容器监控替代品，名为 [conmon-rs](https://github.com/containers/conmon-rs)，完全用 [Rust](https://www.rust-lang.org) 编写。用 Rust 实现的一个好处是能够加入 OpenTelemetry 支持这类特性，因为相应的 crate（库）已经存在。这让它能与 CRI-O 紧密集成，并让使用者看到来自其容器的最底层 tracing 数据。

[containerd](https://containerd.io) 社区自 v1.6.0 起加入 tracing 支持，[通过插件](https://github.com/containerd/containerd/blob/7def13d/docs/tracing.md)使用。更低层的 OCI 运行时如 [runc](https://github.com/opencontainers/runc) 或 [crun](https://github.com/containers/crun) 则完全不支持 OTEL，看起来也没有相关计划。我们始终要考虑：收集 trace 以及把它们导出到数据接收端是有性能开销的。我仍然认为值得评估一下 OCI 运行时里扩展遥测采集会是什么样子。看看 Rust 写的 OCI 运行时 [youki](https://github.com/containers/youki/issues/1348) 未来是否会考虑类似的东西。

下面我演示一下怎么试。我的 demo 用一套单机本地节点，上面有 runc、conmon-rs、CRI-O 和 kubelet。要在 kubelet 中启用 tracing，我需要应用如下 `KubeletConfiguration`：

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
featureGates:
  KubeletTracing: true
tracing:
  samplingRatePerMillion: 1000000
```

`samplingRatePerMillion` 等于一百万，内部会转换为对一切采样。类似的配置也要应用到 CRI-O；我可以用 `--enable-tracing` 和 `--tracing-sampling-rate-per-million 1000000` 启动 `crio` 二进制，也可以用这样的 drop-in 配置：

> 💡 **译注**：为什么 demo 里把采样率直接拉满到一百万（即 100% 采样）？因为在排查容器启动类问题时，要看的恰恰是低频事件：一次 `RunPodSandbox` 可能一天只发生几次，按比例采样有极大概率把它丢掉，留下的全是 PLEG 周期性 `ListPodSandbox` 这种噪音。演示环境流量小，全采样换确定性；生产环境则要反过来算——span 数量与请求量成正比，全采样的存储与导出开销会直接压在 kubelet 和 CRI-O 的热路径上。

```
cat /etc/crio/crio.conf.d/99-tracing.conf
```

```
[crio.tracing]
enable_tracing = true
tracing_sampling_rate_per_million = 1000000
```

要把 CRI-O 配置为使用 conmon-rs，至少需要最新的 CRI-O v1.25.x 和 conmon-rs v0.4.0。然后可以用这样的 drop-in 配置让 CRI-O 使用 conmon-rs：

```
cat /etc/crio/crio.conf.d/99-runtimes.conf
```

```
[crio.runtime]
default_runtime = "runc"

[crio.runtime.runtimes.runc]
runtime_type = "pod"
monitor_path = "/path/to/conmonrs" # or will be looked up in $PATH
```

就这样，默认配置会指向 [OpenTelemetry collector](https://opentelemetry.io/docs/collector/getting-started) 的 [gRPC](https://grpc.io) 端点 `localhost:4317`，该 collector 也必须已启动运行。运行 OTLP 有多种方式，[文档中已有说明](https://opentelemetry.io/docs/collector/getting-started)，但你也可以 `kubectl proxy` 连到 Kubernetes 内已在运行的实例。

如果一切就绪，collector 应该会记录到有 trace 进来：

```
ScopeSpans #0
ScopeSpans SchemaURL:
InstrumentationScope go.opentelemetry.io/otel/sdk/tracer
Span #0
    Trace ID       : 71896e69f7d337730dfedb6356e74f01
    Parent ID      : a2a7714534c017e6
    ID             : 1d27dbaf38b9da8b
    Name           : github.com/cri-o/cri-o/server.(*Server).filterSandboxList
    Kind           : SPAN_KIND_INTERNAL
    Start time     : 2022-11-15 09:50:20.060325562 +0000 UTC
    End time       : 2022-11-15 09:50:20.060326291 +0000 UTC
    Status code    : STATUS_CODE_UNSET
    Status message :
Span #1
    Trace ID       : 71896e69f7d337730dfedb6356e74f01
    Parent ID      : a837a005d4389579
    ID             : a2a7714534c017e6
    Name           : github.com/cri-o/cri-o/server.(*Server).ListPodSandbox
    Kind           : SPAN_KIND_INTERNAL
    Start time     : 2022-11-15 09:50:20.060321973 +0000 UTC
    End time       : 2022-11-15 09:50:20.060330602 +0000 UTC
    Status code    : STATUS_CODE_UNSET
    Status message :
Span #2
    Trace ID       : fae6742709d51a9b6606b6cb9f381b96
    Parent ID      : 3755d12b32610516
    ID             : 0492afd26519b4b0
    Name           : github.com/cri-o/cri-o/server.(*Server).filterContainerList
    Kind           : SPAN_KIND_INTERNAL
    Start time     : 2022-11-15 09:50:20.0607746 +0000 UTC
    End time       : 2022-11-15 09:50:20.060795505 +0000 UTC
    Status code    : STATUS_CODE_UNSET
    Status message :
Events:
SpanEvent #0
     -> Name: log
     -> Timestamp: 2022-11-15 09:50:20.060778668 +0000 UTC
     -> DroppedAttributesCount: 0
     -> Attributes::
          -> id: Str(adf791e5-2eb8-4425-b092-f217923fef93)
          -> log.message: Str(No filters were applied, returning full container list)
          -> log.severity: Str(DEBUG)
          -> name: Str(/runtime.v1.RuntimeService/ListContainers)
```

我能看到 span 带有 trace ID，并且通常挂着一个 parent。像日志这样的事件也是输出的一部分。在上面的例子里，kubelet 正在由 Pod 生命周期事件生成器（PLEG）驱动，周期性地向 CRI-O 触发 `ListPodSandbox` RPC。展示这些 trace 可以用例如 [Jaeger](https://www.jaegertracing.io/)。在本地运行 tracing 栈时，Jaeger 实例默认应暴露在 `http://localhost:16686`。

`ListPodSandbox` 请求在 Jaeger UI 里直接可见。

光看这些还不够说明问题，所以我直接用 `kubectl` 跑一个工作负载：

```
kubectl run -it --rm --restart=Never --image=alpine alpine -- echo hi
```

```
hi
pod "alpine" deleted
```

现在再看 Jaeger，可以看到对于 `RunPodSandbox` 和 `CreateContainer` 这两个 CRI RPC，我们分别有来自 `conmonrs`、`crio` 以及 `kubelet` 的 trace。

kubelet 与 CRI-O 的 span 彼此相连，让排查更容易。如果现在细看 span，可以看到 CRI-O 的日志被正确地附加到了对应的功能上。例如我们可以这样从 trace 中提取容器用户。

conmon-rs 更低层的 span 也属于这条 trace。例如 conmon-rs 维护一个内部的 `read_loop`，负责容器与最终用户之间的 IO，读写字节的日志就是该 span 的一部分。`wait_for_exit_code` span 同理，它告诉我们容器以退出码 `0` 成功退出。整条链路大致如下：

{{< figure src="/images/posts/kubernetes/470-runtime-observability-opentelemetry/02-span-chain.svg"
    caption="一次 kubectl run 产生的 span 链路：kubelet 发起 CRI gRPC 调用，CRI-O 处理请求，conmon-rs 记录读写与退出码，全部经 OTLP 送到 Collector，再由 Jaeger 呈现为一条可过滤的 trace。" >}}

把所有信息摆在手边，再配合 Jaeger 的过滤能力，整栈就是调试容器问题的绝佳方案！而说到「整栈」，也点出了这套方案最大的缺点：相比解析日志，它在集群配置之上增加了明显开销。用户必须维护一个像 [Elasticsearch](https://www.elastic.co) 这样的数据接收端来持久化数据、暴露 Jaeger UI，还可能要承担性能上的损失。无论如何，这仍然是提升 Kubernetes 可观测性最好的方式之一。

感谢阅读这篇博文，我确信 Kubernetes 中 OpenTelemetry 支持的未来是光明的，会让故障排查变得更简单。

---

## 总结

- **现状是「分层可用、越往下越缺」**：API server tracing 与 kubelet tracing 都还是 Alpha，CRI-O 与 containerd 已可用，OCI 运行时（`runc`/`crun`）完全空白——可观测性在这一层断掉，只能靠 conmon-rs 这类更靠上的监控进程补齐。
- **两个 Alpha 都错过了 v1.26 的 beta**：API server tracing 自 v1.22 起 Alpha，kubelet 的 `KubeletTracing` 自 v1.25 起 Alpha，写文章时都没有明确的 beta 时间表，落地前要按 Alpha 特性对待（门控 + 自担风险）。
- **打通的关键是 trace 上下文跨进程传播**：kubelet 调 CRI、CRI-O 调 conmon-rs，每一跳都继承同一个 trace ID，于是「kubelet 的 RPC」与「CRI-O 的内部函数」出现在同一条链上，这正是日志做不到的部分。
- **接入成本低、运行成本不低**：配置只是两个开关加一个 OTLP 端点（`localhost:4317`），但要额外维护 Collector、持久化后端（如 Elasticsearch）与 Jaeger UI，还要为 span 采集与导出付出性能开销。
- **采样策略要按场景定**：演示环境全采样（`1000000` 即 100%）是为了不丢低频事件；生产环境要按请求量反推采样率，否则热路径上的开销会先于收益出现。
