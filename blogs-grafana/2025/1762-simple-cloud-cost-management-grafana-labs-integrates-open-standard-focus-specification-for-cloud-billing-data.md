# 简化的云成本管理：Grafana Labs 集成云账单数据开放标准 FOCUS 规范

> 原文标题：Simple cloud cost management: Grafana Labs integrates open standard FOCUS specification for cloud billing data
> 原文链接：https://grafana.com/blog/simple-cloud-cost-management-grafana-labs-integrates-open-standard-focus-specification-for-cloud-billing-data/
> 发布日期：2025-06-03

---


## 核心要点

- 从六月开始，Grafana Cloud 用户可以报名参加 private preview，并开始以 FOCUS 1.2 格式下载账单数据
- FOCUS 由 FinOps Foundation（The Linux Foundation 旗下的项目）支持，旨在为组织提供一种一致、厂商中立的方式来理解与分析云成本
- "Grafana Labs 采用开源的 FOCUS 账单规范，将通过更及时、更细致、更标准化的成本信息带来持续递增的效率提升
- 这种透明度让团队能更好地决定在可观测性上如何、从哪里投入——不再有黑盒，也不再靠猜
- 随着客户扩展其可观测性栈，成本管理成为讨论中的关键一环

## 导读

在 Grafana Labs，我们一直相信可观测性应当是开放且易得的——这份信念不只覆盖指标、日志与 Trace，也延伸到规模化管理可观测性所涉及的成本。这就是为什么我们很高兴分享：我们已采用 FinOps Open Cost and Usage Specification（[FOCUS](https://focus.finops.org/)）——一个由社区驱动、面向云账单数据的开放标准。

---

FOCUS 由 [FinOps Foundation](https://www.finops.org/)（[The Linux Foundation](https://www.linuxfoundation.org/) 旗下的项目）支持，旨在为组织提供一种一致、厂商中立的方式来理解与分析云成本。作为开放标准的坚定拥护者，拥抱这份规范对我们来说是很自然的一步。从六月开始，Grafana Cloud 用户可以[报名参加 private preview](https://forms.gle/bLu5y6X9Gy7jtbnCA)，并开始以 FOCUS 1.2 格式下载账单数据。

### 什么是 FOCUS，为什么是现在？

随着客户扩展其可观测性栈，成本管理成为讨论中的关键一环。在我们[第三届年度可观测性调查](https://grafana.com/observability-survey/?pg=simple-cloud-cost-management-grafana-labs-integrates-open-standard-focus-specification-for-cloud-billing-data&plcmt=in-text)中，随着组织扩大规模并采用新工具，[成本控制被列为最受关注的问题](https://grafana.com/blog/2025/03/25/observability-survey-takeaways/?pg=survey-2025&plcmt=toc-cta-1#cost-controls-remain-a-priority-but-the-focus-is-shifting-to-value)。

传统账单报表往往不够用——格式孤岛、元数据不一致、缺少上下文，让追踪支出去向与优化方式比应有的难度高得多。

FOCUS 旨在通过为跨云与 SaaS 厂商的账单数据建立一种通用语言来解决这个问题。无论你是小团队还是全球企业，拿到标准化的用量数据都意味着你可以不再和电子表格纠缠，转而开始驱动真实、可衡量的节省。

我们的用户立即就认识到了这些好处。[Delivery Hero](https://www.deliveryhero.com) 的 FinOps 团队在配合 Grafana Labs 各团队、确保早期交付的价值符合现代 FinOps 团队需求方面发挥了关键作用。

"随着 FinOps 被应用到新的范围，尤其是软件即服务，统一的账单格式对精简成本管理变得至关重要，"Delivery Hero 高级 FinOps 经理 Lorant Kiss 表示。"Grafana Labs 采用开源的 FOCUS 账单规范，将通过更及时、更细致、更标准化的成本信息带来持续递增的效率提升。"

### Grafana Labs + FinOps Foundation：共同价值观，共同使命

Grafana Labs [对开源的承诺](https://grafana.com/oss/?pg=simple-cloud-cost-management-grafana-labs-integrates-open-standard-focus-specification-for-cloud-billing-data&plcmt=in-text)与社区驱动的创新，一直是我们的使命核心。无论是通过 Loki、Mimir、Tempo 等开源项目，还是我们对 [Prometheus](https://github.com/prometheus/prometheus) 与 [OpenTelemetry](https://github.com/open-telemetry) 的贡献（例如[最近捐赠 Grafana Beyla 项目](https://grafana.com/blog/2025/05/07/opentelemetry-ebpf-instrumentation-beyla-donation/?pg=simple-cloud-cost-management-grafana-labs-integrates-open-standard-focus-specification-for-cloud-billing-data&plcmt=in-text)），我们都看到了开放生态推动实质进步的力量。

FOCUS 代表着类似的机会，只不过这次落在云原生基础设施的**财务层**。通过采用这份规范，我们与一场更广泛的运动保持一致：把跨厂商的成本数据标准化、简化，最终让我们的用户受益。

透明度不是可有可无的加分项，它是良好 FinOps 实践的根基。这就是我们为何要把对 FOCUS 的支持构建进成本报表。

### 用透明度与可行动的数据赋能 Grafana Cloud 客户

过去一年里，我们推出了 [Adaptive Telemetry](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=simple-cloud-cost-management-grafana-labs-integrates-open-standard-focus-specification-for-cloud-billing-data&plcmt=in-text) 等特性，通过智能识别与过滤低价值遥测数据，帮助客户优化可观测性成本。这是我们对"帮助团队确保只为真正有价值的东西付费"这一更广泛承诺的一部分。

FOCUS 为这个故事补上了新的一层。有了标准化的用量与成本数据，我们的用户可以：

- 把 Grafana Cloud 账单数据集成进现有的 FinOps 报表
- 主动识别其可观测性工作负载中的优化机会

这种透明度让团队能更好地决定在可观测性上如何、从哪里投入——不再有黑盒，也不再靠猜。

### 展望：全新的成本管理与账单体验

采用 FOCUS 只是开始。今年晚些时候，我们将在 Grafana Cloud 中推出完全重新设计的成本管理与账单（Cost Management and Billing，CMAB）体验。这个新体验将替换现有的账单 dashboard，并引入：

- 成本归因能力，让你能基于账单数据做 showback 与 chargeback
- 重新设计的账单数据分享 UI，让你更容易理解自己的成本
- 支出告警，让你能主动管理开销

### 准备好探索 FOCUS 了吗？

FOCUS 账单数据现已在 Grafana Cloud 中以 private preview 形式提供。如果你想要早期访问权限，请填写这份 [FOCUS 意向表](https://forms.gle/bLu5y6X9Gy7jtbnCA)，或联系你的 Grafana Labs 客户代表。

我们为支持这一开放标准感到自豪，也很期待继续推进我们对透明度、灵活性以及帮助用户优化每一分可观测性支出的承诺。

敬请关注——后续还有更多内容。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意 FOCUS 在 FinOps 数据链路中的位置——它统一的是"账单数据的**格式**"，而不是替换各家厂商的账单系统：

```
  各类成本来源                          FOCUS 1.2 统一格式               下游消费
 ┌──────────────────┐              ┌────────────────────────┐      ┌──────────────────┐
 │ Grafana Cloud    │              │  列名统一 / 单位统一    │      │ 现有 FinOps 报表 │
 │ 账单数据         │──┐           │  语义统一               │      │  （自建/第三方） │
 ├──────────────────┤  │           │                        │      ├──────────────────┤
 │ 其它云厂商账单   │──┼──导出──▶  │  BilledCost            │──▶   │ 成本归因         │
 ├──────────────────┤  │           │  EffectiveCost         │      │  showback        │
 │ 其它 SaaS 账单   │──┘           │  ChargePeriodStart/End │      │  chargeback      │
 └──────────────────┘              │  ServiceName / SkuId   │      ├──────────────────┤
                                   │  ResourceId / Tags     │      │ 支出告警         │
                                   └────────────────────────┘      └──────────────────┘
                                              ▲
                                              │
                                   ┌──────────────────────┐
                                   │ 私测：Grafana Cloud  │
                                   │ 可直接下载 FOCUS     │
                                   │ 1.2 格式账单         │
                                   └──────────────────────┘
```

> 💡 **译注**：FOCUS 规范解决的痛点很具体：不同厂商账单里的"成本"含义不一样——有的是**标价**（BilledCost，按合同/折扣开票的金额），有的是**摊销后的实际成本**（EffectiveCost，把预付承诺、摊销、信用额度都摊进去）。不统一这两者，跨厂商的成本对比基本无法做。FOCUS 把它们拆成明确的不同列，才让"跨云成本分析"这件事在语义上成立。

> 💡 **译注**：**showback 与 chargeback** 是 FinOps 里的一对关键概念：showback 是"给各团队看他们花了多少"（只展示、不真的收钱），chargeback 是"真的把钱分摊到各团队预算上"。前者用于建立成本意识，后者用于财务结算。文中把成本归因能力作为 CMAB 的核心，说明它想覆盖从"看见"到"结算"的完整链路。

> 💡 **译注**：注意 FOCUS 与 Adaptive Telemetry 是两个互补的方向：Adaptive Telemetry 从**数据侧**减少不必要的遥测（少采、少存），FOCUS 从**财务侧**让你看清钱花在哪。前者是"省"，后者是"看得懂"。只做前者容易盲省，只做后者只能事后追悔，两者配合才闭环。

> 💡 **译注**：这里说"FOCUS 就是统一账单格式而非替换账单系统"，实际是最容易被误解的一点：采用 FOCUS 不改变你从哪里、以什么频率拿到账单，只改变**导出文件的列结构**。这也解释了为什么它可以先以"下载格式"的形态落地，而不必等整个计费后端改造完成。

---

## 总结

**关键结论**

- 从六月开始，Grafana Cloud 用户可以报名参加 private preview，并开始以 FOCUS 1.2 格式下载账单数据
- FOCUS 由 FinOps Foundation（The Linux Foundation 旗下的项目）支持，旨在为组织提供一种一致、厂商中立的方式来理解与分析云成本
- "Grafana Labs 采用开源的 FOCUS 账单规范，将通过更及时、更细致、更标准化的成本信息带来持续递增的效率提升

*（本段由正文结构与核心要点自动整理。）*
