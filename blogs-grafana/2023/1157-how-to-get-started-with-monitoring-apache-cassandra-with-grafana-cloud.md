# 如何用 Grafana Cloud 开始监控 Apache Cassandra

> 原文标题：How to get started with monitoring Apache Cassandra with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-get-started-with-monitoring-apache-cassandra-with-grafana-cloud/
> 发布日期：2023-04-11

---

## 核心要点

- Grafana Cloud 新增 Apache Cassandra 集成，装好后自动注入 3 张预置仪表盘（overview / nodes / keyspace）与一组关联告警
- 集成底层复用开源 `jmx_exporter`，把 JMX 目标的 mBean 抓成 Prometheus 指标，**必须在集群每一个节点上**都部署
- 告警默认阈值：读/写延迟超过 200ms 持续 5 分钟（`HighReadLatency` / `HighWriteLatency`）、compaction 待处理任务超过 30 个持续 15 分钟（`HighPendingCompactionTasks`）
- 关键指标覆盖 JVM 内存、节点间跨节点延迟、缓存命中率与客户端请求延迟计数，能一眼看出慢节点
- Cassandra 是基于 Java 的应用，GC 暂停直接影响查询响应时间；keyspace 仪表盘同时盯 repair 任务，repair 不跑或跑不完会导致数据不一致甚至丢失

## 导读

Cassandra 集群通常承载关键的高写入量业务，一旦性能劣化或不可用，代价是收入、口碑，甚至合规问题——所以监控它不是可选项。这篇短文介绍的是 Grafana Cloud 新上线的 Cassandra 集成：装完之后你不需要自己拼仪表盘、自己写告警规则，三张预置面板加一组默认告警会直接落到账号里。文章按「为什么要监控 → 集成靠什么采数 → 三张面板分别看什么 → 五类告警阈值多少」的顺序讲，重点解释了 keyspace 面板里的 repair 任务为什么值得盯、compaction 堆积意味着什么。适合手上就有 Cassandra 集群、想半天内把基础可观测性搭起来的人。

---

Apache Cassandra 是一个高度可扩展的开源 NoSQL 数据库系统，设计目标是跨多台商用服务器处理海量数据，并且没有单点故障。

