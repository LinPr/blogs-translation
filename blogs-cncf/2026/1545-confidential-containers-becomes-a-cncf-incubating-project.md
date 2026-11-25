# Confidential Containers 成为 CNCF 孵化项目

> 原文标题：Confidential Containers becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2026/07/22/confidential-containers-becomes-a-cncf-incubating-project/
> 发布日期：2026-07-22

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，接受 Confidential Containers 成为 CNCF 孵化项目。
- 它补的是加密三态里缺的那一态：静态数据、传输中数据常被加密，**使用中（in use）**的内存数据此前没有保护；该项目用硬件 TEE 在计算过程中加密数据，使基础设施运营方也无法读取正在处理的明文。
- 项目 2021 年由 Red Hat、Intel、IBM 等联合发起，通过 Kata Containers runtime 把机密计算接入 Kubernetes，让用户用熟悉的 Kubernetes 工作流部署机密负载。
- 生态规模：核心组织仓库合计 1,000+ GitHub stars、26 个仓库组累计 1,200+ 已合并 PR、1,500+ 追踪 issue、150+ 活跃贡献者、15+ 个工程生命周期版本；支持方包括 Microsoft Azure、Intel、AMD、IBM、NVIDIA、Alibaba 与 Red Hat。
- 四大组件为 Pods、Trustee（证明服务）、Helm Charts & Controllers、以及 Hardware Abstraction Layer（已覆盖 Intel TDX 与 AMD SEV-SNP）；路线图短期 2–6 个月聚焦端到端稳定可部署，中长期 6–18 个月转向用例驱动。

## 导读

这则公告的价值不只是"又一个项目晋级"，而是把机密计算在云原生里的位置说清楚了：它保护的是内存中正在被处理的数据，而这一点恰恰是传统安全方案留白的地方。文章交代了项目的技术底座（TEE + Kata Containers）、成熟度证据（PR、贡献者、版本数）、四个核心组件，以及分短中长期的路线图。读者能从中判断两件事：机密计算是否已到可以用生产工作流落地的程度，以及它和常规 Pod 安全机制的边界在哪里。

---

