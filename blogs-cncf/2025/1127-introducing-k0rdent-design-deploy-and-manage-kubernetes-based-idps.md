# k0rdent 登场：设计、部署并管理基于 Kubernetes 的内部开发者平台

> 原文标题：Introducing k0rdent: Design, Deploy, and Manage Kubernetes-based IDPs
> 原文链接：https://www.cncf.io/blog/2025/02/24/introducing-k0rdent-design-deploy-and-manage-kubernetes-based-idps/
> 发布日期：2025-02-24

---

## 核心要点

- k0rdent 是一个 **Kubernetes 原生的分布式容器管理环境（DCME, Distributed Container Management Environment）**，定位为「超级控制平面」，用模板驱动的方式集中管理跨 on-prem、公有云、混合云与边缘的集群与服务生命周期。
- 它由三部分组成：**KCM**（k0rdent Cluster Manager，管集群 CRUD 与生命周期）、**KSM**（k0rdent State Manager，管 beach-head 服务与策略，当前内嵌在 KCM 中，基于 Project Sveltos）、**KOF**（k0rdent Observability & FinOps，管监控、日志、事件与成本）。
- 已测试的基础设施覆盖 **AWS EC2、AWS EKS、Azure Compute、Azure AKS、vSphere、OpenStack**，并可扩展支持其他公有云与自定义 provider。
- 核心卖点是**收敛 ClusterAPI 的复杂度**：原生手写 CAPI 配置一个集群需要 **200–400 行 YAML**，k0rdent 模板只需 **5–10 行**；同时由 Mirantis 锁定并验证 CAPI、infrastructure provider、k0smotron 的版本组合。
- add-on 编排没有走 CAPI 自带的 CAAPH（仅为参考实现、未达生产可用），而是用已在数千个生产集群验证过的 **Sveltos**，支持策略驱动的集群配置与合规管理。
- 与 ClusterClass 相比，k0rdent 模板多出四项能力：**按组批量升级集群**、**禁止原地升级**、**模板可在管理集群命名空间创建任意 k8s 对象**、**模板升级链与审批流程**；dry-run 则是未来能力。

## 导读

平台工程团队今天面对的核心矛盾是：Kubernetes 已经是事实标准，但当集群数量从个位数涨到几十上百、且横跨多个云和 on-prem 时，管理方式仍然是「每家云一套 API、一套 CLI、一套脚本」。这篇文章介绍 Mirantis 开源的 k0rdent，它给出的答案是把自己做成一个「集群的集群」控制平面——用 Helm 模板把「一个可用的 Kubernetes 集群 + 跑在上面的一组基础服务」封装成可复用的单元，再用 ClusterAPI 这样的上游标准把它真正创建出来。文章前两节讲痛点与定位，后半部分是一份相当坦率的对比：k0rdent 相对于裸用 CAPI 到底省了什么、相对于 ClusterClass 又多做了什么。需要提醒的是，这是项目方的自述，性能与规模结论应由你自己的环境验证；但其中的几个具体数字（200–400 行 vs 5–10 行 YAML、CAAPH 只是参考实现）是可以直接用来评估替代成本的。

---

### 今天的挑战

Kubernetes 已是容器编排的事实标准，但高效地管理一整套基础设施仍然是显著难题。缺少标准化做法的情况下，大多数要构建内部开发者平台（Internal Developer Portal, IDP）的组织都会遇到**配置与策略不一致、运维开销高、升级复杂**，进而在多云与混合云环境中带来低效、高成本以及安全与合规风险。

最大的障碍之一是**跨云厂商与 on-prem 环境的集群供给方式不一致**。每个云平台（AWS、Azure、GCP）都有自己的专有 API 与工具，导致工作流割裂，而且往往需要雇佣多个专职专家。标准化的缺失进一步加剧了**配置漂移与运维复杂度**。

团队依赖 Terraform、各家云 CLI 或自定义脚本来供给和维护集群，使自动化变得困难，也提高了人为错误的风险。**升级与扩缩容变得笨重**，需要仔细协调以避免停机。另一个关键挑战是**缺少对 GitOps 友好的工作流**：没有声明式做法，基础设施漂移就会成为问题，跨多个环境维持集群配置也很困难。团队还要面对**高昂的运维成本**——他们必须维护云厂商专属的 IaC（infrastructure as code）模块，同时手动排查集群故障。

此外，Kubernetes 缺少**用于管理集群的内置 API**，团队只能依赖外部工具，而无法使用 Kubernetes 原生命令。当务之急是用一种 **Kubernetes 原生、声明式的方法**来解决这些问题——它能与 GitOps 工作流无缝集成、支持自助式供给，并自动完成升级与扩缩容。

