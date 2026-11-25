# Xline 命令去重机制（二）——RIFL 的实现

> 原文标题：Xline command Deduplication Mechanism (II) — RIFL implementation
> 原文链接：https://www.cncf.io/blog/2024/05/30/xline-command-deduplication-mechanism-ii-rifl-implementation/
> 发布日期：2024-05-30
> 原文作者：DatenLord

---

## 核心要点

- RIFL（Reusable Infrastructure for Linearizability）是为 RPC 提供 Exactly-Once 语义的基础设施，Xline 把它搬进 CURP 时遇到两个协议级约束：Witness 重放阶段**不能执行 processAck**（否则 `first_incomplete=5` 会挡掉 `first_incomplete=1` 的合法重放），client_id 过期也必须推迟到命令同步到 backup 之后。
- Lease Server 直接实现在 Leader 内部，避免依赖第二个 Lease 系统；Lease Server 崩溃被等价解读为「所有 client 都崩了」，于是强制客户端放弃重试、把决定权交回用户。
- Tracker 用 `BitVecQueue`（`VecDeque<usize>` + head/tail 索引）替代 `HashSet`，在序列号紧凑时内存压缩比更好，并能批量遍历。
- 恢复要同时走日志与 Witness 恢复出的提案两条路径，只靠其中一条都会漏掉「已提交但未持久化」或「已持久化但被 compact」的部分。
- 一个硬性约束落在日志 compact 上：**不允许 compact 掉存活 client 尚未确认的任何序列号**，否则该段序列号永久不可恢复，去重会误判为新命令。
- 尚未实现的两件事：完成记录的持久化与迁移（换 leader 后能判重但拿不到上次的执行结果）、以及更细粒度的回收（避免队头阻塞）。

## 导读

这是 Xline 命令去重系列的第二篇，第一篇讲「为什么需要去重」和 RIFL 的原理，这一篇讲「在 CURP 里怎么落地」。冲突点很具体：RIFL 假设服务端是一个稳定的执行者，而 CURP 里除了 Leader 还有 Witness，Witness 会在故障恢复时重放提案，重放本身就会破坏 RIFL 那套依赖单调递增 `first_incomplete` 的假设。文章按「Lease Server → Tracker → Tracker 恢复 → 可用性」的顺序把实现拆开，每一节都指向一个在论文里没写清、只能在实现中撞上的问题。最后两节坦白列出还没做完的部分：完成记录没有持久化、GC 机制还有队头阻塞。这类「实现踩坑记」比原理介绍更有参考价值。

---

