# 用 OpenTelemetry Java Instrumentation Agent 采集 Spring Boot 指标

> 原文标题：How to capture Spring Boot metrics with the OpenTelemetry Java Instrumentation Agent
> 原文链接：https://grafana.com/blog/how-to-capture-spring-boot-metrics-with-the-opentelemetry-java-instrumentation-agent/
> 发布日期：2022-05-05

---

## 核心要点

- 采集 Spring Boot 指标不必用 Prometheus Java Client，OpenTelemetry Java agent 也能把 Spring 的指标直接以 OpenTelemetry 格式暴露出来。
- Agent **默认关闭指标**，必须显式设置 `OTEL_METRICS_EXPORTER=otlp`，否则只有 traces。
- 只挂 agent 会丢掉 Spring 原有指标（`logback_events_total`、自定义的 `greetings_total`），因为 agent 把 `OpenTelemetryMeterRegistry` 注册到了 Micrometer 的 `Metrics.globalRegistry`，而 Spring 用的是自己注入的 registry 实例。
- 修复办法是十几行 `@Bean` 代码：从 `Metrics.globalRegistry` 摘掉 `OpenTelemetryMeterRegistry`，再作为 Spring bean 暴露出来，让 Spring 在依赖注入时把它装进自己的 registry。
- `micrometer-registry-prometheus`（`runtime` scope）只是过渡手段；最终形态是应用只发 OTLP，Collector 负责对外暴露 Prometheus 端点（`8889`）。

## 导读

这是一篇逐阶段演进的实操文：先让 Spring Boot 用 Micrometer + Prometheus registry 暴露 `/actuator/prometheus`，再在中间插一个 OpenTelemetry Collector，最后把应用切成 OTLP 直发。真正有价值的是最后一节——为什么「挂上 agent 就完事」会悄悄丢掉业务指标，以及 Micrometer 的 `globalRegistry` 与 Spring 依赖注入之间的那处错位该怎么补。整条链路跑通后，应用侧对后端形态完全无感。

---

> *说明：当前版本的 OpenTelemetry Java instrumentation agent 会自动采集 Spring Boot 的 Micrometer 指标，不再需要手动桥接 OpenTelemetry 与 Micrometer。*

