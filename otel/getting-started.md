# OTel 快速入门指南

> 原文: https://opentelemetry.io/docs/getting-started/

---

## 目录

1. [什么是 OpenTelemetry](#什么是-opentelemetry)
2. [可观测性基础概念](#可观测性基础概念)
3. [信号类型](#信号类型)
4. [快速入门路径](#快速入门路径)
5. [基于代码的插桩](#基于代码的插桩)
6. [零代码插桩](#零代码插桩)
7. [语言快速入门](#语言快速入门)
   - [Python](#python-快速入门)
   - [Node.js / JavaScript](#nodejs--javascript-快速入门)
   - [Go](#go-快速入门)
   - [Java](#java-快速入门)
8. [OpenTelemetry Collector](#opentelemetry-collector)
9. [参考应用规范](#参考应用规范)
10. [下一步](#下一步)

---

## 什么是 OpenTelemetry

OpenTelemetry（简称 OTel）是一个开源可观测性框架，用于生成、导出和采集遥测数据——包括追踪（Traces）、指标（Metrics）和日志（Logs）。它与厂商和工具无关，可与 Jaeger、Prometheus 等后端集成，但其本身不是存储或可视化后端。

### 核心理念

- **数据自主**：你拥有自己的数据，无厂商锁定
- **统一标准**：跨语言和运行时提供统一的 API 和语义约定

### 主要组件

| 组件 | 说明 |
|------|------|
| 规范、OTLP 协议、语义约定 | 定义标准行为和数据格式 |
| 语言 SDK 和自动插桩库 | 各语言的具体实现 |
| OpenTelemetry Collector | 接收、处理、导出遥测数据的独立进程 |
| Kubernetes Operator、Helm Charts | 云原生部署支持 |

### 扩展性

可扩展性是 OTel 的一等公民——你可以添加自定义接收器（Receiver）、导出器（Exporter）、传播器（Propagator）、插桩库，或为特定场景构建 SDK/Collector 发行版。

### 历史背景

OTel 是 CNCF 项目，诞生于 2019 年 OpenTracing 与 OpenCensus 的合并。这两个项目的合并旨在解决同一问题：**缺乏代码插桩的统一标准**。存储和可视化功能有意不在范围之内，留给下游专用工具处理。

---

## 可观测性基础概念

> 原文参考：https://opentelemetry.io/docs/concepts/observability-primer/

**可观测性**是指通过查询系统的外部行为来理解系统内部状态的能力——包括发现"未知的未知"——而无需修改系统本身。这需要系统正确地进行插桩，发出三类信号：追踪、指标和日志。

### 基本术语

| 术语 | 定义 |
|------|------|
| **遥测数据（Telemetry）** | 系统发出的描述其行为的数据 |
| **可靠性（Reliability）** | 服务是否真正完成了用户期望的功能（单纯的正常运行时间不够） |
| **指标（Metrics）** | 一段时间内的数值聚合，如错误率、CPU 利用率、请求速率 |
| **SLI（服务级别指标）** | 从用户视角衡量服务行为（例如页面加载速度） |
| **SLO（服务级别目标）** | 将 SLI 与业务价值关联，传达可靠性目标 |

### 日志（Logs）

日志是带时间戳的消息，来自服务或组件。单独看日志缺乏上下文信息，但与追踪和 Span 关联后，价值大幅提升。

示例日志格式：
```text
I, [2021-02-23T13:26:23.505892 #22473]  INFO -- : [6459ffe1...] Started GET "/" for ::1
```

### Span（跨度）

Span 代表"一个单独的工作单元或操作"，记录该操作执行期间发生的事情。每个 Span 包含：

- 名称和时间相关数据
- 结构化日志消息（Span 事件）
- 属性（元数据）

示例 Span 属性：

| 键 | 值 |
|----|-----|
| `http.request.method` | `"GET"` |
| `http.response.status_code` | `200` |
| `url.path` | `"/webshop/articles/4"` |
| `server.address` | `"example.com"` |
| `client.address` | `"192.0.2.4"` |

### 分布式追踪（Distributed Traces）

分布式追踪记录单个请求在多个服务（微服务、无服务器等）中的完整路径。一条 Trace 由一个或多个 Span 组成；第一个 Span 是根 Span（Root Span），代表从开始到结束的完整过程。子 Span 为每个步骤提供更深入的上下文。

示例流程：用户加载页面 → API 网关 → 后端服务 → 数据库。每一跳是一个 Span；它们共同构成一条 Trace。

可观测性后端通常以**瀑布图**的形式展示 Trace，显示父子 Span 关系及嵌套层级。

> 没有追踪，在分布式系统中诊断性能问题将非常困难。OpenTelemetry 提供了插桩机制，使三类信号——追踪、指标、日志——无需每次出现新问题时再添加更多工具即可获取。

---

## 信号类型

> 原文参考：https://opentelemetry.io/docs/concepts/signals/

OpenTelemetry 采集、处理并导出**信号（Signals）**——用于描述操作系统和应用程序活动的输出数据。

### 当前支持的信号

| 信号 | 说明 |
|------|------|
| **追踪（Traces）** | 请求在应用中的完整路径 |
| **指标（Metrics）** | 运行时采集的测量数据 |
| **日志（Logs）** | 事件的记录 |
| **行李（Baggage）** | 在信号之间传递的上下文信息 |

### 开发中的信号

| 信号 | 说明 |
|------|------|
| **事件（Events）** | 一种特殊的日志类型 |
| **性能剖析（Profiles）** | 代码级别的资源使用情况 |

---

## 快速入门路径

OpenTelemetry 提供两条入门路径，根据你的角色选择：

### 开发者路径（Dev）

> 适用对象：开发软件、希望通过代码添加可观测性、并希望依赖项自动发出遥测数据的人员。

**推荐前置概念：**
- 什么是 OpenTelemetry？
- 如何向代码库添加插桩？（基于代码的插桩概念）

**库/框架/中间件作者：**
- 参考"如何向我的库添加原生插桩？"——涵盖从依赖项原生提供遥测数据的内容。

**支持的语言：**
C++、.NET、Erlang/Elixir、Go、Java、JavaScript/TypeScript、PHP、Python、Ruby、Rust、Swift

### 运维路径（Ops）

> 适用对象：在生产环境中运行应用程序、希望不修改代码即可获取遥测数据的运维人员。

**推荐学习主题：**
- 什么是 OpenTelemetry？
- 如何在不修改代码的情况下对应用程序进行插桩？（零代码插桩概念）
- 如何设置 Collector？
- 如何通过 OpenTelemetry Operator 实现 Kubernetes 自动化？

> 如果以上两条路径都不适合你，可以在 GitHub 上提交 Issue，请求添加新的角色路径。

---

## 基于代码的插桩

> 原文参考：https://opentelemetry.io/docs/concepts/instrumentation/code-based/

基于代码的插桩需要手动将 OpenTelemetry API 和 SDK 集成到代码中，适合需要精细控制遥测数据的场景。

### 实施步骤

#### 1. 导入依赖

首先导入 OpenTelemetry。重要区别：
- **库（Libraries）**：仅依赖 API
- **独立服务（Services）**：同时依赖 API 和 SDK

#### 2. 配置 API

在创建任何遥测数据之前，需要一个 Tracer 和/或 Meter Provider。从该 Provider 获取带有名称和版本的 Tracer 或 Meter 实例。

- 名称应标识被插桩的内容——对于库，使用类似 `com.example.myLibrary` 的命名空间
- 同时建议提供语义版本字符串（如 `semver:1.0.0`）

#### 3. 配置 SDK

对于服务进程，配置 SDK 以将遥测数据导出到分析后端。配置应通过配置文件或其他机制以编程方式处理，每种语言都有各自的调优选项。

#### 4. 创建遥测数据

配置好 API 和 SDK 后，使用 Tracer/Meter 对象创建 Trace 和指标事件。可通过 OpenTelemetry 注册表获取依赖项的插桩库。

#### 5. 导出数据

两种主要导出路径：

| 路径 | 说明 |
|------|------|
| **进程内导出** | 导入将内存中的 Span/Metric 对象转换为 Jaeger、Prometheus 等格式的导出器库 |
| **通过 OTel Collector** | 使用 OTLP 协议发送数据到独立 Collector 进程（代理、Sidecar 或独立主机），再由其转发到分析工具 |

Jaeger、Prometheus 等开源工具和众多商业厂商均支持 OpenTelemetry 数据摄取。

---

## 零代码插桩

> 原文参考：https://opentelemetry.io/docs/concepts/instrumentation/zero-code/

零代码插桩允许运维团队在不修改源代码的情况下为应用程序添加可观测性。它通过代理或类代理机制注入 OTel API 和 SDK 能力——根据语言不同，使用字节码操作（bytecode manipulation）、猴子补丁（monkey patching）或 eBPF 等技术。

### 插桩内容

主要对应用程序使用的**库**进行插桩，包括：
- HTTP 请求/响应
- 数据库调用
- 消息队列交互

> 注意：应用程序业务逻辑不会被插桩；这需要基于代码的插桩。

### 配置方式

通过环境变量和特定语言的机制（系统属性、初始化方法参数）进行配置。

**最低配置要求：** 设置服务名称以在可观测性后端中标识该服务。

**其他配置选项：**
- 数据源配置
- 导出器配置
- 传播器配置
- 资源配置

你还可以控制加载哪些"插桩库"和导出器。

### 支持的语言

.NET、Go、Java、JavaScript、PHP、Python

**关键区别：** 零代码插桩"无需使用 OpenTelemetry API 和 SDK 进行基于代码的插桩"——适用于无法或不想修改源代码的场景。

---

## 语言快速入门

---

### Python 快速入门

> 原文参考：https://opentelemetry.io/docs/languages/python/getting-started/

**目标：** 对一个 Flask 应用进行插桩，将追踪、指标和日志输出到控制台。

**前置条件：** Python 3（Windows 下使用 `python`，非 `python3`）

#### 1. 环境准备

**Windows（PowerShell）：**
```powershell
mkdir otel-getting-started
cd otel-getting-started
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**安装 Flask：**
```shell
pip install flask
```

#### 2. 基础应用代码（`app.py`）

```python
from random import randint
from flask import Flask, request
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route("/rolldice")
def roll_dice():
    player = request.args.get('player', default=None, type=str)
    result = str(roll())
    if player:
        logger.warning("%s is rolling the dice: %s", player, result)
    else:
        logger.warning("Anonymous player is rolling the dice: %s", result)
    return result

def roll():
    return randint(1, 6)
```

启动应用：
```shell
flask run -p 8080
```

#### 3. 自动插桩（Zero-Code）

安装发行版包（包含 API、SDK、bootstrap 和插桩工具）：
```shell
pip install opentelemetry-distro
opentelemetry-bootstrap -a install
```

带插桩运行（Windows）：
```powershell
opentelemetry-instrument `
    --traces_exporter console `
    --metrics_exporter console `
    --logs_exporter console `
    --service_name dice-server `
    flask run -p 8080
```

#### 4. 手动插桩

**追踪——添加子 Span：**

```python
from opentelemetry import trace
tracer = trace.get_tracer("diceroller.tracer")

def roll():
    with tracer.start_as_current_span("roll") as rollspan:
        res = randint(1, 6)
        rollspan.set_attribute("roll.value", res)
        return res
```

子 Span 的 `parent_id` 将与自动生成的 `/rolldice` Span 的 `span_id` 匹配，确认"父子关系"。

**指标——添加计数器：**

```python
from opentelemetry import metrics
meter = metrics.get_meter("diceroller.meter")
roll_counter = meter.create_counter("dice.rolls", description="The number of rolls by roll value")

# 在 roll_dice() 内部：
roll_counter.add(1, {"roll.value": result})
```

#### 5. 将遥测数据发送到 Collector

保存以下配置文件（Windows：`$env:TEMP\otel-collector-config.yaml`）：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
exporters:
  debug:
    verbosity: detailed
service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug]
    metrics:
      receivers: [otlp]
      exporters: [debug]
    logs:
      receivers: [otlp]
      exporters: [debug]
```

通过 Docker 运行 Collector（Windows）：
```powershell
docker run -p 4317:4317 `
    -v "${env:TEMP}\otel-collector-config.yaml:/etc/otel-collector-config.yaml" `
    otel/opentelemetry-collector:latest `
    --config=/etc/otel-collector-config.yaml
```

安装 OTLP 导出器：
```shell
pip install opentelemetry-exporter-otlp
```

安装后，instrument 代理将"检测到该包"并在下次运行时"默认使用 OTLP 导出"。不带控制台导出器运行：
```powershell
opentelemetry-instrument --logs_exporter otlp flask run -p 8080
```

追踪和指标默认通过 OTLP/gRPC 发送到 `localhost:4317`。

---

### Node.js / JavaScript 快速入门

> 原文参考：https://opentelemetry.io/docs/languages/js/getting-started/nodejs/

**目标：** 对一个 Express 应用进行插桩，将追踪和指标输出到控制台。

**前置条件：** 本地已安装 Node.js；TypeScript（可选）

#### 1. 初始化项目

```sh
npm init -y
npm install express @types/express
npm install -D tsx
```

创建 `app.ts`，建立一个基础 Express 服务器，监听端口 8080，暴露返回 1-6 随机数的 `/rolldice` 端点：

```sh
npx tsx app.ts
```

#### 2. 安装插桩依赖

```sh
npm install @opentelemetry/sdk-node \
  @opentelemetry/api \
  @opentelemetry/auto-instrumentations-node \
  @opentelemetry/sdk-metrics \
  @opentelemetry/sdk-trace-node
```

Node SDK"允许你以适合大多数使用场景的默认配置初始化 OpenTelemetry"。`auto-instrumentations-node` 包自动为 Express 等受支持的库创建 Span。

#### 3. 创建 `instrumentation.ts`

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { ConsoleSpanExporter } from '@opentelemetry/sdk-trace-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import {
  PeriodicExportingMetricReader,
  ConsoleMetricExporter,
} from '@opentelemetry/sdk-metrics';

const sdk = new NodeSDK({
  traceExporter: new ConsoleSpanExporter(),
  metricReader: new PeriodicExportingMetricReader({
    exporter: new ConsoleMetricExporter(),
  }),
  instrumentations: [getNodeAutoInstrumentations()],
});

sdk.start();
```

> 此文件必须在应用代码之前加载。

#### 4. 带插桩运行

```sh
# TypeScript
npx tsx --import ./instrumentation.ts app.ts

# JavaScript
node --import ./instrumentation.mjs app.js
```

> 注意：`--import` 需要 Node.js v20+。对于 ESM 模块，需要 loader hook：
> ```sh
> node --experimental-loader=@opentelemetry/instrumentation/hook.mjs \
>   --require ./instrumentation.js app.js
> ```

#### 5. 预期输出

访问 `/rolldice` 将产生控制台 Span，包含：
- Trace/Span ID
- HTTP 属性（`http.method`、`http.status_code`、`http.route`）
- 持续时间
- 嵌套的 Express Span

多次请求后，指标将出现，包括：
- `http.server.duration`（直方图）
- `nodejs.eventloop.utilization`（仪表）
- `v8js.gc.duration`（按 GC 类型分类的直方图）

#### 6. 故障排查

在 `instrumentation.ts` 顶部添加诊断日志：

```ts
import { diag, DiagConsoleLogger, DiagLogLevel } from '@opentelemetry/api';
diag.setLogger(new DiagConsoleLogger(), DiagLogLevel.INFO);
```

将 `DiagLogLevel.INFO` 改为 `DiagLogLevel.DEBUG` 可获取详细输出。

---

### Go 快速入门

> 原文参考：https://opentelemetry.io/docs/languages/go/getting-started/

**目标：** 对一个 `net/http` 服务进行插桩，将追踪、指标和日志输出到控制台。

**前置条件：** Go 1.23 或更高版本

#### 1. 初始化模块

```shell
go mod init dice
```

创建两个文件：
- `main.go`：服务器设置，监听 `:8080`，支持 SIGINT 优雅关闭
- `rolldice.go`：处理器，掷出 `1 + rand.Intn(6)`，记录玩家名称和结果

```shell
go run .
```

#### 2. 初始化 OTel SDK（`otel.go`）

设置追踪、指标和日志 Provider，全部输出到标准输出。关键模式：将关闭函数收集到切片中，在清理时合并错误。

```go
func setupOTelSDK(ctx context.Context) (func(context.Context) error, error)
```

**配置详情：**

| 组件 | 配置 |
|------|------|
| **传播器** | `TraceContext` + `Baggage` 组合 |
| **Tracer Provider** | 带 `WithPrettyPrint()` 的 stdout 导出器，批处理超时 1s（默认 5s） |
| **Meter Provider** | stdout 导出器，周期读取器 3s 间隔（默认 1m） |
| **Logger Provider** | 带 `NewBatchProcessor` 的 stdout 导出器 |

> 注意：日志信号仍处于**实验阶段**，未来版本可能引入破坏性变更。

> 提示：使用 [`autoexport`](https://pkg.go.dev/go.opentelemetry.io/contrib/exporters/autoexport) 包通过环境变量配置导出器：
> - `OTEL_TRACES_EXPORTER`
> - `OTEL_METRICS_EXPORTER`
> - `OTEL_LOGS_EXPORTER`
> - `OTEL_EXPORTER_OTLP_ENDPOINT`

#### 3. 插桩 HTTP 服务器（更新 `main.go`）

用 `otelhttp.NewHandler` 包装 mux，自动为所有路由提供 HTTP 插桩：

```go
import "go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp"

// ...
handler := otelhttp.NewHandler(mux, "/")
```

同时调用 `setupOTelSDK` 并 defer 关闭。

#### 4. 自定义插桩（更新 `rolldice.go`）

添加手动追踪、指标和结构化日志：

```go
const name = "go.opentelemetry.io/contrib/examples/dice"

var (
    tracer  = otel.Tracer(name)
    meter   = otel.Meter(name)
    logger  = otelslog.NewLogger(name)
    rollCnt metric.Int64Counter
)
```

在 `init()` 中初始化计数器：
- 名称：`"dice.rolls"`
- 描述：`"The number of rolls by roll value"`
- 单位：`"{roll}"`

每次请求：
- 启动名为 `"roll"` 的 Span，设置 `roll.value` 属性（整数）
- 以相同属性递增计数器
- 通过 `logger.InfoContext` 记录日志

#### 5. 运行

```sh
go mod tidy
export OTEL_RESOURCE_ATTRIBUTES="service.name=dice,service.version=0.1.0"
go run .
```

访问 `http://localhost:8080/rolldice/Alice`，每次请求产生两个 Span：

| Span | 说明 |
|------|------|
| `"roll"` | 手动创建的子 Span，包含 `roll.value` 属性 |
| `"/"` | 来自 `otelhttp` 的父 Span，携带 HTTP 语义属性 |

两个 Span 共享相同的 `TraceID`，`"/"` Span 的 `ChildSpanCount: 1`。

**日志输出** 包含 `TraceID` 和 `SpanID`，将日志与活跃 Span 关联。

**指标输出**（每 3s 或关闭时发出）：
- `dice.rolls`：按 `roll.value` 分类的累积计数器
- `http.server.request.body.size`：直方图（字节）
- `http.server.response.body.size`：直方图（字节）
- `http.server.request.duration`：直方图（秒），带 HTTP 语义属性标签

---

### Java 快速入门

> 原文参考：https://opentelemetry.io/docs/languages/java/getting-started/

**目标：** 对一个 Java 应用进行插桩，将追踪、指标和日志输出到控制台。

**前置条件：** Java JDK 17+（Spring Boot 3）、Gradle

#### 1. 项目设置

创建 `java-simple` 目录，添加 `build.gradle.kts` 文件：

```kotlin
plugins {
  id("java")
  id("org.springframework.boot") version "3.0.6"
  id("io.spring.dependency-management") version "1.1.0"
}
dependencies {
  implementation("org.springframework.boot:spring-boot-starter-web")
}
```

#### 2. 应用代码

需要两个文件：

**DiceApplication.java** — 标准 Spring Boot 入口，禁用 banner。

**RollController.java** — 带 `GET /rolldice` 端点的 REST 控制器，返回随机整数（1-6），并记录命名玩家或匿名用户触发的日志：

```java
@GetMapping("/rolldice")
public String index(@RequestParam("player") Optional<String> player) {
  int result = this.getRandomNumber(1, 6);
  // ... 记录日志
  return Integer.toString(result);
}
```

构建并运行：
```sh
gradle assemble
java -jar ./build/libs/java-simple.jar
```

#### 3. 通过 Java Agent 自动插桩

**第一步：** 下载 agent JAR：
```sh
curl -L -O https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/latest/download/opentelemetry-javaagent.jar
```

**第二步：** 设置环境变量：
```sh
export JAVA_TOOL_OPTIONS="-javaagent:PATH/TO/opentelemetry-javaagent.jar"
export OTEL_TRACES_EXPORTER=console
export OTEL_METRICS_EXPORTER=console
export OTEL_LOGS_EXPORTER=console
export OTEL_METRIC_EXPORT_INTERVAL=15000
```

> 注意：`OTEL_METRIC_EXPORT_INTERVAL=15000` 仅建议在测试期间使用，以加快指标可见性——默认间隔更长。

**第三步：** 重启应用，然后在另一个终端执行：
```sh
curl localhost:8080/rolldice
```

#### 4. 预期输出

**追踪/日志** — 每次请求产生来自 `otel.javaagent` 的 Span 输出，包括 Span ID、HTTP 属性（`http.method`、`http.status_code`、`http.route`）和线程信息。

**指标** — 关闭时，agent 刷新所有采集的指标。示例输出包含 19 个指标，包括 JVM 缓冲区统计如 `process.runtime.jvm.buffer.limit`。

---

## OpenTelemetry Collector

> 原文参考：https://opentelemetry.io/docs/collector/

OTel Collector 提供一个与厂商无关的遥测数据接收、处理和导出管道，将原本可能需要多个 agent 的工作整合到单个可部署单元中。

### 核心目标

| 目标 | 说明 |
|------|------|
| **易用性** | 合理的默认值、支持主流协议、开箱即用 |
| **性能** | 在不同负载下保持稳定 |
| **可观测性** | 设计为示范性可观测服务 |
| **可扩展性** | 无需修改核心代码即可自定义 |
| **统一性** | 单一代码库支持追踪、指标和日志，可部署为 agent 或 collector |

### 何时使用 Collector vs 直接导出

| 场景 | 推荐 |
|------|------|
| 入门或小型/开发环境 | 直接发送到后端即可 |
| 生产环境 | 推荐使用 Collector |

使用 Collector 的优势：服务可以快速卸载数据，而 Collector 负责处理"重试、批处理、加密，甚至敏感数据过滤"。

设置非常简单——每种语言中默认的 OTLP 导出器默认指向本地 Collector 端点，因此启动 Collector 后立即开始接收遥测数据。

### 稳定性说明

Collector 状态标记为"混合"——各个组件的成熟度不同。每个组件在其 README 中记录其稳定性级别。关键 bug 和安全修复按支持策略保证。

### 发行版

预构建的发行版和发布制品单独维护，最新版本在 `opentelemetry-collector-releases` GitHub 仓库中跟踪。

### 主要配置组件

OTel Collector 配置由以下组件构成：

| 组件 | 作用 |
|------|------|
| **Receivers（接收器）** | 接收来自各种来源的遥测数据 |
| **Processors（处理器）** | 对数据进行转换、过滤、采样等处理 |
| **Exporters（导出器）** | 将数据发送到后端或其他目标 |
| **Connectors（连接器）** | 连接管道，允许数据在管道间流动 |
| **Extensions（扩展）** | 提供额外功能，不直接处理遥测数据 |

### 示例 Collector 配置

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  batch:

exporters:
  debug:
    verbosity: detailed
  otlp:
    endpoint: "https://your-backend:4317"

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [debug, otlp]
    metrics:
      receivers: [otlp]
      processors: [batch]
      exporters: [debug, otlp]
    logs:
      receivers: [otlp]
      processors: [batch]
      exporters: [debug, otlp]
```

### 安全建议

提供了独立的安全指南，涵盖：
- 托管最佳实践
- 配置最佳实践

---

## 参考应用规范

> 原文参考：https://opentelemetry.io/docs/getting-started/reference-application-specification/

本规范定义了一个标准化的示例应用，在所有带有 OpenTelemetry SDK 的语言中实现，用于官方入门指南。

### 总体要求

- 由各语言 SIG 负责，确保符合该语言的最佳实践
- 必须同时提供**未插桩版本**和**已插桩版本**
- 需要特定语言的 CI 验证两个版本均可构建和运行
- 必须可从 CLI 运行
- 必须包含 Dockerfile
- "必须能独立运行"——不硬依赖所在的仓库

### 服务要求

**端点：** `GET /rolldice?rolls=<n>`，监听端口 8080（可通过 `APPLICATION_PORT` 配置）

**响应行为：**

| 请求参数 | HTTP 状态码 | 响应体 |
|----------|------------|--------|
| `rolls` 缺失或为有效正整数 | `200` | 单个数字或 n 个数字（1-6）的数组 |
| `rolls` 不是数字 | `400` | `{"status": "error", "message": "Parameter rolls must be a positive integer"}` |
| `rolls` 为 0 或负数 | `500` | 无 JSON 正文 |

**可选查询参数：** `player=name`

**日志级别要求：**

| 状态码 | 日志级别 |
|--------|---------|
| < 400 | INFO |
| 400-499 | WARN（包含错误消息） |
| > 499 | ERROR |
| 调试信息 | DEBUG（包含玩家名称或 "anonymous player" 及掷出的数字） |

### 文件结构

| 文件 | 职责 |
|------|------|
| `app` 文件 | HTTP 处理 |
| `library` 文件 | 掷骰子逻辑；仅依赖 OpenTelemetry API |

### 错误处理分工

**`app` 的职责：**
- `rolls` 缺失时默认为 1
- 验证 `rolls` 是数字（失败时返回 400）

**`library` 的职责：**
- 验证 `rolls` 为正数
- 失败时抛出异常；`app` 捕获后返回 500 响应

### Library 逻辑

- `rolls == 1`：调用内部函数一次，返回该值
- `rolls > 1`：循环调用内部函数，返回数组
- 内部函数生成 1-6 的随机整数

### 插桩要求

#### SDK 初始化

- 如可能，在单独文件中初始化 SDK，由 `app` 导入
- 加载常见资源检测器：`process`、`container`、`os` 等
- `library` 仅依赖 OpenTelemetry API（非 SDK）
- 通过 `OTEL_SERVICE_NAME` / `OTEL_RESOURCE_ATTRIBUTES` 设置服务属性

#### 导出器

- stdout/console 导出器
- OTLP 导出器

#### 其他配置

- 诊断日志理想情况下通过 `OTEL_LOG_LEVEL` 控制
- 使用 HTTP 框架的插桩库（优先选择覆盖追踪和指标且具有稳定 HTTP 语义约定的库）
- 如不存在插桩库，在 `app` 处理器中手动添加 Span 和指标
- 日志桥（Log Bridge）使现有日志自动被采集和导出

#### `library` 中的 Span

**外层函数 Span：**
- 追踪持续时间
- 记录异常
- 添加 `rolls` 值和 `code.*` 属性

**内层函数 Span：**
- 追踪持续时间
- 添加生成的随机数作为属性

#### `library` 中的指标

| 指标类型 | 用途 |
|---------|------|
| **计数器（Counter）** | 外层函数的调用次数 |
| **直方图（Histogram）** | 结果分布（1-6） |
| **仪表（Gauge）** | `rolls` 的最后一个值 |

---

## 下一步

完成基础入门后，可以深入探索以下方向：

### 手动插桩

- 为业务逻辑添加自定义 Span 和指标
- 探索各语言的完整插桩文档

### 配置导出器

将遥测数据发送到后端：
- **Jaeger**：分布式追踪后端
- **Prometheus**：指标监控
- **OTLP**：发送到 OTel Collector，再转发到任意后端

### 零代码选项

各语言的零代码插桩详细文档：
- Python：`/docs/zero-code/python/`
- Java：Java Agent 文档
- .NET、Go、JavaScript、PHP

### Kubernetes 集成

使用 OpenTelemetry Operator 实现 Kubernetes 自动化：
- 自动注入 sidecar
- 自动插桩
- Collector 管理

### 官方 Demo

OpenTelemetry 官方 Demo 应用（`/ecosystem/demo/`）提供了更复杂的示例，包含多语言微服务，适合深入了解可观测性实践：

| 语言 | 示例服务 |
|------|---------|
| Python | Recommendation Service、Load Generator |
| Go | Checkout Service、Product Catalog、Accounting |
| Java | Ad Service |
| Kotlin | Fraud Detection Service |
| Node.js | Frontend、Payment Service |

---

## 附录：关键环境变量参考

| 环境变量 | 说明 | 示例值 |
|---------|------|--------|
| `OTEL_SERVICE_NAME` | 服务名称 | `dice-server` |
| `OTEL_RESOURCE_ATTRIBUTES` | 资源属性 | `service.name=dice,service.version=0.1.0` |
| `OTEL_TRACES_EXPORTER` | 追踪导出器 | `console`、`otlp`、`jaeger` |
| `OTEL_METRICS_EXPORTER` | 指标导出器 | `console`、`otlp`、`prometheus` |
| `OTEL_LOGS_EXPORTER` | 日志导出器 | `console`、`otlp` |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | OTLP 端点 | `http://localhost:4317` |
| `OTEL_LOG_LEVEL` | 诊断日志级别 | `INFO`、`DEBUG`、`WARN` |
| `OTEL_METRIC_EXPORT_INTERVAL` | 指标导出间隔（毫秒） | `15000`（测试用） |
| `APPLICATION_PORT` | 应用端口（参考应用） | `8080` |

---

*文档生成时间：2026-07-28*  
*基于 OpenTelemetry 官方文档整理，原文链接：https://opentelemetry.io/docs/getting-started/*

