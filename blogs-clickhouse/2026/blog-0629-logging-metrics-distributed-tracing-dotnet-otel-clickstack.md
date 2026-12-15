# 在 .NET 中用 OpenTelemetry 与 ClickStack 落地日志、指标与分布式追踪

> 原文标题：Logging, Metrics, and Distributed Tracing in .NET with OpenTelemetry and ClickStack
> 原文链接：https://clickhouse.com/blog/logging-metrics-distributed-tracing-dotnet-otel-clickstack
> 发布日期：2026-06-03

---

## 核心要点

- 两个 ASP.NET 服务（Order API、Payment Service）只需在 `Program.cs` 里加三个 instrumentation 包和 `AddOtlpExporter()`，trace、log、metric 三种信号就能全部发到 ClickStack。
- 跨服务追踪不用手写代码：`AddHttpClientInstrumentation()` 注入 `traceparent` 头，下游 `AddAspNetCoreInstrumentation()` 自动提取，一次下单的完整瀑布图开箱即得。
- `AddEntityFrameworkCoreInstrumentation()` 让每次 `SaveChangesAsync()` 和 `FirstOrDefaultAsync()` 都自动生成带 `db.*` 语义约定的 span，无需手工创建。
- 演示里刻意做了 3 秒 HTTP 客户端超时而支付服务要跑 3–8 秒，制造「调用方已放弃、被调方还在算」的经典异步失败，两端在 trace 里都能看到。
- ClickStack 把 OTLP 接收、ClickHouse 存储、UI 探索和 SQL 直查打包进一个镜像（示例用 `clickstack-all-in-one:2.21.0`），列式压缩通常有 10–20 倍，十亿级 span 上仍可亚秒级聚合。

## 导读

你盯着一条日志：`Order abc123 failed: error:timeout`。是支付超时？数据库超时？还是网络？单靠日志永远说不清，因为单条日志没有跨服务的因果链。这篇文章用两个可运行的 ASP.NET 服务演示：怎么用最少的 OpenTelemetry 配置把 traces、logs、metrics 三路数据都送到 ClickStack，然后在一个 trace ID 下把 HTTP 调用、应用代码、数据库操作串成一条时间线。读完你能拿到一套可以直接 clone 下来跑的 Docker Compose 脚手架，也能看清上线前必须补的几项（资源属性、批量导出参数、TLS）。

---

你正盯着一条日志：`Order abc123 failed: error:timeout`。是哪个服务超时了？支付？数据库？网络？你打开 ClickStack，点一下 trace ID，立刻看到完整的请求时间线：Order API 等了支付服务 3 秒，而支付服务在被杀连接时还在跑风控检查。两下点击，根因确定。

这就是分布式追踪的威力。在 ASP.NET 里做极少的 OpenTelemetry 配置，你就能从孤立的日志行，走到 ClickStack 中完整的跨服务执行视图，精确看到时间花在哪、在哪个服务边界上出的问题。

