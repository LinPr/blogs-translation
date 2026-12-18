# timeShift（GrafanaBuzz，周报）第 46 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 46
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-46/
> 发布日期：2018-05-25

---

## 核心要点

- **Grafana 5.1.3** 发布，只修一个可见问题：Firefox 下拖动 Graph 面板滚动条时图例文字跟着位移（#11830）。
- 新增插件 **SingleStat Math Panel**，它是 Singlestat 面板的 fork，允许用 math.js 对查询结果做运算，典型用法是两条查询相除得出磁盘使用率。
- 已有插件集中更新：Prometheus Alertmanager 数据源可选择哪些 label 作为表格列，AJAX Panel 与 Discrete Panel 均修复了 5.1 的显示问题并补上快照/直链渲染支持。
- 本期是 GDPR 生效当周，周报开篇即提到新隐私政策；活动区列出 6 项日程，其中线上研讨会与旧金山场次都排在 5 月 30 日。

## 导读

这是 Grafana 周报 timeShift 的第 46 期，结构上是标准配置：一个补丁版本、一组社区文章、一批插件更新、一份活动日程。它回答的问题是「这一周 Grafana 生态发生了什么」，其中最有实感的两块是 5.1.3 那条单点修复和插件区的 math.js 能力——前者说明小版本也可能只为一个浏览器兼容问题而发，后者则揭示了 Grafana 面板「把计算下沉到渲染层」的一条路子。活动部分记录了 Pinterest 的 Pintrace 与 Slack 从 Ganglia 迁到 Graphite 再到 Prometheus 的演进，是两份难得的生产环境经验摘要。读完你能快速判断这次升级是否与自己相关，也能拿到几篇值得点开的实践文章。

---

### 欢迎回到 TimeShift

这一天终于来了：GDPR 正式生效！这些新政策旨在让企业对用户数据的收集方式与用途更透明。就我个人而言，我只是高兴地看到「我们已更新隐私政策」这类邮件对收件箱的连番轰炸总算接近尾声。

