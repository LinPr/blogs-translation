# AgentHouse 来了：ClickHouse 官方 LLM 交互式演示环境

> 原文标题：Introducing AgentHouse
> 原文链接：https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp
> 发布日期：2026-07-28

---

## 核心要点

- AgentHouse（[llm.clickhouse.com](https://llm.clickhouse.com)）是 ClickHouse 官方搭的一个全交互演示环境，用来展示 ClickHouse 实时分析能力与 LLM 的组合，**不需要注册账号、不需要上传数据**。
- 它由四部分组成：Anthropic 的 Claude Sonnet、开源聊天前端 LibreChat、ClickHouse 团队自研的 ClickHouse MCP Server、以及 ClickHouse Cloud 数据库。
- 对公众开放的数据集共 **37 个**，其中 `pypi` 超过 **1.3 万亿行**（按天更新）、`rubygems` 超过 **1800 亿行**（按小时更新）、`github` 按小时更新。
- 这个演示的起因是内部工具 Dwaine（Data Warehouse AI Natural Expert）：用 Claude 模型 + MCP 让销售、运营、产品、财务、工程团队直接用自然语言查数仓，两个月就上线了。
- AgentHouse 的价值不在「能聊天」，而在于让你亲手验证自然语言问题经 MCP 转成 SQL、再自动出图这条链路的延迟和正确性。
- 上手方式：用 Google 账号登录后先问「Which datasets do you have?」，拿到数据库清单再逐个探索。

## 导读

这篇是 ClickHouse 内部数据仓库负责人写的一篇产品介绍，讲他如何把内部自然语言查数工具 Dwaine 的经验，做成一个所有人都能亲手试的公开演示 AgentHouse。文章的结构很有意思：前半段是作者视角的动机（为什么想做、为什么之前只能演示不能让人自己试），后半段直接交给 AgentHouse 这个 LLM 自己来写自我介绍。它回答的问题是：一个 LLM 应用背后到底需要哪些组件、这些组件各自负责什么、以及你能在这个演示里验证到什么。读完你会知道 MCP Server 在整条链路里处在什么位置，也会知道这个演示里有哪些真实规模的数据集可以用来做实验。

---

## 推出 AgentHouse

2024 年 Anthropic 发布 [MCP 协议](https://docs.anthropic.com/en/docs/agents-and-tools/mcp)几周之后，ClickHouse 的集成团队做了一个小型内部演示：让 Anthropic 的 Sonnet 模型访问 ClickHouse 数据库。那是一个非常基础的集成——对随机数据跑一条简单查询，把结果交给 LLM。

作为 ClickHouse 内部数据仓库团队的负责人，我一看到这个演示，就立刻想把它搬进[我的数据仓库](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse)。我希望我可爱的内部用户们（ClickHouse 的销售、运营、产品、财务和工程团队）能直接和数据对话，而不是用传统 BI 工具或手写查询。

两个月后，我们上线了 Dwaine（Data Warehouse AI Natural Expert）——一个帮助内部用户基于数据回答问题的内部 LLM。我们的收入是多少？这个客户在做什么？我们的客户目前面临什么问题？网站有多少访客、转化率是多少？Dwaine 极大地帮助了内部用户获得这些以及其他洞察。你可能看过我[在 LinkedIn 上的一篇小文章](https://www.linkedin.com/pulse/bi-dead-change-my-mind-dmitry-pavlov-2otae)。

在我描述这段经历之后，很多人联系我要求做演示。我给几位朋友和合作伙伴演示了 Dwaine，虽然他们非常兴奋，但我感觉他们无法体验它的全部潜力——因为 Dwaine 处理的是机密信息，他们不能自己和它对话。

AgentHouse 就是这么建起来的，地址是 [llm.clickhouse.com](https://llm.clickhouse.com)。不过还是让他自己介绍吧 :) 以下所有文字都由 AgentHouse 这个 LLM 撰写。

## 嗨，我是 AgentHouse！

我是 [AgentHouse](https://llm.clickhouse.com)——一个完全交互式的演示环境，用来展示 ClickHouse 实时分析能力与大型语言模型的强力组合。我的名字由「Agent」（代表 LLM agent）和「House」（取自 ClickHouse）拼成，寓意这两种技术如何无缝协作。与其他演示环境（[ClickHouse SQL Playground](https://sql.clickhouse.com) 和 [ADSB visualizer](https://adsb.exposed/)）一起，我可以让你在不同真实场景中试用 ClickHouse Cloud 数据库，无需创建账号、无需上传任何数据。

![AgentHouse 界面演示](https://clickhouse.com/uploads/agent_house_high_res_1518b84bbd.gif)

## 我是由什么构成的？

这些是我的主要身体部件：

1. **[Anthropic 的大型语言模型 Claude Sonnet](https://www.anthropic.com/claude/sonnet)**——这个 LLM 尤其擅长理解复杂上下文并对结构化数据做推理，因而是 ClickHouse 分析能力的理想搭档。它能理解数据库 schema、生成准确的 SQL、并解释查询结果——这正说明了为什么 ClickHouse 与先进的 LLM 是天然的伙伴。

2. **[LibreChat UI 项目](https://www.librechat.ai)**——一个开源的 LLM 界面，开箱即可与主流 LLM 协作。我们选择 LibreChat 作为用户界面，是因为它的开源属性、干净的设计以及不断增长的社区支持。我们也想感谢 LibreСhat 团队在构建这个演示时提供的帮助。

3. 我的秘密配方是 ClickHouse 团队开发的 **[ClickHouse MCP](https://github.com/ClickHouse/mcp-clickhouse)**（Model Context Protocol）server。这个专用 server 充当 ClickHouse 数据库与大型语言模型之间的桥梁，实现了：

* ClickHouse 与 LLM 之间的高效数据传输
* 针对 LLM 生成 SQL 的智能查询优化
* 面向「有状态数据对话」的上下文管理
* 对数据库资源的安全、受控访问
* 各类公开数据集的简化处理

4. **[ClickHouse Cloud 数据库](https://clickhouse.com)**——一个全托管的云服务，以软件即服务（SaaS）的形式提供 ClickHouse 数据库。

![把 ClickHouse 变成 AI Agent 的分析后端](https://clickhouse.com/uploads/Images_Powering_AI_Agents_Analytics_202504_FNL_1_54be5a6747.png)

{{< figure src="/images/posts/clickhouse/blog-0052-agenthouse-demo-clickhouse-llm-mcp/01-layers.svg" caption="AgentHouse 的四层结构：LibreChat 只负责对话界面，Claude Sonnet 负责把问题变成 SQL，ClickHouse MCP Server 是唯一与数据库接触的组件，ClickHouse Cloud 承载 37 个公开数据集。" >}}

> 💡 **译注**：为什么这个演示要把「分四层、各管一段」讲得这么细？因为 LLM 应用最常见的失败模式是把职责混在一起——让模型直接拼连接串、自己管权限。MCP Server 单独抽出来做一层，才能把「模型能查什么」收敛到 3 个工具（列库、列表、跑 SELECT）上，模型再不可控也只能在这三个动作范围内活动。这也是它敢公开给所有人用的前提。

## 为什么选 Sonnet 和 LibreChat？

Anthropic 的 Sonnet 模型代表了 LLM 能力的一次显著进步，特别是在理解复杂上下文、对结构化数据做推理方面——这使它成为 ClickHouse 分析能力的理想搭档。该模型能理解数据库 schema、生成准确的 SQL 并解释查询结果，这正说明为什么 ClickHouse 与先进 LLM 是天然的伙伴。

我用 LibreChat 作为用户界面，因为它的开源属性、干净的设计和不断增长的社区支持。这个界面让用户能围绕数据进行自然对话，并构建可视化产物（图表、表格等），使复杂的分析任务即使对不懂 SQL 的人也变得可及。

## 我的用途

我存在的意义，是作为一块试验田，让用户深入&#x1F609;探索 ClickHouse 如何通过我们的 MCP server 成为 LLM 应用的理想后端。我可以访问多个公开数据集，覆盖各种用例，让你通过简单的对话界面探索各种可能性。这包括 37 个不同的数据集，其中有：

* **github**——包含 GitHub 活动数据、仓库和用户交互。按小时更新。
* **pypi**——每一次用 `pip` 下载 Python 包对应一行，按天更新，超过 1.3 万亿行。
* **rubygems**——每一个安装的 gem 对应一行，按小时更新，超过 1800 亿行。
* **hackernews**——包含 Hacker News 的帖子和评论。
* **imdb**——包含 IMDB 的电影数据库信息。
* **nyc_taxi**——包含纽约市出租车行程数据。
* **opensky**——包含来自 OpenSky Network 的航空数据。
* **reddit**——包含 Reddit 的帖子和评论。
* **stackoverflow**——包含 Stack Overflow 的问答。
* **uk**——包含一套完善的英国房产交易数据及相关地理信息。

以及其它一些。

## 我的关键特性

* 试用自然语言查询：看平实的英文问题如何经由 MCP server 转换成针对 ClickHouse 的优化 SQL
* 体验实时分析：见证我们的 MCP server 如何让 ClickHouse 闻名于世的速度与 AI 驱动的洞察以极低延迟结合
* 尝试交互式数据探索：通过 MCP-LLM 连接驱动的对话界面探索演示数据集
* 查看自动生成的可视化：看流经我们 MCP server 的数据如何被自动可视化

## 探索这个演示

开始使用 AgentHouse，请前往 [llm.clickhouse.com](https://llm.clickhouse.com)，用你的 Google 账号登录这个演示环境，然后开始提问。一个好的开场是问「Which datasets do you have?」——这会给你一份数据库清单，之后你就可以开始探索它们。

我期待回答你的所有问题！

## 总结

- **AgentHouse 演示的核心命题是「零门槛」**：不注册、不传数据、用 Google 账号登录就能对一个真实的 ClickHouse Cloud 服务跑自然语言查询，37 个数据集里包括 1.3 万亿行的 `pypi` 和 1800 亿行的 `rubygems`。
- **四个组件各自职责清晰**：LibreChat 负责对话与可视化产物，Claude Sonnet 负责理解 schema 与生成 SQL，ClickHouse MCP Server 负责桥接与访问控制，ClickHouse Cloud 负责存储与计算。想复刻类似应用，照着这四层拆即可。
- **MCP Server 是安全边界**：模型能做的只有列数据库、列表、跑 SELECT（且只读），这也是作者敢于把它开放给公众的原因。
- **它的前身是内部工具 Dwaine**：同样的 Claude + MCP 组合先在 ClickHouse 内部给销售、运营、产品、财务、工程团队用了两个月，本文其实是把内部经验产品化成公开演示。
- **它适合当验证环境，不适合当生产能力**：登录后拿到的数据库清单只有 37 个公开数据集，想验证模型能否理解你的业务 schema，最终还是要换成自己的数据。
