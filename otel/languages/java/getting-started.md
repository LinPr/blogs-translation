# Java SDK 快速入门

> 原文: https://opentelemetry.io/docs/languages/java/getting-started/

本指南将带你通过不到 5 分钟的时间，对一个简单的 Java 应用程序进行自动插桩，使其将链路追踪（traces）、指标（metrics）和日志（logs）输出到控制台。

---

## 前置条件

- **Java JDK 17+**（Spring Boot 3 要求；如使用其他框架，Java 8+ 即可）
- **Gradle**

---

## 示例应用程序

以下示例使用一个基础的 Spring Boot 应用。如果你使用的不是 Spring Boot，也没有关系——你同样可以将 OpenTelemetry Java 与其他 Web 框架配合使用，例如 Apache Wicket 和 Play。关于受支持框架的完整库列表，请参考注册表。

### 依赖配置

创建一个名为 `java-simple` 的目录，并在其中创建 `build.gradle.kts` 文件：

```kotlin
plugins {
  id("java")
  id("org.springframework.boot") version "3.0.6"
  id("io.spring.dependency-management") version "1.1.0"
}

sourceSets {
  main {
    java.setSrcDirs(setOf("."))
  }
}

repositories {
  mavenCentral()
}

dependencies {
  implementation("org.springframework.boot:spring-boot-starter-web")
}
```

**说明：**
- 使用 Spring Boot 插件版本 `3.0.6`
- 使用依赖管理插件版本 `1.1.0`
- `java.setSrcDirs(setOf("."))` 将源码目录设置为项目根目录（扁平化目录结构）
- 核心依赖为 `spring-boot-starter-web`

### 创建并启动 HTTP 服务器

需要创建两个 Java 文件：

**DiceApplication.java** — 标准 Spring Boot 应用入口，关闭了启动横幅：

```java
package otel;

import org.springframework.boot.Banner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class DiceApplication {
  public static void main(String[] args) {
    SpringApplication app = new SpringApplication(DiceApplication.class);
    app.setBannerMode(Banner.Mode.OFF);
    app.run(args);
  }
}
```

**RollController.java** — 一个 REST 控制器，暴露 `GET /rolldice` 端点。它使用 `ThreadLocalRandom` 生成 1 到 6 之间的随机整数，并通过 SLF4J 记录结果（支持通过查询参数传入玩家名称）：

```java
package otel;

import java.util.Optional;
import java.util.concurrent.ThreadLocalRandom;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class RollController {
  private static final Logger logger = LoggerFactory.getLogger(RollController.class);

  @GetMapping("/rolldice")
  public String index(@RequestParam("player") Optional<String> player) {
    int result = this.getRandomNumber(1, 6);
    if (player.isPresent()) {
      logger.info("{} is rolling the dice: {}", player.get(), result);
    } else {
      logger.info("Anonymous player is rolling the dice: {}", result);
    }
    return Integer.toString(result);
  }

  public int getRandomNumber(int min, int max) {
    return ThreadLocalRandom.current().nextInt(min, max + 1);
  }
}
```

**代码说明：**
- `@RestController` 注解声明该类为 REST 控制器
- `@GetMapping("/rolldice")` 将 HTTP GET 请求映射到 `/rolldice` 路径
- `@RequestParam("player")` 接收可选的查询参数 `player`
- 使用 `ThreadLocalRandom.current().nextInt(min, max + 1)` 生成随机骰子点数
- 使用 SLF4J Logger 记录日志（有玩家名称时记录玩家信息，否则记录匿名玩家信息）
- 返回值为骰子点数的字符串形式

### 构建并运行应用

```sh
gradle assemble
java -jar ./build/libs/java-simple.jar
```

构建完成后，访问 `http://localhost:8080/rolldice` 验证应用是否正常运行。

---

## 插桩（Instrumentation）

### 通过 Java Agent 实现自动插桩

OpenTelemetry Java Agent 通过在启动时附加到 JVM 实现零代码侵入式的自动插桩，无需修改应用代码。

#### 第一步：下载 Java Agent JAR

```sh
curl -L -O https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/latest/download/opentelemetry-javaagent.jar
```

这会从 `opentelemetry-java-instrumentation` 项目的最新发布版本下载 Agent JAR 文件。

#### 第二步：配置环境变量

在启动应用之前，设置以下环境变量（将 `PATH/TO` 替换为 JAR 文件的实际路径）：

```sh
export JAVA_TOOL_OPTIONS="-javaagent:PATH/TO/opentelemetry-javaagent.jar" \
  OTEL_TRACES_EXPORTER=console \
  OTEL_METRICS_EXPORTER=console \
  OTEL_LOGS_EXPORTER=console \
  OTEL_METRIC_EXPORT_INTERVAL=15000
```

**环境变量说明：**

