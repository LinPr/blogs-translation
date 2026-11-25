# CloudNativeSecurityCon 2023 参会笔记

> 原文标题：Notes from CloudNativeSecurityCon 2023
> 原文链接：https://www.cncf.io/blog/2023/02/20/notes-from-cloudnativesecuritycon-2023/
> 发布日期：2023-02-20

---

## 核心要点

- Yahoo 在 700+ 个 Kubernetes 集群、日均发布 5K+ 容器镜像的规模上做供应链安全：用 Sigstore Cosign 签名、Kyverno 验签，构建期用 Grype 与 Syft 采集元数据并推送到 OCI registry，部署时再校验。
- Yahoo 目前的校验链路仍由多个 webhook 拼接（Grafeas 查元数据、Kyverno 查镜像签名），未来计划收敛到 Sigstore + Kyverno 一套；他们还用 Kyverno 策略做「镜像新鲜度」检查，阻止长期未更新的镜像。
- Andrew Martin 指出「先过策略再开通资源」的传统 IaC 做法在云原生下失效：开发者自助申请 LoadBalancer、Crossplane 动态创建 S3 桶，都是运行时才出现的资源，策略必须同时覆盖 admission 与运行时扫描。
- Google 的 Brandon Lum 把供应链安全拆成生产者与消费者两侧，并给出供应链工作组正在定义的三类策略：Reactive（查询是否受影响）、Preventive（拦截不合规制品）、Proactive（用 scorecard 等属性预防下一次失陷）。
- SLSA（OpenSSF）提供合规等级，GUAC 负责把供应链制品之间的关系聚合成图，二者与 Kyverno、Sigstore policy controller 组合后，才能在准入阶段校验构建期产生的 attestation。
- 作者的关键观察：讲台上热议 eBPF 安全与供应链安全，但终端用户私下问得最多的仍是 Pod 安全、多租户和最佳实践策略——别被新兴技术带偏，先把基础积木搭好。

## 导读

这是一份来自首届独立 CloudNativeSecurityCon 的参会笔记，视角很具体：作者 Jim Bugwadia（Kyverno 维护者）只挑了自己关心的 Kubernetes 策略与治理相关场次。文章记录了 Yahoo 如何在 700+ 集群上做供应链校验、ControlPlane 为何认为传统 IaC 策略方式在云原生下失效、以及 Google 对供应链安全「生产者/消费者」两侧与三类策略的划分。最后那段观察尤其值得一读：会场热度与用户真实痛点之间的落差，本身就是一条重要的选型建议。

---

云原生计算基金会（CNCF）于 2 月 1 日至 2 日在西雅图举办了首届独立 Cloud Native Security Conference。以下是我对这场活动的一些亮点记录。

随着容器与 Kubernetes 等云原生技术的普及，安全始终是一个活跃话题。在以往的 KubeCon 上，SecurityCon 是一个同期举办（co-located）的活动。然而由于关注度高、议题数量多，这个活动很快变得过于庞大，如今已成为一场独立的会议。

虽然有不少有趣的场次（而且常常是多个场次同时进行），这里我只聚焦与 Kubernetes 策略和治理相关的内容。

## Yahoo 如何保障其软件供应链安全

来自 Yahoo 的 Hemil Kakadia 与 Yonghe Zhao 深入分享了他们保障软件供应链安全的历程，覆盖 700+ 个 Kubernetes 集群和日均发布 5K+ 的容器镜像。他们首先说明了软件供应链安全为何重要，并指出近期一项调查显示，五分之三的企业曾成为供应链攻击的目标。

他们用 Sigstore Cosign 为镜像签名，用 Kyverno 校验镜像。构建阶段，他们用 Grype、Syft 这类工具采集元数据，并把信息发布到 OCI 镜像仓库，以便在部署阶段进行校验。

他们目前使用多个 webhook：Grafeas 负责元数据检查，Kyverno 负责镜像签名检查。未来他们计划探索收敛到 Sigstore 与 Kyverno 上。

