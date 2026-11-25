# Grafana Cloud 中的查询公平使用：它是什么，如何影响你的日志可观测性实践

> 原文标题：Query fair usage in Grafana Cloud: What it is and how it affects your logs observability practice
> 原文链接：https://grafana.com/blog/query-fair-usage-in-grafana-cloud-what-is-it-and-how-it-affects-your-logs-observability-practice/
> 发布日期：2026-04-07

---


## 核心要点

- 公平使用阈值：5,000 GB
- 可计费 GB = max(50, 7,000 / 100) = max(50, 70) = 70 GB
- 所以你会按 Grafana 合同中约定的每 GB 费率，为 70 GB 而非 50 GB 付费
- 缩小时间范围：选择更小的时间窗口，而不是默认查询"最近 30 天"
- 检查评估周期与间隔周期，让它们的间隔与所查询的时间量相匹配。也就是说，每分钟执行一次的规则，其查询范围应当为 1m

## 导读

该 dashboard 会按 query bytes 与 query count 展示查询用量的拆分，分为查询类型、dashboard、grafana-alert 以及 Explore/other。对每种类型，都有若干行展示最高用量查询的更详细信息，包括：（全文分 4 个小节展开。）

---

- 发起查询的原始语句
- 提交查询的 Grafana 用户名（如适用）
- 规则与 dashboard 名称
- 以字节计的查询大小
- 查询执行频率

以下是该 dashboard 中各个面板的说明：

- **Grafana-alerts** 指在 Grafana 中由 Grafana Alerting 管理的规则，位置在 **Home** > **Alerts & IRM** > **Alerting**。这些规则可以是 alert，也可以是 recording rule。它们与你通过 Grafana Cloud API 用 `cortextool` 或 `lokitool` 上传到 Loki 的规则是分开的。
- **Explore/other** 指针对 Loki 执行的一类查询，来源是 Explore 页面。它不包含来自 Grafana Logs Drilldown 应用的查询。它还包括来自非 Grafana 前端来源（例如 `logcli`）的查询。Explore 的查询在 dashboard 中通常会有 `grafana_username` 字段，而其它来源的查询没有。
- **Estimated interval** 是对该查询在所选时间范围内运行频率的估算。它等于该查询运行的次数除以总时间范围。

## 理解你的 Grafana Cloud 日志账单

到这里，你已经了解了什么是查询公平使用、在账单 dashboard 的哪里查看它，以及如何判断查询用量的来源。接下来我们来理解它如何影响你的月度账单。

Grafana Cloud 通过以下组成部分来计算日志用量：

- **GBs ingested（摄入 GB 数）**：每月摄入 Grafana Cloud 的总 GB 数。
- **GBs retained（保留）**：日志数据在 Grafana Cloud 内保留多长时间。

最短保留期为 30 天，你可以以 30 天为单位追加保留期。保留期可以按 stack 定制，也可以按同一 stack 内的单个 stream 定制。要启用该能力，请联系 Grafana Support。

> **注意：**保留期的变更不追溯生效。保留期提高后，当前日志会按新的保留期存储，但已经超出旧保留期的日志不会被找回。

## **计费计算**

计费基于用量，而用量由以下主要因素决定：

- 每月摄入的 GB 数
- 保留月数

> **注意：**对于每月查询 GB 数超出 100 倍公平使用政策的客户，适用以下计费计算：
>
> `logs billable gb = max(ingested gb, queried gb / fair use query ratio)`
>
> 该计算在 per-stack 层面进行。
>
> 尽管你随时都能看到自己的查询公平使用情况，但只会在每月月初针对上一个月计费。通常在一个计费周期早期，你的用量比率会很高，但随着月份推进、更多日志被发送进来，这个比率往往会下降。

### **示例**

- 摄入：50 GB
- 查询：7,000 GB
- 公平使用阈值：5,000 GB

可计费 GB = max(50, 7,000 / 100) = max(50, 70) = **70 GB**

所以你会按 Grafana 合同中约定的每 GB 费率，为 **70 GB** 而非 50 GB 付费。

## 管理你的查询公平使用成本

既然我们已经走完了用量政策以及它如何影响成本，最后给出一些避免将来超额的建议。

### 建议

过量查询的一个常见来源是配置不当的 Grafana/Loki 托管告警规则——例如查询一小时的数据，却每分钟执行一次该查询。

对使用 Loki 数据源的告警规则：

