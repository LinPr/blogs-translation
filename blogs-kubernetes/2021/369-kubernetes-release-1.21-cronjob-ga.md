# Kubernetes 1.21：CronJob 正式 GA

> 原文标题：Kubernetes 1.21: CronJob Reaches GA
> 原文链接：https://kubernetes.io/blog/2021/04/09/kubernetes-release-1.21-cronjob-ga/
> 发布日期：2021-04-09
> 原文作者：Alay Patel (Red Hat), Maciej Szulik (Red Hat)

---

## 核心要点

- Kubernetes 1.21 中 CronJob 资源达到 general availability（GA），group version 为 `batch/v1`。
- 同步落地的是一个全新实现的 v2 控制器（1.20 引入 alpha、1.21 起默认启用），旧控制器采用「每 10 秒全量轮询 + 单 worker 线性遍历」。
- v2 控制器改用 shared informer 加队列：收到事件才入队，处理完按下次到期时间把 key 放回队列，不再做全量扫描，worker 数可横向扩展。
- 性能差距是数量级的：5120 个 CronJob 时旧控制器创建 20 个 Job 需要约 9 分钟、每轮约漏掉 8 次调度；新控制器在 6120 个 CronJob 下仍能零延迟建出 20 个 Job。
- 新控制器暴露直方图指标 `cronjob_controller_cronjob_job_creation_skew_duration_seconds`，用于监控「应当运行时间」与「Job 实际创建时间」的偏差。
- 要在 1.20 上提前试用，需为 kube-controller-manager 打开 `--feature-gate="CronJobControllerV2=true"`。

## 导读

CronJob 的 GA 不只是「把一个 beta API 提升为 v1」——API 本身没有大改，真正被替换的是它背后那个写于五年前的控制器。文章先讲清楚控制器在 Kubernetes 里的标准工作方式（watch → 入队 → 消费 → 收敛），再对比旧实现「定时扫全表」的写法为什么在大规模下必然崩，然后用一组 5120/6120 个 CronJob 的实测数据说明差距有多大。对写自己控制器的人来说，这是一篇现成的反面教材：同样的语义，架构选错，性能差三个数量级。

---

在 Kubernetes v1.21 中，[CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) 资源达到了 general availability（GA）。我们还通过实现新的控制器，显著改善了自 Kubernetes v1.19 以来 CronJob 的性能。

在 Kubernetes v1.20 中，我们为 CronJob 推出了一版修订过的 v2 控制器，最初作为 alpha 特性。Kubernetes 1.21 默认使用新的控制器，CronJob 资源本身现在也已是 GA（group version：`batch/v1`）。

本文会带你了解这次新开发背后的驱动力，简要介绍 Kubernetes 核心控制器的设计，并概述你能从这个改进后的控制器中得到什么。

