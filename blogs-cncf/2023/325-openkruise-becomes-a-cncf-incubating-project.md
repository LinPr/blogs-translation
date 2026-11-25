# OpenKruise 成为 CNCF 孵化项目

> 原文标题：OpenKruise becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2023/03/02/openkruise-becomes-a-cncf-incubating-project/
> 发布日期：2023-03-02

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，**OpenKruise 成为 CNCF 孵化项目**，成为当时 CNCF 第 37 个孵化技术（原文表述为「加入另外 36 个孵化技术之列」）。
- OpenKruise 是 Kubernetes 的扩展组件套件，功能主要基于 **CRD** 实现，**不依赖任何其他组件**即可运行在纯 Kubernetes 集群上。
- 能力分五个方向：高级工作负载、sidecar 容器管理、多域管理、增强运维、应用可用性保护。
- 主要组件三个：`kruise-manager`（控制面，跑 controller 与 webhook）、`kruise-daemon`（每节点，负责镜像预下载与容器重启）、`kruise-rollout`（解耦的渐进式发布组件）。
- 项目里程碑：3.5K+ GitHub Stars、700+ PR、400+ issue、118 位贡献者、26 个 release；用户包括阿里巴巴、百度、LinkedIn、Lyft、Shopee、携程等。
- 路线图包括 `PodMarker` 新 CRD、解耦的 liveness probe、Job 主容器退出后终止 sidecar、容器退出优先级。

## 导读

这是一则项目晋级公告，但它顺带把 OpenKruise 是什么、凭什么晋级讲清楚了。读法可以很简单：先看「能力五件套」判断它与你手上的工作负载痛点是否重叠，再看组件分工理解它如何在不改动 Kubernetes 核心的前提下扩展语义，最后看里程碑与路线图判断这个项目是否活跃。文中三段引言分别来自用户（携程）、TOC sponsor 与 CNCF CTO，代表了「采用者—治理方—基金会」三种视角，值得对照着看。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 OpenKruise 成为 CNCF 孵化项目。