- 对所有规则使用 instant query 而不是 range query。instant query 只执行一次，为 label selector 匹配到的每个 series 产生一个数据点。range query 实质上是把 instant query 执行多次。更多细节参见 [How to run faster Loki metric queries with more accurate results](https://grafana.com/blog/2023/07/05/how-to-run-faster-loki-metric-queries-with-more-accurate-results/?pg=query-fair-usage-in-grafana-cloud-what-is-it-and-how-it-affects-your-logs-observability-practice&plcmt=in-text) 这篇博客。
- 检查评估周期与间隔周期，让它们的间隔与所查询的时间量相匹配。也就是说，每分钟执行一次的规则，其查询范围应当为 `1m`。

> **注意：**我们也建议检查由调度器执行的告警规则（recorded queries）。

### 公平查询使用的最佳实践

要保持在公平使用政策之内并优化性能：

- **尽早过滤**：在查询开头（例如在 LogQL 中）使用 label selector 与 log pipeline filter，在施加更复杂的操作之前先缩小数据集。
- **避免宽扫描**：对扫描大时间范围或整个数据集的查询要谨慎，尤其是在使用 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=query-fair-usage-in-grafana-cloud-what-is-it-and-how-it-affects-your-logs-observability-practice&plcmt=in-text) 时。
- **缩小时间范围**：选择更小的时间窗口，而不是默认查询"最近 30 天"。
- **使用聚合与 recording rule**：定义 Prometheus recording rule，把频繁使用、资源密集的表达式预先计算成新的 metric。查询这些预聚合的 metric 比临时计算它们高效得多。
- **避免大量使用通配符的过滤**：它们会迫使 Loki 扫描海量数据，快速消耗你的查询用量。一个精确的 label selector，比如 `{cluster="us-central1"}`，可以把搜索空间从例如 100 TB 降到 1 TB。
- **明智地使用 label**：Loki 的索引模型会奖励良好的 label 设计。更多细节请见我们的 [Loki label 简明指南](https://grafana.com/blog/the-concise-guide-to-grafana-loki-everything-you-need-to-know-about-labels/?pg=query-fair-usage-in-grafana-cloud-what-is-it-and-how-it-affects-your-logs-observability-practice&plcmt=in-text)。
- **优化告警规则**：确保你基于日志的告警规则遵循最佳实践，因为它们是查询用量过多的常见原因。想了解更多如何处理定义不良的告警规则，请见我们的[相关文档页面](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/reduce-costs/logs-costs/control-query-usage-costs/?pg=query-fair-usage-in-grafana-cloud-what-is-it-and-how-it-affects-your-logs-observability-practice&plcmt=in-text)。
- **监控用量 dashboard**：定期查看 Grafana Cloud 门户中的 "Billing and Usage" dashboard，理解你的消耗模式，并为意外尖峰配置告警。你还可以使用 Grafana 的 "Usage insights" 功能（在 Grafana Enterprise 与 Grafana Cloud 中可用）来识别高消耗查询或未使用的 dashboard。

## 配置 Loki 查询限制策略

如果所有努力都试过、最佳实践也全都到位，你的公司仍然超出查询公平使用政策，Grafana 最近引入了一种方式，基本上就是搭起护栏来阻止昂贵查询。

> **注意：**Loki 查询限制策略目前处于[公开预览（public preview）](https://grafana.com/docs/release-life-cycle/?pg=query-fair-usage-in-grafana-cloud-what-is-it-and-how-it-affects-your-logs-observability-practice&plcmt=in-text)。Grafana Labs 提供有限支持，在正式可用之前可能发生破坏性变更。
>
> 该功能默认禁用。请联系 Grafana Support 通过 `lokiQueryLimitsContext` feature flag 启用查询限制策略。

Loki 查询限制策略对用户如何查询你的 Grafana Cloud Logs 数据提供细粒度控制。你可以把这些策略配置为[access policy](https://grafana.com/docs/grafana-cloud/security-and-account-management/authentication-and-permissions/access-policies/?pg=query-fair-usage-in-grafana-cloud-what-is-it-and-how-it-affects-your-logs-observability-practice&plcmt=in-text) 上的属性，以限制查询结果大小。

当查询超出配置的限制时，用户会收到有意义的错误信息，说明查询为何被拒绝以及如何调整。

### 查询限制策略如何工作

查询限制策略以 `lokiQueryPolicy` 属性的形式施加在 access policy 上。当用户使用与某个配置了查询限制的 access policy 关联的 token 发起请求时，Loki 会在执行前用这些限制校验查询的整个时间范围。

查询限制策略不会对 Loki managed alert 或 Grafana managed alert 强制执行。

想了解更多关于 **Loki 查询限制策略**及其配置方式，请见 [Grafana 文档链接](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/logs-costs/log-query-limit-policies/?pg=query-fair-usage-in-grafana-cloud-what-is-it-and-how-it-affects-your-logs-observability-practice&plcmt=in-text)。

下图示意"查询 GB 数"如何转化为计费 GB：

```
   每月摄入 ingested = 50 GB        每月查询 queried = 7000 GB
          │                                  │
          │                                  ▼
          │                      fair use ratio = 100
          │                      queried / 100 = 70 GB
          │                                  │
          └──────────────┬───────────────────┘
                         ▼
        billable gb = max(ingested gb, queried gb / ratio)
                    = max(50, 70) = 70 GB
                         │
                         ▼
              按合同单价 × 70 GB 计费（而非 50 GB）
```

> 💡 **译注**：这条公式的直觉是——**摄入量与查询量取大者，防止"存得少、扫得多"的滥用**。`max()` 而不是求和，意味着正常用户（查询量适度）不受影响：只有当查询量超过摄入量的 100 倍时才被抓到，而那通常不是正常分析行为，而是告警规则或 dashboard 配置出了问题。文中那个"每分钟跑一次、却查询一小时范围"的例子就是典型：range query 实质是多次 instant query 的叠加，改成 instant query + 把 range 对齐到 `1m`，用量能差两个数量级。另一个细节值得注意：**计费在月初针对上月结算**，所以周期早期的比率偏高是正常现象，不要看着比率高就急着砍查询。最后，查询限制策略（`lokiQueryPolicy`）是"护栏"而非"配额"——它按 access policy 施加、在执行前校验整个时间范围，因此能在最前面就拒掉昂贵查询；但它对 alert 不生效，这也是为什么要单独把告警规则拿出来做优化。

---

## 总结

**关键结论**

- 公平使用阈值：5,000 GB
- 可计费 GB = max(50, 7,000 / 100) = max(50, 70) = 70 GB
- 所以你会按 Grafana 合同中约定的每 GB 费率，为 70 GB 而非 50 GB 付费

**行文脉络**

- 理解你的 Grafana Cloud 日志账单
- **计费计算**
- 管理你的查询公平使用成本
- 配置 Loki 查询限制策略

*（本段由正文结构与核心要点自动整理。）*
