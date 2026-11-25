# Xline 命令去重机制（上）：RIFL 入门

> 原文标题：Xline command deduplication mechanism (part one) — introduction to RIFL
> 原文链接：https://www.cncf.io/blog/2024/01/19/xline-command-deduplication-mechanism-part-one-introduction-to-rifl/
> 发布日期：2024-01-19

---

## 核心要点

- 在 at-least-once 语义下，Raft 的 leader 可能在「已提交、未应答」之间崩溃，客户端重试会导致同一命令被执行两次，要拿到线性一致就必须去重。
- 去重有两个时机：apply 到状态机时（依赖 `Log::get_cmd_ids`），或接收命令时（额外维护内存结构）；后者更优，因为 log compaction 会让前者失效。
- Xline 的 CURP 当前在 propose 阶段用 `CommandBoard` 里的 `IndexSet<ProposeId>` 做去重，判断开销 O(1)。
- 该方案在 madsim 测试中暴露缺陷：客户端「发起—收响应」的间隔超过 GC 周期时，`ProposeId` 已被回收，去重失效。
- RIFL 用 64 位 `client_id` + 64 位递增 `sequence_number` 标识 RPC，配合 Lease Manager、Request Tracker、Result Tracker 实现 exactly-once。
- 代价是 `checkDuplicate` 与 `processAck` 至少各含一次 O(n) 操作，且长耗时 RPC 会阻塞完成记录的回收。

## 导读

这篇是 Xline 命令去重系列的上篇，回答两个问题：为什么分布式 KV 必须去重，以及现有实现为什么不够。作者先对比「apply 时去重」与「接收时去重」两条路线，指出前者会被 log compaction 打穿、后者要付内存与 GC 的成本；再交代 CURP 目前用 `IndexSet<ProposeId>` 做到的 O(1) 方案，以及它在极端网络条件下失效的具体场景。后半篇转向 Stanford 的 RIFL 论文，拆解其组件与四种判定结果，并给出性能账：换来的是线性一致，付出的是 O(n) 与潜在的记录堆积。

---

**为什么需要命令去重？**

在一个接收外部命令的系统里，命令被执行至少一次是很常见的，我们称之为 at-least-once 语义。如果命令失败，系统通常会实现重试机制来尝试解决问题。这就带来一个问题：重复提交同一条命令会影响系统状态。

例如，要实现线性一致语义（每个用户操作看起来都是在调用与响应之间的某个时刻立即执行、且只执行一次），就必须对命令去重。在没有命令去重的 Raft 实现中，一条命令可能被执行多次。Leader 可能在提交之后、向客户端应答之前崩溃；如果客户端带着同一条命令向新的 leader 重试，这条命令就可能被执行两次。

这个问题有两种解法：一是类似 etcd 的做法，区分可重试命令与不可重试命令，对不可重试命令直接把错误结果返回给用户，不提供任何保证——尽管该命令可能已经被系统执行过。另一种是引入命令追踪机制，检查系统中已执行的命令来实现去重。当系统实现了这套去重机制，就能做到命令执行的 exactly-once 语义，从而获得更高层级的一致性保证。

etcd 的 gRPC 客户端拦截器中重试的实现：

```go
// unaryClientInterceptor returns a new retrying unary client interceptor.
//
// The default configuration of the interceptor is to not retry *at all*. This behaviour can be
// changed through options (e.g. WithMax) on creation of the interceptor or on call (through grpc.CallOptions).
func (c *Client) unaryClientInterceptor(optFuncs ...retryOption) grpc.UnaryClientInterceptor {
    intOpts := reuseOrNewWithCallOptions(defaultOptions, optFuncs)
    return func(ctx context.Context, method string, req, reply interface{}, cc *grpc.ClientConn, invoker grpc.UnaryInvoker, opts ...grpc.CallOption) error {
      ctx = withVersion(ctx)
      grpcOpts, retryOpts := filterCallOptions(opts)
      callOpts := reuseOrNewWithCallOptions(intOpts, retryOpts)
      ...
      var lastErr error
      for attempt := uint(0); attempt < callOpts.max; attempt++ {
          if err := waitRetryBackoff(ctx, attempt, callOpts); err != nil {
            return err
          }

          ...

          lastErr = invoker(ctx, method, req, reply, cc, grpcOpts...)
          if lastErr == nil {
            return nil
          }

          ...

          // Retry here
          if !isSafeRetry(c, lastErr, callOpts) {
            return lastErr
          }
      }
      return lastErr
    }
}
```

