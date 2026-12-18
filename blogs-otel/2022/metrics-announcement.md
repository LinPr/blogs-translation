# OpenTelemetry 指标发布候选版

> 原文标题：OpenTelemetry Metrics Release Candidates
> 原文链接：<https://opentelemetry.io/blog/2022/metrics-announcement/>
> 发布日期：文中未注明

---

## 核心要点

- 1.0 指标发布包括以下内容
- 分布式 trace 和指标是 OpenTelemetry 在 2019 年 KubeCon EU 上宣布时的两大核心承诺
- OpenTelemetry 各语言 API 中包含的指标功能，提供特定语言的接口来创建和操作指标，并为每个指标关联元数据和属性。这对以下场景有用
- Java、.NET、Python 和 JS（下周推出）SDK 中包含的指标功能，从 API 采集指标并执行一定程度的处理。其他语言的指标支持仍在开发中。这对以下场景有用
- 完整的 OpenTelemetry 协议（OTLP）支持，可在系统之间高效地序列化和传输指标

## 导读

OpenTelemetry 的指标（metrics）能力现已作为发布候选版（release candidate）提供，首批包括 Java、.NET 和 Python！这意味着编写、采集、处理以及与指标交互的规范、API、SDK 及其他组件现已具备完整的 OpenTelemetry 指标功能，可以投入使用了。这些发布候选版将在未来几周内升级为正式发布（GA）。（全文分 2 个小节展开。）

---

1.0 指标发布包括以下内容：

- OpenTelemetry 各语言 API 中包含的指标功能，提供特定语言的接口来创建和操作指标，并为每个指标关联元数据和属性。这对以下场景有用：
  - 向最终用户分发共享库的库开发者，使这些最终用户能够原生使用 OpenTelemetry 从这些库中采集指标。例如，gRPC 使用这些 API 为给定服务上的每个 RPC 方法产生延迟、吞吐量和错误率指标。
  - 创建和维护 Web 服务或客户端应用的开发者，以便他们能够产生自定义指标或与现有指标交互。例如，一家电商公司可以使用 API 跟踪一段时间内的购买次数。
- Java、.NET、Python 和 JS（下周推出）SDK 中包含的指标功能，从 API 采集指标并执行一定程度的处理。其他语言的指标支持仍在开发中。这对以下场景有用：
  - 为其他组织所使用的应用（如数据库、消息队列等）开发者，他们将通过 OTLP（或 Prometheus）暴露指标，使自己的最终用户能够监控这些应用的性能。这些应用可以是开源或闭源的。
  - 技术组织内部的应用开发者，希望采集其应用中由 OpenTelemetry API 产生的指标——无论是由内部开发者还是由应用所依赖的共享库产生的。这些指标可以通过 OTLP 导出，或通过任何其他 OpenTelemetry exporter 导出。
- Collector 对指标的支持，包括 Collector 从主机指标或预打包应用等丰富多样的数据源采集指标的能力。Collector 还提供使用多种数据协议（如原生 OpenTelemetry 协议 OTLP，以及 Prometheus 等 OpenMetrics 兼容协议）从数据源接收指标的能力。还支持配置驱动的指标处理，以及原生 OTLP、Prometheus 和自定义 exporter，将可观测性指标发送到你选择的云端或本地监控系统。此功能集对以下场景有用：
  - 任何希望从主机（Linux 虚拟机、Windows、虚拟机、Kubernetes 等）或预打包应用（数据库、消息队列等）采集指标的人。
  - 任何希望从现有数据源（如 OTLP（来自 OpenTelemetry SDK、预打包应用等）、Prometheus 或其他）采集指标的人。
  - 任何希望处理/修改从这些数据源采集的指标和指标元数据的人。
  - 任何希望将指标从一种格式转换为另一种格式的人。例如，Collector 可以从 OTLP 和 Prometheus 混合数据源采集指标，然后使用 OTLP（遵循标准 OpenTelemetry 语义约定）、Prometheus 或任何其他 exporter 将所有指标发送到单个目标。
- 完整的 OpenTelemetry 协议（OTLP）支持，可在系统之间高效地序列化和传输指标。
- 规范的指标部分，定义了不同类型的指标、它们的形态、如何处理以及语义约定。这主要由 OpenTelemetry 贡献者使用，但也为编写指标或元数据的 OpenTelemetry 用户提供指导。

> 💡 **译注**：
> - **Release Candidate（RC，发布候选版）**：接近正式发布、功能已完整但仍在收集反馈的版本。
> - **信号（signal）**：OpenTelemetry 中 trace（追踪）、metric（指标）、log（日志）三大遥测数据类型。此次发布标志 metrics 从开发阶段进入候选版阶段。
> - **OTLP（OpenTelemetry Protocol）**：OpenTelemetry 的原生传输协议，用于在 SDK、Collector 和后端之间高效传输遥测数据。

所有这些功能都是对 OpenTelemetry 现有 tracing 支持的补充，两种信号类型共享相同的元数据和语义约定。截至本公告发布时，以下语言已发布指标发布候选版：

- Java
- .NET
- Python

JS 的 RC 版计划于下周发布，更多语言将在未来几个月内发布指标发布候选版。在我们收到用户反馈后，每个版本都将随之正式发布。

## 入门

如果你已经在混合使用 OpenTelemetry 的 API、SDK、语言 agent 和 Collector，那么你只需将 OpenTelemetry 产物更新到最新版本即可访问发布候选版的指标功能。我们目前正在更新[官方 OpenTelemetry 文档](https://opentelemetry.io/docs/)中各产物的指标能力。示例和补充文档也在添加到各产物对应的 GitHub 仓库中。

## OpenTelemetry 的下一步

分布式 trace 和指标是 OpenTelemetry 在 2019 年 KubeCon EU 上宣布时的两大核心承诺。随着指标的正式发布，我们已经完成了最初设定要创建的能力，这意味着我们可以将重点转向进一步投资于各组件的健壮性和易用性、OpenTelemetry 可采集遥测数据的数据源数量（通过 OpenTelemetry API、OTLP 或其他方式），以及新能力和信号类型。

日志是近期最引人注目的发布方向，我们正在全速推进。预计今年内会听到更多关于日志进展的消息（日志已有稳定的数据模型和 OTLP 支持），欢迎任何对此领域感兴趣的人加入每周的日志 SIG 电话会议。除了日志，其他主要新项目包括规范化和实现客户端插桩，以及对 eBPF 的调研。随着指标完成，我们也可能将注意力转向更多信号类型。

---

## 总结

**关键结论**

- 1.0 指标发布包括以下内容
- 分布式 trace 和指标是 OpenTelemetry 在 2019 年 KubeCon EU 上宣布时的两大核心承诺
- OpenTelemetry 各语言 API 中包含的指标功能，提供特定语言的接口来创建和操作指标，并为每个指标关联元数据和属性。这对以下场景有用

**行文脉络**

- 入门
- OpenTelemetry 的下一步

*（本段由正文结构与核心要点自动整理。）*
