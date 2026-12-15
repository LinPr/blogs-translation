# ClickHouse 成为 ChatGPT Work 中 Data agent 的首发合作伙伴

> 原文标题：ClickHouse is a launch partner for the Data agent in ChatGPT Work
> 原文链接：https://clickhouse.com/blog/chatgpt-data-plugin
> 发布日期：2026-09-10

---

## 核心要点

- OpenAI 于 2026 年 9 月 10 日推出 ChatGPT Work 的 Data agent，ClickHouse 插件是它首批接入的数据源之一，与 ChatGPT、Codex 共用一个插件目录。
- 插件由两部分组成：ClickHouse Cloud 全托管的 Remote MCP server（13 个只读工具）+ Apache 2.0 许可的 ClickHouse Agent Skills（编码建表、查询优化、数据摄入的最佳实践）。
- 认证走 OAuth，不需要创建 API key、不需要往 ChatGPT 里粘贴凭据，权限自动收敛到该 ClickHouse Cloud 用户可见的组织与服务范围。
- 所有 MCP 工具都带 `readOnlyHint: true`，因此 ChatGPT 里的仪表盘永远不可能变成写入 ClickHouse 的通道。
- 插件天然适合 agent 的「查询链」负载：一次提问往往触发列库、查列、采样、聚合、同比、下钻等 5–20 次连续查询，每次都是亚秒级才能保持交互感。
- 前提条件：ClickHouse Cloud 服务需开启 Remote MCP server（端点 `https://mcp.clickhouse.cloud/mcp`），ChatGPT 工作区需允许插件。

## 导读

这是一篇产品发布公告：OpenAI 在 ChatGPT Work 里上线了 Data agent，而 ClickHouse 作为数据基础设施侧的首发合作伙伴一起亮相。文章讲清了三件事——插件里到底装了什么（MCP server 的 13 个只读工具加上开源 Agent Skills）、怎么在 ChatGPT 里装上并授权、以及从「用自然语言提问」到「生成交互式仪表盘」的完整链路。读完你能判断这套组合适不适合自己的团队，也能明白为什么 ClickHouse 强调「只读」和「OAuth 作用域」这两个设计约束。

---

## 摘要

