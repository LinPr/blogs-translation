# 我的 span 都去哪了？Jaeger 分布式追踪中丢失 span 的诊断指南

> 原文标题：Where did all my spans go? A guide to diagnosing dropped spans in Jaeger distributed tracing
> 原文链接：https://grafana.com/blog/where-did-all-my-spans-go-a-guide-to-diagnosing-dropped-spans-in-jaeger-distributed-tracing/
> 发布日期：2020-07-10

---

## 核心要点

- 排查顺序从进程内往外走：`jaeger_tracer_reporter_spans_total` → `jaeger_agent_thrift_udp_server_packets_dropped_total` → `jaeger_collector_spans_dropped_total`，最后才是 ingester 的错误与延迟。
- 绝大多数丢 span 都是队列问题：客户端 reporter 队列、agent 的 UDP server 队列、collector 的 queue-size 三处，谁满了就在谁那儿丢。
- Jaeger Agent 的 UDP 队列默认 1000（`--processor.jaeger-compact.server-queue-size`），collector 默认队列 2000 / 50 worker；Grafana Labs 自己配成 10000 / 100。
- UDP + Thrift Compact 是 best-effort 传输，丢包可能既不被 agent 也不知道，只能靠 node exporter 的网络指标兜底排查。
- ingester 不持有内部队列（排队交给 Kafka），所以它一般不丢 span，只会变慢——该看 `jaeger_ingester_sarama_consumer_offset_lag` 和 Cassandra 的错误/延迟。

## 导读

这篇回答的是分布式追踪里最让人抓狂的那个问题：你以为找到了完美的那条 trace，结果关键 span 不见了。结论是这种事九成出在队列上，而且可以按 span 从产生到落盘的路径逐段定位——每一段都有一两个专属的 Prometheus 指标，看到哪个涨了就知道队列在哪一级爆掉。读完你会拿到一条完整的排查链路、每个环节该调的参数与默认值，以及一个容易被忽略的前提：先按 F5 刷新，再怀疑架构。

---

