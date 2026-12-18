# OpenTelemetry Go 基于 eBPF 的自动插桩 Beta 版发布

> 原文标题：Announcing the Beta Release of OpenTelemetry Go Auto-Instrumentation using eBPF
> 原文链接：<https://opentelemetry.io/blog/2025/go-auto-instrumentation-beta/>
> 发布日期：2025-02-20

---

## 核心要点

- OpenTelemetry 社区宣布 Go 自动仪表化项目进入 Beta 阶段
- 该项目利用 eBPF 技术在运行时动态仪表化 Go 应用程序，无需修改源代码或重新编译二进制文件
- 这极大地降低了为 Go 应用采用可观测性的门槛，让开发者能够在不改动代码的情况下获得深入的应用行为洞察
- 配置通过环境变量完成，简化了部署流程

## 导读

OpenTelemetry 社区宣布 Go 自动仪表化项目进入 Beta 阶段；该项目利用 eBPF 技术在运行时动态仪表化 Go 应用程序，无需修改源代码或重新编译二进制文件；这极大地降低了为 Go 应用采用可观测性的门槛，让开发者能够在不改动代码的情况下获得深入的应用行为洞察。全文分 6 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

OpenTelemetry 社区很高兴地宣布 [OpenTelemetry Go Auto-Instrumentation 项目](https://github.com/open-telemetry/opentelemetry-go-instrumentation) 的 beta 版本发布！这一里程碑让我们离"让 Go 应用的可观测性变得简单、可访问且高效"的使命更近一步。

## 什么是 Go Auto-Instrumentation？

OpenTelemetry Go Auto-Instrumentation 允许开发者从 Go 应用中采集 traces，无需手动修改代码或重新构建二进制。通过使用 [eBPF](https://ebpf.io/) 在运行时动态插桩应用，这个项目降低了采用可观测性最佳实践的门槛，并提供对应用行为的深入洞察。

> 💡 **译注**：eBPF（extended Berkeley Packet Filter）是 Linux 内核中的可编程沙箱机制，允许在内核空间运行安全的小程序。在可观测性场景中，eBPF 可在无需修改应用源码、无需重新编译的情况下，通过挂载 uprobe/kprobe 等钩子动态采集函数调用的 trace 数据。这正是不改动 Go 代码即可获得 traces 的关键所在。

## Beta 版本的关键特性

Beta 版本提供自动插桩的基础支持，包含以下关键特性：

- **HTTP server 插桩**：使用 [`net/http` 包](https://pkg.go.dev/net/http) 时自动追踪传入和传出的 HTTP 请求，并进行 trace 上下文传播。
- **数据库插桩**：对使用 [`database/sql` 包](https://pkg.go.dev/database/sql) 的数据库查询和连接进行插桩。
- **gRPC 插桩**：轻松从 [gRPC 客户端和服务端](https://pkg.go.dev/google.golang.org/grpc) 采集遥测数据。
- **Kafka-go 插桩**：使用 [`kafka-go` 包](https://pkg.go.dev/github.com/segmentio/kafka-go) 监控和追踪 Kafka 消息。
- **可通过 OpenTelemetry Trace API 扩展**：使用 [OpenTelemetry Go Trace API](https://pkg.go.dev/go.opentelemetry.io/otel) 无缝扩展自动插桩，添加自定义 span。
- **使用环境变量配置**：通过基于环境的设置简化配置，减少代码改动。
- **符合语义约定**：产出的遥测符合最新的 OpenTelemetry 语义约定，确保与 OTel 生态兼容。

> 💡 **译注**：Trace 上下文传播（trace context propagation）指在一次请求跨越多个服务时，把 trace_id 和 span_id 等上下文信息沿调用链传递下去，使各服务产生的 span 能拼接成一条完整链路。HTTP 场景下通常通过 `traceparent` 请求头实现。

## 上手使用

上手 OpenTelemetry Go Auto-Instrumentation 非常简单！安装、配置和运行带自动插桩应用的详细说明，请查阅 [Getting Started 指南](https://github.com/open-telemetry/opentelemetry-go-instrumentation/blob/407fe957bbd8d9046ad6e29a2ab4a0731219931c/docs/getting-started.md?from_branch=main)。

要看一个完整示例，请查看 [`rolldice` 应用](https://github.com/open-telemetry/opentelemetry-go-instrumentation/tree/0ebb7f21116bfdd8e29c315efdbf359cd74bddac/examples/rolldice)。

## 通向稳定的道路

Beta 版本现已可用，项目团队正专注于准备稳定版发布。未来一年，我们将集中精力达成以下目标：

1. **用 eBPF 优化运行时插桩**

   我们将继续利用和改进 eBPF 进行动态运行时插桩，确保 Go 应用具备可靠、低开销的可观测性。这包括紧跟 Go 和 eBPF 生态的最新进展。

2. **扩展生态支持**

   Beta 版本支持有限的 Go 包和单一遥测处理管道，我们计划拓宽支持范围。我们将为更多 Go 包引入插桩，并允许用户创建自定义遥测处理管道。这一扩展将让与流行 Go 包的集成更容易，并为自定义插桩提供灵活性。

3. **与 Beyla 捐献给 OpenTelemetry 整合**

   提议中的 [Beyla 捐献给 OpenTelemetry](https://github.com/open-telemetry/community/issues/2406) 为增强 OpenTelemetry 基于 eBPF 的自动插桩能力提供了机会。如果被接受，这次捐献将帮助扩展对更多信号、协议和语言的支持，打造更全面的基于 eBPF 的可观测性解决方案。OpenTelemetry Go Auto-Instrumentation 将随这些进展演进，确保无缝协作，同时继续为 Go 应用提供健壮的追踪。

请在 [2025 目标跟踪 issue](https://github.com/open-telemetry/opentelemetry-go-instrumentation/issues/1659) 中关注我们的进展。

## 加入这段旅程

与所有 OpenTelemetry 项目一样，Go Auto-Instrumentation 的成功离不开社区。无论你是想贡献代码的开发者、希望采用该项目的公司，还是单纯对可观测性好奇，我们都欢迎你加入。

以下是参与方式：

- **试用 beta 版本**：把项目集成到你的应用中并[提供反馈](https://github.com/open-telemetry/opentelemetry-go-instrumentation/discussions/1697)。
- **贡献代码**：查看 [open issues](https://github.com/open-telemetry/opentelemetry-go-instrumentation/issues) 并在 [GitHub](https://github.com/open-telemetry/opentelemetry-go-instrumentation) 上为项目[做贡献](https://github.com/open-telemetry/opentelemetry-go-instrumentation/blob/0ebb7f21116bfdd8e29c315efdbf359cd74bddac/CONTRIBUTING.md)。
- **参与讨论**：参加我们的 [SIG 会议](https://groups.google.com/a/opentelemetry.io/g/calendar-go)和 [Slack](https://cloud-native.slack.com/archives/C03S01YSAS0) 上的讨论。

## 致谢

这个 beta 版本是全球贡献者无数小时工作的成果。感谢每一位贡献代码、文档、反馈和热情的人，让这一里程碑成为可能。

---

## 总结

**关键结论**

- OpenTelemetry 社区宣布 Go 自动仪表化项目进入 Beta 阶段
- 该项目利用 eBPF 技术在运行时动态仪表化 Go 应用程序，无需修改源代码或重新编译二进制文件
- 这极大地降低了为 Go 应用采用可观测性的门槛，让开发者能够在不改动代码的情况下获得深入的应用行为洞察

**行文脉络**

- 什么是 Go Auto-Instrumentation？
- Beta 版本的关键特性
- 上手使用
- 通向稳定的道路
- 加入这段旅程
- 致谢

*（本段由正文结构与核心要点自动整理。）*
