# 核心工作负载 API 正式 GA

> 原文标题：Core Workloads API GA
> 原文链接：https://kubernetes.io/blog/2018/01/core-workloads-api-ga/
> 发布日期：2018-01-15

---

## 核心要点

- Kubernetes 1.9 中，DaemonSet、Deployment、ReplicaSet、StatefulSet 四个核心工作负载 kind 一起晋升到 `apps/v1` 正式可用（GA）。
- 从散布在 `extensions/v1beta1`、`apps/v1beta1`、`apps/v1beta2` 三个 group，收敛为单一的 `apps/v1`，重点是「一致性」而不是新特性。
- 1.8 引入的 `apps/v1beta2` 是这次收敛的关键一步：借打破向后兼容的机会修掉了历史不一致。
- 三项破坏性变更：selector 默认化被废弃、selector 变为不可变、所有 kind 的默认更新策略统一为 `RollingUpdate`。
- 1.9 又补了三点：默认级联删除、给 StatefulSet/DaemonSet 的 Status 加上 Conditions、scale 子资源改用 `autoscaling/v1`。
- 所有 `apps/v1` 之前的 group version 从 1.9 起被废弃，但版本之间可双向转换，可用 `kubectl convert` 迁移。

## 导读

这是一篇「毕业说明」：四个工作负载 kind 在 1.9 集体从 beta 转正，但文章真正的价值不在宣布 GA，而在于解释**为什么非要在转正前做破坏性变更**。答案是：`extensions/v1beta1` 时代留下的三类不一致（selector 会被默默补默认值、selector 可以被篡改、不同 kind 的更新策略默认值不统一）如果不趁 beta 阶段修掉，进入 GA 之后就再也没机会修了。读完之后你会理解，所谓的「GA 承诺」到底承诺了什么，以及为什么文章反复强调「很多人早把 beta 当 GA 用了」并不是一句客套话。

---

## DaemonSet、Deployment、ReplicaSet 与 StatefulSet 已 GA

***编者按：我们很高兴地宣布，核心工作负载 API 在 Kubernetes 1.9 中正式 GA！这篇来自 Kenneth Owens 的文章回顾了核心工作负载从起源到 GA 的历程，揭示了 1.9 中的变化，并谈了你接下来可以期待什么。***

## 最初……

