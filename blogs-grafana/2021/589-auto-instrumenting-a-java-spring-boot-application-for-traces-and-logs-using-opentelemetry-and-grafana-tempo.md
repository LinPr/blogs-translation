# 用 OpenTelemetry 与 Grafana Tempo 为 Java Spring Boot 应用自动埋点（traces 与 logs）

> 原文标题：Auto-instrumenting a Java Spring Boot application for traces and logs using OpenTelemetry and Grafana Tempo
> 原文链接：https://grafana.com/blog/auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo/
> 发布日期：2021-02-04

---

## 核心要点

- Java 自动埋点的全部代价是给 JVM 加一个参数：挂上 `opentelemetry-javaagent-all.jar`，并把 `-javaagent:` 写进 `JAVA_OPTS`，应用代码一行不改。
- 导出目标由四个环境变量决定：`OTEL_EXPORTER=otlp_span`、`OTEL_EXPORTER_OTLP_ENDPOINT=tempo:55680`、`OTEL_EXPORTER_OTLP_INSECURE=true`、`OTEL_RESOURCE_ATTRIBUTES=service.name=demo`。
- Tempo 在当时只是 key-value 存储、不自建索引，所以必须让日志里带上 traceId；OTel 通过 logger MDC instrumentation 自动把 traceId 注入日志格式串 `%X{traceId}` 实现这一点。
- 唯一的手写 Java 代码是一个 `RequestLoggingFilterConfig`，让 Spring 的 `CommonsRequestLoggingFilter` 把每个请求打出来，作者自己也没深究它是怎么生效的。
- 改进方向很明确：当时 LogQL 只能按路径做字符串过滤，如果改用 logfmt 结构化日志，就能写出 `| logfmt | path = "/api/users" | duration > 1s` 这样的查询。

## 导读

这篇文章回答的是「Java 应用想同时拿到 traces 和 logs，到底要改多少代码」。结论有点反直觉：traces 完全零改动，logs 也只差一个日志格式串。作者是 Go 背景、自陈对 Java 生态有畏惧感，所以整篇更像一份「照抄即可」的配方：挂 jar、设四个环境变量、配一条 `-Dlogging.pattern.console`。读完你会知道 Tempo 为什么必须配合带 traceId 的日志才能用、MDC 注入是自动完成的、以及当时的 LogQL 还差结构化解析这一步——这三点正是后来 trace-to-logs 体验的基础。

---

