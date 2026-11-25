# Kubernetes 1.24：StatefulSet 支持设定最大不可用副本数

> 原文标题：Kubernetes 1.24: Maximum Unavailable Replicas for StatefulSet
> 原文链接：https://kubernetes.io/blog/2022/05/27/maxunavailable-for-statefulset/
> 发布日期：2022-05-27
> 原文作者：Mayank Kumar (Salesforce)

---

## 核心要点

- Kubernetes 1.24 引入 alpha 特性：StatefulSet 的 `updateStrategy.rollingUpdate` 新增 `maxUnavailable` 字段，需开启 `MaxUnavailableStatefulSet` 特性门控。
- 不填写时默认为 `1`，行为与旧版本完全一致；设为 `2` 后，5 副本的滚动更新从 5 批压缩到 3 批。
- `maxUnavailable` 只影响「同时终止几个 Pod」，且只在 `podManagementPolicy: OrderedReady` 下按批保序：上一批全部 Ready 才开始下一批。
- 批内**不保证顺序**：序号 3 的 Pod 可能比序号 4 先 Running/Ready，应用需自行容忍这种交叉就绪。
- 取值可以是绝对值（如 `2`）或期望副本数的百分比（如 `10%`），百分比按向上取整换算成整数。
- 若改用 `podManagementPolicy: Parallel`，行为会叠加「bursting」：同一批 Pod 同时终止，也同时进入 `ContainerCreating`。

## 导读

StatefulSet 从 1.5 引入、1.9 稳定之后，一直守着「一次只更新一个 Pod」的严格顺序——这对有状态应用很安全，但对「冷启动要几分钟的缓存集群」「一写多读、读副本可以同时下线」这类场景就太慢了。1.24 用 alpha 特性 `maxUnavailable` 给滚动更新开了个口子：只要你愿意，一次可以同时动多个 Pod，而批与批之间的顺序保证仍然保留。这篇文章解释了为什么需要这个字段、怎么用一份 5 副本的 manifest 试出来，以及那个容易踩的坑——同一批内 Pod 的就绪顺序是不保证的。

---

Kubernetes 的 [StatefulSet](/docs/concepts/workloads/controllers/statefulset/) 自 1.5 引入、1.9 转为稳定以来，被广泛用于运行有状态应用。它提供稳定的 Pod 身份、每个 Pod 独立的持久存储，以及有序的优雅部署、扩缩容和滚动更新。你可以把 StatefulSet 理解为运行复杂有状态应用的一块原子积木。随着 Kubernetes 使用范围扩大，需要 StatefulSet 的场景也越来越多。其中很多场景——特别是使用 `OrderedReady` Pod 管理策略时——需要比当前「一次一个 Pod」更快的滚动更新。

下面是一些例子：

- 我用 StatefulSet 编排一个多实例、缓存体积很大的缓存类应用。缓存是冷启动的，容器真正可用之前需要相当长的预热时间，另外还有不少初始化任务。对这种 StatefulSet 做 RollingUpdate，要等很久应用才能全部更新完。如果 StatefulSet 支持一次更新多个 Pod，更新会快得多。
- 我的有状态应用由 leader 与 follower、或者一个 writer 与多个 reader 组成。我有多个 reader/follower，应用允许同时有多个 Pod 下线。我希望一次更新多个 Pod，让新版本尽快铺开，尤其是实例数很多的时候。注意：我的应用仍然需要每个 Pod 有唯一身份。

为了支持这类场景，Kubernetes 1.24 提供了一个新的 alpha 特性。使用之前必须先开启 `MaxUnavailableStatefulSet` 特性门控。开启之后，你可以在 StatefulSet 的 `spec` 里指定一个新字段 `maxUnavailable`。例如：

```
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: web
  namespace: default
spec:
  podManagementPolicy: OrderedReady  # you must set OrderedReady
  replicas: 5
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      containers:
      # image changed since publication (previously used registry "k8s.gcr.io")
      - image: registry.k8s.io/nginx-slim:0.8
        imagePullPolicy: IfNotPresent
        name: nginx
  updateStrategy:
    rollingUpdate:
      maxUnavailable: 2 # this is the new alpha field, whose default value is 1
      partition: 0
    type: RollingUpdate
```

