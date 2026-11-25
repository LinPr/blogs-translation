# 把可持续性重新拉回讨论：CNCF 云原生可持续性月东京场

> 原文标题：Bringing sustainability back into the conversation: CNCF Cloud Native Sustainability Month Tokyo
> 原文链接：https://www.cncf.io/blog/2025/12/24/bringing-sustainability-back-into-the-conversation-cncf-cloud-native-sustainability-month-tokyo/
> 发布日期：2025-12-24
> 原文作者：Sunyanan Choochotkaew（KubeCon+CloudNativeCon Japan 2025 议程联合主席、CNCJ 董事会成员）

---

## 核心要点

- CNCF 环境可持续性 TAG 两年前（AI 刚在云原生生态起量时）发起 Sustainability Week/Month，前两届在全球举办了 20 多场本地 meetup；2025 东京场含 3 个环节。
- Green Software Foundation 的方向正从「软件」扩到「硬件 + AI 标准化」，在推 SCI for AI、Green AI Lifecycle、SCI for Web 三项工作。
- FinOps 到 GreenOps 的迁移在日本仍停在「成本优化」阶段；作者的落地建议只有两条：把碳影响挂钩财务指标（税收优惠、会员折扣），以及 GSF 与 CNCF 跨社区协作。
- 时空负载转移（space-time workload shifting）能用到更绿的电，但前提是**不能**为了便宜而把负载搬到电网更脏的区域。
- 可操作推荐：采用 SCI 标准指标、用 LLM 优化软件能效、把 MCP server 接到 Kepler 上取实时能耗数据。
- 学术侧的结论是碳数据「能测但难用」：已有公司在追踪排放，难点在采集可行动的数据，且收益是长期的。

## 导读

这是一篇本地 meetup 的复盘，主线是「AI 高速发展时，可持续性如何不被挤出议程」。东京场三个环节分别覆盖标准（Green Software Foundation 的新方向）、财务（FinOps 到 GreenOps 的现实差距）和技术（Kepler + MCP、SCI 指标、时空负载转移）。文章偏观点与活动记录，但给出的几条建议都很具体：把碳和钱挂钩、用统一指标、把能耗数据接进 AI 可查询的接口。读完你能判断自己所在的组织大致处在 GreenOps 的哪一步。

---

不可否认，AI 是一项突破性技术，没有人愿意被落下。然而，当 AI 加速云原生世界的创新时，环境可持续性常常被放到一边，被视为可能拖慢进度的事——至少短期看是这样。