本文里，我们会构建两个用 OpenTelemetry 埋点的 ASP.NET 服务，把数据持久化到 SQLite，并把 traces、logs 和 metrics 送到 [ClickStack](https://clickhouse.com/clickstack)。

## 我们要构建什么 {#what-were-building}

![](https://clickhouse.com/uploads/Real_time_Analytical_Database_Selection_185fe79762.png)

ClickStack 是一个面向 OpenTelemetry 的开源一体化可观测性栈。它接收标准 OTel 数据，存进 ClickHouse，让你在 UI 里探索，同时仍然给你直接 SQL 访问底层遥测数据的能力。

本文中，我们会构建两个互相通信、并把数据持久化到 SQLite 的 ASP.NET 服务：

- **Order API**：接收订单、校验库存、调用 Payment Service、把完成的订单写入 SQLite
- **Payment Service**：用可配置的失败模式模拟支付处理，把支付结果写入 SQLite

两个服务都用 OpenTelemetry 埋点，并通过 OTLP/gRPC 把三种信号（traces、logs、metrics）导出到 ClickStack。我们之所以用 SQLite，只是为了让演示自包含，同时仍然展示数据库 span 如何通过 EF Core 埋点自动出现。SQLite 这一层由 EF Core instrumentation 包自动埋点，也就是说数据库操作零手工创建 span 就会出现在 ClickStack 里。

一次订单的流程：

1. 客户端向 Order API 发 POST
2. Order API 校验库存（产品目录在 SQLite 中）
3. Order API 通过 HTTP 调用 Payment Service
4. Payment Service 跑风控检查、处理扣款、把结果写入 SQLite
5. Order API 收到支付结果，然后把订单写入 SQLite

做完之后，我们就能用 ClickStack 跟踪一次请求穿越多个服务和多次数据库调用：Order API 校验请求，一次 HTTP 调用跨进 Payment Service 做风控与扣款，两侧都有数据库写入，全部嵌套在同一个 trace ID 之下。

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image1_960a6270b9.png)

## 为什么选 ClickStack？ {#why-clickstack}

- **与 OpenTelemetry 开箱即用。** ClickStack 自带 OTLP/gRPC 端点。把你的 OTel SDK 指过去，traces、logs、metrics 就开始流入。不需要自定义 exporter、不需要建 schema、不需要维护中间管道。
- **底层是 ClickHouse。** ClickHouse 是面向大规模数据实时分析的开源列式数据库。所有遥测数据都落在 ClickHouse 表里，这意味着列式压缩（通常 10–20 倍）、十亿级 span 上的亚秒级分析查询，以及通过倒排索引实现的[全文检索](https://clickhouse.com/blog/full-text-search-ga-release)。你得到的是真正数据库的能力，而不是一个用途受限的查询语言。而这一切的成本只是传统可观测性方案的一小部分。
- **信号互相关联。** 因为 ClickStack 同时接收 traces、logs 和 metrics，它能自动把它们连起来：点一条日志跳到它的父 trace，查看某个 trace 时间窗口内的日志，或者从 metrics 里的延迟尖峰下钻到引发它的那些 span。
- **一切都能用 SQL 访问。** 你的遥测存在标准 ClickHouse 表里。可以直接用 SQL 查询，可以建 [materialized view](https://clickhouse.com/docs/use-cases/observability/clickstack/materialized_views) 做实时聚合，也可以在自带 UI 之外接入 [Grafana](https://clickhouse.com/docs/integrations/grafana) 之类的工具。

与 ElasticSearch 相比，[ClickHouse 在贴近真实的基准测试中压缩率约好 5 倍、查询快 4 倍以上](https://clickhouse.com/blog/elasticsearch-log-analytics-clickhouse)。[Trip.com 从 Elasticsearch 迁到 ClickHouse](https://clickhouse.com/blog/how-trip.com-migrated-from-elasticsearch-and-built-a-50pb-logging-solution-with-clickhouse)，在同等硬件上建起了 50 PB 的日志平台，数据容量是原来的 4 倍。

## 搭起基础设施 {#setting-up-the-infrastructure}

整个栈跑在 Docker Compose 里。ClickStack 负责可观测性这一侧的全部工作：镜像里打包了用于存储的 ClickHouse、用于摄入的 OTLP/gRPC collector，以及用于探索的可观测性 UI。

```yaml
services:
  clickstack:
    image: docker.io/clickhouse/clickstack-all-in-one:2.21.0
    ports:
      - "8080:8080"   # ClickStack UI
      - "18123:8123"  # ClickHouse HTTP (Play UI)
    volumes:
      - ./clickstack/entry.sh:/etc/local/entry.sh:ro
      - clickhouse_data:/var/lib/clickhouse
      - clickhouse_logs:/var/log/clickhouse-server
    healthcheck:
      test: ["CMD-SHELL", "wget -qO /dev/null http://127.0.0.1:8123/ping || exit 1"]
      interval: 5s
      timeout: 3s
      retries: 10
      start_period: 10s
```

然后加上我们的两个 ASP 服务——它们依赖 ClickStack 健康后才启动——以及一个 `seed-data` 容器，等一切就绪后自动产生流量：

```yaml
  order-api:
    build:
      context: .
      dockerfile: src/OrderApi/Dockerfile
    ports:
      - "5000:8080"
    environment:
      - ASPNETCORE_ENVIRONMENT=Development
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://clickstack:4317
      - PaymentService__BaseUrl=http://payment-service:8080
    depends_on:
      clickstack:
        condition: service_healthy
```

那个 `OTEL_EXPORTER_OTLP_ENDPOINT` 环境变量就是 OTel SDK 需要的全部信息——它靠这个知道数据发往哪里。ClickStack 默认在 4317 端口暴露 OTLP/gRPC 接收端。

启动一切：

```bash
docker compose up -d
```

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image2_909489b9cd.png)

## 构建 Payment Service 与 Order API {#building-the-payment-service-and-order-api}

### OpenTelemetry 配置 {#opentelemetry-setup}

`Program.cs` 里的 OTel 配置同时设置 traces、metrics 和 logs：

```csharp
builder.Services.AddOpenTelemetry()
    .ConfigureResource(resource => resource.AddService(DiagnosticConfig.ServiceName))
    .WithTracing(tracing => tracing
        .AddAspNetCoreInstrumentation()
        .AddHttpClientInstrumentation()
        .AddEntityFrameworkCoreInstrumentation()
        .AddSource(DiagnosticConfig.ActivitySourceName)
        .AddOtlpExporter())
    .WithMetrics(metrics => metrics
        .AddAspNetCoreInstrumentation()
        .AddHttpClientInstrumentation()
        .AddMeter(DiagnosticConfig.MeterName)
        .AddOtlpExporter());

builder.Logging.AddOpenTelemetry(options =>
{
    options.IncludeFormattedMessage = true;
    options.IncludeScopes = true;
    options.AddOtlpExporter();
});
```

几点值得注意：

- **三个 instrumentation 库**覆盖了常见场景：`AddAspNetCoreInstrumentation()` 捕获进来的 HTTP 请求，`AddHttpClientInstrumentation()` 捕获出去的 HTTP 调用，`AddEntityFrameworkCoreInstrumentation()` 捕获数据库操作。
- `ConfigureResource(resource => resource.AddService(DiagnosticConfig.ServiceName))`：这就是我们的服务名在 ClickStack 中的来源。
- **`AddSource(DiagnosticConfig.ActivitySourceName)`** 告诉 tracer 去监听我们自定义的 span（下面会细讲）。
- **`AddOtlpExporter()`** 在每种信号上分别启用，通过 OTLP/gRPC 把数据发给 `OTEL_EXPORTER_OTLP_ENDPOINT` 指向的地址（本例中是 ClickStack）。
- **日志**通过 `builder.Logging.AddOpenTelemetry()` 单独配置。`IncludeFormattedMessage` 和 `IncludeScopes` 两个选项确保日志消息可读、并带上 scope 上下文。

### 自定义 span 与指标 {#custom-spans-and-metrics}

`DiagnosticConfig` 类把所有遥测定义集中在一处：

```csharp
public static class DiagnosticConfig
{
    public const string ServiceName = "payment-service";
    public const string ActivitySourceName = "PaymentService.Payments";
    public const string MeterName = "PaymentService.Metrics";

    public static readonly ActivitySource ActivitySource = new(ActivitySourceName);
    public static readonly Meter Meter = new(MeterName);

    public static readonly Counter<long> PaymentsProcessed = Meter.CreateCounter<long>(
        "payments.processed",
        description: "Number of payments processed");

    public static readonly Histogram<double> FraudCheckDuration = Meter.CreateHistogram<double>(
        "fraud_check.duration",
        unit: "ms",
        description: "Duration of fraud check processing");
}
```

在 .NET 中，OpenTelemetry 建立在 `System.Diagnostics` 之上，所以 `ActivitySource` 和 `Meter` 就是用来创建 span 和 metric 的原生原语。

实际用起来是这样的：`PaymentProcessor` 类为每个处理步骤创建子 span：

```csharp
public async Task<PaymentResult> ProcessPaymentAsync(PaymentRequest request)
{
    var paymentId = Guid.NewGuid().ToString("N")[..12];

		// Start Activity for trace and enrich it with tags
    using var activity = DiagnosticConfig.ActivitySource.StartActivity("process-payment");
    activity?.SetTag("payment.id", paymentId);
    activity?.SetTag("payment.order_id", request.OrderId);
    activity?.SetTag("payment.amount", request.Amount);

    // Step 1: Fraud check (creates its own child span)
    var fraudScore = await RunFraudCheckAsync(paymentId, request);

    // Step 2: Determine outcome based on configured rates
    var outcome = DetermineOutcome();

    // Step 3: Process the charge (creates its own child span)
    var result = await ProcessChargeAsync(paymentId, request, outcome, fraudScore);

    // Persist to SQLite (auto-instrumented by EF Core)
    await using var db = await _dbFactory.CreateDbContextAsync();
    db.Payments.Add(result);
    await db.SaveChangesAsync();

    // Record metrics
    DiagnosticConfig.PaymentsProcessed.Add(1,
        new KeyValuePair<string, object?>("status", result.Status),
        new KeyValuePair<string, object?>("payment_method", request.PaymentMethod));

    return result;
}
```

风控检查的 span 在评分可疑时会附带一个 event。所有这些都会出现在 ClickStack 的 trace 瀑布图里：

```csharp
private async Task<int> RunFraudCheckAsync(string paymentId, PaymentRequest request)
{
    using var activity = DiagnosticConfig.ActivitySource.StartActivity("fraud-check");
    var sw = Stopwatch.StartNew();

    // Simulate fraud check latency (10-50ms)
    var delay = Random.Shared.Next(10, 51);
    await Task.Delay(delay);

    var fraudScore = Random.Shared.Next(0, 101);
    activity?.SetTag("fraud.score", fraudScore);
    activity?.SetTag("fraud.delay_ms", delay);

    if (fraudScore > 70)
    {
        activity?.AddEvent(new ActivityEvent("suspicious-activity", tags: new ActivityTagsCollection
        {
            { "fraud.score", fraudScore },
            { "payment.amount", request.Amount },
        }));
    }

    sw.Stop();
    DiagnosticConfig.FraudCheckDuration.Record(sw.Elapsed.TotalMilliseconds);

    return fraudScore;
}
```

### 可配置的失败模式 {#configurable-failure-modes}

Payment Service 不是无脑放行一切；它模拟真实的失败模式，好让演示里有足够多样的日志和 trace（各个比率在 `PaymentConfiguration.cs` 里配置）。

超时这个场景对追踪特别有意思：Payment Service 会睡 3–8 秒，而 Order API 的 HTTP 客户端超时是 3 秒。这就制造了一个场景——Order API 拿到 `TaskCanceledException`，而 Payment Service 还在开心地处理。这两侧都会出现在 ClickStack 的 trace 里。

### 跨服务的分布式追踪 {#distributed-tracing-across-services}

当 Order API 调用 Payment Service 时，trace 上下文会通过 HTTP 头自动传播。这是因为 `AddHttpClientInstrumentation()` 在出站请求里注入 `traceparent` 头，而 Payment Service 侧的 `AddAspNetCoreInstrumentation()` 把它们提取出来。不需要手工关联。

`OrderService` 为订单处理的每个步骤创建 span，做法与上面支付服务一致。最终得到的 trace 瀑布图展示了完整旅程：`place-order` → `validate-order` → `call-payment-service` → `HTTP POST /payments` →（Payment Service 的各 span）→ `SaveChanges`（EF Core/SQLite）。

{{< figure src="/images/posts/clickhouse/blog-0629-logging-metrics-distributed-tracing-dotnet-otel-clickstack/01-flow.svg" caption="一次下单的三段式链路：Order API 通过 HTTP 调用 Payment Service（traceparent 头携带上下文），两侧各自写 SQLite，三种信号统一经 OTLP/gRPC 送入 ClickStack。" >}}

## SQLite 与 Entity Framework Core 的数据层 {#database-layer-with-sqlite-and-entity-framework-core}

两个服务都用 Entity Framework Core 把数据持久化到 SQLite。

### 自动埋点的数据库 span {#auto-instrumented-database-spans}

`OpenTelemetry.Instrumentation.EntityFrameworkCore` 包挂到 EF Core 内部的 `DiagnosticSource` 事件上。每一次 `SaveChangesAsync()`、`FirstOrDefaultAsync()` 以及其他 EF Core 操作都会自动生成符合 [OTel 数据库语义约定](https://opentelemetry.io/docs/specs/semconv/database/database-spans/)的 span。启用它只需要在启动配置里加一行：

```csharp
.WithTracing(tracing => tracing
    .AddAspNetCoreInstrumentation()
    .AddHttpClientInstrumentation()
    .AddEntityFrameworkCoreInstrumentation()  // <-- instruments database calls
    .AddSource(DiagnosticConfig.ActivitySourceName)
    .AddOtlpExporter())
```

## 生成测试流量 {#generating-test-traffic}

Order API 带一个 `/generate-traffic` 端点来产生真实感的负载，Docker Compose 里的 `seed-data` 容器会在启动时自动调用它。想在库里多一些数据，直接跑：

```bash
curl -X POST http://localhost:5000/generate-traffic
```

## 在 ClickStack 里探索遥测数据 {#exploring-telemetry-in-clickstack}

流量跑起来后，打开 `http://localhost:8080`。

因为 OTel pipeline 把三种信号都送到了 ClickStack，你能得到仅靠日志无法实现的能力：自动发现的服务拓扑图、分布式 trace 瀑布图、日志与 trace 互相关联的视图，以及数据库操作的分解。ClickStack UI 提供了简单的探索方式：可以搜索各类信号、过滤、用日志聚类把相似模式归组以加速根因分析。ClickStack 还通过 ClickHouse 极快的倒排索引支持[全文检索](https://clickhouse.com/blog/full-text-search-ga-release)，近期版本更是把[文本索引支持](https://clickhouse.com/blog/whats-new-in-clickstack-january-2026#supporting-text-indices)直接加进了 ClickStack UI。

### 分布式 traces 与 logs {#distributed-traces-and-logs}

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image3_7db5a5a6b9.png)

一次成功订单的 trace 展示了完整瀑布：

1. `place-order`（Order API）
2. `validate-order`（Order API）
3. `call-payment-service`（Order API）
4. `HTTP POST /payments`（由 `HttpClientInstrumentation` 自动埋点）
5. `process-payment`（Payment Service）
6. `fraud-check`（Payment Service）
7. `process-charge`（Payment Service）
8. 两侧的 EF Core `SaveChanges` span（自动埋点）

你可以下钻到瀑布图里的任意 span 或日志，查看它们的全部属性。

### 定位错误 {#tracking-down-errors}

ClickStack 里的 Event pattern 能把相似消息自动聚类，帮你快速识别错误模式。这样你只需检查少量分组，而不必翻几百万条消息。

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image4_d50ce7210a.png)

点进一个分组可以看到各条消息：

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image5_95764f6adb.png)

再点其中任意一条，就能看到消息属性、trace 瀑布图、日志上下文，以及相关服务的拓扑图。

**日志到 trace 的关联**

在被追踪的请求期间发出的每条日志，都会自动携带 trace ID 和 span ID。在 ClickStack 里，点任意一行日志即可直接跳到父 trace，无需手工关联。OTel 的日志导出器会自动处理这件事。

反过来也成立：当你在看一个 trace 时，ClickStack 会自动把这个 trace 执行期间产生的日志呈现出来。而由于我们的数据库调用也做了埋点，瀑布图里同样能看到每一次数据库操作。这意味着你不必再手工搜索与某个 trace ID 匹配的日志——它们就在上下文里。这种自动关联是 OTel + ClickStack 管道最大的优势之一：你不用写任何手工管道就能拿到全貌。

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image6_5ae8ddf1bb.png)

### 指标 {#metrics}

你可以在 ClickStack 里基于指标构建自定义仪表盘。演示自带一个预置仪表盘，用于监控我们的订单处理服务，并提供到 warning 与 error 日志的便捷入口。

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image7_c3dfddfd85.png)

