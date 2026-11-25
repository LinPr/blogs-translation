# 弃用 Collector 的 Batch Processor

> 原文标题：Deprecating the Collector Batch Processor
> 原文链接：<https://opentelemetry.io/blog/2026/collector-batching-migration/>
> 发布日期：2026-11-11

---

## 核心要点

- 而 exporter 级批处理同时解决了这三个问题，还额外获得持久化队列支持
- 它的定位是「行为等价于原来的 batch processor，但内部使用新的队列批处理实现」
- 或改用 sizer: items / sizer: bytes 让容量语义更明确
- 在旧结构里，批处理发生在进入队列之前：批次被当成一个不可分割的单位入队
- 这更符合「队列是缓冲区，批次是传输优化」的直觉

## 导读

OpenTelemetry Collector 中的**批处理（batching）**是一个过程，用来确保请求对 exporter 而言大小合适——大到足以提升压缩效果、摊薄往返延迟，又不至于超出限制。批处理把运行 Collector 时对性能、可靠性和成本至关重要的若干关注点合在了一起。（全文分 6 个小节展开。）

---

自 OpenTelemetry 在 2019 年起步以来，它的 Collector 就一直包含一个 `batch` processor 组件，负责在把请求发往下游消费者之前合并与拆分请求、监控入站与出站超时，并在 pipeline 拥塞时抑制新请求。

> 💡 **译注**：`batch` processor 是 Collector 中最常被复制粘贴的配置片段之一。它位于 pipeline 中间，接收的是 Collector 内部的**内存表示**，因此它的尺寸参数只能是「item 数」（log record / metric data point / span 的条数），而无法表达字节数；它内部那个小队列也不支持持久化、并发上限与背压。这次迁移的本质，是把「队列 + 批处理」下沉到 exporter 的 `sending_queue` 里，让这两个原本分离的机制共享同一套语义。

## TL;DR

我们正在弃用 `batch` processor。批处理现在由 exporter 直接支持，称为 _exporter-level batching_；同时新增的 `queue_batch` processor 取代了原来的 processor 组件。队列与批处理行为被整合在一起，带来了下文所述的诸多改进。

在计划于 2027 年 2 月发布的 `v0.171.0` 中，大多数 exporter 的 exporter-level batching 将默认启用。不过，仅仅等新默认值生效是不够的：如果你的配置里还有 `batch` processor，你需要在 processor 本身被移除之前把它从 pipeline 中删掉。你也可以现在就通过修改配置来选择启用 exporter-level batching，如下所示。

**之前：**

<!-- prettier-ignore -->
```yaml
receivers:
  host_metrics:
    scrapers:
      cpu: {}

processors:
  batch:

exporters:
  otlp:
    ...
    sending_queue:
      enabled: true
      # batch not enabled

service:
  pipelines:
    metrics:
      receivers: [host_metrics]
      processors: [batch]
      exporters: [otlp]
```

**之后：**

<!-- prettier-ignore -->
```yaml
receivers:
  host_metrics:
    scrapers:
      cpu: {}

exporters:
  otlp:
    ...
    sending_queue:
      enabled: true
      batch:
        enabled: true

service:
  pipelines:
    metrics:
      receivers: [host_metrics]
      exporters: [otlp]
```

下图对比迁移前后数据在 pipeline 中的位置变化——批处理从 queue 之前移到了 queue 之后：

```
          迁移前                           迁移后

  ┌─────────────────────┐          ┌─────────────────────┐
  │receivers            │          │receivers            │
  └─────────────────────┘          └─────────────────────┘
             │                                │
             ▼                                ▼
  ┌─────────────────────┐          ┌─────────────────────┐
  │batch processor      │          │sending_queue        │
  │timeout: 200ms       │          │queue_size: 1000     │
  │size: 8192           │          │batch: enabled       │
  └─────────────────────┘          │consumers: 10        │
             │                     └─────────────────────┘
             ▼                                │
  ┌─────────────────────┐                     ▼
  │sending_queue        │          ┌─────────────────────┐
  │queue_size: 1000     │          │exporter             │
  └─────────────────────┘          └─────────────────────┘
             │
             ▼
  ┌─────────────────────┐
  │exporter             │
  └─────────────────────┘

  queue 里是已批量请求             queue 里是未批量请求
  1000 条 ≈ 上百万 items           1000 条仅数千 items
```

