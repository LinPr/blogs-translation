# 如何用 Grafana Cloud 监控方案快速获得运维洞察

> 原文标题：How to quickly gain operational insights using Grafana Cloud monitoring solutions
> 原文链接：https://grafana.com/blog/how-to-quickly-gain-operational-insights-using-grafana-cloud-monitoring-solutions/
> 发布日期：2024-08-28

---


## 核心要点

- 截至本文发布，这套合集里已有 100 多个流行的可观测性目标，包括 Linux 主机、数据库、Kubernetes 集群与 NGINX 服务器
- 方案（Solutions）——也就是人们熟知的集成（integrations）——提供一套精心策划的 Grafana 仪表盘与最佳实践告警默认值
- 一条有主见的遥测采集与存储路径，减少决策疲劳并让你快速上手
- 我们将深入这些 Grafana Cloud 监控方案的细节，包括它们是什么、能提供哪类洞察，以及 Grafana Alloy 在其中扮演什么角色
- 最常见的情况是，你会与方案提供的开箱即用仪表盘打交道

## 导读

Grafana Cloud 是开始采集与可视化遥测数据最简单的方式。借助这个全托管、云端托管的平台，即便是可观测性新手也能立刻上手——而 Grafana Cloud 面向数十种数据源的监控方案正是其中很大一部分原因。（全文分 4 个小节展开。）

---

本篇博文中，我们将深入这些 Grafana Cloud 监控方案的细节，包括它们是什么、能提供哪类洞察，以及 Grafana Alloy 在其中扮演什么角色。

## Grafana Cloud 监控方案是什么？

