# Kubernetes 1.26：PodDisruptionBudget 保护下的不健康 Pod 驱逐策略

> 原文标题：Kubernetes 1.26: Eviction policy for unhealthy pods guarded by PodDisruptionBudgets
> 原文链接：https://kubernetes.io/blog/2023/01/06/unhealthy-pod-eviction-policy-for-pdbs/
> 发布日期：2023-01-06
> 原文作者：Filip Křepinský (Red Hat), Morten Torkildsen (Google), Ravi Gudimetla (Apple)

---

## 核心要点

- Kubernetes v1.26 给 PodDisruptionBudget（PDB）新增实验性字段 `.spec.unhealthyPodEvictionPolicy`，取值为 `IfHealthyBudget`（默认）或 `AlwaysAllow`。
- 默认策略下，只要某个应用的所有 Pod 都不健康，任何驱逐请求都会因为「违反 PDB」而失败，`kubectl drain` 在这类节点上完全推不动。
- `AlwaysAllow` 让不健康 Pod 总能被驱逐，牺牲「最后一点可用性保护」换取集群维护可以自动化推进。
- 该特性是 Alpha，需要在 kube-apiserver 上开启 `PDBUnhealthyPodEvictionPolicy` feature gate 才能使用。
- 策略只作用于「不健康 Pod」这一分支：健康 Pod 的驱逐仍然严格受 `.status.currentHealthy` 不低于 `.status.desiredHealthy` 的约束。
- 对有状态、持有底层资源或存储的关键负载，仍建议保留 `IfHealthyBudget`，避免一次 drain 就把数据面清空。

## 导读

PDB 的初衷是「驱逐一个 Pod 之前先确认还有足够的健康副本」，于是它默认把「不健康 Pod」也算进保护范围——毕竟正在崩溃循环的 Pod 一旦被删，应用就彻底没得救了。这个保守选择在真实运维里撞上一堵墙：当应用所有 Pod 都卡在 `CrashLoopBackOff` 时，PDB 会拒绝一切驱逐，节点 drain 永远无法完成，管理员只能手动绕过 PDB。v1.26 引入的 `unhealthyPodEvictionPolicy` 把这个决策权交回给应用所有者：你可以选择继续保守，也可以声明「这个应用的可用性我用 best effort 扛，先让集群能维护」。如果你正用 PDB 守着有状态服务，这篇文章讲清了新字段能解决什么、代价是什么，以及什么时候不该打开它。

---

