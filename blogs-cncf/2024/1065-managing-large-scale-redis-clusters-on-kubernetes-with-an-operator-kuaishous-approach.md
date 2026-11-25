# 用 Operator 在 Kubernetes 上管理大规模 Redis 集群——快手的方法

> 原文标题：Managing large-scale Redis clusters on Kubernetes with an operator – Kuaishou’s approach
> 原文链接：https://www.cncf.io/blog/2024/12/17/managing-large-scale-redis-clusters-on-kubernetes-with-an-operator-kuaishous-approach/
> 发布日期：2024-12-17

---

## 核心要点

- 快手单个 Redis 集群可超过 1 万个 Pod，超出单个 Kubernetes 集群承载能力，因此必须跨多个 K8s 集群部署，并靠联邦层对用户隐藏复杂度。
- 选型结论是 KubeBlocks：它的 Addon 机制允许用 API 描述数据库的 Day-1 / Day-2 行为，从而把快手自研的 Server + Sentinel + Proxy 架构原样搬进 Operator。
- KubeBlocks 的分层 CRD（Cluster → Component / Shard → InstanceSet）是把 Controller 拆到联邦集群与成员集群分别部署的前提，单体 Operator 做不到这一点。
- 快手向社区贡献了多个 PR：同 InstanceSet 内 Pod 差异化配置、按指定 ordinal 下线 Pod、控制升级并发，以及给 InstanceSet 增加 `Ordinals` 字段以支持跨集群实例唯一编号。
- 容器化 Redis 的性能差异普遍在 10% 以内，多数场景可忽略；真正需要额外投入的是稳定性兜底与运维职责划分。
- 稳定性靠两层防护：用 Admission Webhook 拦截非法变更，再用自研的 `kube-shield` 做跨集群、跨可用区的变更管控。

## 导读

状态服务能不能跑在 Kubernetes 上，争论了很多年，但答案往往取决于规模——小集群里「能跑」就够了，到了快手这种量级，问题变成「怎么在几十个 K8s 集群上编排一个逻辑上唯一的 Redis 集群」。这篇文章记录了快手把 Redis 从物理机迁到云原生的完整技术决策：先是拆解出三条硬需求（分层 Pod 管理、生命周期一致性、动态拓扑感知），再说明为什么现成开源 Operator 都不满足，最后落到 KubeBlocks 的分层 CRD 如何让联邦部署成为可能。对正在评估「自研 Operator 还是选型」的平台团队，这篇提供了少见的、带具体数字和社区贡献记录的参考样本。

---

> 原文作者：Yuxing Liu

作为一款流行的短视频应用，快手高度依赖 Redis 为用户提供低延迟响应。由于运行在私有云基础设施上，要在尽量少的人工干预下自动化管理大规模 Redis 集群，是一个相当大的挑战。一个看起来很有前途的方案浮现出来：用 Operator 让 Redis 跑在 Kubernetes 上。

把应用、Nginx 这类无状态服务容器化如今已是标准做法，但把数据库、Redis 这类有状态服务跑在 Kubernetes 上仍然存在争议。基于快手把 Redis 从物理机改造为云原生方案的经验，本文探讨用 KubeBlocks Operator 在 Kubernetes 上管理有状态服务的方案与关键考量。

## 背景

随着技术演进，快手的基础设施正在向云原生技术栈转型。基础设施团队向下交付容器与 Kubernetes，供应用与 PaaS 体系使用。快手内部的无状态服务几乎已全面采用 Kubernetes，但走向云原生有状态服务的路上还存在若干挑战。

以 Redis 为例，它是快手使用最广泛的有状态服务之一，特点是规模极其庞大。在这个体量上，哪怕节省一点点成本，也能给公司带来可观的财务收益。在长期规划中，快手认识到了把 Redis 跑在 Kubernetes 上的巨大潜力，尤其是在通过提升资源利用率来优化成本方面。本文分享快手把 Redis 迁移到 Kubernetes 的经验，涵盖方案、遇到的挑战以及对应的解决策略。

> 💡 **译注**：为什么成本优化会成为迁移的首要动机？私有云里的 Redis 跑在物理机上，资源池是按业务线切分的，每个池子都要留容量余量，合起来浪费惊人。把 Redis 挪进 Kubernetes 后可以把多个小资源池合并成一个大池统一调度，还能让应用和 Redis 混部——这两件事在有状态服务留在物理机上时都做不到，所以收益不是「少几台机器」，而是「资源池的粒度变了」。