### k0rdent 登场

k0rdent 是一个 **Kubernetes 原生的分布式容器管理环境（DCME）**，目标是帮助平台工程师在超大规模下管理基础设施。它建立在 Kubernetes 的**成熟度、稳定性与广泛采用**之上，并借助**社区驱动的标准**来降低采用风险。作为一个**「超级控制平面」**，它为跨 on-prem、公有云和混合环境的 Kubernetes 集群与服务提供**集中式、模板驱动的生命周期管理**。通过提供**可重复、安全且标准化**的做法，k0rdent 让团队可以组合出支持复杂现代工作负载的**内部开发者平台（IDP）**，同时保证一致性与可靠性。

k0rdent 的内核是 Kubernetes 原生：它利用 Cluster API 这类组件在任意 provider 上编排基础设施，同时保留平台工程师所需要的开放性、灵活性与控制力。

k0rdent 已针对 AWS EC2、AWS EKS、Azure Compute、Azure AKS、vSphere 和 OpenStack 做过测试（目前到此为止！），并且可以方便地扩展以支持其他公有云与自定义 provider。它提供模块化的、基于 Helm 的模板系统，让基础设施与服务的供给标准化与自动化变得容易——无论是传统云应用，还是下一波 AI 驱动的工作负载。

下图展示了 k0rdent 的分层结构：上层是模板与自助服务，中层是管理集群里的 KCM / KSM / KOF，底层通过未经修改的上游 CAPI 与 provider 落到异构基础设施。

{{< figure src="/images/posts/cncf/1127-introducing-k0rdent-design-deploy-and-manage-kubernetes-based-idps/01-architecture.svg"
    caption="k0rdent 的四层结构：Helm 模板层定义「要什么」，管理集群（mothership）里的 KCM/KSM/KOF 负责编排，Cluster API 与基础设施 provider 负责实际的集群创建，最终落地为跨云与 on-prem 的 workload 集群。" >}}

**k0rdent 由以下部分组成：**

