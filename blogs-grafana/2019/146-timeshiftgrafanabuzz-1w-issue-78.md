# timeShift（GrafanaBuzz，周报）第 78 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 78
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-78/
> 发布日期：2019-02-02

---

## 核心要点

- **Grafana v6.0 Beta1** 发布，官方称这是 Grafana 历史上规模最大的更新之一，带来全新的 Explore 查询方式与对日志数据的原生支持。
- **Explore** 是本期最重要的新界面：左右对半切开，可以同时对比指标与日志，这是「关联排查」第一次进到 Grafana 核心工作流里。
- 新增 Google Hangouts Chat 告警通知 #11221、Elasticsearch bucket script 流水线聚合 #5968、InfluxDB 的 `tz` 时区子句 #10322，以及 public snapshot 删除能力 #14109。
- 告警通知渠道（alert notifiers）开始支持 provisioning #10487，意味着通知配置可以像 dashboard 一样纳入版本管理，不再只能手点。
- 距 GrafanaCon LA 只剩 3 周，Loki 作者 Tom Wilkie 的同一主题演讲同期出现在 FOSDEM（2 月 2–3 日）与 GrafanaCon（2 月 25–26 日）。

## 导读

这是 timeShift 周报第 78 期，也是这一批里信息密度最高的一期，因为 v6.0 Beta1 落地了。它回答的问题是「Grafana 的下一个大版本在往哪个方向走」，答案是两条：一是 Explore——把「临时查数据」从建 dashboard 里独立出来，并且必须能同时看指标和日志；二是日志——Grafana 不再只是指标可视化工具。对今天的读者来说更有意思的是回头看：这期出现的 Explore、日志支持、`tz` 子句，正好是后来 Loki + Grafana 组合的起点。读完你能明白 v6 为什么被称作分水岭，也能看清 2019 年初 Grafana 从「dashboard 工具」往「可观测性平台」转的那一步。

---

### 欢迎回到 TimeShift

