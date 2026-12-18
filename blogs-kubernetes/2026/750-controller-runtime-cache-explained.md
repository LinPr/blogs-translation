# controller-runtime 的 cache 究竟如何工作，以及为什么你的控制器不会压垮 API server

> 原文标题：How the controller-runtime Cache Actually Works, and Why Your Controller Does Not Crash the API Server
> 原文链接：https://kubernetes.io/blog/2026/07/29/controller-runtime-cache-explained/
> 发布日期：2026-07-29
> 原文作者：Andrei Kvapil（Ænix）、Timofei Larkin（Ænix）

---

## 核心要点

- Reconciler 里的 `r.Get()` 与 `r.List()` **通常不读 API server**，读的是 manager 用 **list** 预热、再用 **watch** 保持最新的本地内存缓存；连第一次读也是从已预热的快照里读。
- `client.Client` 是复合对象：`Get`/`List` 走缓存，`Create`/`Update`/`Patch`/`Apply`/`Delete`/`DeleteAllOf` **直连 API server**，结果通过 watch 异步回流——所以写完立刻重读会看到旧值，这是最终一致性，不是 bug。
- 自 client-go 1.36 起，Shared informer 用的是 `RealFIFO`，`DeltaFIFO` 已无法切回；新队列全局有序、一次 `Pop` 只出一个 delta、**完全不做去重**，去重只发生在 controller 的 workqueue 这一层。
- Predicate 与 EventHandler 拿到的是 informer store 里的**同一批对象**，在 handler 里改 `pod.Labels` 等于污染所有订阅者的世界视图；`r.Get`/`r.List` 才默认 DeepCopy（可用 `UnsafeDisableDeepCopy` 关掉）。
- resync **不是** relist：它不产生任何 API 流量，只是把 indexer 里现有对象重新过一遍队列；真正的 relist 只发生在 watch 收到 `410 Gone` 或你显式重建 informer 时。
- 内存与流量由四个开关控制：`Namespaces`、`Label`/`Field` 选择器、`Transform`、`PartialObjectMetadata`；selector 会让「不匹配的对象」在 `Get`/`List` 里等同于不存在。

## 导读

很多人对 controller-runtime 的心智模型是反的：以为 `r.Get()` 在查 API server、`r.List()` 返回世界的实时视图、`r.Update()` 之后马上就能读到新状态。实际模型恰好相反——controller-runtime 操作的是一份通过 list + watch 填充的本地副本，读几乎免费，代价是内存可能悄悄涨到几个 GB、`List()` 可能退化成 O(n) 全表扫描、写完立刻重读会撞上陈旧读。这篇文章从 Reflector、delta queue、Indexer 一路讲到 workqueue 与 Predicate，把「读内存、写 API server、靠 watch 反馈」这条主线拆开，并逐条列出四类人人都犯的错误（期待写后读一致、乱改共享对象、把 resync 当 relist、用 `time.Sleep` 代替 `RequeueAfter`）。适合已经在用 Go 写控制器、想把零散经验整合成一个连贯模型的人。

---

本文在首次发布后做过修订，以纠正原文中若干重要的技术不准确之处。

Kubernetes 早已是分布式工作负载的默认平台，为它写一个自己的控制器如今只是几个小时的事情。常见路径——用 Golang、在 `controller-runtime` 之上用 `kubebuilder`——会给你一个项目骨架、类型定义和一个 reconciler。对典型场景来说这已经足够。但一旦负载增长，或者控制器开始做出你没预料的行为，一整类边界情况就会浮现。它们大多追溯到同一个根因：对 `controller-runtime` 内部如何运作的心智模型是模糊的。如果你用 Go 写 Kubernetes 控制器，本文应当能帮你建立一个连贯的图景，避免在生产环境里遇到昂贵的意外。

本文深入 `controller-runtime` 的内部，并沿途展示哪些架构决策是被烘焙进 Kubernetes 本身的。起点是控制器究竟如何从 Kubernetes API 读取对象。

一个常见的误解是这样的：`Reconcile` 里的 `r.Get()` 直接查询 `kube-apiserver`；`r.List()` 返回世界的一个新鲜、实时的视图；`r.Update()` 之后重新读取对象，就能立刻看到新状态。实际上模型是相反的：`controller-runtime` 操作的是一份通过 **list** + **watch** 填充的本地数据副本。reconciler 内部的读几乎不花成本，即使每秒几百次调用也不会给控制平面增加负担——但这个设计的代价是：控制器可能悄悄地吃掉几个 GB 内存、执行隐藏的 O(n) 扫描，并频繁踩到陈旧读。

本文面向已经用 `controller-runtime` 写过 Go 控制器、但希望把这些碎片整合成单一心智模型、而不是随身带着一堆孤立观察的工程师。关注点是它们对生产集群的实际影响：内存、网络流量、读一致性和 reconciler 行为。

## TL;DR

如果你只从本文带走一个想法，带走这个：

reconciler 里的 `r.Get()` 与 `r.List()` 通常不从 API server 读。它们从一个本地内存缓存读，这个缓存由 manager 用 **list** 预热，之后通过 **watch** 保持最新。

系统的几乎每一条其他性质都从这一事实推出来：

- 读很便宜，但在写入之后不是立即可强一致的。
- 写直接发到 API server，不经过缓存。
- 本地缓存的大小和索引集合直接决定内存消耗。
- 一个写错的 `List()` 可能悄悄退化成对数万个对象的线性扫描。
- `APIReader` 很少需要——但在某些地方确实非它不可。

文章余下部分会展开解释为什么会这样，以及这个模型在底层是如何搭起来的。

## 一点背景：什么是调谐循环

为了避免术语上的争论，先从基础模型讲起。

