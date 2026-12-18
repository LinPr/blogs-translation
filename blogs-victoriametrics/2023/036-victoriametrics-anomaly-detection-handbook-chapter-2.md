# time series 数据的异常检测：异常类型

> 原文标题：Anomaly Detection for Time Series Data: Anomaly Types
> 原文链接：https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-2/
> 发布日期：2023-10-27

---


## 核心要点

- 这确保异常条件至少持续 period=10 分钟后才发生告警
- 如果过去一小时的平均分数超过其对应过去 period=1h（按 seasonality=24h 偏移）平均值的 X=1.5 倍，就触发告警
- 这会检查 period 窗口内大致 q=50% 的数据点是否有超过 1 的高 anomaly_score
- 这会查看一个 period 窗口，如果该窗口内超过 share = 50% 的数据点 anomaly_score 大于 1 则触发
- 第 2 章：异常类型（你在这里）

## 导读

这确保异常条件至少持续 period=10 分钟后才发生告警；如果过去一小时的平均分数超过其对应过去 period=1h（按 seasonality=24h 偏移）平均值的 X=1.5 倍，就触发告警；这会检查 period 窗口内大致 q=50% 的数据点是否有超过 1 的高 anomaly_score。全文分 2 个小节展开。

---

欢迎来到《**time series 数据的异常检测**》手册第 2 章！

这一系列博客旨在深入探讨异常检测与根因分析的基础。它也会讨论由数据的 [time series 特征](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series)带来的挑战，并把技术术语拆解成易于理解的语言，为它们祛魅。

本篇博客**（第 2 章）**聚焦于不同类型的[异常](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-specifics)。此外，我们会强调识别每种异常类型所涉及的挑战，并就如何有效应对它们、获得更好可观测性提供洞见。

**博客系列导航**：

