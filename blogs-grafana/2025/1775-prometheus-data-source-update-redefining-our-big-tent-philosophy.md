# Prometheus 数据源更新：重新定义我们的"大帐篷"理念

> 原文标题：Prometheus data source update: Redefining our big tent philosophy
> 原文链接：https://grafana.com/blog/prometheus-data-source-update-redefining-our-big-tent-philosophy/
> 发布日期：2025-06-17

---


## 核心要点

- 随着我们不断扩充超过 100 个 Grafana 插件的目录，我们一直专注于为 Grafana 开发更贴合各项具体技术的专用数据源
- 在我们最近的第三届年度可观测性调查中，受访用户平均在 Grafana 中配置了 16 个数据源，员工超过 5,000 人的公司平均为 24 个
- 为监控第三方工具维护 100+ Grafana Cloud 集成
- 安装与迁移细节见我们的 Azure Monitor Managed Service for Prometheus 文档
- 各种规模的公司都采用了大量开源与商业工具，来监控不断膨胀的基础设施、应用，甚至物理设备

## 导读

随着我们不断扩充超过 100 个 Grafana 插件的目录，我们一直专注于为 Grafana 开发更贴合各项具体技术的专用数据源；在我们最近的第三届年度可观测性调查中，受访用户平均在 Grafana 中配置了 16 个数据源，员工超过 5,000 人的公司平均为 24 个；为监控第三方工具维护 100+ Grafana Cloud 集成。全文分 2 个小节展开。

---

> **注意：** 这篇博客最初发布于 2024 年 8 月 6 日。我们更新了它，以反映针对 Microsoft Azure 的 Prometheus 支持变化以及我们的路线图。

随着我们不断扩充超过 100 个 Grafana 插件的目录，我们一直专注于为 Grafana 开发更贴合各项具体技术的专用数据源。

