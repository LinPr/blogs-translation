# 用 Kubernetes、Argo CD 与 GitOps 构建一个集群感知的 AI Agent

> 原文标题：Building a Cluster-Aware AI Agent with Kubernetes, Argo CD, and GitOps
> 原文链接：https://www.cncf.io/blog/2026/06/25/building-a-cluster-aware-ai-agent-with-kubernetes-argo-cd-and-gitops/
> 发布日期：2026-06-25
> 原文作者：Maryam Tavakkoli（CNCF Ambassador，RELEX Solutions Lead Cloud Engineer）

---

## 核心要点

- 整个 Agent 以 `Deployment + Service + PersistentVolumeClaim` 的形式跑在集群里，用**本地 Ollama 服务 Mistral 7B**，除启动时拉模型外没有任何网络出口，集群数据不出网。
- 两个端点划出了「LLM」和「Agent」的边界：`POST /ask` 只带 system prompt，`POST /diagnose` 先读实时 pod、事件和日志，再把真实状态注入 prompt——后者的回答才可执行。
- 最重要的设计决策是**只读 RBAC**：专用 `ServiceAccount` 绑定的 `ClusterRole` 只有 pods、events、logs、services、configmaps、namespaces、deployments 等资源的 `get`/`list`。用作者的话说，幻觉乘以写权限是糟糕的组合。
- 只读 RBAC 实际上反转了信任模型：Agent 被允许答错，因为答错没有后果；边界由 Kubernetes API Server 强制，模型输出无法绕过。
- CI/CD 由三个各司其职的组件组成：GitHub Actions 用 `docker buildx` + QEMU 产出 amd64/arm64 多架构镜像并按 **7 位 commit SHA** 打 tag；Argo CD Image Updater 每 **2 分钟**轮询，匹配 `^[0-9a-f]{7}$` 后把新 tag 提交回 `k8s/kustomization.yaml`；Argo CD 收敛集群。
- 从 `git clone` 到可用的聊天界面约 **30 分钟**，其中大部分时间花在下载 Mistral 权重上。

## 导读

现在多数「AI for Kubernetes」工具是托管 SaaS：模型在别处，集群数据要出网。这个项目走的是完全相反的路——Agent 跑在集群里、通过 Kubernetes API 观测实时状态、用本地模型推理，每一层都可审计。文章既是架构讲解，也是一份面向平台工程师的概念速成：LLM、本地模型、Ollama、system prompt、RAG 各自解决什么问题。最值得带走的不是代码，而是那条「从一开始就只给只读权限，然后一个 verb 一个 verb 地挣」的授权路径。

---

*一份实操走查：在 Kubernetes 集群里跑一个自托管、只读的 AI Agent，完整 CI/CD 链路交给 GitHub Actions 和 Argo CD Image Updater。数据不出集群，也不涉及任何云端 AI 服务商。*

---

## 为什么「集群感知的 Agent」是个有意思的模式

今天大多数「AI for Kubernetes」工具是托管 SaaS：它消费集群数据、返回建议。模型在别处，数据出了网。

本文走的是相反的设计：Agent 跑在集群**内部**，通过 Kubernetes API **观测**实时状态，用本地 LLM **推理**。每一层都可见，每一个凭证都被限定作用域，唯一的出网流量是启动时拉一次模型。

对平台工程师来说，这个模式有意思的地方在于：

| 特性 | 它带来什么 |
| --- | --- |
| 集群感知 | Agent 读实时的 pod、事件和日志，针对真实状态推理，而不是泛泛的 Kubernetes 知识。 |
| 设计上只读 | 专用 `ServiceAccount + ClusterRole`，只有 `get`/`list` 动词。无论模型输出什么，Agent 都只能观测、不能改动集群。 |
| 只是一个普通 K8s 工作负载 | Agent 就是 `Deployment + Service + PersistentVolumeClaim`。没有特殊运行时、没有 operator、没有自定义调度器。 |
| 完整 GitOps | prompt、模型选择、RBAC 都在 Git 里。Argo CD 负责收敛。Agent 的行为可以通过 `git log` 审计。 |

