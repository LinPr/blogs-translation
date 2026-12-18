# 用 OpenTelemetry Collector Extension Layer 观察 Lambda

> 原文标题：Observing Lambdas using the OpenTelemetry Collector Extension Layer
> 原文链接：<https://opentelemetry.io/blog/2025/observing-lambdas/>
> 发布日期：2025-02-25

---

## 核心要点

- 在无服务器（Serverless）环境如 AWS Lambda 中，由于函数执行时间短暂且按秒计费，传统的遥测数据收集方式（如定期轮询）不再适用
- 等待数据收集会增加成本，而在函数执行结束时推送数据同样需要额外的等待时间
- 这允许 Lambda 函数立即返回，而 Collector 在后台继续导出数据，极大地减少了计费时间

## 导读

在无服务器（Serverless）环境如 AWS Lambda 中，由于函数执行时间短暂且按秒计费，传统的遥测数据收集方式（如定期轮询）不再适用；等待数据收集会增加成本，而在函数执行结束时推送数据同样需要额外的等待时间；这允许 Lambda 函数立即返回，而 Collector 在后台继续导出数据，极大地减少了计费时间。全文分 2 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

从现代应用中获取遥测数据非常直接（至少理应如此）。你设置一个 collector，它要么接收来自应用的数据，要么请求应用提供各种计数器的最新状态。这大约每分钟发生一次，即使早一秒或晚一秒也没人在意。但如果应用并不会长时间存在呢？如果每秒等待数据采集的时间都要计费呢？那你多半是在想 Function-as-a-Service（FaaS）环境，最知名的当属 AWS Lambda。

在这种执行模型中，函数被直接调用，之后环境被冻结。你只为实际执行时间付费，不再需要服务器来等待传入请求。这也是 serverless（无服务器）一词的由来。让函数一直存活直到指标被采集并不现实，即便你愿意为此付费，不同调用的上下文完全独立，未必知道同时发生的其他执行。你可能会说："我在执行结束时把所有数据推出去不就行了！"，但这并不能解决问题。你仍需为发送数据的时间付费，且在大量调用下，这笔开销会累积。

