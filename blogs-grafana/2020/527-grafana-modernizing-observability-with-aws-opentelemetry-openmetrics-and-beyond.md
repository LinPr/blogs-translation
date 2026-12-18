# AWS Distro for OpenTelemetry、Grafana、Prometheus、Loki、OpenMetrics 与更多：开放标准如何继续塑造现代可观测性

> 原文标题：AWS Distro for OpenTelemetry, Grafana, Prometheus, Loki, OpenMetrics, and beyond: How Open Standards continue to shape modern observability
> 原文链接：https://grafana.com/blog/grafana-modernizing-observability-with-aws-opentelemetry-openmetrics-and-beyond/
> 发布日期：2020-10-22

---

## 核心要点

- AWS 当日发布 AWS Distro for OpenTelemetry；OpenTelemetry 本身当时仍是 CNCF sandbox 项目，最大公有云厂商亲自出发行版是一个明确信号。
- OpenTelemetry 承诺把 OpenMetrics 作为一等 wire format，意味着 OTel 采集的指标可以直通 Prometheus、Cortex、Grafana Metrics Enterprise 这类基于标签的后端。
- AWS 不只给 OTel 加了 Prometheus exporter（OTel → Prometheus 方向），还实现了 Prometheus remote read-write，两个方向都打通了。
- 追踪侧：OpenTelemetry 是 OpenTracing 与 OpenCensus 的合并，Jaeger 与 OpenTracing 同源——支持 OpenTracing 的工具开箱即得 OTel tracing；Grafana 7+ 把 traces 当一等数据类型，集成 Jaeger、Zipkin、AWS X-Ray。
- Grafana Agent 是双向的：既能把 OTel 数据摄取进 Grafana Cloud，也能向兼容后端发送数据。
- 作者本人（OpenMetrics 发起人）把这一轮变化定性为「可观测性民主化」：标准争夺的不是功能，而是任何人把数据从一个后端搬到另一个后端的自由。

## 导读

这篇是 Grafana Labs 对 AWS 发布 OpenTelemetry 发行版的公开回应，但它真正讲的是一个更长期的问题：当采集端、协议、后端分属不同厂商时，靠什么保证数据可以自由流动。作者的答案是开放标准，而且他给出的证据是具体的——OpenMetrics 作为 wire format、Prometheus exporter 与 remote read-write 的双向支持、OpenTracing 与 Jaeger 的血缘。读完你能理清 2020 年这一波「标准合流」的版图：哪些环节已经通了，哪些还只是承诺，以及 Grafana Labs 在其中站在什么位置。

---

