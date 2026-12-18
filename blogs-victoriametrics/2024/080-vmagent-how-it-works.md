# vmagent 如何通过聚合、去重等手段快速采集与发送指标

> 原文标题：How vmagent Collects and Ships Metrics Fast with Aggregation, Deduplication, and More
> 原文链接：https://victoriametrics.com/blog/vmagent-how-it-works/
> 发布日期：2024-11-15

---


## 核心要点

- 默认情况下，允许的并发写入数是可用 CPU 核数的 2 倍（-maxConcurrentInserts）
- 如果你没有设置全局或 per-target 的抓取周期，默认为 1 分钟
- 抓取超时同理，默认 10 秒
- 默认是可用 CPU 核数的 2 倍
- 你可以通过 -memory.allowedPercent（默认 60%）或更精确的 -memory.allowedBytes 调整这个限制

## 导读

本文是我们持续更新的 VictoriaMetrics 系列的一部分，用来拆解系统各组件的工作原理：（全文分 9 个小节展开。）

---

1. VictoriaMetrics Agent（**vmagent**）如何工作（我们在这里）
2. [**vmstorage** 如何处理数据写入](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)
3. [**vmstorage** 如何处理数据：保留、合并、去重……](https://victoriametrics.com/blog/vmstorage-retention-merging-deduplication/)
4. [当指标遇到 **vminsert**：一个数据投递故事](https://victoriametrics.com/blog/vminsert-how-it-works/)
5. [**vmstorage** 的 IndexDB 如何工作](https://victoriametrics.com/blog/vmstorage-how-indexdb-works/)
6. [**vmstorage** 如何处理来自 vmselect 的查询请求](https://victoriametrics.com/blog/vmstorage-how-it-handles-query-requests/)
7. [深入 **vmselect**：VictoriaMetrics 的查询处理引擎](https://victoriametrics.com/blog/vmselect-how-it-works/)

## 什么是 vmagent？

VictoriaMetrics agent，简称 vmagent，是一个轻量工具，用于从多种不同来源采集指标。

把这些指标拉进来之后，vmagent 允许你「设计」它们（通过「relabeling」）或对它们做过滤与精简（比如降低 cardinality、stream aggregation、deduplication 之类），然后再发送到你希望存储的地方。

这些技术我们会在后文逐一展开。

vmagent 可以把处理过的指标发送到 VictoriaMetrics 这样的存储系统，实际上任何支持 Prometheus remote write 协议的地方都行。它还支持 VictoriaMetrics 自有的 remote write 协议，那是一种处理高吞吐数据写入更高效的方式。

上面还有一点：vmagent 会采集自身的一系列性能指标。这些指标以 Prometheus 兼容格式呈现，你可以在 `http://<vmagent-host>:8429/metrics` 查看。

本文我们将深入 vmagent 的内部工作机制。

如果你已经在用它，那么你设置过的 flag、它暴露的指标、你看到的日志消息以及你读过的文档，应该都会开始对得上号。

注意：有几点需要记住

- 我们提到的 flag 都以短横线（`-`）开头，例如 `-remoteWrite.url`。
- 我们引用的数字是默认值（对大多数部署来说够用），但你可以通过 flag 修改。
- 如果你使用 Helm chart，某些默认值可能因 chart 的配置调整而不同。
- 内部实现细节不应被依赖；它们随时可能改变。

如果你有想让我们覆盖的主题，可以在 [X (@func25)](https://twitter.com/func25) 上私信我，或在 [VictoriaMetrics 的 Slack](https://slack.victoriametrics.com/) 上联系我们。我们一直在找选题，并会优先处理**呼声最高**的那些。感谢你的建议！

## 第 1 步：通过 API 或抓取接收数据

### 1. HTTP API

当你用 HTTP API 向 vmagent 发送数据时，实际上可以给数据点附加额外的标签。

这很简单——你可以把它们作为查询参数加上（`?extra_label=foo=bar&extra_label=baz=aaa`），或者直接使用 Pushgateway 风格的 URL 形式（`metrics/job/my_app/instance/host123`）。

#### 并发限制器

vmagent 是这样处理数据的：它用一个并发限制器来读取数据。默认情况下，允许的并发写入数是可用 CPU 核数的 2 倍（`-maxConcurrentInserts`）。如果你面对的是慢网络，把这个数字调高可能有助于数据传输速度，但要记住它也会消耗更多资源。

如果一个请求被阻塞超过 1 分钟（`-insert.maxQueueDuration`），vmagent 会返回 503 错误。

*「为什么 vmagent 需要限制并发写入数？」*

看起来并发请求越多吞吐越高，但事实并非如此。

每个数据块都会为原始数据和解析结果各占用一份内存。如果对执行解析的 goroutine 数量不设限，那么每个客户端连接都会起一个 goroutine，各自创建这些吃内存的缓冲区。

每个负责解析的 goroutine 需要最多 32MB 的数据缓冲区，再加上用于存放解析后样本的空间（是前者的 2–4 倍）。按这个量级，内存需求会飙升到 100GB 以上。

这对多数部署来说都是不可承受的。

我们把活跃的解析器数量限制为可用 CPU 核数。这样，任意时刻只有与 CPU 核数相同数量的 goroutine 在解析数据，其余连接排队等待。

*「那为什么还要有个 flag 来控制它？直接用默认值不是更好？」*

默认值对大多数场景都合适，但如果你面对的是慢网络，把这个数字调大更好。

当客户端网络较慢时，数据不是一次性到达的。

它是一点点滴进来的。由于并发限制器已经生效，vmagent 只能干等，于是一部分并发槽位就被占住了。

现在，我们准备好读取请求了，但请求体大小有硬限制（`-maxInsertRequestSize`），最大 32 MB。

提示：有用的指标

- 到达 vmagent 的请求数：`vmagent_http_requests_total`。
- 到达 vmagent 且已被读取的请求数（无论成功与否）：`vm_protoparser_read_calls_total`。
- 读取失败的请求数，无论是超过大小限制还是其他原因：`vm_protoparser_read_errors_total`。
- 因任意原因失败的请求数：`vm_protoparser_max_request_size_exceeded_total`。

#### 解压

数据读入后，vmagent 会根据请求头中指定的压缩类型解压。

snappy 与 zstd 解压仅用于 Prometheus remote write 协议中 Protobuf 编码的数据：

- Google 的 Snappy：与 Prometheus 兼容，用于 remote write 协议中以 Protobuf 编码的数据。
- Facebook 的 Zstandard（或 zstd）：用法与 Snappy 相同，是不错的替代选择。
- Gzip：对于其他协议（InfluxDB、OpenTelemetry 等）的数据，我们支持 gzip 压缩，甚至完全不压缩也可以。

VictoriaMetrics 的 remote write 协议与 Prometheus 的很相似，但它使用 zstd 压缩，可减少 2 到 4 倍网络流量，代价是 CPU 占用增加约 10%。

这个权衡的更多细节见 [用 VictoriaMetrics remote write 协议节省网络成本 - Aliaksandr Valialkin](https://victoriametrics.com/blog/victoriametrics-remote-write/)。

如果 vmagent 是把数据推送到 VictoriaMetrics 存储，默认会用 zstd 压缩。但如果 vmagent 与存储之间存在[不匹配或通信问题](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/5301#issuecomment-1815871992)，它会回退到 snappy。

其他协议要么不支持压缩，要么提供可选的 gzip 压缩。举例来说，DataDog 协议同时支持 gzip 与 deflate，而多数其他协议（InfluxDB、NewRelic 等）只支持 gzip。

数据解压完成后，「metric name」会被转换成一个标签。

严格来说，底层并不存在真正的「metric name」，它只是一个名为 `__name__` 的特殊标签。之后，数据就准备好进入下一个处理阶段了。

提示：有用的指标

- 写入的总行数（counter）：`vmagent_rows_inserted_total{type="promremotewrite"}`。
- 按租户统计的写入行数（若启用了多租户模式）：`vmagent_tenant_inserted_rows_total`。
- 按请求统计的写入行数（histogram）：`vmagent_rows_per_insert`。

这些指标能让你对此刻 vmagent 处理了多少数据有个不错的快照。

### 2. 抓取

除了通过 HTTP API 直接推送，vmagent 也可以按固定周期从 target 抓取指标。

这些「固定周期」要么在 `global` 字段里设置，要么在抓取配置文件里为特定 target 单独设置。

```
config:
  global:
    scrape_interval: 10s
  scrape_configs:
    - job_name: "kubernetes-service-endpoints-slow"
      scrape_interval: 5m
      scrape_timeout: 30s
      ...
```

如果你没有设置全局或 per-target 的抓取周期，默认为 1 分钟。抓取超时同理，默认 10 秒。当抓取周期短于超时时，以超时为准。

此时 vmagent 会向 target 发出请求抓取指标，并注意那个超时。

当响应体过大时，vmagent 会丢弃超过 16 MB 的部分（`-promscrape.maxScrapeSize`）。你可以在全局或单个 target 维度调整这个限制。

提示：有用的指标

- 目前发出了多少次抓取请求：`vm_promscrape_scrape_requests_total`
- 有多少次抓取成功：`vm_promscrape_scrapes_total{status_code="200"}`
- 是否有抓取响应超过大小限制：`vm_promscrape_max_scrape_size_exceeded_errors_total`
- 抓取超时发生了多少次：`vm_promscrape_scrapes_timed_out_total`
- 每次抓取耗时多少：`vm_promscrape_scrape_duration_seconds`
- 抓取响应有多大：`vm_promscrape_scrape_response_size_bytes`
- 有多少次抓取失败：`vm_promscrape_scrapes_failed_total`

一旦 vmagent 把完整响应体载入内存，它有两种处理方式：stream 模式（逐块处理数据）与 one-shot 模式（一次性处理整个抓取响应）。

#### Stream 模式与 One-shot 模式

stream 模式与 one-shot 模式各有优劣。

对于较小的抓取响应，one-shot 模式往往更高效，因为它在建立上下文方面的开销较小。相反，对于较大的响应，stream 模式更省资源，因为它以 64 KB 为块顺序（而非并发）处理数据，而不是一次性全上。

你可以用全局 flag（`-promscrape.streamParse`）或在每个抓取配置里用 `scrape_config[].stream_parse` 字段显式启用 stream 模式，像这样：

```
scrape_configs:
- job_name: 'big-federate'
  stream_parse: true # <--
  ...
```

即便你不手动启用 stream 模式，当响应大小超过 1 MB（`-promscrape.minResponseSizeForStreamParse`）时，vmagent 也会自动切过去作为优化。不过，这只在你没有设置样本数或唯一时间序列数限制时才会发生。

限制在这里登场：处理完所有 relabeling 规则后，vmagent 可以限制：

- 可以抓取多少个样本（`scrape_configs[].sample_limit:`）
- 单个抓取 target 可以返回多少个唯一 timeseries（`-promscrape.seriesLimitPerTarget`）

一旦你设置了上述任一限制，vmagent 就会禁用 stream 优化以避免混乱，因为两者丢弃数据的方式不同。

抓取过程进行中时，vmagent 会自动生成一些以 `scrape_*` 为前缀的有用指标。但这些指标不会出现在 vmagent 自身的 `/metrics` 页面上。

相反，它们会被**直接推送到远程目标**，也就是抓取数据要发往的地方。

- relabeling 之前获得的样本总数：`scrape_samples_scraped`。
- metric relabeling 之后剩余的样本数：`scrape_samples_post_metric_relabeling`。
- 本次抓取中新发现的时间序列：`scrape_series_added`。

关于自动生成的标签与 timeseries 的更多细节，可以查阅[自动生成的标签与时间序列](https://prometheus.io/docs/concepts/jobs_instances/#automatically-generated-labels-and-time-series)。

此时，抓取器还有一个好用的特性：它通过 `metric_relabel_configs` 字段支持 relabeling。

快速示例：

```
scrape_configs:
- job_name: test
  static_configs:
  - targets: [host123]
  metric_relabel_configs:
  - if: '{job=~"my-app-.*",env!="dev"}'
    target_label: foo
    replacement: bar
```

基本上，这条规则的作用是：对于匹配 `{job=~"my-app-.*",env!="dev"}` 的任何指标——即 `job` 名以 `my-app-` 开头且 `env` 不是 dev 的——把 `foo` 标签改成 `bar`。

如果你想看更多示例或其他用法，我强烈推荐看看 [VictoriaMetrics 的 relabeling 手册](https://docs.victoriametrics.com/relabeling/)。里面有不少好技巧。

## 第 2 步：全局 relabeling 与降低 cardinality

现在我们已经把原始数据处理成时间序列了，不论它是通过推送还是抓取进来的，从这里开始流程都殊途同归。

首先，vmagent 确认远程存储已准备好接收数据。

为此，你必须至少配置一个远程存储（`-remoteWrite.url`），这是 vmagent 正常工作的必要条件。

如果某个存储系统挂了——也许它过载了或正在故障——默认情况下我们会保护你，因为持久化队列默认启用。这意味着数据会被写到本地存储，避免该存储对应的数据丢失。

如果你出于某种原因禁用了持久化队列，那就是另一回事了：该存储对应的数据会被直接丢弃。

所以，除非你很有把握，否则最好让队列保持启用。

为了在内存与性能上保持高效，我们把数据切成 block。每个 block 有两个上限：10,000 个样本（`-remoteWrite.maxRowsPerBlock`）或 100,000 个标签（基本上就是样本数的 10 倍）。

一个 block 的时间序列数据准备好后，全局写入速率限制器开始介入。它控制 vmagent 每秒可以写入多少样本（`-maxIngestionRate`）。

默认没有限制，但如果你设置了限制并且触达了，goroutine 会被阻塞，直到能处理更多数据。你可以通过 `vmagent_max_ingestion_rate_limit_reached_total` 指标观察这种情况发生的频率。

如果你非常在意性能，并且想保护远程存储不被高 cardinality 压垮，vmagent 在这一阶段还支持 **cardinality reduction**。

*「等一下，什么是高 cardinality？」*

简单说，每条时间序列由指标名与其标签（那些键值对）的组合来定义。

所以 `temperature{country="US"}` 与 `temperature{country="UK"}` 会被视为两条独立的时间序列。高 cardinality 就是指你在跟踪大量不同的时间序列。

这通常发生在你有 `user_id`、`ip` 之类有许多可能取值的标签时。

如果你有一百万用户，每人都有唯一 ID，那么仅仅因为 user_id 取值不同，你就会得到一百万条唯一时间序列。

为避免这种情况，我们用两个 flag 控制某段时间内唯一时间序列的最大数量：`-remoteWrite.maxHourlySeries` 与 `-remoteWrite.maxDailySeries`。默认是不限制（0），但设置一个限制有助于更好地管理性能。

任何超过限制的新时间序列会被丢弃，而已经见过的那些会照常转发。

现在，让我们把数据推进到下一步。

## 第 3 步：全局去重与流式聚合

vmagent 也能处理去重，也就是把时间序列里多余的、不必要的数据点去掉。

这里的目标是**在特定时间窗口内只保留最重要的数据点**，窗口长度由 `-streamAggr.dedupInterval` flag 决定。举例来说，假设你把全局去重间隔设为 30 秒，vmagent 会这样处理：

- 在这 30 秒窗口内，vmagent 只保留最新的样本，也就是时间戳最大的那个。
- 如果有两个样本时间戳相同，它会保留值更大的那个。

接下来是流式聚合，它其实就是一种在指标被发往存储（无论远程还是本地）之前，实时压缩或汇总流入指标的方式。

假设你以很高的频率采集数据，比如每秒一次。

把每个数据点都存下来会占用大量空间并拖慢查询。但你可能也不想因为去重而丢掉有价值的指标——这就是流式聚合的用武之地。它让你把数据「汇总」到更长的周期——比如 5 分钟：

```
- match: '{__name__=~".+_total"}'
  interval: 5m
  outputs: [total]
```

在这个例子里，任何以 `_total` 结尾的指标都会被存为每 5 分钟一个数据点。

所以如果原始指标是 `some_metric_total`，聚合后的版本会类似 `some_metric_total:5m_total`。总体上数据点变少了，但你没有损失重要信息。

一旦流式聚合开启，vmagent 会把数据发给一个聚合器，聚合器有自己的内存缓存。这份缓存最终会在后台刷到远程存储。它不在主流程里，但需要时会按批发送。

默认情况下，聚合器只「拿走并丢弃」匹配了流式聚合规则的输入时间序列——基本上就是那些为聚合结果做出了贡献、从正常流程中移除的序列。

你可以用两个 flag 调整这一行为，不过二者的区别有点微妙：

- `-streamAggr.keepInput`（默认：false）：是否同时保留匹配与未匹配的输入时间序列。设为 true 则两者都保留。设为 false 则由下面这个 flag 决定。
- `-streamAggr.dropInput`（默认：false）：是丢弃所有输入时间序列，还是只丢弃匹配的那些。设为 true 则丢弃所有输入。设为 false 则只丢弃匹配的输入时间序列。

有件事要记住：全局去重同样作用于流式聚合。由于去重先发生，数据会在去重间隔内被过滤，然后剩余数据才刷给聚合器。

之后聚合器把数据刷到远程存储，照常在后台进行。

「如果去重间隔比流式聚合间隔还长会怎样？」

好问题！要正确同时使用去重与流式聚合，你需要满足两个条件：

1. 流式聚合间隔必须长于去重间隔。
2. 它还必须是去重间隔的整数倍。

如果你想更精细，还可以按流（per-stream）设置去重，也就是每条流式聚合规则都能有自己的去重设置：

```
- match: '{__name__=~".+_total"}'
  interval: 1m
  outputs: [total]
  dedup_interval: 30s
```

在这个例子里，数据每分钟聚合一次，但在每个 30 秒去重窗口内，只保留最新（或值最大）的样本。

所以你依然在削减噪音，但保住了关键数据。

## 第 4 步：分片与复制

到这里，我们仍在处理一个个时间序列数据 block（10,000 个样本或 100,000 个标签）。任何没有匹配流式聚合、也没有被去重器留下的时间序列，现在都会进入下一阶段。

这里有两种主要策略：复制（replication）与分片（sharding），你甚至可以把它们混用（如果适合你的部署）。

- **复制（Replication）**：如果你配置了多个远程存储（`-remoteWrite.url`），vmagent 会把全部时间序列数据发送（复制）到每个存储系统。
- **分片（Sharding）**：如果你设置了分片 flag（`-remoteWrite.shardByURL`），它就不会把相同数据发给每个存储系统，而是把数据拆分开、均匀分布到它们之间。

复制很简单，所以我们重点讲分片以及两者如何协作。

对于分片，vmagent 取出每条时间序列的标签，把它们拼起来，跑一个哈希函数（xxHash，快且非加密）。得到的 64 位哈希决定这条时间序列属于哪个分片。

每个分片随后被发往不同的远程存储系统。

你其实可以控制分片使用哪些标签，通过指定要包含的（`-remoteWrite.shardByURL.labels`）与要忽略的（`-remoteWrite.shardByURL.ignoreLabels`）。

为了提升数据可用性，你还可以启用分片复制（`-remoteWrite.shardByURLReplicas`）。这意味着如果某个存储系统挂了或收不到数据（可能是网络问题或硬件故障），数据在另一个分片里仍然存在，不会丢失。

默认情况下，分片只产生一个副本（也就是没有复制），但你可以按需要的冗余度调整。

## 第 5 步：按远程存储微调、样本值取整

此时每条时间序列都已经确定了目的地，无论是分片还是复制，但我们还没准备好把数据发给远程存储。

每次向某个远程存储推送都有自己的管理器，叫作「remote write context」（`remoteWriteCtx`）。这个上下文负责我们前面讲过的所有事情，但现在是针对每个远程存储的。它把流式聚合、去重等的应用方式「个性化」（或者说「存储化」）了。

我们快速过一遍：

- 第一，再次应用 relabeling，但这次是针对每个远程存储 URL（`-remoteWrite.urlRelabelConfig`）。
- 第二，应用去重（`-remoteWrite.streamAggr.dedupInterval`）。
- 然后，应用流式聚合（`-remoteWrite.streamAggr.config`）。提醒一下，除非你很清楚自己在做什么，我们不建议把全局流式聚合与按远程存储的流式聚合混用。

最后，我们把全局标签（`-remoteWrite.label`）加到所有时间序列数据上。无论远程存储层面做了什么 relabeling，这些标签都会被应用。

现在标签修改完了，但我们还需要调整样本值。

vmagent 可以用两种方式对时间序列的样本值取整：取到指定的有效数字，或取到指定的小数位数。

1. **有效数字**（`-remoteWrite.significantFigures`）：关注这个数字有多大意义、多精确。举例来说，12345.6789 取 2 位有效数字变成 12000（只保留 1 和 2，其余丢掉）。如果你把有效数字设为小于等于 0，或大于 18，则不取整。
2. **小数位数**（`-remoteWrite.roundDigits`）：控制小数点后保留几位。还是同一个例子，12345.6789 保留 2 位小数变成 12345.68。如果小数位数设为小于等于 0，或大于 100，vmagent 不会取整。

默认情况下，vmagent 完全不做取整（有效数字为 0，小数位数为 100）。

*「这有什么用？」*

除了让数据更易读，这些更简洁的样本值还能帮助 VictoriaMetrics 更有效地压缩数据，从而节省存储。

## 第 6 步：Flush——快速队列

现在我们已经有了：

- 一个标签已修正的时间序列数据 block，
- 取整后的样本值，
- 正确的目的地设置。

是时候把这些样本刷进内存队列了，也就是所谓的「fast queue」。

**fast queue** 是一个混合系统，由内存队列与基于文件（持久化）的磁盘队列共同组成。这个设计帮我们应对远程存储跟不上写入速率时快速堆积的样本。

前面我们在流程中曾用 snappy 或 zstd（或不用）解压过时间序列数据。现在需要在发往 fast queue 之前再次压缩。

如果压缩后这个数据 block 仍大于 8 MB（`-remoteWrite.maxBlockSize`），vmagent 会把它对半切开，并递归继续切，直到满足 8 MB 限制。

*「如果单个样本本身就超过最大 block 大小呢？没法再切了啊！」*

说得好。在样本超过最大 block 大小的边缘情况下，你会看到一条警告日志：*"dropping a sample for metric with too long labels exceeding -remoteWrite.maxBlockSize=%d bytes"*。这发生在最大大小对某些指标设得太低的时候。

如果你把最大 block 大小设得太高，vmagent 也有保护机制。

压缩后的 block 大小被限制在 32 MB，这个限制是硬编码的，所以你不必担心膨胀的 block 压垮系统。

### 内存队列

好，我们可以继续了！我们仔细看看 fast queue 是怎么工作的。

内存队列其实就是 Go 里一个简单的带缓冲 channel，充当 FIFO（先进先出）队列。但谁从这个 channel 读呢？

vmagent 启动时会拉起一定数量的 worker（也就是 goroutine）。默认是可用 CPU 核数的 2 倍。如果你数据量很大、需要更多算力，可以用 `-remoteWrite.queues` flag 增加 worker 数量。

这些 worker 有 5 秒时间去从内存队列读数据。

如果它们没能及时把数据取走，那些样本就会被刷到基于文件的队列（磁盘存储）。

*「内存队列有上限吗？」*

有的。内存中能存多少数据 block 是有上限的。

如果我们太快触达上限（在这 5 秒窗口内），多余的数据就会被刷到磁盘。你可以通过 `-memory.allowedPercent`（默认 60%）或更精确的 `-memory.allowedBytes` 调整这个限制。如果你设置了 allowed bytes，它会覆盖百分比设置。

默认设置一般就够用，除非你清楚自己在做什么，否则不要动它。

最大内存是这么算的：

```
maxInmemoryBlocks := allowed memory / number of remote storage / maxRowsPerBlock / 100

// clamp(value, min, max)
clamp(maxInmemoryBlocks, 2, queue * 100)
```

记住，我们默认每 block 10,000 个样本（行）（`-remoteWrite.maxRowsPerBlock`）。同时我们保证内存里至少有 2 个 block，且每个队列不超过 100 个 block。

总结一下，数据什么时候会从内存刷到磁盘？

1. **Worker 超时**：如果 5 秒过去了，某个 worker 还没从内存队列读走数据，数据就被刷到磁盘。
2. **磁盘队列积压**：如果磁盘队列里还有数据在等着刷到远程存储，任何新 block 都会直接推入磁盘。
3. **触达内存限制**：如果内存队列触达上限，新 block 立即推入磁盘。

这样一来，即便远程存储侧变慢，你的数据依然安全，不会丢失。

### 基于文件的队列

数据刷到磁盘时，会存放在 `-remoteWrite.tmpDataPath` 指定的目录（默认：/vmagent-remotewrite-data）。如果你不需要把数据持久化到磁盘，可以用 `-remoteWrite.disableOnDiskQueue` 关掉这个特性。

和内存队列一样，基于文件的队列也有上限。

系统只会把固定量的数据存在磁盘上，由 `-remoteWrite.maxDiskUsagePerURL` 控制（默认：0 - 不限制）。如果触达该限制，vmagent 会通过**删除最旧的未处理 block** 来腾出空间，确保新数据不会溢出。

随着旧 block 被丢弃，vmagent 会更新内部计数并记录丢弃了多少数据。

提示：有用的指标

- block 丢弃：`vm_persistentqueue_blocks_dropped_total`。
- 字节丢弃：`vm_persistentqueue_bytes_dropped_total`。

数据写入磁盘时会存进 **chunk 文件**。每个 chunk 文件上限约为 512 MB，达到上限后 vmagent 会为下一批 block 创建新的 chunk 文件。随着数据不断写入，时间一长可能会产生多个 chunk 文件。

chunk 文件里的每个数据 block 分两部分：

- **Header**：一个 8 字节的小头部，告诉系统这个 block 有多大，帮助 vmagent 之后取回 block 时知道要读多少数据。
- **Payload**：真正的那个时间序列数据 block，写在 header 之后。

*「为什么每个 chunk 文件要限制在 512 MB？」*

好问题！512 MB 这个限制是硬编码的，来源如下逻辑：

```
const MaxBlockSize = 32 * 1024 * 1024 // 32 MB
const DefaultChunkFileSize = (MaxBlockSize + 8) * 16 // over 512 MB
```

最大 block 大小预期最多 32 MB（压缩后），再加 8 字节 header。由于每个 chunk 文件最多容纳 16 个 block，加起来就略超 512 MB。

这些 chunk 文件存放在 `/vmagent-remotewrite-data/persistent-queue/<url_id>_<url_hash>/<byte_offset>` 目录下。如果你用的是 Helm chart，默认根路径（`-remoteWrite.tmpDataPath`）可能不同，比如 `/tmpData`。

```
/tmpData/persistent-queue
│
└── 1_B075D19130BC92D7
    ├── 0000000000000000  # 512 MB chunk file
    ├── 0000000002000000  # 512 MB chunk file
    ├── 0000000004000000  # 512 MB chunk file
    ├── 0000000006000000  # 512 MB chunk file
    ├── flock.lock
    └── metainfo.json
```

另外，写文件时每次都直接把一小块数据写盘其实并不高效。

因此 vmagent 使用带缓冲的写入，可以把它想成内存里的一个「暂存区」，小块数据先攒起来，直到缓冲区满了或适合一次性写盘时才落盘。

这减少了磁盘写入次数并提升速度。当然，如果某个数据块大到装不进缓冲区，vmagent 会跳过缓冲区直接写盘。

*「那缓冲区多大？」*

缓冲区大小取决于你的内存设置（`-memory.allowedPercent`，默认 60%，或 `-memory.allowedBytes`）。计算方式如下：

```
// clamp(x, min, max)
bufferSize := clamp(allowed memory / 8 KB, 4 KB, 512 KB)
```

举例来说，如果你的允许内存是 2 GB，缓冲区大小就是 250 KB，正好落在 4 KB 到 512 KB 的范围内。

数据刷到磁盘后，vmagent 还会写一个小的元数据文件（`metainfo.json`），用来跟踪已处理多少数据、已写出多少数据以及其他关键信息。如果系统崩溃或重启，这份元数据能帮 vmagent 从上次中断的地方继续。

*「去重器与流聚合器持有的数据呢？」*

同样处理：去重器按去重间隔把数据刷给流聚合器，然后流聚合器周期性把它刷到 fast queue，走的还是同一套流程。

所以即便有缓冲和落盘，一切都是同步的。

## 第 7 步：Flush——远程存储

如前所述，vmagent 启动时会拉起若干 worker，从 fast queue（内存队列与文件队列）取数据 block，处理后尝试发往远程存储。

每个远程存储有自己的一组 worker，通常是 CPU 核数的 2 倍（`-remoteWrite.queues`）。所以如果你有 4 个 CPU 核，每个远程存储就会有 8 个 worker。

worker 从队列里取一个时间序列数据 block。它先检查内存队列，如果为空，再去看文件队列。如果两个队列都空，worker 就等着新数据到来。

一旦拿到有效的 block，worker 就开始把它发往远程存储，并阻塞直到收到响应。如果 vmagent 此时需要停止（比如重启或重新调度），它会优雅处理，最多再等 5 秒让请求发送完成。这就是为什么 vmagent 真正停下来可能需要一会儿——它在等数据发完。

如果 5 秒过去数据仍未收到响应，vmagent 会强制把这个 block 写回 fast queue。视情况它可能回到内存队列，也可能存到文件队列。

在一个数据 block 被发往远程存储之前，还有几件有意思的事。

vmagent 用限速器确保数据不超过每秒一定字节数（`-remoteWrite.rateLimit`）。

默认不限制（`0`），但当某个远程存储服务器在长时间不可用后恢复上线时，这个特别有用。它能防止服务器被瞬间涌入的请求洪流压垮。

提示：有用的指标

- 发出的请求总数：`vmagent_remotewrite_requests_total{url="%s",status_code="%d"}`。
- 发送的总字节数：`vmagent_remotewrite_bytes_sent_total`。
- 发送的总 block 数：`vmagent_remotewrite_blocks_sent_total`。
- 请求耗时：`vmagent_remotewrite_duration_seconds`。

还有一个耗时指标 `vmagent_remotewrite_send_duration_seconds_total`，用来跟踪把一个 block 发到远程存储花了多久，无论成功与否。

*「如果发送失败会怎样？」*

如果远程存储返回 409 或 400 状态码，那被视为永久性拒绝。

这通常意味着该 block 因请求有问题或冲突而无法被接受。此时 vmagent 记录事件并完全跳过该 block——与 Prometheus 处理这些场景的方式类似。你可以用 `vmagent_remotewrite_packets_dropped_total` 指标跟踪被拒绝的 block 数量。

对于其他类型的失败（不同状态码），vmagent 会用指数退避重试发送该 block。

这意味着每失败一次，重试之间的时间就会逐渐拉长，但不会超过预设的最大重试时长。你可以用 vmagent_remotewrite_retries_count_total 指标监控 vmagent 重试了多少次。

初始重试间隔（`-remoteWrite.retryMinInterval`）默认为 1 秒，最大重试间隔（`-remoteWrite.maxRetryInterval`）为 60 秒。

```
   vmagent 内部完整数据链路

   ┌─────────────┐   ┌─────────────┐
   │ HTTP API    │   │ scrape      │   两个入口
   │ (push)      │   │ (pull)      │
   └──────┬──────┘   └──────┬──────┘
          │                 │
          ▼                 ▼
   ┌─────────────────────────────────────┐
   │ 并发限制 / 解压 / 16MB 抓取上限      │
   └──────────────────┬──────────────────┘
                      ▼
   ┌─────────────────────────────────────┐
   │ 全局 relabeling                     │
   │ 切 block（1w 样本 / 10w 标签）       │
   │ 全局写入限速 -maxIngestionRate       │
   │ cardinality 上限（hourly / daily）   │
   └──────────────────┬──────────────────┘
                      ▼
   ┌─────────────────────────────────────┐
   │ 全局 dedup（-streamAggr.dedupInterval）│
   │ 全局 stream aggregation              │
   └──────────────────┬──────────────────┘
                      ▼
   ┌─────────────────────────────────────┐
   │ sharding（xxHash 64bit） / replication│
   └──────────────────┬──────────────────┘
                      ▼
   ┌─────────────────────────────────────┐
   │ per-remoteWrite：urlRelabel / dedup  │
   │ / streamAggr / 全局 label / 值取整   │
   └──────────────────┬──────────────────┘
                      ▼
   ┌─────────────────────────────────────┐
   │ 再压缩，>8MB 递归对半切（上限 32MB） │
   └──────────────────┬──────────────────┘
                      ▼
        ┌─────────────────────────┐
        │ fast queue              │
        │  ├ 内存队列（buffer ch）│
        │  └ 磁盘队列（chunk 512MB）│
        └────────────┬────────────┘
                     ▼
   ┌─────────────────────────────────────┐
   │ remote write worker（2×CPU）         │
   │ 限速 -remoteWrite.rateLimit          │
   │ 400/409 → 丢弃；其他 → 指数退避重试  │
   └──────────────────┬──────────────────┘
                      ▼
                远端存储（VM / 任意 RW 兼容）
```

上图把七个步骤串成一条链路，标出了每一段对应的关键 flag，方便你按瓶颈位置去查配置。

```
   持久化队列在磁盘上的布局

   -remoteWrite.tmpDataPath/
   └── persistent-queue/
       └── <url_id>_<url_hash>/
           ├── 0000000000000000   ← chunk file（≤512MB）
           │   ├ [8B header][payload]   block #1
           │   ├ [8B header][payload]   block #2
           │   └ ... 最多 16 个 block
           ├── 0000000002000000   ← 下一个 chunk file
           ├── flock.lock         ← 防止多进程共用目录
           └── metainfo.json      ← 已处理/已写出偏移，重启续传
```

上图对应文中「chunk 文件由 8 字节 header 加 payload 组成、每文件最多 16 个 block、靠 metainfo.json 断点续传」的描述。

> 💡 **译注**：这里的两个「队列」概念容易混淆：**fast queue** 是内存队列 + 磁盘队列的合称，是 vmagent 内部的写入缓冲；而 **persistent queue（持久化队列）** 通常指其中的磁盘部分（`-remoteWrite.tmpDataPath`，被 `-remoteWrite.disableOnDiskQueue` 关闭）。另外注意 `-maxIngestionRate`（进 vmagent 的全局速率）与 `-remoteWrite.rateLimit`（出 vmagent 到单个远程存储的速率）是两个不同位置的闸门，压测时不要只调一个。

延伸阅读：[**vmstorage** 如何处理数据写入](https://victoriametrics.com/blog/vmstorage-how-it-handles-data-ingestion/)

## 关于我们

需要监控你的服务以了解各项表现并排查问题吗？[VictoriaMetrics](https://docs.victoriametrics.com/) 是一种快速、**开源**且高性价比的方式，帮你随时掌握基础设施性能。

如果你发现内容过时或有疑问，欢迎在 [X (@func25)](https://twitter.com/func25) 上私信我。

- [vmagent](https://victoriametrics.com/blog/tags/vmagent/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [high-availability](https://victoriametrics.com/blog/tags/high-availability/)
- [prometheus](https://victoriametrics.com/blog/tags/prometheus/)

---

## 总结

**关键结论**

- 默认情况下，允许的并发写入数是可用 CPU 核数的 2 倍（-maxConcurrentInserts）
- 如果你没有设置全局或 per-target 的抓取周期，默认为 1 分钟
- 抓取超时同理，默认 10 秒

**行文脉络**

- 什么是 vmagent？
- 第 1 步：通过 API 或抓取接收数据
- 第 2 步：全局 relabeling 与降低 cardinality
- 第 3 步：全局去重与流式聚合
- 第 4 步：分片与复制
- 第 5 步：按远程存储微调、样本值取整
- 第 6 步：Flush——快速队列
- 第 7 步：Flush——远程存储

*（本段由正文结构与核心要点自动整理。）*
