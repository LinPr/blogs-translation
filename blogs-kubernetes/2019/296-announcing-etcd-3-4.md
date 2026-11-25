# etcd 3.4 发布

> 原文标题：Announcing etcd 3.4
> 原文链接：https://kubernetes.io/blog/2019/08/30/announcing-etcd-3-4/
> 发布日期：2019-08-30

---

## 核心要点

- etcd 3.4 的主题是**稳定性、性能与易运维**，核心变化有四项：pre-vote（预投票）、非投票成员 learner、存储后端并发化、全新的客户端 balancer。
- 存储后端读事务**完全并发**后，存在长读事务的场景下写吞吐提升 **70%**、P99 写延迟降低 **90%**；在 GCE 的 5000 节点 Kubernetes 规模测试里，测试初期大量 `LIST pods` 时 `POST clusterrolebindings` 的 P99 延迟降幅达 **97.4%**。
- Commit 不再阻塞读：此前即使没有待提交的写，读事务也会卡在 commit 锁上，这正是 `read-only range request ... took too long to execute` 的直接来源。
- **Pre-vote** 引入 `pre-candidate` 状态：节点先问集群「我够不够新」，只有拿到多数同意才递增 term 发起真正选举，避免抖动节点或分区回归的节点无谓地推翻健康 leader。
- **Learner** 是第四种节点状态：新成员以非投票身份加入、不计入 quorum，追平 leader 日志后才被提升，从而避免成员变更期间 quorum 扩缩带来的集群不可用。
- 新客户端 balancer 放弃维护「不健康端点列表」，改为断连即轮询下一个端点；并自带凭证 bundle，修掉了 kube-apiserver 在第一个 etcd 不可用后失去连接的多年老 bug（kubernetes#72102）。

## 导读

这是一篇版本发布公告，但技术含量集中在三处「为什么以前会坏」。文章先讲存储后端：commit 锁让读互相排队，3.4 把它拆开，于是长读不再拖垮写。再讲 Raft 投票：一次不必要的 term 递增就可能引发换主，pre-vote 把「问一句」前置。最后讲成员变更：新节点追日志会挤掉心跳，把 learner 挡在 quorum 之外就消除了这整类风险。读完你能判断升级到 3.4 对大规模集群的实际收益，以及 learner 在运维流程里该怎么用。

---

etcd 3.4 聚焦**稳定性、性能与易运维**，带来了 pre-vote、非投票成员（non-voting member）等特性，并改进了存储后端与客户端 balancer。

