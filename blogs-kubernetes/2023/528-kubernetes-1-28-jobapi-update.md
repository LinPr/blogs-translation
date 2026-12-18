# Kubernetes 1.28：Job 失败处理的改进

> 原文标题：Kubernetes 1.28: Improved failure handling for Jobs
> 原文链接：https://kubernetes.io/blog/2023/08/21/kubernetes-1-28-jobapi-update/
> 发布日期：2023-08-21
> 原文作者：Kevin Hannon (G-Research), Michał Woźniak (Google)

---

## 核心要点

- Kubernetes 1.28 为 Job 带来两个 Alpha 特性：**Pod replacement policy**（`JobPodReplacementPolicy` 门控）和 **backoff limit per index**（`JobBackoffLimitPerIndex` 门控）。
- 默认行为下，Pod 一进入 terminating（有 `deletionTimestamp` 且相位为 `Pending`/`Running`）就会创建替代 Pod，导致同一 index 上短暂出现两个 Pod，JAX、TensorFlow 会因此报 `Duplicate task registration`。
- 设置 `spec.podReplacementPolicy: Failed` 后，只有旧 Pod 真正进入 `Failed` 相位才会补 Pod；配合自定义 Pod failure policy 时，这个值就是默认值。
- `backoff limit per index` 把重试预算从全局 `.spec.backoffLimit` 下放到每个 index，避免一个持续失败的 index 拖垮整个 Job、让后面的 index 根本没机会启动。
- 新字段 `.status.terminating` 暴露当前处于终止中的 Pod 数量，供 Kueue 这类外部队列控制器准确核算配额。
- 两个特性都服务于同一目标：让批处理用户能区分「可重试的偶发失败」和「不可重试的确定性失败」。

## 导读

对批处理用户来说，Job 最难用的地方不在于「Pod 挂了怎么办」，而在于「怎么控制挂掉之后发生什么」。这篇文章介绍 v1.28 新增的两个 Alpha 特性，它们延续了 Pod failure policy 的工作：Pod replacement policy 回答「什么时候补 Pod」，backoff limit per index 回答「重试预算按什么粒度记」。前者解决的是机器学习框架对「同一 index 只能有一个 Pod」的硬性要求，以及资源紧张时替代 Pod 抢占调度的问题；后者解决的是「一个坏掉的 index 耗尽全局重试次数，让整个 Job 提前失败」的问题。文中给出了完整的 YAML 示例和 `kubectl` 输出，可以直接照着重现。

---

