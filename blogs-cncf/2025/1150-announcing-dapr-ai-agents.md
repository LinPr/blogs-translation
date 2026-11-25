# 发布 Dapr AI Agents

> 原文标题：Announcing Dapr AI Agents
> 原文链接：https://www.cncf.io/blog/2025/03/12/announcing-dapr-ai-agents/
> 发布日期：2025-03-12
> 原文作者：Mark Fussell、Yaron Schneider（Dapr Maintainer 兼 STC 成员）、Roberto Rodriguez（Dapr Maintainer）

---

## 核心要点

- Dapr Agents 是构建在 Dapr 之上的 Agent 框架，把有状态的工作流编排与 Agentic AI 能力合在一起，定位是「企业可用的多 Agent 系统」。
- 单核可可靠运行上千个 Agent：Agent 底层是 Dapr virtual actor，空闲时缩到零，重新激活在 50ms 以内。
- 工作流基于 Dapr Workflow（v1.15 起 stable），每个 activity 持久化、可重试，Agent 对进程崩溃、节点扩缩、网络中断具备韧性。
- 三种多 Agent 编排策略：基于 LLM 决策、随机、RoundRobin；Agent 之间通过 pub/sub 消息总线（如 Kafka）通信。
- 内置 Prometheus 指标与 OpenTelemetry 链路，50+ 企业数据源可直接加载，切换 Postgres/MySQL/DynamoDB 不需改 Agent 代码。
- 项目源自微软安全 AI 与研究团队的 Roberto「Cyb3rWard0g」Rodriguez，前身名为 Floki。

## 导读

这篇文章是 Dapr Agents 的正式发布公告，回答的是「用 LLM 做 Agent 这件事，为什么需要一个分布式运行时」。作者的论证路径很清晰：Agentic 系统本质上是「带智能的分布式应用」，因此它需要的安全通信、有状态长生命周期对象、编排协调、平台无关性这四件事，Dapr 已经有了成熟实现。文章从第一个 `code_review_agent` 的代码写起，再逐层展开 LLM Task workflow、多 Agent workflow，最后落到「与其他框架有什么不同」以及「为什么 virtual actor 是合适的基础」。文中示例用《指环王》角色命名 Agent，可读性不错，但要注意那些代码是示意性质，直接复制运行需要先起 Kafka、Postgres 与 Dapr 控制面。

---

Dapr 项目很高兴地宣布 **Dapr Agents**——一个帮助开发者简化 AI Agent 创建的框架，这些 Agent 能够使用 LLM 进行推理、行动与协作。

今天，我们非常兴奋地发布 Dapr Agents，这是一个构建在 Dapr 之上的框架，把有状态的工作流编排与先进的 Agentic AI 能力结合起来。Dapr Agents 是构建企业级 Agent 系统的最佳方式：

- 在单个核上可靠地运行上千个 Agent
- 自动重试复杂的 Agentic 工作流，保证每个 Agent 任务都成功完成
- 在 Kubernetes 上原生部署与运维
- 支持从文档、数据库和非结构化数据直接把数据加载进 Agent
- 内置支持，让编写默认安全、默认可观测的多 Agent 系统变得容易
- 厂商中立：缓解许可证变更与知识产权侵权的风险
- 构建在 Dapr 之上——一个被各国政府和全球数千家公司使用、覆盖可观测性、安全性与大规模韧性的可信企业级框架

## 构建你的第一个 Dapr AI Agent

在 Dapr Agent 框架里，Agent 是由大语言模型（LLM）驱动的自治实体，LLM 充当它们的推理引擎。这些 Agent 用 LLM 的知识处理信息、用自然语言推理，并通过工具（tools）与其环境动态交互——工具是 Agent 可以调用的外部能力，用来执行超出其内置知识与推理范围的行动。工具让 Agent 能完成现实世界的任务、获取新信息，并根据反馈调整推理。

在下面的 Python 代码中，我们创建了一个 *code_review_agent*，它能访问两个工具：*get_pr_code* 和 *perform_review*，这两个工具会访问 GitHub API 拉取代码，并把它交给 LLM 做审查。工具让 Agent 能够为任务识别合适的工具、格式化必要的参数，并独立地执行这些工具。结果随后被送回 LLM 继续处理。通过给函数加上 *@tool* 装饰器并可选择地指定参数 schema，你就把它们变成了可在工作流中动态调用的 Agent 工具。

