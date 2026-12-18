# Prometheus remote write 的未来

> 原文标题：The future of Prometheus remote write
> 原文链接：https://grafana.com/blog/the-future-of-prometheus-remote-write/
> 发布日期：2021-05-27

---

## 核心要点

- remote write 的定位始终只有一个：把数据送到别的系统。如今 Grafana Agent、vmagent、Telegraf、OpenTelemetry Collector 都在实现它，实现差异已经影响到互操作性。
- 一致性测试结果差距悬殊：Grafana Agent 0.13.1 与 Prometheus 2.26.0 都是 100%，VictoriaMetrics Agent 1.59.0 为 76%，Telegraf 1.18.2 为 65%，OpenTelemetry Collector 0.26.0 只有 41%，Timber Vector 0.13.1 为 35%。
- Prometheus 现在也能**接收** remote write，这让全局 federation 有了新解法：只需开放中心端，边缘端主动 push，不必为每台边缘机开防火墙端口。
- 后续路线图有五件事：把 metadata 写进 WAL 并与对应指标一起发送、发送 exemplars、让一次抓取的批次保持原子性、对 429 退避重试、用符号表降低带宽。
- 带宽问题的量级很明确：remote write 每个样本要花 10 字节量级（原文写的是「10 到 2 字节」，疑为 12 的笔误），而 Prometheus 本地磁盘每个样本只占 1–2 字节，差距就是无状态协议重复发送 label 的代价。

## 导读

remote write 是 Prometheus 生态里最成功也最被低估的接口：它让任何一个厂商都能接住 Prometheus 的数据，也正因为人人都在实现它，实现之间的细微差异变成了用户的坑。这是 Tom Wilkie 在 PromCon 上的演讲整理稿，讲清了四件事：remote write 为什么从 gRPC 改成 Protobuf over HTTP、为什么「能推」解决了「拉不动」的 federation 难题、一致性测试发现的实现差距有多大、以及 metadata / exemplars / 原子性 / 429 / 带宽这五项改进各自要修什么。读完你会对「我的采集端到底算不算兼容」有一个可量化的判断，而不是只看文档。

---

在上个月的 PromCon 上，Grafana Labs 产品副总裁 Tom Wilkie 讲述了 Prometheus remote write 的起源与用途，并预告了路线图上令人兴奋的进展。「我们讲了我们为标准化 remote write 所做的努力：把它的工作方式以及为什么这么设计写成文档，然后去测试各种实现，」Wilkie 说。「在接下来的一两个 Prometheus 版本里，我们会改进通过 remote write 发送 metadata 的方式，并开始发送 exemplars。」他在演讲中提到的其它未来增强还包括：让 remote write 具备原子性、改进对 429 的处理、以及降低带宽占用。下面是 Wilkie 演讲的编辑版本，你也可以在这里观看完整视频：

![remote write 的三段链路，以及五项改进各自落在哪一段：metadata 与对应指标同批写入 WAL、批次保持原子并用符号表省带宽、端点上要能接收 exemplar 并暴露与 Prometheus 一致的 API。](/images/posts/grafana/666-the-future-of-prometheus-remote-write/01-remote-write-path.svg)

## 什么是 remote write，它是怎么开始的？

