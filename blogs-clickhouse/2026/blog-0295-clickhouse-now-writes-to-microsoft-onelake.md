# ClickHouse 现在可以把 Apache Iceberg 表写入 Microsoft OneLake

> 原文标题：ClickHouse now writes Apache Iceberg tables to Microsoft OneLake
> 原文链接：https://clickhouse.com/blog/clickhouse-now-writes-to-microsoft-onelake
> 发布日期：2026-09-29
> 原文作者：Melvyn Peignon and Karolina Ruiz Rogelj

---

## 核心要点

- ClickHouse 现在可以把 Iceberg 表**直接写入** Microsoft OneLake，写出的结果通过 [Iceberg REST Table APIs](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/iceberg-table-apis-overview) 注册进 OneLake catalog，并受 [OneLake Security](https://learn.microsoft.com/en-us/fabric/onelake/security/data-access-control-model) 管控。
- 关键变化在于「可被发现」：2026 年 6 月底支持的「写 Iceberg 到 S3 / Azure ADLSgen2」如果不额外注册 catalog，组织内其他工具既发现不了也查不了；写入 OneLake 则自动出现在 catalog 里。
- 连接复用同一个 `DataLakeCatalog` 引擎和同一份连接配置——**已经为读连接过 OneLake 的用户，写入无需任何额外设置**。
- 写入语法就是普通的 `INSERT INTO`，可以直接从本地 `MergeTree` 表把加速后的结果推回 OneLake；由于 OneLake 会自动在 Delta Lake 与 Iceberg 之间做转换，整个 Microsoft Fabric 技术栈里的工具都能读。
- OneLake 是第一个支持 ClickHouse 写入的 catalog，更多 catalog 在路上；微软在 Build 2026 宣布 OneLake Security 正式可用，并提供行／列级安全与面向第三方引擎的开放 API。

## 导读

这篇文章回答一个很具体的工程问题：ClickHouse 已经能往对象存储写 Iceberg 表了，为什么还要专门支持写进 OneLake？答案是治理与可发现性——写进对象存储的表如果没注册进 catalog，就只有写它的人知道它存在。文章给出两条典型用例（AI agent 把分析结论写回、应用直接以 ClickHouse 作为落库路径）、一段可直接复制的 SQL 建连示例，以及「为什么选 OneLake」背后关于 Shortcuts、Mirroring 和 Delta/Iceberg 自动互转的互操作性论证。读完你能判断自己的链路是该继续用裸对象存储，还是该接入 OneLake catalog。

---

在我们宣布 [ClickHouse 已具备数据湖能力（data lake ready）](https://clickhouse.com/blog/clickhouse-is-data-lake-ready)之后，我们持续扩展对开放数据湖生态与 catalog 集成的支持。2026 年 6 月底，ClickHouse 已经支持把 Iceberg 表写入对象存储——你直接给出 S3 或 Microsoft Azure ADLSgen2 的路径即可。这是可行的，但有一个限制：除非这些表同时被注册到某个 catalog 中，否则你组织内的其他工具既无法发现它们，也无法查询它们。

在 [OpenHouse 2026](https://clickhouse.com/openhouse/san-francisco) 上，我们宣布 ClickHouse 现在可以把 Iceberg 表**直接写入** Microsoft OneLake。你的结果会通过 [Iceberg REST 表 API](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/iceberg-table-apis-overview) 注册进 OneLake catalog，由 [OneLake Security](https://learn.microsoft.com/en-us/fabric/onelake/security/data-access-control-model) 提供安全保障，并且可被兼容的工具与引擎查询。

你可以从 OneLake 读数据、在 ClickHouse 里对它做加速、再把结果推回 OneLake 供组织内其他成员消费——全程走同一个 catalog 连接。

## 用例：把结果写回 OneLake 的 AI agent

随着 AI agent 越来越多地嵌入分析工作流，它们对数据库有两项要求：快速读取以便实时回答问题，以及一种能把结果发布到组织其他部分可以使用的途径。

假设你有一个 AI agent，它监控 ClickHouse 中的订单数据、检测异常（退货的异常尖峰、按地区划分的配送延迟、按产品线划分的收入下滑），并产出一张包含异常分数与建议动作的每日汇总表。在支持 catalog 写入之前，这些结果只能留在 ClickHouse 里。

有了 OneLake 写入支持，agent 在 ClickHouse 里跑查询，然后把结果直接写进 OneLake 中的一张 Iceberg 表。这张表会自动出现在每一个连接到 OneLake catalog 的工具里。你的运维团队在 Microsoft Power BI 里就能看到它，数据科学团队在 Fabric Spark 里能直接拿来用，而 agent 的输出与其他数据一样受同一套 [OneLake Security 访问控制](https://learn.microsoft.com/en-us/fabric/onelake/security/data-access-control-model)保护。agent 产出洞察，ClickHouse 提供分析查询速度，OneLake 负责分发。

这正是 Melvyn Peignon 在 OpenHouse 上现场演示的内容：ClickHouse 查询 OneLake 中的 Iceberg 表，为一个分析型 AI 助手提供支撑。写入支持闭合了这个回路，让助手能把结果发布回它读取数据的同一个 catalog。

## 用例：应用经由 ClickHouse 直接写入 OneLake

除了写入聚合后的查询结果，你还可以把 ClickHouse 当作应用的写入路径，让数据直接落到 OneLake。应用不再需要经过一个独立的摄取层，而是写入 ClickHouse，结果作为受管的 Iceberg 表流入 OneLake——从数据落地那一刻起就是被治理、可发现的。

## 工作原理

如果你已经为读取把 ClickHouse 连接到 OneLake，写入会复用同一个连接。无需额外设置。

该连接使用 `DataLakeCatalog` 引擎，它把 ClickHouse 连接到 OneLake 兼容 Iceberg 的表 API。你通过服务主体（service principal）使用 Microsoft Entra ID（原 Azure Active Directory）完成认证，ClickHouse 会用这个身份既在 catalog 中发现表，也在 OneLake 存储中读写数据。

建立连接大致是这样的：

```sql
SET allow_database_iceberg = 1;

CREATE DATABASE onelake_catalog
ENGINE = DataLakeCatalog('https://onelake.table.fabric.microsoft.com/iceberg')
SETTINGS
    catalog_type = 'onelake',
    warehouse = '<workspace_id>/<lakehouse_id>',
    onelake_tenant_id = '<tenant_id>',
    oauth_server_uri = '<https://login.microsoftonline.com/><tenant_uuid>/oauth2/v2.0/token',
    auth_scope = '<https://storage.azure.com/.default>',
    onelake_client_id = '<client_id>',
    onelake_client_secret = '<client_secret>';
```

`warehouse` 参数由你的 Fabric workspace ID 和 lakehouse ID 组合而成，这两个 ID 可以在 Microsoft Fabric 门户中找到。`onelake_client_id` 和 `onelake_client_secret` 来自在 Entra ID 中注册的服务主体。获取这些凭据的逐步指南见[微软文档](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/table-apis-overview#prerequisites)。

连接建好之后，整个 OneLake catalog 会呈现为一个 ClickHouse 数据库。你可以像操作 ClickHouse 里任何其他数据库一样列出表、查看 schema、查询数据：

```sql
SHOW TABLES FROM onelake_catalog;

SELECT count(*)
FROM onelake_catalog.`<namespace>.<table_name>`
WHERE region = 'EMEA';
```

注意 namespace 和表名外面的反引号语法。ClickHouse 原生不支持多级 namespace，所以完整的 `namespace.table` 路径要被反引号包起来。

接下来是新的部分。把结果写回去用的是和普通 ClickHouse 表完全一样的 `INSERT INTO` 语法：

```sql
INSERT INTO onelake_catalog.`<namespace>.<output_table>`
SELECT
    region,
    count() AS order_count,
    sum(revenue) AS total_revenue
FROM onelake_catalog.`<namespace>.<source_table>`
GROUP BY region;
```

产出的表由 OneLake catalog 管理，并受 [OneLake Security 访问控制](https://learn.microsoft.com/en-us/fabric/onelake/security/data-access-control-model)保护。任何连接到同一 catalog 且兼容 Iceberg 的引擎都能读它。你也可以从本地 `MergeTree` 表写入 OneLake，这是「先在本地加速、再把结果发布出去」时的典型做法。

完整的配置说明见 [OneLake catalog 文档](https://clickhouse.com/docs/use-cases/data-lake/onelake-catalog)。

> 💡 **译注**：这篇文章真正的技术分野不在「能不能写 Iceberg」，而在**谁掌握元数据**。裸写对象存储时，`metadata.json` / manifest 文件躺在你的 bucket 里，只有拿到确切路径的人才能查——这在单团队里没什么问题，但一旦跨团队共享就退化成「发 Slack 传路径」。把表注册进 catalog 之后，发现、权限、血缘都交给 catalog 处理，ClickHouse 只负责算和写。代价是你的写入路径从此依赖 catalog 的可用性和认证体系（这里是 Entra ID 服务主体），这也是为什么微软要专门把 OneLake Security 的行级／列级控制开放给第三方引擎。

## 为什么选 OneLake

OneLake 是 Microsoft Fabric 的统一层。每个租户恰好拥有一个 OneLake 实例，自动供应，其中的所有数据共享同一套治理模型，涵盖血缘追踪、数据保护、认证与 catalog 集成。workspace 级的权限意味着不同团队可以各自拥有自己的数据，同时仍然贡献到同一个湖里。写入 OneLake 意味着你的结果从落地那一刻起就是这套治理模型的一部分。

真正有意思的是互操作性这部分。[Shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts) 是指向 S3、Google Cloud Storage、Azure ADLS 或其他 OneLake 位置数据的符号链接，不需要移动或复制数据。[Mirroring](https://learn.microsoft.com/en-us/fabric/mirroring/overview) 则用零 ETL 技术把数据库（SQL Server、Snowflake、Oracle 等）持续复制到 OneLake 中成为 Delta Lake 表，并自动转换为 Apache Iceberg。两者结合，OneLake 可以在一个地方呈现横跨多云与本地系统的数据，不需要 ETL 管道，也不需要手工搬数据。

OneLake 还会自动保持 Delta Lake 与 Iceberg 的同步：用一种格式写入的表，可以用另一种格式读取。所以当 ClickHouse 把一张 Iceberg 表写入 OneLake 时，Microsoft Fabric 技术栈里的每个工具都能访问这份数据，包括那些只认 Delta Lake 的工具。

在 OpenHouse 的这场分享中，Kevin Liu（微软工程师、Apache Iceberg PMC 成员）演示了 DuckDB、Spark、PyIceberg、Databricks、Snowflake 和 Salesforce 同时读取同一张 OneLake 表。

安全方面，微软在 Build 2026 上宣布 OneLake Security 正式可用（GA），在全平台范围内强制执行表级、行级和列级安全。他们还宣布安全 API 正在向第三方引擎开放。这正是我们为更深入的 ClickHouse 集成而积极评估的方向。

## 下一步

OneLake 是第一个支持 ClickHouse 写入的 catalog，未来数月还计划支持更多 catalog。我们同时在与 OneLake 的[细粒度安全 API](https://learn.microsoft.com/en-us/fabric/onelake/security/onelake-security-integrations-external-engines) 做更深入的集成，这些 API 现在已经向第三方引擎开放。

关于 ClickHouse 在格式、catalog 和云存储方面支持哪些能力的完整清单，见[数据湖支持矩阵](https://clickhouse.com/docs/use-cases/data-lake/support-matrix)。

## 开始使用

如果你已经为读取连接过 OneLake，[OneLake catalog 指南](https://clickhouse.com/docs/use-cases/data-lake/onelake-catalog)涵盖了写入所需的全部内容。如果从零开始，请先看[数据湖入门指南](https://clickhouse.com/docs/use-cases/data-lake/getting-started)，然后[试用 ClickHouse Cloud](https://clickhouse.com/cloud)。

## 总结

- 这次发布补的是「最后一公里」：ClickHouse 早在 2026 年 6 月底就能把 Iceberg 写到 S3 / ADLSgen2，但只有注册进 catalog，表才对组织内其他工具可见。
- 写入复用读取时的 `DataLakeCatalog` 连接与服务主体凭据，`SHOW TABLES`、`SELECT`、`INSERT INTO` 的心智模型不变，学习成本几乎为零；唯一要记的是 `namespace.table` 需要用反引号整体包住。
- 两条典型路径：AI agent / 分析任务把聚合结果写回共享层，以及应用直接把 ClickHouse 当落库路径——后者省掉一个独立摄取层。
- 选择 OneLake 而不是裸对象存储的理由是治理与互操作：单一租户实例、workspace 级权限、Delta ↔ Iceberg 自动互转，以及 Shortcuts / Mirroring 带来的跨云可见性。
- 限制与边界同样明确：目前只有 OneLake 支持写入（其他 catalog 在未来数月内跟进），且认证绑定 Entra ID 服务主体，非 Azure 环境需要额外代理一层。