[**k0rdent Cluster Manager（KCM）**](https://github.com/k0rdent/kcm)

负责 Kubernetes 集群的**部署、配置、更新与生命周期管理**。KCM 简化了**CRUD（Create、Read、Update、Delete）操作**，确保集群在多云与混合云环境中保持一致且处于最新状态。

**k0rdent State Manager（KSM）**

负责 **beach-head 服务、策略以及 Kubernetes API 配置的安装与生命周期**。KSM 目前集成在 KCM 内部，未来预计会演进为独立组件。它借助 **Project Sveltos** 增强能力，实现**策略驱动的集群配置**与合规管理。

> 💡 **译注**：「beach-head service」是 k0rdent 文档里的关键概念，直译「滩头阵地服务」并不直观。它指的是集群刚创建出来、业务负载还没上去时就必须装好的那批基础组件——CNI、CSI、Ingress、证书管理、策略引擎、监控 agent 等。类比军事术语：先建立滩头阵地，后续部队（业务应用）才能登陆。这也解释了为什么 KSM 要单独存在：KCM 只保证「集群存在且健康」，KSM 保证「集群一诞生就带着正确的基础配置」，而后者恰恰是从「能跑」到「能交付」之间最容易失控的一环。

[**k0rdent Observability & FinOps（KOF）**](https://github.com/k0rdent/kof)

为 Kubernetes 集群和 beach-head 服务提供**实时监控、日志管理与事件追踪**。KOF 保证运行时的可见性，帮助团队**优化资源使用、控制云成本**，与 **FinOps 最佳实践**保持一致。

k0rdent 的架构遵循基于 Kubernetes 原则的[声明式](https://docs.k0rdent.io/v0.1.0/k0rdent-architecture/#terms-and-clarification)集群管理方式。这种模块化、可扩展的架构提供了一套可重复的模板驱动方案，用来与 Cluster API（CAPI）等其他 Kubernetes 组件交互。

**该架构的关键原则包括：**

- 沿用 Kubernetes 的核心原则
- 高度对齐但松耦合的架构
- 可插拔、可扩展的架构
- 模板驱动以实现可重复性
- 标准驱动的 API
- 复用未经修改的上游组件（例如 CAPI）
- 支持在下游集成自定义组件

**k0rdent 让组织能够：**

- 在任意地点部署 Kubernetes——on-prem、公有云、托管服务或边缘——并保持一致的自动化与策略执行。
- 供给并管理运行应用所需的核心服务，做到一致、可重复、自动化，同时把必要的控制与合规纳入考量。
- 提供自助式、可组合的基础设施——让平台团队可以构建贴合具体工作负载的灵活 IDP，而不必反复重造轮子。
- 无缝扩展现代工作负载，例如 AI 与 ML 负载——用模板化方式覆盖 MLOps 及其他工作负载在分布式基础设施上的需求。
- 大规模执行安全与合规——通过集中式治理、声明式自动化和开源透明度。

借助 k0rdent，组织可以收获**基础设施无关性**、**自动化集群管理**与**降低的运维复杂度**。它支持**声明式的供给、扩缩容与升级**，同时保证多环境间的一致性。归根结底，**k0rdent 简化了 Kubernetes 管理、增强了自动化、消除了手动供给带来的头痛**。如果你在规模化运行 Kubernetes，**k0rdent 是提升效率与一致性的必备工具**。

### 立即上手 k0rdent

用我们的[**分步 QuickStart 指南**](https://docs.k0rdent.io/latest/guide-to-quickstarts/)和[**管理与运维指南**](https://docs.k0rdent.io/head/admin-installation/)快速开始使用 [**k0rdent**](https://github.com/k0rdent/k0rdent)。这些资源能帮你尽快跑起来。更想直接看代码？访问 GitHub 上的 k0rdent 项目去探索和贡献。

### k0rdent 与 ClusterAPI 的对比

**化解 ClusterAPI 的复杂度**

用 ClusterAPI（CAPI）创建一个 Kubernetes 集群通常需要 200–400 行 YAML，学习曲线陡峭，对新人格外不友好。有经验的用户可能随时间推移觉得容易些，但 CAPI 的上手确实是挑战。

***k0rdent 如何帮忙：*** 不用写大量 YAML 配置，k0rdent 提供现成模板，只需 5–10 行 YAML 做定制。这让部署集群显著变简单，同时用户仍可以查看并学习底层模板与生成的 CAPI 对象。

下图对比了两条路径在 YAML 体量、组件依赖、版本兼容、add-on 管理与升级范围上的差异。

{{< figure src="/images/posts/cncf/1127-introducing-k0rdent-design-deploy-and-manage-kubernetes-based-idps/02-capi-vs-k0rdent.svg"
    caption="同一个 CAPI 集群，裸写配置需要 200–400 行 YAML 并自行拼装 CAPI / CAPX / k0smotron 的版本组合；k0rdent 用 5–10 行模板定制，并把版本兼容性与 add-on 编排接管过来。" >}}

#### **管理 CAPI 的多组件复杂度**

CAPI 不是一个独立系统——它需要把 CAPI 本身、基础设施 provider（CAPX）以及 k0smotron 这类附加工具集成在一起。手动管理这些组件很复杂：不同版本之间可能兼容也可能不兼容，而针对所有组件的兼容性测试又很少。

***k0rdent 如何帮忙：*** k0rdent 锁定所有必需组件的已测试版本，确保兼容性与稳定性。用户可以放心部署 Kubernetes 集群，不必担心版本不匹配或集成排障——一切都已由 Mirantis 验证与测试过。

#### **超越 CAPI：用 Sveltos 增强 add-on 管理**

虽然 CAPI 的 CAAPH 能在集群上安装 Helm chart，但它很初级、并非生产可用——只是 ClusterAPI 的 Add-on Orchestration 提案的一个参考实现。

***k0rdent 如何帮忙：*** k0rdent 采用 Sveltos，它已经与 CAPI 集成，并在数千个生产集群中经过实战检验。它简化了基于策略的 add-on 编排，同时扩展了 CAPI 的能力。

#### **内置分布式可观测性**

k0rdent 内置 observability 栈，同时监控管理集群（mothership）与工作负载集群（child clusters），保证整条基础设施链路的可见性。

**简而言之：k0rdent 消除了 CAPI 的复杂度、保证组件兼容性、用 Sveltos 增强了 add-on 管理，并提供内置可观测性——全部集成在一个生产可用、精简的平台里。**

社区里还会冒出的另一个问题是：为什么用模板而不是 ClusterClass？下面是两者的对比表：

|  |  |  |
| --- | --- | --- |
|  | k0rdent 模板 | ClusterClass |
| 带模板引擎的集中式集群模板 | ✅ Helm | ✅ JSON Patches |
| 变量系统与自定义变量 | ✅ | ✅ |
| 单独更新集群 | ✅ | ✅ |
| 按组批量更新多个集群 | ✅ | ❌ |
| 防止原地升级（ClusterClass 中的一次改动可能对大量集群造成破坏性影响） | ✅ | ❌ |
| 模板可以在管理集群的命名空间里创建任意 k8s 对象（对有 VPN、可观测性、GitOps 等需求的工具很有用） | ✅ | ❌ |
| 可选择在集群内部署哪些 Helm chart / 服务（创建集群时我想选择该集群里应存在哪些 Helm chart） | ✅ | 🟧（只能通过 cluster label） |
| 模板在用于特定集群前的审批流程 | ✅ | ❌ |
| 模板升级链（强制要求先从 Template-v1.1 升到 Template-v1.2，再升 Template-v2.0） | ✅ | ❌ |
| 升级 / 变更 dry-run | 🕐（未来能力） | 🟧（「topology plan」将被移除） |

> 💡 **译注**：为什么「禁止原地升级」这一行值得单独看？ClusterClass 的设计是「一个 ClusterClass 对象被几十个集群引用」，对它做一次字段修改会瞬间作用到所有引用它的集群——这在多租户平台上等于一次不可回滚的批量变更。k0rdent 用「模板版本 + 升级链 + 审批」把这个动作拆成可控的步骤：新版本先发布、先审批、再按组灰度。代价是流程变长，收益是爆炸半径变小。评估这类平台时，这一条通常比「支持几个 provider」更能决定它能不能进生产。

### k0rdent 在 CNCF 生态中的位置

Cloud Native Computing Foundation（CNCF）长期处在培育云原生生态开源创新的最前沿。与这一使命一致，**k0rdent** 的推出标志着 Kubernetes 原生分布式容器管理的一次重要进展。

k0rdent 的一个显著特点是对开源原则的坚持。作为 **100% 开源**的项目，它保证平台工程师可以灵活地定制与扩展平台以满足组织特定需求，不受厂商锁定的束缚。这种开放性促成一个协作型社区，让最佳实践与创新得以共享，加速云原生技术的演进。

### 加入 k0rdent 社区

今天的平台工程师面临越来越多的要求——但他们不必独自应对。**k0rdent 是 100% 开源、社区驱动**的项目，提供高效管理分布式基础设施所需的**灵活性、工具与生态**。

k0rdent 由一支**由热情开发者组成的国际化团队**构建，依靠协作成长。我们欢迎贡献与想法，来扩展和改进这个项目。

**参与方式：**

⭐️ 给 [**k0rdent**](https://github.com/k0rdent/k0rdent) 项目点个 star 以表支持
✅ 探索 [k0rdent 社区仓库](https://github.com/k0rdent/community)
✅ 加入 [**CNCF Community Slack**](http://slack.cncf.io/) 上的 **#k0rdent** 频道（先注册 CNCF Slack，再加入 #k0rdent）
✅ 通过[**社区邀请表单**](https://forms.gle/EDwvAH11fsKmrar78)报名参加 Team k0rdent 的**定期 Office Hours**

成为这场运动的一部分——让我们一起构建 **Kubernetes 原生基础设施**的未来！

## 总结

- **它解决的问题是「集群的集群」**：当集群数量、云厂商数量、环境数量同时增长时，真正的成本不在创建单个集群，而在保证所有集群的配置、版本与策略一致；k0rdent 用一个管理集群统一编排，把这件事变成模板实例化。
- **三层组件分工清晰**：KCM 管集群本身，KSM 管集群一诞生就要有的基础服务与策略，KOF 管运行后的可见性与成本。KSM 当前内嵌在 KCM 中、未来独立，是评估时需要注意的演进点。
- **两个关键数字**：原生 CAPI 配一个集群 200–400 行 YAML，k0rdent 模板 5–10 行；这个差距主要来自「把哪些东西预先封装好」，而不是协议或能力上的差异。
- **技术选型上的两处「不重复造轮子」**：基础设施编排直接用未经修改的上游 CAPI，add-on 编排用 Sveltos 而不用 CAPI 自带、仅作参考实现的 CAAPH——这降低了「被上游甩开」的风险。
- **模板 vs ClusterClass 的本质差异在变更控制**：批量升级、禁止原地升级、升级链、审批流程，全都指向同一个目标——缩小一次错误变更的爆炸半径；dry-run 尚未实现，是当前的空白点。
- **需要自己验证的部分**：文中「已测试」「已验证并在数千生产集群使用」均来自项目方叙述，规模上限、KOF 的成本核算准确度、跨云 provider 的成熟度，都应在自己的环境里实测。

一句话概括：k0rdent 把「管理很多个 Kubernetes 集群」这件事，重构成了「用模板实例化很多个 Kubernetes 集群」，其价值与风险都集中在那层模板抽象上。
