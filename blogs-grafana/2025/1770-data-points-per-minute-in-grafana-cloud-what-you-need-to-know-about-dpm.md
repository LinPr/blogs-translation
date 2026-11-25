# Grafana Cloud 中的每分钟数据点：关于 DPM 你需要知道的一切

> 原文标题：Data points per minute in Grafana Cloud: What you need to know about DPM
> 原文链接：https://grafana.com/blog/data-points-per-minute-in-grafana-cloud-what-you-need-to-know-about-dpm/
> 发布日期：2025-06-12

---


## 核心要点

- Dashboard 不会受益： 大多数 panel 会把数据聚合到每像素 1 个数据点
- SLO burn rate 告警，使用短时间窗口（例如 1 分钟的错误窗口）
- 如果你每 60 秒抓取一次某个指标，这条序列的 DPM 就是 1
- 如果你以 6 倍频率发送同一份数据，却并不真正使用那个分辨率，那只是增加噪声（以及可能更高的账单）
- 你是不是把所有东西都每 15 秒抓一次？

## 导读

如果你在 Grafana Cloud 里处理指标，很可能碰到过 DPM（data points per minute，每分钟数据点）。它出现在用量 dashboard、账单明细里，偶尔也会在你发现摄取数开始可疑时冒到 Slack 上。（全文分 6 个小节展开。）

---

