# 成员变更源码解读

> 原文标题：Membership change source code interpretation
> 原文链接：https://www.cncf.io/blog/2024/04/04/membership-change-source-code-interpretation/
> 发布日期：2024-04-04
> 原文作者：DatenLord

---

## 核心要点

- 直接改配置最大的风险是**同时出现两个 Leader**：节点不会在同一瞬间从 `C_old` 切到 `C_new`，两套配置可以各自凑出多数派。
- Raft 论文给出两条正解：**Joint Consensus** 引入 `C_(old, new)` 中间态，选举需要新旧两份配置同时过半；**单步变更**一次只加/删一个节点，靠「新旧多数派必然相交」保证唯一 Leader。
- Xline 目前实现的是**单步成员变更**，逻辑更简单、没有中间态，代价是复杂变更要拆成多步；Joint Consensus 在路线图上。
- 引入成员变更会破坏 Curp 前端的提交判定，因此每个外部请求新增 `cluster_version` 字段：版本不匹配的请求直接被拒绝，客户端重拉配置后重试。
- 配置变更日志**一旦写入日志就立即生效**，不必等 commit；为了支持日志被覆盖后的回滚，Xline 记录了 `FallbackContext`。
- 被移除的节点无法可靠地「自我关闭」——它可能根本收不到那条日志，于是 Xline 在 PreVote 阶段识别「候选者已被移除」并回传 `shutdown_candidate`。

## 导读

集群成员变更（membership change）是分布式共识协议里最容易被写错的一环：加一台机器看起来只是改个配置文件，但改的过程中集群可能分裂出两个 Leader。这篇文章从 Raft 论文的两套方案讲起，然后落到 Xline 的工程实现——它为什么先选了简单的单步变更、引入变更后 Curp 前端的 superquorum 判定为什么会失效、`cluster_version` 如何兜底，最后逐段解读 Leader 侧、Follower 侧、提交、新节点加入、节点移除这五处源码。读完你会知道一次 `ProposeConfChangeRequest` 在 Xline 里到底走了哪些路径，以及那些看似多余的 `FallbackContext`、`PreVote` 检查各自在防什么。

---

## 背景

在分布式系统的应用场景里，增加节点、删除节点或替换节点都是无法避免的。最简单的方案是先把集群停掉，直接改配置文件加上新节点，等流程走完再重启集群。这确实能达到目的，但问题也很明显：变更期间集群不可用，对要求高可用的系统来说这是不能接受的。手工流程还可能引入其他错误，比如降低系统的稳定性。因此，如何高效且安全地完成集群成员变更，成了分布式系统开发中的一个关键问题。对 Xline 来说，不仅要处理常规的变更流程，还要把它与 Curp 协议整合起来，确保引入集群成员变更不会导致前端协议出错。

## 动态成员变更的问题与解法

由于 Xline 用 Raft 作为后端协议，为 Xline 增加动态变更成员的能力，就必须解决 Raft 协议自身遇到的问题。Raft 协议能正常工作的一个关键前提是：任意时刻只能有一个 Leader。如果不加任何限制，直接把节点加入集群，就可能破坏这个前提，如下图所示。

由于网络延迟等原因，无法保证每个节点同时从 `C_old` 切换到 `C_new`，可能出现的后果如下图所示。

{{< figure src="/images/posts/cncf/788-membership-change-source-code-interpretation/01-two-leaders.svg"
    caption="两套配置各自满足多数派：S1 在 C_old 中拿到 2/3 选票，S5 在 C_new 中拿到 3/3 选票，于是同时出现两个 Leader。" >}}

假设此时 Server 1 和 Server 5 同时开始竞选：Server 1 拿到 Server 2 的选票，在 `C_old` 中满足多数派要求，成为 Leader；Server 5 拿到 Server 3 和 Server 4 的选票，在 `C_new` 中满足多数派要求，也成为 Leader。于是同时存在两个 Leader，一致性就被破坏了。

为了解决这个问题，Raft 的作者给出了两种方案。

1. Joint Consensus（联合共识）
2. 单步成员变更

> 💡 **译注**：这里的根因是「多数派是相对某个配置算出来的」。旧配置和新配置各自有一套成员集合，节点在切换过程中分散在两套集合里，于是两边都能凑够半数——两个 Leader 都自认为合法。所以所有成员变更方案本质上都在回答同一个问题：**变更过程中，多数派该按哪套成员算**。

## Joint Consensus

Joint Consensus 的本质是在成员变更过程中插入一个中间状态。

