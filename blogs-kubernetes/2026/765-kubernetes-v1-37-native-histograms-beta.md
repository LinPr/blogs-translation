# Kubernetes v1.37：Native Histogram 晋升 Beta

> 原文标题：Kubernetes v1.37: Native Histograms Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2026/09/11/kubernetes-v1-37-native-histograms-beta/
> 发布日期：2026-09-11
> 原文作者：Richa Banker (Google)

---

## 核心要点

- Kubernetes 指标的 native histogram 支持在 v1.37 晋升 Beta 并**默认开启**（`NativeHistograms` 特性门控），Alpha 版本是 v1.36 的 KEP-5808。
- 采用**双路暴露**（dual exposition）：同一个 histogram 指标既照常导出 classic bucket，也在同一份 Protobuf 载荷里带上 native span，现有仪表盘和告警无需改动。
- 默认指数桶参数为 `BucketFactor: 1.1`（桶宽相邻最多相差 10%，分位数相对误差在最坏情况约 5%）与 `MaxBucketNumber: 160`。
- 收益集中在两处：直方图的序列数量最多可减少约 90%，`histogram_quantile()` 不再依赖静态桶边界插值。
- 抓取端需要打开 `scrape_native_histograms: true`；迁移期间必须同时设置 `always_scrape_classic_histograms: true`，否则 Prometheus 会**停止接收** `_bucket`、`_count`、`_sum`，现有仪表盘立刻失效。
- 回退不需要重启 Kubernetes：把 `scrape_native_histograms` 改回 `false` 即可，Prometheus 立刻恢复只抓 classic 格式。

## 导读

经典 Prometheus 直方图要求指标作者预先猜出一组固定的桶边界，而猜错的代价同时体现在精度（长尾看不见、分位数靠线性插值）和成本（每个桶一条时间序列）上。v1.37 让 Kubernetes 自身所有 histogram 指标改用 Prometheus native histogram：指数桶自适应量级、整条直方图只占一条序列，且对旧抓取端保持完全兼容。这篇文章讲清了这套双路暴露的机制、`BucketFactor` 与 `MaxBucketNumber` 两个默认值为什么这么取、PromQL 查询写法要怎么改，以及迁移期间最容易踩的那个坑。

---

我很高兴地宣布，Kubernetes 指标的 native histogram 支持已晋升为 Beta，并在 Kubernetes v1.37 中默认启用！

