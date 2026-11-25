# Kubernetes 1.26：Pod 调度就绪

> 原文标题：Kubernetes 1.26: Pod Scheduling Readiness
> 原文链接：https://kubernetes.io/blog/2022/12/26/pod-scheduling-readiness-alpha/
> 发布日期：2022-12-26
> 原文作者：Wei Huang (Apple), Abdullah Gharaibeh (Google)

---

## 核心要点

- Kubernetes 1.26 引入调度门控（scheduling gates），让新建 Pod 可以先声明「还没准备好被调度」，把是否进入调度队列的控制权交给外部控制器。
- 单个调度周期约 20ms 或更长，取决于 Pod 调度约束的复杂度；大规模集群里，反复为重试无望的 Pod 跑调度周期会显著拖慢 scheduler。
- 门控不空（`spec.schedulingGates` 非空）的 Pod 状态显示为 `SchedulingGated`，scheduler 直接略过，Cluster Autoscaler 也会忽略它。
- 实现位置是 PreEnqueue 调度插件——scheduler 框架的一个新扩展点，在每个调度周期开始时调用。
- 门控只能在 Pod 创建时添加，此后只能逐个剥离；全部清空后 scheduler 才会开始考虑该 Pod。
- 主要用例是动态配额管理：用 mutating webhook 给新建 Pod 加 `example.com/quota-check` 门控，配额管理器在额度足够时再摘掉它。

## 导读

`ResourceQuota` 有一个天然的时序缺口：apiserver 在创建 Pod 的那一刻就判定配额，不够就拒绝，而且不排队——这意味着创建方必须自己不停重试，要么产生「资源已就绪但 Pod 还没起来」的延迟，要么把 apiserver 和 scheduler 打到过载。调度门控补上了这个缺口：Pod 可以被创建出来但暂不进入调度队列，由知道「什么时候该调度」的外部控制器来放行。这篇文章讲清三件事：为什么空转的调度周期代价高、门控在 scheduler 内部挂在哪里、以及动态配额管理器如何用它把「拒绝重试」换成了「挂起等待」。

---

Kubernetes 1.26 为 Pod 引入了一项新特性：*调度门控*（scheduling gates）。在 Kubernetes 中，调度门控是一组键，用来告诉 scheduler 某个 Pod 何时才应该被视为可以调度。

## 它解决了什么问题？

Pod 被创建后，scheduler 会持续尝试为它找到一个合适的节点。这个无限循环会一直进行，直到 scheduler 要么为 Pod 找到节点，要么 Pod 被删除。

{{< figure src="/images/posts/kubernetes/482-pod-scheduling-readiness-alpha/01-wasted-cycles.svg"
    caption="没有门控时的循环：不可调度的 Pod 每轮都被取出、重算、再放回队列，一次完整的调度周期白跑一次。" >}}

长时间保持不可调度的 Pod（例如被某个外部事件阻塞的 Pod）会浪费调度周期。一个调度周期可能耗时约 20ms 或更长，取决于 Pod 调度约束的复杂度。因此在规模化场景下，这些被浪费的周期会显著影响 scheduler 的性能。

调度门控有助于解决这个问题。它允许声明新建的 Pod 尚未准备好被调度。当 Pod 上存在调度门控时，scheduler 会忽略该 Pod，从而省去不必要的调度尝试。如果你在集群中安装了 Cluster Autoscaler，这些 Pod 也会被它忽略。

清除门控是外部控制器的职责，这些控制器知道 Pod 何时才应该被纳入调度考虑（例如一个配额管理器）。

{{< figure src="/images/posts/kubernetes/482-pod-scheduling-readiness-alpha/02-preenqueue-gate.svg"
    caption="加了门控之后的循环：PreEnqueue 插件在出队前先看 schedulingGates，非空就直接把 Pod 留在队列里，省掉那一次约 20ms 的完整调度尝试。" >}}

## 它是如何工作的？

调度门控的工作方式与 Finalizer 非常相似。`spec.schedulingGates` 字段非空的 Pod 会显示为 `SchedulingGated` 状态，并被阻止调度。注意可以添加多个门控，但它们都应当在 Pod 创建时就加上（例如作为 spec 的一部分写入，或通过 mutating webhook 注入）。

```
NAME       READY   STATUS            RESTARTS   AGE
test-pod   0/1     SchedulingGated   0          10s
```

要清除门控，你需要更新 Pod，把 `schedulingGates` 字段中的所有条目移除。门控不必一次性全部移除，但只有当所有门控都被移除后，scheduler 才会开始考虑调度该 Pod。

在底层，调度门控是作为 PreEnqueue 调度插件实现的，这是 scheduler 框架的一个新扩展点，会在每个调度周期开始时被调用。

## 使用场景

这项特性带来的一个重要用例是动态配额管理。Kubernetes 支持 [ResourceQuota](/docs/concepts/policy/resource-quotas/)，但 apiserver 是在你尝试创建 Pod 的那一刻执行配额检查的。例如，如果新建的 Pod 超出了 CPU 配额，它就会被拒绝。apiserver 不会把该 Pod 排队；因此创建该 Pod 的组件必须持续尝试重新创建它。这要么意味着资源可用与 Pod 真正运行之间存在延迟，要么意味着持续重试给 apiserver 和 scheduler 带来负载。

调度门控允许外部配额管理器来弥补 `ResourceQuota` 的上述局限。具体来说，管理器可以通过 mutating webhook，为集群中创建的所有 Pod 加上 `example.com/quota-check` 调度门控；当有配额可以启动该 Pod 时，管理器再移除这个门控。

> 💡 **译注**：把这两个方案放在一起看，差别不在「能不能限制资源」，而在「等待发生在哪里」。`ResourceQuota` 的模型是拒绝：请求被弹回调用方，等待发生在调用方的重试循环里，概率上会同时放大 apiserver 的写入压力和 scheduler 的无效调度。调度门控把等待搬进了 scheduler 队列内部，Pod 对象先落库、状态明确为 `SchedulingGated`，重试的责任从调用方转移给了持有配额信息的那一方。这也解释了为什么门控只能在创建时添加：如果允许运行中随时插入门控，一个已经被调度、甚至正在运行的 Pod 就可能被「撤回」到未调度状态，语义会立刻变得难以处理。

## 接下来是什么？

要使用这项特性，必须在 API Server 和 scheduler 中启用 `PodSchedulingReadiness` 特性门控。非常欢迎你试用并把想法告诉我们（SIG Scheduling）！

## 额外资源

- Kubernetes 文档中的 [Pod Scheduling Readiness](/docs/concepts/scheduling-eviction/pod-scheduling-readiness/)
- [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/blob/master/keps/sig-scheduling/3521-pod-scheduling-readiness/README.md)

---

## 总结

- 调度门控要解决的是「无效调度周期」这类隐形成本：单次 20ms 看起来不多，但乘以集群里长期不可调度的 Pod 数量和重试频率就不可忽略。
- 语义与 Finalizer 同构：非空即阻塞，逐个剥离，全空才放行；区别在于门控作用在调度队列入口，而不是对象删除流程。
- 状态是可观测的：Pod 会停在 `SchedulingGated`，不必去猜 scheduler 为什么不理它。
- 门控只能在创建时添加，这是设计上刻意收窄的口子，避免运行中的 Pod 被重新拉回未调度状态。
- 1.26 中这是 alpha，需要显式启用 `PodSchedulingReadiness` 特性门控，API Server 与 scheduler 两侧都要开。
- 最典型的落地方式是配一个动态配额管理器：门控负责「先接着」，管理器负责「何时放行」，把拒绝重试换成挂起等待。
