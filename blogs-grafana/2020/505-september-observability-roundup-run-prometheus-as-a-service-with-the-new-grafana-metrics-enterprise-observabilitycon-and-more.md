# 九月可观测性月报：用全新的 Grafana Metrics Enterprise 跑 Prometheus-as-a-Service、ObservabilityCON 及更多

> 原文标题：September observability roundup: Run Prometheus-as-a-Service with the new Grafana Metrics Enterprise, ObservabilityCON, and more
> 原文链接：https://grafana.com/blog/september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more/
> 发布日期：2020-09-23

---

## 核心要点

- Grafana Metrics Enterprise（GME，现名 Grafana Enterprise Metrics）基于 Cortex 构建，是面向大规模组织的 Prometheus-as-a-Service，主打集中式、水平可扩展、带副本的架构。
- Grafana Cloud 侧边栏新增 Grafana Cloud Alerting 入口，Prometheus 风格的告警与 recording rules 可在 UI 里增删改查，也能直接改 Alertmanager 配置，全程不必碰配置文件。
- GitHub 数据源首个版本发布，能力是注解、表格展示与变量联动；Dynatrace 企业插件同步更新，支持 Metrics API v2 与自定义指标、指标别名。
- 社区侧：CNCF 的可观测性调研显示 Prometheus 与 Grafana 是推荐度最高的两项技术，三分之二的受访公司在两者配合使用。
- ObservabilityCON 定档 10 月 26–29 日，线上免费；GME 另有 Tom Wilkie 与 Matt Mendick 主讲的直播 webinar。

## 导读

这是一篇产品月报，回答的是「2020 年 9 月 Grafana Labs 在可观测性这一侧都放出了什么」。四件事按重要性排列：GME 把 Cortex 打包成企业版 Prometheus-as-a-Service，解决「自建 Prometheus 撑不住规模」的问题；Grafana Cloud 把 Prometheus 风格告警搬进 Web UI，解决「写告警还得有服务器权限」的问题；GitHub 与 Dynatrace 两个插件补齐数据源；最后由 CNCF 调研数据说明前两件事为什么值得做。读完你能分清哪些是产品、哪些是插件、哪些只是活动预告，也能拿到每个方向对应的延伸阅读链接。

---

## Grafana Labs 的新东西

### Grafana Metrics Enterprise

**它是什么？**

