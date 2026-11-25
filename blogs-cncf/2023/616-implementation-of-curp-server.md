# CURP Server 的实现：前端 CurpNode、后端 RawCurp，以及一条命令在快慢两条路上的旅程

> 原文标题：Implementation of CURP Server
> 原文链接：https://www.cncf.io/blog/2023/11/27/implementation-of-curp-server/
> 发布日期：2023-11-27
> 原文作者：DatenLord

---

## 核心要点

- Xline 的 `curp` 是一个独立 crate，内部按 `client.rs` / `server/` / `rpc/` / `storage/` 分层，服务定义只有 6 个 RPC：`Propose`、`WaitSynced`、`AppendEntries`、`Vote`、`FetchLeader`、`InstallSnapshot`。
- 架构上把同步与异步代码硬切开：前端 `CurpNode` 收 RPC 并持有 `spec_pool`（快路径的 witness）与 `cmd_board`（执行结果），后端 `RawCurp` 跑协议。
- 快路径的成功判据不是 `f+1` 而是 **superquorum（约 3/4 节点）**，即超过 `f + f/2 + 1`。差这一点会让 leader 恢复时出现「失败请求反而占多数」的错误。
- 引入 `prepare` 阶段解决 MVCC 版本号乱序：`prepare` 串行且永远排在 `execute` 之前，把 revision 计算从 `after_sync` 提前，于是无冲突命令可以乱序并发执行而不破坏版本顺序。
- 冲突判定只看两命令的 key 是否有交集；加上 `Command`、`CommandExecutor`、`ConflictCheck` 三个 trait，Curp 只关心「是否冲突」和「如何执行」，两者解耦。
- 慢路径回退到 Raft，延迟与 Raft 相同（2 RTT）；快路径无冲突时不落日志、不复制，在 `execute` 阶段就拿到结果。

## 导读

这是 DatenLord 关于 CURP 协议的第二篇，上一篇讲协议本身，这一篇钻进 Xline 的实现里：代码怎么分目录、`CurpNode` 与 `RawCurp` 为什么必须分开、服务与 trait 各自管什么、一条 `PUT` 请求在快路径和慢路径上分别经过哪些队列和 worker。最有价值的两个地方，一是 `prepare` 阶段为什么存在（MVCC 版本号顺序），二是快路径为什么需要 3/4 而不是半数以上节点——这两个点都不是「设计偏好」，而是不这么做就会出正确性 bug。读完之后，你应该能解释清楚 `spec_pool`、`cmd_board`、`conflict_checked_channel`、`cmd_worker` 这四个东西各自的位置与职责。

---

在上一篇文章 *An Introduction to the CURP Protocol* 中，我们对 CURP 协议做了初步介绍。现在我们接着上次停下的地方，深入 CURP Server 的内部实现。

## Curp crate 的源码组织

先聚焦 `curp` 共识模块。`curp` 是 Xline 中一个独立的 crate，源码全部放在 `curp` 目录下，结构如下：

- `curp/proto`：存放与 CURP 协议相关的 RPC 接口和消息定义。
- `curp/tla+`：存放 CURP 协议 TLA+ 规约相关内容。
- `curp/tests`：集成测试。
- `curp/src`：CURP 协议的主要实现代码，可再分为：
  - `client.rs`：CURP 客户端实现。
  - `cmd.rs`：定义与外部模块交互所需的关键 trait。
  - `log_entry.rs`：状态机日志条目。
  - `rpc/`：CURP server 对 rpc 方法的实现。
  - `server/`：CURP server 端实现，包含：
    - 关键数据结构定义：`cmd_board.rs`、`spec_pool.rs`。
    - 关键后台任务：`cmd_worker/`、`gc.rs`。
    - CURP server 的前端与后端实现：`curp_node.rs`、`raw_curp/`。
  - `storage/`：持久层的接口定义，用于与存储层交互。

## Curp Server 的架构与任务划分