[Apache Cassandra](https://cassandra.apache.org/_/index.html) 可以单节点运行，但只有在集群部署时才真正有意义。这个系统针对高写入吞吐做了优化，以能轻松处理大数据负载且延迟极低而著称。

Apache Cassandra 集群常用于关键的高流量应用。因此，监控它们的可用性与性能没有商量余地。集群性能不佳或不可用会带来收入损失、品牌声誉受损，甚至可能导致法律或监管后果。通过监控集群的性能与可用性，运维人员可以在问题影响业务运营之前发现并解决它们。

为了让这件事更简单，我们很高兴地宣布 Grafana Cloud 现在提供 [Apache Cassandra 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-apache-cassandra/)，其中包含一组预置 Grafana 仪表盘、帮助你跟踪数据库延迟与 compaction 的告警，以及更多内容。

下面走一遍如何轻松创建 Grafana Cloud 账号并开始监控你的 Apache Cassandra 集群！

## 在 Grafana Cloud 中配置 Apache Cassandra 集成

Apache Cassandra 集成利用开源 [jmx_exporter](https://github.com/prometheus/jmx_exporter) 项目生成的指标——它是个采集器，可以抓取并暴露某个 JMX 目标的 [mBean](https://docs.oracle.com/javase/tutorial/jmx/mbeans/index.html)。你需要在集群的*所有节点*上部署它，不过不用担心——我们会带你在 Grafana Cloud UI 里走完所需步骤。这个集成使用的 cassandra.yaml 配置文件基于 Apache Cassandra 的[示例配置](https://github.com/prometheus/jmx_exporter/blob/main/example_configs/cassandra.yml)。

按以下简单步骤，你就可以开始用 Grafana Cloud 监控 Apache Cassandra 部署：

1. 使用 Apache Cassandra 集成需要一个 Grafana Cloud 账号。如果你还没有 Grafana Cloud 账号，可以[立即注册一个免费账号](https://grafana.com/auth/sign-up/create-user)。
2. 在 Grafana Cloud 上的 Grafana 实例中，用左侧导航找到 **Connections Console**（Home > Connections > Connect data）。
3. 安装 **Apache Cassandra Infrastructure Integration**，并配置 Grafana Agent 采集它的日志与指标。更多信息请参考[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/)的文档。关于为该集成配置 [Grafana Agent](https://grafana.com/docs/agent/latest/) 的细节，请参考 [Apache Cassandra 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-apache-cassandra/)文档。

> 💡 **译注**：为什么非得每个节点都装 `jmx_exporter`？因为 Cassandra 的绝大多数指标是**节点本地**的 JMX mBean——每个节点自己维护 SSTable 数量、compaction 队列、GC 统计、缓存命中率，没有跨节点的汇总端点。jmx_exporter 以 Java agent 形式挂在同一台机器的 JVM 进程上，通过本地 JMX 连接读取这些 mBean，再暴露成 `/metrics`。所以少装一个节点，在仪表盘上就表现为「这个节点的所有面板空着」，而不是报错——排查时先看 `up` 序列是否少了一个 instance，比盯着延迟图更有效。

下图示意指标从 Cassandra 节点到 Grafana Cloud 的路径——注意抓取是每个节点一个 target：

```
┌─────────────────────────────────────────────────────────┐
│ 每个 Cassandra 节点都要装一份                           │
│ (node-1 / node-2 / node-3)                              │
│   Cassandra JVM                                         │
│     ├── mBean：Table / Compaction / GC / Cache          │
│     └── jmx_exporter（Java agent）                      │
│                                                         │
│            │ 本地 JMX 读取                              │
│            ▼                                            │
│       :7070/metrics   （jmx_exporter 默认端口）         │
└─────────────────────────────────────────────────────────┘

              │ Prometheus 抓取（每节点一个 target）
              ▼
┌─────────────────────────────────────────────────────────┐
│ Grafana Agent                                           │
│   抓取 → remote write                                   │
└─────────────────────────────────────────────────────────┘

              │ remote write
              ▼
┌─────────────────────────────────────────────────────────┐
│ Grafana Cloud                                           │
│   3 张预置仪表盘：overview / nodes / keyspace           │
│   + 一组默认告警（读延迟 / 写延迟 / compaction 堆积）   │
└─────────────────────────────────────────────────────────┘
```

## 开始用 Grafana 监控 Apache Cassandra

集成安装完成后，你会看到为 Apache Cassandra 预置的三张仪表盘，以及一组相关告警，它们会被自动安装进你的 Grafana Cloud 账号。

### Apache Cassandra 总览仪表盘

这张 Grafana 仪表盘基于内嵌 Prometheus exporter 暴露的全部指标，给出 Apache Cassandra 实例的整体概览。

重点监控的指标如下：

- jvm_memory_usage_used_bytes
- cassandra_messaging_crossnodelatency_seconds
- cassandra_cache_hitrate
- cassandra_clientrequest_latency_seconds_count

总览仪表盘可以用来查看单个或全部 Apache Cassandra 集群。你还能看到自己在监控多少个集群与节点，以及不可用节点数量。

除了可以深入查看读写延迟的多个面板，你还能看到平均*键缓存命中率*（key cache hit ratio），它表示系统从内存缓存取数据、而非做磁盘读的频率有多高。命中率高说明系统资源利用效率好，能带来更好的性能。命中率低则可能说明需要调优或增加资源。

### Apache Cassandra 节点仪表盘

节点仪表盘让你深入查看特定的 Apache Cassandra 节点，一眼呈现该节点上最重要的指标。例如第一行展示节点的磁盘、CPU 与内存使用量。

这张仪表盘还提供*垃圾回收*（garbage collection）相关数据。这一点值得持续关注，因为 Apache Cassandra 是基于 Java 的应用，而 Java 用垃圾回收器管理内存。垃圾回收器会周期性释放应用不再使用的内存，这可能带来较长的暂停时间（pause time），进而影响查询响应时间。通过合理配置并监控垃圾回收，用户可以识别并调优垃圾回收器，从而减少暂停时间、提升整体系统性能。

### Apache Cassandra keyspace 仪表盘

Grafana Cloud 的 Apache Cassandra 集成还能帮你监控 keyspace。在 Apache Cassandra 中，keyspace 可以类比传统关系型数据库里的 database。这张预置 Grafana 仪表盘让你看到集群里有多少个 keyspace，以及它们占用了多少总磁盘空间。

这张仪表盘还能帮你监控集群上正在运行的*repair 任务*。

Repair 是 Apache Cassandra 中一项关键的维护操作。Repair 用于在节点之间同步数据、确保数据一致性。换句话说，它对防止数据丢失或损坏至关重要。如果 repair 没有定期运行，或没有成功完成，就会导致数据不一致，甚至可能数据丢失。

监控 repair 任务有助于发现 repair 过程中的问题或失败，例如节点离线或网络连接问题。

### Grafana Cloud 中的 Apache Cassandra 告警

这个集成还打包了若干实用告警。

以下是所包含告警的抽样。*注意：每个告警列出的阈值都是集成里的默认值，可以按你环境的需求进行配置。*

**HighReadLatency** 这条告警监控 `cassandra_table_readlatency_seconds_sum` 指标，当某个节点的延迟超过 200ms 并持续 5 分钟时告警。当人们需要极快的读、更快的写时会用 Cassandra。因此，尽快识别出性能不佳的节点非常重要。

**HighWriteLatency** 这条告警监控 `cassandra_table_writelatency_seconds_sum` 指标，当某个节点的延迟超过 200ms 并持续 5 分钟时告警。

**HighPendingCompactionTasks** 这条告警监控 `cassandra_compaction_pendingtasks` 指标，当 compaction 任务队列堆积时提醒你（超过 30 个任务并持续 15 分钟）。

Apache Cassandra 中的 compaction 是一项资源密集型操作，可能影响系统整体性能。Compaction 会把多个 SSTable（不可变数据文件）合并成一个文件，从而减少存储占用并提升读性能。但如果 compaction 任务没能及时完成，待处理任务就会累积，可能影响查询响应时间与整体系统性能。

对长时间积压的 compaction 任务告警，可以帮助管理员发现 compaction 过程中的潜在问题，例如磁盘空间不足、内存不足，或 compaction 配置不当。

## 进一步了解 Grafana Cloud 的 Apache Cassandra 集成

Grafana Cloud 这个新的 Apache Cassandra 集成所打包的仪表盘、指标与告警，可以帮助你即刻把 Apache Cassandra 监控跑起来。

试试我们的 Apache Cassandra 集成，并告诉我们你的想法！你可以在 [Grafana Labs 社区 Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

*Grafana Cloud 是上手指标、日志、trace 与仪表盘最轻松的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user)！*

---

## 总结

- **这套集成的价值是「开箱即用」而非「无所不能」**：三张面板加五类告警覆盖了 Cassandra 运维最常见的三类故障——节点慢（读写延迟）、后台作业堆积（compaction）、维护没做（repair），足够作为起点，但阈值都是通用默认值，必须按集群规模调整。
- **采集路径决定了排障方向**：指标来自每个节点上的 `jmx_exporter`，缺一个节点就缺一个节点的全部序列；因此「面板空白」优先查 exporter 与 `up`，而不是查 Cassandra 本身。
- **延迟告警盯的序列名容易被误读**：`cassandra_table_readlatency_seconds_sum` 是累计的延迟总和，它本身不是「当前延迟」。200ms 这个阈值只有在规则里对累计值做了增量换算才有意义，所以自己改写这些规则时务必用 `rate(..._sum)/rate(..._count)` 得到平均延迟，直接拿 `_sum` 比阈值只会得到一路递增的曲线。
- **GC 与 repair 是 Cassandra 特有的两个「沉默杀手」**：前者造成长暂停、表现为偶发超时；后者不跑则数据悄悄不一致。这两类问题不会体现在 QPS 上，只能靠专门的指标发现。
- 一句话：如果你的 Cassandra 还在裸奔，这套集成是成本最低的第一步；如果要上生产，接下来该做的是把阈值按自己的基线重写，并给 repair / compaction 加独立告警。
