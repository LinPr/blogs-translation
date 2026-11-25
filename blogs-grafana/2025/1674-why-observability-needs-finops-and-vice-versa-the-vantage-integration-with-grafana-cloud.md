# 为什么可观测性需要 FinOps，反之亦然：Vantage 与 Grafana Cloud 的集成

> 原文标题：Why observability needs FinOps, and vice versa: the Vantage integration with Grafana Cloud
> 原文链接：https://grafana.com/blog/why-observability-needs-finops-and-vice-versa-the-vantage-integration-with-grafana-cloud/
> 发布日期：2025-02-07

---


## 核心要点

- 设想一个在 EC2 实例上运行应用的初创公司
- 这就是我们发布 Grafana Cloud 集成的原因，它让团队更容易把 FinOps 原则引入可观测性实践
- 可观测性： 借助可观测性，你需要持续优化监控，以改进系统洞察并减少停机
- 能够跟踪并监控你的每一个可观测性工具，有助于识别成本驱动因素，并为向其他利益相关方解释基础设施相关决策提供依据
- 组织也可以利用这些相似之处，为可观测性策略引入财务意识

## 导读

*Ben Schaechter 是 Vantage 的联合创始人兼 CEO，Vantage 是一个云成本管理平台，为每位工程师提供可执行的洞察。*（全文分 2 个小节展开。）

---

可观测性工具改变了我们监控基础设施与应用的方式，让团队能对复杂的多云环境中的性能获得完整可见性。

但伴随着基础设施的规模化，成本也随之上升，组织不得不问：我的成本花到哪里去了——*以及为什么*？此外，你某个云环境中的配置变更，可能会对整体可观测性成本产生意外的负面影响。

