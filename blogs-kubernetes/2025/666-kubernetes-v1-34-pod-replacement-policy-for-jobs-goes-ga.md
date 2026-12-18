# Kubernetes v1.34：Job 的 Pod 替换策略正式 GA

> 原文标题：Kubernetes v1.34: Pod Replacement Policy for Jobs Goes GA
> 原文链接：https://kubernetes.io/blog/2025/09/05/kubernetes-v1-34-pod-replacement-policy-for-jobs-goes-ga/
> 发布日期：2025-09-05

---

## 核心要点

- Job 的 *Pod replacement policy* 在 v1.34 正式 GA，对应字段是 `.spec.podReplacementPolicy`。
- 默认值 `TerminatingOrFailed` 会在 Pod 刚开始终止时就创建替代 Pod，导致并行数短暂超过 `spec.parallelism`，Indexed Job 下同一 index 可能出现两个 Pod。
- 新策略 `Failed` 只在旧 Pod 完全终止并进入 `Failed` 阶段后才创建替代 Pod，代价是这段等待期内少一个 Worker。
- 对 TensorFlow、JAX 这类要求「每个 worker index 恰好一个 Pod」的框架，`Failed` 直接消除了 `Duplicate task registration` 一类报错。
- 若 Job 配置了 Pod Failure Policy，`podReplacementPolicy` 强制为 `Failed`，不允许其他取值。
- 用 `kubectl get job <name> -o=jsonpath='{.status.terminating}'` 可以看当前有多少 Pod 正在终止。

## 导读

Job controller 的默认行为是「一看到 Pod 有 deletion timestamp 就补一个新的」，这在多数场景下没问题，但对分布式训练这类对成员数量敏感的负载是个隐患：旧 Pod 还没走、新 Pod 已经来了，同一个 index 上短暂出现两个成员，框架侧的成员注册会直接报错。v1.34 GA 的 Pod replacement policy 把这个时机交给用户控制——`TerminatingOrFailed` 换启动速度，`Failed` 换成员唯一性。本文用一次手工 `kubectl delete` 演示两种策略下 Pod 列表的真实差异。

---

在 Kubernetes v1.34 中，*Pod replacement policy* 特性已达到正式可用（GA）。本文介绍 Pod replacement policy 这个特性，以及如何在你的 Job 中使用它。

## 关于 Pod Replacement Policy

默认情况下，Job controller 一旦发现 Pod 失败或开始终止（即带有 deletion timestamp），就会立即重建 Pod。

因此，当一些 Pod 正在终止时，一个 Job 的运行中 Pod 总数可能会暂时超过指定的 `parallelism`。对 Indexed Job 而言，这甚至意味着同一个 index 上同时有多个 Pod 在运行。

这种行为对许多工作负载来说运转良好，但在某些情况下会带来问题。