Grafana v6.0 Beta1 本周发布，塞满了新功能！这是 Grafana 最大的一次更新之一，它引入了一种探索数据的新方式、对日志数据的支持，还包含大量其他改进。我们希望你去试试 v6.0 Beta1，并告诉我们你的想法。下面你能看到一部分亮点，完整更新请看 [Grafana v6 新特性文档](https://grafana.com/docs/guides/whats-new-in-v6-0/?utm_source=blog&utm_campaign=timeshift_78&pg=timeshiftgrafanabuzz-1w-issue-78&plcmt=in-text)。

另外，距离 GrafanaCon LA 只剩 3 周！记得去 [GrafanaCon LA](https://grafanacon.org) 官网看看最新加入的演讲。现在注册还来得及，拿下门票来加入我们！我们安排了一些非常有意思的演讲和动手 workshop，还有很多好玩的在等着。

知道我们漏掉的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新 Beta 版本：Grafana v6.0 Beta1

**新特性**

- **告警**：新增对 Google Hangouts Chat 通知的支持 #11221，感谢 @PatrickSchuster
- **Elasticsearch**：支持 bucket script 流水线聚合 #5968
- **Influxdb**：新增对时区（`tz`）子句的支持 #10322，感谢 @cykl
- **Snapshot**：支持删除 public snapshot #14109
- **Provisioning**：告警通知渠道（alert notifiers）支持 provisioning #10487，感谢 @pbakulev
- **Explore**：一种全新的临时指标查询与探索方式。可以把视图从中间对半切开，同时对比指标与日志，还有更多。详见[这里](https://grafana.com/docs/features/explore/?utm_source=blog&utm_campaign=timeshift_78&pg=timeshiftgrafanabuzz-1w-issue-78&plcmt=in-text)

完整变更列表请阅读 release notes，功能细节请看文档。

**立即下载 Grafana v6.0 Beta1**

> 💡 **译注**：为什么 Explore 值得被单独拎出来说？在 v6 之前，Grafana 的工作流是「先建 panel、选好数据源和查询、再刷新看结果」——它假设你已经知道要监控什么。但真实排障几乎总是从一句「刚才那个尖峰是什么」开始：你不知道该建什么图，只想临时敲一条查询看看。Explore 就是为这个场景加的入口，它不产出可保存的 panel，只产出一个临时的查询结果。而「左右对半切开对比指标与日志」更是关键：同一个时间轴上，左边是 PromQL 查出的响应时间尖峰，右边是 LogQL（或 Elasticsearch）查出的同一时段的错误日志，因果就不再需要靠肉眼跨工具拼。这条设计直接塑造了后来「Grafana + Loki + Tempo」的排查体验——三者能在同一个 Explore 里对齐，靠的就是 v6 这次把「多信号同屏」做成了核心界面，而不是插件。

#### 博客圈精选

[**Grafana Loki：像 Prometheus，但为日志而生**](https://speakerdeck.com/grafana/grafana-loki-like-prometheus-but-for-logs)：Loki 作者、Grafana Labs 产品 VP Tom Wilkie 最近在 Cloud Native Computing Paris Meetup 上做了一次演讲。如果你想现场听他的 Loki 演讲，他会在 2 月 2–3 日的比利时 FOSDEM 上讲类似内容，当然还有 2 月 25–26 日的 GrafanaCon LA。

[**用 Grafana 和 Prometheus 做自动化监控**](https://dzone.com/articles/fully-automated-app-monitoring)：Grafana 虽然有 dashboard provisioning，但在多环境之间保持 dashboard 同步仍然很难。Fabio 介绍了他如何用一个自己做的 Docker 镜像解决这个问题。

[**如何在 Grafana dashboard 上展示 Octopus Deploy 的部署历史**](https://www.tomaszgawlik.co.uk/post/grafana-octopus-deployment-history/)：Tomasz 讲了如何用 Grafana 里的 SQL 数据源，展示他用 Octopus Deploy 平台管理的部署数据。

[**用 Istio 服务网格多集群、Kiali 可观测性、Zipkin 追踪、Prometheus 事件与 Grafana 可视化，跨混合云监控微服务应用**](https://apicrazy.com/2019/01/23/monitoring-micro-service-applications-across-hybrid-clouds-using-istio-service-mesh-multi-clusters-kiali-observability-zipkin-tracing-prometheus-events-and-grafana-visualisations/)：标题基本说完了全部，但这篇文章讨论的是多云环境，以及如何尽量保住「集中式监控平台」带来的好处。

[**[视频] 世界上最快的互联网——每秒 1.6 太比特**](https://www.youtube.com/watch?v=WXt2gD4fS_k)：老片子，但很精彩——看看世界上最快的互联网连接以及他们是如何建起这张网络的。另外注意，大约 5:30 处能瞥见 Grafana 的身影。

> 门票有限，先到先得！
>
> 2019 年 2 月 25–26 日，来加州洛杉矶参加为期两天的演讲与深度 workshop，主题覆盖 Grafana 与开源监控生态。了解 Grafana 以及新的/即将推出的功能与项目（*咳咳* Grafana Loki *咳咳*），还有 Prometheus、Graphite、InfluxDB、Kubernetes 等更广阔的生态。
>
> 立即注册！
>
> 感谢我们的赞助商，让 GrafanaCon 得以举办！

#### Grafana 插件更新

如果你在 Grafana 里用插件，记得保持更新，才能拿到新功能和 bug 修复。自建 Grafana 用 `grafana-cli` 工具安装或更新，Hosted Grafana 一键更新。

**插件更新**

- **Kentik Connect Pro App** —— Kentik App 1.3.3 版于 2019 年 2 月 1 日发布，支持选择 US 与 EU 的 API endpoint，并包含若干 bug 修复。

#### Grafana Labs 正在招人

我们在寻找来自世界各个角落、有热情的人，在有趣且互相支持的环境里解决有意思的难题。加入我们！看看我们所有的开放职位。

**查看全部开放职位**

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 看看 $GENX 的实时 #blockchain 与市场统计吧，在 https://t.co/pPFPCxoLS7 上刷新后的 #genesisnetwork 信息图页面。以速度为出发点重建，用了 @InfluxDB、最新版 @grafana，以及来自 @coingecko 的统计。#crypto [pic.twitter.com/O76f8cOFR5](http://pic.twitter.com/O76f8cOFR5) —— Genesis Network - $GENX (@genx\_network) 2019 年 1 月 30 日
>
> 很好看的 dashboard——记得去试试 v6.0 beta1 里新的取色器，它能帮你在多个 dashboard 之间保持配色一致。

#### 我们做得怎么样？

我们一直想让 TimeShift 更好。如果你有反馈，请告诉我们！发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_78&pg=timeshiftgrafanabuzz-1w-issue-78&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_78&pg=timeshiftgrafanabuzz-1w-issue-78&plcmt=in-text)。

## 总结

- v6.0 Beta1 的分水岭意义在于 Explore：Grafana 第一次承认「排障时的临时查询」和「长期盯的 dashboard」是两种不同的工作，前者需要能随手敲查询、并且多信号同屏。这个界面后来成了 Loki/Tempo 体验的载体。
- 「支持日志数据」听起来只是一项能力，实际改变了产品的定位——从「指标可视化」变成「可观测性前端」。判据很简单：v6 之后，Grafana 的文档里开始同时出现 PromQL 与 LogQL，而不再只有指标查询。
- 告警通知渠道支持 provisioning 是被低估的一条。通知配置长期只能手点，导致「配置即雪花」；能纳入 Git 之后，告警链路才谈得上可复现、可审计。
- 别忘了 Beta 的含义：这些新能力在 Beta1 里接口未必定型（Explore 的 URL 参数、log 数据源的字段都可能变），尝鲜可以，别急着把生产告警和关键排障流程压上去。
- 社区侧的信号也一致：Fabio 那篇解决的是「多环境 dashboard 同步」，Octopus 那篇解决的是「部署事件和指标对齐」。两篇都在补同一类缺口——让 Grafana 里的图能解释「什么时候发生了什么变更」，这正是关联分析的核心需求。
