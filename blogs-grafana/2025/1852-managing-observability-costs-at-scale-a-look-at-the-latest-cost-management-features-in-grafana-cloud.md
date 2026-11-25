# 规模化地管理可观测性成本：Grafana Cloud 最新成本管理功能一览

> 原文标题：Managing observability costs at scale: A look at the latest cost management features in Grafana Cloud
> 原文链接：https://grafana.com/blog/managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud/
> 发布日期：2025-10-14

---


## 核心要点

- 根据 Grafana Labs 的 2025 可观测性调查，74% 的受访者表示成本是选择工具时最重要的考虑因素之一
- 另一项针对 150 位 IT 高管的调查发现，41% 的组织在过去一年里增加了可观测性支出，55% 预计未来 12 个月支出还会继续增长
- 例如平均而言，使用 Adaptive Metrics 的组织看到遥测成本下降 30%–50%
- 到目前为止，我们的用户已经看到了相当有力的成果：从减少告警疲劳，到显著降低存储与处理成本
- Adaptive Logs（正式 GA）：通过自动识别并移除很少被使用或从未被使用的低价值日志，降低日志量与相关成本

## 导读

可观测性的好处是明确的：对系统健康有深度可见性、更快的排障、更高的可靠性（仅举几例）。但同样明确的是，随着组织规模扩大、可观测性策略不断演进，他们需要一种既能获得这些好处、又不会让成本失控的方式。（全文分 5 个小节展开。）

---

