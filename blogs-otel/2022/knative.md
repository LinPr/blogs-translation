# Knative 中的分布式追踪

> 原文标题：Distributed tracing in Knative
> 原文链接：<https://opentelemetry.io/blog/2022/knative/>
> 发布日期：文中未注明

---

## 核心要点

- Knative 基于 Kubernetes 构建，分为 Serving（负载部署和扩缩容）和 Eventing（事件驱动通信）两部分
- 但用户工作负载本身需要使用 OpenTelemetry 进行显式插桩，以确保追踪上下文在入站和出站请求间正确传播
- W3C Trace-Context：traceparent 头部（推荐使用，OpenTelemetry 原生支持）
- Zipkin B3：X-B3-Traceid、X-B3-Spanid、X-B3-Sampled 头部（用于兼容旧系统）
- CloudEvents 是云原生事件的标准化规范，Knative Eventing 使用它来实现事件驱动架构
- OpenTelemetry 规范已新增 CloudEvents 语义属性标准，用于统一事件相关的 span 属性命名

## 导读

本文将带你了解 Knative 中的分布式追踪是如何工作的，并探讨 OpenTelemetry 项目如何让这一环境下的追踪支持更加容易。我们会深入 Knative 内部，了解它开箱即用的分布式追踪能力，以及系统中哪些部分需要额外的插桩（instrumentation）。（全文分 4 个小节展开。）

---

## 关于 Knative

Knative 是构建在 Kubernetes 之上的 serverless 平台，以一组 `CustomResourceDefinitions`（CRD）的形式存在。该项目在逻辑上分为两部分：

- serving：负责工作负载/服务的创建、部署与扩缩容
- eventing：负责工作负载之间的事件驱动通信，从而实现松耦合架构

