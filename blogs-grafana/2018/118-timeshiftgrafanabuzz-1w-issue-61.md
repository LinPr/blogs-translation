# timeShift（GrafanaBuzz 周报）第 61 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 61
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-61/
> 发布日期：2018-09-22

---

## 核心要点

- 版本号与上一期完全没变：稳定版仍是 **Grafana 5.2.4**（`grafana-cli` 插件安装的 `corrupt http response` 修复），beta 仍是 **5.3.0beta-1**（通知提醒、TV/Kiosk 与循环视图、GitLab OAuth 按组过滤、Postgres 图形化查询构建器）。
- 本期头条是自己家的 Explore UI：以查询为中心的 alpha 界面，可快速迭代 Prometheus 查询而不碰已有 dashboard，改一行 ini 就能试用。
- 推荐了五篇社区文章，其中 Graphite & Max Data Points 一篇正面解释了 singlestat 面板数值「诡异」的根因——Graphite 默认的 runtime consolidation。
- 插件更新只有一个：Singlestat Math Panel 修掉 Firefox 下 1px 偏移，并让阈值在选项页自动排序。
- 活动板块新增 KubeCon + CloudNativeCon North America 2018（西雅图，12 月 10–13 日），Grafana Labs 是赞助商。

## 导读

这是 Grafana 社区周报第 61 期，发布日期 2018 年 9 月 22 日，也就是 Explore UI 那篇文章上线后的第二天——所以本期的头条推荐其实就是自家的 Explore 演示。技术增量很小：版本停在 5.2.4 / 5.3.0beta-1，插件只更了一个 Singlestat Math Panel。真正值得读的是那五篇社区文章，尤其是关于 Graphite 与 Max Data Points 的那篇：它把「为什么我的 singlestat 面板数值忽大忽小」这个经典困惑，追到了 Graphite 的 consolidation 行为上。读完你能确认当周各版本的确切状态、拿到一份 2018 年 9 月的监控阅读清单，并理解 singlestat 面板取值的那个坑。

---

## 欢迎来到 TimeShift

本周我们分享的文章涵盖：Grafana 处于 alpha 阶段的 Explore UI、Logicify 使用 Grafana 的诸多方式、如何搭建你自己的集中式监控栈，等等。

有我们漏掉的内容？知道有哪篇文章适合放进接下来的某一期？[联系我们](mailto:hello@grafana.com)！

## 最新版本

**最新稳定版：Grafana 5.2.4**，Bug 修复一项：

- GrafanaCli：修复 `grafana-cli install plugin` 因源站返回损坏的 http 响应而报 `corrupt http response` 的问题。修复 #13079。

**最新 beta 版：Grafana 5.3.0beta-1**，主要新功能：

- Alerting：通知提醒（Notification reminders）#7330，感谢 jbaublitz
- Dashboard：TV & Kiosk 模式改动，dashboard 工具栏新增循环视图模式按钮 #13025
- OAuth：GitLab OAuth 支持按组过滤 #5623，感谢 BenoitKnecht
- Postgres：图形化查询构建器 #10095，感谢 svenklemm

5.3.0beta-1 里还有大量其他新功能与修复，包括 5.2.4 中那个 grafana-cli 修复，请查看 release notes 看全部内容。

## GrafanaCon LA

**征集演讲议题**：2019 年 2 月 25–26 日，加州洛杉矶，两天议程聚焦 Grafana 与开源监控生态。今天就提交你的议题。

## 来自博客圈

