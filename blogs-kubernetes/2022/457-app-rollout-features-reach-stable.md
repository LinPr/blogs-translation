# Kubernetes 1.25：滚动发布的两项应用特性转为 Stable

> 原文标题：Kubernetes 1.25: Two Features for Apps Rollouts Graduate to Stable
> 原文链接：https://kubernetes.io/blog/2022/09/15/app-rollout-features-reach-stable/
> 发布日期：2022-09-15

---

## 核心要点

- Kubernetes 1.25 把 StatefulSet 的 `minReadySeconds` 与 DaemonSet 的 `maxSurge` 双双推进到 Stable，两者的语义与 Deployment 对齐。
- `minReadySeconds` 让 Pod 保持 `Ready` 达到指定秒数后才计入 `AvailableReplicas`；默认值 0。
- `maxSurge` 让 DaemonSet 在滚动更新时于同一节点上短暂并存新旧两个 Pod，从而消除升级空窗；默认值 0。
- DaemonSet 中 `maxSurge` 与 `hostPort` 不能同时使用——两个 Pod 无法在同一节点共享同一端口。
- DaemonSet 的 `maxSurge` 取值为绝对 Pod 数或百分比（向上取整），且当 `maxUnavailable` 为 0 时不能也设为 0。

## 导读

这两个字段本身都不新，Deployment 早就有；1.25 的意义是让 StatefulSet 与 DaemonSet 也能用同一套发布语义。它们解决的问题很具体：StatefulSet 需要一个"Ready 但还不能算 Available"的缓冲窗口，DaemonSet 需要一个"先起后停"的平滑替换。每条都配了控制器行为说明与可直接抄用的配置片段，包括那个容易被忽略的限制——`hostPort` 与 `maxSurge` 不能并存。

---

本文介绍 SIG Apps 乐于在 Kubernetes 1.25 中转为 Stable 的两项特性，即 StatefulSet 的 `minReadySeconds` 与 DaemonSet 的 `maxSurge`。

当 `.spec.updateStrategy` 字段使用 `RollingUpdate` 取值时，指定 `minReadySeconds` 会让 StatefulSet 的滚动更新变慢：它要为每个 Pod 等待一段期望的时间。这段时间可以用于初始化 Pod（例如预热缓存），也可以作为确认该 Pod 之前的一段延迟。

当 `.spec.updateStrategy` 字段使用 `RollingUpdate` 取值时，`maxSurge` 允许 DaemonSet 工作负载在滚动更新期间，在一个节点上运行同一 Pod 的多个实例。这有助于把 DaemonSet 对使用者的停机时间降到最低。

这两项特性在 Deployment 和其他工作负载中早已可用。此次转正有助于让这些功能在各类工作负载之间保持一致。

## 这两项特性解决了什么问题？

### StatefulSet 的 minReadySeconds

`minReadySeconds` 确保 StatefulSet 工作负载在把 Pod 报告为 `Available` 之前，已经保持 `Ready` 达到指定的秒数。`Ready` 与 `Available` 这两个概念的区分对工作负载相当重要。例如，像带多个 Alertmanager 实例的 Prometheus 这类工作负载，只有在 Alertmanager 的状态转移完成之后才应被视为 `Available`。`minReadySeconds` 在使用云厂商负载均衡器时也有帮助：由于 Pod 需要在指定秒数内保持 `Ready`，这段缓冲时间可以避免在新的 Pod 出现之前就把轮换中的旧 Pod 杀掉。

> 💡 **译注**：这里要分清两个词。`Ready` 是"这个 Pod 自己能接流量了"，由容器与 probe 决定；`Available` 是"这个 Pod 能被算作可用副本数了"，由工作负载控制器写进 status。中间差的就是"稳定保持"这段观察期。对有状态集群来说，`Ready` 之后可能还有一段状态同步（例如 Alertmanager 实例之间迁移静默规则与通知日志），这段窗口里接流量会丢数据；`minReadySeconds` 就是把这个窗口显式化成配置，让控制器不要提前把副本计为可用、也不要提前推进到下一个 Pod。

### DaemonSet 的 maxSurge

像 CNI、CSI 这类 Kubernetes 系统级组件通常以 DaemonSet 形式运行。如果这些 DaemonSet 在升级过程中短暂下线，就可能影响工作负载的可用性。这项特性允许 DaemonSet Pod 临时增加数量，从而为 DaemonSet 保证零停机。

