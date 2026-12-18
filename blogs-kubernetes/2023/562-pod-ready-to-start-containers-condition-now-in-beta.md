# Kubernetes 1.29：PodReadyToStartContainers 状况进入 Beta

> 原文标题：Kubernetes 1.29: PodReadyToStartContainers Condition Moves to Beta
> 原文链接：https://kubernetes.io/blog/2023/12/19/pod-ready-to-start-containers-condition-now-in-beta/
> 发布日期：2023-12-19
> 原文作者：Zefeng Chen (independent), Kevin Hannon (Red Hat)

---

## 核心要点

- v1.29 起 `PodReadyToStartContainers` 状况默认可用，由 kubelet 在 Pod 整个生命周期内维护，落在 Pod 的 `status` 字段里。
- 它回答的问题与 `Initialized` 不同：后者只跟踪 init container 的执行进度，前者跟踪 sandbox 创建与网络配置是否完成。
- 动机是多租户场景的职责割裂：租户拥有 Pod spec（含 init container 集合），管理员负责存储插件、网络插件与容器运行时。
- 该状况可被监控系统按 Pod 粒度采集，也可按 `volumes`、`runtimeClassName`、CNI/IPAM 的注解、`storageClassName` 等属性聚合。
- 特性门名为 `PodReadyToStartContainersCondition`，官方仍在收集反馈以决定是否推进到 GA。

## 导读

排查「Pod 一直 Pending」时，最难受的环节是分不清卡在调度、卡在 init container，还是卡在 sandbox 与 CNI 网络配置。`Initialized` 状况只覆盖 init container，admin 真正关心的「sandbox 建好了没、网络通了没」在 Pod 状态里没有对应字段。v1.29 把 `PodReadyToStartContainers` 推进到 Beta 并默认打开，补上这一段可观测性缺口。本文说明它和 `Initialized` 的分工、为什么在多租户集群里这个区分尤其重要、监控可以直接拿它做什么，以及下一步如何反馈。

---

随着 Kubernetes 1.29 的发布，`PodReadyToStartContainers` [状况（condition）](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-conditions)已默认可用。kubelet 在 Pod 的整个生命周期内管理该状况的取值，存放在 Pod 的 status 字段中。kubelet 会用 `PodReadyToStartContainers` 状况来准确呈现 Pod 的初始化状态——从容器运行时创建 Pod sandbox 并完成网络配置的角度来看。

## 这个特性的动机是什么？

集群管理员之前没有一个清晰、易于访问的方式来查看 Pod 的 sandbox 创建与初始化的完成情况。截至 1.28，Pod 中的 `Initialized` 状况跟踪的是 init container 的执行情况。然而，在准确反映集群中所有 Pod 的 sandbox 创建完成度与「可以开始启动容器」这一点上，它存在局限。这个区分在多租户集群中尤为重要：租户拥有 Pod 的 spec（包括 init container 集合），而集群管理员管理存储插件、网络插件和容器运行时 handler。因此，需要一种改进机制，为集群管理员提供关于 Pod sandbox 创建完成度与容器就绪性的清晰、完整视图。

## 好处是什么？

1. 更好的可见性：集群管理员能获得对 Pod sandbox 创建完成度与容器就绪性更清晰、更全面的视图。这种可见性提升让他们能做出更明智的决策，并更有效地排查问题。
2. 指标采集与监控：监控服务可以利用与 `PodReadyToStartContainers` 状况相关联的字段来上报 sandbox 创建状态与延迟。指标既可以按 Pod 粒度采集，也可以根据 Pod 的多种属性做聚合，例如 `volumes`、`runtimeClassName`、针对 CNI 与 IPAM 插件的自定义注解，或任意标签与注解，以及 PersistentVolumeClaim 的 `storageClassName`。这使得对集群范围内 Pod 就绪性的全面监控与分析成为可能。
3. 更强的排障能力：有了对 Pod sandbox 创建与容器就绪性更准确的呈现，集群管理员可以快速定位并处理初始化过程中出现的任何问题。这带来更强的排障能力和更短的下线时间。

![一个 Pod 的生命周期里，几个状况各自覆盖哪一段：Initialized 只覆盖 init container 执行；PodReadyToStartContainers 覆盖 sandbox 创建与 CNI 网络配置完成；PodReady 要等容器真正跑起来并通过就绪探针。三者首尾相接，缺口正好是多租户集群里最难归责的那一段。](/images/posts/kubernetes/562-pod-ready-to-start-containers-condition-now-in-beta/01-pod-lifecycle-conditions.svg)

### 接下来是什么？

得益于反馈与实际采用，Kubernetes 团队在 1.29 中把 `PodReadyToStartContainersCondition` 提升为 Beta。你的意见将帮助决定该状况是否继续推进到 GA，所以请对这个特性提交更多反馈！

### 如何了解更多？

请查阅 `PodReadyToStartContainersCondition` 的[文档](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)，了解它的细节以及它与其他 Pod 状况的关系。

> 💡 **译注**：为什么需要单独一个状况，而不是复用 `Initialized`？因为二者回答了不同的责任问题。`Initialized` 说「租户定义的 init container 跑完了」，而出问题时管理员要回答的是「我提供的运行时、CNI、CSI 有没有把 sandbox 和网络准备好」。把这两件事塞进同一个布尔值，故障归责就会含糊：状况为 false 时，租户会怀疑基础设施，管理员会怀疑镜像。拆成两个状况后，`Initialized=false` 指向租户的 Pod spec，`PodReadyToStartContainers=false` 指向管理员的插件链路。

### 如何参与？

这个特性由 SIG Node 社区推动。欢迎加入我们，与社区建立联系，并就上述特性以及更多话题分享你的想法与反馈。我们期待你的声音！

---

## 总结

- `PodReadyToStartContainers` 补的是 `Initialized` 与 `PodReady` 之间那段空档：sandbox 建好没有、CNI 网络配好没有。
- 值由 kubelet 维护并写入 Pod `status`，不需要额外组件或 CRD，升级即可读。
- 最大的价值在归责：状况为 false 时，能更快区分是租户的 Pod spec 问题，还是管理员的运行时 / CNI / CSI 链路问题。
- 监控侧可按 Pod 粒度采集，也可按 `runtimeClassName`、`storageClassName`、CNI 注解等维度聚合，适合做 sandbox 创建延迟的分位统计。
- 目前是 Beta，特性门为 `PodReadyToStartContainersCondition`；是否推进 GA 取决于使用反馈，值得在真实集群里先跑起来。