例如，TensorFlow、[JAX](https://jax.readthedocs.io/en/latest/) 这类流行的机器学习框架，期望每个 worker index 恰好对应一个 Pod。如果两个 Pod 同时运行，你可能会遇到这样的错误：

```
/job:worker/task:4: Duplicate task registration with task_name=/job:worker/replica:0/task:4
```

此外，在旧 Pod 完全终止之前就启动替代 Pod，还会导致：

- kube-scheduler 调度延迟，因为节点仍被占用。
- 为了容纳替代 Pod 而发生不必要的集群扩容。
- [Kueue](https://kueue.sigs.k8s.io/) 这类工作负载编排器的配额检查被暂时绕过。

有了 Pod replacement policy，Kubernetes 让你控制控制平面何时替换正在终止的 Pod，帮助你避免这些问题。

## Pod Replacement Policy 如何工作

这项增强意味着 Kubernetes 中的 Job 拥有了一个可选字段 `.spec.podReplacementPolicy`。你可以从两种策略中选一个：

- `TerminatingOrFailed`（默认）：Pod 一旦开始终止就替换。
- `Failed`：只有当 Pod 完全终止并转入 `Failed` 阶段后才替换。

把策略设为 `Failed`，可以确保新 Pod 只在前一个 Pod 彻底终止之后才被创建。

对于配置了 Pod Failure Policy 的 Job，`podReplacementPolicy` 的默认值就是 `Failed`，且不允许其他取值。关于 Job 的 Pod Failure Policy，见 [Pod Failure Policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy)。

你可以通过检查 Job 的 `.status.terminating` 字段，了解当前有多少 Pod 正在终止：

```
kubectl get job myjob -o=jsonpath='{.status.terminating}'
```

下图对比两种策略在同一段时间窗口内的行为差别：

![t0 到 t1 是旧 Pod 「开始终止 → 完全终止」的窗口：默认策略在 t0 就补 Pod，并行数可短暂超过 parallelism、同一 index 出现两个 Pod；Failed 策略把补 Pod 推到 t1，用这段等待换成员唯一性。](/images/posts/kubernetes/666-kubernetes-v1-34-pod-replacement-policy-for-jobs-goes-ga/01-replacement-timeline.svg)

## 示例

下面是一个 Job 示例，它执行任务两次（`spec.completions: 2`）、并行执行（`spec.parallelism: 2`），并且只在 Pod 完全终止后才替换（`spec.podReplacementPolicy: Failed`）：

```
apiVersion: batch/v1
kind: Job
metadata:
  name: example-job
spec:
  completions: 2
  parallelism: 2
  podReplacementPolicy: Failed
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: worker
        image: your-image
```

如果一个 Pod 收到 SIGTERM 信号（删除、驱逐、抢占……），它就开始终止。当容器以优雅的方式处理终止时，清理过程可能持续一段时间。

Job 启动后，我们会看到两个 Pod 在运行：

```
kubectl get pods

NAME                READY   STATUS    RESTARTS   AGE
example-job-qr8kf   1/1     Running   0          2s
example-job-stvb4   1/1     Running   0          2s
```

现在删掉其中一个 Pod（`example-job-qr8kf`）。

在 `TerminatingOrFailed` 策略下，只要一个 Pod（`example-job-qr8kf`）开始终止，Job controller 就立刻创建一个新 Pod（`example-job-b59zk`）来替代它：

```
kubectl get pods

NAME                READY   STATUS        RESTARTS   AGE
example-job-b59zk   1/1     Running       0          1s
example-job-qr8kf   1/1     Terminating   0          17s
example-job-stvb4   1/1     Running       0          17s
```

在 `Failed` 策略下，旧 Pod（`example-job-qr8kf`）终止期间不会创建新 Pod（`example-job-b59zk`）：

```
kubectl get pods

NAME                READY   STATUS        RESTARTS   AGE
example-job-qr8kf   1/1     Terminating   0          17s
example-job-stvb4   1/1     Running       0          17s
```

当正在终止的 Pod 完全转入 `Failed` 阶段后，新 Pod 才会被创建：

```
kubectl get pods

NAME                READY   STATUS    RESTARTS   AGE
example-job-b59zk   1/1     Running   0          1s
example-job-stvb4   1/1     Running   0          25s
```

> 💡 **译注**：为什么 `Failed` 策略能保证「同一 index 只有一个 Pod」，而默认策略不能？关键在于替换的触发条件。`TerminatingOrFailed` 只看 Pod 是否带上了 deletion timestamp——那一刻旧 Pod 的容器可能还在跑、可能还在向同伴发心跳，但 controller 已经按「它走了」处理并开始补人。`Failed` 则要求 `.status.phase` 真正落到 `Failed`，这个状态只有在容器进程退出、Pod 的 sandbox 与镜像层都回收之后才会出现。所以 `Failed` 换来的不是更快的收敛，而是「旧成员在框架里彻底消失」这个前提，代价就是这段优雅终止期（比如 30 秒的 `terminationGracePeriodSeconds`）里 Job 少一个 Worker。

## 如何进一步了解？

- 阅读面向用户的文档：[Pod Replacement Policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-replacement-policy)、[Backoff Limit per Index](https://kubernetes.io/docs/concepts/workloads/controllers/job/#backoff-limit-per-index) 和 [Pod Failure Policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy)。
- 阅读相关 KEP：[Pod Replacement Policy](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3939-allow-replacement-when-fully-terminated)、[Backoff Limit per Index](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3850-backoff-limits-per-index-for-indexed-jobs) 和 [Pod Failure Policy](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3329-retriable-and-non-retriable-failures)。

## 致谢

与任何 Kubernetes 特性一样，从测试、提交 bug 到评审代码，有许多人参与了这项工作。

在这个特性历经两年走向稳定之际，我们要感谢以下各位：

- [Kevin Hannon](https://github.com/kannon92) —— 撰写了 KEP 与最初的实现。
- [Michał Woźniak](https://github.com/mimowo) —— 提供指导、带教与评审。
- [Aldo Culquicondor](https://github.com/alculquicondor) —— 提供指导、带教与评审。
- [Maciej Szulik](https://github.com/soltysh) —— 提供指导、带教与评审。
- [Dejan Zele Pejchev](https://github.com/dejanzele) —— 接手该特性，并把它从 Alpha 一路推进到 Beta 再到 GA。

## 参与进来

这项工作由 Kubernetes [batch 工作组](https://github.com/kubernetes/community/tree/master/wg-batch)主导，并与 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 社区紧密协作。

如果你有兴趣参与该领域的新特性开发，建议订阅我们的 [Slack](https://kubernetes.slack.com/messages/wg-batch) 频道并参加定期的社区会议。

---

## 总结

- **默认行为没变，只是现在可以改了。** `TerminatingOrFailed` 仍是默认值，升级到 v1.34 不会改变既有 Job 的行为，新策略需要显式声明。
- **选 `Failed` 是三件事的交换**：换来同一 index 的成员唯一性、不再有并行数溢出、避免节点被旧 Pod 占着导致无谓扩容；付出的是优雅终止期内的算力空窗。
- **`Failed` 是分布式训练的安全默认值**，尤其配合 Indexed Job 使用时——TensorFlow/JAX 的 `Duplicate task registration` 报错正是这个策略要消除的现象。
- **和 Pod Failure Policy 绑定**：一旦启用了 Pod Failure Policy，`podReplacementPolicy` 只能是 `Failed`，这两个字段的语义在设计上是耦合的。
- **排查时看 `.status.terminating`**：它能直接告诉你此刻有几个 Pod 处在「已判死但还没退干净」的状态，是理解 Job 为何暂时缺人的第一手依据。
