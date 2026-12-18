# Kubernetes v1.32：QueueingHint 为优化 Pod 调度带来新的可能

> 原文标题：Kubernetes v1.32: QueueingHint Brings a New Possibility to Optimize Pod Scheduling
> 原文链接：https://kubernetes.io/blog/2024/12/12/scheduler-queueinghint/
> 发布日期：2024-12-12
> 原文作者：Kensei Nakada (Tetrate.io)

---

## 核心要点

- kube-scheduler **逐个**处理待调度 Pod，集群越大调度吞吐越关键；v1.32 中 `SchedulerQueueingHints` 特性门控**重新默认开启**，且插件的 QueueingHint 实现已经补齐。
- QueueingHint 解决的问题是「重新入队太宽泛」：用 `EnqueueExtensions` 注册事件时，任何新 Pod 都会被当作可能修复 `InterPodAffinity` 失败，实际上绝大多数情况下并不满足亲和性要求。
- 机制上它是一组**逐插件的回调函数**：订阅某类集群事件，判断「这个事件能不能让我这个 Pod 变得可调度」，只在对的时候把 Pod 移回 ActiveQ / BackoffQ。
- 它同时取代了内部特性 `preCheck`——后者依赖 in-tree 插件逻辑、无法扩展到自定义插件（issue #110175）。
- 该特性自 v1.28 开始开发，v1.28 首次默认开启后因**内存泄漏**在补丁版本中被关掉，从 v1.28 到 v1.31 一直在补齐插件并修 bug，v1.32 定位到泄漏根因后再次默认开启。
- 对用户不可见，无需改配置；收益是调度器在高 Pod 失败率场景下不再把调度周期浪费在「注定还是失败」的重试上。

## 导读

调度的并行度一直是 kube-scheduler 的软肋：它按顺序一次处理一个 Pod，所以单次调度周期越省，整个集群的吞吐越高。这篇文章讲的是 v1.32 里一个不暴露给用户的内部机制——QueueingHint，它把「Pod 调度失败后什么时候该重试」从粗粒度的「有事发生就重试」改成细粒度的「只有可能改变结论的事件才重试」。结论是调度器能把调度周期花在真正有机会成功的 Pod 上，而 v1.32 之所以能重新默认开启它，是因为内存泄漏根因被找到、且所有 in-tree 插件都补齐了实现。读完你能理解调度队列里 ActiveQ / BackoffQ / Unschedulable Pod Pool 三者的关系，以及为什么「少重试」反而更快。

---

Kubernetes [调度器](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/)是选择新 Pod 在哪些节点上运行的核心组件。调度器**逐个**处理这些新 Pod。因此集群越大，调度器的吞吐就越重要。