根据 [Grafana Labs 的 2025 可观测性调查](https://grafana.com/observability-survey/2025/?pg=blog&plcmt=body-txt)，74% 的受访者表示成本是选择工具时最重要的考虑因素之一。另一项[针对 150 位 IT 高管的调查](https://grafana.com/blog/2025/10/06/the-observability-maturity-curve-how-it-leaders-are-shifting-from-tools-to-outcomes/?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud&plcmt=in-text)发现，41% 的组织在过去一年里增加了可观测性支出，55% 预计未来 12 个月支出还会继续增长。

正是认识到这一挑战，我们一直在探索新方式，帮用户在 Grafana Cloud 中管理和优化可观测性成本。用 Grafana Labs CTO Tom Wilkie 的话说，这意味着**用技术主动压低你的账单**，而不是搞「小聪明的定价」。

> 「在这个领域真正把这件事放在优先位置的，即便不是唯一，我们也是少数几家之一」Wilkie 在本月的 [ObservabilityCON 2025 主题演讲](https://grafana.com/events/observabilitycon/2025/keynote/?pg=blog&plcmt=body-txt)中说。

从集中的成本管理应用到端到端的 Adaptive Telemetry 套件，下面是我们近期推出的一些 Grafana Cloud 功能，帮你控制和优化成本——尤其是在可观测性策略不断扩展的时候。

## 在所有可观测性支柱上削减成本与噪声：Adaptive Telemetry

可观测性成本膨胀的一个常见元凶，是存储了大量常常并不需要的遥测数据。

> 「可观测性成本和遥测数据量确实在指数级上升」Wilkie 说，「而常见的 80/20 法则在这里同样适用：你发往可观测性系统的数据里，有 80% 你其实根本没用上。」

于是有了 [Adaptive Telemetry](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud&plcmt=in-text)，这是 Grafana Cloud 中的一整套功能，通过确保只有最有价值的遥测数据（横跨 metrics、logs、traces、profiles）被存储和呈现，来优化可观测性数据与成本。它使用智能的分类与优先级技术去分析遥测数据是如何被使用的，然后自动建议聚合、采样、丢弃或缩减低价值数据等动作。

这套能力起始于 Adaptive Metrics 与 Adaptive Logs，而从本月起，它[新增了 Adaptive Traces 与 Adaptive Profiles](https://grafana.com/blog/2025/10/08/adaptive-telemetry-suite-in-grafana-cloud/?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud&plcmt=in-text)。这意味着 Grafana Cloud 用户可以把 adaptive 模式扩展到他们端到端的可观测性栈上。

下面逐个看这些功能：

- **Adaptive Metrics**（正式 GA）：通过聚合帮你识别并消除未被使用或只被部分使用的时间序列数据。
- **Adaptive Logs**（正式 GA）：通过自动识别并移除很少被使用或从未被使用的低价值日志，降低日志量与相关成本。
- **Adaptive Traces**（正式 GA）：使用 tail sampling 自动识别并保留最有价值的 traces，确保你拿到关键的性能洞察（且不多拿）。
- **Adaptive Profiles**（私有预览）：根据工作负载行为动态调整数据采集，让你能在基础设施上更广泛地部署持续 profiling，而不产生过高成本。（有兴趣加入 Adaptive Profiles 私有预览？请填写[这张表](https://docs.google.com/forms/d/e/1FAIpQLSeIFky5ut3g3tvhIOApTqV1yyuZ6i0Cv_Vg2G0wTbS6r98elQ/viewform)，我们会联系你。）

到目前为止，我们的用户[已经看到了相当有力的成果](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud&plcmt=in-text)：从减少告警疲劳，到显著降低存储与处理成本。例如平均而言，使用 Adaptive Metrics 的组织看到**遥测成本下降 30%–50%**。

想更多了解 Adaptive Telemetry 及其工作原理，请看我们的[技术文档](https://grafana.com/docs/grafana-cloud/adaptive-telemetry/?pg=blog&plcmt=body-txt)以及这个[概览视频](https://www.youtube.com/watch?v=Dz5XLSPTpWA)。

> 💡 **译注**：**Wilkie 那句「80/20 法则」在这里用得很精确，但它描述的机制容易被误解，值得说清楚**。**直觉上人们会想：「没用的数据我删掉不就行了？」问题在于**你无法在写入前判断哪些数据将来会有用**。**可观测性数据的价值分布是**极不均匀且会迁移**的**：**今天你分析 A 服务的某个 label，明天事故发生在 B 服务，而它恰好需要三个月前某个已被你删掉的维度**。**所以"删数据"从来不是好方案——真正可行的是让**删除决策具备统计依据**。**Adaptive Metrics 的做法是**反过来看使用侧**：**它不去猜"数据将来是否有用"，而是统计"这条时间序列在过去 N 天里被 dashboard / 告警 / recording rule / 查询引用过几次"**——**如果一次都没被引用，那它作为**独立时间序列**就是冗余的，可以聚合成更低基数的版本保留**。**注意这里的关键词是"聚合"而不是"删除"**：**你把 `http_requests_total{instance="10.0.0.1", pod="abc-123"}` 这种每实例一条的序列，合并成 `http_requests_total{cluster="prod"}`**——**总量、趋势、异常全都还在，只是失去了"下钻到单个 pod"的能力**。**这就是为什么 30%–50% 这个数字合理**：**大部分基数爆炸都来自那些"高基数但实际只被整体查看"的维度**（**pod 名、container id、request id、URL 路径里的 ID 段……**）。**一个实践提醒**：**Auto 建议必须人工确认，因为"当前没被查过"不等于"不需要"**——**典型反例是给客户做 SLA 报表用的 per-tenant 指标，平时没人查，季度结算时才用一次**。**所以正确姿势是：先看建议，对"业务上可能需要下钻"的维度加白名单（也就是产品里说的 exemption），再把剩下的批量应用**。**这也是为什么这套体系在 Grafana Cloud 里以"推荐 + 确认"而不是"全自动"的形式交付**。

## 集中掌控你的可观测性支出：Cost Management and Billing 应用

当组织里多个团队都在产生遥测数据时，你很难知道**到底谁**应该为成本负责——而想看总支出的大局就更难了。

借助 Grafana Cloud 中的 Cost Management and Billing 应用，你可以获得对 Grafana Cloud 用量与支出的完整、集中的可见性，从而掌控可观测性预算。它通过提供整体支出的透明度、并在各部门与团队之间建立成本归属，来支撑你组织的 [FinOps 策略](https://grafana.com/blog/2025/02/06/why-observability-needs-finops-and-vice-versa-the-vantage-integration-with-grafana-cloud/?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud&plcmt=in-text)。

![Cost Management and Billing 应用中的 dashboard 截图，展示 2025 年 10 月的用量与成本明细](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1614x936%2F73fc8f11e9%2Fobscon-25-announcements-cost-management.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

主要功能包括：

- **成本归属**：按 label（比如团队或项目）拆分成本，实现更好的责任划分。
- **基于用量的告警**：设置用量告警，及早发现突增、避免意外账单。
- **发票管理**：直接在应用内查看和下载月度发票。
- **支出洞察**：在一处追踪跨 metrics、logs、traces 及其他可观测性数据的成本。对比月度支出趋势，识别变化并优化开支。

Cost Management and Billing 应用已在 Grafana Cloud 中正式 GA。想了解更多，请访问我们的[文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-usage-cost/?pg=blog&plcmt=body-txt)。

## 利用已有的 CSP 折扣与抵扣：Grafana Bring Your Own Cloud

我们知道许多用户已经在云服务商（CSP）那里拥有折扣与抵扣额度，我们希望大家在使用 Grafana Cloud 时也能利用上这些折扣。

Grafana Bring Your Own Cloud（BYOC）就是一种能做到这点的部署选项：把 Grafana Cloud 跑在你自己的 AWS 或 Google Cloud Platform（GCP）账号里（Azure 支持目前按个案评估）。你直接支付基础设施账单，因此可以用上任何你已经与 CSP 谈定的折扣、抵扣或承诺用量。

> 「对那些传统 SaaS 定价已经不再合理的大型客户来说，BYOC 提供了一种根本性的新经济模型」Wilkie 说。

除了成本效益，Grafana BYOC 还提供以下好处：

- **数据驻留**：所有 Grafana Cloud 服务都运行在你的账号内，因此你的全部可观测性数据也确实留在那里。
- **托管服务**：我们的团队负责运维、扩缩容与升级，让你家工程师能专注在更重要的事上，比如交付业务价值。
- **功能对等**：你能享受 Grafana Cloud 的快速功能迭代和全部最新增强（包括 Adaptive Telemetry），而且都跑在你的环境里。

Grafana BYOC 面向遥测数据量大、可观测性需求复杂的大型企业。想了解更多，请访问我们的 [BYOC 页面](https://grafana.com/products/bring-your-own-cloud-byoc/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：**BYOC 这条常被误解成「私有化部署」，但它和私有部署在经济模型上差别很大，值得分清**。**传统 SaaS 的收费方式是**按用量计费 + 厂商承担基础设施成本**，所以厂商的毛利来自"基础设施成本 < 你付的钱"这个差；**BYOC 的方式是**把基础设施账单转移到你的 CSP 账号**，Grafana 收的是平台/管理费**。**这对双方的意义完全不同**：**（1）对你来说**，原本付给 Grafana 的那笔钱里包含的云成本，现在变成你能用上**自己已谈定的企业折扣、预留实例、承诺用量抵扣**的部分——**对大客户来说这部分折扣可能高达 30%–50%，这就是文章说的"根本性的新经济模型"**；**（2）对 Grafana 来说**，它不再需要为你的数据量涨价而承担云成本风险，收入变成更可预测的订阅制。**所以这个选项的适用边界很清楚**：**只有当你的自有 CSP 折扣 > 你愿意付的管理费溢价时，它才划算**——**这也解释了为什么它定位为「大型企业、高遥测数据量」**：**数据量小的客户，CSP 账单本来就小，折扣省下的钱还不够折腾的**。**顺带说，「数据驻留」这条在 BYOC 里是副产品而非卖点**（**因为数据本来就在你账号里**），**但它意外地解决了另一类合规需求**：**有些行业规定数据不能离开自有云账号（不只是"不能出境"），这类客户原本只能自建开源自托管，现在多了一个托管选项**。**一个容易忽略的代价**：**BYOC 下你仍然要承担基础设施的成本波动的——如果某个月遥测数据量翻了三倍，账单翻三倍的仍然是你的 CSP 账单，只是单价更低**。**所以 BYOC 并不解决"成本失控"问题，它只解决"单价过高"问题**；**要控制总量，还是得靠 Adaptive Telemetry**。**这两者是正交的，可以叠加使用**。

## 把开放标准用于云成本管理：FOCUS 规范

在 Grafana Labs，我们常说开源刻在我们的 DNA 里。今年早些时候，我们把这一理念延伸到了成本管理：我们[采纳了 FinOps Open Cost and Usage Specification（FOCUS）](https://grafana.com/blog/2025/06/02/simple-cloud-cost-management-grafana-labs-integrates-open-standard-focus-specification-for-cloud-billing-data/?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud&plcmt=in-text)——一个社区驱动的开放规范，用于统一各云厂商的成本与用量数据，从而降低 FinOps 从业者的复杂度。

[FOCUS](https://focus.finops.org/) 由 [FinOps Foundation](https://www.finops.org/)（[The Linux Foundation](https://www.linuxfoundation.org/) 旗下的项目）支持，旨在为组织提供一种一致、厂商中立的方式来理解和分析其云成本。

获得标准化的用量与成本数据后，Grafana Cloud 用户能更容易地把账单数据集成进现有的 FinOps 报表体系，并主动发现可观测性工作负载上的优化机会。

> 「随着 FinOps 被应用到新的范围，尤其是 SaaS，一个统一的账单格式正在成为精简成本管理的必需品」Delivery Hero 高级 FinOps 经理 Lorant Kiss 说。「Grafana Labs 采纳开源 FOCUS 账单规范，将通过更及时、更细致、更标准化的成本信息，带来持续递增的效率收益。」

FOCUS 账单数据目前在 Grafana Cloud 中处于私有预览。如果你希望早鸟访问，请填写这张 [FOCUS 意向表](https://forms.gle/bLu5y6X9Gy7jtbnCA)，或者联系你的 Grafana Labs 客户代表。

> 💡 **译注**：**FOCUS 这件事看着很"规范文档"，但它解决的问题非常实际：跨云账单根本没法相加**。**举例**：**AWS 的 Cost and Usage Report 里，一条记录有 `lineItem/UnblendedCost`、`product/instanceType`、`lineItem/UsageType`**；**GCP 的 billing export 里是 `cost`、`sku.description`、`service.description`**；**Azure 的又是 `CostInBillingCurrency`、`MeterName`、`ServiceName`**——**同样是"一个虚拟机跑了一小时"，三家的字段名、粒度、甚至"什么算一行"都不一样**。**对 FinOps 团队来说这意味着**：**每接入一家云，就要写一套 ETL；换一个报表口径，全部重来**。**FOCUS 做的事情就是定义一组**规范化的列**：**`BilledCost`、`EffectiveCost`、`ChargePeriodStart`、`ServiceName`、`ResourceId`、`ChargeCategory`……**——**厂商把这些列映射出来，下游的报表、看板、优化工具就只写一遍**。**这跟 OpenTelemetry 在遥测领域做的事完全同构**：**OTel 统一的是"一条 span 长什么样"，FOCUS 统一的是"一条成本记录长什么样"**。**而 Grafana Labs 采纳它的动机也说得通**：**可观测性支出不是孤立的一笔钱，它在客户的总云账单里只占一小块**——**如果客户无法把这块和 AWS/GCP 的账单放在一起看，那"可观测性花了多少、占云总支出多少"这个最基本的问题就答不出来**。**顺带一个观察**：**这类"开放规范"的采纳，往往比功能本身更能打开企业市场**——**因为大企业的财务系统已经有固定的 FinOps 流程，它们不会为了一个厂商的私有格式改流程，但会接受一个"我们已经准备支持"的开放标准**。**这也是为什么公告里特意引用了客户（Delivery Hero）的 FinOps 经理而不是 CTO**——**这句话是说给财务侧听的**。

## 优化 Grafana Cloud 成本的其他工具与技巧

除了上面列出的新功能，还有一些工具和实践可以在你扩展规模的过程中帮你控制可观测性成本：

- **[持续 profiling](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/profiles/concepts/what-is-profiling/?pg=blog&plcmt=body-txt)**：像 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles/?pg=blog&plcmt=body-txt) 这样的持续 profiling 工具，提供代码级可见性，帮你识别性能瓶颈、优化资源使用、降低基础设施成本。
- **[Kubernetes Monitoring 中的 Cost Overview 标签页](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/manage-costs/?pg=blog&plcmt=body-txt/#cost-overview)**：[Grafana Cloud Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 中的 Cost Overview 标签页提供了对总算力成本、每 pod 平均成本与平均 pod 数量的详细视图，让你对 Kubernetes 基础设施支出有更强的掌控。
- **洞察[每分钟数据点（DPM）](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/understand-usage-cost/metrics/?pg=blog&plcmt=body-txt/#data-points-per-minute-billing)**：DPM 帮你理解自己往 Grafana Cloud 发了多少数据——以及这是否超过了你真正需要的量。这里有一些[排查和降低高 DPM 的最佳实践](https://grafana.com/blog/2025/06/11/data-points-per-minute-in-grafana-cloud-what-you-need-to-know-about-dpm/?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud&plcmt=in-text)。

---

下图把上面这些手段按「作用在哪一层」摆开，便于看清它们之间的互补关系：

```
 ┌────────────────────────────────────────────────────────────────────────┐
 │  ① 数据层：进不进得来（决定数据量，是成本的最大变量）                     │
 │                                                                        │
 │    应用 / 基础设施 ──▶ [ Adaptive Telemetry ] ──▶ Grafana Cloud 存储     │
 │                        Metrics  GA  聚合降基数                          │
 │                        Logs     GA  丢弃低价值日志                      │
 │                        Traces   GA  tail sampling                      │
 │                        Profiles 预览 按负载调采集精度                   │
 │                        └─ 手段：先统计"谁在用"，再建议/自动处理         │
 ├────────────────────────────────────────────────────────────────────────┤
 │  ② 结构层：代码与资源效率（减少"同样功能需要多少资源"）                  │
 │                                                                        │
 │    持续 profiling ──▶ 找出 CPU/内存浪费的函数 ──▶ 改代码/调配置         │
 │    K8s Cost Overview ──▶ 总算力成本 / 每 pod 成本 / pod 数量             │
 ├────────────────────────────────────────────────────────────────────────┤
 │  ③ 账单层：看得清、管得住（不改变数据量，改变"谁来负责"）                │
 │                                                                        │
 │    Cost Management and Billing（GA）                                    │
 │      · 成本归属（按 team / project label 拆分）                          │
 │      · 用量告警（突增早发现）                                           │
 │      · 发票管理                                                        │
 │      · 支出洞察（跨 metrics/logs/traces 的月度趋势）                     │
 │    FOCUS 规范（私有预览）──▶ 与 AWS/GCP/Azure 账单同格式，接入 FinOps    │
 ├────────────────────────────────────────────────────────────────────────┤
 │  ④ 采买层：单价（不改变用量，改变"每单位多少钱"）                        │
 │                                                                        │
 │    BYOC ──▶ 跑在你自己的 AWS/GCP 账号里，用上已有的 CSP 折扣/抵扣        │
 └────────────────────────────────────────────────────────────────────────┘
```

**读这张图的关键**：**这四层是**乘法关系**，不是替代关系**。**① 减少用量（最有效，因为账单是按量线性增长的）；② 减少"做同样事所需的资源"（间接、但更持久）；③ 让你知道钱花在哪（不省钱，但让①和②有的放矢）；④ 降低单价（对已签大额承诺用量的企业最有价值）**。**只做 ③ 而不做 ①，等于把账单看得更清楚但依然很贵；只做 ④ 而不做 ①，等于用折扣买了更多不需要的数据**。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

**Tags**：[Grafana Cloud](https://grafana.com/tags/grafana-cloud?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud)、[Cost management](https://grafana.com/tags/cost-management?pg=managing-observability-costs-at-scale-a-look-at-the-latest-cost-management-features-in-grafana-cloud)

> 💡 **译注**：**文章里那句「不做 clever pricing（小聪明的定价）」值得单独说一下，因为它指向一个真实存在的行业现象**。**可观测性厂商的定价模型五花八门**：**按 host 收费、按 GB 收费、按"活跃时间序列"收费、按"自定义指标数"收费、按"seats"收费、还有各种"包含 X GB 超出后阶梯计价"**。**这些模型的共同特点是**：**客户很难预测自己的账单**——**因为"我下个月会发多少时间序列"这个问题，连客户自己的工程师都答不上来**。**而这种不可预测性会直接扭曲技术决策**：**工程师不敢加新的 label（怕基数涨）、不敢加新的 dashboard（怕查询量涨）、不敢开新的采样率**——**于是可观测性变成了一个"不敢用"的工具**。**"按技术主动降账单"这个表态的实质是**：**把成本控制的责任从"客户的自我约束"转移到"产品自动优化"上**。**这个转向在商业上是有风险的**（**厂商主动减少自己的收入来源**），**但逻辑上说得通**：**如果客户因为怕贵而少发数据，那厂商的收入反而更低、且客户价值也低（因为数据不全导致排障效果差，最后流失）**。**这也解释了为什么 80/20 那句话被反复强调**——**它其实是在告诉客户："你不必为那 80% 付费，我们帮你把它识别出来并处理掉。"** **从采购角度，一个可用的判断方法是**：**别只看"每 GB 多少钱"这个报价，要算"在真实工作负载下每月的**有效**账单"**——**这需要问两个问题**：**（1）这套系统能不能在我数据量翻倍时自动帮我把成本压住？**（**2）我的账单里有多少是"我根本没查过的数据"？** **这两个问题的答案，比单价更能决定三年后的总成本**。

---

## 总结

**关键结论**

- 根据 Grafana Labs 的 2025 可观测性调查，74% 的受访者表示成本是选择工具时最重要的考虑因素之一
- 另一项针对 150 位 IT 高管的调查发现，41% 的组织在过去一年里增加了可观测性支出，55% 预计未来 12 个月支出还会继续增长
- 例如平均而言，使用 Adaptive Metrics 的组织看到遥测成本下降 30%–50%

**行文脉络**

- 在所有可观测性支柱上削减成本与噪声：Adaptive Telemetry
- 集中掌控你的可观测性支出：Cost Management and Billing 应用
- 利用已有的 CSP 折扣与抵扣：Grafana Bring Your Own Cloud
- 把开放标准用于云成本管理：FOCUS 规范
- 优化 Grafana Cloud 成本的其他工具与技巧

*（本段由正文结构与核心要点自动整理。）*
