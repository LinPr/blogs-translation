# 2021：Cortex 会成为 IoT 的数据库之年吗？

> 原文标题：2021: The year of Cortex for IoT?
> 原文链接：https://grafana.com/blog/2021-the-year-of-cortex-for-iot/
> 发布日期：2021-03-25

---

## 核心要点

- Cortex 花 15 个月把存储引擎换成「Prometheus TSDB + 对象存储」，本文发表时所有生产集群刚完成迁移，可轻松支撑数亿活跃序列和 PB 级数据，唯一外部依赖是对象存储。
- Cortex 只接受 Prometheus remote-write（snappy 压缩的 protobuf），对 IoT 设备来说太难生成，因此作者写了 `influx2cortex` 写代理，先把 Influx Line protocol 翻译成 Prometheus series 再写入。
- 作者认为合格的 IoT 数据库需要四项能力：扎实的 TSDB、简单的写入协议、乱序写入支持、以及能处理长间隔和 gauge 的查询语言。
- 四项里 Cortex 已有两项（TSDB、PromQL），写入协议靠 `influx2cortex` 临时补齐，乱序写入是唯一彻底缺失的能力——当时 Prometheus 和 Cortex 都做不到。
- 作者 2021 年的目标很具体：拉到 10 个 hobby 用户和至少 1 个正式客户，用 Grafana Cloud 跑 IoT 场景来打磨这个用例。

## 导读

这篇文章回答的是「Cortex 这种为 Prometheus 设计的长期存储，能不能直接当 IoT 时序数据库用」。作者的结论是：能，而且已经能用——但差一块拼图，就是乱序写入。读完你会清楚 Cortex 的四项 IoT 需求清单分别卡在哪，`influx2cortex` 这个代理为什么存在、它如何把 Line protocol 翻译成 Prometheus series，以及为什么在 IoT 场景下 PromQL 需要 `last_over_time` 这类函数。文末还有一个值得记住的细节：作者把乱序写入称为「必须建、但还不知道怎么建」的功能，这恰好是此后几年 Prometheus 生态演进的主线之一。

---

