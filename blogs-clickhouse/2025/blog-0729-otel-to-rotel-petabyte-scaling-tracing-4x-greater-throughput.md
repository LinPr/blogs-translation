# 从 OTel 到 Rotel：PB 级追踪，吞吐提升 4 倍

> 原文标题：From OTel to Rotel: Petabyte-scale tracing with 4x greater throughput
> 原文链接：https://clickhouse.com/blog/otel-to-rotel-petabyte-scaling-tracing-4x-greater-throughput
> 发布日期：2025-11-25

---

## 核心要点

- 在同一台 8 vCPU 的网关机上，OTel Collector 最高 **1.1M spans/sec（137.5K/core）**，Rotel 经三轮优化后达到 **3.7M spans/sec（462.5K/core）**，约为 **4 倍**单核吞吐。
- 第一轮优化是把 JSON 列改用原生 RowBinary 编码，跳过「客户端序列化成字符串、服务端再解析」的浪费，ClickHouse 侧 CPU 降约 **10%**，但吞吐未破 1.45M 的天花板。
- 真正的拐点是把 Kafka receiver 的 unmarshaling 从 Tokio 异步执行器挪到阻塞线程池：单进程吞吐从 1.45M 直接翻到 **3.6M**，CPU 反而降了 **40%**。
- 根因不是「Tokio 被阻塞」这么简单，而是 glibc arena 锁竞争：内存在一个 8 线程池里分配、却在数十上百线程的池里释放，释放方必须锁住分配方的 arena。
- 用 `perf stat` 可量化验证：新版每周期指令数从 0.90 升到 1.91，上下文切换从 24,350/s 降到 862/s（**32.5 倍**），CPU 迁移从 24.5/s 降到 1/s；用 jemalloc 只换分配器、不改代码也能让 CPU 从 93% 掉到 40%，交叉坐实了锁竞争的判断。
- 启用 `lz4_flex` 的 unsafe 变体后再加一点：3.6M → **3.7M spans/sec（209 MB/sec）**；全链路落盘版仍需 3.7M 的吞吐，ClickHouse CPU 约 50%。

## 导读

这是一篇基准测试文章，但它真正有价值的部分不是「Rotel 比 OTel Collector 快 4 倍」这个结论，而是这个数字怎么来的。作者用一条包含 Kafka 的合成追踪管道，把单台网关机的吞吐一步步从 1.1M 推到 3.7M spans/sec，每一步都记录了「改了什么、为什么有效、如何用 perf 验证」。其中最有意思的一段是：一次看起来只是「把阻塞工作移出异步执行器」的重构，让吞吐直接翻倍——而事后 profiling 显示真正的原因是 glibc 分配器的 arena 锁竞争，而不是最初猜的 Tokio 调度问题。读完你会拿到一套可复用的性能排查路径，以及关于「基准测试能证明什么、不能证明什么」的清醒认识。

---

> 今天的博文是 Streamfold 的 Mike Heffner 与 Ray Jenkins 的客座文章，他们维护 Rotel——一个用 Rust 编写、面向高性能与资源效率的开源 OpenTelemetry 采集项目。

## TLDR

* **规模下的效率很重要**：资源使用上的小幅下降，可能对成本和效率产生巨大影响
* **对 OTel + ClickHouse 做基准测试**：我们搭了一条管道，用来对「把追踪数据流式写入 ClickHouse」这件事做基准测试
* **Rotel 扩展了 4 倍**：我们复盘了如何把单核吞吐从 OTel Collector 的 137K spans/sec 提升到 Rotel 的 462K spans/sec，并详细说明了若干关键的性能改进
* **工具与资源**：文末给出了驱动这次基准评估所用的工具

## 引言

在 PB 级规模上运营可观测性平台，需要持续、有意识地对资源效率保持关注。单核性能或内存占用的微小改进，都可能转化为基础设施成本的显著下降。

