# 认识 Node Readiness Controller

> 原文标题：Introducing Node Readiness Controller
> 原文链接：https://kubernetes.io/blog/2026/02/03/introducing-node-readiness-controller/
> 发布日期：2026-02-03
> 原文作者：Ajay Sundar Karuppasamy（Google）

---

## 核心要点

- Kubernetes 原生只有一个二值 `Ready` condition，而现代节点还要等 CNI agent、存储驱动、GPU 固件等依赖就绪才能承载 Pod；Node Readiness Controller 用声明式规则把这些依赖变成调度门禁。
- 核心 API 是 `NodeReadinessRule`（NRR），通过 `conditions` + `taint` + `enforcementMode` + `nodeSelector` 四个字段描述「什么条件下摘掉哪条污点」。
- 两种执行模式：持续执行（continuous enforcement）在整个生命周期保证就绪，仅引导阶段执行（bootstrap-only，示例中即 `enforcementMode: "bootstrap-only"`）只做一次性初始化，条件达成后不再监控该规则。
- 控制器本身不做健康检查，只消费 Node Conditions，因此可以复用 Node Problem Detector，或使用项目自带的 Readiness Condition Reporter 轮询本地 HTTP 端点。
- 提供 `dry run` 模式：只记录将要执行的污点操作并更新规则 status，适合先在全集群验证影响面再真正启用。
- 首批版本 v0.1.1 已发布，维护者 track 将在 KubeCon + CloudNativeCon Europe 2026 上分享。

## 导读

标准 Kubernetes 模型里，节点能不能跑负载只看一个布尔量：`Ready` condition。这在同构集群里够用，但在 GPU 节点、需要多次重启才能完成初始化的节点、或者依赖一堆 DaemonSet 才能工作的节点上就不够了——kubelet 早就把 `Ready` 置为 True，CNI agent 却还没配好网络，调度器已经把 Pod 塞了进来。Node Readiness Controller 的思路很克制：不新增节点状态机，而是让你定义「哪些自定义 condition 必须满足，才允许摘掉某条 `NoSchedule` 污点」。这篇文章讲清 NRR API 的四个字段、两种执行模式、和 Node Problem Detector 的分工，以及为什么必须先跑一遍 dry run。

---

在标准的 Kubernetes 模型里，一个节点是否适合承载工作负载，取决于一个二值的 `Ready` condition。然而在现代 Kubernetes 环境中，节点需要满足复杂的基础设施依赖——例如网络 agent、存储驱动、GPU 固件或自定义健康检查——才能完全投入运行、可靠地承载 Pod。

