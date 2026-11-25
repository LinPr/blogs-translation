# KubeVela 带着软件交付控制平面能力进入 CNCF 孵化器

> 原文标题：KubeVela brings software delivery control plane capabilities to CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2023/02/27/kubevela-brings-software-delivery-control-plane-capabilities-to-cncf-incubator/
> 发布日期：2023-02-27

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，KubeVela 正式成为 CNCF 孵化项目。
- KubeVela 是用 Kubernetes 控制面构建的应用交付引擎，交付抽象由 Open Application Model（OAM）提供，能以工作流串起应用组件与云资源。
- 项目脱胎于 `oam-kubernetes-runtime`，由阿里云、微软、Upbound 等 8 个以上组织共同 bootstrap；2020 年 11 月开源，2021 年 4 月发布 v1.0，2021 年 6 月进入 CNCF Sandbox。
- 进入 Sandbox 后发布了 7 个小版本到 v1.7，新增 Vela Workflow、VelaUX、ClusterGateway、VelaD、Vela Prism 五个组件；贡献者从 90+ 增至 290+，GitHub Stars 从 1900+ 翻倍至 4700+，贡献组织从 20+ 增至 70+。
- 生产用户主要有三种用法：当内部 PaaS、当 CI/CD 流水线的一环、或当自建 IDP 的可扩展 DevOps 内核；公开采用者包括阿里巴巴、字节跳动、招商银行。
- 组件层面包含 Vela Core（控制平面）、Vela Workflow（CUE 步骤引擎）、KubeVela CLI、VelaUX、Terraform Controller、Cluster Gateway，以及集成 ArgoCD、FluxCD、Backstage、Dapr、Crossplane 等 50+ 插件的 catalog。

## 导读

这是一篇项目晋级公告，但信息密度不低：CNCF 用「软件交付控制平面」来定位 KubeVela，把它和专做部署的 Argo CD、FluxCD 区分开——后两者解决「把 YAML 同步到集群」，KubeVela 解决「把应用、云资源、工作流当成一个整体来编排」。文中多位维护者的发言反复指向同一个诉求：企业已经有大量 CNCF 项目提供网关、安全、可观测性等原子能力，缺的是一层以应用为中心的统一抽象。读这篇文章可以顺便确认三件事：KubeVela 的组件构成、它和 Crossplane/Backstage 的关系，以及从 Sandbox 到 Incubator 这一年项目长成了什么样。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 KubeVela 成为 CNCF 孵化项目。

