# 一次由 Kubernetes Pod 优先级引发的生产事故

> 原文标题：How a Production Outage Was Caused Using Kubernetes Pod Priorities
> 原文链接：https://grafana.com/blog/how-a-production-outage-was-caused-using-kubernetes-pod-priorities/
> 发布日期：2019-07-25
> 原文作者：Tom Wilkie

---

## 核心要点

- 2019-07-19 周五，Grafana Cloud 的 Hosted Prometheus 服务中断 26 分钟，零数据丢失。
- 根因是 Pod Priority 上线顺序错了：先给新集群用了默认的 **medium** 优先级，而存量生产 Ingester 还没打上 **high**，于是新集群的 Ingester 抢占了生产 Ingester。
- 被抢占的 Pod 由 ReplicaSet 重建，重建出来的 Pod 又拿到默认 **medium**，于是再抢下一个 Ingester，形成级联抢占，最终生产 Cortex 集群的 Ingester 全军覆没。
- 关键放大因素：Ingester 是有状态的，单 Pod 申请 4 核 15GB（占单机 25% CPU/内存），且持有最多 12 小时数据；大量 Ingester 同时离场会让 DHT 上的副本数不足，写入失败。
- 4 分钟内触发告警，约 5 分钟定位并扩容节点，再约 5 分钟 Ingester 刷盘与调度完成、服务恢复；另外花约 10 分钟处理鉴权反向代理因 QPS 涨 10 倍以上导致的 OOM。
- 改进动作：补齐生产 Ingester 的 **high** 优先级、跨 namespace 的「全局」配置必须走设计文档并经更多人评审、自动化前端代理的容量规划、排查 Prometheus 默认退避与扩缩容行为以避免「惊群」。

## 导读

这是一篇一手故障复盘，作者是 Grafana Labs 的 Tom Wilkie。它讲的不是「Pod Priority 有毒」，而是一个更容易被忽视的问题：当一个降低资源浪费的机制（抢占）与一个默认值（未指定优先级即 medium）同时存在，上线顺序错了会把优化变成正反馈故障。文章按背景、事故、检测与恢复、影响、教训的顺序讲完，含具体的时间线、资源规格与修复项。读完你能拿到一份可以直接对照自己集群的检查清单：优先级类的默认值是什么、存量工作负载是否都打上了应有的优先级、全局配置该由谁评审。

---