自动埋点（auto-instrumentation）是我此前没太多经验的领域。在 Grafana Labs，我们主要用 Go 开发，享受不到这种便利。不过社区对 Java 自动埋点的兴趣极大，于是我着手弄清楚，用这套崭新的 [OpenTelemetry 自动埋点](https://github.com/open-telemetry/opentelemetry-java-instrumentation)库能做到什么程度。

我们来深入这项技术，看看如何把 traces 卸到 [Tempo](https://grafana.com/oss/tempo/?pg=auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo&plcmt=in-text)，把 logs 送到 [Loki](https://grafana.com/oss/loki/?pg=auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo&plcmt=in-text)，凑成一个足够有说服力的自动埋点故事。

## 起步

我已经 5 年多没正经用 Java 做开发了，机器上没有 Java IDE，而 Bean、Tomcat 这类词让我有点发怵。从哪开始？幸运的是我找到一个在关系型数据库之上实现简单 RESTful API 的现成应用，并 fork 了它。本文全程跟着[这个仓库](https://github.com/joe-elliott/tempo-springboot-example)走，你可以随便 clone 下来一起玩。

## 配置自动埋点

要给应用做自动埋点，我只需要引用一个从 [OTel 仓库](https://github.com/open-telemetry/opentelemetry-java-instrumentation)下载的 jar 文件。我花了一些时间想搞清楚怎么通过 maven 拉取所需的库，但没能成功。如果你仔细看 [stack.yml 文件](https://github.com/joe-elliott/tempo-springboot-example/blob/master/stack.yml)，会看到这个 jar 是以挂载的方式进来的：

```
        volumes:
        - ./opentelemetry-javaagent-all.jar:/opentelemetry-javaagent-all.jar
```

然后通过 `JAVA_OPTS` 把对应的参数传给 JVM：

`JAVA_OPTS=-javaagent:/opentelemetry-javaagent-all.jar`

最后，需要告诉 OTel 库把 span 推到哪里。在我们的场景里用 Tempo，靠的是下面这些环境变量：

```
        environment:
            - OTEL_EXPORTER=otlp_span
            - OTEL_EXPORTER_OTLP_ENDPOINT=tempo:55680
            - OTEL_EXPORTER_OTLP_INSECURE=true
            - OTEL_RESOURCE_ATTRIBUTES=service.name=demo
```

我们会用 gRPC 把 span 推给 Tempo。把 insecure 设为 true 是因为这个 endpoint 上没有配 TLS。另外，`otlp_span` 明确告诉埋点层用 OTel proto 格式发送数据，并且只发 trace 数据。更多配置项可以去看[文档](https://github.com/open-telemetry/opentelemetry-java-instrumentation#configuration-parameters-subject-to-change)。

> 💡 **译注**：`-javaagent` 是 JVM 的字节码插桩入口，agent 在类加载时改写 `HttpServlet`、JDBC `Driver`、HTTP client 等库的方法，把 span 的创建与关闭织进去。这解释了为什么「零代码」能成立，也解释了它的边界：只有被 agent **识别为已知库**的调用才会产生 span，自研的 RPC 框架或冷门 SDK 就得手写或另加扩展。同时 `OTEL_EXPORTER` 这个变量名属于 2021 年初的早期 schema，后来统一成 `OTEL_TRACES_EXPORTER`，直接照抄旧文档会踩坑。

## 那日志呢？

Tempo 自身当时只是一个 [key value 存储](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo&plcmt=in-text)，依赖外部系统来索引和发现 trace。正因如此，我们需要应用里有某种日志，带上 trace id 和其他字段，才能方便地找到对应的 trace。另外，这些日志要被送到 Loki。

准备好见识 Java 魔法。

首先，我加了一个 [RequestLoggingFilterConfig](https://github.com/joe-elliott/tempo-springboot-example/blob/master/TianMiao/src/main/java/com/example/TianMiao/RequestLoggingFilterConfig.java)，因为网上是这么说的。我没有在任何地方引用这个文件，也没做其他代码改动。

接着往 `JAVA_OPTS` 里又念了几句咒语：

```
JAVA_OPTS= ...
    -Dlogging.level.org.springframework.web.filter.CommonsRequestLoggingFilter=DEBUG
    '-Dlogging.pattern.console=%d{yyyy-MM-dd HH:mm:ss} - %logger{36} - %msg traceID=%X{traceId} %n'
```

第一条让 `RequestLoggingFilter` 按预期把每个请求都记下来，第二条则[把日志行格式化成包含 trace id](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/master/docs/logger-mdc-instrumentation.md)。

我用 maven 重新构建 war 文件之后，Loki 里开始出现带 traceID 的日志行。（原文此处为 Loki 截图，抓取时丢失。）

我猜这跟 `@Bean` 或 `@Configuration` 注解有点关系。我没提问，Java 也没给答案。

> 💡 **译注**：`%X{traceId}` 是 logback 的 MDC 占位符。OTel 的 logger MDC instrumentation 会在每个请求处理线程上把当前 span 的 traceId/spanId 放进 MDC，日志框架打日志时就能顺手带出来——这是「用日志做 trace 索引」的全部机关。它依赖一个前提：日志打印发生在**同一个线程**内且 span 仍然有效；一旦你把工作丢进线程池又没做 context propagation，MDC 里就是空的，日志会丢失 traceId，trace→logs 跳转随之失效。

## 把一切串起来

现在 logs 在 Loki、traces 在 Tempo，我们可以很容易地搜到 trace，然后通过 Grafana 里一个顺手的链接直接跳过去。（原文此处为 Grafana 截图，抓取时丢失。）

再仔细看这条 trace，能看到不少有价值的信息，比如请求的路径和实际执行的查询。（原文此处为 trace 详情截图，抓取时丢失。）干得漂亮，OTel Java 的各位！

![零代码改动的自动埋点链路：javaagent 通过 `-javaagent` 挂进 JVM，span 用 OTLP/gRPC 推给 Tempo，Grafana 再把 trace 与 Loki 里的日志对上。](/images/posts/grafana/589-auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo/01-auto-instrumentation.svg)

![traces 与 logs 分头落库、在 Grafana 汇合：Tempo 不自建索引，靠日志行里的 traceId 完成 trace 的发现与跳转。](/images/posts/grafana/589-auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo/02-traces-logs.svg)

## 后续工作

这已经很酷了，但我们还能做得更好！如果你仔细看 Loki 的查询，它其实只是按路径过滤：

`{container_name="tomcat_service"} |= "/api/users"`

如果我们自己写[自定义的请求日志器](https://www.baeldung.com/spring-http-logging)，就可以用 logfmt 记下一堆字段，让 Loki 非常开心。借助 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo&plcmt=in-text) 的新扩展，我们本可以写出这样的查询：

`{container_name="tomcat_service"} | logfmt | path = "/api/users" | duration > 1s`

唉，改天再说吧！去看看[这个仓库](https://github.com/joe-elliott/tempo-springboot-example)，跟着主 readme 走一遍，自己试试！

## 更多关于 Tempo

想进一步了解 Tempo，可以看我的网络研讨会 [Getting started with tracing and Grafana Tempo](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo/?pg=blog&plcmt=in-text)，现在可以按需回看。你也可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=auto-instrumenting-a-java-spring-boot-application-for-traces-and-logs-using-opentelemetry-and-grafana-tempo&plcmt=in-text) 上免费获得 Tempo 的 open-beta 访问权限。我们有新的免费版和付费版 Grafana Cloud 套餐来适配各种用例——[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

---

## 总结

- **自动埋点买的是「覆盖率」，不是「语义」**：常见库的调用立刻有了 span，但业务含义（订单 ID、租户）仍需手工补 attribute，agent 只能猜框架，猜不到你的领域。
- **Tempo 要靠日志来索引**：它把 trace 当对象存，检索入口来自 traceId 的其他落点；所以「日志格式里带 `%X{traceId}`」不是可选项，而是这套架构的前提。
- **MDC 注入依赖线程模型**：同步请求处理天然安全，异步线程池是常见失效点，跨线程要显式传 context，否则日志会静默丢掉 traceId。
- **旧 schema 别照抄**：2021 年初的 `OTEL_EXPORTER`、`tempo:55680` 属于早期约定，端口与变量名后来都变过，迁到新版本时要按当前文档对齐。
- 一句话：Java 侧的自动埋点确实是「挂个 jar」的量级，真正需要设计的是 traces 与 logs 如何互链。
