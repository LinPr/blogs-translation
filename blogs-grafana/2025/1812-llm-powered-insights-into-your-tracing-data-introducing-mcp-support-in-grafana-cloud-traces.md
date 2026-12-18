# 用 LLM 洞察你的追踪数据：Grafana Cloud Traces 引入 MCP 支持

> 原文标题：LLM-powered insights into your tracing data: introducing MCP support in Grafana Cloud Traces
> 原文链接：https://grafana.com/blog/llm-powered-insights-into-your-tracing-data-introducing-mcp-support-in-grafana-cloud-traces/
> 发布日期：2025-08-13

---


## 核心要点

- 它也会在即将发布的 Grafana Tempo 2.9 版本中提供
- 1. 生成一个具有 traces:read 权限的 Grafana Cloud API token，或使用已有的
- 2. 用你的 user 与 token 生成一个 basic auth header
- 3. 在 Claude Code 中配置 MCP 端点，引用上面的环境变量
- MCP 是由 Anthropic 开发、被广泛采用的协议，它标准化了应用程序如何向大语言模型（LLM）提供上下文

## 导读

分布式追踪数据是一种独特而强大的可观测性信号，让你能理解服务之间如何交互以及它们之间的关系。但有时，把原始追踪数据转化为可行动的洞察并不容易。（全文分 2 个小节展开。）

---

这正是我们推出 [Grafana Traces Drilldown](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/get-started/?pg=llm-powered-insights-into-your-tracing-data-introducing-mcp-support-in-grafana-cloud-traces&plcmt=in-text) 的原因——这个应用让你通过简化、免查询（queryless）的体验，快速调查并可视化追踪数据。