| 环境变量 | 值 | 说明 |
|---|---|---|
| `JAVA_TOOL_OPTIONS` | `-javaagent:PATH/TO/opentelemetry-javaagent.jar` | 指定 Java Agent JAR 路径，JVM 启动时自动加载 |
| `OTEL_TRACES_EXPORTER` | `console` | 将链路追踪数据输出到控制台 |
| `OTEL_METRICS_EXPORTER` | `console` | 将指标数据输出到控制台 |
| `OTEL_LOGS_EXPORTER` | `console` | 将日志数据输出到控制台 |
| `OTEL_METRIC_EXPORT_INTERVAL` | `15000` | 指标导出间隔，单位为毫秒（此处设为 15 秒，**仅用于测试**） |

> **注意：** `OTEL_METRIC_EXPORT_INTERVAL=15000`（15 秒）远低于生产环境的默认值，此设置仅用于测试时能快速看到指标输出。生产环境中应使用更高的默认间隔值。

#### 第三步：重启应用

```sh
java -jar ./build/libs/java-simple.jar
```

#### 第四步：发送测试请求

在另一个终端窗口中执行：

```sh
curl localhost:8080/rolldice
```

#### 第五步：停止服务器

按下 `Ctrl+C` 停止服务器，此时会触发 JVM 关闭钩子，将所有已收集的指标数据进行最终导出。

---

## 预期输出

### 链路追踪与日志输出

发送 `curl` 请求后，控制台将显示两条 Span 日志，由 `LoggingSpanExporter` 输出：

**Span 1 — 内部调用 Span（INTERNAL）：**

```
[otel.javaagent 2023-04-24 17:33:54:567 +0200] [http-nio-8080-exec-1] INFO
io.opentelemetry.exporter.logging.LoggingSpanExporter - 'RollController.index' :
 70c2f04ec863a956e9af975ba0d983ee 7fd145f5cda13625 INTERNAL [tracer: io.opentelemetry.spring-webmvc-6.0:1.25.0-alpha]
AttributesMap{data={thread.id=39, thread.name=http-nio-8080-exec-1}, capacity=128, totalAddedValues=2}
```

**Span 2 — HTTP 服务端 Span（SERVER）：**

```
[otel.javaagent 2023-04-24 17:33:54:568 +0200] [http-nio-8080-exec-1] INFO
io.opentelemetry.exporter.logging.LoggingSpanExporter - 'GET /rolldice' :
 70c2f04ec863a956e9af975ba0d983ee 647ad186ad53eccf SERVER [tracer: io.opentelemetry.tomcat-10.0:1.25.0-alpha]
AttributesMap{data={user_agent.original=curl/7.87.0, net.host.name=localhost, net.transport=ip_tcp,
 http.target=/rolldice, net.sock.peer.addr=127.0.0.1, thread.name=http-nio-8080-exec-1,
 net.sock.peer.port=53422, http.route=/rolldice, net.sock.host.addr=127.0.0.1, thread.id=39,
 net.protocol.name=http, http.status_code=200, http.scheme=http, net.protocol.version=1.1,
 http.response_content_length=1, net.host.port=8080, http.method=GET},
 capacity=128, totalAddedValues=17}
```

**两条 Span 的详细字段说明：**

| 字段 | Span 1（RollController.index） | Span 2（GET /rolldice） |
|---|---|---|
| Span 名称 | `RollController.index` | `GET /rolldice` |
| Trace ID | `70c2f04ec863a956e9af975ba0d983ee` | `70c2f04ec863a956e9af975ba0d983ee` |
| Span ID | `7fd145f5cda13625` | `647ad186ad53eccf` |
| Span 类型 | `INTERNAL` | `SERVER` |
| Tracer | `io.opentelemetry.spring-webmvc-6.0:1.25.0-alpha` | `io.opentelemetry.tomcat-10.0:1.25.0-alpha` |

> **说明：** 两条 Span 共享同一个 Trace ID（`70c2f04ec863a956e9af975ba0d983ee`），表明它们属于同一次请求链路。

**SERVER Span 的属性详情：**

| 属性名 | 值 | 说明 |
|---|---|---|
| `http.method` | `GET` | HTTP 请求方法 |
| `http.route` | `/rolldice` | 匹配的路由路径 |
| `http.target` | `/rolldice` | 请求目标路径 |
| `http.status_code` | `200` | HTTP 响应状态码 |
| `http.scheme` | `http` | 请求协议 |
| `http.response_content_length` | `1` | 响应内容长度（字节） |
| `net.host.name` | `localhost` | 服务器主机名 |
| `net.host.port` | `8080` | 服务器端口 |
| `net.transport` | `ip_tcp` | 网络传输协议 |
| `net.protocol.name` | `http` | 网络协议名称 |
| `net.protocol.version` | `1.1` | HTTP 协议版本 |
| `net.sock.peer.addr` | `127.0.0.1` | 客户端 IP 地址 |
| `net.sock.peer.port` | `53422` | 客户端端口 |
| `net.sock.host.addr` | `127.0.0.1` | 服务端套接字地址 |
| `user_agent.original` | `curl/7.87.0` | 客户端 User-Agent |
| `thread.id` | `39` | 处理请求的线程 ID |
| `thread.name` | `http-nio-8080-exec-1` | 处理请求的线程名称 |

