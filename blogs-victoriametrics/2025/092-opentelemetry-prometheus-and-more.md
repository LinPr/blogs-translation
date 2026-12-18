# OpenTelemetry、Prometheus 与更多方案：哪个更适合指标采集与传输？

> 原文标题：OpenTelemetry, Prometheus, and More: Which Is Better for Metrics Collection and Propagation?
> 原文链接：https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/
> 发布日期：2025-02-05

---


## 核心要点

- 举例来说，最初你可以轻松地在一台 2 CPU、4GiB 内存的机器上运行 Prometheus 来监控 100 个应用
- 但很快，你可能需要监控 1 万个甚至多达 10 万个应用
- 借助 zstd，remote write 2.0 的带宽占用降低了 30%
- 在 Prometheus 生态中，Prometheus 3.x 的新 remote-write 协议把带宽占用降低了 40%
- 启用 zstd 压缩选项可以把这个数字提升到 60%

## 导读

举例来说，最初你可以轻松地在一台 2 CPU、4GiB 内存的机器上运行 Prometheus 来监控 100 个应用；但很快，你可能需要监控 1 万个甚至多达 10 万个应用；借助 zstd，remote write 2.0 的带宽占用降低了 30%。全文分 5 个小节展开。

---

## Prometheus 与 Remote Write

Prometheus 是云原生监控事实上的标准。它的工作方式非常简单：应用提供一个 `/metrics` HTTP API 端点，以文本格式暴露指标数据。Prometheus 从 `/metrics` 端点采集应用指标，把采集到的指标存到磁盘上，并允许通过基于 HTTP 的查询 API 分析这些指标。

尽管 Prometheus 生态有非常丰富的组件，它的核心 Prometheus Server（下文简称 Prometheus）仍然以单一二进制形式发布，无需额外依赖即可运行，这让它的安装与部署简单许多。

但反过来，这也让 Prometheus 难以扩展。举例来说，最初你可以轻松地在一台 2 CPU、4GiB 内存的机器上运行 Prometheus 来监控 100 个应用。但很快，你可能需要监控 1 万个甚至多达 10 万个应用。为了做到这一点，Prometheus 需要的资源会超过单台受限机器所能提供的。此外，这些应用可能部署在不同的集群和可用区。用单个 Prometheus 从各处采集数据是低效的。

幸运的是，Prometheus 还提供了两个重要特性：

1. Remote write：这允许 Prometheus 把指标数据发送到**远程存储**，例如 Thanos、Cortex、Mimir 和 VictoriaMetrics。这些远程存储方案天生就是为了解决可扩展性、高可用、多租户和长期存储等问题而设计。
2. Agent 模式：在这种模式下，Prometheus 作为数据采集 agent 工作。查询、告警和本地存储等功能被禁用，从而降低资源占用。这让 Prometheus 在从不同来源采集数据时更轻量、更高效。

一个利用上述特性的、大规模多应用架构的示例可能长这样：

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/metrics_monitoring.webp)*监控架构*

> 💡 **译注**：这里的关键分野是「采集」与「存储/查询」的解耦。传统单体 Prometheus 把两者绑在一起，因此受单机容量限制；一旦把数据通过 remote write 推给远端存储（Thanos、Mimir、VictoriaMetrics 之类），采集侧就可以退化成无状态的 agent 集群，按目标数量水平扩展，而存储侧独立扩展。这也解释了为什么下文 benchmark 里要专门对比「守护模式」的 Prometheus。

下图示意解耦后的采集与存储：

```
   ┌─────────┐  ┌─────────┐  ┌─────────┐
   │ app A   │  │ app B   │  │ infra   │   各目标 /metrics
   │/metrics │  │/metrics │  │ 组件    │
   └────┬────┘  └────┬────┘  └────┬────┘
        └────────────┼────────────┘
                     │ scrape（拉）
        ┌────────────┴─────────────┐
        │ 采集层（可水平扩展）       │
        │ Prometheus agent 模式     │
        │ OpenTelemetry Collector   │
        │ vmagent                   │
        └────────────┬─────────────┘
                     │ remote write / OTLP（推）
                     ▼
        ┌──────────────────────────┐
        │ 远程存储                  │
        │ Thanos / Mimir / VM       │
        │ 长期存储 + 多租户 + HA    │
        └──────────────────────────┘
```