先是 [Pod](https://kubernetes.io/docs/concepts/workloads/pods/pod-overview/)——共享资源需求、网络、存储与生命周期的紧耦合容器组。Pod 很有用，但事实证明，用户希望能无缝地、可复现地、自动地创建同一个 Pod 的大量相同副本，于是我们造了 [ReplicationController](https://kubernetes.io/docs/concepts/workloads/controllers/replicationcontroller/)。

副本化是一步前进，但用户真正需要的是对其副本 Pod 的更高层编排：他们要滚动更新、回滚，以及「滚动替换」。于是 OpenShift 团队造了 [DeploymentConfig](https://docs.openshift.org/latest/architecture/core_concepts/deployments.html#deployments-and-deployment-configurations)。DeploymentConfig 同样有用，OpenShift 用户很满意。为了让所有 OSS Kubernetes 用户也能分享这份喜悦，并利用[基于集合的标签选择器](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/#label-selectors)，[ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) 和 [Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 被加入 `extensions/v1beta1` group version，为所有 Kubernetes 用户提供滚动更新、回滚和滚动替换。

这基本解决了在 Kubernetes 上编排容器化 12 factor 应用的问题，于是社区把注意力转向另一个问题。把 Pod 复制 n 份并不是万能锤子。有时你需要**在每个 Node 上**跑一个 Pod，或在一部分 Node 上跑（例如日志采集器、指标采集器这类共享 sidecar，Kubernetes 插件，以及分布式文件系统）。当时的最新做法是 Pod 配合 NodeSelector，或者静态 Pod，但都很难用。用户已经习惯了 Deployment 带来的自动化便利，于是要求这一类应用也有同样的能力，[DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) 因此也被加入 `extensions/v1beta1`。

有一段时间用户是满意的，直到他们认定：Kubernetes 需要编排的不只是 12 factor 应用和集群基础设施。无论你的架构是 N 层、面向服务还是面向微服务，你的 12 factor 应用都依赖有状态工作负载（例如关系型数据库、分布式键值存储、消息队列）来为终端用户和其他应用提供服务。这些有状态工作负载的可用性和持久性要求只有分布式系统才能满足，而用户已经准备好用 Kubernetes 来编排整个技术栈。

Deployment 对无状态工作负载很好，但它无法为分布式系统的编排提供正确的保证。这类应用可能需要稳定的网络标识、有序的串行部署/更新/删除，以及稳定持久的存储。[PetSet](https://kubernetes.io/docs/tasks/run-application/upgrade-pet-set-to-stateful-set/) 因此被加入 `apps/v1beta1` group version。遗憾的是，[我们当初在命名上考虑得不够周到](https://github.com/kubernetes/kubernetes/issues/27430)，而我们一直努力做一个包容的社区，于是把这个 kind 改名为 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/)。

终于，我们做完了。

……真的做完了吗？

## Kubernetes 1.8 与 apps/v1beta2

Pod、ReplicationController、ReplicaSet、Deployment、DaemonSet 和 StatefulSet 逐渐被统称为核心工作负载 API。我们终于能编排所有东西了，但 API 表面散布在三个 group 里，有很多不一致，还让用户搞不清各核心工作负载 kind 的稳定性到底如何。是时候停止加新特性，把注意力放在一致性和稳定性上了。

Pod 和 ReplicationController 已处于 GA 稳定性，而且虽然你可以在 Pod 里跑工作负载，它本质上是属于 core 的原子原语。既然 Deployment 是管理无状态应用的推荐方式，搬动 ReplicationController 毫无意义。在 Kubernetes 1.8 中，我们把其他所有核心工作负载 API kind（Deployment、DaemonSet、ReplicaSet、StatefulSet）迁移到 `apps/v1beta2` group version。这样做的好处是 API 表面有更好的聚合，并允许我们打破向后兼容以修复不一致。我们的计划是：等对这个新表面满意后，把它整体、原样地晋升为 GA。这一版中所做的修改（同样在 `apps/v1` 中实现）如下。

### Selector 默认化被废弃

在 apps 与 extensions group 的早先版本中，核心工作负载 API kind 的标签选择器若未指定，会被默认设为根据该 kind 模板的标签生成的一个标签选择器。

这与 strategic merge patch 和 `kubectl apply` 完全不兼容。而且我们发现，用一个字段的值去默认另一个字段的值，本身就是一种反模式，对用于编排工作负载的 API 对象来说尤其危险。

### Selector 不可变

修改 selector——虽然它支持某些用例，比如可晋升的 Deployment 金丝雀——但我们的工作负载控制器并不能优雅地处理它，而且我们一直[强烈警告用户不要这么做](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#label-selector-updates)。为提供一致、可用、稳定的 API，工作负载 API 中所有 kind 的 selector 都变为不可变。

我们相信支持可晋升金丝雀、编排式 Pod 重打标签这类特性有更好的方式；但如果限制性的 selector 变更是用户的必要需求，我们未来可以在不破坏向后兼容的前提下放宽不可变性。

可晋升金丝雀、编排式 Pod 重打标签、受限 selector 可变性这类特性的开发，由用户的需求信号驱动。如果你目前正在修改核心工作负载 API 对象的 selector，请通过 GitHub issue 告诉我们你的用例，或参与 SIG apps。

### 默认滚动更新

在 `apps/v1beta2` 之前，一些 kind 默认的更新策略并非 `RollingUpdate`（例如 `apps/v1beta1/StatefulSet` 默认用 `OnDelete`）。我们希望在把 `RollingUpdate` 设为默认之前先确信它工作良好，而在已发布版本里改变默认行为会破坏我们对向后兼容的承诺。在 `apps/v1beta2` 中，我们为所有核心工作负载 kind 默认启用了 `RollingUpdate`。

### CreatedBy 注解被废弃

`kubernetes.io/created-by` 是垃圾回收机制出现之前遗留的旧物。用户应通过对象 `ownerReferences` 中的 ControllerRef 来判断对象归属。我们在 1.8 中废弃了该特性，并在 1.9 中移除。

### Scale 子资源

`apps/v1beta2` 中所有适用的 kind 都新增了 scale 子资源（DaemonSet 基于其 node selector 做扩缩容）。

## Kubernetes 1.9 与 apps/v1

在 Kubernetes 1.9 中，按计划，我们把整个核心工作负载 API 表面晋升为 `apps/v1` group version 的 GA。为使 API 一致，我们做了少量改动，但 `apps/v1` 与 `apps/v1beta2` 基本一致。现实是，大多数用户早把核心工作负载 API 的 beta 版本当 GA 在用了。任何仍在使用 ReplicationController、并因为「感觉不够稳定」而回避 DaemonSet、Deployment、StatefulSet 的人，都应该计划（在适用情况下）把工作负载迁移到 `apps/v1`。晋升过程中所做的少量改动如下。

### 垃圾回收默认为 Delete

在 `apps/v1` 之前，DaemonSet、Deployment、ReplicaSet 或 StatefulSet 中 Pod 的默认垃圾回收策略是「孤儿化」（orphan）。也就是说，如果你删除了这些 kind 之一，它们拥有的 Pod 不会自动删除，除非显式指定级联删除。如果你用 kubectl，大概没注意到这点，因为这些 kind 在删除前会先被缩容到零。在 `apps/v1` 中，所有核心工作负载 API 对象现在默认在 owner 被删除时一并删除。对大多数用户来说，这一变化是透明的。

### Status Conditions

在 `apps/v1` 之前，只有 Deployment 和 ReplicaSet 的 Status 对象里有 Conditions。为了一致性，要么所有对象都有，要么都没有。经过一番讨论，我们认为 Conditions 是有用的，于是给 StatefulSetStatus 和 DaemonSetStatus 加上了 Conditions。StatefulSet 和 DaemonSet 控制器目前还不填充它们，但未来我们可能选择通过这一机制向客户端传达状态。

### Scale 子资源迁移到 autoscaling/v1

我们最初给 apps group 加了 scale 子资源。这对与 autoscaling 的集成来说是错误的方向，而且迟早我们想用自定义指标来自动扩缩 StatefulSet。因此 `apps/v1` group version 使用 `autoscaling/v1` 的 scale 子资源。

![Core Workloads API 的收敛路径：四个 kind 从 extensions/v1beta1 与 apps/v1beta1 出发，在 1.8 的 apps/v1beta2 汇合，1.9 整体晋升为 apps/v1。](/images/posts/kubernetes/188-core-workloads-api-ga/01-group-version-timeline.svg)

## 迁移与废弃

你现在最可能问的问题是：「我迁移到 `apps/v1` 的路径是什么，应该多快计划迁移？」从 Kubernetes 1.9 起，`apps/v1` 之前的所有 group version 都被废弃，所有新代码都应针对 `apps/v1` 开发；但如上所述，我们许多用户把 `extensions/v1beta1` 当作 GA 在用。我们清楚这一点，而我们[废弃策略](https://kubernetes.io/docs/reference/deprecation-policy/)中的最短支持时间就是「最短」。

在未来的版本里，在完全移除任何 group version 之前，我们会先在 API Server 中默认禁用它们。那时你仍然可以使用该 group version，但必须显式启用。我们也会提供工具，把 API 对象的存储版本升级到 `apps/v1`。记住，核心工作负载 kind 的所有版本之间都可以双向转换。如果你想现在就手动更新核心工作负载 API 对象，可以用 [kubectl convert](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#convert) 在 group version 之间转换 manifest。

> 💡 **译注**：这里说的「双向可转换」是这次收敛能够平稳落地的技术前提。API server 在读写时自己做版本转换：旧客户端读到的是它认识的 group version，etcd 里存的却是新版本。所以迁移路径并不是「把所有 YAML 改完再升级」，而是「先升级控制面，旧 manifest 照常能跑，再按自己的节奏把 manifest 改成 `apps/v1`」。真正会咬人的时点是 API server 默认禁用旧 group version 的那一次——那时旧 manifest 才会直接报错。

## 接下来是什么？

核心工作负载 API 表面是稳定的，但它仍然是软件，而软件从不完整。我们经常为稳定 API 添加特性以支持新用例，对核心工作负载 API 很可能也会如此。GA 稳定性意味着我们新增的任何特性都将严格向后兼容现有 API 表面。从此刻起，我们做的任何事都不会破坏向后兼容保证。如果你想参与这部分 API 的演进，欢迎参与 [GitHub](https://github.com/kubernetes/kubernetes) 或加入 [SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps)。

- [下载](https://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 通过 [Slack](http://slack.k8s.io/) 与社区连接
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

---

## 总结

- **GA 承诺的是「向后兼容」，不是「不再变化」。** 文章明确说 1.9 之后仍会往稳定 API 加特性，只是不会破坏现有表面。把 GA 理解成「冻结」会造成误判。
- **这次转正的核心动作是「收拢 + 修一致性」，不是加功能。** 四个 kind 从三个 group 移进 `apps/v1`，真正的收益是 selector 语义、更新策略默认值、Status 结构在同一套规则下统一。
- **两组破坏性变更值得记住：** 1.8 阶段（selector 不再默认生成、selector 不可变、默认 `RollingUpdate`）和 1.9 阶段（默认级联删除、补 Conditions、scale 改用 `autoscaling/v1`）。
- **默认级联删除是最容易「静默生效」的一条。** 以前删 Deployment 会留下孤儿 Pod，现在一并删除；用 kubectl 的人感知不到，因为 kubectl 本来就会先缩容到零，但直接用 API 的自动化脚本可能会发现行为变了。
- **迁移不必一次到位。** 版本间双向可转换，`kubectl convert` 可改 manifest；真正的硬约束是 API server 默认禁用旧 group version 的那一刻。

一句话概括：这篇文章记录的不是一次功能发布，而是一个 API 表面从「三个 group 各说各话」收敛到「一套规则」的过程，以及为此付出的兼容性代价。
