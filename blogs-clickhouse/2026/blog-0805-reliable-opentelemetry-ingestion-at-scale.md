# 在超大规模下保证 OpenTelemetry 摄入的可靠性

> 原文标题：Ensuring reliable OpenTelemetry ingestion at scale
> 原文链接：https://clickhouse.com/blog/reliable-opentelemetry-ingestion-at-scale
> 发布日期：2026-08-25
> 原文作者：Tommy Li

---

## 核心要点

- LogHouse 的 OTel 管道现在每秒摄入 **5000 万个事件**，存着 **177 PiB** 未压缩数据，数据源覆盖 ClickHouse server 与 keeper、内部 Kubernetes 服务、外部云厂商基础设施等。
- 每秒 5000 万事件约等于 **10 GB/s（压缩后）** 的流量，内存队列根本吸收不了哪怕最短的下游中断；`file_storage` 的本地 WAL 排空 **1 TiB 积压要 4 小时**，而且 FIFO 顺序会把最新数据堵在最后。
- 最终架构是**优先级故障转移 + S3 溢出**：正常时流量直达 ClickHouse，只有在真回压时才切到 S3，避免为 5000 万事件/秒的规模付全年 **10 万到 50 万美元**的 PUT 请求账单。
- 两个关键配置细节：ClickHouse exporter 的 `sending_queue` 必须**关闭**（否则错误被吞、故障转移延迟），S3 exporter 的 `sending_queue` 必须**开启**（否则两级都报不健康，connector 会停发并缓冲到 OOM）。
- 回灌侧是一个独立的无状态 catchup collector：靠 blob 存储的**事件通知**（S3 → SQS）驱动，队列空时缩容到 0，与实时流量完全隔离、可独立扩缩。
- 实测 gameday：把一个 staging region 的 LogHouse 集群硬停 **1 小时**（稳态 12 万事件/秒），故障转移自动发生、gateway 资源占用无变化；架构从每秒 1000 万事件无缝扩到 5000 万，现已推向 ClickStack Cloud 的 OTLP 摄入端点。

## 导读

这篇文章回答的问题是：当日志/指标/链路的产生速率无法预测、下游 ClickHouse 又必然会有抖动时，摄入管道怎么做到不丢数据、不让新数据排在积压后面、还不必按峰值永久扩容。作者给出的答案不是引入 Kafka，而是用 OTel 自带的 `failoverconnector` 把 blob 存储当成「泄压阀」，只在回压窗口付费，再用事件通知把数据捞回来。读完你能拿到一套完整的取舍链条：为什么内存队列不行、为什么本地 WAL 不行、为什么 Kafka 也不选，以及每个决定背后的成本与运维账。

---

