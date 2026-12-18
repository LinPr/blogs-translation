# 托管监控入门

> 原文标题：Introduction to Managed Monitoring
> 原文链接：https://victoriametrics.com/blog/introduction-to-managed-monitoring/
> 发布日期：2024-06-12

---


## 核心要点

- 一位 Datadog 用户曾在 2022 年因 6500 万美元账单而广为人知
- 大多数生产软件（包括监控系统的组件）会频繁发布关键安全更新与缺陷修复，必须及时应用以避免缺陷与安全漏洞
- 实现强有力的安全与合规保证
- 相比综合可观测性平台，聚焦型平台提供更实惠的替代方案，但功能范围更有限
- 而采用托管监控服务，对提供服务的公司来说是例行公事，过程会顺畅得多

## 导读

在软件语境中，「监控」是一个统称，指对基础设施或应用的可观测能力。它可以涵盖 metrics、logs、traces，以及任何其他能提供运行中应用、服务器或其他设备相关信息的遥测数据。监控帮助你在客户之前发现问题，并加快任何漏网问题的解决速度。（全文分 12 个小节展开。）

---

托管监控（managed monitoring）是指由另一家公司运行你监控系统的部分或全部。这把运行监控系统的复杂性外包给了专精于此的专家。自建并管理监控系统很复杂，需要：

- 管理基础设施
- 招募专业人才
- 处理故障（它们往往与应用故障相关联）
- 实现强有力的安全与合规保证

本文将介绍市场上不同类型的托管监控服务，以及为什么你可能会考虑选用其中之一来管理你的监控基础设施。

## 托管监控服务的类型

市面上的托管监控服务很多，挑一个来用可能令人望而生畏。市场上的服务构成一个光谱，从极简到全功能。在做选择时，永远存在「全功能服务的成本」与「围绕极简服务自建系统所需的工程时间」之间的取舍。

把候选服务分组、再判断哪一组最适合你的组织，可以让决策更轻松。本节我们对托管监控服务分组，并讨论每组的优缺点。

## 综合可观测性平台

在托管监控光谱的全功能端，是综合可观测性平台。这类服务超越了记录 logs、metrics 与性能追踪，还提供更细致的洞察与可视化。例如 Datadog 在核心监控功能之外还提供 CI 集成与模拟用户流程。

这一组的示例服务包括：

