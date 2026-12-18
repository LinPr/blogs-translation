# Kubernetes v1.36：控制器的陈旧状态缓解与可观测性

> 原文标题：Kubernetes v1.36: Staleness Mitigation and Observability for Controllers
> 原文链接：https://kubernetes.io/blog/2026/04/28/kubernetes-v1-36-staleness-mitigation-for-controllers/
> 发布日期：2026-04-28
> 原文作者：Michael Aspinwall（Google）

---

## 核心要点

- v1.36 在 client-go 中引入 **atomic FIFO 处理**（特性门控 `AtomicFIFO`），让 informer 首次 `list` 拿到的一批对象原子入队，队列不再因事件乱序而处于中间状态。
- 新增 `Store.LastStoreSyncResourceVersion()`，控制器可以读出本地缓存见过的最新 resource version，这是整套「陈旧检测」的基础。
- kube-controller-manager 里 **DaemonSet、StatefulSet、ReplicaSet、Job 四个控制器默认启用**该保护：缓存 RV 落后于自己写出的 RV 时，本轮不调谐。
- 关掉单个控制器的开关是对应的 `StaleControllerConsistency<API type>` 特性门控，例如 `StaleControllerConsistencyDaemonSet=false`。
- 新增 alpha 指标 `stale_sync_skips_total`（按控制器分），client-go 侧新增 `store_resource_version`（带 Group/Version/Resource 标签），用来直接和 API server 的 RV 对比。
- controller-runtime 的对应改动仍在推进，落地后所有基于它的控制器都能免费获得「读己之写」语义。

## 导读

控制器的本地缓存一旦落后于 API server，控制器就会基于旧世界做决策：该扩的没扩、该等的没等，甚至做出错误动作。这类问题通常不报错、不告警，只是在某个生产事故里才被发现。Kubernetes v1.36 针对这点做了两件事：一是让 client-go 的 informer 缓存能回答「我看到的最新 resource version 是多少」，二是在 kube-controller-manager 中让四个高争用的 Pod 控制器在动手前先确认缓存已经追上自己写出的版本。这篇文章解释了何为 staleness、新 API 的语义，以及新增的观测指标。对编写自定义控制器的团队来说，文中的 `ConsistencyStore` 三个方法值得直接对照实现。

---

控制器的陈旧状态（staleness）是一个影响众多控制器的问题，并且可能以很微妙的方式改变控制器行为。通常要到为时已晚——生产环境里的控制器因为作者某个隐含假设而已经做出错误动作——人们才发现陈旧状态是个问题。陈旧状态导致的问题包括：控制器做出错误动作、该动手时不动手、动手太慢。我很高兴地宣布，Kubernetes v1.36 加入了新特性，既能缓解控制器的陈旧状态，也能让控制器行为更可观测。

## 什么是陈旧状态？

控制器的陈旧状态来自控制器缓存里一份过期的世界视图。为了提供快速的用户体验，控制器通常会在本地维护一份集群状态缓存。这份缓存通过 watch Kubernetes API server 上控制器关心的对象变化来填充。需要采取行动时，控制器会先查缓存，看自己是否掌握最新信息；如果没有，它再通过 watch 相关对象的变化来更新缓存。这个过程被称为 *reconciliation*（调谐）。

然而某些情况下控制器的缓存可能已经过期。例如控制器重启后，需要重新 watch 相关对象来重建缓存，这段时间里缓存是旧的，控制器无法采取行动。又比如 API server 宕机，缓存不再更新，控制器也无法采取行动。这些只是缓存可能过期的几个例子。

## 1.36 中的改进

Kubernetes v1.36 的改进同时落在 client-go 和 kube-controller-manager 中那些高争用控制器的实现上，后者直接使用了前者提供的能力。

### client-go 的改进

在 client-go 中，项目新增了 **atomic FIFO 处理**（特性门控名 `AtomicFIFO`），它构建在既有 FIFO 队列实现之上。新做法允许队列以原子方式处理成批到达的操作，例如 informer 用来填充缓存的一次 *list* 操作返回的初始对象集合。这样即使事件乱序到达，队列也始终处于一致状态。在此之前，事件按到达顺序入队，可能导致缓存处于与集群真实状态不符的不一致状态。

