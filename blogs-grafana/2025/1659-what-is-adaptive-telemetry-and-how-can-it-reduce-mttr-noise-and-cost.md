# 什么是 Adaptive Telemetry，它如何降低 MTTR、噪声与成本？

> 原文标题：What is Adaptive Telemetry, and how can it reduce MTTR, noise, and cost?
> 原文链接：https://grafana.com/blog/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/
> 发布日期：2025-01-15

---


## 核心要点

- 在集成式医疗运营平台提供商 TeleTracking，工程师克服了最初对关键数据丢失的担忧，公司在不损失可见性的前提下把可观测性成本降低了 50%
- 身份安全提供商 SailPoint 把 metrics 体量降低了 33%，并把省下的钱用于扩展自己的可观测性栈
- 到目前为止，Adaptive Metrics 已为 1,500 多个组织平均降低 35% 的 metrics 成本
- 2023 年推出，它把未被使用和部分使用的 metrics 聚合为基数更低的版本，从而降低成本
- Adaptive Logs 在 ObservabilityCON 2024 上推出，它用 AI/ML 技术在人工方式不可行的规模上分析可观测性数据

## 导读

随着应用规模扩大，logs、metrics、profiles 和 traces 的洪流也随之而来——存储和管理它们的成本同样如此。「全量采集」看起来是最保险的选择，但它往往让你淹没在噪声里、难以找到真正重要的信号，同时成本还一路失控。（全文分 5 个小节展开。）

---

好在有更好的办法：Adaptive Telemetry。这是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的一系列功能，用于优化哪些信号被存储，确保你只保留最有价值的遥测数据。通过分类与优先级排序，Adaptive Telemetry（包含 [Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/control-metrics-usage-via-adaptive-metrics/?pg=blog&plcmt=body-txt) 和 [Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/logs-costs/adaptive-logs/?pg=blog&plcmt=body-txt)）帮你降低成本，同时不牺牲让系统平稳运行所需的洞察。

本文中，我们将深入看看 Adaptive Telemetry 如何工作，分享组织当前使用它的真实案例，并展示你如何用它实现成本高效、切实有效的可观测性。

## 「全量采集」思维的问题

在深入 Adaptive Telemetry 之前，先看看我们要解决的问题。

遥测是理解系统性能的关键。但当你无差别地采集一切时，问题就出现了。你得到的不是清晰，而是混乱；不是洞察，而是被淹没。

这种「全量采集」的做法往往弊大于利。

- **你被数据淹没。** 未经筛选的遥测数据造成数据过载。团队花数小时在无穷的 metrics 中跋涉，艰难地辨认到底什么才重要。数据没有推动明智决策，反而让进展瘫痪。
- **成本激增。** 存储和处理过量的遥测数据不是免费的。它消耗预算、抬高运营成本，并从关键项目那里抢走资源。更糟的是，这笔支出往往超过数据带来的价值。
- **信号被埋在噪声里。** 采集一切让你更难定位相关的内容。高价值 metrics 在混乱中丢失，团队的注意力被稀释。数据没有赋能决策，反而成了干扰。

这种办法不可持续，规模越大越明显。

## Adaptive Telemetry 如何工作

Adaptive Telemetry 从根本上改变了你管理可观测性数据的方式，自动化分类与优化，让你重新掌握控制权，专注于真正带来价值的遥测。它还提供了团队和系统所需的灵活性——无论你想更省心，还是想完全掌控。

它是这样工作的。

### 按用途分类

Adaptive Telemetry 根据数据的使用方式来分类。它在支撑某个告警？在某个 dashboard 上展示？被临时查询？并非所有这些数据都有价值，所以支撑关键操作的信号被优先考虑，而效用有限的被标记为低价值。这种精度让团队能聚焦于可行动的数据。

### 自动优化

分类完成后，低价值数据会被自动聚合、采样、丢弃或降减。

这个过程让可观测性保持高效，使成本与实际价值对齐。系统的反馈回路会持续从你的使用模式中学习，调整自身行为以适应变化的需求。

随着你的环境演进，Adaptive Telemetry 也随之演进——无需人工干预。

### 适配你需求的灵活性

每个组织都有独特需求，Adaptive Telemetry 也据此构建。

