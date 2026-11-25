# 用云原生技术建设 5G 的未来：来自 Swisscom 的 Joel 与 Ashan 的洞见

> 原文标题：Building the future of 5G with cloud native tech: insights from Joel and Ashan from Swisscom
> 原文链接：https://www.cncf.io/blog/2024/07/02/building-the-future-of-5g-with-cloud-native-tech-insights-from-joel-and-ashan-from-swisscom/
> 发布日期：2024-07-02
> 原文作者：Anjali Udasi、Shubham Srivastava（Zenduty）

---

## 核心要点

- Swisscom 的 5G Core 自动化走的是「绿地」路线：不改造遗留系统，而是用 CNCF 工具与 Kubernetes operator 从零构建新工具链。
- 迁移的真正难点不在流程而在心智：电信业长期依赖厂商提供的「黑盒」软件，转向「白盒」意味着组织文化与变更管理方式都要重写。
- 用 operator 做自动化会带来一个新的治理问题：变更由控制器持续调和产生，人不再精确控制「何时变更」，变更管理流程必须随之调整。
- 工具选型上 Swisscom 优先成熟度与社区支持，而非新奇度；技术上用 Flux、external-secrets、cert-manager，可观测性用 Prometheus + Loki + Thanos。
- 最大的未解痛点是厂商应用仍被当作「家电」对待：配置走 NETCONF 等电信标准接口，落在 Kubernetes 之外，导致蓝绿部署这类实践无法实施。
- SRE 实践需要本地化：并非所有 Google 定义的 SRE 做法都适用于电信，Swisscom 改为先定义「服务」（如移动数据），再逐服务设定 SLA/SLO。

## 导读

这是一篇访谈，被访者是 Swisscom 的两位工程师：负责用云原生技术构建下一代移动网络的 DevOps 工程师兼系统架构师 Joel Studler，以及负责移动业务云原生编排框架的产品负责人 Ashan Senevirathne。访谈从他们的日常工作切入，逐步深入到电信业现代化最真实的阻力——不是工具不够好，而是黑盒厂商软件、NETCONF 配置接口和「永久系统」的运维心智彼此咬合，让 Kubernetes 那一套声明式实践只能落地一半。文章保留了大量第一手细节：他们用了哪些 CNCF 项目、怎么筛选开源工具、可观测性栈长什么样、SRE 在电信场景里要怎么改写。对正在做传统行业云原生改造的读者，这些细节比结论更有用。

---