- [第 1 章：导论](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/)
- 第 2 章：异常类型（你在这里）
- 敬请期待下一章：[异常检测](https://victoriametrics.com/tags/anomaly-detection/)中的技术与模型！

> 💡 **译注**：这一章的核心是「三类异常」的划分，而划分的依据是**你需要在多大范围的数据上才能判断它异常**：点异常只需看这个点本身（相对全局分布）；上下文异常需要看这个点在时间轴上的位置（同一数值在白天正常、在深夜异常）；集合异常需要看一串点（每个点都正常，但组合出的形态异常）。这条线索非常重要，因为它直接决定了模型需要多长的输入窗口——点异常用单点即可，上下文异常需要覆盖一个完整季节周期的窗口，集合异常需要足够长的序列才能捕捉「形态」。

## 异常检测在可观测性系统中的角色

[异常](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-specifics)不只是数据集中的不规则数据点。在 time series 数据中尤其如此，它们对整个监控与可观测性机制都有重大意义。虽然**异常检测**很关键，但它只是更广泛可观测性策略的一个子集。

理解由[数据的 time series 性质](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series)引入的异常类型，对简化实时告警与建模很实用。每种异常类型可能需要不同的方法，无论是简单的[基于阈值的规则](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#rule-based-alerting)，还是考虑时间与空间上下文（如 [trend](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#trend) 或 [seasonality](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#seasonality)）的复杂机器学习模型。响应方式也不同：金融领域的点异常可能需要人来迅速行动，而能耗中的上下文异常可能触发更缓慢的自动动作。

*免责声明*：异常检测中不存在「放之四海而皆准」的模型。我们要做的不仅是掌握不同的异常类型，还要识别出最适合每种类型的模型类别。请记住，异常检测虽然关键，但它只是构建有效可观测性系统这更大拼图中的一块。与[智能告警](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#ml-based-alerting)和 [anomaly score](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-score)结合，它可以显著提升你监控的稳定性与质量。

## 异常的类别

虽然这个分类并非穷尽，但在[异常检测](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-specifics)的范围内，异常一般落入以下三个主要类别之一：

- 点异常（Point anomalies）
- 上下文异常（Contextual anomalies）
- 集合异常（Collective anomalies，其中特别包括 novelties 与 changepoints）

对其中每种异常类型，接下来的小节会提供：

- `Example Use Cases`——一个展示真实世界例子的可折叠列表。
- `Properties`——这部分深入探讨异常检测方案要有效处理该特定异常类型时可能需要的属性。
- `Models`——这部分指向针对给定异常类型通常被视为合理默认的机器学习模型或模型类别。
- `Alerting Heuristics`——这部分通过融入告警启发式来增强生成的 [anomaly_score](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-score)，优化准确性并降低告警疲劳的风险。虽然不是必需的，熟悉 [MetricsQL/PromQL](https://docs.victoriametrics.com/metricsql/)有助于更全面地掌握这些查询模板。

### 点异常

点异常是单个偏离其余数据太远的数据实例。当一个特定数据 sample 显著偏离数据分布时就会发生。例如，在信用卡欺诈检测中，购买高价商品可被视为点异常。

它不考虑*time series 的上下文或序列性质*。点异常最接近传统上所说的「outlier」。

**示例用例**

- **信用卡欺诈**：单笔高价交易可能指示信用卡欺诈。
- **医疗健康**：病人生命体征的突然高读数可能指示医疗紧急情况。
- **网络安全**：网络流量的突然急剧尖峰可能是分布式拒绝服务（DDoS）攻击的信号。
- **电商**：某个用户不寻常的商品退货模式可能指示欺诈活动。
- **能源消耗**：某户家庭用电突然激增可能指示电器故障或未授权使用。

对检测点异常，评估分布基本统计属性的模型往往非常有效。点异常本质上是显著偏离分布[均值](https://en.wikipedia.org/wiki/Mean)或[中位数](https://en.wikipedia.org/wiki/Median)的单个数据点，这使它们相对容易识别。如果 time series 数据呈现 [trend](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#trend)，一般可通过简单的差分技术去趋势。这种方法把每个数据值替换为它与前一个值之差，表达式为 `Yₜ = Yₜ - Yₜ₋₁`，其中 `t` 表示特定时间点，`Y` 表示 time series，`Yₜ` 表示序列 `Y` 在特定时间点 `t` 的值。

**属性**：模型的[单变量](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#univariate-data)或[多变量](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#multivariate-data)性质，取决于你是在分析单条 time series 还是同时分析多条 time series。

**模型**：[Z-Score](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#z-score) 或类似的简单模型。

**告警启发式**：

- 当 [anomaly_score](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-score)可用时，用它检测异常。要检测一个更高的异常，示例告警规则可以是：

  ```
  - alert: YourAwesomeAlertName
    expr: avg_over_time(anomaly_score[5m]) > 1
  ```

  这会检查最近 `period=5m` 内的平均 anomaly score，若高于 `thld=1` 则触发。你可以使用任何其他合理的[告警阈值](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-threshold)
- 要减少告警疲劳的可能，用 `for` 确保异常在真正告警前持续存在（遵循 [VMAlert 语法](https://docs.victoriametrics.com/victoriametrics/vmalert/#alerting-rules)与[告警状态](https://docs.victoriametrics.com/victoriametrics/vmalert/#alerts-state)）：

  ```
  - alert: YourAwesomeAlertName
    expr: anomaly_score > 1
    for: 10m
  ```

  这确保异常条件至少持续 `period=10` 分钟后才发生告警。

### 上下文异常

上下文异常指在特定上下文内显著偏离、但在该上下文之外看起来正常的数据点。例如，正常办公时间的高网络带宽使用可能是标准情况，因为员工在访问云服务并在线协作。然而在深夜、办公室本应关闭时出现同样水平的带宽使用，就会被视为上下文异常。这种异常可能暗示未授权访问或设备故障。

总结来说，这类异常只在特定上下文（例如一天中的时段、季节）内才被视为异常。它在判定异常性质时考虑了周围的数据点以及 time series 的时间性质。

**示例用例**

- **能源消耗**：白天时段的高能耗通常正常，在商业区尤其如此。然而如果在深夜、大多数住户不活动的住宅区观察到类似的高消耗，它就变成了上下文异常。
- **网站流量**：在促销活动或营销活动期间网站流量增加是预期的。但在非高峰时段或没有此类活动时出现激增，可能指示上下文异常，原因可能是机器人流量或技术问题。
- **零售销售**：商店可能在节假日或促销期间出现高销售额。但在普通工作日观察到类似的销售尖峰，就会被视为不合上下文。
- **医疗监控**：在医院场景中，病人心率在身体活动或特定治疗期间升高是预期的。但在本应休息的时段心率突然尖峰，可能是上下文异常，潜在指示需要立即关注的医疗问题。
- **公共交通**：公共交通在高峰时段的高客流量是标准情况。但在深夜或清晨出现异常高的乘客数，可能指示某个事件或故障导致了异常。

由于上下文异常需要理解数据所处上下文（例如 seasonality 或某个已知模式），因此能够捕捉数据中这些模式的模型通常更有效。

**属性**：必须能处理 [trend](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#trend) 与 [seasonality](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#seasonality)，有时需要超参数调优才能正确捕捉上下文。

**模型**：

- [Prophet、使用 LOESS 的季节-趋势分解（STL）](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#built-in-models)。
- 一般而言，[基于预测的方法](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series-forecasting)配合恰当的告警应能表现良好。

**告警启发式**：

使用上述模型为单个数据点生成 [anomaly score](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-score)时，已经考虑了 time series 数据中可能存在的 seasonality 与 trend。

- 与往常一样，优先把 [anomaly_score](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#anomaly-score) 作为异常的首要信号。要抓住一个尖峰异常的基础告警，可考虑：

  ```
  - alert: YourAwesomeAlertName
    expr: avg_over_time(anomaly_score[5m]) > 1
  ```

  这会检查最近 `period=5m` 内的平均 anomaly score，若高于 1 则触发。
- 要减少历史上高变异时段内的[误报](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#false-positive)，可以把最近的 `anomaly_score` 与其历史对应值比较，做*相对*告警。例如：

  ```
  - alert: YourAwesomeAlertName
  expr: avg_over_time(anomaly_score[1h]) > (1.5 * avg_over_time(anomaly_score[1h] offset 24h))
  ```

  如果过去一小时的平均分数超过其对应过去 `period=1h`（按 `seasonality=24h` 偏移）平均值的 `X=1.5` 倍，就触发告警。
- 如果存在某些时段异常更可能发生（例如非高峰时段），用*条件告警*只关注这些时间。例如：

  ```
  - alert: YourAwesomeAlertName
    expr: avg_over_time(anomaly_score[5m]) > 1 and (hour() < 8 or hour() > 20)
  ```

  这只对发生在非高峰时段的异常触发告警。

### 集合异常

集合异常涉及一组数据点，它们*放在一起看时偏离了预期，尽管单个点可能够不上异常*。例如某人为了规避检测而反复进行的多笔小额交易，就构成集合异常。

**示例用例**

- **入侵检测**：短时间内来自同一 IP 地址的多次登录尝试可构成集合异常。
- **医疗健康**：病人生命体征的持续下降可能标志集合异常，指示健康状况恶化。
- **金融市场**：不寻常的交易模式，例如同步买入与卖出股票，可能代表集合异常。
- **交通管理**：道路交通突然且持续的减少可能是集合异常，原因可能是某个未上报的事件或事故。
- **供应链**：某供应商在短时间内持续延迟交货，单次可能并不显著，但合在一起可能指示更大的物流问题。

对集合异常，重点应放在识别那些作为整体偏离预期的模式或数值序列，而不是单个离群值。以下是一个改编版本，聚焦于 anomaly_score 并确保告警捕捉到持续的异常行为：

**属性**：能分析序列并捕捉时间依赖，往往需要更长序列的训练才能正确理解集合行为。

**模型**：

- [Prophet、使用 LOESS 的季节-趋势分解（STL）](https://docs.victoriametrics.com/anomaly-detection/components/models/#built-in-models)
- 更复杂的模型，如 [LSTM](https://en.wikipedia.org/wiki/Long_short-term_memory) 或[基于 Autoencoder](https://arxiv.org/abs/1802.03903)的神经网络。
- 与[上下文异常的情形](#contextual-anomalies)一样，[基于预测的方法](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series-forecasting)配合恰当的告警应能表现良好。

**告警启发式**：

- 使用 [roll-up 函数](https://docs.victoriametrics.com/metricsql/#rollup-functions) 监控 `anomaly_score` 中超过阈值的数据点占比。高比例可能指示集合异常。例如：

  ```
  - alert: YourAwesomeAlertName
    expr: quantile_over_time(0.5, anomaly_score[period]) > 1
  ```

  这会检查 `period` 窗口内大致 `q=50%` 的数据点是否有超过 1 的高 anomaly_score。
- 要考察更长窗口内异常的*占比*，使用 [share_gt_over_time](https://docs.victoriametrics.com/metricsql/#share_gt_over_time)：

  ```
  - alert: YourAwesomeAlertName
    expr: share_gt_over_time(anomaly_score[period], 1) > 0.5
  ```

  这会查看一个 `period` 窗口，如果该窗口内超过 `share = 50%` 的数据点 `anomaly_score` 大于 1 则触发。

### Novelties

[Novelty](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#novelty) 是数据中首次出现的、此前未观察到的模式。与 [outlier](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#outlier) 不同，novelties **代表产生数据的底层系统的变化**，暗示系统进入了一个此前未观察到的新状态。

例如，当出现从一个状态到另一个状态的明显切换时，即使两个状态各自都被认为是正常的，它们之间的过渡点（change point）也在数据中引入了「新」或意外的行为。这种突然的行为或结构变化使它成为 novelty。

在 [time series 分析](https://victoriametrics.com/blog/victoriametrics-anomaly-detection-handbook-chapter-1/#time-series-forecasting)中，change point 常常标志结构性断裂、序列均值、方差或其他属性的移动。在这个语境下，novelty 的关键之处在于它代表系统此前未观察到的状态或行为，即使该状态或行为本身处于正常范围内。两个这样的状态之间突然而意外的过渡，才使该 change point 成为 novelty。

从这个角度看，novelties 可视为[集合异常](#collective-anomalies)的一个特例

**示例用例**

- **电商**：某产品此前稳定的销售被突然且持续的增长打断，可能指示成功的营销活动或某个提升其人气的 外部事件。
- **社交媒体**：某品牌通常每天获得稳定数量的提及，却突然经历长期激增，可能由于病毒式传播趋势或与该品牌相关的重大事件。
- **股票市场**：某只股票在窄区间内交易数月后突然向上突破，暗示状态切换，原因可能是重大公司新闻、收购或更广泛的市场变动。
- **医疗健康**：在某种疾病原本稳定或下降的地区，特定病症病例突然且持续上升，指示可能的疫情爆发或新的环境因素在起作用。
- **交通运输**：在多年稳定增长之后，公共交通客流量出乎意料地在数月内趋于平稳或下降，暗示通勤行为发生变化，原因可能是远程办公增加或新的交通替代方案。

**属性**：

- 聚焦于识别此前从未观察到的新模式。
- 往往需要持续重训练或调整模型，以把数据中的新模式考虑进去。
- 需要一种机制来区分数据中的暂时性偏移与永久性变化。

**模型**：

- [One-Class SVM](https://scikit-learn.org/stable/modules/outlier_detection.html#novelty-detection)：用于检测数据中的「新」。
- [Isolation Forest](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#isolation-forest-multivariate)：可通过聚焦新模式来适配 novelty 检测。
- [Autoencoders](https://arxiv.org/abs/1802.03903)：通过在「正常」数据上训练，高重构误差可指示新模式。
- 任何[其他 novelty 检测模型](https://scikit-learn.org/stable/modules/outlier_detection.html#novelty-detection)，只要它假定其训练数据代表「正常」行为。这有助于模型有效划定正常观测与潜在（此前未观察到的）异常之间的边界。
- 任何专为 time series 中 changepoint 检测而开发的模型，如[累积和（CUSUM）](https://en.wikipedia.org/wiki/CUSUM)

**注意**：[VictoriaMetrics Anomaly Detection](https://docs.victoriametrics.com/anomaly-detection/)允许[集成自定义机器学习模型](https://docs.victoriametrics.com/anomaly-detection/components/models/index.html#custom-model-guide)，只需遵循一个简单的 API，提供 `.fit()` 与 `.infer()` 方法。这种灵活性使用户能引入更贴合其具体任务的定制模型。

**告警启发式**：

对于捕捉短程 novelty，套用与[点异常](#point-anomalies)相同的告警启发式是安全的

下图示意三类异常在「判断所需的数据范围」上的差异：

```
   ┌───────────────────────────────────────────────────────────────────┐
   │  ① 点异常（Point）                                                │
   │  判断依据：该点相对于【整体分布】的位置                           │
   │                                                                   │
   │    · · · · · ·                            · · · · · ·             │
   │   ─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬─┬──       │
   │                                   ▲                               │
   │                                   │ 远离均值/中位数 → 点异常     │
   │  所需窗口：单点（或很短）                                         │
   │  典型模型：Z-Score                                                │
   └───────────────────────────────────────────────────────────────────┘

   ┌───────────────────────────────────────────────────────────────────┐
   │  ② 上下文异常（Contextual）                                       │
   │  判断依据：该点在【时间上下文】中的位置是否合理                   │
   │                                                                   │
   │   白天高 ┌────────────────────┐        同样的值                   │
   │          │  ▁▃▅▇█▇▅▃▁         │        深夜也高 → 异常           │
   │   夜间低 └────────────────────┘  ┌──┐                            │
   │                                   │▇▇│  ← 上下文异常             │
   │   ────────────────────────────────────────────────────▶ t         │
   │  所需窗口：至少覆盖一个完整季节周期（如 24h 或 7d）              │
   │  典型模型：Prophet / STL                                          │
   └───────────────────────────────────────────────────────────────────┘

   ┌───────────────────────────────────────────────────────────────────┐
   │  ③ 集合异常（Collective）                                         │
   │  判断依据：一串点的【整体形态】是否偏离预期                       │
   │                                                                   │
   │  正常：    ▃▅▇▅▃        每个点都正常，形态也正常                  │
   │  集合异常：▃▃▃▃▃▃▃▃     每个点都不算出格，                       │
   │                        但「持续低位」这个形态异常                 │
   │  子类：novelty / changepoint                                      │
   │        ────────┐                                                  │
   │                └────────  状态切换点 ← 全新状态，此前未观测到     │
   │  所需窗口：较长序列，需捕捉形态与依赖                            │
   │  典型模型：LSTM / Autoencoder / CUSUM                             │
   └───────────────────────────────────────────────────────────────────┘
```

---

想测试 [**VictoriaMetrics Anomaly Detection**](https://victoriametrics.com/products/enterprise/anomaly-detection/) 如何增强你的监控？在[这里](https://victoriametrics.com/products/enterprise/trial/)申请试用；如有任何问题，[联系我们](https://victoriametrics.com/contact-us/)。

---

## 总结

**关键结论**

- 这确保异常条件至少持续 period=10 分钟后才发生告警
- 如果过去一小时的平均分数超过其对应过去 period=1h（按 seasonality=24h 偏移）平均值的 X=1.5 倍，就触发告警
- 这会检查 period 窗口内大致 q=50% 的数据点是否有超过 1 的高 anomaly_score

**行文脉络**

- 异常检测在可观测性系统中的角色
- 异常的类别

*（本段由正文结构与核心要点自动整理。）*
