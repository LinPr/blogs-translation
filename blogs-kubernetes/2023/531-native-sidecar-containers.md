# Kubernetes v1.28：引入原生 sidecar 容器

> 原文标题：Kubernetes v1.28: Introducing native sidecar containers
> 原文链接：https://kubernetes.io/blog/2023/08/25/native-sidecar-containers/
> 发布日期：2023-08-25
> 原文作者：Todd Neal (AWS), Matthias Bertschy (ARMO), Sergey Kanzhelev (Google), Gunju Kim (NAVER), Shannon Kularathna (Google)

---

## 核心要点

- Kubernetes 1.28 给 init 容器新增可选字段 `restartPolicy`，在 `SidecarContainers` 特性门控开启时可用；字段唯一合法取值是 `Always`，这就是「原生 sidecar」。
- 语义三变：容器退出后自动重启；后续 init 容器在 `startupProbe` 成功后就启动，不必等 sidecar 退出；sidecar 的资源请求计入 Pod 总请求量。
- Pod 终止仍只由主容器决定，`restartPolicy: Always` 的 init 容器不会拖住 Pod 退出——这解决了「后置 main 容器方式」最大的坑。
- 收益最明显的是跑完即止的 Pod：Job、批处理与 AI/ML 工作负载，sidecar 不再阻塞 Job 完成，无需额外配置。
- Alpha 阶段已知两处缺陷：CPU/内存/设备/拓扑管理器不知道 sidecar 的额外用量；`kubectl describe node` 显示的资源用量偏低。
- 该特性处于 Alpha，官方建议只在短生命周期的测试集群开启门控；后续计划补上 termination ordering，让 sidecar 在主容器之后才终止。

## 导读

sidecar 模式在 Kubernetes 里存在了近十年，但一直是「用 init 容器或普通容器拼出来的约定」，而非 API 里的一等公民：用 init 容器则 sidecar 必须退出才能启动主容器，用普通容器则无法控制启动顺序、还可能拖住 Pod 终止。v1.28 的 `restartPolicy: Always` 为 init 容器补上了缺的那一半语义，让 sidecar 同时拥有确定启动顺序与「随 Pod 生命周期但不延长 Pod 生命周期」两个性质。这篇文章给出了字段用法、四个典型场景、从旧模型迁移的方法，以及 Alpha 阶段必须知道的资源核算与 `kubectl describe node` 两处已知问题。

---

这篇文章介绍如何使用新的 sidecar 特性。它让 init 容器变得可重启，并在 Kubernetes 1.28 中以 Alpha 阶段提供。我们希望得到你的反馈，以便尽快让这个特性毕业。

