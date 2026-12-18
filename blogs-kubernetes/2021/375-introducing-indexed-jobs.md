# 引入 Indexed Jobs

> 原文标题：Introducing Indexed Jobs
> 原文链接：https://kubernetes.io/blog/2021/04/19/introducing-indexed-jobs/
> 发布日期：2021-04-19
> 原文作者：Aldo Culquicondor（Google）

---

## 核心要点

- Kubernetes 1.21 给 Job 增加了 `spec.completionMode` 字段，取值为 `NonIndexed`（默认）和 `Indexed`（alpha，需在 kube-apiserver 与 kube-controller-manager 上开启 `IndexedJob` feature gate）。
- Indexed 模式的完成条件是「0 到 `.spec.completions-1` 的每个索引都有一个成功完成的 Pod」，而非「成功 Pod 数量凑够」。
- 每个 Pod 通过 `batch.kubernetes.io/job-completion-index` annotation 和 `JOB_COMPLETION_INDEX` 环境变量拿到自己的索引，同一索引不会被重复分配。
- 索引让 worker 可以静态切分数据，省掉任务队列、也省掉为了支持分片而修改二进制的麻烦。
- SIG Apps 正在讨论 `IndexedAndUnique` 模式，把索引直接编进 Pod 名字（类似 StatefulSet），为紧耦合 Pod 之间的互相通信铺路。

## 导读

并行 Job 的老问题是「谁来做分片」：Kubernetes 只知道要跑 N 个 Pod，不知道第几个 Pod 该处理哪块数据，于是大家要么引入任务队列，要么自己写一套协调逻辑。Indexed Jobs 把「第几个 worker」变成 Job API 的一等公民，索引由控制面分配并注入 Pod，worker 据此静态认领数据分片。这篇文章介绍这个 1.21 新增的 alpha 特性：两种完成模式的区别、如何声明一个 Indexed Job、以及 SIG Apps 后续想做的 `IndexedAndUnique`。

---

一旦你把一个非并行的 [Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) 容器化，让它在 Kubernetes 上跑起来是相当容易的，二进制都不需要改。但在跑并行分布式 Job 的多数场景里，你得另外搭一套系统，把工作划分给各个 worker。比如你可以架一个任务队列，[给每个 Pod 分配一个工作项](https://kubernetes.io/docs/tasks/job/coarse-parallel-processing-work-queue/)，或者[持续给每个 Pod 分配多个工作项，直到队列被取空](https://kubernetes.io/docs/tasks/job/fine-parallel-processing-work-queue/)。

Kubernetes 1.21 引入了一个新字段来控制 Job 的**完成模式**（completion mode）。这是一个配置项，让你控制 Pod 的完成情况如何影响 Job 的整体进度，目前有两个取值：

- `NonIndexed`（默认）：当成功完成的 Pod 数量达到 `.spec.completions` 指定的数量时，Job 就算完成。换句话说，每个 Pod 的完成彼此等价。在完成模式出现之前创建的任何 Job 都隐式属于 NonIndexed。
- `Indexed`：当 0 到 `.spec.completions-1` 的每个索引都关联到一个成功完成的 Pod 时，Job 才算完成。索引通过 `batch.kubernetes.io/job-completion-index` annotation 和 `JOB_COMPLETION_INDEX` 环境变量暴露给每个 Pod。

你可以直接开始使用 Indexed 完成模式的 Job（简称 Indexed Jobs），轻松起一个并行 Job。之后每个 worker Pod 都可以根据索引，静态地拿到属于自己的那份数据。这样一来，你既不用搭排队系统，甚至不用改二进制！

下图对比两种做法：

![任务队列模式需要在集群外维护一个队列服务、由 worker 竞争取任务；Indexed Job 由控制面把索引直接注入 Pod，分片在启动前就已确定。](/images/posts/kubernetes/375-introducing-indexed-jobs/01-queue-vs-indexed.svg)

> 💡 **译注**：为什么索引非要是「静态分配」的？因为很多数据处理框架——尤其是需要 shuffle、需要 worker 之间互相通信的——要求每个 worker 在启动那一刻就知道自己的身份（我是第几号分片），而不是启动后再去队列里抢一个任务号。队列模式把「身份」变成运行时的不确定值，Indexed Job 把它变回声明式字段，这才是能省掉一整套协调系统的根本原因。

## 创建一个 Indexed Job

要创建 Indexed Job，你只要在 Job spec 里加上 `completionMode: Indexed`，然后使用 `JOB_COMPLETION_INDEX` 环境变量即可。

```
apiVersion: batch/v1
kind: Job
metadata:
  name: 'sample-job'
spec:
  completions: 3
  parallelism: 3
  completionMode: Indexed
  template:
    spec:
      restartPolicy: Never
      containers:
      - command:
        - 'bash'
        - '-c'
        - 'echo "My partition: ${JOB_COMPLETION_INDEX}"'
        image: 'docker.io/library/bash'
        name: 'sample-load'
```

注意，完成模式在 1.21 中是 alpha 特性。要在集群里使用它，请确保在 [API server](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/) 和 [controller manager](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-controller-manager/) 上开启了 `IndexedJob` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)。

