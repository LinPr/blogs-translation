# etcd：现状与未来路线图

> 原文标题：etcd: Current status and future roadmap
> 原文链接：https://kubernetes.io/blog/2018/12/11/etcd-current-status-and-future-roadmap/
> 发布日期：2018-12-11

---

## 核心要点

- etcd 自 2014 年被 Kubernetes 采用后成为所有 master 状态的底层存储；CNCF 当时认证的 **32 个**符合性 Kubernetes 平台与发行版全部使用 etcd 作为数据存储。
- 版本演进主线是「跟着 Kubernetes 的规模化需求走」：v3.0 API 于 2016 年 6 月发布，Kubernetes v1.13 才彻底弃用 etcd v2.0 API。
- v3.1（2017 年初）用 **Raft read index** 让线性一致读不写 WAL，并引入 leader 自动移交，读请求从此不需要磁盘写。
- v3.2（2017 年夏）把 `snapshot-count` 默认值从 **10,000 调到 100,000**，用更高内存换取慢 follower 更多的追赶时间；`gRPC proxy` 把 watch 事件合并成单条流，峰值可达每秒一百万条事件。
- v3.3（2018 年初）重写客户端 balancer，用 gRPC 健康检查维护不健康端点列表；同时禁用 freelist 持久化、改为重启时重建，解决了 etcd 数据库从 **16 MB 膨胀到 4 GB** 的问题。
- v3.4 及之后聚焦运维体验：**Raft pre-vote** 防止被隔离节点发起破坏性选举、**Raft learner** 以非投票成员身份加入而不扩大 quorum、以及 **etcd downgrade** 支持升级失败时回退。

## 导读

这是 etcd 维护者在 Kubernetes 博客上的一次系统性回顾：从 2013 年 CoreOS 发布 etcd，到 2018 年底加入 CNCF 成为孵化项目，每个大版本在解决什么问题。文章的价值不在「列特性」，而在把每一个特性都对应回 Kubernetes 在生产中暴露过的真实故障——读放大、慢 follower 拖垮集群、被隔离节点引发选举风暴、freelist 撑爆磁盘。读完你会知道每个 `etcd` 启动参数背后的权衡在哪里，以及 v3.4 之后 etcd 打算往哪个方向继续走。

---

