# 探索沙箱中的云原生项目：2024 下半年的 13 个新成员

> 原文标题：Exploring cloud native projects in sandbox: 13 arrivals from 2024 H2
> 原文链接：https://www.cncf.io/blog/2025/08/11/exploring-cloud-native-projects-in-sandbox-13-arrivals-from-2024-h2/
> 发布日期：2025-08-11

---

## 核心要点

- 2024 下半年（8–10 月 TOC 投票）共有 13 个项目进入 CNCF Sandbox，分布在安全合规、调度编排、服务网格、服务代理、云原生网络、可观测性、应用定义与镜像构建、自动化配置、容器运行时、云原生存储十个方向。
- 13 个项目里 12 个选择 Apache 2.0，Go 仍是最主流语言，Rust 呈稳步增长（youki、Mayastor），Java 只有 Sermant 一个例外。
- 13 个项目里有 6 个（近一半）源自亚洲的公司或个人（中国、韩国、日本），其中可明确辨识的包括 HAMi（4paradigm）、Kmesh 与 Sermant（华为）、KusionStack（蚂蚁集团）。
- 除 OVN-Kubernetes（2016）、OpenEBS（2016）和 Cartography（2019）这几个老项目外，多数项目的首次提交都在 2–3 年前。
- OpenEBS 是唯一「二进宫」的项目：2019 年进入 Sandbox，2024 年 2 月因活跃度不足被归档，同年 10 月又重新激活。
- AI/ML 相关项目（HAMi、KAITO）成为这一批的显眼类别，同时网络方向的工具也异常密集。

## 导读

这是一份按 CNCF 官方分类整理的项目盘点，覆盖 2024 年下半年通过 TOC 投票进入 Sandbox 的 13 个项目。每个项目都给出了网站、GitHub、star 与贡献者数量、首次提交时间、许可证、原始归属、语言和 onboarding issue，再附一段说明「它解决什么问题、架构怎么分层」。作者是 Palark 的联合创始人、CNCF Ambassador Dmitry Shurupov，这已经是该系列第四篇（前面分别覆盖 2023 上半年、2023 下半年、2024 上半年）。对想给技术选型补课、或者想知道哪些项目正在起势的读者，这份清单的信息密度很高。

---

本文覆盖去年被 CNCF Sandbox 接纳的第二批新开源项目。它们是在 CNCF TOC（技术监督委员会）于 8 月、9 月和 10 月进行的投票之后加入的。下面的项目按其正式分类排列，项目较多的分类排在前面。

下图是这 13 个项目在分类上的分布：

{{< figure src="/images/posts/cncf/1266-exploring-cloud-native-projects-in-sandbox-13-arrivals-from-2024-h2/01-sandbox-map.svg" caption="2024 H2 进入 CNCF Sandbox 的 13 个项目按官方分类的分布：安全合规、调度编排、服务网格各有 2 个，其余七个方向各 1 个。" >}}

## 安全与合规

### 1. Ratify

