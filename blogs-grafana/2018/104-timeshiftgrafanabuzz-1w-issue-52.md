# timeShift（GrafanaBuzz，周报）第 52 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 52
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-52/
> 发布日期：2018-07-14

---

## 核心要点

- Grafana **5.2.1** 发布：Elasticsearch 告警正式落地，新增 Discord 告警通知渠道，并为大量平台提供 ARM 原生构建；Docker 镜像开始支持 docker secrets。
- 博客圈精选六篇，主线几乎全在「Grafana + Prometheus 之外的下游存储」：PostgreSQL + TimescaleDB、AWS Fargate + Aurora，以及用 nio platform 接 OpenWeatherMap 做天气可视化。
- 世界最快互联网（1.6 Tbps，瑞典 LAN party）这条视频的监控栈就是 Prometheus + Grafana，是本期最直白的「规模背书」。
- 活动清单三场：TimeSeries Boston（7/17）、PromCon 2018 慕尼黑（8/9–10）、2018 Sensu Summit（8/22–23），另有 CloudNative London（9/26–28）。
- 本期没有功能评测或性能数据，全部是发布公告与社区链接，价值在于看 2018 年年中 Grafana 生态的关注点分布。

## 导读

这是 timeShift 周报第 52 期，短假之后回归的一期。内容分四块：5.2.1 的发布要点、六条社区文章、招聘、以及三场会议的活动信息。它回答不了任何技术难题，但能看到一条清晰的线索——2018 年 7 月，Grafana 社区真正在讨论的是「指标存哪儿」（TimescaleDB、Aurora）、「告警发到哪儿」（Elasticsearch、Discord）、「跑在什么硬件上」（ARM 原生构建）。读完你能快速判断 5.2.1 里哪些特性与你相关，以及当时 Prometheus 周边生态的版图。

---

### 欢迎回到 TimeShift

短暂休假之后回来真好。本周我们有关于世界最快互联网的文章（顺便向 Prometheus 和 Grafana 致意）、实时与历史天气数据的可视化、如何让团队更自治，以及 Grafana + Prometheus + Postgres + TimescaleDB。祝你度过一个快乐安全的 13 号星期五——下周见！

有想在后续 TimeShift 里推荐的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版本：Grafana 5.2.1

**新特性**

- Elasticsearch 告警终于来了！
- ARM 原生构建——Grafana 现在为更多平台提供 ARM 原生构建！
- 改进 Docker 镜像，支持 docker secrets
- 安全——让你的 Grafana 实例更安全
- Prometheus——对齐（alignment）方面的增强
- InfluxDB——支持一个新函数
- 告警——新增 Discord 类型的告警通知渠道
- Dashboard 与面板——保存与导入方面的增强

查看 Grafana v5.2.1 的全部新内容。

**立即下载 Grafana 5.2.1**

#### 博客圈精选

