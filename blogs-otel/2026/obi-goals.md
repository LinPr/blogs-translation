# OpenTelemetry eBPF Instrumentation 2026 年目标

> 原文标题：OpenTelemetry eBPF Instrumentation 2026 Goals
> 原文链接：https://opentelemetry.io/blog/2026/obi-goals/
> 发布日期：文中未注明

---

## 核心要点

- OBI 提供零代码可观测性，使用 eBPF 技术在内核层面捕获遥测数据，无需修改应用代码
- 低开销：通常 <1% CPU/内存开销
- 多语言支持：自动检测语言运行时（Go、Java、Python、Node.js、Ruby、.NET 等）
- OBI 将采用 OpenTelemetry 声明式配置标准
- 零侵入：无需修改应用代码或重新部署

## 导读

随着 2026 年的开始，[OpenTelemetry eBPF Instrumentation](https://opentelemetry.io/docs/zero-code/obi/) SIG 聚在一起制定了今年雄心勃勃的路线图。我们的重点是实现生产就绪和稳定的 1.0 发布，同时扩展协议和语言支持以覆盖更多用例。我们还在加强与 OpenTelemetry API 和 SDK 的集成，以支持混合插桩方式。对于 OBI 新手，请查看上面的文档链接，了解使用 eBPF 的零代码可观测性。（全文分 3 个小节展开。）

---

> 💡 **译注**：OBI（OpenTelemetry eBPF Instrumentation）是 OpenTelemetry 的零代码插桩项目，利用 eBPF（extended Berkeley Packet Filter）在内核级别采集遥测数据，无需修改应用代码。eBPF 是一种可在 Linux 内核中运行沙盒程序的技术，常用于网络、安全与可观测性场景。

## 目标

以下是 2026 年优先事项概览及支持每项倡议的关键贡献者。

### 稳定的 1.0 发布

- 跟踪 Issue：[#1133](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1133)
- 赞助者：[@MrAlias](https://github.com/MrAlias)

实现稳定的 1.0 发布是我们 2026 年的旗舰目标。这一里程碑代表 OBI 已准备好投入生产部署，是所有其他倡议的基础。通往 1.0 的路径聚焦三个关键领域：全面文档、配置标准化和生产就绪验证。

我们正在为所有配置选项构建完整文档，包括 JSON Schema 定义，以支持现代编辑器中的校验和自动补全。随着 OpenTelemetry 社区稳定[声明式配置标准](https://github.com/orgs/open-telemetry/projects/38)，OBI 将采用这些标准以确保整个 OpenTelemetry 生态中的配置一致性。这包括支持按服务和按进程配置，允许在复杂环境中对遥测采集进行细粒度控制。

1.0 发布还包括采用遥测 schema、全面的版本说明以及达到目标测试覆盖率阈值。这些投入确保 OBI 可以自信地部署在对可靠性和稳定性至关重要的生产环境中。

### 扩展协议支持

- 跟踪 Issue：[#1134](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1134)
- 赞助者：[@marctc](https://github.com/marctc)、[@NimrodAvni78](https://github.com/NimrodAvni78)

虽然 OBI 目前支持 HTTP、gRPC 和 SQL 协议，但现代应用依赖多样化的通信模式生态。本目标扩展 OBI 的协议覆盖，包括消息系统、NoSQL 数据库和云服务 SDK。

在消息系统方面，我们正在增加对 MQTT、AMQP、NATS 和 Redis pub/sub 的支持，为事件驱动架构和异步通信的微服务提供可观测性。在数据库方面，我们扩展对 MongoDB 的支持，包括压缩和对旧版本的支持。我们还在增强 gRPC 插桩，提供完整的上下文传播支持。

或许最重要的是，我们正在为 Google Cloud、AWS 和 Azure 的云服务 SDK 进行插桩。这将提供对云 API 调用的可见性，帮助团队了解应用与云基础设施的交互，并识别分布式云原生系统中的性能瓶颈。

### 支持 .NET

- 跟踪 Issue：[#1136](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1136)
- 赞助者：[@rafaelroquetto](https://github.com/rafaelroquetto)

.NET 是 OBI 需要全面支持的最后几个主要语言生态之一。早期测试在 .NET 9 及更高版本上显示了有希望的结果，我们正专注于在整个 .NET 生态中扩展和验证这一支持。

我们的工作包括确定支持的版本范围，包括现代 .NET（版本 8+）和 .NET Framework（版本 4.x 和 3.5 SP1），并确保上下文传播在所有支持版本上可靠工作。我们正在构建全面的集成测试来验证分布式追踪和 RED metrics（Rate、Errors、Duration）采集，确保 .NET 应用获得与其他支持语言同等水平的可观测性。

这一扩展对于拥有大量 .NET 投入的企业尤为重要，为他们提供与现有 OpenTelemetry 基础设施无缝集成的零代码可观测性。

### 与 OTel API/SDK 的混合插桩

- 跟踪 Issue：[#1140](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1140)
- 赞助者：[@grcevski](https://github.com/grcevski)

许多组织正在采用混合插桩方式，将零代码 eBPF 插桩与使用 OpenTelemetry API 和 SDK 的手动插桩结合。本目标确保这些方式无缝协作，提供附加价值而非冲突或重复遥测。

我们正在开发 OBI 包装 SDK 生成的 trace 的能力，确保请求计时信息无论插桩来源如何都保持准确。我们还在致力于 OBI 和 SDK 遥测之间的一致标记、引用任一来源 trace 信息的 metric exemplar，以及将手动插桩与自动插桩结合的能力（在 Go 已有能力基础上扩展到所有支持的语言）。

这种混合方式在逐步采用可观测性时尤为有价值：团队可以从零代码 eBPF 插桩开始获得即时可见性，然后为业务特定洞察添加手动插桩，无需在两种方式间二选一。

### 其他重点领域

除以上四大目标外，我们还优先推进若干支撑性倡议，以加强 OBI 与更广泛 OpenTelemetry 生态的集成。我们正在将网络属性与 [OpenTelemetry 语义约定](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1092)对齐，并将所有语义约定使用更新到[最新版本](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1135)。我们还在构建一个以 OBI 为 receiver 的 [OpenTelemetry Collector 发行版](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1157)，与 [OpenTelemetry eBPF profiler](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1137) 集成以实现统一可观测性，并直接从 OBI 提供[运行时指标](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues/1139)。完整的 2026 年目标列表请查看我们的[完整路线图](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues?q=is%3Aissue+is%3Aopen+label%3A%22goal%3A+2026%22)。

> 💡 **译注**：RED metrics 是一种常用于服务监控的指标模型，分别代表 Rate（请求速率）、Errors（错误率）和 Duration（延迟）。receiver 是 Collector 中接入数据的组件类型，这里指 OBI 作为 Collector 的数据接收器。

## 参与讨论

这些目标代表了我们基于社区反馈和项目成熟度确定的优先事项。我们很想知道这些领域是否覆盖了你的用例，或你是否看到了我们应考虑的缺口。你的输入有助于塑造 OBI 的发展，确保我们在构建对真实部署最重要的功能。

参与方式：

- **跟踪进展**：关注我们的 [2026 路线图项目看板](https://github.com/orgs/open-telemetry/projects/187/views/1)了解我们的工作
- **分享反馈**：在 [epic issue](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22goal%3A%202026%22%20label%3Aepic) 或任何 2026 年目标下评论你的问题、建议或用例
- **参与讨论**：参加我们的[每周 SIG 会议](https://github.com/open-telemetry/community?tab=readme-ov-file#sig-ebpf-instrumentation)，在 [CNCF Slack](https://slack.cncf.io) 的 [#otel-ebpf-instrumentation](https://cloud-native.slack.com/archives/C06DQ7S2YEP) 频道联系，或[发起讨论](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/discussions)
- **贡献代码**：查看[开放 issue](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/issues)，帮助构建零代码可观测性的未来

## 致谢

OBI 在迈向生产就绪方面的进展，是来自全球多供应商社区贡献者协作的结果。感谢每一位贡献代码、文档、测试、反馈和热情使这一项目成为可能的人。我们期待与社区合作实现这些目标，为 OpenTelemetry 生态带来生产就绪的零代码可观测性！

---

## 总结

**关键结论**

- OBI 提供零代码可观测性，使用 eBPF 技术在内核层面捕获遥测数据，无需修改应用代码
- 低开销：通常 <1% CPU/内存开销
- 多语言支持：自动检测语言运行时（Go、Java、Python、Node.js、Ruby、.NET 等）

**行文脉络**

- 目标
- 参与讨论
- 致谢

*（本段由正文结构与核心要点自动整理。）*
