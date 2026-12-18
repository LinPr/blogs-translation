# timeShift（GrafanaBuzz 周报）第 60 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 60
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-60/
> 发布日期：2018-09-15

---

## 核心要点

- 稳定版停在 **Grafana 5.2.4**，本期只有一项修复：`grafana-cli install plugin` 会因源站返回损坏的 http 响应而失败（#13079）。
- 5.3.0 的 beta-1 已放出，四个重点新功能：告警通知提醒（#7330）、TV/Kiosk 模式与 dashboard 工具栏里的循环视图按钮（#13025）、支持按组过滤的 GitLab OAuth（#5623）、Postgres 图形化查询构建器（#10095）。
- 本期头条是 Tom Wilkie 在慕尼黑 PromCon 讲的 monitoring mixins——把 Grafana dashboard 模板与 Prometheus 告警按软件打包。
- 插件更新 4 个：USGS Water Services（修掉服务 URL 迁移导致的 301）、ClickHouse（1.7，新增 `$adhoc` 宏、`adhoc_query_filter`、`$step` 自动取整）、Akumuli、Breadcrumb Panel。
- GrafanaCon LA 定在 2019 年 2 月 25–26 日，CFP 已开放。

## 导读

这是 Grafana 每周一期的社区周报，2018 年 9 月 15 日这一期。它本身不提出技术论点，价值在于给出一份当时的时间切片：5.2.4 是稳定版、5.3.0 刚进 beta、Explore UI 还在 alpha、Jsonnet 生态刚刚起步。你可以从里面看到几条后来影响很大的线索——dashboard 的 Kiosk/循环视图、Postgres 图形化查询构建器、以及 mixin 这套「标签即配置」的思路。本期还列了六篇社区文章，覆盖 mixin、软件许可证到期告警、IoT 传感器数据进 Kafka、云原生监控栈搭建、以及用 Helm Chart Exporter 盘点集群里的软件版本。读完你能拿到 5.2.4/5.3.0 的逐条 changelog 要点与当周的社区阅读清单。

---

## 欢迎来到 TimeShift

本周我们分享的文章涵盖：monitoring mixins、云原生监控、微服务监控，以及一个很独特的办法——提前知道你的软件许可证什么时候到期。有我们漏掉的内容？知道有哪篇文章适合放进接下来的某一期？[联系我们](mailto:hello@grafana.com)！

## 最新版本

**最新稳定版：Grafana 5.2.4**，Bug 修复一项：

- GrafanaCli：修复 `grafana-cli install plugin` 因源站返回损坏的 http 响应而报 `corrupt http response` 的问题。修复 #13079。

**最新 beta 版：Grafana 5.3.0beta-1**，主要新功能：

- Alerting：通知提醒（Notification reminders）#7330，感谢 jbaublitz
- Dashboard：TV & Kiosk 模式改动，dashboard 工具栏新增循环视图模式按钮 #13025
- OAuth：GitLab OAuth 支持按组过滤 #5623，感谢 BenoitKnecht
- Postgres：图形化查询构建器 #10095，感谢 svenklemm

5.3.0beta-1 里还有大量其他新功能与修复，包括 5.2.4 中那个 grafana-cli 修复，请查看 release notes 看全部内容。

> 💡 **译注**：这一条 `grafana-cli install plugin` 的 bug 值得单拎出来说，因为它坏的不是某个插件，而是插件安装这条链路本身：`grafana-cli` 从 grafana.com 拉插件包时，如果中间有代理或 CDN 返回了截断/异常的响应体，CLI 会把这段坏数据当成插件包写下去，结果是插件目录建了但不可用，而且报错信息指向「源站响应损坏」，很容易被误判为网络问题而反复重试。修复出现在 5.2.4，意味着 5.2.3 及更早版本在受限网络里装插件都可能踩到；如果没法马上升级，稳妥做法是在能直连的环境里装好插件再把整个 `plugins/` 目录带过去，而不是在受限网络里反复重试安装命令。

## GrafanaCon LA

**CFP 现已开放！** 2019 年 2 月 25–26 日，加州洛杉矶，两天议程聚焦 Grafana 与开源监控生态。今天就提交你的 CFP。

## 来自博客圈

