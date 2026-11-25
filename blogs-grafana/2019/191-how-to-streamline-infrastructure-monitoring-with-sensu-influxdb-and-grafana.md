# 如何用 Sensu、InfluxDB 和 Grafana 精简基础设施监控

> 原文标题：How to Streamline Infrastructure Monitoring with Sensu, InfluxDB, and Grafana
> 原文链接：https://grafana.com/blog/how-to-streamline-infrastructure-monitoring-with-sensu-influxdb-and-grafana/
> 发布日期：2019-05-15

---

## 核心要点

- Sensu 的核心是一个「监控事件管道」：发现、可用性、遥测、告警等不同事件都从同一个入口进来，再被 filter、mutate、handle 三段处理，演讲者称之为「打了鸡血的 Nagios」。
- 采集侧有两条独立路径：agent 内嵌 StatsD 守护进程监听 UDP 指标；service check 沿用 Nagios 的检查协议，靠 stdout 与退出码表达状态。
- 指标抽取支持四种格式——InfluxDB Line Protocol、OpenTSDB、Graphite、Nagios Performance Data，由 check 配置里的 type key 决定解析哪个格式。
- 一个每 10 秒执行一次的 check，产出的 event 同时包含执行上下文（status、output、duration）、entity 信息和抽取出的指标本身。
- 把指标写进 InfluxDB 的 handler 曾是 Sensu 企业版功能，当时已开源（`sensu-influxdb-handler`）。
- Grafana 侧只配置一个数据源：让 Sensu 承担格式解析与写入的「重活」，Graphite 和 Influx 的指标可以在同一块看板上并排展示。

## 导读

这是一场 GrafanaCon 洛杉矶站的演讲实录，回答的问题很具体：一套只用开源组件搭起来的监控栈，如何从「检查有没有挂」走到「能看时序曲线」。Sensu 软件工程师 Nikki Attea 的路线是让 Sensu 做采集与格式归一，让 InfluxDB 或 Graphite 存指标，让 Grafana 只负责展示——于是 Grafana 里不需要为每种后端各配一个数据源。读完你能看清 Sensu 的 event pipeline 到底在哪一段做过滤、哪一段做改写、哪一段做投递，也能明白 check 的输出格式为什么必须显式声明。

---

「首先，你的监控栈不该让你花掉一座座金山，」Sensu 软件工程师 Nikki Attea 在 GrafanaCon 洛杉矶站对观众说。「牛油果吐司是真的很贵，但好消息是，你的监控方案不必这么贵。」

