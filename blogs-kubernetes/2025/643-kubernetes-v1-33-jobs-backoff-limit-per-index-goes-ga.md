# Kubernetes v1.33：Job 的按 Index 退避上限正式 GA

> 原文标题：Kubernetes v1.33: Job's Backoff Limit Per Index Goes GA
> 原文链接：https://kubernetes.io/blog/2025/05/13/kubernetes-v1-33-jobs-backoff-limit-per-index-goes-ga/
> 发布日期：2025-05-13
> 原文作者：Michał Woźniak（Google）

---

## 核心要点

- Kubernetes v1.33 中，*Backoff Limit Per Index*（按 index 的退避上限）正式达到 GA，`spec.backoffLimitPerIndex` 从 beta 转为稳定字段。
- 此前只有 `spec.backoffLimit` 一档预算，整个 Job 共享；一个快速失败的 index 会吃掉全部 Pod 失败额度，其他 index 就没机会跑了。
- 设了 `backoffLimitPerIndex` 后，Job 默认会执行**所有** index，失败预算按 index 各算各的。
- 两个配套旋钮：`spec.maxFailedIndexes` 限制失败 index 总数（超出则终止整个 Job），Pod Failure Policy 的 `FailIndex` 动作可以短路判定某个 index 直接失败。
- 越界的 index 会被记入 Job 的 `status.failedIndexes` 字段，可被上层控制器或运维脚本读取。

## 导读

并行批处理任务里最常见的误伤是「预算被抢」：10 个测试套件共享一份失败预算，第一个套件疯狂崩溃，剩下的套件连启动机会都没有。v1.33 的 GA 把这份预算从 Job 级下沉到 index 级，让每个 index 独立计数、独立重试，同时保留 `maxFailedIndexes` 作为 Job 级护栏。这篇短文给出字段语义、一个组合了 Pod Failure Policy 的完整示例，以及它和 1.31 那个 Pod Failure Policy GA 的关系。读完你能判断自己的 indexed Job 该不该迁移到按 index 的预算模型。

---

在 Kubernetes v1.33 中，*Backoff Limit Per Index* 特性达到正式可用（GA）。这篇博客介绍按 index 的退避上限特性及其收益。

## 关于按 index 的退避上限

在 Kubernetes 上跑工作负载时，你必须考虑 Pod 失败会影响工作负载完成的情形。理想情况下，工作负载应当能容忍瞬时失败并继续运行。

要在 Kubernetes Job 中实现容错，可以设置 `spec.backoffLimit` 字段。该字段指定可容忍的失败总数。

