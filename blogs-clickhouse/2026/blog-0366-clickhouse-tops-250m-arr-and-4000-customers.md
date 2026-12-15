# ClickHouse ARR 突破 2.5 亿美元、客户达 4,000 家，并在 Open House 2026 发布 Claude 驱动的 Agent

> 原文标题：ClickHouse tops $250M ARR and 4,000 customers, launches Claude-powered agents at Open House 2026
> 原文链接：https://clickhouse.com/blog/clickhouse-tops-250m-arr-and-4000-customers
> 发布日期：2026-05-27
> 原文作者：ClickHouse

---

## 核心要点

- 年化经常性收入（ARR）突破 **2.5 亿美元**，同比增长三倍多；客户数从 2026 年 1 月完成 4 亿美元 D 轮时的 3,000 家增至 **4,000 家**，一个季度净增超 1,000 家。
- 发布 **ClickHouse Agents**：由 Anthropic 的 Claude 驱动的全托管 agentic 分析服务，无代码构建 agent，内置聊天界面、沙箱代码解释器、可共享产物、技能管理、记忆与多 agent 工作流。
- 发布开源基准 **CostBench**：把各家真实计费模型套用到同一分析负载上，ClickHouse Cloud 是唯一在不同规模数据集上都停留在「快且低成本」区间的系统，最近的竞品成本性能差 **23 倍**。
- 推出首个正式合作伙伴计划 **House Mates**：创始成员含 **25+** 技术合作伙伴与 **35+** 服务、咨询与渠道伙伴，覆盖六大洲；分 Technology / Services / Reseller 三条轨道，各设 Ignite / Accelerate / Prime 三档。
- 产品面同时补齐四块：Managed Postgres 公测、Managed ClickStack 全托管可观测性、全文检索 GA、自动查询优化使 TPC-H 等 JOIN 基准与成熟数仓持平、跨区域复制面向企业韧性。

## 导读

这是一份产品与财务进展的合并公告，回答的是「AI 负载改变了数据基础设施的哪些要求，ClickHouse 拿什么接」。四个发布各对应一类需求：agent 需要能自己查数据的分析层（ClickHouse Agents）、AI 应用需要事务态与分析态共用一个平台（Managed Postgres）、模型训练与推理链路需要可观测性（ClickStack + Langfuse）、而所有这些都要在成本上站得住（CostBench）。文中给出的量化锚点是 2.5 亿美元 ARR、4,000 家客户，以及 CostBench 上 23 倍的成本性能差距。读完能拿到一份「AI 时代数据栈该买什么」的厂商侧清单，以及判断这些数字口径时该注意什么。

---

_年化经常性收入同比增长三倍多；新的 CostBench 基准显示 ClickHouse Cloud 的成本性能比最接近的云数据仓库好 23 倍_

**旧金山 — 2026 年 5 月 27 日 —** ClickHouse 今天开幕第二届年度用户大会 Open House 2026，并借机公布了一组自公司成立以来最密集的季度发布。其 serverless 云服务的年化经常性收入已突破 2.5 亿美元——是一年前的三倍多——并且自 1 月以来净新增客户超过 1,000 家，使客户总数达到 4,000 家。为应对 AI 时代负载的需求，公司还推出了 ClickHouse Agents（一个由 Anthropic 的 Claude 驱动的全托管 agentic 分析服务）、发布了 CostBench（一个在成本性能维度上比较主流云数据仓库的开放基准），并推出首个正式合作伙伴计划 House Mates。

## 增长

2026 年 1 月完成 4 亿美元 D 轮融资时，ClickHouse 的客户数刚刚突破 3,000 家。一个季度之后，客户数已超过 4,000 家，ARR 突破 2.5 亿美元，同比增长三倍多。近期的签约与扩容客户包括 Capital One、Lovable、Decagon、Polymarket 和 Airwallex；它们与 Anthropic、Meta、Cursor、Sony、Tesla、Memorial Sloan Kettering、Lyft、Instacart 等既有客户一起构成客户基础。

