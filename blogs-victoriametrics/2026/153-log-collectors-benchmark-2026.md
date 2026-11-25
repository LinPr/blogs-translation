# Kubernetes 日志采集器基准测试：vlagent、Vector、Fluent Bit、OpenTelemetry Collector 等

> 原文标题：Benchmarking Kubernetes Log Collectors: vlagent, Vector, Fluent Bit, OpenTelemetry Collector, and more
> 原文链接：https://victoriametrics.com/blog/log-collectors-benchmark-2026/
> 发布日期：2026-03-20

---


## 核心要点

- vlagent 峰值投递 143k logs/sec —— 比第二名 Fluent Bit（31.3k）高 4.5 倍
- 在 10k logs/sec 时，vlagent 的 CPU 占用比 Fluent Bit 低 4.2 倍，比 Promtail 低 10.5 倍
- 整个基准测试期间 Node 的 CPU 利用率始终低于 50%，因此所有采集器都有足够余量公平竞争，而 Node 本身不会成为瓶颈
- 因为 Kubernetes 建议每个 Node 最多 110 个 Pod
- 默认值是 60 秒 —— 长到足以让写入新 Pod 日志文件的日志在被 Vector 发现之前就被丢掉，造成静默日志丢失

## 导读

在 VictoriaMetrics，我们构建了 [vlagent](https://docs.victoriametrics.com/victorialogs/vlagent/) 作为面向 VictoriaLogs 的高性能日志采集器。为了验证它在类生产负载下的性能与正确性，我们开发了一套基准测试框架，并针对 8 个主流日志采集器跑了一遍。本文会讲测试方法、吞吐结果、资源占用以及投递正确性。（全文分 3 个小节展开。）

---

参与测试的采集器：

- [VictoriaLogs Agent](https://docs.victoriametrics.com/victorialogs/vlagent/)（vlagent）v1.48.0
- [Vector](https://vector.dev/) v0.53.0
- [Promtail](https://grafana.com/docs/loki/latest/send-data/promtail/) v3.5.1
- [Grafana Alloy](https://grafana.com/docs/alloy/latest/) v1.13.2
- [Grafana Agent](https://grafana.com/docs/agent/latest/) v0.44.2
- [Fluent Bit](https://fluentbit.io/) v4.2.3
- [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) v0.146.1
- [Filebeat](https://www.elastic.co/beats/filebeat) v9.3.1
- [Fluentd](https://www.fluentd.org/) v1.19.1

Promtail 与 Grafana Agent 是 Grafana Alloy 的前身。把它们纳入测试，是为了展示两代产品之间的性能差异。

我们把所有基准测试的配置与源码都公开了，你可以独立复现与验证结果。基准测试源码位于：**<https://github.com/VictoriaMetrics/log-collectors-benchmark>**

## 基准测试

基准测试由四部分组成：

1. **log-generator** —— 一个以多个 Pod 部署的程序，每个 Pod 按可配置的速率把 JSON 日志记录写到 stdout。每条记录包含 `sequence_id`（单调递增整数）、时间戳，以及一组随机挑选的、Kubernetes 应用结构化日志里常见的字段：日志级别、组件名、HTTP method、状态码等。记录平均大小约 216 字节。

   ```
   {"_time":"...","_msg":"API rate limit exceeded","sequence_id":50,"level":"DEBUG","status_code":404}
   {"_time":"...","_msg":"Payment transaction initiated","sequence_id":51,"level":"INFO","component":"user-service","method":"GET","status_code":500,"duration_ms":209,"user_id":"user_5111","bytes_sent":3836,"region":"ap-southeast-1"}
   {"_time":"...","_msg":"Service health check passed","sequence_id":52,"level":"ERROR","component":"notification-service","method":"PUT","status_code":503,"duration_ms":920,"user_id":"user_9899","bytes_sent":5601,"error_type":"AuthenticationError","trace_id":"trace-a1b2c3d4"}
   {"_time":"...","_msg":"User authentication completed","sequence_id":53,"component":"payment-service","status_code":201,"duration_ms":322,"user_id":"user_9454"}
   ```
2. **Log collector** —— 被测系统。它从 `/var/log/pods` 或 `/var/log/containers` 跟踪（tail）Pod 日志，解析 log-generator Pod 生成的 JSON 编码日志内容，并用各采集器自有的协议把记录发送给 log-verifier：[JSON Lines](https://jsonlines.org/)（vlagent、Vector、Fluent Bit、Fluentd）、[Loki](https://grafana.com/docs/loki/latest/reference/loki-http-api/#ingest-logs)（Alloy、Grafana Agent、Promtail）、[Elasticsearch](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-bulk)（Filebeat）、[OpenTelemetry](https://opentelemetry.io/docs/specs/otel/logs/data-model/)（OpenTelemetry Collector）。
3. **log-verifier** —— 接收采集器发来的日志，支持上面列出的全部协议。对每个「采集器 + Pod」组合，它跟踪观测到的最大 `sequence_id` 与收到的日志总数。由于 `sequence_id` 从 1 开始严格按 1 递增，两个值之间的任何缺口都意味着日志丢失。它还把投递延迟（从日志记录生成到抵达 log-verifier 之间的时间）记录为 histogram。所有指标通过 Prometheus 暴露。
4. **VictoriaMetrics + Grafana** —— 采集并可视化容器 CPU/内存指标以及 log-verifier 的输出。

基准测试的架构如下图示：

```
┌────────────────────────────────────────────────────────┐
│ ┌────────────────┐   写 stdout   ┌──────────────────┐  │
│ │ log-generator  │──────────────▶│ /var/log/pods    │  │
│ │ 多个 Pod       │               │ 与 containers    │  │
│ └────────────────┘               └────────┬─────────┘  │
│                                           │ tail       │
│                                           ▼            │
│                         ┌────────────────────────────┐ │
│                         │ log collector（被测系统）  │ │
│                         │ 按 JSONL/Loki/ES/OTLP 投递 │ │
│                         └─────────────┬──────────────┘ │
│                                       │                │
│                                       ▼                │
│                         ┌────────────────────────────┐ │
│                         │ log-verifier               │ │
│                         │ 比对 sequence_id、算延迟   │ │
│                         └─────────────┬──────────────┘ │
│                                       │ /metrics       │
│                                       ▼                │
│              ┌─────────────────────────────────┐       │
│              │ VictoriaMetrics ──▶ Grafana     │       │
│              └─────────────────────────────────┘       │
└────────────────────────────────────────────────────────┘
```

### 测试环境

基准测试运行在一台 Google Cloud `n2-highcpu-32` 虚拟机（32 vCPU、32 GiB 内存、本地 SSD 磁盘）上，所有组件 —— 日志采集器、log-generator、log-verifier、VictoriaMetrics、vmagent 与 Grafana —— 都跑在同一个单 Node 的 `kind` Kubernetes 集群里。

把全部采集器放在同一 Node、共享本地 SSD 是有意为之。本地 SSD 提供的写 IO 带宽足以存放 log-generator 生成的日志。采集器读取的日志文件大概率会被 OS page cache 缓存，因此磁盘读 IO 也不应成为瓶颈。至于 CPU 与内存，生产环境中的采集器通常与其他工作负载共享一个 Node —— 同时运行所有采集器正是在模拟这种资源争抢。整个基准测试期间 Node 的 CPU 利用率始终低于 50%，因此所有采集器都有足够余量公平竞争，而 Node 本身不会成为瓶颈。

每个采集器都通过其官方 Helm chart 部署，并使用完全相同的资源约束：

- CPU limit：**1 core**
- 内存 limit：**1 GiB**

没有对任何采集器做性能调优 —— 没有自定义 buffer 大小、batch 大小、flush 间隔、worker 线程数，也没有改 GC 之类的运行时参数。所有配置都基于官方 Helm chart 的默认值，只做了与基准测试环境集成所必需的最小改动。

### 吞吐结果

下图展示了所有采集器同时运行时，日志写入速率随时间的变化。测试中共 100 个独立的 log-generator Pod，每个 Pod 写自己的专属日志文件：

vlagent 随负载增加持续线性扩展，而其他日志采集器都在 40k logs/sec 以下触顶。第二名 Fluent Bit 停在 31.3k —— 比 vlagent 的峰值低 4.5 倍。

100 Pod 场景下各采集器的最大吞吐：

| 采集器 | 最大吞吐（logs/sec） | 相对领先者 |
| --- | --- | --- |
| **vlagent** | **143 000** | 1.0x |
| Fluent Bit | 31 300 | 4.5x |
| Vector | 25 000 | 5.7x |
| OpenTelemetry Collector | 20 500 | 6.9x |
| Alloy | 15 700 | 9.1x |
| Grafana Agent | 14 800 | 9.7x |
| promtail | 13 400 | 10.6x |
| Filebeat | 5 250 | 27.2x |
| fluentd | 5 100 | 28.0x |

之所以选择 100 Pod 场景作为主要对比点，是因为 Kubernetes [建议每个 Node 最多 110 个 Pod](https://kubernetes.io/docs/setup/best-practices/cluster-large/)，所以 100 Pod 对单 Node 部署来说是一个现实的上界。既然基准测试的目标是把系统压到极限，这就是最相关的场景。1、50、150 与 200 Pod 的额外快照见[详细结果](#详细结果)一节，供对比参考，不过各场景之间的差异很小。

### CPU 占用

为了公平比较 CPU 效率，我们看约 10k logs/sec（2 Pod × 5000 logs/sec）时的资源占用 —— 在这个点上几乎所有采集器都还不丢日志。Filebeat 与 fluentd 未纳入这一比较，因为它们在这个吞吐水平上就已经开始丢日志了。

| 采集器 | 10k logs/sec 时的 CPU | 相对领先者 |
| --- | --- | --- |
| **vlagent** | **0.062** | 1.0x |
| Fluent Bit | 0.260 | 4.2x |
| Vector | 0.412 | 6.6x |
| OpenTelemetry Collector | 0.491 | 7.9x |
| Grafana Agent | 0.552 | 8.9x |
| Alloy | 0.578 | 9.3x |
| promtail | 0.655 | 10.5x |

完整细节见[完整 Grafana 快照](https://snapshots.raintank.io/dashboard/snapshot/DqUJB7RvSEnGYtMzXjuJmp4Zk9jPWCAv)。

下图展示**整个测试期间**的 CPU 占用，负载从零一路涨到各采集器的上限：

Fluent Bit 与 Filebeat 在该负载下的内存峰值超过了 1 GiB 容器限制，导致容器被 OOM killer 杀掉。这正是图里出现断档的原因。

### 内存占用

内存同样在约 10k logs/sec 的吞吐点上测量，此时几乎所有采集器都不丢日志。Filebeat 与 fluentd 未纳入这一比较，因为它们在这个吞吐水平上就已经开始丢日志了。

| 采集器 | 10k logs/sec 时的平均内存 | 相对领先者 |
| --- | --- | --- |
| **vlagent** | **27.91 MiB** | 1.0x |
| promtail | 63.00 MiB | 2.2x |
| Alloy | 66.44 MiB | 2.4x |
| Grafana Agent | 72.49 MiB | 2.6x |
| Fluent Bit | 78.10 MiB | 2.8x |
| OpenTelemetry Collector | 106.83 MiB | 3.8x |
| Vector | 153.50 MiB | 5.5x |

完整细节见[完整 Grafana 快照](https://snapshots.raintank.io/dashboard/snapshot/DqUJB7RvSEnGYtMzXjuJmp4Zk9jPWCAv)。

下图展示**整个测试期间**的内存占用，负载从零一路涨到各采集器的上限：

Fluent Bit 与 Filebeat 在该负载下的内存峰值超过了 1 GiB 容器限制，导致容器被 OOM killer 杀掉。这正是图里出现断档的原因。

> 💡 **译注**：这里比较吞吐、CPU、内存用了三个不同的「口径」，读的时候要留意：吞吐取的是**峰值**（各采集器被压到极限时的最高值），而 CPU 与内存取的是**固定 10k logs/sec 这个共同工作点**。之所以不都在峰值比较，是因为 Filebeat、fluentd 在更低负载下就丢日志，峰值数字没有可比性；而若都在峰值比 CPU，就等于把「谁能吃更多」和「谁更省」混在一起了。

### 详细结果

下面的快照包含每个场景的完整指标集：日志丢失率、吞吐、CPU 与内存占用、网络用量、容器重启次数，以及 CPU throttling。

| Pod 数 | 快照 |
| --- | --- |
| 1 | [查看](https://snapshots.raintank.io/dashboard/snapshot/fS0AonRvjHN06plhfgMMJ3bqHxtI9Nhm) |
| 10 | [查看](https://snapshots.raintank.io/dashboard/snapshot/ifWQ3oV3IuY3mlnpuCwUxBcj96GE5ncs) |
| 50 | [查看](https://snapshots.raintank.io/dashboard/snapshot/zt6yd8LFq5iFQmvsKIV46lEDf5rNHiJk) |
| 100 | [查看](https://snapshots.raintank.io/dashboard/snapshot/JJzQZuhEJBpGobp60IMVo1lZJ9CPH1YS) |
| 150 | [查看](https://snapshots.raintank.io/dashboard/snapshot/fWYU1CVnqNxw6fGb9pXz7e3i7PI4RuGu) |
| 200 | [查看](https://snapshots.raintank.io/dashboard/snapshot/vidpvG8HixosKuejHrW6oBG4pgs5T4Ic) |

我们没有测 200 Pod 以上的场景，因为 Kubernetes [建议每个 Node 最多 110 个 Pod](https://kubernetes.io/docs/setup/best-practices/cluster-large/)。

## 正确性

### 文件轮转期间的不完整日志记录

Fluent Bit 与 Vector 都可能在容器日志文件轮转期间发出不完整的日志记录。根因在于 `containerd` 在轮转期间的写入行为：在高吞吐下，`containerd` 可能只把日志记录的一部分写进当前文件就发生了轮转，剩余部分写进了新文件。

结果就是字段缺失的畸形 JSON 记录。如果你的管道依赖特定字段做路由、过滤或变换，这些记录会带来麻烦 —— 它们确实到达了，但是坏的。

当采集器没有足够 CPU 跟上日志流时，这个问题是可预期的：它会错过 `containerd` 轮转文件的时刻，从而把一条记录拆到两个文件里。任何采集器都可能遇到，包括 vlagent。Fluent Bit 与 Vector 的案例之所以值得注意，是因为**即使 CPU 使用率很低它们也产出了拆分的记录**。与其他采集器不同，它们不会把来自两个文件的片段拼成一条记录 —— 每一部分都被当作独立的日志记录转发出去。我们已向 Fluent Bit 团队报告此问题：<https://github.com/fluent/fluent-bit/issues/11602>

Vector 在我们的测试中也产出了拆分记录，但频率低得多 —— 2 条 vs Fluent Bit 的 34 条。两个数字都是在相同负载（2 个 Pod 产生 10k logs/sec）下、1 小时测试中记录的。我们在数小时里反复跑了这个测试 —— 没有其他采集器产出过畸形记录。我们已向 Vector 团队报告此问题：<https://github.com/vectordotdev/vector/issues/24981>

畸形日志总计：Fluent Bit 产出 34 条缺少 `sequence_id` 的记录，Vector 产出 2 条。

完整细节见[完整 Grafana 快照](https://snapshots.raintank.io/dashboard/snapshot/DqUJB7RvSEnGYtMzXjuJmp4Zk9jPWCAv)。

### Vector：默认配置带来的问题

#### 新 Pod 文件上的静默日志丢失

Vector 有一个 `glob_minimum_cooldown_ms` 参数，用于控制它多久重新扫描一次文件系统以发现新的日志文件。默认值是 60 秒 —— 长到足以让写入新 Pod 日志文件的日志在被 Vector 发现之前就被丢掉，造成静默日志丢失。修复办法是把 [`glob_minimum_cooldown_ms`](https://vector.dev/docs/reference/configuration/sources/kubernetes_logs/#glob_minimum_cooldown_ms) 调低。我们在基准测试中用了 10 秒，问题随之消失。

Fluent Bit 有类似选项，但默认就是 10 秒，所以开箱即用不会遇到这个问题。

#### 高负载下的文件描述符泄漏

在高负载下，Vector 把日志文件排入队列的速度快于它处理的速度，导致文件描述符数量无限增长。由于 OS 在进程持有文件句柄时无法删除文件，被轮转的日志文件会在磁盘上堆积，可能占满 Node 的磁盘空间。

如果负载下降，Vector 最终会追上并投递所有内容。但如果它先把磁盘用尽，或者在积压增长期间重启，那么文件描述符被释放、文件被删除，那些日志也就没了。

Vector 有一个 [`rotate_wait_secs`](https://vector.dev/docs/reference/configuration/sources/file/#rotate_wait_secs) 选项，用于控制它对一个已轮转日志文件保持文件描述符多久。默认值是不限制，意味着只要还有积压，Vector 就会一直持有已轮转的文件。把它调低会让 Vector 更快释放已轮转文件的描述符，但如果文件在 Vector 追上之前就被删除，那些还没读到的日志就会丢失。

其他采集器不会对已轮转文件保持打开的文件描述符，因此不会累积描述符。代价是：在同样的过载条件下，一旦文件被轮转并删除，它们就会直接丢掉未读的日志。

要在高负载下避免其他采集器丢失日志：

- 增大轮转前的日志文件大小 —— 文件越大，采集器在轮转发生前就有越多时间读完它。
- 给采集器更多 CPU 与内存 —— 有余量的采集器即使在负载尖峰期间也能跟上日志文件。
- 在源头抑制噪声日志 —— 应用经常把同一个错误每秒刷几千次。这类日志更适合尽早丢弃。多数采集器支持按容器或日志流做限流（rate limiting）或采样。跳过它们，采集器就能把容量留给真正重要的日志。

#### 积压期间的 Pod 元数据丢失

当一个 Pod 被删除、而 Vector 还积压着它的日志时，Vector 会丢失该 Pod 的元数据 —— 附加在日志记录上的 label、annotation 以及其他 Kubernetes 属性。日志最终会被投递，但元数据已被剥离，这可能破坏下游的过滤与路由。

## 总结

在完全相同的资源约束（1 CPU、1 GiB 内存）且不做任何调优的前提下：

- vlagent 峰值投递 **143k logs/sec** —— 比第二名 Fluent Bit（31.3k）高 4.5 倍。
- 在 10k logs/sec 时，vlagent 的 CPU 占用比 Fluent Bit **低 4.2 倍**，比 Promtail **低 10.5 倍**。
- vlagent 在 10k logs/sec 时的内存占用最低，为 **27 MiB**。
- fluentd 与 Filebeat 在达到 10k logs/sec 之前就开始丢日志。
- Fluent Bit 与 Vector 可能在文件轮转期间产出不完整的日志记录，这会破坏依赖特定字段做路由或变换的管道。

## 你应该切换到 vlagent 吗？

vlagent 目前还不支持多行日志拼接（例如 Java 堆栈）与自定义格式解析（例如 nginx access log）。如果你的管道依赖这些能力，暂时请继续使用可配置性更强的采集器。我们正在做这件事 —— 计划中的实现会基于 [LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/) 查询语言。进展请看[这个特性请求](https://github.com/VictoriaMetrics/VictoriaLogs/issues/858)。

除此之外，如果你想要一个简单、快速、可靠的日志采集器，可以考虑切换到 vlagent：

- 无需任何配置即可自动解析 JSON 日志与 [Kubernetes 系统日志](https://kubernetes.io/docs/concepts/cluster-administration/system-logs/)。例如这样一行 `I1025 00:15:15.525108 1 controller_utils.go:116] "Pod status updated"` 会被自动解析成结构化 JSON 对象。
- 自动发现并采集 Kubernetes 集群中所有容器的日志。[victoria-logs-collector](https://docs.victoriametrics.com/helm/victoria-logs-collector/) Helm chart 提供了一份开箱即用的 Kubernetes 配置，几乎无需额外设置。
- 用 [LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/) 按 Pod/Node 的 label 或 annotation 过滤日志 —— 在噪声或无关日志到达后端之前就丢弃它们。
- 后端不可用时做磁盘缓冲 —— 日志进入持久队列，连接恢复后再投递，不需要 Kafka 或其他数据总线。
- 同时把日志复制到多个目的地，每个目的地有独立的磁盘缓冲。
- 不丢日志 —— vlagent 的设计目标是每条日志记录至少投递一次（at least once）。

vlagent 默认把采集到的日志发送给 VictoriaLogs，但也支持 Fluent Bit、Vector 与 ClickHouse 作为目的地。细节见[文档](https://docs.victoriametrics.com/victorialogs/vlagent/#remote-write-format)。

vlagent 可以与现有的日志采集器并存部署。上手请见[文档](https://docs.victoriametrics.com/victorialogs/vlagent/#kubernetes-collector-configuration)。