**去重在哪一个阶段完成？**

首先要理解去重的目的：阻止重复命令影响状态机。去重可以发生在两个阶段：接收命令时，以及把命令应用到状态机时。

无论用哪种方式，都需要一个数据结构来追踪「已接收」与「已执行」命令的进度，用于对来自客户端的命令去重。

在应用到状态机的阶段去重，自然要借助状态机的后端存储来检索此前已执行的命令（例如 `Log::get_cmd_ids` 可以取出日志中所有命令 ID）。这组命令 ID 就可以用来对即将应用到状态机的命令去重。

要在接收命令时去重，就必须额外维护一个数据结构，通常放在内存中以获得高效的读写。这个结构不应占用过多内存，并且可能需要垃圾回收机制。

对第一种做法而言，首要问题是日志压缩机制会让去重失效。在 Raft 系统中，实现日志压缩是为了避免日志占用过多内存。如果某条命令日志已被压缩，对重复命令的去重就不可能了。其次，重复命令在被送进状态机之前仍然要经历准备与推测执行，白白消耗 CPU。最后，访问状态机是有代价的，这种方式去重会显著影响性能。

因此，在接收命令时就去重更高效——尽早拒绝重复的命令提交。

{{< figure src="/images/posts/cncf/678-xline-command-deduplication-mechanism-part-one-introduction-to-rifl/01-dedup-timing.svg"
    caption="两种去重时机：在 apply 阶段去重要依赖状态机后端、会被 log compaction 打穿；在 propose 阶段去重则用内存结构换取 O(1) 判断。" >}}

**当前命令去重设计中的缺陷**

在 Xline 的 CURP 中，命令由外部机制实现为一个 trait。与 etcd 不同，我们不区分某些命令的重试行为，因此没有在 command trait 上定义重试特征。

目前 CURP 客户端会重试所有命令，所以 curp server 里实现了一套简单的去重机制：

`CommandBoard` 含有一个 `IndexSet<ProposeId>`，用来记录此前已执行命令的 ID。

```rust
/// Command board is a buffer to track cmd states and store notifiers for requests that need to wait for a cmd
#[derive(Debug)]
pub(super) struct CommandBoard<C: Command> {
    ...
    /// The cmd has been received before, this is used for dedup
    pub(super) sync: IndexSet<ProposeId>,
    ...
}
```

这样，我们就能在 propose 阶段以 O(1) 的开销完成去重。

```rust
pub(super) fn handle_propose(
        &self,
        cmd: Arc<C>,
    ) -> Result<((Option<ServerId>, u64), Result<bool, ProposeError>), CurpError> {
        ...
        if !self.ctx.cb.map_write(|mut cb_w| cb_w.sync.insert(id)) {
            return Ok((info, Err(ProposeError::Duplicated)));
        }
        ...
    }
```

为确保 CURP 在领导权转移期间不丢失正在执行命令的 ID，这个结构在 Speculative Pool 的恢复流程中同样会被还原。

```rust
/// Recover from all voter's spec pools
    fn recover_from_spec_pools(
        &self,
        st: &mut State,
        log: &mut Log<C>,
        spec_pools: HashMap<ServerId, Vec<PoolEntry<C>>>,
    ) {
        ...
        for cmd in recovered_cmds {
            let _ig_sync = cb_w.sync.insert(cmd.id()); // may have been inserted before
            ...
        }
    }
```

最后，为了防止 `IndexSet<ProposeId>` 占用过多内存，Xline 源码分析文章中提到的 GC 机制会定期清理这个结构。

