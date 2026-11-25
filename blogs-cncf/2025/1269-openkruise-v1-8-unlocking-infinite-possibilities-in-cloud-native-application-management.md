# OpenKruise v1.8：为云原生应用管理解锁无限可能

> 原文标题：OpenKruise v1.8 unlocking infinite possibilities in cloud-native application management
> 原文链接：https://www.cncf.io/blog/2025/08/13/openkruise-v1-8-unlocking-infinite-possibilities-in-cloud-native-application-management/
> 发布日期：2025-08-13
> 原文作者：YuXing Yuan

---

## 核心要点

- OpenKruise v1.8（2025 年 2 月发布）把 Kubernetes 的 **InPlacePodVerticalScaling** 首次接进 CloneSet、Advanced StatefulSet、Advanced DaemonSet，改资源不用重启 Pod，还能与原地升级镜像同时进行。
- 原地扩容不改变 QoS 才安全：一旦 resources 调整导致 QoS 变化，Kruise-manager 会自动退回**重建 Pod**。
- Advanced StatefulSet 新增 `in-place volume expansion`，配合 `volumeClaimUpdateStrategy` 的 `OnPodRollingUpdate` / `OnDelete` 两种模式，扩 PVC 不用重启 Pod、不用迁数据。
- WorkloadSpread 新增 `targetFilter`，让**没有实现 Scale 子接口**的 AI 工作负载（如 Kubeflow TFJob）也能按角色做多区域、多机型分布。
- PodProbeMarker 打通 serverless：通过 `kruise.io/podprobe` 注解下发探针、结果写回 `.status.conditions[x]`，绕开了 serverless 环境无法部署 Kruise-Daemon 的限制。
- 另外两项运维向改进：SidecarSet 支持按 `partition` 百分比**灰度注入**，Helm 卸载新增 pre-delete hook，防止误删 Kruise 及其 CRD/CR。

## 导读

OpenKruise v1.8 是一次围绕「不重建 Pod」的集中发力：把 Kubernetes 上游的原地资源伸缩接进自己的增强型工作负载，把有状态应用的 PVC 扩容做成滚动过程中的自动动作，再把自定义探针能力延伸到 serverless 场景。这篇文章由项目 maintainer 撰写，逐项给出设计动机、启用方式、限制条件和 YAML 示例，是一份可以直接照着做的升级说明。读者读完能判断三件事：这些能力在你的集群里能不能开、开了之后边界在哪里、以及为什么「控制器代为变更」比「直接改 Pod」更安全。

---