- [Datadog](https://www.datadoghq.com/)
- [New Relic](https://newrelic.com/)
- [Dynatrace](https://www.dynatrace.com/)
- [Grafana Cloud](https://grafana.com/products/cloud/)

这些服务功能丰富，对于尚未有监控方案、或希望尽量减少内部运行监控所需工程量的公司来说非常合适。

另一方面，综合可观测性平台通常是你能用到的最贵的托管监控服务，而且定价结构很少透明。一位 Datadog 用户曾[在 2022 年因 6500 万美元账单而广为人知](https://blog.pragmaticengineer.com/datadog-65m-year-customer-mystery/)。此外，这类服务往往像封闭生态，与之集成、以及将来迁离都更困难。

## 聚焦型可观测性平台

有时你并不需要综合可观测性平台那些花哨功能。聚焦型可观测性平台同样提供托管服务，但只围绕少数关键功能。例如你可能只是得到一个托管的 [ELK stack](https://www.elastic.co/elastic-stack) 来处理 logs、metrics 与 traces。

这一组的示例服务包括：

- [Elastic](https://www.elastic.co/)
- [Logz.io](http://Logz.io/)
- [Honeycomb.io](http://Honeycomb.io/)
- [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)

相比综合可观测性平台，聚焦型平台提供更实惠的替代方案，但功能范围更有限。对于内部已经在运行某种技术、希望转向托管模式的团队，它是很好的选择。对于希望节省成本、又不确定是否需要更综合平台那些功能的组织，聚焦型平台同样是很好的选项。

[VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 是一个聚焦型可观测性平台，提供托管的指标存储与查询。它自带大量集成（[Prometheus](https://docs.victoriametrics.com/victoriametrics/#how-to-scrape-prometheus-exporters-such-as-node-exporter)、[Datadog](https://docs.victoriametrics.com/victoriametrics/integrations/datadog/)、[Grafana](https://docs.victoriametrics.com/victoriametrics/integrations/grafana/) 等），并围绕 VictoriaMetrics 著称的资源效率构建了透明的定价模型。

## 托管 Prometheus 服务

市场上最简的托管监控服务是托管 Prometheus 服务。这类服务只是替你托管和管理 Prometheus。它提供了监控基础设施的核心，但仅此而已。

这一组的示例服务包括：

- [Amazon Managed Service for Prometheus](https://aws.amazon.com/prometheus/)
- [Azure Monitor managed service for Prometheus](https://learn.microsoft.com/en-us/azure/azure-monitor/essentials/prometheus-metrics-overview)
- [Google Cloud Managed Service for Prometheus](https://cloud.google.com/stackdriver/docs/managed-prometheus)

这一组服务通常比其他组略便宜，且多由大型云厂商提供。它们一般能与这些云厂商的其他产品很好地集成，对于已经身处某个生态、或打算在监控周边自建部分基础设施的团队是很好的选择。

另一方面，这一组服务差不多是托管监控里最简陋的，如果你不想在监控上投入太多工程精力，它可能不适合你。更低月费的代价，是工程师更高的实施与维护成本。

下图示意三类服务在「功能范围」与「自建工作量」之间的位置：

```
  功能范围
     ▲
     │  ┌───────────────────────────────┐
     │  │ 综合可观测性平台               │  Datadog / New Relic /
     │  │ 全功能、封闭生态、价格最高      │  Dynatrace / Grafana Cloud
     │  └───────────────────────────────┘
     │        ┌───────────────────────────────┐
     │        │ 聚焦型可观测性平台             │  Elastic / Logz.io /
     │        │ 少数关键功能、价格透明          │  Honeycomb / VM Cloud
     │        └───────────────────────────────┘
     │              ┌───────────────────────────────┐
     │              │ 托管 Prometheus 服务           │  AWS / Azure / GCP
     │              │ 只托管 TSDB，其余自己搭         │
     │              └───────────────────────────────┘
     └──────────────────────────────────────────────────────▶ 需要自建的工程量
```

## 为什么用托管监控服务而不是自建？

多数人会同意监控很重要，但到底该购买托管监控服务还是自建，就更难判断了。一个常见误解是「托管监控更贵、自建更便宜」。这有时成立，但实际情况比这复杂得多。

## 专业能力与支持

没有什么比「遭遇大规模故障、却对所宕系统知之甚少」更糟的了。大多数工程师并非每天都与监控和可观测性打交道，所以当监控系统宕掉时，会令人心惊。

选择托管监控服务的一个优势是：你把「保持监控运行」的责任外包给了以构建监控系统为全职工作的工程师。这意味着你的系统宕机频率更低；而当它真的宕机时，故障也往往能更快修复。

在最初搭建系统时，能请到有经验的工程师也会带来巨大差别。自建监控系统时，你很可能同时在积累专业能力。这对项目中的工程师很有成就感，但也意味着项目耗时更长、要交学费。而采用托管监控服务，对提供服务的公司来说是例行公事，过程会顺畅得多。

## 成本效益

一个容易掉入的陷阱是：把基础设施成本只当作所运行服务器的成本。这忽略了团队为保持基础设施运行所投入的搭建与后续维护时间。到达一定规模后，就需要专门的运维与工程团队来保障系统顺畅运行。

自建服务器时，即便在云上，开通一台新服务器也要花时间。这促使许多组织保留过剩容量。虽然这解决了负载意外尖峰的问题，但可能造成浪费、抬高成本。托管服务可以非常快速地扩容，让你按实际负载匹配实例规格。

并非所有托管监控服务对所有企业都更具成本效益——许多服务定价不透明，导致你最终付的钱超出预期。如果成本是你决策的因素之一，购买前务必审视定价结构。正因如此，VictoriaMetrics Cloud 在设计上注重[价格透明](https://victoriametrics.com/products/cloud/#pricing)。你始终能预知月底的 VictoriaMetrics 账单是多少。

## 可扩展性

确保监控体系容量充足，与确保应用容量充足一样具有挑战性。除了管理硬件资源，你还要把监控软件与密钥预置到新服务器上，并做负载均衡。Kubernetes 之类的软件能解决其中许多挑战，但那样你就得自己运行 Kubernetes 集群，而它本身也很复杂。

除了容量挑战，扩展监控服务往往需要同时扩展多个组件。当服务是单一可复制组件时就已经够难了，多个组件会让问题难度呈指数上升。突然间，组件不再线性扩展，你必须识别并消除瓶颈。

托管监控服务是解决这一扩展挑战的好办法。监控供应商让你点一下按钮，就能在几分钟内获得一个额外实例或一个更大的实例。

## 维护

任何系统都需要维护，而维护构成了总拥有成本的很大一部分。大多数生产软件（包括监控系统的组件）会频繁发布关键安全更新与缺陷修复，必须及时应用以避免缺陷与安全漏洞。

自建监控系统时，你的团队要为应用这些更新负责。这对工程师是时间黑洞，因为其中涉及兼容性测试、平滑替换版本，有时还要回滚坏版本。

托管监控服务可以替你管理更新，从而缓解这部分成本。更进一步，服务方的工程师是更新自家软件的专家。这能带来更顺畅的更新和更低的总拥有成本。

## 停机

监控服务的停机不像面向用户的应用停机那样关键，但这就好比说「火灾报警器的停机不如真正的火灾关键」。两种情况下，提前预警都很有价值，缺少它组织就会暴露在风险中。

如果自建监控基础设施宕掉，你可能恰好在关键时期失去对应用或基础设施的洞察。更糟的是，自建系统更可能与你的应用共享部分底层基础设施，这意味着监控可能恰好在最需要它的时候宕掉。

使用托管监控服务，把停机的责任交给专家，也让你的工程师不必知道如何修复坏掉的监控系统。此外，卖给你监控服务的公司有强烈动机通过 SLA 与声誉风险来避免停机。这意味着托管服务遭遇停机的可能性通常低于你自己拼装的方案。

## 安全与合规

构建安全的系统很难——网络安全专家薪酬高昂是有原因的。使用托管监控服务的一个优势是：加固系统抵御攻击的工作大部分已经完成。托管服务能够默认把最佳实践应用到客户身上，并持续跟进最新安全建议，因为这正是它们的全职工作。

同理，满足监管合规也可能是一笔巨大成本。许多托管监控服务已内置合规能力，因为运营这些服务的公司已经取得了必要认证。例如 Datadog 为其日志产品提供 [PCI 合规](https://www.datadoghq.com/blog/datadog-pci-compliance-log-management-apm/)。

## 专注于核心业务

企业之所以成功，是因为擅长制造自己的产品或提供自己的服务。企业不必为了成功而擅长监控，也不应该如此。

「把一件事做好」的 [Unix 哲学](https://en.wikipedia.org/wiki/Unix_philosophy)同样适用于企业。举例来说，假设一家企业运营在线商店。其核心业务需要招聘 Web 开发者。但要自建监控栈，他们要么得把这些 Web 开发者培养成基础设施专家，要么还得另招基础设施工程师。这两种选择的成本都很高，对监控而言未必划算。托管监控提供了更实惠的替代方案，让企业专注于核心工作。

---

VictoriaMetrics 是一个高性能、完全开源的时间序列数据库，可与现有监控栈集成。如果你有兴趣为自己的业务尝试托管监控，何不看看 VictoriaMetrics Cloud？[VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 不仅提供 VictoriaMetrics 的企业级功能，还提供透明的定价与出色的资源及成本效率。

> 💡 **译注**：**托管监控（managed monitoring）** 与「SaaS 可观测性」不完全等同：前者强调「谁负责运行这套系统」，可以是托管开源组件（如托管 Prometheus、托管 Grafana 栈），也可以是厂商自研平台。判断是否划算的关键不是月费高低，而是把「基础设施 + 专业人力 + 维护 + 合规」的总拥有成本（TCO）一起算进去——这正是文中反复强调的视角。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [prometheus](https://victoriametrics.com/blog/tags/prometheus/)
- [metrics](https://victoriametrics.com/blog/tags/metrics/)
- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [managed prometheus](https://victoriametrics.com/blog/tags/managed-prometheus/)
- [victoriametrics cloud](https://victoriametrics.com/blog/tags/victoriametrics-cloud/)
- [managed monitoring](https://victoriametrics.com/blog/tags/managed-monitoring/)

---

## 总结

**关键结论**

- 一位 Datadog 用户曾在 2022 年因 6500 万美元账单而广为人知
- 大多数生产软件（包括监控系统的组件）会频繁发布关键安全更新与缺陷修复，必须及时应用以避免缺陷与安全漏洞
- 实现强有力的安全与合规保证

**行文脉络**

- 托管监控服务的类型
- 综合可观测性平台
- 聚焦型可观测性平台
- 托管 Prometheus 服务
- 为什么用托管监控服务而不是自建？
- 专业能力与支持
- 成本效益
- 可扩展性

*（本段由正文结构与核心要点自动整理。）*
