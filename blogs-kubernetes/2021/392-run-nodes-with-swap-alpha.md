# Kubernetes v1.22 新特性：swap 内存的 alpha 支持

> 原文标题：New in Kubernetes v1.22: alpha support for using swap memory
> 原文链接：https://kubernetes.io/blog/2021/08/09/run-nodes-with-swap-alpha/
> 发布日期：2021-08-09
> 原文作者：Elana Hashman

---

## 核心要点

- Kubernetes 1.22 引入 **alpha** 支持：可以按节点为单位，为 Kubernetes 工作负载配置 swap 内存的使用方式，对应特性门控 `NodeSwap`。
- 在此之前 kubelet **默认检测到节点有 swap 就直接启动失败**（`failSwapOn`）；现在可以关掉该行为并让 kubelet 在 swap 开启的状态下运行。
- 默认行为是 `LimitedSwap`：Kubernetes 工作负载的 swap 用量受限，而节点上非 Kubernetes 管理的进程仍可自由使用 swap。
- 具体实现依赖 CRI 新增的 `memory_swap_limit_in_bytes` 字段：kubelet 把额度传给容器运行时，运行时写入容器级 cgroup。
- `LimitedSwap` 的实际语义**随 cgroup 版本而变**：cgroups v1 下工作负载可在 pod 内存限制内自由搭配内存与 swap，**cgroups v2 下则完全不能用 swap**。
- 官方明确不推荐在对性能敏感的场景用 swap，并计划在 1.23 推进到 beta，加入 Pod 级 swap 控制与节点 QoS 指标。

## 导读

swap 在 Kubernetes 里长期是禁忌——kubelet 见到 swap 就拒绝启动。1.22 第一次松口，但松得很克制：只做到「按节点配置、默认限流」。这篇文章讲清了三件事：为什么社区要重新考虑 swap（节点稳定性、高内存开销但工作集小的应用、内存受限设备），机制上是怎么落地的（KubeletConfiguration 的 `memorySwap` → CRI 字段 → 容器 cgroup），以及代价是什么（可预测性下降、IOPS 受限环境下性能骤降、调度器无法计算 swap）。想在小节点或内存超卖场景试水的人，读完能知道该怎么开、开了之后有哪些坑。

---

1.22 版本引入了 alpha 支持，可以按节点为 Kubernetes 工作负载配置 swap 内存的使用。

在更早的版本里，Kubernetes 不支持在 Linux 上使用 swap，因为一旦涉及 swap，就很难提供保证，也难以核算 pod 的内存占用。在 Kubernetes 早期的设计里，swap 支持被认为不在范围内，因此如果 kubelet 在节点上检测到 swap，默认会启动失败。

