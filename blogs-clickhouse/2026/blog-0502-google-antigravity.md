# 在 Google Antigravity 中使用 ClickHouse MCP server

> 原文标题：Using the ClickHouse MCP server with Google Antigravity
> 原文链接：https://clickhouse.com/blog/google-antigravity
> 发布日期：2026-07-28
> 原文作者：Dustin Healy

---

## 核心要点

- ClickHouse MCP server 可以直接接进 Google Antigravity：Antigravity 原生支持 MCP，在 MCP Store 里选中 ClickHouse 点安装，浏览器走一遍 OAuth 就完成接入。
- 授权后 agent 按你的账号权限拿到 organizations、services、databases、tables 的**只读**访问，可以在你的数据上跑高速分析查询。
- 连接建立后 agent 会主动调 `get_services_list`、`list_tables` 等工具自己摸清数据在哪、长什么样，不需要你手工喂 schema。
- 自然语言提问由 Antigravity 翻成 ClickHouse SQL，再通过 `run_select_query` 执行；ClickHouse 的速度让「和数据实时对话」这件事成立。
- Artifacts 能把结果渲染成 React 交互图表，而且 agent 会在集成浏览器里点选、截图、录屏来验证自己刚生成的图表确实显示正确。
- Comments on Artifacts 支持在图表上拖框提问，agent 带着这块视觉上下文重新查库并原地更新 Artifact——传统上这要走 JIRA 工单、数据工程师与业务分析师之间的交接和一堆截图。

## 导读

这篇文章回答一个很具体的问题：把 ClickHouse 交给一个 AI 原生 IDE 之后，从「问一句话」到「拿到一张能点、能追问的图」中间到底发生了什么。作者用 UK 房产成交数据走了一遍完整流程：OAuth 授权、agent 自动发现表结构、自然语言转 SQL、生成 React 图表、再在图表上拖框追问，最后原地更新报表。读完之后你会明白 ClickHouse MCP server 在这里扮演的不是「又一个数据库连接器」，而是把发现、查询、可视化、验证四件事串成闭环的那一层，也会明白为什么它把权限刻意收在只读。

