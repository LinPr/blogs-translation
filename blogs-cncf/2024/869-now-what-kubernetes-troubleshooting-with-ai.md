# 然后呢？用 AI 排查 Kubernetes 故障？

> 原文标题：Now what? Kubernetes troubleshooting with AI?
> 原文链接：https://www.cncf.io/blog/2024/07/11/now-what-kubernetes-troubleshooting-with-ai/
> 发布日期：2024-07-11
> 原文作者：Emin Alemdar

---

## 核心要点

- Kubernetes 排障的真正瓶颈不在采集，而在语义：数据早就有了，但「这意味着什么」需要人具备一整套隐含知识才能读懂。
- K8sGPT 把 LLM 插在「诊断数据」与「人能读的结论」之间，属于 CNCF Sandbox 项目，后端可换 OpenAI、Azure OpenAI、Amazon Bedrock 等。
- 便宜的用法是本地规则匹配（`k8sgpt analyse`），贵的用法才是 `--explain` 调 LLM；两者对应的是完全不同的成本与隐私边界。
- 覆盖面靠集成撑起来：内置分析器只覆盖 Pod/Service/Node，接上 AWS、Prometheus、KEDA、Trivy 后才能碰 EKS 资源、指标异常与 CVE。
- 部署形态决定用途：CLI 适合排障时手动跑一次，Operator 才能持续扫描并接入 Alertmanager；代价是常驻组件与持续的 API 调用。
- LLM 给出的解释是「假设」而非「结论」，且需要把集群元数据发到第三方，`anonymise` 只是缓解手段。

## 导读

这篇是一线工程师的实践笔记，回答的问题是：把 LLM 接到 Kubernetes 排障链路上，到底能省多少时间、代价是什么。作者先讲清楚痛点在哪——不是缺数据，而是数据读不懂；再介绍 K8sGPT 的能力边界与集成方式，最后用几个真实场景演示 `analyse` 与 `--explain` 的差别，以及 Trivy、EKS 集成给出的结果。读完后你能判断自己的集群要不要引入这类工具，以及引入时该先想清楚哪几件事。

---

我们都知道 Kubernetes 排障很难，而且时不时就会变得相当复杂。我们很容易在日志里迷路，在 Pod 之间来回跳，翻事件、翻各种东西。更要紧的是，找到一个有意义的解释可能是个天大的问题，因为并不是所有日志都容易看懂。我们也得承认，这事很费时间。当然，我们可以用一个外部可观测性工具，甚至上一整套带齐所有组件的可观测性栈，但仍然不是所有输出都好理解、甚至好读。到头来，诊断时间和排障时间都被大幅拉长了。

但让我们聊聊那个绕不开的问题：AI 能帮上忙吗？尤其是针对 Kubernetes 排障。因为我们已经开始每天都在用 **AI**，而且主要是 **LLM**，不只是工作里，日常生活里也一样。市面上当然有一些 **AIOps** 工具，借助 AI 帮我们落地可观测性方案，但这些工具几乎都要消耗大量 GPU 资源，这抬高了底层成本，自然也带来了可维护性问题。

所以，这篇博客想给你介绍一个 **CNCF Sandbox** 项目，它是一个相当强大的工具，目标是用 AI 和自然语言处理简化 Kubernetes 管理。这个项目叫 **K8sGPT**，它扫描你的 Kubernetes 集群，用简单的英文诊断和分级（triage）问题。基本上，K8sGPT 会与多种 AI 后端集成，包括 OpenAI、Azure OpenAI 和 Amazon Bedrock，为你的 Kubernetes 环境提供清晰、可执行的洞察，并且以对用户友好的格式呈现。

下图把这套「采集 → 解释」的链路画开，后面各节讲的能力都挂在这条链上：

{{< figure src="/images/posts/cncf/869-now-what-kubernetes-troubleshooting-with-ai/01-architecture.svg"
    caption="K8sGPT 的工作方式：内置与自定义分析器在集群侧采集诊断数据，再交给 AI 后端（OpenAI / Azure OpenAI / Bedrock 等）转成自然语言解释与建议，输出到 CLI 或 Operator。" >}}

