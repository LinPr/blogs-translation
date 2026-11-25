# Java Exporter 配置

> 原文: https://opentelemetry.io/docs/languages/java/exporters/

## 概述

Exporter（导出器）负责将遥测数据发送到可观测性后端或目的地。OpenTelemetry Java SDK 提供了多种 Exporter 实现，涵盖追踪（Traces）、指标（Metrics）和日志（Logs）三大信号类型。

推荐在生产环境中使用 OpenTelemetry Collector，将遥测数据先发送到 Collector，再由 Collector 转发到后端（如 Jaeger、Zipkin、Prometheus 等）。

---

## 核心 SDK 依赖

```xml
<!-- Maven -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-sdk</artifactId>
  <version>1.64.0</version>
</dependency>
```

```kotlin
// Gradle
implementation("io.opentelemetry:opentelemetry-sdk:1.64.0")
```

---

## Exporter 类型总览

### Span Exporter（追踪导出器）

| 类名 | Artifact |
|---|---|
| `OtlpHttpSpanExporter` | `opentelemetry-exporter-otlp:1.64.0` |
| `OtlpGrpcSpanExporter` | `opentelemetry-exporter-otlp:1.64.0` |
| `LoggingSpanExporter` | `opentelemetry-exporter-logging:1.64.0` |
| `OtlpJsonLoggingSpanExporter` | `opentelemetry-exporter-logging-otlp:1.64.0` |
| `OtlpStdoutSpanExporter` | `opentelemetry-exporter-logging-otlp:1.64.0` |
| `ZipkinSpanExporter` | `opentelemetry-exporter-zipkin:1.64.0` |
| `KafkaSpanExporter` | `opentelemetry-kafka-exporter:1.59.0-alpha` |

### Metric Exporter（指标导出器）

| 类名 | Artifact |
|---|---|
| `OtlpHttpMetricExporter` | `opentelemetry-exporter-otlp:1.64.0` |
| `OtlpGrpcMetricExporter` | `opentelemetry-exporter-otlp:1.64.0` |
| `LoggingMetricExporter` | `opentelemetry-exporter-logging:1.64.0` |
| `OtlpJsonLoggingMetricExporter` | `opentelemetry-exporter-logging-otlp:1.64.0` |
| `PrometheusHttpServer`（Reader） | `opentelemetry-exporter-prometheus:1.64.0-alpha` |

### Log Record Exporter（日志导出器）

| 类名 | Artifact |
|---|---|
| `OtlpHttpLogRecordExporter` | `opentelemetry-exporter-otlp:1.64.0` |
| `OtlpGrpcLogRecordExporter` | `opentelemetry-exporter-otlp:1.64.0` |
| `SystemOutLogRecordExporter` | `opentelemetry-exporter-logging:1.64.0` |
| `OtlpJsonLoggingLogRecordExporter` | `opentelemetry-exporter-logging-otlp:1.64.0` |

> **注意：** `OtlpJsonLoggingLogRecordExporter` 可能引发无限循环（JUL → SLF4J → Logback → OTel appender），使用时需格外小心。

---

## OTLP Exporter

OTLP（OpenTelemetry Protocol）导出器是官方推荐的导出方式，完整支持 OTel 数据模型，无数据损失。

### Maven/Gradle 依赖

```xml
<!-- Maven -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-exporter-otlp</artifactId>
  <version>1.64.0</version>
</dependency>
```

```kotlin
// Gradle
implementation("io.opentelemetry:opentelemetry-exporter-otlp:1.64.0")
```

### OTLP Sender 实现

OTLP 导出器支持三种底层发送器实现：

| Artifact | 传输协议 | 是否默认 |
|---|---|---|
| `opentelemetry-exporter-sender-okhttp:1.64.0` | gRPC + HTTP/protobuf | 是 |
| `opentelemetry-exporter-sender-jdk:1.64.0` | HTTP/protobuf（需 Java 11+） | 否 |
| `opentelemetry-exporter-sender-grpc-managed-channel:1.64.0` | gRPC | 否 |

如需切换 Sender，排除默认的 OkHttp 依赖，添加目标 Sender 依赖即可。

### 编程方式配置 OTLP Exporter

#### Span Exporter（HTTP）

```java
OtlpHttpSpanExporter spanExporter = OtlpHttpSpanExporter.builder()
    .setEndpoint("http://localhost:4318/v1/traces")
    .addHeader("api-key", "value")
    .setTimeout(Duration.ofSeconds(10))
    .build();
```

