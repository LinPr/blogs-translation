# Asserts.ai 如何让 Grafana Cloud 用户更轻松地理解自己的可观测性数据

> 原文标题：How Asserts.ai will make it even easier for Grafana Cloud users to understand their observability data
> 原文链接：https://grafana.com/blog/grafana-labs-acquires-asserts/
> 发布日期：2023-11-15

---


## 核心要点

- 在 2019 年的 Monitorama，Manoj 和我在一轮啤酒中聊了起来，他告诉我他在考虑按 RED 方法的原则为 Prometheus 指标创建一个统一数据模型
- Asserts.ai 由 Manoj Acharya 于 2020 年创立，他是 AppDynamics 招聘的第五名工程师，从零构建了那个产品
- 为此，我很高兴分享 Grafana Labs 已收购 Asserts.ai —— 一家致力于提供更轻松探索遥测数据、并从中提炼新洞察以支持更高效根因分析与更快问题解决的初创公司
- 通过提供预制告警规则与 dashboard，它简化了维护这些内容的痛苦工作
- 我看着 Torkel [Ödegaard] 发布 Grafana，听团队讲 Loki、Prometheus 以及其他一切，」他说

## 导读

在 Grafana Labs，我们的使命一直是帮助用户与客户理解其应用和服务的行为。过去两年里，我们从客户那里听到的最大需求，是让理解可观测性数据变得更简单、把可观测性延伸到应用层，以及获得更深入、带上下文的 analytics。

---

为此，我很高兴分享 Grafana Labs 已收购 [Asserts.ai](http://Asserts.ai) —— 一家致力于提供更轻松探索遥测数据、并从中提炼新洞察以支持更高效根因分析与更快问题解决的初创公司。对 Asserts 的收购，以及我们全托管 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 产品中 [Application Observability 方案](https://grafana.com/blog/2023/11/14/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/?pg=blog&plcmt=body-txt)的正式可用 —— 两者都在今天伦敦的 [ObservabilityCON 上宣布](https://grafana.com/blog/2023/11/14/observabilitycon-2023-announcements/?pg=blog&plcmt=body-txt) —— 是朝着满足这些客户需求、提供更易用、更一体、更有主见的用户体验迈出的一大步。

Asserts 充当 Prometheus 指标的上下文层，开箱即用地洞察各种系统组件随时间的关系（例如哪个应用运行在哪个 pod、node、namespace 里等等），让用户能更好地理解并穿行于自己的应用与基础设施之间。这一层也被用来构建精巧而易于使用的体验，用于排查告警、查询数据与自动基线化。

在 [Heka.ai](http://Heka.ai)，「Asserts 帮我们快速关联集群中的问题，并暴露出此前未知的遗留问题，」工程经理兼技术负责人 Gabriel Creti 说。「Asserts 还把运维团队的苦活卸载掉了。通过提供预制告警规则与 dashboard，它简化了维护这些内容的痛苦工作。Asserts UI 能直接嵌进 Grafana 这一点一直是个加分项。我们很期待看到它今后成为 LGTM（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)）栈的原生组成部分。」

[Asserts.ai](http://Asserts.ai) 由 Manoj Acharya 于 2020 年创立，他是 AppDynamics 招聘的第五名工程师，从零构建了那个产品。按 Manoj 的说法，与 Grafana Labs 联手似乎是注定的，因为我们这些年以有意义的方式多次交汇。「我每年都去 Monitorama。我看着 Torkel [Ödegaard] 发布 Grafana，听团队讲 Loki、Prometheus 以及其他一切，」他说。

在 2019 年的 Monitorama，Manoj 和我在一轮啤酒中聊了起来，他告诉我他在考虑按 [RED 方法](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=blog&plcmt=body-txt)的原则为 Prometheus 指标创建一个统一数据模型。那年晚些时候，Manoj 离开 AppD 创办了 [Asserts.ai](http://Asserts.ai)，开始为开放可观测性数据集构建一个指标元模型 —— SAAFE Model。「加入 Grafana Labs 太令人兴奋了，因为我们本就构建在他们的开源项目之上，现在我们可以直接与所有人一起工作，用 Grafana 与 Asserts 共建一个新世界，」他说。

确实，我们现在有雄心勃勃的计划，要在 Grafana Cloud 中利用 [SAAFE 模型](https://docs.asserts.ai/how-asserts-works/understanding-saafe-model)与 [Asserts 实体关系图数据库](https://docs.asserts.ai/user-guide/exploring-the-entity-graph)，这将让我们提供更轻松的体验来理解映射到其中的系统，并可视化这些系统中实体之间的关系。我们相信这些新增能力会加速我们在 Grafana Cloud 中真正统一基础设施与应用可观测性的路线图。

在 ObservabilityCON 上，Manoj 走了一遍 Grafana Cloud 中 Asserts 的早期演示，新鲜出炉，你可以在这里观看：

我们期待与你分享我们团队已经在用 Grafana 与 Asserts 构建的全部能力。

下图示意 Asserts 在数据与洞察之间扮演的「上下文层」角色：

```
  ┌──────────────────────────────────────────────────────────┐
  │  应用层                                                   │
  │  哪个应用 → 哪个 pod → 哪个 node → 哪个 namespace          │
  └──────────────────────┬───────────────────────────────────┘
                         │
  ┌──────────────────────▼───────────────────────────────────┐
  │  Asserts 上下文层                                         │
  │  ├─ SAAFE 指标元模型（统一数据模型）                       │
  │  └─ 实体关系图数据库（组件间关系随时间变化）                │
  └──────────────────────┬───────────────────────────────────┘
                         │
  ┌──────────────────────▼───────────────────────────────────┐
  │  原始遥测                                                 │
  │  Prometheus 指标 · trace · 日志                            │
  └──────────────────────────────────────────────────────────┘
                         │
                         ▼ 在此之上构建的体验
  ┌──────────────────────────────────────────────────────────┐
  │  告警排查 / 数据查询 / 自动基线化 / 实体关系可视化          │
  └──────────────────────────────────────────────────────────┘
```

没有这一层时，指标只是孤立的序列；有了实体关系图，「这个 pod 的延迟上升」才能自动关联到「它所在的 node 刚发生了驱逐」。

> 💡 **译注**：Asserts 与纯粹的指标存储不是竞争关系。Mimir/Prometheus 回答「某条序列在某个时刻的值是多少」，Asserts 回答「这条序列属于哪个实体、和谁有依赖关系」。后者是做根因分析时真正缺的那一半信息，也是 Application Observability 能把告警直接跳到对应服务的底层原因之一。

---

## 总结

**关键结论**

- 在 2019 年的 Monitorama，Manoj 和我在一轮啤酒中聊了起来，他告诉我他在考虑按 RED 方法的原则为 Prometheus 指标创建一个统一数据模型
- Asserts.ai 由 Manoj Acharya 于 2020 年创立，他是 AppDynamics 招聘的第五名工程师，从零构建了那个产品
- 为此，我很高兴分享 Grafana Labs 已收购 Asserts.ai —— 一家致力于提供更轻松探索遥测数据、并从中提炼新洞察以支持更高效根因分析与更快问题解决的初创公司

*（本段由正文结构与核心要点自动整理。）*
