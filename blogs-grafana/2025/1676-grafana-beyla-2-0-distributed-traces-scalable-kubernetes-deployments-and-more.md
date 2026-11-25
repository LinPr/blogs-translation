# Grafana Beyla 2.0：分布式 trace、可扩展的 Kubernetes 部署等

> 原文标题：Grafana Beyla 2.0: distributed traces, scalable Kubernetes deployments, and more
> 原文链接：https://grafana.com/blog/grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more/
> 发布日期：2025-02-11

---


## 核心要点

- 在 Beyla 2.0 中，我们引入了一个新选项，可为任意编程语言实现的 HTTP 服务启用上下文传播
- 在接下来的几个小版本中，我们希望把上下文传播支持扩展到 gRPC/HTTP2 服务，并最终在你用 Beyla 生成 trace 时默认启用它
- 2023 年 11 月，我们发布了 Grafana Beyla 1.0，这是我们在追求零代码（且零投入）eBPF 插桩道路上的第一个重大里程碑
- Beyla 2.0 完全支持任意编程语言的分布式 trace，这在应用插桩领域属于业界首创
- 自 1.0 发布以来，我们投入大量工作把 Beyla 的 eBPF 代码模块化，并使用更细粒度的 eBPF 权限

## 导读

2023 年 11 月，我们[发布了 Grafana Beyla 1.0](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more&plcmt=in-text)，这是我们在追求零代码（且零投入）eBPF 插桩道路上的第一个重大里程碑。我们提供了一种方式——通过一条命令行——自动为任何支持 HTTP/gRPC 协议的应用做插桩，并提供基础网络数据包流信息。（全文分 4 个小节展开。）

---

