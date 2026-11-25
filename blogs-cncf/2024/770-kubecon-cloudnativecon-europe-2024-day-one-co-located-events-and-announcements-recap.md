# KubeCon + CloudNativeCon Europe 2024 第一天：同场活动与公告回顾

> 原文标题：KubeCon + CloudNativeCon Europe 2024 day one: co-located events and announcements recap
> 原文链接：https://www.cncf.io/blog/2024/03/19/kubecon-cloudnativecon-europe-2024-day-one-co-located-events-and-announcements-recap/
> 发布日期：2024-03-19

---

## 核心要点

- 第一天以同场活动（co-located events）为主，覆盖 **Cloud Native AI Day、Platform Engineering Day、AppDeveloperCon、Cloud Native Startup Fest、ArgoCon、OpenTofu Day** 六场。
- Cloud Native AI Day 的共识是：AI 与既有云原生技术、流程、实践的**协同**决定采纳成败；OCI 规范被认为可用于向不同云原生项目分发模型。
- Platform Engineering Day 上，kcp 维护者指出 Kubernetes API 一致性好、适合作为平台 API 层，但 **CRD 是集群作用域的**，规模上去后共享 CRD 会成为问题。
- ArgoCon 给出的案例来自 Intuit：**6000 多名开发者**的 CI/CD 用 Jenkins + Argo 组合，Argo Rollouts 承担渐进式交付与自动化分析回滚。
- CNCF 当天集中发布了 **8 条**消息，包括 Istio ambient 模式 Beta、OpenTelemetry 支持 profiling、Fluent Bit v3。
- 同期公布 4 门新课程，覆盖 Kubeflow、Kyverno、Argo、KEDA。

## 导读

这是一篇会议第一天的现场回顾，篇幅不长，价值在于它把六场同场活动的核心论点压缩成了可扫读的段落，并附上当天 CNCF 集中发布的全部公告链接。它不是技术深潜，而是让你快速判断「哪些场次值得回头补看录像」。从内容看，几条主线很清楚：AI 落地靠与云原生协同而非另起炉灶，平台工程的核心矛盾是 API 层的规模与一致性，CI/CD 的老问题（缺洞察、无法快速失败、无统一控制面）依然靠组合工具解决。读完后你可以据此挑出自己关心的方向，再去查对应场次的详细材料。

---

如果你今年没能到 KubeCon + CloudNativeCon Europe 2024 现场，我们替你整理好了。以下是第一天的亮点，其中包括多场精彩的同场活动。

### Cloud Native AI Day Europe

