# OpenTelemetry 与 Prometheus 数据采集实战指南

> 原文标题：A practical guide to data collection with OpenTelemetry and Prometheus
> 原文链接：https://www.cncf.io/blog/2023/09/13/a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/
> 发布日期：2023-09-13
> 原文作者：Goutham Veeramachaneni

---

## 核心要点

- 7 条可立即上手的实践：开启 metric 名全量归一化、复制常用 resource 属性、理解命名限制、遵循 SemConv、用秒作时间单位、改用 Remote Write exporter、打开 OOO 写入。
- 默认导出器**不把单位写进指标名**，`http.server.duration` 到 Prometheus 会变成 `http_server_duration_bucket`，看不出是毫秒还是秒；打开 `--feature-gates=pkg.translator.prometheus.NormalizeName` 后才会变成 `http_server_duration_seconds_bucket`。
- resource 属性默认只落在 `target_info` 这一条特殊指标上，要按 namespace 分组就得做 PromQL join，很别扭；建议用 `transform` processor 把 `k8s_namespace_name` 等属性复制成普通 label。
- OTel 指标名允许 UTF-8 且大量使用 `.`，Prometheus 的字符集更严格，转换时 `.` 会被替换为 `_`——这种命名错位要在写告警规则之前搞清楚。
- **Prometheus exporter 是拉模型**：所有应用的指标汇总到单个 `/metrics`，每次抓取都是一次巨大的流量尖峰，且多 Collector 负载均衡时每个实例都持有全量数据；**Remote Write exporter 是推模型**，可以直接水平扩展。
- OTel 数据不保证按序到达，而 Prometheus 默认要求有序，因此直连时可能丢数据；把 `out_of_order_time_window` 设为 `10m` 即可吸收重试与网络延迟。

## 导读

这是一篇典型的「踩坑清单」：作者是 Prometheus maintainer，也是 Prometheus WG 里把 OTel 与 Prometheus 对接起来的人。他列出的 7 条，几乎每一条都对应一个真实会踩的坑——单位丢了、属性拿不到、名字对不上、数据被当成乱序丢掉。文章不止给结论，还给了可直接抄的 feature gate、YAML 与 Java 代码。读完之后你能把「OTel 埋点 + Prometheus 存储」这条链路调到一个不需要天天救火的状态。

---

