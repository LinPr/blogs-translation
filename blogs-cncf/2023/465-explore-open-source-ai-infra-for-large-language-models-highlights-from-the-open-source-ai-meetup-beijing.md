# 大模型背后的开源 AI 基础设施：北京 Open Source AI Meetup 回顾

> 原文标题：Explore open source AI Infra for Large Language Models: Highlights from the Open Source AI Meetup Beijing
> 原文链接：https://www.cncf.io/blog/2023/07/26/explore-open-source-ai-infra-for-large-language-models-highlights-from-the-open-source-ai-meetup-beijing/
> 发布日期：2023-07-26
> 原文作者：Miley Fu（CNCF Ambassador，WasmEdge 项目 DevRel）

---

## 核心要点

- 2023 年 7 月 8 日，WasmEdge 在 CNCF 支持下于北京举办 Open Source AI Meetup，主题是大模型背后的开源基础设施，现场做了四场技术分享。
- WasmEdge 创始人 Michael Yuan 指出 LLM 应用存在模型、工作流、UI 三重锁定，加上只面向人类输入、无法主动发起交互；Rust + Wasm 的无服务器函数能把 LLM 应用开发从数月压缩到几分钟。
- 来自 VMware CTO Office 的 FATE maintainer 王方驰介绍 FATE-LLM：多方用各自私有数据协同微调共享模型，原始数据不出域，一次协同训练可支持 30+ 参与方。
- Milvus 的 Li Chen 把向量数据库定位为大模型的「长期记忆」：基于 Kubernetes 的微服务架构、存算分离，可承载数十亿向量，并借助消息队列支持实时插入与删除。
- 商汤 PPQ 团队的张志讲量化：weight-only 量化与 groupwise KV cache 量化是压低显存占用和推理算力成本的关键手段。

## 导读

ChatGPT 火起来之后，所有人都在谈模型，却很少有人谈模型跑起来需要什么。这场 7 月初的北京 meetup 把五个方向拼到了一起：应用运行时（Wasm + serverless）、训练数据隐私（联邦学习）、长期记忆（向量数据库）、推理成本（量化压缩）。四位讲者分别来自 WasmEdge、VMware、Milvus 和商汤，讲的都是自己在做的开源项目，落地细节多于概念。如果你想知道 2023 年年中大模型基础设施的技术栈长什么样，这篇回顾是一份相当紧凑的切片。

---

## 引言

