# Volcano v1.16 发布：NamespaceQueue、fairshare，以及更广阔的 HyperNode 生态

> 原文标题：Volcano v1.16 Released: NamespaceQueue, fairshare, and a broader HyperNode ecosystem
> 原文链接：https://www.cncf.io/blog/2026/10/28/volcano-v1-16-released-namespacequeue-fairshare-and-a-broader-hypernode-ecosystem/
> 发布日期：2026-10-28
> 原文作者：Volcano Maintainers

---

## 核心要点

- v1.16.0 引入 **Unschedulable Job Cache**：记录 Job 无法调度的原因并跳过重复检查，只在相关事件发生时重新评估；默认关闭，可用 feature gate 打开，watchdog 默认 5 分钟后强制重试。
- **NamespaceQueue** 把队列层级下放到 namespace 内：管理员通过 `spec.allowedNamespaces` 授权资源池，租户在自己边界内管理 `capability / deserved / guarantee / reclaimable`，Job 用 `queue: namespace/training` 引用。
- **fairshare** 插件借鉴 Slurm，按 namespace 累计 `resource-seconds` 并做指数衰减（半衰期默认 **4 小时**），补上 DRF 只看「当前占用」的盲区；它只影响 pending 排序，**不抢占**已运行的 Job。
- **PodGroup 拓扑反亲和**让多个推理副本分散到不同 supernode，避免共享故障域；仅在 `allocate` 阶段生效，Backfill 的 BestEffort Pod 不享受该保证。
- **HyperNode controller 可独立部署**：使用其他调度器的平台也能复用拓扑发现（UFM、节点标签）和 supernode 管理，通过 HyperNode API 读取结果。
- 同步带来 Kubernetes **1.36** 支持、批量 Pod 分发的负载估算、DRA 打分，以及加速器与稳定性改进；源码构建需要 **Go 1.26**。

## 导读

Volcano 1.16 的重点不是「又加了几个插件」，而是把两件长期存在的问题收口：调度器在长期排队积压下的无效重算，以及多租户环境下「队列」与「namespace」这两个管理边界的错位。前一个问题用 Unschedulable Job Cache 解决——把「为什么排不上」缓存下来，等真正相关的变化发生时再唤醒；后一个问题用 NamespaceQueue 和 fairshare 组合解决——前者让租户在自己的 namespace 里管理队列层级，后者把历史用量带进同一队列内的公平性比较。此外 HyperNode 从「必须跟 Volcano 一起跑」变成可独立部署的控制器，这是生态层面的一步。文末的升级说明有几条容易踩的坑，比如 NamespaceQueue 必须配 hierarchical capacity 且不能与 proportion 同开。

---