从核心仓库和各发行版中移除 `batch` processor 计划在 `v0.177.0`（2027 年 5 月）发布时进行。多数情况下，用户会偏好 exporter-level batching，即在 queue 之后做批处理。别担心，用替代品 `queue_batch` processor 在 processor 里做批处理依然可行。

## 为什么要替换 `batch` processor？

Collector 的 processor 消费与产出的是 OpenTelemetry 数据的内存表示。因此 `batch` processor 是以 _item 数_ 来配置的，也就是 log record、metric data point 和 trace span 的个体条数。它的默认设置是：

<!-- prettier-ignore -->
```yaml
processors:
  batch:                     # deprecated processor
    timeout: 200ms           # maximum delay
    send_batch_size: 8192    # minimum item count
    # send_batch_max_size:   # unlimited maximum item count
```

在基础配置中，`batch` processor 不施加最大 item 数限制。当两个限制都设置时，批处理逻辑会拆分和/或合并请求。例如：

<!-- prettier-ignore -->
```yaml
processors:
  batch:                       # deprecated processor
    timeout: 200ms             # maximum delay
    send_batch_size: 1000      # minimum item count
    send_batch_max_size: 5000  # maximum item count
```

到 2021 年，它的基本行为与默认设置实际上已经稳定下来。那时，`batch` processor 的用户已经指出了这一设计的三个主要局限，他们希望：

1. 控制尺寸上限，能以 _字节_ 为单位设置限制
2. 控制并发，能限制并发请求数
3. 控制背压与错误传播。

`batch` processor 内含一个小型内存队列。其生产端对 Go channel 做阻塞写，然后像这样向调用方返回成功：

```shell
batch.pending <- request
return nil
```

这是标准做法。问题在于，`batch` processor 内置的队列无法配置并发、背压或错误传播，更不用说用 storage extension 让队列持久化。

## 整合后的 exporter 级队列与批处理行为

对于选择使用通用 `sending_queue` 行为的 exporter，exporter-level batching 已普遍可用。排队与批处理行为是整合在一起的：

- 请求首先尝试进入队列。队列容量有限。队列满时，可以立即失败，也可以阻塞调用方。通常队列在接纳请求时就向调用方返回成功。不过也提供了等待响应的选项。
- 若干消费者并发地从队列中取出请求。若启用批处理，过小和过大的请求在交给消费者之前会被合并与拆分，而尺寸合适的请求则直接穿过 batcher。

离开这组合的队列与批处理逻辑后，请求会进入 exporter 配置的超时与重试逻辑。以下是默认配置：

<!-- prettier-ignore -->
```yaml
exporters:
  <exporter>:
    sending_queue:                   # exporter queue_batch behavior
      queue_size:        1000        # size limit
      sizer:             requests    # size is number of requests
      block_on_overflow: false       # no backpressure
      wait_for_result:   false       # no error propagation
      num_consumers:     10          # concurrency limit
      batch:
        enabled:         false       # batching disabled by default
        sizer:           items       # measure in items of telemetry
        min_size:        8192        # minimum number of items
        flush_timeout:   200ms       # maximum delay
```

细说如下：

- `num_consumers`：决定并发导出的数量
- `queue_size` 与 `sizer`：决定待处理数据的上限
- `block_on_overflow`：false 表示快速失败；true 表示一直等到 deadline
- `wait_for_result`：false 表示不等待确认；true 表示等待成功或失败
- `storage`：可选的 storage extension，用于持久化队列。

默认情况下，队列既不阻塞，也不等待结果，即会立刻向调用方返回成功或失败。

由于 exporter-level batching 是在排队行为稳定之后才引入的，批处理默认仍处于关闭状态。启用 exporter-level batching 后，`sizer`、`min_size` 与 `flush_timeout` 的默认值与原来的 `batch` processor 一致。

对今天的大多数 exporter 而言，你可以从默认的 `batch` processor 设置迁移过来：把它从 pipeline 中删掉，并启用 exporter-level batching。这样就用上面所示的默认设置开启了批处理：

<!-- prettier-ignore -->
```yaml
exporters:
  <exporter>:
    sending_queue:
      batch:
        enabled: true
```

细说如下：

- `enabled`：启用 exporter-level batching
- `sizer`：如何度量 batch 尺寸：items、bytes
- `min_size`：发送前 batch 的最小尺寸
- `max_size`：batch 的最大尺寸（可选）
- `flush_timeout`：发送前的最大延迟
- `partition`：细节见下文。

