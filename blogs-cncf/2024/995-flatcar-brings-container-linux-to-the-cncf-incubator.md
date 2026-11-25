# Flatcar 把 Container Linux 带进 CNCF 孵化器

> 原文标题：Flatcar brings Container Linux to the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2024/10/29/flatcar-brings-container-linux-to-the-cncf-incubator/
> 发布日期：2024-10-29

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，接受 **Flatcar** 成为 CNCF 孵化（Incubating）项目。
- Flatcar 是面向容器化工作负载的零接触（zero-touch）最小化操作系统，部署方式与应用一致：应用一份声明式配置，从定义明确的镜像创建不可变实例。
- 设计上有四个关键点：仅含运行容器所需软件包、密码学保障的只读根文件系统、首启即定型的 YAML 节点配置、以及镜像级原子更新并自动回滚。
- 用户规模已相当可观：Adobe 有 **超过 20,000 个节点**运行 Flatcar，Stackit 用在托管 Kubernetes 服务上，Wipro 用在托管 PostgreSQL 服务上。
- 社区体量：**967 Stars、1813 PR、1444 issues、643 contributors、429 个 release**。
- 近期三大进展：system extensions（sysext）成为定制化战略路径、扩展到 ARM64/Azure Cobalt/Nvidia Tesla GPU 与更多公有云、上游 Cluster API 支持 Ignition 系发行版。

## 导读

这是一篇项目晋级公告，但它顺带把「为什么一个操作系统值得进 CNCF」讲明白了：CNCF 技术栈里长期缺一层社区中立、安全托管的云原生 OS，Flatcar 填的正是这个位置。文章的结构是先给定位与 TOC 结论，再列四项核心设计（容器优化、不可变、声明式、自动更新与回滚），然后用用户证言和里程碑数据支撑成熟度，最后交代路线图与同期孵化项目名单。读者能从中拿到的是：Flatcar 与传统「装完再改」的节点运维模型之间的根本差异，以及这套模型在规模化场景下省掉了什么。

---

