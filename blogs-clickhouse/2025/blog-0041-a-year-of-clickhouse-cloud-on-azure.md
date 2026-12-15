# 面向 Agent 的分析、数据湖支持，以及更多：ClickHouse Cloud 登陆 Azure 这一年

> 原文标题：Agent-Facing Analytics, Data Lake Support, and More: A Year of ClickHouse Cloud on Azure
> 原文链接：https://clickhouse.com/blog/a-year-of-clickhouse-cloud-on-azure
> 发布日期：2025-05-14
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Cloud 自 2024 年 6 月在 Azure 上线一年，已在 Azure 上跑起 Weights & Biases 的 LLM 可观测性工具 Weave、Astronomer 的 Astro Observe 等生产负载。
- 结合 Azure OpenAI 与 [MCP](https://github.com/ClickHouse/mcp-clickhouse/)，可以搭建让 LLM 查询、解释、汇总 ClickHouse 数据的工作流；数据全程留在 Azure 内，合规与数据移动成本都可控。
- **Delta Lake** 自 ClickHouse **25.4** 版本起可在 Azure 生态使用，接入了 [delta kernel](https://delta.io/blog/delta-kernel/)；**Unity Catalog** 开源版已可用，托管服务「即将到来」。
- 新发布 **ClickPipes 的 Azure Blob Storage connector**（Private Preview），支持一次性加载与持续摄入，通过原生 `azureBlobStorageCluster` 表函数实现**精确一次**写入。
- **AzureQueue** 表引擎自 **24.7** 版本引入，可周期性检查对象存储并把新文件自动导入 ClickHouse。
- Postgres CDC connector 原生支持 Azure Flexible Server for Postgres，初始加载快 **10 倍**——TB 级数据从「数天」缩短到「数小时」，延迟低至数秒。

## 导读

这是一篇按季度节奏写的产品进展公告，盘点 ClickHouse Cloud 在 Azure 上一年间补齐了哪些能力。它回答的问题很具体：一个已经把数据和身份体系放在 Azure 上的团队，用 ClickHouse 时还会在哪些地方被卡住——从 AI 侧的数据接入、数据湖格式的互操作，到对象存储/Postgres/Event Hubs 的数据导入，再到 BI 工具与安全合规。文中唯一的技术细节集中在 ClickPipes 的那个 Blob Storage connector 上：它没有另造一套加载器，而是复用原生表函数再加上 retry 与 exactly-once。如果你正在评估「Azure 上做实时分析」的可行性，这篇给的是功能清单与版本号，而不是架构决策。

---

![04 (1).png](https://cms.clickhouse-dev.com:1337/uploads/04_1_c29ff2cb5a.png)

自去年 [ClickHouse Cloud 在 Microsoft Azure 上线](https://clickhouse.com/blog/clickhouse-cloud-is-now-generally-available-on-microsoft-azure)以来，开发者、数据工程师和架构师的反响非常热烈。这并不意外——ClickHouse 开源已有十多年，被用于一些最苛刻的生产负载，包括微软自家的 [PB 级 Web 分析产品 Clarity](https://clarity.microsoft.com/blog/why-microsoft-clarity-chose-clickhouse)。

如今 ClickHouse 作为开箱即用的云原生数据库在 Azure 上可用，创新者和构建者已经用我们的平台来支撑高性能分析负载驱动的交互式数据应用。例如，[Weights & Biases 发布了 Weave](https://clickhouse.com/blog/weights-and-biases-scale-ai-development)——一个基于 ClickHouse Cloud 构建、在 Microsoft Azure 上可用的 LLM 可观测性工具，帮助开发者在生产环境监控和扩展生成式 AI 应用。同样，[Astronomer 发布了 Astro Observe](https://clickhouse.com/blog/why-astronomer-chose-clickhouse-to-power-its-new-data-observability-platform-astro-observe)——一个在 Microsoft Azure 上由 ClickHouse 驱动的可观测性平台，借助 OpenLineage 和 AI 驱动的诊断，让 Airflow 用户获得实时的管道洞察。

在这些用户与用例的初步成功基础上，我们进一步加大了对 Azure 生态的支持，让 Azure 客户更容易用上 ClickHouse Cloud。

本文余下部分覆盖我们最新的产品发布：从 AI 生态与数据湖支持，到数据导入和编程语言扩展。最后我们谈谈云架构的演进、企业级安全与合规。

## 用 Azure OpenAI 做面向 Agent 的分析

把 Azure OpenAI 与 ClickHouse 集成，为 Azure 生态内的实时分析与自然语言交互提供了强大基础。[面向 Agent 的分析](https://clickhouse.com/blog/agent-facing-analytics)——即由 AI 应用消费和解读数据来辅助用户或触发工作流——从这套组合中获益极大。ClickHouse 高性能的列式存储引擎，加上以低延迟查询处理海量数据的能力，使它特别适合驱动这类响应式、数据密集型应用。

![announce1.png](https://cms.clickhouse-dev.com:1337/uploads/announce1_75e47bedf5.png)

借助 Azure OpenAI 对 [Model Context Protocol（MCP）](https://github.com/ClickHouse/mcp-clickhouse/)的支持，开发者可以构建结构化、多步的工作流，引导大语言模型去查询、解读和汇总存放在 ClickHouse 里的数据。通过 Azure OpenAI 可用的 GPT-4.1 这类模型特别适合 MCP 场景，因为它们支持 function calling、结构化推理与工具集成。由于 ClickHouse 在 Azure 上是原生提供的托管服务，所有数据都留在 Azure 环境内，从而保证合规、减少数据移动、也让性能更顺。这套集成让组织能够构建分析助手，用上会话式 AI 与实时数据处理，而不必离开 Azure 云。

## Azure Data Lake 支持

除了 ① 拥有 MergeTree 这一面向低延迟查询和高写入吞吐的高性能原生格式，ClickHouse 还提供读写 **70 多种**数据格式的能力，包括 ② Parquet、Avro、JSON，以及 Iceberg 和 ③ Delta Lake 这样的开放数据湖格式。

用户越来越希望把实时分析数据库的能力与开放表格式结合起来，受此驱动，我们正专注于加深与 Azure Data Lake 以及 Azure 上 Databricks 的集成。

![11 (1).png](https://cms.clickhouse-dev.com:1337/uploads/11_1_14cf803cb4.png)

### 在 Azure 上查询 Delta Lake

ClickHouse 支持 Delta Lake 已有一段时间，但从 [25.4 版本](https://github.com/ClickHouse/ClickHouse/pull/74541)起，它在 Azure 生态里也可用了。现在你可以用 ClickHouse 查询存在 Delta Lake 表里的数据，无论这些表由 Databricks 管理，还是作为自管理 Delta Lake 表跑在 Azure 上。你只需要提供表路径和访问凭据。由于 ClickHouse 集成了 [delta kernel](https://delta.io/blog/delta-kernel/)，这项集成会随时间自动、无缝地升级。了解更多见我们的文档，详细内容在[这里](https://clickhouse.com/docs/sql-reference/table-functions/deltalake )。


### Azure 上的 Databricks Unity Catalog

④ Unity Catalog 集成在开源版里[已经可用](https://github.com/ClickHouse/ClickHouse/pull/76988)，托管服务[即将到来](https://github.com/ClickHouse/ClickHouse/pull/80013)，它将大幅简化你把 ClickHouse 与 Databricks 当作联合数据平台使用的体验：Databricks 提供大规模数据湖管理，ClickHouse 在该数据之上承担实时分析查询。一旦把 ClickHouse 接到 Unity Catalog，你就能无缝发现表并安全地查询 Databricks 生态里的数据。详见我们的[指南](https://clickhouse.com/docs/use-cases/data-lake/unity-catalog)。

## 数据导入

我们在让 Azure 用户易于把数据导入 ClickHouse 上投入很多，目标是缩短构建与维护应用的价值实现时间。[ClickPipes](https://clickhouse.com/cloud/clickpipes) 是我们用来把海量数据搬进 ClickHouse 的集成引擎，支持直连 Azure Blob Storage、Flexible Server for Postgres 和 Event Hubs。ClickHouse 开源版也通过多种表函数原生支持 Azure Blob Storage。此外，Azure Data Factory 原生支持写入和读取 ClickHouse。

### ClickPipes 支持 Azure Blob Storage

今天我们很高兴宣布 **ClickPipes 的 Azure Blob Storage connector**，现已进入 Private Preview。该 connector 让客户能把 Azure Blob Storage 里的文件无缝加载进 ClickHouse Cloud。它支持两种摄入模式：**一次性加载**，以及随新文件被加入存储容器而进行的**持续摄入**。

[点此申请 Private Preview](https://clickhouse.com/cloud/clickpipes/azure-blob-storage-connector)。

该 connector 为支撑企业级负载而构建，具备以下能力：

1. **为可靠性而生**——底层利用 ClickHouse 原生的 [`azureBlogStorageCluster`](https://clickhouse.com/docs/sql-reference/table-functions/azureBlobStorageCluster) 表函数，并在此基础上增强了可靠性、提供完全托管的体验。从对象存储加载数十亿（甚至数万亿）行很容易因为瞬态网络问题出错——重试并不简单，处理重复也很棘手。该 connector 自动处理重试并保证**精确一次摄入**，你无需担心数据一致性或部分加载。
2. **安全内建**——支持从私有桶摄入，通过包含账户名与密钥的连接字符串进行认证，也可以用存储账户 URL 指定。你还可以在连接字符串里使用共享访问签名（SAS），在不交出存储账户密钥的前提下获得限时访问。
3. **为性能优化**——connector 会根据你的负载和 ClickHouse 实例规格动态调整摄入，例如调整摄入并行度、调优 ClickHouse 专属设置等。
4. **完全托管的体验**——connector 完整集成进 ClickHouse Cloud 体验之中：高可用、内建的指标与监控（包括吞吐量）、用于错误诊断与调试的详细日志、原地编辑 pipe（例如新增列）等等。

> **Note**：持续摄入可能有些限制，例如桶内文件数量的上限。Private Preview 期间我们会与你一起推进实施。

![Azure Blob Storage.gif](https://cms.clickhouse-dev.com:1337/uploads/Azure_Blob_Storage_8df8563bb7.gif)

### AzureQueue 与 azureBlobStorage

除了完全托管的 ClickPipes Blob Storage connector，也可以直接从 ClickHouse 访问 Azure Blob Storage：用 [azureBlobStorage 表函数](https://clickhouse.com/docs/sql-reference/table-functions/azureBlobStorage)做临时查询，用 [AzureQueue 表引擎](https://clickhouse.com/docs/engines/table-engines/integrations/azure-queue)做持续导入。AzureQueue 在 ClickHouse [24.7 版本](https://github.com/ClickHouse/ClickHouse/pull/65458 )引入，会周期性检查对象存储并把数据自动加载进 ClickHouse。它支持 ClickHouse 支持的全部格式，将简化你的数据加载流程。

### Azure Flexible Server（Postgres CDC）

我们发布了 ClickPipes 的 Postgres CDC connector，使 Postgres 数据库——无论托管还是自建——都能无缝复制到 ClickHouse Cloud。该 connector 替代了那些并非为 Postgres 而生的复杂、缓慢且昂贵的 ETL 工具。它原生支持 [Azure Flexible Server for Postgres](https://clickhouse.com/docs/integrations/clickpipes/postgres/source/azure-flexible-server-postgres)，并带有诸多优化，使初始加载快 **10 倍**——TB 级数据从数天缩短到数小时——延迟低至数秒。它还支持 Postgres 原生特性，比如分区表，以及数组、JSONB、TOAST 列等复杂数据类型。

这个 connector 的愿景是让 Azure 的 Postgres 用户无缝获得**「默认数据栈」**（Postgres + ClickHouse），这个栈已被 [GitLab](https://about.gitlab.com/blog/2022/04/29/two-sizes-fit-most-postgresql-and-clickhouse/)、[Cloudflare](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse) 和 [Instacart](https://tech.instacart.com/real-time-fraud-detection-with-yoda-and-clickhouse-bd08e9dbe3f4) 这样的领先公司采用，也被 [LangChain](https://clickhouse.com/blog/langchain-why-we-choose-clickhouse-to-power-langchain)、[LangFuse](https://langfuse.com/blog/2024-12-langfuse-v3-infrastructure-evolution) 等众多领先 AI 公司采用，以解决多数数据挑战。这个栈让企业用对的工具做对的事，分别处理事务型与分析型负载，同时仍然享有开源技术的灵活与强大。

### Azure Event Hubs

ClickPipes 还包含 Azure Event Hubs 的源[连接器](https://clickhouse.com/docs/integrations/clickpipes/kafka#azure-eventhubs)。它让客户能以低至数秒的延迟，把事件数据从 Azure Event Hubs 实时流式写入 ClickHouse。这非常适合网站分析、IoT 设备数据，以及其他需要低延迟摄入与高并发快速查询的实时分析场景。

该 connector 免除了对外部 ETL 工具的需求，因为它完全集成在 ClickHouse Cloud 内。它专为 ClickHouse 构建，具备自动的列与类型推断、原生数据类型映射、可自定义的表引擎与排序键，以及通过副本并行流、调优摄入设置等性能优化，带来高性能的流式体验。

### Azure Data Factory

对偏好 Azure Data Factory 的用户，它提供了极好的数据集成层，可以往 ClickHouse 写数据、也可以从中读数据，其设计数据管道的界面相当直观。

![announce3.png](https://cms.clickhouse-dev.com:1337/uploads/announce3_ab58153f19.png)

_从 Microsoft Azure Data Factory 创建 REST 服务以把数据加载进 ClickHouse_

如果你想用 Microsoft Data Factory，获取高摄入吞吐的最优方式是使用 REST 接口。更多关于使用 Azure Data Factory 的信息见[我们的文档](https://clickhouse.com/docs/integrations/azure-data-factory/http-interface)。

## 开发者体验

### Azure Data Synapse

[Azure Synapse Analytics](https://azure.microsoft.com/en-us/products/synapse-analytics) 是一项把大数据、数据科学与数仓结合起来的集成服务，支持快速、大规模的数据分析。在 Azure Synapse Analytics 里，你可以用我们的 ClickHouse Spark connector 创建按需集群，运行与 ClickHouse 及其他服务交互的数据变换、机器学习和集成任务。

![announce4.png](https://cms.clickhouse-dev.com:1337/uploads/announce4_9203680606.png)

_把 ClickHouse Spark Connector 直接加进你的 Synapse Notebook_

有多种上手方式：把 connector 配置为默认包、在 Spark pool 层级设置，或直接在 session 里使用。详情见[如何把 ClickHouse 添加为 catalog](https://clickhouse.com/docs/integrations/azure-synapse) 的文档。

### chDB .NET

chDB 是我们由 ClickHouse 驱动的进程内 OLAP 引擎，让用户能在应用内部、对本地文件和对象存储运行 ClickHouse 速度的查询。chDB 支持 Parquet、Arrow、JSON 等 **60 多种**数据格式。

![announce5.png](https://cms.clickhouse-dev.com:1337/uploads/announce5_5e0ab31a09.png)

_chDB 的 .NET 架构_

现在，多亏我们出色的社区成员 [Andreas Vilinski](https://github.com/vilinski)，[chDB 有了 .NET 绑定](https://github.com/chdb-io/chdb-dotnet)。用户只需用 C# 或 F# interactive（`dotnet fsi`）写几行代码，就能在自己的程序里用上 chDB。

```csharp
using ChDb;

var result = ChDb.Query("select version()");
Console.WriteLine(result.Text);
// 23.10.1.1
var s = new Session();
var result = s.Query("select * from system.formats where is_output = 1", "PrettyCompact");
// ┌─name───────────────────────────────────────┬─is_input─┬─is_output─┬─supports_parallel_parsing─┬─supports_parallel_formatting─┐
// │ Prometheus                                 │        0 │         1 │                         0 │                            0 │
// │ PostgreSQLWire                             │        0 │         1 │                         0 │                            0 │
// │ MySQLWire                                  │        0 │         1 │                         0 │                            0 │
// │ JSONEachRowWithProgress                    │        0 │         1 │                         0 │                            0 │
// │ ODBCDriver2                                │        0 │         1 │                         0 │                            0 │
// ...
var result = s.Query("DESCRIBE s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/house_parquet/house_0.parquet')");
Console.WriteLine(result.Text);
```

_在 C# 中使用 chDB 的示例_

```fsharp
#r "nuget: chdb"

open ChDb

// 默认以 PrettyCompact 格式打印结果
let result = ChDb.Query "select version()"
printfn "%s" result.Text
// 或者把结果保存成任意支持格式的文本或二进制文件
let result = ChDb.Query("select * from system.formats where is_output = 1", "CSVWithNames")
System.IO.File.WriteAllBytes("supported_formats.csv", result.Buf)
```

_在 F# interactive 中使用 chDB 的示例_

无论你用哪种语言，都有 [Java](https://github.com/chdb-io/chdb-java)、[Go](https://github.com/chdb-io/chdb-go)、[NodeJS](https://github.com/chdb-io/chdb-node)、[Rust](https://github.com/chdb-io/chdb-rust) 和 [Ruby](https://github.com/chdb-io/chdb-ruby) 的绑定可以在 Azure 生态里使用。

> 💡 **译注**：为什么 chDB 这类「进程内引擎」值得单独做语言绑定？因为它的定位不是替代 ClickHouse 服务端，而是替代「把数据导出成 Parquet 再用 pandas/DuckDB 读」这一步——数据不出进程、不需要跑一个集群、也不需要网络往返。代价是它没有并发写入、没有副本与分布式查询，只适合单机分析场景；一旦需要多人共享或数据量超过单机内存，还是得回到 ClickHouse Cloud。

## 商业智能

我们都知道那句老话：「一图胜千言。」但由图表和可视化组成的仪表盘，每天实时支撑着成千上万个商业决策。无论是像 [Microsoft Clarity](https://clarity.microsoft.com/) 那样捕捉用户行为、洞察用户在你的应用里怎么用，还是给员工搭自助仪表盘的内部工具——比如 Microsoft WebXT 团队用于内部数据分析的产品（[看 Satish Manivannan 讲这些产品](https://clickhouse.com/blog/self-service-data-analytics-for-microsofts-biggest-web-properties)）——他们选择 ClickHouse，是因为它能存储和查询从 Microsoft Edge 浏览器、Bing 搜索、MSN、Microsoft Advertising 和 Maps 摄入的那个量级的数据。

### Power BI connector

Power BI 是全球各行业、各组织广泛使用的领先商业智能平台之一。去年我们与合作伙伴 Microsoft 紧密合作，宣布 ClickHouse Power BI Connector 成为 [Microsoft Power BI 的官方数据源](https://clickhouse.com/blog/announcing-clickhouse-connector-tableau)。

我们的 Power BI connector 支持 Power BI（语义模型与 Dataflows）以及 Fabric（Dataflow Gen2），让你能构建并发布由 Power BI Desktop 制作的仪表盘。今天如果你想用 Power BI Service，需要创建一个[本地数据网关](https://learn.microsoft.com/en-us/power-bi/connect-data/service-gateway-onprem)，搭建起来很容易（见[如何用本地数据网关配置 connector](https://learn.microsoft.com/en-us/power-bi/connect-data/service-gateway-custom-connectors)）。我们正在努力让这个体验更好，也欢迎你去[给 Microsoft 社区论坛的帖子投票](https://community.fabric.microsoft.com/t5/Fabric-Ideas/Clickhouse-connector-in-PowerBI-Service/idi-p/4658948)。

## 企业级云架构

过去一年，Azure 上的 ClickHouse Cloud 推出了新的[云架构增强](https://clickhouse.com/blog/evolution-of-clickhouse-cloud-new-features-superior-performance-tailored-offerings)，用于改善可扩展性、性能和韧性。其中包括计算与计算分离，让多个计算副本独立扩展并访问共享存储，从而获得更好的负载隔离与并行度。此外还引入了新的「make before break」（MBB）扩缩模型，允许 ClickHouse 在垂直扩缩时先启动新节点再下线旧节点，把查询中断降到最低。这些变化显著提升了平台在 Azure 上大规模支撑实时分析的能力。对企业用户，新特性还包括计划内升级，以及跨 region 备份等高级灾难恢复选项。

## 企业级安全

ClickHouse Cloud 按企业级安全标准构建：控制台用户支持强密码配合多因素认证、社交登录或单点登录（SSO），可配置 IP 过滤限制入站流量，提供带服务级控制基于角色的访问，提供用于自动化的安全 API，以及控制台级活动日志。此外，数据库要求强密码、具备细粒度基于角色的访问，并默认提供审计日志。控制台和数据库的所有数据默认在静态与传输中加密。

除这些标准能力外，我们还支持 [Azure Private Link](https://azure.microsoft.com/en-us/products/private-link) 直连你的 ClickHouse Cloud 服务，并支持用 Microsoft 账户登录——通过 Microsoft 社交登录，或用 [Entra ID](https://www.microsoft.com/en-us/security/business/identity-access/microsoft-entra-single-sign-on) 做 SSO。

即将推出的还有：我们正在开发相关能力，让客户用服务身份安全连接 Azure blob storage，为 Azure 上的 ClickHouse 数据库启用由客户管理密钥的透明数据加密，并提供符合 PCI 与 HIPAA 的服务。

## Azure Marketplace

ClickHouse Cloud 于 2024 年 6 月在 Azure 上线，凭借高性能以及与 Azure 生态的无缝集成——包括[查询](https://clickhouse.com/docs/en/sql-reference/table-functions/azureBlobStorage) Azure Blob Storage、通过 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 摄入数据、用 Microsoft Power BI [connector](https://clickhouse.com/blog/official-microsoft-power-bi-connector) 做可视化——在实时分析、数据仓库和可观测性场景被快速采用。

[Azure Marketplace 上的 ClickHouse Cloud](https://clickhouse.com/blog/clickhouse-cloud-is-now-generally-available-on-microsoft-azure) 还符合 Microsoft Azure Consumption Commitment（MACC）计划的资格，让客户可以把已有的 Azure 承诺消费额用于 ClickHouse Cloud。这简化了采购、让预付资金得以利用，并且 Azure MACC 资金可覆盖 ClickHouse Cloud 的 100% 成本，最大化价值与成本效益。

## 立即开始

随着 Azure 上的 ClickHouse Cloud 持续演进，我们的焦点始终是交付实时分析团队所需的性能、灵活性与规模。从存储计算分离这样的架构改进，到与 Azure 服务的无缝集成，我们致力于让你比以往更容易在云上构建快速、高效的分析方案。

📍 **来 Microsoft Build 2025 找我们——415 号展位**——我们很想和你交流，展示新东西。

🚀 **想亲自体验？** 今天就在 Azure 上开始你的 **ClickHouse Cloud 试用**，[直接开始](#)或通过 [Azure Marketplace](#)，并获赠 300 美元免费额度。

📞 **想深入了解？** [预约销售会议或演示](#)，探讨 ClickHouse Cloud 如何融入你的 Azure 架构。

---

## 总结

- **这次的看点是「补齐」而不是「新增」**：Delta Lake、Unity Catalog、Blob Storage、Event Hubs、Postgres CDC、Power BI——每一项都对应 Azure 用户既有技术栈里的一个断点，码齐之后才谈得上「在 Azure 上做实时分析」。
- **版本号是判断可用性的关键。** Delta Lake 从 ClickHouse 25.4 起进 Azure 生态、AzureQueue 从 24.7 起可用，而 Unity Catalog 托管版还只是「即将到来」——选型时别把 roadmap 当现状。
- **ClickPipes 的 Blob connector 是「原生表函数 + 托管包装」的典型范式。** 底层仍是 `azureBlobStorageCluster`，价值加在自动重试与 exactly-once 上：从对象存储加载数十亿行最大的坑不是吞吐，是重试带来的重复与部分加载。
- **持续摄入有限制。** 官方自己标注了「桶内文件数量上限」这个 caveat，意味着超大桶或海量小文件的场景要么分桶、要么改用 `AzureQueue` 表引擎。
- **安全侧的两个「即将」值得等一下。** 用服务身份连 Blob Storage、以及客户自管密钥的透明加密，这两项落地前，金融与医疗类客户通常还过不了评审。
