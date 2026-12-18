# Grafana 新插件：把 Redis 几乎所有数据接入监控与可视化

> 原文标题：New plugins connect almost all of Redis for monitoring and visualization in Grafana
> 原文链接：https://grafana.com/blog/new-plugins-connect-almost-all-of-redis-for-monitoring-and-visualization-in-grafana/
> 发布日期：2021-05-25
> 原文作者：Mikhail Volkov

---

## 核心要点

- Grafana 内置数据源里从来没有 Redis，过去唯一可行的路子是 Prometheus + `redis_exporter` 中转，而 Prometheus 能拿到的 Redis 指标比 Redis 本身能提供的少得多。
- 2021 年 5 月出现的一套 Redis 插件让 Grafana 可以**直连** Redis 作为数据源，覆盖 RedisTimeSeries、RedisGears、RedisGraph 等模块里的数据，而不仅是打点指标。
- 这套生态当时由三个产品组成：**Redis Data Source**（连库 + 预置面板）、**Redis Application**（应用页、自定义面板、Redis CLI）、**Redis Explorer**（通过 REST API 连 Redis Enterprise 集群）。
- 与 Prometheus 是互补而非替代关系：Prometheus 负责存历史指标，插件负责按需读 Redis 里的应用数据与模块数据，两者可以在同一块面板里混用。
- 插件给出的能力是「在 Grafana 里直接看甚至操作 Redis 与业务数据」，且是当时唯一能在 Grafana 面板里实时流式监控 Redis 应用数据的直连方式。

## 导读

Grafana 什么都能连，唯独连不上 Redis——这是 2021 年之前做 Redis 监控的人绕不过去的一道坎。这篇文章回答的是「除了 Prometheus 中转，还有没有别的路」，答案是 Redis 官方生态一方推出的三个 Grafana 插件：它们让 Redis 以原生数据源的身份出现在 Grafana 里。读完你会知道 Prometheus 方案卡在哪、三个插件各自负责哪一段、以及这套东西适合拿来做「业务数据可视化」而不只是「数据库指标看板」。

---

