# Pod 是 AI agent 合适的部署单元吗？

> 原文标题：Is a Pod the right deployment unit for an AI agent?
> 原文链接：https://www.cncf.io/blog/2026/07/14/is-a-pod-the-right-deployment-unit-for-an-ai-agent/
> 发布日期：2026-07-14
> 原文作者：Lin Sun（Solo.io，CNCF Ambassador）

---

## 核心要点

- kagent 最初的架构是**一个运行时托管多个 agent**，没有为每个 agent 建独立的 Pod / Service / ServiceAccount；这在 demo 阶段够用，agent 数量一多就暴露隔离、身份、策略、可观测性、多租户五类问题。
- 第一版答案是「一个 agent 一个 Pod」，一次性解决了进程隔离、独立身份、策略复用、指标归属和调度；但 agent 的形态与传统微服务不同——按任务唤醒、跑几秒到几分钟、然后完全空闲，为每个潜在 agent 常驻一个 Pod 很快变成浪费。
- agent-substrate 在 Kubernetes 之上再加一层控制面：Kubernetes 继续管 Pod、网络、存储与算力，agent-substrate 管 AI actor 的生命周期与放置。
- 抽象一一对应：**WorkerPool ≈ NodePool、Worker ≈ Node、ActorTemplate ≈ PodTemplate**。Kubernetes 只看得见 WorkerPool 和 ActorTemplate 两种 CR，而 agent-substrate 才看得见 Worker 和 Actor。
- 关键转变是 **Worker 是长期运行的 Pod，Actor 是随任务出现、执行完即消失的逻辑执行单元**；每个 Worker 映射到一个唯一 Pod，因此集群能以固定数量的 Pod 承载远多于 Pod 数量的逻辑 agent。
- 这引出四个更深的问题：身份是否该绑 Pod（还是 ActorTemplate + 命名空间 + 租户 + 版本）、策略是否该在 ActorTemplate 层表达、Actor 归谁所有与配额计费、以及可观测性必须跟随逻辑 agent 而非底层 Pod。

## 导读

把 AI agent 当成微服务部署，是当前几乎所有 agent 平台的第一反应——毕竟 Kubernetes 的整套工具链（身份、网络策略、RBAC、可观测性）都是围绕 Pod 建的。这篇文章来自 kagent 的作者，记录了他们先这么做、再怀疑这个前提的过程：agent 是按任务唤醒的短命执行体，可能只跑几秒、可能同时派生多个 subagent、可能在等人工审批时挂起，为它们各留一个常驻 Pod 很快就不划算。文中给出的方向是 agent-substrate，在 Kubernetes 之上加一层 Actor / Worker 的控制面，让 Pod 退回「执行工人」的角色。它没有给出定论，而是把「Pod 是执行单元，但可能不再是部署、身份与生命周期单元」这个区分讲清楚了。

---

我们最初构建 kagent 时，并没有把每个 agent 都跑在独立的 Kubernetes Pod、Service 和 ServiceAccount 里。相反，agent 只是直接在 kagent 运行时内执行。那是最简单的架构：一个运行时托管多个 agent。

它在 demo 和概念验证阶段运行得很好。

然而，随着 agent 数量增长，一些根本性问题开始浮现。

- 我们如何把一个 agent 与另一个隔离开？
- 每个 agent 如何获得自己的身份？
- 我们如何强制实施访问策略与网络策略？
- 我们如何理解单个 agent 在做什么？
- 谁拥有一个 agent，我们又如何支持多租户？

这些不是 Kubernetes 的问题。它们是 agent 平台的问题。

## 以 Pod 作为部署单元

我们的第一个答案很直接：让每个 agent 都跑在自己的 Pod、Service 和 ServiceAccount 里。

这个决定立刻解决了我们的许多问题。

Pod 提供进程与容器隔离。ServiceAccount 给每个 agent 自己的 Kubernetes 身份，让我们能自然地与认证鉴权机制集成。现有的网络策略、准入策略和安全控制无需修改就能继续工作。可观测性系统可以把日志、指标和 trace 归属到单个 agent。调度与资源管理也随之变成 Kubernetes 原生的。

随着架构演进，我们引入了更强的隔离机制，例如 kagent 中的 agent-sandbox，让 agent 能在严格的安全边界内执行。

有一段时间，这看起来就是正确的抽象。

## 但 agent 真的应该被表示为 Pod 吗？

我们越多地思考 agent，就越意识到它们与传统微服务相当不同。

大多数服务被期望持续可用。

Agent 不是。

一个 agent 可能只在被分配任务时醒来，执行几秒或几分钟，然后完全空闲。为每一个潜在 agent 常驻一个专用 Pod，很快会变成浪费。

Agent 的执行模式也不像长期运行的服务：

- 一个 agent 可能动态创建多个 subagent，并行执行某些子任务。
- 一个 agent 可能冒充某个用户，或代表人类执行。
- 一个 agent 可能在等待人工审批时暂停，然后继续。
- 一个 agent 的存活时间可能以秒或分钟计，而不是天。

这些特性自然引出一个问题：