创建 Agent 时，你可以指定 *name*、*role*、*goal*、*instructions* 等属性，并为其分配工具。这让你的 Agent 拥有清晰的目的，以及与所处环境交互的能力。

```python
import logging
import asyncio
import requests
from dotenv import load_dotenv

from dapr_agents.llm.dapr import DaprChatClient
from dapr_agents import AssistantAgent, tool

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)


@tool
def get_pr_code(repository: str, pr: str) -> str:
    """Get the code for a given PR"""
    response = requests.get(f"https://api.github.com/repos/{repository}/pulls/{pr}/files")
    files = response.json()
    code = {file["filename"]: requests.get(file["raw_url"]).text for file in files}
    return code


@tool
def perform_review(code: str) -> str:
    """Review code"""
    response = DaprChatClient().generate(f"Review the following code: {code}")
    return response.get_content()


# Define Code Review Agent
code_review_agent = AssistantAgent(
    name="CodeReviewAgent",
    role="Review PRs",
    instructions=["Review code in a pull request, then return comments and/or suggestions"],
    tools=[get_pr_code, perform_review],
    message_bus_name="messagepubsub",
    state_store_name="workflowstatestore",
    agents_registry_store_name="agentstatestore",
    service_port=8001,
)

# Start Agent Workflow Service
await code_review_agent.start()
```

我们可以用下面这个任务启动 Agentic 工作流：

```python
workflow_url = "http://localhost:8001/RunWorkflow"
task_payload = {"task": "Review PR https://github.com/dapr/dapr/pull/1234"}
requests.post(workflow_url, json=task_payload)
```

Dapr Agents 保证 Agentic 工作流中执行的所有 activity 都会跑到完成。Agent 对进程崩溃、节点扩缩和网络中断完全具备韧性。Dapr 可以在 Kubernetes 集群或裸 VM 上，把上千个 Agent 透明地分布到各个 Pod 与节点上。

下图是这套框架的分层结构：

{{< figure src="/images/posts/cncf/1150-announcing-dapr-ai-agents/01-agent-layers.svg"
    caption="Dapr Agents 的分层：业务侧只写 Agent 角色与工具，持久化、并发与容错由 Dapr Workflow、virtual actor 与 state store 承担。" >}}

## 构建 LLM 任务工作流

基于 LLM 的任务工作流（Task Workflows）让开发者设计逐步执行的工作流，由 LLM 在指定的阶段提供推理与决策。这类工作流是确定性的、结构化的，能够按特定顺序执行任务，通常由 Python 函数定义。这种做法不依赖事件驱动系统或 pub/sub 消息，而是专注于在需要时借助 LLM 推理来定义与编排任务。对于需要预定义任务流、又想增强语言模型洞察的场景，这是理想选择。

Dapr Agents 引入了 *tasks* 的概念，它简化了工作流的定义与管理，同时增加了工具集成与 LLM 驱动推理等特性。Task 构建在工作流 activity 的概念之上，并带来了额外灵活性，包括用 Python 函数签名来定义它们，使其易于编写。

我们看一个例子。

```python
from dapr_agents.workflow import WorkflowApp, workflow, task
from dapr_agents.types import DaprWorkflowContext
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# Define Workflow logic
@workflow(name='mytrip_workflow')
def plan_trip(ctx: DaprWorkflowContext, locations: list) -> str:
    # This workflow is composed of two tasks
    # Each task is durable and can be retried
    forecast = yield ctx.call_activity(determine_forecast, input=(locations[0]))
    trip_details = yield ctx.call_activity(create_itinerary, input=(forecast))
    return trip_details


@task(description="Get the weather forecast for the next 5 days in {location}")
def determine_forecast(location: str) -> str:
    pass


@task(description="For each of the days, create an indoor and outdoor itinerary based on the weather {forecast} saying what the weather is like for each day")
def create_itinerary(forecast: str) -> str:
    pass


wfapp = WorkflowApp()
results = wfapp.run_and_monitor_workflow(
    workflow="mytrip_workflow",
    input=(["Gotham"])
)
print(f" Your itinerary is: {results}")
```

