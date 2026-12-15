# OpenRouter 如何用 ClickHouse Cloud 观测、理解并驱动每天 7.4 亿次 LLM 请求

> 原文标题：How OpenRouter observes, understands, and acts on 740 million LLM requests a day with ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/openrouter-llm-routing-observability-clickhouse-cloud
> 发布日期：2026-11-12

---

## 核心要点

- OpenRouter（Stripe 旗下公司）把 ClickHouse Cloud 当作**唯一数据底座**，同时支撑客户分析、公开模型排行榜、内部 AI agent，以及 500+ 模型之间的路由决策。
- 从 2024 年 11 月接入到 2026 年 8 月，月请求量从约 6 亿涨到 **197 亿（33 倍）**；平台每周处理 110 万亿 token，ClickHouse 里的原始生成日志约 **1340 亿行**。
- 写入路径不止一条：网关用同步批量插入加异步插入写请求遥测，ClickPipes 接 GCP Pub/Sub 与 Postgres，Fivetran 接第三方工具，异步分类器再给每条 prompt 打上任务类型标签。
- 整体模式是「写一次、多种上卷」：原始表加 materialized view 产出活动、endpoint 健康度、任务类型三类 rollup，上面再叠一层用 dbt 与 Airflow 构建的、约 270 个模型的数仓。
- 路由结果回写 ClickHouse 形成闭环；2026 年 10 月上线的 TypeSafe AI **Jev Router** 直接用真实用量数据替用户挑模型，四个步骤是分类、排序、过滤、选择。

## 导读

这篇文章是 OpenRouter 高级数据工程师 Joe Ciesielski 在 Open House 2026 纽约站的分享整理。它把一个高速增长的 LLM 网关如何用 ClickHouse 承载全部分析负载，拆成三个「时代」：先观测平台上发生了什么，再理解得更深，最后据此在近实时内做出路由决策。真正值得学的是那个闭环——每一次路由的产出又会变成下一条路由的输入，而支撑这个闭环的只是一份存了一次的数据。读完之后，你会明白为什么「写一次、上卷多次」的建模方式在 AI 网关这类多面数据上几乎无可替代，也会看到 agent 时代数仓该怎么组织（列注释、markdown 技能文件、bounded API）。

---

如果你问一个开发者在用哪个 LLM，他多半会回答「看情况」。代码审查可能用前沿模型，汇总支持工单用便宜一些的模型，或者换一个来自不同厂商的同类模型。

