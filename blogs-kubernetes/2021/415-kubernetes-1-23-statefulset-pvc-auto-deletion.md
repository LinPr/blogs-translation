# Kubernetes 1.23：StatefulSet 的 PVC 自动删除（Alpha）

> 原文标题：Kubernetes 1.23: StatefulSet PVC Auto-Deletion (alpha)
> 原文链接：https://kubernetes.io/blog/2021/12/16/kubernetes-1-23-statefulset-pvc-auto-deletion/
> 发布日期：2021-12-16
> 原文作者：Matthew Cary (Google)

---

## 核心要点

- Kubernetes v1.23 为 StatefulSet 引入 Alpha 级的 PVC 保留策略，用 `whenDeleted` 与 `whenScaled` 两个字段决定 `volumeClaimTemplate` 生成的 PVC 何时被自动删除，需开启 `StatefulSetAutoDeletePVC` 特性门控。
- 两个字段各有 `Retain` / `Delete` 两种取值，两两组合共四种策略；默认（均不设置）等价于 `Retain` + `Retain`，与 v1.23 之前「永不清理」的行为完全一致。
- `whenScaled: Delete` 只在副本因**缩容**而不再需要时删除 PVC；节点 drain 导致 Pod 被重建、随后以新版本回到同一副本位置的情况**不会**触发删除。
- 删除走标准的对象删除（垃圾回收）路径，因此底层 PV 自身的 reclaim policy 依然生效，不会被绕过。
- 实现依赖 owner reference，而 Kubernetes 无法得知引用是「谁」设置的，StatefulSet 控制器有可能与自行设置引用的自定义控制器互相覆盖；但默认行为不引入任何新引用，所以向后兼容。

## 导读

在 v1.23 之前，StatefulSet 会创建 PVC，却从不管它们的后事：缩容或删除 StatefulSet 之后，PVC 与后端卷一直留着，要么手工清理，要么依赖某个你得自己找来评估的附加工具。这个问题在有状态工作负载里很常见——临时数据、ETL 中间结果、CI 里的短命集群，都在为「已经没用的卷」付钱。Kubernetes 1.23 给出的答案是给 StatefulSet spec 加一个保留策略矩阵：`whenDeleted` 管整个 StatefulSet 消失时怎么办，`whenScaled` 管缩容时怎么办，各自可选 `Retain` 或 `Delete`。这篇文章解释了该特性解决的痛点，逐一走完四种组合，并坦诚说明了基于 owner reference 实现可能带来的控制器冲突风险。

---

Kubernetes v1.23 为 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 引入了一项新的 Alpha 级策略，用于控制由 StatefulSet spec 模板生成的 [PersistentVolumeClaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)（PVC）的生命周期——适用于这些 PVC 应当在 StatefulSet 被删除、或 StatefulSet 中的 Pod 被缩容时自动删除的场景。

## 这个特性解决了什么问题？

StatefulSet 的 spec 可以包含 Pod 模板和 PVC 模板。当某个副本首次创建时，如果对应的 PVC 还不存在，Kubernetes 控制面会为该副本创建一个 PVC。在 Kubernetes v1.23 之前，控制面从不会清理为 StatefulSet 创建出来的 PVC——这件事被留给了集群管理员，或者留给你自己去找、去评估适用性、再去部署的某个附加自动化工具。无论是手工管理，还是通过 Helm 之类的工具管理，PVC 的常见管理模式都是：PVC 由管理它的那个工具跟踪，并具有显式的生命周期。因此，使用 StatefulSet 的工作流必须自行搞清楚「这个 StatefulSet 创建了哪些 PVC」以及「这些 PVC 的生命周期应该是什么」。

在这个新特性出现之前，当一个由 StatefulSet 管理的副本消失时——无论是因为 StatefulSet 减少了副本数，还是因为 StatefulSet 本身被删除——PVC 及其后端卷都会被保留下来，必须手工删除。当数据至关重要时，这种行为是恰当的；但在很多情况下，这些 PVC 里的持久化数据要么是临时的，要么可以从其他来源重建。在这些场景下，StatefulSet 或副本已经删除、PVC 及其后端卷却仍然残留，既没有必要，又会产生成本，还需要人工清理。

## 新的 StatefulSet PVC 保留策略

如果启用了这个 Alpha 特性，StatefulSet 的 spec 中会包含一个 PersistentVolumeClaim 保留策略。它用于控制由 StatefulSet 的 `volumeClaimTemplate` 创建出来的 PVC 是否被删除、以及何时被删除。保留策略的第一个迭代版本包含两种可能删除 PVC 的情形。

