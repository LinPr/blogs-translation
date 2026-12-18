# ObservabilityCON 2020：Grafana Labs 最新发布全览

> 原文标题：ObservabilityCON 2020: Your guide to the newest announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs/
> 发布日期：2020-10-27

---

## 核心要点

- **Loki 2.0** 让 LogQL 在查询时转换日志并提取标签，不必预先定义标签、也不必把标签写进数据库；Loki 当时的活跃安装量已超过 2 万。
- Loki 2.0 内置**分布式规则评估引擎**，任何 LogQL 查询都能直接写成告警规则，不再需要把 Loki 当 Prometheus 数据源绕一圈。
- **Grafana Tempo** 是新的开源分布式追踪后端，只依赖 S3/GCS 这类对象存储，兼容 Jaeger、Zipkin、OpenTelemetry 协议，并由 Grafana Agent 用同一套服务发现接入。
- **Grafana 7.3** 的重心是 exemplar：能从指标图上的某个点直接跳到对应 trace，再跳到相关日志；此外还有渐变色板、表格单元格 hover、更多转换与 CloudWatch 性能改进。
- 企业侧新增三项治理能力：**数据源使用洞察**、**审计日志**、**SAML 2.0 认证**；所有企业版插件重写并加入后端组件后，一律支持告警。
- **Grafana Metrics Enterprise（GME）** 基于 Cortex，把 Prometheus-as-a-Service 卖给需要横向扩展自建 Prometheus 的大型组织。

## 导读

这篇是 2020 年 ObservabilityCON 主题演讲的发布索引，回答的是「Grafana Labs 这一周到底发了什么、各自解决什么问题」。主线很清楚：日志侧用 Loki 2.0 把「查询时解析」变成默认能力，追踪侧用 Tempo 把存储成本压到只剩对象存储，Grafana 7.3 再用 exemplar 把指标、trace、日志三条线缝起来；企业侧补齐洞察、审计与 SAML 三块治理拼图。读完你能判断哪些能力要升级、哪些属于 Grafana Cloud / Enterprise 的付费范围，以及每场相关 session 该去哪里看。

---