然而在网络极端的情况下，如果客户端发起命令到收到响应之间的间隔超过了 GC 周期，`IndexSet` 中记录的 `ProposeId` 就可能已被 GC 清除。此时若客户端重试该命令，去重机制就会失效。我们在 madsim 测试中观察到了这一极端场景（由于 madsim 的时钟比真实时间快得多，这个问题被触发了），这迫使我们引入新的去重结构来解决。本文后半部分将介绍 RIFL（Reusable Infrastructure for Linearizability）的工作原理，以及它如何被应用到 CURP 中。

> 💡 **译注**：这里失败的根因不是「去重逻辑写错了」，而是「去重状态的生命周期」与「客户端的重试窗口」不匹配。GC 假设「旧 ID 对应的请求一定不会再重试」，但 RPC 超时是客户端自己判定的，服务端无法知道请求边界。RIFL 用 `client_id` 的租约把「客户端还活着、还会重试」这件事显式化，才让回收变得安全。

**RIFL 简介**

[RIFL（Reusable Infrastructure for Linearizability）](https://web.stanford.edu/~ouster/cgi-bin/papers/rifl.pdf) 是一套基础设施，目标是在大规模集群中为 RPC（远程过程调用）提供 exactly-once 语义。为与 Xline 系统的术语对齐，在本文语境下，RPC 与 Command 是同义词。

**RIFL 概览**

在 RIFL 中，每个 RPC 被分配一个唯一标识，由 64 位的 `client_id` 与在该 client 下 64 位递增的 `sequence_number` 组成。

一个系统级结构——在 RIFL 中通常是 Lease Manager 模块——负责生成 `client_id`。该模块为每个客户端分配 `client_id` 并创建对应租约，客户端必须持续续租。服务端需要检查该租约，以判断客户端是否已经崩溃。

此外，RIFL 要求对已完成的 RPC 做持久化的追踪与记录。在系统迁移过程中，这些完成记录也必须一并转移，以确保 RIFL 在迁移期间仍维持 RPC 的不重复性。此前已执行过的 RPC 会直接取回它之前的完成记录。

最后，RPC 完成记录应在客户端确认后（或客户端崩溃后）清除，从而安全地释放不再需要的存储。

**RIFL 的具体组件与功能**

以下是 RIFL 的关键组件及其对应功能：

1. Request Tracker（客户端侧）：追踪客户端发出的命令。
2. newSequenceNum()：为一个 RPC 生成递增的序列号。
3. firstIncomplete()：取出当前最小的、尚未收到 RPC 响应的序列号。
4. rpcComplete(sequenceNumber)：把给定的 sequenceNumber 标记为已收到，后续用于更新 firstIncomplete。
5. Lease Manager：统一的 Lease Manager 模块，客户端在此续租 `client_id`，服务端检查 `client_id` 租约是否过期。
6. getClientId()：客户端获取自己的 `client_id`；若不存在，则请求租约服务器创建一个。
7. checkAlive(clientId)：服务端检查给定 `client_id` 的租约是否过期，以判断客户端是否存活。
8. Result Tracker（服务端侧）：追踪已接收的命令，以及客户端已确认的进度。
9. checkDuplicate(clientId, sequenceNumber)：依据完成记录判断某个 RPC 是否为重复请求。
10. recordCompletion(clientId, sequenceNumber, completionRecord)：在返回客户端之前，把 RPC 标记为已执行并存储 completionRecord。
11. processAck(clientId, firstIncomplete)：回收该客户端所有序列号小于 firstIncomplete 的 RPC 完成记录。

{{< figure src="/images/posts/cncf/678-xline-command-deduplication-mechanism-part-one-introduction-to-rifl/03-rifl-components.svg"
    caption="RIFL 的组件分工：client_id 由 Lease Manager 统一发放，服务端靠它判断客户端存活与否，再决定完成记录能回收多少。" >}}

当服务端收到一个 RPC（`client_id`、`seq_num`、`first_incomplete`），它会用 checkDuplicate 判断该 RPC 的状态：

1. NEW：全新的 RPC，按标准逻辑处理。
2. COMPLETED：已完成的 RPC，返回完成记录。
3. IN_PROGRESS：正在执行中的 RPC，返回 IN_PROGRESS 错误。
4. STALE：已被客户端确认并回收的 RPC，返回 STALE 错误。

{{< figure src="/images/posts/cncf/678-xline-command-deduplication-mechanism-part-one-introduction-to-rifl/02-check-duplicate.svg"
    caption="同一个入口的四种判定：只有 NEW 会真正进入执行路径，其余三种都靠完成记录直接短路。" >}}

此外，服务端会用收到的 RPC 中携带的 `first_incomplete` 字段调用 processAck，回收那些已被确认的 RPC 的完成记录。最后，当一个 RPC 执行完成、在返回客户端之前，会调用 recordCompletion 把完成记录持久化，并把该 RPC 标记为 COMPLETED。

服务端还会检查该 `client_id` 的租约是否仍然有效，以判断客户端是否存活。若租约已过期，该 `client_id` 名下所有完成记录都会被回收。

**RIFL 的性能分析**

在 RIFL 架构中，一个明显的开销来自客户端、服务端与 Lease Manager 之间的通信。RIFL 论文提到，服务端可以缓存 `client_id` 租约的过期时间，只在接近过期时才向 Lease Manager 查询，从而减少网络通信。

在上述流程中，checkDuplicate 或 processAck 至少涉及一次 O(n) 复杂度的操作——要么按 sequenceNumber 顺序查重，要么在打乱的 sequenceNumber 中遍历筛选出小于 `first_incomplete` 的部分。相比此前 `IndexSet` 方案的 O(1)，RIFL 会带来一些额外开销。可以通过把 processAck 拆成独立的 RPC，通知服务端回收完成记录来优化性能。

最后，由于第一种回收机制只检查 `first_incomplete`，它可能遇到某个长时间运行的 RPC 阻塞后续 RPC 完成记录回收的情况，进而导致服务端内存占用过高。RIFL 论文建议为一个客户端设置最大 inflight RPC 数量，拒绝超出的 RPC，并考虑提前回收后续 RPC 的完成记录——而这会让 RIFL 变得更复杂。

**小结**

以上介绍了 RIFL 为 unary RPC 维持 exactly-once 语义的机制。RIFL 论文第 6 节「Implementing Transactions with RIFL」详细描述了为涉及多个对象的事务维持 exactly-once 语义的机制。不过，Xline 系统中的事务是作为单条命令发送到服务端的，因此不需要单独处理。对此感兴趣的读者可以参阅论文了解更多细节，本文不再展开。本文上半部分从命令去重的必要性讲起，讨论了 Xline 现有去重机制存在的问题；后半部分详细介绍了 RIFL 的工作原理，并给出性能分析。后续文章将继续讨论 RIFL 如何应用到 Xline 中，以及为此对 RIFL 做的必要修改与优化。

---

## 总结

- **问题定义**：at-least-once 加上客户端重试，必然产生重复命令；要线性一致，就必须在服务端识别并短路重复请求。
- **时机选择**：apply 阶段去重省内存但会被 log compaction 破坏、且多付一遍排序与推测执行的 CPU；接收阶段去重多一份内存结构，换来尽早拒绝。Xline 选后者。
- **现有实现的真实短板**：`IndexSet<ProposeId>` 的 O(1) 判断没问题，问题在 GC 周期与客户端重试窗口可能错配；madsim 把时钟加速后放大了这个窗口。
- **RIFL 的核心抽象**：把「唯一性」从「记住所有 ID」换成「一个 client 的单调序列号 + 租约」，回收依据从「时间」变成「客户端确认到哪一位」（`first_incomplete`）。
- **代价与边界**：去重判断和回收都是 O(n)，长耗时 RPC 会挡住后续记录的回收，需要用 inflight 上限兜底。Transactions 在 Xline 里作为单命令处理，不需要论文第 6 节的多对象机制。
- **一句话**：去重难的不是「比较两个 ID」，而是「确定什么时候可以忘掉它们」。