## 快手是如何在 Kubernetes 上运行 Redis 的？

### Redis 部署架构

为了满足灵活的分片管理，并支持热点迁移与隔离，快手采用水平分片 + 主从高可用的 Redis 架构，由三个组件构成：Server、Sentinel 和 Proxy。

### 分析：快手需要一个什么样的 Redis Operator？

**第一，Redis Pod 管理需要分层**

Redis Pod 的管理要分两层处理：第一层管理多个分片，第二层管理单个分片内的多个副本。它必须支持分片数量的动态伸缩，以及每个分片内副本数量的动态伸缩，以适应不同的工作负载与使用场景。

这意味着在 Operator 的实现中，一个工作负载（例如 StatefulSet）用来管理每个分片内的多个副本；在此之上还需要再构建一层（某个 CRD 对象），以便在整个 Redis 集群层面管理多个分片。

**第二，在故障与 Day-2 运维中保证数据一致性与可靠性**

在分片或副本的生命周期变更过程中，必须保证数据一致性与可靠性。例如分片扩缩容需要做数据再均衡，而分片内实例扩缩容可能需要备份与恢复数据。

因此，Operator 必须支持分片级与副本级两种粒度的生命周期钩子，以便在不同生命周期阶段执行自定义的数据管理操作。

**第三，拓扑感知以支持服务发现与金丝雀发布**

单个分片内多个 Redis Pod 之间的拓扑，可能因为高可用切换、升级或扩缩容等事件而动态变化。服务发现以及金丝雀发布这类能力，都依赖实时的拓扑信息。

为达成这一点，Operator 必须支持动态拓扑感知——引入角色探测（role detection）与角色标注（role labeling）能力，从而基于动态拓扑实现服务发现与金丝雀发布。

这些需求超出了现有任何开源 Redis Operator 的能力范围，通常需要开发一个高度复杂的 Kubernetes Operator 才能满足。然而，对大多数平台团队来说，从零构建一个 API 设计良好且稳定的 Operator 是令人望而生畏的：它既要求 Kubernetes 与数据库两方面的专业能力，还需要大量真实环境测试。

### KubeBlocks 方案进入我们的视野

在评估了若干方案之后，**KubeBlocks** 作为一个开源的 Kubernetes 数据库 Operator 引起了我们的注意。KubeBlocks 的独特之处在于可扩展性：它提供 **Addon 机制**，允许你用它的 API 描述一个数据库的 Day-1 与 Day-2 特性与行为，从而在 Kubernetes 上实现完整的生命周期管理。正如其官网所述，KubeBlocks 的愿景是「Run any database on Kubernetes」。这种灵活性让我们能够定制 KubeBlocks Redis Addon，去匹配快手内部的 Redis 集群部署架构。

KubeBlocks 的 API 设计也与我们对 Redis 集群管理的要求高度契合：

**1. InstanceSet：一个比 StatefulSet 更强大的工作负载**

**InstanceSet** 是 KubeBlocks 内部用来替代 StatefulSet 的工作负载，专为管理数据库 Pod 而设计。与 StatefulSet 一样，InstanceSet 支持管理多个 Pod（称为 Instance）。关键差异在于，InstanceSet 能够跟踪每个数据库 Pod 的 **Role**（例如 primary、secondary）。针对不同的数据库（KubeBlocks 支持多种类型），KubeBlocks 允许自定义 Pod 角色、角色探测方法，以及金丝雀升级时基于角色的升级顺序。InstanceSet Controller 会在运行时动态探测角色变化，并把角色信息作为 label 更新到 Pod 的 metadata 中，从而支持基于角色的 Service selector。

StatefulSet 会给每个实例分配一个全局有序、递增的标识符。这套机制提供了稳定的网络与存储身份，集群内的拓扑关系依赖这些标识符来维持。然而，由于拓扑在运行时是动态变化的，StatefulSet 提供的固定标识符可能无法满足需求。例如 StatefulSet 的标识符不能出现空洞，也不允许删除中间的标识符。

快手的平台团队向 KubeBlocks 社区贡献了多个 PR，包括：允许同一个 InstanceSet 内的 Pod 拥有不同配置、支持下线特定 ordinal 的 Pod（而不必先下线 ordinal 更大的 Pod）、以及控制升级并发度。这些改进让 InstanceSet 更适应快手在生产环境中管理大规模 Redis 集群的要求。

