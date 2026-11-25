# 轨道上的 Kubestronaut：Kolawole Olowoporoku

> 原文标题：Kubestronaut in Orbit: Kolawole Olowoporoku
> 原文链接：https://www.cncf.io/blog/2024/07/30/kubestronaut-in-orbit-kolawole-olowoporoku/
> 发布日期：2024-07-30

---

## 核心要点

- Kolawole Olowoporoku 是位于尼日利亚拉各斯的 SEKAI 高级站点可靠性工程师（Senior SRE），2019 年开始接触 Kubernetes。
- 他的主力技术栈是 Kubernetes + ArgoCD，并常用 Prometheus、Linkerd、Helm 与 OpenTelemetry。
- ArgoCD 是他评价最高的项目：它从根本上改变了在 Kubernetes 上以 GitOps 方式管理大规模应用的方法，他说自己所有设计「都从 ArgoCD 开始、也以 ArgoCD 结束」。
- 他认为 CKA、CKAD、CKS 三张认证最有价值的部分是动手实操，认证让他深入了日常工作中不会主动触及的主题。
- 他的学习建议只有三条：吃透基础、尽可能多动手（起集群、拆集群、重复）、别把陡峭的学习曲线当成压力。
- 下一步计划补齐 GitOps、监控与服务网格方向的认证，因为云原生生态早已不止 Kubernetes。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的一篇人物访谈，被访者是尼日利亚拉各斯的 SRE Kolawole Olowoporoku。访谈内容分三类：技术栈偏好（Kubernetes 为核心，ArgoCD 是设计起点，Prometheus / Linkerd / Helm / OpenTelemetry 为常用配件）、认证的实际作用（不是敲门砖，而是逼自己练平时不碰的东西）、以及给新人的建议（基础、动手、别怕曲线陡）。这类文章不提供技术细节，但对正在规划 K8s 学习路径的人有参考价值：注意他把「动手」排在书单之前。

---

## 认识一下 Kolawole

本周的 Kubestronaut in Orbit 是 Kolawole Olowoporoku，他在 SEKAI 担任高级站点可靠性工程师（Senior Site Reliability Engineer），身兼多职。Kolawole 热爱学习，也热爱开源，现居尼日利亚拉各斯。

如果你也想成为像 Kolawole 这样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

### **你是什么时候开始接触 Kubernetes 的？第一个项目是什么？**

2019 年开始用 Kubernetes。

### **你目前主要使用或参与哪些 CNCF 项目？职业生涯中你最喜欢哪些项目？**

Kubernetes 是我的主要方向，也是我的「初恋」；我参与或使用的大多数 CNCF 项目，通常都围绕「在 Kubernetes 里构建」或「用 Kubernetes 构建」展开。