[OpenRouter](https://openrouter.ai/) 是一家 Stripe 公司，它坐在开发者和推理服务商之间，每天处理超过 10 亿次请求。它为 80 多家厂商的 500 多个模型提供统一接口，把每个请求路由到最符合用户偏好的 endpoint（一个「模型 + 厂商」的组合）上，无论用户的偏好是价格、质量、延迟还是吞吐。

它还负责故障转移：某条 endpoint 出问题时就切到另一条。它也发布任何单一厂商都做不出来的模型排行榜。「因为我们是网关，不与任何一家厂商组织绑定，所以能给出关于模型在真实世界中被如何使用的公开排名，」高级数据工程师 Joe Ciesielski 说。

Joe 在 [Open House 2026 纽约站](https://clickhouse.com/videos/openhouse-nyc-openrouter)和我们聊了这件事，分享了跑在 AWS 和 GCP 上的 [ClickHouse Cloud](https://clickhouse.com/cloud) 如何支撑这些排行榜，以及 OpenRouter 几乎所有的分析数据工作。他把这段历程分成三个「时代」：从观测平台上发生的事，到更深地理解它，再到用近实时的路由决策去行动。

[观看演讲录像](https://www.youtube.com/watch?v=IHex1XNhZdU)

## 与 ClickHouse 一起成长

OpenRouter 在 2024 年 11 月接入 ClickHouse Cloud。「我们预见到一种即将到来的需求：必须极快地连续摄取大量数据，还要对同一份数据集提供多种不同的上卷，」Joe 说。用户、厂商和公众，每一方都需要同一份数据的各自视角，而且要在近实时内可用。

从 2024 年 11 月到 2026 年 8 月，月请求量从约 6 亿涨到 197 亿，增长了 33 倍。OpenRouter 现在每周服务超过 110 万亿 token，ClickHouse 里的原始生成日志约 1340 亿行。

![](https://clickhouse.com/uploads/openrouter_nov2026_image1_5599d8c34e.jpg)

数据从多个方向进入 ClickHouse。网关用[同步批量插入](https://clickhouse.com/docs/concepts/features/operations/insert/bulkinserts)加[异步插入](https://clickhouse.com/docs/concepts/features/operations/insert/asyncinserts)的混合方式写入请求遥测。团队还在测试新的 [ClickPipes GCP Pub/Sub 连接器](https://clickhouse.com/blog/clickpipes-gcp-pub-sub-preview)，Joe 说它「用起来挺有意思」。一个异步分类器会匿名地给每条 prompt 打上任务类型标签，这样 OpenRouter 就能看到用户在不同模型家族之间如何分布他们的请求。ClickPipes 从 Postgres 事务库摄取数据，Fivetran 从第三方工具摄取数据。

数据以原始表落地，再由 [materialized view](https://clickhouse.com/docs/concepts/features/materialized-views) 转成活动、endpoint 健康度和任务类型三类上卷。最上面是一层用 dbt 和 Airflow 构建的数仓。

> 「存放在我们 ClickHouse 数仓里的数据，驱动着可观测性、AI agent、Slack 机器人和路由决策。而这些路由决策的产出又会被写回 ClickHouse，形成一个持续的反馈闭环。」
>
> —— Joe Ciesielski，OpenRouter 高级数据工程师

## 观测：从生成日志到客户图表

「用网关的好处之一，」Joe 解释道，「是你所有数据都在一个地方。」一个团队可能和 OpenAI 签了合同，又通过 Bedrock 访问其他模型，别处还有别的安排。走 OpenRouter 路由就把这一切集中了。「我们知道这对我们的业务真的很关键，」他说，「我们很早就想确保这一点——把数据开放给客户。」

请求遥测开始落地，几周之内，面向用户的用量与 token 成本活动图表就在 2024 年 11 月从 ClickHouse 读数据了。到 2025 年 1 月，团队加上了 endpoint 性能上卷和公开排行榜；2025 年 2 月，路由开始从同一份数据里读取 endpoint 健康度。

贯穿始终的模式是写一次、多种方式上卷。用 Joe 的话说：「因为添加上卷非常直接，我们能只写一次遥测，然后用 materialized view 提供许多种不同的聚合。」

今天，这些上卷支撑着一系列仪表盘和页面：

- 用于跟踪用量、成本和错误的活动与日志
- 展示 endpoint 健康度的厂商仪表盘
- Mission Control，帮助客户经理理解企业客户的用量
- 排行榜与模型页面，包含公开榜单、延迟和可用性

一个统一的查询构建器坐在 ClickHouse 之上，为它们全部提供服务。要新建图表或报表，工程师只需做一次标准 API 调用；只要所需的指标和维度在构建器里，它就把调用翻译成 SQL。同一个查询构建器也驱动着 OpenRouter 的公开分析 endpoint。

[排行榜页面](https://openrouter.ai/rankings)展示正在走热的模型以及路由到各个模型的任务类型，Joe 说它是「我们组织一个非常重要的飞轮」。「人们可以浏览我们的公开排行榜然后说『嘿，我看到大家都在为这个模型兴奋，那我去 OpenRouter 上试试』。它非常容易被截图、发推，为我们在做的事带来一些热度。」

[在 YouTube 上观看](https://youtube.com/watch?v=USUZi3LCF4Q)

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3025-get-started-today-sign-up&utm_blogctaid=3025)

---

## 理解：为 agent 而建的数仓

2025 年 8 月，团队决定看看这份数据还能告诉他们什么。「我们知道 ClickHouse 里已有的东西背后藏着大量潜在信息，」Joe 说。

他们没有另起一套数仓，而是在 ClickHouse 内部建了一个。它遵循 dbt 里标准的 medallion 架构，把数据从源经过 staging、facts 与 dimensions，再到 marts。这个数仓的 dbt 模型数量相对少，按 Joe 的统计约 270 个，而且每个模型里的每一列都有注释。「这对我们访问数据的方式非常关键，因为我们主要通过 agent 来访问，」他说。

OpenRouter 运行着几十个内部 agent，公司里任何人都可以为自己的用例再起一个。团队成员主要通过 Slack 和他们的 agent 对话。每个 agent 都能读 dbt 文档，并自带一小组技能——本质上是 markdown 文件，讲清如何访问 ClickHouse 以及查询它的各种怪癖。这让员工能从 ClickHouse 里拿到答案，而不必深入理解数据放在哪儿、查询该怎么写。

举例来说，如果某个客户写信说请求在失败，支持工程师不必自己去查客户 ID、再手工翻日志和链路。他可以把问题交给支持团队的 agent，后者能够：

- 找到该账户、它的 key 和最近的活动
- 端到端追踪失败的请求
- 把每个错误归因到厂商、客户或 OpenRouter
- 在 Slack 里带着证据回答

每一步都是通过一个有边界的 support API 完成的 ClickHouse 读取。「这让所有员工访问 ClickHouse 数据库里的全部信息变成一件非常直接的事，」Joe 说，「而不需要手工去挖。」

> 💡 **译注**：这里的关键不是「用 agent 查数」，而是「有边界的 support API」。agent 只能通过一组预先定义好的接口读 ClickHouse，每个接口都限定了可查的表、可用的过滤维度和返回规模。这样做有两个好处：一是 prompt 里不必教模型拼 SQL，避免它写出全表扫描把集群打满；二是权限和审计收敛在 API 层，agent 能看到的不会超过它该看到的。把 schema 注释写全、再把查询能力包成 API，本质上是在为 LLM 准备一份「可执行的文档」。

## 行动：持续评估与 Jev Router

「路由确实是我们的核心业务，」Joe 说。目标是把每个请求送到最符合用户需求的 endpoint 上。「ClickHouse 就坐在这个持续评估过程的中心：每一个进来的请求都会变成一条数据，我们再用它确保后续请求能更好地满足那些需求。」

用户说出自己在意什么（价格、速度、可靠性），ClickHouse 则显示出哪些厂商能提供。这个循环有四步：OpenRouter 读取请求上的用户偏好，测量每个厂商的表现，选出最契合诉求的厂商，然后记录结果供下一个请求使用。

这个过程随着时间变得越来越精细。2025 年 2 月，OpenRouter 能按价格或速度排序，并跳过宕机的厂商。到 2025 年 5 月，它会优先选择有成功请求记录的厂商。2026 年，同样的路由扩展到了图像、音频、视频和 embedding；到 2026 年中，平台已经能就可靠性、速度、质量和成本给每个厂商打分。

最新的部分是 TypeSafe AI 的 [Jev Router](https://openrouter.ai/typesafe/jev-router)，2026 年 10 月可用。通常由用户挑模型、OpenRouter 挑厂商；用了 Jev Router，连模型也由 OpenRouter 来挑。Joe 称之为一种「庄家选牌机制」，分四步：

1. 分类（Classify）：一个轻量分类器把 prompt 归到约 30 种细粒度任务类型中的一种。这些任务类型和公开排行榜页面上展示的是同一套。
2. 排序（Rank）：OpenRouter 用 ClickHouse 数据，按该任务上的真实用量给模型排序。「比如你想做代码审查，我们就会看 OpenRouter 最近的用户在做代码审查任务时是怎么路由到不同模型的，」Joe 说。
3. 过滤（Filter）：按用户的约束（例如能力、成本档位）过滤排名，同时遵守账户级的模型与厂商限制、guardrail 以及零数据留存策略。
4. 选择（Choose）：路由器挑出一个 endpoint，并备好回退选项。

和 OpenRouter 其余的路由一样，结果随后会被写回 ClickHouse，为下一次决策提供依据。

## 多条数据流，一个存储，一个闭环

合起来看，这三个时代构成一个循环。请求遥测变成客户图表。上卷、marts 和 agent 读同一份数据来解释正在发生什么。路由器用它挑出下一个 endpoint，而它们的产出又作为新的遥测流回来。

> 「ClickHouse 就坐在我们使用数据、确保以最好方式满足用户需求这件事的正中心——构建可观测性、加深我们对正在发生什么的理解，以及围绕路由做决策。」
>
> —— Joe Ciesielski，OpenRouter 高级数据工程师

## 总结

- **一个存储撑起四个面**：客户分析、公开排行榜、内部 agent、路由决策读的是同一份 ClickHouse 数据，避免了多套系统之间的口径漂移——这对「排行榜必须可信」的网关业务是刚需。
- **写一次、上卷多次**是这套架构的骨架：原始表落地，materialized view 产出各类 rollup，新增一个视图远比新增一条数据管道便宜，这也是 33 倍流量增长下团队规模没有同步膨胀的原因。
- 写入路径可以混合：同步批量插入、异步插入、ClickPipes 的 Pub/Sub 与 Postgres、Fivetran 的第三方数据，各走各的通道，最终汇到同一批原始表。
- **闭环才是这件事的价值所在**：路由的产出被写回存储，成为下一次路由的输入；没有这个回写，Jev Router 这类「按真实用量挑模型」的能力根本无从谈起。
- 面向 agent 的数仓需要两样额外投入：把每一列都写清注释，以及把查询包成有边界的 API——前者让模型理解 schema，后者让模型不会把集群打爆。
- 容易忽略的边界：文中给出的性能与规模数字都是 OpenRouter 自身的负载特征（高写入、多视角聚合），迁移到自己场景前应先用等价查询验证。