## OpenTelemetry 与 OTLP

2019 年，OpenTelemetry 诞生了。它提供了一个统一、开源的可观测性标准，帮助用户避免因厂商锁定而陷入迁移陷阱。

OpenTelemetry 带来许多概念，例如 Signal，它指的是某一类遥测数据，比如 Tracing Signal、Metric Signal 和 Log Signal。在不同组件之间传输遥测数据的协议叫做 OpenTelemetry Protocol（OTLP）。

## Prometheus vs OpenTelemetry

谈到指标，很容易把 OpenTelemetry 与 Prometheus 放在一起比较：

|  | Prometheus | OpenTelemetry |
| --- | --- | --- |
| 数据模型 | Metrics | Metrics Signal |
| 数据传输协议 | Remote Write | OTLP |

你有没有想过：**既然 Prometheus 的数据模型和 remote write 协议已经是云原生监控中被广泛采用和支持的事实标准，我们为什么还要考虑 OpenTelemetry？**

假设你已经在运行 Kubernetes。Kubernetes 生态中的许多组件都以 Prometheus 文本格式暴露指标数据。例如：

1. [Kubernetes](https://kubernetes.io/docs/reference/instrumentation/metrics/)
2. [Istio](https://istio.io/latest/docs/reference/config/metrics/)
3. [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics)
4. …

由于这些组件尚未提供 OpenTelemetry 支持（也就是以 OTLP 格式推送数据），我们仍然必须**抓取它们，并把数据传到远程存储**。在这个场景下，哪个性能更好，**Prometheus 还是 OpenTelemetry**？

我们来跑个 benchmark。

## Benchmark

### 环境搭建

我们会分别运行 [Prometheus](https://github.com/prometheus/prometheus)（Agent 模式）、[OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector) 和 [vmagent](https://github.com/VictoriaMetrics/VictoriaMetrics)（VictoriaMetrics 的轻量级 agent），从分散在 3 个区域的 1200 个 Node exporter 采集数据，并通过不同协议把数据发送给接收端。

为了支持 OTLP、remote write 及其变体，以及各种自定义测试协议而不遇到任何瓶颈，我们构建了这个 [No-op receiver](https://github.com/jiekun/metrics-noop-receiver)，它只对数据做解压和反序列化，并记录一些统计指标，不做任何数据持久化操作。

这里是涉及的各组件明细：

|  | 版本 | 机器类型 | vCPU | 内存（GB） | 存储类型 |
| --- | --- | --- | --- | --- | --- |
| Prometheus | 2.53.3 | e2-highcpu-2 | 2 | 2 | 标准持久磁盘（HDD） |
| Prometheus | 3.0.1 | e2-highcpu-2 | 2 | 2 | 标准持久磁盘（HDD） |
| OpenTelemetry Collector | v0.115.0 | e2-highcpu-2 | 2 | 2 | 标准持久磁盘（HDD） |
| vmagent | v1.108.0 | e2-highcpu-2 | 2 | 2 | 标准持久磁盘（HDD） |
| Node exporter | 1.8.2 | e2-micro | 2(0.25) | 1 | 标准持久磁盘（HDD） |
| No-op Receiver | N/A | n2d-highcpu-4 | 4 | 4 | 均衡持久磁盘（SSD） |

整体的 benchmark 架构如下：

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/benchmark_setup.webp)*Benchmark 架构*

下图示意本次 benchmark 的拓扑：

```
   区域 1            区域 2            区域 3
   ┌────────┐        ┌────────┐        ┌────────┐
   │ 400 个 │        │ 400 个 │        │ 400 个 │   Node exporter
   │ node   │        │ node   │        │ node   │   （共 1200）
   │exporters│       │exporters│       │exporters│
   └───┬────┘        └───┬────┘        └───┬────┘
       │ 抓取             │                 │
       ▼                  ▼                 ▼
   ┌──────────────────────────────────────────────┐
   │ 2 vCPU / 2GB 的采集器（各自独立跑一份）        │
   │  Prometheus 2.53.3 │ Prometheus 3.0.1        │
   │  OpenTelemetry Collector │ vmagent           │
   └───────────────────────┬──────────────────────┘
                           │ remote write / OTLP
                           ▼
                   ┌───────────────┐
                   │ No-op Receiver│  4 vCPU / 4GB
                   │ 只解压+反序列化 │  不落盘
                   └───────────────┘
```

### 结果 #1

首先，作为基线，我们跑了几天的 benchmark，以确定各个被测对象的资源占用。

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/benchmark-1-resource.webp)*结果 #1 的 CPU 与内存*

看起来把 **Prometheus** 从 **2.x** 升级到 **3.x** 并不能帮你省下任何 CPU 或内存。而且 Prometheus 是所有被测对象中内存占用最高的。**OpenTelemetry Collector** 作为数据采集 agent，CPU 开销非常高，内存占用也相对较高。

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/benchmark-1-traffic.webp)*结果 #1 的流量*

网络流量反映了不同协议的效率。由于各被测对象抓取的是同一批目标，入流量基本一致。出流量显示，**Prometheus 3.x 中的 remote write 2.0 相比 remote write 1.0 节省了 40% 的带宽**。OTLP 的效率也不算高。vmagent 使用 [VictoriaMetrics remote write 协议](https://docs.victoriametrics.com/vmagent/#victoriametrics-remote-write-protocol)，它是 Prometheus remote write 1.0 的一个变体，用不同的压缩算法 [zstd](https://github.com/valyala/gozstd) 替代了效率较低的 [Snappy](https://github.com/google/snappy)，从而显著节省带宽。

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/benchmark-1-disk.webp)*结果 #1 的磁盘*

实例上的磁盘占用包括操作系统占用的空间，以及各被测对象产生的持久化数据。磁盘占用的波动反映了被测对象的使用情况。

在磁盘占用方面，由于 benchmark 没有模拟远程存储不可用的情况，OpenTelemetry Collector 和 vmagent 几乎不额外占用存储空间。然而 Prometheus 因为启用了 WAL（即使在 Agent 模式下），必须写入预写日志并每两小时清理一次，这导致了上图磁盘占用曲线中的锯齿状图案。

在初步分析之后，我们发现了一些值得进一步讨论的问题：

1. **为什么 OpenTelemetry Collector 的 CPU 占用远高于其他 agent**？
2. vmagent 只通过更换 Remote Write 1.0 的压缩算法就大幅降低了带宽消耗。**如果 remote write 2.0 也用 zstd 压缩，会不会有用？**

### 对 OpenTelemetry Collector 做性能剖析

OpenTelemetry Collector 的配置非常简单：

```
service:
  pipelines:
    metrics:
      receivers: [prometheus]
      processors: [batch]
      exporters: [otlp]
```

因此，CPU 开销问题要么出在 Prometheus receiver，要么出在 OTLP exporter。

通过添加 `extensions: [pprof]`，我们采集了 OpenTelemetry Collector 的 [profile 样本](../../202412-otlp-remote-write/otel-profile.prof)。剖析结果告诉我们，OpenTelemetry Collector 在抓取操作上花的时间更多，因此可以合理推断开销来自 **Prometheus receiver**。

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/otel-profile.webp)*对 OpenTelemetry Collector 做剖析*