谈到 AI，与既有云原生技术、流程和实践形成协同，会让所有人的采纳都更成功。这是 Cloud Native AI Day Europe 同场活动上「[Beyond the Clouds: Charting the Course for AI in the Cloud Native World](https://colocatedeventseu2024.sched.com/overview/type/Cloud+Native+AI+Day?iframe=no)」圆桌的结论。这种协同如何落地，TruEra 的 Ricardo Aravena 给了一个例子：像 OCI 这样的规范可以与大型语言模型（LLM）配合，把模型分发到不同的云原生项目里。更宏观地，Aravena 提出了一个大概人人都关心的问题：「我们如何用 AI 技术来改善云原生环境？」

### Platform Engineering Day Europe

kcp 的维护者 Marvin Beckers 在演讲「[Building a Platform Engineering API Layer with kcp](https://colocatedeventseu2024.sched.com/overview/type/Platform+Engineering+Day)」中，概述并示范了为什么要以及如何使用 kcp。Beckers 建议在 API 层使用 Kubernetes，因为 Kubernetes API「非常棒」，一致性极好。但 CRD 是集群作用域的，所有人都共享同一份，规模上去后在某些点上就会成为问题。

kcp 为平台工程师构建面向 API 驱动平台的全局控制面，从而把基础设施与服务提供方同开发者及其他用户连接起来。其中的 workspace 允许你重建组织层级，而以 Kubernetes 风格大规模提供 API 变得极其容易。

此外，一场关于「自建、采购还是采纳平台」的圆桌（[「Platform Rock-Paper-Scissors: Build, Adopt, Buy」](https://sched.co/1YFgB)）列出了一份很有用的待考虑问题清单：

- 先想清楚为什么需要平台，并确保目标是造出一个用起来无痛、组织内尽可能多的人都能用的平台
- 考虑平台工程师在「造平台以服务组织与开发者需求」这件事中的角色
- 列出一份在决定自建还是采购时要问的问题清单，比如运营成本、可扩展性、「平台即产品」的思路，以及*自建意味着长期维护*的影响
- 如果确实要采购，考虑评估标准：成本当然是其一，但还要看有没有路线图、开源平台的长期规划是什么
- 记住平台工程师的责任是：确保你所选择的平台持续符合用途

### AppDeveloperCon Europe

应用现代化是人人都在谈的概念，但它到底意味着什么、组织为什么该考虑它？MongoDB 工程总监 George Hantzaras 在 AppDeveloperCon 的演讲「[Application Modernization From Concept to Kubernetes](https://colocatedeventseu2024.sched.com/overview/type/AppDeveloperCon)」中回答了这个问题。Hantzaras 说 MongoDB 过去一年一直在做应用现代化，在这个过程中越来越清楚的是，团队应当聚焦三个方向：重构（refactor）、改平台（replatform）、迁移（rehost）。这是一个过程，但借助云原生工具会更容易，包括 Dapr（拥抱多种开发语言、框架与基础设施）和 Backstage（简化构建新服务的流程）。内部开发者平台对这条路径同样关键，Hantzaras 推荐了「活跃的」[CNCF 工作组](https://tag-app-delivery.cncf.io/wgs/platforms/)、[Cloud Native Operational Excellence](https://cnoe.io) 项目，以及新的 [BACK Stack](https://www.cncf.io/online-programs/cncf-on-demand-webinar-introducing-the-back-stack/)——一个由 Backstage、ArgoCD、Crossplane 和 Kyverno 组成的可组合内部开发者平台。

### Cloud Native Startup Fest

Kelsey Hightower 与来自 Crane Venture Partners 的 Aneel Lakhani、Vertex 的 Megan Reynolds、Insight Partners 的 Michael Yamnitsky 的风险投资对谈座无虚席。在圆桌「[Venture Capital and Open Source: The Good, The Bad and The Ugly](https://colocatedeventseu2024.sched.com/overview/type/Cloud+Native+StartupFest)」中，几位投资人谈了他们认为哪些公司能「把基金赚回来」，也谈了他们在创始人身上看什么，并分享了对创业成功要素的洞察。

创始人需要是销售，需要懂怎么建公司、怎么招人、怎么扩张。零利率时代已经结束，现在投资人能提供的不只是资金：他们可以为创始人提供导师式指导，以及在何时招人、如何招人、销售、定价等方面的建议。创业公司的很多问题是共通的——投资人有经验去建议和陪跑，而不只是写张支票。

投资人始终在寻找下大注的机会，但他们要的是有足够大的可服务市场、且真正解决真问题的产品。当项目只有原型、用户极少时，他们可以帮忙找到潜在客户并从中获取反馈。

### ArgoCon Europe

Argo 维护者 Caelan Urquhart（Pipekit）与 Bertrand Quenin（Intuit）在「[Scaling Cloud Native CI/CD with Jenkins and the Argo Projects](https://colocatedeventseu2024.sched.com/overview/type/ArgoCon)」中给出了真实案例。

Bertrand 基于 Intuit 的 CI/CD 实践，讲述了他如何解决使用 Jenkins CI/CD 流水线时遇到的问题——那是一个拥有 6000 多名开发者的大规模场景。挑战包括：缺乏洞察、无法「快速失败」、插件更新与权限管理问题、没有统一控制面、不够云原生（资源利用率欠佳）。而在引入 Jenkins 与 Argo 之后，Argo 应用完成了部署同步，Argo Rollouts 则带来渐进式交付、自动化分析与回滚。

Caelan Urquhart 用一条示例流水线的具体演示给出了更多细节，并在 GitHub 上提供了[免费的 Argo CI/CD 流水线示例](https://github.com/pipekit/talk-demos/tree/main/argocon-demos/2023-migrating-cicd-from-jenkins-to-argo)。演讲中他实时拉起了一个 Argo workflow，逐步走完了所有环节。Urquhart 解释了选择 Argo 的理由，从「一个 Pod 一步」开始——同时也可以动态地制备与自动伸缩 Pod、默认获得并行能力、部署与维护轻量、与 Argo CD 无缝集成，并用 YAML 或 Python 定义工作流。

### OpenTofu Europe

一场站满人的分享里，来自 Liquid Reply 的 Rufaida Mugalli 在 [OpenTofu Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/opentofu-day/) 的演讲「Code Smarter, Spend Wiser: Infracost & OpenTofu Unleashed」中展示了两件事有多容易：用 [OpenTofu](https://www.linuxfoundation.org/press/announcing-opentofu) 与 [Infracost](https://www.infracost.io) 来追踪并最终削减云支出，以及更多。利用基础设施即代码可以又快又简单，让团队更聪明地写代码。

> 💡 **译注**：这场分享之所以值得单列，是因为它把「基础设施即代码」和「成本」接上了。OpenTofu 负责把基础设施描述成可复现的声明，Infracost 则把这份声明翻译成钱——在 `plan` 阶段就能看到本次变更多少美元，而不是等到月底账单。这是把成本反馈前移到变更时刻：以前只有财务在事后知道花了多少，现在写 IaC 的人提交 PR 时就能看到。对平台团队来说，这比事后做成本看板有用得多。

### CNCF 最新消息

这一天很忙！

- Istio 宣布 [ambient 模式进入 Beta](https://www.cncf.io/blog/2024/03/19/istio-announces-the-beta-release-of-ambient-mode/)
- OpenTelemetry [现已支持 profiling](https://www.cncf.io/blog/2024/03/19/opentelemetry-announces-support-for-profiling/)
- 新视角看 [AI 如何增强云原生](https://www.cncf.io/blog/2024/03/19/announcing-the-ai-working-groups-new-cloud-native-artificial-intelligence-whitepaper/)——白皮书刚刚发布
- [FluxCD 势头增强](https://www.cncf.io/announcements/2024/03/19/cloud-native-computing-foundations-fluxcd-project-gains-new-corporate-support/)
- 新的 Green Reviews 工作组关注[可持续性与 CNCF](https://www.cncf.io/blog/2024/03/19/green-reviews-working-group-moving-towards-measuring-the-sustainability-footprint-of-cncf-projects/)
- 认识 CNCF Incubating 项目 [Notary](https://www.cncf.io/blog/2024/03/19/join-notary-project-at-kubecon-cloudnativecon-europe-2024/)
- 用 [LitmusChaos](https://www.cncf.io/blog/2024/03/19/chaos-engineering-in-2024-with-litmuschaos/) 拥抱混沌工程
- Fluent Bit [发布了 v3](https://www.cncf.io/blog/2024/03/19/fluent-bit-v3-gives-users-greater-control-of-their-data-and-telemetry-pipelines/)，包含若干新功能与性能增强！

### 别错过我们的新课程

春天来了（好吧，快来了），这意味着新的开始，也许还意味着学点新技能。我们推出了若干新课程，包括：

- [Introduction to AI/ML Toolkits with Kubeflow (LFS147x)](https://training.linuxfoundation.org/training/introduction-to-ai-ml-toolkits-with-kubeflow-lfs147x/)
- [Mastering Kubernetes Security with Kyverno (LFS255)](https://training.linuxfoundation.org/training/mastering-kubernetes-security-with-kyverno-lfs255/)
- [DevOps and Workflow Management with Argo (LFS256)](https://training.linuxfoundation.org/training/devops-and-workflow-management-with-argo-lfs256/)
- [Mastering Kubernetes Event-Driven Autoscaling with KEDA (LFS257)](https://training.linuxfoundation.org/training/mastering-kubernetes-event-driven-autoscaling-with-keda-lfs257/)

---

## 总结

- **第一天的主线是「协同」而非「替换」**：AI Day 讲模型分发复用 OCI，AppDeveloperCon 讲现代化复用 Dapr/Backstage，OpenTofu Day 讲成本反馈复用 IaC——三个场次都在既有的云原生抽象上加一层。
- **平台工程的真正瓶颈在 API 层的规模**：Kubernetes API 的一致性值得复用，但 CRD 的集群作用域共享是硬约束，kcp 的 workspace 正是针对这一点设计的。
- **大组织的 CI/CD 痛点清单很稳定**：缺洞察、无法快速失败、插件与权限管理、无统一控制面、资源利用率低——这五条可以直接当作自查表。
- **投资视角的信息量不在于看什么，而在于帮什么**：零利率时代结束后，VC 提供的从「写支票」扩展到招聘、销售、定价的实战指导。
- **当天的 8 条 CNCF 公告值得逐条扫一遍**：ambient Beta、OTel profiling、Fluent Bit v3 都是会改变技术选型的信息，其余几条与可持续性、FluxCD、Notary、混沌工程相关。