Open House 2026 的客户演讲嘉宾阵容反映出 ClickHouse 如今在企业技术栈中覆盖之广：Visa、Cisco、Intuit、Shopify、DoorDash、Mercado Libre、Vercel、Weights & Biases、Zoox 与 Jump Trading。合作伙伴演讲嘉宾与赞助商包括 Anthropic、AWS、Google、Microsoft、dbt Labs、Fivetran、Temporal、Hex 和 Sigma。

> "AI 负载需要的正是 ClickHouse 为之而生的性能与成本效率，过去这一个季度让这一点比以往任何时候都更清楚，"ClickHouse CEO Aaron Katz 表示。"在 D 轮融资后短短几个月内新增 1,000 多家客户、ARR 增长三倍，说明这不是一个周期，而是数据基础设施职责的结构性转变。本周我们发布的东西，就是为了在 AI 从实验走向生产的过程中把这一领先优势继续扩大。"

## ClickHouse Agents，由 Claude 驱动

ClickHouse Agents 是 ClickHouse Cloud 中一个全托管的 agentic 分析服务，由 Claude 驱动。它是一个无代码的 agent 构建器，任何人都可以定义、配置并发布以 ClickHouse 数据为事实基础的 agent。开箱即用的能力包括聊天界面、沙箱化的代码解释器、可共享的产物（artifact）、技能管理、记忆（memory）与多 agent 工作流。Agent 可原生连接 ClickHouse，也可连接任何兼容 MCP 的第三方系统，从组织整个技术栈中提取上下文，其中还包括与 AWS Agent Registry 的原生集成。

ClickHouse Agents 属于一组更广泛的产品投入，瞄准的正是 AI 应用所产生的负载：高并发查询、agent 驱动的分析、模型训练的遥测数据，以及生产环境中 AI 系统的端到端可观测性：

- **Managed Postgres** 进入公测，与 ClickHouse 分析能力原生集成，让 AI 应用可以在同一个平台上、对同一份数据同时获得事务状态与高吞吐分析。
- **AI 可观测性。** Managed ClickStack 现已作为全托管服务提供，用于基础设施与模型训练的可观测性。1 月收购的 Langfuse 提供 agent 可观测性——针对生产环境 AI 的正确性、评估与模型成本追踪。
- **分析能力扩展。** 全文检索正式可用，覆盖了可观测性与 AI grounding 中最常见的负载之一。自动查询优化让 ClickHouse 在 TPC-H 及其他标准 JOIN 基准上与成熟数仓持平。
- **ClickHouse Cloud。** agentic 上手流程让新用户从注册到跑出第一条生产查询无需手工做 schema；跨区域复制现已可用，面向企业级韧性。

## CostBench：AI 时代跑在成本性能上

AI 负载以高并发、低延迟的方式运行，这使得对底层平台而言，真正相关的指标是成本性能，而不是裸速度。今天发布的 CostBench 是一个开放且可复现的基准：它把各家真实的计算计费模型套用到同一分析负载上，从而给出 ClickHouse Cloud、Snowflake、Databricks、BigQuery 与 Redshift 之间可直接比较的单查询成本。