7 月 19 日周五，Grafana Cloud 的托管 [Prometheus](https://grafana.com/oss/prometheus/) 服务经历了约 30 分钟的中断。对受影响的客户，我深表歉意。我们的职责是提供你需要的监控工具，而当它们不可用时，我们让你的日子更难过。我们对这次中断非常重视。这篇博客说明发生了什么、我们如何响应，以及我们在做什么来确保它不再发生。

## 背景

Grafana Cloud 的托管 Prometheus 服务基于 [Cortex](https://github.com/cortexproject/cortex)，这是一个 CNCF 项目，目标是构建可水平扩展、高可用、多租户的 Prometheus 服务。Cortex 的架构由一系列独立微服务组成，每个承担不同角色：复制、存储、查询等等。Cortex 处于非常活跃的开发中，持续增加特性、提升性能。我们会定期往集群里部署 Cortex 的新版本，让客户享受到这些改进；Cortex 的设计目标就是做到不停机升级。

为了实现零停机升级，Cortex 的 Ingester 服务在升级过程中需要多出一个 Ingester 副本。这样旧的 Ingester 就能逐个把进行中的数据发给新的 Ingester。但 Ingester 很大：每个 Pod 申请 4 核 CPU 和 15GB 内存，相当于我们 Kubernetes 集群里单台机器 25% 的 CPU 与内存。总体来看，一个集群上可用的空闲资源通常远多于「4 核 + 15GB」，足够在升级时跑这些额外的 Ingester。

然而，正常运行时我们往往没有任何一台机器「空着」25%。我们也不想这样——这些 CPU 和内存可以拿去做别的。为了解决这个矛盾，我们选择了 [Kubernetes Pod 优先级（Pod Priority and Preemption）](https://kubernetes.io/docs/concepts/configuration/pod-priority-preemption/)。思路是把 Ingester 设为比其他（无状态）微服务更高的优先级。当需要跑 N+1 个 Ingester 时，我们临时抢占其他更小的 Pod。这些小 Pod 会重新调度到别的机器上的空闲资源里，从而腾出一个足够大的「洞」来跑额外的 Ingester。

7 月 18 日周四，我们向集群部署了 4 个新的优先级类：**critical**、**high**、**medium**、**low**。此前这些优先级已经在一个没有客户流量的内部集群上跑了大约一周。**medium** 优先级类被设为默认值，适用于没有显式指定优先级的 Pod；Ingester 被设为 **high**。**critical** 保留给监控类任务（Prometheus、Alertmanager、node-exporter、kube-state-metrics 等）。由于我们的配置是开源的，[相关 PR 在这里](https://github.com/grafana/jsonnet-libs/pull/147)。

## 事故经过

7 月 19 日周五，我们的一位工程师为一个大客户新建了一个专用的 Cortex 集群。新 Cortex 集群的配置里没有包含新的 Pod 优先级，因此所有新 Pod 都拿到了默认的 medium 优先级。

Kubernetes 集群上没有足够资源容纳这个新 Cortex 集群，而既有的生产 Cortex 集群还没有更新，其 Ingester 没有打上 **high** 优先级标记。于是新集群的 Ingester（**medium**，也就是默认值）对上生产环境的 Pod（无优先级），新集群的 Ingester 抢占了既有生产 Cortex 集群里的一个 Ingester。

生产 Cortex 集群里负责被抢占 Ingester 的 ReplicaSet 发现了这个被抢占的 Pod，创建了一个新的 Ingester Pod 来维持副本数。这个新 Pod 拿到默认（**medium**）优先级，于是又抢占了另一个生产 Ingester。这触发了**级联故障**，最终导致生产 Cortex 集群所有 Ingester Pod 都被抢占。

下图是这个正反馈是怎么一圈圈放大的：

![每一轮抢占都产生一个持默认 medium 优先级的新 Pod，它又去抢占下一个未打高优先级的 Ingester，环环相扣直到所有 Ingester 都被赶走。](/images/posts/grafana/230-how-a-production-outage-was-caused-using-kubernetes-pod-priorities/01-preemption-cascade.svg)

Cortex 的 Ingester 是有状态的，最多持有最近 12 小时的数据。这样我们可以在写入长期存储之前更高效地压缩数据。为此，Cortex 用分布式哈希表（DHT）按 series 对数据分片，并以 Dynamo 风格的 quorum 一致性把每个 series 复制到三个 Ingester。Cortex 不会向正在关闭的 Ingester 写数据。因此，当大量 Ingester 同时离开 DHT 时，Cortex 无法达到写入所需的副本数，写入就会失败。

## 检测与恢复

我们新的、基于错误预算的 Prometheus 告警（细节会在之后的博客里讲）在中断开始后 4 分钟内就呼叫了值班人员。又过了大约 5 分钟，我们完成了诊断并扩容了底层 Kubernetes 集群，以同时容纳新集群和既有生产集群。

再大约 5 分钟后，旧 Ingester 成功把数据刷了出去，新 Ingester 也成功完成调度，Cortex 集群恢复可用。

之后又花了大约 10 分钟，诊断并修复位于 Cortex 前面的鉴权反向代理的 OOM（内存耗尽）错误。这些 OOM 源于 QPS 上涨了 10 倍以上，我们认为是客户 Prometheus 服务器过于激进的重复重试造成的。

## 影响

中断总时长 26 分钟。没有数据丢失：Ingester 成功把它们内存里的全部数据刷到了长期存储。中断期间，客户的 Prometheus 服务器使用新的[基于 WAL 的 remote write](https://grafana.com/blog/2019/03/25/whats-new-in-prometheus-2.8-wal-based-remote-write/) 代码（由 Grafana Labs 的 [Callum Styan](https://github.com/cstyan) 编写）缓冲了远端写入，并在中断结束后重放了失败的写入。

*（图：原文此处是一张「生产集群写入量」的嵌入面板，抓取时该嵌入已损坏、无法复原，故略去。）*

## 经验教训

重要的是我们从这次中断中学习，并落实措施确保它不再发生。

事后看，在我们把 **high** 优先级标记加到生产 Ingester 之前，就不该把 **medium** 设为默认优先级。我们也应该更早把 **high** 优先级标记推到生产 Ingester 上。这一点现在已经修复。我们希望通过发布这篇博客，让其他考虑部署 Kubernetes Pod 优先级的人能从我们的错误中学习。

> 💡 **译注**：为什么「先建优先级类、后打存量工作负载」的顺序这么致命？因为 `PriorityClass` 的 `globalDefault: true` 只影响此后创建的、未指定 `priorityClassName` 的 Pod，存量 Pod 必须重建才会拿到新值。于是在这段窗口里，旧的生产 Ingester 是「无优先级」，而任何新建的 Pod 都自动成为 medium——只要 medium 的数值高于 0，新建 Pod 就天然拥有抢占权。正确的上线顺序应是：先给存量工作负载显式指定优先级类并滚动重建，确认全部生效后，最后才设置 `globalDefault`。

我们会对任何「额外」namespace 对象的部署（也就是对集群全局生效的配置）增加一层额外审查。今后，这类变更会由更多人评审。另外，这次变更当时被认为太小，不值得写设计文档——它只在一个 GitHub issue 里讨论过。今后，所有跨 namespace 的配置变更都必须有设计文档。

最后，我们会把前端鉴权反向代理的容量规划自动化，避免过载时出现我们看到的 OOM 行为；同时调查 Prometheus 的默认退避与扩缩容行为，避免「惊群」效应。

这次中断也不全是坏消息：一旦给了足够容量，Cortex 自动恢复了，不需要额外干预。我们还获得了用 [Grafana Loki](https://grafana.com/oss/loki)（我们新的日志聚合系统）来确认 Ingester 是否优雅退出的宝贵经验。

## 总结

- 事故根因是发布顺序，而不是 Pod Priority 本身的缺陷：`globalDefault` 只管新 Pod，存量 Ingester 在窗口期内仍是「无优先级」，于是新建的一切都能抢它。
- 真正的放大器是 ReplicaSet 的自愈行为：抢占 → 重建 → 新 Pod 拿到默认 medium → 再抢占，自愈机制把单次抢占变成了级联。
- 有状态、大规格、靠 DHT + quorum 维持副本的服务，对「同时离场」极其敏感；Ingester 同时消失会让写入无法满足副本数而直接失败。
- 恢复路径是「扩容节点」而不是「改优先级」——因为 K8s 的优先级变更需要重建 Pod，紧急情况下扩容更快。
- 值得抄走的三条：默认优先级要在存量工作负载打标完成后才能开、跨 namespace 的全局配置必须走设计文档、过载时的重试要有退避与容量上限。