他们做的一件有趣且实用的事是运行「镜像新鲜度」检查——用一条 Kyverno 策略找出长时间未更新的镜像。

这条策略可以在 Kyverno 策略库中找到：https://kyverno.io/policies/other/block\_stale\_images/block-stale-images/。

随着云原生项目逐渐成熟并提供更多能力，Yahoo 保障软件供应链的旅程仍在演进。这会是一条值得关注的路线，我也期待该团队带来更多分享！

完整视频见 [How to Secure Your Supply Chain at Scale – Hemil Kadakia & Yonghe Zhao, Yahoo](https://youtu.be/6Zz798IW8Gs)。

## 基础设施即代码的演进

在「Avoiding IAC Potholes with Policy + Cloud Controllers」这场分享中，来自 Controlplane 的 Andrew Martin 解释了为什么传统 IaC 做法——在开通资源之前先应用策略——在支持开发者自助服务的云原生技术下并不奏效。

举例来说，在 Kubernetes 中，新的基础设施可能由开发者的操作动态申请，比如在工作负载中申请一个 Kubernetes LoadBalancer Service。此外，来自各大厂商和 Crossplane 等 CNCF 项目的 cloud controller，允许把云基础设施（例如一个 AWS S3 桶）作为工作负载的一部分来开通。

云原生的这种动态、自助的性质，要求有新的方式来实现策略与治理。云原生策略控制器需要能在流水线中、在准入控制（admission control）时、以及通过运行时扫描，对任意 Kubernetes 资源应用策略。

Andy 还演示了 Rowan Baker 构建的一个方案，展示了基于策略的合规如何被自动化。该方案使用了 Lula——Defense Unicorns 的 Brandt Keller 开发的工具，它把 Kyverno 策略映射到 NIST 的开放安全控制评估语言（OSCAL）规范。

完整视频见：[Avoiding IAC Potholes with Policy + Cloud Controllers – Andrew Martin, ControlPlane](https://www.youtube.com/watch?v=cvoWlwftbEE&list=PLj6h78yzYM2NQ-Zi_k5qVmZyxSmLBzM6V)。

> 💡 **译注**：为什么「先过策略再开通」会失效？因为策略的执行点从「一次性审批」变成了「持续存在的控制面」。资源可以在任意时刻由任意控制器创建，所以策略必须挂在 admission webhook 和运行时扫描这类必经路径上，而不是挂在工单流程里。

## 软件供应链安全的下一步

在第二天的主题演讲中，来自 Google 的 Brandon Lum 分享了他的团队与 SIG Security 团队在软件供应链安全方面的工作。

Brandon 从生产者与消费者两个视角覆盖了供应链安全。他先介绍了用于建立信任、产出软件供应链制品的项目与工具；接着讲到了消费这些数据的工具。

一种消费方式是聚合供应链数据，这正是新项目 GUAC（Graph for Understanding Artifact Composition 的缩写）所做的事（下一篇分享会有更多介绍！）。

策略引擎（例如 CNCF 项目 Kyverno 与 OPA/Gatekeeper）被用来消费制品与元数据，并执行安全检查：

Brandon 讨论了供应链工作组正在定义的三类不同策略：

- **Reactive（反应式）**：查询某个系统是否受到某个已知漏洞的影响
- **Preventive（预防式）**：基于对数据的检查，拦截不合规制品
- **Proactive（主动式）**：通过 scorecard 或其他待定义属性，预防下一次失陷

如果你对软件供应链安全感兴趣（你应该感兴趣！），我强烈推荐看看 Brandon 的主题演讲：

[Keynote: The Next Steps in Software Supply Chain Security – Brandon Lum, Software Engineer, Google](https://www.youtube.com/watch?v=vNYgT4po3-s&list=PLj6h78yzYM2NQ-Zi_k5qVmZyxSmLBzM6V&index=87)

## SLSA 与 GUAC

在当天稍晚的一场分享中，来自 Google 的 Ian Lewis 深入讲解了 Brandon 在主题演讲中提到的部分话题。Ian 介绍了一个新兴的合规标准与工具集——由 OpenSSF 开发的 Supply Chain Levels for Software Artifacts（SLSA），以及用于映射供应链制品之间关系的 GUAC 项目。

Ian 开场时对软件供应链安全的挑战给出了很精彩的描述：

随后 Ian 描述了 SLSA 合规的不同等级，并介绍了 SLSA generator（在 CI 系统中产出 provenance 数据）与 SLSA verifier（可在本地校验 provenance 数据）这类工具。

Ian 展示了当前供应链校验的现状：借助 Kyverno 与 Sigstore policy controller 这类项目，策略可以校验构建期创建的 attestation（已签名的元数据）。

接着 Ian 讨论了 GUAC 这类新兴工具将带来什么——包括支持主动分析，从而做出更丰富的策略决策。

观看该分享：[Spicing up Container Image Security with SLSA & GUAC – Ian Lewis, Google](https://www.youtube.com/watch?v=32IhwdAe0yI&list=PLj6h78yzYM2NQ-Zi_k5qVmZyxSmLBzM6V)

下图把上述链路串起来看：

{{< figure src="/images/posts/cncf/314-notes-from-cloudnativesecuritycon-2023/01-supply-chain.svg" caption="供应链校验的基本结构：构建期用 Grype/Syft 采集元数据、Cosign 签名并生成 attestation，制品与证据一起进 OCI registry，部署时由 Kyverno/OPA 在准入阶段消费这些证据。" >}}

## 会议小结

虽然主题演讲与各场分享的重点很多落在新兴领域，比如基于 eBPF 的安全与可观测性、软件供应链安全，但有意思的是，我与终端用户的多数交流都围绕 Kubernetes Pod 安全、多租户和最佳实践策略这类话题。因此对终端用户而言，重要的是不要被新兴技术带跑、也不要被它吓住，而是从云原生安全与自动化的基础积木开始搭起。

云原生技术引入了新的需要保护与管理的层次。然而云原生技术令人兴奋之处在于，它也提供了以开放、灵活的方式改造并改进安全流程的机会，从而带来更好的终端用户体验、更高的安全性、跨角色的自主性以及敏捷性。

总的来说，CNSCon 现场的能量很棒，云原生社区确实在构建保障我们未来的新方式！

如果你有兴趣进一步了解 Kyverno 以及它如何应对 Kubernetes 安全与自动化，可以看这些链接：

- [Kyverno – Technical overview](https://youtu.be/FMXk8ihnR9c)
- [Kubernetes Security — Pod Security Standards using Kyverno](https://medium.com/@charled.breteche/kubernetes-security-pod-security-standards-using-kyverno-cc5d9042b79a)
- [Software Supply Chain Security on Amazon EKS clusters using Amazon ECR, Kyverno, and Cosign](https://nirmata.com/2022/02/02/software-supply-chain-security-on-amazon-eks-clusters-using-amazon-ecr-kyverno-and-cosign/)

---

## 总结

- **规模数据最有说服力**：700+ 集群、日均 5K+ 镜像，这套组合意味着校验必须自动化，任何人工审批环节都会成为瓶颈。
- **策略必须出现在必经路径上**：只要资源可以运行时动态创建，策略就得挂在 admission 与运行时扫描处，而非工单流程。
- **三类策略（Reactive / Preventive / Proactive）可以直接当设计清单用**：查影响、拦不合规、用 scorecard 类信号提前干预。
- **工具链正在收敛**：从「Grafeas + Kyverno 多 webhook 拼接」到「Sigstore + Kyverno」，方向是减少可校验证据的分散度。
- **选型建议**：先做 Pod 安全、多租户隔离、最佳实践策略这些基础项，再考虑 eBPF、供应链证明等高阶能力。