本文不会介绍 Knative 基础知识，如需了解该项目，请参阅 [Knative 文档](https://knative.dev/docs/)。

### Knative 数据流

在深入追踪之前，先看一个数据流示例，它有助于我们理解 Knative 的架构，以及系统中哪些部分需要插桩才能完整呈现请求或事务的时序特征。下图展示了两个用户工作负载（first 与 second），以及一个标记为 (1. HTTP) 的入站请求，该请求先到达 first 工作负载，随后以 cloud event 消息形式发送给 second 工作负载。

![Knative 数据流：入站 HTTP 请求经过 Knative service 和 queue-proxy sidecar 容器后到达工作负载](<https://opentelemetry.io/blog/2022/knative/knative-data-flow.jpg)

关于这张图，有两个关键事实：

1. 所有流量都经过 queue-proxy sidecar
2. 所有流量都经过 Knative 组件。图中的 Knative 组件是抽象表示，它可以是 Knative activator service、Knative event broker、dispatcher 等。

从可观测性的角度看，queue-proxy 的作用类似 Istio 服务网格中的 istio-proxy：它是一个代理，拦截所有发往工作负载的流量，并为进出工作负载的每一次通信产生遥测数据。

> 💡 **译注**：sidecar 是指与主容器同处一个 Pod、共享网络命名的辅助容器；queue-proxy 即 Knative 为每个 Pod 自动注入的 sidecar，负责排队、限流并输出遥测数据。

## Knative 中的分布式追踪

Knative 项目自带较为完善的分布式追踪集成。系统的主体部分已经插桩，并能对进入用户工作负载的事务/请求生成追踪数据。

目前 Knative 内部使用 OpenCensus 插桩库，以 Zipkin 格式导出数据。进程间的上下文传播使用 [Zipkin B3](https://github.com/openzipkin/b3-propagation) 和 [W3C Trace-Context](https://www.w3.org/TR/trace-context/) 标准。之所以保留 Zipkin B3 传播格式，多半是出于兼容旧有工作负载的考虑。最佳实践是使用 OpenTelemetry 项目原生支持的 W3C Trace-Context 标准。

> 💡 **译注**：Context Propagation（上下文传播）指把 `traceId`、`spanId`、`sampled` 等追踪上下文随请求一同传递到下游服务，使得多个服务产生的 Span 能串联成同一条 Trace。W3C Trace-Context 即通过 `traceparent` 头实现的标准化传播方式。

下图示意了两个工作负载（first 与 second）之间一次请求的链路：

```
        客户端                    Knative 组件                          工作负载
        ┌────────┐   HTTP(1)    ┌──────────────────┐   cloud event   ┌────────┐
        │        │────────────▶│ activator        │────────────────▶│ first  │
        │        │             │ → broker-ingress  │                 │ (Go)   │
        │        │             │ → imc-dispatcher  │                 └────────┘
        │        │             │ → broker-filter   │                      │
        │        │             │ → activator       │                      ▼ cloud event
        │        │             └──────────────────┘                 ┌────────┐
        │        │                                                 │ second │
        └────────┘                                                 └────────┘
```

接下来看一个包含两个工作负载（first 与 second）的示例 trace。其流程类似上一节的图：第一个服务接收到 HTTP 调用后向第二个服务发送 cloud event。完整示例源码见 [pavolloffay/knative-tracing](https://github.com/pavolloffay/knative-tracing)。

![Jaeger 截图：一条 Knative trace](<https://opentelemetry.io/blog/2022/knative/jaeger-knative-trace.jpg)

该 trace 展示了以下服务之间的交互：activator、first 工作负载、broker-ingress、imc-dispatcher、broker-filter、activator、second 工作负载。服务相当多吧？两个工作负载的简单交互最终却产生了一条涉及众多 Knative 内部组件的 trace。从可观测性的角度看，这非常棒，因为它能揭示基础设施中的问题，并展示 Knative 处理请求所带来的额外开销。

简要梳理数据流：入站 HTTP 请求先到达负责扩容工作负载的 activator 服务，随后执行到达 first 工作负载。first 工作负载发出 cloud event，依次经过 broker 和 dispatcher，最终到达 second 工作负载。

现在仔细看看用户工作负载。第一个服务是用 Go 编写的，提供一个 REST API 端点。该端点的实现会创建 cloud event 并发送给 broker。从可观测性角度看，有几个要点：

- REST API 使用 OpenTelemetry 插桩。这使得我们能把 Knative activator 服务中开始的 trace 与工作负载中创建的 Span 关联起来，并进一步与出站 Span（本例中是调用第二个服务的 Span）关联。
- 该工作负载使用了已插桩的 [Cloudevents 客户端/SDK](https://github.com/cloudevents/sdk-go/tree/15a1151928556770f2a76faa5547278545fce8cb/observability/opentelemetry/v2?from_branch=main)，与上一条类似，它使我们能在出站请求（本场景中即发往第二个服务）中延续 trace。

在我们的示例应用中，trace-context（`traceId`、`spanId`、`sampled` 标志）是如何传播的？对于进入 first 服务的 HTTP 请求以及发送给 second 服务的 cloud event，trace-context 都通过 HTTP 头传播，并不直接附加在事件的扩展/属性中。

以下是 first 服务输出的一段请求头日志：

```nocode
2022/02/17 12:53:48 Request headers:
2022/02/17 12:53:48 	X-B3-Sampled: [1]
2022/02/17 12:53:48 	X-B3-Spanid: [af6c239eb7b39349]
2022/02/17 12:53:48 	X-B3-Traceid: [5f2c4775e0e36efc1d554a0b6c456cc1]
2022/02/17 12:53:48 	X-Forwarded-For: [10.244.0.12, 10.244.0.5]
2022/02/17 12:53:48 	Accept-Language: [en,fr;q=0.9,de;q=0.8,sk;q=0.7]
2022/02/17 12:53:48 	Cookie: [_ga=GA1.2.260863911.1644918876]
2022/02/17 12:53:48 	Accept: [text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9]
2022/02/17 12:53:48 	K-Proxy-Request: [activator]
2022/02/17 12:53:48 	Upgrade-Insecure-Requests: [1]
2022/02/17 12:53:48 	User-Agent: [Mozilla/5.0 (X11; Fedora; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/98.0.4758.80 Safari/537.36]
2022/02/17 12:53:48 	X-Request-Id: [ee2797b5-1ee9-408e-b1ff-d5e5431977e6]
2022/02/17 12:53:48 	Cache-Control: [max-age=0]
2022/02/17 12:53:48 	X-Forwarded-Proto: [http]
2022/02/17 12:53:48 	Traceparent: [00-5f2c4775e0e36efc1d554a0b6c456cc1-af6c239eb7b39349-01]
2022/02/17 12:53:48 	Accept-Encoding: [gzip, deflate]
2022/02/17 12:53:48 	Forwarded: [for=10.244.0.12;proto=http]
2022/02/17 12:53:48 Response headers:
2022/02/17 12:53:48 	Traceparent: [00-5f2c4775e0e36efc1d554a0b6c456cc1-1cf3f827eba96bf2-01]
2022/02/17 12:53:48
```

再看 second 服务的日志，它暴露了一个用于消费 Knative 事件的 API。此场景下事件 API 实际上就是一个 HTTP 端点，这是 cloud event 的实现细节：

```nocode
2022/02/17 13:39:36 Event received: Context Attributes,
  specversion: 1.0
  type: httpbody
  source: github/com/pavolloffay
  id: fad4139c-b3fb-48b2-b0f4-fee44addc5f1
  time: 2022-02-17T13:39:34.426355726Z
  datacontenttype: text/plain
Extensions,
  knativearrivaltime: 2022-02-17T13:39:34.491325425Z
Data,
  hello from first, traceid=5f2c4775e0e36efc1d554a0b6c456cc1
```

可以看到 trace context 并未直接出现在事件对象中，而是编码在入站传输消息（HTTP 头）里。

### 未来改进

前文提到 Knative 的 serving 和 eventing 组件使用 OpenCensus SDK 插桩。未来这部分将切换到 OpenTelemetry，相关进展在 [knative/eventing/#3126](https://github.com/knative/eventing/issues/3126) 和 [knative/pkg#855](https://github.com/knative/pkg/issues/855) 跟踪。这一 SDK 切换对用户可能没有立竿见影的影响，但它将使用户能够以 OpenTelemetry 原生格式（OTLP）上报数据。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OpenTelemetry 的标准数据传输协议，用于在 SDK、Collector 与后端之间传输 traces/metrics/logs。

另一个近期合并的变更，是将 [Cloudevents 语义属性加入了 OpenTelemetry 规范](https://opentelemetry.io/docs/specs/semconv/cloudevents/cloudevents-spans/)。该文档标准化了与 CloudEvents 相关的属性。下面的截图来自示例应用，它尚未使用标准化的属性名：

![Jaeger 截图：展示 Knative 属性](<https://opentelemetry.io/blog/2022/knative/jaeger-knative-attributes.jpg)

### 配置

在 Knative 中启用追踪非常简单。请参照 [官方文档](https://knative.dev/docs/) 中的分步指南。这里简要描述过程：

1. 部署一个能以 Zipkin 格式接收追踪数据的追踪系统——Zipkin、Jaeger 或 OpenTelemetry Collector
2. 在 [Knative eventing](https://knative.dev/docs/eventing/accessing-traces/) 中启用追踪
3. 在 [Knative serving](https://knative.dev/docs/serving/accessing-traces/) 中启用追踪

一开始，我建议使用 100% 采样率配置，以便捕获集群中所有流量的追踪数据，从而避免采样相关问题。进入生产环境后，别忘了修改这一配置。

> 💡 **译注**：采样率（sampling rate）决定 SDK/Collector 从全部流量中保留多少 trace；Head Sampling 在链路入口处做决定，Tail Sampling 在请求结束后根据完整信息做决定。

## 结论

我们已经了解了 Knative 项目开箱即用的分布式追踪能力，以及哪些部分还需要用户额外投入。总体而言，Knative 会输出较为丰富的追踪数据，但与在服务网格中实现分布式追踪一样，用户仍需负责对工作负载进行插桩，并确保 trace-context 从入站请求/事件传播到出站请求/事件。

OpenTelemetry 能帮助用户对工作负载进行插桩并正确传播 trace-context。取决于所用语言，用户可以在代码中显式初始化插桩库，甚至可以[将 OpenTelemetry 自动插桩动态注入到工作负载中](https://medium.com/opentelemetry/using-opentelemetry-auto-instrumentation-agents-in-kubernetes-869ec0f42377)。

## 参考

- [Knative 文档](https://knative.dev/docs/)
  - [Knative serving 追踪配置](https://knative.dev/docs/serving/accessing-traces/)
  - [Knative eventing 追踪配置](https://knative.dev/docs/eventing/accessing-traces/)
- [Cloud events](https://cloudevents.io)
- [Zipkin B3](https://github.com/openzipkin/b3-propagation)
- [W3C Trace-Context](https://www.w3.org/TR/trace-context/)
- [Cloudevents Golang SDK 的 OpenTelemetry 插桩](https://github.com/cloudevents/sdk-go/tree/15a1151928556770f2a76faa5547278545fce8cb/observability/opentelemetry/v2?from_branch=main)
- [Cloudevents OpenTelemetry 属性](https://opentelemetry.io/docs/specs/semconv/cloudevents/cloudevents-spans/)
- [Knative 追踪示例](https://github.com/pavolloffay/knative-tracing)

---

## 总结

**关键结论**

- Knative 基于 Kubernetes 构建，分为 Serving（负载部署和扩缩容）和 Eventing（事件驱动通信）两部分
- 但用户工作负载本身需要使用 OpenTelemetry 进行显式插桩，以确保追踪上下文在入站和出站请求间正确传播
- W3C Trace-Context：traceparent 头部（推荐使用，OpenTelemetry 原生支持）

**行文脉络**

- 关于 Knative
- Knative 中的分布式追踪
- 结论
- 参考

*（本段由正文结构与核心要点自动整理。）*
