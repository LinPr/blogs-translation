# 带设备 Pod 的故障应对指南

> 原文标题：Navigating Failures in Pods With Devices
> 原文链接：https://kubernetes.io/blog/2025/07/03/navigating-failures-in-pods-with-devices/
> 发布日期：2025-07-03
> 原文作者：Sergey Kanzhelev（Google）、Mrunal Patel（RedHat）

---

## 核心要点

- Kubernetes 对资源的看法仍是**静态**的：设备要么在、要么不在，只要在就假定它一直完好——完整或部分硬件故障都缺乏一等公民支持。
- AI/ML 负载打破了七条历史假设：从「换更好的 CPU 就更快」变成「必须是指定型号设备」，从「失败就重建」变成「重新分配极其昂贵」。
- 调度一个带设备的 Pod 要经过 6 个动作、3 个组件（device plugin、kubelet、scheduler），每一条连接抖动都表现为 Pod 起不来。
- 设备真坏了，Kubernetes 现有的表达能力几乎为零：插件只能减少可分配数量，无法把设备故障与容器崩溃关联，也没有 `restartPolicy: Always` 下的 deschedule。
- 三类 DIY 补救各有硬伤：node health controller 会整机重建、Pod failure policy 只适用于 `restartPolicy: Never` 的 Job、custom pod watcher 依赖特权信号与外部控制器。
- 路线图方向是「先让故障信息可见，再谈自动修复」：KEP 4680 把设备健康状况写进 Pod status，并推动 DRA 的 ResourceSlice 表达降级设备。

## 导读

GPU 和加速器把 Kubernetes 的资源模型逼到了边界：CPU 可以随便换、内存可以超卖，但一块坏掉的 GPU 会让整台八卡机器空转，而调度器对此一无所知。这篇文章来自 KubeCon NA 2024 的一场演讲，系统梳理了带设备 Pod 的四类故障模式——基础设施故障、设备故障、容器代码故障、设备性能降级——以及每类今天能用什么办法兜住、兜不住的地方在哪。它的价值不在给答案，而在把「代价」讲清楚：为什么一个 Pod 失败要重启 512 个 Pod，为什么「删除重建」在 AI 集群里可能是最贵的选择。读完你能对着自己的集群判断哪一类故障最该先补。

---

