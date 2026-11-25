# Volcano v1.10.0 正式发布：10 项特性强化统一调度与细粒度资源管理

> 原文标题：Volcano v1.10.0 officially released, 10 features to improve the unified scheduling and fine-grained resource management capabilities
> 原文链接：https://www.cncf.io/blog/2024/10/04/volcano-v1-10-0-officially-released-10-features-to-improve-the-unified-scheduling-and-fine-grained-resource-management-capabilities/
> 发布日期：2024-10-04
> 原文作者：Volcano maintainers

---

## 核心要点

- 2024 年 9 月 19 日（UTC+8）Volcano 发布 v1.10.0，版本包含来自 36 位社区贡献者的数百次提交。
- Queue 资源新增 `priority` 字段：数值越大越先拿到资源、回收时越晚被回收；未设置或相等时回退比较 `share`（份额越小优先级越高）。
- `capacity` 插件在 v1.10.0 成为队列管理的默认插件，且与 `proportion` 互斥——升级后必须为队列设置 `deserved` 字段，否则队列无法正常工作。
- Device Plugin 支持按 GPU 型号分别上报（如 `nvidia.com/a100`、`nvidia.com/v100` 而非统一的 `nvidia.com/gpu`），配合 `capacity` 插件实现按型号的资源共享与回收。
- 跟进 Kubernetes v1.30，并补齐 Pod Scheduling Readiness（`schedulingGates`）与 Sidecar 容器资源计入 Pod 总请求两项原生调度能力。
- 大规模场景优化三项：降低 vcjob 更新与同步频率、为 vc-controller 增加 controller gate 开关、所有 controller 共用 shared informer。

## 导读

Volcano 是 CNCF 下面向批处理与 AI 负载的 Kubernetes 调度器，它同时接管微服务和 AI/大数据作业，目标是在同一套云原生平台上做统一调度。v1.10.0 的十项特性可以归成四条主线：队列调度语义（`priority` + `capacity` 默认化）、异构资源细粒度化（按 GPU 型号上报）、跟齐上游 Kubernetes（v1.30、Pod Scheduling Readiness、Sidecar）、以及规模与供应链安全（性能优化、RBAC 收敛、Helm 生命周期修复）。对已有 Volcano 集群而言，最需要注意的是升级动作本身：`capacity` 成为默认插件后，未设置 `deserved` 的队列会失效。读完本文你能判断这次升级对你的集群意味着什么，以及该在哪些地方改配置。

---

2024 年 9 月 19 日（UTC+8），Volcano 社区正式发布 v1.10.0 版本，引入以下新特性：

- 支持队列优先级调度策略
- 支持 GPU 资源的细粒度共享与回收
- 引入 Pod Scheduling Readiness 支持
- 新增 Sidecar 容器调度能力
- 增强 vcctl 命令行工具
- 确保与 Kubernetes v1.30 兼容
- 强化 Volcano 安全措施
- 针对大规模场景优化 Volcano 性能
- 改进 GPU 监控功能
- 优化 Helm Chart 的安装与升级流程

## 支持队列优先级调度策略

在传统大数据处理场景中，用户可以直接设置队列优先级来控制作业的调度顺序。为了降低从 Hadoop/Yarn 迁移到云原生平台的成本，Volcano 支持在队列层级设置优先级，既减少大数据用户的迁移开销，也提升用户体验和资源利用效率。

队列是 Volcano 中的基础资源，每个队列都有自己的优先级。默认情况下，队列的优先级由其 `share` 值决定：`share` 等于队列已分配到的资源除以它的总容量。这一计算自动完成，无需手工配置。`share` 值越小，说明该队列占用的资源越少、饱和度越低，也就越容易优先获得资源。因此 `share` 值更小的队列优先级更高，从而保证资源分配的公平性。

