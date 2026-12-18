# Grafana Cloud Metrics：该监控哪些指标，以及最佳实践

> 原文标题：Grafana Cloud Metrics: A guide to what metrics to monitor and best practices
> 原文链接：https://grafana.com/blog/grafana-cloud-metrics-a-guide-to-what-metrics-to-monitor-and-best-practices/
> 发布日期：2022-09-17

---

## 核心要点

- 选哪条路上云，取决于四个问题：用哪个时序数据库、对采集聚合工具熟不熟、指标量级多大、应用跑在什么运行时环境。
- 监控指标先聚焦 **The Four Golden Signals**：Latency（延迟）、Traffic（流量）、Errors（错误率）、Saturation（饱和度及剩余容量），比漫无目的地拉一堆指标有效。
- 一条 Graphite 格式的指标由 5 个属性构成：`name`、`interval`、`value`、`time` 必填，`tags` 可选；命名约定是 `<namespace>.<instrumented section>.<target>.<action>`，例如 `accounts.authentication.password.succeeded`。
- 三条上云路径按取舍排序：**HTTP Write 最灵活**（任何能发 HTTP 的语言都能用，连 Raspberry Pi 都行）、**Agent 最省事**（Linux / Kubernetes / Nginx / Docker 几十个集成，复制一条命令就出预置仪表盘）、**Remote write 最适合 Prometheus 重度用户但最麻烦**，面向 **> 100k active series** 走专用 socket 的场景。
- 指标进云之后第一步不是建仪表盘，而是去 **Explore** 里把查询跑通：左上选数据源（`grafanacloud–graphite` 或 `grafancloud–prom`）、中间写查询、右上 Run query、确认图表和表格合理后再 Add to dashboard。

## 导读

这篇文章回答的是一个很具体的问题：我要把自己的指标送进 Grafana Cloud，到底该用哪种方式？作者先讲清「为什么值得托管」（省掉冗余时序库的运维），再给出选指标的抓手（四大黄金信号）和指标的完整结构（以 Graphite 为例），最后把三条投递路径按灵活度、省事程度和适用量级摆开对比，并演示如何用 Explore 把原始指标变成可长期观察的面板。读完你应该能对着自己的系统做出一次明确的选择，而不是把三种方式都试一遍。

---

