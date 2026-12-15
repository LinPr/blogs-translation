# ClickHouse 2025 年度回顾：这一年我们发布了什么

> 原文标题：What’s new in ClickHouse – 2025 roundup
> 原文链接：https://clickhouse.com/blog/clickhouse-2025-roundup
> 发布日期：2026-07-30

---

## 核心要点

- **SharedCatalog** 于 7 月上线，把数据库与表元数据的协调集中化，带来云规模的高并发 DDL、更健壮的删除与新增 DDL 操作，以及不再依赖磁盘的无状态节点——服务创建与唤醒因此大幅加速。
- **Warehouses** 在 1 月 GA，实现真正的计算-计算分离，可把仓库标记为只读或读写；手动横向扩容 GA 后单服务最多可扩到 **20 个副本**，单副本服务则用于测试与非 HA 场景。
- 全球新增多个区域：AWS 以色列（特拉维夫）、首尔、中东（UAE），GCP 日本（asia-northeast1），Azure UAE North（私有区域）；**AWS BYOC 正式 GA**，可在自有 VPC 内部署全托管 ClickHouse。
- **ClickStack** 以 ClickHouse 为原生存储，用统一数据模型承载 logs、traces、metrics 与 session replay，配合原生 JSON、时间窗口查询优先级与物化视图加速，把可观测性负载和业务分析放到同一平台。
- 合规与安全侧新增 **Enterprise 层**，AWS 与 GCP 多区域提供 HIPAA 合规服务、部分 AWS 区域提供 PCI 合规；CMEK 扩展到 GCP，TDE 覆盖 AWS 与 GCP，并新增 API key IP 过滤器。
- 数据库侧：向量相似度搜索在 **25.8** GA（含二值量化），**25.10** 引入 `QBit` 类型；倒排索引在 25.10 重写以支持超出内存的数据集；Iceberg 支持在 25.8 加上写入、25.10 补齐 `ALTER UPDATE` 与分布式写，完成读写对等。

## 导读

这是一篇年度盘点，按基础设施与性能、全球扩张、开发者体验、AI 能力、ClickStack、安全合规、数据集成、监控、备份、数据库更新十条线，把 ClickHouse 在 2025 年发的东西一次性列清。核心叙事是：ClickHouse Cloud 通过 SharedCatalog 换了元数据底座，从而真正做到"无状态计算 + 弹性伸缩"，同时把可观测性（ClickStack）、数据接入（ClickPipes）和企业合规补成完整产品面。文章的价值在于给出了一条可以按图索骥的版本时间线——哪个能力落在 25.4、25.8 还是 25.10，都能对上号。读完你能判断自己关心的能力现在是否可用、在哪个版本进入 GA。

---

2025 年对 ClickHouse 来说是转型之年。我们推出了重大的基础设施改进，扩大了全球覆盖，增强了安全与合规能力，并发布了一批让实时分析更快、更易用的新功能。下面是这一年我们交付内容的完整盘点。

## 基础设施与性能：为规模而生

**SharedCatalog：云规模性能的新地基**

我们做出的最重要的架构改进之一，是在 7 月引入 SharedCatalog。这套集中式元数据协调系统从根本上改变了 ClickHouse Cloud 管理数据库与表元数据的方式，带来几个关键收益：

- 云规模的 DDL 操作，可从容应对高并发
- 更健壮的删除操作，以及新增的 DDL 操作
- 服务创建与唤醒极快——无状态节点启动时不再依赖磁盘
- 无状态计算可同时无缝支持 ClickHouse 原生格式与 Iceberg、Delta Lake 这类开放格式

这次架构转变让 ClickHouse Cloud 能扩展到前所未有的规模，同时保持用户期待的性能。

> 💡 **译注**：元数据从"每个节点各自持有一份"变成"集中协调"，是这里最关键的一步。节点不再需要本地磁盘上的元数据副本才能启动，扩容和唤醒就退化成纯粹的进程启动；同时 DDL 的并发冲突由中心统一裁决，不必再靠节点间互相等待。换句话说，弹性伸缩的瓶颈往往不在计算本身，而在元数据的一致性，SharedCatalog 换掉的正是这个瓶颈。

