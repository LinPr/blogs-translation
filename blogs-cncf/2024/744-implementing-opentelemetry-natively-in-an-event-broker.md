# 在事件代理中原生实现 OpenTelemetry

> 原文标题：Implementing OpenTelemetry natively in an event broker
> 原文链接：https://www.cncf.io/blog/2024/03/06/implementing-opentelemetry-natively-in-an-event-broker/
> 发布日期：2024-03-06

---

## 核心要点

- 事件驱动架构（EDA）的完整性要求系统里**每个**组件都能产出可观测数据，缺一跳就会让一笔事务型事件的链路图断掉。
- trace 可以在三个层级采集：Application level、API level、Event broker level；前两层已被 OTel 生态覆盖，broker 层长期是黑盒。
- Solace 在 OTel Collector 的 Contrib 发行版中提供专属 receiver，把 broker 内部的入队、出队、ack 等动作翻译成 broker span，再以 OTLP 交给 exporter。
- 自动埋点（Java agent + Solace JMS 集成扩展）改造成本为零，但无法定制 span；手动埋点（JCSMP + OTel SDK）可控性强，代价是业务代码复杂度上升和 span 时序变成实现细节。
- 单台 broker 的分布式追踪配置可直接复用到 event mesh 里其余 broker，不必逐台重配。

## 导读

分布式追踪在应用侧早已成熟，但消息一旦进入事件代理，链路就断了——你只知道消息进了 broker、又从 broker 出来，中间排队、路由、重投发生了什么一无所知。这篇文章把「为什么 broker 层难埋点」拆成三个采集层级来讲，然后用 Solace PubSub+ Event Broker 作为实例，演示两种补齐 broker 层 span 的路径：Java agent 自动埋点，以及基于 OTel SDK 的手动埋点。读者能拿到的是判断依据——在哪些场景下自动埋点够用，什么情况下必须自己控制 span 的属性与生成时机。

---

## 引言

通俗地说，事件驱动架构（EDA）是一种分布式系统：它以异步方式在微服务之间传递数据与事件，而**事件代理（event broker）** 充当整个架构的中枢神经系统。这是一种软件设计模式，解耦的应用通过事件代理异步地发布和订阅事件。