没有什么比「终于找到那条完美的 trace，结果发现关键 span 缺失」更让人沮丧的了。事实上，[Jaeger](https://www.jaegertracing.io/) 这个流行的分布式追踪系统的新用户和新运维常问的一个问题就是：「我的 span 都去哪了？」

这篇文章讨论如何在 Jaeger span 摄入管道的每一个环节上诊断并纠正丢失的 span。我也强烈推荐阅读 Jaeger 官方文档里关于 [performance tuning](https://www.jaegertracing.io/docs/1.18/performance-tuning/) 的部分，它覆盖了一些相同的领域。

## Jaeger 架构

搭建 Jaeger 时有相当多的配置选项。本文专门针对下面这套部署来讨论：

In Process Client -> Jaeger Agent -> Jaeger Collector -> Kafka -> Jaeger Ingester -> Cassandra

我们在 Grafana Labs 主要用 Go，所以会专门讨论 [Jaeger Go Client](https://github.com/jaegertracing/jaeger-client-go)。另外，所有指标都用 [Prometheus](https://github.com/prometheus/prometheus) 抓取、聚合和查询。关于 Grafana Labs 如何使用 Jaeger 的更多细节，可以看[这篇博客](/blog/2019/09/09/how-grafana-labs-is-running-jaeger-at-scale-with-prometheus-and-envoy/)。

下图是把这篇文章的排查对象画成一条链路：

{{< figure src="/images/posts/grafana/451-where-did-all-my-spans-go-a-guide-to-diagnosing-dropped-spans-in-jaeger-distributed-tracing/01-pipeline.svg" caption="Jaeger 的 span 摄入链路与各环节的「丢在哪」指标：客户端 reporter 队列、agent 的 UDP 队列、collector 队列三处是主要丢弃点，ingester 依赖 Kafka 排队只会变慢。" >}}

## F5 是魔法

但首先！在你一头扎进基础设施、试图拼凑出 span 可能在哪丢之前，先刷新一下。

Jaeger UI 常会在你的后端里找到符合搜索条件的 trace，但它们并没有被完全摄入。这在非常近期的 trace 上尤其常见。

按 F5 之前：

按 F5 之后：

如果刷新没用，那才该去看 span 摄入的不同环节，试着找出 span 在哪里被丢掉。

## 进程内客户端

我们从负责产生 span 的进程开始，向后端移动，边走边看指标。对于进程内指标，要看 `jaeger_tracer_reporter_spans_total`。这个指标由 [Jaeger Go Client](https://github.com/jaegertracing/jaeger-client-go) 产生，可以告诉我们 span 在离开进程之前就被丢弃的情况：

这里能看到来自某些 [Loki](https://github.com/grafana/loki/) 组件的、被丢弃 span 的尖峰，导致了断裂的 trace。

Thrift 客户端也应该向 agent 上报被丢弃的 span。这些丢弃的 span 由 Jaeger Agent 自身以 `jaeger_agent_client_stats_spans_dropped_total` 指标暴露出来。两个都试试，看哪个对你更有效！

### 怎么修！

Jaeger 客户端在把 span 发给 Jaeger Agent 的过程中，内部会把它们缓冲在一个队列里。出现丢弃的 span，只说明你的进程填满队列的速度超过了它卸载的速度。两种修法：

用环境变量 `JAEGER_REPORTER_MAX_QUEUE_SIZE` 增大队列长度。把 agent 挪得离进程更近，比如跑在同一台机器上，或者做成 sidecar。

### 其它可能

遗憾的是，此时还有另一种更难诊断的可能。默认情况下，你的进程会用 Thrift Compact over UDP 与 agent 通信。UDP 是尽力而为的协议，数据包可能在 agent 和进程双方都不知道的情况下被丢掉。这种情况下我建议参考 [node exporter](https://github.com/prometheus/node_exporter) 之类的工具发布的网络指标。

另外，如果你的客户端已经跟上了 Thrift 协议的最新变更，agent 会打印 `jaeger_agent_client_stats_batches_received_total` 和 `jaeger_agent_client_stats_batches_sent_total`。用这两个值可以判断批次是否在客户端与 agent 之间被丢弃。不过这并非普遍支持。

> 💡 **译注**：这一节是全文最容易被跳过、却最该记住的地方。「进程内队列没满、agent 队列也没满，但 span 就是少了」——这种情况下所有基于队列长度的指标都是健康的，因为丢包发生在内核的网络栈里，应用程序根本没参与。这也解释了为什么 Jaeger 默认走 UDP：span 是高频、可丢弃的遥测数据，为了不让采集拖慢业务请求，牺牲可靠性换低开销是合理取舍。要判断是不是走这条路，只能看接收侧网卡的丢包计数（`node_network_receive_drop_total` 一类），而且要在**两端**都看：发送侧可能是 socket buffer 溢出（`send` 阻塞被跳过），接收侧可能是内核 buffer 满。真要根治就得换传输——比如把 agent 做成 sidecar 走 loopback（几乎不丢），或者改用 gRPC exporter 直连 collector。

## Agent

在 agent 上，我建议关注 `jaeger_agent_thrift_udp_server_packets_dropped_total`。这个指标表示 agent 在把 span 转发给 Jaeger Collector 的过程中，清空自己队列的速度是否不够快。

### 怎么修！

如果你看到这个指标出现尖峰，可以考虑：

增大队列长度。注意不同协议有不同的开关，大多数人用的是 jaeger-compact。

```
--processor.jaeger-binary.server-queue-size int         length of the queue for the UDP server (default 1000)
--processor.jaeger-compact.server-queue-size int        length of the queue for the UDP server (default 1000)
--processor.zipkin-compact.server-queue-size int        length of the queue for the UDP server (default 1000)
```

增加 Jaeger Agent 的数量来更好地分散负载，或者增加 Jaeger Collector 的数量让它们消费得更快。

另外也值得检查 `jaeger_agent_client_stats_batches_received_total` 之类的指标，判断流量在 agent 之间是否不均衡。

## Collector

Jaeger Collector 也有队列，但略有不同，因为它依赖 Kafka、Elasticsearch 或 Cassandra 这样的外部后端。这里要盯的指标是 `jaeger_collector_spans_dropped_total`。Kafka 消费 span 通常非常快，所以在我们的基础设施里，这是最不可能出现丢弃 span 的地方之一。

### 怎么修！

你大概已经猜到套路了：去配置那个队列！

调整 collector 队列性能有两个主要选项。在 Grafana Labs，我们把队列长度设为 10000、worker 数设为 100（仅供参考）。

```
--collector.num-workers int                       The number of workers pulling items from the queue (default 50)
--collector.queue-size int                        The queue size of the collector (default 2000)
```

如果你想做点实验，有个新选项可以配置 collector 队列可用的最大内存。这个选项可能带来更高的 CPU，但好处是会发布 span 大小的指标。

```
-collector.queue-size-memory uint                (experimental) The max memory size in MiB to use for the dynamic queue.
```

如果你在这儿遇到持续性的问题，我还会考虑检查 `jaeger_collector_save_latency` 直方图，并据此调整你的后端。

## Ingester

ingester 是 Jaeger 基础设施里唯一没有内部队列的组件，因为它靠 Kafka 来排队。ingester 里的错误以及对后端的延迟通常只会让摄入变慢，但不一定导致 span 被丢弃。对 ingester，我主要看错误与延迟，确保 span 被及时写入你的后端。在我们的场景里，就是 `jaeger_cassandra_errors_total` 和 `jaeger_cassandra_latency_ok` 直方图。

另一个指标 `jaeger_ingester_sarama_consumer_offset_lag` 也有助于判断 ingesters 是否在 Kafka 队列上落后了。

### 怎么修！

如果你的 ingester 无法成功把 span 卸载到后端，你就得研究后端的指标和配置并相应调整。也许是时候把集群扩容了？

## 小结：队列，队列，还是队列

好了，就这些！如你所见，减少丢弃的 span 大体上就是队列管理的问题。如果 span 在被丢弃，你可以增大队列长度、降低到管道下一阶段的延迟，或者提高下一阶段的容量。

这篇指南肯定不穷尽。Jaeger 还暴露了大量其它指标，帮你描述系统、理解 span 为什么会丢。去 curl 一下 `/metrics`，读读[代码](https://github.com/jaegertracing/jaeger)，然后建更好的 dashboard 吧！

---

## 总结

- **排查顺序就是数据流顺序**：进程内 reporter → agent → collector → ingester，从产生端一路向外看，先定位「哪一级的丢弃指标在涨」，再谈调参；跳着猜几乎一定会浪费时间。
- **默认值普遍偏小**：agent UDP 队列默认 1000、collector 队列默认 2000 配 50 worker，对高吞吐场景很快成为瓶颈；Grafana Labs 自己的 10000 / 100 是个有参考价值的起点，但不是通用答案（原文也标了 YMMV）。
- **UDP 是排查盲区**：所有队列指标都健康而 span 仍然缺失时，怀疑点要转到网络层，并且两端都要看丢包计数；根治手段是改传输方式或把 agent 拉到本机/sidecar。
- **ingester 不会丢 span，只会变慢**：它没有内部队列，排队由 Kafka 承担，所以症状是 `consumer_offset_lag` 上升与写入延迟，而不是丢弃计数；对应动作是查后端（如 Cassandra）容量，而不是调队列。
- **先刷新再排查**：Jaeger UI 命中但未完全摄入的近期 trace 会长得像「span 丢了」，这一条能省掉大量无效的架构排查。
