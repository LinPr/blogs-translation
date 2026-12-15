# Open House 2026 第二天：开源十年，生态在接下来建什么

> 原文标题：Open House 2026 Day 2: 10 years of open source and what the ecosystem is building next
> 原文链接：https://clickhouse.com/blog/open-house-2026-day-2
> 发布日期：2026-06-01
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 作为开源项目满 **10 年**：GitHub 上 **2.6k+** 贡献者、近 **48k** star，生态长到 **200+** 集成，且 MCP 支持与 skills 框架的采用速度明显加快。
- **House Mates** 合作伙伴计划正式启动，创始成员包括 **25+** 家 ISV/技术伙伴与 **35+** 家服务与渠道伙伴；Fivetran 目的地连接器转为 GA（**500+** 数据源 + schema 迁移 + 企业 SLA）。
- **dbt Fusion 适配器**以 alpha 形式通过 CLI 可用：ClickHouse 是首个与 dbt Labs 共同开发 Fusion 引擎适配器的合作伙伴，Fusion 是用 Rust 写的真正 SQL 编译器。
- **Apache Airflow 原生 provider** 即将进入 registry，带 ClickHouse hook 与 operator，可直接在 DAG 里调度查询、表刷新与数据装载，无需自写 operator 包装。
- **clickhouse-connect v1** 在 PyPI 正式发布：原生 async 客户端（基于 aiohttp、与同步客户端功能对等）、DateTime/Map/Decimal 等类型大幅提速、装了 numpy/pandas/pyarrow/polars 的项目**冷启动快 4 倍**。
- **ClickStack MCP server** 与 **AI Notebooks** 发布：内部测试中排查任务**减少最多 25%** 的工具调用、一致性提升 **2.5 倍**、评测表现提升近 **20%**。

## 导读

这是 Open House 2026 第二天的汇总，视角从「ClickHouse 自己发什么」换成「别人在 ClickHouse 上建什么」。文章先讲十年开源历程与合作伙伴计划的创始阵容，再逐条列出 Fivetran、Sigma、dbt、Airflow、Vercel AI SDK、Notion、Python 与 .NET 客户端的具体进展，最后是可观测性侧的 AI Notebooks 与 ClickStack MCP。读完后你能判断哪些集成现在就能用（GA/beta）、哪些还只是 alpha 或 private preview，以及各自的接入方式。

---

