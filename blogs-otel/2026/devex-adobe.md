# Adobe 的 OpenTelemetry 管道内部：规模化下的简洁之道

> 原文标题：Inside Adobe's OpenTelemetry pipeline: simplicity at scale
> 原文链接：https://opentelemetry.io/blog/2026/devex-adobe/
> 发布日期：文中未注明

---

## 核心要点

- Adobe 中心化可观测性团队构建了一套基于 OpenTelemetry 的三层 Collector 架构，在全公司范围内运行数千个 Collector 实例
- 该架构的设计哲学是：让默认路径尽可能简单，服务团队只需两行 Kubernetes 注解即可启用全链路可观测性，同时为高级用例保留扩展能力
- OTLP 是 OpenTelemetry 的原生协议，支持 gRPC 和 HTTP 传输
- Sidecar Collector → Deployment Collector：OTLP
- 中心化 Collector → 后端：根据后端类型使用 OTLP 或其他协议
- Routing Connector 是 Collector 组件，根据上下文信息将遥测数据路由到不同的导出器

## 导读

作为持续系列的一部分，Developer Experience SIG 会采访各组织在实际生产环境中部署 OpenTelemetry Collector 的真实情况，以便向更广泛的社区分享实战经验。本文介绍 Adobe——一家全球软件公司，其可观测性团队构建了一套基于 OpenTelemetry 的遥测管道，专为超大规模场景下的简洁性而设计，在公司基础设施中针对每种信号类型运行着数千个 Collector。（全文分 9 个小节展开。）

---

## 组织结构