## K8sGPT 的关键特性

在分享 K8sGPT 的使用示例之前，我想先说说它的几个具体特性。我们逐条拆开看。

- **工作负载健康分析**

当然要从这条开始，因为这正是这个工具存在的最重要理由之一。K8sGPT 扫描你的 Kubernetes 集群，找出影响工作负载的关键问题。它把复杂的诊断数据和日志转换成简单、可理解的建议，让维护集群健康变得更容易。是的，K8sGPT 还会针对它在集群里检测到的问题给出建议。

- **AI 驱动的诊断**

这条显而易见。K8sGPT 借助 AI 和 LLM，用平实的英文对检测到的问题给出详细解释。这个能力来自与 OpenAI 这类领先 AI 平台的集成。基本上，通过这些 AI 平台，K8sGPT 把诊断数据转换成对人类非常友好的格式。

- **内置与自定义分析器**

K8sGPT 内置了若干针对不同 Kubernetes 资源的分析器，比如 Pods、Services 和 Nodes。当然，通过额外的集成，你也可以创建自定义分析器来满足特定需求。K8sGPT 与 AWS、Prometheus、KEDA 和 Trivy 有集成。有了这些原生集成，你可以得到更细致的分析。当然，我相信这个列表还会继续扩展，未来会有更多集成加进来。

- **持续监控与集成**

你也可以把 K8sGPT 作为 Kubernetes Operator 部署在集群里。K8sGPT 可以持续监控环境，并与集群中已有的工具（如 Prometheus 和 Alertmanager）无缝集成。原文在此处附有 K8sGPT Operator 安装与管理的组件图，此处从略。

- **安全 CVE 审查**

借助 Trivy 集成，K8sGPT 帮助识别和处理 Kubernetes 集群中的安全漏洞。一旦你启用 Trivy 集成，Trivy Kubernetes Operator 会被装进集群，使 K8sGPT 能够读取该 Operator 的结果。

继续阅读

