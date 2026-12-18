# 超越 AI 聊天回复：我们如何构建一个驱动 Grafana 的 agentic 系统

> 原文标题：Going beyond AI chat response: How we're building an agentic system to drive Grafana
> 原文链接：https://grafana.com/blog/going-beyond-ai-chat-response-how-were-building-an-agentic-system-to-drive-grafana/
> 发布日期：2025-07-01

---


## 核心要点

- 把 API 响应预处理成更自然、语义更丰富的句子，可以把 token 用量降低最多 4 倍，从而降低成本、减少延迟，并实际提升 LLM 的表现
- 2. 减少 token 噪声：API 常返回 JSON 之类的结构化数据
- 1. 调用 list_datasources 工具，看看你的 Grafana 实例里有什么可用
- 2. 调用 list_prometheus_metric_names 工具，分析你的应用暴露了哪些指标
- 3. 调用工具查看这些指标的 label，理解它们的结构

## 导读

展望 AI 在 Grafana 未来能扮演的角色，我们希望超越当下 LLM 世界里占主导的简单聊天回复，进入 *agentic*（智能体式）系统——能理解、推理并代表你行动的 AI。（全文分 5 个小节展开。）

---

终极目标是让你用自然语言就能轻松在 Grafana 里把事情做完——无论你是资深 SRE 还是新入行的开发者。在 AI 世界里，我们把这称为从 *chat completion*（聊天补全）走向 *task completion*（任务完成）。不只是跟进信息并对其做出反应，而是真正有一种"有任务替你完成了"的体验。

本文会回顾最近在 GrafanaCON 2025 上分享的这条路径上的关键步骤——从教 LLM "说" Grafana 语言，到由此解锁的强大 agentic 工作流。

## 从简单聊天到"会说" Grafana

第一代 LLM 给开发者提供了一种访问互联网语境的方式——尽管它只是互联网的静态快照，通过单次 API 调用以自然语言访问。这很有用，因为我们可以给 LLM 喂一些预定义的上下文与指令，拿回一个自然的回答。

这已经在 Grafana 生态中催生了一些新体验，例如 [Flame graph AI](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/flamegraph-ai/?pg=blog&plcmt=body-txt)：你给 LLM 一张火焰图，它给你一段人类可读的性能瓶颈解释。这是"单一动作 → 单一结果"。它的优势是在非常特定的环境里表现出色，但出了那个环境就不太行。

它还有另一个限制：那个 LLM 了解互联网，但它不了解你的世界。它看不到你的 dashboard、查不了你的数据源，当然也说不清你哪个服务此刻正在出事。

所以，我们必须教 LLM "说" Grafana 的语言。

