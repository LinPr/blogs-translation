# OpenTelemetry Go 自动插桩（基于 eBPF）发布 Beta

> 原文标题：Announcing the Beta Release of OpenTelemetry Go Auto-Instrumentation using eBPF
> 原文链接：https://www.cncf.io/blog/2025/03/03/announcing-the-beta-release-of-opentelemetry-go-auto-instrumentation-using-ebpf/
> 发布日期：2025-03-03

---

## 核心要点

- OpenTelemetry Go Auto-Instrumentation 项目进入 **Beta**，基于 eBPF 在运行时动态插桩，**不需要改代码、也不需要重新编译** Go 二进制。
- Beta 覆盖 **4 类开箱即用目标**：`net/http`（含 trace context 传播）、`database/sql`、gRPC 客户端与服务端、`kafka-go`。
- 配置全部走**环境变量**，产出的遥测遵循最新 Semantic Conventions，可与 OTel 生态其他组件直接对接。
- 仍可继续用 OpenTelemetry Go Trace API 手动补自定义 Span，自动与手动插桩共存。
- Beta 的边界很明确：只支持**有限的 Go 包**，且只有**一条**遥测处理流水线；稳定版路线图的目标是把这两项都打开。
- 路线图的第三项是 **Beyla 捐赠给 OpenTelemetry**：若被接受，eBPF 方案将从 Go 单语言扩展到更多 signal、协议和语言。

## 导读

这篇文章宣布 OpenTelemetry Go Auto-Instrumentation 从实验走向 Beta，并用一页篇幅把「现在能用什么」和「接下来做什么」讲清楚。对 Go 团队来说，它回答的是一个很实际的问题：不改代码能不能拿到分布式追踪？答案是能，前提是你的应用跑在 `net/http`、`database/sql`、gRPC 或 `kafka-go` 上。文章同时把 Beta 的短板摆在明面上——支持的包有限、只有一条流水线——并用三条路线图目标（优化 eBPF 插桩、扩展生态、接入 Beyla 捐赠）说明这些短板打算怎么补。

---