了解了 Curp Server 提供的 rpc 服务与对应 trait 之后，我们来看看 Curp Server 的架构与启动流程。

从架构上，整个 Curp Server 可以分成前端的 `CurpNode` 和后端的 `RawCurp`。这样设计的首要目的是把同步代码和异步代码分开。关于 Rust 异步代码：

1. 对于 tokio spawn 出来的任务，编译器本身并不知道任务会跑多久，因此强制要求所有任务都具备 `'static` 生命周期。这经常逼着我们去 clone 某些引用型数据结构。
2. 像 `MutexGuard` 这类非 `Send` 变量，禁止跨 `.await` 语句存活。同步与异步代码混写时，就不得不在 `await` 之前手动释放这个 `MutexGuard`，要么放进一个块里，要么显式 `drop`。这会带来嵌套的代码结构，可读性变差。

把 `CurpNode`（处理同步请求）和 `RawCurp`（处理异步请求）分开之后，代码边界更清晰，可读性也随之提升。

关于如何在 Rust 项目里优雅地组织异步代码，可以参考另一篇文章：[How to Gracefully Organize Asynchronous Code in Rust Projects](https://www.cncf.io/blog/2023/04/03/how-to-elegantly-organize-async-rust-code/)。

`CurpNode` 结构内部有 `spec_pool` 与 `cmd_board`。`spec_pool` 对应 CURP 论文中的 witness 结构，负责保存快路径上已执行的命令；`cmd_board` 则保存命令的执行结果。`CurpNode` 可以在 `cmd_board` 上注册监听器：一旦 `RawCurp` 后端异步完成命令执行，结果会被插入 `cmd_board`，并通过监听器通知 `CurpNode`，由它把命令执行结果返回给用户。`RawCurp` 收到来自 `CurpNode` 的请求后，会把命令插入冲突检测队列 `conflict_checked_channel`。

正如名字所示，`conflict_checked_channel` 本质上是一个 mpmc channel，能够并发地从 `CurpNode` 接收 cmd，并动态维护不同 cmd 之间的冲突关系，从而保证 command worker 从该 channel 取到的命令总是与当前正在执行的命令**不**冲突。command worker 是命令的执行实体：`conflict_checked_channel` 关注命令之间的关系，command worker 关注如何执行命令。command worker 完成命令并拿到结果后，把结果插入 `cmd_board`，触发监听器，通知 `CurpNode` 命令执行结束。

下图是这四个角色的位置与数据流向：

{{< figure src="/images/posts/cncf/616-implementation-of-curp-server/01-architecture.svg"
    caption="CURP Server 的前后端分层：CurpNode 收 RPC 并持有 spec_pool / cmd_board，RawCurp 负责冲突判定与日志复制，命令经 conflict_checked_channel 交给 cmd_worker，结果回写 cmd_board 后唤醒 CurpNode。" >}}

> 💡 **译注**：为什么要费劲把 `CurpNode` 和 `RawCurp` 拆成两层？核心不是「分层好看」，而是 Rust 的 `Send` 与 `'static` 约束会顺着 `.await` 传染。只要同步代码（持有 `MutexGuard`）与异步代码（`await`）出现在同一个函数里，编译器就会拒绝，人只能靠加块作用域或提前 `drop` 来绕，代码越写越深。把同步那段关在 `CurpNode` 里、异步那段关在 `RawCurp` 里，两边各自满足自己的约束，边界处的交接退化成「投一个 channel、回一个结果」，代价是最多加一次跨任务通知。这个取舍在其它 Rust 存储/共识项目里也很常见。

## Curp Server 如何与业务 Server 交互

从前面提到的架构图可以看到，Curp 共识模块提供了一个 Curp Server，对外提供 rpc 服务。在 Xline 中，业务 Server 通过 rpc 调用向 Curp Server 发请求；Curp Server 处理完请求后，通过对应的 trait 通知业务 Server。

## 服务定义

先看 Curp Server 定义了哪些服务：

```
service Protocol {  
    rpc Propose (ProposeRequest) returns (ProposeResponse);  
    rpc WaitSynced (WaitSyncedRequest) returns (WaitSyncedResponse);  
    rpc AppendEntries (AppendEntriesRequest) returns (AppendEntriesResponse);  
    rpc Vote (VoteRequest) returns (VoteResponse);  
    rpc FetchLeader (FetchLeaderRequest) returns (FetchLeaderResponse);  
    rpc InstallSnapshot (stream InstallSnapshotRequest) returns (InstallSnapshotResponse);  
}
```

这些服务的用途是：

- **Propose**：向 Curp 集群发起一个提案请求。
- **WaitSynced**：等待 Curp 集群完成请求的 after-sync 阶段。
- **AppendEntries**：向 Curp 集群发起追加状态机日志的请求。
- **Vote**：当某个 Curp Server 发起选举时，它把角色切换为 Candidate，并用这个接口向其它 Curp Server 发送投票请求。若收到多数派的肯定回复，则成为 leader；否则退回 follower。
- **FetchLeader**：获取 Curp 集群当前的 leader 节点。
- **InstallSnapshot**：如果某个 Curp Server 的状态机日志严重落后于 leader，它可以通过这个接口向 leader 请求快照，以追平 leader 的状态机日志。

除 `Propose` 与 `FetchLeader` 之外，其余服务主要供 Curp Server 内部使用。业务 Server 通过 `FetchLeader` 拿到当前 leader 信息，并通过 `Propose` 向 Curp 集群发起提案。

## 接口定义

接着看 Curp 模块定义了哪些 trait。从设计角度看，Curp 中定义的 trait 可以分为两类：

1. **命令相关**：Curp 模块对某个命令达成共识后，通过相关 trait 通知业务 Server 执行对应命令。
2. **角色相关**：Curp 节点的角色发生变化时，通过相关 trait 通知对应的业务组件（例如 `Lessor`、`Compactor`）。

### 命令相关的 trait

Curp 模块中与命令相关的 trait 主要有 `Command`、`ConflictCheck` 和 `CommandExecutor`。先看 `Command` 与 `ConflictCheck` 的定义：

```
pub trait ConflictCheck {  
    fn is_conflict(&self, other: &Self) -> bool;  
}  
  
#[async_trait]  
pub trait Command{  
    /// omit some code...  
  
    #[inline]  
    fn prepare<E>(&self, e: &E, index: LogIndex) -> Result<Self::PR, E::Error>  
    where  
        E: CommandExecutor<Self> + Send + Sync,  
    {  
        <E as CommandExecutor<Self>>::prepare(e, self, index)  
    }  
  
    #[inline]  
    async fn execute<E>(&self, e: &E, index: LogIndex) -> Result<Self::ER, E::Error>  
    where  
        E: CommandExecutor<Self> + Send + Sync,  
    {  
        <E as CommandExecutor<Self>>::execute(e, self, index).await  
    }  
  
    #[inline]  
    async fn after_sync<E>(  
        &self,  
        e: &E,  
        index: LogIndex,  
        prepare_res: Self::PR,  
    ) -> Result<Self::ASR, E::Error>  
    where  
        E: CommandExecutor<Self> + Send + Sync,  
    {  
        <E as CommandExecutor<Self>>::after_sync(e, self, index, prepare_res).await  
    }  
}
```

`Command` trait 描述一个可被业务 Server 执行的命令实体。`ConflictCheck` 检测多个命令之间是否存在冲突。冲突的判据是：两个不同命令的 key 是否取到交集。

`Command` 定义了四个关联类型（`K`、`PR`、`ER`、`ASR`）。`K` 表示命令对应的 Key；`ER` 与 `ASR` 分别是命令在 Curp 协议的 `execute` 与 `after_sync` 阶段产生的结果。那 `PR` 是什么？`PR` 表示命令在 `prepare` 阶段的结果。

要解释为什么需要 `prepare` 阶段，看一个例子。Xline 用 MVCC 机制做键值对的多版本管理，每个 key 都会被分配一个 revision。如果客户端连续向 Xline 发送两条命令：`PUT A=1` 和 `PUT B=1`（记为 cmd1 与 cmd2），期望的 revision 分别是 3 和 4，Xline 可以并发地乱序执行这两条互不冲突的命令。若 cmd2 比 cmd1 先完成，revision 顺序就可能颠倒，从而出错。

为解决这个问题，`Command` 里引入了 `prepare` 阶段。Curp 保证 `prepare` 阶段的执行是串行的，且总是先于 `execute` 阶段。通过把 revision 计算从 `after_sync` 阶段提前到 `prepare` 阶段，Xline 既能保证 revision 顺序与用户请求到达 Xline 的顺序一致，又能让无冲突命令乱序并发执行。

> 💡 **译注**：MVCC 的 revision 是一种「全局单调递增的序号」，它一旦发出去就必须与用户请求的先后顺序一致，否则客户端会读到「后写的版本号更小」这种自相矛盾的结果。但并发执行又要求不把顺序锁死。`prepare` 阶段正是这个矛盾的解法：它被要求串行执行，且只产出后续要用的中间结果（这里就是 revision），把「排序」和「干活」拆开——排序必须串行，干活可以并发。读 MVCC 存储引擎的实现时这种情况很常见：序号分配和执行本身必须是两件事。

接着看 `CommandExecutor` 的 trait 定义：

```
#[async_trait]  
pub trait CommandExecutor<C: Command>{  
    fn prepare(&self, cmd: &C, index: LogIndex) -> Result<C::PR>;  
  
    async fn execute(&self, cmd: &C, index: LogIndex) -> Result<C::ER>;  
  
    async fn after_sync(  
        &self,  
        cmd: &C,  
        index: LogIndex,  
        prepare_res: C::PR,  
    ) -> Result<C::ASR>;  
  
    /// omit some code ...  
}
```

`CommandExecutor` 描述命令的执行实体。Curp 模块通过它通知业务 Server 执行相关命令。

这三个 trait 的关系是：`ConflictCheck` 描述两个不同命令之间的关系；Curp Server 只关心命令**是否冲突**，不关心命令**如何执行**。`CommandExecutor` 描述命令如何执行，不关心命令彼此之间的关系。它们的依赖链是 `CommandExecutor ←> Command → ConflictCheck`。

### 角色变更相关的 trait

Curp 中与角色相关的 trait 是 `RoleChange`：

```
/// Callback when the leadership changes  
pub trait RoleChange {  
    /// The `on_election_win` will be invoked when the current server win the election.  
    /// It means that the current server's role will change from Candidate to Leader.  
    fn on_election_win(&self);  
  
    /// The `on_calibrate` will be invoked when the current server has been calibrated.  
    /// It means that the current server's role will change from Leader to Follower.  
    fn on_calibrate(&self);  
}
```

在 Xline 的 Curp 模块里，协议后端用的是 Raft 协议。所谓后端，是指当出现冲突时，Curp 模块会自动回退到 Raft 协议。在这种情况下，达成共识的延迟与 Raft 协议相同，都是 2 RTT。众所周知，最初的 Raft 论文为 Raft 集群中的节点定义了三种角色：Leader、Follower、Candidate，它们的转换关系如下：

节点初始是 Follower。如果在 `election_timeout` 内没有收到当前集群 Leader 的任何消息（包括心跳或 `AppendEntries` 请求），它就发起选举操作、转为 Candidate。若赢得选举则成为 Leader，否则退回 Follower。如果发生网络分区，可能出现两个 Leader；一旦网络分区恢复，term 较小的 Leader 在收到 term 较大的 Leader 的任意消息后会进行校准（calibrate），更新自己的 term 并转为 Follower。

Xline 为什么需要定义 `RoleChange` 这样的 trait？在一些 Xline 业务场景中，`LeaseServer`、`LeaseStore` 这类组件在 Leader 节点与非 Leader 节点上执行的操作不同。因此节点角色变化时，需要通知对应组件。目前 Lease 相关组件只区分 Leader 与非 Leader，所以定义的 callback 只覆盖 `election_win` 与 `calibrate` 两个事件。若将来业务需要更细粒度的角色区分，会补充更多 callback 方法来覆盖这些需求。

## Curp Server 如何处理请求

假设有两条 PutRequest：`PUT A=1` 和 `PUT A=2`，看看 curp server 如何处理这两个冲突的请求。如前所述，用户需要通过 Curp Client 的 `propose` 方法向 Curp Server 发起提案。先看 `propose` 的伪代码实现：

```
/// Propose the request to servers  
#[inline]  
pub async fn propose(&self, cmd: C) -> Result<C::ER, ProposeError> {  
    // create two futures  
    let fast_round = self.fast_round(cmd);   
    let slow_round = self.slow_round(cmd);  
      
    // Wait for the fast and slow round at the same time  
    match which_one_complete_first(fast_round, slow_round).await {  
        fast_round returns fast_result => {  
            let (fast_er, success) = fast_result?;  
            if success {  
                Ok(fast_er.unwrap())  
            } else {  
                let (_asr, er) = wait for slow_round to finish;  
                Ok(er)  
            }  
        }  
      slow_round returns slow_result => match slow_result {  
            Ok((_asr, er)) => Ok(er),  
            Err(e) => {  
                if let Ok((Some(er), true)) = wait for fast_round to finish {  
                    return Ok(er);  
                }  
                Err(e)  
            }  
        },  
    }  
}
```

如代码所示，Client 调用 `propose` 时会同时启动两个不同的 future，即 `fast_round` 与 `slow_round`，分别对应 Curp 协议的快路径与慢路径；然后等待其中一个 future 完成。显然，第一条请求到达时不会与其它请求冲突，因此可以认为这条请求会在 fast round 中被处理完。先看 `fast_round` 的实现。

### Curp 共识流程——Fast Round

`fast_round` 的代码定义在 `curp/src/client`，对应 Curp 协议的前端流程。

```
/// The fast round of Curp protocol  
/// It broadcasts the requests to all the curp servers.  
async fn fast_round(  
    &self,  
    cmd_arc: Arc<C>,  
) -> Result<(Option<<C as Command>::ER>, bool), ProposeError> {  
    let request = create a new ProposeRequest;  
    let mut rpcs = broadcast request to each node and put responses into a stream;  
      
    let mut ok_cnt: usize = 0;  
    let mut execute_result: Option<C::ER> = None;  
    let superquorum = superquorum(self.connects.len());  
      
    while let Some(resp_result) = rpcs.next().await {  
        let resp = match resp_result {  
            Ok(resp) => resp.into_inner(),  
            Err(e) => {  
                warn!("Propose error: {}", e);  
                continue;  
            }  
        };  
          
        update_state(resp.term, resp.leader_id);  
          
        resp.map_or_else::<C, _, _, _>(  
            |er| {  
                if let Some(er) = er {  
                    execute_result = Some(er);  
                }  
                ok_cnt += 1;  
                Ok(())  
            },  
            |err| {  
                if let ProposeError::ExecutionError(_) = err {  
                    return Err(err);  
                }  
                Ok(())  
            },  
        )??;  
        if (ok_cnt >= superquorum) && execute_result.is_some() {  
            return Ok((execute_result, true));  
        }  
    }  
    Ok((execute_result, false))  
}
```

整体上，`fast_round` 的逻辑可以分为三步：

1. 把 `Command` 包装成对应的 `ProposeRequest`。
2. 把 `ProposeRequest` 广播给 Curp 集群中的所有节点。
3. 汇总结果。若当前 `Command` 与其它命令不冲突，就能拿到成功的执行结果；若收到的成功 `ProposeResponse` 数量超过 super quorum（约为集群节点数的 3/4），则认为命令执行成功，否则失败。

有些读者可能会问：在 2f + 1 个节点的分布式集群中，Raft 或 Paxos 这类共识协议只需 f + 1 个节点返回成功响应，为什么 Curp 在快路径上需要超过 f + f/2 + 1 个节点返回成功响应？这里 f 表示集群的容错能力。要理解这个差异，不妨设想：如果 Curp 协议在快路径上也用 f + 1 作为成功判据，会发生什么。

假设 `Client_A` 向 2f + 1 个节点广播 `ProposeRequest`（记为 A），并收到 f + 1 个成功响应。这 f + 1 个节点中必然有一个 leader 节点，其余 f 个是 follower。假设包括 leader 在内的 f 个节点崩溃了，且都持有请求 A。在剩下的 f + 1 个节点中，只有一个 follower 在内存的 `spec_pool` 里保留了请求 A。随后客户端广播另一个 `ProposeRequest`（记为 B，与 A 冲突）。由于每个节点都用内存中的 `spec_pool` 判断新到的请求是否与已投机执行的请求冲突，即使 `Client_B` 拿不到成功结果，请求 B 仍会被保存到 f 个节点的 `spec_pool` 里。若 leader 节点恢复后，把各节点 `spec_pool` 中保存的所有请求重放一遍以恢复状态机（这个过程我们称为 "recover"），那么原本执行成功的请求 A 变成了少数派，而执行失败的请求 B 反而成了多数派。这会导致 leader 的恢复过程出错。

当 Curp 协议在快路径上用 f + f/2 + 1 作为成功判据时，即使包含请求 A 的 f 个节点全部崩溃，剩下的 f + 1 个节点中仍有超过半数的节点保留了该请求。这就保证了后续的冲突请求不会在数量上超过最初执行成功的请求。

回到我们的例子。Curp Server 处理请求 `PUT A=1` 时没有遇到冲突，于是它在 `fast_round` 中顺利结束。对 Leader 节点来说，请求依次经过 `CurpNode` → `RawCurp` → 冲突检测队列 `Conflict_Checked_MPMC`，最后交给 `cmd_worker` 执行。`cmd_worker` 执行完 `PUT A=1` 后，把对应结果插入 `cmd_board`，通知 `CurpNode` 向 Client 返回命令执行响应。下图描绘了 fast round 过程中的事件顺序：

{{< figure src="/images/posts/cncf/616-implementation-of-curp-server/02-fast-vs-slow.svg"
    caption="快路径与慢路径的分野：无冲突时靠 superquorum 在 execute 阶段就返回；有冲突时先落日志、回 KeyConflict，客户端转去等 WaitSynced，走完 after_sync 才返回。" >}}

### Curp 共识流程——Slow Round

当 Client 把请求 `PUT A=2` 发送给 Curp Server 时，从前面的 `propose` 方法可知，Client 会同时启动 `fast_round` 与 `slow_round` 两个 future。显然，请求 `PUT A=2` 与之前的 `PUT A=1` 明显冲突，`fast_round` 无法成功执行，于是等待 `slow_round` 完成。`slow_round` 的代码定义在 `curp/src/client`，对应 Curp 协议的后端流程，即 `wait_synced` 过程。

```
/// The slow round of Curp protocol  
async fn slow_round(  
    &self,  
    cmd: Arc<C>,  
) -> Result<(<C as Command>::ASR, <C as Command>::ER), ProposeError> {  
    loop {  
        let leader_id = self.get_leader_id().await;  
  
        let resp = match call wait_synced from leader node {  
            Ok(resp) => resp.into_inner(),  
            Err(e) => {  
                wait for retry_timeout to retry propose again;  
                continue;  
            }  
        };  
  
        match resp? {  
            SyncResult::Success { er, asr } => {  
                return Ok((asr, er));  
            }  
            SyncResult::Error(Redirect(new_leader, term)) => {  
                let new_leader = new_leader.and_then(|id| {  
                        update_state(new_leader, term)  
                    })  
                });  
                self.resend_propose(Arc::clone(&cmd), new_leader).await?; // resend the propose to the new leader  
            }  
            SyncResult::Error(Timeout) => {  
                return Err(ProposeError::SyncedError("wait sync timeout".to_owned()));  
            }  
            SyncResult::Error(e) => {  
                return Err(ProposeError::SyncedError(format!("{e:?}")));  
            }  
        }  
    }  
}
```

整体上，`slow_round` 的逻辑也可以分两步：

1. 获取集群当前的 leader，并向它发送 `WaitSyncedRequest`。
2. 等待 leader 返回 `WaitSyncedRequest` 的执行结果；若失败，则等待 `retry_timeout` 后重试。

在 Client 的 `propose` 方法中，由于 `fast_round` 判定新到的请求与之前已投机执行的请求冲突，`RawCurp` 会先把这条 `Command` 保存到状态机日志，并向集群发起 `AppendEntries` 请求。完成后，它会向客户端返回 `ProposeError::KeyConflict` 错误，等待 `slow_round` 结束。Leader 完成向集群中 Followers 的 `AppendEntries` 操作后，会执行 `apply` 把日志应用到状态机。正是在这个过程中，leader 会把这批 `Command` 送到冲突检测队列 `Conflict_Checked_MPMC`。只有在 `cmd_worker` 执行完所有与 `PUT A=2` 冲突的命令之后，`PUT A=2` 才会从冲突检测队列中弹出被执行。与 `fast_round` 不同，在 `slow_round` 过程中，命令执行完并把执行结果保存到 `cmd_board` 后不会直接返回；命令会被重新放回冲突检测队列，直到它完成 `after_sync` 操作并把对应结果保存到 `cmd_board`，此时才会返回给 `CurpNode`，最终向 Client 返回对应的 `ProposeResponse`。

## 小结（原文 Summary）

本文讨论了 Xline 中的 Curp Server 如何与业务 Server 交互。业务 Server 通过 Curp Server 预定义的 RPC 接口向 Curp Server 发起请求；Curp Server 则通过两类不同的 trait 通知业务 Server。命令相关的 trait（如 `Command`、`ConflictCheck`、`CommandExecutor`）主要负责在命令达成共识后通知业务 Server；`RoleChange` trait 主要在集群节点角色变化时通知业务 Server。

在 Xline 中，Curp Server 分为前端的 `CurpNode` 和后端 `RawCurp` 两部分。`CurpNode` 主要处理同步的 RPC 调用请求，并把请求转发给 `RawCurp` 异步执行。`RawCurp` 把命令提交到 `conflict_checked_channel`，由 command worker 负责执行；执行完成后，结果被插入 `cmd_board`，并通知 `CurpNode` 执行结果。

---

## 总结

- **分层是为了绕开 Rust 的约束，不只是审美**：`CurpNode` 管同步、`RawCurp` 管异步，换来的是两边都能写出线性、不用到处 `drop` 的代码，代价只是一次跨任务通知。
- **四个角色的职责必须分清**：`spec_pool` 存快路径已投机执行的命令（冲突判据的来源），`conflict_checked_channel` 只排「冲突关系」，`cmd_worker` 只干执行，`cmd_board` 只存结果并触发监听。
- **`prepare` 阶段解决的是顺序问题，不是性能问题**：把 MVCC revision 的分配从 `after_sync` 提前到串行的 `prepare`，才能让无冲突命令乱序并发而不破坏版本单调性。
- **快路径的 k 值不能拍脑袋降到 `f+1`**：2f+1 节点下必须超过 `f + f/2 + 1`，否则 leader 恢复时重放各节点 `spec_pool`，失败的冲突请求可能反超成功请求，导致恢复出错。
- **慢路径就是 Raft**：先 `AppendEntries` 落日志再 apply，`after_sync` 完成后才回响应，延迟 2 RTT。这意味着 CURP 的收益完全取决于「无冲突请求占比」——冲突比例一高，它就退化成一个普通 Raft 实现。