**2. 分层的 CRD 与 Controller 设计：Component 与 Cluster 对象**

KubeBlocks 利用多层次的 CRD 结构——**Component**、**Cluster**——来管理数据库集群的复杂拓扑。这个设计与快手的 Redis 集群部署架构完美契合：

- **Component**：代表 Redis 集群内的一组 Pod。例如 Proxy Pod 构成一个 Component，Sentinel Pod 构成另一个 Component，Redis-Server Pod 则被组织成一个或多个 Component，每个对应一个 Shard。Component 的数量会随 Shard 数量动态变化。

⛱️ **Shard**：一种特殊的 Component，用于定义可水平扩展数据库的分片行为。每个 Shard 共享相同的配置。以快手的 Redis Cluster 为例，每个 Shard（Component）由一个主 Pod 和一个副本 Pod 组成。扩容就是新增一个 Shard（Component），缩容就是移除一个，从而实现分片级伸缩与生命周期管理。

- **Cluster**：代表整个 Redis 集群，整合 Proxy、Server 和 Sentinel 三类 Component，并管理它们的启动拓扑与相互关系。

这种层级化设计简化了伸缩、增强了生命周期管理，并提供了支撑生产环境复杂 Redis 部署架构所需的灵活性。

通过与 KubeBlocks 社区的紧密协作，我们用如下方式实现了 Redis 集群的编排：

一个 Redis Cluster 中包含三个 Component：`redis-server`、`redis-sentinel` 和 `redis-proxy`。在每个 Component 内部，Pod 使用 **InstanceSet** 而非 **StatefulSet** 来管理。

{{< figure src="/images/posts/cncf/1065-managing-large-scale-redis-clusters-on-kubernetes-with-an-operator-kuaishous-approach/01-crd-layers.svg"
    caption="KubeBlocks 的分层结构：Cluster 整合三类 Component，Shard 是 server 侧的分片单位，每个 Component 内部再由 InstanceSet 管理 Pod 并跟踪 Role。" >}}

这种分层正是它能匹配快手架构的原因：快手需要「分片数」和「每分片副本数」两个互相独立的伸缩维度，而 StatefulSet 只提供一层平面。把两层拆成 Cluster / Component 与 InstanceSet 两级对象后，扩容一个 Shard 就等价于新增一个 Component，不需要触碰其他分片的任何 Pod。

### 用 Kubernetes 联邦管理超大规模 Redis 集群

在快手，多个应用以多租户方式运行在单个超大规模 Redis 集群中。例如单个集群可能包含超过 10,000 个 Pod，超出了单个 Kubernetes 集群的承载能力。因此我们不得不把 Redis 集群跨多个 Kubernetes 集群部署。一个重要的方面是，我们需要向 Redis 的应用方隐藏管理多个集群的复杂度。

#### 联邦 K8s 集群架构

幸运的是，快手的 Kubernetes 基础设施团队提供了一套成熟的 Kubernetes 联邦服务，具备统一调度与统一视图：

- **统一调度**：联邦作为集中的资源分发入口，支持跨多个成员集群进行资源调度。
- **统一视图**：联邦作为统一的资源访问点，可以无缝获取联邦与成员集群两侧的资源。

于是问题变成：基于 KubeBlocks 的 Redis 集群管理方案，如何集成进快手内部的联邦集群架构？下面是整体架构：

{{< figure src="/images/posts/cncf/1065-managing-large-scale-redis-clusters-on-kubernetes-with-an-operator-kuaishous-approach/02-federation.svg"
    caption="控制面拆分：Cluster / Component Controller 留在联邦集群做全局编排与状态聚合，InstanceSet Controller 下沉到成员集群只负责本地 Pod。" >}}

联邦 Kubernetes 集群是管理多个成员集群的中央控制面。它负责跨集群编排、资源分发以及 Redis 集群的生命周期管理，职责包括：

- **跨集群实例分发与管理**：确保 Redis 各组件（Proxy、Sentinel、Server）按资源需求分布在成员集群上。
- **并发控制**：协调跨集群的操作，保证一致性、避免冲突。
- **状态聚合**：从成员集群收集并聚合所有组件的状态，提供统一视图。

成员 K8s 集群是实际部署和管理 Redis Pod（实例）的单个 Kubernetes 集群。每个成员集群负责运行整体 Redis 集群的一个子集，职责包括：

