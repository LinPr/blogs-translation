# 开发一个能理解上下文的智能问答 Agent

> 原文标题：Developing an AI agent for smart contextual Q&A
> 原文链接：https://www.cncf.io/blog/2024/08/19/developing-an-ai-agent-for-smart-contextual-qa/
> 发布日期：2024-08-19
> 原文作者：Shreyas Mocherla（InfraCloud Technologies 产品工程实习生）

---

## 核心要点

- 技术社区的老问题是**重复提问**：新成员问的问题往往早已被回答过，而历史对话散落在 Slack、Reddit、Discord 里检索不到。
- InSightful 是一个 **ReAct（Reasoning and Action）Agent**，接了三个工具：对话检索（RAG）、Stack Overflow 搜索（Stack Exchange API）、网页搜索（Tavily）。
- 三个工具构成**兜底链条**：某个信息源找不到答案时，Agent 还能换下一个，这是单轮 RAG 应用做不到的。
- ReAct 与 CoT / ToT 的本质区别是**能对环境采取行动**并观察结果，而后者只是纯推理、无法从行动后果中学习。
- 运行栈是三个独立的 Kubernetes Service：**TGI**（文本生成）、**TEI**（文本嵌入）、**Chroma**（向量库），全部自托管。
- 自托管的价值主张是数据不出域、可定制硬件、低延迟、完全掌控；代价是必须有 GPU 和多节点集群。

## 导读

这篇文章讲的是一个很具体的问题：怎么让「社区里已经有人回答过的那些问题」不再被重复问一遍。作者的解法是搭一个 ReAct Agent，把历史对话做成向量检索工具，再挂上 Stack Overflow 搜索和网页搜索作为补充信息源——当某个来源查不到时，Agent 会自己换下一个。文章依次讲了 Agent 的基本原理、ReAct 与 CoT / ToT 的区别、三个工具怎么用 LangChain 封装成函数，以及整套东西怎么跑在本地 Kubernetes 上（TGI + TEI + Chroma 三个 Service）。如果你只想读一半，读「创建工具」和「ReAct 介绍」两节即可：前者解释了「把 RAG 包成工具」这个很实用的思路，后者解释了 Agent 与提示词工程的边界。文中引用的截图均为原图，未包含在本译文内。

---

疫情加速了线上技术社区的成长。每天都有新成员加入，要跟上过去的对话变得越来越难。新人常常会问一些早已被回答过的问题，造成重复和冗余。为了解决这个问题，我们构建了一个智能助手：它能追踪过去的对话、去 Stack Overflow 搜索技术帮助，还能浏览网页找相关信息。

InSightful 是一个 ReAct（Reasoning and Action，推理与行动）Agent，可以访问多个工具，例如网页搜索器和上下文检索器，以完成给定的任务。在我们的场景里，这个任务就是问答应用。随着文章推进，我们会深入剖析这个应用的工作原理。读到最后，你就能理解 Agent 是怎么工作的，以及如何开发自己的 Agent。这类 Agent 高度可定制，在挑选用例上给了你很大的灵活度。

## InSightful 演示：看看 InSightful 能做什么

InSightful 的定位是一个 AI Agent：它能智能地从工作区检索对话、在 Stack Overflow 上按给定上下文搜索，并且在另外两处都找不到所需信息时浏览网页。这样就保证了当中间响应（thought 与 observation）与用户的问题不匹配时，InSightful 还有一层兜底网可以依靠。我们来看看这样的应用该怎么开发。

### 前置条件