At ClickHouse，我们正在推进[面向智能体的分析愿景](https://clickhouse.com/blog/agent-facing-analytics)，并构建 [Agentic Data Stack](https://clickhouse.com/ai)。[ClickHouse MCP server](https://github.com/clickhouse/clickhouse-mcp) 是这个愿景中的关键一环，它让 ClickHouse 能接入最新最好的开发者工具，把最快的分析体验带到开发者工作的任何地方。

这篇文章里，我会演示如何把 ClickHouse MCP server 接入 Google [Antigravity](https://antigravity.google/)——一个智能体式开发平台。

## 把 ClickHouse MCP server 加进 Antigravity {#adding_the_clickhouse_mcp_server_to_antigravity}

[Antigravity 开箱即支持 MCP](https://antigravity.google/docs/mcp#connecting-custom-mcp-servers)，所以添加 ClickHouse MCP server 很直接。

在 Antigravity 编辑器里，[打开编辑器侧栏顶部「…」下拉菜单中的 MCP Store 面板](https://antigravity.google/docs/mcp#how-to-connect)。在服务器列表里选中 ClickHouse 并点击 Install。浏览器会通过 OAuth 把你重定向到 ClickHouse 登录页，完成这次连接的认证。

![Antigravity 的 MCP Store 中安装 ClickHouse MCP server](https://clickhouse.com/uploads/antigravity_mcp_apr2026_image1_d75a9c1887.png)

连接建立之后，**Antigravity 的 agent 会依据你的账号权限，获得对你所属组织、服务、数据库和表的只读访问**，从而代你执行高速分析查询。

> 💡 **译注**：这里的「只读」不是保守，而是把风险前置消掉。一个会自动把自然语言翻译成 SQL 并直接执行的 agent，一旦拿到写权限，最坏情况不是查错数据，而是 `ALTER`/`DROP` 掉生产表——而这类错误在对话里根本看不出来，用户只会看到「操作成功」。MCP server 把权限钉在只读，等于让「模型幻觉 + 手滑确认」这一组合最多只损失一次查询时间；真要写入，仍得回到人手里走 ClickHouse 自己的客户端和权限体系。换句话说，agent 的能力边界由连接器的权限定义，而不是靠提示词里写一句「不要删表」来保证。

## 自动发现 {#automatic_discovery}

MCP 连接激活并通过 OAuth 认证之后，agent 就可以在被提示时调用 ClickHouse MCP server 提供的工具，开始自动发现你的数据在哪里、是什么格式。

![agent 自动探索数据源](https://clickhouse.com/uploads/antigravity_mcp_apr2026_image4_6a8a38eb97.png)

你可以用「有哪些表可用？」或者「给我看看 UK properties 价格表的 schema」这样的提示，agent 会调用 `get_services_list`、`list_tables` 这类工具，先把自己定位并锚定到你的数据结构上。

在这个例子里，我们用的是 `uk_prices_1` 示例数据集，里面有数百万条英国房产交易记录。agent 找出了相关列（`price`、`town`、`district`、`date`），并准备帮我们找出有意义的趋势。

![agent 定位到相关列](https://clickhouse.com/uploads/antigravity_mcp_apr2026_image5_406c3233d4.png)

## 用自然语言分析数据 {#analyse_data_in_natural_language}

ClickHouse MCP server 让你可以用自然语言查询数据，把自然语言翻译成能跑通的 ClickHouse SQL 这件事由 agent 负责。

比如提示「分析伦敦过去十年的房产价格趋势，并与全国平均水平做对比」，Antigravity 会把这句话转换成正确的 SQL 语句，并通过 `run_select_query` 工具执行它。

因为 ClickHouse 本身就是为速度而建的，查询结果返回很快，你可以和自己的数据实时对话。

{{< figure src="/images/posts/clickhouse/blog-0502-google-antigravity/01-flow.svg" caption="一次提问在 Antigravity 里的完整链路：agent 把意图译成 SQL 交给 MCP server 的查询工具，ClickHouse 执行后把结果交给 Artifact 渲染，agent 再回到浏览器里验证渲染结果。" >}}

## 生成 Antigravity Artifacts {#generating_antigravity_artifacts}

你并不局限于纯文本。通过 Artifacts，Antigravity 还能为你的数据生成定制可视化。

比如我们要求把数据做成可视化拆解时，agent 生成了一个基于 React 的交互式图表作为 Artifact。集成浏览器会渲染这个 Artifact，所以我们不用离开 IDE 就能查看。

Antigravity 比「只把生成好的 Artifact 摆给你看」更进一步：它还会测试。agent 用浏览器和图表交互（例如点击 tab），并用截图和录屏观察发生了什么，验证 Artifact 是否正确显示、行为是否符合预期。

![agent 在集成浏览器中检查图表 Artifact](https://clickhouse.com/uploads/antigravity_mcp_apr2026_image3_10410c758b.png)

## 对 Artifact 做交互式迭代 {#interactive_iteration_on_artifacts}

数据分析很少一步到位。

Antigravity 生成可视化之后，我们注意到价格图上有一个峰值，于是好奇——这个峰值是怎么来的？这种趋势在不同房型上一致吗？Antigravity 的 **Comments on Artifacts** 功能允许我们在峰值处拖一个框，带着图表的视觉上下文提出我们的问题。

agent 立刻看到了我们这条评论的上下文，重新查询 ClickHouse 数据库，回答了我们的问题，并更新 Artifact 把新的拆分加进去。

对数据分析工作流来说，能通过和 Artifact 做视觉交互来迭代它，是件相当重要的事。这类迭代传统上意味着 JIRA 工单、数据工程师和业务分析师之间的交接，以及一堆截图。

![在图表上拖框评论，agent 带着视觉上下文重新查询](https://clickhouse.com/uploads/antigravity_mcp_apr2026_image2_ce259cda3a.png)

## 结论 {#conclusion}

ClickHouse MCP server 让 ClickHouse 能接入像 Google Antigravity 这样的 AI 原生 IDE。Antigravity 带来了评论 Artifact 这类创新功能，实现了开发者与数据分析师梦想多年的工作流改进。ClickHouse 与 Antigravity 的组合，为智能体分析（agentic analytics）的未来提供了一个有说服力的样本。

你正在 Google Antigravity 里用 ClickHouse 吗？我们很想听听你的用例！[来我们的 Slack 社区聊聊。](https://clickhouse.com/slack)

---

## 立即开始使用

想看看 ClickHouse 在你的数据上怎么跑？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1420-get-started-today-sign-up&utm_blogctaid=1420)

---

## 总结

- **接入成本几乎为零**：Antigravity 自带 MCP 支持，ClickHouse 在 MCP Store 里是一个可选项，安装 + OAuth 两步就能用，不需要自己写连接器或维护 schema 同步。
- **「自动发现」替代了喂 context 的体力活**：agent 先调 `get_services_list`/`list_tables` 再提问，意味着它是在真实 schema 上工作，而不是靠你贴一堆 DDL 进去猜——这是自然语言查询能不能落地的分水岭。
- **速度是交互式分析的前提**：只有当查询在秒级甚至亚秒级返回时，「追问」才成立；如果一次查询要几十秒，对话式分析就退化成异步报表。
- **Artifacts 的关键不是画图，而是可验证**：agent 用浏览器点选、截图、录屏确认图表行为正确，把「生成的代码看起来对」变成「渲染出来确实对」，这正好补上 LLM 生成前端最容易失效的一环。
- **拖框评论把追问的成本压到接近零**：问题发生在图表的哪个位置，上下文就带着哪个位置；相比截图 + 文字描述 + 交接，这省掉的是最容易被误解的那一段沟通。
- **权限设计决定可行性**：只读、按账号权限收敛，才让「agent 直接替你跑 SQL」在组织里被接受；这条边界是接入前就该确认的第一件事。