#### Span Exporter（gRPC）

```java
OtlpGrpcSpanExporter spanExporter = OtlpGrpcSpanExporter.builder()
    .setEndpoint("http://localhost:4317")
    .addHeader("api-key", "value")
    .setTimeout(Duration.ofSeconds(10))
    .build();
```

#### Metric Exporter（HTTP）

```java
OtlpHttpMetricExporter metricExporter = OtlpHttpMetricExporter.builder()
    .setEndpoint("http://localhost:4318/v1/metrics")
    .addHeader("api-key", "value")
    .setTimeout(Duration.ofSeconds(10))
    .build();
```

#### Log Record Exporter（HTTP）

```java
OtlpHttpLogRecordExporter logExporter = OtlpHttpLogRecordExporter.builder()
    .setEndpoint("http://localhost:4318/v1/logs")
    .addHeader("api-key", "value")
    .setTimeout(Duration.ofSeconds(10))
    .build();
```

### OTLP 认证

#### 静态请求头（API Key）

```java
// 推荐从环境变量读取，不要硬编码
OtlpHttpSpanExporter exporter = OtlpHttpSpanExporter.builder()
    .addHeader("api-key", System.getenv("OTEL_API_KEY"))
    .build();
```

#### 动态请求头（JWT 等需要定期刷新的 Token）

```java
OtlpHttpSpanExporter exporter = OtlpHttpSpanExporter.builder()
    .setHeaders(() -> {
        Map<String, String> headers = new HashMap<>();
        headers.put("Authorization", "Bearer " + getJwtToken());
        return headers;
    })
    .build();
```

### 环境变量配置 OTLP Exporter

`{signal}` 可替换为 `traces`、`metrics` 或 `logs`。信号特定属性会覆盖通用属性。

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `grpc`（Java Agent/Spring Boot 使用 `http/protobuf`） | 传输协议 |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://localhost:4317`（gRPC）/ `http://localhost:4318`（HTTP） | 端点地址 |
| `OTEL_EXPORTER_OTLP_{SIGNAL}_ENDPOINT` | 同上，HTTP 协议自动追加 `/v1/{signal}` | 信号级端点 |
| `OTEL_EXPORTER_OTLP_HEADERS` | — | 请求头，格式：`key=value,key=value` |
| `OTEL_EXPORTER_OTLP_{SIGNAL}_HEADERS` | — | 信号级请求头 |
| `OTEL_EXPORTER_OTLP_COMPRESSION` | 无 | 压缩方式，可选 `gzip` |
| `OTEL_EXPORTER_OTLP_TIMEOUT` | `10000` ms | 超时时间 |
| `OTEL_EXPORTER_OTLP_CERTIFICATE` | 平台信任库 | 证书路径 |
| `OTEL_EXPORTER_OTLP_CLIENT_KEY` | 无 | 客户端私钥路径 |
| `OTEL_EXPORTER_OTLP_CLIENT_CERTIFICATE` | 无 | 客户端证书路径 |
| `OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE` | `CUMULATIVE` | 可选 `DELTA`、`LOWMEMORY` |
| `OTEL_EXPORTER_OTLP_METRICS_DEFAULT_HISTOGRAM_AGGREGATION` | `EXPLICIT_BUCKET_HISTOGRAM` | 默认直方图聚合方式 |
| `OTEL_JAVA_EXPORTER_OTLP_RETRY_DISABLED` | `false`（启用重试） | 是否禁用重试 |

#### 重试机制

OTLP 导出器默认启用重试，使用带抖动的指数退避策略。如需精细控制 `RetryPolicy`，需通过编程方式配置。

---

## Zipkin Exporter

### Maven/Gradle 依赖

```xml
<!-- Maven -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-exporter-zipkin</artifactId>
  <version>1.64.0</version>
</dependency>
```

```kotlin
// Gradle
implementation("io.opentelemetry:opentelemetry-exporter-zipkin:1.64.0")
```

### 编程方式配置

```java
ZipkinSpanExporter zipkinExporter = ZipkinSpanExporter.builder()
    .setEndpoint("http://localhost:9411/api/v2/spans")
    .build();

SdkTracerProvider tracerProvider = SdkTracerProvider.builder()
    .addSpanProcessor(BatchSpanProcessor.builder(zipkinExporter).build())
    .build();
```

### 环境变量配置

| 环境变量 | 默认值 |
|---|---|
| `OTEL_EXPORTER_ZIPKIN_ENDPOINT` | `http://localhost:9411/api/v2/spans` |