考虑到以 Prometheus 文本格式抓取指标并不是 OpenTelemetry（Collector）的主要功能，这些性能缺陷看起来是合理的。优化它会是一个有趣的过程，但这不是本文的重点。

但**如果各种基础设施组件（比如 Node Exporter）能提供 OTLP 支持呢？OpenTelemetry Collector 会不会因此受益？**

于是我们重新设计了 OpenTelemetry Collector 的数据采集流程，并考察它在**推送模式**下采集数据时的资源占用。新架构如下：

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/otel_setup.webp)*OpenTelemetry Collector 的搭建*

**OpenTelemetry Collector helper** 仍然用 Prometheus receiver 抓取 Node exporter 的指标。数据随后由 OTLP exporter 以每秒 40 次请求、不做批处理的方式导出到 OpenTelemetry Collector。

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/benchmark-otel-receiver.webp)*对 OpenTelemetry Collector 做 benchmark*

通过对比我们发现，在这种模式下，OpenTelemetry Collector 的 CPU 占用下降了 1.56 倍，内存占用下降了 3.23 倍。

### zstd：银弹吗？

vmagent 定制版 remote write 1.0 的极低带宽占用让我们很意外，于是我们尝试把 zstd 也整合进 remote write 2.0。在 Prometheus 3.x 源码中做了一些简单修改后，我们观察到了以下结果：

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/benchmark-prometheus-vmagent-zstd.webp)*带 zstd 的 Prometheus 3.x*