下图示意 `sending_queue` 内部各参数分别作用在哪一段：

```
                      来自 pipeline 的请求
                           │
                           ▼
┌───────────────────────────────────────────────────────────────────┐
│ sending_queue                                                     │
│ ┌───────────────┐       ┌───────────────┐       ┌───────────────┐ │
│ │               │       │               │       │               │ │
│ │     queue     │  ──▶  │    batcher    │  ──▶  │   consumers   │ │
│ │               │       │               │       │               │ │
│ │queue_size     │       │min_size       │       │num_consumers  │ │
│ │sizer          │       │max_size       │       │= 10           │ │
│ │storage        │       │flush_timeout  │       │               │ │
│ └───────────────┘       └───────────────┘       └───────────────┘ │
└───────────────────────────────────────────────────────────────────┘

  queue     请求先进队，按 sizer 计量，可按 storage 持久化
  batcher   从队列取出后按 min_size / max_size / flush_timeout 攒批
  consumers 并发取队列的 goroutine 数，配合 block_on_overflow 限流
```

### 迁移后的队列容量

把批处理搬进 `sending_queue`，也就把它搬到了队列的另一侧。在典型的 `batch` processor pipeline 中，exporter 的 `sending_queue` 出现在 `batch` processor 之后。若 pipeline 中已有 `batch` processor，默认尺寸的队列最多容纳 1000 个**已批量**的请求，所以在翻译现有配置时要小心。

使用 exporter-level batching 时，批处理发生在队列之后。此时队列持有的是从 pipeline 到达的单个请求，通常小得多。同样是 `queue_size: 1000`、以 requests 计量，所代表的数据量可能少得多。把 `batch` 从 pipeline 中删掉，可能导致队列持有的数据变少，从而引发溢出。

下图直观对比同样 `queue_size: 1000` 在两代配置下实际缓存的数据量差异：

```
  迁移前：queue 存「已批量」请求              迁移后：queue 存「未批量」请求

  ┌────────────────────────────┐            ┌────────────────────────────┐
  │ ▓▓▓▓▓▓▓▓▓▓▓▓ 1000 个请求   │            │ ▓▓▓▓▓▓▓▓▓▓▓▓ 1000 个请求   │
  │ 每个 = 8192 items          │            │ 每个 = 若干 items          │
  │                            │            │                            │
  │ 合计 ≈ 819 万 items        │            │ 合计 ≈ 数千 items          │
  └────────────────────────────┘            └────────────────────────────┘
         同样的 queue_size，缓存的数据量差了几个数量级
```

迁移到 `sending_queue` 批处理时，考虑调高 `queue_size`，以容纳适当数量的未批量请求。对内存队列（即不使用 `storage` extension）而言，理想情况下你希望队列至少能存下让 `num_consumers` 保持忙碌的数据量。根据调用方是否会阻塞，还应分配额外的队列空间，以撑过间歇性的导出失败。

当 `queue_size` 以 `items` 或 `bytes` 计量时，请求尺寸就没那么重要了。例如下面的队列最多存 100,000 items。每批最小 5,000 items，10 个消费者可以并发发送 50,000 或更多 items。队列还允许额外的 50,000 items 进入并等待结束，然后才阻塞或拒绝请求。

<!-- prettier-ignore -->
```yaml
exporters:
  <exporter>:
    sending_queue:
      sizer:         items    # size the queue in items, not requests
      queue_size:    100_000  # fits around 50-100 of SDK-size batches
      num_consumers: 10       # 10 workers will export batches
      batch:
        enabled:  true
        sizer:    items       # export size in items
        min_size: 5_000       # minimum size export
```

以 items 或 bytes 计量尺寸的队列让 `sending_queue` 的内存成本变得明确，而以 requests 计量的队列则可能持有大请求或小请求，内存占用随之波动。

当后端的限制也是以字节计时，用 bytes 会更有帮助。用 `max_size` 把每个请求压在限制之下：

<!-- prettier-ignore -->
```yaml
exporters:
  <exporter>:
    sending_queue:
      sizer:      bytes        # size the queue in bytes
      queue_size: 100_000_000  # 100 MB buffered
      batch:
        enabled:  true
        min_size: 1_000_000    # 1 MB batches
        max_size: 10_000_000   # stay under the backend's message limit
```