**计算-计算分离（Warehouses）**

1 月，Warehouses 正式 GA，带来真正的计算-计算分离。这个特性允许你把特定仓库指定为读写或只读，从而按成本与性能同时优化架构。无论你是在单副本服务上跑可重启的 ETL 任务，还是跑高可用的生产负载，Warehouses 都提供了所需的控制粒度。

**纵向扩容改进**

为了在扩容事件期间提升性能与可靠性，我们引入了 Make-Before-Break 纵向扩容。在这一增强下，新副本先上线，旧副本随后才被移除，消除了切换期间的容量空窗。结果是更快、更平滑的扩容——当负载突增、需要实时增加资源时，这一点尤其重要。

**单副本服务**

单副本服务面向仓库内的测试负载与非 HA 场景，为开发和 ETL 用例提供了更省成本的选择。

**横向扩容（GA）**

手动横向扩容进入 GA，用户可以把负载扩到最多 20 个副本以获得更高的并行度。需求回落时，服务可以再缩回较少的副本数，团队因此能按需把容量调到合适大小。

**Graviton**

我们把整个集群升级到了 ARM 架构，新架构带来了明显的性能提升和整体效率改善。迁移过程与性能对比详见[这篇文章](https://clickhouse.com/blog/graviton-boosts-clickhouse-cloud-performance)。

## 全球扩张：ClickHouse 无处不在

2025 年我们显著扩大了全球覆盖，新增多个区域：

- **AWS**：以色列（特拉维夫）、首尔（亚太）、中东（UAE）
- **GCP**：日本（asia-northeast1）
- **Azure**：UAE North（私有区域）

这些新增区域让 ClickHouse Cloud 离全世界的用户更近，降低延迟，并帮助满足本地的数据驻留合规要求。

**面向 AWS 的 Bring Your Own Cloud（BYOC）正式 GA**

ClickHouse Cloud 现在支持 [**面向 AWS 的 Bring Your Own Cloud（BYOC）**](https://clickhouse.com/cloud/bring-your-own-cloud)，客户可以在自己的 VPC 里直接部署全托管的 ClickHouse 服务。这种模式兼顾两端：既有托管云服务的运维简洁性，又有自有 AWS 环境的安全、合规与隔离。BYOC for AWS 面向在数据驻留、安全与合规上有严格要求的企业，让你完全掌控数据、访问策略和云基础设施，而不必自己承担运维 ClickHouse 的负担。

## 开发者体验：让分析更简单

过去一年我们花了大量精力打磨端到端的开发者与用户体验。从 Terraform provider 的改进到控制台内全新的仪表盘能力，我们持续降低上手门槛，并拓展社区使用 ClickHouse 的方式。

**Terraform Provider 增强**

我们的 [ClickHouse Cloud Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest) 现在支持给服务打标签，便于按团队、项目、环境或其他用途组织服务。

此外，新的 [Clickhouse Database Operations provider](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest) 下载量已突破 **64k**。这个数据库运维 provider 让你以代码方式管理数据库用户、角色和权限，同时兼容云上与自托管部署。该 provider 现在还支持配置额外的数据库用户设置，让你对用户如何交互和消耗数据库资源有更强的控制。

**Query API Endpoints（GA）**

Query Endpoints 进入 GA，只需点几下就能把保存的 SQL 查询变成 RESTful API 端点。端点延迟降低，冷启动有明显改善。结果流式输出和对所有 ClickHouse 兼容输出格式的支持，拓展了使用查询端点的方式。GA 版本也更安全——新增了更强的 RBAC 控制、可配置的 CORS 域名，以及安全执行任意 SQL 的能力。

**SQL console 改进**

SQL console 持续演进，满足控制台内的全部查询需求。你现在可以更细粒度地把查询分享给组织内的同事；Query Insights 让"查询为什么慢"变得清楚得多，优化和调试更容易。除了洞察之外，可从查询创建的图表类型也在不断增加，最新的加入者是热力图。

**仪表盘**

到目前为止，ClickHouse 已能与你常用的 BI 和可视化工具无缝集成。今年，从保存查询可用的图表得到扩展，并引入了原生仪表盘能力。你可以创建、组织仪表盘，并用它们分享可视化结果，类型覆盖了保存查询已经支持的全部图表。

## AI 能力与 Agentic Data Stack

2025 年是我们 AI 叙事的大年。我们新增了一批功能来增强 ClickHouse 体验，并推出了一个面向 agentic analytics 的全新开源、可组合技术栈。

**SQL 自动补全与 Ask AI**

SQL console 现在把 AI 驱动的补全工作流嵌入到查询体验中。它能修复错误或无法执行的查询，也会基于你的 schema 给出优化建议。不知道 SQL 从哪下手？你还可以用自然语言生成 SQL。

把这个思路再推一步，Cloud 控制台里现在有了一种副驾驶式的体验，叫 Ask AI。在这里，你可以只靠聊天就和数据交互——生成 SQL 查询、与我们的知识库和文档对话，直到生成图表并做更深入的分析。

**ClickHouse MCP Server**

增长最快的 ClickHouse 接入方式之一是我们的 [MCP server](https://github.com/ClickHouse/mcp-clickhouse/issues)。事实上，我们内部就用它来支撑 Ask AI 体验。看到社区基于这个集成点构建出各种创新的应用、agentic 与分析工作流，我们非常兴奋。我们的 MCP 完全开源，欢迎提需求和贡献代码。

**Agentic Data Stack**

收购 LibreStack 之后，我们现在推荐用 [agentic data stack](https://clickhouse.com/blog/librechat-open-source-agentic-data-stack) 作为用 ClickHouse 构建 agentic 分析应用与工作流的最佳方式。借助这套技术栈，你可以轻松把 [AgentHouse](https://llm.clickhouse.com/) 的体验嵌进自己的应用，扩大数据的使用范围以及它带来的价值。

## ClickStack

ClickHouse 的高性能引擎支撑起超大规模下的实时可观测性。[OpenAI](https://clickhouse.com/blog/why-openai-uses-clickhouse-for-petabyte-scale-observability)、[Netflix](https://clickhouse.com/blog/netflix-petabyte-scale-logging) 这类创新型公司都选择 ClickHouse 来做前所未有的规模的可观测性。

([YouTube 视频：ClickStack 介绍](https://www.youtube.com/watch?v=3waDYancX_c))

这一年对 ClickHouse 的可观测性业务是个重要里程碑：ClickStack 发布并快速演进。它是面向 OpenTelemetry 的开源可观测性栈，原生构建在 ClickHouse 之上，为规模而生。ClickStack 把 logs、traces、metrics 和 session replay 汇聚到一个高性能平台上，围绕规模、成本效率和深度探索式分析来设计。

自发布以来，ClickStack 在摄取、查询和用户体验上稳步成熟，让可观测性负载可以和分析数据跑在同一个地方。

重点包括：

- 面向 logs、traces、metrics 和 sessions 的统一数据模型，无需数据孤岛即可快速做跨信号关联
- 原生 ClickHouse 存储与查询执行，针对高基数遥测优化，并有原生 JSON 支持、时间窗口查询优先级、物化视图的智能运用等性能增强，让查询在大规模下依然快
- 与 ClickHouse Cloud 紧密集成，团队可以在一个平台上同时分析可观测性数据和业务数据
- HyperDX 界面持续改进，包括服务地图、更好的 trace 探索和更快的仪表盘
- 内置告警与可视化能力，支撑日常运维监控和故障响应

ClickStack 体现了我们对可观测性的整体思路：先把遥测当作分析数据处理，再给团队足够的性能和灵活性去探索它，而不必做取舍。

ClickStack 的 2025 完整故事见这份半年度回顾：[这里](https://clickhouse.com/blog/clickstack-a-year-in-review-2025)。

## 安全与合规：企业级防护

客户的规模、体量与需求持续增长，我们也在持续投入功能、合规与安全，以便在他们所在的位置上满足他们。2025 年我们做了不少投入，帮助企业在 ClickHouse 上取得更大成功。

**新的 Enterprise 层**

我们引入了专门的 Enterprise 层，面向要求最苛刻的负载与组织需求。这一层提供行业特定的安全与合规能力、对硬件配置与升级计划的进阶控制，以及面向关键任务部署的增强灾难恢复能力。Enterprise 客户还可以利用慢速发布通道推迟升级，在推上生产之前充分测试新版本。

**HIPAA 与 PCI 合规**

ClickHouse Cloud 扩展了合规范围，以支持受监管行业中的组织。我们现在在 AWS 和 GCP 的多个区域提供 HIPAA 合规服务，这类服务需要签署 Business Associate Agreement，以确保受保护健康信息得到恰当处理。对处理支付卡数据的 Enterprise 客户，PCI 合规在部分 AWS 区域可用。

**安全增强**

我们通过若干关键增强显著强化了安全能力。Enterprise 客户现在可以通过自助界面配置 SAML SSO；Customer Managed Encryption Keys（CMEK）的支持从 AWS 扩展到 GCP。Transparent Data Encryption（TDE）现在在 AWS 与 GCP 部署上都可用，同时我们引入了 API key IP 过滤器，把访问限制在特定网络位置。

**访问控制改进**

我们的基于角色的访问控制系统经过打磨，权限管理更细。新增角色包括 Member、Service Admin、Service Read Only，用于分派运维职责，此外还有专门的 Billing 角色。在既有权限之上，这一层新的粒度让组织可以按不同角色的实际需要授予恰当的访问级别。Enterprise 客户还能配置 SAML SSO，为新分配的 SAML 用户选择默认角色，并配置自定义会话超时。

## 数据集成：把你的数据接进来

2025 年我们引入了多种摄取、构建和与数据交互的方式。从新的 CDC ClickPipes 到面向实时应用的官方语言客户端，ClickHouse 生态持续演进和扩张。

**ClickPipes 扩展**

ClickPipes 是我们托管的数据摄取服务，2025 年在采用度和新增数据源两方面都有大幅增长。

- **MySQL CDC**：新连接器，从 MySQL 和 MariaDB 持续复制，用于实时分析
- **MongoDB CDC**：新连接器，从 MongoDB 持续复制，用于实时分析
- **Postgres CDC**：性能改进，并支持 failover replication slots 等新的 Postgres 特性
- **Amazon Kinesis**：支持从 Amazon Kinesis Data Streams 实时摄取
- **Azure Blob Storage**：从 ABS 容器做一次性与持续摄取，用于数据湖分析

**ClickPipe 增强**

除了这些新数据源，ClickPipes 本身也有大量值得一说的改进。我们用新的[控制台内监控仪表盘](https://clickhouse.com/blog/clickpipes-flexible-scaling-monitoring)和 Prometheus 指标上报增强了 ClickPipes 的可观测性。通过 Open API 和 Terraform 支持，ClickPipes 在大规模下的管理变得更简单，与既有开发者工作流集成更好，pipe 扩缩这类操作也变成自助式。

为支持安全的企业部署，现在可以用 [AWS PrivateLink](https://clickhouse.com/docs/integrations/clickpipes/aws-privatelink) 连接，支持跨区域以及通过 SSH 隧道建立私有网络连接。安全方面我们还把认证选项扩展到 AWS 服务的 IAM，以及 Kafka ClickPipes 的自定义证书。对 S3 ClickPipes，我们加入了[无序模式](https://clickhouse.com/blog/clickpipes-s3-unordered-mode)，让文件摄取模式更灵活。今年我们计划把其中许多能力扩展到其他云厂商，GCP 与 Azure 的原生认证和私有网络选项也在路线图上。

**连接器生态**

在托管的 ClickPipes 之外，我们也投入了多个用于摄取、分析和开发的连接器与工具。

为了更好地服务 Spark 社区，我们扩展了集成能力。官方 [AWS Glue 连接器](https://clickhouse.com/docs/integrations/glue) 已上架 AWS Marketplace，在 AWS 环境中搭建数据管道更容易。我们还加入了对 Spark 4.0 的支持以及与 Databricks 的完全兼容，便于接入最新的 Spark 生态工具。

我们通过两个新集成扩展了对托管数据管道的支持。[Fivetran 连接器](https://clickhouse.com/docs/integrations/fivetran) 进入 beta，可访问 500 多个数据源并支持 history 模式。对重度使用 GCP 的组织，[Google Dataflow 模板](https://clickhouse.com/docs/integrations/google-dataflow/dataflow) 让把 BigQuery 数据复制到 ClickHouse 变得简单。对 Azure 客户，通过 Azure Data Lake 和 Blob Storage 集成 [Azure Data Factory](https://clickhouse.com/docs/integrations/azure-data-factory/table-function) 也容易多了。

我们的流处理选项也有若干重要更新。我们推出了官方 [Apache Flink 连接器](https://github.com/ClickHouse/flink-connector-clickhouse)，面向大规模实时数据处理工作流。与 Confluent 合作，我们在 Confluent Cloud 上发布了托管版 [ClickHouse Kafka sink](https://docs.confluent.io/cloud/current/connectors/cc-clickhouse-sink-connector/cc-clickhouse-sink.html)，让数据从既有管道推入 ClickHouse 更容易，同时为 [clickhouse-kafka-connect](https://clickhouse.com/docs/integrations/kafka/clickhouse-kafka-connect-sink#monitoring) 增加了衡量性能的额外指标。

我们也持续在数据可视化工具上投入。2025 年早些时候，我们加入了对 [Tableau Desktop](https://clickhouse.com/docs/integrations/tableau) 和 [Tableau Online](https://clickhouse.com/docs/integrations/tableau-online) 的原生支持。

**语言客户端**

在 Cloud 控制台之外，与 ClickHouse 交互最流行的方式是语言客户端。我们扩展了官方[语言客户端](https://clickhouse.com/docs/integrations/language-clients)列表，以更好地服务不断壮大的开发者社区。Rust 开发者现在可以使用 [clickhouse-rs](https://github.com/ClickHouse/clickhouse-rs)，C# 与 .NET 开发者有了 [clickhouse-cs](https://github.com/ClickHouse/clickhouse-cs)，更容易接入微软技术栈。

我们的官方 Python 客户端 [clickhouse-connect](https://github.com/ClickHouse/clickhouse-connect/) 新增了对 Pandas 2.0 和 Polars 的支持，可用于高性能 DataFrame 操作。[clickhouse-odbc](https://github.com/ClickHouse/clickhouse-odbc/) 则升级了网络栈，性能更好、对 ClickHouse 数据类型的支持更完善，PowerBI 这类下游工具的体验也一并改善。

## 监控与可观测性

在 ClickHouse Cloud 的可观测性上，我们采取务实路线：为需要的人提供全面的内置仪表盘和告警，同时让偏好自有工具的人能轻松接入既有监控栈。

先从内置体验的新变化说起。

**服务监控增强**

2025 年 ClickHouse Cloud 引入了多项监控增强，帮助用户理解查询性能和系统健康度。

Advanced Observability Dashboard 于 2024 年 11 月推出，通过 ClickHouse Cloud 控制台内的内置可视化提供全面的系统健康监控。整个 2025 年，我们持续增强支撑它的底层指标，加入了基于直方图的延迟跟踪（25.4）、ZooKeeper 操作统计（25.10）和自动化的 CPU/内存告警（25.10）。10 月，仪表盘的指标展示从平均值改为最大利用率，更好地暴露资源供给不足的问题。

Resource Utilization Dashboard 于 2025 年 5 月推出，提供对 CPU、内存和数据传输消耗的细粒度可见性。

Query insights 是一件让 ClickHouse Cloud 用户可以直接查看和解读查询日志的工具。它于 2024 年 7 月发布，2025 年我们为它增加了脚本级查询跟踪（显示查询来源的确切行号）、查询日志中的 UDF 使用详情跟踪（更好地掌握自定义函数性能），以及 filter/index 操作可见性，用于定位性能瓶颈。

**通知**

我们扩展了云上通知系统，接入 Slack，使支持渠道总数达到三个（Slack、控制台内、邮件），覆盖计费事件、扩缩容操作、服务版本升级和 ClickPipes 监控。

ClickPipes 通知包括带自助恢复步骤的自动失败告警，以及 Postgres CDC 可配置的 replication slot 阈值告警。此外，按副本的 CPU 和内存利用率指标（2025 年 7 月）帮助用户理解负载并规划扩容。

组织管理员可以通过集中的通知中心自定义通知投递，按服务级别控制类别与严重程度。

**Prometheus Endpoint 与 Mixin**

我们把 Prometheus API 端点发布到 GA，支持组织级指标联邦，自动聚合所有服务的数据，并支持过滤式指标采集以优化传输体积。该端点支持直方图和多维指标，用于进阶的延迟跟踪和失败分析，同样带有过滤式采集来优化体积。

我们的[官方 Prometheus/Grafana mixin](https://clickhouse.com/blog/monitor-with-new-prometheus-grafana-mix-in)（2025 年 5 月）提供了工程团队用来监控云端实例的同一套内部仪表盘，可从 grafana.com 或 GitHub 导入，配一个简单的 scrape 配置即可。

## 备份与恢复

我们有多项备份能力达到 GA。

通过 Configurable Backups，客户可以按频率、保留期和调度配置备份策略。新的 External Backups 更进一步，允许把备份直接导出到组织自己的云存储——支持 AWS S3、Google Cloud Storage 和 Azure Blob Storage。这意味着你可以把自家的合规与安全要求带到备份操作里。

备份过程现在快了最多 **6 倍**。这些交付成果是工程与产品团队数月协作的产物，目标是把备份体验做得既灵活又高性能。

## 数据库更新与新特性

ClickHouse 每月发布一个新的开源版本。这种稳定节奏让我们能增量地交付数据库改进。新特性通常先躲在 setting flag 后面给早期采用者试用，在生产中验证稳定后再转为默认。在传统发布周期里可能要花几年的事情，在这里几个月就完成了。

> 每次发布的发布说明都可以从下面的链接看到：
> [25.1](https://clickhouse.com/blog/clickhouse-release-25-01)、[25.2](https://clickhouse.com/blog/clickhouse-release-25-02)、[25.3 LTS](https://clickhouse.com/blog/clickhouse-release-25-03)、[25.4](https://clickhouse.com/blog/clickhouse-release-25-04)、[25.5](https://clickhouse.com/blog/clickhouse-release-25-05)、[25.6](https://clickhouse.com/blog/clickhouse-release-25-06)、[25.7](https://clickhouse.com/blog/clickhouse-release-25-07)、[25.8 LTS](https://clickhouse.com/blog/clickhouse-release-25-08)、[25.9](https://clickhouse.com/blog/clickhouse-release-25-09)、[25.10](https://clickhouse.com/blog/clickhouse-release-25-10)、[25.11](https://clickhouse.com/blog/clickhouse-release-25-11)、[25.12](https://clickhouse.com/blog/clickhouse-release-25-12)

每个版本都包含数据库各处的改进。我们没有逐条罗列所有变更，而是挑出 2025 年 ClickHouse 取得显著进展的三个关键方向：扩展搜索能力以应对现代 AI 与文本负载、交付突破性的性能优化、加深与数据湖生态的集成。

**现代搜索能力**

[向量相似度搜索](https://clickhouse.com/docs/engines/table-engines/mergetree-family/annindexes)在 25.8 达到 GA，带来可用于生产的能力，包括二值量化——它显著降低内存消耗、加快索引构建，同时通过减少存储读取和 CPU 使用降低查询延迟。25.10 中，ClickHouse 引入了用于向量嵌入的 `QBit` 数据类型，支持在运行时调整搜索精度。

ClickHouse 的[全文搜索](https://clickhouse.com/blog/clickhouse-full-text-search)在 25.x 各版本中经历了显著演进，最终在 25.10 完成了倒排索引的彻底重设计，使其能处理放不进内存的数据集。该版本还带来了对以低频 token 为主的文档更快的索引构建，文本索引现在除 `String` 列之外还支持 `Array` 和 `Map` 值。

**Apache Iceberg 与数据湖**

Apache Iceberg 支持在 25.x 各版本中从只读演进为完全双向的集成。ClickHouse 25.8 引入了写操作，可以向既有 Iceberg 表执行 `INSERT`，并加入了 positional delete 与 equality delete 处理以获得正确的删除语义。该集成还加入了复杂类型的 schema 演进以及 `ALTER DELETE` mutation。25.10 中，`ALTER UPDATE` 支持和分布式写操作补齐了读写对等。

Delta Lake 现在支持对既有 Delta Lake 表执行 `INSERT`。此外，新的 `system.delta_lake_metadata_log` 系统表提供对 Delta Lake 元数据文件的可见性，便于排查集成问题。

[Microsoft OneLake](https://clickhouse.com/blog/clickhouse-integrates-with-microsoft-onelake) 集成带来对 Microsoft Fabric 的 OneLake 中 Iceberg 表的原生查询支持，无需搬数据即可跨企业数据源做统一分析。ClickHouse 25.10 还引入了对 Apache Paimon 的支持，把这个新兴的开放表格式纳入兼容范围。

**查询性能与优化**

[惰性物化](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)（25.4）把列数据的读取推迟到真正需要时，大幅降低 I/O 和内存占用。ClickHouse 不再预先急切加载所有列，而是记录应该读哪些数据，只在查询需要时才物化。

[轻量 UPDATE 操作](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)改变了 ClickHouse 处理更新的方式：它使用"patch part"机制，只写入被修改的值，并把定位元数据写进小的 patch part，而不是像传统 mutation 那样重写整个列。

## 展望

2025 年是 ClickHouse 大幅增长和创新的一年，包括 SharedCatalog 这样的基础性基础设施改进、Warehouses 这样的新能力，以及全面的安全特性。这些进展最终落成了一个能为最苛刻实时分析负载扩展的数据库与平台。

进入 2026 年，我们会保持这一势头：扩大全球覆盖、加深生态、推进实时分析的边界。这条轨迹得到了近期 [Series D 融资](https://clickhouse.com/blog/clickhouse-raises-400-million-series-d-acquires-langfuse-launches-postgres)、面向 LLM 可观测性的战略投入（近期收购 Langfuse）以及面向实时应用的 [基于 NVMe 的 Postgres 服务](https://clickhouse.com/cloud/postgres)的支撑。

---

## 想看看我们的进展？

想在你的数据上试试 ClickHouse 怎么跑？几分钟就能用上 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1444-want-to-see-our-progress-sign-up&utm_blogctaid=1444)

---

## 总结

- **元数据底座决定弹性上限。** SharedCatalog 把元数据集中协调后，节点才真正无状态，服务创建/唤醒不再等磁盘，DDL 也能扛高并发——这是 2025 年其他所有弹性能力的前置条件。
- **算力分层成为默认姿势。** Warehouses（1 月 GA）+ 单副本服务 + Make-Before-Break 纵向扩容 + 最多 20 副本的横向扩容，组合起来的意思是可读写分离、按负载类型给不同副本数。
- **可观测性走"遥测即分析数据"路线。** ClickStack 用统一模型装 logs/traces/metrics/session replay，靠原生 JSON、时间窗口查询优先级和物化视图顶住高基数；它与 ClickHouse Cloud 同源，所以能把可观测性和业务数据放在一起查。
- **企业合规是硬门槛。** Enterprise 层、HIPAA/PCI、CMEK（已到 GCP）、TDE、SAML SSO、IP 过滤，这一套主要给受监管行业用；注意 PCI 只在部分 AWS 区域可用，HIPAA 需要签 BAA。
- **版本要对着时间线看。** 向量索引 GA 在 25.8、QBit 与倒排索引重写在 25.10、惰性物化在 25.4、Iceberg 写入在 25.8 而 `ALTER UPDATE` 在 25.10。要用某个能力，先确认自己的版本落在哪一格。
- 一句话：2025 年 ClickHouse 的重点不是多加几个函数，而是把"云上弹性 + 可观测性 + 数据接入 + 合规"四件事补成可以整体交付的产品面。