### 指标输出

停止服务器后，`LoggingMetricExporter` 将导出所有已收集的指标数据，示例如下：

```
[otel.javaagent 2023-04-24 17:34:25:347 +0200] [PeriodicMetricReader-1] INFO
io.opentelemetry.exporter.logging.LoggingMetricExporter - Received a collection of 19 metrics for export.
io.opentelemetry.exporter.logging.LoggingMetricExporter - metric: ImmutableMetricData{
  resource=Resource{schemaUrl=https://opentelemetry.io/schemas/1.19.0,
  attributes={host.arch="aarch64", host.name="OPENTELEMETRY", os.description="Mac OS X 13.3.1",
  os.type="darwin", process.pid=64497, process.runtime.name="OpenJDK Runtime Environment",
  process.runtime.version="20", service.name="java-simple",
  telemetry.auto.version="1.25.0", telemetry.sdk.language="java",
  telemetry.sdk.name="opentelemetry", telemetry.sdk.version="1.25.0"}},
  instrumentationScopeInfo=InstrumentationScopeInfo{name=io.opentelemetry.runtime-metrics,
  version=1.25.0, schemaUrl=null, attributes={}},
  name=process.runtime.jvm.buffer.limit, description=total capacity of the buffer pool,
  unit=By, type=LONG_SUM, data=ImmutableSumData{points=[
    ImmutableLongPointData{startEpochNanos=1682350405319221000,
    epochNanos=1682350465326752000, attributes={pool="mapped - 'non-volatile memory'"},
    value=0, exemplars=[]},
    ImmutableLongPointData{startEpochNanos=1682350405319221000,
    epochNanos=1682350465326752000, attributes={pool="mapped"},
    value=0, exemplars=[]},
    ImmutableLongPointData{startEpochNanos=1682350405319221000,
    epochNanos=1682350465326752000, attributes={pool="direct"},
    value=8192, exemplars=[]}],
  monotonic=false}}
...
```

**指标输出详情说明：**

Agent 在关闭时共导出 **19 个指标**，以下是各部分说明：

**资源属性（Resource Attributes）**

这些属性自动附加到所有指标，描述应用运行环境：

| 属性 | 示例值 | 说明 |
|---|---|---|
| `host.arch` | `aarch64` | 主机 CPU 架构 |
| `host.name` | `OPENTELEMETRY` | 主机名 |
| `os.description` | `Mac OS X 13.3.1` | 操作系统详细描述 |
| `os.type` | `darwin` | 操作系统类型 |
| `process.pid` | `64497` | 进程 ID |
| `process.runtime.name` | `OpenJDK Runtime Environment` | Java 运行时名称 |
| `process.runtime.version` | `20` | Java 运行时版本 |
| `service.name` | `java-simple` | 服务名称（来自项目名） |
| `telemetry.auto.version` | `1.25.0` | Java Agent 版本 |
| `telemetry.sdk.language` | `java` | SDK 编程语言 |
| `telemetry.sdk.name` | `opentelemetry` | SDK 名称 |
| `telemetry.sdk.version` | `1.25.0` | SDK 版本 |

**示例指标：`process.runtime.jvm.buffer.limit`**

| 字段 | 值 | 说明 |
|---|---|---|
| 指标名称 | `process.runtime.jvm.buffer.limit` | JVM 缓冲区池总容量 |
| 描述 | `total capacity of the buffer pool` | 缓冲区池的总容量 |
| 单位 | `By`（字节） | 计量单位 |
| 类型 | `LONG_SUM` | 长整型累加器 |
| 聚合方式 | `CUMULATIVE` | 累计值 |
| Instrumentation Scope | `io.opentelemetry.runtime-metrics` v`1.25.0` | 采集该指标的插桩模块 |

该指标包含三个数据点，分别对应不同的 JVM 缓冲区池：

| 缓冲区池 | 值（字节） |
|---|---|
| `mapped - 'non-volatile memory'` | `0` |
| `mapped` | `0` |
| `direct` | `8192` |

---

## 下一步

完成本快速入门后，可以继续探索以下主题：

- **更换导出器（Exporter）**：将控制台导出器替换为其他后端导出器（如 OTLP、Jaeger、Zipkin 等），将遥测数据发送到你的可观测性平台
- **零代码插桩**：在你自己的已有应用上尝试零代码自动插桩
- **注解方式插桩**：探索使用注解进行轻量级自定义遥测数据采集
- **手动插桩**：深入学习手动插桩，对应用进行更精细化的遥测数据控制
- **OpenTelemetry Demo**：查看 OpenTelemetry Demo 项目（包含 Java Ad Service 和 Kotlin Fraud Detection Service 的完整示例）
