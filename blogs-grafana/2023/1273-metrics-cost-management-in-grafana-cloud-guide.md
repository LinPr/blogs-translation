# Grafana Cloud 指标成本管理完全指南

> 原文标题：A complete guide to metrics cost management in Grafana Cloud
> 原文链接：https://grafana.com/blog/metrics-cost-management-in-grafana-cloud-guide/
> 发布日期：2023-08-26

---


## 核心要点

- 事实上，我们在 150 多个客户环境中的初步测试显示，平均而言，Adaptive Metrics 用户可以把时间序列量减少 20%-50%
- Prometheus 的默认 scrape_interval 是 15 秒，在 Grafana Cloud 中即 4 DPM
- 通常，不那么关键的指标可以设为 60 秒的 scrape_interval，这最多能把成本降低 50%
- 它会分析告警规则、记录规则、仪表盘，以及 Grafana Cloud 中 30 天的查询日志，以判定某个指标是未使用、部分使用，还是可观测性生态中不可或缺的一部分
- count_over_time(scrape_samples_scraped[1m])

## 导读

宏观经济会给组织带来很大的降本压力，通常中央 SRE 与平台工程团队会成为被审视的焦点。我们见过无数团队采用的一种常见变通做法是：**以节省成本为名，减少摄入的指标数量，从而牺牲可观测性**。但对集中式的 SRE/可观测性团队来说，面对宏观环境的正确回应不该是"少监控"，而应该是"更聪明地监控"。（全文分 6 个小节展开。）

---

这篇博客中，我们会回顾组织过去应对指标管理的几种常见方式。我们也会分享 Grafana Cloud 如何塑造指标管理的未来，拆解其中的框架与特性，帮助组织在扩展规模的同时保持对成本的控制。

## SRE 团队管理指标成本的五种常见方式

### 1. 回头找开发者

回去找应用团队，让他们停止发送没有价值的指标，以降低可观测性成本。

- **优点：** 把问题扼杀在摇篮里。如果你一开始就不产生这些指标，成本就不会是问题。每个服务团队最了解自己的指标，也有权决定丢什么、或干脆不产生什么。
- **取舍：** 需要多方协调与认同。团队花时间实施改动的期间，你的预算还在烧。而且由于缺乏洞察来判断什么才算"有价值"的指标，可能把关键指标给丢了。

### 2. 造数据孤岛

当在主指标提供方那里扩展指标变得太贵时，在组织内各处起 Prometheus 来承载溢出的指标。

