# Kubernetes 1.24：存储容量跟踪正式 GA

> 原文标题：Kubernetes 1.24: Storage Capacity Tracking Now Generally Available
> 原文链接：https://kubernetes.io/blog/2022/05/06/storage-capacity-ga/
> 发布日期：2022-05-06
> 原文作者：Patrick Ohly (Intel)

---

## 核心要点

- 存储容量跟踪（storage capacity tracking）随 Kubernetes 1.24 正式 GA，此前在 1.21 以 beta 形式提供。
- 机制是 CSI 驱动发布剩余容量信息，kube-scheduler 在 Pod 还有未供给卷时用这些信息挑选合适的节点，避免盲选。
- 没有这些信息时，调度器会随机选中一个卷根本供给不出来的节点，Pod 于是永远卡在无法调度的状态。
- 容量信息是"发布在前、消费在后"，可能已经过期；供给失败时卷供给流程会告知调度器换节点重试。
- GA 前重做的压测确认：开启该特性后 Pod 能吃掉集群里的全部存储，关闭时 Pod 会卡住。
- 两个已知缺口：多卷 Pod 会被已供给的卷锁死后续调度；Cluster Autoscaler 仍无法为带卷的 Pod 做扩容模拟，相关 PR 未合入。

## 导读

"Pod 一直 Pending，说是没节点可调度，可节点明明有空间"——本地存储场景下的这类问题，根因往往是调度器对存储容量一无所知：它只能盲选节点，而卷可能根本建不出来。存储容量跟踪把 CSI 驱动掌握的剩余容量变成调度器可见的信号，1.24 起正式 GA。这篇文章不只讲它解决了什么，还专门用一节讲它**没**解决什么：多卷 Pod 的死锁、Cluster Autoscaler 的缺位、以及一个被否决的原型 PR。读完你能判断自己的场景能不能靠它解决，以及还差哪一块。

---

Kubernetes v1.24 把[存储容量](/docs/concepts/storage/storage-capacity/)跟踪作为正式可用（GA）特性带给了大家。

## 我们解决了什么问题

正如[此前那篇介绍该特性的博客](/blog/2021/04/14/local-storage-features-go-beta/)中更详细解释的那样，存储容量跟踪允许 CSI 驱动发布剩余容量的信息。当某个 Pod 还有卷尚未供给时，kube-scheduler 会用这些信息为该 Pod 挑选合适的节点。

没有这些信息时，Pod 可能永远卡在无法被调度到合适节点的状态：kube-scheduler 只能盲选，并且总会选中一个卷供给不出来的节点，因为该节点上由 CSI 驱动管理的底层存储系统已经没有足够容量了。

由于 CSI 驱动发布容量信息的时间与实际使用这些信息的时间并不一致，信息在消费时可能已经不再准确，因此仍然可能出现"选中的节点最终不可行"的情况。卷供给流程会从这种情况中恢复：它会通知调度器，需要换一个节点重试。

下图示意容量信息在整个调度闭环中的位置，以及"换节点重试"这条回流路径：

{{< figure src="/images/posts/kubernetes/432-storage-capacity-ga/01-scheduling-loop.svg"
    caption="存储容量感知的调度闭环：CSI 驱动发布的容量对象被 kube-scheduler 消费，供给失败时回头通知调度器换节点重试。" >}}

为晋升 GA 而重新执行的[负载测试](https://github.com/kubernetes-csi/csi-driver-host-path/blob/master/docs/storage-capacity-tracking.md)确认：开启存储容量跟踪时，集群中的全部存储都能被 Pod 消费掉；而不开启时，Pod 会卡住。

## 我们*没有*解决什么问题

从一次失败的卷供给尝试中恢复，有一个已知限制：如果一个 Pod 使用两个卷，而其中只有一个能被供给，那么之后所有的调度决策都会受那个已被供给的卷约束。如果该卷是节点本地的，而另一个卷无法在该节点上供给，这个 Pod 就卡死了。这个问题早于存储容量跟踪出现；虽然额外的信息降低了它发生的概率，但无法在所有情况下避免——当然，除非每个 Pod 只用一个卷。

一个解决思路在 [KEP 草案](https://github.com/kubernetes/enhancements/pull/1703)中提出过：已经被供给、但尚未被使用的卷不可能含有任何有价值的数据，因此可以释放掉、换到别的地方重新供给。SIG Storage 正在寻找有兴趣继续推进这件事的开发者。

同样尚未解决的，是 Cluster Autoscaler 对带卷 Pod 的支持。针对具备存储容量跟踪能力的 CSI 驱动，曾有一个原型在[一个 PR](https://github.com/kubernetes/autoscaler/pull/3887) 中被开发与讨论。该原型本意是适用于任意 CSI 驱动，但这种灵活性让配置变得困难，也拖慢了扩容操作：由于 autoscaler 无法模拟卷供给，它只能一次给集群扩容一个节点，这被认为不够用。

因此那个 PR 没有被合并，需要一种 autoscaler 与 CSI 驱动耦合更紧的新方案。为此，我们还需要更清楚地了解：哪些本地存储 CSI 驱动会被与集群自动扩缩容组合使用。如果这件事最终催生新的 KEP，那么用户必须先在实践中试用实现，它才能进入 beta 或 GA。所以，如果你对这个话题有兴趣，请联系 SIG Storage。

{{< figure src="/images/posts/kubernetes/432-storage-capacity-ga/02-solved-vs-open.svg"
    caption="GA 划定的能力边界：调度时的容量感知已经解决，多卷 Pod 的死锁与 Cluster Autoscaler 的卷感知都还留在门外。" >}}

> 💡 **译注**：这套机制的关键在于"容量信息是快照而非实时状态"。CSI 驱动按周期把容量写进 `CSIStorageCapacity` 对象，调度器读的是快照；从读取到真正创建卷之间，别的 Pod 可能已经把容量占掉。Kubernetes 的处理方式不是加锁，而是把"选错了"当成正常路径：供给失败后给节点打标记、让调度器重新选——所以"调度成功"不等于"卷一定建得出来"，这正是它无法承诺多卷 Pod 一定能落地、也无法让 autoscaler 精确模拟的原因。

## 致谢

非常感谢社区中为本特性做出贡献或提供反馈的成员，包括 [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling)、[SIG Autoscaling](https://github.com/kubernetes/community/tree/master/sig-autoscaling)，当然还有 [SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 的成员！

---

## 总结

- **存储容量跟踪解决的是"盲选"而不是"容量不足"**：它让调度器看得见剩余容量，选一个大概率可行的节点；容量真的不够时，它救不了你。
- **快照语义决定了必须有重试回流**：容量发布在前、消费在后，因此"调度成功但供给失败"是设计内的正常路径，节点会被标记，Pod 重新被调度。
- **多卷 Pod 仍是硬骨头**：只要有一个卷已经被供给并绑定到某个节点，后续调度就被它锁死。原文给出的唯一可靠规避方式是"每个 Pod 只用一个卷"。
- **Cluster Autoscaler 场景尚不可用**：原型 PR 因无法模拟卷供给、只能逐台扩容而被放弃，新方案需要 autoscaler 与 CSI 驱动更紧耦合，且目前仍缺清晰的落地路径。
- **压测是这次 GA 的底气**：开启特性可以把集群存储吃满，关闭则会卡住——这个对比比任何设计文档都更有说服力。
- 一句话概括：它把"调度器看不见存储"这个盲区补上了，但把"容量预测"和"多卷协同"两件事留给了未来。
