# ObservabilityCON 第三天回顾：Loki 2.0 新特性、用 Tempo 让追踪变简单、Financial Times 的可观测性实践，以及一个 Minecraft NOC

> 原文标题：ObservabilityCON Day 3 recap: What’s new in Loki 2.0, tracing made easy with Tempo, observability at the Financial Times, and a Minecraft NOC
> 原文链接：https://grafana.com/blog/observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc/
> 发布日期：2020-10-30

---

## 核心要点

- Loki 2.0 在这一周发布（2020-10-28），核心能力是查询时转换与规范化日志，并能对任意查询产出 Prometheus 风格的告警；v1.5.0 引入的 single store Loki（boltdb-shipper）同时宣布生产可用。
- Grafana Cloud 的 Alertmanager UI 打通了一条完整链路：在 Explore 里把 LogQL 日志查询转成基于时间序列的 PromQL，再把 instant query 变成告警，最后导入已有的 Alertmanager 配置。
- Financial Times 的 [FT.com](http://FT.com) 有 5000 多个子域名，某次 DNS 里整个 zone 记录丢失，唯一能看清事故影响面的手段就是监控。
- exemplars 把 trace id 这类高基数元数据挂到时间序列上，让「从指标跳到 trace」不需要额外索引；Prometheus 侧的支持已接近合入（PR #6635），Cortex 随后跟进。
- Tempo 的设计前提是「不是所有存储都需要索引一切」：trace id 由 metrics 和 logs 携带，Tempo 只按 id 到对象存储里取，因此可以横向扩展、按量计费地存海量 trace。
- 收尾的 MinecraftNOC 用 Grafana + OpenNMS 的 Minecraft 插件，把真实网络监控数据画进了游戏里的运维中心。

## 导读

这是 ObservabilityCON 2020 第三天的场次回顾，四场演讲分别落在日志、监控方法论、追踪和「好玩但真实」的网络监控上。真正值得记的不是日程，而是几条在当天被讲清楚的因果关系：Loki 为什么敢不建全量索引、exemplars 为什么能把指标和 trace 连起来、Tempo 凭什么比传统追踪后端便宜、以及一个 5000 子域名的媒体站点在 DNS 出事后靠什么看清影响面。读完你能把 2020 年 Grafana 可观测性栈的三块拼图（Loki 2.0、Tempo、Grafana 7 的 trace viewer）对上号，也能看到当时还没做完的部分——比如从 trace 跳回日志、以及 exemplar 在 Prometheus 里的支持还差最后一个 PR。

---

今天是 [ObservabilityCON 2020](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=in-text) 的最后一天！希望你已经看过前几天的演讲，也会守到今天场次的直播。完整日程在[活动页面](https://grafana.com/about/events/observabilitycon/2020/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text#schedule?pg=blog)上；关于如何观看、如何参与 Q&A 等更多信息，请看我们的[ ObservabilityCON 参会指南](https://grafana.com/blog/2020/10/22/attending-grafana-observabilitycon-heres-what-you-need-to-know/?pg=blog&plcmt=in-text)。

如果你还没跟上此前的演讲，这里是大会第三天的回顾：

## [用日志与 Grafana 做可观测性](https://grafana.com/go/observabilitycon/2020/observability-with-logs-grafana/?pg=blog&plcmt=in-text)

本周最重要的发布之一，是 [Loki 2.0 的推出](https://grafana.com/blog/2020/10/28/loki-2.0-released-transform-logs-as-youre-querying-them-and-set-up-alerts-within-loki/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text)。它让你在查询日志时对日志做转换和规范化，从而在这批数据之上做更复杂的查询；同时还能对任意查询生成 [Prometheus](https://grafana.com/oss/prometheus/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text) 风格的告警。在这场演讲里，[Loki](https://grafana.com/oss/loki/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text) maintainer Ed Welch 给出了几个使用场景，演示了 v2.0 现在能跑的复杂查询，还展示了一个**完全由日志生成**的 dashboard。另一条消息是：[Single store Loki](https://grafana.com/blog/2020/05/20/loki-v1.5.0-released-with-no-more-dependency-on-a-separate-index-store/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text)（v1.5.0 以 boltdb-shipper 的形式引入）现在已生产可用。随后，客户成功工程师 Ximena Aliaguilla 深入讲解了 [Grafana Cloud 新的 Alertmanager UI](https://grafana.com/blog/2020/09/15/introducing-prometheus-style-alerting-for-grafana-cloud/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text)，包括演示如何在 Grafana Explore 里把一条 LogQL 查询转成基于时间序列的 PromQL 查询、把新的 instant query 变成告警，再把已有的 Alertmanager 告警配置导入 Grafana Cloud。最后，解决方案工程师 Christine Wang 展示了如何借助 Enterprise 插件，在 Grafana 里可视化来自 Elasticsearch、Splunk、InfluxDB、Amazon CloudWatch 等其他数据源的日志。

> 💡 **译注**：single store Loki 之所以是一个里程碑，是因为它把「索引存在哪」这个运维负担从用户身上拿掉了。早期 Loki 要求你额外跑一套 Cassandra、Bigtable 或 DynamoDB 来存索引，日志本身放对象存储——两套系统的容量、备份、故障域都得分别操心，成本也翻倍。boltdb-shipper 的做法是把索引写成 TSDB 索引文件，和日志 chunk 一起丢进同一个对象存储桶，查询时再按时间范围把索引文件拉到本地。它换来的是「一个桶就是全部状态」，代价是索引文件要按周期 compaction、查询侧需要短暂缓存索引——这也是它在 v1.5.0 引入后还等了几个版本才敢宣布生产可用的原因。

你可以[在这里](https://grafana.com/go/observabilitycon/2020/observability-with-logs-grafana/?pg=blog&plcmt=in-text)点播观看这场演讲。（我们正在恢复这场演讲的 Q&A 部分，请稍后再回来查看更新。）

## [解码监控：为什么、监控什么、怎么监控？](https://grafana.com/go/observabilitycon/2020/monitoring-decoded-why-what-and-how/?pg=blog&plcmt=in-text)

Financial Times 最出名的也许是那份鲑鱼色的纸质报纸，但如今它已经是一家数字新闻媒体机构，网站建立在微服务架构之上。随时掌握这些服务的健康状况至关重要，而这正是监控的用武之地——技术负责人 Nayana Shetty 在她的 ObservabilityCON 演讲中说。

为什么要监控系统和服务的状态？第三方软件、内部团队、互联网上的恶意行为者都可能把系统搞坏。而正如 FT 亲身经历过的那样，连越南海底光缆被鲨鱼咬断都能把系统搞坏！不久前，[FT.com](http://FT.com) 的 zone 记录从 DNS 中消失了，这次数据丢失同时影响了用户、记者和工程团队。[FT.com](http://FT.com) 有超过 5000 个子域名，所以「监控是我们唯一能真正看清这次事故影响面的办法」，Shetty 说。她补充说，监控能在三个方面帮上忙：1）主动发现问题，2）快速、轻松地管理事故，3）让服务（进而让客户）保持满意。

Shetty 说，监控在很大程度上就是基于你对系统的了解，列出一份「预判问题清单」。使用标准的监控模板（USE、RED、Four Golden Signals）会有帮助。在 FT，团队针对不同能力使用了许多监控工具：日志聚合（Loki、Elasticsearch、Splunk）、指标聚合（Graphite、Cloudwatch、Prometheus）、性能测试（Speedcurve）、基础健康检查（Pingdom 以及自研的健康检查 API）、可视化（Grafana 和一个叫 Heimdall 的内部工具）、告警（Slack）。「Grafana 让我们能细看任意一个服务的各项指标」，Shetty 说；她分享了一个把 USE 和 RED 两种方法结合起来的 Grafana dashboard，可以细致地展示某个服务的运行状况。

你可以[在这里](https://grafana.com/go/observabilitycon/2020/monitoring-decoded-why-what-and-how/?pg=blog&plcmt=in-text)点播观看她的演讲。

## [用 Grafana 让追踪变简单](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=in-text)

分布式追踪——一种获取系统性能细粒度信息的手段——常被说成「很难」，Grafana Labs 团队在这场演讲里就是要打破这个印象。首先，软件工程师 Callum Styan 解释了 exemplars（「一种把高基数数据元数据——来自某个具体事件的数据，比如 trace id 或 user id——关联到传统时间序列数据上的方式」）。这并非全新概念，但 Grafana Labs 现在用它来扩展关联能力，让用户能在不同数据源、不同数据类型之间跳转。例如，exemplars 可以把 trace id 关联到某条时间序列上，帮助你发现相关的 trace。在演示之后，Styan 说 [Prometheus](https://grafana.com/oss/prometheus/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text) 里的 exemplar 支持已经接近就绪（PR #6635），Cortex 的支持也在路上。

> 💡 **译注**：exemplar 解决的其实是「指标丢了上下文」这个老问题。时间序列天生是聚合过的——你看到 `http_request_duration_seconds` 的 p99 在 14:32 突刺，但那条慢请求的 trace id 并不在指标里，只能靠时间窗口去日志或追踪系统里盲找。exemplar 在写入采样点时顺手挂上一个具体样本的标签（trace id），于是「这条曲线为什么跳」可以直接点开那条 trace。关键在于它不增加序列基数：trace id 只存在于 exemplar 里，不会变成一个 label 值把 cardinality 炸掉，这也是它能塞进 Prometheus 的 TSDB 而不破坏现有模型的原因。

随后，软件开发工程师 Annanay Agarwal 概述了 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text)，我们新的分布式追踪后端。他描述了 Grafana Labs 典型的排障流程：告警 → 展示整体健康状况的 Grafana dashboard → 在 Explore 里做即席查询（错误率、延迟等）→ Loki 里的日志聚合视图 → 分布式追踪视图 → 修复。但追踪存在几处局限：采样会丢掉有价值的数据；存储成本高（这又把很多组织推向采样）；追踪后端运维复杂；搜索能力有限。所以，带着「让 trace 存储变简单」这个目标，Agarwal 说，Grafana Labs 做出了 Tempo——一个横向可扩展、面向高吞吐、多租户的追踪后端，成本可控且易于运维。Tempo 的依赖极少，并且用对象存储为生产负载省钱。

Tempo 通过 Grafana 新的 Tempo 数据源、Prometheus exemplars 和 Loki 的 LogQL v2 与既有可观测性工具集成。使用一致的元数据，让在指标、日志、trace 之间切换变得容易。在演示之后，Agarwal 指出 Tempo 代表的是一种思维方式的转变：「不是所有存储都需要索引一切。我们可以把 trace id 记进日志，或者在应用里插桩记录 exemplars 并存进 Prometheus。这样我们就不用一遍又一遍地重复索引同一份元数据。我们可以通过日志和指标来查询、过滤、发现 trace，然后在 Tempo 这样的键值存储里查看它们。」

![Tempo 的查找模型：trace id 由 exemplar 和日志携带，Tempo 本身不建全量索引，只按 id 去对象存储取那段 trace。](/images/posts/grafana/536-observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc/01-tempo-trace-lookup.svg)

最后，前端工程师 Zoltán Bedi 讲了 Grafana 里的追踪支持——通过与 Jaeger、Zipkin、Tempo 和 AWS X-Ray 集成。他演示了 Grafana 7.0 中的 trace viewer，展示了「日志到 trace」「trace 到日志」（尚未进入生产）以及「指标到 trace」这三类集成。

你可以[在这里](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=in-text)点播观看完整演讲。（我们正在恢复这场演讲的 Q&A 部分，请稍后再回来查看更新。）想了解更多 Grafana Tempo 的内容，可以读[这篇发布公告](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text)。

## [MinecraftNOC：虚拟世界里的真实网络监控](https://grafana.com/go/observabilitycon/2020/minecraft-noc-virtual-world-real-network-monitoring/?pg=blog&plcmt=in-text)

第三天的收官，是 The OpenNMS Group 的工程副总裁 Zoë Knox 分享她称之为「最酷、大概也是最不实用的一种网络观测方式」——在一个 Minecraft NOC 里！OpenNMS 是一个开源的企业级网络监控应用平台，它把 Grafana 作为可观测性战略的关键一环。今年早些时候，这家组织的线下大会不得不改为线上，于是团队决定用一个建在 Minecraft 里的虚拟运维中心，给分散各地的运维团队带来一点「虚拟的亲近感」。借助一个[利用 Grafana 与 OpenNMS 的 Minecraft 插件](https://github.com/mszoek/MinecraftNOC)，他们把真实的实时监控数据接进了 Minecraft，并在这座 Minecraft 世界里的 NOC 中展示 Grafana dashboard。Knox 展示了他们是怎么做的，并带着大家参观了这个 Minecraft NOC。

如果你错过了这场有趣的演讲，一定要[在这里](https://grafana.com/go/observabilitycon/2020/minecraft-noc-virtual-world-real-network-monitoring/?pg=blog&plcmt=in-text)点播回看。

## 今天的场次

- 16:00 UTC [可观测性的未来](https://grafana.com/go/observabilitycon/2020/panel-future-of-observability/?pg=blog&plcmt=in-text) 在这场圆桌讨论中，来自 Grafana Labs、Honeycomb、Datadog 和 Lightstep 的专家将聊聊哪些趋势会影响可观测性的未来。
- 17:00 UTC [Chaos Engineering × 可观测性：暴露未知](https://grafana.com/go/observabilitycon/2020/chaos-engineering-x-observability-exposing-the-unknowns/?pg=blog&plcmt=in-text) Gremlin 的 Jacob Plique 将展示如何用 Chaos Engineering 改进你的 Grafana 基础设施监控 dashboard。
- 17:40 UTC [闭幕场](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=in-text)

别忘了，在大会期间你可以通过 Slack 与 Grafana 社区交流，并获取 Grafana Labs 团队的最新消息。加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=observabilitycon-day-3-recap-whats-new-in-loki-2-0-tracing-made-easy-with-tempo-observability-at-the-financial-times-and-a-minecraft-noc&plcmt=in-text) 工作区，进入 [#observabilitycon](https://raintank-corp.slack.com/archives/C01849PPLDA) 频道。

---

## 总结

- **Loki 2.0 的重心是「查询时计算」**：转换、规范化、PromQL 风格告警全都发生在读取路径上，写入端仍然只负责存原始日志，这也是它敢把索引一起塞进对象存储的前提。
- **single store Loki 的意义在运维面**：从「日志 + 独立索引库」变成「一个对象存储桶」，省下的是第二套系统的容量规划与故障处理，代价是索引 compaction 与查询侧缓存。
- **exemplar 是打通指标与 trace 的最低成本桥梁**：它在不增加时间序列基数的前提下携带 trace id，让 Grafana 里从一条曲线直接跳到一条 trace 成为可能。
- **Tempo 用「不索引」换规模**：既然 trace id 已经在 metrics 和 logs 里，重复建一套全量倒排索引就是纯浪费；这条思路的边界是「你必须有别的途径先拿到 trace id」。
- **当天的能力还有缺口**：Prometheus 的 exemplar 支持卡在 PR #6635，Grafana 的「trace 到日志」也还没进生产，跨信号关联在 2020 年 10 月仍是半成品。
- 一句话：这一天画出了 Grafana 可观测性栈的骨架——日志用 Loki、追踪用 Tempo、关联靠 exemplar 与统一元数据。
