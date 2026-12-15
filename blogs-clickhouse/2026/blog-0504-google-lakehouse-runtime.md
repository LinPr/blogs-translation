# ClickHouse 集成 Lakehouse Runtime Catalog

> 原文标题：ClickHouse integrates with Lakehouse Runtime Catalog
> 原文链接：https://clickhouse.com/blog/google-lakehouse-runtime
> 发布日期：2026-04-22
> 原文作者：Melvyn Peignon

---

## 核心要点

- ClickHouse 新增与 Google [Lakehouse Runtime Catalog](https://docs.cloud.google.com/biglake/docs/blms-rest-catalog) 的集成，通过 [Apache Iceberg REST Catalog](https://iceberg.apache.org/) 直接查询 [Google Cloud Lakehouse 的 Iceberg 表](https://docs.cloud.google.com/biglake/docs/biglake-iceberg-tables-in-bigquery)。
- 该功能以 **beta** 形式首发于 **ClickHouse 26.2**，随后很快在 ClickHouse Cloud 上线。
- 接入方式是用 `DataLakeCatalog` 引擎建库，`catalog_type = 'biglake'`，指向 `https://biglake.googleapis.com/iceberg/v1/restcatalog`；表名要用反引号包住，因为 ClickHouse 不支持超过一层的 namespace。
- 认证走 Google 的 **Application Default Credentials（ADC）**，两种姿势：指向本地 JSON 凭据文件，或把 `client_id`/`client_secret`/`refresh_token`/`quota_project_id` 直接写进建库语句。
- 没有数据搬迁、没有专有连接器、不需要元数据同步；需要低延迟重复查询时，可用一条 `INSERT INTO ... SELECT` 把 Iceberg 表的数据灌进本地 `MergeTree` 表。
- 后续路线图包括写入支持（从 ClickHouse 写回 Lakehouse 的 Iceberg 表），以及 ClickHouse Cloud 里用于一键建立连接的图形界面。

## 导读

这篇文章回答一个数据团队天天遇到的问题：数据散落在数据湖、仓库和业务库里，怎么在不搬数据的前提下让分析引擎都能查。Google 的做法是用 Lakehouse Runtime Catalog 做 Iceberg 表的统一目录，ClickHouse 的做法是接上它暴露的 Iceberg REST Catalog 端点——于是 Spark 或 BigQuery 写进去的表，分析师可以立刻用 ClickHouse 跑复杂分析。读完之后你拿到的是一套能直接抄的建库语句、两种 ADC 认证写法和一个明确的能力边界：现在只能读，写入还在路上。

我们很高兴宣布 ClickHouse 与 Google [Lakehouse Runtime Catalog](https://docs.cloud.google.com/biglake/docs/blms-rest-catalog) 之间的新集成：它让 ClickHouse 可以通过 [Apache Iceberg REST Catalog](https://iceberg.apache.org/) 直接查询 [Google Cloud Lakehouse 的 Iceberg 表](https://docs.cloud.google.com/biglake/docs/biglake-iceberg-tables-in-bigquery)。

该集成以 beta 功能形式首发于 ClickHouse 26.2，随后很快会在 ClickHouse Cloud 中提供。

## 为什么用 Iceberg REST Catalog？ {#why_iceberg_rest_catalog}

数据团队的一个常见难题是：无论数据放在哪里，都要让所有数据可访问。发现、治理和访问控制必须能跨数据湖、仓库和业务库统一工作。

Lakehouse Runtime Catalog 的解法是为 Google Cloud 中的 Apache Iceberg 表提供集中式目录。这让它可与任何兼容 Iceberg 的引擎互操作：BigQuery、Apache Spark、Trino，现在还有 ClickHouse。

通过连接 REST Catalog，ClickHouse 可以发现并查询存放在 Cloud Storage 里的 Google Cloud Lakehouse Iceberg 表——不搬数据、不需要专有连接器、不需要同步元数据。数据工程师用 Spark 或 BigQuery 写入 Google Cloud Lakehouse Iceberg 表，分析师就能立刻用 ClickHouse 查询同一份数据，做快速的复杂分析。借助这个集成，你还可以用**一条查询**把数据加载进 ClickHouse 的原生格式！

## 这个集成怎么工作？ {#how_does_the_integration_work}

要使用这个集成，你需要两样东西：

* 一个 ClickHouse 实例（ClickHouse 和 [ClickHouse local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 都支持）
* 一个已启用 Lakehouse Runtime Catalog 的 [Google Cloud 项目](https://cloud.google.com/)

Lakehouse Runtime Catalog 跟踪 Iceberg 表的元数据，并通过 Iceberg REST Catalog API 在 `https://biglake.googleapis.com/iceberg/v1/restcatalog` 暴露出来。ClickHouse 连接这个端点，直接发现并查询底层的表。

认证方面，ClickHouse 集成了 Google 的 [Application Default Credentials（ADC）](https://docs.cloud.google.com/docs/authentication/provide-credentials-adc) 机制。

{{< figure src="/images/posts/clickhouse/blog-0504-google-lakehouse-runtime/01-flow.svg" caption="两条路径分开走：元数据由 Lakehouse Runtime Catalog 通过 Iceberg REST API 提供，真正的 Parquet 数据文件仍留在 Cloud Storage 里由 ClickHouse 按文件清单直读——所以「不搬数据」才成立。" >}}

## 开始使用 {#getting_started}

把 ClickHouse 部署在 [Google Cloud](https://clickhouse.com/partners/gcp) 上，或者使用 [ClickHouse local](https://clickhouse.com/docs/operations/utilities/clickhouse-local)，确保版本为 26.2 或更高。实例就绪后，按下面的步骤连接 Lakehouse Runtime Catalog。更多内容见 [ClickHouse 关于 Lakehouse Runtime Catalog 的文档](https://clickhouse.com/docs/use-cases/data-lake/biglake-catalog)。

## 用 Google Application Default Credentials 认证 {#authentication_with_google_application_default_credentials}

ClickHouse 原生支持 Google ADC，这给了你两种与 Lakehouse Runtime Catalog 认证的方式。

### 方式一：指向你的 ADC 凭据文件

如果你机器上已经配置好 Application Default Credentials（例如通过 `gcloud auth application-default login` 生成），只需让 ClickHouse 指向那个 JSON 凭据文件。这是本地开发和测试最省事的做法：

```sql
SET allow_database_iceberg = 1;

CREATE DATABASE Lakehouse_catalog
ENGINE = DataLakeCatalog('https://biglake.googleapis.com/iceberg/v1/restcatalog')
SETTINGS
  catalog_type = 'biglake',
  google_adc_credentials_file = '/path/to/application_default_credentials.json',
  warehouse = 'gs://<bucket_name>/<optional-prefix>';
```

ClickHouse 会直接从 JSON 文件里读取 `client_id`、`client_secret`、`refresh_token` 和 `quota_project_id`，所以你不需要逐项指定。

### 方式二：内联提供凭据

对于生产部署，或者拿不到凭据文件的环境，你可以把 OAuth 凭据直接写在查询设置里：

```sql
SET allow_database_iceberg = 1;

CREATE DATABASE Lakehouse_catalog
ENGINE = DataLakeCatalog('https://biglake.googleapis.com/iceberg/v1/restcatalog')
SETTINGS
  catalog_type = 'biglake',
  google_adc_client_id = '<client-id>',
  google_adc_client_secret = '<client-secret>',
  google_adc_refresh_token = '<refresh-token>',
  google_adc_quota_project_id = '<gcp-project-id>',
  warehouse = 'gs://<bucket_name>/<optional-prefix>';
```

两种方式底层走的是同一套 OAuth 流程：先与 Iceberg REST Catalog 端点认证，然后获得对 Cloud Storage 中数据的访问授权。

> 💡 **译注**：为什么这里要强调「同一套 OAuth 流程」而不是「两套配置」？因为 Iceberg REST Catalog 本身只解决元数据的发现，它签发的凭据最终要能落到 Cloud Storage 的对象读取上。也就是说认证要穿透两层：调用 `biglake.googleapis.com` 的 REST API 需要 bearer token，读 `gs://` 下的 Parquet 文件需要 GCS 权限，而这两者能打通全靠 ADC 背后的 OAuth 刷新令牌去换短期 access token。这也解释了为什么 refresh token 泄漏比 client secret 泄漏更危险——它不需要额外交互就能持续换取新的访问凭据，所以生产环境应优先走方式一，把凭据留在实例的 ADC 环境里而不是写进 SQL 文本（后者会进入 `query_log`）。

## 从 ClickHouse 查询 Google Lakehouse 的 Iceberg 表 {#querying_google_lakehouse_iceberg_tables_from_clickhouse}

用上面任一认证方式建立连接后，查询 Google Lakehouse 的 Iceberg 表就很直接了。

### 列出可用的表

列出目录中所有可用的表：

```sql
SHOW TABLES FROM Lakehouse_catalog;
```

```shell
┌─name─────────────────────────┐
│ public_data.nyc_taxicab      │
│ public_data.nyc_taxicab_2021 │
└──────────────────────────────┘
```

### 查询表

直接查询任意 Google Cloud Lakehouse Iceberg 表：

```sql
SELECT count(*)
FROM Lakehouse_catalog.`public_data.nyc_taxicab`
WHERE vendor_id = 1;
```

你也可以查看完整 schema：

```sql
SHOW CREATE TABLE Lakehouse_catalog.`public_data.nyc_taxicab`;
```

表名必须用反引号包住，因为 ClickHouse 不支持超过一层的 namespace。

### 把数据加载进 ClickHouse 以获得更快的查询

对于需要反复执行、低延迟查询的场景，你可以把 Google Cloud Lakehouse Iceberg 表的数据加载进一张 ClickHouse 表：

```sql
CREATE TABLE local_taxi_data
(
    `vendor_id` Int64,
    `pickup_datetime` DateTime64(6),
    `dropoff_datetime` DateTime64(6),
    `passenger_count` Int64,
    `trip_distance` Float64,
    `total_amount` Float64,
    `pickup_location_id` Int64,
    `dropoff_location_id` Int64
)
ENGINE = MergeTree
ORDER BY (pickup_datetime, vendor_id);

INSERT INTO local_taxi_data
SELECT
    vendor_id, pickup_datetime, dropoff_datetime,
    passenger_count, trip_distance, total_amount,
    pickup_location_id, dropoff_location_id
FROM lakehouse_catalog.`public_data.nyc_taxicab`;
```

现在你就可以用 ClickHouse 原生格式直接查询 `local_taxi_data`，获得低查询延迟。

## 下一步 {#whats_next}

这次发布只是与 Google Cloud 数据生态做更深集成的第一步。

我们已经在为后续版本开发若干增强功能，包括：

* **写入支持：** 增加从 ClickHouse 把数据写回 Google Cloud Lakehouse Iceberg 表的能力。
* **更好的云上集成：** 在 ClickHouse Cloud 里引入新的用户界面，方便地创建到 Lakehouse Runtime Catalog 的连接，并直接从界面查询数据。

![ClickHouse Cloud 中创建 Lakehouse Runtime Catalog 连接的界面](https://clickhouse.com/uploads/lakehouse_apr2026_image1_c9bdbd90df.png)

借助 ClickHouse 与 Lakehouse Runtime Catalog，你可以在 Google Cloud 里对所有 Google Cloud Lakehouse Iceberg 表跑快速分析——不搬数据、不复制数据、也不必让团队放弃他们已经在用的工具。

## 立即开始使用 {#get_started_today}

在 [Google Cloud](https://clickhouse.com/pricing?plan=scale&provider=gcp&region=gcp-us-central1&hours=8&storageCompressed=false) 上部署 ClickHouse，或者使用 [ClickHouse local](https://clickhouse.com/docs/operations/utilities/clickhouse-local)；实例就绪后，按上面的步骤连接 Lakehouse Runtime Catalog。更多内容见 [ClickHouse 关于 Lakehouse Runtime Catalog 的文档](https://clickhouse.com/docs/use-cases/data-lake/biglake-catalog)。

想看看 ClickHouse 在你的数据上怎么跑？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-464-get-started-today-sign-up&utm_blogctaid=464)

---

## 总结

- **这个集成只是「读」，别当成双向通道**：`DataLakeCatalog` 引擎负责发现与查询，写回 Iceberg 表还在路线图上，所以现阶段 Iceberg 侧仍是 Spark/BigQuery 的写入区。
- **反引号不是可选项**：`public_data.nyc_taxicab` 是「namespace.表名」两段式，而 ClickHouse 只支持一层 namespace，必须整段包进反引号当成单表名，否则解析会在第一个点处断掉。
- **「不搬数据」的代价是每次都要回 GCS 读 Parquet**：谓词和列裁剪会下推，但对象存储的延迟与吞吐仍然在链路上，所以对反复执行的低延迟查询，把数据 `INSERT INTO` 本地 `MergeTree` 才是正解——文中给出的 `ORDER BY (pickup_datetime, vendor_id)` 也说明了本地表该按什么排序。
- **认证要么走文件、要么内联，但优先走文件**：内联方式会把 refresh token 写进 SQL 文本，进而落进 `query_log`；生产环境更该用 `google_adc_credentials_file` 让凭据留在实例的 ADC 环境里。
- **版本门槛要记住**：beta 首发在 ClickHouse 26.2，并且需要先 `SET allow_database_iceberg = 1` 才能建库；Cloud 侧稍后提供。
