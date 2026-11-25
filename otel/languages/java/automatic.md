# Java 自动插桩

> 原文: https://opentelemetry.io/docs/languages/java/automatic/

Java Agent 是一个附加到任何 Java 8+ 应用程序的 JAR 文件，通过字节码注入自动采集遥测数据，无需修改代码。它专注于应用程序的"边界"：入站请求、出站 HTTP 调用、数据库调用等。

---

## 目录

- [快速开始](#快速开始)
- [配置](#配置)
- [声明式配置](#声明式配置)
- [注解](#注解)
- [扩展](#扩展)
- [性能](#性能)
- [支持的库与框架](#支持的库与框架)

---

## 快速开始

### 下载 Agent

从 [opentelemetry-java-instrumentation GitHub Releases](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases) 下载 `opentelemetry-javaagent.jar`，将其放置到合适的目录中。该 JAR 文件包含 Agent 本身及所有插桩库。

### 启动方式

**方式一：直接通过命令行参数**

```shell
java -javaagent:path/to/opentelemetry-javaagent.jar \
     -Dotel.service.name=your-service-name \
     -jar myapp.jar
```

**方式二：通过环境变量**

```shell
export JAVA_TOOL_OPTIONS="-javaagent:path/to/opentelemetry-javaagent.jar"
export OTEL_SERVICE_NAME="your-service-name"
java -jar myapp.jar
```

### Agent 配置方式

**通过 `-D` JVM 参数：**

```sh
java -javaagent:path/to/opentelemetry-javaagent.jar \
     -Dotel.service.name=your-service-name \
     -Dotel.traces.exporter=zipkin \
     -jar myapp.jar
```

**通过环境变量：**

```sh
OTEL_SERVICE_NAME=your-service-name \
OTEL_TRACES_EXPORTER=zipkin \
java -javaagent:path/to/opentelemetry-javaagent.jar \
     -jar myapp.jar
```

**通过 Java Properties 文件：**

```sh
java -javaagent:path/to/opentelemetry-javaagent.jar \
     -Dotel.javaagent.configuration-file=path/to/properties/file.properties \
     -jar myapp.jar
```

也可以通过环境变量 `OTEL_JAVAAGENT_CONFIGURATION_FILE` 指定配置文件路径。

### 调试

设置以下选项可启用调试日志（注意：日志量非常大）：

| 配置方式 | 值 |
|---|---|
| System Property | `otel.javaagent.debug=true` |
| 环境变量 | `OTEL_JAVAAGENT_DEBUG=true` |

### 后续步骤

完成自动插桩后，可以：
- 使用注解功能为特定方法添加自定义 Span
- 通过 OpenTelemetry API 添加手动插桩以采集自定义遥测数据

---

## 配置

### 配置来源优先级

从高到低：

1. System Properties（JVM 启动参数 `-D`）
2. 环境变量
3. 配置文件（Properties 文件）
4. 通过 `AutoConfigurationCustomizer#addPropertiesSupplier()` 提供的属性

### 环境变量命名规则

将 System Property 名称转换为环境变量：将所有字母改为大写，将 `.` 和 `-` 替换为 `_`。

示例：
```
otel.instrumentation.common.default-enabled
→
OTEL_INSTRUMENTATION_COMMON_DEFAULT_ENABLED
```

### 核心配置属性

| 用途 | System Property | 环境变量 |
|---|---|---|
| 指定配置文件路径 | `otel.javaagent.configuration-file` | `OTEL_JAVAAGENT_CONFIGURATION_FILE` |
| 加载扩展 | `otel.javaagent.extensions` | `OTEL_JAVAAGENT_EXTENSIONS` |
| 日志模式 | `otel.javaagent.logging` | `OTEL_JAVAAGENT_LOGGING` |
| 启用 AWS 资源提供程序 | `otel.resource.providers.aws.enabled` | `OTEL_RESOURCE_PROVIDERS_AWS_ENABLED` |
| 启用 GCP 资源提供程序 | `otel.resource.providers.gcp.enabled` | `OTEL_RESOURCE_PROVIDERS_GCP_ENABLED` |
| 启用 Azure 资源提供程序 | `otel.resource.providers.azure.enabled` | `OTEL_RESOURCE_PROVIDERS_AZURE_ENABLED` |

### 日志模式（`otel.javaagent.logging`）

| 值 | 说明 |
|---|---|
| `simple`（默认） | 将 INFO 及以上级别的日志写入 stderr |
| `none` | 抑制所有 Agent 输出 |
| `application` | 将 Agent 日志重定向到应用程序的 SLF4J Logger；支持 Spring Boot，但建议在生产使用前充分测试 |

### 扩展配置

`otel.javaagent.extensions` 接受逗号分隔的文件路径或目录路径。若指定目录，目录下的每个 JAR 文件都会被作为独立扩展加载。

### 重要说明

- 2.0+ 版本默认使用 `http/protobuf` 协议，而不是 `grpc`
- 云资源提供程序（AWS、GCP、Azure）默认禁用，必须显式开启

---

## 声明式配置

YAML 配置文件可以替代环境变量或 System Properties，在需要管理大量配置项或需要使用未通过环境变量暴露的设置时非常有用。详细内容请参考官方声明式配置文档页面。

---

## 注解

### 概述

`@WithSpan` 和 `@SpanAttribute` 注解允许以最少的代码改动为 Java 代码添加自定义追踪能力。

### 添加依赖

**Maven：**

```xml
<dependency>
  <groupId>io.opentelemetry.instrumentation</groupId>
  <artifactId>opentelemetry-instrumentation-annotations</artifactId>
  <version>2.30.0</version>
</dependency>
```

### `@WithSpan` 注解

为任意方法添加此注解，即可自动创建一个覆盖该方法执行过程的 Span，并自动捕获异常。默认 Span 名称为 `<className>.<methodName>`，可通过 `value` 参数覆盖。

```java
@WithSpan(kind = SpanKind.CLIENT, inheritContext = false, value = "my span name")
public void myMethod() { ... }
```

**参数说明：**

| 参数 | 默认值 | 说明 |
|---|---|---|
| `value` | `""` | 自定义 Span 名称 |
| `kind` | `INTERNAL` | SpanKind 枚举值 |
| `inheritContext` | `true` | 设为 `false` 可创建新的根 Context |

对于异步返回类型（`CompletableFuture`、Reactor `Mono`/`Flux`、RxJava 类型等），Span 将保持开启状态，直到 Future 完成。

### `@SpanAttribute` 注解

自动将方法参数值作为 Span 属性采集：

```java
@WithSpan
public void myMethod(
    @SpanAttribute("param1") String param1,
    @SpanAttribute("param2") long param2) { ... }
```

属性名称由注解的 `value` 参数决定；若未指定，则从编译时的参数名推断（需要在 `javac` 中传递 `-parameters` 参数）。

### 抑制或添加插桩（无需修改代码）

**排除特定方法：**

设置 `otel.instrumentation.opentelemetry-instrumentation-annotations.exclude-methods` 属性：

```
otel.instrumentation.opentelemetry-instrumentation-annotations.exclude-methods=my.package.MyClass[method1,method2]
```

**为无法修改的方法添加插桩：**

设置 `otel.instrumentation.methods.include` 属性（格式相同），指定方法名的所有重载版本都会被插桩：

```
otel.instrumentation.methods.include=my.package.MyClass[method1,method2]
```

---

## 扩展

### 概述

扩展（Extensions）是可插入 Java Agent 的插件，无需构建自定义发行版即可添加新能力。扩展可以：

- 添加新的插桩
- 自定义现有插桩
- 实现自定义 SDK 组件（采样器、导出器、传播器）
- 修改遥测处理流程

### 部署方式

| 方式 | 适用场景 |
|---|---|
| 运行时加载（`-Dotel.javaagent.extensions=...`） | 开发、测试 |
| 嵌入 Agent JAR | 生产环境 |

运行时加载支持逗号分隔的路径（文件或目录）。Agent 通过 Java 的 `ServiceLoader` 机制发现扩展组件。

**嵌入扩展到 Agent JAR（Gradle 示例）：**

Gradle 任务解包官方 Agent，将扩展 Shadow JAR 复制到其内部的 `extensions/` 目录，然后重新打包成单个 JAR。启动时无需额外参数。

### 编写扩展时的依赖管理

| 依赖范围 | 用途 |
|---|---|
| `compileOnly` | Agent 运行时提供的 API（SDK、插桩 API、javaagent-extension-api） |
| `compileOnly` | 需要插桩的应用程序类（如 Servlet API） |
| `implementation` | 扩展自身所需的外部库（会合并到 Shadow JAR 中） |

所有依赖必须打包到单个 Shadow JAR 中——不支持从独立 JAR 加载。

### 主要扩展点（SPI）

| SPI | 说明 |
|---|---|
| `AutoConfigurationCustomizerProvider` | 主要 SDK 自定义钩子；可添加 Span 处理器、设置 Span 限制、提供默认配置属性 |
| `InstrumenterCustomizerProvider` | 修改内置插桩（添加属性提取器、指标、Context 自定义器、Span 名称转换器），无需接触源码 |
| `ConfigurablePropagatorProvider` | 注册命名传播器，可通过 `otel.propagators` 引用 |
| `ConfigurableSamplerProvider` | 注册命名采样器，可通过 `otel.traces.sampler` 引用 |
| `ResourceProvider` | 贡献资源属性，自动与其他提供程序合并 |

使用 `@AutoService(SomeProvider.class)` 可自动生成 `META-INF/services/` 注册文件，无需手动创建。

### 配置规范

通过传入 SPI 方法的 `ConfigProperties` 参数访问配置。命名规范：

- 通用配置：`otel.*`
- 插桩专用配置：`otel.instrumentation.<name>.*`
- 扩展专用配置：`otel.instrumentation.myextension.enabled` 等

默认值可通过 `config.addPropertiesSupplier(...)` 注入。

> **注意：** 当使用声明式配置时，`AutoConfigurationCustomizerProvider` 及相关配置 SPI 的行为有所不同，或某些功能不适用。

---

## 性能

### 概述

Java Agent 在与应用程序相同的 JVM 中运行，会消耗 CPU、内存和网络资源。开销因环境而异——硬件、操作系统、JVM 版本、容器化方式和应用程序设计都会产生影响。没有一个通用的估算值，需要在自己的部署环境中实测。

### 降低开销的方法

- **采样追踪**：降低 Span 数量——参考采样器文档进行配置
- **禁用不需要的插桩**：`-Dotel.instrumentation.<name>.enabled=false`
- **增加堆内存**：`-Xmx<size>`，因为插桩会产生大量短生命周期对象
- **限制 `@WithSpan` 的使用范围**：大量使用会导致 Span 量激增，浪费资源
- **合理分配 Collector 资源**：若 Collector 与应用运行在同一主机，注意资源竞争

### 已知高开销场景

- 高频插桩（如 JDBC、Redis）会带来明显开销
- 高基数（High Cardinality）的指标标签会增加内存使用
- Debug 日志会同时增加磁盘写入和内存消耗
- 实验性功能可能增加额外开销（侧重功能而非性能）

### 性能问题排查步骤

1. 确认使用的是最新版本的 Agent 和 JVM
2. 若接近堆内存上限，增加内存配置
3. 若 CPU 饱和，考虑水平扩展
4. 调整或禁用指标和特定插桩
5. 检查手动插桩中是否存在不必要的 Span

### 性能测量方法

- 在测试环境中复现生产配置
- 在记录测量结果前，让 JVM 充分预热（JIT 编译需要时间稳定）
- 通过大量请求和多轮测试获取代表性样本
- 包含真实错误率（通常为 2%–10%）
- 每次测量之间只改变一个变量，以便隔离原因

**关键监控指标：**

| 指标 | 说明 |
|---|---|
| CPU 平均值和峰值 | CPU 使用率 |
| 总内存分配量 | 内存消耗 |
| GC 暂停时间 | 垃圾回收影响 |
| 启动时间（ms） | 应用启动耗时 |
| p95 服务延迟 | 尾部延迟 |
| 网络吞吐量 | 数据传输量 |

---

## 支持的库与框架

Java Agent 自动插桩支持广泛的库和框架。以下为各分类汇总（版本号为最低支持版本，除非另有说明）：

### HTTP 客户端

| 库 | 最低版本 |
|---|---|
| Apache HttpClient | 2.0+ |
| OkHttp | 2.2+ |
| JAX-RS Client | 1.1+ |
| Java HTTP Client | Java 11+ |
| Jetty HTTP Client | 9.2+ |
| AsyncHttpClient | 1.9+ |

所有 HTTP 客户端均会生成 HTTP 客户端 Span 和指标。

### HTTP 服务器

| 库/框架 | 备注 |
|---|---|
| ActiveJ | — |
| Akka HTTP | — |
| Armeria | — |
| Eclipse Grizzly | — |
| Helidon | 4.3+ |
| Ktor | — |
| Netty | — |
| Servlet-based 框架 | 多数提供 `http.route` 和服务器 Span/指标 |

### Web 框架

| 框架 | 备注 |
|---|---|
| Spring MVC | — |
| JAX-RS | — |
| Grails | — |
| Play MVC | — |
| Javalin | — |
| Finatra | — |
| Apache Struts | — |
| Apache Tapestry | — |
| Apache Wicket | — |

通常提供路由信息和 Controller Span。

### 消息队列

| 库 | 最低版本 | 备注 |
|---|---|---|
| Apache Kafka | 0.11+（Producer/Consumer/Streams/Connect） | — |
| Apache Pulsar | 2.8+ | — |
| RocketMQ | — | — |
| JMS | 1.1+ | — |
| NATS | 2.17.2+ | — |

所有消息库均会生成消息 Span。

### 数据库

| 库 | 最低版本 |
|---|---|
| JDBC | — |
| MongoDB | 3.1+ |
| Cassandra | 3.0+ |
| Redis（Jedis/Lettuce） | — |
| Elasticsearch | — |
| Couchbase | — |
| HBase | — |
| ClickHouse | — |
| InfluxDB | — |
| OpenSearch | — |

所有数据库库均会生成数据库客户端 Span 和指标。

### 连接池

| 库 | 最低版本 |
|---|---|
| HikariCP | 3.0+ |
| c3p0 | — |
| Apache DBCP | — |
| Alibaba Druid | — |
| Oracle UCP | — |

所有连接池库均会生成数据库连接池指标。

### RPC

| 库 | 最低版本 |
|---|---|
| gRPC | 1.6+ |
| Apache Thrift | 0.13+ |
| Apache Dubbo | 2.7+ |
| Armeria gRPC | — |

所有 RPC 库均会生成 RPC 客户端/服务器 Span 和指标。

### 云服务与生成式 AI

| 库/框架 | 最低版本 | 备注 |
|---|---|---|
| AWS SDK v1 | — | 生成 GenAI 客户端 Span 和指标 |
| AWS SDK v2 | — | 生成 GenAI 客户端 Span 和指标 |
| AWS Lambda | — | — |
| OpenAI Java SDK | 1.1+ | 生成 GenAI 客户端 Span 和指标 |

### 可观测性与日志

| 库 | 最低版本 | 备注 |
|---|---|---|
| Micrometer | 1.5+ | 默认禁用 |
| Dropwizard Metrics | 4.0+ | 默认禁用 |
| Log4j 1 | — | — |
| Log4j 2 | — | — |
| Logback | — | — |
| JUL（java.util.logging） | — | — |
| JBoss Log Manager | — | — |

### 并发与 Context 传播

| 库 | 备注 |
|---|---|
| Java Executors | Context 传播支持 |
| Kotlin Coroutines | Context 传播支持 |
| Akka/Pekko Actors | Context 传播支持 |
| Guava ListenableFuture | Context 传播支持 |

### 独立库插桩

许多库提供无需 Agent 即可使用的独立插桩模块（如 `opentelemetry-grpc-1.6`、`opentelemetry-kafka-clients-2.6`），标记为 "N/A" 的条目则必须使用 Java Agent。

> **注意：** 部分条目有版本上限限制，例如 Apache CXF JAX-RS 支持 3.2+（暂不支持 4.0+）。

---

## 相关资源

- [opentelemetry-java-instrumentation GitHub 仓库](https://github.com/open-telemetry/opentelemetry-java-instrumentation)
- [OpenTelemetry Java 文档](https://opentelemetry.io/docs/languages/java/)
- [支持的库完整列表（GitHub）](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/main/docs/supported-libraries.md)
