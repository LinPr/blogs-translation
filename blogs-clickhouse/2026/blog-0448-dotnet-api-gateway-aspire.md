# 用 ClickHouse 和 Aspire 构建一个 .NET API 网关

> 原文标题：Building a .NET API Gateway with ClickHouse and Aspire
> 原文链接：https://clickhouse.com/blog/dotnet-api-gateway-aspire
> 发布日期：2026-06-03

---

## 核心要点

- Aspire 用 `AppHost` 一个 C# 项目描述服务、数据库与容器，`dotnet run` 就把整张服务图在本地拉起来，还带一个能看日志、trace、metrics 的 dashboard。
- 两行 AppHost 代码即可接入 ClickHouse：`AddClickHouse("clickhouse").WithDataVolume()` + `AddDatabase("gatewayanalytics")`，连接串由 `WithReference` 自动注入，无需 `appsettings.json`。
- 网关写日志不阻塞请求：中间件只做 `TryEnqueue` 到有界 `Channel`（`FullMode = DropWrite`），队列满就丢行并累加 `gateway.log_drops`，由后台 `IHostedService` 攒批 `InsertBinaryAsync`。
- 插入带 `async_insert = 1` 与 `wait_for_async_insert = 1`：前者让服务端攒批避免 part 爆炸，后者等到落盘才确认，避免重启窗口静默丢行。
- 表设计要点：`LowCardinality(String)` 字典编码低基数列、`DateTime64(6,'UTC')` 把时区写进列元数据、`UInt16` 存状态码、`Nullable` 仅用于确实需要的地方；`PARTITION BY toYYYYMMDD` + 30 天 `TTL` 自动淘汰。
- 物化视图不是缓存：`AggregatingMergeTree` 存 `countState` / `avgState` / `quantilesTDigestState` 这类聚合中间态，看板查询用 `-Merge` 组合子合并，原始表涨到百万行也不影响面板查询速度。

## 导读

这是一篇把「.NET 侧的可观测性」和「ClickHouse 的表设计」串起来讲的实战文：一个 YARP 网关转发请求，同时把每一次代理请求写进 ClickHouse，Aspire 负责把 ClickHouse、两个后端 API、负载生成器、分析 API 和 Blazor 看板一起在本地编排起来。真正值得看的是两处工程取舍——为什么日志写入必须离开热点路径，以及为什么 `-State`/`-Merge` 这套物化视图写法能让看板查询与原始表规模脱钩。读完你会知道这套组合在开发内环怎么起、往生产搬时要改哪几个点。

---

## 为什么是 ClickHouse 和 Aspire {#why-clickhouse-and-aspire}

如果你绝大部分时间都在 ASP.NET Core 里，这个 demo 里可能有两块东西是新的：ClickHouse 和 Aspire。正式开始之前快速介绍一下：

**Aspire** 是微软那套用于编排分布式服务的 .NET 技术栈。你写一个 `AppHost` 项目——一个小 C# 程序，描述你的服务、数据库、容器以及它们之间怎么连接——然后 `dotnet run` 就把整张图在本地拉起来。Aspire 还带一个 Web UI，展示每个资源、实时推日志，并渲染你的服务发出的 OpenTelemetry trace 和 metric。一旦用过它，再回去折腾 launch profile 和 `docker-compose.yml` 就会觉得很原始。

**ClickHouse** 是一个极快的开源列式数据库，为大数据量上的分析型查询而建。当你想要回答「过去一小时里按路由分的 p95 延迟是多少」这类跨越巨量请求历史的问题、并且希望很快拿到答案时，它就是你会去用的数据库。与 SQL Server 或 Postgres 这类事务型数据库不同，ClickHouse 是为「以追加为主的数据上的聚合」调优的。值得带进本篇剩余部分的心智模型是：ClickHouse 对分析型 SQL，就像 Redis 对缓存——为一件特定的事而生，并且非常快。