推动这个 API 提升的动力来自 Kubernetes 的政策选择：[确保 API 走出 beta](https://kubernetes.io/blog/2020/08/21/moving-forward-from-beta/)。该政策旨在防止 API 陷入「永久 beta」状态。多年来，旧的 CronJob 控制器实现收到了社区的大量反馈，其中报告了若干广为人知的[问题](https://github.com/kubernetes/kubernetes/issues/82659)。

如果要把 CronJob 的 beta API 直接支持为 GA，现有控制器代码就需要大幅重写。于是 SIG Apps 社区决定引入一个新控制器，逐步替换掉旧的。

## 控制器是如何工作的？

Kubernetes [控制器](https://kubernetes.io/docs/concepts/architecture/controller/)是控制循环：它们 watch 集群中一个或多个资源的状态，然后在需要的地方做出变更或请求变更。每个控制器都试图把当前集群状态的一部分推向期望状态。

v1 CronJob 控制器的工作方式是：对集群中所有 CronJob 对象做周期性的轮询与清扫，以便对它们采取动作。这是一个单 worker 实现：每 10 秒取回所有 CronJob，逐个遍历，把它们同步到期望状态。这几乎是 5 年前控制器最初写就时的默认做法。事后看来，我们完全可以说，这种做法在大规模下会让 API server 过载。

如今，Kubernetes 里的每个核心控制器都必须遵循 [编写控制器（Writing Controllers）](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-api-machinery/controllers.md#readme) 中描述的准则。除了许多细节之外，该文档规定要使用 [shared informer](https://www.cncf.io/blog/2019/10/15/extend-kubernetes-via-a-shared-informer/)来「接收特定资源的增加、更新和删除通知」。一旦发生这类事件，相关对象就会被放入队列。worker 从队列中取出条目，一次处理一个。这种做法保证了一致性与可扩展性。

下图展示了信息从 Kubernetes API server 出发，经 shared informer 和队列，流向控制器主体（即负责执行核心功能的 reconciliation loop）的过程：

![标准控制器链路：informer 只把变化的对象交给队列，worker 取 key 处理，处理完按下次到期时间重新入队——没有任何一步需要遍历全部 CronJob。](/images/posts/kubernetes/369-kubernetes-release-1.21-cronjob-ga/01-controller-flow.svg)

CronJob 控制器 V2 使用了一个实现了 DelayingInterface 的队列来处理调度方面的事情。这个队列允许在特定时间间隔之后再处理某个元素。每当 CronJob 或其关联的 Job 发生变化，代表该 CronJob 的 key 就会被推入队列。主 handler 弹出这个 key，处理该 CronJob，完成后把 key 推回队列，等待下一个计划时间间隔。这立刻就是一个性能更好的实现，因为它不再需要对所有 CronJob 做线性扫描。除此之外，该控制器还可以通过增加并行处理 CronJob 的 worker 数量来扩展。

> 💡 **译注**：为什么 `DelayingInterface` 是关键？普通的 workqueue 只能「立刻处理」，而 CronJob 的天性是「在未来某个时刻处理」。如果队列不支持延迟，控制器就只能退化成定时轮询来发现「谁到期了」——这正是 v1 的病根。把「什么时候该处理」编码进队列，控制器就从「定时问一遍所有人」变成了「睡到该醒的时候再醒」，复杂度从 O(对象数 × 轮询频率) 降到 O(事件数)。

## 新控制器的性能影响

为了测试两个控制器的性能差异，我们使用一台 128 GiB 内存、64 vCPU 的虚拟机搭建了单节点 Kubernetes 集群。首先创建了一个示例工作负载：20 个每分钟运行一次的 CronJob，以及 2100 个每 20 小时运行一次的 CronJob。接下来几分钟内，我们又不断添加每 20 小时运行一次的 CronJob，每次 1000 个，直到总数达到 5120 个。

我们观察到：每增加 1000 个 CronJob，旧控制器在每个周期内调度 20 个 Job 就多花约 90 到 120 秒的实际耗时。也就是说，在 5120 个 CronJob 时，旧控制器创建 20 个 Job 大约需要 9 分钟。因此在每个周期内，大约有 8 次调度被错过。而采用了上文所述架构变更的新控制器，即便我们又追加了 1000 个 CronJob、总数达到 6120 个，它依然毫无延迟地创建了这 20 个 Job。

下图把两代实现的差别摆在了一起：

![v1 的耗时随 CronJob 总数线性增长，最终把调度窗口挤爆；v2 的耗时只与「这一轮有多少 key 到期」相关，与总量无关。](/images/posts/kubernetes/369-kubernetes-release-1.21-cronjob-ga/02-controller-compare.svg)

最后补充一点：新控制器暴露了一个直方图指标 `cronjob_controller_cronjob_job_creation_skew_duration_seconds`，它有助于监控 CronJob 计划运行时间与实际创建 Job 时间之间的差值。

希望以上描述足以说明：应当遵循 Kubernetes 项目中制定的准则与标准，即使是你自己写的控制器也一样。如前所述，从 Kubernetes v1.21 起新控制器默认开启；如果你想在上一个版本（1.20）里试试，可以为 kube-controller-manager 启用 `CronJobControllerV2` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)：`--feature-gate="CronJobControllerV2=true"`。

---

## 总结

- **GA 的是 API，重写的是控制器。** CronJob 的 group version 变为 `batch/v1`，而真正被更换的是背后那层实现：从「全量轮询」换成「事件驱动 + 延迟队列」。
- **性能差距来自架构而非优化。** 旧实现每 10 秒遍历全部 CronJob，耗时是 O(总数)；新实现只为到期的 key 唤醒 worker，耗时只与到期数量有关，所以在 6120 个对象时依然零延迟。
- **漏调度是静默故障。** 5120 个对象时旧控制器一轮耗时 9 分钟、漏掉约 8 次调度，用户看到的现象是「任务偶尔没跑」，而不是「控制器报错」——这类问题很难在压测之外被发现。
- **可观测性跟上了。** `cronjob_controller_cronjob_job_creation_skew_duration_seconds` 把「计划时间与实际创建时间的偏差」直接量化，可以作为 CronJob 健康度的首选指标。
- **这套做法对所有自定义控制器都成立。** 用 informer 接收增量、用队列解耦「何时处理」、用多个 worker 横向扩展，是 Kubernetes 核心控制器的通用范式，也是这段性能对比真正的教育意义。
- 一句话概括：同一个 CronJob 语义，换掉「定时扫全表」这一层实现，就从漏调度变成了线性可扩展。

