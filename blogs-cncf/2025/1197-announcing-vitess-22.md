# 发布 Vitess 22

> 原文标题：Announcing Vitess 22
> 原文链接：https://www.cncf.io/blog/2025/04/29/announcing-vitess-22/
> 发布日期：2025-04-29

---

## 核心要点

- Vitess 22.0.0 与 Kubernetes Operator 2.15.0 同步发布，这是改为 **6 个月发布周期**后的第一个版本，由整个周期充分开发而非赶工。
- Query Serving 侧：VTGate 的 prepare 流水线被重写，prepared statement 以**原始 SQL** 形式缓存以跳过重复解析，执行计划推迟到拿到真实 bind 值后再生成，实现参数感知的规划。
- 分片视图（sharded views）转 GA，原子分布式事务（atomic distributed transaction）功能完整，可放心用于生产。
- VTOrc 新增磁盘停滞恢复（stalled disk recovery）、更完善的 errant GTID 探测、半同步监视器，并支持在 `–keyspaces-to-watch` 里指定分片范围以适配大规模部署。
- Operator 2.15.0 把自动备份从「借用空 Pod 跑 vtctldclient BackupShard」改成用 **VTBackup Pod**，避免备份期间占用一个可服务 tablet；官方支持 Kubernetes 1.32。
- 性能收益有具体数字：gRPC Codec v2 + 池化缓冲带来约 **3% QPS 提升**、单请求分配约 **13% 下降**；normalizer 与 AST 改写合并 pass 各自再省 2.7%–5% 的计划耗时。

## 导读

Vitess 22 是一次「小步快跑」的版本：在把发布节奏改成半年之后，维护者第一次有足够长的窗口把改动做扎实，于是这一版的收益偏向底层——查询计划的可观测性、prepared statement 的规划时机、单分片查询的冗余排序，都是翻 profile 才能注意到的细节，但累积起来就是实打实的延迟与内存下降。文章同时交代了集群管理侧的两个运维痛点修复：磁盘停滞和 errant GTID，这两类故障在自建 MySQL 分片集群里都不罕见。如果你是 DBA 或平台运维，重点看 VTOrc 那几段和 Operator 备份实现的变更，升级前需要确认备份行为不再占用 tablet。

---

