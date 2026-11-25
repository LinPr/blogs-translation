# Kubestronaut in Orbit：Samah Eddaoudi

> 原文标题：Kubestronaut in Orbit: Samah Eddaoudi
> 原文链接：https://www.cncf.io/blog/2025/02/26/kubestronaut-in-orbit-samah-eddaoudi/
> 发布日期：2025-02-26

---

## 核心要点

- Samah Eddaoudi 是网络与电信专业应届毕业生，在公司的支持下**不到六个月**考完全部五门认证（首门 2024-08-30，最后一门 2024-12-13），成为 Kubestronaut。
- 她的第一份 Kubernetes 实践是在实习期把一个微服务应用部署到集群上，此后同时承担 **Kubernetes 管理员与开发者**两种角色。
- 日常使用的 CNCF 项目：**Kubernetes、Helm、ArgoCD、Istio、Harbor、containerd**——她把这几个描述为保障高可用与安全基础设施的关键组件。
- 她对 K8s 的核心判断是「**complex, not complicated**」（复杂，但不费解）：难点在于找到起点，而认证课程提供的正是一条从起点走到完整的路线图。
- 下一步计划考 **CAPA（Certified Argo Project Associate）** 与 **ICA（Istio Certified Associate）**，方向是持续交付与服务网格。
- 她推荐的入门资源只有三个：Kubernetes 官方文档、CNCF 培训与认证、KodeKloud。

## 导读

这是 CNCF「Kubestronaut in Orbit」人物系列的其中一篇，形式是一问一答的短访谈，对象是刚拿到 Kubestronaut 称号的 Samah Eddaoudi。文章几乎没有技术细节，价值在三个地方：一是时间线——应届毕业生用不到半年拿下五门认证，说明这条路径对没有多年运维经验的人也是可行的；二是她的学习比喻——「complex, not complicated」和「拼图/钓线」的类比，恰好点出了很多人在 Kubernetes 面前卡住的真实原因（不是学不会，是不知道从哪儿开始）；三是她列出的日常工具清单，可以作为「一个真实 Kubernetes 管理员的技术栈长什么样」的参考样本。

---

### **认识一下 Samah**

本周的 Kubestronaut in Orbit 是 Samah Eddaoudi！作为网络与电信专业的新近毕业生，Samah 凭借扎实的技术基础转入 DevOps 与云工程领域。求学期间，一次实习把她带进了 DevOps 的世界，她也在那里对 Kubernetes（K8s）产生了浓厚兴趣。意识到它的重要性之后，她接连拿下五门认证，成为了 Kubestronaut。

在所在公司 techmyteam 的支持下，Samah 用不到六个月就拿到了全部五门认证——第一门完成于 2024 年 8 月 30 日，最后一门完成于 2024 年 12 月 13 日！她的旅程既有挑战也有收获，她也渴望继续为 DevOps 与云工程社区做贡献。

