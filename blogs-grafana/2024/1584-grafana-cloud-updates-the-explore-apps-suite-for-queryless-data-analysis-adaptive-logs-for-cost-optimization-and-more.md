# Grafana Cloud 更新：用于免查询数据分析的 Explore apps 套件、用于成本优化的 Adaptive Logs，以及更多

> 原文标题：Grafana Cloud updates: The Explore apps suite for queryless data analysis, Adaptive Logs for cost optimization, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more/
> 发布日期：2024-09-26

---


## 核心要点

- 自 2023 年收购 Asserts.ai 以来，我们一直在努力把 Asserts 技术——利用 AI/ML 提供自动化异常关联方式——与 Grafana Cloud 集成
- k6 Studio： 基于 GUI 的低代码测试编写工具，无需手写 JavaScript 就能创建测试。（Experimental）
- 本月，紧接我们旗舰级可观测性活动 ObservabilityCON 2024 之后，可供分享的更新非常多
- 在 ObservabilityCON 2024 上，我们分享了这些努力的成果
- 到 10 月 2 日，所有 Grafana Cloud Advanced 客户都能从 Grafana Cloud 导航菜单中访问 Asserts 与这些集成工作流

## 导读

自 2023 年收购 Asserts.ai 以来，我们一直在努力把 Asserts 技术——利用 AI/ML 提供自动化异常关联方式——与 Grafana Cloud 集成；k6 Studio： 基于 GUI 的低代码测试编写工具，无需手写 JavaScript 就能创建测试。（Experimental）；本月，紧接我们旗舰级可观测性活动 ObservabilityCON 2024 之后，可供分享的更新非常多。全文分 5 个小节展开。

---

> 说明：自 2025 年 2 月 20 日起，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

我们持续在 Grafana Cloud 中推出有用的更新与有趣的功能。Grafana Cloud 是由开源 Grafana LGTM 栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 存日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标）驱动的全托管可观测性平台。