在生产环境中——尤其是在大数据场景下——用户往往更愿意手工设置队列优先级，以便对队列的调度次序有更清晰的预期。由于 `share` 值是动态的、会随资源分配实时变化，Volcano 引入了 `priority` 字段，让用户可以更直观地设置队列优先级。`priority` 越高，队列的地位越高：高优先级队列优先获得资源，而低优先级队列的作业在需要回收资源时会更早被回收。

队列优先级的定义：

```
type QueueSpec struct {
...
  // Priority define the priority of queue. Higher values are prioritized for scheduling and considered     later during reclamation.
  // +optional
  Priority int32 `json:"priority,omitempty" protobuf:"bytes,10,opt,name=priority"`
}
```

为了保证与 `share` 机制的兼容性，Volcano 在计算队列优先级时也会考虑 `share` 值。默认情况下，如果用户没有设置具体的队列优先级，或者多个队列优先级相等，Volcano 会回退到比较 `share` 值——此时 `share` 更小的队列优先级更高。用户可以根据自身需要，在两种优先级策略之间自由选择：用 `priority`，或者用 `share`。

> 💡 **译注**：为什么 Volcano 要同时保留 `share` 和 `priority` 两套机制，而不是简单地用其中一个替换另一个？因为两者的语义完全不同：`share` 是**结果量**，它反映队列此刻占用资源的比例，天然带有「谁已经在用、谁还饿着」的反馈，所以它自动趋向公平；`priority` 是**意图量**，表达的是业务方对队列地位的人为约定（比如核心训练队列必须压过离线批处理队列）。大数据用户从 Yarn 迁过来时，习惯的正是后者——一个静态的、可写进配置的队列等级。二者叠加后的顺序是「先看意图、再看公平」：意图相同或未设置时才用 `share` 排序，这样既尊重了人为约定，又不会让 `share` 的自动化公平性失效。

