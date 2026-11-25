# Open Cluster Management（OCM）成为 CNCF 孵化项目

> 原文标题：Open Cluster Management (OCM) becomes a CNCF Incubating Project
> 原文链接：https://www.cncf.io/blog/2026/11/10/open-cluster-management-ocm-becomes-a-cncf-incubating-project/
> 发布日期：2026-11-10

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票接受 Open Cluster Management（OCM）为孵化项目；项目于 2021 年 11 月进入 Sandbox，2025 年 6 月发布 1.0，到 2026 年 10 月的 1.4 已交付四个后续小版本。
- OCM 用 hub-and-spoke 架构和开放 API 管理跨云、本地与边缘的 Kubernetes 集群，核心取舍是**异步 pull 模型**：hub 不保存被管集群的凭据，单个集群保持自治。
- 1.0–1.4 的演进主线是从「能分发」走向「能安全地渐进交付」：CEL 集群筛选、gRPC 连接、argocd-agent 集成、ManifestWork 排序、AddOnTemplate 升到 v1beta1，以及 PlacementDecision 对齐 SIG Multicluster API。
- 落地规模最具说服力的是 eBay：通过 Argo CD 集成，OCM 支撑超过 190 个 Kubernetes 集群的应用部署；Groww 用它做渐进发布，VESSEL AI 用它管理 GPU 集群。
- 项目由 8 家机构的 27 名 maintainer 主导，累计 537 名贡献者、1,100 个 GitHub Star、1,370 个 pull request，覆盖 16 个国家的 84 家组织。

## 导读

这是一篇项目晋级公告，但它顺带把 OCM 的设计取舍讲清楚了：为什么把凭据留在被管集群一侧、为什么坚持模块化而不是做成单体平台、为什么要把 PlacementDecision 对齐到 SIG Multicluster 的标准 API。文章按「晋级结论 → 里程碑与生态 → 主要组件 → 数据规模」的顺序展开，其中组件清单可以直接当作理解多集群管理职责划分的骨架。如果你正在为几十上百个集群选管理方案，重点看两处：hub-and-spoke 的 pull 模型如何影响安全边界，以及 add-on 框架如何让别的项目不必重新造多集群的管道。

---