多年来，Kubernetes SIG Scheduling 通过多项增强提升了调度器的吞吐。这篇博客介绍 Kubernetes v1.32 中调度器的一项重大改进：一个名为 *QueueingHint* 的[调度上下文元素](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/#extension-points)。本文提供调度器的背景知识，并解释 QueueingHint 如何提升调度吞吐。

## 调度队列

调度器把所有未调度的 Pod 存放在一个名为*调度队列*（scheduling queue）的内部组件中。

调度队列由以下数据结构组成：

- **ActiveQ**：存放新建的 Pod，或已就绪、可以重试调度的 Pod。
- **BackoffQ**：存放可以重试、但仍在等待退避期结束的 Pod。退避时长取决于调度器对该 Pod 执行失败调度尝试的次数。
- **Unschedulable Pod Pool**：存放调度器因以下原因之一暂不尝试调度的 Pod：
  - 调度器此前尝试过但无法调度这些 Pod。自那次尝试以来，集群没有发生可能让这些 Pod 变得可调度的变化。
  - 这些 Pod 被 PreEnqueue 插件阻止进入调度周期，例如它们带有[调度门控（scheduling gate）](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-readiness/#configuring-pod-schedulinggates)，被调度门控插件挡下。

![调度队列的三个组成部分：ActiveQ 是调度周期的入口，BackoffQ 是等待退避的重试队列，Unschedulable Pod Pool 则收容「当前没有希望」的 Pod。](/images/posts/kubernetes/613-scheduler-queueinghint/01-scheduling-queue.svg)

## 调度框架与插件

Kubernetes 调度器是按照 Kubernetes [调度框架](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/)实现的。

并且，所有调度特性都以插件形式实现（例如 [Pod 亲和性](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#inter-pod-affinity-and-anti-affinity) 就实现在 `InterPodAffinity` 插件里）。

调度器按称为*周期*（cycle）的阶段处理待调度的 Pod，如下所示：

1. **调度周期（Scheduling cycle）**：调度器从调度队列的 activeQ 组件中*逐个*取出待调度的 Pod。对每个 Pod，调度器运行所有调度插件的过滤/打分逻辑。然后调度器为该 Pod 决定最佳节点，或者判定该 Pod 此刻无法被调度。

   如果调度器判定某个 Pod 无法被调度，该 Pod 会进入调度队列的 Unschedulable Pod Pool 组件。而如果调度器决定把 Pod 放到某个节点上，该 Pod 就进入绑定周期。
2. **绑定周期（Binding cycle）**：调度器把节点放置决策通知给 Kubernetes API server。这个操作把 Pod 绑定到选中的节点上。

除少数例外，大多数未调度的 Pod 都会在每次调度周期之后进入 Unschedulable Pod Pool。Unschedulable Pod Pool 组件之所以关键，正是因为调度周期逐个处理 Pod。如果调度器不得不持续重试放置不可调度的 Pod、而不是把这些 Pod 卸载到 Unschedulable Pod Pool，那么多个调度周期都会被浪费在这些 Pod 上。

## 用 QueueingHint 改进 Pod 调度的重试

只有当集群中的变化可能让调度器把这些 Pod 放到节点上时，不可调度的 Pod 才会移回调度队列的 ActiveQ 或 BackoffQ 组件。

在 v1.32 之前，每个插件通过 `EnqueueExtensions`（`EventsToRegister`）注册哪些集群变化能解决它们的失败——集群中的对象创建、更新或删除（称为*集群事件*）——然后调度队列会用「上一个调度周期中拒绝该 Pod 的插件所注册的事件」来重试这个 Pod。

此外我们还有一个名为 `preCheck` 的内部特性，它基于 Kubernetes 核心调度约束做进一步的事件过滤以提升效率；例如当节点状态为 `NotReady` 时，`preCheck` 可以把与节点相关的事件过滤掉。

然而这些做法有两个问题：

- 用事件触发重新入队太宽泛了，可能导致毫无理由的调度重试。
  - 一个新调度的 Pod *可能*解决 `InterPodAffinity` 的失败，但不是所有新 Pod 都能。例如新建了一个 Pod，但它的标签不匹配那个不可调度 Pod 的 `InterPodAffinity` 要求，那这个 Pod 仍然不可调度。
- `preCheck` 依赖 in-tree 插件的逻辑，无法扩展到自定义插件，如 issue [#110175](https://github.com/kubernetes/kubernetes/issues/110175) 所述。

这时 QueueingHint 就登场了；一个 QueueingHint 订阅某一类集群事件，并对每个到来的事件判断它是否可能让该 Pod 变得可调度。

例如，考虑一个名为 `pod-a` 的 Pod，它有一个强制的 Pod 亲和性要求。`pod-a` 在调度周期中被 `InterPodAffinity` 插件拒绝，因为没有节点上已有 Pod 匹配 `pod-a` 的 Pod 亲和性规格。

> 💡 **译注**：为什么不能用「有新 Pod 了就重试一次」这么简单的策略？因为在大集群里，`InterPodAffinity` 是一个高频失败的插件——分区拓扑、机架亲和这类约束很容易不满足，而每秒新增的 Pod 又很多。如果每个新 Pod 都把队列里所有因亲和性失败的 Pod 重新入队一次，重试量就是两者相乘，而其中大多数重试注定还是失败。QueueingHint 把判断从「有新 Pod」收敛到「新 Pod 的标签能否满足这个具体的亲和性要求」，这是把 O(事件数) 的重试压成 O(真正有效的事件数)。

下图示意 `pod-a` 的完整流转——从被拒绝，到被 QueueingHint 精确地拉回队列：

![pod-a 被 InterPodAffinity 拒绝后进入 Unschedulable Pod Pool；只有当 InterPodAffinity 的 QueueingHint 判定某个 Pod 标签更新确实能解决它的失败时，它才被移回 ActiveQ / BackoffQ。](/images/posts/kubernetes/613-scheduler-queueinghint/02-queueinghint.svg)

`pod-a` 进入 Unschedulable Pod Pool。调度队列会记录是哪个插件造成了该 Pod 的调度失败。对 `pod-a` 来说，调度队列记录的是 `InterPodAffinity` 插件拒绝了该 Pod。

在 InterPodAffinity 的失败被解决之前，`pod-a` 永远不会变得可调度。有一些场景可以解决这个失败，其中一个例子是某个正在运行的 Pod 被更新了标签，从而匹配上了 Pod 亲和性要求。对这类场景，`InterPodAffinity` 插件的 `QueueingHint` 回调函数会检查集群中发生的每一次 Pod 标签更新。然后，如果某个 Pod 收到的标签更新匹配 `pod-a` 的 Pod 亲和性要求，`InterPodAffinity` 插件的 `QueueingHint` 就会提示调度队列把 `pod-a` 移回 ActiveQ 或 BackoffQ 组件。

## QueueingHint 的历史与 v1.32 的新变化

在 SIG Scheduling，我们从 Kubernetes v1.28 起就在做 QueueingHint 的开发。

虽然 QueueingHint 并不是面向用户的，但在最初引入这个特性时，我们实现了 `SchedulerQueueingHints` 特性门控作为安全措施。在 v1.28 中，我们在少数 in-tree 插件上实验性地实现了 QueueingHint，并把这个特性门控默认开启。

然而用户报告了内存泄漏，因此我们在 v1.28 的一个补丁版本里关闭了这个特性门控。从 v1.28 到 v1.31，我们持续在其余的 in-tree 插件中完善 QueueingHint 实现并修复 bug。

在 v1.32 中，我们再次把这个特性默认开启。我们完成了所有插件的 QueueingHint 实现，也查清了内存泄漏的原因！

我们感谢所有参与该特性开发的贡献者，以及报告并调查早期问题的各位。

## 参与进来

这些特性由 Kubernetes [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 管理。

请加入我们并分享你的反馈。

## 如何了解更多

- [KEP-4247：调度队列中用于高效重新入队的逐插件回调函数](https://github.com/kubernetes/enhancements/blob/master/keps/sig-scheduling/4247-queueinghint/README.md)

---

## 总结

- **调度器的瓶颈是「逐个处理」**：正因为调度周期串行，任何减少无效重试的改动都会直接转化为集群级的吞吐提升，这也是 QueueingHint 这类「不面向用户」的改动值得单独写一篇博客的原因。
- **QueueingHint 的判断粒度是「插件 × 事件类型 × 具体 Pod 状态」**：不是「有事件就重试」，而是由当初拒绝该 Pod 的插件来判断这个事件是否可能改变自己的结论。
- **它是 `preCheck` 的可扩展替代品**：`preCheck` 硬编码了 in-tree 插件的约束（比如 `NotReady` 节点过滤），自定义插件无法复用；QueueingHint 把这份判断交给插件自己实现。
- **v1.28 的内存泄漏是这次重新默认开启的前置条件**：一个特性门控先默认开、再因 bug 关闭、修完再打开，是 Kubernetes 里常见的诚实做法，也提醒我们「默认开启」不等于「一直可用」。
- **用户侧无感知但有门槛**：不需要改任何配置，但如果你的集群大量使用自定义调度插件，需要该插件自身实现 QueueingHint 才能拿到完整收益；否则它仍会退回到按事件类型粗粒度重试。
