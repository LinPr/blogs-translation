# Metal3.io 成为 CNCF 孵化项目

> 原文标题：Metal3.io becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2025/08/27/metal3-io-becomes-a-cncf-incubating-project/
> 发布日期：2025-08-27

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，Metal3.io 正式成为 CNCF 孵化项目；项目 2019 年由 Red Hat 发起，2020 年 9 月进入沙箱，2025 年 8 月晋级为孵化项目。
- Metal3.io（读作「Metal Kubed」）是 Kubernetes 上的裸金属主机管理组件：注册裸机、装操作系统镜像、再在上面部署和运维 Kubernetes 集群。
- 它也是 Cluster API 的基础设施 provider 之一，用裸金属实现补齐了 Cluster API「基础设施无关」的 K8s 生命周期管理。
- 沙箱期间增长到 57 个活跃贡献组织，由 Ericsson 与 Red Hat 领衔；采用方包括 Fujitsu、Ikea、SUSE 等。
- 社区体量：1523 GitHub Stars、8368 个已合并 PR、186 位贡献者、187 个 release。
- 2025 路线图包括 CAPM3 / BMO / IPAM 的新 API 版本、多租户、ARM 等非 x86_64 架构、改善无 DHCP 供给，以及用 IrSO 简化 Ironic 部署。

## 导读

这是一则项目晋级的公告：CNCF TOC 投票通过 Metal3.io 进入孵化阶段。文章本身不长，价值在于它把 Metal3 的定位讲得很清楚——不是又一个「裸金属装机工具」，而是把裸金属变成 Kubernetes 原生资源的一层抽象，同时又是 Cluster API 的 provider，让「声明式地创建一台裸金属 K8s 集群」成为可能。文末的 2025 路线图和技术组件清单，是判断这个项目下一步能不能撑更复杂场景的依据。

---

