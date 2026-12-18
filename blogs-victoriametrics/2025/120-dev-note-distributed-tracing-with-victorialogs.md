# 开发者笔记：分布式追踪研究——与 Tempo 和 ClickHouse 的对比

> 原文标题：Developer's Note: Research on Distributed Tracing, Comparing With Tempo and ClickHouse
> 原文链接：https://victoriametrics.com/blog/dev-note-distributed-tracing-with-victorialogs/
> 发布日期：2025-06-09

---


## 核心要点

- 2. 后来我加入 Futu（虽然只待了 3 个月），和可观测性团队有过简短交流
- 它在 Jaeger v1 中作为插件存在，到 Jaeger v2 时社区已引入原生支持——这证明了基于 LSM-Tree 的列式存储确实很适合 trace span 数据
- 在内存使用方面，ClickHouse（14%，1.12 GiB）≈ VictoriaLogs（14.4%，1.15 GiB）< Tempo（53.3%，4.26 GiB）
- 相比之下，Tempo 用了超过 4 倍的内存，且波动明显，最终出现 out-of-memory 问题
- Tempo 使用对象存储，按云厂商的指标其数据量约为 4.4 GiB，但采集间隔是 15 分钟，精度不够

## 导读

谈到可观测性，人们常提到它的三大支柱：metrics、tracing、logging。在 **VictoriaMetrics**，我们已经有了 metrics 与 logging 的方案：Victoria**Metrics** 与 Victoria**Logs**。这些年来，社区里一直有一个常见问题：Victoria**Traces** 什么时候发布？（全文分 7 个小节展开。）

---

如果你对这个话题感兴趣，这篇文章就是为你准备的。
我们会分享对分布式追踪的研究结果，并探讨两个关键问题：**会不会有 VictoriaTraces？它能有多强的竞争力？**

## 1. 哪种数据库最适合存 trace span？

一条 trace 是许多 span 的集合。所以如果要从头构建 VictoriaTraces，首先要考虑的是：**一个 span 长什么样，哪种数据库最适合存这类数据？**

下面是一个 trace span 的例子：

```
{
  "name": "/v1/sys/health",
  "context": {
    "trace_id": "7bba9f33312b3dbb8b2c2c62bb7abe2d",
    "span_id": "086e83747d0e381e"
  },
  "parent_id": "",
  "start_time": "2021-10-22 16:04:01.209458162 +0000 UTC",
  "end_time": "2021-10-22 16:04:01.209514132 +0000 UTC",
  "status_code": "STATUS_CODE_OK",
  "status_message": "",
  "attributes": {
    "http.method": "GET",
    "http.target": "/v1/sys/health",
    "http.server_name": "mortar-gateway",
  },
  "events": [
    {
      "name": "",
      "message": "OK",
      "timestamp": "2021-10-22 16:04:01.209512872 +0000 UTC"
    }
  ]
}
```

你很容易观察到，**它本质上就是一堆 key-value**。只有很少一部分（比如 `trace_id` 与 `attributes`）用于查询，其余主要是为了展示。

如果你熟悉一些日志方案，可能知道日志可分为两类：结构化日志与非结构化日志。**trace span** 与**结构化日志**非常相似，有大量共同点：

1. 二者都由 key-value 对（也叫 field、attribute 或 tag）组成，而且常常**包含重复内容**。
2. **二者对写入速率都有极高要求。** 例如，机构在单日内采集 TB 级甚至 PB 级的日志与 trace 是很常见的。
3. **这些数据中只有一小部分会被查询**，所以常用采样策略来提升存储效率与查询性能。

目前，很少有数据结构能**同时针对读性能、写性能与磁盘空间（也就是压缩率）做优化**。多数情况下只能有效做到其中一两个。对于结构化日志与 trace span，设计通常优先考虑**写入吞吐**与**存储效率**。因此：