ClickHouse Cloud 是唯一在不同规模数据集上都停留在「快且低成本」区间的系统。最接近的竞品在成本性能上落后 23 倍。完整基准、交互式浏览器与方法论见 [clickhouse.com/benchmarks](https://clickhouse.com/benchmarks/?utm_medium=referral&utm_source=press&utm_campaign=clickhouse-tops-250m-arr)。

> 💡 **译注**：这里强调「成本性能」而非「查询速度」，是因为云数仓的计费模型差异极大——按扫描字节计费（BigQuery on-demand）、按 slot 时长计费（BigQuery Capacity）、按 DBU 计费（Databricks）、按计算单元时长计费（ClickHouse Cloud），同一份负载在不同模型下账单能差一个数量级。只看 QPS 或单查询延迟的基准，等于假定计费模型相同，结论会完全跑偏；这也是 CostBench 把「① 准备成本 + ② 查询成本」乘上「③ 累计查询耗时」合成单一分数的原因。

## House Mates：面向下一阶段的合作伙伴社区

ClickHouse 同时推出 House Mates，这是其首个正式合作伙伴社区与计划。创始阵容包括 25 家以上技术合作伙伴，以及 35 家以上服务、咨询与渠道合作伙伴，覆盖六大洲，其中包含 dbt Labs、Fivetran、Sigma、Notion、Temporal、Tiger Analytics、DoIT、Ciklum 与 MegazoneCloud。该计划按三条轨道组织：Technology、Services 与 Reseller，每条轨道各设三档：Ignite、Accelerate 与 Prime。权益随档位升级，包括联合上市（joint go-to-market）、共同创新与集成支持、赋能与认证、激励政策，以及专属合作伙伴门户。House Mates 计划的更多信息见 [clickhouse.com/partners](https://clickhouse.com/partners?utm_medium=referral&utm_source=press&utm_campaign=clickhouse-tops-250m-arr)。

ClickHouse 与 AWS、Microsoft、Google Cloud 保持着深度合作。House Mates 把这一基础扩展到更广的生态，为客户提供预置集成、经过验证的实施能力，以及覆盖完整 ClickHouse Cloud 平台（包括 Langfuse）的清晰上市路径。

> "ClickHouse 承载着我们一些最苛刻的负载，每分钟摄入超过一百万条事件、覆盖数千亿条日志，支撑着客户所依赖的实时仪表盘。Hex 原生的 ClickHouse connector 让我们在这份数据之上获得了一个无缝的分析层，使 Modal 的每个团队都能探索并据以行动，而不必把大量数据 ETL 到另一个独立数仓中，"Modal 数据负责人 Kenny Ning 表示。"很高兴看到 ClickHouse 与 Hex 的合作愈发深入，因为对于像我们这样同时运行实时数据与分析数据的团队来说，两者集成更紧密意味着更少的取舍，以及组织内每个人都能更快拿到答案。"

> "ClickHouse 是市场上增长最快的数据库之一，我们的客户在它之上构建，正是因为它带来了颠覆性的成本性能，"Sigma CEO Mike Palmer 表示。"加入 House Mates 合作伙伴计划，是我们对在 ClickHouse 之上交付最佳运行时层的承诺。"

> "ClickHouse 的实时分析能力加上 Tiger Analytics 在数据科学、AI 工程与数据工程方面的专长，为客户现代化其数据平台提供了坚实基础，"Tiger Analytics 数据工程副总裁 Rajeev Nayar 表示。"我们将共同帮助组织加速创新，并从数据投入中获得更大价值。"

![Founders_AMS_2025.jpeg](https://clickhouse.com/uploads/Founders_AMS_2025_df2919ac2a.jpeg)

## 总结

- **财务与客户**：ARR 从一年前不足 1 亿美元级跃至 2.5 亿美元以上、客户数 4,000 家，一个季度净增 1,000+ 家——这是本轮发布中最硬的两个数字，其余能力都可视为支撑它们的投入方向。
- **Agent 是产品重心**：ClickHouse Agents 把「让 agent 自己查数」做成了托管服务（Claude 驱动、MCP 可接第三方、内置沙箱解释器与技能/记忆），意味着竞争点从「数据库快不快」转向「agent 能不能可靠地自己用起来」。
- **CostBench 是营销也是方法论**：它把各厂商真实计费模型纳入同一负载，结论是 23 倍成本性能差距。读这类厂商基准时应关注「准备成本（写入侧排序、预聚合、刷新）」是否计入——只比查询延迟的基准会系统性低估写入侧差异。
- **合作伙伴计划补齐交付面**：House Mates 解决的是「客户想上但缺实施能力」的问题，三条轨道 × 三档的设计说明它同时覆盖技术集成商、咨询方与转售渠道。
- **一句话**：ClickHouse 把自己从「快数据库」重新定位为「AI 负载的完整数据平台」，四个发布分别对应 agent、事务、可观测性与成本四条主线。

