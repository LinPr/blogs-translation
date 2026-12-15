# 离 Agentic Analytics 更近一步：Ask AI agent 与 Remote MCP server 进入 beta

> 原文标题：One step closer to Agentic Analytics: Ask AI agent & Remote MCP server beta launch
> 原文链接：https://clickhouse.com/blog/agentic-analytics-ask-ai-agent-and-remote-mcp-server-beta-launch
> 发布日期：2026-07-28

---

## 核心要点

- ClickHouse Cloud 同时放出两个 beta 特性：控制台内嵌的 **Ask AI agent**，以及面向 ClickHouse Cloud 的 **remote MCP server**。
- **Ask AI** 让你用自然语言描述需求，直接拿到查询、可视化或摘要，并能把当前标签页、已保存查询、schema 细节、dashboard 等上下文带进去提高准确度。
- Ask AI 内嵌了一个 **Docs AI** 子 agent，专门回答 ClickHouse 文档问题（如「如何配置 materialized view」「ReplacingMergeTree 和 AggregatingMergeTree 有什么区别」），给出代码示例和文档链接。
- **Remote MCP server** 用 OAuth 鉴权、由 ClickHouse Cloud 全托管，外部 agent 可以列库列表、检查 schema、执行**只读且有范围限制的 SELECT**，无需自建基础设施。
- 传统自托管 MCP Server 仍在维护，PyPI 安装，累计下载量已**超过 22 万次**。
- 内部工具 Dwaine 落地约一个月后，ClickHouse 内部用户**单日生成超过 1500 万个 LLM token**；作者认为降幻觉最有效的办法是给足上下文（例如用 SQL `COMMENT` 给表和列写注释）。

## 导读

这是一篇发布公告，但它回答的问题比一般公告具体：Agent 要查分析库，到底卡在哪一步。作者的判断是卡在「接入成本」和「上下文质量」两件事上，于是两个 beta 特性分别对准一头——Ask AI 把人留在控制台里，用当前打开的页面上下文换准确度；Remote MCP server 把外部工具（编辑器、CLI agent、Claude 这类通用助理）接进来，用 OAuth 和只读 SELECT 换安全。文章还给了一个内部数据点：Dwaine 上线一个月后单日 1500 万 token，说明这类入口一旦可用，使用量会快速上来。读完你能判断该选控制台内嵌还是外部接入，也会知道在这个阶段降幻觉该往哪个方向用力。

---

## ClickHouse Cloud 里的「Ask AI」 agent

「Ask AI」 agent 是一个开箱即用的体验，让用户对托管在 ClickHouse Cloud 服务中的数据发起复杂分析任务。用户不必写 SQL 或逐个点 dashboard，只要用自然语言描述自己在找什么。助手会返回生成的查询、可视化或摘要，并且可以纳入当前活动的标签页、已保存的查询、schema 细节和 dashboard 等上下文来提高准确性。它被设计成一个内嵌助手，帮助用户快速从问题走到洞察、从提示走到可用的 dashboard 或 API。

