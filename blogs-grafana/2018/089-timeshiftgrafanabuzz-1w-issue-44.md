# timeShift（GrafanaBuzz，周报）第 44 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 44
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-44/
> 发布日期：2018-05-12

---

## 核心要点

- **Grafana 5.1.2** 发布，两个改动：修复 MySQL 迁移问题（#11862）、为合规 GDPR 给 Google Analytics 打开 `anonymizeIP`（#11656）。
- KubeCon + CloudNativeCon Europe 2018 的视频已上线，本期直接给出 Grafana Labs 成员三场演讲的 YouTube 链接。
- GDPR 那一条是产品侧的典型动作：默认把用户 IP 匿名化，而不是留个开关等客户自己配。
- 博客圈收录 Icinga2 通用 service graph、CentOS 7 上的 Grafana + Telegraf 监控栈等 5 篇实操文章。
- 招聘信息新增斯德哥尔摩办公室的**两个岗位**。

## 导读

这是 timeShift 的第 44 期，是一次典型的「补丁版本 + 视频资源」周报。版本部分只有两条改动，但两条都很典型：一条是数据库迁移 bug（升级路径上的坑），一条是 GDPR 合规（2018 年 5 月 25 日 GDPR 生效前的最后窗口）。它回答的问题是：5.1.x 这个补丁线在修什么、以及没去成 KubeCon 的人该看哪三场演讲。真正有长期价值的是那三场 TSDB 与 Mixins 的视频——它们是上一期设计文档的现场版，带 live demo。另外 MySQL 迁移这条值得单独留意：数据库 schema 迁移出错往往发生在从 4.x 一路升上来的老实例上，而不是新装的。读完你能确定 5.1.2 是否必须升，也知道该补哪几场演讲。

---

### 欢迎回到 TimeShift

