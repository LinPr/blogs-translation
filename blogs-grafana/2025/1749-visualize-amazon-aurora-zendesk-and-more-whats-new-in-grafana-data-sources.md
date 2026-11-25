# 可视化 Amazon Aurora、Zendesk 等：Grafana 数据源有哪些新东西

> 原文标题：Visualize Amazon Aurora, Zendesk, and more: What's new in Grafana data sources
> 原文链接：https://grafana.com/blog/visualize-amazon-aurora-zendesk-and-more-whats-new-in-grafana-data-sources/
> 发布日期：2025-05-15

---


## 核心要点

- 今天，我们的目录里有超过 150 个数据源
- Grafana Labs 最大的目标之一，是帮你统一并挖掘数据的价值，无论数据存放在哪里
- 为了让你用熟悉并喜爱的 Grafana dashboard 做到这一点，我们引入了以下数据源
- 因此，我们全力投入于把 Grafana 打造成一个开放、可组合、可扩展的可观测性平台
- 这些数据源增强了你的整体可观测性策略，让你能在同一个集中平台上查询、可视化并对异构系统告警

## 导读

Grafana Labs 最大的目标之一，是帮你统一并挖掘数据的价值，无论数据存放在哪里。因此，我们全力投入于把 Grafana 打造成一个开放、可组合、可扩展的可观测性平台。（全文分 1 个小节展开。）

---

上周在 [GrafanaCON 2025](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=visualize-amazon-aurora-zendesk-and-more-whats-new-in-grafana-data-sources&plcmt=in-text)——我们在那里庆祝了 [Grafana 12 的发布](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=visualize-amazon-aurora-zendesk-and-more-whats-new-in-grafana-data-sources&plcmt=in-text)——我们重点展示了兑现开放与可扩展承诺的关键方式之一：我们庞大的 Grafana 数据源生态。

这些数据源增强了你的整体可观测性策略，让你能在同一个集中平台上查询、可视化并对异构系统告警。这意味着你能更轻松地关联数据、定位根因、缩短 MTTR。

## 不断壮大的数据源生态