[OpenKruise](https://openkruise.io/) 是一个面向 Kubernetes 的扩展组件套件，专注于部署、升级、运维、可用性保护这类应用自动化场景。OpenKruise 提供的大部分功能主要基于 CRD 扩展构建，可以在没有任何其他依赖的纯 Kubernetes 集群中工作。项目提供以下能力：

- **高级工作负载**：既支持与 Kubernetes 上游 Workloads 类似的基础能力，也提供原地升级（in-place update）、可配置的扩缩容/升级策略、并行操作等更高级的能力。
- **Sidecar 容器管理**：可以定义、注入乃至升级 sidecar 容器，而不影响应用容器。
- **多域管理**：让工作负载支持多域与弹性部署，用户可以定义应用应当如何分布到不同类型的节点上。
- **增强运维**：例如原地重启容器、在指定节点上预下载镜像、控制 Pod 内多个容器的启动优先级、跨多个 namespace 分发资源。
- **应用可用性保护**：在级联删除时避免 Kubernetes 资源被意外删除，在自愿中断（voluntary disruption）场景下避免应用中断或 SLA 降级。

> 💡 **译注**：为什么「基于 CRD、无额外依赖」在公告里被单独强调？因为这类能力在上游 Kubernetes 里往往需要改动 kubelet、kube-apiserver 或调度器的行为，一旦改就得维护 fork，还要跟着每个 Kubernetes 版本重新打补丁。用 CRD + webhook 实现，意味着升级 OpenKruise 与升级 Kubernetes 解耦，也不会把用户锁在某个发行版上——这是它能被大量公司直接装进生产集群的前提。

OpenKruise 在整个 Kubernetes 生态中被广泛使用，采用方包括阿里巴巴集团、百度、Bringg、LinkedIn、Lyft、Shopee、Oppo、Spectro Cloud，以及[更多组织](https://github.com/openkruise/kruise/issues/289)。像 LilithGames 这样的游戏公司使用 OpenKruise 的 `Advanced StatefulSet` 工作负载来管理和升级有状态服务 GameServer。

> 「OpenKruise 提供的 CloneSet 和 Advanced StatefulSet 在携程被大量使用。」携程高级软件工程师 ShiYan 表示，公司 PaaS 借助 OpenKruise 的原地升级和灰度发布能力，让应用在大规模场景下更健壮、更高效、更安全。

> 「OpenKruise 为云原生实践者开辟了一条路径，让他们能够在不做妥协的情况下大规模迁移或运维关键工作负载与 sidecar。」CNCF TOC 中负责 OpenKruise 的 sponsor Lei Zhang 表示。「这让许多关键任务场景得以拥抱 Kubernetes，形成新的趋势，例如大规模 AI/ML 基础设施、电信基础设施，以及全球规模的电商与社交媒体平台。我们很高兴欢迎更多经过实战检验的生态项目进入 CNCF，也期待看到 OpenKruise 帮助云原生的采用率提升到新水平。」

**主要组件：**

- **Manager**：`kruise-manager` 是控制面组件，运行 controllers 与 webhooks，提供高级工作负载、sidecar 容器管理等应用自动化能力。
- **Daemon**：`kruise-daemon` 运行在每个节点上，负责镜像预下载、容器重启等工作。
- **Rollout**：`kruise-rollout` 是一个解耦的组件，为 Deployment、CloneSet 等一系列 Kubernetes 工作负载提供金丝雀发布、流量路由、渐进式交付等高级发布能力。

三个组件的分工可以这样理解：

{{< figure src="/images/posts/cncf/325-openkruise-becomes-a-cncf-incubating-project/01-components.svg"
    caption="OpenKruise 的组件分工：kruise-manager 通过 CRD 与 webhook 维护期望状态，kruise-daemon 在各节点执行镜像与容器层面的动作，kruise-rollout 独立控制发布节奏。" >}}

**重要里程碑：**

- 3.5K+ GitHub Stars
- 700+ pull requests
- 400+ issues
- 118 位贡献者
- 26 个 Release

> 「OpenKruise 通过创新的 CRD 扩展，帮助拥有大规模工作负载的组织采用并自动化 Kubernetes 与云原生部署，为 AI/ML 等领域打开了新的用例大门。」CNCF CTO Chris Aniszczyk 表示。「我们很高兴在 OpenKruise 社区走向毕业的过程中继续培育它。」

OpenKruise 已经规划了一份完整的[路线图](https://github.com/openkruise/kruise/projects/2)，正在积极添加新特性与功能。社区计划增加：

- 一个名为 `PodMarker` 的新 CRD，用于按序号、标签、节点、探针等条件标记 pod。
- 解耦的 liveness probe，支持在探测失败时以受限的速率重启容器。
- 对 Job 类应用，在主容器退出后终止 sidecar 容器。
- 通用的容器退出优先级能力，确保一个 Pod 内的多个容器能按特定顺序退出。

作为 CNCF 托管项目，OpenKruise 属于一个中立基金会，其技术利益与该基金会以及更大的 Linux Foundation 保持一致；基金会提供治理、市场支持与社区推广。该项目加入了另外 36 个[孵化技术](https://www.cncf.io/projects/)之列，包括 Backstage、Cilium、Istio、Knative、OpenTelemetry 等。关于各成熟度级别的要求，请访问 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

---

## 总结

- **晋级含义**：孵化级别意味着项目已通过 TOC 对「被采用的广度、社区健康度、治理完备性」的审查，但不等于毕业——毕业还需要独立的第三方安全审计与更严格的 adopters 门槛。
- **技术定位**：OpenKruise 不与上游 Kubernetes 竞争，而是用 CRD 补上游刻意没做的场景（原地升级、sidecar 生命周期、可用性保护）。判断标准很简单：如果你的痛点需要改 kubelet 才能解决，那它大概率在 OpenKruise 的射程内。
- **原地升级是核心差异点**：对有状态服务、GameServer 这类「重建 Pod 代价高」的负载，原地升级避免了重新调度、重新拉镜像与重新挂载存储的链路，这也是携程等大规模用户最先落地的功能。
- **选型提醒**：能力多也意味着 CRD 数量多、webhook 在关键路径上，升级前应评估 webhook 故障时的准入行为，并关注与集群里其他 CRD 生态（如 Argo、Flux、各类 operator）的兼容性。
- **一句话**：这是一次「成熟度背书式」的晋级，OpenKruise 的定位仍然是 Kubernetes 之上的应用自动化扩展层，而非替代品。
