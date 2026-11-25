# 如何使用 OpenTelemetry Collector 与 Grafana Cloud 观测 AWS Lambda 函数

> 原文标题：How to observe AWS Lambda functions using the OpenTelemetry Collector and Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-observe-aws-lambda-functions-using-the-opentelemetry-collector-and-grafana-cloud/
> 发布日期：2025-02-19

---


## 核心要点

- 通过 S3 或 HTTP 使用远程配置文件会增加冷启动时长，因为需要额外发起请求；而把配置打包会增加在多 Lambda 场景下统一管理配置的开销
- 它可以通过配置文件配置，配置文件可托管在 Amazon S3 存储桶或任意 HTTP 服务器上
- Lambda 扩展层（extension layer）允许你在代码旁边运行任意进程，共享执行运行时并提供额外服务
- 你只为实际执行时间付费，也不再需要一台服务器等待进来的请求
- 该 Collector 构建经过裁剪，只提供 Lambda 场景下必要的组件

## 导读

通过 S3 或 HTTP 使用远程配置文件会增加冷启动时长，因为需要额外发起请求；而把配置打包会增加在多 Lambda 场景下统一管理配置的开销；它可以通过配置文件配置，配置文件可托管在 Amazon S3 存储桶或任意 HTTP 服务器上；Lambda 扩展层（extension layer）允许你在代码旁边运行任意进程，共享执行运行时并提供额外服务。全文分 3 个小节展开。

---