今天，我们的[目录](https://grafana.com/grafana/plugins/data-source-plugins/?pg=blog&plcmt=body-txt)里有超过 150 个数据源。其中一些由 Grafana Labs 团队创建，另一些来自我们的社区成员与合作伙伴（感谢各位！）。这些数据源中有许多可在 Grafana OSS 中免费使用。

其中，[Grafana Enterprise 数据源](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=visualize-amazon-aurora-zendesk-and-more-whats-new-in-grafana-data-sources&plcmt=in-text)专指完全由 Grafana Labs 构建与维护的数据源，在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)（包括我们慷慨的[永久免费版](https://grafana.com/auth/sign-up/create-user?pg=prod-cloud&plcmt=hero-btn-1)）中可用。

我们一直在扩充数据源阵容，帮你在 Grafana 内部直接可视化合乎你常用工具与平台的数据。下面我们细看一些新的 Grafana 数据源，以及它们如何帮你更深入地洞察数据库、CI/CD 流水线、事件响应系统等等。

### 面向应用数据库的数据源

有如此多组织在管理分布式、多云环境，我们知道可视化来自不同应用数据库服务的数据的需求正不断增长。为了让你用熟悉并喜爱的 Grafana dashboard 做到这一点，我们引入了以下数据源：

**[Amazon Aurora](https://grafana.com/grafana/plugins/grafana-aurora-datasource/?pg=blog&plcmt=body-txt)**：分析运行在 AWS 上的高可用关系型数据库服务的数据。该数据源同时支持兼容 MySQL 与 Postgres 的 Aurora 引擎。

**[Azure CosmosDB](https://grafana.com/grafana/plugins/grafana-azurecosmosdb-datasource/?pg=blog&plcmt=body-txt)**：查看运行在 Microsoft Azure 上的全球分布式、全托管 NoSQL 数据库服务的数据。

**[CockroachDB](https://grafana.com/docs/plugins/grafana-cockroachdb-datasource/latest/?pg=blog&plcmt=body-txt)**：用 Grafana dashboard 深入探索这个为高可用与可扩展性而设计的云原生分布式 SQL 数据库。

**[Yugabyte](https://grafana.com/grafana/plugins/grafana-yugabyte-datasource/?pg=blog&plcmt=body-txt)**：把 Grafana 连接到你的 YugabyteDB 实例——另一个云原生分布式 SQL 数据库。

*注：Amazon Aurora、Azure CosmosDB 与 CockroachDB 数据源可用于 Grafana Enterprise 与 Grafana Cloud。*

### 面向 web 开发与 CI/CD 工具的数据源

想可视化 CI/CD 流水线相关的数据？以下 Grafana 数据源能帮上忙：

**[Drone](https://grafana.com/grafana/plugins/grafana-drone-datasource/?pg=blog&plcmt=body-txt)**：从持续部署平台 Drone 中获取仓库与构建数据。

**[Netlify](https://grafana.com/grafana/plugins/grafana-netlify-datasource/?pg=blog&plcmt=body-txt)**：在 Grafana dashboard 中可视化 Netlify（用于构建、部署与扩展现代 web 应用的平台）的数据。你可以查看 Netlify 账号下所有站点、每次构建等相关信息。

**[Vercel](https://grafana.com/grafana/plugins/grafana-vercel-datasource/?pg=blog&plcmt=body-txt)**：分析这个云端 web 开发平台的数据，可用的查询包括 `Access Groups`、`Aliases`、`Artifacts`、`Checks`、`Deployments` 与 `Projects`。

*注：Netlify 与 Vercel 数据源可用于 Grafana Enterprise 与 Grafana Cloud。*

### 面向事件管理、支持与分析工具的数据源

我们还推出了以下用于事件管理、支持与分析工具的数据源：

**[Adobe Analytics](https://grafana.com/grafana/plugins/grafana-adobeanalytics-datasource/?pg=blog&plcmt=body-txt)**：用 Grafana dashboard 查看 Adobe Analytics（web、产品与移动端分析解决方案）中报表的数据。

**[Atlassian Statuspage](https://grafana.com/grafana/plugins/grafana-atlassianstatuspage-datasource/?pg=blog&plcmt=body-txt)**：可视化 Atlassian 沟通工具中与故障和维护窗口相关的关键数据。支持的查询包括 Unresolved incidents、All incidents、Upcoming scheduled maintenances 与 Active scheduled maintenances。

**[Zendesk](https://grafana.com/grafana/plugins/grafana-zendesk-datasource/?pg=blog&plcmt=body-txt)**：深入挖掘 Zendesk 客服与工单系统的数据。

*注：Adobe Analytics、Atlassian Statuspage 与 Zendesk 数据源可用于 Grafana Enterprise 与 Grafana Cloud。*

### 面向可观测性与监控工具的数据源

最后，过去一年里我们宣布了以下数据源，帮你查询并可视化主流基础设施与网络监控工具的数据：

**[Amazon Managed Service for Prometheus](https://grafana.com/grafana/plugins/grafana-amazonprometheus-datasource/?pg=blog&plcmt=body-txt)**：为这个兼容 Prometheus 的 AWS 服务创建 dashboard——它用于大规模监控容器化应用与基础设施并发出告警。

**[Azure Monitor Managed Service for Prometheus](https://grafana.com/grafana/plugins/grafana-azureprometheus-datasource/?pg=blog&plcmt=body-txt)**：用 Grafana 可视化 Azure 托管服务的数据——该服务帮你采集与分析 Prometheus 指标。

**[Catchpoint](https://grafana.com/grafana/plugins/grafana-catchpoint-datasource/?pg=blog&plcmt=body-txt)**：用 `SLO`、`RUM` 与 `Test` 查询类型构建自定义查询，获取你所需的 SLO、真实用户监控与性能测试数据。

**[Cloudflare](https://grafana.com/grafana/plugins/grafana-cloudflare-datasource/?pg=blog&plcmt=body-txt)**：查询并可视化这个 web 应用安全与性能平台的数据，包括关于[域名系统](https://www.cloudflare.com/learning/dns/what-is-dns/)与全球互联网流量的关键数据。

**LogicMonitor**：在 Grafana dashboard 中轻松查看这个云端基础设施监控与可观测性平台的数据。如需试用该数据源的早期预览版，请[联系我们](mailto:logicmonitor+integrations@grafana.com)。

*注：Catchpoint、Cloudflare 与 LogicMonitor 数据源可用于 Grafana Enterprise 与 Grafana Cloud。*

想进一步了解 Grafana 数据源，请查看我们的[技术文档](https://grafana.com/docs/grafana/latest/datasources/?pg=visualize-amazon-aurora-zendesk-and-more-whats-new-in-grafana-data-sources&plcmt=in-text)并观看[这场网络研讨会](https://grafana.com/go/webinar/grafana-plugins-overview-and-demo/?pg=visualize-amazon-aurora-zendesk-and-more-whats-new-in-grafana-data-sources&plcmt=in-text)。

*准备好用这些及其它数据源扩展 Grafana 了吗？注册一个*[*免费的 Grafana Cloud 账号*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*（如果还没有的话），今天就开始探索各种可能性！*

---

下图按用途把本文介绍的数据源分组：

```
                    ┌──────────────────────────────┐
                    │  Grafana 统一查询与可视化层   │
                    │  dashboard / 变量 / 告警      │
                    └───────────────┬──────────────┘
                                    │
      ┌─────────────┬───────────────┼───────────────┬──────────────┐
      ▼             ▼               ▼               ▼              ▼
 ┌──────────┐ ┌───────────┐ ┌──────────────┐ ┌───────────┐ ┌───────────┐
 │ 应用数据库│ │ CI/CD 与  │ │ 事件/支持/   │ │ 可观测性  │ │ 其它     │
 │          │ │ web 平台  │ │ 分析          │ │ 与监控    │ │          │
 ├──────────┤ ├───────────┤ ├──────────────┤ ├───────────┤ ├───────────┤
 │Aurora    │ │Drone      │ │Adobe Analytics│ │AMP        │ │…150+ 个  │
 │CosmosDB  │ │Netlify    │ │Statuspage    │ │Azure      │ │数据源    │
 │CockroachDB│ │Vercel     │ │Zendesk       │ │Prometheus │ │          │
 │Yugabyte  │ │           │ │              │ │Catchpoint │ │          │
 └────┬─────┘ └─────┬─────┘ └──────┬───────┘ │Cloudflare │ └───────────┘
      │             │              │         │LogicMonitor│
      └─────────────┴──────────────┴─────────┴───────────┘
                                    │
                    仅 Enterprise / Cloud 可用（除 Yugabyte、Drone）
```

> 💡 **译注**：本文最需要留意的是每节末尾那条**斜体小注**。这些数据源里绝大多数只在 Grafana Enterprise 与 Grafana Cloud 可用，只有 Yugabyte 与 Drone 未出现在限制名单中（Yugabyte 的小注确实缺失，可以理解为可用范围更宽）。如果你的环境是自建 Grafana OSS，那么 Aurora、CosmosDB、CockroachDB、Netlify、Vercel、Zendesk、Cloudflare 这一整批都装不上。

> 💡 **译注**：这些数据源大多是 Grafana Labs 自己维护的 Enterprise 插件，价值在于**把非指标系统塞进同一套 dashboard 体系**。例如 Zendesk 工单量、Statuspage 故障窗口与 Prometheus 的服务指标放在同一张图里，就能直接看出"故障窗口期间工单暴增"这类跨系统的相关性——这是 MTTR 缩短的实际来源。

> 💡 **译注**：LogicMonitor 那条写的是"早期预览，请联系我们"，和前面那些已 GA 的数据源不同。这类按需开通的预览版通常需要签 NDA 或加入早期访问名单，不要以为在插件目录里能搜到。

---

## 总结

**关键结论**

- 今天，我们的目录里有超过 150 个数据源
- Grafana Labs 最大的目标之一，是帮你统一并挖掘数据的价值，无论数据存放在哪里
- 为了让你用熟悉并喜爱的 Grafana dashboard 做到这一点，我们引入了以下数据源

**行文脉络**

- 不断壮大的数据源生态

*（本段由正文结构与核心要点自动整理。）*