Kubernetes 是容器编排事实上的标准，但当它要处理 GPU 和其他加速器这类专用硬件时，事情就变得有点复杂。本文基于 [Sergey Kanzhelev 与 Mrunal Patel 在 KubeCon NA 2024 的演讲](https://sched.co/1i7pT)，深入探讨在 Kubernetes 中运维带设备 Pod 时管理各种故障模式的挑战。你可以点开链接查看[幻灯片](https://static.sched.com/hosted_files/kccncna2024/b9/KubeCon%20NA%202024_%20Navigating%20Failures%20in%20Pods%20With%20Devices_%20Challenges%20and%20Solutions.pptx.pdf?_gl=1*191m4j5*_gcl_au*MTU1MDM0MTM1My4xNzMwOTE4ODY5LjIxNDI4Nzk1NDIuMTczMTY0ODgyMC4xNzMxNjQ4ODIy*FPAU*MTU1MDM0MTM1My4xNzMwOTE4ODY5)与[录像](https://www.youtube.com/watch?v=-YCnOYTtVO8&list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7&index=150)。

## AI/ML 热潮及其对 Kubernetes 的冲击

AI/ML 负载的兴起给 Kubernetes 带来了新挑战。这类负载往往高度依赖专用硬件，任何设备故障都可能显著影响性能，并带来令人沮丧的中断。正如 2024 年的 [Llama 论文](https://ai.meta.com/research/publications/the-llama-3-herd-of-models/)所指出的，硬件问题——尤其是 GPU 故障——是 AI/ML 训练中断的主要原因之一。你也可以在 [Ryan Hallisey 与 Piotr Prokop 的 KubeCon 演讲 All-Your-GPUs-Are-Belong-to-Us: An Inside Look at NVIDIA's Self-Healing GeForce NOW Infrastructure](https://kccncna2024.sched.com/event/1i7kJ/all-your-gpus-are-belong-to-us-an-inside-look-at-nvidias-self-healing-geforce-now-infrastructure-ryan-hallisey-piotr-prokop-pl-nvidia)（[录像](https://www.youtube.com/watch?v=iLnHtKwmu2I)）中了解 NVIDIA 在设备故障处理与维护上投入了多少精力——他们每天每 1000 个节点就会看到 19 次修复请求。我们还看到数据中心提供 spot 消费模式和电力超卖，这让设备故障成为常态，甚至成为商业模式的一部分。

然而，Kubernetes 对资源的看法仍然非常静态。资源要么在，要么不在。而如果在，就假定它会一直保持在那里且功能完好——Kubernetes 缺乏对完整或部分硬件故障的良好支持。这些长期存在的假设，加上部署本身的整体复杂度，导致了一系列故障模式，本文逐一讨论。

### 理解 AI/ML 负载

总的来说，所有 AI/ML 负载都需要专用硬件、有刁钻的调度需求，而且一旦闲置就很贵。AI/ML 负载通常分为两类——训练与推理。以下是这两类负载特征的极度简化版本，它们与 Web 服务这类传统负载有明显不同：

**训练（Training）**
:   这类负载资源密集，往往吃掉整台机器，并以 Pod 组（gang）的形式运行。训练任务通常是「跑到完成」——但这可能是几天、几周甚至几个月。任何一个 Pod 失败，都可能需要让所有 Pod 一起重启整个 step。

**推理（Inference）**
:   这类负载通常长期运行或永久运行，可能小到只占用一个节点的一部分设备，也可能大到跨多个节点。它们经常需要下载巨大的模型权重文件。

这些负载类型特别打破了过去的许多假设：

过去与现在的工作负载假设对比

| 过去 | 现在 |
| --- | --- |
| 换更好的 CPU，应用就跑得更快。 | 需要**特定**设备（或**特定类别的设备**）才能运行。 |
| 出问题了就重建。 | 分配或重新分配都很昂贵。 |
| 任何节点都行，Pod 之间不需要协调。 | 需要以特殊方式调度——设备之间常常还有跨节点的拓扑连接。 |
| 每个 Pod 失败后都能即插即用地替换。 | Pod 是一个更大任务的一部分，整个任务的生命周期取决于每一个 Pod。 |
| 容器镜像很小，随时可拉。 | 容器镜像可能大到需要特殊处理。 |
| 漫长的初始化可以靠缓慢的发布节奏来抵消。 | 初始化可能很长且必须优化，有时需要多个 Pod 一起优化。 |
| 计算节点是商品化的、相对便宜，所以一些空闲时间是可接受的。 | 带专用硬件的节点可能比普通节点贵一个数量级，空闲时间极其浪费。 |

> 💡 **译注**：这张表里最容易被低估的是「分配或重新分配都很昂贵」这一条。CPU 场景下 Pod 重建的代价主要是镜像拉取（秒级），而一台八卡 H100 节点上，重建意味着重新走一遍 device plugin 分发、驱动初始化、NCCL 拓扑探测，再加上几百 GB 的模型权重加载——分钟级起步。这就是为什么下面所有方案都在算同一笔账：**能不能不重建**。

既有的故障模型依赖的是旧假设。它或许仍能应对新的负载类型，但它对设备的认知有限，对这类负载来说代价极高，某些情况下甚至高到无法承受。本文后面会看到更多例子。

### 为什么 Kubernetes 仍是首选

本文不深入讨论「既然 AI/ML 负载与传统 Kubernetes 负载如此不同，为什么不干脆另起一套」这个问题。尽管有诸多挑战，Kubernetes 依然是 AI/ML 负载的首选平台。它的成熟度、安全性和丰富的工具生态使其成为有吸引力的选项。虽然存在替代方案，但它们往往缺少 Kubernetes 多年积累的开发与打磨。而 Kubernetes 的开发者们正在积极补齐本文指出的以及之外的空白。

## 当前设备故障处理的现状

本节梳理各种故障模式，以及今天在用的最佳实践与 DIY（Do-It-Yourself，自己动手）方案。下一节会描述改善这些故障模式的路线图。

### 故障模式：K8s 基础设施

要理解与 Kubernetes 基础设施相关的故障，你需要先理解把一个 Pod 调度到节点上涉及多少个活动部件。Pod 被调度到某个节点时的事件序列如下：

1. *Device plugin* 被调度到该节点上
2. *Device plugin* 通过本地 gRPC 向 *kubelet* 注册
3. *Kubelet* 使用 *device plugin* 观察设备并更新节点容量
4. *Scheduler* 基于更新后的容量把*用户 Pod* 放到某个节点上
5. *Kubelet* 请求 *Device plugin* 为*用户 Pod* **Allocate**（分配）设备
6. *Kubelet* 创建带有所分配设备的*用户 Pod*

下图展示了这条链路上的参与者：

{{< figure src="/images/posts/kubernetes/654-navigating-failures-in-pods-with-devices/01-scheduling-chain.svg"
    caption="一次带设备的 Pod 创建横跨三个组件：device plugin、kubelet、scheduler。六个动作之间的每一次交互（注册、上报容量、绑定、调用 Allocate）都可能中断，而中断的表现往往只是「Pod 起不来」。" >}}

由于参与者众多且彼此互联，其中的每一个组件、每一条连接都可能经历中断。这导致许多被当成故障的异常情况，并可能造成严重的工作负载中断：

- Pod 在其生命周期的各个阶段准入失败
- Pod 在完全正常的硬件上无法运行
- 调度耗时意外地长

Kubernetes 的目标是让这些组件之间的交互尽可能可靠。kubelet 已经实现了重试、宽限期等技术来改善这一点。路线图一节详细介绍了 Kubernetes 项目在跟踪的其他边缘情况。然而，所有这些改进只有在遵循以下最佳实践时才有效：

- 尽早配置并重启 kubelet 与容器运行时（如 containerd 或 CRI-O），以避免中断工作负载。
- 监控 device plugin 的健康状况，并谨慎规划升级。
- 不要在节点上塞满不重要的负载，以免 device plugin 等组件被中断。
- 为用户 Pod 配置 toleration，以应对节点 ready 状态的抖动。
- 仔细设计并编写优雅终止逻辑，避免设备被占用过久。

另一类与 Kubernetes 基础设施相关的问题是驱动问题。对于 CPU 和内存这类传统资源，应用与硬件之间不需要兼容性检查。而对于硬件加速器这类特殊设备，出现了新的故障模式。安装在节点上的设备驱动：

- 必须与硬件匹配
- 必须与应用兼容
- 必须能与其他驱动协同工作（如 [nccl](https://developer.nvidia.com/nccl) 等）

处理驱动版本的最佳实践：

- 监控驱动安装程序的健康状况
- 规划基础设施与 Pod 的升级，使版本相互匹配
- 尽可能使用金丝雀发布

遵循本节的最佳实践，并使用来自可信可靠来源的 device plugin 与设备驱动安装器，通常可以消除这一类故障。Kubernetes 正在跟踪相关工作，以让这一领域变得更好。

### 故障模式：设备故障

今天 Kubernetes 对设备故障的处理非常有限。Device plugin 只能通过改变可分配设备的数量来报告设备故障。而 Kubernetes 依赖 liveness probe 或容器崩溃这类标准机制，让 Pod 把故障状态告知 kubelet。但 Kubernetes 不会把设备故障与容器崩溃关联起来，除了「在同一个设备上重启容器」之外，也不提供任何缓解手段。

这就是为什么存在大量插件和 DIY 方案，基于各种信号来处理设备故障。

#### 健康控制器（Health controller）

在许多情况下，一个坏掉的设备会导致一台无法恢复、极其昂贵却无事可做的节点。一个简单的 DIY 方案是*节点健康控制器*。该控制器可以比较设备的可分配数量与容量，如果容量更大，就启动一个定时器。定时器达到阈值后，健康控制器杀掉并重建该节点。

*健康控制器*方案存在这些问题：

- 通常不知道设备故障的根因
- 控制器不感知工作负载
- 失败的设备可能并未被使用，而你想让其他设备继续运行
- 检测可能太慢，因为它非常通用
- 节点可能是更大节点集合的一部分，无法脱离其他节点单独删除

健康控制器有各种变体，能解决上述部分问题。但这里的总体主题是：要最好地处理故障设备，你需要针对特定工作负载做定制处理。Kubernetes 目前还没有提供足够的抽象，来表达一个设备对节点、对集群、对分配给它的 Pod 究竟有多关键。

#### Pod 失败策略（Pod failure policy）

另一种处理设备故障的 DIY 方式是对失败设备做逐 Pod 的反应。这种做法适用于实现为 Job 的*训练*负载。

Pod 可以为设备故障定义特殊的错误码。例如，每当遇到意外的设备行为，Pod 就以一个特殊退出码退出。然后 Pod failure policy 可以以特殊方式处理这次设备故障。详见[使用 Pod 失败策略处理可重试与不可重试的 Pod 失败](/docs/concepts/workloads/controllers/job/#pod-failure-policy)。

对 Job 使用 *Pod failure policy* 方案存在一些问题：

- 没有众所周知的 *device failed* 条件，因此这种做法对通用的 Pod 场景不适用
- 错误码必须小心编写，某些情况下很难保证
- 受 pod failure policy 特性本身的限制，只能用于 `restartPolicy: Never` 的 Job

所以这个方案的适用范围有限。

#### 自定义 Pod watcher

稍微更通用一点的做法，是自研一个 Pod watcher，或者使用提供该功能的第三方工具。Pod watcher 最常用于处理*推理*负载的设备故障。

由于即使设备被报告为不健康，Kubernetes 仍会让 Pod 一直绑定在该设备上，思路就是用 Pod watcher 检测这种情况并施加某种补救。这通常涉及获取设备健康状态，并通过节点上的 Pod Resources API 把它映射到具体 Pod。如果某个设备失败，就删除绑定的 Pod 作为补救；ReplicaSet 会负责在健康设备上重建 Pod。

实现这个 watcher 还有其他理由：

- 没有它，Pod 会永远被分配到那个故障设备上。
- 对于 `restartPolicy=Always` 的 Pod，没有 *descheduling*（取消调度）机制。
- 没有内置控制器会删除处于 CrashLoopBackoff 的 Pod。

*custom Pod watcher* 的问题：

- 为 watcher 获取信号的成本很高，且涉及一些特权操作。
- 它是自定义方案，并且需要自行假定设备对某个 Pod 的重要程度。
- Pod watcher 依赖外部控制器来重新调度 Pod。

处理设备故障或即将到来的维护，还有更多 DIY 变体。总的来说，Kubernetes 有足够的扩展点来实现这些方案。但有些扩展点需要比用户愿意接受的更高权限，或者破坏性太强。路线图一节会详细介绍处理设备故障的具体改进。

### 故障模式：容器代码失败

当容器代码失败，或出现内存耗尽（OOM）这类糟糕情况时，Kubernetes 知道如何处理：要么重启容器，要么在 `restartPolicy: Never` 时让 Pod 崩溃并把它调度到另一个节点上。Kubernetes 对「什么算失败」（例如非零退出码或 liveness probe 失败）以及「如何响应失败」（大多只有「总是重启」或「立刻让 Pod 失败」两种）的表达能力有限。

这种表达能力对复杂的 AI/ML 负载来说往往不够。AI/ML 的 Pod 最好能在本地甚至原地重新调度，这样可以省下镜像拉取时间和设备分配时间。AI/ML 的 Pod 之间常常互相关联，需要一起重启。这又增加了一层复杂度，而优化它通常能为运行 AI/ML 负载带来可观的成本节省。

处理 Pod 失败编排有各种 DIY 方案。最典型的一种是在容器里用一个编排器包装主可执行程序。当因为其他 Pod 失败而导致整个 job 需要重启时，这个编排器就能重启主可执行程序。

这类方案非常脆弱且繁琐。但在大型训练任务中使用时，相比常规的 JobSet 删除/重建循环，它们往往能值回省下的钱。通过在 Kubernetes 中开发新的 hook 与扩展点，让这类方案不那么脆弱、更加流线化，将使它们容易应用于更小的 job，从而惠及所有人。

### 故障模式：设备降级

并非所有设备故障对整个工作负载或批处理任务都是致命的。随着硬件栈越来越复杂，某一层的配置错误或驱动故障，可能导致设备虽然能用但性能落后。只要有一个设备拖后腿，就能拖慢整个训练任务。

我们越来越频繁地看到这类案例的报告。今天 Kubernetes 没有办法表达这类故障，而由于它是最新出现的故障模式，硬件厂商在检测方面、第三方工具在补救方面，都还没有太多最佳实践可循。

通常，这类故障是依据观察到的工作负载特征来检测的，例如 AI/ML 训练 step 在特定硬件上应有的速度。补救方式高度依赖工作负载的需求。

## 路线图

如上文所述，Kubernetes 提供了大量扩展点，被用于实现各种 DIY 方案。AI/ML 领域发展极快，需求与使用模式不断变化。SIG Node 采取审慎的策略：优先开放更多扩展点来实现工作负载特定的场景，而不是引入新语义去支持特定场景。这意味着优先级是「让故障信息随时可得」，而不是「为那些可能只适用于部分工作负载的故障实现自动补救」。

这种做法确保工作负载处理不会发生剧烈变化，从而不会破坏已有的、运转良好的 DIY 方案，也不会破坏传统工作负载的既有体验。

今天使用的许多错误处理技术在 AI/ML 上是可用的，但非常昂贵。SIG Node 将投入扩展点来降低这些成本，因为对 AI/ML 而言降价至关重要。

以下是我们为各类故障模式设想的具体投入。

### 故障模式路线图：K8s 基础设施

Kubernetes 基础设施领域最容易理解，而且对于即将到来的从 Device Plugin 到 DRA 的过渡非常重要。SIG Node 在该领域跟踪了许多工作项，其中最值得注意的有：

- [integrate kubelet with the systemd watchdog · Issue #127460](https://github.com/kubernetes/kubernetes/issues/127460)
- [DRA: detect stale DRA plugin sockets · Issue #128696](https://github.com/kubernetes/kubernetes/issues/128696)
- [Support takeover for devicemanager/device-plugin · Issue #127803](https://github.com/kubernetes/kubernetes/issues/127803)
- [Kubelet plugin registration reliability · Issue #127457](https://github.com/kubernetes/kubernetes/issues/127457)
- [Recreate the Device Manager gRPC server if failed · Issue #128167](https://github.com/kubernetes/kubernetes/issues/128167)
- [Retry pod admission on device plugin grpc failures · Issue #128043](https://github.com/kubernetes/kubernetes/issues/128043)

基本上，Kubernetes 各组件之间的每一次交互都必须变得可靠——要么靠 kubelet 的改进，要么靠插件开发与部署中的最佳实践。

### 故障模式路线图：设备故障

对于设备故障，在一些常见场景中已经浮现出 Kubernetes 可以支持的模式。然而第一步是让故障设备的信息更容易获取。这里最初始的工作是 [KEP 4680](https://kep.k8s.io/4680)（Add Resource Health Status to the Pod Status for Device Plugin and DRA，即把资源健康状态加入 Pod 状态，覆盖 Device Plugin 与 DRA）。

更长期的思路有待验证：

- 把设备故障集成进 Pod Failure Policy。
- 节点本地的重试策略，让 Pod failure policy 也能用于 `restartPolicy=OnFailure` 的 Pod，并可能进一步扩展。
- 支持*取消调度* Pod（包括 `restartPolicy: Always` 的情况），以便为它分配新的设备。
- 把设备健康信息加入 DRA 中用于表示设备的 ResourceSlice，而不是简单地把不健康的设备从 ResourceSlice 中撤下。

### 故障模式路线图：容器代码失败

为 AI/ML 负载处理容器代码失败的主要改进，都瞄准更便宜的错误处理与恢复。便宜主要来自尽可能复用已预分配的资源。从通过原地重启容器来复用 Pod，到尽可能在节点本地重启容器而不是重新调度，再到快照支持，以及重新调度时优先选择同一节点以节省镜像拉取。

考虑这个场景：一个大型训练 job 需要 512 个 Pod 才能运行，其中一个 Pod 失败了。这意味着所有 Pod 都必须被中断并重新同步，才能重启失败的 step。总体上最高效的做法，通常是尽可能原地重启以复用 Pod，同时替换失败的 Pod 以清除它的错误状态。如下图所示：

{{< figure src="/images/posts/kubernetes/654-navigating-failures-in-pods-with-devices/02-gang-restart.svg"
    caption="gang 训练里一个 Pod 失败会让整个 step 失效；恢复路径的关键是「原地重启 511 个、替换 1 个」，从而复用已分配的设备与已经拉取的镜像，而不是整体删除重建。" >}}

这个场景是可以实现的，但由于 Kubernetes 缺少某些扩展点，所有实现它的方案都很脆弱。把这些扩展点加入 Kubernetes 以实现该场景，已在路线图之上。

### 故障模式路线图：设备降级

这个领域做的工作非常少——没有清晰的检测信号，排查工具极其有限，Kubernetes 也没有内置语义来表达「降级」设备。曾讨论过在 DRA 用于表示设备的 ResourceSlice 中加入设备性能或降级数据，但尚未明确定义。也有一些项目如 [node-healthcheck-operator](https://github.com/medik8s/node-healthcheck-operator) 可用于某些场景。

我们期待硬件厂商与云厂商在这个领域有所进展，也预期在不久的将来主要还得靠 DIY 方案。随着越来越多用户接触到 AI/ML 负载，这个领域需要更多关于所用模式的反馈。

## 参与讨论

Kubernetes 社区鼓励大家反馈并参与塑造设备故障处理的未来。加入 SIG Node，为持续进行的讨论做贡献！

本文对 Kubernetes 中设备故障管理的挑战与未来方向做了高层概述。通过解决这些问题，Kubernetes 可以巩固其作为 AI/ML 负载领先平台的地位，为依赖专用硬件的应用确保韧性与可靠性。

---

## 总结

- **四类故障要分开治**。基础设施故障（组件间连接）、设备故障（硬件坏了）、容器代码故障（进程挂了）、设备降级（能用但变慢）的检测信号与补救手段完全不同；混在一起谈只会得出「加个健康检查」这种无效结论。
- **「设备坏了」这个事实今天传不到该到的地方**。插件只能改可分配数量，kubelet 不与容器崩溃做关联，调度器看不到健康状态——KEP 4680 要补的正是这条信息通路，而它是后续所有自动补救的前置条件。
- **`restartPolicy: Always` 的 Pod 无法被 deschedule**，这是 Pod failure policy 只适用 Job 的根本原因，也是 custom pod watcher 不得不「删 Pod 让 ReplicaSet 重建」的原因。
- **省钱的关键是复用，不是更快**。512 个 Pod 的训练任务里，让 511 个原地重启、只替换失败的那个，省下的是镜像拉取与设备分配；反之整体 delete/recreate 会把最贵的两件事重做一遍。
- **SIG Node 的策略是「先给扩展点，不给语义」**。因为 AI/ML 需求变动太快，硬编码自动补救容易破坏已有的 DIY 方案；把故障信息做便宜、做可得，让平台层自己决定怎么反应。
- **降级设备是下一个空白**。没有检测信号、没有内置语义、只有零星第三方工具；如果你的集群已经在跑长周期训练，这一类的损失目前只能靠业务侧指标（如 step 耗时）自己发现。