有了这项改动，即使事件乱序，也能保证队列始终一致。要利用这一点，使用 client-go 的客户端现在可以窥探缓存，确定控制器缓存见过的最新 resource version。这通过新增的、实现于 `Store` 接口上的 `LastStoreSyncResourceVersion()` 函数完成，见[这里](https://pkg.go.dev/k8s.io/client-go@v0.36.0/tools/cache#Store)。该函数正是 kube-controller-manager 中陈旧状态缓解特性的基础。

### kube-controller-manager 的改进

在 kube-controller-manager 中，v1.36 让 4 个不同的控制器用上了这项新能力。它们是：

1. DaemonSet 控制器
2. StatefulSet 控制器
3. ReplicaSet 控制器
4. Job 控制器

这些控制器都作用于 Pod，而 Pod 在多数集群里争用最激烈。对这些控制器而言改动默认开启，可以通过把 `StaleControllerConsistency<API type>` 特性门控设为 `false` 来对指定控制器关闭。例如要关闭 DaemonSet 控制器的该特性，就把特性门控 `StaleControllerConsistencyDaemonSet` 设为 `false`。

相关特性门控开启后，控制器在动手前会先检查缓存的[最新 resource version](https://kubernetes.io/docs/reference/using-api/api-concepts/#resource-versions)。如果缓存的最新 resource version 低于控制器为该对象写入 API server 的版本，控制器就不动手。原因是它的缓存已经过期，不掌握集群状态的最新信息。

> 💡 **译注**：这里的关键是「读己之写」（read your own writes）——控制器刚把期望状态写进 API server，紧接着从缓存读回来的却可能是写入之前的旧版本。Kubernetes 用 resource version 而不是时间戳来比较，是因为 RV 由 etcd 单调递增分配，天然反映写入先后，不受节点间时钟偏差影响。判断「缓存是否可靠」因此变成一个简单的整数比较，而不是猜「大概同步好了吧」。

下图是一次「写入 → 判定」的时序：

![控制器写入对象后记下返回的 resource version，informer 缓存随后才通过 watch 追上来；追平之前 EnsureReady 返回 false，本轮调谐被跳过。](/images/posts/kubernetes/723-kubernetes-v1-36-staleness-mitigation-for-controllers/01-rv-check.svg)

### 供 informer 作者使用

使用 client-go 的 informer 作者也可以立即用上这些改进。用法示例见 [ReplicaSet informer 的这个 PR](https://github.com/kubernetes/kubernetes/pull/137212)：该 PR 演示了如何在动手前检查 informer 缓存是否陈旧。client-go 提供了 `ConsistencyStore` 数据结构，它查询 store 并把缓存的最新 resource version 与对象的已写出 resource version 作比较。

ReplicaSet 控制器同时跟踪 ReplicaSet 自身的 resource version 以及它管理的 Pod 的 resource version。对某个具体的 ReplicaSet，它会跟踪自己所拥有 Pod 的最新写入 resource version，以及对该 ReplicaSet 自身的所有写入。如果缓存的最新 resource version 低于控制器为待调谐对象写入 API server 的版本，控制器就不动手。原因是缓存过期，不掌握最新信息。

informer 作者可以用 `ConsistencyStore` 跟踪自己关心的对象的最新 resource version。它提供 3 个主要函数：

```
type ConsistencyStore interface {
	// WroteAt records that the given object was written at the given resource version.
	WroteAt(owningObj runtime.Object, uid types.UID, groupResource schema.GroupResource, resourceVersion string)

	// EnsureReady returns true if the cache is up to date for the given object.
	// It is used prior to reconciliation to decide whether to reconcile or not.
	EnsureReady(namespacedName types.NamespacedName) bool

	// Clear removes the given object from the consistency store.
	// It is used when an object is deleted.
	Clear(namespacedName types.NamespacedName, uid types.UID)
}
```

1. `WroteAt`：控制器向 API server 写入对象时调用，用来记录自己写入的最新 resource version。`owningObj` 是控制器正在调谐的对象，`uid` 是该对象的 UID。resource version 和 GroupResource 则是被写入 API server 的对象的版本与 GroupResource。对象本身不会被显式跟踪，因为控制器只关心追上已写对象的最新 resource version。
2. `EnsureReady`：控制器调用它来确认对象的缓存已经是最新的，在调谐之前决定是否调谐。缓存对应该对象已最新则返回 true，否则返回 false。它会用 `WroteAt` 提供的信息判断缓存是否最新。
3. `Clear`：对象被删除时由控制器调用，把该对象从 consistency store 移除。主要用于对象删除后的清理，避免 consistency store 无限增长。

UID 用于区分同名但不同的对象，例如对象被删除后又重建。`EnsureReady` 不需要它，因为 consistency store 只关心追上对象的最新 resource version，而不关心是哪个具体对象。它主要用来保证：对象以新 UID 重建时，控制器不会误删它的条目。

有了这 3 个函数，informer 作者就能在自己的控制器里实现陈旧状态缓解。

## 可观测性

除了陈旧状态缓解，Kubernetes 项目在 1.36 中也为 kube-controller-manager 加入了相关埋点。这些指标同样默认开启，并由同一组特性门控控制。

### 指标

v1.36 为 kube-controller-manager 增加了以下 [alpha 指标](https://kubernetes.io/docs/reference/instrumentation/metrics/#list-of-alpha-kubernetes-metrics)：

`stale_sync_skips_total`：控制器因缓存陈旧而跳过同步的次数。该指标为每个使用陈旧状态缓解特性的控制器暴露，subsystem 即该控制器名。

该指标由 kube-controller-manager 的 metrics endpoint 暴露，可用于监控控制器健康状况。

除了这个指标，client-go 也会发射指标，按 informer 的 subsystem 暴露每个 shared informer 的最新 resource version。这样你能看到每个 informer 的最新 resource version，据此判断控制器缓存是否陈旧——尤其适合与 API server 的 resource version 对比。

该指标名为 `store_resource_version`，标签为 Group、Version、Resource。

## 下一步

Kubernetes SIG API Machinery 很期待继续推进这项特性，并希望未来把它带到更多控制器。我们也希望听到你对这项特性的反馈，欢迎在下方评论留言，或在 Kubernetes GitHub 仓库上开一个 [issue](https://github.com/kubernetes/kubernetes/issues)。

我们还在与 [controller-runtime](https://github.com/kubernetes-sigs/controller-runtime/pull/3473) 合作，把这套语义开放给所有用 controller-runtime 构建的控制器。届时任何基于 controller-runtime 的控制器都能获得「读己之写」的好处，而不必自己实现这套逻辑。

---

## 总结

- **陈旧状态的本质是缓存落后**，不是 API server 出错。控制器读本地缓存做决策，缓存没追上自己刚写出的版本时，任何动作都可能基于错误的世界视图。
- **判定方式是整数比较**：`LastStoreSyncResourceVersion()` 给出缓存见过的 RV，`ConsistencyStore.WroteAt` 记住自己写出的 RV，前者不落后才允许调谐。用 RV 而非时间，避开了时钟偏差。
- **`AtomicFIFO` 修的是入口一致性**：informer 首次 `list` 的一批对象原子入队，避免队列在批量装载中途被并发消费而露出不一致的中间态。
- **默认开启、按控制器可关**：四个 Pod 控制器（DaemonSet / StatefulSet / ReplicaSet / Job）无需配置即生效，需要回退时逐个设置 `StaleControllerConsistency<API type>=false`。
- **要说清「跳过」的含义**：控制器只是放弃这一轮动手，等缓存追上来再干活，并不会因此永久丢事件；但 `stale_sync_skips_total` 持续增长说明缓存长期落后于自己的写入，值得排查。
- 一句话：v1.36 把「缓存是否可信」从控制器的隐含假设，变成了可查询、可度量的显式条件。
