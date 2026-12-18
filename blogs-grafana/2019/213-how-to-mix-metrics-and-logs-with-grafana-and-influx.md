# 用 Grafana 与 Influx 混合查看指标和日志

> 原文标题：How to Mix Metrics and Logs with Grafana and Influx
> 原文链接：https://grafana.com/blog/how-to-mix-metrics-and-logs-with-grafana-and-influx/
> 发布日期：2019-06-28

---

## 核心要点

- Grafana 的定位在变：从「通用 dashboard 工具」转向「开发者的可观测性平台」，Explore 模式（v6.0 起）是这条路线上的第一个具体产物。
- Explore 与 dashboard 的关键差别是不改 dashboard、直接改查询，正好对上 DevOps「从告警下钻到根因」的动作。
- InfluxDB 除了数值还能存字符串，所以日志可以直接写进时序库，不必再引入第二套日志系统；模型是 measurement=`logs`、value=`message`、其余全部塞进 tag。
- 日志入 Influx 有三条路径：node.js 客户端库走 API、Telegraf 的 Logparser 插件 tail 文件、Fluentd 转发。
- Explore 的日志视图（6.3 发布，兼容 Influx 1.7 与随后的 2.0）提供标签过滤、浏览器内分析（默认加载 1000 行）、本地抽取、去重、多查询行。
- split view 目前只靠时间范围把两条查询绑在一起；未来切到日志查询时会保留 tag，让「Europe」这类标签跟着一起过去。

## 导读

这篇是 Grafana Labs UX 负责人 David Kaltschmidt 在 2019 InfluxDays London 的演讲整理，回答的是「指标和日志该怎么在同一个界面里一起看」。它的结论在当年相当激进：日志不一定要进 Loki 或 Elasticsearch，InfluxDB 的字符串字段就够用，只要用 tag 把日志流切分开。文章最有价值的部分不是功能罗列，而是它把「排障是一条下钻链路」这件事讲清楚了——从告警到 dashboard，从改查询到翻日志，每一步都需要工具不打断上下文。读完你能拿到一套在 InfluxDB 上做轻量日志聚合的具体模型，以及一套判断「什么时候该上独立日志系统」的边界。

---

是时候不再把 Grafana 当成一个通用 dashboard 工具了。

