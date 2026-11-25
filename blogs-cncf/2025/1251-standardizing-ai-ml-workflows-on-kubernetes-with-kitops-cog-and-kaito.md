# 用 KitOps、Cog 与 KAITO 标准化 Kubernetes 上的 AI/ML 工作流

> 原文标题：Standardizing AI/ML Workflows on Kubernetes with KitOps, Cog, and KAITO
> 原文链接：https://www.cncf.io/blog/2025/07/26/standardizing-ai-ml-workflows-on-kubernetes-with-kitops-cog-and-kaito/
> 发布日期：2025-07-26

---

## 核心要点

- KitOps（CNCF Sandbox）把模型、代码、数据、配置打包成一个遵循 OCI 标准的 ModelKit，存在容器仓库里，可用现有的容器签名工具签名并附加 attestation。
- Cog 负责标准化 AI 项目的「配置 + 测试」，提供推理调用的样板代码，让你在申请生产基础设施**之前**就在本地跑通预测逻辑。
- KAITO（CNCF Sandbox）自动部署模型推理服务及其底层算力，并在 LLM serving 引擎里强制智能默认值，[防止 OOM](https://github.com/kaito-project/kaito/blob/main/docs/kaito-oom-prevention.md) 导致工作负载中断。
- 三者串起来的关键是「同一个制品」：KitOps 打包、Cog 测试、KAITO 部署的是**同一个 ModelKit**，没有转换、没有重新打包，也就没有「在我机器上是好的」。
- 配套有一份在 AKS 上的实操 workshop，覆盖用 Terraform 建集群与 ACR、从 HuggingFace 拉模型、构建并推送 Cog 镜像、打包并推送 ModelKit、最后用 KAITO 自托管推理应用。

## 导读

MLOps 的痛点很少出在模型本身，而出在模型从本地跑到生产之间的每一次「搬运」：本地测试用一套打包方式，存储用另一套，上线又是第三套，每一次转换都是新的失败面。这篇文章介绍三个 CNCF 生态里的开源项目如何把这段路收敛成一条：KitOps 用 OCI 标准把整个 ML 项目固化成一个可签名的制品，Cog 保证本地测试环境与生产一致，KAITO 拿到同一个制品后在 Kubernetes 上自动开出合适的算力。作者也给出了在 AKS 上的完整动手路径。

---

用 KitOps 打包模型、用 Cog 做本地测试、用 KAITO 做可扩展的 Kubernetes 部署，走通一条完整的 MLOps 工作流。

对 ML 工程师和 AI 应用开发者来说，端到端 MLOps 流水线里有好几个瓶颈，可能拖住你的方案上线。这些障碍从环境之间的差异，到算力资源有限，再到模型或数据的版本管理，不一而足。虽然 Kubernetes 提供了一些基础工具和框架来缓解部分痛点，但还有若干开源工具能让事情更简单，帮助用户更快地把 AI 集成进应用。本文探讨三个关键开源项目的交汇点：KitOps、Cog 和 KAITO，帮你在几分钟内把 ML 代码变成 Kubernetes 上的生产部署。那么，这三个项目各自解决什么问题？

KitOps 是 CNCF Sandbox 项目，设计目标是为 AI/ML 供应链带来安全性、可控性和易用性。它标准化了 AI 项目的组织、版本化和存储方式。通过把既有的 OCI 标准改造成适配 AI/ML 的形态，KitOps 打包的 AI/ML 项目可以被任何支持容器的工具直接使用。把 KitOps 的 ModelKit 存在你的容器仓库里，拉进现有流水线，用你现有的容器签名器签名，并附加 attestation。你可以用 KitOps 管理正在开发的任何 AI/ML 项目的全部制品与依赖。

Cog 是一个标准化 AI 项目配置与测试的工具，提供样板代码，用来编写针对本地模型的推理调用。在申请生产环境的 AI 基础设施之前，可以用 Cog 定义预测代码、构建 Cog 容器并在本地测试模型，从而节省时间和算力。

KAITO 是 CNCF Sandbox 项目，负责在就绪的生产环境中自动部署模型推理服务及其底层算力。为支撑 AI 工作负载的高可用，KAITO 在 LLM serving 引擎里强制一些智能默认值，[防止内存溢出（OOM）](https://github.com/kaito-project/kaito/blob/main/docs/kaito-oom-prevention.md)，避免痛苦的工作负载中断！

下图是三个工具在同一条流水线上的衔接关系：

{{< figure src="/images/posts/cncf/1251-standardizing-ai-ml-workflows-on-kubernetes-with-kitops-cog-and-kaito/01-mlops-pipeline.svg" caption="KitOps 把模型、代码、数据、配置打成 OCI 制品 ModelKit 并推入容器仓库；Cog 消费同一个包在本地构建镜像、跑通推理；KAITO 从仓库取出同一制品，在 Kubernetes 上按推理负载开出算力并部署服务。" >}}

## 为什么这些工具很适合 MLOps

KitOps、Cog 和 KAITO 并不是三个随手凑在一起的工具——它们是为解决 MLOps 工作流中互补的问题而设计的，在开发各阶段之间形成无缝交接。

你用 KitOps 创建、用 Cog 测试、用 KAITO 部署的 ModelKit，是**完全同一个制品**，没有转换、没有重新格式化，也没有「在我机器上是好的」这类意外。

传统的 MLOps 工作流被割裂成互不相通的阶段。你可能用一套方式把模型容器化来做本地测试，用另一套方式打包来存储，上线时又用第三种方式部署。每一次转换都会引入潜在故障、安全风险、攻击面和不一致。

这些工具消除了这些风险，并在容器化与标准化上共享同一套理念：

KitOps 使用 OCI 标准（也就是支撑现代软件部署的同一种容器技术），把你的整个 ML 项目（模型、代码、数据、配置）打包成一个带版本的单一制品。

Cog 消费这个经过标准化的包，提供一致的本地测试环境，确保你在本地测试的内容与将在生产运行的内容一致。

KAITO 接收同样的容器化制品，智能地准备合适的算力，并施加生产级配置，避免常见的部署失败。

因为三个工具都拥抱容器标准，你的 ML 项目真正变得可移植，并能复用你已在其他容器化应用上验证过的流程与工具。

这消除了 MLOps 的典型瓶颈：环境漂移、手工配置错误，以及"只有在开出生产基础设施之后才发现问题"这种昂贵循环。

使用 KitOps、Cog 和 KAITO，你可以组织和标准化这些关键的 MLOps 任务：

- 在同一环境与基础设施上，轻松且一致地对不同模型做性能基准对比
- 在模型校验阶段、在开出昂贵算力之前就发现错误或瓶颈
- 默认使用符合 OCI 的仓库来落实安全最佳实践，安全地管理和分发容器化的模型制品
- 在团队之间建立可重复的 AI 部署模式
- 在 MLOps 的各个主要阶段引入自动化，形成反馈回路

## 上手 KitOps、KAITO 与 Cog

现在轮到你了。你可以从 <https://github.com/kitops-ml/kitops> 安装 KitOps，从 <https://github.com/replicate/cog> 安装 Cog，从 <https://github.com/kaito-project/kaito> 安装 KAITO。

装好之后，我们建议你看看[这份示例演练](https://github.com/Azure-Samples/open-source-labs/tree/main/cloud-native/aks-byo-models-kaita)——它在 Azure Kubernetes Service（AKS）上构建。该 workshop 讲解如何用 KAITO、KitOps 和 Cog 在 AKS 上部署开源模型、为模型推理构建生产就绪的容器。走完之后你将能够：

- 用 Terraform CLI 部署已安装 KAITO 的 AKS 集群，并挂接 Azure Container Registry（ACR）
- 用 Kit CLI 从 HuggingFace 下载开源模型，初始化一个新的 ModelKit 项目
- 用 Cog CLI 创建模型推理项目
- 用 Cog CLI 构建 Cog 应用容器镜像并推送到 ACR
- 用 Kit CLI 打包并推送 ModelKit（模型与推理代码）到 ACR
- 用 KAITO 在 AKS 上自托管 Cog 模型推理应用

我们希望你能从这几个开源工具的组合中获得价值。下次当你盯着一个本地能跑、部署就崩的模型时，请记住：它不必花上几周。用 KitOps、Cog 和 KAITO 这套集成方案，你可以在同一天内从实验走到生产就绪的部署。

试试我们完整的 AKS 示例，亲自体验差异。然后把你的结果分享给社区——我们很想听听这些工具如何加速了你的 AI 部署。如果需要支持、发布更新或一般性的 KitOps 讨论，请加入 [KitOps Discord](https://discord.gg/Tapeh8agYy)，并在 X 上关注 [KitOps](https://twitter.com/Kit_Ops) 获取每日更新。

> 💡 **译注**：为什么"同一个制品"这件事值得单独强调？ML 系统的可复现性通常断在三处：依赖（Python 包与 CUDA 版本）、数据（哪一版训练集）、权重（哪个 checkpoint）。把三者连同推理代码一起塞进 OCI 制品后，制品的 digest 就成了唯一的版本标识——签名、attestation、漏洞扫描这些容器生态里已有的治理手段可以直接复用，而不需要为 ML 单独造一套。代价是镜像会很大，所以实践上通常把大模型放在对象存储、制品里只放引用。

---

## 总结

1. **用 OCI 复用容器生态**：ModelKit 的价值不在"新格式"，而在让模型制品自动获得仓库、签名、attestation、扫描这些现成能力。
2. **测试提前向左移**：Cog 的作用是把「能不能跑通推理」这个验证放在申请 GPU 和集群之前，避免用生产算力做调试。
3. **部署侧收敛默认值**：KAITO 的重点是推理服务的高可用与 OOM 防护，把这些容易配错的部分固化成默认行为。
4. **三者的接缝是制品而非接口**：只要都按容器标准来，就不需要写专门的胶水代码在三段之间搬运——这是"没有转换"的技术前提。
5. **边界**：文章给的是在 AKS 上的一条具体路径，模型规模、GPU 型号、仓库权限等仍需按自身环境调整；跨云或本地部署时，KAITO 之外的选择也需一并评估。
