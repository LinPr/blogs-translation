# 用 OpenTelemetry 观测你的 Spring Native Image 应用

> 原文标题：Observe your Spring Native Image application with OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2023/spring-native/>
> 发布日期：2023 年

---

## 核心要点

- 限制：不支持运行时字节码生成、反射需要预先配置、动态加载类受限
- 极快的启动速度：毫秒级启动，适合无服务器和容器化环境
- 更低的内存占用：比 JVM 模式节省大量内存
- 编译时分析：在编译期间分析代码，移除未使用的代码

## 导读

[OpenTelemetry Java Agent](https://opentelemetry.io/docs/zero-code/java/agent/) 是为 Java 应用做插桩的一种便捷且成熟的方式。然而，截至目前，[它还无法与 GraalVM Native Image 一起使用](https://github.com/oracle/graal/issues/1065)。（全文分 2 个小节展开。）

---

为了让你仍然能以简单无缝的方式对 Spring Boot Native Image 应用做插桩，OpenTelemetry Java 贡献者改进了现有的 OpenTelemetry Spring Boot Starter，使其能在 Spring Boot Native Image 应用中良好运行。请继续阅读了解更多！

> 💡 **译注**：GraalVM Native Image 是一种 AOT（Ahead-Of-Time，预先）编译技术，可将 Java 应用编译为原生可执行文件，启动快、内存占用低，但对运行时反射、动态字节码操作等支持有限，因此依赖字节码改写（bytecode instrumentation）的 Java Agent 难以直接使用。

## 近几个月的进展

OpenTelemetry Spring Boot Starter 允许在不使用字节码插桩的情况下为应用添加 OpenTelemetry。OpenTelemetry Java 贡献者正是利用这一点为 Spring Boot Native Image 做插桩。只需在项目中加入 starter 依赖，即可开箱即用地获得 logs（近几个月新增）、spans 和 metrics 的 OTLP 导出，以及对 Spring HTTP 框架的自动插桩（近几个月更新以兼容 Spring Boot 3）：

```xml
<dependencies>
  <dependency>
    <groupId>io.opentelemetry.instrumentation</groupId>
    <artifactId>opentelemetry-spring-boot-starter</artifactId>
    <version>1.32.0-alpha</version>
  </dependency>
</dependencies>
```

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OpenTelemetry 用于传输遥测数据的标准协议，支持通过 HTTP 和 gRPC 发送 traces、metrics、logs。

为了获得更全面的可见性，Starter 还可以与[插桩库](https://opentelemetry.io/docs/languages/java/instrumentation/)组合使用。为此，OpenTelemetry Java 贡献者改进了 JDBC（数据库）库和日志插桩库。例如，针对 Logback 日志库，他们添加了 GraalVM 配置，使该库能在 native 模式下工作[^1]。

此外，他们还致力于减少配置 Starter 日志和数据库插桩所需的工作量。例如，如果你的应用未声明 DataSource bean，只需在 `application.properties` 文件中添加两个属性即可启用数据库：

```properties
spring.datasource.url=jdbc:otel:h2:mem:db
spring.datasource.driver-class-name=io.opentelemetry.instrumentation.jdbc.OpenTelemetryDriver
```

了解更多请参阅 [Spring Boot Starter](https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/)。你可以使用 [opentelemetry-java-examples/spring-native](https://github.com/open-telemetry/opentelemetry-java-examples/tree/6f6e932bbeb8f7826dfe2ade71c901271ea76091/spring-native?from_branch=main) 运行一个 Spring Boot Native Image 应用，并查看生成的日志以及 HTTP 和数据库遥测数据。

最后，OpenTelemetry Java 贡献者还在 OpenTelemetry Java 项目中添加了 GraalVM Native 自动化测试，以检测与 native 模式执行相关的回归。

## 下一步？

OpenTelemetry Java 贡献者期望能够实现日志和数据库插桩的自动化配置。

如果你尝试使用 OpenTelemetry Spring Boot Starter，欢迎通过 [GitHub discussions](https://github.com/open-telemetry/opentelemetry-java/discussions) 或 [#otel-java](https://cloud-native.slack.com/archives/C014L2KCTE3) [CNCF Slack](https://slack.cncf.io) 频道分享你的想法和经验。

[^1]:
    Spring Boot Native Image 应用[不支持 Log4j2 日志库](https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-with-GraalVM)。

---

## 总结

**关键结论**

- 限制：不支持运行时字节码生成、反射需要预先配置、动态加载类受限
- 极快的启动速度：毫秒级启动，适合无服务器和容器化环境
- 更低的内存占用：比 JVM 模式节省大量内存

**行文脉络**

- 近几个月的进展
- 下一步？

*（本段由正文结构与核心要点自动整理。）*