在[上一篇文章](https://www.cncf.io/blog/2024/05/02/early-explorations-and-practices-of-xline-a-stateful-application-managed-by-karmada/)里，我们从「为什么需要命令去重机制」出发，介绍了去重的必要性以及 Xline 现有去重机制的一些问题，并讲解了 RIFL（Reusable Infrastructure for Linearizability）的工作原理，也分析了它的性能。本文将在其基础上进一步深入说明。

## **在 CURP 中实现 RIFL 的问题**

RIFL 的定位是作为一项系统基础设施，为 RPC 提供 exactly-once 语义，它天然可以应用到 CURP 系统中。在 CURP 论文里，RIFL 被多次提及，也提到了迁移到 CURP 时需要对 RIFL 做的一些改动。

没读过此前 Xline 源码分析的读者，建议先阅读并理解 CURP 的原理。

在 CURP 论文的 §C.1 Modifications to RIFL 一节中，描述了以下两处改动：

第一，由于 witness 的重放机制，任何命令都可能被新的 master 重复接受。如果我们依赖 RIFL 提供的去重机制，重放命令的乱序排列可能导致较晚的确认（ack）拒绝了较早命令的重放。举例来说，Cmd(first_incomplete=5)、Cmd(first_incomplete=1)，如果按 5 -> 1 的顺序重放，那么 1 会被忽略。所以在 witness 重放阶段，不执行 processAck。

第二，在 RIFL 中，当 client_id 因客户端崩溃而过期时，server 会清理该 client_id 下的所有完成记录；于是在 witness 重放时，属于已过期 client_id 的命令会被忽略。因此 client_id 的过期可能需要推迟，直到命令已同步到 backup server。

本文的内容，就是介绍如何在 Xline 的 CURP 系统中实现 RIFL，并解决一些相关问题。

## **Xline 中命令去重的实现**

### **Lease Server 的实现**

在 RIFL 中，LeaseManager 模块充当客户端存活状态的见证者（witness）。在 Xline 里，依赖另一个系统来提供 Lease 机制会让人困惑，而解决这个问题似乎唯一的办法就是在 Xline 内部实现 Lease Server。在三种节点角色中，Leader 是最合适的。

在实现 Lease Server 之前，我们需要先定义以下功能：

1. Client 在发送第一个提案时需要拿到自己的 client id，所以它需要向 Lease Server 注册并获取一个 client id。
2. Client 需要定期向 Lease Server 发送心跳，以保证租约在长时间内有效。
3. 当 Client 自己的 client id 过期时，它需要从 Lease Server 获取新的 client id。
4. Leader 需要判断一个提案是否过期，因此需要在 Lease Server 中检查 client id 是否过期。
5. Lease Server 应在 client id 过期时删除并回收它。

确定上述功能之后，就可以得出 Lease Server 的 RPC 定义：

```
message ClientLeaseKeepAliveRequest {  
    // The optional client_id, 0 means a grant request  
    uint64 client_id = 1;  
}  
  
message ClientLeaseKeepAliveResponse {  
    // The refreshed(generated) client_id  
    uint64 client_id = 1;  
}  
  
service Protocol {  
    ...  
    rpc ClientLeaseKeepAlive (stream ClientLeaseKeepAliveRequest)  
            returns (ClientLeaseKeepAliveResponse);  
}
```

该 RPC 的发送方是一个 stream。stream 中的所有请求都是心跳，只有第一个用于获取 client id 的请求是用来续租的。

只有当 Lease Server 发现 client id 已过期或不存在时，它才会生成新的 client id 返回给 client；否则，server 永远不会返回消息。

此外，这也解决了 RIFL 论文中描述的一个问题：RPC Server 反复向 Lease Server 检查租约情况会变成瓶颈。

> 💡 **译注**：为什么把 Lease 做成「流式 RPC 且只在异常时返回」？因为去重路径上每次 RPC 都要确认 client 没死，如果这是一次正常的一问一答，Leader 就多了一次往返延迟；把它改成双向流后，健康路径上完全没有响应帧，只有 client id 失效时才推送新 id，检查成本被摊薄成了零。

### **Tracker 的实现**

回顾 RIFL 中的一些组件，可以看到有两个组件非常相似：RequestTracker 与 ResultTracker。

客户端侧的 RequestTracker 需要生成一串连续的序列号，并记录这些序列号的接收情况，进而推动 first incomplete 前进、确认已收到的位置并发送给 server 用于恢复。

类似地，server 侧的 ResultTracker 需要记录来自某个 Client 的序列号、检查重复，并最终根据 client 传来的 first incomplete 恢复此前的所有记录。

很容易想到下面这种针对序列号序列的线性数据结构设计。

绿色表示 client/server 收到了来自 server/client 的返回/请求。

红色表示 client/server 尚未收到来自 server/client 的返回/请求。

First incomplete 是第一个没有收到 RPC 的序列号。由于 first incomplete 是由客户端推进、再同步到服务端的，服务端的 first incomplete 通常略微滞后（如上图中的虚线所示）。

考虑到每个格子只有「绿」和「红」两种颜色，这种数据结构设计的最优实现是用 bitvec（位图），既能省下大量内存开销，遍历时还可以批量加速。

具体的数据结构如下：

```
/// Layout:  
///  
/// `010000000101_110111011111_000001000000000`  
///  ^        ^                ^    ^  
///  |        |________________|____|  
///  |________|         len    |____|  
///     head                    tail  
#[derive(Debug, Clone)]  
struct BitVecQueue {  
    /// Bits store  
    store: VecDeque<usize>,  
    /// Head length indicator  
    head: usize,  
    /// Tail length indicator  
    tail: usize,  
}  
  
/// Track sequence number for commands  
#[derive(Debug, Default, Clone)]  
pub(super) struct Tracker {  
    /// First incomplete seq num, it will be advanced by client  
    first_incomplete: u64,  
    /// inflight seq nums proposed by the client, each bit  
    /// represent the received status starting from `first_incomplete`.  
    /// `BitVecQueue` has a better memory compression ratio than `HashSet`  
    /// if the requested seq_num is very compact.  
    inflight: BitVecQueue,  
}
```

{{< figure src="/images/posts/cncf/833-xline-command-deduplication-mechanism-ii-rifl-implementation/01-rifl-loop.svg"
    caption="一轮交互里四个组件的分工：Client Tracker 生成并推进序列号，Leader Tracker 判重并保存完成记录，Lease Server 判定 client 是否还活着，Witness 的 Speculative Pool 在恢复阶段补回未持久化的提案。" >}}

### **Tracker 的恢复**

上面这些核心组件正常工作时，一切看起来都很好；但如果出了问题，还会一样好吗？

比如，如果发生了 leadership transfer，新 leader 拿不到旧 leader tracker 里的信息，会怎样？显然这会成为问题：为了性能，我们并不是每次去重都访问状态机，而是维护一套基于内存的 tracker，那就必须考虑在系统迁移期间这个数据结构如何恢复。

RIFL 论文并没有详细描述如何实现 tracker 恢复，这是我们在实现中遇到的一个具体问题；RIFL 作为一种通用机制也没有讨论这种情况。不过，RIFL 论文确实提到了完成记录需要被持久化：

> 为了实现 exactly-once 语义，RIFL 必须解决四个整体问题：RPC 标识、完成记录的持久性、重试会合（retry rendezvous）以及垃圾回收。

此外，论文建议把完成记录与操作对象存储在一起。

> RIFL 用同一条原则来处理迁移与分布式操作。每个操作都与底层系统中某个特定对象相关联，完成记录就存放在该对象所存储的位置。

如果我们可以从操作对象或完成记录中恢复 tracker，就能避免因 tracker 丢失而造成的误判。

第一个问题是完成记录存在哪里。答案是日志——日志由系统中的每个节点同步，并应用到各自的状态机。

不过 CURP 系统有一些不同：Witness 节点也会存储提案，完成记录也可以来自这些提案。在 CURP 系统的恢复阶段，我们可以从 Witness 恢复出的提案中恢复 tracker。例如，当我们收到 Cmd(client_id=1, first_incomplete=5) 时，就可以把 id 为 1 的 client 的 ResultTracker 更新为 5（注意：恢复阶段不要执行 processAck，否则后续 first_incomplete 小于 5 的命令会被过滤掉）。基于这一机制，我们不必担心提前提交的提案因为尚未持久化而无法恢复完成记录。

在我们的实现中，我们把上述两种场景结合起来：从日志恢复，以及从恢复出的命令恢复。这样我们才能确定 tracker 已被完整恢复。

**真的完整恢复了吗？**

这张图把一个客户端发出的序列号分成三段，tracker 恢复的目标是「客户端向服务端确认已完成的位置」以及「客户端所有在途的序列号」。

在这三段中，第一段无法恢复。如果客户端已经确认过，说明它已经把结果返回给用户，那么客户端不太可能重试这条命令。它此前可能重试过，网络里延迟很久的重试请求也不会到达新 leader。

第三段可以从 Witness 的 Speculative Pool 恢复。

对于第二段，默认读日志可能无法恢复全部内容，而且在日志 compact 机制下，我们无法预知被 compact 的位置是否落在第一段里。为了彻底解决这个问题，我们需要给日志 compact 加一条限制：**不允许 compact 掉存活客户端尚未确认的任何序列号之后的条目。**

{{< figure src="/images/posts/cncf/833-xline-command-deduplication-mechanism-ii-rifl-implementation/02-tracker-segments.svg"
    caption="客户端的序列号分成已确认段、未确认段、在途段三截：中间那段既可能被 compact 掉、又还没进 Witness，所以必须靠限制 compact 边界来保住可恢复性。" >}}

### **Lease Server 的可用性问题**

前面提到，为了避免 Xline 依赖另一个 Lease 系统，我们把 Lease Server 实现在 Leader 上。既然 Leader 上的 tracker 面临可用性问题，Lease Server 是否天生也有可用性问题？

其实不会 :D。换个角度想：Lease Server 是所有客户端存活状态的见证者，如果 Lease Server 崩了，我们不认为 Lease Server 崩了，而认为所有客户端都崩了，从而强制所有客户端放弃重试，把情况反馈给用户，让用户决定是否重试。

既然我们已经有 tracker 恢复，那么恢复过程中得到的 client id 就可以用来恢复租约，从而完成 Lease Server 的恢复。

## **RIFL 中我们还没做的事**

### **完成记录的持久化**

RIFL 要求完成记录随系统一起持久化和迁移，这样即使在新系统里，也能检查重复并把此前的执行结果返回给用户。

我们还没有实现完成记录的持久化与迁移。如果要做，就需要把命令的执行结果存进对应的日志条目里，而这对「反复 seek 并插入执行结果」的日志数据结构并不友好。

因此，在 leadership 变更之后，新 leader 能检查出重复命令，却拿不到之前的完成记录。

我们可以考虑优化日志数据结构，以实现完成记录的持久化与迁移。

### **回收机制的优化**

回头看前面的图，你可能很敏锐地意识到这个结构有个缺陷：队头阻塞（head-of-line blocking）。

HTTP 协议最早的实现就已经解决了这个问题：[多路复用](https://en.wikipedia.org/wiki/Multiplexing)。

但 RIFL 的作者们似乎并不想蹚这趟浑水。

垃圾回收机制可以采用更细粒度的做法：允许删除较新序列号的信息，同时保留尚未完成的较旧序列号的信息。然而，**我们担心这会引入额外的复杂度、进而影响 RPC 的延迟**；因此我们把这种做法推迟，直到有证据表明它确实有必要。

其实这并不是一个严重的问题。与 HTTP pipelining 不同，收不到返回并不影响后续请求的发送（如上图所示），这可能造成已在服务端处理完的命令结果无法及时回收，占用过多内存。RIFL 作者提到可以加一个上限（论文中为 512）来解决这个问题，但考虑到这个问题并非不可逾越，应当还需要进一步优化。

### **去重场景下部分结构的优化**

RIFL 不仅可以作为 RPC 去重机制，还可以用来优化 Xline 中的一些结构。

事实上，去重这个想法正是源于我们发现：Xline 现有部分组件的定时 GC 机制可能导致正确性问题，而这些问题的触发条件在 madsim 测试环境中被放大了，这迫使我们重新提出一套新的方法来解决这些问题。

目前 Xline 后端的 GC 任务包括 Speculative Pool GC 与 Command Board GC。结合去重机制，我们可以把这两个定时间隔替换为「客户端确认之后再主动 GC」，从而避免不够保守的主动 GC 引发正确性问题。

### **Speculative Pool GC 的优化**

在回收 Speculative Pool 中剩余命令时，我们可以把原先不保守的定时 GC 改成主动向 Leader 请求回收，而 Leader 可以借助 RIFL 机制在一定程度上判断某条命令是否已被提交。

如果 RIFL 机制判定该命令已被确认，那么它一定已经被提交。对于已经提交给客户端、但客户端尚未确认的命令，RIFL 无法立刻判定其已提交，所以需要等待一段时间；当客户端确认这些命令后，Leader 才可以请求回收。当客户端确认命令时，leader 可以检查该命令是否已提交。如果客户端在这期间崩溃，leader 也可以借助 Lease Manager 判定该客户端已经退出，那么该客户端所有在途命令都将失效，我们就可以安全地清理这个 client id 下的所有命令。

### **CommandBoard GC 的优化**

类似地，CommandBoard 也有一个 GC 定时任务，这个 GC 任务在极端情况下可能导致回收掉客户端还没来得及收到的完成记录。借助 RIFL 机制，我们可以用「客户端确认之后的 GC」替代定时 GC，从而保证客户端一定已收到完成记录。

## **小结**

在 Xline 的 CURP 系统中，本文讨论了如何把 RIFL（Reusable Infrastructure for Linearizability）实现为一项为 RPC 提供 Exactly-Once 语义的基础设施，以及相关问题的解决方案。主要包括 Lease Server 的设计、Tracker 的构想、优化与可靠恢复，以及去重场景下后台 GC Task 的结构优化。此后，去重机制还将进一步完善完成记录的持久化与回收机制的优化，为 Exactly-Once 语义提供更完整的保证，并降低性能开销。

---

## 总结

- **CURP 与 RIFL 的冲突集中在重放语义上**。RIFL 假设 `first_incomplete` 单调前进，而 Witness 重放会让新旧提案乱序到达；解法是重放阶段跳过 `processAck`，只在正常路径推进。
- **把 Lease Server 塞进 Leader 是一种「反向归因」**。Leader 挂掉时不去试图拯救租约，而是宣布所有 client 都失效，让客户端放弃重试、把决定权交回用户——牺牲可用性换正确性的典型取舍。
- **Tracker 用位图而非哈希表的理由是可预测性**。序列号天然连续，`BitVecQueue` 的 head/tail 双索引让「推进 first_incomplete、删掉已确认前缀」都是 O(1)，也避免了 `HashSet` 的稀疏开销。
- **恢复要靠两条路径交叉验证**：日志（保证已持久化部分）+ Witness 恢复出的提案（保证提交但未持久化部分）。只靠其中一条都会漏。
- **`compact` 边界是正确性约束而非性能调优**：一旦 compact 越过存活客户端的未确认位置，那部分序列号就永久不可恢复，去重会误判为新命令。
- 遗留的两处缺口——完成记录未持久化、GC 存在队头阻塞——都不是「实现细节」，而是会影响 leadership 切换后语义完整性的真实问题。