OpenTelemetry 社区很高兴宣布 [OpenTelemetry Go Auto-Instrumentation 项目](https://github.com/open-telemetry/opentelemetry-go-instrumentation)进入 Beta 版本。这个里程碑让我们离「让 Go 应用的可观测性变简单、可及、有效」这一使命更近了一步。

## 什么是 Go Auto-Instrumentation？

OpenTelemetry Go Auto-Instrumentation 让开发者无需手动修改代码、也无需重新构建二进制，就能从 Go 应用中采集 trace。它通过 [eBPF](https://ebpf.io/) 在运行时对应用做动态插桩，从而降低了采纳可观测性最佳实践的门槛，并提供对应用行为的深度洞察。

> 💡 **译注**：这里的关键词是「运行时」和「不重新构建」。传统 Go 自动插桩靠的是编译期重写（比如 `-toolexec` 包装编译命令，在源码里插入埋点），代价是构建链路要改；eBPF 走的是另一条路——在目标进程已经跑起来之后，把探针挂到用户态函数的入口和出口（uprobe / uretprobe），从参数和返回值里读信息。为什么这条路更难铺开？因为探针必须知道每个函数的具体签名和内存布局，`net/http`、`database/sql`、gRPC、`kafka-go` 的适配是一个包一个包做的，这也解释了为什么 Beta 阶段的支持范围是「有限集合」而不是「所有 Go 包」。

## Beta 版本的关键特性

Beta 版本提供了自动插桩的基础能力，包含以下关键特性：

- **HTTP 服务端插桩**：使用 [`net/http` 包](https://pkg.go.dev/net/http)时，自动追踪进入和发出的 HTTP 请求，并传播 trace context。
- **数据库插桩**：对使用 [`database/sql` 包](https://pkg.go.dev/database/sql)的数据库查询与连接进行插桩。
- **gRPC 插桩**：轻松采集 [gRPC 客户端与服务端](https://pkg.go.dev/google.golang.org/grpc)的遥测数据。
- **Kafka-go 插桩**：使用 [`kafka-go` 包](https://pkg.go.dev/github.com/segmentio/kafka-go)监控并追踪 Kafka 消息收发。
- **可通过 OpenTelemetry Trace API 扩展**：用 [OpenTelemetry Go Trace API](https://pkg.go.dev/go.opentelemetry.io/otel)无缝地为自动插桩补充自定义 Span。
- **使用环境变量配置**：以环境变量方式简化配置，减少改代码的需要。
- **遵循 Semantic Conventions**：产出的遥测符合最新的 OpenTelemetry 语义约定，确保与 OTel 生态的兼容性。

## 快速上手

上手 OpenTelemetry Go Auto-Instrumentation 很直接。关于安装、配置以及用自动插桩运行应用的详细说明，请参阅 [Getting Started 指南](https://github.com/open-telemetry/opentelemetry-go-instrumentation/blob/main/docs/getting-started.md)。

想看完整示例，可以看 [`rolldice` 应用](https://github.com/open-telemetry/opentelemetry-go-instrumentation/tree/0ebb7f21116bfdd8e29c315efdbf359cd74bddac/examples/rolldice)。

下图示意一次请求在 eBPF 自动插桩下被观测的路径：

{{< figure src="/images/posts/cncf/1132-announcing-the-beta-release-of-opentelemetry-go-auto-instrumentation-using-ebpf/01-ebpf-flow.svg"
    caption="eBPF 探针挂在用户态函数边界上读取参数与返回值，组装成 Span 后经 OTLP 发给后端；应用本身既不感知 SDK，也不需要重新编译。" >}}

## 走向稳定

Beta 版本已经可用，项目团队现在把重心放在为稳定版做准备上。接下来一年，我们会集中达成以下目标：

1. **用 eBPF 优化运行时插桩**：我们将继续借助并改进 eBPF 来做动态运行时插桩，确保 Go 应用能获得可靠、低开销的可观测性。这包括持续跟进 Go 与 eBPF 两个生态的最新进展。
2. **扩大生态支持**：Beta 版本只支持数量有限的 Go 包，且只有一条遥测处理流水线；我们计划拓宽这一支持范围——为更多 Go 包引入插桩，并允许用户创建自定义的遥测处理流水线。这一扩展会让与流行 Go 包的集成更容易，也让自定义插桩更灵活。
3. **与 Beyla 捐赠给 OpenTelemetry 的工作整合**：[把 Beyla 捐赠给 OpenTelemetry](https://github.com/open-telemetry/community/issues/2406)的提案，为增强 OpenTelemetry 基于 eBPF 的自动插桩能力提供了机会。若该捐赠被接受，它将帮助把支持范围扩展到更多 signal、更多协议和更多语言，形成一个更完整的基于 eBPF 的可观测性方案。OpenTelemetry Go Auto-Instrumentation 会与这些进展同步演进，在继续为 Go 应用提供稳健追踪能力的同时确保顺畅协作。

进度可以在 [2025 年目标追踪 issue](https://github.com/open-telemetry/opentelemetry-go-instrumentation/issues/1659)里跟进。

> 💡 **译注**：为什么「只有一条遥测处理流水线」值得单独写进路线图？因为自动插桩和手动 SDK 走的是两套数据通路。手动插桩时，你在代码里拿到 `TracerProvider`，可以随便挂多少个 Processor、Exporter；而 eBPF 方案里，Span 是在被观测进程之外生成的，配置只能通过环境变量下发给那个外部 agent。开放自定义流水线，等于让 auto-instrumentation 的产出能像普通 SDK 一样被采样、过滤、多路导出——这是它能不能进生产链路的分水岭。

## 加入这段旅程

与所有 OpenTelemetry 项目一样，Go Auto-Instrumentation 的成功取决于社区。无论你是有兴趣贡献代码的开发者、打算采纳该项目的公司，还是单纯对可观测性好奇，我们都欢迎你加入。

你可以这样参与：

- **试用 Beta**：把项目集成到你的应用中，并[提供反馈](https://github.com/open-telemetry/opentelemetry-go-instrumentation/discussions/1697)。
- **贡献代码**：查看[待解决的 issue](https://github.com/open-telemetry/opentelemetry-go-instrumentation/issues)，在 [GitHub](https://github.com/open-telemetry/opentelemetry-go-instrumentation)上[参与贡献](https://github.com/open-telemetry/opentelemetry-go-instrumentation/blob/0ebb7f21116bfdd8e29c315efdbf359cd74bddac/CONTRIBUTING.md)。
- **加入讨论**：参加我们的 [SIG 会议](https://groups.google.com/a/opentelemetry.io/g/calendar-go)，以及在 [Slack](https://cloud-native.slack.com/archives/C03S01YSAS0) 上的讨论。

## 致谢

这个 Beta 版本凝结了世界各地贡献者无数个小时的工作。感谢每一位贡献代码、文档、反馈和热情，让这个里程碑成为可能的人。

---

## 总结

- **Beta 的真实含义是「可以试、不要盲上」**：`net/http`、`database/sql`、gRPC、`kafka-go` 四个方向的追踪能开箱拿到，超出这个范围就得等或自己动手。
- **迁移成本是配置而不是代码**：环境变量驱动、无需重新编译，意味着可以在一批存量 Go 服务上灰度接入，先看数据质量再决定是否长期保留。
- **自动与手动可以共存**：自动插桩给出框架层的 Span，业务层的关键逻辑仍然用 OpenTelemetry Go Trace API 手写，两者拼成一条完整链路。
- **路线图的三件事指向同一个方向**：更多包、自定义流水线、Beyla 整合，本质都是把「Go + 单流水线」的窄口径，扩成「多语言 + 多 signal + 可编排」的通用方案。
- **现在就该盯住的是 2025 目标 issue**：稳定性承诺、性能开销数据、Beyla 捐赠的落地形态，都会在那里先出现。
