# 数据源、可视化与应用：扩展与定制 Grafana 指南

> 原文标题：Data sources, visualizations, and apps: A guide to extending and customizing Grafana
> 原文链接：https://grafana.com/blog/data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana/
> 发布日期：2025-02-26

---


## 核心要点

- 1. 数据源（Data sources） 2. 面板（Panels，即可视化） 3. 应用（Apps）
- 如果你五月要去 GrafanaCON 2025，也可以参加我们的创建自定义数据源插件的动手实验课
- 1. Grafana 2. Enterprise 3. Community 4. Commercial 5. Private
- 它内置了广泛的数据源，让你无论数据存在哪里都能查询；内置了可视化，帮你快速理解数据；还有应用，可以在同一个包里提供完整的可观测性方案
- Commercial 插件为第三方服务提供集成，由该服务的厂商开发与支持

## 导读

Grafana 的可扩展性一直是它成功的关键之一。它内置了广泛的数据源，让你无论数据存在哪里都能查询；内置了可视化，帮你快速理解数据；还有应用，可以在同一个包里提供完整的可观测性方案。（全文分 5 个小节展开。）

---

除这些内置能力之外，我们还有庞大的[插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)生态，进一步延伸 Grafana 的触角，支撑广泛用例——从监控[运行在 Kubernetes 集群中的应用](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/?pg=solutions-kubernetes-monitor&plcmt=in-text)到[可视化太阳和月亮的位置](https://grafana.com/grafana/plugins/fetzerch-sunandmoon-datasource/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)。

本文中，我们会帮你理解如何用插件扩展 Grafana。我们会概述三种主要插件类型、插件签名级别（signature level），以及如何在我们的目录中找到所需内容。读完后，你会对 Grafana 插件生态有更清晰的理解，并知道如何今天就开始用插件构建你的可观测性策略。

## Grafana 插件的类型

插件是一个组件，它通过增加查询与可视化数据的新方式来扩展 Grafana。它们帮你按自己独特的可观测性需求定制 Grafana。

Grafana 插件主要有三种类型：

1. 数据源（Data sources）
2. 面板（Panels，即可视化）
3. 应用（Apps）

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们逐一细看。

### 1. 数据源

[数据源插件](https://grafana.com/grafana/plugins/data-source-plugins/?pg=blog&plcmt=body-txt)与外部数据源通信，并把数据以 Grafana 能理解的格式返回。添加一个数据源插件后，你可以立刻在现有任何 Grafana Dashboard 中使用该数据源的数据。

例如，你可以用数据源插件从 [MongoDB](https://grafana.com/grafana/plugins/grafana-mongodb-datasource/?pg=blog&plcmt=body-txt) 或 [Google BigQuery](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=blog&plcmt=body-txt) 等数据库查询数据。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

想了解更多数据源如何工作，请参考我们的[技术文档](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt)。如果你五月要去 [GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt)，也可以参加我们的[创建自定义数据源插件的动手实验课](https://grafana.com/events/grafanacon/2025/hands-on-labs/build-a-custom-data-source-for-grafana/?pg=blog&plcmt=body-txt)。

### 2. 面板

面板插件让你把新型可视化加入 Grafana Dashboard，例如[按钮](https://grafana.com/grafana/plugins/speakyourcode-button-panel/?pg=blog&plcmt=body-txt)面板。它们可以与数据源配合，帮你可视化返回的数据，也可以是完全独立的 widget，例如[文本](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/text/?pg=blog&plcmt=body-txt)面板。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

想了解更多如何使用面板，请参考我们的[面板与可视化文档](https://grafana.com/docs/grafana/latest/panels-visualizations/?pg=blog&plcmt=body-txt)。

### 3. 应用

应用插件最基础的用法，是把新的数据源、可视化与 Dashboard 打包成一个可安装的包以简化上手。但它们能做到更多：在 Grafana 内添加自定义页面，这些页面可以包含由我们的 [Scenes 框架](https://grafana.com/blog/2024/10/31/grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)驱动的丰富、动态 Dashboard。它们还可以通过 UI 扩展为 Grafana 的某些部分添加新能力——例如在 Dashboard 面板菜单中声明一起事故。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你也可以用应用插件——例如 [Zabbix](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/?pg=blog&plcmt=body-txt) 与 [Azure Cloud Native Monitoring](https://grafana.com/grafana/plugins/azure-monitor-app/?pg=blog&plcmt=body-txt)——快速上手监控这些系统。下面是我们的 Kubernetes 监控应用的一个示例，展示集群概览。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 签名级别

所有 Grafana 插件都经过数字[签名](https://grafana.com/docs/grafana/latest/administration/plugin-management/?pg=blog&plcmt=body-txt/#plugin-signatures)，以确保未被篡改，并被归入不同签名级别。签名级别表明插件作者是谁、如何获得支持，以及插件可以如何分发。

签名级别有五种：

1. Grafana
2. Enterprise
3. Community
4. Commercial
5. Private

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们逐一拆解它们的差异与含义。

> 💡 **译注**：签名（signature）是 Grafana 对插件包的完整性校验机制，它与"签名级别"是两个概念——级别只是元数据，标明责任归属；签名本身是必须的，否则插件默认不被加载（除非在配置中显式允许未签名插件）。

### 1. Grafana

签名级别为 Grafana 的插件由 Grafana Labs 开发与维护。这类插件可再分为两个子类：**core** 与 **external**。

Grafana 自带一组默认可用的数据源与可视化，这些被称为 "core" 插件，例如[时间序列面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=blog&plcmt=body-txt)与 [PostgreSQL 数据源](https://grafana.com/grafana/plugins/grafana-postgresql-datasource/?pg=blog&plcmt=body-txt)。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 2. Enterprise

还有以 [Grafana Enterprise 插件](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)形式提供的额外数据源，它们包含在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt)中，也可以随 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 一起购买。它们同样可在 [Grafana Cloud 免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)中使用，方便任何人试用。Enterprise 插件的例子包括 [Jira](https://grafana.com/grafana/plugins/grafana-jira-datasource/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)、[Cloudflare](https://grafana.com/grafana/plugins/grafana-cloudflare-datasource/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text) 与 [Databricks](https://grafana.com/grafana/plugins/grafana-databricks-datasource/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 3. Community

Grafana 有活跃的开源社区，这[同样延伸到我们的插件生态](https://grafana.com/blog/2024/09/27/convert-your-dashboards-into-comprehensive-web-applications-with-the-business-suite-for-grafana/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)。Community 插件通常由个人为自己的工作甚至爱好而开发与维护；它们是开源的，并在插件目录中分发，方便你加进自己的 Grafana 实例。一些流行的 Community 插件有 [Prometheus AlertManager 数据源](https://grafana.com/grafana/plugins/camptocamp-prometheus-alertmanager-datasource/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)与 [Business Charts 面板](https://grafana.com/grafana/plugins/volkovlabs-echarts-panel/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 4. Commercial（也称 Partner）

Commercial 插件为第三方服务[提供集成](https://grafana.com/partnerships/integrations/?pg=blog&plcmt=body-txt)，由该服务的厂商开发与支持。

Commercial 插件的例子包括 [Google Cloud Logging 数据源](https://grafana.com/grafana/plugins/googlecloud-logging-datasource/?pg=blog&plcmt=body-txt)、[Embrace 应用](https://grafana.com/grafana/plugins/embraceio-metric-app/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)以及 [Oracle Cloud Infrastructure Metrics 数据源](https://grafana.com/grafana/plugins/oci-metrics-datasource/?pg=blog&plcmt=body-txt)。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

***注：**如果你是潜在合作伙伴，想了解更多关于发布 Commercial 数据源的信息，请联系 [integrations@grafana.com](mailto:integrations@grafana.com)。*

### 5. Private

你也可以用我们的[开发者工具](https://grafana.com/developers/plugin-tools/?pg=blog&plcmt=body-txt)创建自定义插件，在你自己的 Grafana 实例上使用，例如连接内部的专有数据库。这些被称为 Private 插件。它们不会发布在 Grafana 插件目录中，也不能安装到 Grafana Cloud。

## 支持矩阵

现在我们已经梳理了不同的 Grafana 插件类型与签名级别，来看看它们是如何获得支持的。

下表把各种插件签名级别映射到具体的支持类型：

|  |  |  |  |
| --- | --- | --- | --- |
| **签名（Signature）** | **归属方（Owner）** | **目录中可用** | **支持方** |
| Grafana / Enterprise | Grafana Labs | 是 | Grafana Labs（对 core、external 与 Enterprise 提供完整支持） |
| Community | 开发者 | 是 | 开源社区开发者/用户 |
| Commercial | 合作伙伴 | 是 | 合作伙伴 |
| Private | 开发者 | 否 | 开发者 |

***注：**想了解更多关于 Grafana 插件支持级别的信息，请参考我们的[插件政策](https://grafana.com/legal/plugins/?pg=blog&plcmt=body-txt)。*

所有 Grafana 签名级别的插件都由 Grafana Labs 官方支持。这意味着客户可以联系我们的支持团队寻求帮助，任何人都可以使用我们的[官方 GitHub 仓库](https://github.com/grafana/grafana/issues)报告问题、bug 与功能请求。

Community 插件不由 Grafana Labs 维护或创建，因为它们由我们开源社区的成员开发。要报告问题或提出请求，你应参考我们插件目录中该插件页面上的说明。你也可以在我们的官方[社区论坛](https://community.grafana.com/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)或[社区 Slack](https://slack.grafana.com/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)上提问。支持 Community 插件的方式有很多，例如给 GitHub 仓库加星、通过 pull request 贡献代码，或通过 GitHub sponsorship 赞助。

对 Commercial 插件，你需要直接联系拥有该插件的厂商来报告问题或提出请求。

## 在哪里找到插件

发现与安装插件最方便的地方就在 Grafana 内部。管理员可以进入插件目录，浏览可用的数据源、可视化（面板）与应用。

![](https://grafana.com/media/blog/2025/02/plugins-guide/plugins-guide-11.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

目录会告诉你已安装了哪些插件、哪些有可用更新，以及诸如某插件何时被[弃用](https://grafana.com/legal/plugin-deprecation/?pg=data-sources-visualizations-and-apps-a-guide-to-extending-and-customizing-grafana&plcmt=in-text)（不再维护）等其他关键信息。

目录也提供在[我们的网站上](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)，任何人都能浏览可用插件。

下图示意三种插件类型在 Grafana 中的位置关系：

```
 ┌─────────────────────────── Grafana 实例 ───────────────────────────┐
 │                                                                    │
 │  ① 数据源插件               ② 面板插件             ③ 应用插件      │
 │  ┌──────────────┐          ┌──────────────┐      ┌──────────────┐ │
 │  │ 外部数据源   │          │ 可视化类型   │      │ 打包：数据源 │ │
 │  │  MongoDB     │          │  Button      │      │ + 可视化     │ │
 │  │  BigQuery    │          │  Canvas      │      │ + Dashboard  │ │
 │  │  PostgreSQL  │          │  Text        │      │ + 自定义页面 │ │
 │  └──────┬───────┘          └──────┬───────┘      │ + UI 扩展    │ │
 │         │ 返回 DataFrame          │ 渲染         └──────┬───────┘ │
 │         └──────────┬──────────────┘                     │         │
 │                    ▼                                    │         │
 │            ┌───────────────┐                            │         │
 │            │  Dashboard    │◀───────────────────────────┘         │
 │            └───────────────┘                                      │
 └────────────────────────────────────────────────────────────────────┘
```

数据源负责"取数"，面板负责"画图"，应用负责把一套东西打包并扩展 UI。

## 下一步

准备好开始扩展 Grafana 了吗？注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)（如果你还没有），今天就开始探索这些可能性！

如果你[发布过 Grafana 插件](https://grafana.com/developers/plugin-tools/publish-a-plugin/publish-a-plugin/?pg=blog&plcmt=body-txt)，或者为某个具体用例使用了插件，并想与更广泛的社区分享你的故事，我们很想听到。请发邮件到 [stories@grafana.com](mailto:stories@grafana.com)，简要说明你提议的主题及相关细节。你的洞察不仅对同行 Grafana 用户有用，也为 Grafana Labs 团队提供与未来改进相关的重要信息。

感谢阅读，期待很快收到你的来信！

---

## 总结

**关键结论**

- 1. 数据源（Data sources） 2. 面板（Panels，即可视化） 3. 应用（Apps）
- 如果你五月要去 GrafanaCON 2025，也可以参加我们的创建自定义数据源插件的动手实验课
- 1. Grafana 2. Enterprise 3. Community 4. Commercial 5. Private

**行文脉络**

- Grafana 插件的类型
- 签名级别
- 支持矩阵
- 在哪里找到插件
- 下一步

*（本段由正文结构与核心要点自动整理。）*