- **实例管理**：通过 InstanceSet 对本地 Redis Pod（Proxy、Sentinel、Server）做本地化管理。

于是我们把 KubeBlocks Operator 拆成两部分，部署在不同的 Kubernetes 集群中：

- **InstanceSet Controller** 部署在成员集群，在本地管理 Pod。
- **Cluster Controller** 与 **Component Controller** 部署在联邦集群，负责全局资源编排与协调。

这里要再次强调，KubeBlocks 分层的 CRD 与 Controller 设计正是这种部署方式得以成立的关键。如果 KubeBlocks 是一个单体 CRD 加单体 Controller 管理一切，那么把它拆开分别部署到联邦 Kubernetes 集群与成员 Kubernetes 集群就无从谈起。

#### Fed-InstanceSet Controller

成员 Kubernetes 集群可能有多个，这就要求把联邦 Kubernetes 集群中的 InstanceSet 切分成多个 InstanceSet，每个成员集群分配一个。此外，原 InstanceSet 管理的 Instance（Pod）还需要按需分配到成员集群中新的 InstanceSet 上。

为此，**快手开发了 Fed-InstanceSet Controller**，用来管理联邦集群与其成员集群之间的交互。它的关键职责包括：

- **调度决策**：根据预定义的调度策略，决定每个成员集群应部署多少个 Instance。
- **InstanceSet 切分与分发**：把联邦集群中的 InstanceSet 拆分，并将拆分结果分发到合适的成员集群。

为了管理实例切分、并确保成员集群中的 Redis 实例具备全局唯一性和正确排序，快手向 KubeBlocks 社区贡献了一个 PR，为 InstanceSet 增加了 **Ordinals** 字段。这样可以给实例精确分配索引。

**Fed-InstanceSet Controller** 使用该字段为每个成员集群分配唯一的索引区间，从而保证跨集群的实例唯一性与正确排序。

> 💡 **译注**：为什么「有序编号」在分布式有状态服务里是硬需求？Redis Cluster 的分片槽位、Sentinel 的选举、以及客户端连接时的节点发现，都依赖节点身份稳定且可预测。一旦实例编号在不同成员集群间出现冲突或空洞，运维工具就难以把「逻辑上的第 N 个分片」映射回「某个集群里的某个 Pod」，故障定位和数据修复都会变成手工活。

## 讨论：有状态服务适合 Kubernetes 吗？

### 在 Kubernetes 上运行有状态服务的收益与风险

在我们看来，在 Kubernetes 上运行有状态服务有明显收益：

- **提升资源利用率**：把多个小资源池合并统一调度，并支持应用与 Redis 混部、或 Redis 与其他有状态服务混部，资源使用得到优化，成本显著下降。
- **提升运维效率**：借助 Kubernetes 的声明式 API 与 Operator 模式，以基础设施即代码（IaC）的方式管理 Redis 服务，减少人工干预。
- **降低维护成本**：此前 Redis 跑在物理机上，需要专人管理硬件基础设施。把基础设施统一到容器与 Kubernetes 之后，与基础设施相关的维护成本下降，整体管理效率提升。

尽管在 Kubernetes 上运行有状态服务收益显著，但潜在风险必须仔细评估，尤其是数据库和 Redis 这类对重要性与稳定性要求极高的有状态服务。挑战包括：

1. **性能下降风险**：与直接在物理机上运行进程相比，在容器中运行进程多了一层抽象，尤其是 overlay 网络引入的延迟。这引发了对服务性能可能下降的担忧。
2. **稳定性顾虑**：在 Kubernetes 基础设施之上构建数据库平台（DBaaS），人们会担心数据库或 Redis 的稳定性（可用性与可靠性）是否受到影响。
3. **运维复杂度上升**：一旦出问题，是否需要同时具备数据库和 K8s 技术专长的专家才能有效定位并解决？

下面几节深入探讨这些风险。

### 缓解在 Kubernetes 上运行 Redis 的风险

#### 性能

把 Redis 容器化进云原生架构，相比传统基于物理机的部署确实多了一层抽象。不过，业界基准测试与快手内部测试都表明，性能差异总体在 10% 以内，这在多数用例中通常可以忽略。虽然这个波动一般可以接受，仍建议各组织自行做性能测试，以确保方案满足其工作负载的具体需求。

#### 稳定性