[在 YouTube 上观看](https://youtube.com/watch?v=ODjPgbet-oI)

这篇文章源自我们在丹佛一场 ClickHouse meetup 上的演讲。我们分享了在 [Rotel](https://rotel.dev/) 上的工作——一个面向大规模系统高性能场景设计的 OpenTelemetry 数据面。

ClickHouse 越来越多地被选来承载大规模 OpenTelemetry 负载，因为它的高压缩率与成本效率；而 OTel Collector 常常成为整条管道里最贵的一环。

最近，ClickHouse 发表了一篇[文章](https://clickhouse.com/blog/scaling-observability-beyond-100pb-wide-events-replacing-otel)，讲规模下效率的重要性，以及他们在内部平台 LogHouse 上运营 OTel 的经验。

文中有一个细节很扎眼：

> "OTel Collectors：用超过 800 个 CPU 核心来每秒发送 200 万条日志。"

按每核每秒约 2.5k 条日志算，对于平均长度的日志行，这在 8 核机器上只相当于每秒 10MB，远低于现代硬件能承受的水平。ClickHouse 可以[处理](https://clickhouse.com/blog/scaling-observability-beyond-100pb-wide-events-replacing-otel#20x-more-data-90-less-cpu-the-numbers-behind-our-rewrite)每核每秒超过 12.5k 个 OTel 事件，是摄取速率的五倍以上，于是摄取而不是存储成了限制因素。虽然我们无法复现 ClickHouse 自己的内部平台，但我们认为值得对现代 OpenTelemetry 管道做一次基准测试。所以这场演讲里我们想探讨一个核心问题：**不同的 OpenTelemetry 数据面，在把追踪数据发送到 ClickHouse 时表现如何？**

本文会完整走一遍我们的基准测试：用一条合成追踪管道，让 trace span 流经 Kafka 再写入 ClickHouse，对比 OpenTelemetry Collector 与 Rotel。在测得 OTel Collector 达到 **1.1M spans/sec** 之后，我们逐步说明如何通过实现 **JSON 二进制序列化**、**对 Tokio 任务管理做 perf 分析**、以及利用**改进后的 LZ4 压缩**，让 Rotel 在同一套硬件上处理到 **3.7M spans/sec**。

我们的基准测试框架与工具在文末给出。

---

## 用 ClickStack 在 ClickHouse 上做可观测性

用一条命令即可开始使用这套为规模化的 OpenTelemetry 而构建的开源可观测性栈。

[开始使用](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-cta-14-try-clickhouse-for-observability-with-clickstack-get-started&utm_blogctaid=14)

---

## 基准测试框架

在进入结果之前，先说明一下我们打算评估什么、以及怎么评估 OpenTelemetry Collector 和 Rotel。如果你想直接看结果，也可以跳过这一节。

### 追踪管道

我们把基准测试聚焦在「把 trace span 写入 ClickHouse」上，因为在大系统里追踪数据增长得很快。我们决定参照一条高可靠流式管道的形态来建模，用 Kafka 作为日志流层。目标是还原这样一类系统：数量较多的边缘 collector 把数据发布到一条流上，由数量较少的 collector 消费，并高效地批写入 ClickHouse。在这条管道里，Rotel 和 OTel Collector 支持同一套 Kafka Protobuf 编码，因此可以互换。

![rotel-pipeline-1.jpg](https://clickhouse.com/uploads/rotel_pipeline_1_04c5704b11.jpg)

{{< figure src="/images/posts/clickhouse/blog-0729-otel-to-rotel-petabyte-scaling-tracing-4x-greater-throughput/01-flow.svg" caption="基准测试的追踪管道：负载生成器把 span 发给边缘 collector，边缘 collector 优化批次后写入 Kafka，网关 collector 从 Kafka 拉取并批写入 ClickHouse。两种数据面在这条链路上可以互换，所以吞吐差异只来自网关机本身。" >}}

### 评估方法

我们的目标是确定**在固定硬件上，单个 collector 能达到的最大吞吐**，关注效率而不是横向或纵向扩展。我们想看看一个节点在开始退化之前能被推到多远，同时保持在评估预算之内。测试以网关 collector 为中心，因为它直接导出到 ClickHouse，而 ClickHouse 在大批量插入时表现最好。最大化批次效率有利于「跑更少、更大的网关 collector」，所以这就是我们优化和测量的组件。

**检测饱和**

我们确定了两个信号，用来判断是否已达到 collector 能处理的最大容量：

1. **内存增长**——面对下游组件的反压，collector 会在内部缓冲负载，表现为内存使用快速上升。
2. **Kafka 消费者延迟**——当 collector 跟不上进来的消息时，它的 Kafka consumer lag 会增长，即最后一条已读消息与当前实际时间之间的差距。

**测试环境**

每个测试我们都把管道跑到刚好低于饱和的点，持续 15 分钟，记录两个指标：

* **Trace spans/sec**，由负载生成器记录
* **写入 ClickHouse 的 MB/sec**，由 AWS Cloudwatch 测得

聚合带宽能提供一个归一化的吞吐指标，因为不同环境下 trace span 的大小差异可能很大。在我们的管道配置里，单个边缘 collector 会向 Kafka 发出优化过的批次，减少消息总数、增大单条消息体积。

每个测试我们还采集 Rotel 与 ClickHouse 的平均 CPU。

### OpenTelemetry ClickHouse schema

基准测试中我们使用同一套 ClickHouse 数据 schema，它与 OpenTelemetry collector 和 Rotel 都兼容。这套 [schema](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schemas) 是 ClickHouse 与 ClickStack 可观测性方案推荐用于 OTel 指标、日志和 trace 的。

OTel 数据模型大量依赖 key/value 属性来表达基础设施与应用环境中那些对分析很重要的独有特征。在最初的 ClickHouse schema 里，这些字段用 [Map 列类型](https://clickhouse.com/docs/sql-reference/data-types/map)存储，但 OTel collector 最近的一个 feature flag 把该 schema 改为使用新的 [JSON 列类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)。JSON 列类型给 ClickHouse 带来更重的 CPU 负载，但允许更灵活、更有表现力的查询。本次评估我们选择使用新的 JSON 列类型。完整的 ClickHouse trace schema 见[这里](https://gist.github.com/mheffner/dc332a61f3b9ba1d03fd7c7d5c1b7fbb)。

我们环境中的一个关键部分是 ClickHouse 的 `Null` 表引擎，它让我们把磁盘 I/O 从基准测试中移除。Null 引擎接受写入但立即丢弃，因此我们可以测量摄取吞吐并验证 schema 正确性，而不受存储延迟影响。在确定管道的峰值吞吐之后，我们就可以专注于把 ClickHouse 扩展到能处理真实磁盘写入。

> 💡 **译注**：这里用 `Null` 引擎是个容易忽略但很关键的方法论选择。如果直接写 MergeTree，测出来的数字会混入 merge 调度、part 数量、磁盘吞吐等因素——你以为在测「collector 能推多快」，实际上测的是「ClickHouse 磁盘能扛多快」。把落盘摘掉之后，「哪一端先饱和」这个问题才有唯一答案。真正上线时再把存储加回来，两段分开测，比混在一起测更容易定位瓶颈。

### 负载生成

我们无法通过 [telemetrygen](https://pkg.go.dev/github.com/open-telemetry/opentelemetry-collector-contrib/cmd/telemetrygen) 这个 CLI 把基准测试所需的数据量推上去。于是我们依赖一个此前为测试 OpenTelemetry 和其他遥测管道而构建的内部负载生成器。项目在 **[otel-loadgen](https://github.com/streamfold/otel-loadgen)** 这个 GitHub 仓库里。它带有额外功能，可用于验证端到端的数据送达，我们会在后续文章里介绍。

我们每条约 100 个 span 组成一个 trace，属性与元数据各不相同。和任何合成负载测试一样，这个数据集不会与真实生产流量完全一致。

### 评估硬件

所有基准测试都在 AWS EC2 实例上完成。评估管道的每一层都跑在独立实例上，所有实例创建在同一个可用区。

|                   | 实例        | vCPU | 内存（GiB） |
|-------------------|-------------|------|--------------|
| 负载生成器        | m8i.8xlarge | 32   | 128          |
| 边缘 collector    | m8i.4xlarge | 16   | 64           |
| Kafka             | i3.xlarge   | 4    | 30.5         |
| 网关 collector    | m8i.2xlarge | 8    | 32           |
| ClickHouse        | i3.4xlarge  | 16   | 122          |

![rotel-pipeline-2.jpg](https://clickhouse.com/uploads/rotel_pipeline_2_fa6911c37f.jpg)

对 Kafka 和 ClickHouse，我们把数据卷挂载到实例的 NVMe 盘上以获得最大磁盘吞吐。系统使用 Amazon Linux 2023，各组件用 Docker Compose 运行。

这些基准测试的目标是找出单个网关 collector 机器能被推到的最大吞吐。我们选定了 m8i.2xlarge——8 核、32GB 内存。随着压力增长，我们不得不扩充管道里的其他机器，但网关 collector 始终保持 m8i.2xlarge。

## 测试 OpenTelemetry Collector

基准测试从 OpenTelemetry Collector 开始，它在测试中同时扮演边缘 collector 和网关 collector。

### 配置

![rotel-pipeline-3.jpg](https://clickhouse.com/uploads/rotel_pipeline_3_53cc16bc65.jpg)

*你可以在[这里](https://github.com/streamfold/rotel-clickhouse-benchmark/blob/main/docker-compose-otelcoll.yml)找到 docker-compose 配置。*

### 结果

| OTel Collector           | Trace Spans | Trace Spans / Core | ClickHouse 入网流量（压缩后） |
|--------------------------|:-----------:|:------------------:|:----------------------------------:|
| 单个 Collector 进程      |  **700 K/sec**  |     **87.5 K/sec**     |               **40 MB/s**              |
| 双 Collector 进程        |  **1.1 M/sec**  |     **137.5 K/sec**    |               **69 MB/s**              |

跑单个 collector 实例时，我们在约 700k spans/sec（40MB/s）处撞上了一道墙。超过这个点，collector 的内存占用就开始稳步增长，尽管 CPU 利用率只有约 50%。

OpenTelemetry 的 Kafka receiver 在单个 goroutine 里处理消息，这很可能限制了它能承受的流量。我们试了几种 Kafka 配置项，包括消息大小参数，但没有一个能明显提升吞吐。于是我们改为横向扩展，在同一台机器上跑第二个 collector 实例（Docker Compose 里的 `scale: 2`）。

跑两个 collector 进程、各自消费一半 Kafka 分区时，饱和前能维持的最高吞吐是 **1.1M spans/sec（69MB/s）**。过了这个点，发送队列开始填满，内存使用迅速上升。当发送队列完全填满时，Kafka receiver 会继续读取消息，但立刻丢弃。**这意味着消费者延迟没有增长，但我们同时在丢数据！**

测试期间网关 collector 的 CPU 峰值略高于 83%，看起来它就是限制因素。ClickHouse 的 CPU 在 23% 左右。

|     | Rotel | ClickHouse |
|-----|:-----:|:----------:|
| CPU | 83.1% |    23.8%   |

![otel-results.png](https://clickhouse.com/uploads/otel_results_f795e64d32.png)

## 测试 Rotel

### 配置

![rotel-pipeline-4.jpg](https://clickhouse.com/uploads/rotel_pipeline_4_792d48f813.jpg)

*你可以在[这里](https://github.com/streamfold/rotel-clickhouse-benchmark/blob/main/docker-compose-rotel.yml)找到 docker-compose 配置。*

### 结果

| Rotel                | Trace Spans | Trace Spans / Core | ClickHouse 入网流量（压缩后） |
|----------------------|:-----------:|:------------------:|:----------------------------------:|
| 单个 Rotel 进程      |  **750 K/sec**  |     **93.75 K/sec**    |              **41 MB/sec**             |
| 双 Rotel 进程        |  **1.45 M/sec** |     **181.3 K/sec**    |              **76 MB/sec**             |

Rotel 有一个从 Kafka 拉取消息的单一 receiver 循环，和 OTel collector 类似。这让我们判断存在一个**串行处理瓶颈**，而当我们能用两个 Rotel 进程把整台实例的 CPU 跑满时，这个判断初步得到了验证。

双 Rotel 进程下，我们能把吞吐推到 **1.45M spans/sec（76 MB/sec）**，总吞吐相比 OTel collector 提升约 **1.3 倍**。超过 1.45M 后，我们观察到 Kafka 消费者延迟缓慢上升，说明从 Kafka 消费得不够快。

在 1.45M spans/sec 时，网关 collector 实例的 CPU 成为瓶颈，ClickHouse CPU 升到约 60%。

|     | Rotel | ClickHouse |
|-----|:-----:|:----------:|
| CPU | 91.3% |    60.4%   |

![rotel-results-1.png](https://clickhouse.com/uploads/rotel_results_1_9946792598.png)

我们继续寻找优化机会，注意力被引向了我们发送 JSON 列类型的方式。

## 改进 RowBinary JSON

在 Rotel 里我们使用官方 Rust ClickHouse crate [`clickhouse-rs`](https://github.com/ClickHouse/clickhouse-rs) 的一个修改版。`clickhouse-rs` 使用 RowBinary——一种通过 HTTP 传输的、面向行的二进制序列化格式——来读写 ClickHouse 数据。相比之下，OTel Collector 的 Go driver 和 ClickHouse 的服务器内部通信用的是面向列的 native 协议。

处理 JSON 列类型时，clickhouse-rs crate [建议](https://github.com/ClickHouse/clickhouse-rs/blob/main/examples/data_types_new_json.rs)先把值序列化成 JSON 字符串再发出去。ClickHouse 并不把 JSON 列按原始字符串存储，所以这个字符串化步骤只用于传输，但它仍然带来开销：客户端必须序列化 JSON，服务端必须再解析一遍。这需要扫描 JSON 键与字符串值以转义引号和反斜杠之类的字符，在高吞吐下处理大字符串时就变得很贵。

在 ClickHouse Slack 社区的帮助下，我们发现 JSON 列也可以按原生 RowBinary 格式编码。一个 JSON 列被编码成一系列 key 与 value 对：先写字符串 key，再跟一个表示 value 类型的 type tag，最后跟原始 value 本身。这避免了 JSON 序列化成本，让我们能把结构化数据直接流式发给 ClickHouse。

例如，看这个简单的 JSON 对象：

```json
{
  "a": 42,
  "b": "dog",
  "c": 98
}
```

它的 RowBinary 编码长这样：

![row-binary-clickhouse.png](https://clickhouse.com/uploads/row_binary_clickhouse_60704c5612.png)

JSON RowBinary 首先用变长整数（`varint`）编码 key/value 对的数量，这里是 `03` 对，然后依次编码每个 key/value 对。对给定的一对，编码先用 `varint` 表示 key 长度——这里是 `01`——再跟字符串字节，最后跟 value 的编码。如果 value 的类型在 JSON 类型声明中已知（比如上面例子里的 `a`），就直接按该类型编码，值 42 编码为 `2a 00 00 00 00 00 00 00`。如果类型没有声明，则使用 [Dynamic 类型编码](https://clickhouse.com/docs/sql-reference/data-types/data-types-binary-encoding)。例如 key `c` 用 `0a` 表示这是一个 Int64，随后是值 98（`62 00 00 00 00 00 00 00`）。最后，key `b` 后面跟 `15` 表示值为字符串类型，随后是字符串长度 `03`，然后是字符串 "dog"。

这要高效得多，客户端与服务端的序列化/反序列化时间都被削减。虽然 `clickhouse-rs` crate 目前还不支持这种 JSON 编码，但我们计划很快帮助贡献这份支持。

### 重跑测试

把 Rotel 更新为使用这种改进后的[编码方式](https://github.com/streamfold/rotel/pull/200)之后，我们重跑测试以衡量影响。结果显示我们没能超过此前 1.45M spans/sec 的峰值，但确实观察到 ClickHouse 服务端 CPU 下降约 **10%**，网关 collector 的 CPU 也有小幅下降。这种下降在多次运行中稳定重现，说明服务端更低的反序列化成本带来了真实收益。

本次评估使用的合成负载不含大字符串值，每个 span 的属性数量也可能与生产负载不同。虽然客户端一侧没有看到明显改进，但我们相信更快的 JSON 序列化与反序列化路径，对含更大属性集的 span 会更明显。

|     | Rotel | ClickHouse |
|-----|:-----:|:----------:|
| CPU | 88.5% |    50.7%   |

![rotel-results-2.png](https://clickhouse.com/uploads/rotel_results_2_cafed54f6b.png)

## 用一个奇怪的技巧让吞吐翻倍（发现并解决分配器锁竞争）

到这一步，我们需要在网关 collector 上跑两个 Rotel 实例，才能把宿主机的 8 个 vCPU 跑满、向 ClickHouse 达到 1.45M events/sec。Rotel 的 Kafka receiver 跑在一个 Tokio task 里，简化之后大概是这样。

![rotel-process-pipe.jpg](https://clickhouse.com/uploads/rotel_process_pipe_0d20719952.jpg)

这种做法有两个问题：

1. 每一步都必须顺序执行，也就是没有并行。
2. Unmarshaling 是昂贵的 CPU 密集计算，有可能阻塞 Tokio 执行器线程。

Tokio 是 Rust 语言的异步运行时，依赖协作式调度。也就是说，任务被期望在 `.await` 点或其他让出点上主动把控制权交还给运行时。网上有[大量文章](https://ryhl.io/blog/async-what-is-blocking/)解释这个契约的重要性，以及忽视它可能带来的灾难性后果。简单说：一个 tokio task "绝不应该离 .await 点太远"，一个好的经验法则是每两个 `.await` 之间不要花超过 10 到 100 微秒。

> 💡 **译注**：这条约束容易被误读成「代码风格问题」，实际上是正确性问题。Tokio 的工作线程数是固定的（默认等于核数），一个线程被 CPU 密集任务占住而不让出，其他本可以就绪的任务就只能排队等它。更隐蔽的是，它不会立刻表现为错误，而是表现为「CPU 利用率上不去、延迟上不去、吞吐卡在某个数」——就像本文前面看到的 50% 占用却撞墙。判断方法很直接：如果一个任务的计算量与输入大小成正比，那它就不该出现在 async 任务里，而该丢给 `spawn_blocking`。

在 Rotel 的各个 exporter 里，我们为 marshaling 和压缩出站请求负载这类 CPU 密集工作单开了一个线程池。而在 Kafka receiver 里，负载在到达 `recv()` 调用之前，已经在 [rust-rdkafka 库](https://github.com/fede1024/rust-rdkafka)的后台线程里解压完成了。在我们最初的 Kafka receiver 实现中，我们把 unmarshaling 进来负载的工作留在了 Tokio 异步任务里。在确认这部分 unmarshaling 是 CPU 密集之后，我们把 Kafka receiver 改成和 exporter 使用同一个线程池来跑阻塞任务。

重构之后，receiver 的主处理循环大致如下：

```rust
loop {
  select! {
    message = recv() => {
        unmarshaling_futures.push(spawn_blocking(unmarshal(message)))
    },
    unmarshaled_res = unmarshaling_futures.next() => {
        send_to_pipeline(unmarshaled_res)
    }
  }
}
```

然后我们在网关 collector 上只跑一个 Rotel 进程重跑测试。我们把负载生成器从此前的上限 1.45M spans/s 重新启动，结果能处理与之前相同的吞吐。然而令我们震惊的是，**CPU 负载下降了 40%**！

此前需要两个 Rotel 实例才能把 vCPU 跑满，这暗示 Kafka receiver 撞上了一个串行瓶颈。把 marshaling 工作移到独立线程来增加并行度，本应解除这个限制。我们预期的是：瓶颈解决之后，单个 Rotel 实例能达到与两个实例相同的吞吐，CPU 占用也相近。

在 CPU 负载显著低于此前的情况下，我们继续加大吞吐。**我们把吞吐从 1.45M 提升到了 3.6M spans/s，足足翻了一倍！**

| Rotel                | Trace Spans | Trace Spans / Core | ClickHouse 入网流量（压缩后） |
|----------------------|:-----------:|:------------------:|:----------------------------------:|
| 单个 Rotel 进程      |  3.6 M/sec  |      450 K/sec     |             204 MB/sec             |

在 3.6M spans/s 时我们再次触及 CPU 饱和，约 93%。

|     | Rotel | ClickHouse |
|-----|:-----:|:----------:|
| CPU | 93.7% |    55.7%   |

![rotel-results-3.png](https://clickhouse.com/uploads/rotel_results_3_6f12650fb4.png)

性能收益确认之后，下一步是理解到底是什么带来了 CPU 效率的提升。为此我们转向细致的 profiling，用 Linux Perf 和火焰图对比新旧构建，看 CPU 时间花在哪里。

### 用火焰图给 Rotel 的 Kafka receiver 做 profiling

我们针对新旧两个版本的 Rotel Kafka receiver 重跑测试，这次抓了一些火焰图。乍看之下没有立刻跳出来的东西。你能看出来吗？两个版本里都能清楚看到「准备并导出 trace 到 ClickHouse」占了大头，我们在 receiver 端也花了相当多时间 unmarshal 消息（unmarshaling 发生在 `prost::message::Message::decode` 里）。这个负载会产生大量短命对象，所以我们在分配和释放内存上花了很多时间。

**旧版：**

![rotel-flame-old.png](https://clickhouse.com/uploads/rotel_flame_old_ab73c122fe.png)

**新版：**

![rotel-flame-new.png](https://clickhouse.com/uploads/rotel_flame_new_b96de94460.png)

### 用 Linux Perf 分析 Kafka receiver 的改动

跑 `perf stat` 显示出两个构建之间惊人的差异。

```text
perf stat -c cycles,instructions,cache-misses,cache-references,context-switches,cpu-migrations
```

**旧版：**

```text
295612663445 cycles
264853636815 instructions # 0.90 insn per cycle
615670230 cache-misses # 32.963 % of all cache refs
1867733351 cache-references
1224819 context-switches
1230 cpu-migrations
50.296446757 seconds time elapsed
```

**新版：**

```text
150590256805 cycles
287007890213 instructions # 1.91 insn per cycle
598469068 cache-misses # 51.429 % of all cache refs
1163669589 cache-references
37675 context-switches
43 cpu-migrations
43.716966122 seconds time elapsed
```

新版平均每周期 1.9 条指令、每秒只有 862 次上下文切换——对指令级并行（ILP）而言不算出色，但也不算差。旧版平均每周期 0.9 条指令，上下文切换高达每秒 24,350 次，**新版上下文切换减少了 32.5 倍！**本质上我们既没拿到 ILP，还在不停地挂起与唤醒线程。此外，新版平均每秒 1 次 CPU 迁移，说明缓存亲和性极好；而旧版平均每秒 24.5 次迁移，**新版减少了 24.5 倍**，说明旧版里调度器无法把线程保持在同一个核上。

新版展现出好得多的并行特征，让我们能把吞吐继续推高。然而我们所做的，只是把一些工作挪到了不同的线程上。

我们可以假设旧版的糟糕表现源于阻塞了 Tokio 执行器线程，从而在轮询、自旋和尝试工作窃取上产生额外开销。但深入看 `perf report` 的结果，才得到真正更细致的答案。

### 用 Linux Perf Report 深入剖析

用 perf record 重跑测试后，我们对新旧构建有了更细致的视图。新版看起来相当健康：大部分时间花在为导出压缩数据、把 OTLP 转换成 ClickHouse 的行、以及分配与释放内存上。

![rotel-perf.png](https://clickhouse.com/uploads/rotel_perf_7c027ee07e.png)

但旧版是另一个故事。它花 15% 的时间释放内存，只有 9.75% 的时间在压缩和准备发给 ClickHouse 的数据（新版约 20%）。我们还在 `_raw_spin_unlock_irqrestore`、`finish_task_switch.isra.0`、`__lll_lock_wait_private` 和 `__lll_lock_wake_private` 里花了大量时间。

![rotel-perf-2.png](https://clickhouse.com/uploads/rotel_perf_2_85c829c9d1.png)

如果用包含子调用的视图看报告，可以看到花在等锁上的时间，正是发生在我们尝试释放内存的时候。

![rotel-perf-3.png](https://clickhouse.com/uploads/rotel_perf_3_9f387c611c.png)

**那么这些函数是干什么的？**

`_raw_spin_unlock_irqrestore` 是 Linux 内核函数，用于重新打开中断并释放自旋锁，把中断上下文恢复到对应 `_raw_spin_lock_irqsave` 调用之前的状态。更重要的一点是，`_raw_spin_unlock_irqrestore` 会在任务即将被抢占时被调用，从而允许调度器执行上下文切换。`finish_task_switch.isra.0` 则是编译器优化过的 `finish_task_switch` 版本，负责上下文切换后的清理与善后动作。这些函数正对应我们在旧版里观察到的大量上下文切换。

`__lll_lock_wait_private` 和 `__lll_lock_wake_private` 是 `glibc` 内部的底层函数，与互斥量及其他同步原语的实现有关。**有意思的地方在于：我们看到加锁行为出现在尝试释放内存的时候。**

回头再看旧版的火焰图，问题就明显了。理想情况下我们应该用[差分火焰图](https://www.brendangregg.com/blog/2014-11-09/differential-flame-graphs.html)这样的工具，把两张火焰图并排比较，让差异更容易看出来（我愿意用我的王国换更多好用的火焰图工具）。幸运的是，我们通过 perf stat 和 perf record 很快就找到了根因。**竞争发生在 ClickHouse exporter 的 marshaling 函数（TransformPayload）里，而不是 Kafka receiver 里。**

![rotel-flamegraph-3.png](https://clickhouse.com/uploads/rotel_flamegraph_3_ee3ea81bf4.png)

### Glibc 的多线程内存分配

现在清楚了：为什么我们的改动让 CPU 利用率下降，同时吞吐上升。旧版做了大量工作，只是不是我们想要的那种工作！本质上，旧版在自旋等锁，只为释放内存。

要理解发生了什么，需要简单了解 `glibc` 分配器的工作方式。内存被划分为称为「arena」的区域，每个 arena 都有一把互斥锁保护分配与释放。在可能的情况下线程会尝试创建独立的 arena 以避免锁竞争，随着线程池增大，分配的 arena 数量也会增长。然而，如果释放发生在与分配不同的线程上，那么释放线程就必须锁住持有该内存的 arena，导致其他线程等待，从而产生竞争。

在我们的旧版本里，处理 trace 数据的内存在 Kafka receiver 的 unmarshaling 例程中分配，而这段代码跑在 Tokio 执行器的 I/O 任务上。这些工作被调度到数量有限的 Tokio 异步执行器线程上——网关 collector 节点上只有 8 个，每核一个。之后在管道更靠后的位置，这块内存作为 ClickHouse exporter 请求 marshaling 的一部分被释放，而那是以阻塞任务的形式跑在一个大得多的线程池上——几十到上百个线程。

下面是在一台双核机器、只有两个 Tokio 异步执行器线程时数据流与加锁模式的示意：

![rotel-threading-old.png](https://clickhouse.com/uploads/rotel_threading_old_208db15f08.png)

在新版本里，CPU 密集的 Kafka receiver unmarshaling 例程所发生的分配，与释放发生在同一个、大得多的线程池上。随着管道流量增长，unmarshaling/marshaling 的量随之增加，阻塞线程池也随之增长。这增加了 arena 数量，降低了锁竞争的概率。

管道现在看起来更像这样：

![rotel-threading-new.jpg](https://clickhouse.com/uploads/rotel_threading_new_8936c04ae2.jpg)

{{< figure src="/images/posts/clickhouse/blog-0729-otel-to-rotel-petabyte-scaling-tracing-4x-greater-throughput/02-compare.svg" caption="锁竞争的前后对比：内存由谁分配、由谁释放决定了要不要跨 arena 加锁。把 unmarshaling 挪到与释放相同的阻塞线程池后，arena 数量随线程池一起增长，竞争自然消失，CPU 从 93% 降到 40%，吞吐反而翻倍。" >}}

### 用 jemalloc 确认 arena 锁竞争

本文一位热心的早期评审者提出了一个问题：「我很好奇这个现象在 jemalloc 上能否复现？」[Jemalloc](https://jemalloc.net/)是一个通用 malloc 实现，专门为降低多处理器系统上多线程程序的锁竞争而设计。我们过去曾用 jemalloc 测试过 Rotel，没发现显著的性能收益。但我们的 ClickHouse exporter 负载加上最近的 Kafka receiver 改动，明显给分配器施加了压力，所以我们很想把新旧两个版本都用 jemalloc 跑一遍。

把此前那个使用较老任务调度模型的版本改为使用 jemalloc 之后，**我们看到 CPU 利用率从 93% 降到 40%。这个降幅与把 unmarshaling 移到共享线程池时看到的一致，从而确认了我们的结论**。

尽管 jemalloc 降低了旧版的 CPU 使用，但它在满吞吐时引入了更高的 Kafka lag。再加上 jemalloc [已不再被积极维护](https://jasone.github.io/2025/06/12/jemalloc-postmortem/)，我们不打算把它作为默认分配器。我们可能会加 feature flag，让用户在需要时选择 jemalloc 或 mimalloc 之类的自定义分配器。

## 快速 LZ4 压缩，再推一把

Rotel 使用 ClickHouse 负载推荐的 LZ4 压缩设置来减少网络传输量。它复用 `clickhouse-rs` 所用的同一个 `lz4_flex` crate，但我们是直接引入的。当我们把那套依赖 [`lz4-flex`](https://github.com/PSeitz/lz4_flex) crate 的压缩支持搬过来时，没注意到 `Cargo.toml` 导入里的 feature 设置。

`lz4-flex` crate 同时有 unsafe 和 safe 两种实现，unsafe 版本性能略好（关于 Rust 的 unsafe 可以看[这里](https://doc.rust-lang.org/book/ch20-01-unsafe-rust.html)）。使用 `lz4-flex` 时，你必须主动选择启用 unsafe 的、更快的变体。

clickhouse-rs crate 选择了 `lz4-flex` 的 unsafe 变体，而我们漏掉了这一点。启用它之后带来了小幅额外提升，把网关 collector 的吞吐从 **3.6M 推到 3.7M spans/sec、209 MB/sec**。

| Rotel                | Trace Spans | Trace Spans / Core | ClickHouse 入网流量（压缩后） |
|----------------------|:-----------:|:------------------:|:----------------------------------:|
| 单个 Rotel 进程      |  3.7 M/sec  |     462.5 K/sec    |             209 MB/sec             |

网关 collector 的 CPU 也略有下降。

|     | Rotel | ClickHouse |
|-----|:-----:|:----------:|
| CPU | 90.8% |    57.8%   |

![rotel-results-4.png](https://clickhouse.com/uploads/rotel_results_4_045ede7829.png)

## 完整的端到端评估

在完成对 Rotel 的多轮优化、并用 ClickHouse 的 Null 表引擎做评估之后，我们成功地把 Rotel 的单实例吞吐从最初的 1.1M spans/sec 提升到 **3.7M spans/sec**，也就是 **462.5 K spans/sec per-core**。这几乎是我们测试 OTel collector 时看到的原始 1.1 M/sec 吞吐的 4 倍以上。

现在我们转向最后一块：让数据真正落到 ClickHouse 并完全提交到磁盘。扩展 ClickHouse 往往归结为针对入站写入和读取查询同时优化 schema。在我们的场景里用的是默认 OTel schema，所以重点主要在挑一台能承受我们已达到的写入负载的机器。

为支撑这次测试的巨大写入负载，我们升级了 ClickHouse 实例。最终选定下面这台 AWS 实例。为进一步排除撞上磁盘利用上限的可能，我们在四块实例存储盘上建了一个 RAID0 挂载点。

| i4i.16xlarge | 64 核 | 512 MB | 4 x 3,750 AWS Nitro SSD |
|--------------|----------|--------|-------------------------|

在测试完整写入磁盘时，我们关闭了 Rotel 的异步插入并大幅提高批次大小以提升写入性能。我们用 `--clickhouse-exporter-async-inserts=false` 和 `--batch-max-size=102400` 更新 Rotel 配置，从而达到了网关 collector 此前的吞吐上限——每秒 370 万个 trace span。

ClickHouse 的 CPU 约为 50%，压缩流量最高 210MB/s。

|     | Rotel | ClickHouse |
|-----|:-----:|:----------:|
| CPU | 86.2% |     52%    |

![rotel-results-5.png](https://clickhouse.com/uploads/rotel_results_5_300cf669ec.png)

### 目视检查

我们已经在 ClickHouse 里看到超过 30 亿个 trace span！

![rotel-counts.png](https://clickhouse.com/uploads/rotel_counts_5d9df82333.png)

## 收尾

### 极端规模下的效率

在 ClickHouse 运营其内部 LogHouse 平台所处的 PB 级规模上，效率成为一种现实必需。他们把管道吞吐提升了 20 倍，同时只保留了此前所需容量足迹的 10%。如果沿着原来的轨迹走下去，运营成本会高得难以承受。其他组织如 [Netflix](https://clickhouse.com/blog/netflix-petabyte-scale-logging) 和 [OpenAI](https://kccncna2025.sched.com/event/29Kgb) 也得出了类似结论：一旦到达这个量级，效率对业务就至关重要。正是在这个背景下，我们着手提升 OpenTelemetry 采集的效率，并开发了 Rotel。

### 接近 4 倍的效率提升

这项工作推动我们把 Rotel 优化成一条高吞吐管道，用于把 OpenTelemetry 追踪数据流式写入 ClickHouse。在测试中，Rotel 在相同硬件上达到了 OpenTelemetry Collector 近 **四倍的吞吐**，在大规模场景下可转化为可观的资源节省。Rotel 对 OpenTelemetry 的 trace、指标和日志都有一等支持；虽然本文聚焦于追踪，我们计划在未来的基准测试中评估日志与指标负载。

我们也想知道在这个量级上运营时哪些能力最重要。如果你有想法，或想分享自己的扩展挑战，可以加入 [Discord](https://rotel.dev/discord) 社区，或在 [GitHub](https://github.com/streamfold/rotel) 上贡献。

### 后续工作

以下是本文完成后我们想进一步探索的一些主题：

#### 深入 Kafka 可靠性

本文只简单提到，Rotel 通过端到端消息确认支持可靠投递保证，确保从 Kafka 流式传输数据时满足 at-least-once 语义，而不是依赖自动提交——后者很容易导致数据丢失。这份支持需要对管道做多处改动，并进行严格测试，以确保 Rotel 既不丢数据又能减少重复投递。我们想深入聊聊可靠投递意味着什么、我们是怎么实现的，以及为此构建的验证工具。请期待后续文章。

#### 探索 ClickHouse native 协议

Rotel 的 ClickHouse 集成构建在 `clickhouse-rs` 这个 Rust crate 上，它使用基于 HTTP 的 RowBinary 协议。OpenTelemetry Collector 使用 Go ClickHouse driver，通过 native ClickHouse 协议通信。native 协议也是 ClickHouse 内部节点间传输所用的协议，基准测试显示它比 RowBinary [快 20% 以上](https://clickhouse.com/blog/clickhouse-input-format-matchup-which-is-fastest-most-efficient#insert-performance-of-common-input-formats)。ClickHouse 还增加了对 Apache Arrow Flight 的支持，它使用 Arrow 内存格式做高效传输。我们打算评估从面向行的 RowBinary 迁移到某种面向列的格式，因为它们可能为 Rotel 带来又一次吞吐提升。我们计划在未来的更新中分享测试结果。

#### 进一步探索 Tokio 上的阻塞任务

像反序列化负载这样的阻塞任务，会对 Tokio 性能产生很大影响。直到做完这次基准测试我们才意识到影响有多大，所以我们想找出其他潜在影响。我们已经知道 Rotel 的 OTLP receiver 在连接的异步任务处理过程中，内联执行了昂贵的 Protobuf 反序列化。这是 `tonic` crate 内建的行为，所以我们想探索如何最好地把它拆出去。从早期的一些 perf 工具分析来看，我们认为这里可能有很大收益。

#### 减少内存分配的影响

虽然 Rust 没有垃圾回收器，但在高吞吐量下，内存分配与释放仍然有显著的性能影响。在 Rotel 里，短命对象穿过管道时，我们会不断循环分配/释放内存。采用内存空闲列表（free list）的方式，让我们对常见的复用缓冲区跳过分配器，应当能大幅削减性能开销。当然，实现起来可能很棘手，如果不小心，还可能有内存占用膨胀的风险。这是另一个我们可能需要深入 `tonic` crate 做必要改动的地方。

*我们感谢 Sujay Jayakar、Ben Sigelman、Rick Branson、Vlad Seliverstov、Rory Crispin 和 Achille Roussel 审阅本文的早期草稿。*

## 附录

### 考虑过的项目

在整理这些基准测试时，我们本想纳入其他提供 OpenTelemetry 支持的数据面，但发现它们与这次基准测试不兼容。我们选择分布式追踪作为本次评估对象，是因为它是 OTel 采用的有力驱动因素，而且数据量在规模下增长很快。然而日志和指标属于更传统的监控遥测，许多工具对追踪的支持仍然有限。虽然我们没有余力把它们纳入本文，但希望将来能探索日志与指标的基准测试。

#### Vector

[Vector](https://vector.dev/)是一个为构建高性能遥测管道而生的轻量工具。它对多种 source 和 destination sink 有广泛支持，能与许多服务和项目集成。现在开发由 DataDog 驱动，Vector 支撑着他们的可观测性管道产品。

Vector 对 OpenTelemetry 的支持相对较新，与许多 destination 不兼容。Vector 的数据模型最初并不原生支持 trace，所以 OTel trace 的支持尤其有限。鉴于这一点，由于 Kafka 与 ClickHouse sink 两端都缺乏追踪支持，我们无法评估 Vector。

* [从 opentelemetry source 向 kafka sink 发送 trace](https://github.com/vectordotdev/vector/discussions/21018)
* [在 ClickHouse 中存储 trace span](https://github.com/vectordotdev/vector/issues/17307#issuecomment-1641075239)

#### Fluent Bit

[Fluent Bit](https://fluentbit.io/)是 Fluentd 的替代品，用 C 编写，专注于性能。Fluent Bit 有面向 OpenTelemetry 数据的输入与输出，支持日志、指标和 trace。Fluent Bit 可以向 Kafka 输出也可以从 Kafka 输入，让你能构建可靠流式管道。然而在评估过程中我们[发现](https://github.com/fluent/fluent-bit/issues/11121)，把 OpenTelemetry 输入接到 Kafka 输出、或接到用于 ClickHouse 的 HTTP 输出时，指标和 trace 都还不被支持。

### 便捷的 OTel ClickHouse 迁移

[ClickHouse 文档](https://clickhouse.com/docs/observability/integrating-opentelemetry#out-of-the-box-schema)建议你在 exporter 里禁用自动创建 schema，并提前建好 schema。但由于 schema 迁移是打包在 OTel exporter 里的，如何最好地部署它们并不清楚。

对 Rotel，我们决定把 DDL 管理拆到一个独立的 CLI 工具里，让这些迁移容易部署。[clickhouse-ddl](https://github.com/streamfold/rotel/blob/main/src/bin/clickhouse-ddl/README.md) 工具会创建与 Rotel 和 OTel collector 都兼容的 schema。

我们把它发布成了 Docker 容器，这样你可以轻松创建摄取 OpenTelemetry 数据所需的表。下面是一个创建存储 trace span 所需表的例子：

```sh
docker run streamfold/rotel-clickhouse-ddl create \
    --endpoint https://abcd1234.us-east-1.aws.clickhouse.cloud:8443 \
    --traces --enable-json
```

你也可以像本文基准测试中那样，用 `Null` 表引擎创建迁移：

```bash
docker run streamfold/rotel-clickhouse-ddl create \
    --endpoint https://abcd1234.us-east-1.aws.clickhouse.cloud:8443 \
    --traces --enable-json \
    --engine Null
```

### 参考

* 基准测试框架：https://github.com/streamfold/rotel-clickhouse-benchmark
* Rotel：https://rotel.dev
* OTel loadgen：[https://github.com/streamfold/otel-loadgen](https://github.com/streamfold/otel-loadgen)

## 总结

- **1.1M → 3.7M 的提升不是靠单一黑科技**：JSON RowBinary 编码省下服务端反序列化成本（CPU 降 10%）、unmarshaling 移出 Tokio 执行器（吞吐翻倍、CPU 降 40%）、`lz4_flex` 的 unsafe 变体（3.6M → 3.7M），三步各有量级不同的贡献。
- **最大的收获来自一个「看起来只是挪代码」的重构**：把 CPU 密集的 unmarshal 从 8 线程的异步执行器挪到数十上百线程的阻塞池，表面上是解阻塞，实质是让分配与释放在同一个 arena 体系里完成。只从「别阻塞 async」这个角度理解，会错过真正的机制。
- **perf stat 比火焰图更快定位问题**：指令/周期比从 0.90 到 1.91、上下文切换降 32.5 倍，这两个数字一次就指向了锁竞争；而火焰图初看并没有明显异常，需要看含子调用的 `perf report` 才能把「等锁」和「释放内存」关联起来。
- **jemalloc 交叉验证是这次分析的关键一环**：不改代码只换分配器，CPU 同样从 93% 降到 40%，与挪线程的效果吻合。这种「用另一种手段复现同一现象」的验证方式，比再多跑几遍基准更有说服力。
- **踩过的坑要记住**：队列填满时 Kafka receiver 会继续读但立刻丢弃消息，此时 consumer lag 不涨、看起来一切正常，实际已在丢数据；判断饱和不能只看 lag，还得看内存曲线。
- **适用边界**：本文测的是「单台网关机把 trace 压进 ClickHouse」的吞吐，用 `Null` 引擎排除了落盘影响，且负载是合成数据（每 trace 约 100 span、无大字符串属性）。真实环境中 schema 设计、part 数量、merge 压力都可能成为新的瓶颈，4 倍这个数字应理解为「数据面本身的效率差」，而不是端到端成本差。