[OpenKruise](https://github.com/openkruise/kruise) 是一套开源的云原生应用自动化管理套件，也是云原生计算基金会（CNCF）托管的孵化中项目。它是基于 Kubernetes 的标准扩展组件，在互联网规模公司的生产环境中被广泛使用；同时它紧跟上游社区标准，并针对互联网规模场景的技术改进与最佳实践做了适配。

2025 年 2 月，OpenKruise 发布了最新版本 1.8[2]。这个版本带来了许多重要更新与增强，目标是进一步提升云原生应用管理的效率、弹性与可靠性。本文对这个新版本做一次全面梳理。

## 1. 拥抱 In-Place VPA：释放资源管理的新潜力

作者：[@LavenderQAQ](https://github.com/LavenderQAQ)、[@ABNER-1](https://github.com/ABNER-1)

在 Kubernetes 1.27 中，`InPlacePodVerticalScaling`（原地 VPA）作为一项重要增强被引入，用以提升资源管理的灵活性与效率。该特性最近在 Kubernetes 1.33 中进入 Beta，反映出它的稳定性提升、已适合生产环境。

Kruise 一直致力于增强用户的工作负载管理能力。在 Kruise 1.8 中，我们首次把 InPlacePodVerticalScaling 与 CloneSet、Advanced StatefulSet、Advanced DaemonSet 这类增强型工作负载集成起来。用户可以直接修改工作负载中的资源配置，对工作负载下所有 Pod 做原地资源伸缩而无需重启；也可以在做 Pod 原地升级时，同时完成资源伸缩与镜像升级，而不重建 Pod。这一集成带来了一种尚未被 Kubernetes 原生工作负载纳入的、独特且优化的资源管理体验，让用户在利用这项创新特性时拥有明显优势。

### 1.1 核心亮点

● **更简单、更稳定的规格变更**

在过去，无论是用户手动调整资源，还是 VPA 推荐的资源调整，都会触发实例重建，可能带来运维中断或系统不稳定。这种做法在高负载场景下风险尤为突出——在流量高峰期升级数据库资源会变成一件高风险的事，可能引发连锁反应。此外，当前的 VPA 实现依赖 webhook 去修改新扩容出来的实例，这会在运行时配置与 Pod 模板之间造成规格漂移（specification drift）。这一架构限制妨碍了可见性，也常常让本应生效的资源优化无法真正落地。

● **未来与 VPA 集成，实现更稳定的纵向伸缩**

借助工作负载控制器本身编排 Pod 生命周期的能力，我们可以实现带内建可用性保护的协同变更管理。我们的路线图包括让 VPA 通过标准化的工作负载接口发起资源调整，确保已有实例与新开通实例的配置更新保持一致。这种以控制器为中心的方式消除了对 Pod 的直接操作，降低了并发控制器冲突修改导致可用性下降的风险，同时保持严格的服务等级目标。

下图对比了两种资源变更路径的差别：

{{< figure src="/images/posts/cncf/1269-openkruise-v1-8-unlocking-infinite-possibilities-in-cloud-native-application-management/01-inplace-vpa.svg"
    caption="传统 VPA 走「重建实例」路径，运行态与 Pod 模板会漂移；Kruise 1.8 由工作负载控制器代为原地伸缩，仅当 QoS 变化时才回退到重建。" >}}

### 1.2 启用该特性

#### 1. 确保 Kubernetes 集群支持

确认你的 Kubernetes 集群已启用 **InPlacePodVerticalScaling** 特性。

#### 2. 在安装/升级 Kruise 时启用

安装或升级 Kruise 时，启用 **InPlaceWorkloadVerticalScaling**。

#### 3. 配置更新策略

把更新策略设为 **InPlaceIfPossible** 或 **InPlaceOnly**。

### 1.3 当前能力与限制

● **支持的资源类型**

只有 CPU 和内存资源可以调整。

● **环境约束**

在 **Cgroupv1** 环境中运行存在一定限制。

● **调整限制**

如果资源调整导致 Pod 的 QoS 等级发生变化，Kruise-manager 会自动回退为重建 Pod。

### 1.4 配置示例

```
apiVersion: apps.kruise.io/v1alpha1
kind: CloneSet
spec:
  template:
    spec:
      containers:
        - name: example-container
          resources:
            requests:
              memory: "512Mi"
              cpu: "500m" # Adjusted from 1 -> 500m / 2
  updateStrategy:
    type: InPlaceIfPossible
```

#### 注意事项：

● Kubernetes 中的 **InPlacePodVerticalScaling** 特性仍在演进。在生产环境部署前，请仔细评估其适用性。

● 持续关注最新进展。

> 💡 **译注**：为什么强调「QoS 变化就要重建」？因为 Pod 的 QoS 等级（Guaranteed / Burstable / BestEffort）在调度和驱逐时会被 kubelet 与 eviction manager 使用，而 cgroup 的层级结构在 Pod 创建时就已定型。把 requests 调到等于 limits 会让 Pod 从 Burstable 变成 Guaranteed，这需要重排 cgroup 层级，无法原地完成——所以回退到重建不是实现偷懒，而是内核侧的真实约束。

## 2. 重新定义有状态工作负载的存储管理

作者：[@ABNER-1](https://github.com/ABNER-1)

在 Kubernetes 的演进过程中，Volume Expansion 特性[6] 在 1.8 版本引入，并在 1.24 版本成为正式可用（GA）特性。然而，由内置 StatefulSet 管理的 PersistentVolumeClaim（PVC）并没有充分利用这一特性。用户不得不手动批量更新 PVC 来维持容量，而新扩容出来的 PVC 仍然沿用原始配置，使得有状态工作负载的存储管理既复杂又低效。

从早期版本开始，Kruise 就允许用户通过直接修改 StatefulSet 的 volume template 来管理新 PVC 的容量。在最新的 Kruise 1.8 中，我们为 StatefulSet 引入了 `in-place volume expansion support`，目标是革新有状态应用的存储管理方式。

### 2.1 核心亮点：无缝扩容、简化运维

**1. 原地扩容：无需重启 Pod、无需数据迁移**

对有状态应用来说，存储容量扩容往往意味着高昂的维护成本和潜在的业务中断风险。Kruise 1.8 的原地扩容特性允许用户直接提升 Advanced StatefulSet 所管理 PVC 的容量，而无需重启 Pod 或迁移数据。这不仅显著减少了应用停机时间，也极大简化了存储管理流程。

**2. 渐进变更：与滚动更新策略结合**

Kruise 1.8 还引入了与 Pod 滚动顺序结合的渐进变更机制。借助这种方式，用户可以逐步、安全地把存储容量扩容应用到已有 PVC 上，确保变更过程平滑可靠，并把对业务的影响降到最低。

**3. 自动化管理：无需手工操作**

过去，用户需要手动批量更新 PVC 配置，既繁琐又容易出错。现在，借助 Kruise 的自动化管理能力，你可以轻松实现对新增与既有 PVC 的统一管理，显著提升运维效率。

### 2.2 特性限制

1. 使用的 Kubernetes 集群必须启用 Volume Expansion，或版本高于 1.24。
2. 要扩容的 PVC 所使用的 StorageClass 必须由 CSI 管理并支持卷扩容。你可以通过 StorageClass 对象的 `allowVolumeExpansion` 字段来判断。
3. 要使用该特性，需要在安装或升级 Kruise 时启用 `StatefulSetAutoResizePVCGate` 特性门控。

### 2.3 使用示例

通过 `volumeClaimUpdateStrategy` 字段控制卷更新策略，包含 `OnPodRollingUpdate` 与 `OnDelete` 两种模式。

`OnPodRollingUpdate` 模式允许在 Pod 滚动更新过程中自动调整 PVC 大小，而 `OnDelete` 模式要求手动删除旧 PVC 后，才会用新的 volume template 重建 PVC。这一特性极大提升了有状态应用存储管理的灵活性与效率，让存储在需求变化时更容易调整。示例配置如下：

```
apiVersion: apps.kruise.io/v1beta1
kind: StatefulSet
spec:
  # ...
  volumeClaimUpdateStrategy:
    # Options are OnPodRollingUpdate and OnDelete
    #   OnPodRollingUpdate: controller will automatically expand PVC during pod upgrade
    #   OnDelete: controller will only use the new volume claim template to reconstruct PVC after PVC deletion
    #             i.e., the default PVC update strategy before Kruise version 1.7.
    type: OnPodRollingUpdate 
  volumeClaimTemplates:
    # ...
    spec:
      resources:
        requests:
          storage: 2Gi # 1Gi -> 2Gi
      storageClassName: allow-volume-expansion
```

修改 Advanced StatefulSet 的 spec 后，你可以观察 status 中的变化来监控 PVC 的变更情况：

```
status:
  #...
  volumeClaimTemplates:
    - compatibleReadyReplicas: 0 # Number of PVCs with completed changes
      compatibleReplicas: 1 # Number of PVCs with updated spec sizes
      volumeClaimName: data0
```

下图展示两种 PVC 更新模式在时序上的差异：

{{< figure src="/images/posts/cncf/1269-openkruise-v1-8-unlocking-infinite-possibilities-in-cloud-native-application-management/02-pvc-resize.svg"
    caption="OnPodRollingUpdate 把扩容挂到 Pod 滚动升级上，PVC 原地变大；OnDelete 则必须等 PVC 删除重建，新模板才生效，因此新老 PVC 容量会短暂不一致。" >}}

## 3. 用 WorkloadSpread 的能力赋能 AI 工作负载

作者：[@AiRanthem](https://github.com/AiRanthem)

在 Kubernetes 生态中，多区域管理与灵活调度一直是复杂工作负载的核心需求。自 WorkloadSpread 在 Kruise 0.10.0 中引入以来，它为用户提供了一种非侵入的方式，对跨区域、跨节点的工作负载做细粒度管理。无论是按主机或可用区横向打散工作负载，还是按比例与优先级做分区管理，WorkloadSpread 都展现出强大的灵活性与适应性。

然而在实际应用中，我们发现并非所有工作负载都能完全满足 WorkloadSpread 的前提假设。例如 AI 工作负载（如 Kubeflow 中的 TFJob），由于采用多角色设计，没有实现 Kubernetes 的 Scale 子接口，因此无法直接利用 WorkloadSpread 提供的能力。这类工作负载往往需要跨专用硬件或不同可用区部署，以获得更好的性能与灵活性，因此对多区域管理的需求格外迫切。

在 Kruise 1.8 中，我们针对这一痛点做了重要升级——支持未实现 Scale 子接口的工作负载。借助新增的 `targetFilter` 配置，用户现在可以轻松地把 WorkloadSpread 的能力应用到 TFJob 这类复杂 AI 工作负载上，实现更高效的资源分配与管理。

下面是 WorkloadSpread `targetFilter` 的示例配置。更详细的文档请参考 WorkloadSpread 文档。

```
apiVersion: apps.kruise.io/v1alpha1
kind: WorkloadSpread
spec:
  # ...
  targetRef:
    apiVersion: kubeflow.org/v1alpha1
    kind: TFJob
    name: tfjob-demo
  # Use targetFilter to provide support for workloads without the Scale subinterface
  targetFilter: 
    selector:
      # Use selector to filter instances managed by targetRef
      matchLabels:
        role: worker
    replicasPathList:
      # Use replicasPathList to specify the total number of replicas needed by targetRef
    - spec.tfReplicaSpecs.Worker.replicas
```

## 4. 自定义探针：为 Serverless 场景注入新活力

作者：[@zmberg](https://github.com/zmberg)

自 PodProbeMarker 自定义探针特性在 Kruise 1.3 中引入以来，它凭借灵活的扩展能力和广泛的应用场景，迅速成为开发者信赖的工具。特别是在游戏解决方案 `OpenKruise Game`（OKG）中，基于 PodProbeMarker 的服务质量探针能力帮助大量游戏开发者实现了高效稳定的服务管理，使其成为业界首选工具。

然而在 **serverless 场景**下，PodProbeMarker 的自定义探针能力一度面临挑战。在 Kruise 1.8 之前的版本中，PodProbeMarker 的实现依赖节点组件 **Kruise-Daemon**，而该组件无法部署在 serverless 环境中，从而限制了探针能力。

现在，随着 Kruise 1.8 发布，这个问题终于得到解决！Kruise 团队针对 serverless 场景做了优化，把 PodProbeMarker 协议延伸到 serverless Pod 上，为自定义探针提供了新的可能。你现在可以在 serverless 场景中充分利用资源，同时享受高质量的自定义服务探针能力，为服务运行保驾护航。

PodProbeMarker 协议在 serverless 场景下的扩展方式如下：

1. Kruise-manager 通过注解 `kruise.io/podprobe` 把需要的探针加到 serverless Pod 上。
2. serverless 侧对 PodProbeMarker 的实现从注解 `kruise.io/podprobe` 读取探针信息、执行探针，并把结果写入 Pod 的 `.status.conditions[x]`。
3. Kruise-manager 从 serverless Pod 的 `.status.conditions[x]` 读取探针执行结果，并执行 `markerPolicy` 中定义的标记动作。

更详细的协议与支持的容器服务商列表，请参考 PodProbeMarker 文档。

下图示意 serverless 场景下的探针协议闭环：

{{< figure src="/images/posts/cncf/1269-openkruise-v1-8-unlocking-infinite-possibilities-in-cloud-native-application-management/03-probe-serverless.svg"
    caption="Kruise-Daemon 无法部署在 serverless 节点上，于是探针配置改用 annotation 下发、结果改用 Pod status conditions 回传，双方只依赖两个标准 Kubernetes 面。" >}}

## 5. SidecarSet 渐进注入：更细粒度的版本控制

作者：[@AiRanthem](https://github.com/AiRanthem)

在 Kubernetes 的云原生生态中，**SidecarSet** 已成为 Kruise 最受欢迎的特性之一，是简化 sidecar 容器管理与运维的有力工具。无论是日志采集、监控 agent 还是服务网格组件，SidecarSet 优雅的设计帮助用户轻松应对复杂的生产环境需求。然而在之前的版本中，对渐进注入场景的支持有所欠缺，给需要细粒度版本控制的用户带来了一些不便。

现在，Kruise 1.8 通过增加**渐进注入能力**带来了新的增强，为 SidecarSet 提供了前所未有的灵活性与控制力。无论你想逐步验证新版本的稳定性，还是需要实现复杂的发布策略，Kruise 1.8 都提供了有力支持。示例配置如下：

```
apiVersion: apps.kruise.io/v1alpha1
kind: SidecarSet
metadata:
  name: sidecarset
spec:
  # ...
  injectionStrategy:
    revision:
      # Specify the version to inject
      revisionName: revision-a
      # Options: Always and Partial
      #  Always: Always inject the specified version, in this case, revision-a
      #  Partial: Combine injection with the partition percentage to control the percentage of the specified version injected
      policy: Partial
  updateStrategy:
    partition: 70%
```

这一配置让你可以精确控制 sidecar 容器的注入，支持按具体需求定制的进阶部署策略。

## 6. Helm Pre-delete Hook：Kruise 误删保护

作者：[@AiRanthem](https://github.com/AiRanthem)

在 Kruise 1.7.3 之前的版本中，用 Helm 卸载 Kruise 存在显著风险，因为这个操作会把 Kruise 本身、它的自定义资源定义（CRD）以及关联的自定义资源（CR）一并删除。

从 Kruise 1.7.3 开始，Helm 卸载流程中引入了一个 pre-delete hook。该 hook 会检查集群中是否存在由 Kruise 管理的自定义资源；如果发现这类资源，卸载流程就会被中止，从而避免误卸载造成的数据丢失与服务中断。这一改进显著提升了用 Helm 管理 Kruise 的安全性。

> 💡 **译注**：这里的风险点在于 CRD 删除是级联的——Helm 默认把 CRD 当作普通资源处理，卸载时一并删掉，而删掉 CRD 会连带删除所有该类型的 CR 实例。生产环境里这些实例往往就是业务负载定义（如 CloneSet），恢复只能靠备份。所以这个 hook 属于「加一道保险」，升级到 1.7.3 及以上是低成本高收益的动作。

## 未来展望

完整的升级与使用指引，请参考官方 [Kruise 文档](https://openkruise.io/docs/)[4]。我们相信 Kruise 1.8 能让你更有效地管理云原生应用，并提升应用管理体验。

### 持续的技术演进

Kruise 致力于为用户提供出色的云原生方案。为了实现这一愿景，我们规划了三个令人期待的版本：

#### 1. 1.9 版本：

- 将 LWS 与 Advanced StatefulSet 集成，提供原地升级能力
- 为原地升级的重启限制开发解决方案
- 为 ConfigmapSet 实现渐进变更策略

#### 2. 2.0 版本：

- 将 Kruise API 升级到 v1beta1

#### 3. 2.1 版本：

- 开发极简的 Kruise 组件部署方案
- 引入新的 Liveness Probe 特性

### 参与进来

欢迎通过 GitHub / Slack / 钉钉 / 微信加入 OpenKruise。有什么想向社区广播的内容？可以在我们的双周社区会议（中文）[3] 上分享，或通过下面的渠道：

● 在 Slack（英文）[5] 上加入社区。

● 在钉钉上加入社区：搜索群 ID **23330762**（中文）。

● 在微信上加入社区（新）：搜索用户 `openkruise`，让机器人邀请你（中文）。

● [1] [OpenKruise github 仓库](https://github.com/openkruise/kruise)
● [2] [ChangeLog](https://github.com/openkruise/kruise/blob/master/CHANGELOG.md)
● [3] [双周社区会议（中文）](https://alidocs.dingtalk.com/i/nodes/14dA3GK8gjnMXbzEIoej1BL5J9ekBD76)
● [4] [Kruise 文档](https://openkruise.io/docs/)
● [5] [Slack 频道](https://kubernetes.slack.com/channels/openkruise)
● [6] [kubernetes volume-expansion ga](https://kubernetes.io/blog/2022/05/05/volume-expansion-ga/)

---

## 总结

- **原地能力是这一版的主线**：资源伸缩（InPlacePodVerticalScaling 接进增强型工作负载）、存储扩容（Advanced StatefulSet 原地扩 PVC）、探针（serverless 场景）三件事的共同点都是「不重建 Pod」，直接换来的是停机窗口的消失。
- **开启顺序不能颠倒**：In-Place VPA 需要集群侧 `InPlacePodVerticalScaling` 加 Kruise 侧 `InPlaceWorkloadVerticalScaling` 两个门控同时打开，并显式设置 `InPlaceIfPossible` / `InPlaceOnly`；PVC 扩容则依赖 `StatefulSetAutoResizePVCGate` 与 StorageClass 的 `allowVolumeExpansion`。
- **边界要提前确认**：只有 CPU 和内存可调、Cgroupv1 受限、QoS 变化自动回退重建；PVC 扩容要求 CSI 且集群 ≥ 1.24。把这些边界写进变更预案，比事后排查便宜得多。
- **AI 工作负载补上了调度短板**：`targetFilter` 让没实现 Scale 子接口的 TFJob 也能按 role 打散到不同可用区与机型，这是多区域容量规划的前提。
- **运维安全项不要忽略**：SidecarSet 的 `partition` 百分比注入让 sidecar 版本发布可以灰度；Helm pre-delete hook 是防误删的最后一道保险。
