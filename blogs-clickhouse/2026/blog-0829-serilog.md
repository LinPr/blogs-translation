# 用 Serilog 与 ClickHouse 做 .NET 结构化日志

> 原文标题：Structured Logging in .NET with Serilog and ClickHouse
> 原文链接：https://clickhouse.com/blog/serilog
> 发布日期：2026-03-25
> 原文作者：Alex Soffronow Pagonidis

---

## 核心要点

- 如果你的 .NET 应用已经在用 Serilog，接入 ClickHouse 只差一个 `WriteTo.ClickHouse()` 调用——日志通过 ClickHouse 的 HTTP 接口直写，中间不需要采集器或转发管道。
- 表结构用 C# 的 fluent builder 声明：`AddPropertiesColumn("properties", "JSON(...)")` 把打进日志的属性收进一个 JSON 列，同时给高频子列声明类型提示（`Elapsed Float64`、`UserId String`），剩下的字段仍可动态写入。
- 日志场景的典型压缩率是 **10–20×**；全文倒排索引带来的查询加速约为 bloom filter 的 **10 倍**，代价是磁盘上的索引明显变大。
- Sink 的三个调优参数是 `batchSizeLimit`（默认 10000）、`flushInterval`（默认 5 秒）、`queueLimit`（默认 100000）；缓冲在**内存**里，进程重启会丢掉未刷出的批次，所以必须在退出前 `Log.CloseAndFlushAsync()`。
- 用 `UseSerilogRequestLogging()` 把每个请求的多个中间件日志合并成一条摘要事件，再通过 `IDiagnosticContext` 和 `EnrichDiagnosticContext` 往这条事件上挂业务字段。
- 生产环境不要把建表交给库自动完成：把 schema 放到外部管理，才能独立做迁移；同时用 `ttl_only_drop_parts = 1` 让 TTL 直接丢整个 part，而不是重写数据。

## 导读

这篇文章回答的是 .NET 团队一个很现实的迁移问题：日志已经用 Serilog 结构化了，但后端从 Seq、ELK 或云日志平台换成 ClickHouse，代价到底有多大。答案是「一行代码」——因为 Serilog 的 sink 直接通过 ClickHouse 的 HTTP 接口写入，schema 由你在 C# 里用 fluent builder 声明，不需要额外的采集器。文章用一个完整的 ASP.NET 商品目录与下单 API 演示了从配置 sink、设计表结构、注入关联 ID，到查询日志、建物化视图做实时告警的全过程，所有代码都在 GitHub 上可以 `docker compose up` 跑起来。读完你能判断两件事：这套方案在你的场景里成立需要哪些前提，以及哪些坑（内存缓冲不持久、建表自动化、排序键设计）必须提前处理。

---

如果你今天在 .NET 应用里用 Serilog，你的日志大概率流向 Seq、ELK 或某个云日志平台。但扩展日志基础设施很难：查询会变慢、成本会上升、管道会越来越难维护。

ClickHouse 提供了另一种思路：不把日志当成「要投递到专用系统」的东西，而是存在一个高性能的分析型数据库里，用 SQL 去查。ClickHouse 天生就是为「摄入海量数据并在其上跑快查询」设计的，这使它天然适合结构化日志——你需要高效地过滤、聚合和探索数据。

本文中，我们会构建一个 ASP.NET 服务，用 Serilog 把结构化日志直接写进 ClickHouse。如果你已经在用 Serilog，这只是个小增补：一次 `WriteTo.ClickHouse()` 调用就把日志直接送进 ClickHouse，同时对 schema、索引和存储拥有完全控制。

我们会覆盖：

- 为 Serilog 配置 ClickHouse sink
- 用 C# 的 fluent builder 设计 schema
- 用请求级上下文（关联 ID、用户数据等）丰富日志
- 用 SQL 查询日志并构建有用的诊断

