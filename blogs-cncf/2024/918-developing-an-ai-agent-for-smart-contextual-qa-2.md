# 为智能上下文问答开发一个 AI Agent

> 原文标题：Developing an AI agent for smart contextual Q&A
> 原文链接：https://www.cncf.io/blog/2024/09/05/developing-an-ai-agent-for-smart-contextual-qa-2/
> 发布日期：2024-09-05
> 原文作者：Shreyas Mocherla（InfraCloud）

---

## 核心要点

- InSightful 是一个基于 ReAct（Reasoning and Action）范式的问答 Agent，挂载三个工具：对话检索、Stack Overflow 搜索、Tavily 网页搜索。
- ReAct 的核心是「Thought → Action → Observation」循环，循环次数固定，直到观察结果足以作答才终止。
- 传统 RAG 被封装成一个工具而非固定流水线，Agent 因此可以在「本地对话」「Stack Overflow」「网页」之间自行选择与回退。
- 三个自托管服务撑起基础设施：TGI 跑 LLM、TEI 生成 embedding、Chroma 存向量，全部以 Helm chart 部署在 GPU Kubernetes 集群上。
- LangChain 靠每个工具函数的 docstring 里的 name 与 description 来选择工具，描述写不清楚 Agent 就会选错。
- 相比 CoT / ToT 这类纯推理链，ReAct 多了「对环境执行动作并读取后果」这一步，因此能真正获取外部信息而非空想；本地部署则换来数据安全、可定制、低延迟与完全掌控。

## 导读

技术社区的问题总在被重复提问：新人不知道答案早就有人给过，老成员也懒得再答一遍。这篇文章介绍了 InfraCloud 的解法 InSightful——一个能翻查历史对话、搜 Stack Overflow、必要时上网检索的问答 Agent。它不只是一份 ReAct 的科普，更像一篇完整的工程复盘：需要哪些自托管服务、工具函数怎么写、prompt 怎么调、为什么最后选择了本地部署。如果你想给自己团队的 Slack 或 Discord 接一个「记得住过去」的助手，这篇提供了可直接照抄的骨架。

---

疫情的加速让线上技术社区迅速扩张。每天都有新成员加入，要追踪过去的对话变得很难。新人常常提出已经被回答过的问题，造成重复与冗余。为了解决这个问题，我们构建了一个智能助手：它能追踪过往对话、在 Stack Overflow 上搜索技术帮助，还能浏览网页获取相关信息。

InSightful 是一个 ReAct（Reasoning and Action）Agent，可以访问多种工具，例如网页搜索器和上下文检索器，以完成给定任务。在我们的场景里，这个任务是一个问答应用。随着行文推进，我们会更深入地探讨这个应用的工作方式。读完之后，你将能够理解 Agent 是如何工作的，以及如何开发自己的 Agent。这类 Agent 高度可定制，在选择用例时给了你很大的灵活性。

## InSightful 演示：看看它能做什么

InSightful 的定位是一个 AI Agent：它能智能地从工作空间中检索对话，能带着给定上下文去 Stack Overflow 搜索，也能在另外两个地方都找不到所需信息时浏览网页。这确保了当中间响应（thought 与 observation）与用户的问题对不上时，InSightful 还有一张可以回退的安全网。下面看看我们如何开发这样一个应用。

### 前置条件