请注意，DaemonSet 中的 `maxSurge` 不允许与 `hostPort` 一起使用，因为 DaemonSet Pod 绑定在单个节点上，而同一节点上两个处于活动状态的 Pod 无法共享同一个端口。

{{< figure src="/images/posts/kubernetes/457-app-rollout-features-reach-stable/02-maxsurge.svg"
    caption="DaemonSet 滚动更新的两种行为：maxSurge=0 是先删后建，maxSurge>0 是先建后删，后者以短暂超出期望 Pod 数为代价换取零空窗。" >}}

## 它是怎么工作的？

### StatefulSet 的 minReadySeconds

StatefulSet 控制器会观察 StatefulSet 的各个 Pod，并统计某个 Pod 处于 `Running` 状态已有多久。如果这个时长大于或等于 StatefulSet 的 `.spec.minReadySeconds` 字段所指定的时间，StatefulSet 控制器就会更新 StatefulSet status 中的 `AvailableReplicas` 字段。

{{< figure src="/images/posts/kubernetes/457-app-rollout-features-reach-stable/01-minreadyseconds.svg"
    caption="minReadySeconds 在 Ready 与 Available 之间插入的观察窗口：窗口内保持 Ready，控制器才把该 Pod 计入 AvailableReplicas 并推进下一个。" >}}

### DaemonSet 的 maxSurge

DaemonSet 控制器会依据 `.spec.strategy.rollingUpdate.maxSurge` 中给出的值，创建额外的 Pod（超出 DaemonSet spec 所期望数量的那部分）。这些额外的 Pod 会运行在旧 DaemonSet Pod 所在的同一节点上，直到旧 Pod 被杀掉。

- 默认值为 0。
- 当 `MaxUnavailable` 为 0 时，该值不能为 `0`。
- 该值既可以指定为绝对的 Pod 数量，也可以指定为期望 Pod 数的百分比（向上取整）。

## 我该如何使用？

### StatefulSet 的 minReadySeconds

为任意 StatefulSet 指定 `minReadySeconds` 的取值，然后用下面的命令检查 Pod 是否可用：

`kubectl get statefulset/<name_of_the_statefulset> -o yaml`

查看 `AvailableReplicas` 字段即可。

请注意，`minReadySeconds` 的默认值为 0。

### DaemonSet 的 maxSurge

为 `.spec.updateStrategy.rollingUpdate.maxSurge` 指定一个取值，并把 `.spec.updateStrategy.rollingUpdate.maxUnavailable` 设为 `0`。

然后在下次滚动更新时，观察更快的发布速度和同时运行的更多 Pod 数量。

```
kubectl rollout restart daemonset <name_of_the_daemonset>
kubectl get pods -w
```

## 我该如何进一步了解？

### StatefulSet 的 minReadySeconds

- 文档：<https://k8s.io/docs/concepts/workloads/controllers/statefulset/#minimum-ready-seconds>
- KEP：<https://github.com/kubernetes/enhancements/issues/2599>
- API 变更：<https://github.com/kubernetes/kubernetes/pull/100842>

### DaemonSet 的 maxSurge

- 文档：<https://k8s.io/docs/tasks/manage-daemon/update-daemon-set/>
- KEP：<https://github.com/kubernetes/enhancements/issues/1591>
- API 变更：<https://github.com/kubernetes/kubernetes/pull/96375>

## 我该如何参与？

请在 Slack 的 [#sig-apps](https://kubernetes.slack.com/archives/C18NZM5K9) 频道联系我们，或通过 SIG Apps 邮件列表 [kubernetes-sig-apps@googlegroups.com](https://groups.google.com/g/kubernetes-sig-apps) 联系我们。

---

## 总结

- **一句话**：1.25 之后，StatefulSet 有了 `minReadySeconds`、DaemonSet 有了 `maxSurge`，三类工作负载的发布语义终于一致。
- **StatefulSet 场景**：需要"Ready 之后还要稳定一段时间才算可用"的有状态服务（典型如 Alertmanager 集群），用 `minReadySeconds` 把这层要求写成配置。
- **DaemonSet 场景**：CNI、CSI 这类每个节点都要跑一份的系统组件，用 `maxSurge` 先起新 Pod 再停旧 Pod，避免节点级能力出现空窗。
- **两个坑**：`maxSurge` 与 `hostPort` 互斥；`maxUnavailable` 为 0 时 `maxSurge` 不能也为 0，否则滚动更新无法推进。
- **默认值不变**：两者默认都是 0，升级集群不会改变既有发布行为，需要显式配置才会生效。