[Grafana v5.1.2](https://grafana.com/grafana/download?utm_source=blog&utm_campaign=timeshift_44&pg=timeshiftgrafanabuzz-1w-issue-44&plcmt=in-text) 已可用，包含一个针对 MySQL 的重要 bug 修复，以及一项 GDPR 合规更新。详见下文与完整 release notes。

另外，KubeCon + CloudNativeCon Europe 2018 的视频已经上线，其中包括 Grafana Labs 团队成员的演讲！见下面的链接。

如果你希望自己的文章在本周综述里被推荐，欢迎发邮件到 [hello@grafana.com](mailto:hello@grafana.com)。

#### 最新版本：Grafana 5.1.2

如果你还没升到 v5.1.x，先看看新特性概览。

本次发布的更新：

- **Database**：修复 MySQL 迁移问题 #11862
- **Google Analytics**：为 GDPR 启用 Google Analytics 的 `anonymizeIP` 设置 #11656

**立即下载 Grafana 5.1.2**

> 💡 **译注**：为什么「MySQL 迁移问题」值得单独发一个补丁版本？因为 Grafana 把 dashboard、用户、组织、API key 等元数据都存在自己的 SQL 库里，启动时会跑 schema migration 把表结构升到当前版本。这条路径平时无人注意，但一旦迁移语句在 MySQL 上失败，Grafana 会卡在启动阶段反复重试——表现是「升级后 Web 界面打不开、日志里全是 migration」。而迁移只在跨多个版本升级（比如 4.x 直升 5.1）时才走到那些老分支，新装实例完全不会触发，所以问题往往只在存量用户那里暴露。同理，`anonymizeIP` 默认打开也说明合规改动的正确做法是「默认最严格」，而不是加一个默认关闭的开关等用户自己发现。

#### 博客圈精选

[**[视频] Prometheus Monitoring Mixins：用 Jsonnet 把 Dashboard、告警与 Exporter 打包在一起**](https://www.youtube.com/watch?v=b7-DtFfsL6E)：上周我们分享了 Tom Wilkie 和 Frederic Branczyk 一直在推进的[设计文档](https://docs.google.com/document/d/1A9xvzwqnFVSOZ5fD3blKODXfsat5fg6ZhnKu9LK3lB4/edit#heading=h.gt9r2h2gklj3)，用来解决「预先配好的监控配置很难做」的问题。在这个视频里，你可以看 Tom 最近在 KubeCon 的演讲，讲得更细，还带 live demo。

[**[视频] Lightning Talk - TSDB: The Engine behind Prometheus**](https://www.youtube.com/watch?v=_529xDFDzI0)：Prometheus 维护者、Grafana Labs 团队的新成员 Goutham Veeramachaneni，在 KubeCon + CloudNativeCon Europe 2018 的闪电演讲里聊了 TSDB——驱动 Prometheus 的引擎。你也可以[下载幻灯片](https://schd.ws/hosted_files/kccnceu18/6c/TSDB_%20The%20engine%20behind%20Prometheus%202.0.pdf)。

[**[视频] TSDB: The Past, Present and the Future**](https://www.youtube.com/watch?v=0UvKEHFNu4Q)：作为 TSDB 闪电演讲的续篇，Goutham 更深入地讲了 TSDB，用他的话说，「带你走一遍这段历程：benchmark、新特性、骇人的 bug 和登月级的想法」。

[**如何用 InfluxDB 在 Grafana 里搭一个通用的 Icinga2 service graph**](https://www.claudiokuenzler.com/blog/776/how-to-icinga2-dynamic-generic-service-graph-grafana-influxdb#.WvXpp9MvzUI)：学习如何为多台主机、各不相同的检查项创建动态且可复用的 dashboard。文中覆盖了查询与 template variables，用来搭一个通用、灵活的 dashboard。

[**用 Grafana 和 Telegraf 监控 Linux 系统**](https://computingforgeeks.com/monitor-linux-system-with-grafana-and-telegraf/)：一篇快速教程，讲如何在 CentOS 7 上安装与配置一套监控栈。

#### 我们正在招人！

我们最近宣布了斯德哥尔摩办公室的**两个新岗位**！你对开源软件有热情吗？你喜欢攻克复杂挑战来构建未来吗？看看我们所有的开放职位，今天就投简历！

查看开放职位

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Innovate Everywhere: Choosing the Right Tools when Building your SRE Toolchain | Webinar - 2018 年 5 月 16 日与 5 月 30 日 13:00 EDT**

Leonard Gram —— 一起看看 SRE 团队可以搭起哪些关键工具，来驱动创新与可用性的文化。

听众可以了解到：

- 行业对服务可靠性与可用性的预期
- 如何为组织里每个人创建简单、轻量的系统表达
- VictorOps、Grafana 和 InfluxData 如何协同，构成一套 engagement system（参与体系）

这个主题我们会做两场 webinar，请按自己的时间安排任选一场报名：**报名 5 月 16 日场次** / **报名 5 月 30 日场次**。

**Monitorama 2018 PDX | 俄勒冈州波特兰 - 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**TimeSeries Boston | 2018 年 7 月 17 日**

Jacob Lisi：*Kubernetes 长什么样？用 Grafana 做性能监控与可视化* —— 监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标才最该放进 dashboard、最该用来告警？Jacob 会讲如何用 Grafana Kubernetes 插件和 PromQL 最有效地监控与可视化你的 Kubernetes 集群。讨论的话题包括：(1) 监控 Kubernetes 时该采什么、怎么采；(2) 如何把 Kubernetes 当数据源，让你的 Grafana dashboard 上一个台阶；(3) 管理多个集群时该怎么办。这些话题都会讲到，帮大家把 Kubernetes 监控做到最好。

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们是今年 Sensu Summit 的自豪赞助商！夏天来波特兰玩，顺便从监控领域最锐利的运维工程师那里学到一大堆东西！

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 有时候用 @grafana 会得到意想不到的图形，像赛博朋克冲浪一样…… C'est beau ! #Grafana #Art #DataViz #CyberPunk — Alexandre Bm - あ! (@AleKKhan) 2018 年 5 月 9 日

> [图片] — Mattttt (@Atlantically) 2018 年 5 月 9 日

#### 感谢阅读

你希望在这里看到什么？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_44&pg=timeshiftgrafanabuzz-1w-issue-44&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_44&pg=timeshiftgrafanabuzz-1w-issue-44&plcmt=in-text)。

## 总结

- 5.1.2 是典型的「止血补丁」：两个改动都不是新功能，而是升级路径与合规风险，这类版本优先级高于功能版本。
- 数据库迁移类故障只在存量实例跨多版本升级时出现，新装环境永远复现不了；遇到升级后起不来看日志里的 migration 报错，比翻 changelog 更快。
- GDPR 的处理方式——把 `anonymizeIP` 默认打开——说明合规项应当默认安全，不要指望用户自己配置。
- 三场 KubeCon 视频是本期的实质内容：Mixins 讲配置复用，TSDB 两场讲 Prometheus 2.0 的性能来源，后者是理解「为什么存储引擎决定监控系统上限」的最短路径。
- 会议与 webinar 的日期、岗位信息都只在该时间窗内有效，引用时不要当作长期事实。
