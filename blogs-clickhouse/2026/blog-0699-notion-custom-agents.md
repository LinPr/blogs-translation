# ClickHouse 现在是 Notion Custom Agents 的原生连接

> 原文标题：ClickHouse is now a native connection in Notion Custom Agents
> 原文链接：https://clickhouse.com/blog/notion-custom-agents
> 发布日期：2026-06-25

---

## 核心要点

- ClickHouse 成为 [Notion Custom Agents](https://www.notion.com/help/custom-agents) 里**原生预配置**的连接：不用部署 MCP server、不用粘贴 URL，OAuth 授权即可用。
- 连接后暴露 **14 个工具**，全部**只读**：可列库列表、对 ClickHouse 与 [Managed Postgres](https://clickhouse.com/cloud/postgres) 执行 `SELECT`，还能拉取组织与服务详情、ClickPipes、备份和成本。
- 前提有两个：ClickHouse Cloud 服务需**启用 Remote MCP server**，Notion 工作区需是 **Business 或 Enterprise** 套餐。
- 每个工具可单独决定「自动执行」还是「先请求批准」，权限范围限定在你的账号本来就能访问的组织与服务。
- 结合 Custom Agents 的**定时触发**，可以把一次性的提问变成每天早上的可观测性报告，数据源指向 [Managed ClickStack](https://clickhouse.com/cloud/clickstack)。
- 这是 Notion 里第一个原生 ClickHouse 连接器，也是首批 [House Mates](https://clickhouse.com/blog/introducing-house-mates) 合作伙伴之一；目前处于 **beta**。

## 导读

这篇是一次产品发布，回答的问题很直接：团队已经在 Notion 里规划、记录、做决定，为什么分析还得切到另一个窗口？ClickHouse 的做法不是让你自己架一个 MCP server，而是把连接做成 Notion Custom Agents 里的一个预配置选项，OAuth 走完就能用。全文分三段：先讲怎么在 Notion 里添加这个连接，再讲 14 个只读工具怎么按需授权，最后用「每天早上的可观测性报告」这个例子说明定时 Agent 的用法。读完之后你应该清楚它能不能用在你手上——关键卡点是 ClickHouse Cloud 侧要开 Remote MCP、Notion 侧要是付费套餐。

---

## 摘要

ClickHouse 现在是 Notion Custom Agents 里的原生连接。用 OAuth 连上，然后用自然语言向你的数据提问，并在不离开 Notion 的情况下执行只读查询。

我们正在朝 [agentic analytics](https://clickhouse.com/blog/agent-facing-analytics) 和 [Agentic Data Stack](https://clickhouse.com/ai) 的方向构建。[ClickHouse Remote MCP server](https://clickhouse.com/docs/use-cases/AI/MCP/remote_mcp) 把 ClickHouse 连到开发者和数据团队本来就在用的工具上。

ClickHouse 现在是 [Notion Custom Agents](https://www.notion.com/help/custom-agents) 里原生、预配置的连接。不需要部署 MCP server，也没有 URL 要粘贴。用 OAuth 把一个 Notion Custom Agent 连到 ClickHouse Cloud，agent 就能探索你的数据、执行只读查询、把服务和成本信息呈现出来，全程不离开 Notion。这是 Notion 里第一个原生 ClickHouse 连接器，也是首批 [House Mates](https://clickhouse.com/blog/introducing-house-mates) 合作伙伴的一员。

## 把 ClickHouse 加进 Notion Custom Agent

Notion 开箱即支持 MCP 连接，所以添加 ClickHouse 只要点几下。

在 Notion 侧边栏的 Agents 区域创建一个 Custom Agent。打开该 agent 的 Settings，进入 Tools and Access，选择 Add connection。从列表中选择 ClickHouse，点击 Connect，然后用你的 ClickHouse Cloud 凭据完成 OAuth 流程。可访问的范围限定在你的账号本来就能触及的组织与服务。

**前提条件**：你需要一个启用了 Remote MCP server 的 ClickHouse Cloud 服务，以及一个 Business 或 Enterprise 套餐的 Notion 工作区。

![Notion Image 1.png](https://clickhouse.com/uploads/Notion_Image_1_b841ac8333.png)

*ClickHouse 是 Notion Custom Agents 里的一个预配置连接。*

## 选择 agent 能用哪些工具

连接之后，展开 ClickHouse 连接，把该 agent 可以使用的工具打开。ClickHouse Remote MCP server 暴露的每一个工具都是只读的。对每个工具，你都可以决定是由 agent 自动执行，还是先请求批准。

这 14 个工具覆盖了 agent 探索和汇报你数据所需的能力。它可以列出数据库和表，对 ClickHouse 和 [Managed Postgres](https://clickhouse.com/cloud/postgres) 执行 `SELECT` 查询，还能拉取组织与服务详情、ClickPipes、备份和成本。完整清单见[工具参考](https://clickhouse.com/docs/cloud/features/ai-ml/remote-mcp)。

![Notion Image 2.png](https://clickhouse.com/uploads/Notion_Image_2_197f9ee4b9.png)

*逐工具开关。每个工具都是只读的，你可以选择由 agent 自动执行还是先询问。*

> 💡 **译注**：这里「只读」和「逐个工具开关」是两件不同的事，别混起来看。只读限制的是**能力边界**——MCP server 根本不暴露写入、DDL、`OPTIMIZE` 这类工具，所以即使 prompt 被注入、agent 判断错了，也变不出破坏力；逐工具开关限制的是**自主性**——同一个只读查询，你仍然可以让它先问一句再跑。之所以两个都保留，是因为只读并不等于无代价：一条全表 `SELECT` 扫描照样能吃掉集群资源，所以对成本敏感的工具更适合设成「先批准」。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能用上 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1102-get-started-today-sign-up&utm_blogctaid=1102)

---

## 用自然语言提问

连接之后，agent 会把自然语言问题转成 ClickHouse SQL 并执行。Notion 会建议一些通用的起步提示，比如「Show me all tables in the analytics database」「What's the average session duration by country?」和「What was my organization's cost last week?」。

你的 Notion 页面和数据库提供了上下文与语义层。agent 以你的 schema 为依据，ClickHouse 执行查询，答案返回到你团队本来就在其中工作的那个工作区。

![Notion Image 3.png](https://clickhouse.com/uploads/Notion_Image_3_e4b7b6693e.png)

*一个 Notion agent 正在回答自然语言的分析问题，同时展示生成的 SQL 和结果表*

## 构建每日可观测性报告

Custom Agents 可以按计划运行，所以你能把一次性提问变成存进 Notion 数据库的周期性报告。把一个 Custom Agent 指向 [Managed ClickStack](https://clickhouse.com/cloud/clickstack) 服务，让它每天早上总结你的可观测性数据。

给 agent 一个任务和一个触发条件：查询过去 24 小时的错误率、p99 延迟和请求量，然后把摘要写进一个 Notion 页面。agent 对 ClickStack 执行查询、把数字整理好，在你团队上线之前更新好页面。

不用打开仪表盘，也不用重跑查询。

![Notion Image 4.png](https://clickhouse.com/uploads/Notion_Image_4_a258ef6c83.png)

*一个 Notion 页面，里面是 agent 从 ClickStack 服务生成的每日可观测性报告*

## 分析就在团队本来工作的地方

原生 Notion 连接器把 ClickHouse 分析带进了团队用来规划、记录和决策的工作区。Notion 负责上下文与协作，ClickHouse 实时回答数据问题。该连接器目前处于 beta 阶段。

更多信息见 [clickhouse.com/docs/integrations/notion](https://clickhouse.com/docs/integrations/notion)

---

## 总结

- **门槛在两边，不在功能。** ClickHouse Cloud 侧要启用 Remote MCP server，Notion 侧要 Business/Enterprise 套餐；两项都满足，添加连接就是点几下的事。
- **只读是这次集成的核心约束**，14 个工具没有一个能改数据。这让它在安全评审上容易通过，但也意味着它只能做「看」和「算」，不能当运维入口用。
- **授权分两层**：OAuth 决定 agent 能看到哪些组织与服务（不超出你账号本来的权限），逐工具开关决定它能不能自己跑。前者是范围，后者是自主性。
- **真正拉开差距的是定时触发**，而不是自然语言查询。把 agent 指向 Managed ClickStack、每天早上把错误率/延迟/请求量写成页面，等于用一个 Notion 页面替掉了「打开仪表盘」这个动作。
- **语义层来自 Notion 自己的页面与数据库。** agent 的准确度取决于你在这边喂了多少 schema 与业务上下文，而不只取决于 SQL 生成能力。
- **当前仍是 beta。** 适合先在小范围、只读、有人复核的场景里验证，再考虑把周期性报告交给它。
