# timeShift（GrafanaBuzz，周报）第 82 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 82
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-82/
> 发布日期：2019-03-23

---

## 核心要点

- Grafana v6.0.2 是本期稳定版，共 6 个 bug fix：AlertList 面板链接 404（#15975）、dashboard 面板渲染错误处理（#15970）、LDAP 匿名 bind（#15872）、Discord 通知器无图时崩溃（#15833）、VizPicker 抢焦点（#15802）、配置 `root_url` 后数据源编辑页返回按钮 URL 错误（#15759）。
- 新增面板插件 Flowcharting Panel，可直接在 Grafana 里画流程图、架构图、平面图，意味着「图」不再只能是时序曲线。
- JSON Data Source 升到 0.1.3，Additional JSON Data 字段支持变量；Statusmap Panel 支持 Grafana 6.0、InfluxDB、MySQL 与初始注解；Sun and Moon Data Source 0.1.4 支持数据源 provisioning 与正午/午夜注解。
- KubeCon + CloudNativeCon Europe 2019 上 Tom Wilkie 连讲三场：Cortex 入门、Cortex 深入、Grafana Loki；同期还有 David Kaltschmidt 讲「分层组织的 dashboard 如何降低 oncall 认知负担」。
- Loki 发布后拿到 4500+ GitHub star，并在 Hacker News 头名位置停留超过 12 小时。

## 导读

这是 timeShift 周报第 82 期，信息集中在三块：一个刚发布的补丁版本、一批插件更新、一张密集的会议日程。它的价值不在于「新闻」，而在于它记录了一个时间切片——2019 年 3 月，Grafana 6.0 刚落地，Loki 刚发布几个月，Cortex 还在 CNCF sandbox 里，而 Grafana 团队正在用「讲清楚架构」的方式为这三个项目布道。读这一期，你能看到当时社区关心的具体问题：面板插件生态在往什么方向长、Loki 为什么强调「不索引日志内容」、以及 dashboard 设计第一次被当作一个独立议题来讲。

---

### 欢迎回到 TimeShift

本周我们有好几篇来自 Grafana Labs 博客的文章想分享给大家，另外还有一个新的面板插件和其他更新。也请看看我们接下来的活动，如果你会参加其中任何一场，欢迎过来打个招呼！

发现我们漏掉的文章？[联系我们](mailto:hello@grafana.com)。

**最新稳定版：Grafana v6.0.2**

Bug 修复：

- **告警**：修复 AlertList 面板链接导致「panel not found」错误的问题。#15975，@torkelo
- **Dashboard**：改进渲染 dashboard 面板时的错误处理。#15970，@torkelo
- **LDAP**：修复 ldap search 的匿名服务端 bind。#15872，@marefr
- **Discord**：修复 Discord 通知器在未生成图片时崩溃的问题。#15833，@marefr
- **面板编辑**：防止 VizPicker 中的搜索抢焦点。#15802，@peterholmberg
- **数据源管理**：修复配置了 `root_url` 时，数据源编辑页返回按钮 URL 错误的问题。#15759，@dprokop

查看 v6.0 的全部新特性与增强，立即下载 Grafana v6.0.2。

#### 博客圈精选