LogHouse 是我们为 ClickHouse Cloud 打造的内部可观测性平台，之前已经公开写过它。最近一次我们写到[整个平台跨过一千万亿行](https://clickhouse.com/blog/a-quadrillion-rows-across-the-three-cloud-scaling-loghouse)，而 OpenTelemetry 是其中占比可观且增长最快的一块——它在我们整套技术栈中充当日志、指标和链路的统一采集层。

今天，我们的 OTel 管道每秒摄入 **5000 万个事件**，存储 **177 PiB** 未压缩数据，采集范围包括 ClickHouse server 与 keeper、内部基于 Kubernetes 的服务、外部云厂商基础设施等等。本系列的上一篇文章预告过一个自建的、后端接 S3 的管道，用来给我们基于 collector 的摄入路径补上持久性。这篇文章我们把完整架构以及走到这一步的历史讲清楚。

## 历史 {#history}

### 第 1 次迭代：agent 到 gateway

我们的第一次迭代就是你在每个 OTel 参考部署里都能看到的那套：两层管道，节点本地的 agent 把数据喂给一组共享的 gateway。

![OTel 两层管道：agent 到 gateway](https://clickhouse.com/uploads/otel_ingestion_aug2026_image6_c4ce0e0460.png)

agent 以 DaemonSet 形式跑在每个 Kubernetes 节点上，抓取 pod 日志，接收指标和链路。这是一个资源受限的环境——我们希望把尽可能多的节点内存留给真正的业务负载——所以 agent 只挂资源属性、做最轻微的攒批，然后把数据转发给 gateway 层。

gateway 才是可扩展的一层，用来做更重的处理。在那一层我们可以分配更多内存来积累更大的插入批次，而这正是 ClickHouse 最喜欢的形态。

我们选择它的理由和所有人一样：这是最无聊的默认方案，但它能覆盖 99% 的使用场景。

### 撑不住压力

我们很快发现，这套架构扛不住来自数据库的回压。默认情况下，gateway 会把待发出的数据放进内存队列，再发往远端下游的 ClickHouse。每秒 5000 万事件折算成 **10 GB/s（压缩后）** 的数据量，意味着即便最短的下游中断，从经济上讲也不可能靠内存吸收。

会碰到回压的原因是：我们无法控制、也无法可靠预测生产者产生遥测数据的速率。LogHouse 从 ClickHouse server 与 keeper、Kubernetes 服务、云厂商基础设施，以及我们整个机队里的其他系统采集数据。在任何时刻，这些生产者都可能以超过下游系统预置摄入能力的速率发出数据。

持续增长相对好办。当遥测总量随时间上升时，我们可以手工加容量，或者靠自动扩缩响应。短时尖峰就麻烦得多。机队的一部分出故障，可能突然产生海量日志；或者某个被大量使用的服务在某个 region 出现突发流量。这些事件体量可能很大，但往往持续时间太短，不值得触发一次扩容；而如果按「吸收一切可能的尖峰」去预置容量，那些容量绝大多数时间又会闲置。

所以我们按**预期的持续吞吐**加适当余量来定 LogHouse 的规格，而不是按能想象到的最大突发来定。摄入管道必须吸收「遥测产生速率」与「ClickHouse 可接受速率」之间的临时错配——不丢数据、不让新遥测排在积压之后延迟处理、也不需要为峰值需求永久预置容量。这个约束决定了本文后面每一个架构决策。

### 第 2 次迭代：本地预写日志

内存不够时，显而易见的下一步就是磁盘。OTel collector 内建了一个叫 [`file_storage` extension](https://opentelemetry.io/docs/collector/resiliency/#persistent-storage-write-ahead-log---wal) 的功能，正是为此而生。启用后，collector 所有待发出的数据都会先写入本地预写日志，再发往下游。

![OTel collector 的本地 WAL](https://clickhouse.com/uploads/otel_ingestion_aug2026_image2_fbdca15e41.png)

纸面上讲，这解决了我们的问题。磁盘比内存更便宜、更密集，所以我们可以预置足够的缓冲空间，吸收哪怕最长的数据库中断。此外，重启也不会再丢掉在途批次。

遗憾的是，这同样达不到我们的要求。用 PVC 给 WAL 做后端，意味着 gateway 必须以 StatefulSet 部署。大部分 pod spec 变成了不可变的，过去例行公事的滚动发布，现在必须仔细规划和执行。

其次，它撑不起我们需要的性能。下游数据库健康时吞吐稳定，但在下游回压期间及之后 WAL 体积变大时，吞吐就会下降。据我们观察，排空 1 TiB 的积压大约要 **4 小时**。以我们的遥测量，数据库哪怕只是短暂停顿，也会产生需要数小时才能排空的 WAL 积压。这种情况下水平扩容帮不上忙，因为 WAL 是按 pod 的，既不可拆分也不可分发。

更糟的是，WAL 大致按 FIFO 顺序消费。一次中断之后，新遥测会排在日志末尾，堵在停顿开始以来累积的所有数据后面。而这些恰恰是最需要新数据的场景。

于是我们搞了个很别扭的变通：当 WAL 大到新数据会被延迟数小时，我们就直接截断它。我们费了力气、花了成本为遥测建起持久化存储，然后又例行地把数据扔掉。这说明 collector 的 WAL 不是适合我们的方案。

### 那 Kafka 呢？

任何熟悉大规模遥测管道的人此刻大概都在想 Kafka。标准打法是：在 agent 和 gateway 之间放一个流式系统，比如 Kafka、Warpstream 或 Pulsar。gateway 就变成一个简单的无状态层去消费流，由流来吸收回压并独立扩展。这是一个被充分理解的模式，在规模下也站得住，能解决我们的很多问题。

![在 agent 与 gateway 之间插入 Kafka](https://clickhouse.com/uploads/otel_ingestion_aug2026_image4_3cef310ad1.png)

我们认真考虑过，但决定不走这条路。这是运维层面的决定，不是对这项技术的否定。我们基础设施的其他地方都没有部署 Kafka。采用它意味着要在所有云 region 里立起一个新的 tier zero 服务，需要投入大量专业能力和精力：部署、容量规划、调优、值班、升级，全都为了这一个用例。

所以我们退后一步，问自己一个问题：我们到底想从遥测摄入管道里得到什么？

## 设计第 3 次迭代 {#designing_iteration_3}

结合 collector 架构的两代尝试，以及我们对 Kafka 方案的调研，需求的轮廓已经很清晰。第三次迭代必须满足四个约束：

1. **不为原始遥测引入外部排队系统。** 我们不打算为了在热路径上缓冲数据，就再扛一个像 Kafka 那样的有状态服务的运维负担，也无法接受 Kafka 的队头阻塞。
2. **规模下成本可接受。** 遥测是成本中心，我们部署的一切都会计入云业务的毛利。
3. **故障下可靠。** 管道必须能吸收 ClickHouse 任意时长的回压而不丢数据。
4. **开源。** 我们希望继续与客户运行 ClickHouse 和 OTel 的方式保持一致。

有两个洞见塑造了我们的设计。

第一是 blob 存储。S3、GCS、Azure Blob 容量无上限、持久、免维护，而且已经是我们云平台的核心组件。

第二是**基于优先级的故障转移**。OTel collector 自带一个 `failoverconnector`，它把数据路由到主目标，只有在检测到主目标失败时才回落到备目标。这给了我们一条路：把 ClickHouse 留在热路径上，同时把 blob 存储当成一个只在回压期间才打开的泄压阀。

这对成本控制至关重要。按我们的全量摄入速率把所有数据都写进 blob 存储，成本会高得离谱：每秒 5000 万事件的规模下，光 PUT 操作的费用就远超存储账单。对象存储「持有」数据很便宜，「高速写入」却很贵。按今天的量估算，我们自己的负载一年仅 API 费用就在 **10 万到 50 万美元**之间；以我们的指数增长速度，这完全不可持续。基于优先级的故障转移意味着我们只在 ClickHouse 不可用的间歇窗口里付那些 PUT 费用；正常运行时，遥测直接进 ClickHouse。

一旦数据溢出到 blob 存储，我们就依赖**事件通知**把 blob 捞出来，用另一个 collector 写回 ClickHouse。这也是 blob 存储的基本能力：某些操作（比如产生新对象）的记录可以连同对象元数据一起发布到队列上。相比列出整个 bucket 再对进度做 checkpoint，这个模型更简单、也更可扩展。

> 💡 **译注**：这里的关键是把「持久性」和「热路径」解耦。传统做法（WAL、Kafka）把持久化塞在写入路径上，于是持久化的代价（延迟、IO 争用、有状态运维）变成了恒定开销；而 blob 存储方案只在故障窗口才付出写放大和 API 费用，正常路径上它根本不存在。代价是恢复语义变复杂了——你得到的是「最终不丢」，不是「顺序不丢」。

### 如果 blob 存储也挂了怎么办？

在这个节点上这是个合理的问题，尤其考虑到 ClickHouse Cloud 本身也是靠 blob 存储支撑的。blob 存储的一次硬故障会同时打掉主路径和备份路径，溢出机制在这里救不了我们。

不过完整的 S3 故障很罕见，而且属于与我们要防范的那类不同的失败。我们考虑过把溢出用的 bucket 放到与其服务的 LogHouse 集群不同的 region，但跨 region 运送溢出批次的出网费用，对这个概率极低的情况来说太贵了。

所以我们转而围绕更常见的失败模式来设计。blob 存储经常出现部分性劣化，表现为对特定 key 或前缀的严重限流。我们把溢出的批次分散到很宽的键空间上，这样故障转移期间没有哪个前缀会独自承载全部压力。这之所以可行，是因为事件通知里带着对象的完整 key，所以 key 的结构完全可以是不透明的，不需要为范围扫描做优化。

## 新管道 {#the_new_pipeline}

![第 3 次迭代的完整架构](https://clickhouse.com/uploads/otel_ingestion_aug2026_image1_4426b7faf0.jpg)

需要新增的部件不多。在云侧，我们引入一个 S3 bucket，每种遥测信号一个前缀。每个前缀都有对应的事件通知和 SQS 队列。在我们的 Kubernetes 基础设施内，agent 层保持不变；gateway 层是无状态的，由 failover connector 负责路由到健康目标。然后我们有一个独立的 catchup receiver，从 SQS 轮询事件通知并插入 ClickHouse。数据库不健康时，通知就在 SQS 里堆积。

{{< figure src="/images/posts/clickhouse/blog-0805-reliable-opentelemetry-ingestion-at-scale/01-flow.svg" caption="第 3 次迭代的数据流：gateway 用 failoverconnector 按优先级选出口，正常直写 ClickHouse，回压时溢出到 S3 并靠事件通知回灌。" >}}

### Failover connector

在 OTel 中，[connector](https://github.com/open-telemetry/opentelemetry-collector/blob/main/connector/README.md) 是一种同时充当 receiver 和 exporter 的组件。[failover connector](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/connector/failoverconnector) 接收一组按优先级排列的 pipeline，把进来的批次路由到优先级最高且健康的那个 pipeline。它本身不做健康检查，而是检查每条 pipeline 的执行结果。

有一个坑：ClickHouse exporter 上的 sending queue 必须禁用，否则任何错误都会被隐藏，故障转移会被延迟。最佳实践是在所有 OTel exporter 上启用 sending queue，但那样会把同步 pipeline 变成异步 pipeline，从而延迟回压信号到达 failover connector。为避免这一点，connector 自身支持 sending queue，于是它就位于路由决策的上游。

我们也不希望任何短暂的网络错误或 ClickHouse 的单个查询失败就触发一次完整故障转移，所以仍然在 exporter 里通过 `retry_on_failure` 启用行内同步重试。

在 blob 存储 exporter 上我们反着来：我们希望失败对 failover connector **隐藏**。因为只有两个优先级，我们要避免两级都向 connector 报告不健康——那会导致 connector 停止向下游发送数据，转而在自己的 sending queue 里缓冲，直到恢复出一个健康目标。所以我们通过在 blob 存储 exporter 上启用 sending queue，把单批次失败隐藏起来。如前所述，我们设计的 key 格式就是为了避开 blob 存储常见的限流。再配上激进的 retry 策略，这给了我们足够强的持久性保证，同时避免中断期间 OOM 的风险。

> 原文此处嵌入了一个可交互的 failover connector 演示页面，由站点自带脚本渲染，无法在纯文本中还原；机制即上面描述的「按优先级选第一个健康的 pipeline」。

综合起来，我们得到一条满足全部要求的管道。正常运行时，数据直接流入 ClickHouse。瞬时错误由行内重试覆盖，永远不会触发故障转移。如果真出现来自 ClickHouse 的回压，故障转移会自动把流量切到 S3。ClickHouse 恢复后，failover connector 自动检测到并把实时流量切回来。实时流量永远不会排在 S3 里的积压后面。

```yaml
connectors:
  failover/logs:
    priority_levels:
      - [logs/clickhouse]
      - [logs/s3]
    retry_interval: 30s
    sending_queue:
      enabled: true
      queue_size: 10000
service:
  pipelines:
    logs:
      receivers: [otlp]
      exporters: [failover/logs]
    logs/clickhouse:
      receivers: [failover/logs]
      exporters: [clickhouse]
    logs/s3:
      receivers: [failover/logs]
      exporters: [awss3/logs]
exporters:
  clickhouse:
    endpoint: ""
    connection_params:
      async_insert: "1"
      wait_for_async_insert: "1"
    ...
    sending_queue:
      enabled: false
    retry_on_failure:
      enabled: true
  awss3/logs:
    s3uploader:
      s3_base_prefix: logs
      s3_bucket: ""
      ...
    sending_queue:
      enabled: true
      queue_size: 10000
```

### Catchup receiver

数据一旦故障转移到 blob 存储，我们就靠事件通知来驱动写回 ClickHouse。各大云厂商都以至少一次投递的语义把这一能力接到自己的队列系统里（SQS、Event Hubs、PubSub）。OTel collector 的 blob 存储 receiver 可以指向这些队列，消费通知并处理 blob。

我们的 catchup collector 部署非常简单。用 blob 存储 receiver，我们把无状态 collector 作为 Kubernetes Deployment 运行，从队列轮询事件。队列为空时，这些 collector 缩容到零。它与 gateway 是完全独立的部署，所以实时流量和补齐互不干扰，可以各自独立扩缩。

![Catchup collector 从队列拉取溢出批次](https://clickhouse.com/uploads/otel_ingestion_aug2026_image8_halfsize_hires_fixed_7ee1998e69.png)

故障转移之后，事件会被投递到队列。collector 拉取事件、下载 blob，并尝试同步插入 ClickHouse。所有富化和处理都已在 agent 与 gateway 层完成，所以这些批次可以原样灌进数据库。如果 ClickHouse 仍不可用，插入失败，消息留在队列里，下次轮询时重试。

```yaml
receivers:
  awss3/logs:
    s3downloader:
      s3_bucket: ""
      s3_prefix: logs
    sqs:
      queue_url: ""
exporters:
  clickhouse:
    endpoint: ""
    connection_params:
      async_insert: "1"
      wait_for_async_insert: "1"
    ...
    sending_queue:
      enabled: false
    retry_on_failure:
      enabled: true
service:
  pipelines:
    logs:
      receivers: [awss3/logs]
      exporters: [clickhouse]
```

与把遥测数据流经 Kafka 不同，这个通知队列是轻量的。只有发生溢出时才有消息投递，而且消息本身只有几百字节，装的是对象 key，而不是几 MB 的原始数据批次。

### 实战中的故障转移

为了验证这个设计，我们跑了一次端到端的 gameday，看管道在压力下如何响应。我们把完整的下游中断作为最极端的测试：摄入能力降为零，所有进来的遥测都会造成持续回压。

在第 1 次迭代里，ClickHouse 一出事，我们的 gateway 几分钟内就会 OOM 崩溃。在第 2 次迭代里，我们能扛住数小时的中断，但超过 30 分钟就会产生排不掉的 WAL 积压。为验证第 3 次迭代，我们把 staging region 的一个 LogHouse 集群硬停整整一小时。这个 region 稳态下每秒处理 **12 万个事件**。

![故障转移期间按 exporter 分组的日志写入速率](https://clickhouse.com/uploads/otel_ingestion_aug2026_image5_9d61ab8e10.png)

这是按 exporter 分组的 `otelcol_exporter_sent_log_records_total` 指标。黄色柱代表写入 ClickHouse exporter 的日志速率，绿色是写入 S3 exporter 的速率。数据库停止时，故障转移自动发生，之后日志以稳定速率流向 S3。在故障转移期间和之后，我们观察到 gateway collector 的资源占用没有任何变化。

一小时后，我们重启了 LogHouse 集群。

![恢复后自动切回 ClickHouse 并开始排空积压](https://clickhouse.com/uploads/otel_ingestion_aug2026_image3_fbcba8e97f.png)

立刻就能看到：写入 S3 的记录掉下来，写入 ClickHouse 的记录恢复。此外，顶部的蓝色柱代表 catchup collector 发往 ClickHouse 的日志。中断期间它一直在尝试处理溢出通知但不断失败，ClickHouse 恢复后它成功了，并开始排空队列。

## 结论 {#conclusion}

我们最初那条管道很脆弱，根本不敢信。数据库每一次抖动都会带来 OOM、崩溃循环和运维琐事。今天我们运行着一套高度可靠、高度定制的 collector 架构，已经吸收过多次数据库中断而没有丢数据。由于我们干掉了本地 WAL 用的 PVC，整套栈在运维上更轻，成本也显著更优。

代价当然也有。每扩展一个新 region，都要为额外的 bucket、队列和事件通知做更多基础设施搭建。我们也接受了更复杂的 collector 配置。异步恢复设计还让中断的恢复阶段引入了一层模糊性：积压排空期间，我们知道总共还剩多少数据，但不知道具体哪些数据还没到，比如某个特定 pod 的遥测。

这套架构首次部署时是每秒 **1000 万事件**，之后无缝扩到了 **5000 万**。这给了我们信心，把它推到 ClickStack Cloud——我们完全托管的可观测性服务——的 OTLP 摄入端点上。

---

## 立即开始

想看看 ClickStack 在你自己的数据上表现如何？几分钟就能上手 ClickHouse Cloud 里的 Managed ClickStack，并获赠 300 美元的免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=o11y&loc=blog-cta-1644-get-started-today-sign-up&utm_blogctaid=1644)

---

## 总结

- **回压不是异常，而是设计输入。** 生产者速率不可控，按持续吞吐加余量定规格、把峰值交给溢出机制吸收，比按理论峰值永久预置便宜得多。
- **本地 WAL 的瓶颈不在容量而在顺序。** `file_storage` 能撑住长中断，但排空速率（1 TiB / 4 小时）和 FIFO 语义让新数据排在积压之后，还会迫使 gateway 变成 StatefulSet。
- **不引入 Kafka 是一笔运维账，不是技术判断。** 为一个用例在所有 region 立起新的 tier zero 有状态服务，学习与值班成本远超收益；blob 存储既是现有资产，又天生免运维。
- **优先级故障转移把「持久化成本」从恒定变成按需。** 全量写 S3 一年要 10–50 万美元的 PUT 费用，只在中转窗口写就完全可接受。
- **`sending_queue` 的开关方向决定故障转移是否及时。** 主路径关掉（让错误上行、回压即时），溢出路径打开（让单批次失败被吸收、避免两级同时不健康）。
- **恢复阶段要接受「知道总量、不知道明细」。** 这是异步溢出设计的固有代价，对定位「某个 pod 的遥测到没到」这类问题要另找依据。

一句话概括：把 blob 存储当泄压阀、把事件通知当回灌驱动，就能在不引入外部流式系统的前提下，让一条每秒 5000 万事件的 OTel 管道既扛得住长时间下游中断，又不为峰值买单。