当 Leader 收到成员变更请求，它会创建一个 `C_(old, new)` 配置，并通过 AppendEntries 同步给 Follower。收到 `C_(old, new)` 的节点会用两份配置共同做决策，也就是说选举等操作必须同时得到 `C_old` 和 `C_new` 的同意才能成功。等 `C_(old, new)` 提交之后，Leader 再创建 `C_new` 配置并同步给 Follower。

{{< figure src="/images/posts/cncf/788-membership-change-source-code-interpretation/02-joint-consensus.svg"
    caption="Joint Consensus 的三段式：先在 C_old 上暂存 C_(old, new)，等它提交后再切到 C_new；中间阶段任何一次选举都要同时满足两份配置的多数派。" >}}

在这种场景下，集群成员变更的中间状态有几种可能：

1. `C_(old, new)` 已创建、尚未提交。这个阶段集群中可能同时存在 `C_old` 和 `C_(old, new)` 两种配置，此时任何想成为 Leader 的节点都需要 `C_old` 配置的同意，因此不会出现两个 Leader。
2. `C_(old, new)` 已提交、`C_new` 尚未创建。这个阶段 `C_old` 和 `C_(old, new)` 可能同时存在，但只有使用 `C_(old, new)` 的节点能成为 Leader：因为此时集群里大多数节点已经配置了 `C_(old, new)`，剩下还没切换的节点数量不足以选出新 Leader。
3. `C_new` 已创建、尚未提交。这个阶段集群中可能同时存在 `C_old`、`C_(old, new)`、`C_new` 三种配置。其中 `C_old` 无法选出 Leader，理由同上；`C_(old, new)` 和 `C_new` 则需要 `C_new` 的同意才能选出 Leader，因此这种情况下也不会出现两个 Leader。
4. `C_new` 提交之后，由 `C_new` 独立决策，自然不会有两位 Leader。

## 单步节点变更

除了 Joint Consensus，还有另一种安全完成集群成员变更的方式，就是单步节点变更。这种方法每次只增加或删除一个节点。在这种情况下，新旧配置的多数派必然存在重叠节点，而重叠节点只能给一个节点投票，这就保证了不会同时出现两个 Leader。复杂的变更行为需要转换成多次单步节点变更来完成。

该方案没有中间状态，一步操作即可完成变更。它的逻辑比 Joint Consensus 更简洁，没有那么多复杂的中间状态，实现起来也稍微简单一些；当然，它的功能也不如 Joint Consensus 强大。

{{< figure src="/images/posts/cncf/788-membership-change-source-code-interpretation/03-two-approaches.svg"
    caption="两种方案的取舍：Joint Consensus 功能完整但状态多；单步变更靠「多数派必然相交」这一几何性质，用更简单的实现换取了功能上的限制。" >}}

Xline 目前采用的正是单步成员变更，未来我们会加上对 Joint Consensus 的支持。

## 与 Curp 协议的整合

成员变更的主流程可以通过后端 Raft 完成，但这个过程可能打乱前端 Curp 协议的流程。正常处理时，Curp 客户端会把 Propose 请求广播给集群中所有节点，并根据「成功 propose 的数量是否大于当前集群成员的 superquorum 数量」来判断该 propose 在 Curp 中是否已经提交，而成员集合是在客户端创建时就确定下来的。引入成员变更之后就不一样了：变更之前所有成员在客户端创建时就已固定，变更之后则需要一套机制，保证客户端在使用旧配置时也能发现服务端已经换用了新配置，并用新配置重试当前请求，否则 Curp 协议可能无法正常工作。

{{< figure src="/images/posts/cncf/788-membership-change-source-code-interpretation/04-curp-cluster-version.svg"
    caption="cluster_version 的闭环：服务端用版本号拒绝旧配置的请求，客户端收到新版本后重拉成员列表并重试整条请求。" >}}

如图所示，假设 Client 向一个三节点集群广播 Propose，随后收到三个（3 个节点的 superquorum）成功响应，就认为这个 Propose 已在 Curp 中提交。而在这个 Propose 的处理过程中，集群成员发生了变更，Server 4 加入了集群。可是 4 个节点的 superquorum 是 4，这意味着刚刚在 3 节点集群中被 Curp 判定为提交的请求，在成员变更之后不再满足 Curp 的提交条件，于是可能丢失一个已经返回给 Client 的请求。