然而，对于每个 index 都被视为相互独立的工作负载，例如[易并行（embarassingly parallel）](https://en.wikipedia.org/wiki/Embarrassingly_parallel)负载，`spec.backoffLimit` 字段往往不够灵活。举例来说，你可能会用 [Indexed Job](https://kubernetes.io/docs/tasks/job/indexed-parallel-processing-static/) 里的一个 index 代表一套集成测试，从而并行跑多套测试。在这种设置下，一个快速失败的 index（测试套件）很可能耗尽你容忍 Pod 失败的全部预算，结果其他 index 根本跑不起来。

为了弥补这个局限，Kubernetes 引入了 *backoff limit per index*，允许你按 index 控制重试次数。

![三层失败预算：Job 共享的 backoffLimit 是 v1.33 之前唯一手段，backoffLimitPerIndex 把预算下沉到每个 index，maxFailedIndexes 则在 Job 层面再兜一道护栏，防止在整体已经不可救的情况下继续消耗算力。](/images/posts/kubernetes/643-kubernetes-v1-33-jobs-backoff-limit-per-index-goes-ga/02-budget-layers.svg)

## 按 index 的退避上限如何工作

要对 Indexed Job 使用 Backoff Limit Per Index，用 `spec.backoffLimitPerIndex` 字段指定每个 index 可容忍的 Pod 失败数。设置该字段后，Job 默认会执行所有 index。

此外，还可以细调错误处理：

- 通过设置 `spec.maxFailedIndexes` 字段，为失败的 index 总数设定上限。一旦超过该限制，整个 Job 被终止。
- 利用 [Pod Failure Policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy) 机制中的 `FailIndex` 动作，定义一条用于探测失败 index 的短路规则。

当可容忍的失败次数被超出时，Job 会将那个 index 标记为失败，并将其列入 Job 的 `status.failedIndexes` 字段。

> 💡 **译注**：为什么需要「按 index」而不是「按 Pod」？因为绝大多数并行批处理任务的失败是局部的——某个分片的数据坏了、某个测试套件本身不稳定，跟其余分片毫无关系。共享预算把局部失败放大成全局失败，而按 index 计数才与「每个 index 独立」这一语义对齐。`FailIndex` 的价值则在于避免浪费：如果退出码已经明确说明这个 index 无论重试多少次都会失败，就没必要再花时间重试。

### 示例

下面这段 Job spec 片段展示了如何把按 index 的退避上限与 *Pod Failure Policy* 特性组合起来：

```
completions: 10
parallelism: 10
completionMode: Indexed
backoffLimitPerIndex: 1
maxFailedIndexes: 5
podFailurePolicy:
  rules:
  - action: Ignore
    onPodConditions:
    - type: DisruptionTarget
  - action: FailIndex
    onExitCodes:
      operator: In
      values: [ 42 ]
```

在这个例子中，Job 按如下方式处理 Pod 失败：

- 忽略任何带有内置[中断状况（disruption condition）](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/#pod-disruption-conditions)（名为 `DisruptionTarget`）的失败 Pod。这些 Pod 不计入 Job 的退避上限。
- 如果失败 Pod 的任一容器以退出码 42 结束，则依据匹配到的 `FailIndex` 规则，将该 Pod 对应的 index 判定为失败。
- 对任意 index 的首次失败进行重试，除非该 index 是因匹配到 `FailIndex` 规则而失败。
- 如果失败的 index 数超过 5（由 `spec.maxFailedIndexes` 字段设置），则判定整个 Job 失败。

![一次 Pod 失败如何记账：podFailurePolicy 的规则按顺序匹配，命中 Ignore 则完全不消耗预算，命中 FailIndex 则立刻终结该 index，只有未命中任何规则时才走退避重试的缺省路径。](/images/posts/kubernetes/643-kubernetes-v1-33-jobs-backoff-limit-per-index-goes-ga/01-failure-branches.svg)

## 进一步了解

- 阅读与 Pod Failure Policy 特性密切相关的博客：[Kubernetes 1.31: Pod Failure Policy for Jobs Goes GA](https://kubernetes.io/blog/2024/08/19/kubernetes-1-31-pod-failure-policy-for-jobs-goes-ga/)
- 关于使用 Pod failure policy（包括 FailIndex 的用法）的实操指南，见 [Handling retriable and non-retriable pod failures with Pod failure policy](https://kubernetes.io/docs/tasks/job/pod-failure-policy/)
- 阅读 [Backoff limit per index](https://kubernetes.io/docs/concepts/workloads/controllers/job/#backoff-limit-per-index) 与 [Pod failure policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy) 的文档
- 阅读 [Backoff Limits Per Index For Indexed Jobs](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3850-backoff-limits-per-index-for-indexed-jobs) 的 KEP

## 参与进来

这项工作由 Kubernetes [batch 工作组](https://github.com/kubernetes/community/tree/master/wg-batch) 与 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 社区紧密协作推进并赞助。

如果你有兴趣参与该领域的新特性开发，建议订阅我们的 [Slack](https://kubernetes.slack.com/messages/wg-batch) 频道，并参加定期的社区会议。

---

## 总结

- **谁最需要它**：indexed Job 且每个 index 相互独立的场景——分片数据处理、多套集成测试、参数扫描。共享预算在这种形态下几乎总是错配的。
- **字段的分工**：`backoffLimitPerIndex` 决定单个 index 重试几次，`maxFailedIndexes` 决定整体何时放弃，`podFailurePolicy` 的 `FailIndex` 决定哪些失败根本不该重试。
- **别忘了 Ignore**：`DisruptionTarget` 这类因节点驱逐、抢占产生的失败，如果不加 Ignore 规则，会被算进重试预算，白白消耗预算。
- **可观测入口**：失败 index 的清单落在 `status.failedIndexes`，需要排查「到底哪几个分片坏了」时直接读这个字段，不必翻 Pod 事件。
- **迁移是最小改动**：已有 Job 只需补一个字段即可获得按 index 计数，不需要改动调度形态或镜像。

一句话概括：v1.33 把「失败预算」这件原本 Job 级的资源，变成了 index 级的资源。