CNCF [技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）已投票通过，接受 [Metal3](https://metal3.io/).io 成为 CNCF 孵化项目。Metal3.io 加入了这个不断壮大的技术生态——它们在云原生基础设施的边缘地带解决真实世界的问题。

### Metal3.io 是什么？

Metal3.io 项目（读作「Metal Kubed」）提供用 Kubernetes 管理裸金属主机的组件。你可以登记裸金属机器、安装操作系统镜像，然后如果愿意，在上面部署 Kubernetes 集群。之后，这些 Kubernetes 集群的运维与升级也可以交给 Metal3.io 处理。而且 Metal3.io 本身就是一个 Kubernetes 应用，它运行在 Kubernetes 上，并以 Kubernetes 资源和 API 作为自己的接口。

Metal3.io 同时也是 Kubernetes 子项目 [Cluster API](https://github.com/kubernetes-sigs/cluster-api) 的 provider 之一。Cluster API 提供与基础设施无关的 Kubernetes 生命周期管理，Metal3.io 则贡献了裸金属这一实现。

> 💡 **译注**：这里的「provider」是 Cluster API 里的一个具体角色，值得说清楚它为什么重要。Cluster API 自己只定义 `Cluster`、`Machine` 这类抽象资源和控制循环，它并不知道机器实际长什么样；真正把 `Machine` 变成一台有操作系统、有 kubelet 的节点，靠的是基础设施 provider（云上通常是 AWS/Azure provider，裸金属则是 CAPM3）。所以 Metal3.io 不是 Cluster API 的竞品，而是让 Cluster API 那套声明式模型能落到「没有云 API 可调」的物理机上的实现——这也是裸金属场景里复用同一套生命周期管理的唯一路径。

### 关键里程碑与生态增长

项目由 Red Hat 于 2019 年发起，Ericsson 很快加入。Metal3.io 随后于 **2020 年 9 月**加入 CNCF 沙箱。

在沙箱阶段，Metal3.io 稳步成熟与成长，具体表现为：

- **57 个活跃贡献组织**，由 Ericsson 和 Red Hat 领衔。
- 一个**活跃的社区**，每周组织线上会议，内容包括工作组进展更新、issue 分类、设计讨论等。
- Fujitsu、Ikea、SUSE、Ericsson、Red Hat 等组织出现在**不断增长的采用者名单**上。
- **新特性与 API 迭代**，包括 IP 地址管理、节点复用、固件设置，以及供给阶段与 day 2 的更新管理，还有裸金属主机的 remediate 能力。
- **一个新的 operator**——Ironic Standalone Operator——被引入，用来取代 Ironic 原先基于 shell 的部署方式。
- **新增了健壮的安全流程**：依赖定期扫描、漏洞披露流程、自动化依赖更新。

### 跨越云原生生态的集成

Metal3.io 与众多 CNCF 项目无缝衔接，包括：

- **Kubernetes**：Metal3.io 建在 Kubernetes 的成功之上，使用 CustomResourceDefinition
- **Cluster API：**把裸金属服务器变成 Kubernetes 集群
- **Cert-manager：**为 webhook 等签发证书
- **Ironic：**通过操作基板管理控制器（BMC）来处理 Metal3.io 的硬件部分
- **Prometheus：**Metal3.io 以 Prometheus 可抓取的格式暴露指标

### 技术组件

- **Baremetal Operator（BMO）**：把 Ironic API 的一部分以 Kubernetes 原生 API 的形式暴露出来
- **Cluster API Provider Metal³（CAPM3）：**提供与 Cluster API 的集成
- **IP Address Manager（IPAM）**：处理 IP 地址与地址池
- **Ironic Standalone Operator（IrSO）**：让在 Kubernetes 上部署 Ironic 变得简单
- **Ironic-Image**：Ironic 的容器镜像

### 社区数据一览

- **1523** GitHub Stars
- **8368** 个已合并的 pull request
- **1434** 个 issue
- **186** 位贡献者
- **187** 个 Release

### 维护者视角

> 「作为 Metal3.io 的维护者，我为其成长为在裸金属上运行 Kubernetes 的领先方案之一而自豪。我更自豪的是，它已经超越了单纯的裸金属供给，去支持更完整的生命周期需求，确保用户能持续、有效地运维他们的裸金属部署。同样令人欣慰的是看到社区凝聚起来，建立起强有力的流程与治理，为 Metal3.io 进入 CNCF 孵化做好了准备。」
>
> ——**Kashif Khan，** Metal3.io 维护者

> 「Metal3.io 证明了跨开源社区协作的力量。它把 Ironic 项目久经考验的硬件支持与 Kubernetes API 范式结合起来，采用轻量的、Kubernetes 原生的部署模型。我很高兴看到它开始 CNCF 孵化。我毫不怀疑，Metal3.io 项目所提供的这个论坛会继续推动 Kubernetes 与裸金属之间集成的进步。」
>
> ——**Zane Bitter，** Metal3.io 维护者

### 来自 TOC 的声音

> 「Metal3.io 让裸金属像其他任何平台一样易于管理、一样 Kubernetes 原生，从而解决了云原生基础设施的一项关键需求。这个项目稳步增长、技术成熟，并且与 Kubernetes 生态有很强的集成，因此成为孵化的明确选择。我们很高兴能支持 Metal3.io，让它继续赋能那些在边缘及其他场景部署 Kubernetes 的组织。」
>
> —— ***Ricardo Rocha，*** *TOC Sponsor*

### 展望未来

Metal3.io 的 2025 路线图包括：

- CAPM3、BMO 和 IPAM 的新 API 版本
- 让 IPAM 成熟为 Cluster API 的 IPAM provider
- 多租户支持
- 支持 x86_64 之外的架构，即 ARM
- 改善无 DHCP 的供给流程
- 用 IrSO 简化 Ironic 部署

作为 CNCF 托管的项目，Metal3.io 隶属于一个与其技术利益一致的中立基金会，也就是更大的 Linux Foundation——后者提供治理、市场支持和社区外联。Metal3.io 加入了这些孵化阶段的技术：ArtifactHUB、Backstage、Buildpacks、Chaos Mesh、Cloud Custodian、Container Network Interface (CNI)、Contour、Cortex、Crossplane、Dragonfly、Emissary-Ingress、Flatcar、gRPC、Karmada、Keptn、Keycloak、Knative、Kubeflow、Kubescape、KubeVela、KubeVirt、Kyverno、Litmus、Longhorn、NATS、Notary、OpenCost、OpenFeature、OpenKruise、OpenTelemetry、OpenYurt、Operator Framework、Strimzi、Thanos、Volcano 和 wasmCloud。关于各成熟度等级的要求，请参阅 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

我们期待看到 Metal3.io 在 CNCF 社区的支持下继续演进。

了解更多：<https://www.cncf.io/projects/metal%C2%B3/>

---

## 总结

- **晋级路径是标准的四级台阶**：2019 年立项 → 2020 年 9 月入沙箱 → 2025 年 8 月入孵化。公告没有提到毕业（graduated）时间表，把「成为孵化项目」读成「已经成为 CNCF 顶级项目」是过度解读。
- **定位要抓准「Kubernetes 原生」这一点**：Metal3.io 自身跑在 Kubernetes 上、以 CRD 为接口，因此裸金属机器和集群在 API 层面与普通工作负载是同构的——这是它区别于传统装机工具的根本。
- **和 Cluster API 的关系是 provider，不是替代**：CAPM3 让 Cluster API 获得裸金属这一后端；如果你只用 Cluster API 管云上集群，Metal3.io 不是必选项。
- **技术上要盯两件事**：Ironic 是被操作硬件的那一层（BMO 把它的 API 翻译成 K8s 原生 API），而 IrSO 正在把 Ironic 的部署从 shell 脚本迁移成 operator——这是运维复杂度的实质性下降。
- **2025 路线图的重点在广度而非深度**：多租户、ARM、无 DHCP 供给都是在扩大适用面；如果你的环境是单租户 x86_64 且有 DHCP，短期收益不会很明显。

一句话：Metal3.io 的意义在于把「裸金属」这个云原生里最不「声明式」的部分，变成了一套可以 reconcile 的 Kubernetes 资源。
