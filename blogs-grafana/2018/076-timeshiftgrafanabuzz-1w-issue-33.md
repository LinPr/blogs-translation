# timeShift(GrafanaBuzz, 1w) 第 33 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 33
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-33/
> 发布日期：2018-02-10

---

## 核心要点

- **Grafana 5.0 beta 发布**，是项目启动以来最大的一次版本更新：teams、dashboard folders、permissions 三项组织能力首次进入 Grafana。
- 这次发布的着力点不只有大功能，还包括清理图标、重新审视默认图表调色板（graph color palette）、重做 light theme 这类细节。
- 作者建议使用 light theme 的用户专门试一下 5.0 beta，并通过社区站点反馈——因为主题重做正是最依赖真实用户反馈的部分。
- 本周团队在多个会议与 meetup 上讲 Grafana / 监控 / 可观测性；Torkel 在 FOSDEM 的 Monitoring and Cloud dev room 做了演讲。
- 因为临近 5.0 发布，团队本周没有时间评审新插件，插件更新会在之后集中补上。
- 社区侧值得一提的用法：FOSDEM 主办方用 Grafana 做了公开 dashboard，甚至用它追踪 T 恤库存。

## 导读

这一期是 Grafana 5.0 beta 发布周的记录：主线只有一条——从「画图工具」迈向「多人共用的监控平台」。teams、folders、permissions 这三样东西凑在一起，解决的正是「一个 Grafana 实例被多个团队共用」时的边界问题；而图标、调色板、light theme 这些细节被写进发布说明，说明这次版本是整体重做而非功能堆叠。博客圈部分则展示了 2018 年初 Grafana 的典型用法：办会追踪库存、做 ChatOps 查询界面、给网络骨干画天气图。读完你会知道 5.0 到底改了什么、为什么「light theme 用户请试用」是一句认真的请求。

---

## 欢迎阅读 TimeShift

本周的大新闻当然是 **Grafana 5.0 beta 发布**。这是 Grafana 项目启动以来规模最大的一次发布，我们非常期待听到社区的反馈。其中比较大的特性包括 teams、dashboard folders 和 permissions，但我们也尽量照顾到了一些小地方——比如清理图标、重新审视默认的图表调色板、重做 light theme。

如果你在用 light theme，请务必试一下 5.0 beta，并到我们的社区站点告诉我们你的看法。看下面这段视频，可以了解 v5 的部分新特性。

这一版新增的组织能力可以摊成一条自上而下的授权链：

![5.0 把「谁能看、谁能改」拆成四层：用户被编进 team，权限作为独立对象挂在 folder 与 dashboard 上，folder 作为 dashboard 的归属容器让权限可以整体授予；权限的最小单位因此从整个实例下移到一块 dashboard。](/images/posts/grafana/076-timeshiftgrafanabuzz-1w-issue-33/01-team-folder-permission.svg)

除了这个重量级 beta，本周我们还在参加一系列会议和 meetup，聊 Grafana、监控和可观测性。本期 TimeShift 就覆盖了其中一些活动，以及网络上一些有意思的 Grafana 相关文章。因为发布在即，我们这周还没来得及评审插件，所以请期待不久后的一次插件大更新。请享用！

> FOSDEM 上，Torkel 在 Monitoring and Cloud dev room 演讲

## 最新 Beta 版本

Grafana 5.0 beta 已可下载。

查看完整 release notes，了解本次的功能与修复。

**立即下载 Grafana v5 Beta**

## 来自博客圈