**Kubernetes Pod 是短命、突发型 AI agent 的合适生命周期抽象吗？**

Pod 是优秀的执行环境。但这并不意味着它们也应该是 AI agent 的合适抽象。

## agent-substrate 登场

与其把每个 agent 都当作一等 Kubernetes 工作负载，agent-substrate 在 Kubernetes 之上引入了一个额外的控制面。Kubernetes 继续管理 Pod、Service、网络、存储与算力资源，而 agent-substrate 管理 AI actor 的生命周期与在 execution worker 上的放置。

agent-substrate 引入了一组与我们熟悉的 Kubernetes 概念相似的抽象。WorkerPool 类似于 NodePool，Worker 类似于 Node，ActorTemplate 对应 Pod 的声明式规格。

来看这个抽象在实践中是什么样。WorkerPool 定义了一组可以承载 Actor 的 execution worker。以下是 kagent 中默认 WorkerPool 的示例：

```
apiVersion: ate.dev/v1alpha1
kind: WorkerPool
metadata:
  labels:
    app.kubernetes.io/instance: kagent
    app.kubernetes.io/name: kagent
  name: kagent-default
  namespace: kagent
spec:
  ateomImage: ghcr.io/kagent-dev/substrate/ateom-gvisor:v0.0.6
  replicas: 3
```

ActorTemplate 定义 Actor 应当如何执行，很像 PodTemplate 定义 Pod 应当如何创建。下面是一个 kagent 中简单的 ActorTemplate 示例。注意它包含 `runsc` 配置，那是 gVisor 的执行入口。我省略了几个 kagent 特有的字段，包括 agent 名称和额外的配置细节。

```
apiVersion: ate.dev/v1alpha1
kind: ActorTemplate
metadata:
  labels:
    app.kubernetes.io/managed-by: kagent
    kagent.dev/sandbox-agent: hello-substrate
  name: hello-substrate
  namespace: kagent
spec:
  containers:
  - command:
    - /app
    ...
    env:
    ...
    image: cr.kagent.dev/kagent-dev/kagent/golang-adk@sha256:e01479b52280b0eae9e2808cc68392ba98fd737782496ff256847257e6bb8ed1
    name: kagent
  pauseImage: gcr.io/gke-release/pause@sha256:bcbd57ba5653580ec647b16d8163cdd1112df3609129b01f912a8032e48265da
  runsc:
    amd64:
      sha256Hash: efd12935f6654c91a1389710eb8dfa4d12b6b9be00db87526dc2eb584ad00119
      url: gs://gvisor/releases/nightly/2026-06-02/x86_64/runsc
    arm64:
      ...
  snapshotsConfig:
    location: gs://ate-snapshots/kagent/hello-substrate
  workerPoolRef:
    name: kagent-default
    namespace: kagent
```

Worker 或 Actor 在 Kubernetes 中并不表示为自定义资源。Kubernetes 只看得见 WorkerPool 和 ActorTemplate。而 agent-substrate 才看得见 Worker 和 Actor。这种分离让集群可以管理固定数量的执行 Pod，而 agent-substrate 管理多得多的逻辑 agent。你可以直接用 substrate CLI 或 API 查看它们。每个 Worker 映射到一个唯一的 Pod。

```
$ kubectl-ate get workers
NAMESPACE   POOL             POD                                         STATUS   ASSIGNED ACTOR
kagent      kagent-default   kagent-default-deployment-ddfcfbdd7-54pb7   FREE     <none>
kagent      kagent-default   kagent-default-deployment-ddfcfbdd7-jmjl5   FREE     <none>
kagent      kagent-default   kagent-default-deployment-ddfcfbdd7-z2mmh   FREE     <none>

$ kubectl-ate get actors
NAMESPACE   TEMPLATE                  ID                                                                STATUS             ATEOM POD   ATEOM IP   VERSION
kagent      hello-substrate           a786a0c4-c2c8-44e5-9ea5-67b64f41deb1                              STATUS_SUSPENDED   <none>                 5
kagent      hello-substrate           asr-kagent-hello-substrate-019efbb5-cc48-7601-8fc6-985e6239aa05   STATUS_SUSPENDED   <none>                 5
kagent      hello-substrate-linsun    0c82223d-cc14-40c8-a25c-5ee00fe153ae                              STATUS_SUSPENDED   <none>                 5
kagent      hello-substrate-linsun3   asr-ce96fc0ee592bf1e12336461                                      STATUS_SUSPENDED   <none>                 5
```

下图把这两层的关系画出来，注意 Kubernetes 只参与下半部分：

{{< figure src="/images/posts/cncf/1535-is-a-pod-the-right-deployment-unit-for-an-ai-agent/01-substrate-layers.svg"
    caption="agent-substrate 的分层：Kubernetes 只看得见 WorkerPool 与 ActorTemplate 两类 CR，并由其管理真实存在的 Pod（Worker）；Actor 是 substrate 自己维护的逻辑执行单元，任务到达时才被调度到某个空闲 Worker 上。" >}}

