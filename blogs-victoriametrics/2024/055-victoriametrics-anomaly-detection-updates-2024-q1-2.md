# VictoriaMetrics 异常检测：2024 上半年有什么新东西？

> 原文标题：VictoriaMetrics Anomaly Detection: What's New in H1 2024?
> 原文链接：https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2024-q1-2/
> 发布日期：2024-07-17

---


## 核心要点

- 偏差未超过 min_dev_from_expected：|y - yhat| <= 50ms
- (+) 偏差超过 min_dev_from_expected：|y - yhat| 50ms
- (-) 偏差未超过 min_dev_from_expected：|y - yhat| <= 50ms
- 在 2024 年上半年，我们发布了从 v1.8.0 到 v1.13.3 的多个版本，引入了
- 为进一步提升 vmanomaly 的易用性，我们引入了新的 preset 模式，从 v1.13.0 起可用

## 导读

通过这篇博文，我们很高兴推出季度性的 **「What's New」** 系列，向更广泛的读者介绍 [VictoriaMetrics Anomaly Detection](https://victoriametrics.com/products/enterprise/anomaly-detection/index.html)（简称 `vmanomaly`）的最新特性与改进。这第一篇将同时覆盖 *2024 年的 Q1 与 Q2*。（全文分 8 个小节展开。）

---

