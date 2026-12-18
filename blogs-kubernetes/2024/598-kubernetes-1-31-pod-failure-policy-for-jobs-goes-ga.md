# Kubernetes 1.31：Job 的 Pod 失败策略正式 GA

> 原文标题：Kubernetes 1.31: Pod Failure Policy for Jobs Goes GA
> 原文链接：https://kubernetes.io/blog/2024/08/19/kubernetes-1-31-pod-failure-policy-for-jobs-goes-ga/
> 发布日期：2024-08-19
> 原文作者：Michał Woźniak (Google), Shannon Kularathna (Google)

---

## 核心要点

- Pod failure policy 在 **Kubernetes 1.31 转为 Stable（GA）**，特性门控随毕业锁定为开启，可以直接写进生产清单。
- 一套规则由**匹配条件**（`onExitCodes` / `onPodConditions`）与**动作**（`Ignore` / `FailJob` / `FailIndex` / `Count`）组成，按列表顺序评估，**第一条命中即生效**。
- 核心价值：不必为了忽略可重试失败而把 `backoffLimit` 调大，从而避免「重启风暴」带来的无谓成本。
- 大量长跑 Pod 的大规模 Job（成千上万 Pod 跨数千节点）收益最明显。
- 使用该策略时**必须**把 Pod 模板的 `restartPolicy` 设为 `Never`，否则 kubelet 与 Job 控制器在统计失败次数时会产生竞态。
- 配套引入 `DisruptionTarget` Pod condition，把 kube-scheduler 抢占、taint 驱逐、Eviction API、Pod GC、graceful node shutdown 这五类「Kubernetes 主动打断」显式标注出来。

## 导读

跑大规模批处理 Job 的人都会遇到一个两难：`backoffLimit` 设小了，一次节点优雅关机就能让整个 Job 失败；设大了，真正的配置错误又会被反复重试，烧掉大量算力。Pod failure policy 给出的答案是让失败本身带上语义——用退出码和 Pod condition 判断这次失败值不值得重试。这篇文章讲清了规则的结构、评估顺序、默认动作，以及 `DisruptionTarget` 覆盖了哪些中断场景、又刻意排除了哪些。GA 之后它已经是稳定 API，可以放心写进生产清单。

---

本文介绍的 *Pod failure policy* 在 Kubernetes 1.31 中转为 Stable，并说明如何在你的 Job 中使用它。

## 关于 Pod failure policy

在 Kubernetes 上运行工作负载时，Pod 可能因各种原因失败。理想情况下，像 Job 这样的工作负载应当能忽略那些短暂的、可重试的失败，继续运行直到完成。

为了容忍这类短暂失败，Kubernetes 的 Job 提供了 `backoffLimit` 字段，让你指定在 Job 执行期间愿意容忍的 Pod 失败次数。然而，如果你给 `backoffLimit` 设了一个很大的值并且只依赖这个字段，你可能会发现运维成本不必要地上升——Pod 会不断重启，直到把 backoffLimit 耗完。

在跨数千节点运行成千上万个长时间运行 Pod 的大规模 Job 时，这个问题尤其棘手。

Pod failure policy 扩展了 backoff limit 机制，通过以下方式帮你降低成本：

- 让你能够在发生不可重试的 Pod 失败时立即让 Job 失败。
- 允许你在不增大 `backoffLimit` 字段的前提下忽略可重试错误。