重要的区别在于：**Actor**——它代表（「扮演」）一个 AI agent——本身不再是 Kubernetes Pod。

相反，Actor 是一个逻辑实体，它可以在工作到来时被调度到 agent-substrate 的某个 Worker 上，并在执行完成后被移除。Worker 保持为 Kubernetes 管理的长期运行 Pod，而 Actor 是共享这些 worker 的轻量执行单元。

这个抽象让我们能继续借助 Kubernetes 完成 Pod 与服务的调度、网络、安全和资源管理，同时支持远多于集群以独立 Pod 形式所能承载的 AI agent 数量。

换句话说，Pod 变成了执行工人，而不是 agent 的部署模型。

## 挑战的不只是部署模型

乍看之下，agent-substrate 可能像是一个更高效的调度层。

实际上，它挑战的是一个更深层的假设：Pod 到底应不应该成为 AI agent 的首要表示形式？

### Agent 身份

一个 agent 的身份真的应该绑在某个 Pod 或它的 Service 上吗？

还是说身份应该归属于 **ActorTemplate**、命名空间、租户和版本，而与此刻恰好执行该 Actor 的某个 Worker 无关？Christian Posta 在他的[博客](https://www.linkedin.com/pulse/what-agent-identity-human-workload-new-layer-christian-posta-qdamc/)中更深入地探讨了这个话题。

### 安全与策略

今天，Kubernetes 策略挂在 Pod、Service 或 ServiceAccount 上。

访问控制、网络策略和运行时权限，是否应该改为在 ActorTemplate 层表达，并针对单个 Actor 选择性地覆盖？我们能否用 [agentgateway](http://agentgateway.dev) 来中介流量并强制策略？

### 归属与多租户

谁拥有一个 Actor？

谁拥有一个 ActorTemplate？

当 AI agent 的执行不再与 Pod 一对一绑定时，配额、计费与生命周期如何跨团队和租户管理？

### 可观测性

当一个 Actor 在其生命周期中在不同 Worker 上执行时，可观测性必须跟随逻辑 agent，而不是底层 Pod。

日志、trace、审计记录和执行历史，都应当与该 Actor 关联，无论它被调度到了哪里。

> 💡 **译注**：为什么「可观测性跟随逻辑 agent」这件事在工程上比听起来更麻烦？因为现有的遥测关联依赖一组稳定的资源属性——`k8s.pod.name`、`service.instance.id` 这些标签是 trace 与日志 join 的锚点。当 Actor 可以在不同 Worker 之间漂移时，Pod 名不再是稳定锚点：同一个 agent 的两次执行会落在两个不同的 Pod 上，用 Pod 维度聚合就会把它拆成两个实体。这需要在遥测层引入 Actor ID 作为第一类维度，而这又会反过来影响指标基数——正好是 AI agent 数量可能达到百万级时最敏感的成本项。

## 展望

Kubernetes 仍然是运行微服务和推理工作负载的卓越平台。

但 AI agent 引入了比传统云原生服务更多独特的特性。它们是短暂的、突发的、能按需派生 subagent，并且常常代表用户行动。Pod 可能仍然是 AI agent 合适的执行单元，但它可能不再是合适的部署、身份或生命周期单元。

这正是 agent-substrate 在探索的问题。可以通过 [kagent](https://kagent.dev/docs/kagent/examples/agent-substrate) 了解 agent-substrate 项目，加入 agent-substrate 的[社区](https://github.com/agent-substrate/substrate#community)，也欢迎[在 LinkedIn 上与我联系](https://www.linkedin.com/in/lin-sun-a9b7a81/)。

---

## 总结

- **问题不是「Pod 好不好用」，而是「Pod 是否该承担四件事」**：执行、部署、身份、生命周期。文章的结论是第一个可以留，后三个可能都要换抽象——这个拆法比笼统地说「agent 不该用 Pod」有用得多。
- **一个 agent 一个 Pod 的隐性成本来自使用模式，而不是资源单价**：agent 按任务唤醒、跑完即空闲，常驻 Pod 的浪费是结构性的。用 Node/Pod 的类比看，ActorTemplate 之于 Actor 更像函数之于调用，而不是进程之于服务。
- **保留 Kubernetes 但改变它管理的东西**：Kubernetes 只看到 WorkerPool 和 ActorTemplate，Actor 与 Worker 由 substrate 自己维护；集群里的 Pod 数量因此是固定且可控的，这与「为每个 agent 建 Pod」在架构上是两回事。
- **身份、策略、配额三个问题会一起冒出来**：把身份从 Pod 解绑到 ActorTemplate + 租户 + 版本之后，RBAC 的对象变了、网络策略的附着点变了、计费与配额的计量单位也变了，这些不能等架构改完再想。
- **可观测性是最容易被低估的迁移成本**：现有遥测体系以 Pod 名为锚点，Actor 漂移会让同一 agent 被拆成多个实体；要跟随逻辑 agent，就得把 Actor ID 提升为第一类维度，同时面对指标基数的新压力。
- 一句话：Pod 依然是最好的执行单元，但别让它顺手成为 agent 的身份和生命周期边界。