[ArgoCD](https://github.com/argoproj/argo-cd) 是我最近非常享受的另一个项目。它从根本上改变了我们用 GitOps 管理 Kubernetes 上大规模应用的方式。如今我所有的设计都从 ArgoCD 开始、也以 ArgoCD 结束，我相信在未来几年它还会变得更重要。

我经常使用的其他项目还包括 [Prometheus](https://github.com/prometheus)、[Linkerd](https://github.com/linkerd)、[Helm](https://github.com/helm) 和 [OpenTelemetry](https://github.com/open-telemetry)。这些工具各有独特优势，对我所在环境的健壮性与效率贡献很大。

继续阅读

- 认识另一位 Kubestronaut in Orbit：[Peter Barczi](https://www.cncf.io/blog/2024/07/05/kubestronaut-in-orbit-peter-barczi/)
- Zhilong Wang 是[中国最早的几位 Kubestronaut 之一](https://www.cncf.io/blog/2024/06/20/kubestronaut-in-orbit-zhilong-wang/)
- 这位 Kubestronaut 喜欢[深入 K8s 的复杂性](https://www.cncf.io/blog/2024/06/07/kubestronaut-in-orbit-khushboo-khatter/)
- [你\*自己\*想成为 Kubestronaut 吗？](https://www.cncf.io/training/kubestronaut/) 这里是需要做的事！
- 立即注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

### **这些认证对你的职业发展有什么帮助？**

认证在帮助我深入一些原本可能不会去碰的具体主题上起到了关键作用。[CKA](https://www.cncf.io/training/certification/cka/)、[CKAD](https://www.cncf.io/training/certification/ckad/) 和 [CKS](https://www.cncf.io/training/certification/cks/) 这三门考试尤其让我觉得有意思，因为它们都是动手实操的形式。

这些认证为我的工作打开了新机会，也让我的简历更有分量——一些原本不会考虑我的场合，现在会考虑我。认证当然不是一切，但如果你本身已经把活干得不错，它能显著提升你做成更大事情的几率。通过认证获得的专业能力认可，可以成为职业发展的强力催化剂。

> 💡 **译注**：为什么 SRE 普遍认为「动手实操型认证」比笔试更有价值？因为运维能力的瓶颈通常不在「知不知道」，而在「在压力下能不能做对」——CKA/CKAD/CKS 都是限时、在真实集群上操作的考试，它检验的恰好是 `kubectl` 熟练度、故障定位顺序、以及对 RBAC/NetworkPolicy 这类安全原语的肌肉记忆。这类能力只有在真实环境里反复操作才能形成，而考试给出的是一个「逼你真的去敲」的截止日期。证书本身会过期，但这种熟练度不会。

### **CNCF 对你个人或职业发展有什么帮助或影响？**

除了认证带来的巨大帮助之外，我还在 CNCF 社区里认识了一些非常了不起的人。能为社区尽我所能地做贡献，我感到非常自豪。我发现自己在 CNCF 里参与得越多，就越想继续参与下去。社区的支持，以及合作与学习的机会，都是无价的。

### **对于想从事 K8s 工作的人，你还有哪些书、网站或课程可以推荐？**

**指南：**

- Kelsey Hightower 的 Kubernetes the Hard Way

**书籍：**

- Kelsey Hightower、Brendan Burns、Joe Beda 的《Kubernetes Up & Running: Dive into the Future of Infrastructure》
- Matt Butcher、Karen Chu 的《Helm: The Definitive Guide》

**课程：**

- A Cloud Guru 或 KodeKloud 的 Certified Kubernetes Administrator（CKA）、Certified Kubernetes Application Developer（CKAD）、Certified Kubernetes Security Specialist（CKS）课程
- Killer Koda：一个提供动手 Kubernetes 实验与挑战的多功能平台。
- Killer Shell 在 YouTube 上的 Kubernetes CKS Full Course：一门免费、全面的 Kubernetes 安全视频课程。

### **你空闲时间做什么？**

空闲时间我喜欢读技术书，让自己保持更新、把知识挖得更深。偶尔也打打电子游戏，这是很好的放松方式。此外我很喜欢看体育比赛，尤其是足球和网球。

### **对于刚刚开始 Kubernetes 认证之路的人，你会说什么？有什么技巧吗？**

- **吃透基础**：花时间去理解核心概念。Kubernetes 是一项强大的技术，它会长期存在下去，扎实的基础会在长跑中让你脱颖而出。

- **动手实践**：尽可能多折腾。起集群、拆掉、再重复。用 Killerkoda 这类平台做动手实验，再挑一本好书把知识挖深、让兴趣保持下去。

- **享受过程**：学 Kubernetes 一开始可能很吃力，但让它保持有趣很重要。不要被陡峭的学习曲线压垮。把学习和让你愉快的事情平衡起来，你会发现学习之旅变得更有意思、也更有回报。

### **今天云原生生态早已远超 Kubernetes。你打算考 CNCF 的其它云原生认证吗？**

当然。学习永远不会停止，我希望在不久之后拿到一些和 GitOps、监控、服务网格相关的认证。

### **你最初是怎么接触云原生和 Kubernetes 的？**

纯粹出于兴趣——甚至在我把它用进工作之前就开始了。我很好奇它到底是怎么回事，很快就发现自己深陷其中。学得越多，我越着迷。我意识到 Kubernetes 是我想要掌握并且长期投入的东西。从那一刻起，我就知道这是我接下来想做出成绩的方向。

---

## 总结

- **技术栈结构清晰**：以 Kubernetes 为底座，ArgoCD 负责交付，Prometheus 负责观测，Linkerd 负责服务网格，Helm 负责打包，OpenTelemetry 负责遥测——六件套覆盖交付、观测、网络与打包，没有冗余项目。
- **ArgoCD 是认知转折点**：他说「所有设计都从 ArgoCD 开始、也以 ArgoCD 结束」，意思是 GitOps 不再是一个附加步骤，而是架构的起点——先想清楚状态如何声明、如何收敛，再谈具体工作负载。
- **认证的价值在于「被迫练习」**：CKA/CKAD/CKS 的实操形式把学习从「读文档」推到「在限时环境里真正操作」，这是他反复强调的重点。
- **给新人的建议有优先级**：基础 → 动手 → 心态，书单排在动手之后；Kubernetes the Hard Way 被列为指南而非书籍，也暗示了这条路径的定位是「亲手搭一遍」。
- **职业路径可复制**：从「纯粹出于兴趣」的自学开始，先着迷再用于工作，最终走到 Senior SRE——兴趣先于岗位需求，是这类访谈里反复出现的模式。
- **一句话概括**：证书定义的是你该会的清单，ArgoCD 决定的是你每天怎么干活，而把两者连起来的是反复动手。