CNCF 技术监督委员会（TOC）已投票通过，接受 [Flatcar](https://www.flatcar.org/) 成为 CNCF 孵化项目。

Flatcar 是一个面向容器化工作负载的零接触、最小化操作系统（OS），用于解决在规模化场景下管理和保护生产机群所面临的挑战。它的部署方式与云原生应用的部署方式一致：应用一份声明式配置，从定义明确的镜像创建出不可变实例。

「一个安全的、社区所有的云原生操作系统，曾是 CNCF 技术栈里缺失的一层，」CNCF CTO Chris Aniszczyk 说。「经过严谨的尽职调查流程验证，Flatcar 在这个角色上已经充分证明了自己。我们很高兴将其接纳为孵化项目，并支持它继续壮大社区。」

Flatcar 最初由 Kinvolk 团队创建——这是一家总部位于柏林的云原生技术公司，现已成为微软的一部分——作为 CoreOS Container Linux 的衍生版本。Flatcar 是 Kubernetes 上广受欢迎的基础操作系统，并与 Cluster API 紧密集成以简化部署。

主要特性：

- **为容器优化**：Flatcar 的 OS 镜像只包含运行容器所需的软件包。这种极简取向减少了需要管理的软件数量，也缩小了潜在攻击面。
- **安全且不可变的文件系统**：OS 被部署到经过密码学保障的只读文件系统上，这消除了一整类通过修改已安装 OS 文件来实施的安全漏洞。
- **声明式供给**：节点配置定义在一个 YAML 文件中，在首次启动时应用。此后节点配置通常被视为不可变，从而避免「配置漂移」（configuration drift），并使得规模化下的管理成为可能。
- **自动更新（以及回滚）**：更新以经过验证的镜像形式发布，并以原子操作应用。如果更新失败，系统会自动回退到上一个镜像。项目还包含一个更新服务器，提供机群范围的进阶策略控制与机群状态的图形化视图。

> 💡 **译注**：这四点其实是同一个设计决策的四个面——「节点是产物，不是宠物」。因为根文件系统只读、配置首启即定型，节点就没有「被 SSH 进去改一下」这条路径，配置漂移从根源上被消掉了；而更新只能整镜像替换，于是才能做到原子性与自动回滚。代价也很明确：任何临时改动都得走重建节点，所以 system extensions（下文）才会成为定制化的主路径——它让「加东西」仍然是镜像层的事，而不是运行时的补丁。

{{< figure src="/images/posts/cncf/995-flatcar-brings-container-linux-to-the-cncf-incubator/01-immutable-update.svg"
    caption="Flatcar 的节点构成与更新路径：节点由一块只读镜像整块构成，更新写入备用槽位后原子切换，启动失败则自动回退到原槽位。" >}}

Flatcar 在最终用户采用方面取得了显著成功，包括 Adobe（SaaS 提供商，有超过 20,000 个节点运行 Flatcar）、Stackit（托管 Kubernetes 服务）以及 Wipro（托管 PostgreSQL 服务）。

「Flatcar Container Linux 提供了各种关键工作负载所需的安全性、健壮性与效率，包括乌克兰国防工业中所使用的那些工作负载。它在厂商中立、社区驱动的治理下被 CNCF 接纳为孵化级别项目，这确保了许多用户——包括乌克兰国防部门——能够继续在现代云原生环境中受益于它的可靠性与性能。」—— Ihor Dvoretskyi，乌克兰国防部国防领域数字化转型局，兼云原生计算基金会高级开发者布道师

「Equinix 很高兴看到 Flatcar 被 CNCF 接纳，也为我们自己是主要支持者而自豪——通过 Equinix 开源合作伙伴计划，我们贡献了云基础设施的构建、测试与分发，」Equinix 开发者与产品驱动增长营销副总裁 Eduardo Cocozza 说。

「Adobe 把 Flatcar 作为自管理 Kubernetes 部署的宿主操作系统，覆盖我们包括 Microsoft Azure 在内的多云环境，」Adobe 首席产品经理、CNCF 最终用户咨询委员会成员 Joseph Sandoval 说。「我们已经在非常大的规模上验证了它，并且对它简化我们运维的方式、以及项目不断成熟演进以保持在 Linux OS 开发前沿（例如 Cluster API 和 system extensions 这类能力）的表现，都印象非常深刻。被 CNCF 接纳是顺理成章的下一步，作为 CNCF 最终用户成员，我们很高兴为其背书并提供支持。」

**重要里程碑：**

- 967 GitHub Stars
- 1813 个 pull request
- 1444 个 issue
- 643 位贡献者
- 429 个 Release

过去几个月里，Flatcar 达成了若干里程碑，这些正是推动项目进入孵化器的重要原因。

- **System Extensions**。借助近期 systemd 版本引入的能力，Flatcar 已把 system extensions（sysexts）作为定制与增强基础操作系统的战略路径。一个由现成 system extension 组成的「面包房」（bakery）让创建自定义镜像变得简单——可以支持不同云平台、Cluster API 集成，或是面向边缘应用（例如轻量级 WebAssembly worker）优化的版本。
- **运行在更多地方**。Flatcar 支持的操作环境比以往任何时候都多，包括基于 ARM64 的服务器（Azure Cobalt 是近期新增），对 AI 工作负载所需的 Nvidia Tesla GPU 开箱即用支持，以及众多公有云，其中 Scaleway、Brightbox、Hetzner、OVH 与 Akamai/Linode 是近期新增的。
- **Cluster API**。得益于 Flatcar 团队的贡献，上游 Cluster API 项目现在支持基于 Ignition 的发行版（包括 Flatcar），并且已有面向 Azure、AWS、VMware 等多种平台的 Flatcar Cluster API 集成。

Flatcar 的路线图聚焦于：扩展 system extension 的覆盖范围以涵盖更多用例；演进 Flatcar 的 CAPI 实现，利用 system extension 实现控制平面与操作系统的独立更新；以及支持更强的安全控制，包括 secure boot、磁盘加密与完整性度量架构（IMA）。最新路线图可在 GitHub 上查看：<https://github.com/orgs/flatcar/projects/7>，并在项目的公开版本规划会议上讨论。

作为 CNCF 托管项目，Flatcar 成为一个与其技术利益一致的中立基金会的一部分，同时也属于更大的 Linux Foundation——后者提供治理、市场支持与社区外联。Flatcar 加入了这些孵化技术之列：Backstage、Buildpacks、cert-manager、Chaos Mesh、Cloud Custodian、Container Network Interface (CNI)、Contour、Cortex、Crossplane、CubeFS、Dapr、Dragonfly、Emissary-Ingress、gRPC、in-toto、Karmada、Keptn、Keycloak、Knative、KubeEdge、Kubeflow、KubeVela、KubeVirt、Kyverno、Litmus、Longhorn、NATS、Notary、OpenFeature、OpenKruise、OpenMetrics、OpenTelemetry、Operator Framework、Strimzi、Thanos 与 Volcano。关于各成熟度级别的要求，请访问 [CNCF Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

---

## 总结

- **补位意义**：CNCF 技术栈此前缺少的正是「社区所有、厂商中立的云原生 OS」这一层；Flatcar 承接的是 CoreOS Container Linux 的血脉，用孵化级别把这个空位补上。
- **运维模型的差异**：不可变根文件系统 + 首启定型的 YAML 配置，意味着节点不再接受运行时修补，配置漂移从设计上被排除；代价是所有变更都要走重建节点或重建镜像。
- **更新的正确姿势**：镜像级原子更新配合失败自动回滚，是它能被大规模机群接受的前提——单节点更新失败不会把机群拖下水。
- **定制化路径已切换**：sysext 成为官方推荐的定制路径，让「加驱动、加组件」仍然落在镜像层，从而与只读基座共存。
- **采用规模的信号**：Adobe 超过 20,000 节点、Stackit 与 Wipro 分别用在托管 Kubernetes 与托管 PostgreSQL 上，说明它不是实验性玩具。
- 一句话概括：Flatcar 的晋级，等于 CNCF 承认「节点操作系统」和容器运行时一样，属于需要中立治理的基础层。