确保对应用的干扰不影响其可用性，并不是一件简单的事。上个月发布的 Kubernetes v1.26 允许你为 [PodDisruptionBudget](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/#pod-disruption-budgets)（PDB）指定*不健康 Pod 的驱逐策略*，帮你在节点管理操作期间维持这种可用性。本文会深入介绍为 PDB 引入的这些改动，以及它们如何给应用所有者更大的干扰管理灵活性。

## 它解决了什么问题？

由 API 发起的 Pod 驱逐会尊重 PodDisruptionBudget（PDB）。这意味着：针对某个 Pod 的驱逐请求所代表的[自愿干扰](https://kubernetes.io/docs/concepts/scheduling-eviction/#pod-disruption)，不应打断受保护的应用，PDB 的 `.status.currentHealthy` 也不应低于 `.status.desiredHealthy`。正在运行但不[健康](https://kubernetes.io/docs/tasks/run-application/configure-pdb/#healthiness-of-a-pod)的 Pod 不计入 PDB 状态，但只有在应用没有被干扰的情况下，才允许驱逐它们。这有助于让已被干扰或尚未启动的应用尽快恢复可用，而不会因为驱逐造成额外停机。

遗憾的是，这给希望「不做任何人工干预就能 drain 节点」的集群管理员带来了麻烦。行为异常、Pod 处于 `CrashLoopBackOff` 状态（由 bug 或配置错误导致）的应用，或者干脆一直无法进入 Ready 的 Pod，会让这件事难上加难。当一个应用的所有 Pod 都不健康时，任何驱逐请求都会因为违反 PDB 而失败。在这种情况下，节点 drain 无法取得任何进展。

另一方面，也有用户依赖现有行为，目的是：

- 防止删除「守护底层资源或存储」的 Pod 而造成数据丢失
- 为自己的应用争取尽可能好的可用性

Kubernetes 1.26 为 PodDisruptionBudget API 引入了一个新的实验性字段：`.spec.unhealthyPodEvictionPolicy`。启用后，这个字段让你可以同时满足上面两种需求。

## 它是如何工作的？

API 发起的驱逐是触发 Pod 优雅终止的流程。这个流程可以由直接调用 API、执行 `kubectl drain` 命令或集群中的其他角色发起。在整个过程中，每一次 Pod 移除都会咨询相应的 PDB，以确保集群中始终运行着足够数量的 Pod。

下面的策略让 PDB 的作者能更好地控制这个流程如何处理不健康 Pod。

有两种策略可选：`IfHealthyBudget` 和 `AlwaysAllow`。

前者 `IfHealthyBudget` 沿用现有行为，也就是你默认得到的那种「最佳可用性」：只有当应用还保有至少 `.status.desiredHealthy` 个可用 Pod 时，它的不健康 Pod 才可以被干扰。

把 PDB 的 `spec.unhealthyPodEvictionPolicy` 字段设为 `AlwaysAllow`，则表示你为应用选择了 best effort 可用性。在这个策略下，不健康 Pod 总是可以被驱逐。这会让集群的维护与升级更容易。

我们认为 `AlwaysAllow` 通常会是更好的选择，但对某些关键工作负载，你可能仍然希望连不健康 Pod 也保护起来，不让它们被节点 drain 或其他形式的 API 驱逐。

下面这张流程图给出一次驱逐请求要经过的判断路径：

![kubectl drain 或直接调 API 产生的驱逐请求，都要先过 PDB 这道关；Pod 健康时按 budget 放行，不健康时才轮到 unhealthyPodEvictionPolicy 决定。](/images/posts/kubernetes/488-unhealthy-pod-eviction-policy-for-pdbs/01-eviction-path.svg)

两种策略的差异浓缩在一张对比图里：

![IfHealthyBudget 保住最后一份可用性，代价是全部 Pod 不健康时 drain 会卡死；AlwaysAllow 让维护总能推进，代价是可能失去正在抢救中的副本。](/images/posts/kubernetes/488-unhealthy-pod-eviction-policy-for-pdbs/02-policy-compare.svg)

## 我该如何使用它？

这是一个 Alpha 特性，意味着你必须为 kube-apiserver 开启 `PDBUnhealthyPodEvictionPolicy` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)，通过命令行参数 `--feature-gates=PDBUnhealthyPodEvictionPolicy=true` 来启用。

下面是一个例子。假设你已经在集群里开启了该 feature gate，并且已经定义了一个运行普通 Web 服务器的 Deployment，你给这个 Deployment 的 Pod 打了 `app: nginx` 标签。你想限制可避免的干扰，同时你也清楚 best effort 可用性对这个应用来说已经足够。你决定即使这些 Web 服务器 Pod 不健康也允许驱逐。于是你创建一个 PDB 来守护这个应用，并为其不健康 Pod 的驱逐指定 `AlwaysAllow` 策略：

```
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: nginx-pdb
spec:
  selector:
    matchLabels:
      app: nginx
  maxUnavailable: 1
  unhealthyPodEvictionPolicy: AlwaysAllow
```

> 💡 **译注**：为什么这个开关必须交给应用所有者，而不是集群管理员？因为「不健康 Pod 是不是还有价值」只有应用侧知道：对无状态 Web 服务，一个 `CrashLoopBackOff` 的副本删了再重建纯赚；但对跑着主库或持有 PVC 的有状态 Pod，删掉可能意味着数据面直接归零。PDB 原本用一个统一规则（谁都不许动）覆盖了这两种完全相反的需求，`unhealthyPodEvictionPolicy` 就是把这条规则变成本地可调的参数——注意它只影响「不健康」这一分支，健康的副本数下限依旧由 `desiredHealthy` 守着，所以这不是「关掉 PDB」，而是「在 PDB 已经失效的那部分场景里换个策略」。

## 我可以在哪里了解更多？

- 阅读 KEP：[Unhealthy Pod Eviction Policy for PDBs](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3017-pod-healthy-policy-for-pdb)
- 阅读文档：PodDisruptionBudget 的[不健康 Pod 驱逐策略](https://kubernetes.io/docs/tasks/run-application/configure-pdb/#unhealthy-pod-eviction-policy)
- 查阅 Kubernetes 文档中关于 [PodDisruptionBudget](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/#pod-disruption-budgets)、[节点 drain](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/) 与[驱逐](https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/) 的内容

## 我该如何参与？

如果你有任何反馈，欢迎在 Slack 的 [#sig-apps](https://kubernetes.slack.com/archives/C18NZM5K9) 频道联系我们（如果需要邀请，请访问 <https://slack.k8s.io/>），也可以发到 SIG Apps 邮件列表：[kubernetes-sig-apps@googlegroups.com](mailto:kubernetes-sig-apps@googlegroups.com)

---

## 总结

- **问题根源是 PDB 把不健康 Pod 也算进保护范围**：应用全部 Pod 不健康时，驱逐请求必然违规，节点 drain 无法推进，管理员只能手动绕过 PDB。
- **新字段只切一个分支**：`.spec.unhealthyPodEvictionPolicy` 决定不健康 Pod 能否被驱逐；健康 Pod 的可用性下限仍由 `desiredHealthy` 严格把守。
- **默认保持旧行为**：不写这个字段就是 `IfHealthyBudget`，升级集群不会静默改变现网 drain 的语义。
- **`AlwaysAllow` 更适合无状态、可重建的服务**；对持有存储或底层资源的有状态负载，保留 `IfHealthyBudget` 才能避免维护操作变成数据事故。
- **它是 Alpha**：需要显式开启 `PDBUnhealthyPodEvictionPolicy` feature gate，生产使用前要评估 API 字段在后续版本的演进风险。