完整变更列表请见 [CHANGELOG](https://github.com/etcd-io/etcd/blob/master/CHANGELOG-3.4.md)。

## 更好的存储后端

etcd v3.4 针对大规模 Kubernetes 工作负载做了大量性能改进。

具体来说，即使没有任何写入，etcd 在大量并发读事务下也会出现性能问题（例如 `"read-only range request ... took too long to execute"`）。此前，存储后端对 pending 写入的 commit 操作会阻塞新到的读事务——**哪怕根本没有待提交的写**。现在 commit [不再阻塞读](https://github.com/etcd-io/etcd/pull/9296)，这改善了长时间运行的读事务的性能。

我们进一步让[后端读事务完全并发](https://github.com/etcd-io/etcd/pull/10523)。此前，进行中的长读事务会阻塞写入以及后续的读。改动之后，在存在长读事务的情况下，**写吞吐提升 70%，P99 写延迟降低 90%**。我们还带着这个改动在 GCE 上跑了 [Kubernetes 5000 节点规模测试](https://prow.k8s.io/view/gcs/kubernetes-jenkins/logs/ci-kubernetes-e2e-gce-scale-performance/1130745634945503235)，观察到了相近的改善。例如在测试刚开始、存在大量长时间运行的 `LIST pods` 时，`POST clusterrolebindings` 的 P99 延迟[降低了 97.4%](https://github.com/etcd-io/etcd/pull/10523#issuecomment-499262001)。

{{< figure src="/images/posts/kubernetes/296-announcing-etcd-3-4/03-backend-concurrency.svg"
    caption="存储后端的读写互斥：3.3 及更早，commit 期间新读事务要排队、长读反过来挡住写；3.4 让两者彻底解耦，收益直接体现在写吞吐与 P99 上。" >}}

> 💡 **译注**：这里的「commit」指的是把内存中的 pending 写成批刷到后端（BoltDB）的那一步，它要与后端读写共用同一段临界区。旧实现的问题在于**即使没有待提交的写，读事务也要经过这段与 commit 相关的同步路径**，于是并发读被无谓地串行化。在大集群里，kube-apiserver 的 `LIST` 会扫过大范围 key，单个读事务时间很长，争用因此被放大——这也解释了为什么 90% 的延迟改善出现在「长读 + 写」并存的场景，而不是纯写压测里。

lease 存储也做了更多改进。我们通过更高效地存储 lease 对象提升了 [lease 过期 / 撤销的性能](https://github.com/etcd-io/etcd/pull/9418)，并让 [lease 查找操作不再阻塞](https://github.com/etcd-io/etcd/pull/9229)当前的 lease grant/revoke 操作。此外 etcd v3.4 引入 [lease checkpoint](https://github.com/etcd-io/etcd/pull/9924) 作为实验性特性，通过共识持久化剩余的 time-to-live 值。这保证了短生命周期的 lease 对象在 leader 选举之后不会被自动续期，也避免了 TTL 相对较大时 lease 对象堆积（例如 [Kubernetes 场景里 1 小时的 TTL 从不失效](https://github.com/kubernetes/kubernetes/issues/65497)的问题）。

## 改进的 Raft 投票流程

etcd server 用 [Raft 共识算法](https://raft.github.io)做数据复制。Raft 是基于 leader 的协议：数据从 leader 复制到 follower；follower 把提案转发给 leader，由 leader 决定提交与否。一条 entry 经集群 quorum 同意后，leader 才持久化并复制它。集群成员选举出唯一 leader，其余成员都成为 follower。选出的 leader 周期性向 follower 发送心跳以维持领导地位，并期待每个 follower 回应，以便跟踪其进度。

在最简单的形式下，Raft leader 只要收到一条 term 更高的消息就会降级为 follower，而不再做任何集群范围内的健康检查。这种行为会影响集群的整体可用性。

举例来说，一个抖动（或重新加入）的成员反复进出集群并开始竞选。这个成员最终持有更高的 term，会忽略所有 term 更低的消息、并向外发送 term 更高的消息。当 leader 收到这条更高 term 的消息时，它就退回 follower。

在网络分区时，这个问题更具破坏性：分区节点一旦恢复连接，就可能触发 leader 重选。为解决这个问题，etcd Raft 通过 [pre-vote 特性](https://github.com/etcd-io/etcd/pull/9352)引入了新的节点状态 **pre-candidate**。pre-candidate 先询问其他 server：我的数据是否足够新、值得你们投票？只有拿到多数票，它才递增自己的 term 并启动选举。这个额外阶段总体上提升了 leader 选举的健壮性，也有助于 leader 只要与多数 peer 保持连通就能稳定在位。

{{< figure src="/images/posts/kubernetes/296-announcing-etcd-3-4/01-prevote.svg"
    caption="Pre-Vote 的四个阶段：follower 选举超时后先进入 pre-candidate，只做预投票、不改 term；拿到多数同意才 term++ 变成真正的 candidate。" >}}

同样，当一个重启中的节点没能及时收到 leader 心跳时（例如网络缓慢），etcd 的可用性也会受影响，因为它会触发 leader 选举。此前 etcd 在 server 启动时快进选举 tick，只给 leader 选举留一个 tick。举个例子，当选举超时为 1 秒时，follower 只等 100 毫秒就会因等不到 leader 联系而启动选举。这通过省去等待完整选举超时来加速 server 的初次启动（例如选举在 100 毫秒内触发，而不是 1 秒）。快进选举 tick 对选举超时更大的跨数据中心部署也有用。然而在很多情况下，可用性比初次 leader 选举的速度更关键。为了让重新加入的节点带来更好的可用性，etcd 现在[调整选举 tick](https://github.com/etcd-io/etcd/pull/9415) 时保留不止一个 tick，从而给 leader 更多时间来避免一次破坏性的重启。

## Raft 非投票成员：Learner

成员重配置的难点在于，它往往导致 quorum 大小变化，而 quorum 变化很容易引发集群不可用。即使不改变 quorum，发生过成员变更的集群也更容易遇到其他底层问题。为了提升重配置的可靠性与信心，etcd 3.4 引入了新角色 **learner**。

新的 etcd 成员加入集群时没有任何初始数据，它要向 leader 请求全部历史更新，直到追平 leader 的日志。这意味着 leader 的网络更可能过载，从而阻塞或丢失发往 follower 的心跳。在这种情况下，某个 follower 可能经历选举超时并启动新的 leader 选举。也就是说，**带新成员的集群更容易发生 leader 选举**。而 leader 选举本身，以及随后的更新向新成员传播，都容易造成集群阶段性不可用。

最坏的情况是成员添加配置错误。etcd 的成员重配置是两步流程：带 peer URL 执行 `etcdctl member add`，然后启动新的 etcd 加入集群。也就是说，无论 peer URL 值是否有效，`member add` 命令都会生效。如果第一步应用了无效 URL 并改变了 quorum 大小，那么在新节点连上之前，集群很可能已经失去 quorum。由于使用无效 URL 的节点永远不会上线、集群里也不再有 leader，这次成员变更就无法回滚。

当集群里存在分区节点时，情况会更复杂（详见[设计文档](https://github.com/etcd-io/etcd/blob/master/Documentation/learning/design-learner.md)）。

为解决这类失败模式，etcd 引入了[新的节点状态 Learner](https://github.com/etcd-io/etcd/issues/10537)：它以非投票成员的身份加入集群，直到追平 leader 日志前都不参与投票。这意味着 learner 仍然接收 leader 的全部更新，但不计入 quorum —— 而 quorum 正是 leader 用来评估 peer 活跃度的依据。learner 在被提升之前只充当备用节点。这种对 quorum 要求的放宽，为成员重配置期间提供了更好的可用性与运维安全性。

{{< figure src="/images/posts/kubernetes/296-announcing-etcd-3-4/02-learner.svg"
    caption="成员变更的两种做法：没有 learner 时，新成员一加入就改变 quorum 并抢占 leader 带宽；有 learner 时，它先以非投票身份追平日志，再被提升，quorum 全程不变。" >}}

> 💡 **译注**：learner 的价值不在「多一个只读副本」，而在**把 quorum 变更推迟到风险最低的时刻**。Raft 的 quorum 是按成员总数算的，3 节点集群加第 4 个成员时，quorum 从 2 变成 3——如果新节点还没同步好就宕机，集群可能只剩 2 个健康节点，刚好凑不齐 3。learner 不计入总数，所以「加节点」这件事在追平之前对 quorum 完全透明；这也是为什么安全做法永远是「先以 learner 加入 → 追平 → promote」，而不是直接 `member add`。

我们会继续改进 learner 的健壮性，并探索自动提升机制，让运维更简单可靠。使用指南请阅读 [learner 设计文档](https://github.com/etcd-io/etcd/blob/master/Documentation/learning/design-learner.md)与[运行时配置文档](https://github.com/etcd-io/etcd/blob/master/Documentation/op-guide/runtime-configuration.md#add-a-new-member-as-learner)。

## 新的客户端 Balancer

etcd 在设计上容忍各种系统与网络故障：即使某个节点宕机，集群也能通过为多个 server 提供一份逻辑上的集群视图，让集群「看起来」正常工作。但这并不保证客户端的活性。因此 etcd 客户端实现了另一套复杂的协议，以在故障条件下保证正确性与高可用。

历史上，etcd 客户端 balancer 严重依赖旧的 gRPC 接口：每次 gRPC 依赖升级都会破坏客户端行为，大部分开发与调试精力都花在修复这些行为变化上。结果，其实现变得过于复杂，并且对 server 连通性做了错误假设。3.4 的首要目标是[简化客户端 balancer 的故障转移逻辑](https://github.com/etcd-io/etcd/pull/9860)：不再维护一份可能已经过期的「不健康端点」列表，而是在客户端与当前端点断开时，直接轮询到下一个端点。它不对端点状态做任何假设，因此也不再需要复杂的健康状态跟踪。

此外，新客户端会创建自己的凭证 bundle，以[修复对安全端点的 balancer 故障转移](https://github.com/etcd-io/etcd/pull/10911)。这解决了[存在一年之久的 bug](https://github.com/kubernetes/kubernetes/issues/72102)：当第一个 etcd server 变为不可用时，kube-apiserver 会失去与 etcd 集群的连接。

> 💡 **译注**：旧 balancer 的根本问题在于「它试图猜每个端点的状态」。猜错一次就会把请求长期绑在一个死端点上，而猜的成本又要靠跟踪 gRPC 内部状态来实现，于是耦合极深。改成「断开就换下一个」之后，balancer 不再需要正确，只需要足够快——这是把可靠性从「状态推断」转移到「快速失败 + 重试」的典型取舍。

更多内容请见[客户端 balancer 设计文档](https://github.com/etcd-io/etcd/blob/master/Documentation/learning/design-client.md)。

---

## 总结

- **升级动机**：如果你的 etcd 上跑着大规模 Kubernetes，且出现过 `read-only range request ... took too long to execute`，3.4 的后端读并发是最直接的解药——同一份数据、同一块盘，延迟结构变了。
- **pre-vote 防的是「假象」**：节点抖动或分区回归并不代表集群真的需要换主，让它在递增 term 之前先问一句，就能避免一整类自伤。
- **learner 防的是「顺序」**：成员变更的风险不在变更本身，而在 quorum 缩放的瞬间。把新节点先放进 non-voting 状态，等于把这一步挪到数据追平之后。
- **客户端 balancer 更简单也更稳**：不维护不健康列表，断连即轮询；加上独立凭证 bundle，才真正修好 kube-apiserver 的失联问题。
- **容易踩的坑**：pre-vote 与 learner 都改变不了「leader 网络带宽有限」这个物理事实，超大规模集群仍需控制新成员加入节奏；lease checkpoint 在 3.4 里还是**实验性**特性，生产启用前要评估。
- 一句话：3.4 不是加功能，而是把「大规模下才会暴露的三个老问题」逐个从设计层面消掉。