「sidecar」这个概念几乎从 Kubernetes 诞生之初就存在了。2015 年，一篇关于[复合容器](https://kubernetes.io/blog/2015/06/the-distributed-system-toolkit-patterns/)的博客文章把 sidecar 描述为「扩展并增强『主』容器」的附加容器。如今 sidecar 容器已经成为常见的 Kubernetes 部署模式，常被用作网络代理或日志系统的组成部分。但到目前为止，sidecar 一直是用户自己套用的一种做法，Kubernetes 并没有原生支持。缺乏原生支持带来了一些使用上的摩擦，这个增强提案（KEP）的目标正是解决它。

## 1.28 里的 sidecar 容器是什么？

Kubernetes 1.28 为 [init 容器](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/)新增了 `restartPolicy` 字段，在 `SidecarContainers` [特性门控](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)开启时可用。

```
apiVersion: v1
kind: Pod
spec:
  initContainers:
  - name: secret-fetch
    image: secret-fetch:1.0
  - name: network-proxy
    image: network-proxy:1.0
    restartPolicy: Always
  containers:
  ...
```

该字段是可选的，一旦设置，唯一合法的取值是 `Always`。设置它会按如下方式改变 init 容器的行为：

- 容器退出后会被重启
- 后续的 init 容器在 [startupProbe](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/#define-startup-probes) 成功完成后立即启动，而不是等这个可重启的 init 容器退出
- Pod 的资源用量计算方式改变：可重启 init 容器的资源现在会被加到主容器的资源请求总和里

[Pod 终止](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination)依然只取决于主容器。`restartPolicy` 为 `Always` 的 init 容器（也就是 sidecar）不会在主容器退出后阻止 Pod 终止。

可重启 init 容器的以下性质，使它们非常适合 sidecar 部署模式：

- 无论是否设置 `restartPolicy`，init 容器都有明确规定的启动顺序，因此你可以确保 sidecar 在 manifest 中排在它之后的任何容器之前启动。
- sidecar 容器不会延长 Pod 的生命周期，因此你可以在短生命周期的 Pod 中使用它们，而无需改动 Pod 生命周期。
- sidecar 容器在退出后会被重启，这提升了韧性，也让你可以用 sidecar 提供主容器可以更可靠消费的服务。

下图对比了三种把 sidecar 塞进 Pod 的方式，差别集中在「谁能控制启动顺序」与「谁决定 Pod 何时能终止」：

![三种 sidecar 形态的对比：init 容器方式保证顺序但会卡住主容器启动；普通容器方式不卡启动却无法保证顺序、还可能拖住终止；1.28 的 restartPolicy: Always 同时拿到确定顺序与不延长 Pod 生命周期。](/images/posts/kubernetes/531-native-sidecar-containers/01-sidecar-lifetime.svg)

## 什么时候用 sidecar 容器

对于下面这些工作负载，你可能会发现内置 sidecar 容器很有用：

- **批处理或 AI/ML 工作负载**，以及其他跑到完成就结束的 Pod。这类工作负载受益最明显。
- **网络代理**，在任何其他容器之前启动。manifest 中随后运行的每个容器都可以使用代理容器提供的服务。具体做法参见 [Kubernetes Native sidecars in Istio 博客](https://istio.io/latest/blog/2023/native-sidecars/)。
- **日志收集容器**，现在可以在任何其他容器之前启动，并一直运行到 Pod 终止。这提升了 Pod 内日志收集的可靠性。
- **Job**，可以为任何目的使用 sidecar，而 Job 的完成不会被运行中的 sidecar 阻塞。这一行为无需任何额外配置。

## 1.28 之前用户是怎么实现 sidecar 行为的？

在 sidecar 特性出现之前，可用的实现方式取决于你希望的 sidecar 生命周期：

- **sidecar 生命周期短于 Pod 生命周期**：使用 init 容器，它提供明确的启动顺序。但 sidecar 必须退出，其他 init 容器和主 Pod 容器才能启动。
- **sidecar 生命周期等于 Pod 生命周期**：在 Pod 中使用一个与工作负载容器并行运行的主容器。这种方式无法控制启动顺序，而且 sidecar 容器可能在工作负载容器退出后阻止 Pod 终止。

内置 sidecar 特性解决的是「生命周期等于 Pod 生命周期」这个用例，并额外带来以下好处：

- 提供对启动顺序的控制
- 不阻塞 Pod 终止

## 把已有的 sidecar 迁移到新模型

在 Alpha 阶段，我们建议只在[短生命周期测试集群](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#feature-stages)中开启 sidecar 特性门控。如果你已有一个被配置成主容器、以便在 Pod 整个生命周期内运行的 sidecar，可以把它移到 Pod spec 的 `initContainers` 段落，并赋予 `restartPolicy: Always`。多数情况下 sidecar 会像以前一样工作，同时还额外获得明确的启动顺序，并且不再延长 Pod 生命周期。

## 已知问题

内置 sidecar 容器的 Alpha 版本有以下已知问题，我们会在特性晋级 Beta 之前解决它们：

- CPU、内存、设备和拓扑管理器不知道 sidecar 容器的生命周期与额外资源用量，会按「Pod 的资源请求比实际更低」来运作。
- 使用 sidecar 时 `kubectl describe node` 的输出不正确。它显示的资源用量低于实际用量，因为没有采用针对 sidecar 容器的新资源用量计算方式。

> 💡 **译注**：第一条已知问题不只是「数字不准」这么轻。CPU 管理器与拓扑管理器依据 Pod 的资源请求做绑核与 NUMA 对齐决策，一旦它们没把 sidecar 的请求算进去，节点上就会出现事实上的超卖：kubelet 以为还有余量，实际已被 sidecar 占走，而绑核的结果又建立在这个错误数字之上，事后很难对上账。这也是官方把该特性锁在 Alpha、只允许在短生命周期测试集群试用的直接原因。

## 我们需要你的反馈！

在 Alpha 阶段，我们希望你在自己的环境中试用 sidecar 容器，遇到 bug 或摩擦点就提 issue。我们尤其关心以下方面的反馈：

- 关闭（shutdown）顺序，特别是多个 sidecar 同时运行时
- 崩溃 sidecar 的 backoff 超时调整
- sidecar 运行期间 Pod 的 readiness 与 liveness 探针行为

提 issue 请见 [Kubernetes GitHub 仓库](https://github.com/kubernetes/kubernetes/issues/new/choose)。

## 下一步

除了要解决的已知问题，我们正在为 sidecar 与主容器增加终止顺序。这将确保 sidecar 容器只在 Pod 的主容器退出之后才终止。

我们很高兴看到 sidecar 特性进入 Kubernetes，并期待你的反馈。

## 致谢

最初的 KEP 写就至今已过去多年，如果遗漏了这些年参与此特性的任何人，我们在此致歉。以下名单是我们尽力整理的对这项工作的贡献者。

- [mrunalp](https://github.com/mrunalp/)：设计讨论与评审
- [thockin](https://github.com/thockin/)：API 讨论与多年支持
- [bobbypage](https://github.com/bobbypage)：评审
- [smarterclayton](https://github.com/smarterclayton)：细致评审与反馈
- [howardjohn](https://github.com/howardjohn)：多年反馈，并在实现早期就试用
- [derekwaynecarr](https://github.com/derekwaynecarr) 与 [dchen1107](https://github.com/dchen1107)：领导工作
- [jpbetz](https://github.com/Jpbetz)：API 与终止顺序设计，以及代码评审
- [Joseph-Irving](https://github.com/Joseph-Irving) 与 [rata](https://github.com/rata)：多年前的早期迭代设计与评审
- [swatisehgal](https://github.com/swatisehgal) 与 [ffromani](https://github.com/ffromani)：资源管理器影响的早期反馈
- [alculquicondor](https://github.com/Alculquicondor)：关于处理调度器版本偏差的反馈
- [wojtek-t](https://github.com/Wojtek-t)：KEP 的 PRR 评审
- [ahg-g](https://github.com/ahg-g)：KEP 中调度器部分的评审
- [adisky](https://github.com/Adisky)：Job 完成问题

## 更多信息

- 阅读 Kubernetes 文档中的 [sidecar 容器 API](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/#api-for-sidecar-containers)
- 阅读 [Sidecar KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-node/753-sidecar-containers/README.md)

---

## 总结

- **原生 sidecar 的本质是给 init 容器加一个 `restartPolicy: Always`**。它不是新资源、新字段族，而是在 init 容器的既有语义上补齐「退出后重启」这一条，从而同时拿到确定启动顺序和不延长 Pod 生命周期。
- **它精确瞄准了旧方案的空缺**：init 容器方式管不住生命周期，主容器方式管不住启动顺序；新模型把两者的优点合到了一起。
- **对跑完即止的 Pod 收益最大**。Job、批处理、AI/ML 训练这类工作负载过去常被 sidecar 阻塞完成或拖住终止，现在无需额外配置即可解决。
- **Alpha 阶段的两个坑都跟资源核算有关**：设备/拓扑管理器与 `kubectl describe node` 尚未理解 sidecar 的额外开销，容量规划时不能只看节点上报的空闲量。
- 适合现在动手的场景是短生命周期的测试集群；生产环境等 Beta（含 termination ordering）更稳妥。
