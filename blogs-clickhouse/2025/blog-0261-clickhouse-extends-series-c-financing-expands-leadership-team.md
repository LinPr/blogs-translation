# ClickHouse 扩展 C 轮融资并扩充领导团队以驱动增长

> 原文标题：ClickHouse Extends Series C Financing and Expands Leadership Team to Fuel Growth
> 原文链接：https://clickhouse.com/blog/clickhouse-extends-series-c-financing-expands-leadership-team
> 发布日期：2025-10-07
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 宣布扩展 C 轮融资及相关交易，新投资方包括 Citi Ventures、Insight Partners、Peak XV Partners、Founders Circle Capital、D. E. Shaw Ventures、Adams Street Partners、Rosberg Ventures、Expanding Capital，以及 Brock Purdy、Christian McCaffrey、Kyle Juszczyk 等个人投资者；Altimeter、Bessemer、IVP、BOND、GIC 等现有投资方继续参与。
- 客户数**突破 2000 家**，过去一年 **ARR 增长超过四倍**。
- 新增客户包括 Cyera、Hewlett Packard Enterprise、Insider、Laravel、Masorange、Qualified、Shopmonkey、Supabase；Canva、Harvey、LangChain、Perion、SonyLIV 等长期客户续约。
- AI 公司中采用尤其强劲：Anthropic、LangChain、Meta、Sierra、Vercel、Weights & Biases 都在 ClickHouse Cloud 上跑业务关键系统。
- 平台侧进展：发布 ClickStack 统一可观测性栈、新增 MongoDB CDC、强化 Iceberg/Delta Lake 读写、推出 MCP Server endpoint 与 AskAI Assistant、发布 ClickHouse Private 与面向政府的 FIPS 合规版本。
- 领导团队补充三位高管：CRO Kevin Egan、VP of People Mariah Nagy、CFO Jimmy Sexton。

## 导读

这是一份融资与组织进展的公告：C 轮扩展、客户数破 2000、ARR 一年翻四倍以上，同时补上 CRO、CFO、HRVP 三个高管位置。除了钱和数字，更有价值的是文中列出的产品线进展——ClickStack、MongoDB CDC、Iceberg/Delta Lake、MCP Server 与 AskAI、ClickHouse Private 与 FIPS 版本——它相当于一张「ClickHouse 从分析数据库走向多负载数据平台」的路线快照。

---