如果你错过了第一天，可以在[第一天的汇总博客](https://clickhouse.com/blog/open-house-2026-day-1)里补齐所有 ClickHouse Cloud 与 ClickStack 的发布。

去年是我们第一届年度 Open House 大会，一天里塞了很多内容。今年内容与发布都太多，我们决定再延长一天。第二天更深入地探讨开源社区、合作伙伴与客户在 ClickHouse 之上正在构建什么。我们关注的不只是"在建什么特性"，还有"为什么这个世界把赌注押在这个数据平台上"。

今年，ClickHouse 作为开源项目满 10 年。这十年里，生态长到了 **200+** 集成——由我们、由合作伙伴、由一群持续交付的社区共同构建。最近节奏明显加快：MCP 支持与我们的 skills 框架的采用正在爆发，我们也在自发生长中看到全新的嵌入式与定制集成品类。无论是人还是智能体，都在用我们自己想不到的方式把 ClickHouse 接进他们的技术栈。

> 💡 **译注**：把「集成数」当生态指标要小心。200+ 集成里，真正决定采用成本的是**官方维护且进 GA** 的那一小撮（如 Fivetran、Airflow、Python/.NET 客户端）；剩下的社区集成质量参差，出问题时无人兜底。读这类汇总时，把注意力放在每一条的成熟度标签（GA / public beta / private preview / alpha）上，比记数量更有用。

## 开源的十年 {#10-years-of-open-source}

开场主题演讲回顾了 ClickHouse 作为开源项目的十年，包括贡献者增长、社区里程碑，以及 [Community Champions 计划](https://clickhouse.com/community)的启动。Alexey Milovidov 上台，在一场题为「如何构建一个伟大的数据库」的分享里，讲了他设计与构建 ClickHouse 的思考过程，以及这些年学到的东西。这十年并不只有 Alexey 一人在做 ClickHouse：**2.6k+** 贡献者、GitHub 上近 **48k** star，社区在过去十年给的支持令人惊叹，我们对每一份贡献都感激不尽。

![open_house_day2_may2026_image5.png](https://clickhouse.com/uploads/open_house_day2_may2026_image5_54d9436e8d.png)

## House Mates：创始阵容 {#house-mates-the-inaugural-cohort}

为了支撑 ClickHouse 生态的势头，我们发布了 [House Mates](https://clickhouse.com/blog/introducing-house-mates)，ClickHouse 的官方合作伙伴计划。House Mates 以 **25+** 家 ISV 与技术伙伴、**35+** 家服务与渠道伙伴正式启动。对第一批成员你没法要求更多了——他们真的交付了。

第一批 House Mates 覆盖了客户问得最多的那些集成。数据与转换侧：Fivetran 作为 ClickHouse Cloud 目的地现已 GA，带来 500+ 数据源、schema 迁移支持与企业 SLA；Sigma Computing 把官方连接器推进到 public beta；Notion 为首方支持 ClickHouse MCP server 以服务自定义智能体；ClickHouse 还成为第一个构建社区版 dbt Fusion 适配器的合作伙伴，迈出了在 dbt 平台上原生运行的第一步。下面逐条展开。

除上述之外，这一批成员还包括：**Artie**，从 Postgres、MySQL、SQL Server、Oracle、MongoDB 做亚分钟级 CDC 复制；**Dreambase**，AI 原生分析平台，连接 ClickHouse 与 Supabase；**Laravel**，功能完整的 ClickHouse 驱动，带 Eloquent 模型、Query Builder、Schema Builder，以及通过 artisan 的原生迁移支持；**Odigos**，零代码 OpenTelemetry tracing，用 ClickHouse 作分析后端；**Tavily**，AI 搜索，用 ClickHouse Agents 作快速检索后端；**Hightouch**，把 ClickHouse 的数据反向 ETL 到 CRM、广告平台与 SaaS 目的地；**DataHub**，开源数据目录，为 ClickHouse 的表与流水线提供血缘与发现。名单还能继续列下去。

能有这样一群出色的伙伴与我们共建明天，我们深感谦卑。大会期间，ClickHouse 生态里还有一批值得兴奋的发布。

## Fivetran：正式可用 {#fivetran-generally-available}

面向 ClickHouse Cloud 的 Fivetran 目的地连接器现已 GA。这是过去两年客户呼声最高的集成之一。

团队现在可以把 **500+** 数据源的数据复制进 ClickHouse，而不必编写或维护流水线代码。Fivetran 会自动处理 schema 迁移、新增列与重试。GA 版本包含 schema 迁移支持与企业 SLA，对把 Salesforce、HubSpot、Google Ads、Stripe、SAP、NetSuite、Snowflake、Databricks 等数百个企业级 SaaS 数据送进 ClickHouse 的团队来说，这是一条可上生产的路径。

> "ClickHouse 一直是 Fivetran 上增长很快的目的地，进入 GA 说明双方团队在这段合作上投入得很认真。企业数据团队的业务跑在 Salesforce、Google Analytics、SAP、Databricks、Snowflake、Workday、NetSuite 这类数据源上。把这些数据可靠地送进 ClickHouse，配上自动化的 schema 管理与企业 SLA，正是 Fivetran 被造出来的原因。我们很自豪能为客户提供一条从每个主要企业数据源通往 ClickHouse Cloud 的生产级路径。"
>
> -- Shiva Mogili，连接器与扩展性产品管理总监

**Google Cloud Dataflow：Pub/Sub 模板正式可用**

在既有的 BigQuery 模板之外，面向 Pub/Sub 支持的 ClickHouse 模板现在出现在 Google Cloud Dataflow 模板库中。

此前，把 Pub/Sub 数据搬进 ClickHouse 需要自写 Beam 流水线，且没有官方支持。现在团队可以直接在 Dataflow 控制台配置一条托管流水线写入 ClickHouse。对 ClickHouse Cloud 用户来说，[同一个集成也以原生 ClickPipes 连接器的形式提供](https://clickhouse.com/blog/open-house-2026-day-1#clickpipes)，你可以从对工作流更顺手的那一侧配置。

如何在 Dataflow 上开始使用 Pub/Sub，见[这里](https://clickhouse.com/docs/integrations/google-dataflow/templates/pubsub-to-clickhouse)。

## Sigma Computing：连接器进入 public beta {#sigma-computing-connector-in-public-beta}

面向 ClickHouse 的 Sigma Computing 连接器从 private beta 转为 public beta，此前它已在多种客户环境的生产中成功使用。现在任何想连 ClickHouse 的 Sigma 客户都可以用这个连接器。

除连接器转 public beta 之外，Sigma 还把 ClickHouse 选为其新 ETL Cache Layer 的第一个数据库目标（现为 private preview）。当 Sigma 的查询在每次仪表盘加载时都打到主仓库，团队就要为全量计算付费，而不论底层数据实际变化多频繁。ETL Cache Layer 会预先物化热点数据集，在任何并发水平下亚秒级返回，并用智能路由在缓存未命中时回落到源仓库。这不仅带来显著的性能收益，也带来成本收益。

*"ClickHouse 是市场上增长最快的数据库之一，我们的客户在它上面构建，是因为它带来颠覆性的性价比，"Sigma CEO Mike Palmer 说。"加入 House Mates 合作伙伴计划，是我们对'让 Sigma 成为 ClickHouse 之上最好的 AI 运行时体验'的承诺。"*

## dbt：ClickHouse Fusion 适配器 {#dbt-clickhouse-fusion-adapter}

ClickHouse 是第一个与 dbt Labs 共同开发 dbt Fusion 引擎适配器的合作伙伴。Fusion 是用 Rust 构建的真正 SQL 编译器：它是 dbt 底下的引擎，让任何规模的项目都更快，让开发者在任何东西落到仓库之前就拿到真实反馈，并生成结构化元数据，使 AI 辅助的数据工作可靠。它是 dbt 的未来，我们很高兴与 dbt Labs 合作把适配器带给我们共同的社区。

不断增长的 dbt 用户社区，加上 dbt 的愿景，是这项工作的催化剂。因此，适配器现在通过 CLI 以 alpha 形式可用。分析工程师今天就能用 Fusion 对 ClickHouse 跑 dbt 模型。这是通往完整 dbt 平台（原 dbt Cloud）集成的第一个里程碑。我们不仅高兴于回应了最常见的集成诉求之一，也高兴于参与了 dbt Labs 新适配器计划的塑造。随着 Fusion 成为默认，我们承诺为共同客户交付一等体验。

> "ClickHouse 已成为 dbt 社区里增长最快的数据库之一，原因一目了然。规模化的速度加上对开放生态的真诚投入，使它天然适配市场正在转向的可组合数据基础设施。Fusion 是 dbt 未来驱动平台的方式，让 ClickHouse 早点到位，意味着我们的共同客户今天就能搭出完全开放的栈。我们对接下来的共建很期待，还有更多要做。"
>
> -- Hope Watson，dbt Labs 产品经理

## Apache Airflow：原生 provider {#apache-airflow-native-provider}

面向 ClickHouse 的原生 Apache Airflow provider [即将](https://github.com/apache/airflow/pull/67080)在 Airflow registry 上架。我们看到大家对原生编排连接器兴趣浓厚，也要感谢 Ivan Klimenko（[klimenkoIv](https://github.com/klimenkoIv)）、Anton Bryzgalov（[bryzgaloff](https://github.com/bryzgaloff)）以及 Airflow 社区至今对[这项工作的支持](https://github.com/bryzgaloff/airflow-clickhouse-plugin)。我们的原生 provider 给 Airflow 生态加上 ClickHouse hook 与 operator，团队可以直接在 DAG 里调度查询、表刷新与数据装载，而不必自写 operator 包装。新 provider 基于新版 Apache Airflow 标准构建，将由 ClickHouse 维护，一旦通过 registry 审核即可与 Astronomer Astro connection 开箱兼容。我们很期待这个项目的演进，也迫不及待想把它交到社区手里。

## Vercel AI SDK v7 + Langfuse {#vercel-ai-sdk-v7-langfuse}

Vercel AI SDK v7 带来新的 Telemetry 系统，让智能体可观测性更细粒度。Langfuse 通过 OpenTelemetry 与该新遥测系统提供原生集成。

AI SDK v7 今天以 canary 构建提供，6 月将正式可用。

Langfuse 通过一次 `registerTelemetry()` 调用即可与 AI SDK v7 集成，从而在生产级 AI 智能体中，对每次工具调用、子智能体 span 与 LLM 调用给出完整的分层 trace 可见性。不需要额外样板代码，也不需要自写 instrumentation 接线。

![open_house_day2_may2026_image4.png](https://clickhouse.com/uploads/open_house_day2_may2026_image4_7d04c525ed.png)

## Notion：面向自定义智能体的原生 ClickHouse 连接器 {#notion-native-clickhouse-connector-for-custom-agents}

Notion 正把 ClickHouse 加为自定义智能体的原生连接器，团队可以直接在 Notion 内部查询 ClickHouse 数据，无需任何外部工具。

这个集成有意思的地方在架构：数据与你的问题之间没有独立的语义层。取而代之的是，用平实语言写成的 Notion 页面描述你的表结构、数据如何打标签、不同字段是什么意思。智能体读这些文档，通过 MCP 连到 ClickHouse，再用自然语言返回答案。你已有的 Notion 工作区变成了上下文层，ClickHouse 负责查询。该能力即将向 Notion 自定义智能体推出。

> "每天，ClickHouse 用户依赖一个承载着业界最苛刻数据负载之一的服务。但把这些洞察送进团队真正做决策的工具里，历来需要大量胶水。我们很高兴 Notion 自定义智能体现在可以直接查询 ClickHouse：我们的共同客户可以用平实语言提问，拿回真实的、有数据支撑的答案，不需要写 SQL。这意味着定时报表、自动化工作流、以及直接拉进文档与仪表盘的实时数据。ClickHouse 算数字，Notion 让它们可执行。"
>
> -- David Rosenberg，Notion 生态负责人

## Python 客户端来到 v1！ {#python-client-is-now-v1}

[clickhouse-connect v1](https://github.com/ClickHouse/clickhouse-connect) 现已在 PyPI 正式可用。这是一个巨大的里程碑，也是该客户端的首个大版本发布。1.0 版本的头条是原生 async 客户端——基于 aiohttp 从零构建。它取代了旧的基于 executor 的包装，并与同步客户端功能完全对等，包括流式读取。

你还会发现 DateTime 类型、定宽数值、Map、Decimal 与 BigDecimal 上的大幅性能提升。同时支持 Variant 列，现在可以在客户端侧用其原生 ClickHouse 类型序列化。

对于装了 numpy、pandas、pyarrow 或 polars 的项目，**冷启动时间提升 4 倍**。这一提升来自对可选依赖的惰性加载，而不是一开始就把所有东西 import 进来。

我们为一等支持 SQLAlchemy dialect 打了基础，加深了对 ClickHouse 专有 SQL 的支持，并为 Alembic schema 迁移铺好了路——后者将在 v1.1.0 交付。

兼容性方面，本次发布除新增对 Pandas 3.x 的兼容外，还提供对 Python 3.14 free-threading 的实验性支持，给了现有 clickhouse-connect 用户升级的充分理由。

## .NET 技术栈：在 NuGet 上正式可用 {#net-stack-generally-available-on-nuget}

随着最近 1.2.0 稳定版发布，[clickhouse-cs](https://github.com/ClickHouse/clickhouse-cs) 现在提供完整的 .NET 开发栈，四个包都在 NuGet 上。

[ClickHouse.EntityFrameworkCore](https://github.com/ClickHouse/ClickHouse.EntityFrameworkCore) 增加 ORM 支持，包括 JOIN、UNION、子查询、DDL 生成与 schema 迁移。[Serilog.Sinks.ClickHouse](https://github.com/ClickHouse/Serilog.Sinks.ClickHouse) 提供列与集群的 fluent 配置，用于把结构化日志写入 ClickHouse。[ClickHouse.Aspire](https://github.com/ClickHouse/ClickHouse.Aspire/) 为构建云原生 .NET 应用的团队补齐技术栈。[ClickHouse.SemanticKernel](https://github.com/ClickHouse/ClickHouse.SemanticKernel/) 把 ClickHouse 接到 Microsoft 的 AI 编排生态。每个包今天都可供 .NET 生态的开发者使用。

## ClickStack 相关发布 {#clickstack-announcements}

承接昨天的 ClickStack Cloud 发布，我们还为 ClickStack 推出两个重要新增：**AI Notebooks** 与 **ClickStack MCP server**。两者的出发点都很简单：可观测性工作流不应该与工程师今天实际排查系统的方式割裂。

**AI Notebooks**（现于 Managed ClickStack 进入 public beta）给团队一个用于排查的持久化工作区。工程师不必在仪表盘、聊天、终端与临时查询之间丢失上下文，而是在一次排查演进的过程中，把查询、图表、笔记与发现留在一处。

多数生产事故不是线性的。你追一个线索、撞上死胡同、回头修正早先的假设、把 trace 与日志对照，再试别的。Notebooks 就是为支持这类工作流而设计，而不必把所有东西塞进一个聊天会话或僵化的步骤序列。

![open_house_day2_may2026_image1.png](https://clickhouse.com/uploads/open_house_day2_may2026_image1_a745b3bbd1.png)

同时，我们看到越来越多团队用 Claude Code、Cursor 与基于 SDK 的自建系统，围绕可观测性数据构建自己的内部智能体与自动化。**ClickStack MCP** server 就是为这个世界设计的，理念是"自带智能体"。

MCP server 并不再引入一个独立的 AI 界面，而是把 Notebooks 内部使用的同一批可观测性工具暴露给外部智能体。底层上，MCP 把这些操作翻译成优化过的 ClickHouse 查询，让智能体能以更高层的语义端点工作，而不必反复重建排查逻辑、从头生成复杂 SQL。

![open_house_day2_may2026_image3.png](https://clickhouse.com/uploads/open_house_day2_may2026_image3_d527806633.png)

与更通用的 ClickHouse MCP 实现相比，我们的内部测试显示 ClickStack MCP server 在效率、性能与排查准确性上更好。在内部测试中，排查任务完成时**工具调用最多减少 25%**，**一致性提升 2.5 倍**，评测表现提升**近 20%**。

更多细节（包括 Notebooks 与 MCP 驱动工作流之间更紧密集成的走向），见[主发布文章](https://clickhouse.com/blog/observability-mcp-server-ai-notebooks)。

> 💡 **译注**：这里的关键不是"少调 25% 的工具"，而是**工具的描述粒度**。通用 ClickHouse MCP 给智能体的是 `run_query`、`list_tables` 这类底层原语，智能体每次都要重新推导"查日志该拼什么 SQL"；ClickStack MCP 给的是「查某个服务的慢请求」这种语义端点，服务端已经知道该怎么翻译成优化过的 SQL。节省的调用次数是表面现象，真正减少的是智能体幻觉 SQL 的机会——这才是 2.5 倍一致性提升的来源。

## 这些加起来意味着什么 {#what-this-adds-up-to}

十年之后，ClickHouse 周围的生态比以往任何时候都健康，且扩张得很快。我们今天宣布的集成横跨 ELT、BI、编排、语言客户端、MCP 与 AI 可观测性。它们补上了我们名单上挂了很久的空白，也打开了人们（以及他们的智能体）可以构建的全新品类。

社区、合作伙伴与客户都在朝同一个方向用力。这就是第二天想说的，我们也迫不及待想看你建出什么。

各场次的录像很快就会提供。第一天宣布的全部内容，从这里开始：[第一天 ClickHouse Cloud 回顾](https://clickhouse.com/blog/open-house-2026-day-1)。

---

## Get started today

想知道 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-751-get-started-today-sign-up&utm_blogctaid=751)

---

## 总结

- **第二天的主题是「谁的生态」，不是「我们的特性」**：真正新增的自研能力只有 ClickStack 的 AI Notebooks 与 MCP server，其余篇幅都在讲合作伙伴与语言客户端的进度——这也是判断这篇是否值得细读的标准。
- **注意成熟度标签**：Fivetran 目的地与 .NET 四包是 GA，Sigma 连接器与 AI Notebooks 是 public beta，dbt Fusion 适配器是 alpha，Sigma ETL Cache Layer 是 private preview，Airflow provider 尚未进 registry——同名"发布"的实际可用度差别很大。
- **clickhouse-connect v1 最值得马上评估**：async 客户端与同步客户端功能对等、装了 pandas/numpy 的项目冷启动快 4 倍，这两个改动对无服务器与 edge 场景是实打实的成本变化。
- **dbt Fusion 适配器是长线押注**：Fusion 是 Rust 重写的 SQL 编译器，alpha 阶段只走 CLI，离 dbt 平台集成还有距离；但它是"ClickHouse 参与定义 dbt 适配器标准"的入口，值得跟踪而非立即迁移。
- **Notion 集成的架构值得借鉴**：用 Notion 页面当语义层、智能体经 MCP 查询，意味着不引入独立语义层的 BI 形态是可行的——前提是有人认真维护那些描述表结构的文档。
- 一句话概括：十年开源换来的是「集成密度」，而这一天的价值在于给出了一张带成熟度标注的接入清单。