想确保某些信号始终保留？用 Exemptions 覆盖推荐结果、保住关键数据。更倾向于自己动手？在优化建议被应用之前逐一审阅和批准。

## 充分利用你的 logs 与 metrics

Adaptive Telemetry 目前包含两种形态：Adaptive Metrics 和 Adaptive Logs。它们的工作方式略有不同，但净收益一致：只交付你需要的遥测，去掉不需要的杂讯与相关成本。

### Adaptive Metrics

Adaptive Metrics 是我们在这个方向上的首次尝试。[2023 年推出](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt)，它把未被使用和部分使用的 metrics 聚合为基数更低的版本，从而降低成本。到目前为止，Adaptive Metrics 已为 **1,500 多个组织平均降低 35% 的 metrics 成本。**

从上图的工作流可以看到，Adaptive Metrics 分析 metrics 在 dashboard、告警和查询中的使用情况，对它们分类以优化数据保留，确保你只存重要的东西。

### Adaptive Logs

Adaptive Logs [在 ObservabilityCON 2024 上推出](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=blog&plcmt=body-txt)，它用 AI/ML 技术在人工方式不可行的规模上分析可观测性数据。它识别常见的日志摄入模式，并生成一组定制化建议，用于丢弃未被使用的遥测。

Adaptive Logs 与 Adaptive Metrics 的机制相当相似。两者都分析使用情况并生成建议，转化为更少的摄入量与成本节省。不过 Adaptive Logs 略有不同：它把日志归组为「造成高日志量的模式」，而且它是丢弃一定比例的日志，而不是像 Adaptive Metrics 那样做聚合。

上图中的每一行代表 Adaptive Logs 生成的一个假设模式。在中间那个例子里，日志被频繁查询，所以建议全部保留。对于查询不频繁甚至完全不被查询的模式，Adaptive Logs 建议丢弃其中一定比例。