一个例子就是我们对核心 Prometheus 数据源的更新。去年我们弃用了原 Prometheus 数据源中的 AWS 认证，并创建了一个专门服务 AWS 用例的新插件：[Amazon Managed Service for Prometheus 插件](https://grafana.com/grafana/plugins/grafana-amazonprometheus-datasource/?pg=blog&plcmt=body-txt&tab=overview)。如果你使用 Amazon Managed Prometheus（AMP），可以在[我们的 Amazon Managed Service for Prometheus 文档](https://grafana.com/grafana/plugins/grafana-amazonprometheus-datasource/?pg=blog&plcmt=body-txt&tab=overview)中了解如何安装或迁移到新插件。

最近，我们在 Grafana 12 中弃用了原 Prometheus 数据源的 Microsoft Azure 认证，并构建了一个专门服务 Azure 用例的新插件：[Azure Monitor Managed Service for Prometheus](https://grafana.com/grafana/plugins/grafana-azureprometheus-datasource/?pg=blog&plcmt=body-txt)。用户现在可以用 [Azure 当前的用户认证方式](https://learn.microsoft.com/en-us/azure/app-service/configure-authentication-user-identities)连接 Azure Monitor Managed Prometheus 数据源。安装与迁移细节见[我们的 Azure Monitor Managed Service for Prometheus 文档](https://grafana.com/grafana/plugins/grafana-azureprometheus-datasource/?pg=blog&plcmt=body-txt)。

我们将继续探索如何让 Grafana 生态中的其它数据源随着时间推移变得更专用。

## 更大的"大帐篷"

这种对数据源更精细的聚焦，反映了我们"在用户所在之处满足用户"的承诺。

今天的可观测性是一个复杂的空间。各种规模的公司都采用了大量开源与商业工具，来监控不断膨胀的基础设施、应用，甚至物理设备。在我们最近的[第三届年度可观测性调查](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt#so.-many.-tools.)中，受访用户平均在 Grafana 中配置了 16 个数据源，员工超过 5,000 人的公司平均为 24 个。

对本文读者来说，可观测性工具的这轮爆发一直是 Grafana Labs 顺风前行的大潮，这不应让人意外——多亏我们对"大帐篷"（big tent）理念的坚持。我们相信组织应当掌握自己的可观测性策略、有自由选择自己的工具，并有能力把所有数据汇聚到一个视图里，无论数据在哪里。因此，Grafana 迅速成为集中式可观测性的事实标准可视化工具。

但这些年，我们对"大帐篷"代表什么的理解也在演进。我们仍然优先考虑软件互操作性，但"大帐篷"也意味着**把数据源之间有意义的差异呈现出来**，让用户能形成清晰预期，避免被迫按最小公分母去解决问题。这些差异既体现在 API 上，也体现在每个上游项目的价值观上。

在我们看来，由开源与基金会运营项目提供的数据源，应当只与上游 API 兼容，并体现项目的厂商中立性。与这些开源项目相邻、拥有自己 API 与差异的厂商同样受邀进入大帐篷：你可以构建贴合自身技术的专用数据源，同时触达 Grafana 社区。（潜在合作伙伴可发邮件至 [integrations@grafana.com](mailto:integrations@grafana.com) 咨询与我们直接合作发布商业数据源。）但无论来自商业伙伴还是社区，我们都相信每个数据源都应有清晰的目的，并朝那个目标靠拢。

Prometheus 是个突出例子。经过十年的发展，这个开源项目已成长为时间序列指标数据的黄金标准，是整个行业企业的关键基础设施。它仍然是 [Cloud Native Computing Foundation](https://www.cncf.io/)（CNCF）治理下一个活跃而独立的项目，无数开源贡献者持续演进代码以应对挑战，繁荣的社区提供了庞大的支持体系。

我们核心 Prometheus 数据源的用户应当预期：这个数据源会紧密镜像该社区内开发与支持的功能。数据源本身不应过度复杂，也不应用那些从 Prometheus 项目分叉出去的专有功能来混淆用户。

同时，Prometheus 轨道上的专有项目应当作为**独立数据源**来构建并受到欢迎。这就是为什么我们为使用 Amazon Managed Prometheus（AMP）的 Grafana 用户提供了 Amazon Managed Service for Prometheus 插件——它支持平台特定的 AWS Signature Version 4 认证。

这也是为什么我们鼓励 Azure Monitor managed service for Prometheus 的用户使用 Azure Monitor Managed Service for Prometheus 数据源——它支持 Azure 的认证方式（例如 app registration、managed identity 等）。

## 下一步

我们认为这种"大帐篷"方式是一个我们在行业中看到的自然演进——因为我们持续收到新数据源的请求，它们跨越各种许可模式，支持各种平台特定认证、查询语言、特性等等。

但互操作性仍然是我们路线图的主要驱动力之一。我们为 Grafana 维护[100+ 插件](https://grafana.com/grafana/plugins/all-plugins/?pg=blog&plcmt=body-txt)，为监控第三方工具维护 [100+ Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/?pg=prometheus-data-source-update-redefining-our-big-tent-philosophy&plcmt=in-text)。我们的开源项目——包括 Grafana LGTM Stack 背后的核心技术（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 用于日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用于可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 用于 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 用于指标）——都构建在"大帐篷"原则之上。我们也为 Prometheus（我们是第一位的企业贡献者）与 OpenTelemetry 等开源项目做贡献，重点是让[两个项目之间更可互操作](https://grafana.com/blog/2024/11/06/prometheus-3.0-and-opentelemetry-a-practical-guide-to-storing-and-querying-otel-data/?pg=prometheus-data-source-update-redefining-our-big-tent-philosophy&plcmt=in-text)。

虽然这是我们当前对"大帐篷"与互操作性的思考，但我们希望继续倾听社区、合作伙伴与用户的声音，以更好地改进我们的方式。如果你有反馈、问题或疑虑，请联系团队 [integrations@grafana.com](mailto:integrations@grafana.com)。

我们还创建了一份[公开路线图](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-24-roadmap-for-new-data-sources/?pg=blog&plcmt=body-txt)，展示 Grafana Labs、我们的合作伙伴与社区正在构建的所有数据源插件。Grafana Cloud 用户现在可以看到我们当前的计划、申请新插件、为已有请求投票，或用想法和需求评论。

无论你以何种方式参与我们的社区，我们都希望听到你的声音，了解如何让 Grafana 的"大帐篷"更大更好。

---

下图示意"数据源分家"前后：核心数据源只做上游 API，平台专有部分独立成插件。

```
 改造前（一个大帐篷 = 一个数据源什么都能连）
 ┌──────────────────────────────────────────────────────┐
 │  Prometheus 数据源（核心）                            │
 │  ├── 标准 PromQL / 上游 API                          │
 │  ├── AWS SigV4 认证（AMP 专有）                       │
 │  └── Azure 认证（Azure Monitor Prom 专有）            │
 └──────────────────────────────────────────────────────┘
        │  问题：专有逻辑与上游功能纠缠，用户预期混乱
        ▼
 改造后（大帐篷 = 多个目的明确的数据源共享同一个可视化层）
 ┌──────────────────────────────────────────────────────┐
 │  Grafana（统一可视化 / 统一告警 / 统一权限）           │
 └───┬──────────────┬───────────────┬───────────────────┘
     │              │               │
     ▼              ▼               ▼
 ┌─────────┐  ┌──────────────┐  ┌────────────────────┐
 │ 核心     │  │ Amazon       │  │ Azure Monitor      │
 │Prometheus│  │ Managed      │  │ Managed Service    │
 │ 数据源   │  │ Prometheus   │  │ for Prometheus     │
 ├─────────┤  ├──────────────┤  ├────────────────────┤
 │ 只镜像   │  │ + AWS SigV4  │  │ + app registration │
 │ 上游 API │  │   认证       │  │ + managed identity │
 │ 厂商中立 │  │ 平台专有      │  │ 平台专有            │
 └─────────┘  └──────────────┘  └────────────────────┘
     开源项目是什么样，就是什么样     专有差异各归各家，各自说清
```

> 💡 **译注**：这篇是理解 Grafana "大帐篷"理念演进的关键文档。旧理解是"能连所有东西就行"；新理解是"能连所有东西，但**不把差异抹平**"。后者更实际：如果为了统一而让核心 Prometheus 数据源兼容各家认证，那么上游 Prometheus 新增一个特性时，这个数据源就无法如实反映——用户也就无法判断"我用的到底是 Prometheus 还是某个厂商的变体"。

> 💡 **译注**：注意这只是**认证方式的迁移**，不是数据格式或查询语言的改变。核心 Prometheus 数据源依然能查 AMP 和 Azure Monitor Prometheus 的 PromQL——只是不能再用它做 AWS/Azure 的平台认证。迁移时只需要换数据源插件，dashboard JSON 基本不用改。

> 💡 **译注**：文中"避免按最小公分母去解决问题"（avoid solving for the lowest common denominator）是个精准的表达：当两个工具被强行塞进同一个抽象时，你能用的功能只会是两边的交集。而把差异显式化后，用户可以选择"我就要用 AMP 的优势"，而不是被迫放弃。

> 💡 **译注**：调查数据"平均 16 个数据源、大公司 24 个"值得记下来——它解释了两件事：一是为什么"统一可视化层"有巨大价值（16 个数据源放一个视图里）；二是为什么"每个数据源都要专用"变得必要（24 个数据源的认证、查询、特性差异不可能被一个通用插件容纳）。

---

## 总结

**关键结论**

- 随着我们不断扩充超过 100 个 Grafana 插件的目录，我们一直专注于为 Grafana 开发更贴合各项具体技术的专用数据源
- 在我们最近的第三届年度可观测性调查中，受访用户平均在 Grafana 中配置了 16 个数据源，员工超过 5,000 人的公司平均为 24 个
- 为监控第三方工具维护 100+ Grafana Cloud 集成

**行文脉络**

- 更大的"大帐篷"
- 下一步

*（本段由正文结构与核心要点自动整理。）*