如果你想像 Samah 一样成为 Kubestronaut，可以到 **[CNCF Kubestronaut 页面](https://www.cncf.io/training/kubestronaut/)** 了解详情。

### **你是什么时候开始接触 Kubernetes 和/或云原生的？第一个项目是什么？**

我的 Kubernetes 之旅始于最初的那次实习，同事把这一平台介绍给了我。我的第一个项目是在一个 Kubernetes 集群上部署一套微服务应用，这让我在容器编排与管理上获得了实操经验。

### **你现在主要做或使用哪些 CNCF 项目？职业生涯中你最喜欢哪些项目？**

在目前的岗位上，我同时是 Kubernetes 管理员和开发者。我负责准备与管理 Kubernetes 集群，通过选择合适的资源来部署客户应用，确保每个项目的微服务在同一个集群内安全、隔离地运行。我最珍视的项目之一，是作为 DevOps 实习生做的第一个重要项目，我在工程毕业论文里也讨论了它。虽然它不如现在的项目复杂，但我觉得收获特别大，因为它标志着我 Kubernetes 之旅的起点。我搭建并管理了那个集群，把应用部署到开发、测试和生产环境，从而亲身感受到 Kubernetes 在单个集群内安全、隔离地管理应用生命周期的好处。日常工作中我用到了很多 CNCF 项目——包括 Kubernetes、Helm、ArgoCD、Istio、Harbor 和 containerd。大多数 CNCF 工具与项目都是我架构中的关键部分，用来保障高可用与安全的基础设施。

> 💡 **译注**：「确保每个项目的微服务在同一个集群内安全、隔离地运行」这句话点出了多租户集群的核心矛盾——共享一个集群能省成本、简化运维，但隔离一旦做错就是事故。真正承担隔离职责的其实不是 Kubernetes 本身，而是几个底层组件：命名空间做逻辑分区、RBAC 划权限边界、NetworkPolicy（通常由 CNI 如 Calico/Cilium 实现）划网络边界；再加上 Istio 这类服务网格在七层补充 mTLS 与授权策略。所以她把 Istio、containerd、Harbor 和 Kubernetes 并列，不是随手罗列——**编排、运行时、网络、镜像供给**四件事缺一不可。

### **这些认证或 CNCF 对你的职业发展有什么帮助？**

CNCF 认证在验证我的专业能力、提升行业可信度方面起了关键作用。它们为我打开了通往更高阶岗位与项目的大门，让我能有效地为云原生相关工作做贡献。

### **对于想上手 K8s 的人，你还有哪些书/网站/课程推荐？**

对于想深入 Kubernetes 知识的人，我推荐以下资源：Kubernetes 官方文档、CNCF 培训与认证，以及 KodeKloud。

### **空闲时间你做什么？**

空闲时间我大多打游戏；精力更足的时候，我喜欢了解新的 DevOps 工具与技术。作为刚毕业的工程专业学生，我觉得要学的东西很多，而我很享受这个学习过程。

### **对于刚踏上 K8s 认证之路的人，你想说什么？有什么技巧？**

我鼓励每个有兴趣深入了解 Kubernetes（K8s）的人都去学。它一开始可能显得很难，但它是**复杂**的工具，不是**费解**的工具。我们构建知识应该像拼拼图，或者像顺着一根钓鱼线走——**找到起点对正确的开端至关重要**。认证课程提供了最好的路线图，让我们能一步一步学到拼图完整。一旦完成，你会发现 K8s 变成了一本打开的书，可以自由探索和试验。

> 💡 **译注**：这里的 complex / complicated 之分值得展开，因为它决定学习策略。**complicated** 指零件多但关系确定，拆开逐个学就能掌握（像机械钟表）；**complex** 指组件之间有大量隐式耦合与反馈，必须整体理解才有意义（像生态系统）。Kubernetes 属于后者：单独背 `Deployment` 的字段没用，得知道它如何经 ReplicaSet 影响 Pod、Pod 又如何被 Service 选中、被 NetworkPolicy 约束。这也是「找到起点」比「记住细节」更重要的原因——起点选错（比如先啃 kube-apiserver 源码），后面每一步都会失去参照。

### **今天云原生生态远不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？**

当然。我计划继续考取 CNCF 的其他认证，以拓宽自己在云原生生态中的专业面。**[Certified Argo Project Associate（CAPA）](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/)** 和 **[Istio Certified Associate（ICA）](https://training.linuxfoundation.org/certification/istio-certified-associate-ica/)** 已在计划中，它们与我持续交付和服务网格方面的兴趣相契合。

### **在这次访谈里你还想分享什么？**

我想强调深入掌握 Kubernetes（K8s）知识的重要性，因为它是云原生技术的地基。通过备考并取得 K8s 认证，你会获得体系化的知识，从而能在 K8s 环境中探索各种工具与方案，也能定制出属于自己的一套。

## 总结

- **六个月五门认证是可行的**，前提是有公司支持与明确路线——Samah 的时间线（2024-08-30 到 2024-12-13）提供了一个可对标的样本，而不是「多年运维老兵才能考」的神话。
- **管理员 + 开发者双重角色的价值**：她既建集群又部署应用，这让她理解隔离不只是「开个 namespace」，而是 RBAC、NetworkPolicy、服务网格、镜像仓库共同作用的结果。
- **complex ≠ complicated**：这是全文最有信息量的一句。K8s 的难度在关系网而不在单点，所以学习顺序（起点）比学习时长更关键，认证课程的最大作用就是提供这个顺序。
- **工具清单≈技术栈骨架**：Kubernetes（编排）、containerd（运行时）、Harbor（镜像供给）、Istio（网络与安全）、ArgoCD（交付）、Helm（打包）——这六件套基本覆盖了一个生产级集群的最小闭环。
- **下一步方向很清晰**：CAPA 对应持续交付，ICA 对应服务网格，两条线都指向「在 K8s 之上把交付与流量管起来」，这是从会用走向会建的自然延伸。

一句话概括：这篇访谈没有新知识，但它给了一个具体的人、具体的时间线和具体的学习方法——对卡在「不知道从哪儿开始」的人来说，这比再读一遍官方文档更有用。