ChatGPT 的成功带动大语言模型及其应用迅速走红，也让人们对其背后的技术内幕产生了极大兴趣。为了深入探讨大语言模型及相关应用背后的基础设施，WasmEdge 在云原生计算基金会（CNCF）的支持下，[于 7 月 8 日在北京组织了一场 meetup](https://github.com/second-state/meetups)。活动汇聚了 AI 云原生开源社区不同领域的专家和开发者，一起讨论和剖析大语言模型生态中的各类技术。

## 我们探讨了以下 5 个主题

### Michael Yuan —— 用 Rust 和 Wasm 构建轻量级 AI 应用

CNCF WasmEdge runtime 的创始人 Michael Yuan 探讨了如何利用和构建 WebAssembly（Wasm）容器基础设施来承载大语言模型（LLM）插件。

他梳理了当前 LLM 功能与插件存在的几个关键问题：

- **LLM 锁定**：用户被绑在单一厂商的生态里，灵活性受限。
- **模型工作流锁定**：你没法轻易替换 tokenizer 或推理引擎之类的组件，所有东西都必须待在一个单体框架里。
- **UI 锁定**：UI/UX 只能接受厂商提供的样子，几乎没有定制空间。
- **缺乏对机器输入的支持**：今天的 LLM 是为人类输入设计的对话模型，处理不了结构化、由机器生成的数据。
- **LLM 无法主动发起对话或主动提供信息**：所有交互都得由用户驱动。

现有的开源框架同样带来挑战：

- 即便做最基础的应用，开发者也必须自己搭建和管理基础设施，没有 serverless 选项。
- 一切依赖 Python，而 Python 的推理速度比不上 Rust 这类编译型语言。
- 开发者必须自己编写认证逻辑，以及连接数据库等外部服务的 connector，这些开销拖慢了开发。

为了突破这些限制，WebAssembly 加上 serverless 函数是构建轻量级 LLM 应用的好办法。Wasm 提供可移植的运行时和极快的启动速度，并支持包括 Rust 在内的多种语言——Rust 特别适合计算密集的推理场景。

> 💡 **译注**：这里的「锁定」不只是技术选型问题，更是成本问题——一旦 tokenizer、推理引擎、编排逻辑被绑进同一个单体框架，换模型就等于重写应用。Wasm 的思路是把这些环节拆成可替换的独立函数，用统一的 ABI 把它们串起来，让「换掉其中一环」变成改一个配置，而不是改一套代码。

由 WasmEdge 驱动的 serverless 平台 [flows.network](https://flows.network/)，让开发者可以在 WasmEdge 中运行 serverless 的 Rust 函数，用于研发管理、DevRel、营销自动化和培训学习等场景，为 LLM 补上记忆、耳朵、手脚和行动能力，从而[用 serverless 的方式](https://www.cncf.io/blog/2023/06/06/a-chatgpt-powered-code-reviewer-bot-for-open-source-projects/)在几分钟内实现一个 LLM 应用。这把开发时间从数月缩短到数分钟，也可能催生新一代可定制、专用化的 LLM 应用。

通过这场分享，听众能学会如何用 [flows.network](https://flows.network/) 在 3 分钟内以 serverless 方式构建 AI 应用。

### 王方驰 —— FATE-LLM：当联邦学习遇上大语言模型

王方驰是 VMware CTO Office 的资深工程师、FATE 项目的 maintainer，他介绍了 FATE-LLM——一个把联邦学习与大语言模型技术结合起来的前瞻性方案。FATE-LLM 允许多个参与方用各自的私有数据协同微调大模型，在数据不离开本地域的前提下保证隐私。这场分享覆盖了把联邦学习应用于 ChatGLM、LLaMA 等大语言模型的最新工作，讨论了技术挑战、设计理念和未来计划。

联邦学习是应对 LLM 数据隐私问题的一条有前景的路径。它帮助克服 LLM 的以下挑战：

- 在公开数据枯竭或不足时，仍能利用私有数据
- 在 LLM 的构建和使用过程中保持隐私

FATE-LLM（FATE Federated Large Language Model）允许参与方用各自私有数据微调共享模型，而无需传输原始数据。这能让更多组织从 LLM 中获益。

- 多个客户端可以通过 FATE 内置的预训练模型支持做横向联邦学习，用私有数据完成大模型的规模化微调；
- 一次协同训练可支持 30 个以上参与方。

{{< figure src="/images/posts/cncf/465-explore-open-source-ai-infra-for-large-language-models-highlights-from-the-open-source-ai-meetup-beijing/01-federated.svg"
    caption="集中式微调与联邦微调的差别：后者让原始数据留在参与方本地，只把模型参数或梯度送出去，因此能进入受监管行业。" >}}

### Li Chen —— 向量数据库：大模型的长期记忆

Milvus 的运营与生态发展副总裁 Li Chen 强调了向量数据库对于构建自定义大语言模型的组织的重要性。Milvus 是一个面向云原生环境设计的开源向量数据库，采用基于 Kubernetes（K8s）的微服务架构，支持分布式的云原生运行。通过存算分离的设计，Milvus 提供弹性伸缩能力，可以根据负载需求平滑扩缩容；其高可用性保证故障后通常能在数分钟内恢复。

Milvus 最引人注目的能力之一是处理数十亿向量，这体现了它的可扩展性以及对大规模应用的适用性。借助消息队列，Milvus 支持实时的数据插入与删除，保证高效的数据管理。

Milvus 与多种 AI 生态做了集成，包括 OpenAI、Langchain、Hugging Face 和 PyTorch，与主流框架和库无缝兼容。此外，它还提供一整套生态工具，例如 GUI、CLI、监控和备份，为用户管理和优化 Milvus 部署提供了有力的工具箱。

总的来说，Milvus 提供了一套分布式、云原生的向量数据库解决方案，在可扩展性、容错性和与多样 AI 生态的集成方面表现出色。它的微服务设计与丰富的生态工具，使其成为管理大规模 AI 应用的有力工具。

### 张志 —— AI 开发中的模型量化技术

来自商汤 PPQ 团队的工程师张志深入讲解了被广泛应用的神经网络量化技术。这场分享聚焦大语言模型中使用的各类量化技术，例如 weight-only 量化和 groupwise KV cache 量化。张志讨论了这些技术的应用场景与性能收益，并就模型在服务器上的部署、性能优化、降低存储与计算成本给出了洞见。

模型量化与压缩对于部署大语言模型至关重要，在资源受限的设备上尤其如此。像 PPQ 这样的工具可以把神经网络量化，缩小体积、降低计算成本，让模型能在更广泛的硬件上运行。

这场演讲充满神经网络模型量化开发中的实用技术细节，获得了听众的热烈反响。

## 茶歇：披萨与水果

现场还贴上了 WasmEdge 和 CNCF 的 Phippy and Friends 贴纸。

## 结语

对于顶着热浪赶来、热爱云原生与 AI 技术的参会者来说，这场 meetup 是一次令人兴奋的活动。围绕大语言模型，讲者们通过这 5 个开源项目深入探讨了大语言模型的各个方面，包括轻量级 AI 应用开发、大模型联邦学习、向量数据库、模型量化以及 LLM 评估。参会者对这些技术的复杂细节获得了宝贵洞见，从而能够利用开源云原生与 AI 项目和应用之间的协同效应。

总体而言，这场 meetup 展示了开源技术如何赋能组织构建和应用大语言模型。通过分享知识与协作，AI 社区和云原生社区可以共同应对推进并产品化这一代新 AI 系统所面临的挑战。

---

## 总结

1. **大模型应用的成本大头不在模型本身**：运行时选型（Python 还是 Rust/Wasm）、记忆层（向量库还是上下文窗口）、推理精度（是否量化）这三处决定了延迟和账单的量级。
2. **Wasm + serverless 切的是「胶水层」**：它不替代模型，而是替代围绕模型的那圈编排代码，靠毫秒级冷启动和可替换的组件来解除工作流锁定。
3. **联邦学习解决的是「数据不能出门」**：FATE-LLM 让 30+ 参与方各自在本地微调、只交换参数，适用于金融、医疗这类受监管行业；代价是通信开销和工程复杂度。
4. **向量数据库要按「长期记忆」来评估**：看的是能否扛住数十亿向量、能否实时增删、故障恢复要多久，而不是简单的 QPS 数字。
5. **量化是部署阶段的必选项**：weight-only 量化省显存，groupwise KV cache 量化省的是推理时随上下文长度线性增长的那部分开销，两者针对的瓶颈不同。
6. 原文标题写「5 个主题」，正文实际详细展开的是四场分享（Wasm 应用、FATE-LLM、Milvus、量化），结语里则把 LLM 评估也算了进去——读的时候不必纠结这个数字。
