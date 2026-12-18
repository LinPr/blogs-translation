# Loki 2.3 发布：自定义保留期、近期数据查询快 15 倍、Prometheus 风格 recording rules

> 原文标题：Loki 2.3 is out: Custom retention, 15x query speed on recent data, Prometheus-style recording rules
> 原文链接：https://grafana.com/blog/loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules/
> 发布日期：2021-08-07
> 原文作者：Ed Welch

---

## 核心要点

- 保留期（retention）不再只能交给对象存储做全局配置，Loki 2.3 起由 Compactor 组件执行，可按 tenant 和 stream 分别设置。
- 新增日志条目删除：按 stream + 时间区间删，Compactor 提供提交、查询状态、取消三类 API；初始实现只能删「当前时间 − 24 小时」之前的数据，且为实验特性、仅支持 BoltDB shipper 索引。
- 支持 Prometheus 风格 recording rules：定时对日志跑指标查询，把结果写回 Prometheus、Cortex、Thanos，未做埋点的软件也能用日志产出指标。
- ingester sharding 让近期数据也参与分片，官方环境搜索吞吐从约 1 GB/s 提升到约 15 GB/s，88 GB / 1 小时的查询从 1m51s 降到 5.88s。
- 新增 LogQL `ip()` 过滤，支持单个 IP、IP 区间、CIDR 以及 IPv6。
- v2.3 是 Loki 第一个以 AGPLv3 许可发布的版本。

## 导读

这篇是 Loki 2.3.0 的发版说明，回答「这一版解决了哪些运维和生产上的实际问题」。几条主线很清楚：留存和删除不再是对象存储的全局开关，而是能按租户、按流精细控制的 Compactor 任务；日志可以直接变成 Prometheus 指标，补上「无法埋点」这类系统的监控空白；ingester sharding 把查询分片铺到最近的数据上，换来一个数量级的搜索提速。读完你会知道每个特性处于什么成熟度（experimental 还是默认开启）、生效前提是什么，以及升级时该先确认哪几件事。

---

Loki v2.3.0 带来了一批出色的新特性，还有一堆 bug 修复，性能也一并提升。我们安静了一阵子，其实一直很忙。

## 自定义保留期

Loki 的保留期一直是集群级别的全局设置，而且实际执行交给底层对象存储。

现在 Loki 可以通过 Compactor 组件自己管理保留期，并且能按 tenant、按 stream 分别配置。这种更细粒度的保留策略，让你既能控制存储成本，又能满足安全与合规要求。

配置沿用 Loki 已有的 overrides 机制（原文此处为配置截图，下面是截图中的内容）：

```
overrides:
  "4336":
    ingestion_burst_size_mb: 90
    ingestion_rate_mb: 80
    max_concurrent_tail_requests: 1000
    max_global_streams_per_user: 60000
    max_query_parallelism: 256
    retention_period: 31d
    retention_stream:
      - period: 1d
        priority: 0
        selector: '{container="distributor"}'
```

