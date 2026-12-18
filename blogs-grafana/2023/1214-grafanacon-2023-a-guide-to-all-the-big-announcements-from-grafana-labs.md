# GrafanaCON 2023：Grafana Labs 所有重大公告指南

> 原文标题：GrafanaCON 2023: A guide to all the big announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/
> 发布日期：2023-06-14

---


## 核心要点

- GrafanaCON 2023 标志着一个重大里程碑：它既是 Grafana 10 的正式发布，也是用 Grafana 庆祝十年仪表盘历程的起点
- 而随着你的网络扩展、组织规模增长，Grafana 10 还提供增强的安全性，包括扩展的基于角色的访问控制（RBAC）与精简的 SAML 认证
- 此外，你今天就可以按需观看 GrafanaCON 2023 的 30 多场议程
- 今年六月还有在全世界 20 多个城市举办的 GrafanaCON 2023 本地聚会，让你有机会与你身边的 Grafana 社区面对面交流
- 每场聚会的议程请见官方的 GrafanaCON 2023 本地聚会页面

## 导读

GrafanaCON 2023 标志着一个重大里程碑：它既是 Grafana 10 的正式发布，也是用 Grafana 庆祝十年仪表盘历程的起点。（全文分 3 个小节展开。）

---

[GrafanaCON 2023 开幕主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)以一段详述 Grafana 起源故事的短视频开场。（完整纪录片将于今年晚些时候发布。）随后，Grafana Labs 联合创始人 Raj Dutt、Torkel Ödegaard 与 Anthony Wood 从 Grafana 的诞生地瑞典斯德哥尔摩直播，回顾了自 Ödegaard [在 2013 年提交第一个 commit](https://grafana.com/blog/2019/10/04/grafana-labs-at-5-how-we-got-here-and-where-were-going/?pg=blog&plcmt=body-txt)以来 Grafana 项目走过的历程，并展示了一些令人兴奋的进展——它们将帮助塑造 Grafana、可观测性以及我们开源社区的未来。

下面是这场年度最大社区活动全部重大新闻的汇总。

此外，你今天就可以按需观看 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt) 的 30 多场议程。整个活动期间，我们还重点介绍了以下领域的最新更新：日志方向的 [Grafana Loki](https://grafana.com/about/events/grafanacon/2023/session/loki-new-tsdb-improve-performance-lower-costs/?pg=blog&plcmt=body-txt)、trace 方向的 [Grafana Tempo](https://grafana.com/about/events/grafanacon/2023/session/oss-distributed-tracing-with-traceql/?pg=blog&plcmt=body-txt)、指标方向的 [Grafana Mimir](https://grafana.com/about/events/grafanacon/2023/session/tsdb-mimir-recap/?pg=blog&plcmt=body-txt)、持续剖析方向的 [Grafana Pyroscope](https://grafana.com/about/events/grafanacon/2023/session/continuous-profiling-with-grafana-pyroscope/?pg=blog&plcmt=body-txt)等！

今年六月还有在全世界 20 多个城市举办的 [GrafanaCON 2023 本地聚会](https://grafana.com/blog/2023/06/02/grafanacon-2023-local-meetups-connect-with-the-grafana-community-near-you/?pg=blog&plcmt=body-txt)，让你有机会与你身边的 Grafana 社区面对面交流。每场聚会的议程请见官方的 [GrafanaCON 2023 本地聚会页面](https://grafana.com/about/events/grafanacon/2023/local/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这篇公告里「免费额度」那一段值得单独理解一下。Grafana Cloud 的 Free 档采用的是一种「**按信号分别给配额**」的模型：3 个用户、10k series 指标、50GB 日志、50GB trace、50GB profiles、500 VUH 的 k6 压测时长。这与「按主机数」或「按席位」的传统 SaaS 计费不同——它把每一类信号当成独立的资源池，用超了某类可以单独升级或单独降采样，而不必整体涨价。理解了这一点，就能明白为什么本文强调「新增企业插件访问权」是纯粹的加量（不加任何配额项，只放开数据源范围）。

下图示意 Grafana Cloud Free 档的配额构成与本次新增：

```
                 Grafana Cloud Free 档（forever-free）
   ┌──────────────────────┬───────────────────────────────┐
   │ 用户席位             │ 3 users                       │
   ├──────────────────────┼───────────────────────────────┤
   │ Metrics              │ 10k series                    │
   │ Logs                 │ 50 GB                         │
   │ Traces               │ 50 GB                         │
   │ Profiles             │ 50 GB                         │
   │ k6 压测              │ 500 VUH（虚拟用户小时）       │
   ├──────────────────────┼───────────────────────────────┤
   │ 附带能力             │ IRM · 持续剖析 · 基础设施监控 │
   └──────────────────────┴───────────────────────────────┘
                          ＋ 本次新增
   ┌──────────────────────────────────────────────────────┐
   │ 全部企业级数据源插件（原先仅付费档可用）             │
   │ ServiceNow · Splunk · Snowflake · Datadog · MongoDB  │
   │ Oracle · New Relic · Dynatrace · Wavefront ·         │
   │ AppDynamics                                          │
   └──────────────────────────────────────────────────────┘
```

注意新增项落在最下面那一层：**没有改动任何配额数字，只放宽了可接入的数据源范围**。

## Grafana 10 来了！

十年间，Grafana 生态只变得更大。如今全球有 2000 万用户、150 个数据源，既有开源也有商业。

「Grafana 成功之处令人瞩目的是其可视化能力的演进——随着 Grafana 仪表盘变得无处不在，这些能力真正绽放了，」Ödegaard 说。「它的足迹变得如此之大，社区源源不断涌来的可视化与用例新想法如此之多，实在令人难以置信。」

Grafana 10 也不例外。除了 datagrid 面板与 trend 面板这类[新可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)，Ödegaard 与工程总监 Mihaela Maior 还预览了 Grafana UI 的一些最新改进——它们让上手仪表盘更简单，把步骤从 15 步压缩到 4 步。此外还有连接（Correlations！）、组织（Subfolders！）与共享（Public Dashboards！）全部数据的新方式。

而随着你的网络扩展、组织规模增长，Grafana 10 还提供增强的安全性，包括扩展的基于角色的访问控制（RBAC）与精简的 SAML 认证。

随后 Ödegaard 预览了下一代仪表盘体验：Grafana Scenes，一个新的前端库，让你把漂亮的仪表盘体验直接构建进自己的产品。更多信息请查看 [GitHub 上的 Grafana Scenes](https://grafana.github.io/scenes/)，或观看 GrafanaCON 议程[「如何用 Grafana Scenes 构建动态、可自定义的仪表盘」](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs&plcmt=in-text)。

想了解更多关于最新版 Grafana 的内容，请[阅读我们博客上的 Grafana 10 发布文章](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs&plcmt=in-text)；想看 Grafana 10 的完整演示，请观看 GrafanaCON 议程[「深入 Grafana 10」](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)。

想试用新特性，请[升级你的实例](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=body-txt)或[立即下载 Grafana 10](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)。如果你是 Grafana 新手，最便捷的上手方式就是注册 Grafana Cloud——它有慷慨的永久免费额度，并为各种使用场景准备了方案。[立即获取免费账号！](https://grafana.com/signup/cloud?pg=blog&plcmt=body-txt)

## Grafana Cloud 免费档新增更多功能

自两年多前我们宣布 Grafana Cloud 的「永久免费」档以来，我们一直自豪地提供一个真正有用的 Cloud Free 方案：包含 3 个用户、10k 指标、50GB 日志、50GB trace、50GB profiles、500 虚拟用户小时的 k6 压测、IRM、持续剖析、基础设施监控等。

今天在 GrafanaCON 上，Grafana Labs CEO Raj Dutt 宣布公司将为 Grafana Cloud 免费档再添内容，包括访问全部企业级插件，可连接如下数据源：

- [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)
- [Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)
- [Snowflake](https://grafana.com/solutions/snowflake/visualize/?pg=blog&plcmt=body-txt)
- [Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)
- [MongoDB](https://grafana.com/solutions/mongodb/visualize/?pg=blog&plcmt=body-txt)
- [Oracle](https://grafana.com/solutions/oracle-database/visualize/?pg=blog&plcmt=body-txt)
- [New Relic](https://grafana.com/solutions/new-relic/visualize/?pg=blog&plcmt=body-txt)
- [Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt)
- [Wavefront](https://grafana.com/solutions/wavefront/visualize/?pg=blog&plcmt=body-txt)
- [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt)

Grafana Cloud 上托管的开放、可组合可观测性栈近来也扩展了能力，包括用 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 做负载与性能测试、用 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 做事件响应与管理、用 [Grafana Cloud Profiles](https://grafana.com/blog/2023/06/07/continuous-profiling-now-in-public-preview-in-grafana-cloud/?pg=grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs&plcmt=in-text) 做持续剖析，以及基础设施监控的开箱即用集成，例如 [Kubernetes 监控](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)。

你可以[立即注册免费的 Grafana Cloud 账号](https://grafana.com/signup/cloud/?pg=blog&plcmt=body-txt)。Grafana Cloud 也在各大主流云平台上线：[AWS](http://aws.amazon.com/marketplace/pp/prodview-anxuqzhheaoya)、[Microsoft Azure](https://azuremarketplace.microsoft.com/en-gb/marketplace/apps/grafana-labs.grafana-cloud-new) 与 [Google Cloud](https://console.cloud.google.com/marketplace/details/grafana-public/grafana-cloud)。此外，Grafana Labs 还与[腾讯云](https://www.tencentcloud.com/products/tcmg)及[阿里云](https://grafana.com/about/press/2021/09/14/grafana-labs-and-alibaba-cloud-bring-pervasive-visualization-and-dashboarding-to-asia-pacific-region/?pg=grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs&plcmt=in-text)建立了合作，在亚太地区提供托管版 Grafana。

想了解更多，请按需观看 [GrafanaCON 2023 开幕主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt)。

## Golden Grot 奖得主揭晓！

传统的十周年纪念礼物是锡器；不过在 Grafana Labs，我们决定用黄金来庆祝。在 GrafanaCON 2023 主题演讲中，Raj Dutt 颁发了首届 [Golden Grot Awards](https://grafana.com/about/events/grafanacon/2023/golden-grot-awards/?pg=blog&plcmt=body-txt)，表彰社区成员创建的仪表盘。

个人类别的获奖者是 Nicky Sonnemans，他构建了一个公共仪表盘，提供对欧洲能源基础设施与实时成本的可见性。

专业类别的桂冠属于南非公司 RadixTrie PTY LTD 的 CNC 团队负责人 Raymond Sowden，他团队的仪表盘让技术人员与客户能洞察 Oracle JD Edwards EnterpriseOne ERP 的整体健康状况与性能。

想了解更多，请访问官方的 [Golden Grot Awards 页面](https://grafana.com/about/events/grafanacon/2023/golden-grot-awards/?pg=blog&plcmt=body-txt)。

*关于这些公告的更多信息，请阅读我们关于 [GrafanaCON 2023 的完整新闻稿](https://grafana.com/about/press/2023/06/13/grafana-ships-v10-on-10-year-anniversary-as-it-surpasses-20-million-users/?pg=blog&plcmt=body-txt)。你现在也可以按需观看全部 [GrafanaCON 2023 议程](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)。*

---

## 总结

**关键结论**

- GrafanaCON 2023 标志着一个重大里程碑：它既是 Grafana 10 的正式发布，也是用 Grafana 庆祝十年仪表盘历程的起点
- 而随着你的网络扩展、组织规模增长，Grafana 10 还提供增强的安全性，包括扩展的基于角色的访问控制（RBAC）与精简的 SAML 认证
- 此外，你今天就可以按需观看 GrafanaCON 2023 的 30 多场议程

**行文脉络**

- Grafana 10 来了！
- Grafana Cloud 免费档新增更多功能
- Golden Grot 奖得主揭晓！

*（本段由正文结构与核心要点自动整理。）*
