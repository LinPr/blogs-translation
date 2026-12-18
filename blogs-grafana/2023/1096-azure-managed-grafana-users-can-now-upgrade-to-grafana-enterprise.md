# Azure Managed Grafana 用户现在可以升级到 Grafana Enterprise

> 原文标题：Azure Managed Grafana users can now upgrade to Grafana Enterprise
> 原文链接：https://grafana.com/blog/azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise/
> 发布日期：2023-01-12

---

## 核心要点

- Azure Managed Grafana 于 2022 年 8 月 GA，现在其用户可以直接升级到完整的 **Grafana Enterprise** 体验，无需迁出 Azure。
- 升级带来的是企业版数据源插件：ServiceNow、Splunk、Snowflake、Datadog、MongoDB、Oracle、New Relic、Dynatrace、Wavefront、AppDynamics 等。
- Grafana Enterprise 客户可获得 Grafana Labs 提供的 7×24×365 专家支持，以及定制培训与专业服务。
- Grafana 活跃安装数已超过 **100 万**，这一合作是 Grafana Labs 2021 年 11 月与 Microsoft 战略合作的延续。
- 不在 Azure 上的团队仍可选择 Grafana Cloud（Loki / Mimir / Tempo）或自建的 Grafana Enterprise Metrics / Logs / Traces。

## 导读

这是一则产品合作公告：微软的托管服务 Azure Managed Grafana 打通了升级到 Grafana Enterprise 的路径。它回答的问题很具体——已经在 Azure 上用托管 Grafana 的团队，如果又需要连接 ServiceNow、Splunk、Oracle 这些企业数据源，是否需要把 Grafana 搬走？答案是：不需要，原地升级即可，同时拿到企业级支持与培训。文中还顺带盘点了 Grafana Labs 在云、自建两条线上的产品矩阵，读完你能判断自己该走哪条路。

---

2021 年 11 月，我们[宣布与 Microsoft 建立战略合作](https://grafana.com/about/press/2021/11/10/grafana-labs-and-microsoft-partner-to-deliver-new-first-party-microsoft-azure-service/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text)，共同开发一项 Microsoft Azure 托管服务，让客户能在自己的 Azure 云平台中原生运行 Grafana。[Azure Managed Grafana](https://azure.microsoft.com/en-us/services/managed-grafana/) 已于 2022 年 8 月正式可用（GA），让 Azure 客户可以简单地部署安全、可扩展的 Grafana 实例，并连接开源、云上以及第三方的数据源来做可视化与分析。

Grafana 社区持续给我们灵感，也帮助我们做出更好的软件。Grafana 的[活跃安装数已超过一百万](https://grafana.com/blog/2022/11/23/grafana-crosses-1-million-mark-for-active-instances/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text)，它已成为可观测性领域的运维仪表盘技术与首选前端。作为一家公司，我们希望确保 Grafana 在用户需要的任何地方、以任何方式都能用上。这项用于满足 Azure 客户对 Grafana 需求的产品，就是朝这个目标迈出的又一步。

在 Grafana Labs，我们相信要帮助客户把可观测性战略做成。组织需要的是选择权与互操作性，而 Grafana 可组合的可观测性栈让他们能把所有数据汇集起来并理解它们，无论数据存放在哪里。

![Grafana Enterprise 与 Microsoft Azure 的标志](https://a-us.storyblok.com/f/1022730/ed6ba7cfe5/grafana-enterprise-microsoft-azure-2023.png)

我们很高兴，使用 Azure Managed Grafana 的客户可以无缝升级到完整的 [Grafana Enterprise 体验](https://grafana.com/products/enterprise/azure/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text)，通过面向 ServiceNow、Splunk、Snowflake、Datadog、MongoDB、Oracle、New Relic、Dynatrace、Wavefront、AppDynamics 等系统的插件把数据汇到一起，从而放大既有的 IT 投资价值。Grafana Enterprise 客户可直接从 Grafana Labs 获得 7×24×365 的专家支持，以及定制化的培训与专业服务。

Grafana Labs 还在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text) 上提供完整技术栈（其中包括用于日志的 [Grafana Loki](https://grafana.com/oss/loki/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text)、用于指标的 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text)，以及用于链路追踪的 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text)）。这套完整且高度集成的产品组合无论对大型还是小型客户都是理想选择。此外，我们还提供 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text)、[Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text) 与 [Grafana Enterprise Traces](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=azure-managed-grafana-users-can-now-upgrade-to-grafana-enterprise&plcmt=in-text)，用于在本地（on-premise）环境中做规模化可观测性。

我们把这一系列产品铺开，是为了在用户所在的地方接住他们。我们很期待看到社区接下来把我们带向何处。

> 💡 **译注**：为什么要在 Azure 托管服务里做 Enterprise 升级？托管服务的价值是「不用自己运维」，但它天然只提供最通用的一层——Azure Managed Grafana 默认能连 Azure Monitor、Prometheus 等基础数据源。企业真正卡住的地方往往不是可视化，而是那些专有系统（ServiceNow 的工单、Splunk 的历史日志、Oracle 的业务库），连接它们需要 Enterprise 插件。把升级路径做进托管服务，意味着客户不必为了插件把 Grafana 迁出 Azure、自建一套运维，从而避免「托管省下的运维成本又被自建吃掉」这种反复横跳。

---

## 总结

- **变化只有一个**：Azure Managed Grafana 用户可以原地升级到 Grafana Enterprise，服务形态与运维责任不变，变的是插件能力与支持等级。
- **升级的实际价值在企业数据源**：ServiceNow、Splunk、Snowflake、Oracle、Datadog 等插件是把「可观测性数据」和「业务系统数据」放进同一块面板的前提。
- **支持等级随之提升**：Enterprise 客户拿到的是 Grafana Labs 直供的 7×24×365 支持，而非社区渠道。
- **三条路线可按部署位置选**：全托管在 Azure，或选 Grafana Cloud（Loki / Mimir / Tempo 一体），或自建时选 Grafana Enterprise Metrics / Logs / Traces。
- 这是一则公告，没有技术细节或版本号变更——需要动手的内容是联系 Grafana Labs 或 Microsoft 走升级流程。
