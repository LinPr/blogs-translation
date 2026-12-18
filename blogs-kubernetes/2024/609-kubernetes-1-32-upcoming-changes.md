# Kubernetes v1.32 抢先看

> 原文标题：Kubernetes v1.32 sneak peek
> 原文链接：https://kubernetes.io/blog/2024/11/08/kubernetes-1-32-upcoming-changes/
> 发布日期：2024-11-08
> 原文作者：Matteo Bianchi, Edith Puclla, William Rizzo, Ryota Sawada, Rashan Smith

---

## 核心要点

- v1.32 **只移除一个 API**：FlowSchema 与 PriorityLevelConfiguration 的 `flowcontrol.apiserver.k8s.io/v1beta3`，请改用自 v1.29 起可用的 `v1`。
- 旧版 DRA 实现（KEP-3063，v1.26 引入）的代码被整体删除，KEP-4381 的 Structured Parameter 模型成为唯一基座；原因是旧实现与集群自动伸缩不兼容。
- DRA 新增能力：通过 KEP-4680 把设备健康状态暴露到 Pod 的 `status`，让「Pod 因设备故障崩溃」可被直接定位。
- Windows 节点终于支持优雅关机（KEP-4802），此前该能力只有 Linux 节点具备。
- 环境变量名放宽到几乎全部可打印 ASCII 字符（除 `=`），由 `RelaxedEnvironmentVariableValidation` 门控默认开启，为 .NET Core 一类配置需求解绑。
- Service 的 `ipMode` 字段随 KEP-1860 升为 GA，可在 `"VIP"` 与 `"Proxy"` 之间选择由 kube-proxy 还是云 LB 承担负载均衡；`generateName` 冲突重试上限提高到 7 次，100 万个名字的冲突概率低于 0.1%。

## 导读

这是 Kubernetes 每个版本发布前固定的「变更预告」系列，作用是在你按下升级按钮之前，把会消失、会变形、会新增的东西先摆到你面前。v1.32 的移除清单异常干净——只有一个 `v1beta3` 的 flowcontrol API，但 DRA 那一条值得单独警惕：它不是弃用，而是整个第一代实现被删掉换了一套新的。文章后半段列出五个值得关注的新特性：DRA 的设备健康状态、Windows 优雅关机、环境变量字符放宽、LoadBalancer 的 `ipMode`、以及 `generateName` 的冲突重试。清单基于 v1.32 当时的实现状态，正式发布前仍可能调整。

---

随着 Kubernetes v1.32 发布日期临近，项目也在持续演进和成熟。为了项目整体健康，一些特性可能被弃用、移除，或被更好的实现替代。

本文概述 Kubernetes v1.32 发布中发布团队认为你应该知晓的部分计划变更，目的是帮助你持续维护自己的 Kubernetes 环境并跟进最新变化。以下信息基于 v1.32 的当前状态，在实际发布日期之前可能发生变化。

## Kubernetes API 的移除与弃用流程

Kubernetes 项目为特性制定了[有据可查的弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)。该策略规定：稳定版 API 只有在存在更新的稳定版本时才能被弃用；每个稳定级别都有最短寿命要求。已被弃用并标记为将在未来版本移除的 API，在真正移除之前仍然可用（弃用后至少一年），使用时会显示告警。已移除的 API 在当前版本中不再提供，你必须迁移到替代实现。

- 正式发布（GA）或稳定版 API 可以被标记为弃用，但不得在同一个 Kubernetes 大版本内被移除。
- Beta 或预发布 API 在弃用之后必须继续支持 3 个版本。
- Alpha 或实验性 API 可以在任意版本中被移除，无需事先的弃用通知；如果同一特性已有其他实现，这一过程也可能表现为「撤回」。

无论某个 API 被移除是因为特性从 Beta 晋升为 Stable，还是因为这个 API 本身没有成功，所有移除都遵循上述弃用策略。每当有 API 被移除，迁移方案都会在[弃用指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/)中说明。

## 关于撤回旧 DRA 实现的说明