[CNCF 技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）已投票通过，接受 [Confidential Containers](https://confidentialcontainers.org/) 成为 CNCF 孵化项目。

## 关于 Confidential Containers

Confidential Containers 解决的是云原生环境中保护"使用中数据"的需求。静态数据和传输中的数据通常都会被加密，但数据在内存中被处理时往往处于无保护状态。Confidential Containers 借助基于硬件的可信执行环境（TEE, Trusted Execution Environment）在计算过程中加密数据，使组织能够在第三方基础设施上运行敏感负载，并确信基础设施运营方无法访问正在处理的数据。大多数安全方案聚焦于静态数据或传输中数据，而这个项目聚焦于保护使用中的数据。

该项目最初是 2021 年的一项开源协作，由 Red Hat、Intel、IBM 以及其他行业伙伴联合推进，目标是把机密计算带给云原生应用。通过 [Kata Containers](https://katacontainers.io/) runtime 把硬件安全特性集成进 [Kubernetes](https://kubernetes.io/) 生态，Confidential Containers 让组织能够在公有云或私有基础设施上以更高的保证级别运行敏感负载。这些进展让开发者可以用熟悉的 Kubernetes 工作流部署机密负载，降低采用 TEE 的复杂度。

> 💡 **译注**：为什么 TEE 这条路而不是纯软件加密？纯软件方案里，解密必须发生在内存中，而运营方拥有对内存的物理与 root 访问能力——密钥和明文都可能被 dump。TEE 把内存划出一块连 hypervisor 与宿主 OS 都无法读取的隔离区，解密密钥只在其中可用，因此"运营方不可信"这个假设才成立。代价是必须绑硬件（Intel TDX、AMD SEV-SNP 等），跨云一致性由下面的 Hardware Abstraction Layer 负责抹平。

## Confidential Containers 的关键里程碑与生态发展

自加入 [CNCF Sandbox](https://www.cncf.io/sandbox-projects/) 以来，Confidential Containers 在多家大型技术组织与云服务商的支持下取得了显著增长，包括 Microsoft Azure、Intel、AMD、IBM、NVIDIA、Alibaba 与 Red Hat。

项目生态目前呈现出很强的参与度：核心组织仓库合计超过 1,000 个 GitHub stars，26 个仓库组累计超过 1,200 个已合并 pull request，历史与活跃追踪 issue 超过 1,500 个。这些活动的背后是 150 多名活跃贡献者组成的社区，来自硬件厂商、超大规模云提供商与安全研究机构，并已累计发布 15 个以上的工程生命周期版本。

Confidential Containers 通过与 Kubernetes 的无缝集成持续走向成熟，并可通过 [Kyverno](https://kyverno.io/) 这类工具接入基础设施自动化。它也在被集成进 [KServe](https://kserve.github.io/website/) 以支持机密 AI 用例。

> "Confidential Containers 社区成功地把基于 TEE 的安全能力从一个细分研究方向，转变为敏感 Kubernetes 负载的健壮、可生产落地的基础。加入 CNCF 之后，我们获得了制定隐私保护基础设施行业标准所需的中立、开放治理。" —— **Ariel Adam**，Confidential Containers 维护者

> "我们的社区有效地把异构硬件级隔离的复杂度抽象成了标准、易用的 Kubernetes 模式，确保安全性与整个技术栈同步扩展。Confidential Containers 进入孵化阶段，让我们能够把「使用中数据」的保护与更广泛的云原生生态对齐，这与我们此前标准化关键基础设施的方式一致。我们现在交付的是在生产规模上部署机密 AI 推理等用例所需的、原生的安全能力。" —— **Mikko Ylinen**，Confidential Containers 维护者

> "Confidential Containers 已展现出明确的成熟度：它把基于 TEE 的隔离集成进了标准 Kubernetes 工作流，因此有资格成为孵化项目。这次晋级验证了社区在标准化「使用中数据」保护上的努力，确保安全是内建在基础设施里的，而不是事后补上的。" —— **Faseela K**，TOC Sponsor

> "达到孵化阶段是项目扎实的开发历史的直接结果，这体现在它成功集成了多种异构 TEE 环境。通过把复杂的硬件安全抽象成标准 Kubernetes 模式，项目让开发者可以把机密计算当作应用栈的原生能力来使用。我们此前已经用这种方式标准化过关键基础设施，而这个方法接下来会成为下一代高强度、分布式 AI 推理的安全底座。" —— **Kevin Wang**，TOC Sponsor

CNCF 技术监督委员会为云原生社区提供技术领导力。它定义并维护基金会的技术愿景，批准新项目，并在各成熟度级别上对项目进行指导。TOC 还负责在整体生态中对齐项目、制定跨领域标准与最佳实践，并与最终用户合作以确保长期可持续性。作为其章程的一部分，TOC 在项目满足孵化要求、并继续向毕业推进的过程中对项目进行评估与支持。

## Confidential Containers 的主要组件

Confidential Containers 由若干组件构成：

- **Confidential Containers Pods：** 把复杂的硬件安全抽象成标准的 Kubernetes Pod 资源，从而能够跨不同 TEE 部署未经修改的容器。
- **Trustee：** 一个专用、可扩展的证明（attestation）服务，在发放密钥或凭据之前，验证启用了 TEE 的节点与工作负载的完整性。
- **Helm Charts & Controllers：** 提供生命周期管理，在异构 TEE 环境中自动完成机密负载的供应与编排。
- **Hardware Abstraction Layer：** 无缝集成多种 TEE 技术，包括 Intel® TDX 与 AMD SEV-SNP，让用户可以运行敏感应用而不被锁定在单一云厂商的硬件上。

> 💡 **译注**：Trustee 的位置值得注意——它是整个链路的信任锚点。Pod 启动时先向 Trustee 证明"我确实跑在真实的 TEE 里、镜像度量值符合预期"，证明通过后 Trustee 才下发解密用的密钥（通常经由 KMS）。这意味着 Trustee 一旦被攻破或配置错误，机密性假设就整体失效，所以它在生产中通常是独立部署、并由平台安全团队单独运维的组件，而不是塞在业务集群里。

## Confidential Containers 路线图

Confidential Containers 的路线图区分了短期重点（2–6 个月）与中长期展望（6–18 个月）。

短期路线图的目标是交付一个端到端、稳定且易于部署的方案，开发进展通过两个 GitHub project 跟踪：[release project](https://github.com/orgs/confidential-containers/projects/6) 跟踪与版本相关的开发，[Trustee project](https://github.com/orgs/confidential-containers/projects/10/views/1) 跟踪持续的实现需求。

相比之下，中长期路线图优先考虑用例驱动的开发。这一路线不是只盯具体特性，而是强调交付客户真正需要的现实用例，并由健壮的 CI/CD 流程支撑，以保证端到端功能的一致性。

查看完整项目路线图：<https://github.com/confidential-containers/confidential-containers/blob/main/roadmap.md>

作为 CNCF 托管的项目，Confidential Containers 属于一个与其技术利益一致的中立基金会，也属于更大的 Linux Foundation——后者提供治理、市场支持与社区外联。Confidential Containers 加入了这些孵化阶段的技术项目：Backstage、Buildpacks、Chaos Mesh、Container Network Interface (CNI)、Contour、Cortex、CubeFS、Emissary-Ingress、gRPC、HAMi、in-toto、Keptn、Keycloak、KubeEdge、Kubeflow、KubeVela、KubeVirt、Litmus、Longhorn、NATS、Notary、OpenFeature、OpenKruise、OpenMetrics、Operator Framework、Thanos 与 Volcano。关于各成熟度级别的要求，请访问 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

想了解更多 Confidential Containers 的信息，请访问 [confidentialcontainers.org](http://confidentialcontainers.org/)、浏览 [GitHub 仓库](https://github.com/confidential-containers)，或加入 [Slack](https://slack.cncf.io/) 的 #confidential-containers 频道。

---

## 总结

- **它补的是加密三态里缺的一态**：静态与传输中数据早已有成熟方案，"使用中数据"才是多云与第三方基础设施场景下的真实缺口。TEE 是当下唯一能在内存层给出强保证的技术路径。
- **抽象层是它能进 Kubernetes 的原因**：Kata Containers runtime 让机密容器看起来就是普通 Pod，Hardware Abstraction Layer 让 Intel TDX 与 AMD SEV-SNP 在用户视角下等价。这两层一起消除了"换硬件就要改部署方式"的迁移成本。
- **成熟度有据可查**：1,200+ 已合并 PR、26 个仓库组、150+ 活跃贡献者、15+ 个生命周期版本，以及覆盖硬件厂商、云厂商与安全研究机构三方来源的贡献者结构，这些都是 TOC 判断能否孵化的现实依据。
- **边界要认清**：它保护的是运行期内存数据，不替代镜像签名、网络策略、RBAC 等既有机制；反过来说，这些机制也不保护内存明文。
- **下一步看两件事**：Trustee 的运维复杂度能否被 Helm 与控制器压到平台团队可接受的水平；以及 KServe 集成能否把机密 AI 推理变成一条可复现的默认路径。
