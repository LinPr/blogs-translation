# Open House 2026 第一天：不锁定厂商的实时数据，以及团队下一步能建什么

> 原文标题：Open House 2026 Day 1: Real-time data without lock-in and what teams can build next
> 原文链接：https://clickhouse.com/blog/open-house-2026-day-1
> 发布日期：2026-06-03
> 原文作者：ClickHouse

---

## 核心要点

- Open House 2026 第一天的发布覆盖六条线：ClickHouse Cloud 的易用性与运维、Postgres、分布式查询执行、AI 智能体、可观测性、湖仓互操作。
- ClickHouse Postgres 从 private preview 进入 public beta，早期基准中每秒事务数**超过 AWS RDS 5 倍**，比次优方案高 2.4 倍；底层用本地 NVMe 把存储与计算放在一起，绕开网络卷这个 OLTP 首要瓶颈。
- 多阶段分布式查询执行在 ClickHouse Cloud 进入 private preview，TPC-H SF100 全套跑分从单节点 **117.6 秒**降到 8 节点 **54.7 秒**，约 **2 倍**；大 join 与高基数聚合不再被单节点卡住。
- 由 Claude 驱动的 **ClickHouse Agents** 进入 public beta：所有 Cloud 用户开箱即得原生对话界面与无代码智能体构建器，底座是去年并入 ClickHouse 的开源项目 LibreChat。
- Langfuse **V4** 把数据模型压平成单张不可变 observations 表（无 join、无去重），换来仪表盘毫秒级加载、关键路由上 **200 倍**查询性能提升，单项目可承载数十亿事件。
- 可观测性侧：**ClickStack Cloud** 进入 private preview（全托管 serverless），**Managed ClickStack** 转为 GA，并首次给出 **PromQL 支持**的早期预览——明确「还不是生产可用」。

## 导读

这是一篇大会首日的发布汇总，主线是「实时数据系统正在同时服务两类用户：生产运维的人，和用程序查数据的 AI 智能体」。文章把 ClickHouse Cloud 的可靠性、可观测性、schema 管理、开发者工具各讲一遍，再逐块展开 Postgres、分布式查询、ClickStack 与合作伙伴计划。数字密度很高，但每个数字都绑定具体场景（TPC-H SF100、RDS 对比、Langfuse 路由级加速），可以直接拿去判断哪些能力与你手上的负载相关。

---

> **原文摘要**
>
> - Open House 2026 第一天带来的发布横跨 ClickHouse Cloud、Postgres、分布式查询执行、AI 智能体、可观测性与湖仓互操作。
> - ClickHouse Postgres 转入 public beta，每秒事务数超过 AWS RDS 5 倍以上；多阶段分布式查询把 TPC-H SF100 的运行时从 117.6 秒压到 54.7 秒；Langfuse V4 带来 200 倍查询性能提升。
> - 由 Claude 驱动的 ClickHouse Agents 进入 public beta，带原生对话体验与无代码智能体构建器；并打通 ClickHouse 与外部湖仓系统之间的双向工作流。

Open House 2026 今天在旧金山开幕，我们公布了一批横跨 ClickHouse Cloud、AI 智能体、可观测性、Postgres 与湖仓互操作的更新。

Open House 一向是用户聚在一起、交流实时数据系统走向的场合。今年的发布，很大程度上反映了过去一年我们与用户、贡献者、客户和合作伙伴反复讨论的那些问题。本文汇总第一天的重大发布，明天我们会带来第二天的内容。

## 改善人机双方的 UX {#improving-the-ux-for-humans-and-agents}

ClickHouse Cloud 现在同时服务两类受众：在生产环境里运维它的团队，以及用程序查询它的 AI 智能体。这一组更新覆盖韧性、可观测性、schema 管理与开发者工具，目标是让 ClickHouse Cloud 更好运维、更好在其上构建。

**跨区域复制（Cross-Region Replication）**给 ClickHouse Cloud 带来主备（active-passive）故障切换架构：数据同步复制到备用区域，恢复时间（RTO）以分钟计、恢复点（RPO）以秒计。今年晚些时候会先开小范围 private preview。

**Monitoring v2** 重做可观测性：把有明确主张的服务健康信号、schema 探查、查询洞察与 mutation 追踪集中到一处。

**物化视图流水线可视化**给团队一张实时地图，看数据如何在各个物化视图之间流动，对不健康的刷新提供一键排障，并提供拖拽式的流水线构建器。

