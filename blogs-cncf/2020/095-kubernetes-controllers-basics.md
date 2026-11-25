# Kubernetes Controller 入门

> 原文标题：Kubernetes Controllers Basics
> 原文链接：https://www.cncf.io/blog/2020/10/30/kubernetes-controllers-basics/
> 发布日期：2020-10-30
> 原文作者：Robert Brennan（Fairwinds 开源软件总监，原文首发于 Fairwinds 博客）

---

## 核心要点

- Controller 本质是一个**调谐循环**：把「期望状态」（旋钮位置）与「实际状态」（当前温度）不断对齐，不一致就向 API Server 发消息修正。
- 普通用户几乎不直接创建 Pod，而是创建 Deployment、CronJob、StatefulSet 等 Controller 来管理 Pod；ReplicaSet 更是几乎从不直接创建。
- **ReplicaSet** 保证任意时刻有指定数量的 Pod 副本在跑；它存在的前提是容器是临时的、失败需要重启、且副本数必须被守住。
- **Deployment** 与 ReplicaSet 结构相似（一组无唯一身份的相同 Pod），但多了滚动升级与回滚能力；RollingUpdate 会新建第二个 ReplicaSet，随新 Pod 就绪逐步抽空旧的，可用 `maxUnavailable` 与 `maxSurge` 控制切换节奏。
- **StatefulSet** 换来的是一组有身份的能力：稳定的唯一网络标识、稳定的持久存储、有序的部署与扩缩、有序的自动滚动更新——适合 Cassandra、MongoDB、MySQL、PostgreSQL 这类需要持久存储的负载。
- **Job** 是一次性任务（数据库迁移、维护操作、日志轮转），**CronJob** 则按 cron 表达式周期性创建 Job，并可限制并发数与保留的成功/失败 Job 数量。

## 导读

这篇是给 Kubernetes 新手的入门材料，回答的是「为什么我不该直接建 Pod，而应该建 Deployment」。作者用恒温器的类比解释了调谐循环，然后按 ReplicaSet → Deployment → StatefulSet → Job → CronJob 的顺序，把每种 Controller 解决的具体问题摊开：副本数怎么守、升级怎么不中断、有状态应用的身份和存储怎么保、一次性任务和定时任务怎么表达。它不深入实现细节，但把那层「该选哪个」的决策依据讲清楚了，尤其是 Deployment 的 RollingUpdate 如何通过两个 ReplicaSet 交接来避免停服。读完你能为常见工作负载挑对 Controller，并知道 `maxUnavailable`/`maxSurge` 这两个参数在调什么。

---

