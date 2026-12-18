# 使用 OpenTelemetry Python 收集日志

> 原文标题：Collecting Logs with OpenTelemetry Python
> 原文链接：<https://opentelemetry.io/blog/2023/logs-collection/>
> 发布日期：2023-08-15

---

## 核心要点

- 用 Python 演示日志收集的三级演进：print 直出、写文件 + Collector 采集、日志桥接 API 直接发 OTLP
- 最高级做法（「Yoda 级别」）通过 OTel Logs Bridge API 让日志自带 TraceId/SpanId，与链路天然关联
- 中间级做法依赖 Collector 的 filelog receiver 从文件尾部读取，适合无法改造代码的存量应用
- 文中给出各级别的完整可运行代码，可照抄落地

## 导读

下面，我们将逐步介绍如何使用 OpenTelemetry（OTel）进行[日志收集](https://opentelemetry.io/docs/concepts/signals/logs/)。为简单起见，我们将使用 Python 作为演示语言，但请注意，在撰写本文时，Python 的日志支持仍处于早期阶段，因此部分内容可能需要更新。（全文分 5 个小节展开。）

---

我们将展示从使用 print 语句进行日志记录（_Baby Grogu_ 级别）到将日志写入文件并结合 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)（_Expert Grogu_ 级别），再到使用 OTel 日志桥接 API 直接以 [OTLP](https://opentelemetry.io/docs/specs/otlp/) 格式（_Yoda_ 级别）将日志摄入 Collector 的演进过程。

如果你想跟着动手实践，需要安装 Docker，首先执行 `git clone https://github.com/mhausenblas/ref.otel.help.git` 并切换到 `how-to/logs-collection/` 目录。

> 💡 **译注**：Logs（日志）是 OpenTelemetry 的三大信号之一（Traces、Metrics、Logs），日志信号在 OTel 中相对较新，旨在统一日志的采集、处理与导出方式。

## Baby Grogu 级别

我们从 Baby Grogu 开始——这是一个用来保护无辜者的化名 ;）Baby Grogu 是一名初级开发者，对 Python 有一定了解，但对遥测——更准确地说对日志——一无所知也不关心。某天，Baby Grogu 被要求编写一段"Practice The Telemetry"的代码，包括捕获错误输入。代码会是什么样子？Baby Grogu 如何与外部世界沟通代码执行进度和潜在的错误情况？

首先，切换到 [baby-grogu/][repo-baby-grogu] 目录。

我们以 `baby-grogu/main.py` 中 Baby Grogu 的 Python 代码为例，关键部分在 `practice()` 函数中：

```python
start_time = time.time()
try:
    how_long_int = int(how_long)
    print(f"Starting to practice The Telemetry for {how_long_int} second(s)")
    while time.time() - start_time < how_long_int:
        next_char = random.choice(string.punctuation)
        print(next_char, end="", flush=True)
        time.sleep(0.5)
    print("\nDone practicing")
except ValueError as ve:
    print(f"I need an integer value for the time to practice: {ve}")
    return False
except Exception as e:
    print(f"An unexpected error occurred: {e}")
    return False
return True
```

上面的 Python 代码并没有做什么有用的事情，只是在指定时间内打印随机标点符号，代表"练习"过程。但请注意 Baby Grogu 在这里使用的 `print()` 函数的不同语义。

例如，当他们写 `print(next_char, end="", flush=True)` 时，实际上是在执行工作；而 `print("\nDone practicing")` 是一条表示工作已完成的信息性消息——这正是日志消息的绝佳候选！

同样，`print(f"I need an integer value for the time to practice: {ve}")` 实际上是 Baby Grogu 在表达发生了错误。

你可以用 `python3 main.py 3` 直接运行代码让 Baby Grogu 练习 3 秒，也可以使用容器化版本（需要 Python 3.11）。

对于容器化版本，我们使用以下 `Dockerfile`：

```docker
FROM python:3.11
WORKDIR /usr/src/app
COPY . .
```

上述 Dockerfile 在以下 Docker Compose 文件 `docker-compose.yaml` 中使用：

```yaml
version: '3'
services:
  baby-grogu:
    build: .
    command: python main.py 3
    volumes:
      - .:/usr/src/app
```

此时你可以运行 `docker compose -f docker-compose.yaml` 来欣赏 Baby Grogu 的成果，你应该会看到类似下面的输出（注：已编辑以聚焦最重要的部分）：

```shell
baby-grogu-baby-grogu-1  | Starting to practice The Telemetry for 2 second(s)
baby-grogu-baby-grogu-1  | /)||
baby-grogu-baby-grogu-1  | Done practicing
baby-grogu-baby-grogu-1  | Practicing The Telemetry completed: True
```

好了，Baby Grogu 做得不错，现在该休息一下了。站起来喝口水，回来后让我们升级到 OTel！

## Expert Grogu 级别

随着时间推移，Baby Grogu 学会了可观测性和遥测知识，晋升为 Expert Grogu 级别。怎么做到的？很高兴你问，让我来展示。

首先，切换到 [expert-grogu/][repo-expert-grogu] 目录。

在这个场景中，Expert Grogu 从 Python 应用中将日志写入文件（JSON 格式），然后使用 OpenTelemetry Collector 读取该日志文件，通过 OTel Collector 中的 [filelog receiver][filelog] 解析日志记录，最后使用 [debug exporter][debug] 将其输出到 `stdout`。明白了吗？让我们看看实际运行情况……

整体架构如下：

```mermaid
flowchart LR
    app["python main.py"] -->  logfile["exgru.log"]
    logfile["exgru.log"] -->  otelcol["OTel collector"]
    otelcol["OTel collector"] -->  stdout["stdout"]
```

```
┌──────────────┐    ┌────────────┐    ┌──────────────┐    ┌────────┐
│ python        │ ─▶ │ exgru.log  │ ─▶ │ OTel Collector│ ─▶ │ stdout │
│ main.py       │    │ (JSON 日志) │    │ filelog      │    │        │
│ (写日志到文件) │    │            │    │ receiver     │    │        │
└──────────────┘    └────────────┘    └──────────────┘    └────────┘
```

首先看看 Expert Grogu 在日志方面做了什么（在 `expert-grogu/main.py` 的 `practice()` 函数中）：

```python
start_time = time.time()
try:
    how_long_int = int(how_long)
    logger.info("Starting to practice The Telemetry for %i second(s)", how_long_int)
    while time.time() - start_time < how_long_int:
        next_char = random.choice(string.punctuation)
        print(next_char, end="", flush=True)
        time.sleep(0.5)
    logger.info("Done practicing")
except ValueError as ve:
    logger.error("I need an integer value for the time to practice: %s", ve)
    return False
except Exception as e:
    logger.error("An unexpected error occurred: %s", e)
    return False
return True
```

在上面的函数中，我们看到 Expert Grogu 使用 `logger.xxx()` 函数来传达状态/进度以及错误条件，例如用户为练习时间提供了错误的输入值（如 `python main.py ABC` 而非 `python main.py 5`，前者无法解析为整数）。

我们使用以下 `Dockerfile`（安装唯一的依赖 `python-json-logger==2.0.7`）：

```docker
FROM python:3.11
WORKDIR /usr/src/app
COPY requirements.txt requirements.txt
RUN pip3 install --no-cache-dir -r requirements.txt
COPY . .
```

使用以下 OTel Collector 配置（可通过 [OTelBin][otelbin-expert-grogu] 可视化）：

```yaml
receivers:
  filelog:
    include: [/usr/src/app/*.log]
    operators:
      - type: json_parser
        timestamp:
          parse_from: attributes.asctime
          layout: '%Y-%m-%dT%H:%M:%S'
        severity:
          parse_from: attributes.levelname
exporters:
  debug:
    verbosity: detailed
service:
  pipelines:
    logs:
      receivers: [filelog]
      exporters: [debug]
```

> 💡 **译注**：filelog receiver 是 OTel Collector 中用于读取日志文件的 receiver，支持多种 operator（如 json_parser、regex_parser 等）来解析原始日志文本，提取时间戳、严重级别和属性。Collector 流水线为 receiver → processor → exporter。

在如下 Docker Compose 文件中，我们将上述内容整合在一起：

```yaml
version: '3'
services:
  collector:
    image: otel/opentelemetry-collector-contrib:latest
    volumes:
      - ./otel-config.yaml:/etc/otelcol-contrib/config.yaml
      - ./:/usr/src/app
    command: ['--config=/etc/otelcol-contrib/config.yaml']
    ports:
      - '4317:4317'
  baby-grogu:
    build: .
    command: python main.py 10
    volumes:
      - .:/usr/src/app
```

运行 `docker compose -f docker-compose.yaml`，你应该会看到类似下面的输出：

```log
expert-grogu-collector-1   | 2023-11-15T17:21:32.811Z   info    service@v0.88.0/telemetry.go:84 Setting up own telemetry...
expert-grogu-collector-1   | 2023-11-15T17:21:32.812Z   info    service@v0.88.0/telemetry.go:201        Serving Prometheus metrics      {"address": ":8888", "level": "Basic"}
expert-grogu-collector-1   | 2023-11-15T17:21:32.812Z   info    exporter@v0.88.0/exporter.go:275        Deprecated component. Will be removed in future releases.       {"kind": "exporter", "data_type": "logs", "name": "logging"}
expert-grogu-collector-1   | 2023-11-15T17:21:32.812Z   info    service@v0.88.0/service.go:143  Starting otelcol-contrib...     {"Version": "0.88.0", "NumCPU": 4}
expert-grogu-collector-1   | 2023-11-15T17:21:32.812Z   info    extensions/extensions.go:33     Starting extensions...
expert-grogu-collector-1   | 2023-11-15T17:21:32.812Z   info    adapter/receiver.go:45  Starting stanza receiver        {"kind": "receiver", "name": "filelog", "data_type": "logs"}
expert-grogu-collector-1   | 2023-11-15T17:21:32.813Z   info    service@v0.88.0/service.go:169  Everything is ready. Begin running and processing data.
expert-grogu-collector-1   | 2023-11-15T17:21:33.014Z   info    fileconsumer/file.go:182        Started watching file   {"kind": "receiver", "name": "filelog", "data_type": "logs", "component": "fileconsumer", "path": "/usr/src/app/exgru.log"}
expert-grogu-collector-1   | 2023-11-15T17:21:33.113Z   info    LogsExporter    {"kind": "exporter", "data_type": "logs", "name": "logging", "resource logs": 1, "log records": 4}
expert-grogu-collector-1   | ResourceLog #0
expert-grogu-collector-1   | Resource SchemaURL:
expert-grogu-collector-1   | ScopeLogs #0
expert-grogu-collector-1   | ScopeLogs SchemaURL:
expert-grogu-collector-1   | InstrumentationScope
expert-grogu-collector-1   | LogRecord #0
expert-grogu-collector-1   | ObservedTimestamp: 2023-11-15 17:21:33.01473246 +0000 UTC
expert-grogu-collector-1   | Timestamp: 2023-11-15 17:16:58 +0000 UTC
expert-grogu-collector-1   | SeverityText: INFO
expert-grogu-collector-1   | SeverityNumber: Info(9)
expert-grogu-collector-1   | Body: Str({"asctime": "2023-11-15T17:16:58", "levelname": "INFO", "message": "Starting to practice The Telemetry for 10 second(s)", "taskName": null})
expert-grogu-collector-1   | Attributes:
expert-grogu-collector-1   |      -> log.file.name: Str(exgru.log)
expert-grogu-collector-1   |      -> asctime: Str(2023-11-15T17:16:58)
expert-grogu-collector-1   |      -> levelname: Str(INFO)
expert-grogu-collector-1   |      -> message: Str(Starting to practice The Telemetry for 10 second(s))
expert-grogu-collector-1   |      -> taskName: Str(<nil>)
expert-grogu-collector-1   | Trace ID:
expert-grogu-collector-1   | Span ID:
expert-grogu-collector-1   | Flags: 0
expert-grogu-collector-1   | LogRecord #1
expert-grogu-collector-1   | ObservedTimestamp: 2023-11-15 17:21:33.014871669 +0000 UTC
expert-grogu-collector-1   | Timestamp: 2023-11-15 17:17:08 +0000 UTC
expert-grogu-collector-1   | SeverityText: INFO
expert-grogu-collector-1   | SeverityNumber: Info(9)
expert-grogu-collector-1   | Body: Str({"asctime": "2023-11-15T17:17:08", "levelname": "INFO", "message": "Done practicing", "taskName": null})
expert-grogu-collector-1   | Attributes:
expert-grogu-collector-1   |      -> log.file.name: Str(exgru.log)
expert-grogu-collector-1   |      -> asctime: Str(2023-11-15T17:17:08)
expert-grogu-collector-1   |      -> levelname: Str(INFO)
expert-grogu-collector-1   |      -> message: Str(Done practicing)
expert-grogu-collector-1   |      -> taskName: Str(<nil>)
expert-grogu-collector-1   | Trace ID:
expert-grogu-collector-1   | Span ID:
expert-grogu-collector-1   | Flags: 0
expert-grogu-collector-1   | LogRecord #2
expert-grogu-collector-1   | ObservedTimestamp: 2023-11-15 17:21:33.01487521 +0000 UTC
expert-grogu-collector-1   | Timestamp: 2023-11-15 17:17:08 +0000 UTC
expert-grogu-collector-1   | SeverityText: INFO
expert-grogu-collector-1   | SeverityNumber: Info(9)
expert-grogu-collector-1   | Body: Str({"asctime": "2023-11-15T17:17:08", "levelname": "INFO", "message": "Practicing The Telemetry completed: True", "taskName": null})
expert-grogu-collector-1   | Attributes:
expert-grogu-collector-1   |      -> message: Str(Practicing The Telemetry completed: True)
expert-grogu-collector-1   |      -> taskName: Str(<nil>)
expert-grogu-collector-1   |      -> asctime: Str(2023-11-15T17:17:08)
expert-grogu-collector-1   |      -> log.file.name: Str(exgru.log)
expert-grogu-collector-1   |      -> levelname: Str(INFO)
expert-grogu-collector-1   | Trace ID:
expert-grogu-collector-1   | Span ID:
expert-grogu-collector-1   | Flags: 0
expert-grogu-collector-1   | LogRecord #3
expert-grogu-collector-1   | ObservedTimestamp: 2023-11-15 17:21:33.01487771 +0000 UTC
expert-grogu-collector-1   | Timestamp: 2023-11-15 17:21:32 +0000 UTC
expert-grogu-collector-1   | SeverityText: INFO
expert-grogu-collector-1   | SeverityNumber: Info(9)
expert-grogu-collector-1   | Body: Str({"asctime": "2023-11-15T17:21:32", "levelname": "INFO", "message": "Starting to practice The Telemetry for 10 second(s)", "taskName": null})
expert-grogu-collector-1   | Attributes:
expert-grogu-collector-1   |      -> log.file.name: Str(exgru.log)
expert-grogu-collector-1   |      -> asctime: Str(2023-11-15T17:21:32)
expert-grogu-collector-1   |      -> levelname: Str(INFO)
expert-grogu-collector-1   |      -> message: Str(Starting to practice The Telemetry for 10 second(s))
expert-grogu-collector-1   |      -> taskName: Str(<nil>)
expert-grogu-collector-1   | Trace ID:
expert-grogu-collector-1   | Span ID:
expert-grogu-collector-1   | Flags: 0
```

## Yoda 级别

现在我们切换到 Yoda 视角——一位遥测大师。

首先，切换到 [yoda/][repo-yoda] 目录。

在这个场景中，我们看到 Yoda 在 Python 应用中使用 OTel 日志桥接 API 直接以 [OpenTelemetry Protocol][otlp]（OTLP）格式将日志摄入 OTel Collector。这比先写入文件再让 Collector 读取的方式更快、更可靠！

Yoda 使用的整体架构如下：

```mermaid
flowchart LR
    app["python main.py"]-- OTLP --> otelcol["OTel collector"]
    otelcol["OTel collector"] -->  stdout["stdout"]
```

```
┌──────────────┐ OTLP  ┌──────────────┐    ┌────────┐
│ python        │ ────▶ │ OTel Collector│ ─▶ │ stdout │
│ main.py       │ gRPC  │ otlp receiver │    │        │
│ (日志桥接 API) │ :4317 │ → debug      │    │        │
└──────────────┘       └──────────────┘    └────────┘
```

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 的标准数据传输协议，gRPC 默认端口 4317，HTTP 默认端口 4318。使用日志桥接 API 可直接将日志以 OTLP 发送到 Collector，无需中间文件。

使用以下 OTel Collector 配置（可通过 [OTelBin][otelbin-yoda] 可视化）：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
exporters:
  debug:
    verbosity: detailed
service:
  pipelines:
    logs:
      receivers: [otlp]
      exporters: [debug]
```

运行 `docker compose -f docker-compose.yaml` 启动 Yoda 的配置，你应该会看到类似下面的输出：

```shell
yoda-collector-1   | 2023-11-15T16:54:22.545Z   info    service@v0.88.0/telemetry.go:84 Setting up own telemetry...
yoda-collector-1   | 2023-11-15T16:54:22.546Z   info    service@v0.88.0/telemetry.go:201        Serving Prometheus metrics      {"address": ":8888", "level": "Basic"}
yoda-collector-1   | 2023-11-15T16:54:22.546Z   info    exporter@v0.88.0/exporter.go:275        Deprecated component. Will be removed in future releases.       {"kind": "exporter", "data_type": "logs", "name": "logging"}
yoda-collector-1   | 2023-11-15T16:54:22.547Z   info    service@v0.88.0/service.go:143  Starting otelcol-contrib...     {"Version": "0.88.0", "NumCPU": 4}
yoda-collector-1   | 2023-11-15T16:54:22.547Z   info    extensions/extensions.go:33     Starting extensions...
yoda-collector-1   | 2023-11-15T16:54:22.547Z   warn    internal@v0.88.0/warning.go:40  Using the 0.0.0.0 address exposes this server to every network interface, which may facilitate Denial of Service attacks    {"kind": "receiver", "name": "otlp", "data_type": "logs", "documentation": "https://github.com/open-telemetry/opentelemetry-collector/blob/main/docs/security-best-practices.md#safeguards-against-denial-of-service-attacks"}
yoda-collector-1   | 2023-11-15T16:54:22.549Z   info    otlpreceiver@v0.88.0/otlp.go:83 Starting GRPC server    {"kind": "receiver", "name": "otlp", "data_type": "logs", "endpoint": "0.0.0.0:4317"}
yoda-collector-1   | 2023-11-15T16:54:22.550Z   info    service@v0.88.0/service.go:169  Everything is ready. Begin running and processing data.
yoda-collector-1   | 2023-11-15T16:54:27.667Z   info    LogsExporter    {"kind": "exporter", "data_type": "logs", "name": "logging", "resource logs": 1, "log records": 1}
yoda-collector-1   | ResourceLog #0
yoda-collector-1   | Resource SchemaURL:
yoda-collector-1   | Resource attributes:
yoda-collector-1   |      -> telemetry.sdk.language: Str(python)
yoda-collector-1   |      -> telemetry.sdk.name: Str(opentelemetry)
yoda-collector-1   |      -> telemetry.sdk.version: Str(1.21.0)
yoda-collector-1   |      -> service.name: Str(train-the-telemetry)
yoda-collector-1   |      -> service.instance.id: Str(33992a23112e)
yoda-collector-1   | ScopeLogs #0
yoda-collector-1   | ScopeLogs SchemaURL:
yoda-collector-1   | InstrumentationScope opentelemetry.sdk._logs._internal
yoda-collector-1   | LogRecord #0
yoda-collector-1   | ObservedTimestamp: 1970-01-01 00:00:00 +0000 UTC
yoda-collector-1   | Timestamp: 2023-11-15 16:54:22.651675136 +0000 UTC
yoda-collector-1   | SeverityText: INFO
yoda-collector-1   | SeverityNumber: Info(9)
yoda-collector-1   | Body: Str(Starting to practice The Telemetry for 10 second(s))
yoda-collector-1   | Trace ID:
yoda-collector-1   | Span ID:
yoda-collector-1   | Flags: 0
yoda-collector-1   |    {"kind": "exporter", "data_type": "logs", "name": "logging"}
yoda-collector-1   | 2023-11-15T16:54:32.715Z   info    LogsExporter    {"kind": "exporter", "data_type": "logs", "name": "logging", "resource logs": 1, "log records": 2}
yoda-collector-1   | ResourceLog #0
yoda-collector-1   | Resource SchemaURL:
yoda-collector-1   | Resource attributes:
yoda-collector-1   |      -> telemetry.sdk.language: Str(python)
yoda-collector-1   |      -> telemetry.sdk.name: Str(opentelemetry)
yoda-collector-1   |      -> telemetry.sdk.version: Str(1.21.0)
yoda-collector-1   |      -> service.name: Str(train-the-telemetry)
yoda-collector-1   |      -> service.instance.id: Str(33992a23112e)
yoda-collector-1   | ScopeLogs #0
yoda-collector-1   | ScopeLogs SchemaURL:
yoda-collector-1   | InstrumentationScope opentelemetry.sdk._logs._internal
yoda-collector-1   | LogRecord #0
yoda-collector-1   | ObservedTimestamp: 1970-01-01 00:00:00 +0000 UTC
yoda-collector-1   | Timestamp: 2023-11-15 16:54:32.713701888 +0000 UTC
yoda-collector-1   | SeverityText: INFO
yoda-collector-1   | SeverityNumber: Info(9)
yoda-collector-1   | Body: Str(Done practicing)
yoda-collector-1   | Trace ID:
yoda-collector-1   | Span ID:
yoda-collector-1   | Flags: 0
yoda-collector-1   | LogRecord #1
yoda-collector-1   | ObservedTimestamp: 1970-01-01 00:00:00 +0000 UTC
yoda-collector-1   | Timestamp: 2023-11-15 16:54:32.714062336 +0000 UTC
yoda-collector-1   | SeverityText: INFO
yoda-collector-1   | SeverityNumber: Info(9)
yoda-collector-1   | Body: Str(Practicing The Telemetry completed: True)
yoda-collector-1   | Trace ID:
yoda-collector-1   | Span ID:
yoda-collector-1   | Flags: 0
yoda-collector-1   |    {"kind": "exporter", "data_type": "logs", "name": "logging"}
yoda-baby-grogu-1  | =`;*'+.|,+?):(*-<}~}
```

有趣吧？现在你可以尝试修改 Yoda 的源代码来添加更多上下文信息，并添加 processor 来在日志记录通过 Collector 时对其进行操作。

愿 _The Telemetry_ 与你同在，年轻的 Padawan！

## 下一步？

现在你已经熟悉了 _The Telemetry_ 及其最佳实践，你可以扩展 Yoda 的代码来做以下事情：

1. 添加更多上下文。例如，尝试使用 [OTel resource 属性](https://opentelemetry.io/docs/concepts/resources/)和[语义约定](https://opentelemetry.io/docs/concepts/semantic-conventions/)来使执行上下文更明确。
1. 在 OTel Collector 中丰富日志内容或过滤特定严重级别，使用 [transform 或 attributes processor](https://opentelemetry.io/docs/collector/transforming-telemetry/) 等 processor。
1. 在合理的地方通过发射 span 来添加[追踪](https://opentelemetry.io/docs/concepts/signals/traces/)支持。
1. 在设置中添加 OpenSearch 等可观测性后端（连同 [Data Prepper][]），以 OTLP 格式摄入 span 和日志。
1. 一旦在后端摄入了 traces 和 logs，尝试在后端配合 Grafana 等前端关联这两种遥测信号类型。
1. 使用[自动插桩](https://opentelemetry.io/docs/concepts/instrumentation/zero-code/)进一步丰富遥测数据。

社区目前正在开发 [Events API Interface][otel-logs-events]，这是你继续研究并可能提供反馈的好地方。

> 💡 **译注**：将 traces 与 logs 关联是 OTel 的核心优势之一——日志记录可以携带 Trace ID 和 Span ID，使你能在后端从日志直接跳转到对应的 trace，反之亦然，实现端到端的故障排查。

## 致谢与参考资料

感谢 [Severin Neumann][svrnm] 和 [Houssam Chehab][hossko]，你们非常有耐心，对让 Yoda 级别正常运行至关重要，我欠你们一份人情！

如果你想深入了解 OTel 日志收集（尤其是 Python 方面），请查看以下资源：

- [OpenTelemetry Logging][otel-logs-spec]（OTel 文档）
- [Events API Interface][otel-logs-events]（OTel 文档）
- [General Logs Attributes][otel-semconv-logs]（语义约定）
- [OpenTelemetry Python][otel-python-repo]（GitHub 仓库）
- [A language-specific implementation of OpenTelemetry in Python][otel-python]（OTel 文档）
- [OpenTelemetry Logging Instrumentation][py-docs-logs]（Python 文档）
- [OpenTelemetry Logs SDK example][py-docs-logs-example]（Python 文档）

[repo-baby-grogu]:
  https://github.com/mhausenblas/ref.otel.help/tree/6902fc3086c0e00c40094438f96ded5deaaa1d97/how-to/logs-collection/baby-grogu?from_branch=main
[repo-expert-grogu]:
  https://github.com/mhausenblas/ref.otel.help/tree/ccb846659399810c8479e92b8f4b69c540182b2f/how-to/logs-collection/expert-grogu?from_branch=main
[repo-yoda]:
  https://github.com/mhausenblas/ref.otel.help/tree/477deb72f855c5e14d031fb787c812afd05cbd45/how-to/logs-collection/yoda?from_branch=main
[filelog]:
  https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/72087f655403778da46f4168dca2433fa0775098/receiver/filelogreceiver?from_branch=main
[debug]:
  https://github.com/open-telemetry/opentelemetry-collector/tree/d25efc7e2f31a3ba5347d0725a22d7bed1b4015d/exporter/debugexporter?from_branch=main
[otelbin-expert-grogu]:
  https://www.otelbin.io/?#config=receivers%3A*N__filelog%3A*N____include%3A_%5B_%2Fusr%2Fsrc%2Fapp%2F**.log_%5D*N____start*_at%3A_beginning*N____operators%3A*N____-_type%3A_json*_parser*N______timestamp%3A*N________parse*_from%3A_attributes.asctime*N________layout%3A_*%22*.Y-*.m-*.dT*.H%3A*.M%3A*.S*%22*N______severity%3A*N________parse*_from%3A_attributes.levelname*Nexporters%3A*N__logging%3A*N____verbosity%3A_detailed*Nservice%3A*N__pipelines%3A*N____logs%3A*N______receivers%3A_%5B_filelog_%5D*N______exporters%3A_%5B_logging_%5D%7E
[otlp]: /docs/specs/otlp/
[otelbin-yoda]:
  https://www.otelbin.io/?#config=receivers%3A*N__otlp%3A*N____protocols%3A*N______grpc%3A*Nexporters%3A*N__logging%3A*N____verbosity%3A_detailed*Nservice%3A*N__pipelines%3A*N____logs%3A*N______receivers%3A_%5B_otlp_%5D*N______exporters%3A_%5B_logging_%5D%7E
[data prepper]: https://opensearch.org/docs/latest/data-prepper/index/
[svrnm]: https://github.com/svrnm
[hossko]: https://github.com/hossko
[otel-logs-spec]: /docs/specs/otel/logs/
[otel-logs-events]: /docs/specs/otel/logs/event-api/
[otel-semconv-logs]: /docs/specs/semconv/general/logs/
[otel-python-repo]: https://github.com/open-telemetry/opentelemetry-python
[otel-python]: /docs/languages/python/
[py-docs-logs]:
  https://opentelemetry-python-contrib.readthedocs.io/en/latest/instrumentation/logging/logging.html
[py-docs-logs-example]:
  https://opentelemetry-python.readthedocs.io/en/latest/examples/logs/README.html

---

## 总结

**关键结论**

- 用 Python 演示日志收集的三级演进：print 直出、写文件 + Collector 采集、日志桥接 API 直接发 OTLP
- 最高级做法（「Yoda 级别」）通过 OTel Logs Bridge API 让日志自带 TraceId/SpanId，与链路天然关联
- 中间级做法依赖 Collector 的 filelog receiver 从文件尾部读取，适合无法改造代码的存量应用

**行文脉络**

- Baby Grogu 级别
- Expert Grogu 级别
- Yoda 级别
- 下一步？
- 致谢与参考资料

*（本段由正文结构与核心要点自动整理。）*