### Spring Boot 自动配置（properties 方式）

```yaml
otel:
  exporter:
    zipkin:
      enabled: true  # 默认: true
```

### Spring Boot 声明式配置

```yaml
otel:
  tracer_provider:
    processors:
      - batch:
          exporter:
            zipkin:
              endpoint: http://localhost:9411/api/v2/spans
```

---

## Prometheus Exporter

Prometheus 导出器作为 `MetricReader`（`PrometheusHttpServer`）使用，会启动一个 HTTP 服务器供 Prometheus 抓取指标。

### Maven/Gradle 依赖

```xml
<!-- Maven -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-exporter-prometheus</artifactId>
  <version>1.64.0-alpha</version>
</dependency>
```

```kotlin
// Gradle
implementation("io.opentelemetry:opentelemetry-exporter-prometheus:1.64.0-alpha")
```

### 编程方式配置

```java
PrometheusHttpServer prometheusServer = PrometheusHttpServer.builder()
    .setHost("localhost")
    .setPort(9464)
    .build();

SdkMeterProvider meterProvider = SdkMeterProvider.builder()
    .registerMetricReader(prometheusServer)
    .build();
```

### 环境变量配置

| 环境变量 | 默认值 |
|---|---|
| `OTEL_EXPORTER_PROMETHEUS_PORT` | `9464` |
| `OTEL_EXPORTER_PROMETHEUS_HOST` | `0.0.0.0` |

---

## Console / Logging Exporter

控制台导出器用于开发调试，将遥测数据输出到控制台或日志系统。

### Maven/Gradle 依赖

```xml
<!-- Maven -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-exporter-logging</artifactId>
  <version>1.64.0</version>
</dependency>

<!-- OTLP JSON 格式 -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-exporter-logging-otlp</artifactId>
  <version>1.64.0</version>
</dependency>
```

```kotlin
// Gradle
implementation("io.opentelemetry:opentelemetry-exporter-logging:1.64.0")
implementation("io.opentelemetry:opentelemetry-exporter-logging-otlp:1.64.0")
```

### 可用的 Logging Exporter 类

| 类名 | 说明 |
|---|---|
| `LoggingSpanExporter` | 以日志形式输出 span |
| `LoggingMetricExporter` | 以日志形式输出 metric |
| `SystemOutLogRecordExporter` | 输出日志记录到 stdout |
| `OtlpJsonLoggingSpanExporter` | 以 OTLP JSON 格式输出 span |
| `OtlpJsonLoggingMetricExporter` | 以 OTLP JSON 格式输出 metric |
| `OtlpJsonLoggingLogRecordExporter` | 以 OTLP JSON 格式输出日志记录（注意无限循环风险） |
| `OtlpStdoutSpanExporter` | 输出 OTLP JSON 到 stdout |

### 通过环境变量启用 Console Exporter

```sh
export OTEL_TRACES_EXPORTER=console
export OTEL_METRICS_EXPORTER=console
export OTEL_LOGS_EXPORTER=console
```

---

## SDK 完整配置示例

### 编程方式完整配置

```java
// 1. 定义 Resource
Resource resource = Resource.getDefault().toBuilder()
    .put(ServiceAttributes.SERVICE_NAME, "my-service")
    .build();

// 2. 配置 Tracer Provider（含 OTLP Span Exporter）
OtlpGrpcSpanExporter spanExporter = OtlpGrpcSpanExporter.builder()
    .setEndpoint("http://localhost:4317")
    .build();

SdkTracerProvider tracerProvider = SdkTracerProvider.builder()
    .setResource(resource)
    .addSpanProcessor(BatchSpanProcessor.builder(spanExporter).build())
    .build();

// 3. 配置 Meter Provider（含 OTLP Metric Exporter）
OtlpGrpcMetricExporter metricExporter = OtlpGrpcMetricExporter.builder()
    .setEndpoint("http://localhost:4317")
    .build();

SdkMeterProvider meterProvider = SdkMeterProvider.builder()
    .setResource(resource)
    .registerMetricReader(
        PeriodicMetricReader.builder(metricExporter)
            .setInterval(Duration.ofSeconds(60))
            .build()
    )
    .build();

// 4. 配置 Logger Provider（含 OTLP Log Exporter）
OtlpGrpcLogRecordExporter logExporter = OtlpGrpcLogRecordExporter.builder()
    .setEndpoint("http://localhost:4317")
    .build();

SdkLoggerProvider loggerProvider = SdkLoggerProvider.builder()
    .setResource(resource)
    .addLogRecordProcessor(
        BatchLogRecordProcessor.builder(logExporter).build()
    )
    .build();

// 5. 组装 OpenTelemetry 实例
OpenTelemetrySdk openTelemetry = OpenTelemetrySdk.builder()
    .setTracerProvider(tracerProvider)
    .setMeterProvider(meterProvider)
    .setLoggerProvider(loggerProvider)
    .setPropagators(
        ContextPropagators.create(
            TextMapPropagator.composite(
                W3CTraceContextPropagator.getInstance(),
                W3CBaggagePropagator.getInstance()
            )
        )
    )
    .build();
```