今天，我代表 Kubernetes 项目宣布 [Node Readiness Controller](https://node-readiness-controller.sigs.k8s.io/)。这个项目引入了一套声明式的节点污点管理系统，把就绪守卫从标准 condition 扩展到节点引导（bootstrapping）阶段。通过基于自定义健康信号动态管理污点，控制器确保工作负载只会被调度到满足全部基础设施特定要求的节点上。

## 为什么需要 Node Readiness Controller？

对引导流程复杂的集群来说，Kubernetes 核心的节点 `Ready` 状态往往不够用。运维人员经常难以确保在节点进入调度池之前，某些特定的 DaemonSet 或本地服务已经处于健康状态。

Node Readiness Controller 填补了这个空白：它允许运维人员为特定的节点分组定义定制的调度门禁。这样一来，你可以在异构集群中执行不同的就绪要求——例如让配备 GPU 的节点只在专用驱动验证通过后才接受 Pod，而通用节点走标准路径。

它提供三个主要优势：

- **自定义就绪定义**：定义*就绪*在你的平台上具体意味着什么。
- **自动化污点管理**：控制器根据 condition 状态自动添加或移除节点污点，阻止 Pod 落到尚未就绪的基础设施上。
- **声明式节点引导**：可靠地管理多步骤的节点初始化，并对引导过程有清晰的观测能力。

## 核心概念与特性

控制器围绕 `NodeReadinessRule`（NRR）API 构建，你可以用它为节点定义声明式的*门禁*。

> 💡 **译注**：为什么用「污点」而不是「自定义 condition」来做门禁？因为在 Kubernetes 里，condition 是**信息**，污点才是**决策**：调度器的 `TaintToleration` 插件天生就会拒绝不容忍该污点的 Pod，而一个自定义 condition 没有任何内置消费者。用污点实现门禁，好处是调度器、Cluster Autoscaler、Descheduler 这些组件立刻就能正确响应，不需要认识这个 CRD；代价是节点对业务 Pod「不可见」期间，任何不容忍该污点的系统组件（比如某些 DaemonSet）也会被挡住，所以规则里通常要配合 toleration 或 `nodeSelector` 谨慎圈定范围。

### 灵活的执行模式

控制器支持两种不同的运行模式：

Continuous enforcement（持续执行）
:   在节点的整个生命周期内主动维持就绪保证。如果某个关键依赖（例如设备驱动）之后失效，节点会立刻被打上污点，阻止新的调度。

Bootstrap-only enforcement（仅引导阶段执行）
:   专门用于一次性初始化步骤，例如预拉取大镜像或硬件初始化配置。条件满足后，控制器把引导标记为完成，并停止对该节点监控这条规则。

### Condition 上报

控制器响应 Node Conditions，而不是自己执行健康检查。这种解耦设计使它能够无缝集成生态中已有的工具以及自研方案：

- **[Node Problem Detector](https://github.com/kubernetes/node-problem-detector)（NPD）**：复用现有的 NPD 配置与自定义脚本上报节点健康状态。
- **Readiness Condition Reporter**：项目提供的轻量 agent，可以部署到节点上定期检查本地 HTTP 端点，并相应更新 node conditions。

### 用 dry run 保证操作安全

在整个集群上部署新的就绪规则本身带有风险。为了缓解这一点，*dry run* 模式允许运维人员先模拟规则对集群的影响。在该模式下，控制器只记录打算执行的操作并更新规则的 status 以列出受影响的节点，而不真正施加污点，从而在正式执行前完成安全验证。

## 示例：CNI 引导

下面这条 NodeReadinessRule 让节点在 CNI agent 可用之前保持不可调度。控制器监控自定义 condition `cniplugin.example.net/NetworkReady`，只有在它的状态为 True 时才移除污点 `readiness.k8s.io/acme.com/network-unavailable`。

```yaml
apiVersion: readiness.node.x-k8s.io/v1alpha1
kind: NodeReadinessRule
metadata:
  name: network-readiness-rule
spec:
  conditions:
    - type: "cniplugin.example.net/NetworkReady"
      requiredStatus: "True"
  taint:
    key: "readiness.k8s.io/acme.com/network-unavailable"
    effect: "NoSchedule"
    value: "pending"
  enforcementMode: "bootstrap-only"
  nodeSelector:
    matchLabels:
      node-role.kubernetes.io/worker: ""
```

整个流程可以这样理解：

{{< figure src="/images/posts/kubernetes/708-introducing-node-readiness-controller/01-control-loop.svg" caption="Node Readiness Controller 的控制回路：规则（NRR）声明「哪个 condition 为 True 才摘污点」，控制器只读 Node 的 conditions 与 NRR，写的是节点污点。健康检查本身由 NPD 或 Readiness Condition Reporter 完成，控制器不接触业务端点。" >}}

**演示**：原文此处嵌入了一段演示（Demo），在网页版原文章中可直接观看。

## 参与进来

Node Readiness Controller 才刚刚起步，[最初的版本](https://github.com/kubernetes-sigs/node-readiness-controller/releases/tag/v0.1.1)已经发布，我们正在寻求社区反馈来完善路线图。在 KubeCon NA 2025 上富有成效的 Unconference 讨论之后，我们期待继续在线下交流。

欢迎参加 KubeCon + CloudNativeCon Europe 2026 上我们的维护者 track 议题：*[Addressing Non-Deterministic Scheduling: Introducing the Node Readiness Controller](https://sched.co/2EF6E)*。

在此期间，你可以在这里贡献代码或跟进进展：

- GitHub：<https://sigs.k8s.io/node-readiness-controller>
- Slack：加入 [#sig-node-readiness-controller](https://kubernetes.slack.com/messages/sig-node-readiness-controller) 的讨论
- 文档：[Getting Started](https://node-readiness-controller.sigs.k8s.io/)

---

## 总结

- **它补的是「Ready 之后、可用之前」的空档**：原生 `Ready` 只反映 kubelet 视角，NRR 让你把 CNI、存储、GPU 驱动这类节点级依赖也纳入调度决策。
- **机制是「污点 + 自定义 condition」而非新的节点状态**：节点一开始就被打上 `NoSchedule` 污点，规则声明哪组 condition 为 True 才摘；调度器完全不需要改造。
- **两种模式对应两类依赖**：`bootstrap-only` 适合一次性初始化（预拉镜像、固件烧写），`continuous` 适合需要全程守护的依赖（设备驱动、网络 agent）。选错模式会让后续故障不再触发隔离。
- **健康检查不在控制器里**：它只消费 Node Conditions，所以 NPD 的自定义脚本、项目自带的 Readiness Condition Reporter 都能接入——这也意味着 condition 的可信度取决于上报方。
- **上线前请先 `dry run`**：规则一旦生效会直接阻断调度，先在代表性子集上确认受影响的节点清单，再切到真实执行。

一句话：Node Readiness Controller 没有扩展节点状态机，只是把「节点就绪」这件事从 kubelet 的单点判断，变成了可以按节点组声明的、可观测的门禁。
