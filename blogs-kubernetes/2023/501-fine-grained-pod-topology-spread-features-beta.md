# Kubernetes 1.27：更细粒度的 Pod 拓扑分布策略进入 Beta

> 原文标题：Kubernetes 1.27: More fine-grained pod topology spread policies reached beta
> 原文链接：https://kubernetes.io/blog/2023/04/17/fine-grained-pod-topology-spread-features-beta/
> 发布日期：2023-04-17
> 原文作者：Alex Wang (Shopee), Kante Yin (DaoCloud), Kensei Nakada (Mercari)

---

## 核心要点

- 三个 KEP 同时推进并在 **Kubernetes v1.27 进入 Beta、默认启用**：`minDomains`（KEP-3022）、`nodeAffinityPolicy`/`nodeTaintsPolicy`（KEP-3094）、`matchLabelKeys`（KEP-3243）。
- `minDomains` 只配合 `whenUnsatisfiable: DoNotSchedule` 生效：设 `minDomains: 5` 而集群只有 3 个节点时，多出来的 Pod 会保持 Pending，从而让 cluster-autoscaler 去补节点。
- `nodeAffinityPolicy` 默认 `Honor`（不匹配 affinity 的节点不计入 skew），`nodeTaintsPolicy` 默认 `Ignore`（不看污点）；两者默认值相反是为了保持向后兼容。
- `matchLabelKeys` 解决滚动升级期间的分布失真：用 `pod-template-hash` 就能自动把统计范围收窄到同一修订版本，不必手工改 `pod.spec`。
- 这三个特性都是**在既有 API 上加可选字段**，不设显式 `featureGate` 开关就不会改变既有集群的调度行为。

## 导读

拓扑分布约束自 v1.19 GA 以来一直是「我要让 Pod 均匀铺开」的默认答案，但它表达的是一个相当粗的语义：给定 `maxSkew`、一个 `topologyKey`、一个 `labelSelector`，请把匹配的 Pod 尽量摊平。真实世界的需求很快越过了这三件套：能不能强制至少铺到 N 个域？计算偏差时该不该算上那些根本不可能跑的节点？滚动升级时又怎么避免把新旧 ReplicaSet 的 Pod 混在一起统计？这三个问题分别对应 v1.27 进入 Beta 的三个 KEP。它们的共同特点是**不新增 API 资源，只在 `topologySpreadConstraints` 里加字段**，因此理解它们的成本主要是理解「计算范围」这个概念——先决定哪些节点、哪些 Pod 算数，再谈偏不偏。

---

在 Kubernetes v1.19 中，[Pod 拓扑分布约束](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/) 进入了正式可用（GA）阶段。

随着时间推移，我们——SIG Scheduling——收到了来自用户的反馈，因此正在通过三个 KEP 积极改进 Topology Spread 特性。这些特性都已在 Kubernetes v1.27 进入 Beta 并默认启用。

本文介绍每个特性以及它们背后的使用场景。

## KEP-3022：Pod 拓扑分布中的最少域数量

Pod 拓扑分布有 `maxSkew` 参数，用于定义 Pod 可以分布得多不均匀。

但此前没有办法控制「应该铺到多少个域上」。有些用户希望强制把 Pod 分布到至少 N 个域，如果现有域不够，就让 cluster-autoscaler 去供给。

Kubernetes v1.24 以 alpha 特性的形式为 Pod 拓扑分布约束引入了 `minDomains` 参数。通过 `minDomains` 参数，你可以定义域的最小数量。

例如，假设有 3 个容量充足的节点，一个新创建的 ReplicaSet 的 Pod 模板中有如下 `topologySpreadConstraints`：

```
...
topologySpreadConstraints:
- maxSkew: 1
  minDomains: 5 # requires 5 Nodes at least (because each Node has a unique hostname).
  whenUnsatisfiable: DoNotSchedule # minDomains is valid only when DoNotSchedule is used.
  topologyKey: kubernetes.io/hostname
  labelSelector:
    matchLabels:
        foo: bar
```

在这种情况下，3 个 Pod 会被调度到那 3 个节点上，但该 ReplicaSet 的另外 2 个 Pod 将无法被调度，直到更多节点加入集群。

可以想象，cluster-autoscaler 会基于这些不可调度的 Pod 供给新节点，最终这些副本会分布在 5 个节点上。