- [网站](https://ratify.dev/)；[GitHub](https://github.com/notaryproject/ratify)
- 250+ GitHub star，40+ 贡献者
- 首次提交：2021 年 8 月 13 日
- 许可证：Apache 2.0
- 原始归属/创建者：Deis Labs（2017 年被 Microsoft 收购）
- 语言：Go
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/96)；[onboarding issue](https://github.com/cncf/sandbox/issues/133)；[DevStats](https://ratify.devstats.cncf.io/)

借助 Ratify，你可以通过按特定策略校验制品的安全元数据来提升软件供应链安全。在 Kubernetes 中使用时，它把 Gatekeeper 当作准入控制器。

Ratify 的设计基于一个遵循 provider 模型的框架，支持两种 provider：内部（内建）和外部（插件）。框架的关键组件包括：

- *stores*：可以存储和分发 OCI 制品；
- *verifiers*：负责根据给定配置校验特定类型的制品；
- *executors*：充当「胶水」，把 Ratify 各个基于插件的组件（如 verifiers、referrer stores 和 policy providers）串联起来。

由于采用插件式 provider，按需接入自定义的 store 和 verifier 很容易。Ratify 会编排多个 verifier，用你的策略得到一个最终校验结果。之后，准入控制器可以在不同阶段依赖这个结果，判断校验是否通过。

Ratify 有把 ORAS 当作 store 的插件，也有多种 verifier 插件：来自 Notary 项目的 Notation 和来自 sigstore 的 Cosign、用于漏洞报告（包括 Trivy 或 Grype 生成的报告）和 schema 的 verifier，以及一个处于 alpha 阶段的 SBOM 插件。

### 2. Cartography

- [网站](https://cartography.dev/)；[GitHub](https://github.com/cartography-cncf/cartography)
- 3400+ GitHub star，100+ 贡献者
- 首次提交：2019 年 3 月 2 日
- 许可证：Apache 2.0
- 原始归属/创建者：Lyft
- 语言：Python
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/58)；[onboarding issue](https://github.com/cncf/sandbox/issues/135)；[DevStats](https://cartography.devstats.cncf.io/)

Cartography 是一个聚焦安全风险的 IT 资产清点工具。基本上，它会探查你现有的基础设施组件，并以图的形式构建出资产及其依赖关系的地图。

Cartography 覆盖大量基础设施 provider，从 Kubernetes 和云账号（AWS、Azure、DigitalOcean、GCP、Oracle Cloud）到 GitHub、PagerDuty，以及 AI 厂商（Anthropic、OpenAI）。它支持的安全相关 provider 包括 NIST CVE 数据库、Trivy 安全扫描器和 Crowdstrike Falcon。

使用 Cartography 只需要配置数据源——也就是给你正在使用的服务提供访问权限（例如配置相关的 API token）——然后跑一条 CLI 命令。完成后，你可以在浏览器里查看自己的基础设施图。Cartography 借助 Neo4j 数据库来存储和展示这些数据。

后一点很重要，因为你可以执行强大的查询来获取资源的任何信息。正因如此，项目提供了一份使用教程，演示你可能需要的几种典型查询，比如找出直接暴露在互联网上的 EC2 实例、允许匿名访问的 S3 桶，或者所有 GitHub 仓库共同使用了哪些依赖。

Cartography 有一个漂移检测（drift detection）模块，帮助你记录数据随时间的变化。使用它，你可以指定一条 Neo4j 查询用于校验、周期性运行，并跟踪其结果随时间的变化。

## 调度与编排

### 3. HAMi

- [网站](https://project-hami.io/)；[GitHub](https://github.com/Project-HAMi/HAMi)
- 约 1800 GitHub star，70+ 贡献者
- 首次提交：2021 年 9 月 8 日
- 许可证：Apache 2.0
- 原始归属/创建者：4paradigm
- 语言：Go
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/97)；[onboarding issue](https://github.com/cncf/sandbox/issues/132)；[DevStats](https://hami.devstats.cncf.io/)

这个项目原名 k8s-vGPU-scheduler。今天 HAMi 代表 **H**eterogeneous **A**I computing virtualization **Mi**ddleware（异构 AI 计算虚拟化中间件）。它的目标是简化并自动化 Kubernetes 中用于 GenAI 需求的设备（GPU、NPU、MLU）管理。

HAMi 通过让 Kubernetes Pod 中运行的多个并行任务共享同一批设备来提升资源效率。你可以选择特定类型的设备，或者指定某个具体设备。它还允许你控制分配的显存、对流式多处理器（SM）施加硬性限制，以及做 MIG 调整（通过 mig-parted 实现动态 MIG）。

HAMi 的高层架构可以按四个组件的分工来理解：

- Mutating Webhook 检查是否有处理任务所需的可用资源。
- Scheduler 把任务分配到节点和设备。
- Device plugin 根据调度结果把需要的设备映射到容器。
- HAMi-Core 监控容器内的资源使用，并保证隔离。

项目还提供一个 Web UI，用来可视化并管理资源、资源使用情况和任务。

目前 HAMi 支持来自 NVIDIA、寒武纪（Cambricon）、海光（Hygon）、华为昇腾（Ascend）、天数智芯（Iluvatar）、摩尔线程（Mthreads）、沐曦（Metax）和燧原（Enflame）的设备。

> 💡 **译注**：HAMi 的切入点其实不是「调度」而是「设备切分」。Kubernetes 原生把 GPU 当成不可分割的整数资源（`nvidia.com/gpu: 1`），一卡只能给一个容器；HAMi 在 device plugin 之上引入虚拟设备与显存配额，让多个 Pod 共享同一张卡，并在容器内做隔离。这解释了为什么它的组件里既有 scheduler 又有 HAMi-Core——前者决定「分给谁」，后者负责「分了之后别越界」。

### 4. Kubernetes AI Toolchain Operator（KAITO）

- [GitHub](https://github.com/kaito-project/kaito)
- 600+ GitHub star，30+ 贡献者
- 首次提交：2023 年 7 月 28 日
- 许可证：MIT
- 原始归属/创建者：Microsoft
- 语言：Go
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/106)；[onboarding issue](https://github.com/cncf/sandbox/issues/298)；[DevStats](https://kaito.devstats.cncf.io/)

从名字就能看出来，KAITO 是一个辅助在 Kubernetes 中运行 AI/ML 负载（模型推理与调优负载）的 operator。

由于它起源于 Azure Kubernetes Service（AKS）团队，项目聚焦于使用这家云厂商的托管 K8s。不过文档里也包含用 AWS EKS 集群安装 KAITO 的说明。

KAITO 实现了基于容器的模型管理，借助一个兼容 OpenAI 的服务器来执行推理调用。项目通过易用的内建配置和（在 Azure 上）自动开通所需 GPU 节点来简化模型部署。在推理运行时上，它支持 *vLLM* 和 Hugging Face 的 *transformers*。

KAITO 的整体架构由两个组件撑起：

KAITO 的两个主要组件 Workspace controller 和 Node provisioner 部署在系统节点上。前者负责处理用户提供的自定义资源、创建用于节点自动开通的 machine CRD，并创建推理或调优所需的工作负载。后者使用（来自 Karpenter 的）machine CRD，请求 Azure Resource Manager 把 GPU 节点加入 AKS 集群。

除推理和微调能力外，KAITO 还提供 RAG（Retrieval-augmented generation，检索增强生成），从[最近的 v0.5.0](https://github.com/kaito-project/kaito/releases/tag/v0.5.0) 版本开始[引入](https://github.com/kaito-project/kaito/issues/734)。

## 服务网格

### 5. Kmesh

- [网站](https://kmesh.net/)；[GitHub](https://github.com/kmesh-net/kmesh)
- 600+ GitHub star，40+ 贡献者
- 首次提交：2022 年 10 月 8 日
- 许可证：Apache 2.0
- 原始归属/创建者：华为
- 语言：Go、C
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/108)；[onboarding issue](https://github.com/cncf/sandbox/issues/132)；[DevStats](https://hami.devstats.cncf.io/)

Kmesh 是一个面向服务网格的高性能数据面，目标是降低代理层的延迟开销、把资源消耗压到最低。为此，它借助 eBPF 实现流量编排，包括动态路由、授权和负载均衡。重要的是，终端用户应用无需任何代码改动就能享受到 Kmesh 带来的优化。

Kmesh 使用 Istio 作为控制面，可以运行在两种模式下：

1. 内核原生（kernel-native）模式，提供完整体验。它把 L4 和 HTTP 流量治理下沉到内核，因此数据不需要经过代理层。
2. 双引擎（dual-engine）模式，适合希望渐进迁移的用户。它增加 Waypoint 来管理 L7 流量。使用这个模式要求以 ambient 模式运行 Istio。

*Kmesh 运行在双引擎模式下。内核原生模式的流程类似，只是不涉及 Waypoint。*

要评估 Kmesh 带来的性能和资源消耗收益，作者在项目文档里提供了[相关说明](https://kmesh.net/docs/performance/)。

### 6. Sermant

- [网站](https://sermant.io/)；[GitHub](https://github.com/sermant-io/Sermant)
- 1300+ GitHub star，约 30 名贡献者
- 首次提交：2021 年 9 月 7 日
- 许可证：Apache 2.0
- 原始归属/创建者：华为
- 语言：Java
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/99)；[onboarding issue](https://github.com/cncf/sandbox/issues/300)；[DevStats](https://sermant.devstats.cncf.io/)

Sermant 是一个无代理（proxyless）服务网格，利用 Java 字节码增强来解决以微服务形式构建的大型 Java 应用（基于 Spring Cloud、Apache Dubbo 等）中的服务治理问题。它提供众多能力，比如动态配置、消息、心跳、服务注册、负载均衡、基于标签的路由、流控、分布式追踪等。

其中一些特性实现在框架层，另一些以插件形式提供。项目文档[列出](https://sermant.io/en/document/plugin/)了按类别划分的现有插件：服务发现与实时配置；限流、降级与可服务性；应用流量路由；应用可观测性。此外还有一份编写新插件的开发者指南。

在架构上，Sermant 由三个主要组件构成：

- *JavaAgent*：对应用做插桩，使其获得服务治理能力；
- *Backend*：连接所有 JavaAgent，并对上报的数据做预处理；
- *Dynamic Configuration Center*：动态更新 JavaAgent 中的配置。这个组件不属于 Sermant 本身，隐含的做法是使用既有的开源方案，比如 ZooKeeper、ServiceComb Kie 或 Nacos。

得益于 Sermant 对 xDS 协议的实现，与 Istio 服务网格集成是可行的。在这种情况下，Sermant 会直接与 Istio 的控制面通信，并取代 Envoy 成为 Istio 用于服务治理的数据面。

## 服务代理

### 7. LoxiLB

- [网站](https://www.loxilb.io/)；[GitHub](https://github.com/loxilb-io/loxilb)
- 约 1700 GitHub star，20+ 贡献者
- 首次提交：2022 年 7 月 1 日
- 许可证：Apache 2.0
- 原始归属/创建者：Netlox
- 语言：Go
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/9)；[onboarding issue](https://github.com/cncf/sandbox/issues/139)；[DevStats](https://loxilb.devstats.cncf.io/)

LoxiLB 是一个功能丰富的 Kubernetes 负载均衡器，目标是做到基础设施无关（即支持本地、公有云和混合云环境）、高性能且可编程。它主要聚焦于充当 service 类型的负载均衡器，但也支持其他场景。项目以 eBPF 作为核心引擎。

LoxiLB 自带基于 Go 的控制面组件、基于 eBPF 的数据面实现、集成的 GoBGP 路由栈、一个 Kubernetes operator（kube-loxilb）以及 Kubernetes ingress 实现。在典型部署里，控制面、数据面与路由栈是这样分工的（原文此处配图未随正文提供）：

LoxiLB 不仅能安装在各种基础设施中，还能与任何 Kubernetes 发行版和 CNI（包括 Flannel、Cilium 和 Calico）配合。它支持 Kubernetes 的双栈以及 NAT64 和 NAT66，并覆盖广泛的协议：TCP、UDP、SCTP、QUIC 等。它的众多特性包括用 eBPF 替代 kube-proxy（为 K8s 提供全集群 mesh）、带快速故障检测的高可用、可扩展的大规模 endpoint 存活探测，以及支持 IPsec/WireGuard 的有状态防火墙。

要开始使用 LoxiLB，你可以按想运行的模式从[多种指南](https://docs.loxilb.io/latest/#getting-started-with-different-k8s-distributions-tools)中选择：外部集群、集群内、服务代理、Kubernetes Ingress、Kubernetes Egress，或完全独立（不用 Kubernetes）。

## 云原生网络

### 8. OVN-Kubernetes

- [网站](https://ovn-kubernetes.io/)；[GitHub](https://github.com/ovn-kubernetes/ovn-kubernetes)
- 900+ GitHub star，约 160 名贡献者
- 首次提交：2016 年 8 月 15 日
- 许可证：Apache 2.0
- 原始归属/创建者：Red Hat
- 语言：Go
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/111)；[onboarding issue](https://github.com/cncf/sandbox/issues/302)；[DevStats](https://ovnkubernetes.devstats.cncf.io/)

OVN-Kubernetes 是一个用于 Kubernetes 集群的 CNI（Container Network Interface）插件，实现了 OVN（Open Virtual Networking）——它是在 Open vSwitch（Open Virtual Switch）之上的抽象层。项目目标是增强 K8s 网络能力，为企业与电信场景提供高级特性。

这些特性包括细粒度的集群出口流量控制、创建第二网络和本地网络（例如用于多归属）、面向混合 Windows/Linux 集群的混合网络（使用 VXLAN 隧道），以及把网络处理任务从 CPU 卸载到网卡。它还通过保持已建立的 TCP 连接存活，为 KubeVirt 管理的虚拟机启用热迁移。完整特性列表可以在[项目文档](https://ovn-kubernetes.io/features/network-security-controls/admin-network-policy/)里找到。

OVN-Kubernetes 支持两种架构不同的部署模式：默认模式（集中式控制面）和 interconnect 模式（分布式控制面）。后者通过 OVN 管理的 GENEVE 隧道把多个 OVN 部署连接起来。

默认模式的架构包括：

- 控制面：ovnkube-master Pod（监听 K8s 对象并把它们翻译成 OVN 逻辑实体）、OVN NBDB 数据库（存储这些逻辑实体）、northd（把实体转换成 OVN 逻辑流）、sbdb（存储这些流）；
- 数据面：ovnkube-node Pod（运行 CNI 可执行文件）、ovn-controller（把 sbdb 中的逻辑流转换成 OpenFlow）、ovs-node Pod（OVS 守护进程与数据库，即虚拟交换机）。

OVN-Kubernetes 是 Red Hat OpenShift Container Platform 的默认 CNI（对上一月发布的 4.19 版本仍然有效），另一个知名采用者是 NVIDIA。

下图把这套控制面到数据面的翻译链路串起来：

{{< figure src="/images/posts/cncf/1266-exploring-cloud-native-projects-in-sandbox-13-arrivals-from-2024-h2/02-ovn-k8s-planes.svg" caption="OVN-Kubernetes 默认模式：K8s 对象经 ovnkube-master 转成 OVN 逻辑实体存入 NBDB，northd 编译成逻辑流写入 sbdb，各节点上的 ovn-controller 再翻译成 OpenFlow 下发给 OVS。" >}}

## 可观测性

### 9. Perses

- [网站](https://perses.dev/)；[GitHub](https://github.com/perses/perses)
- 1400+ GitHub star，50+ 贡献者
- 首次提交：2021 年 1 月 27 日
- 许可证：Apache 2.0
- 原始归属/创建者：Amadeus IT Group
- 语言：Go、TypeScript
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/93)；[onboarding issue](https://github.com/cncf/sandbox/issues/134)；[DevStats](https://perses.devstats.cncf.io/)

Perses 是一个可观测性可视化项目，正在开发一个仪表盘工具，而它的野心不止于此。它的目标是提供一套标准化的仪表盘规范，以改善不同可观测性工具之间的互操作性。

借助 [Perses operator](https://github.com/perses/perses-operator)，你可以轻松把 Perses 仪表盘作为 Kubernetes 中的自定义资源部署。项目还自称对 GitOps 友好，因为它具备在 Git 中管理仪表盘所需的一切：静态校验、可在 CI/CD 流水线中执行操作的 CLI、CI/CD 库，以及（Go 和 CUE 的）SDK。

Perses 能可视化哪些可观测性数据？目前它支持 Prometheus 指标和 Tempo trace。作者计划增加更多数据源，并把日志——特别是存放在 OpenSearch 和 Loki 中的日志——列为主要优先级之一。支持 ClickHouse 作为可观测性后端也在项目路线图上。

Perses 的设计允许你把它当作独立工具使用，或者（通过 npm 包）把面板和仪表盘嵌入其他 UI。项目采用插件式架构，核心插件放在单独的 [GitHub 仓库](https://github.com/perses/plugins)中，另有[指南](https://perses.dev/perses/docs/plugins/creation/)介绍如何按特定需求编写自定义插件。

## 应用定义与镜像构建

### 10. Shipwright

- [网站](https://shipwright.io/)；[GitHub](https://github.com/shipwright-io)
- 700+ GitHub star，50+ 贡献者
- 首次提交：2020 年 2 月 6 日
- 许可证：Apache 2.0
- 原始归属/创建者：Red Hat
- 语言：Go
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/85)；[onboarding issue](https://github.com/cncf/sandbox/issues/131)；[DevStats](https://shipwrightcncf.devstats.cncf.io/)

Shipwright 是一个在 Kubernetes 上借助既有工具构建容器镜像的框架。项目主张用一份简单的 YAML 配置（通过 CRD）描述「用哪些工具构建哪些应用」。

基本上，使用 Shipwright 你需要：

1. 定义你要构建什么：镜像的来源（Git 仓库或 OCI 制品、Dockerfile 等）、所需的卷、推送产物镜像的容器仓库，等等。你还可以为新生成的镜像启用漏洞扫描。
2. 定义你如何构建，也就是用哪个工具。Shipwright 支持以下 builder：Buildah、BuildKit（来自 Docker）、Buildpacks、Kaniko、ko 和 S2I（来自 OpenShift 的 Source-To-Image）。每种后端都有各自的特性和限制。你可以（直接或通过 Kubernetes ConfigMap 和 Secret）为每次构建指定相关取值来控制构建过程。
3. 运行构建过程。借助 triggers，它也可以是事件驱动的。特别是你可以响应 GitHub Webhook 的事件，或者监听 Tekton Pipeline。

一切都发生在 Kubernetes 中，因此整个工作流由[一个 Kubernetes operator](https://github.com/shipwright-io/operator) 管理。项目还有一个 CLI 工具，可作为独立二进制使用，也可作为 kubectl 插件使用。

在可观测性方面，Shipwright 暴露了若干 Prometheus 指标——比如总构建数和构建耗时——并支持 *pprof* 性能分析模式。

## 自动化与配置

### 11. KusionStack

- [网站](https://kusionstack.io/)；[GitHub](https://github.com/KusionStack)
- 约 1500 GitHub star，30+ 贡献者
- 首次提交：2022 年 5 月 16 日
- 许可证：Apache 2.0
- 原始归属/创建者：蚂蚁集团
- 语言：Go
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/83)；[onboarding issue](https://github.com/cncf/sandbox/issues/295)；[DevStats](https://kusionstack.devstats.cncf.io/)

KusionStack 提供一组面向内部开发者平台（IDP）的工具。它的核心是一个名叫 [**Kusion**](https://github.com/KusionStack/kusion) 的平台编排器。它是声明式、意图驱动的，围绕一份统一的规格展开：开发者在这份规格里定义工作负载以及应用部署所需的全部依赖。剩下的都由 Kusion 负责，确保应用跑起来。

这个魔法是怎么发生的？你需要平台工程师编写所谓的 Kusion 模块。这些模块是项目的基础构件，实现对开发者屏蔽、而应用所需的基础设施，比如数据库、网络服务等。每个模块可以由一个或多个 Kubernetes 或 Terraform 资源组成。

最初，与 Kusion 交互只能通过 CLI 工具；但从最近的 v0.14.0 版本（2025 年 1 月）开始，项目引入了 Kusion Server，提供开发者门户和用于管理 Kusion 对象的 RESTful API。此外，这个 Web UI 还能可视化应用资源的拓扑。

KusionStack 其他值得注意的工具是 Karpor 和 Kuperator。[**Karpor**](https://github.com/KusionStack/karpor) 的 GitHub star 甚至超过主仓库 Kusion，它是一个 Kubernetes Web UI，聚焦三大特性：

1. 搜索：强大的 SQL 风格查询，可以从多集群环境中快速选出你需要的任意 Kubernetes 资源。
2. Kubernetes 资源洞察：展示现存问题\*和交互式拓扑视图的仪表盘。
3. AI：基于 GenAI 对现存问题给出解释。

*\* Karpor 目前展示的所有上述问题都依赖* *kubeadit* *工具的输出。不过作者[正在考虑](https://github.com/KusionStack/karpor/issues/454)为这项功能增加其他工具（比如 Trivy、Kubescape 和 Falco）。*

最后，[**Kuperator**](https://github.com/KusionStack/kuperator) 是一组工作负载与 operator，「旨在弥合平台开发与 Kubernetes 之间的鸿沟」。它们包含用于工作负载生命周期管理、向满足特定条件的 Pod 注入特定配置、对一批 Pod 执行一次性运维任务等的控制器。

## 容器运行时

### 12. youki

- [网站](https://youki-dev.github.io/youki/)；[GitHub](https://github.com/youki-dev/youki)
- 约 6800 GitHub star，约 130 名贡献者
- 首次提交：2021 年 3 月 27 日
- 许可证：Apache 2.0
- 原始归属/创建者：Toru Komatsu（个人）
- 语言：Rust
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/103)；[onboarding issue](https://github.com/cncf/sandbox/issues/297)；[DevStats](https://youki.devstats.cncf.io/)

你有没有想过用 Rust 写的容器运行时？youki 正是。它最初只是一个探索容器运行时的业余项目，最终成长为一次重要的社区协作（看看上面那些亮眼的 GitHub 数据就知道）。正如作者强调的，由于速度快、内存占用小，youki 可以成为资源受限环境的好选择。

youki 是一个符合 OCI 规范的*低级*运行时，可以直接用来创建、启动和运行容器。不过，把它与更高级的运行时（比如 Docker 或 Podman）结合使用会更方便。关于 youki 还有些其他事实：

- 它可以工作在 rootless 模式下。
- 目前它只能在 Linux 上工作。通过引入虚拟化可以在其他平台上使用，项目也提供了现成的 Vagrantfile 用于 Vagrant 虚拟机环境。
- 它支持 WebAssembly，也就是说你可以构建一个包含 WebAssembly 模块的容器镜像，然后用 youki 运行这个容器。

## 云原生存储

### 13. OpenEBS

- [网站](https://openebs.io/)；[GitHub](https://github.com/openebs/openebs)
- 约 9400 GitHub star，200+ 贡献者
- 首次提交：2016 年 8 月 1 日
- 许可证：Apache 2.0
- 原始归属/创建者：MayaData（2021 年被 DataCore 收购）
- 语言：Rust、Go
- CNCF Sandbox：[sandbox 申请](https://github.com/cncf/sandbox/issues/104)；[onboarding issue](https://github.com/cncf/sandbox/issues/299)；[DevStats](https://openebs.devstats.cncf.io/)

OpenEBS 是一个面向 Kubernetes 工作负载的持久化存储方案。它（重新）加入 CNCF Sandbox 的经历很独特：

- 最初，OpenEBS 于 2019 年被 CNCF 接纳为 Sandbox 项目。
- 然而在 2023 年，由于活跃度不足，有人[公开提出](https://github.com/cncf/toc/issues/1051)归档该项目。2024 年 2 月，它确实被归档了。
- 不久之后，OpenEBS 背后的团队[引入](https://github.com/openebs/openebs/issues/3701)了大量改动，为项目重新提交 Sandbox 铺路。2024 年 10 月，它被取消归档，再次成为 Sandbox 项目。

OpenEBS 在 Kubernetes 中与其他工具的关系可以这样理解：

这里的角色是：

- OpenEBS Control Plane 管理 K8s worker 节点上可用的数据引擎和存储，与 CSI 及其他工具交互来管理卷的生命周期、制作快照、执行扩容等。
- OpenEBS Data Engines 由 Kubernetes 有状态工作负载使用，在底层持久化存储上执行读写操作。

在存储方面，OpenEBS 支持两种类型：

- 本地存储。受限于卷所在的节点，开销极小。这一类型有多种实现：Hostpath、ZFS、LVM、Rawfile。
- 复制存储。跨多个节点（同步）复制数据，只有一种实现：Mayastor。

除 Local PV Hostpath 之外，上述所有实现都以 CSI（Container Storage Interface）驱动的形式提供。

Mayastor 用 Rust 编写，由于复杂度高，是 OpenEBS 中开发最活跃的部分。它只在 ReadWriteOnce 访问模式下工作，支持文件系统和块卷模式，以及以下文件系统：ext4、btrfs 和 xfs。它还支持卷扩容、备份、快照和监控（暴露 Prometheus 指标）。Mayastor 提供一个 kubectl 插件用于查看和管理其资源。

## 后记

再次可以看到，加入 CNCF 的多数项目都有 2–3 年历史。例外是 OVN-Kubernetes（始于 2016 年）、OpenEBS（同为 2016 年，但我们已经解释过为什么这个案例独特）和 Cartography（2019 年）。几乎一半的项目（13 个中的 6 个）源自亚洲的公司或个人（中国、韩国和日本）。

这一次，AI/ML 在新加入项目的热门类别中格外亮眼，这完全合理，因为云原生领域出现了越来越多这类负载。这一批 Sandbox 项目中，与网络相关的工具也很显眼。

至于所使用的编程语言，Go 仍然占主导，紧随其后的是少量但稳定存在的 Rust，以及一个例外（Java）。许可证表现出更高的一致性：13 个项目中有 12 个选择了 Apache 2.0。

## 附：本系列的其他文章

- [第 1 篇：2023 上半年的 13 个新成员](https://blog.palark.com/cncf-sandbox-2023-h1/)：Inspektor Gadget、Headlamp、Kepler、SlimToolkit、SOPS、Clusternet、Eraser、PipeCD、Microcks、kpt、Xline、HwameiStor 和 KubeClipper。
- [第 2 篇：2023 下半年的 12 个新成员](https://blog.palark.com/cncf-sandbox-2023-h2/)：Logging operator、K8sGPT、kcp、KubeStellar、Copa、Kanister、KCL、Easegress、Kuasar、krkn、kube-burner 和 Spiderpool。
- [第 3 篇：2024 上半年的 14 个新成员](https://blog.palark.com/cncf-sandbox-2024-h1/)：Radius、Stacker、Score、Bank-Vaults、TrestleGRC、bpfman、Koordinator、KubeSlice、Atlantis、Kubean、Connect、Kairos、Kuadrant 和 openGemini。

---

## 总结

- **Sandbox 是观察技术热度的窗口**：这一批里 AI/ML 和网络各占一头，前者反映工作负载变化，后者反映 Kubernetes 网络仍在被反复重做（eBPF、OVN、无代理网格三条路线并存）。
- **看一个项目的成熟度，先看它的原始归属**：这一批里 Red Hat、华为、微软、蚂蚁、Lyft 各出一到两个项目，意味着它们背后都有真实的生产负载在喂养，而不是纯粹的概念验证。
- **语言分布比分类更能说明问题**：Go 是云原生控制面的默认语言，Rust 集中在需要极致性能或内存控制的位置（youki 的容器运行时、Mayastor 的存储引擎）。
- **归档不是终点**：OpenEBS 从归档到重新激活只用了一年，说明 CNCF 的归档机制更像「冷却」而不是「判死」，项目的生死取决于是否有团队持续投入。
- 一句话概括：13 个项目、10 个分类、12 个 Apache 2.0，这份清单的价值不在于「哪些新」，而在于「哪些方向正在被重新发明」。
