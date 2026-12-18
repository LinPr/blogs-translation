# Azure Monitor 原生提供 Grafana 仪表盘，实现即时的实时运营监控

> 原文标题：Azure Monitor offers Grafana dashboards natively for immediate, real-time operational monitoring
> 原文链接：https://grafana.com/blog/azure-monitor-offers-grafana-dashboards-natively-for-immediate-real-time-operational-monitoring-now-ga/
> 发布日期：2025-11-18

---


## 核心要点

- 支持 Azure Data Explorer：可视化来自这个快速、全托管数据分析服务的数据，它面向海量数据流提供实时与时序分析
- 支持 Grafana Explore：向新建或已有的仪表盘添加查询与可视化，无需编辑仪表盘即可探索或修改面板查询
- 增强的 Azure Kubernetes Service 支持：可监控 AKS Automatic 与 AKS Arc 连接的集群
- 在 Azure Portal 中创建的 Grafana 仪表盘还可以迁移到任何 Grafana 实例，无论它托管在哪里
- 下图示意该服务在 Azure 与 Grafana 之间的位置

## 导读

Azure Monitor dashboards with Grafana 服务——今年 5 月首次以 public preview 形式发布——让 Azure 用户可以直接在 Azure Portal 中创建和编辑 Grafana 仪表盘。（全文分 2 个小节展开。）

---

用户可以借助开箱即用的预置 Grafana 仪表盘，轻松开始监控自己的 Azure 生态，这些仪表盘默认覆盖十多种 Azure 服务，例如 Azure Monitor 的 metrics、logs、traces 和 alerts，以及 Azure Kubernetes Services、Azure Monitor、Application Insights 等。

下图示意该服务在 Azure 与 Grafana 之间的位置：

```
   ┌─────────────────────────────────────────────┐
   │              Azure Portal                   │
   │  ┌───────────────────────────────────────┐  │
   │  │ Azure Monitor dashboards with Grafana │  │
   │  │  · 预置仪表盘（十余种 Azure 服务）    │  │
   │  │  · Grafana Explore / Panel 编辑       │  │
   │  └───────────────┬───────────────────────┘  │
   └──────────────────┼──────────────────────────┘
                      │ 兼容 Grafana OSS 格式
        ┌─────────────┼──────────────┬──────────────┐
        ▼             ▼              ▼              ▼
  Azure Managed   Self-hosted    Grafana Cloud   Azure Monitor
  Grafana         Grafana                        ADX / Prometheus
```

仪表盘本身是标准 Grafana JSON，因此在 Azure Portal 里创建的看板可以带到任何 Grafana 实例上继续用。

## Azure Monitor dashboards with Grafana 如何工作

借助 Grafana 仪表盘，Azure 用户不仅能用到领先的开源仪表盘与可视化工具，还能参与到 Grafana 乃至更广泛的开源社区中。

Azure Monitor dashboards with Grafana 服务与 Grafana OSS 兼容，因此用户可以导入开源社区创建的[数以千计的 Grafana 仪表盘](https://grafana.com/grafana/dashboards/?pg=azure-monitor-offers-grafana-dashboards-natively-for-immediate-real-time-operational-monitoring-now-ga&plcmt=in-text)，这些仪表盘面向 Prometheus、Azure Monitor 和 Azure Data Explorer 数据源。

在 Azure Portal 中创建的 Grafana 仪表盘还可以迁移到任何 Grafana 实例，无论它托管在哪里。团队可以在 Azure Monitor dashboards with Grafana、Azure Managed Grafana、自托管 Grafana、[Grafana Cloud](https://grafana.com/products/cloud/?pg=azure-monitor-offers-grafana-dashboards-natively-for-immediate-real-time-operational-monitoring-now-ga&plcmt=in-text) 等环境之间共享与复用仪表盘。

## 新特性：支持 Grafana Explore、新增预置仪表盘等

作为正式 GA 的一部分，有几项新功能可以帮助用户更轻松地探索数据，并对其 Azure 环境获得更深入的洞察。

- **支持 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=azure-monitor-offers-grafana-dashboards-natively-for-immediate-real-time-operational-monitoring-now-ga&plcmt=in-text)**：向新建或已有的仪表盘添加查询与可视化，无需编辑仪表盘即可探索或修改面板查询。
- **支持 [Azure Data Explorer](https://azure.microsoft.com/en-us/products/data-explorer)**：可视化来自这个快速、全托管数据分析服务的数据，它面向海量数据流提供实时与时序分析。
- **增强的 Azure Kubernetes Service 支持**：可监控 AKS Automatic 与 AKS Arc 连接的集群。
- **更多预置仪表盘**：借助新增的 Azure Container App 监控仪表盘、带 OpenTelemetry 指标的 Azure Monitor Application Insights 仪表盘，以及包含 GPU 监控的 High Performance Computing 仪表盘，快速可视化数据。

> 💡 **译注**：Azure Managed Grafana 是 Microsoft 托管运行的 Grafana 服务，而 "Azure Monitor dashboards with Grafana" 是嵌在 Azure Portal 内的轻量版本——两者都基于 Grafana OSS/Enterprise 代码，但计费、网络与管理方式不同。

---

## 总结

**关键结论**

- 支持 Azure Data Explorer：可视化来自这个快速、全托管数据分析服务的数据，它面向海量数据流提供实时与时序分析
- 支持 Grafana Explore：向新建或已有的仪表盘添加查询与可视化，无需编辑仪表盘即可探索或修改面板查询
- 增强的 Azure Kubernetes Service 支持：可监控 AKS Automatic 与 AKS Arc 连接的集群

**行文脉络**

- Azure Monitor dashboards with Grafana 如何工作
- 新特性：支持 Grafana Explore、新增预置仪表盘等

*（本段由正文结构与核心要点自动整理。）*