例如，你可以用 Pod failure policy 在更便宜的 spot 机器上运行工作负载，只需忽略由[节点优雅关机](https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/#graceful-node-shutdown)导致的 Pod 失败。

该策略允许你根据失败 Pod 中容器的退出码或 Pod condition，区分可重试与不可重试的 Pod 失败。

## 工作原理

你在 Job 的 spec 中以规则列表的形式指定 Pod failure policy。

对每条规则，你可以基于以下属性之一定义*匹配条件*：

- 容器退出码：`onExitCodes` 属性。
- Pod condition：`onPodConditions` 属性。

此外，对每条规则你还要指定当 Pod 命中该规则时执行的动作之一：

- `Ignore`：不把该失败计入 `backoffLimit` 或 `backoffLimitPerIndex`。
- `FailJob`：让整个 Job 失败并终止所有正在运行的 Pod。
- `FailIndex`：让失败 Pod 对应的 index 失败。该动作需与 [Backoff limit per index](https://kubernetes.io/docs/concepts/workloads/controllers/job/#backoff-limit-per-index) 特性配合。
- `Count`：把该失败计入 `backoffLimit` 或 `backoffLimitPerIndex`。这是默认行为。

当运行中的 Job 出现 Pod 失败时，Kubernetes 会按指定顺序把失败 Pod 的状态与 Pod failure policy 规则列表逐一匹配，并对第一条命中的规则执行相应动作。

注意，指定 Pod failure policy 时，你还必须把 Job 的 Pod 模板设为 `restartPolicy: Never`。这可以避免 kubelet 与 Job 控制器在统计 Pod 失败次数时产生竞态条件。

### Kubernetes 主动发起的 Pod 中断

为了能让 Pod failure policy 的规则匹配由 Kubernetes 主动发起的中断所导致的失败，该特性引入了 `DisruptionTarget` Pod condition。

对于任何因可重试的[中断场景](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/#pod-disruption-conditions)而失败的 Pod，无论它是否由 Job 控制器管理，Kubernetes 都会添加这个 condition。`DisruptionTarget` condition 会带上以下与这些中断场景相对应的原因之一：

- `PreemptionByKubeScheduler`：`kube-scheduler` 为了给优先级更高的新 Pod 腾位置而进行的[抢占](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)。
- `DeletionByTaintManager`：Pod 即将被 `kube-controller-manager` 删除，原因是它不容忍某个 `NoExecute` [污点](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)。
- `EvictionByEvictionAPI`：Pod 即将因[由 API 发起的驱逐](https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/)而被删除。
- `DeletionByPodGC`：Pod 绑定的节点已不存在，即将被 [Pod 垃圾回收](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/#pod-garbage-collection)删除。
- `TerminationByKubelet`：Pod 被 [节点优雅关机](https://kubernetes.io/docs/concepts/cluster-administration/node-shutdown/#graceful-node-shutdown)、[节点压力驱逐](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/)或针对[系统关键 Pod](https://kubernetes.io/docs/tasks/administer-cluster/guaranteed-scheduling-critical-addon-pods/)的抢占所终止。

在所有其他中断场景中，例如因超出 [Pod 容器限制](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)而被驱逐，Pod 不会获得 `DisruptionTarget` condition，因为这类中断很可能是由 Pod 自身引起的，重试后还会再次发生。

> 💡 **译注**：这条例外的取舍很关键——如果 Pod 因为自身 OOM 或超限被驱逐也打上 `DisruptionTarget`，那么配上 `Ignore` 动作后这类失败会被无限忽略，Job 永远跑不完。所以 `DisruptionTarget` 只标注「外部原因、换台机器大概就能过」的中断，把「自身原因」留在 `backoffLimit` 的计数里。

### 示例

下面的 Pod failure policy 片段演示了一个用法示例：

```
podFailurePolicy:
  rules:
  - action: Ignore
    onPodConditions:
    - type: DisruptionTarget
  - action: FailJob
    onPodConditions:
    - type: ConfigIssue
  - action: FailJob
    onExitCodes:
      operator: In
      values: [ 42 ]
```

在这个例子中，Pod failure policy 做了以下几件事：

- 忽略任何带有内置 `DisruptionTarget` condition 的失败 Pod。这些 Pod 不计入 Job 的 backoff 限制。
- 如果有失败 Pod 带有用户自定义的 `ConfigIssue` condition（由自定义控制器或 webhook 添加），则让 Job 失败。
- 如果任何容器以退出码 42 退出，则让 Job 失败。
- 其余所有 Pod 失败都会计入默认的 `backoffLimit`（若启用则为 `backoffLimitPerIndex`）。

下图是规则评估的推进顺序：

![Pod failure policy 的规则是有序列表：Pod 失败后从第一条规则开始匹配，第一条命中的规则决定动作，后续规则不再评估，所以把 Ignore 放在 Count 之前还是之后会直接改变 Job 的成败。](/images/posts/kubernetes/598-kubernetes-1-31-pod-failure-policy-for-jobs-goes-ga/01-rule-evaluation.svg)

## 进一步了解

- 想要动手实践 Pod failure policy，见
  [Handling retriable and non-retriable pod failures with Pod failure policy](https://kubernetes.io/docs/tasks/job/pod-failure-policy/)
- 阅读 [Pod failure policy](https://kubernetes.io/docs/concepts/workloads/controllers/job/#pod-failure-policy) 与
  [Backoff limit per index](https://kubernetes.io/docs/concepts/workloads/controllers/job/#backoff-limit-per-index) 的文档
- 阅读 [Pod disruption conditions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/#pod-disruption-conditions) 的文档
- 阅读 [Pod failure policy](https://github.com/kubernetes/enhancements/tree/master/keps/sig-apps/3329-retriable-and-non-retriable-failures) 的 KEP

## 相关工作

基于 Pod failure policy 引入的概念，以下工作正在推进中：

- JobSet 集成：[Configurable Failure Policy API](https://github.com/kubernetes-sigs/jobset/issues/262)
- [Pod failure policy 扩展：增加更细粒度的失败原因](https://github.com/kubernetes/enhancements/issues/4443)
- 在 [Kubeflow Training v2](https://github.com/kubeflow/training-operator/pull/2171) 中通过 JobSet 支持 Pod failure policy
- 提案：[被中断的 Pod 应从 endpoints 中移除](https://docs.google.com/document/d/1t25jgO_-LRHhjRXf4KJ5xY_t8BZYdapv7MDAxVGY6R8)

## 参与进来

这项工作由 [batch working group](https://github.com/kubernetes/community/tree/master/wg-batch) 赞助，并与 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps)、[SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 以及 [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 社区紧密协作完成。

如果你有兴趣参与该领域的新特性开发，我们建议订阅我们的 [Slack](https://kubernetes.slack.com/messages/wg-batch) 频道并参加定期的社区会议。

## 致谢

我想感谢多年来参与这个项目的每一位——这是一段旅程，也是社区的共同努力！下面的名单是我尽最大努力回忆并记录下的、做出过贡献的人。谢谢你们！

- [Aldo Culquicondor](https://github.com/alculquicondor/) 在整个过程中的指导与评审
- [Jordan Liggitt](https://github.com/liggitt) 的 KEP 与 API 评审
- [David Eads](https://github.com/deads2k) 的 API 评审
- [Maciej Szulik](https://github.com/soltysh) 从 SIG Apps 视角的 KEP 评审
- [Clayton Coleman](https://github.com/smarterclayton) 的指导与 SIG Node 评审
- [Sergey Kanzhelev](https://github.com/SergeyKanzhelev) 从 SIG Node 视角的 KEP 评审
- [Dawn Chen](https://github.com/dchen1107) 从 SIG Node 视角的 KEP 评审
- [Daniel Smith](https://github.com/lavalamp) 从 SIG API machinery 视角的评审
- [Antoine Pelisse](https://github.com/apelisse) 从 SIG API machinery 视角的评审
- [John Belamaric](https://github.com/johnbelamaric) 的 PRR 评审
- [Filip Křepinský](https://github.com/atiratree) 从 SIG Apps 视角的细致评审与缺陷修复
- [David Porter](https://github.com/bobbypage) 从 SIG Node 视角的细致评审
- [Jensen Lo](https://github.com/jensentanlo) 的早期需求讨论、测试与问题报告
- [Daniel Vega-Myhre](https://github.com/danielvegamyhre) 推进 JobSet 集成与问题报告
- [Abdullah Gharaibeh](https://github.com/ahg-g) 的早期设计讨论与指导
- [Antonio Ojea](https://github.com/aojea) 的测试评审
- [Yuki Iwai](https://github.com/tenzen-y) 的评审与紧密相关 Job 特性的实现对齐
- [Kevin Hannon](https://github.com/kannon92) 的评审与紧密相关 Job 特性的实现对齐
- [Tim Bannister](https://github.com/sftim) 的文档评审
- [Shannon Kularathna](https://github.com/shannonxtreme) 的文档评审
- [Paola Cortés](https://github.com/cortespao) 的文档评审

---

## 总结

- **要解决的问题不是「Pod 会不会失败」，而是「哪类失败值得重试」**：以前只有 `backoffLimit` 一个旋钮，它对所有失败一视同仁。
- **规则的顺序就是语义**：列表从前往后匹配，第一条命中即生效，所以 `Ignore DisruptionTarget` 必须写在兜底的 `Count` 之前，否则永远轮不到它。
- **`FailIndex` 才是大规模 Indexed Job 的关键**：单个 index 反复失败时只废掉这个 index，其他 index 继续跑，避免一个坏分片拖垮整个 Job。
- **`restartPolicy: Never` 不是可选项**：用 `Always` 或 `OnFailure` 时，kubelet 重启容器的行为与 Job 控制器统计失败次数会互相竞争，计数不可靠。
- **`DisruptionTarget` 的边界要记清楚**：抢占、污点驱逐、Eviction API、Pod GC、graceful shutdown 会被标注；自身超限被驱逐不会被标注，这类失败仍计入 backoff。
- **一句话**：Pod failure policy 把 Job 的重试策略从「次数上限」升级为「带分类的决策表」，GA 后可以直接用于生产成本控制。