在这个日益事件驱动的世界里，企业部署的消息中间件方案越来越多，其中包含由消息代理节点组成的网络。这些网络在物理位置、云环境甚至地理区域各不相同的应用之间路由事件相关的消息。随着企业在 EDA 部署上的规模与成熟度增长，仅靠排查一条错误消息或看一眼日志来定位问题变得越来越困难。这正是**分布式追踪**的用武之地：它给系统管理员提供可观测性，能够跟踪一笔事件在微服务之间、在不同的 API 调用与事件代理内部的跳转之间，直至穿越整个 [event mesh](https://solace.com/what-is-an-event-mesh/?utm_source=web&utm_medium=referral&utm_id=cncf_2023&utm_content=blog)（由部署在发布者与订阅者附近的一组互联 broker 构成的网络）时的生命周期。

## 问题陈述

要在任何系统里实现完整的可观测性，有一个非常重要的前提必须满足：系统中的每一个组件都**必须**能够生成关于自身状态、以及自身与其他组件交互的信息。因此，一笔涉及不同系统和／或接口之间多次跳转的事务型事件，就要求每一次跳转、每一个接口都产出 trace 信息。追踪生成中缺失任何一步，事务型事件的生命周期图就是不完整的。道理很直白。然而，当对象变成 EDA 系统中的事件代理时，复杂性就找上门了。

为了理解给事件代理埋点为什么复杂，我们先看看分布式事件驱动系统里 trace 可以被采集的三个层级：

1. **Application level**：在微服务上下文内执行业务逻辑期间
2. **API level**：与其他组件和服务通信期间，无论是同步的 REST 调用还是异步的事件调用
3. **Event broker level**：在 event mesh 内部的每一次跳转，以及事件代理**内部**

{{< figure src="/images/posts/cncf/744-implementing-opentelemetry-natively-in-an-event-broker/01-trace-levels.svg"
    caption="trace 的三个采集层级：越往下越接近 broker 黑盒，越依赖厂商提供的 receiver 把内部动作翻译成 span。" >}}

随着业务在规模和路由复杂度两方面演进，看清底层消息代理拓扑究竟如何处理消息变得越来越关键。缺乏 broker／路由层的可观测性时，企业回答不了下面这些问题：

- 消息被路由到哪里——点对点、跨地理区域，还是从本地机房到云？
- 消息处理成功了吗？
- 消息处理相对于关键指标和性能指标的表现如何？
- 消息是否因为资源不足而被延迟？
- 哪些类型的消息因错误路由、权限、内容或存储不足而进入错误状态？
- 如何对照其他业务或监管要求来跟踪消息，例如地理数据主权、数据驻留要求、敏感数据暴露以及处理时限？

## OpenTelemetry 在 EDA 系统中处于什么位置？

作为管理遥测数据的行业标准、且与厂商和工具无关的框架，OpenTelemetry（OTel）是回答整个架构中所有可观测性相关问题的默认选择。本着为系统增加可观测性的精神，EDA 需要 OTel 来解开谜团，回答前面那些问题，并更清楚地了解事务型事件路径上哪里出了错、哪里需要改进。

在**应用**层和 **API** 层生成与采集 trace 信息这件事上，OTel 生态的工具与流程已经相当成熟。话虽如此，在从事件驱动系统中的事件代理采集指标方面——也就是 **event-broker** 层——行业内仍有缺口。正如 OTel [文档](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/)中关于 messaging span 的语义约定所述，消息系统并没有被标准化，这意味着各厂商在系统内部如何生成 trace 上都有自己的定制。事件代理技术在历史上并不原生支持在 broker **内部**使用 OTel，于是 EDA 系统中的 broker 组件就成了一个「黑盒」：消息代理的埋点能力止步于 broker 的边界——消息进、消息出。

如前所述，要在分布式 EDA 系统中获得完整可见性，每个组件都需要把 trace 信息发送给 OTel Collector，消息代理也不例外。要支持 OTel Collector 与 broker 内部的追踪，Collector 里需要一个专用的 receiver，把消息系统特有的活动翻译成遥测数据。为了演示 EDA 系统中的消息组件可以如何被埋点，本文后续将以 Solace PubSub+ Event Broker 为例。

## 在 broker 层启用追踪

[Solace PubSub+ Event Broker](https://docs.solace.com/Software-Broker/SW-Broker-Set-Up/Setting-Up-SW-Brokers.htm?utm_source=web&utm_medium=referral&utm_id=cncf_2023&utm_content=blog) 是一款高级事件代理，可在云、本地机房与混合环境中为 EDA 系统提供实时、高性能的消息传递。为了弥合 EDA 系统中事件代理内部的可观测性缺口，Solace 通过一个 Solace receiver 在 [OTel Collector 中提供了原生支持](https://docs.solace.com/Features/Distributed-Tracing/Distributed-Tracing-Receiver.htm?utm_source=web&utm_medium=referral&utm_id=cncf_2023&utm_content=blog)。当应用开始向事件代理发布、或从事件代理消费保证消息时，应用层和 API 层的 span 由 OTel SDK 库生成，而 broker 侧则反映代理内部以及 event mesh 内的每一次跳转。发布时的入队、消费时的出队以及确认（acknowledgment）等动作都会生成 span，由 OTel Collector 消费并处理。

下图是单台事件代理的分布式追踪基本组件：

{{< figure src="/images/posts/cncf/744-implementing-opentelemetry-natively-in-an-event-broker/02-pipeline.svg"
    caption="单台事件代理的追踪链路：应用侧 span 走 OTLP，broker 内部 span 由 Solace receiver 采集并转成 OTLP，最后由 exporter 送往可观测性后端。" >}}

1. **Application client program**

   任何通过原生元素管理协议，或通过受支持语言与消息协议中的任一标准消息协议，与 Solace PubSub+ Event Broker 通信的软件。

2. **Distributed tracing-enabled Solace PubSub+ Event Broker**

   核心事件代理，已激活分布式追踪功能。

3. **The Contrib distribution of the OpenTelemetry Collector**

   包含 Solace receiver 的那个 OTel Collector 版本。

4. **OpenTelemetry-compliant observability backend**

   消费 OTel trace 的可观测性工具／产品（例如 Jaeger、DataDog、Dynatrace 等）。

得益于用 OTel Protocol（OTLP）对 trace 消息做的标准化，span 被 Solace receiver 在 OTel Collector 上接收后，会被处理成标准化的 OTel trace 消息并传给 exporter。exporter 是 Collector 中的组件，负责把数据发送到所选择的后端可观测性系统。现在我们能更清楚地看到，一笔事务型事件在 EDA 系统中、在穿越一台或多台事件代理以及其中不同队列时，其生命周期是怎样的。

注意，只要一台 Solace PubSub+ Event Broker 配置好了分布式追踪，这个配置就可以用在你在 event mesh 中连接的每一台事件代理上。

## 用 Agent 埋点：自动埋点

对于基于 Java 的应用，一种常见做法是：只需在应用旁边运行一个 agent，就能动态地为应用发出的任何调用注入遥测信息，而无需手工修改业务逻辑。这种做法被称为[自动埋点](https://opentelemetry.io/docs/languages/java/automatic/)，用来在微服务的「边缘」捕获遥测信息。关于如何下载 Java agent 的更多细节见[这里](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases)。

安装 Java agent 后，按如下方式运行 Solace 的生产者应用：

```
java -javaagent:<absolute_path_to_the_jar_file>/opentelemetry-javaagent.jar \
-Dotel.javaagent.extensions=<absolute_path_to_the_jar_file>/solace-opentelemetry-jms-integration-1.1.0.jar \
-Dotel.propagators=solace_jms_tracecontext \
-Dotel.exporter.otlp.endpoint=http://localhost:4317 \
-Dotel.traces.exporter=otlp \
-Dotel.metrics.exporter=none \
-Dotel.instrumentation.jms.enabled=true \
-Dotel.resource.attributes=“service.name=SolaceJMSPublisher” \
-Dsolace.host=localhost:55557 \
-Dsolace.vpn=default \
-Dsolace.user=default \
-Dsolace.password=default \
-Dsolace.topic=solace/tracing \
-jar solace-publisher.jar
```

同样地，按如下方式运行消费者应用：

```
java -javaagent:<absolute_path_to_the_jar_file>/opentelemetry-javaagent.jar \
-Dotel.javaagent.extensions=<absolute_path_to_the_jar_file>/solace-opentelemetry-jms-integration-1.1.0.jar \
-Dotel.propagators=solace_jms_tracecontext \
-Dotel.traces.exporter=otlp \
-Dotel.metrics.exporter=none \
-Dotel.instrumentation.jms.enabled=true \
-Dotel.resource.attributes=“service.name=SolaceJMSQueueSubscriber” \
-Dsolace.host=localhost:55557 \
-Dsolace.vpn=default \
-Dsolace.user=default \
-Dsolace.password=default \
-Dsolace.queue=q \
-Dsolace.topic=solace/tracing \
-jar solace-queue-receiver.jar
```

当一个应用用 JMS Java API 在事件代理上发布或订阅时，幕后发生的事情是：OTel Java Agent 借助 Solace OTel JMS 集成扩展拦截该调用，并向 OTel Collector 中的 OTLP receiver 生成 span。这样产生的是 **API level** 的 span。而 **Broker-level** 的 span 由 Solace PubSub+ Event Broker 在消息到达并被入队之后生成。Collector 在自身内部生成并接收更多 broker 相关的 span，并把它们处理成 OTel 专有格式。来自不同环节的所有 span 随后被导出、拼接，以供进一步处理。

原文在此处附有一张示意图，展示 Java 自动埋点 agent 内部工作机制的细节（本文未转载该图）。

这种做法的优点是，Java 自动埋点 agent 负责 API 层的 span 生成，既不需要改代码，也不需要配置应用业务逻辑。缺点则是无法对所生成的 span 做进一步定制，因而难以更细致地呈现微服务业务逻辑中正在发生什么。

## 用 SDK 埋点：手动埋点

在某些情况下，开发者希望在微服务的业务逻辑中更可控地决定 span 何时生成、span 里包含哪些属性，于是他们会生成 **application-level** 的 trace。这通过 OTel SDK 以及支持 span 生成和上下文传播的 broker 专有 API 完成。

开发者可以通过多种语言的 API 与事件代理交互。下面的例子中，我使用 Solace Messaging Platform 最新的 Java API，也就是 *JCSMP*，它支持分布式追踪所需的 span 生成与上下文传播。要让一个发布端应用直接在业务逻辑里支持手动埋点，需要做以下几件事：

1. 导入用于上下文传播的 OpenTelemetry 与 Solace 库：

```
import com.solace.messaging.trace.propagation.SolaceJCSMPTextMapGetter;
import com.solace.messaging.trace.propagation.SolaceJCSMPTextMapSetter;
import com.solace.samples.util.JcsmpTracingUtil;
import com.solace.samples.util.SpanAttributes;
import com.solacesystems.jcsmp.*;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.api.trace.SpanKind;
import io.opentelemetry.api.trace.StatusCode;
import io.opentelemetry.context.Scope;
import io.opentelemetry.context.propagation.TextMapPropagator;
import io.opentelemetry.context.Context;
```

2. 在向消息注入任何新上下文之前，先提取消息中已有的上下文（如果存在）：

```
final SolaceJCSMPTextMapGetter getter = new SolaceJCSMPTextMapGetter();
final Context extractedContext = JcsmpTracingUtil.openTelemetry.getPropagators().getTextMapPropagator()
.extract(Context.current(), message, getter);
```

3. 把提取出的上下文设为所创建 span 的当前上下文，并向生成的 span 添加你想要的任何属性：

```
final Span sendSpan = JcsmpTracingUtil.tracer
                         .spanBuilder(SERVICE_NAME + ” ” + SpanAttributes.MessagingOperation.SEND)
                       .setSpanKind(SpanKind.CLIENT)
                       .setAttribute(SpanAttributes.MessagingAttribute.DESTINATION_KIND.toString(),
                               SpanAttributes.MessageDestinationKind.TOPIC.toString())
                       .setAttribute(SpanAttributes.MessagingAttribute.IS_TEMP_DESTINATION.toString(), “true”)
                       //Set more attributes as needed
                       .setAttribute(“myKey”, “myValue” + ThreadLocalRandom.current().nextInt(1, 3))
                       .setParent(extractedContext) // set extractedContext as parent
                       .startSpan();
```

4. 把新上下文注入消息：

```
final SolaceJCSMPTextMapSetter setter = new SolaceJCSMPTextMapSetter();
final TextMapPropagator propagator = JcsmpTracingUtil.openTelemetry.getPropagators().getTextMapPropagator();
propagator.inject(Context.current(), message, setter);
```

5. 把消息发送到 Solace broker：

```
producer.send(message, topic);
```

就是这样！原文在此处附有一张示意图，展示从应用层实现手动埋点的细节（本文未转载该图）。

这种做法的优点是完全掌控生成 span 时包含哪些属性、以及 span 何时生成。开发者还可以控制生成与消息无关的其他自定义 span。但需要注意的是，这会给应用开发增加额外复杂度，而且 span 的生成顺序会变成一个实现细节。

> 💡 **译注**：为什么 broker 层的 span 非要有「专属 receiver」才能拿到？因为 OTel 的上下文传播只覆盖到消息的**元数据**（消息头里的 `traceparent` 之类），消息进入 broker 之后，入队、持久化、路由到哪个队列、重投了几次，这些状态只存在于 broker 自己的内部数据结构里，标准协议里没有对应的表达方式。厂商的 receiver 本质上是一个「翻译器 + 采集器」：它订阅 broker 内部的事件（或者读取日志／管理接口），按 OTel 的 Span 模型重新组织，再用 OTLP 送出。这也解释了为什么 OTel 的 messaging 语义约定至今只能给出属性命名建议、无法规定消息系统的内部行为——不同 broker 的「一次 hop」定义本来就不一样。

## 结论

总结一下，Solace PubSub+ Event Broker 是 EDA 系统中可用于通信的众多消息代理技术之一。OpenTelemetry 项目帮助我们回答系统在应用层和 API 层与可观测性相关的问题。broker 层的埋点则需要厂商定制，来定义 broker 内部哪些活动会生成 span。在 EDA 系统中生成 span 有两条路径：自动埋点与手动埋点。在 EDA 系统中使用 Solace PubSub+ Event Broker，你可以更清楚地看到在事务型事件的生命周期里，消息在 broker **内部**到底经历了什么。

关于如何为启用了分布式追踪的 event mesh 配置自动埋点与手动埋点应用，可以参考这份[分步教程](https://codelabs.solace.dev/codelabs/dt-otel)。想进一步了解 OTel 以及它如何融入分布式 EDA 系统，可以看这个短视频[系列](https://www.youtube.com/watch?v=jt5HLptVvbM)。如果你有兴趣了解 Solace 如何支持开源计划，请访问 Solace 的 [CNCF 资源](https://solace.com/resources/cncf)页面。

Happy coding!

**作者**

由 [Tamimi Ahmad，*Solace*](https://solace.com/blog/author/tamimi/) 贡献

---

## 总结

- **三层的分工要认清**：Application level 决定业务语义，API level 决定跨进程调用，broker level 决定消息在中间件里发生了什么；只做前两层，定位延迟与丢失时就只能靠猜。
- **「黑盒」的边界在协议里，不在工具里**：OTLP 能传 `traceparent`，但传不了 broker 内部的队列状态，所以 broker 层必须由厂商 receiver 补齐。
- **自动埋点优先，手动埋点兜底**：Java agent 零改造、覆盖 JMS 调用边缘；一旦需要给 span 加业务属性、或控制生成时机，就只能退到 SDK 手动埋点。
- **配置一次、复用到整个 mesh**：单台 broker 打开分布式追踪后，同一套配置可直接用于 event mesh 中其他 broker，这点在跨地域部署时省事很多。
- **注意 span 的顺序问题**：手动埋点下 span 的生成顺序属于实现细节，改代码顺序可能就改了 trace 形状，评审时要意识到这一点。
- 一句话：可观测性不是「接了 Collector 就完事」，链路末端那个没人埋点的组件，才是排障时最贵的一段。
