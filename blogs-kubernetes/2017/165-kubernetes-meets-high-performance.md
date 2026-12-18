# 当 Kubernetes 遇上高性能计算

> 原文标题：Kubernetes Meets High-Performance Computing
> 原文链接：https://kubernetes.io/blog/2017/08/kubernetes-meets-high-performance/
> 发布日期：2017-08-22
> 原文作者：Robert Lalonde（Univa）

---

## 核心要点

- Kubernetes 的调度单位是 Pod，默认假设负载都是容器；HPC 作业的形态（数万短任务、上千节点 MPI 并行）与之差异很大。
- 金融与工程仿真需要低延迟、高吞吐的调度，CFD 类作业要靠消息传递库跨数百上千节点同步状态，还要求 checkpoint、挂起/恢复与 backfill。
- 把容器化负载塞进现有 HPC 调度器（Univa Grid Engine、IBM Spectrum LSF）能少改动环境，但拿不到原生 Kubernetes 的能力。
- 用 Kubernetes 原生 Job 跑 HPC 往往不可行：启动与退出的延迟对大规模并行作业是决定性的。
- 更好的做法是让 HPC 调度器以 peer scheduler 身份接入：通过 pod spec 的 `schedulerName` 选择调度器，Kubernetes 退化为资源管理器。
- IHME 在 500 节点、20 000 核的共享集群上同时运行分析、HPC 与容器负载，验证了这条路径。

## 导读

容器带来的效率提升有目共睹，但把 HPC 负载搬进 Kubernetes 一直不顺：调度语义、资源类型、作业生命周期三处都对不上。本文作者来自 Univa，他没有停在「HPC 不适合 Kubernetes」的结论上，而是逐条拆开三种既有做法的代价——独立集群、HPC 调度器里跑容器、Kubernetes 原生 Job——然后给出第四种：让 HPC 调度器作为 peer scheduler 与 kube-scheduler 平级共存。文中关于 `schedulerName` 的说明是理解这套架构的钥匙，文末的 IHME 案例则说明它在 500 节点规模上已经跑通。

---

任何用过 Docker 的人都能体会容器带来的巨大效率提升。Kubernetes 擅长编排容器，但高性能计算（HPC）应用部署到 Kubernetes 上却可能相当棘手。

本文讨论用 Kubernetes 运行 HPC 负载时的一些挑战，说明各组织目前如何应对，并给出一种在共享 Kubernetes 集群上支持混合负载的思路。我们还会提供一份客户案例的信息与链接——IHME，展示 Kubernetes 如何被扩展来无缝服务他们的 HPC 负载，同时保留 HPC 用户熟悉的可扩展性与接口。

## HPC 负载的独特挑战