> 💡 **译注**：这类问题的要害不是「数据写没写下去」，而是「已经向客户端承诺的结果还能不能兑现」。Curp 用 superquorum 提前给客户端回包，成员一变，当初够数的那个集合就不再够数了。所以补偿手段必须是「让客户端知道自己用的配置过期了」——只修服务端没有用，客户端仍会按旧成员数去数成功响应。

为解决这个问题，我们为外部客户端发来的请求引入了一个新字段 `cluster_version`，它表示集群当前使用的配置版本，每次执行成员变更时都会修改。这样 Server 就能用该字段判断发请求的客户端是否在使用正确的配置，并直接拒绝使用了错误配置的请求。Client 检测到 `cluster_version` 不一致后，会主动从 Server 拉取当前配置，并用新配置发起新一轮请求。在上面的例子里，当 Propose 与成员变更同时发生时，Server 1、2、3 中必然有一个节点已经在用新配置，于是该节点会用另一个 `cluster_version` 拒绝这个 Propose。Client 检测到新的 `cluster_version` 后，会重新从集群拉取当前成员配置，并用新配置重试整个请求。

## 源码解读

### Leader 发起成员变更

发起成员变更的第一步是向 Leader 发送 `ProposeConfChangeRequest`，其中包含本次提案要变更的节点信息以及一些辅助字段。

Server 收到请求后，首先检查请求里的 `cluster_version` 是否与集群当前的 `cluster_version` 一致，不一致的直接拒绝，然后才进入 Server 的处理逻辑：

```rust
/// Handle `propose_conf_change` request
    pub(super) fn handle_propose_conf_change(
        &self,
        propose_id: ProposeId,
        conf_changes: Vec<ConfChange>,
    ) -> Result<(), CurpError> {
        // ...
        self.check_new_config(&conf_changes)?;
        let entry = log_w.push(st_r.term, propose_id, conf_changes.clone())?;
        debug!("{} gets new log[{}]", self.id(), entry.index);
        let (addrs, name, is_learner) = self.apply_conf_change(conf_changes);
        self.ctx
            .last_conf_change_idx
            .store(entry.index, Ordering::Release);
        let _ig = log_w.fallback_contexts.insert(
            entry.index,
            FallbackContext::new(Arc::clone(&entry), addrs, name, is_learner),
        );
        // ...
    }
```

Leader 节点在处理过程中用 `check_new_config` 方法检查该 conf change 的合法性，提前拒绝无法处理的变更，例如插入一个已存在的节点，或移除一个不存在的节点。检查通过后，它会走与普通请求相同的流程，通过共识同步给所有 Follower。除了这段相同的流程，conf change 还需要一些特殊处理：一旦插入日志就立即应用新配置，并记录用于回滚配置的上下文。这与 Raft 论文中描述的做法一致——节点拥有该日志之后不必等它提交，变更立刻生效。在 Raft 中，未提交的日志可能被覆盖，因此必须记录上下文，一旦日志被覆盖，就可以借助这份上下文回滚变更。

> 💡 **译注**：为什么「写入即生效」是安全的？因为配置变更本身也是一条日志，只有拥有该日志的节点才有资格参与投票；先应用再提交，是为了让新成员立刻能收到日志、旧成员立刻停止计票，避免出现「日志还没提交但节点已经在按新配置投票」这类中间态真空。

### Follower 处理成员变更

对 Follower 节点来说，成员变更的主要逻辑在 `handle_append_entries` 中，该方法负责处理 Leader 发来的日志，其中也包括 conf change。

```rust
pub(super) fn handle_append_entries(
        &self,
        term: u64,
        leader_id: ServerId,
        prev_log_index: LogIndex,
        prev_log_term: u64,
        entries: Vec<LogEntry<C>>,
        leader_commit: LogIndex,
    ) -> Result<u64, (u64, LogIndex)> {
        // ...
        // append log entries
        let mut log_w = self.log.write();
        let (cc_entries, fallback_indexes) = log_w
            .try_append_entries(entries, prev_log_index, prev_log_term)
            .map_err(|_ig| (term, log_w.commit_index + 1))?;
        // fallback overwritten conf change entries
        for idx in fallback_indexes.iter().sorted().rev() {
            let info = log_w.fallback_contexts.remove(idx).unwrap_or_else(|| {
                unreachable!("fall_back_infos should contain the entry need to fallback")
            });
            let EntryData::ConfChange(ref conf_change) = info.origin_entry.entry_data else {
                unreachable!("the entry in the fallback_info should be conf change entry");
            };
            let changes = conf_change.clone();
            self.fallback_conf_change(changes, info.addrs, info.name, info.is_learner);
        }
        // apply conf change entries
        for e in cc_entries {
            let EntryData::ConfChange(ref cc) = e.entry_data else {
                unreachable!("cc_entry should be conf change entry");
            };
            let (addrs, name, is_learner) = self.apply_conf_change(cc.clone());
            let _ig = log_w.fallback_contexts.insert(
                e.index,
                FallbackContext::new(Arc::clone(&e), addrs, name, is_learner),
            );
        }
        // ...
    }
```

