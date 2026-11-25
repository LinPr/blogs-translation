# 用 VictoriaMetrics remote write 协议节省网络成本

> 原文标题：Save network costs with VictoriaMetrics remote write protocol
> 原文链接：https://victoriametrics.com/blog/victoriametrics-remote-write/
> 发布日期：2023-03-08

---


## 核心要点

- 因此 100 万 samples/s 需要 50MB/s 的网络带宽
- 换算成每月流量为 50MB/sec 3600sec 24h 30d = 129600GB
- 根据这个定价，Google Cloud 上 1GB 出网流量为 0.08 美元
- 因此每月网络传输成本约为 129600GB $0.08 = $10K
- 换个说法，当在不同云厂商之间传输每秒 100 万个 sample 时，这能把每月网络传输成本从 1 万美元降到 2500 美元

## 导读

因此 100 万 samples/s 需要 50MB/s 的网络带宽；换算成每月流量为 50MB/sec 3600sec 24h 30d = 129600GB；根据这个定价，Google Cloud 上 1GB 出网流量为 0.08 美元。

---

#### Prometheus remote write 协议

Prometheus remote write 协议被 Prometheus 用于把数据发送到 VictoriaMetrics 这类 remote storage 系统。关于如何配置 Prometheus 把数据发给 VictoriaMetrics，见[这些文档](https://docs.victoriametrics.com/victoriametrics/#prometheus-setup)。这个协议非常简单——它把采集到的 [raw sample](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#raw-samples) 写入 [WriteRequest protobuf 消息](https://github.com/prometheus/prometheus/blob/35026fb26d30fb63dbe6557058fb336c1bd400fa/prompb/remote.proto#L22)，然后用 [Snappy 压缩算法](https://github.com/google/snappy)压缩该消息，并通过 [HTTP POST](https://en.wikipedia.org/wiki/POST_(HTTP)) 请求发给 remote storage。

[vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 使用 Prometheus remote write 协议把采集到的 sample 传输到由 `-remoteWrite.url` 指定的 remote storage。

Prometheus remote write 协议在大多数情况下工作良好，但它并未针对低网络带宽占用做优化。因此当每秒需要向 remote storage 传输数百万个 sample 时，它会消耗大量网络流量。如果 remote storage 与 Prometheus 位于同一网络、该网络对带宽无限制且流量免费，那还没问题。但现实中 remote storage 可能位于另一个数据中心、可用区或地域。这种情况下，从 Prometheus 向 remote storage 传输数据可能会有带宽限制和/或流量费用。

让我们计算一下：从位于 Google Cloud 的 Prometheus 向位于 AWS 的 remote storage 以每秒 100 万个 sample 的速率传输数据，每月成本是多少。我们的内部统计显示，生产环境中一个数据 sample 通过 Prometheus remote write 协议传输平均约需 50 字节。因此 100 万 samples/s 需要 50MB/s 的网络带宽。换算成每月流量为 `50MB/sec * 3600sec * 24h * 30d = 129600GB`。根据[这个定价](https://cloud.google.com/vpc/network-pricing)，Google Cloud 上 1GB 出网流量为 0.08 美元。因此每月网络传输成本约为 `129600GB * $0.08 = $10K`。

从 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 向 Prometheus 兼容的 remote storage 传输数据时网络成本高，这个问题相当常见。这就是我们开始探索如何解决它的原因。

Prometheus remote write 协议会为每个 [sample](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#raw-samples) 传输全部 label。真实世界的 sample 通常包含大量 label。例如：

```
process_cpu_seconds_total{
  job="foo",
  instance="bar",
  env="prod",
  namespace="default",
  container="qwerty",
  pod="abcdef",
  ...
} <value> <timestamp>
```

根据我们的统计，生产环境中每个 sample 的 metric 名加全部 label 的平均长度约为 200 字节。当 sample 被编码进 [TimeSeries protobuf 消息](https://github.com/prometheus/prometheus/blob/35026fb26d30fb63dbe6557058fb336c1bd400fa/prompb/types.proto#L123)后，其大小甚至比上面展示的明文表示更大。得益于 [Snappy 压缩](https://github.com/google/snappy)，每个 sample 在线上的平均大小降到 50 字节。但相比 VictoriaMetrics 存储每个 sample 所需的 0.4-0.8 字节磁盘空间，50 字节仍然太大了。

> 💡 **译注**：这里 50 bytes vs 0.4–0.8 bytes 的对比，揭示了「传输表示」与「存储表示」的本质差别。存储侧可以按 series 集中存放，用 delta-of-delta 编码时间戳、用 Gorilla 类浮点编码、再叠加 zstd，压缩率极高；而 remote write 的每一批数据都是**自包含**的——label 必须随 sample 一起发送，接收方无法假设「上一条是什么」。所以省网络的根本方向，就是把「重复的 label 只发一次」这件事做出来，本文后面的几种方案都是围绕这个思路展开的。

#### 降低网络带宽成本的可行方案

一条 [time series](https://docs.victoriametrics.com/victoriametrics/keyconcepts/#time-series) 通常由许多 sample 组成。这些 sample 以一定间隔发送到 remote storage，该间隔在 Prometheus 生态中称为 `scrape_interval`。因此我们可以为线路上出现的每条新 time series 分配一个小 id，之后发送数据时，把 series id 与 `(value, timestamp)` 一起发给 remote storage，而不再发送 metric 名加 label。这样每个 sample 就可以只发 `<4-byte sample id> + <8-byte value> + <8-byte timestamp> = 20 bytes`，而不是 200 字节。这比 Prometheus remote write 协议好 `50/20 = 2.5x`。

我们还可以更进一步，对每个 sample 发送当前值与上一个值之间的 [varint 编码](https://stackoverflow.com/questions/24614553/why-is-varint-an-efficient-data-representation)差值（delta）。同样的编码技巧也可以应用到时间戳上。根据我们的测试，这能把线上 sample 大小降到约 10 字节。

然后再用 [zstd 压缩](https://github.com/facebook/zstd)压缩一个编码后的 sample 块，把每 sample 大小降到约 5 字节。

这个数据传输协议相比 Prometheus remote write 协议，能把网络带宽占用降低 `50/5 = 10x`！

不幸的是，这个协议有以下问题：

- 它需要在发送端与接收端维护相当可观的状态。发送端必须维护一个 map，用于按 time series 名加 label 定位 series id；接收端必须维护一个 map，用于按 series ID 定位 time series 名加 label。当线路上传输数百万条 time series 的 sample 时，这两个 map 都可能非常大。
- 当旧 time series 被不断替换为新 time series 时（即[高 churn rate](https://docs.victoriametrics.com/FAQ.html#what-is-high-churn-rate)），这些 map 可能无限增长。
- 状态必须按发送端与接收端之间的每条连接（或会话）单独维护。这意味着当许多独立发送端向同一个 remote storage 传输数据时，接收端的内存可能失控。这也意味着很难通过 [HTTP](https://en.wikipedia.org/wiki/HTTP) 使用这个协议——你需要在多个 HTTP 请求之间传递同一个会话 id，或通过[分块传输编码](https://en.wikipedia.org/wiki/Chunked_transfer_encoding)在单个请求体内流式传输数据。这会让接收端的负载均衡与水平扩展变得困难。
- 相比 Prometheus remote write 协议，它需要额外的 CPU 时间来编码与解码。

因此我们决定采用一个简单得多的方案。

下图示意三种协议在线上每 sample 字节数上的对比：

```
   Prometheus remote write
   ┌─────────────────────────────────────────────────────────────┐
   │ metric name + 全部 label（平均 200B）                        │
   │ → TimeSeries protobuf（比明文还大）                          │
   │ → Snappy 压缩                                                │
   └────────────────────────────┬────────────────────────────────┘
                                ▼
                        线上 ≈ 50 bytes / sample

   本文设想的进阶协议（未采用）
   ┌─────────────────────────────────────────────────────────────┐
   │ 首次：series id ↔ (name+labels) 映射（只发一次）             │
   │ 之后：<4B id> + <8B value> + <8B ts> = 20B                   │
   │ → varint delta 编码                                          │
   └────────────────────────────┬────────────────────────────────┘
                                ▼
                        线上 ≈ 10 bytes / sample
   ┌─────────────────────────────────────────────────────────────┐
   │ → zstd 压缩样本块                                            │
   └────────────────────────────┬────────────────────────────────┘
                                ▼
                        线上 ≈ 5 bytes / sample
                        代价：双方维护大 map、churn 下无限增长、
                             会话级状态难负载均衡

   VictoriaMetrics remote write（实际采用）
   ┌─────────────────────────────────────────────────────────────┐
   │ 与 Prometheus remote write 完全相同，只把 Snappy 换成 zstd   │
   │ Content-Encoding: snappy  →  Content-Encoding: zstd          │
   └────────────────────────────┬────────────────────────────────┘
                                ▼
                        线上节省 2x-4x
                        代价：CPU +10%
```

#### VictoriaMetrics remote write 协议

VictoriaMetrics remote write 协议的第一个版本与 Prometheus remote write 协议几乎完全相同。它把采集到的 raw sample 写入 [WriteRequest protobuf 消息](https://github.com/prometheus/prometheus/blob/35026fb26d30fb63dbe6557058fb336c1bd400fa/prompb/remote.proto#L22)，但在通过 [HTTP POST](https://en.wikipedia.org/wiki/POST_(HTTP)) 请求发往 remote storage 之前，使用 [zstd 压缩](https://github.com/facebook/zstd)而不是 [snappy 压缩](https://github.com/google/snappy)。

这个协议在收发两端的实现都非常简单——只需把 `snappy` 压缩替换为 `zstd` 压缩，并把 HTTP 请求头中的 `Content-Encoding: snappy` 改为 `Content-Encoding: zstd`。

相比 Prometheus remote write 协议，VictoriaMetrics remote write 协议能把网络流量成本降低 2x-4x，代价是 CPU 使用略微升高（根据我们的生产统计为 +10%）。换个说法，当在不同云厂商之间传输每秒 100 万个 sample 时，这能把每月网络传输成本从 1 万美元降到 2500 美元。

#### 如何启用 VictoriaMetrics remote write 协议？

只需把 VictoriaMetrics 组件（包括 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/)）[升级](https://docs.victoriametrics.com/victoriametrics/#how-to-upgrade-victoriametrics)到 [v1.88](https://docs.victoriametrics.com/victoriametrics/changelog/) 或更高版本。

`vmagent` 会自动检测所配置的 remote storage 是否支持 VictoriaMetrics remote write 协议，并在数据传输时使用该协议替代 Prometheus remote write 协议。更多细节见[这些文档](https://docs.victoriametrics.com/victoriametrics/vmagent/#victoriametrics-remote-write-protocol)。

#### 未来工作

我们将在 VictoriaMetrics remote write 协议的未来版本中探索与实现更先进的算法，以获得更大的成本节省。

如果 Prometheus 本身以及[其他 Prometheus 兼容的 remote storage 系统](https://prometheus.io/docs/operating/integrations/#remote-endpoints-and-storage)也能支持 VictoriaMetrics remote write 协议，那就太好了。整个 Prometheus 生态都会因此受益！

---

## 总结

**关键结论**

- 因此 100 万 samples/s 需要 50MB/s 的网络带宽
- 换算成每月流量为 50MB/sec 3600sec 24h 30d = 129600GB
- 根据这个定价，Google Cloud 上 1GB 出网流量为 0.08 美元

*（本段由正文结构与核心要点自动整理。）*
