# 让生产 Kubernetes 中的 etcd 故障更容易排查

> 原文标题：Making etcd incidents easier to debug in production Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/03/12/making-etcd-incidents-easier-to-debug-in-production-kubernetes/
> 发布日期：2026-03-12
> 原文作者：Natalie Fisher、Benjamin Wang（Broadcom）

---

## 核心要点

- `etcd-diagnosis report` 一条命令就能产出集群在某个时间点的完整诊断快照，覆盖成员健康与成员列表、WAL fsync 磁盘延迟、成员间网络 RTT、内存/磁盘压力与常用 etcd 指标。
- etcd 默认存储配额是 2GiB；出现 `mvcc: database space exceeded` 时，compaction 与 defrag 不是第一个该问的问题，第一个该问的是「哪类 key 在吃空间」。
- 三条 `etcdctl` 快查命令足以判断集群是否还基本可用：`endpoint status --cluster`、`endpoint health --cluster`、`member list`；快查正常但症状依旧，才升级到完整报告。
- 单个成员挂掉而 quorum 仍在时，应交给 Cluster API 或控制面 reconcile 去替换节点；此时提前跑整集群恢复的风险大于收益。
- `etcd-recovery` 的定位是最后手段，只在集群真正丢失 quorum 或常规手段无法恢复时，才从持久化数据重建集群。
- 在 vSphere Kubernetes Service（VKS）等环境里宿主机上可能没有 `etcdctl`，进入 etcd 容器执行即可获得同等可见性，无需额外工具。

## 导读

etcd 故障的典型特征是「症状模糊、影响立刻」：控制面请求变慢、API 调用超时，最坏情况下整个集群失去响应。而运维者往往在压力下一边翻日志、一边翻指标、一边靠口口相传的经验猜原因。这篇文章介绍的是一套把「出问题了」变成「到底发生了什么」的工具链：`etcd-diagnosis` 负责采集证据、`etcd-recovery` 负责兜底重建，作者的核心主张是——诊断要快，恢复要慢。读完你能拿到一份可直接照做的排查顺序，以及一条判断「现在到底该不该恢复」的明确标准。

---

## 诊断与恢复 etcd：面向 Kubernetes 运维者的实用工具

当 Kubernetes 集群遇到严重问题时，症状往往含糊，但影响立竿见影：控制面请求变慢，API 调用开始超时，最坏的情况下集群彻底停止响应。

而这些问题里，etcd 十有八九就坐在正中间。

因为 etcd 既小又关键，哪怕只是轻微劣化，也会很快级联放大。而一旦出事，运维者通常只能顶着压力，把日志、指标和口口相传的经验拼在一起。近期围绕 etcd 诊断与恢复所做的工作，目标很简单：帮平台团队更快地从症状走到信号，并且只在真正必要时才动用恢复手段。

这篇文章会讲清这项工作的动机，介绍 etcd-diagnosis 这套工具，并说明它如何嵌入真实的 Kubernetes 运维场景——包括 vSphere Kubernetes Service（VKS）这类环境。

## 为什么 etcd 故障这么难推理

etcd 的故障很少会清清楚楚地自我声明。运维者更常看到的是这样的消息：

```
apply request took too long
etcdserver: mvcc: database space exceeded
```

这些错误并不会直接告诉你系统为什么亚健康。是磁盘 I/O？是成员之间的网络延迟？是资源压力？为什么 etcd 会用光它的空间配额？还是上面这些因素叠加在一起？

从历史上看，诊断这类问题需要：

- 对 etcd 内部机制有深入了解
- 知道哪些指标重要、以及去哪里找到它们
- 手工收集证据——而这些证据上游维护者最终反正也会要

「出了问题」和「这里到底发生了什么」之间的这段空白，正是故障期间最耗时间的地方。

## 用 etcd-diagnosis 从症状走向清晰