[**关于 OSS 许可证战争，你需要知道的一切（上）**](https://grafana.com/blog/2019/03/20/everything-you-need-to-know-about-the-oss-licensing-war-part-1./?utm_source=blog&utm_campaign=timeshift_82&pg=timeshiftgrafanabuzz-1w-issue-82&plcmt=in-text)：Grafana Labs 联合创始人兼 CEO Raj Dutt 描述了新一代商业开源公司与云的主导地位如何引爆一场许可证战争——它让人怀疑「开源」这个词本身的意义，也可能改变软件被开发、被资助、被交付的方式。作为入门，可以看 GrafanaCon 上关于同一话题的[那场激烈圆桌](https://www.youtube.com/watch?v=hvX3Q8kGz_0)。

[**GrafanaCon 洛杉矶站回顾：Grafana 6.0、LGTM 以及更多**](https://grafana.com/blog/2019/03/19/grafanacon-l.a.-recap-grafana-6.0-lgtm-and-more/?utm_source=blog&utm_campaign=timeshift_82&pg=timeshiftgrafanabuzz-1w-issue-82&plcmt=in-text)：如果你上个月没能来 GrafanaCon LA，我们整理了一份回顾，讲你错过了什么，并附上所有[演讲视频](https://www.grafanacon.org/2019/videos)的链接。

[**Pro Tips：Booking.com 如何用 Graphite 扛住每秒数百万指标**](https://grafana.com/blog/2019/03/21/how-booking.com-handles-millions-of-metrics-per-second-with-graphite/?utm_source=blog&utm_campaign=timeshift_82&pg=timeshiftgrafanabuzz-1w-issue-82&plcmt=in-text)：这场来自 GrafanaCon EU 2018 的演讲讨论了 [Booking.com](http://Booking.com) 如何把它的 Graphite 监控栈扩容到处理每秒超过 1000 万个唯一点，以及大规模处理指标时会遇到的挑战。

[**在 VMware Enterprise PKS 上用 Prometheus 开始做应用监控**](https://blogs.vmware.com/cloudnative/2019/03/20/monitoring-prometheus-vmware-enterprise-pks/)：随着应用从单体迁移到微服务和 Kubernetes，你监控应用的方式也在变。但该从哪里开始？Xiao 展示了如何无痛地用 Prometheus 和 Grafana 起步。

[**用 Grafana 可视化你的 Azure Sentinel 数据**](https://medium.com/@maarten.goet/visualize-your-azure-sentinel-data-with-grafana-ad26551104db)：了解如何使用 Grafana 以及微软为 Grafana 提供的 Log Analytics connector，来可视化你的 Azure Sentinel 数据。

[**在 Azure Kubernetes 集群（AKS）上搭建 Prometheus/Grafana 监控**](http://www.allaboutwindowssl.com/2019/03/setup-prometheus-grafana-monitoring-on-azure-kubernetes-cluster-aks/)：这篇 walkthrough 提供了一些 Grafana 与 Prometheus 的背景知识，并一步步带你完成在 AKS 上的全部安装与配置。

#### Grafana 插件更新

本周有一个新的面板插件和若干插件更新。要在自建 Grafana 上更新或安装插件，请使用 `grafana-cli` 工具；Hosted Grafana 则可以一键更新。

- **新插件：Flowcharting Panel** —— 用这个新面板创建流程图、示意图、平面图等等。
- **更新：JSON Data Source** —— 版本 0.1.3 允许在 Additional JSON Data 字段中使用变量。
- **更新：Statusmap Panel** —— 新增增强包括支持 Grafana 6.0、支持 InfluxDB 与 MySQL、初步的注解（annotation）支持等。
- **更新：Sun and Moon Data Source** —— 0.1.4 版本为 Sun and Moon Data Source 增加了数据源 provisioning 支持，以及正午和午夜注解。
- **更新：TrackMap Panel** —— 这次更新修复了与 Grafana v6.x 的问题，并增加了对 Snapshot 的支持。

#### 即将举行的活动

在推代码的间隙，我们喜欢去各种会议和 meetup 演讲、赞助和参会。我们也乐于提到世界各地其他与 Grafana 相关的活动。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Webinar：为什么开源对 DevOps 监控有效 | 03.26.19，美东时间下午 1 点**

了解如何用开源工具监控你的技术栈、系统和传感器的性能，方式更快、更简单、也更能扩展。

在这场 webinar 中，来自 Grafana 的 Jacob Lisi 和来自 InfluxData 的 Chris Churilo 会一步步教你如何把 InfluxDB 与 Grafana 这两个流行的开源项目搭配使用，去采集和分析来自虚拟与物理资产中尚未被利用的数据，让你对客户体验和业务增长获得新的可见性。

**DevOps Days Vancouver 2019 | 加拿大 BC 省温哥华 - 03.29.19-03.30.19**

Callum Styan：Grafana Loki —— 面向事故调查的日志聚合。深入了解 Grafana Labs 最新的开源日志聚合项目 Loki，并学习如何用 Grafana 新的 Explore UI 更好地排查问题。

**KubeCon + CloudNativeCon Europe 2019 | 西班牙巴塞罗那 - 05.20.19-05.23.19**

- 5 月 21 日 —— Tom Wilkie，Intro: Cortex
- 5 月 22 日 —— Tom Wilkie，Deep Dive: Cortex
- 5 月 23 日 —— Tom Wilkie，Grafana Loki：像 Prometheus，但为日志而生
- 5 月 23 日 —— David Kaltschmidt，为睡眠不足的 oncall 准备万无一失的 Kubernetes dashboard

Cortex 为 [Prometheus](https://grafana.com/oss/prometheus/) 指标提供水平可扩展、高可用、多租户的长期存储，以及一个水平可扩展、兼容 Prometheus 的查询 API。Cortex 让用户可以部署一套集中式的、全局聚合的视图，看到所有 Prometheus 实例的数据，并无限期存储。在这场演讲里我们会讨论这种完全解耦、面向微服务的 Cortex 架构的好处以及如何部署它，也会讨论在大规模下运维 Cortex 的一些挑战，以及 Cortex 的未来。Cortex 是一个 CNCF sandbox 项目。

Loki 是一个受 Prometheus 启发、水平可扩展、高可用的日志聚合系统。它的设计目标是成本可控、易于运维，因为它不索引日志内容，而是为每条日志流索引标签。

Loki 最初瞄准 Kubernetes 日志，用 Prometheus 的服务发现来为日志流收集标签。因此，Loki 让你能在指标与日志之间轻松切换，简化事故响应流程——这个工作流我们已经内建进最新版本的 Grafana。在这场演讲里我们会讨论 Loki 背后的动机、它的设计与架构，以及未来走向。它在 KubeCon 西雅图站发布之后时间还不长，但到目前为止社区反响极其热烈：GitHub star 超过 4.5k，并在 Hacker News 头条位置停留了超过 12 小时。

跑在 Kubernetes 上的软件会以各种方式失败，但这些方式出奇地有规律可循。在这场中级难度的演讲中，David Kaltschmidt 展示如何用特定方式组织 dashboard，从而在你半夜被叫起来时成为有用的指引。降低认知负担能让 oncall 更有效。当 dashboard 在服务层和资源层都按层级组织起来时，排障就变成一种分而治之的练习：oncall 可以快速排除整片问题区域，聚焦到真正的问题上；到那一步应该已经定位到某个服务或实例，可以展开更细的调试。

**Monitorama PDX 2019 | 美国俄勒冈州波特兰 - 06.03.19-06.05.19**

Tom Wilkie：Grafana Loki —— 受 Prometheus 启发的开源日志系统。想象一下，如果你有 Prometheus，但它是用来处理日志文件的。这场演讲里我们会讨论 Grafana Loki，也就是我们为此做的尝试。

**我们在招人**

在世界任何地方解决真实世界的问题、构建下一代开源工具，乐在其中。看看我们职业页面上所有在招职位。

**本周推文**

我们每周翻一遍 Twitter，找一个有趣或好看的 dashboard / 监控相关推文展示出来！#monitoringLove

> 我们能在办公室里展示 #grafana dashboard。图上是几个平均 KPI。dashboard 会时不时切换。团队里每个人都能看到发生了什么。#developers 🙌🎉 这个小东西是个 #angular 应用。😉 pic.twitter.com/kwkrAFXocj
> —— вנöяи (@BrocksiNet) 2019 年 3 月 18 日

太棒了！把 dashboard 挂起来让全团队都看到对所有人都有好处，也有助于让指标民主化。

#### 我们做得怎么样？

我们一直想让 TimeShift 更好。如果你有反馈，请告诉我们！发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_82&pg=timeshiftgrafanabuzz-1w-issue-82&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_82&pg=timeshiftgrafanabuzz-1w-issue-82&plcmt=in-text)。

> 💡 **译注**：为什么本期反复强调 Loki「不索引日志内容、只索引标签」？这是它与 Elasticsearch 路线最根本的分歧，也决定了成本结构。Elasticsearch 为每条日志建倒排索引，所以你能对任意字段做全文检索，代价是索引体积往往与原始日志同量级甚至更大，写入还要分词、合并段。Loki 只把标签（来自 Prometheus 服务发现的 `job`、`namespace`、`pod` 等）建成索引，日志内容原样压进对象存储；查询时先用标签在索引里圈出「哪几个流、哪段时间」，再去暴力扫那一段的压缩块。换来的结果是存储成本大幅下降、运维简单（无索引分片生命周期），代价是「按内容搜关键词」这类查询会随扫描量线性变慢——所以 Loki 的用法是「先靠标签把范围缩小到可接受，再 grep」。

## 总结

- 补丁版本同样值得记录：v6.0.2 的六个修复里，AlertList 链接 404 与 `root_url` 下的返回按钮 URL 错误都是部署在反代后面才会暴露的问题，属于升级时值得重点验证的项。
- 插件生态的分化在这一期已经显现：Flowcharting、Statusmap、TrackMap 这类面板不再只画时序曲线，而是在 Grafana 里承载拓扑与状态——这意味着 Grafana 的定位正在从「指标看板」外扩。
- Loki 的「只索引标签、不索引内容」是成本与查询能力之间的明确取舍，理解这一点才能判断什么查询该用 LogQL 的标签过滤先缩小范围。
- KubeCon EU 2019 上三场与 Cortex/Loki 相关的演讲，加上一场讲 dashboard 分层设计的演讲，说明当时的布道重点已经从「能不能监控」转向「大规模下怎么组织」。
- 周报里的活动日期（3 月 26 日 webinar、3 月 29–30 日 DevOps Days Vancouver、5 月 20–23 日 KubeCon EU）均已过期，读作历史时间线即可。