- **优点：** 简单、快速、省钱。
- **取舍：** 这是临时方案。随时间推移扩展 Prometheus 有[它自己的挑战](https://grafana.com/blog/2022/07/28/how-grafana-mimir-helped-pipedrive-overcome-prometheus-scalability-limits/?pg=metrics-cost-management-in-grafana-cloud-guide&plcmt=in-text)。而且数据分散在不同系统里，事故期间要关联不同信号极其困难。

### 3. 造新的手工流程

通过逐行翻查规则、告警与仪表盘来分析指标使用情况，找出可以丢弃或减少的标签。

- **优点：** 由数据与启发式方法引导的聪明做法。不牺牲可观测性，因为你只丢没在用的指标或标签。
- **取舍：** 消耗宝贵资源。这个过程也极其耗时、繁琐。

### 4. 造内部自研方案

自己动手，构建满足自身需求的定制方案。

- **优点：** 专门为目的而造、由受问题影响的人来造，最有可能满足你的全部需求。
- **取舍：** 从关键项目中抽走了资源（人力与时间），去专注造一个定制方案。SRE 本应用于扩展可观测性、建立最佳实践并接入团队，现在却把宝贵的时间与技能花在构建与维护这套方案上。

### 5. 什么都不做

把问题继续推远。

- **优点：** 维持现状。把问题往后推，指望它自己消失或者别人会给出方案，同时专注去补不那么关键的窟窿。
- **取舍：** 什么都不做的代价在将来可能很贵。你很可能积累技术债，而日后偿还它会更贵。你也无法把新团队或新应用接入可观测性平台，这会影响上市时间与收入。你的可观测性系统可能无法扩展，最终被汹涌的指标量压垮。

这些客户的共同主题是：**在他们选定的可观测性平台内部**优化指标时的挣扎。

Grafana Cloud 提供了一套创新且可靠的方案，成本可预测，并有一整套集中式工具，让你在同一个平台内优化、归因并持续监控遥测数据的增长。

> *"我们会仔细盯住指标与成本消耗，过去是人工逐条评估每个指标以判断该丢什么，那是个极其耗时且乏味的过程。**Grafana Cloud Adaptive Metrics 通过为我们的环境量身生成建议，把这一过程简化，花费的时间减半。**我希望这个特性来得更早一些。"*
>
> **—— Sailpoint 的 DevOps 工程师**

以下是 Grafana Cloud 为帮助你实施高性价比可观测性策略而聚焦的四个关键领域。目标是什么？**在成本可预测的前提下扩展你的指标，并识别、滤除低价值指标。**

## 审视（Inspect）：是什么推高了我的账单？

> **你应该能回答的问题：**
>
> 1. 我能拿到月度指标用量及关联成本的明细拆解吗？
> 2. 我能跟踪我的消费承诺（spend commit）与消耗速度吗？
> 3. 我能确定哪些指标在推高成本吗？

这个阶段是关于理解可观测性成本的基本驱动因素。例如：你相对消费承诺的进度如何？消耗速率有多快？你的可观测性账单与基础设施账单相比如何？我们发现客户把可观测性支出占总 IT 支出的比例（< 10%）当作北极星指标。

如果你发现这些问题难以回答（也就是：你没有开箱即用的账单仪表盘来拆解用量，也没有任何可辨识的方式弄清月度账单究竟为何上升），那么是时候重新评估你的可观测性栈了。

### Grafana Labs 如何帮忙

Grafana Cloud 提供[账单/用量仪表盘](https://grafana.com/grafana/dashboards/7651?pg=metrics-cost-management-in-grafana-cloud-guide&plcmt=in-text)这类工具，配合直白的计价框架——[活跃序列（active series）与每分钟数据点数（DPM）](https://grafana.com/docs/grafana-cloud/account-management/billing-and-usage/active-series-and-dpm/?pg=metrics-cost-management-in-grafana-cloud-guide&plcmt=in-text)——获得**月度用量的详细拆解**。有了这些开箱即用的仪表盘，客户不仅获得用量的透明度，还获得了在扩展过程中系统性应对指标爆炸的工具。除开箱即用的仪表盘之外，我们也看到客户借助 Grafana 可视化的能力构造自定义仪表盘，对自己成本的走势给出可视化摘要。

Grafana Cloud 的所有套餐（Free、Pro、Advanced）还都包含一套[基数管理仪表盘（cardinality management）](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/cardinality-management/?pg=blog&plcmt=body-txt)，用于识别高基数指标，以及推高你账单的那些指标上的标签。这些仪表盘让你看清这些高基数指标中哪些在用、哪些没在用，从而在你决定删除未使用指标以降账单时有可行动的洞察。

## 归因（Attribute）：是谁在推高账单？

> **你应该能回答的问题：**
>
> 1. 哪个团队、应用或环境（dev vs. prod）在推高账单？
> 2. 我能用这些数据在内部做 showback（展示分摊）或 chargeback（内部计费）吗？

如果你拥有展示账单与用量走势的数据，作为集中式可观测性团队，你可能想知道谁该为用量上涨负责，具体是哪些团队与环境对基数的贡献最大。常常有人（意外或无意地）引入了一个取值极多的新标签，导致整体序列数迅速上涨。（[在我们的博客上了解更多关于基数尖峰的内容。](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=metrics-cost-management-in-grafana-cloud-guide&plcmt=in-text)）

### Grafana Labs 如何帮忙

Grafana Cloud Advanced 包含[用量组（usage groups）](https://grafana.com/blog/2022/08/11/grafana-usage-insights-how-to-track-who-is-sending-what-metrics-to-your-stack-in-grafana-cloud/?pg=blog&plcmt=body-txt)，帮助识别你环境中指标量的来源。**你可以按时间跟踪带有某个标签或某组标签的时间序列数量，从而理解不同团队、环境或应用如何贡献到你的整体序列数。**由于这些数据以时间序列形式提供，你可以很容易在 Grafana 仪表盘上定位到某个时点的某次变更如何导致了可观测性账单的上涨。

此外，对集中式可观测性团队来说，用量组可以用来把遥测消耗关联到团队或环境，并进一步做 showback 或 chargeback。

## 优化（Optimize）：我怎样才能立刻降低可观测性账单？

> **你应该能回答的问题：**
>
> 1. 我如何通过移除未使用指标来最大化可观测性支出的价值？
> 2. 我能安全地丢弃未使用的指标吗？
> 3. 我能主动管理这个过程吗？

这个阶段聚焦于随着规模增长而优化遥测的各类杠杆。突然涌向可观测性栈的基数尖峰会造成系统压力（增加内存溢出错误或崩溃）以及账单上涨。

### Grafana Labs 如何帮忙

[Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=metrics-cost-management-in-grafana-cloud-guide&plcmt=in-text) 是 Grafana Cloud 中的成本管理特性，帮助集中式可观测性团队识别并消除未使用的指标，从而最大化可观测性支出的效率与 ROI。**指标在摄入时被转换为基数更低的版本，方式是聚合掉低价值的标签，从而减少客户持久化的时间序列总数，进而降低账单。**

Adaptive Metrics 会分析进入 Grafana Cloud 的每个指标，并将其与用户访问和交互该指标的方式做比较。它会分析告警规则、记录规则、仪表盘，以及 Grafana Cloud 中 30 天的查询日志，以判定某个指标是未使用、部分使用，还是可观测性生态中不可或缺的一部分。

- **未使用指标：** 上述三种信号中都没有对该指标的引用。
- **部分使用指标：** 该指标被访问，但它被标签切分成许多时间序列，而人们只用其中一小部分。
- **使用中的指标：** 该指标上的所有标签都被用于切分数据。

为了判断如何最好地聚合某个指标，Adaptive Metrics 不只看你的使用模式，还分析[指标类型](https://prometheus.io/docs/concepts/metric_types/)（是 counter 还是 gauge？）、关联的标签取值数量、以及 churn（一条时间序列存活多久？）等因素，从而给出高效的聚合建议。这些建议会被持续重算，使其反映你用量的变化，从而"自适应"于环境。

我们看到客户选择聚合未使用指标、或干脆完全丢弃它们——全都不破坏现有仪表盘或查询。事实上，我们在 150 多个客户环境中的初步测试显示，平均而言，**Adaptive Metrics 用户可以把时间序列量减少 20%-50%**。

降低账单的另一种方式是复查你的抓取间隔，看是否有降低数据频率的机会。Prometheus 的默认 `scrape_interval` 是 15 秒，在 Grafana Cloud 中即 4 DPM。但如果不需要这个频率，默认配置可能导致存储比预期更多的数据。

要检查当前的 `scrape_interval`，用下面这条查询找出过去一分钟内抓取的样本数，按 target 拆分：

`count_over_time(scrape_samples_scraped[1m])`

然后你可以检查这些指标，对不那么关键的指标调大 `scrape_interval` 来降成本。**通常，不那么关键的指标可以设为 60 秒的 `scrape_interval`，这最多能把成本降低 50%。**

想了解更多关于调整 `scrape_interval` 的内容，请看我们的[文档](https://grafana.com/docs/grafana-cloud/billing-and-usage/control-prometheus-metrics-usage/changing-scrape-interval/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这篇里有两个数字值得停下来想清楚，因为它们的**量级差异**才是整套成本管理的真正结构：
>
> ```
>   两种降本手段的杠杆率差异
>
>   ┌───────────────────────────────────────────────────────┐
>   │ 手段 A：丢掉未使用的指标（Adaptive Metrics）           │
>   │                                                       │
>   │   原始序列 ──────────────────────────────▶ 100%        │
>   │   删除「零引用」的 ──────────────▶ 省 20%~50%          │
>   │                                                       │
>   │   本质：减少「有多少种不同的 (指标名, 标签组合)」       │
>   │   代价：可能丢数据，需要判断"真的没人用"               │
>   └───────────────────────────────────────────────────────┘
>
>   ┌───────────────────────────────────────────────────────┐
>   │ 手段 B：拉长 scrape_interval                            │
>   │                                                       │
>   │   15s ──▶ 60s   采样点数直接变成 1/4                   │
>   │   成本降低可达 50%（文中口径，含 DPM 计价部分）         │
>   │                                                       │
>   │   本质：减少「每个序列有多少个数据点」                  │
>   │   代价：时间分辨率下降，短促的尖峰可能被跳过           │
>   └───────────────────────────────────────────────────────┘
> ```
>
> 关键在于 Grafana Cloud 的计价是**两个维度相乘**的：
>
> | 计费维度 | 怎么算 | 什么会让它涨 |
> |---------|-------|------------|
> | Active series | 本月内「活跃过」的序列数（按小时采样计） | 新标签、新取值组合（基数） |
> | DPM（data points per minute） | 每分钟产生的数据点数 | 抓取频率、指标条数 |
>
> 所以「成本 = 序列数 × 采样频率 × 时间」这个乘法关系里，**动任何一个因子都能降本，但副作用完全不同**：
>
> - 动「序列数」（删指标/聚合标签）→ 丢的是**维度**。事后无法再按被删掉的标签切分数据。Adaptive Metrics 之所以要分析 30 天查询日志，正是因为「没人用过这个标签」是可以**被证明**的，而「将来会不会用」无法被证明。
> - 动「采样频率」（拉长 interval）→ 丢的是**分辨率**。原始样本一旦没抓，就永久缺失，无法回溯补采。
>
> 这也解释了为什么文章把「审视 → 归因 → 优化 → 监控」排成这个顺序：**在不知道谁在用哪些标签之前删标签，是不可逆的赌博**。先有用量证据（归因），再做删除决策（优化），最后设护栏防止复发（监控）——这个顺序本身就是这套方法论最重要的部分，比任何单个特性都重要。
>
> 另外那个「北极星指标」的说法值得留意：把可观测性支出控制在总 IT 支出的 10% 以内。这句话的真正作用不是给出一个精确阈值，而是给了一个**可对外沟通的锚**——当有人问「我们的监控花这么多钱合理吗」，答案从「说不清」变成了「占 IT 支出的 x%」。

## 监控（Monitor）：我如何确保成本不再上涨？

> **你应该能回答的问题：**
>
> 1. 我能预测未来的指标增长，并对任何偏离告警吗？
> 2. 我能对超额与突发尖峰收到告警吗？
> 3. 如果某个团队或应用超出其用量，我能被主动告警吗？

成本管理中"常开"的阶段，是具备持续监控环境、发现任何偏离常态的能力，并在异常发生时被主动告知，从而确保你不会被超额或用量突增打个措手不及。

### Grafana Labs 如何帮忙

**Grafana Cloud 的账单仪表盘让用户能获得关于系统未来状态与指标用量的预测。**你还可以用 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=metrics-cost-management-in-grafana-cloud-guide&plcmt=in-text) 为活跃序列用量设置告警，也可以对用量组创建告警，这样当某个团队、环境或应用超出用量时你也能收到告警。在告警规则内，你还可以设置自定义的预算阈值，从而只在该条件满足时告警。这对提醒用量中的意外尖峰很有用。

想了解更多关于如何设置告警，请看我们的[账单与用量文档](https://grafana.com/docs/grafana-cloud/account-management/billing-and-usage/?pg=metrics-cost-management-in-grafana-cloud-guide&plcmt=in-text#set-up-an-alert-for-active-series-usage)。

## 进一步了解 Grafana Cloud 中的指标管理

想了解更多 Grafana Cloud 中的指标管理，请查看我们的 [Adaptive Metrics 网页](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)与[文档](https://grafana.com/docs/grafana-cloud/data-configuration/metrics/manage-metrics-costs-via-adaptive-metrics/?pg=blog&plcmt=body-txt)。

如果你想对我们的任何指标管理工具提供反馈，或对 Adaptive Metrics 有特性请求，请告诉我们！在 Grafana 社区论坛的 [Grafana Cloud 板块](https://community.grafana.com/c/grafanacloud/34?pg=blog&plcmt=body-txt)留下问题或评论。

如果你还没有在用 Grafana Cloud——上手可观测性最简单的方式——[现在注册，获取 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，包含不限量的指标、日志、追踪与用户，长期保留，以及对所有 Enterprise 插件的访问。

---

## 总结

**关键结论**

- 事实上，我们在 150 多个客户环境中的初步测试显示，平均而言，Adaptive Metrics 用户可以把时间序列量减少 20%-50%
- Prometheus 的默认 scrape_interval 是 15 秒，在 Grafana Cloud 中即 4 DPM
- 通常，不那么关键的指标可以设为 60 秒的 scrape_interval，这最多能把成本降低 50%

**行文脉络**

- SRE 团队管理指标成本的五种常见方式
- 审视（Inspect）：是什么推高了我的账单？
- 归因（Attribute）：是谁在推高账单？
- 优化（Optimize）：我怎样才能立刻降低可观测性账单？
- 监控（Monitor）：我如何确保成本不再上涨？
- 进一步了解 Grafana Cloud 中的指标管理

*（本段由正文结构与核心要点自动整理。）*
