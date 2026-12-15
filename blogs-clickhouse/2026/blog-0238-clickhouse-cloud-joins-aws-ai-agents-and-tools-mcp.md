# ClickHouse Cloud 携远程 MCP Server 入驻 AWS Marketplace 全新「AI Agents and Tools」类目，实现开箱即用的 AI 到数据连接

> 原文标题：ClickHouse Cloud joins the new AWS Marketplace “AI Agents and Tools” category with a remote MCP server for a turn-key AI-to-data connectivity
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-joins-aws-ai-agents-and-tools-mcp
> 发布日期：2026-07-28
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Cloud 进入 AWS Marketplace 新增的 **AI Agents and Tools** 类目，买家可在原有 AWS 采购流程中直接订阅。
- 支撑这一次上架的是 ClickHouse Cloud 新增的 **远程 MCP Server**（Model Context Protocol），撰写本文时处于 **private preview**。
- 它是托管服务：无需自建基础设施、无需维护服务器，任何 MCP 兼容客户端都能连上分析数据。
- 授权走 **OAuth**，权限沿用 ClickHouse Cloud 现有的 Query API Endpoints 与细粒度访问控制模型，不做任何权限放大。
- 安全上做了两个反向取舍：**默认关闭**（需服务管理员在 Connect 菜单开启），且**设计上只读**，以规避 prompt injection 触发破坏性操作的风险。

## 导读

把 AI agent 接到实时分析数据上，难点通常不在模型，而在「怎么安全、稳定地把数据暴露出去」——自建服务、写定制集成、管认证，每一样都要人。这篇公告讲的是 ClickHouse 用托管式远程 MCP Server 把这段工程量收走，并顺势把 ClickHouse Cloud 上架到 AWS Marketplace 的 AI Agents and Tools 类目。读者能了解到它支持哪些客户端、四步接入流程，以及在权限与只读上做了哪些刻意限制。文中还交代了 ClickHouse 内部用 agent 做产品分析的实践经验。

---

构建能够实时处理和分析数据的 AI agent 与应用，前提是能拿到高性能的分析能力。

