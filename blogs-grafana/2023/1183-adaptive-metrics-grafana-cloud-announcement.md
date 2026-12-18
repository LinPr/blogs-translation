# 隆重推出 Adaptive Metrics：Grafana Cloud 的全新成本管理特性

> 原文标题：Introducing Adaptive Metrics: A new cost management feature in Grafana Cloud
> 原文链接：https://grafana.com/blog/adaptive-metrics-grafana-cloud-announcement/
> 发布日期：2023-05-10

---


## 核心要点

- 在我们自己的运维环境（监控支撑 Grafana Cloud 的基础设施）中，Adaptive Metrics 帮助我们识别并实现了时序数量减少 40%
- 平均而言，Adaptive Metrics 用户可以通过把未使用与部分使用的指标聚合为基数更低的版本，把时序数量减少 20%-50%
- 这相当于基数降低 92%，同时保证现有仪表盘、告警、记录规则与历史查询继续正常工作
- 这是一个部分被使用的指标，共有 10 个标签
- 应用这条建议的聚合，可以让用户把与该指标相关的总时序数减少约 5,000 条

## 导读

在我们自己的运维环境（监控支撑 Grafana Cloud 的基础设施）中，Adaptive Metrics 帮助我们识别并实现了时序数量减少 40%；平均而言，Adaptive Metrics 用户可以通过把未使用与部分使用的指标聚合为基数更低的版本，把时序数量减少 20%-50%；这相当于基数降低 92%，同时保证现有仪表盘、告警、记录规则与历史查询继续正常工作。全文分 3 个小节展开。

---