Vitess 维护者团队很高兴宣布 *22.0.0* 版本发布，同时发布 Vitess Kubernetes Operator 的 *2.15.0* 版本。这是在我们[近期调整发布节奏](https://github.com/vitessio/enhancements/pull/12)之后，第一个受益于 6 个月开发周期的版本。

22.0.0 在查询服务（query serving）与集群管理两方面都有显著增强。相比 21，这些改动让 Vitess 性能更好、也更易运维。本文重点介绍这次发布中的主要变更；更详细的说明请参考[发布说明](https://github.com/vitessio/vitess/releases/tag/v22.0.0)。

## 版本概览

- **Query Serving：** *prepared statement 与新的 VTGate 指标*
- **集群管理与 VTOrc：** *磁盘停滞恢复、更完善的 errant GTID 探测，以及 VTOrc 性能优化*
- **Kubernetes Operator：** *自动化备份、支持 Kubernetes 1.32、更好的示例*
- **性能：** *相比 v21.0.0 的提升*

### Query Serving

Vitess 22.0 带来了一系列查询服务增强，重点在可观测性、更聪明的 prepared statement 处理、分片视图转 GA，以及功能完整的原子分布式事务。

##### 可观测性

Vitess 现在会为查询执行计划（execution plan）输出指标，帮助你分析执行模式、优化代价高昂的计划——详见[查询服务指标指南](https://vitess.io/docs/22.0/reference/query-serving/metrics/)。

##### Prepared Statements

我们重构了 VTGate 的 prepare 流水线：prepared statement 以原始 SQL 的形式缓存，从而跳过重复的解析；延迟执行计划则使用真实的 bind 值生成，实现更优化、参数感知的规划。

> 💡 **译注**：这里的关键变化是「计划生成时机」。传统 MySQL 协议里 `COM_STMT_PREPARE` 阶段就要把语句解析成执行计划，但此时还没有参数值，优化器只能靠统计信息猜；等 `COM_STMT_EXECUTE` 带着真实值来了，计划已经定型。Vitess 把这一步拆开——prepare 时只做「缓存原始 SQL 文本」，等 bind 值到齐再规划，于是能按实际参数选择分片路由、决定是否下推。代价是每次 execute 都要判断计划能否复用，这也是它同时优化单分片 merge sort 的原因：单分片查询本来不需要归并，直接透传即可。

下图示意这条新流水线：

{{< figure src="/images/posts/cncf/1197-announcing-vitess-22/01-prepare-pipeline.svg"
    caption="Prepare 阶段只缓存原始 SQL，execute 阶段带着真实 bind 值生成执行计划，单分片查询还会跳过 merge sort。" >}}

##### 视图与原子分布式事务

分片视图支持现已 GA，原子分布式事务功能也已完整——在[分布式事务指南](https://vitess.io/docs/22.0/reference/features/distributed-transaction/)里可以了解更多。

### 集群管理与 VTOrc

Vitess 22.0 对 VTOrc 做了若干性能与易用性改进。它现在的运行更高效，调用拓扑服务（topology service）的次数更少，整体资源消耗也更好。

VTOrc 现在支持在 `–keyspaces-to-watch` 参数中指定分片范围，让大规模部署下的配置更简单。

这次发布还为 VTOrc 引入了磁盘停滞恢复（stalled disk recovery），并改进了 errant GTID 的探测与处理。此外，包含 errant GTID 的 vttablet 现在会被阻止加入复制拓扑。

最后，我们给 VTOrc 加了一个新的半同步监视器（semi-sync monitor）。它有助于发现并解阻塞那些卡在等待 semi-sync ACK 上的 vttablet——当网络问题导致 ACK 丢失时就可能发生这种情况。

> 💡 **译注**：errant GTID 指的是「本该不存在的 GTID」：比如某个副本被误写入、或从错误的源复制过一段时间，它的 GTID 集合里就多了主库没有的事务。这类事务在故障切换后会造成数据分叉，而且很难自动修复，所以 Vitess 选择在「加入拓扑」这个入口就拦住它。半同步监视器解决的是另一个典型故障：主库写事务后等 ACK 超时，副本那边其实已经收到了，两边都以为对方有问题，写入就卡住——监视器的作用是识别这种僵局并主动解锁，而不是无限等待。

### Kubernetes Operator

Vitess v22.0.0 同步带来 Kubernetes Operator 的 v2.15.0 版本。新版本与 Vitess 共用同一套发布周期。本次发布中，官方支持的 Kubernetes 版本是 v1.32。

v2.13.0 里自动化与定时备份的原始实现，是启动一个空 Pod 运行 ***vtctldclient BackupShard*** 来执行备份。这个做法有权衡：备份本身跑得更快，但实际上从可用的 tablet 池里摘掉了一个正在服务的 tablet。在 v2.15.0 中，我们把实现改成使用 **VTBackup** Pod，以便与我们自己对生产部署的建议保持一致，并降低对可用性的影响。

我们提供的所有示例都已增强，用来演示 VitessOperator 与 VitessCluster 如何在两个不同的 namespace 中运行。

想了解 v2.15.0 的更多内容，请参考[Operator 发布说明](https://github.com/planetscale/vitess-operator/releases/tag/v2.15.0)。

### 性能

在这个版本中，我们通过有针对性的优化降低了查询延迟，并削减了 Vitess 各处的内存分配：

- **gRPC Codec 升级**：Vitess 现在使用 gRPC Codec v2 加池化缓冲，带来约 **3% 的 QPS 提升**与约 **13% 的单请求分配下降**。
- **Normalizer AST 遍历减少**：把两趟 normalization AST 合并为一趟，VTGate 的 normalizer 提速约 **5%**，单次操作的分配下降约 **5.5%**。
- **AST 改写优化**：把 RewriteAST 与 Normalizer 合并成单趟执行，规划器延迟缩短约 **2.7%**，分配下降约 **4.3%**。
- **单分片查询跳过 merge sort**：当查询只涉及一个分片时，VTGate 不再执行多余的归并排序，消除了这种常见场景下不必要的 CPU 开销。

## 迁移与延伸阅读

为了方便从旧版本迁移到 *v22.0.0*，强烈建议先读 [Vitess](https://github.com/vitessio/vitess/releases/tag/v22.0.0) 与 [Kubernetes Operator](https://github.com/planetscale/vitess-operator/releases/tag/v2.15.0) 两边的发布说明。这个版本的完整[变更日志](https://github.com/vitessio/vitess/blob/main/changelog/22.0/22.0.0/changelog.md)也可以查阅。

另外建议浏览我们[针对 *v22.0.0* 的文档](https://vitess.io/docs/22.0/)，其中有分步用户指南、最佳实践，以及运行 Vitess 的各种提示。

## 社区

作为一个开源项目，我们非常重视来自社区的反馈、见解与贡献。无论你是想分享一个故事、提一个问题，还是别的什么，都可以通过 [GitHub](https://github.com/vitessio/vitess) 或我们的 [Slack](http://vitess.io/slack) 联系我们。

*Vitess 维护者团队*

---

## 总结

- **发布节奏变了**：22.0.0 是首个 6 个月周期的产物，改动更从容；升级窗口建议按这个节奏规划，别再用过去快速迭代的假设。
- **Query Serving 的两个重点**：执行计划指标让「慢在哪类计划」变得可查；prepared statement 把计划生成推迟到 bind 值到齐，规划质量与解析开销同时改善。
- **VTOrc 修的是运维真痛点**：磁盘停滞恢复、errant GTID 阻断加入拓扑、半同步僵局解锁，这三项都对应自建分片集群里最难排查的故障类型。
- **Operator 备份行为有变**：备份不再借用可服务 tablet，而是起 VTBackup Pod。升级前务必确认备份任务在新实现下的资源配额与存储挂载。
- **性能数字来自具体优化**：约 3% QPS、约 13% 单请求分配、2.7%–5% 的规划耗时，量级不大但都是无副作用的结构性改进，适合原样受益。
- 一句话：这一版没什么炫技的新功能，价值在于「同样的集群跑得更省、坏的时候更好查」。