为解决这个问题，CNCF 的环境可持续性 TAG（Technical Advisory Group）在两年前发起了 [Sustainability Week 倡议](https://tag-env-sustainability.cncf.io/events/cloud-native-sustainability-week-2023/)，时间点恰好是 AI 开始在云原生生态起势的时候。该倡议与本地社区共同举办，目的是为云原生生态内的可持续性工作创造讨论空间。AI 既可能是威胁，也可能是工具，而这些讨论很重要。

前两年，Sustainability Month 在全球范围内举办了 20 多场本地 meetup。

本文分享 [CNCF Cloud Native Sustainability Month 2025 – 东京本地 meetup](https://community.cncf.io/events/details/cncf-cloud-native-community-japan-presents-cncf-cloud-native-sustainability-month-2025-local-meetup-tokyo/) 的亮点。活动包含三个环节：Green Software Foundation 的演讲、一场探讨 FinOps 与 GreenOps 关系演变的圆桌讨论，以及对近期开源社区与学术会议要点的回顾。

### Green Software Foundation（GSF）：现状与下一步

我们以 Yasumasa Suegana（NTT DATA）的一场精彩演讲开场，他分享了 Green Software Foundation 的最新方向：重心正从软件扩展到硬件和 AI 标准化。

**即将推进的关键工作**包括：

- SCI for AI：为 AI 工作负载制定标准化的碳排放强度指标。
- Green AI Lifecycle：为从始至终的可持续 AI 开发建立框架。
- SCI for Web：汇集成员，为 Web 与云原生系统定义可持续性标准。

**要点：** 软件可持续性正在演变成一场更广的对话，把硬件、AI 和 Web 都包含进来，Green Software Foundation 这样的组织正在为此出力。

### 从 FinOps 到 GreenOps：什么有效、缺什么、下一步是什么

圆桌环节的嘉宾是 Satoshi Matsuzawa（Hitachi）、Wataru Hirano（NTT DATA）和 Yohei Nakajima（IBM），他们分享了 FinOps 社区的观察，并探讨这些实践如何演进以支撑可持续性。

在全球范围内，可持续性正开始进入 FinOps 的讨论，但在日本，关注点仍主要停留在成本优化上。那么该如何往前走？

嘉宾给出了几个务实步骤：

- 把碳影响与财务指标挂钩——例如把税收优惠或会员折扣与绿色报告绑定。
- 在 Green Software Foundation（GSF）与 CNCF 这类社区之间协作，共享资源、加速进展。

**要点：** 从 FinOps 转向 GreenOps 不会一夜发生。它需要创造力、协作，以及有分量的激励，才能让可持续性成为财务运营的核心部分。

> 💡 **译注**：FinOps 的回答是「这一笔花多少钱」，GreenOps 问的是「这一笔排多少碳」，两者的度量对象不同，所以难迁移的不是工具而是口径。成本有账单作为唯一事实源，碳排则要靠能耗模型估算（CPU/GPU 利用率 × 硬件功耗曲线 × 电网碳强度），误差天然更大。这也解释了文中为什么强调「挂钩财务指标」——只有当碳数据能换成钱（税、折扣、报告合规），它才会被真正纳入决策。

### 会议回顾：值得关注的云原生可持续性洞察

最后，我们请来 Scott Trent（IBM）、Marco Gonzalez（Red Hat）和 Takuya Iwatsuka（NTT 计算与数据科学实验室），分享今年各类活动与会议中的可持续性亮点，包括 Japan Community Day（KubeCon + CloudNativeCon Japan 的前置活动）、Open Source Summit Korea，以及 IPSJ/SIGSE 软件工程研讨会（SES）中的「脱碳社会中的软件工程」工作坊。

**关键洞察**包括：

- **性能 vs. 可持续性**：两者并不总是对立。时空负载转移（space-time workload shifting）这类技术可以利用更绿的能源——但必须避免把负载转移到电力更脏的区域（即使那里更便宜）。
- **标准指标与 AI 优化**：采用 SCI 指标、用 LLM 优化软件的能效，是最受推荐的两项做法。
- **用 MCP 获取实时能耗洞察**：把 MCP server 与 Kepler 集成，可以同时提供实时的动态能耗数据和可行动的优化建议。这个集成是「AI 连接如何推动云原生可持续性」的一个实际例子。
- **学术视角**：SES 工作坊强调了测量与降低软件环境影响的方法。虽然已有公司在追踪碳排放，难点在于采集可行动的数据——而且收益是长期的，不是立竿见影的。

### 为什么这件事重要

AI 与可持续性并非互斥。通过促进 FinOps、GreenOps 与云原生社区之间的协作，并采用标准化的指标与工具，我们可以让创新与环境责任保持一致。

### 下一步做什么

- **一起思考**：我们如何让可持续性成为云原生创新的核心部分？
- **联系社区**：加入 CNCF Slack 工作区的 **#tag-operational-resilience** 频道，分享你的故事和想法。
- **在日本的读者**：关注并加入 [Cloud Native Community Japan（CNCJ）](https://community.cncf.io/cloud-native-community-japan/)，留意即将举办的活动与 meetup。

## 总结

- **这套议题的最大阻力不是技术，而是「可持续性 = 拖慢进度」的默认假设**。文章的对策是把碳换算成钱（税、折扣、合规报告），让它在财务语言里可比较。
- **标准先于工具**。GSF 正在补的三块拼图——SCI for AI（AI 工作负载的碳强度）、Green AI Lifecycle（全生命周期框架）、SCI for Web（Web 与云原生系统）——是为了让不同厂商的数字能横向比较。
- **「更绿」不等于「更便宜」**。时空负载转移必须同时看电网碳强度，只按电价调度会把负载推向煤电区域，反而增加排放。
- **可观测性是前提**。Kepler 提供容器级能耗，MCP server 让 LLM 能查询这些数据并给出建议；没有度量就没有优化。
- **日本的差距在意识而不在工具**：FinOps 实践成熟但停在成本，GreenOps 需要先在组织内部建立「碳也是成本」的共识。
