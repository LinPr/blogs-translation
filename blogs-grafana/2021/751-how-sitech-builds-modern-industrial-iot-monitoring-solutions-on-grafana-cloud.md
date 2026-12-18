# Sitech 如何在 Grafana Cloud 上构建现代工业 IoT 监控方案

> 原文标题：How Sitech builds modern industrial IoT monitoring solutions on Grafana Cloud
> 原文链接：https://grafana.com/blog/how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud/
> 发布日期：2021-09-23

---

## 核心要点

- 荷兰化工园区 Chemelot 聚集 150 多家化工与流程工业企业，Sitech Services 为其提供资产健康分析，团队统一用 Grafana 作为唯一的信息汇聚工具。
- Sitech 的选型路径是 Grafana OSS 验证 → Grafana Cloud 托管 → Grafana Enterprise（为 SSO 与 team sync），小团队因此不必自建托管与支持体系。
- 工业设备生命周期长、技术容易过时，Sitech 用 preventive / predictive / prescriptive 三级维护策略管理失效风险，Grafana 仪表盘承载分析报告。
- Grafana 8.0 的 state timeline 配合社区 flowcharting 插件，用来逐层追踪安全屏障（safety barrier）的状态。
- 直接收益：一名工程师即可远程主动监控数百台资产，数据高度可定制，且分散数据被收敛到单一信息源。

## 导读

这是一篇客户案例，讲的是荷兰技术公司 Sitech Services 怎么把工业园区的设备数据统一到一块屏幕上。它的价值不在于技术细节，而在于展示了一条很典型的选型路径：先用 OSS 验证需求是否被满足，再上托管云解决「小团队没人运维」，最后用 Enterprise 补齐 SSO 这类企业级功能。如果你正在评估「自建还是托管」，或者在做工业 IoT 场景的数据聚合，这篇能给你一个真实的决策样本。

---

[Chemelot](https://www.chemelot.nl/homepage) 是荷兰的一个工业园区，聚集了 150 多家化工与流程工业企业，共同目标是把这里建成西欧最具可持续性与竞争力的化工基地。

[Sitech Services](https://www.sitech.nl/) 是这件事的参与者之一。这家荷兰技术公司把维护与工程专家和数据科学家组织到一起，形成跨学科方案，为园区内的工厂实现最优的安全性、高效的基础设施与高效的流程。

在公司内部，Sitech Asset Health Center 负责为客户制定沟通策略并开发应用。「我们把所有信息汇聚到一起，确保我们通过分析这些数据得出的结论能够被理解、被使用、被认可。」Sitech Asset Health Center 的数据与业务分析师 Rowen Forman 说。

而他的团队用来为客户统一所有信息的工具只有一个：[Grafana](https://grafana.com/oss/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text)。

## 老设备，新方案

Sitech 的客户往往面临同一个挑战：工业设备的设计目标是长期耐用，这通常意味着设备的工艺与技术会随时间推移而变得过时。

Sitech 会对每座工厂做评估，识别哪些设备是关键设备，然后通过 preventive（预防性）、predictive（预测性）和 prescriptive（规范性）维护来管理失效风险。在 Sitech 的分析报告中，Grafana 仪表盘被用来帮助客户更好地理解其资产的健康状况。

「我会和客户讨论我们能做些什么来帮他们监控并做出正确决策，」Bosmans 说，「而 Grafana 是提供信息、真正支撑正确决策的重要工具。」

## 「Grafana 一直能满足要求」

「我们过去有一套自己管理的方案，」Forman 说。「随着它逐渐老旧，『怎么改进用户体验』这个问题被提得越来越频繁。」

Forman 的答案从 Grafana 的 OSS 版本开始。「我们必须测试并验证 Grafana 是否易用，还要确保它满足一长串前置条件，比如能带上上下文、能自定义数据、能支持用户访问控制。Grafana 一路下来始终满足所有要求。」

很快，Sitech Asset Health Center 升级到了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text)。「我们是一支小而精的团队。我们需要专注在自己擅长的事情上，也需要其他专家在他们能帮上忙的地方帮我们，」Forman 说。「这就是 Grafana Cloud 为我们做的事——我们不必操心托管或支持。」

随后，Sitech 又采用了 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text)，看中的是单点登录（single sign-on）与 team sync 功能。团队还会生成 annotation 形式的信息，用来追踪设备的行为与健康状况。

Sitech 团队也积极采用了 [Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text) 的新特性，比如 [state timeline](https://grafana.com/docs/grafana/next/visualizations/state-timeline/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text)——它和社区插件 flowcharting 一起，帮助团队监控节点中的安全屏障（safety barrier），这些节点会向上汇聚到顶层节点。

> 💡 **译注**：这里的关键词是「向上汇聚到顶层节点」。工业安全体系通常是分层的：底层是一个个安全屏障（比如温度联锁、压力泄放阀），多层屏障逐级汇总才能得出「整条工艺线是否安全」的结论。用 state timeline 而不是折线图，是因为屏障的状态是离散的（正常 / 触发 / 旁路），折线图会把「离散状态」画成误导性的连续曲线，而 state timeline 每个时间片一个颜色块，一眼就能看出哪段时间屏障失效，以及失效是从哪一层冒上来的。

## 定制、掌控与远程连通

Grafana 带来的收益是立竿见影的。

在工业 IoT 场景里，Grafana 让单个工程师具备远程主动监控数百台资产的能力。Grafana 还让数据在每个仪表盘内部都能做到细粒度控制的深度定制。最后，尽管数据本身既庞大又包罗万象，Grafana 仍能把信息统一到一个中心化来源。

「借助 Grafana，我们现在拥有的机会是能够开始关注用户体验、可扩展性这类非常关键的因素，以及它们如何整合在一起，」Forman 说。「我们希望进一步改进，构建一套新的集成方案。」

想了解更多 Sitech 基于 Grafana Cloud 的方案，可以看他们的完整成功案例：[here](https://grafana.com/success/sitech-services/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text)。

*上手 Grafana、[Prometheus](https://grafana.com/oss/prometheus?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text)、[用于日志的 Loki](https://grafana.com/oss/loki/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text) 和 [用于追踪的 Tempo](https://grafana.com/oss/tempo/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text) 最简单的方式是 Grafana Cloud，我们[最近新增了免费套餐并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud&plcmt=in-text)。如果你还没在用 Grafana Cloud，[现在就可以免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)，看看哪个套餐适合你的场景。*

---

## 总结

- **统一入口比工具数量更重要。** Sitech 的团队规模小，它选择的不是「metrics 一套、logs 一套」，而是让 Grafana 成为唯一的汇聚层，代价是接受单个产品的能力边界，收益是沟通成本大幅下降。
- **升级路径是渐进的：OSS → Cloud → Enterprise。** 先用 OSS 逐条验证前置条件（上下文、数据定制、访问控制），再用 Cloud 把托管与支持外包出去，最后用 Enterprise 补 SSO 和 team sync。这套路径对预算有限、但又需要企业级能力的团队可复用。
- **工业场景的核心矛盾是「设备比软件活得久」。** 因此维护策略必须是分级的（preventive / predictive / prescriptive），而仪表盘的作用是让客户看懂「我的资产现在什么状态、风险在哪」，不是堆指标。
- **离散状态要用离散的可视化。** state timeline 之于安全屏障，正如折线图之于温度：选错可视化会直接误导决策，这一点在安全相关场景代价尤其高。
- 一句话：这是一个「小团队用托管可观测性把工业数据讲清楚」的案例，技术含金量不在配置，而在选型与表达。
