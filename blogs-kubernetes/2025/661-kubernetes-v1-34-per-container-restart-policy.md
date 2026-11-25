# Kubernetes v1.34：对容器重启的更细粒度控制

> 原文标题：Kubernetes v1.34: Finer-Grained Control Over Container Restarts
> 原文链接：https://kubernetes.io/blog/2025/08/29/kubernetes-v1-34-per-container-restart-policy/
> 发布日期：2025-08-29

---

## 核心要点

- v1.34 引入 alpha 特性 **Container Restart Policy and Rules**（门控 `ContainerRestartRules`），允许为每个容器单独指定 `restartPolicy`，覆盖 Pod 级的全局策略。
- 新增 `restartPolicyRules`：按容器最后一次的退出码条件化决定是否重启，可区分"可重试错误"与"不可重试错误"。
- 一个约束：只要写了 `restartPolicyRules`，容器就必须同时显式声明自己的 `restartPolicy`，不能只靠 Pod 级继承。
- 三个典型场景：ML 训练任务用可重试退出码做原地重启以保留进度、init 容器只尝试一次、同一 Pod 内多容器各自不同的重启需求。
- 后续路线图包含"重启整个 Pod"等更多 action 与信号，仍在 SIG Node 讨论中。

## 导读

长期以来 `restartPolicy` 只有 Pod 级一档，所以"主容器失败要一直重启、init 容器失败就让它失败"这种需求根本写不出来。v1.34 的 `ContainerRestartRules` 把这个决定下沉到容器，并进一步允许按退出码做条件判断。文章先用一个 init 容器的例子讲清痛点，再给三个真实场景和三个可直接抄的 YAML，最后说明了门控怎么开、路线图往哪走。

---

随着 Kubernetes 1.34 发布，一项新的 alpha 特性被引入，让你对 Pod 内各容器的重启有更细粒度的控制。这项名为 **Container Restart Policy and Rules** 的特性允许你为每个容器单独指定重启策略，覆盖 Pod 的全局重启策略。此外，它还允许你根据退出码有条件地重启单个容器。该特性位于 alpha 门控 `ContainerRestartRules` 之后。

这是一个被要求了很久的特性。下面就来深入看看它如何工作、以及你可以怎么用。

## 单一重启策略的问题

在这个特性之前，`restartPolicy` 是在 Pod 级别设置的。这意味着 Pod 里所有容器共享同一个重启策略（`Always`、`OnFailure` 或 `Never`）。这在很多用例下够用，但在另一些场景里就构成了限制。

举个例：考虑一个 Pod，既有主应用容器，又有一个执行某些初始设置的 init 容器。你可能希望主容器失败后总是重启，但 init 容器只该跑一次、永不重启。在只有 Pod 级重启策略的情况下，这做不到。

下图对比了两代的控制粒度：

{{< figure src="/images/posts/kubernetes/661-kubernetes-v1-34-per-container-restart-policy/01-pod-vs-container.svg" caption="Pod 级 restartPolicy 让所有容器共享一种策略；容器级 restartPolicy 与 restartPolicyRules 把决定权下沉到单个容器和它的退出码。" >}}

## 引入容器级重启策略

有了新的 `ContainerRestartRules` 门控，你现在可以在 Pod 的 spec 里为每个容器指定 `restartPolicy`。你还可以定义 `restartPolicyRules`，按退出码控制是否重启。这给了你处理复杂场景所需的细粒度控制。

## 使用场景

下面看看几个容器级重启策略能带来收益的真实场景。

### 训练任务的原地重启

在 ML 研究中，编排大量长时间运行的 AI/ML 训练工作负载很常见。在这些场景里，工作负载失败不可避免。当一个工作负载以可重试的退出码失败时，你希望容器快速重启，而不是重新调度整个 Pod——那会消耗大量时间和资源。让失败的容器"原地"重启，对提升算力利用率至关重要。但容器只应在因可重试错误失败时才原地重启；否则，容器和 Pod 应该终止、并可能被重新调度。

现在通过容器级 `restartPolicyRules` 就能做到这一点。工作负载可以用不同的退出码来表示可重试与不可重试错误。有了 `restartPolicyRules`，工作负载可以快速原地重启，但只在错误可重试时。

### 只尝试一次的 init 容器

init 容器常用来为主容器做初始化工作，比如准备环境和凭据。有时你希望主容器总是被重启，但不希望初始化失败后被重试。

有了容器级 `restartPolicy`，这现在可行了。init 容器可以只执行一次，它的失败会被视为 Pod 失败。如果初始化成功，主容器则始终会被重启。

### 多容器 Pod

对于运行多个容器的 Pod，你可能对每个容器有不同的重启要求。有些容器有明确的成功定义，只应在失败时重启；另一些则需要始终重启。

现在通过容器级 `restartPolicy` 就能做到，允许各个容器拥有不同的重启策略。

## 如何使用

要使用这个新特性，你需要在运行 Kubernetes 1.34+ 的控制平面和工作节点上启用 `ContainerRestartRules` 门控。启用后，你可以在容器定义中指定 `restartPolicy` 和 `restartPolicyRules` 字段。

看几个例子。

### 示例 1：按特定退出码重启

在这个例子里，容器当且仅当以可重试错误失败（以退出码 42 表示）时才应重启。

为此，容器设置了 `restartPolicy: Never`，并附加一条重启策略规则，告诉 Kubernetes 如果它以退出码 42 退出，就原地重启该容器。

