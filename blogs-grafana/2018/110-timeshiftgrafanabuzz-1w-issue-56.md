# timeShift（GrafanaBuzz，周报）第 56 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 56
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-56/
> 发布日期：2018-08-11

---

## 核心要点

- Prometheus 于 2018 年 8 月 9 日正式从 CNCF 孵化阶段毕业，成为毕业项目；当周 PromCon 2018 在慕尼黑举办，Grafana Labs 是赞助方兼演讲方。
- Tom Wilkie 的 Monitoring Mixins 演讲与 David Kaltschmidt 的 Explore UI 演讲都已公开幻灯片，后者还附了演讲视频的时间戳跳转链接。
- 插件侧本周两新一更：WindRose Panel（风向玫瑰图）、LinkSmart SensorThings Data Source（实现 OGC SensorThings API，可与 Worldmap 面板配合）、Clickhouse Data Source 新增 annotation 查询与 `$from`、`$to` 两个模板宏。
- Explore UI 在此时仍是 pre-alpha，官方明确说明还有大量功能待补——它正是后来 Grafana 排障主入口的雏形。
- 博客圈六篇覆盖 TimescaleDB + Prometheus 监控 CockroachDB、Fortnite 每分钟 9200 万事件的管道、Kubernetes 成本 dashboard、Uber 的 M3 等主题。
- 活动清单四场：London Hashicorp User Group、InfluxData 网络研讨会、2018 Sensu Summit、CloudNative London 2018。

## 导读

这是 timeShift 周报第 56 期，也是 Prometheus 毕业的那一周。对读者最有用的是两场 PromCon 演讲的幻灯片与视频入口：Monitoring Mixins 讲的是怎么用 Jsonnet 把 dashboard、告警、exporter 打成一个可复用的包，Explore UI 讲的是「收到告警后怎么在不弄坏 dashboard 的前提下临时深挖」。插件部分 Clickhouse 数据源的 `$from`、`$to` 宏与 annotation 查询是实操细节。读完你能拿到 2018 年 Prometheus 生态的定位坐标，也能判断 Explore UI 在当时是否值得开。

---

### 欢迎回到 TimeShift

