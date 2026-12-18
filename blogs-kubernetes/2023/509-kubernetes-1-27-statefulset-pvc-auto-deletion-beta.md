# Kubernetes 1.27：StatefulSet 的 PVC 自动删除（Beta）

> 原文标题：Kubernetes 1.27: StatefulSet PVC Auto-Deletion (beta)
> 原文链接：https://kubernetes.io/blog/2023/05/04/kubernetes-1-27-statefulset-pvc-auto-deletion-beta/
> 发布日期：2023-05-04
> 原文作者：Matthew Cary (Google)

---

## 核心要点

- Kubernetes v1.27 把 StatefulSet 的 PVC 保留策略推入 Beta，特性门控 `StatefulSetAutoDeletePVC` 默认开启。
- 新策略由两个互相独立的字段组成：`whenDeleted`（整个 StatefulSet 被删除时）与 `whenScaled`（仅缩容时），各自取 `Retain` 或 `Delete`，组合出四种行为。
- 两个字段都取 `Retain` 是默认值，也就是此前的行为：PVC 永不自动清理，必须手工删除。
- 删除走的是正常的[对象删除](https://kubernetes.io/docs/concepts/architecture/garbage-collection/)流程，因此底层 PV 的回收策略（`Retain` / `Delete`）依然被尊重。
- `Pod` 因为 node drain 被重建**不算**「副本不再需要」，PVC 不会因此被删除；只有缩容与 StatefulSet 删除才会触发。
- 机制依赖 owner reference：Kubernetes 无法知道是谁设置了某个 reference，StatefulSet 控制器有可能与自行设置 reference 的自定义控制器互相覆盖——这是作者明确点出的实践风险。

## 导读

在此之前，StatefulSet 创建出来的 PVC 是一种「只生不养」的资源：控制面负责创建，却从不负责回收，删掉 StatefulSet 之后那堆 PVC 和背后的块存储会安静地留在那里继续计费，直到有人手工清理。手工清理在生产环境里意味着要么写一套定时脚本去猜哪些 PVC 属于哪个已删除的工作负载，要么依赖 Helm 这类工具自己的生命周期管理——而这两条路都很容易出错。1.27 把这个决定权交还给 StatefulSet 的 spec：用两个字段分别描述「整体删除时」与「缩容时」要不要一块删。这篇是特性作者的说明，逐个走完了四种组合以及各自适合的负载形态。

---

Kubernetes v1.27 把 [`StatefulSet`](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 的一个新策略机制推入 Beta，用于控制其 [`PersistentVolumeClaim`](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)（PVC）的生命周期。新的 PVC 保留策略让用户可以指定：当 `StatefulSet` 被删除、或 `StatefulSet` 中的副本被缩容时，由 `StatefulSet` spec 模板生成的那些 PVC 应该被自动删除，还是被保留。

## 它解决了什么问题

`StatefulSet` 的 spec 可以包含 `Pod` 与 PVC 模板。当某个副本首次被创建时，如果对应的 PVC 尚不存在，Kubernetes 控制面会为该副本创建一个 PVC。在 PVC 保留策略出现之前，控制面从不清理为 `StatefulSet` 创建的 PVC——这件事留给了集群管理员，或者留给某些附加的自动化工具：你得先找到合适的工具、确认它适用、再部署它。而管理 PVC 的常见做法——无论是手工还是借助 Helm 之类的工具——都是由管理该 PVC 的工具来跟踪，并赋予显式的生命周期。使用 `StatefulSet` 的工作流则必须自行判断：哪些 PVC 是由这个 `StatefulSet` 创建的，它们的生命周期又该是什么。

在这个新特性之前，当一个由 StatefulSet 管理的副本消失时——无论是因为 `StatefulSet` 降低了副本数，还是因为它的 `StatefulSet` 被删除——PVC 及其背后的卷都会保留下来，必须手工删除。当数据至关重要时，这种行为是恰当的；但在很多情况下，这些 PVC 里的持久数据要么是临时的，要么可以从其他来源重建。在这些场景里，`StatefulSet` 或其副本删除后仍然残留的 PVC 与底层卷并无必要，既产生费用，又需要人工清理。

## 新的 `StatefulSet` PVC 保留策略

新的 `StatefulSet` PVC 保留策略用于控制由 `StatefulSet` 的 `volumeClaimTemplate` 创建的 PVC 是否删除、以及何时删除。有两个场景会发生这种情况。

第一个场景是 `StatefulSet` 资源被删除（这意味着所有副本也随之被删除）。这由 `whenDeleted` 策略控制。第二个场景由 `whenScaled` 控制，即 `StatefulSet` 被缩容、移除了其中一部分（而非全部）副本时。在这两种场景下，策略都可以取 `Retain`——对应的 PVC 不会被触碰；或者取 `Delete`——意味着 PVC 会被删除。删除是通过正常的[对象删除](https://kubernetes.io/docs/concepts/architecture/garbage-collection/)完成的，因此比方说，底层 PV 的所有保留策略都会得到遵守。

这个策略构成一个包含四种情况的组合矩阵。我会逐一走一遍，并为每种情况给出示例。

- **`whenDeleted` 与 `whenScaled` 都取 `Retain`。**

  这与 `StatefulSet` 现有的行为一致，不会有任何 PVC 被删除。这也是默认的保留策略。当 `StatefulSet` 卷上的数据不可替代、只应被手工删除时，适合使用这个组合。
- **`whenDeleted` 取 `Delete`，`whenScaled` 取 `Retain`。**

  这种情况下，只有当整个 `StatefulSet` 被删除时 PVC 才会被删除。如果 `StatefulSet` 被缩容，PVC 不会被触碰，意味着一旦发生扩容，它们可以连同上一个副本的数据一起被重新挂载。这或许适用于临时性的 `StatefulSet`，例如 CI 实例或 ETL 流水线：`StatefulSet` 上的数据只需要在其生命周期内存在，但任务运行期间这些数据不易重建；任何被保留下来的状态，都是那些先缩容再扩容的副本所需要的。
- **`whenDeleted` 与 `whenScaled` 都取 `Delete`。**

  副本不再被需要时，PVC 会立即被删除。注意，这不包括 `Pod` 被删除并重新调度新版本的情况，例如节点被 drain、`Pod` 需要迁移到别处时。只有当副本确实不再被需要——也就是发生了缩容或 `StatefulSet` 删除——PVC 才会被删除。这个用法适用于数据不需要活过副本寿命的场景。也许数据很容易重建，删掉闲置 PVC 带来的成本节省比快速扩容更重要；也许新建副本时上一个副本的数据本来就用不上、无论如何都要重建。
- **`whenDeleted` 取 `Retain`，`whenScaled` 取 `Delete`。**

  这与上一种情况类似，即保留 PVC 以便缩容后快速复用几乎没有收益。一个可能使用该组合的例子是 Elasticsearch 集群。通常你会根据需求对这个工作负载做扩缩容，同时保证一个最小副本数（例如 3）。缩容时，数据会从被移除的副本上迁走，保留这些 PVC 没有收益。然而，为了维护而把整个 Elasticsearch 集群临时下线，可能是有用的。如果你需要让 Elasticsearch 系统停机，可以临时删除 `StatefulSet`，随后再通过重建 `StatefulSet` 把集群带回来；承载 Elasticsearch 数据的 PVC 依然存在，新副本会自动使用它们。

下图把四种组合并排放在一起：

![两个字段各自独立取值，所以四种组合都要想清楚；默认值是两个 Retain，与旧行为完全一致。](/images/posts/kubernetes/509-kubernetes-1-27-statefulset-pvc-auto-deletion-beta/01-retention-matrix.svg)

> 💡 **译注**：为什么这个特性要拆成「两个开关」而不是一个「删不删」的布尔值？因为缩容与整体删除在语义上完全不同。缩容往往是一次**可逆的**弹性动作——流量低谷缩掉两个副本，高峰再扩回来，此时保留 PVC 相当于保住了预热好的本地状态；而删除 StatefulSet 通常是「这个工作负载不再需要了」的终局动作，PVC 里的东西多半已无意义。用两个字段表达，才能覆盖「缩容要快、下线要干净」这类组合诉求。反过来也要注意：`Delete` 是不可撤销的，配错一次就是数据没了。

访问[文档](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#persistentvolumeclaim-policies)可以看到所有细节。

## 下一步

去试试吧！`StatefulSetAutoDeletePVC` 特性门控处于 Beta 阶段，在运行 Kubernetes 1.27 的集群上默认开启。用新策略创建一个 `StatefulSet`，测一测，然后告诉我们你的想法！

我非常好奇这套 owner reference 机制在实践中是否好用。举个例子，我意识到 Kubernetes 里并没有机制能知道是谁设置了一个 reference，所以 `StatefulSet` 控制器有可能会和那些自行设置 reference 的自定义控制器相互冲突。幸运的是，维持现有的保留行为并不涉及任何新的 owner reference，因此默认行为是兼容的。

反馈问题时请打上 `sig/apps` 标签，并指派给 Matthew Cary（GitHub 上的 [@mattcary](https://github.com/mattcary)）。

祝你用得顺手！

---

## 总结

- **默认不变**：`whenDeleted` 与 `whenScaled` 都默认为 `Retain`，升级到 1.27 不会突然删掉任何人的数据卷。
- **两个字段正交**：「缩容时保留、下线时删除」这类组合正是设计目的，别只把它当成一个总开关。
- **删除仍是引用安全的**：走垃圾回收路径，底层 PV 的 `reclaimPolicy` 依然生效，`Retain` 的 PV 不会连带被删。
- **drain 不算缩容**：节点维护导致 Pod 重建时 PVC 不会被删，这一点常被误解。
- **典型配对是 Elasticsearch 的「缩容删、下线留」**：缩容时数据已迁走，留 PVC 没意义；维护停机则靠重删重建 StatefulSet 把数据接回来。
- **留意 owner reference 冲突**：如果集群里有别的控制器也在给 PVC 设 owner reference，两者可能互相覆盖——这是作者自己保留的疑问，生产环境建议先在灰度集群验证。
