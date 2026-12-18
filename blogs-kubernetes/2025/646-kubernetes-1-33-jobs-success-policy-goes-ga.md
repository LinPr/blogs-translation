# Kubernetes 1.33：Job 的 SuccessPolicy 正式 GA

> 原文标题：Kubernetes 1.33: Job's SuccessPolicy Goes GA
> 原文链接：https://kubernetes.io/blog/2025/05/15/kubernetes-1-33-jobs-success-policy-goes-ga/
> 发布日期：2025-05-15

---

## 核心要点

- Job *success policy* 随 v1.33 正式 GA，`.spec.successPolicy` 成为稳定字段，但仍只对 **indexed Job** 生效。
- 它解决的问题是「leader 成功即整体成功」：MPI 这类 leader-follower 负载中，leader 结束时 follower 往往还不知道自己该退出，此前必须所有 Pod 都成功 Job 才算成功。
- 规则有两种写法：`succeededIndexes` 指定必须成功的 index 列表，`succeededCount` 指定成功 index 的最小数量。
- 命中任一规则后，Job controller 先给 Job status 加上 `SuccessCriteriaMet` condition，再清理并终止**所有** Pod（含仍在运行的），最后才置 `Complete`。
- 该字段对科学仿真、AI/ML 与 HPC 批处理负载价值最大——这些场景通常只需「特定数量」的实验成功，而非全部成功。

## 导读

批处理作业的成功判定，长期被「全部 Pod 成功」这一条规则垄断着，这对 leader-follower 结构极不友好：leader 一旦跑完，结果其实已经确定，但 follower 还在空转等着被结束，Job 却因为「有 Pod 没成功」而卡住。v1.33 GA 的 success policy 把这个判定权交回给用户——你可以说「第 0 个 index 成功就够了」，也可以说「成功 1 个就算数」。这篇短文给出两种规则的写法、命中之后 Job 状态如何一步步推进到 `Complete`，以及为什么它只对 indexed Job 开放。读完你能为自己的 HPC / 训练类 Job 写出一条合理的提前退出条件。

---

代表 Kubernetes 项目，我很高兴地宣布 Job 的 *success policy*（成功策略）作为 v1.33 发布的一部分晋升为正式可用（GA）。

## 关于 Job 的 Success Policy

在批处理负载中，你可能想使用类似 [MPI](https://en.wikipedia.org/wiki/Message_Passing_Interface) 的 leader-follower 模式——由 leader 控制整个执行过程，包括 follower 的生命周期。

在这种情况下，即使某些 index 失败了，你也可能希望把 Job 标记为成功。不幸的是，一个没有使用 success policy 的 leader-follower 型 Kubernetes Job，在多数情况下必须要求**所有** Pod 都成功结束，该 Job 才能达到整体的成功状态。

对 Kubernetes Job 而言，API 允许你通过 `.spec.successPolicy` 字段指定提前退出条件（`.spec.successPolicy` 字段只能用于 [indexed Job](https://kubernetes.io/docs/concept/workloads/controllers/job/#completion-mode)）。该字段用一组规则来描述条件，既可以用 Job 的成功 index 列表来表达，也可以定义所需成功 index 的最小数量。

这个新晋稳定的字段对科学仿真、AI/ML 与高性能计算（HPC）批处理负载尤其有价值。这些领域的用户常常跑大量实验，可能只需要其中特定数量的实验成功，而不要求全部成功。在这种情况下，leader index 的失败才是唯一相关的 Job 退出条件，单个 follower Pod 的结果只通过 leader index 的状态被间接处理。而且，follower 并不知道自己什么时候可以终止。

一旦 Job 满足任意一条 **Success Policy**，Job 就会被标记为成功，并且所有 Pod（包括仍在运行中的）都会被终止。

![命中 success policy 之后的状态推进：job-controller 先写入 SuccessCriteriaMet 这个 condition，随即启动清理与终止（含仍在运行的 Pod），等清理完成后才置为 Complete——中间状态的存在是为了让「已判定成功」和「已收拾干净」两件事可区分。](/images/posts/kubernetes/646-kubernetes-1-33-jobs-success-policy-goes-ga/01-success-state-flow.svg)

## 如何工作

下面是 Job 清单的一处摘录，使用 `.successPolicy.rules[0].succeededCount`，展示了一个使用自定义成功策略的例子：

```
  parallelism: 10
  completions: 10
  completionMode: Indexed
  successPolicy:
    rules:
    - succeededCount: 1
```

这里，只要有一个 index 成功（不论它的编号是多少），Job 就被标记为成功。此外，你还可以在 `.successPolicy.rules[0].succeededCount` 中对 index 编号加以约束，如下所示：

```
parallelism: 10
completions: 10
completionMode: Indexed
successPolicy:
  rules:
  - succeededIndexes: 0 # index of the leader Pod
    succeededCount: 1
```

这个例子表明，一旦某个特定 index 的 Pod（Pod index 0）成功，Job 就会被标记为成功。

> 💡 **译注**：为什么必须把 `succeededIndexes` 和 `succeededCount` 组合起来用？单独写 `succeededIndexes: 0` 表达的是「index 0 必须成功」，但它并不自动蕴含「成功一个就收工」；配上 `succeededCount: 1` 之后，语义才闭合为「在 index 0 成功这个前提下，累计成功数达到 1 即判定整体成功」。少了后半句，Job 仍可能按 `.spec.completions` 一直等到全部 index 完成，提前退出就失效了。

一旦 Job 命中 `successPolicy` 中的某条规则，或依据 `.spec.completions` 达成了它的 `Complete` 判据，kube-controller-manager 中的 Job controller 就会在 Job 的 status 上添加 `SuccessCriteriaMet` condition。此后，job-controller 会对带有 `SuccessCriteriaMet` condition 的 Job 启动 Pod 的清理与终止。最终，当 job-controller 完成清理与终止后，Job 获得 `Complete` condition。

## 进一步了解

- 阅读 [success policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#success-policy) 的文档。
- 阅读 [Job success/completion policy](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3998-job-success-completion-policy) 的 KEP。

## 参与进来

这项工作由 Kubernetes [batch 工作组](https://github.com/kubernetes/community/tree/master/wg-batch) 主导，并与 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 社区紧密协作。

如果你有兴趣参与该领域的新特性开发，建议订阅我们的 [Slack](https://kubernetes.slack.com/messages/wg-batch) 频道，并参加定期的社区会议。

---

## 总结

- **适用形态有明确边界**：只有 indexed Job 能设置 `.spec.successPolicy`；普通（非 indexed）Job 想提前退出，仍然只能靠 `.spec.completions` 或外部控制器删掉 Job。
- **两种规则解决两类问题**：`succeededIndexes` 回答「哪个 index 必须成功」（leader 语义），`succeededCount` 回答「成功几个就够」（样本量语义）；组合使用才能表达「leader 成功即收工」。
- **状态推进是两段式**：先 `SuccessCriteriaMet`，再 `Complete`。观察 Job 卡在 `SuccessCriteriaMet` 通常意味着 Pod 清理还没结束（例如某个 Pod 忽略了终止信号），而不是成功判定出了问题。
- **follower 不需要自己判断何时退出**：这正是该特性的价值——leader 结束触发整体判定，由 job-controller 统一终止剩余 Pod，避免 follower 各自猜结束条件带来的竞态。
- **典型场景**：MPI 训练、参数扫描、科学仿真这类「跑到一个可用结果就可以停」的作业，比「必须全部成功」的语义更贴近真实需求。

一句话概括：success policy 把「什么时候算成功」从 Job API 的硬编码规则，变成了用户可以声明的提前退出条件。