运行这个例子时，你会看到创建出的三个 Pod 各自拿到不同的完成索引。为了方便用户，控制面会设置 `JOB_COMPLETION_INDEX` 环境变量，但你也可以选择[自己设置](https://kubernetes.io/docs/tasks/inject-data-application/environment-variable-expose-pod-information/)，或者[把索引暴露成文件](https://kubernetes.io/docs/tasks/inject-data-application/downward-api-volume-expose-pod-information/)。

分步指南和更多示例见 [Indexed Job for parallel processing with static work assignment](https://kubernetes.io/docs/tasks/job/indexed-parallel-processing-static/)。

## 未来计划

SIG Apps 预想今后会有更多完成模式，为 Job API 开启更多用例。欢迎你在 [kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) 提 issue 给出建议。

具体来说，我们正在考虑一个 `IndexedAndUnique` 模式：索引不只是以 annotation 的形式提供，而是成为 Pod 名字的一部分，类似 [StatefulSet](/docs/concepts/workloads/controllers/statefulset/ "A StatefulSet manages deployment and scaling of a set of Pods, with durable storage and persistent identifiers for each Pod.")。这应该能让紧耦合的 Pod 之间更容易通信。欢迎到[这个 issue](https://github.com/kubernetes/kubernetes/issues/99497)加入讨论。

> 💡 **译注**：`IndexedAndUnique` 想解决的是「可寻址」问题。Indexed Job 的索引只存在于每个 Pod 自己的环境变量里，Pod A 无法直接找到 Pod B；StatefulSet 之所以能做集群，是因为 `web-0`、`web-1` 这种稳定主机名可以被 DNS 解析。把索引写进 Pod 名，等于给并行 Job 补上了这张寻址表——这是训练类负载（如参数服务器）迁移到 Kubernetes 的前提。

## 结语

Indexed Jobs 让你在并行 Job 的各个 worker 之间静态地划分工作。SIG Apps 希望这个特性能让更多批处理负载迁移到 Kubernetes 上来。

## 总结

- **它解决的是什么**：Kubernetes 原本只知道「要跑 N 个 Pod」，不知道「第几个 Pod 处理哪块数据」。Indexed 模式把索引变成 Job API 的一部分，worker 启动前就确定身份。
- **适用边界**：适合分片可以静态预分配、worker 之间需要互相知道的批处理负载；如果你的任务必须动态抢占、负载不均，任务队列仍然是更合适的选择。
- **别忘 feature gate**：1.21 里它是 alpha，`IndexedJob` 必须在 kube-apiserver 和 kube-controller-manager 上同时开启，只开会一半会出现控制器不认识索引的情况。
- **索引的三种读法**：环境变量 `JOB_COMPLETION_INDEX`（默认注入）、annotation `batch.kubernetes.io/job-completion-index`、或通过 Downward API 暴露成文件——选哪种取决于你的程序怎么读配置。
- **下一步**：`IndexedAndUnique` 会把索引编进 Pod 名，补上「可寻址」这块短板；在那之前，紧耦合的并行任务还是 StatefulSet 更顺手。
