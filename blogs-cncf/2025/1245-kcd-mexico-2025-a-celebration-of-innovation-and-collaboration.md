# KCD Mexico 2025：一场关于创新与协作的庆典

> 原文标题：KCD Mexico 2025: A Celebration of Innovation and Collaboration
> 原文链接：https://www.cncf.io/blog/2025/07/19/kcd-mexico-2025-a-celebration-of-innovation-and-collaboration/
> 发布日期：2025-07-19

---

## 核心要点

- 2025 年 3 月 29 日（周六），Kubernetes Community Day（KCD）Mexico 2025 在瓜达拉哈拉举办，到场 200 多名从业者、爱好者与专家。
- 演讲阵容有 30 多位国际讲者，来自美国、西班牙、哥斯达黎加、哥伦比亚、巴西、危地马拉，另有墨西哥本国社区领袖。
- 议题集中在 Kubernetes 的优化、安全与可伸缩性，具体包括 Karpenter + Amazon EKS（Spot 实例与 Graviton 处理器做智能自动扩缩）、Istio + KubeVirt 混合架构、API Gateway + OpenTelemetry + Cilium 的可观测性组合、以及用 KubeVirt 把 CI/CD 从 GitHub 托管 Runner 迁到自建 Runner。
- 合规与绿色基础设施是本场的两条暗线：一边是满足 PCI DSS、HIPAA、GDPR 的集群加固实践，一边是在不牺牲效率与预算的前提下降低环境影响的方案。
- 赞助方为 Akamai、AWS、Cast AI、CNCF、EPAM、Hopla Software、Improving、Koch、SoftServe、SUSE、Zillow；组织者是 10 位本地社区志愿者。
- 瓜达拉哈拉被称作「墨西哥的硅谷」，这场活动被用来印证该城市作为云原生与开源技术枢纽的影响力正在上升。

## 导读

这是一篇社区活动回顾，而不是技术长文：2025 年 3 月 29 日，KCD Mexico 在瓜达拉哈拉落地，一天议程、200 多人、30 多位国际讲者。文章的价值不在深度，而在于它给出了一份「拉美社区在关心什么」的切片——Kubernetes 成本优化（Karpenter + Spot + Graviton）、合规加固（PCI DSS/HIPAA/GDPR）、Istio 与 KubeVirt 的混合架构、以及用 KubeVirt 自建 CI/CD Runner 摆脱 GitHub 托管 Runner 的路径。如果你在评估区域社区活动该讲什么、或者想了解拉美云原生生态的成熟度，这份议题清单可以直接当参考。

---

2025 年 3 月 29 日（周六），瓜达拉哈拉变成了云原生技术的中心——Kubernetes Community Day 2025 在这里盛大举办。这场活动聚集了 200 多名 Kubernetes 与云计算领域的从业者、爱好者与专家，营造出浓厚的创新与协作氛围。

# 一整天的学习与连接

活动提供了一个活跃的平台，社区在这里交换想法、工具与最佳实践，共同塑造基础设施即代码的未来。当天议程高度聚焦技术内容，配合协作式的氛围，全天排满了学习、连接与共建的机会。

# 一份全球化的议程

活动有 30 多位国际讲者，来自美国、西班牙、哥斯达黎加、哥伦比亚、巴西和危地马拉，此外还有墨西哥本国的社区领袖。议程覆盖了多样化的演讲、工作坊与现场演示。关键主题包括 Kubernetes 的优化、安全与可伸缩性，重点放在如何用工具与策略把云原生环境的潜力发挥到最大。

# 亮点与关键议题

活动深入探讨了与 Kubernetes 优化和效率相关的关键话题，重点介绍能改善资源管理、安全性和应用可伸缩性的工具。亮点包括：