### Autoconfigure 零代码配置方式

```java
OpenTelemetrySdk sdk = AutoConfiguredOpenTelemetrySdk.initialize().getOpenTelemetrySdk();
```

通过环境变量或系统属性控制所有行为，系统属性优先级高于环境变量。

属性名称转换规则：`otel.sdk.disabled` → `OTEL_SDK_DISABLED`（大写，`.` 和 `-` 替换为 `_`）。

---

## Autoconfigure 导出器配置属性

### 信号级 Exporter 选择

| 系统属性 | 默认值 | 可选值 |
|---|---|---|
| `otel.traces.exporter` | `otlp` | `otlp`, `zipkin`, `console`, `logging-otlp`, `none` |
| `otel.metrics.exporter` | `otlp` | `otlp`, `prometheus`, `console`, `logging-otlp`, `none` |
| `otel.logs.exporter` | `otlp` | `otlp`, `console`, `logging-otlp`, `none` |
| `otel.java.exporter.memory_mode` | `reusable_data` | 内存模式设置 |

### Batch Span Processor 属性

| 系统属性 | 默认值 |
|---|---|
| `otel.bsp.schedule.delay` | `5000` ms |
| `otel.bsp.max.queue.size` | `2048` |
| `otel.bsp.max.export.batch.size` | `512` |
| `otel.bsp.export.timeout` | `30000` ms |

### Batch Log Record Processor 属性

| 系统属性 | 默认值 |
|---|---|
| `otel.blrp.schedule.delay` | `1000` ms |
| `otel.blrp.max.queue.size` | `2048` |
| `otel.blrp.max.export.batch.size` | `512` |
| `otel.blrp.export.timeout` | `30000` ms |

---

## Autoconfigure 编程扩展

在环境变量配置基础上，可通过编程方式进一步定制：

```java
OpenTelemetrySdk sdk = AutoConfiguredOpenTelemetrySdk.builder()
    .addSpanExporterCustomizer((exp, cfg) -> exp)
    .addSpanProcessorCustomizer((proc, cfg) -> proc)
    .addMetricExporterCustomizer((exp, cfg) -> exp)
    .addMetricReaderCustomizer((reader, cfg) -> reader)
    .addLogRecordExporterCustomizer((exp, cfg) -> exp)
    .addLogRecordProcessorCustomizer((proc, cfg) -> proc)
    .addTracerProviderCustomizer((b, cfg) -> b)
    .addMeterProviderCustomizer((b, cfg) -> b)
    .addLoggerProviderCustomizer((b, cfg) -> b)
    .addResourceCustomizer((res, cfg) -> res)
    .addSamplerCustomizer((sampler, cfg) -> sampler)
    .addPropagatorCustomizer((prop, cfg) -> prop)
    .addPropertiesSupplier(Collections::emptyMap)
    .addPropertiesCustomizer(cfg -> Collections.emptyMap())
    .build()
    .getOpenTelemetrySdk();
```

---

## SPI 扩展：自定义 Exporter

通过 Java `ServiceLoader` 机制注册自定义 Exporter，使其可通过属性名称引用。

### 依赖

```xml
<!-- Maven -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-sdk-extension-autoconfigure-spi</artifactId>
  <version>1.64.0</version>
</dependency>
```

```kotlin
// Gradle
implementation("io.opentelemetry:opentelemetry-sdk-extension-autoconfigure-spi:1.64.0")
```

### 自定义 Span Exporter Provider

```java
public class CustomSpanExporterProvider implements ConfigurableSpanExporterProvider {
    @Override
    public SpanExporter createExporter(ConfigProperties config) {
        return new CustomSpanExporter();
    }

    @Override
    public String getName() {
        return "custom-exporter";  // 在 otel.traces.exporter 中使用此名称
    }
}
```

注册后可通过 `otel.traces.exporter=custom-exporter` 使用。