现在，我们很高兴分享另一项进一步简化追踪数据探索的更新：[Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)，这个由 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=llm-powered-insights-into-your-tracing-data-introducing-mcp-support-in-grafana-cloud-traces&plcmt=in-text) 驱动的全托管分布式追踪系统，如今[直接支持 Model Context Protocol（MCP）](https://grafana.com/whats-new/2025-08-08-access-tracing-data-using-mcp-server-in-grafana-cloud-traces/?pg=blog&plcmt=body-txt)。

[MCP](https://modelcontextprotocol.io/overview) 是由 Anthropic 开发、被广泛采用的协议，它标准化了应用程序如何向大语言模型（LLM）提供上下文。通过把 MCP 集成进 Grafana Cloud Traces，你现在可以用 [Claude Code](https://www.anthropic.com/claude-code) 或 [Cursor](https://cursor.com/en) 这类 LLM 驱动的工具来分析追踪数据并从中获得价值。这让你更容易理解服务之间的交互，也更快地调查和诊断问题。

本文会带你走一遍把 Claude Code 连接到 Grafana Cloud Traces 的示例，让你今天就能上手。

## 在 Grafana Cloud Traces 中使用 Claude Code

我们快速看一下如何把 Claude Code 连接到 Grafana Cloud，以便就追踪数据提一些问题。*注意：尽管本例使用 Claude Code，但 MCP 也被*[*许多其他 LLM agent*](https://modelcontextprotocol.io/clients)*支持，比如 Cursor 与 ChatGPT。*

### 环境准备

要让 Claude 使用 Grafana Cloud 中的 Tempo MCP 端点，需要一个 [Grafana Cloud API](https://grafana.com/docs/grafana-cloud/developer-resources/api-reference/cloud-api/?pg=blog&plcmt=body-txt) token，以及在 Claude 里做一些配置。

Claude 能够传 HTTP header——从技术上说，[basic 认证](https://en.wikipedia.org/wiki/Basic_access_authentication)所需的就这么多——但由于 Claude Code 没有直接支持认证，我们需要在 token 和 tenant ID 上做点小手脚。

1. 生成一个具有 **`traces:read`** 权限的 Grafana Cloud API token，或使用已有的。做法是：先进入管理门户，在你的 Tempo stack 上点击 **Details** 按钮。

然后点击 **Generate now** 创建 token。同时记得记下你的 **User** 和 **URL**。

2. 用你的 user 与 token 生成一个 basic auth header。我们会把它赋给一个环境变量，Claude Code 在调用 Grafana Cloud Traces MCP 端点时会用它来做认证。

```bash
export GCT_AUTH=$(echo -n '<user>:<token>' | base64)
```

3. 在 Claude Code 中配置 MCP 端点，引用上面的环境变量。

```bash
claude mcp add tempo https://<URL>/api/mcp -t http -H 'Authorization: Basic ${GCT_AUTH}'
```

注意完整 URL 看起来大概是：`https://tempo-us-central1.grafana.net/tempo/api/mcp`。

4. 测试连接。如果 Tempo 没有显示已连接，可以运行 `claude --debug` 获取详细信息。

```bash
claude mcp list
Checking MCP server health...

tempo: https://<URL>/tempo/api/mcp (HTTP) - ✓ Connected
```

### 嘿 Claude！我是新来的

现在你已经把 Claude 连接到 Grafana Cloud Traces 端点了，是时候问些问题了。去探索你的数据，找到最适合你的用法。最近我和 Claude 聊了几句，用的数据来自 [Grafana Pyroscope](https://github.com/grafana/pyroscope) 的开发环境。

在第一次对话中，我假装自己是个刚入职的 Pyroscope 开发者，看看 Claude 能教我什么。追踪数据可以是极好的上手工具，因为它包含服务之间实时通信方式的详细信息。

**我问 Claude：** `I'm a new Pyroscope developer, recently hired at Grafana Labs. Can you use tracing data to teach me how my services interact?`（我是一名刚加入 Grafana Labs 的新 Pyroscope 开发者。你能用追踪数据教我这些服务是如何交互的吗？）

Claude 查询了属性值，并立刻开始找 trace：

拉取了几条 trace 之后，它就能识别出 Pyroscope 里的主要服务：

并且描述了读路径（read path）是如何工作的：

它还建议了几个其他 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt) 查询，供我想深入了解时使用。不错！

### Claude，哪里出问题了？

所有做复杂分布式系统的人都清楚：某处总有点东西在失败。Grafana Pyroscope 是个出色的连续剖析数据库，但也逃不过这条规律！（顺带说明，Tempo 也一样。）

幸运的是，追踪数据是发现这些错误以及错误如何在我们服务间传播的绝佳信号。我们回到 Pyroscope 开发环境的例子，看看 Claude 能做什么。

**我问：** `Are there any errors in Pyroscope I should investigate?`（Pyroscope 里有没有我该去查的错误？）

首先，Claude 用一条简单的 TraceQL 查询在 Pyroscope 各服务中搜索错误：

为进一步调查，Claude 试了几条错误的 TraceQL metrics 查询，拉了指标文档，然后写出了正确的查询来按服务查找错误率。**"试错 → 查文档 → 自我纠正"这个模式其实相当常见。** 最终，它找到并归类了两个主要错误，还给出了一些改进建议。漂亮！

### Claude，来改进一下吧

最后一个问题，我想把 Pyroscope 的代码库和 Claude 结合起来，真正对我的服务做出改进。追踪数据的另一个绝佳用途，就是定位延迟的成因，从而更有效地分配开发者去做优化。

**我问：** `Help me reduce latency on the read path of Pyroscope. Use data from Tempo to help decide where to focus my efforts.`（帮我降低 Pyroscope 读路径的延迟。用 Tempo 的数据帮我决定把精力放在哪里。）

首先，Claude 执行了若干个 metrics 与搜索查询，以获取查询路径中时间花在哪里的信息。基于这些数据，Claude 总结了读路径上的操作并给出结论。（说实话，我觉得本来就挺快了！）

出于好玩，我接着让 Claude 按它的建议做一次代码修改，把 `SelectSeries` 并行化，它给出了一个 diff。这是个好的改动吗？我想我应该请 Pyroscope 团队来 review 一下 🙂

## 下一步与延伸阅读

新的 MCP 集成现已在 Grafana Cloud Traces 中以 public preview 形式提供，包括我们的 Cloud 免费层。它也会在即将发布的 Grafana Tempo 2.9 版本中提供。

当前的 [MCP 实现](https://github.com/grafana/tempo/blob/main/modules/frontend/mcp.go)只是在 Tempo HTTP API 前面的一层简单垫片（shim），但我们肯定还能改进。例如，我们可以改进数据呈现给 LLM 的方式。现在我们往 Claude 里喂的是原始 JSON，但我们可以开发更紧凑的文本格式，处理起来更快。接下来，我们可以扩展 Tempo API，让 LLM 能请求 trace 的子集，或跨多条 trace 聚合的 trace 摘要。我们应当朝着**高价值、高密度**的数据努力。我得赶紧干活了！

如果你有兴趣参与，可以看看[本地 MCP 示例](https://github.com/grafana/tempo/blob/main/docs/sources/tempo/api_docs/mcp-server.md#quick-start)，使用这个特性，提交 issue 和 PR，并告诉我们你的想法！

想了解更多，也可以参考 [Grafana Cloud Traces](https://grafana.com/docs/grafana-cloud/send-data/traces/mcp-server/?pg=blog&plcmt=body-txt) 与 [Grafana Tempo](https://grafana.com/docs/tempo/next/api_docs/mcp-server/?pg=blog&plcmt=body-txt) 的 MCP 文档。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、dashboard 等能力最简单的方式。我们提供慷慨的永久免费层，以及适用于各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意 MCP 在 Grafana Cloud Traces 中的位置：

```
   ┌───────────────┐        ┌──────────────────────────────┐
   │ Claude Code   │        │  Grafana Cloud               │
   │ Cursor        │        │                              │
   │ ChatGPT ...   │        │  ┌────────────────────────┐  │
   └───────┬───────┘        │  │ Tempo MCP 端点          │  │
           │                │  │ /tempo/api/mcp          │  │
           │ MCP over HTTP  │  │ （当前只是 API 前的垫片）│  │
           │ Basic auth     │  └───────────┬────────────┘  │
           │ = base64(      │              │               │
           │   user:token)  │              ▼               │
           └───────────────▶│  ┌────────────────────────┐  │
                            │  │ Tempo HTTP API          │  │
                            │  │ TraceQL / TraceQL metrics│ │
                            │  └───────────┬────────────┘  │
                            │              │               │
                            │              ▼               │
                            │  ┌────────────────────────┐  │
                            │  │ Tempo 存储（trace 数据）│  │
                            │  └────────────────────────┘  │
                            └──────────────────────────────┘

  权限要求：traces:read
  返回格式：原始 JSON（未来计划改为更紧凑的文本格式）
```

> 💡 **译注**：**MCP（Model Context Protocol）解决的是"LLM 怎么访问你的数据"这件事**。在 MCP 之前，想让 Claude 查你的 trace，你得自己写胶水代码：定义 function schema、处理鉴权、把结果拼成 prompt。MCP 把这层标准化了——服务端声明"我有哪些工具、参数是什么"，客户端（Claude Code / Cursor）自动发现并调用。对可观测性领域的意义在于：**你的 Tempo、Loki、Prometheus 都可以各自暴露一个 MCP server，LLM 就能跨它们自由组合查询**，而不是被某个厂商的"AI 助手"锁在固定几种操作里。注意文中 MCP 端点是 `https://<URL>/api/mcp`，而 `claude mcp add` 里写的是 `https://<URL>/api/mcp`——但 `claude mcp list` 显示的却是 `https://<URL>/tempo/api/mcp`，这是原文的不一致，实际以完整 URL 示例 `https://tempo-us-central1.grafana.net/tempo/api/mcp` 为准。

> 💡 **译注**：**原文提到"Claude Code 没有直接支持认证，所以要耍点小手脚"——这个细节很能说明当前 LLM 工具链的成熟度**。MCP 规范里认证是一个仍在演进的部分，很多客户端只支持在配置里写静态 header。所以这里的做法是：先在 shell 里 `base64` 出一个 basic auth 值，存进环境变量 `GCT_AUTH`，再在 `claude mcp add` 的 `-H` 参数里用 `${GCT_AUTH}` 引用。问题在于**这个 token 会以明文留在 Claude Code 的配置文件里**，且 `traces:read` 权限在生产环境中能看到全公司的追踪数据（可能包含 URL 里的参数、内嵌的凭据）。实践建议：**用专门的、最小权限的、可轮换的 token；不要复用你个人的 admin token**。这个坑在 Grafana 后来推出的 Secrets Management 里被正面解决了（见本仓库同批次的 `1818` 篇）。

> 💡 **译注**：**"试错 → 查文档 → 自我纠正"这段是全文最有价值的观察，值得单独记住**。Claude 先写错了 TraceQL metrics 查询，然后自己去拉了指标文档，再写出正确的查询。这说明 LLM 用可观测性数据时的瓶颈**不在推理能力，而在查询语言的准确知识**——TraceQL 的 metrics 语法相对小众，训练数据里少。反过来推：**如果你的团队用的是自研查询语言或内部 DSL，LLM 的帮助会大打折扣**，除非你把文档也接进 MCP。这也是为什么作者后来说"我们往 Claude 里喂的是原始 JSON，但可以开发更紧凑的文本格式"——**上下文预算才是真正的瓶颈**：一条复杂的分布式 trace 展开成 JSON 可能几十万 token，而 LLM 需要看几十条才能总结规律。

> 💡 **译注**：**这篇文章实际上是一份"AI 辅助可观测性"的能力边界清单**，三个问题对应三种层次：①**上手**（"我是新来的，服务怎么交互"）——这是纯读取性的，LLM 表现很好，因为 trace 本身就是一份现成的调用关系图；②**排障**（"有没有该查的错误"）——LLM 能做初步归类，但注意它"找到并归类了两个主要错误"，归类这件事人仍要复核，因为**错误的相关性不等于因果**；③**优化**（"帮我降低读路径延迟"）——它给出了把 `SelectSeries` 并行化的 diff，作者的反应是"我该请团队 review 一下"。这三层的可信度是递减的：**读数据 → 可放心；下判断 → 要复核；改代码 → 必须 review**。别把这三层混为一谈。

> 💡 **译注**：注意 `public preview` 与 `traces:read` 这两个措辞。前者意味着**功能可能变更、SLA 不保证**，后者意味着这是**只读集成**——MCP 端点当前只能查，不能改。这个设计选择很值得肯定：给 LLM 一个只读的数据访问通道，风险面远小于给它写权限。作者说未来要"扩展 Tempo API 让 LLM 能请求 trace 子集或聚合摘要"，这个方向也印证了同一个判断：**当前阶段的重点是让 LLM 看得更准、更省 token，而不是让它能做更多事**。

---

## 总结

**关键结论**

- 它也会在即将发布的 Grafana Tempo 2.9 版本中提供
- 1. 生成一个具有 traces:read 权限的 Grafana Cloud API token，或使用已有的
- 2. 用你的 user 与 token 生成一个 basic auth header

**行文脉络**

- 在 Grafana Cloud Traces 中使用 Claude Code
- 下一步与延伸阅读

*（本段由正文结构与核心要点自动整理。）*
