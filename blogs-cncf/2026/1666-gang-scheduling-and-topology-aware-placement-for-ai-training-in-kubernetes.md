# Kubernetes 里 AI 训练的 gang scheduling 与拓扑感知调度

> 原文标题：Gang scheduling and topology-aware placement for AI training in Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/11/12/gang-scheduling-and-topology-aware-placement-for-ai-training-in-kubernetes/
> 发布日期：2026-11-12

---

## 核心要点

- 分布式训练有两条硬要求打破了 Kubernetes 默认调度模型：Pod 必须落到**互联带宽合适**的硬件上，且**所有 Pod 必须同时启动**——任何一条不满足，训练就停摆或远低于硬件上限。
- 拓扑感知调度（TAS）由 Kueue 实现：它按 `topology.kubernetes.io/rack` 之类的标签把节点划成 block / rack / host 三级 domain，在**准入阶段**就把作业的 pod template 写上约束，让 kube-scheduler 只能在选定 domain 内选节点。
- Gang scheduling 由 Coscheduling 插件的 PodGroup 实现：通过 `scheduling.x-k8s.io/pod-group` 标签归组，未凑齐 `spec.minMember` 之前所有 Pod 保持等待，避免「部分启动」占住 GPU 却不干活。
- 验证分四层：`kueue_pending_workloads`、`kueue_admission_wait_time_seconds`、`kueue_evicted_workloads_total` 三个指标看准入健康；`status.admission.podSetAssignments[].topologyAssignment` 是 TAS 生效的权威信号；PodGroup 的 `Pending` / `Scheduling` / `Running` / `Unknown` / `Finished` / `Failed` 六个 phase 看拼装状态；框架侧的 steps/s、samples/s、tokens/s 才能判断 GPU 周期是否真的产出了进展。
- 只有 Ray 暴露了直接映射到 gang scheduling 的指标（`ray_placement_groups`、`ray_tasks` 按 State 分桶）；PyTorch DDP、Kubeflow operator、Horovod 只能靠吞吐量间接判断。
- 原生路径正在补齐：v1.35 引入 gang scheduling alpha，v1.36 加了 native TAS、workload-aware preemption、原生 PodGroup API，v1.37 把 gang scheduling 与 preemption 推到 beta（`GenericWorkload` gate，**默认关闭**），TAS 仍是 alpha——目前还不能替代 Kueue + Coscheduling。

## 导读

AI 训练是 Kubernetes 调度器最不擅长的那类负载：它既要求「一起上」（否则 GPU 被占着空转），又要求「放得近」（否则每一步都被跨机架延迟拖死）。而这两件事恰好是默认调度器刻意不做的——它一个一个 Pod 独立调度，且完全不知道机器的物理拓扑。这篇文章把 Kueue 与 Coscheduling 两个 out-of-tree 组件的分工讲清楚，再给出一套四层的验证方法，最后说明原生 Kubernetes 在 v1.35 到 v1.37 之间走到了哪一步。读完你应该能判断：训练变慢到底是准入、拓扑、拼装还是应用本身的问题。

---

分布式 AI 训练负载提出的调度要求很复杂，Kubernetes 内置调度器满足不了。Kubernetes 逐个、独立地调度 Pod，而分布式训练引入了两条打破这个模型的要求：Pod 必须落在**GPU 间带宽合适**的硬件上；所有 Pod 必须**同时**被调度。任何一条不满足，训练就会停摆，或者远低于硬件的潜力运行。

拓扑感知调度（TAS）和 gang scheduling 分别应对这两条要求，帮组织把 GPU 容量——它在基础设施支出中的占比正在不断上升——的价值榨干。**TAS** 塑造成 Pod 之间的相对位置，让 GPU 之间能快速通信。**Gang scheduling** 帮助确保分布式作业里的所有 Pod 同时开始运行，避免那种「GPU 已分配、却闲置着」的部分启动。二者合起来，给 Kubernetes 补上了分布式负载所需的放置精度与协同。