第一种情形是 StatefulSet 资源被删除（这同时意味着所有副本都被删除），由 `whenDeleted` 策略控制。第二种情形由 `whenScaled` 控制，即 StatefulSet 被缩容、移除了 StatefulSet 中的部分（而非全部）副本时。两种情形下，策略取值都可以是 `Retain`，表示对应的 PVC 不受影响；或者是 `Delete`，表示 PVC 会被删除。删除是通过标准的[对象删除](https://kubernetes.io/docs/concepts/architecture/garbage-collection/)完成的，因此，举例来说，底层 PV 自身的所有保留策略都会被遵守。

这个策略组合成一个包含四种情况的矩阵。下面我逐一走一遍，并为每种情况给出示例。

- **`whenDeleted` 与 `whenScaled` 都是 `Retain`。** 这与 StatefulSet 的既有行为一致：不会删除任何 PVC。它同时也是默认的保留策略。当 StatefulSet 卷上的数据可能无法替代、只应手工删除时，适合使用这一组合。
- **`whenDeleted` 是 `Delete`，`whenScaled` 是 `Retain`。** 这种情况下，只有当整个 StatefulSet 被删除时才会删除 PVC。如果 StatefulSet 被缩容，PVC 不受影响——这意味着如果之后又扩容，这些 PVC 可以被重新挂载，并带着上一个副本留下的数据。这种组合可用于临时性的 StatefulSet，比如 CI 实例或 ETL 流水线：这些数据只在 StatefulSet 的生命周期内需要，但在任务运行期间数据并不容易重建。任何被保留的状态，都是那些「先缩容、之后又扩容」的副本所需要的。
- **`whenDeleted` 与 `whenScaled` 都是 `Delete`。** 当某个副本不再被需要时，PVC 会被立即删除。注意，这不包括「Pod 被删除、然后以新版本重新调度」的情况，例如节点被 drain、Pod 需要迁移到别处。只有当副本确实不再被需要——也就是发生了缩容或 StatefulSet 被删除——PVC 才会被删除。适用场景是数据不需要活过其副本的生命：也许是数据很容易重建，删除未使用 PVC 省下的成本比快速扩容更重要；也许是创建新副本时，上一个副本的数据本来就不可用，反正都要重建。
- **`whenDeleted` 是 `Retain`，`whenScaled` 是 `Delete`。** 这与上一种情况类似：保留 PVC 以便扩容时快速复用的收益很小。一个可能的例子是 Elasticsearch 集群：通常你会根据需求对它做扩缩容，同时保证一个最小副本数（例如 3 个）。缩容时，数据会从被移除的副本上迁走，保留这些 PVC 没有收益。但是，把整个 Elasticsearch 集群临时下线做维护是有用的：如果需要让 Elasticsearch 系统离线，可以临时删除 StatefulSet，之后再重建 StatefulSet 把集群拉起来。承载 Elasticsearch 数据的 PVC 依然存在，新副本会自动使用它们。

![两个字段各取 Retain / Delete，组合成四种策略。默认的 Retain + Retain 完全等价于 v1.23 之前的行为，所以默认升级是安全的。](/images/posts/kubernetes/415-kubernetes-1-23-statefulset-pvc-auto-deletion/01-retention-matrix.svg)

> 💡 **译注**：之所以「缩容后保留、扩容时还能接上」，是因为 StatefulSet 给 PVC 的命名是确定性的——`<volumeClaimTemplate 名>-<StatefulSet 名>-<序号>`。序号决定身份，所以缩容删掉 `web-2` 再扩容回来，控制器申请的仍然是同名的那个 PVC，只要它还在，数据就自动回来了。这也是为什么 `whenScaled: Delete` 是一个不可逆的决定：PVC 一删，同名重建的是空卷，数据回不来。

访问[文档](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/#persistentvolumeclaim-policies)查看全部细节。

## 接下来做什么？

启用这个特性试一试！在集群上开启 `StatefulSetAutoDeletePVC` 特性门控，然后用新策略创建一个 StatefulSet。测试一下，并告诉我们你的想法！

我非常想知道这种 owner reference 机制在实践中是否好用。举例来说，我们意识到 Kubernetes 中并没有任何机制能知道「是谁设置了某个引用」，因此 StatefulSet 控制器有可能与那些设置自己引用的自定义控制器相互冲突。幸运的是，维持现有的保留行为并不涉及任何新的 owner reference，所以默认行为是兼容的。

请给任何你报告的问题打上 `sig/apps` 标签，并指派给 Matthew Cary（GitHub 上的 [@mattcary](https://github.com/mattcary)）。

祝你用得开心！

---

## 总结

- **问题的本质是「谁负责 PVC 的后事」。** StatefulSet 只负责创建 PVC，删除责任一直是外部的；这个特性把责任收回到 StatefulSet 自己的 spec 里，用声明式字段表达。
- **默认值即旧行为。** 不设置策略时是 `Retain` + `Retain`，不会删除任何 PVC，也不会产生新的 owner reference，因此升级到 1.23 并不会改变现有集群的行为。
- **两个维度要分开想。** `whenDeleted` 回答「整个 StatefulSet 没了，数据还要吗」，`whenScaled` 回答「临时缩容，回来时还要接上旧数据吗」——后者直接影响扩容的语义：保留则复用旧卷，删除则每次扩容都是空卷。
- **缩容 ≠ 重启。** `whenScaled: Delete` 只认「副本数减少」这一事件，节点 drain、Pod 被重新调度不会误删 PVC，这一点是刻意设计的。
- **删除不是绕过存储层。** PVC 走标准垃圾回收，PV 的 `Retain` / `Delete` reclaim policy 仍然决定后端卷的最终命运，两层策略要一起看。
- **实现上仍有争议点。** Alpha 阶段基于 owner reference，而集群无法记录引用的来源，多控制器写同一对象时可能互相覆盖；这一点在特性毕业前需要观察。

一句话概括：Kubernetes 1.23 让 StatefulSet 终于能声明「我的 PVC 该在什么时候消失」，但四种组合的选择，取决于你的数据是「可重建」还是「唯一」。