如果你开启了该特性但没有为某个 StatefulSet 指定 `maxUnavailable`，Kubernetes 会套用默认值 `maxUnavailable: 1`，这与不开启该特性时的行为一致。

下面我用这份示例 manifest 走一遍场景，演示该特性怎么工作。我会部署一个 5 副本的 StatefulSet，`maxUnavailable` 设为 2，`partition` 设为 0。

把镜像改成 `registry.k8s.io/nginx-slim:0.9` 就能触发滚动更新。更新启动后，因为 `maxUnavailable` 当前是 2，你能看到 Pod 两个两个地更新。下面的输出只是截取了一段时间窗口，并不完整。`maxUnavailable` 可以是绝对值（例如 `2`），也可以是期望 Pod 数的百分比（例如 `10%`）；百分比会向上取整到最接近的整数，换算成绝对数量。

```
kubectl get pods --watch
```

```
NAME    READY   STATUS    RESTARTS   AGE
web-0   1/1     Running   0          85s
web-1   1/1     Running   0          2m6s
web-2   1/1     Running   0          106s
web-3   1/1     Running   0          2m47s
web-4   1/1     Running   0          2m27s
web-4   1/1     Terminating   0          5m43s ----> start terminating 4
web-3   1/1     Terminating   0          6m3s  ----> start terminating 3
web-3   0/1     Terminating   0          6m7s
web-3   0/1     Pending       0          0s
web-3   0/1     Pending       0          0s
web-4   0/1     Terminating   0          5m48s
web-4   0/1     Terminating   0          5m48s
web-3   0/1     ContainerCreating   0          2s
web-3   1/1     Running             0          2s
web-4   0/1     Pending             0          0s
web-4   0/1     Pending             0          0s
web-4   0/1     ContainerCreating   0          0s
web-4   1/1     Running             0          1s
web-2   1/1     Terminating         0          5m46s ----> start terminating 2 (only after both 4 and 3 are running)
web-1   1/1     Terminating         0          6m6s  ----> start terminating 1
web-2   0/1     Terminating         0          5m47s
web-1   0/1     Terminating         0          6m7s
web-1   0/1     Pending             0          0s
web-1   0/1     Pending             0          0s
web-1   0/1     ContainerCreating   0          1s
web-1   1/1     Running             0          2s
web-2   0/1     Pending             0          0s
web-2   0/1     Pending             0          0s
web-2   0/1     ContainerCreating   0          0s
web-2   1/1     Running             0          1s
web-0   1/1     Terminating         0          6m6s ----> start terminating 0 (only after 2 and 1 are running)
web-0   0/1     Terminating         0          6m7s
web-0   0/1     Pending             0          0s
web-0   0/1     Pending             0          0s
web-0   0/1     ContainerCreating   0          0s
web-0   1/1     Running             0          1s
```

注意，滚动更新一开始，序号最大的两个 Pod（4 和 3）就同时进入终止流程。序号 4 和 3 的 Pod 按各自节奏变为 Ready。两个 Pod 都就绪之后，序号 2 和 1 的 Pod 同时开始终止。等 2 和 1 都运行且就绪，序号 0 的 Pod 才开始终止。

下图把这三批的顺序画了出来：

{{< figure src="/images/posts/kubernetes/439-maxunavailable-for-statefulset/01-batches.svg"
    caption="maxUnavailable=2 时 5 副本的滚动更新被切成 3 批：批次之间必须等上一批全部 Ready，批次内部的就绪顺序不保证。" >}}

