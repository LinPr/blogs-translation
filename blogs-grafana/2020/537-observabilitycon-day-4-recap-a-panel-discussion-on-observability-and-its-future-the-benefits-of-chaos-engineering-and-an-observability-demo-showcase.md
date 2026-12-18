# ObservabilityCON 第四天回顾：可观测性（及其未来）圆桌、Chaos Engineering 的价值，以及可观测性 Demo 展演

> 原文标题：ObservabilityCON Day 4 recap: a panel discussion on observability (and its future), the benefits of Chaos Engineering, and an observability demo showcase
> 原文链接：https://grafana.com/blog/observabilitycon-day-4-recap-a-panel-discussion-on-observability-and-its-future-the-benefits-of-chaos-engineering-and-an-observability-demo-showcase/
> 发布日期：2020-10-31

---

## 核心要点

- 圆桌嘉宾一致认为可观测性不该属于某个部门：它要遍布整个组织，而且越快让人看到价值，采用速度越快。
- 关于「是否该收敛到单一可观测性平台」，分歧明确：Grafana Labs 的 Christine Wang 说不行——多数公司用 Prometheus、Cortex 这类开源软件满足 80% 需求，剩下 20% 交给专门的商业平台。
- 对 2021 年的预测集中在四点：高基数数据支持变多、组织里出现「可观测性实习生」这类专职岗位、开源与闭源平台趋同、插桩最终内建进编程语言。
- Chaos Engineering 的核心价值是「提前暴露已经存在的隐性故障」，且必须先小范围做实验、再逐步扩大爆炸半径，最好在开发阶段就引入。
- Demo 展演覆盖四个 Enterprise 插件方向：Loki 做日志、ServiceNow 做告警与工单联动、Wavefront 看 Kubernetes、New Relic 接入 APM，共同点是「在同一块 dashboard 上并排看多种数据」。
- Loki 省钱的根本原因是不做全量索引，只索引 label 字段，再用 LogQL 在缩小后的范围内做暴力扫描。

## 导读

这是 ObservabilityCON 2020 最后一天的回顾，内容是三场性质完全不同的环节：一场关于可观测性走向的圆桌、一场关于 Chaos Engineering 的方法论演讲、一场四个插件的产品演示。值得关注的是圆桌里那些没被统一的口径——「要不要收敛到单一平台」这一问，三位嘉宾给出了三种答案，而这恰恰反映了 2020 年这个市场还没定型的现实。读完你能拿到三样东西：一套判断「可观测性该由谁负责、预算怎么论证」的话术，一份把故障演练做小做对的顺序，以及 Grafana Enterprise 插件生态当时能覆盖到哪。

---