增强提案 [#3063](https://github.com/kubernetes/enhancements/issues/3063) 在 Kubernetes 1.26 中引入了动态资源分配（Dynamic Resource Allocation，DRA）。

然而在 Kubernetes v1.32 中，这一 DRA 方案将发生重大变化。原始实现相关的代码将被移除，KEP [#4381](https://github.com/kubernetes/enhancements/issues/4381) 成为「新」的基础功能。

改变既有方案的决策源于它与集群自动伸缩的不兼容：资源可用性不透明，使 Cluster Autoscaler 和控制器的决策都变得困难。新加入的 Structured Parameter 模型取代了原有功能。

这一移除让 Kubernetes 能够更可预测地处理新的硬件需求和资源声明，绕过与 kube-apiserver 反复往返调用带来的复杂性。

更多信息请参阅增强提案 issue [#3063](https://github.com/kubernetes/enhancements/issues/3063)。

下图对比两代实现的差别：

![旧 DRA 靠运行时协商，资源可用性对调度器与 autoscaler 不透明；新 DRA 用 Structured Parameter 把设备与参数显式写进声明，让调度与扩缩容都能基于同一份结构化信息决策。](/images/posts/kubernetes/609-kubernetes-1-32-upcoming-changes/01-dra-migration.svg)

> 💡 **译注**：DRA 的两代实现差别，本质上是「谁掌握设备清单」的问题。旧实现把可用设备的判断留在 API 调用链上，调度器问一次、autoscaler 再问一次，每次得到的答案可能不同，扩容决策就无从谈起；Structured Parameter 把设备类别、参数、选择规则变成对象里可读的字段，等于把答案提前写进声明。这也是为什么一个「还不够完善」的 API 会被整体删除而不是继续演进——只要资源可用性仍然是调用出来的而非声明出来的，autoscaler 就永远无法参与决策。

## API 移除

[Kubernetes v1.32](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-32) 只计划了一项 API 移除：

- FlowSchema 与 PriorityLevelConfiguration 的 `flowcontrol.apiserver.k8s.io/v1beta3` API 版本已被移除。为做好准备，你可以编辑现有 manifest，并重写客户端软件以使用自 v1.29 起提供的 `flowcontrol.apiserver.k8s.io/v1` API 版本。所有已持久化的对象都可以通过新 API 访问。`flowcontrol.apiserver.k8s.io/v1beta3` 中值得注意的变化包括：PriorityLevelConfiguration 的 `spec.limited.nominalConcurrencyShares` 字段仅在未指定时才默认为 30，显式设置为 0 时不再被改成 30。

更多信息请参阅 [API 弃用指南](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-32)。

## Kubernetes v1.32 抢先看

下列增强特性很可能包含在 v1.32 发布中。这不是承诺，发布内容仍可能变化。

### 更多 DRA 增强！

与上一个版本一样，本次发布中 Kubernetes 项目继续为动态资源分配（DRA）提出多项增强，DRA 是 Kubernetes 资源管理系统的关键组成部分。这些增强旨在提升需要专用硬件（如 GPU、FPGA 和网络适配器）的工作负载在资源分配上的灵活性与效率。本次发布引入的改进包括按 KEP [#4680](https://github.com/kubernetes/enhancements/issues/4680) 在 Pod 状态中加入资源健康状态。

#### 在 Pod 状态中加入资源健康状态

当 Pod 使用的设备已经故障或暂时不健康时，很难察觉。KEP [#4680](https://github.com/kubernetes/enhancements/issues/4680) 提议通过 Pod 的 `status` 暴露设备健康状况，让 Pod 崩溃的排障变得更容易。

### Windows 反击！

KEP [#4802](https://github.com/kubernetes/enhancements/issues/4802) 为 Kubernetes 集群中的 Windows 节点增加了优雅关机支持。在此版本之前，Kubernetes 为 Linux 节点提供了优雅节点关机能力，但对 Windows 缺少等价支持。这一增强让 Windows 节点上的 kubelet 能正确处理系统关机事件，从而确保运行在 Windows 节点上的 Pod 被优雅终止，工作负载可以无中断地被重新调度。这项改进提升了包含 Windows 节点的集群的可靠性与稳定性，在计划内维护或系统更新期间尤为明显。

### 允许环境变量使用特殊字符

随着这一[增强提案](https://github.com/kubernetes/enhancements/issues/4369)晋升为 Beta，Kubernetes 现在允许几乎所有可打印 ASCII 字符（`=` 除外）用作环境变量名。这一变更消除了此前对变量命名的限制，通过满足各种应用需求，促进了 Kubernetes 的更广泛采用。放宽后的校验由 `RelaxedEnvironmentVariableValidation` 特性门控默认启用，确保用户无需面对严格约束即可方便地使用环境变量，为使用 .NET Core 这类需要在配置中使用特殊字符的应用的开发者提升了灵活性。

### 让 Kubernetes 感知 LoadBalancer 的行为

KEP [#1860](https://github.com/kubernetes/enhancements/issues/1860) 升为 GA，为 `type: LoadBalancer` 的 Service 引入 `ipMode` 字段，可设置为 `"VIP"` 或 `"Proxy"`。这一增强旨在改善云厂商负载均衡器与 kube-proxy 的交互方式，而且对终端用户是透明的。使用 `"VIP"` 时 kube-proxy 的既有行为保持不变，由 kube-proxy 负责负载均衡；使用 `"Proxy"` 时流量直接发送到负载均衡器，让云厂商对「是否依赖 kube-proxy」有更大的控制权；这意味着在某些云厂商环境下，你能看到负载均衡器性能的改善。

下图对比两种模式的流量路径：

![ipMode 决定负载均衡发生在哪一跳：VIP 模式保留 kube-proxy 这一层，Proxy 模式把转发责任交给云厂商的负载均衡器。](/images/posts/kubernetes/609-kubernetes-1-32-upcoming-changes/02-loadbalancer-ipmode.svg)

### 为资源重试生成名称

这一[增强提案](https://github.com/kubernetes/enhancements/issues/4420)改进了使用 `generateName` 字段创建 Kubernetes 资源时的名称冲突处理。此前一旦发生名称冲突，API server 会返回 409 HTTP Conflict 错误，客户端必须手动重试请求。本次更新后，API server 会在冲突时自动重试生成新名称，最多重试七次。这显著降低了碰撞概率：可顺畅生成最多 100 万个名称，冲突概率低于 0.1%，为大规模工作负载提供了更强的韧性。

## 想了解更多？

新特性与弃用信息也会在 Kubernetes 发布说明中公布。我们会在本次发布的 CHANGELOG 中正式公布 [Kubernetes v1.32](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.32.md) 的新内容。

你可以查看以下版本的发布说明中公布的变更：

- [Kubernetes v1.31](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.31.md)
- [Kubernetes v1.30](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.30.md)
- [Kubernetes v1.29](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.29.md)
- [Kubernetes v1.28](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.28.md)

---

## 总结

- **升级前唯一必须做的事**：把 `flowcontrol.apiserver.k8s.io/v1beta3` 的 FlowSchema 与 PriorityLevelConfiguration 迁到 `v1`。存量对象可通过新 API 直接读写，无需重建。
- **DRA 是「换实现」不是「弃用」**：如果集群里用了 v1.26–v1.31 的第一代 DRA（KEP-3063 的 `ResourceClaim` 旧结构），v1.32 之后这些代码不复存在，必须按 KEP-4381 的 Structured Parameter 重写。
- **选择 `ipMode` 之前先想清楚谁做 LB**：`"VIP"` 保持现状、语义不变，`"Proxy"` 把控制权交给云 LB，能否受益取决于具体云厂商的实现。
- **Windows 混合集群终于可以对齐 Linux 的运维动作**：优雅关机意味着计划内维护不再靠驱逐脚本模拟。
- **`generateName` 的重试对使用者透明**：客户端不再需要处理 409 自行重试，这在一秒内批量创建大量对象的场景里收益明显。

一句话概括：v1.32 的移除面很小，但 DRA 的实现更替提醒我们——「Beta API 可能被整体撤回」不是一句吓人的条款，而是会真实发生的事。