这个 demo 的完整代码，以及方便的 Docker 环境，都在 [GitHub 上](https://github.com/ClickHouse/clickhouse-serilog-demo/tree/main)。

## 为什么日志场景选 ClickHouse？ {#why-clickhouse-for-logs}

ClickHouse 是一个面向列的分析型数据库，擅长「以追加为主的写入」配合「扫描海量数据但只碰少数几列的分析型读取」。换句话说，它非常适合存日志。

- **列式存储 = 读取的数据更少。** 像 **`SELECT timestamp, level, message WHERE level = 'Error'`** 这样的查询只扫描这三列，而不是每一行的每个字段。
- **日志场景典型压缩率 10–20×。** 把相似的值放在一起（时间戳、日志级别）压缩效果极好，能大幅降低存储成本。
- **结构化数据保持结构化。** 原生 JSON 支持意味着你可以把日志属性存成有类型的字段并直接查询：**`WHERE properties.UserId = 'user-42'`**。
- **内置全文检索。** 倒排索引让你能在大数据集上快速做文本搜索，不需要单独的搜索引擎。
- **用 SQL，而不是自定义查询语言。** **`GROUP BY`**、**`JOIN`**、窗口函数、物化视图——你本来就熟的那一套全都在。

在此之上，ClickStack 提供了探索日志数据、构建仪表盘、用自然语言搜索等能力的界面。它还支持一些高级能力，比如日志聚类——把相似的日志模式归类，加速根因分析。

关于 ClickHouse 在可观测性领域的真实部署案例，可以看我们之前的文章：

- [Trip.com 如何从 Elasticsearch 迁移到 ClickHouse](https://clickhouse.com/blog/how-trip.com-migrated-from-elasticsearch-and-built-a-50pb-logging-solution-with-clickhouse)并建起 50PB 的日志平台：同样的硬件，4 倍数据容量，比 Elasticsearch 快 4–30 倍。
- [Netflix 如何用 ClickHouse 优化其 PB 级日志系统](https://clickhouse.com/blog/netflix-petabyte-scale-logging)，摄入速率超过每秒 1000 万事件。

> 💡 **译注**：为什么「日志」这个负载特别适合列式数据库？日志的访问模式几乎总是「按时间范围 + 少数几个过滤条件筛出一小部分行，然后只读其中几列（时间、级别、消息）」，而写入是纯追加、永不更新。列存两个特性正好命中：一是列独立压缩，同列相邻值高度相似（级别只有几个取值、时间戳单调递增），压缩率自然高；二是查询只读需要的列，`SELECT timestamp, level, message` 不会碰 `properties` 那一大坨。相比之下，行存数据库要把整行读出来才能取三列，日志场景下这是数量级的浪费。

## 搭建基础设施 {#setting-up-the-infrastructure}

下面是我们要搭的系统的高层轮廓：

![Serilog 到 ClickHouse 的系统轮廓](https://clickhouse.com/uploads/serilog_0_2aa122b361.png)

### 前置条件 {#prerequisites}

- 装有 Docker Compose 的 [Docker](https://docs.docker.com/get-docker/)

### Docker Compose {#docker-compose}

我们的基础设施是两个容器：ClickStack 和 demo API。完整的 docker 配置见 [docker-compose.yml](https://github.com/ClickHouse/clickhouse-serilog-demo/blob/main/docker-compose.yml)。

ClickStack 把 ClickHouse、一个可观测性 UI 和一个 OTel collector 打包进单个容器。我们这里用 ClickStack 是为了方便，但 Serilog sink 是通过 ClickHouse 的 HTTP 接口直接写入的。这种直连方式让我们能完全控制表结构：自定义列、带类型的 JSON、分区、压缩编解码器。

`DEFAULT_CONNECTIONS` 和 `DEFAULT_SOURCES` 这两个环境变量会预先配好一个自定义数据源，好让 ClickStack UI 能查到我们的日志表。

**想先看最终效果？**

```bash
git clone https://github.com/ClickHouse/clickhouse-serilog-demo.git
cd clickhouse-serilog-demo
docker compose up
```

……然后打开 [http://localhost:8080](http://localhost:8080) 开始探索日志。

## 构建 demo API {#building-the-demo-api}

### 服务本体 {#the-service}

我们的 demo 是一个简单的商品目录与下单 API，没有独立数据库。它会在所有日志级别上产生多样化的日志事件：

| 端点 | 日志行为 |
| ----- | ----- |
| `GET /products` | Info：已列出目录 |
| `GET /products/{id}` | Info：找到 / Warning：未找到 |
| `POST /products` | Info：商品已创建 |
| `POST /orders` | Info：已下单 / Warning：库存偏低 / Error：缺货或支付失败 |
| `GET /orders/{id}` | Warning：未找到 |

它还包含几个用于健康检查和流量生成的辅助端点。

### 配置 Serilog + ClickHouse sink {#serilog-clickhouse-sink-configuration}

先安装所需包：

```bash
dotnet add package Serilog.AspNetCore
dotnet add package Serilog.Enrichers.Environment
dotnet add package Serilog.Sinks.ClickHouse
```

`Serilog.AspNetCore` 引入核心的 Serilog 集成和 `UseSerilogRequestLogging()`；`Serilog.Enrichers.Environment` 提供 `WithMachineName()`；`Serilog.Sinks.ClickHouse` 就是 sink 本身。

因为 Serilog sink 直接写 ClickHouse，你能完全控制表结构，也没有任何中间管道要维护。我们在启动时配置 sink 和表结构。上手时你不需要完全理解这些——默认值就够用，但需要的时候你有完整的控制权。

```csharp
builder.Host.UseSerilog((context, services, loggerConfiguration) =>
{
    loggerConfiguration
        .MinimumLevel.Debug()
        .ReadFrom.Configuration(context.Configuration)
        .Enrich.FromLogContext()
        .Enrich.WithProperty("ServiceName", "DemoApi")
        .Enrich.WithMachineName()
        .WriteTo.Console()
        .WriteTo.ClickHouse(
            connectionString: context.Configuration["ClickHouse:ConnectionString"]!,
            configureSchema: schema => schema
                .WithDatabase("logs")
                .WithTableName("app_logs")
                .AddTimestampColumn()
                .AddLevelColumn()
                .AddMessageColumn()
                .AddMessageTemplateColumn()
                .AddExceptionColumn()
                .AddPropertiesColumn("properties", "JSON(ServiceName String, RequestPath String, Elapsed Float64, UserId String, OrderId String, OrderStatus String)")
                .AddPropertyColumn("CorrelationId", "Nullable(String)")
                .AddPropertyColumn("RequestPath", "Nullable(String)")
                .AddPropertyColumn("StatusCode", "Nullable(Int32)", writeMethod: PropertyWriteMethod.Raw)
                .AddPropertyColumn("ServiceName", "LowCardinality(String)")
                .AddIndex("INDEX idx_message message TYPE text(tokenizer = splitByNonAlpha, preprocessor = lowerUTF8(message)) GRANULARITY 8")
                .WithEngine(@"ENGINE = MergeTree
                              ORDER BY (level, timestamp)
                              TTL timestamp + toIntervalDay(30)"),
            flushInterval: TimeSpan.FromSeconds(2));
});
```

我们把 schema builder 拆开看：

- **`AddTimestampColumn()`** —— `DateTime64(6)`，微秒精度，UTC。
- **`AddLevelColumn()`** —— 日志级别，字符串形式（`Information`、`Warning`、`Error` 等）。
- **`AddMessageColumn()`** —— 渲染后的消息，属性值已经代入。
- **`AddMessageTemplateColumn()`** —— 原始模板（`"Order {OrderId} placed by {UserId}"`），适合把相似的日志条目归组。
- **`AddExceptionColumn()`** —— 完整异常文本，含堆栈；没有异常时为空。
- **`AddPropertiesColumn("properties", "JSON(...)")`** —— 把所有 enrichment 属性放进一个 ClickHouse [JSON 列](https://clickhouse.com/docs/sql-reference/data-types/newjson)。第二个参数为高频查询的子列声明类型提示——`ServiceName` 是 `String`、`Elapsed` 是 `Float64`、`UserId` 是 `String`，等等。ClickHouse 仍然接受任意其他属性动态写入；这些类型提示只是让那几个特定路径上的压缩更好、查询更快。不给类型提示时，`AddPropertiesColumn()` 会创建一个普通 `JSON` 列，在插入时推断类型。
- **`AddPropertyColumn("CorrelationId", ...)`** —— 把 `CorrelationId` 提升为独立的顶层列。因为它几乎出现在每个查询里用于追踪请求，做成专用列更快也更方便。
- **`AddPropertyColumn("StatusCode", ..., PropertyWriteMethod.Raw)`** —— `Raw` 让写入器取出 CLR 值（一个 `int`），而不是它的字符串表示。
- **`AddIndex("INDEX idx_message ...")`** —— 在 `message` 列上加一个[全文索引](https://clickhouse.com/blog/full-text-search-ga-release)。`text` 索引类型会用 `splitByNonAlpha` 分词和 `lowerUTF8` 预处理来构建倒排索引。
- **`WithEngine()`** —— 允许你提供自定义的建表引擎字符串。这里我们按级别和时间戳排序，并设置 30 天存活期。

注意 `.ReadFrom.Configuration(context.Configuration)` 这行，它会从 `appsettings.json` 里读取级别覆盖。按照 [Serilog.AspNetCore 文档的建议](https://github.com/serilog/serilog-aspnetcore)，我们把嘈杂的内置 ASP.NET Core 日志源静音，让 `UseSerilogRequestLogging()` 成为 HTTP 请求事件的唯一事实来源：

```json
{
  "Serilog": {
    "MinimumLevel": {
      "Override": {
        "Microsoft.AspNetCore.Hosting": "Warning",
        "Microsoft.AspNetCore.Mvc": "Warning",
        "Microsoft.AspNetCore.Routing": "Warning"
      }
    }
  }
}
```

没有这些覆盖，每个请求你都会看到来自 ASP.NET 托管与路由管道的多条冗长事件。

sink 会在第一次批量写入时自动创建 `logs` 数据库和 `app_logs` 表。生产环境建议把 schema 放到外部管理，而不是让库自动建表：这样你能获得更可预期的控制权，也能独立处理迁移。

**生产环境的 schema 模式**

demo 的 schema 是刻意做简单的。生产部署中，你通常会利用 ClickHouse 提供的深度配置能力来优化性能。例如 `CODEC(Delta(8), ZSTD(1))` 这类编解码器声明，可以针对类时序的列调整压缩。

如果你跑在 Kubernetes 上，可能希望把 `Namespace`、`PodName`、`ContainerName` 这类列也放进 `ORDER BY` 键，以便过滤查询更快。可以看我们之前的文章[用 ClickHouse 构建可观测性方案](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry)，里面更深入地讨论了数据层建模。生产环境的列清单大致会是这样：

```sql
`Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
`SeverityText` LowCardinality(String) CODEC(ZSTD(1)),
`ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
`Body` String CODEC(ZSTD(1)),
`Namespace` LowCardinality(String),
`PodName` LowCardinality(String),
`ContainerName` LowCardinality(String),
`Properties` JSON
```

### 关联 ID 中间件 {#correlation-id-middleware}

我们还会加一层中间件来处理关联 ID，它让我们能跨不同服务追踪相关联的请求。每个请求都会得到一个关联 ID，要么来自 `X-Correlation-ID` 请求头，要么（头缺失时）生成一个新 GUID。它会被压入 Serilog 的 `LogContext`，于是该请求内的每条日志自动带上它：

```csharp
public sealed class CorrelationIdMiddleware(RequestDelegate next)
{
    public async Task InvokeAsync(HttpContext context)
    {
        var correlationId = context.Request.Headers["X-Correlation-ID"].FirstOrDefault()
                            ?? Guid.NewGuid().ToString();

        context.Response.Headers["X-Correlation-ID"] = correlationId;

        using (LogContext.PushProperty("CorrelationId", correlationId))
        {
            await next(context);
        }
    }
}
```

在中间件管道里把它注册在 `UseSerilogRequestLogging()` 之前，这样关联 ID 也会出现在 Serilog 的请求摘要事件里。

### 每请求一条事件 {#one-event-per-request}

`UseSerilogRequestLogging()` 用每个请求一条摘要事件，替代 ASP.NET 那种每个中间件都打一条的冗长日志。摘要里包含 HTTP 方法、路径、状态码和耗时。更干净，也更高效。

你可以往这条完成事件上挂额外属性：全局层面通过 `EnrichDiagnosticContext`，端点层面通过 `IDiagnosticContext`。我们的 demo 两种都用了。在中间件配置里，可以加入来自 `HttpContext` 的变量，比如 user agent 字符串：

```csharp
app.UseSerilogRequestLogging(options =>
{
    options.EnrichDiagnosticContext = (diagnosticContext, httpContext) =>
    {
        diagnosticContext.Set("RequestHost", httpContext.Request.Host.Value ?? "unknown");
        diagnosticContext.Set("UserAgent", httpContext.Request.Headers.UserAgent.ToString());
    };
});
```

然后在各个端点里，你可以挂上该端点专属的属性，它们会出现在同一条完成事件上：

```csharp
app.MapPost("/orders", (OrderRequest request, OrderService orders,
    IDiagnosticContext diagnosticContext) =>
{
    diagnosticContext.Set("UserId", request.UserId);
    diagnosticContext.Set("ProductId", request.ProductId);
    // ...
});
```

### 健康检查 {#health-check}

`/health` 端点用 ASP.NET Core 内置的健康检查框架来验证 ClickHouse 连通性。我们用一个简单的 `IHealthCheck`，它打开连接并跑一次 `SELECT 1`（见 [`ClickHouseHealthCheck.cs`](https://github.com/ClickHouse/clickhouse-serilog-demo/blob/main/src/DemoApi/Health/ClickHouseHealthCheck.cs)）。

### 优雅关停 {#graceful-shutdown}

因为 sink 在内存里攒批，你必须在进程退出前调用 `Log.CloseAndFlush()`（或它的异步版本），否则最后一个不完整的批次会丢失。我们的 demo 把 `app.Run()` 包在 try/finally 里：

```csharp
try
{
    app.Run();
}
finally
{
    await Log.CloseAndFlushAsync();
}
```

这确保正常关停期间最后一个内存批次会被刷出。

## 运行 demo {#running-the-demo}

启动整套服务：

```bash
docker compose up -d
```

大约 15 秒后，demo API 在 [http://localhost:5000](http://localhost:5000) 可用，ClickHouse Play UI 在 [http://localhost:8123/play](http://localhost:8123/play)，仪表盘 UI 在 [http://localhost:8080](http://localhost:8080)。

![ClickStack 中的日志界面](https://clickhouse.com/uploads/serilog_1_68263c7434.png)

API 内置了一个流量生成器，会打遍每个端点：

```bash
curl -X POST http://localhost:5000/generate-traffic
```

你会在控制台看到结构化日志输出：

```shell
[14:23:01 INF] Product catalog listed — 5 products
[14:23:01 WRN] Product 999 not found
[14:23:01 INF] Product 6 (Standing Desk) created in category Furniture at $599.99
[14:23:01 INF] Order a1b2c3d4 placed by user-42: 2x Mechanical Keyboard for $299.98
[14:23:01 WRN] Low stock alert: product 3 (USB-C Hub) has only 3 units remaining
[14:23:01 ERR] Order failed — product 4 (Monitor Stand) is out of stock
[14:23:02 ERR] Chaos endpoint triggered — TimeoutException
```

### 结构化日志实战 {#structured-logging-in-action}

结构化日志与传统日志的关键区别在于：结构化日志把数据保留为有名字、有类型的字段，而不是把所有东西拍平成一个字符串。数字还是数字，日期还是日期，每个属性都能单独查询。这让日志变成一份可查询的数据集，也让 ClickHouse 这样的列式数据库能够高效地存储和压缩它。

下面是下单服务如何记录一次成功的下单：

```csharp
_logger.LogInformation(
    "Order {OrderId} placed by {UserId}: {Quantity}x {ProductName} for {TotalPrice:C}",
    orderId, request.UserId, request.Quantity, product.Name, product.Price * request.Quantity);
```

这会产出一条带命名、带类型属性的日志事件，而不只是一段扁平字符串。在 ClickHouse 里你就可以这样查：

```sql
SELECT * FROM logs.app_logs
WHERE properties.UserId = 'user-42'
ORDER BY timestamp DESC;
```

## 探索你的日志 {#exploring-your-logs}

既然日志就是标准的 ClickHouse 表，你可以用任何 SQL 客户端查询它们。上手最快的方式是 ClickHouse 内置的 Play UI（[http://localhost:8123/play](http://localhost:8123/play)）或 ClickStack 界面（[http://localhost:8080](http://localhost:8080)）。

在 ClickStack UI 里，你既能看到渲染后的日志消息，也能看到底层的结构化属性。

![ClickStack 中同时展示渲染消息与结构化属性](https://clickhouse.com/uploads/serilog_2_d1b1d9e189.png)

![按字段展开的日志明细](https://clickhouse.com/uploads/serilog_3_8db0641bf2.png)

我们的 ClickStack 实例已经预配好一个指向 `logs.app_logs` 表的数据源，以及一个预置仪表盘——demo 一开始产生流量，它就亮起来。

![预置的日志仪表盘](https://clickhouse.com/uploads/serilog_4_4fa0e50c00.png)

仪表盘包含五块面板，展示了在 ClickHouse 里用结构化日志数据开箱即得的东西：

- **错误率** —— 堆叠柱状图，按时间桶展示 `countIf(level='Error') / count()`，一眼看出错误尖峰。
- **按级别的日志量** —— 按严重级别分组的日志总数。适合发现日志模式的变化（比如告警量突然暴涨）。
- **响应时间（p50 / p95 / p99）** —— 对 `properties.Elapsed` 做的分位数折线图（该字段是 Serilog 请求日志中间件捕获的毫秒耗时）。这能实现，正是因为 sink 把 `Elapsed` 写成了有类型的列，而不是埋在 JSON blob 里。
- **按端点的请求数** —— 按 `RequestPath` 分组的日志计数，看出哪些端点流量最大。
- **告警与错误** —— 可搜索的日志表，过滤条件为 `level:"Warning" OR level:"Error"`，展示时间戳、级别和消息。

### SQL 查询 {#sql-queries}

产生流量之后，可以试试下面这些查询：

**每分钟错误率：**

```sql
SELECT
    toStartOfMinute(timestamp) AS minute,
    countIf(level = 'Error') AS errors,
    count() AS total,
    round(errors / total * 100, 2) AS error_rate_pct
FROM logs.app_logs
WHERE timestamp > now() - INTERVAL 1 HOUR
GROUP BY minute
ORDER BY minute;
```

**慢请求识别：**

```sql
SELECT timestamp, message, StatusCode, properties.Elapsed
FROM logs.app_logs
WHERE properties.Elapsed > 1000
ORDER BY properties.Elapsed DESC
LIMIT 10;
```

而且因为这些数据就是普通的 SQL 表，你可以把日志数据与其他 ClickHouse 表 `JOIN`，为实时聚合建物化视图，或者把结果导出到任何会说 SQL 的工具。

## 生产环境考量 {#production-considerations}

### 攒批 {#batching}

sink 会在写入 ClickHouse 之前对日志事件攒批。在 ClickHouse 里，每次插入都会创建一个新的[表 part](https://clickhouse.com/docs/parts)（一个不可变的数据片段，ClickHouse 之后会在后台合并它），因此推荐一次性插入大批数据，而不是频繁做小插入。如果小插入不可避免，应该启用[异步插入](https://clickhouse.com/docs/optimize/asynchronous-inserts)。

关键参数：

- **`batchSizeLimit`** —— 每批最大事件数（默认 10000）。高吞吐服务可以调大。
- **`flushInterval`** —— 两次刷出之间的间隔（默认 5 秒）。想要接近实时的可见性可以调小。
- **`queueLimit`** —— 内存中缓冲的最大事件数（默认 100000）。ClickHouse 变慢时形成背压。

### 表引擎、分区、索引 {#table-engines-partitioning-indexes}

ClickHouse 对你数据的存储与查询方式给了很多控制权。对多数日志负载来说，默认的 `MergeTree` 引擎加基于时间的分区是个扎实的起点：

```sql
ENGINE = MergeTree
PARTITION BY toMonday(timestamp)
ORDER BY (timestamp);
```

这会让数据按时间组织，与典型的日志查询和留存策略对齐得很好。

你还可以在 `level`、`CorrelationId` 这类高频过滤列上加二级索引来进一步优化性能，让 ClickHouse 在查询时跳过大量数据。你也能按列控制压缩，配置 delta 编码和压缩算法。

文本搜索方面，ClickHouse 既支持轻量的 bloom filter 索引，也支持全文倒排索引。在真实基准里，全文索引的查询速度大约比 bloom filter 快 10 倍，能把耗时数秒的全表扫描变成亚秒级查找。代价是磁盘上的索引明显更大。但对多数部署来说这是划算的取舍：正如[全文索引 GA 那篇博客](https://clickhouse.com/blog/full-text-search-ga-release)里提到的，在 ClickHouse Cloud 里存储成本通常只占整体基础设施开销的一小部分。

如果你想深入调优存储布局、分区策略和索引类型，可以看 [ClickStack 性能调优指南](https://clickhouse.com/docs/use-cases/observability/clickstack/performance_tuning)。

### 用 TTL 做日志留存 {#log-retention-with-ttl}

ClickHouse 支持数据自动过期：

```sql
ALTER TABLE logs.app_logs
MODIFY TTL timestamp + INTERVAL 30 DAY
SETTINGS ttl_only_drop_parts = 1;
```

30 天之后，旧分区会被自动丢弃。`ttl_only_drop_parts` 这个设置让 ClickHouse 丢弃整个数据 part，而不是为了删掉过期行去重写它们——对「一个分区里所有行一起过期」的日志负载来说，这样高效得多。不需要 cron 任务，也不需要手工清理。

### 故障处理 {#failure-handling}

**服务端**，[**ClickHouse Cloud**](https://clickhouse.com/cloud) 承担了重活：自动复制、故障转移、扩缩容和备份。你的 sink 只需要指向一个连接串，不必管理基础设施。

**客户端**，即使 ClickHouse 集群完全健康，网络抖动也会发生：DNS 抽风，或者你的服务与数据库之间的短暂连接中断。sink 的处理方式是先把日志事件缓存在内存里，在下一个刷出周期重试。最大队列长度、刷出间隔和批次大小都可配置。对多数服务来说，默认值给出的时间窗口是够的。

注意这是内存缓冲，不是持久队列。如果服务本身在缓冲满的时候重启，这些事件就没了。如果你需要投递保证，得自己加一层兜底。

要知道这些情况什么时候发生，就把 sink 的回调接到你的告警系统上。`onBatchFailed` 是最重要的那个：如果日志写入在失败，你必须知道。

```csharp
.WriteTo.ClickHouse(
    connectionString: "...",
    tableName: "app_logs",
    onBatchWritten: (count, elapsed) =>
        Console.WriteLine($"Wrote {count} events in {elapsed.TotalMilliseconds}ms"),
    onBatchFailed: (exception, count) =>
        Console.Error.WriteLine($"Failed to write {count} events: {exception.Message}"));
```

{{< figure src="/images/posts/clickhouse/blog-0829-serilog/01-flow.svg" caption="Serilog 直写链路的四个环节：应用内 enrichment 与关联 ID 注入，sink 在进程内攒批，通过 HTTP 接口写入 ClickHouse 表，最后由 ClickStack 读取。" >}}

### 用物化视图做实时告警 {#real-time-alerting-with-materialized-views}

ClickHouse 的[物化视图](https://clickhouse.com/docs/use-cases/observability/clickstack/materialized_views)在插入时转换数据：你可以在没有任何外部管道的情况下实时聚合错误率。比如按分钟跟踪错误计数：

```sql
CREATE MATERIALIZED VIEW logs.error_counts_per_minute
ENGINE = SummingMergeTree
ORDER BY minute
AS
SELECT
    toStartOfMinute(timestamp) AS minute,
    level,
    count() AS count
FROM logs.app_logs
WHERE level IN ('Error', 'Fatal')
GROUP BY minute, level;
```

每插入一批日志，ClickHouse 就增量更新这份聚合。然后你可以查询 `error_counts_per_minute` 做实时错误仪表盘，或在计数飙升时告警。这些视图还可以在 ClickStack 里使用，它[内置了告警支持](https://clickhouse.com/docs/use-cases/observability/clickstack/alerts)。

## 资源 {#resources}

- [GitHub 上的 demo 源码](https://github.com/ClickHouse/clickhouse-serilog-demo/tree/main)
- [GitHub 上的 Serilog.Sinks.ClickHouse](https://github.com/ClickHouse/Serilog.Sinks.ClickHouse)
- [ClickHouse Cloud](https://clickhouse.com/cloud) —— 托管版 ClickHouse，有免费额度
- [Serilog 文档](https://serilog.net/)
- [ClickStack 性能调优](https://clickhouse.com/docs/use-cases/observability/clickstack/performance_tuning) —— 生产可观测性负载的优化
- [ClickHouse 全文检索现已 GA](https://clickhouse.com/blog/full-text-search-ga-release) —— 用倒排索引做亚秒级日志搜索
- [Trip.com 如何用 ClickHouse 构建 50PB 日志方案](https://clickhouse.com/blog/how-trip.com-migrated-from-elasticsearch-and-built-a-50pb-logging-solution-with-clickhouse) —— 从 Elasticsearch 迁移，同样硬件下 4 倍数据容量
- [用 ClickHouse 搭日志平台，比 Datadog 省下数百万美元](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog) —— 相比 SaaS 成本降低 200 倍，压缩比 17 倍

## 结论 {#conclusion}

我们构建了一个 .NET 服务，通过 Serilog 产生结构化日志事件，直接写入 ClickHouse，然后用 SQL 查询日志。

关键结论：

- **对 Serilog 用户是即插即用**：如果你的 .NET 应用已经在用 Serilog，接 ClickHouse 就差一个 `WriteTo.ClickHouse()` 调用。
- **成本与性能**：ClickHouse 处理日志负载的成本只是传统日志平台的一小部分，压缩率 10–20×，并且能在数十亿行上做亚秒级分析查询。
- **完整的 schema 控制权**：日志怎么存由你决定。有类型的列、二级索引、分区、压缩编解码器，全部通过 C# 的 fluent schema builder 完成。
- **全文检索**：ClickHouse 已 GA 的倒排索引把亚秒级日志搜索带进你现有的表——不需要单独的搜索引擎。
- **不锁定前端**：你的日志就是标准的 ClickHouse 表。用 Play UI 里的 SQL 查询，接 [Grafana](https://clickhouse.com/docs/integrations/grafana)（通过 ClickHouse 数据源插件）、[Metabase](https://www.metabase.com/data_sources/clickhouse)、[ClickStack](https://clickhouse.com/docs/en/observability/clickstack)，或任何会说 SQL 的工具。

整套 demo 只需一次 `docker compose up` 就能跑起来。克隆仓库、产生一些流量，看看结构化日志在 ClickHouse 里是什么样子。等你准备好在托管部署上试用，就从 ClickHouse Cloud 开始。

## 总结

- **接入成本确实很低，但前提是你已经在用 Serilog**：`WriteTo.ClickHouse()` 只是多一个 sink，应用侧的日志调用一行都不用改。真正的迁移工作量在 schema 设计和下游可视化，不在这行代码。
- **schema builder 的核心是「哪些字段提升为列」这个决定**：`CorrelationId` 因为几乎每个查询都用，值得提升成顶层列；`Elapsed` 只在看延迟分位数时用，放在 `properties` 的 JSON 里加类型提示就够。提多了表变宽、写入变慢，提少了查询要反复解析 JSON。
- **内存缓冲不保证投递，这是最容易踩的坑**：`queueLimit` 默认 10 万条，进程崩溃或 `kill -9` 时缓冲区里的日志直接消失。对「日志丢了要能发现」的场景，必须接 `onBatchFailed` 回调告警；对「一条都不能丢」的场景，需要额外的本地落盘兜底。
- **自动建表只适合 demo**：让库在第一次写入时建表很方便，但 schema 变更就变成了「库的行为」而不是「你的迁移脚本」。生产环境应该外部管理 DDL，把建表与迁移纳入版本控制。
- **`ORDER BY` 的顺序决定了查询是扫全表还是读几个 granule**：demo 里用 `(level, timestamp)` 是为了演示按级别过滤；实际日志查询更多是「时间范围 + 服务名」，对应的排序键应该让时间和服务维度在前。这个决定比任何压缩参数都更能影响延迟。
- 一句话概括：把 Serilog 指向 ClickHouse 只需要一行，但要让它长期好用，需要想清楚 schema、排序键和「日志丢了怎么办」这三件事。
