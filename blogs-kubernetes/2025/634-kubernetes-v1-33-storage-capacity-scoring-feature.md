# Kubernetes v1.33：为动态供应按节点存储容量打分（Alpha）

> 原文标题：Kubernetes v1.33: Storage Capacity Scoring of Nodes for Dynamic Provisioning (alpha)
> 原文链接：https://kubernetes.io/blog/2025/04/30/kubernetes-v1-33-storage-capacity-scoring-feature/
> 发布日期：2025-04-30
> 原文作者：Yuma Ogami（Cybozu）

---

## 核心要点

- Kubernetes v1.33 新增 Alpha 特性 `StorageCapacityScoring`（KEP-4049），让 kube-scheduler 在拓扑感知卷供应（topology-aware volume provisioning）时，能按节点的**剩余存储容量**给节点打分。
- 此前只能通过 filter 把存储不足的节点滤掉，无法在「都放得下」的节点之间做偏好选择；要按容量调度必须自己写并部署 scheduler extender。
- 打分通过 VolumeBinding 插件的 `shape` 参数配置：给若干 `(utilization, score)` 点，默认优先**剩余容量最多**的节点，也可以反过来优先剩余容量最少的节点。
- 两种典型用法：为 node-local PV 留出后续扩容空间（优先空闲最多的节点）；或在云上尽量少开节点、按最满优先填满（优先剩余最少的节点）。
- Alpha 阶段默认关闭，需要在 kube-scheduler 的 `--feature-gates` 中加 `StorageCapacityScoring=true`。
- 它取代静态供应场景下的 `VolumeCapacityPriority`，但**默认偏好方向相反**：`VolumeCapacityPriority` 默认偏好剩余容量少的节点，`StorageCapacityScoring` 默认偏好剩余容量多的节点。

## 导读

调度器一直缺一块能力：在「存储够用」的节点里挑一个更合适的。`VolumeBinding` 插件此前只做 Filter——容量不足就出局，都够用时按什么排序则留给别处。v1.33 的 `StorageCapacityScoring` 补上了 Score 这一步，并且把偏好方向做成了可配置的曲线，而不是写死的规则。这篇文章不长，重点在三点：这个特性解决什么具体问题、`shape` 里的两个端点该怎么读、以及它和即将被取代的 `VolumeCapacityPriority` 在默认行为上的差异（这个差异是个容易踩的坑）。读完你能判断自己该不该启用它，以及默认方向是否符合你的集群策略。

---

