# 用 Grafana Cloud 的 Cardinality Management 仪表盘识别未使用且成本高昂的指标

> 原文标题：Identify unused, costly metrics with Cardinality Management dashboards in Grafana Cloud
> 原文链接：https://grafana.com/blog/identify-unused-costly-metrics-with-cardinality-management-dashboards-in-grafana-cloud/
> 发布日期：2023-05-18

---


## 核心要点

- 这个 Usage 标识每 24 小时重新计算一次，以提供最新的活动视图
- 无需自己运行。 仪表盘中的 Usage 标识自动运行、每 24 小时刷新；而运行 Mimirtool 是一个手工的多步骤流程
- 根据私密预览测试者的结果，Grafana Cloud Adaptive Metrics 预计可以消除组织 20%-50% 的时序，且不影响其观测系统的能力
- 为了计算这个 Usage 标识，我们会扫描你 Grafana Cloud 账号中安装的仪表盘、告警规则与记录规则，以及你最近 30 天内执行过的查询
- 通过分析 30 天的查询日志，我们还能检测是否有人通过 Grafana Explore 或 API 调用查询该指标

## 导读

随着组织转向云原生架构、采用 Prometheus 与 Kubernetes 等工具，指标数据正在爆炸式增长。这又可能带来可观测性指标支出的激增。因此，团队一方面希望扩大指标的使用范围以改善可观测性——进而提升系统性能与可靠性——另一方面也必须留意飞涨的成本，以免这些努力在显示出有意义的结果之前就被扼杀。（全文分 3 个小节展开。）

---

我们最近发布了 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)，这是 Grafana Cloud 的一项新特性，让团队可以把未被使用与部分被使用的指标聚合为[基数更低的版本](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt)，从而降低成本。我们同时改进了成本管理工具集中的另一个部分——[Cardinality Management 仪表盘](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/cardinality-management/?pg=blog&plcmt=body-txt)，它经过升级后能更好地洞察组织对高基数指标的使用情况。而且它现在对所有 Grafana Cloud 客户开放，包括 Grafana Cloud Free 档用户。

下面我们仔细看看这些仪表盘如何帮你识别出未使用且成本高昂的指标，以及如何轻松地把它们与 Adaptive Metrics 搭配使用，从今天就开始省钱。

## 增强版 Cardinality Management 仪表盘的价值