> *注：本文的一个版本最初发布在* *[OpenTelemetry 博客](https://opentelemetry.io/blog/2025/observing-lambdas/)**上。*

从现代应用中获取遥测数据非常直接——至少本该如此。你配置一个 Collector，让它从应用接收数据，或者向应用索取各种计数器的最新状态。这事每分钟发生一次，早一秒晚一秒也没人在意。

但如果应用存活时间很短呢？如果等待数据被采集的每一秒都要计费呢？那你多半在想函数即服务（FaaS）环境，最著名的就是 AWS Lambda。

> 💡 **译注**：FaaS（Function as a Service）把函数作为部署单元，平台按调用次数与执行时长计费，函数返回后执行环境被冻结。这与常驻进程模型的根本差异，正是本文所有采集方案设计的出发点。

从 Lambda 函数采集遥测数据有一些独特的挑战，但有工具可以帮忙。本文中，我会展示如何使用 [opentelemetry-lambda](https://github.com/open-telemetry/opentelemetry-lambda/blob/main/collector/README.md) 扩展层高效、低成本地采集数据——以及如何在不改动任何代码的前提下把它与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 配合使用！

## 观测 Lambda 函数有哪些挑战？

在 Lambda 的执行模型中，函数被直接调用，之后环境被冻结。你只为实际执行时间付费，也不再需要一台服务器等待进来的请求。（这也是 *serverless* 一词的来源。）

让函数一直存活到指标被采集，基本不可行。即便你愿意为此付费，不同调用之间也处于完全独立的上下文，并不必然知道同时发生的其他执行。

你可能会说："我在执行结束前把所有数据推出去就行了，没问题！"但这同样不能解决问题。你依然要为发送数据所花的时间付费——而在大量调用的情况下，这会累积起来。

但还有另一种方式！Lambda 扩展层（extension layer）允许你在代码旁边运行任意进程，共享执行运行时并提供额外服务。使用 opentelemetry-lambda 扩展层，你就有了一个本地端点可以接收数据，而它负责跟踪 Lambda 生命周期，并确保你的遥测数据抵达存储层。

## opentelemetry-lambda 扩展层如何工作？

当你的函数第一次被调用时，扩展层启动一个 OpenTelemetry Collector 实例。该 Collector 构建经过裁剪，只提供 Lambda 场景下必要的组件。它向 Lambda 的 [extension API](https://docs.aws.amazon.com/lambda/latest/dg/runtimes-extensions-api.html) 与 [telemetry API](https://docs.aws.amazon.com/lambda/latest/dg/telemetry-api.html) 注册。这样，当你的函数被执行、输出一行日志，或执行上下文即将被关闭时，它都能收到通知。

### 魔法发生的地方

到目前为止，这看起来像是白费功夫——你还是得等 Collector 把数据发出去，对吧？

关键就在于特殊的 decouple processor。它把接收组件与导出组件解耦，同时与 Lambda 生命周期对接。这让 Lambda 可以先返回，即使数据尚未全部发完。在下一次调用时（或在关闭时），Collector 继续发送数据，而你的函数做它自己的事。

相比从应用直接发送数据，这在重复请求场景下显著减少了计费时间。

下图对比两种发送时机：

```
 应用直接发送（阻塞）              扩展层 decouple（延迟发送）
┌──────────────────────┐        ┌──────────────────────────┐
│ invoke → 执行        │        │ invoke → 执行            │
│      → 发送数据      │        │      → 写入本地 collector │
│      → 返回（计费）  │        │      → 立即返回（计费）   │
│                      │        │ 冻结期间：数据滞留队列    │
│                      │        │ 下次 invoke：继续导出     │
└──────────────────────┘        └──────────────────────────┘
   计费时长含网络往返              计费时长不含网络往返
```

代价是数据可能延迟到达后端，换来的是更低的账单。

## 我该如何使用扩展层？

opentelemetry-lambda 项目发布 [Collector 扩展层的发行版](https://github.com/open-telemetry/opentelemetry-lambda/releases/tag/layer-collector%2F0.12.0)。它可以通过配置文件配置，配置文件可托管在 Amazon S3 存储桶或任意 HTTP 服务器上。也可以把配置文件与 Lambda 代码打包在一起。

两种方式各有取舍。通过 S3 或 HTTP 使用远程配置文件会增加冷启动时长，因为需要额外发起请求；而把配置打包会增加在多 Lambda 场景下统一管理配置的开销。在规模化场景下，你也可以给用户提供一个带特定配置文件的定制扩展层版本。

### OpenTelemetry Collector 入门

最简单的上手方式是使用内嵌配置。为此，在你的函数中添加一个名为 `collector.yaml` 的文件。这就是一个常规的 OpenTelemetry Collector 配置文件。要利用 Lambda 专属扩展，需要对它们进行配置。例如，下面的配置从 telemetry API 接收 traces 与 logs，并把它们发送到另一个端点：

```
receivers:
 telemetryapi:
exporters:
 otlphttp/external:
   endpoint: "external-collector:4318"
processors:
 batch:
 decouple:
service:
 pipelines:
   traces:
    receivers: [telemetryapi]
    processors: [batch,decouple]
    exporters: [otlphttp/external]
   logs:
    receivers: [telemetryapi]
    processors: [batch,decouple]
    exporters: [otlphttp/external]
```

随后，把 `OPENTELEMETRY_COLLECTOR_CONFIG_URI` 环境变量设为 `/var/task/collector.yaml`。函数重新部署后，你就会看到函数日志出现！

你的 Lambda 产生的每一行日志都会被发送到指定的 external-collector 端点。你完全不需要改动代码！之后，遥测数据像往常一样流向你的后端。由于 Lambda 不活跃时遥测数据的传输可能被冻结，日志可能延迟到达。它们会在下一次执行期间或关闭间隔内到达。

### Grafana Cloud 入门

为了让用 Grafana Cloud 观测 Lambda 更简单，我们构建了[扩展层的 Grafana 发行版](https://github.com/grafana/collector-lambda-extension/)。它打包了一个简单的[配置文件](https://github.com/grafana/collector-lambda-extension/blob/main/collector/config.yaml)，从 telemetry API 接收数据并发送到 Grafana Cloud 的 OpenTelemetry 端点。一切都可以通过环境变量配置，提供简单配置的同时把启动时间降到最低。

你可以把扩展层 ARN 加到 Lambda 上，并配置以下变量来试用：

- `GRAFANA_CLOUD_INSTANCE_ID`
- `GRAFANA_CLOUD_OTLP_ENDPOINT`
- `GRAFANA_CLOUD_API_KEY_ARN`

`GRAFANA_CLOUD_API_KEY_ARN` 需要指向 AWS Secrets Manager 中已存在的 secret。你还需要给执行 Lambda 的角色添加 `secretsmanager:GetSecretValue` 权限。

Lambda 重新部署后，你就能在 Grafana Cloud 中使用 `{service_name="<your-lambda-name>"}` 查询看到日志：

你的 Lambda 产生的每一行日志都会被发送到 Grafana Cloud。你完全不需要改动代码！由于 Lambda 不活跃时遥测数据的传输可能被冻结，日志可能延迟到达。它们会在下一次执行期间或关闭间隔内到达。

由于数据发送是延迟的，日志可能延迟一次执行的时间，或延迟到 Lambda 关闭时。

这个扩展还处于早期阶段，如有问题或期望，请通过 [GitHub issue tracker](https://github.com/grafana/collector-lambda-extension/issues) 告诉我们。

下图示意 Grafana 发行版的整体链路：

```
  AWS Lambda 执行环境
 ┌───────────────────────────────────────────────────┐
 │  你的函数代码（零改动）                           │
 │        │  stdout / OTel SDK                       │
 │        ▼                                          │
 │  Lambda Telemetry API  ──▶  Collector（扩展层）   │
 │                              ├ receiver: telemetryapi │
 │                              ├ processor: batch,decouple │
 │                              └ exporter: otlphttp     │
 └───────────────────────────────┬───────────────────┘
                                 │ OTLP/HTTP
                                 ▼
                    Grafana Cloud OTel Endpoint
                    ├ traces → Tempo
                    ├ logs   → Loki
                    └ metrics→ Mimir
```

API key 不写在配置里，而是从 AWS Secrets Manager 拉取，避免把凭证硬编码进镜像。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 通过 S3 或 HTTP 使用远程配置文件会增加冷启动时长，因为需要额外发起请求；而把配置打包会增加在多 Lambda 场景下统一管理配置的开销
- 它可以通过配置文件配置，配置文件可托管在 Amazon S3 存储桶或任意 HTTP 服务器上
- Lambda 扩展层（extension layer）允许你在代码旁边运行任意进程，共享执行运行时并提供额外服务

**行文脉络**

- 观测 Lambda 函数有哪些挑战？
- opentelemetry-lambda 扩展层如何工作？
- 我该如何使用扩展层？

*（本段由正文结构与核心要点自动整理。）*
