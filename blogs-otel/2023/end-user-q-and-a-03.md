# 终端用户问答系列：在 Farfetch 使用 OTel

> 原文标题：End-User Q&A Series: Using OTel at Farfetch
> 原文链接：https://opentelemetry.io/blog/2023/end-user-q-and-a-03/
> 发布日期：2023-06

---

## 核心要点

- 事实上，在当前设置下，Iris 高兴地报告说，他们从处理每秒 1,000 个 span 增长到了处理每秒 40,000 个 span！
- 有 100 个 Kubernetes 集群正在被观测，还有数千台虚拟机
- 当他们的 Collector 处理约每秒 30,000 个 span 时，有 4 个 Collector 实例，每个使用约 8GB 内存
- Farfetch 目前有 2000 名工程师，架构复杂多样，包括云原生、Kubernetes 和虚拟机，运行在三个不同的云提供商上
- 2023 年 5 月 25 日星期四，OpenTelemetry（OTel）终端用户工作组举办了 2023 年第三次终端用户问答 session

## 导读

感谢 [Rynn Mancuso](https://github.com/musingvirtual)（Honeycomb）和 [Reese Lee](https://github.com/reese-lee)（New Relic）的贡献。（全文分 6 个小节展开。）

---

2023 年 5 月 25 日星期四，OpenTelemetry（OTel）终端用户工作组举办了 2023 年第三次[终端用户问答 session](https://opentelemetry.io/community/end-user/interviews-feedback/)。由于 KubeCon Europe 我们停了一段时间，现在我们回来了！这一系列是与在生产环境中使用 OpenTelemetry 的团队的月度轻松讨论。目标是了解更多关于他们的环境、成功经验和面临的挑战，并与社区分享，以便我们共同让 OpenTelemetry 变得更棒！

这个月，我与 [Iris Dyrmishi](https://www.linkedin.com/in/iris-dyrmishi-b15a9a164/) 进行了交谈，她是 [Farfetch](https://www.farfetch.com) 的 Platform Engineer。

## 概览

Iris 非常热爱[可观测性](https://opentelemetry.io/docs/concepts/observability-primer/)和 OpenTelemetry，她对这两个主题的热爱极具感染力。

在本次 session 中，Iris 分享了：

- Farfetch 的 OpenTelemetry 之旅
- metrics 和 traces 是如何插桩的
- OpenTelemetry Collector 的部署和配置

## 问答

### 谈谈你的角色？

Iris 是一个中央团队的一员，该团队为 Farfetch 所有工程团队提供工具来监控他们的服务，包括 traces、metrics、logs 和告警。团队负责维护可观测性工具、管理与可观测性工具相关的部署，以及教育团队使用 OpenTelemetry 进行代码插桩。

Iris 最初作为软件工程师开始职业生涯，专注于后端开发。后来她转到了 DevOps 工程师角色，正是在这个角色中她通过 [Amazon CloudWatch](https://aws.amazon.com/cloudwatch/) 和 [Azure App Insights](https://azure.microsoft.com/en-ca/products/monitor) 等产品接触到了云监控。她对监控了解越多，就越发成为她的热情所在。

之后她转到另一个角色，接触到了 OpenTelemetry、Prometheus 和 Grafana，更多地涉足了可观测性领域。这个角色成为她目前在 Farfetch 角色的绝佳跳板，她已在 Farfetch 工作了一年多。

### 你是怎么听说 OpenTelemetry 的？

Iris 最初在 LinkedIn 上听说 OpenTelemetry。她当时工作的公司没有使用 [traces](https://opentelemetry.io/docs/concepts/signals/traces/)，开始探索使用 traces 的可能性并寻找 tracing 解决方案。在阅读了 OpenTelemetry 后，Iris 为她的经理创建了一个小型概念验证（POC）。虽然那个角色的 POC 没有进一步推进，但当 Iris 加入 Farfetch 后 OpenTelemetry 再次出现时，她抓住了与之合作的机会。

### Farfetch 的架构是怎样的？OpenTelemetry 如何提供帮助？

Farfetch 目前有 2000 名工程师，架构复杂多样，包括云原生、Kubernetes 和虚拟机，运行在三个不同的云提供商上。来自各处的大量信息缺乏标准化收集方式。例如，Prometheus 主要用作收集 metrics 的标准；但在某些情况下，工程师发现 Prometheus 不适合他们的需求。随着 OpenTelemetry 的引入，Farfetch 能够标准化 [metrics](https://opentelemetry.io/docs/concepts/signals/metrics/) 和 [traces](https://opentelemetry.io/docs/concepts/signals/traces/) 的收集，并使他们能够从以前无法收集信号的服务中收集[遥测信号](https://opentelemetry.io/docs/concepts/signals/)。

### 能否描述一下 Farfetch 的构建和部署流程？

Farfetch 使用 Jenkins 进行 CI/CD，有一个单独的团队负责管理。

### 你们使用什么可观测性工具？

Iris 的团队主要使用开源工具，以及一些团队创建的内部工具。在开源工具方面：

- [Grafana](https://grafana.com) 用于 dashboard
- OpenTelemetry 用于发出 traces，[Grafana Tempo](https://grafana.com/oss/tempo/) 用作 tracing 后端
- [Jaeger](https://jaegertracing.io) 在某些情况下仍用于发出 traces 和作为 tracing 后端，因为一些团队尚未完全迁移到 OpenTelemetry 来插桩 traces（[通过 Jaeger 的 OpenTracing API 实现](https://medium.com/velotio-perspectives/a-comprehensive-tutorial-to-implementing-opentracing-with-jaeger-a01752e1a8ce)）
- [Prometheus Thanos](https://github.com/thanos-io/thanos)（高可用 Prometheus）用于 metrics 收集和存储
- OpenTelemetry 也用于收集 metrics

### 谈谈 Farfetch 的 OpenTelemetry 之旅

Farfetch 是一个非常以可观测性为驱动的组织，当高层领导提出将 OpenTelemetry 引入组织的想法时，得到了全组织的压倒性支持。围绕 OpenTelemetry 面临的最大挑战是实现时机；然而，一旦 OpenTelemetry 的工作开始，每个人都拥抱了它。

### 你和你的团队是如何通过 OpenTelemetry 实现可观测性的？

当 Iris 加入 Farfetch 时，可观测性方面的大部分重大困难和挑战已经过去。当可观测性最初在组织内引入时，它对许多工程师来说是非常新颖和未知的，和所有新事物一样，存在学习曲线。

当 Iris 和她的团队承担起在整个组织中启用 OpenTelemetry 的任务时，可观测性作为一个概念已经被接受了。他们在将 OpenTelemetry 引入 Farfetch 时面临的最大挑战是确保工程师不会在工作中遇到重大中断，同时仍能从拥有 OpenTelemetry 中受益。OpenTelemetry 与他们现有可观测性技术栈中的许多工具兼容，包括 Jaeger 和 Prometheus，这有所帮助。

由于 Iris 和她的一位同事（Farfetch 的一位架构师）对 OpenTelemetry 的热情、动力和推动，Iris 自豪地分享说他们现在正在生产环境中使用 OpenTelemetry。

### 你的团队花了多长时间将 OpenTelemetry 投入生产？

Iris 和她的团队计划从 2023 年 1 月开始使用 OpenTelemetry。这包括初步调查和信息收集。到 3 月中旬，他们已将第一批组件投入生产。

他们还没有完全到位：

- 仍然在很大程度上依赖 Prometheus 和 Jaeger 分别生成 metrics 和 traces
- 并非所有应用都已使用 OpenTelemetry 插桩

尽管如此，Iris 和她的团队正在利用 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 的能力来收集和发送 metrics 和 traces 到各种可观测性后端。自从她和她的团队开始使用 OpenTelemetry 以来，他们开始插桩更多 traces。事实上，在当前设置下，Iris 高兴地报告说，他们从处理每秒 1,000 个 span 增长到了处理每秒 40,000 个 span！

### 你们目前如何收集 traces？

Traces 通过[手动和自动插桩](https://opentelemetry.io/docs/concepts/instrumentation/)的组合来收集。

一些应用通过 OpenTelemetry 手动插桩，其他一些仍使用[遗留的 OpenTracing [使用 shim](https://opentelemetry.io/docs/migration/opentracing/) 插桩。

OpenTelemetry Operator 正在被实施用于自动插桩 Java 和 .NET 代码。除其他功能外，[OTel Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/) 支持在 .NET、Java、Python 和 Node.js 中注入和[配置自动插桩](https://opentelemetry.io/docs/platforms/kubernetes/operator/automatic/#configure-automatic-instrumentation)。Iris 希望 Go 自动插桩能在不久的将来可用。要跟踪 Go 自动插桩的进展，请参见 [OpenTelemetry Go Automatic Instrumentation](https://github.com/open-telemetry/opentelemetry-go-instrumentation)。

虽然这将是一个漫长且耗时的过程，但团队的目标是让所有应用都使用 OpenTelemetry 插桩。

### 你的团队为手动插桩提供什么样的支持？

在设计上，Iris 和她的团队不插桩其他团队的代码。相反，他们提供手动插桩的文档和指南，并在适用时将团队引导至 OpenTelemetry 文档。他们还与工程师举行会议，展示插桩自己代码的最佳实践。这是一项团队运动！

### 能否分享你使用 OTel Operator 的经验？

OTel Operator 仅部分用于生产环境，目前并非所有人都能使用。Iris 和她的团队非常喜欢 OTel Operator；然而，它确实需要一些适应。Iris 和她的团队发现 [cert-manager](https://cert-manager.io/) 和 OTel Operator 之间存在紧密耦合。他们无法使用自己的自定义证书，而他们的集群中不支持 [cert-manager](https://cert-manager.io/)，所以他们发现在集群中使用 Operator 很困难。他们通过提交一个 PR 解决了这个问题——[opentelemetry-helm-charts PR #760](https://github.com/open-telemetry/opentelemetry-helm-charts/pull/760)！

她喜欢 OpenTelemetry 的一件事是，当她试图排查 Prometheus 不向 Collector 发送 metrics、因此无法从中创建告警的问题时。然后一位同事建议使用 OpenTelemetry 来排查 OpenTelemetry。

### 你或你团队或 Farfetch 的任何人开始尝试 OTel Logging 了吗？

Iris 已经尝试了一些 OTel [logging](https://opentelemetry.io/docs/concepts/signals/logs/)，主要是从 [Kafka topic](https://developer.confluent.io/learn-kafka/apache-kafka/topics/) 消费日志。这个实验还没有包括[日志关联](https://opentelemetry.io/docs/specs/otel/logs/#log-correlation)，但这是 Iris 想要进一步探索的。

由于 logs 尚未稳定，Iris 不期望 OTel logging 会很快投入 Farfetch 生产环境。Farfetch 有大量日志（比 traces 还多），所以他们不想在事情更稳定之前开始转换为 OTel logging。

> **注意**：OTel logs 的某些部分已经稳定。详情请见[规范状态摘要](https://opentelemetry.io/docs/specs/status/#logging)。

### 你们如何收集 metrics 信号？

自动插桩会发出一些 [OTLP](https://opentelemetry.io/docs/specs/otlp/) metrics；然而，大部分 metrics 仍来自 Prometheus。

团队目前使用 [Prometheus Receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/c9585747e97d1ba5a0aae3bee72eaf76438951f4/receiver/prometheusreceiver/README.md?from_branch=main) 从 [Consul](https://consul.io) 中 scrape metrics。具体来说，他们使用 Consul 获取 target 和要 scrape 的端口。[Receiver 的 scrape 配置](https://github.com/prometheus/prometheus/blob/v2.28.1/docs/configuration/configuration.md#scrape_config)与 Prometheus 中相同，因此从 Prometheus 迁移到 Prometheus Receiver 相对容易（直接迁移）。

> 💡 **译注**：Prometheus Receiver 是 OTel Collector 中的一个组件，用于接收 Prometheus 格式的 metrics 数据。由于配置语法与 Prometheus 原生配置一致，已有 Prometheus 用户可以几乎无缝地迁移到 OTel Collector。

他们还计划从 Kubernetes 收集 OTLP metrics。这通过 Prometheus Receiver 对 [OTel Operator 的 Target Allocator](https://github.com/open-telemetry/opentelemetry-operator#target-allocator) 的支持来实现。

Prometheus 目前在其他领域仍用于 metrics 收集，可能仍将保持这种方式，特别是在从虚拟机收集 metrics 时。

### 你们在观测多少个 Kubernetes 集群？

有 100 个 Kubernetes 集群正在被观测，还有数千台虚拟机。Iris 和她的团队负责在所有这些集群中管理 OTel Operator，因此也接受了 Kubernetes 培训，以便在集群上维护他们的技术栈。

### 你们是否尝试过 Kubernetes 中的任何 OTel 实验性功能？

> 这个问题指的是 Kubernetes 组件发出 OTLP traces 然后由 OTel Collector 消费的能力。更多信息请见 [Traces For Kubernetes System Components](https://kubernetes.io/docs/concepts/cluster-administration/system-traces/)。该功能目前处于 beta 阶段，首次在 [Kubernetes 1.25](https://sysdig.com/blog/kubernetes-1-25-whats-new/) 中引入。

Iris 和团队还没有尝试过这个 beta 功能。

### 你们如何部署 OTel Collector？

由于有这么多 Kubernetes 集群，拥有单个 OTel Collector 在负载和单点故障方面会成为瓶颈。团队目前每个 Kubernetes 集群有一个 [OpenTelemetry Collector agent](https://opentelemetry.io/docs/collector/deploy/agent/)。最终目标是用 [OTel Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/) 替换这些 agent，OTel Operator 允许你部署和配置 OTel Collector 并注入和配置自动插桩。

然后一切被发送到每个数据中心的中央 OTel Collector（即 [OTel Collector gateway](https://opentelemetry.io/docs/collector/deploy/gateway/)），在那里进行数据脱敏（使用 [transform processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/transformprocessor?from_branch=main) 或 [redaction processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/redactionprocessor?from_branch=main)）、数据采样（如 [tail sampling processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/tailsamplingprocessor?from_branch=main) 或 [probabilistic sample processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/probabilisticsamplerprocessor?from_branch=main)）等操作。然后将 traces 发送到 Grafana Tempo。

> 💡 **译注**：Tail Sampling（尾部采样）是一种在 trace 完整收集后根据整条 trace 的特征（如延迟、错误率等）决定是否采样的策略，相比 Head Sampling（在 trace 起点就做采样决定），它能更精准地保留有价值的 trace。OTel Collector 中的 tail sampling processor 实现了这一能力。

中央 OTel Collector 驻留在另一个仅属于 Farfetch 可观测性团队的 Kubernetes 集群上，该团队运行 Collector 和属于该团队的其他应用。

### 如果中央 Collector 故障会怎样？

团队有备用集群，如果中央 Collector 故障，将使用备用集群代替。卫星集群被配置为将数据发送到备用集群上的中央 Collector，因此如果中央集群故障，备用集群可以上线而不会中断 OTel 数据流。

拥有自动扩缩容策略以确保 Collector 有足够内存和 CPU 来处理数据负载也有助于保持系统高可用。

### 在部署 OTel Collector 时你遇到了哪些挑战？

最大的挑战是了解 Collector 以及如何有效使用它。Farfetch 非常依赖自动扩缩容，所以团队首先做的事情之一就是为 Collector 启用自动扩缩容，并调整设置以确保它能处理大量数据。

团队还大量依赖 [OTel Helm charts](https://github.com/open-telemetry/opentelemetry-helm-charts/tree/2c6541c9914ea7ad82c00884af7fc28385fd522d/charts?from_branch=main) 和 OTel 社区获取额外支持。

你们目前在 OTel Collector 上使用任何 processor 吗？

团队目前正在试验 processor，即用于数据脱敏（[transform processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/transformprocessor?from_branch=main) 或 [redaction processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/redactionprocessor?from_branch=main)），特别是当他们转向使用 OTel Logs 时，Logs 将包含他们不想传输到可观测性后端的敏感数据。但目前，他们仅使用 [batch processor](https://github.com/open-telemetry/opentelemetry-collector/blob/b3125cea266d6453df1bd48a17686f752f7d07d9/processor/batchprocessor/README.md?from_branch=main)。

> 💡 **译注**：Transform processor 使用 OTTL（OpenTelemetry Transformation Language）在 Collector 中对遥测数据进行修改，如重命名属性、删除敏感数据等。Redaction processor 专门用于脱敏，可基于规则移除或遮蔽属性值中的敏感信息。

### 你知道有哪些团队在使用 span events 吗？

> [Span event](https://opentelemetry.io/docs/concepts/signals/traces/#span-events) 在 trace 中提供额外的时点信息。它本质上是 span 内的一条结构化日志。

目前没有，但这是他们想要探索的。当可观测性团队刚成立时，对 tracing 几乎没有兴趣。随着他们开始实施 OpenTelemetry 和 tracing，他们已将 traces 提升为一等公民，现在随着工程师开始看到 traces 的相关性，它引起了工程师的兴趣。

### 你遇到过对 OpenTelemetry 抵触的人吗？

Farfetch 具有非常以可观测性为驱动的文化，可观测性团队几乎没有遇到任何反对可观测性或 OpenTelemetry 的人。一些工程师可能无所谓，但他们也不反对。

### 你或你的团队对 OpenTelemetry 做过贡献吗？

团队在架构师的带领下，最近对 OTel Operator 的证书方面做出了贡献。OTel Operator 依赖 [cert-manager](https://cert-manager.io/) 来处理证书，而不是自定义证书。他们最初提交了功能请求，但后来决定自己开发该功能，并[提交了 pull request](https://github.com/open-telemetry/opentelemetry-helm-charts/pull/760)。

## 观众提问

### 多少内存和 CPU？

当他们的 Collector 处理约每秒 30,000 个 span 时，有 4 个 Collector 实例，每个使用约 8GB 内存。

### 你们在 metrics 数据、trace 数据和 log 数据之间做关联吗？

这是目前正在探索的内容。团队正在探索通过 OpenTelemetry 实现 [traces/metrics 关联（exemplars）](https://opentelemetry.io/docs/specs/otel/metrics/data-model/#exemplars)；然而，他们发现这种关联通过他们的 tracing 后端 Tempo 更容易实现。

> 💡 **译注**：Exemplar 是将指标采样点与对应 trace 关联起来的机制，便于从指标下钻到具体请求链路。虽然 OTel 规范定义了 exemplar 标准，但部分后端（如 Tempo）也提供了自己的关联实现。

### 你是否担心最终产生、传输和收集的数据量？你如何确保数据质量？

这不是问题，因为数据量从未改变，团队知道他们能处理这些大量数据。团队只是在改变数据的生产、传输和收集方式。Iris 也认识到 trace 数据量在逐渐增加；然而，数据增长是渐进的，团队可以做好准备以处理更大的数据量。

团队非常努力地确保获得高质量数据。特别是对于 metrics，他们正在清理 metrics 数据以确保处理的是有意义的数据。如果某个团队决定大幅增加其发出的 metrics 量，会事先咨询可观测性团队以确保增长是合理的。

由于 trace 量最初较低，他们不需要担心 trace 采样。现在 trace 量正在增加，他们正在密切关注。

团队还将注意力集中在日志的数据质量和数量上，这意味着研究日志 processor 以找出适合他们需求的。最终，他们将发布一套开发团队应遵循的指南，并在公司内推广实践。

## 反馈

Iris 和她的团队在使用 OpenTelemetry 和 OpenTelemetry 社区方面有非常积极的体验。

### 文档

Iris 分享说文档有时不够清晰，需要工程师额外挖掘才能理解某个组件如何工作或应如何配置。例如，她在寻找 OpenTelemetry 的 [Consul SD 配置](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)文档时遇到了困难。话虽如此，Iris 希望为文档做贡献以帮助改进它们。

### PR 的周转时间

Iris 和她的团队对他们的 [OTel Operator PR](https://github.com/open-telemetry/opentelemetry-helm-charts/pull/760) 获得批准和合并的快速周转时间感到惊喜。

## 附加资源

我与 Iris 的完整对话可在 [YouTube](https://youtu.be/9iaGG-YZw5I) 上观看。

如果有人想继续与 Iris 交流，请在 [#otel-user-research](https://cloud-native.slack.com/archives/C01RT3MSWGZ) Slack 频道联系她！

她还将在 6 月 8 日的 [OTel in Practice](https://www.meetup.com/opentelemetry-in-practice-meetup-group/) 上演讲。

## 结语

OpenTelemetry 一切关于社区，没有贡献者、维护者和用户，我们不会走到今天。听到 OpenTelemetry 在现实中如何实施的故事只是全貌的一部分。我们重视用户反馈，鼓励所有用户与我们分享你的经验，以便我们继续改进 OpenTelemetry。

如果你有关于在你的组织中使用 OpenTelemetry 的故事想分享，我们很想听到！分享方式：

- 加入 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上的 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 加入我们每月的 [End Users Discussion Group 电话会议](https://opentelemetry.io/community/end-user/discussion-group/)
- 加入我们的 [OTel in Practice session](https://opentelemetry.io/community/end-user/otel-in-practice/)
- 报名参加我们的[每月访谈/反馈 session](https://opentelemetry.io/community/end-user/interviews-feedback/)
- 加入 [OpenTelemetry LinkedIn 群组](https://www.linkedin.com/groups/14081251)
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/368f811f81c27798a031b4c92024ecdd65cddc19/README.md?from_branch=main#submitting-a-blog-post)上分享你的故事

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [Twitter](https://twitter.com/opentelemetry) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

---

## 总结

**关键结论**

- 事实上，在当前设置下，Iris 高兴地报告说，他们从处理每秒 1,000 个 span 增长到了处理每秒 40,000 个 span！
- 有 100 个 Kubernetes 集群正在被观测，还有数千台虚拟机
- 当他们的 Collector 处理约每秒 30,000 个 span 时，有 4 个 Collector 实例，每个使用约 8GB 内存

**行文脉络**

- 概览
- 问答
- 观众提问
- 反馈
- 附加资源
- 结语

*（本段由正文结构与核心要点自动整理。）*
