# Kubernetes v1.35：用原地 Pod 重启换来新的效率水平

> 原文标题：Kubernetes v1.35: New level of efficiency with in-place Pod restart
> 原文链接：https://kubernetes.io/blog/2026/01/02/kubernetes-v1-35-restart-all-containers/
> 发布日期：2026-01-02
> 原文作者：Yuan Wang、Giuseppe Tinti Tomio、Sergey Kanzhelev

---

## 核心要点

- Kubernetes 1.35 新增 `RestartAllContainers` 动作（Alpha，门控 `RestartAllContainersOnContainerExits`），命中的容器退出后 kubelet 原地重启整个 Pod。
- 原地重启保留 Pod 的 UID、IP、网络命名空间、sandbox、设备与全部卷（含 `emptyDir` 与 PVC 挂载），只把启动序列从头重放一遍。
- 重启会**重新执行所有 init 容器**，随后是 sidecar 与业务容器；所有容器（包括此前成功或失败的）都会重启，与各自的 `restartPolicy` 无关。
- 大规模 AI/ML 训练是主要目标场景：1000 节点、每节点一个 Pod 时，整体删建重建的浪费估算可达每月 10 万美元。
- 官方基准显示，混合恢复策略（只重建坏 Pod、其余原地重启）可把恢复开销从**分钟级降到数秒级**。
- 两个硬性约束：kubelet **不执行 `preStop` 钩子**，且应用必须可重入、外部工具必须能接受 init 容器重跑。

## 导读

「重启一个容器」和「重置整个 Pod」是两件事，而 Kubernetes 过去只有前者的精细控制、后者的粗暴手段。1.35 把中间那一档补上了：当某个容器以特定退出码退出时，可以让 kubelet 把整个 Pod 原地重来一遍，而不惊动调度器。对 AI/ML 训练这类对 Pod 身份和挂载有强依赖的负载，这意味着恢复时间从分钟级压到秒级，也意味着可以基于 Pod 身份做节点级缓存。本文讲清这个动作解决什么问题、保留了哪些资源、重放序列包含什么，以及为什么 `preStop` 会被跳过。

---

Kubernetes 1.35 的发布带来了一个强有力的新特性，提供了一项被反复要求的能力：触发整个 Pod 的原地（in-place）重启。这个特性叫 *Restart All Containers*（在 1.35 中为 Alpha），它给出了一种高效重置 Pod 状态的方式，相比删除并重建整个 Pod 这种资源开销巨大的做法要划算得多。该特性对 AI/ML 负载尤其有用：它让应用开发者可以专注于核心的训练逻辑，而把复杂的故障处理与恢复机制交给 sidecar 和声明式的 Kubernetes 配置。有了 `RestartAllContainers` 以及其他已规划好的增强，Kubernetes 会继续为构建最灵活、最健壮、最高效的 AI/ML 平台添砖加瓦。

