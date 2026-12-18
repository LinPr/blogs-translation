# Open Agent Management Protocol（OpAMP）2023 年现状

> 原文标题：Open Agent Management Protocol (OpAMP) State of the Nation 2023
> 原文链接：https://opentelemetry.io/blog/2023/opamp-status/
> 发布日期：2023-10

---

## 核心要点

- OpAMP 是用于大规模管理遥测代理集群的新兴开放标准，由 Splunk 在 2022 年捐赠给 OpenTelemetry 项目
- OpAMP 协议是供应商中立且通用的（不限于 OTel），可用于远程管理各种代理（如 OpenTelemetry Collector、Fluent Bit 等）
- 此外，还介绍了通过 OpenTelemetry Operator 在 Kubernetes 环境中的 OpAMP 支持

## 导读

[Open Agent Management Protocol（OpAMP）](https://opentelemetry.io/docs/collector/management/) 是一个新兴的开放标准，用于大规模管理遥测 agent 集群。2022 年，Splunk 将 OpAMP 捐赠给了 OpenTelemetry（OTel）项目，最初的反馈来自 observIQ，基于 observIQ 在 BindPlane 中使用的自定义协议。[OpAMP 规范](https://opentelemetry.io/docs/specs/opamp/) 定义了一种用于远程管理 agent 集群的网络协议。这些 agent 实际上可以是任何东西——从 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 到 [Fluent Bit](https://fluentbit.io/)，再到你在自己环境中可能使用的自定义 agent。（全文分 4 个小节展开。）

---

在 OpAMP 中，我们区分服务端（通常托管在控制平面）和客户端（实现于你想要管理的对应 agent 内）。例如，使用 OpAMP 来管理一批 OpenTelemetry Collector 时，整体结构大致如下：

![OpAMP 高层概念：控制平面与 agent](https://opentelemetry.io/blog/2023/opamp-status/opamp-concept.svg)

Collector 向 OpAMP 控制平面汇报自身状态，并从控制平面接收配置。OpAMP 协议与厂商无关且通用（并非 OTel 专用），因此一个 OpAMP 服务端可以远程监控并管理一批不同的 agent。OpAMP 目前支持的功能包括：

- 诸如 OpenTelemetry Collector 这样的 agent，可以将其属性（例如类型与版本，或宿主操作系统的详细信息）上报给服务端（OpAMP 控制平面）。
- 服务端可向 agent 下发配置，并确保这些配置被应用（例如通过重载 agent）。
- 你可以将 agent 自身的遥测数据（日志和指标）摄入到兼容 [OTLP](https://opentelemetry.io/docs/specs/otlp/) 的可观测性后端。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OpenTelemetry 用于传输 traces、metrics、logs 等遥测数据的标准协议，是 OTel 生态中数据在应用、Collector 与后端之间流转的统一“传输层”。

- 支持 agent 的安全自动升级与降级。
- 内置连接凭据管理，包括客户端 TLS 证书的吊销与轮换。

既然我们已经大致了解 OpAMP 是什么、支持哪些功能，接下来看看它在 OpenTelemetry Collector 中是如何实现的。

在与 OTel 终端用户和 collector 贡献者的讨论中，我们发现他们希望既能把 OpAMP 作为功能有限的 collector extension 使用，也能把它作为（collector 外部的）supervisor 来实现更广泛的 OpAMP 能力。

> [!NOTE]
>
> 更深入的内容请见 [OpAMP for OpenTelemetry Collector 文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/85c75369612717542acf07ff7bd2700af80dd0d4/cmd/opampsupervisor/specification?from_branch=main)，其中描述了如何在最小化代码重复的前提下实现这两种模式。

支持两种模式的核心思路是：在 collector 中实现一个仅具备最小 OpAMP 能力集合的 extension。这个 collector extension 既可单独使用，也可用于构建一个外部 Supervisor——Supervisor 把该 extension 作为辅助，并在其实现之上补齐 OpAMP 的其余能力：

![OpAMP Supervisor](https://opentelemetry.io/blog/2023/opamp-status/opamp-supervisor.png)

让我们先仔细看看 collector OpAMP extension，然后再看 OpAMP Supervisor。

## OpAMP extension

[OpenTelemetry Collector OpAMP extension](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/16594) 将在 collector 内实现一个 OpAMP 客户端，并同时在独立模式和受监管模式下用于通过 OpAMP 管理 collector 实例。OpAMP extension 与 Supervisor 协作时的功能已在 Supervisor 的设计文档中定义：extension 主要负责向 Supervisor 提供引导信息，并传达 collector 的生效配置。

## OpAMP supervisor

OpAMP Supervisor 将作为一个独立的二进制程序存在，运行一个 OpenTelemetry Collector 实例，并实现一个 OpAMP 客户端，用于把来自 OpAMP 服务端的配置中继给 collector——具体做法是把远程配置与本地配置源合并到一个文件中，供 collector 在启动时使用。这种受监管的 collector 管理模型还允许通过 OpAMP 协议下载额外的二进制，从而下载额外文件以及对 collector 进行更新。

此外，如果 OpAMP 服务端给 Supervisor 下发了“糟糕”的配置导致 collector 无法启动，由于 Supervisor 是作为独立进程运行，它可以向 OpAMP 服务端反馈这一情况并通知其问题所在。除了实现 OpAMP 客户端外，Supervisor 还会实现一个 OpAMP 服务端，与 collector 中运行的 OpAMP extension 通信以获取 collector 的信息。我们在一份[设计文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/85c75369612717542acf07ff7bd2700af80dd0d4/cmd/opampsupervisor/specification?from_branch=main)中定义了 Supervisor 的功能，并基于它向 [opentelemetry-collector-contrib 仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/9e5f710f8d760adb80f27cfa2516538de0637037/cmd/opampsupervisor?from_branch=main) 贡献了初始实现，并创建了一份待办 issue 清单以指导后续开发。

## Kubernetes 中的 OpAMP

在 OTel 中，我们通过 [OpenTelemetry Operator for Kubernetes](https://opentelemetry.io/docs/platforms/kubernetes/operator/) 为 Kubernetes 作为计算平台提供专门支持。在此背景下，我们也在推进 Kubernetes 中的 OpAMP 支持，它将通过一个 [bridge 组件](https://docs.google.com/document/d/1M8VLNe_sv1MIfu5bUR5OV_vrMBnAI7IJN-7-IAr37JY/) 提供，并由 OpenTelemetry Operator 部署：

![OTel Operator 中的 OpAMP bridge](https://opentelemetry.io/blog/2023/opamp-status/opamp-kubernetes-bridge.png)

> [!NOTE]
>
> 目前我们尚不支持通过 Helm chart 部署，但如果你愿意为此贡献力量，欢迎参与贡献。

OpAMP bridge 是由 OTel [SIG Kubernetes Operator](https://docs.google.com/document/d/1Unbs2qp_j5kp8FfL_lRH-ld7i5EOQpsq0I4djkOOSL4/) 开发的二进制程序，负责维护 Kubernetes 集群中 OpenTelemetry Collector 资源池。bridge 作为 OpAMP operator 服务端的客户端，上报 collector 池的生效配置，并支持对 collector 池的远程配置。未来，bridge 将通过增强的状态和改进的健康检查上报更丰富的 collector 池信息。你还可以扩展 bridge 以支持 Instrumentation 资源的远程配置。bridge 的镜像已随 OpenTelemetry Operator 一起构建和发布。此外，我们正在开发一个便捷的 [Custom Resource Definition（CRD）](https://github.com/open-telemetry/opentelemetry-operator/blob/d8953ec7247c41bec4cc9dc154d272a568662c00/apis/v1alpha1/opentelemetrycollector_types.go?from_branch=main)，让你可以轻松地把 bridge 部署到 Kubernetes 集群。

## 接下来？

社区已经投入 OpAMP 开发一年多，用户对它承诺带来的机会感到兴奋。如果你能在 2023 年 11 月 6 日至 9 日期间前往美国芝加哥的 [KubeCon NA](https://opentelemetry.io/blog/2023/kubecon-na/)，欢迎到 OpenTelemetry 维护者展台找我们，或在 [Observability day](https://opentelemetry.io/blog/2023/kubecon-na/#co-located-events) 等众多可观测性相关活动中与我们碰面。我们也非常有兴趣了解非 OTel collector 的用例和需求。目前，如果你是厂商并正在实现 OpAMP 规范，请提供反馈；作为终端用户，你可以按照 [OTel 文档中的 OpAMP 条目](https://opentelemetry.io/docs/collector/management/) 中的步骤试用服务端、Supervisor 与简单 UI 的参考实现，甚至可以深入 OTel collector 中的 [Supervisor 代码（Go）](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/9e5f710f8d760adb80f27cfa2516538de0637037/cmd/opampsupervisor?from_branch=main)。

---

## 总结

**关键结论**

- OpAMP 是用于大规模管理遥测代理集群的新兴开放标准，由 Splunk 在 2022 年捐赠给 OpenTelemetry 项目
- OpAMP 协议是供应商中立且通用的（不限于 OTel），可用于远程管理各种代理（如 OpenTelemetry Collector、Fluent Bit 等）
- 此外，还介绍了通过 OpenTelemetry Operator 在 Kubernetes 环境中的 OpAMP 支持

**行文脉络**

- OpAMP extension
- OpAMP supervisor
- Kubernetes 中的 OpAMP
- 接下来？

*（本段由正文结构与核心要点自动整理。）*