![](https://clickhouse.com/uploads/open_house_day1_may2026_image3_ed975af860.png)

*即将推出*的 **Schema 管理与优化**提供全引导、端到端的 AI 辅助 schema 管理体验：包含感知负载的推荐引擎、专用沙箱环境、自动化影响分析，以及零停机改 schema 的蓝绿部署引导流程。

![](https://clickhouse.com/uploads/open_house_day1_may2026_image10_182df22dd5.png)

在开发者与智能体一侧，**ClickHouse CLI** 是为智能体工作流设计的：官方 ClickHouse skills 可以直接装进 Cursor、Claude Code 等编码智能体。同一个 CLI 同时管理本地开发与生产 Cloud 服务。

**Query API Endpoints** 获得统一管理面板、企业级 RBAC、原生 IDE 集成与 MCP 工具支持。**AI 增强的 Query Builder** 让分析师可视化地拼出复杂查询，并在可视化构建器与 ClickHouse Assistant 之间自由切换。

**MCP-as-a-Service** 则让你直接在 ClickHouse Cloud UI 里拉起全托管、面向特定领域的远程 MCP server，带细粒度访问控制与自定义上下文支持。

合在一起，这些更新让 ClickHouse Cloud 更像一个完整的生产工作负载平台——不管查询来自仪表盘、notebook 还是智能体。

> 💡 **译注**：把「给智能体用的 CLI / MCP / skills」和「给人用的 UI」放进同一节，是这篇公告最值得注意的信号。传统数据库的接口分层是「人类用 GUI，程序用驱动」，而智能体既不是人也不是稳定程序：它需要可被发现的工具描述（skills）、可被组合的端点（MCP），以及和人类共用的权限模型（RBAC）。三者缺一，智能体就只能靠猜 SQL，而猜 SQL 的成本会以集群 CPU 的形式体现出来。

## Postgres 相关发布 {#postgres-announcements}

AI 负载正在消解事务型与分析型数据库之间的界线。过去只跑可预测、硬编码查询的应用，现在会突发产生大量由智能体驱动的请求，而这些请求需要技术栈两侧的数据共同作答。于是「各自用最好的」比以往更重要：OLTP 用 Postgres，OLAP 用 ClickHouse。但把两者组合起来，传统做法是分别部署，再用自研 CDC 流水线、消息中间件和编排逻辑把它们桥接。

**ClickHouse Postgres** 正是为填平这道沟而建，现在从 private preview 转为 public beta。该服务跑在本地 NVMe 存储上，把存储与计算放在同一处、而非依赖网络挂载卷，从而消除了事务型负载的首要瓶颈。

早期基准中，这带来**超过 AWS RDS 5 倍**的每秒事务数，比次优方案高 2.4 倍。高可用支持最多两个跨可用区的 standby 副本、向最快 standby 的同步提交，以及自动故障切换。持续把 WAL 归档到 S3 则提供时间点恢复（PITR）、分支（branching）与跨区域存活能力。

![](https://clickhouse.com/uploads/open_house_day1_may2026_image8_904253765c.png)

集成侧，一条 Postgres 原生 CDC 流水线把 insert、update、delete 直接流入 ClickHouse，不需要任何中间基础设施，同时支持并行的初始快照与持续复制。

为了让已经在 Postgres 上开发的团队更省事，新开源扩展 **pg_clickhouse** 让 ClickHouse 支持的表可以直接在标准 Postgres 会话里查询，并把投影、过滤与聚合透明下推到 ClickHouse，从而获得快速的分析查询。开发者继续用熟悉的 Postgres SQL 与工具，正确的引擎在背后处理正确的负载。

架构、基准与路线图的深入细节，请看[专文](https://clickhouse.com/blog/postgres-managed-by-clickhouse-beta)。

## ClickHouse 中的分布式查询 {#distributed-queries-in-clickhouse}

ClickHouse Cloud 现在支持多阶段分布式查询执行（private preview）。该特性通过在执行 stage 之间重新分区中间数据，把大 join 与高基数聚合扩展到多个节点。

并行副本已经把探测侧（probe side）的工作分发出去，但每个节点仍要从 join 右侧重建完整哈希表。高基数聚合也撞上类似的墙：最终聚合会收缩到单个协调者上。多阶段执行同时消除了这两个瓶颈。

![](https://clickhouse.com/uploads/open_house_day1_may2026_image1_73ff57b040.png)

worker 之间交换中间结果，按 join key 或 `GROUP BY` key 重新分区，各自处理问题的独立切片。

该特性建立在 ClickHouse Cloud 的共享存储架构上：任何 worker 都能访问任何数据，不存在固定的分片归属。这使得查询 stage 可以在可用算力之间动态分布，指向更弹性的执行方式——worker 池可以互换。

在 scale factor 100 的早期 TPC-H 测试中，完整基准套件在 8 节点上跑了 **54.7 秒**，相比单节点的 **117.6 秒**下降，约 **2 倍**提升；随着代价模型（cost-based optimizer）成熟，预期还有更多收益。

技术细节建议读[专文](https://clickhouse.com/blog/multi-stage-distributed-query-execution-clickhouse-cloud)。

## **Join 性能与其他内核改进**

我们介绍了过去一年 ClickHouse 的 JOIN 性能如何提升 **6 倍以上**：依靠相关子查询（correlated subqueries）、惰性物化（lazy materialization）、运行时过滤（runtime filters）与自动 join 重排序。这些优化与特性让 ClickHouse 在 TPC-H 及其他标准 JOIN 基准上追平成熟数仓，常常与 Snowflake、BigQuery、Databricks 等系统持平或更快。

![image5.png](https://clickhouse.com/uploads/image5_760140b60c.png)

我们也回顾了内核近期的其他改进，包括全文检索（Full-Text Search）正式[可用](https://clickhouse.com/blog/full-text-search-ga-release)——它回应了可观测性与 AI 负载最常见需求之一。

## ClickPipes {#clickpipes}

ClickPipes 现在原生进入 GCP！从今天起，GCP 上新建的 ClickHouse Cloud 服务会把 ClickPipes 跑在同一区域，获得更低延迟的摄取、数据本地性保证，以及与 GCP 原生特性更紧密的集成。

这包括对 Private Service Connect（PSC）的支持：越过 VPC 安全直连 GCP 托管服务；此前你必须通过 SSH 堡垒机打隧道。

注意：如果你在既有 GCP 服务上使用 ClickPipes，请联系客户经理讨论迁移方案。

![](https://clickhouse.com/uploads/open_house_day1_may2026_image9_9179adfb9e.gif)

为了进一步深化与 GCP 生态的集成，我们还宣布了面向 Google Cloud Pub/Sub 的新 ClickPipes 连接器（Private Preview）。如果 Pub/Sub 在你的技术栈里，现在可以订阅 topic 并直接流入 ClickHouse Cloud，无需额外基础设施。该连接器支持所有常见格式（JSON、Avro、Protobuf）与 schema registry 集成，支持基于属性的消息过滤、灵活的 seek 选项，以及按键有序投递。与所有连接器一样，它也可以通过 OpenAPI 与 ClickHouse Terraform provider 以程序方式管理。

## 把任意智能体接到你的实时数据上，零锁定 {#bring-any-agent-to-your-real-time-data-with-zero-lock-in}

AI 智能体是一种新负载，正在打破旧剧本：它们的查询量是人类分析师的十倍到百倍，成突发、同时到来，而多数分析引擎根本不是为此设计的。封闭的数据平台让情况更糟——把团队锁进有限且私有的模型、单一智能体和一种僵硬的工作方式里，同时成本一路飙升。智能体时代需要一个又快、又便宜、且拒绝锁定任何人的实时底座。

![](https://clickhouse.com/uploads/open_house_day1_may2026_image2_2a92f8d9fc.png)

今天我们推出 **ClickHouse Agents**：ClickHouse Cloud 上全托管的智能体分析服务，由 Claude 驱动，现进入 public beta。

每个 ClickHouse Cloud 用户都获得原生对话体验和无代码智能体构建器，可以在零配置的情况下构建扎根于自己数据的智能体。底层是沙箱化代码解释器、可共享 artifact、skills、memory 与多智能体工作流，全部构建在 LibreChat 之上——那个[去年 11 月并入 ClickHouse](https://clickhouse.com/blog/clickhouse-acquires-librechat) 的开源平台。

因为它原生支持 MCP，上下文可以从任何 MCP 兼容系统拉取。ClickHouse 恰好适配这个智能体时代：在数十亿行上做亚秒查询、PB 级规模、以及成本效率，是让智能体分析在生产里跑通的关键。客户不必在我们和他们已经喜欢的工具之间二选一：开箱用我们的智能体，构建或自带自己的智能体，在分析 AI 栈上同时拿到速度、透明与完全控制权。

## Langfuse 相关发布 {#langfuse-announcements}

如上一节所说，AI 智能体正在给数据系统引入一种根本不同的负载模式，可观测性平台感受到的冲击同样强烈。一次智能体运行可能在 LLM 调用与工具调用上产生数百个 observation，而有意义的信号很少在 trace 顶层——它需要生产与开发环境里深度的评估工作流。Langfuse 正是解决这个问题，团队[已在 1 月加入 ClickHouse](https://clickhouse.com/blog/clickhouse-acquires-langfuse-open-source-llm-observability)。

今天我们宣布 **Langfuse V4**：在 Langfuse Cloud 上处于 beta，自托管部署也即将可用。

这是一次「为扩展性而简化」的重写：把数据模型压缩成单张不可变的 observations 表，没有 join、没有去重。结果是仪表盘毫秒级加载、在许多重要路由上 **200 倍**查询性能、单个项目可从容承载数十亿事件——这些都得益于 ClickHouse 的性能。这次变更的细节见[技术博客](https://langfuse.com/blog/2026-03-10-simplify-langfuse-for-scale)。

在 V4 之上，我们还交付了更紧凑的改进闭环：Experiments 现在带改进过的 UI、基于代码的评估器（evaluator）与 CI/CD 工作流。这意味着 prompt 与智能体的改动在上生产前就能被打分：LLM-as-a-judge 支持分类型、布尔型与自由文本分数，并支持告警，让团队能在智能体规模上对分数与延迟的回退及时反应。

平台本身也在变成智能体原生：MCP server v2 把大部分 API 路由开放给智能体，Langfuse CLI 重写，skills 把每项 Langfuse 能力包装起来，让同一套积木对人和对智能体都可用。不久之后，这些 API 还会包含快速全文检索，让智能体能以更自由、更语义化的方式探查 trace。

最后，Langfuse Cloud 用户现在可以用 ClickHouse Cloud 身份登录，采用无缝、无需再管理一套独立账号。Langfuse 本身仍保持开源、OpenTelemetry 原生、可自托管，并按智能体负载的真实规模来构建。

## ClickStack 相关发布 {#clickstack-announcements}

### ClickStack Cloud {#clickstack-cloud}

今天我们宣布 **ClickStack Cloud** 的 private preview：一个构建在 ClickHouse 上的全托管、serverless 可观测性平台。团队可以把 OpenTelemetry 数据发到托管 OTLP 端点，然后在 ClickStack UI 里排查日志、指标与 trace，而无需自己运维 collector、摄取流水线或 ClickHouse 集群。ClickStack Cloud 以托管摄取、serverless 查询体验，以及直接建在 ClickHouse Cloud 上的集成可观测工作流进入 private preview。

在 private preview 期间，我们聚焦大规模可观测性负载真正关心的两件事：让摄取与查询基础设施独立扩展，以及根据团队实际使用遥测数据的方式来**自动调优**底层数据存储。

这意味着要改进那些能从常见查询模式中学习、并随时间自动优化遥测数据的系统。计划中的自动调优范围包括：物化经常被查询的字段、围绕常见过滤条件调整主键、为常见仪表盘与排查工作流增加物化视图与索引。这些能力将在 private preview 期间与早期用户和设计伙伴一起打磨。

private preview 名额有限。如果你对 ClickStack Cloud 感兴趣，请报名[预览计划](https://clickhouse.com/cloud/clickstack-cloud-waitlist)并说明你的可观测性负载。

![](https://clickhouse.com/uploads/open_house_day1_may2026_image6_0cf7b01fd7.png)

更多细节见[专文](https://clickhouse.com/blog/clickstack-cloud-private-preview)。

### Managed ClickStack {#managed-clickstack}

除 ClickStack Cloud 进入 private preview 之外，既有的 **Managed ClickStack** 现已正式可用（GA）。

Managed ClickStack 面向希望对可观测性栈保有直接运维控制权的团队，包括摄取流水线、算力规格、负载隔离、schema 设计与数据存储调优。用户自己管理 OpenTelemetry collector 与摄取架构，同时用 ClickHouse Cloud 作为底层可观测性数据存储。对许多大规模部署而言，这种控制权是优化性能、实现业界领先成本效率的必要条件。

![image8.png](https://clickhouse.com/uploads/image8_75f25bb9a6.png)

### PromQL 支持

我们相信 SQL 是数据分析的通用语言，但有些负载确实从领域专用语言中获益。面向 Prometheus 风格指标的 PromQL 就是一个例子。

作为可观测性发布的收尾，我们想分享 2026 年一个重要投入方向的早期预览：ClickHouse 与 ClickStack 中的 **PromQL 支持**。

在演示中，我们展示了通过 ClickStack UI 对 ClickHouse 执行 PromQL 查询。

![promql.png](https://clickhouse.com/uploads/promql_9967e55514.png)

这仍然非常早期。这里是有龙的。实现并不完整，行为会变，距离我们认为的生产可用还有很大差距。

对于足够好奇、想动手尝试的人：底层功能在 ClickHouse 里已可实验性使用，开源 ClickStack 里也有集成。

近期大部分工作聚焦在语言覆盖度与兼容性。目标很直接：现有 PromQL 查询指向 ClickHouse 时，行为应当符合用户预期。性能工作并行推进，让 PromQL 查询也能享受到 ClickHouse 引擎的规模与执行速度。

## 合作伙伴计划发布 {#partner-program-announcement}

ClickHouse 还推出了 **House Mates**，这是它第一个正式的合作伙伴社区与计划。启动时已有 25 家以上的技术合作伙伴、以及遍布六大洲的 35 家以上服务、咨询与渠道合作伙伴作为创始成员。计划分三条轨道：Technology、Services 与 Reseller，每条轨道各有三个层级：Ignite、Accelerate 与 Prime。权益随层级递增，包括联合市场推广、联合创新与集成支持、赋能与认证、激励，以及专属合作伙伴门户。更多细节见[发布博客](https://clickhouse.com/blog/introducing-house-mates)。

![image6.png](https://clickhouse.com/uploads/image6_39ae0d5084.png)

## 收尾 {#wrap-up}

今天的发布横跨分布式查询执行、可观测性、湖仓互操作、智能体分析与事务型负载，同时让团队保持对自己所用工具与架构的控制权。不管是自带智能体、自带 catalog、自带 collector，还是继续沿用熟悉的 Postgres 工作流，重点都一样：快的实时系统，且不锁定。

这些发布背后的性能提升同样可观：Postgres 负载吞吐超过 AWS RDS 5 倍以上，TPC-H scale factor 100 下分布式查询执行约快 2 倍，Langfuse V4 的查询性能最高提升 200 倍。明天我们会带着第二批发布与更深入的技术专场回来。

---

## Get started today

想知道 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[Sign up](https://console.clickhouse.cloud/signUp?loc=blog-cta-808-get-started-today-sign-up&utm_blogctaid=808)

---

## 总结

- **主线是「零锁定」而不是某项单点性能**：同一天里的 Postgres、分布式查询、智能体、ClickStack 与 PromQL，共同的主张是「你可以继续用原工具，只把存储与计算换掉」，这也是公告反复强调 bring your own agent / catalog / collector 的原因。
- **Postgres 的卖点藏在存储介质里**：5 倍于 RDS 的事务吞吐来自本地 NVMe 把存储与计算同置，而不是查询引擎变强；这决定了它适合延迟敏感的事务负载，而非替换现有的分析型 Postgres。
- **多阶段执行解决的是「单点收口」**：并行副本只分摊探测侧，构建侧哈希表与最终聚合仍会收缩到单节点；按 join / GROUP BY key 洗牌后瓶颈才真正消失，2 倍只是代价模型成熟前的起点。
- **Langfuse V4 的 200 倍来自删减而非优化**：单张不可变 observations 表、无 join、无去重——对"写多读多、几乎不改"的 trace 数据，这比在旧模型上调索引有效得多。
- **PromQL 请勿按生产预期评估**：官方自己写了「这里有龙」，实现不完整、行为会变；要试就在实验特性与开源 ClickStack 里试，不要在 SLA 相关的看板上依赖它。
- 一句话概括：这次发布把 ClickHouse 从「一个快引擎」往「一个不锁定的实时数据平台」推，代价是各能力成熟度差异极大——Postgres 与 ClickPipes 可上生产，PromQL 与跨区域复制还处在预览阶段。
