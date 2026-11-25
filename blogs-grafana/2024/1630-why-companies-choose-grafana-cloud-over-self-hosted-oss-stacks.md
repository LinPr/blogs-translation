# 为什么企业选择 Grafana Cloud 而不是自建 OSS 栈

> 原文标题：Why companies choose Grafana Cloud over self-hosted OSS stacks
> 原文链接：https://grafana.com/blog/why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks/
> 发布日期：2024-11-27

---


## 核心要点

- 他们把指标量削减了 60%，同时大幅延长了数据保留时间：追踪从 7 天延长到 30 天，指标从 14 天延长到 13 个月
- 在指标与日志方面，Booking.com 部署了 Grafana Cloud Metrics 与 Grafana Cloud Logs，如今管理着超过 8500 万个指标
- 「用 Grafana Cloud 几乎不需要维护，」SailPoint 可观测性负责人 Omar Lopez 在 ObservabilityCON 2024 的一场演讲中说
- 借助 Adaptive Metrics，「我们能在持续增长的同时减少指标，」可观测性负责人 Omar Lopez 在 ObservabilityCON 2024 上说
- Kambi SRE Frank Stengård 的团队还发现，在 Graphite 中，许多指标的发送间隔比实际存储间隔更频繁，而且这些值全是 0 或基本是 0

## 导读

