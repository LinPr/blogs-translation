# timeShift（GrafanaBuzz，周报）第 63 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 63
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-63/
> 发布日期：2018-10-06

---

## 核心要点

- 5.3.0-beta3 只修了三个问题，其中最关键的是 #13492：多实例部署时告警提醒（alert reminders）的去重失效，会重复发通知。
- 另外两个修复是 Stackdriver 缺失 `ngInject`（#13511）与权限选择器损坏（#13507），都属于 beta 阶段的回归修补。
- 稳定版 5.2.4 保持不变，官方明确表示 5.3 稳定版将在下周发布。
- 本周一下发了 7 个插件动作：3 个新插件（Dark Sky 数据源、Statusmap 面板、Annotation List 面板）+ 4 个更新（Datadog、Splunk、Trend/Alarm Box、Akumuli）。
- 本期新增了「每周推文」栏目，Torkel 透露上个月有 39 位贡献者，Grafana v6.0 计划在 GrafanaCon LA 2019 发布。

## 导读

这是 timeShift 第 63 期，处在 5.3 正式版发布前的最后一周，所以版本段落价值不大——三个修复都是小问题，但其中「多实例下告警提醒去重失效」值得单独看，它暴露了提醒功能在 HA 场景下的实现难点。真正有信息量的是插件段落，七个插件里 Annotation List 面板和 Statusmap 面板分别补上了「按事件跳转」和「多序列同图」两个长期缺口。活动预告新增了 InfluxDays 2018 的 Flux 演讲，与上周 KubeCon 的路线图预告连起来看，能看出 Grafana 当时在数据源广度上的推进方向。读完你能了解 5.3 定版前的最后修补点，以及插件生态在 2018 年 10 月初的实际覆盖范围。

---

### 欢迎来到 TimeShift

本周我们发布了 Grafana 5.3.0beta-3，为下周应当就能提供的稳定版做准备。除了新 beta 的细节，我们还有大量新增与更新的插件，以及每周一次的互联网 Grafana 相关文章汇总。

