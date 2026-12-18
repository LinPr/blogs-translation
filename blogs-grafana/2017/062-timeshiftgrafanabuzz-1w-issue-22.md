# timeShift(GrafanaBuzz, 1w) 第 22 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 22
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-22/
> 发布日期：2017-11-18

---

## 核心要点

- **Grafana 4.6.2 发布**，只含 bug 修复；其中最关键的一条是修掉了 Prometheus 告警在 Grafana 里的问题（#9777），用 Prometheus 做告警的人应当升级。
- **Hawkular 数据源是一个破坏性更新**：插件现在同时读取 Hawkular Metrics 与 Hawkular Alerts，`server URL` 必须从 `…/hawkular/metrics` 改成 `…/hawkular`，否则配置直接失效。
- **Hawkular 顺带补了三项能力**：按查询指定租户、Annotation 可用 Availability metrics 与 Alerts 事件（不再限于 string metrics）、tag 名允许出现点号。
- **Diagram Panel 恢复更新**，新增「从 HTTP 端点取动态生成的 Mermaid 文本」与 Composite metrics 支持——面板内容从此可以由外部服务实时决定。
- **Influx Admin Panel 修了一批体验问题**：查询结果总是显示、单行结果需要行列互换（如 `SHOW DIAGNOSTICS`）、自动刷新行为、查询时间排序、以及展示 `status` 字段（killed 等）。
- **社区侧六篇：** Azure 监控插件的视频评测、WebLogic on Kubernetes 的 Prometheus 实践、Prometheus 入门系列、SiriDB 集成、Youse 的实时监控栈分享、XIV 存储性能指标第 4 篇。

## 导读

这一期周报的重心不在 Grafana 主程序，而在插件契约的变更。4.6.2 是一次纯粹的回归修复，可讲的不多；真正会让读者踩坑的是 Hawkular 数据源的破坏性改动——配置项从「指标端点」上移到「服务根路径」，不改就连不上，而邮件里那句「重要变更」很容易被当成例行公告滑过去。此外 Diagram Panel 与 Influx Admin Panel 的更新，分别代表插件生态的两个方向：一个把面板内容交给外部服务动态生成，一个接住 InfluxDB 官方撤掉的运维入口。读完你会知道这周该不该升级、哪些插件的配置必须动手改，以及 GrafanaCon EU、KubeCon、FOSDEM 三场活动的时间点。

---

## 欢迎阅读 TimeShift