在 Kubernetes 中，StatefulSet 更新 Pod 时遵循严格的顺序。在这个例子里，更新从副本 4 开始，然后副本 3、副本 2，依此类推，一次一个 Pod。一次只更新一个时，不可能出现 3 比 4 先运行且就绪的情况。而当 `maxUnavailable` 大于 1 时（示例里我设为 2），副本 3 完全可能比副本 4 先就绪——这是允许的。如果你作为开发者把 `maxUnavailable` 设成大于 1，就应该知道这种结果会出现，并确保你的应用能处理由此产生的顺序问题。`maxUnavailable` 大于 1 时，顺序保证只在**批与批之间**成立：第 2 批（副本 2 和 1）的 Pod 必须等第 0 批（副本 4 和 3）的 Pod 就绪后，才能开始更新。

> 💡 **译注**：这里容易误读成「StatefulSet 的顺序保证被削弱了」，其实被放宽的只是**批内**的完成顺序，批与批之间的屏障依然严格。为什么可以放宽？因为 StatefulSet 的顺序本来就是为「后面的 Pod 依赖前面的 Pod」这一假设服务的，而这个假设通常只跨越相邻序号、且只体现在启动引导阶段。把一批视为一个整体后，只要整批都起来了，下一批的启动前提就仍然成立。反过来说，如果你的应用要求「序号 3 必须等序号 4 完全就绪后才允许启动」，那 `maxUnavailable > 1` 就不适合你——这种情况下应当保持默认值 1。

虽然 Kubernetes 把这些称为*副本*（replicas），但有状态应用可能有自己的视角，StatefulSet 里每个 Pod 持有的数据可能与其他 Pod 完全不同。这里的关键点是：StatefulSet 的更新是按批进行的，而现在（作为 alpha 特性）批大小可以大于 1。

还要注意，上述行为是在 `podManagementPolicy: OrderedReady` 下的表现。如果 StatefulSet 定义为 `podManagementPolicy: Parallel`，那么不仅会有 `maxUnavailable` 个副本同时被终止，还会有 `maxUnavailable` 个副本同时进入 `ContainerCreating` 阶段。这被称为 bursting（突发式）。

两种策略的差异如下图所示：

{{< figure src="/images/posts/kubernetes/439-maxunavailable-for-statefulset/02-policies.svg"
    caption="同样的 maxUnavailable=2，OrderedReady 只并行终止、新 Pod 仍逐个创建；Parallel 则在终止与创建两侧都并发（bursting）。" >}}

所以，你现在可能有一堆疑问：

- 设成 `podManagementPolicy: Parallel` 时行为如何？
- `partition` 设成 `0` 以外的值时行为如何？

这些最好自己动手试一遍看看。这是一个 alpha 特性，Kubernetes 贡献者正在收集关于它的反馈。它有没有帮你实现你的有状态场景？你是否发现了 bug，或者觉得当前实现的行为不够直观、可能破坏应用、或者让用户措手不及？请[提交 issue](https://github.com/kubernetes/kubernetes/issues) 告诉我们。

## 延伸阅读与后续步骤

- [Maximum unavailable Pods](/docs/concepts/workloads/controllers/statefulset/#maximum-unavailable-pods)
- [MaxUnavailable for StatefulSet 的 KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/961-maxunavailable-for-statefulset)
- [实现（PR）](https://github.com/kubernetes/kubernetes/pull/82162/files)
- [Enhancement Tracking Issue](https://github.com/kubernetes/enhancements/issues/961)

---

## 总结

- **一句话**：`maxUnavailable` 把 StatefulSet 的滚动更新从「一次一个」变成「一批一批」，顺序保证从 Pod 级退到批级。
- **默认安全**：不写这个字段就是 `1`，等同于旧行为；开启特性门控但漏写字段也不会让更新突然变激进。
- **适用边界**：读副本可同时下线、冷启动慢、实例数多的场景收益最大；要求严格串行启动的场景应保持默认值。
- **最大的坑**：批内不保序，序号小的 Pod 可能先就绪；依赖相邻序号严格握手的应用需要自行加保护逻辑。
- **百分比取值**：向上取整，所以 5 副本设 `10%` 仍然只得到 1，想真正并发必须给到能凑出 ≥2 的比例或直接写绝对值。
- **与 Parallel 的叠加**：`Parallel` 策略下并发会同时作用在终止与创建两侧（bursting），别把两个开关的效果混为一谈。