常规日志的处理这里不再赘述。当 Follower 尝试追加 Leader 发来的日志时，它会判断当前节点上哪些是新的 conf change 日志、哪些尚未提交的 conf change 将被覆盖。接着用预先记录的上下文，按逆序回滚被覆盖的变更，并应用新的变更。应用新变更时，同样要在这里记录该变更的上下文。

### 成员变更日志的提交

```rust
async fn worker_as<C: Command, CE: CommandExecutor<C>, RC: RoleChange>(
    entry: Arc<LogEntry<C>>,
    prepare: Option<C::PR>,
    ce: &CE,
    curp: &RawCurp<C, RC>,
) -> bool {
    // ...
    let success = match entry.entry_data {
        EntryData::ConfChange(ref conf_change) => {
            // ...
            let shutdown_self =
                change.change_type() == ConfChangeType::Remove && change.node_id == id;
            // ...
            if shutdown_self {
                curp.shutdown_trigger().self_shutdown();
            }
            true
        }
        _ => // ...
    };
    ce.trigger(entry.inflight_id(), entry.index);
    success
}
```

在 conf change 提交后的 after sync 阶段，除了做一些常规操作，还需要判断已提交的 conf change 是否移除了当前节点，如果是，就要在这里关闭当前节点。一般来说只有 Leader 节点会执行到这里并提交被移除节点的日志，它自我关闭之后，剩下的节点会选出拥有最新日志的 Leader。

### 新节点加入集群

为了区分「新启动一个集群来运行」的节点和「需要加入既有集群」的新启动节点，启动时需要传入一个新参数 `InitialClusterState`。这是一个枚举类型，只有两个成员。`InitialClusterState::New` 表示本次启动的节点是新启动集群的成员之一；`InitialClusterState::Existing` 表示本次启动的是一个要加入既有集群的新节点。

```rust
let cluster_info = match *cluster_config.initial_cluster_state() {
    InitialClusterState::New => init_cluster_info,
    InitialClusterState::Existing => get_cluster_info_from_remote(
        &init_cluster_info,
        server_addr_str,
        &name,
        Duration::from_secs(3),
    )
    .await
    .ok_or_else(|| anyhow!("Failed to get cluster info from remote"))?,
    _ => unreachable!("xline only supports two initial cluster states: new, existing"),
};
```

这两种方式的本质区别在于：创建新集群时，各节点的初始集群成员是相同的，可以直接根据这份初始信息算出一个全局统一的节点 ID，从而保证每个节点的 ID 唯一；而加入既有集群时，新节点无法自行计算节点 ID，需要通过 `get_cluster_info_from_remote` 方法获取既有集群的信息，直接继承既有集群正在使用的 ID 等信息，以保证集群内 ID 与节点的对应关系。这就避免了 ID 重复，也避免了一个节点拥有多个 ID。

为了兼容 etcd 接口，新节点在启动运行之前是没有名字的。etcdctl 依据名字是否为空来判断对应节点是否已经启动。新节点启动运行并加入集群后，会向 Leader 发送 Publish Rpc，在集群中发布自己的名字。

### 节点移除

假设我们在移除节点后不关闭它，那么它会选举超时并向其余节点发送 Vote 请求，白白消耗其他节点的网络和 CPU 资源。为了解决这个问题，我们想到了两种办法。

1. 节点应用了将移除自己的新配置之后立刻关闭自己。显然这个方案不可行。因为在应用新配置的那一刻，这条日志还没有提交，仍有被覆盖的可能；如果此时就把自己关掉，一旦配置变更回滚，被移除的节点已经关闭，无法直接恢复，这不是我们想要的结果。

2. 节点提交了移除自己的日志之后立刻关闭自己。因为日志已经提交，这个方法没有上面的问题；但真正实现之后会发现，被移除的节点有时仍然无法自动关闭。因为被移除的节点可能根本没有提交新配置。假设我们要移除一个 Follower 节点，Leader 把这条移除记录加进自己的日志后立刻开始使用新配置，此时 Leader 不会再向这个 Follower 发送任何请求，这个 Follower 自然也就无法提交这条记录，于是它无法提交这条日志，也就无法关闭自己。Leader 不存在这个问题：在日志提交之前，它会临时管理一个不含自己的集群。