队列优先级的设计文档请参考：[Queue priority](https://github.com/volcano-sh/volcano/blob/master/docs/design/queue-priority.md)

## 启用 GPU 资源的细粒度共享与回收

Volcano 在 v1.9 中引入了弹性队列容量调度特性，允许用户直接为队列中的每个资源维度设置容量。该特性还支持基于 `deserved` 值的弹性调度，从而在队列之间实现更细粒度的资源共享与回收。

关于弹性队列容量调度的详细设计，请参考[容量调度设计文档](https://github.com/volcano-sh/volcano/blob/master/docs/design/capacity-scheduling.md)。

关于 `capacity` 插件的分步使用指南，请见[Capacity 插件用户指南](https://github.com/volcano-sh/volcano/blob/master/docs/user-guide/how_to_use_capacity_plugin.md)。

为队列配置各维度的 `deserved` 资源示例：

```
apiVersion: scheduling.volcano.sh/v1beta1
kind: Queue
metadata:
  name: demo-queue
spec:
  reclaimable: true
  deserved: # set the deserved field.
    cpu: 64
    memeory: 128Gi
    nvidia.com/a100: 40
    nvidia.com/v100: 80
```

在 v1.10 中，Volcano 把弹性队列容量的支持范围扩展到了不同类型 GPU 资源的上报。NVIDIA 默认的 `Device Plugin` 不区分 GPU 型号，把所有资源统一上报为 `nvidia.com/gpu`。这限制了 AI 训练和推理任务按自身需要选择特定 GPU 型号（例如 A100 或 T4）的能力。为了解决这个问题，Volcano 现在支持在 `Device Plugin` 层面按 GPU 型号分别上报，并与 `capacity` 插件配合，实现更精确的 GPU 资源共享与回收。

关于使用 `Device Plugin` 上报多种 GPU 型号的说明，请参考 [GPU 资源命名指南](https://github.com/volcano-sh/devices/tree/release-1.1/docs/resource-naming)。

**注意：**

在 v1.10.0 中，`capacity` 插件是队列管理的默认插件。请注意 `capacity` 与 `proportion` 插件互不兼容，因此在升级到 v1.10.0 之后，你必须为队列设置 `deserved` 字段，才能保证功能正常。

详细操作说明请参考[Capacity 插件用户指南](https://github.com/volcano-sh/volcano/blob/master/docs/user-guide/how_to_use_capacity_plugin.md)。

`capacity` 插件依据用户设置的 `deserved` 值分配集群资源，而 `proportion` 插件则按队列权重动态分配资源。用户可以根据自身需要，选择 `capacity` 或 `proportion` 插件来管理队列。

关于 `proportion` 插件的更多细节，请访问：[Proportion Plugin](https://volcano.sh/en/docs/plugins/#proportion)。

下面的流程图展示了按型号上报的 GPU 资源如何进入队列容量，并在队列之间被共享与回收：

{{< figure src="/images/posts/cncf/956-volcano-v1-10-0-officially-released-10-features-to-improve-the-unified-scheduling-and-fine-grained-resource-management-capabilities/01-gpu-capacity.svg"
    caption="GPU 型号资源的上报与队列容量链路：Device Plugin 按型号把节点 GPU 注册成独立资源名，capacity 插件据此在队列的 deserved 之间做共享与回收。" >}}

## 引入 Pod Scheduling Readiness 支持

Pod 一旦被创建，就被视为可调度。在 Kube-scheduler 中，调度器会尽力为所有 pending 的 Pod 找到合适的节点。但在现实中，有些 Pod 可能长期处于「缺少必要资源」的状态。这些 Pod 实际上以不必要的方式干扰了调度器（以及 Cluster AutoScaler 等下游组件）的决策与运行，造成资源浪费等问题。Pod Scheduling Readiness 是 Kube-scheduler 的新特性，在 Kubernetes v1.30 中已 GA，成为稳定特性。它通过设置 Pod 的 `schedulingGates` 字段来控制 Pod 的调度时机。

在之前的版本中，Volcano 已经集成了 K8s 默认调度器的全部算法，完整覆盖了 Kube-scheduler 的原生调度功能。因此 Volcano 可以完全替代 Kube-scheduler，作为云原生平台下的统一调度器，支持微服务与 AI/大数据负载的统一调度。在最新的 v1.10 版本中，Volcano 引入了 Pod Scheduling Readiness 调度能力，进一步满足用户在多样场景下的调度需求。

Pod Scheduling Readiness 特性的文档请参考：[Pod Scheduling Readiness | Kubernetes](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-readiness/)

Volcano 的 Pod Scheduling Readiness 设计文档请参考：[Proposal for Support of Pod Scheduling Readiness by ykcai-daniel · Pull Request #3581 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3581)

## 新增 Sidecar 容器调度能力

Sidecar 容器是一种辅助容器，用于支撑主业务容器，承担日志、监控、网络初始化等任务。

在 Kubernetes v1.28 之前，Sidecar 容器的概念只存在于约定俗成的用法中，没有专门的 API 把它与业务容器区分开。两类容器被等同对待，这意味着 Sidecar 容器可能在业务容器之后才启动，也可能在业务容器之前就结束。理想情况下，Sidecar 容器应当在业务容器之前启动、在其之后结束，以保证日志和监控数据的完整采集。

Kubernetes v1.28 在 API 层面正式支持 Sidecar 容器，对 init 容器、Sidecar 容器与业务容器实现统一的生命周期管理。这次更新还调整了 Pod 的资源 requests 与 limits 的计算方式，该特性在 v1.29 进入 Beta 阶段。

这个特性的开发经历了大量讨论，焦点主要在于保持与既有 API 的兼容性、把破坏性变更降到最小。Kubernetes 没有引入新的容器类型，而是复用了 init 容器类型，通过把 init 容器的 `restartPolicy` 设置为 `Always` 来指定 Sidecar 容器。这一做法同时解决了 API 兼容性和生命周期管理两个问题。

随这次更新，Pod 的调度现在会把 Sidecar 容器的资源请求计入业务容器的总请求量。因此，Volcano 调度器也做了相应更新以支持这种新的计算方式，让用户可以用 Volcano 调度 Sidecar 容器。

关于 Sidecar 容器的更多信息，请访问 [Sidecar Containers | Kubernetes](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/)。

## 增强 vcctl 命令行工具

vcctl 是操作 Volcano 内置 CRD 资源的命令行工具。借助它，可以方便地查看/删除/暂停/恢复 vcjob 资源，并支持查看/删除/打开/关闭/更新队列资源。Volcano 在新版本中增强了 vcctl，新增以下功能：

- 支持创建/删除/查看/描述 jobflow 与 jobtemplate 资源

- 支持在指定队列中查询 vcjob

- 支持按队列和 vcjob 过滤查询 Pod

关于 vcctl 的详细指引文档，请参考：[vcctl Command Line Enhancement](https://github.com/volcano-sh/volcano/blob/master/docs/design/command-line-enhancement.md#new-format-of-volcano-command-line)。

## 确保与 Kubernetes v1.30 兼容

Volcano 紧跟 Kubernetes 社区版本节奏，支持 Kubernetes 的每一个主要版本。最新支持的版本是 v1.30，并运行完整的 UT 与 E2E 用例来保证功能与可靠性。

如果你想参与 Volcano 适配新版 Kubernetes 的开发，请参考：[adapt-k8s-todo](https://github.com/volcano-sh/volcano/blob/master/docs/design/adapt-k8s-todo.md) 并参与社区贡献。

## 强化 Volcano 安全措施

Volcano 一贯重视开源软件供应链安全。在许可证合规、安全漏洞披露与修复、仓库分支保护、CI 检查等方面，Volcano 遵循 OpenSSF 定义的规范。Volcano 最近在 GitHub Action 中新增了一条工作流，会在代码合并时运行 OpenSSF 安全检查，并实时更新软件安全评分，以持续提升软件安全性。

同时，Volcano 收敛了各组件的 RBAC 权限，只保留必要权限，避免未授权访问的潜在风险，提升系统安全性。

相关 PR：

[Added the scorecard github action and its badge by harshitasao · Pull Request #3655 · volcano-sh/volcano](https://github.com/volcano-sh/volcano/pull/3655)

[Shrink permissions of vc scheduler & controller by Monokaix · Pull Request #3545 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3545)

[Add pre-install&pre-upgrade hook for admission-init job by Monokaix · Pull Request #3504 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3504)

## 针对大规模场景优化 Volcano 性能

在大规模场景下，Volcano 做了大量性能优化工作，主要包括：

- 优化 vcjob 更新策略，降低 vcjob 的更新与同步频率，减轻 API Server 压力，提升提交任务的 QPS
- 为 vc-controller 增加 controller gate 开关，用户可以选择关闭不需要的 controller，降低内存占用与 CPU 负载
- 所有 controller 使用 shared informer，降低内存占用

## 改进 GPU 监控功能

新版 Volcano 优化并增强了 GPU 监控指标，修复了 GPU 监控不准确的问题，并在 GPU 算力与显存监控指标中增加了节点信息，让用户可以更直观地查看每个节点上每块 GPU 的算力、显存总量与已分配量。

相关 PR：[Update volcano-vgpu monitoring system by archlitchi · Pull Request #3620 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3620/)

## 优化 Helm Chart 的安装与升级流程

Volcano 优化了 helm chart 的安装与升级流程，支持在安装 helm chart 包时设置更多自定义参数，主要包括：

- 通过 helm hook 机制，在 Volcano 安装成功后自动删除 volcano-admission-init job，避免后续用 helm upgrade 时升级失败，相关 PR：[Add pre-install&pre-upgrade hook for admission-init job by Monokaix · Pull Request #3504 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3504)
- 每次安装成功后更新 Volcano admission 所需的 secret 文件，避免在不指定 helm 包名的情况下反复安装与卸载 Volcano 导致 admission 流程失败的问题，相关 PR：[Update volcano-admission secret when it already exists by Monokaix · Pull Request #3653 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3653)
- 支持为 helm 包中的资源对象设置公共 labels，相关 PR：[Add common labels for chart objects by Aakcht · Pull Request #3511 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3511)
- 支持通过 helm 设置 Volcano 各组件的日志级别，相关 PR：[Expose volcano components (controller, scheduler, etc.) log level control to the helm chat values by chenshiwei-io · Pull Request #3656 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3656)
- 支持通过 helm 指定 Volcano 组件的镜像仓库，相关 PR：[add image registry for helm by calvin0327 · Pull Request #3436 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3436)
- 支持通过 helm 设置容器级别的 securityContext，相关 PR：[feat: Add securityContext support at container level in helm chart templates by lekaf974 · Pull Request #3704 · volcano-sh/volcano (github.com)](https://github.com/volcano-sh/volcano/pull/3704)

## 贡献者

Volcano 1.10.0 版本包含了来自 36 位社区贡献者的数百次贡献。感谢大家的付出。

**GitHub 上的贡献者：**

| **@googs1025** | **@WulixuanS** | **@SataQiu** |
| --- | --- | --- |
| **@guoqinwill** | **@lowang-bh** | **@shruti2522** |
| **@lukasboettcher** | **@wangyysde** | **@bibibox** |
| **@Wang-Kai** | **@y-ykcir** | **@lekaf974** |
| **@yeahdongcn** | **@Monokaix** | **@Aakcht** |
| **@yxxhero** | **@babugeet** | **@liuyuanchun11** |
| **@MichaelXcc** | **@william-wang** | **@lengrongfu** |
| **@xieyanker** | **@lx1036** | **@archlitchi** |
| **@hwdef** | **@wangyang0616** | **@microyahoo** |
| **@snappyyouth** | **@harshitasao** | **@chenshiwei-io** |
| **@TaiPark** | **@Aakcht** | **@ykcai-daniel** |
| **@lekaf974** | **@JesseStutler** | **@belo4ya** |

## 参考

发布说明：v1.10.0

<https://github.com/volcano-sh/volcano/releases/tag/v1.10.0>

分支：release-1.10

<https://github.com/volcano-sh/volcano/tree/release-1.10>

---

## 总结

- **队列语义是这次升级的主线**。`priority` 字段把「人为约定的队列等级」正式写进 API，`share` 则继续承担自动公平的角色；两者叠加的顺序是「先 `priority`、后 `share`」，升级后原有依赖 `share` 的公平行为仍然保留。
- **升级前必须先改配置**。`capacity` 成为默认队列管理插件，且与 `proportion` 互斥；没给队列设 `deserved` 的集群升级后队列不会正常工作。`proportion` 仍可选，但需要显式切换。
- **GPU 细粒度化的前提是 Device Plugin 先按型号上报**。调度器只能按它看见的资源名分配，NVIDIA 默认把型号抹平成 `nvidia.com/gpu`，不做这一步就无法把 A100 与 T4 分开调度、分开回收。
- **Volcano 的定位是「可替代 Kube-scheduler 的统一调度器」**。跟进 v1.30、补齐 Pod Scheduling Readiness 与 Sidecar 资源计算，都是在把 Kube-scheduler 的原生能力逐项吸收过来，否则微服务与 AI/大数据负载混部时会出现调度语义缺口。
- **大规模场景的三个优化都指向 API Server 与内存**：降低 vcjob 更新频率、用 controller gate 关掉不需要的 controller、共用 shared informer。集群越大，这三项收益越明显。
- 一句话概括：v1.10.0 是「队列优先级 + 按型号 GPU 配额 + 跟齐上游」的一次合并升级，代价是升级时的一次配置迁移。