[**Monitoring Mixins 完全指南**](https://grafana.com/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?utm_source=blog&utm_campaign=timeshift_60&pg=timeshiftgrafanabuzz-1w-issue-60&plcmt=in-text)：这是最近慕尼黑 PromCon 的回顾，Tom Wilkie 深入讲了 monitoring mixins——一种把某个特定软件相关的 Grafana dashboard 模板与 Prometheus 告警打包在一起的方案。除了文字回顾，我们还附上了现场视频与他的演讲幻灯片。

[**用 Chocolatey、Python、Telegraf 和 Grafana 上报临时产品的许可证到期**](https://medium.com/@fabienlenoir/reporting-end-of-license-on-temp-products-with-chocolatey-python-telegraf-and-grafana-7ca0a558f372)：Fabien 讲了他怎么用 Grafana 告警在自己软件的许可证快到期时收到通知。

[**IoT / SmartHome——把 EnOcean 传感器数据发到 Kafka**](https://m-button.blogspot.com/2018/09/iot-smarthome-send-enocean-sensor-data.html)：这篇文章带你一步步把 IoT 传感器数据在 Grafana 里可视化。EnOcean 传感器把数据发给 Jeedom，Jeedom 喂给 MQTT broker，然后一个同步器把收到的每条消息发到 Kafka topic；最新值再暴露给 Prometheus，最终显示在 Grafana dashboard 上。

[**用 Prometheus 和 Grafana 做云原生监控与可视化**](https://blogs.oracle.com/cloudnative/monitoring-and-visualization-prometheus-and-grafana/)：一篇搭建云原生监控方案的短文。了解监控与可观测性的基础，并熟悉 Prometheus 与 Grafana，好在你的 Kubernetes 环境里用起来。

[**Go 微服务博客系列第 15 篇——用 Prometheus 做监控**](http://callistaenterprise.se/blogg/teknik/2018/09/12/go-blog-series-part15/)：Go 微服务博客系列的第 15 篇，讲用 Prometheus 与 Grafana 做监控。你会学到服务发现、添加 endpoint、搭起整套栈，还会看到一些示例查询帮你上手。

[**Helm Chart Exporter**](https://kubedex.com/kubedex-helm-chart-exporter-for-prometheus/)：想知道你的 Kubernetes 集群上跑着哪些软件、什么版本？现在可以了——前提是你用 Helm 装东西。

## Grafana 插件更新

本周有四个插件更新。更新 Grafana 插件很简单——自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 在 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-60&plcmt=in-text) 上一键更新。

**USGS Water Services Data Source**——最重要的改动是 USGS 迁移了服务 URL，这一版顺势避开了 301 错误。另外，当你把瞬时服务缩放到一个较大的时间窗口时，它现在会很好地选取日均值。

**ClickHouse Data Source**——ClickHouse Data Source 1.7 的更新包括：

- 提供 `$adhoc` 宏，用于在内层查询里使用 ad-hoc 过滤器（感谢 @vavrusa）
- 允许通过 `adhoc_query_filter` 变量为 ad-hoc 过滤器设置自定义查询
- 新增 Round 取值 `$step`，用于按图表分辨率变化自动取整

**Akumuli Data Source**——最新版本修复了一个小 bug：返回数据点数量的上限原先是用 `maxDataPoints` 值设定的，而在某些情况下这个值太小了。

**Breadcrumb Panel**——Breadcrumb Panel 做了一些样式微调，并修复了面板标题显示的问题。

我们正在招人！Grafana Labs 新增了多个开放职位。你热爱开源软件吗？你喜欢啃硬骨头去构建未来吗？想和很棒的人一起工作吗？来做下一个加入我们的人。

## 即将举行的活动

在推代码的间隙，我们喜欢去各种会议和 meetup 演讲、赞助和参与。我们也乐意把世界各地其他与 Grafana 相关的活动列出来。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Meetup Workshop：用 Prometheus 与 Grafana 做监控 | 北爱尔兰贝尔法斯特 - 2018 年 9 月 18 日**

如果你在贝尔法斯特，或者九月要去，这是个很值得参加的 Meetup。主题包括：架构、Prometheus、Alertmanager、Pushgateway、Telegraf、JMX exporter、Grafana 等等！

**Cloud Native Computing Stockholm | 瑞典斯德哥尔摩 - 2018 年 9 月 25 日**

Torkel Ödegaard：Grafana 上正在发生什么——在这场分享里，Torkel 会介绍项目进展，讨论新东西与未来计划。他还会聊一些「最佳实践 / 野外看到的有趣现象」，并留出问答时间。

**CloudNative London 2018 | 英国伦敦 - 2018 年 9 月 26–28 日**

Tom Wilkie：用 Prometheus 监控 Kubernetes——在这场演讲里，Tom 会剖析一套能跑起来的 Prometheus-on-Kubernetes 监控系统的所有活动部件，包括 kube-state-metrics、node-exporter、cAdvisor 和 Grafana。你会了解通往可用配置的几种路径：手工方式、使用 CoreOS 的 Prometheus Operator，或使用 Prometheus Ksonnet Mixin。

Tom 还会分享一些榨干 [Prometheus](https://grafana.com/oss/prometheus/) 监控价值的小技巧，包括常见坑以及你该对什么告警。

**All Things Open 2018 | 北卡罗来纳州罗利 - 2018 年 10 月 21–23 日**

Tom Wilkie：RED 方法——如何给你的服务做插桩——RED 方法定义了你架构里每个微服务都应测量的三个关键指标；它受 Brendan Gregg 的 USE 方法启发，给开发者一个模板，用来以一致、可重复的方式给服务做插桩并构建 dashboard。

这场演讲会讨论应用插桩的各种模式、它们各自的适用场景，以及如何用 Prometheus 实现。我们会覆盖 Google 的四大黄金信号、RED 方法、USE 方法和 Dye Testing。还会讨论为什么「一致性」是降低认知负担的重要手段。最后会讲这些方法的局限，以及可以怎么克服。

**OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日**

David Kaltschmidt：日志即将进入 Grafana——Grafana 是一个开源 dashboard 平台，专注于把时间序列数据画成漂亮的图。现在我们也在加入在 Grafana 里直接展示日志的能力。支持日志聚合让 Grafana 在故障响应中更好用：先用指标图表把问题范围视觉上框出来，然后无缝切过去查看与搜索相关日志文件，从而更好地理解问题发生时软件在做什么。这场演讲的主体部分会展示如何部署这套整合体验所需的各个部件。此外我还会展示 Grafana 在创建 dashboard 与维护其配置两方面的最新功能。最后 10–15 分钟留给问答。

## 本周推文

我们每周都会翻 Twitter，找一条有趣的/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 忘掉服务器吧。Grafana 监控粒子加速器看起来好看多了。（进行中）——Laurence Stant（@laurence_stant），2018 年 9 月 12 日

确实！也别忘了去看看 FermiLab 和 CERN 的朋友们在往届 GrafanaCon 上的演讲。

## 我们表现如何？

希望你喜欢这一期 TimeShift。你怎么看？还有别的类型的内容你想在这里看到吗？在下面给这一期留言，或者去我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_60&pg=timeshiftgrafanabuzz-1w-issue-60&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上给我们点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_60&pg=timeshiftgrafanabuzz-1w-issue-60&plcmt=in-text)。

## 总结

- 这一期的技术含量集中在 5.3.0beta-1 的四条新功能上，其余部分是社区内容聚合；读 changelog 比读摘要更有用。
- `grafana-cli` 的插件安装 bug 从 5.2.3 及更早版本一路带过来，在受限网络里表现为「装上了但用不了」，升级到 5.2.4 才是正解。
- ClickHouse 数据源的 `$adhoc` 宏与 `$step` 是给多租户/大时间范围面板用的——`$step` 自动取整能避免分辨率变化时出现锯齿，值得在 Grafana 9+ 的 ClickHouse 插件里继续留意同类能力。
- 这期的社区文章清单本身是一份「2018 年监控实践」的样本：许可证到期告警、IoT 数据进 Kafka、Helm Chart Exporter，都是把 Prometheus 当通用指标总线用的例子。
- 活动板块列出的 RED 方法、USE 方法、四大黄金信号，是理解后面几年 Grafana 仪表盘设计思路的基础，值得单独去读。