如果你是 [Kubernetes 新手](https://www.fairwinds.com/blog/22-essential-kubernetes-concepts)，最早需要熟悉的概念之一就是 Controller。大多数 Kubernetes 用户不会直接创建 Pod，而是创建 Deployment、CronJob、StatefulSet 或其他 Controller，由它们代为管理 Pod。

## Controller 基础

先说一些 Controller 的基础知识。[Kubernetes 文档](https://kubernetes.io/docs/concepts/architecture/controller/)用的例子是：Controller 就像你家的恒温器。旋钮的位置是它的期望状态，当前温度是它的实际状态，恒温器不断地加热或停止加热，努力让两者保持一致。Kubernetes Controller 就是这么工作的——它是一个循环，监视集群状态并在需要时做出变更，始终为维持你的期望状态而工作。

Controller 可以跟踪许多对象，包括：

- 有哪些工作负载在运行、跑在哪里
- 这些工作负载可用的资源
- 关于工作负载行为方式的策略（重启、升级、容错）

当 Controller 注意到实际状态与期望状态出现偏差时，它会向 Kubernetes API Server 发送消息，做出必要的变更。

Controller 不执行一次性动作，而是反复把实际状态拉回期望状态：

{{< figure src="/images/posts/cncf/095-kubernetes-controllers-basics/01-reconcile-loop.svg" caption="调谐循环的关键在于「幂等 + 可重复」：每次触发都重新读一遍实际状态再决定动作，因此同一事件被处理多次也不会把集群改坏。" >}}

## Controller 的类型

在我们的 Kubernetes 核心概念一文中，我们重点介绍了多种 Pod Controller，包括下面这些。接下来我们会深入讲最常用的四种。

- ReplicaSet —— ReplicaSet 创建一组稳定的 Pod，它们都运行同一个工作负载。你几乎永远不会直接创建它。
- Deployment —— Deployment 是把应用部署到 Kubernetes 上最常见的方式。它维护一个具有期望配置的 ReplicaSet，并额外提供管理更新与回滚的配置。
- StatefulSet —— StatefulSet 用于管理带持久存储的有状态应用。Pod 名称是持久的，重新调度后仍会保留（app-0、app-1）。存储会与替代的 Pod 保持关联，Pod 被删除时卷依然存在。
- Job —— Job 创建一个或多个短生命周期的 Pod，并期望它们成功终止。
- CronJob —— CronJob 按计划创建 Job。
- DaemonSet —— DaemonSet 确保所有（或部分）Node 上都运行一个 Pod 副本。当节点加入集群时，Pod 会被加到这些节点上；当节点从集群移除时，那些 Pod 会被垃圾回收。常用于 CNI、监控 agent、代理等系统进程。

## ReplicaSet

ReplicaSet 是一组多个完全相同的 Pod，它们没有唯一身份。ReplicaSet 的设计是为了解决两个需求：

- 容器是临时的。当它们失败时，我们需要它们的 Pod 重启。
- 我们需要运行确定数量的 Pod。如果其中一个被终止或失败，我们需要新的 Pod 被激活。

ReplicaSet 确保任意给定时刻都有指定数量的 Pod 副本在运行。即使你大概永远不会直接创建 ReplicaSet，它也是让你的 Kubernetes 基础设施保持运行的重要组成部分。

## Deployment

与 ReplicaSet 类似，Deployment 也是一组多个完全相同的 Pod，没有唯一身份。不过，Deployment 的升级与 patch 比 ReplicaSet 更容易。用户可以配置 Deployment 新版本的发布策略，从而以最小的停机时间推出变更。

例如，我们可能选择 RollingUpdate 策略。那么当我们更新 Deployment 时，会在现有 ReplicaSet 旁边创建第二个 ReplicaSet，随着新 ReplicaSet 中有更多 Pod 就绪，一些 Pod 会从旧 ReplicaSet 中移除，直到旧 ReplicaSet 为空并可被删除。我们甚至可以设置 [maxUnavailable 和 maxSurge](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment) 这样的参数来控制这次切换的机制。

> 💡 **译注**：RollingUpdate 之所以能做到不中断，靠的是「新旧两个 ReplicaSet 同时存在」这个中间态，而不是原地替换 Pod。这就带来一个常被忽略的约束：滚动期间集群必须能同时容纳新旧两批 Pod。`maxSurge` 控制允许多出多少个 Pod（需要额外资源），`maxUnavailable` 控制允许有多少个 Pod 暂时不可用（影响容量水位）。如果节点资源已经打满、`maxSurge` 又设成 0，那么滚动升级就必须先杀后起，可用容量会在升级过程中真实下降——这也是「升级时偶发 5xx」的常见根因。

## StatefulSet

Deployment 管理的是无状态应用，而 StatefulSet 对那些需要满足以下一项或多项要求的应用很有价值：

- 稳定、唯一的网络标识
- 稳定、持久的存储
- 有序、优雅的部署与扩缩
- 有序、自动的滚动更新

StatefulSet 为它管理的每个 Pod 保留唯一身份。当它需要重新调度这些 Pod 时，会沿用同一个身份。

在运行 Cassandra、MongoDB、MySQL、PostgreSQL 或任何其他使用持久存储的工作负载时，推荐使用 StatefulSet。它们能在扩缩和更新事件期间帮助维护状态，对维持高可用尤其有用。

## Job

Job 是短生命周期的工作负载，可用于执行单一任务。Job 会简单地创建一个或多个 Pod，并等待这些 Pod 成功结束。Job 对下面这类事情很有帮助：

- 运行数据库迁移
- 执行维护任务
- 轮转日志

Job 也可以并行运行多个 Pod，给你额外的吞吐量。

## CronJob

CronJob 就是按用户定义的计划运行 Job。你可以用 [cron 语法](https://en.wikipedia.org/wiki/Cron)提供计划，CronJob controller 会在计划要求时自动创建一个 Job。

CronJob controller 还允许你指定可以并发运行多少个 Job，以及保留多少个成功或失败的 Job 用于日志和调试。

## 小结

Kubernetes Controller 让你能在集群内运行和管理应用，是你要成功使用 Kubernetes 所必须理解的[核心概念](https://www.fairwinds.com/blog/22-essential-kubernetes-concepts)之一。

当然，要拥有一个生产就绪的集群，你还需要更多东西。如果你想创建一个完全可运维的 Kubernetes 集群，可以[看看我们关于这个主题的博客文章](https://www.fairwinds.com/blog/making-kubernetes-fully-operational)。或者，如果你正在学习 Kubernetes，可以看看我们的 [How to Kube](https://www.fairwinds.com/blog/tag/how-to-kube) 系列，它展示了围绕概念、工具、安全等方面的 Kubernetes 最佳实践。

## 总结

- **选型先看「身份」和「生命周期」两个维度**：Pod 之间可互换 → Deployment；每个 Pod 必须有稳定身份和独立存储 → StatefulSet；跑完就该退出 → Job/CronJob；每个节点都要有一份 → DaemonSet。
- **ReplicaSet 是底层积木，不是给人用的**。你写 Deployment，Deployment 生成 ReplicaSet，ReplicaSet 管 Pod——理解这三层关系，才能看懂滚动升级时为什么会有两个 ReplicaSet 并存。
- **StatefulSet 的「有序」是双刃剑**：默认按序号逐个创建/删除，故障恢复也因此更慢；它保证的是身份与存储的绑定，不是性能。
- **容易踩的坑**：把有状态应用塞进 Deployment（Pod 重建后卷和身份都变了）、给 CronJob 设了过短的周期却没有限制并发（`concurrencyPolicy` 与历史保留数会一起爆）、以及把 Job 当成常驻服务用。
- **适用边界**：本文只覆盖内置 Controller 的职责划分，不涉及 Operator / CRD 这类自定义 Controller——生产环境里复杂有状态中间件通常交给 Operator 而非裸 StatefulSet。
