# Grafana Cloud 更新：新的 observability as code 工具、Grafana Drilldown 增强等

> 原文标题：Grafana Cloud updates: New observability as code tools, Grafana Drilldown enhancements, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more/
> 发布日期：2025-05-22

---


## 核心要点

- 想象一下排序 40,000+ 行、接近 20 列，CPU 性能提升 97.8%
- 本月早些时候的 GrafanaCON 2025——以及 Grafana 12 的发布——带来了大量 Grafana Cloud 更新要分享
- Grafana 12 引入了一套 observability as code 工具，帮你自动化可观测性工作流
- 在 Grafana 12 中，我们引入了用于管理 dashboard、文件夹等资源的一致、带版本、面向资源的 API
- Grafana 12 发布还包含若干其它更新，让你更容易、更快速地获得所需洞察

## 导读

我们持续在 Grafana Cloud——这个由开源 Grafana LGTM 技术栈驱动的全托管可观测性平台——中推出有用的更新与有趣的功能。LGTM 指 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 Trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标。（全文分 11 个小节展开。）

---

本月早些时候的 [GrafanaCON 2025](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)——以及 [Grafana 12 的发布](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)——带来了大量 Grafana Cloud 更新要分享。本文会覆盖其中许多，你也可以查看我们的 [Grafana Cloud 新特性文档](https://grafana.com/whats-new/?pg=blog&plcmt=body-txt)来探索**全部**最新特性。

如果你还不是 Grafana Cloud 用户，[立即注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！你可以用我们慷慨的 Cloud Free 套餐免费试用这些功能（以及更多）。

## Observability as code

Grafana 12 引入了一套 [observability as code 工具](https://grafana.com/blog/2025/05/07/observability-as-code-grafana-12/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)，帮你自动化可观测性工作流。这些特性让你能像对待组织里任何代码库一样，对 dashboard 做版本管理、校验与部署，减少手工流程并提升跨团队一致性。

### Git Sync

用 Git Sync，你可以把 Git 工作流直接带进 Grafana UI，从而合并 dashboard 变更、创建分支、开 pull request——全都不用离开 Grafana。

Git Sync 目前以 private preview 形式提供给有限数量的 Grafana Cloud 用户。如果你有兴趣试用，请填写这份 [Git Sync 意向表](https://docs.google.com/forms/d/e/1FAIpQLSdpzEKac2LL30pc21r12_zFR3s-A7pNNy36gzKOQrJ3Y1S8ww/viewform)。

想了解更多，请看我们的 [Git Sync 深入解析博文](https://grafana.com/blog/2025/05/07/git-sync-grafana-12/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)或 [Git Sync 文档](https://grafana.com/docs/grafana/latest/observability-as-code/provision-resources/use-git-sync/?pg=blog&plcmt=body-txt)。

### 动态 dashboard

要有效监控与排查一个系统，你需要访问大量可观测性信号。但当你试图把所有这些信号塞进一张 dashboard，它很快就变得笨重。动态 dashboard 引入了一组实验性工具，帮你在正确的时间展示正确的信息，让你更快找到所需内容。

详见我们的[动态 dashboard 博文](https://grafana.com/blog/2025/05/07/dynamic-dashboards-grafana-12/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)或[动态 dashboard 文档](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/create-dynamic-dashboard/?pg=blog&plcmt=body-txt)。

### 具备一致、带版本 API 的 App Platform

在 Grafana 12 中，我们引入了用于管理 dashboard、文件夹等资源的一致、带版本、面向资源的 API。

在底层，Grafana 正采用受 Kubernetes 启发的架构，并使用 Kubernetes API 模式来获得一致性与健壮性。虽然我们借用了 Kubernetes 风格，但对不想与我们的 API 打交道的用户来说这是不可见的。Grafana 依然像过去一样运行，使用你配置的数据库。新平台只是为我们所有 observability as code 工具提供了一个稳定、可预期的基础。

想了解新的 API 结构——目前在 Grafana Cloud 中为实验性——请查看我们的 [dashboard API 文档](https://grafana.com/docs/grafana/latest/developers/http_api/dashboard/?pg=blog&plcmt=body-txt)。

### Foundation SDK：用代码定义 dashboard

Grafana foundation SDK 目前为 public preview，它提供了一套库，让你能用 Go 或 Java 等流行编程语言以编程方式定义 Grafana 资源（例如 dashboard）。你不必手工编造 JSON，而可以在现有的开发工作流与 CI/CD 流水线中用强类型 builder 创建、校验与操作资源。

想了解更多，请看我们的 [foundation SDK 文档](https://grafana.com/docs/grafana/latest/observability-as-code/foundation-sdk/?pg=blog&plcmt=body-txt)。

### Grafana CLI（`grafanactl`）

许多 as code 方案依赖自定义脚本调用 Grafana API，在 CI/CD 中尤其如此。新的 Grafana CLI 名为 `grafanactl`，为自动化流水线与本地开发提供了官方、精简的替代方案，将极大简化你把 Grafana 当作代码来工作的方式，并帮助消除自定义工具。

关于新的 Grafana CLI（目前为 public preview）的更多信息，可阅读我们的 [CLI 文档](https://grafana.com/docs/grafana/latest/observability-as-code/grafana-cli/?pg=blog&plcmt=body-txt)。

### 新的 Terraform resource

长期手动向 Grafana 的 Terraform provider 添加资源，导致了不一致。我们正通过在 App Platform API 上直接构建新资源来解决这个问题。这种打基础的做法意味着未来资源可以自动生成，确保它们外观与行为一致。

第一个以此方式构建的资源——针对 dashboard——现已在 public preview 中提供。

想进一步了解这些 observability as code 工具与特性，请查看[这篇深度博文](https://grafana.com/blog/2025/05/07/observability-as-code-grafana-12/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)。

## SCIM 与用户供给

以前，被供给的用户需要各自登录 Grafana 才能在平台中存在，管理员则面临创建与管理团队的耗时工作。

现在，借助 SCIM（System for Cross-domain Identity Management）集成，你可以直接从身份提供方（IdP）无缝同步 Grafana Teams。这让团队上手更快、访问管理自动化、管理简化。

要开始使用 SCIM（目前在 Grafana Cloud Advanced 中为 public preview），请启用 `enableSCIM` 特性开关。你可以在[这篇博文](https://grafana.com/blog/2025/05/14/introducing-scim-provisioning-in-grafana-enterprise-grade-user-management-made-simple/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)以及我们的[技术文档](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-scim-provisioning/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)中了解更多。

## 其它性能与易用性改进

Grafana 12 发布还包含若干其它更新，让你更容易、更快速地获得所需洞察。

### SQL expressions

你是否曾不得不把来自不同数据源的数据硬凑在一起，比如 Grafana Loki 的日志与 Salesforce 的 BI 数据？传统做法意味着导出到集中式仓库、编写 ETL 作业——或者干脆放弃，在电子表格里算。

SQL expressions 登场。它是服务端表达式，使用类 MySQL 语法对数据源查询结果做操作与转换。SQL expressions 在 Grafana Cloud Advanced 中为 private preview，让你能轻松查询与转换数据，从简单过滤到高度复杂的多步转换都行。

如果你想以 private preview 方式试用 SQL expressions，请遵循我们的[启用文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/sql-expressions/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text#before-you-begin)。想了解更多，请看我们的 [SQL expressions 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/sql-expressions/?pg=blog&plcmt=body-txt)。

### 更快更健壮的 table panel

由于 table 可视化已重构为使用 react-data-grid 库，你现在能比以往更快地加载、排序与过滤大表。

Grafana 的 table panel 现在能轻松处理海量数据集。想象一下排序 40,000+ 行、接近 20 列，CPU 性能提升 97.8%。

Grafana Cloud 用户可联系 Grafana Labs 支持团队获取新的 table。想了解更多，请查看我们的 [table panel 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt)。

## Grafana Assistant：一个具备上下文感知的 LLM agent

Grafana Assistant 是 Grafana Cloud 中一个新的 LLM 驱动 agent，帮你比以往更轻松地在 Grafana 中学习与解决问题。你可以用自然语言提问可观测性问题、让它带你去查看某些数据、让它修改你的 dashboard，等等。

你可以在[这篇博文](https://grafana.com/blog/2025/05/07/llm-grafana-assistant/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)及我们的技术文档中进一步了解 Assistant。如果你想试试，可以[今天报名 private preview](https://docs.google.com/forms/d/e/1FAIpQLSfnuw6efbLjQIS-fkt0jt8E4tismS_Ruzr6wPXfK8PaQ0-mlw/viewform)！

## Grafana Drilldown 更新

我们一直在努力扩展 [Grafana Drilldown 应用](https://grafana.com/blog/2025/02/20/grafana-drilldown-apps-the-improved-queryless-experience-formerly-known-as-the-explore-apps/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)的能力——它们提供无查询、点选式的体验，帮你快速在可观测性数据中找到洞察。

- **[Logs Drilldown](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text#logs-drilldown)** 现在包含若干增强的可视化与过滤能力，包括 JSON 可视化、查询中支持多个包含过滤器，以及服务选择的分页。
- **[Metrics Drilldown](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text#metrics-drilldown)** 同样包含新的过滤能力，能更精确地定位你要找的数据，还有 UI 改进，例如可折叠侧边栏。
- **[Traces Drilldown](https://grafana.com/blog/2025/05/08/traces-drilldown-generally-available/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)**（见下）现已 GA，为深度 Trace 分析提供了一个精炼、集成的方案。
- **[Investigations](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text#introducing-investigations)** 为 public preview，是一个新特性：它提供一个中心枢纽，用于关联与分析所有 Grafana Drilldown 应用中的多样信号，带来更快、更有效的排障。

你可以在我们的[技术文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)中进一步了解我们完整的 Grafana Drilldown 应用套件。

## Synthetic Monitoring 中的 browser check

[Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 中的 [k6 browser check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6-browser/?pg=blog&plcmt=body-txt)现已 GA，让你能采集前端 web vitals、捕获自定义性能指标，并模拟用户动作，例如点击按钮或填写表单。这个强大的特性帮你从终端用户视角更深入地理解性能与可用性。

你可以在[这篇博文](https://grafana.com/blog/2025/05/01/monitor-the-full-end-user-experience-k6-browser-checks-in-synthetic-monitoring-are-generally-available/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)以及我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/get-started/create-a-k6-browser-check/?pg=blog&plcmt=body-txt)中进一步了解 Synthetic Monitoring 的 browser check。

## Prometheus native histograms

Native histograms 现为 public preview，它是 Prometheus 中的一种指标类型，能产生、存储并查询观测值的高分辨率直方图。与经典直方图相比，它们通常提供更高分辨率，且埋点更直接。

Native histograms 也更容易埋点，你可以用它们在查询中与 Grafana 中组合和操作直方图。此外，它们还提供与其它格式的兼容性，例如 OpenTelemetry exponential histograms 与 Datadog distributions。

想了解更多，请查看我们的[深度博文](https://grafana.com/blog/2025/05/06/prometheus-native-histograms-in-grafana-cloud-more-precise-easier-to-use-and-better-compatibility/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)。

## 新的故障响应特性

你现在可以更灵活地用新选项把 [Grafana Cloud IRM](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)定制到团队特定的故障响应流程，包括：

- **自定义故障状态**：定义额外的阶段，例如 Investigating 或 Monitoring，超越默认的 Active 与 Resolved。
- **自定义元数据字段**：添加自定义字段，例如受影响的服务或涉及的团队。
- **私有故障**：通过私有宣告来限制敏感故障的可见性。

想了解更多，请参阅我们的[博文](https://grafana.com/blog/2025/05/20/customize-your-incident-response-with-new-features-in-grafana-cloud-irm/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)，以及关于[故障设置](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/incident-settings/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)与[私有故障](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/use/incident-management/private-incidents/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)的文档。

## Adaptive Metrics 中的 Segmentation

[Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt) 是 Grafana Cloud 中的指标管理与基数优化特性，通过聚合来消除[未使用与部分使用的指标](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt)。现在，通过名为 Segmentation 的新特性，你可以更细粒度地控制 Adaptive Metrics 的建议，在团队、服务或系统层面管理它们。

你可以通过 GUI、API 或 Terraform 定义基于 label 的 segment。每个 segment 之后会收到自己的建议，规则与豁免也能按 segment 管理。

## Grafana Cloud Traces 更新

这个月我们要分享几项关于 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)（由 Grafana Tempo 驱动的全托管分布式追踪系统）的激动人心的更新。

### Trace correlations：更快排障

Trace correlations 让你能直接把自定义的、具备上下文感知的链接配置到 trace 视图中的每个 span 上。现在只需一次点击，你就能从 trace 跳到：

- 按相同 trace 或服务字段过滤的日志
- 聚焦于确切服务、端点或错误条件的指标
- 与某个 span 绑定的 CPU、内存或堆快照 Profiles
- 丰富你工作流的 dashboard、runbook、工单或任何外部 URL

只需在 [Correlations](https://grafana.com/docs/grafana/latest/administration/correlations/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text) 中写一条简单规则。定义用哪些 span 或 trace 字段作变量，指向你的目标，然后在 [Explore](https://grafana.com/docs/grafana-cloud/visualizations/explore/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text) trace 视图中看到上下文链接出现。

### TraceQL 的新特性

我们正在推出 TraceQL 的三项重大增强，让你在 Grafana Cloud 中用 Tempo 查询 trace 时更灵活、更高效。你现在可以：

- 用新的 `topk(n)` 与 `bottomk(n)` 函数对指标排序，快速得到排名最高与最低的时间序列。
- 用 `sum_over_time()` 对 span 做时间上的聚合，得到内置的累积和，例如总字节数与错误计数。
- 通过实验性的 `most_recent=true` 查询提示，优先获取最新的 trace。

想了解更多，请访问我们的 [TraceQL 文档](https://grafana.com/docs/tempo/next/traceql/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)。

## 新的 Enterprise 数据源插件

最后，以下是我們近期为 Grafana Enterprise 与 Grafana Cloud 推出的几个 [Enterprise 数据源插件](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)：

- **[Netlify](https://grafana.com/grafana/plugins/grafana-netlify-datasource/?pg=blog&plcmt=body-txt)**：在 Grafana Cloud dashboard 中可视化 Netlify（用于构建、部署与扩展现代 web 应用的平台）的数据。你可以查看 Netlify 账号下所有站点、每次构建等相关信息。
- **[Vercel](https://grafana.com/grafana/plugins/grafana-vercel-datasource/?pg=blog&plcmt=body-txt)**：分析这个云端 web 开发平台的数据，可用查询包括 Access Groups、Aliases、Artifacts、Checks、Deployments 与 Projects。
- **[Zendesk](https://grafana.com/grafana/plugins/grafana-zendesk-datasource/?pg=blog&plcmt=body-txt)**：深入挖掘 Zendesk 客服与工单系统的数据。
- **[LogicMonitor](https://grafana.com/docs/plugins/grafana-logicmonitor-datasource/latest/?pg=grafana-cloud-updates-new-observability-as-code-tools-grafana-drilldown-enhancements-and-more&plcmt=in-text)**：在 Grafana dashboard 中轻松查看这个云端基础设施监控与可观测性平台的数据。

[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！

---

下图按"成熟度"归类本文提到的更新，便于决定哪些现在就能用：

```
 ┌──────────────────────┬──────────────────────┬──────────────────────┐
 │  GA（可直接使用）     │  public preview      │  private preview/实验 │
 ├──────────────────────┼──────────────────────┼──────────────────────┤
 │ Traces Drilldown     │ SCIM provisioning    │ Git Sync             │
 │ k6 browser check     │ Foundation SDK       │ SQL expressions      │
 │ （Synthetic Mon.）   │ grafanactl           │ 动态 dashboard       │
 │                      │ Prometheus native    │ 新 API（/apis）      │
 │                      │   histograms         │                      │
 │                      │ 新 Terraform         │                      │
 │                      │   dashboard 资源     │                      │
 │                      │ Investigations       │                      │
 │                      │ Grafana Assistant    │                      │
 └──────────────────────┴──────────────────────┴──────────────────────┘
       需开通即可          需申请/开关           需填表或联系支持
```

> 💡 **译注**：这篇是典型的"更新汇总贴"，价值在于**成熟度分层**而非功能罗列。文中每个特性都标了 GA / public preview / private preview / 实验性，这个区别决定了你能不能在生产上依赖它：GA 有 SLA 与兼容承诺；public preview 通常可自助开启但 API 可能变；private preview 往往要填表、有名单限制。评估落地时先看这一层，再看功能。

> 💡 **译注**：`grafanactl` 与 foundation SDK 解决的是同一类问题的两端：前者面向"在 CI 里敲命令"，后者面向"在代码里构造资源"。过去这两件事都靠社区脚本拼 API 调用，问题是接口一变就全崩。官方工具的意义不只是省事，而是把**API 契约的维护责任**从用户手里收回到了厂商。

> 💡 **译注**：Trace correlations 这个特性值得单独留意它的设计取向——它不是新建一种查询语言，而是复用已有的 Correlations 机制，把"从 trace 跳到日志/指标/Profiles/dashboard"变成可配置规则。这种"**用配置而不是代码**扩展连接"的做法，在需要让多个团队各自定义跳转逻辑时特别省事。

> 💡 **译注**：Native histograms 与 OpenTelemetry exponential histograms、Datadog distributions 的兼容性，是它能成为"通用直方图"的关键。经典 Prometheus 直方图靠固定的 `le` 桶边界，跨语言/跨厂商的数据合并后桶边界不一致就没法算分位数；exponential 桶按指数增长且可合并，才解决了这个问题。

---

## 总结

**关键结论**

- 想象一下排序 40,000+ 行、接近 20 列，CPU 性能提升 97.8%
- 本月早些时候的 GrafanaCON 2025——以及 Grafana 12 的发布——带来了大量 Grafana Cloud 更新要分享
- Grafana 12 引入了一套 observability as code 工具，帮你自动化可观测性工作流

**行文脉络**

- Observability as code
- SCIM 与用户供给
- 其它性能与易用性改进
- Grafana Assistant：一个具备上下文感知的 LLM agent
- Grafana Drilldown 更新
- Synthetic Monitoring 中的 browser check
- Prometheus native histograms
- 新的故障响应特性

*（本段由正文结构与核心要点自动整理。）*