[**用 Grafana 给 Ballerina 做一次改造**](https://grafana.com/blog/2018/07/12/guest-blog-post-ballerina-makeover-with-grafana/?utm_source=blog&utm_campaign=timeshift_52&pg=timeshiftgrafanabuzz-1w-issue-52&plcmt=in-text)：在这篇客座文章中，云原生编程语言 Ballerina 的团队演示了如何用 Grafana 轻松可视化 Ballerina 服务的指标，并一步步带你完成各组件的安装与配置。

[**Grafana 如何让我们的团队对自己的数据更自治**](https://www.linkedin.com/pulse/how-grafana-gives-our-teams-more-autonomy-data-vitor-godoy-pagan/)：俗话说，「授人以鱼不如授人以渔」，Vitor 展示了在 Intuit 内部，使用 Grafana 如何让各个团队有能力亲自动手探索自己的数据，并给出了在你的组织里启动这件事的分步指南。

[**世界最快互联网——每秒 1.6 Tb**](https://www.youtube.com/watch?v=WXt2gD4fS_k)：深入看看世界最快的互联网连接，它支撑了最近在瑞典举办的一场 LAN party（由 Prometheus 和 Grafana 监控）！

[**用 Grafana 可视化你的数据**](https://niolabs.com/blog/visualize-your-data-with-grafana)：学习如何用 nio platform、Elasticsearch 和 OpenWeatherMap API，在 Grafana dashboard 里可视化实时与历史天气数据。非常酷的东西。

[**为监控统一 SQL 与 NoSQL：为什么 PostgreSQL 是 Prometheus 的终极数据存储**](https://blog.timescale.com/sql-nosql-data-storage-for-prometheus-devops-monitoring-postgresql-timescaledb-time-series-3cde27fd1e07)：这篇文章演示了如何用 Prometheus、PostgreSQL + TimescaleDB 与 Grafana 来存储、分析并可视化指标。如果你不熟悉 TimescaleDB，他们在上一次 GrafanaCon 上讲过——可以看[Erik 的演讲](https://www.youtube.com/watch?v=OQ9dXf6lBjU)。

[**Grafana 脚本化 dashboard 引入分页**](https://www.neteye-blog.com/2018/07/introducing-pagination-for-grafana-scripted-dashboards/)：Würth Phoenix 的 NetEye 4 新版本利用了 Grafana 的脚本化 dashboard，但加了一些新功能。有时单个 dashboard 上放太多面板会导致加载变慢，Würth Phoenix 在他们的默认分析 dashboard 里引入了分页概念，并展示了他们是怎么做的。

[**运行在 AWS Fargate 与 RDS Aurora 上的高可用 Grafana**](https://medium.com/247sports-engineering/highly-available-grafana-running-on-aws-fargate-and-rds-aurora-2bbea9d41b50)：搭一套负载均衡、由 Amazon Aurora 支撑的完整可用 Grafana。

> 💡 **译注**：为什么 5.2.1 里「Prometheus 对齐增强」和「Elasticsearch 告警」值得并排看？前者处理的是 Prometheus 的**查询步进对齐（step alignment）**问题：Grafana 按 dashboard 时间范围算出一个 step 去查 `query_range`，如果这个 step 与 Prometheus 内部的时间戳网格错位，同一段数据在不同缩放级别下会「抖动」甚至丢点；修正对齐后才谈得上可信的图。后者则是把告警从 Graphite/Prometheus 这类内置数据源扩展到日志系统——用 Elasticsearch 的查询结果触发告警，意味着「日志也能当指标用」。两者叠加，反映的是 Grafana 从「画图工具」向「查询与告警平台」移动的早期迹象。

#### 我们在招人！

我们正在纽约 / 斯德哥尔摩以及远程岗位招聘有热情、有才华的工程师！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**TimeSeries Boston | 马萨诸塞州波士顿 - 2018 年 7 月 17 日**

Jacob Lisi：*Kubernetes 长什么样？用 Grafana 做性能监控与可视化* —— 监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标最该放进 dashboard、最该拿来告警？Jacob 会讲如何用 Grafana Kubernetes 插件和 PromQL 最有效地监控与可视化你的 Kubernetes 集群。讨论的话题包括：(1) 监控 Kubernetes 时该采什么、怎么采；(2) 如何把 Kubernetes 当作数据源，让你的 Grafana dashboard 更上一层；(3) 管理多集群时该怎么办。这些话题都会展开，帮大家把 Kubernetes 监控做到位。

**PromCon 2018 | 德国慕尼黑 - 2018 年 8 月 9–10 日**

Tom Wilkie：*Prometheus Monitoring Mixins：用 Jsonnet 打包 Dashboard、告警与 Exporter* —— Prometheus 提供了强大的开源监控与告警能力，但随之而来的是更高的自由度，使得预配置的监控「包」很难做。同时，一种共识正在形成：某个软件包的开发者，最适合来运维这套软件，至少是最适合构建基础监控配置的人。

在这个演讲里，我们介绍一种用 Jsonnet（Google 推出的一门配置语言）来打包和部署「Monitoring Mixins」的技术——Mixins 是 dashboard、告警定义与 exporter 的可扩展、可定制的组合。这项技术让开源项目的开发者可以在发布代码的同时发布最佳实践监控配置，也让用户可以消费、定制并保持更新。我们会给出 Kubernetes 以及 Consul、Vault、Cassandra 等服务的 Mixin 示例。

David Kaltschmidt：*在 Grafana 里探索你的 Prometheus 数据* —— Grafana 是 Prometheus 事实上的 dashboard 方案。现在想象你收到了一条告警寻呼。Grafana 往往是你事件响应的起点：你看一个时间序列面板，形成一个假设，然后想继续深挖。我们构建了一个全新的区域来满足这件事——让你在不破坏 dashboard 的前提下快速迭代 Prometheus 查询。我会演示新的 Explore UI，以及它如何融入你排障与数据探索的工作流。

我们也是 PromCon 2018 晚宴社交活动与 diversity scholarship 的骄傲赞助方。希望能见到你！

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们很自豪赞助今年的 Sensu Summit！来波特兰过夏天，向监控领域最敏锐的运维工程师们学一手！

**CloudNative London 2018 | 英国伦敦 - 2018 年 9 月 26–28 日**

Tom Wilkie：*用 Prometheus 监控 Kubernetes* —— 在这个演讲里，Tom 会梳理一套能跑起来的 Prometheus-on-Kubernetes 监控系统的所有活动部件，包括 kube-state-metrics、node-exporter、cAdvisor 与 Grafana。你会了解到搭起这套环境的几种方法：手工方式、使用 CoreOS 的 Prometheus Operator，或者使用 Prometheus Ksonnet Mixin。

Tom 还会分享一些把 Prometheus 监控榨出最大价值的小技巧，包括常见的坑以及你应该针对什么做告警。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_52&pg=timeshiftgrafanabuzz-1w-issue-52&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_52&pg=timeshiftgrafanabuzz-1w-issue-52&plcmt=in-text)。

## 总结

- 5.2.1 是典型的「小版本、大覆盖」：Elasticsearch 告警与 Discord 通知扩的是告警边界，ARM 原生构建扩的是部署硬件，docker secrets 扩的是容器安全，三者面向完全不同的团队，升级前按需核对即可。
- 「Prometheus 对齐增强」这类修复不新增功能，却直接影响图形可信度：step 与时间戳网格错位会让同一份数据在不同缩放级别下看起来不一样，做容量规划前值得先确认版本。
- 博客圈的六篇里有两篇讲的是「把指标存进关系库」（TimescaleDB、Aurora），这说明 2018 年中 Prometheus 自带的本地 TSDB 在长期留存与高可用上仍是明显短板，社区在向 SQL 生态借力。
- 活动部分的演讲主题（Prometheus Operator、Ksonnet Mixin、Jsonnet 打包）集中指向一个问题——「监控配置怎么复用」，这正是两三年后 Grafana 用 provisioning 与 mixin 体系去回答的问题。
- 本期不含任何可验证的技术数据，读它主要是补时间线：想了解 5.2.x 的实际行为，应去对应的 release notes 与 PR，而不是周报里的摘要。