[**FOSDEM Dashboards**](https://dashboard.fosdem.org/dashboard/db/swag?orgId=1&from=1517639447075&to=1517684364182)：FOSDEM 的主办方用 Grafana 追踪了这场会议的许多指标，并把 dashboard 公开出来，可以尽情探索这些数据。他们用 Grafana 最巧妙的方式之一，是追踪 T 恤库存。这绝对给了我们一些 GrafanaCon 的灵感 ;)

[**Swetugg**](https://docs.google.com/presentation/d/1p36PK9tGgyZAXkzZK-Vc_kRxfGcWxtF5MEjCrc1AwC8/edit#slide=id.p)：Swetugg 是在斯德哥尔摩举办的 .NET 会议。今年我们自己的 Daniel Lee 登台讲了监控以及它为什么重要、Grafana 入门、Azure Monitor Data Source Plugin，以及如何在 .NET Core 里为 Grafana 构建自定义集成。可以看他的 slides，有问题欢迎来问。

[**用 Kafka、Grafana、Prometheus 和 Slack 做简单的 ChatOps**](https://hackernoon.com/simple-chatops-with-kafka-grafana-prometheus-and-slack-764ece59e707)：这份教程描述了一种构建简单 ChatOps bot 的思路——用 Slack 和 Grafana 查询系统状态。目标是在你离开工位、但还能连上网（比如手机）的时候，通过对话式界面确认系统状态。

[**Aerogear Metrics Demo**](https://www.youtube.com/watch?v=xWFWUcuZPaQ)：Red Hat Mobile 的 Aerogear 团队 Dara 录了一段视频，讲 Aerogear Metrics Service 的两个组成部分——[Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-33&plcmt=in-text) 和 Grafana，然后演示了功能。

[**Network Infrastructure Weathermap**](http://www.blog.labouardy.com/network-infrastructure-weathermap/)：这篇文章带你走一遍如何做一个「网络基础设施天气图」，只用开源工具就能拿到网络骨干的高层概览。

[**把 Elasticsearch 与 Logstash 和 NetApp Harvest、Grafana 集成：第 4 部分**](https://storagedevops.blogspot.com/2018/02/integrating-elasticsearch-and-logstash.html)：这是系列的第 4 篇，James 讲如何在 Grafana 里配置 Elasticsearch 数据源。他的步骤同时覆盖 v4.X 和新的 v5 beta。

[**自动为 Google 文档数据作图**](https://github.com/lovelaced/graphing_fun)：有时候我们的数据并不在最好用的格式里，或者在某些非 devops 场景下，我们只是把它随手记在某处。这篇文章尝试从 Google Sheets 取数据并在 Grafana 里可视化。

## GrafanaCon 与 Grafana v5.0 发布

门票卖得很快，但还剩下最后几张。来阿姆斯特丹参加 Grafana v5.0 发布，以及为期两天、围绕 Grafana 与开源监控生态的演讲。我们已经排定了来自 Google、Bloomberg、CERN、Tinder、eBay 等公司的议题！每张门票包含：

- 30+ 位讲者，覆盖 Graphite、Prometheus、InfluxDB、Kubernetes、IoT 等
- 两天的早餐、午餐与茶点
- 会后派对（含晚餐与酒水）
- 会后派对之后 Grafana 5 发布派对的入场资格
- 一辈子的朋友！

**立即购票**

感谢我们的赞助商让这场会议成为可能！

## 即将举行的活动

在写代码的间隙，我们喜欢在各类会议和 meetup 上演讲、赞助和出席。我们也乐于介绍世界各地其他 Grafana 相关的活动。如果你正在办这样的活动，告诉我们，我们会列在这里。

**InfluxDays NYC | 纽约，2018 年 2 月 13 日**

Jacob Lisi —— Kubernetes 长什么样？用 Grafana 做性能监控与可视化

监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标最值得放进 dashboard 并用于告警？Jacob 会讲如何借助 Grafana Kubernetes 插件与 PromQL，最高效地监控并可视化你的 Kubernetes 集群。

**立即注册**

**OpenNMS —— "Grafana" 入门 | Webinar，2018 年 2 月 21 日**

IT 监控能在硬件损坏或性能瓶颈对业务流程造成实质损害之前，提前发现企业网络中的这些问题。强大的开源软件 OpenNMS 可以监控网络（包括所有联网设备），并记录各类数据以供分析与规划。在 2018 年 2 月 21 日的下一场 OpenNMS webinar 上，我们会介绍 "Grafana"——一个基于 Web、用来从各种数据源创建并展示 dashboard 的工具，它和 OpenNMS 可以完美结合。

**立即注册**

**NYC Metrics and Monitoring | 纽约，2018 年 2 月 22 日**

The Modern, Open Source Metrics Stack, told in 4 Acts —— 指标领域一直在演进。团队总在评估新技术、扩展现有技术，并寻找让它们协同工作的最佳方式。

今晚会有 4 场（也许 5 场）闪电演讲，聚焦这些挑战、大家用过和正在用以及感兴趣的技术。演讲节奏很快，之后会留充足时间讨论。

**立即注册**

### 本周推文

我们每周都会翻 Twitter，找一块有意思／好看的 dashboard 展示出来！#monitoringLove

> Ant Farm #devops #timeseriesdata #grafana pic.twitter.com/Q3MW8BWm01
> —— Time Series Art (@TimeSeriesArt) 2018 年 2 月 9 日

@TimeSeriesArt 一直在拿 Grafana 的图再加上一些新元素来讲故事。很有意思的 Twitter 账号，值得一看。继续保持！

### Grafana Labs 正在招聘！

我们热爱开源软件，也乐于迎战复杂挑战去构建未来。我们的代码从世界各地发出，并且热爱与社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

查看我们的开放职位

## 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？希望在这里看到其他类型的内容吗？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_33&pg=timeshiftgrafanabuzz-1w-issue-33&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_33&pg=timeshiftgrafanabuzz-1w-issue-33&plcmt=in-text)。

> 💡 **译注**：这一期值钱的地方在于 teams / folders / permissions 三件套同时出现，这是 Grafana 从「一个人用的 dashboard 工具」变成「组织级平台」的分水岭。在此之前，所有 dashboard 平铺在一个列表里，任何登录用户都能改任何一块面板，一个团队误删另一个团队的 dashboard 只能靠备份恢复。5.0 引入的模型是：dashboard 属于 folder，folder 和 dashboard 都可以挂 permission，用户可以被编进 team 再整体授权——也就是说，权限的最小单位从「整个实例」变成了「一块 dashboard」。这也解释了为什么同一版里 dashboard folders 和 dashboard provisioning（用配置文件声明 dashboard）会一起出现：一旦 dashboard 有了归属和权限，它就必须能被版本化和自动化地创建出来，否则多环境部署时又得靠人手点。

## 总结

- Grafana 5.0 beta 是项目史上最大的一次发布，核心是 teams、dashboard folders、permissions 这三项组织能力。
- 细节同样被认真对待：图标、默认调色板、light theme 都做了重做，light theme 用户被明确邀请试用并反馈。
- 因为发布临近，本期没有插件评审，插件更新会延后集中发布。
- 社区用法已超出「看指标」：FOSDEM 用 Grafana 管 T 恤库存、用 ChatOps bot 查系统状态、给网络骨干画天气图。
- 5.0 的权限模型把授权粒度降到单块 dashboard，这直接引出后续的 dashboard provisioning 需求。
- GrafanaCon EU 门票已进入最后阶段，同期还有 InfluxDays、OpenNMS webinar、NYC Metrics and Monitoring 三场活动。