[etcd-diagnosis](https://github.com/vmware/etcd-diagnosis/) [1] 这个工具就是为了填上这段空白而设计的。

它的核心是一条命令——`etcd-diagnosis report`——生成一份描述 etcd 集群在某个时间点状态的综合诊断报告。它不要求运维者去猜哪个信号重要，而是把真实生产故障中一致证明有用的数据一次性收集齐。

包括：

- 集群健康与成员状态
- 磁盘 I/O 延迟，含 WAL fsync 行为
- 成员之间的网络往返时间
- 资源压力信号（内存、磁盘使用率）
- 通常需要手工抓取的 etcd 相关指标

输出有两重同等重要的用途：

1. **本地分诊**：帮运维者快速判断问题与存储、网络还是资源压力有关。
2. **升级准备**：提供一份具体可交付的产物，可以直接分享给上游，不用来回反复沟通。

下图是这份报告充当的角色：

{{< figure src="/images/posts/cncf/1428-making-etcd-incidents-easier-to-debug-in-production-kubernetes/01-report-fanout.svg"
    caption="etcd-diagnosis report 把分散在日志、指标、磁盘与网络里的证据固化成一份时点快照，同时服务于本地分诊和上游升级两条路径。" >}}

> 💡 **译注**：为什么强调「某个时间点的快照」而不是「看监控面板」？因为 etcd 的故障是瞬态的：`apply request took too long` 可能在告警触发时已经过去，指标曲线被聚合平均后看不出尖峰，而成员间的 fsync 尾部延迟恰恰是长尾问题。把当时那一刻的原始状态连同样本值一起落盘，才能在事后复盘或升级给维护者时还原现场——这也解释了为什么报告要包含「通常需要手工抓取」的那些指标：它们的价值不在持续监控，而在出事那几分钟。

## 快查 vs. 深度诊断

不是每个问题都需要一份完整的诊断报告。对于初步分诊，标准 `etcdctl` 命令通常就够回答几个基本问题：

- 所有成员都健康吗？
- quorum 完整吗？
- Raft 索引和 applied 索引在推进吗？

像下面这些命令：

- `etcdctl endpoint status --cluster`
- `etcdctl endpoint health --cluster`
- `etcdctl member list`

可以快速确认集群是否「基本还能工作」。

在 VKS 环境里有一点值得注意：`etcdctl` 可能并不直接存在于宿主机 VM 上。这种情况下，在 etcd 容器内运行 `etcdctl` 就能获得同等的可见性，不需要引入额外工具。

当这些命令失败，或者症状在输出看起来健康的情况下依然持续——这就是该越过表层检查、生成完整诊断报告的信号。

{{< figure src="/images/posts/cncf/1428-making-etcd-incidents-easier-to-debug-in-production-kubernetes/02-quick-vs-deep.svg"
    caption="排查节奏：先用 etcdctl 三条命令做秒级快查，只有快查失败或症状与输出矛盾时，才付出采集完整报告的成本。" >}}

## 理解常见的 etcd 故障模式

生产环境里有两类问题反复出现，也是这套诊断工具明确覆盖的对象。

**数据库空间耗尽**

`mvcc: database space exceeded` 这个错误说明 etcd 已经触到存储配额上限，默认是 2GiB。虽然 compaction 和 defragmentation 往往是必要的，但它们并不是运维者该问的第一个问题。

更重要的问题是：是什么数据在占用空间？

这套诊断流程强调先找出高写入量的 key，并理解它们为什么存在。即使某个 etcd 实例已经宕机，像 iterate-bucket 这样的工具也能检查盘上的数据库，把驱动增长的 key 前缀暴露出来——这对防止同类故障再次发生是关键信息。

**「apply request took too long」**

这条消息通常指向性能劣化，而非功能性失效。

常见根因包括：

- **磁盘 I/O 延迟**，通常可以通过缓慢的 WAL fsync 操作观察到
- **网络延迟**，发生在 etcd 成员之间
- **资源压力**，例如 CPU 饱和或内存争抢

与其逼运维者手工把日志和指标对照起来，这些信号已经在诊断报告里被采集好了，从而更容易区分「环境问题」和「etcd 自身行为」。

## 恢复是最后手段，而且是刻意的

当一个 etcd 集群真正丢失 quorum，或者用常规手段已经无法恢复时，[**etcd-recovery**](https://github.com/vmware/etcd-recovery) [2] 就是为了从持久化数据里安全地重建集群而存在的。

但恢复被刻意定位成最后手段。

如果只是单个成员故障、quorum 仍然完整，那么替换失败节点通常是自动化系统的职责，比如 Cluster API 或 Kubernetes 控制面的 reconcile。过早地恢复整个集群，引入的风险会多于它消除的风险。

这个区分很关键：诊断帮助运维者判断到底该不该恢复。很多情况下，正确的动作是修好底层基础设施问题，让系统自己愈合。

> 💡 **译注**：为什么「整集群恢复」比「换一个成员」危险得多？因为两者的变更面完全不同。替换单成员是局部操作：集群 ID、成员 ID、其余成员的 Raft 状态都不变，客户端连接串也不用动。而从持久化数据重建则是全局操作——它假设现有成员信息已经不可信，需要重新生成集群身份并让所有节点按新的成员表重新加入，期间写请求会中断，客户端和依赖它的 controller 都要重新建立连接。所以在 quorum 还在的时候做恢复，等于用一次全集群停机去换一个本来只需重启一个 Pod 就能解决的问题。

## 构建更平静、更可预测的运维

这项工作真正的价值不只是恢复更快，而是一开始就少做那些不必要的恢复。

通过让运维者对 etcd 的行为有更好的可见性，这套诊断工具帮助用证据取代猜测。故障变得更容易推理，升级变得更有效率，恢复动作是在深思熟虑之后执行的，而不是在恐慌之中。

对于像 vSphere Kubernetes Service 这样在规模化场景下看重可靠性与运维清晰度的平台而言，这种转变——从被动救火转向有章法的诊断——是实实在在的一步。

## 参考

[1] <https://github.com/vmware/etcd-diagnosis>

[2] <https://github.com/vmware/etcd-recovery>

---

## 总结

- **先分层，再动手**：快查（`etcdctl` 三条命令）→ 深度采集（`etcd-diagnosis report`）→ 恢复（`etcd-recovery`），每一层的成本与风险依次上升，不要跳过前两层直接到第三层。
- **空间问题的问法要换**：`mvcc: database space exceeded` 出现时，先回答「哪些 key 前缀在增长」，再考虑 compaction 和 defrag；实例已宕机也能用 iterate-bucket 查盘上数据库。
- **延迟问题靠证据而不是经验**：`apply request took too long` 的三个常见根因（WAL fsync 慢、成员间网络延迟、CPU/内存压力）在报告里是并列采集的，因此能区分环境劣化与 etcd 自身行为。
- **恢复的触发条件要写死在流程里**：quorum 丢失或常规手段失效才恢复；单成员故障交给 Cluster API 或控制面 reconcile。
- **别被环境限制挡住**：VKS 宿主机上没有 `etcdctl` 时，进 etcd 容器执行即可，不需要为此另装工具。