把有状态服务迁移到 Kubernetes，通过自动化大大提升了运维效率。但这也让执行过程变得更不透明——即使是微小的配置变更，也可能影响大量实例。为缓解意外场景带来的稳定性风险——例如 Pod 驱逐、人为失误或 Operator 缺陷——快手利用 Kubernetes API server 中的 **Admission Webhook** 机制拦截并校验变更请求。这种做法让快手可以直接拒绝任何未经授权的操作。考虑到快手的 Kubernetes 是多集群、跨多个可用区（AZ）的部署，确保跨集群的变更控制至关重要。为此，快手开发了内部的缓释系统 **kube-shield**。

此外值得一提的是，快手还通过增强细粒度调度分布的支持、引入基于资源利用率的负载均衡能力，进一步提升了可用性与稳定性。

#### 运维复杂度

从基于物理机的系统迁移到基于 Kubernetes 的环境，同时还要保证持续维护，需要同时具备 Redis 与 K8s 技术的深厚专长。仅靠 Redis 团队或 K8s 团队单方面支撑都会很吃力。合理的职责划分不仅能提升生产力，还能让每个团队充分发挥各自领域的专长。

以快手的云原生 Redis 方案为例：

- **Redis 团队**：专注于定义 Redis 集群对象，并把他们的运维经验封装成声明式配置。
- **容器云团队**：负责 Kubernetes 一侧，包括开发与维护 Operator、处理调度、保障集群生命周期。

## 结论

有状态服务的云原生改造是一段复杂的旅程，需要仔细权衡利弊，也充满挑战。但对快手而言，它的价值不言自明。从 Redis 开始，快手与 KubeBlocks 社区紧密合作，落地了一套高性价比的云原生方案。

展望未来，快手希望在这一经验之上，推动更多有状态服务（例如数据库与中间件）的云原生改造，从而在技术与成本效率上获得双重收益。

在 8 月的 KubeCon 香港站上，快手与 KubeBlocks 团队做了一次联合演讲。如果感兴趣，可以回顾[这场演讲](https://kubeblocks.io/blog/migrate-redis-at-kuaishou-from-bare-metal-to-k8s)了解更多细节。

***关于作者**：Yuxing Liu 是快手的资深软件工程师。他曾在阿里云和快手的云原生团队工作，专注云原生领域，在开源、商业化以及云原生技术的规模化方面积累了经验。Yuxing 也是 CNCF/Dragonfly 项目的 maintainer 之一，以及 CNCF/Sealer 项目的 maintainer 之一。目前他专注于推动快手有状态业务的云原生改造。*

***关于快手**：快手是中国及全球领先的内容社区与社交平台，致力于成为一家最以客户为中心的公司。快手以尖端 AI 技术驱动技术底座，持续推动创新与产品升级，丰富其服务供给与应用场景，创造卓越的客户价值。通过快手平台上的短视频与直播，用户可以分享生活、发现自己需要的商品与服务、展示才华。快手与内容创作者和企业紧密合作，提供满足多元化用户需求的技术、产品与服务，覆盖娱乐、在线营销服务、电商、本地生活、游戏等广泛领域。*

---

## 总结

- **规模决定了架构，而不是反过来**：单集群万级 Pod 才逼出「联邦 + Controller 拆分」这条路。如果规模在单集群能力以内，直接上分层 CRD 的收益远小于复杂度成本。
- **选型的关键是「可扩展」而非「开箱即用」**：KubeBlocks 的 Addon 机制让快手能用自己的 Server + Sentinel + Proxy 架构去描述 Day-1/Day-2 行为，而不是把业务改造成 Operator 预设的形状。
- **分层 CRD 是联邦部署的前提**：能把 Cluster/Component Controller 与 InstanceSet Controller 拆开部署，靠的正是 CRD 本身已经分层；单体 Operator 无法这样切。
- **社区贡献是双向的**：快手的几个 PR（差异化配置、按 ordinal 下线、升级并发、`Ordinals` 字段）既是自己生产需求的产物，也把 KubeBlocks 的 InstanceSet 推向了更通用的形态。
- **真正要防的不是性能，而是「变更的爆炸半径」**：容器化带来的 10% 以内性能差异可控，但自动化让一个小配置改动可能影响上万实例，这才是 Admission Webhook 与 kube-shield 存在的理由。
- **组织边界要跟技术边界对齐**：Redis 团队管集群对象与运维经验，容器云团队管 Operator 与调度，两边各自发挥专长，是这套方案能持续运维下去的现实条件。