今天上午的 [ObservabilityCON 主题演讲](https://grafana.com/go/observabilitycon/2020/keynote-what-is-observability/?pg=blog&plcmt=in-text)上，我们公布了一些一直在为客户和社区推进的项目与功能增强。但这还没完。整个这一周，我们会继续揭晓新功能、用现场 demo 讲得更深，并分享我们塑造可观测性未来的计划。要看的发布和功能这么多，我们希望确保你知道去哪里获取这些进展的更多细节。下面就是 Grafana Labs 全部最新发布的一份指南。

## 日志

10 月 28 日（周三）16:00 UTC，来参加 [Observability with logs & Grafana](https://grafana.com/go/observabilitycon/2020/observability-with-logs-grafana/?pg=blog&plcmt=in-text) 这场，了解我们最新的重要版本 Loki 2.0，以及如何用 Grafana 优化你现有的日志方案。

### Loki 2.0

Loki 发布至今还不到一年，看到它在社区里被越来越多地采用——活跃安装量超过 2 万——实在令人兴奋。我们一直在为 Loki 2.0 努力，帮用户提升性能、减少依赖，从而继续为今天依赖 Loki 的所有人以及未来的用户，提供一个出色的日志方案。

今天这个重要版本包含对 Loki 查询语言的改进。在 Loki 2.0 里，用户可以转换日志并提取额外的标签，从而实现更多过滤与分组。而且现在，转换可以作用于你所有的日志内容——不管是 log 格式、JSON 日志行，还是结构化、非结构化的内容。借助 2.0 提供的查询工具，用户可以转换上述任意格式的日志，把它们归一化，再在这份数据上做更复杂的查询，而**不需要提前定义标签、也不需要把这些标签存进数据库**。

![Loki 2.0 中用 LogQL 从 JSON 日志行里解析出 response_status、response_size 等字段，解析结果直接成为可过滤的标签](https://a-us.storyblok.com/f/1022730/b2263f49e8/obscon_recap7.png)

*在上面的例子里，你可以看到从 JSON 日志行里解析出键值对、再把它们变成可过滤标签有多容易。*

最大的好处是：Loki 依然省钱、易用，同时现在你能查询、分析、聚合日志数据的方式只受想象力限制。

> 💡 **译注**：为什么「查询时提取标签」这么关键？Loki 的索引模型只索引标签（label），日志正文不建索引，这是它比 Elasticsearch 便宜一个量级的原因；代价是过去你必须提前决定 label 怎么切，切错了就得重新写历史数据。2.0 的解析管道把「提取」推迟到查询时刻：同一批原始日志，今天可以按 `status` 分组，明天改成按 `uri` 过滤，都不需要回填或重建索引。反过来说，这也意味着解析开销落在每次查询上，高频、大范围的查询要留意 CPU。

以前想用 Loki 做告警，你得把 Loki 配成 [Prometheus](https://grafana.com/oss/prometheus/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 数据源，再让 Grafana 用它生成 Grafana 告警。在 Loki 2.0 里，我们集成了一套分布式的规则评估引擎，你可以写任意 Loki 2.0 查询来生成告警语句。

![Loki 2.0 的告警规则：expr 直接写 LogQL（含 json 解析与状态码过滤），for、labels、annotations 的写法与 Prometheus 规则同构](https://a-us.storyblok.com/f/1022730/215aa4adc2/obscon_recap2.png)

## 追踪

10 月 28 日（周三）17:40 UTC，来参加 [Tracing made simple with Grafana](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=in-text) 这场，了解我们新的分布式追踪后端 Grafana Tempo，以及如何用 Grafana 做追踪。

### Grafana Tempo

[Grafana Tempo](https://grafana.com/oss/tempo/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 是我们新的开源、易用、可大规模扩展的分布式追踪后端。与市面上现有的其他方案相比，它只需要 S3 或 GCS 这类对象存储，因此成本极低。

Grafana Tempo 为把指标、日志、trace 无缝关联而设计，让用户能收窄到某一条具体的 trace，从而更快排障。它与 Grafana、Prometheus、Loki 深度集成。[Grafana Agent](https://grafana.com/docs/grafana-cloud/getting-started/agent/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 提供了对 Tempo 的支持，复用的是与 Prometheus、Loki 相同的服务发现。

Tempo 可以和任何开源追踪协议配合使用，包括 Jaeger、Zipkin 和 OpenTelemetry。

![Grafana Explore 分屏：左边是 Tempo 里的 trace，右边是 Loki 里的日志，出错 span 与对应日志行被直接关联起来](https://a-us.storyblok.com/f/1022730/67c8ea2780/obscon_recap1.png)

## Grafana

看[Grafana: The open and composable observability platform](https://grafana.com/go/observabilitycon/2020/grafana-the-open-and-composable-observability-platform/?pg=blog&plcmt=in-text) 这场点播视频，了解 Grafana 最新的功能与增强。

### Grafana 7.3

随着我们不断扩展产品线，我们清楚：在各个项目与商业产品之间维持一致的体验很重要。这也是 Grafana 7.3 的一个重点——确保 Grafana 与 Tempo 通过 exemplar 打通，提供无缝体验。exemplar 让你找到「exemplify 了某个模式」的那条 trace，并且能直接从指标跳到相关 trace、再跳到具体日志，从而加速调试过程。

![指标图上的每个点都是一个 exemplar，悬停展开后能看到 traceID，一点就跳到 Tempo](https://a-us.storyblok.com/f/1022730/4d7e163c8d/obscon_recap3.png)

*现在可以直接从指标里发现 trace 了。*

但这并不是 7.3 的唯一重点……7.3 还带来了一些很酷的新功能，比如可用来个性化 dashboard 的渐变色调色板。表格面板新增了单元格 hover，还有更多转换、更好的导出功能、CloudWatch 的性能改进等等！

![Grafana 7.3 的颜色方案选择：单色、按阈值取色，以及多种多色渐变](https://a-us.storyblok.com/f/1022730/781c23ffdb/obscon_recap4.png)

> 💡 **译注**：exemplar 到底解决了什么？指标是聚合后的数字——p99 涨了，但那一根尖峰背后的具体请求是看不见的；trace 是单次请求的完整链路，可它没有「聚合视图」，你不知道该看哪一条。exemplar 就是在采样点上挂一个 trace id，把「聚合异常」和「单次现场」连成一条边。这也是 Grafana 7.3 把 exemplar 当作发布重心的原因：没有它，metrics 与 traces 只是两个并列面板；有了它，一次点击就能从「哪里慢了」走到「为什么慢」。

### 插件

我们可观测性战略的一个关键部分，是与客户和社区一起，用各种数据源插件扩展 Grafana，让你能把自己正在用的工具里的数据组装进可观测性方案。这一周我们会陆续介绍其中一些新插件，展示如何用它们在 Grafana 里从数据中获得更多洞察。

看看最近发布的插件：

- [Wavefront](https://grafana.com/grafana/plugins/grafana-wavefront-datasource?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [GitHub](https://grafana.com/grafana/plugins/grafana-github-datasource?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [Snowflake](https://grafana.com/grafana/plugins/grafana-snowflake-datasource?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [MongoDB](https://grafana.com/grafana/plugins/grafana-mongodb-datasource?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- 我们还更新了 [Oracle](https://grafana.com/blog/2020/03/24/how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)、[ServiceNow](https://grafana.com/blog/2020/10/01/new-features-in-the-servicenow-plugin-for-grafana-table-query-annotations-and-more/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 和 [Dynatrace](https://grafana.com/blog/2020/09/03/take-a-peek-inside-the-latest-version-of-the-dynatrace-enterprise-plugin-for-grafana/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 插件。

另外，现在所有企业版插件都支持告警了，因为它们已被重写、加入了后端组件。这意味着你可以基于任何 Enterprise 插件的数据创建 Grafana 告警，比如 Datadog、New Relic、Oracle 和 AppDynamics。

> 💡 **译注**：为什么「加了后端组件」才能告警？Grafana 的告警评估跑在服务端，curler 定时执行规则、判断阈值，全程不经过浏览器。早期很多企业版插件是纯前端实现，查询由浏览器直接发往第三方 API——服务端手里没有凭据、也没有查询逻辑，自然无法按计划评估。把查询下沉成 Go 后端（backend plugin）之后，告警、以及 Recording rule 这类无人值守场景才有可能成立。

### 数据源使用洞察

如果你在一个分布式团队里，或者要为一个大型组织负责，那么判断「该把精力投到哪里修问题」甚至「这些问题是否真的存在」都会很困难。使用洞察（usage insights）过去只覆盖 dashboard。有了数据源使用洞察，你可以跟踪数据源的查询次数、查询耗时和错误数，从而理解数据源是怎么被使用的，并让它们保持可靠与高性能。

![数据源 Insights 页：最近 30 天的查询量、错误数与平均加载时长三条曲线](https://a-us.storyblok.com/f/1022730/e5c6f72529/obscon_recap9.png)

*数据源使用洞察只对持有 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 许可的客户开放。*

### 审计日志

Grafana 用户会在日志和指标里接触到各种敏感信息。有了审计日志，你可以记录用户操作，用来管理和缓解可疑行为、满足合规要求。这样你和你的团队就能更有信心地在 Grafana 里共享这些敏感信息。

![Audit Logs dashboard：按会话、用户/团队/组织管理、文件夹与 dashboard、数据源、告警等分类统计审计事件，成功与失败分开着色](https://a-us.storyblok.com/f/1022730/5624b40f21/obscon_recap6.png)

*审计日志只对持有 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 许可的客户开放。*

### SAML 认证

新的 SAML 认证集成现已面向 Grafana Enterprise 客户提供，它允许你通过外部 SAML 2.0 身份提供方（IdP）登录。启用后，Grafana 在认证流程中成为服务提供方（SP），与 IdP 交互以交换用户信息。想了解如何配置并开始使用 SAML 认证，请查阅我们的[文档](https://grafana.com/docs/grafana/latest/enterprise/saml/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)。

*SAML 认证只对持有 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 许可的客户开放。*

### 用 Grafana Cloud 更快拿到 dashboard

新增的引导向导让上手 Grafana Cloud 变得简单。你会看到一步步的说明：轻松安装 cloud agent、省事地配置带实时指标和告警的预置 dashboard，还有一个额外的界面用来管理这些 dashboard 的安装。

### Grafana Cloud Alerting

过去几周，我们一直在推出一项令人兴奋的更新，它让 [Grafana Cloud](https://grafana.com/products/cloud?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 的告警体验好得多。最棒的是：它极其简单，又极其有效。你可以在侧边导航栏的全新图标里找到它：[Grafana Cloud Alerting](https://grafana.com/docs/grafana-cloud/alerts/grafana-cloud-alerting/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)。

只要 Grafana Cloud 跑起来了，Prometheus 风格的告警与 recording rule 的全部能力就在你手边：不需要额外工具、不需要下载、也不需要命令行那一套。你可以在一个地方查看所有规则；如果你以前接触过这类告警，会觉得相当熟悉。更棒的是，你还能在同一个页面上创建、更新和删除所有规则，完全不用碰配置文件（当然你想碰也可以！），这样就不必操心切换上下文了。你甚至可以在这里更新 Alertmanager 配置。

![Grafana Cloud Alerting 界面：Alerts and rules 与 Alertmanager 两个标签页，规则按 firing / pending / inactive 过滤，右侧可查看当前规则总数](https://a-us.storyblok.com/f/1022730/b56322773f/obscon_recap8.png)

## 指标

10 月 27 日（周二）16:00 UTC，来参加 [The evolution of Prometheus observability](https://grafana.com/go/observabilitycon/2020/the-evolution-of-prometheus-observability/?pg=blog&plcmt=in-text) 这场，了解 Prometheus、Cortex 与 Grafana Metrics Enterprise。

### Grafana Metrics Enterprise

我们最新的产品 [Grafana Metrics Enterprise](https://grafana.com/products/metrics-enterprise/?pg=observabilitycon-2020-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)（GME）构建在 Cortex 之上，提供简单、可扩展的方案，让大规模运行的组织也能用上 Prometheus-as-a-Service。

它是同类中的第一个：一个面向大型公司的 Prometheus-as-a-Service 方案，为任何想把现有 Prometheus 部署横向扩展的组织提供了几项关键能力。

![Grafana Metrics Enterprise 的实例管理页：按 team 隔离实例，配 Access Policies、Ingester Ring 与 Config 三个标签页](https://a-us.storyblok.com/f/1022730/9abc6fc3f6/obscon_recap5.png)

---

## 总结

- **三条信号各有一次实质性升级**：Loki 2.0 把日志解析搬到查询期、并内置规则引擎；Tempo 把 trace 存储的依赖压到只有对象存储；Grafana 7.3 用 exemplar 把三者从「并列面板」变成「可跳转的链路」。
- **成本模型是关键卖点**：Tempo 不需要 Elasticsearch / Cassandra 集群，Loki 不做全文索引，两者都在用「少建索引」换规模。
- **告警能力在这次发布里被统一**：Loki 有了自己的规则引擎，企业版插件因为加了后端组件也全部支持告警，Grafana Cloud Alerting 则把 Prometheus 风格规则搬进了 UI。
- **治理功能全是 Enterprise 门槛**：数据源使用洞察、审计日志、SAML 2.0、数据源权限，都不在 OSS 版内。
- **GME 是 Cortex 的商业化出口**：自建 Prometheus 撞到单机上限的组织，是它明确的目标客户。
- 一句话：这一周的主题是「把三种信号缝起来」，而不是单点功能堆料。
