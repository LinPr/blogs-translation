# Kubernetes Topology Manager 进入 Beta——对齐起来！

> 原文标题：Kubernetes Topology Manager Moves to Beta - Align Up!
> 原文链接：https://kubernetes.io/blog/2020/04/01/kubernetes-1-18-feature-topology-manager-beta/
> 发布日期：2020-04-01
> 原文作者：Kevin Klues（NVIDIA）、Victor Pickard（Red Hat）、Conor Nolan（Intel）

---

## 核心要点

- `TopologyManager` 在 Kubernetes 1.18 升为 Beta，解决了 CPU Manager 与 Device Manager 各自独立分配、在多路（multi-socket）机器上把 CPU 和外设分到不同 NUMA 节点的老问题。
- 提供四种策略：`none`（默认，不做任何对齐）、`best-effort`（尽力对齐但一定放行）、`restricted`（对不齐就拒绝）、`single-numa-node`（全部资源必须来自同一个 NUMA 节点）。
- 策略通过 kubelet 的全局 flag `--topology-manager-policy` 设置，作用于节点上**所有** Pod，无法按 Pod 或容器粒度区分——这是 1.18 阶段最大的限制。
- 触发对齐有两个前提：外设必须由已集成 Topology Manager 的 device plugin 提供（当时只有 NVIDIA GPU 与 Intel SRIOV 两个），CPU 则要求 `CPUManager` 开启 `--static` 策略且 Pod 属于 Guaranteed QoS 类。
- 工作方式是准入时循环：对每个容器收集各 `HintProvider` 的 `TopologyHints`，按策略 merge 出最窄的 hint，再让 provider 按该 hint 分配资源。
- 不对齐的 Pod 会被拒入并进入 `Terminated` 状态、原因是 `TopologyAffinityError`，且调度器不会重试——必须靠 Deployment 副本或外部控制循环重新触发。

## 导读

延迟敏感型负载（NFV、5G、AI 推理）的性能瓶颈常常不在 CPU 本身，而在「CPU 拿到的内存是不是它本地的那块」。多路服务器上，CPU 0-3 与 CPU 4-7 各自挂着自己的本地内存，GPU 和网卡也各自归属某个 NUMA 节点；如果 kubelet 在没有协调的情况下分别把 CPU 和设备分出去，就可能出现「CPU 在 node 0、网卡在 node 1」的跨节点组合，每一次数据搬运都要穿过互联。`TopologyManager` 就是在准入阶段把这类错误组合挡下来的组件。这篇文章从 NUMA 基础讲起，依次给出四种策略、实现细节（`TopologyHint`、`HintProvider`、`Policy.Merge`）以及当时的已知限制与后续路线。

---

## 那么，NUMA 是什么，我为什么要关心？

NUMA 这个词代表 Non-Uniform Memory Access（非统一内存访问）。它是多 CPU 系统上的一项技术，允许不同 CPU 以不同速度访问内存的不同部分。任何直接连接到某个 CPU 的内存被认为是该 CPU 的 "本地" 内存，可以非常快地访问。任何没有直接连接到某个 CPU 的内存被认为是 "非本地" 的，访问时间取决于要穿过多少个互联（interconnect）才能到达它。在现代系统上，"本地" 与 "非本地" 内存的概念还可以扩展到网卡（NIC）、GPU 这类外设。为了获得高性能，CPU 与设备的分配应当让它们能访问同一块本地内存。

NUMA 系统上的所有内存被划分为一组 "NUMA 节点"（NUMA node），每个节点代表一组 CPU 或设备的本地内存。我们称某个 CPU 属于某个 NUMA 节点，是指它的本地内存与那个 NUMA 节点关联。

我们判断某个外设属于哪个 NUMA 节点，依据是到达它所需穿过的最少互联数量。

例如在图 1 中，CPU 0-3 属于 NUMA node 0，CPU 4-7 属于 NUMA node 1。同样，GPU 0 与 NIC 0 属于 NUMA node 0，因为它们挂在 Socket 0 上，而 Socket 0 的 CPU 全都属于 NUMA node 0。NUMA node 1 上的 GPU 1 与 NIC 1 同理。