我的 Grafana Labs 同事 [RichiH](https://grafana.com/author/richih/) 最近聊了[为什么 IoT 和时序数据库天生一对](https://grafana.com/blog/2021/03/10/the-basics-of-iot-and-why-prometheus-works-so-well-with-it/)。恰好我们手边就有一个高度可扩展的时序数据库，那就来聊聊它。

我叫 Goutham，是 [Cortex](https://grafana.com/oss/cortex/) 的 maintainer。项目存在了四年半，我在里面干了将近三年。Cortex 的定位是 [Prometheus](https://grafana.com/oss/prometheus/) 的可扩展长期存储：它通过 Prometheus remote-write 协议接收数据，你可以用 PromQL 和 Prometheus remote-read 把数据查回来。

我要做一个大胆的预测：2021 年，Cortex 会朝着「IoT 数据库」迈出一大步。我不是 IoT 专家，但我见过不少人为了把传感器数据送进 [Grafana Cloud](https://grafana.com/products/cloud/)（Grafana Labs 由 Cortex 驱动的托管可观测性栈）而挣扎，我想把这件事修好。

我计划搭一个 homelab，把传感器数据推到 Grafana Cloud，同时和那些来找 Grafana Labs 要 IoT 数据库方案的客户聊，把市场摸清楚。我先写这篇文章把想法落到纸面，顺便确认自己没有漏掉什么大问题。如果你觉得有该写而没写的东西，请给我发邮件。

### Cortex 是为 Prometheus 而生的

[Cortex 官网](https://cortexmetrics.io/)把 Cortex 描述为「水平可扩展、高可用、多租户的长期 Prometheus」。[Prometheus](https://prometheus.io/) 是一套开源系统监控与告警工具集，它有查询语言 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/)，以及一套强大的数据模型，可以用来监控应用和基础设施。[Prometheus 的核心](https://prometheus.io/docs/introduction/overview/#architecture)是一个时序数据库（TSDB），正是它让 Prometheus 做监控和告警如此顺手。如果你想分析服务在干什么，PromQL 是最好的语言之一。

过去 15 个月，Cortex 的 maintainer 们和社区一起努力，把 Cortex 的存储引擎换成了 Prometheus 自己的 TSDB，但底层由对象存储支撑——这个思路借自我们的姊妹项目 [Thanos](https://thanos.io/)。

路很长，但[我们刚刚完成迁移](https://status.grafana.com/incidents/rwlt5rm64rqt)，所有生产集群都跑在新存储引擎上了。它带来了高得多的可扩展性，成本只是原来的一小部分，而且我们观察到所有集群的查询延迟都有改善。但最让我兴奋的是：你可以相当轻松地扩展到数亿活跃序列，唯一依赖是对象存储——考虑到我们一流的压缩率，这非常省钱。

> 💡 **译注**：这里说的「迁移存储引擎」是 Cortex 历史上最大的一次重构。早期 Cortex 自己实现了一套基于 Bigtable/Cassandra/DynamoDB 的索引和 chunk 存储，运维复杂、成本高；新方案把 Prometheus 的 TSDB block 格式直接搬到对象存储上，索引和 chunk 都变成对象存储里的不可变文件，Cortex 只负责写入路径和查询时的 block 裁剪。之所以说「唯一依赖是对象存储」，是因为这套架构里没有任何组件需要本地持久盘或专用数据库——扩容就是加无状态副本，这是它能做到「数亿序列」的根本原因。

从根本上说，Cortex 的内核就是一个 TSDB，和 Prometheus 一样。但我认为到目前为止，除了监控，还没有人把它用在别的地方。原因是：一旦离开 Prometheus 这个场景，访问数据库的接口就不够用了。

### IoT 数据库的几项要求

我想让 Cortex 变成 IoT 数据的数据库。一个像样的 IoT 数据库，我认为需要满足几条：

1. **一个扎实的 TSDB**：每个 IoT 数据库背后都得有一个扎实的时序数据库。IoT 系统产生海量数据——其中大部分是[时间序列](https://en.wikipedia.org/wiki/Time_series)——你需要一个真正高效且可扩展的数据库来存储和查询。
2. **简单的写入方式**：IoT 设备都是简单的设备，大概率用 MQTT、TCP 或 HTTP 通信，数据库需要能直接通过这些协议接收数据。而且 payload 应当容易生成。
3. **乱序写入**：IoT 设备经常在不稳定的网络上推数据，或者会离线几分钟甚至几周，这意味着数据到达数据库时可能是乱序的。数据库必须能处理乱序写入。
4. **查询语言**：IoT 设备通常不保存状态，只推增量。这意味着我们需要一门能处理点之间大间隔、也能处理 gauge 的查询语言。PromQL 很强，但要真正好用，还得补几个函数，比如 `last_over_time`。

### Cortex 作为 IoT 数据存储

Cortex 目前最大的优势就是它的 TSDB。我们造出了一个可扩展、便宜，同时又快又高效的后端。存数亿活跃序列、PB 级数据，毫不费力。

但 Cortex 目前只接受 Prometheus remote-write 协议，也就是 snappy 压缩的 protobuf，这对 IoT 用例完全不合适。在这方面，我认为 Influx 设计了一个很好的协议，既容易生成也容易消费。我很快拼出了 [influx2cortex](https://github.com/grafana/influx2cortex)——一个写代理，接受不同协议并写入 Cortex。目前 influx2cortex 只支持 [Influx Line protocol](https://docs.influxdata.com/influxdb/v2.0/reference/syntax/line-protocol/)，但我计划未来加更多协议（主要是 JSON；MQTT push 怎么做我还需要研究）。这只是临时方案，我们打算把这块能力合并进 Cortex 上游。我们先用 influx2cortex 当试验田，理解用例、试错代码，然后再往上游合。

![IoT 数据进入 Cortex 的路径：设备侧只需生成 Influx Line protocol，influx2cortex 把它翻译成 Prometheus series 后走标准 remote-write，Cortex 再按既有写入路径落成对象存储里的 block。](/images/posts/grafana/624-2021-the-year-of-cortex-for-iot/01-ingest-path.svg)

现在你可以把 Telegraf 或其它往 Influx 推数据的系统指向这个代理，它会写出等价的 Prometheus series 到 Cortex。Grafana Cloud 已经支持，你可以[直接试一把](https://grafana.com/docs/grafana-cloud/metrics/prometheus/push-from-telegraf/)。

> 💡 **译注**：`influx2cortex` 干的事本质上是「命名模型转换」。Influx Line protocol 的 measurement + tag set 可以直接映射成 Prometheus 的 metric name + label set，时间戳和数值字段一一对应，所以这层代理不需要理解语义，只做格式搬运。真正的难点在写入端：Influx 允许同一个 series 重复写同一个时间戳（后写覆盖），也允许乱序写，而 Cortex 的写入路径假设「同一 series 按时间单调递增」，这正是下文乱序问题绕不过去的原因。

处理乱序数据的能力对推送式系统很重要，而且这个问题很难解。目前 Prometheus 和 Cortex 都做不到。任何方案都会明显推高资源消耗，我很难想象该怎么做。话虽如此，我认为这是我们将来必须构建的重要功能。我们正慢慢看到 Prometheus 和 Cortex 被用在越来越多的场景里，而 [Prometheus 社区已经有共识](https://github.com/prometheus/prometheus/issues/8534)要把它加到上游。[Grafana Loki](https://github.com/grafana/loki) 很快会处理乱序插入，考虑到两者架构相似，我认为我们可以借用他们的做法。

至于查询语言，我知道自己带着偏见，但我认为 PromQL 是一门很棒的语言。如果这还不够，我打算加上 [flux](https://github.com/influxdata/flux/) 支持。上游[已经有一个 PR](https://github.com/influxdata/flux/pull/202) 在做这件事，我打算很快接手。但我预计 flux 接口会走 remote-read，这意味着你会失去 Cortex 的很多缓存和并行化能力。我的设想是：大部分需求用 PromQL，只在极少场合才动用 flux。另外，[我们在持续往 PromQL 里加函数](https://twitter.com/roidelapluie/status/1363428379442176000)，以支持新的用例。

再强调一次：我认为有了 influx2cortex，Cortex 已经是一个够用的 IoT 数据库；再加上 flux 支持，会更好。但我仍然不确定乱序写入支持到底有多重要。如果你有这方面的经验，请联系我，我很想聊聊。

### 展望未来

我认为我们用 Cortex 造出了既强大又漂亮的东西，我想把它的用例从「Prometheus 长期存储」扩展到 IoT 甚至更多。我认为当前的状态已经足够好，人们可以开始试验，看看 Cortex 是不是他们时序数据的好存储。同时，我们会继续一点一点打磨。Cortex 常规的写入路径已经被优化到极限，现在需要为其它协议做同样的事。

随着我在 IoT homelab 上做更多实验、研究 Grafana Cloud 上的一些客户如何在 IoT 场景使用 Cortex，我会在这里发一系列文章。如果你想玩一个全托管、同时对 Prometheus 数据也很友好的时序数据库，看看 [Grafana Cloud](https://grafana.com/products/cloud/)。[Grafana Cloud 的免费套餐](https://grafana.com/auth/sign-up/create-user)很适合试验和摸底，注册不需要信用卡。

最后，我 2021 年的目标是让 10 个 hobby 用户和至少 1 个正式客户用 Grafana Cloud 跑 IoT，帮我为更大的受众打磨这个用例。如果这听起来有意思，欢迎[联系我](mailto:cloudbeta@grafana.com)——我很想聊。

## 总结

- **Cortex 的底座已经够硬**：新存储引擎（Prometheus TSDB + 对象存储）让「数亿活跃序列、PB 级数据」成为常规能力，成本瓶颈落在对象存储单价上，而不是 Cortex 自身的扩容。
- **真正的缺口只有一个：乱序写入**。四项 IoT 需求里，TSDB 和查询语言基本就位，写入协议用 `influx2cortex` 临时补上，只有乱序写入是架构级缺失，且作者明确说「不知道怎么做」。
- **`influx2cortex` 是试验田，不是终点**：它的价值在于先把 IoT 的协议习惯接进来、摸清用例，能力最终要合进 Cortex 上游；用它意味着多一跳网络和一个额外组件。
- **协议决定设备能不能直连**：remote-write 的 protobuf 对嵌入式设备太重，Line protocol 的纯文本一行一点才是 IoT 生态的默认语言——这是选型时最容易被忽略的一层。
- **flux 是补充而非替代**：走 remote-read 的 flux 会丢掉 Cortex 的缓存与并行化，因此定位是「偶尔用一下」，主力仍是 PromQL。
