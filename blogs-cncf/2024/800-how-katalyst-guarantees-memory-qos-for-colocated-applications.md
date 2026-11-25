# Katalyst 如何为混部应用保障内存 QoS

> 原文标题：How Katalyst guarantees memory QoS for colocated applications
> 原文链接：https://www.cncf.io/blog/2024/04/25/how-katalyst-guarantees-memory-qos-for-colocated-applications/
> 发布日期：2024-04-25

---

## 核心要点

- 字节跳动把大规模混部中打磨出的内核级内存管理经验，做成用户态方案 **Memory Advisor**，随 Katalyst 开源。
- 在 Cgroups v1 下 K8s 的 `requests.memory` **只用于调度、不写进 cgroup**，所以全局内存回收既没有公平性、也没有优先级——这是混部抖动与 OOM 的根因。
- Katalyst 用**四维干扰检测**（系统/NUMA 水位、Kswapd 回收速率、Pod RSS 超额、QoS 层资源满足度）配**四级递进缓解**（禁止调度 → 调 Memcg → Drop Cache → 驱逐）。
- 通过给 `BestEffort` cgroup 整体写 `memory.limit_in_bytes`，给离线负载设一条总量上限，避免离线把在线挤死。
- Katalyst 已在字节跳动 **90 万+ 节点**部署，管理数千万核，把日均资源利用率从 **20% 提升到 60%**。
- 部分能力（差异化 memcg 回收、干扰检测与缓解）与 QoS 正交，后续版本会解耦成适用于非混部场景的通用能力。

## 导读

混部（colocation）把在线服务和离线任务塞进同一个节点来提高利用率，但内存是最难协调的那一项：分配得太松，在线服务会被离线任务拖进 direct reclaim，延迟抖动甚至 OOM；管得太死，节点上大量冷内存释放不出来，离线任务又拿不到可超卖的空间。这篇文章解释 K8s 原生机制和 Linux 内核在这件事上到底缺了什么——缺少全局回收的公平机制、缺少优先级机制、驱逐触发太晚、memcg 级同步回收伤害业务——然后给出 Katalyst Memory Advisor 的完整设计：插件化架构、四维干扰检测、四级递进缓解、离线资源上限与 NUMA 迁移。读完你能拿到一套可直接对照自身集群排查的内存治理框架。

---

