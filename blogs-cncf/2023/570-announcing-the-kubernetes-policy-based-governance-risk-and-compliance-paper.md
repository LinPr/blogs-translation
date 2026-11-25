# 发布 Kubernetes 基于策略的治理、风险与合规白皮书

> 原文标题：Announcing the Kubernetes policy based governance risk and compliance paper
> 原文链接：https://www.cncf.io/blog/2023/10/19/announcing-the-kubernetes-policy-based-governance-risk-and-compliance-paper/
> 发布日期：2023-10-19

---

## 核心要点

- CNCF Kubernetes Policy 工作组发布了《Kubernetes Policy WG Paper v1》（2023-10-11 版），主题是用云原生最佳实践应对关键业务风险。
- 白皮书的核心主张是把治理、风险与合规（GRC）从手工流程转成 Policy as Code，用开放、可组合的方案替代昂贵的人工流程。
- 策略的作用是显式暴露风险，让风险在更早阶段就能被缓解，而不是等审计时才发现。
- 白皮书的另一条主线是策略可以应用到云原生生命周期的每一个阶段，而非只在部署时做一次准入校验。
- 与 GitOps 结合时，策略能让开发者获得安全的自助能力、让运维获得自治，同时为安全与合规团队提供持续合规的协作基础。
- Kubernetes Policy WG 是跨 SIG 的组织，专注 Kubernetes 的策略实现、架构与最佳实践，会议与 Slack 频道对外开放。

## 导读

这篇文章是一则公告，介绍 Kubernetes Policy 工作组新发布的白皮书。它要回答的是：在组织已经接受云原生带来的交付速度之后，治理、风险与合规这套传统上依赖人工评审的流程该怎么跟上？白皮书给出的答案是 Policy as Code——把策略写进代码、随工作流一起执行，让风险在生产之前、之中、之后都被显式看见。文章本身很短，由两位工作组联合主席与主要贡献者各写了一段引语，分别说明这份文档的动机和它想达成的协作效果。

---

CNCF Kubernetes Policy 工作组（WG）刚刚发布了[**一份关于基于策略的治理、风险与合规的新白皮书**](https://github.com/kubernetes/sig-security/blob/main/sig-security-docs/papers/policy_grc/Kubernetes_Policy_WG_Paper_v1_101123.pdf)，帮助社区了解如何用云原生最佳实践来应对关键业务风险。

这份白皮书旨在清晰地说明：为什么 Policy as Code 对组织很重要——它能减少重复性苦工（toil），并让加速交付的云原生技术得以规模化使用。

> *「对大多数组织而言，治理、风险与合规一直是手工流程，而云原生的做法是把一切代码化、自动化。这份白皮书告诉你如何用开放、可组合的方案来改造并替换掉这些昂贵的流程。」*
>
> [*Robert Ficcaglia*](https://www.linkedin.com/in/robertficcaglia/)，*CNCF Kubernetes Policy 工作组联合主席*

白皮书描述了 Kubernetes 策略如何作为构建块，用来自动化安全、合规与治理。策略显式地把风险暴露出来，并在各团队之间建立起更强的风险意识，让风险能够更早被缓解。白皮书还描述了策略如何应用到云原生生命周期的每一个阶段。

> *「当策略与 GitOps 等云原生最佳实践结合时，对那些要在多云、数据中心和边缘计算环境下保障现代应用的安全交付、并满足内外部标准的组织来说，它可以成为改变游戏规则的东西。这份白皮书展示了如何用 Policy as Code 为开发者提供安全的自助服务、为运维提供自治，并为运维与安全合规团队之间的协作式持续合规打下基础。」*
>
> [*Jaya Ramanathan*](https://www.linkedin.com/in/jayaramanathan/)*，Red Hat 杰出工程师（Distinguished Engineer），CNCF Policy 工作组主要贡献者*

Kubernetes 工作组是为了处理横跨多个 SIG 的特定主题而组织的。[**Kubernetes Policy WG**](https://github.com/kubernetes/community/tree/master/wg-policy) 专注于 Kubernetes 的策略实现、架构与最佳实践。

如果你有兴趣推进 Kubernetes 的策略管理，可以[**参加即将举行的会议**](https://github.com/kubernetes/community/tree/master/wg-policy#meetings)，或在 [**Slack 频道**](https://kubernetes.slack.com/messages/wg-policy)上给这个小组发消息。

Kubernetes Policy Management 白皮书可在 [**GitHub**](https://github.com/kubernetes/sig-security/tree/769edfa3fbcbefcf8a4a1c623ee3fe486724a17f/sig-security-docs/papers/policy_grc) 上获取。

> 💡 **译注**：为什么「策略」能同时服务治理、风险与合规三件事？因为三者的落地动作本质相同——都是对「某个资源在某个状态下允不允许存在」做出判定。手工流程下，这个判定分散在评审会、检查单和审计谈话里，同一条规则会被不同的人以不同口径执行；写成代码后，规则有了唯一来源，判定可以在 CI、准入控制（admission）、运行时三层复用。值得注意的是，策略只能暴露和阻止风险，它不能替代对风险本身的建模——把一条错误规则写成代码，只是让错误执行得更快、更一致。

## 总结

- 这份文档的定位是「教育性白皮书」而非规范：它不给 Kubernetes 增加新的 API，而是整理社区已有的策略实践与架构。
- 关键概念是 Policy as Code 加上「策略覆盖生命周期每个阶段」；如果只在部署时做准入校验，治理仍会在运行时与运维阶段出现盲区。
- 与 GitOps 的结合是白皮书强调的放大器：策略随声明式配置一起走 Git 工作流，合规证据自然沉淀在提交历史里。
- 三方收益被拆得很清楚——开发者得到安全的自助、运维得到自治、安全合规团队得到持续合规，前提是策略对三方透明可见。
- 想深入的话，入口是 GitHub 上的论文目录与 wg-policy 仓库，会议与 Slack 都公开。
- 一句话概括：GRC 的自动化不是把评审会搬到线上，而是把判定规则从人的经验里抽出来，变成可执行、可复用、可审计的代码。
