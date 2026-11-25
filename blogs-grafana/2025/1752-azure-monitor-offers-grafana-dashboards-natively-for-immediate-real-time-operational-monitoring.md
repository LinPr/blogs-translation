# Azure Monitor 原生提供 Grafana dashboard，即刻实现实时运维监控

> 原文标题：Azure Monitor offers Grafana dashboards natively for immediate real time operational monitoring
> 原文链接：https://grafana.com/blog/azure-monitor-offers-grafana-dashboards-natively-for-immediate-real-time-operational-monitoring/
> 发布日期：2025-05-20

---


## 核心要点

- 这不仅是关于集成，而是关于成为全球 700,000+ 使用 Azure 的组织日常工作流中不可或缺的一部分，并欢迎更多共同用户加入 Grafana 社区
- 通过把 Grafana 直接嵌入 Azure Portal 的默认用户体验中，我们与 Microsoft 建立了首个此类合作关系，它将触达每一位 Azure 用户
- 多年来，Grafana 已成为可视化所有可观测性数据的事实标准，但这次合作代表着一次转折点
- Grafana 宇宙又扩大了一点
- 有了 Grafana dashboard，Azure 用户不仅获得了领先的开源 dashboard 与可视化工具，还能参与 Grafana 社区以及更广泛的开源社区

## 导读

这不仅是关于集成，而是关于成为全球 700,000+ 使用 Azure 的组织日常工作流中不可或缺的一部分，并欢迎更多共同用户加入 Grafana 社区；通过把 Grafana 直接嵌入 Azure Portal 的默认用户体验中，我们与 Microsoft 建立了首个此类合作关系，它将触达每一位 Azure 用户；多年来，Grafana 已成为可视化所有可观测性数据的事实标准，但这次合作代表着一次转折点。全文分 2 个小节展开。

---

Grafana 宇宙又扩大了一点。

今天在[年度 Build 大会](https://news.microsoft.com/build-2025/)上，Microsoft 推出了 [Azure Monitor dashboards with Grafana](https://aka.ms/dashboardswithgrafanadocs)——一项新服务，为 Azure 用户原生集成在 Azure Portal 中的 Grafana dashboard，无需额外费用，也几乎不需要管理开销。

Azure Monitor dashboards with Grafana 服务目前为 public preview 状态，它让 Azure 用户可以直接在 Azure Portal 中创建与编辑 Grafana dashboard。用户还能借助默认提供的预置 Grafana dashboard 轻松开始监控自己的 Azure 生态——这些 dashboard 覆盖十几个以上的 Azure 服务，例如 Azure Monitor 的指标、日志、Trace 与告警，以及 Azure Kubernetes Services、Azure Monitor、Application Insights 等等。

## Azure Monitor dashboards with Grafana 如何工作

有了 Grafana dashboard，Azure 用户不仅获得了领先的开源 dashboard 与可视化工具，还能参与 Grafana 社区以及更广泛的开源社区。

Azure Monitor dashboards with Grafana 服务兼容 Grafana OSS，因此用户可以导入开源社区为 Prometheus 与 Azure Monitor 数据源创建的[数千个 Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=azure-monitor-offers-grafana-dashboards-natively-for-immediate-real-time-operational-monitoring&plcmt=in-text)中的任意一个。

在 Azure Portal 中创建的 Grafana dashboard 还可以移植到任何 Grafana 实例，无论它托管在哪里。团队可以在 Azure Monitor dashboards with Grafana、Azure Managed Grafana、自建 Grafana、Grafana Cloud 等环境之间共享与复用 dashboard。

想了解更多，请阅读 [Azure Monitor Dashboards with Grafana 文档](https://aka.ms/DashboardsWithGrafanaDocs)。

## Microsoft Azure + Grafana

多年来，Grafana 已成为可视化所有可观测性数据的事实标准，但这次合作代表着一次转折点。通过把 Grafana 直接嵌入 Azure Portal 的默认用户体验中，我们与 Microsoft 建立了首个此类合作关系，它将触达每一位 Azure 用户。

这不仅是关于集成，而是关于成为全球 700,000+ 使用 Azure 的组织日常工作流中不可或缺的一部分，并欢迎更多共同用户加入 Grafana 社区。

更多信息，请看我们的 [Azure Monitor dashboards with Grafana 服务新闻稿](https://grafana.com/about/press/2025/05/19/grafana-dashboards-coming-to-microsofts-azure-monitor/?pg=azure-monitor-offers-grafana-dashboards-natively-for-immediate-real-time-operational-monitoring&plcmt=in-text)。

---

下图示意三种部署形态之间 dashboard 的可移植关系：

```
                    ┌───────────────────────────────┐
                    │  同一份 Grafana dashboard JSON │
                    │  （数据源：Prometheus /        │
                    │    Azure Monitor）             │
                    └───────────────┬───────────────┘
                                    │ 导入/导出一致
        ┌───────────────┬───────────┼────────────┬───────────────┐
        ▼               ▼           ▼            ▼               ▼
 ┌─────────────┐ ┌─────────────┐ ┌────────┐ ┌──────────┐ ┌──────────────┐
 │ Azure Portal│ │ Azure       │ │ 自建   │ │ Grafana  │ │ 其它 Grafana │
 │ 内嵌        │ │ Managed     │ │ Grafana│ │ Cloud    │ │ 实例         │
 │ Monitor     │ │ Grafana     │ │ OSS    │ │          │ │              │
 │ dashboards  │ │             │ │        │ │          │ │              │
 │ with Grafana│ │             │ │        │ │          │ │              │
 └─────────────┘ └─────────────┘ └────────┘ └──────────┘ └──────────────┘
   订阅内托管      独立 Azure 资源   自运维      托管服务      任意环境
```

> 💡 **译注**：这个产品的定位要说清楚——它**不是**把 Grafana 装进 Azure，而是在 Azure Portal 里嵌了一个 dashboard 渲染层，数据源直接接 Azure Monitor。它的价值在于"零管理开销"：不用申请资源、不用运维实例、不用管升级。代价是能力边界受限于 Portal 的嵌入界面，复杂场景（比如需要装自定义插件、接非 Azure 数据源）仍然得回到独立 Grafana 实例。

> 💡 **译注**：文中强调"兼容 Grafana OSS"与"dashboard 可移植"，这是这套方案最实际的卖点。dashboard 用的是开放 JSON 格式，不是某家厂商的私有格式——所以你今天在 Portal 里试出来的东西，明天可以原样搬到自建 Grafana 或 Grafana Cloud。选可视化平台时，**格式是否可迁移**比功能多寡更影响长期成本。

> 💡 **译注**：注意状态是 public preview。这类嵌入式产品在 preview 阶段常见的变化是：功能子集受限、SLA 不承诺、配额有上限。若打算用于生产运维入口，建议先用它做探索与验证，同时保留迁往 Azure Managed Grafana 或自建实例的路径。

---

## 总结

**关键结论**

- 这不仅是关于集成，而是关于成为全球 700,000+ 使用 Azure 的组织日常工作流中不可或缺的一部分，并欢迎更多共同用户加入 Grafana 社区
- 通过把 Grafana 直接嵌入 Azure Portal 的默认用户体验中，我们与 Microsoft 建立了首个此类合作关系，它将触达每一位 Azure 用户
- 多年来，Grafana 已成为可视化所有可观测性数据的事实标准，但这次合作代表着一次转折点

**行文脉络**

- Azure Monitor dashboards with Grafana 如何工作
- Microsoft Azure + Grafana

*（本段由正文结构与核心要点自动整理。）*