[PromCon](http://promcon.io) 本周在德国慕尼黑举办，Grafana Labs 很荣幸既赞助又在这场出色的会议上演讲。如果你没能到场，可以看[录制好的直播](https://promcon.io/2018-munich/stream/)，并在下面的博客汇总里下载幻灯片。左起：Tom Wilkie 与 David Kaltschmidt 正在为演讲做准备。

我们还想祝贺 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-56&plcmt=in-text) 项目从孵化阶段进入[毕业](https://www.cncf.io/announcement/2018/08/09/prometheus-graduates/)，成为 CNCF 的正式项目！

希望你喜欢本周的文章与插件更新汇总。如果你看到某篇文章适合放进后续的 TimeShift，请[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版：Grafana 5.2.2

```
    Bug Fixes

        Prometheus: Fix graph panel bar width issue in aligned Prometheus queries #12379
        Dashboard: Dashboard links not updated when changing variables #12506
        Postgres/MySQL/MSSQL: Fix connection leak #12636 #9827
        Plugins: Fix loading of external plugins #12551
        Dashboard: Remove unwanted scrollbars in embedded panels #12589
        Prometheus: Prevent error using $__interval_ms in query #12533, thx @mtanda

        See everything new in Grafana v5.2.2.

    Download Grafana 5.2.2 Now
```

#### 博客圈精选

[**David Kaltschmidt：在 Grafana 里探索你的 Prometheus 数据**](https://www.slideshare.net/grafana/explore-your-prometheus-data-in-grafana-promcon-2018)：David 一直在不知疲倦地开发 Grafana 新的 Explore UI。视频一出来我们就会链过去，不过现在他已经放出了幻灯片，你可以了解它，并看看如何在最新版本里开启这个特性试一试。

[**Tom Wilkie：Prometheus Monitoring Mixins——用 Jsonnet 把 dashboard、告警与 exporter 打包在一起**](https://www.slideshare.net/grafana/promcon2018-prometheus-monitoring-mixins-using-jsonnet-to-package-together-dashboards-alerts-and-exporters)：Tom 讨论了一种用 Jsonnet 打包与部署「Monitoring Mixins」的技术——dashboard、告警定义与 exporter 的可扩展、可定制的组合。这项技术让你可以把最佳实践的监控配置与代码一起发布，用户则可以直接消费、定制并保持更新。另外也可以看他的[演讲视频](https://youtu.be/VvJx0WTiGcA?t=7570)。

[**用 TimescaleDB + Prometheus 监控与排障 CockroachDB**](https://medium.com/learning-with-diagrams/using-timescaledb-prometheus-to-monitor-and-troubleshoot-cockroachdb-1b1de10061)：刚加入 Timescale 团队的 Diana 概述了如何把四种开源技术组合成一个强大的监控栈，并给了一份把所有东西搭起来的高层教程。

[**走进 Fortnite 的巨型数据分析管道**](https://www.datanami.com/2018/07/31/inside-fortnites-massive-data-analytics-pipeline/)：Fortnite 是一款真正意义上的巨型 MMOG，用户超过 1.25 亿，遍布全球。但把服务器、数据库与数据管道拼起来以处理每分钟 9200 万事件，绝非小事。这篇文章梳理了他们的系统、他们如何让系统持续运行，以及他们未来想优化什么。

[**管理你在 Kubernetes 上的成本**](https://karlstoney.com/2018/07/07/managing-your-costs-on-kubernetes/)：在讨论迁移到公有云方案时，成本往往是一个因素。当资源上不封顶时，你的月账单就有捅破平流层的风险。这篇文章展示了如何用 Prometheus、Grafana 与 Kubernetes 做一个 dashboard，帮你更好地可视化应用的各项成本。

[**M3：Uber 开源的、面向 Prometheus 的大规模指标平台**](https://eng.uber.com/m3/)：Uber 纽约可观测性团队的资深软件工程师 Rob Skillington 深入剖析了 M3——他们过去几年一直在做的指标平台。事实上，在 2015 年我们第一届 GrafanaCon 上，Matt Mihic 就做过一场关于 M3 的[演讲](https://www.youtube.com/watch?v=89H48IwFeV4)。

[**NetEye 3.14 与 NetEye 4.2 发布说明**](https://www.neteye-blog.com/2018/08/neteye-3-14-and-neteye-4-2-release-notes/)：Würth Phoenix 的 NetEye 统一监控解决方案发布了最新版本，其中包含 Grafana 5，让你能用上新的 dashboard 布局引擎、folder、provisioning 等功能。

**GrafanaCon LA — CFP 现已开放！** 2019 年 2 月 25–26 日来加州洛杉矶，和我们一起度过两天聚焦 Grafana 与开源监控生态的演讲。今天就提交你的 CFP。

#### Grafana 插件更新

本周有两个新面板要展示，另外 Clickhouse 数据源插件有一个更新。我们把插件的更新做得很简单——自建 Grafana 用 grafana-cli 工具，Hosted Grafana 在 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-56&plcmt=in-text) 上一键更新。

```
            NEW PLUGIN

            WindRose Panel - This new panel was developed in a joint effort as part of a research project in Taiwan. A wind rose is a graphic tool used by meteorologists to give a view of how wind speed and direction are distributed at a location.

            Install

            NEW PLUGIN

            LinkSmart SensorThings Data Source - This is a new panel that works with any server that implements the OGC SensorThings API. The SensorThings API is a standard for connecting IoT devices, data and applications over the web. An exciting feature of this is the ability to easily integrate into existing Spatial Data Infrastructures (SDI) or Geographic Information Systems (GIS) and means this data source works well with the Worldmap panel.

            Check out their live demo dashboard to see what this data source can do.

            Install

            UPDATED PLUGIN

            Clickhouse Data Source - The Clickhouse plugin is being continually improved and the latest release now has support for annotation queries.

            Another new feature is the addition of two new macros: $from and $to that can be used in templating queries. If you are using Grafana's provisioning feature there is now a config example included in the readme for the Clickhouse plugin.

            Install
```

> 💡 **译注**：Clickhouse 插件的 `$from`、`$to` 宏解决的是模板变量里没法写时间范围的问题。Grafana 内置了 `$__from`/`$__to`，但语义是「整张 dashboard 的时间范围」，而 ClickHouse 插件这组宏是让 SQL 里的模板查询（比如给变量取候选值的那条 query）也能被时间范围约束——否则一个下拉框每次刷新都要全表扫描，在 ClickHouse 这种列存上代价极高。至于 annotation 查询：它把 ClickHouse 里的事件表接到 dashboard 的时间轴上做标注，这是把「发布记录 / 变更单」叠到指标曲线上最省事的做法，排障时能直接看出哪次变更引发了抖动。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 哈利路亚！@grafana 让试用 PromQL 查询变得更容易了。可以选择 metrics、alerts、recording rules 等的下拉列表。会给出修正建议。告诉你上次用这条查询是什么时候。还会建议 label。支持分屏，一张图里放多条查询 😍😍😍 #promcon2018 pic.twitter.com/LYgBvtxuGa —— Emily Labram (@emilylabram) 2018 年 8 月 10 日

很高兴听到你对新的 Explore UI 感到兴奋。它还是 pre-alpha，后面还有大量内容要来！

#### 我们在招人！

我们为 Grafana Labs 新增了开放职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**London Hashicorp User Group | 英国伦敦 - 2018 年 8 月 14 日**

- **Tom Wilkie：用 Prometheus 监控 Hashistack** —— Prometheus 已经成为云原生应用事实上的监控系统，但有一段时间它被 Hashistack 冷落，后者更青睐更传统的技术。这一切正在改变：Hashicorp 的项目开始以 Prometheus 原生格式导出指标，也有很多 exporter 来填补这段空白。

  这场演讲里 Tom 会简要介绍 Prometheus，展示如何把所有部件拼起来，并给出一些关于该监控什么、该对什么告警的建议。

**如何使用开源项目做性能监控 | 网络研讨会 - 2018 年 8 月 15 日 - 美东时间下午 1 点**

看看你如何用五个最流行的开源项目——InfluxDB、Telegraf、Chronograf、Kapacitor 与 Grafana——更快、更简单、可扩展地对你的基础设施、应用与云做性能监控。在这场网络研讨会上，来自 Grafana 的 Leonard Gram 与来自 InfluxData 的 Margo Schaedel 会一步步指导你，从下载与配置，到采集指标、构建 dashboard 与告警。

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

- **Brian Gann：Grafana 的 Sensu 插件** —— Brian 会在 8 月 22 日演示 Grafana 新的 Sensu 插件，并在 23 日主持一场 30 分钟的 Grafana 教程！

我们很自豪赞助今年的 Sensu Summit！来波特兰过夏天，向监控领域最敏锐的运维工程师们学一手！

**CloudNative London 2018 | 英国伦敦 - 2018 年 9 月 26–28 日**

- **Tom Wilkie：用 Prometheus 监控 Kubernetes** —— 这场演讲里 Tom 会拆解一套可用的 Prometheus-on-Kubernetes 监控系统的所有活动部件，包括 kube-state-metrics、node-exporter、cAdvisor 与 Grafana。你会了解到搭起这套系统的几种方式：手工方式、用 CoreOS 的 Prometheus Operator，或者用 Prometheus Ksonnet Mixin。

  Tom 还会分享一些把小技巧榨干 Prometheus 监控的小贴士，包括常见坑和到底该对什么告警。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_56&pg=timeshiftgrafanabuzz-1w-issue-56&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_56&pg=timeshiftgrafanabuzz-1w-issue-56&plcmt=in-text)。

## 总结

- Prometheus 在 2018 年 8 月 9 日毕业，是这一年云原生监控的分水岭；此后「Prometheus 格式」成为事实标准，本文提到的 Hashicorp 各项目转为原生导出指标就是直接后果。
- Monitoring Mixins 的思路值得记住：把 dashboard、告警规则与 exporter 配置当成一个可版本化的软件包发布，而不是散落的 JSON 片段——这也是后来 Grafana 生态里 jsonnet/kubernetes-mixin 一路演化的起点。
- Explore UI 在本期还是 pre-alpha，官方亲口承认「还有大量内容要来」。看到「开启特性试一试」这类措辞时要注意它只是 feature flag，不要放进生产值班流程。
- 插件部分两条信息最有价值：ClickHouse 的 `$from`/`$to` 宏避免了模板查询全表扫描，annotation 查询把变更记录叠到指标曲线上，是排障时最省事的关联手段。
- 博客圈里 Fortnite「每分钟 9200 万事件」与 Uber M3 这两篇讲的其实是同一个问题：单机 Prometheus 撑不住这种量级，必须走分片或专用指标平台。