Volcano v1.16.0 已发布。[v1.16.0](https://github.com/volcano-sh/volcano/releases/tag/v1.16.0) 引入了 NamespaceQueue 与 fairshare 插件。租户可以在自己的 namespace 内使用层级队列，在管理员授权的资源池范围内组织配额与队列层级。fairshare 把历史资源消耗纳入共享同一队列的多个 namespace 之间的调度决策，改善跨团队的公平性。

本次发布还扩展了 HyperNode 生态。使用其他调度器的平台可以单独部署 HyperNode controller，用它发现拓扑、管理 supernode 及其层级，再通过 HyperNode API 把这份信息集成进去。对于使用 Volcano 的推理服务，新增的 PodGroup 拓扑反亲和规则可以把实例分散到不同 supernode，降低暴露于同一故障域的风险。

调度器性能改进包括 Unschedulable Job Cache：记录 Job 无法调度的原因，并跳过重复检查直到阻塞条件发生变化。节点打分、缓存更新和队列查找也变得更高效。此外，本次发布带来 Kubernetes 1.36 支持、批量 Pod 分发的负载估算、DRA 打分，以及加速器与稳定性方面的改进。

## 亮点

- **调度器性能与可扩展性**：Unschedulable Job Cache 减少积压重试，同时优化节点打分、缓存更新与队列查找。
- **namespace 本地的队列层级**：租户可以在自己的 namespace 与管理员授权的资源池内管理层级队列、配额与资源共享。
- **基于 fairshare 的长期公平性**：借鉴 Slurm 的用量衰减，改善以 namespace 隔离、共享同一队列的租户之间的公平性。
- **PodGroup 拓扑反亲和**：required 与 preferred 规则把工作负载实例分散到不同 HyperNode 域。
- **更广阔的 HyperNode 生态**：其他调度器无需运行 Volcano 的其他组件，即可复用拓扑发现与 supernode 管理能力。

## 关键特性

### 1. 调度器性能与可扩展性

v1.16.0 引入 Unschedulable Job Cache，以改善大规模 pending 积压下的调度表现，同时优化了节点打分、缓存更新和队列查找。

**Unschedulable Job Cache**

一个 Job 可能因为队列已满、集群没有合适资源，或没有节点能满足其放置约束而持续处于 Pending。每个调度周期重复同样的检查只会增加工作量，并不会改变结果。在积压量大时，这些重试还会与「本来可以跑起来」的新提交 Job 争抢调度资源。

新的 `UnschedulableJobCache` 记录 Job 无法调度的原因。插件通过事件提示（event hint）指明「哪些变化」可能让该 Job 变得可调度。后续调度周期会跳过被缓存结果覆盖的那些检查，直到相关变化请求重试。这在长期存在不可调度积压的集群里减少了重复工作、提升了调度性能。

**关键能力**：

- **选择性跳过**：依据拒绝原因，跳过入队检查、整个 Job 的评估，或针对特定 task 的检查，同时遵守 gang 要求。
- **事件驱动唤醒**：节点标签更新可以唤醒因节点亲和性而阻塞的 Job；资源释放或 Queue 变更可以唤醒因资源或配额阻塞的 Job。存储与 DRA 事件也可以通过插件提示支持。
- **安全回退**：只有当每一个拒绝该 Job 的插件都提供了安全提示时，该 Job 才会被缓存。其他 Job 继续走正常的逐周期评估。
- **保留调度语义**：被缓存的 Job 依然对 pending 需求、队列核算和 gang 要求可见。唤醒之后、真正放置之前，正常检查会再跑一遍。
- **有界重试**：watchdog 会在可配置的最大跳过时长后重试被缓存的 Job，默认五分钟。内存中的缓存会在调度器重启时清空。

该特性默认关闭。通过调度器 feature gate 启用：

```
helm upgrade --install volcano volcano-sh/volcano \
  --namespace volcano-system --create-namespace --version 1.16.0 \
  --set custom.scheduler_feature_gates="UnschedulableJobCache=true"
```

初始覆盖范围包括 Volcano 集成的上游 predicates、原生 Resource Fit、proportion，以及非层级 capacity。层级 capacity 的拒绝，以及来自未提供 hint provider 的插件的拒绝，仍然每个周期都会重新评估。可选的按 Job 调试指标会上报跳过次数、唤醒次数和 watchdog 过期次数。

相关链接：

- PR：[#5848](https://github.com/volcano-sh/volcano/pull/5848)、[#5644](https://github.com/volcano-sh/volcano/pull/5644)
- 设计与性能结果：[Unschedulable Job Cache](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/design/unschedulable-job-cache.md)
- 用户指南：[Enable the Unschedulable Job Cache](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/user-guide/how_to_enable_unschedulable_job_cache.md)
- 贡献者：@[JesseStutler](https://github.com/JesseStutler)

多个打分插件现在可以在一次共享遍历中给节点打分，在同时启用多个插件时降低打分开销。节点更新与队列查找也避免了不必要的对象拷贝与遍历。（[#5928](https://github.com/volcano-sh/volcano/pull/5928)、[#5556](https://github.com/volcano-sh/volcano/pull/5556)、[#5506](https://github.com/volcano-sh/volcano/pull/5506)）

[Volcano](https://volcano.sh/) 会继续改进性能与可扩展性。后续工作将围绕调度效率、缓存与事件处理、状态更新展开，并以工作负载基准测试和生产反馈为依据。

> 💡 **译注**：这里的「缓存」缓存的是**结论**而不是工作负载对象——它记住的是「这个 Job 因为哪几个插件拒绝而排不上」，而不是把 Job 藏起来。因此必须同时满足两个条件才敢跳过：每个拒绝者都给出了可观测的「变化类型」提示（否则不知道该等什么事件），以及唤醒后要重新跑一遍完整检查（否则会用到过期状态）。这也是为什么层级 capacity 的拒绝暂时不进缓存——它的阻塞条件难以用单个事件表达。

### 2. NamespaceQueue 把队列层级带给 Namespace

平台的租户模型各不相同。有的通过集群级 Queue 给租户分配资源池；有的把 namespace 当作团队或项目的管理边界，并希望租户在这个边界内自行配置队列配额与层级。NamespaceQueue 支持这种基于 namespace 的模型，让队列管理与租户归属对齐。

`NamespaceQueue` 引入了一个 namespaced 资源，带有与 Queue 相同的资源治理概念，包括 `capability`、`deserved`、`guarantee` 和 `reclaimable`。管理员通过 `spec.allowedNamespaces` 授权某个 namespace 把它的队列层级挂到集群级 Queue 上。租户随后就可以在这个边界内管理自己的层级。

这把「资源池授权」与「日常的租户队列管理」分开了。不同 namespace 可以使用相同的队列名字，而不会共享队列身份。

{{< figure src="/images/posts/cncf/1645-volcano-v1-16-released-namespacequeue-fairshare-and-a-broader-hypernode-ecosystem/01-namespacequeue.svg"
    caption="NamespaceQueue：管理员在集群级 Queue 上用 allowedNamespaces 授权资源池，租户在 team-a 内自建 training / inference 等子队列，Job 以 queue: namespace/training 引用。" >}}

该特性默认关闭。Helm 开关会启用参与的 controller、scheduler 和 admission 组件，并在使用 chart 默认调度器配置时选择 hierarchical capacity：

```
helm upgrade --install volcano volcano-sh/volcano \
  --namespace volcano-system --create-namespace --version 1.16.0 \
  --set custom.namespace_queue_enable=true
```

先创建 namespace 与已授权的父 Queue，再创建租户队列：

```
apiVersion: v1
kind: Namespace
metadata:
  name: team-a
---
apiVersion: scheduling.volcano.sh/v1beta1
kind: Queue
metadata:
  name: research
spec:
  capability:
    cpu: "100"
    memory: "200Gi"
  deserved:
    cpu: "100"
    memory: "200Gi"
  allowedNamespaces:
  - team-a
---
apiVersion: scheduling.volcano.sh/v1beta1
kind: NamespaceQueue
metadata:
  name: training
  namespace: team-a
spec:
  parent: cluster/research
  capability:
    cpu: "40"
    memory: "80Gi"
  deserved:
    cpu: "40"
    memory: "80Gi"
  reclaimable: true
```

在租户的 namespace 内为租户授予 `namespacequeues` 的 RBAC 权限。等到 NamespaceQueue 报告 `Ready=True` 和 `Authorized=True` 之后，`team-a` 里的 Job 和 PodGroup 就可以这样引用它：

```
spec:
  queue: namespace/training
```

裸名字仍然指向集群级 Queue。`cluster/<name>` 标识集群级 Queue 父级，而不带前缀的父名标识同一 namespace 内的 NamespaceQueue。初始的调度支持使用 hierarchical capacity，不要同时启用 proportion。

相关链接：

- PR：[#5590](https://github.com/volcano-sh/volcano/pull/5590)、[#5629](https://github.com/volcano-sh/volcano/pull/5629)
- 用户指南：[NamespaceQueue](https://volcano.sh/docs/UserGuide/user_guide_how_to_use_namespace_queue)
- 设计文档：[Namespace-scoped Queues](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/design/namespace-queue.md)
- 贡献者：@[gitGurugu](https://github.com/gitGurugu)

### 3. fairshare 改善长期租户公平性

Volcano 传统上围绕集群级 Queue 组织资源共享与配额治理，这适合「每个租户一个专属队列」的部署形态。另一些平台把 namespace 作为团队或项目的隔离边界，多个租户提交到同一个 Queue。这类部署既需要共享队列内部的公平性，也需要队列之间的公平性。

仅靠「当前分配快照」无法刻画一段时间内的资源消耗。如果一个 namespace 持续提交 GPU Job，每个完成的 Job 可能立刻被同一 namespace 的下一个 Job 替换。后到的租户就算等待，也难以改变「先到者已经消耗了大量计算时间」这个事实。

受 Slurm 的 fair-share 调度启发，新的 `fairshare` 插件以 namespace 识别租户，并跟踪每个 namespace 在一个队列内的累计 `resource-seconds`。消耗按指数衰减，半衰期可配置，默认四小时。历史消耗较低的 namespace 会获得更早的考虑机会，而较早的用量会逐渐失去影响力。

{{< figure src="/images/posts/cncf/1645-volcano-v1-16-released-namespacequeue-fairshare-and-a-broader-hypernode-ecosystem/02-fairshare.svg"
    caption="fairshare 与 DRF 互补：DRF 比较当下的资源占用，fairshare 把衰减后的历史用量叠加进来，只影响 pending Job 的排序，不抢占已运行 Job。" >}}

fairshare 与 DRF 的「当前资源公平」互补。它影响 pending Job 的排序，也可以选择性地把住入队准入。它不会抢占已经在运行中的 Job。运维人员可以选择目标队列和资源类型，也可以选择把用量状态持久化到 ConfigMap 以跨调度器重启保留。

调度器配置示例：

```
actions: "enqueue, allocate, backfill"
tiers:
- plugins:
  - name: priority
  - name: gang
  - name: conformance
  - name: fairshare
    arguments:
      fairshare.targetQueues: "gpu-queue"
      fairshare.resourceKey: "nvidia.com/gpu"
      fairshare.halfLifeMinutes: "240"
      fairshare.enableEnqueueGate: "false"
      fairshare.persistState: "false"
- plugins:
  - name: drf
  - name: capacity
  - name: predicates
  - name: nodeorder
```

把 `fairshare` 放在 `drf` 之前，这样历史用量可以在 DRF 做出比较之前先影响比较。当 PriorityClass 应当优先时，把 `priority` 保持在最前面。状态持久化和入队门禁默认关闭。

相关链接：

- 特性 PR：[#5161](https://github.com/volcano-sh/volcano/pull/5161)
- 设计文档：[Fair Share Scheduling](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/design/fairshare.md)
- 用户指南：[Fairshare Plugin](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/user-guide/how_to_use_fairshare_plugin.md)
- 特性贡献者：@[dmildh-absci](https://github.com/dmildh-absci)

### 4. PodGroup 拓扑反亲和

让每个工作负载实例留在单一拓扑域内，并不能保证不同实例使用彼此分离的域。举例来说，多个推理副本可以各自满足自身的网络局部性约束，但最终仍然落在同一个 supernode 上。该域一旦发生故障，可能影响全部实例。

`group-topology-affinity` 插件增加了跨 HyperNode 域的 required 与 preferred PodGroup 反亲和。规则按 PodGroup 的标签选择对端 PodGroup，也可以选择 namespace。它们与 networkTopology 组合使用，使每一组内部保持聚集，同时不同组使用彼此分离的域。

把这些条目加入现有的调度器插件列表，保留其余 actions 与插件：

```
- name: group-topology-affinity
  arguments:
    weight: 10
- name: network-topology-aware
  arguments:
    weight: 10
```

在包含 supernode 层级的 HyperNode 树中，为每个参与的 PodGroup 做如下配置，并按实例修改名字：

```
apiVersion: scheduling.volcano.sh/v1beta1
kind: PodGroup
metadata:
  name: inference-a
  namespace: default
  labels:
    app: model-a
spec:
  minMember: 2
  queue: default
  networkTopology:
    mode: hard
    highestTierName: supernode
  topologyAffinity:
    podGroupAntiAffinity:
      required:
      - podGroupSelector:
          matchLabels:
            app: model-a
        topologyTierName: supernode
```

成员 Pod 必须使用 `schedulerName: volcano` 以及 `scheduling.k8s.io/group-name` 注解。规则匹配的是 PodGroup 标签，不是 Pod 标签。一个 term 要么指定 `topologyTierName`，要么指定 `topologyTier`。preferred 规则还需要一个 1 到 100 的权重。

约束在 `allocate` 阶段生效。通过 backfill 放置的 BestEffort Pod 不会获得这一隔离保证。SubGroup 亲和/反亲和、跨 PodGroup 亲和，以及运行中 Pod 的自动迁移，都超出本次实现范围。

相关链接：

- PR：[#5349](https://github.com/volcano-sh/volcano/pull/5349)
- 设计文档：[PodGroup Topology Affinity](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/design/group-topology-affinity.md)
- 用户指南：[PodGroup Anti-Affinity](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/user-guide/how_to_use_podgroup_anti_affinity.md)
- 贡献者：@[wangyang0616](https://github.com/wangyang0616)

### 5. 把 HyperNode 生态扩展到更多调度器

使用其他调度器的平台，同样可能需要发现集群拓扑、管理 supernode 及其层级。此前，复用 HyperNode 需要运行 Volcano 的 aggregate controller manager。v1.16.0 让 HyperNode controller 可以独立部署，把它的拓扑发现与管理能力开放给更多调度系统。

平台可以只部署这个 controller，并复用已有的发现方式，包括 UFM 和节点标签。controller 创建并更新 HyperNode 资源，维护 supernode 层级。其他调度器可以通过 HyperNode API 读取这份信息，为自己的工作负载实现拓扑感知的放置，而不必运行 Volcano 调度器或其控制器。

独立部署与集成部署共享同一套发现与 reconcile 实现，因此未来的新发现方式可以同时服务两种模式。各调度系统可以共享这些能力，并把改进贡献回同一份实现。

本次发布提供了专用的 `vc-hypernode-controller-manager` 二进制、镜像与 Helm Deployment。chart 支持 `controller-manager`、`standalone` 和 `disabled` 三种模式，集成在 controller-manager 中的模式仍为默认值。只安装 HyperNode controller 的方式：

```
helm upgrade --install volcano volcano-sh/volcano \
  --namespace volcano-system --create-namespace --version 1.16.0 \
  --set custom.hypernode_controller_mode=standalone \
  --set custom.controller_enable=false \
  --set custom.scheduler_enable=false \
  --set custom.admission_enable=false
```

发现配置仍然使用 `custom.controller_config_override`。如果想保留其他 Volcano 组件，只需改变 HyperNode 模式。迁移既有部署时，先选择 `disabled` 并等待 controller-manager 滚动完成，再启用 `standalone`，以确保只有一个 reconcile 的所有者。

相关链接：

- PR：[#5137](https://github.com/volcano-sh/volcano/pull/5137)、[#5136](https://github.com/volcano-sh/volcano/pull/5136)
- 设计文档：[Standalone HyperNode Controller](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/design/hypernode-controller-standalone.md)
- 用户指南：[Install the Standalone HyperNode Controller](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/user-guide/how_to_install_standalone_hypernode_controller.md)
- 发现配置：[HyperNode Auto Discovery](https://github.com/volcano-sh/volcano/blob/v1.16.0/docs/user-guide/how_to_use_hypernode_auto_discovery.md)
- 贡献者：@[wangyang0616](https://github.com/wangyang0616)

---

## 其他值得关注的增强

除主要特性之外，Volcano 1.16.0 还带来若干关键增强：面向批量 Pod 分发的负载感知调度、按 Nodegroup 的队列资源上限、更准确的 NUMA 资源核算、DRA 与加速器增强、HyperNode 发现与放置的一致性，Grove 与 KubeRay 采用多级 gang 调度，以及 Kubernetes 兼容性与运维改进。本次发布同样包含稳定性、正确性与安全修复方面的重要更新。完整的改进清单与详细提交历史请参阅[发布说明](https://github.com/volcano-sh/volcano/releases/tag/v1.16.0)。

---

## 升级说明

通过 Helm 或 release manifest 升级到 v1.16.0：

```
helm repo add volcano-sh https://volcano-sh.github.io/helm-charts
helm repo update
helm upgrade volcano volcano-sh/volcano \
  --namespace volcano-system --version 1.16.0
```

- 在使用 NamespaceQueue 或新的 PodGroup、Numatopology 字段之前，先随组件一起更新 CRD 与 RBAC。
- NamespaceQueue 与 UnschedulableJobCache 默认关闭。NamespaceQueue 需要 hierarchical capacity，而该版本的这个缓存不缓存这类拒绝。
- 启用前，请复核 fairshare 的插件顺序与拓扑反亲和的约束生效范围。
- 基于 `HyperNodeGradientResult` 的自定义拓扑插件需要重新构建，并复核 Kubernetes 1.36 集成相关的变更。源码构建需要 Go 1.26。
- 把 HyperNode 的 reconcile 迁移到独立 controller 时，先滚动到 `disabled` 模式，再切到 `standalone`。
- 既有的 Volcano CRD 增加了用于 Helm 卸载的保留注解（retention annotation）。新的 NamespaceQueue CRD 在此版本中不带该注解。重装前请复核保留策略与所有权。

## 致谢

Volcano v1.16 的问世，来自全球 65 位贡献者的集体努力。衷心感谢每一位在特性、修复、测试、文档和评审上做出贡献的人——你们持续的支持不断推动 Volcano 的调度能力与稳定性向前！

## 参考资料

本文介绍 v1.16.0 的主要能力。完整的 API 变更、缺陷修复、依赖更新、维护项以及完整贡献者名单，请参阅发布说明：

- [Release Note](https://github.com/volcano-sh/volcano/releases/tag/v1.16.0)
- [Full Changelog](https://github.com/volcano-sh/volcano/compare/v1.15.0...v1.16.0)

---

## 总结

- **两份「缓存」的差别值得记住**：Unschedulable Job Cache 缓存的是拒绝原因和「该等什么事件」，因此必须每个拒绝插件都给出安全提示才敢跳过，且默认 5 分钟 watchdog 兜底。
- **NamespaceQueue 的边界在哪**：租户能自由管理的是 namespace 内的层级与配额，资源池本身仍由管理员用 `allowedNamespaces` 授权；职责分离靠 `cluster/<name>` 与裸名字两套引用语法。
- **fairshare 只治排序，不治抢占**：它解决「历史消耗」这一维度，与 DRF 的「当下占用」互补，插件顺序上应放在 `drf` 之前；不要指望它把已运行的 Job 挪走。
- **拓扑反亲和的前提**：先有 HyperNode 树和 supernode 层级，规则按 PodGroup 标签匹配、在 `allocate` 阶段生效；通过 backfill 落地的 BestEffort Pod 不受保护。
- **生态层面的变化更值得注意**：HyperNode controller 可以脱离 Volcano 单独运行，意味着拓扑发现与 supernode 管理开始成为可被其他调度器复用的公共能力。
- **升级时最易踩的三个坑**：CRD/RBAC 要先更新；NamespaceQueue 不能与 proportion 同时启用；HyperNode 迁移必须 `disabled` → `standalone` 两步走，避免两个 reconcile 所有者。