[KubeVela](https://kubevela.io/) 是一个用 Kubernetes 控制面构建的应用交付引擎，它让跨混合云与多云环境部署和运维应用变得更简单、更快速、更可靠。KubeVela 可以借助基于工作流的应用交付模型，编排、部署与运维应用组件和云资源。KubeVela 的应用交付抽象由 [Open Application Model](https://oam.dev/)（OAM）提供支持。

KubeVela 项目由 [oam-kubernetes-runtime](https://github.com/crossplane/oam-kubernetes-runtime) 演化而来，并在来自阿里云、微软、Upbound 等 8 个以上不同组织的[引导性贡献](https://github.com/kubevela/community/blob/main/OWNERS.md#bootstrap-contributors)下发展起来。它于 2020 年 11 月作为开源项目公开发布，2021 年 4 月发布 v1.0，2021 年 6 月被接受为 CNCF Sandbox 项目。该项目拥有来自滴滴、京东、极狐 GitLab、SHEIN 等组织、遍布多个大洲的[260 多名贡献者](https://kubevela.devstats.cncf.io/d/22/prs-authors-table?orgId=1)与 committer。

> 💡 **译注**：CNCF 的晋级路径是 Sandbox → Incubating → Graduated。Sandbox 只要求「值得试验」，Incubating 要求项目有稳定的用户采用、明确的治理和可持续的社区，Graduated 才要求生产级成熟度与独立治理。KubeVela 从 Sandbox（2021 年 6 月）走到 Incubating（2023 年 2 月）用了一年半，这段间隔通常用来证明三件事：有真实生产用户在跑、版本节奏稳定、贡献者不集中在单一公司。

> 「KubeVela 开创了一条用统一又可扩展的抽象来跨多云/多集群环境交付应用的道路，」CNCF TOC 赞助人 Lei Zhang 表示。「这项创新解锁了新一代的软件交付体验，填补了现有实践中『最后一公里』的空白——这些实践关注的是『部署』阶段，而不是『编排』。我们很高兴在 CNCF 社区里看到更多以应用为中心的工具/平台，也期待 KubeVela 的采用率在快速成长的应用程序交付生态中再上一个台阶。」

KubeVela 目前已在多家企业投入生产使用，覆盖所有主流公有云与本地部署场景。多数用户把 KubeVela 作为内部「PaaS」、作为 CI/CD 流水线的一部分，或作为构建自有 IDP（内部开发者平台）的可扩展 DevOps 内核。公开的[采用者](https://github.com/kubevela/community/blob/main/ADOPTERS.md)包括：阿里巴巴，把 KubeVela 作为跨混合环境交付与管理应用的核心；字节跳动，用 KubeVela 与 Crossplane 提供更进阶的游戏 PaaS 能力；招商银行，用 KubeVela 构建混合云应用平台，统一从构建、交付到运行的整个流程；以及更多企业。

> 「我们发现，网关、安全、可观测性这些能力，正随着相应开源工具与云服务的出现而逐步标准化，」阿里云 aPaaS 与 Serverless 团队负责人 Fang SITU 表示。「这些能力可以被集成起来，让开发者自助式地配置、自动触发、快速拿到反馈，从而大幅提升应用开发效率。KubeVela 非常适合这类应用交付流程的集成与定制，是 Platform Engineering 的最佳实践。」

> 「KubeVela 让招商银行能够快速建立大规模、统一的 OAM 云原生应用管理平台，降低了金融科技场景下云的复杂度，加速了现代应用的标准化开发与交付，」招商银行高级架构师、KubeVela maintainer Jiahang Xu 表示。「KubeVela 提供了应用模型与可编程 CRD、工作流编排式的应用交付、可观测性与配置能力。KubeVela 与 CNCF 生态一起，为云原生应用赋能。」

**主要组件：**

- [**Vela Core**](https://github.com/kubevela/kubevela) 是 KubeVela 的主要组件，也称为 **KubeVela Control Plane**。它提供 operator 与 webhook，用于渲染、编排和交付 OAM 应用。
- [**Vela Workflow**](https://github.com/kubevela/workflow) 引擎把基于 CUE 的步骤翻译出来并执行。它是一个通用库，既可以作为独立引擎运行，也可以跑在 KubeVela 应用内部。
- **KubeVela CLI** 提供多种命令来帮助你操作应用，例如管理 definition、查看资源、重启工作流、滚动版本。
- [**VelaUX**](https://github.com/kubevela/velaux) 是 KubeVela 的 Web UI。它把业务逻辑整合进基础 API 中，为不熟悉 Kubernetes 的用户提供开箱即用的体验。
- KubeVela 中的 [**Terraform Controller**](https://github.com/kubevela/terraform-controller) 让用户可以通过 Kubernetes 自定义资源来使用 Terraform 管理云资源。
- [**Cluster Gateway**](https://github.com/oam-dev/cluster-gateway) 提供统一的多集群访问接口。
- KubeVela 还有一个不断成长的 [**catalog**](https://github.com/kubevela/catalog)，包含 50 多个社区 add-on 用于集成，包括 ArgoCD、FluxCD、Backstage、OpenKruise、Dapr、Crossplane、Terraform、OpenYurt 等。

这些组件在一条调用链上各占一层：入口只是两种操作方式，真正的交付逻辑由控制平面与 workflow 引擎承担，多云与云资源的能力则通过网关和 Terraform Controller 接入。

{{< figure src="/images/posts/cncf/322-kubevela-brings-software-delivery-control-plane-capabilities-to-cncf-incubator/01-architecture.svg"
    caption="KubeVela 的分层结构：VelaUX 与 CLI 是同一套 application API 的两个入口，Vela Core 负责 OAM 应用的渲染与编排，Vela Workflow 执行 CUE 步骤，Cluster Gateway 与 Terraform Controller 把多集群和云资源纳入同一条交付链路。" >}}

**显著里程碑：**

- 超过 4.7k GitHub Stars
- 超过 3.5k pull requests
- 超过 1.6k issues
- 超过 290 名贡献者
- 超过 150 个 Release

自加入 CNCF Sandbox 以来，KubeVela 发布了 7 个小版本到 v1.7，新增了五个组件，包括独立工作流、VelaUX、ClusterGateway、VelaD 与 Vela Prism。贡献者数量从 90+ 增长到 290+，是原来的三倍；GitHub stars 从 1900+ 翻倍到 4700+；贡献组织从 20+ 增长到 70+，同样是三倍。

> 「KubeVela 用现代化的开源软件交付控制平面，改善了开发者面对复杂多云环境时的体验，」CNCF CTO Chris Aniszczyk 表示。「我们期待支持社区继续成长与成熟，最终走向 graduated 项目。」

展望未来，社区计划改进用户通过交付工作流来供应和消费云资源的体验，增强混合/多集群场景下整个 CI/CD 交付流程的安全性，支持 KubeVela Dynamic API 以便用户轻松集成第三方 API，等等。更多信息请访问[路线图](https://kubevela.io/docs/roadmap/)。

这就是 KubeVela 背后的故事。

> 「我们对用户与贡献者的信任和支持深感谦卑与感激，」阿里云 Staff Engineer、KubeVela maintainer Jianbo Sun 表示。「KubeVela 高度可扩展的设计非常契合社区多样化的用户场景，为生态带来了一个强大的应用交付引擎。感谢 CNCF 的支持与认可，我相信进入孵化阶段是这个项目的重要里程碑。KubeVela 的 maintainer 们期待与 CNCF 合作，实现让跨当今混合环境部署与运维应用更简单、更快速、更可靠的目标。」

> 「多亏了 KubeVela，我们在 Kubernetes 中部署和管理应用的方式变得更加平易近人，」Napptive CTO、KubeVela maintainer Daniel Higuero 表示。「把 Application 与 Workflow 作为顶层实体，极大简化了 Kubernetes 之上的常见流程。这种方法的强处在于：它既能简化基础用例，又能通过多租户与多集群支持支撑复杂用例。这一点又与一套天然可扩展的系统相结合——它支持社区 add-on，可以与其他工具集成，并添加自定义 definition 来把体验调整成适合你的场景。」

> 「CNCF 社区孵化了大量云原生运维与原子化的管理能力，」阿里云技术专家、KubeVela maintainer QingGuo Zeng 表示。「我们希望通过统一、以应用为中心的概念来整合各种能力，帮助越来越多的平台开发者在企业中轻松实现标准化应用。KubeVela 正成长为企业在实践 Platform Engineering 时的有力帮手。」

> 「KubeVela 旨在把丰富的云原生基础设施带来的便利与先进能力提供给各行各业，」阿里云高级工程师、KubeVela maintainer Da Yin 表示。「为满足现代应用交付需求，KubeVela 一直在探索可扩展、灵活的架构，并不断加入开创性想法，包括多集群交付、可编程工作流与自动化可观测性。KubeVela 也持续关注控制面的安全与稳定，这为社区采用者建立了生产信心。我们期望 KubeVela 的开放性能让它成为云原生时代的前沿探索者。」

作为 CNCF 托管的项目，KubeVela 归属于一个与其技术利益一致的中立基金会，并隶属于更大的 Linux Foundation；后者提供治理、市场支持与社区推广。该项目与其他 35 个[孵化技术](https://www.cncf.io/projects/)并列，包括 Backstage、Cilium、Istio、Knative、OpenTelemetry 等。关于各级别成熟度要求的更多信息，请访问 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

---

## 总结

- **定位差异是这次晋级的核心叙事。** CNCF 与维护者反复强调的不是「部署」而是「编排」：Argo CD、FluxCD 负责把声明同步到集群，KubeVela 负责把应用组件、云资源与工作流串成一条可编程的交付链路。OAM 是这个抽象的载体，也是它区别于纯 GitOps 工具的地方。
- **数字说明了从 Sandbox 到 Incubator 这一年半的成长：** 7 个小版本、5 个新组件、贡献者 90+ → 290+、Stars 1900+ → 4700+、贡献组织 20+ → 70+。对 TOC 投票而言，贡献者与采用者的组织多样性比绝对星数更有说服力。
- **三种典型用法对应三类团队。** 内部 PaaS 面向平台团队，CI/CD 环节面向交付流水线，DevOps 内核面向自建 IDP 的团队。选择哪一种，取决于你把「应用模型」和「工作流」放在平台内还是平台外。
- **组件清单值得当成一张架构图来读：** Vela Core 是控制平面，Vela Workflow 是可独立运行的执行引擎，VelaUX 与 CLI 是两个入口，Terraform Controller 把云资源纳入同一套声明式模型，Cluster Gateway 负责多集群访问，catalog 里的 50+ add-on 则是与 ArgoCD、FluxCD、Backstage、Dapr、Crossplane 等生态的接缝。
- **晋级不等于毕业。** 官方路线图指向的方向仍是云资源供应体验、混合/多集群下的 CI/CD 安全、以及 Dynamic API 集成——这些都是「平台工程」场景里最难也最容易被跳过的部分。