本文会看 AI 训练给 Kubernetes 带来的调度问题，以及由 [Kueue](https://kueue.sigs.k8s.io/) 和 [Coscheduling 插件](https://github.com/kubernetes-sigs/scheduler-plugins/tree/master/pkg/coscheduling)实现的 TAS 与 gang scheduling 如何解决它们。我们会探讨：

- Kubernetes 调度器为什么不适合 AI 训练
- 如何在 Kubernetes 中验证 gang scheduling 与 TAS

我们还会介绍 Kubernetes 原生调度器为支持 AI 训练负载而演进出的能力。

## Kubernetes 调度器为什么不适合 AI 训练

在大多数批处理负载里，Pod 是独立运作的。一个 Pod 可以失败、被重新调度、被替换，对负载的其他部分没有影响。Kubernetes 调度器很擅长这个模型：它一次把一个 Pod 放到任意合格节点上，不需要跨 Pod 协调。

但 AI 训练负载里的 Pod 是互相依赖的。它们需要被放到 GPU 间带宽合适的硬件上，而且它们需要同时启动。下面几节解释这些要求，以及 Kueue 和 Coscheduling 如何通过增强 Kubernetes 的调度能力来满足它们。

### 拓扑放置如何影响分布式 AI 训练的性能

节点之间的物理互联是 AI 训练负载性能的关键因素。在训练过程的每一步中，worker 都要通过集合通信（collective communication）操作交换数据，而这些操作的类型与频率取决于作业的并行化策略。在纯[数据并行（DDP）](https://docs.pytorch.org/docs/stable/notes/ddp.html)训练中，每一步做一次 AllReduce，把梯度聚合并求平均后分发下去——梯度就是指示模型参数该如何调整以改善预测的计算信号。在把模型切分到多个 worker 的大规模训练策略中，worker 则在一步之内持续交换数据，用的是 [gather、reduce、all-to-all](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/collectives.html) 这类操作。这些大规模策略包括[张量并行、流水线并行和专家并行](https://docs.nvidia.com/nemo/megatron-bridge/latest/parallelisms.html)，它们在 LLM 预训练中经常组合使用。无论作业采用哪种模式，底层约束是同一个：这种通信对延迟敏感，而这些 worker 落在集群里的什么位置，决定了作业要吃下多少延迟。

worker 之间可用的带宽，取决于它们在集群中彼此的相对位置。GPU 集群里常见的拓扑域有：

- **同一节点**：通常延迟最低。当 GPU 之间通过 [NVLink](https://www.nvidia.com/en-us/products/workstations/nvlink-bridges/) 和 [NVSwitch](https://www.nvidia.com/en-us/data-center/nvlink/) 相连时，worker 可以使用 NVIDIA 的高带宽 GPU 互联；否则同节点 GPU 通信可能走 [PCIe](https://en.wikipedia.org/wiki/PCI_Express)。
- **同一机架内的不同节点**：worker 通过高速网络交换，跨节点流量要穿过 PCIe 到网卡再回来，产生中间延迟。
- **不同机架**：延迟最高。worker 要跨集群的 [InfiniBand](https://en.wikipedia.org/wiki/InfiniBand) 网络通信，这是整条路径上带宽最低的一跳，并在跨节点 PCIe 路径之上再叠加延迟。

不同负载对延迟的容忍度不同。在一个由大量 worker 组成的预训练作业里，每一步都要等最慢的 worker 完成它在集合通信中的份额。这里的任何跨机架延迟都会快速累积，拉低有效的 GPU 利用率。小的微调作业 worker 更少、交换的梯度更小，同样的跨机架惩罚在每步总耗时中占的比例就小得多。

{{< figure src="/images/posts/cncf/1666-gang-scheduling-and-topology-aware-placement-for-ai-training-in-kubernetes/01-topology-domains.svg"
    caption="三级拓扑域：同节点走 NVLink/NVSwitch，同机架走高速网络但需穿 PCIe，跨机架要过 InfiniBand。worker 数量越多、每步集合通信越频繁，跨域代价在每步耗时里的占比越高。" >}}

没有拓扑感知时，Kubernetes 调度器会把 worker 放到任意合格节点上，不管它们在集群里的物理关系。gang 组装起来了，训练作业也跑起来了，但每一步被通信开销——而不是计算——吃掉了一大块。作业完成得更慢、成本更高。关键在于，**基础设施指标看不出这种低效**，因为它们度量的是「活动」而不是「产出」。从基础设施视角看没有任何异常，但训练吞吐相对硬件应有的水平依然很低。

Kueue 通过拓扑感知放置补上了其中一部分缺口。它依据打到节点上的拓扑标签（例如 `topology.kubernetes.io/rack`）把节点归入 domain——block、rack、host 三级。Kueue 会把作业的 Pod 放进某一个满足其带宽需求的 domain 内。但 Kueue 自己并不发现集群拓扑：定义每个 domain 的标签必须先打到节点上，通常由集群管理员或云厂商的拓扑标签器完成。

Kueue 在**准入时**执行这个放置决定。它是一个开源、Kubernetes 原生的作业排队系统，坐在 kube-scheduler 之上，控制哪些作业能到达调度器以及何时到达。在这次准入检查中，它同时验证作业的 Pod 能放进某个拓扑 domain。它按[配额](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/)、[优先级](https://kueue.sigs.k8s.io/docs/concepts/workload_priority_class/)和[抢占](https://kueue.sigs.k8s.io/docs/concepts/preemption/)标准评估每个作业，并决定是否允许它继续。它把这个决定记录在一个 [Kueue Workload 对象](https://kueue.sigs.k8s.io/docs/concepts/workload/)里，该对象表示作业的资源需求、准入状态和 pod set。Kueue 还为已准入的作业提供可选的生命周期管理，包括把「所有 Pod 没能在配置的超时内进入 ready 状态」的工作负载驱逐并重新排队。

当 Kueue 允许一个作业进入调度（通过设置 `spec.suspend: false`，让 Job 控制器可以创建 Pod）时，它会依据自己选定的放置模式和拓扑分配，把调度约束写进训练作业的 pod template。这些约束限制了 Kubernetes 调度器可以分配的节点范围，从而让 Pod 留在选定的拓扑 domain 内。

下图展示了 Pod 从作业提交到绑定所走的路径。**Kueue 先动手**：在准入时写入拓扑约束，为作业放行调度。Job 控制器创建 Pod，但这些 Pod 此刻只是 etcd 里的对象，既没有分配节点，也没有运行容器。**Coscheduling 随后动手**：让每个 Pod 保持等待，直到整个 gang 可以同时绑定。

{{< figure src="/images/posts/cncf/1666-gang-scheduling-and-topology-aware-placement-for-ai-training-in-kubernetes/02-admission-to-bind.svg"
    caption="两个 out-of-tree 组件的先后顺序：Kueue 在准入阶段把关卡与拓扑约束写进 pod template，Coscheduling 在绑定阶段等齐 minMember 个 Pod 再一起绑定。任何一段卡住，故障现象完全不同。" >}}

## 如何在 Kubernetes 中验证 gang scheduling 与 TAS

Kueue 和 Coscheduling 解决了 AI 训练负载特有的调度要求。要有效且高效地运行训练作业，你需要知道它们确实在按预期工作。而追查调度失败需要把来自多个层次的信号拼起来，所以本节把验证拆成几步：

- 监控准入队列中的活动，确认作业正在被接受。
- 验证放置是否有效，确认作业落到了正确的物理拓扑。
- 监控 Coscheduling 的 gang 拼装，抓出部分启动。
- 用训练吞吐信号确认调度效果，把基础设施指标直接和应用的性能挂上钩。

### 监控准入队列中的活动

Kueue 暴露 [OpenMetrics 格式的指标](https://github.com/prometheus/openmetrics)，能显示作业是在通过准入队列还是堵在那里。

`kueue_pending_workloads` 按状态展示队列深度。`active` 状态统计当前正在队列里等待容量空出的作业。`inadmissible` 状态统计 Kueue 已评估、但当前无法准入的作业，通常是因为所属 [ClusterQueue](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/) 的配额耗尽、不存在有效的拓扑 domain，或者某个约束无法满足。这些作业会一直处在 inadmissible，直到集群条件改变。**一个持续不下降的 inadmissible 增长，说明是配置或容量问题，而不是正常的排队。**

`kueue_admission_wait_time_seconds` 度量作业从创建或重新排队到被准入之间的等待时长。p99 上升说明作业到达的速度快于 Kueue 准入的速度，原因可能是配额耗尽、多个作业之间的优先级争抢，或者抢占处理耗时较长。

`kueue_evicted_workloads_total` 跟踪驱逐，并带一个 reason 标签区分每次驱逐的原因。当 TAS 下某个节点故障、Kueue 找不到替代时，它会以 `reason="NodeFailures"` 驱逐受影响的作业。这个信号的上升指向所分配拓扑 domain 内不可恢复的节点丢失。另一个相关的 reason `reason="PodsReadyTimeout"` 在 gang 的 Pod 未能在配置超时内进入 ready 状态时触发。这个超时到期的原因很多，包括调度缓慢、镜像拉取慢、资源压力，或者一次恢复也超时的节点故障。**把它当成「该去查了」的提示，而不是某个单一原因的证明。** 这两个都是准入之后的稳定性信号，和「确认作业落到了预期拓扑 domain」是两件不同的事。

### 验证放置是否有效

除了跟踪 Kueue 指标了解准入健康和驱逐行为，你还可以检查 Kueue Workload 对象来确认某个工作负载的拓扑分配：

`kubectl -n <namespace> get workloads.kueue.x-k8s.io <workload-name> -o yaml`

找 `status.admission.podSetAssignments[].topologyAssignment`。这个字段列出每个 [PodSet](https://kueue.sigs.k8s.io/docs/concepts/workload/#pod-sets) 被放进哪些拓扑层级和 domain 取值，是 **TAS 已被应用** 的权威信号。

确认拓扑分配之后，用 GPU 和网络遥测数据验证硬件是否交付了放置所暗示的性能。当硬件路径可用时，同节点 GPU 通信应当体现出 NVLink 或其他本地互联的活动。评估跨节点通信时，要把 PCIe 活动和网络或 fabric 遥测放在一起看：PCIe 吞吐反映跨节点通信所需的 GPU 到主机传输，但它并不度量网络那一跳本身。

如果拓扑分配有效但吞吐偏低，应该去找物理基础设施层面的解释，比如驱动问题、硬件故障或 fabric 劣化，而不是当成 Kueue 的放置失败。这类硬件瓶颈表现出来的可能是低于预期的带宽和更慢的集合通信时间，而不一定是空闲的 GPU——这正是为什么基础设施指标看着健康、训练吞吐却在下滑。

### 在 Kubernetes 中监控 Coscheduling 的 gang 拼装

Coscheduling 插件用一个叫 PodGroup 的自定义资源跟踪每个训练 gang。PodGroup 记录 gang 的最小 worker 需求和当前调度状态。使用同一个 `scheduling.x-k8s.io/pod-group` 标签的 Pod 属于同一个 PodGroup。

你可以用 `kubectl` 查询 `PodGroup`：

`kubectl get podgroups.scheduling.x-k8s.io --all-namespaces`

要看某个 gang 的更多细节，describe 这个 PodGroup 或检查它的 status：

`kubectl -n <namespace> describe podgroup.scheduling.x-k8s.io <podgroup-name>`

`kubectl -n <namespace> get podgroup.scheduling.x-k8s.io <podgroup-name> -o yaml`

`kubectl` 显示的列会随版本和 CRD 配置而变，所以重点看 PodGroup 的 spec 和 status 字段。`spec.minMember` 表示 gang 能运行所需的最小 Pod 数。`spec.scheduleTimeoutSeconds`（若配置了）控制该组可以等多久。`status.phase` 显示 gang 的当前状态，取值如下：

- `Pending`：PodGroup 已被接受，但调度器尚未分配足够的资源。
- `Scheduling`：已调度的 Pod 数超过 `spec.minMember`，但处于 running 的 Pod 数尚未达到 `spec.minMember`。
- `Running`：至少有 `spec.minMember` 个 Pod 在运行。
- `Unknown`：所需 Pod 中有一部分（而非全部）已调度，其余无法调度（例如资源不足），调度器在等控制器把它们恢复过来。
- `Finished`：所需 Pod 已成功完成。
- `Failed`：所需 Pod 中至少一个已失败。

一个健康的 gang 应当在你对该负载预期的调度窗口内，从 `Pending` 或 `Scheduling` 走到 `Running`。如果 gang 停留在 `Pending` 或 `Scheduling` 的时间超出预期，就去查 PodGroup 事件、关联 Pod 的事件和调度器日志。这种延迟可能说明集群无法在 Kueue 分配的拓扑 domain 内满足 gang 的资源需求，或者没有可用节点满足 node selector、taint、亲和性和资源可用性等调度要求。

一个卡在 `Scheduling` 与 `Running` 之间、只有部分放置的 gang，可能表现为 `Unknown` 而不是继续停留在 `Scheduling`。`Unknown` 与 `Failed` 不同，因为调度器仍在等控制器恢复未放置的 Pod，而不是报告一个明确的失败。

要区分「准入问题」和「调度器层拼装问题」，把 PodGroup 状态与 Kueue 的 Workload status 和准入指标做关联。如果 Workload 仍是 inadmissible，问题就在 Coscheduling 上游：Kueue 还没准入该作业，所以修法大概率在配额、优先级、准入检查或拓扑配置上。如果 Workload 已准入且已有拓扑分配，但 PodGroup 仍停在 `Pending` 或 `Scheduling`，问题就在流水线更后面：Coscheduling 和 kube-scheduler 无法在已分配的放置和当前集群状态下凑齐足够的 Pod。

如果 `PodGroup` 进入 `Failed`，直接去查失败的 Pod，寻找应用故障、镜像或启动错误、节点中断这类常见问题。

### 用训练吞吐信号确认调度效果

训练框架是编排分布式训练的软件库，例如 [PyTorch](https://pytorch.org/)、[JAX](https://github.com/google/jax) 和 [Ray Train](https://docs.ray.io/en/latest/train/train.html)。只有监控来自这些框架的信号，你才能判断 GPU 周期是在产出已完成的训练进展，还是被停滞的通信消耗掉了。

在这些框架中，[Ray](https://www.ray.io/) 的 [placement group](https://docs.ray.io/en/latest/ray-core/scheduling/placement-group.html) 模型比较独特，它直接映射到 gang scheduling，从而带来了调度感知的可观测性。`ray_placement_groups` 按 State（如 `PENDING`、`CREATED`、`REMOVED`）跟踪当前 placement group 数量。PENDING 的 placement group 持续增加，说明 Ray 在等待 placement group 资源变得可用。`ray_tasks` 按 State 跟踪任务，可用于判断在 placement group 仍处于 pending 时应用工作是否在堆积。

当这些信号一起上升时，说明 Ray 无法满足它的放置要求。这可能是 Coscheduling 拼装问题的下游效应，也可能是 Kueue 拓扑约束的问题，而不是简单的应用层变慢。

其他分布式训练框架（包括 [PyTorch DDP](https://pytorch.org/docs/stable/distributed.html)、Kubeflow operator 和 [Horovod](https://horovod.ai/)）并不暴露能直接反映 Kubernetes 调度器效果的指标。它们确实提供间接指标，也就是吞吐类指标，例如每秒 steps、每秒 samples、每秒 tokens。当这些吞吐指标下降，同时 GPU 互联带宽下降、并出现 PodGroup 超时，就提示调度是根因。PodGroup 超时确认 gang 未能在预期的调度窗口内完成拼装。把这些超时与 Kueue Workload 的拓扑分配以及 GPU、PCIe、网络遥测关联起来，可以帮你判断放置约束是否加剧了这次变慢。

> 💡 **译注**：为什么一定要绕到「框架侧的吞吐指标」才能判断调度是否成功？因为 Kueue 和 Coscheduling 的指标只描述**它们自己有没有做完该做的事**——准入通过、gang 拼装完成、Pod 绑定成功。但「绑定成功」不等于「跑得快」：Pod 可能被放进了正确的 rack 但恰好赶上 fabric 劣化，也可能因为拓扑标签打错而白白跨了机架，而这一切在 `PodGroup` 的 phase 上都显示 `Running`。GPU 利用率同样不可靠，它只能说明「周期被花掉了」，不能说明「周期产出了进展」。只有 steps/s、tokens/s 这类**应用语义**的吞吐，才能和「这一版训练本应多快」做对比。换句话说，前三层验证的是机制有没有生效，最后一层验证的是机制有没有价值。

## 原生 Kubernetes 调度：v1.35 到 v1.37 如何应对 AI 训练需求

Kueue 和 Coscheduling 是 out-of-tree 组件，与 Kubernetes 分开安装和管理。Kubernetes 正在开始加入原生调度器能力来应对本文描述的复杂调度要求，但这些特性仍然很早期。

Kubernetes v1.35 以 alpha 特性引入了[原生的 gang scheduling 支持](https://kubernetes.io/docs/concepts/scheduling-eviction/gang-scheduling/)。Kubernetes v1.36 为 AI 训练负载增加了几项相关的 alpha 特性，包括[拓扑感知调度](https://kubernetes.io/docs/concepts/workloads/workload-api/topology-aware-scheduling/)、workload-aware preemption，以及通过 feature gate 提供的初步 Job 控制器集成。v1.36 还加入了[原生 PodGroup API](https://kubernetes.io/docs/concepts/scheduling-eviction/podgroup-scheduling/)，它与 Coscheduling 插件所用的 out-of-tree PodGroup CRD 是两个不同的东西。Kubernetes v1.37 把 gang scheduling 和 workload-aware preemption 提升到 beta，位于 `GenericWorkload` feature gate 下，**该 gate 默认仍处于关闭状态**。

原生 TAS 实现让 kube-scheduler 能够理解集群的物理拓扑，并把 Pod 放进合适的拓扑 domain（例如机架或可用区），而不需要 Kueue 往 pod template 里写 node affinity 规则。

这些原生能力还不是本文描述的 Kueue + Coscheduling 路径的即插即用替代品。Gang scheduling 和 workload-aware preemption 在 v1.37 进入 beta，但默认不启用，且功能上与 Kueue 和 Coscheduling 仍有差距。拓扑感知的工作负载调度仍是 alpha。

Kueue 和 Coscheduling 依然是分布式训练调度的生产路径。它们的监控信号——准入队列深度、gang 拼装状态、拓扑放置和 GPU 吞吐——直接对应当前原生 API 暴露的概念。今天就在现有栈里建好可观测性的团队，未来评估或迁移到这些原生能力时会有一个可用的基线。

## 开始使用 gang scheduling 与拓扑感知放置

在 Kubernetes 中监控分布式 AI 训练调度，需要跨组件的可见性，而标准工具并不会天然把这些连起来：Kueue 的准入队列、Coscheduling 的 gang 拼装、GPU 互联，以及训练框架。在所有信号上打同一个拓扑标签，能帮你监控集群的 gang scheduling 与 TAS 活动，并确保训练作业高效推进。

上手请读 [Kueue 文档](https://kueue.sigs.k8s.io/docs/overview/)和 [Coscheduling 插件文档](https://github.com/kubernetes-sigs/scheduler-plugins/tree/master/pkg/coscheduling)。

本文最初发表在 [Datadog 博客](https://www.datadoghq.com/blog/monitor-tas-and-gang-scheduling-for-ai-training-in-kubernetes/)，那里有完整版本，包括如何在生产中监控和排查这套栈。

## 总结

- **两条要求各自对应一个组件，别混着排查。** TAS 决定「放在哪」，gang scheduling 决定「是否一起上」；前者由 Kueue 在准入时写入 pod template，后者由 Coscheduling 在绑定前兜住。故障征象不同，修法也不同。
- **拓扑标签是前提条件，不是 Kueue 的职责。** Kueue 只按标签划 domain，标签本身要由管理员或云厂商的 labeler 打上；打错或漏打时，作业会「成功放置」到错误的域，而所有指标都很健康。
- **基础设施指标看不到这类低效。** 它们度量活动量而非产出量，GPU 利用率高也可能只是在等通信。要么看框架侧的 steps/s、tokens/s，要么把 PodGroup 超时与 fabric 遥测关联起来。
- **六个 PodGroup phase 里 `Unknown` 最容易被误读。** 它表示部分调度成功、调度器仍在等控制器恢复，与 `Failed` 是两回事；先看 Kueue Workload 是否已准入，才能定位是在准入端还是绑定端。
- **原生能力现在还不能替代。** v1.37 的 beta 特性默认关闭且存在功能差距，TAS 仍是 alpha；把监控建在当前栈上，是未来迁移唯一省事的路径。
