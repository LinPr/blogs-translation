# 介绍 Headlamp 的 Cluster API 插件

> 原文标题：Introducing the Cluster API plugin for Headlamp
> 原文链接：https://kubernetes.io/blog/2026/06/25/headlamp-cluster-api-plugin/
> 发布日期：2026-06-25
> 原文作者：Chayan Das（independent）

---

## 核心要点

- Headlamp Cluster API 插件为 CAPI 资源在 Headlamp 里提供了一整套列表页与详情页，首个版本为 Alpha。
- 覆盖 Cluster / MachineDeployment / MachineSet / Machine / MachinePool / KubeadmControlPlane 六类核心对象，含副本状态、conditions、providerID 与版本。
- 仪表盘把集群、机器、机器池、控制面的健康汇总到一处，出问题时直接给出修复建议与诊断命令。
- 支持在 UI 里直接对 MachineDeployment 和 MachineSet 扩缩副本；对 ClusterClass 管理的集群，会提示应该在 Cluster 层执行扩缩。
- 同时支持 Cluster API 的 `v1beta1` 与 `v1beta2` 两个 API 版本，可动态切换。
- 装了 Headlamp Prometheus 插件后，指标会内嵌到 Cluster / MachineDeployment / MachineSet / Machine 的详情页里。

## 导读

用 Cluster API 管集群的人都有同一个体验：`kubectl get cluster,machinedeployment,machine` 之后要在脑子里把 ownerReferences 串成树，才能知道某台机器属于哪个 MachineSet、那个 MachineSet 又服务于哪个集群。这个插件做的事就是把这棵树画出来。它由 CNCF LFX Mentorship 项目支持、在 Headlamp 项目下开发，把 CAPI 的核心资源接进了 Headlamp 统一的列表/详情视图，并补上了仪表盘、Map 视图、UI 扩缩和 Prometheus 指标内嵌。目前是 Alpha，安装方式见插件仓库的 README。

---

