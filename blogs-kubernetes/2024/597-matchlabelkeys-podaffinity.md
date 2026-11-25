# Kubernetes 1.31：PodAffinity 的 MatchLabelKeys 进入 Beta

> 原文标题：Kubernetes 1.31: MatchLabelKeys in PodAffinity graduates to beta
> 原文链接：https://kubernetes.io/blog/2024/08/16/matchlabelkeys-podaffinity/
> 发布日期：2024-08-16
> 原文作者：Kensei Nakada (Tetrate)

---

## 核心要点

- `matchLabelKeys` / `mismatchLabelKeys` 在 **Kubernetes 1.29** 引入，**1.31 进入 Beta**，特性门控 `MatchLabelKeysInPodAffinity` 默认开启。
- 解决的问题是**滚动更新期间新旧版本 Pod 被混在一起调度**：调度器只看 `labelSelector`，分不清版本。
- `matchLabelKeys` 从**待调度 Pod 自身**的标签里取值，拼进 `labelSelector` 的等值条件；配 `pod-template-hash` 即可让亲和性只在同一 ReplicaSet 内生效。
- `mismatchLabelKeys` 则反向拼接成 `key NotIn (value)`，用来做**租户级独占**：`matchLabelKeys` 负责聚合，`mismatchLabelKeys` 负责排斥。
- 两个字段都只是往里**追加**条件，不会覆盖原有 `labelSelector`；它们只影响调度决策，不改写 Pod 上的标签。
- 典型收益：滚动更新时新 Pod 不会被旧 Pod 的亲和性拖进即将销毁的拓扑域。

## 导读

Pod 亲和性和反亲和性一直有个盲区：`labelSelector` 是静态的，而滚动更新期间集群里同时存在多个版本的 Pod，调度器无从区分。这篇短文介绍了 1.29 引入、1.31 转 Beta 的 `matchLabelKeys` 与 `mismatchLabelKeys`——把「待调度 Pod 自己的标签值」注入选择器，从而把亲和性的作用域收窄到同一版本或同一租户。文章用两个 YAML 片段展示了声明被翻译成 Pod 上实际规则的过程，读完后你能直接判断该给现有 Deployment 的 affinity 加哪一行。

---

Kubernetes 1.29 在 `podAffinity` 与 `podAntiAffinity` 中引入了新字段 `matchLabelKeys` 与 `mismatchLabelKeys`。

在 Kubernetes 1.31 中，该特性进入 Beta，对应的特性门控（`MatchLabelKeysInPodAffinity`）默认开启。

## `matchLabelKeys` —— 为多版本并存的滚动更新改善调度

在一个工作负载（例如 Deployment）做滚动更新期间，集群中可能同时存在多个版本的 Pod。然而，调度器无法依据 `podAffinity` 或 `podAntiAffinity` 中指定的 `labelSelector` 区分新旧版本。结果就是，它会无视版本地把 Pod 聚合在一起或分散开。

这可能导致次优的调度结果，例如：

- 新版本 Pod 与旧版本 Pod 被聚在一起（`podAffinity`），而这些旧 Pod 在滚动更新结束后终将被移除。
- 旧版本 Pod 被分散到所有可用拓扑域，导致新版本 Pod 因 `podAntiAffinity` 而找不到节点。

`matchLabelKeys` 是一组 Pod 标签键，用于解决这个问题。调度器会从待调度 Pod 的标签中查出这些键对应的值，并把它们与 `labelSelector` 合并，从而让 podAffinity 只匹配标签中具有相同键值对的 Pod。

