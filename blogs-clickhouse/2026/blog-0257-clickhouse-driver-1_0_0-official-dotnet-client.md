# ClickHouse.Driver 1.0.0：官方 .NET 客户端进入稳定版

> 原文标题：ClickHouse.Driver 1.0.0: The Official .NET Client Hits Stable
> 原文链接：https://clickhouse.com/blog/clickhouse-driver-1_0_0-official-dotnet-client
> 发布日期：2026-03-02

---

## 核心要点

- **ClickHouse.Driver 1.0.0** 是官方 .NET 客户端的首个稳定版，公共 API 从此冻结，遵循 semver，**次版本之间不破坏代码**。
- 这是一次**从底层重写**：全新 API 设计、完整类型覆盖、NuGet 包签名、OpenTelemetry 集成，基础是去年接管的社区项目。
- 随版本一起发布**大幅升级的文档**与 **40 多个实用示例**（`clickhouse-cs/tree/main/examples`）。
- 新主 API 是 **`ClickHouseClient`**：线程安全、适合单例，取代大多数场景下的 ADO.NET 类；`ClickHouseBulkCopy` 被废弃，改用 `InsertBinaryAsync`。
- 破坏性变更集中在四块：**放弃 .NET Framework / .NET Standard**（只支持 `net6.0`/`net8.0`/`net9.0`/`net10.0`）、**无时区列的 `DateTime` 行为改变**、**移除 `UseServerTimezone`**、**JSON 写入模式默认从 Binary 改为 String**。
- 从 ClickHouse **25.11** 起支持 `X-ClickHouse-Exception-Tag`，驱动可在流式返回中途捕获服务端异常并抛 `ClickHouseServerException`，不再只是笼统的 `EndOfStreamException`。

## 导读

这是一个成熟度里程碑式的发布：ClickHouse 的 .NET 客户端从社区项目接手一年后，第一次承诺 API 稳定。文章一半篇幅讲新增能力——`ClickHouseClient` 的新接口、自动参数类型推断、POCO 写 JSON、QBit 向量类型、JWT 与角色——另一半讲破坏性变更与迁移路径，后者才是升级前真正要读的部分。尤其是 `DateTime` 与 JSON 写入模式这两处默认行为的变化，会悄悄影响已有的读写结果，而不是编译时报错。

---

我们很自豪地宣布 ClickHouse.Driver 1.0.0 发布，这是 ClickHouse 官方 .NET 客户端的首个稳定版本。这是一次从底层开始的工作：全新的 API 设计、完整的类型覆盖、包签名与 OpenTelemetry 集成，全部构建在我们去年接管的社区项目之上。从 1.0.0 起，公共 API 是稳定的。这个包遵循 semver，我们不会在次版本之间破坏你的代码。

