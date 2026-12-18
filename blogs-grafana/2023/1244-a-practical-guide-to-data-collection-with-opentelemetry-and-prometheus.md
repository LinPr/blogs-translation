# OpenTelemetry 与 Prometheus 数据采集实战指南

> 原文标题：A practical guide to data collection with OpenTelemetry and Prometheus
> 原文链接：https://grafana.com/blog/a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/
> 发布日期：2023-07-21

---


## 核心要点

- 3. 诚实地成为这个领域的专家——在用户需要我们之前
- OpenTelemetry 允许指标名与标签名使用 UTF-8，而 Prometheus 的字符集更受限
- 1. 出现在用户希望我们在的地方
- 2. 出现在用户需要我们在的地方——在他们意识到之前
- 例如，要选出 k8s_namespace_name 属性等于 my-namespace 的指标

## 导读

Grafana Labs 一直积极参与 [OpenTelemetry](https://opentelemetry.io/) 社区，甚至在其前身项目 OpenTracing 与 OpenCensus 时代就已涉入。自[我们的分布式追踪项目 Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 诞生之日起，我们就一直把 OTLP 作为其主要输入协议；我们的 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 也内嵌了部分 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)。我们的同事 [Juraci Paixão Kröhling](https://grafana.com/author/jpkroehling/?pg=blog&plcmt=body-txt) 自 2021 年起就是 OpenTelemetry 治理委员会（Governance Committee）成员，我们中还有几位也是 OpenTelemetry 的有投票权成员。（全文分 8 个小节展开。）

---

近几年，随着我们识别出有意义的领域，我们在这个开源项目上的投入持续增加——无论是把 OpenTelemetry 作为我们在 Grafana Cloud 中 Application Observability 战略的组成部分，还是[在 OTel Collector 中支持 Prometheus native histogram](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/17370)。

一如既往，我们参与这些工作的使命非常简单：

1. 出现在用户希望我们在的地方。
2. 出现在用户需要我们在的地方——在他们意识到之前。
3. 诚实地成为这个领域的专家——在用户需要我们之前。

两个主要的关注点是与 [Prometheus](https://prometheus.io/)（Grafana Labs [重度投入](https://grafana.com/blog/2021/11/03/how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb/?pg=blog&plcmt=body-txt)的另一个开源项目）的互操作性，以及插桩 SDK。既然 [OpenTelemetry Metrics 已经稳定](https://opentelemetry.io/blog/2022/metrics-announcement/)，我们看到它在用户中日渐流行，也有更多人把 OTel 与 Prometheus 后端搭配使用。

过去一年里，在 Prometheus 工作组（由 OpenTelemetry 成员及对 Prometheus 感兴趣的用户、以及帮助 OTel 成为并保持 Prometheus 兼容的 Prometheus 成员与用户组成）的带领下，Prometheus 与 OpenTelemetry 搭配使用的易用性有了巨大进步。是的，其中也混杂着一些 Grafanista。事实上，Grafana Labs 是唯一一家同时是两个项目主要贡献者的公司（Prometheus 的第一大企业贡献者，OTel 的前十贡献者）。就我而言，我既是 Prometheus maintainer，也积极参与 Prometheus WG，过去一年半一直在连接这两个项目。

尽管两个开源项目都有如此多颇具影响的进展，我们多年来从对这两个项目的深入经验中，还是积累了一些技巧、窍门与调优方法。

本文中，我将介绍一些最佳实践，涉及用 OpenTelemetry 发出指标、用 Prometheus 或 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存储指标，以及如何把 OpenTelemetry 与 Prometheus 搭配使用发挥最大价值。

## 1. 使用[完整的指标名归一化（full normalization）](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/pkg/translator/prometheus#full-normalization)

默认情况下，OTel Collector 的 exporter 不会给指标名加上单位。例如，当你尝试可视化一个 OTLP 指标 `http.server.duration` 时，在 Prometheus 里默认会看到 `http_server_duration_bucket`。这个 Prometheus 指标不含该指标的单位，因此很难判断它是 `milliseconds` 还是 `seconds`。

作为临时方案，修复办法是在 OTel Collector 上启用一个 feature flag：

```bash
otelcol --config=config.yaml --feature-gates=pkg.translator.prometheus.NormalizeName
```

一旦启用这个 feature flag，上面的指标就会变成 `http_server_duration_seconds_bucket`。

我们将在不久的将来废弃这个 feature gate，并默认开启它。

## 2. 复制常见的 resource 属性

默认情况下，resource 属性会被加到名为 `target_info` 的一个特殊指标上。要按 resource 属性筛选并分组指标，你需要对 `target_info` 做 [join 操作](https://prometheus.io/docs/prometheus/latest/querying/operators/#many-to-one-and-one-to-many-vector-matches)。例如，要选出 `k8s_namespace_name` 属性等于 `my-namespace` 的指标：

```promql
app_ads_ad_requests_total * on (job, instance) group_left target_info{k8s_namespace_name="my-namespace"}
```

或者按某个特定属性分组（例如 `k8s_namespace_name`）：

```promql
sum by (k8s_namespace_name) (app_ads_ad_requests_total * on (job, instance) group_left(k8s_namespace_name) target_info)
```

这在 Prometheus 里不是常见模式，我们建议把最常用的 resource 属性复制到指标标签里。这可以通过 transform processor 完成：

```yaml
processor:
  transform:
    metric_statements:
      - context: datapoint
        statements:
          - set(attributes["k8s_namespace_name"], resource.attributes["k8s_namespace_name"])
          - set(attributes["k8s_container_name"], resource.attributes["k8s.container.name"])
          - set(attributes["k8s_pod_name"], resource.attributes["k8s.pod.name"])
          - set(attributes["k8s_cluster_name"], resource.attributes["k8s.cluster.name"])
```

做完之后，分组或筛选就变得很简单：

```promql
app_ads_ad_requests_total{k8s_namespace_name="my-namespace"}

sum by (k8s_namespace_name) (app_ads_ad_requests_total)
```

> 💡 **译注**：这一条其实是 OTel 与 Prometheus **数据模型错配**的典型症状，值得展开说。两边的「元数据挂在哪」哲学不同：
>
> | 方面 | OpenTelemetry | Prometheus |
> |------|---------------|------------|
> | 描述「这批数据从哪来」 | **Resource**，独立于指标本身，一个进程一个 Resource | 没有 Resource 概念，一切归属信息都塞进标签 |
> | 指标本体 | `http.server.duration` + 若干 attribute | 指标名 + 全部标签，扁平一张表 |
> | 转换后的结果 | Resource 被折叠成一个单独的 `target_info` 指标（值为 1） | 需要 `* on(job, instance) group_left` 才能把两边拼起来 |
>
> `target_info` 的存在是一种「不破坏基数」的妥协：如果翻译时把 Resource 的每个属性都展开成每个指标的标签，每个序列会被复制成 N 份。但如果完全不展开，查询时就只剩一个孤零零的 `target_info` 要去 join。
>
> 复制「最常用」的几个属性，是在两者之间找平衡：把 `k8s_namespace_name` 这类**低基数、高频筛选**的维度提升为标签，既让 `sum by` 写得自然，又不至于让序列数爆炸。这也是为什么文中特别强调「most common」——属性本身基数高的（比如 `service.instance.id` 或 URL 全路径）千万别这么搬。

## 3. 理解命名约定与限制

OpenTelemetry 允许指标名与标签名使用 UTF-8，而 Prometheus 的[字符集更受限](https://prometheus.io/docs/concepts/data_model/#metric-names-and-labels)。真正麻烦的是 OpenTelemetry 很频繁地用点号（`.`）来做命名空间分隔，这意味着大多数 OpenTelemetry 指标名里都会有点号。把 OTel 指标转换成 Prometheus 指标时，我们会把 `.` 字符转换成 `_`。

例如，带 `http.route` 属性的 `http.server.duration` 在 Prometheus 中会变成 `http_server_duration{http_route="..."}`。Prometheus 社区在[推进移除这一限制](https://docs.google.com/document/d/1yFj5QSd1AgCYecZ9EJ8f2t4OgF2KBZgJYVde-uzVEtI/edit)，但在它被合并之前，理解这种命名错位有助于避免意外。

## 4. 尽可能遵循语义约定

OpenTelemetry 在其规范中定义了大量[语义约定（semantic conventions）](https://github.com/open-telemetry/semantic-conventions/tree/main/docs#opentelemetry-semantic-conventions)。例如，[HTTP 语义约定](https://github.com/open-telemetry/semantic-conventions/blob/main/specification/http/http-metrics.md)规定了指标 `http.server.duration`，并把 `http.route`、`http.request.method` 等作为必需属性。

始终先找现成的语义约定。任何与 HTTP 相关的都应该使用上面那套约定。假设你需要数据库指标，就把已有的约定套用到你要做的事情上。随着越来越多产品集成 OpenTelemetry，它们会开始期待这些属性的存在；遵循显式与隐式约定，能确保你获得所有开箱即用的自动化与集成能力。

对 resource 属性同样如此，你可以看看我们[关于如何给数据添加与语义约定兼容的属性的文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/resource-attributes/?pg=a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus&plcmt=in-text)。

## 5. 用秒作为时间单位

在 Prometheus 中，我们使用 SI 单位作为度量的默认单位。这让跨服务指标的数学运算变得容易，因为你不需要不停做单位换算。最常见的度量是时间度量，而 Prometheus 用秒。然而这在 OpenTelemetry 中并未完全标准化，只有语义约定规定了秒。

为了确保与更广泛的 Prometheus 与 CNCF 生态完全兼容，建议所有度量都使用秒。

在 Java 中，最流行的插桩选项是 [javaagent](https://github.com/open-telemetry/opentelemetry-java-instrumentation)。`-Dotel.semconv-stability.opt-in=http` 选项会把 `http.server.duration` 与 `http.client.duration` 指标切换为秒，并自动调整 bucket 边界。其余指标，例如 `rpc.client.duration`，目前还无法切换为 ms。当你手动创建 histogram 时，用 `s` 作为单位，并显式设置 histogram bucket：

```java
public static final List<Double> DURATION_SECONDS_BUCKETS = Arrays.asList(
0.0, 0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0);

static DoubleHistogram createDurationHistogram(
    Meter meter, String name, String description) {
  DoubleHistogramBuilder durationBuilder =

    meter.histogramBuilder(name).setUnit("s").setDescription(description);
  if (durationBuilder instanceof ExtendedDoubleHistogramBuilder) {
    ((ExtendedDoubleHistogramBuilder) durationBuilder)
    .setAdvice(advice -> advice.setExplicitBucketBoundaries(DURATION_SECONDS_BUCKETS));
  }
  return durationBuilder.build();
}
```

## 6. 使用 Prometheus Remote Write exporter

通过 OTel Collector 把指标导出到 Prometheus 时，你可以使用 [Prometheus exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/prometheusexporter) 或 [Prometheus Remote Write exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/prometheusremotewriteexporter)。使用 Prometheus Exporter 时的架构如下：

```
   App A ─┐
   App B ─┼──OTLP push──▶ ┌──────────────────┐
   App C ─┘               │  OTel Collector  │
                          │  receiver        │
                          │    ↓             │
                          │  processor       │
                          │    ↓             │
                          │  prometheus      │
                          │  exporter        │
                          │  （内存中聚合）  │
                          └────────┬─────────┘
                                   │ 暴露单个 /metrics
                                   │ ◀──── pull ────  Prometheus
                                   │                 （每 15s 抓一次）

  问题：所有应用的指标都挤在这一个 /metrics 上，
        抓取瞬间产生巨大 ingest 峰值，其余时间空闲。
```

这意味着由许多不同应用暴露的所有指标都暴露在单个 `/metrics` 端点上。这个端点暴露了海量数据，让抓取变得低效——因为负载没有在时间上均匀摊开，而是每个抓取间隔都有巨大的摄入尖峰。进一步说，如果我们在一个 Collector 集群之间对 OTLP 请求做负载均衡，扩缩容会变得更难，因为很可能**每一个** Collector 上都持有全部指标。

然而，使用 Prometheus Remote Write exporter 时，你可以轻松把数据推送到 Prometheus，即使来自多个 Collector 实例也没有任何问题：

```
   App A ─┐
   App B ─┼──OTLP push──▶ ┌──────────────┐
   App C ─┘        ┌─────▶│ Collector 1  │──remote_write──┐
                   │      └──────────────┘                │
                   │      ┌──────────────┐                ▼
                   ├─────▶│ Collector 2  │──remote_write──▶ ┌────────────┐
                   │      └──────────────┘                  │ Prometheus │
                   │      ┌──────────────┐                  │  / Mimir   │
                   └─────▶│ Collector 3  │──remote_write──▶ └────────────┘
                          └──────────────┘
                           （负载均衡器把 OTLP 请求分散）

  好处：每个 Collector 只持有自己那一份数据，
        按需水平扩容即可，不存在「人人都要全量」的问题；
        数据持续推送，写入压力在时间上被摊平。
```

## 7. 配置乱序（OOO）写入

OpenTelemetry 数据并不保证按序到达。而 Prometheus 默认期望数据有序。这是抓取式系统的一个很好的性质——时序由中心统一控制，因而能获得可观的效率提升。

也正因为如此，把 OTel 数据直接发给 Prometheus 时，数据可能被丢弃。

修复很简单：只需[在 Prometheus 中启用 OOO 摄入](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#tsdb)：

```yaml
tsdb:
  # A 10min time window is enough because it can easily absorb retries and network delays.
  out_of_order_time_window: 10m
```

如果你用的是 Mimir，可以在 limits 中[设置 OOO 配置](https://grafana.com/docs/mimir/latest/configure/configure-out-of-order-samples-ingestion/?pg=a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus&plcmt=in-text)：

```yaml
limits:
  out_of_order_time_window: 10m
```

> 💡 **译注**：为什么「乱序」在 pull 模型里几乎不存在、在 push 模型里却普遍存在？这决定了 OOO 窗口该设多大：
>
> - **pull（抓取）**：Prometheus 每 15 秒主动去问一次「现在什么值」。样本的时间戳由 Prometheus 自己打，天然单调递增。即使某次抓取失败，也只是缺一个点，不会把旧点插到新点后面。
> - **push（OTLP）**：多个 SDK / Collector 各自带时间戳，还要经过重试队列、网络抖动、批处理 flush。一个被重试了 3 分钟的批次，就会在「现在」之后落下一条「3 分钟前」的样本——这就是乱序。
>
> `out_of_order_time_window: 10m` 的含义是：**TSDB 额外保留一个可接受回填的时间窗口**。所以它不该设得太小（吸收不了重试），也不该设得太大（窗口内的 chunk 无法及时压缩落盘，内存占用上升）。文中注释写的「10 分钟足够吸收重试与网络延迟」就是这条经验值。

## OpenTelemetry 与 Prometheus 的未来改进

上面这些选项能在今天改善你使用 OpenTelemetry 与 Prometheus 的体验。但我们正在努力让其中许多项默认开启，同时做更多工作进一步改善两个项目之间的集成，例如 [Prometheus 原生 OTLP 摄入](https://github.com/prometheus/prometheus/pull/12571)。

随着我们持续识别对社区有价值的开发方向，我们会继续领跑。例如，Grafana Labs 正在牵头把第四个可观测性信号——[持续剖析（continuous profiling）](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus&plcmt=in-text)——加入 OpenTelemetry。我们期待与 OpenTelemetry 社区合作，在项目持续成长的过程中继续创新、实现并迭代新的 OTel 功能。

---

## 总结

**关键结论**

- 3. 诚实地成为这个领域的专家——在用户需要我们之前
- OpenTelemetry 允许指标名与标签名使用 UTF-8，而 Prometheus 的字符集更受限
- 1. 出现在用户希望我们在的地方

**行文脉络**

- 1. 使用[完整的指标名归一化（full normalization）](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/pkg/translator/prometheus#full-normalization)
- 2. 复制常见的 resource 属性
- 3. 理解命名约定与限制
- 4. 尽可能遵循语义约定
- 5. 用秒作为时间单位
- 6. 使用 Prometheus Remote Write exporter
- 7. 配置乱序（OOO）写入
- OpenTelemetry 与 Prometheus 的未来改进

*（本段由正文结构与核心要点自动整理。）*
