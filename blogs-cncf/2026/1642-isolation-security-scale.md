# 隔离。安全。规模。

> 原文标题：Isolation. Security. Scale.
> 原文链接：https://www.cncf.io/blog/2026/10/26/isolation-security-scale/
> 发布日期：2026-10-26
> 原文作者：Michael Levan，CNCF Ambassador

---

## 核心要点

- 缺少隔离、安全、规模这三件事，agent 就无法在受控环境中落地：没有策略执行来保证它做该做的事，也没有任何办法保证需要时它一定可用。
- 组合方案是 **kagent** 作运行时（支持声明式 agent 与 langgraph / ADK 等 BYO 框架）+ **Agent Substrate** 作底层沙箱，三者由同一个平台补齐。
- 容器级沙箱其实是「平的」：只要镜像跑起来，出入口全开、没有策略执行；真正的 agent 沙箱要求不可信代码不能逃逸、爆炸半径最小、凭证与工具调用都在边界内。
- Agent Substrate 里 **Agent 跑在 Worker（Pod）中**，由 **Actor** 承载，Actor 由 `ateapi`（控制面）管理；隔离分两层——**gVisor** 做软件级（用户态 Sentry 拦截系统调用），**microVM** 做硬件级（guest OS 直接跑在物理核上）。
- kagent v1.0 用 Helm 安装后默认创建一个 `WorkerPool`、两个 Worker（Pod），通过 `substrateWorkerPool.create=true` 开启。
- Actor 只在有活跃会话时运行：Substrate 面板上的数字只在新会话开始时增长，复用已有会话不会新增 Actor——这是控制资源开销的关键机制，也是观察时最容易误读的地方。

## 导读

这篇短文回答一个具体问题：agent 要在生产里跑，隔离到底该由谁来做。作者先拆掉「我起了个容器所以我是沙箱」这种幻觉，再指出容器隔离止步于内核、真正的边界要么来自用户态内核（gVisor），要么来自硬件虚拟化（microVM）。然后他用 kagent + Agent Substrate 走了一遍端到端的创建流程：声明式 YAML、UI 点击、以及会话与 Actor 的关系。读完后你应该能判断两件事：你的 agent 平台缺的是哪一层隔离，以及为什么「Agent 数量」这个指标不该按请求数去理解。

---

缺少这三件事，agent 就无法在受控环境中正确落地：不会有策略执行来确保它们只做该做的事，也完全没有办法保证 agent 在需要时可用。

**kagent** 作为声明式 agent 与 BYO（覆盖 langgraph/ADK 这类框架）agent 的运行时，配合 **Agent Substrate** 作为底层沙箱环境，可以保证你在运行 agentic 工作负载时把这三项生产级需求全部实现。

本文会讲清 agent 沙箱的关键概念、Substrate 是怎么被使用的，以及如何与 kagent 一起落地。

## 前置条件

如果你想跟着本文动手实践，需要：

1. 一个 Kubernetes 集群（Kind 或 Minikube 这类本地集群就可以）。

如果你还没有 k8s 集群，也可以先从理论视角跟进这些内容，等手上有了集群再动手。

## 整体看 agent 沙箱

你起一个 Docker（或者你偏好的任何容器引擎）、创建容器、在里面跑一个工作负载，严格来说这个工作负载是「被沙箱化的」。然而这个级别的沙箱化几乎等于不存在：出入口完全敞开，工作负载想给谁发包就给谁发包，而且没有任何策略执行。当然有办法收紧（网络策略、分段、路由规则等等），但这改变不了一个事实：**沙箱化整体上是「平的」**。

以安全且有效的方式沙箱化一个 agent，意味着：

- 不可信的 agent 代码无法逃逸到宿主环境，也无法破坏底层基础设施。
- 一个 harness 的爆炸半径被压到最小。
- 持有模型输出、可能的凭证以及工具调用的 agent 处于一个隔离边界之内。
- agent 会被做快照，这样它知道该从哪里接着干（状态存在哪里）。
- 多租户环境下的 agent 多路复用（把流量路由到多个 agent）是隔离的、有边界的。

