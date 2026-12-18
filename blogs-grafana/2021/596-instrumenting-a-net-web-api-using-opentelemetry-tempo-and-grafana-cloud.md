# 用 OpenTelemetry、Tempo 和 Grafana Cloud 给 .NET Web API 做埋点

> 原文标题：Instrumenting a .NET web API using OpenTelemetry, Tempo, and Grafana Cloud
> 原文链接：https://grafana.com/blog/instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud/
> 发布日期：2021-02-12

---

## 核心要点

- 三个 NuGet 包（`OpenTelemetry.Extensions.Hosting`、`OpenTelemetry.Instrumentation.AspNetCore`、`OpenTelemetry.Exporter.Console`，版本均为 `1.0.0-rc1.1`）加上 `Startup.cs` 里的几行配置，就能让每个 HTTP 请求生成一条带完整 `http.*` 标签的 span。
- 把 exporter 从 Console 换成 OTLP 并指向 `grafana-agent:55680`，再由本地 Grafana Agent 用 `basic_auth` 转发到 `tempo-us-central1.grafana.net:443`，应用侧因此不需要持有任何 Grafana Cloud 凭证。
- 日志用 Loki 的 Docker driver 直接推到 `logs-prod-us-central1.grafana.net/api/prom/push`，LogQL 只需 `{compose_service="app"}` 一条选择器就能定位。
- 「日志跳 trace」不靠 SDK 自动注入，而是靠 Loki 的派生字段把日志里的 `traceID=…` 正则提取出来，再把 Internal Link 指向 Tempo 数据源。
- `Activity.Id` 的第二段就是 trace ID；这是把控制台输出与 Tempo 查询对上号的唯一线索。

## 导读

这篇是一次端到端的实操：一个 .NET 5.0 Web API 如何在不接入任何商业 APM SDK 的前提下，把 trace 交给 Tempo、把日志交给 Loki，再在 Grafana 里让两者互相跳转。结论是整条链路只需要 OpenTelemetry 官方的 .NET 库加一个本地 Grafana Agent——应用本身不认识 Grafana Cloud，凭证全部留在 Agent 的配置文件里。读完你能拿到可直接照抄的 `Startup.cs`、`docker-compose.yaml` 与 `agent-config.yaml`，也会明白「日志跳 trace」那一步为什么必须自己在日志里打出 trace ID。

---

