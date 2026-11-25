# CURP 状态机引擎

> 原文标题：CURP state machine engine
> 原文链接：https://www.cncf.io/blog/2024/01/02/curp-state-machine-engine/
> 发布日期：2024-01-02

---

## 核心要点

- CURP 的冲突检测队列是一个多生产者多消费者 channel，保证任何时刻多个 receiver 都不会拿到互相冲突的命令。
- 冲突关系用 DAG 建模：顶点是命令，有向边指向后到的命令，于是「执行顺序」等价于求连通分量的拓扑序。
- 引入第二个冲突检测队列的原因有两条：`spec_pool` 只认快路径命令，且同步路径不能塞进复杂的排序计算。
- CurpServer 状态机引擎由三对 channel 加一个 filter 构成：`(send_tx, filter_rx)`、`(filter_tx, recv_rx)`、`(done_tx, done_rx)`。
- 命令状态是 `ExeState` 与 `AsState` 的笛卡尔组合，据此区分快路径（不等 after_sync）与慢路径（必须等 after_sync）。
- 依赖图用 `successors`（出度）与 `predecessor_cnt`（入度）维护，命令执行完才把后继的入度减一。

## 导读

本文是 Xline 中 CURP 实现解读系列的续篇，聚焦 `CurpServer` 内部的状态机引擎：一个冲突检测队列加一组 command worker。它要解决的问题是：快路径与慢路径的命令最终都要在 leader 上执行，如何在不破坏 CURP 对执行顺序的假设的前提下，既保证不冲突的命令能并行跑，又不让排序计算卡住同步路径。读完你会理解为什么这里需要两张「冲突表」而不是一张，以及「DAG + 入度」这套数据结构怎样把「谁可以执行」变成一个 O(1) 可判定的问题。

---

