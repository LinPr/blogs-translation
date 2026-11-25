# 更低的观测账单、更短的 MTTR……企业为什么迁移到 Grafana Cloud

> 原文标题：Lower observability bills, reduced MTTR, and more: why companies migrate to Grafana Cloud
> 原文链接：https://grafana.com/blog/lower-observability-bills-reduced-mttr-and-more-why-companies-migrate-to-grafana-cloud/
> 发布日期：2024-09-24

---


## 核心要点

- 作为加密领域最大的流动性网络，Paradigm 约占全球加密货币期权流量的 40%
- 想进一步了解 ComplyAdvantage 的迁移，可以观看 Wilson 在 ObservabilityCON 2023 的演讲，并阅读这篇博客
- 「现在我们用一个工具处理可观测性相关的一切，」Actian 首席云运维工程师 Suleyman Kutlu 在 ObservabilityCON 2023 的一次演讲中说
- 想进一步了解 Actian 使用 Grafana Cloud 的体验，可以看他们的 ObservabilityCON 2023 演讲
- 正因如此，我们看到不少用户从别的工具开始他们的可观测性之旅，后来决定迁移到 Grafana Cloud——我们全托管的云上可观测性平台

## 导读

选择可观测性方案要考虑很多因素。即便经过仔细权衡，有时候你最初投入的平台仍无法满足需求，尤其是当组织成长与演进时。（全文分 3 个小节展开。）

---

正因如此，我们看到不少用户从别的工具开始他们的可观测性之旅，后来决定迁移到 Grafana Cloud——我们全托管的云上可观测性平台。促使他们迁移到 Grafana Cloud 的常见原因有若干——从更低的观测账单、更短的 MTTR，到整体更好的客户体验。

本文由三家公司分享他们为什么从另一个可观测性平台迁移到 Grafana Cloud，以及迁移后获得的收益。

下图示意迁移前后的典型差异：

```
  迁移前                        迁移后
  ┌──────────┐                 ┌──────────────────────────┐
  │ tool A   │ 合成监控        │       Grafana Cloud      │
  ├──────────┤                 │  ┌────────┐ ┌─────────┐  │
  │ tool B   │ 指标            │  │ metrics│ │  logs   │  │
  ├──────────┤                 │  └────────┘ └─────────┘  │
  │ tool C   │ 日志            │  ┌────────┐ ┌─────────┐  │
  └──────────┘                 │  │ traces │ │ synthetic│ │
   三个 tool + 三个 agent      │  └────────┘ └─────────┘  │
   排障要来回切换 console      └──────────────────────────┘
                                 单一视图 + 单一 agent
```

## 1. 提升开发效率、降低 MTTR

