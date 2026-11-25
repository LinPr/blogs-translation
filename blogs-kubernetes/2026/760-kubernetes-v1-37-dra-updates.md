# Kubernetes v1.37：DRA 更新

> 原文标题：Kubernetes v1.37: DRA Updates
> 原文链接：https://kubernetes.io/blog/2026/09/03/kubernetes-v1-37-dra-updates/
> 发布日期：2026-09-03
> 原文作者：Kashish Verma

---

## 核心要点

- DRA 扩展资源（Extended Resource）支持**晋升 GA**：DeviceClass 上直接写 `example.com/gpu` 这类名字，Pod 用传统扩展资源语法即可被 DRA 分配设备，不必再同时装 device plugin。该能力 1.35 Alpha、1.36 Beta、1.37 Stable。
- **设备污点与容忍**（KEP-5055）与**标准 `numaNode` 设备属性**（KEP-6072）同时在 1.37 转为 Stable，后者甚至没有特性门控，直接随版本落地。
- ResourceClaim 的 `.status` 新增 `devices` 字段，可回报每个网络设备的**接口名、MAC 地址、IP 地址**——这是第一次能从 API 里读到设备配好之后的实际参数。
- 面向工作负载的 ResourceClaim 支持（`DRAWorkloadResourceClaims`）进入 Beta：一份 claim 可被整个 PodGroup 共享，不再受旧的 256 Pod 上限约束，但门控**默认关闭**。
- 新 Alpha 特性 `PreQueueingHint` 扩展点把 DRA 事件触发的「全量不可调度 Pod 重扫」从 O(N²) 压到 O(1)，早期基准里调度吞吐约翻倍。
- 新增 Derived Attributes（用 CEL 表达式自行配对设备）与 Device Compatibility Groups（拒绝互斥的 MIG / vGPU 组合）两个 Alpha，前者专门解决厂商属性名不统一导致配不上对的问题。

## 导读

DRA 从 1.34 的 KEP 接受到 1.37 的扩展资源支持 GA，走完了「让存量工作负载不用改 YAML 就能迁移到 DRA」这最关键的一步。这篇 v1.37 的 DRA 特性文章，把本次发布里四个转 Stable、两个进 Beta、若干仍属 Alpha 的改动逐条讲清楚：哪些是给集群运维减负（污点、numaNode），哪些是给驱动作者开新口子（设备状态、派生属性、兼容性分组），以及调度器侧那个把复杂度从 O(N²) 降到 O(1) 的性能修复。

---

Kubernetes 1.37 来了，[Dynamic Resource Allocation（DRA）](/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)继续突破它最初的边界！本次发布把 DRA 的扩展资源（Extended Resource）支持带到 GA——这是团队连续三个版本为之努力的里程碑。此外还有多个特性晋升 Beta 或 GA，以及一批新的 Alpha 特性补齐本版本。

下面我逐一介绍 Kubernetes 1.37 里 DRA 的新东西。

## 1.37 中转为 Stable 的部分