→ 我们最新的产品，[Grafana Metrics Enterprise](https://grafana.com/products/enterprise/metrics/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)（编者注：现名 Grafana Enterprise Metrics）。GME 基于 Cortex 构建，是一个简单且可扩展的方案，为运行在大规模下的组织提供 Prometheus-as-a-Service。

**它强在哪？**

它是同类产品中的第一个：一个为大型企业设计的 Prometheus-as-a-Service 方案，提供了任何想要扩容现有 Prometheus 部署的组织都需要的关键能力。

**去哪了解更多？**

看看这篇[博客](https://grafana.com/blog/2020/09/17/introducing-grafana-metrics-enterprise-a-prometheus-as-a-service-solution-for-enterprise-scale/?pg=blog&plcmt=body-txt)，讲 GME 为想要扩容 Prometheus 部署的组织提供了哪些方案。

你也可以[直接联系我们](https://grafana.com/contact?about=grafana-metrics-enterprise&pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)了解更多。

> 💡 **译注**：GME 与开源自建 Prometheus 的差别不在查询层，而在「多租户 + 长期存储」这两件事上：Cortex 把样本按租户隔离、把 block 落到对象存储，查询时再从 store-gateway 拉回来。所以它卖的不是一个更快的 Prometheus，而是「几十个团队共用一套指标后端、每条序列保留一年以上」这种规模下才成立的需求。也正因如此，它的定价与部署形态都偏企业向，而不是给单机 Prometheus 换个 UI。

### Grafana Cloud 的 Prometheus 风格告警

接下来几周会推送一个让人兴奋的更新，让 [Grafana Cloud](https://grafana.com/products/cloud?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text) 的告警体验愉快得多。

**它强在哪？**

它简单到极致，也有效到极致。侧边导航里出现了一个全新图标：[Grafana Cloud Alerting](https://grafana.com/docs/grafana-cloud/alerts/grafana-cloud-alerting/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)。也就是说，只要你的 Grafana Cloud 跑起来了，Prometheus 风格告警与 recording rules 的全部能力就触手可及：不需要额外工具、不需要下载、不需要命令行花活。你可以在一个地方查看所有规则，如果以前用过这类告警，界面会相当眼熟。更好的是，你还能在同一个页面上创建、更新、删除所有这些规则，完全不用碰任何配置文件（当然，如果你愿意，仍然可以用文件方式），因此永远不必担心上下文切换。你甚至可以在这里更新 Alertmanager 配置。就这么简单。

**去哪了解更多？**

读一读博客上关于 [Grafana Cloud 全新 Prometheus 风格告警](https://grafana.com/blog/2020/09/15/introducing-prometheus-style-alerting-for-grafana-cloud/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)的全部内容，并[立刻注册免费试用](https://grafana.com/auth/sign-up/create-user?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)！

### 全新的 GitHub 插件

**它是什么？**

这是 [GitHub 数据源](https://grafana.com/grafana/plugins/grafana-github-datasource?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)的首个版本，源码在 [github.com/grafana/github-datasource](https://github.com/grafana/github-datasource)。借助 GitHub 数据源，Grafana 用户可以可视化 GitHub API 中的数据。

**它强在哪？**

有了这个新的开源插件，你可以做这些事：

- 为 releases、commits、issues 和 pull requests 这类事件打注解。
- 以表格形式展示 GitHub 数据。
- 用 dashboard 变量让同一批面板服务不同的数据集，或用多值变量创建重复面板。

**去哪了解更多？**

读一读我们最近这篇[如何用 Grafana GitHub 插件跟踪积压 pull request](https://grafana.com/blog/2020/09/21/how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)的博客。

### Dynatrace 插件的最新版本

**它是什么？**

我们对企业版 [Dynatrace 插件](https://grafana.com/grafana/plugins/grafana-dynatrace-datasource?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)做了一批有用的改进，方便你从 Metrics API v2 数据和自定义指标里做出对用户友好、能直接给管理层看的 dashboard。

**它强在哪？**

- 这次更新让 Dynatrace 的配置与上手监控都更简单。
- 现在组合一条查询真的很轻松。
- 现在可以给指标名起别名，让看板的人更容易理解。
- 你可以用 Grafana 的各种能力，比如 [transformations](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)，以及各种内置面板类型，像是大家钟爱的 [stat panel](https://grafana.com/docs/grafana/latest/panels/visualizations/stat-panel/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text) 和一直很受欢迎的 [gauge panel](https://grafana.com/docs/grafana/latest/panels/visualizations/gauge-panel/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)。

**去哪了解更多？**

看这篇[博客](https://grafana.com/blog/2020/09/03/take-a-peek-inside-the-latest-version-of-the-dynatrace-enterprise-plugin-for-grafana/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)了解全部细节。

## 本月热门

### Torkel 在 Kubernetes Podcast 上与 Craig Box、Adam Glick 对谈

我们的联合创始人（也是 Grafana 的创作者与项目负责人）Torkel Ödegaard 上了 Kubernetes Podcast。[听这期节目](https://kubernetespodcast.com/episode/122-grafana/)，Torkel 和 Craig Box、Adam Glick 聊了他怎么从给电子游戏做 mod，一路走到构建一个数据可视化平台，并联合创办了一家如今提供基于 Prometheus 的完整监控服务的公司。

### Loki 的最新动态

Owen Diehl——我们团队里 Loki 的维护者之一——写了关于 Loki 日志系统那些常被忽略的[组织层面收益](https://grafana.com/blog/2020/09/09/all-the-non-technical-advantages-of-loki-reduce-costs-streamline-operations-build-better-teams/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)，包括降低成本、简化运维、打造更好的团队。如果你想进一步降低运维负担，[注册 Grafana Cloud 免费试用](https://grafana.com/auth/sign-up/create-user?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)。

## 活动与社区

### 先睹 GME 为快

我们会为这次发布办一场直播 webinar，主讲人是 Grafana Labs 产品副总裁、Prometheus 维护者、Cortex 联合创建者 Tom Wilkie，以及工程总监 Matt Mendick。你会了解到 GME 的：

- 集中式、水平可扩展、带副本的架构
- 集中式访问控制与认证
- 以高性价比的方式简单部署和维护你完整的指标集合
- 由我们团队提供的支持、培训和咨询，团队里就有 Prometheus 与 Cortex 的维护者

[在这里注册 webinar](https://grafana.com/go/webinar/adopting-prometheus-enterprise/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)。

### Grafana ObservabilityCON

别错过现场技术演讲、demo、问答，以及对 Grafana、Prometheus、Loki 和开源可观测性生态里其他你所热爱的一切的深入探讨！Grafana ObservabilityCON 于 10 月 26–29 日在线上直播，免费。如果你有精彩的可观测性故事想分享，别等了——我们的 CFP **今天**就截止！[免费注册](https://grafana.com/about/events/observabilitycon/2020/?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)，或在[这里提交你的演讲想法](https://grafana-labs.typeform.com/to/TstB3AOo#src=blog)。

### 新的社区插件

社区构建的 Service Dependency Graph Panel 插件相当漂亮，可以让你监控某个服务的延迟、错误和请求。[点这里了解更多](https://grafana.com/grafana/plugins/novatec-sdg-panel?pg=september-observability-roundup-run-prometheus-as-a-service-with-the-new-grafana-metrics-enterprise-observabilitycon-and-more&plcmt=in-text)。

### CNCF 可观测性调研

终端用户已经表态了！[CNCF 的一项可观测性调研](https://radar.cncf.io/2020-09-observability)发现，推荐度最高的两项技术是 Prometheus 和 Grafana，而三分之二的受访公司正在把两者配合使用。[读这篇博客](https://www.cncf.io/blog/2020/09/11/cncf-end-user-technology-radar-observability-september-2020/)。

---

## 总结

- **月报的价值在于给出「该关注哪一个」的判断**：四项更新里只有 GME 是新产品，其余三项分别是云产品能力的补齐、一个数据源插件、一个企业插件的迭代，量级并不同。
- **GME 的定位要从 Cortex 去理解**：多租户隔离与对象存储长期保留是它相对自建 Prometheus 的核心增量，而不是查询性能。
- **Grafana Cloud Alerting 改的是控制面**：规则仍由托管 Prometheus 求值、Alertmanager 路由，变的只是「谁能写规则」——从有服务器权限的人变成有 Grafana 权限的人。
- **社区插件与调研数据是选型参考**：Service Dependency Graph Panel 补的是服务拓扑视图；CNCF 调研里 Prometheus + Grafana 的组合已被三分之二受访公司采用，说明这条技术栈不是小众选择。
- **活动类信息有时效**：ObservabilityCON 的 CFP 当天截止，webinar 与大会注册链接请以官方页面现状为准。