> ### 担心丢数据？我们已经考虑到了
>
> 担心丢失关键遥测数据是很自然的，尤其当你的系统在故障期间依赖准确可靠的观测时。
>
> 想象一下：凌晨 3 点，你的系统一片混乱。告警在响，dashboard 一片空白，团队在慌乱中试图弄清发生了什么。但你找不到需要的信号，因为它在一次「单方面聚合低价值数据」的降本行动中被丢掉了。
>
> 在那些关键时刻，每一个字节的遥测都重要——丢掉不该丢的数据可能让你付出停机、信任和收入的代价。好在这种噩梦不必发生——这正是 Adaptive Telemetry 中有 **Exemptions** 的原因。
>
> [Exemptions](https://grafana.com/blog/2024/08/22/how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics/?pg=blog&plcmt=body-txt) 让你识别并保留那些绝不能丢的信号——无论是与 SLA 绑定的特定 metrics，还是深入排查所需的关键 label。你拥有完全的控制权，确保即使在优化成本的同时，最重要的数据在你需要时始终可用。
>
> 
>
> 有了 Exemptions，你不必在省钱和保护遥测之间二选一。
>
> 无论是保护关键 metrics 还是保留关键 label，Exemptions 都给你信心去信任自己的可观测性——即使在最关键的场景下。

## Adaptive Telemetry 的用户故事

对于管理高遥测量和[高基数环境](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=blog&plcmt=body-txt)的组织，Adaptive Telemetry 已经在交付成果了。以下是使用这个强大功能的工程团队取得的一些关键成果。

1. **更低的成本，不打折的覆盖。** 在集成式医疗运营平台提供商 TeleTracking，工程师克服了最初对关键数据丢失的担忧，公司[在不损失可见性的前提下把可观测性成本降低了 50%](https://www.youtube.com/watch?v=ZGquwsXt1C0)。
2. **扩展可观测性而不扩大成本。** 身份安全提供商 SailPoint [把 metrics 体量降低了 33%](https://www.youtube.com/watch?v=VkrQQFPQu2g)，并把省下的钱用于扩展自己的可观测性栈。SailPoint 把这笔钱再投入 Grafana Cloud，采用了 [Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt) 等工具来增强监控能力。
3. **让团队专注于真正重要的事。** Dell Technologies 曾面临告警疲劳和来自旧可观测性工具的超量数据，他们用 Adaptive Telemetry [剔除未使用的 metrics、降低噪声、提升生产力](https://www.youtube.com/watch?v=Wz2a4hxt2c4)，让工程师能更快、更聪明地决策。

这些真实成果展示了 Adaptive Telemetry 如何帮组织优化成本、扩展可观测性、赋能团队。无论你的目标是降低开支、提升团队效率，还是增强系统洞察，Adaptive Telemetry 都能提供随需扩展的价值。

## 可观测性的未来是「自适应」

Adaptive Telemetry 才刚刚开始。

虽然它已经能有效管理 metrics 与 logs，未来还有更多。很快，Adaptive Telemetry 将扩展到 traces 和 profiles，为你提供工具，确保存储的每一份遥测都值得这笔投入。

这一演进体现了我们的使命：帮你最大化可观测性数据的价值。

准备好掌控你的遥测了吗？今天就到 Grafana Cloud 中开始使用 Adaptive Telemetry，亲自看看差别。

下图示意 Adaptive Telemetry 的决策闭环：

```
   所有传入遥测（metrics / logs）
              │
              ▼
   ┌──────────────────────────────┐
   │ ① 按用途分类                 │
   │  ■ 在支撑告警？              │
   │  ■ 在 dashboard 上展示？     │
   │  ■ 被临时查询？              │
   └──────────┬───────────────────┘
              │
   ┌──────────┴───────────┐
   ▼                      ▼
┌────────────┐      ┌──────────────────────┐
│ 高价值     │      │ 低价值               │
│ 保留       │      │ 聚合/采样/丢弃/降减  │
└────────────┘      └──────────┬───────────┘
                               │
                    ┌──────────┴───────────┐
                    ▼                      ▼
            ┌──────────────┐      ┌──────────────┐
            │ 指标：聚合为 │      │ 日志：按模式 │
            │ 低基数版本   │      │ 丢弃一定比例 │
            └──────────────┘      └──────────────┘
                    │                      │
                    └──────────┬───────────┘
                               ▼
                    ┌──────────────────────┐
                    │ 反馈回路：持续学习   │
                    │ 实际使用模式并调整   │
                    │ —— 环境变，策略也变  │
                    └──────────┬───────────┘
                               │
              ┌────────────────┴────────────────┐
              ▼                                 ▼
      ┌──────────────┐                  ┌──────────────┐
      │ Exemptions   │                  │ 人工审核     │
      │ 强制保留     │                  │ 建议后再应用 │
      └──────────────┘                  └──────────────┘
```

> 💡 **译注**：理解 Adaptive Metrics 与 Adaptive Logs 的差别，关键在「聚合」和「丢弃」这两个动词。**聚合**是可逆信息的压缩：把 `http_requests_total{instance="a"}` 和 `{instance="b"}` 合成不含 `instance` 的序列，你仍然知道「总量是多少」，只是失去了「哪台机器贡献的」。**丢弃**是不可逆的：按模式砍掉 30% 的日志行，那 30% 就永久消失了。这就是为什么文中要专门用一整段强调 Exemptions——对 metrics 来说「聚合导致丢失」的风险更可控（可以再下钻到原始数据源），对 logs 来说丢一行就是丢一行。实践中一个稳妥的顺序是：先只开「建议模式」（人工审核），观察一两个故障周期，确认告警路径和排障路径都没有踩到被建议丢弃的模式，再考虑自动化。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

---

## 总结

**关键结论**

- 在集成式医疗运营平台提供商 TeleTracking，工程师克服了最初对关键数据丢失的担忧，公司在不损失可见性的前提下把可观测性成本降低了 50%
- 身份安全提供商 SailPoint 把 metrics 体量降低了 33%，并把省下的钱用于扩展自己的可观测性栈
- 到目前为止，Adaptive Metrics 已为 1,500 多个组织平均降低 35% 的 metrics 成本

**行文脉络**

- 「全量采集」思维的问题
- Adaptive Telemetry 如何工作
- 充分利用你的 logs 与 metrics
- Adaptive Telemetry 的用户故事
- 可观测性的未来是「自适应」

*（本段由正文结构与核心要点自动整理。）*
