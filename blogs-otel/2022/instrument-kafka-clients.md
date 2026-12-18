# 使用 OpenTelemetry 为 Apache Kafka 客户端做插桩

> 原文标题：Instrumenting Apache Kafka clients with OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2022/instrument-kafka-clients/>
> 发布日期：文中未注明

---

## 核心要点

- 生产者和消费者可能在不同集群
- 可能通过 HTTP 桥接到 Kafka（协议转换）
- Kafka 不仅是消息系统，更是事件流和数据流平台，作为分布式环境中的"神经系统"连接不同服务
- 在云原生微服务架构中，Kafka 常与 Kubernetes 结合使用（通过 Strimzi 项目部署管理）

## 导读

如今，[Apache Kafka](https://kafka.apache.org/) 常被选作分布式环境中的"神经系统"。不同服务通过 Apache Kafka 作为消息系统进行通信，甚至更多地将其作为事件或数据流平台。（全文分 6 个小节展开。）

---

考虑到开发微服务的云原生方法，[Kubernetes](https://kubernetes.io/) 也常被用于运行工作负载。在这种场景下，你也可以借助 [Strimzi](https://strimzi.io/) 这样的项目，在 Kubernetes 之上轻松部署和管理 Apache Kafka 集群。它负责整体 Kafka 基础设施，让你可以专注于开发使用它的应用。

在整个图景中，由于分布式特性，追踪消息如何流转相当困难。这正是 OpenTelemetry 的用武之地。它为消息类应用提供了多种插桩库以添加 tracing。当然，其中也有一个面向 Apache Kafka 客户端的库。它还定义了[消息系统](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/)的语义约定（semantic conventions）规范。

> 💡 **译注**：
> - **Semantic Conventions（语义约定 / SemConv）**：OpenTelemetry 对各种领域（HTTP、消息、数据库等）约定的标准属性名称与取值规则，保证不同实现间可互通、可被后端统一理解。
> - **插桩（instrumentation）**：在应用代码或库中添加产生遥测数据（trace/metric/log）的逻辑。

但通常，架构可能更复杂：有些应用无法直接连接 Apache Kafka 集群并使用其自定义协议，而是使用其他协议，例如 HTTP。在这种情况下，追踪通过 HTTP 经 Apache Kafka 生产和消费的消息会非常复杂。Strimzi 项目提供了一个 bridge，支持 OpenTelemetry，可使用对应的插桩库添加 tracing 数据。

在本文中，你将学习如何以不同方式在基于 Apache Kafka 的客户端应用上启用 tracing。我们以基于 Java 的插桩为例。你也可以在[此仓库](https://github.com/ppatierno/kafka-opentelemetry)中找到本文所有示例。

## 在 Kafka 客户端上启用 tracing

假设你有一个使用 Kafka 客户端 API 生产和消费消息的应用。为简化场景，还假设你不想在业务逻辑中添加任何额外的 tracing 信息。你只想为 Kafka 相关部分添加 tracing。你想追踪通过 Kafka 客户端生产和消费消息的过程。

为此，有两种不同方式：

- 使用与应用并行运行的外部 agent 来添加 tracing。
- 在应用使用的 Kafka 客户端上直接启用 tracing。

前者实际上是一种"自动"方式，即完全不改动应用。与应用并行运行的 agent 能够拦截进出的消息并向其添加 tracing 信息。

后者主要是一种"手动"方式，即直接对应用做插桩。这意味着要向项目添加一些特定依赖并改动代码。

## 使用 agent 做插桩

更简单、自动的方式是无需修改或添加任何应用代码即可为应用添加 tracing。你也不需要添加任何 OpenTelemetry 专用库的依赖。可以通过从 [opentelemetry-java-instrumentation/releases](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases) 下载的 OpenTelemetry agent 来实现。该 agent 必须与应用并行运行，以注入向/从 Kafka 集群发送/接收消息的 tracing 逻辑。

按以下方式运行生产者应用。

```shell
java -javaagent:path/to/opentelemetry-javaagent.jar \
      -Dotel.service.name=my-kafka-service \
      -Dotel.traces.exporter=jaeger \
      -Dotel.metrics.exporter=none \
      -jar kafka-producer-agent/target/kafka-producer-agent-1.0-SNAPSHOT-jar-with-dependencies.jar
```

按类似方式运行消费者应用。

```shell
java -javaagent:path/to/opentelemetry-javaagent.jar \
      -Dotel.service.name=my-kafka-service \
      -Dotel.traces.exporter=jaeger \
      -Dotel.metrics.exporter=none \
      -Dotel.instrumentation.messaging.experimental.receive-telemetry.enabled=true \
      -jar kafka-consumer-agent/target/kafka-consumer-agent-1.0-SNAPSHOT-jar-with-dependencies.jar
```

该 agent 利用了 SDK 的自动配置扩展，你稍后会看到，通过系统属性设置主要参数。

## 为 Apache Kafka 客户端做插桩

OpenTelemetry 项目提供了 `opentelemetry-kafka-clients-2.6` 模块，用于为 Kafka 客户端提供 tracing 插桩。首先，你需要在应用中添加对应的依赖。

```xml
<dependency>
    <groupId>io.opentelemetry.instrumentation</groupId>
    <artifactId>opentelemetry-kafka-clients-2.6</artifactId>
</dependency>
```

根据你想用于导出 tracing 信息的 exporter，你还需添加相应依赖。例如，要使用 Jaeger exporter，依赖如下。

```xml
<dependency>
    <groupId>io.opentelemetry</groupId>
    <artifactId>opentelemetry-exporter-jaeger</artifactId>
</dependency>
```

这样你就有了在基于 Kafka 的应用上启用 tracing 的最基本设置。

### 设置 OpenTelemetry 实例

代码中所有 tracing 插桩都由一个 `OpenTelemetry` 实例处理。它需要被创建并全局注册，以便对 Kafka 客户端插桩库可用。

有两种方式实现：

- 使用基于环境的自动配置 SDK 扩展。
- 使用 SDK builder 类以编程方式配置。

#### 使用 SDK 自动配置

借助自动配置 SDK 扩展，可以通过环境变量配置一个全局 `OpenTelemetry` 实例。需要在应用中添加以下依赖来启用。

```xml
<dependency>
    <groupId>io.opentelemetry</groupId>
    <artifactId>opentelemetry-sdk-extension-autoconfigure</artifactId>
</dependency>
```

当使用 Kafka 客户端插桩库时，它会检查是否已创建并注册了 `OpenTelemetry` 实例。如果没有，库代码会检查 SDK 自动配置模块是否在 classpath 上，若有则初始化它以自动创建 `OpenTelemetry` 实例。相应配置通过环境变量（或对应的系统属性）完成。这确实是一种简化 tracing 初始化的方式。

需要设置的主要环境变量如下：

- `OTEL_SERVICE_NAME`：指定逻辑服务名。在使用 tracing UI（如 Jaeger UI）展示数据时非常有用，推荐设置。
- `OTEL_TRACES_EXPORTER`：用于 tracing 的 exporter 列表。例如使用 `jaeger` 时，还需在应用中有对应依赖。

除了上述环境变量，也可以使用对应的系统属性，在代码中或命令行启动应用时设置，分别是 `otel.service.name` 和 `otel.traces.exporter`。

#### 使用 SDK builder

若要构建自己的 `OpenTelemetry` 实例而不依赖自动配置，可以以编程方式使用 SDK builder 类。代码中需要 OpenTelemetry SDK 依赖才能使用这些 builder。

```xml
<dependency>
    <groupId>io.opentelemetry</groupId>
    <artifactId>opentelemetry-sdk</artifactId>
</dependency>
```

以下代码片段设置了服务名等主要属性，然后配置 Jaeger exporter。最后创建 `OpenTelemetry` 实例并全局注册，以便 Kafka 客户端插桩库使用。

```java
Resource resource = Resource.getDefault()
        .merge(Resource.create(Attributes.of(ResourceAttributes.SERVICE_NAME, "my-kafka-service")));

SdkTracerProvider sdkTracerProvider = SdkTracerProvider.builder()
        .addSpanProcessor(BatchSpanProcessor.builder(JaegerGrpcSpanExporter.builder().build()).build())
        .setSampler(Sampler.alwaysOn())
        .setResource(resource)
        .build();

OpenTelemetry openTelemetry = OpenTelemetrySdk.builder()
        .setTracerProvider(sdkTracerProvider)
        .setPropagators(ContextPropagators.create(W3CTraceContextPropagator.getInstance()))
        .buildAndRegisterGlobal();
```

> 💡 **译注**：
> - **ContextPropagators / W3CTraceContextPropagator**：负责把 trace context（如 `traceparent`）注入和提取出消息/HTTP 头，使跨进程的 span 能串联成一条 trace。这里使用 W3C Trace Context 标准。
> - **Sampler.alwaysOn()**：始终采样所有 span，通常用于让 Collector 端做尾部采样决策。

### 使用拦截器

Kafka 客户端 API 提供了一种在消息发送到 broker 之前、以及从 broker 收到的消息传递给应用之前"拦截"它们的方式。当你需要在消息即将发送前向其添加一些逻辑或内容时，这种方式被广泛使用。同时，它也适用于在消费消息传递给上层应用前进行处理。当你需要在发送和接收消息时创建或关闭 span 时，它与 tracing 非常契合。

Kafka 客户端插桩库提供了两个可配置的拦截器以自动添加 tracing 信息。拦截器类需要在应用中创建 Kafka 客户端时使用的 properties 中设置。

对生产者使用 `TracingProducerInterceptor`，以便每次发送消息时自动创建一个 "send" span。

```java
props.setProperty(ProducerConfig.INTERCEPTOR_CLASSES_CONFIG, TracingProducerInterceptor.class.getName());
```

对消费者使用 `TracingConsumerInterceptor`，以便每次接收消息时自动创建一个 "receive" span。

```java
props.setProperty(ConsumerConfig.INTERCEPTOR_CLASSES_CONFIG, TracingConsumerInterceptor.class.getName());
```

### 包装客户端

另一种方式是用一个启用了 tracing 的客户端包装 Kafka 客户端。

生产者侧，假设你有一个 `Producer<K, V>` 实例，可按以下方式包装。

```java
KafkaTelemetry telemetry = KafkaTelemetry.create(GlobalOpenTelemetry.get());
Producer<String, String> tracingProducer = telemetry.wrap(producer);
```

然后像往常一样使用 `tracingProducer` 向 Kafka 集群发送消息。

消费者侧，假设你有一个 `Consumer<K, V>` 实例，可按以下方式包装。

```java
KafkaTelemetry telemetry = KafkaTelemetry.create(GlobalOpenTelemetry.get());
Consumer<String, String> tracingConsumer = telemetry.wrap(this.consumer);
```

然后像往常一样使用 `tracingConsumer` 从 Kafka 集群接收消息。

## 插桩实战

要用提供的示例练习 Kafka 客户端插桩，首先需要一个 Apache Kafka 集群。最简单的方式是从[官网](https://kafka.apache.org/downloads)下载，运行一个 ZooKeeper 节点和一个 Kafka broker。你可以按[quick start](https://kafka.apache.org/documentation/#quickstart) 在几分钟内启动这样一个小集群。若使用 Web UI（例如 Jaeger 提供的）分析 tracing 信息也会更简单。同样，从[官网](https://www.jaegertracing.io/download/)下载并在本地运行也很简单。

环境就绪后，第一次尝试是运行使用拦截器或包装器插桩的生产者和消费者应用。仅发送一条消息并消费它，会得到如下 tracing。

![send and receive spans](<https://opentelemetry.io/blog/2022/instrument-kafka-clients/send-receive-spans.png)

可以看到 "send" 和 "receive" span 同属一条 trace，且 "receive" span 被定义为 "send" span 的 `CHILD_OF`。你还可以看到语义在 span 上定义了一些以 `messaging.` 为前缀的消息相关标签。这种语义实际上并不正确，因为 send 操作并不依赖 receive（这正是 `CHILD_OF` 关系的含义）。不过这一点即将改变，见此 GitHub [讨论](https://github.com/open-telemetry/opentelemetry-specification/discussions/2695) 以及将通过新的 [OTEP（OpenTelemetry Enhancement Proposal）](https://github.com/open-telemetry/oteps/pull/192) 稳定的新消息语义约定。目标是让 "send" 和 "receive" span 分属两条不同的 trace，但通过 `FOLLOW_FROM` 关系关联。

> 💡 **译注**：
> - **`CHILD_OF`**：表示子 span 是父 span 的同步后续（如同一请求的下游调用），强依赖关系。
> - **`FOLLOW_FROM`**：表示子 span 在时间上跟随父 span，但属异步、松耦合关系（如消息的生产与消费之间），更适合消息系统。
> - **OTEP（OpenTelemetry Enhancement Proposal）**：OpenTelemetry 的增强提案机制，用于讨论与推进规范演进。

使用 agent 时，这种方式更为明显——"send" span 独属一条 trace，如下。

![send span with agent](<https://opentelemetry.io/blog/2022/instrument-kafka-clients/send-span-agent.png)

接收侧也有一个 "receive" 和一个 "process" span，指向生产者那条。

![receive and process spans with agent](<https://opentelemetry.io/blog/2022/instrument-kafka-clients/receive-process-spans-agent.png)

## 结论

Apache Kafka 只是分布式系统中用于微服务通信的消息平台之一。监控消息的交换与排查问题非常复杂。这正是 OpenTelemetry 项目发挥作用、把 tracing 交到你手中的地方。在本文中，我们看到 Kafka 客户端插桩库如何让为基于 Kafka 的应用添加 tracing 信息变得非常简单。你能更好地了解生产者和消费者的行为，并追踪每条消息从一端到另一端的过程。那么……还等什么？试试吧！

## 参考

- [Apache Kafka](https://kafka.apache.org/)
- Strimzi
  - [Website](https://strimzi.io/)
  - [GitHub](https://github.com/strimzi)
  - [Bridge](https://github.com/strimzi/strimzi-kafka-bridge)
- [Kubernetes](https://kubernetes.io/)

---

## 总结

**关键结论**

- 生产者和消费者可能在不同集群
- 可能通过 HTTP 桥接到 Kafka（协议转换）
- Kafka 不仅是消息系统，更是事件流和数据流平台，作为分布式环境中的"神经系统"连接不同服务

**行文脉络**

- 在 Kafka 客户端上启用 tracing
- 使用 agent 做插桩
- 为 Apache Kafka 客户端做插桩
- 插桩实战
- 结论
- 参考

*（本段由正文结构与核心要点自动整理。）*