在过去四天里，Grafana Labs 的 [ObservabilityCON 2020](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=in-text) 把 Grafana 社区聚在一起，做了一系列专注可观测性的演讲。希望你喜欢所有场次——现在都可以点播回看了。（从[活动页面](https://grafana.com/about/events/observabilitycon/2020/?pg=observabilitycon-day-4-recap-a-panel-discussion-on-observability-and-its-future-the-benefits-of-chaos-engineering-and-an-observability-demo-showcase&plcmt=in-text#schedule?pg=blog)的日程里可以找到链接。）

大会以可观测性专家的预测与建议、关于失败的课程，以及 Grafana Labs 团队成员展示 Grafana 与其他工具如何嵌入可观测性工作流收尾。

如果你错过了第四天，这里是各场演讲的回顾：

## [圆桌：可观测性的未来](https://grafana.com/go/observabilitycon/2020/panel-future-of-observability/?pg=blog&plcmt=in-text)

Grafana Labs 的工程经理 Jessica Brown 主持了这场圆桌，嘉宾包括 Grafana Labs 解决方案工程师 Christine Wang、Honeycomb 开发者关系 Shelby Spees、Datadog 开发者关系 Daniel Maher，以及 Lightstep 首席开发者关系 Austin Parker。讨论涉及 OpenTelemetry、单一可观测性平台以及未来的走向。以下是 Q&A 的一些要点：

**如果有人刚开始考虑公司的可观测性，你会给什么建议？**

他们都同意，答案来自往远处看。Spees 建议问自己一个问题：「我现在的状态，和可观测性的其他做法所能达到的状态，差在哪里？」他们还都强调，可观测性不属于某一个部门或团队——它应该遍布整个组织。Wang 指出，可观测性栈的成本其实很容易论证，「只要你能把要解决的问题折算成实实在在的美元」。至于具体怎么起步，嘉宾有两种取向：小步开始（starting small）与聪明开始（starting smart）。但底线是一致的：人们越快在可观测性工具上看到价值，他们（以及其他人）就越愿意用它。

**向单一可观测性平台收敛现实吗？**

Wang 说不行。她见到的大多数公司用 Prometheus、Cortex 这类开源软件满足 80% 的可观测性需求，剩下 20% 可能交给某个专门的商业平台。而 Parker 认为，既然数据已经在手、你只需要关注它、分析它、对它告警，那就最好不要搞一套「精心设计的策略」去引入某个特定的商业工具。Spees 提到 Honeycomb 有 90% 的时间只用同一个工具，他们正在努力把其他工具裁掉，因为那些工具根本没人看。

> 💡 **译注**：这场分歧的实质不是「开源好还是商业好」，而是数据在哪一侧。Parker 的立场对应「数据已经在我这儿」的自建/开源路径，工具只负责查询与告警；Wang 的 80/20 描述的是一种过渡态——核心指标与日志用开源栈自持，遇到特定系统（ServiceNow 工单、Snowflake 数仓、New Relic APM）的数据就买插件去接。之所以两边都成立，是因为可观测性成本的大头从来不是软件许可，而是数据摄取与留存；谁的存储便宜、谁的查询能覆盖长尾数据源，谁就留在架构里。

**如果有人做了一个开源工具，而另一个人想给它加插桩：我们该怎么办？需要一起做点什么吗？**

「没有什么比看到大家一起来做更让我高兴的了」，Parker 说。他谈到 OpenTelemetry 的流行、人们可以如何为社区做贡献（以及企业支持如何在其中起了很大作用）。Maher 强调教育与知识共享的重要性，他认为这能让人对 OpenTelemetry 这类想法更有热情。当这件事发生时，「让人们采用工具、产出软件并发布给全世界，就会容易得多。」

**你觉得明年这个时候我们会讨论什么？**

预测包括：Spees 认为厂商侧和开源侧都会对高基数数据提供更多支持，她还预测会出现「可观测性实习生」这样的角色，专门为公司搭建插桩。Wang 预测闭源平台与开源项目会趋同。Parker 说他看好 AI 与 ML，而 Maher 认为更远的未来，可观测性插桩会被直接内建进编程语言。

你可以在[这里](https://grafana.com/go/observabilitycon/2020/panel-future-of-observability/?pg=blog&plcmt=in-text)点播观看完整场次。

## [Chaos Engineering × 可观测性：暴露未知](https://grafana.com/go/observabilitycon/2020/chaos-engineering-x-observability-exposing-the-unknowns/?pg=blog&plcmt=in-text)

Gremlin 高级解决方案架构师 Jacob Plicque 用那个经典噩梦开场：半夜被工作电话叫醒，打开 dashboard 只看到一片红。两个数据中心里只有一个在上报，而你没有权限、也没有足够信息独自解决问题。

由此他进入 Chaos Engineering 的基础讨论——以受控方式注入故障，从而构建更可靠的系统。（Amazon、Netflix 这类公司已经做了很多年。）「Chaos Engineering 的终极目标」，Plicque 说，「是照亮那些本来就已存在的隐性问题。」

Chaos Engineering 有两个关键收益：「第一，我们可以主动发现并修复那些可能导致故障的 bug，而不是等系统出问题来告诉我们问题在哪」，他说。「第二，通过做这些主动的演练日（game day），我们的工程师会更熟悉系统行为，这在事故期间会让他们更有效——更不用说，这还能帮我们调整监控与检测系统，从而更早发现问题。」

Plicque 说，关于混沌实验有一件重要的事必须注意：你要从小处、谨慎地开始，然后再扩大爆炸半径。在开发阶段就采用这一实践也很有帮助，这样工程师可以从一开始就按「会失败」来设计架构。

![混沌实验的推进顺序：先在开发环境小范围注入，验证观测手段能看见它，再把同样的实验推到更大爆炸半径。](/images/posts/grafana/537-observabilitycon-day-4-recap-a-panel-discussion-on-observability-and-its-future-the-benefits-of-chaos-engineering-and-an-observability-demo-showcase/01-blast-radius.svg)

他做了几个演示来展示排障场景，然后指出了应当跟进的问题与下一步。从可观测性的角度看，关注点应放在 KPI、MTTD、MTTR、延迟，以及错误（400s/500s）上。

Plicque 强调互相分享失败故事很重要。「很多时候」，他说，「我们其实在解很多相同的问题。」

你可以在[这里](https://grafana.com/go/observabilitycon/2020/chaos-engineering-x-observability-exposing-the-unknowns/?pg=blog&plcmt=in-text)点播观看完整场次。

## [可观测性 Demo 展演](https://grafana.com/go/observabilitycon/2020/observability-demo-showcase/?pg=blog&plcmt=in-text)

在这场演讲里，四位 Grafana Labs 团队成员做了演示，展示 Grafana 与其他工具如何嵌入可观测性工作流。

### [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)

解决方案工程师 Ronald McCollam 以 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 开场——这是 Grafana Labs 构建的日志聚合与查询平台。「日志对于理解你的环境至关重要，从后端基础设施一直到应用，甚至今天还延伸到 IoT 设备这样的边缘」，他说。Loki 与 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text) 指标体系的目标高度一致，但使用它并不需要 Prometheus。

「日志是个难题」，McCollam 说。「由于日志体量巨大，日志管理系统的规模会非常难处理。而且即便跑起来了，你还要面对硬件开销、人力开销，以及那些让人流泪的软件管理与软件许可成本。即便到这一步，它仍然是自己的数据孤岛——跟指标数据配合得并不好。」

Loki 能在极大规模下工作，却仍能大幅削减成本，靠的是对日志数据采取一种根本不同的处理方式：它不索引一切。相反，Loki 让你定义要索引的特定字段——也就是 label。（Loki 的查询语言 LogQL 是照着 Prometheus 的查询语言 PromQL 设计的。）这些 label 可以用来缩小搜索范围，并让你能非常快地执行原始、未索引的查询。结果是什么？「你现在把指标查询的全部能力用到了日志上」，他说，「所以你可以经常使用相同或非常相似的查询，甚至把查询自动化——从指标链到日志，用户一行查询都不用写。」

> 💡 **译注**：Loki 的成本结构就藏在这句「不索引一切」里。全文检索型日志系统（如 Elasticsearch）把每个词项都建成倒排索引，索引体积常常与原始日志同量级甚至更大，写入还要做分词与分析；Loki 只索引 label（service、level、namespace 等低基数维度），查询时先用 label 把时间范围内的 chunk 缩到很小，再对这些 chunk 做正则/模式匹配的暴力扫描。代价是「不能按任意正文词条快速定位」，收益是存储与写入成本降一个数量级，而且指标与日志共用同一套 label 语义——这才是「用一个 PromQL 心智模型同时查指标和日志」成立的原因。

他随后用一个演示说明了 Loki 是怎么工作的。

### [ServiceNow 插件](https://grafana.com/grafana/plugins/grafana-servicenow-datasource/?pg=blog&plcmt=in-text)

高级解决方案工程师 Dave Frankel 展示了 [ServiceNow 数据源插件](https://grafana.com/grafana/plugins/grafana-servicenow-datasource/?pg=blog&plcmt=in-text)，该插件面向 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text) 客户提供。「随着 ServiceNow 插件的最新版本发布」，他说，「你可以把 ServiceNow 当作告警通知渠道，从而让你的 Grafana 告警在你的 ServiceNow 实例里创建事件。」随后他演示了如何在 dashboard 上可视化 ServiceNow 数据；介绍了各种功能、查询类型、overrides 与 transformations（[Grafana 7](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=blog&plcmt=in-text) 的新特性）；展示了如何把 ServiceNow 与其他数据并用；等等。

### [Wavefront 插件](https://grafana.com/grafana/plugins/grafana-wavefront-datasource/?pg=blog&plcmt=in-text)

接下来是解决方案工程师 Mike Johnson，他带大家过了一遍 Grafana 的 [Wavefront 插件](https://grafana.com/grafana/plugins/grafana-wavefront-datasource?pg=observabilitycon-day-4-recap-a-panel-discussion-on-observability-and-its-future-the-benefits-of-chaos-engineering-and-an-observability-demo-showcase&plcmt=in-text)——一个可以管理 Kubernetes 集群的 Enterprise 插件。（Johnson 在[最近一篇博客](https://grafana.com/blog/2020/10/05/the-new-wavefront-enterprise-plugin-brings-the-high-scale-high-speed-saas-to-your-grafana-dashboards/?pg=blog&plcmt=in-text)里写过它。）演示中，他谈到如何利用 [Grafana Agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote-write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=blog&plcmt=in-text)（它能帮你把 Prometheus 的内存占用省下约 40%）、如何构建能把多个指标平台放在同一处的自定义 dashboard，以及如何利用 Grafana 的 [Kubernetes mixin](https://grafana.com/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?pg=blog&plcmt=in-text)。他还展示了两个 Wavefront 健康度专用 dashboard，一个提供数据速率视图，另一个给出摄取量（PPS）的使用构成。

### [New Relic 插件](https://grafana.com/grafana/plugins/grafana-newrelic-datasource/?pg=blog&plcmt=in-text)

解决方案工程师 Christine Wang 讲解了如何快速上手 [New Relic 插件](https://grafana.com/grafana/plugins/grafana-newrelic-datasource/?pg=blog&plcmt=in-text)。New Relic 是一个流行的可观测性平台，其工具覆盖浏览器、基础设施与应用监控。它同样是 Enterprise 插件。该插件让你能在 Grafana 里可视化 APM 指标，并创建可以并排可视化任意数据源指标、日志与 trace 的 dashboard——比如把 New Relic 与 Prometheus、Datadog、Splunk 放在一起。

你可以在[这里](https://grafana.com/go/observabilitycon/2020/observability-demo-showcase/?pg=blog&plcmt=in-text)点播观看完整场次。

再次感谢你参与 ObservabilityCON 2020！

---

## 总结

- **可观测性的组织问题先于技术问题**：圆桌反复回到「它不该被某个团队独占」这一点；Wang 那句「能折算成美元就能论证预算」是当时最实用的话术。
- **单一平台不是 2020 年的答案**：80% 开源 + 20% 商业插件的混合结构是主流现实，而 Honeycomb 那种「90% 时间只用一个工具」属于另一条路径，前提是数据本身足够集中。
- **Chaos Engineering 的顺序不能颠倒**：先小爆炸半径、先在开发阶段、先确保观测手段能看到注入的故障，再谈扩大范围；跳过前三步的演练只会制造事故。
- **Loki 的成本优势来自索引策略的取舍**：只索引 label、查询时暴力扫描 chunk，用「不能按正文词条快速检索」换来数量级的存储与写入成本下降。
- **Enterprise 插件的统一价值是「上下文」**：把 ServiceNow 工单、Wavefront 的 Kubernetes 指标、New Relic 的 APM 数据摆进同一块面板，比任何单一数据源的深度都更影响排障速度。
- 一句话：这一天讲的是「边界」——可观测性在组织里的边界、混沌实验的边界，以及什么该进索引、什么不该进索引。