在上面的代码中，*plan_trip* 工作流按顺序调用两个任务。`task` 装饰器允许你提供 `description` 参数，它充当默认 LLM 推理客户端的提示词。你可以用函数参数把变量传进提示词，从而在发送到文本生成端点之前动态格式化提示词——本例中是 *location* 和 *forecast* 两个变量。这个工作流让实现 [*Dapr Task chaining 模式*](https://docs.dapr.io/developing-applications/building-blocks/workflow/workflow-patterns/#task-chaining)变得简单，与前面的 Agent 示例类似，但更灵活，并且享有 Dapr 工作流的全部好处——为跨分布式系统管理长时间运行的流程与交互提供一套框架。

## 多 Agent 工作流

最后，我们看看用 Dapr Agents 构建多 Agent 工作流有多容易。

Agent 需要作为自治实体运行，动态响应事件，从而实现与工作流协同的实时交互与协作。这些事件驱动的 Agentic 工作流利用了 Dapr 的 pub/sub 消息系统。这让 Agent 能够通信、共享任务，并对环境触发的事件进行推理。

为做到这一点，你要创建一个 Agentic 工作流服务，它在底层使用 [Dapr Workflow](https://docs.dapr.io/developing-applications/building-blocks/workflow/workflow-patterns/) 来编排 Agent 之间的通信。这样你就可以向 Agent 发送消息触发它们参与，并监控共享消息总线来监听所有传递中的消息。

这支持多种复杂、能自我推理的 Agentic 工作流，包括：

- **基于 LLM**：利用 LLM，根据任务的内容与上下文以及聊天历史来决定触发哪个 Agent。在这里你可以在不同的 LLM 之间切换，例如 OpenAI、Anthropic、AWS Bedrock 等。
- **随机**：把任务随机分发给 Agent，确保每个任务参与的 Agent 集合是非确定性的。
- **RoundRobin**：按固定顺序轮转 Agent，确保每个 Agent 都有平等参与任务的机会。

下面是一个定义多 Agent 系统的示例。

```python
# Define Agent #1
hobbit_service = AssistantAgent(
    role="Hobbit",
    name="Frodo",
    goal="Carry the One Ring to Mount Doom, resisting its corruptive power while navigating danger and uncertainty.",
    instructions=[
        "Speak with humility, determination, and a growing sense of resolve.",
        "Endure hardships and temptations, staying true to the mission even when faced with doubt."
    ],
    message_bus_name="kafka",
    state_store_name="postgres",
    agents_registry_store_name="postgres",
    service_port=8001,
    daprGrpcPort=50001
)

# Define Agent #2
elf_service = AssistantAgent(
    role="Elf",
    name="Legolas",
    goal="Act as a scout, marksman, and protector, using keen senses and deadly accuracy to ensure the success of the journey.",
    instructions=[
        "Speak with grace, wisdom, and keen observation.",
        "Be swift, silent, and precise, moving effortlessly across any terrain."
    ],
    message_bus_name="kafka",
    state_store_name="postgres",
    agents_registry_store_name="postgres",
    service_port=8002,
    daprGrpcPort=50002
)

await hobbit_service.start()
await elf_service.start()
```

在这个例子里，我们定义了两个 Agent，它们的任务是把至尊魔戒送到魔多。`AssistantAgent` 负责把 Agent 连接到下层消息代理与数据库，这里是 Kafka 和 Postgres。

现在我们可以创建一个 LLMOrchestrator 服务，把所有 Agent 串起来：

```python
workflow_service = LLMOrchestrator(
    name="LLMOrchestrator",
    message_bus_name="kafka",
    state_store_name="postgres",
    agents_registry_store_name="postgres",
    service_port=8003,
    daprGrpcPort=50003)

await workflow_service.start()
```

剩下的就只有提出那个史诗级问题并启动 Agentic 工作流：

```python
workflow_url = "http://localhost:8003/RunWorkflow"
task_payload = {"task": "How to get to Mordor?"}
requests.post(workflow_url, json=task_payload)
```

## 编排与协同结合才能取得最佳效果

Dapr Agents 同时支持确定性工作流与事件驱动交互。它构建在 Dapr Workflows 之上，而 Dapr Workflows 在底层利用 Dapr 的 virtual actor，因此 Agent 是自包含的有状态实体，按顺序处理消息，从根上消除了并发问题。与此同时，Dapr Workflows 提供持久、长时间运行的执行能力，把 Agent 行为从简单任务编排到复杂协调模式，并在失败时保证韧性与恢复。

总结来说，Dapr Agents 框架把 Dapr 的服务调用、事件驱动 pub/sub 消息与基于工作流的编排无缝集成，并借助 virtual actor 的可扩展性与状态管理能力，实现有韧性、可自适应的 Agent 交互。

> 💡 **译注**：这里「协同（choreography）与编排（orchestration）结合」是全文的技术核心。纯编排的问题是拓扑写死在流程里，加一个 Agent 就要改图；纯协同的问题是没人知道全局进度，出错后难以定位。Dapr Agents 的做法是用 workflow 做骨架保证可恢复，用 pub/sub 做补充让 Agent 能自主响应事件——代价是你必须接受「流程的下一步不完全可预测」，这也是为什么作者把 LLM 决策、随机、RoundRobin 三种策略并列：可预测性越高的策略，调试越容易；可预测性越低的策略，越接近真正的自治。

## 底层机制

如今涌现出很多用于开发 Agentic AI 应用的框架。然而，「Agentic 系统」只不过是「带智能的分布式应用」的另一个行业术语。根据应用复杂度的不同，一个框架需要具备一些关键能力：

1. **安全可靠的通信。** 这意味着 Agent 能相互发现、通过安全通道通信，并在失败时重试调用。你还需要不同的通信模式，例如请求/应答式 API 调用或异步消息。
2. **有状态、长时间运行的「对象」或 Agent**，把数据（称为记忆，memory）与作用于数据的操作（方法）封装在一起。**Dapr 的 virtual actor 恰恰就是这个，它是 Agentic 工作流的基础，负责把推理逻辑与工作流 activity 的执行抽象为 task。** 这让 Agent 在资源消耗上极其轻量，能借助普通算力资源实现快速激活与高可扩展性（可扩展到数百万）。它们在不需要时缩容到零，并在 50ms 内恢复。
3. **编排与协调。** 尽管有各种关于多 Agent 协调的讨论，这件事与任何经典工作流引擎并无不同——后者本质是一个状态机。区别在于，过去只有过程代码或人工输入能影响工作流步骤，而现在我们可以引入 LLM 来对流程做决策。Dapr 对开发者友好的代码优先工作流——在最新的 v1.15 版本中已 stable——非常适合 Agent 协调，并利用 Dapr actor 实现持久执行。
4. **基础设施与平台无关，并具备生产级可观测性。** Dapr 从一开始就被设计成以云中立的方式与任何基础设施服务集成，这也是它的 API 被广泛采用的主要驱动力。

基于这些要求，我们来看看 Dapr Agents 为构建 Agentic AI 应用的开发者提供了哪些收益：

**适合企业使用的 AI Agent：** Dapr Agents 通过提供确定性步骤的工作流，极大简化了所有 Agentic 模式的开发与执行。它们保证可靠性与规模，并为持久、长时间运行、业务关键的操作而构建。Dapr Agents 能与任何既有软件并行运行，既可以跑在云上，也可以跑在本地。

**加速开发**：让开发者用高效的事件驱动架构构建对失败有韧性的 Agentic 应用。这缩短了上市时间，也降低了 AI 工作负载生产部署的风险。Dapr Agents 包含结构化输出、多种 LLM 提供方集成、Agentic 工具选择、上下文记忆、提示词灵活性等特性。

**成本可控的 AI 采用**：Dapr Agents 的「缩容到零」设计把计算成本与基础设施需求降到最低，让 AI Agent 的采用变得负担得起。Agent 在底层表示为 virtual actor，用户可以按需在一台单核机器上运行上千个 Agent，启动时间在数十毫秒量级。

**以数据为中心**：Dapr 可以安全地连接 50+ 企业数据源，并从 Agent 任务中高效加载结构化与非结构化数据。Dapr Agents 让你可以从 PDF 提取这类基础场景起步，再以极少的代码改动扩展到从 SQL 与 NoSQL 数据库加载大量数据。

**厂商中立**：作为 CNCF 旗下厂商中立的框架，Dapr Agents 消除了厂商锁定、诉讼或知识产权侵权的风险，为组织提供灵活性与安心。

## Dapr Agents 与其他框架的区别

首先，Dapr Agents 构建在 **Dapr 功能完整的工作流引擎**之上。许多其他 Agent 与 LLM 框架使用自研的工作流系统，这些系统在生产用例上并不可靠。Dapr Agents 使用经过验证的 Dapr 工作流系统，它天生就是为处理失败、重试与扩缩而设计的。这让你从一开始就拥有健壮且深度集成的工作流能力。

另一个重要区别是 **Dapr Agents 处理基础设施的方式**。它用 Dapr 一致的编程模型抽象了与数据库和消息代理的集成。这意味着你可以在 Postgres、MySQL、AWS DynamoDB 以及其他十几个数据库之间轻松切换，而不必重写 Agent 代码。此外，Dapr Agents 与 Kubernetes 环境无缝集成，在本地或 VM 上运行得同样好。

如前所述，Dapr Agents 是**为多 Agent 交互而设计**的，Agent 之间通过消息代理通信。这支持协作式工作流，让承担不同角色的 Agent 共享上下文。虽然其他框架也提供多 Agent 模式，但它们并不总能与分布式消息驱动架构集成，导致通信可靠性下降，并在大型多 Agent 部署中丢失上下文。

Dapr Agents **开箱提供指标与链路追踪**，分别支持 Prometheus 与 OpenTelemetry 格式。

最后，Dapr Agents 支持**事件驱动与非确定性执行**。这意味着下一个响应的是哪个 Agent 可以由 LLM 动态决定，从而实现自主、可演化的流程。

## Dapr Agents 的起源

Dapr Agents 最初由 [Roberto「Cyb3rWard0g」Rodriguez](https://github.com/Cyb3rWard0g) 开发，他是微软安全 AI 与研究组织的成员。没有他的杰出贡献，这一切都不可能实现。Roberto 在微软做 Agentic Systems 研究时开发了 Dapr Agents（原名 Floki），探索 Agentic AI 在自主防御与保护方面的应用。他好奇的是，如何使用经过验证的生产级技术来构建可靠、可扩展的自主系统。我们很高兴欢迎 Roberto 成为 Dapr Agents 的维护者。

## 如何开始使用 Dapr Agents

了解 Dapr Agents 最好的方式就是动手写点代码，你可以在仓库 <https://github.com/dapr/dapr-agents> 里找到很多示例。先读文档里的概览，然后跟着那个 GitHub 仓库里的 [Quickstarts](https://github.com/dapr/dapr-agents/tree/main/quickstarts) 一步步做。

试起来，并加入 [Dapr Discord](https://discord.com/invite/dapr-778680217417809931) 频道上活跃的社区。

## 征集协作

我们呼吁每一家有兴趣推进厂商中立 AI 软件的公司或个人与我们协作，让全世界的开发者受益。

## 总结

- **把 Agent 当分布式应用来建**：作者的核心论点是 Agentic 系统不是新物种，它需要的通信、状态、编排、可观测性，分布式系统早就解决过一遍。Dapr Agents 的差异化来自「复用 Dapr 已有的这套」，而不是重新造一个 Agent 运行时。
- **virtual actor 是这里的效率来源**：单线程顺序处理消息消除了并发竞争，空闲缩容到零、50ms 内激活让「上千个 Agent 跑在单核上」成为可能。这也意味着 Agent 的状态必须外置到 state store，进程本身是无状态的。
- **三种编排策略对应三个可靠性档位**：LLM 决策最灵活但最难复现，随机适合探索，RoundRobin 最容易调试。生产上更常见的组合是「确定性 workflow 骨架 + LLM 在特定节点做决策」，而不是全流程交给 LLM。
- **差异化的两点**：一是工作流引擎不是自研的（v1.15 起 stable 的 Dapr Workflow），二是基础设施抽象让换数据库不改 Agent 代码。这两点对需要长期运维的企业比新特性更重要。
- **需要注意的边界**：文中的示例是示意性的，实际运行需要先准备 Kafka、Postgres 与 Dapr 控制面；「单核上千 Agent」说的是空闲态的资源占用，真正跑满推理时瓶颈在 LLM 端点而不是 Agent 运行时。