ClickHouse 是 [ChatGPT Work 中的 Data agent](https://openai.com/business/plugins/data/) 的首发合作伙伴，[ClickHouse 插件](https://chatgpt.com/plugins/plugin_asdk_app_6a57330f603c8191928119af462402b2?q=clickhouse) 已上架 ChatGPT 与 Codex 共享的插件目录。通过 OAuth 把它连到 ClickHouse Cloud，你就能用自然语言就自己的数据提问，并把答案变成报告和交互式仪表盘。

我们正在朝 [agentic analytics](https://clickhouse.com/blog/agent-facing-analytics) 和 [Agentic Data Stack](https://clickhouse.com/ai) 的方向建设。[ClickHouse Remote MCP server](https://clickhouse.com/docs/products/cloud/features/ai-ml/mcp/remote-mcp) 把 ClickHouse 接到开发者、分析师和业务团队已经日常使用的工具里。

2026 年 9 月 10 日，OpenAI [发布](https://openai.com/index/put-data-to-work/) 了全新的 [Data agent](https://openai.com/business/plugins/data/)，为 ChatGPT Work 带来了 agentic 仪表盘、更完善的管理员控制以及改进的数据连接能力。[ClickHouse 插件](https://chatgpt.com/plugins/plugin_asdk_app_6a57330f603c8191928119af462402b2?q=click) 就是它首批接入的数据连接之一。这个插件把 Remote MCP server 与开源的 [ClickHouse Agent Skills](https://github.com/ClickHouse/agent-skills) 打包成一个条目，ChatGPT Work 和 Codex 都从共享的插件目录里呈现它。用 OAuth 连上 ClickHouse Cloud 之后，ChatGPT Work 就能浏览你的 schema、查询你的数据，并基于查询结果构建仪表盘。

## 把 ClickHouse 加到 ChatGPT 里 {#add_clickhouse_to_chatgpt}

在 ChatGPT Work 里打开 Plugins，找到 [ClickHouse](https://chatgpt.com/plugins/plugin_asdk_app_6a57330f603c8191928119af462402b2?q=click)，选择 Install plugin。ChatGPT Work 会启动连接流程；选择 Connect，然后用你的 ClickHouse Cloud 凭据登录。OAuth 流程会把访问范围限定在你的 ClickHouse Cloud 用户可见的组织与服务之内，因此无需创建 API key，也没有任何东西需要粘贴进 ChatGPT Work。工作区管理员也可以在 Workspace settings 的 Plugins 下，把该插件开放给符合条件的成员，或者直接替他们安装。

**前提条件**：你需要一个已启用 Remote MCP server 的 ClickHouse Cloud 服务，以及一个已启用插件功能的 ChatGPT 工作区。要在组织中启用该服务器，请在 ClickHouse Cloud 控制台打开你的服务，选择 Connect，再选 MCP 并打开开关，具体步骤见 [安装指南](https://clickhouse.com/docs/products/cloud/features/ai-ml/mcp/remote-mcp)。端点是 `https://mcp.clickhouse.cloud/mcp`。

![ClickHouse 插件在 ChatGPT 插件目录中的条目，带有 Install plugin 按钮](https://clickhouse.com/uploads/chatgpt_data_sep2026_image3_5032c09b85.png)

*ChatGPT 插件目录中的 ClickHouse 插件。*

## 插件里有什么 {#whats_in_the_plugin}

插件分两部分。第一部分是 [Remote MCP server](https://clickhouse.com/docs/products/cloud/features/ai-ml/remote-mcp)，它在 ClickHouse Cloud 中完全托管，对外暴露 13 个工具，用于列出数据库与表、检查 schema、执行 `SELECT` 查询，以及读取服务、备份、[ClickPipes](https://clickhouse.com/docs/integrations/clickpipes) 和账单信息。每个工具都是只读的，并在 MCP 元数据中带有 `readOnlyHint: true`，所以插件里的任何操作都无法修改数据，也无法更改服务的配置。

第二部分是 [ClickHouse Agent Skills](https://clickhouse.com/blog/introducing-clickhouse-agent-skills)，即我们在 GitHub 上维护、采用 Apache 2.0 许可的技能集。它们把我们的工程师与社区积累下来的 ClickHouse 最佳实践固化下来，覆盖表设计、查询优化和数据摄入，让模型在为你写 SQL 时遵循这些实践。在同样上架了该条目的 Codex 中，这些技能还会指导 Codex 针对你的服务写出的代码——从表设计到数据摄入——而 MCP server 本身始终保持只读。

> 💡 **译注**：为什么插件要拆成「MCP server + Skills」两半？因为这两者解决的是不同层面的问题。MCP server 是**能力边界**：它决定模型物理上能做什么，13 个工具、全部只读，这条边界由服务端强制执行，模型越不过去。Skills 是**行为规范**：它决定模型在能力边界内怎么做才不踩 ClickHouse 的坑（比如 `ORDER BY` 选错、分区粒度太细、用小批量高频写入打死 OLAP）。只把工具给模型而不给规范，模型照样能写出让集群抖动的查询；只给规范不给工具，模型连表都看不到。两者配套，才是「可信的 agent 数据访问」。

## 用自然语言提问 {#ask_questions_in_plain_language}

连接完成后，在对话中提及 ClickHouse 插件并提问即可。「我的生产服务上有哪些数据库和表？」会调用 [`list_databases` 与 `list_tables`](https://clickhouse.com/docs/products/cloud/features/ai-ml/remote-mcp#available-tools)。「最近七天各国用户的平均会话时长是多少？」会变成一条带 `GROUP BY` 的 `SELECT`，通过 `run_select_query` 执行，agent 再基于结果继续推理。后续追问会复用同一段上下文，所以「再按设备类型拆一下」会在同一个对话里作为第二条查询执行。每条查询都跑在你的 ClickHouse Cloud 服务上，因此答案的新鲜度与你的数据摄入同步。

插件也覆盖服务本身。「我的组织上周花了多少钱？」会调用 `get_organization_cost`，「这个服务上配置了哪些 ClickPipes？」会调用 `list_clickpipes`。

![一段 ChatGPT 对话，用自然语言就 ClickHouse 数据提问，由 ClickHouse 插件返回答案](https://clickhouse.com/uploads/chatgpt_data_sep2026_image4_c54b1a04b9.png)

*向 ChatGPT 提一个问题，由 ClickHouse 插件通过查询 ClickHouse Cloud 来回答。*

## 从答案到仪表盘 {#from_answer_to_dashboard}

让 ChatGPT Work「把这做成给增长团队看的仪表盘」，Data agent 就会基于查询结果构建一个交互式仪表盘，并套用符合你公司品牌风格的样式。因为插件是只读的，ChatGPT 里的仪表盘永远不会成为写进 ClickHouse 的路径，访问权限也始终收敛在所连接的 ClickHouse Cloud 用户可见的组织与服务范围内。

![在 ChatGPT Work 中，基于 ClickHouse 查询结果构建的交互式仪表盘](https://clickhouse.com/uploads/chatgpt_data_sep2026_image2_c63c9c18ff.png)

*ChatGPT Work 中基于 ClickHouse 数据构建的仪表盘。*

> 「企业需要看清正在发生什么，并迅速用洞察采取行动。把 ClickHouse 接入 ChatGPT Work，就是把实时分析直接摆到所有做决策的业务用户面前，无论决策大小。他们可以探索数据、用自然语言提问、直接从 ClickHouse 拿到答案，再把这些答案带进团队在用的报告和仪表盘。」
>
> Ryadh Dahimene，ClickHouse AI/ML 产品管理总监

> 「实时数据只有在做决策的人能亲自探索它时才最有用。我们与 ClickHouse 的合作帮助业务团队理解正在发生的变化，并用自然语言构建自己的仪表盘，不必写 SQL，也不必等一份新报表。」
>
> Arpan Shah，OpenAI 技术垂直业务总经理

## 在提问发生的地方做实时分析 {#realtime_analytics_where_the_questions_get_asked}

agent 很少只查一次就停。像「上周注册量有什么变化」这样的请求，会变成一串查询：列出表、检查列、采样几行、聚合、与上一周对比、再下钻到看起来异常的地区。如果这串查询里的每一次都很慢，对话就会卡住，提问的人就回去开工单了。ClickHouse 正是为「对持续摄入的数十亿行数据做亚秒级分析查询」而构建的，这也是这串查询能保持交互感的原因。OpenAI 自己就用 [ClickHouse 做 PB 级可观测性](https://clickhouse.com/blog/why-openai-uses-clickhouse-for-petabyte-scale-observability)。

ChatGPT Work 负责对话和仪表盘；ClickHouse 负责回答数据问题，范围限定在所连接用户被允许看到的范围内。该插件已上架 ChatGPT Work 与 Codex 的插件目录，可用性取决于你的 ChatGPT 套餐与工作区设置。

更多信息见 [clickhouse.com/docs/products/cloud/features/ai-ml/mcp/remote-mcp](https://clickhouse.com/docs/products/cloud/features/ai-ml/mcp/remote-mcp)，或者到 [ClickHouse 社区 Slack](https://clickhouse.com/slack) 告诉我们你做了什么。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1936-get-started-today-sign-up&utm_blogctaid=1936)

---

## 总结

- **定位是「人在哪儿问，就在哪儿答」**。ClickHouse 这次不是发布一个新界面，而是把查询能力塞进 ChatGPT Work 和 Codex——业务用户已经待着的地方。
- **只读是硬约束，不是宣传话术**。13 个工具全部带 `readOnlyHint: true`，仪表盘只能消费查询结果，不可能反向写入生产库。
- **OAuth 作用域替代了 API key**。权限收敛到 ClickHouse Cloud 用户可见的组织与服务，少了凭据分发与轮换这一整类风险。
- **Skills 决定输出质量**。同样的 MCP 工具，配上固化下来的建模与查询规范，生成的 SQL 才不会在小批量写入、`ORDER BY`、分区粒度上踩坑。
- **适合的业务边界**：给非工程角色做探索式分析与自建仪表盘很合适；需要写入、需要事务、需要精细行级权限的正式应用，仍然应该走自己的应用层与查询网关。
- **一个容易忽略的前提**：先在 ClickHouse Cloud 里把服务的 Remote MCP server 打开，否则装完插件也连不上。