要启用这项新功能，需要打开 `RestartAllContainersOnContainerExits` 特性门控。这个 Alpha 特性扩展了 [*Container Restart Rules* 特性](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#container-restart-rules)，后者已在 Kubernetes 1.35 晋级 Beta。

## 问题所在：单个容器重启不够用，而重建 Pod 又太贵

Kubernetes 长期以来支持 Pod 级别的重启策略（`restartPolicy`），后来也支持了[单个容器级别的重启策略](https://kubernetes.io/blog/2025/08/29/kubernetes-v1-34-per-container-restart-policy/)。这些策略非常适合处理单个、隔离进程的崩溃。但很多现代应用有着更复杂的容器间依赖。例如：

- **init 容器**通过挂载卷或生成配置文件来准备环境。如果主应用容器破坏了这套环境，只重启那一个容器是不够的，整个初始化流程必须重新跑一遍。
- **watcher sidecar** 监视系统健康。如果它检测到一种不可恢复但可重试的错误状态，就需要让主应用容器从干净状态重新开始。
- 某个管理远程资源的 **sidecar** 挂了。即便这个 sidecar 自行重启，主容器仍可能卡在访问一条已过期或已失效的连接上。

在所有这些情况下，期望的动作都不是重启单个容器，而是重启全部容器。此前，唯一能做到这一点的方法是删掉 Pod，让控制器（比如 Job 或 ReplicaSet）创建一个新的。这个过程又慢又贵，要牵扯调度器、节点资源分配，以及网络与存储的重新初始化。

在处理大规模 AI/ML 负载（1000 个及以上节点、每节点一个 Pod）时，这种低效会变得更糟。这类同步负载有一个常见需求：一旦发生故障（例如某个节点崩溃），整个集群里的所有 Pod 都必须被重建以重置状态，训练才能继续，即便其他 Pod 并没有被故障直接影响。同时删除、创建、调度数千个 Pod 会造成巨大的瓶颈。这种故障的估算开销是[每月浪费 10 万美元的资源](https://docs.google.com/document/d/16zexVooHKPc80F4dVtUjDYK9DOpkVPRNfSv0zRtfFpk/edit?tab=t.0#bookmark=id.qwqcnzf96avw)。

要为 AI/ML 训练任务处理这类故障，需要一套同时触及训练框架与 Kubernetes 的复杂集成，而这样的集成往往既脆弱又费事。本特性引入了一种 Kubernetes 原生的解决方案，提升了系统健壮性，也让应用开发者可以专注于核心训练逻辑。

原地重启 Pod 的另一个主要好处是：让 Pod 留在原先被分配的节点上，还能带来进一步的优化空间。例如，可以实现与特定 Pod 身份绑定的节点级缓存——而当 Pod 被不必要地重建到别的节点上时，这是不可能做到的。

## 引入 `RestartAllContainers` 动作

为解决上述问题，Kubernetes v1.35 在容器重启规则中新增了一个动作：`RestartAllContainers`。当某个容器的退出方式匹配到带该动作的规则时，kubelet 会发起一次快速、**原地**的 Pod 重启。

这种原地重启之所以非常高效，是因为它保留了 Pod 最重要的那些资源：

- Pod 的 UID、IP 地址与网络命名空间。
- Pod 的 sandbox 以及任何已挂载的设备。
- 全部卷，包括 `emptyDir` 以及来自 PVC 的挂载卷。

在终止所有运行中的容器之后，Pod 的启动序列会从头开始重新执行。这意味着所有 **init 容器**会按顺序再跑一遍，随后是 sidecar 与普通容器，从而保证在已知良好的环境中得到一次完全全新的启动。除了临时容器（ephemeral containers，它们会被终止）之外，其他所有容器——包括此前已成功或已失败的容器——都会被重启，与它们各自的 `restartPolicy` 无关。

> 💡 **译注**：为什么要「连 init 容器一起重跑」，而不是只把业务容器重启一遍？因为这套机制要修的是**状态污染**，不是进程崩溃。单容器重启假设「环境还是好的，只是进程坏了」；而 init 容器干的恰恰是造环境（挂卷、拉凭据、写配置），一旦环境被业务容器写坏，只重启业务容器等于让它继续在坏环境上跑。把启动序列整体重放，才真正回到「刚被调度到这个节点时」的那一 刻。代价随之而来：init 容器必须**幂等**且耗时可控，因为它不再只跑一次。同理，`preStop` 被跳过也符合这个设计——`preStop` 的语义是「Pod 即将离开、给个机会优雅收尾」，而这里的语义是「就地重置、别走」，sandbox 与网络命名空间都要留着，钩子里那些摘流量、注销注册的逻辑若照常执行，反而会把还活着的 Pod 摘出去。所以设计上要求容器能接受突然终止，而不是依赖优雅退出。

下图对比了两种重置 Pod 的方式在保留资源上的差别：

![删 Pod 重建会丢掉 Pod 身份、网络命名空间与全部挂载；RestartAllContainers 保留这些，只重放容器启动序列。](/images/posts/kubernetes/696-kubernetes-v1-35-restart-all-containers/01-vs-recreate.svg)

下图把一次原地重启的执行顺序串起来：

![容器以匹配规则的退出码退出后，kubelet 终止全部容器（不执行 preStop），再从 init 容器开始重放启动序列。](/images/posts/kubernetes/696-kubernetes-v1-35-restart-all-containers/02-restart-sequence.svg)

## 使用场景

### 1. 为 ML/批处理任务提供高效重启

对 ML 训练任务来说，[故障时重新调度 worker Pod](https://kubernetes.io/blog/2025/07/03/navigating-failures-in-pods-with-devices/#roadmap-for-failure-modes-container-code-failed) 是一次昂贵操作，会浪费宝贵的算力资源。在一个 1000 节点的训练集群上，重新调度的开销[每月可浪费超过 10 万美元的计算资源](https://docs.google.com/document/d/16zexVooHKPc80F4dVtUjDYK9DOpkVPRNfSv0zRtfFpk/edit?tab=t.0#bookmark=id.qwqcnzf96avw)。

借助 `RestartAllContainers` 动作，你可以用一套快得多的混合恢复策略来解决这个问题：只重建那些「坏」Pod（例如落在不健康节点上的 Pod），而对剩余健康 Pod 触发 `RestartAllContainers`。基准测试显示，这能把恢复开销[从分钟级降到数秒级](https://docs.google.com/document/d/16zexVooHKPc80F4dVtUjDYK9DOpkVPRNfSv0zRtfFpk/edit?tab=t.0#bookmark=id.cwkee8kar0i5)。

借助原地重启，watcher sidecar 可以监视主训练进程。如果遇到某个特定的、可重试的错误，watcher 可以用一个约定的退出码退出，从而触发 worker Pod 的快速重置，让它从最近的 checkpoint 恢复，全程不惊动 Job 控制器。这项能力现在由 Kubernetes 原生支持。

关于后续开发与 JobSet 特性的更多细节，参见 [KEP-467 JobSet in-place restart](https://github.com/kubernetes-sigs/jobset/issues/467)。

```
apiVersion: v1
kind: Pod
metadata:
  name: ml-worker-pod
spec:
  restartPolicy: Never
  initContainers:
  # This init container will re-run on every in-place restart
  - name: setup-environment
    image: my-repo/setup-worker:1.0
  - name: watcher-sidecar
    image: my-repo/watcher:1.0
    restartPolicy: Always
    restartPolicyRules:
    - action: RestartAllContainers
      exitCodes:
        operator: In
        # A specific exit code from the watcher triggers a full pod restart
        values: [88]
  containers:
  - name: main-application
    image: my-repo/training-app:1.0
```

### 2. 重跑 init 容器以恢复干净状态

设想这样一种场景：某个 init 容器负责获取凭据或准备共享卷。如果主应用以某种方式失败并破坏了这份共享状态，你就需要[让 init 容器重新运行](https://github.com/kubernetes/enhancements/issues/3676)。

通过配置主应用在检测到这类破坏时以特定退出码退出，你可以触发 `RestartAllContainers` 动作，从而保证 init 容器在应用重启之前先完成一次干净的准备工作。

### 3. 应对高频的同类任务执行

有些场景下，任务最好用一次 Pod 执行来表示，而每个任务都需要一次干净的执行。任务可能是游戏会话后端，也可能是某个队列条目的处理。如果任务频率很高，跑完 Pod 创建、调度、初始化的整个周期就实在太贵了，尤其是任务本身可能很短。能够从头重启所有容器，为这类场景提供了一种 Kubernetes 原生的处理方式，而不必自研方案或框架。

## 如何使用

要试用该特性，你必须在使用 Kubernetes v1.35+ 的集群组件（API server 与 kubelet）上开启 `RestartAllContainersOnContainerExits` 特性门控。这个 Alpha 特性扩展了 `ContainerRestartRules` 特性，后者已在 1.35 晋级 Beta 并默认开启。

开启之后，你可以给任意容器（init、sidecar 或普通容器）添加 `restartPolicyRules`，并使用 `RestartAllContainers` 动作。

该特性在设计上能方便地用在既有应用上。不过，如果应用没有遵循某些最佳实践，可能会给应用自身或可观测性工具带来问题。开启该特性时，请确认所有容器都是可重入的，并且外部工具已经准备好接受 init 容器重跑。此外，重启所有容器时 kubelet **不会**执行 `preStop` 钩子。这意味着容器必须被设计成能在不依赖 `preStop` 钩子做优雅退出的前提下处理突然终止。

## 观察重启过程

为了让这个过程可观测，Pod 状态中新增了一个条件：`AllContainersRestarting`。当重启被触发时，该条件变为 `True`；当所有容器都已终止、Pod 准备重新开始其生命周期时，它会变回 `False`。这为用户和其他集群组件提供了一个关于 Pod 状态的清晰信号。

因此动作而被重启的所有容器，其重启次数都会在容器状态中加一。

## 了解更多

- 阅读 [Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#restart-all-containers) 的官方文档。
- 阅读 [KEP-5532: Restart All Containers on Container Exits](https://kep.k8s.io/5532) 中的详细提案。
- 阅读 [JobSet issue #467](https://github.com/kubernetes-sigs/jobset/issues/467) 中关于 JobSet 原地重启的提案。

## 我们想听听你的反馈！

作为 Alpha 特性，`RestartAllContainers` 已经可以供你试验，欢迎提出任何用例与反馈。该特性由 [SIG Node](https://github.com/kubernetes/community/blob/master/sig-node/README.md) 社区推动。如果你有兴趣参与、分享想法或做贡献，欢迎加入我们！

你可以通过这些渠道联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)

---

## 总结

- **它补的是中间那一档粒度**：从「重启容器」到「删除 Pod」之间，过去没有选项；1.35 给了第三档「原地重置整个 Pod」，代价是重放启动序列，收益是不动调度器、不动网络、不动卷。
- **init 容器重跑是核心语义，也是主要风险**：正因为要回到干净状态，init 容器必须再执行一遍；这意味着 init 容器要幂等、耗时可控，而且那些「init 只跑一次」的外部假设都要复查。
- **`preStop` 不执行必须提前对齐**：依赖 `preStop` 做优雅退出（刷缓冲、摘流量、注销）的应用，在这个动作下会被直接切断。要么业务侧兜底，要么就别让它命中 `RestartAllContainers` 规则。
- **适用面比 AI/ML 更宽**：高频短任务（游戏会话后端、队列消费）同样是受益者——它们要的不是新 Pod，而是干净的一次执行环境。
- **可观测性靠 `AllContainersRestarting` 条件加重启计数**：判断是否处于重启中看 Pod condition，判断发生了多少次看容器重启计数，两者配合能区分「反复重启」和「正在重启」。