*Native histogram*（最初作为 Alpha 在 Kubernetes v1.36 中通过 [KEP-5808](https://www.kubernetes.dev/resources/keps/5808/) 引入）为 Kubernetes 指标带来了高分辨率、低基数的可观测性。通过采用 [Prometheus Native Histograms](https://prometheus.io/docs/specs/native_histograms/)，Kubernetes 组件现在能以高得多的精度暴露延迟与耗时指标，同时显著降低遥测存储与抓取开销。

## 为什么要超越经典直方图？

自 Kubernetes 可观测性诞生之初，耗时与延迟指标（例如 API server 请求延迟或调度耗时）就一直依赖**经典 Prometheus 直方图**。

经典直方图要求指标作者定义一组静态的累积桶边界（`le` label），例如 `0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10`。这种做法虽然熟悉，却带来三大难题：

1. **猜桶边界的游戏**：如果工作负载的延迟分布发生变化，例如整体下移到微秒量级，或者出现了超出最高桶的长尾延迟，直方图就失去了可见性。预先指定桶边界，等于要求在观测之前就知道分布长什么样。
2. **高基数与存储成本**：在经典直方图里，每个桶边界都会被导出成一条独立的时间序列（`_bucket{le="..."}`）。一个 10 桶的直方图配上多个 label，时间序列数量就会乘以 10，从而增加 Prometheus 的内存消耗、推高时间序列数据库（TSDB）的存储成本。
3. **分位数的插值误差**：用 `histogram_quantile()` 计算百分位数依赖静态桶边界之间的线性插值。当桶跨度很粗时，分位数计算会带有显著的估计误差。

## 什么是 Prometheus native histogram？

[Prometheus Native Histograms](https://prometheus.io/docs/specs/native_histograms/) 用**动态的指数桶**取代用户自定义的静态桶。

native histogram 不再为每一个桶边界导出一条独立时间序列，而是把整条直方图存储为**单条时间序列**，其中包含一套丰富的结构：正负 span、零阈值（zero threshold）以及指数缩放因子。

- **自动获得高分辨率**：指数桶能动态适配任意数值范围——从纳秒到小时——无需预先配置桶边界。
- **时间序列最多减少约 90%**：通过把桶合并成单条时间序列内的结构化 span，抓取与存储开销大幅下降。
- **准确的分位数计算**：在整个观测区间内，分位数计算都带有数学上的误差上界（默认配置下最坏情况相对误差约 5%）。

两者在序列数量与精度来源上的根本差异如下：

{{< figure src="/images/posts/kubernetes/765-kubernetes-v1-37-native-histograms-beta/01-classic-vs-native.svg" caption="classic histogram 用固定 le 边界换「可预测」，代价是每桶一条序列与插值误差；native histogram 把桶结构收进一条序列的 schema / span 里，桶边界随观测范围自适应。" >}}

## native histogram 在 Kubernetes 中如何工作

在 Kubernetes 中，native histogram 支持直接实现在共享的指标子系统（`k8s.io/component-base/metrics`）内部。

下图展示了 native histogram 指标在 Kubernetes 各组件中被处理与暴露的过程。

{{< figure src="/images/posts/kubernetes/765-kubernetes-v1-37-native-histograms-beta/02-dual-exposition.svg" caption="component-base/metrics 是所有组件共用的 histogram 实现：指标记录一次观测后，同一个载荷里既保留 classic bucket（供 text 抓取），也带上 native span（供 Protobuf 抓取）。" >}}

### 1. 双路暴露，零破坏性变更

KEP-5808 的一项核心设计要求是**对现有可观测性栈零干扰**。当 `NativeHistograms` 特性门控开启时，Kubernetes 组件采用**双路暴露**（dual exposition）：

- **classic 桶（`h.Bucket`）** 仍与 native span 一并导出。依赖传统 text 抓取或经典桶 label 的现有 Prometheus 服务器、仪表盘和告警规则，都可以不做任何修改继续工作。
- **native span（`h.Schema`、`h.PositiveSpan`）** 被包含在同一份 Protobuf 载荷中，供能理解 native histogram 的采集端使用。

### 2. 调优过的默认指数配置

当 `NativeHistograms` 开启时，`k8s.io/component-base/metrics` 包会自动对所有 histogram 指标套用标准化的指数选项：

- **`BucketFactor: 1.1`**：把指数桶配置为每个桶最多比前一个宽 10%。这保证了分位数计算在最坏情况下的相对误差被数学上限制在约 5% 以内，无论一次操作耗时 1 毫秒还是 10 秒。
- **`MaxBucketNumber: 160`**：把每个直方图的桶数量上限设为 160。这一限制遵循 OpenTelemetry SDK 对 base-2 指数直方图聚合的建议，即使面对极端离群分布也能保护组件内存占用。

### 3. 广泛的组件支持

由于 native histogram 被集成进 `component-base/metrics`，所有主要的 Kubernetes 控制平面与节点组件都自动继承了这项支持，包括：

- **`kube-apiserver`**（例如 `apiserver_request_duration_seconds`、认证 / 授权指标、校验延迟）
- **`kube-scheduler`**（例如 `scheduler_plugin_execution_duration_seconds`、`scheduler_scheduling_algorithm_duration_seconds`）
- **`kubelet`**（节点级容器运行时与 Pod 生命周期指标）
- **`kube-controller-manager`** 与 **`kube-proxy`**

## 如何抓取 native histogram

最简单的答案：升级到 Kubernetes v1.37，它就能用。

由于 Kubernetes v1.37 默认启用 `NativeHistograms`，你的集群已经在输出双路暴露的指标了。至于如何配置 Prometheus 来抓取 native histogram，取决于你的 Prometheus 版本：

### 1. 按版本区分的 Prometheus 抓取配置

- **Prometheus 3.0+（推荐）**：在 `scrape_configs` 中使用按 job 的显式配置，而不是全局参数（全局 `--enable-feature=native-histograms` 参数在 Prometheus 3.9+ 已废弃）：

  ```
  scrape_configs:
    - job_name: 'kubernetes-apiservers'
      scrape_native_histograms: true
      always_scrape_classic_histograms: true  # Recommended during transition
  ```

  你必须阅读 Native Histograms 文档中[迁移仪表盘与告警](/docs/reference/instrumentation/native-histograms/#migrating-dashboards-and-alerts)一节的注意事项。概括来说：在过渡期内始终设置 `always_scrape_classic_histograms: true`。没有这个设置，Prometheus 将只接收 native 格式，并**停止接收**经典的 `_bucket`、`_count` 和 `_sum` 序列。设置 `always_scrape_classic_histograms: true` 可以确保现有仪表盘（`histogram_quantile(..._bucket...)`）和告警在你完成迁移之前继续工作。
- **Prometheus 2.40 – 2.x**：通过启动参数全局启用 Native Histograms：

  ```
  prometheus --enable-feature=native-histograms
  ```

  注意，在 Prometheus 2.x 中，这对所有抓取目标是「全有或全无」的开关。

### 2. 验证 Protobuf 双路暴露

标准的 Prometheus text 抓取（`application/openmetrics-text` 或纯文本格式）只会传输 classic 桶。当启用 `scrape_native_histograms` 时，Prometheus 会自动与 Kubernetes 端点协商**Protobuf 格式**。

你可以用 `curl` 指定 Protobuf 的 `Accept` header，验证某个 Kubernetes 组件正在导出 native histogram。例如：

```
## THIS IS NOT SECURE. ONLY DO THIS IN A TEST CONTEXT.
curl --insecure \
  -H "Accept: application/vnd.google.protobuf;proto=io.prometheus.client.MetricFamily;encoding=delimited" \
  --header "Authorization: Bearer $(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" \
  https://localhost:6443/metrics
```

解码后，histogram 指标（如 `apiserver_request_duration_seconds`）对应的 `MetricFamily` 会同时包含传统的 `bucket` 条目，以及已填充的 `schema` / `positive_span` 字段。

## 在 PromQL 中查询 native histogram

一旦 native histogram 被摄入 Prometheus，你就可以用标准的 PromQL 直方图函数查询它们，不再需要静态 `le` 桶 label 或 `_bucket` 后缀：

```
# 1. Calculating P99 latency for a single target:
# Classic histogram (requires _bucket suffix):
histogram_quantile(0.99, rate(apiserver_request_duration_seconds_bucket[5m]))

# Native histogram (operates directly on the metric name):
histogram_quantile(0.99, rate(apiserver_request_duration_seconds[5m]))

# 2. Aggregating across multiple instances (e.g., all API servers):
# Classic histogram (requires sum by (le) to preserve bucket boundaries):
histogram_quantile(0.99, sum by (le) (rate(apiserver_request_duration_seconds_bucket[5m])))

# Native histogram (no grouping by le required!):
histogram_quantile(0.99, sum(rate(apiserver_request_duration_seconds[5m])))
```

使用 native histogram 时，`histogram_quantile()` 这类函数直接作用在时间序列内部的动态指数 span 上，能产出高度准确的分位数，不再有静态桶插值误差。

关于在 PromQL 中查询 Native Histograms 的官方文档，参见：

- [PromQL `histogram_quantile` 文档](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile)
- [PromQL `histogram_fraction` 文档](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_fraction)
- [PromQL `histogram_sum` 文档](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_count-and-histogram_sum)
- [PromQL `histogram_count` 文档](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_count-and-histogram_sum)
- [PromQL `histogram_count` 文档](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_count)
- [PromQL `histogram_stddev` 与 `histogram_stdvar` 文档](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_stddev-and-histogram_stdvar)

## 仪表盘迁移与回退策略

### 推荐的迁移流程

为了在不破坏现有告警与仪表盘的前提下，把监控基础设施安全地过渡到 Native Histograms，我推荐一个四步迁移流程：

1. **同时启用两种格式**：在 Prometheus 3.x 的抓取配置里同时设置 `scrape_native_histograms: true` 和 `always_scrape_classic_histograms: true`，让两种格式在过渡期间都被安全采集。
2. **迁移查询**：把 Grafana 仪表盘和 Prometheus 告警规则里的经典分位数查询（`histogram_quantile(..._bucket...)`）改为 native histogram 查询（`histogram_quantile(...)`），并把对经典 `_count`、`_sum` 序列的引用替换为 `histogram_count(...)` 与 `histogram_sum(...)`。
3. **在预发 / 生产验证**：确认所有仪表盘与 SLO 告警在使用新的 native histogram 查询后都能正确触发并正确绘图。
4. **释放约 10 倍的存储节省**：迁移完成后，把 `always_scrape_classic_histograms` 设为 `false`。Prometheus 将停止摄入静态的 `_bucket`、`_count`、`_sum` 时间序列，让你的直方图序列数量最多减少 90%！

### 退出与回退的灵活性

由于 native histogram 是双路暴露的，从采集端视角看，使用它完全是可选的：

- **采集端即时回退**：如果需要停止摄入 native histogram，只需在 Prometheus 的 job 配置里设置 `scrape_native_histograms: false`。无需重启 Kubernetes，Prometheus 会立即恢复只抓取 classic 格式，不会丢数据。
- **组件特性门控回退**：管理员也可以用 `--feature-gates=NativeHistograms=false` 在 Kubernetes 组件上关闭该特性门控（需要重启组件）。

> 💡 **译注**：这里容易混淆的是「Kubernetes 侧」和「Prometheus 侧」两个独立开关。Kubernetes v1.37 默认就在导出两种格式，关不关组件门控只决定服务端还发不发 native span；而 `scrape_native_histograms` 决定 Prometheus 要不要费力去协商 Protobuf 并解析它。所以「想省事但先不迁移查询」的最优组合是：Kubernetes 侧保持默认，Prometheus 侧只开 `always_scrape_classic_histograms: true`，等仪表盘改完再打开 native 抓取。反过来，先开 native 抓取却没保留 classic 格式，会让所有 `_bucket` 查询立刻变成空结果——这正是上一步反复强调那个设置的原因。

## 下一步与参与方式

随着 native histogram 在未来 Kubernetes 版本中向 General Availability（GA）推进，SIG Instrumentation 将继续评估生态就绪度、性能特征，以及在 native histogram 被监控社区广泛采用之后、最终弃用静态 classic 桶的长期计划。

- 阅读 [KEP-5808 页面](https://www.kubernetes.dev/resources/keps/5808/)或 [KEP GitHub issue](https://kep.k8s.io/5808) 了解更多。
- 阅读 [Prometheus Native Histograms 规范](https://prometheus.io/docs/specs/native_histograms/)与 [PromQL 查询函数文档](https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile)。
- 在 Slack 的 **#sig-instrumentation** 频道参与 [SIG Instrumentation](https://github.com/kubernetes/community/tree/main/sig-instrumentation) 的讨论，或参加每周的 SIG 例会。

## 致谢

衷心感谢 **SIG Instrumentation** 的贡献者以及各组件 owner，他们共同参与了 Kubernetes 中 native histogram 的设计、实现、测试与评审！

---

## 总结

- **升级即可得**：v1.37 默认开启 `NativeHistograms`，控制平面和节点组件一并继承，不需要逐个组件配置。
- **兼容性靠双路暴露**：classic bucket 与 native span 同载荷下发，旧仪表盘不改也能跑；真正的破坏性动作发生在抓取端关掉 classic 格式那一刻，而不是在升级 Kubernetes 时。
- **精度提升来自指数桶**：`BucketFactor: 1.1` 把最坏情况相对误差约束在约 5%，且这个保证与耗时量级无关——纳秒级和秒级操作同样成立。
- **成本下降来自序列收敛**：`MaxBucketNumber: 160` 限制了单条直方图的桶数上限，加上「整条直方图一条序列」，序列数量最多减少约 90%，TSDB 压力直接受益。
- **迁移顺序不能反**：先双抓 → 再改查询 → 验证 → 最后才停 classic。反过来做会让所有 `..._bucket` 查询立刻失效，而告警往往在几小时后才暴露出来。
- **回退成本很低**：抓取端改一行配置即时生效，不需要重启集群；这也是可以在生产上先小范围试点、再推广的底气。