本月，紧接我们旗舰级可观测性活动 [ObservabilityCON 2024](https://grafana.com/blog/2024/09/24/observabilitycon-2024-announcements/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 之后，可供分享的更新非常多。继续阅读，了解今年 ObservabilityCON 上发布的 Grafana Cloud 重要新闻，以及[我们近期推出的](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)其他激动人心的功能。

如果你还不是 Grafana Cloud 用户，今天就[注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号吧！在我们慷慨的 Cloud Free 方案下，你可以免费试用其中许多（以及更多）功能。

## ObservabilityCON 2024 带来的 Grafana Cloud 更新

### Explore apps 套件：免查询的用户体验

在 Grafana Labs，我们希望帮助每个人从数据中得出有意义的洞察，无论你是资深 SRE，还是刚开始可观测性之旅的新人。

为贯彻这一方向，我们[宣布 Explore Traces 与 Explore Profiles 进入公开预览](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)。它们与现已正式可用的 Explore Metrics 和 Explore Logs 一起，构成面向 Grafana 与 Grafana Cloud 的完整 Explore apps 套件。这些 app 通过直观的点选式 UI 简化数据探索与分析，让用户无需掌握 PromQL、LogQL 或 TraceQL 等查询语言，也能下钻并可视化数据。

要了解 Explore apps，可参考我们的[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/?pg=blog&plcmt=body-txt)。

### 用 Asserts 实现上下文根因分析工作流

自 [2023 年收购 Asserts.ai](https://grafana.com/blog/2023/11/14/grafana-labs-acquires-asserts/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 以来，我们一直在努力把 Asserts 技术——利用 AI/ML 提供自动化异常关联方式——与 Grafana Cloud 集成。在 ObservabilityCON 2024 上，我们分享了这些努力的成果。

我们[推出了一整套统一工作流](https://grafana.com/blog/2024/09/24/contextual-root-cause-analysis-grafana-cloud/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)，把 Asserts 与 Grafana Cloud 方案连接起来，帮助自动化关联跨基础设施层与应用层的异常，提供更连贯的排查体验。这些工作流覆盖广泛的监控需求，包括应用性能、Kubernetes 工作负载监控、基础设施监控、真实用户监控，以及简化的 SLO 管理。

我们已开始逐步推出这些新能力，到 10 月 2 日，所有 Grafana Cloud Advanced 客户都能从 Grafana Cloud 导航菜单中访问 Asserts 与这些集成工作流。（*说明：运行 Asserts 需要启用 Grafana Cloud 中的 Kubernetes Monitoring。我们的系统会自动分析你的环境，并引导你完成接入流程。*）

你可以在[技术文档](https://grafana.com/docs/grafana-cloud/monitor-applications/asserts/introduction/?pg=blog&plcmt=body-txt)中进一步了解 Asserts。

### 用 Adaptive Logs 优化成本

[Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 通过减少不必要的日志量帮助用户降低可观测性成本，现已在所有 Grafana Cloud 档位正式可用。

Adaptive Logs 的做法是识别经常被摄入的日志模式，并根据这些模式被查询的频率生成一组定制化采样建议。这样你就能剪掉低价值日志，只保留重要的那些。

Adaptive Logs 延续了 [Adaptive Metrics](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 的势头——后者已帮助用户平均降低 35% 的指标成本。Adaptive Logs 与 Adaptive Metrics 都利用 AI/ML 技术，以人工流程无法企及的规模分析可观测性数据。

想了解更多，请查看 [Adaptive Logs 文档。](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/logs-costs/adaptive-logs/?pg=blog&plcmt=body-txt)

### 增强的监控与测试能力

#### 合成监控与负载测试

今年早些时候，我们推出了由 [Grafana k6](https://grafana.com/oss/k6/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 驱动的、焕新版的 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)，让用户能模拟最复杂的事务与用户旅程。在 ObservabilityCON 上，我们宣布把 Synthetic Monitoring 与 k6 统一起来，重点是通过 Grafana Cloud 的三项新能力让编写测试变得容易：

- **k6 Studio：** 基于 GUI 的低代码测试编写工具，无需手写 JavaScript 就能创建测试。（Experimental）
- **Scripted Monitoring：** 用 JavaScript 对服务做全面黑盒合成监控的能力。（Public Preview）
- **Browser Monitoring：** 运行真实浏览器、渲染完整网页，采集 Web Vitals 指标、截图与耗时，以校验完整的前端用户体验。（在 [Grafana Cloud k6](https://grafana.com/docs/grafana-cloud/testing/k6/get-started/run-your-first-browser-tests/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 中已正式可用，即将进入 Synthetic Monitoring。）

#### 用 Cloud Provider Observability 做多云监控

管理多云环境往往意味着每个云商各用一套监控工具，导致复杂度与运维负担上升。为应对这些挑战，我们宣布 [Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 正式可用——这是一个在 Grafana Cloud 中监控 AWS、Microsoft Azure 与 Google Cloud 服务的应用。Cloud Provider Observability 简化了多云监控，通过单一、开箱即用、易于搭建与扩展的可观测性方案，提供跨云服务更全面的洞察。

## 数据可视化的新选项

我们一直在探索新的、有创意的方式，帮助用户可视化并洞察自己的数据。本月我们有多项与 canvas、bar gauge 和 table 可视化相关的 Grafana Cloud 更新。

### 支持 canvas actions

我们更新了 canvas 可视化，现在你可以给 canvas 元素添加 action——具体来说就是 API 调用。**Selected element** 配置中新增了 **Data links and actions** 一节，可在此为元素添加 action。每个 action 都可以配置为调用一个 API 端点，并可一键触发。要启用该功能，请在 Selected element 的 data links and actions 选项中，于 **One-click** 一节下选择 **Action**。

### bar gauge 支持 legend

bar gauge 可视化现在支持 [legend](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-legend/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)，帮助识别与解读数据。你可以在面板选项的 **Legend** 一节自定义 legend（默认情况下 legend 是关闭的）。为更好地配合 legend 集成，我们增加了在每个 bar gauge 中隐藏名称的能力：在 **Name placement** 选项中选择 **Hidden** 即可。

### 改进 table 中的 cell inspect

我们改进了在 table 可视化中检视取值的体验，在 **Inspect value** 抽屉中新增了标签页：**Plain text** 与 **Code editor**。

打开 **Cell inspect value** 开关后，点击单元格中的检视图标即可打开抽屉。Grafana 会尝试自动识别单元格中的数据类型，并让抽屉显示对应的标签页，你也可以在标签页之间来回切换。

## Grafana OnCall 与 Grafana IRM 的增强

最近一轮针对 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 与 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 的更新，帮助简化事故响应与管理流程，并改善整体终端用户体验。

### Grafana OnCall 移动应用的全新首页

事故发生时，每一秒都重要。因此我们为 [Grafana OnCall 移动应用](https://grafana.com/blog/2023/06/12/on-call-management-on-the-go-introducing-the-grafana-oncall-mobile-app/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)推出了全新的集中式首页，一打开 app 就能一览你所需的一切。

无论你是在查看值班表、监控进行中的事故，还是管理告警组，现在一切都摆在最显眼的位置，让 app 在日常使用中更顺畅。在新的首页上，你可以即时查看主值班与备用值班表、快速监控哪些告警正在触发，并浏览进行中的事故及其严重级别。

要了解 Grafana OnCall 移动应用新首页，请查看[我们的文档](https://grafana.com/docs/grafana-cloud/whats-new/2024-09-09-grafana-oncall-mobile-app---new-home-screen/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)。

### 改进的 Grafana OnCall 接入体验

我们简化了 Grafana OnCall 的接入流程，让新用户能更快更轻松地上手。

Grafana OnCall 的初始化已移到后端，缩短了搭建时间并减少了潜在错误。新用户现在可以立即访问 Grafana OnCall，无需等管理员登录。此外，Grafana 与 OnCall 之间的用户同步显著加快，新建用户几分钟内就能开始使用 Grafana OnCall——没有延迟，也没有额外步骤。

进一步了解如何[开始使用 Grafana OnCall](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/oncall/set-up/get-started/?pg=blog&plcmt=body-txt)。

### Grafana IRM 的统一 Slack 集成

借助全新增强的 Grafana IRM Slack 集成，你可以把 Slack 工作区直接纳入事故响应工作流，让团队以更少的摩擦专注在解决告警上。此前，Grafana OnCall 与 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text) 需要分别安装并配置各自的 Slack 集成。本次更新中，我们把 Grafana OnCall Slack app 统一并更名为 Grafana IRM Slack app，现已内置事故管理能力。作为这一变化的一部分，旧的 Incident Slack 集成正在被弃用。

更多内容见我们的[技术文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/irm-slack/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)。

## UI 与用户体验改进

为改善 Grafana Cloud 的用户体验（包括管理员），我们近期推出了新的公告横幅与书签区。

### 面向管理员的公告横幅

Grafana 管理员现在可以通过 Grafana 界面顶部的公告横幅向用户传达关键信息。有了这项新能力，管理员可以直接在 Grafana 内即时告知重要更新、维护计划等，不必再借助邮件或 Slack。

### 导航书签

Grafana Cloud 导航现在包含 **Bookmarks** 区，你可以在这里快速、轻松地访问所有常用页面。

## Grafana Cloud 集成与数据源插件

我们一直在扩充和更新 Grafana Cloud 的集成阵容。部分最新更新包括：

- 新增 [**AI Observability 集成**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-ai-observability/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)，用于监控 Gen AI 请求与用量
- [**Kafka 集成**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-kafka/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)大幅更新，重写了仪表盘，并对来自多种来源的 JMX 指标提供[广泛支持](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-kafka/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text#changelog)
- 更新后的 [**JVM 集成**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-jvm/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)，支持跨 JMX exporter、OTel JVM process metrics 与 Spring Boot 的 micrometer collector 的通用仪表盘与告警
- 新增 [**Beyla 集成**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-beyla/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)，用于监控这个基于 eBPF 的应用自动插桩工具
- [**Apache Hadoop**](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-apache-hadoop/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text#:~:text=In%20your%20Grafana%20Cloud%20stack,to%20your%20Grafana%20Cloud%20instance.) 与 **[Varnish Cache](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-varnish-cache/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)** 集成新增 Kubernetes 支持
- **[Clickhouse](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-clickhouse/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)**、**[PostgreSQL](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-postgres/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)** 与 **[SNMP](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-snmp/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)** 集成新增 Asserts 支持

我们最近还发布了 [Amazon Aurora data source for Grafana](https://grafana.com/docs/plugins/grafana-aurora-datasource/latest/?pg=grafana-cloud-updates-the-explore-apps-suite-for-queryless-data-analysis-adaptive-logs-for-cost-optimization-and-more&plcmt=in-text)，让你可以在 Grafana 内创建告警，并查询、可视化 Aurora 数据。

> 💡 **译注**：本文多次提到「集成（integration）」——在 Grafana Cloud 语境下，它是一套打包好的采集配置：会自动部署 Alloy（或对应 exporter）、生成预置仪表盘与告警规则，用户只需按向导连接数据源。这也是它与「数据源插件（data source plugin）」的区别：前者负责把数据采进来，后者负责在 Grafana 里查询数据。

下图示意本文提到的几类更新分别落在平台的不同层次：

```
  ┌────────────────────────────────────────────────────────┐
  │  UI / UX      announcement banner, navigation bookmarks│
  ├────────────────────────────────────────────────────────┤
  │  apps         Explore apps, Asserts RCA, Adaptive Logs │
  ├────────────────────────────────────────────────────────┤
  │  testing      k6 Studio, Scripted/Browser Monitoring   │
  ├────────────────────────────────────────────────────────┤
  │  IRM          OnCall mobile home, unified Slack app    │
  ├────────────────────────────────────────────────────────┤
  │  integrations AI Observability, Kafka, JVM, Beyla ...  │
  ├────────────────────────────────────────────────────────┤
  │  data source  Amazon Aurora data source                │
  └────────────────────────────────────────────────────────┘
```

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等最简单的方式。我们提供慷慨的永久免费额度，以及适合各种用例的方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 自 2023 年收购 Asserts.ai 以来，我们一直在努力把 Asserts 技术——利用 AI/ML 提供自动化异常关联方式——与 Grafana Cloud 集成
- k6 Studio： 基于 GUI 的低代码测试编写工具，无需手写 JavaScript 就能创建测试。（Experimental）
- 本月，紧接我们旗舰级可观测性活动 ObservabilityCON 2024 之后，可供分享的更新非常多

**行文脉络**

- ObservabilityCON 2024 带来的 Grafana Cloud 更新
- 数据可视化的新选项
- Grafana OnCall 与 Grafana IRM 的增强
- UI 与用户体验改进
- Grafana Cloud 集成与数据源插件

*（本段由正文结构与核心要点自动整理。）*