借助 zstd，remote write 2.0 的带宽占用降低了 30%。我们本以为压缩算法的变化会影响 CPU 占用。然而在相同工作负载下，CPU 占用仅上升了 4%，可以忽略不计。可以合理认为，对于关心带宽、把基础设施分布到多个云厂商、需要跨可用区传输数据的用户，zstd 提供了显著价值。

### 完整结果

[](https://victoriametrics.com/blog/opentelemetry-prometheus-and-more/benchmark-full.webp)*Benchmark 结果*

benchmark 结果也可以在这里查看：[snapshots.raintank.io](https://snapshots.raintank.io/dashboard/snapshot/HS3eUWxbt8sjwyOByd6WclWElEAyUUMv?orgId=0)。

## 结论

我们最初想讨论的问题是：**既然 Prometheus 的数据模型和 remote write 协议已经被许多厂商和项目支持，我们为什么还要考虑 OpenTelemetry？**

结论是：在大多数 exporter（尤其是 Istio、kube-state-metrics 这类会产生大量 time series 的 exporter）能够提供 OTLP 支持之前，引入 OpenTelemetry 会带来额外成本。

在 Prometheus 生态中，**Prometheus 3.x 的新 remote-write 协议把带宽占用降低了 40%**。启用 zstd 压缩选项可以把这个数字提升到 60%。另一方面，由于 Prometheus 2.x 也会获得性能补丁，**两个大版本之间的资源占用差异看起来相当难以区分**。

而 **vmagent** 作为本 benchmark 中 OpenTelemetry Collector 与 Prometheus 3.x 的特殊竞争者，**能以极低的资源开销抓取 Prometheus 文本格式的指标数据，CPU 少用 3.2x/1.6x，内存少用 2.7x/3.0x**。同时，结合 remote write 1.0 与 zstd 压缩，它还能**把带宽占用降到最低，相比 remote write 2.0 节省 46% 的网络带宽**，对用户而言是极具性价比的选择。

随着 OpenTelemetry 和 Prometheus 不断推出新标准，如果更多 exporter 能增加支持以充分利用它们，新协议会展现出优势。但就目前而言，用户似乎仍有理由沿用既有标准。毕竟迁移与升级带来的不只是收益，还有不可忽视的成本。

- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [time series database](https://victoriametrics.com/blog/tags/time-series-database/)
- [benchmark](https://victoriametrics.com/blog/tags/benchmark/)
- [opentelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [prometheus](https://victoriametrics.com/blog/tags/prometheus/)
- [vmagent](https://victoriametrics.com/blog/tags/vmagent/)
- [remote write](https://victoriametrics.com/blog/tags/remote-write/)
- [otlp](https://victoriametrics.com/blog/tags/otlp/)

---

## 总结

**关键结论**

- 举例来说，最初你可以轻松地在一台 2 CPU、4GiB 内存的机器上运行 Prometheus 来监控 100 个应用
- 但很快，你可能需要监控 1 万个甚至多达 10 万个应用
- 借助 zstd，remote write 2.0 的带宽占用降低了 30%

**行文脉络**

- Prometheus 与 Remote Write
- OpenTelemetry 与 OTLP
- Prometheus vs OpenTelemetry
- Benchmark
- 结论

*（本段由正文结构与核心要点自动整理。）*
