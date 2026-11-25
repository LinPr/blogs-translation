# 用 Agent Sandbox 在 Kubernetes 上运行 AI Agent

> 原文标题：Running Agents on Kubernetes with Agent Sandbox
> 原文链接：https://kubernetes.io/blog/2026/03/20/running-agents-on-kubernetes-with-agent-sandbox/
> 发布日期：2026-03-20
> 原文作者：Janet Kuo、Justin Santa Barbara

---

## 核心要点

- AI Agent 是「有状态、单例、大部分时间空闲、突发执行」的负载，与 Deployment 假设的无状态多副本模型不匹配；SIG Apps 正在开发的 `agent-sandbox` 项目用 Sandbox CRD 把它变成 Kubernetes 原生抽象。
- Sandbox 是只含单个容器的轻量环境，原生支持 gVisor、Kata Containers 等运行时，为执行不可信代码提供内核级与网络级隔离。
- 每个 Sandbox 拥有稳定 hostname 和网络身份，多 Agent 之间可以互相发现并通信；闲置环境可以缩到零，再恢复到原有状态。
- 冷启动代价约 1 秒，对微服务发版无所谓，对「用户等 Agent 回应」的交互是致命的；SandboxWarmPool 预置 Pod，SandboxClaim 直接领取，从而消除冷启动。
- 安装只需两个 `kubectl apply`（核心组件与可选的扩展组件），另有 Python SDK `k8s-agent-sandbox` 可从 PyPI 安装。

## 导读

生成式 AI 早期，和模型交互被当成一次短命、无状态的函数调用：请求发出、跑 50 毫秒、结束。如今负载形态变了——多个协作的 Agent 长期常驻，需要保持上下文、调用外部工具、写代码并执行代码、彼此通信。Kubernetes 是承载这类负载的自然选择，但 StatefulSet、headless Service、PVC 这些原生原语拼出来的「单例有状态工作区」在规模化后极难维护。这篇来自 SIG Apps 的文章介绍 Agent Sandbox 项目：一个 Sandbox CRD、一套扩展 API（SandboxTemplate / SandboxClaim / SandboxWarmPool），以及它们如何分别解决隔离、生命周期、身份和冷启动四个问题。

---

人工智能的格局正在经历一次大规模架构转向。在生成式 AI 的早期，与模型的交互往往被视为一次短暂、无状态的函数调用：请求被拉起、执行大约 50 毫秒、然后终止。

今天，我们正在见证 AI v2 吃掉 AI v1。生态正从短命的、孤立的单个任务，转向部署多个协同工作、持续运行的 AI Agent。这些自主 Agent 需要在很长的时间跨度内保持上下文、使用外部工具、编写并执行代码，还要相互通信。

当平台工程团队为这类新型 AI 负载寻找合适的运行基础设施时，有一个平台自然浮现出来：Kubernetes。然而，把这些独特的 Agent 负载映射到传统的 Kubernetes 原语上，需要一个新抽象。