在 [Vantage](https://www.vantage.sh/)，我们相信管理这些成本的第一步，是在每个月的账单到来之前先对成本获得可见性。能够跟踪并监控你的每一个可观测性工具，有助于识别成本驱动因素，并为向其他利益相关方解释基础设施相关决策提供依据。可以把它理解为"对可观测性的可观测性"——因为理解这些成本与监控性能同样重要。

本文中，我将阐述可观测性与 FinOps 之间的相似之处，以及它们如何协同工作。我还会介绍 Vantage 的 [Grafana Cloud 集成](https://docs.vantage.sh/connecting_grafana)，它面向我们共同的用户——那些尚未完全集中在 Grafana 上，但仍希望把 FinOps 集中起来，以便对全部基础设施与可观测性支出获得更多洞察与更好控制的人。

## 把 FinOps 引入可观测性

FinOps，也称云财务运营（cloud financial operations），是跨职能团队协作管理云成本以最大化价值的实践。每个团队——无论是工程、财务还是运营团队——都朝着相同的财务目标努力。

可观测性也能在 FinOps 方程中扮演重要角色。拆开来看，很容易发现许多基本 FinOps 原则与可观测性实践高度一致。看看以下这些相似之处：

- 团队间协作：

  - **FinOps：** 跨职能团队（如工程、财务与运营）共同监控成本、识别成本超支并维护预算。
  - **可观测性：** 工程团队共同确保系统被持续监控、识别瓶颈并维护系统可靠性。
- 用实时数据做决策：

  - **FinOps：** 工程与财务团队使用实时成本与用量数据来辅助云相关决策，而不是等账单在每月打到银行账户。
  - **可观测性：** 工程团队使用实时系统指标快速识别并解决性能问题，确保系统健康处于最佳状态。
- 持续改进：

  - **FinOps：** 成本管理是一个持续迭代的过程，尤其在基础设施规模化时。
  - **可观测性：** 借助可观测性，你需要持续优化监控，以改进系统洞察并减少停机。

### 关注指标，也留意成本

组织也可以利用这些相似之处，为可观测性策略引入财务意识。设想一个在 [EC2 实例上运行应用](https://www.vantage.sh/blog/datadog-vs-grafana-cost#pricing-scenario-1-metrics-and-visualizations-for-ec2)的初创公司。团队有生产与开发环境的混合，需要对其基础设施的 CPU 利用率、内存使用与网络流量获得可见性。

起初，团队在所有实例上启用监控，每分钟采集一次数据；然而随着可观测性足迹增长，账单也水涨船高。团队意识到，虽然这种持续的数据采集提供了重要数据，但成本也在增加——尤其当定价与活跃指标、实例与用户数量挂钩时。

在评估这种做法的总成本影响后，团队考虑成本优化策略。他们调整数据采集间隔，并精细筛选哪些指标对洞察真正重要。这样团队就不会为任何未使用的特性付费。把 FinOps 与可观测性结合后，工程团队能更好地理解基础设施使用模式，财务团队能保持季度预算可控，整个组织则能确保其监控成本可持续地扩展。

下图示意这种"用量—成本—洞察"的反馈闭环：

```
    ┌────────────────┐   采集间隔/指标筛选    ┌────────────────┐
    │ 业务与基础设施 │──────────────────────▶│ 可观测性用量   │
    │ (EC2 / K8s ...)│                       │ active series  │
    └────────────────┘                       │ GB logs/traces │
             ▲                               └───────┬────────┘
             │                                       │ 计费
             │                                       ▼
    ┌────────┴────────┐   成本归因与预算     ┌────────────────┐
    │ 工程决策        │◀─────────────────────│ 账单 / API     │
    │ 调整采集、降基数│   异常与预算告警      │ billed usage   │
    └─────────────────┘                       └────────────────┘
```

闭环的关键在于"成本能被归因到具体指标与团队"，否则优化无从下手。

## 可观测性遇上云成本管理

可观测性对管理现代基础设施很重要——但它不应以牺牲成本效率为代价。这就是我们发布 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 集成的原因，它让团队更容易把 FinOps 原则引入可观测性实践。

Grafana Cloud 已有计费 Dashboard 与 [billed usage API](https://grafana.com/docs/grafana-cloud/developer-resources/api-reference/cloud-api/?pg=blog&plcmt=body-txt#billed-usage)，让用户可以直接访问这些数据，了解成本去向。但如果你还没有把所有可观测性服务集中到 Grafana Cloud 这样一个平台上，管理与确定总体拥有成本（TCO）就会很困难。通过与 Vantage 合作，管理多个服务的 Grafana 用户可以聚合他们在所有服务上的支出数据。

通过使用 Grafana 的 billed usage API，Vantage 摄取并可视化与关键用量指标相关的成本，例如：

- metrics 的活跃 series 数量
- logs 与 traces 的 GB 数
- Grafana 与 Grafana IRM 的用户数

![](https://grafana.com/media/blog/2025/02/vantage/vantage-grafana.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Vantage 有多个[云厂商集成](https://www.vantage.sh/integrations)，因此团队不必孤立地管理可观测性成本，而是可以把 Grafana Cloud 成本与主云厂商（如 AWS、Azure、Google Cloud）的成本放在一起查看。Vantage 提供[成本报表](https://www.vantage.sh/features/cost-reports)、[异常检测](https://www.vantage.sh/features/cost-anomaly-alerts)、[预算管理](https://www.vantage.sh/features/budgets)，以及创建[成本分摊 segment](https://www.vantage.sh/features/segments) 与[虚拟 tag](https://www.vantage.sh/features/virtual-tagging)的能力——这些都与 Grafana Cloud 集成兼容。

除主流云厂商外，Vantage 还集成了许多与 Grafana 相同的外部数据源，因此用户可以把它已经在 Grafana 中监控并做 Dashboard 的工具（如 Datadog、MongoDB、GitHub）的成本进行对比。

> 💡 **译注**：Grafana Cloud 按用量计费，核心维度是 metrics 的 active series 数、logs/traces 的摄取量 GB 以及用户席位。FinOps 视角下，"active series"是唯一需要主动治理的维度——通过 Adaptive Metrics 把低价值指标降基数，往往能带来最大幅度的降本。

### 开始使用 Vantage 与 Grafana Cloud 的集成

准备好开始了吗？注册一个[免费的 Vantage 账号](https://console.vantage.sh/signup)，今天就把它连接到你的 Grafana Cloud 账号，开始优化你的可观测性支出。更多细节见 [Vantage 博客](https://www.vantage.sh/blog/vantage-launches-support-grafana)，连接账号与上手说明见 [Vantage 文档](https://docs.vantage.sh/connecting_grafana)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 设想一个在 EC2 实例上运行应用的初创公司
- 这就是我们发布 Grafana Cloud 集成的原因，它让团队更容易把 FinOps 原则引入可观测性实践
- 可观测性： 借助可观测性，你需要持续优化监控，以改进系统洞察并减少停机

**行文脉络**

- 把 FinOps 引入可观测性
- 可观测性遇上云成本管理

*（本段由正文结构与核心要点自动整理。）*