DPM 也能在 Grafana Cloud [计费与用量 dashboard](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-your-invoice/?pg=data-points-per-minute-in-grafana-cloud-what-you-need-to-know-about-dpm&plcmt=in-text#billing-and-usage-dashboard)中看到，它在每个 Grafana Cloud 账号里默认可用。它帮你了解自己发了多少数据——以及是否超出了实际需要。

但 DPM 究竟在测量什么？为什么重要？如果它比你预期的更高，该怎么办？

本文是一份关于理解 DPM 的一站式指南：它如何工作、我们为什么关心它、怎么发现问题，以及如何保持干净高效。

## 什么是 DPM？（以及它为什么存在？）

DPM 衡量的是每条唯一时间序列向 Grafana Cloud 发送数据的频率。如果你每 60 秒抓取一次某个指标，这条序列的 DPM 就是 1。每 10 秒抓一次？那现在是 6 DPM。

Grafana Cloud 把 DPM 作为计费与用量模型的核心部分——而且并非随意为之。它是摄取量（ingestion volume）与系统负载的代理指标。DPM 越高，意味着更多计算、更多存储、更多带宽。

基准是：Grafana Cloud 各套餐包含的是**每条活跃时间序列 1 DPM**。这不只是配额——它是预期常态。对大多数指标而言，1 DPM 就是最佳平衡点。它给你 dashboard 与告警所需的粒度，同时不浪费资源、不压垮 pipeline。

## 为什么高 DPM 通常不划算

你可能会以为抓得更频繁 = 更准确 = 更好的监控。但现实中，它通常只是……更多。

- **Dashboard 不会受益：** 大多数 panel 会把数据聚合到每像素 1 个数据点。
- **告警不会更快触发：** 大多数规则每分钟或更久才评估一次。
- **成本上升：** 任何超过 1 DPM 的部分都算超量（overage）。

如果你以 6 倍频率发送同一份数据，却并不真正使用那个分辨率，那只是增加噪声（以及可能更高的账单）。

## 什么情况下更高的 DPM 才合理

话虽如此，确实有些场景下更频繁的数据真的有用。例如：

- **SLO burn rate 告警**，使用短时间窗口（例如 1 分钟的错误窗口）
- **实时事件调试**，秒级变化很重要
- **低延迟系统**，例如交易引擎、游戏服务器或高频遥测

在这些场景下，更高的 DPM 可能是有意为之且值得的。只要确保它由真实需求驱动，而不是默认抓取配置的产物。

## 如何排查并降低高 DPM

如果你的用量 dashboard 显示 DPM 在往上涨，或者账单看起来比预期高，这份清单可以帮你控制局面。

### 1. 抓取间隔

看看你的 Prometheus 或 [Grafana Alloy 配置](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/adjust-data-points-per-minute/?pg=data-points-per-minute-in-grafana-cloud-what-you-need-to-know-about-dpm&plcmt=in-text)。你是不是把所有东西都每 15 秒抓一次？试着把低优先级目标改成 30 或 60 秒。

### 2. 用 Explore 识别每条序列的 DPM

想查看某个具体指标每条序列的 DPM，可以在 Explore 里试这条 PromQL：

```promql
sort_desc(count_over_time({__name__="your_metric_name"}[1m]))
```

它显示每条序列发送数据的频率。如果你不确定从哪开始，优先看高基数指标，然后往下排。

### 3. 检查被丢弃的写入

被丢弃的样本仍然计入你的总 DPM，尽管它们不会出现在活跃序列数里。你可以在计费与用量 dashboard 中标题为 "Discarded Metric Samples" 的 panel 里找到它们。

### 4. 按 label set 聚合

如果多个实例发出完全相同的 label set——即使每个生产方发送的数据量都合理——Grafana 会把它们合并。这可能导致 DPM 尖峰。

要解决这个问题，可以：

- 加一个按生产方区分的 label（例如 `instance`）把它们分开
- 或者更早聚合（例如在 agent 里，或通过 recording rule）

### 5. 检查 recording rule 频率

有时高 DPM 根本不是来自抓取的指标——而是 recording rule 生成的。要确认是不是这种情况：

- 在 Grafana Cloud 中进入 **Alerting** > **Alert Rules**，编辑一个 rule group，检查它的评估间隔。
- 任何上游 Prometheus 实例里也可能定义了 recording rule。通过检查 `rule_group` 配置中的 `interval` 设置来验证。

### 6. 基数 dashboard

[基数管理 dashboard](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/metrics-costs/prometheus-metrics-costs/cardinality-management/?pg=data-points-per-minute-in-grafana-cloud-what-you-need-to-know-about-dpm&plcmt=in-text)能帮你发现某个指标膨胀成数千个唯一 label 组合的情况。虽然高基数与高 DPM 并非直接相关，但在实践中它们常常同时出现。这让该 dashboard 成为调查意外 DPM 尖峰时值得一看的地方。

### 7. Adaptive Metrics

Grafana Cloud 的 [Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-metrics/?pg=data-points-per-minute-in-grafana-cloud-what-you-need-to-know-about-dpm&plcmt=in-text) 特性通常用于根据真实使用模式自动建议聚合、或删除未使用的序列。

但你也可以手动使用它，定义自定义 Adaptive Metrics 规则来删除特定指标。当高 DPM 的来源不易追溯、或你想更精细地控制保留什么时，这尤其有用。

### 8. OpenTelemetry Collector / Grafana Alloy 的 interval processor

如果你在使用 OpenTelemetry Collector（contrib 或 Grafana Alloy），可以用 interval processor 在 pipeline 层面直接控制 DPM。

该组件通过聚合指标、并周期性地把最新值转发给 pipeline 中的下一个组件，来降低指标发送频率：

- 在 OpenTelemetry Collector 中，见 [intervalprocessor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/intervalprocessor)
- 在 Alloy 中，见 [otelcol.processor.interval](https://grafana.com/docs/alloy/latest/reference/components/otelcol/otelcol.processor.interval/?pg=data-points-per-minute-in-grafana-cloud-what-you-need-to-know-about-dpm&plcmt=in-text) 组件

## 用 dpm-finder 分析指标

如果你想更直接、数据驱动地看清到底在摄取什么——尤其是在大量指标的场景下——一个 CLI 工具能大幅简化这件事。

这正是 [dpm-finder](https://github.com/grafana-ps/dpm-finder) 的用武之地：一个轻量 Python 工具。它直接连接 Prometheus HTTP API，检查每个指标被抓取的频率，从而让你清晰掌握整个数据集的 DPM 情况。

设置相当简单：加上正确的环境变量、运行脚本，dpm-finder 就会给出指标清单及其计算出的 DPM。

如果你在用 Grafana Cloud，可以在 [grafana.com](https://grafana.com/?pg=data-points-per-minute-in-grafana-cloud-what-you-need-to-know-about-dpm&plcmt=in-text) 的 stack 设置里找到所有需要的连接信息。进入你的 stack，在 Prometheus 下点击 **Details**，复制：

- Prometheus remote write URL
- 你的 tenant ID（用作用户名）
- 然后生成一个带读权限的 API key

把它们保存为以下环境变量：

```bash
export PROMETHEUS_ENDPOINT="https://prometheus-XXX.grafana.net/api/prom"
export PROMETHEUS_USERNAME="1234567"
export PROMETHEUS_API_KEY="glc_XXX=="
```

安装所需的 Python 包：

```bash
pip install -r requirements.txt
```

一切就绪后，运行脚本即可得到每条活跃序列的 DPM 结果。

## 最后感想

DPM 不只是一个计费指标——它是观察你整个可观测性 pipeline 行为的透镜。

如果你看到意外偏高的用量，从抓取间隔与插桩开始查。用上那些 dashboard。用上那些工具。知道高 DPM 什么时候值得、什么时候不值得。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意 DPM 与抓取间隔的关系，以及降低 DPM 的几个着手点：

```
 抓取间隔 → DPM 换算
 ┌──────────────┬──────────────┬────────────────────────────┐
 │ 抓取间隔      │ DPM          │ 结果                        │
 ├──────────────┼──────────────┼────────────────────────────┤
 │ 60 s         │ 1            │ 套餐包含的基准，多数指标够用 │
 │ 30 s         │ 2            │ 已属超量                    │
 │ 15 s         │ 4            │ 成本 ×4                     │
 │ 10 s         │ 6            │ 成本 ×6，除非真需要秒级     │
 └──────────────┴──────────────┴────────────────────────────┘

 DPM 偏高的排查路径（从上游到下游）
 ┌───────────────────────────────────────────────────────────────┐
 │ ① 抓取间隔        太频繁？ → 调大低优先级 target 的 interval   │
 │ ② interval        在 pipeline 层聚合 → 降低发送频率           │
 │    processor                                                   │
 │ ③ label set 冲突  多实例 label 相同被合并 → 加 instance label  │
 │                    或提前聚合                                  │
 │ ④ recording rule  规则评估间隔太密 → 检查 rule_group interval  │
 │ ⑤ 丢弃的写入      仍计入 DPM → 看 "Discarded Metric Samples"   │
 │ ⑥ 高基数          与高 DPM 常同时出现 → 看基数管理 dashboard   │
 │ ⑦ Adaptive        手动定义规则删除用不到的指标                │
 │    Metrics                                                     │
 └───────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：**DPM 是按"序列"算的，不是按"指标名"算的**——这是最容易误解的一点。100 条序列每 15 秒抓一次 = 400 DPM；同样的 100 条序列每 60 秒抓一次 = 100 DPM。所以"降 DPM"只有三条路：减少序列数（降基数）、降低采样频率、或让多个生产者合并成更少的序列。

> 💡 **译注**：文中"dashboard 不会受益"的理由值得记住：Grafana 的 panel 在渲染宽屏时，横向像素通常在 1000–2000 之间；如果你的查询范围是 6 小时，1 分钟分辨率的原始点有 360 个，本来就远少于像素数。**只有在放大到分钟级窗口时，高分辨率数据才会真正显示出来**——这就是"抓得再细也用不上"的量化解释。

> 💡 **译注**："被丢弃的样本仍计入 DPM"是个隐形陷阱。丢弃发生在写入端（例如超过基数上限、或超出活跃序列限制），但在计费口径上它已经"到达"了。所以你会看到活跃序列数不高、账单却很高。看到这种背离时，第一件事就是查 `Discarded Metric Samples`。

> 💡 **译注**：第 4 点讲的"相同 label set 被合并"在 Kubernetes 环境里非常常见：Pod 重建后如果 `instance` 仍是旧 IP、或者你用 `__address__` 之外的方式做 target 标识，就可能让不同生产者的数据撞在一起。加一个能唯一区分的 label，既解决 DPM 尖峰，也避免数据被覆盖。

---

## 总结

**关键结论**

- Dashboard 不会受益： 大多数 panel 会把数据聚合到每像素 1 个数据点
- SLO burn rate 告警，使用短时间窗口（例如 1 分钟的错误窗口）
- 如果你每 60 秒抓取一次某个指标，这条序列的 DPM 就是 1

**行文脉络**

- 什么是 DPM？（以及它为什么存在？）
- 为什么高 DPM 通常不划算
- 什么情况下更高的 DPM 才合理
- 如何排查并降低高 DPM
- 用 dpm-finder 分析指标
- 最后感想

*（本段由正文结构与核心要点自动整理。）*
