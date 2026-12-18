# Kubernetes v1.36：更多驱动、更多新特性，DRA 的下一阶段

> 原文标题：Kubernetes v1.36: More Drivers, New Features, and the Next Era of DRA
> 原文链接：https://kubernetes.io/blog/2026/05/07/kubernetes-v1-36-dra-136-updates/
> 发布日期：2026-05-07
> 原文作者：The DRA team

---

## 核心要点

- v1.36 中 DRA 有 1 项毕业到 Stable、5 项毕业到 Beta：**Prioritized list** 稳定；Extended resource support、Partitionable devices、Device taints、Device binding conditions、Resource health status 进入 Beta。
- 新增 6 项 Alpha 能力：PodGroup 级别的 **ResourceClaim support for workloads**、把 CPU 与内存纳入 DRA 的 **Node allocatable resources**、**Resource pool status**（`ResourcePoolStatusRequest`）、attribute 的 list 类型与 CEL `includes()`、**确定性设备选择**，以及容器内可发现的**设备元数据**。
- Priority list 的价值在异构集群：可以写「优先给 H100，没有再退到 A100」，而不是把请求硬编码成某个具体型号。
- `ResourcePoolStatusRequest` 返回某个 driver 管理的每个池在某一时刻的设备计数——总数、已分配、可用、不可用——这是集群管理员呼声最高的可见性缺口。
- Extended resource 支持让运维可以先迁移集群到 DRA、再让应用按自己的节奏改用 ResourceClaim API，把迁移拆成两个独立的时间表。
- 路线图的重点是把现有特性推向 Beta/Stable、加固 DRA 的性能与可靠性，并与 workload-aware、topology-aware scheduling 深度集成。

## 导读

DRA（Dynamic Resource Allocation）在 v1.36 里同时完成了「收敛」与「扩张」两件事：一边把 Prioritized list、设备污点、可分区设备、绑定条件、资源健康状态这些既有概念推过 Beta/Stable 线；另一边把边界推出加速器之外——CPU 和内存开始走 DRA，ResourceClaim 也可以挂到 PodGroup 上，以支撑大规模 AI/ML 的拓扑调度。文章按「毕业」与「新增」两组逐条交代，最后讲路线图与参与方式。对正在管 GPU 机队或准备从 Device Plugin 迁移的人来说，这是一份密度很高的变更清单。

---

Dynamic Resource Allocation（DRA）从根本上改变了平台管理员在 Kubernetes 中处理硬件加速器和专用资源的方式。在 v1.36 这个版本里，DRA 继续成熟，带来一批特性毕业、关键的易用性改进，以及把 DRA 的灵活性延伸到内存、CPU 这类原生资源的新能力，另外还支持了 PodGroup 中的 ResourceClaim。

驱动的可用范围也在持续扩大。除了专用的计算加速器，生态里还包括对网络设备和其他硬件类型的支持，反映出整个方向正在走向更健壮、硬件无关的基础设施。

无论你是在管理庞大的 GPU 机队、需要更好地处理故障，还是只想找个更好的方式来定义资源回退选项，1.36 里 DRA 的升级都有适合你的部分。下面我们逐条看这些新特性和毕业情况。

## 特性毕业

社区一直在努力稳定 DRA 的核心概念。在 Kubernetes 1.36 中，若干备受期待的特性已毕业到 Beta 和 Stable。

![v1.36 的 DRA 特性版图：左侧 1 项 Stable、5 项 Beta 属收敛，右侧 6 项 Alpha 是能力扩张。](/images/posts/kubernetes/730-kubernetes-v1-36-dra-136-updates/01-graduation.svg)

### Prioritized list（稳定）