在此前的一篇博客中，Adam Quan 对[如何为 Spring Boot 应用搭建可观测性](https://grafana.com/blog/2022/04/26/set-up-and-observe-a-spring-boot-application-with-grafana-cloud-prometheus-and-opentelemetry/?pg=how-to-capture-spring-boot-metrics-with-the-opentelemetry-java-instrumentation-agent&plcmt=in-text)做了很好的入门介绍。在指标方面，Adam 使用了 [Prometheus Java Client 库](https://github.com/prometheus/client_java)，并演示了如何用 [exemplar](https://grafana.com/docs/grafana/latest/basics/exemplars/?pg=blog&plcmt=body-txt)把指标和 traces 关联起来。

不过，Prometheus Java Client 库并不是从 [Spring Boot](https://spring.io/projects/spring-boot) 应用中拿到指标的唯一方式。另一种选择是使用 [OpenTelemetry Java instrumentation agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation)，把 Spring 的指标直接以 OpenTelemetry 格式暴露出来。

这篇博客演示如何用 OpenTelemetry Java instrumentation agent 采集 Spring Boot 指标。

## 搭建示例应用

我们全程用一个简单的 Hello World REST 服务作为示例应用。源码取自 Spring 官方 [Building a RESTful Web Service](https://spring.io/guides/gs/rest-service/) 指南中[示例代码](https://github.com/spring-guides/gs-rest-service.git)的 `./complete/` 目录。

```
git clone https://github.com/spring-guides/gs-rest-service.git
cd gs-rest-service/complete/
./mvnw clean package
java -jar target/rest-service-complete-0.0.1-SNAPSHOT.jar
```

应用在 8080 端口暴露一个 REST 服务，你可以用它向不同的名字打招呼，比如 <http://localhost:8080/greeting?name=Grafana>。此时它还没有暴露任何指标。

## 暴露 Prometheus 指标端点

第一步，我们在示例应用里启用指标，并直接以 Prometheus 格式暴露。这一步还不会用到 OpenTelemetry Java instrumentation agent。

需要在 `pom.xml` 里增加两个依赖：

```
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-actuator</artifactId>
</dependency>
<dependency>
  <groupId>io.micrometer</groupId>
  <artifactId>micrometer-registry-prometheus</artifactId>
  <scope>runtime</scope>
</dependency>
```

`spring-boot-starter-actuator` 提供指标 API 和一批开箱即用的指标，底层用的是 Micrometer 指标库。`micrometer-registry-prometheus` 则用于把 Micrometer 指标以 Prometheus 格式暴露出来。

接下来需要启用 Prometheus 端点。创建 `./src/main/resources/application.properties`，写入下面这一行：

```
management.endpoints.web.exposure.include=prometheus
```

重新编译并重启应用后，你会在 <http://localhost:8080/actuator/prometheus> 看到指标。开箱即用的指标包括一些 JVM 指标（如 `jvm_gc_pause_seconds`）、一些来自日志框架的指标（如 `logback_events_total`），以及一些来自 REST 端点的指标（如 `http_server_requests`）。

最后，我们想要一个自定义指标来练手。自定义指标必须注册到由 Spring Boot 提供的 `MeterRegistry` 上。所以第一步是把 `MeterRegistry` 注入到 `GreetingController`，比如通过构造器注入：

```
// ...
import io.micrometer.core.instrument.MeterRegistry;

@RestController
public class GreetingController {

  // ...
  private final MeterRegistry registry;

  // Use constructor injection to get the MeterRegistry
  public GreetingController(MeterRegistry registry) {
    this.registry = registry;
  }

  // ...
}
```

现在可以加自定义指标了。我们创建一个 `Counter`，按名字统计打招呼的调用次数，把它加到 `greeting()` 这个 REST 端点已有的实现里：

```
@GetMapping("/greeting")
public Greeting greeting(@RequestParam(value = "name", defaultValue = "World") String name){

  // Add a counter tracking the greeting calls by name
  registry.counter("greetings.total", "name", name).increment();

  // ...
}
```

试一下：重新编译并重启应用，然后用不同的名字调用 greeting 端点，比如 <http://localhost:8080/greeting?name=Grafana>。在 <http://localhost:8080/actuator/prometheus> 上你会看到指标 `greetings_total`，按名字统计调用次数：

```
# HELP greetings_total··
# TYPE greetings_total counter
greetings_total{name="Grafana",} 2.0
greetings_total{name="Prometheus",} 1.0
```

注意，把用户输入当作 label 值通常是个坏主意，这很容易导致[基数爆炸](https://grafana.com/blog/2022/02/15/what-are-cardinality-spikes-and-why-do-they-matter/?pg=how-to-capture-spring-boot-metrics-with-the-opentelemetry-java-instrumentation-agent&plcmt=in-text)（也就是每个名字都创建一条新指标）。不过在我们的示例里这样很方便，因为它给了我们一个试验不同 label 值的简单途径。

## 把 OpenTelemetry Collector 放到中间

[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 是一个用于接收、处理和导出遥测数据的组件。它通常位于中间，一边是待监控的应用，另一边是监控后端。

下一步，我们配置一个 OpenTelemetry Collector，从 Prometheus 端点抓取指标，再以 Prometheus 格式暴露出来。

下图是这个阶段的链路形态，注意此时应用侧仍然是 Prometheus 抓取：

![三个阶段的演进：应用直接暴露 Prometheus 端点；Collector 用 prometheus receiver 抓取后再用 prometheus exporter 暴露；最后应用改由 agent 通过 OTLP 推送，Collector 只负责转换出口格式。](/images/posts/grafana/917-how-to-capture-spring-boot-metrics-with-the-opentelemetry-java-instrumentation-agent/01-pipeline-stages.svg)

到这里为止，除了多出一个 OpenTelemetry Collector 基础设施组件之外，功能上没有任何新增。Collector 在 8889 端口暴露的指标，应当与应用在 8080 端口暴露的指标完全一致。

从 <https://github.com/open-telemetry/opentelemetry-collector-releases/releases> 下载最新的 `otelcol_*.tar.gz` 发行包并解压，里面应该有一个名为 `otelcol` 的可执行文件。写作时最新版本是 [otelcol\_0.47.0\_linux\_amd64.tar.gz](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.47.0/otelcol_0.47.0_linux_amd64.tar.gz)。

创建配置文件 `config.yaml`，内容如下：

```
receivers:
    prometheus:
        config:
            scrape_configs:
                - job_name: "example"
                  scrape_interval: 5s
                  metrics_path: "/actuator/prometheus"
                  static_configs:
                      - targets: ["localhost:8080"]

processors:
    batch:

exporters:
    prometheus:
        endpoint: "localhost:8889"

service:
    pipelines:
        metrics:
            receivers: [prometheus]
            processors: [batch]
            exporters: [prometheus]
```

现在运行 Collector：

```
./otelcol --config=config.yaml
```

你可以在 <http://localhost:8889/metrics> 访问这些指标。

## 挂上 OpenTelemetry Java instrumentation agent

现在可以动手把应用从「暴露 Prometheus 指标」切换为「直接提供 OpenTelemetry 指标」了。我们会去掉应用里的 Prometheus 端点，改用 OpenTelemetry Java instrumentation agent 来暴露指标。

首先，必须把 OpenTelemetry Collector 的接收端从「抓取 Prometheus 端点」重新配置为使用 OpenTelemetry Line Protocol（otlp）：

```
receivers:
    otlp:
        protocols:
            grpc:
            http:

processors:
    batch:

exporters:
    prometheus:
        endpoint: "localhost:8889"

service:
    pipelines:
        metrics:
            receivers: [otlp]
            processors: [batch]
            exporters: [prometheus]
```

接着，从 <https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases> 下载最新版本的 OpenTelemetry Java instrumentation agent。Agent 默认禁用指标，所以需要设置环境变量 `OTEL_METRICS_EXPORTER=otlp` 来启用。然后带上 agent 重启示例应用：

```
export OTEL_METRICS_EXPORTER=otlp
java -javaagent:./opentelemetry-javaagent.jar -jar ./target/rest-service-complete-0.0.1-SNAPSHOT.jar
```

大约一分钟后，你会看到 Collector 又在 <http://localhost:8889/metrics> 上暴露指标了。不过这一次，指标是直接通过 OpenTelemetry Line Protocol 送到 Collector 的，应用自己的 Prometheus 端点不再参与。现在你可以删掉 `application.properties` 里的 Prometheus 端点配置，并从 `pom.xml` 里移除 `micrometer-registry-prometheus` 依赖。

但如果你仔细看，会发现这些指标和之前暴露的不一样了。

## 桥接 OpenTelemetry 与 Micrometer

现在在 Collector 里看到的指标来自 OpenTelemetry Java instrumentation agent 本身，**不是**原本由 Spring Boot 应用维护的那些指标。Agent 在 REST 端点调用上给出的开箱即用指标确实不错，比如 `http_server_duration`。但有一些指标明显缺失，比如原本由 Spring 框架提供的 `logback_events_total`；我们的自定义指标 `greetings_total` 也不见了。

要理解原因，得看看 Spring Boot 指标内部是怎么工作的。Spring 使用 [Micrometer](https://micrometer.io/) 作为指标库。Micrometer 为应用开发者提供通用 API，同时为厂商提供灵活的 meter registry，以便把指标暴露到各自特定的监控后端。

在上面的第一步里，我们用的是 [Prometheus meter registry](https://github.com/micrometer-metrics/micrometer/tree/main/implementations/micrometer-registry-prometheus)，也就是 Micrometer 中面向 Prometheus 暴露指标的 registry。

用 OpenTelemetry Java instrumentation agent 采集 Micrometer 指标*几乎*可以开箱即用：agent 能检测到 Micrometer，并即时注册一个 `OpenTelemetryMeterRegistry`。

不幸的是，agent 注册到的是 Micrometer 的 `Metrics.globalRegistry`，而 Spring 通过依赖注入使用自己的 registry 实例。如果 `OpenTelemetryMeterRegistry` 落进了错误的 `MeterRegistry` 实例，Spring 就不会用到它。

下图是这处错位：registry 有两个入口，agent 走的是全局的，Spring 只认自己注入的那个。

![修复前 agent 把 OpenTelemetryMeterRegistry 注册到 Metrics.globalRegistry，Spring 的注入实例里没有它，Micrometer 指标因此到不了 OTLP；修复后把它摘出来作为 Spring bean 暴露，Spring 就会在装配 registry 时把它包含进去。](/images/posts/grafana/917-how-to-capture-spring-boot-metrics-with-the-opentelemetry-java-instrumentation-agent/02-registry-bridge.svg)

要修正这一点，我们需要把 OpenTelemetry 的 `OpenTelemetryMeterRegistry` 作为 Spring bean 暴露出来，这样 Spring 在建立依赖注入时就能正确地注册它。在 Spring Boot 应用里加入下面这段代码即可：

```
@SpringBootApplication
public class RestServiceApplication {

  // Unregister the OpenTelemetryMeterRegistry from Metrics.globalRegistry and make it available
  // as a Spring bean instead.
  @Bean
  @ConditionalOnClass(name = "io.opentelemetry.javaagent.OpenTelemetryAgent")
  public MeterRegistry otelRegistry() {
    Optional<MeterRegistry> otelRegistry = Metrics.globalRegistry.getRegistries().stream()
        .filter(r -> r.getClass().getName().contains("OpenTelemetryMeterRegistry"))
        .findAny();
    otelRegistry.ifPresent(Metrics.globalRegistry::remove);
    return otelRegistry.orElse(null);
  }

  // ...
}
```

上面的代码把 `OpenTelemetryMeterRegistry` 从 Micrometer 的 `Metrics.globalRegistry` 中注销，转而作为 Spring bean 暴露。它只在 agent 被挂上时才会执行，这是通过 `@ConditionalOnClass` 注解实现的。

重新编译并重启应用之后，所有指标都会提供给 OpenTelemetry Collector，包括全部原有的 Spring Boot 指标和我们的自定义指标 `greetings_total`。

有些信息是冗余的，你甚至可以对比 Spring Boot 提供的 `http_server_requests` 与 OpenTelemetry Java instrumentation agent 添加的 `http_server_duration`。

> 💡 **译注**：为什么这里必须写代码而不能靠配置？因为「谁拥有 registry」是个所有权问题，不是开关问题。Micrometer 的设计是：库作者往 `MeterRegistry` 里注册 meter，具体的 registry 实现决定把数据发往何处。Spring Boot 自动配置时会自建一个 CompositeMeterRegistry 并注入给业务代码，而 agent 是运行期动态织入的，它只能看到 Micrometer 的静态全局入口 `Metrics.globalRegistry`。两者在同一个 JVM 里各持一份 registry，数据自然就分叉了。把 registry 从全局摘下来、交给 Spring 的容器管理，等于把「两个所有者」合并成一个——这也是后来 agent 版本直接内建该行为的根本原因。

## 小结

这篇博客演示了如何用 OpenTelemetry Java instrumentation agent 采集 Spring Boot 指标。我们先以 Prometheus 格式暴露 Spring Boot 指标，然后把 OpenTelemetry Collector 放到中间，接着把示例应用从暴露 Prometheus 改为直接暴露 OpenTelemetry line protocol。

最后，我们点出了需要加到 Java 应用里的那几行代码，用来把 Spring Boot 的 Micrometer 指标桥接到 OpenTelemetry Java instrumentation agent 提供的 `OpenTelemetryMeterRegistry`。

*Grafana Cloud 是上手 metrics、logs、traces 和 dashboard 最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

## 总结

- **最终形态**：应用只负责通过 OTLP 把指标推给 Collector，对外暴露什么格式由 Collector 的 exporter 决定，后端换型不需要动应用。
- **Agent 默认不采指标**：`OTEL_METRICS_EXPORTER=otlp` 是必需项，忘设的话接上 agent 后指标会「凭空消失」，排查时先看这个环境变量。
- **缺指标先查 registry**：`greetings_total`、`logback_events_total` 消失不是 agent 不支持 Micrometer，而是 registry 实例不匹配；用 `@ConditionalOnClass` 保护的那段 bean 代码可以精准修复，且不影响未挂 agent 的构建。
- **注意版本演进**：文首的说明指出新版 agent 已自动采集 Micrometer 指标，这套手工桥接属于历史方案，照抄前先确认 agent 版本。
- **避开反模式**：示例刻意用用户名做 label 只是为了演示方便，真实场景会直接造成基数爆炸。