要保证上述能力真正落地，你需要同时具备**硬件级与软件级的 agent 隔离能力**，以及在 agent 流量抵达目的地时于 AI Gateway 上执行的策略。

## Agent Substrate 嵌在哪一层

容器隔离（以及在这个意义上说的软件级隔离）止步于你的内核。所有东西都跑在那个内核里（用户空间），对某些场景足够，但隔离究竟是怎么实现的才重要。客户端如何路由到 agent、中间是什么在促成这次路由，才是隔离的关键所在。

这正是 Agent Substrate 出场的地方。

在 Agent Substrate 中，所有 agent 都跑在 **Worker** 里，而 Worker 就是 Pod。agent 由 **Actor** 承载，Actor 由 `ateapi`（Agent Substrate 的控制面）管理。隔离体现在软件级与硬件级两处：gVisor 用于软件级隔离，microVM 用于硬件级隔离。

在软件级隔离下，被隔离的工作负载跑在用户空间内，使用一个专门的应用内核 **Sentry** 来拦截并处理系统调用。microVM 的 guest OS/VM 则利用硬件级虚拟化扩展，直接跑在物理 CPU 核上。运行在用户空间/命名空间中（即软件级隔离），是像 gVisor 这类系统的一种设计选择。

{{< figure src="/images/posts/cncf/1642-isolation-security-scale/01-sandbox-stack.svg"
    caption="Agent Substrate 的层级关系：kagent 提供运行时与声明式入口，ateapi 控制面管理 Actor，Actor 承载在 Worker（Pod）之内；隔离边界由 gVisor 的用户态 Sentry 或 microVM 的硬件虚拟化提供。" >}}

> 💡 **译注**：为什么「止步于内核」是关键分界线？普通容器共享宿主内核，一个内核漏洞就是一次逃逸，因此容器只能算「资源隔离」而非「安全边界」。gVisor 的做法是把系统调用截下来由用户态 Sentry 自己实现，内核攻击面从宿主内核缩到了 Sentry；microVM 则干脆给每个工作负载一个真内核，用硬件虚拟化兜底。前者启动快、开销小，后者边界更硬、代价更高——这也解释了为什么 Substrate 把两者都留着，而不是二选一。

## 在 kagent 中使用 Substrate

前面几节讲了架构、设计，以及为什么沙箱化 agent 很重要。接下来的部分会讲怎么用 kagent 与 Agent Substrate 动手做一遍。

你会看到交互点在哪里：kagent 是运行时，Agent Substrate 是位于其下的平台，负责实现并促成沙箱化。没有 kagent 的话，与 Agent Substrate 交互的唯一真实入口就是编程式调用，比如用 `curl` 去和 Actor 打交道。kagent 让你可以用行业里熟悉的方式（一个 UI，以及声明式的方式）与跑在 Substrate 的 Actor 中的 agent 交互。

### 安装与配置

安装 kagent v1.0 与 Agent Substrate 有几个步骤，包括：

1. 配置 `kubectl-ate`（用于通过 CLI 与 Agent Substrate 交互）。
2. 安装 Agent Substrate 自身。
3. 安装 kagent。