*Mikhail Volkov 在 [Volkov Labs](https://volkovlabs.com/) 构建可观测性与监控方案，并主导 Grafana 的 Redis 系列插件。*

Redis 项目从 2009 年起步，这个开源内存数据存储已经被成千上万家各种类型、各种规模的公司采用。根据 [Stackshare.io](https://stackshare.io/redis) 的统计，使用 Redis 的公司远超 5000 家，其中包括 Uber、Airbnb、Twitter、Instagram 和 Slack。该平台被用作数据库或数据库缓存、消息代理与队列，支撑着实时分析、基于位置的服务、在线广告投放等应用。

另一个流行的开源工具是可视化与分析平台 Grafana。Grafana 的用途是构建 dashboard，在一块块面板里展示来自各种数据源的信息。这些 dashboard 让公司能以自动化的方式收集并查看基础设施的健康度与活动数据，包括日志事件、应用内与网络上的查询行为、用户行为追踪等等。它通常与时序数据库、监控平台以及 SIEM（安全信息与事件管理）系统搭配，用来实时观测被记录下来的活动。

Grafana 内置支持了大量数据源。遗憾的是，Redis 不在其中。把 Grafana 接到 Redis 上，可以让人完成上面提到的那些任务，还能查看诸如 pipeline、队列、金融交易、以 Redis 原生数据类型与模块形式存放的传感器数据等时序内容，诸如此类。但在此之前，把 Grafana 接到 Redis 是件颇有挑战的事，结果也受限于当时可用的连接器。

## 不使用插件的连接方式

要在 Grafana dashboard 上查看 Redis 的数据库指标与应用数据，一种做法是拿 [Prometheus](https://prometheus.io) 监控方案当中转。

公司可以用 [Redis Metrics Exporter](https://github.com/oliver006/redis_exporter) 或 [Enterprise Metrics Exporter](https://docs.redislabs.com/latest/rs/administering/monitoring-metrics/prometheus-integration/) 从 Redis 提取指标数据并存进 Prometheus。但 Prometheus 只支持有限的一批指标——比 Redis 能提供的要少。此外，Grafana-Prometheus 这套组合主要是为展示数据库指标而设计的，要采集应用数据还得额外做配置。

> 💡 **译注**：Prometheus 的思路是「抓取暴露出来的数字」，它只能看到 exporter 愿意翻译成指标的那部分 Redis 状态，比如 `used_memory`、`connected_clients`、命令调用计数。而 Redis 里真正承载业务语义的东西——一个 list 里排队的订单、一个 hash 里的用户会话、RedisTimeSeries 里的传感器采样——都不是「指标」，exporter 没有对应的翻译规则，也就永远到不了 Grafana。这是 Prometheus 中转方案的天花板所在，也是插件方案要解决的问题。

## 使用插件的连接方式

我很高兴地宣布，一套新插件把 Redis 的几乎全部内容都开放出来，可以作为 Grafana 的数据源使用。

这些插件让 Grafana 把 Redis 当作数据源用起来，和用任何一个内置数据源一样简单。用户可以直接连上 Redis 数据库，在 Grafana 里构建 dashboard 来观测 Redis 与业务数据——如果愿意，还可以进一步与之交互。借助这些插件，你可以监控和观测部署在任何位置的 Redis 数据库：本地机房，或任意云厂商。

*原文配图：借助 Grafana 的 Redis 插件，你可以构建一块 dashboard，展示最重要的 Redis 指标，例如内存占用与慢查询日志。*

这些插件补充了 Prometheus 的能力，支持把从 Redis 提取的其它类型数据带进 Grafana，并支持构建更多样化的 dashboard。Prometheus 依然用于存放通过 Redis Exporter 等采集器收集到的历史指标。如果这些历史数据本身存在 Redis 里，插件也能访问；同时，插件还能按需从 [RedisTimeSeries](https://oss.redislabs.com/redistimeseries/)、[RedisGears](https://oss.redislabs.com/redisgears/)、[RedisGraph](https://oss.redislabs.com/redisgraph/) 等 Redis 模块中监控并提供数据。这样一来，你就可以用 Grafana 把那些模块里的额外数据和指标一起展示。对于已经在用 Prometheus 的公司，Grafana 可以把来自 Prometheus 的指标数据和来自其它模块的额外数据合并在同一块 dashboard 里。

*原文配图：Grafana 的 Redis 插件提供了从 Redis 拉取数据、在 Grafana 中可视化的多种方式。*

这些插件的核心目的是访问并可视化与业务相关的数据。举一个场景：公司可以用插件构建一块 dashboard，追踪数据库的整体运行表现而不关心内容本身；同时用另一块 dashboard（或同一块 dashboard 里的另一块面板）追踪哪些内容被访问得最频繁。

*原文配图：借助这些插件，你可以用 RedisGears、Prophet 和 Grafana 来预测股票与加密货币价格。*

这类集成能让一家金融服务公司构建 dashboard，观测随时间变化的交易模式，并基于与已知模式的匹配来展示欺诈交易的可能性。或者，一家快闪店可以借此追踪商品可用量；有多少顾客在下单、多少订单已完成、两者之间的缺口；订单进来的速度和被履行的速度；以及其它关键指标。[这个示例项目在这里有更详细的描述](https://redisgrafana.github.io/projects/pop-up-store/)。

*原文配图：你可以用这些插件在 Grafana 中可视化实时数据管道，数据来自 RedisTimeSeries 与 RedisGears。*

## 插件阵容

Redis 插件生态（截至目前）由三个产品组成：

- **Redis Data Source** 可以连接 Redis 开源版或由 Redis Enterprise 托管的 Redis 数据库。Redis Data Source 提供预置 dashboard；它让用户可以监控 Redis 数据，同时支持 RedisTimeSeries、RedisGears、RedisGraph 等 Redis 模块。
- **Redis Application** 为 Redis Data Source 提供应用页、dashboard 和自定义面板。它帮助用户管理 Redis 数据源，并提供对 Redis Overview、Redis CLI 和 RedisGears dashboard 的快捷入口。这些工具让你能为 Grafana 构建自定义面板，而这是只有这套插件才具备的能力。
- **Redis Explorer** 可以通过 REST API 连接 Redis Enterprise 软件集群，提供应用页来为被托管的数据库添加 Redis 数据源。它还包含用于查看集群配置、节点和数据库的 dashboard。

![Redis Data Source 负责连库取数，Redis Application 在其上提供应用页与自定义面板；两者共同把 Redis 模块里的数据送进 Grafana 面板。Redis Explorer 走的是另一条路——用 REST API 管理 Redis Enterprise 集群。](/images/posts/grafana/664-new-plugins-connect-almost-all-of-redis-for-monitoring-and-visualization-in-grafana/01-plugin-lineup.svg)

*原文配图：Redis 插件生态由三个产品组成，它们共同补充 Prometheus 的能力。*

## 小结与要点

Grafana 的 Redis 插件让你把 Grafana 接到 Redis 上，用比其它方式更多的手段可视化更多类型的数据。举例来说，它们是当时唯一能通过 Grafana dashboard 实时流式传输并监控 Redis 应用数据的直连方式。

更进一步，除了提供更多功能、让在 Grafana 里直接可视化 Redis 数据变得更简单之外，这些插件让你不必在多个应用之间来回切换，也不必把数据从一个应用导出再导入另一个应用。功能变多的同时，工作流反而更顺了。

> 💡 **译注**：这里说的「唯一」是有前提的——它指的是「直连 Redis 并从里面读业务数据」，而不是「把 Redis 的指标画出来」。后者用 `redis_exporter` 加 Prometheus 早就能做，而且历史数据留得住。选型时真正该问的是：你要看的是 Redis 这个进程的状态，还是 Redis 里存着的那些对象？前者继续用 Prometheus，后者才需要这套插件。

*想了解 Grafana 新增与改进的数据源插件？请在 6 月 9 日（周三）的 [GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=new-plugins-connect-almost-all-of-redis-for-monitoring-and-visualization-in-grafana&plcmt=in-text) 上收看 [Plugin showcase: Building a single pane of observability glass](https://grafana.com/go/grafanaconline/2021/plugins/single-pane-of-glass-observability/?pg=new-plugins-connect-almost-all-of-redis-for-monitoring-and-visualization-in-grafana&plcmt=in-text)，那里会演示 Redis 插件以及更多内容！*

---

## 总结

- **Redis 不在 Grafana 内置数据源里，这是历史事实也是这篇文章的起点**。2021 年之前最现实的方案是 Prometheus 中转，天花板由 exporter 翻译规则决定。
- **插件方案卖的是「直连」而非「更多指标」**：它把 RedisTimeSeries、RedisGears、RedisGraph 里的对象数据直接拉进面板，这是 exporter 路线结构上做不到的。
- **三个产品是分工而非替代**：Data Source 管取数、Application 管面板与交互、Explorer 管集群（且依赖 REST API，只对 Redis Enterprise 有效）。
- **和 Prometheus 混用才是常态**：历史指标留在 Prometheus，按需数据走插件，同一块 dashboard 拼接两种来源。
- **先想清看什么再选工具**：看进程状态用 Prometheus，看业务对象用插件；把这个判断做反了，要么白搭一套插件，要么永远看不到真正的业务数据。