Kubernetes 中的控制器活在一个调谐循环（reconciliation loop）里：它不断比较对象的期望状态与实际状态，并试图让两者一致。这个思路在 Kubernetes 最初的[架构笔记](https://github.com/kubernetes/design-proposals-archive/blob/main/architecture/principles.md)中有描述。实践上它看起来是这样：

- 用户或另一个控制器修改了一个对象。
- 一个事件落入队列。
- `Reconcile` 读取当前状态。
- 控制器决定创建、更新或删除什么。
- 系统产生新的事件，循环重复。

这里重要的不是控制器「做了点什么」，而是**它从哪里得知变化**、**它从哪里读取状态**。缓存正是在这两点上登场。

在活集群上，最容易看到它在起作用的方式是：

```
kubectl get pods --watch
```

在 watch 模式下，`kubectl` 订阅的就是控制器消费的同一条事件流。你创建或删除一个 Pod，看到的不是单个「最终」对象，而是一串状态：调度器分配节点、kubelet 更新状态、其他控制器贡献各自的改动。Kubernetes 控制器不做持续轮询——它们消费事件流，并维护一份保持最新的本地状态。

关于可视化讲解，见 [Reconciliation loop pattern in visual representation](https://www.youtube.com/watch?v=P50otWVh7w4)，这个演讲展示了调谐循环在一个真实 Pod 上如何展开、以及它经历哪些状态。

## `controller-runtime` 里为什么会有缓存

想象一个尽可能简单的控制器：

```
func (r *Reconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
    var pod corev1.Pod
    if err := r.Get(ctx, req.NamespacedName, &pod); err != nil {
        return ctrl.Result{}, err
    }
    // ... meaningful logic ...
}
```

看起来很直白。但调用 `r.Get` 时会发生什么？它是否向 API server 发起一次 HTTP 请求？如果真的如此，想象一下这个场景：十几个控制器，每个每次调谐都发一次 **get** 和一次 **list**，每秒几百次调谐。API server 和 `etcd` 几分钟内就会开始互相写告别信了。

为了避免这一点，Kubernetes 从一开始就围绕*watch 模型*而不是轮询来构建。标准机制是这样工作的：客户端先对自己关心的那部分世界取一次快照，然后订阅一条变更流，并维护一份保持最新的本地副本。这就是 **list** + **watch** 模式，其中不存在任何「现在世界里有什么？」的循环。

这个思路自 `kube-controller-manager` 里最早的控制器起就存在于 `client-go` 中。`controller-runtime` 把它包进一个友好的框架，这样你就不必自己去把 `Reflector`、delta 队列和 `Indexer` 粘起来（下面会详细说）。

所以当人们谈论「controller-runtime 的缓存」时，他们谈的不是某个聪明的优化。他们在描述整个模型的基础：你从内存读，你往 API server 写，你通过 watch 收到反馈。

文章余下部分逐一梳理每一块是怎么接起来的。

## 术语表

先把几个术语集中放在这里，免得后面来回翻。如果都熟悉，略过即可。

- **GVK（GroupVersionKind）**——在 Kubernetes 中唯一标识一个 API 类型的三元组：group、version、kind，例如 `apps/v1/Deployment`。`controller-runtime` 里几乎所有 API 都以 GVK 为参数，而不是你在 `kubectl` 里打的名字（例如 `deployments`）。
- **resourceVersion**——一个由 API server 自动维护的[单调计数器](https://kubernetes.io/docs/reference/using-api/api-concepts/#resource-versions)，对象每次被写入它都会变化。虽然它是十进制数字，但这个字段以字符串形式表示。resource version 有两个主要用途。第一个是*乐观并发控制*（例如：在 **update** 时，API server 检查你提供的 `resourceVersion` 是否与 `etcd` 中的一致，否则返回 `409 Conflict`）。你在控制器里会见到 resource version 的第二个地方，是用来恢复 **watch**。读一读 [watch bookmarks](https://kubernetes.io/docs/reference/using-api/api-concepts/#watch-bookmarks) 了解更多。
- **Manager**——`controller-runtime` 中的 `ctrl.Manager` 对象。这是你在 `main.go` 里构造、并通过 `mgr.Start(ctx)` 运行的东西。它编排一切：拥有共享缓存、构建 client、启动控制器、webhook、healthz 端点和其他 runnable。一个进程通常正好有一个 manager，里面住着许多控制器。
- **Informer**——来自 `client-go` 的实体，对单个 GVK 维持一个 watch、维护一个带索引的本地 store，并把事件分发给订阅者。在 `controller-runtime` 中，当你注册 `Watches(...)` 或对某个类型执行第一次 `Get`/`List` 时，informer 会被自动创建。
- **Store**——informer 的内存后备存储，对象本体就住在里面。`controller-runtime` 里每个 informer 有自己的 store。
- **ResourceEventHandler**——一个带三个方法的接口：`OnAdd`、`OnUpdate`、`OnDelete`。informer 对每个通过 delta 队列投递的事件调用它们。store 总是在 handler 运行之前更新，所以 handler 永远不会看到一个落后于自己事件的 indexer。订阅者（也就是你的控制器）以这种方式注册 handler，并通过它们得知变化。
- **workqueue**——一个存放调谐请求（`namespace/name`）的队列，带去重和限速。每个事件控制器都往里面入队一个请求；worker 一次取出一个，以 `ctrl.Request` 的形式交给 `Reconcile`。
- **Predicate**——控制器侧的过滤器。predicate 决定一个事件是否应该入队（例如「只对 `spec` 的变化做出反应，忽略 `status`」）。

有了这些，就可以深入了。

## 解剖：cache 包底下住着什么

如果你去翻 `sigs.k8s.io/controller-runtime/pkg/cache`，会看到它只是 `k8s.io/client-go/tools/cache` 的一层薄封装。支撑 Kubernetes 其余部分的那套原语就在下面：

- **Reflector**——对 API server 维持一个 **watch**，把进来的变更以 *delta* 形式写入队列。delta 是一条形如「对象 X 收到一个 `Added` / `Updated` / `Deleted` 事件，这是它的新版本」的记录，实际上就是变更日志里的一行。
- **delta 队列**（`RealFIFO`，旧版 client-go 中是 `DeltaFIFO`）——按到达顺序持有这些 delta，直到 informer 处理它们。
- **Indexer（Store）**——内存对象存储，以及建立在它之上的索引。
- **SharedIndexInformer**——把所有东西绑在一起、并把事件分发给订阅者（你的控制器和其他观察者）的指挥者。

一眼看去，这条管线是这样的：

![cache 包内部：Reflector 单独负责与 API server 通信，delta 队列按序保存变更事实，Indexer 存对象并维护索引，最后事件分发到 Predicate 与 EventHandler。](/images/posts/kubernetes/750-controller-runtime-cache-explained/01-cache-pipeline.svg)

下面逐段走一遍。

### Reflector 与 resourceVersion

在 cache 内部，Reflector 是唯一与 API server 通信的组件。它正好有两件事要做：在启动时取一次初始快照，然后从那之后维持一个 **watch**。（写操作和 `APIReader` 的读完全绕过缓存，自己到达 API server——后面再讲。）

`resourceVersion` 就是在这里体现价值的。API server 在给出对象的同时，会报告这份快照是在哪个版本产生的。Reflector 于是对 API server 说：「从这个版本 X 开始开一个 **watch**」，然后收到该版本之后发生的一切事件流。这就是一致性的基础：快照与流之间没有缝隙，因为流正好从快照结束的地方继续。

这个快照默认不再以一次单独的 **list** 调用到来。当前版本使用的是 [streaming list](https://kubernetes.io/docs/reference/using-api/api-concepts/#streaming-lists)：Reflector 用 `sendInitialEvents=true` 打开 **watch**，API server 以针对当前全量状态的合成 `ADDED` 事件开始这条流，之后切换到实时变更。一次请求而不是两次，而普通 **list** 成为回退路径。模式没有变——先快照，再流式——这也是为什么本文和 Kubernetes 文档一样一直说 **list** + **watch**。

如果连接断开，Reflector 用最后已知的 `resourceVersion` 重连。如果 API server 回以 `410 Gone`（「那个版本已经不在历史里，你落后太远了」），Reflector 就取一份新快照重新开始。这被称为 *relist*，它不是按计划发生的——只在这些失败场景下发生。

> 💡 **译注**：为什么「从这个版本开始 watch」能保证不丢事件？因为 etcd 的 revision 是全局单调的，事件流是已有历史的续写而非另起一条。只要 API server 还保留着那个 revision 的历史（默认压缩窗口通常为几分钟），续接就是精确的；一旦被压缩掉，就只能返回 `410 Gone`，客户端必须重新快照。这也解释了一个常见现象：控制器长时间卡住（比如被限流、或被一个慢 reconcile 堵住）之后恢复，往往会先看到一次全量 relist，因为它的 RV 已经跌出保留窗口。

### delta 队列

这一块值得停一下，而且它也是最近变化最大的一块。

历史上，Reflector 与 informer 其余部分之间的缓冲是 `DeltaFIFO`，它把 delta 存在一个以 `namespace/name` 为键的 map 里：同一个对象的 delta 累积在一个槽位里，`Pop()` 一次性返回该键的整个切片，还有一个 `dedupDeltas` 辅助函数会合并连续的 `Deleted` 条目。如果你以前读过 informer 内部实现的文章，你脑子里大概就是这幅图。

这已不再是默认行为。Shared informer 现在使用 `RealFIFO`，并且从 client-go 1.36 起，`DeltaFIFO` 已经彻底无法切回。决定这一点的是你编译时用的版本，而不是你连接的集群版本。新队列刻意做得更简单——一个扁平的、严格有序的 delta 切片：

```
type RealFIFO struct {
    // ...
    items []Delta
}
```

它自己的文档把设计目标说得很直白：来自 Reflector 的每一条通知都按顺序经过 `Pop`。这意味着：

1. **顺序是全局保留的**，不只是按对象。delta 完全按到达顺序出来。
2. **一次 `Pop`，一个 delta。** 没有按 key 的槽位，也没有切片——`Pop` 取 `items[0]`。（还有一个 `PopBatch` 用于一趟处理多个 delta，自 client-go 1.35 起默认开启，但它是批处理优化而不是合并：每个 delta 依然会被投递。）
3. **完全不去重。** `RealFIFO` 没有 `dedupDeltas` 的等价物。什么都不合并——包括连续的删除，也包括中间状态。

所以那个经典例子变得比以前简单。假设 `default/my-deploy` 的三个事件快速接连到达：

1. `Added`——Deployment 被创建（假设 `spec.replicas=1`）。
2. `Updated`——有人把 `spec.replicas` 提到 `2`。
3. `Updated`——紧接着提到 `3`。

三条都被追加进队列并逐个弹出，informer 按顺序分发它们：先是 `OnAdd`，然后两次 `OnUpdate` 调用（先是中间的 `1→2`，然后最终的 `2→3`）。事件 handler 运行三次，没有捷径。

store 是在 handler 被通知*之前*写入的，而 handler 的投递是异步的——informer 先写 indexer，然后把通知交给每个订阅者各自的缓冲区，由订阅者自己的 goroutine 稍后排空。因此你的 handler 永远不会看到落后于自己事件的 indexer，但**可以**看到一个已经远超自己事件的 indexer。在处理 `1→2` 这次更新时，从缓存里 `Get` 完全可能返回 `3`——或者返回 `NotFound`，如果这个对象此后已被删除。永远不要把 store 里的对象当成「我收到这个事件时的状态」。

去重确实存在——但它住在上一层，在控制器的 workqueue 里；而在 `RealFIFO` 之下，**那已经是唯一发生去重的地方**。机制很直接：对每个 delta，控制器的事件 handler 从对象里取出 `namespace/name` 这个*键*并入队。重复插入同一个键会静默地与已有条目合并；workqueue 并不关心对象本身。

一个具体的画面：你创建了一个 Pod。一两秒内，一串 `Updated` delta 到达——调度器分配节点、kubelet 设成 `Pending`，然后 `ContainerCreating`、`Running`、`Ready`。连续五个 delta，事件 handler 每一个都触发了——但整个这段时间里，workqueue 只持有一个键为 `default/my-pod` 的条目。等 `Reconcile` 把它弹出时，缓存里已经是最终状态，于是 `Reconcile` 只运行一次。

于是你得到两层职责清晰分离的结构：

- **delta 队列**——一条有序的变更事实流，一次投递一个、不合并。它的职责是按正确顺序告诉消费者发生过的每一件事。
- **workqueue**——一个带去重的**键**队列。这一层才负责把「连续十次更新」塌缩成「一两次调谐」。

把这个两层图景记在心里，就很清楚为什么针对单个对象的事件洪水几乎不影响控制器吞吐——workqueue 把它们吸收了。

### Indexer：集群的本地副本

Indexer 由 `ThreadSafeStore` 支撑，是集群的本地副本。它底下是一个以 `namespace/name` 为键的普通 `map[string]interface{}`，加上一个 `sync.RWMutex`，加上一个已注册索引的字典（索引单独一节讲）。

一次无竞争的 `r.Get` 很便宜：一次 map 查找，接着对对象做一次 `DeepCopy`。但在大规模下这个结构里最要紧的部分不是 map——而是那把 `sync.RWMutex`，它同时守着 store 和每一个索引。读方以共享方式持有它，informer 要以独占方式写入，于是两者真的会互相竞争：一个 `List` 在遍历该类型的每个对象时持有读锁，而下一次 store 写入就得排在这趟遍历后面。这在 `kube-controller-manager` 的规模下是真实的瓶颈（[kubernetes#130767](https://github.com/kubernetes/kubernetes/issues/130767)）；最近的 client-go 版本把写锁持有时间缩短了很多。

### SharedIndexInformer 与订阅

SharedIndexInformer 把 Reflector、delta 队列和 Indexer 熔在一起，并对世界暴露两个接口：

- 直接从 indexer 读对象。
- 注册一个 `ResourceEventHandler`，接收从队列里出来的每个事件的通知——`OnAdd`、`OnUpdate`、`OnDelete`。store 在 handler 调用之前就写好了，所以当你的 handler 运行时，indexer 已经反映了那个事件，还可能反映了更后面的事件。

这里的「外面」指的是你的控制器。当控制器注册 `Watches(...)` 时，底下的动作是向 informer 请求：「加一个 handler，在每次变化时把这个键入队到我的 workqueue」。然后控制器的工作协程逐个弹出键，并调用你的 `Reconcile(ctx, ctrl.Request{NamespacedName: ...})`。

名字里的关键词是 **Shared**。manager 为每个 GVK 创建**一个** informer，该 manager 内的每个控制器、webhook 和事件源都订阅它：

![Shared 的含义：进程内多个控制器订阅同一个 GVK 的同一个 informer，从 API server 看只有一次快照加一条 watch，与 reconciler 数量无关。](/images/posts/kubernetes/750-controller-runtime-cache-explained/02-shared-informer.svg)

换句话说：informer 就是那个一次性订阅了 Pods、把对象保存在本地、并在进程内向每个感兴趣的参与方提供服务的实体。从 API server 的视角看，那就是每个 GVK 一次快照和一条 **watch**，无论你的进程里住着多少 reconciler。

## 启动时以及第一次 `r.Get` 时发生了什么

逐步来看，从 manager 启动的那一刻到你的 reconciler 里第一次 `r.Get` 之间发生了什么：

1. manager 的 `mgr.Start(ctx)` 把每个已注册的 informer 都启动起来。
2. 对每个 GVK，Reflector 取一份完整快照：该类型的每个落在你作用域内的对象。
3. 快照被载入 informer 的 store，已注册的索引被重建，informer 被标记为已同步。
4. 同一条流随后以普通 **watch** 的形式，从快照同步到的那个 `resourceVersion` 继续。
5. **只有在这之后**，控制器才开始调用 `Reconcile`——具体来说，是它拥有的每个 source 都报告已同步之后，这也包括它的事件 handler 已经处理完初始快照。在这之前，即使事件已经开始堆积，worker 也不会排空 workqueue。

所以「reconciler 已经在跑但缓存还是空的」是**一个你无法观察到的状态**——预热发生在第一次 `Reconcile` 之前。（唯一的例外：对一个没有人注册过 watch 的类型做 `Get`，会就地启动一个新的 informer，并阻塞到它预热完成。）

第一次 `r.Get` 期间发生了什么？假设你的 reconciler 里有：

```
var obj appsv1.Deployment
err := r.Get(ctx, req.NamespacedName, &obj)
```

底下它大致归结为：

```
item, exists, err := indexer.GetByKey("default/my-deploy")
if !exists {
    return apierrors.NewNotFound(...)
}
// DeepCopy into obj
```

没有 HTTP、没有 TLS、没有 protobuf 序列化、没有 `etcd`。一次 map 查找加一次对象的深拷贝，完全没有 I/O。

再重复一遍，因为这点很重要：即使是对一个已注册类型的第一次 `Get`，读的也是一份完全预热、完全建好索引的快照。不存在「第一次慢、之后才快」。

**注意：** 这具体适用于 `mgr.GetClient()`。如果你出于某种原因需要在 `mgr.Start()` **之前**读对象（例如初始化期间），就用 `mgr.GetAPIReader()`，它直接去 API server。常规 client 在那个时点不会给你一个空结果——它会以 `ErrCacheNotStarted` 快速失败。后面会详细讲。

## Client ≠ Cache：读内存，写 API server

另一点常被忽略。`controller-runtime` 中的 `client.Client` 是一个复合对象：

- **读**（`Get`、`List`）走缓存。
- **写**（`Create`、`Update`、`Patch`、`Apply`、`Delete`、`DeleteAllOf`）直连 API server。

这不是权宜之计——这是刻意的设计选择：

- 读是频繁的，应该便宜。
- 写是稀少的，应该精确。
- 通过缓存写会招来脑裂——本地副本以为变更成功了，而 API server 已经拒绝了它。

「应该精确」这一点值得再琢磨一下。`resourceVersion` 又在这里出现了。

当你从缓存读一个对象时，你拿到的不是它在 `etcd` 里的当前状态——你拿到的是 Reflector 最后一次观测到的状态。那个状态带着一个 `resourceVersion`。你随后修改对象并调用 `r.Update(ctx, &obj)`。请求此刻就发到 API server，API server 检查：

- 你 PUT 里的 `resourceVersion` 和 `etcd` 里的 `resourceVersion` 匹配吗？匹配——写入。
- 不匹配，`etcd` 里已经有更新的版本？回以 `409 Conflict`——有人抢先了。

这就是*乐观并发控制*。没有真的取锁；所有人并行写；但只有竞争的 `Update` 调用中带着当前版本到达的那一个会赢。其他人得到 `409`，并被期望重新读取后再试。

为什么这对缓存重要？如果你天真地把缓存里「属于你的」`resourceVersion` 塞进 PUT，而有人在你读之后更新过这个对象，你就会拿到 `409`。那**不是 bug**。那正是系统应该给你的保护。不带 `resourceVersion` 检查的写入（通过不带乐观锁的 `Patch`，或通过 [Server-Side Apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/)）也是可能的，但那是另一个话题。

「写 → 可见」这个循环现在看起来是这样：`client.Update` 到 API server，server 发出 watch 事件，事件再流回缓存。在「你执行了 `Update`」和「缓存反映新状态」之间存在一个窗口——通常是毫秒级，但没有保证的上界。在这个窗口内，对同一对象的 `r.Get` 返回的是上一个版本。下一节本质上就是一份由这个窗口滋生的错误清单。

![写请求带着 resourceVersion 直达 API server，版本不匹配就得到 409；缓存只能通过 watch 异步追上来，所以在这段没有上界的窗口内读到的仍是旧版本。](/images/posts/kubernetes/750-controller-runtime-cache-explained/03-write-visibility.svg)

## 每个人都会犯的常见错误

### 错误 1：期待写后读一致

一个熟悉的模式：

```
obj.Spec.Replicas = ptr.To(int32(5))
if err := r.Update(ctx, &obj); err != nil {
    return ctrl.Result{}, err
}

// re-read and confirm it is now 5
var fresh appsv1.Deployment
_ = r.Get(ctx, key, &fresh)
fmt.Println(*fresh.Spec.Replicas) // surprise: 3
```

这不是 `controller-runtime` 的 bug。这是一个最终一致系统的固有性质：缓存通过 watch 异步追赶。

正确的做法是永远不依赖即时新鲜度。`Reconcile` 必须是幂等的，并且必须总是看当前状态。如果它和期望状态不一致，下一次调谐会修正。你不需要「等 100ms」，也不需要「重新触发」。你需要把逻辑写成：多执行一两次不会破坏任何东西。

如果陈旧读对你来说真的是正确性问题，那么活读也修不好它——一个并发写本来就可能正处于提交中途。看 [controller-runtime FAQ](https://github.com/kubernetes-sigs/controller-runtime/blob/820ed1a84f67c2f5c4ee4a104bc6c00faddb1384/FAQ.md#q-my-cache-might-be-stale-if-i-read-from-a-cache-how-should-i-deal-with-that) 里那些真正有效的模式。

### 错误 2：`DeepCopy` 与内存归谁所有

为了讲清这一点，先简单说一下控制器内部的事件机制。当你通过 `Watches(...)` 注册一个 source 时，indexer 和你的 `Reconcile` 之间坐着两层：

- **Predicate**——过滤器。它看一个事件（`CreateEvent`、`UpdateEvent`、`DeleteEvent`、`GenericEvent`）并决定是否放行。
- **EventHandler**——转换器。它接收对象，转成一个或多个进入 workqueue 的 `ctrl.Request` 值。经典的 `EnqueueRequestForObject` 会入队当前对象的 `namespace/name`。

这里是关键部分。Predicate 和 handler 收到的是**住在 informer 共享 store 里的同一批对象**。同一个 `*corev1.Pod` 会被每一个订阅了 Pods 的控制器看到。

因为 Go 没有不可变结构体，所以没有任何东西阻止你在 handler 里直接写 `pod.Labels["foo"] = "bar"`——而那个 Pod 就是 store 里的那一个。裸的 `client-go` lister 一直是这样工作的；`ThreadSafeStore` 自己的文档说得很直白：你不得修改 `Get` 或 `List` 返回的任何东西，因为那会破坏索引功能。在 handler 里「顺手」改一个 status，你就在隔壁一个毫无关系的控制器那里破坏了世界观。

`controller-runtime` 的缓存客户端在读路径上把你挡住了：`Get` 和 `List` 默认深拷贝，且从最早版本起就是这样。你可以用 `UnsafeDisableDeepCopy` 退出这一保护，它起这个名字是故意的。事件路径**没有**这层保护——informer 与你的 predicate 之间任何地方都没有 `DeepCopy`。简单的规则：

- 从 `r.Get` / `r.List` 拿到的东西归你；随便改。
- 在 `Predicate` 或 `EventHandler` 里拿到的东西是共享的，不归你。如果一定要改，先调用 `obj.DeepCopy()`；否则你就在为所有订阅同一类型的其他控制器静默地污染缓存。

一个具体的 review 启发式：如果 `predicate.Funcs{UpdateFunc: ...}` 或 `handler.EnqueueRequestsFromMapFunc(...)` 里出现 `e.ObjectNew.SetLabels(...)` 或 `obj.Status.X = Y` 这样的表达式，停下来问问是不是在这次修改之前少了一个 `DeepCopy`。

### 错误 3：resync 不是 relist

informer 有一个 resync 周期（`cache.Options.SyncPeriod`，`controller-runtime` 中默认 10 小时），很多人把它理解成：*每 n 小时从 API server 重建缓存，把每个资源再取一遍*。

并不是。resync **不**做 **list**。它把 indexer 里当前的所有对象通过 delta 队列*重新发一遍*，informer 对每个对象分发一次更新，逐个调用 `OnUpdate(old, old)`。这个机制是给那些管理 Kubernetes API 之外状态的控制器用的（例如某个云厂商资源）：带外变更不产生 watch 事件，周期性 resync 是注意到它们的唯一方式。它不向 API server 产生任何流量。

在把 resync 当安全网之前有一个注意点：由于合成更新的新旧两侧是同一个对象，那些比较新旧值的 predicate——例如 `GenerationChangedPredicate`——会把它丢掉。

真正的 `relist` 只发生在两种情况下：**watch** 因 `410 Gone` 死掉时，以及你显式重建 informer 时。

### 错误 4：不要混淆 `RequeueAfter` 与定时器

一条常能省下时间的小注记。有时你想在 reconciler 里等待——「我们刚调了厂商的 API，如果它还没准备好，一分钟后再试」。诱人的做法是起一个 `time.Sleep` 或自己的 goroutine。

克制住。`controller-runtime` 已经提供了内建机制：

```
return ctrl.Result{RequeueAfter: 30 * time.Second}, nil
```

控制器把你的 `req` 放回 workqueue，并设一个 30 秒后的延迟触发。如果这期间同一对象的真实事件到达，调谐会立即触发，不必等定时器（键在队列里会被去重）。这比手搓定时器既便宜又正确：你不占用一个 worker，也不会漏掉真实事件。

## cache + index ≈ 一个小型 SQL

现在讲缓存大概是最有用的一项能力——也是多数控制器白白放着不用的那一项。

默认情况下，从缓存里做 `List` 是这样的：

```
var pods corev1.PodList
_ = r.List(ctx, &pods)
for _, p := range pods.Items {
    if p.Spec.NodeName == "node-1" {
        // do something
    }
}
```

它会工作——直到集群有 50,000 个 Pod、调谐每秒跑几百次。那时这个循环就变慢了：每次触发都在 store 的读锁下遍历全部 50,000 个 Pod，然后在锁释放后逐个深拷贝，每次调谐做 O(n) 的工作；而阻塞写入的是那趟遍历，不是拷贝。

`client-go` 的 Indexer 能好得多。你事先声明要按哪个字段建索引：

```
// Index by spec.nodeName for Pods
if err := mgr.GetFieldIndexer().IndexField(
    ctx,
    &corev1.Pod{},
    "spec.nodeName",
    func(obj client.Object) []string {
        pod := obj.(*corev1.Pod)
        if pod.Spec.NodeName == "" {
            return nil
        }
        return []string{pod.Spec.NodeName}
    },
); err != nil {
    return err
}
```

关于这个调用有两点值得挑明，因为整洁的示例把它们藏在了惯例背后。

**索引名是任意的。** 第二个参数 `"spec.nodeName"` 只是索引注册用的字符串键。`controller-runtime` 不会把它当 JSONPath 解析，也不会拿它去校验对象的 schema——你可以写 `"by-node"` 甚至 `"xyzzy"`，行为完全一样。唯一的规则是查询时 `MatchingFields` 里要出现**完全相同的字符串**。用它所读的字段来命名索引只是一种可读性惯例，仅此而已。

但记住：这只对由缓存服务的读有效。

**被索引的值是算出来的，不是读出来的。** 这个函数返回你构造的任意字符串；它们不必是某个字段的逐字内容。你可以把值小写化、把多个字段拼成一个复合键、把时间戳分桶（下面的*时间桶*技巧正是这么做的），或者输出一个在对象里根本不存在字面值的字符串。函数返回什么，就成为倒排字典里的一个键；而对该键做 `MatchingFields` 查找，就能把对象找回来。唯一的约束是：这个值必须**可以从你正在索引的对象推导出来**。

什么是*倒排索引*？这个词来自搜索引擎。通常你有文档，每个文档里有一串词。「倒排」意味着关系被翻转了：一个字典，键是词，值是包含它的文档列表。这里同理：键是某个字段的取值（例如 `node-1`），值是字段取该值的那些对象键的列表：

```
map["node-1"] = {"default/pod-a", "kube-system/pod-b", ...}
map["node-2"] = {"default/pod-c", ...}
```

indexer 做的事是：

- 在每个进来的事件（`ADDED`、`MODIFIED`、`DELETED`）上，indexer 把对象过一遍你的索引函数，拿到索引键集合，更新倒排字典。如果一个 Pod 从 `node-1` 迁到 `node-2`，`node-1` 这个键失去对它的引用，`node-2` 这个键获得引用。
- 到你调用 `List` 的时候，索引**已经是当前的**。查询时你不为重建付钱——没有全对象扫描，没有字典重建。所有工作都在对象变化的那一刻前置完成了。

现在你可以写：

```
var pods corev1.PodList
_ = r.List(ctx, &pods,
    client.MatchingFields{"spec.nodeName": "node-1"},
)
```

这不是「取全量列表再过滤」。这是倒排索引里的一次查找 → 一组就绪的键 → 取出对应的对象。完全是另一条代码路径。

与 SQL 的类比比看上去更准确：

| SQL | controller-runtime |
| --- | --- |
| `CREATE INDEX idx_node ON pods(node_name)` | `IndexField(&Pod{}, "spec.nodeName", fn)` |
| `SELECT * FROM pods WHERE node_name = 'node-1'` | `List(&pods, MatchingFields{"spec.nodeName": "node-1"})` |
| `SELECT * FROM obj WHERE owner_uid = $1` | `List(&list, MatchingFields{"metadata.ownerReferences.uid": uid})`（需要为该字段建一个 `IndexField`） |

注意最后一行：`MatchingFields` 不会凭空变出魔法。对你希望通过 `MatchingFields` 查找的每个字段，都需要在 manager 搭建期间注册一个对应的 `IndexField`。没有的话，`controller-runtime` 会拒绝这个查询并返回错误。

几点值得记住：

- **只支持等值。** 没有范围查询、没有 `LIKE`、没有排序、没有聚合。如果你需要「五分钟前的一切」，要么做普通 `List` 再在代码里过滤，要么用*时间桶*技巧：不去索引精确的 `time.Time`，而是索引一个取整后的值（例如 `now.Truncate(5*time.Minute).Format(...)`）。这样你可以按特定时间窗口选取对象。
- **`MatchingLabels` 不是索引。** 很多人以为既然基于标签的查找那么常见，那它一定有优化。并没有：`ThreadSafeStore` 不维护单独的标签字典。缓存唯一的索引是 namespace 索引和你自己注册的字段索引。

  由此推出两件不同的事，而它们常被混为一谈。遍历确实是 O(n)：没有标签索引时，`List(..., MatchingLabels{...})` 仍然会访问该类型的每个缓存对象，或至少是 namespace 或某个字段索引已经缩小过的那部分。但选择器是在深拷贝**之前**求值的，所以不匹配的对象会被跳过，从不被拷贝。对着 50,000 个 Pod、只有十个匹配，那就是 50,000 次便宜的比较加十次昂贵的拷贝——而不是 50,000 次拷贝。这也是为什么带标签过滤的 `List` 仍远好于取全量再在自己的代码里过滤：遍历代价相同，而过滤版本省掉了那些你本来就要丢掉的拷贝。

  所以 `MatchingLabels` 可以用——只是别指望它让遍历变便宜。要真正缩小候选集，就用 namespace 或一个由已注册 `IndexField` 支撑的字段选择器。要彻底不持有对象，就在**缓存填充**时通过 `cache.ByObject{Label: ...}` 或 `DefaultLabelSelector` 过滤，它把选择器下推到 **watch** 本身——下一节讲选择性缓存时会展开。
- **索引要花内存。** 一个索引把每个索引值映射到一组 `namespace/name` 键——而不是对象副本。每个对象上的开销很小，但不是零，这也依然不是投机性地给所见一切建索引的理由。
- **你只能索引对象自身里的数据。** 你不能按「有没有一个带某标志的关联 PVC」来索引 Pod。要么把那一位存进 Pod 本身，要么去索引 PVC 而不是 Pod。

**注意：** 索引在注册时建立，并作为初始快照的一部分被填充。到第一次 `Reconcile` 运行时，带 `MatchingFields` 的 `List` 已经可用——索引不是惰性构建的。（`Get` 从不查字段索引；它就是按 store 键直接查找。）

## 选择性缓存：不要把整个集群拉进你的控制器

默认情况下，一个 informer 会拉取它的类型在所有 namespace 里的每个对象。在大型集群里，对 Pod、Secret、ConfigMap 和 Event 而言，这就是在启动时第一次 **list** 上送达的一个多 GB 惊喜。

它在以下情况下尤其疼：

- **Secret**，因为 Helm 把 release 状态存在里面（`helm.sh/release.v1.*`），而那些 secret 往往各有一百 KB。
- **`v1.Node`** 对象，其 `status.images` 字段带着曾经落到该节点上的每一个镜像——忙碌集群里每节点几十 KB。
- **Event**，数量可能极多，而你几乎肯定完全不需要缓存它们。

在 `controller-runtime` 里，缓存策略住在 `cache.Options` 中，在构造 manager 时传入：

```
mgr, err := ctrl.NewManager(cfg, ctrl.Options{
    Cache: cache.Options{
        ByObject: map[client.Object]cache.ByObject{
            // Cache Secrets only from your own namespace, and only by label
            &corev1.Secret{}: {
                Namespaces: map[string]cache.Config{
                    "my-controller": {},
                },
                Label: labels.SelectorFromSet(labels.Set{
                    "app.kubernetes.io/managed-by": "my-controller",
                }),
            },
            // Cache all Pods, but trim noise on the way into the store
            &corev1.Pod{}: {
                Transform: func(obj any) (any, error) {
                    pod := obj.(*corev1.Pod)
                    pod.ManagedFields = nil
                    return pod, nil
                },
            },
        },
    },
})
```

一个微妙之处：这是**manager 级**设置，会影响进程内**每一个**读取相应类型的控制器。如果你把 Secret 的缓存收窄到单个 namespace，而同一二进制里的另一个控制器需要集群里的全部 secret，那个控制器就看不到它们。收紧作用域之前，先审计还有谁在读这个类型。

各选项简述：

- **`Namespaces`** 限制可见范围。如果你的控制器只管理自己的 namespace，就没有理由把别人的对象留在内存里。
- **`Label` / `Field`** 成为 **watch** 本身的参数。API server 只发送匹配的对象，省下网络和内存。
- **`Transform`** 在对象落入 store 之前被调用。它是丢掉 `managedFields`、过大的 `annotations`、或你不需要的 ConfigMap 二进制 `data` 的完美位置。
- **`DefaultLabelSelector` / `DefaultNamespaces`** 在每个类型都需要同样范围时，全局应用同样的限制。

**注意：** 选择器限制的是**被缓存**的东西，而不是**存在**的东西。如果一个对象不匹配你的选择器，那在你的控制器看来，它在 `Get` 和 `List` 里都不存在。这一点坑人：有人把某一个 Secret 的标签写错了，然后花半天搞不清为什么控制器「看不到它」。

## metadata-only：当 `spec` 和 `data` 都不需要时

另一种模式：你需要知道某个对象存在，但不需要它的 `spec` 或 `data`。典型例子：一个控制器等待某个特定名字的 Secret 出现但从不读取它；一个按 `topology.kubernetes.io/zone` 标签统计 PersistentVolume 对象的控制器；一个按名字对某 namespace 里的 ConfigMap 作出反应而不关心内容的控制器。

**注意：** `PartialObjectMetadata` 按定义不给你 `spec` 或 `status` 里的任何东西——只有 `ObjectMeta`。所以你**不能**通过它按 `spec` 字段过滤（例如 PersistentVolume 的 `storageClassName` 或 Pod 的 `nodeName`）；那些字段在本地副本里并不存在。metadata-only 覆盖的一切就是 `labels`、`annotations`、`ownerReferences`、`finalizers`、`creationTimestamp` 以及 `metadata` 的其余部分。

针对这种情况有 `PartialObjectMetadata`：

```
var list metav1.PartialObjectMetadataList
// controller-runtime infers the list shape from the variable type.
list.SetGroupVersionKind(schema.GroupVersionKind{
    Group:   "",
    Version: "v1",
    Kind:    "Secret",
})
if err := r.List(ctx, &list, client.InNamespace("my-ns")); err != nil {
    return err
}
```

底下这是一个单独的 watch，向 API server 只请求 metadata。store 保存这类对象时不带 `Data`、`Spec` 或 `Status`——只有 `ObjectMeta`。对 Secret 来说，内存差异可以达到一个数量级。

## APIReader：当缓存不够用时

`mgr.GetAPIReader()` 返回一个 `client.Reader`，它绕过缓存、直接去 API server。你真正需要它的场合：

- 对某个你并不维护 informer 的资源做一次性读取。为单次操作起一个 watch 太贵。
- 在 `mgr.Start()` **之前**读，例如初始化期间。此时缓存客户端会以 `ErrCacheNotStarted` 失败而不是返回数据。
- 通过 `client.Continue` 对**大结果集做分页遍历**。缓存客户端会以显式错误拒绝 `Continue`，而 `Limit` 只被当作截断——任意 N 个对象，而不是稳定的「前 N 个」。真正要分页，你需要 `APIReader` 或自己的直连客户端。

代价是一次真实的网络请求，而且容易低估：除了往返，你还要为反序列化返回的内容付费，对一个大集合来说并不便宜。所以这个取舍没有看上去那么显然——仅仅因为不把对象留在内存里，从 API server 读并不自动更便宜。在把一次缓存读「优化」成活读之前，先测量。有一件事要彻底避免：不要构造「先查缓存，缺失就回落到 API」的逻辑。那正是缓存要保护你远离的脑裂模式。

### 完全对某个类型关掉缓存

如果你完全不需要某个类型的本地缓存——比如说，这个类型「很胖」、很少读、**list** + **watch** 的开销不值得付——你可以告诉 manager 不要缓存它。这通过 `client.Options.Cache.DisableFor` 配置：

```
mgr, err := ctrl.NewManager(cfg, ctrl.Options{
    Client: client.Options{
        Cache: &client.CacheOptions{
            DisableFor: []client.Object{
                &corev1.Secret{},
            },
        },
    },
})
```

用这个配置，Secret 的 `mgr.GetClient().Get(...)` 和 `List(...)` 直连 API server，绕过缓存。该类型不会启动 informer，也就不存在启动时的 **list**，也不会有 store 带来的常驻内存压力。这也意味着没有事件：这类对象变化时，没有任何东西会触发你的控制器。如果你需要那些触发，就把直读配上 metadata-only 的 watch。这是相对 `APIReader` 更彻底的替代方案：`APIReader` 用于零散、单个请求的场景，而 `DisableFor` 是针对该类型整体关掉缓存。

现实中的项目用到这一点：[external-secrets](https://github.com/external-secrets/external-secrets) 就有开关可以关掉 Secret 和 ConfigMap 的缓存，用 API 流量换内存。

**旁注：** 如果你完全想避免对 API server 的 watch，你可以从自己设计的事件源给控制器喂事件，绕过 **list** + **watch**。在 `controller-runtime` 里，这通过 `WatchesRawSource` / `source.Channel` 实现：你可以把控制器接到来自任何地方的事件——内部队列、kubelet、自定义 watch。小众，但当 API server 不该被触碰时，这是一个完全合法的模式。

## 良好实践

在把控制器上线到活集群之前，值得过一遍这份短清单：

- **约束缓存范围**（`Namespaces`、`Label`/`Field` 选择器），尤其是对「胖」类型：Secret、ConfigMap、Event、Pod、Node。
- **记住受限缓存会把范围之外的一切当作不存在。** 一个标签写错的对象会「消失」，而且任何地方都不报错。
- **为你不需要的重量级字段加 `Transform`**——单是 `ManagedFields` 就占掉可观的份额。
- **为每个使用 `MatchingFields` 的 `List` 加一个 `IndexField`。** 没有匹配的索引，查询不会静默降级——它会报错。
- **不要在 `EventHandler` 或 `Predicate` 里修改对象**，除非先 `DeepCopy`。对 store 的修改会静默而持久地破坏邻近的控制器。
- **让 `Reconcile` 幂等。** 即使被连续调用五次而没有真实变化，它也必须行为正确。
- **不要在 `Update` 之后立刻期待从缓存读到写后一致。** 在那段窗口里缓存是落后的。
- **当缓存无法服务某次读时**（初始化、刻意不缓存的类型），用 `APIReader`，而不是常规 client。
- **对只需要 metadata 的类型用 `PartialObjectMetadata`。** 它能省下几个 GB。
- **不要在 `mgr.Start()` 之前调用 `mgr.GetClient()`。** 缓存还没跑，读会以 `ErrCacheNotStarted` 失败而不是返回数据。当你确实需要在初始化期间读，就用 `mgr.GetAPIReader()`。
- **延后动作要用 `RequeueAfter`**，而不是 `time.Sleep`，也不要自己起 goroutine。

## 收尾

一口气说完：

- `controller-runtime` 里的缓存不是优化项，是运行模型。底下是 `Reflector` + delta 队列 + `Indexer`——正是支撑 Kubernetes 本身的那批原语。
- `r.Get` 和 `r.List` 走向内存；`Create`、`Update`、`Patch`、`Delete` 直连 API server。反馈通过 watch 流入。
- `IndexField` 加 `MatchingFields` 让缓存成为一个带倒排索引、接近完整的查询引擎。
- `Namespaces`、选择器、`PartialObjectMetadata` 和 `Transform` 是控制你实际消耗多少内存与流量的四个杠杆。
- `APIReader` 为缓存无法服务的少数读绕过缓存——但它不是陈旧性竞态的解法；见 [controller-runtime FAQ](https://github.com/kubernetes-sigs/controller-runtime/blob/820ed1a84f67c2f5c4ee4a104bc6c00faddb1384/FAQ.md#q-my-cache-might-be-stale-if-i-read-from-a-cache-how-should-i-deal-with-that)。

而那一句要记住的话是：reconciler 里的 `r.Get` 从内存读，不从 API server 读——甚至第一次也是如此。例外只有你自己主动选择的那些：`APIReader`、`Cache.DisableFor` 和 unstructured 读取。一旦这成为条件反射，控制器代码 review 里一半的问题自己就有答案了。

---

## 总结

- **把「读内存」当默认，把「读 API server」当显式选择**：默认路径（`r.Get`/`r.List`）零 I/O，只有 `APIReader`、`Cache.DisableFor` 和 unstructured 读才会落到 API server。反过来假设会同时制造性能问题和正确性问题。
- **两层队列，别搞混职责**：delta 队列（`RealFIFO`）负责「按序、不合并地告诉发生了什么」，workqueue 负责「用键去重、把十次更新塌缩成一两次调谐」。前者拿不到 dedup 不是缺陷，后者才是吸收事件洪水的地方。
- **共享对象是最隐蔽的一类 bug**：`Predicate`/`EventHandler` 里的对象与 store 是同一份，改它就是跨控制器污染；只有 `r.Get`/`r.List` 才默认 DeepCopy。review 时看到 `SetLabels`、`obj.Status.X = Y` 就该问 DeepCopy 在哪。
- **内存是被「缓存了什么」决定的，不是被「写了多少代码」决定的**：`Namespaces`、选择器、`Transform`、`PartialObjectMetadata` 四个杠杆，加上一句容易忘的副作用——选择器收窄后，不匹配的对象在 `Get`/`List` 里等同于不存在，且不会有任何报错提示你。
- 一句话：`controller-runtime` 的缓存就是 Kubernetes 自己的 list + watch 模型，读内存、写 API server、靠 watch 反馈；想清这一点，剩下的都是推论。