最初的 Cardinality Management 仪表盘是[去年年底](https://grafana.com/blog/2022/10/20/how-to-manage-high-cardinality-metrics-in-prometheus-and-kubernetes/?mtm=press&pg=identify-unused-costly-metrics-with-cardinality-management-dashboards-in-grafana-cloud&plcmt=in-text)面向 Grafana Cloud Pro 与 Advanced 客户推出的，目标是展示高基数指标与标签。

现在，这些仪表盘还通过标示某个指标是否被使用来补充基数信息。这听起来像是一个小改动，但如果用得得当，它能对你的成本产生重大影响。

以前，你可以用 Cardinality Management 仪表盘轻松定位那些对组织指标支出贡献最大的高基数指标，但你不一定知道这些指标对运维是否重要。

这让采取行动变得困难。想象一下你在排查一个故障，而你依赖的指标却不见了。反过来说，如果不丢弃任何高基数指标，你可能会错过一个降低成本的简单机会。经过这次更新，你拥有了做出知情决策所需的上下文。

> 💡 **译注**：**基数（cardinality）** 指一个指标下唯一标签组合的数量，也就是时序条数。例如 `http_requests_total{path,status}` 若有 500 个 path × 5 种 status，就是 2,500 条时序。费用与存储都按时序数计费，所以「高基数」往往就是账单变大的直接原因；而标签值越多、变化越频繁（churn 高），基数越容易失控。

## 如何在 Grafana Cloud 中用 Cardinality Management 仪表盘分析指标使用情况

使用 Cardinality Management 仪表盘时，我们建议从 [Overview 仪表盘](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/cardinality-management/?pg=blog&plcmt=body-txt#cardinality-management---overview-dashboard)开始。打开后，你会看到所选数据源中基数最高的指标与标签的概要。

例如在下面的截图中，你可以看到指标 `thanos_objstore_bucket_operation_duration_seconds_bucket` 是基数最高的指标。

Overview 仪表盘最新加入的是 Usage 列。每个指标都会被标记为「used」或「unused」，取决于是否存在对它的任何引用。这个 Usage 标识每 24 小时重新计算一次，以提供最新的活动视图。

为了计算这个 Usage 标识，我们会扫描你 Grafana Cloud 账号中安装的仪表盘、告警规则与记录规则，以及你最近 30 天内执行过的查询。通过分析 30 天的查询日志，我们还能检测是否有人通过 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 或 API 调用查询该指标。后者对于那些想写脚本、以编程方式访问 Grafana Cloud 中存储指标的人来说是很常见的做法。

有了这些使用情况与基数数据，你现在可以做出知情决策。例如，你可以停止把 `thanos_objstore_bucket_operation_duration_seconds_bucket` 这个指标 remote write 到 Grafana Cloud，从而把时序数量减少约 18,000 条。你可以放心这么做，因为不会破坏任何现有仪表盘、告警或记录规则。你也知道最近 30 天内没有人查询过这个指标。

要停止把这样的指标 remote write 到 Grafana Cloud，你可以使用 Prometheus 的 [relabel configs](https://prometheus.io/docs/prometheus/latest/configuration/configuration/?#relabel_config)。它允许你[定义标签和/或指标名模式](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/usage-reduction/?pg=blog&plcmt=body-txt)来匹配特定指标，然后[定义要对这些匹配到的指标执行的动作](https://grafana.com/blog/2022/03/21/how-relabeling-in-prometheus-works/?pg=identify-unused-costly-metrics-with-cardinality-management-dashboards-in-grafana-cloud&plcmt=in-text)。要从 Grafana Agent 或 Prometheus 写入 Grafana Cloud 的数据中丢弃 `thanos_objstore_bucket_operation_duration_seconds_bucket` 指标，你可以写这样一条 relabel 规则：

```yaml
  write_relabel_configs:
  - source_labels: [__name__]
    regex: "thanos_objstore_bucket_operation_duration_seconds_bucket"
    action: drop
```

你会把这段 relabel 配置加到 Prometheus 或 Grafana Agent 的 [remote write 配置](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#remote_write)中。

如果你只想专注于未使用的指标，点击 Additional resources 链接即可获得完整列表。

在那里，你可以把未使用指标列表下载为 JSON 文档或直接预览。另外，你也可以通过 API 调用获取该列表。

### 它与 Mimirtool 的差别

你也可以从 [Mimirtool 的 analyze 命令](https://grafana.com/docs/mimir/latest/operators-guide/tools/mimirtool/?pg=blog&plcmt=body-txt#analyze)获得类似洞察，它会为 Prometheus 或 OSS Mimir / Grafana Enterprise Metrics（GEM）中的单个租户[提供指标基数与使用情况的统计](https://grafana.com/blog/2021/07/02/how-to-quickly-find-unused-metrics-and-get-more-value-from-grafana-cloud/?pg=blog&plcmt=body-txt)。

加入使用情况信息之后，Cardinality Management 仪表盘现在提供同样的功能，但还有这些额外好处：

- **无需自己运行。** 仪表盘中的 Usage 标识自动运行、每 24 小时刷新；而运行 Mimirtool 是一个手工的多步骤流程。
- **使用情况分析包含查询日志。** Mimirtool 只看仪表盘、告警与记录规则中的指标使用情况，这意味着它漏掉了通过 Grafana Explore 或 API 调用产生的临时查询。

Cardinality Management 仪表盘唯一需要注意的是：它提供的是 Grafana Cloud 中存储指标的基数与使用情况。Prometheus、Mimir 与 GEM 用户仍然可以使用 Mimirtool。

下图示意「发现 → 决策 → 执行」两条路径的分工：

```
   Grafana Cloud
   ┌────────────────────────────────────────────────────────────┐
   │ Cardinality Management 仪表盘                              │
   │  · 高基数指标 / 标签 Top 列表                              │
   │  · Usage 列：used / unused（每 24h 重算）                  │
   │     数据来源：仪表盘 + 告警规则 + 记录规则 + 30 天查询日志 │
   └───────────────────────┬────────────────────────────────────┘
                           │ 人工判断
        ┌──────────────────┴───────────────────┐
        ▼                                      ▼
  手工方案：改 relabel config            自动化方案：Adaptive Metrics
  write_relabel_configs                  · 识别 unused + partially used
  action: drop                           · 自动给出 drop_labels 建议
        │                                · 通过 API / CLI 应用
        ▼                                      ▼
  需逐个改 Agent / Prometheus 配置        无需改采集端配置
        └──────────────────┬───────────────────┘
                           ▼
                   时序数下降、账单下降
```

前者适合「整条指标不要了」，后者适合「指标还要，但标签太多」。

## 把 Cardinality Management 与 Adaptive Metrics 搭配使用来省钱

如我们所述，Cardinality Management 仪表盘帮助你对自己的指标做出知情决策，但并不是每个人都愿意走手工流程去改这些指标。可观测性团队与开发者必须编写所需的 relabel 配置，并更新可能成百上千个 Grafana Agent 或 [Prometheus](https://prometheus.io/docs/introduction/faq/#what-is-the-plural-of-prometheus) 的配置。在某些情况下，负责可观测性的团队甚至无权访问这些配置文件，使得推出所需改动变得困难甚至不可能。

此外，指标的使用并非二元状态。某个指标可能被某些查询使用，但真正被访问的只是它标签的一个子集。如果只盯着完全未被使用的指标，你就限制了自己降基数——以及省钱——的潜力。

[Grafana Cloud 的 Adaptive Metrics 特性](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)正面解决了这些局限。除了识别未使用指标，它还能发现部分被使用的指标——即那些在某种意义上被使用了、但其中有些标签从不被需要的指标。在此基础上，它强大的聚合引擎可以为你剥离未使用的标签，生成这些未使用与部分使用指标的低基数版本。

这个聚合引擎是 Grafana Cloud 的一部分，可通过 API 或 CLI 配置，因此应用——以及必要时回退——指标聚合的成本极低。由于 Adaptive Metrics 会分析你的使用模式，它推荐的聚合规则能保证你的仪表盘、告警、记录规则与历史查询行为与聚合前保持一致；无需重写。

根据私密预览测试者的结果，Grafana Cloud Adaptive Metrics 预计可以消除组织 20%-50% 的时序，且不影响其观测系统的能力。

Grafana Cloud Adaptive Metrics 现已面向所有 Grafana Cloud 档位开放公开访问计划。[在此申请使用](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt#signup)。如果你想进一步了解这个新特性，欢迎报名我们在[美洲](https://grafana.com/go/webinar/prometheus-cost-optimization-with-grafana-cloud-adaptive-metrics/?pg=blog&plcmt=body-txt)与[亚太](https://grafana.com/go/webinar/prometheus-cost-optimization-with-grafana-cloud-adaptive-metrics-apac/?pg=blog&plcmt=body-txt)的即将举行的网络研讨会。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这个 Usage 标识每 24 小时重新计算一次，以提供最新的活动视图
- 无需自己运行。 仪表盘中的 Usage 标识自动运行、每 24 小时刷新；而运行 Mimirtool 是一个手工的多步骤流程
- 根据私密预览测试者的结果，Grafana Cloud Adaptive Metrics 预计可以消除组织 20%-50% 的时序，且不影响其观测系统的能力

**行文脉络**

- 增强版 Cardinality Management 仪表盘的价值
- 如何在 Grafana Cloud 中用 Cardinality Management 仪表盘分析指标使用情况
- 把 Cardinality Management 与 Adaptive Metrics 搭配使用来省钱

*（本段由正文结构与核心要点自动整理。）*