> 💡 **译注**：为什么 `minDomains` 必须和 `DoNotSchedule` 一起用？因为这两个参数的语义是同一件事的两面：`minDomains` 表达的是「域不够就别放」，而 `whenUnsatisfiable: ScheduleAnyway` 的语义是「不满足也硬放」。如果允许组合，`minDomains` 就变成了一个既不会阻止调度、也不会触发扩容的空字段。真正起作用的机制是**制造 Pending Pod**：Pod 卡在那里，cluster-autoscaler 才有信号去加节点，这正是「用调度器驱动扩容」的标准套路。

## KEP-3094：计算 podTopologySpread 的 skew 时考虑污点/容忍

在此增强之前，当你部署一个配置了 `podTopologySpread` 的 Pod 时，kube-scheduler 在过滤和打分阶段会考虑满足该 Pod 的 `nodeAffinity` 和 `nodeSelector` 的节点，但不关心节点的污点是否被待调度的 Pod 容忍。这可能导致一个带有不可容忍污点的节点成为唯一的分布候选，结果就是：如果该 Pod 不容忍那个污点，它就会卡在 Pending。

为了让「计算分布偏差时该把哪些节点算进来」可以做出更细粒度的决定，Kubernetes 1.25 在 `topologySpreadConstraints` 中引入了两个新字段来定义节点纳入策略：`nodeAffinityPolicy` 和 `nodeTaintsPolicy`。

应用了这些策略的 manifest 如下所示：

```
apiVersion: v1
kind: Pod
metadata:
  name: example-pod
spec:
  # Configure a topology spread constraint
  topologySpreadConstraints:
    - maxSkew: <integer>
      # ...
      nodeAffinityPolicy: [Honor|Ignore]
      nodeTaintsPolicy: [Honor|Ignore]
  # other Pod fields go here
```

`nodeAffinityPolicy` 字段指示 Kubernetes 在进行 Pod 拓扑分布时如何处理 Pod 的 `nodeAffinity` 或 `nodeSelector`。如果设为 `Honor`，kube-scheduler 在计算分布偏差时会过滤掉不匹配 `nodeAffinity`/`nodeSelector` 的节点；如果设为 `Ignore`，所有节点都会被计入，无论它们是否匹配该 Pod 的 `nodeAffinity`/`nodeSelector`。

为了向后兼容，`nodeAffinityPolicy` 默认为 `Honor`。

`nodeTaintsPolicy` 字段定义 Kubernetes 在进行 Pod 拓扑分布时如何考虑节点污点。如果设为 `Honor`，只有「待调度 Pod 对其污点有容忍」的带污点节点才会被纳入分布偏差计算；如果设为 `Ignore`，kube-scheduler 在计算分布偏差时完全不会考虑节点污点，因此带有 Pod 不可容忍污点的节点也会被计入。

为了向后兼容，`nodeTaintsPolicy` 默认为 `Ignore`。

该特性在 v1.25 作为 alpha 引入。它默认是禁用的，所以如果你想在 v1.25 中使用该特性，必须显式启用 feature gate `NodeInclusionPolicyInPodTopologySpread`。在随后的 v1.26 发布中，相关特性晋级 Beta 并默认启用。

下图用一个四节点的例子说明这两个策略的作用：它们不改变 `maxSkew`，只改变参与计算的分母。

![节点纳入策略先过滤候选 domain，再统计每个 domain 里的匹配 Pod 数量。node-4 不匹配 Pod 的 nodeAffinity，因此 nodeAffinityPolicy: Honor 下它不参与 skew 计算——即使它上面有 Pod。](/images/posts/kubernetes/501-fine-grained-pod-topology-spread-features-beta/01-node-inclusion.svg)

## KEP-3243：滚动升级后仍然遵守 Pod 拓扑分布

Pod 拓扑分布使用 `labelSelector` 字段来识别参与分布计算的 Pod 集合。在使用 Deployment 配合拓扑分布时，常见做法是把 Deployment 的 `labelSelector` 直接用作拓扑分布约束里的 `labelSelector`。但这就意味着一个 Deployment 的所有 Pod 都属于分布计算的一部分，无论它们属于哪个修订版本。结果是：当新修订版本滚动上线时，分布会同时作用于旧 ReplicaSet 和新 ReplicaSet 的 Pod，因此等到新 ReplicaSet 完全铺开、旧 ReplicaSet 缩回之后，我们实际得到的分布可能不符合预期，因为旧 ReplicaSet 被删除的 Pod 会让剩余 Pod 的分布出现偏斜。为避免这个问题，过去用户需要在 Deployment 上添加一个修订版本标签，并在每次滚动升级时手工更新它（Pod 模板上的标签和 `topologySpreadConstraints` 里的 `labelSelector` 都要改）。