- 一个带 GPU 的 Kubernetes 集群，或者一台装了 Docker 的单机 GPU 机器
- 一个[带有效 API key 的 HuggingFace 账号](https://huggingface.co/settings/tokens)
- 三个 Service：
  - TGI —— [Text Generation Inference](https://artifacthub.io/packages/helm/infracloud-charts/text-generation-inference)
  - TEI —— [Text Embeddings Inference](https://artifacthub.io/packages/helm/infracloud-charts/text-embeddings-inference)
  - 向量存储 —— [Chroma DB](https://artifacthub.io/packages/helm/infracloud-charts/chromadb)

*注：本教程假定开发者具备 Docker 使用经验，并理解如何恰当地使用它。如果开发者使用 Kubernetes，本教程假定其拥有多节点的 GPU 集群。*

在演示中，我们会使用一份现成的 HuggingFace 数据集，其中包含职场对话，用来模拟真实环境。该数据集模拟了技术社区（例如 Slack 工作区、Reddit 帖子或 Discord 服务器）中同事之间的实际互动。下载数据集不需要额外的步骤，因为它已包含在 Python 代码中。

### 环境搭建

在我们的环境里，使用的是一套已经完成供给、完全配置好、可直接运行 AI 工作负载的 Kubernetes 集群。

如果你的情况不是这样，请在带 GPU 的机器上单独运行 ai-stack。如果你的机器没有 GPU，推理会极其缓慢，不推荐这样做。

```
$ kubectl get svc -n ai-stack  
  
NAME       TYPE           CLUSTER-IP      EXTERNAL-IP     PORT(S)          AGE  
tei        LoadBalancer   10.233.22.94    192.168.0.203   80:32215/TCP     21h  
tgi        LoadBalancer   10.233.50.250   192.168.0.202   80:31963/TCP     21h  
vectordb   LoadBalancer   10.233.27.106   192.168.0.201   8000:30992/TCP   21h
```

[(用我们的 AI stack chart 部署的 Kubernetes Service)](https://artifacthub.io/packages/helm/infracloud-charts/ai-stack)

一旦每个 Service 都部署并运行起来，我们就可以访问它们各自的 IP 与端口来收发数据。接下来克隆仓库，按 [InSightful README](https://github.com/infracloudio/insightful) 里的步骤操作。

顺利走完 README 里的步骤之后，如果一切正常，你的浏览器里应该会看到这个页面：

（InSightful 落地页）

### InSightful 实战

现在，我们提个问题，看看 InSightful 在实战中的表现。你可以根据所需的信息提出不同类型的提问。

- **对话分析**：InSightful 能分析并给出技术社区正在讨论什么话题的洞察。例如，如果大家在频繁讨论某门特定的编程语言，它能提示出来。（InSightful 捕捉 Slack 对话中的细节）
- **社区健康度分析**：InSightful 能评估一个技术社区的参与度、情绪与整体健康度。它能显示出人们对某些话题总体上是正面还是负面。（InSightful 分析情绪与社区整体健康度）
- **搜索 Stack Overflow**：InSightful 能在 Stack Overflow 上搜索相关的问题与答案，为用户节省时间，为常见问题提供即时解法。（InSightful 回答一个技术问题）
- **浏览网页**：InSightful 能执行网页搜索，收集社区话题的相关信息，提供最新的知识。（InSightful 基于网页搜索结果作答）

既然知道了 InSightful 能做什么，下面来理解它是什么、以及它是怎么工作的。如前所述，InSightful 由一个 AI Agent 驱动，那我们就从 Agent 讲起。

## Agent：简要介绍

ChatGPT 发布时迅速走红，[仅 5 天用户就突破 100 万](https://www.reuters.com/technology/chatgpt-sets-record-fastest-growing-user-base-analyst-note-2023-02-01/)。自然语言处理（NLP）已经存在了相当长时间，但 ChatGPT 把它推向了下一个层次：把语言模型变成了大型语言模型（LLM）。

然而，LLM 尽管是强大的语言模型，它们却像鹦鹉——重复听到的东西，并没有真正的理解。要让它们更适用于具体的任务和问题，我们必须微调、提供详细的 prompt，并设置护栏，让它们的回应紧密贴合用户的要求。开发 Agent 正是在利用其中一些方法，使模型能够推理并相应地行动。有了工具集，Agent 就能对环境执行动作，这是普通的基础 LLM 做不到的。Agent 把这些额外的工具与框架集成进来，从而能够执行特定任务、做出决策，并与环境动态交互。

为简单起见、也为了限定 InSightful 演示的范围，我们只谈为了让 LLM 适配我们自己的用例而采用的技术。我们把 LLM 与网页搜索、上下文检索工具集成起来，并提供了定义良好的 prompt。prompt 加上工具的可访问性，两者结合才让我们的 Agent 活了起来。需要注意的是，我们并不一定非得创建一个 Agent 才能使用工具；我们也可以直接把工具提供给一个兼容的 LLM。之所以说「兼容的 LLM」，是因为并非所有 LLM 都支持 tool calling。不过借助 [LangChain](https://github.com/langchain-ai/langchain)，任何 LLM 都能用来开发 Agent，达到与支持 tool calling 的 LLM 相同的效果。说到底，在 LangChain Agent 里，LLM 只负责推理和访问给定的那组工具。

我们谨慎地为 Agent 编写 prompt，并经过多轮迭代反复打磨，让它几乎万无一失。这个 prompt 让 Agent 在解决任务时可靠得多，在形成最终回答时也始终遵守固定结构。

对 InSightful 而言，我们采取了 ReAct（Reasoning and Action）Agent 路线。这类 Agent 能对任务进行推理、制定行动方案来指导自己的动作，并在充分自省之后给出回答。把工具引入 Agent，才使它能够形成有效的回应。

[(ReAct Agent 的幕后机制)](https://betterprogramming.pub/make-langchain-agent-actually-works-with-local-llms-vicuna-wizardlm-etc-da42b6b1a97)

从图中可以理解：手头的任务就是用户提出的问题，而环境由工具的描述提供。工具的描述给 Agent 提供了简洁的上下文，用来判断某个工具对当前任务是否有用。「Thought-Action-Observation」这个循环会重复事先定义好的次数，直到产生一个足够令人满意的 observation 为止。

下图示意这个循环的执行顺序：

{{< figure src="/images/posts/cncf/918-developing-an-ai-agent-for-smart-contextual-qa-2/01-react-loop.svg" caption="ReAct 的 Thought-Action-Observation 循环：每一轮由 LLM 推理出下一步动作，调用工具后把返回值当作新的观察，再回到推理，直到观察足以支撑最终回答。" >}}

ReAct 之外还有别的替代方案，它们采用线性结构而非 ReAct 的循环结构，例如 Chain-of-Thought（CoT）和 Tree-of-Thought（ToT）。然而这些替代方案不支持动作，也就无法从「动作对环境造成的后果」中学习。它们是纯粹依靠推理的方法。

> 💡 **译注**：为什么「能执行动作」这件事如此关键？LLM 的知识被冻结在训练数据的截止时间上，任何超出这个范围的问题（「我们上周在 Slack 里怎么讨论的？」「这个报错在 Stack Overflow 上有没有答案？」）它只能编。CoT/ToT 再精巧，也只是在模型内部把已知信息组织得更好，属于「想得更周全」；ReAct 则把模型的输出接到外部世界，用真实的返回值替换掉猜测——这个「观察」环节就是它对抗幻觉的机制，也是它必须和工具绑定在一起的原因。

## 把工具写成函数

从根本上说，工具就是字面意义上的工具。它们为 Agent 提供补充，使其能根据用户的问题生成准确且贴合上下文的回应。[LangChain 有一份详尽的工具清单](https://python.langchain.com/v0.1/docs/integrations/tools/)，可以与 Agent 集成。

InSightful 使用若干工具来增强 Agent：

- **对话检索工具**：我们把传统的[检索增强生成（RAG）](https://www.infracloud.io/blogs/retrieval-augmented-generation-using-data-with-llms/)方法转换成了一个工具，让 Agent 用起来更高效。由于我们想要的工具在 LangChain 包里并没有直接提供，本质上是我们自己写了一个。这个工具用向量存储作为检索器，从而支持相似度搜索与预测。这种集成简化了流程，让 Agent 无需执行单独的函数就能检索信息。
- **Stack Overflow 搜索工具**：我们用 [Stack Exchange API](https://api.stackexchange.com/) 开发了这个工具，使 Agent 能够检索并查询 Stack Overflow 上庞大的问答库。
- **搜索引擎工具**：[Tavily Search](https://tavily.com/) 是一款专为 LLM 定制的搜索引擎。我们通过 LangChain 的 Tavily API 集成，把 Tavily Search 作为工具供 LangChain Agent 使用。

## 把工具交给 Agent

把这些工具写成可调用函数之后，我们像这样把它们编纂成一个简单的 Python 列表：

```
tools = [retriever_tool, stack_overflow_search_tool, web_search_tool]
```

（提供给 Agent 的工具列表）

LangChain 会遍历这个列表，利用每个工具 docstring 中提供的 name 与 description 来理解它们的用途。为每个自定义工具设置 name 和 description 是强制的，因为它给 LangChain 提供了「每个函数究竟达成什么」这一上下文。

有了工具列表之后，我们在创建 Agent 时把它作为一个参数传入。这样的设置向 Agent 表明：它可以访问这些工具。当 Agent 决定使用哪个工具时，它会运行对应的函数来触发该工具。理想情况下工具会返回想要的结果，Agent 则把它当作额外的上下文来增强回答。

通过集成这些工具，InSightful 能够：

- **检索并分析对话**：识别反复出现的问题，从过往讨论中给出答案，节省时间、减少冗余。
- **进行技术问答**：借助 Stack Overflow 回答技术问题，给出快速而准确的响应。
- **开展独立调研**：为补充社区话题的信息而浏览网页，确保回答是最新且全面的。

## 串起各个环节

（InSightful 工作流示意图）

我们来逐一拆解每个组件，以及它们如何拼进整体图景：

- **文档检索**：从数据源（在我们的场景里是向量存储）中检索对话历史、技术问题与其他相关数据。
- **向量存储**：[Vector Store](https://www.infracloud.io/blogs/vector-databases-beginners-guide/) 是存放 embedding 的地方。embedding 由 [TEI](https://www.infracloud.io/blogs/developing-ai-agent-for-smart-contextual-qna/#prerequisites) 生成。
- **LLM**：[TGI](https://www.infracloud.io/blogs/developing-ai-agent-for-smart-contextual-qna/#prerequisites) 是 LLM 运行的地方，它基于检索到的数据生成响应，为用户查询提供有意义的答案。
- **工具 / 外部 API 集成**：集成用于搜索 Stack Overflow 和浏览网页的额外工具，扩展助手的能力。这些工具由各服务（Tavily 与 Stack Overflow）提供的 API 驱动。

下图示意各组件之间的关系：

{{< figure src="/images/posts/cncf/918-developing-an-ai-agent-for-smart-contextual-qa-2/02-architecture.svg" caption="InSightful 的组件连接：前端把问题交给 LangChain ReAct Agent，Agent 按需调用检索、Stack Overflow、网页搜索三类工具；对话向量由 TEI 生成并存入 Chroma，推理与生成由 TGI 上的 LLM 完成。" >}}

下面是一个用户输入查询时的处理过程示例。查询「Latest news on Kubernetes」得到这样的结果，仅对开发者可见：

（InSightful 的 Reasoning and Action 阶段）

用户在前端看到的是这样：

（Reasoning and Action 步骤的结果）

## 本地化部署（本地 Kubernetes 集群）的收益

InSightful 在多种线上技术社区中都能良好工作，例如 Slack 工作区、Reddit 帖子和 Discord 服务器。本地化部署方式带来若干优势：

- **数据安全**：本地化方案把数据保留在组织自己的基础设施之内，从而提供更强的安全性，让远程攻击者更难触及敏感信息。这种控制力对于有严格合规要求的行业尤为关键。
- **可定制**：组织可以按具体需求与合规要求定制硬件与软件配置。这使得部署更专门、更高效，而这些往往是云方案给不了的。
- **性能与低延迟**：由于基础设施在本地，数据处理与访问的耗时更短。这对实时应用或处理海量数据的场景尤其有利。
- **控制权与所有权**：对硬件、软件与数据的完全控制，意味着组织可以实施自己的安全措施与协议，而不必依赖外部提供商。

## 结论

InSightful 使用最前沿的生成式 AI，为技术社区与企业提供一个智能助手。通过追踪过去与当前的对话、访问 Stack Overflow 解答技术问题、浏览网页做补充调研，InSightful 减少了冗余、提升了信息检索的效率。这种本地化部署方式展示了：把 LLM 与专门工具集成起来，可以为企业打造出实用且强大的 AI 助手。你可以按本文的思路构建一个 AI Agent，为你的 Discord、Slack 等沟通渠道提供对话搜索与检索引擎；不过，要构建一个 AI 应用，拥有高效且可扩展的云基础设施同样关键。[AI 与 GPU 云专家](https://www.infracloud.io/build-ai-cloud/)可以帮你达成这一点。

希望这篇文章像我们期望的那样有信息量。订阅我们的每周新闻邮件，与我们保持联系。也欢迎把宝贵的反馈分享给我们，我们很乐意在 [LinkedIn](https://linkedin.com/in/aiwithshrey) 上听到你的声音！

## 参考资料

- LLM 应用开发框架 —— [LangChain 文档](https://python.langchain.com/v0.1/docs/get_started/introduction/)
- InSightful 使用的工具 —— [Tavily](https://tavily.com/)、[Stack Exchange API](https://tavily.com/)、[Chroma](https://www.trychroma.com/)
- HuggingFace 组件 —— [Text Generation Inference](https://huggingface.co/docs/text-generation-inference/en/index)、[Text Embeddings Inference](https://huggingface.co/docs/text-embeddings-inference/en/index)

---

## 总结

- **架构上的关键决定是「把 RAG 变成工具」**：传统 RAG 是一条写死的「先检索、再生成」流水线，而 InSightful 把检索器包装成工具，让 Agent 自己决定这一轮该查本地对话还是去 Stack Overflow——这才有了回退能力。
- **三件基础设施各司其职**：TGI 负责生成、TEI 负责把文本变成向量（embedding）、Chroma 负责相似度检索；三者都以独立 Service 暴露，与 Agent 代码解耦，便于单独扩容。
- **工具能否被正确调用，取决于描述而不是代码**：LangChain 靠 docstring 里的 name 与 description 做选择，所以「工具写得好」等于「描述写得准」，这一点比函数实现本身更容易被忽略。
- **ReAct 与 CoT/ToT 的区别是「有没有行动」**：CoT/ToT 在模型内部把推理组织得更充分，ReAct 则把推理接到外部世界，用真实观察替换猜测，代价是需要可用的工具与更多轮次调用。
- **本地部署不是出于情怀**：数据不出内网、可定制硬件、低延迟、完全掌控——这四条对不同行业的权重不同，选型时按自己最在意的那条来排序即可。
- 一句话概括：把「检索」从流水线里的固定一步，改成 Agent 手上的一件工具，问答系统才从「查得到」变成「知道该去哪查」。