在[上一篇](https://www.cncf.io/blog/2023/11/27/implementation-of-curp-server/)代码解读文章中，我们简要说明了 Xline 的 `CurpServer` 是如何实现的。现在，让我们更深入地看看 `CurpServer` 中的一些核心数据结构，特别是 `conflict_checked_channel` 和 command worker，因为它们协作驱动着 `CurpServer` 内部状态机的状态迁移。

## 为什么需要冲突检测队列？

冲突检测队列充当一个多生产者多消费者的 channel，它的主要职责是动态维护冲突关系。它保证在任意给定时刻，所有 receiver 都不会收到互相冲突的命令。receiver 收到命令的顺序（称为「冲突顺序」）遵循以下准则：

1. 如果命令 A 与命令 B 冲突，且 A 比 B 先入队，那么 A 会先出队。B 只能在 A 执行完毕之后才能出队。
2. 如果命令 A 与命令 B 不冲突，且 A 比 B 先入队，它们会按 FIFO 顺序出队，A 先出、B 后出。

从文字上理解可能有点抽象，不过别担心，我们来看一个简单的例子：假设现在有命令 A、B、C，它们按 A、B、C 的顺序进入冲突检测队列。其中 A 与 B 冲突，而 C 与 A、B 都不冲突，那么冲突检测队列的初始状态如下：

当 A、B、C 都进入队列后，三个不同的 `cmd_worker` 会从 channel 中取命令。由于 `cmd_worker_1` 先收到了 A，B 因为与 A 冲突而留在队列中。C 没有冲突，可以被 `cmd_worker_2` 接收。B 只有在 A 执行完成并被 drop 之后才会出队，如下图所示：

{{< figure src="/images/posts/cncf/658-curp-state-machine-engine/01-conflict-dag.svg"
    caption="冲突关系的 DAG 表示：A 与 B 之间有一条指向后到者的边，B 的 predecessor_cnt 为 1，因此 worker 只能先取 A 和 C；A 执行完成后 B 的入度归零才可出队。" >}}

有些读者可能会问：`spec_pool` 的职责不就是在快路径上判断冲突吗（它对应 CURP 论文中的 “witness”）？为什么还要再引入一个冲突检测队列？主要有两个原因：

1. 每条命令，无论在快路径还是慢路径上，最终都必须由 leader 执行。因此 leader 必须在这些混合在一起的命令之间找到一个合理的执行顺序，确保执行过程不破坏 CURP 对命令执行顺序的假设。而 `spec_pool` 只保存快路径上可执行的命令，不涉及慢路径中的命令。
2. 在共识过程中，我们首先要判断某条命令是否存在于 `spec_pool` 中，这是一个同步操作。如果把复杂的冲突顺序计算塞进 `spec_pool`，很容易形成瓶颈。因此我们把「判断冲突」和「计算冲突顺序」这两件事的职责拆开：前者放在同步的 `spec_pool`，后者放在异步的冲突检测队列。

## 冲突检测队列如何工作？

要理解冲突检测队列的工作原理，我们需要回答两个问题：

1. 冲突关系应该如何建模？
2. 在冲突关系动态变化的前提下，如何快速找出所有不冲突的命令？

对于第一个问题，我们可以把所有命令看作有向无环图（DAG）中的顶点，冲突关系表示为顶点之间的有向边。假设命令 A 与命令 B 之间存在冲突（A 先到），我们可以用弧 `<A, B>` 表示这个冲突，弧的头部始终指向后到的顶点（这样就保证了图中不会出现环）。

一旦把冲突关系定义为非连通 DAG 中的边，「执行某条命令时的冲突顺序判定」就变成了「求该命令所属连通分量的拓扑序」。对每条命令，`successors` 保存与当前命令冲突的后续命令，`successors` 的长度即该顶点的出度；`predecessor_cnt` 表示入度，含义是有多少条先前命令与当前命令冲突。

回到前面 A、B、C 的例子，用 DAG 描述它们的冲突关系，就是上文那张图里的样子：A 与 B 之间一条有向边、C 自成一个连通分量。顶点是命令，边是冲突；`successors` 记录某个命令的所有后继（出边），`predecessor_cnt` 记录它前面有多少条命令与它冲突（入边）。这一区分很关键——出边告诉你「我执行完能解锁谁」，入边告诉你「我现在能不能执行」。

当 `cmd_worker` 从 channel 中取命令时，channel 只需要遍历这个 DAG 的每个连通分量，找到第一个入度为 0 的顶点。只有在该命令执行之后，channel 才会更新 B 的 `predecessor_cnt`，从而解除 A 与 B 之间的冲突。

## 状态机引擎的架构

正如本文开头提到的，冲突检测队列与 command worker 一起构成了 `CurpServer` 的状态机引擎。冲突检测队列向 command worker 提供无冲突的命令，command worker 执行这些命令，并根据执行结果更新冲突检测队列中的冲突关系。

从结构上看，`CurpServer` 的状态机引擎由三对 channel 和一个 filter 组成。这三对 channel 分别是：`(send_tx, filter_rx)`、`(filter_tx, recv_rx)` 和 `(done_tx, done_rx)`。具体结构见下图：

{{< figure src="/images/posts/cncf/658-curp-state-machine-engine/02-dataflow.svg"
    caption="状态机引擎的数据流：RawCurp 通过 send_tx 投递 CEEvent，冲突检测队列排序后经 filter 与 recv_rx 交给 command worker，执行结果再通过 done_tx/done_rx 回流以更新依赖图。" >}}

数据流方向是：`send_tx -> filter_rx -> filter -> filter_tx -> recv_rx -> done_tx -> done_rx`。

其中，由 `RawCurp` 对象持有的 `send_tx` 负责在 propose 阶段（对应 CURP 的快路径）和 applying logs 阶段（对应 CURP 的慢路径）向冲突检测队列发送相应的 `CEEvent`。冲突检测队列确定冲突顺序之后，把 `CEEvent` 转换成 `Task`，通过 `(filter_tx, recv_rx)` 投递给 command worker 执行。command worker 执行完 `Task` 后，通过 `(done_tx, done_rx)` 把结果送回冲突检测队列，并更新依赖图中的顶点信息。

**状态如何迁移**

要理解状态机的工作原理，我们需要回答下面两个问题：

1. 这个状态机提供了哪些事件与状态？
2. 哪些事件会触发状态迁移？

先看 Curp Server 状态机引擎提供的事件。

```
/// Event for command executor
enum CEEvent<C> {
    /// The cmd is ready for speculative execution
    SpecExeReady(Arc<LogEntry<C>>),
    /// The cmd is ready for after sync
    ASReady(Arc<LogEntry<C>>),
    /// omit some code...
}

/// CE task
struct Task<C: Command> {
    /// Corresponding vertex id
    vid: u64,
    /// Task type
    inner: TaskType<C>,
}

/// Task Type
enum TaskType<C: Command> {
    /// Execute a cmd
    SpecExe(Arc<LogEntry<C>>, Option<C::Error>),
    /// After sync a cmd
    AS(Arc<LogEntry<C>>, C::PR),
    /// omit some code...
}
```

从上面的描述可以看出，`CurpServer` 状态机引擎的主要事件可分为两类。一类是 `CEEvent`，它描述命令本身的信息，包括命令的来源——`SpecExeReady` 表示命令来自快路径，`ASReady` 表示命令来自慢路径。另一类是 `Task`，描述命令在依赖图中的顶点 ID 以及当前命令需要执行的操作。

`CurpServer` 的状态机引擎还定义了如下状态：

```
/// Execute state of a cmd
enum ExeState {
    /// Is ready to execute
    ExecuteReady,
    /// Executing
    Executing,
    /// Has been executed, and the result
    Executed(bool),
}

/// After sync state of a cmd
enum AsState<C: Command> {
    /// Not Synced yet
    NotSynced(Option<C::PR>),
    /// Is ready to do after sync
    AfterSyncReady(Option<C::PR>),
    /// Is doing after syncing
    AfterSyncing,
    /// Has been after synced
    AfterSynced,
}
```

这里的 `ExeState` 表示命令的执行状态，`AsState` 表示命令是否完成了 `after_sync` 阶段。`CurpServer` 用 `ExeState` 与 `AsState` 的组合来表示命令执行过程中的不同阶段。不同状态所代表的语义如下：

- `(ExecuteReady, NotSynced(None))`：表示命令已准备好进入 execute 阶段，且该命令属于快路径。此时无需等待 `after_sync` 完成即可向用户返回结果。这个状态也是状态机引擎在快路径下的初始状态。
- `(ExecuteReady, AfterSyncReady(None))`：表示命令已准备好进入 execute 阶段，属于慢路径。它需要等 `after_sync` 完成后才能向用户返回结果。这也是状态机引擎在慢路径下的初始状态。
- `(Executing, NotSynced(Some(C::PR)))`：表示命令的 `pre_execute` 执行成功，已取得 `Some(C::PR)` 形式的 `pre_execute` 执行结果，且命令已进入执行状态。
- `(Executing, NotSynced(None))`：表示命令的 `pre_execute` 阶段失败。
- `(Executed(true), NotSynced(Some(C::PR)))`：表示命令执行成功。
- `(Executed(false), NotSynced(None))`：表示快路径下的命令执行失败。
- `(Executed(true), AfterSyncReady(LogIndex, Some(C::PR)))`：表示命令已执行完毕，正在准备进入 `after_sync` 阶段。
- `(Executed(true), AfterSyncing)`：表示命令已执行完毕，当前正处于 `after_sync` 阶段。
- `(Executed(true), AfterSynced)`：表示命令执行成功，且 `after_sync` 阶段也成功。
- `(Executing, AfterSyncReady(Some(C::PR)))`：表示命令正在执行，并准备进入 `after_sync` 阶段。
- `(Executing, AfterSyncReady(None))`：表示命令的 `pre_execute` 阶段失败。
- `(Executed(false), AfterSyncReady(None))`：表示慢路径下的命令执行失败。

> 💡 **译注**：为什么要把状态拆成 `ExeState` × `AsState` 两个维度，而不是定义一个扁平的状态枚举？因为快路径与慢路径在「执行」这一维上是完全相同的代码路径，差异只发生在「是否已经 after_sync」这一维上。拆成两个正交维度后，`Executing` 与 `AfterSyncing` 可以同时为真——这正是 CURP 的关键：命令已经可以对外返回结果（快路径），但日志同步仍在后台进行，一旦 witness 发现冲突就走慢路径补齐。如果用扁平枚举，`Executing × AfterSyncing` 这类组合会被迫展开成互斥状态，代码里到处都要写「如果正在执行且同时在同步」的判断。另一个不那么显眼的好处是：`AsState` 携带 `Option<C::PR>`，把 `pre_execute` 的返回值直接挂在状态上，状态机每推进一步都自带「上一步算出了什么」，不必额外维护一张结果表。

各种状态迁移之间的关系如下图所示：

{{< figure src="/images/posts/cncf/658-curp-state-machine-engine/03-state-paths.svg"
    caption="两条路径的初始状态与失败态：快路径从 (ExecuteReady, NotSynced(None)) 起步、不等 after_sync；慢路径从 (ExecuteReady, AfterSyncReady(None)) 起步、必须等 after_sync 才返回。" >}}


## 结论

在 Xline 中，无论命令来自快路径还是慢路径，这些命令最终都会在 leader 节点上执行。显然，只依靠 `spec_pool` 来判断命令是否冲突是不够的，因为 `spec_pool` 只能判断新命令是否与当前处于 execute 阶段、但尚未经过 `after_sync` 的命令冲突，它无法动态维护命令的冲突关系。为了解决冲突关系的动态维护问题，我们引入了冲突检测队列，并结合 command worker 构建了 `CurpServer` 的状态机引擎。通过 command worker 的执行，来自不同路径（快路径与慢路径）的命令可以根据自身当前状态完成状态迁移，并向用户返回相应的结果。

## 总结

- **两张「冲突表」各司其职**：`spec_pool` 做同步的、单点的冲突判定，冲突检测队列做异步的、全局的冲突排序；拆开的动机是避免把排序计算塞进共识热路径造成瓶颈。
- **DAG 把顺序问题变成图问题**：边一律指向后到的命令，天然无环；「谁能执行」就等价于「找入度为 0 的顶点」，冲突顺序等价于连通分量的拓扑序。
- **数据流是单向闭环**：`send_tx → filter_rx → filter → filter_tx → recv_rx` 下发任务，`done_tx → done_rx` 回流结果，回流的作用是递减后继命令的 `predecessor_cnt`。
- **状态是两个正交维度的组合**：`ExeState` 管执行、`AsState` 管同步，二者组合才能表达「已可返回结果但仍在同步」这一 CURP 特有中间态。
- **易混淆点**：原文表格里的 `AfterSyncRead` 是 `AfterSyncReady` 的笔误，读代码时以定义为准。