为了用更简单的 API 解决这个问题，Kubernetes v1.25 为 `topologySpreadConstraints` 引入了一个名为 `matchLabelKeys` 的新字段。`matchLabelKeys` 是一组 Pod 标签键，用于选取参与分布计算的 Pod。这些键被用来从正在调度的 Pod 的标签中查找值；这些键值对标签会与 `labelSelector` 做 AND 运算，从而选出为待调度 Pod 计算分布时所使用的现有 Pod 集合。

有了 `matchLabelKeys`，你就不必在不同修订版本之间更新 `pod.spec`。负责滚动发布的控制器或 operator 只需为不同修订版本给同一个标签键设置不同的值，调度器会根据 `matchLabelKeys` 自动获取这些值。例如，如果你在配置 Deployment，可以使用以 [pod-template-hash](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#pod-template-hash-label) 为键的标签——它由 Deployment 控制器自动添加——来区分同一个 Deployment 中的不同修订版本。

```
topologySpreadConstraints:
    - maxSkew: 1
      topologyKey: kubernetes.io/hostname
      whenUnsatisfiable: DoNotSchedule
      labelSelector:
        matchLabels:
          app: foo
      matchLabelKeys:
        - pod-template-hash
```

下图对比了滚动升级期间加与不加 `matchLabelKeys` 的差别：上半部分（无该字段）把新旧 ReplicaSet 的 Pod 一起统计，旧 Pod 被删掉之后才会暴露失衡；下半部分（有该字段）从一开始就只统计同一 `pod-template-hash` 的 Pod。

![matchLabelKeys 的作用是收窄候选集合。虚线框是旧修订版本残留的 Pod：它们仍在使用同一个 labelSelector，但不再参与新修订版本的 skew 计算，因此旧 Pod 消失时不会让新的分布突然失衡。](/images/posts/kubernetes/501-fine-grained-pod-topology-spread-features-beta/02-match-label-keys.svg)

## 参与进来

这些特性由 Kubernetes [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 管理。

欢迎加入我们并分享你的反馈，我们期待你的声音！

## 如何了解更多

- Kubernetes 文档中的 [Pod 拓扑分布约束](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)
- [KEP-3022：Pod 拓扑分布中的最少域数量](https://github.com/kubernetes/enhancements/tree/master/keps/sig-scheduling/3022-min-domains-in-pod-topology-spread)
- [KEP-3094：计算 PodTopologySpread 的 skew 时考虑污点/容忍](https://github.com/kubernetes/enhancements/tree/master/keps/sig-scheduling/3094-pod-topology-spread-considering-taints)
- [KEP-3243：滚动升级后仍然遵守 PodTopologySpread](https://github.com/kubernetes/enhancements/tree/master/keps/sig-scheduling/3243-respect-pod-topology-spread-after-rolling-upgrades)

---

## 总结

- **三个特性解决的是同一个问题的三个面**：`maxSkew` 只管「摊得平不平」，而「至少铺到几个域」「哪些节点算数」「哪些 Pod 算数」此前都无处表达。
- **`minDomains` 是给自动扩缩容用的信号**：它靠制造 Pending Pod 让 cluster-autoscaler 感知需求，因此必须搭 `DoNotSchedule`，且域数量类指标要和节点池上限一起规划，否则会长期 Pending。
- **两个默认值方向相反是刻意的**：`nodeAffinityPolicy` 默认 `Honor`（更符合直觉），`nodeTaintsPolicy` 默认 `Ignore`（保持 v1.25 之前的行为）；要「只按能跑的节点算偏差」，需要显式把 `nodeTaintsPolicy` 设为 `Honor`。
- **`matchLabelKeys` 是滚动升级场景的默认答案**：Deployment 场景下直接写 `pod-template-hash` 即可，不要再手工维护修订标签。
- **升级到 v1.27 无需改任何 manifest**：三者都是可选字段，默认值保持旧行为；但如果你之前在 v1.25/v1.26 上手写过 `NodeInclusionPolicyInPodTopologySpread` gate，可以去掉它了。

一句话概括：v1.27 让拓扑分布从「一个 maxSkew」变成一组可精确控制计算范围的字段，而计算范围正是分布策略真正难的地方。