[OpenTelemetry](https://opentelemetry.io) 是一个 CNCF 项目，为多种语言和工具提供统一的可观测性（日志、指标和 trace）标准。

今天我们会看如何用 [OpenTelemetry .NET 库](https://github.com/open-telemetry/opentelemetry-dotnet)给一个 .NET 5.0 Web API 做埋点，把 trace 交给 [Tempo](https://grafana.com/oss/tempo/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)、把日志交给 [Grafana Cloud](https://grafana.com/products/cloud/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text) 里的 [Loki](https://grafana.com/oss/loki/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)。Grafana Cloud [现在有免费套餐了](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)。注册一个账号，跟着做就行！

## 准备工作

先用 dotnet 命令和内置模板创建一个 web API 项目。你已经有项目也没关系，这里的代码和所用的库同时兼容 .NET 3.1 与 5.0。

```bash
mkdir app
cd app
dotnet new webapi
```

这会在当前目录下创建子目录 app，.NET 项目就在里面。运行应用，确认 Swagger UI 在 <http://localhost:5000/swagger> 可用。模板自带一个 API，即 `GET /WeatherForecast`，我们就拿它做实验。

## 链路追踪

有了 web API，现在用 OpenTelemetry 的 nuget 包开始追踪 HTTP 请求。以下版本是写作时的最新版。

```xml
<PackageReference Include="OpenTelemetry.Extensions.Hosting" Version="1.0.0-rc1.1" />
<PackageReference Include="OpenTelemetry.Instrumentation.AspNetCore" Version="1.0.0-rc1.1" />
<PackageReference Include="OpenTelemetry.Exporter.Console" Version="1.0.0-rc1.1" />
```

接着在 `Startup.cs` 里配置 OpenTelemetry：

```csharp
using OpenTelemetry;
using OpenTelemetry.Resources;
using OpenTelemetry.Trace;

…

public void ConfigureServices(IServiceCollection services)
{
    services.AddOpenTelemetryTracing(
        (builder) => builder
                   .SetResourceBuilder(
              ResourceBuilder.CreateDefault().AddService("example-app"))
                    .AddAspNetCoreInstrumentation()
                    .AddConsoleExporter());
    ...
}
```

这段代码做了三件事：

1. 为基本的 AspNet activity 开启追踪，包括所有进入的 http 请求。
2. 把服务名设为 "example-app"，在 trace 里就靠这个名字识别服务。
3. 添加一个 console exporter，把 trace 打到 stdout。

现在调用 `/WeatherForecast` API，在控制台里找下面这样的输出。插桩库会为每个 HTTP 请求创建一条 trace 并打印出来：

```
Activity.Id:          00-024a2e1780a54e4baeae297523e1da85-4c65904b34efe14e-01
Activity.DisplayName: WeatherForecast
Activity.Kind:        Server
Activity.StartTime:   2021-01-22T14:08:20.3891870Z
Activity.Duration:    00:00:00.0609742
Activity.TagObjects:
    http.host: localhost:5000
    http.method: GET
    http.path: /WeatherForecast
    http.url: http://localhost:5000/WeatherForecast
    http.user_agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Safari/605.1.15
    http.route: WeatherForecast
    http.status_code: 200
    otel.status_code: 0
Resource associated with Activity:
    telemetry.sdk.name: opentelemetry
    telemetry.sdk.language: dotnet
    telemetry.sdk.version: 1.0.0.1
    service.name: example-app
    service.instance.id: 1efffa65-727f-4bd7-825c-03bb55c0e90b
```

> 💡 **译注**：.NET 没有自己的 span 概念，OpenTelemetry 直接复用了 `System.Diagnostics.Activity`——所以这里看到的 `Activity.Id` 其实就是 W3C traceparent 头的字符串形式：`版本-traceId-spanId-标志位`。这也解释了后文为什么要盯着第二段：它既是 trace ID，也是你在 Tempo 里检索的唯一入参；而 `otel.status_code`、`http.*` 这些标签就是语义约定落到 .NET 上的结果，换语言后标签名不变，后端才可能用同一套查询。

## 把 trace 发送到 Grafana Cloud

把 trace 打到 stdout 是不错的练习，但现在该把它们上传到 Grafana Cloud，在 Tempo 里看了。

做法是在本地运行 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)，并把应用改成把 trace 发给它。为了让整个流程对所有人都可复现，这篇演练用 docker-compose 跑起所有东西，包括上面创建的 .NET 项目。

在 /app 的父目录下创建 `docker-compose.yaml`，内容如下。它会从 /app 目录构建并运行 .NET 项目，仍然托管在 <http://localhost:5000>。

```yaml
version: "3"
services:
    app:
        image: mcr.microsoft.com/dotnet/sdk:5.0
        command: bash -c "dotnet restore && dotnet build && dotnet run  --urls http://+:5000"
        working_dir: /app
        volumes:
            - ./app:/app
        ports:
            - "5000:5000"

    grafana-agent:
        image: grafana/agent:latest
        command: "-config.file=/etc/agent-config.yaml"
        volumes:
            - ./agent-config.yaml:/etc/agent-config.yaml
```

接着创建 `agent-config.yaml`，也就是 Grafana Agent 的配置文件（上面以 volume 方式挂载进去的那个）。它开启 OpenTelemetryProtocol（OTLP）的 gRPC 监听，凭证下一步再填。

```yaml
tempo:
    configs:
        - name: default
          push_config:
              endpoint: tempo-us-central1.grafana.net:443
              basic_auth:
                  username: <Your Grafana.com Tempo username>
                  password: <Your Grafana.com API key>

          receivers:
              otlp:
                  protocols:
                      grpc:
```

你的 Grafana Cloud Tempo 凭证可以在 My Account 页面找到：选择对应的 stack，然后点 Send Traces 查看 username。API Keys 在 Security -> API Keys 里管理。把这些值填进 `agent-config.yaml`。

![trace 链路：.NET 5 应用把 span 以 OTLP gRPC 推到本地 Grafana Agent 的 :55680，Agent 再带 basic_auth 转发到 Grafana Cloud 的 Tempo。](/images/posts/grafana/596-instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud/01-trace-path.svg)

最后，更新应用，用 OTLP 把 trace 导出到 Grafana Agent。

1. 往项目里加下面两个包。这里手动固定 `Grpc.Core` 的版本，是为了确保带上[针对 .NET 5.0 的近期修复](https://github.com/grpc/grpc/issues/24153)：

```xml
<PackageReference Include="OpenTelemetry.Exporter.OpenTelemetryProtocol" Version="1.0.0-rc1.1" />
<PackageReference Include="Grpc.Core" Version="2.34.0" />
```

2. 在 `Startup.cs` 里加上新的 exporter，指向 Grafana Agent：

```csharp
        services.AddOpenTelemetryTracing(
            (builder) => builder
                .SetResourceBuilder(
                      ResourceBuilder.CreateDefault().AddService("example-app"))
                .AddAspNetCoreInstrumentation()
                .AddConsoleExporter()
                .AddOtlpExporter(opt =>
                {
                    opt.Endpoint = "grafana-agent:55680";
                }));
```

用 `docker-compose up` 跑起所有服务，再调一次 `/WeatherForecast` API。因为 console exporter 还留着，我们可以从输出里拿到 trace ID，然后去 Grafana Cloud 里查看。

找 [Activity.Id](http://Activity.Id) 的第二段，那就是 trace ID。

```
app_1            | Activity.Id:          00-a9164cf669d52a4eb6a689f8a5db8370-34d824b7bcde6546-01
app_1            | Activity.DisplayName: WeatherForecast
app_1            | Activity.Kind:        Server
app_1            | Activity.StartTime:   2021-01-22T15:44:09.8240910Z
app_1            | Activity.Duration:    00:00:00.1302539
```

登录你的 Grafana Cloud Stack（.grafana.net）并进入 Explore，选择 Tempo 数据源，粘贴 trace ID。现在我们就在 Tempo 里看 trace 了！

## 把日志发送到 Grafana Cloud

接下来用 [Loki log driver](https://grafana.com/docs/loki/latest/clients/docker-driver/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)把应用日志发到 Grafana Cloud，并调整应用的日志输出，好让我们能快速从日志跳到 trace。

**注意：** Loki driver 对本地 Docker 工作负载和某些架构非常有用。但如果是在 Kubernetes 里跑生产负载，建议改用 [Promtail](https://grafana.com/docs/loki/latest/clients/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text#promtail)。

用下面的命令安装 log driver：

```bash
docker plugin install grafana/loki-docker-driver:latest --alias loki --grant-all-permissions
```

更新 `docker-compose.yaml`，改用 Loki driver，并填入 Grafana Cloud 上的 Loki username、API key 与 URL。Loki 的 username 与 URL 的查看方式和 Tempo 类似：进入 My Account，选择 stack，然后点 Send Logs。

```yaml
app:
    image: mcr.microsoft.com/dotnet/sdk:5.0
    command: bash -c "dotnet restore && dotnet build && dotnet run  --urls http://+:5000"
    working_dir: /app
    volumes:
        - ./app:/app
    ports:
        - "5000:5000"
    logging:
        driver: loki
        options:
            loki-url: https://<username>:<api-key>@logs-prod-us-central1.grafana.net/api/prom/push
```

现在可以在 Grafana Cloud 的 .grafana.net -> Explore 里查看应用日志了。用下面这条 LogQL 查询找出应用的日志消息：

```
{compose_service="app"}
```

## 关联日志与 trace

好，现在 trace 与日志都在发往 Grafana Cloud 了，用 Loki 的[派生字段](https://grafana.com/blog/2020/05/22/new-in-grafana-7.0-trace-viewer-and-integrations-with-jaeger-and-zipkin/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)功能把它们连起来。

首先，把应用的日志输出改成以 "traceID=…" 的格式打印 trace ID。

1. 在 `Startup.cs` 里删掉 console exporter，我们已经不需要它了。
2. 在 `WeatherForecastController.cs` 里更新 API handler，打印 trace ID。`Tracer.CurentSpan` 是一个静态属性，永远指向当前正在进行的 span。

```csharp
    using OpenTelemetry.Trace;

    ...

    [HttpGet]
            public IEnumerable<WeatherForecast> Get()
            {
                Console.WriteLine($"Getting weather forecast traceID={Tracer.CurrentSpan.Context.TraceId.ToHexString()}");

    ...
```

日志输出会像这样：

`Getting weather forecast traceID=b0ed5093e99b514b912dbd213436b518`

接着在 Grafana Cloud 里创建 Loki 派生字段。正是这个派生字段，把日志里的 "traceID=…" 片段变成一个可点击的链接，从而并排查看日志与 trace。细节见上面链接的博文，这里为了清晰再重复一遍步骤：

1. 浏览 .grafana.net，进入 Settings -> Data Sources，配置你的 Loki 数据源。
2. 在配置页靠下的位置，添加一个新的派生字段，属性如下：

   1. Name: traceID
   2. Regex: traceID=(+)
   3. Query: `${__value.raw}`
   4. Internal Link: Yes，并指向你的 Tempo 数据源，也就是上面查看 trace 用的那个数据源。

![日志跳 trace：Loki 查询结果里的 traceID 被派生字段用正则提取出来，渲染成指向 Tempo 数据源的可点击链接。](/images/posts/grafana/596-instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud/02-log-trace-link.svg)

最后再看一次日志。展开一条日志行，现在它带了一个可点击链接，能快速从日志跳到 trace 并排查看！

## 收尾

这里我们快速走了一遍：如何用新的 OpenTelemetry .NET 库和 Grafana Agent，把一个 .NET Web API 的日志与 trace 发送到 Grafana Cloud。全部示例代码和文件都在[这个仓库里](https://github.com/mdisibio/tempo-otel-dotnet-example)。本次演练用的是 .NET 5.0，但很容易适配到 .NET 3.1。

想进一步了解 Tempo，可以点播观看[「Getting started with tracing and Grafana Tempo」网络研讨会](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)* *是开始观察指标、日志、trace 与 dashboard 最省事的方式，我们* *[刚刚发布了新的 Grafana Cloud 免费与付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=instrumenting-a-net-web-api-using-opentelemetry-tempo-and-grafana-cloud&plcmt=in-text)* *，适配所有使用场景——* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)**！*

---

## 总结

- **应用侧只做一件事：把 OTLP 打出去**。`AddOtlpExporter` 指向 `grafana-agent:55680` 后，云端地址与 API key 全部收敛在 Agent 的 `agent-config.yaml` 里，换后端不用重新发布应用。
- **trace 与日志走的是两条独立通道**。span 走 OTLP → Agent → Tempo，日志走 Docker logging driver → Loki，彼此不依赖；所以任何一条先打通都能独立出效果。
- **「日志跳 trace」需要自己建立关联**。SDK 不会把 trace ID 注入日志，得手动 `Console.WriteLine("traceID=…")`，再靠 Loki 派生字段做正则提取 + Internal Link，这也是日志方案落地时最容易被漏掉的一步。
- **注意 `Activity.Id` 的解析**。`00-<traceId>-<spanId>-01` 中第二段才是 trace ID，这是控制台输出与 Tempo 查询之间唯一的桥。
- **生产环境别照抄 Docker driver**。原文已经点明它在 Kubernetes 生产负载下应换成 Promtail；Docker logging driver 只适合本地或特定架构。
- 一句话：OpenTelemetry 负责产出，Grafana Agent 负责转发与鉴权，Tempo 与 Loki 负责存，三者靠 trace ID 串起来。