这篇文章讨论 Kubernetes 1.28 中为改善批处理用户体验而新增的两个特性：[Pod replacement policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-replacement-policy) 和 [Backoff limit per index](https://kubernetes.io/docs/concepts/workloads/controllers/job/#backoff-limit-per-index)。

这两个特性延续了由 [Pod failure policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy) 开启的工作，目标是改进 Job 中 Pod 失败的处理方式。

## Pod replacement policy

默认情况下，当一个 Pod 进入终止状态（例如因为抢占或驱逐），Kubernetes 会立即创建一个替代 Pod。因此，两个 Pod 会在同一时间一起运行。从 API 的角度看，当 Pod 拥有 `deletionTimestamp` 且相位为 `Pending` 或 `Running` 时，就被认为处于终止中。

两个 Pod 同时运行的场景，对一些流行的机器学习框架来说是个问题，比如 TensorFlow 和 [JAX](https://jax.readthedocs.io/en/latest/)，它们要求对于给定的 index，同一时刻最多只有一个 Pod 在运行。如果某个 index 上有两个 Pod 在跑，TensorFlow 会给出这样的错误：

```
 /job:worker/task:4: Duplicate task registration with task_name=/job:worker/replica:0/task:4
```

更多细节见这个（[issue](https://github.com/kubernetes/kubernetes/issues/115844)）。

在上一个 Pod 完全终止之前就创建替代 Pod，在资源紧张或预算受限的集群里还会引发别的问题，例如：

- 尚在等待调度的 Pod 更难拿到集群资源——在现有 Pod 完全终止之前，Kubernetes 可能需要花很长时间才能找到可用节点。
- 如果启用了 cluster autoscaler，替代 Pod 可能触发不必要的扩容。

![两种行为的唯一差别在于「以什么为界」：默认以 Terminating 为界立即补 Pod，podReplacementPolicy: Failed 则等到旧 Pod 进入 Failed 相位才补，因此同一 index 上不会出现两个 Pod 并行。](/images/posts/kubernetes/528-kubernetes-1-28-jobapi-update/01-replacement-policy.svg)

### 如何使用？

这是一个 Alpha 特性，需要在集群中开启 `JobPodReplacementPolicy` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)来启用。

在集群中启用该特性后，创建一个指定 `podReplacementPolicy` 字段的新 Job 即可使用，如下所示：

```
kind: Job
metadata:
  name: new
  ...
spec:
  podReplacementPolicy: Failed
  ...
```

在这个 Job 中，Pod 只有在到达 `Failed` 相位后才会被替代，而不是在终止中就被替代。

此外，你可以检查 Job 的 `.status.terminating` 字段。该字段的值是当前归该 Job 所有、正处于终止中的 Pod 数量。

```
kubectl get jobs/myjob -o=jsonpath='{.items[*].status.terminating}'
```

```
3 # three Pods are terminating and have not yet reached the Failed phase
```

这对 Kueue 这类外部队列控制器特别有用：它们会持续统计 Job 正在运行的 Pod 所占用的配额，直到资源从当前处于终止中的 Job 上真正回收为止。

注意，当使用自定义的 [Pod failure policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy) 时，`podReplacementPolicy: Failed` 就是默认值。

## Backoff limit per index

默认情况下，[Indexed Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/#completion-mode) 的 Pod 失败次数都会计入由 `.spec.backoffLimit` 表示的全局重试上限。这意味着，如果存在一个持续失败的 index，它会被反复重启直到耗尽该上限。一旦上限达到，整个 Job 就被标记为失败，而有些 index 可能连启动的机会都没有。

对于希望对每个 index 的 Pod 失败独立处理的场景，这就有问题了。举例来说，如果你用 Indexed Job 跑集成测试，每个 index 对应一个测试套件，这时你可能想容忍偶发的 flake 测试，允许每个套件重试 1 到 2 次。但其中也可能存在某些有 bug 的套件，让对应的 index 持续失败。这种情况下，你大概更希望限制这些坏套件的重试次数，同时让其他套件正常完成。

该特性允许你：

- 即使部分 index 失败，也完成所有 index 的执行。
- 避免对持续失败的 index 做无意义的重试，从而更好地利用计算资源。

### 如何使用？

这是一个 Alpha 特性，需要在集群中开启 `JobBackoffLimitPerIndex` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)来启用。

在集群中启用该特性后，你就可以创建一个指定 `.spec.backoffLimitPerIndex` 字段的 Indexed Job 了。

#### 示例

下面的示例演示了如何用该特性确保 Job 执行完所有 index（前提是没有其他导致 Job 提前终止的原因，例如到达 `activeDeadlineSeconds` 超时，或被用户手动删除），并且失败次数按 index 分别控制。

```
apiVersion: batch/v1
kind: Job
metadata:
  name: job-backoff-limit-per-index-execute-all
spec:
  completions: 8
  parallelism: 2
  completionMode: Indexed
  backoffLimitPerIndex: 1
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: example # this example container returns an error, and fails,
                      # when it is run as the second or third index in any Job
                      # (even after a retry)        
        image: python
        command:
        - python3
        - -c
        - |
          import os, sys, time
          id = int(os.environ.get("JOB_COMPLETION_INDEX"))
          if id == 1 or id == 2:
            sys.exit(1)
          time.sleep(1)
```

现在，在 Job 结束后查看 Pod：

```
kubectl get pods -l job-name=job-backoff-limit-per-index-execute-all
```

会返回类似这样的输出：

```
NAME                                              READY   STATUS      RESTARTS   AGE
job-backoff-limit-per-index-execute-all-0-b26vc   0/1     Completed   0          49s
job-backoff-limit-per-index-execute-all-1-6j5gd   0/1     Error       0          49s
job-backoff-limit-per-index-execute-all-1-6wd82   0/1     Error       0          37s
job-backoff-limit-per-index-execute-all-2-c66hg   0/1     Error       0          32s
job-backoff-limit-per-index-execute-all-2-nf982   0/1     Error       0          43s
job-backoff-limit-per-index-execute-all-3-cxmhf   0/1     Completed   0          33s
job-backoff-limit-per-index-execute-all-4-9q6kq   0/1     Completed   0          28s
job-backoff-limit-per-index-execute-all-5-z9hqf   0/1     Completed   0          28s
job-backoff-limit-per-index-execute-all-6-tbkr8   0/1     Completed   0          23s
job-backoff-limit-per-index-execute-all-7-hxjsq   0/1     Completed   0          22s
```

此外，你还可以查看该 Job 的状态：

```
kubectl get jobs job-backoff-limit-per-index-fail-index -o yaml
```

输出结尾的 `status` 类似于：

```
  status:
    completedIndexes: 0,3-7
    failedIndexes: 1,2
    succeeded: 6
    failed: 4
    conditions:
    - message: Job has failed indexes
      reason: FailedIndexes
      status: "True"
      type: Failed
```

这里 index `1` 和 `2` 各自重试了一次。在两者各自第二次失败后，指定的 `.spec.backoffLimitPerIndex` 被超出，因此重试被停止。作为对比，如果关闭按 index 的 backoff，那么这些有 bug 的 index 会一直重试到全局 `backoffLimit` 被超出，然后整个 Job 被标记为失败，而有些编号更大的 index 甚至还没启动。

> 💡 **译注**：这两个特性解决的是同一个「粒度错配」问题。Pod 是 Job 的实现细节，而 index 才是用户心里的工作单元：一个 index 失败不代表这批活全废，但在老模型里所有 index 共用一份 `backoffLimit` 预算，谁失败得快谁就把预算吃光。把预算按 index 切开之后，失败语义才和用户的心智模型对上——这也是为什么失败状态要落成 `failedIndexes` 而不仅仅是 `failed: 4`。

## 如何了解更多？

- 阅读用户文档：[Pod replacement policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-replacement-policy)、[Backoff limit per index](https://kubernetes.io/docs/concepts/workloads/controllers/job/#backoff-limit-per-index) 以及 [Pod failure policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy)。
- 阅读对应的 KEP：[Pod Replacement Policy](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3939-allow-replacement-when-fully-terminated)、[Backoff limit per index](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3850-backoff-limits-per-index-for-indexed-jobs) 以及 [Pod failure policy](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3329-retriable-and-non-retriable-failures)。

## 参与其中

这些特性由 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 赞助。面向 Kubernetes 用户的批处理场景正在 [batch working group](https://github.com/kubernetes/community/tree/master/wg-batch) 中持续改进。工作组是相对短期的组织，聚焦特定目标。WG Batch 的目标是改善批处理工作负载用户的体验、支持批处理场景，并为常见用法增强 Job API。如果你感兴趣，欢迎通过订阅[邮件列表](https://groups.google.com/a/kubernetes.io/g/wg-batch)或在 [Slack](https://kubernetes.slack.com/messages/wg-batch) 上加入工作组。

## 致谢

和任何 Kubernetes 特性一样，从测试、报 bug 到审查代码，有很多人参与了这项工作。

如果没有 Aldo Culquicondor（Google）在整个 Kubernetes 生态中提供的出色领域知识与专业经验，我们无法完成这两个特性中的任何一个。

---

## 总结

- **Pod replacement policy 解决的是「并发度错误」**：`podReplacementPolicy: Failed` 把补 Pod 的时机从 Terminating 推迟到 Failed，保证同一 index 上不会同时跑两个 Pod。
- **backoff limit per index 解决的是「预算分配错误」**：重试次数从全局下放到 index，坏掉的 index 被单独截停，其余 index 照常跑完。
- **两者互补而非替代**：一个管 Pod 的生命周期替换时机，一个管失败计数的归属粒度，最终状态分别落在 `.status.terminating` 与 `.status.failedIndexes` 上。
- **注意默认值的连带变化**：一旦使用自定义 Pod failure policy，`podReplacementPolicy: Failed` 就成为默认行为，不要假设还是老语义。
- **v1.28 中两者均为 Alpha**：需要显式开启 `JobPodReplacementPolicy` / `JobBackoffLimitPerIndex`，生产环境使用前先验证。