Grafana Labs 也不例外，我们建议你读一读我们的[隐私政策](https://grafana.com/terms?pg=timeshiftgrafanabuzz-1w-issue-46&plcmt=in-text)。

#### 最新稳定版本：Grafana 5.1.3

这个补丁版本修复了一个在 Firefox 中被报告过的滚动问题：在 Graph 面板里，每移动一次滚动条，图例文字就会跟着位移（#11830）。Grafana v5.1 的其他新内容见 release notes。

**立即下载 Grafana 5.1.3**

#### 博客圈精选

[**［视频］面向所有人的监控**](https://grafana.com/blog/2018/05/23/monitoring-for-everyone/?utm_source=blog&utm_campaign=timeshift_46&pg=timeshiftgrafanabuzz-1w-issue-46&plcmt=in-text)：Grafana 核心团队的 Carl Bergquist 最近在瑞典马尔默的大型开发者大会 Øredev 上做了分享。这场演讲覆盖监控与可观测性的基础，回答了三个问题：什么是监控？我能采集哪些类型的数据？为什么我要关心？

[**用 Prometheus 与 Grafana 监控 MySQL 和 MongoDB —— PMM**](https://computingforgeeks.com/monitoring-mysql-and-mongodb-with-prometheus-and-grafana-pmm/)：Josphat 的监控指南系列最新一篇讲如何在 Linux 上安装 Percona Monitoring and Management（PMM），用它采集并可视化 MySQL 与 MongoDB 的数据。该系列的其他主题还包括[用 Grafana 与 Telegraf 监控 Linux 系统](https://computingforgeeks.com/monitor-linux-system-with-grafana-and-telegraf/)和[用 Prometheus 与 Grafana 监控 Ceph 集群](https://computingforgeeks.com/monitoring-ceph-cluster-with-prometheus-and-grafana/)。

[**用 Grafana 可视化 GPS 追踪器**](https://www.thethingsnetwork.org/labs/story/gps-tracker)：Björn 想试着做一个自己的 LoRaWAN GPS 追踪器，并在 Grafana 里可视化自己的位置。这篇文章带你走完所需元件、组装步骤、数据的格式化与存储，最后是在 Grafana 的地图上把 GPS 位置画出来。

[**用树莓派上的 Grafana 记录身体数据**](https://www.spech.de/2018/05/koerpermasse-mit-grafana-auf-dem-raspberry-pi/)：Sabastian 有一台 FitPi（健身树莓派），用来追踪他的训练、体重、BMI 等数据。他决定升级之前的 dashboard，把 FitPi 这套监控栈接进 Grafana。这篇文章记录了他的整个过程。

[**用 Prometheus 与 Grafana 监控 ForgeRock Identity Platform 6.0**](https://xennial-bytes.blogspot.co.uk/2018/05/all-products-within-forgerock-identity.html)：客户身份管理公司 ForgeRock 发布了 ForgeRock Identity Platform 6.0，原生支持 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-46&plcmt=in-text) 与 Grafana。这篇文章详细讲解了新的 Overview dashboard。

[**Grafana —— 一款用于分析与监控的开源软件**](https://www.tecmint.com/install-grafana-analytics-in-centos-ubuntu-debian/)：Aaron 写了一篇 8 步教程，讲如何在 Linux 上安装 Grafana，从安装一路带到配置第一个数据源。

#### Grafana Labs 正在招人！

我们在纽约/斯德哥尔摩以及远程有四个开放职位，正在找工程师！你对开源软件有热情吗？你享受攻克复杂挑战、构建未来的过程吗？想和一群很棒的人一起工作吗？来做下一个加入我们团队的人。

查看我们的开放职位。

#### Grafana 插件

每周我们都会介绍 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-46&plcmt=in-text) 上新增和更新的插件。保持插件更新很重要，因为作者在不断提交 bug 修复和新特性。更新 Grafana 插件很简单——自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 一键更新即可。

**新插件**

- **SingleStat Math Panel** —— 这个新面板是 Singlestat 面板的 fork，允许你用 `math.js` 库对查询结果做运算。一个典型例子是：把两条查询的结果相除，得到磁盘空间已使用的百分比。

**插件更新**

- **Prometheus Alertmanager Data source** —— 这次更新的主要变化是让你可以挑选哪些 label 作为表格面板中的列。
- **AJAX Panel** —— 0.0.5 版本带来大量更新：
  - 支持用 AJAX 响应渲染 Angular 模板
  - 可选择以 HTML、Text、JSON 或预格式化文本显示
  - 修复了在 5.1 下的显示问题
  - 支持直链渲染图片
  - 在编辑器中显示可用的变量
- **Discrete Panel** —— 这个面板以横向图的形式展示离散取值。此版本包含大量修复与新特性：
  - 支持快照（Snapshots）
  - 修复直链渲染图片
  - 修复在 5.1 下的显示问题
  - 除非显示名称，否则在 legend 中合并相同的取值
  - 基础的 Annotation 支持
- **Influx Admin Panel** —— 最新版本可以在多个数据库之间切换（数据源定义为变量），同时新增对 `$timeFilter` 变量的支持。
- **Instana Data source** —— 本次更新包含针对表格面板和 MSSQL Performance Counters 指标的修复。

> 💡 **译注**：SingleStat Math Panel 的出现值得单独说一句「为什么」。Singlestat 面板的定位是「把一条查询压缩成一个数字」，但它原样显示查询结果，遇到「磁盘使用率」这种必须由两个原始值相除才能得出的指标就无能为力——你只能指望后端能在查询层算出来。而这个插件把 `math.js` 引入了渲染层，等于让面板自己承担一部分计算。代价也要看清：计算发生在浏览器里，意味着它只能对**已经取回的结果**做加工，无法减少传输量，也无法跨时间区间做聚合。后来 Grafana 在主产品线上走的是另一条路——把表达式能力做进查询层（即今天的 Transform 与表达式引擎），而不是留在面板里，原因正在于此。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Innovate Everywhere：如何为你的 SRE 工具链选择正确的工具 | 线上研讨会 —— 2018 年 5 月 30 日 13:00 EDT**

Leonard Gram —— 探讨你的 SRE 团队可以搭建的几件关键工具，用它们来推动创新与可用性的文化。

参会者将了解到：

- 业界对服务可靠性与可用性的预期
- 如何为组织里每个人构建系统的简单、轻量表示
- VictorOps、Grafana 与 InfluxData 如何协同构成一套「参与系统」（system of engagement）

这个话题我们会办两场研讨会，请挑选适合你日程的那一场报名。

**旧金山 Metrics and Monitoring | 2018 年 5 月 30 日**

Naoman Abbas，Pinterest —— 在 Pinterest，我们部署了 Pintrace，一套基于 Zipkin 的分布式追踪系统。Pintrace 记录请求执行路径上的端到端性能数据，从移动端应用一直到后端服务。随着使用者发现新的数据需求、新的子系统接入追踪体系，Pintrace 也在持续演进。

George Luon，Slack —— 过去四年里，随着需求变化，Slack 实施过多种监控方案。先是 Ganglia，然后是大规模迁移到 Graphite，现在轮到 Prometheus 了。来听我们复述遇到的挑战、发现的问题以及取得的成果。

**Monitorama 2018 PDX | 俄勒冈州波特兰 —— 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**InfluxDays London 2018 | 英国伦敦 —— 2018 年 6 月 14 日**

David Kaltschmidt —— Grafana 与 IFQL

新的 Influx 函数式查询语言（IFQL）为分析与数据科学场景的查询强力加速。David 会简要介绍这门语言的特性和一个可用部署需要哪些组件。Grafana 是一款开源 dashboard 方案，与 IFQL 一样热衷于分析与数据科学。正因如此，我们非常期待展示 Grafana 内新增的 IFQL 支持，以及几个常见的分析用例，帮你把数据用出最大价值。

我们也是 InfluxDays London 的赞助方——两天的技术演讲围绕 Telegraf、InfluxDB、Chronograf、Kapacitor、Grafana 及相关技术展开。

**TimeSeries Boston | 2018 年 7 月 17 日**

Jacob Lisi：Kubernetes 长什么样？用 Grafana 做性能监控与可视化 —— 监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标最该放进 dashboard、最该用来告警？Jacob 会讨论如何用 Grafana Kubernetes 插件与 PromQL 最有效地监控并可视化你的 Kubernetes 集群。议题包括：(1) 监控 Kubernetes 时该采集什么、怎么采集；(2) 如何把 Kubernetes 当作数据源，让你的 Grafana dashboard 更上一层；(3) 管理多个集群时该怎么办。

**2018 Sensu Summit | 俄勒冈州波特兰 —— 2018 年 8 月 22–23 日**

我们是今年 Sensu Summit 的赞助方！来夏天的波特兰，向监控领域最敏锐的运维工程师们学上一大堆。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 我本来只是想画一下离我最近的城市自行车站点，结果最后在 AWS 上跑起了 InfluxDB + Grafana + Nginx。@HSL_HRT #kaupunkipyörät #dataisbeautiful —— Henri Nurmi (@HenriNurmi) 2018 年 5 月 18 日
>
> 漂亮的 dashboard！很想把纽约的 Citi Bike 站点也画出来。

#### 感谢阅读

你希望在这里看到什么内容？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_46&pg=timeshiftgrafanabuzz-1w-issue-46&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_46&pg=timeshiftgrafanabuzz-1w-issue-46&plcmt=in-text)。

## 总结

- 5.1.3 是典型的「单点修复版本」：只处理 Firefox 下图例随滚动条位移（#11830），说明补丁版的发布门槛可以低到「一个浏览器渲染问题」。
- SingleStat Math Panel 把计算放到了浏览器侧，它解决的是「面板需要派生指标」的燃眉之急，但不减少取数、也不跨区间聚合——真正的表达式能力后来被做进了查询层。
- Prometheus Alertmanager 数据源那一条改动（选择哪些 label 成为表格列）看着不起眼，实际是「把告警元数据当表格读」的关键：Alertmanager 的 label 结构不固定，能选列才能真正建成可读的 on-call 视图。
- 活动清单里 Pinterest 的 Pintrace 与 Slack 的 Ganglia → Graphite → Prometheus 迁移，是两份关于追踪与指标演进的生产案例，比任何工具文档都更能说明「需求变化如何推翻选型」。
- 周报的时效性极强：日期、场地、报名链接只在 2018 年 5–8 月有效，引用时应把它们当作历史记录而非长期参考。