你也可以基于这些指标定义告警。ClickStack 支持与 Slack、PagerDuty 或通用 webhook 的[告警集成](https://clickhouse.com/docs/use-cases/observability/clickstack/alerts)。

### 内置仪表盘 {#built-in-dashboards}

ClickStack 还开箱带了一批仪表盘，可用于监控 ClickHouse 本身、展示服务（自动发现）与数据库调用最相关的指标，以及探索 Kubernetes 事件。

服务仪表盘突出显示你的热门端点、延迟和错误。这里的数据可以用 SQL 或 Lucene 过滤。服务拓扑图也会从分布式 trace 中自动发现 `order-api` 与 `payment-service` 之间的关系，不需要手工配置。

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image8_11e73e4068.png)

最后，database 标签页展示我们服务中文数据库操作的统计。因为我们用了 EF Core 自动埋点，每次查询和保存操作都会被捕获，并带上标准的 `db.*` 属性。操作延迟、吞吐和错误率一目了然。

![](https://clickhouse.com/uploads/dotnet_otel_clickstack_jun2026_image9_aac1cc77fe.png)

## 生产环境注意事项 {#production-considerations}

这个演示优先考虑简单与清晰。要为大规模生产负载优化 ClickStack，请参阅 [ClickStack 性能调优](https://clickhouse.com/docs/use-cases/observability/clickstack/performance_tuning)文档。以下是你会想补上的几件事：

- **资源属性**：加上 `deployment.environment`、`service.version` 和 `service.instance.id`，便于在生产中过滤数据。在 Kubernetes 里，[OTel Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/) 或 `OTEL_RESOURCE_ATTRIBUTES` 环境变量可以自动注入 `k8s.namespace.name`、`k8s.pod.name`、`k8s.deployment.name` 等集群元数据。ClickStack 的[默认表结构](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schemas)已经把这类 Kubernetes 属性物化成专用列以加速过滤，你只需确保它们出现在 OTel resource 里。
- **批量导出器调参**：默认的批量导出设置（512 条一批、5 秒导出间隔）是合理的，但你可能需要根据吞吐量调整。
- **安全**：为 OTLP 端点启用 TLS 并加认证头。ClickStack 支持用 API key 做 OTLP 摄入。
- **materialized view**：随着数据量增长，ClickStack 可以自动利用[增量 materialized view](https://clickhouse.com/docs/use-cases/observability/clickstack/materialized_views) 来加速仪表盘与告警。你定义一个在写入时预聚合的视图（例如每服务每分钟的平均请求时长），ClickStack 会对匹配的可视化透明地使用它，仪表盘不用改。
- **告警**：在保存的搜索（如错误率尖峰）或仪表盘图表（如 p99 延迟越过阈值）上设置[告警](https://clickhouse.com/docs/use-cases/observability/clickstack/alerts)。ClickStack 按固定间隔评估并通 Slack、PagerDuty 或通用 webhook 通知。

## 结语 {#conclusion}

在 ASP.NET 里做少量 OpenTelemetry 配置，我们就能从一条超时日志行，走到对「实际发生了什么」的完整跨服务视图——涵盖 HTTP 调用、应用代码和数据库操作。不用再猜哪个服务挂了、也不用拼接日志，我们可以顺着一次请求端到端地看：时间花在哪、错误发生在哪、产生了哪些日志、涉及哪些数据库调用。

ClickStack 让这一切变得直接：接收标准 OpenTelemetry 数据、自动关联所有信号、把一切存在 ClickHouse 里。你得到一个快速灵活的后端，一个用于探索的 UI，以及在需要深入时的 SQL 访问能力。

把演示 clone 下来，跑 `docker compose up -d`，自己试一遍：制造几次失败，打开一个 trace，跟着请求走。

> 💡 **译注**：这套方案真正的价值不在「多了几个 span」，而在**信号之间的关联是免费的**。传统做法里，日志、指标、trace 各存各的库，靠时间戳手工对齐；而 OTel 的日志导出器会把当前 `TraceId`/`SpanId` 写进每条日志，于是「从日志跳 trace、从 trace 回看日志」变成两次点击。反过来，如果埋点时丢掉了 `Activity.Current`（比如在后台线程或队列消费侧没有正确传递 context），这条链路就会断——这也是生产上最常见的踩坑点。另一个要留意的是 `Order API 3 秒超时 vs Payment Service 3–8 秒处理`这个设计：它会让**一次业务操作产生两条看似矛盾的事实**（调用方记失败、被调方记成功），只有把合成一个 trace 看，才能判断钱到底扣没扣。

## 资源 {#resources}

- [演示源码](https://www.github.com/ClickHouse/dotnet-otel-clickstack-demo)
- [ClickStack 文档](https://clickhouse.com/docs/en/observability)
- [ClickStack 性能调优](https://clickhouse.com/docs/use-cases/observability/clickstack/performance_tuning)
- [ClickHouse 全文检索现已 GA](https://clickhouse.com/blog/full-text-search-ga-release)
- [OpenTelemetry .NET 文档](https://opentelemetry.io/docs/languages/dotnet/)
- [OTel 数据库语义约定](https://opentelemetry.io/docs/specs/semconv/database/database-spans/)

---

## 今天就开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-801-get-started-today-sign-up&utm_blogctaid=801)

## 总结

- **三种信号一次配置**：`WithTracing` / `WithMetrics` / `builder.Logging.AddOpenTelemetry` 三处各加一个 `AddOtlpExporter()`，全部指向同一个 `OTEL_EXPORTER_OTLP_ENDPOINT`，没有中间管道要维护。
- **能自动的别手写**：AspNetCore、HttpClient、EF Core 三个 instrumentation 包覆盖了「进出 HTTP + 数据库」这三类最常见的操作，跨服务上下文传播也是靠它们注入 `traceparent` 完成的。
- **自定义 span 只需要一个 `ActivitySource`**：定义常量名字、`AddSource()` 注册、`StartActivity()` 起 span，再用 `SetTag` 补业务属性、`AddEvent` 记可疑事件。
- **值得照着复刻的超时设计**：支付侧跑 3–8 秒、调用方 3 秒超时，能稳定产出「调用方失败、被调方成功」这类最难排查的跨服务不一致，正好检验 trace 关联是否真的有效。
- **上生产前必补的五项**：`deployment.environment`/`service.version` 等资源属性、批量导出参数按吞吐调优、OTLP 端点的 TLS 与认证、用增量 materialized view 预聚合、以及在保存搜索或图表上配告警。