通过在 `matchLabelKeys` 中使用标签 [pod-template-hash](/docs/concepts/workloads/controllers/deployment/#pod-template-hash-label)，你可以确保只有同一版本的 Pod 会参与 `podAffinity` 或 `podAntiAffinity` 的评估。

> 💡 **译注**：为什么这里要强调「从待调度 Pod 自己的标签取值」？因为调度器在创建 Pod 之前并不认识这个 Pod 的版本，`pod-template-hash` 是 Deployment 控制器在生成 Pod 那一刻才算出来的。把取值延迟到调度时，等于让调度器用 Pod 自己携带的版本标识去对齐同类——这也是为什么该字段不能单独使用，它必须依附于 `labelSelector` 提供的静态范围。

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: application-server
...
  affinity:
    podAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
      - labelSelector:
          matchExpressions:
          - key: app
            operator: In
            values:
            - database
        topologyKey: topology.kubernetes.io/zone
        matchLabelKeys:
        - pod-template-hash
```

上面这段 `matchLabelKeys` 在 Pod 上会被翻译成类似这样：

```
kind: Pod
metadata:
  name: application-server
  labels:
    pod-template-hash: xyz
...
  affinity:
    podAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
      - labelSelector:
          matchExpressions:
          - key: app
            operator: In
            values:
            - database
          - key: pod-template-hash # Added from matchLabelKeys; Only Pods from the same replicaset will match this affinity.
            operator: In
            values:
            - xyz
        topologyKey: topology.kubernetes.io/zone
        matchLabelKeys:
        - pod-template-hash
```

下图对比加与不加 `matchLabelKeys` 时的调度差异：

{{< figure src="/images/posts/kubernetes/597-matchlabelkeys-podaffinity/01-matchlabelkeys.svg"
    caption="不加 matchLabelKeys 时，labelSelector 只认 app=database，新旧版本 Pod 会按同一套亲和规则互相吸引或排斥；加上 pod-template-hash 后，等值条件被动态补进选择器，亲和性只在同一 ReplicaSet 内生效。" >}}

## `mismatchLabelKeys` —— 服务隔离

`mismatchLabelKeys` 与 `matchLabelKeys` 类似，也是一组 Pod 标签键：它从待调度 Pod 的标签里查出这些键的值，并以 `key notin (value)` 的形式并入 `labelSelector`，从而让 `podAffinity` **不**匹配标签中具有相同键值对的 Pod。

假设每个租户的所有 Pod 都通过某个控制器或 Helm 之类的清单管理工具打上了 `tenant` 标签。

尽管在编写每个工作负载的清单时 `tenant` 标签的取值是未知的，集群管理员仍希望实现严格的「一个租户独占一个域」的 1:1 放置，以完成租户隔离。

`mismatchLabelKeys` 正适合这个用例：通过 mutating webhook 全局应用下面这段亲和性配置，集群管理员就能确保同一租户的 Pod 只会独占落在同一个域上，也就是说其他租户的 Pod 不会落到同一个域。

```
affinity:
  podAffinity:      # ensures the pods of this tenant land on the same node pool
    requiredDuringSchedulingIgnoredDuringExecution:
    - matchLabelKeys:
        - tenant
      topologyKey: node-pool
  podAntiAffinity:  # ensures only Pods from this tenant lands on the same node pool
    requiredDuringSchedulingIgnoredDuringExecution:
    - mismatchLabelKeys:
        - tenant
      labelSelector:
        matchExpressions:
        - key: tenant
          operator: Exists
      topologyKey: node-pool
```

上面这段 `matchLabelKeys` 与 `mismatchLabelKeys` 会被翻译成类似这样：

```
kind: Pod
metadata:
  name: application-server
  labels:
    tenant: service-a
spec: 
  affinity:
    podAffinity:      # ensures the pods of this tenant land on the same node pool
      requiredDuringSchedulingIgnoredDuringExecution:
      - matchLabelKeys:
          - tenant
        topologyKey: node-pool
        labelSelector:
          matchExpressions:
          - key: tenant
            operator: In
            values:
            - service-a 
    podAntiAffinity:  # ensures only Pods from this tenant lands on the same node pool
      requiredDuringSchedulingIgnoredDuringExecution:
      - mismatchLabelKeys:
          - tenant
        labelSelector:
          matchExpressions:
          - key: tenant
            operator: Exists
          - key: tenant
            operator: NotIn
            values:
            - service-a
        topologyKey: node-pool
```

下图示意这套组合在租户之间形成的作用力方向：

{{< figure src="/images/posts/kubernetes/597-matchlabelkeys-podaffinity/02-mismatch-tenant.svg"
    caption="podAffinity 用 matchLabelKeys 把同一 tenant 的 Pod 聚到同一个 node-pool，podAntiAffinity 用 mismatchLabelKeys 把其他 tenant 排除在外，两者配合才构成「独占」，只写一半会失去隔离效果。" >}}

## 参与进来

这些特性由 Kubernetes [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 负责维护。

欢迎加入我们并分享反馈，我们期待听到你的声音！

## 如何进一步了解？

- [podAffinity 官方文档](/docs/concepts/scheduling-eviction/assign-pod-node/#inter-pod-affinity-and-anti-affinity)
- [KEP-3633: Introduce matchLabelKeys and mismatchLabelKeys to podAffinity and podAntiAffinity](https://github.com/kubernetes/enhancements/blob/master/keps/sig-scheduling/3633-matchlabelkeys-to-podaffinity/README.md#story-2)

---

## 总结

- **本质**：`matchLabelKeys` 不改变亲和性的计算方式，它改变的是**选择器的构造时机**——从「清单编写时」推迟到「Pod 调度时」，于是动态产生的版本/租户标识才可能参与匹配。
- **`matchLabelKeys` vs `mismatchLabelKeys`**：前者翻成 `In`，做聚合；后者翻成 `NotIn`，做排斥。租户隔离这类需求要两者搭配，缺一半就只是单向吸引力。
- **`pod-template-hash` 是最高频用法**：它由 Deployment 控制器自动打上，随 ReplicaSet 变化，正好代表「版本」，无需自己发明标签。
- **易踩的坑**：`matchLabelKeys` / `mismatchLabelKeys` 必须与 `labelSelector` 同时出现；字段只影响调度决策，不会把键值写回 Pod 标签，排查时看 Pod 上的实际亲和性而不是只看 Deployment 清单。
- **适用边界**：它解决的是「同一次滚动更新内的版本互扰」，不解决跨工作负载的容量规划；真正的拓扑分布约束仍应交给 topologySpreadConstraints。