"Grafana Labs 正在朝着开发者可观测性平台的方向演进，以支撑你们经典的 DevOps 使用场景，"Grafana Labs 的 UX 负责人 David Kaltschmidt 在 2019 年伦敦 [InfluxDays 大会](https://influxdays.com/london-2019/)的[一场演讲](https://youtu.be/2J-fRbBYdB0)中说。

在继续支持 Influx、更多数据源以及三大云厂商的同时，Grafana Labs 也在专门围绕 DevOps 来开发新功能。

一个例子是新的 [Explore](https://grafana.com/docs/features/explore/?pg=how-to-mix-metrics-and-logs-with-grafana-and-influx&plcmt=in-text) 模式，它在 Grafana [6.0 版](https://grafana.com/docs/guides/whats-new-in-v6-0/?pg=how-to-mix-metrics-and-logs-with-grafana-and-influx&plcmt=in-text)及[以上](https://grafana.com/blog/2019/05/22/grafana-v6.2-released/?pg=how-to-mix-metrics-and-logs-with-grafana-and-influx&plcmt=in-text)可用。这是对「通过 Grafana 查看 Influx 数据」时已有的 dashboard 面板编辑体验的补充。

"如果你不想被各种面板编辑的可视化样式干扰，可以切到 Explore 模式，由它接管查询。在那里你可以随便改查询，而不用担心把 dashboard 改坏，"Kaltschmidt 解释道。

"这正好支撑 DevOps 那套故事：你只想再往下钻一点、改几个查询来搞清楚问题——而且它用的是同一套 query builder，"他说。

下面 Kaltschmidt 梳理了 Grafana Labs 在 Explore 工作流里，为 Influx 数据源同时可视化指标和日志所做的支持。

## 为什么日志聚合很重要

排障过程是一条大家都很熟的路径：从一条告警开始，工程师被带到各个 dashboard。然后他试着改查询、往下钻，直到发现哪个进程或哪台服务器可能是根因。最后是深挖日志，试图找出「到底哪里出了问题」的更多细节。

日志是这个过程的核心——尤其对那些手上根本没有 dashboard 或指标的工程师而言。对他们来说，日志可能是调查一条告警的唯一手段。

这就是日志聚合系统重要的原因。如果日志只是躺在某台机器上，"那机器没了怎么办？"Kaltschmidt 说。"日志也就跟着没了。这就是为什么需要一个中心位置来存日志、需要一套日志聚合系统，这是最主要的原因之一。"

> 💡 **译注**：为什么把日志塞进时序库在 2019 年是个合理选择？因为排障要的往往不是全文检索，而是「最近一小时、这台机器、这个文件」的精确切片，而这正是时序库的强项。代价是 tag 基数：如果把 UUID、请求 ID 这类高基数字段当 tag，series 数量会指数级膨胀（这也是后来 Loki 只索引 label、不索引日志内容的理由）。反过来，如果只把日志内容留在 value 字段，检索就只能靠扫描。

## Influx 怎么处理日志

与大多数时序数据库不同，InfluxDB 允许用户既存数值也存字符串（文本）值。"我们把这项能力用在日志上，结果发现非常好用，"Kaltschmidt 说。此外他补充，这样就不必再引入第二套系统来存日志，从而避免多一层运维复杂度。

但下一个问题是：怎么把 Influx 的范式与「隔离日志流、正确打 tag 与 label」的需求结合起来？

没有这个能力，日志往往被聚到一个地方，"最后你就得到一大堆信息，"Kaltschmidt 说。"然后你事后想回看数据，只有一条长长的消息流。想从中找出那条能告诉你出了什么问题的消息，会非常痛苦。"

*（原文此处配图：Slide 14）*

Kaltschmidt 给出了一套 Influx 里的日志流模型：用 `logs` 作为 measurement，把 `message` 作为 value 写入。"这样一来，tag 就真正给了我们隔离日志流的灵活性。可以按数据中心、按主机、按文件名，随你喜欢，"Kaltschmidt 说。

最终，工程师可以用 tag 过滤掉不需要的日志，把注意力严格集中在有助于定位问题的那部分上。

下图是这个日志模型在 InfluxDB 里的层次：同一个 measurement 下，field 承担「存什么」，tag 承担「按什么切」：

![同一个 measurement 名下，数值字段给指标用、字符串字段给日志用；tag（datacenter / host / filename）既是索引也是切片维度，查询时先靠它把数据范围缩小，再决定看曲线还是看消息。](/images/posts/grafana/213-how-to-mix-metrics-and-logs-with-grafana-and-influx/01-layers.svg)

## 怎么把日志送进 Influx？

把日志写进 Influx 有三条路。

第一，Influx 有 API，也就是一个 node.js 客户端库。

*（原文此处配图：Slide 15）*

但有时候这种「用代码生成日志」的方式对某个组织并不适用。另一个选择是用 [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/)——一个插件驱动、用于采集和上报指标的服务器 agent，它可以通过一个叫 Logparser 的 input 插件来 tail 日志或文件。

"这样我就能确保最终拿到的是我之后在 Grafana 里可以消费的数据格式，"Kaltschmidt 说。

*（原文此处配图：Slide 16）*

第三条路，Kaltschmidt 说，"是我在网上找到的"。如果你的环境里已经在各个节点上跑了搜索类日志守护进程，那 [Fluentd](https://www.fluentd.org/) 也可以作为把日志数据写入 Influx 的一个选项。

*（原文此处配图：Slide 17）*

## 怎么用 Grafana 探索日志数据

在 Grafana 的 [Explore](https://grafana.com/docs/features/explore/?pg=how-to-mix-metrics-and-logs-with-grafana-and-influx&plcmt=in-text) 模式里，nightly build 中已经有一个新的日志查询视图，它会在 6.3 版发布，兼容 Influx 1.7，并很快支持 Influx 2.0。

Explore 的新特性包括：1. **基于 tag 的过滤**：例如选中「logs message」后，你能看到可用于按日志文件过滤的 tag。2. **浏览器内分析**：默认情况下 Explore 会加载 1000 行结果，"我们认为这个数据量足够做简单分布分析，比如看 key-value 对的分布"。3. **本地级抽取**。4. **去重**。5. **多查询行**：可以把多个不同日志文件的查询放在同一个结果集里。

*（原文此处配图：Slide 19）*

"Explore 里我最兴奋的功能其实是 split view，"Kaltschmidt 说。

在 Explore 里，用户从一条指标查询开始。点击 "split" 后屏幕一分为二，并复制这条查询，于是你在分屏视图里有了两条相同的查询。现在一条可以专门看指标，另一条切到日志，这样"你真的可以把它们并排看"，Kaltschmidt 说。

目前唯一把两条分屏查询关联起来的是选中的时间范围（比如最近一小时，或者下例中的最近六小时）。

未来针对 InfluxDB 与 Explore，从指标查询切到日志查询时，tag 会被保留下来，从而把两条查询也关联起来。也就是说，如果一条指标查询带着 "Europe" 这个 tag，用户切到日志时，它会保留该 tag，并用 "Europe" 去查日志。

*（原文此处配图：Slide 20）*

想看 Grafana 与 Influx 配合做日志监控的演示，点[这里](https://youtu.be/2J-fRbBYdB0?t=835)。

下图是 split view 里两条查询的关联方式，以及未来会补上的那一条「tag 继承」：

![左边是当前状态：分屏后的两条查询只共享时间范围，tag 需要手动再填一遍；右边是目标状态：切换查询类型时把 tag 带过去，于是指标上的 Europe 与日志里的 Europe 自动是同一批机器。](/images/posts/grafana/213-how-to-mix-metrics-and-logs-with-grafana-and-influx/02-compare.svg)

## Grafana、Influx 与 Flux 的下一步

Flux 目前是一个外部数据源，[5.3.1 版](https://grafana.com/plugins/grafana-influxdb-flux-datasource?pg=how-to-mix-metrics-and-logs-with-grafana-and-influx&plcmt=in-text) 的 Grafana Flux 插件已于本月发布，带来了 Flux 表达式编辑器与 token 鉴权等功能。

你可以通过 [Grafana CLI](https://grafana.com/docs/administration/cli/?pg=how-to-mix-metrics-and-logs-with-grafana-and-influx&plcmt=in-text) 安装该插件；如果遇到问题，请访问这个 [repo](https://gitlab.com/grafana/influxdb-flux-datasource)。

Kaltschmidt 关于配置 Flux 插件的快速教程在[这里](https://youtu.be/2J-fRbBYdB0?t=1404)。

Grafana Labs 团队正在推进「用 Flux 查询语言查日志」以及改进 tag 过滤的 UX，但当务之急是把 Influx 与 Flux 两个数据源统一起来，以"获得更清晰的边界"，Kaltschmidt 说。

他承认，"同时有这两个数据源确实有点烦"，他的目标是有"一个 Influx 数据源，你只需声明自己用的是哪个版本、要不要 Flux"。

但总体而言，目标是让 Grafana 继续留在日志这件事的讨论之中。"日志聚合正在成为可观测性排障故事的核心，而 Grafana 想越来越多地支撑这件事，"Kaltschmidt 说。

## 总结

- 在 InfluxDB 上做日志聚合的前提是「字符串字段 + tag 切片」，代价是日志检索能力弱于专用日志系统，换来的是少一套系统的运维成本。
- tag 设计决定了这套方案能不能用：datacenter / host / filename 这类维度必须在写入时就打上，事后补不回来。
- Explore 的价值在于「改查询不动 dashboard」，这一条比任何具体功能都更决定排障时的心理成本。
- split view 目前的关联只有时间范围，所以在 2019 年还不能做到「点一下指标上的尖峰、日志自动跟着过滤」；tag 继承是补上这一环的关键。
- 同一家厂商同时维护 Influx 与 Flux 两个数据源会造成用户选择困难，合并成一个「按版本 + 是否 Flux 声明」的入口是必然方向。