在 Kubernetes 中，调度的基本单位是 Pod：一个或多个 Docker 容器被调度到某台集群主机上。Kubernetes 假定负载就是容器。虽然 Kubernetes 有 [Cron Job](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) 和 [Job](https://kubernetes.io/docs/concepts/workloads/controllers/jobs-run-to-completion/) 这样「运行至完成」的概念，但部署在 Kubernetes 上的应用通常是长跑服务，比如 web 服务器、负载均衡器或数据存储；它们虽然高度动态、Pod 来来去去，但与 HPC 应用的形态差别很大。

传统 HPC 应用常常表现出不同的特征：

- 在金融或工程仿真中，一个作业可能由数万个短时运行的任务组成，需要低延迟、高吞吐的调度，才能在可接受的时间内完成一次仿真。
- 一个计算流体力学（CFD）问题可能跨数百甚至数千个节点并行执行，用消息传递库同步状态。这要求专门的调度与作业管理能力：分配并启动这类作业，然后对它们做 checkpoint、挂起/恢复或 backfill。
- 其他 HPC 负载可能需要 GPU 这类专用资源，或者需要访问数量有限的软件许可证。组织可能会围绕「谁能使用哪些类型的资源」制定策略，以确保项目获得足够资源、按期交付。

HPC 负载调度器正是为支持这类负载而演进的。例子包括 [Univa Grid Engine](http://www.univa.com/products/)、[IBM Spectrum LSF](https://www-03.ibm.com/systems/spectrum-computing/products/lsf/) 以及 Altair 的 [PBS Professional](http://www.pbsworks.com/PBSProduct.aspx?n=PBS-Professional&c=Overview-and-Capabilities)。管理 HPC 负载的站点已经习惯依赖这些能力：数组作业（array jobs）、可配置的抢占、按用户/组/项目划分的配额，以及各种其他特性。

## 容器与 HPC 的边界正在模糊

HPC 用户认为容器有价值，理由与其他组织相同：把逻辑打包进容器以获得可移植性、与环境依赖解耦、并能与其他容器方便地交换，这些显然有价值。然而切换到容器可能很困难。

HPC 负载往往是在命令行层面集成的。作业不需要写代码，而是以二进制或充当包装器的简单 shell 脚本形式，通过命令行提交到队列。HPC 站点里使用的工程、科学与分析应用有数百个之多，它们都采用这种方式，并与主流负载调度器有着成熟且经过认证的集成。

对 Kubernetes 用户来说，把负载打包成 Docker 容器、发布到 registry、再提交一份 YAML 描述，是再自然不过的事；但对大多数 HPC 用户来说这很陌生。一个用 R、MATLAB 或 Stata 跑模型的分析师，只想尽快提交仿真、监控执行过程，并尽快拿到结果。

## 既有做法

为了应对迁移到容器的挑战，同时运行容器与 HPC 负载的组织有几种选择：

- **维持两套分离的基础设施**

对已经在 HPC 上有沉没投入的站点，这可能是首选。与其打断现有环境，不如在另一个集群上部署新的容器化应用，把 HPC 环境留在原样。挑战在于代价是集群孤岛，基础设施与管理成本都会上升。

- **在现有 HPC 负载管理器下运行容器化负载**

对运行传统 HPC 负载的站点，另一种做法是用现有的作业提交机制启动作业，再由作业在一个或多个目标主机上实例化 Docker 容器。采用这种做法的站点可以在对环境影响极小的前提下引入容器化负载。领先的 HPC 负载管理器，如 [Univa Grid Engine Container Edition](http://blogs.univa.com/2016/05/new-version-of-univa-grid-engine-now-supports-docker-containers/) 和 [IBM Spectrum LSF](http://blogs.univa.com/2016/05/new-version-of-univa-grid-engine-now-supports-docker-containers/)，都在增加对 Docker 容器的原生支持。[Shifter](https://github.com/NERSC/shifter) 与 [Singularity](http://singularity.lbl.gov/) 也是支持这类部署的重要开源工具。对需求简单、想守着自家 HPC 调度器的站点来说这是好方案，但它们拿不到原生 Kubernetes 特性，而管理长跑服务恰恰是 Kubernetes 的强项，这可能会限制灵活性。

- **使用 Kubernetes 原生的作业调度能力**

在既有 HPC 应用上投入不多的站点，可以用 Kubernetes 现有的调度设施来跑[运行至完成型作业](https://kubernetes.io/docs/concepts/workloads/controllers/jobs-run-to-completion/)。这是一个选项，但对许多 HPC 用户而言并不实用。HPC 应用往往要么针对巨量吞吐优化，要么针对大规模并行优化。两种情况下，启动与退出的延迟都有决定性影响。今天对容器化微服务来说可以接受的延迟，会让这类应用无法扩展到所需规模。

所有这些方案都涉及取舍。第一种方案不允许资源共享（推高成本），第二种和第三种要求客户选定单一调度器，限制了未来的灵活性。

## Kubernetes 上的混合负载

更好的做法是在同一个共享环境中原生支持 HPC 与容器负载。理想情况下，用户看到的应该是与自己负载或工作流类型相称的环境。

支持混合负载的一种做法，是让 Kubernetes 与 HPC 负载管理器在同一集群上共存，用资源限流来避免冲突。这种做法简单，但意味着两个负载管理器都无法充分利用集群。

另一种做法是使用与 Kubernetes 调度器协作的 peer scheduler。Univa 的 Navops Command 采取的正是第三条路线：增强 Kubernetes 调度器的功能。Navops Command 提供自己的 web 界面与 CLI，允许在 Kubernetes 上启用额外的调度策略，同时不影响 Kubernetes 调度器与现有容器化应用的运行。如下所示，Navops Command 通过 pod spec 中的 `schedulerName` 属性接入 Kubernetes 架构，作为一个 peer scheduler，负载可以选择使用它而不是 Kubernetes 自带的调度器。

采用这种做法时，Kubernetes 充当资源管理器，把资源提供给一个独立的 HPC 调度器。集群管理员可以通过可视化界面按策略分配资源，也可以直接在 web UI 上拖动滑块，把 Kubernetes 环境按不同比例分配给非容器（HPC）负载与原生 Kubernetes 应用和服务。

从客户端角度看，HPC 调度器作为部署在 Kubernetes Pod 中的服务运行，其行为与在裸金属集群上完全一致。Navops Command 提供额外的调度特性，包括资源预留、运行期配额、负载抢占等等。这套环境对本地部署、云上部署与混合部署同样适用。

下图展示 kube-scheduler 与 peer scheduler 如何并列工作：

![peer scheduler 的接入方式：同一份 pod spec 用 schedulerName 选择由谁调度，kube-scheduler 继续服务容器化应用，Navops Command 以 Pod 形式运行并接管 HPC 作业，Kubernetes 则退化为两者共享的资源管理器。](/images/posts/kubernetes/165-kubernetes-meets-high-performance/01-peer-scheduler.svg)

## 在 IHME 部署混合负载

一个在混合负载上取得成功的客户是健康测量与评估研究所（IHME），它是华盛顿大学下属的独立健康研究中心。为支撑其全球知名的 Global Health Data Exchange（GHDx），IHME 运营着一个规模可观的 500 节点、20 000 核环境，在 Kubernetes 上混合运行分析、HPC 与基于容器的应用。[这份案例研究](http://navops.io/ihme-case-study.html)描述了 IHME 如何用 Navops Command 在共享 Kubernetes 集群上成功承载既有的 HPC 负载。

对正在部署新集群、希望用上 Kubernetes 丰富能力、又需要保留运行非容器化负载灵活性的站点来说，这种做法值得一看。它让站点得以在 Kubernetes 与 HPC 负载之间共享基础设施，而不打断现有应用与业务流程；也让他们能按自己的节奏，把 HPC 负载迁移到 Docker 容器上。

> 💡 **译注**：`schedulerName` 这个字段之所以能撑起整套方案，是因为 Kubernetes 从一开始就把「调度」设计成可插拔的接口，而不是写死在 kubelet 或 apiserver 里。一个 Pod 在创建时声明 `schedulerName`，apiserver 只负责把它写进对象；此后每个调度器各自 watch 未绑定的 Pod，只处理 `schedulerName` 匹配自己的那些。于是「谁来调度」变成 pod spec 上的一个属性，而不是集群级的全局开关——这既让存量容器的调度路径完全不变，也让 HPC 调度器可以用自己的算法绑定节点。代价是：多个调度器之间没有仲裁机制，资源冲突只能靠提前切分（也就是文中说的「Kubernetes 当资源管理器」）来避免。

---

## 总结

- **冲突点在「调度语义」，不在容器本身。** HPC 要的是数组作业、抢占、配额、backfill 这些队列级概念；Kubernetes 的 Pod 调度是单次决策，两者对「一个作业」的定义不同。
- **三种既有做法各有一条硬伤。** 分离基础设施牺牲资源共享，HPC 调度器内跑容器牺牲原生 Kubernetes 能力，Kubernetes 原生 Job 牺牲延迟指标——都算不上通用解。
- **peer scheduler 是绕开「二选一」的办法。** 通过 `schedulerName` 让负载自选调度器，kube-scheduler 的行为完全不变，因此存量容器应用零改动。
- **Kubernetes 在这一模式下的角色是资源管理器。** 它不再决定 HPC 作业落到哪台机器，而是决定「这条 HPC 队列能用多少资源」，资源切分用滑块做，粒度比写死配额粗但更直观。
- **HPC 调度器本身跑成 Pod，是个重要的自举。** 它意味着 HPC 侧也接受了容器的分发方式，同时保留了用户熟悉的命令行提交入口。
- **500 节点 / 20 000 核是这个模式的现实规模验证。** 共享集群而非双套基础设施，才是成本论证成立的关键。