**别忘了抢 GrafanaCon 的[早鸟票](https://grafanacon.org)，售完即止！** 另外，CFP 将在不到两周后关闭，别拖到最后一刻才提交演讲。如果你的演讲被选中，我们会免掉你的门票，或退还你已经购买的那张。我们已经收到一些很好的提案，但继续投！更多信息见 [grafanacon.org](https://grafanacon.org)。

知道有适合后续某期的文章？[联系我们](mailto:hello@grafana.com)！

祝你阅读愉快！

**GrafanaCon LA**：早鸟票现已开售。2019 年 2 月 25–26 日，加州洛杉矶，两天演讲全部围绕 Grafana 与开源监控生态。立即购票。

#### 最新稳定版：Grafana 5.2.4

**Bug 修复**

- GrafanaCli：修复 `grafana-cli install plugin` 因源返回损坏的 http 响应而报错的问题。修复 #13079

查看 Grafana v5.2.4 的全部新内容。

**立即下载 Grafana 5.2.4**

#### 最新 beta 版：Grafana 5.3.0-beta3

**主要新特性**

- Stackdriver：修复缺失的 `ngInject` #13511
- 权限：修复损坏的权限选择器 #13507
- 告警：多实例部署时，告警提醒的去重未按预期工作 #13492

**立即下载 Grafana 5.3.0-beta3**

> 💡 **译注**：#13492 值得单独解释。告警提醒的实现方式是「到点就查一遍当前有哪些告警处于触发状态，然后给配置了提醒的通知渠道发消息」。在单实例里这没问题；但 Grafana 当时的 HA 部署是多个实例共享同一个数据库、各自跑 scheduler，每个实例都会独立算出「该发提醒了」，于是同一个告警被重复推送 N 次（N = 实例数）。去重必须落在共享存储上（比如给每条提醒记一个 last-sent 时间戳并用事务抢占），而不能放在进程内存里。这也解释了为什么「提醒」这种看似简单的功能，在从单机走向 HA 时会变成分布式一致性问题。

#### 博客圈精选

[**如何在 Red Hat OpenShift 中采集与展示指标**](https://www.redhat.com/en/blog/how-gather-and-display-metrics-red-hat-openshift)：学习如何在 Red Hat OpenShift 上用 Apache Spark Metrics 与 Prometheus 采集指标，并在 Grafana 中展示。

[**可观测性的支柱**](https://tasdikrahman.me/2018/10/01/pillars-of-observability/)：这是即将推出的系列文章的第一篇，作为可观测性及其含义的入门介绍。本文讨论了 metrics、logs、tracing 以及各自常见的解决方案。

[**实验 #1 —— 迁移到 Grafana/InfluxDB**](https://blog.abc-arbitrage.com/2018/09/28/lab-1-migrating-to-grafana-influxdb/)：在从单体架构转向面向服务的架构的过程中，ABC Arbitrage 也需要一个监控工具来采集和汇报应用指标。本文梳理了他们为搭建新监控栈所做的各项决策。

[**用 Mosquitto、AWS Kinesis 与 InfluxDB 做 IoT 数据的实时分析**](https://velotio.com/blog/2018/9/26/real-time-analytics-for-iot-data-using-mosquitto-aws-kinesis-and-influxdb)：IoT 设备会产生大量数据。本文介绍如何用常见的开源组件搭一条数据管道，并从这些数据中获得可执行的洞见。

#### Grafana 插件更新

本周发布了大量新插件与插件更新，其中包括对我们两款[高级插件](https://grafana.com/plugins?premium=1)的更新。要更新自建 Grafana 中的任意插件，使用 grafana-cli 工具；Hosted Grafana 则可一键更新。

**新插件**

**Dark Sky Datasource** —— 这款新数据源插件让你可以在 Grafana 中绘制 Dark Sky 天气服务的历史天气状况与预报数据。

安装

**Statusmap Panel** —— 新的 Statusmap 面板插件让你可以在一个面板里可视化多条时间序列。该面板有几种显示模式。离散（Discrete）模式允许你把离散值映射到颜色。不透明度（opacity）模式与光谱（spectrum）模式则类似 heatmap 面板。

安装

**Annotation List Panel** —— 这款新面板以表格形式展示 Grafana 的用户注解。列表中的注解可以点击，会跳转到该注解所属的面板与时间范围。如果你想对发生过的事件有个总览、并能快速跳到对应事件，这会非常有用。

安装

**已更新高级插件**

**Datadog Datasource** —— Datadog 数据源的最新版本新增了一些函数支持。单指标算术允许你把指标值乘以一个数（例如 `value * 100`）。以下三个函数现在也受支持：

- 算术 → Log10 函数
- 平滑 → Auto Smoother
- 回归 → Trend Line

安装

**Splunk Datasource** —— Splunk 数据源修复了 Grafana 中相对日期范围的一个 bug。「昨天」「上周」这类日期范围现在应当始终可用。

安装

**已更新插件**

**Trend Box 与 Alarm Box** —— Trend Box 与 Alarm Box 两个面板都修复了 Grafana 5.x 下的一个视觉 bug。

安装 Trend Box
安装 Alarm Box

**Akumuli Datasource** —— Akumuli 数据源最新版本包含一个新特性与一个 bug 修复。新特性是支持 `interval` 类型的模板变量，可用于 Downsample 控件。

使用 Top N 特性的查询现在在配合别名（格式化图例键）时也能正常工作。

安装

#### 我们在招人！

Grafana Labs 又开放了新职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**All Things Open 2018 | 北卡罗来纳州罗利 - 2018 年 10 月 21–23 日**

Tom Wilkie：RED 方法——如何为你的服务做插桩 —— RED 方法定义了架构中每个微服务都该测量的三个关键指标；它受 Brendan Gregg 的 USE 方法启发，给开发者一套可复用、可重复的插桩与建 dashboard 模板。

在这场演讲里我们会讨论应用插桩的几种模式、各自适用与不适用的场景，以及如何用 Prometheus 实现。我们会覆盖 Google 的 Four Golden Signals、RED 方法、USE 方法和 Dye Testing。也会讨论为什么一致性是降低认知负荷的重要手段。最后会讲这些方法的局限，以及能怎么弥补。

**OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日**

David Kaltschmidt：日志即将来到 Grafana —— Grafana 是一个开源 dashboard 平台，专注把时间序列数据画成漂亮的图。现在我们正在加入在 Grafana 内直接查看日志的能力。支持日志聚合让 Grafana 成为更好的故障响应工具：先用指标图把问题范围圈出来，然后无缝切过去查看和搜索相关日志，从而更好地理解问题发生时软件在做什么。演讲主体会展示如何部署支撑这套完整体验的各个部件。此外我还会展示 Grafana 在创建 dashboard 和维护其配置方面的最新特性。最后 10–15 分钟留给 Q&A。

**InfluxDays 2018 | 旧金山 - 2018 年 11 月 7–8 日**

Matt Toback：为 Flux 优化 Grafana 平台 —— Flux 是 InfluxData 新的数据脚本语言（原 IFQL），为分析型与数据科学型查询大幅加速。Matt 会快速过一遍该语言的特性，以及一套可用部署涉及的所有活动部件。Grafana 是开源 dashboard 方案，与 Flux 一样热衷于分析与数据科学。因此我们非常兴奋地展示 Grafana 内新增的 Flux 支持，以及几个能把你的数据榨出最大价值的常见分析场景。

在这场演讲中，来自 Grafana Labs 的 Matt Toback 会分享他们在 Grafana 中 Flux builder 上的最新进展。

**KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日**

David Kaltschmidt：用 Grafana 走通完整可观测性的开源路径 —— Grafana 正在「走下墙」。为了让它更适合交互式调试，David 和他的团队已经打通了可观测性的两大支柱——指标与日志。他们目前正在补齐 tracing，以完成整套故障响应体验。这一切都是为了把被 page 之后那关键的几分钟里切换上下文的成本降到最低。

这场演讲会演示我们用来把数据关联起来的各种方法。指标由 [Prometheus](https://grafana.com/oss/prometheus/) 提供。借助它的 histogram，可以提取请求延迟，用来给 Jaeger 的每个 tracing span 提供信息。Grafana 还会确保日志聚合系统的每一行都带上 span 与 trace ID，反过来也一样：把被记录的值关联到 span 上。

David 会展示这些开源部件应该如何部署，才能获得完整可观测性、并且是在一种能省下宝贵几分钟的顺手体验里。

我们也是 Cloud Native Computing Foundation 旗舰会议的骄傲赞助商。与 Kubernetes、Prometheus、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，让社区聚在一起四天，共同推进云原生计算的教育与进步。

**每周推文**

我们每周都会翻遍 Twitter，找一条有趣或漂亮的 dashboard／监控相关推文展示出来！#monitoringLove

> @grafana 项目最近成长了很多。核心与外部贡献者都是。上个月有 39 位贡献者！很期待开始 Grafana v6.0 的工作，将在 GrafanaCon LA 2019 发布！—— Torkel Ödegaard (@torkelo) 2018 年 10 月 3 日

我们为 Grafana 开源社区感到非常骄傲。谢谢各位！！

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user)。

## 总结

- 本期真正有价值的一条是 #13492：告警提醒在多实例下重复发送，说明「提醒去重」必须依赖共享存储而不是进程内状态，自建 HA Grafana 的团队在 5.3 早期版本上应当核对通知渠道的重复发送情况。
- 5.3.0-beta3 的三个修复（`ngInject`、权限选择器、提醒去重）都是回归问题，没有新特性，说明 beta 阶段已进入收尾。
- 插件段落信息密度最高：Annotation List 面板把 annotation 从「图上的标记」变成「可导航的事件索引」，这是当时 Grafana 相对其他 dashboard 工具的一个差异化能力。
- Statusmap 面板的离散/不透明度/光谱三种模式，本质是把 heatmap 的表达力扩展到「状态类」而非「数值类」序列，适合服务健康度这类枚举值场景。
- 活动段落里 InfluxDays 与 KubeCon 两场演讲标题连起来看，就是 Grafana 2018 年底的两条主线：扩大数据源覆盖（Flux、Stackdriver）与打通三支柱（metrics/logs/tracing）。
