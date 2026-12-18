# VictoriaMetrics 异常检测：2024 Q3 有什么新东西？

> 原文标题：VictoriaMetrics Anomaly Detection: What's New in Q3 2024?
> 原文链接：https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2024-q3/
> 发布日期：2024-11-11

---


## 核心要点

- Online 模型在 v1.15.0 引入，支持增量更新，从而无需频繁重训就能持续适应
- 并顺带包含 Q4 初期内容，以配合发布节奏的略微调整——既然这样，何不顺势利用一下？
- Q3 我们发布了 v1.13.3 到 v1.18.0 之间的版本
- 说明一下，v1.16.0 到 v1.18.0 实际上是 2024 年 10 月发布的，技术上属于 Q4
- 上一篇：H1'24 更新

## 导读

本文延续我们的季度 **"What's New"** 系列，向更广泛的读者介绍 [VictoriaMetrics Anomaly Detection](https://victoriametrics.com/products/enterprise/anomaly-detection/)（简称 `vmanomaly`）的最新特性与改进。本篇覆盖 2024 Q3 的进展，并顺带包含 Q4 初期内容，以配合发布节奏的略微调整——既然这样，何不顺势利用一下？（全文分 7 个小节展开。）

---

敬请关注后续关于[异常检测](https://victoriametrics.com/blog/tags/anomaly-detection/)的内容。

**系列文章：**

- 上一篇：[H1'24 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2024-q1-2/)
- **H2'24 更新——你正在读**
- 下一篇：[2025 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2025/)

## 发布版本

Q3 我们发布了 [v1.13.3](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1133) 到 [v1.18.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1180) 之间的版本。说明一下，[v1.16.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1160) 到 [v1.18.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1180) 实际上是 2024 年 10 月发布的，技术上属于 Q4。这些版本带来了：

- 多核实例上读取、数据处理与模型拟合的性能提升，CPU 核数越多加速越接近线性。
- 资源高效的 online 模型，通过在 `infer` 阶段观察新数据不断自我更新来适应变化，免除显式重训的需要。
- 磁盘数据 dump 模式，为资源密集的部署提供 RAM 与速度之间的权衡。
- 通过新的 reader 配置改进大输入数据的处理，避免触达 `search.maxPointsPerTimeseries` 或 `search.maxQueryDuration` 这类服务端上限。
- 若干新特性，包括 vmanomaly 各组件的 mTLS 支持，以及跨 VictoriaMetrics 集群的 `multitenant` 查询支持。
- 为多变量模型新增 `groupby` 参数，实现更贴合上下文的异常检测。

这些变更的详细说明可通过[目录](#目录)导航查看。

我们还完善了[文档](https://docs.victoriametrics.com/anomaly-detection/)，包括 [FAQ](https://docs.victoriametrics.com/anomaly-detection/faq/) 页面新增的章节：[处理时区](https://docs.victoriametrics.com/anomaly-detection/faq/#handling-timezones)、[资源消耗](https://docs.victoriametrics.com/anomaly-detection/faq/#resource-consumption-of-vmanomaly)、[处理大查询](https://docs.victoriametrics.com/anomaly-detection/faq/#handling-large-queries-in-vmanomaly) 以及[用 online 模型优化资源](https://docs.victoriametrics.com/anomaly-detection/faq/#online-models)。我们还在 [QuickStart 指南](https://docs.victoriametrics.com/anomaly-detection/quickstart/)里补了新细节，尤其是[命令行参数](https://docs.victoriametrics.com/anomaly-detection/quickstart/#command-line-arguments)一节。

此外，我们重新设计了[自监控](https://docs.victoriametrics.com/anomaly-detection/components/monitoring/)页面，让它更清晰、更易导航。现在它同时包含 [vmanomaly 产生的指标](https://docs.victoriametrics.com/anomaly-detection/components/monitoring/#metrics-generated-by-vmanomaly)与[产生的日志](https://docs.victoriametrics.com/anomaly-detection/components/monitoring/#logs-generated-by-vmanomaly)两节，并按不同阶段分组。

下面我们一起看看这些变化对用户意味着什么。

## 目录

- [Online 模型](#online-模型)
- [VmReader 的改进](#vmreader-的改进)
- [多变量模型的 GroupBy](#多变量模型的-groupby)
- [时区支持](#处理时区)
- [mTLS 保护](#mtls-保护)

## Online 模型

Online 模型在 [v1.15.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1150) 引入，支持增量更新，从而无需频繁重训就能持续适应。传统[离线模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#offline-models)依赖周期性的重度重训（`fit`），而 online 模型在每次 `infer` 阶段做增量调整，哪怕只有一个数据点。

### 关键收益：

- **降低资源消耗**：online 模型在 `fit` 阶段所需数据显著减少，压平了资源峰值，减轻 VictoriaMetrics 的负担。这带来内存与计算资源更高效的利用。
- **适应性**：这类模型能随数据模式变化调整，无需等待下一轮重训即可提供更快、更准确的异常检测。
- **更低的运维成本**：通过处理更小的数据块、降低训练负载，online 模型有助于压缩内存占用与运维开销，让整条异常检测流水线更可扩展。

想了解 online 模型如何工作以及相比离线模型的优势，请参阅 [online 模型文档](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-models)与 [FAQ 章节](https://docs.victoriametrics.com/anomaly-detection/faq/#online-models)。

[返回目录](#目录)

---

## VmReader 的改进

**性能**：我们优化了读取、数据处理与模型拟合阶段，在多核实例上提供接近线性的加速。这意味着 CPU 核数越多，操作越快，代价是 RAM 用量略有增加。

**磁盘数据模式**：引入了磁盘数据 dump 模式，为资源密集的场景降低 RAM 占用。这对包含多个大结果查询、或在 [scheduler](https://docs.victoriametrics.com/anomaly-detection/components/scheduler/#periodic-scheduler) 中使用较长 `fit_window` 参数的配置尤其有用。该特性把数据存到主机文件系统上，让 fit 操作期间的内存使用更有效率。详细配置与示例参见[这一节](https://docs.victoriametrics.com/anomaly-detection/faq/#on-disk-mode)。

**按查询配置**：从 [v1.13.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1130) 起，`VmReader` 支持灵活的按查询配置，允许用户自定义数据粒度（`step`）、有效数据范围（`data_range`）、本地时区（`tz`），以及针对较长查询的数据切分策略（`max_points_per_query`）。

旧配置格式：

```
# other config sections ...
reader:
  class: 'vm'
  datasource_url: 'http://localhost:8428'  # source victoriametrics/prometheus
  sampling_period: "10s"  # set it <= min(infer_every) in schedulers section
  queries:
    # old format {query_alias: query_expr}, prior to 1.13, will be converted to a new format automatically
    vmb: 'avg(vm_blocks)'
```

会被自动转换成新格式，并为缺失字段填入向后兼容的默认值，同时日志里给出警告：

```
Deprecated format for queries is used {query_alias: expression}. (<=1.13.0). Converting to new format with backward-compatible defaults for missing fields.
```

```
# other config sections ...
reader:
  class: 'vm'
  datasource_url: 'http://localhost:8428'  # source victoriametrics/prometheus
  sampling_period: '10s'
  queries:
    # old format {query_alias: query_expr}, prior to 1.13, will be converted to a new format automatically
    vmb:
      expr: 'avg(vm_blocks)'  # initial MetricsQL expression
      step: '10s'  # individual step for this query, will be filled with `sampling_period` from the root level
      data_range: ['-inf', 'inf']  # by default, no constraints applied on data range
      tz: 'UTC'  # by default, tz-free data is used throughout the model lifecycle
      # new query-level arguments will be added in backward-compatible way in future releases
```

更多信息参见[按查询参数](https://docs.victoriametrics.com/anomaly-detection/components/reader/#per-query-parameters)文档。

**处理大查询**：为了更好地管理大查询，我们新增了 `max_points_per_query` 参数，可全局配置或按查询配置（[详见此处](https://docs.victoriametrics.com/anomaly-detection/components/reader/#per-query-parameters)）。该特性让 `vmanomaly` 把较长的 `fit_window` 查询切成更小的块，绕过 `search.maxQueryDuration` 这类限制——它把负载分散到更小的子查询上，随后在 `vmanomaly` 内聚合成单一结果。这既避免查询超时，又保证数据处理更顺畅。示例见[处理大查询 FAQ 章节](https://docs.victoriametrics.com/anomaly-detection/faq/#handling-large-queries-in-vmanomaly)。

**时区感知**：为改善季节性建模，尤其是在 DST 切换期间，我们给 `VmReader` 增加了时区感知能力。新的 `tz` 参数允许精确的时区管理，可在全局与按查询两级使用（[见按查询参数](https://docs.victoriametrics.com/anomaly-detection/components/reader/#per-query-parameters)）。更多信息（比如哪些模型能从中受益、示例配置）见下文[处理时区](#处理时区)一节。

**多租户查询支持**：我们为 `tenant_id` 参数新增了 `multitenant` 取值支持，从而能在 [VictoriaMetrics 集群](https://docs.victoriametrics.com/cluster-victoriametrics/)中跨多个租户查询。该特性从 [v1.104.0](https://docs.victoriametrics.com/cluster-victoriametrics/#multitenancy-via-labels) 起可用，既适用于通过 [VmReader](https://docs.victoriametrics.com/anomaly-detection/components/reader#vm-reader) 从 `vmselect` 读输入数据，也适用于通过 [VmWriter](https://docs.victoriametrics.com/anomaly-detection/components/writer#vm-writer) 向 `vminsert` 写结果。更多细节参见组件文档中 `tenant_id` 的说明。

[返回目录](#目录)

---

## 多变量模型的 GroupBy

从 [v1.16.0](https://docs.victoriametrics.com/anomaly-detection/changelog#v1160) 起，[多变量模型](https://docs.victoriametrics.com/anomaly-detection/components/models/#multivariate-models)获得了用新参数 `groupby` 对输入数据做逻辑分组的能力。

### GroupBy 之前的问题

此前，多变量模型要么作用于高层聚合查询（例如 `by ()`），产生单一的全局异常检测画像；要么在使用时不区分不同的逻辑实体（例如 `country`、`instance`）。这种方式有明显局限：

- **处理时间更长**：把所有实体混在一起增加了数据量，导致处理时间变长。
- **异常检测质量下降**：把不同逻辑实体的数据合在一起，往往因信号混叠与[维度灾难](https://en.wikipedia.org/wiki/Curse_of_dimensionality)导致模型性能下降。

### 解决方案：`groupby` 参数

新的 `groupby` 参数（`list[string]`）让用户在多变量模型内部做逻辑分组。一旦指定，**就会为 `groupby` 列中每个唯一标签值组合训练一个独立模型**。这提供了更精确、更贴合上下文的异常检测，同时改善处理效率与检测准确度。

### 用法示例

设想你要在机器级别做多变量异常检测，避免不同主机之间互相干扰。可以用 `groupby: [host]` 确保每台主机都有自己专属的异常检测模型，从而提升每个实体的检测质量。以下是示例配置：

```
# other config sections ...
reader:
  # other reader params ...
  # assume there are M unique hosts identified by the `host` label
  queries:
    # returns one time series for each CPU mode per host, total = N*M time series
    cpu: sum(rate(node_cpu_seconds_total[5m])) by (host, mode)
    # returns one time series per host, total = M time series
    ram: | 
      (
       (node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) 
       / node_memory_MemTotal_bytes
      ) * 100 by (host)
    # returns one time series per host for both network receive and transmit data, total = M time series
    network: |
      sum(rate(node_network_receive_bytes_total[5m])) by (host) 
      + sum(rate(node_network_transmit_bytes_total[5m])) by (host)

models:
  iforest: # alias for the model
    class: isolation_forest_multivariate
    contamination: 0.01
    # the multivariate model can be trained on 2+ time series returned by 1+ queries
    queries: [cpu, ram, network]
    # train a distinct model for each unique value found in the `host` label
    # a total of M models will be trained, one for each host
    groupby: [host]
```

[返回目录](#目录)

---

## 处理时区

从 [v1.18.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1180) 起，`vmanomaly` 通过 `tz` 参数支持时区感知的异常检测。这个特性对依赖季节性的模型至关重要，比如 [`ProphetModel`](https://docs.victoriametrics.com/anomaly-detection/components/models/#prophet) 与 [`OnlineQuantileModel`](https://docs.victoriametrics.com/anomaly-detection/components/models/#online-seasonal-quantile)。

季节性模式会被时区偏移打乱，尤其是在夏令时（DST）切换这类事件期间。若不正确处理，这些变化会因季节周期错位而导致异常预测不准确。`tz` 参数确保模型通过维持一致的周期模式，即使在时间偏移发生时也能继续准确运行。

### 可视化示例

考虑一个简单的季节性例子：每天在本地时间午夜重置（例如某个资源用量计数器清零）。在 DST 变化期间——比如 `Australia/Sydney` 从 1:59 AM 跳到 3:00 AM——一个不懂时区的模型仍会把连续的数据点当作没有发生时间调整。这会错误地把学到的季节模式套用到「2 AM」的数据点上，导致预测（`yhat` 线）发生偏移，并一直持续到下一次 DST 反转。

相反，时区感知的模型能识别 DST 变化并正确调整季节模式，使预测与本地时间对齐，从而输出准确、`yhat` 不再偏移。

### 设置时区感知

1. **全局设置**：在 [`reader`](https://docs.victoriametrics.com/anomaly-detection/components/reader#vm-reader) 一节全局设置 `tz`，对所有查询生效。
2. **按查询覆盖**：在[查询级别](https://docs.victoriametrics.com/anomaly-detection/components/reader/#per-query-parameters)指定 `tz`，覆盖全局设置。

这种灵活性让用户能控制时区如何应用，确保季节周期与本地时间正确对齐，提升模型在 DST 等切换期间的可靠性。

**示例配置：**

```
reader:
  datasource_url: 'your_victoriametrics_url'
  tz: 'America/New_York'  # global setting for all queries
  queries:
    your_query:
      expr: 'avg(your_metric)'
      tz: 'Europe/London'  # per-query override
models:
  seasonal_model:
    class: 'prophet'
    queries: ['your_query']
    # other model params ...
```

[返回目录](#目录)

---

## mTLS 保护

从 [v1.16.3](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1163) 起，`vmanomaly` 支持[双向 TLS（mTLS）](https://en.wikipedia.org/wiki/Mutual_authentication)，以确保其各组件之间的安全通信——比如 [VmReader](https://docs.victoriametrics.com/anomaly-detection/components/reader/#vm-reader)、[VmWriter](https://docs.victoriametrics.com/anomaly-detection/components/writer/#vm-writer) 与 [Monitoring/Push](https://docs.victoriametrics.com/anomaly-detection/components/monitoring/#push-config-parameters)。

mTLS 让客户端与服务端用证书互相认证，从而增强安全性，确保只有被授权的实体才能与启用了 mTLS 的 [VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/#mtls-protection) 通信。

要在 `vmanomaly` 中配置 mTLS，可以使用以下参数：

- `verify_tls`：指定用于 TLS 校验的 CA bundle，或设为 `True` 以使用系统默认证书存储。
- `tls_cert_file`：用于认证的客户端证书路径。
- `tls_key_file`：客户端证书密钥路径。

下面是启用自定义证书 mTLS 的示例：

```
reader:
  class: "vm"
  datasource_url: "https://your-victoriametrics-instance-with-mtls"
  queries:
    vm_blocks_example:
      expr: 'avg(rate(vm_blocks[5m]))'
      step: 30s
  sampling_period: 30s
  verify_tls: "path/to/ca.crt"  # path to CA bundle for TLS verification
  tls_cert_file: "path/to/client.crt"  # path to the client certificate
  tls_key_file:  "path/to/client.key"  # path to the client certificate key
    # additional reader parameters ...

# other config sections, like models, schedulers, writer, ...
```

[返回目录](#目录)

---

```
   vmanomaly 的数据流与各组件配置项

   ┌───────────────────────────────────────────────────────────┐
   │ scheduler（周期触发，fit_window / infer_every）            │
   └───────────────┬───────────────────────────────────────────┘
                   │ 每轮触发
                   ▼
   ┌───────────────────────────────┐    MetricsQL 查询
   │ VmReader                      │──────────────────▶ vmselect
   │  · step / data_range / tz     │◀────────────────── 时间序列
   │  · max_points_per_query（切分）│
   │  · tenant_id: multitenant     │
   │  · verify_tls / tls_cert_file │  ← mTLS
   └───────────────┬───────────────┘
                   │ 数据（可落盘：on-disk mode）
                   ▼
   ┌───────────────────────────────┐
   │ model                         │
   │  · 离线：周期性 fit（重）      │
   │  · online：每个 infer 增量更新 │
   │  · 多变量 + groupby: [host]   │
   │    → 每个 host 一套独立模型    │
   └───────────────┬───────────────┘
                   │ 异常分数 / yhat
                   ▼
   ┌───────────────────────────────┐
   │ VmWriter ─────────────────────┼──▶ vminsert（写回指标）
   └───────────────────────────────┘
```

上图把本次发布的几项改动落在流水线的具体位置上：`tz`/`step`/`max_points_per_query` 属于 Reader 侧，`groupby` 属于 Model 侧，mTLS 贯穿 Reader/Writer/Monitoring 三条对外连接。

```
   离线模型 vs Online 模型

   离线（offline）                       Online
   fit_window = 7d                      fit_window 很短
   ┌──────────┐                         ┌──────────┐
   │ 攒 7 天   │  峰值内存高             │ 少量初始  │  峰值内存低
   │ 数据 fit  │                         │ 数据 fit │
   └────┬─────┘                         └────┬─────┘
        │ infer × N                          │ infer → 顺带更新模型状态
        │                                    │ infer → 顺带更新模型状态
        │ （模型冻结不动）                    │ infer → 顺带更新模型状态
        ▼                                    ▼
   下一个周期重新 fit（重）              永不显式重训，随数据漂移
```

上图对比两者的资源曲线：离线模型是「尖峰 + 平台」，online 模型是持续的低水位增量更新。

> 💡 **译注**：`groupby: [host]` 的效果是「按标签值组合分别建模」，模型数量等于该标签的基数（cardinality）。所以如果 `host` 有 5 万个取值，就会训练 5 万个 `isolation_forest_multivariate` 实例——资源消耗随基数线性增长，这是使用前必须估算的。另注意 `tz` 只影响季节性模型对「本地时间」的理解，不会改变数据本身的时间戳。

---

想试试 [**VictoriaMetrics Anomaly Detection**](https://victoriametrics.com/products/enterprise/anomaly-detection) 如何增强你的监控吗？在[此处](https://victoriametrics.com/products/enterprise/trial/)申请试用，或[联系我们](https://victoriametrics.com/contact-us/)咨询任何问题。

- [anomaly detection](https://victoriametrics.com/blog/tags/anomaly-detection/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [product updates](https://victoriametrics.com/blog/tags/product-updates/)
- [timeseries](https://victoriametrics.com/blog/tags/timeseries/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)

---

## 总结

**关键结论**

- Online 模型在 v1.15.0 引入，支持增量更新，从而无需频繁重训就能持续适应
- 并顺带包含 Q4 初期内容，以配合发布节奏的略微调整——既然这样，何不顺势利用一下？
- Q3 我们发布了 v1.13.3 到 v1.18.0 之间的版本

**行文脉络**

- 发布版本
- 目录
- Online 模型
- VmReader 的改进
- 多变量模型的 GroupBy
- 处理时区
- mTLS 保护

*（本段由正文结构与核心要点自动整理。）*