etcd 是一个分布式键值存储，为管理分布式系统的协调状态提供了可靠手段。etcd 最早由 CoreOS（2018 年起属于 Red Hat）于 2013 年 6 月发布。自 2014 年被 Kubernetes 采用以来，etcd 已成为 Kubernetes 集群管理软件设计中的基础组成部分，etcd 社区也随之指数级增长。如今 etcd 已被多家公司用于生产环境，包括 AWS、Google Cloud Platform、Azure 等大型云厂商环境，以及其他本地部署的 Kubernetes 实现。CNCF 目前有[32 个符合性的 Kubernetes 平台与发行版](https://www.cncf.io/announcement/2017/11/13/cloud-native-computing-foundation-launches-certified-kubernetes-program-32-conformant-distributions-platforms/)，它们全部使用 etcd 作为数据存储。

本文会回顾 etcd 最近几个版本达成的若干里程碑，并介绍 etcd 的未来路线图。如果你认为某些特性很重要，欢迎在邮件列表 [etcd-dev@googlegroups.com](mailto:etcd-dev@googlegroups.com) 上分享你的想法与反馈。

## etcd，2013

2014 年 6 月，Kubernetes 发布，用 etcd 作为所有 master 状态的底层存储。Kubernetes v0.4 使用的是当时还处于 alpha 阶段的 etcd v0.2 API。2015 年 Kubernetes 达到 v1.0 里程碑时，etcd 稳定了它的 v2.0 API。Kubernetes 的广泛采用，导致对 etcd 可扩展性的要求急剧上升。为了处理大量工作负载以及不断增长的规模需求，etcd 于 2016 年 6 月发布了 v3.0 API。Kubernetes v1.13 终于[放弃了对 etcd v2.0 API 的支持](https://github.com/kubernetes/enhancements/issues/622)，改用 etcd v3.0 API。下表直观呈现了 etcd 与 Kubernetes 的发布周期。

|  | etcd | Kubernetes |
| --- | --- | --- |
| 首次提交 | 2013 年 6 月 2 日 | 2014 年 6 月 1 日 |
| 首个稳定版本 | 2015 年 1 月 28 日（v2.0.0） | 2015 年 7 月 13 日（v1.0.0） |
| 最新版本 | 2018 年 10 月 10 日（v3.3.10） | 2018 年 12 月 3 日（v1.13.0） |

## etcd v3.1，2017 年初

etcd v3.1 的特性带来了更好的读性能，以及版本升级期间更好的可用性。考虑到 etcd 至今在生产中的高使用率，这些特性对用户非常有用。它实现了 Raft read index，对线性一致读绕过了 [Raft WAL](https://godoc.org/github.com/etcd-io/etcd/wal) 的磁盘写入。follower 向 leader 请求 read index，leader 的响应会表明该 follower 是否已追平到与 leader 相同的进度。当 follower 的日志是最新的，quorum read 就在本地完成，不必走完整的 Raft 协议。因此读请求不再需要任何磁盘写入。etcd v3.1 还引入了自动领导权移交：当 etcd leader 收到中断信号时，它会自动把领导权移交给某个 follower。这在集群增加或失去成员时提供了更高的可用性。

{{< figure src="/images/posts/kubernetes/256-etcd-current-status-and-future-roadmap/02-read-index.svg"
    caption="Raft read index：follower 先向 leader 确认自己日志已追平，随后在本地完成 quorum read，整条读路径不产生 WAL 写入。" >}}

## etcd v3.2（2017 年夏）

etcd v3.2 聚焦稳定性。它的客户端随 Kubernetes v1.10、v1.11 和 v1.12 一起发布。etcd 团队至今仍在通过回移（backport）所有缺陷修复来积极维护这个分支。该版本引入 gRPC proxy，用于支撑、监听并把所有 watch 事件广播合并成一条 gRPC 流。这些事件广播的峰值可达每秒一百万条事件。

etcd v3.2 还带来了一些变化，例如把 `"snapshot-count"` 的默认值从 10,000 改为 100,000。snapshot count 更高时，etcd server 会在压缩旧条目之前把 Raft 条目在内存中保留更久。etcd v3.2 的默认配置表现为更高的内存占用，同时给慢 follower 更多时间去追赶。这是「降低快照发送频率」与「更高内存占用」之间的权衡。用户可以用更低的 `etcd --snapshot-count` 值来降低内存占用，或用更高的 `"snapshot-count"` 值来提升慢 follower 的可用性。

另一个回移到 etcd v3.2.19 的新特性是 `etcd --initial-election-tick-advance` 参数。默认情况下，重新加入的 follower 会快进选举 tick，以加速其初始的集群引导。例如，启动的 follower 节点只等 200ms 就开始选举，而不是等满 1 秒的完整选举超时。理想情况下，在这 200ms 内它会收到 leader 心跳，并立即以 follower 身份加入集群。然而，如果发生网络分区，心跳可能丢失，从而触发领导权选举。来自被分区节点的投票请求破坏性相当大：如果它带有更高的 Raft term，当前 leader 将被迫下台。把 `"initial-election-tick-advance"` 设为 false，重新加入的节点就有[更大机会在破坏集群之前先收到 leader 心跳](https://github.com/etcd-io/etcd/pull/9591)。

## etcd v3.3（2018 年初）

etcd v3.3 延续了稳定性的主题。它的客户端被包含在 [Kubernetes v1.13](https://github.com/kubernetes/kubernetes/pull/69322) 中。此前，etcd 客户端在网络断开时会不加考虑地重试，没有任何退避或故障转移逻辑。客户端经常卡在被分区的节点上，[影响了多个生产用户](https://github.com/etcd-io/etcd/issues/7321)。v3.3 的客户端 balancer 现在通过 gRPC 健康检查协议维护一份不健康端点列表，在遇到瞬时断连与[网络分区](https://github.com/etcd-io/etcd/issues/8711)时能更高效地重试与故障转移。这一点被回移到 etcd v3.2，也[被包含进 Kubernetes v1.10 的 API server](https://github.com/kubernetes/kubernetes/pull/57480)。etcd v3.3 还提供了更可预测的数据库大小。etcd 过去会维护一份单独的 freelist 数据库，用于记录事务后不再使用、已被释放的页，以便后续事务复用。然而事实证明，持久化 freelist 会占用大量磁盘空间，并给 Kubernetes 的工作负载带来高延迟。特别是在频繁快照、又有大量读事务的情况下，etcd 数据库大小会从 16 MB 迅速增长到 4 GB。etcd v3.3 禁用了 freelist 同步，改为在重启时重建 freelist。这一开销小到大多数用户都不会察觉。更多信息见[「database space exceeded」问题](https://github.com/etcd-io/etcd/issues/8009)。

## etcd v3.4 及之后

etcd v3.4 聚焦改善运维体验。它加入了 [Raft pre-vote 特性](https://github.com/etcd-io/etcd/pull/9352)，以提升领导权选举的健壮性。当某个节点被隔离（例如网络分区）时，该成员会以更高的 Raft term 发起选举、请求投票。当 leader 收到带更高 term 的投票请求时，它会下台成为 follower。有了 pre-vote，Raft 会额外运行一个选举阶段，检查候选者能否获得足够的票数赢得选举。被隔离 follower 的投票请求会被拒绝，因为它不包含最新的日志条目。

etcd v3.4 加入了 [Raft learner](https://etcd.io/docs/v3.4.0/learning/design-learner/#Raft%20Learner)，它以非投票成员的身份加入集群，但仍然接收来自 leader 的全部更新。加入一个 learner 节点不会扩大 quorum 的规模，因此在成员变更期间提升了集群可用性。它只作为待命节点存在，直到被提升为投票成员。此外，为了应对意外的升级失败，v3.4 引入了 [etcd downgrade](https://groups.google.com/forum/?hl=en#!topic/etcd-dev/Hq6zru44L74) 特性。

etcd v3 的存储使用多版本并发控制（MVCC）模型，把键的更新保留为事件历史。Kubernetes 会运行压缩（compaction）来丢弃不再需要的事件历史，从而回收存储空间。etcd v3.4 将改进这一存储压缩操作，为[大读事务提升后端的并发能力](https://github.com/etcd-io/etcd/pull/9384)，并针对 Kubernetes 的使用场景[优化存储提交间隔](https://github.com/etcd-io/etcd/pull/10283)。

为了进一步改进 etcd 客户端的负载均衡器，v3.4 的 balancer 被重写，以利用新引入的 gRPC 负载均衡 API。借助 gRPC，etcd 客户端负载均衡器的代码库大幅简化，同时保持与 v3.3 实现的功能对等，并通过在健康端点之间轮询请求改善了整体负载均衡效果。更多细节见[客户端架构](https://etcd.io/docs/v3.4.0/learning/design-client/)。

此外，etcd 维护者将继续改进 Kubernetes 的测试框架：面向可扩展性测试的 kubemark 集成、针对 etcd 的 Kubernetes API server 符合性测试（以提供发布建议与版本偏移策略）、为各云厂商明确符合性测试要求，等等。

{{< figure src="/images/posts/kubernetes/256-etcd-current-status-and-future-roadmap/01-version-timeline.svg"
    caption="etcd 各版本的演进主线：每一版都在回应 Kubernetes 在生产中暴露出的具体问题，从读放大、慢 follower，到选举风暴与磁盘膨胀。" >}}

## etcd 加入 CNCF

etcd 现在有了新家 [etcd-io](https://github.com/etcd-io)，并[作为孵化项目加入了 CNCF](https://www.cncf.io/blog/2018/12/11/cncf-to-host-etcd/)。

与 Kubernetes 的协同努力推动了 etcd 的演进。没有社区的反馈与贡献，etcd 不可能达到今天的成熟与可靠。我们期待 etcd 作为开源项目继续成长，也很高兴能与 Kubernetes 社区以及更广泛的 CNCF 社区一起工作。

最后，我们要感谢所有贡献者，并特别感谢 [Xiang Li](https://github.com/xiang90) 在 etcd 与 Kubernetes 中的领导工作。

> 💡 **译注**：为什么 etcd 的每一版都在「修小东西」，却值得单独写一篇路线图？因为 etcd 是 Kubernetes 控制平面里唯一有状态、且写路径完全同步的组件——API server 的每一次写都要等 etcd 的 Raft 提交落盘才返回。这意味着 etcd 的任何一处延迟放大（多一次 WAL 写、多一次 freelist 同步、一次被隔离节点触发的选举）都会直接表现为整个集群的 API 变慢甚至不可用。文中那些看似琐碎的改动，本质上都是在削减这条同步写路径上的抖动源：read index 把读从写路径上摘出去，pre-vote 与 learner 把「成员变更」和「选举」这两个高危操作的影响面收窄，禁用 freelist 同步则去掉了尾部延迟的一个大头。判断一个 etcd 参数值不值得调，先看它在不在写路径上。

---

## 总结

- etcd 是 Kubernetes 控制平面的同步写路径：读放大、选举抖动、磁盘膨胀，最终都会变成整个集群的 API 延迟。
- 版本演进有清晰的因果链：v3.1 解决读性能，v3.2 调稳定性与 watch 合并，v3.3 解决客户端故障转移与数据库膨胀，v3.4 解决运维安全（pre-vote、learner、downgrade）。
- `--snapshot-count` 是显式的权衡旋钮：调高给慢 follower 更多追赶时间，代价是更高的内存占用，没有「正确值」只有「合适值」。
- freelist 的经验说明「持久化元数据」在写密集型负载下会变成负担：v3.3 改为重启重建后，16 MB → 4 GB 的膨胀问题消失。
- pre-vote 与 learner 都在做同一件事——把成员变更的风险收敛到不影响 quorum 的范围内。
- etcd 于 2018 年底加入 CNCF 成为孵化项目，其演进路径仍由 Kubernetes 的生产反馈驱动。