详见 [Loki 存储保留期文档](https://grafana.com/docs/loki/latest/operations/storage/retention/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text#retention-configuration)。

> 💡 **译注**：为什么要专门做一个 Compactor 来管保留期？因为在 Loki 的存储模型里，一条日志的物理位置由「索引 + chunk」共同决定，对象存储只能按对象路径（通常是时间前缀）做生命周期清理，看不到 tenant 和 stream 这两个逻辑维度。Compactor 拿着索引去遍历 chunk，才知道「这个块属于哪个租户、哪条流」，于是才能把保留策略下沉到租户和流这一层；同时它也是唯一能真正把 chunk 从对象存储里删掉的组件。

## 删除

Loki 现在支持删除指定 stream 在指定时间区间内的日志条目。

和自定义保留期一样，删除也是由 Compactor 组件实现的。Compactor 暴露了一组用于删除任务的 API endpoint：有提交删除请求的，有列出已有删除请求及其状态的，还有取消待执行删除请求的。

这个特性的初始实现只支持删除到「当前时间减去 24 小时」为止的数据，也就是最近 24 小时内的数据删不掉。这样设计主要是为了确保 Loki 能合规地响应删除个人信息的请求。删除到当前时间在技术上也能做到，但实现复杂得多，后续我们大概率会迭代补上这个能力。

该特性是实验性的，并且只在 [BoltDB shipper 索引存储](https://grafana.com/docs/loki/latest/operations/storage/boltdb-shipper/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text)下受支持。更多内容见[日志条目删除文档](https://grafana.com/docs/loki/latest/operations/storage/logs-deletion/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text)。

## Recording rules

Loki 现在支持 Prometheus 风格的 recording rules。recording rules 让你可以按固定间隔对日志跑指标查询，并把产生的指标发送给 [Prometheus](https://grafana.com/oss/prometheus/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text) 以及 Cortex、Thanos 这类与 Prometheus 兼容的系统。

recording rules 有一个非常有说服力的场景：那些无法被插桩、吐不出 Prometheus 指标的老软件。**只靠日志，你也能造出指标！**

我们一直在试验从 Loki 的 `metrics.go` 日志行生成按租户（`org_id`）维度的指标，这行日志里带着大量单次查询的统计信息（原文此处是 Grafana 里的截图，下面是截图中的表达式）：

```
quantile_over_time(0.99,
  {container="query-frontend"}
    |= "caller=metrics.go"
    | logfmt
    | unwrap bytes(throughput)
    | __error__=""[1m]
) by (cluster, namespace, org_id)
```

这条 rule（原文配图里名为 `tenant:query_throughput_p99:rate1m`）把每条日志里的 throughput 解出来做分位数聚合，最终按 `org_id` 得到租户级的查询吞吐。

用 Prometheus 加 histogram 也能做到同样的事，但我们这种做法的好处是：不需要生成一个带 tenant 标签维度的 histogram，因此能减少存进 Prometheus 的 series 数量。每个租户只产生一条 series，而不是「每个租户 × histogram 的桶数」那么多条 series。在 Prometheus 里用 recording rules 也能把结果压到每租户一条 series，但在某些场景下，Loki 这条路对你更合适。

该特性是实验性的。细节见 [recording rules 文档](https://grafana.com/docs/loki/latest/rules/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text#recording-rules)。

> 💡 **译注**：这里省下的是「基数」而不是「存储时间」。histogram 一旦带上 tenant 标签，每个观测桶都是一条独立的 series，租户数量乘以桶数量级地放大索引与内存开销；而 recording rule 先做聚合、后写回，Prometheus 收到的是每个租户一条已经算好的分位数。代价是精度：分位数是在日志侧算好再落成普通 gauge 的，不像原生 histogram 那样能在查询时再重新聚合。

## Pattern parser

新的 pattern parser 让「给非结构化日志提取标签」的 LogQL 查询写起来更快、更简单。有了它，你可以不用再写那些冗长的正则，尤其是那些由若干 token 加字面量、空格分隔而成的常见日志格式。

看这条 NGINX 日志：

```
0.191.12.2 - - [10/Jun/2021:09:14:29 +0000] "GET /api/plugins/versioncheck HTTP/1.1" 200 2 "-" "Go-http-client/2.0" "13.76.247.102, 34.120.177.193" "TLSv1.2" "US" ""
```

用 pattern parser 表达式就能解析它：

```
<ip> - - <_> "<method> <uri> <_>" <status> <size> <_> "<agent>" <_>
```

它提取出这些字段：

```
"ip" => "0.191.12.2"
"method" => "GET"
"uri" => "/api/plugins/versioncheck"
"status" => "200"
"size" => "2"
"agent" => "Go-http-client/2.0"
```

> 💡 **译注**：原文这一段的表达式在网页渲染时被当成 HTML 标签吃掉了：`<ip>`、`<method>`、`<uri>`、`<status>`、`<size>`、`<agent>` 这些命名捕获全部消失，只有形如 `<_>` 的匿名捕获（`_` 不是合法标签名开头，所以被当成普通文本保留）留了下来。把上面的完整表达式按同样规则删掉命名捕获，得到的正是原文残片 `- - <_> "  <_>"   <_> "" <_>`，因此可以确认还原无误。`<name>` 是命名捕获，`<_>` 是匿名捕获、匹配到的内容直接丢弃。

语法细节见 [LogQL 文档](https://grafana.com/docs/loki/latest/logql/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text#pattern)。

## Ingester sharding

Loki 里的 sharding 是 query frontend 用来切分查询、做并行计算的技术。在 v2.3.0 之前，分片不作用于最近的数据。有了 ingester sharding，所有时间范围都能并行化。

**分片带来性能提升：我们的环境搜索速度从约 1 GB/s 跳到约 15 GB/s。** 对于近期数据、海量 stream、或者单条 stream 数据量很大的查询，搜索性能应该都会有明显改善。

举个例子，下面是查询我们 NGINX ingress controller 最近一小时数据（每小时约产生 90 GB 日志）的差异。

开启 ingester sharding 之前：

```
❯ logcli query '{container="ingress-nginx"} |= "trytofindme!!!"' --since=1h --stats 2>&1 | grep Summary
Summary.BytesProcessedPerSecond  784 MB
Summary.LinesProcessedPerSecond  1263304
Summary.TotalBytesProcessed      88 GB
Summary.TotalLinesProcessed      141420028
Summary.ExecTime                 1m51.944531908s
```

开启 ingester sharding 之后：

```
❯ logcli query '{container="ingress-nginx"} |= "trytofindme!!!"' --since=1h --stats 2>&1 | grep Summary
Summary.BytesProcessedPerSecond  15 GB
Summary.LinesProcessedPerSecond  24171034
Summary.TotalBytesProcessed      88 GB
Summary.TotalLinesProcessed      142086646
Summary.ExecTime                 5.878385063s
```

![query frontend 按时间范围与 stream 把一条查询切成多个 shard 并行下发；v2.3 之后「最近的数据」也进入这条并行链路，不再由单个 ingester 串行扫描。累计处理字节数不变，耗时降到约 1/19。](/images/posts/grafana/718-loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules/01-sharding-flow.svg)

ingester sharding 默认开启，但只有在有 query frontend 组件运行时才真正生效——切分和分片是由它生成、再发给 ingester 的。

## LogQL IP 地址匹配

如果你想对含 IP 地址的日志做更复杂的过滤，LogQL 又学了几招新本事。

语法形如 `ip("<pattern>")`，其中 `<pattern>` 可以是：

- 单个 IP 地址。例如 `ip("192.0.2.0")`、`ip("::1")`。
- IP 地址区间。例如 `ip("192.168.0.1-192.189.10.12")`、`ip("2001:db8::1-2001:db8::8")`。
- CIDR 表示。例如 `ip("192.51.100.0/24")`、`ip("2001:db8::/32")`。

于是你可以这样用：

返回匹配某个具体 IP 的日志行：

`{container="nginx"} |= ip("192.168.4.5")`

返回排除某个 IP 区间的日志行：

`{container="nginx"} != ip("192.168.4.1-192.168.4.10")`

返回匹配某个子网的日志行：

`{container="nginx"} |= ip("192.168.4.0/24")`

更多语法见 [LogQL 文档](https://grafana.com/docs/loki/latest/logql/ip?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text)。

## 了解更多

务必读一遍 [Changelog](https://github.com/grafana/loki/blob/main/CHANGELOG.md#230-20210806) 了解这个版本的全部细节，以及[升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text)，让你的升级过程顺利一些。

v2.3 是 Loki 第一个以 AGPLv3 许可发布的版本，[许可说明见这里](https://grafana.com/licensing/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text)。

*上手 Loki 最省事的方式是 Grafana Cloud，我们[有慷慨的免费额度（含 50 GB 日志）和付费方案](https://grafana.com/products/cloud/?pg=loki-2-3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules&plcmt=in-text)。如果你还没在用 Grafana Cloud，[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，看看哪个方案适合你的场景。*

---

## 总结

- **保留期从「对象存储的事」变成「Loki 自己的事」**：Compactor 让 retention 可以按 tenant / stream 配置，这也是删除功能的基础。升级后要记得配 `compactor`，否则细粒度策略不会生效。
- **删除能力有明确边界**：只能删 24 小时以前的数据，且依赖 BoltDB shipper 索引、状态是 experimental。它是为合规删 PII 设计的，不是给你「随时清库」用的。
- **recording rules 的价值在于补盲区**：无法埋点的系统可以靠日志产出指标，还顺带避免了带 tenant 标签的 histogram 带来的基数膨胀；代价是分位数在写入侧就算死了，不能事后重算。
- **ingester sharding 的提速前提是 query frontend 在跑**：它默认开启，但分片由 query frontend 生成，没有这个组件等于没开。基准数据是 88 GB 从 1m51s 到 5.88s，量级提升主要来自「近期数据终于能并行」。
- **容易踩的坑**：给查询加 `ip()` 时注意它是行过滤器语义（`|=` / `!=`），不会自动从日志里抽字段；另外 v2.3 是首个 AGPLv3 版本，升级前请先确认许可影响。