在[上一篇文章](https://www.cncf.io/blog/2023/12/26/katalyst-a-qos-based-resource-management-system-for-workload-colocation-on-kubernetes/)里，我们介绍了 Katalyst —— 一套基于 QoS 的资源管理系统，帮助字节跳动通过在线与离线负载的混部来提升资源效率。在混部场景下，内存管理是一个关键话题。一方面，当节点或容器的内存紧张时，应用性能可能受影响，引发延迟抖动或 OOM（Out of Memory）错误。在内存被超卖的混部场景中，这个问题会更严重。另一方面，节点上可能存在一些使用频率不高却未被释放的内存，导致可分配给离线任务的内存变少，从而阻碍有效的超卖。

为了解决这些问题，字节跳动把大规模混部实践中总结出的精细化内存管理策略，沉淀成一套用户态的 Kubernetes 内存管理方案，称为 **Memory Advisor**，并已在资源管理系统 Katalyst 中开源。本文重点介绍 Kubernetes 与 Linux 内核原生的内存管理机制、它们的局限，以及 Katalyst 如何通过 Memory Advisor 在保障业务内存 QoS 的同时提升内存利用率。

## 原生内存管理的局限

### Linux 内核的内存分配与回收

由于内存的访问速度远快于磁盘，Linux 倾向于采用贪婪的内存分配策略，追求尽量多的分配，只在内存水位相对较高时才触发回收。Linux 内核对内存分配有 fast path 和 slow path 两条路径。

#### 内存分配

1. **Fast path**：先尝试做一次快速的内存分配，然后评估分配之后整体空闲内存水平是否会跌到 Low Watermark 以下。如果会，就先执行一次快速内存回收，再重新评估分配的可能性。如果条件仍不满足，则进入 slow path。
2. **Slow path**：在 slow path 中，内核唤醒 Kswapd 做异步内存回收，然后再尝试一轮快速内存分配。如果分配失败，就尝试内存压缩（compaction）。如果仍然失败，就尝试全局直接内存回收（global direct reclaim）——这需要扫描所有 zone，非常耗时。如果这一步也失败，就触发系统级 OOM 事件释放一部分内存，然后再重试快速内存分配。

下图示意这两条路径的代价差异：

{{< figure src="/images/posts/cncf/800-how-katalyst-guarantees-memory-qos-for-colocated-applications/01-kernel-alloc.svg" caption="Linux 内存分配的 fast path 与 slow path：越往下走，分配延迟越大，direct reclaim 同步发生在业务进程上下文里，是延迟抖动的直接来源。" >}}

#### 内存回收

按回收目标划分，内存回收可分为 **Memcg 级**和 **Zone 级**两类。内核原生的内存回收方式包括：

1. **Memcg 级直接内存回收**：如果某个 cgroup 的内存用量达到阈值，就在 memcg 级别触发同步内存回收，释放一部分内存。如果回收不成功，则触发 cgroup 级 OOM 事件。
2. **快速路径内存回收**：如前文讨论 fast path 时所述，快速回收之所以快，是因为它只需要回收满足当前这次分配所需的页数。
3. **异步内存回收**：当系统整体空闲内存降到 Low Watermark 时，唤醒 Kswapd 在后台异步回收内存，直到回到 High Watermark。
4. **直接内存回收**：如果系统整体空闲内存降到 Min Watermark，就触发全局直接内存回收。由于这个过程是同步的、并且发生在进程分配内存的上下文里，它对系统性能的影响非常显著。

### Kubernetes 的内存管理

#### Memory limit

Kubelet 根据 Pod 内每个容器声明的内存 limit 设置 cgroup 接口 `memory.limit_in_bytes`，以此约束 Pod 及其容器的最大内存用量。当 Pod 或容器的内存用量达到这个 limit 时，就会触发直接内存回收，甚至 OOM 事件。

#### 驱逐（Eviction）

当节点内存不足时，K8s 会挑选部分 Pod 驱逐，并给节点打上 `node.kubernetes.io/memory-pressure` 污点，阻止新 Pod 调度到该节点。内存驱逐的触发条件是节点 working set 达到阈值：

```
memory.available := node.status.capacity[memory] - node.stats.memory.workingSet
```

其中 `memory.available` 是用户配置的阈值。对 Pod 排序以选择驱逐对象时，依据以下规则：

1. 先检查 Pod 的内存用量是否超过它的 request；超过的优先被驱逐。
2. 再比较 Pod 的优先级，低优先级的先被驱逐。
3. 最后比较 Pod 内存用量与其 request 的差值，差值更大的先被驱逐。

#### OOM

如果直接内存回收仍然无法满足节点上进程的内存需求，就会触发系统级 OOM 事件。Kubelet 启动容器时，会根据容器所属 Pod 的 QoS 级别和内存 request 配置 `/proc/<pid>/oom_score_adj`，这会影响容器被 OOM Kill 选中的顺序：

- 关键 Pod 或 `Guaranteed` Pod 中的容器，`oom_score_adj` 设为 -997。
- `BestEffort` Pod 中的容器，`oom_score_adj` 设为 1000。
- `Burstable` Pod 中的容器，`oom_score_adj` 按以下公式计算：`min{max[1000 - (1000 * memoryRequest) / memoryCapacity, 1000 + guaranteedOOM]}`

#### Memory QoS

从 1.22 版本开始，K8s 引入了基于 Cgroups v2 的 Memory QoS 特性。该特性为容器提供内存 request 的保障，从而在 Pod 之间的全局内存回收中保证公平性。具体 Cgroups 配置如下：

- `memory.min`：依据 `requests.memory` 配置。
- `memory.high`：依据 `limits.memory * throttlingfactor`（或 `nodeallocatablememory * throttlingfactor`）配置。
- `memory.max`：依据 `limits.memory`（或 `nodeallocatablememory`）配置。

在 K8s 1.27 版本中，Memory QoS 特性做了增强，以解决以下问题：

1. 当容器的 request 与 limit 接近时，`memory.high` 里配置的限流阈值可能因为 `memory.high > memory.min` 这一约束而失效。
2. 计算出的 `memory.high` 可能过低，导致频繁限流，影响应用性能。
3. `throttlingfactor` 的默认值过于激进（0.8），会让一些通常要使用 85% 以上内存的 Java 应用被频繁限流。

针对这些问题做了如下优化：

1. `memory.high` 的计算方式改进：

```
memory.high = floor{[requests.memory + memory throttling factor(limits.memory or node allocatable memory - requests.memory)]/pageSize} * pageSize
```

2. `throttlingfactor` 的默认值调整为 0.9。

### 局限

从前两节的介绍中，可以归纳出 K8s 与 Linux 内核内存管理机制存在以下局限：

1. **全局内存回收缺乏公平性机制**：在内存被超卖的场景下，即使所有容器的内存用量都远低于 limit，整个节点的内存仍可能达到全局回收的阈值。在广泛使用的 Cgroups v1 环境中，容器声明的内存 request 默认不会体现在 Cgroups 配置里，而只是作为调度依据。因此，Pod 之间的全局内存回收缺乏公平性保障，容器可用的内存并不像 CPU 那样按 request 比例划分。
2. **全局内存回收缺乏优先级机制**：在混部场景中，低优先级的离线容器往往跑着资源密集型的任务，可能申请大量内存。但内存回收并不考虑应用的优先级，导致节点上高优先级的在线容器进入直接内存回收的 slow path，从而干扰在线应用的内存 QoS。
3. **原生驱逐机制触发过晚**：K8s 主要依靠 kubelet 驱动的驱逐来保障内存使用的优先级与公平性。但原生驱逐的触发时机可能发生在全局内存回收之后，因此无法及时生效。
4. **memcg 级直接内存回收冲击应用性能**：当容器的内存用量达到阈值时会触发 memcg 级直接内存回收，造成内存分配延迟，进而引发业务抖动。

> 💡 **译注**：这四条局限里，第一条最容易被忽视，却最关键。CPU 有 cfs quota 和 share 两层机制，所以「按 request 分比例」是天然成立的；内存没有等价物——Cgroups v1 的 `memory.limit_in_bytes` 只表达上限，不表达「应得」。这意味着当节点总内存触到 Low Watermark 时，内核并不知道该向谁回收，只能按 LRU 近似随机地回收，低优先级的离线任务完全可能把在线应用的热页挤出去。Katalyst 的整个设计其实就是围绕「把 request 语义补回内核」展开的。

## Katalyst Memory Advisor

### 整体架构

Katalyst Memory Advisor 的架构经过多轮讨论与迭代。它采用插件化设计，遵循「框架 + 插件」的模式，使开发者能灵活扩展功能与策略。各组件/模块的职责范围如下：

- **Katalyst Agent**：运行在每个节点上的资源管理 agent。与内存 QoS 管理相关的模块有：
  - **Eviction Manager**：一个扩展 kubelet 原生驱逐策略的框架。它周期性调用各驱逐插件的接口，获取驱逐策略的计算结果，并执行驱逐动作。
  - **Memory Eviction Plugins**：Eviction Manager 的插件。与内存 QoS 管理相关的有：
    - System Memory Pressure Plugin：基于系统整体内存压力的驱逐策略。
    - NUMA Memory Pressure Plugin：基于 NUMA Node 级内存压力的驱逐策略。
    - RSS Overuse Plugin：基于 Pod 级 RSS 超额的驱逐策略。
    - Reclaimed Resource Pressure Plugin：基于离线 Pod 内存资源满足度的驱逐策略。
  - **Memory QRM Plugin**：内存资源管理插件。对内存 QoS 管理而言，它负责离线 Pod 的 Memcg 配置，并执行 Drop Cache 动作。
  - **SysAdvisor**：运行在每个节点上的算法模块，支持通过插件扩展算法策略。与内存 QoS 管理相关的有：
    - Cache Reaper Plugin：计算 Drop Cache 动作的触发时机，并识别哪些 Pod 需要清缓存。
    - Memory Guard Plugin：计算离线 Pod 的实时 Memory Limit。
    - Memset Binder Plugin：动态计算离线 Pod 应绑定到哪个 NUMA Node。
  - **Reporter**：带外信息上报框架。对内存 QoS 管理而言，它把与内存压力相关的 Taint 上报到 Node 或 `CustomNodeResource` CRD。
  - **MetaServer**：Katalyst Agent 的元数据管理组件。对内存 QoS 管理而言，它提供 Pod 与 Container 的元数据、缓存指标，并提供动态配置能力。
- **Malachite**：运行在每个节点上的指标采集组件。对内存 QoS 管理而言，它提供 Node、NUMA、Container 三个层级的内存相关指标。
- **Katalyst Scheduler**：与内存 QoS 管理相关的插件有：
  - 原生 `TaintToleration` 插件：基于 Node Taint 过滤。
  - 扩展的 `QoSAwareTaintToleration` 插件：基于 `CustomNodeResource` CRD 中定义的 Taint 实现 QoS 感知的调度禁止。

下图示意节点侧这几类组件的分工：

{{< figure src="/images/posts/cncf/800-how-katalyst-guarantees-memory-qos-for-colocated-applications/02-architecture.svg" caption="Katalyst Memory Advisor 的节点侧组件：Eviction Manager 负责判责、Memory QRM 负责执行、SysAdvisor 负责算阈值，Reporter/MetaServer 负责上报与元数据。" >}}

### 详细设计

#### 多维干扰检测

Memory Advisor 周期性做干扰检测，主动感知内存压力并触发相应的缓解措施。目前支持以下几个维度的干扰检测：

1. **系统与 NUMA 级内存水位**：将系统级与 NUMA 级的空闲内存水位与全局异步回收的阈值水位（Low Watermark）比较，尽可能避免触发全局直接内存回收。
2. **系统级 Kswapd 回收速率**：如果全局异步回收的速率较高且持续较长时间，说明系统存在明显的内存压力，未来很可能触发全局直接内存回收。
3. **Pod 级 RSS 超额**：超卖能充分利用节点内存，但它无法控制超卖出来的内存被用于 page cache 还是 RSS。如果某些 Pod 的 RSS 用量远超其 request，可能导致节点内存水位高企却无法回收，进而影响其他 Pod 无法使用足够的 page cache 而性能下降，或者引发 OOM 事件。
4. **QoS 级内存资源满足度**：将节点上已回收内存的供给量与该节点 `reclaimed_cores` QoS 级别的内存 request 总量比较，计算离线任务的内存资源满足度，防止离线任务的服务质量受到严重影响。

#### 多级缓解措施

根据干扰检测反馈的异常程度，Memory Advisor 支持多级缓解措施。在避免干扰高优先级 Pod 的前提下，尽量减小对 victim Pod 的影响。

##### 禁止调度（Forbid Scheduling）

禁止调度是影响最小的缓解措施。当干扰检测发现任意级别的系统异常时，就在该节点上禁止调度，阻止更多 Pod 调度进来，防止情况进一步恶化。目前 Memory Advisor 通过 Node Taint 对所有 Pod 支持这一能力。未来我们会让调度器感知 `CustomNodeResource` CRD 中扩展的 Taint，以实现针对 `reclaimed_cores` Pod 的细粒度调度禁止。

##### 调 Memcg（Tune Memcg）

Tune Memcg 是对 victim Pod 影响较小的缓解措施。当干扰检测发现的异常程度较低时，触发 Tune Memcg 操作：挑选部分 `reclaimed_cores` Pod，为它们配置更高的内存回收触发阈值，让回收提前发生，从而尽可能避免触发全局直接内存回收。Tune Memcg 默认不开启，因为它依赖 veLinux 内核开源的 Memcg 异步内存回收特性，不开启也不影响使用。

##### 清缓存（Drop Cache）

Drop Cache 是对 victim Pod 影响中等的缓解措施。当干扰检测发现的异常程度为中等时，触发清缓存操作：挑选部分缓存占用高的 `reclaimed_cores` Pod，强制释放它们的缓存，以尽可能避免触发全局直接内存回收。在 Cgroups v1 环境中，缓存释放通过 `memory.force_empty` 接口触发：

```
echo 0 > memory.force_empty
```

在 Cgroups v2 环境中，缓存释放通过向 `memory.reclaim` 接口写入一个大值来触发，例如：

```
echo 100G > memory.reclaim
```

由于 drop cache 是耗时操作，我们实现了一套异步任务执行框架，避免阻塞主流程。这部分的实现细节会在后续文章中讨论。

##### 驱逐（Eviction）

驱逐是对 victim Pod 影响较大的措施，但也是最快、最有效的兜底手段。当干扰检测发现的异常程度很高时，触发系统级或 NUMA 级的驱逐（也可以只针对 `reclaimed_cores` Pod），有效避免触发全局直接内存回收。Memory Advisor 支持用户为待驱逐 Pod 配置自定义排序逻辑。如果用户未配置，默认排序逻辑如下：

1. 按 QoS 层级排序，`reclaimed_cores` > `shared_cores` / `dedicated_cores`。
2. 按优先级排序，低优先级的 Pod 先被驱逐。
3. 按内存用量排序，用量高的 Pod 先被驱逐。

我们在 Katalyst agent 中抽象出了一套 eviction manager 框架。该框架把驱逐策略委托给插件，把驱逐动作集中在 manager 里，带来以下好处：

- 插件与 manager 之间可以通过本地函数调用或 gRPC 通信，插件的启停很灵活。
- manager 可以方便地支持过滤、限流、排序、审计等治理操作。
- manager 支持对插件做 dry run，让策略在生效前得到充分验证。

下图示意从检测到缓解的递进关系：

{{< figure src="/images/posts/cncf/800-how-katalyst-guarantees-memory-qos-for-colocated-applications/03-mitigation.svg" caption="四级递进缓解：异常程度从低到高，依次用禁止调度、调 Memcg、清缓存、驱逐来止血，越往后对 victim Pod 的伤害越大。" >}}

#### reclaimed\_cores 的资源上限

为了防止离线容器过度使用内存、影响在线容器的服务质量，我们通过资源上限限制 `reclaimed_cores` Pod 的内存总用量。具体来说，我们在 SysAdvisor 中扩展了一个 memory guard 插件。该插件周期性计算 `reclaimed_cores` Pod 整体可用的内存总量，并通过 memory QRM 插件相应地写入 `BestEffort` cgroup 的 `memory.limit_in_bytes` 文件。

#### 内存迁移

对 Flink 这类应用，服务性能与内存带宽、内存延迟强相关，同时它们也消耗大量内存。默认的内存分配策略优先从本地 NUMA 节点分配内存，以获得更低的内存访问延迟。但另一方面，默认策略可能导致各 NUMA 节点的内存用量不均衡，使某些 NUMA 节点在压力过大时成为热点，严重影响服务性能并引发延迟问题。因此我们用 Memory Advisor 监控各 NUMA 节点的内存水位，动态调整容器的 NUMA 节点绑定来做内存迁移，避免任何 NUMA 节点变成热点。在生产环境落地内存动态迁移特性时，我们遇到过会导致系统挂起的异常情况，因此优化了内存迁移的方式。这部分实践经验会在后续博客中展开。

#### 差异化的 memcg 级回收策略

鉴于 memcg 级直接内存回收会显著影响应用性能，字节跳动的内核团队增强了 Linux 内核（即 veLinux）的 memcg 级异步内存回收特性，并已开源。在混部场景中，在线应用的典型 I/O 活动是读写日志，而离线任务的典型 I/O 更频繁，page cache 对离线任务的性能影响很大。因此，我们通过 Memory Advisor 支持 memcg 级的差异化内存回收策略：

- 对需要大量 page cache 的应用（例如离线任务），用户可以通过 Pod annotation 指定相对更低的 memcg 级异步内存回收阈值。这种保守的回收方式允许保留更多 page cache。
- 反过来，对希望尽量减少直接内存回收导致性能下降的应用，用户可以通过 Pod annotation 配置相对激进的 memcg 级异步回收策略。该特性默认不开启，因为它需要 veLinux 内核的补丁。

## 未来规划

在 Katalyst 的后续版本中，我们会继续迭代 Memory Advisor，增强它对更广泛用户场景的支持。

### 将部分能力与 QoS 解耦

Memory Advisor 在混部场景中扩展了一些增强的内存管理能力，其中一部分能力与 QoS 是正交的，在非混部场景下同样适用。因此在后续迭代中，我们会把 memcg 级差异化回收策略、干扰检测与缓解等特性从 QoS 增强中解耦出来，把它们变成适用于通用场景的细粒度内存管理能力，让非混部场景的用户也能用上。

### OOM 优先级

在前文提到的机制中，Kubernetes 依据 Pod 的 QoS 级别为容器配置不同的 `oom_score_adj` 值。但最终的 OOM Score 仍会受到内存用量等其他因素的影响。在潮汐混部场景中，离线 Pod 属于同一个 QoS 级别，这就无法保证离线 Pod 一定先于在线 Pod 被 OOM kill。因此需要引入一项 Katalyst 的 QoS 增强：**QoS 优先级**。Memory Advisor 应当能在用户态为属于不同 QoS 优先级的容器配置相应的 `oom_score_adj` 值，确保离线 Pod 被严格按顺序淘汰。此外，字节跳动内核团队最近向 Linux 内核提交了一个补丁，希望通过 BPF hook 以可编程的方式定制内核的 OOM 行为，从而更灵活地定义 OOM 策略。

### 冷内存卸载

节点上可能存在一些使用频率不高、却未被释放的内存（称为冷内存），导致可用于离线任务的内存有限。这种情况使得有效的内存超卖无法实现——本可分配给离线任务的内存没有被充分利用。

为了增加可分配的内存总量，我们参考了 Meta 的 Transparent Memory Offloading（TMO）论文。未来 Memory Advisor 会在用户态利用基于 procfs 的内存压力监控框架（PSI）来检测内存压力。当内存压力较低时，主动触发内存回收。此外，我们会借助 DAMON 子模块做内存热度检测，收集内存使用模式的信息。这些信息将用于把冷内存卸载到相对廉价的存储设备，或用 zRAM 压缩，从而节省内存空间、提升内存资源利用率。该特性的技术细节会在后续博客中展开。

## 落地成效

在字节跳动，Katalyst 部署在 **90 万+ 节点**上，管理数千万核，统一管理微服务、搜索、广告、存储、大数据和 AI 任务等多种负载类型。Katalyst 把字节跳动的日均资源利用率从 **20% 提升到 60%**，同时保证各类负载的 QoS 要求得到满足。未来 Katalyst Memory Advisor 会持续迭代优化。冷内存卸载、内存迁移优化等特性的更多技术细节会在后续博客中说明，敬请期待。

## 参考

- [1] Katalyst 简介：<https://www.cncf.io/blog/2023/12/26/katalyst-a-qos-based-resource-management-system-for-workload-colocation-on-kubernetes/>
- [2] Kubernetes 驱逐策略：<https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/>
- [3] Memory QoS KEP：<https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2570-memory-qos>
- [4] Memcg 级异步回收：<https://github.com/bytedance/kernel/commit/7d7386ec89caf078f21836c5cae33ffa886125c4>
- [5] 潮汐混部：<https://gokatalyst.io/docs/user-guide/tidal-colocation/>
- [6] OOM 事件中选择 victim task 的 BPF hook：<https://lore.kernel.org/lkml/20230804093804.47039-1-zhouchuyi@bytedance.com/>
- [7] TMO 论文：<https://www.pdl.cmu.edu/ftp/NVM/tmo_asplos22.pdf>

---

## 总结

- **问题不在「内存不够」，而在「内存该向谁要」**。Cgroups v1 的 `memory.limit_in_bytes` 只表达上限、不表达应得，全局回收时内核无从判断谁是低优先级，于是在线服务被离线任务的热页撑进 direct reclaim。
- **Katalyst 的解法是「检测前置 + 分级止血」**。四维干扰检测把可观测信号（水位、Kswapd 速率、RSS 超额、QoS 满足度）翻译成异常等级，再用禁止调度、调 Memcg、清缓存、驱逐四级措施按伤害从小到大依次兜底，核心思路是永远不要让内核走到 global direct reclaim。
- **离线负载必须有自己的天花板**。给 `BestEffort` cgroup 整体写 `memory.limit_in_bytes`，比逐个 Pod 配 limit 更能防止「离线集体膨胀把节点打穿」。
- **能力边界要看清**。Tune Memcg 与差异化 memcg 回收依赖 veLinux 内核补丁，Tune Memcg 与 Drop Cache 的异步回收默认关闭；纯上游内核上只能用到禁止调度、Drop Cache、驱逐这一套。
- **一句话**：Memory Advisor 干的事，是把 K8s 里只用于调度的 `requests.memory` 语义，在运行时补回给内核。