我们为 Aspire 提供了两套 ClickHouse 集成，让你用几行代码就能同时配好一个数据库和一个与之通信的客户端。这就是本文示例后续部分的基础。

### 示例 {#the-demo}

本文将构建一个用 Aspire 编排的应用，包含：

- 一个 ClickHouse 容器
- 一个 YARP API 网关
- 两个后端 API，分别对应 `Products` 和 `Orders`
- 一个后台负载生成器，用来调用我们的后端 API
- 一个分析 API
- 一个 Blazor 看板

网关是这个 demo 的中心。它做两件事：

1. 用 YARP 把流量路由到后端服务。
2. 把每个被代理的请求记录进 ClickHouse。

与此同时，网关还发自定义的 OpenTelemetry metric，在 Aspire 里可见：

- 请求计数
- 时长直方图
- 后端失败计数

这就给了我们一个有用的分工：

- Aspire 展示实时的运维遥测。
- ClickHouse 保存完整请求历史，用于聚合分析。

### 自己动手试 {#try-it-yourself}

完整源码在[配套仓库](https://github.com/ClickHouse/aspire-clickhouse-gateway-analytics-demo)。你需要 .NET 10 SDK 和 Docker，然后：

```bash
dotnet run --project src/AppHost/AppHost.csproj --launch-profile http
```

AppHost 的控制台会打印一个 Aspire dashboard 的登录 URL，位于 `http://localhost:15000`。打开它，看所有服务依次启动。

![](https://clickhouse.com/uploads/dotnet_aspire_jun2026_image1_cb6d4cd7b2.png)

Aspire 还会生成一张服务地图，展示各服务之间的相互关系。

![](https://clickhouse.com/uploads/dotnet_aspire_jun2026_image2_f4721063c6.png)

你也可以通过 Aspire dashboard 查看结构化日志、trace 和 metric。稍后我们会更细致地看这些。

网关就绪之后，一个后台负载生成器会自动启动。它会发送混在一起的商品请求和订单请求，其中包含一小部分故意降级的结账调用。让它跑一分钟，然后打开分析看板 `http://localhost:5100`。

现在我们来看看服务背后的代码，以及 Aspire 如何编排它们。

## 把 ClickHouse 加进 AppHost {#adding-clickhouse-to-apphost}

AppHost 里的接线是刻意写得很少的：

```csharp
var clickhouse = builder.AddClickHouse("clickhouse")
    .WithDataVolume();

var analyticsDb = clickhouse.AddDatabase("gatewayanalytics");

builder.AddProject<Projects.Gateway>("gateway")
    .WithReference(analyticsDb);
```

这段代码做了这些事：

- `AddClickHouse("clickhouse")` 运行官方的 `clickhouse/clickhouse-server` 容器，并把它注册为一个资源。Aspire 分配端口并组装连接串。
- `.WithDataVolume()` 挂一个具名 Docker volume，这样应用关掉之后数据仍然存在。
- `AddDatabase("gatewayanalytics")` 在 server 里创建一个逻辑数据库，并把它作为独立资源暴露出来，可以单独注入、单独做健康检查。
- `WithReference(analyticsDb)` 把这个数据库的连接串注入到网关进程里。网关稍后用 `AddClickHouseDataSource("gatewayanalytics")` 拿到它，不需要在 `appsettings.json` 里做任何接线。

`Projects.Gateway` 是 Aspire AppHost SDK 依据 `AppHost.csproj` 里的 `<ProjectReference>` 条目生成的强类型句柄，因此这条接线始终受编译期检查。

在真实的生产部署中，你通常会指向一个已有的 ClickHouse 实例，而不是直接在本地容器里跑一个。同一个 AppHost 可以用 `builder.AddConnectionString("gatewayanalytics")` 声明一个既有实例——无论是 ClickHouse Cloud、自托管集群，还是任何能通过连接串访问的东西。其余部分保持不变。

## 接线其余部分 {#wiring-the-rest-of-the-graph}

完整的 `AppHost/Program.cs` 对其余服务沿用同样的模式：

```csharp
var products = builder.AddProject<Projects.Products_Api>("products");
var orders   = builder.AddProject<Projects.Orders_Api>("orders");

var analytics = builder.AddProject<Projects.Analytics_Api>("analytics")
    .WithReference(analyticsDb)
    .WaitFor(analyticsDb);

var gateway = builder.AddProject<Projects.Gateway>("gateway")
    .WithExternalHttpEndpoints()
    .WithReference(analyticsDb)
    .WithEnvironment("Services__ProductsUrl", products.GetEndpoint("http"))
    .WithEnvironment("Services__OrdersUrl",   orders.GetEndpoint("http"))
    .WaitFor(analyticsDb)
    .WaitFor(products)
    .WaitFor(orders);

var dashboard = builder.AddProject<Projects.Dashboard>("dashboard")
    .WithHttpEndpoint(port: 5100, name: "http")
    .WithExternalHttpEndpoints()
    .WithEnvironment("Analytics__BaseUrl", analytics.GetEndpoint("http"))
    .WaitFor(analytics);

builder.AddProject<Projects.LoadGenerator>("traffic")
    .WithEnvironment("Gateway__BaseUrl", gateway.GetEndpoint("http"))
    .WaitFor(gateway);

builder.Build().Run();
```

其中几个调用值得细看，以理解底下发生了什么：

- `WaitFor(...)` 让每个服务的启动受其依赖约束。分析服务要等 ClickHouse 数据库资源报告健康才启动；网关要等数据库、products 和 orders 全部就绪才启动。这保证了所有服务的启动是有序的。
- `GetEndpoint("http")` 是 Aspire 的服务发现。它返回另一个资源上具名端点的句柄，运行时 Aspire 会把它解析成那个资源最终得到的地址。代码里没有任何硬编码 URL。
- `WithEnvironment(key, endpoint)` 把解析后的 URL 作为一条配置项灌进消费方进程，服务随后通过正常的 `IConfiguration` 管道读取它。
- `WithExternalHttpEndpoints()` 让资源可以从 Aspire 内部网络之外访问，这正是你能够在浏览器里打开网关或 Blazor 看板的原因。像 `products` 和 `orders` 这样的后端 API 刻意不加这个，因此它们只能通过网关访问。
- 看板上的 `WithHttpEndpoint(port: 5100, name: "http")` 钉住一个固定端口。Aspire 默认每次运行都分配新端口，这对后端服务没问题，但如果你想给分析看板的 URL 加书签就很麻烦。具名端点同时让其他服务有一个稳定的句柄可调。

在服务内部，一切从配置读取。没有任何服务持有对端的硬编码 URL，也没有任何服务需要知道 ClickHouse 是本地容器、云上实例还是托管集群。

## 在服务里使用 driver 客户端 {#using-the-driver-client-in-services}

客户端这边，我们用的是 `Aspire.ClickHouse.Driver` 包：

```csharp
builder.AddClickHouseDataSource("gatewayanalytics");
```

名字与 AppHost 里声明的数据库资源一致。服务启动时，这套集成会读取注入的连接串，在 DI 里注册一个 `IClickHouseClient` 单例，并加上健康检查与查询的 OpenTelemetry 追踪——全部都来自这一行。

## 网关的日志层 {#the-gateway-logging-layer}

核心的中间件模式很直白：

- 启动一个秒表
- 调用下一个 delegate
- 归一化路由
- 捕获当前 trace id
- 发出网关 metric
- 把一行数据入队，交给后台摄取

最后一步值得多说几句。被代理的请求绝不能等 ClickHouse；如果数据库慢或者短暂不可用，我们希望网关继续服务流量。所以中间件自己不做任何插入，它只是把这一行交给一个有界的内存队列：

```csharp
if (!requestLogQueue.TryEnqueue(logEntry))
{
    GatewayMetrics.LogDrops.Add(1, tags);
}
```

队列用的是有界的 `System.Threading.Channels` channel，`FullMode = DropWrite`：

```csharp
Channel.CreateBounded<RequestLogRow>(new BoundedChannelOptions(Capacity)
{
    FullMode = BoundedChannelFullMode.DropWrite,
    SingleReader = true,
    SingleWriter = false,
});
```

`DropWrite` 正是让请求路径保持安全的那部分。如果队列满了，`TryEnqueue` 会立刻返回 `false`。中间件把 `gateway.log_drops` 计数器加一（打标签的方式与网关其他 metric 一致），然后继续往下走。被代理的请求从不等数据库，而丢行计数器成为一个你可以直接告警的一等信号。

一个后台 `IHostedService` 负责把 channel 排空。它的循环很小：等一行，把当前立即可用的其他行一起排进一个有上限的批次，批量插入，重复：

```csharp
while (!stoppingToken.IsCancellationRequested)
{
    batch.Add(await queue.Reader.ReadAsync(stoppingToken));

    while (batch.Count < MaxBatchSize && queue.Reader.TryRead(out var more))
    {
        batch.Add(more);
    }

    try
    {
        await client.InsertBinaryAsync("request_logs", batch, InsertOptions, stoppingToken);
    }
    catch (Exception ex)
    {
        logger.LogError(ex, "Failed to write {Count} request log rows to ClickHouse.", batch.Count);
    }
    finally
    {
        batch.Clear();
    }
}
```

每次 `InsertBinaryAsync` 调用接受一组 POCO，driver 会以 ClickHouse 原生的 `RowBinary` 格式把它们流式写入。`Guid`、`DateTime`、`uint` 这类值以原生二进制表示往返，不做任何字符串转换。

从 .NET 属性名到 snake_case 列名的映射声明在 record 自身：

```csharp
internal sealed record RequestLogRow(
    [property: ClickHouseColumn(Name = "request_id")] Guid RequestId,
    [property: ClickHouseColumn(Name = "trace_id")] string TraceId,
    [property: ClickHouseColumn(Name = "timestamp")] DateTime Timestamp,
    // ... 其余列
    [property: ClickHouseColumn(Name = "error_message")] string? ErrorMessage);
```

这个 POCO 需要向客户端注册一次，driver 才能为该类型构建它的列写入器。泵在启动时做这件事，就在创建 schema 之后：

```csharp
client.RegisterBinaryInsertType<RequestLogRow>();
```

插入时带上两个 ClickHouse 侧的设置：

```csharp
private static readonly InsertOptions InsertOptions = new()
{
    CustomSettings = new Dictionary<string, object>
    {
        ["async_insert"] = 1,
        ["wait_for_async_insert"] = 1,
    },
};
```

`async_insert = 1` 告诉 ClickHouse 把到达的插入攒起来，而不是每次插入调用都创建一个 part。ClickHouse 在「少量大插入」下表现最好；异步插入让服务端把到达的数据攒批，避免产生过多新 part。

`wait_for_async_insert = 1` 意味着后台写入器会等到插入被刷到磁盘。没有它，ClickHouse 会在数据持久化之前就确认插入，而确认与刷盘之间的任何崩溃或重启都可能静默丢行。在生产网关里，如果你能容忍那一小段数据丢失窗口，可以把 `wait_for_async_insert` 改成 `0`，但这个示例保留了更安全的默认值。

## Schema {#schema}

原始表聚焦于请求分析：

```sql
CREATE TABLE IF NOT EXISTS request_logs (
    request_id UUID,
    trace_id String,
    timestamp DateTime64(6, 'UTC'),
    method LowCardinality(String),
    route_pattern LowCardinality(String),
    path String,
    upstream_service LowCardinality(String),
    status_code UInt16,
    duration_ms Float64,
    request_size UInt32,
    response_size UInt32,
    error_message Nullable(String)
)
ENGINE = MergeTree()
PARTITION BY toYYYYMMDD(timestamp)
ORDER BY (upstream_service, route_pattern, timestamp)
TTL timestamp + INTERVAL 30 DAY;
```

有几个类型选择值得单独点出来，因为它们在 SQL Server 或 Postgres 里没有直接对应物：

- `method`、`route_pattern`、`upstream_service` 上的 `LowCardinality(String)` 会对该列做字典编码。ClickHouse 存一份唯一值的小字典，再为每一行存整数索引，这既压缩了存储，也大幅加快低基数上的 `GROUP BY` / `WHERE` 过滤。
- `DateTime64(6, 'UTC')` 是微秒精度，并把时区写进了列元数据，消除查询时常见的 UTC 与本地时间的混淆。
- `status_code` 用 `UInt16`，相比默认的 32 位把列占用减半。ClickHouse 奖励「挑刚好装得下的最窄整数类型」。
- `Nullable(String)` 是选择加入的：列默认 NOT NULL，而 `Nullable` 带一个逐行的 null 位图，所以它只留给 null 确实有意义的字段。

引擎子句承载了大部分查询性能与保留策略：

- `PARTITION BY toYYYYMMDD(timestamp)` 把表切成按天的分区。时间范围查询会跳过窗口之外的每个分区。
- `ORDER BY (upstream_service, route_pattern, timestamp)` 是排序键。它决定磁盘上的布局和稀疏主索引。对前导键列的过滤很快；对 `path` 的过滤不快。
- `TTL timestamp + INTERVAL 30 DAY` 在后台合并过程中自动丢弃旧分区。不需要清理任务。

示例还创建了一个名为 `request_stats_mv` 的物化视图。如果你以前没用过 ClickHouse 的物化视图，这正是 schema 开始有意思的地方。

ClickHouse 里的物化视图不是「缓存的查询」。它是一张独立的表，ClickHouse 会在行落入源表时自动向它填充数据。每一次插入 `request_logs` 都会触发该视图的 `SELECT` 语句，结果被写进视图自己的存储。这个视图使用 `AggregatingMergeTree`，意味着存下来的行是**部分聚合状态**，而不是最终值。

读懂这段 DDL 的关键是 `-State` / `-Merge` 后缀约定。在视图定义里：

```sql
countState() AS request_count,
avgState(duration_ms) AS avg_duration,
quantilesTDigestState(0.5, 0.95, 0.99)(duration_ms) AS duration_quantiles
```

`countState()` 并不存一个完成的计数。它存的是一个中间聚合状态，ClickHouse 之后可以与其他状态合并。当看板查询这个视图时，用的是对应的 `-Merge` 组合子：

```sql
countMerge(request_count) AS request_count,
avgMerge(avg_duration) AS avg_latency_ms,
quantilesTDigestMerge(0.5, 0.95, 0.99)(duration_quantiles) AS percentiles
```

这正是让这个模式高效的原因。原始 `request_logs` 表可能有数百万行，但物化视图已经把它们缩减成「每个服务 + 路由 + 状态码 + 分钟」一行部分聚合结果。看板查询合并这些小的中间状态，而不是扫描完整日志。结果是分位数与错误率面板保持很快，无论网关处理了多少流量。

> 💡 **译注**：为什么非得存「中间状态」而不是直接存算好的 `avg`？因为平均值不可合并：把两分钟的均值再平均一次，只有在两分钟的请求数相等时才正确，而真实流量从不满足这个条件。`avgState` 存的是一对 `(sum, count)`，`-Merge` 时先分别求和再相除，结果与直接对原始行算平均完全一致。同理 `quantilesTDigestState` 存的是 TDigest 的草图结构而不是分位数值，草图可以先合并再取分位。这也是为什么 `AggregatingMergeTree` 必须配 `-State` 写入、`-Merge` 读取：它把「预聚合」从业务假设变成了代数上的等价变换。

{{< figure src="/images/posts/clickhouse/blog-0448-dotnet-api-gateway-aspire/01-flow.svg" caption="网关的写路径与读路径被队列和物化视图切成两段：请求只做入队就返回，后台泵按批以 RowBinary 写入；看板不碰原始表，只对 `-State` 中间态做 `-Merge`。" >}}

## 可观测性这条线 {#the-observability-story}

Aspire dashboard 渲染来自每个服务发布的 OTLP feed 的 trace、metric 和结构化日志。在每个服务的 `Program.cs` 里通过 `builder.AddServiceDefaults()` 接通这件事很直接：

```csharp
builder.Logging.AddOpenTelemetry(logging =>
{
    logging.IncludeFormattedMessage = true;
    logging.IncludeScopes = true;
    logging.AddOtlpExporter();
});

builder.Services.AddOpenTelemetry()
    .ConfigureResource(resource => resource.AddService(builder.Environment.ApplicationName))
    .WithTracing(tracing =>
    {
        tracing.AddAspNetCoreInstrumentation();
        tracing.AddHttpClientInstrumentation();
        tracing.AddOtlpExporter();
    })
    .WithMetrics(metrics =>
    {
        metrics.AddAspNetCoreInstrumentation();
        metrics.AddHttpClientInstrumentation();
        metrics.AddRuntimeInstrumentation();
        metrics.AddOtlpExporter();
    });
```

`AddOtlpExporter()` 调用不需要显式 URL，因为 Aspire 会在每个子进程上设置 `OTEL_EXPORTER_OTLP_ENDPOINT`，指向 dashboard 的 collector。`AspNetCore`、`HttpClient`、`Runtime` 这几套 instrumentation 覆盖了入站请求、出站 HTTP 调用和进程级 metric。

我们还声明了一些自定义 metric，它们搭在同一条管道上，不需要任何额外接线：

```csharp
private static readonly Meter Meter = new("Gateway.Telemetry");

public static readonly Counter<long> Requests =
    Meter.CreateCounter<long>("gateway.requests", unit: "{request}");

public static readonly Histogram<double> DurationMs =
    Meter.CreateHistogram<double>("gateway.duration", unit: "ms");

public static readonly Counter<long> BackendFailures =
    Meter.CreateCounter<long>("gateway.backend_failures", unit: "{request}");
```

每一层中间件都用归一化后的路由、上游服务和 HTTP 状态类别（`2xx`、`4xx`、`5xx`）给这些 instrument 打标签，这样用户就能在 dashboard 里过滤 metric。

### 在 Aspire 里 {#in-aspire}

来看看我们自定义的 metric 在 Aspire dashboard 里的样子。这里能看到前面注册的 API 调用时长 metric，并且可以用自定义标签过滤数据。

![](https://clickhouse.com/uploads/dotnet_aspire_jun2026_image3_942e068a37.png)

日志、metric 和 trace 是连在一起的。点击 metric 图表里的某个 exemplar（或某条日志的 trace id），会带你跳到对应的 trace，展示所有相关的 span：

![](https://clickhouse.com/uploads/dotnet_aspire_jun2026_image4_0b98b44761.png)

#### 持久化 {#persistence}

在把这一整套指向生产之前，有一件事值得知道：Aspire dashboard 不持久化它收到的东西。dashboard 各视图里的日志、trace 和 metric 纯粹在内存中。AppHost 一停，历史就没了。它是为开发内环设计的系统，不是一套生产可观测性栈。

好消息是，当你走出开发阶段，上面的接线不需要改。服务发出的是标准 OTLP，所以把 dashboard 的端点换成生产可观测性后端只是一次配置变更。[ClickStack](https://clickhouse.com/use-cases/observability)——那套以 ClickHouse 和 OpenTelemetry 为原生基础的日志、metric、trace 技术栈——是把这些数据存下来并查询的自然选择，性能与压缩都很好。

### 在 ClickHouse 里 {#in-clickhouse}

最后来看看由 ClickHouse 支撑的看板。这个视图刻意与 Aspire dashboard 不同。它不试图展示每一个 span 或每一个实时进程。它针对请求历史问分析型问题：请求量、p95 延迟、按服务分的错误率、路由级尾部延迟，以及最近最慢的若干请求及其 trace id。

随着原始表增长，正是物化视图让这些查询保持廉价。看板每次刷新不必扫描每个请求，ClickHouse 已经把这条流缩减成分钟级的聚合状态。看板查询只合并这些状态，而原始 `request_logs` 表仍然在那里，供我们需要下钻到某个慢请求、或把 `trace_id` 复制回 Aspire 的 trace 视图时使用。

![](https://clickhouse.com/uploads/dotnet_aspire_jun2026_image5_a9f49c8610.png)

## 小结 {#summary}

构建这个 demo 的过程中，我们看到了：

- Aspire 如何把 ClickHouse 作为一等应用资源来管理。
- AppHost 的接线如何在不硬编码 URL 的前提下提供 service discovery、依赖顺序和稳定的外部端点。
- `Aspire.ClickHouse.Driver` 如何让构建查询并写入 ClickHouse 的 .NET 服务变得容易。
- 如何用有界队列和后台摄取，让网关的请求日志远离热点路径。
- 如何用高效的 schema、以及一个预计算常用统计量的物化视图，把请求遥测存进 ClickHouse。

你可以在[配套仓库](https://github.com/ClickHouse/aspire-clickhouse-gateway-analytics-demo)里浏览完整示例、在本地跑起来，并挑选你需要的部分进行改造。

## 结语 {#closing}

对 .NET 里一个常见问题——既要在系统运行时理解它，又要在流量积累到足以看出模式之后理解它——Aspire 和 ClickHouse 天然契合。

用 Aspire 起步开发内环。当你需要历史、分位数和路由级对比时，加一张 ClickHouse 表。让 schema 保持窄，有意识地使用低基数维度，并为你会在看板里反复查询的视图做预聚合。

从那里开始，同样的形状很容易扩展到生产：让 Aspire 指向一个既有 ClickHouse 实例，把网关写入搬进后台管道，等准备好时把 OTLP 导出到 ClickStack。

---

## 立即开始

想在你自己数据上看看 ClickHouse 的表现吗？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-802-get-started-today-sign-up&utm_blogctaid=802)

---

## 总结

- **编排与数据库解耦**：AppHost 只声明「有什么、依赖谁」，端口、连接串、启动顺序全部由 Aspire 在运行时解析；`WithReference` 注入、`WaitFor` 排序、`GetEndpoint` 服务发现，让同一份代码在本地容器和生产集群之间只差一行 `AddConnectionString`。
- **写日志必须离开热点路径**：`DropWrite` 有界 channel 让 `TryEnqueue` 永不阻塞；队列满时丢行并累加 `gateway.log_drops`——丢数据是可接受的，拖慢被代理的请求不可接受，而且丢行数本身就是一个该告警的信号。
- **`async_insert` 与 `wait_for_async_insert` 是一对需要一起理解的开关**：前者解决「小插入太多导致 part 爆炸」，后者解决「确认早于落盘导致静默丢行」；把后者设为 `0` 是拿一小段数据丢失窗口换写入吞吐，只在能容忍时才这么做。
- **类型与引擎子句就是性能预算**：`LowCardinality` 省存储又加速 `GROUP BY`、`DateTime64(6,'UTC')` 把时区钉进元数据、`UInt16` 减半列占用、`Nullable` 只在必要时付 null 位图的代价；`PARTITION BY` 决定裁剪粒度，`ORDER BY` 决定索引能帮到哪些过滤条件（`path` 就不在其列），`TTL` 让保留策略无需外部任务。
- **物化视图是「写入时做的代数变换」，不是缓存**：`-State` 写入、`-Merge` 读取，让分位数、均值这类不可直接合并的量在中间态层面正确合并，看板查询成本与原始表规模脱钩。
- **开发内环与生产栈是两件事**：Aspire dashboard 只在内存里，适合开发；它发出的 OTLP 是标准的，换成 ClickStack 之类的生产后端只是改配置，代码不用动。