类似接口：
- `ConfigurableMetricExporterProvider` — 用于自定义 Metric Exporter
- `ConfigurableLogRecordExporterProvider` — 用于自定义 Log Record Exporter
- `ConfigurableSamplerProvider` — 用于自定义 Sampler
- `ConfigurablePropagatorProvider` — 用于自定义 Propagator

---

## 声明式 YAML 配置（实验性）

需要额外依赖：

```xml
<!-- Maven -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-sdk-extension-incubator</artifactId>
  <version>1.64.0-alpha</version>
</dependency>
```

```kotlin
// Gradle
implementation("io.opentelemetry:opentelemetry-sdk-extension-incubator:1.64.0-alpha")
```

通过 `otel.experimental.config.file` 属性指定 YAML 配置文件路径。启用后，所有环境变量、系统属性、编程定制器和 SPI 均被绕过，仅由 YAML 文件控制 SDK 初始化。

---

## 测试用 Exporter（opentelemetry-sdk-testing）

用于单元测试，提供内存中的 Exporter 实现。

### 依赖

```xml
<!-- Maven (test scope) -->
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-sdk-testing</artifactId>
  <version>1.64.0</version>
  <scope>test</scope>
</dependency>
```

### 可用组件

| 组件 | 说明 |
|---|---|
| `OpenTelemetryExtension`（JUnit 5） | 注册内存 SDK，每次测试前自动重置 |
| `OpenTelemetryRule`（JUnit 4） | 同上，JUnit 4 版本 |
| `InMemorySpanExporter` | 捕获 span，可断言内容 |
| `InMemoryMetricReader` | 读取指标 |
| `InMemoryLogRecordExporter` | 捕获日志记录 |
| `TestClock` | 可变时钟，用于时间敏感测试 |
| `OpenTelemetryAssertions` | 基于 AssertJ 的 OTel 专用断言扩展 |

### JUnit 5 使用示例

```java
class MyTracingTest {
    @RegisterExtension
    static final OpenTelemetryExtension otelTesting =
        OpenTelemetryExtension.create();

    @Test
    void testSpan() {
        Tracer tracer = otelTesting.getOpenTelemetry().getTracer("test");

        Span span = tracer.spanBuilder("my-span").startSpan();
        try (Scope scope = span.makeCurrent()) {
            // 执行被测代码
        } finally {
            span.end();
        }

        // 断言 span
        otelTesting.getSpans()
            .forEach(spanData -> {
                // 使用 OpenTelemetryAssertions 进行断言
            });
    }
}
```

---

## Java Agent 快速启动（零代码配置）

使用 Java Agent 时，无需在代码中引入任何 OpenTelemetry 依赖，通过环境变量配置 Exporter：

```sh
# 下载 Java Agent
curl -L -O https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/latest/download/opentelemetry-javaagent.jar

# 配置环境变量
export JAVA_TOOL_OPTIONS="-javaagent:PATH/TO/opentelemetry-javaagent.jar"
export OTEL_TRACES_EXPORTER=otlp
export OTEL_METRICS_EXPORTER=otlp
export OTEL_LOGS_EXPORTER=otlp
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
export OTEL_SERVICE_NAME=my-service
```

控制台模式（开发调试）：

```sh
export OTEL_TRACES_EXPORTER=console
export OTEL_METRICS_EXPORTER=console
export OTEL_LOGS_EXPORTER=console
export OTEL_METRIC_EXPORT_INTERVAL=15000  # 仅测试使用，不建议生产环境
```

---

## 内部日志配置

SDK 所有组件使用 `java.util.logging`（JUL），命名空间为 `io.opentelemetry.*`。

### 关闭导出器噪音日志

```properties
io.opentelemetry.sdk.trace.export.BatchSpanProcessor.level = OFF
```

### 启用 Debug 日志

```properties
io.opentelemetry.level = FINE
java.util.logging.ConsoleHandler.level = FINE
```

### 完全禁用 SDK 内部日志

```properties
io.opentelemetry.level = OFF
```

---

## 参考资源

- [OpenTelemetry Java SDK](https://opentelemetry.io/docs/languages/java/sdk/)
- [OpenTelemetry Java 配置参考](https://opentelemetry.io/docs/languages/java/configuration/)
- [opentelemetry-java GitHub](https://github.com/open-telemetry/opentelemetry-java/releases/latest)
- [Java Agent 仪器化说明](https://opentelemetry.io/docs/languages/java/instrumentation/)
- [Spring Boot Starter 配置](https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/)