- 一个支持 GPU 的 Kubernetes 集群，**或者**一台装了 Docker 的支持 GPU 的机器
- 一个 [HuggingFace 账号及有效的 API key](https://huggingface.co/settings/tokens)
- 三个 Service：
  - TGI —— [Text Generation Inference](https://artifacthub.io/packages/helm/infracloud-charts/text-generation-inference)
  - TEI —— [Text Embeddings Inference](https://artifacthub.io/packages/helm/infracloud-charts/text-embeddings-inference)
  - 向量库 —— [Chroma DB](https://artifacthub.io/packages/helm/infracloud-charts/chromadb)

*注意：本教程假设开发者有 Docker 使用经验，并理解如何恰当使用它。如果使用 Kubernetes，本教程假设你有一个多节点的 GPU 集群。*

演示中我们会用一个现成的 HuggingFace 数据集，内容是工作场所中的对话，用来模拟真实环境。该数据集模仿了技术社区（如 Slack 工作区、Reddit 帖、Discord 服务器）里同事之间的真实交流。下载数据集不需要额外步骤，它已经包含在 Python 代码里了。

### 环境搭建

在我们的环境里，使用的是一套已经完成预置、完全配置好、可运行 AI 负载的 Kubernetes 集群。

如果你的情况不是这样，那就单独在一台支持 GPU 的机器上运行 ai-stack。如果你的机器没有 GPU，推理会极其缓慢，不建议这样做。

```
$ kubectl get svc -n ai-stack

NAME       TYPE           CLUSTER-IP      EXTERNAL-IP     PORT(S)          AGE
tei        LoadBalancer   10.233.22.94    192.168.0.203   80:32215/TCP     21h
tgi        LoadBalancer   10.233.50.250   192.168.0.202   80:31963/TCP     21h
vectordb   LoadBalancer   10.233.27.106   192.168.0.201   8000:30992/TCP   21h
```

[（用我们的 AI stack chart 部署的 Kubernetes Service）](https://artifacthub.io/packages/helm/infracloud-charts/ai-stack)

每个 Service 都部署并运行起来之后，我们就可以通过各自的 IP 和端口收发数据了。接下来克隆仓库，按 [InSightful README](https://github.com/infracloudio/insightful) 里的步骤操作。

如果 README 的步骤都顺利完成，一切正常的话，你的浏览器里应该会出现这个页面：

（InSightful 落地页）

> 💡 **译注**：为什么这里强调「三个独立的 Service」而不是塞进一个镜像？因为它们对资源的需求完全不同。TGI 是 GPU 密集型、显存占用固定且启动慢（加载权重要几十秒），TEI 是 embedding 专用的小模型、可以多副本横向扩，Chroma 则是 CPU + 磁盘的存储服务。拆开之后各自独立扩缩容，TGI 的 Pod 重启不会带走向量索引，也不会出现「一个容器里塞了三种负载、谁也调度不进去」的窘境。这也是本地 AI 栈和传统 Web 应用在部署形态上最大的差别：**模型是资源大户，必须单独调度**。

### InSightful 实战

现在我们来看看 InSightful 的实际表现——向它提一个问题。你可以根据自己需要的信息，问不同类型的问题。

- **对话分析**：InSightful 能分析技术社区里正在讨论的话题并给出洞察。比如，如果大家在频繁讨论某个编程语言，它能把这个点标出来。

（InSightful 捕捉 Slack 对话中的细节）

- **社区健康度分析**：InSightful 能评估一个技术社区的参与度、情绪和整体健康度，能显示大家对某些话题总体是正面还是负面。

（InSightful 分析情绪与社区整体健康度）

- **搜索 Stack Overflow**：InSightful 能在 Stack Overflow 上搜索相关问题和答案，为常见问题提供即时解决方案，帮用户省时间。

（InSightful 回答一个技术问题）

- **浏览网页**：InSightful 能进行网页搜索，收集社区话题的相关信息，提供最新的知识。

（InSightful 基于网页搜索结果给出回答）

现在我们知道了 InSightful 能做什么，接下来理解它是什么、如何工作。前面提过，InSightful 由一个 AI Agent 驱动，所以先从 Agent 讲起。

## Agent：简要介绍

ChatGPT 发布后很快流行起来，[仅仅 5 天用户数就突破了 100 万](https://www.reuters.com/technology/chatgpt-sets-record-fastest-growing-user-base-analyst-note-2023-02-01/)。自然语言处理（NLP）已经存在很久了，但 ChatGPT 把语言模型变成了大语言模型（LLM），把它推向了另一个层级。

然而，LLM 虽然是很强大的语言模型，却像鹦鹉——它们重复听到的东西，并没有真正的理解。要让它们更适用于具体任务和问题，我们必须做微调、提供详细的提示词，并设置护栏（guard rail），让它们的回应更贴合用户需求。开发 Agent 正是利用了其中一些手段，使 Agent 能够推理并据此行动。有了工具集，Agent 就能对环境执行动作，这是普通的基座 LLM 做不到的。Agent 集成了这些额外的工具与框架，使它们能够执行特定任务、做出决策，并与环境动态交互。

为简单起见、也为限制 InSightful 演示的范围，我们只讨论为了让 LLM 适配自身用例而采用的那些技术。我们把 LLM 与网页搜索、上下文检索工具集成在一起，并提供了一段定义良好的提示词。提示词与工具可达性的结合，才让我们的 Agent 活了起来。有一点值得注意：我们并不一定非要创建 Agent 才能使用工具，也可以直接给兼容的 LLM 提供工具。我们说「兼容的 LLM」，是因为并非所有 LLM 都支持工具调用（tool-calling）。不过，借助 [LangChain](https://github.com/langchain-ai/langchain)，任何 LLM 都可以用来开发 Agent，达到与支持工具调用的 LLM 相同的效果。归根结底，在 LangChain agent 中，LLM 只负责推理，以及访问一组给定的工具。

我们很谨慎地给 Agent 写提示词，并经过多轮迭代打磨，让它几乎万无一失。提示词让 Agent 在完成任务时可靠得多，并且在生成最终响应时始终遵循某种结构。

在 InSightful 中，我们采用了 ReAct（Reasoning and Action）Agent 的方案——这类 Agent 能对任务进行推理、制定行动计划来指导自己的行为，最终在充分自省之后给出响应。把工具纳入 Agent，使它能够形成有效的响应。

[（ReAct Agent 的幕后）](https://betterprogramming.pub/make-langchain-agent-actually-works-with-local-llms-vicuna-wizardlm-etc-da42b6b1a97)

从这张图可以理解到：手头的任务就是用户提出的问题，而环境由工具的描述提供。工具的描述为 Agent 提供了简洁的上下文，让它判断某个工具对当前任务是否有用。「Thought-Action-Observation」这个循环会重复既定的次数，直到得到一个令人满意的 observation 为止。

{{< figure src="/images/posts/cncf/899-developing-an-ai-agent-for-smart-contextual-qa/01-react-loop.svg"
    caption="ReAct 的循环结构：Thought 选工具、Action 调用工具、Observation 读结果，不满意就带着新观察重新进入下一轮，直到结果可接受。" >}}

除了 ReAct，还有别的方案，它们是线性的而非 ReAct 那样的循环式，例如 Chain-of-Thought（CoT）和 Tree-of-Thought（ToT）。但这些替代方案不支持动作，也无法从动作对环境造成的结果中学习。它们纯粹是推理驱动的方案。

## 把工具写成函数

从根本上说，工具就是它们听起来的样子。它们辅助 Agent 针对用户的问题生成准确、贴合上下文的响应。[LangChain 有一份很全的这类工具清单](https://python.langchain.com/v0.1/docs/integrations/tools/)，可以与 Agent 集成。

InSightful 使用了几个工具来增强 Agent 的能力：

- **对话检索工具**：我们把传统的[检索增强生成（RAG）](https://www.infracloud.io/blogs/retrieval-augmented-generation-using-data-with-llms/)方案改造成了一个工具，使它对 Agent 而言更高效。由于我们想要的工具在 LangChain 包里并没有直接提供，实际上我们自己写了一个。这个工具用向量库作为检索器，从而支持相似度搜索与预测。这种集成方式让流程更顺畅，Agent 无需执行单独的函数就能检索信息。
- **Stack Overflow 搜索工具**：我们基于 [Stack Exchange API](https://api.stackexchange.com/) 开发了这个工具，使 Agent 能够搜索并查询 Stack Overflow 上庞大的问答库。
- **搜索引擎工具**：[Tavily Search](https://tavily.com/) 是一个专门为 LLM 定制的搜索引擎。我们使用 LangChain 的 Tavily API 集成，从而把 Tavily Search 作为工具提供给 LangChain agent 使用。

{{< figure src="/images/posts/cncf/899-developing-an-ai-agent-for-smart-contextual-qa/02-agent-tools.svg"
    caption="三个工具的覆盖面：对话检索靠 TEI + Chroma 做相似度匹配，另外两个直接打外部 API；Agent 的能力边界基本等于「它手上有哪些工具」。" >}}

## 把工具交给 Agent

把这些工具写成可调用函数之后，我们把它们组装成一个简单的 Python 列表：

```
tools = [retriever_tool, stack_overflow_search_tool, web_search_tool]
```

（提供给 Agent 的工具列表）

LangChain 会遍历这个列表，用每个工具 docstring 里提供的名称和描述来理解它们的用途。为每个自定义工具设置名称和描述是强制要求，因为这为 LangChain 提供了每个函数达成什么目标的上下文。

一旦有了工具列表，我们就在创建 Agent 时把它作为参数传入。这个设置告诉 Agent：它可以使用这些工具。当 Agent 判断该用哪个工具时，它就会运行对应的函数来触发该工具。理想情况下，工具返回期望的结果，Agent 就把这些结果作为额外上下文来增强自己的响应。

通过集成这些工具，InSightful 能够：

- **检索并分析对话**：识别反复出现的问题，并从过去的讨论中给出答案，节省时间、减少冗余。
- **参与技术问答**：借助 Stack Overflow 回答技术问题，给出快速而准确的响应。
- **开展独立调研**：为社区话题浏览网页寻找补充信息，确保回答最新且全面。

## 把各环节串起来

（InSightful 工作流示意图）

我们来拆解每个组件，以及它们如何拼进整体图景：

- **文档检索（Document Retrieval）**：从数据源（在我们的场景里是向量库）检索对话历史、技术问题和其他相关数据。
- **向量存储（Vector Storage）**：[Vector Store](https://www.infracloud.io/blogs/vector-databases-beginners-guide/) 是存放 embedding 的地方，这些 embedding 由 [TEI](https://www.infracloud.io/blogs/developing-ai-agent-for-smart-contextual-qna/#prerequisites) 生成。
- **LLM**：[TGI](https://www.infracloud.io/blogs/developing-ai-agent-for-smart-contextual-qna/#prerequisites) 是 LLM 运行的地方，它基于检索到的数据生成响应，为用户查询提供有意义的答案。
- **工具 / 外部 API 集成**：集成额外工具用于搜索 Stack Overflow 和浏览网页，扩展助手的能力。这些工具由各服务（Tavily 和 Stack Overflow）提供的 API 驱动。

下面是一个用户输入查询时流程的例子。查询「关于 Kubernetes 的最新消息」会得到这样的结果，仅对开发者可见：

（InSightful 的推理与行动阶段）

而用户在前端看到的是：

（推理与行动步骤的结果）

## 本地化方案（本地 Kubernetes 集群）的好处

InSightful 在各类线上技术社区都运行良好，例如 Slack 工作区、Reddit 帖和 Discord 服务器。本地化（on-premise）方案有几个优势：

- **数据安全**：本地化方案把数据保留在组织自己的基础设施之内，从而提供更强的安全性，让远程攻击者更难得手。对于有严格合规要求的行业，这种掌控程度尤为关键。
- **可定制性**：组织可以定制硬件与软件配置，以满足特定需求和合规要求，从而实现云方案可能提供不了的高度专门化、高效率的部署。
- **性能与低延迟**：由于基础设施是本地部署的，数据处理与访问速度更快。这对实时应用或处理大数据的应用尤其有利。
- **控制权与所有权**：对硬件、软件和数据的完全掌控，确保组织可以实施自己的安全措施与协议，而不必依赖外部供应商。

## 结论

InSightful 用最前沿的生成式 AI，为技术社区和企业提供了一个智能助手。通过追踪过去与当前的对话、访问 Stack Overflow 寻找技术答案、浏览网页做补充调研，InSightful 减少了冗余，提升了信息检索的效率。这种本地化方案展示了把 LLM 与专门工具集成起来，如何为企业打造出一个实用而强大的 AI 助手。你可以按照本文的思路，为自己的 Discord、Slack 等沟通渠道构建一个 AI Agent，用它驱动对话搜索与检索引擎。不过，要构建一个 AI 应用，拥有高效且可扩展的云基础设施至关重要。[AI 与 GPU 云专家](https://www.infracloud.io/build-ai-cloud/)可以帮你做到这一点。

希望这篇文章和我们期望的一样有信息量。订阅我们的每周简报以保持联系，欢迎分享你的宝贵反馈，我们也期待在 [LinkedIn](https://linkedin.com/in/aiwithshrey) 上听到你的声音！

## 参考资料

- LLM 应用开发框架 —— [LangChain 文档](https://python.langchain.com/v0.1/docs/get_started/introduction/)
- InSightful 使用的工具 —— [Tavily](https://tavily.com/)、[Stack Exchange API](https://tavily.com/)、[Chroma](https://www.trychroma.com/)
- HuggingFace 组件 —— [Text Generation Inference](https://huggingface.co/docs/text-generation-inference/en/index)、[Text Embeddings Inference](https://huggingface.co/docs/text-embeddings-inference/en/index)

## 总结

- **Agent 与「调一次 RAG」的差别在于循环。** 单轮 RAG 一次检索定生死；ReAct 把检索、搜索、浏览都变成工具，由 LLM 决定调哪个、看结果、再决定下一步，这样可以连续试错直到答案能站住。
- **把 RAG 包成工具是个低成本高回报的重构。** 原来需要在业务代码里先检索再拼提示词，现在只需在工具列表里注册，Agent 自己决定何时调用——少了一层编排代码，也让「跳过检索直接用网页搜索」成为可能。
- **工具的描述就是 Agent 的 API 文档。** LangChain 靠 docstring 里的名称与描述来选工具，描述写得含糊，Agent 就会选错；这部分提示词工程比模型本身更值得投入。
- **自托管是取舍，不是免费收益。** 数据不出域、延迟低、可控性高，代价是必须有一台（或多台）GPU 机器，以及图里那三个 Service 的运维成本；如果数据敏感性不高，全托管的 API 反而更省事。
- **文章回避的部分：提示词长什么样。** 作者说「迭代了多轮、几乎万无一失」，但没有给出提示词本身，也没有给出「循环最多几轮」的具体配置——这两个参数恰恰决定 Agent 会不会陷入空转或者反复烧 token。
- **一句话概括：** LLM 负责推理，工具负责获取事实，ReAct 循环负责在两者之间来回试错；把这三件事拆清楚，你就能自己搭一个出来。