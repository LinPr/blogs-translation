# 美国国防部如何用 Grafana 推进 OSS 与 DevSecOps 现代化

> 原文标题：How the DoD is embracing OSS and DevSecOps modernization with Grafana
> 原文链接：https://grafana.com/blog/how-the-dod-is-embracing-oss-and-devsecops-modernization-with-grafana/
> 发布日期：2024-06-21

---


## 核心要点

- 去年，Platform One 发布了 Big Bang 2.0，以降低入门门槛，让平台默认免费且开放
- 作为该转变的一部分，Big Bang 2.0 还把链路追踪从 Jaeger 迁移到 Tempo，因为它与自身技术栈集成得更好
- DoD 大规模使用开源已有数十年，但它越来越成为国防软件项目的起点，用以减少依赖、避免厂商锁定，并部署为云与微服务而构建的工具
- 发现代化推进中优先考虑开源，以及 Grafana 如何支持这些努力
- 去年，DoD 公开发布了一份软件现代化计划，不仅把速度、也把软件开发与管理中的更高质量与更好保护列为优先项

## 导读

谈到可观测性，我们相信开源最终会胜出。这一观点被广泛类型的用户所认同，无论他们身处[汽车制造](https://grafana.com/blog/2023/09/25/how-to-monitor-slos-with-grafana-grafana-loki-prometheus-and-pyrra-inside-the-daimler-truck-observability-stack/?pg=how-the-dod-is-embracing-oss-and-devsecops-modernization-with-grafana&plcmt=in-text)、[银行业](https://grafana.com/blog/2022/11/28/how-banco-itau-tracks-1.5b-daily-metrics-on-prem-and-in-aws-with-grafana-and-observability/?pg=how-the-dod-is-embracing-oss-and-devsecops-modernization-with-grafana&plcmt=in-text)还是[航运业](https://grafana.com/blog/2024/03/22/how-shipping/third-party-logistics-companies-reduce-mttr-and-increase-uptime-with-the-grafana-lgtm-stack/?pg=how-the-dod-is-embracing-oss-and-devsecops-modernization-with-grafana&plcmt=in-text)。（全文分 2 个小节展开。）

---

美国联邦政府是又一个证明这一点的行业——即便是在最严格的安全与合规要求下运作的机构，也把 OSS 视为首选方案。本文简要介绍美国国防部（DoD）如何在更广泛的软件开发现代化推进中优先考虑开源，以及 Grafana 如何支持这些努力。

## OSS 与软件工厂

DoD [大规模使用开源](https://dodcio.defense.gov/Open-Source-Software-FAQ/#q-does-the-dod-already-use-open-source-software)已有数十年，但它越来越成为国防软件项目的起点，用以减少依赖、避免厂商锁定，并部署为云与微服务而构建的工具。在[2022 年的一份备忘录](https://dodcio.defense.gov/portals/0/documents/library/softwaredev-opensource.pdf)中，DoD CIO John Sherman 写道，该部门倾向于「在购买专有产品之前先采用现有的政府或 OSS 方案」，并补充说「OSS 构成了软件定义世界的基石，对于更快交付软件至关重要。」

去年，DoD 公开发布了一份[软件现代化计划](https://dodcio.defense.gov/Portals/0/Documents/Library/SW-Mod-I-PlanExecutiveSummary.pdf)，不仅把速度、也把软件开发与管理中的更高质量与更好保护列为优先项。这一转变的很大一部分是推动建立[软件工厂](https://en.wikipedia.org/wiki/Software_factory)生态，即构建一套工具与流程框架，把开发者使用的许多底层组件自动化。对 DoD 而言，这意味着建立一个以 DevSecOps 原则为基础的持续开发流水线。

> OSS 构成了软件定义世界的基石，对于更快交付软件至关重要。
>
> —— 美国国防部 CIO John Sherman

一个由软件工厂提供方组成的联盟已经出现，重点是[构建开放生态](https://coalition.dso.mil/about-us/)。其中一家提供方 [Platform One](https://p1.dso.mil/) 托管 CI/CD DevSecOps 流水线，并提供用于托管微服务的安全 Kubernetes 平台。Platform One 的核心产品包括 Big Bang——一个可定制的平台，旨在加速 DoD 内部的软件开发与部署。它提供一整套全面的工具与服务，包括基础设施配置、CI/CD 流水线、安全扫描，目前已被空军、陆军、海军等 DoD 军种使用。

去年，Platform One [发布了 Big Bang 2.0](https://docs-bigbang.dso.mil/latest/blog/big-bang-2-0/)，以降低入门门槛，让平台默认免费且开放。该版本的一大重点是把三个 Grafana Labs 开源项目纳入其中：[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 用于日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用于可视化、[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 用于 trace。

Big Bang 的默认技术栈从 Elasticsearch、Fluentbit、Kibana 的组合切换为 Promtail、Loki、Grafana，Platform One 给出的理由是用户资源成本更低，且核心功能没有许可要求。作为该转变的一部分，Big Bang 2.0 还把链路追踪从 Jaeger 迁移到 Tempo，因为它与自身技术栈集成得更好。

下图示意本次默认技术栈的替换：

```
   旧默认技术栈                        新默认技术栈
   ┌────────────────────┐            ┌────────────────────┐
   │ Elasticsearch      │            │ Loki               │  日志
   │ Fluentbit          │  ────────▶ │ Promtail           │  采集
   │ Kibana             │            │ Grafana            │  可视化
   └────────────────────┘            └────────────────────┘

   ┌────────────────────┐            ┌────────────────────┐
   │ Jaeger             │  ────────▶ │ Tempo              │  链路追踪
   └────────────────────┘            └────────────────────┘

   动因：资源成本更低、核心功能无许可要求、与栈内组件集成更好
```

## DoD 的软件工厂如何依赖 Grafana

无论哪个行业，Grafana 都很适合现代软件开发。它是一个中心化的可观测性平台，聚合来自各类数据源的数据，包括基础设施、应用与网络设备。这让软件工厂能在一块玻璃窗中全面了解整个生态，从而主动发现并解决问题。

开发者可以使用定制的、基于角色的仪表盘，立即洞察关键绩效指标（KPI），例如构建与部署指标、系统可用性、资源利用率。他们还可以用 Grafana 找出交付流程中的瓶颈与低效环节，从而提升系统可靠性。

想进一步了解 Grafana 如何帮助 DoD 团队更快、更可靠地完成部署，请发邮件到 [federal@grafana.com](mailto:federal@grafana.com)。也可以看看我们的[其他博客文章](https://grafana.com/blog/2021/09/29/the-u.s.-department-of-defense-formally-authorizes-grafana-grafana-enterprise-and-loki-for-its-100000-developers/?pg=how-the-dod-is-embracing-oss-and-devsecops-modernization-with-grafana&plcmt=in-text)，了解 [DoD 如何部署 Grafana](https://grafana.com/blog/2022/02/04/a-look-at-how-the-u.s.-department-of-defense-deploys-the-grafana-stack/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这里值得注意的政策背景是：DoD 在 2021 年就正式授权 Grafana、Grafana Enterprise 与 Loki 供其 10 万名开发者使用，这是 Grafana OSS 首次获得美国联邦政府层面的正式授权。对需要满足严格合规要求的组织，这相当于一个「许可清单」参考——选择已经有政府授权先例的开源组件，能显著降低采购与审批成本。另外 Big Bang 从 Jaeger 换到 Tempo 的理由不是功能更多，而是**与栈内其他组件的集成度更好**，这也是平台型选型的常见逻辑。

---

## 总结

**关键结论**

- 去年，Platform One 发布了 Big Bang 2.0，以降低入门门槛，让平台默认免费且开放
- 作为该转变的一部分，Big Bang 2.0 还把链路追踪从 Jaeger 迁移到 Tempo，因为它与自身技术栈集成得更好
- DoD 大规模使用开源已有数十年，但它越来越成为国防软件项目的起点，用以减少依赖、避免厂商锁定，并部署为云与微服务而构建的工具

**行文脉络**

- OSS 与软件工厂
- DoD 的软件工厂如何依赖 Grafana

*（本段由正文结构与核心要点自动整理。）*