Adobe 的中央可观测性团队负责为公司整体提供可观测性基础设施。不过，正如高级软件工程师 [Bogdan Stancu](https://github.com/bogdan-st) 所解释的，Adobe 由于历史上的多次收购，整个可观测性版图并未完全统一。一些大型产品团队拥有自己的专属可观测性团队，而中央团队则作为主要提供者。

基于 OpenTelemetry 的管道作为现有监控方案之外的新选项被引入，主要面向新应用和新部署。采用是自愿的，而非强制。已建立监控体系的现有应用并未迁移过来。

## OpenTelemetry 的采用

采用 OpenTelemetry 的决定，源于该项目能力与团队目标之间的高度契合。可观测性团队需要一套能服务于 Adobe 多样化技术栈、支持多种后端，并且对服务团队来说易于上手的方案。

> Bogdan 说：“它正好满足我们想要的一切。”

[OpenTelemetry Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/)、Collector 的组件模型，以及社区维护的 Helm Chart，共同构成了平台级可观测性方案的基石，使其能够规模化扩展，而无需每个服务团队都具备深入的 OpenTelemetry 专业知识。

## 架构：三层 Collector 管道

Adobe 的 Collector 架构采用三层设计：一个面向用户的 Helm Chart（其中包含两个 Collector）、一个由中央托管、按信号类型分别部署 Collector 的命名空间，以及可观测性后端。

![Adobe 架构图](https://opentelemetry.io/blog/2026/devex-adobe/adobe-architecture.png)

> 💡 **译注**：这里提到的“信号（Signal）”是 OpenTelemetry 中的核心概念，指 traces（追踪）、metrics（指标）、logs（日志）、profiles（性能剖析）等遥测数据类型。按信号类型隔离部署 Collector 是一种常见做法，可避免一种信号的问题影响其他信号。

下图示意 Adobe 的三层 Collector 数据流：

```
  服务团队命名空间                       中央托管命名空间                 后端
  ┌──────────────────────┐   OTLP   ┌───────────────────────┐   OTLP   ┌────────┐
  │ Pod                  │─────────▶│ metrics Collector     │─────────▶│ 后端 A │
  │ ┌──────────────────┐ │          ├───────────────────────┤          ├────────┤
  │ │ 应用容器          │ │   OTLP   │ logs Collector        │─────────▶│ 后端 B │
  │ │ Sidecar Collector│─┼─────────▶│                       │          ├────────┤
  │ └──────────────────┘ │          │ traces Collector      │─────────▶│ 后端 C │
  │ ┌──────────────────┐ │          └───────────────────────┘          └────────┘
  │ │ Deployment       │ │  routing connector 按 HTTP header 分发到不同 exporter
  │ │ Collector(可配置) │ │
  │ └──────────────────┘ │
  └──────────────────────┘
```

### 第一层：用户 Helm Chart

可观测性团队提供了一个 Helm Chart，由服务团队部署到自己的命名空间中。该 Chart 会创建两个 Collector：

**Sidecar Collector（位于应用 Pod 内）**：与应用容器一同运行，并被刻意锁定配置。服务团队无法修改其配置。它会收集所有遥测数据：metrics、logs、traces，无论团队是否选择向下游导出。该配置不可变，目的是防止因配置变更导致应用重启。

**Deployment Collector（独立部署）**：通过 OTLP 从 sidecar 接收遥测数据，并负责路由与导出。与 sidecar 不同，这个 Collector **可以**通过 Helm values 进行配置。可观测性团队提供合理的默认值，但服务团队可以自定义 exporter 并添加新的目的地。当配置变更时，只有 deployment collector 会重启；应用 Pod 及其 sidecar 不受影响。

### 第二层：托管命名空间

Deployment Collector 会把遥测数据转发到一个完全由可观测性团队管理的中央命名空间。这里的一个关键架构决策是**信号级隔离**：托管命名空间为每种遥测类型运行一个独立的 Collector deployment——一个负责 metrics、一个负责 logs、一个负责 traces。

如果某个后端被限流或开始拒绝某种信号类型的数据，其他信号仍能不受影响地继续流转。尽管要处理来自上游数千个 Collector 的流量，这些托管 deployment 通常以默认副本数运行即可，无需激进的自动扩缩容。

服务团队通过 Helm values 配置所需后端，该配置会在 OTLP 导出时设置一个 HTTP header。托管命名空间中的 Collector 使用该 header 配合 [routing connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/6aff35ab5351482a4664f29a7d5428cedcf61a92/connector/routingconnector?from_branch=main) 将遥测数据导向正确的 exporter。

> 💡 **译注**：routing connector 是 OpenTelemetry Collector 中的一种 connector 组件，可根据请求的元数据（如 HTTP header、资源属性等）把数据路由到不同的 exporter，从而实现多后端分发或按租户隔离。

### 第三层：可观测性后端

托管命名空间中的 Collector 把遥测数据导出到由可观测性团队管理的后端目的地。系统支持多种后端，团队通过 Helm Chart 的 values 文件选择目的地。

## 自动插桩：两行注解即可生效

Adobe 借助 OpenTelemetry Operator 对 OpenTelemetry 支持的各类语言进行自动插桩。Operator 被部署到每个集群，服务团队只需在 Kubernetes deployment manifest 中添加两条注解即可启用插桩：

```yaml
instrumentation.opentelemetry.io/inject-java: 'true'
sidecar.opentelemetry.io/inject: 'true'
```

> Bogdan 说：“大家在 deployment 里加两行，然后它就能用了。”

团队在 Helm values 中选择语言，其余由 Operator 处理。虽然团队可以自由添加手动 SDK 插桩——sidecar 会接受所有 OTLP 数据——但可观测性团队支持的主要路径聚焦于自动插桩体验。Operator 已能在整个部署集群中管理 sidecar 和自动插桩的规模，且没有出现问题。

这一设计哲学贯穿整个平台：让默认路径尽可能省力，同时为高级用例留出门。

## 自定义发行版与组件

Adobe 构建了自己的 OpenTelemetry Collector 发行版，只包含他们使用的组件，从而避免引入 Contrib 中不必要的依赖。这个自定义发行版是提供给服务团队的 Helm Chart 中的默认选项。不过，如果团队需要自定义发行版未包含的组件，也可以手动切换到 Contrib 发行版。

Adobe 还维护着一些自定义组件，其中最突出的是一个 extension，用于解决其链式 Collector 架构中的一个根本性难题。

### 链式 Collector 的问题

当 Collector 被串联（chained）时，错误可见性就成了问题。用户的 deployment collector 与托管命名空间 collector 之间的 OTLP 事务会在托管 collector 尝试向后端导出**之前**就以 200 响应完成。如果后端拒绝了数据，错误只会出现在托管命名空间 collector 的日志里。

> Bogdan 解释道：“用户只会看到 200。指标已导出，一切正常。这可不是我们想要的。”

为此，Bogdan 构建了一个自定义 extension，充当后端认证的熔断器。该 extension 运行在托管命名空间 collector 的 receiver 中，主动向后端发送模拟认证请求并缓存结果。如果认证失败，它会在 OTLP 事务完成之前向上游 collector 返回 401，把错误传播回用户能看到的地方。

构建这个 extension 是 Bogdan 最早的 Go 项目之一。尝试向上游贡献的经历激发了他对 OpenTelemetry 社区的更深入参与。展望未来，Bogdan 希望 Collector 能提供一种更通用的背压机制，让 exporter 的失败能沿着链式 Collector 向上游传播。

## 部署与生命周期管理

可观测性团队按季度节奏升级其 Collector 发行版和 OpenTelemetry Operator。升级中出现的问题很少见。

当 Helm Chart 更新时，服务团队会在下次部署时采用新的 Collector 版本。不过，可观测性团队遇到了一个 Operator 与旧版 Collector 之间的兼容性挑战：当 Operator 升级时，它可能会修改 `OpenTelemetryCollector` 自定义资源以符合新的配置预期。如果某个服务团队运行的是显著较旧的 Collector 版本，这些改动可能不兼容，导致 Collector 无法启动。

解决方案很直接——升级 Collector 即可修复——但对于那些 Collector 在自身未做任何改动的情况下突然失效的团队来说，这确实造成了困惑。

### 应对组件废弃

随着 OpenTelemetry 演进，Adobe 的部署也经历了组件废弃的历程。团队最初使用 routing processor 根据 HTTP header 将遥测数据导向不同后端，但在该 processor 被废弃后，迁移到了 routing connector。

虽然迁移需要投入工作，但团队认为这是与一个快速演进的项目打交道时可以预期的一部分。

> Bogdan 解释道：“这是我们已知的风险，整个 OpenTelemetry 版图都在不断变化，如果我们把‘快速发展’称为问题的话，收益远大于‘问题’。”

## 运行良好的部分

整体体验是积极的。Collector 的组件模型、通过 Operator 实现的自动插桩体验，以及基于 Helm Chart 的部署模型，都稳定可靠。平台即插即用的特性——团队从零到具备完整可观测性只需极简配置——受到了采用团队的好评。

## 给他人的建议

基于 Adobe 构建平台级可观测性管道的经验：

- **把 OpenTelemetry 当作平台来构建**：不要期望它开箱即用解决所有问题。它被设计为可扩展、可定制，以适应你的具体需求。
- **不要害怕构建自定义组件**：Collector 的架构让你可以方便地构建符合自身需求的 extension。
- **为用户简洁性而设计**：让默认路径尽可能省力。使用你平台的团队并不是可观测性专家。
- **在链式 Collector 中规划错误可见性**：OTLP 事务成功并不等于端到端交付成功。要考虑错误如何呈现给用户。

## 下一步

Adobe 的故事展示了中央可观测性团队如何在一个大型且多元化的组织中提供可扩展、自助式的 OpenTelemetry 管道。通过结合 Operator、Helm Chart、sidecar 和按信号分离的 Collector deployment，他们打造了一个平台：服务团队以极小成本获得可观测性，而可观测性团队仍掌控中央基础设施。

我们将继续分享这样的故事，展示不同组织如何在生产环境中应对运行 OpenTelemetry 的挑战。

你有自己的 OpenTelemetry 故事想分享吗？欢迎加入 CNCF [#otel-devex](https://cloud-native.slack.com/archives/C01S42U83B2) Slack 频道。我们很想了解你如何使用 OpenTelemetry，以及我们如何一起持续改进开发者体验。

---

## 总结

**关键结论**

- Adobe 中心化可观测性团队构建了一套基于 OpenTelemetry 的三层 Collector 架构，在全公司范围内运行数千个 Collector 实例
- 该架构的设计哲学是：让默认路径尽可能简单，服务团队只需两行 Kubernetes 注解即可启用全链路可观测性，同时为高级用例保留扩展能力
- OTLP 是 OpenTelemetry 的原生协议，支持 gRPC 和 HTTP 传输

**行文脉络**

- 组织结构
- OpenTelemetry 的采用
- 架构：三层 Collector 管道
- 自动插桩：两行注解即可生效
- 自定义发行版与组件
- 部署与生命周期管理
- 运行良好的部分
- 给他人的建议

*（本段由正文结构与核心要点自动整理。）*