然而，有不少[使用场景](https://github.com/kubernetes/enhancements/blob/9d127347773ad19894ca488ee04f1cd3af5774fc/keps/sig-node/2400-node-swap/README.md#user-stories)能从支持 swap 的 Kubernetes 节点中获益，包括提升节点稳定性、更好地支持内存开销大但工作集较小的应用、使用内存受限的设备，以及获得内存使用上的灵活性。

因此，在过去的两个发布周期里，[SIG Node](https://github.com/kubernetes/community/tree/master/sig-node#readme) 一直在收集合适的使用场景与反馈，并提出了一套设计：以可控、可预测的方式为节点加上 swap 支持，让 Kubernetes 用户能够进行测试、提供数据，从而在 swap 之上继续构建集群能力。节点 swap 内存支持的 alpha 晋级，就是我们朝这个目标迈出的第一个里程碑！

## 它是如何工作的？

对于节点上的 swap 使用，可以设想出多种可能的方案。为了让这个初始实现的范围可控，当节点上已经准备好并可使用 swap 时，[我们提议](https://github.com/kubernetes/enhancements/blob/9d127347773ad19894ca488ee04f1cd3af5774fc/keps/sig-node/2400-node-swap/README.md#proposal) kubelet 应能被配置成：

- 它可以在 swap 开启的状态下启动。
- 它会指示 Container Runtime Interface 默认给 Kubernetes 工作负载分配零 swap 内存。
- 你可以配置 kubelet，为整个节点指定 swap 的使用额度。

节点上的 swap 配置通过 KubeletConfiguration 里的 [`memorySwap`](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/) 暴露给集群管理员。作为集群管理员，你可以设置 `memorySwap.swapBehavior` 来指定节点在存在 swap 内存时的行为。

这一切之所以可行，是因为给容器运行时接口（CRI）新增了一个 `memory_swap_limit_in_bytes` 字段。kubelet 的配置会决定 kubelet 通过 CRI 指示容器运行时为每个容器分配多少 swap 内存。随后容器运行时会把这些 swap 设置写入容器级的 cgroup。

下图示意了配置项如何一路落到容器的 cgroup：

![kubelet 从 KubeletConfiguration 读取 swapBehavior，换算成每个容器的额度，经 CRI 的 memory_swap_limit_in_bytes 交给容器运行时，最终写入容器 cgroup。](/images/posts/kubernetes/392-run-nodes-with-swap-alpha/01-swap-config-path.svg)

## 我该怎么用？

在已经准备好 swap 的节点上，可以通过在 kubelet 上启用 `NodeSwap` 特性门控，并禁用 `failSwapOn` [配置项](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/#kubelet-config-k8s-io-v1beta1-KubeletConfiguration) 或 `--fail-swap-on` 命令行参数，来开启 Kubernetes 对该节点 swap 的使用。

你还可以选择性地配置 `memorySwap.swapBehavior`，以指定节点将如何使用 swap 内存。例如：

```
memorySwap:
  swapBehavior: LimitedSwap
```

`swapBehavior` 可用的配置选项有：

- `LimitedSwap`（默认）：Kubernetes 工作负载能使用的 swap 数额受到限制。节点上不由 Kubernetes 管理的负载仍然可以使用 swap。
- `UnlimitedSwap`：Kubernetes 工作负载可以按其请求使用任意多的 swap 内存，上限为系统限制。

如果没有指定 `memorySwap` 配置，而特性门控已启用，kubelet 默认会采用与 `LimitedSwap` 相同的行为。

`LimitedSwap` 设置的具体行为取决于节点运行的是 v1 还是 v2 版本的 control groups（也称 "cgroups"）：

- **cgroups v1：** 如果设置了 pod 的内存限制，Kubernetes 工作负载可以在该限制内任意搭配使用内存与 swap。
- **cgroups v2：** Kubernetes 工作负载不能使用 swap 内存。

> 💡 **译注**：这个「v1 能用、v2 不能用」的差异非常反直觉，因为它恰好和「cgroup v2 更完善」的直觉相反。原因是实现方式不同：cgroup v1 用 `memory.limit_in_bytes` 与 `memory.memsw.limit_in_bytes` 两个值，swap 额度等于两者之差，天然可以拆出来单独限制；cgroup v2 统一成 `memory.max` / `memory.swap.max`，而 1.22 这一版只把 CRI 的 swap 额度换算到 v1 的 memsw 语义，v2 路径尚未接通，所以行为退化成「不给 swap」。这也解释了为什么 beta 的工作重点是 Pod 级控制而非单纯打开 v2。

### 注意事项

系统上有 swap 会降低可预测性。swap 的性能比常规内存差，有时差好几个数量级，可能造成意料之外的性能回退。此外，swap 改变了系统在内存压力下的行为，而应用无法直接控制自己的哪部分内存被换出。由于启用 swap 会让 Kubernetes 中的工作负载使用更多无法被可预测核算的内存，它同时也提高了出现 noisy neighbour（吵闹邻居）以及意外装箱（packing）配置的风险，因为调度器无法把 swap 的使用量计算在内。

启用 swap 的节点性能取决于底层物理存储。当 swap 被使用时，在受每秒 I/O 操作数（IOPS）约束的环境中——例如带有 I/O 限流的云虚拟机——性能会比使用固态硬盘或 NVMe 这类更快的存储介质时显著更差。

因此，我们不推荐在对性能有要求的特定工作负载或环境中使用 swap。集群管理员和开发者应该先对节点和应用做基准测试，再在生产场景中使用 swap，而这件事[我们需要你的帮助](#我该如何参与)。

> 💡 **译注**：这条注意事项的实质是「swap 绕过了 Kubernetes 的两大核心假设」：一是内存是可预测、可核算的资源（调度器按 requests 装箱），二是内存压力会表现为可观测的 OOM 而非静默的性能下降。swap 一开，两个假设同时失效——调度器仍按内存 requests 排布 pod，但实际物理内存占用可能远低于 requests，于是节点被超卖；而内存不足时不再立刻 OOM，而是悄悄换页，延迟尖刺取代了明确的失败信号。这也是为什么即便到了 beta，官方依旧只建议在「内存受限设备」和「工作集远小于分配量」这两类场景试水。

## 展望未来

Kubernetes 1.22 引入了节点 swap 内存的 alpha 支持，我们会继续推进，争取在 1.23 版本晋级到 beta。这包括：

- 增加通过 cgroups 在 Pod 级别控制 swap 消耗的支持。
  - 这将包括：可以从 kubelet 在宿主机上检测到的 swap 中划出一部分作为系统保留量。
- 确定一套衡量节点 QoS 的指标，用于评估启用与不启用 swap 的节点在性能和稳定性上的差异。
- 从测试用例中收集反馈。
  - 我们会考虑为 swap 引入新的配置模式，例如为工作负载设置节点级的 swap 上限。

## 我能在哪里了解更多？

你可以在 Kubernetes 官网上查阅当前的[文档](https://kubernetes.io/docs/concepts/architecture/nodes/#swap-memory)。

如需更多信息、协助测试并提供反馈，请参阅 [KEP-2400](https://github.com/kubernetes/enhancements/issues/2400) 及其[设计提案](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/2400-node-swap/README.md)。

## 我该如何参与？

我们随时欢迎你的反馈！SIG Node [定期开会](https://github.com/kubernetes/community/tree/master/sig-node#meetings)，也可以通过 [Slack](https://slack.k8s.io/)（频道 **#sig-node**）或 SIG 的[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)[联系](https://github.com/kubernetes/community/tree/master/sig-node#contact)到我们。如果你想帮忙，欢迎直接联系我 Elana Hashman（Slack 和 GitHub 上都是 **@ehashman**）。

---

## 总结

- **开关方式**：启用 `NodeSwap` 特性门控 + 关闭 `failSwapOn`（或 `--fail-swap-on`），缺一不可；两者都做完 kubelet 才会在 swap 存在的节点上正常启动。
- **默认策略**：不写 `memorySwap` 时按 `LimitedSwap` 处理，意味着 Kubernetes 工作负载拿到的 swap 是受限的，但宿主上的非 K8s 进程不受影响。
- **实现链路**：`KubeletConfiguration.memorySwap.swapBehavior` → kubelet 换算额度 → CRI `memory_swap_limit_in_bytes` → 容器运行时 → 容器 cgroup。任何一环不支持，swap 就落不到容器上。
- **最大的坑是 cgroup 版本**：1.22 的 `LimitedSwap` 在 cgroups v2 上等于「禁用 swap」。如果你的节点已经是 cgroup v2（很多新发行版默认如此），开了特性门控也不会有效果。
- **风险边界**：swap 会破坏调度的可预测性（调度器不计 swap）、把 OOM 变成延迟抖动，且性能强依赖底层存储的 IOPS。生产启用前必须先做基准测试。
- **一句话概括**：1.22 的 swap 支持是「先给一个受控的口子」，用于收集真实数据，而不是鼓励你现在就把 swap 铺到生产。
