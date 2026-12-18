# Kubernetes v1.37：原地 Pod 扩缩容的调度器抢占（Alpha）

> 原文标题：Kubernetes v1.37: Scheduler Preemption for In-Place Pod Resize (Alpha)
> 原文链接：https://kubernetes.io/blog/2026/09/10/kubernetes-v1-37-scheduler-preemption-for-in-place-pod-resize-alpha/
> 发布日期：2026-09-10
> 原文作者：Natasha Sarkar (Google)

---

## 核心要点

- 核心的 [原地 Pod 扩缩容](https://kubernetes.io/blog/2025/12/19/kubernetes-v1-35-in-place-Pod-resize-ga/)（In-Place Pod Resize）在 v1.35 已经 GA，但节点没有余量时，Kubelet 只能把扩容请求标成 `Deferred` 并无限期等待。
- v1.37 新增 **scheduler preemption for in-place Pod resize**（Alpha，特性门控 `InPlacePodVerticalScalingSchedulerPreemption`）：由 `kube-scheduler` 在受影响的**同一台 Node** 上抢占低优先级 Pod，为高优先级 Pod 的原地扩容腾出空间。
- 抢占严格局限于该 Pod 已绑定的节点；即使把该节点上所有可抢占的低优先级工作负载都驱逐完仍不够，扩容会继续停留在 `Deferred`。
- 调度器把扩容所需资源视为**已消费**，避免调度竞态和重复分配，Kubelet 才能在抢占生效后执行扩容。
- 门控开启时，Kubelet 的 critical Pod admission handler **不再**为原地扩容做本地抢占；抢占决策被完全交给调度器，由它统一考虑全局优先级、PDB 和优雅终止策略。
- Node 新增 `spec.podPreemptionPolicy.disableResizePreemption` 字段，可按 Node 关闭原地扩容抢占（例如希望先自行缩容其他 Pod、或先做节点动态扩缩的 autoscaler）。

## 导读

原地扩缩容解决了「改 CPU / memory 不用重启 Pod」的问题，却留下一个调度缝隙：扩容请求超出节点可分配余量时，Pod 会卡在 `Deferred`，因为 `kube-scheduler` 根本不知道已调度 Pod 上存在这个未满足的请求。v1.37 的 Alpha 特性把这件事接回调度器——用标准的优先级抢占，在同一台节点上驱逐低优先级工作负载、腾出余量。这篇文章解释了 `Deferred` 与 `Infeasible` 的区别、为什么抢占只做单节点、Kubelet 与调度器之间如何重新划分职责，并给出一个可在单节点 `kind` 集群上跑通的最小实验。

---

在 Kubernetes 中，资源分配历来是 Pod 初次调度与放置时做出的静态决定。随着核心的[原地 Pod 扩缩容](https://kubernetes.io/blog/2025/12/19/kubernetes-v1-35-in-place-Pod-resize-ga/)特性在 v1.35 晋升为 General Availability，应用开发者和集群运维人员获得了动态调整运行中容器 CPU 与内存分配的能力，而且不会引入破坏性重启或应用停机。

然而，原地扩缩容也带来了一个独特的资源调度缝隙：如果一个运行中的 Pod 请求的扩容超过了宿主节点的可分配余量，Kubelet 只能把这个请求标记为 `Deferred`。该 Pod 会无限期停在这个状态，等待节点上的资源自然腾出来。

为了补上这个调度缝隙，Kubernetes v1.37 引入*原地 Pod 扩缩容的调度器抢占*（Alpha），位于 `InPlacePodVerticalScalingSchedulerPreemption` 特性门控之后。该特性允许 Kubernetes 调度器通过抢占低优先级工作负载，主动在已被充分使用的节点上释放容量，使关键的高优先级应用那些待处理的原地扩容得以成功。

## 「Deferred」扩容的难题

要理解为什么需要这套抢占机制，先看看 Kubernetes 如何处理运行中 Pod 的扩缩容。当用户或控制器（例如 [Vertical Pod Autoscaler](https://kubernetes.io/docs/concepts/workloads/autoscaling/vertical-pod-autoscale/)）更新一个活跃容器的资源 requests 时，Kubelet 会评估底层节点是否有足够的空闲可分配容量来满足这次上调。

如果节点资源已被充分利用、无法满足新的 limits，Kubelet 会把该容器的 `resizeStatus`（在 Pod 的 `status.containerStatuses[]` 中上报）设为 `Deferred`。与 `Infeasible` 的扩容请求（因为超出物理机边界、namespace limit range 或准入配额而被立即拒绝）不同，`Deferred` 状态表示请求本身合法，只是暂时无法执行，需要等待节点容量变得可用。

在这套抢占机制出现之前，如果节点负载很重，Pod 的原地扩容请求可能被永久阻塞。即便某个关键应用（例如内存数据库或实时 Web 服务器）需要更多内存以避免即将发生的 OOM 崩溃，而节点又没有空闲容量，这次扩容也只能停留在 `Deferred`。

在这种场景下，集群管理员的选择很有限：

1. 手动从节点上驱逐低优先级 Pod，清出资源余量。
2. 依赖 cluster autoscaler 最终拉起一台更大的节点并重新调度该 Pod。然而这是一个高度破坏性的操作，违背了原地扩缩容「不重启」的核心价值主张。
3. 依赖自定义的扩缩容方案，例如一个自身能触发节点动态扩缩操作（resize）的 cluster autoscaler。

由于 `kube-scheduler` 并不知道运行中 Pod 上存在被推迟的扩容，它无法利用标准的基于优先级的抢占去驱逐低优先级工作负载，为高优先级运行中 Pod 的资源增长腾出空间。

## 为什么这很重要

在生产 Kubernetes 环境中，集群管理员会努力把资源利用率和效率做到最好。一种常见策略是把尚未装满的节点上的空闲容量用低优先级工作负载填满，例如批处理作业、后台数据处理或 best-effort 任务。

如果没有针对原地扩缩容的调度器抢占，这就会造成一个重大的运维两难。如果低优先级工作负载吃掉了节点上剩余的全部余量，同一节点上运行的高优先级应用在需要扩容以应对突发流量或内存尖峰时就会被阻塞（`Deferred`）。运维人员只能在两种做法之间选择：要么跑一个利用率很低、留着空闲缓冲容量的集群，要么承担关键工作负载在需要时无法扩容的风险。

有了原地 Pod 扩缩容的调度器抢占，你就可以放心地用低优先级工作负载把集群中的空闲空间填满，而不必担心它们拖累高优先级 Pod 或阻塞后者的扩容请求。如果某个高优先级工作负载的原地扩容超出了可用节点容量，调度器会自动抢占低优先级 Pod 腾出余量。你既能获得很高的集群利用率和成本效率，又能保住关键服务的响应能力和可靠性。

## 架构机制：它是如何工作的

**原地 Pod 扩缩容的调度器抢占**直接集成进核心调度周期，以动态且安全的方式协调资源。

### 集中的调度器跟踪

`kube-scheduler` 会监控集群中带有 `Deferred` 扩容状态条件的运行中 Pod。通常情况下，`spec.nodeName` 已填写的 Pod 会被认为已经成功放置，从而绕过活动调度队列。在该特性门控下，调度器会拦截携带 `Deferred` 条件的 Pod，允许它们留在活动的调度评估中，专门用于触发抢占。调度器会持续跟踪这些 Pod，直到 Kubelet 成功完成扩容的执行。

### 单节点抢占边界

与放置阶段（placement）的抢占不同——后者会评估集群中所有节点以寻找最佳调度落点——原地扩缩容的抢占严格局限于 Pod 当前所在的节点。调度器在同一台宿主上找出符合条件的低优先级「受害者」（victim）Pod，并对其发起优雅驱逐，从而释放本地容量。抢占被严格限制在 `Deferred` Pod 所在的那台节点上；如果一台节点即使驱逐了所有可抢占的低优先级工作负载之后仍无法容纳这次扩容，那么该扩容会继续停留在 `Deferred` 状态。

### 资源预留的安全性

为了防止调度竞态和重复分配，调度器把扩容所请求的资源视为**已消费**。这样，抢占一旦生效，Kubelet 就可以执行扩容。

### 关注点分离与关键准入

当节点处于资源压力之下时，Kubelet 内部有一个称为 **critical Pod admission handler** 的本地机制。在初始 Pod 准入阶段，如果有一个关键系统 Pod 到达一台没有空闲容量的节点，这个本地 handler 可以直接驱逐该节点上的低优先级 Pod，以保证关键工作负载能够被准入。

这个新特性的一个重要架构收益，是 Kubelet 与调度器之间严格的关注点分离。在 `InPlacePodVerticalScalingSchedulerPreemption` 特性门控下，**Kubelet 的 critical Pod admission handler 不再为原地扩缩容执行本地抢占检查或触发本地驱逐**。取而代之的是，Kubelet 把请求推迟，并把抢占决策完全委托给调度器。这保证了由单一、集中的编排者来管理所有与扩容相关的抢占逻辑，并遵循全局优先级、Pod 中断预算（PDB）和优雅终止策略。

> 💡 **译注**：为什么非要把决策权收归调度器，而不是让 Kubelet 在本地顺手驱逐几个 Pod？因为抢占不是「腾出空间」这么简单，它同时是一次**不可逆的中断决策**：被驱逐的 Pod 要在别处重建，副本可能暂时低于期望值，有状态负载还要走优雅终止。如果 Kubelet 和调度器各自独立判断，同一台节点上就可能出现两轮互相不知情的驱逐——一边刚清出的余量，被另一边的扩容抢走。集中到调度器后，优先级比较、PDB 约束和优雅终止策略才有唯一的一份账本；代价是扩容生效多了一次调度器评估的往返，而不是 Kubelet 本地瞬时完成。

### 处理相互竞争的更新与竞态

如果在一次抢占周期进行期间，同一节点上另一个运行中 Pod 提交了一个优先级更高的扩容请求，Kubelet 会优先处理优先级更高的请求。调度器被设计为能观测到这些更新，并在需要更多容量来满足新状态时，动态触发新一轮抢占。

下图展示了抢占与扩容的完整闭环：

![Kubelet 发现节点余量不足 → 置 Deferred → 调度器拦截该 Pod 并做单节点抢占 → 驱逐低优先级 Pod → 资源视为已预留 → Kubelet 执行扩容并上报 ResizeCompleted。](/images/posts/kubernetes/764-kubernetes-v1-37-scheduler-preemption-for-in-place-pod-resize-alpha/01-preemption-loop.svg)

## 节点级的抢占配置

管理员和自动化控制器（例如 cluster autoscaler）可以针对特定节点关闭原地扩缩容的抢占。这是通过 Node Spec 中新增的 `spec.podPreemptionPolicy` 字段配置的：

```
apiVersion: v1
kind: Node
metadata:
  name: batch-workload-node
spec:
  podPreemptionPolicy:
    disableResizePreemption:
      - "cluster-autoscaler.kubernetes.io/disable-preemption"
      - "operator.example.com/policy-override"
```

这个策略的一个典型用例是：某个控制器更希望先缩容其他 Pod，或在可能时动态调整节点容量本身，只在万不得已时才启用调度器抢占。

## 动手试试！

要使用原地 Pod 扩缩容的调度器抢占：

- 集群的控制平面和所有工作节点都必须运行 Kubernetes **v1.37 或更高版本**。
- `InPlacePodVerticalScalingSchedulerPreemption` 特性门控必须在所有控制平面组件（`kube-apiserver`、`kube-scheduler`）以及 `kubelet` 上开启。

### 迷你教程：观察抢占式扩容的实际效果

要在本地看到这个特性的效果，你可以在一个 CPU 余量受限的单节点 `kind` 集群上测试调度器抢占。

#### 1. 创建一个启用调度器扩容抢占的 kind 集群

创建一个名为 `kind-config.yaml` 的 `kind` 集群配置文件，开启 `InPlacePodVerticalScalingSchedulerPreemption` 特性门控：

```
# kind-config.yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
featureGates:
  InPlacePodVerticalScalingSchedulerPreemption: true
```

使用该配置创建集群，并通过 `--image` 参数确保集群运行 Kubernetes **v1.37**（或更高版本）：

```
kind create cluster --config kind-config.yaml --image kindest/node:v1.37.0
```

#### 注意：

务必确保你指定的节点镜像对应 Kubernetes **v1.37** 或更高版本的集群（例如 `kindest/node:v1.37.0`）。更早的 Kubernetes 版本不支持 `InPlacePodVerticalScalingSchedulerPreemption` 特性门控。

集群就绪后，检查节点有多少可分配的 CPU 核：

```
kubectl get nodes -o custom-columns=NAME:.metadata.name,ALLOCATABLE_CPU:.status.allocatable.cpu
```

在标准的本地 `kind` 环境中，输出显示 **8** 个可分配 CPU 核：

```
NAME                 ALLOCATABLE_CPU
kind-control-plane   8
```

#### 2. 创建 PriorityClass 并部署 Pod

创建两个 PriorityClass，然后部署一个低优先级 Pod（请求 `3` CPU）和一个高优先级 Pod（请求 `4` CPU）。两者合计占用 `8` 个可用 CPU 核中的 `7` 个，在节点上留下 `1` CPU 的空闲可分配余量。

```
# preemption-demo.yaml
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: high-priority
value: 1000000
globalDefault: false
description: "High priority workload"
---
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: low-priority
value: 1000
globalDefault: false
description: "Low priority workload"
---
apiVersion: v1
kind: Pod
metadata:
  name: low-priority-pod
spec:
  priorityClassName: low-priority
  containers:
  - name: worker
    image: nginx
    resources:
      requests:
        cpu: "3"
        memory: "500Mi"
      limits:
        cpu: "3"
        memory: "500Mi"
---
apiVersion: v1
kind: Pod
metadata:
  name: high-priority-pod
spec:
  priorityClassName: high-priority
  containers:
  - name: app
    image: nginx
    resources:
      requests:
        cpu: "4"
        memory: "1Gi"
      limits:
        cpu: "4"
        memory: "1Gi"
```

把这个 manifest 保存为 `preemption-demo.yaml` 并应用：

```
kubectl apply -f preemption-demo.yaml
```

等两个 Pod 都运行在该节点上：

```
kubectl get pods
```

输出：

```
NAME                READY   STATUS    RESTARTS   AGE
high-priority-pod   1/1     Running   0          9s
low-priority-pod    1/1     Running   0          9s
```

#### 3. 发起一次原地扩容

对高优先级 Pod 打补丁，把它的 CPU request 从 `4` 提升到 `6`（增量 +2 CPU）。由于节点上只剩 `1` CPU 余量，这次扩容请求超出了剩余可分配容量：

```
kubectl patch pod high-priority-pod --subresource resize --patch \
  '{"spec":{"containers":[{"name":"app", "resources":{"requests":{"cpu":"6"}, "limits":{"cpu":"6"}}}]}}'
```

#### 4. 查看低优先级 Pod 上的抢占事件

开启 `InPlacePodVerticalScalingSchedulerPreemption` 后，调度器会拦截 `high-priority-pod` 上的 `Deferred` 扩容条件，并把 `low-priority-pod` 作为抢占目标。

要确认调度器确实抢占了低优先级 Pod，检查它的事件：

```
kubectl get events --field-selector involvedObject.name=low-priority-pod
```

在事件流中（或通过 `kubectl describe pod low-priority-pod`），你会看到调度器发出的 `Preempted` 事件：

```
LAST SEEN   TYPE     REASON      OBJECT                 MESSAGE
5s          Normal   Preempted   pod/low-priority-pod   Preempted by pod 97dba925-6b5f-4e2f-99f9-d51c30016586 on node kind-control-plane
5s          Normal   Killing     pod/low-priority-pod   Stopping container worker
```

#### 5. 追踪高优先级 Pod 上的扩容事件生命周期

接着查看 `high-priority-pod` 的事件历史，观察扩容如何从被推迟走到成功完成：

```
kubectl get events --field-selector involvedObject.name=high-priority-pod
```

你会看到 Kubelet 与调度器协同产生的一串事件：

```
LAST SEEN   TYPE      REASON            OBJECT                  MESSAGE
33s         Warning   ResizeDeferred    pod/high-priority-pod   Pod resize OutOfcpu: {"containers":[{"name":"app","resources":{"limits":{"cpu":"6","memory":"1Gi"},"requests":{"cpu":"6","memory":"1Gi"}}}],"generation":2,"error":"Node didn't have enough resource: cpu, requested: 6000, used: 3950, capacity: 8000"}
32s         Normal    ResizeStarted     pod/high-priority-pod   Pod resize started: {"containers":[{"name":"app","resources":{"limits":{"cpu":"6","memory":"1Gi"},"requests":{"cpu":"6","memory":"1Gi"}}}],"generation":2}
32s         Normal    ResizeCompleted   pod/high-priority-pod   Pod resize completed: {"containers":[{"name":"app","resources":{"limits":{"cpu":"6","memory":"1Gi"},"requests":{"cpu":"6","memory":"1Gi"}}}],"generation":2}
```

1. **`ResizeDeferred`**：由于节点上 CPU 余量不足（`OutOfcpu`），Kubelet 最初把这次扩容请求标记为推迟（`Warning`）。
2. **`ResizeStarted`**：一旦调度器抢占了 `low-priority-pod`、容量被释放，Kubelet 就接受新的分配并开始执行扩容。
3. **`ResizeCompleted`**：Kubelet 通过容器运行时成功更新了容器的 cgroup limits，且没有重启 Pod。

最后，确认容器上已分配的 CPU 反映了新的 request（在 JSONPath 查询后追加 `{"\n"}` 可以保证终端输出带一个换行）：

```
kubectl get pod high-priority-pod -o jsonpath='{.status.containerStatuses[0].allocatedResources.cpu}{"\n"}'
```

输出：

```
6
```

这确认了原地扩容已经成功。

## 参与进来

这个特性是资源调度向前迈出的一大步，把企业级的密度控制和工作负载优先级带到了动态资源扩缩容中。我们邀请集群运维人员、平台架构师和开发者在其测试环境中开启 `InPlacePodVerticalScalingSchedulerPreemption` 特性门控并分享反馈。

如果你想分享关于该特性的使用经验，请通过 [SIG Scheduling](https://www.kubernetes.dev/community/community-groups/sigs/scheduling) 或 [SIG Node](https://www.kubernetes.dev/community/community-groups/sigs/node) 渠道与社区联系！

---

## 总结

- **补的是调度器的盲区**：v1.35 的原地扩缩容只解决了「Kubelet 能不能改 cgroup」，v1.37 才让它接入 `kube-scheduler` 的优先级模型。没有这一步，`Deferred` 只能靠人工或 autoscaler 兜底。
- **`Deferred` ≠ 失败**：`Infeasible` 是「永远不可能满足」（超出机器边界、limit range、配额），`Deferred` 是「暂时没容量」。这个区分是抢占能够介入的前提，也是排查扩容问题时最该先看的状态位。
- **抢占只在本节点发生**：不会为了这次扩容把 Pod 迁到别的节点。若该节点上所有可抢占的受害者都清空后仍不够，扩容继续 `Deferred`——这时候才应该考虑 autoscaler 换更大的节点。
- **决策权收归调度器**：门控开启后，Kubelet 的 critical Pod admission handler 不再为原地扩容做本地驱逐，避免两套抢占逻辑给出冲突结论。代价是所有扩容抢占都要等调度器一轮评估，不是瞬时生效。
- **Alpha 的运维前提**：控制面与 kubelet 必须同时开到 v1.37+ 并同时开启门控；只开一半会导致扩容继续卡在 `Deferred` 而看不出原因。
- **需要保留本地策略的节点要显式豁免**：用 Node 的 `spec.podPreemptionPolicy.disableResizePreemption` 列出豁免来源，让「谁关掉了抢占」在审计时可查。
