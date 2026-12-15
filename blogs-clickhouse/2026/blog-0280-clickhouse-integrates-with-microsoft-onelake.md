# ClickHouse 集成 Microsoft OneLake 的 Table APIs

> 原文标题：ClickHouse integrates with Microsoft OneLake Table APIs
> 原文链接：https://clickhouse.com/blog/clickhouse-integrates-with-microsoft-onelake
> 发布日期：2026-07-28

---

## 核心要点

- ClickHouse 通过 OneLake 的 [Tables APIs](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/iceberg-table-apis-overview) 与 Apache Iceberg 集成，可以直接查询 OneLake 中的 Iceberg 表，无需搬运数据。
- 该集成以 beta 形态随 **ClickHouse 25.11**（11 月版本）首发，随后不久在 ClickHouse Cloud 上线；使用时需先执行 `SET allow_database_iceberg=1`。
- 使用门槛极低：只需要一个 ClickHouse 实例（连 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 都够）和一个 Microsoft Fabric 账号。
- OneLake 的**格式虚拟化**会在 Delta Lake 与 Iceberg 之间自动双向转换并保持同步，因此写入端用哪种格式都不影响 ClickHouse 读取。
- 鉴权走 **Microsoft Entra ID**（原 Azure AD）：用同一个 access token 同时完成对 OneLake Table APIs 的身份认证与对底层数据的读取，权限在 Entra 的 Service Principal 或 Fabric workspace 级权限中管理。
- 25.11 只是第一步，后续路线图包含 GA、**写入支持**，以及 ClickHouse Cloud 中用于创建连接的新 UI。

## 导读

这篇文章回答的是「数据已经放在 Microsoft Fabric / OneLake 里了，ClickHouse 怎么直接查」这个问题。做法是用 OneLake 提供的 Iceberg REST 目录接口做发现、用 Entra ID 做鉴权、由 ClickHouse 自己直读底层的 Parquet 数据，三方各管一段，不需要把数据搬进 ClickHouse。文中给出了完整的 `CREATE DATABASE ... ENGINE = DataLakeCatalog` 建连语句和查询示例，也说明了当前 beta 的边界——能读不能写、必须手动打开开关。如果你正在评估「湖上分析」与「把数据灌进 OLAP」之间怎么取舍，这篇能让你快速判断这项集成是否已经够用。

---