最直接的方法都不管用，被移除的节点究竟该如何关闭自己？假设我们这里不加关闭逻辑，会发生什么：Leader 把 conf change 日志同步给集群，新集群的所有成员都会正常处理并提交这条日志。被移除的节点在毫不知情的情况下离开了集群，也不会再收到 Leader 的心跳。这个节点随后超时，开始发起选举——我们最终决定就在这一步做文章。

```rust
pub(super) fn handle_pre_vote(
    &self,
    term: u64,
    candidate_id: ServerId,
    last_log_index: LogIndex,
    last_log_term: u64,
) -> Result<(u64, Vec<PoolEntry<C>>), Option<u64>> {
    // ...
    let contains_candidate = self.cluster().contains(candidate_id);
    let remove_candidate_is_not_committed =
        log_r
            .fallback_contexts
            .iter()
            .any(|(_, ctx)| match ctx.origin_entry.entry_data {
                EntryData::ConfChange(ref cc) => cc.iter().any(|c| {
                    matches!(c.change_type(), ConfChangeType::Remove)
                        && c.node_id == candidate_id
                }),
                _ => false,
            });
    // extra check to shutdown removed node
    if !contains_candidate && !remove_candidate_is_not_committed {
        return Err(None);
    }
    // ...
}
```

我们在 PreVote 阶段加了额外的检查逻辑：收到 pre-vote 的节点会检查候选者是否已被移除。假设候选者不在当前节点的配置中，并且可能发生的回滚操作也不会让这个节点重新加入集群，那就说明这是一个已被移除的候选者。处理该请求的节点会向这个 Follower 发送一个特殊的 `VoteResponse`，其中带有 `shutdown_candidate` 字段。候选者收到响应后判断 `shutdown_candidate` 是否为 `true`，若是则开始关闭自己，若不是则继续选举流程。

## 原文小结

这篇文章深入探讨了分布式系统中集群成员变更是如何执行的，简要介绍了两种主要方案：Joint Consensus 和单步成员变更。Joint Consensus 通过引入中间状态，保证变更过程中不会出现两个 Leader；单步集群变更则牺牲一部分功能，通过逐个变更节点来简化实现逻辑。此外，我们分析了 Xline 当前单步成员变更方案的源码，展示了 Leader 和 Follower 各自如何处理变更，以及引入集群变更后需要处理哪些新逻辑。

目前 Xline 只使用单步集群变更来处理成员变更，提供了基础的变更能力。未来我们会尝试支持 Joint Consensus，以增强 Xline 的功能。

Xline 的成员变更就介绍到这里。如果你对更多实现细节感兴趣，可以查看我们的开源仓库 <https://github.com/xline-kv/Xline>，或访问 Xline 官网了解更多：<https://xline.cloud>。

---

## 总结

- **成员变更的第一性原则**：多数派必须相对于唯一一份配置来计算。任何绕过这一点的「直接改配置」都可能产生两个 Leader，因为切换期内两套成员集合各自都能凑够半数。
- **两种方案不是新旧替代关系，而是功能与复杂度的权衡**：Joint Consensus 支持任意增删，代价是 `C_(old, new)` 中间态、双多数派判定和回滚上下文；单步变更一次只动一个节点，靠新旧配置的多数派必然相交这一性质保证安全，复杂变更拆成多步即可。Xline 先选后者，把前者留作后续增强。
- **后端修好了不代表前端就对**：Curp 的 superquorum 是在客户端创建时按当时的成员集合算的，成员一变，「已提交」的结论就可能失效。`cluster_version` 的作用是让服务端拒绝过期配置的请求，从而把客户端拉回正确配置重试。
- **配置变更「写入即生效、提交才终结」**：日志一进 raft log 就应用新配置，是为了让新成员立刻参与、旧成员立刻退出；`FallbackContext` 则用来在日志被覆盖时逆序回滚，这两件事必须成对出现。
- **被移除节点的自我关闭是个陷阱**：等提交再关闭会永远等不到（没人给它发日志），应用后立即关闭又可能在回滚时留下一个已死的节点。Xline 的做法是在 PreVote 阶段判定「候选者已被移除」，用 `shutdown_candidate` 显式通知它退出。