Grafana Labs 一直深度参与 [OpenTelemetry](https://opentelemetry.io/) 社区，甚至在其前身项目 OpenTracing 与 OpenCensus 阶段就已投入。自[分布式追踪项目 Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 诞生以来，我们一直支持把 OTLP 作为其主要输入协议；我们的 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 则内嵌了 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 的部分组件。我们的同事 [Juraci Paixão Kröhling](https://grafana.com/author/jpkroehling/?pg=blog&plcmt=body-txt) 自 2021 年起就是 OpenTelemetry 治理委员会成员，我们中间还有若干位 OpenTelemetry 的有投票权成员。

近年来，我们对这个开源项目的投入持续加大，只要找到有意义的方向就会去做——无论是把 OpenTelemetry 作为 Grafana Cloud 应用可观测性战略的有机组成部分，还是支持 [OTel Collector 中的 Prometheus native histogram](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/17370)。

一如既往，我们在这些投入中的使命非常简单：

1. 用户希望我们在哪，我们就在哪。
2. 在用户意识到需要之前，就出现在他们需要的地方。
3. 在用户需要之前，就诚实地成为这个领域的专家。

我们有两个主要关注点：一是与 [Prometheus](https://prometheus.io/) 的互操作性——Grafana Labs 对 Prometheus 这个开源项目同样[投入极深](https://grafana.com/blog/2021/11/03/how-sparse-histograms-can-improve-efficiency-precision-and-mergeability-in-prometheus-tsdb/?pg=blog&plcmt=body-txt)；二是 instrumentation SDK。如今 [OpenTelemetry Metrics 已经稳定](https://opentelemetry.io/blog/2022/metrics-announcement/)，我们看到它在用户中获得了越来越多的采用，也有更多人把 OTel 与 Prometheus 后端搭配使用。我们对这两个项目的用户体验的投入是明确的：Grafana Labs 是唯一一家同时在 Prometheus *和* OpenTelemetry 贡献上领先的公司。

过去一年里，由 Prometheus 工作组推动，Prometheus 与 OpenTelemetry 搭配使用的可用性有了巨大进步。这个工作组由对 Prometheus 感兴趣的 OpenTelemetry 成员与用户，以及帮助 OTel 变得（并保持）Prometheus 兼容的 Prometheus 成员与用户组成。是的，其中也有几位 Grafanista。就我而言，我既是 Prometheus maintainer，也积极参与 Prometheus WG，过去一年半一直在把这两个项目连接起来。

尽管两个开源项目都取得了这些有影响力的进展，我们多年来在两个项目上的深厚经验还是沉淀出了一些技巧、窍门与微调。

在这篇文章里，我会讲一些最佳实践：如何用 OpenTelemetry 发出指标、用 Prometheus 或 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存储它们，以及怎样把 OpenTelemetry 与 Prometheus 搭配使用的收益最大化。

## 1. 启用 [metric 名全量归一化](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/pkg/translator/prometheus#full-normalization)

默认情况下，OTel Collector 的导出器不会把单位加进指标名。举例来说，当你想可视化一个 OTLP 指标 `http.server.duration` 时，在 Prometheus 里默认看到的是 `http_server_duration_bucket`。这个 Prometheus 指标名不含单位，于是很难判断它的单位是 `milliseconds` 还是 `seconds`。

作为临时方案，解决方式是在 OTel Collector 上启用一个 feature flag：

```
otelcol --config=config.yaml --feature-gates=pkg.translator.prometheus.NormalizeName
```

启用这个 feature flag 后，上面的指标会变成 `http_server_duration_seconds_bucket`。

我们将在不久的将来弃用这个 feature gate，并默认开启。

> 💡 **译注**：为什么单位丢失是大事？因为 Prometheus 的指标名会被写进告警表达式、仪表盘查询和 recording rule，一旦名字里没有单位，`http_server_duration` 到底是 0.05 还是 50 就只能靠猜。猜错一个量级，告警阈值就形同虚设。把单位编码进名字，等于让「这个数是秒」这件事跟着数据一起走，而不是留在某个人的脑子里。

## 2. 复制常用 resource 属性

默认情况下，resource 属性会被加到一条名为 `target_info` 的特殊指标上。要按 resource 属性筛选和分组指标，你得对 `target_info` 做 [join](https://prometheus.io/docs/prometheus/latest/querying/operators/#many-to-one-and-one-to-many-vector-matches)。例如，要选出 `k8s_namespace_name` 属性等于 `my-namespace` 的指标：

```promql
app_ads_ad_requests_total * on (job, instance) group_left target_info{k8s_namespace_name="my-namespace"}
```

或者按某个属性（例如 `k8s_namespace_name`）分组：

```promql
sum by (k8s_namespace_name) (app_ads_ad_requests_total * on (job, instance) group_left(k8s_namespace_name) target_info)
```

这不是 Prometheus 里的常见用法，我们建议把最常用的 resource 属性复制到指标 label 上。这可以通过 transform processor 完成：

```yaml
processor:
  transform:
    metric_statements:
      - context: metric
        statements:
          - set(attributes["k8s_namespace_name"], resource.attributes["k8s_namespace_name"])
          - set(attributes["k8s_container_name"], resource.attributes["k8s.container.name"])
          - set(attributes["k8s_pod_name"], resource.attributes["k8s.pod.name"])
          - set(attributes["k8s_cluster_name"], resource.attributes["k8s.cluster.name"])
```

做过这一步之后，分组或筛选就简单了：

```promql
app_ads_ad_requests_total{k8s_namespace_name="my-namespace"}

sum by (k8s_namespace_name) (app_ads_ad_requests_total)
```

下图对比了这两种做法在 PromQL 上的差别：

{{< figure src="/images/posts/cncf/522-a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/01-target-info.svg"
    caption="resource 属性只存在 target_info 里时，每次按 namespace 筛选都要做 vector join；把属性复制成普通 label 后，筛选退化为一次 label matcher。" >}}

## 3. 理解命名约定与限制

OpenTelemetry 允许指标名与 label 名使用 UTF-8，而 Prometheus 的[字符集限制更严格](https://prometheus.io/docs/concepts/data_model/#metric-names-and-labels)。麻烦之处在于 OpenTelemetry 频繁用点号（`.`）做命名空间分隔，这意味着大部分 OpenTelemetry 指标名里都会带 `.`。在把 OTel 指标转换成 Prometheus 指标时，我们会把 `.` 转成 `_`。

例如，带 `http.route` 属性的 `http.server.duration`，在 Prometheus 里会变成 `http_server_duration{http_route="..."}`。Prometheus 社区已有[取消这一限制的进展](https://docs.google.com/document/d/1yFj5QSd1AgCYecZ9EJ8f2t4OgF2KBZgJYVde-uzVEtI/edit)，但在它合并之前，理解这种命名错位有助于避免意外。

## 4. 尽可能遵循语义约定

OpenTelemetry 在其规范中定义了[一整套语义约定（semantic conventions）](https://github.com/open-telemetry/semantic-conventions/tree/main/docs#opentelemetry-semantic-conventions)。例如 HTTP 语义约定定义了一个指标 `http.server.duration`，并把 `http.route`、`http.request.method` 等列为必需属性。

永远先去找已有的语义约定。任何与 HTTP 相关的东西都应该使用上面这套约定。假如你需要数据库指标，就把既有约定套用到你要做的事情上。随着越来越多产品集成 OpenTelemetry，它们会开始期待这些属性存在；遵循显式与隐式约定，能让你获得所有开箱即用的自动化与集成能力。

这对 resource 属性同样成立，你可以参考[我们的文档](https://grafana.com/docs/opentelemetry/collector/enriching-attributes-in-cloud/)，了解如何为数据添加符合语义约定的属性。

## 5. 用秒作为时间单位

在 Prometheus 中，我们默认使用 SI 单位作为测量单位。这让跨服务指标的运算变得容易，因为你不需要反复做单位换算。最常见的测量是时间测量，而 Prometheus 使用秒。然而这在 OpenTelemetry 中并未完全标准化，只有语义约定规定了秒。

为了与更广泛的 Prometheus 与 CNCF 生态保持完全兼容，建议所有测量都以秒为单位。

在 Java 中，最流行的插桩方式是 [javaagent](https://github.com/open-telemetry/opentelemetry-java-instrumentation)。`-Dotel.semconv-stability.opt-in=http` 选项会把 `http.server.duration` 与 `http.client.duration` 指标切换为秒，并自动调整 bucket 边界。其余指标（例如 `rpc.client.duration`）目前还无法切换到毫秒。手动创建 histogram 时，请把单位设为 `s`，并显式设置 histogram 的 bucket：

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

> 💡 **译注**：为什么要强调「bucket 边界随单位一起换」？因为 histogram 的边界是绝对值：如果原来的边界是为毫秒设计的（如 `[5, 10, 25, ...]`），而你把单位改成秒却沿用旧边界，那么所有真实观测值都会落在第一个桶里——指标看起来「一切正常」，实际上完全失去了分辨力。单位与边界必须成对调整。

## 6. 使用 Prometheus Remote Write exporter

通过 OTel Collector 向 Prometheus 导出指标时，你可以用 [Prometheus exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/prometheusexporter)，也可以用 [Prometheus Remote Write exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/prometheusremotewriteexporter)。使用 Prometheus exporter 时的架构是这样的：

这意味着许多不同应用暴露的指标全都暴露在单个 `/metrics` 端点上。这个端点暴露了海量数据，使得抓取变得低效——负载没有在时间上均匀分摊，而是每个抓取间隔都出现巨大的摄入尖峰。更进一步，如果我们把 OTLP 请求在 Collector 集群之间做负载均衡，扩缩容会变得更难，因为很可能*每一个* Collector 上都持有全部指标。

而使用 Prometheus Remote Write exporter 时，你可以轻松地把数据推送到 Prometheus，即使来自多个 Collector 实例也没有问题：

下图对比了两种导出方式在数据流上的差异：

{{< figure src="/images/posts/cncf/522-a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/02-exporters.svg"
    caption="左：Prometheus exporter 让每个 Collector 暴露一个聚合的 /metrics，Prometheus 逐个拉取，抓取瞬间形成尖峰且难以水平扩展；右：Remote Write exporter 主动推送，多个 Collector 可并行扩展。" >}}

## 7. 配置乱序（OOO）写入

OpenTelemetry 数据并不保证按序到达，而 Prometheus 默认要求数据有序。这是基于抓取的系统的一个优点：时序由中心统一控制，因此能获得可观的效率提升。

但也正因如此，如果直接把 OTel 数据发给 Prometheus，部分数据可能被丢弃。

修复很简单：在 Prometheus 中[启用 OOO 摄入](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#tsdb)即可：

```yaml
tsdb:
  # A 10min time window is enough because it can easily absorb retries and network delays.
  out_of_order_time_window: 10m
```

如果你用的是 Mimir，可以在 limits 里[设置 OOO 配置](https://grafana.com/docs/mimir/latest/configure/configure-out-of-order-samples-ingestion/)：

```yaml
limits:
  out_of_order_time_window: 10m
```

## OpenTelemetry 与 Prometheus 的未来改进

上面这些选项能改善你当下使用 OpenTelemetry 与 Prometheus 的体验。不过我们正在努力让其中许多选项默认开启，并进一步改进两个项目之间的集成，例如 [Prometheus 原生 OTLP 摄入](https://github.com/prometheus/prometheus/pull/12571)。

随着我们持续找出对社区有价值的开发方向，我们也会继续领跑。例如，Grafana Labs 正在主导把第四种可观测性信号——[持续剖析（continuous profiling）](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/)——加入 OpenTelemetry。随着项目不断成长，我们期待与 OpenTelemetry 社区一起继续创新、实现并迭代新的 OTel 功能。

## 总结

- **先解决「看不出来」的问题**：单位归一化、命名转换、属性复制，这三条都不是性能优化，而是让指标「能被正确解读」的前置条件。
- **命名错位要在写告警之前解决**：`http.server.duration` → `http_server_duration_bucket` 这类转换一旦进入 dashboard 与告警规则，再改成本很高。
- **拉与推的取舍取决于扩展模型**：单 Collector 小规模用 exporter 拉取没问题；一旦要做多 Collector 负载均衡，Remote Write 几乎是唯一可行的选择。
- **OOO 窗口是「防丢数据」而非「修数据」**：10 分钟的窗口吸收的是重试与网络延迟，不是让你无限期地补写历史数据。
- **生态正在收敛**：feature gate 会变成默认行为，Prometheus 也会原生接收 OTLP，今天的最佳实践有一部分会在未来变成无需配置的默认值。

一句话概括：OTel 与 Prometheus 已经能好好配合，但中间那层「语义翻译」必须由你显式配置，它不会自己变对。