- **Karpenter + Amazon EKS**：结合 Spot 实例与 Graviton 处理器做智能自动扩缩，兼顾性能与成本效率。
- **安全优先**：为满足 PCI DSS、HIPAA、GDPR 等法规而做的集群加固策略，抵御真实威胁。
- **API Gateway、OpenTelemetry 与 Cilium**：在分布式环境中增强可见性、可追踪性与控制力。
- **Istio + KubeVirt**：把容器与虚拟机各自的长处结合起来的混合架构。
- **云原生 CI/CD**：借助 KubeVirt，从 GitHub 托管 Actions 迁移到自建 Runner 方案。
- **绿色基础设施**：在不牺牲效率与预算的前提下降低环境影响的最佳实践。

> 💡 **译注**：这里「GitHub-Hosted Actions 迁到 Self-Hosted + KubeVirt」值得多看一眼，因为它不是为了省钱而做的折腾。托管 Runner 跑在别人的机器上，构建产物、凭据、内网依赖都要跨边界；用 KubeVirt 在自有集群里起 Runner，等于把 CI 变成集群内的一种工作负载，可以和现有的网络策略、镜像仓库、密钥管理共用同一套边界。代价是你得自己维护 Runner 的生命周期、节点伸缩和缓存——正是 KubeVirt 在这里出场的原因：既能跑容器化的 Runner，也能跑必须用虚拟机的老式构建环境。

# 不止于一场活动，而是一次体验

KCD Mexico 2025 不只是又一场会议，它是一次社区共建的体验。参会者不仅从国际讲者那里学习，也和来自拉美各地的同行交换经验、挑战与教训。问答环节激发了关于落地实现、常见坑点与生产环境创新方案的深入讨论，全程氛围开放、协作、充满能量。

# 社区 + 技术 = 未来

KCD Mexico 是对协作、创新与技术卓越的一次生动庆典。活动举办地瓜达拉哈拉常被称为「墨西哥的硅谷」，这也印证了该城市作为云原生与开源技术枢纽的影响力正在增长。它再次确认了社区在推动 Kubernetes 生态前进中的关键作用。

从 DevOps 与 CI/CD 到 Crossplane、EKS、Istio 和 KubeVirt，各个演讲展示了应对当今基础设施挑战的有力工具与前瞻策略。KCD Mexico 不只是一场会议，它更像一个催化剂：连接从业者、激发新想法，并让参与者带着能立刻上手的实用知识离开。

# 致谢赞助方与组织者

我们深深感谢慷慨的赞助方——Akamai、AWS、Cast AI、CNCF、EPAM、Hopla Software、Improving、Koch、SoftServe、SUSE 和 Zillow——是你们的支持让这场活动成为可能。

也要向充满热情的组织者致以诚挚谢意：Abraham Alfaro、Alejandro Mercado、Alejandro Rodríguez、Álvaro Soto、Cassandra Valadez、Eduardo Salazar、Gloria González、Hazzim Anaya、Rodolfo Martinez 和 Victor Morales。是你们的投入把一个设想变成了有影响力的体验。

在墨西哥科技之都的中心，我们正以社区驱动的方式，一步一步塑造云原生技术的未来。

---

## 总结

1. **规模与构成**：一天议程、200 多名参会者、30 多位国际讲者（美国、西班牙、哥斯达黎加、哥伦比亚、巴西、危地马拉），说明拉美 KCD 已经能组织起跨区域的讲师网络。
2. **议题偏好反映本地诉求**：成本优化（Karpenter + Spot + Graviton）、合规加固（PCI DSS/HIPAA/GDPR）、混合架构（Istio + KubeVirt）这三类占比最高，都是「已经在生产上跑，且在算钱和算合规」的团队才会关心的题目。
3. **KubeVirt 是隐藏主角**：它同时出现在混合架构与自建 CI/CD Runner 两个议题里，说明「容器跑不动的那部分工作负载」正在成为集群统一调度的下一块拼图。
4. **社区活动的真实产出是连接**：文章没有给技术细节，价值在于议题清单与人际网络；想跟进具体方案，应该去找对应讲者的 slides 或录像，而不是指望这篇回顾。
5. **一句话概括**：这场活动的意义是把「拉美团队在生产上遇到的真问题」摆上台面，而不是宣布什么新技术。
