# 利用 OpenTelemetry 与 Grafana 观测、可视化并监控 Kubernetes 应用

> 原文标题：Leveraging OpenTelemetry and Grafana for observing, visualizing, and monitoring Kubernetes applications
> 原文链接：https://grafana.com/blog/leveraging-opentelemetry-and-grafana-for-observing-visualizing-and-monitoring-kubernetes-applications/
> 发布日期：2024-11-23

---


## 核心要点

- 尽管 OTel 的人气飙升，特别是在去年 KubeCon 上宣布 GA 之后，但 Prometheus 仍是核心基础设施监控领域的领导者，拥有超过 10,000 个集成
- 这消除了供应商锁定问题，使组织在未来决定更换工具时能显著降低迁移成本
- 这个「一个 dashboard 统一一切」的做法，不仅降低了采用 OpenTelemetry 的复杂度与成本，还让组织能主动管理和优化其 IT 基础设施
- 凭借其厂商中立的标准和对广泛语言的支持，OpenTelemetry 可以简化遥测数据采集、提升数据一致性，并强化整体可观测性策略
- 此外，采用分阶段推进的集成方式有助于控制成本、减少中断

## 导读

*Ken 拥有 15 年以上行业经验，是知名的信息与网络安全实践者、软件开发人员、作者和演讲者，专注于端点安全、安全大数据分析，以及《联邦信息安全管理法案》（FISMA）和 NIST 800-53 合规。围绕严格的联邦标准，Ken 曾为众多联邦机构提供咨询，包括国防信息系统局（DISA）、退伍军人事务部和人口普查局。*（全文分 4 个小节展开。）

---

如今，企业通过让开发者利用既有微服务和 Kubernetes 快速组合出新的应用能力，可以获得竞争优势。

例如，借助一个可复用微服务库，金融机构可以快速开发和部署实时欺诈检测或个性化客户洞察等新功能，而无需从零构建这些能力。这种模块化方式不仅加速了开发周期，还带来更大的灵活性和可扩展性。

同样，当一家零售企业把库存管理、支付处理和客户通知的微服务集成起来，它就能迅速适应市场变化和季节性需求，提升响应能力与客户满意度。这种通过微服务组合快速高效创新的能力，正在改变企业在数字时代的竞争与成功方式。

## 可组合应用的另一面

虽然微服务应用的可组合特性在敏捷性和模块化方面有明显优势，但它也为管理彼此割裂的遥测数据带来了可观的复杂度。当组织部署大量微服务——每个都有自己的技术栈和 CI/CD 流水线——就会面对海量异构遥测数据。

应用遥测、存储遥测、云与虚拟化遥测，再加上来自用户交互、IoT 设备、消息队列、数据库以及各类系统与网络遥测源的输入，共同构成了一幅碎片化的可观测性格局。这种碎片化会让组织淹没在数据孤岛中，难以获得系统性能与健康状况的统一视图。

这些彼此分离的遥测源之间缺乏集成，会导致盲点、低效的排障，以及运维开销上升，因为团队不得不费力地跨不同服务和基础设施组件关联数据。因此，管理和理解这些分布式遥测数据的巨大挑战，会削弱微服务本应带来的收益。

## OpenTelemetry 的重要性

组织需要覆盖整个技术栈的统一可观测性。实现这一点的一种方式是标准化到单一可观测性工具上，但这会造成严重的供应商锁定问题，让未来的工具更换变得复杂。[OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=leveraging-opentelemetry-and-grafana-for-observing-visualizing-and-monitoring-kubernetes-applications&plcmt=in-text) 提供了一种标准化、厂商中立的方式，用于为应用及其基础设施组件做插桩，从而生成一致、带上下文、以应用为中心的遥测数据。这消除了供应商锁定问题，使组织在未来决定更换工具时能显著降低迁移成本。

当然，标准化到单一工具在理论上听起来不错。但在实践中，组织往往会使用各种额外的可观测性工具和平台，例如 Prometheus、Jaeger、Zabbix、Fluentd、Elasticsearch、Nagios、OpenSearch、Zipkin、Skywalking 和 Logstash。这种多样性会导致数据孤岛和遥测数据管道不一致，而这些管道往往由组织内不同团队管理。

把这些孤岛吸收进 OpenTelemetry 通常是可行的，而且收益很高。凭借其厂商中立的标准和对广泛语言的支持，OpenTelemetry 可以简化遥测数据采集、提升数据一致性，并强化整体可观测性策略。

尽管如此，大多数组织在这样做时仍面临重大挑战。主要障碍包括：缺乏必要的技能和资源来快速、可靠地集成这些彼此分离的系统，以及这类工作带来的高成本。

为应对这些挑战，组织需要投入资源培训团队掌握 OpenTelemetry 及相关技术。此外，采用分阶段推进的集成方式有助于控制成本、减少中断。借助具备 OpenTelemetry 专业能力的专业服务或咨询公司，也能加快这一过程并确保更平稳的过渡。

## 通过 Loki、Mimir、Tempo、Beyla、Pyroscope 和 Alloy 加速 OpenTelemetry 落地

Grafana 的开源可观测性工具套件——Loki、Pyroscope、Mimir、Tempo、Alloy 和 Beyla——与 OpenTelemetry（OTel）互补，通过无缝集成简化和增强标准化遥测数据的采用。

OpenTelemetry 提供了一个框架，用于在组织技术栈的各个组件之间生成一致、带上下文的遥测数据。然而挑战在于如何有效地采集、存储和可视化这些数据。Grafana 的工具直接应对这些挑战，确保组织能够充分享受 OpenTelemetry 的好处，而不必承受随之而来的复杂度与成本。

