# ClickHouse 在 AWS re:Invent 2024 的产品发布汇总

> 原文标题：ClickHouse at AWS re:Invent 2024 - Product Announcement Roundup
> 原文链接：https://clickhouse.com/blog/reinvent-2024-product-announcements
> 发布日期：2024-11-26
> 原文作者：ClickHouse

---

## 核心要点

- 一次发布七项能力：BYOC 部署（Beta）、ClickPipes 的 Postgres CDC 连接器（私有预览）、AWS PrivateLink 与 VPC Lattice 跨 VPC 访问（Launch Partner）、Dashboards（Beta）、Query API Endpoints（GA）、原生 JSON 支持（Beta）、向量相似度索引（Early Access）。
- Postgres CDC 连接器来自几个月前完成的 PeerDB 收购，支持并行 snapshot，初始全量加载快 10 倍，持续复制延迟低至几秒。
- BYOC 让 ClickHouse Cloud 跑在客户自己的 AWS 账号里，已覆盖 11 个以上 AWS region，面向金融、网络安全、医疗等有数据驻留与合规要求的行业。
- Query API Endpoints 转 GA 后新增结果流式返回、可配置 CORS 域、更细的 RBAC，并推出可执行任意 SQL 的 generic endpoints。
- 原生 JSON 支持从 experimental 升到 Beta（PR #72294），依赖 dynamic 与 variant 数据类型实现，主要面向从 Elasticsearch / Rockset 迁移与直接加载 JSON。
- 向量搜索基于 usearch 与 HNSW 算法，即将进入 Beta，并已开放 Early Access 登记。

## 导读

这是 ClickHouse 参加 AWS re:Invent 2024 时的产品发布合集，一篇读完能拿到七条产品线的最新状态与成熟度标签（Beta / 私有预览 / GA / Early Access）。它回答的核心问题是：ClickHouse 在 AWS 生态里的短板——云上托管形态的合规约束、从 Postgres 迁数据的路径、跨 VPC 私有访问、原生 JSON 与向量搜索——分别补到了哪一步。因为是公告合集，文章偏「有什么」而不偏「怎么做」，需要判断是否可用的读者应重点看每节的成熟度标签和申请入口。

---

今年我们很高兴再次参加 AWS re:Invent！