{{< figure src="/images/posts/kubernetes/325-kubernetes-1-18-feature-topology-manager-beta/01-numa-topology.svg"
    caption="图 1：双路、各 4 核、2 个 GPU、2 个网卡的示例系统。Socket 0 上的 CPU、GPU 0、NIC 0 同属 NUMA node 0，Socket 1 上的 CPU、GPU 1、NIC 1 同属 NUMA node 1。" >}}

尽管上面的例子展示了 NUMA 节点与 Socket 一一对应，但在一般情况下这并不必然成立。一个 NUMA 节点上可能有多个 socket，单个 socket 的不同 CPU 也可能连到不同的 NUMA 节点。此外，Sub-NUMA Clustering 这类新兴技术（[近期的 Intel CPU 已支持](https://software.intel.com/en-us/articles/intel-xeon-processor-scalable-family-technical-overview)）允许单个 CPU 关联到多个 NUMA 节点，只要它到这两个节点的内存访问时间相同（或差异可忽略）。

`TopologyManager` 就是为处理上述所有场景而构建的。

> 💡 **译注**：为什么 NUMA 错配的代价这么大？跨节点访问内存要走 CPU 之间的互联（Intel 的 UPI、AMD 的 Infinity Fabric），带宽更低、延迟高出几十到上百纳秒。对普通 Web 服务这只是噪声，但对每秒要处理几十万个报文的 DPDK/NFV 转发面、或者需要持续高吞吐喂 GPU 的推理服务，它会直接变成抖动和丢包。所以 `TopologyManager` 的目标不是「让分配更优雅」，而是消除一类会让 SLA 破防的隐性劣化。

## 对齐起来！这是「团队」（TeaM）作战！

如前所述，`TopologyManager` 允许用户按 NUMA 节点对齐 CPU 与外设的分配。可用的策略有以下几种：

- **`none`：** 该策略不会尝试做任何资源对齐。效果等同于 `TopologyManager` 完全不存在。这是默认策略。
- **`best-effort`：** 在该策略下，`TopologyManager` 会尽可能把分配对齐到 NUMA 节点上，但即使部分已分配的资源不在同一个 NUMA 节点上，也始终允许 Pod 启动。
- **`restricted`：** 该策略与 `best-effort` 相同，区别在于：如果分配的资源无法正确对齐，它会拒绝 Pod 准入。与 `single-numa-node` 不同的是，如果**根本不可能**在单个 NUMA 节点上满足该分配请求（例如请求 2 个设备，而系统上仅有的 2 个设备位于不同 NUMA 节点），部分分配可以来自多个 NUMA 节点。
- **`single-numa-node`：** 该策略限制最严，只有当**所有**请求的 CPU 与设备都能从恰好一个 NUMA 节点分配时，才允许 Pod 准入。

需要特别注意的是：所选策略是**按 Pod spec 中的每个容器分别应用**的，而不是把所有容器的资源合在一起做对齐。

此外，单个策略是通过全局的 **`kubelet`** flag 应用到节点上**所有** Pod 的，用户无法按 Pod（或按容器）选择不同策略。我们希望将来能放宽这个限制。

设置上述策略的 **`kubelet`** flag 如下：

```
--topology-manager-policy=
    [none | best-effort | restricted | single-numa-node]
```

另外，**`TopologyManager`** 受一个 feature gate 保护。该 feature gate 从 Kubernetes 1.16 起就已存在，但直到 1.18 才默认启用。

可以按如下方式启用或禁用该 feature gate（更详细的说明见[这里](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)）：

```
--feature-gates="...,TopologyManager=<true|false>"
```

为了按所选策略触发对齐，用户必须按特定要求在自己的 Pod spec 中请求 CPU 与外设。

对外设而言，这意味着要从 device plugin 提供的可用资源中请求设备（例如 **`intel.com/sriov`**、**`nvidia.com/gpu`** 等）。只有该 device plugin 已经过扩展、正确集成了 **`TopologyManager`**，这才行得通。目前已知带有该扩展的插件只有 [Nvidia GPU device plugin](https://github.com/NVIDIA/k8s-device-plugin/blob/5cb45d52afdf5798a40f8d0de049bce77f689865/nvidia.go#L74) 和 [Intel SRIOV network device plugin](https://github.com/intel/sriov-network-device-plugin/blob/30e33f1ce2fc7b45721b6de8c8207e65dbf2d508/pkg/resources/pciNetDevice.go#L80)。如何扩展 device plugin 以集成 **`TopologyManager`** 的细节见[这里](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/#device-plugin-integration-with-the-topology-manager)。

对 CPU 而言，这要求 **`CPUManager`** 已启用其 **`--static`** 策略，并且 Pod 运行在 Guaranteed QoS 类中（即所有 CPU 与内存的 **`limits`** 等于各自对应的 **`requests`**）。CPU 还必须以整数形式请求（例如 **`1`**、**`2`**、**`1000m`** 等）。如何设置 **`CPUManager`** 策略见[这里](https://kubernetes.io/docs/tasks/administer-cluster/cpu-management-policies/#cpu-management-policies)。

例如，假设 **`CPUManager`** 已启用 **`--static`** 策略，且 **`gpu-vendor.com`** 与 **`nic-vendor.com`** 的 device plugin 都已正确扩展以集成 **`TopologyManager`**，那么下面的 Pod spec 就足以触发 **`TopologyManager`** 执行所选策略：

```
spec:
   containers:
   - name: numa-aligned-container
     image: alpine
     resources:
         limits:
             cpu: 2
             memory: 200Mi
             gpu-vendor.com/gpu: 1
             nic-vendor.com/nic: 1
```

沿用上一节的图 1，这会得到以下对齐分配之一：

```
{cpu: {0, 1}, gpu: 0, nic: 0}
{cpu: {0, 2}, gpu: 0, nic: 0}
{cpu: {0, 3}, gpu: 0, nic: 0}
{cpu: {1, 2}, gpu: 0, nic: 0}
{cpu: {1, 3}, gpu: 0, nic: 0}
{cpu: {2, 3}, gpu: 0, nic: 0}

{cpu: {4, 5}, gpu: 1, nic: 1}
{cpu: {4, 6}, gpu: 1, nic: 1}
{cpu: {4, 7}, gpu: 1, nic: 1}
{cpu: {5, 6}, gpu: 1, nic: 1}
{cpu: {5, 7}, gpu: 1, nic: 1}
{cpu: {6, 7}, gpu: 1, nic: 1}
```

就这样！照着这个模式做，**`TopologyManager`** 就会在请求拓扑感知设备与独占 CPU 的容器之间确保 NUMA 对齐。

**注意：** 如果 Pod 被某个 **`TopologyManager`** 策略拒绝，它会被置为 **`Terminated`** 状态，并带上一条 Pod 准入错误，原因是 "**`TopologyAffinityError`**"。一旦 Pod 进入该状态，Kubernetes 调度器不会再尝试重新调度它。因此建议使用带副本的 [**`Deployment`**](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#creating-a-deployment)，这样在这类失败发生时可以触发 Pod 重新部署。也可以实现一个[外部控制循环](https://kubernetes.io/docs/concepts/architecture/controller/)，对带有 **`TopologyAffinityError`** 的 Pod 触发重新部署。

## 这很不错，那它在底层是怎么工作的？

**`TopologyManager`** 执行的主要逻辑伪代码如下：

```
for container := range append(InitContainers, Containers...) {
    for provider := range HintProviders {
        hints += provider.GetTopologyHints(container)
    }

    bestHint := policy.Merge(hints)

    for provider := range HintProviders {
        provider.Allocate(container, bestHint)
    }
}
```

下图概括了这个循环经历的步骤：

{{< figure src="/images/posts/kubernetes/325-kubernetes-1-18-feature-topology-manager-beta/02-admission-loop.svg"
    caption="准入循环：先向所有 HintProvider 收集候选，再由策略合并出最窄的「最佳」hint，最后让各 provider 按该 hint 执行分配；任一步失败都要回滚。" >}}

具体步骤如下：

1. 遍历 Pod 中的所有容器。
2. 对每个容器，针对它请求的每种拓扑感知资源类型（例如 **`gpu-vendor.com/gpu`**、**`nic-vendor.com/nic`**、**`cpu`** 等），从一组 "**`HintProviders`**" 收集 "**`TopologyHints`**"。
3. 用所选策略合并收集到的 **`TopologyHints`**，找出能在所有资源类型之间对齐分配的 "最佳" hint。
4. 再遍历一遍 hint provider 集合，指示它们以合并后的 hint 为指引去分配各自控制的资源。
5. 该循环在 Pod 准入时运行；如果任一步失败，或按所选策略无法满足对齐，就拒绝该 Pod 准入。此前已分配的资源会被相应地清理掉。

下面几节会详细说明 **`TopologyHints`** 与 **`HintProviders`** 的确切结构，以及每种策略所用合并策略的细节。

### TopologyHints

一个 **`TopologyHint`** 编码了一组约束，从这些约束出发才能满足某个资源请求。目前我们考虑的唯一约束就是 NUMA 对齐。它的定义如下：

```
type TopologyHint struct {
    NUMANodeAffinity bitmask.BitMask
    Preferred bool
}
```

**`NUMANodeAffinity`** 字段包含一个 NUMA 节点位图，表示该资源请求可以在哪些 NUMA 节点上被满足。例如，在 2 个 NUMA 节点的系统上，可能的掩码包括：

```
{00}, {01}, {10}, {11}
```

**`Preferred`** 字段是一个布尔值，编码该 hint 是否 "首选"。在 **`best-effort`** 策略下，生成 "最佳" hint 时首选 hint 会优先于非首选 hint。在 **`restricted`** 与 **`single-numa-node`** 策略下，非首选 hint 会被拒绝。

一般来说，**`HintProviders`** 通过查看当前可用、能满足某资源请求的资源集合来生成 **`TopologyHints`**。更具体地说，它们会为该资源请求可以满足的每一种 NUMA 节点掩码各生成一个 **`TopologyHint`**。如果某个掩码无法满足请求，就省略它。例如，在 2 个 NUMA 节点的系统上，被要求分配 2 个资源时，**`HintProvider`** 可能给出如下 hint。这些 hint 编码了「两个资源可以来自同一个 NUMA 节点（0 或 1），也可以分别来自不同的 NUMA 节点（但我们更希望它们来自同一个）」：

```
{01: True}, {10: True}, {11: False}
```

目前，所有 **`HintProviders`** 都会在且仅在 **`NUMANodeAffinity`** 编码的是能满足该资源请求的**最小** NUMA 节点集合时，把 **`Preferred`** 设为 **`True`**。正常情况下，只有当位图中只设置了一个 NUMA 节点的 **`TopologyHints`** 才会是 **`True`**。不过，如果满足该资源请求的唯一办法就是跨多个 NUMA 节点（例如请求 2 个设备，而系统上仅有的 2 个设备位于不同 NUMA 节点），它也可能是 **`True`**：

```
{0011: True}, {0111: False}, {1011: False}, {1111: False}
```

**注意：** 以这种方式设置 **`Preferred`** 字段*并非*基于当前可用资源集合，而是基于「能否在某个最小 NUMA 节点集合上物理地分配所请求数量的资源」这一能力。

这样一来，如果真正的首选分配要等其他容器释放资源才能满足，**`HintProvider`** 就有可能返回一个**所有** **`Preferred`** 字段都为 **`False`** 的 hint 列表。例如，考虑图 1 中系统的如下场景：

1. 除 2 个 CPU 外，其余 CPU 都已分配给容器
2. 剩余这 2 个 CPU 位于不同的 NUMA 节点
3. 新来一个容器请求 2 个 CPU

此时唯一生成的 hint 会是 **`{11: False}`**，而不是 **`{11: True}`**。原因在于：该系统**确实**可以从同一个 NUMA 节点分配 2 个 CPU（只是在当前分配状态下暂时不行）。其思路是：与其让 Pod 以次优对齐被调度，不如拒绝本次准入、等最小对齐可以被满足时再重试部署。

### HintProviders

**`HintProvider`** 是 **`kubelet`** 内部的一个组件，负责与 **`TopologyManager`** 协同完成对齐的资源分配。目前 Kubernetes 中仅有的 **`HintProviders`** 是 **`CPUManager`** 与 **`DeviceManager`**。我们计划很快加入对 **`HugePages`** 的支持。

如前所述，**`TopologyManager`** 既从 **`HintProviders`** 收集 **`TopologyHints`**，也用一个合并出的 "最佳" hint 触发它们执行对齐的资源分配。为此，**`HintProviders`** 实现如下接口：

```
type HintProvider interface {
    GetTopologyHints(*v1.Pod, *v1.Container) map[string][]TopologyHint
    Allocate(*v1.Pod, *v1.Container) error
}
```

注意 **`GetTopologyHints()`** 返回的是 **`map[string][]TopologyHint`**。这允许单个 **`HintProvider`** 为多种资源类型提供 hint，而不只是一种。例如 **`DeviceManager`** 就需要这一点，以便为其插件注册的每种资源类型回传 hint。

**`HintProviders`** 在生成 hint 时，只考虑系统上*当前*可用资源的对齐可能性，已分配给其他容器的资源不纳入考虑。

例如，考虑图 1 中的系统，有下面两个容器向它请求资源：

|  |  |
| --- | --- |
| **`Container0`** | **`Container1`** |
| ``` spec:     containers:     - name: numa-aligned-container0       image: alpine       resources:           limits:               cpu: 2               memory: 200Mi               gpu-vendor.com/gpu: 1               nic-vendor.com/nic: 1 ``` | ``` spec:     containers:     - name: numa-aligned-container1       image: alpine       resources:           limits:               cpu: 2               memory: 200Mi               gpu-vendor.com/gpu: 1               nic-vendor.com/nic: 1 ``` |

如果 **`Container0`** 是系统上第一个参与分配的容器，那么针对 spec 中三种拓扑感知资源类型，会生成如下 hint 集合：

```
               cpu: {{01: True}, {10: True}, {11: False}}
gpu-vendor.com/gpu: {{01: True}, {10: True}}
nic-vendor.com/nic: {{01: True}, {10: True}}
```

由此得到的对齐分配是：

```
{cpu: {0, 1}, gpu: 0, nic: 0}
```

在考虑 **`Container1`** 时，这些资源就被视为不可用，因此只会生成如下 hint 集合：

```
               cpu: {{01: True}, {10: True}, {11: False}}
gpu-vendor.com/gpu: {{10: True}}
nic-vendor.com/nic: {{10: True}}
```

由此得到的对齐分配是：

```
{cpu: {4, 5}, gpu: 1, nic: 1}
```

**注意：** 与本节点开头给出的伪代码不同，对 **`Allocate()`** 的调用实际上并不直接接收合并后的 "最佳" hint 作为参数。取而代之，**`TopologyManager`** 实现了如下 **`Store`** 接口，**`HintProviders`** 可以通过它查询某个容器已经生成的 hint：

```
type Store interface {
    GetAffinity(podUID string, containerName string) TopologyHint
}
```

把它拆成独立的 API 调用，使得在 Pod 准入循环之外也能访问该 hint。这对调试很有用，也方便在 **`kubectl`** 这类工具中报告生成的 hint（目前尚未提供）。

### Policy.Merge

给定策略所定义的合并策略，决定了它如何把所有 **`HintProviders`** 生成的 **`TopologyHints`** 合并成单个 **`TopologyHint`**，用以指导对齐的资源分配。

所有受支持策略的通用合并策略开头都是一样的：

1. 对每种资源类型生成的 **`TopologyHints`** 取笛卡尔积（cross-product）
2. 对笛卡尔积中的每个条目，把各 **`TopologyHint`** 的 NUMA 亲和性做 **`bitwise-and`**，作为结果 "合并" hint 的 NUMA 亲和性。
3. 如果某条目中所有 hint 的 **`Preferred`** 都是 **`True`**，则把结果 "合并" hint 的 **`Preferred`** 设为 **`True`**。
4. 如果某条目中哪怕只有一个 hint 的 **`Preferred`** 是 **`False`**，则把结果 "合并" hint 的 **`Preferred`** 设为 **`False`**。如果 "合并" hint 的 NUMA 亲和性全为 0，也把 **`Preferred`** 设为 **`False`**。

沿用上一节的例子，**`Container0`** 的 hint 生成为：

```
               cpu: {{01: True}, {10: True}, {11: False}}
gpu-vendor.com/gpu: {{01: True}, {10: True}}
nic-vendor.com/nic: {{01: True}, {10: True}}
```

上述算法会得到如下笛卡尔积条目与 "合并" hint：

|  |  |
| --- | --- |
| 笛卡尔积条目 **`{cpu, gpu-vendor.com/gpu, nic-vendor.com/nic}`** | "合并" hint |
| **`{{01: True}, {01: True}, {01: True}}`** | **`{01: True}`** |
| **`{{01: True}, {01: True}, {10: True}}`** | **`{00: False}`** |
| **`{{01: True}, {10: True}, {01: True}}`** | **`{00: False}`** |
| **`{{01: True}, {10: True}, {10: True}}`** | **`{00: False}`** |
|  |  |
| **`{{10: True}, {01: True}, {01: True}}`** | **`{00: False}`** |
| **`{{10: True}, {01: True}, {10: True}}`** | **`{00: False}`** |
| **`{{10: True}, {10: True}, {01: True}}`** | **`{00: False}`** |
| **`{{10: True}, {10: True}, {10: True}}`** | **`{01: True}`** |
|  |  |
| **`{{11: False}, {01: True}, {01: True}}`** | **`{01: False}`** |
| **`{{11: False}, {01: True}, {10: True}}`** | **`{00: False}`** |
| **`{{11: False}, {10: True}, {01: True}}`** | **`{00: False}`** |
| **`{{11: False}, {10: True}, {10: True}}`** | **`{10: False}`** |

一旦这组 "合并" hint 生成完毕，就由当前所用的具体 **`TopologyManager`** 策略决定把哪一个视为 "最佳" hint。

一般来说，这包括：

1. 按 "narrowness"（窄度）对合并 hint 排序。窄度定义为 hint 的 NUMA 亲和性掩码中置位的位数。置位数越少，hint 越窄。对于置位数相同的 hint，低位上置位更多的那个被认为更窄。
2. 按 **`Preferred`** 字段对合并 hint 排序。**`Preferred`** 为 **`True`** 的 hint 比 **`Preferred`** 为 **`False`** 的 hint 更可能成为候选。
3. 选择窄度最窄、且 **`Preferred`** 取值最好的那个 hint。

对 **`best-effort`** 策略而言，该算法总是会选出*某个* hint 作为 "最佳" hint，并让 Pod 准入。这个 "最佳" hint 随后会提供给 **`HintProviders`**，供它们据此做出资源分配。

然而，对 **`restricted`** 与 **`single-numa-node`** 策略而言，任何被选中但 **`Preferred`** 为 **`False`** 的 hint 都会被立即拒绝，导致 Pod 准入失败、不分配任何资源。此外，**`single-numa-node`** 还会拒绝亲和性掩码中设置了多于一个 NUMA 节点的 hint。

在上面的例子中，该 Pod 会被所有策略以 hint **`{01: True}`** 准入。

## 即将到来的增强

1.18 发布并升为 Beta 带来了不少好的增强与修复，但仍存在若干限制（描述见[这里](https://kubernetes.io/docs/tasks/administer-cluster/topology-manager/#known-limitations)）。我们已经在着手解决这些限制以及更多问题。

本节逐一介绍我们计划在不久的将来为 **`TopologyManager`** 实现的一组增强。这份列表并不穷尽，但能很好地说明我们的方向。它按我们预期每项增强完成的时间顺序排列。

如果你想参与帮助这些增强中的任何一项，请[参加每周的 Kubernetes SIG-node 会议](https://github.com/kubernetes/community/tree/master/sig-node)，了解更多并成为社区努力的一部分！

### 支持设备特定约束

目前，NUMA 亲和性是 **`TopologyManager`** 做资源对齐时考虑的唯一约束。此外，可以对 **`TopologyHint`** 做的唯一可扩展增强都涉及*节点级*约束，例如跨设备类型的 PCIe 总线对齐。试图在这个结构体里加入任何*设备特定*约束（例如一组 GPU 设备内部的 NVLINK 拓扑）将是难以处理的。

因此，我们提出对 device plugin 接口做一项扩展，让插件能够声明其拓扑感知的分配偏好，而不必把任何设备特定的拓扑信息暴露给 kubelet。这样，**`TopologyManager`** 就可以被限制为只处理通用的节点级拓扑约束，同时仍有办法把设备特定的拓扑约束纳入其分配决策。

该提案的细节见[这里](https://github.com/kubernetes/enhancements/pull/1121)，预计最早在 Kubernetes 1.19 可用。

### hugepages 的 NUMA 对齐

如前所述，目前 **`TopologyManager`** 仅有的两个 **`HintProviders`** 是 **`CPUManager`** 与 **`DeviceManager`**。不过，加入 hugepages 支持的工作正在进行中。这项工作完成后，**`TopologyManager`** 将终于能够把内存、hugepages、CPU 和 PCI 设备全部落在同一个 NUMA 节点上。

这项工作的 [KEP](https://github.com/kubernetes/enhancements/blob/253f1e5bdd121872d2d0f7020a5ac0365b229e30/keps/sig-node/20200203-memory-manager.md) 正在评审中，一个原型正在推进，以便尽快落地该特性。

### 调度器感知

目前 **`TopologyManager`** 充当 Pod 准入控制器。它不直接参与「Pod 该被放到哪里」的调度决策。相反，当 Kubernetes 调度器（或部署中运行的任何调度器）把 Pod 放到某个节点上运行后，**`TopologyManager`** 才决定该 Pod 应被 "准入" 还是 "拒绝"。如果 Pod 因缺少可用的 NUMA 对齐资源而被拒绝，事情就会变得有点意思。这个 Kubernetes [issue](https://github.com/kubernetes/kubernetes/issues/84869) 很好地突出并讨论了这种情形。

那么该如何解决这个限制？[Kubernetes Scheduling Framework](https://github.com/kubernetes/enhancements/blob/master/keps/sig-scheduling/20180409-scheduling-framework.md) 可以救场！该框架提供了一组新的 plugin API，与现有 Kubernetes Scheduler 集成，允许实现 NUMA 对齐这类调度特性，而不必退回到其他可能不那么讨喜的方案，包括自己写调度器，甚至更糟——fork 一份代码来塞进自己的调度器秘方。

如何实现这些扩展以与 **`TopologyManager`** 集成，细节尚未确定。我们仍需回答诸如以下问题：

- 在 **`TopologyManager`** 与调度器中，我们是否需要重复的逻辑来判定设备亲和性？
- 我们是否需要一套新 API，把 **`TopologyHints`** 从 **`TopologyManager`** 传递给调度器插件？

该特性的工作应在接下来几个月内启动，敬请关注！

### 按 Pod 的对齐策略

如前所述，单个策略是通过全局 **`kubelet`** flag 应用到节点上*所有* Pod 的，用户无法按 Pod（或按容器）选择不同策略。

我们同意这会是个很棒的特性，但在它可实现之前，还有不少障碍需要跨越。最大的障碍是：该增强需要改动 API，以便能在 Pod spec 或其关联的 **`RuntimeClass`** 中表达所需的对齐策略。

我们才开始围绕该特性进行认真讨论，即便一切顺利，它也还需要好几个版本才能可用。

## 结论

随着 **`TopologyManager`** 在 1.18 升为 Beta，我们鼓励大家都来试一试，并期待你的任何反馈。过去几个版本中我们做了大量修复与增强，大幅提升了 **`TopologyManager`** 及其 **`HintProviders`** 的功能与可靠性。虽然仍有若干限制，我们已经有一组增强计划来解决它们，并期待在后续版本中为你带来一批新特性。

如果你有额外增强的想法，或希望某个特性落地，请随时告诉我们。团队始终欢迎有助于改进 **`TopologyManager`** 的建议。

希望这篇博客对你有帮助、有信息量！如有任何疑问或意见，请告诉我们。祝你部署愉快……对齐起来！

---

## 总结

- **问题本质**：NUMA 对齐不是「顺手优化」，而是延迟敏感负载的准入条件。CPU 与设备分属不同 NUMA 节点时，跨互联访问会把性能优势吃掉，而调度器层级并不感知这件事。
- **策略选择**：`none` 保留旧行为；`best-effort` 适合「尽量对齐但别影响可用性」的批处理；`restricted` 与 `single-numa-node` 会真的拒绝 Pod，适合 NFV/AI 这类「跑歪了不如不跑」的场景。两者区别在于前者允许「物理上就不可能单节点」的跨节点组合。
- **生效前提三件套**：kubelet 打开 `TopologyManager` feature gate（1.18 起默认）、`CPUManager` 使用 `--static`、Pod 属于 Guaranteed QoS 且 CPU 为整数请求；外设还必须有已集成的 device plugin。
- **故障模式**：被拒的 Pod 进入 `Terminated` 且原因是 `TopologyAffinityError`，调度器不会重试——这是最容易踩的坑，务必用带副本的 Deployment 或外部控制循环兜底。
- **限制与演进**：1.18 只有 NUMA 亲和性一种约束、只覆盖 CPU 与 Device、策略是节点级全局的；设备特定约束与 hugepages 支持在 1.19 前后陆续补齐，调度器感知与按 Pod 策略则更晚。
- **一句话**：TopologyManager 把「NUMA 对齐」从硬件侧的运气问题，变成了一个可以在 kubelet 里显式配置、可预期的准入决策。