Kubernetes v1.33 引入了一个名为 `StorageCapacityScoring` 的新 Alpha 特性。该特性为配合[拓扑感知卷供应](https://kubernetes.io/blog/2018/10/11/topology-aware-volume-provisioning-in-kubernetes/)的 Pod 调度新增了一种打分方法。这个特性让调度 Pod 到「可用存储容量最多」或「可用存储容量最少」的节点变得更简单。

## 关于这个特性

这个特性扩展了 kube-scheduler 的 VolumeBinding 插件，利用从 [Storage Capacity](https://kubernetes.io/docs/concepts/storage/storage-capacity/) 获得的节点存储容量信息来执行打分。目前你只能把存储容量不足的节点过滤掉。因此，若想实现基于存储容量的 Pod 调度，你必须使用 scheduler extender。

> 💡 **译注**：为什么「只在 Filter 阶段判断容量」不够？因为 Filter 是二值判定：节点要么能放下请求的卷，要么不能。当十个节点的剩余容量都够放下一个 100Gi 的 PV 时，调度器对它们一视同仁，最终结果由其他打分项（如资源均衡度）甚至随机性决定。这意味着 PV 可能被分配到只剩 120Gi 的节点上，很快触顶；也可能被分配到最空的节点上，导致节点被零散填满、云上无法缩容。Score 阶段才能表达「在都可行的前提下我更想要谁」，而这恰恰决定了长期的容量水位与成本。

这个特性对供应 node-local PV 很有用——这类 PV 有基于节点存储容量的尺寸上限。使用这个特性，你可以把 PV 分配给可用存储空间最多的节点，以便后续能尽可能扩充 PV。

另一个用例是：在云环境中为了降低运维成本，你可能希望尽可能减少节点数量，于是选择存储容量最少的节点。这个特性通过更顺序地填满节点来帮助最大化资源利用率——从「已被使用得最多、但仍能容纳所请求卷大小」的节点开始。

下图说明打分发生在过滤之后、且只影响「都通过过滤的节点」：

![VolumeBinding 插件在拓扑感知供应中先按存储容量做 Filter（容量不足直接出局），再对通过过滤的节点按剩余容量打分；StorageCapacityScoring 补的正是后半段。](/images/posts/kubernetes/634-kubernetes-v1-33-storage-capacity-scoring-feature/01-scoring-position.svg)

## 如何使用

### 启用该特性

在 Alpha 阶段，`StorageCapacityScoring` 默认关闭。要使用它，请在 kube-scheduler 的命令行选项 `--feature-gates` 中加入 `StorageCapacityScoring=true`。

### 配置变更

你可以使用 VolumeBinding 插件配置中的 `shape` 参数，基于存储利用率来配置节点优先级。这允许你优先选择可用存储容量更高的节点（默认），或者反过来，优先选择可用存储容量更低的节点。例如，要优先选择可用存储容量更低的节点，可以这样配置 `KubeSchedulerConfiguration`：

```yaml
apiVersion: kubescheduler.config.k8s.io/v1
kind: KubeSchedulerConfiguration
profiles:
  ...
  pluginConfig:
  - name: VolumeBinding
    args:
      ...
      shape:
      - utilization: 0
        score: 0
      - utilization: 100
        score: 10
```

更多细节请参考[文档](https://kubernetes.io/docs/reference/config-api/kube-scheduler-config.v1/#kubescheduler-config-k8s-io-v1-VolumeBindingArgs)。

`shape` 的读法值得单独说明：它给出的是一组 `(utilization, score)` 断点，调度器在这些点之间做线性插值，得到「该节点存储利用率对应的分数」。

![shape 是两个断点组成的直线：默认（utilization 0 → score 10，utilization 100 → score 0）偏好最空的节点；反转两个 score 值后偏好最满的节点。](/images/posts/kubernetes/634-kubernetes-v1-33-storage-capacity-scoring-feature/02-shape-curve.svg)

## 延伸阅读

- [KEP-4049: Storage Capacity Scoring of Nodes for Dynamic Provisioning](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/4049-storage-capacity-scoring-of-nodes-for-dynamic-provisioning/README.md)

## 补充说明：与 VolumeCapacityPriority 的关系

在静态供应期间基于可用存储容量执行节点打分的 Alpha feature gate `VolumeCapacityPriority` 将被弃用，并由 `StorageCapacityScoring` 取代。

请注意：`VolumeCapacityPriority` 默认优先选择可用存储容量**更低**的节点，而 `StorageCapacityScoring` 默认优先选择可用存储容量**更高**的节点。

---

## 总结

- **它补的是 Score 阶段**：以往基于存储容量的调度只能用 scheduler extender 实现，现在成了 in-tree 的 VolumeBinding 插件能力，少了一个需要自己运维的组件。
- **偏好方向是可配的，而且默认方向变了**：这是从 `VolumeCapacityPriority` 迁移时最容易出问题的地方——同一个集群，替换 gate 之后节点的填充顺序会反过来。
- **两种方向对应两种成本模型**：偏好「最空」是给 node-local PV 留出后续扩容空间；偏好「最满」是提高装箱率、让云上更容易缩容，两者不可能同时最优。
- **Alpha 阶段的实际门槛**：默认关闭要显式开 gate；`shape` 只有两个端点也必须写全，且 `utilization` 是 0–100 的**百分比**，不是小数。
- **它依赖 Storage Capacity 的准确性**：打分读的是 Storage Capacity 上报的容量信息，若 CSI driver 未上报或上报滞后，分数就会失真——这和「filter 只判断够不够」不同，错误会被放大成系统性的偏置。

一句话概括：v1.33 让调度器第一次能「有偏好地」挑选存储节点，代价是你必须明确自己想要哪种装箱策略。