除了办一场精彩的 [[Click]House Party](https://clickhouse.com/houseparty/vegas-2024)，我们还带来了一大批产品发布：

- [面向 AWS 的 Bring-Your-Own-Cloud 部署（Beta）](#bring-your-own-cloud-deployment-for-aws-beta)
- [ClickPipes 中的 Postgres CDC 连接器（私有预览）](#integrate-rds-postgres-and-clickhouse-cloud-with-postgres-cdc-connector-in-clickpipes-private-preview)
- [通过 AWS PrivateLink 与 VPC Lattice 实现跨 VPC 资源访问（Launch Partner）](#cross-vpc-resource-access-through-aws-privatelink-and-vpc-lattice-launch-partner)
- [Dashboards（Beta）](#dashboards-beta)
- [Query API Endpoints（GA）](#query-api-endpoints-ga)
- [原生 JSON 支持（Beta）](#native-json-support-beta)
- [使用向量相似度索引做向量搜索（Early Access）](#vector-search-using-vector-similarity-indexes-early-access)

请阅读下面的摘要，也欢迎到我们的 1737 号展位了解更多！

## 面向 AWS 的 Bring-Your-Own-Cloud 部署（Beta） {#bring-your-own-cloud-deployment-for-aws-beta}

我们很高兴宣布面向 AWS 的 Bring-Your-Own-Cloud（BYOC）进入 Beta！

这种新的部署模式允许你在自己的 AWS 账号里部署并运行 ClickHouse Cloud，让你两头的好处都拿到：既有 ClickHouse Cloud 的性能、可扩展性和简单性，又有运行在自己环境中的控制力与安全性。你不用操心安装、扩缩容或升级——这些我们都替你处理。

这种部署方式面向有严格数据驻留与安全要求的客户，比如金融服务、网络安全、医疗健康，以及其他需要处理 PII 或其他敏感信息、必须满足更高数据保护要求的行业。我们目前支持 11 个以上 [AWS region](https://clickhouse.com/docs/en/cloud/reference/supported-regions#aws-regions)，后续还会增加。

![0_reinvent.png](https://clickhouse.com/uploads/0_reinvent_380869ad8b.png)

👉 **[加入 BYOC 等待名单](https://clickhouse.com/cloud/bring-your-own-cloud)**

## 通过 ClickPipes 中的 Postgres CDC 连接器集成 RDS Postgres 与 ClickHouse Cloud（私有预览） {#integrate-rds-postgres-and-clickhouse-cloud-with-postgres-cdc-connector-in-clickpipes-private-preview}

我们很高兴宣布 ClickPipes 中的 Postgres Change Data Capture（CDC）连接器进入私有预览！

这套开箱即用的集成让客户只需点击几下，就能把 Postgres 数据库复制到 ClickHouse Cloud，并利用 ClickHouse 做极快的分析。该连接器既可用于持续复制，也可用于从 Postgres 做一次性迁移。这项集成免去了对外部 ETL 工具的需求——那些工具通常昂贵、缓慢，而且对 Postgres 不具备扩展性。借助并行 snapshot 等能力，你可以获得快 10 倍的初始加载，持续复制（CDC）的复制延迟可低至几秒。

ClickPipes 的 Postgres CDC 连接器支持任何 Postgres 数据库作为数据源，无论跑在云上还是本地——包括 [AWS RDS for PostgreSQL](https://aws.amazon.com/rds/postgresql/)。事实上，RDS Postgres 是我们客户中最常用的数据源。已经用这个连接器把 RDS Postgres 数据库接入 ClickHouse Cloud 的客户包括 [SpotOn](https://www.spoton.com/)、[Vueling](https://www.vueling.com/)、[Daisychain](https://www.daisychain.app/) 等。

![1_reinvent.png](https://clickhouse.com/uploads/1a_reinvent_5b2aeae5c3.png)

这次发布是几个月前[收购 PeerDB](https://clickhouse.com/blog/clickhouse-welcomes-peerdb-adding-the-fastest-postgres-cdc-to-the-fastest-olap-database) 之后的一个重要里程碑，目标是让 Postgres 与 ClickHouse 之间实现原生集成。它也顺应了一个跨客户的共同趋势：[GitLab](https://about.gitlab.com/blog/2022/04/29/two-sizes-fit-most-postgresql-and-clickhouse/)、[LangChain](https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain)、[Cloudflare](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/) 和 [Instacart](https://tech.instacart.com/real-time-fraud-detection-with-yoda-and-clickhouse-bd08e9dbe3f4) 都依靠 Postgres 与 ClickHouse 来解决大部分数据挑战。Postgres 承载他们关键任务的事务型与 Web 应用，ClickHouse 承载分析。两者都是为不同负载专门打造的数据库，并且共享同一套开源精神。随着 Postgres CDC 连接器的发布，我们让 Postgres + ClickHouse 的集成对客户来说更简单了。

👉 **[申请私有预览](https://clickhouse.com/cloud/clickpipes/postgres-cdc-connector)**

## 通过 AWS PrivateLink 与 VPC Lattice 实现跨 VPC 资源访问（Launch Partner） {#cross-vpc-resource-access-through-aws-privatelink-and-vpc-lattice-launch-partner}

我们很自豪地宣布，我们成为 AWS PrivateLink 与 VPC Lattice 跨 VPC 资源访问的 AWS Launch Partner！

借助 ClickPipes，你现在可以对特定数据源（例如 AWS MSK）授予单向访问权限。而借助 AWS PrivateLink 与 VPC Lattice 的跨 VPC 资源访问，你可以跨 VPC 和账号边界共享单个资源，甚至可以从本地网络共享，同时在经过公网时不牺牲隐私与安全。

![2_reinvent.png](https://clickhouse.com/uploads/2a_reinvent_bbccb49ee1.png)

支持这项新的 PrivateLink 能力，恰逢我们最近获得 AWS PrivateLink Service Ready Partner 资质。我们经历了 AWS 团队严格的验证流程，以证明我们的技术能力、方案可靠性与安全流程，因此你可以确信这项集成是健壮的。与 PrivateLink 和 VPC Lattice 的新集成，进一步印证了我们为你提供 AWS 上最好、最安全的 ClickHouse 体验的决心。

👉 **要开始配置资源共担，可以阅读[这篇公告博客](https://clickhouse.com/blog/clickpipes-crossvpc-resource-endpoints)**，它会带你走完通过 PrivateLink 与 VPC Lattice 配置跨 VPC 资源访问的完整流程。

## Dashboards（Beta） {#dashboards-beta}

![3_reinvent.png](https://clickhouse.com/uploads/3_reinvent_b0ed0d0c7f.png)

我们很高兴宣布 ClickHouse Cloud 中的 Dashboards 进入 Beta！

有了这项新能力，你可以用最强大的实时数据库做可视化，并在整个组织内分享数据。ClickHouse Cloud 的 SQL 控制台允许用户通过保存的查询（saved query）取数。借助 Dashboards，用户可以把保存的查询变成可视化图表，把图表组织到看板上，并通过[查询参数](https://clickhouse.com/docs/en/sql-reference/syntax#defining-and-using-query-parameters)与看板交互。

我们希望 ClickHouse Cloud 原生 Dashboards 能帮你把实时数据的访问面铺得更开。

👉 **开始使用请参考 [Dashboards 文档](https://clickhouse.com/docs/en/cloud/manage/dashboards)**

## Query API Endpoints（GA） {#query-api-endpoints-ga}

![4_reinvent.png](https://clickhouse.com/uploads/4_reinvent_7dd1562cc8.png)

我们很高兴宣布 ClickHouse Cloud 中的 Query API Endpoints 正式 GA！

已有客户在生产环境使用它，数千个活跃 endpoint 每天处理数百万请求。Query API Endpoints 让你点几下就能为保存的查询创建 RESTful API endpoint，然后直接在应用里消费数据，不必再折腾语言客户端或复杂的鉴权。我们[宣布 Beta 的那篇博客](https://clickhouse.com/blog/automatic-query-endpoints)更详细地描述了核心功能；而自首次发布以来，我们已经交付了若干改进，包括：

- 降低 endpoint 延迟，尤其是冷启动
- 增强 endpoint 的 RBAC 控制
- 可配置的 CORS 允许域
- 结果流式返回
- 支持所有 ClickHouse 兼容的输出格式

除这些改进之外，我们也很高兴宣布*通用查询 API endpoint（generic query API endpoints）*——它复用现有框架，允许你对 ClickHouse Cloud 服务执行任意 SQL 查询。通用 endpoint 可以在服务设置页面启用和配置。

……还没完！近期我们计划支持通过 Cloud API 和 Terraform 以编程方式创建和管理 endpoint、版本控制、缓存配置，以及进一步降低延迟。一如既往，欢迎把任何反馈或功能请求告诉我们！

👉 **开始使用请参考 [Query API Endpoints 文档](https://clickhouse.com/docs/en/get-started/query-endpoints)**

## 原生 JSON 支持（Beta） {#native-json-support-beta}

我们要发布 ClickHouse Cloud 中原生 JSON 支持的 Beta 版了！

原生 JSON 支持这项特性最近在社区里引起了惊人的关注——而且理由充分！它是一项强大的新增能力，让从 [Elasticsearch](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_the_billion_row_matchup) 或 [Rockset](https://clickhouse.com/comparison/rockset) 这类系统迁移变得容易得多，也让直接把 JSON 数据加载进 ClickHouse 变得容易。

![5_reinvent.png](https://clickhouse.com/uploads/5_reinvent_f033e1a015.png)

实现这项特性不是小工程。它依赖多个基础组件，比如 dynamic 和 variant 数据类型，来处理其复杂度；你可以读我们最近的博客[《我们如何为 ClickHouse 打造一个强大的新 JSON 数据类型》](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)了解更多。正因如此，我们最初以 experimental 形式发布它，并与选定客户做了私有预览。收到的反馈非常积极，它帮助我们完善了功能路线图，也让我们有信心把它推进到 [beta](https://github.com/ClickHouse/ClickHouse/pull/72294)，让更多用户开始用上它。

👉 **开始使用请[联系支持](https://clickhouse.com/docs/en/cloud/support)，在你的云服务上启用。**

## 使用向量相似度索引做向量搜索（Early Access） {#vector-search-using-vector-similarity-indexes-early-access}

最后但同样重要的——我们宣布用于近似向量搜索的向量相似度索引进入 early access！

ClickHouse 已经为基于向量的场景提供了很强的支持，包括[多种距离函数](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions)，以及执行线性扫描的能力。此外，我们最近加入了一种实验性的[近似向量搜索方案](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/annindexes)，由 [usearch](https://github.com/unum-cloud/usearch) 库和 Hierarchical Navigable Small Worlds（HNSW）近似最近邻搜索算法驱动。今天我们很高兴宣布，这项特性即将在 ClickHouse Cloud 进入 Beta，并且已开放 early access 登记，让用户在自己的数据上试用。

![6_reinvent.png](https://clickhouse.com/uploads/6_reinvent_c6579d4aa9.png)

👉 **开始使用请[登记 early access 等待名单](https://clickhouse.com/cloud/vector-search-index-waitlist)。**

## 立即开始！

希望你喜欢这些发布。如果你还不是 AWS 上的 ClickHouse Cloud 用户，可以通过 [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-jettukeanwrfc?trk=cf6e7ff3-7f21-4339-8254-6e13f0d635d7&sc_channel=el&source=clickhouse) 或直接在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 注册。无论哪种方式，你都能获得 300 美元额度用于免费试用；如果你属于 [AWS Startup 计划](https://aws.amazon.com/startups/offers/clickhouse?lang=en-US)，还能享受更多权益。

> 💡 **译注**：这篇的价值主要在成熟度标签，而不是功能描述。同一家公司对同一功能会用 Beta / 私有预览 / Early Access / GA 四个不同词汇，它们对应的 SLA 和可用范围差别很大：GA 才有正式支持承诺；Beta 通常已开放但接口可能变；私有预览要单独申请、且可能绑定特定客户；Early Access 基本是「给你先试，别上生产」。把七个功能排在一起看，能读出 ClickHouse 当时的优先级判断——补 Postgres 迁移路径（PeerDB 收购后立刻出货）和补云上合规形态（BYOC）排在前面，向量搜索这种前沿能力反而放在最后一节。

## 总结

- **七项发布的成熟度差异比功能本身更重要**：只有 Query API Endpoints 是 GA；BYOC、Dashboards、原生 JSON 是 Beta；Postgres CDC 是私有预览；向量索引是 Early Access。生产选型必须按这个标签排队。
- **Postgres 路线被重点补齐**：PeerDB 收购几个月后就以 ClickPipes 连接器形式出货，支持任意 Postgres（含 RDS）、并行 snapshot，10 倍初始加载与秒级 CDC 延迟，直指「用外部 ETL 迁 Postgres」这个旧痛点。
- **BYOC 解决的是合规而非性能**：它把 ClickHouse Cloud 的控制面留在 ClickHouse、数据面放进客户自己的 AWS 账号，覆盖 11 个以上 region，面向 PII 与数据驻留敏感行业。
- **Query API Endpoints 的 GA 补上了「应用直接取数」这一环**：从保存的查询一键生成 RESTful endpoint，附带结果流式返回、CORS 配置与更细的 RBAC；generic endpoint 还能执行任意 SQL。
- **原生 JSON 与向量索引是两条长期赛道**：前者让 Elasticsearch / Rockset 迁移可行，后者用 usearch + HNSW 做近似最近邻；两者都还在 Beta / Early Access，不适合立即上核心生产。
- 一句话：这次 re:Invent 的主线是「在 AWS 上把 ClickHouse 的形态补齐」，功能清单反而是副产品。