敬请期待后续关于[异常检测](https://victoriametrics.com/blog/tags/anomaly-detection/)的内容。

**系列文章：**

- **H1'24 更新——你正在读这篇**
- 下一篇：[H2'24 更新](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-updates-2024-q3/)

## 版本发布

在 2024 年上半年，我们发布了从 [v1.8.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v180) 到 [v1.13.3](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1133) 的多个版本，引入了：

- 一种用于解决孤立可观测性任务的新模式（即所谓的 [presets](https://docs.victoriametrics.com/anomaly-detection/presets/)，例如针对 `node-exporter` 产出的指标）。
- 新模型，例如 [MAD](https://docs.victoriametrics.com/anomaly-detection/components/models/#mad-median-absolute-deviation) 与 [AutoTuned](https://docs.victoriametrics.com/anomaly-detection/components/models/#autotuned)，以拓宽用例覆盖面，并为机器学习知识有限的用户简化模型使用。
- 领域相关的参数，例如 [`detection_direction`](https://docs.victoriametrics.com/anomaly-detection/components/models/#detection-direction) 与 [`min_dev_from_expected`](https://docs.victoriametrics.com/anomaly-detection/components/models/#minimal-deviation-from-expected)，可对异常检测模型做细致调优，以减少[假阳性](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#false-positive)并更好地契合具体业务需求。
- 一种让异常检测模型在 `fit` 阶段之后转储到宿主机文件系统（而非留在内存中）的模式。资源密集型配置（大量模型、大量指标、更大的 [`fit_window` 参数](https://docs.victoriametrics.com/anomaly-detection/components/scheduler/#periodic-scheduler-config-example)）和/或会保存拟合数据的第三方模型（如 [ProphetModel](https://docs.victoriametrics.com/anomaly-detection/components/models/#prophet) 或 [HoltWinters](https://docs.victoriametrics.com/anomaly-detection/components/models/#holt-winters)）将大幅降低 RAM 消耗，代价是 `infer` 稍慢。
- 增强对[多模型](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1100)、[多 scheduler](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1110) 与[多查询](https://docs.victoriametrics.com/anomaly-detection/components/models/#queries)配置的支持，从而支持更灵活、更节省资源的部署方式。

我们也改进了[文档](https://docs.victoriametrics.com/anomaly-detection/)，包括新增 [FAQ](https://docs.victoriametrics.com/anomaly-detection/faq/)、[QuickStart](https://docs.victoriametrics.com/anomaly-detection/quickstart/) 与 [Presets](https://docs.victoriametrics.com/anomaly-detection/presets/) 页面。

下面我们就来探讨这些变化对用户意味着什么。

## 目录

- [用 Presets 简化可观测性](#用-presets-简化可观测性)
- [新增可用模型](#新增可用模型)
- [用 AutoTuned 简化模型调优](#用-autotuned-简化模型调优)
- [用领域知识精细调整异常检测](#用领域知识精细调整异常检测)
- [更好的资源管理](#更好的资源管理)
- [灵活的配置](#灵活的配置)

## 用 Presets 简化可观测性

为进一步提升 `vmanomaly` 的易用性，我们引入了新的 **preset 模式**，从 [v1.13.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1130) 起可用。该模式可以对广为人知的指标做更简单的配置与异常检测，例如 [`node_exporter`](https://github.com/prometheus/node_exporter) 产出的那些指标——它们通常很难用基于静态阈值的告警规则来监控。

这种做法代表着一种范式转变：从关注**原始指标值**的传统[基于静态阈值的告警规则](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#rule-based-alerting)，转向基于 [`anomaly_scores`](https://docs.victoriametrics.com/anomaly-detection/faq/#what-is-anomaly-score) 的静态规则。anomaly score 提供了一个一致、默认的阈值，该阈值随时间保持稳定，并会根据趋势、季节性与数据量级自动调整，因此减少了维护所需的工程投入。这些分数由[我们的机器学习模型](https://docs.victoriametrics.com/anomaly-detection/components/models)产出，模型会在不同时间窗口上定期重新训练，以确保告警保持时效性并能响应不断变化的数据模式。

此外，preset 模式**将用户输入降到最低**。你只需在[配置文件](https://docs.victoriametrics.com/anomaly-detection/components/)的 [`reader`](https://docs.victoriametrics.com/anomaly-detection/components/reader/) 与 [`writer`](https://docs.victoriametrics.com/anomaly-detection/components/writer/) 部分指定 preset 名称与数据源，就能配置 `vmanomaly`。其他所有参数都是预配置好的。作为 preset 的一部分，你还能获得额外的[资产](https://github.com/VictoriaMetrics/VictoriaMetrics/tree/master/deployment/docker/vmanomaly/vmanomaly-node-exporter-preset)，例如 Grafana Dashboard、告警规则与指南：

关于其配置、告警规则与 dashboard，请参见当前的 [node-exporter preset 指南](https://docs.victoriametrics.com/anomaly-detection/presets/#node-exporter)。

启用 `node-exporter` preset 的示例配置：

```
preset: "node-exporter"
reader:
  datasource_url: "http://victoriametrics:8428/" # your datasource URL
  # tenant_id: '0:0'  # specify for cluster version
writer:
  datasource_url: "http://victoriametrics:8428/" # your datasource URL
  # tenant_id: '0:0'  # specify for cluster version
```

关于 presets 的更多细节，以及如何在 `node-exporter` [preset 模式](https://docs.victoriametrics.com/anomaly-detection/presets/#node-exporter)下配置 `vmanomaly`，请参阅[此页面](https://docs.victoriametrics.com/anomaly-detection/presets/)。

[返回目录](#目录)

---

## 新增可用模型

我们持续增强 `vmanomaly`，使其适用于各种异常检测用例。在 [v1.8.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v180) 中，我们引入了 [MAD](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#mad-median-absolute-deviation)（Median Absolute Deviation，中位数绝对偏差）模型。这种稳健的异常检测方法**比基于标准差的方法（如 [ZScore](https://docs.victoriametrics.com/anomaly-detection/components/models/#z-score)）对离群值更不敏感**。但请注意，像 MAD 这样的模型最好用于[季节性](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#seasonality)很弱且[没有趋势](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#trend)的数据。

使用 MAD 模型的示例[配置](https://docs.victoriametrics.com/anomaly-detection/components/)：

```
# other config sections ...
models:
  your_desired_alias_for_a_model:
    class: "mad"  # or 'model.mad.MADModel' until v1.13.0
    threshold: 2.5
# ...
```

**示例（点击展开）**：MAD（Median Absolute Deviation）模型尤其适合检测那些含有高尖峰、会扭曲均值与标准差等统计量的指标中的异常。举例来说，考虑网络流量数据：偶发但显著的尖峰会扭曲平均值与标准差，导致 `ZScore` 这类模型的异常检测不可靠。相反，`MAD` 模型基于中位数与四分位距运作，对这类离群值保持稳健，在存在高尖峰的情况下仍能更准确地检测出真正的异常。

[返回目录](#目录)

---

## 用 `AutoTuned` 简化模型调优

我们致力于让 `vmanomaly` 尽可能易用。调优模型的超参数可能很复杂，往往需要大量机器学习知识。`AutoTunedModel` 正是为减轻这一负担而设计的。你只需指定诸如 `(0, 0.5)` 范围内的 `anomaly_percentage` 以及 `tuned_class_name`（例如 [`model.zscore.ZscoreModel`](https://docs.victoriametrics.com/anomaly-detection/components/models/#z-score)）这类参数，就能用最适合你数据的设置来优化模型。

以下是需要考虑的关键参数：

- `tuned_class_name`（string）：要调优的**内置**模型类，例如 `model.zscore.ZscoreModel`（或从 [v1.13.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1130) 起支持类别名的 `zscore`）。
- `optimization_params`（dict）：唯一必需的参数是 `anomaly_percentage`——你数据中可能存在的异常占比估计值。例如设为 0.01 表示最多 1% 的数据点可能是异常。更多细节以及 `AutoTuned` 模式背后的直觉，见[文档](https://docs.victoriametrics.com/anomaly-detection/components/models/#autotuned)。

使用 `AutoTuned` 模型、包裹内置 [`ZScore`](https://docs.victoriametrics.com/anomaly-detection/components/models/#z-score) 模型的示例配置：

```
# other config sections ...
models:
  your_desired_alias_for_a_model:
    class: 'auto'  # or 'model.auto.AutoTunedModel' until v1.13.0
    tuned_class_name: 'zscore'  # or 'model.zscore.ZscoreModel' until v1.13.0
    optimization_params:
      anomaly_percentage: 0.004  # required. Expecting <= 0.4% anomalies in training data
      seed: 42  # Ensures reproducibility & determinism
      n_splits: 4  # Number of folds for internal cross-validation
      n_trials: 128  # Number of configurations to sample during optimization
      timeout: 10  # Seconds spent on optimization per model during `fit` phase
      n_jobs: 1  # Parallel jobs. Increase if the fit window contains > 10,000 datapoints per series
  # ...
```

[返回目录](#目录)

---

## 用领域知识精细调整异常检测

为了提供更精确、更能感知上下文的异常检测，`vmanomaly` 引入了领域相关的参数，例如 [`detection_direction`](https://docs.victoriametrics.com/anomaly-detection/components/models/#detection-direction) 与 [`min_dev_from_expected`](https://docs.victoriametrics.com/anomaly-detection/components/models/#minimal-deviation-from-expected)。这些参数有助于减少[假阳性](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#false-positive)，并让模型行为与具体业务需求对齐。

在 [v1.13.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1130) 中引入的 `detection_direction` 参数，允许用户指定**异常相对于期望值的方向**。当领域知识表明只有值朝**特定方向**偏离才算显著异常时，这个参数特别有用。可选值为：`both`、`above_expected` 与 `below_expected`。

- **Both**：跟踪两个方向的异常（默认行为）。在缺乏领域知识来指定特定方向时很有用。
- **Below Expected**：仅当实际值（`y`）低于期望值（`yhat`）时跟踪异常。适用于值越高越好的指标，例如 SLA 达成率或转化率。
- **Above Expected**：仅当实际值（`y`）高于期望值（`yhat`）时跟踪异常。适用于值越低越好的指标，例如错误率或响应时间。

下面是一个图形化示例。`y` 表示你的实际数据，`yhat` 是模型预测（期望值），而 [`yhat_lower`, `yhat_upper`] 定义了预测值 `yhat` 周围的置信区间。在 `above_expected` 示例中，低于 `yhat_lower` 的值不会触发异常；该对比也展示了 `both` 与 `below_expected` 选项。

同样在 [v1.13.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1130) 中引入的 `min_dev_from_expected` 参数，适用于实际值（`y`）与期望值（`yhat`）之间的偏差**只是相对**很高的情况。这类偏差会导致模型产出很高的 [anomaly score](https://docs.victoriametrics.com/anomaly-detection/faq/#what-is-anomaly-score)。

然而，从业务视角看，这些偏差在**绝对值**上可能并不足以被视为异常。该参数确保对满足 `|y - yhat| < min_dev_from_expected` 的数据点，其 anomaly score 被显式设为 0，从而不会触发任何基于 anomaly score 的告警。

**示例（点击展开）**：设想一个场景：CPU 使用率很低，在 0.3%（0.003）附近波动。突然飙到 1.3%（0.013），从**相对**角度看是 +333% 的增长，但从**绝对**角度看只增加了 1 个百分点（0.01），这可能微不足道、不值得告警。把 `min_dev_from_expected` 设为 `0.01`（1%）后，所有偏差 <= `0.01` 的 anomaly score 都会被置为 0。

下面的可视化演示了这一概念；由 `[yhat - min_dev_from_expected, yhat + min_dev_from_expected]` 范围定义的绿色区域，会把落入其中的实际数据点（`y`）排除在 anomaly score 的生成之外。参数越大，绿色区域越宽，被排除的数据点也越多。

下面用一个来自我们某位工程师的简化用例，演示用户如何从这类参数中获益：

> 目前我在 Telegraf 中使用 http_response 与 dns_query 插件，通过 InfluxDB 推送协议把数据发到 VictoriaMetrics，以此监控我 homelab 中各服务的健康状况，并满足我婚礼誓言里承诺的 99.9% uptime SLA。它也让我的家人/用户在出问题时没那么难过——因为通常是用户报告后我才去处理故障。创建告警与 dashboard 来跟踪某个东西是否在线很简单，但它覆盖不了「服务变慢」这件事。很难判定什么叫慢，尤其是在约 20 个互不相关的服务、4 个 DNS 服务器、且用户对「慢」没有可度量定义的情况下。判定一次已经是挑战，而随着硬件升级、架构变化、服务增删导致环境变化，这几乎变得不可能。

为解决这个问题，我们最终得到这样的 `vmanomaly` 配置：

```
schedulers:
  periodic:
    class: "periodic"
    infer_every: "1m"
    fit_every: "1h"
    fit_window: "6h"

models:
  mad:
    class: "mad"  # median absolute deviation
    z_threshold: 3.5
    detection_direction: 'above_expected'  # interested in peaks, not in dips
    min_dev_from_expected: 50.0  # not interested in anomalies |y - yhat| < 50ms 
    queries:
      - 'dns_blackbox'
      - 'http_blackbox'
    schedulers:
      - 'periodic'

reader:
  datasource_url: "http://victoriametrics:8428/"
  sampling_period: "1m"
  queries:  # in milliseconds
   dns_blackbox: 'avg by (server) (dns_query_query_time_ms[5m])'
   http_blackbox: 'avg by (server) (http_response_response_time[5m]) * 1000'
writer:
  datasource_url: "http://victoriametrics:8428/"

monitoring:
  pull:
    addr: "0.0.0.0"
    port: 8490
```

- 选择 [`MAD`](https://docs.victoriametrics.com/anomaly-detection/components/models/#mad-median-absolute-deviation) 模型，是因为它对离群值的量级更稳健。
- 用户只关心**升高**的延迟（相对于期望行为），因此 [`detection_direction`](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#detection-direction) 参数设为 `above_expected`。
- 用户不希望在异常**绝对幅度很小**（相对于期望值）时触发告警；所以把 [`min_dev_from_expected`](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#minimal-deviation-from-expected) 设为 50（ms）。在生产场景中，你可能需要设得更高，比如 500ms 以上。
- 它把 `queries` 换算到了同一量级（毫秒），因此 `min_dev_from_expected` 的取值是可解释的。

以下是几个 anomaly score 生成**有前提条件**的用例：

**用例 1（DNS 查询耗时）**

我们可以看到**约 21:15** 出现偏移与模式变化，但所有 anomaly score 仍为 0（< 1），因为：

- 指标值超出置信边界：`y > yhat_upper`
- 配置的异常方向为 `above_expected`：`y > yhat`
- 偏差**未超过** `min_dev_from_expected`：`|y - yhat| <= 50ms`

虽然从技术视角看这确实是异常，但它的绝对数值并不足以被视为真正的异常（业务视角）。

**用例 2（HTTP 响应时间）**

**约 00:00** 的异常**被捕获**（anomaly score > 1），因为：

- (+) 指标值超出置信边界：`y > yhat_upper`
- (+) 配置为 `detection_direction=above_expected`：`y > yhat`
- (+) 偏差超过 `min_dev_from_expected`：`|y - yhat| > 50ms`

**约 23:00** 的异常**未被捕获**（anomaly score = 0），因为：

- (+) 指标值超出置信边界：`y > yhat_upper`
- (+) 异常方向为 `above_expected`：`y > yhat`
- (-) 偏差**未超过** `min_dev_from_expected`：`|y - yhat| <= 50ms`

更小的异常同样未被捕获，原因相同——偏差**未超过** `min_dev_from_expected`。

附注：该 `vmanomaly` 配置与 blackbox 健康检查是通过 ShiftMon 部署的；更多细节见[他们的 GitLab](https://gitlab.com/shiftsystems/shiftmon)。

对应的 Grafana dashboard 见[这里](https://grafana.com/grafana/dashboards/21539-blackbox-anomaly-detection/)。

[返回目录](#目录)

---

## 更好的资源管理

`vmanomaly` 本身是一个轻量服务，资源占用主要取决于 [scheduling](https://docs.victoriametrics.com/anomaly-detection/components/scheduler.html) 频率、[查询返回的 timeseries 数量与规模](https://docs.victoriametrics.com/anomaly-detection/components/reader?highlight=queries#vm-reader)，以及所用[模型](https://docs.victoriametrics.com/anomaly-detection/components/models)的复杂度。

针对后者，从 [v1.13.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1130) 起，可以选择在 `fit` 阶段之后把异常检测模型保存到宿主机文件系统，而不是默认保留在内存中。这对涉及大量模型、众多指标或更大 [`fit_window` 值](https://docs.victoriametrics.com/anomaly-detection/components/scheduler/#periodic-scheduler-config-example)的**资源密集型配置**尤其有益。此外，会保存拟合数据的第三方模型（如 [ProphetModel](https://docs.victoriametrics.com/anomaly-detection/components/models/#prophet) 或 [HoltWinters](https://docs.victoriametrics.com/anomaly-detection/components/models/#holt-winters)）也能从中受益，大幅降低 RAM 消耗，代价是 `infer` 阶段稍慢。

要启用磁盘模型存储，把环境变量 `VMANOMALY_MODEL_DUMPS_DIR` 设为期望位置即可。[Helm charts](https://github.com/VictoriaMetrics/helm-charts/blob/master/charts/victoria-metrics-anomaly/README.md) 也已相应更新以支持该特性，从 chart 版本 `1.3.0` 起使用 [`StatefulSet`](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 来做持久化存储。

关于如何在 Docker Compose 中使用 volume 配置它，请见 [FAQ 中的示例](https://docs.victoriametrics.com/anomaly-detection/faq/#resource-consumption-of-vmanomaly)。

[返回目录](#目录)

---

## 灵活的配置

从 [v1.12.0](https://docs.victoriametrics.com/anomaly-detection/changelog/#v1120) 起，主要配置实体之间支持[多对多](https://en.wikipedia.org/wiki/Many-to-many_(data_model))关系——`queries`（`vmanomaly` 操作的、来自 VictoriaMetrics TSDB `/query_range` endpoint 的数据）、`models`（产出 [anomaly score](https://docs.victoriametrics.com/anomaly-detection/faq/#what-is-anomaly-score)）与 `schedulers`（定义模型应以多高频率运行其 fit/infer 阶段）。合在一起，它让单个 `vmanomaly` 服务可以灵活配置，仅举几个用例：

要定义**某个模型跑哪些[查询](https://docs.victoriametrics.com/anomaly-detection/components/reader/?highlight=queries#vm-reader)**，见 `queries` 参数的[文档](https://docs.victoriametrics.com/anomaly-detection/components/models#queries)。不同的数据子集可能呈现不同模式，因此需要不同的[模型类](https://docs.victoriametrics.com/anomaly-detection/components/models/#model-types)来处理。

```
# other config sections ...
models:
  m1:  # model alias
    # other model params, like 'class'
    # i.e., if your `queries` in `reader` section has exactly q1, q2, q3 aliases
    queries: ['q1', 'q2']   # so `m1` model won't be run on results produced by `q3` query
    # if not set, `queries` arg is created and propagated 
    # with all query aliases found in `queries` arg of `reader` section
  m2:
    # other model params, like 'class'
    # i.e., if your `queries` in the `reader` section has exactly q1, q2, q3 aliases
    queries: ['q3']   # so `m1` model won't be run on results produced by `q1`, `q2` queries
```

把**模型拆分到不同的 [scheduler](https://docs.victoriametrics.com/anomaly-detection/components/scheduler/)** 上。例如，较简单的模型可以用 `fit_every` = 每 1h、`fit_window` = 1d 来重训，而复杂模型可能需要更大的数据帧与更低频的重训（即 `fit_window` = 1w、`fit_every` = 每 1d）。如有需要，你也可以把同一批模型挂到多个 scheduler 上。见 [`schedulers`] 参数的[文档](https://docs.victoriametrics.com/anomaly-detection/components/models/#schedulers)。

```
# other config sections ...
schedulers:
  sc_daily:  # scheduler alias
    class: 'periodic'
    fit_every: '1h'
    fit_window: '1d'
    infer_every: '1m'
  sc_weekly:
    class: 'periodic'
    fit_every: '1d'
    fit_window: '7d'
    infer_every: '5m'
models:
  m1:  # model alias
    class: 'zscore'
    # if not set, `schedulers` arg is created and propagated 
    # with all scheduler aliases found in `schedulers` section
    schedulers: ['sc_daily']
    # other model args ...
  m2:  # model alias
    class: 'prophet'
    schedulers: ['sc_weekly']
    # other model args ...
```

把**同一个[查询](https://docs.victoriametrics.com/anomaly-detection/components/reader/)挂到不同模型**上，例如，用投票聚合（voting aggregation）组合出更聪明的告警规则来减少[假阳性](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#false-positive)，例如 `(avg(anomaly_score) by (for)) > 1`——其中由 [`writer`](https://docs.victoriametrics.com/anomaly-detection/components/writer/) 产出的 `for` label 保存了查询别名，anomaly score 会对挂到该查询上的所有模型取平均。

```
# other config sections ...
reader:
  class: 'vm'
  # other vmreader args ...
  queries:  # alias: MetricsQL expression
    q1: 'expr1'
    q2: 'expr2'
    q3: 'expr3'
models:
  m1:  # model alias
    class: 'zscore'
    queries: ['q1', 'q2', 'q3']  # list of aliases
    # other model args ...
  m2:  # model alias
    class: 'prophet'
    queries: ['q2', 'q3']  # list of aliases
    # other model args ...
```

[返回目录](#目录)

---

下图示意了这三个配置实体之间的多对多关系：

```
     reader.queries            models                schedulers
   ┌────────────────┐      ┌──────────┐          ┌──────────────┐
   │ q1 'expr1'     │──┬──▶│ m1 zscore│──┬──────▶│ sc_daily     │
   ├────────────────┤  │   ├──────────┤  │       │ fit_every 1h │
   │ q2 'expr2'     │──┼──▶│          │  │       │ window   1d  │
   ├────────────────┤  │   ├──────────┤  │       ├──────────────┤
   │ q3 'expr3'     │──┼──▶│ m2 prophet│──┴──────▶│ sc_weekly    │
   └────────────────┘  │   └──────────┘          │ fit_every 1d │
                       └────────────────────────▶│ window   7d  │
                                                  └──────────────┘
        多对多：一个 query 可被多个 model 使用，一个 model 也可挂多个 scheduler
```

> 💡 **译注**：`anomaly_scores` 与「异常分数」是 `vmanomaly` 的输出形式而非最终判断——它输出的是「当前值与期望值的偏差有多大」这一连续值（通常阈值 1 表示置信边界）。这也解释了 presets 的价值：把告警规则写成 `anomaly_score > 1` 即可，因为「超出置信区间」这件事已经被模型折算进分数里，分数本身对趋势、季节性和数据量级做了归一化，所以同一个阈值能跨指标复用。

想测试 [**VictoriaMetrics Anomaly Detection**](https://victoriametrics.com/products/enterprise/anomaly-detection) 能如何增强你的监控？请在[这里](https://victoriametrics.com/products/enterprise/trial/)申请试用，如有任何问题请[联系我们](https://victoriametrics.com/contact-us/)。

- [vmanomaly](https://victoriametrics.com/blog/tags/vmanomaly/)
- [anomaly detection](https://victoriametrics.com/blog/tags/anomaly-detection/)
- [product updates](https://victoriametrics.com/blog/tags/product-updates/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)

---

## 总结

**关键结论**

- 偏差未超过 min_dev_from_expected：|y - yhat| <= 50ms
- (+) 偏差超过 min_dev_from_expected：|y - yhat| 50ms
- (-) 偏差未超过 min_dev_from_expected：|y - yhat| <= 50ms

**行文脉络**

- 版本发布
- 目录
- 用 Presets 简化可观测性
- 新增可用模型
- 用 `AutoTuned` 简化模型调优
- 用领域知识精细调整异常检测
- 更好的资源管理
- 灵活的配置

*（本段由正文结构与核心要点自动整理。）*