为了证明这一点，Attea 演示了一个以开发者为中心的简单用例，用的是 [Sensu](https://sensu.io/)——一条监控事件管道，负责收集、处理并路由不同类型的事件，包括服务发现、可用性、遥测和告警。

「这条管道让 Sensu 变得极其强大、而且完全可定制。你就把它想成打了鸡血的 Nagios，」Attea 说。

无论监控对象是应用还是基础设施，这家公司都提供了多种采集性能指标的机制。

用 StatsD——一个用来收集 gauge、counter、timer、set 这类取值的指标聚合器——时，Sensu agent 内嵌了一个 StatsD 守护进程，专门监听 UDP 流量。更多细节可以看 Sensu 的[博客](https://blog.sensu.io/)。

要监控基础设施，则用 Sensu service check 在被监控节点上采集数据，协议与 Nagios service check 相同。每个 Sensu agent 负责执行这一组检查，每个检查都会输出数据、产生一个退出码，并表明一个具体状态。随后 Sensu 解析检查输出，并从中生成指标。

虽然 Attea 在 GrafanaCon 上只讲了 service check，但她说：「剧透一下：你的栈越复杂，你多半两个都要——check 和指标。」

用一个简单的栈——Sensu、InfluxDB 和 Grafana，三者都是开源工具、也都有企业版对应产品——Attea [完整走了一遍](https://www.youtube.com/watch?v=sT-gRT1X47M&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=11) Sensu service check 如何与 Grafana 配合做可视化、改善监控。

**输出指标抽取**

Sensu 目前支持四种指标格式：InfluxDB Line Protocol、OpenTSDB、Graphite 和 Nagios Performance Data。

「每种格式下面那个 key，就是你在 Sensu check 配置里要写的标识符，」Attea 说。「它决定了检查输出里哪种格式应当被解析、并映射到输出指标格式。」

此外，「Sensu 实际上支持相当多内建的指标协议，而且靠插件几乎可以无限扩展存储方式，」Attea 说。

**Sensu check 配置**

在这里，Attea 定义了一个名为 Check CPU InfluxDB 的检查。

「它被设置为每 10 秒在它订阅的任意节点上运行一次，」她解释道。最下面那条命令是一个简单的 shell 脚本，会以 InfluxDB Line Protocol 打印出 CPU 使用率。左侧最后两个字段表明：要对检查输出做指标抽取。

「所以产生出来的 event 不只包含执行上下文，比如 status、output、duration 等等，」Attea 说。「还会有关于被监控节点的 entity 信息，最后——也是最重要的——抽取出来的指标，也就是这个 Kube API server 的 CPU 值。」

整个过程不只是简单，Attea 说。「这是魔法。」

> 💡 **译注**：这里值得说清「为什么要有 event pipeline」这一层抽象。Nagios 模式的检查结果是纯文本加退出码，告警发不发、发给谁，逻辑硬编码在检查脚本和配置文件里，想加一步「先补充 metric tag 再投递」就得改脚本。Sensu 把检查结果统一包装成结构化的 event（含 entity、check、metrics、timestamp），于是「过滤哪些事件」「给事件补哪些字段」「投递到哪个后端」变成管道上三个可插拔的处理器（filter / mutator / handler）。指标抽取也顺势被放进这一层：agent 只负责把 stdout 原样送出，由 check 配置里的 type key 声明「这段输出按哪种格式解析」，解析失败不会污染管道里的其他事件类型。

**接入时序数据库**

Sensu 与许多时序数据库都有紧密集成，用户可以直接挑自己喜欢的那一个。

在这个例子中，Attea 用了一个 InfluxDB handler，「因为 Influx 有个超级简单的 Golang 客户端，而 Go 是我首选的语言，」她说。

「右侧的 handler 配置会取出 event 数据，并调用名为 Sensu InfluxDB Handler 的 Go 二进制，」Attea 解释道。「它通过命令行 flag 或环境变量接受配置项。之后，还可以在 Sensu event pipeline 里做额外的 metric tag 补充。」

这套配置最终会通过标准输入接收 event 数据，然后把指标发送到配置好的时序数据库。

「这以前是企业版功能，所以尽管用，」Attea 建议道。源码在[这里](https://github.com/sensu/sensu-influxdb-handler)。

**深入监控事件管道**

在 event pipeline 里，Sensu backend 把 service check 下发给装有 Sensu agent 的被监控节点。agent 执行检查、按四种受支持格式之一抽取指标，backend 随后接收 event 数据，并让它穿过整条监控事件管道。

「在这个具体用例里，你可以只保留含指标的事件，对事件做 mutate 以补充 metric tag、加上关于数据和指标来源的额外上下文，然后通过 handler 把事件投递到时序数据库，」Attea 说。

这张图还把 StatsD 指标，以及另一条接 [Prometheus](/oss/prometheus/?pg=how-to-streamline-infrastructure-monitoring-with-sensu-influxdb-and-grafana&plcmt=in-text) 指标端点的集成路径也纳了进来。

整条链路可以概括为下图：

{{< figure src="/images/posts/grafana/191-how-to-streamline-infrastructure-monitoring-with-sensu-influxdb-and-grafana/01-flow.svg" caption="agent 只负责产出结构化 event，指标格式的归一与落库都在 backend 的事件管道里完成，因此 Grafana 侧只需要一个数据源。" >}}

管道内部那三段是这篇演讲的技术骨架：

{{< figure src="/images/posts/grafana/191-how-to-streamline-infrastructure-monitoring-with-sensu-influxdb-and-grafana/02-layers.svg" caption="filter 决定哪些事件继续往下走，mutate 补充标签与上下文，handler 负责投递——三者都是可替换的独立配置。" >}}

「基本上 agent 收到的任何遥测事件都会由 backend 处理，这一点很重要，因为想要完整看清你的应用、系统、服务和基础设施，你多半得从多个来源接收数据，」Attea 解释道。「所有数据有单一入口是好事，但等你开始加入可用性、告警这些不同类型的事件时，你会庆幸这条管道足够动态，能在同一个屋檐下支持复用。」

**可视化数据**

这块 Sensu 看板把关键事件排在正常状态之上。「它是由 backend 和 API 驱动的，所以虽然 Sensu 看板确实提供了很好的整体健康与状态可见性，它本身并不直接可视化时序数据，」Attea 说。

于是轮到 Grafana 上场。

「在 Grafana 眼里，这块看板只有一个数据源，因为我们让 Sensu 去干所有重活，」Attea 说。「这里展示的 Sensu check 同时显示来自 Graphite 和 Influx 的指标，而 StatsD 守护进程在跟踪所有 API 调用与请求速率。……我得说这块看板挺漂亮的，所以谢谢 Grafana 让这一切变简单！」

**想看更多 [GrafanaCon 2019](https://www.grafanacon.org/) 的内容，可以在 [YouTube](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=1) 上观看全部演讲。**

## 总结

- Sensu 的定位不是「另一个 check 执行器」，而是把采集结果统一成结构化 event 的管道；价值在 filter/mutate/handler 这三段可插拔逻辑，而不是检查本身。
- check 输出格式必须在配置里显式声明（InfluxDB Line Protocol、OpenTSDB、Graphite、Nagios Performance Data 四选一），否则抽取阶段拿不到指标——这是最容易漏的一步。
- 让采集层承担格式归一，展示层就能只配一个数据源；Grafana 里混用 Graphite 与 Influx 指标的前提正是这一点。
- 单靠 check 只能回答「有没有挂」，要看趋势必须补指标采集，Attea 的建议是两者都上，而不是二选一。
- 边界：这套方案的解析与写入都压在 Sensu backend 上，事件量大时 backend 是单点，需要在部署上做冗余。