AWS 今天[宣布](https://aws.amazon.com/blogs/aws/public-preview-aws-distro-open-telemetry/)推出 AWS Distro for OpenTelemetry。这是 [OpenTelemetry](https://opentelemetry.io/) 的一个发行版，而 OpenTelemetry 本身是一个 [CNCF](https://www.cncf.io/)[sandbox](https://www.cncf.io/sandbox-projects/) 项目。这是朝向开源、云原生技术和现代可观测性的一波更广泛推进的一部分，而它们全都建立在开放标准之上。这股趋势在整个技术行业都能观察到，但在 AWS 内部，速度还在加快。考虑到 AWS 是迄今为止最大的公有云厂商，这件事本身就值得注意。

Grafana Labs 建立在开源原则之上，我们[不断演进](https://www.youtube.com/watch?v=PrXBUFXsYQY)的[商业](https://www.youtube.com/watch?v=C3-xrHOgS7E)[故事](https://www.youtube.com/watch?v=ARWT9hxzDWc)也[系于](https://www.youtube.com/watch?v=KyNOVujt7HA)开源与开放标准。

我们坚信，要为我们自己创造和塑造的软件、项目与产品，以及围绕在我们周围不断壮大的整个生态，都打造一流的体验。做出业界最好的可视化，是为了推进人类对越来越复杂的系统的理解；而这其中的核心一环，是支持一切采集、存储和分析数据的方式。

我们非常高兴看到大家对开放标准的参与度在提高。[OpenMetrics](https://openmetrics.io/) 和 OpenTelemetry 有着共同的目标：提升各种集成与后端之间的互操作性。这也是我发起 OpenMetrics 的原因，也是我们 Grafana Labs 在「对用户已经明显有益」的地方支持 OpenTelemetry 的原因。

在指标方面，OpenTelemetry 承诺把 OpenMetrics 作为一等 wire format 来支持，从而借助 Prometheus、Cortex、Grafana Metrics Enterprise 等带来的、基于标签的指标监控的巨大能力。不止如此：AWS 不仅[为 OpenTelemetry 增加了 Prometheus exporter](https://twitter.com/alolita/status/1308475876909043712)，作为从 OpenTelemetry 通往 Prometheus 风格后端的一条路径；还[最近实现了](https://twitter.com/alolita/status/1316302046962741248)使用 Prometheus [remote read-write](https://docs.google.com/document/d/1JqrU3NjM9HoGLSTPYOvR217f5HBKBiJTqikEB9UiJL0) 的能力。我有机会在与 OpenMetrics 和 OpenTelemetry 相关的场景中，与 AWS 总经理 Mark Carter 和 AWS 首席技术专家 Alolita Sharma 交流，他们对开放标准以及「把事情做成」的投入，是强烈的积极信号。

> 💡 **译注**：为什么「exporter + remote read-write」这两件事要分开说？因为它们代表两种方向相反的集成方式，缺一个都谈不上互操作。exporter 是**出口**：在 OTel 的数据模型里把指标翻译成 Prometheus 的抓取端点，适合「用 OTel 采集、用 Prometheus 后端存」；remote write / remote read 是**通道**：直接按 Prometheus 的远程协议把数据推给兼容后端、或把历史数据读回来，不需要中间再暴露一个 `/metrics` 端点。只有两条路都在，用户才不用在「用哪个 SDK」和「数据存哪里」之间做二选一——这正是开放标准真正要买的东西：把选型决策解耦。

在追踪方面，OpenTelemetry 是 [OpenTracing](https://opentracing.io/) 与 [OpenCensus](https://opencensus.io/) 的合并。[Jaeger](https://www.jaegertracing.io/) 与 OpenTracing 有着千丝万缕的联系；任何支持 OpenTracing 的东西，开箱即支持 OpenTelemetry 的追踪。我们相信 traces 作为[三大支柱](https://grafana.com/blog/2019/10/21/whats-next-for-observability/?pg=grafana-modernizing-observability-with-aws-opentelemetry-openmetrics-and-beyond&plcmt=in-text)之一，是可观测性不可或缺的部分。以至于我们团队的 [Joe Elliott 最近成为了 Jaeger maintainer](https://github.com/jaegertracing/jaeger/commit/28d62e40d2c84b4796dbb77889847f2775feb20b)。我们在 tracing 上投入很大，也会继续投入。Grafana 7+ 把 traces 当作一等数据类型支持，并集成了 Jaeger、Zipkin 和 AWS X-Ray。

最后，我们不仅能把 OpenTelemetry 数据摄取进我们的 [Cloud 产品](https://grafana.com/products/cloud/?pg=grafana-modernizing-observability-with-aws-opentelemetry-openmetrics-and-beyond&plcmt=in-text)，还能用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/getting-started/agent/?pg=grafana-modernizing-observability-with-aws-opentelemetry-openmetrics-and-beyond&plcmt=in-text) 把数据发往兼容的后端，并把它们全部可视化。

说了这么多，其实就想表达一件事：我们非常兴奋能继续参与可观测性的民主化，以及从更传统的监控产品向现代化的迁移。而云原生技术和开放标准，是这件事的核心部分。

---

## 总结

- **开放标准卖的是「可替换性」，不是功能**：真正被标准化的是数据模型与传输通道，功能仍然由各家后端自己拼；判断一个标准值不值得跟，看的是「换后端要不要改采集端」。
- **单向导出与双向通道要分清**：exporter 只解决「把 OTel 数据送进 Prometheus 风格后端」，remote read-write 才让两侧成为对等节点。前者是兼容，后者才是互操作。
- **指标比追踪成熟得更早**：文章里指标侧已经能指名道姓地说出 OpenMetrics、exporter、remote write 三件套，追踪侧还停留在「OpenTracing 生态开箱可用」的血缘论证上。
- **厂商表态要按层级读**：AWS 出 distro 是「参与」，实现 remote read-write 是「投入」，两者对用户的实际影响差一个数量级。
- 一句话：2020 年这一波的关键词不是「新协议」，而是「同一份数据可以落在任何你选的后端」。