但有另一种方式！Lambda extension layer 允许你在代码旁运行任意进程，共享执行运行时并提供额外服务。借助 [opentelemetry-lambda](https://github.com/open-telemetry/opentelemetry-lambda/blob/653874a89dc684e2408f5eb397e41dd98c56ba83/collector/README.md?from_branch=main) extension layer，你获得一个本地端点用于发送数据，同时它会跟踪 Lambda 生命周期并确保你的遥测到达存储层。

> 💡 **译注**：AWS Lambda 的执行模型是"调用即执行、执行完即冻结"。普通应用的 pull 模式（collector 主动拉取 metrics）在此失效，因为函数两次调用之间环境是冻结的。Lambda Extension Layer 是 AWS 提供的机制，允许在函数进程旁运行一个伴随进程，与函数共享生命周期事件（Init/Invoke/Shutdown），从而能在函数冻结期间继续完成遥测数据的导出。

## 工作原理

当你的函数首次被调用时，extension layer 会启动一个 OpenTelemetry Collector 实例。该 Collector 构建是精简版，仅提供 Lambda 上下文中所需的组件。它向 Lambda [Extensions API](https://docs.aws.amazon.com/lambda/latest/dg/runtimes-extensions-api.html) 和 [Telemetry API](https://docs.aws.amazon.com/lambda/latest/dg/telemetry-api.html) 注册。借此，每当你的函数被执行、发出一条日志、或执行上下文即将关闭时，它都会收到通知。

### 魔法发生之处

到目前为止，这看起来只是白费力气。你仍需等待 Collector 导出数据，对吧？这就是特殊的 `decouple` processor 发挥作用之处。它分离接收和导出组件，同时与 Lambda 生命周期交互。这让 Lambda 可以返回，即使数据尚未全部发送。在下一次调用（或关闭时），Collector 继续导出数据，而你的函数去做它该做的事。

<figure><img src="/blog/2025/observing-lambdas/diagram-execution-timing.svg"
			alt="展示有无 Collector 时执行时序差异的示意图"><figcaption>
			<p>展示有无 Collector 时执行时序差异的示意图</p>
		</figcaption>
</figure>

下图示意有/无 `decouple` processor 时 Lambda 执行与数据导出的时序差异：

```
   无 decouple:
   ┌──────────────┐                ┌──────────┐
   │ Lambda 执行   │──等待导出──────▶│ 后端     │
   │ (计费中…)     │ ◀──────────── │          │
   └──────────────┘                └──────────┘
   ▲ 函数必须等导出完成才返回

   有 decouple:
   ┌──────────────┐     ┌──────────┐     ┌──────────┐
   │ Lambda 执行   │────▶│ decouple │────▶│ 后端     │
   │ (立即返回)    │     │  队列    │     │          │
   └──────────────┘     └──────────┘     └──────────┘
   ▲ 函数立即返回; 下次调用/Shutdown 时继续导出剩余数据
```

## 如何使用？

截至 2024 年 11 月，opentelemetry-lambda 项目发布了 [Collector extension layer 的发布版](https://github.com/open-telemetry/opentelemetry-lambda/releases/tag/layer-collector%2F0.12.0)。它可通过托管在 S3 桶或任意 HTTP 服务器上的配置文件进行配置。也可以把配置文件与你的 Lambda 代码打包在一起。两种方式各有取舍。远程配置文件会增加冷启动时长，因为需要额外请求；而打包配置则在管理多个 Lambda 的配置时增加管理开销。

最简单的上手方式是使用内嵌配置。为此，在你的函数中添加一个名为 `collector.yaml` 的文件。这是一个常规的 Collector 配置文件。要利用 Lambda 专有扩展，需对它们进行配置。例如，以下配置从 Telemetry API 接收 traces 和 logs，并发送到另一个端点。

```yaml
receivers:
  telemetryapi:
exporters:
  otlphttp/external:
    endpoint: 'external-collector:4318'
processors:
  batch:
  decouple:
service:
  pipelines:
    traces:
      receivers: [telemetryapi]
      processors: [batch, decouple]
      exporters: [otlphttp/external]
    logs:
      receivers: [telemetryapi]
      processors: [batch, decouple]
      exporters: [otlphttp/external]
```

若省略，`decouple` processor 默认会被配置。此处显式添加是为了说明整个管道。更多信息见 [Autoconfiguration](https://github.com/open-telemetry/opentelemetry-lambda/tree/dd62a87dcef7c1a94a02739a2425a1af3770313e/collector?from_branch=main#auto-configuration)。

之后，把 `OPENTELEMETRY_COLLECTOR_CONFIG_URI` 环境变量设置为 `/var/task/collector.yaml`。函数重新部署后，你会看到函数日志出现！你可以在下面的视频中看到实际效果。

<p>
  <video controls style="width: 100%">
    <source src="./video-lambda-real-time.webm" />
  </video>
</p>

你的 Lambda 产生的每一行日志都会被发送到指定的 `external-collector` 端点。你完全不需要修改代码！遥测数据随后像往常一样流向你的后端。由于遥测数据传输在 lambda 不活跃时可能被冻结，日志可能会延迟到达。它们会在下次执行或关闭间隔期间到达。

如果你想进一步洞察应用，也可参见[各语言的自动插桩 layer](https://github.com/open-telemetry/opentelemetry-lambda/?tab=readme-ov-file#extension-layer-language-support)。

---

## 总结

**关键结论**

- 在无服务器（Serverless）环境如 AWS Lambda 中，由于函数执行时间短暂且按秒计费，传统的遥测数据收集方式（如定期轮询）不再适用
- 等待数据收集会增加成本，而在函数执行结束时推送数据同样需要额外的等待时间
- 这允许 Lambda 函数立即返回，而 Collector 在后台继续导出数据，极大地减少了计费时间

**行文脉络**

- 工作原理
- 如何使用？

*（本段由正文结构与核心要点自动整理。）*
