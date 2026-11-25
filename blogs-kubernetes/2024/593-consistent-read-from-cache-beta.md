# Kubernetes v1.31：用「从缓存一致读」加速集群性能

> 原文标题：Kubernetes v1.31: Accelerating Cluster Performance with Consistent Reads from Cache
> 原文链接：https://kubernetes.io/blog/2024/08/15/consistent-read-from-cache-beta/
> 发布日期：2024-08-15
> 原文作者：Marek Siarkowicz (Google)

---

## 核心要点

- 「从缓存一致读」（consistent reads from cache）在 Kubernetes v1.31 晋级 **Beta 并默认开启**，带过滤条件的读请求可以直接由 kube-apiserver 的 watch cache 提供。
- 关键在于借用 etcd 的 **progress notification** 机制：先确认缓存已追平到 etcd 的某个 revision，再返回缓存数据，从而在不牺牲强一致性的前提下省掉一次全量 etcd 读。
- 前置条件是 etcd **3.4.31+ 或 3.5.13+**；更老的 etcd 版本上 Kubernetes 会自动回退为直接从 etcd 提供一致读。
- 5,000 节点集群的扩展性测试结果：kube-apiserver CPU 降低 **30%**、etcd CPU 降低 **25%**、Pod LIST 请求的 p99 延迟降低最多 **3 倍**（5 秒 → 1.5 秒）。
- 收益最大的场景是「按 label 或 field selector 过滤」的 LIST——这类请求过去必须把整个数据集从 etcd 拉出来再在 apiserver 内存里过滤。
- 下一步是给 watch cache 加**分页**支持，那会解锁更多优化空间。

## 导读

kubelet 只关心调度到自己节点上的 Pod，但过去它的一次 LIST 会让 API server 和 etcd 处理集群里的所有 Pod——因为 label/field 过滤只能在 apiserver 内存里做。watch cache 本来存着一份集群快照，问题在于没人能证明它「足够新」，所以强一致的读请求一直绕不开 etcd 的 quorum read。v1.31 的这项改动把「足够新」变成了一个可证明的命题：向 etcd 要一条 progress notification，拿到 revision，就有了从缓存返回的依据。这篇文章讲清了这个机制、前置条件，以及它在 5,000 节点集群上量出来的收益。

---

Kubernetes 以其对容器化应用的稳健编排能力著称，但随着集群规模增长，控制平面承受的压力可能成为瓶颈。一个长期存在的关键挑战是：确保从 etcd 数据存储进行强一致读，而这需要资源开销很大的 quorum read。

今天，Kubernetes 社区很高兴地宣布一项重大改进：*从缓存一致读*（consistent reads from cache）在 Kubernetes v1.31 中晋级 Beta。

### 为什么一致读很重要

一致读对于确保 Kubernetes 组件掌握集群最新状态至关重要。保证一致读，是维持 Kubernetes 操作准确性与可靠性的关键，它让各组件能够基于最新信息做出有依据的决策。在大规模集群中，拉取并处理这些数据可能成为性能瓶颈，对那些需要过滤结果的请求尤其如此。虽然 Kubernetes 可以直接在 etcd 内部按 namespace 过滤数据，但任何其他基于 label 或 field selector 的过滤，都要求先把整个数据集从 etcd 取出，再由 Kubernetes API server 在内存中过滤。这对 kubelet 这类组件影响尤其大——它只需要列出调度到自己节点上的 Pod，但在此之前，API server 和 etcd 必须处理集群中的全部 Pod。

### 突破点：有把握地使用缓存

Kubernetes 长期以来一直用 watch cache 来优化读操作。watch cache 保存集群状态的一份快照，并通过 etcd watch 接收更新。但在此之前，它无法直接提供一致读，因为没有任何机制能保证缓存足够新。