那么，Grafana Cloud 监控方案究竟是什么？很高兴你问这个问题。方案（Solutions）——也就是人们熟知的[集成（integrations）](https://grafana.com/docs/grafana-cloud/integrations/?pg=blog&plcmt=body-txt)——提供一套精心策划的 Grafana 仪表盘与最佳实践告警默认值。截至本文发布，这套合集里已有 100 多个流行的可观测性目标，包括 Linux 主机、数据库、Kubernetes 集群与 NGINX 服务器。借助 Grafana Cloud，你可以在几分钟内搭起一套预配置的、基于 Prometheus 与 Grafana 的可观测性栈。

方案同时也是「有主见的（opinionated）」，这样你就不必为了获得基础设施健康与性能的有价值洞察而陷入决策疲劳。这套有主见的配置中，一部分是 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 的预定义、经过测试的配置，专门用来采集你基础设施的遥测数据。

它们列在 Grafana Cloud 连接控制台的「Integrations」之下。（还没有 Grafana Cloud 账号？你今天就可以注册我们的[永久免费](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)套餐！）

## Grafana Alloy 是什么？

Grafana Alloy 是我们开源的 OpenTelemetry Collector 发行版。在方案的语境中，Alloy 负责采集遥测数据并将其转发到恰当的 Grafana Cloud 后端。

在很多情况下，这意味着 Alloy 进程会实例化一个或多个 Prometheus Exporter 或 OpenTelemetry Collector，以有效地从你基础设施中提取遥测数据。

大多数方案都包含日志的可视化与洞察，因此你通常需要在服务运行的主机上[安装 Alloy](https://grafana.com/docs/alloy/latest/set-up/install/?pg=blog&plcmt=body-txt)，以便访问那些日志。这意味着你可能会有许多分布式的 Alloy 安装，即便是同一个方案也是如此。以[监控 Windows](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-windows-exporter/?pg=how-to-quickly-gain-operational-insights-using-grafana-cloud-monitoring-solutions&plcmt=in-text) 的方案为例：它让你获得对整批 Windows 系统的洞察，而其中每个节点都会有各自独立的 Alloy 安装。

当然，你并不局限于只在 Grafana Cloud 的监控方案中使用 Alloy。Alloy 可以配置为从多个来源采集并转发遥测。例如，你可以只部署一个 Alloy 实例，从多个兼容 Prometheus 的端点抓取指标。

想进一步了解 Alloy，请参阅我们的[技术文档](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)。

## 我能期待哪类洞察？

现在我们来看看你能获得哪种洞察。最常见的情况是，你会与方案提供的开箱即用仪表盘打交道。

### 仪表盘

这些仪表盘通常被设计为提供某个特定服务在整批机器上的总览。如果你在总览层面发现想进一步探索的东西，每个仪表盘都配有细粒度变量，让你把范围缩小到服务的特定实例。

这通常还包括链接到同一监控方案中的其他仪表盘，它们会展示某个领域的更详细视图。例如，你可以下钻查看单台 Windows 实例的 CPU 与整体系统健康状况。

给定被观测的服务，可视化总是以最有用的形式呈现遥测数据。例如在上面 Windows 的截图中，[USE 方法](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=how-to-quickly-gain-operational-insights-using-grafana-cloud-monitoring-solutions&plcmt=in-text#use-method)被大量使用。对于更偏服务导向的方案，则常用 [RED 方法](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=how-to-quickly-gain-operational-insights-using-grafana-cloud-monitoring-solutions&plcmt=in-text#red-method)。想进一步了解这些以及其他常见可观测性方法，请查看我们的[技术文档](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=how-to-quickly-gain-operational-insights-using-grafana-cloud-monitoring-solutions&plcmt=in-text#common-observability-strategies)。

### 告警

方案还包含针对常见故障模式的详细告警。下图以我们的 [MySQL 监控方案](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-mysql/?pg=how-to-quickly-gain-operational-insights-using-grafana-cloud-monitoring-solutions&plcmt=in-text)为例，展示了其包含的告警。

内置告警经过精心设计，能随你运行的服务与流量规模变化而适配。例如，你可能会在「大比例请求导致错误」时收到告警，而不是收到某个静态数字或速率。这个区别很重要：对每秒只有几百个请求的服务来说，每秒一百个错误可能是灾难性的；但对每秒处理数万个请求的服务来说，它只是「噪音」。

你并不限于监控方案捆绑的那些告警。一旦你配置好 Grafana Alloy 并开始采集指标，就可以自由设置更贴合你特定需求或 SLA 的告警。

## 我为什么要用 Grafana Cloud 监控方案？

总的来说，Grafana Cloud 的监控方案让你能快速搭起一套可观测性栈。你不需要任何先前经验，甚至不需要对可观测性了解很多。它们的存在是为了帮助新手与有经验的用户同样获得对承载其应用的基础设施的全面视图。它们也提供了一条通往更深、更贴合自身需求的洞察与用户体验的跑道。

Grafana Cloud 监控方案提供：

- 一条有主见的遥测采集与存储路径，减少决策疲劳并让你快速上手
- 预配置的仪表盘来可视化这些遥测
- 精心整理的告警规则，帮你起步并发现常见问题

想今天就上手 Grafana Cloud 监控方案，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/install-and-manage-integrations/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意一个 Grafana Cloud 监控方案的构成与数据流：

```
  ┌───────────────────────────────────────────────────────────────┐
  │  被观测目标（例：Windows 主机群）                             │
  │    node-1        node-2        node-3        …                │
  └────┬──────────────┬──────────────┬────────────────────────────┘
       │              │              │   每台主机各自安装一份 Alloy
       ▼              ▼              ▼
  ┌─────────┐    ┌─────────┐    ┌─────────┐
  │ Alloy   │    │ Alloy   │    │ Alloy   │
  │（预定义 │    │         │    │         │
  │ 配置）  │    │         │    │         │
  ├─────────┤    └────┬────┘    └────┬────┘
  │ 实例化  │         │              │
  │ Prom    │         │              │
  │ Exporter│         │              │
  │ /OTel   │         │              │
  │ Collector│        │              │
  └────┬────┘         │              │
       └──────────────┴──────────────┘
                      │ 遥测数据
                      ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  Grafana Cloud 后端（Mimir / Loki / Tempo）                   │
  └───────────────────────────┬───────────────────────────────────┘
                              ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  方案包（Solution / Integration）                             │
  ├───────────────────────────────────────────────────────────────┤
  │  ① 总览仪表盘（整批机器）                                     │
  │       └─ 细粒度变量 → 下钻到单个实例                         │
  │       └─ 跨仪表盘跳转（单实例 CPU / 系统健康）               │
  │  ② 告警规则（针对常见故障模式）                               │
  │       └─ 基于比例而非静态数值 → 随流量规模自适应              │
  │  ③ Alloy 的预定义、已测试配置                                 │
  └───────────────────────────────────────────────────────────────┘

  两种方法论按服务类型选择：
  ┌────────────────────┬──────────────────────────────────────────┐
  │ USE（资源视角）    │ Utilization / Saturation / Errors        │
  │                    │ → 用于主机、Windows 等基础设施目标       │
  ├────────────────────┼──────────────────────────────────────────┤
  │ RED（服务视角）    │ Rate / Errors / Duration                 │
  │                    │ → 用于面向服务的方案                     │
  └────────────────────┴──────────────────────────────────────────┘
```

> 💡 **译注**：文中「你并不限于只用方案里的告警」这句其实点出了 Solutions 的设计定位——它是**起点而非终点**。方案给的是「有主见」的默认值（opinionated defaults），省掉的是选择成本（装什么 exporter、开哪些面板、告警阈值设多少），但它不妨碍你在同一批指标上按自己的 SLA 定义告警。另外那句「每秒一百个错误对几百 QPS 是灾难、对数万 QPS 是噪音」是告警设计里最常被违反的原则：**告警应基于比例/错误率而非绝对计数**，否则要么在低流量服务上漏报，要么在高流量服务上天天误报。USE 与 RED 两个方法论的区分也值得记住：USE 看资源（利用率/饱和度/错误），RED 看请求（速率/错误/时延），选错视角会让仪表盘看起来齐全但抓不到真正的问题。

---

## 总结

**关键结论**

- 截至本文发布，这套合集里已有 100 多个流行的可观测性目标，包括 Linux 主机、数据库、Kubernetes 集群与 NGINX 服务器
- 方案（Solutions）——也就是人们熟知的集成（integrations）——提供一套精心策划的 Grafana 仪表盘与最佳实践告警默认值
- 一条有主见的遥测采集与存储路径，减少决策疲劳并让你快速上手

**行文脉络**

- Grafana Cloud 监控方案是什么？
- Grafana Alloy 是什么？
- 我能期待哪类洞察？
- 我为什么要用 Grafana Cloud 监控方案？

*（本段由正文结构与核心要点自动整理。）*