今天我们很高兴宣布：ClickHouse Cloud 已经上架 AWS Marketplace 新增的 [“AI Agents and Tools”](https://aws.amazon.com/marketplace/pp/prodview-jettukeanwrfc) 类目，开发者因此可以更轻松地把极速分析能力嵌入自己的 AI 应用与工作流。达成这一里程碑，靠的是我们新的远程 Model Context Protocol server 特性——它简化了 AI agent 与应用连接 ClickHouse Cloud 中数据的方式（撰写本文时该特性处于 private preview）。

## 走进 ClickHouse Cloud 的远程 MCP Server

Model Context Protocol（MCP）简化了 AI agent 与应用和数据的交互方式。ClickHouse Cloud 的 Remote MCP Server 在分析数据与任何 MCP 兼容客户端之间提供了一条安全、托管的通道。不用部署基础设施，不用维护服务器，你的数据与团队已在使用的 AI 工具之间即刻连通。

![mcpwas1.png](https://clickhouse.com/uploads/mcpwas1_e9e56e43f5.png)

## 核心收益

**开箱即用的 MCP 集成**
该托管服务直接内置在 ClickHouse Cloud 中，免去了把数据暴露给 AI agent 的复杂度。团队不再需要写定制集成、维护认证系统，也不用操心基础设施的扩容。

**OAuth 认证**
确保外部 AI 应用访问你的数据时是安全的。远程 MCP Server 能力构建在既有的 ClickHouse Cloud Query API Endpoints 与细粒度访问控制模型之上。

**兼容你惯用的 MCP 兼容 AI 工具**
无论你用的是 Claude、ChatGPT 这类对话式界面，Cursor、Windsurf 这类 AI IDE，还是部署在自己基础设施里的自研 AI agent。

## 如何开始

> ClickHouse Cloud Remote MCP server 处于 private preview。请到 [clickhouse.ai](http://clickhouse.ai) 填写表单加入 waitlist。

* **启用远程 MCP Server** → 内置在你的 ClickHouse Cloud 服务中（仅服务管理员可操作）
* **连接你的 MCP 客户端** → 把 MCP server URL 加进客户端配置
* **认证** → 通过安全的 OAuth 流程完成客户端授权
* **查询** → 用自然语言分析你的数据

我们的[文档](https://clickhouse.com/docs/use-cases/AI/MCP/remote_mcp)里有一份以 Claude Code 作为 MCP 客户端的完整教程。

![mcp_cursor.gif](https://clickhouse.com/uploads/mcp_cursor_be77949483.gif)

## 我们在 agentic analytics 上的历程

今年二月，我们写过[用 agent 访问实时数据](https://clickhouse.com/blog/agent-facing-analytics)可以释放哪些用例，包括：

* 智能看板：用户用自然语言提问
* 更强的指标监控与异常告警
* AI 驱动的 IDE 能查询生产数据，为开发决策提供依据
* 客服 agent 实时访问用户数据

在 ClickHouse，我们已经把内部的 agentic 产品分析用例跑了几个月，底层是 Amazon Bedrock 加 [ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse)。它的快速普及让我们看到了对话式数据界面的威力，也让我们亲身感受到它与实时数据结合后带来的范式转变。为了让每个人都有机会体验，我们还在 ClickHouse playground 服务之上发布了[公开演示](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp)：[llm.clickhouse.com](https://llm.clickhouse.com)

现在有了面向 ClickHouse Cloud 的远程 MCP server，只要极少的配置，就能对实时数据做对话式探索。

## 安全与 MCP

确保远程 MCP server 的安全，是它设计与实现中的头等大事。与 ClickHouse Cloud 的其他服务一样，远程 MCP server 也经过了严格的内部安全流程，以保证其安全性。

**基于 OAuth 的授权**
远程 MCP server 使用 OAuth 协议，确保权限在用户粒度上被正确校验；注册与认证完成之后，MCP server 所使用的身份只能代表该用户行事。这个决定把 MCP server 的活动范围限制在该用户能在 ClickHouse Cloud 中直接操作的范围内，确保不会发生意外的权限提升。因此，ClickHouse Cloud 服务中已有的权限会原样作用到 MCP server 上。

**默认关闭，设计上只读**
远程 MCP Server 特性在 ClickHouse Cloud 服务中默认关闭，可通过 Connect 菜单开启。我们还刻意把 MCP server 的能力限制在只读操作。随着 [prompt injection](https://www.ibm.com/think/topics/prompt-injection) 带来的攻击面不断扩大、LLM 的行为模式持续演化，prompt injection 触发破坏性操作的风险是真实存在的。

> 💡 **译注**：这里的「只读 + 默认关闭」不是保守，而是把信任边界画在数据侧而不是模型侧。prompt injection 的根因在于模型无法可靠区分「用户指令」与「数据里夹带的指令」，因此指望靠提示词让 agent 不做危险操作并不可靠。可行的工程手段是让 agent 手上根本没有写权限：即使一条恶意指令被成功注入，它也只能执行 SELECT。默认关闭则进一步把责任交回给服务管理员——开启这个动作本身即是一次显式的风险确认。

![mcpaws2.png](https://clickhouse.com/uploads/mcpaws2_0bf21e253b.png)

## 今天就开始

准备好让你的 AI agent 与应用直连极速分析了吗？可以这样开始：

1. 到 [clickhouse.ai](http://clickhouse.ai) 填写表单加入 waitlist
2. 连接你的 ClickHouse 服务，或在 [AWS Marketplace AI Agents 类目](http://aws.amazon.com/marketplace/solutions/ai-agents-and-tools/)中找到 ClickHouse Cloud
3. 查阅我们的 [Remote MCP Server 文档](https://clickhouse.com/docs/use-cases/AI/MCP/remote_mcp)获取配置指南

极速数据库与 Remote MCP Server 的组合，为 AI 驱动的分析打开了新的可能。我们很期待看到你构建出的东西。

## 总结

- **上架的意义在采购侧而非技术侧**：进入 AWS Marketplace 的 AI Agents and Tools 类目，意味着客户可以用既有的 AWS 采购与账单流程订阅 ClickHouse Cloud，缩短的是决策链路。
- **远程 MCP Server 是托管形态**：对比自托管 `mcp-clickhouse`，它省掉了部署、扩缩容与认证系统的维护；代价是目前仍处于 private preview，需要申请 waitlist。
- **权限不放大是关键设计**：OAuth 让 MCP server 始终以发起用户的身份行事，ClickHouse Cloud 里已有的细粒度权限原样生效，不存在「接上 MCP 就拿到更高权限」的路径。
- **只读是刻意的边界**：面对 prompt injection，只读比任何提示词防御都更可靠；需要写操作的场景应走显式授权的独立路径。
- **接入成本很低**：四步——启用、填 URL、OAuth、自然语言查询；Claude Code 的完整教程已放在文档里。