硬件异构在大多数集群里是现实。[Prioritized list](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#prioritized-list) 特性让你在请求设备时能放心地定义回退偏好。不用把请求硬编码成某个设备型号，你可以指定一组有顺序的偏好（比如「给我一块 H100，没有的话退到 A100」）。调度器会按顺序评估这些请求，大幅提升调度灵活性和集群利用率。

### Extended resource support（Beta）

随着 DRA 成为资源分配的标准，与遗留系统之间搭桥就变得至关重要。DRA 的 [Extended resource](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#extended-resource) 特性允许用户仍然通过 Pod 上传统的 extended resource 来请求资源。这带来了一条渐进式迁移到 DRA 的路径：集群运维可以把集群迁到 DRA，而让应用开发者按自己的节奏采纳 ResourceClaim API。

> 💡 **译注**：为什么「渐进迁移」这一步非有不可？Device Plugin 的 `nvidia.com/gpu: 1` 这种写法在无数 Helm chart、Operator 和 CI 模板里硬编码着，不可能一次性改完。Extended resource 这层兼容让集群侧的资源模型先换掉，而应用侧的 YAML 暂时不动——两个变更被解耦成两条独立的时间表，这是任何大规模基础设施迁移能否落地的关键。

### Partitionable devices（Beta）

硬件加速器很强，但有时单个工作负载并不需要一整块设备。[Partitionable devices](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#partitionable-devices) 特性为「按工作负载需求把物理硬件动态切成更小的逻辑实例」（例如 Multi-Instance GPU）提供了原生 DRA 支持。这让管理员能够安全、高效地在多个 Pod 之间共享昂贵的加速器。

### Device taints（Beta）

就像你可以给 Kubernetes Node 打污点，你也可以把污点直接打在特定的 DRA 设备上。[Device taints and tolerations](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/device-taints/#device-taints-and-tolerations) 让集群管理员能更有效地管理硬件。你可以给故障设备打上污点，防止它们被分配给普通 claim；也可以把特定硬件保留给专属团队、专用工作负载或实验用途。最终，只有带匹配 toleration 的 Pod 才被允许申领这些打过污点的设备。

### Device binding conditions（Beta）

为了提升调度可靠性，Kubernetes 调度器可以用 [Binding conditions](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/how-dra-works/#device-binding-conditions) 特性，把「将 Pod 承诺到某个 Node」这个动作推迟到其所需的外部资源——例如可挂载设备或 FPGA——完全就绪之后。通过把资源就绪状态显式建模，这避免了过早绑定导致的 Pod 失败，使部署过程更健壮、更可预测。

### Resource health status（Beta）

知道设备何时故障或变得不健康，对跑在专用硬件上的工作负载至关重要。[Resource health status](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-observability/#device-health-monitoring) 让 Kubernetes 直接把设备健康信息暴露在 Pod status 里，给用户和控制器提供了快速识别并响应硬件故障的关键可见性。该特性支持人类可读的健康状态消息，让你不必扎进复杂的驱动日志就能诊断问题。

## 新特性

除了稳定既有能力，v1.36 还引入了扩展 DRA 边界的基础性新特性。这些都是 Alpha 特性，位于默认关闭的特性门控之后。

### 工作负载的 ResourceClaim 支持

为了优化依赖严格拓扑调度的大规模 AI/ML 工作负载，[工作负载的 ResourceClaim 支持](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-api/#workload-resource-claims) 特性让 Kubernetes 能够无缝地在海量 Pod 集合之间管理共享资源。通过把 ResourceClaim 或 ResourceClaimTemplate 与 PodGroup 关联，该特性消除了此前的扩展瓶颈——比如可以共享同一个 claim 的 Pod 数量上限——也免去了专用编排器手工管理 claim 的负担。

### Node 可分配资源

凭什么 DRA 只能管外部加速器？在 v1.36 中，我们引入了用 DRA API 管理*节点可分配*基础设施资源（如 CPU 与内存）的第一个版本。通过 DRA 的 [Node allocatable resources](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/how-dra-works/#node-allocatable-resources) 特性把 CPU 与内存分配纳入 DRA 版图，用户就能对标准计算资源使用 DRA 的高级放置、NUMA 感知和优先级语义，为极其精细的性能调优铺路。

### DRA 资源可用性可见性

集群管理员呼声最高的功能之一，就是能更好地看到硬件容量。新的 [Resource pool status](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-observability/#resource-pool-status) 特性让你可以查询 DRA 资源池中设备的可用情况。通过创建一个 `ResourcePoolStatusRequest` 对象，你能拿到某个 driver 所管理的每个池在某一时刻的设备计数快照——总数、已分配、可用和不可用。这让与仪表盘和容量规划工具的集成更容易实现。

![ResourcePoolStatusRequest 的查询路径：请求按 driver 打到各资源池，返回的是某一时刻的计数快照，而不是实时订阅。](/images/posts/kubernetes/730-kubernetes-v1-36-dra-136-updates/02-pool-status.svg)

> 💡 **译注**：注意这是「某一时刻的快照」而不是持续订阅。这种设计取舍很关键：容量规划与看板只需要周期性采样，用 CRD 请求-响应模型实现简单、不会因为成千上万个集群的长期 watch 而压垮 API server；代价是它不能用来做实时告警，需要秒级反应请走监控指标而非这个 API。

### Attribute 的 list 类型

ResourceClaim 的约束求值已作调整，以更好地处理标量和列表两种取值：`matchAttribute` 现在检查**非空交集**，`distinctAttribute` 检查两两互不相交的值。

同时引入了一个 CEL 函数 `includes()`，让设备选择器在某个 attribute 于标量表示和列表表示之间变化时仍能继续工作。（`includes()` 函数仅在 DRA 的表达式求值上下文中可用。）

### 确定性设备选择

Kubernetes 调度器已更新为按资源池名和 ResourceSlice 名的字典序来评估设备。这一改动让 driver 能够主动影响调度过程，从而提升吞吐并获得更优的调度决策。ResourceSlice controller toolkit 会自动生成名字，这些名字精确反映 driver 作者指定的设备顺序。

### 容器内可发现的设备元数据

跑在带 DRA 设备节点上的工作负载，常常需要在不查询 Kubernetes API 的前提下发现所分配设备的细节，比如 PCI 总线地址或网络接口配置。通过 [Device metadata](https://kubernetes.io/docs/concepts/resource-management/dynamic-resource-allocation/dra-features/#device-metadata)，Kubernetes 定义了一套标准协议，规定 DRA driver 如何把设备属性以带版本号的 JSON 文件形式，暴露在众所周知的路径上。用 [DRA kubelet plugin library](https://pkg.go.dev/k8s.io/dynamic-resource-allocation/kubeletplugin) 构建的驱动会透明地获得这个行为；它们只需提供元数据，库负责文件布局、CDI bind-mount、版本管理和生命周期。这为应用提供了一种一致、与驱动无关的方式来发现和消费设备元数据，消除了编写自定义控制器、或通过 attribute 去查 ResourceSlice 对象才能拿到元数据的需要。

## 下一步

这个版本带来了一大批新的 Dynamic Resource Allocation（DRA）特性，而势头还在积累。展望未来，我们的路线图重点是把现有特性推向 Beta 和 Stable，同时加固 DRA 的性能、可扩展性和可靠性。接下来几个周期的一个关键优先项，是与 *workload aware* 和 *topology aware scheduling* 深度集成。

我们的一个大目标是把用户从 Device Plugin 迁到 DRA，而我们希望你能参与进来。无论你现在在维护一个驱动，还是刚开始探索各种可能性，你的输入都很重要。与我们一起塑造下一代资源管理。现在就联系我们，一起协作开发、提供反馈，或者动手写你的第一个 DRA driver。

## 参与进来

一个好的起点是加入 WG Device Management 的 [Slack 频道](https://kubernetes.slack.com/archives/C0409NGC1TK)和[会议](https://docs.google.com/document/d/1qxI87VqGtgN7EAJlqVfxx86HGKEAc2A3SKru8nJHNkQ/edit?tab=t.0#heading=h.tgg8gganowxq)，会议时间分别照顾 Americas/EMEA 和 EMEA/APAC 时区。

并非所有增强想法都已经有对应 issue，所以如果你想帮忙或者自己有些想法，来跟我们聊聊！我们在各个层面都有活要干，从困难的核心改动到 kubectl 的易用性改进，新手也能接手。

---

## 总结

- **1 Stable + 5 Beta 是「概念收敛」**：优先级列表、可分区设备、设备污点、绑定条件、资源健康状态都已定型，可以开始按稳定语义设计生产方案了。
- **CPU 与内存进 DRA 是最有想象空间的一条**：NUMA 感知与优先级语义首次适用于标准计算资源，但仍是 Alpha，别急着替换既有的 CPU/Memory Manager 配置。
- **PodGroup × ResourceClaim 解决的是规模上限**：解除「可共享一个 claim 的 Pod 数」限制，把 claim 管理从专用编排器手里接过来，这是大规模 AI/ML 拓扑调度的前提。
- **`ResourcePoolStatusRequest` 是快照不是订阅**：适合容量规划与看板，不适合秒级告警；需要实时性请用指标而非这个 API。
- **迁移路径已经铺好**：Extended resource 兼容层让集群先迁、应用后迁，两个时间表解耦，这是 Device Plugin → DRA 能否在大规模落地的前提。
- 剩余风险在于 Alpha 边界：新特性多在默认关闭的门控后，且确定性选择、attribute list 语义都改动了既有求值行为，升级前务必在测试集群验证选择器表达式。