![Ask AI 界面演示](https://cms.clickhouse-dev.com:1337/uploads/ask_ai_d57107b308.gif)

这一体验还内嵌了一个「Docs AI」子 agent，可以直接在控制台里就 ClickHouse 文档提问。用户不用在几百页文档里翻找，可以直接问「How do I configure materialized views?」或者「What's the difference between ReplacingMergeTree and AggregatingMergeTree?」，然后拿到精确的答案，附带相关代码示例和源文档链接。

![Docs AI 子 agent 回答文档问题](https://cms.clickhouse-dev.com:1337/uploads/image_2_unnamed_c7b0c3ac51.png)

## Remote MCP Server 集成

不过，并非所有用户都通过 Cloud 控制台与 ClickHouse 交互。例如，很多开发者直接在自己偏好的代码编辑器或 CLI agent 里工作，或者通过自定义环境连接数据库；另一些人则把大部分探索工作交给 Anthropic Claude 这类通用 AI 助理。这些用户，以及代表他们行动的 agentic 负载，需要一种无需复杂配置和自建基础设施就能安全访问和查询 ClickHouse Cloud 的方式。

![在编辑器里连接 ClickHouse](https://cms.clickhouse-dev.com:1337/uploads/image_3_936c8d05a0.png)

ClickHouse Cloud 中新的 remote MCP server 能力正是为此而生：它暴露一个标准接口，外部 agent 可以用它获取分析上下文。MCP，即 [Model Context Protocol](https://modelcontextprotocol.io/docs/getting-started/intro)，是 LLM 驱动的 AI 应用访问结构化数据的标准。借助这一集成，外部 agent 可以列出数据库与表、检查 schema，并执行有范围限制的只读 SELECT 查询。鉴权通过 OAuth 完成，server 由 ClickHouse Cloud 全托管，因此无需任何配置或维护。

这让 agentic 工具更容易接入 ClickHouse 并取到所需数据，无论是用于分析、摘要、代码生成还是探索。

![Cursor 中通过 MCP 查询 ClickHouse](https://cms.clickhouse-dev.com:1337/uploads/mcp_cursor_125691e256.gif)

{{< figure src="/images/posts/clickhouse/blog-0053-agentic-analytics-ask-ai-agent-and-remote-mcp-server-beta-launch/01-compare.svg" caption="两条接入路径的分工：Ask AI 留在 ClickHouse Cloud 控制台内、直接复用当前页面上下文；Remote MCP server 走 OAuth + 只读 SELECT，把编辑器、CLI agent 和通用 AI 助理接进来。" >}}

> 💡 **译注**：为什么要单独做一个 remote 版本，而不是让大家继续用 PyPI 上的自托管 MCP server？差别不在协议，而在信任边界。自托管版本需要你自己保管数据库凭据、自己架一个进程、自己控制它能查什么；remote 版本把这三件事都收进 ClickHouse Cloud：OAuth 决定「谁能连」，只读 SELECT 加范围限制决定「连上能做什么」，托管则免掉了运维。代价是你必须把 agent 的访问路径指向 ClickHouse Cloud，自建部署仍然只能用自托管版本。

请注意我们也提供了一个「传统」的 ClickHouse MCP Server，可用于自管理部署，通过 PyPI 安装。截至写作时，它的下载量已[超过 22 万次](https://clickpy.clickhouse.com/dashboard/mcp-clickhouse)。

[https://github.com/ClickHouse/mcp-clickhouse](https://github.com/ClickHouse/mcp-clickhouse)

## 缩短洞察时间

Ask AI 和 remote MCP server 这类特性直接影响从数据中提取洞察的速度。传统分析工作流常常涉及多次交接：数据工程师写查询、分析师做 dashboard、业务用户解读结果。每一步都引入以小时或天计的延迟。

有了这些 agentic 能力，这条时间线压缩到秒或分钟。产品经理可以问「上周流失率飙升的原因是什么？」，然后立刻不只拿到答案，还拿到背后的查询、一张可视化，以及值得进一步探索的后续问题。

这与我们在 ClickHouse 自身的经验高度一致。六个月前，我们推出了 Dwaine（Data Warehouse AI Natural Expert）：一个让团队通过自然语言查询业务数据的内部 agent。从那时起，「我们当前的收入是多少？」「这个客户怎么在使用我们的产品？」「客户遇到了什么问题？」「我们的网站流量和转化率如何？」这类问题都能即刻得到回答。Dwaine 改变了内部团队获取洞察的方式，消除了 SQL 查询和数据请求的瓶颈。采用率随即跟上：例如在推广约一个月后，ClickHouse 内部用户在 Dwaine 上单日生成了超过 1500 万个 LLM token。

![Dwaine 首三个月的每日 token 数](https://cms.clickhouse-dev.com:1337/uploads/image_5_9cbcd1cc6f.png)

*DWAINE 的前 3 个月——每日 Token 数*

如果你想体验它是什么样子，我们推荐访问 [llm.clickhouse.com](https://llm.clickhouse.com)，那是我们的公开演示 agent，代号 [AgentHouse](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp)，通过 agentic 接口暴露公开可用的数据集。

最后，虽然让回答扎根于实时数据有帮助，但 AI agent 并非对幻觉免疫：模型会以很高的自信生成错误信息。我们在 ClickHouse 内部运行 agent 的经验告诉我们，最好的补救是给 LLM 提供尽可能多、尽可能准确的上下文。这可以通过用 SQL [COMMENT](https://clickhouse.com/docs/sql-reference/statements/alter/column#comment-column) 语法给表加注释来实现，也可以在聊天中、或在 LLM 会话的 system prompt 里提供更多上下文。

## 结论

Ask AI 与 remote MCP server 的 beta 发布，是我们朝 agentic analytics 体验愿景迈出的一步。通过让 ClickHouse 原生地对交互式用户（自然语言）和第三方 agent（MCP）都可访问，我们想减少传统上横在问题和答案之间的摩擦。你可以在文档里读到更多： [Ask AI](https://clickhouse.com/docs/use-cases/AI_ML/AIChat)、[Remote MCP server](https://clickhouse.com/docs/use-cases/AI/MCP/remote_mcp)。

一如既往，发布 beta 特性时我们很希望收到你的反馈和意见，因为这是改进的唯一途径！你可以通过这个[表单](https://clickhouse.com/company/contact)或我们的[社区 Slack](https://clickhouse.com/slack)联系我们。

## 总结

- **两个 beta 分别解决「人」和「工具」两条入口**：Ask AI 面向留在控制台里的用户，Remote MCP server 面向编辑器、CLI agent 和通用 AI 助理；后者的价值在于把凭据管理和权限边界都收进 ClickHouse Cloud。
- **上下文比模型更重要**：Ask AI 会把活动标签页、已保存查询、schema、dashboard 一并带进上下文，作者也用内部经验说明——降幻觉最有效的办法是给足上下文，比如用 SQL `COMMENT` 给表加注释。
- **只读是默认安全姿态**：remote MCP server 只允许列出数据库与表、检查 schema、执行有范围限制的只读 SELECT，配合 OAuth 鉴权，这是它能公开托管的前提。
- **自托管版本仍然存在且被广泛使用**：PyPI 上的 `mcp-clickhouse` 下载量已超过 22 万次，自建部署场景不会被 remote 版本替代。
- **采用曲线很陡**：内部 Dwaine 推广约一个月后单日 1500 万 token，说明对话式查数入口一旦建立，使用量会迅速成为常态化负载——这也意味着要提前考虑并发与成本。