[DRA 扩展资源支持](https://www.kubernetes.dev/resources/keps/5004)已晋升 GA。这套机制让 DRA 驱动能够满足通过传统扩展资源 API 提出的请求——也就是 Pod spec 里的 `example.com/gpu` 那种写法——而不需要在 DRA 驱动之外再单独装一个 device plugin。扩展资源名可以直接设在 DeviceClass 上，请求该资源的 Pod 会通过 DRA 匹配到设备，工作负载侧完全不需要 ResourceClaim。

从 KEP 在 1.34 被接受以来，它一直在稳步推进：1.35 Alpha、1.36 Beta，现在是 Stable。对集群运维来说，正是这一点让 DRA 的采纳可以渐进进行。按扩展资源写好的存量工作负载保持原样继续工作，而后端的分配逻辑已经切换到 DRA。

下图是这条迁移路径上的三个角色如何对接：

{{< figure src="/images/posts/kubernetes/760-kubernetes-v1-37-dra-updates/01-extended-resource-ga.svg" caption="存量 Pod 里仍然只写 example.com/gpu，中间不再需要 device plugin：扩展资源名直接标注在 DeviceClass 上，由 DRA 驱动完成到设备的匹配，工作负载 YAML 一行不改。" >}}

[带可能的标准化网络接口数据的 ResourceClaim 状态](https://www.kubernetes.dev/resources/keps/4817/)给 ResourceClaim 的 `.status` 增加了一个 `devices` 字段，让 DRA 驱动可以上报逐设备的状态——对网络设备而言，包括接口名、MAC 地址和 IP 地址。这让用户和控制器第一次能看到「设备在 Pod 里配好之后」的状态，此前这个状态是不可见的；也让构建依赖设备所报 IP 的网络服务这类东西成为可能。

[DRA：设备污点与容忍](https://www.kubernetes.dev/resources/keps/5055/)现已 Stable。DRA 驱动可以把设备标记为带污点，从而在后续 Pod 调度时跳过它们；集群管理员也可以通过 DeviceTaintRule 在集群范围内施加同样的污点，而不必重新配置驱动。已经在使用某台带污点设备的 Pod 可以被自动驱逐，除非它的 ResourceClaim 显式容忍该污点。这套语义与节点污点/容忍完全对应，运维因此可以把单台设备下线做维护、或标记为降级状态，而不影响集群的其余部分。

> 💡 **译注**：设备污点和节点污点的关键差别在于「粒度之外的副作用」。给节点打污点，撤下的是这台机器上所有卡；给设备打污点，撤下的只是那一张 GPU。DeviceTaintRule 存在的意义正是让管理员不必为了屏蔽一张坏卡去改驱动配置——集群侧的声明与驱动侧的实现从此解耦，这是设备真正能被当作独立可调度资源的前提。

[标准的 numaNode 设备属性](https://github.com/kubernetes/enhancements/issues/6072)把 `resource.kubernetes.io/numaNode` 统一为共享属性名，这样来自不同驱动的设备可以在同一个 NUMA 节点上被比较，而不必每个驱动自己发明一个名字。它在 1.37 直接以 stable 形态落地，因为这是一个纯粹关于命名与注册的 KEP，没有特性门控，也没有 in-tree 行为变化。

## 晋升 Beta 的特性

[面向工作负载的 ResourceClaim 支持](https://www.kubernetes.dev/resources/keps/5729)晋升 Beta，由 `DRAWorkloadResourceClaims` 特性门控控制，且**默认保持关闭**。在启用了该特性的集群里，Workload 和 PodGroup 可以直接引用 ResourceClaim，因此一份 claim 可以跨整个 Pod 组共享——而不是像旧的逐 Pod 预留方案那样，被 256 个 Pod 的上限卡住。

[DRA 设备属性 Downward API](https://www.kubernetes.dev/resources/keps/5304/)的目标是支持把设备信息注入 KubeVirt 虚拟机。驱动在准备 claim 时填充一个 `Metadata` 字段，框架把它写成 JSON 文件，再通过 CDI 挂载进容器。这样工作负载就能直接读取设备的 PCI 总线地址、MAC 地址以及其他属性，而不需要自建控制器去 watch 并翻译 ResourceClaim 与 ResourceSlice。

## Alpha 特性

[属性的列表类型](https://www.kubernetes.dev/resources/keps/5491)在 1.37 进入第二个 Alpha，允许一个设备属性持有多个值而不是单个标量——比如一颗 CPU 同时与多个 PCIe root 相邻。这让「按重叠或互不重叠的值集合匹配/区分设备」成为可能，同时单值属性的行为与今天保持一致。

[节点可分配资源请求](https://www.kubernetes.dev/resources/keps/5517)进入 Alpha 2。它让调度器和 kubelet 把 DRA 管理的 CPU、内存以及类似的节点资源当作普通资源请求来对待，节点因此不会被超卖，用户也不必再把同一个请求同时写进 ResourceClaim 和 pod spec。

[资源可用性可见性](https://www.kubernetes.dev/resources/keps/5677)在 Kubernetes 1.37 进入第二个 Alpha。用户创建一个 ResourcePoolStatusRequest 来获取某一时刻的可用性快照；要刷新就删掉再重建这个请求——它不是一个持续监控 API。

[DRA：可选节点操作](https://www.kubernetes.dev/resources/keps/5945)让驱动可以跳过 kubelet 的 prepare 与 unprepare 调用——对于那些在节点上根本不需要做任何准备的分配。这样就能避免在「本地确实无事可做」的分配上产生对驱动的不必要依赖。

[派生属性](https://www.kubernetes.dev/resources/keps/6080)是一个新特性，让你用 [CEL](/docs/reference/using-api/cel/) 表达式按自己的规则来配对设备。在此之前，要把不同厂商的设备配到一起（比如同一个 NUMA 节点上的 GPU/TPU 与网卡），只有当两个驱动使用完全相同的属性名时才行得通。如果一个用 `numa`、另一个用 `numaNode`，调度器就没法把它们配起来。现在你可以在自己的 manifest 里轻松抹平这些差异，不必再等硬件厂商就标准化属性名达成一致。除了解决命名差异，你还可以用 CEL 处理更复杂的场景，比如从一个冗长的一体化拓扑字符串里切出特定的 ID，或者按设备的可用容量把它们划进自定义的性能档位。

下图展示了这两条路径的差别：

{{< figure src="/images/posts/kubernetes/760-kubernetes-v1-37-dra-updates/02-derived-attributes.svg" caption="左边是旧路径：两个驱动的属性名必须逐字相同才能配对，名字一不一致调度器就只能放弃；右边是 Derived Attributes，用 CEL 在 manifest 里把 numa / numaNode 归一到同一个值，配对逻辑从厂商手里回到用户手里。" >}}

[DRA 设备兼容性分组](https://www.kubernetes.dev/resources/keps/5963)让驱动给设备的各个分区打上兼容性分组标签——比如同一张 GPU 上的 MIG 与 vGPU 配置——这样调度器会在前面就直接拒绝不兼容的组合，而不是等到驱动在节点准备阶段失败。它由 `DRADeviceCompatibilityGroups` 特性门控控制，默认关闭。

[PreQueueingHint 扩展点](https://www.kubernetes.dev/resources/keps/6132)是 1.37 新增的 Alpha。过去 DRA 的 ResourceClaim 事件会触发对每一个不可调度 Pod 的全量扫描，在大规模扩容时是 O(N²) 的开销。现在 DRA 插件使用一个 Pod informer 索引，把范围收窄到真正受影响的那些 Pod，把重新入队的路径降到 O(1)，早期基准显示调度吞吐大约翻倍。由 `SchedulerPreQueueingHints` 特性门控控制。

[DRA 可消费容量](https://www.kubernetes.dev/resources/keps/5075)现在支持 `CapacityRequestPolicyRange` 中的小数值，从而能对具有分数资源的设备提出更精确的容量请求与分配。这提升了需要细粒度资源分配的工作负载的灵活性。该增强由 `DRAFractionalCapacityRange` 特性门控控制，在 1.37 处于 Beta。

## 接下来

DRA 随着每个版本持续成熟。目前处于 Alpha 和 Beta 的若干特性有望在未来版本中继续推进，社区也在持续打磨 DRA 的性能、可扩展性与可靠性。Kubernetes 1.38 值得期待又一批有野心的 DRA 特性。

## 参与进来

一个不错的起点是加入 WG Device Management 的 [Slack 频道](https://kubernetes.slack.com/archives/C0409NGC1TK)和[例会](https://www.kubernetes.dev/community/community-groups/wg/device-management/#meetings)，会议时间分别照顾美/欧与欧/亚太时区。

并非所有增强想法都已经登记为 issue，所以如果你想帮忙、或者自己也有想法，来找我们聊！各个层次都有活可干，从困难的核心改动到 `kubectl` 的易用性改进，新人都可以上手。

## 致谢

以下 KEP owner 在 1.37 版本中新增或晋升了特性（按字母序）：

- Alay Patel（[alaypatel07](https://github.com/alaypatel07)）
- Byonggon Chun（[bg-chun](https://github.com/bg-chun)）
- Gaurav Ghildiyal（[gauravkghildiyal](https://github.com/gauravkghildiyal)）
- Jiefeng Xu（[jiefeng-xu](https://github.com/jiefeng-xu)）
- John A. Hull（[johnahull](https://github.com/johnahull)）
- Jon Huhn（[nojnhuh](https://github.com/nojnhuh)）
- Lionel Jouin（[LionelJouin](https://github.com/LionelJouin)）
- Patrick Ohly（[pohly](https://github.com/pohly)）
- Praveen Krishna（[pravk03](https://github.com/pravk03)）
- Shingo Omura（[everpeace](https://github.com/everpeace)）
- Troy Chiu（[troychiu](https://github.com/troychiu)）

没有评审者和批准者的帮助，这一切不可能完成。因此要特别感谢所有以各种方式参与塑造本次发布的人，无论贡献大小。足够多的眼睛能让所有 bug 变浅——这次发布里这样的眼睛很多，它们盯得够紧、也足够在意，才让事情变得更好。DRA 在这个周期变得更好，都是因为你们。

---

## 总结

- **GA 的分量在「兼容」二字**：扩展资源支持 GA 意味着 DRA 不再要求用户改工作负载就能享受新分配模型。迁移策略因此从「重写 YAML」变成「换后端实现」，这是 DRA 能被大规模采纳的真正门槛。
- **设备终于是一等资源**：设备污点让单卡可下线、`numaNode` 让跨驱动可比较、`.status.devices` 让配好之后的实际参数可读。三件事合起来，设备才从「驱动私有状态」变成「集群可观测、可调度、可运维的资源」。
- **Beta 默认关闭，Alpha 更是**：`DRAWorkloadResourceClaims`、`DRADeviceCompatibilityGroups`、`SchedulerPreQueueingHints` 全都需要显式打开。上生产前务必核对每个门控要开在哪几个组件上，只开一半会得到难以解释的行为。
- **性能修复常被忽略但价值最高**：PreQueueingHint 把 DRA 事件的重扫从 O(N²) 降到 O(1)，对几千 Pod 规模的扩容场景是数量级差别。这类改动不会出现在特性列表的显眼位置，但直接决定 DRA 能不能上大集群。
- **派生属性绕开了生态僵局**：与其等所有厂商统一属性名，不如让用户在 manifest 里用 CEL 自己做归一。代价是表达式要自己维护，收益是不再被某个驱动的命名绑架。
- **别把「Stable」当成「到处都能用」**：stable 只表示该特性在 1.37 有门控保证、行为稳定；能否使用仍取决于你的 DRA 驱动是否实现了对应能力，尤其是设备属性与状态类字段。