- 例如，[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 通过提供可扩展、高效的日志聚合系统来补充 OpenTelemetry，它可以摄入并查询由 OTel 插桩应用产生的日志。
- [Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 进一步处理海量 metrics 数据，确保它们被高效存储、随时可用于分析。
- [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 则以其分布式追踪能力与 OpenTelemetry trace 无缝集成，让你获得跨微服务的请求流统一视图。
- [Pyroscope](https://grafana.com/oss/pyroscope/?pg=blog&plcmt=body-txt) 增加了持续 profiling，提供详细的性能洞察，并与 OTel 遥测数据建立上下文关联。
- [Beyla](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) 提供基于 eBPF 的自动插桩，确保所有遥测数据——logs、metrics、traces 或 profiles——都能在 Grafana 的统一 dashboard 中实时可视化和响应。

尽管 OTel 的人气飙升，特别是在去年 [KubeCon 上宣布 GA](https://www.cncf.io/blog/2023/11/07/opentelemetry-at-kubecon-cloudnativecon-north-america-2023-update/) 之后，但 Prometheus 仍是核心基础设施监控领域的领导者，拥有超过 10,000 个集成。Grafana 最新的 OSS 项目 [Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 是 Grafana Agent 的后继者，它整合了原有的可观测性代码库以及从各种棘手用例中得到的经验，打造出一个高效的 OTel Collector 发行版，同时也处理 Prometheus 兼容的 metrics。Alloy 通过 GitOps 友好的配置、原生集群、安全的 Vault 集成和内置调试工具等特性，支持更高级的用例。

这些工具合在一起，把 OpenTelemetry 丰富的遥测数据转化为可执行的洞察，提供连贯且全面的可观测性策略。组织既能受益于 OpenTelemetry 的标准化数据采集，又能利用 Grafana 强大的分析与可视化能力，从而得到更高效、更可靠、更具成本效益的可观测性方案。这种协同让团队能轻松关联和分析多样化的遥测数据，进而提升运维效率、改善系统性能。

下图示意各组件在整体链路中的位置：

```
   应用（K8s 上微服务）                      Grafana
   ┌───────────────┐                    ┌──────────────────┐
   │ OTel SDK 插桩 │──OTLP──┐           │ 统一 dashboard   │
   └───────────────┘        │           │                  │
   ┌───────────────┐        │           │  logs  ── Loki   │
   │ Beyla（eBPF） │────────┤           │  metrics ─ Mimir │
   │ 无侵入自动插桩│        │           │  traces ─ Tempo  │
   └───────────────┘        ▼           │  profiles        │
                    ┌───────────────┐   │      ─ Pyroscope │
                    │ Grafana Alloy │──▶│                  │
                    │ OTel Collector│   └──────────────────┘
                    │ 发行版 +      │            ▲
                    │ Prom 兼容采集 │────────────┘
                    └───────────────┘
                      统一采集 / 处理 / 路由
```

## 一个 dashboard 统一一切

Grafana 与 OpenTelemetry 的集成真正实现了「单一统一 dashboard 做全面可观测性」这一理念。通过把 OpenTelemetry 标准化遥测数据与语义约定的能力，同 Grafana 强大的工具套件（Loki、Pyroscope、Mimir、Tempo、Beyla 和 Alloy）结合起来，组织可以获得对系统前所未有的可见性。这种统一方式消除了通常困扰可观测性建设的数据孤岛与不一致，让团队能够快速、高效地关联 logs、metrics、traces 和 profiles。

借助 Grafana 直观的界面和强大的可视化能力，所有相关遥测数据都在一处可得，从而简化分析、加速排障。这个「一个 dashboard 统一一切」的做法，不仅降低了采用 OpenTelemetry 的复杂度与成本，还让组织能主动管理和优化其 IT 基础设施。最终得到的是更具韧性、更高效、性能更好的技术栈，在当今快节奏的数字格局中提供显著的竞争优势。

> 💡 **译注**：文中把「标准化到单一工具」和「标准化到开放标准」并列讨论，这两者的差别值得留意：前者锁定的是**产品**，后者锁定的是**数据格式与语义**。OpenTelemetry 的价值不在于它自己是个工具，而在于它把「遥测数据长什么样」这件事从各家 SDK 里抽了出来，所以 Loki/Mimir/Tempo/Pyroscope 这类后端可以随时替换而不必重写插桩代码。另外值得注意 Alloy 的定位：它是 OTel Collector 的一个发行版，而不是替代品，因此既能接 OTLP 也能接 Prometheus 的抓取协议——这正是「OTel 与 Prometheus 长期共存」这一现实的技术落点。

*想进一步了解 OpenTelemetry，请查阅完整的* *[《OpenTelemetry：挑战、优先级、采用模式与解决方案》报告](https://grafana.com/opentelemetry-report/?pg=leveraging-opentelemetry-and-grafana-for-observing-visualizing-and-monitoring-kubernetes-applications&plcmt=in-text)**。*

---

## 总结

**关键结论**

- 尽管 OTel 的人气飙升，特别是在去年 KubeCon 上宣布 GA 之后，但 Prometheus 仍是核心基础设施监控领域的领导者，拥有超过 10,000 个集成
- 这消除了供应商锁定问题，使组织在未来决定更换工具时能显著降低迁移成本
- 这个「一个 dashboard 统一一切」的做法，不仅降低了采用 OpenTelemetry 的复杂度与成本，还让组织能主动管理和优化其 IT 基础设施

**行文脉络**

- 可组合应用的另一面
- OpenTelemetry 的重要性
- 通过 Loki、Mimir、Tempo、Beyla、Pyroscope 和 Alloy 加速 OpenTelemetry 落地
- 一个 dashboard 统一一切

*（本段由正文结构与核心要点自动整理。）*