我们很高兴宣布 ClickHouse 与 Microsoft OneLake —— Microsoft Fabric 的统一数据湖 —— 之间的一项新集成，它由 OneLake 的 [Tables APIs](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/iceberg-table-apis-overview) 与 [Apache Iceberg](https://iceberg.apache.org/) 提供支撑。

该集成将以 beta 功能随 **ClickHouse 25.11**（11 月版本）首发，随后不久在 ClickHouse Cloud 中提供。

借助这项新集成，ClickHouse 现在支持直接查询 OneLake 中的 Iceberg 表，消除摩擦，为跨多个数据源提供统一、快速的分析能力。

## 构建统一的分析与 AI 平台

组织——尤其是数据团队——面临的一个常见挑战是：无论数据存放在哪里，都能把它用于分析、GenAI 和 AI Agent。发现、治理与访问控制是这类项目成功交付的关键。要确保这些能力在各种数据湖、数据仓库和业务系统中对所有数据资产都有效，非常困难。

Microsoft OneLake 让组织能把数据统一到一个公共存储中，在一处完成编目与保护。他们可以用 [OneLake Shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts) 把 [Amazon S3](https://learn.microsoft.com/en-us/fabric/onelake/create-s3-shortcut) 或 [Google Cloud Storage](https://learn.microsoft.com/en-us/fabric/onelake/create-gcs-shortcut) 这类外部存储连接到 OneLake，只在查询时才搬动数据。他们也可以用原生的[零拷贝镜像](https://learn.microsoft.com/en-us/fabric/mirroring/overview)从流行数据库持续复制数据，或通过 [Open Mirroring](https://learn.microsoft.com/en-us/fabric/mirroring/open-mirroring) 自建复制链路。所有数据都在 [OneLake catalog](https://learn.microsoft.com/en-us/fabric/governance/onelake-catalog-overview) 中编目，并由 [OneLake Security](https://learn.microsoft.com/en-us/fabric/onelake/security/get-started-security) 保护，从而可以被 Microsoft Fabric、[Azure AI Foundry](https://azure.microsoft.com/en-us/products/ai-foundry) 以及包括 ClickHouse 在内的众多热门第三方引擎安全访问。

OneLake 兼容 Iceberg 的 [Tables APIs](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/iceberg-table-apis-overview) 让 ClickHouse 能以极少的配置发现并查询 OneLake 中的数据。易用性与生态互操作性共同支撑起一个统一的分析平台，兼得灵活与控制，让用户能够用全部数据——企业数据、业务数据、日志与第三方数据——快速构建并交付分析与 AI 项目。

## 这项集成如何工作？

要使用这项新集成，你只需要两个组件：

- 一个 ClickHouse 实例（连 [ClickHouse local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 都够）
- 一个 [Microsoft Fabric 账号](https://www.microsoft.com/en-us/microsoft-fabric/getting-started)

表可以用 Fabric 托管引擎（如 [Spark](https://learn.microsoft.com/en-us/fabric/data-engineering/runtime) 或 [Data Warehouse](https://learn.microsoft.com/en-us/fabric/data-warehouse/)）或你惯用的工具写入 OneLake。你可以用 Delta Lake 或 Apache Iceberg 格式写表。OneLake 的格式虚拟化会在两种格式之间自动转换并始终让二者保持同步，因此你可以在不转换、不迁移数据的前提下带入任意引擎。

OneLake 还通过 OneLake Table APIs 暴露一个 Iceberg REST 目录，ClickHouse 把它当作接口，用来发现并直接查询底层的 Iceberg 表。

![ClickHouse 通过 OneLake Table APIs 访问 Iceberg 表](https://clickhouse.com/uploads/onelake_image1_01d3a18aa2.png)

安全方面，ClickHouse 使用 Microsoft Entra ID（原 Azure Active Directory）与 OneLake Table APIs 做用户身份认证，确保对存储在 OneLake 中的数据实现安全、可控的访问。此外，从 Entra 获取的同一个 access token 也用于让用户读取 OneLake 中的数据。访问权限在 Entra 中以 [Service Principal](https://learn.microsoft.com/en-us/entra/identity-platform/app-objects-and-service-principals?tabs=browser) 形式管理，或通过 Fabric 的 [workspace 级权限](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-sharing)管理。

{{< figure src="/images/posts/clickhouse/blog-0280-clickhouse-integrates-with-microsoft-onelake/01-flow.svg" caption="ClickHouse 读取 OneLake 的三段链路：ClickHouse 经 Iceberg REST 目录发现表与 schema，用 Entra ID 令牌完成鉴权，然后直接读取 OneLake 中的 Iceberg 数据而不做搬运。" >}}

## 开始使用 ClickHouse 与 OneLake

上手 ClickHouse 与 OneLake 很简单。你可以在 [Azure](https://clickhouse.com/partners/azure) 上部署 ClickHouse，或直接从 [Azure Marketplace](https://marketplace.microsoft.com/en-us/product/saas/clickhouse.clickhouse_cloud?tab=overview) 部署，确保使用 25.11 版本。服务部署完成后，你就能启用 OneLake 集成并执行下面的查询来直接访问 Iceberg 表。更多内容见 [ClickHouse 的 OneLake 文档](https://clickhouse.com/docs/use-cases/data-lake/onelake-catalog)。

## 从 ClickHouse 查询 OneLake

用 ClickHouse 查询 OneLake 非常简单。[这里](http://learn.microsoft.com/en-us/fabric/onelake/table-apis/table-apis-overview#prerequisites)有一份分步指南，说明如何获取连接 ClickHouse 到你的 OneLake Iceberg 目录所需的全部信息。

由于该集成仍是 beta，你还需要执行：

```sql
SET allow_database_iceberg=1
```

### 创建到 OneLake 的连接

前置条件满足后，你可以在 ClickHouse 中执行下面的命令来创建到 OneLake Iceberg 目录的连接：

```sql
CREATE DATABASE onelake_catalog
ENGINE = DataLakeCatalog('https://onelake.table.fabric.microsoft.com/iceberg')
SETTINGS
  catalog_type = 'onelake',
  warehouse = 'warehouse_uuid/data_item_uuid',
  onelake_tenant_id = '<tenant_id>',
  oauth_server_uri = 'https://login.microsoftonline.com/<tenant_uuid>/oauth2/v2.0/token',
  auth_scope = 'https://storage.azure.com/.default',
  onelake_client_id = '<client_id>',
  onelake_client_secret = '<client_secret>';
```

### 查询 OneLake 中的表

建好连接之后，可以列出目录中所有可用的表：

```sql
SHOW TABLES FROM onelake_catalog;
```

![SHOW TABLES 的输出](https://clickhouse.com/uploads/onelake_image2_6dbbc12201.png)

然后就可以直接从 ClickHouse 中查询任意表：

```sql
SELECT count(*)
FROM onelake_catalog.`year_2017.green_tripdata_2017`
WHERE VendorID = 2;
```

![直接查询 OneLake 中的表](https://clickhouse.com/uploads/onelake_image3_9e0ea8ce49.png)

## 下一步

25.11 版只是与 OneLake 生态深度集成的第一步。

我们已经在开发若干将在后续版本中推出的增强，包括：

* **正式可用（GA）**：通过提升整体易用性、性能并吸收用户反馈，把该功能从 beta 升级到 GA。

* **写入支持**：增加把数据写回 OneLake 中 Iceberg 表的能力。

* **增强的云上集成**：在 ClickHouse Cloud 中引入新的用户界面，方便创建到 OneLake 目录的连接并直接在 UI 中查询数据。

![ClickHouse Cloud 中 OneLake 集成的界面](https://clickhouse.com/uploads/onelake_image4_d309e8af1e.png)

借助 ClickHouse 与 Microsoft OneLake，客户可以利用通过 OneLake 原生集成、Shortcuts 与 Mirroring 汇聚起来的庞大数据资产，快速、轻松地查询、执行复杂分析，并顺畅推进 GenAI 与 AI Agent 相关计划。今天就可以在 [ClickHouse.com](https://clickhouse.com) 开始使用。

> 💡 **译注**：为什么这项集成在实现上「只需要一个 REST 目录」？因为 Iceberg 故意把「谁拥有表」与「数据放在哪」解耦了：目录（catalog）只回答「有哪些表、当前快照的元数据文件在哪」，真正的数据文件仍然是对象存储里的 Parquet。所以 ClickHouse 只要实现一个 Iceberg REST 客户端，加上能读 Parquet 与能拿 Entra 令牌，就能查到 OneLake 里的数据——不需要为 OneLake 单独写一套连接器，也不需要 Fabric 提供额外的计算层。这也是文中强调「格式虚拟化」的原因：写入端用 Delta 还是 Iceberg 不影响读取方，转换在存储侧完成。

---

## 总结

- **这是一次「读路径」的集成，并非常驻连接器。** 25.11 提供的是 `DataLakeCatalog` 引擎加 `catalog_type = 'onelake'`，本质是 Iceberg REST 客户端 + Entra 鉴权 + 直读 Parquet，没有把数据同步到 ClickHouse。
- **前提是先打开 beta 开关。** 忘记 `SET allow_database_iceberg=1` 会直接建库失败，这是 beta 阶段的显式门槛。
- **鉴权只有一处要配。** 同一个 Entra access token 既用于目录 API 也用于读数据，权限要么授给 Service Principal，要么走 Fabric workspace 级权限；`auth_scope` 固定为 `https://storage.azure.com/.default`。
- **`warehouse` 参数是易错点。** 它要求 `warehouse_uuid/data_item_uuid` 这种两段式写法，而不是可读名称，排查连接问题时先看这里。
- **当前边界很清楚：只读、beta、需要 Fabric 账号。** 写回 Iceberg、GA、Cloud UI 都在路线图上；需要写场景时应继续用 `INSERT INTO ... SELECT` 落到 ClickHouse 本地表，或等写入支持落地。