[Headlamp](https://headlamp.dev/) 是一个开源、可扩展的 Kubernetes SIG UI 项目，让你直接在浏览器里探索、管理和调试集群资源。

[Cluster API (CAPI)](https://cluster-api.sigs.k8s.io) 是一个 Kubernetes 子项目，把声明式、Kubernetes 风格的 API 带到了集群生命周期管理上。它让平台团队用存放在管理集群里、由管理集群调谐的标准 Kubernetes 对象来供应、升级和管理 Kubernetes 集群的生命周期。

管理 Cluster API 资源过去需要裸的 `kubectl` 命令，并且要对所有权层级有很深的熟悉度。Headlamp 的 Cluster API 插件为平台团队带来了可视化的清晰度、更快的调试和更简化的运维——就在 Headlamp 里面。

## 这个插件提供什么

Cluster API 插件在 Headlamp 里新增了一个专门的 Cluster API 分区，并通过一致的列表视图与详情视图，让核心 CAPI 资源获得完整的可见性。

| 特性 | 说明 |
| --- | --- |
| **集群总览** | 查看集群及其控制面、worker 的实时副本状态。 |
| **机器可见性** | 查看 MachineDeployment、MachineSet、Machine 和 MachinePool 的状态与 conditions。 |
| **Cluster API 仪表盘** | 集中查看 Cluster API 资源健康度、活跃的 condition 问题、provider 信息与修复指引。 |
| **控制面监控** | 跟踪 KubeadmControlPlane 的副本数、版本与关联的 Machine。 |
| **在 UI 里扩缩** | 直接在 Headlamp 里对 MachineDeployment 和 MachineSet 扩缩副本。 |
| **被拥有资源层级** | 追踪集群、deployment、set、machine 之间的关系。 |
| **KubeadmConfig 检查** | 查看 bootstrap 配置、文件、kubelet 参数，以及 join/init 设置。 |
| **拓扑感知** | 自动识别并标记由 ClusterClass 管理的资源。 |
| **Map 视图** | 可视化 Cluster、控制面与 worker 之间的关系。 |
| **动态 API 版本** | 同时支持 `v1beta1` 与 `v1beta2` 两个 Cluster API 版本。 |
| **Prometheus 指标** | 在 Cluster API 资源的详情页里内嵌展示 [Headlamp Prometheus 插件](https://github.com/headlamp-k8s/plugins/tree/main/prometheus)提供的实时指标。 |

## 插件导览

Headlamp 的 Cluster API 插件把核心 Cluster API 资源带进 Headlamp 里一套一致、可视化的界面。以下是首个版本包含的几个关键视图。

下图示意插件围绕 Cluster 展开的主要资源关系：

{{< figure src="/images/posts/kubernetes/742-headlamp-cluster-api-plugin/01-cluster-resources.svg"
    caption="Cluster 通过 controlPlaneRef 指向控制面，MachineDeployment 与 MachinePool 则通过 clusterName 归属到同一个集群——插件沿这些引用把层级展开成详情页与 Map 视图。" >}}

### Cluster API 仪表盘

仪表盘提供一个集中视图，展示一个管理集群里 Cluster API 资源及其健康状况。

总览部分汇总了集群、Machine、MachineDeployment、MachinePool、MachineSet 和控制面的状态。它还会突出显示活跃的 condition 问题、provider 信息与配置模板数量，帮运维人员快速定位降级或不健康的资源。

选中某个集群会打开一个详细的健康视图，展示控制面与 worker 状态、机器信息、基础设施详情和资源 conditions。当检测到问题时，仪表盘会给出修复指引和诊断命令，辅助排障。

### 把完整的 Cluster API 可见性带进 Headlamp

集群列表页展示管理集群里所有的 Cluster 资源，包括控制面与 worker 的副本状态。这让你一眼就能了解整体集群健康度。

集群详情页在单个页面内提供资源状态、conditions、基础设施引用、控制面引用以及相关的 Machine。

### 在可视化界面里探索 Cluster API 资源

MachineDeployment、MachineSet、Machine 和 MachinePool 都有专门的视图。这些页面会呈现副本数、所有权关系、provider ID、版本与 conditions，支撑日常运维与调试。

### 直接在 Headlamp 里扩缩工作负载

MachineDeployment 和 MachineSet 内置了 Scale 操作，让你不用终端命令就能在 Headlamp 里调整副本数。

对于由拓扑管理的集群，插件还会提示：扩缩应在 Cluster 这一层执行。

### 不写裸 YAML 也能检查 bootstrap 配置

bootstrap 配置可以按结构化格式查看，包括内联文件、kubelet 参数、额外卷，以及 join 或 init 设置。这样就不必再去手工翻裸 YAML 或 secret。

### 用 Map 视图可视化集群关系

Map 视图以可视化方式展示 Cluster、控制面与 worker 资源之间的关系。它提供了一条更快的路径，去理解所有权层级与整体集群结构。

### Prometheus 指标集成

Cluster API 插件与 [Headlamp Prometheus 插件](https://github.com/headlamp-k8s/plugins/tree/main/prometheus)集成，把指标直接呈现在 Cluster API 资源的详情页里。

当 Prometheus 插件已安装并配置好，指标会内嵌到 Cluster、MachineDeployment、MachineSet 和 Machine 的详情页上。你可以在状态 conditions 与所有权关系旁边看到资源的健康与性能数据，不必切换到另一个仪表盘。

这让调试或日常集群运维时，把基础设施状态与实时指标关联起来更容易——且全部在 Headlamp 内完成。

> 💡 **译注**：为什么「把 Prometheus 指标塞进资源详情页」比看起来更重要？CAPI 的排障有个典型困境：conditions 告诉你「这台 Machine 没起来」，但它不告诉你原因；Prometheus 里有 node-exporter、kubelet 的指标，但你得先在几个标签之间做 join 才能定位到同一台机器。插件做的是把 `Machine` 这个对象的上下文（名字、namespace、providerID）当作查询的锚点，指标按这个锚点取回来的，所以两侧的「同一台机器」是天然对齐的。这也解释了为什么它依赖 Prometheus 插件而不是自己抓取——插件只负责关联视图，不重复实现数据采集。

## 如何使用

安装与使用说明见 [`plugins/cluster-api/README.md`](https://github.com/headlamp-k8s/plugins/blob/main/cluster-api/README.md)。

## 在 LFX Mentorship 中开发

这个插件是在 CNCF LFX Mentorship 计划下、作为 Headlamp 项目的一部分开发的。这个导师计划提供了与 Headlamp 社区紧密合作的机会，同时构建用来改善 Cluster API 管理体验的特性。

重点不只是实现功能，还包括理解 Cluster API 运维中真实世界的可用性挑战。与导师和社区成员的讨论帮助塑造了插件的方向、改善了用户体验，并对平台团队最有用的特性排出了优先级。

这段导师经历也为参与大型开源项目提供了宝贵经验：与 maintainer 协作、参与设计讨论、处理发布反馈，以及基于社区输入迭代特性。

插件的工作仍在继续，在初始 Alpha 版本之外还计划了更多改进与特性。

## 反馈与问题

这是一个 Alpha 版本，社区反馈会直接塑造接下来的方向。

- **Bug 报告：** [提交 issue](https://github.com/kubernetes-sigs/headlamp/issues)
- **特性请求：** [发起讨论](https://github.com/kubernetes-sigs/headlamp/discussions)
- **贡献：** [欢迎 PR](https://github.com/kubernetes-sigs/headlamp/pulls)
- **Kubernetes Slack：** 加入 [#headlamp 频道](https://slack.k8s.io/)提问与讨论

---

## 总结

- **它解决的是「层级不可见」这个具体痛点**：CAPI 的 ownerReferences 链路（Cluster → MachineDeployment → MachineSet → Machine）在 `kubectl` 下只能靠人脑拼，插件把它变成了可点开的详情页与 Map 视图。
- **Alpha 但覆盖面不窄**：六类核心资源、仪表盘、UI 扩缩、KubeadmConfig 结构化查看、ClusterClass 拓扑标记都已具备，且同时支持 `v1beta1` 与 `v1beta2`。
- **扩缩要看清层级**：MachineDeployment 和 MachineSet 的副本可以直接改，但 ClusterClass 管理的集群应在 Cluster 层操作，插件会给出提示——忽略这条提示会与拓扑控制器打架。
- **指标集成是可选加分项**：需要先装 Headlamp Prometheus 插件，价值在于把 conditions 与实时指标放在同一屏，省掉标签 join。
- **属于社区产出**：由 CNCF LFX Mentorship 支持、在 Headlamp 项目下开发，Alpha 阶段的反馈会直接影响后续特性优先级。