要看逐步的详细操作说明，可以参考[这份指南](https://kagent.dev/docs/kagent/1.x/setup/installation/)。

跑起来之后你会看到：用 Helm 安装 kagent 时，默认会创建一个 `WorkerPool` 和两个 Worker（Pod）。这个 `WorkerPool` 是由 Helm Chart 上的 `substrateWorkerPool.create=true` 设置创建的。

### 以编程方式创建 agent

装好 kagent + Agent Substrate 之后，你就可以创建一个 agent（Actor）和一个 Agent Template。`AgentTemplate` 有点像「黄金镜像」（虽然「镜像」这个词显得太重了），它包含 agent 的配置，可以在你部署的多个 agent 之间复用。`Harness` 就是 Actor（agent）本身，可以是 Codex、Claude Code 这类 `Harness`，也可以是使用 langgraph 这类框架的 BYO agent。

运行下面的命令，用 kagent CRD 声明式地创建 `Harness` 和 `AgentTemplate`。

```
kubectl apply -f - <<EOF
apiVersion: kagent.dev/v1alpha3
kind: Harness
metadata:
  name: kagent
  namespace: kagent
spec:
  kagent: {}
  workload:
    image: PATH_TO_YOUR_AGENT_IMAGE
  substrate:
    workerPoolRef:
      name: kagent-default
    snapshotPolicy:
      location: gs://ate-snapshots-PATH_TO_YOUR_SNAPSHOTS
  allowedAgentTemplates:
    selector:
      matchLabels:
        kagent.dev/harness: kagent
---
apiVersion: kagent.dev/v1alpha3
kind: AgentTemplate
metadata:
  name: assistant
  namespace: kagent
  labels:
    kagent.dev/harness: kagent
spec:
  modelConfig:
    name: default-model-config
  description: A substrate-backed assistant used to verify this main build.
  systemPrompt: You are a helpful assistant running on kagent.
EOF
```

部署完成后，你会看到 agent 与模板一起运行在 kagent 中。

### 在 UI 中创建 agent

除了声明式创建，你也可以在 UI 里创建一个。

1. 在 UI 中点击 **Agents** 面板。
2. 点击紫色的 **+ New template** 按钮。

然后你就可以像上一节的 YAML 那样定义模板。

3. 通过紫色的 **+ New Harness** 区块进入 Harness 配置。

在那里你可以像上一节声明式那样定义 harness，指向你希望 Actor/agent 部署到的 Namespace、名称、运行时适配器，以及镜像所在的位置。

### 使用一个被沙箱化的 agent

打开 Agents 标签页，你会看到 `assistant` 这个 agent。

然后切到 Substrate 标签页。注意它显示 0/8 个 Actor 在运行？这是因为 Actor 只有在存在活跃会话时才会运行（这正好呼应了使用 Agent Substrate 时的硬件资源效率）。

接下来打开你的 agent，随便给它一个 prompt。

现在你会看到 0/9 个 Actor。原因是：当你开启一个新会话时，会有一个新的 Actor 起来；会话结束后它又会关闭（所谓会话，就是你向 agent 提问并得到回复的那一段）。

如果你再开一个新会话并给 agent 一个 prompt，你会看到 0/10。如果你复用已有会话，Actor 数量不会变化，因为它仍然是同一个会话。这一点很重要，因为它看起来很容易像「我每次用 agent 都会起一个新 Actor，那要管的资源也太多了」，但实际上只有在新会话发生时才会。

## 收尾

在这一节里，你不仅了解了为什么沙箱化很重要、以及推动沙箱化前进的关键项目，还学会了把 Agent Substrate 作为沙箱平台/架构，在 kagent 里部署 Actor。往前看，对工程团队和企业而言，具备隔离、保护、治理与控制 agent 的能力，将是真正理解「你的 agent 能做什么、不能做什么」的关键，而这正是当下很多组织在实施 agent 时卡住的地方。

---

## 总结

- **平台边界不等于安全边界。** 容器共享宿主内核，出入口又默认全开，它提供的是资源隔离；agent 持有凭证、模型输出与工具调用，必须再加一层软件级（gVisor）或硬件级（microVM）隔离。
- **三层分工要分清：** kagent 负责运行时与声明式入口（`Harness` / `AgentTemplate` CRD 与 UI），`ateapi` 负责控制面，Agent Substrate 负责真正的沙箱执行——Worker 是 Pod，Actor 是承载 agent 的运行时单元。
- **`AgentTemplate` 是可复用的配置模板，`Harness` 是实际的 Actor。** 前者像黄金镜像，后者才对应 Codex、Claude Code 或 langgraph 这类具体运行时。
- **Actor 随会话生灭，这是成本模型的核心。** Substrate 面板里的 Actor 计数只在新会话开始时增长，复用会话不增长；把它当成「每个请求一个 Actor」来估算容量会严重高估。
- **适用边界：** 这是一篇概念 + 上手并重的介绍，动手部分依赖 kagent v1.0 与 Agent Substrate 的特定版本；快照策略示例用的是 GCS 路径，实际落地需要按自己的存储后端替换。
- 一句话概括：agent 的可信度不取决于它能做什么，而取决于它做错事时被限制在多大的边界内。