`items` 和 `bytes` 两种 sizer 都比 `requests` 更耗 CPU，其中 `bytes` 最贵，因为它要计算编码后的尺寸。切换之后请观察 `otelcol_exporter_queue_size`，并与 `otelcol_exporter_queue_capacity` 对比。

### 更多特性

与 `batch` processor 类似，`sending_queue` 机制支持[按 metadata 分区](https://github.com/open-telemetry/opentelemetry-collector/blob/302c933caa8c66f7ebf35ea42238b261bc3e5fc6/exporter/exporterhelper/README.md#sending-queue-batch-settings)，即选定 header 的不同组合形成各自独立的 batch。

<!-- prettier-ignore -->
```yaml
exporters:
  <exporter>:
    sending_queue:
      <...>
      batch:
        enabled: true
        <...>
        partition:
          enabled: true
          metadata_keys:      # list of request headers
            - x-auth-token
          cache_size: 100     # up to 100 simultaneous batches
          idle_timeout: 100s  # removed from memory afer 100s
```

Collector 的 storage extension 适用于所有 `sending_queue` 配置，支持配置[持久化队列](https://github.com/open-telemetry/opentelemetry-collector/blob/302c933caa8c66f7ebf35ea42238b261bc3e5fc6/exporter/exporterhelper/README.md#persistent-queue)，例如：

<!-- prettier-ignore -->
```yaml
exporters:
  <exporter>:
    sending_queue:
      <...>
      storage: file_storage/persistent

extensions:
  file_storage/persistent: # file-based storage
    directory: <...>       # directory path
    <...>
```

## Queue/Batch processor

多数情况下，在 exporter 中配置 `sending_queue` 是用户的最佳选择，但仍有少数场景适合在 processor 中做批处理，例如：

- 后面接一个能从大批次中获益的聚合 processor
- 多个 exporter 共享一个 processor，且在这种情况下 processor 能节省内存

针对这类场景，我们引入了新的 [`queue_batch` processor](https://github.com/open-telemetry/opentelemetry-collector/blob/302c933caa8c66f7ebf35ea42238b261bc3e5fc6/processor/queuebatchprocessor/README.md) 作为 `batch` processor 的替代品。它使用与 `sending_queue` 相同的配置结构，其默认 item 阈值与 flush 超时与原 `batch` processor 一致：

<!-- prettier-ignore -->
```yaml
processors:
  queue_batch:                       # processor queue and batch
    num_consumers:     1             # single concurrent export
    sizer:             requests      # limit in requests
    queue_size:        10            # limit 10 in queue
    block_on_overflow: true          # block when queue is full
    wait_for_result:   false         # return success on queue entry
    batch:
      enabled:         true          # batching enabled
      sizer:           items         # measure in items
      min_size:        8192
      flush_timeout:   200ms
```

有了 processor 中整合的队列与批处理行为，用户现在无论在 processor 还是 exporter 中，都能一致地应用批处理、背压、持久化存储或错误传播。

## 2027 年起默认启用批处理

`sending_queue` 配置从大约 `v0.126.0` 起就已稳定，替代品也完全就绪。剩下的任务之一是**在大多数 exporter 中默认启用批处理**。

我们正在进入 [Collector 批处理迁移计划](https://github.com/open-telemetry/opentelemetry-collector/blob/302c933caa8c66f7ebf35ea42238b261bc3e5fc6/docs/rfcs/batching-migration.md)的第 2 阶段。`batch` processor 现已被正式弃用。

在即将发布的 Collector 版本中，`batch` processor 将开始发出弃用警告。什么都不做的用户会经历一次计划内的默认值变更。批处理将在 `v0.171.0`（2027 年 2 月）默认启用；`batch` processor 将从核心仓库与发行版中移除，计划在 `v0.177.0`（2027 年 5 月）发布。

在此之前，用户可以立即采取以下几个步骤：

- 配置 exporter 的 `sending_queue` 而不是 `batch` processor。大多数 exporter 已支持该特性。通过自行配置设置，默认值变更对你没有影响。
- 用 `queue_batch` processor 替代 `batch` processor。

在默认启用批处理的时间点到来之前，还有几项缓解措施今天就能用。

- 提供 `pkg.exporterhelper.queueBatchEnabled` feature flag，用于以「默认启用批处理」的设置进行测试。
- Collector 在建立 pipeline 时会尝试检测某个 pipeline 是否同时存在 `batch` processor 和启用了批处理的 `sending_queue`。这会发出警告，此时 `batch` processor 可以直接删除。

下图示意接下来两个版本的默认值变化时间线：

```
            阶段 1                            阶段 2                            阶段 3

          默认值切换                         两者并存                          组件移除

  ┌────────────────────────┐        ┌────────────────────────┐        ┌────────────────────────┐
  │v0.171.0                │        │v0.17x                  │        │v0.177.0                │
  │2027 年 2 月            │        │过渡期                  │        │2027 年 5 月            │
  │exporter 侧             │        │batch processor         │        │batch processor         │
  │batching 成默认         │        │仍在但会告警            │        │移除                    │
  └────────────────────────┘        └────────────────────────┘        └────────────────────────┘
```

### 给组件开发者

[Collector 的 `mdatagen` 命令](https://github.com/open-telemetry/opentelemetry-collector/blob/302c933caa8c66f7ebf35ea42238b261bc3e5fc6/cmd/mdatagen/README.md#exporter-queuebatch-sender-defaults)支持在组件的 `metadata.yaml` 中声明 `sending_queue` 配置，声明 `sending_queue` 是采用默认行为、有特定覆盖，还是完全省略。

## 致谢

从最早的 issue 到最后的收尾，队列与批处理代码库有许多贡献者。

`queue_batch` 的主要作者是 [Bogdan Drutu](https://github.com/bogdandrutu) 和 [Dmitry Anoshin](https://github.com/dmitryax)，分区支持由 [Sindy Li](https://github.com/sfc-gh-sili) 完成。

还要感谢更多贡献者，包括
[Adii](https://github.com/Adii-45)、
[Aditya Amol Kuchekar](https://github.com/dev-aditya-hub)、
[Alan Lee](https://github.com/malus2077)、
[Alex Boten](https://github.com/codeboten)、
[Andrew Gizas](https://github.com/gizas)、
[Andrew Wilkins](https://github.com/axw)、
[Andrzej Stencel](https://github.com/andrzej-stencel)、
[Anitha Vadla](https://github.com/avadla)、
[Antoine Toulme](https://github.com/atoulme)、
[Chethan](https://github.com/chethanm99)、
[Damien Mathieu](https://github.com/dmathieu)、
[Evan Bradley](https://github.com/evan-bradley)、
[Gergely Madarasz](https://github.com/madaraszg-tulip)、
[Israel Blancas](https://github.com/iblancasa)、
[Jade Guiton](https://github.com/jade-guiton-dd)、
[Jan Korona](https://github.com/jkoronaAtCisco)、
[Joshua MacDonald](https://github.com/jmacd)、
[Matthieu Morel](https://github.com/mmorel-35)、
[Mike Terhar](https://github.com/mterhar)、
[Pablo Baeyens](https://github.com/mx-psi)、
[Paulo Dias](https://github.com/paulojmdias)、
[Ravishankar Gnanaprakasam](https://github.com/ravishankar-sumo)、
[Roger Coll](https://github.com/rogercoll)、
[Semih Serhat Karakaya](https://github.com/karakayasemi)、
[simpleqt](https://github.com/simpleqt)、
[Tyler Helmuth](https://github.com/TylerHelmuth)、
[Vengal Rao](https://github.com/vengalraoguttha)、
[Vibhanshu Singh](https://github.com/singhvibhanshu)、
[Vihas Makwana](https://github.com/VihasMakwana)、
[Vinicius Azevedo](https://github.com/vynazevedo)、
[Vishal Raj](https://github.com/lahsivjar)、
[Yang Song](https://github.com/songy23)、以及
[Yiquan Zhou](https://github.com/yiquanzhou)。

---

## 总结

**关键结论**

- 而 exporter 级批处理同时解决了这三个问题，还额外获得持久化队列支持
- 它的定位是「行为等价于原来的 batch processor，但内部使用新的队列批处理实现」
- 或改用 sizer: items / sizer: bytes 让容量语义更明确

**行文脉络**

- TL;DR
- 为什么要替换 `batch` processor？
- 整合后的 exporter 级队列与批处理行为
- Queue/Batch processor
- 2027 年起默认启用批处理
- 致谢

*（本段由正文结构与核心要点自动整理。）*