解锁这件事的关键技术基于 [Model Context Protocol](https://docs.anthropic.com/claude/docs/tool-use#model-context-protocol)（MCP）与 tool calling。这让 LLM 不仅能生成文本，还能调用预定义的函数或 API。当用户提问时，LLM 现在可以判断："我该用哪个工具来更好地理解这个请求？"借助这些工具，LLM 能拉取实时的、有语境价值的信息。

为了让我们的项目与产品能用上这套机制，我们创建了开源的 [Grafana MCP Server](https://github.com/grafana/mcp-grafana)，它把 Grafana 的核心功能——搜索 dashboard、查询 Prometheus、管理 incident——暴露为一组工具，任何兼容 MCP 的 AI 都能使用。

这就打开了提出这类问题的可能："我有哪些活跃 incident？"LLM 看到问题，认出它需要实时数据，调用 Grafana MCP Server 的 `get_incidents` 工具，从你的 Grafana 实例拿到 incident 列表，然后组织出一个准确、语境感知的答案。

## 让 agent 干活

为了说明 agentic 系统如何在开发过程中帮助你，设想你正在写一个新的 Node.js 服务。你已经为它插桩、暴露了一些基础 Prometheus 指标，也有一个就绪的 Grafana 实例。但你还没时间建 dashboard。

你可以走常规流程：在 Grafana UI 里点来点去、加数据源、手工创建 panel——这些都费时且需要知识。或者，你可以直接打开一个 AI 代码编辑器（如 Cursor），配上我们的 MCP server，输入一句自然语言提示："你能基于这份代码里的指标建一个 dashboard 吗？"

在这里，agent 不是瞎猜。它启动一个多步计划，使用 Grafana MCP Server 提供给它的工具。它推理出：要建一个有用的 dashboard，必须先：

1. 调用 `list_datasources` 工具，看看你的 Grafana 实例里有什么可用。
2. 调用 `list_prometheus_metric_names` 工具，分析你的应用暴露了哪些指标。
3. 调用工具查看这些指标的 label，理解它们的结构。

收集完这些语境后，它用一条命令在你的 Grafana 实例里生成一个完整的多 panel dashboard。几秒钟内，一个从零建起的 dashboard 就出现了，无需手工操作。

但让我们再往前一步。假设你发现新 dashboard 缺少延迟指标。于是你问 agent："能给它加上延迟指标吗？" 但有一个问题：你还没有配置延迟指标。

真正有意思的部分在这里：agent 明白问题不在 dashboard，而在源代码。它知道自己无法可视化一个不存在的指标，于是解释说你的应用需要插桩来测量请求耗时，并生成添加 Prometheus histogram 指标所需的确切代码改动。

只需一句确认，agent 就编辑你的 `index.js` 文件。等新指标被暴露后，再一句"能也把它加到 dashboard 里吗？"，agent 就会用 p95 与平均请求延迟的新 panel 更新已有 dashboard。

整个工作流——从识别缺失的插桩，到改代码，到更新可观测性——在一次连续的对话中完成。这就是我们所说的能**驱动** Grafana 的 agent。把代码与可观测性合在一起，让你更快、更高效。

## 构建能驱动 Grafana 的 agent

除了开发者体验之外，下一个合乎逻辑的步骤是把这种 agentic 体验带进 Grafana 本身。人们用 Grafana 监控服务，是为了让它可靠运行并快速排查问题。但理解并运营复杂系统需要大量时间、精力与知识。想想有多少人从未用过 Grafana、从未配置过告警、从未接触过插桩。或者想想刚加入你团队的新人——他们没有你的知识、你对系统的专长。

**Grafana Assistant** 就在这里登场，让你直接跟 Grafana 对话就把事情做完。Grafana Assistant 在 [GrafanaCON 2025](https://grafana.com/blog/2025/05/07/llm-grafana-assistant/?pg=going-beyond-ai-chat-response-how-were-building-an-agentic-system-to-drive-grafana&plcmt=in-text) 上发布，它与 Grafana 生态深度集成，在一个易用的侧边栏中把你的相关可观测性语境一并带上。

我们不只是让数据民主化，我们是在让可观测性体验本身民主化——让你能用自然语言去访问、去找东西、去创建 dashboard，或对你的数据提问。这正是 Grafana Assistant 的亮点：让日常用户更高效地使用 Grafana。

## 挑战：走向可靠、模块化的 agent

终极目标是让人更容易用好 Grafana，但把它建出来并不容易。"什么都能问"的体验很难做，因为人们可能对自己的 Grafana 实例提出上百万个问题。

可观测性工作流很复杂，每个用户的环境都独一无二。因此，为构建一个稳健可靠的 agent，我们聚焦于几个关键领域：

1. **评估（Evaluation）**：我们已超越"感觉测试"（即"这样感觉对吗？"），建立起一套可重现的评估框架。我们在受控的 Grafana 环境中针对一组场景测试 agent，确保每次改动都提升质量且不引入回归。
2. **减少 token 噪声**：API 常返回 JSON 之类的结构化数据。这对机器很友好，对 LLM 却是"噪声"。我们发现，把 API 响应预处理成更自然、语义更丰富的句子，可以把 token 用量降低最多 4 倍，从而降低成本、减少延迟，并实际提升 LLM 的表现。
3. **多 agent 架构**：我们起初用的是试图做所有事的单体 agent。现在我们正在构建"专家 agent"体系：一个中央协调 agent 接收用户请求，把它委派给专门的 agent——例如 dashboard agent、query agent 或 support agent。这种模块化设计更易调试与扩展，也让整个系统更稳健。

## 通过 Grafana Assistant 落地实践

从简单聊天到会用工具的多步 agent，这段旅程促成了我们构建 Grafana Assistant，而我们才刚刚开始。AI 领域不断演进，我们希望站在前沿，交付真正重要的 AI 工作流。为此，我们正在试验数据结构、专门化 agent 与评估框架。

如果你有兴趣参与我们正在构建的东西：

- 看看 GitHub 上开源的 [Grafana MCP Server](https://github.com/grafana/mcp-grafana)，用你喜欢的 AI 客户端试一试。
- 当然，也欢迎[加入 Grafana Assistant 的私有预览](https://docs.google.com/forms/d/e/1FAIpQLSfnuw6efbLjQIS-fkt0jt8E4tismS_Ruzr6wPXfK8PaQ0-mlw/viewform)，亲身体验可观测性的未来。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图对比三代能力，从"单次问答"到"多步执行"：

```
 第 1 代：chat completion（单动作 → 单结果）
 ┌────────────┐  上下文   ┌────────────┐
 │  你        │──────────▶│   LLM      │──▶ 一段文字
 │ 火焰图/文本 │           │（知道互联网）│
 └────────────┘           └────────────┘
     局限：看不到你的 dashboard / 数据源 / 实时 incident

 第 2 代：tool calling（LLM 会说 Grafana 语言）
 ┌────────────┐           ┌────────────┐       ┌──────────────────────┐
 │  你提问     │──────────▶│   LLM      │──────▶│ Grafana MCP Server   │
 │"我有哪些    │           │ 选工具      │◀──────│ list_datasources     │
 │ 活跃故障？" │           │            │ 实时数据│ get_incidents        │
 └────────────┘           └─────┬──────┘       │ query_prometheus ...  │
                                │              └──────────┬───────────┘
                                ▼                         │
                         基于真实数据的回答          Grafana 实例

 第 3 代：agentic（多步计划 → 任务完成）
 ┌──────────────────────────────────────────────────────────────┐
 │ 目标："按这份代码里的指标建 dashboard"                          │
 │                                                               │
 │  ① list_datasources        → 有哪些数据源可用                  │
 │  ② list_prometheus_metric_names → 应用暴露了哪些指标           │
 │  ③ 查 label 结构           → 指标长什么样                      │
 │  ④ 生成 dashboard          → 创建完成                          │
 │                                                               │
 │ 追问："加上延迟指标"                                            │
 │  ⑤ 判断：指标不存在 → 问题在源码不在 dashboard                  │
 │  ⑥ 生成 histogram 插桩代码 → 改 index.js                       │
 │  ⑦ 指标暴露后更新 dashboard（p95 + 平均值）                     │
 └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：**MCP（Model Context Protocol）** 可以理解为"给 AI 用的 USB 接口"：它规定了 AI 客户端如何发现工具、如何调用工具、如何传参。Grafana MCP Server 就是把 Grafana 的 API 包装成一组 MCP 工具的服务器。这样任何支持 MCP 的 AI（Cursor、Claude Desktop 等）不需要为 Grafana 写专门代码，就能操作 Grafana——**这就是把 MCP 做成开放协议的价值所在**。

> 💡 **译注**："把 JSON 预处理成自然语言句子，token 用量降 4 倍"是本文最实用的工程经验。原因很直接：JSON 里大量的引号、花括号、重复的字段名对 LLM 而言是纯冗余，但每个字符都要计 token。而"服务 checkout 在过去 5 分钟的有 312 个错误"这样的句子，信息密度高得多。这样做还顺带提升了准确率——因为字段名与值的语义关系被显式写出来了。

> 💡 **译注**：从**单体 agent 到专家 agent** 的演进，本质上是把"一个巨大的 prompt + 一堆工具"拆成"路由 + 多个小 prompt + 小工具集"。好处有三个：工具太多时 LLM 选错工具的概率会上升（工具选择本身消耗上下文与注意力）；单个 agent 的 prompt 难以针对特定任务调优；出问题时难以定位是哪个环节坏了。这正是软件工程里"关注点分离"在 AI 系统上的复现。

> 💡 **译注**：注意文中那个"agent 意识到问题在源码而不是 dashboard"的例子——这是 agentic 系统与传统自动化的分界。传统自动化只会执行"创建 panel"这个动作然后失败；agentic 系统会**重新界定问题**（不是缺 panel，是缺指标），并跨出可观测性边界去改应用代码。这也是为什么它需要一个 MCP server 之外还能操作代码编辑器的环境（Cursor 等）。

> 💡 **译注**："vibe testing"到"可重现评估框架"这个转变值得单独强调。LLM 应用的回归非常隐蔽——换个 prompt 表述、多给一个工具，原本好的场景就可能变坏，而人工试几次往往发现不了。所以需要像传统软件那样建立**固定场景集 + 自动比对**。这是在可观测性领域做 AI 功能绕不过去的工程化步骤。

---

## 总结

**关键结论**

- 把 API 响应预处理成更自然、语义更丰富的句子，可以把 token 用量降低最多 4 倍，从而降低成本、减少延迟，并实际提升 LLM 的表现
- 2. 减少 token 噪声：API 常返回 JSON 之类的结构化数据
- 1. 调用 list_datasources 工具，看看你的 Grafana 实例里有什么可用

**行文脉络**

- 从简单聊天到"会说" Grafana
- 让 agent 干活
- 构建能驱动 Grafana 的 agent
- 挑战：走向可靠、模块化的 agent
- 通过 Grafana Assistant 落地实践

*（本段由正文结构与核心要点自动整理。）*