本次发布还捆绑了大幅升级的[文档](https://clickhouse.com/docs/integrations/csharp)与 [40 多个实用示例](https://github.com/ClickHouse/clickhouse-cs/tree/main/examples)。

## 通往 1.0.0 之路 {#road_to_100}

1.0.0 建立在两个重要的预发布版本之上：

**0.8.0** 聚焦打包、配置与可观测性：

* 增加对 .NET 10 的支持
* NuGet 包签名与强名称（strong naming）
* 用 `ClickHouseClientSettings` 做结构化配置
* 通过 `ILoggerFactory` 支持日志与诊断
* `EnableDebugMode` 用于底层网络追踪
* 改进 OpenTelemetry/ActivitySource 集成

**0.9.0** 聚焦类型支持：

* 增加对 BFloat16、Time/Time64、Geometry 类型（LineString、MultiLineString、Polygon）的支持
* 读取 Dynamic 时支持所有底层类型
* 改进 JSON 与 FixedString 支持

## 新的 ClickHouseClient API {#the_new_clickhouseclient_api}

1.0.0 引入了 `ClickHouseClient`，这是新的主 API，在大多数用例中取代 [ADO.NET](http://ADO.NET) 的类。它是线程安全的、适合单例使用，比 `ClickHouseConnection` 少很多仪式性代码。

```c#
using var client = new ClickHouseClient("Host=localhost");

// DDL
await client.ExecuteNonQueryAsync("CREATE TABLE logs (ts DateTime, msg String) ENGINE = MergeTree ORDER BY ts");

// Binary bulk insert (replaces ClickHouseBulkCopy)
await client.InsertBinaryAsync("logs", ["ts", "msg"], rows); // rows: IEnumerable<object[]>

// Query
var parameters = new ClickHouseParameterCollection();
parameters.AddParameter("since", DateTime.UtcNow.AddDays(-7));
using var reader = await client.ExecuteReaderAsync("SELECT * FROM logs WHERE ts > {since:DateTime}", parameters);

// Scalar
var count = await client.ExecuteScalarAsync("SELECT count() FROM logs");
```

**关键方法：**

| 方法 | 作用 |
| ----- | ----- |
| `ExecuteNonQueryAsync` | DDL/DML（CREATE、INSERT、ALTER、DROP） |
| `ExecuteScalarAsync` | 返回单个结果 |
| `ExecuteReaderAsync` | 通过 `ClickHouseDataReader` 流式返回结果 |
| `InsertBinaryAsync` | 高性能批量插入 |
| `ExecuteRawResultAsync` | 以任意格式返回原始结果流（例如直接把 Parquet 存到文件） |
| `InsertRawStreamAsync` | 从流插入（CSV、JSON、Parquet 等） |
| `PingAsync` | 检查服务器连通性 |
| `CreateConnection()` | 取出 `ClickHouseConnection` 以兼容 ORM |

针对单次查询的设置（query ID、自定义服务器设置、角色、bearer token）通过新的 `QueryOptions` 与 `InsertOptions` 类传入。[ADO.NET](http://ADO.NET) 层（`ClickHouseConnection` / `ClickHouseCommand`）仍然完全支持，用于与 Dapper、linq2db 做 ORM 集成。

**注意：** `ClickHouseBulkCopy` 现已废弃。请改用 `client.InsertBinaryAsync(table, columns, rows)`。

> 💡 **译注**：为什么一个「新增 `ClickHouseClient`、保留 ADO.NET 层」的设计值得说明？因为 ADO.NET 的 `DbConnection`/`DbCommand` 抽象是为「任意数据库 + ORM 统一接口」服务的，代价每次查询都要 new 连接、new command、管 disposal。而在 .NET 里 `HttpClient` 式长期存活的线程安全客户端（单例 + 内部连接池）能把每次查询的握手与配置开销摊掉，这也是 `ClickHouseClient` 被描述为「singleton-friendly」的实际含义。保留 ADO.NET 层不是兼容性妥协，而是给 Dapper、linq2db 这类只能吃 `DbConnection` 的 ORM 留出通道——两条路径最终打到同一个连接池。

## 1.0.0 里还有哪些新东西 {#what_else_is_new_in_100}

### 从 SQL 自动提取参数类型 {#automatic_parameter_type_extraction_from_sql}

不必再把类型写两遍。驱动现在直接从你的 SQL 中提取参数类型：

```c#
// Before: type specified in both the SQL and the parameter
command.CommandText = "SELECT {dt:DateTime('Europe/Amsterdam')}";
command.AddParameter("dt", "DateTime('Europe/Amsterdam')", value);

// After: type extracted from SQL automatically
command.CommandText = "SELECT {dt:DateTime('Europe/Amsterdam')}";
command.AddParameter("dt", value);
```

### JWT 认证、角色、自定义 HTTP 头 {#jwt_authentication_roles_custom_http_headers}

JWT 认证、ClickHouse 角色与自定义 HTTP 头现在可以在客户端级别配置，并可通过 `QueryOptions` 按查询覆盖。GitHub 上的示例：[JWT 示例](https://github.com/ClickHouse/clickhouse-cs/blob/main/examples/Core/Auth_001_JwtAuthentication.cs)、[角色示例](https://github.com/ClickHouse/clickhouse-cs/blob/main/examples/Advanced/Advanced_006_Roles.cs)、[自定义头示例](https://github.com/ClickHouse/clickhouse-cs/blob/main/examples/Advanced/Advanced_007_CustomHeaders.cs)。

### JSON 列的 POCO 序列化 {#poco_serialization_for_json_columns}

把普通 C# 对象直接写入带类型的 JSON 列。属性会按列的类型提示序列化，无类型提示的属性则自动推断：

```c#
client.RegisterJsonSerializationType<UserEvent>();

await client.InsertBinaryAsync("events", ["data"], rows);
```

用特性控制序列化：`[ClickHouseJsonPath("custom.path")]` 指定自定义路径，`[ClickHouseJsonIgnore]` 排除属性。参见 [JSON 类型示例](https://github.com/ClickHouse/clickhouse-cs/blob/main/examples/DataTypes/DataTypes_005_JsonType.cs)。

### 流中途的异常检测 {#mid_stream_exception_detection}

ClickHouse 25.11 及以上可以通过 `X-ClickHouse-Exception-Tag` 头在流式中途发出异常信号。驱动现在能检测到这些情况，并抛出带有错误信息的 `ClickHouseServerException`，而不是笼统的 `EndOfStreamException`。

### QBit 向量类型 {#qbit_vector_type}

QBit 以紧凑的转置二进制格式存储向量；量化粒度在**查询时**而非插入时选择，让你可以在不重新摄取数据的前提下用精度换速度。参见 [QBit 相似度搜索示例](https://github.com/ClickHouse/clickhouse-cs/blob/main/examples/DataTypes/Vector_001_QBitSimilaritySearch.cs)。

> 💡 **译注**：为什么「量化粒度在查询时选择」比插入时决定更好？向量检索的精度需求会随场景漂移——离线评估阶段想要高召回，线上高峰期想要低延迟，同一个 embeddings 表却往往被两拨人同时用。如果量化在写入时就固化，改精度意味着重灌整张表；QBit 把这一步挪到查询侧，同一份数据可以用不同的 bit 宽度去算，本质上是把「压缩策略」从存储属性变成了查询属性。

### Query ID 自动生成 {#query_id_auto_generation}

现在每个查询在未显式设置 ID 时会自动获得唯一 ID，方便在服务器日志里追踪查询。

### 其他改进 {#additional_improvements}

* **String/FixedString 列中的二进制数据**——可写入 `byte[]`、`ReadOnlyMemory<byte>` 或 `Stream`；读取时用 `ReadStringsAsByteArrays` 设置。
* 完整支持 Dynamic 类型的二进制写入。
* `ClickHouseParameterCollection` 上的 **`AddParameter()` 便捷方法**。

## 破坏性变更 {#breaking_changes}

1.0.0 包含清理 API 界面的破坏性变更。汇总如下：

**放弃 .NET Framework / .NET Standard。** 库现在只面向 `net6.0`、`net8.0`、`net9.0` 与 `net10.0`。如果你还在 .NET Framework 上，留在上一个版本，或迁移到 .NET 6.0 及以上。

**无显式时区的列，DateTime 行为变了。** 像 `DateTime`（不带时区参数）这样的列现在返回 `Kind=Unspecified` 的 `DateTime`，精确保留存储的墙上时间。写入行为也变了：现在会尊重 `DateTime.Kind`。`Utc` 与 `Local` 值保持其时间点，而 `Unspecified` 值被当作墙上时间处理。

*迁移：* 在列定义里使用显式时区（`DateTime('UTC')`），或在读取后自行套用时区。

**移除了 `UseServerTimezone`。** 由于无时区列现在返回 `Unspecified` 值，它不再需要。`ServerTimezone` 从 `ClickHouseConnection` 移到了 `ClickHouseCommand`（从响应头中提取）。

**JSON 写入模式默认值从 Binary 改为 String。** JSON 数据现在通过 `System.Text.Json` 序列化，在服务端解析。这样客户端不必再把 JSON 结构解析成二进制列格式再发送，服务端直接从 JSON 字符串解析。二进制写入现在只对 POCO 生效。

*迁移：* JSON 字符串或 JsonNode 写入仍然可用，但 JSON 字符串会在服务端而不是客户端解析。这可能导致无类型提示的路径出现细微变化，例如过去被解析为 Int32 的值现在可能被解析为 Int64。

**其他变更：**

* 从 `OpenAsync` 中移除了特性探测查询（连接时不再执行 `SELECT version()`）
* 若干辅助/扩展方法改为 internal
* 细节与迁移指引见完整的[发布说明](https://github.com/ClickHouse/clickhouse-cs/blob/main/RELEASENOTES.md)

## 开始使用 {#getting_started}

通过 NuGet 安装：

```shell
dotnet add package ClickHouse.Driver
```

快速上手：

```c#
using ClickHouse.Driver;

using var client = new ClickHouseClient("Host=localhost;Port=8123");

// Create a table
await client.ExecuteNonQueryAsync("""
    CREATE TABLE IF NOT EXISTS events (
        timestamp DateTime('UTC'),
        event_type String,
        payload JSON
    ) ENGINE = MergeTree ORDER BY timestamp
    """);

// Insert data
var rows = new List<object[]>
{
	    ([DateTime.UtcNow, "click", """{"page": "/home"}"""]),
	    ([DateTime.UtcNow, "view", """{"page": "/about"}"""]),
};
await client.InsertBinaryAsync("events", ["timestamp", "event_type", "payload"], rows);

// Query
using var reader = await client.ExecuteReaderAsync("SELECT * FROM events");
while (reader.Read())
{
    Console.WriteLine($"{reader.GetDateTime(0)} | {reader.GetString(1)} | {reader.GetString(2)}");
}
```

## 链接 {#links}

* **文档：** [clickhouse.com/docs/integrations/csharp](https://clickhouse.com/docs/integrations/csharp)
* **GitHub：** [github.com/ClickHouse/clickhouse-cs](https://github.com/ClickHouse/clickhouse-cs)
* **使用示例：** [github.com/ClickHouse/clickhouse-cs/tree/main/examples](https://github.com/ClickHouse/clickhouse-cs/tree/main/examples)
* **.NET Demo App**：[https://github.com/ClickHouse/dotnet-demo-app](https://github.com/ClickHouse/dotnet-demo-app)
* **NuGet：** [nuget.org/packages/ClickHouse.Driver](https://www.nuget.org/packages/ClickHouse.Driver)

我们很想听到你的反馈！[提一个 issue](https://github.com/ClickHouse/clickhouse-cs/issues)，或在 [ClickHouse Community Slack](https://clickhouse.com/slack) 上找到我们。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-86-get-started-today-sign-up&utm_blogctaid=86)

---

## 总结

- **1.0.0 的分界线是 API 稳定性承诺**：公共 API 冻结、按 semver 发布、次版本不破坏代码——这是升级决策里最重要的一条，比任何单个新特性都关键。
- **两处默认行为变化会静默影响结果**：无时区列返回 `Kind=Unspecified` 的墙上时间；JSON 写入默认从 Binary 改为 String，无类型提示的路径可能出现 Int32 → Int64 这类解析差异。两者都不会编译报错。
- **`ClickHouseBulkCopy` 已废弃**，批量写入统一走 `client.InsertBinaryAsync(table, columns, rows)`；ORM 用户继续用 `ClickHouseConnection` / `ClickHouseCommand`，两条路径并存。
- **异常语义变准了**：ClickHouse 25.11+ 通过 `X-ClickHouse-Exception-Tag` 支持流中途报错，驱动抛 `ClickHouseServerException` 而不是 `EndOfStreamException`，对流式读取的故障排查帮助很大。
- **迁移门槛是运行时版本**：只支持 `net6.0` 及以上，.NET Framework 用户只能留在旧版本。