[Metrics](https://grafana.com/docs/grafana-cloud/fundamentals/intro-to-metrics-and-visualizations/?pg=blog&plcmt=body-txt) 是可观测系统的基石——它们告诉你系统被测量到的输出，让你看见客户正在经历什么、什么时候出了问题。不过，把系统输出[记录并保存成指标的方式](https://grafana.com/docs/grafana-cloud/fundamentals/gs-metrics/?pg=blog&plcmt=body-txt)并不都一样。把你的系统指标送到 Grafana Cloud 的最佳方式取决于很多因素，从指标数据的来源，到你对可观测性工具的熟悉程度。

Grafana Cloud 的客户在确定自己偏好的指标投递方式之前，通常会考虑下面这类问题中的一个或几个：

- 我偏好哪个时序数据库？
- 我对用程序来收集和聚合指标有多熟悉？
- 我想监控的指标数量和规模有多大？
- 我的应用运行在什么环境里？

这份指南会帮你更好地理解各种可能性和它们之间的取舍。读完之后，你应该能判断出：把你的系统指标送到 Grafana Cloud，最好的方式是什么。

## 为什么要往 Grafana Cloud 送指标？

创建、部署、管理应用和核心基础设施本身就已经够复杂了，没必要再额外操心去托管一套冗余的指标库或时序数据库，只为了让监控和数据可观测性足够可靠。

[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是一项托管服务，让你几乎立刻就能接入并开始把玩 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 这样的开源工具——省掉自己部署服务时那段耗时的安装与维护。

一旦在 Grafana Cloud 上跑起来，你会享受到一种安心感：我们会随着你的用量自动扩缩容。更不用说我们还会代表你的组织定期处理安全修复和版本升级。

![自建指标系统与 Grafana Cloud 的成本对比](https://a-us.storyblok.com/f/1022730/29be9197ed/grafana-cloud-metrics-comparison-chart.jpg)

## 应该往 Grafana Cloud 送哪些指标？

你选择监控哪些指标，取决于你的目标和系统的输出。可能性是无止境的，所以把注意力放在能反映监控领域「[The Four Golden Signals](https://sre.google/sre-book/monitoring-distributed-systems/#xref_monitoring_golden_signals)」（四大黄金信号）的指标上，通常会很有帮助：

- **Latency（延迟）**：服务一个请求所花的时间。
- **Traffic（流量）**：你的系统承受了多大的需求。
- **Errors（错误）**：系统中失败的比率。
- **Saturation（饱和度）**：你的系统有多「满」——以及更关键的，还剩多少容量。

一旦把要送的指标范围收窄，我们建议先看一下一条指标典型的度量结构。这样你会对「指标能细到什么程度（或者不能细到什么程度）」有感觉，也会对之后怎么用 Grafana 查询这些指标有概念。

本指南中的示例我们选用 Graphite，它是把指标推送到 Grafana Cloud 最简单、最灵活的方式之一。

**每条指标由以下属性构成：**

`name       // Graphite 风格的名称（必填）`

`interval   // 指标的分辨率，单位秒（必填）`

`value      // float64 数值（必填）`

`time       // Unix 时间戳，单位秒（必填）`

`tags       // key=value 形式的标签列表（可选）`

**指标命名语法**

`<namespace>.<instrumented section>.<target (noun)>.<action (past tense verb)>`

例如 `accounts.authentication.password.succeeded`

出处：[Practical Guide to Graphite Monitoring](https://matt.aimonetti.net/posts/2013-06-practical-guide-to-graphite-monitoring/)

**指标标签（可选）**

`["key1=value1", "key2=value2"]`

例如 `["location=usa", "environment=production"]`

选好相关的指标名和标签之后，你还需要补上：

- **时间**——Unix 时间戳，单位秒
- **间隔**——两个指标数据点之间的时间
- **数值**——一个 float，表示被测量的量有多大或多小

把它们放到一起，就得到下面这条 Graphite 指标示例：

```
{

    "name": "accounts.authentication.password.succeeded ",

    "interval": 10,

    "value": 1.0,

    "tags": ["location=usa", "environment=production"],

    "time": 1660850859

}
```

接下来就该由你开始把与你系统相关的指标送上去了。继续往下读，还有一些关于如何把指标送到 Grafana Cloud 的额外提示。

## 怎么把指标送到 Grafana Cloud？

往 Grafana Cloud 送指标最常用的几种方式列在下面：

下图把三条路径的取舍摆在了一起：

![三条投递路径的取舍：HTTP Write 换取最大灵活度，Agent 用集成换最少的配置量，Remote write 面向活跃序列数超过 10 万的 Prometheus 重度场景。](/images/posts/grafana/1011-grafana-cloud-metrics-a-guide-to-what-metrics-to-monitor-and-best-practices/01-shipping-options.svg)

### 最灵活：HTTP Write

推荐给想通过 HTTP 把自己的系统指标送出来的人。考虑到 HTTP 接口的普适性，这对接应用开发者、Raspberry Pi 玩家、Linux 管理员等等都是很好的选择。

Graphite 示例

- [Curl](https://gist.github.com/jmarbach/f3785c9d59ed003b39163e06109485cb)
- [Node](https://gist.github.com/jmarbach/0b1aeba0e02793d3f8e7ea42f1ee279c)
- [Python](https://gist.github.com/jmarbach/710fd6cd7f41c101ade1282d1e21112d)
- [Ruby](https://gist.github.com/jmarbach/5b0d27a94c16a9bbc9cb1462286fdcbe)

Prometheus 示例（走 InfluxDB Line Protocol）

- [Curl](https://gist.github.com/jmarbach/805fd0d455d9a40cc4309078deb889b4)
- [Node](https://gist.github.com/jmarbach/5f3e5ed1040cabfae2c497b124b02bcb)
- [Python](https://gist.github.com/jmarbach/82d555aeadfab9a01059b7ef898c8b97)
- [Ruby](https://gist.github.com/jmarbach/5e8b2b85718b05633524c59c0f44b049)

### 最省事：Agent

针对 Linux、[Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、Nginx、[Docker](https://grafana.com/blog/2022/08/10/the-updated-docker-integration-in-grafana-cloud-now-supports-logs-and-metrics/?pg=blog&plcmt=body-txt) 这类常见服务器工具，提供了几十个[集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/?pg=blog&plcmt=body-txt)。只要在服务器上复制粘贴一条命令就能开始，然后就能用预置好的仪表盘在几分钟内把指标可视化出来。

推荐给想知道自己基础设施性能指标的人。

### Prometheus 重度用户最优：Remote write

最难的一种。适合指标量很大（> 100k active series）、通过专用 socket 发送的场景。

> 💡 **译注**：这里的三选一其实是在「控制权」和「运维成本」之间做交换。HTTP Write 把格式、重试、批量全交给你，所以最灵活也最容易写错；Agent 把采集和转换都封装好了，代价是你能调的参数最少；remote write 之所以最难，是因为它复用了 Prometheus 自己的 WAL 与队列机制——你需要理解 `max_shards`、`max_samples_per_send` 这些参数，才能既不吃掉内存又不丢数据。选型的判据不是「哪个更高级」，而是「10 万活跃序列这条线你越不越过」。

接下来做什么？一旦指标数据流入 Grafana Cloud，下一步就是构建可视化，这样你才能长期观察这些指标。我们建议先去你用 Grafana 实例里的 Explore 工具看看。

## Grafana Explore

[Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 工具让你能快速、轻松地构建查询，把指标以图和表的形式返回，之后你可以把它们加到仪表盘里，用来展示数据中的趋势。这里是开始挖掘你数据的最佳起点，也很适合判断数据的哪些部分最适合做仪表盘、告警等等。

### 使用 Explore

在 Explore 里，下面这些组件需要你按需调整。

- **选择数据源（Select a data source）** 左上角有一个下拉框用来选数据源。如果你照着上面的 HTTP Write 示例做，那你要选的是 `grafanacloud–graphite` 数据源或者 `grafancloud–prom` 数据源。
- **写查询（Write a query）** Explore 在数据源选择器下方提供了预置的查询构建器。点击 **Series** 旁边的下拉框可以快速为查询选一个指标序列。或者，如果你已经熟悉所用数据源的查询语言，**Explore** 也支持你从零开始手写查询。
- **可视化（Visualize）** 点击 Explore 右上角的 **Run query** 执行查询。Explore 会用图和表展示你的指标，让你快速看到指标数据。最后，当你准备好长期监控某个查询时，点击 **Add to dashboard**。

下图是这条路径的四个动作：

![Explore 的探索循环：选数据源 → 写查询 → 执行 → 满意后固化进仪表盘；探索阶段不需要先建面板再试查询。](/images/posts/grafana/1011-grafana-cloud-metrics-a-guide-to-what-metrics-to-monitor-and-best-practices/02-explore-flow.svg)

了解更多关于 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 的内容。

## 进一步了解 Grafana Cloud Metrics

如果你对把指标送到 Grafana Cloud 有任何疑问，别犹豫，直接联系我们的团队！

下面是一些关于最佳实践、配置和用例的额外资源。

### Grafana Cloud 资源

- [把数据接入 Grafana Cloud](https://grafana.com/docs/grafana-cloud/data-configuration/get-started-data/?pg=blog&plcmt=body-txt)
- [发送指标与日志](https://grafana.com/docs/grafana-cloud/fundamentals/gs-metrics/?pg=blog&plcmt=body-txt)

### Graphite 资源

Grafana Cloud 文档

- [Graphite metrics](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/metrics-graphite/?pg=blog&plcmt=body-txt)
- [Graphite HTTP API for Grafana Cloud](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/metrics-graphite/http-api/?pg=blog&plcmt=body-txt)
- [Grafana Cloud 中的 Graphite 数据配置](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/metrics-graphite/?pg=blog&plcmt=body-txt)

博客文章

- [如何用 Grafana Cloud 监控跑着 Bitcoin 节点的 Umbrel 服务器](https://grafana.com/blog/2022/05/25/how-to-monitor-an-umbrel-server-running-a-bitcoin-node-with-grafana-cloud/?pg=blog&plcmt=body-txt)
- [用 Grafana Cloud 监控家里的硬水软化器](https://grafana.com/blog/2022/06/24/monitoring-a-hard-water-softener-at-home-with-grafana-cloud/?pg=blog&plcmt=body-txt)

### Prometheus 资源

Grafana Cloud 文档

- [Prometheus metrics](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/metrics-prometheus/?pg=blog&plcmt=body-txt)
- [构建自定义 Agent 指标 exporter](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/agent-config-exporter/?pg=blog&plcmt=body-txt)
- [把 Datadog 指标转发到 Grafana Cloud](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/metrics-datadog/?pg=blog&plcmt=body-txt)

博客文章

- [Prometheus remote write 的未来](https://grafana.com/blog/2021/05/26/the-future-of-prometheus-remote-write/?pg=blog&plcmt=body-txt)
- [Grafana Mimir 新特性：把 Graphite、Datadog、Influx 和 Prometheus 指标摄入同一个存储后端](https://grafana.com/blog/2022/07/25/new-in-grafana-mimir-ingest-graphite-datadog-influx-and-prometheus-metrics-into-a-single-storage-backend/?pg=blog&plcmt=body-txt)
- [如何用 Grafana Cloud 监控一辆 Tesla](https://grafana.com/blog/2022/06/02/how-to-monitor-a-tesla-with-grafana-cloud/?pg=blog&plcmt=body-txt)

---

## 总结

- **选型从问题出发，不从工具出发**：时序库偏好、采集工具熟悉度、量级、运行时环境——这四个问题答完，答案基本就唯一了，不需要把三条路径都试一遍。
- **指标要少而准**：优先四大黄金信号，Saturation 尤其常被忽略——它回答的是「还剩多少余量」，比「现在多满」更有预警价值。
- **Graphite 是最低门槛的起点**：5 个字段、一条 HTTP POST 就能投稿，适合脚本、嵌入式设备和非主流语言的场景；量级上去之后再考虑 remote write。
- **Explore 是必经的中间态**：先在 Explore 里把查询调对、确认图形合理，再 Add to dashboard。跳过这一步直接建面板，往往是把错误的聚合方式固化下来。
- 一句话概括：托管的价值在于省掉「冗余时序库」的运维，而你真正要做的决策只是「用 Agent 还是自己写 HTTP 还是 remote write」。