> 更新：在 2023 年 11 月 14 日的 ObservabilityCON 2023 开幕主题演讲中，我们宣布 Adaptive Metrics 已在 Grafana Cloud 的所有档位正式可用，包括我们慷慨的永久免费档。想进一步了解 Adaptive Metrics 以及 Grafana Cloud 中其他成本管理工具，请阅读我们[近期的博客文章](https://grafana.com/blog/2023/11/14/grafana-cloud-cost-management-tools-for-metrics-logs-and-more/?pg=adaptive-metrics-grafana-cloud-announcement&plcmt=in-text)。
>
> 你已经说服组织相信云原生是前进方向。你力挺 [Kubernetes](https://grafana.com/solutions/kubernetes/?pg=adaptive-metrics-grafana-cloud-announcement&plcmt=in-text)，信奉 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)。你把多个团队引入到集中式可观测性平台。然后你打开最新账单，看到发票上*一大片*逗号，心里一沉。听起来耳熟吗？

我们深知这带来的痛苦。随着云原生环境中[指标基数不断增长](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=adaptive-metrics-grafana-cloud-announcement&plcmt=in-text)，存储与检索数据的成本也随之上升。这种增长可能非常迅速，导致成本失控，对规划与预算造成负面影响，甚至让人对可观测性指标的价值产生怀疑。

我们一直在寻找让可观测性更具成本效益的方法，因此很高兴宣布 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=adaptive-metrics-grafana-cloud-announcement&plcmt=in-text)——这是 Grafana Cloud 的一项新特性，让团队可以把未被使用与部分被使用的指标聚合为基数更低的版本，从而降低成本。这一发布紧随我们对 [Cardinality Management 仪表盘](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/cardinality-management/?pg=blog&plcmt=body-txt)的更新（现已在所有 Grafana Cloud 方案中可用，包括我们的永久免费方案），后者可用于识别环境中未被使用的指标。

*Adaptive Metrics 目前处于公开访问计划中，面向 Grafana Cloud 所有档位的用户，包括我们慷慨的[永久免费档](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。如果你有兴趣在自己的 Grafana Cloud 环境中试用 Adaptive Metrics，请在 Grafana Cloud 汉堡菜单的* ***Apps*** *下找到 Adaptive Metrics 插件。*

本文中，我们将探讨 Adaptive Metrics 如何工作，以及它为那些苦于 Prometheus 环境成本与基数快速上升的组织带来的价值。我们还会分享在 Grafana Labs 内部运维环境中的真实成效，以及部分客户的实际体验。

> 💡 **译注**：Adaptive Metrics 是 Grafana Cloud 的自动降基数能力：它扫描你的告警规则、记录规则、仪表盘与近 30 天查询日志，判断每个指标的标签是否真正被用到，再把未被使用的标签聚合掉，生成基数更低的等价指标。关键在于「不破坏既有查询」——被保留的标签组合仍然能支撑现有面板与告警。

## 什么是 Adaptive Metrics？

Adaptive Metrics 是 Grafana Cloud 中的一项指标管理与基数优化特性，让团队通过聚合来识别并消除未被使用的时序数据。

手工分析数百万条时序的使用模式可不是胆小者能做的事。这是一种繁琐而不完美的实践：你需要梳理一个指标可能被用到的所有方式，包括仪表盘、记录规则、告警规则、Grafana Explore 中的临时查询，以及调用查询 API 的自动化脚本。把这些使用信号汇总起来不仅费劲，还风险很高。一旦判断失误，你可能删掉某个支撑关键仪表盘或告警的指标，损害自己观测系统的能力。Adaptive Metrics 把猜测从流程中去掉，为你节省时间、带来安心。

但仅仅理解使用情况还不够。即使你知道什么在被用、什么没被用，又该如何据此采取行动来降低成本？Adaptive Metrics 旨在闭合这条*从洞察到行动*的环路——它不仅提供分析引擎，还提供聚合引擎。它对使用模式的分析会转化为「哪些指标可以聚合」的建议，随后可在 Grafana Cloud 中应用。

在我们自己的运维环境（监控支撑 Grafana Cloud 的基础设施）中，**Adaptive Metrics 帮助我们识别并实现了时序数量减少 40%**。若干早期访问客户也已经应用了我们推荐的聚合，消除了数百万条时序。

「我们会密切关注指标与成本消耗，过去我们手工评估每个指标来决定丢弃哪些，这极其耗时且枯燥，」SailPoint 的 DevOps 工程师 Lydia Clarke 说。「Grafana Cloud Adaptive Metrics 为我们简化了这个过程——它生成针对我们环境定制的建议，把花在这上面的时间减少了一半。真希望我早点有这个功能。」

## Adaptive Metrics 如何助力指标管理

我们相信每个可观测性部署都是独特的，「一刀切」并不可取。因此，我们希望找到一种更有针对性的节省方式：既不牺牲回答系统问题的能力，也不要求你重构标签或告警。

Adaptive Metrics 基于你云环境中的实际使用情况推荐应聚合哪些指标。随后它会持续重新分析你的使用情况，并更新建议以反映可观测性需求的变化。这让它能够「自适应」地调整建议以贴合你。

Adaptive Metrics 的工作方式如下：

### 识别哪些指标未被使用

Adaptive Metrics 分析进入 Grafana Cloud 的每个指标，并将其与用户访问、使用该指标的方式做比对。具体而言，它会检查每个指标是否：

1. 被用于告警规则或记录规则。
2. 被用于支撑某个仪表盘。
3. 通过 Grafana Explore 或我们的 API 被临时查询。

要回答前两个问题，它会分析用户托管 Grafana 中的告警规则、记录规则与仪表盘。要回答第三个问题，它会查看用户最近 30 天的查询日志。借助这三个信号，Adaptive Metrics 判断某个指标是未被使用、部分被使用，还是可观测性生态中不可或缺的一部分。

- **未使用的指标。** 基于上述三个信号，该指标从未被引用。
- **部分使用的指标。** 指标被访问，但它通过标签被切分成许多时序，而人们只用到其中一小部分。
- **已使用的指标。** 该指标上的所有标签都被用于切分与组合数据。

我们在 150 多个客户环境中做的初步测试显示，平均而言，**Adaptive Metrics 用户可以通过把未使用与部分使用的指标聚合为基数更低的版本，把时序数量减少 20%-50%。**

### 生成建议

Adaptive Metrics 通过消除时序为用户实现节省，同时不牺牲可观测性。它不会采取「一斧子砍掉」的做法直接丢弃指标，而是专注于把未使用与部分使用的指标聚合为基数更低的版本。

为确定如何最佳地聚合某个指标，Adaptive Metrics 不只看你的使用模式。它还会分析[指标类型](https://prometheus.io/docs/concepts/metric_types/)（是 counter 还是 gauge？）、关联的标签值数量，以及变化率（churn，即一条时序存活多久）等因素，从而给出高效的聚合建议。

对于未被使用的指标，Adaptive Metrics 建议聚合掉那些贡献了大部分基数的标签，同时保留其余标签。

例如，在 Grafana Labs 环境中，我们注意到指标 `apiserver_audit_event_total` 在 30 天内既未被任何记录规则、告警、查询日志或仪表盘使用，却占据了 3,130 条时序。Adaptive Metrics 没有把整个未使用指标丢弃，而是对标签 `{instance}` 做聚合——这是基数最高、churn 最高的标签。

**应用该聚合后，我们把总时序数降到 88 条——该指标的基数减少了 96.9%**——同时仍保留与该指标相关的其他所有标签。这样我们就两全其美：既保留了该指标的部分痕迹，让开发者将来仍能发现它，又以成本高效的方式做到，不必花大价钱摄入与存储它。

对于部分使用的指标，Adaptive Metrics 会推荐一种尊重既有访问模式的聚合方案。已被使用的标签被保留，其余则移除。

例如，下面来自我们环境的例子展示了 Adaptive Metrics 对指标 `grafana_http_request_duration_seconds_bucket` 的建议。这是一个部分被使用的指标，共有 10 个标签。在引用该指标的两个仪表盘与 18 次查询中，Adaptive Metrics 判定 `{cluster, container, job, le, method, namespace, status_code}` 这些标签是必要的，而 `{handler, instance, pod}` 则不是。

基于这项分析，Adaptive Metrics 建议对未使用的标签做聚合（`drop_labels:`），其余保持不动（`keep_labels`）。**应用这条建议的聚合，可以让用户把与该指标相关的总时序数减少约 5,000 条**。这相当于基数降低 92%，同时保证现有仪表盘、告警、记录规则与历史查询继续正常工作。

### 实现基数下降（与成本节省）

是否应用 Adaptive Metrics 推荐的聚合由用户自行决定。你可以直接采纳建议并通过 [CLI 或 API](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=in-text#cli-workflow) 应用它们，因为你知道该指标既有的用法（仪表盘、规则与临时查询）会继续可用。

你也可以修改建议，或完全跳过其中一部分。这样你可以保留那些希望留着的指标或标签，无论它们最近是否被使用。你还可以应用 Adaptive Metrics 未曾建议的聚合规则。比如，即使某个高基数标签正被某个仪表盘使用，你也可以决定把它聚合掉——因为你觉得维持那个仪表盘可用并不值得付出存储该指标的成本。总体而言，这种灵活性体现了我们的信念：你才是自己可观测性系统的专家，可以选择适合自己的权衡。

我们看到客户会组合使用这些方式，有时还会拉上开发团队、在聚合某指标前先告知他们。

### 按需调整聚合

虽然聚合的概念并不新鲜、其他时序数据库也有，但 Adaptive Metrics 的独特之处在于能够推荐尊重你使用模式的定制化聚合，因此不需要你重写仪表盘、告警规则、记录规则或此前执行过的查询。

随着时间推移，我们理解指标使用情况会变化。因为我们知道自己无法预测未来，所以 Adaptive Metrics 让移除聚合与应用聚合同样简单。一旦用户告诉 Adaptive Metrics 停止聚合某个当前正被聚合的指标，该指标此后就会以完整基数状态被存储。

简而言之，Adaptive Metrics 始终在更新其建议，以满足你不断变化的需求、反映当前用法下的最优选择。

下图示意 Adaptive Metrics 的处理闭环：

```
   ┌──────────────────────────────────────────────────────────────┐
   │  1. 采集使用信号                                             │
   │     · 告警规则 / 记录规则                                    │
   │     · 仪表盘引用                                             │
   │     · 近 30 天查询日志（Explore / API）                      │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ┌──────────────────────────────────────────────────────────────┐
   │  2. 分类：unused / partially used / used                     │
   │     + 分析 metric type、标签值数、churn                       │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ┌──────────────────────────────────────────────────────────────┐
   │  3. 给出聚合建议（drop_labels / keep_labels）                │
   │     · 保留被引用的标签组合，其余聚合掉                        │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
        ┌──────────────────────┴───────────────────────┐
        ▼                                              ▼
  应用（CLI / API）                            修改 / 跳过 / 自定义
        │                                              │
        └──────────────▶ 时序量下降 ──────────────────┘
                               │
                               ▼
                    持续重分析，建议随之更新
```

关键在于「建议—应用—重分析」的持续循环，而非一次性清理。

## 如何在 Grafana Cloud 中上手 Adaptive Metrics

在对有限数量客户成功完成私密预览之后，我们很高兴把 Adaptive Metrics 的访问扩展到所有希望控制指标量、优化基数、降低成本的 Grafana Cloud 用户。

想了解更多关于 Adaptive Metrics 的内容，请查看我们的 [Adaptive Metrics 网页](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)与[文档](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 在我们自己的运维环境（监控支撑 Grafana Cloud 的基础设施）中，Adaptive Metrics 帮助我们识别并实现了时序数量减少 40%
- 平均而言，Adaptive Metrics 用户可以通过把未使用与部分使用的指标聚合为基数更低的版本，把时序数量减少 20%-50%
- 这相当于基数降低 92%，同时保证现有仪表盘、告警、记录规则与历史查询继续正常工作

**行文脉络**

- 什么是 Adaptive Metrics？
- Adaptive Metrics 如何助力指标管理
- 如何在 Grafana Cloud 中上手 Adaptive Metrics

*（本段由正文结构与核心要点自动整理。）*