remote write 的故事和 Wilkie 与 [Prometheus](https://grafana.com/oss/prometheus/?pg=the-future-of-prometheus-remote-write&plcmt=in-text) 的渊源是同一段故事。五年前他给 Prometheus 提的第一个 PR，就是把 remote write 系统从 gRPC 换成 Protobuf + HTTP。当时要让 gRPC 穿过 Elastic Load Balancer 很困难，而 Wilkie 想用 Prometheus remote write 把数据送到 [Cortex](https://grafana.com/oss/cortex?pg=the-future-of-prometheus-remote-write&plcmt=in-text)——那个他为扩展 Prometheus 而参与创立的开源项目。一句话概括，这就是 Prometheus remote write 的用途：把数据送到别的系统。

> 💡 **译注**：把 gRPC 换成 Protobuf over HTTP 不是审美选择，而是部署现实的选择。gRPC 走 HTTP/2 长连接，早期 ELB 这类四层负载均衡不理解它，连接会被当成异常流量掐掉；而 HTTP/1.1 的 POST 在任何代理、任何防火墙后面都能过。remote write 之所以能成为事实标准，很大程度上要归功于这个「无聊」的决定——它让任何一个能发 HTTP 请求的程序都能当发送端。

从那以后，许多厂商注意到了 Prometheus，并在自己的产品里加入了对 remote write 的支持。「你几乎可以把数据从 Prometheus 发到世界上任何一家指标厂商，」Wilkie 说。「现在我们想把 Prometheus 的互操作性故事推进到它能到达的最远处。」最近，Wilkie 在 Grafana Labs 的团队让 Prometheus 不仅能发送 remote write 请求，也能接收。他指出，这以一种新的方式解决了 Prometheus 的 federation 问题。

## 重新审视全局 federation

Federation 允许一个 Prometheus 从其它 Prometheus 服务器抓取指标。问题在于，要让全局 Prometheus 能抓取边缘的那些实例，你必须打开防火墙端口并保护多台服务器。但采用 Prometheus remote write 的推送模型，就可以只开放中心位置，让边缘位置主动推给它。「这听起来可能不算什么大事，但想象一下这些边缘位置用的是会变的 IP 地址，或者处在不稳定的网络上？」Wilkie 说。「remote write 协议可能更合适。」

下图对比两种汇聚方式：左边是拉模型，右边是推模型。

```
┌─────────────────────┐     ┌──────────────────────┐
│  global Prometheus  │     │  central Prometheus  │
└─────────────────────┘     └──────────────────────┘
         ▲                              ▲
         │  pull                        │  push
         │                              │
┌─────────────────────┐     ┌──────────────────────┐
│      edge × N       │     │       edge × N       │
└─────────────────────┘     └──────────────────────┘
```

左边每接一个边缘位置，都要在防火墙上开一个入口并单独加固；右边只需要在中心开一个入口，边缘侧的 IP 怎么变都不影响中心。

对边缘节点来说，网络出口通常比入口更好管理；把「谁可以连进来」换成「我要连去哪里」，是这轮改动真正的收益。

## 标准化与互操作性

现在有大量项目在抓取 Prometheus 指标并用 remote write 发往别处，其中包括 Prometheus 自己、[Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=the-future-of-prometheus-remote-write&plcmt=in-text)（用同一份代码裁出来的精简版 Prometheus）、vmagent、Influx 的 Telegraf 以及 OpenTelemetry Collector。多家厂商的采用导致实现上出现了一些差异。「我们要确保这个生态是可互操作的，」Wilkie 说，「这样所有组件的所有用户都能获得尽可能好的体验。」

第一步是写一份[定义 Prometheus remote write 是什么、以及「兼容」意味着什么的文档](https://docs.google.com/document/d/1LPhVRSFkGNSuU1fBd81ulhsCPR4hkSZyyBj1SZ8fWOM/edit#heading=h.n0d0vphea3fe)。「我们还想解释我们为什么这么做，」Wilkie 说。「并且思考如何让这个协议面向未来，以便在我们引入 v2 时能够向后兼容。」

## 用标准去做测试

建立标准之后，团队就能拿各种实现去对照测试：他们构建了[一个测试框架，为每一种 agent 各跑一个实例](https://github.com/prometheus/compliance)，暴露一些供抓取的指标，再配置它们通过 remote write 把这些数据发回来。工具随后检查响应是否符合预期。「这相对直接，」Wilkie 说。「我们暴露一个 counter，检查拿回来的是 counter；我们暴露一个 histogram，检查拿回来的是 histogram。但这个协议有很多细微之处，有很多区域有人实现、有人不实现，所以我们想弄清楚自己的覆盖程度到底有多少。」

Prometheus 团队在 KubeCon + CloudNativeCon 期间[发布了更新的测试结果](https://prometheus.io/blog/2021/05/04/prometheus-conformance-remote-write-compliance/)：

| Sender | Version | Score |
| --- | --- | --- |
| Grafana Agent | 0.13.1 | **100%** |
| Prometheus | 2.26.0 | **100%** |
| OpenTelemetry Collector | 0.26.0 | **41%** |
| Telegraf | 1.18.2 | **65%** |
| Timber Vector | 0.13.1 | **35%** |
| VictoriaMetrics Agent | 1.59.0 | **76%** |

> 💡 **译注**：这张表要读对两件事。第一，分数低不等于「不能用」——大多数场景只用到 counter/gauge，那部分大家都实现得不错；分数差距主要落在 histogram、exemplar、metadata 这类边缘特性上。第二，这类合规测试的价值在于把「兼容」从口头承诺变成了可复现的数字，选型时可以直接问发送端「你跑过 conformance 测试吗，多少分」。

## 引入 metadata

Prometheus 客户端库目前允许你为应用里的每个指标附加 help 文本与类型元数据。Prometheus 抓取这些内容，把最新值存在内存里，并提供 API 让客户端应用（Grafana 或 Prometheus UI）查询使用。Wilkie 希望实现了 remote write 的系统也能拥有同样的信息和同样的用户体验。「一年多以前，我们给 remote write 协议加了对 metadata 的支持，」Wilkie 说。「这是一个额外字段，而且有点『尽力而为』：我们会取一部分 metadata，按周期和样本一起发出去。我们要对这块做一系列改进。我们想把 metadata 写进 write ahead log，想让它和它本该一起发送的那些指标一起发出去，而不是随意分片。」

## 引入 exemplars

在 Grafana 里，exemplar 允许你在图上叠加圆点。点击其中一个点，就能直接跳到那个点所代表的 trace。「Beorn Rabenstein 很早以前就给 Go 客户端加了 exemplar 支持，Callum Styan 在最近一个版本里给 Prometheus 加了 exemplar 支持，」Wilkie 说。「两者合起来就能实现这种非常酷的体验，加速即时响应与调试流程，让整个系统感觉更整合。」现在，Grafana Labs 团队在下一个版本里加上了 exemplar 的 remote write。「我们想把这能力开放给 remote write 端点，」Wilkie 说。「实现 remote write 的人也应该能接收 exemplars，并提供同样的 API 和同样的体验。」

从客户端库到查询界面，任何一段不支持 exemplar，图上的点就点不动——这正是 Wilkie 强调「端点也要实现」的原因。

## 下一步：原子性

Prometheus 的指标往往是复合的，实际上由多条时间序列组成。（比如一个 histogram 由每个 bucket 一条序列，加上一条 count、一条 sum 组成。）因此，执行查询时拿到一次完整的抓取结果很重要，而不是来自多次抓取的部分更新。遗憾的是 remote write 目前做不到这一点，因为 Prometheus 内部的 remote write 客户端会把一批请求拆开并行发送。这意味着 remote write 系统收到的、属于同一个 histogram 的不同序列的指标或样本，顺序可能是错乱的。「我们想修掉它，」Wilkie 说。「但还没决定怎么修。」

正在考虑的一个方案是：让一次抓取收集到的整批样本作为单个批次写入 write ahead log。然后 remote write 系统在一次 WAL 读取中读出整个批次，再发给远端系统。把这一点贯穿整条 pipeline，就能让另一端的系统有机会提供原子性。

## 更好的 429 处理方式

如果 Prometheus 发样本发得太快，远端系统会返回 429。作为背景：5xx 状态码表示系统自身有问题，Prometheus 收到 500 会退避重试；但 Prometheus 不会重试 4xx。这是有意设计的，因为 4xx 表示请求本身有问题，重试也不会成功。例如可能是你撞上了序列总数的上限——既然撞了上限，再试也没意义。

问题出现在发生故障的时候。如果系统宕机，样本会缓冲在磁盘上，Prometheus 等待系统恢复。恢复之后，Prometheus 会尝试把 write ahead log 回放给远端系统以补齐缺口。Prometheus 会尽可能快地回放——而它确实能回放得相当快——于是上游系统可能返回一个 429，意思是「你太快了」。而在这个点上，Prometheus 会把数据丢掉。「所以，在费了这么大劲把数据缓冲在磁盘上、确保故障期间数据还在之后，系统一恢复，我们反而把数据丢了，」Wilkie 说。「这实在很可惜，但我们认为可以通过对 429 退避、并知道何时该在『追赶』和『落后』之间取得平衡来改进它。」

关键在于远端给的 429 里其实带着「你该多慢」的信息，而当前实现把它当成不可重试的错误直接放弃了。

## 降低带宽占用

remote write 系统在设计上追求简单与无状态。协议里消息之间没有相互依赖，这极大地简化了下游实现。「这让 Cortex 这样的系统容易写，让 Prometheus 与 Grafana 之间的适配器也容易写，」Wilkie 说。「但它很贵。」无状态的批次意味着 label 会被重复多次，大部分批次里都在重复发送同样的 label。这吃掉了带宽。

「通过 remote write 发送，我们每个样本要用 10 到 2 字节（原文如此，从上下文看应为 12 字节），而 Prometheus 在本地磁盘上每个样本只占 1 到 2 字节，所以改进空间非常、非常大，」Wilkie 说。「我们在原子性和批处理上要做的大量工作，将让我们能在 remote write 请求里放一张符号表（symbol table），从而降低带宽占用。」

> 💡 **译注**：符号表的思路是把「每批次都重发 label 字符串」换成「首次发送时建表、后续只发索引」，本质上是把无状态协议往有状态方向挪一小步。这也解释了为什么它必须排在原子性和批处理之后：只有先让批次边界稳定、可预期，接收端才有把握维护一张与发送端对齐的符号表。

*想进一步了解 Prometheus 与 Cortex 的最新进展？不要错过 6 月 9 日的 GrafanaCONline 专场「**[The pace of Prometheus and Cortex innovation](https://grafana.com/go/grafanaconline/2021/prometheus-cortex/?pg=the-future-of-prometheus-remote-write&plcmt=in-text)**」。[在这里注册](https://grafana.com/about/events/grafanacon/2021/?pg=the-future-of-prometheus-remote-write&plcmt=in-text)，免费参加全部场次！*

---

## 总结

- **remote write 的价值是「让任何人都能接住数据」，不是协议本身多优雅**：Protobuf over HTTP 这个务实选择，是它能成为事实标准的前提。
- **「能接收」改变了 federation 的拓扑**：从逐台边缘开端口，变成只开放中心端；对 IP 漂移、网络不稳的边缘场景，这是决定性的差别。
- **互操作性要靠可复现的数字说话**：100% / 76% / 65% / 41% / 35% 这组分数，比任何「支持 remote write」的宣传语都更有信息量。
- **五项改进都指向同一件事——让接收端能提供和 Prometheus 本地一样的体验**：metadata 随指标走、exemplar 能点开 trace、批次原子、429 可退避、label 不重复发。
- **容易踩的坑是「看起来发了其实丢了」**：429 被当成不可重试错误、histogram 的批次被打散，这两类问题都不会报错，只会让你的数据悄悄不完整。