![founders.png](https://cms.clickhouse-dev.com:1337/uploads/founders_b7ca2b2d0f.png)

**旧金山 — 2025 年 10 月 7 日 —** 实时分析、数据仓库、可观测性与 AI/ML 领域的领导者 ClickHouse 今日宣布扩展其 C 轮融资及相关交易。新投资方 Citi Ventures、Insight Partners、Peak XV Partners、Founders Circle Capital、D. E. Shaw Ventures、Adams Street Partners、Rosberg Ventures、Expanding Capital，以及 49ers 球员 Brock Purdy、Christian McCaffrey、Kyle Juszczyk 等知名个人加入了本轮，现有投资方 Altimeter、Bessemer Venture Partners、IVP、BOND 和 GIC 继续参与。

公司客户数已突破 2000 家，过去一年 ARR 增长超过四倍。客户采用激增，新增客户包括 Cyera、Hewlett Packard Enterprise、Insider、Laravel、Masorange、Qualified、Shopmonkey 和 Supabase；同时 Canva、Harvey、LangChain、Perion、SonyLIV 等长期客户续约。AI 公司中的采用尤其强劲，Anthropic、LangChain、Meta、Sierra、Vercel 和 Weights & Biases 加入了在 ClickHouse Cloud 上运行业务关键系统的公司名单。

外界对公司势头的认可也在增长。ClickHouse 入选 2025 年 Forbes Cloud 100 榜单，印证了它作为最具创新性和增长最快的私有云公司之一的地位。公司举办了首届用户大会 OpenHouse，汇聚了包括 OpenAI、Anthropic 和 Tesla 在内的客户与合作伙伴。活动包含主题演讲、产品演示与客户成功案例，展示了 ClickHouse 如何在各行各业驱动 AI 与分析举措。承接这股热度，ClickHouse 将再次举办其 AWS re:Invent 派对「HouseParty, the SQL」，由 The Chainsmokers 领衔演出。

公司通过三项关键招聘强化了领导团队。7 月，Kevin Egan 加入担任首席营收官（CRO），他拥有超过二十年的企业销售领导经验，曾在 Atlassian、Slack、Dropbox 和 Salesforce 担任高级职位。8 月，Mariah Nagy 加入担任人力副总裁（VP of People），她在 Weights & Biases、Confluent 和 SurveyMonkey 等高增长公司领导人力团队方面经验深厚。最近，Jimmy Sexton 加入担任首席财务官（CFO），他来自 Snowflake 和 ServiceNow，拥有丰富的财务领导经验。

ClickHouse 在多个用例上持续推进其平台：

- 公司发布了 ClickStack，这是一个高性能可观测性栈，把日志、指标、链路和会话回放统一到单一平台。在实时分析工作负载方面，ClickHouse 新增了 MongoDB Change Data Capture（CDC），使 MongoDB 数据流能够与 ClickHouse 无缝集成以进行分析。
- 在数据仓库方面，数据湖支持的增强改进了读写操作，并针对 Iceberg 和 Delta Lake 优化了性能。
- 为支持构建面向 agent 的应用，ClickHouse 在 ClickHouse Cloud 中引入了 MCP Server endpoint 与 AskAI Assistant，为开发者和团队提供了在 ClickHouse 数据之上快速部署智能、交互式 AI 驱动体验的工具。
- 在所有这些用例之上，数据库持续在向量检索、JSON 支持和全文检索方面演进。
- 考虑到受监管环境的需求，ClickHouse 宣布了 ClickHouse Private——其商业产品的私有云版本——并通过 ClickHouse Government 为监管最严格的环境增加 FIPS 合规。

「我们非常感谢投资方持续的信心与支持，」ClickHouse 首席执行官 Aaron Katz 表示。「这次 C 轮扩展融资将加速我们的使命：让组织能够对海量数据集进行闪电般快速的分析。我们的数据平台为客户提供了应对其最关键规模化用例所需的速度、灵活性与效率，帮助他们在 AI 时代更快地释放价值。」

「ClickHouse 正在改变公司使用数据的方式，」Citi Ventures 的 AI 投资负责人 Vibhor Rastogi 表示。「对快速、交互式分析的需求从未如此之高，尤其是在数据驱动的 AI 举措加速的当下。我们相信 ClickHouse 在引领这一市场上具有独特定位，也很高兴支持团队继续扩展平台、增强产品能力，并帮助客户从数据中释放新的价值。」

「分析是我们产品的核心，」Cyera 联合创始人兼首席执行官 Yotam Segev 表示。「ClickHouse Cloud 赋予我们速度与规模，可以直接在平台内分析海量安全数据。这一基础不仅强化了客户当下管理与降低风险的能力，也使我们能够驱动新的 AI 能力，让威胁预防、检测与响应更快、更有效。」

> 💡 **译注**：这轮融资的表述是「extend Series C」而非「Series D」，这个区别不只是叫法。扩展轮通常沿用原有估值条款、由新增小份额投资方加入，既补足现金又避免在增长曲线尚未完全兑现时重定估值；同时它常与老股东跟投绑定。把「ARR 一年翻四倍」和「客户数破 2000」放在同一个段落里读，能看出叙事的重心：增长的持续性比单轮金额更重要。另外需要注意，ARR 增长倍数与收入质量是两件事，公告中并未披露净收入留存率或毛利结构。

### 关于 ClickHouse

ClickHouse 是一个快速、开源的列式数据库管理系统，专为规模化下的实时数据处理与分析而构建。ClickHouse Cloud 面向高性能而设计，提供卓越的查询速度与并发能力，非常适合需要从海量数据中即时获得洞察的应用。随着 AI agent 越来越多地嵌入软件并产生更频繁、更复杂的查询，ClickHouse 带来了高吞吐、低延迟的引擎，正是为应对这一挑战而打造。ClickHouse 受到 Sony、Tesla、Anthropic、Memorial Sloan Kettering、Lyft 和 Instacart 等领先公司的信赖，以可扩展、高效、现代的数据平台帮助团队释放洞察、驱动更明智的决策。更多信息请访问 [clickhouse.com](https://clickhouse.com)。

---

## 总结

- **这是一次扩展轮，不是新一轮估值**：C 轮扩展加上相关交易，新老投资方共同参与，重点在于补足增长所需的资金而非重定价。
- **规模数据是核心信号**：客户数超过 2000 家，过去一年 ARR 增长超过四倍，AI 公司是采用最快的群体。
- **产品线已明显超出分析数据库**：ClickStack（可观测性）、MongoDB CDC、Iceberg/Delta Lake、MCP Server 与 AskAI、ClickHouse Private 与 FIPS 版本。
- **组织在补齐上市与财务能力**：CRO、CFO、VP of People 三个位置在同一年补齐，通常对应从产品驱动增长转向规模化销售与治理的阶段。
- **公告未披露的指标同样值得关注**：估值、净收入留存、毛利结构与融资总额均未提及，评估这家公司时不要只依赖公告里挑选过的数字。