源码：[github.com/MaryamTavakkoli/local-k8s-ai-agent](https://github.com/MaryamTavakkoli/local-k8s-ai-agent)

---

## LLM 与 AI Agent：真正重要的区别

大语言模型只根据训练数据作答，它对被部署进的环境一无所知。这里所说的「Agent」，会在推理之前多做一步：它**观测真实世界**，并把这次观测并入 prompt。

输出的差别很具体。一次普通的 LLM 调用返回的是：*「CrashLoopBackOff 通常意味着容器健康检查失败或异常退出……」*。而一次 Agent 调用返回的是：*「Pod `api-7b8d` 在过去一小时内重启了 14 次，对 `registry.local` 报 `ImagePullBackOff`。运行 `kubectl describe pod api-7b8d` 确认。」*

第二个回答是有据可依的。第一个回答正确，但对这个集群不可执行。

这个项目用两个 REST 端点演示两种模式：

- `POST /ask` —— 只用 LLM，适合「StatefulSet 是什么？」这类通用问题
- `POST /diagnose` —— Agent：读取实时集群状态，再在其上推理

---

## 架构

系统分成两半：上方是 CI/CD 链路，下方是 Kubernetes 运行时。

**运行时侧：**

- 一个 **Ollama** pod 在 11434 端口上提供本地 Mistral 7B 模型
- 一个 **FastAPI** pod 在 8000 端口上暴露 Agent 的 HTTP API 和聊天 UI
- 一个 `PersistentVolumeClaim` 保存模型权重，避免重复拉取
- 挂载在 FastAPI pod 上的专用 `ServiceAccount` 持有一个 `ClusterRole`，仅允许对 pods、events、logs、services 和 deployments 做读操作

**交付侧：**

- 向 Git 中的应用源码推一次提交，会触发 **GitHub Actions** 构建多架构镜像（`linux/amd64 + linux/arm64`），用 7 位 commit SHA 打 tag
- **Argo CD Image Updater**（来自 [argoproj-labs](https://github.com/argoproj-labs/argocd-image-updater)）每 2 分钟轮询 Docker Hub，发现匹配配置正则的新 tag 后，把新 tag 提交回仓库的 `kustomization.yaml`
- **Argo CD** 检测到 manifest 变化并收敛集群

两半是解耦的。Argo CD 对镜像仓库毫无感知；GitHub Actions 对集群毫无感知。Image Updater 是连接两者的那个小 operator，它通过写 Git 来连接，从而保住了单一事实源。

下图是交付链路——注意箭头最后落在 Git 上，而不是直接落在集群上：

{{< figure src="/images/posts/cncf/1517-building-a-cluster-aware-ai-agent-with-kubernetes-argo-cd-and-gitops/01-delivery-chain.svg"
    caption="交付链路：GitHub Actions 产出以 commit SHA 为 tag 的镜像，Image Updater 轮询到新 tag 后提交回 kustomization.yaml，Argo CD 再按 Git 收敛集群——集群状态永远可回溯到某次 commit。" >}}

---

## 你实际会碰到的 AI 概念

下面几个概念是每个 AI 工程师每天都在用的，用大白话解释一遍。

**1. LLM（大语言模型）**

一个在海量文本上训练出来的统计模型。它并不「知道」事实；它只根据前文预测最可能的下一个词，仅此而已。神奇之处在于，这个简单的任务在足够大的规模上，产出了某种看起来像推理的东西。

这个项目用的是 Mistral 7B，一个 70 亿参数的开源模型。「参数」就是模型在训练中学到的那些数字，类似大脑里连接的强度。

**2. 本地 LLM**

多数商业 AI 服务会把你的文本发到远程云厂商。代价是能力：本地 7B 模型不如跑在云基础设施上的巨型基础模型那么广博。但用来做实验，它绰绰有余，而且没有任何东西离开你的网络。

**3. Ollama（模型服务运行时）**

Ollama 不是 AI 模型，它是运行 AI 模型的服务器。可以把它想成 LLM 的 Web 服务器：它下载模型文件、加载进内存，并在 11434 端口暴露 REST API，任何东西（包括我们的 FastAPI 应用）都能发 prompt 拿响应。

没有 Ollama，你得跟 PyTorch、CUDA 和一堆 tokenizer 库搏斗。有了它，跑起一个 LLM 就是 `ollama pull mistral` 再加一次 HTTP POST。

**4. System Prompt（人格设定）**

这是应用开发者最该掌握的一个 AI 概念，大概十分钟就能学会。

system prompt 是你在用户问题之前给模型的指令。模型先读它，并用它塑造每一个回答。

在我们项目里，`/ask` 的 system prompt 是：

*「你是一位专精 Kubernetes 的 DevOps 助手。*

*当收到一个错误或问题时，你要：*

*1. 清晰地解释它的含义*

*2. 给出诊断或修复所需的准确 kubectl 命令*

*3. 解释为什么这个修复有效*

*保持简洁、务实。」*

没有这段 prompt，Mistral 是个通用助手。有了它，Mistral 是一个总是返回结构化答案的 Kubernetes 专家。不需要重新训练。这被称作 prompt engineering，你几乎用过的每一个 AI 产品都是这么做出来的。

**5. RAG（检索增强生成）**

`/diagnose` 所做的事的正式名字。RAG 的意思是：在问模型之前，先检索真实世界的数据，用它增强 prompt。

RAG 是当代 AI 助手能用的原因。代码助手读你本地工作区的仓库；我们的 Agent 读你集群的实时状态。同一个模式，不同的数据源。

---

## 两种模式：Agent 变得真实的地方

这里才是「Agent」这个说法配得上名字的地方。

**模式 1：Ask（纯 LLM）**

你输入一个问题，FastAPI 前置 system prompt 后发给 Ollama。模型根据训练数据作答。适合「StatefulSet 是什么？」这类通用 K8s 问题。

**模式 2：诊断集群（真正的 Agent）**

你输入一个问题和一个 namespace。FastAPI 做了一件新事：它调用 Kubernetes API 读取：

该 namespace 里的所有 pod（phase、重启次数、waiting reason）

最近 10 条事件

任何非 Running pod 的最后 20 行日志

这整份上下文被注入 prompt。然后 Mistral 推理——但它现在推的是你的真实集群，不是泛泛的 Kubernetes 知识。

聊天 UI 甚至会在每个回答下方的可折叠面板里，展示 Agent 实际读到的原始上下文。

下图是运行时侧：两条路径共用同一个 Pod，但只有 `/diagnose` 会出网到 API Server 读状态，而这条链路是只读的：

{{< figure src="/images/posts/cncf/1517-building-a-cluster-aware-ai-agent-with-kubernetes-argo-cd-and-gitops/02-runtime-modes.svg"
    caption="运行时结构：FastAPI 是唯一的 HTTP 入口，/ask 只带 prompt 直连 Ollama，/diagnose 额外走只读 ServiceAccount 读集群状态；模型权重由 PVC 持久化，避免每次启动重拉。" >}}

---

## 设计上只读

Agent 运行时所用的 `ServiceAccount` 绑定到一个只暴露读动词的 `ClusterRole`：

```
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: ai-devops-api-reader
rules:
  - apiGroups: [""]
    resources: ["pods", "pods/log", "events", "services", "configmaps", "namespaces"]
    verbs: ["get", "list"]
  - apiGroups: ["apps"]
    resources: ["deployments", "replicasets", "statefulsets", "daemonsets"]
    verbs: ["get", "list"]
```

这是整个项目里最重要的设计决策，而且它的适用范围超出了 AI 工作负载。一个能根据自己的推理去删 pod 的 Agent，就是在等一次生产事故。幻觉乘以写权限，是个糟糕的组合。

只读 RBAC 反转了信任模型。Agent 被允许出错，因为出错没有后果。Kubernetes API Server 强制执行这条边界；LLM 的输出无法绕过它。对 prompt 和模型的迭代因此变得廉价，因为最坏情况的行为是被限定的。

同一个模式可以扩展：每个 Agent 都从只读开始，然后一次一个 verb 地把能力挣回来，每个 verb 配一条自己的 RBAC 规则和评审。

> 💡 **译注**：只读为什么比「加个确认弹窗」可靠得多？因为确认弹窗位于 Agent 自己的应用逻辑里，属于它可能出错的那一层；而 RBAC 位于 API Server，是模型无论输出什么都越不过去的物理边界。这也解释了作者说的「迭代变廉价」——既然最坏后果被 RBAC 封死在「读」上，你就敢放心大胆地改 prompt、换模型、加自动诊断，不需要每次改动都重新做威胁建模。

---

## CI/CD 链路细节

架构的交付半边用了三个相互独立的组件，每个只负责一件事。

**GitHub Actions** 负责构建并推送镜像。workflow 用 `docker buildx` 配合 QEMU 模拟，产出覆盖 `linux/amd64`（GitHub 托管 runner）和 `linux/arm64`（Apple Silicon 开发机）的 manifest list。tag 用 7 位 commit SHA，是一个不可变引用。

**Argo CD Image Updater** 每 2 分钟轮询一次镜像仓库。配置写在 `ImageUpdater` 自定义资源里，声明目标 Argo CD `Application`、要跟踪的镜像、`allowTags` 正则（`^[0-9a-f]{7}$`），以及更新策略（`newest-build`）。发现匹配的新 tag 时，这个 operator 会改写 `k8s/kustomization.yaml` 里的 `newTag` 字段，并把改动提交到 `main` 分支。

```
apiVersion: argocd-image-updater.argoproj.io/v1alpha1
kind: ImageUpdater
metadata:
  name: local-k8s-ai-agent
  namespace: argocd
spec:
  writeBackConfig:
    method: git
    gitConfig:
      branch: main
      writeBackTarget: "kustomization:."
  applicationRefs:
    - namePattern: "local-k8s-ai-agent"
      images:
        - alias: api
          imageName: marytvk/local-k8s-ai-agent
          commonUpdateSettings:
            updateStrategy: newest-build
            allowTags: "regexp:^[0-9a-f]{7}$"
```

**Argo CD** 监视仓库，每次提交都把集群收敛到目标状态。因为源 manifest 由 Kustomize 管理，Argo CD 应用的是渲染后的输出，其中已经包含了更新过的镜像 tag。

---

## 自己动手：这是起点，不是终点

仓库在这里：[github.com/MaryamTavakkoli/local-k8s-ai-agent](https://github.com/MaryamTavakkoli/local-k8s-ai-agent)

带准确命令的分步搭建说明在 README 里。从 `git clone` 到可用的聊天界面总共约 30 分钟（大部分时间在下载 Mistral）。

回到本文的出发点：如果你是一位 DevOps 或平台工程师，一直听到「AI Agent 要来了」，却不确定那在实践中到底意味着什么，那么这篇文章是给你当起点用的，不是终点。一旦你亲眼看到 Agent 循环跑起来，你就处在一个好得多的位置上继续往前走。

选择从本地开始，并不是说本地永远是正确答案，而是为了让你看清整个闭环在幕后是怎么转起来的。

---

## 总结

- **「Agent」的门槛不在模型，而在观测**：`/ask` 和 `/diagnose` 跑在同一个 pod 里、用同一个本地模型，差别只在于后者在推理前调了一次 Kubernetes API，把 pod、事件、日志塞进上下文。可执行与不可执行之间，隔着的就是这一步读取。
- **只读 RBAC 是这个模式能成立的前提**：它把「模型可能出错」这个不可消除的风险，转换成「出错也没有后果」这个可接受状态。想让 Agent 拥有写能力时，正确做法是按 verb 逐个授予并逐个评审，而不是一次性开一批权限。
- **Image Updater 写 Git 而非直接改集群**，是整条链路上最容易被忽略的设计：它让「集群里跑的是哪个镜像」永远能对应到某次 commit，回滚和审计都是 git 操作。
- **7 位 commit SHA 作为 tag 是刻意的取舍**：它不可变、可追溯，但也意味着镜像仓库里会堆积大量 tag；配合 `allowTags` 正则和 `newest-build` 策略，才不会误选。
- **这套东西的边界要认清**：本地 7B 模型的能力远不及云端大模型，30 分钟的搭建时间也基本都花在下载权重上。它的价值在于把整条链路摊开给你看，而不是立刻替换掉你现有的托管方案。
