# Grafana Labs 2022 年开源盘点：年度回顾

> 原文标题：Open source at Grafana Labs in 2022: Year in review
> 原文链接：https://grafana.com/blog/grafana-labs-open-source-projects-2022/
> 发布日期：2022-12-29

---

## 核心要点

- 2022 年 3 月补上 Grafana Mimir，LGTM 开源栈（Loki / Grafana / Tempo / Mimir）首次凑齐；Grafana 本身也在这一年活跃实例突破 100 万。
- Loki 2.6 与 2.7 带来多租户查询和重设计的 TSDB 索引，可支撑的 stream 数量上限提高、资源占用下降；Helm chart 也收归 Loki 仓库。
- Tempo 1.5 把 trace 存储格式换成 Parquet，检索有效速度提升 10 倍；1.4 的 metrics-generator 能从 trace 自动生成 RED 指标与服务地图。
- Mimir 发布即验证了 10 亿活跃时间序列的扩展能力，靠查询分片把查询性能最高提升 10 倍，并支持乱序样本和 Datadog / Graphite / Influx / OTel 多格式写入。
- 新增三个开源项目：OnCall OSS（6 月）、Phlare 持续剖析、Faro 前端可观测，把覆盖范围从后端扩到 on-call 与浏览器侧。
- 对 Prometheus 的贡献包括原生 histogram、乱序写入支持、某些场景 50% 的内存优化，以及加快 WAL 重放。

## 导读

一篇按项目切分的年度盘点，核心线索是「补齐」：Mimir 让 LGTM 四块拼图完整，OnCall、Phlare、Faro 则把可观测性的边界推向告警值班、代码级剖析和前端浏览器。每个项目下面都列了具体版本号与量化收益，读完之后你可以判断 2022 年这一栈各自演进到了什么水位，以及哪些能力值得在升级时优先关注。文中还单列了 Grafana Labs 对 OpenTelemetry、Prometheus、OpenCost 的上游贡献，能看出「大帐篷」策略在工程侧的具体落点。

---

在 Grafana Labs，我们全身心投入开源，而今年我们把它提升到了一个全新的层次。

你们中许多人都熟悉「LGTM」这个缩写：它是「Looks good to me」的简写，常用于代码评审。在 Grafana Labs，LGTM 也一直是我们开发可观测性栈的指导准则。在今年之前，我们已经有了自己的「L」（[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)，负责日志）、「G」（[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)，负责图表与可视化）和「T」（[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)，负责 trace）。3 月，我们通过加入负责指标的「M」——[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)——补齐了开源的 LGTM 栈。它们共同构成一套完整、可组合、可互操作的可观测性栈，由 Grafana Labs 与开源社区共同驱动。

「我们致力于让这些核心开源项目达到世界一流水平，并持续把大量资源投入其中，」Grafana Labs CEO 兼联合创始人 Raj Dutt 在 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上说。

但我们没有止步于此。我们还持续在可观测性领域创新，发布了三个新方案，它们在我们日益壮大的生态中各有分工：