我们都热爱[开源技术](https://grafana.com/oss/?pg=blog&plcmt=body-txt)以及随之而来的[社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text)，但我们并不总是有时间或资源去搭建、维护、更新和排障一套自建的 OSS 栈。（全文分 3 个小节展开。）

---

这是企业选择落地 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的众多原因之一：你能获得开源 Grafana LGTM 栈的全部好处（[Loki](https://grafana.com/oss/loki/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text) 用于日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用于可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 用于追踪、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 用于指标），同时得到一个全托管的端到端可观测性平台。

「用 Grafana Cloud 几乎不需要维护，」SailPoint 可观测性负责人 Omar Lopez 在 [ObservabilityCON 2024 的一场演讲](https://grafana.com/events/observabilitycon/2024/sailpoint-cost-efficiency-with-grafana-cloud/?pg=blog&plcmt=body-txt)中说。「我们把以前自己处理的复杂度全交给 Grafana，于是能把时间花在优先级更高的事情上。」

Grafana Cloud 还提供开箱即用的前沿可观测性方案，例如 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)——一项基数优化功能，帮你识别并淘汰未被使用的时间序列指标，从而降低整体可观测性成本。

但何必只听我们一面之词？本文中，可观测性从业者分享了他们选择 Grafana Cloud 的首要原因（大多数可归入三大类），以及随之而来的收益：

**1. 减轻管理可观测性栈的负担**

- [更专注于应用与战略性项目](#更专注于应用与战略性项目)
- [提升面向客户的安全性](#提升面向客户的安全性)

**2. 降低可观测性成本**

- [减少指标量](#减少指标量)
- [整合工具](#整合工具)

**3. 支撑现代云架构**

- [优化混合云与多云部署](#优化混合云与多云部署)
- [让迁移到 Prometheus 更容易](#让迁移到-prometheus-更容易)

## 减轻管理可观测性栈的负担

### 更专注于应用与战略性项目

在广告与数字媒体领域的 SaaS 提供商 The Trade Desk，Grafana Cloud 的好处几乎是立竿见影的。

「查询时间立刻改善了，很多很多开发者似乎都注意到了。同时我们的可靠性也提升了不少，」现为 The Trade Desk SRE 高级主任软件工程师的 Patrick O'Brien 说。「我们现在没有存储节点——那原本是这套栈里最贵的部分。现在我们只有三个节点，一切都回传给 Grafana Labs。」

除了省钱，迁到 Grafana Cloud 还让工程部门免去了排障的头痛。「用了托管平台之后，指标使用方面的挫折感几乎一夜之间就好转了，」现为 The Trade Desk 生产工程高级总监的 Carl Johnson 说。「我们知道它成功了，因为内部的抱怨和不满停了。」

Johnson 补充道：「我认为大部分 ROI 其实来自时间和人力的节省。我们都可以说，过去那个时间黑洞已经从雷达上彻底消失了。」

Mux 是一家运营 API 优先视频平台的初创公司，目标是给开发团队提供世界级的视频流媒体与分析能力，它在 Grafana Cloud 上也有类似体验。

此前多年，他们艰难维护一套自建 OSS 栈（Elasticsearch、Kibana、Prometheus、Jaeger、Grafana），团队感觉过于被动、基本处于「维护模式」，于是知道该变了。他们还需要能动态扩缩容，以应对计算、网络与存储密集型工作负载不可预测的使用需求。

最终他们选择了 Grafana Cloud，部分原因是团队本来就熟悉 Grafana OSS，但收获远不止「容易上手」。

他们把指标量削减了 60%，同时大幅延长了数据保留时间：追踪从 7 天延长到 30 天，指标从 14 天延长到 13 个月。这帮助 Mux 降低噪声、改善长期分析，并以更主动的方式做事件管理——而成本保持持平，工程师们则投入到更有影响力的工作中。

「Grafana Cloud 大概每年为我们节省数百个工程小时，」Mux 工程副总裁 Ryan Grothouse 说。「我们的平台工程师不用再管这套栈，产品工程师也不用在多个可观测性工具之间来回折腾——那以前确实严重拖慢了我们的响应时间。」

更多关于 Grafana Cloud 如何为 [Mux](https://grafana.com/blog/2024/07/22/how-mux-cut-metrics-volume-by-60-increased-retention-times-and-improved-developer-productivity-with-grafana-cloud/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text) 和 [The Trade Desk](https://grafana.com/success/thetradedesk/?pg=blog&plcmt=body-txt) 节省工程小时的内容，请参阅相关文章。

### 提升面向客户的安全性

有时你就是想让好东西再多一点。Royal IHC 就是这种情况：他们用 Grafana OSS 为客户创建 dashboard，作为提升全球海事船队运营效率的集成解决方案的一部分。

Royal IHC 的项目负责人 Guus Derksen 对团队做出的 dashboard 非常满意，因此希望用 Grafana Cloud Advanced 扩展他们的产品——它为他们的客户提供了内置的安全与访问控制能力。

在 Royal IHC，成长与演进的机会还有很多，而这之所以可能，是因为 Grafana Cloud 也为他们的各个客户维护好了一切。「它相当好用，」Derksen 说。「它确实为我们正在推进的整体研发指明了正确方向。」

了解更多关于 [Royal IHC 使用 Grafana Cloud Advanced 的可观测性历程](https://grafana.com/success/royal-ihc/?pg=blog&plcmt=body-txt)。

## 降低可观测性成本

### 减少指标量

尽管在 Prometheus 与 Grafana 上取得了初步成功，身份管理解决方案的领先者 SailPoint 在扩展上碰到了天花板，导致性能挑战与维护成本上升。在通过内部 DACI 决策框架评估各种选项后，SailPoint 因为可扩展性、内置支持和更低的维护开销而选择了 Grafana Cloud。

SailPoint 使用 Grafana Cloud Adaptive Metrics，加上工程团队的努力，还帮助其活跃指标序列减少了 50%——从 7500 万降到 3750 万。

借助 Adaptive Metrics，「我们能在持续增长的同时减少指标，」可观测性负责人 Omar Lopez [在 ObservabilityCON 2024](https://grafana.com/events/observabilitycon/2024/sailpoint-cost-efficiency-with-grafana-cloud/?pg=blog&plcmt=body-txt) 上说。「我们还在接入新客户、还在写新功能、部署新微服务、开新区域。所有这些增长都还在发生，但与此同时我们的指标数量在下降。这让我很惊讶。」

SailPoint 现在正在探索更多 Grafana Cloud 功能，例如用于性能测试的 [Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text) 以及用于增强监控能力的 [Asserts](https://grafana.com/products/cloud/asserts/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text)。

集成式医疗运营平台提供商 TeleTracking 在 Adaptive Metrics 上也取得了类似成功。尽管可观测性团队最初有些怀疑，担心删除或聚合指标可能影响关键服务或削弱可见性，但公司最终把遥测成本降低了 50%——这一削减又以其他重要方式推进了 TeleTracking 的可观测性策略。

「多亏 Adaptive Metrics 把我们的遥测账单省了 50%，我们的预算里才有空间投入 Grafana IRM，现在我们花在事件工作流（包括事后复盘）上的时间更少了，」TeleTracking 生产力工程软件工程总监 Oren Lion [在 ObservabilityCON 2024](https://grafana.com/events/observabilitycon/2024/teletracking-future-proof-observability-with-grafana-cloud/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text)上说。

由于在 Adaptive Metrics 上尝到甜头，TeleTracking 也成了 [Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text) 的早期采用者。这是 Grafana Cloud 的一项功能，通过削减不必要的日志量帮你降低可观测性成本。

「Adaptive Logs 有助于降低噪声，让有价值的日志更容易被发现，最终帮我们省了钱，」TeleTracking 二级软件工程师 Andrew Qu 说，他已经看到日志量减少 50%。

### 整合工具

Ultimate AI 是业界领先的客户支持自动化平台，帮助企业借 AI 提升客户满意度与效率。然而在采用 Grafana Cloud 之前，Ultimate 的事件响应一点也不「自动」。

虽然他们早就是 Grafana OSS 用户，但用得不多，因为公司的 dashboard、日志和值班信息分散在多个应用中——可观测性账单也是如此。「我们把钱分散在多个不同工具上，[系统]确实在发挥作用，但开发者要真正理解所有这些工具，认知负担太大了，」Ultimate AI 的一位高级软件工程师说。

他们最终把值班管理集中到 Grafana IRM，随后很快在 Grafana Cloud 上搭起了托管栈，纳入 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt) 和 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)。

了解更多关于 [Ultimate AI 如何利用 Grafana Cloud](https://grafana.com/blog/2023/06/30/how-ultimate-improved-workflow-adoption-and-more-with-grafana-irm/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text)。

## 支撑现代云架构

### 优化混合云与多云部署

全球领先的数字旅行公司之一 [Booking.com](http://Booking.com) 有一套专有的可观测性栈，由多个彼此割裂的工具、冗余存储和碎片化的遥测数据组成。虽然多年来它服务得不错，但已无法充分支撑其复杂的多云与混合云基础设施。

「我们是一家多云公司，」[Booking.com](http://Booking.com) 解决方案架构师 Murugesan Ramaiah 在[伦敦 ObservabilityCON on the Road 的一场演讲](https://grafana.com/events/observabilitycon-on-the-road/2024/london/bookingcom-agnostic-observability/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text)中说。「我们的应用跑在 AWS 上，也跑在 Google、本地 Kubernetes 和 EKS 上。我们有机器学习平台、生成式 AI 平台和数据平台。我们是一家技术驱动的旅行公司，遥测 agent 非常多。」

为现代化并集中化其可观测性策略，团队迁移到了 Grafana Cloud。他们用 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text) 集成了 Grafana 的集中式遥测管道，简化了数据采集，并实现了跨环境的厂商中立监控。

在指标与日志方面，[Booking.com](http://Booking.com) 部署了 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text) 与 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text)，如今管理着超过 8500 万个指标。公司还落地了 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text)，以获得对应用性能的实时可见性，帮助他们同时改善客户体验与应用性能。

「我们选择 Grafana Labs 的原因是它与我们的策略一致——他们原生支持 OpenTelemetry，而我们也希望与一家为云而生、生于云的产品的公司合作，」Ramaiah 说。

### 让迁移到 Prometheus 更容易

在 Kambi，他们有一套「相当标准」的 Graphite 部署，基于 Python。作为全球受监管博彩与游戏行业内领先的独立高端体育博彩技术与服务提供商，Kambi 的基础设施包含约 500 个服务，数据送入一个 HAProxy，由它在六个 carbon-relay 实例之间分配负载。carbon-relay 节点再把数据转发给 carbon-cache 节点，由后者把实际数据存成 whisper 文件。

然而很快就出问题了。他们的磁盘空间、CPU 甚至内存都快耗尽了。Kambi SRE Frank Stengård 的团队还发现，在 Graphite 中，许多指标的发送间隔比实际存储间隔更频繁，而且这些值全是 0 或基本是 0。用 Stengård 的话说：「房子已经着火了。我们得修它。」

为了扑灭这场「三级火警」，Stengård 和他的团队决定改造他们自己的开源应用感知防火墙负载均衡器 Hadrianus，把 Kambi 的数据以镜像副本方式发给第三方提供商。由于 Kambi 本来就是 Grafana OSS 的粉丝，他们决定试试把所有生产数据直接发给 Grafana Cloud——令他们惊喜的是，这个托管平台能承受他们的遥测负载。

公司还决定改用 Prometheus 而不是 Graphite，因为前者支持度更高，且在 Kubernetes 中表现更好。Grafana Cloud 也很合适，因为它不仅支持 Graphite，还提供了平滑迁移到 Prometheus 的路径，团队后来逐步完成了迁移。

观看 [Kambi 关于使用 Grafana Cloud 迁移 Prometheus 的深入分享](https://grafana.com/blog/2021/11/26/how-kambi-migrated-from-an-in-house-graphite-solution-to-grafana-cloud/?pg=why-companies-choose-grafana-cloud-over-self-hosted-oss-stacks&plcmt=in-text)。

下图归纳了这六个案例各自解决的痛点与取得的收益：

```
┌────────────────────┬─────────────────────────┬────────────────────────────┐
│ 公司               │ 迁移前的痛点            │ 迁移后收益                 │
├────────────────────┼─────────────────────────┼────────────────────────────┤
│ The Trade Desk     │ 存储节点昂贵、查询慢    │ 零存储节点，抱怨归零       │
│ Mux                │ 自建栈长期处于维护模式  │ 指标 -60%，追踪 7→30 天    │
│                    │                         │ 指标保留 14 天 → 13 个月   │
│ Royal IHC          │ 需要面向客户的安全能力  │ Cloud Advanced 内置安全    │
│ SailPoint          │ Prometheus 扩展到瓶颈   │ 活跃序列 7500 万 → 3750 万 │
│ TeleTracking       │ 遥测账单高              │ 成本 -50%，转投 Grafana IRM│
│ Ultimate AI        │ 工具分散、认知负担重    │ 值班 + 日志 + k6 集中化    │
│ Booking.com        │ 多云/混合云割裂         │ 8500 万指标统一管道        │
│ Kambi              │ Graphite 磁盘/CPU 打满  │ 平滑迁到 Prometheus        │
└────────────────────┴─────────────────────────┴────────────────────────────┘

三类驱动力：
  ① 减轻运维负担  → The Trade Desk / Mux / Royal IHC
  ② 降低成本      → SailPoint / TeleTracking / Ultimate AI
  ③ 支撑现代架构  → Booking.com / Kambi
```

> 💡 **译注**：文中反复出现的 Adaptive Metrics 值得单独理解：它不是「采样」也不是「降精度」，而是识别出**从未被任何 dashboard、告警或查询引用过的**时间序列并停止写入——所以 SailPoint 能一边接新客户、一边把指标数砍半。这与「按比例丢弃数据」有本质区别，前者不影响任何现有视图，后者会影响。另外 Mux 那段「指标量降 60% 但保留期从 14 天延长到 13 个月」说明削减的收益是双向的：省下的存储预算换成了更长的查询窗口，长期分析能力反而增强了。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 他们把指标量削减了 60%，同时大幅延长了数据保留时间：追踪从 7 天延长到 30 天，指标从 14 天延长到 13 个月
- 在指标与日志方面，Booking.com 部署了 Grafana Cloud Metrics 与 Grafana Cloud Logs，如今管理着超过 8500 万个指标
- 「用 Grafana Cloud 几乎不需要维护，」SailPoint 可观测性负责人 Omar Lopez 在 ObservabilityCON 2024 的一场演讲中说

**行文脉络**

- 减轻管理可观测性栈的负担
- 降低可观测性成本
- 支撑现代云架构

*（本段由正文结构与核心要点自动整理。）*