这正是新的 [Agent Sandbox](https://github.com/kubernetes-sigs/agent-sandbox) 项目（目前由 SIG Apps 开发中）要解决的问题。

## Kubernetes 的优势（以及抽象层的缺口）

Kubernetes 之所以成为云原生应用编排事实上的标准，正是因为它解决了可扩展性、健壮网络和生态成熟度这些难题。但随着 AI 从短命的推理请求演进为长时运行的自主 Agent，一种新的运行模式正在出现。

相比之下，AI Agent 通常是隔离的、有状态的、单例的负载。它充当 LLM 的数字工作区或执行环境。Agent 需要一个持久身份，以及一块安全的便签区（scratchpad），用来编写并执行（通常是不可信的）代码。关键在于，这类长时驻留的 Agent 除了短暂的活动爆发之外大部分时间都在空闲，因此它们需要一种支持挂起与快速恢复等机制的生命周期。

理论上，你可以为每个 Agent 拼一个 size 为 1 的 StatefulSet、一个 headless Service 和一个 PersistentVolumeClaim 来近似实现；但一旦规模化，这种管理方式就成了一场运维噩梦。

由于这些独特属性，传统 Kubernetes 原语并不能完美对齐。

## 认识 Kubernetes Agent Sandbox

为了填补这个缺口，SIG Apps 正在开发 [agent-sandbox](https://github.com/kubernetes-sigs/agent-sandbox)。该项目引入了一套声明式的标准化 API，专门面向 AI Agent 运行时这类单例、有状态的负载。

其核心是 Sandbox CRD。它提供的是一个完全建立在 Kubernetes 原语之上的、轻量的单容器环境，具备：

- **对不可信代码的强隔离**：当 AI Agent 自主生成并执行代码时，安全至关重要。Sandbox 自定义资源原生支持不同运行时，例如 gVisor 或 Kata Containers，从而提供多租户、不可信执行所需的 kernel 与网络隔离。
- **生命周期管理**：与为稳定、无状态流量优化的传统 Web 服务器不同，AI Agent 是一个有状态的工作区，任务之间可能空闲数小时。Agent Sandbox 支持把这些空闲环境缩容到零以节省资源，同时确保它们能从上次中断的地方精确恢复。
- **稳定身份**：协同的多 Agent 系统需要稳定的网络。每个 Sandbox 都会获得稳定的 hostname 和网络身份，让不同的 Agent 能够无缝发现彼此并通信。

{{< figure src="/images/posts/kubernetes/715-running-agents-on-kubernetes-with-agent-sandbox/02-why-new-abstraction.svg" caption="左侧是为每个 Agent 手工拼装 StatefulSet、headless Service 与 PVC 的做法，右侧是 Sandbox CRD 把同一组诉求收敛成一个声明式对象；差别不在能不能跑，而在规模化之后的维护成本与内置能力。" >}}

## 用扩展来扩容 Agent

由于 AI 领域变化极快，我们额外做了一层 Extensions API，让迭代和开发能更快进行。

启动一个新的 Pod 会带来大约 1 秒的开销。在部署微服务新版本时这完全没问题，但当 Agent 在空闲之后被调用时，1 秒的冷启动会打断交互的连续性：它迫使用户或编排服务在模型开始思考或行动之前，先等环境准备好。SandboxWarmPool 通过维护一个预置好的 Sandbox Pod 池来解决这个问题，有效消除冷启动。用户或编排服务只需针对某个 SandboxTemplate 发起 SandboxClaim，控制器就会立刻把一个已预热、完全隔离的环境交给 Agent。

{{< figure src="/images/posts/kubernetes/715-running-agents-on-kubernetes-with-agent-sandbox/01-claim-flow.svg" caption="从 claim 到执行：SandboxClaim 引用 SandboxTemplate，控制器从 SandboxWarmPool 中取出一个已预热的 Pod 直接交付，中间没有 Pod 调度与启动的等待。" >}}

> 💡 **译注**：为什么值得为「省 1 秒」专门引入一个 WarmPool 概念？因为这里的成本结构变了。无状态服务扩容时，1 秒冷启动被分摊在海量请求上，用户感知不到；而 Agent 是单例且长时间空闲的，每次唤醒都要重新走一遍 Pod 创建、镜像本地就绪、容器运行时就绪、沙箱运行时初始化的完整链路，这 1 秒直接落在交互的临界路径上。更关键的是，Pod 里往往还要拉起 gVisor 或 Kata 的沙箱进程，其开销远不止 1 秒这一数量级。WarmPool 的做法是把这段不可压缩的准备工作提前到「用户还没来的时候」完成，代价是池子里闲置 Pod 占用资源——所以要按预期的并发唤醒数来定池子大小。

## 快速上手

想自己试试？你可以把 Agent Sandbox 的核心组件和扩展组件直接装进你的学习或沙箱集群，用你选择的 release 版本即可。

由于项目推进很快，我们建议使用最新的 release。

```
# Replace "vX.Y.Z" with a specific version tag (e.g., "v0.1.0") from
# https://github.com/kubernetes-sigs/agent-sandbox/releases
export VERSION="vX.Y.Z"

# Install the core components:
kubectl apply -f https://github.com/kubernetes-sigs/agent-sandbox/releases/download/${VERSION}/manifest.yaml

# Install the extensions components (optional):
kubectl apply -f https://github.com/kubernetes-sigs/agent-sandbox/releases/download/${VERSION}/extensions.yaml

# Install the Python SDK (optional):
# Create a virtual Python environment
python3 -m venv .venv
source .venv/bin/activate
# Install from PyPI
pip install k8s-agent-sandbox
```

安装完成后，你可以试用面向 AI Agent 的 [Python SDK](https://github.com/kubernetes-sigs/agent-sandbox/tree/main/clients/python/agentic-sandbox-client)，或者部署一个开箱即用的[示例](https://github.com/kubernetes-sigs/agent-sandbox/tree/main/examples)，看看启动一个隔离的 Agent 环境有多简单。

## Agent 的未来是云原生

无论是一次 50 毫秒的无状态任务，还是一个长达数周、大部分时间空闲的协作流程，用专为隔离的有状态单例设计的原语来扩展 Kubernetes，都能让我们用上云原生生态的全部健壮能力。

Agent Sandbox 项目是开源且社区驱动的。如果你在构建 AI 平台、开发 Agent 框架，或者对 Kubernetes 的可扩展性感兴趣，我们邀请你参与进来：

- 在 GitHub 上看这个项目：[kubernetes-sigs/agent-sandbox](https://github.com/kubernetes-sigs/agent-sandbox)
- 在 Kubernetes Slack 的 [#sig-apps](https://kubernetes.slack.com/messages/sig-apps) 和 [#agent-sandbox](https://kubernetes.slack.com/messages/agent-sandbox) 频道参与讨论。

---

## 总结

- **问题定义很清楚：原语不匹配**。Agent 需要的是「单例 + 有状态 + 可挂起」，而 Deployment 假设「多副本 + 无状态 + 随时替换」，StatefulSet 虽然给了身份和存储，却仍然要为每个 Agent 手工拼 PVC 和 Service。
- **Sandbox CRD 是正交的补充，不是替代**。它没有改动 Pod 或 StatefulSet 的语义，而是提供了一个更贴合 Agent 场景的封装，底层依旧跑在 Kubernetes 原语之上。
- **隔离是硬需求，不是可选项**。Agent 会执行自己生成的代码，天然属于不可信负载；gVisor / Kata Containers 提供的内核隔离是这条链路的底线。
- **Extensions 层是性能层**。SandboxTemplate 定模板、SandboxClaim 领实例、SandboxWarmPool 预置实例，三者合起来把交互式 Agent 的冷启动从临界路径上拿掉。
- **项目还很早期**。目前由 SIG Apps 开发，release 快速迭代，安装时请固定版本 tag 而不要跟随 latest。