CNCF 技术监督委员会（TOC）投票通过，接受 [Open Cluster Management](https://www.cncf.io/projects/open-cluster-management/) 成为 CNCF [孵化项目](https://landscape.cncf.io/?item=orchestration-management--scheduling-orchestration--open-cluster-management)。

Open Cluster Management 是一个开源项目，用于简化跨云、本地和边缘环境中的 Kubernetes 集群管理。它采用 hub-and-spoke 架构与开放 API，让组织能够管理集群注册、应用部署和跨多集群的工作负载放置，而不必依赖专有控制平面。

> "进入 CNCF 孵化，验证了我们全球 maintainer 的工程严谨度，也验证了 OCM 在超大规模生产集群舰队中正在增长的采用度。"Open Cluster Management maintainer Mike Ng 说。"从架构角度看，我最自豪的是我们坚持轻量、模块化的基础，而不是做一个单体平台。我们与 Kubernetes SIG-Multicluster 标准紧密对齐，异步 pull 模型在不把敏感凭据集中到 hub 的前提下，保证了集群自治。同样重要的是，可插拔的 add-on 框架把 OCM 变成了一个可扩展的基底，让其他云原生项目可以毫不费力地继承多集群能力，而不必重新发明管道。展望未来，我们专注于简化安装与接入流程，同时推进渐进式发布以实现更安全的工作负载交付，最终让分布式 Kubernetes 保持简单、安全、可组合。"

## Open Cluster Management 的里程碑与生态发展

当组织拥有的 Kubernetes 集群超出「一把抓」的范围——横跨多云、多 region、边缘站点和多个团队——它们就必须解决这些问题：注册并接入集群、分发应用与策略、保持配置一致、在故障后恢复而不打断正在运行的工作负载。Open Cluster Management 通过厂商中立的声明式 Kubernetes API 提供这些能力，其 hub-and-spoke 模型被设计成在组件故障与恢复过程中不中断工作负载。

Open Cluster Management 最初由 IBM 和 Red Hat 开发，于 2021 年 11 月加入 [CNCF Sandbox](https://www.cncf.io/sandbox-projects/)。自 2025 年 6 月发布 1.0 以来，项目又交付了四个后续小版本（到 2026 年 10 月的 1.4），扩展了多集群管理、应用交付与可观测性方面的能力。主要版本亮点包括：

- 基于 CEL 的集群筛选，以及 Argo CD pull 模型 add-on（1.0）
- 基于 gRPC 的 hub-and-spoke 连接，以及 Kueue MultiKueue 与 OpenTelemetry 的 add-on（1.1）
- 高级 Placement 配置、托管集群的自动解析，并引入 argocd-agent 集成，以提供高可扩展的多集群 GitOps 和完整的应用状态可见性（1.2）
- 增强 ManifestWork 的资源排序能力，AddOnTemplate API 升级到 v1beta1（1.3）
- 把 OCM 的 PlacementDecision 同步到 SIG Multicluster 的 PlacementDecision API、ManifestWork 可观测性，以及网络策略等安全加固（1.4）

OCM 与更广泛的云原生生态紧密协作。它实现并对齐 Kubernetes SIG Multicluster API，为 Argo CD 的 GitOps 部署提供集群决策，并与 Cluster API 集成以管理集群生命周期。KubeVela、KubeStellar、Kueue 和 Meshery 都记录了与 OCM 的集成，项目自身也为 Argo CD、Fluid 和 OpenTelemetry 维护 add-on 与示例。来自 8 家机构的[二十七名 maintainer](https://github.com/open-cluster-management-io/community/blob/main/MAINTAINERS.md) 主导项目，其中包括 Red Hat、Guidewire、eBay、AppsCode 和 Spectro Cloud。

OCM 已在包括 Alibaba Cloud、AppsCode、Guidewire、Red Hat 和 Spectro Cloud 在内的组织中得到采用。在 eBay，OCM 通过与 Argo CD 的集成，支撑着超过 190 个 Kubernetes 集群上的应用部署。Groww 用 OCM 支撑应用的渐进式发布，VESSEL AI 则借助该项目管理 GPU 集群，并跨云环境分发 AI 工作负载。

> "随着 Kubernetes 的采用扩展到越来越复杂的环境，组织需要开放、可互操作的方式来规模化管理集群，"CNCF 技术监督委员会成员 Karena Angell 说。"Open Cluster Management 展示了技术成熟度、不断增长的贡献者社区，以及在云原生生态中有意义的采用。它晋级孵化，反映了该项目在不依赖专有方案的前提下帮助组织管理多集群环境方面取得的进展。"

**主要组件**

Open Cluster Management 的主要[组件](https://github.com/open-cluster-management-io/ocm#core-components)包括：

- **Cluster Manager：** hub 侧的控制平面，协调注册、work、placement 和 add-on。
- **Klusterlet：** 每个被管集群上的 agent，负责向 hub 注册并执行来自 hub 的指令。
- **Cluster Inventory（registration）：** 通过双向 opt-in 握手和 mTLS 连接注册被管集群，支持证书轮换，并在 hub 上为每个集群分配独立命名空间。
- **ManifestWork API：** 向被管集群分发 Kubernetes 资源，支持更新策略、冲突解决和状态反馈。由 agent 主动从 hub 拉取 work，因此 hub 不存储被管集群的凭据。
- **Placement API：** 基于标签、资源容量或自定义条件动态选择集群，并把结果发布为 PlacementDecision，供任何调度器或控制器消费。
- **Add-on 框架：** 一套让其他项目获得多集群感知能力的结构，负责注册、生命周期、配置与状态上报。
- **clusteradm：** 用于引导 hub 并加入集群的命令行工具。
- **内置扩展：** 用于集群生命周期的 Cluster API 集成、用于 pull 式应用交付的 Argo CD add-on，以及治理、风险与合规（GRC）策略控制器。

{{< figure src="/images/posts/cncf/1661-open-cluster-management-ocm-becomes-a-cncf-incubating-project/01-hub-spoke.svg"
    caption="OCM 的 hub-and-spoke 拓扑：hub 侧的 Cluster Manager 只保存声明与状态，Klusterlet 主动拉取 ManifestWork 并上报结果，被管集群的凭据不离开本地。" >}}

**值得注意的数字**

- [1,100 个 GitHub Star](https://github.com/open-cluster-management-io/ocm/)
- [1,370 个 pull request](https://github.com/open-cluster-management-io/ocm/pulls)
- [来自 16 个国家、84 家组织的 537 名贡献者](https://insights.linuxfoundation.org/project/openclustermanagement/contributors?timeRange=alltime)

> 💡 **译注**：OCM 把「hub 不保存被管集群凭据」写成架构约束，而不是运维建议，原因在于凭据一旦集中，hub 就从协调者变成了提权跳板——攻破一个组件即可触达全部集群。异步 pull 把连接方向反过来：每个被管集群只对外拨出，hub 因此不需要持有任何可用于反向登录的材料，代价是下发指令有延迟，且 hub 侧无法主动推送。这个取舍也解释了为什么 1.1 才把连接换成 gRPC、1.2 才引入 argocd-agent——pull 模型的可扩展性必须专门设计。

## CNCF 托管项目

CNCF [技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）为 CNCF 项目提供技术领导，监督它们在成熟度层级上的推进，并支持长期可持续性。晋级孵化的项目，需要在采用度、技术成熟度和社区发展上展示出增长。

作为 CNCF 托管项目，Open Cluster Management 隶属于一个与其技术利益一致的中立基金会，同时也属于更大的 Linux Foundation——后者提供治理、市场支持与社区推广。OCM 加入了这些孵化阶段的技术：Artifact Hub、Backstage、Chaos Mesh、Cloud Custodian、Container Network Interface（CNI）、Contour、Cortex、Emissary-ingress、Fluid、gRPC、HAMi、k8gb、Keycloak、KServe、Kubescape、KubeVela、KubeVirt、Lima、Litmus、Longhorn、Meshery、metal3-io、Microcks、Notary Project、OpenCost、OpenFeature、OpenFGA、OpenKruise、OpenYurt、Operator Framework、Strimzi、Tekton、Thanos、Volcano 和 wasmCloud。

各层级详细的成熟度要求，请参见 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

---

## 总结

- **晋级事实**：TOC 投票通过，OCM 从 Sandbox 升级为孵化项目；路径是 2021 年 11 月入 Sandbox → 2025 年 6 月 1.0 → 2026 年 10 月 1.4。
- **架构关键取舍**：hub-and-spoke + 异步 pull，让被管集群保持自治、hub 不持有集群凭据；代价是下发有延迟、hub 无法主动推送，所以连接方式与扩展性需要专门演进（gRPC、argocd-agent）。
- **版本主线**：1.0–1.4 从「能分发资源」走向「能安全渐进交付」——CEL 筛选、Placement 高级配置、ManifestWork 排序、AddOnTemplate v1beta1、PlacementDecision 对齐 SIG Multicluster。
- **生态位置**：实现 SIG Multicluster API，为 Argo CD 提供集群决策，与 Cluster API 集成；KubeVela、KubeStellar、Kueue、Meshery 均有集成记录，add-on 框架是别人复用的接口。
- **采用证据**：eBay 用它管理 190+ 集群的应用部署，Groww 做渐进发布，VESSEL AI 管 GPU 集群；8 家机构 27 名 maintainer、537 名贡献者、1,370 个 PR。
- **适用边界**：OCM 解决的是「多集群如何被统一声明与分发」，不替代单集群内的调度（那是 Kueue 之类的事），也不自带可观测性后端——它提供的是把这些能力接进来的框架。