1. 基于 LSM-Tree 的数据结构通常比基于 B+Tree 的更合适。前者通常写性能更好，后者优先保证查询性能。
2. 列式数据库比行式数据库有更好的空间利用率，因为列（或 field）内数据相似度更高，有利于压缩。反过来，行式存储更容易取出整行，有利于查询速度。

至此，我们的目标变得更清晰了一点：**VictoriaTraces 很可能是一个基于 LSM-Tree 的列式存储数据库**。

## 2. 重新造轮子？

在重新造轮子之前，我们先确认了**哪些现有数据库已经满足这些要求**。如果你是 Jaeger 用户，可能熟悉它的某个存储后端：**ClickHouse**。它在 Jaeger v1 中作为[插件](https://github.com/jaegertracing/jaeger-clickhouse)存在，到 Jaeger v2 时社区已引入[原生支持](https://github.com/jaegertracing/jaeger/issues/4196)——**这证明了基于 LSM-Tree 的列式存储确实很适合 trace span 数据。**

谁在用 ClickHouse 存 trace？

1. 我在 **Shopee** 工作时，内部追踪平台基于改造过的 Jaeger。它最初用 Elasticsearch，但随着数据量增长，后端被切到了 ClickHouse。
2. 后来我加入 **Futu**（虽然只待了 3 个月），和可观测性团队有过简短交流。那里的追踪平台用 Zipkin，刚从 Cassandra 迁到 ClickHouse。
3. 加入 VictoriaMetrics 之前，我在 **TTChat** 工作，用的是腾讯云的追踪平台。查看导出的 trace span 数据时，我注意到一些具有 ClickHouse 特征的表名（比如带 `_ch_` 前缀）。所以腾讯云应该也是 ClickHouse 用户之一。

VictoriaLogs v1.0.0 发布后不久，我们发现**它可能已经满足存储 trace span 的要求**。它本就是为结构化日志设计的，而如前所述，结构化日志与 trace span 在很多方面相似。

（原文配图：这个想法。）

所以**我们决定不从头构建 VictoriaTraces，而是用 VictoriaLogs 做一个概念验证**：万一能行呢？万一效果很好呢？

## 3. VictoriaLogs 的数据模型与 trace span

在 VictoriaLogs 中，每条日志由多个 field 组成，包括若干特殊 field 与普通 field：

- Stream Field：用于组织数据、充当索引以缩小查询范围。例如 `{application_name="...", env="..."}`。高基数值（如 `ip`、`user_id`、`trace_id`）不适合作为 stream field。
- Time Field：每条日志必须包含时间戳。它帮助缩小时间范围查询时扫描的数据量。
- Ordinary Field：任何内容都可以作为 key-value 存在普通 field 中。

在 VictoriaLogs 中存 trace span，过程很直接：**把所有内容摊平成 field，并选取特定 field 作为 stream field / time field**。

例如，**service name** 与 **span name**（在 Jaeger 里也叫 **operation name**）通常被用作主要搜索条件。由于它们基数较低，很适合作为 stream field。其他所有 span attribute 都摊平成普通 field。

（原文配图：VictoriaLogs 中的 trace span。）

## 4. 数据写入性能

我们最关心的是 VictoriaLogs 的数据写入性能与其他竞品相比如何。

Jaeger 与 Grafana Tempo 在分布式追踪中被广泛使用。为做概念验证，我们选择了以下组合与 **VictoriaLogs** 对比：Jaeger + **ClickHouse**、Jaeger + **Elasticsearch**、Grafana Tempo + **S3**。

VictoriaLogs、ClickHouse、Elasticsearch 与 Tempo 都被分配 **4 CPU 与 8 GiB 内存**，其他组件按需给足资源，确保不成为瓶颈。所有组件都使用均衡型持久磁盘（由 SSD 支撑）。

整体 benchmark 架构非常简单：

（原文配图：benchmark 架构。）

为了比较不同方案的硬件资源需求，我们把写入速率设为 **10,000 spans/s**。性能结果见监控 dashboard：

（原文配图：benchmark 结果总览。）

为什么没有 Jaeger + Elasticsearch 的 benchmark 结果？为什么用 10,000 spans/s？

基于 Elasticsearch 的方案在写入速率约 5,000 spans/s 时就开始崩溃，默认配置下无法在更高负载下保持稳定。所以它被排除在最终对比之外。

我们在不同负载下做了多轮 benchmark，确保所有竞品都能平稳运行。如果你对这些更极端的 benchmark 场景感兴趣，欢迎在下方评论或加入我们的 [Slack 频道](https://slack.victoriametrics.com/)讨论。

在 CPU 使用方面，结果是：**VictoriaLogs（0.50 vCPU）< ClickHouse（0.69 vCPU）< Tempo（1.35 vCPU）**。同时 ClickHouse 与 Tempo 的 CPU 使用更**剧烈波动**。

只比较 VictoriaLogs 与 ClickHouse 时，负载升到 17,000 spans/s 后 ClickHouse 的 CPU 尖刺问题变得更明显。

（原文配图：结果 #1 CPU。）

在内存使用方面，**ClickHouse（14%，1.12 GiB）≈ VictoriaLogs（14.4%，1.15 GiB）< Tempo（53.3%，4.26 GiB）**。VictoriaLogs 与 ClickHouse 的内存占用都保持稳定。相比之下，Tempo 用了超过 4 倍的内存，且波动明显，最终出现 **out-of-memory** 问题。

（原文配图：结果 #2 内存。）

在相同时间范围内的数据大小方面，**VictoriaLogs（3.27 GiB）< ClickHouse（5.86 GiB）**。**Tempo 使用对象存储**，按云厂商的指标其数据量约为 4.4 GiB，但采集间隔是 15 分钟，精度不够。为提高精度，我们用**本地磁盘存储的 Tempo** 重跑了一遍 benchmark：

（原文配图：结果 #3 磁盘空间。）

虽然 Tempo 的对象存储有成本优势，但它的压缩效率落后于 VictoriaLogs 与 ClickHouse。另外，VictoriaLogs 未来会支持对象存储，这会进一步扩大优势。

Questions

你注意到各方案之间输入/输出流量的差异了吗？是什么造成了这些差异？这里有几条提示：

1. Jaeger 连接 ClickHouse 时用了什么[配置](https://github.com/jaegertracing/jaeger-clickhouse/blob/a31f41ba2e17358ac6dd8c5154480760d4ada0b7/storage/store.go#L142)？
2. Jaeger/Tempo 向 ClickHouse/S3 发送写请求后，返回了什么[响应](https://docs.aws.amazon.com/AmazonS3/latest/API/API_CreateMultipartUpload.html)？

下面是相同负载下各方案资源对比的汇总，以 VictoriaLogs 为基准：

（原文配图：benchmark 汇总。）

## 5. 数据可视化

业界流行的 OpenTelemetry 标准只定义了用于数据传输的 OTLP 协议，但**对于 trace 数据的查询与可视化并没有明确标准**。结果就是 Jaeger、Tempo 等项目各自实现了自己的查询 API。

目前 VictoriaLogs 没有内置的 trace 可视化方案。但为验证 VictoriaLogs 的查询语言 [**LogsQL**](https://docs.victoriametrics.com/victorialogs/logsql/) 能否覆盖 trace 展示所需的全部场景，我们尝试在 VictoriaLogs 上实现了 Jaeger 的 API。

为什么是 Jaeger 的 API？

我们在概念验证中选择实现 Jaeger HTTP API，有两个原因：

1. 广泛采用：Jaeger 是各行业广泛使用的追踪方案。
2. Grafana 兼容性：Grafana 内置支持 Jaeger 作为数据源。通过实现 Jaeger 的 API，用户可以直接在 Grafana 中可视化存在 VictoriaLogs 里的 trace 数据。

数据可视化本质上是第 3 节的逆过程，并不复杂。

在实现过程中，我们发现时间范围过滤对查询性能影响最大。例如，查询某个特定 `trace_id` 的数据（如 `c3b94b884c236e1e7ae39e7ca3589d18`）时，由于 VictoriaLogs 没有 `trace_id` 索引，无法确定这个 `trace_id` 关联的时间范围或 span 数量。因此它必须扫描所有匹配搜索条件的数据块，其中大部分是无关的。把时间范围收窄到特定窗口（如 10 或 30 分钟）能显著加快查询。

因此，用 VictoriaLogs 作为 trace 存储时，最好配置特定的 lookbehind 窗口。例如设置 `metadata_lookbehind=3d`，确保只检索过去 3 天的 service name。

（原文配图：在 lookbehind 窗口内列出 service name。）

另一个优化示例：设置 `trace_id_lookbehind_step=7d` 后，每次按 `trace_id` 查 trace span 都以 7 天为步长搜索。一旦在某个区间内找到相关数据，搜索就停止，不再继续下一个区间。

实现 Jaeger API 之后，VictoriaLogs 已可配合 [Jaeger UI](https://www.jaegertracing.io/docs/1.12/frontend-ui/) 与 Grafana 进行查询。其响应延迟明显短于 Elasticsearch，证明 VictoriaLogs 很适合需要 trace 可视化的场景。

（原文配图：用 VictoriaLogs 作为 Grafana Jaeger 数据源。）

你喜欢这个 Grafana Jaeger 数据源的 UI 吗？个人而言，我觉得它比原生 Jaeger UI 更友好！

## 6. 结论

我们希望通过这篇文章回答以下问题：

1. 哪种数据库最适合存储 trace span，为什么 VictoriaLogs 是个可靠选择？
2. trace 数据在 VictoriaLogs 中如何存储？
3. VictoriaLogs 的性能足以支撑分布式追踪吗，与其他方案相比如何？
4. trace 数据如何可视化？
5. 我们还需要 VictoriaTraces 吗？

我们认为前四个问题已在前面的章节中得到解答。

至于最后一个——我们还需要 VictoriaTraces 吗？——我们还没有作为独立方案开始开发。等 VictoriaTraces 发布时，它无疑会与 VictoriaLogs 共享大量代码。在 VictoriaLogs 之上运行 VictoriaTraces 听起来也是一个有前景的方向。而且与 VictoriaMetrics 不同，VictoriaLogs 的对象存储支持已在路线图上，我们相信基于 VictoriaLogs 的 VictoriaTraces 会从中受益。

鉴于分布式追踪生态中许多工具缺乏健壮的实现，开发采样相关工具（也许类似 vtagent）也可能有价值。

目前我们正积极就该功能征求用户反馈。我们的首要目标是给用户提供一个高性能、低成本、架构简单且可扩展的方案。其他都在其次。

关于性能

在当前 benchmark 中，VictoriaLogs 可支撑 30,000 spans/s 的写入速率，平均 CPU 使用 1.2 核（峰值 2.6 核）。由于我们还没有开始 profiling 或优化，我们预期正式发布时性能会更好。

（原文配图：30k spans/s 时的资源使用。）

如果你等不及想试试这个「玩具」，可以看[这个 demo](https://github.com/jiekun/opentelemetry-demo)。

如果你认为这个功能可以替代你现有的 trace 存储、想立刻测试；或者出于任何原因它并不适用，**都请通过评论、[GitHub issue](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/8148) 或我们的 [Slack 频道](https://slack.victoriametrics.com/)分享你的想法**。VictoriaMetrics 团队重视你的反馈！

## 7. 后记

几个月前，我试过把 VictoriaLogs 实现为 Jaeger 的 gRPC remote storage。由于种种因素，资源开销相当糟糕（是 ClickHouse 的 10 倍）。当时我的结论是：VictoriaLogs 虽然能存能查 trace span，但没有竞争力，我打算放弃这条路。

（原文配图：糟糕的资源开销。）

但后来 [@hagen1778](https://github.com/hagen1778) 鼓励我不要那么早放弃，并给了许多有见地的建议。我也和 [@valyala](https://github.com/valyala) 做过类似讨论，并从 [@AndrewChubatiuk](https://github.com/AndrewChubatiuk) 及其他同事的代码里找到了有用的技巧。感谢这些经验丰富的工程师，这个项目才走上了更有希望的方向。

下图示意用 VictoriaLogs 存 trace span 的数据组织与查询路径：

```
          Jaeger / OTLP 写入
                  │
                  ▼
  ┌──────────────────────────────────────────────┐
  │  摊平（flatten）成 field                       │
  │                                              │
  │  ┌──────────── stream fields ────────────┐   │
  │  │ service.name │ operation name │ env   │   │
  │  │ （低基数，充当索引 → 缩小扫描范围）    │   │
  │  └───────────────────────────────────────┘   │
  │  ┌──────────── 普通 field ───────────────┐   │
  │  │ trace_id │ span_id │ parent_id │ ...  │   │
  │  │ duration │ status_code │ attributes   │   │
  │  └───────────────────────────────────────┘   │
  │  + 时间戳 field                               │
  └───────────────────┬──────────────────────────┘
                      ▼
        ┌──────────────────────────────┐
        │  LSM-Tree + 列式压缩          │
        │  按天/月分区，每 partition    │
        │  只留有索引的 stream field    │
        └──────────────┬───────────────┘
                       ▼
  ┌──────────────────────────────────────────────┐
  │ 查询：Jaeger HTTP API → LogsQL                │
  │ · trace_id 无索引 ⇒ 必须靠时间范围收窄        │
  │ · metadata_lookbehind=3d   列 service 快      │
  │ · trace_id_lookbehind_step=7d 按 7 天步进     │
  └──────────────────────────────────────────────┘
                       ▼
            Grafana（Jaeger 数据源）/ Jaeger UI
```

要点：trace span 被压成「窄表」——低基数字段进索引，高基数字段（`trace_id`）只作为普通列存储，因此按 `trace_id` 查必须依赖时间窗口来限制扫描量。

> 💡 **译注**：LSM-Tree（Log-Structured Merge Tree）与 B+Tree 的关键差别在于写入路径：LSM-Tree 先把写入追加到内存表并顺序落成不可变文件（类似 VictoriaMetrics 的 part），后台再合并，因此写入吞吐高、随机写少，代价是读放大与空间放大需要靠 compaction 与布隆过滤器抑制。列式存储则把同一字段的值连续存放，同类型、同分布的数据压缩率远高于行式。二者的组合（LSM-Tree 列存）正是 ClickHouse MergeTree、VictoriaLogs、VictoriaMetrics 的共同基础。

- [performance](https://victoriametrics.com/blog/tags/performance/)
- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [benchmark](https://victoriametrics.com/blog/tags/benchmark/)
- [opentelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [distributed tracing](https://victoriametrics.com/blog/tags/distributed-tracing/)
- [otlp](https://victoriametrics.com/blog/tags/otlp/)

---

## 总结

**关键结论**

- 2. 后来我加入 Futu（虽然只待了 3 个月），和可观测性团队有过简短交流
- 它在 Jaeger v1 中作为插件存在，到 Jaeger v2 时社区已引入原生支持——这证明了基于 LSM-Tree 的列式存储确实很适合 trace span 数据
- 在内存使用方面，ClickHouse（14%，1.12 GiB）≈ VictoriaLogs（14.4%，1.15 GiB）< Tempo（53.3%，4.26 GiB）

**行文脉络**

- 1. 哪种数据库最适合存 trace span？
- 2. 重新造轮子？
- 3. VictoriaLogs 的数据模型与 trace span
- 4. 数据写入性能
- 5. 数据可视化
- 6. 结论
- 7. 后记

*（本段由正文结构与核心要点自动整理。）*
