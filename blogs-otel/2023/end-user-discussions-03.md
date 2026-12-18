# OpenTelemetry 终端用户讨论纪要：2023 年 3 月

> 原文标题：OpenTelemetry End-User Discussions Summary for March 2023
> 原文链接：https://opentelemetry.io/blog/2023/end-user-discussions-03/
> 发布日期：2023-03-16

---

## 核心要点

- 会议采用 Lean Coffee 格式，参与者投票决定讨论主题
- 本月的热门话题包括采样、Collector 能力、仪器化和采用策略
- 采用挑战：从供应商特定方案迁移到 OTel 的策略
- Collector 相关：Azure App Services 的 gRPC 支持、健康检查、速率限制、Connectors
- 采样策略：尾采样的成本和权衡

## 导读

本文由 [Henrik Rexed](https://github.com/henrikrexed)（Dynatrace）、[Michael Hausenblas](https://github.com/mhausenblas)（AWS）、[Rynn Mancuso](https://github.com/musingvirtual)（Honeycomb）、[Adriana Villela](https://github.com/avillela)（Lightstep）和 [Pranay Prateek](https://github.com/pranay01)（SigNoz）联合贡献。（全文分 4 个小节展开。）

---

OpenTelemetry 终端用户小组会议每月召开，分别面向美洲（AMER）、欧洲/中东/非洲（EMEA）和亚太（APAC）用户。

讨论采用 [Lean Coffee 形式](https://agilecoffee.com/leancoffee/)，受邀者在[这样的 Agile Coffee 看板上](http://agile.coffee/?http_ok#3716060f-183a-4966-8da4-60daab2842c4)发布话题，与会者对自己想讨论的话题进行投票。

## 我们讨论了什么

采样和 Collector 能力继续成为关注话题，同时还有关于插桩和采用的问题。

## 讨论要点

以下是本月讨论的总结。

### OpenTelemetry Collector

#### 1 - 在 Azure App Services 中丢失 gRPC

**问：** 在查看 Azure 上 OTel Collector 的托管模型时，只支持 HTTP（用于在 Azure App Service 中运行）。丢失 gRPC 能力会有哪些风险？

**答：** 如果 Azure 支持 HTTP/2，gRPC 可能可行，因为 gRPC 本质上是 HTTP/2 之上加了一些额外复杂性的协议。建议向 Microsoft 跟进 gRPC 支持情况，因为它可能涉及非常长生命周期的连接。

#### 2 - 在线监控/synthetics

**问：** OTel Collector 是否具备做在线监控/synthetics 的能力？如果没有，是否有这方面的计划？

**答：** [health check](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/443567a6a00d7cff8cae1432a6fef655d8698e94/extension/healthcheckextension/README.md?from_branch=main) 可能是一个有用的参考。也可以看看 [HTTP check receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/443567a6a00d7cff8cae1432a6fef655d8698e94/extension/healthcheckextension/README.md?from_branch=main)。

#### 3 - Collector 发行版（distributions）

**问：** 我应该用厂商发行版还是社区 Collector 发行版？

**答：** 每个厂商发行版都会附带定制化内容，而社区 Collector 发行版会包含全部内容：receiver 和 exporter。如果你需要灵活性，应使用 OTel Collector 发行版。

#### 4 - receiver 的限流

**问：** 是否有计划在 receiver 上启用限流和熔断？想象一下有大量客户端向同一组 OTel Collector 发送遥测数据的场景。

**更多背景**：在我有为 traces、metrics 和 logs 各自的 Collector、并接收超过 100 个独立应用流量的情况下，如何做限流？即便只有一个客户产生大流量，也可能影响我 Collector 的整体健康。

**答：** 使用反向代理。需要注意的一点是，一旦数据进入 Collector，数据已经被反序列化，你已经在对 Collector 进行"消防水带"式灌入了，此时做限流为时已晚。一种方法是在配置 SDK 时加入额外的 header，这些 header 包含额外信息，有助于做负载均衡。

#### 5 - Connector

**问：** 什么是 connector？

**答：** Connector 是一种 Collector 组件，它在一条 pipeline 中作为 exporter 消费遥测信号，并在另一条 pipeline 中作为 receiver 发射信号。[在此阅读更多](https://o11y.news/2023-03-13/#opentelemetry-connectors)。

> 💡 **译注**：Connector 之所以必要，是因为 Collector 的 pipeline 按信号（traces/metrics/logs）各自独立，一条 pipeline 里的 processor 和 exporter 天然「看不见」另一条里的数据。要把 span 聚合成 metric（如 spanmetrics），或按条件把 traces 派生为 logs，就必须有一个组件同时占住上游 pipeline 的 exporter 位和下游 pipeline 的 receiver 位——这正是 connector 的位置，也解释了为什么它的配置会同时出现在两条 pipeline 声明里。

#### 6 - upstream、downstream、distro 的定义

**问：** 什么是 upstream？downstream？distro？

**答：** "upstream"（上游）和"downstream"（下游）指系统中服务或组件之间如何相互连接。请参阅[这篇文章](https://reflectoring.io/upstream-downstream/)了解它在软件不同场景下的应用。

"distro" 是 distribution（发行版）的缩写。提供 distro 的厂商列表见 [Vendors](https://opentelemetry.io/ecosystem/vendors/)。

### 采样

#### 1 - 尾部采样

**问：** 在所有有错误或长延迟的 HTTP 请求上做尾部采样，相比仅依赖头部采样，其感知到的劣势是什么？trace 采样有哪些最佳实践？尾部采样可能非常昂贵。

**答：** 一般不推荐头部采样，因为你无法用它做你想要做的 100% 的事情，但尾部采样确实昂贵。采样之所以是一个复杂话题，原因在于真的没有通用答案；此外，它还取决于你的数据分析工具提供哪些功能。例如，你有数据摄入成本还是存储成本？如果是摄入成本，你会想在数据被摄入前采样；如果是存储成本，你就得删除大量数据，所以取决于权衡。

需要考虑的一点是，你可以基于属性做尾部采样，比如 span 上是否有错误，但这确实需要更多内存。建议进一步探索：

- [OpenTelemetry 的列式数据存储](https://github.com/open-telemetry/oteps/pull/171)
- [OpAMP](https://opentelemetry.io/blog/2022/opamp/)
- 你的后端厂商的尾部采样策略
- [Uber 的论文](https://uber.com/blog/crisp-critical-path-analysis-for-microservice-architectures/)
- [尾部采样 processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/549e115b28292c164eb671618c0ec8b728b69d2a/processor/tailsamplingprocessor/README.md?from_branch=main)

### 采用、迁移与实施

#### 1 - 常见迁移挑战

**问：** 开发者迁移到 OpenTelemetry 时常见的挑战有哪些？

**更多背景：** 我们有数百个微服务需要迁移，包括一些锁定在特定厂商及其库上的大型单体系统，里面包含大量自定义追踪。为迁移而搭设 agent，就像同时运行两套不同的可观测性系统。

**答：** 一位用户分享了他们的历程：他们先从使用一个支持 OpenTelemetry 的后端开始。他们面临的两个挑战是：工程师思维方式的文化转变，以及提高对 OpenTelemetry 的认知，这些比技术挑战更大。关键是不要提出一次性大改动；从基于厂商的方案转向 OpenTelemetry 应是一个逐步的过程，而不是全面转型。

其他建议：

- 先从开发或测试环境开始，建立对软件的信任
- 选择 OTel 更成熟的语言栈，比如 Java 和 Node.js
- 为应对开发者的抵触，先从自动插桩开始是好办法

#### 2 - 起步与扩展

**问：** 从哪里开始用 OpenTelemetry 比较好？例如，从基础设施到数据采集，还是从应用开始？以及如何扩展？

**更多背景：** 我们的用例是端到端可见性；目前我们用一家厂商监控日志、指标和 traces。我们还用 RUM（real user monitoring）之类的东西。OpenTelemetry 能否做到同样的事，并且在规模上？

**答：** 这取决于你是在一个新项目中开始用 OTel，还是要重新编排一个已有或老旧项目。最好从一份过渡计划开始，确保性能影响不会太差，然后按需扩展。一个建议是从 Java OTel 插桩开始实验，因为整体性能影响可以忽略。

另一个建议是尝试用 Collector 中的 [host metrics receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/d613690dbc58780aebf40237cf66b487bd579581/receiver/hostmetricsreceiver/README.md?from_branch=main) 做基础设施监控，它覆盖了大量指标，且没有依赖。一位用户从厂商特定 agent 切换到 host metrics receiver 做基础设施监控后，CPU 使用率下降了 20%。

#### 3 - 自动插桩

**问：** 有没有办法不改代码就自动创建 spans？

**答：** 这取决于用例：

- [自动插桩](https://opentelemetry.io/docs/concepts/instrumentation/zero-code/)选项在 OTel 中正在成熟；例如 Java JAR agent 可以为应用使用的[大多数库](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/9b99a549b7e1f4b180625a2771706d7170a7e949/docs/supported-libraries.md?from_branch=main#libraries--frameworks)做插桩。[Python](https://opentelemetry.io/docs/zero-code/python/)、[.NET](https://opentelemetry.io/docs/zero-code/dotnet/) 和 [Node.js](https://opentelemetry.io/docs/zero-code/js/) 也有自动插桩。
- 如果你使用 Kubernetes，可以用 [OTel operator](https://github.com/open-telemetry/opentelemetry-operator)，它负责为部署在 K8s 上的应用做插桩。OTel Operator 也支持在可用时注入并配置自动插桩库（见上面这点）。
- 如果你用 AWS Lambda，可以看看 [OTel Lambda extension](https://github.com/open-telemetry/opentelemetry-lambda)。

#### 4 - 利用 OTel 的遥测

**问：** 是否有关于遥测指令（telecommand）标准的工作，以利用 OTel 的遥测？

**答：** 遥测指令（telecommand）是发送给远程系统、且与发送地不直接相连的系统的控制命令（引自维基百科）。可参阅[这篇论文](https://www.gsse.biz/pdfs/papers/DASIA2018-abstract.pdf)和 [OpAMP](https://opentelemetry.io/blog/2022/opamp/)。

#### 5 - 消息代理

**问：** 消息代理有哪些用例？

**答：** 物联网用例（汽车制造商）。此外还有关于消息的语义约定支持的工作正在进行。

### 更新与沟通

#### 1 - 统一查询标准

**问：** 关于即将成立的、针对可观测性数据的统一查询标准工作组，以及 KubeCon EU 上 O11y Day 的讨论，有更新吗？

**答：** CNCF 内的 Observability TAG 正在启动一个工作组，分析现存的多种查询语言并提出用例，比如你最常用的告警和诊断类型有哪些，又有哪些你希望拥有的少见模式？然后我们想看看能否在厂商之间就统一标准语言提出建议。也许是 SQL 风格？

我们将在本月底正式启动工作组；章程已开放征求意见。[在此查看](https://docs.google.com/document/d/1JRQ4hoLtvWl6NqBu_RN8T7tFaFY5jkzdzsB9H-V370A)。我们将开始参加各种会议收集反馈，第一站是 [Observability Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/observability-day/)。欢迎在 CNCF Slack 的 [#telemetry-analysis](https://cloud-native.slack.com/archives/C04LXHPDW6M) 频道参与讨论。

#### 2 - 文档与查找

**问：** 你去哪里找文档和问题答案？

**答：** 我们有很多资源，包括官方文档和 GitHub 仓库。

为帮助我们改进资源，从你作为终端用户那里收集反馈会很有帮助——你查找 OTel 信息的流程是什么？你是在 Stack Overflow 上搜索还是提问？社区正在研究有意义的方式，以便把问题索引供搜索。其中一个选项是 Stack Overflow。请通过以下任一途径分享你的回答！

## 会议纪要与录像

如需更深入了解上述话题，请查看：

- [AMER](https://docs.google.com/document/d/1p_FoGbLiDC9VPqqLblJqQtHBn3tr-aPxhu2GaIykU6k) 会议纪要
- [EMEA](https://docs.google.com/document/d/1fh4RWyZ-ScWdwrgpRHO9mnfqLSKfxUTf4wZGdUvnnUM) 会议纪要
- [APAC](https://docs.google.com/document/d/1eDYC97LfvE428cpIf3A_hSGirdNzglPurlxgKCmw8o4) 会议纪要

## 加入我们

如果你有关于在组织内使用 OpenTelemetry 的故事想分享，我们很乐意倾听！分享途径：

- 在 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上加入 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 加入我们每月的[终端用户讨论组电话](https://opentelemetry.io/community/end-user/discussion-group/)
- 加入我们的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 环节
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/954103a7444d691db3967121f0f1cb194af1dccb/README.md#submitting-a-blog-post)上分享你的故事

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [Twitter](https://twitter.com/opentelemetry) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

---

## 总结

**关键结论**

- 会议采用 Lean Coffee 格式，参与者投票决定讨论主题
- 本月的热门话题包括采样、Collector 能力、仪器化和采用策略
- 采用挑战：从供应商特定方案迁移到 OTel 的策略

**行文脉络**

- 我们讨论了什么
- 讨论要点
- 会议纪要与录像
- 加入我们

*（本段由正文结构与核心要点自动整理。）*