[Joel Studler](https://www.linkedin.com/in/joelstudler/) 和 [Ashan Senevirathne](https://www.linkedin.com/in/ashan-senevirathne/) 在巴黎举行的 KubeCon + CloudNativeCon Europe 上登台，分享了题为「[From GitOps to Kubernetes Resource Model](https://www.youtube.com/watch?v=crmTnB6Zwt8)」的演讲，介绍 Swisscom 在 5G Core 上的自动化之旅，也折射出这家公司从 telco 向 TechCo 的演进。

他们的分享确实引人入胜，激起了我们进一步了解他们在 [Swisscom](https://www.linkedin.com/company/swisscom/) 的经历与旅程的兴趣。

目前在 [Zenduty](https://www.zenduty.com/) 负责开发者关系的 [Shubham Srivastava](https://www.linkedin.com/in/shubham67/)，有幸与这两位聊了一场：Joel 是一位 DevOps 工程师兼系统架构师，专注于用云原生技术构建下一代移动网络；Ashan 则是一位产品负责人，负责移动业务部门云原生编排框架的设计、实现与交付。

在这篇以 Joel 与 Ashan 为主角的博客里，我们层层剥开电信业的外壳，聊现代化的挣扎，也聊这些人真正用上的前沿工具。这是一场你不该错过的对话！

**Shubham**：很高兴和二位交流。我们很想了解你们典型的一天是什么样的。你们在电信领域负责 DevOps 与可靠性，错误预算很紧、几乎不容有失。幕后的真实情况是怎样的？

**Ashan**：对我们来说，主要精力放在为即将到来的 5G Core 技术建设工具能力上，而我们发现这些能力同样适用于业务的其它领域。我们非常强调社区驱动的举措。虽然主要关注点在 Kubernetes 环境，但我们也在处理从基于遗留系统的变更管理向云原生方式过渡的问题，而这需要组织心智的转变。

**Joel**：我的角色涉及处理与产品之间的技术接口，并在架构和工程上与 Ashan 紧密协作。日常工作主要是构建可靠的工具与自动化，且以 [Kubernetes](https://kubernetes.io/) operator 为主。我们优先设计可持续、高效的方案，同时优化现有工作负载。测试和部署通常发生在生产集群或预生产集群上。

继续阅读

- 理解[5G 网络中的可观测性](https://www.cncf.io/online-programs/cncf-on-demand-webinar-observability-in-5g-networks/)（网络研讨会）
- 让 5G 部署[像 GitOps 一样简单](https://www.cncf.io/blog/2023/06/08/5g-deployment-as-simple-as-gitops-thanks-to-fluxcd/)
- 结合 5G [探索 Kubernetes 生态](https://www.cncf.io/blog/2021/07/20/kubeedgemec-combining-the-kubernetes-ecosystem-with-5g/)
- 立即注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

**Shubham**：Ashan，你提到这项工作有一半不是迁移流程，而是迁移人的心智。由此出发，在一个通常被认为非常古板、遗留流程众多的电信行业里，维护和更新可靠性与工具最难的部分是什么？

**Ashan**：电信行业最大的障碍是适应一种更开放、更灵活的网络管理方式。传统上，电信依赖厂商提供的「黑盒」软件，这使可靠地维护和更新工具变得困难。

而现在我们这样应对：

- **绿地（Greenfield）思路：** 从零构建新的 5G Core 工具，而不是依赖遗留系统。
- **采纳 CNCF：** 利用 Cloud Native Computing Foundation（CNCF）的工具与理念来做自动化与容器化。
- **转变心智：** 从「黑盒」转向「白盒」，让软件开放、可修改，从而获得更好的控制力与可靠性。

**Joel**：

另外，我们战略性地决定采用 Kubernetes operator 和 Kubernetes 的自动化理念，这对变更管理等诸多议题都有很大影响。

举例来说：你如何实施一次变更？你如何用 Kubernetes 资源来做规划？你并不控制变更何时发生。operator 只是时不时把它滚动出去，你控制不了。

这是一个动态系统，引出了一系列我们近期会大量讨论的问题。这种转变不仅影响技术，也要求在组织内部进行文化变革。公司正通过培训与演示来推广这种新的工作方式。

**Shubham**：作为一家规模如此之大、每天用关键业务服务支撑数百万用户的组织，你们如何完成向 Kubernetes 的过渡？具体来说，你们如何支撑 Kubernetes 以及增强其能力的其它开源工具？你们如何评估来自 CNCF 生态或其它渠道的开源工具与新技术，以确保它们足够稳定、适合贵组织？

**Ashan**：从 Kubernetes 的角度看，我们的基础设施使用厂商提供的发行版。部署方面，我们用 [Flux](https://fluxcd.io/)，以及 external-secrets operator、cert-manager，还有生态里其它若干成熟工具。

对于任何电信特有的需求，我们通常自行开发方案，并在内部获得有力支持把这些项目开源。这让我们既能回馈社区，也鼓励其它运营商贡献，把电信特有的用例整合进 Kubernetes 生态。

选择工具时，我们优先考虑成熟度、社区与其它行业参与者的支持，而不是新奇度。这确保我们选到可靠、支持充分的工具，而不是简单地追最新潮流。

**Shubham**：Joel，最近有没有什么工具让你眼前一亮，很想上手试、并且一直在密切关注的？

**Joel**：在开发流程上，我对 [Microcks](https://microcks.io/) 很感兴趣。它是一个 mock 框架，创新点在于既能在 IDE 里用，也能在 Kubernetes 集群里用，可用性很好。

我们也在探索测试类工具，比如用于[混沌工程](https://www.zenduty.com/blog/chaos-engineering/)的 [Litmus](https://litmuschaos.io/)，以及作为测试封装层的 [Testkube](https://testkube.io/)。

举例来说，我们正在采用 cert-manager，但在一个跑着黑盒应用的移动核心网本地（on-prem）环境里，这很有挑战性。我们正在推动厂商确保与 cert-manager 的兼容性，尽管他们倾向于 fork 一份并自己维护。

**Ashan**：另外，我们在关注一个由 Linux Foundation 推动的项目 [Nephio](https://nephio.org/)。它专为以云原生方式部署和管理 5G Core 而设计。虽然我们不直接使用 Nephio 的工具，但会借用它的框架与思路。例如，我们正在为该项目的 [SDC（Schema Driven Configuration）](https://docs.sdcio.dev/)工具做贡献并使用它。

> 💡 **译注**：为什么 Swisscom 不用 Nephio 却仍要跟进？因为 Nephio 真正提供的是一套「把电信网络功能当 Kubernetes 资源来声明」的建模方法：用 KPT 包、配置 CRD 和 GitOps 流水线去描述网络功能的部署意图。这类框架的价值不在工具本身，而在于它把电信标准里的配置模型翻译成了 Kubernetes resource model——这正是下文中他们最痛的那块缺口。所以「借用思路 + 贡献单个组件（SDC）」是一种低风险的对齐方式：不必全盘押注，却能参与定义未来的接口。

**Shubham**：目前有没有什么问题，是你们在等某个工具出现来解决的？比如一个很难的问题，你们不想自己造轮子，而是希望别人来解决？

**Ashan**：我们看到的问题，或者说我们面临的技术挑战是：这些电信应用被当作「家电」（appliance）来对待。在生命周期、部署和配置阶段，我们需要以云原生方式做部署。

但到了家电层面或配置环节，一切又按电信的方式来做。电信标准定义了一套专有接口，你必须在 Kubernetes 层之外完成这些配置、应用或网络服务的定义。为了实现这一点，你得在这些之上做各种绕行方案：实现自定义 operator，或者想办法把 Kubernetes 层之外完成的事情更多地拉进 Kubernetes 层内。

如果允许提一个诉求，那就是希望这些配置能以 Kubernetes 原生方式完成，也就是摆脱这些基于 [NETCONF](https://en.wikipedia.org/wiki/NETCONF) 的文件，转向 Kubernetes resource model。这一转变会带来显著收益，尤其是考虑到我们目前为了把配置做成 Kubernetes 原生而投入的时间与精力。

**Joel**：我们当下最大的痛点是无法把应用当作真正的云原生公民来对待。我们从厂商那里拿到的应用仍然像传统硬件一样，需要手工配置，就像把服务器装进机柜、或者搭一台裸金属设备那样。

心智仍然绑在「永久系统」的观念上，比如一个 [Helm](https://helm.sh/) release，变更是直接在运行中的系统上做的。这种方式让我们无法实施蓝绿部署之类的实践，甚至一次简单的重新部署都会因为大量手工步骤而变成巨大的工作量。

我们相信，引入一个云原生的配置接口会简化生命周期管理、升级和配置。

下图把这个断层画了出来：

{{< figure src="/images/posts/cncf/861-building-the-future-of-5g-with-cloud-native-tech-insights-from-joel-and-ashan-from-swisscom/01-config-gap.svg"
    caption="5G Core 的配置断层：工作负载的部署、交付与可观测已经云原生，而家电级配置仍走 NETCONF 等电信接口，落在 Kubernetes 层之外。" >}}

**Shubham**：在你们的旅程中，尤其随着规模上升，可观测性一定至关重要。你们的可观测性框架长什么样？大部分时间你们在关注哪些指标？我们很想了解更多 Swisscom 在[监控与可观测性](https://www.zenduty.com/blog/observability-vs-monitoring/)上的做法。

**Joel**：目前我们使用一套标准的可观测性栈：集群内用 [Prometheus](https://prometheus.io/)，日志用 [Loki](https://grafana.com/oss/loki/)。集中化部署我们用 [Thanos](https://thanos.io/)。此外，我们还使用一套内部的 Observability-as-a-Service 栈，Swisscom 的任何团队都能用，它建立在标准的 Prometheus-Grafana 栈之上，并与我们的事件管理工具链集成得很好。

我们只关注一个最小但相关的指标子集，以确保服务健康。5G Core 和应用由于黑盒特性而更复杂，所以我们会与厂商紧密合作来确定正确的指标。

**Ashan**：我们用基于 HTTP 的请求来监控黄金信号和关键绩效指标（KPI），例如用户附着数、时延和 DNS 相关指标。以 5G Core 为例，我们会关注有多少用户处于附着状态、时延是多少，或者一些 DNS 指标。

有些指标是标准化的，另一些则更偏电信特有，需要与厂商协作。

**Shubham**：你之前提到，你们投入了大量精力在组织内推动站点可靠性（SRE）运动。SRE 的要求可能非常高，这一点我们都熟悉。你们组织里的情况是怎样的？你们如何管理工作与生活的平衡，尤其是在一个不容出错的电信环境里？

**Ashan**：我可以代表 Swisscom 的移动业务部门来讲。我们也有规模可观的 IT 侧业务，但这里的重点在移动领域。

在践行 SRE 的过程中，我们学到：并非所有 Google 定义的站点可靠性工程实践都直接适用于电信领域。于是我们转向服务可靠性，定义为移动业务部门所提供的具体服务。

举例来说，5G 是基础设施，但服务是移动数据——比如用户刷 YouTube。我们先定义这些服务，识别其底层资源，并为每个服务确立 [SLA 和 SLO](https://www.zenduty.com/blog/understanding-sla-slo-and-sli/)。在此基础上，我们在发布工程、可观测性、可靠性和安全性方面落实最佳实践。

在 4G 时代，特别是基于虚拟机的 Evolved Packet Core 时期，我们已在上述原则上投入很多。随着向 5G Core 过渡，我们会沿用同样的原则，但以云原生方式实现，从而简化流程。SRE 与云原生转型的这种融合，是我们在 5G 领域做法的关键。

**Joel**：Swisscom 做法的另一个独特之处，是鼓励工程师之间的文化转变。我们强调，工程或运维中的每一个决策都会对可靠性产生影响。鼓励个人责任感与运维上的持续改进至关重要。此外，管理层支持并鼓励这种心智也至关重要。这种文化转变对我们组织的影响最为显著。

我们已经开始为服务定义 SLO 并维护错误预算，但有选择地应用，而不是细化到每个资源层级。在转向 Kubernetes operator 之后，许多 SRE 概念（例如 reconcile 调和）已经由 Kubernetes 层自动化了。这种自动化让我们走上了正轨，我们也期待它给组织带来的收益。

以上就是我们与 Joel 和 Ashan 的对话！聊可观测性、聊 SRE 的高要求、聊这些可靠性英雄用来打造服务数百万用户的产品的新颖工具，总是很有启发。

如果你对可靠性以及从故障中恢复的复杂过程着迷，欢迎收听我们的播客 [Incidentally Reliable](https://www.zenduty.com/podcast/)，来自 Docker、Amazon、Walmart 等业界领先组织的资深人士会在其中分享他们在云原生世界里的经验、挑战与成功故事。

---

## 总结

- **迁移心智比迁移流程更难**：电信业的黑盒采购模式塑造了变更管理与运维习惯，Swisscom 用绿地建设、CNCF 采纳、白盒化三条并行手段破解，并靠培训与演示推动文化转变。
- **operator 会改变治理模型**：一旦变更由控制器持续调和产生，「变更何时发生」就不再由人精确控制，变更管理流程必须重新设计，这不是纯技术问题。
- **选型标准是成熟度而非新奇度**：Flux、external-secrets、cert-manager 这类有社区与厂商背书的项目优先，电信特有需求则自研并开源回馈。
- **可观测性走标准栈 + 最小指标集**：Prometheus + Loki + Thanos 做集中查询，5G Core 因黑盒特性需要与厂商共同确定指标，业务侧用 HTTP 探针盯黄金信号与 KPI。
- **最大的缺口在配置接口**：厂商应用仍以 NETCONF 等电信标准接口配置、落在 Kubernetes 之外，导致无法做蓝绿部署，把配置搬进 Kubernetes resource model 是他们最想要的改变。
- **SRE 要本地化**：从「服务」定义出发（如移动数据），再逐服务设定 SLA/SLO 与错误预算，而不是照搬 Google 的全套做法到每个资源层级。
