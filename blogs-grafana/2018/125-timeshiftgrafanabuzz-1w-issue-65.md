# timeShift（GrafanaBuzz，周报）第 65 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 65
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-65/
> 发布日期：2018-10-20

---

## 核心要点

- Grafana **v5.3.1** 是一版纯修 bug 的补丁：涵盖 PhantomJS 渲染、Stackdriver 过滤器、Elasticsearch terms 聚合无上限、InfluxDB 注解重复、变量嵌套与单字母标签、HTTP API 的 query/limit 参数等 9 项。
- Stackdriver 在 v5.3 里作为数据源发布：Google Cloud 团队因客户呼声高，与 Grafana Labs 紧密合作完成，原文明确称之为 **beta** 插件。
- 5.3 的另一半是 PostgreSQL 可视化查询编辑器，由 TimescaleDB 的 [@svenklemm](https://github.com/svenklemm) 主导贡献。
- 变量相关的两个修复值得注意：嵌套变量会导致异常且刷新失效（#13628），Prometheus 的单字母标签此前不被支持（#13641）。
- 排期更新：新增 Docker London Meetup（11 月 22 日，Tom Wilkie 讲用 Prometheus 监控 Docker），另有 All Things Open（10/21–23）、OSMC、InfluxDays 与 KubeCon NA。

## 导读

这是 timeShift 周报第 65 期，发布周之后一周的「收尾」记录。主体是 v5.3.1 的九条修复清单、五条社区文章、以及五场会议与 meetup 的排期。它本身不是技术文章，但修复清单有实用价值：这九条基本覆盖了 5.3 上线第一周被真实用户撞到的坑，其中变量嵌套、单字母标签、Elasticsearch 聚合无上限三项最容易在生产里遇到。读完你可以确认要不要为了某个具体 bug 升级，以及 5.3 这一版在两个方向上做了什么——接云厂商数据源，和改善数据库数据源的可用性。

---

### 欢迎来到 TimeShift

本周我们来了解 Grafana 里新的 Google Stackdriver 核心数据源，深入新的 Postgres 查询编辑器，并分享一些最佳实践。

#### GrafanaCon

**GrafanaCon 的 CFP 窗口今天就关闭。** 一定要在截止前[提交你的演讲](https://www.grafanacon.org/2019/cfp)。另外别忘了抢一张 GrafanaCon 的[早鸟票](https://grafanacon.org)，票走得很快，别错过这个价格！

有想在这里分享的文章？[联系我们](mailto:hello@grafana.com)！

> **最新稳定版：Grafana v5.3.1**
>
> 本次发布中的更新：
>
> - 渲染：修复图例以表格形式显示在右侧时，图表面板的 PhantomJS 渲染问题 #13616
> - Stackdriver：删除初始过滤器后过滤选项消失 #13607
> - Elasticsearch：修复告警查询中 terms 聚合没有大小上限的问题 #13172，感谢 @Yukinoshita-Yukino
> - InfluxDB：修复导致文本重复显示的注解问题 #13553
> - 变量：修复嵌套变量导致异常并丢失刷新 #13628
> - 变量：Prometheus：单字母标签不被支持 #13641，感谢 @olshansky
> - 图表：修复最近 24 小时范围的时间格式化 #13650
> - Playlist：修复无法把名字很长的 dashboard 加入 playlist #13464，感谢 @neufeldtech
> - HTTP API：修复 /api/org/users，使 query 与 limit 查询串生效
>
> 查看 Grafana v5.3.1 的全部新内容。
>
> 立即下载 Grafana v5.3.1

> **GrafanaCon LA**
>
> 早鸟票现已开售。2019 年 2 月 25–26 日，来加州洛杉矶与我们一起度过两天，主题聚焦 Grafana 与开源监控生态。你会了解到 Grafana 本身，以及更广阔生态里的新项目与即将到来的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。

> 💡 **译注**：这份清单里最值得单独看一眼的是 Elasticsearch 的 #13172。Elasticsearch 的 terms 聚合默认只返回前 10 个桶（size 默认 10），而 Grafana 的告警查询会把这个结果当成「全部匹配项」来算阈值。一旦分组数超过返回值，告警就会在「少算了几组」的前提下做判断——表现出来是「有时该报不报」，而且极难复现。这类问题不是渲染 bug，是语义 bug，属于 5.3.1 里唯一可能直接影响告警正确性的一条。至于变量嵌套（#13628）与单字母标签（#13641），则是把 dashboard 从个人用变成团队共用时才会暴露的问题：前者由链式变量触发，后者由 `{a="1"}` 这种合法但少见的标签名触发。

#### 博客圈精选

[**把 Stackdriver 引入为 Grafana 数据源**](https://cloud.google.com/blog/products/management-tools/introducing-stackdriver-as-a-data-source-for-grafana)：Google Cloud 团队收到了大量客户请求，希望在 Grafana 里查看 Stackdriver 数据，所以我们与他们紧密合作，在 v5.3 中构建并发布了 Grafana 的 Stackdriver 插件。这篇文章给出了一些 Stackdriver 的背景，并演示如何开始使用这个 beta 插件。请试一试，我们期待你的反馈。

[**用 PostgreSQL/TimescaleDB 查询编辑器让时序探索更轻松**](https://grafana.com/blog/2018/10/15/make-time-series-exploration-easier-with-the-postgresql/timescaledb-query-editor/?pg=timeshiftgrafanabuzz-1w-issue-65&plcmt=in-text)：Grafana v5.3 为 PostgreSQL 数据源带来了新的可视化查询编辑器。TimescaleDB 的人在这个功能上做了大量工作（感谢 [@svenklemm](https://github.com/svenklemm)），并写了一篇很棒的介绍，讲怎么用这个新查询构建器以及一些最佳实践。

[**Azure Monitor —— 在 Grafana 中合并 Azure Monitor 与 Azure Log Analytics 数据**](https://www.stefanroth.net/2018/10/12/azure-monitor-combine-azure-monitor-and-azure-log-analytics-data-in-grafana/)：在这篇文章里，Stefan 带你走完把 Azure Monitor 与 Azure LogAnalytics 数据合并、并把图表嵌进 Grafana 的步骤。

[**Bit v. Byte 第 41 集 —— Google 与 Facebook 被黑、Pixel 3 与 Home Hub、Grafana**](https://anchor.fm/bit-v-byte/episodes/Episode-41---Google--Facebook-Hacks--Pixel-3--Home-Hub--GrafanaFontAwesomeDNSControlRestic-e2dd5b/a-a5rsro)：上周的 Bit v. Byte 播客提到了 Grafana 5.3 的发布，Adam 讨论了一些新特性。这是个一直不错的系列，能帮你跟上最新工具与技术。

[**在 Grafana 里画 Top N 时序**](https://www.robustperception.io/graph-top-n-time-series-in-grafana)：Brian Brazil 讲解了在 Grafana v5.3 里如何用 Prometheus 画出某段时间内排名前 N 的序列。

#### 我们在招人！

Grafana Labs 又新增了开放职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！查看我们的开放职位

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**All Things Open 2018 | 北卡罗来纳州罗利 - 2018 年 10 月 21–23 日**

Tom Wilkie：*RED 方法——如何给你的服务做插桩* —— RED 方法定义了架构中每个微服务都该测量的三个关键指标；它受 Brendan Gregg 的 USE 方法启发，给开发者提供了一套模板，让人能一致、可重复地给服务做插桩并构建 dashboard。

在这个演讲中，我们会讨论应用插桩的各种模式、它们适用的场景与时机，以及如何用 Prometheus 实现。我们会覆盖 Google 的四个黄金信号、RED 方法、USE 方法与 Dye Testing。我们还会讨论为什么「一致性」是降低认知负担的重要手段。最后会谈到这些方法的局限，以及可以怎么弥补。

**OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日**

David Kaltschmidt：*日志正在进入 Grafana* —— Grafana 是一个开源 dashboard 平台，专注把时序数据画成漂亮的图。现在我们正在加入在 Grafana 里直接查看日志的能力。支持日志聚合让 Grafana 成为更好的事件响应工具：先用指标图做视觉上的定位，然后无缝切过去查看和搜索相关日志文件，从而更好地理解问题发生时软件在做什么。演讲的主要部分会展示如何部署这套集成体验所需的各个部分。此外我会演示 Grafana 在创建 dashboard 与维护其配置方面的最新特性。最后 10–15 分钟留给问答。

**InfluxDays 2018 | 旧金山 - 2018 年 11 月 7–8 日**

Matt Toback：*为 Flux 优化 Grafana 平台* —— Flux 是 InfluxData 新的数据脚本语言（原名 IFQL），它让分析型与数据科学型查询都变得更强。Matt 会快速过一遍这门语言的特性和一次可用部署涉及的各个组件。Grafana 是一个开源 dashboard 方案，与 Flux 一样热衷于分析与数据科学。正因如此，他们非常期待展示 Grafana 里新的 Flux 支持，以及几个常见分析场景，帮你把数据的价值榨出来。

在这个演讲中，来自 Grafana Labs 的 Matt Toback 会分享他们在 Grafana 的 Flux builder 上所做的最新更新。

**Docker London Meetup | 英国伦敦 - 2018 年 11 月 22 日**

Tom Wilkie：*用 Prometheus 监控 Docker* —— [Prometheus](https://grafana.com/oss/prometheus/) 已成为云原生应用事实上的监控系统，许多系统原生暴露 Prometheus 指标。在这个演讲中 Tom 会梳理一套能跑起来的 Prometheus-on-Docker 监控系统的所有活动部件，包括服务发现、node-exporter、cAdvisor 与 Grafana。Tom 还会分享一些把 Prometheus 监控榨出最大价值的小技巧，包括常见的坑以及你应该针对什么做告警。

**KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日**

David Kaltschmidt：*在 Grafana 里走开源的通向完整可观测性之路* —— Grafana 正在「离开墙面」。为了让它更有用于交互式调试，David 和他的团队已经整合了可观测性的两大支柱——指标与日志。他们目前正在加入 tracing，以补全事件响应体验。这一切都是为了把被寻呼之后那关键的几分钟里切换上下文的成本降到最低。

这个演讲会演示我们用来把数据关联起来的各种方法。指标由 Prometheus 提供。通过它的直方图，可以提取请求延迟，用来为 Jaeger 的每个 tracing span 提供信息。Grafana 还会确保日志聚合系统里的每一行都带上 span ID 与 trace ID 注解，反过来也成立：把记录的数值关联到 span 上。

David 会展示这些开源组件应当如何部署，才能在一种吸引人的用户体验里实现完整可观测性，从而省下宝贵的几分钟。

我们也是 Cloud Native Computing Foundation 旗舰会议的骄傲赞助方。与 Kubernetes、Prometheus、Cortex、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，看社区如何用四天时间推进云原生计算的教育与进展。

#### 本周推文

我们每周翻一遍 Twitter，找一条有趣的/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 来自 #tmobile 应用的实时流量可视化 #grafana #elastic CXLab 团队做得太棒了 pic.twitter.com/YiNbw5AgQt
>
> — Ram (@rprakashg) 2018 年 10 月 19 日

非常酷！worldMap 面板是我最喜欢的面板之一——看起来像是 NORAD 指挥中心会用的东西。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_65&pg=timeshiftgrafanabuzz-1w-issue-65&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_65&pg=timeshiftgrafanabuzz-1w-issue-65&plcmt=in-text)。

## 总结

- 5.3.1 值得升级的理由只有一条：Elasticsearch 告警里 terms 聚合默认截断导致的漏报（#13172）。其余八项都是显示或特定操作的修复，可以按需排期。
- 变量系统同一版里修了两处（#13628 嵌套变量、#13641 单字母标签）：凡是用了链式变量或非常规标签名的 dashboard，升级后都值得专门回归一遍，这类问题不会报错，只会让下拉框静默少项。
- Stackdriver 在 5.3 里还是 beta 插件形态，同期 Google Cloud 官方博客也在推这件事——云厂商数据源的「可用」与「完整」之间通常隔好几个小版本。
- 本期不含可验证的性能数据，活动预告占了大半篇幅；真正有长期价值的信息是「日志 + tracing 正在被接进 Grafana」这条路线，在 11 月之后的几场演讲里反复出现。