1. [Grafana OnCall](https://grafana.com/oss/oncall/?pg=blog&plcmt=body-txt)，用于 on-call 管理
2. [Grafana Phlare](https://grafana.com/oss/phlare/?pg=blog&plcmt=body-txt)，用于持续剖析
3. [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt)，用于前端应用监控

社区也在不断激励我们发布有影响力的开源工具。「我们的社区，就是我们的超能力，」Dutt 说。「我们从更广泛的开源社区获得了太多助力、太多反馈和太多能量 —— 这最终帮助我们造出更好的开源软件。」

下面回顾 2022 年 Grafana Labs 开源项目的一些亮点。

## Grafana LGTM 栈的更新

下图是这一年补齐后的 LGTM 栈分层结构：

![LGTM 栈的四层：Grafana 统一查询与告警，Loki / Tempo / Mimir 分别承载日志、trace、指标，采集侧由 Grafana Agent、Faro SDK 与 OTLP 等入口写入。](/images/posts/grafana/1086-grafana-labs-open-source-projects-2022/01-lgtm-stack.svg)

除了下面的总结，你还可以点播观看 Grafana Labs 专家在 ObservabilityCON 上带来的「[LGTM: Scale observability with Mimir, Loki, and Tempo](https://grafana.com/go/observabilitycon/2022/lgtm-scale-observability-with-mimir-loki-and-tempo/?pg=blog&plcmt=body-txt)」专场，了解 LGTM 栈最新、最强的更新。

### Grafana Loki

[Grafana Loki](https://github.com/grafana/loki) 始于 2018 年，是一个受 Prometheus 启发的、可水平扩展、高可用的多租户日志聚合系统。它很快成为仅次于 Grafana 的第二受欢迎的开源项目，部分原因在于它被设计得成本效益高且易于运维。

以下是我们 2022 年做的一些升级：

- 重新设计了 [Loki TSDB 索引](https://grafana.com/blog/2022/12/01/grafana-loki-2.7-release/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)，以提高 Loki 能支持的 stream 数量上限，同时降低资源占用。
- 新增[多租户查询](https://grafana.com/blog/2022/07/27/grafana-loki-2.6-release/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)，让你可以一次查询多个租户，获得日志的全局视图。
- 新增[日志行删除](https://grafana.com/docs/loki/latest/operations/storage/logs-deletion/?pg=blog&plcmt=body-txt)，可以从数据库中清除你不想要的日志行。
- 通过把 [Loki Helm chart](https://grafana.com/blog/2022/12/19/the-only-helm-chart-you-need-for-grafana-loki-is-here/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text) 并入 Loki 仓库，我们接管了它。这改进了文档、配置体验和元监控（meta-monitoring）支持，使在 Kubernetes 上运行 Loki 比以往更容易。

更多信息请查看我们[最近的 Loki 博客文章](https://grafana.com/tags/loki/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)、[Grafana Loki 文档](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt)和 [Grafana Loki 发布说明](https://grafana.com/docs/loki/latest/release-notes/?pg=blog&plcmt=body-txt)。

### Grafana

我们的旗舰项目 [Grafana](https://github.com/grafana/grafana) 用于查询、可视化、告警和理解指标，无论这些指标存在哪里。Grafana 今年达到了一个重要里程碑：活跃实例超过 100 万 —— 也超出了我们对[人们每天用它创造各种新奇用法](https://grafana.com/blog/2022/11/23/grafana-crosses-1-million-mark-for-active-instances/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)的最狂野想象。

从[2022 年第一个版本](https://grafana.com/blog/2022/02/17/grafana-8.4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)（v8.4）到[最近一个版本](https://grafana.com/blog/2022/11/29/grafana-9.3-release/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)（v9.3），一些显著的增强都聚焦在让 Grafana 更可访问、更易用。当然，也有让你的 dashboard 更动态、更有冲击力的新方式。亮点包括：

- 亮眼的[新可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)，包括

  - Bar chart panel
  - 新的 time series panel
  - Candlestick panel
  - 新的 heatmap panel
  - Geomap panel 更新
  - Panel suggestions
- 聚焦[可访问性与国际化](https://grafana.com/blog/2022/11/29/grafana-9.3-release/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text#view-grafana-dashboards-in-spanish-french-german-and-chinese)，让 Grafana 面向数十亿新用户开放。
- 推出 [command palette](https://grafana.com/blog/2022/06/22/new-in-grafana-9-introducing-the-command-palette/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text) 以及[新的搜索与导航](https://grafana.com/blog/2022/12/07/grafana-9.3-feature-new-navigation-updates/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)，让你更容易在 Grafana 里四处走动。
- 把机器访问提升到新水平 —— Swagger 文档与 OpenAPI 规范，[service account 取代 API key](https://grafana.com/blog/2022/08/24/new-in-grafana-9.1-service-accounts-are-now-ga/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)。
- 把全新的、改进过的 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)（原名 Unified Alerting）作为 [Grafana 9.0 的默认告警系统](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)全面推出。

想了解更多，请阅读我们[最近的 Grafana 博客文章](https://grafana.com/tags/grafana/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)、[Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)，以及每个 Grafana 版本的 [What's new 文档](https://grafana.com/docs/grafana/latest/whatsnew/?pg=blog&plcmt=body-txt)。

### Grafana Tempo

[Grafana Tempo](https://github.com/grafana/tempo) 是一个高度可扩展的分布式 trace 数据后端，自去年[正式可用](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)以来势头持续增长。以下是 2022 年 Tempo 新增的能力：

- 新增从 trace 数据自动[生成指标](https://grafana.com/blog/2022/05/02/new-in-grafana-tempo-1.4-introducing-the-metrics-generator/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)的能力，让你无需额外投入就能构建服务地图，并度量服务的 RED（request/error/duration）。
- 扩大了 [Tempo 可搜索](https://grafana.com/blog/2022/01/25/grafana-tempo-1.3-released-backend-datastore-search-auto-forget-compactors-and-more/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)的时间窗口，你不仅能查最近的 trace，还能查几天前、几周前的 trace。
- 从使用定制的 trace 存储格式转向[使用 Parquet](https://grafana.com/blog/2022/08/22/grafana-tempo-1.5-release-new-metrics-features-with-opentelemetry-parquet-support-and-the-path-to-2.0/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)，让我们检索 trace 的有效速度提升了 10 倍。

💡 **译注**：Parquet 是列式存储格式，同一字段的值连续存放，查询时只需读取 `service.name`、`duration` 这类被用到的列，还能跳过不满足条件的 row group。Tempo 早期自研格式按整条 trace 存，任意一次属性过滤都要把整块数据读出来解码，所以换成 Parquet 后收益主要来自「少读」和「少解码」，而不是压缩率本身。

新的一年里 Tempo 还有[重大进展值得期待](https://grafana.com/blog/2022/11/30/traceql-a-first-of-its-kind-query-language-to-accelerate-trace-analysis-in-tempo-2.0/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)，但在此之前，更多内容见我们[最近的 Grafana Tempo 博客文章](https://grafana.com/tags/tempo/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)、[Tempo 发布说明](https://grafana.com/docs/tempo/latest/release-notes/?pg=blog&plcmt=body-txt)和 [Grafana Tempo 文档](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt)。

### Grafana Mimir

我们非常高兴能在 2022 年 3 月把 [Grafana Mimir](https://github.com/grafana/mimir) 加入我们的可组合栈。Mimir 是世界上最可扩展、性能最好的开源时间序列数据库，而我们才刚刚开始。以下是项目头九个月里我们推出的能力：

- 发布时就已证明能[扩展到 10 亿活跃时间序列](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)，同时凭借[先进的查询分片](https://grafana.com/blog/2022/07/20/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)仍能提供极快的查询性能。
- 新增接受迟到或[乱序](https://grafana.com/blog/2022/09/07/new-in-grafana-mimir-introducing-out-of-order-sample-ingestion/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)到达的数据点的能力。
- 新增接入 Datadog、Graphite、Influx 和 OpenTelemetry 格式数据的能力，让你可以[用一套数据库](https://grafana.com/blog/2022/07/25/new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)承载所有时间序列数据。
- 新增从其他兼容 Prometheus 的时间序列数据库[导入历史数据](https://grafana.com/blog/2022/09/07/new-in-grafana-mimir-introducing-out-of-order-sample-ingestion/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)的能力，让你不丢失现有数据就能轻松开始使用 Mimir。

💡 **译注**：乱序写入（out-of-order ingestion）之所以值得单列，是因为 Prometheus 的 head block 默认只接受比最新时间戳更晚的样本，迟到的样本会被直接丢弃。真实环境里多副本抓取、边缘节点网络抖动、导入历史数据都会产生乱序样本，Mimir 放开这个限制后，才能承接「迁移存量数据」和「跨区域采集」这两类场景。

想了解更多，请查看我们[关于 Grafana Mimir 的博客文章](https://grafana.com/tags/grafana-mimir/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)、[Mimir 发布说明](https://grafana.com/docs/mimir/latest/release-notes/?pg=blog&plcmt=body-txt)和 [Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt)。

## 更多开源项目

除了对 [Grafana k6](https://k6.io/)（我们的开源负载测试工具）、[Grafana Agent](https://github.com/grafana/agent)（负责采集遥测数据并转发到自建的 Grafana LGTM 栈、Grafana Cloud 和 Grafana Enterprise）以及 [Grafana Tanka](https://github.com/grafana/tanka)（Kubernetes 集群上 YAML 的干净、简洁且极其灵活的替代方案）的更新之外，我们在 2022 年还推出了三个新的开源工具。

### Grafana OnCall OSS

Grafana OnCall 于 2021 年 11 月发布，是 Grafana Cloud 中一个易用的 on-call 管理工具，帮助减少 DevOps 与 SRE 团队的琐碎工作。6 月，我们发布了 [Grafana OnCall 的开源版本](https://github.com/grafana/oncall)，它面向自管理与本地部署，适用于有特定安全要求、涉及第三方敏感数据或网络连接受限的场景。以下是 Grafana OnCall OSS 能做的事：

- 支持开源监控系统，例如 Grafana、Prometheus、Alertmanager、Zabbix 等。
- 自动对告警分组，避免告警风暴、降低故障期间的噪音。
- 可定制的告警分组与路由，让你决定要收到哪些告警的通知、以及以何种方式收到。
- Slack、Telegram、语音和短信告警。
- 经过 [Grafana k6](https://k6.io/) 的大量测试后以 1.0 发布。

在[公告博客](https://grafana.com/blog/2022/06/14/introducing-grafana-oncall-oss-open-source/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)和 [Grafana OnCall OSS 文档](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt)中了解更多。

### Grafana Phlare

[Grafana Phlare](https://github.com/grafana/phlare) 是上个月在 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2022/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text#register/?pg=blog&plcmt=body-txt) 上宣布的，一个用于存储和查询剖析数据的、可水平扩展、高可用的数据库。下面抽样列出 Phlare 的特性：

- 只有一个二进制、没有额外依赖，安装简单 —— 就像 Prometheus 一样。
- 为剖析数据提供持久、长期的存储，帮助你识别随时间发生的变化与趋势。
- 多租户与隔离让一个数据库可以服务多个独立团队或业务单元。

为了帮你用持续剖析理解应用性能并优化基础设施支出，我们还发布了 Grafana 的 [Parca 数据源](https://grafana.com/docs/grafana/latest/datasources/parca/?pg=blog&plcmt=body-txt)（Parca 是另一个开源剖析数据库），以及 Grafana 中的[火焰图 panel](https://grafana.com/blog/2022/12/05/how-flame-graphs-visualize-continuous-profiling-data-in-grafana-phlare/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)，任何人都可以用它来构建把剖析数据与来自任意多个数据源的数据并排展示的 dashboard。

更多信息可以查看我们的 [ObservabilityCON 主题演讲](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt)、[Grafana Phlare 博客文章](https://grafana.com/tags/grafana-phlare/?pg=blog&plcmt=body-txt)和 [Phlare 文档](https://grafana.com/docs/phlare/latest/?pg=blog&plcmt=body-txt)。

### Grafana Faro

同样在 ObservabilityCON 上宣布的 [Grafana Faro](https://github.com/grafana/faro-web-sdk) 是一个面向前端应用可观测性的开源项目。它捕获可观测性信号，这些信号随后可以与后端和基础设施数据关联，实现无缝的全栈可观测性。关于 Faro，你需要知道这些：

- 只需两行代码就能轻松嵌入前端应用可观测性。
- 包含一个高度可配置的 JavaScript web SDK，用于给运行在用户浏览器里的代码插桩。
- 把数据存到 Loki 与 Tempo，在那里可以与其余数据整合，实现全栈可观测性。

想听更多？你可以点播观看 [ObservabilityCON 主题演讲](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt)，或阅读[公告博客](https://grafana.com/blog/2022/11/02/introducing-grafana-faro-oss-application-observability/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)以及 [Grafana Faro 网页](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt)。

## Grafana Labs 对 OTel、Prometheus 等的开源贡献

我们信奉[「大帐篷」理念](https://grafana.com/blog/2022/11/01/watch-grafana-labs-ceo-co-founder-raj-dutt-discuss-why-companies-need-observability/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)，这意味着我们优先考虑与更广泛的开源可观测性生态的互操作性。对我们的工程师来说，这意味着走出 Grafana Labs 自己的仓库。「除了我们自己的项目，我们也参与到其他社区中，那些社区做的项目处在 Grafana Labs 的内圈，」Dutt 说。下面快速看看我们如何增强了其他开源项目。

### OpenTelemetry

- 在 Grafana Cloud 中推出 [OpenTelemetry endpoint](https://grafana.com/docs/grafana-cloud/data-configuration/send-data-otlp/?pg=blog&plcmt=body-txt)，让用户可以直接把 OpenTelemetry 数据发送到 Grafana Cloud。

更多内容见我们的 [OpenTelemetry OSS 页面](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)。

### Prometheus

- 为 TSDB 增加了[乱序写入](https://github.com/prometheus/prometheus/pull/11075)支持。
- 设计并实现了原生 [histogram](https://grafana.com/blog/2020/06/23/how-to-visualize-prometheus-histograms-in-grafana/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text)。
- 贡献了多项内存优化，某些场景下内存降低 50%。
- 加快了 WAL 重放。
- Grafana Labs 的工程师 Fabian Stäber、Josh Abreu Mesa 和 Bryan Boreham 加入了 Prometheus 团队。

### OpenCost

- 贡献了[查询起止时间对齐的修复](https://github.com/opencost/opencost/issues/1472)，在我们的场景里，这个问题会拖累 Grafana Mimir 的 SLO。
- 参加了 [OpenCost](https://github.com/opencost/opencost) 社区会议。

Grafanista 们还为 Grafana 的 [Terraform provider](https://registry.terraform.io/providers/grafana/grafana/latest/docs) 做了贡献（268 次提交、关闭 181 个 issue、21 个版本，不过谁在数呢？），并引入了对 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/infrastructure-as-code/terraform/?pg=blog&plcmt=body-txt)、[Grafana OnCall](https://grafana.com/blog/2022/08/29/get-started-with-grafana-oncall-and-terraform/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text) 和 [Grafana Alerting](https://grafana.com/blog/2022/09/20/grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting/?pg=grafana-labs-open-source-projects-2022&plcmt=in-text) 的支持。此外还有 [Flagger K6 Webhook](https://github.com/grafana/flagger-k6-webhook)、[Jsonnet language server](https://github.com/grafana/jsonnet-language-server)、[VS Code Jsonnet 扩展](https://github.com/grafana/vscode-jsonnet)。

*我们很想听听你在可观测性实践方面的经验！填写我们简短的* ***[可观测性调查](https://grafana-labs.typeform.com/to/XrMYhMhP)*** *。所有回答都会匿名处理，你也在帮助社区更好地理解可观测性现状。*

---

## 总结

- **补齐是主旋律**：Mimir 补上「M」让 LGTM 成为完整四件套，OnCall、Phlare、Faro 则分别补上 on-call、代码级剖析和浏览器侧三块盲区，Grafana Labs 的产品线从「看图」扩展到了「值班 + 排障 + 前端」。
- **量化收益集中在存储与查询**：Tempo 换 Parquet 后检索快 10 倍，Mimir 查询分片带来最高 10 倍性能，Loki 新 TSDB 索引提高 stream 上限并降低资源占用 —— 三者都指向同一个目标：在数据量继续膨胀时保持成本可控。
- **兼容性优先于独占**：Mimir 接受 Datadog / Graphite / Influx / OTel 格式并支持导入历史数据，Grafana Cloud 提供 OTLP endpoint，这是「大帐篷」策略的工程化表达，也降低了用户的迁移成本。
- **上游贡献是长期投入**：原生 histogram、乱序写入、WAL 重放加速、最多 50% 的内存优化，这些改动最终会回流到所有用 Prometheus 的人身上，而不只是 Grafana 用户。
- **注意版本边界**：Grafana Alerting 在 9.0 才成为默认，service account 在 9.1 才 GA，Phlare 与 Faro 都是 2022 年底 ObservabilityCON 上才宣布的新项目 —— 升级规划时要按版本对齐，不要按年份对齐。