- 阅读我们的[云原生 AI 白皮书](https://www.cncf.io/reports/cloud-native-artificial-intelligence-whitepaper/)
- 探索[跨设备的 AI](https://www.cncf.io/online-programs/cloud-native-live-ai-across-devices/)
- 面向 K8s 的[生成式 AI](https://www.cncf.io/blog/2024/06/07/generative-ai-for-kubernetes-meet-k8sgpt-open-source-project/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

我还想特别讲讲 **AWS** 集成。我确信你已经熟悉 **AWS Controllers for Kubernetes（ACK）** 项目了，如果不熟，我也写过一篇博客，可以从[这里](https://medium.com/@eminalemdar/manage-your-aws-resources-from-kubernetes-with-ack-3cf06a4b0770)去看。简而言之，ACK 让你用 CRD 从 Kubernetes 集群管理 AWS 服务。这个集成也帮助 K8sGPT 与 ACK 管理的 AWS 资源交互。结果是，你不仅可以用 K8sGPT 分析和管理 Kubernetes 资源，还能管那些由 ACK 托管的 AWS 资源。

## 来玩玩 K8sGPT

安装 K8sGPT CLI 非常简单，你可以用 Brew 这类常见的包管理器把它装到本机。安装完成后，你需要与选定的 AI 提供方做认证。我这里用的是 OpenAI 加 GPT4，你当然可以选适合自己的：

```
k8sgpt auth list
Default:
> openai
Active:
> openai
Unused:
> localai
> azureopenai
> cohere
> amazonbedrock
> amazonsagemaker
> google
> noopai
> huggingface
> googlevertexai
> oci
```

你可以用 `k8sgpt auth add` 命令添加提供方后端的认证。

完成这一步之后，其实就很直接了。让我们用 `k8sgpt analyse` 命令做第一次分析。不过在跑命令之前，我先部署一个坏掉的 Pod，好看看真正的诊断环节。

```
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
name: broken-pod
namespace: default
spec:
containers:
- name: broken-pod
image: nginx:1.a.b.c
livenessProbe:
httpGet:
path: /
port: 81
initialDelaySeconds: 3
periodSeconds: 3
EOF
```

如你所见，这个 Pod 定义里的镜像部分是错的。那么让我跑一下 `k8sgpt analyse`，看看输出。

我们能看到错误，但看不到细节，不过这里有个开关可用。如果在这里加上 `k8sgpt analyse --explain`，K8sGPT 就会去连 AI 提供方和 LLM。

于是现在我们拿到了关于这个问题的更多细节，还有一些建议。我知道这是个非常基础的例子，但我们往下扩一扩。我现在启用两个集成：AWS 和 Trivy。看看现在可用的过滤器，就能看到这些集成带来的新过滤器。

让我们先从 EKS 过滤器开始，看看那边有没有什么问题。

漂亮！这里没问题，那我们看看 Trivy 的漏洞报告结果。

哇！还真不少！我们深入看看其中一些问题。

从截图里可以看到，我们对每个问题都有非常详细的信息，同样也有一些相当不错的修复建议。

我再往集群里部署一些别的资源，看看它们的信息。

从这些坏掉的资源里可以看到，我现在对自己集群里到底在发生什么有了很好的理解。

最后再说几句。当然，我们都会对这些 AI 后端的安全性有疑问，不过这里还有另一个选项叫 anonymise，它基本上会在把数据发给 AI 后端之前先做匿名化。

## 结论

未来 K8sGPT 可能会成为这样一类工具：通过让 Kubernetes 管理、问题诊断和排障变得更易用、更高效，从而改变这件事的做法。无论你是 SRE、DevOps 工程师还是平台工程师，K8sGPT 都能帮你缩短排障时间。上手 K8sGPT 极其容易，你只要把它装在 Kubernetes 环境里或者本机上，用选定的 AI 后端完成认证，然后把它连到集群即可。在我看来，你绝对应该试一试 K8sGPT。

> 💡 **译注**：为什么这类工具的价值不在「多了一个诊断命令」，而在「把诊断数据翻译成人话」？Kubernetes 的原生输出（`kubectl describe` 的 Events、容器退出码、探针失败原因）本身信息量足够，但它要求读者先具备一套隐含知识：知道 `ImagePullBackOff` 与 `ErrImagePull` 的先后关系、知道 liveness 探针端口写错会表现为反复重启而不是启动失败。LLM 的作用是把这些隐含知识外化——不是替代你判断，而是先把「可能是什么原因」列出来，再由你去验证。这也决定了它的风险边界：解释可能编造，所以 `--explain` 的输出必须当作假设而不是结论；同时它需要把集群元数据发到外部服务，`anonymise` 只能缓解而不能消除这个问题。

---

## 总结

- **K8sGPT 的定位是「诊断翻译层」，不是新的监控系统**：它复用集群已有的日志、事件与资源状态，把解释这一步交给 LLM。
- **`analyse` 与 `analyse --explain` 是两个不同档次**：前者只做本地规则匹配给出错误类别，后者才会调用 AI 后端生成原因分析与建议，成本与隐私边界也在这里分叉。
- **集成决定覆盖面**：内置分析器覆盖 Pod/Service/Node 等基础资源，AWS、Prometheus、KEDA、Trivy 四类集成才让它能碰 EKS 资源、指标异常与 CVE。
- **Operator 模式与 CLI 模式的取舍**：CLI 适合排障时手动跑一次，Operator 适合持续扫描并接入 Alertmanager 做告警联动，代价是常驻组件与持续调用的 API 成本。
- **数据外发是首要前置问题**：把集群元数据发给第三方 LLM 需要先过合规评估，`anonymise` 是缓解手段，不能替代评估。
- 一句话：K8sGPT 能显著压缩「从看到报错到形成假设」的时间，但假设的验证仍然得由人来完成。
