# Kubernetes v1.37：Pod 级资源管理器晋升 Beta

> 原文标题：Kubernetes v1.37: Pod-Level Resource Managers graduated to Beta
> 原文链接：https://kubernetes.io/blog/2026/09/15/kubernetes-v1-37-pod-level-resource-managers-beta/
> 发布日期：2026-09-15
> 原文作者：Kevin Torres Martinez (Google)

---

## 核心要点

- **Pod-Level Resource Managers** 在 Kubernetes v1.37 晋升 Beta，由 `PodLevelResourceManagers` 特性门控控制，**默认关闭**，需要显式 opt in。
- 核心变化：Kubelet 的 Topology Manager、CPU Manager、Memory Manager 现在可以直接读取 Pod 级的 `.spec.resources` 来做硬件放置决策，不再只看容器级声明。
- 由此支持混合分配模型：主应用容器拿独占、NUMA 对齐的 CPU 与内存，非 Guaranteed 的 sidecar 落入 Pod 隔离的共享池——既能享受 NUMA 本地性、又不占专用物理核。
- Beta 版本在 `v1` PodResources gRPC 服务的 `PodResources` 响应顶层新增 `cpu_ids` 和 `memory` 字段，监控工具与 device plugin 可以直接查询 Pod 级独占分配，不会把容器级分配重复计数。
- 该增强建立在 v1.34 引入的 [Pod-Level Resources](https://kubernetes.io/blog/2025/09/22/kubernetes-v1-34-pod-level-resources/) 之上，v1.36 以 Alpha 形式首次引入，v1.37 补齐 API 与可运维性。

## 导读

为延迟敏感型应用申请独占、NUMA 对齐的 CPU 核与内存，长期是笔「全有或全无」的买卖：要么给 Pod 里每一个容器都写整数资源请求，要么彻底放弃 NUMA 独占对齐——对带日志 agent、遥测 exporter 这类轻量 sidecar 的现代工作负载，给辅助容器分配专用物理核纯属浪费。Pod-Level Resource Managers 把这个二元选择拆开了：资源放置改用 Pod 级声明，主容器独占、sidecar 共享，同时共享池仍受 Pod 边界保护。v1.37 的 Beta 除了打开门控，还给 PodResources API 补上了顶层的 `cpu_ids` 与 `memory` 字段，让外部监控能直接看到 Pod 级的独占分配。

---

随着 Kubernetes v1.37 发布，**Pod-Level Resource Managers** 特性已晋升 **Beta** 状态（默认关闭）。

该特性最早在 [Kubernetes v1.36](https://kubernetes.io/blog/2026/05/01/kubernetes-v1-36-feature-pod-level-resource-managers-alpha/) 作为 Alpha 特性引入，它在 [Pod-Level Resources](https://kubernetes.io/blog/2025/09/22/kubernetes-v1-34-pod-level-resources/) 的基础上，让 Kubelet 的 Topology Manager、CPU Manager 和 Memory Manager 在做硬件放置决策时，直接使用 Pod 级的资源声明（`.spec.resources`）。

## 把 Pod 级资源带到节点管理器

在这个特性出现之前，为延迟敏感型应用获取独占的、NUMA 对齐的 CPU 核或内存，会逼着集群运维者做一个全有或全无的选择：给 Pod 里的*每一个*容器都分配整数资源请求，否则就彻底放弃 NUMA 独占对齐。而对运行轻量 sidecar（例如日志 agent 或遥测 exporter）的现代工作负载来说，给辅助容器分配专用物理核是浪费。

Pod-Level Resource Managers 通过支持混合分配模型解决了这个难题。Kubelet 可以为主应用容器保留独占的、NUMA 对齐的资源，同时把非 Guaranteed 的 sidecar 放入 Pod 隔离的共享池。这样一来，主工作负载获得不受限流的、NUMA 本地的性能，而 sidecar 则在 Pod 隔离的共享池中运行，享受本地 NUMA 对齐、免受节点上其他负载干扰，同时不消耗专用物理核。

> 💡 **译注**：这个特性解决的是 CPU Manager / Memory Manager 的「分配单位」问题。这两个管理器此前只认容器级请求：只有当容器请求整数个 CPU、且属于 Guaranteed QoS 时，才会把它纳入 static 策略做独占绑核；任何容器不满足条件，整个 Pod 就退化成共享池（shared pool）里的普通 CFS 调度，NUMA 亲和也无从谈起。改为读 Pod 级 `.spec.resources` 之后，「是否为这个 Pod 做独占分配」由 Pod 声明决定，具体哪些容器进独占集合则允许有所不同——这正是混合分配模型能成立的前提。

![同一个 Pod 里两类容器的去向不同：主容器按 Pod 级声明拿到独占、NUMA 对齐的核，非 Guaranteed 的 sidecar 落入 Pod 隔离的共享池；共享池仍被 Pod 边界围住，不会被节点上其他 Pod 抢占 NUMA 本地性。](/images/posts/kubernetes/768-kubernetes-v1-37-pod-level-resource-managers-beta/01-hybrid-allocation.svg)

## Beta 中的新内容

晋升 Beta 带来了关键的可运维性与 API 增强：

- **晋升 Beta：** 由 `PodLevelResourceManagers` 特性门控控制，在 Kubernetes v1.37 中可以显式启用（默认关闭）。
- **PodResources API 上报：** `v1` 版 PodResources gRPC 服务（`PodResourcesLister`）在 `PodResources` 响应上引入了顶层的 `cpu_ids` 和 `memory` 字段。监控工具和 device plugin 可以直接查询 Pod 级的独占分配，不必再对容器级分配重复计数。

## 上手与反馈

想深入了解该特性的技术细节与配置方式，请看官方文档：

- [Pod-level resource managers](https://kubernetes.io/docs/concepts/resource-management/pod-level-resource-managers/)
- [Pod-level resource managers reference](https://kubernetes.io/docs/reference/node/pod-level-resource-managers/)

想跟着分步教程配置并部署工作负载：

- [Use pod-level resources with Kubelet resource managers](https://kubernetes.io/docs/tutorials/cluster-management/use-pod-level-resource-managers/)

想了解如何为 Pod 分配资源：

- [Assign Pod-level CPU and memory resources](https://kubernetes.io/docs/tasks/configure-pod-container/assign-pod-level-resources/)

随着该特性从 Beta 走向 GA，你的反馈非常宝贵。请通过 Kubernetes 的标准沟通渠道提交问题或分享经验：

- Slack: [#sig-node](https://kubernetes.slack.com/messages/sig-node)
- [Mailing list](https://groups.google.com/forum/#!forum/kubernetes-sig-node)
- [Open Community Issues/PRs](https://github.com/kubernetes/community/labels/sig%2Fnode)

---

## 总结

- **这是一次「分配单位」的降维。** 独占绑核与 NUMA 对齐的判断依据从容器级请求上移到 Pod 级 `.spec.resources`，Pod 内不同容器因此可以有不同待遇。
- **主容器独占、sidecar 共享，是它存在的主要理由。** 带日志 agent、遥测 exporter 的工作负载不必再为了 NUMA 本地性而给辅助容器烧掉整颗物理核。
- **Beta 仍是 opt in。** `PodLevelResourceManagers` 默认关闭，必须显式启用；升级本身不会改变任何现有的绑核行为。
- **API 侧的变化值得单独注意。** `PodResources` 响应顶层的 `cpu_ids` 与 `memory` 字段，让监控和 device plugin 有了不重复计数的 Pod 级视角——写自定义监控时应当切到这两个字段，而不是继续累加容器级条目。
- **前提是已经理解 v1.34 的 Pod 级资源。** 这个特性消费的是 Pod 级声明，若集群里还在用容器级请求表达资源，迁到 Pod 级是使用它的前置条件。