现在，是时候翻开新的一页，宣布 [Grafana Beyla 2.0](https://github.com/grafana/beyla/releases/tag/v2.0.0)：这个开源项目的下一个大版本，带来一系列性能与功能改进、与 OpenTelemetry 项目更深的对齐，以及更多。

## 首先，Grafana Beyla 是什么？

[Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more&plcmt=in-text) 是一个厂商无关的开源 eBPF 零代码插桩工具，让你轻松上手 OpenTelemetry 与 Prometheus 应用可观测性。我们用 eBPF 自动检查应用可执行文件与操作系统网络层，从而为 HTTP/S 与 gRPC 服务采集关键的应用遥测。Beyla 还能用 eBPF 对网络层插桩，提供对应用网络流的深入洞察，并把该信息与应用层事务关联起来。

![](https://grafana.com/media/blog/2025/02/beyla-2-0/beyla-2-0.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你可以用 Beyla 为任何运行在启用了 eBPF 的 Linux 系统上的应用服务做插桩。也许你只是想快速开始使用 OpenTelemetry，也许你正从专有插桩迁移到 OpenTelemetry。以下是 Beyla 真正大放异彩的一些用例：

- 为 [OpenTelemetry SDK](https://opentelemetry.io/docs/languages/php/sdk/) 零代码自动插桩不支持的编程语言做插桩，例如 Rust、C++、Erlang、Zig、Ruby、Swift、Perl、Lua、Dart、R、Java GraalVM Native 与 Julia。
- 为遗留应用做插桩——这些应用的代码库不容易迁移到与 OpenTelemetry SDK 兼容的框架。
- 为源码不可得、专有和/或以二进制形式分发的应用做插桩。
- 用统一的方式跨不同技术采集应用级指标。
- 采集与 L3/L4/L7 协议无关的网络级指标，用于构建服务图谱与可达性报告。

上面这些用例展示了 Beyla 如何融入当前的 OpenTelemetry 生态。但如果我们看向 OpenTelemetry 使用与采纳的未来，Beyla 将扮演*更大*的角色。

例如，最近有人提交功能请求，希望在 Beyla 中实现对 JSON-RPC 的支持——这种协议在区块链服务中被大量使用。要在所有编程语言的 OpenTelemetry 中实现一个新协议是一项艰巨任务，尤其当有许多不同的客户端/服务端库实现使用了这个新协议标准时。而在 Beyla 中实现新协议支持相对快得多，而且无论服务用什么语言编写、用了什么客户端库，都能生效。

下图示意 eBPF 零代码插桩的位置与传统 SDK 插桩的差异：

```
   传统 SDK 插桩                        Beyla（eBPF 零代码）
  ┌─────────────────────┐            ┌─────────────────────┐
  │ 应用代码            │            │ 应用代码（未改动）  │
  │  + OTel SDK         │            │                     │
  │  → 手动/自动埋点    │            │                     │
  └──────────┬──────────┘            └─────────────────────┘
             │                                  ▲
             │                                  │ 内核态观测
   需改代码 / 需对应语言支持              ┌──────┴───────┐
                                        │ eBPF probes  │
                                        │ (进程 + 网络)│
                                        └──────┬───────┘
                                               │ OTLP / Prometheus
                                               ▼
                                        ┌──────────────┐
                                        │ Collector /  │
                                        │ Grafana Cloud│
                                        └──────────────┘
```

Beyla 不侵入应用二进制，抓的是系统调用与网络收发处，因此对语言与框架没有要求。

## Beyla 2.0 有什么新东西？

Beyla 2.0 带来一系列新特性，以及此前若干小版本中打磨过的特性。因此，以下细节反映了我们过去一年为推进这个开源项目所做的大量工作。

### 分布式 trace

Beyla 2.0 完全支持任意编程语言的分布式 trace，这在应用插桩领域属于业界首创。

由于缺少 [W3C Traceparent header](https://www.w3.org/TR/trace-context/#traceparent-header) 的跨服务上下文传播，Beyla 1.0 不适合采集分布式 trace。此前我们实现过多种缓解方案。例如，我们有一个 Go 专用的上下文传播实现，但它只能在系统管理员权限下工作，无法用于做了安全加固的 Linux 安装。我们还实现过节点内上下文传播，但由于它只在同一节点上运行的服务之间有效，始终未能真正满足用户期待。

在 Beyla 2.0 中，我们引入了一个新选项，可为任意编程语言实现的 HTTP 服务启用上下文传播。新的上下文传播支持不需要管理员权限，并且与 OpenTelemetry SDK 插桩的服务完全兼容。更多内容见我们的[分布式 trace 文档](https://grafana.com/docs/beyla/latest/distributed-traces/?pg=grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more&plcmt=in-text)。

在接下来的几个小版本中，我们希望把上下文传播支持扩展到 gRPC/HTTP2 服务，并最终在你用 Beyla 生成 trace 时默认启用它。

### 减少所需权限

运行 eBPF 总是需要一些提升的权限，但为了最小化攻击面，某些权限应当避免。

自 1.0 发布以来，我们投入大量工作把 Beyla 的 eBPF 代码模块化，并使用更细粒度的 eBPF 权限。我们已完全消除以系统管理员权限运行 Beyla 的需要。用户可以选择最适合自己与安全要求的权限级别；在他们选择不为某个特定特性授予权限的情况下，我们会优雅降级相应功能。例如，有些用户可能选择只生成指标，而不生成分布式 trace。

过去我们大量使用 BPF 文件系统在 Beyla 的不同 BPF 模块之间共享内存。这是我们还需要系统管理员权限的最后几个原因之一。在 Kubernetes 这类容器化环境中挂载 BPF 文件系统，没有一定管理员权限是做不到的。在 Beyla 1.8 中，我们引入了在 eBPF 程序之间共享 BPF 内存的新颖用法，有效消除了对 BPF 文件系统的需要。

### 可扩展的 Kubernetes 部署

Beyla 大量使用 Kubernetes API 来为 trace 与指标标注服务级元数据。为 Beyla 提供集群级可见性，有助于把运行在不同节点上的服务串联起来。然而，如果你在拥有数百个节点的大集群上部署 Beyla，Beyla 的 API 调用可能会对 Kubernetes API 的性能造成负面影响。为此，我们引入了新的 Kubernetes Beyla Cache 服务，你现在可以通过我们的 [Helm chart](https://grafana.com/docs/helm-charts/?pg=grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more&plcmt=in-text)安装它，并根据集群规模扩展。

要在大型集群上部署新的 Kubernetes Beyla Cache 服务，只需在部署 Beyla 时在 values.yaml 中加入以下设置：

```
k8sCache:
  replicas: 1 # or any value larger than 0
```

### 与 OpenTelemetry 更深的对齐

自从在 Beyla 中实现多进程支持以来，我们一直使用各种启发式方法为我们生成的指标与 trace 确定合适的服务名。Beyla 部署的零代码/零配置特性意味着，我们不会像通常使用 OpenTelemetry SDK 那样为应用服务配置服务名。因此，Beyla 必须从应用部署中提取属性，为终端用户确定一个有意义的服务名。这通常是 Kubernetes 中的服务名、应用可执行文件的名字，或者云部署中赋予服务的名字。

在 Beyla 2.0 中，我们完全对齐了设置服务名、服务命名空间与服务实例名的方式，遵循 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 与 [OpenTelemetry Kubernetes Operator](https://opentelemetry.io/docs/kubernetes/operator/) 使用的规范。这让 Beyla 产生的遥测与 OpenTelemetry 生成的 logs 和 profiles 无缝集成。在 Grafana Cloud 中从 Beyla 的指标与 trace 跳转到 logs 与 profiles，从未如此简单。

### 支持新协议

自 1.0 发布（只跟踪 HTTP 与 gRPC 协议）以来，我们新增了对 HTTP2、SQL、Redis、Kafka、PHP-FPM（FastCGI）与 Unix Sockets 的支持。这意味着 Beyla 现在能与更广泛的服务协作，并跟踪这些服务内更多的功能。

我们开始跟踪网络与连接指标，这使用户能构建服务图谱类方案。我们在选取合理默认值上下了功夫，在易用性与"生成过多指标"之间取得平衡。

经过这些努力，很高兴在 ObservabilityCON 2024 上看到[整个 OpenTelemetry Demo 仅用一个 Beyla daemonset 部署就完成了插桩](https://grafana.com/events/observabilitycon/2024/opentelemetry-grafana-alloy-beyla-demo-of-instrumentation-ingestion/?pg=grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more&plcmt=in-text)。单个 Beyla 实例就为 [OpenTelemetry Demo](https://opentelemetry.io/ecosystem/demo/) 中实现各项服务所用的不同技术与协议生成了服务级应用指标。我们通过剥离所有既有插桩代码与监控服务来测试 OpenTelemetry Demo，只保留最基本的、未插桩的应用彼此通信。

延续这项工作，一旦我们为新 Beyla 分布式 trace 上下文传播实现 gRPC 支持，就能在 OpenTelemetry Demo 中仅用单个 Beyla 实例展示服务级应用指标与完整的分布式 trace。

## Beyla 2.0 之后

### 利用 OpenTelemetry eBPF Profiler

我们相信把 trace 与 profiles 结合起来是可观测性的未来。Profiling 交付的是有上下文的调用栈，与 tracing 互补，提供比手工添加 span 更精确的洞察。毕竟，无论你加多少 trace 点，在定位一个慢事务根因时总会缺那么一个。如果我们能把 Beyla 生成的 TraceID 与 OpenTelemetry profiler 关联起来，就能克服零代码插桩在应用内部洞察上的这些挑战。

### 更好地支持前五大编程语言

Beyla 的优势一直是能为任意编程语言编写的应用做插桩。我们不想偏离这个重点。不过，我们确实打算为 Web 服务开发者最常用的[前五大编程语言](https://www.tiobe.com/tiobe-index/)（Java、.NET、NodeJS、Python 与 Go）增加更好的语言支持。这将使我们能进一步丰富 Beyla 开箱即用的洞察。例如，我们希望能在不启用任何 JVM agent 或日志的情况下，提供基础的 JVM 运行时指标。

> 💡 **译注**：零代码插桩的优势是"不改代码即可用"，短板则是难以看清应用内部（比如某个函数、某段 SQL 的耗时）。Beyla 的演进方向是：通用协议层继续用 eBPF 覆盖，语言特定的深层洞察（如 JVM 运行时）再按语言补充。

### Beyla 向 OTel 项目的捐赠提案

你可能已经知道，我们[已提出提案](https://github.com/open-telemetry/community/issues/2406)，把 Beyla 捐赠给 OpenTelemetry 项目。我们会在那里持续更新进展，并期待与 OTel 社区紧密合作，围绕零投入插桩推动更多创新。

## 开始使用 Beyla

准备好开始了吗？请查看我们的[快速开始指南](https://grafana.com/docs/beyla/latest/quickstart/?pg=grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more&plcmt=in-text)，学习如何用 Grafana Beyla 为你的第一个应用做插桩。

你也可以加入我们的 [Community Slack](https://slack.grafana.com/?pg=grafana-beyla-2-0-distributed-traces-scalable-kubernetes-deployments-and-more&plcmt=in-text)，在 #beyla 频道提出任何问题或反馈，与我们的用户与开发者社区互动。

---

## 总结

**关键结论**

- 在 Beyla 2.0 中，我们引入了一个新选项，可为任意编程语言实现的 HTTP 服务启用上下文传播
- 在接下来的几个小版本中，我们希望把上下文传播支持扩展到 gRPC/HTTP2 服务，并最终在你用 Beyla 生成 trace 时默认启用它
- 2023 年 11 月，我们发布了 Grafana Beyla 1.0，这是我们在追求零代码（且零投入）eBPF 插桩道路上的第一个重大里程碑

**行文脉络**

- 首先，Grafana Beyla 是什么？
- Beyla 2.0 有什么新东西？
- Beyla 2.0 之后
- 开始使用 Beyla

*（本段由正文结构与核心要点自动整理。）*