希望你喜欢我们[最近那篇文章](https://grafana.com/blog/2017/11/16/staying-busy-between-code-pushes/?utm_source=blog&utm_campaign=timeshift_22&pg=timeshiftgrafanabuzz-1w-issue-22&plcmt=in-text)，里面收录了我们近期参与活动的视频和幻灯片。感恩节就在眼前，我们终于能从出差里喘口气，但也只是短短一阵。接下来几周还有一些活动，当然，我们也在忙着敲定 [GrafanaCon EU](https://grafanacon.org) 的各项细节。

本周我们有很多文章、视频和演讲要分享，另外还有几个重要的插件更新。请享用！

## 最新版本

Grafana 4.6.2 现已可用，包含一批 bug 修复：

- **Prometheus**：修复了 Grafana 中新增的 [Prometheus](https://grafana.com/oss/prometheus/) 告警的 bug。如果你用 Prometheus 做告警，务必下载这个版本。详情见 issue #9777
- **Color picker**：修复了用文本框输入来修改/粘贴颜色字符串之后的 bug #9769
- **Cloudwatch**：改用 golang 1.9.2 构建 #9667，感谢 @mtanda
- **Heatmap**：修复了「time series buckets」模式下的 tooltip #9332
- **InfluxDB**：修复了在 WHERE 子句中使用 `>` 或 `<` 操作符时查询编辑器的问题 #9871

**立即下载 Grafana 4.6.2**

> 💡 **译注**：这五条里只有第一条值得你专门升级。Prometheus 告警是 4.6 周期才落地的能力，bug 出在「新增告警」这条路径上——也就是说，只要你正在用 Grafana 4.6.x 配 Prometheus 告警规则，就可能撞上它，而这类问题在面板上看不出来，等到告警该响的时候才发现没响。其余四条（取色器、Heatmap tooltip、InfluxDB 查询编辑器、CloudWatch 的构建工具链）都属于使用体验层面，可以随下次维护窗口一起升。

## 来自博客圈

[**Cloud Tech 10 - 2017 年 11 月 13 日 - Grafana、Linux FUSE Adapter、Azure Stack 等**](https://www.youtube.com/watch?time_continue=90&v=6kyf5-k0Pc8)：Mark Whitby 是 Microsoft UK 的 Cloud Solution Architect，每周他都会做一期视频，回顾 Microsoft Azure 的新进展。本周 Mark 讲了我们最近发布的 [Azure Monitoring 插件](https://grafana.com/plugins/grafana-azure-monitor-datasource?utm_source=blog&utm_campaign=timeshift_22&pg=timeshiftgrafanabuzz-1w-issue-22&plcmt=in-text)，还演示了如何通过 [Azure Marketplace](https://azuremarketplace.microsoft.com/en-us/marketplace/apps/grafana-labs.grafana_oss) 快速把 Grafana 跑起来。

[**用 Prometheus 和 Grafana 监控 Kubernetes 上的 WebLogic Server**](https://blogs.oracle.com/weblogicserver/use-prometheus-and-grafana-to-monitor-weblogic-server-on-kubernetes)：Oracle 发表了一篇关于在 Kubernetes 上监控 WebLogic Server 的文章。做法是用 WebLogic Monitoring Exporter 抓取服务器指标喂给 Prometheus，再在 Grafana 里可视化。Marina 写得很细，还提供了示例文件与配置帮你上手。

[**Prometheus 入门**](http://www.oznetnerd.com/getting-started-prometheus-part-1/)：Will Robinson 开了一个新系列，以「此前从没碰过 Prometheus 的人」的视角讲监控。[第 1 篇](http://www.oznetnerd.com/getting-started-prometheus-part-1/)介绍了若干监控工具与概念，并帮助厘清一批监控术语。[第 2 篇](http://www.oznetnerd.com/getting-started-prometheus-part-2/)教你如何在 Docker 容器里跑起 Prometheus，并看了看怎么写查询。期待第三篇进入可视化部分。

[**用 Prometheus 做监控**](https://speakerdeck.com/ahus1/monitoring-with-prometheus)：Alexander Schwartz 放出了他在德国 Continuous Lifcycle Conference 上最新演讲的幻灯片。演讲中他讨论了 Prometheus 入门、它与其他监控概念的区别，并给出了如何监控与告警的示例。等视频上线后我们会补上链接。

[**把 Grafana 与 SiriDB 一起用**](http://siridb.net/blog/using-grafana-with-siridb/)：Jeroen van der Heijden 写了一份深入教程，帮你在 Grafana 里可视化开源 TSDB——SiriDB 的数据。这份教程会让你熟悉 SiriDB 的搭建，并提供一个示例 dashboard 帮你起步。

[**用 Grafana、StatsD 和 InfluxDB 做实时监控 - Artur Caliendo Prado**](https://www.youtube.com/watch?v=1kOpbXFGBuI)：这是巴西 The Conf 大会上一场演讲的视频。Artur 的分享聚焦他们在 Youse 搭建监控栈的经历：监控如何随着规模增长而变复杂，以及他们为理解这些数据而构建的平台。

[**用 Grafana & InfluxDB 查看 XIV 主机性能指标 – 第 4 部分 阵列统计**](https://allanmcaleavyblog.wordpress.com/2017/11/16/using-grafana-inlfuxdb-to-view-xiv-host-performance-metrics-part-4-array-stats/)：这是主机性能指标系列的第 4 篇。本文深入阵列统计，用来识别工作负载并在各端口之间保持均衡。另见[第 1 部分](https://allanmcaleavyblog.wordpress.com/2017/11/03/using-grafana-inlfuxdb-to-view-xiv-host-performance-metrics/)、[第 2 部分](https://allanmcaleavyblog.wordpress.com/2017/11/04/using-grafana-inlfuxdb-to-view-xiv-host-performance-metrics-part-2-bringing-it-all-together/)和[第 3 部分](https://allanmcaleavyblog.wordpress.com/2017/11/08/using-grafana-inlfuxdb-to-view-xiv-host-performance-metrics-part-3-volumes-host-ports/)。

## GrafanaCon 门票售出很快

GrafanaCon EU 的门票卖得很快，但我们还为你留了一个座位。2018 年 3 月 1–2 日来阿姆斯特丹，两天演讲围绕 Grafana 及周边监控生态，涵盖 Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等。

**立即购票**

## Grafana 插件

插件作者经常在加新功能、修 bug，这会让你的插件表现更好——所以保持插件更新很重要。我们把更新做得很简单：自建 Grafana 用 `grafana-cli` 工具，用 Hosted Grafana 的话一键即可完成。

### 更新的插件

**Hawkular data source** —— 这个版本有一项**重要变更**：该数据源现在不只能拉取 Hawkular Metrics，还能拉取 Hawkular Alerts，因此数据源配置里的 server URL 必须更新：`http://myserver:123/hawkular/metrics` 要改成 `http://myserver:123/hawkular`。

部分变更（细节见 release notes）：

- 允许按查询（per-query）配置租户
- Annotation 除了 string metrics 之外，现在也可以基于 Availability metrics 与 Hawkular Alerts 事件来配置
- tag 名中允许出现点号

**立即更新**

> 💡 **译注**：这次改动之所以是破坏性的，原因在 URL 的语义变了。旧配置里你填的是「指标」这个资源的地址，插件的所有请求都拼在它后面；现在插件要同时访问两个兄弟资源（metrics 与 alerts），配置项必须上移到它们的共同父路径，由插件自己往下拼。所以这不是「顺便改一下」，而是插件内部请求路径的假设换了——升级后不改 URL，所有查询都会 404，而报错信息通常只说「找不到资源」，很难一眼看出是配置少了一层。批量部署时建议把这条当成配置变更来管，而不是当成一次普通升级。

![Hawkular 插件升级前后的取数结构：配置项从 metrics 子路径上移到服务根路径，插件才能同时访问 metrics 与 alerts 两个兄弟资源。](/images/posts/grafana/062-timeshiftgrafanabuzz-1w-issue-22/01-hawkular-url.svg)

**Diagram Panel** —— 这是这个很受欢迎的 Diagram Panel 插件隔了一段时间后的第一个版本。

除上述变更外，还有一批 bug 修复：

- 可以对接一个 HTTP 端点，取回动态生成的 Mermaid 文本
- 支持 Composite metrics

**立即更新**

**Influx Admin Panel** —— 获得了多项改进：

- 修复查询结果总是显示的问题
- 当只有一行时，互换行/列（例如 `SHOW DIAGNOSTICS`）
- 改进自动刷新行为
- 修复查询时间排序
- 显示 `status` 字段（killed 等）

**立即更新**

## 即将举行的活动

在写代码的间隙，我们喜欢去各种会议和 meetup 演讲、赞助和参会。很快有一些很棒的演讲和活动，希望能在其中一场见到你！

**如何使用开源项目做性能监控 | 网络研讨会**

11 月 29 日下午 1 点（美国东部时间）：来看看如何用流行的开源项目，更快、更容易、更可扩展地对你的基础设施、应用和云做性能监控。这场研讨会中，Grafana Labs 的 Daniel Lee 与 InfluxData 的 Chris Churilo 会给出从下载、配置到采集指标、搭建 dashboard 和告警的分步指导。

**报名参加**

**KubeCon | 德州奥斯汀 - 2017 年 12 月 6–8 日**：我们赞助了 KubeCon 2017！对云原生计算从业者来说，这是必参加的会议。KubeCon + CloudNativeCon 汇聚了以下领域的领先贡献者：

- 云原生应用与计算
- 容器
- 微服务
- 中心化编排处理
- 以及更多

**购票**

**FOSDEM | 比利时布鲁塞尔 - 2018 年 2 月 3–4 日**：FOSDEM 是一个免费的开发者大会，成千上万名自由与开源软件的开发者聚在一起分享想法与技术。Carl Bergquist 负责 Cloud and Monitoring Devroom，CFP 现已开放。无需注册，欢迎所有人。如果你有兴趣在 FOSDEM 演讲，现在就提交你的议题！

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

大家就是喜欢饼图……来自 Grafana Labs 的 @DanCech 在 #InfluxDays 现场！ #InfluxDB

> —— Tim Hall (@thallinflux) 2017 年 11 月 14 日

今年能参加 InfluxDays 我们很高兴，也期待二月份在纽约见到 InfluxData 团队。

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 我们做得怎么样？

我很享受写这些周报，但也很好奇该怎么改进。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_22&pg=timeshiftgrafanabuzz-1w-issue-22&plcmt=in-text)发帖。帮我们把这份周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_22&pg=timeshiftgrafanabuzz-1w-issue-22&plcmt=in-text)。

---

## 总结

- **4.6.2 是补丁，不是功能**：五条修复里只有 Prometheus 告警那条有实际风险，其余可以随维护窗口处理；用 Prometheus 告警的部署应尽快升。
- **Hawkular 升级要先改配置再重启**：`server URL` 去掉尾部的 `/metrics`，否则连接全部失败；这类「配置语义变了」的更新，比版本号本身更值得写进变更单。
- **Diagram Panel 的 HTTP 端点是一项契约变化**：面板不再只渲染本地定义的 Mermaid 文本，而是每次可以从外部服务取——灵活性的代价是渲染结果依赖那个端点的可用性与响应时间。
- **Influx Admin Panel 修的都是「看得到、杀得掉」的问题**：`SHOW DIAGNOSTICS` 那种单行结果要么横着看、要么转置，`status` 字段则让你分清哪条查询是被主动 kill 的、哪条是自己失败的。
- 一句话：这一周的产品增量很薄，真正的信息在插件契约上——一次 URL 语义迁移、一次面板内容外置。
