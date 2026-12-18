# OpenTelemetry 最佳实践：OpenTelemetry 上手指南

> 原文标题：OpenTelemetry best practices: A user's guide to getting started with OpenTelemetry
> 原文链接：https://grafana.com/blog/opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry/
> 发布日期：2023-12-19

---


## 核心要点

- 除非你有独特的用例或环境中的系统要求另做处理，否则应当使用 W3C Trace Context 规范
- %3Aquality(90)%2F&w=3840&q=75)
- 如果你刚接触 OpenTelemetry，这是一个非常适合早期就采用的方法论，能帮你建立统一的框架
- 减少采集的数据量，节省存储与带宽成本
- 提升性能，因为需要处理与传输的数据更少

## 导读

如果你点开了这篇文章，那你很可能要么正在考虑开启 OpenTelemetry 之旅，要么已经走在路上。随着 OpenTelemetry 采用率的增长 —— 不仅在可观测性社区中，也在 Grafana Labs 内部和我们的用户之间 —— 我们经常收到关于如何最好地实施 OpenTelemetry 策略的问题。（全文分 12 个小节展开。）

---

Grafana Labs 完全投身于 OpenTelemetry，在我们的开源项目与产品中内建兼容性，同时积极参与 OTel 社区。

过去一年里，我们在 OpenTelemetry 上的两个主要关注点是[与 Prometheus 的互操作性](https://grafana.com/blog/2023/07/20/a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)和[插桩 SDK](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)。我们还在 OTel Collector 中贡献了对 Prometheus native histogram 的支持。事实上，Grafana Labs 是唯一一家同时在这两个项目中都是主要贡献者的公司（Prometheus 第一大企业贡献者，OTel 前十大贡献者）。

下面是我们基于常见问题、高频讨论话题以及自身经验整理出的 OpenTelemetry 最佳实践汇编。希望你能在其中找到一些在整个实施过程中值得留意的技巧与提示。

## OpenTelemetry 插桩

*TL;DR：先用自动插桩起步。*

自动插桩被设计为覆盖尽可能多的使用场景，所以它不会总是提供专门的信息（例如你自研的专有 IP 或业务代码）。如果你拿不准，就从自动插桩开始；如果发现有缺失，再考虑在细节不足的地方补充手动插桩，并把不需要的部分去掉。

你可以进一步了解 [Grafana 面向 .NET 的自动插桩](https://grafana.com/blog/2023/11/16/the-grafana-opentelemetry-distribution-for-.net-optimized-for-application-observability/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)与 [Grafana 面向 Java 的自动插桩](https://grafana.com/blog/2023/11/16/the-grafana-opentelemetry-distribution-for-java-optimized-for-application-observability/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)。

## 先初始化 OpenTelemetry

*TL;DR：确保你真正采集到了想采集的一切。*

你应该始终在使用任何需要被插桩的库之前，初始化 OpenTelemetry 以及应用前置部分定义的任何变量。否则你根本找不到需要的 span。

在自动插桩的情况下，这意味着要把相关的 OpenTelemetry 框架加入代码（例如在 Java 中，就是把 OpenTelemetry JAR 文件与你的应用一起包含进去）。

在手动插桩的情况下，这意味着把 OpenTelemetry SDK 库导入你的代码。

> 提示：说到手动插桩 —— 别忘了结束你的 span！一个 span 应当始终有开始和结束。

## OpenTelemetry 属性的生成

*TL;DR：确保你的数据一致且有含义。*

总的来说，你应当只包含与该 span 所代表的操作相关的属性。例如，如果你在追踪一个 HTTP 请求，可以包含请求方法、URL 和响应状态码等属性。

如果你不确定某个属性是否该加，宁可谨慎一点、先不加。之后需要时你随时可以补充更多属性！

### OpenTelemetry 属性的该做与不该做

- **不要**把指标或日志作为属性塞进 span。让每种遥测类型做好它最擅长的事。
- **不要**使用冗余属性。没必要放五个不同属性都用来表示服务名。这只会让最终用户困惑，还会增加 span 体积的字节数。
- **要**在考虑添加哪些属性时，只着眼于服务流程以及当前 span 上下文中正在发生的事情。

### 使用 OpenTelemetry 语义

*TL;DR：语义就是正道。*

OpenTelemetry [语义约定](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/README.md)提供了一套通用词汇来描述不同类型的实体（属性与资源），这有助于确保你的数据一致且有含义。如果你刚接触 OpenTelemetry，这是一个非常适合早期就采用的方法论，能帮你建立统一的框架。

说到框架，在命名属性与资源时，优先使用描述性名称，避免生僻的缩写或首字母缩写词。为大小写、格式（例如加后缀还是前缀）以及标点建立统一风格。

## 关联 OpenTelemetry 数据

*TL;DR：对指标、日志、trace 的用例要有策略、也要务实，生成正确的遥测类型来回答问题。*

确保你能够无缝地关联这些数据，这样无论数据存在哪个后端，你都能跳到正确的数据。例如，在你插桩的应用日志中记录 traceID，并充分利用元数据。更多策略请读[这篇文章](https://grafana.com/blog/2020/03/31/how-to-successfully-correlate-metrics-logs-and-traces-in-grafana/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)！

## OpenTelemetry 批处理

*TL;DR：按大小或时间对遥测数据做批处理并压缩，以便更快地查询数据。*

批处理，还是不批处理？这又是一个「取决于用例」的答案。一般来说，批处理更被推荐，因为它能减少网络开销，并让你更容易规划资源消耗；不过批处理器会给数据增加一些处理时间，从而拉长从数据产生到可查询之间的延迟。

如果你的应用需要近乎实时的查询，那对这个应用使用简单的处理流程、对其他应用做批处理可能是最好的选择。但即便做了批处理，数据的处理速度也是极快的，所以这大概率不会影响大多数人！

## OpenTelemetry 中的采样

*TL;DR：找到适合你用例的采样策略。*

采样很可能是个好主意，但这取决于你的用例。虽然 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 完全有能力存储全保真的 trace 数据，但到某个点时它可能成为成本问题，或根据吞吐量成为摄取量问题。

对你来说最佳的采样策略取决于系统的具体需求。可能需要考虑的因素包括：正在产生的数据量、系统的性能要求，以及遥测消费方的具体需求。没有一刀切的解决方案，你需要做实验来找到最适合自己的策略。

### OpenTelemetry 采样：优点

- 减少采集的数据量，节省存储与带宽成本
- 提升性能，因为需要处理与传输的数据更少
- 过滤噪音，聚焦系统的特定部分

### OpenTelemetry 采样：缺点

- 给数据引入偏差，因为并非所有数据都被采集
- 排查问题可能更困难，因为问题的完整上下文可能不可得
- 实施与管理可能较难，因为需要仔细考虑系统的具体需求

在许多情况下，带远程控制的 head sampling 配合概率式 tail sampling 已能覆盖大多数用例。不同策略请读我们的[《trace 采样入门》](https://grafana.com/blog/2022/05/11/an-introduction-to-trace-sampling-with-grafana-tempo-and-grafana-agent/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)。

## Span 事件

*TL;DR：充分利用你的 trace 数据。*

Span 事件用于记录任意单个 span 期间发生的、有意思且有意义的事件。一个 span 总是有开始和结束 —— 想想用户点击「结账」这个动作 —— 它会记录从开始（点击）到结束（页面加载完成）。而事件是一个单一时间点，例如一条错误消息，或记录页面何时变为可交互。自动插桩会为你把相关信息采集到 span 事件里。例如在自动插桩的 Java 应用中，所有异常都会自动记录到 span 的 event 字段中。

## 上下文传播

*TL;DR：确保在需要的时间和地点拿到正确的数据。*

虽然可以手工传播上下文，但更好的做法是让插桩库替你处理。对大多数 OpenTelemetry SDK 来说，如果使用自动插桩，HTTP 与 gRPC 通信都会包含 propagator。除非你有独特的用例或环境中的系统要求另做处理，否则应当使用 [W3C Trace Context 规范](https://www.w3.org/TR/trace-context/)。

### 在适用处使用 baggage

Baggage 使用 HTTP header 在 span 之间传播键值对，适用于那些更下层的 span 可能无法获得的数据。以源 IP 为例：这个数据在事务的第一个服务中可能是可得的，但除非你指定把它继续传播给其余 span，后面那些服务就无法访问它。当你使用 baggage 时，你就能基于存为 baggage 的值，给后续 span 添加属性。

## Span 指标与 service graph connector

*TL;DR：始终利用 span 指标来轻松分析 RED 数据！*

Span 指标让你基于 span 数据的聚合进行查询、分析并构建自定义可视化，形式是随时间变化的请求速率、错误率与时长（RED 指标）。

在全托管的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 平台中，span 指标与 service graph 指标可以从你摄取的 trace 自动生成。这与 OpenTelemetry 通过这些 connector 提供的能力相同，你当然也可以在 Collector 侧实现生成，或按偏好使用 Flow 模式的 Grafana Agent。这不重要 —— 重要的是 span 指标必须在某个地方被生成出来！

你可以在 GitHub 上进一步了解如何配置 Collector 中的 [span metrics connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/connector/spanmetricsconnector/README.md)与 [service graph connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/connector/servicegraphconnector/README.md)。

你也可以参考我们的文档，了解 [metrics generator](https://grafana.com/docs/tempo/latest/metrics-generator/service_graphs/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text#how-they-work)与 [span 指标](https://grafana.com/docs/tempo/latest/metrics-generator/span_metrics/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)的生成在 Grafana Cloud 中如何工作。还可以看看我们关于[用 Grafana Tempo 生成即时 RED 指标](https://grafana.com/blog/2023/12/07/traces-to-metrics-ad-hoc-red-metrics-in-grafana-tempo-with-aggregate-by/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)的文章。

> ### 生成 RED 指标的几种选择
>
> 在 Grafana Cloud 中，指标基于摄取的 span 生成。如果在 Grafana Agent 或 OpenTelemetry Collector 中使用了任何形式的 tail sampler，那么那些未被采样的 trace 的 span 会在摄取前被丢弃。以使用 10% 概率采样器为例，这意味着你只会看到整个 trace 资产 10% 的指标。这显然会极大影响观测到的生成指标，而且如果对错误、延迟等做了采样，这些指标可能就没用了（不过 Tempo 与 Grafana Cloud Traces 确实提供了一个选项，可以按比例放大 span 数值，使其具备代表性）。
>
> Grafana Agent（以及配置正确的 OTel Collector pipeline）是在 tail sampling 发生之前从 span 生成指标的。因此，在这些 Collector 中依赖可以发送到 Grafana 的本地指标生成，仍能准确反映采样前的全部 trace。这让你即便在做采样时也能得到准确的指标活跃序列数。
>
> *注：这不包括 head sampling。Head sample 在导出前就被应用代码丢弃，永远不会到达 Agent/Collector！*

## OpenTelemetry 架构

*TL;DR：用 Collector！*

无论你选择 Grafana Agent 发行版还是 OpenTelemetry Collector，它都能让你在存储前对数据做批处理、压缩、修改与转换。作为集中式代理，这种部署还提供了一个集中管理密钥的单一位置。

借助 Collector 提供的全部灵活性，你可以实现的用例无穷无尽。即便你现在脑子里还什么都没想，部署一个 Collector 从长远看几乎肯定对你有利。通常我们建议：**只有在测试或小规模开发场景下，才直接发送到 OTLP endpoint**。

最终的架构大致长这样：

OpenTelemetry Collector 通用架构图

如果你对 Collector 仍有疑问，请看看我们最近的文章[《你需要 OpenTelemetry Collector 吗？》](https://grafana.com/blog/2023/11/21/do-you-need-an-opentelemetry-collector/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)。

### OpenTelemetry Collector 的部署架构

在决定生产架构时需要考虑很多因素。想了解不同的部署选项，请参考我们关于[用例](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/architecture/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)的文档。

## 使用 exporter

*TL;DR：确保把数据发到某个地方。*

所以你的 Collector 已经跑起来了？在 Grafana Agent 或 OpenTelemetry Collector 中使用一个或多个 exporter，把数据发送到后端，或输出到控制台用于排查。如果你在做测试或积极开发，为什么不两个都用？这两种选项都支持使用多个 exporter，所以你可以在 Collector 中组合使用厂商专用 exporter 与日志 exporter。

> **提示：了解你的限制** 在 Grafana Tempo 中，围绕 trace/span 与属性大小设置了一些默认限制。
>
> 属性值最大长度：2046 最大 trace 大小：50mb
>
> 我们还遵循 [OpenTelemetry 规范](https://OpenTelemetry.io/docs/specs/otel/common/)实现了默认限制。

## 用 Grafana Cloud 充分释放你的 OpenTelemetry 数据价值

Grafana Cloud 是开始高效地可视化、查询并关联 OpenTelemetry 数据的最省事方式。通过启用[Application Observability](https://grafana.com/blog/2023/11/14/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text) —— 它兼容 OpenTelemetry 与 Prometheus —— 你将拥有一套与 OpenTelemetry 数据原生集成的预置 Grafana dashboard。开箱即用的 dashboard 固然好，但有时你可能想自己动手。下面只是一个示例，展示如何基于你的 OpenTelemetry trace 与 span 指标构建自定义 dashboard。

%3Aquality(90)%2F&w=3840&q=75)

如果你在使用 Grafana Cloud，还可以跳出固有思维，把 OpenTelemetry 数据与其他特性结合起来。例如，用 [Grafana Machine Learning](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)来发现你的应用是否在按日期、时段或季节性预期值之外出现了请求异常增长，这不是很棒吗？

想进一步了解 OpenTelemetry 与 Grafana Cloud，请阅读我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-opentelemetry/?pg=opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace、dashboard 等等最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

下图把上面这些建议串成一条数据通路的层次模型：

```
  ┌─ 应用层 ────────────────────────────────────────────────┐
  │  先初始化 OTel SDK/Agent，再加载被插桩的库                 │
  │  auto-instrumentation ──▶ manual instrumentation（补细节）│
  │  属性：只用相关属性，遵循 Semantic Conventions             │
  └────────────────────────┬────────────────────────────────┘
                           │  W3C Trace Context + Baggage 传播
                           ▼
  ┌─ 中间层：Collector / Grafana Agent ─────────────────────┐
  │  receiver ──▶ processor(batch / memory_limiter / attrs)  │
  │        ┌──────────────┴──────────────┐                   │
  │        ▼                             ▼                   │
  │  connector: spanmetrics    connector: servicegraph       │
  │  （在 tail sampling 之前生成指标）                        │
  └────────────────────────┬────────────────────────────────┘
                           │  exporter（可多个并存：后端 + console）
                           ▼
  ┌─ 后端 ──────────────────────────────────────────────────┐
  │  Tempo（trace） / Mimir 或 Prometheus（指标） / Loki（日志）│
  │  Grafana：在一个界面里关联 traces ↔ metrics ↔ logs        │
  └─────────────────────────────────────────────────────────┘
```

三层之间最容易被忽略的是中间层：它既是统一的改写与脱敏位置，也是让 RED 指标不受 tail sampling 影响的关键。

> 💡 **译注**：head sampling 与 tail sampling 的分界点决定了采样的「可观测代价」。head sampling 在 trace 出生时就决定去留，此时 Collector 还没见过这条 trace，因此被丢弃的部分连指标都不会留下；tail sampling 则在 Collector 里等整条 trace 收齐后再判断，所以 span metrics connector 有机会在丢弃前先统计一遍 —— 这就是文中强调「靠 collector 本地生成指标仍能反映采样前全貌」的原因。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、dashboard 等等最省事的方式。我们提供慷慨的永久免费套餐与适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 除非你有独特的用例或环境中的系统要求另做处理，否则应当使用 W3C Trace Context 规范
- %3Aquality(90)%2F&w=3840&q=75)
- 如果你刚接触 OpenTelemetry，这是一个非常适合早期就采用的方法论，能帮你建立统一的框架

**行文脉络**

- OpenTelemetry 插桩
- 先初始化 OpenTelemetry
- OpenTelemetry 属性的生成
- 关联 OpenTelemetry 数据
- OpenTelemetry 批处理
- OpenTelemetry 中的采样
- Span 事件
- 上下文传播

*（本段由正文结构与核心要点自动整理。）*