作为加密领域最大的流动性网络，[Paradigm](https://www.paradigm.co/) 约占全球加密货币期权流量的 40%。该公司平台提供多资产、多工具的按需流动性统一入口——为了维护和管理这个平台，Paradigm 的开发团队依赖 Grafana Cloud 与 Grafana Cloud Logs。

不过情况并非一直如此。在迁移到 Grafana Cloud Logs 之前，团队用另一个平台做日志，但他们觉得「需要从日志里得到的一些洞察就是拿不到」，Paradigm 前软件架构师 Jameel Al-Aziz 在 2023 年说道。

最终，转向 Grafana Cloud 帮助团队显著提升了日志与监控能力，带来更高的开发者参与度、对数据更强的信任，以及更好的问题诊断与解决能力。

「一个巨大的收益是开发者的幸福感，」Al-Aziz 说。「评判一个日志工具是否成功，我会看参与度，看团队是否真的在用。我们在 Grafana Cloud Logs 上看到的参与度令人吃惊。我们先在几个人心里种下种子，然后非常自然地，越来越多的人开始用它。」

据 Al-Aziz 说，迁移后诊断和解决问题的耗时也显著改善。

「用之前的平台，所有人都怕登录进去找信息，」他说。「现在，我们有（多位）人看日志、用不同方式切片切块，并且有信心找到信息和根因。完全是另一回事了。」

进一步了解 Paradigm [迁移到 Grafana Cloud Logs](https://grafana.com/blog/2023/05/22/why-paradigm-switched-to-grafana-cloud-inside-their-observability-stack/?pg=lower-observability-bills-reduced-mttr-and-more-why-companies-migrate-to-grafana-cloud&plcmt=in-text)的故事。

## 2. 更契合的文化（以及「革命性」的成果）

[ComplyAdvantage](https://complyadvantage.com/) 是一家合规与风险管理工具提供商，深知对系统的完整可见性有多关键。

为此，该公司每天处理约 60 亿个 span，还不包括流经 [Istio](https://istio.io/)（一个帮助运行分布式微服务应用的开源服务网格）的那些，ComplyAdvantage 首席 SRE Adam Wilson 解释道。在他 [ObservabilityCON 2023 的演讲](https://grafana.com/events/observabilitycon/2023/how-complyadvantage-overhauled-observability-with-grafana-opentelemetry/?pg=lower-observability-bills-reduced-mttr-and-more-why-companies-migrate-to-grafana-cloud&plcmt=in-text)中，Wilson 介绍该公司还有约 41 个 Kubernetes 集群和近 2,000 个节点，其中约 20% 的指标序列在 [OpenTelemetry](https://opentelemetry.io/) 里，其余在 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)。

ComplyAdvantage 选择 OpenTelemetry，是因为它开源且厂商中立，还因为它的开箱即用 instrumentation。「你只需几行代码就能获得最大收益，」Wilson 说。

ComplyAdvantage 也用过自建的 Grafana OSS，但最终为日志迁移到了另一个专有可观测性平台。然而迁移之后，团队觉得他们的文化与所选厂商不合。

「非常像我们说的不是同一种语言，」Wilson 谈到那家厂商时说。于是他们再次开始寻找新的可观测性后端厂商。

在与 Grafana Labs 沟通之后，他说带着 Grafana Cloud 回到 Grafana 的根系「完全说得通」。Grafana 的开源背景很有吸引力，于是双方技术团队做了交流，「一切都契合得好得多得多」，Wilson 说。

Wilson 说，ComplyAdvantage 迁移到 Grafana Cloud 的周期相对较短，因为他们本来就在用 OpenTelemetry。由于 Grafana Cloud 与 OpenTelemetry 原生集成，团队不需要重新实现 SDK。

在 ComplyAdvantage 新的可观测性基础设施中，应用监控数据进入他们的网关，这些网关现在使用 span metrics。流经第一层 OpenTelemetry 网关的每条 trace，其元数据与指标都被提取出来，然后直接发往 Grafana Cloud。

迁移到 Grafana Cloud 完成后，公司里人们的工作方式也变了。「对我们来说，最大的变化是人们开始用数据讲故事，」Wilson 解释道。例如公司 CEO 现在会用基础设施数据，来支撑与客户和合作伙伴关于他们如何使用 ComplyAdvantage 的对话。

「能对产品、对销售、对业务那一侧产生这种影响——仅仅通过在应用里拿到一些请求 header——真的是革命性的，」Wilson 说。

想进一步了解 ComplyAdvantage 的迁移，可以观看 [Wilson 在 ObservabilityCON 2023 的演讲](https://grafana.com/events/observabilitycon/2023/how-complyadvantage-overhauled-observability-with-grafana-opentelemetry/?pg=lower-observability-bills-reduced-mttr-and-more-why-companies-migrate-to-grafana-cloud&plcmt=in-text)，并阅读这篇[博客](https://grafana.com/blog/2024/04/05/how-complyadvantage-built-a-more-flexible-observability-strategy-with-opentelemetry-and-grafana-cloud/?pg=lower-observability-bills-reduced-mttr-and-more-why-companies-migrate-to-grafana-cloud&plcmt=in-text)。

## 3. 单一视图（以及更多成本节省）

[Actian](https://www.actian.com/) 是 HCLSoftware 的数据分析与管理事业部，运行着一套分布式 IT 基础设施，由分布在美国 AWS、Azure 与 Google Cloud Platform 上的 70 多个 Kubernetes 集群组成。为了获得对这些基础设施的可见性，团队过去依赖三种不同的可观测性工具——以及三个不同的 agent——分别负责合成监控、指标与日志。

然而这套配置的挑战在于，团队必须支持和维护三个割裂的工具。而且一旦要排查问题，他们得在这三个工具之间来回跳，才能找到需要的答案。

为了统一监控环境，他们转向了 Grafana Cloud。

「现在我们用一个工具处理可观测性相关的一切，」Actian 首席云运维工程师 Suleyman Kutlu 在 [ObservabilityCON 2023 的一次演讲](https://grafana.com/events/observabilitycon/2023/how-actian-created-customizable-observability-tool-with-grafana/?pg=lower-observability-bills-reduced-mttr-and-more-why-companies-migrate-to-grafana-cloud&plcmt=in-text)中说。「我们不需要为了分析一场危机或事故而在多个 console 之间切换。」

除 Grafana Cloud 外，团队还用 Grafana k6 做性能测试、用 Grafana Faro 做真实用户监控，并为非生产环境部署了 Grafana OSS，从而把可观测性策略延伸到 dev、测试、staging 与生产。

「有了 Grafana，我们能在每个环境实现同等程度的可观测性。过去因为成本，这是不可能的，」Kutlu 说，并继续道:「相同的代码、相同的 agent、相同程度的可观测性与仪表盘，所以我们能在开发环境更早发现问题，并在上生产前修好。」

团队还看到，从之前三个可观测性平台迁移到 Grafana Cloud 后「成本大幅下降」——并且随着他们继续推进 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)，预计还会省更多。Adaptive Metrics 是 Grafana Cloud 中的一项能力，利用 AI/ML 技术大规模分析可观测性数据，让团队把未使用与部分使用的指标聚合成低基数版本以削减成本。

想进一步了解 Actian 使用 Grafana Cloud 的体验，可以看他们的 [ObservabilityCON 2023 演讲](https://grafana.com/events/observabilitycon/2023/how-actian-created-customizable-observability-tool-with-grafana/?pg=lower-observability-bills-reduced-mttr-and-more-why-companies-migrate-to-grafana-cloud&plcmt=in-text)。

> 💡 **译注**：MTTR（Mean Time To Recovery/Repair，平均恢复时间）衡量的是从故障发生到服务恢复的平均耗时。它由「检测 → 定位 → 修复」三段构成，可观测性工具主要影响前两段。文中 Paradigm 的收益——开发者愿意看日志、能自己找到根因——正是压缩「定位」这一段。

---

## 总结

**关键结论**

- 作为加密领域最大的流动性网络，Paradigm 约占全球加密货币期权流量的 40%
- 想进一步了解 ComplyAdvantage 的迁移，可以观看 Wilson 在 ObservabilityCON 2023 的演讲，并阅读这篇博客
- 「现在我们用一个工具处理可观测性相关的一切，」Actian 首席云运维工程师 Suleyman Kutlu 在 ObservabilityCON 2023 的一次演讲中说

**行文脉络**

- 1. 提升开发效率、降低 MTTR
- 2. 更契合的文化（以及「革命性」的成果）
- 3. 单一视图（以及更多成本节省）

*（本段由正文结构与核心要点自动整理。）*