[**Grafana 的 Explore UI：用 Prometheus 查询更深入地挖数据**](https://grafana.com/blog/2018/09/21/grafanas-explore-ui-taking-a-deeper-dive-into-data-with-prometheus-queries/?utm_source=blog&utm_campaign=timeshift_61&pg=timeshiftgrafanabuzz-1w-issue-61&plcmt=in-text)：这是最近慕尼黑 PromCon 的回顾，David Kaltschmidt 演示了 alpha 版的 Explore UI。这个新界面让你能快速迭代 Prometheus 查询，同时保持已有的 dashboard 原封不动。你也可以改一行配置自己试试。

[**Grafana、Graphite 与 Max Data Points**](http://steffersaur.us/grafana-graphite-max-data-points/)：Steph 想搞清楚为什么一个 Grafana singlestat 面板返回的数值那么诡异。她的调查把她带到了 Graphite 默认的 runtime consolidation。我们自己的 [Dieter Plaetinck](https://twitter.com/Dieter_be) 写过一篇文章，也谈到了这一点，以及他在 Graphite、Grafana 和 Statsd 上遇到的另外 24 个[*坑*](https://grafana.com/blog/2016/03/03/25-graphite-grafana-and-statsd-gotchas//?utm_source=blog&utm_campaign=timeshift_61&pg=timeshiftgrafanabuzz-1w-issue-61&plcmt=in-text)。

> 💡 **译注**：Graphite 的「runtime consolidation」和很多人以为的降采样不是一回事：降采样（downsampling）是**写**策略，落在 whisper 文件的保留规则里，一旦写下去就固定了；而 runtime consolidation 是**读**时行为——当你请求的时间范围与 `maxDataPoints` 不匹配时，Graphite 返回给 Grafana 的每个点其实是若干个原始点的聚合，而聚合函数（默认 average，可被 `consolidateBy` 覆盖）可能并不适合当前指标。于是出现典型的「诡异数值」：计数器类指标用 average 合并后数值偏小，或者 singlestat 只取最后一个点时恰好取到了被聚合过的值。这也是为什么排查这类问题要先确认「面板请求了多少个点」，而不是直接怀疑查询语句——Grafana 会根据图表像素宽度自动算 `maxDataPoints`，你把浏览器窗口拉大，发出去的 `maxDataPoints` 就变了，看到的数值也可能跟着变。

[**Grafana 作为我们构建的软件产品技术监控的又一个工具**](https://www.logicify.com/en/blog/grafana-as-a-yet-another-tool-for-technical-monitoring-of-software-products-we-build/)：Logicify 在内部和外部项目里都用 Grafana，从监控办公室温度，到追踪他们电商应用里的用户行为。

[**在 Docker 上运行 Prometheus 与 Grafana 做服务与资源监控**](https://www.nexocode.com/blog/posts/services-and-resources-monitoring/)：这篇文章讨论用 Grafana 与 Prometheus 搭建一套集中式监控栈，以减少在多个监控工具之间来回切换，更快地整体改善系统监控。

[**在 Ambari-Metrics 中通过 Grafana 监控 Spark 2 性能**](https://community.hortonworks.com/articles/222813/monitoring-spark-2-performance-via-grafana-in-amba-1.html)：这篇文章讲如何在 Ambari-Metrics 里给 Grafana 加一个 Spark 2 Dashboard，以监控 Spark 应用的详细资源使用统计。

## Grafana 插件更新

本周只有一个插件更新，包含几个 bug 修复。要在自建 Grafana 里更新，用 `grafana-cli` 工具；Hosted Grafana 则在 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-61&plcmt=in-text) 上一键更新。

**Singlestat Math Panel**——这一版修复了 Firefox 下 1px 的偏移误差，并让面板在选项页自动对阈值排序。

我们正在招人！Grafana Labs 新增了多个开放职位。你热爱开源软件吗？你喜欢啃硬骨头去构建未来吗？想和很棒的人一起工作吗？来做下一个加入我们的人。

## 即将举行的活动

在推代码的间隙，我们喜欢去各种会议和 meetup 演讲、赞助和参与。我们也乐意把世界各地其他与 Grafana 相关的活动列出来。如果你正在办这样的活动，告诉我们，我们会列在这里。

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

**KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日**

我们很自豪地赞助 Cloud Native Computing Foundation 的旗舰会议。和 Kubernetes、Prometheus、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，与社区共聚四天，推动云原生计算的普及与进步。

## 本周推文

我们每周都会翻 Twitter，找一条有趣的/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 当这个出现在 @grafana 里、显示我在 #AWS 上当前 RDS 存储用量时，我差点被吓出心脏病。💰 😱——Kiel（@dkygo），2018 年 9 月 20 日

我肯定他们会给你一个批量折扣的。:)

## 我们表现如何？

希望你喜欢这一期 TimeShift。你怎么看？还有别的类型的内容你想在这里看到吗？在下面给这一期留言，或者去我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_61&pg=timeshiftgrafanabuzz-1w-issue-61&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上给我们点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_61&pg=timeshiftgrafanabuzz-1w-issue-61&plcmt=in-text)。

## 总结

- 版本状态零变化是这期最值得记住的事实：5.2.4 与 5.3.0beta-1 与上一期一致，说明这一周没有发布动作。
- singlestat 取值「诡异」的根因通常在数据源的降采样而非面板本身——Graphite 的 runtime consolidation 会把多个点合并成你并不预期的一个点。
- `maxDataPoints` 是 Grafana 与数据源之间的隐式契约，面板宽度一变、这个值就变，进而改变下游的聚合结果；排查数值类问题时它是第一嫌疑对象。
- 插件生态在 2018 年已经很依赖社区：Singlestat Math Panel 这种「给面板加算术能力」的插件，说明原生面板的表达力当时仍有缺口。
- 这期的活动清单（RED/USE/四大黄金信号 + KubeCon NA）是一份免费的方法论索引，值得顺着去读原始材料。
