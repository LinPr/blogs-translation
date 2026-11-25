# 更快定位性能瓶颈：用 Profiles Drilldown 与 Grafana Cloud Knowledge Graph

> 原文标题：A faster way to pinpoint performance bottlenecks: Using Profiles Drilldown with Grafana Cloud Knowledge Graph
> 原文链接：https://grafana.com/blog/a-faster-way-to-pinpoint-performance-bottlenecks-using-profiles-drilldown-with-grafana-cloud-knowledge-graph/
> 发布日期：2026-04-13

---


## 核心要点

- 更快的根因分析：从在 knowledge graph 中发现高资源用量告警，立即转到查看能解释为什么该资源被消耗的火焰图与 profiling 数据
- 上下文洞察：Profiles Drilldown 会根据你当前聚焦的 knowledge graph 实体自动过滤 profiling 数据，确保你直接进入最相关的数据
- 完全无查询的体验：你无需跨工具手动构建查询，就能把 profiling 数据连接到运维上下文
- 当你发现服务中出现 CPU 或内存尖峰时，理解它们为什么发生至关重要
- 但在试图定位根因时，在工具之间来回切换或编写复杂查询会拖慢你的速度

## 导读

当你发现服务中出现 CPU 或内存尖峰时，理解它们*为什么*发生至关重要。但在试图定位根因时，在工具之间来回切换或编写复杂查询会拖慢你的速度。（全文分 1 个小节展开。）

---

这就是我们很高兴分享这一消息的原因：[Profiles Drilldown](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/profiles/?pg=a-faster-way-to-pinpoint-performance-bottlenecks-using-profiles-drilldown-with-grafana-cloud-knowledge-graph&plcmt=in-text)——一个让你通过直观的点击式界面（无需查询）轻松探索 profiling 数据的应用——现在已与 [Grafana Cloud Knowledge Graph](https://grafana.com/docs/grafana-cloud/knowledge-graph/?pg=blog&plcmt=body-txt) 集成。

这项强大的集成把 CPU profiling 数据直接带入你现有的 knowledge graph 工作流，让找到造成性能瓶颈的确切代码路径变得更容易、更快速。

## 为什么要把 Drilldown 应用与 knowledge graph 集成？

knowledge graph 在 Grafana Cloud 中连接 [Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt)、[Frontend Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=blog&plcmt=body-txt) 和 [Kubernetes Monitoring](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=blog&plcmt=body-txt) 各方案中的 metrics、logs、traces 与 profiles，并把遥测数据组合成一张描述系统应用、数据库、节点等对象的单一智能地图。通过把环境建模成实体（entity）与关系（relationship），knowledge graph 让你能对技术栈任意部分的遥测数据与调查进行关联，从而更快地解决问题。

Profiles Drilldown 建立在 Grafana Cloud Knowledge Graph 已有的无查询（queryless）调查体验之上。有了这项集成，你可以从基础设施与应用信号推进到代码级 profiling 数据，而不必离开当前的调查工作流。把 Profiles Drilldown 引入 knowledge graph 的目标很简单：帮助你从发现性能问题走到理解其背后的确切代码路径，同时不必切换上下文、也不必编写复杂查询。

例如，如果你正在调查某个 CPU 或内存使用率高的服务，现在可以从该[实体](https://grafana.com/docs/grafana-cloud/knowledge-graph/troubleshoot-infra-apps/explore-entity-catalog/?pg=a-faster-way-to-pinpoint-performance-bottlenecks-using-profiles-drilldown-with-grafana-cloud-knowledge-graph&plcmt=in-text#entity-catalog)（例如某个 service 或 pod）的 knowledge graph KPI 抽屉中直接打开 Profiles Drilldown。Profiles Drilldown 会自动继承你在 knowledge graph 调查中的实体上下文、过滤条件与时间窗口。

除了在 knowledge graph 抽屉中查看 profiling 数据，你还可以把它与 Metrics Drilldown、Logs Drilldown 和 Traces Drilldown 并排查看，获得完全集成的体验。

这带来了：

- **更快的根因分析**：从在 knowledge graph 中发现高资源用量告警，立即转到查看能解释*为什么*该资源被消耗的[火焰图](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/profiles/concepts/flame-graphs/?pg=a-faster-way-to-pinpoint-performance-bottlenecks-using-profiles-drilldown-with-grafana-cloud-knowledge-graph&plcmt=in-text)与 profiling 数据。
- **上下文洞察**：Profiles Drilldown 会根据你当前聚焦的 knowledge graph 实体自动过滤 profiling 数据，确保你直接进入最相关的数据。
- **完全无查询的体验**：你无需跨工具手动构建查询，就能把 profiling 数据连接到运维上下文。

下图示意从"告警"到"代码路径"的调查路径：

```
  ① 告警 / KPI 异常
      │   services 的 CPU 使用率飙升
      ▼
  ② Knowledge Graph 实体视图
      ┌──────────────────────────────────────┐
      │  entity: service "checkout-api"      │
      │  关联 metrics / logs / traces        │
      │  KPI 抽屉（CPU、内存、错误率…）      │
      └───────────────┬──────────────────────┘
                      │ 一键打开（继承实体+过滤+时间窗）
                      ▼
  ③ Profiles Drilldown
      ┌──────────────────────────────────────┐
      │  火焰图 → 哪个函数占了多少 CPU       │
      │  可按 Metrics/Logs/Traces 并排对照   │
      └──────────────────────────────────────┘
                      │
                      ▼
              定位到具体代码路径 → 优化
```

> 💡 **译注**："Knowledge Graph" 的价值不在于多存了一份数据，而在于把**实体（entity）**变成调查的主键。传统做法里，你要查某个 service 慢，得自己打开 Profiles、手填 `service_name="checkout-api"`、再把时间范围对齐到告警发生的窗口——每一步都是人工搬运上下文，也每步都可能出错。集成之后这些条件由实体继承，人的注意力全放在"看数据"上。这也解释了为什么 Grafana 这几个 Drilldown 应用都强调 queryless：**门槛降低的意义不是让新手取代专家，而是让专家不必重复机械劳动**。不过要注意它的隐含前提：profiling 数据必须带有能和 knowledge graph 实体对齐的标签（如 service name、pod、namespace），否则"自动继承上下文"就落空了——这是接入前该检查的第一件事。

---

## 总结

**关键结论**

- 更快的根因分析：从在 knowledge graph 中发现高资源用量告警，立即转到查看能解释为什么该资源被消耗的火焰图与 profiling 数据
- 上下文洞察：Profiles Drilldown 会根据你当前聚焦的 knowledge graph 实体自动过滤 profiling 数据，确保你直接进入最相关的数据
- 完全无查询的体验：你无需跨工具手动构建查询，就能把 profiling 数据连接到运维上下文

**行文脉络**

- 为什么要把 Drilldown 应用与 knowledge graph 集成？

*（本段由正文结构与核心要点自动整理。）*