```
apiVersion: v1
kind: Pod
metadata:
  name: restart-on-exit-codes
  annotations:
    kubernetes.io/description: "This Pod only restart the container only when it exits with code 42."
spec:
  restartPolicy: Never
  containers:
  - name: restart-on-exit-codes
    image: docker.io/library/busybox:1.28
    command: ['sh', '-c', 'sleep 60 && exit 0']
    restartPolicy: Never     # Container restart policy must be specified if rules are specified
    restartPolicyRules:      # Only restart the container if it exits with code 42
    - action: Restart
      exitCodes:
        operator: In
        values: [42]
```

### 示例 2：只尝试一次的 init 容器

在这个例子里，Pod 应该在初始化成功后总是被重启，但初始化只应尝试一次。

为此，Pod 使用 `Always` 重启策略，而 `init-once` 这个 init 容器只尝试一次。如果它失败，Pod 就会失败。这样，初始化失败时 Pod 会失败，而一旦初始化成功，容器就可以一直运行下去。

```
apiVersion: v1
kind: Pod
metadata:
  name: fail-pod-if-init-fails
  annotations:
    kubernetes.io/description: "This Pod has an init container that runs only once. After initialization succeeds, the main container will always be restarted."
spec:
  restartPolicy: Always
  initContainers:
  - name: init-once      # This init container will only try once. If it fails, the Pod will fail.
    image: docker.io/library/busybox:1.28
    command: ['sh', '-c', 'echo "Failing initialization" && sleep 10 && exit 1']
    restartPolicy: Never
  containers:
  - name: main-container # This container will always be restarted once initialization succeeds.
    image: docker.io/library/busybox:1.28
    command: ['sh', '-c', 'sleep 1800 && exit 0']
```

### 示例 3：拥有不同重启策略的容器

在这个例子里，两个容器有不同的重启要求。一个应始终被重启，另一个只应在失败时重启。

这通过在两个容器上分别使用不同的容器级 `restartPolicy` 实现。

```
apiVersion: v1
kind: Pod
metadata:
  name: on-failure-pod
  annotations:
    kubernetes.io/description: "This Pod has two containers with different restart policies."
spec:
  containers:
  - name: restart-on-failure
    image: docker.io/library/busybox:1.28
    command: ['sh', '-c', 'echo "Not restarting after success" && sleep 10 && exit 0']
    restartPolicy: OnFailure
  - name: restart-always
    image: docker.io/library/busybox:1.28
    command: ['sh', '-c', 'echo "Always restarting" && sleep 1800 && exit 0']
    restartPolicy: Always
```

把规则与策略的优先级串起来看，一次退出是这样被判定的：

{{< figure src="/images/posts/kubernetes/661-kubernetes-v1-34-per-container-restart-policy/02-decision.svg" caption="判定顺序：先按 restartPolicyRules 匹配退出码，未命中再看容器级 restartPolicy，容器没设才回落到 Pod 级策略。" >}}

> 💡 **译注**：为什么"写了 rules 就必须写 restartPolicy"？因为 rules 只回答"命中时怎么办"，它并不提供"没命中时怎么办"的兜底。Kubernetes 不愿意替用户猜这个默认值（猜 `Always` 会让 `restartPolicy: Never` 的容器语义被悄悄改掉，猜 `Never` 又会掩盖配置遗漏），所以要求两者一起写清楚。这也是 alpha 阶段常见的做法：宁可让配置显式报错，也不引入隐式约定。

## 了解更多

- 阅读[容器重启策略](/docs/concepts/workloads/pods/pod-lifecycle/#container-restart-rules)的文档。
- 阅读 [Container Restart Rules](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/5307-container-restart-policy) 的 KEP。

## 路线图

更多用于重启 Pod 和容器的 action 与信号正在路上！尤其是，有计划加入对重启整个 Pod 的支持。这些特性的规划与讨论正在进行中。欢迎向 SIG Node 社区分享反馈或需求！

## 欢迎反馈

这是一个 alpha 特性，Kubernetes 项目很想听到你的反馈。请试用一下。该特性由 [SIG Node](https://github.com/Kubernetes/community/blob/master/sig-node/README.md) 推动。如果你有兴趣帮助开发这个特性、分享反馈，或者参与任何其他正在进行的 SIG Node 项目，请联系 SIG Node 社区！

你可以通过几种方式联系 SIG Node：

- Slack：[#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [公开的社区 Issue/PR](https://github.com/kubernetes/community/labels/sig%2Fnode)

## 总结

- **这个特性解决的是"一个 Pod 内策略不一致"的表达能力缺口**，而不是重启行为本身有变化：`Always` / `OnFailure` / `Never` 的语义完全没动，只是作用域可以缩小到单个容器。
- **`restartPolicyRules` 的价值在于把退出码变成契约**。训练框架只要约定"42 = 可重试"，就能让 kubelet 直接原地重启、不重调度 Pod，省下的是整个 Pod 重建的时间与调度开销。
- **init 容器"只跑一次"是最容易落地的用法**，它不依赖应用改造退出码语义，只要给 init 容器加一行 `restartPolicy: Never`。
- **注意门控与版本边界**：这是 alpha，`ContainerRestartRules` 要同时在控制平面和工作节点上开启才有意义——只开一半，行为会随 Pod 落在哪个节点而不同。
- **不要指望它替代 Job 的重试逻辑**：它管的是单容器退出后的即时行为，退避、重试上限、成功判定仍由 Job controller 负责，两者是叠加而非替代关系。