*从缓存一致读*这项特性通过利用 etcd 的 [progress notification](https://etcd.io/docs/v3.5/dev-guide/interacting_v3/#watch-progress) 机制解决了这个问题。这些通知告诉 watch cache：它的数据相对于 etcd 有多新。当收到一致读请求时，系统首先检查 watch cache 是否已是最新。如果缓存不够新，系统就向 etcd 查询 progress notification，直到确认缓存足够新鲜。一旦就绪，这次读就高效地直接从缓存返回，这可以显著提升性能，尤其是在原本需要从 etcd 拉取大量数据的场景下。这样一来，带数据过滤的请求也能由缓存来服务，只需要从 etcd 读取极少量元数据。

下图展示一次一致读请求的路径：

{{< figure src="/images/posts/kubernetes/593-consistent-read-from-cache-beta/01-consistent-read-path.svg"
    caption="apiserver 先判断 watch cache 是否足够新；不够新时只向 etcd 索取 progress notification（少量元数据），追平后仍从缓存返回完整结果集。" >}}

**重要说明：** 要享受这项特性的收益，你的 Kubernetes 集群必须运行 etcd 3.4.31+ 或 3.5.13+。对于更老的 etcd 版本，Kubernetes 会自动回退为直接从 etcd 提供一致读。

> 💡 **译注**：为什么一条 progress notification 就能证明缓存「足够新」？etcd 的 revision 是全序单调递增的。apiserver 发起读请求时先记下当前的 etcd revision R，然后要求 etcd 在进度上追到 ≥ R 并回一条通知；收到通知说明所有 ≤ R 的写入都已经通过 watch 流灌进了 watch cache。此时从缓存读到的数据版本不早于 R，与「直接读 etcd」在一致性上等价。整个过程的成本是**一次轻量的进度确认**，而不是把对象全量拉一遍——这就是收益的来源。要注意它保证的是「不早于请求开始时的版本」，也就是 linearizable 读的语义，而不是某个固定快照。

### 你会感受到的性能提升

这个看起来简单的改动，对 Kubernetes 的性能与可扩展性有深远影响：

- **降低 etcd 负载：** Kubernetes v1.31 可以把一部分工作从 etcd 卸载出去，为其他关键操作腾出资源。
- **降低延迟：** 从缓存提供读，比从 etcd 拉取并处理数据快得多。这带来组件更快的响应，从而提升整个集群的响应能力。
- **改善可扩展性：** 拥有数千节点和 Pod 的大型集群收益最明显，因为 etcd 负载下降让控制平面能处理更多请求而不牺牲性能。

**5k 节点扩展性测试结果：** 在最近针对 5,000 节点集群的扩展性测试中，启用从缓存一致读带来了可观的改善：

- kube-apiserver CPU 用量**降低 30%**
- etcd CPU 用量**降低 25%**
- Pod LIST 请求的 99 分位延迟**最多降低 3 倍**（从 5 秒降到 1.5 秒）

### 下一步是什么？

随着晋级 Beta，从缓存一致读默认开启，为所有运行受支持 etcd 版本的 Kubernetes 用户带来无感的性能提升。

我们的旅程不止于此。Kubernetes 社区正在积极探索 watch cache 中的分页（pagination）支持，这将在未来解锁更多性能优化。

### 如何开始

升级到 Kubernetes v1.31，并确认你使用的是 etcd 3.4.31+ 或 3.5.13+，是体验从缓存一致读收益的最简单方式。如果你有任何问题或反馈，欢迎联系 Kubernetes 社区。

**告诉我们** *从缓存一致读* **如何改变了你的 Kubernetes 使用体验！**

特别感谢 @ah8ad3 和 @p0lyn0mial 对本特性的贡献！

---

## 总结

- **它优化的是「过滤型读」，不是全部读**：按 namespace 过滤本来就能在 etcd 内完成，收益有限；真正被救的是带 label/field selector 的 LIST，这类请求过去必须全量拉取再内存过滤，kubelet 的 Pod 列表就是典型受害者。
- **一致性没有打折，只是把证明成本降下来了**：返回的数据依然满足强一致语义，省掉的是「把完整数据集从 etcd 搬一遍」这一动作。理解这一点很重要——它不是把强一致降级成最终一致来换性能。
- **默认开启，但依赖 etcd 版本**：Beta 阶段无需改任何开关。但 etcd 低于 3.4.31 / 3.5.13 时特性自动失效并回退，所以升级 Kubernetes 之前应先确认 etcd 版本，否则你会以为优化生效了、实际并没有。
- **收益随规模放大**：5,000 节点上的 30%/25%/3x 是控制平面侧的数字，小集群上这几项优化基本感知不到——但也不会有副作用。
- **一句话**：这是「用元数据换数据搬运」的典型案例，用一条 progress notification 的往返，替代一次可能涉及数十万对象的 etcd 全量读取。
