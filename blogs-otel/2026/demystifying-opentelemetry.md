# 揭开 OpenTelemetry 的神秘面纱：为何不必害怕传统环境中的可观测性

> 原文标题：Demystifying OpenTelemetry: Why You Shouldn't Fear Observability in Traditional Environments
> 原文链接：https://opentelemetry.io/blog/2026/demystifying-opentelemetry/
> 发布日期：文中未注明

---

## 核心要点

- 案例包括通过 MQTT 报告数据的机器人手臂传感器、写入磁盘日志的遗留应用、支持生产的 SQL Server 和 Windows 机器
- 桥接应用直接发出 metrics
- 后端从 span attributes 生成 metrics

## 导读

数十年来，传统技术环境——从本地数据中心到遗留应用和工业控制系统——一直支撑着许多组织的核心业务。这些系统久经考验，深深嵌入业务运营中，但在现代化 IT 实践（尤其是可观测性）方面也带来了独特挑战。（全文分 4 个小节展开。）

---

**在传统环境中实施可观测性的挑战：**

- 嘈杂、非结构化的日志使提取有意义的信息变得困难。
- 跨不同工具或系统的监控数据孤岛导致碎片化的可见性。
- 遗留应用和系统中有限的插桩阻碍了现代 metrics 和 traces 的采集。
- 团队通常担心添加新的可观测性工具可能带来的性能影响。
- 将遗留协议或硬件与现代平台桥接集成可能很困难。

为使问题具体化，让我们跟随一家虚构的制造公司，它有一条繁忙的生产线。在这里，一支配备传感器的机械臂队伍通过 MQTT 向中央代理报告运行数据。一个遗留应用将生产事件和错误记录到磁盘，同时一组 SQL Server 和 Windows 机器支持生产、分析和库存。听起来熟悉？这正是许多试图桥接新旧世界的组织的现实。

![虚构组织可观测性架构图](https://opentelemetry.io/blog/2026/demystifying-opentelemetry/fictional-organization-architecture.png)

与插桩内建的云原生环境不同，遗留和工业系统依赖不一致的日志、有限的 metrics 和碎片化的工具。这导致缺乏可见性，使故障排查、调优和维护缓慢而痛苦。当组织寻求提升可靠性并加速转型时，可观测性不再是"锦上添花"——而是战略必需品。但通往可观测性和标准化于 OpenTelemetry 的道路常常被持久的迷雾笼罩。让我们打破几个迷思！

## 迷思一：我们的系统只会产生一堆无用的日志——这里没法做可观测性。

想想你的遗留生产系统：也许你有旧机器或应用，只是把一行行纯文本日志吐到文件里。没有 JSON、没有结构、没有 API——只有无尽的文本行。很容易假设无法从那堆混乱中提取有意义的洞察。

### 为什么这个迷思存在（遗留日志）

在许多传统环境中，无论是生产线、遗留应用还是工业控制系统，你可能看到的唯一数字"信号"就是一堆原始的、非结构化的日志文件。对运营经理来说，这些文件令人沮丧地不透明。她或他深切关注特定故障；知道 Line 1 是因为"Jam"还是"LowPressure"停机，决定了即时响应和维护策略。但当关键数据被埋在 **FAULT_DETECTED: Line1, Fault=Jam** 这样的非结构化文本中时，标准监控仪表盘看不到它。你无法对文本绘图，无法轻易对文件中字符串设置告警，当然也无法看到随时间变化的趋势。这导致了这些系统对观察者封闭的迷思。但借助 OpenTelemetry 等现代可观测性工具，这些"无用"的日志可以成为运营洞察的金矿。

### 遗留日志行示例

```console
2026-01-04 00:39:58 | PRODUCT_COMPLETED: Line1, Count=1
2026-01-04 00:40:00 | FAULT_DETECTED: Line2, Fault=LowPressure
2026-01-04 00:40:02 | MACHINE_START: Line2
2026-01-04 00:40:07 | FAULT_DETECTED: Line2, Fault=Overheat
2026-01-04 00:40:10 | MACHINE_START: Line2
2026-01-04 00:40:14 | PRODUCT_COMPLETED: Line1, Count=1
2026-01-04 00:40:18 | MACHINE_START: Line2
2026-01-04 00:40:21 | PRODUCT_COMPLETED: Line1, Count=1
2026-01-04 00:40:27 | SENSOR_READING: Line1, Temp=83.9
2026-01-04 00:40:29 | FAULT_DETECTED: Line1, Fault=LowPressure
2026-01-04 00:40:32 | SENSOR_READING: Line1, Temp=84.7
2026-01-04 00:40:34 | PRODUCT_COMPLETED: Line1, Count=1
```

### 如何让这个系统变得可观测

OpenTelemetry Collector 可以实时监视这些文件，解析事件，在不需要修改遗留应用任何代码的情况下，将它们转换为结构化的 metrics。

#### OpenTelemetry Collector 配置示例

```yaml
receivers:
  filelog:
    include: [/logs/legacy.log]
    start_at: end
    operators:
      # 1. 通用解析：捕获 Timestamp、Event、Line，其余放入 'params'
      - type: regex_parser
        regex:
          '^(?P<timestamp>.+?) \| (?P<event_type>[A-Z_]+): (?P<line>Line\d+)(?:,
          (?P<params>.*))?'
        timestamp:
          parse_from: attributes.timestamp
          layout: '%Y-%m-%d %H:%M:%S'

      # 2. 特定提取：仅在 'params' 中查找 "Fault="
      - type: regex_parser
        regex: 'Fault=(?P<fault>\w+)'
        parse_from: attributes.params
        if: 'attributes.params != nil'

connectors:
  count:
    logs:
      machine_events_total:
        description: 'Count of manufacturing events by type, line, and fault.'
        attributes:
          - key: event_type
            default_value: 'unknown'
          - key: line
            default_value: 'unknown'
          - key: fault
            default_value: 'none' # 未找到 fault 时自动应用

service:
  pipelines:
    logs:
      receivers: [filelog]
      exporters: [count]
    metrics/generated:
      receivers: [count]
      exporters: [prometheus]
```

#### 工作原理

- **链式解析：** filelog receiver 首先识别高层级事件（例如 FAULT_DETECTED），然后运行第二次特定检查来提取 Fault 类型（如 "Jam" 或 "Overheat"）。这使配置健壮且易读。
- **Metric 生成：** count connector 将这些解析后的日志转换为名为 `machine_events_total` 的 metric。

#### 结果

通过此配置，你的旧文本日志变成了结构化、可查询的数据源。你的运营经理现在可以打开仪表盘，准确看到过去一小时 "Line 1" 发生了多少次 "Jam" 故障，在不修改遗留应用一行代码的情况下支持数据驱动的决策。迷思破解！

Prometheus 中的仪表盘示例：

![显示系统故障的 Prometheus 仪表盘](https://opentelemetry.io/blog/2026/demystifying-opentelemetry/prometheus-faults-dashboard.png)

> 💡 **译注**：filelog receiver 是 Collector 中用于读取日志文件的接收器组件。count connector 是一种连接器组件，可将日志数据转换为 metric（指标）数据。regex_parser 是 filelog receiver 中的操作器（operator），用于通过正则表达式解析日志行。

## 迷思二：我们的 IoT 设备将遥测数据发布到 MQTT broker，因此无法与 OpenTelemetry 集成。

我们的生产线依赖机械臂和传感器，它们将读数发送到 MQTT（Message Queuing Telemetry Transport，消息队列遥测传输）broker——这是物联网（IoT）的行业标准，但不是 OpenTelemetry 原生理解的协议。这是否意味着我们被困在没有现代监控的处境中？

### 为什么这个迷思存在（IoT 与 MQTT 集成）

MQTT 是无数工业和 IoT 环境的消息传递骨干，可靠地将传感器数据从设备传输到 broker。然而，由于 MQTT 使用自己的轻量级协议和生态系统，许多团队假设他们的传感器数据无法轻易引入现代可观测性管道。一些 MQTT broker 现已原生集成 OpenTelemetry，允许使用 OTLP 协议直接导出 metrics 和 traces。如果你使用支持此功能的现代 broker，只需将 broker 指向 Collector 的 OTLP 端点——无需额外代码。

如果你的 broker 不支持 OTLP 导出，你仍然没有受阻。你可以使用轻量级桥接服务订阅 MQTT 主题并将消息转发到 OpenTelemetry Collector。

### IoT 传感器发送的数据示例

在我们的案例中，机械臂传感器发布到 MQTT 的 payload 可能如下：

```json
{
  "device_id": "robot-arm-7",
  "job_id": "abc123",
  "temp": 78.4,
  "humidity": 32.6,
  "job_start": "2025-12-19T12:00:02Z",
  "job_end": "2025-12-19T12:00:05Z"
}
```

这条消息告诉我们哪个设备发送了它、作业的详情以及相关传感器读数。

### 在 MQTT 桥接应用中创建 traces 和 spans

要获得真正的端到端可见性（不仅仅是 metrics），你可以创建一个 OpenTelemetry span 来表示每个设备作业的持续时间和上下文。这让你能将特定设备作业与下游处理、延迟或错误关联起来，更容易分析设备行为和性能随时间的变化。在高级场景中，如进程间不通过 HTTP 通信时，OpenTelemetry 允许你使用环境变量传播 trace context，使下游进程能将其遥测链接到原始作业。更多信息请参见 [OpenTelemetry 环境变量上下文传播文档](https://opentelemetry.io/docs/specs/otel/context/env-carriers/)。

以下代码片段展示了一个示例 MQTT 桥接 Python 应用，它监听传感器消息，提取作业计时，并创建反映作业持续时间的 span：

```python
import json
import datetime
import paho.mqtt.client as mqtt
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# OpenTelemetry tracing 设置
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)
span_processor = BatchSpanProcessor(OTLPSpanExporter(endpoint="http://collector:4318/v1/traces"))
trace.get_tracer_provider().add_span_processor(span_processor)

def on_message(client, userdata, msg):
    payload = json.loads(msg.payload.decode())
    job_start = datetime.datetime.fromisoformat(payload["job_start"].replace("Z", "+00:00"))
    job_end = datetime.datetime.fromisoformat(payload["job_end"].replace("Z", "+00:00"))

    span = tracer.start_span(
        "robotic_job",
        start_time=job_start.timestamp(),
    )
    try:
        span.set_attribute("device_id", payload["device_id"])
        span.set_attribute("job_id", payload["job_id"])
        span.set_attribute("temperature", payload["temp"])
        span.set_attribute("humidity", payload["humidity"])
        # ...additional processing...
    finally:
        span.end(end_time=job_end.timestamp())

# 设置 MQTT 客户端
client = mqtt.Client()
client.on_message = on_message
client.connect("mqtt-broker", 1883)
client.subscribe("production/robot-arms")
client.loop_forever()
```

Jaeger 中的 span 示例：

![显示示例 span 的 Jaeger trace](https://opentelemetry.io/blog/2026/demystifying-opentelemetry/sample-span-jaeger.png)

#### 这里的技巧是什么？

通过显式指定 `start_time=job_start.timestamp()`（以及可选的 `end_time`），span 可以精确跟踪作业的真实世界执行，即使消息稍后才被处理。这为你提供了准确、可查询的 trace，准确显示每个作业何时发生以及跨设备、处理步骤和后端耗时多久。

你有几种将 IoT 传感器数据转换为仪表盘和告警用 metrics 的选项：

- **从桥接应用直接发出 metrics：** 你可以使用 OpenTelemetry 的 metrics API 发送自定义 metrics（如温度、湿度或作业持续时间），与 span 并行或替代 span。

- **编写专用处理器：** 构建自定义 OpenTelemetry Collector 处理器，从传入的 span 中提取属性并派生 metrics。
- **利用你的可观测性后端：** 许多现代后端可以从 span 属性生成 metrics，使你只需最少的额外管道工作即可将作业遥测转化为可操作、可查询的 metrics。

### 总结

如果你的 MQTT broker 支持 OpenTelemetry，使用原生 OTLP 导出实现无缝集成。如果不支持，一个简单的桥接应用就可以将你的传感器和事件流转化为完整的可观测性数据。现代可观测性后端通过允许从 span 属性派生 metrics，使这一过程更加容易，因此你可以以极少的摩擦从 IoT 信号获得有意义的洞察。如果你需要更深入的集成或自定义处理，可以直接在 Collector 中构建自定义 MQTT receiver——参见 [OpenTelemetry 自定义 receiver 指南](https://opentelemetry.io/docs/collector/extend/custom-component/receiver/)。迷思破解！

## 迷思三：Windows 和 SQL Server 环境与可观测性不兼容。

Windows 机器和 SQL Server 是我们运营的骨干，运行从分析到库存的一切。然而许多人认为这些平台对现代、开放的可观测性工具来说遥不可及。

### 为什么这个迷思存在（Windows 和 SQL Server）

一种常见的看法是，监控和可观测性只在云原生或基于 Linux 的系统中可能实现，使经典 Windows 服务器和 SQL Server 工作负载无法触及。实际上，OpenTelemetry Collector 通过专用 receiver 支持这两种环境，只需最少的配置。让我们来拆解一下。

### 用 OpenTelemetry Collector 观测 SQL Server

许多组织依赖 SQL Server 数据库进行生产、分析或库存管理。通过 OpenTelemetry Collector 的 [sqlserver receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/ab56dd45ea2240f7014470bcc31c1b3fafc1ef19/receiver/sqlserverreceiver?from_branch=main)，你可以直接抓取健康和性能 metrics，无需在数据库主机上安装 agent。以下是展示如何设置的示例配置：

```yaml
receivers:
  sqlserver/sql1:
    collection_interval: 30s
    username: oteluser
    password: YourStrong!Passw0rd
    server: sql-server-1
    port: 1433

  sqlserver/sql2:
    collection_interval: 30s
    username: oteluser
    password: YourStrong!Passw0rd
    server: sql-server-2
    port: 1433

service:
  pipelines:
    metrics/regular:
      receivers: [sqlserver/sql1, sqlserver/sql2]
      exporters: [prometheus]
```

#### 这对 SQL Server 监控实现了什么

Collector 定期抓取关键 SQL Server metrics（连接数、缓冲池、锁、批处理速率等），并将其暴露给可观测性后端。

![显示 SQL Server metrics 的 Prometheus 仪表盘](https://opentelemetry.io/blog/2026/demystifying-opentelemetry/prometheus-sqlserver.png)

### 用 Windows 性能计数器 receiver 观测 Windows 机器

经典 Windows 主机仍驱动着许多生产和控制环境。[Windows 性能计数器 receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/ab56dd45ea2240f7014470bcc31c1b3fafc1ef19/receiver/windowsperfcountersreceiver?from_branch=main)（OpenTelemetry Collector Contrib 发行版的一部分）允许你使用原生 PDH 接口直接从 Windows 注册表收集各种系统、应用或自定义 metrics。以下是在 Windows 机器上运行的轻量级 agent 的示例配置，将数据转发到中央 Collector：

```yaml
receivers:
  windowsperfcounters:
    collection_interval: 30s
    metrics:
      processor.time.total:
        description: Total CPU active and idle time
        unit: '%'
        gauge:
      memory.committed:
        description: Committed memory in bytes
        unit: By
        gauge:
    perfcounters:
      - object: 'Processor'
        instances: ['_Total']
        counters:
          - name: '% Processor Time'
            metric: processor.time.total
      - object: 'Memory'
        counters:
          - name: 'Committed Bytes'
            metric: memory.committed

exporters:
  otlp:
    endpoint: 'central-collector:4317'

service:
  pipelines:
    metrics:
      receivers: [windowsperfcounters]
      exporters: [otlp]
```

#### 这对 Windows 机器实现了什么

你可以采集 CPU、内存、磁盘和任何自定义 Windows 计数器，将即使是数十年历史的系统变为一等的可观测性公民。该 receiver 很健壮：如果某个计数器不存在，它会记录警告但继续抓取所有可用的 metrics。

![显示 Windows metrics 的 Prometheus 仪表盘](https://opentelemetry.io/blog/2026/demystifying-opentelemetry/prometheus-windows.png)

## 结论

OpenTelemetry Collector 统一了来自遗留日志、MQTT 流、SQL Server 数据库甚至经典 Windows 主机的数据，打破了可观测性只适用于全新或云原生系统的迷思。通过正确的配置，你的整个环境，无论多旧或多碎片化，都可以获得用于可靠性、故障排查和性能优化的可操作、实时洞察。

本文中的示例表明，将数十年历史的日志、工业遥测和经典微软基础设施引入现代可观测性技术栈不仅可能，而且实际可行。你不需要推倒重来；你可以在已有基础上构建，逐步插桩，从曾经不透明的系统中释放新价值。

通过打破这些迷思，我们看到每个环境，无论多么传统或复杂，都有成为可观测、有韧性、准备好数字化转型的潜力。OpenTelemetry 提供了一个灵活的、开放的标准，与你共同成长，让你按自己的节奏现代化。

所有迷思已破解。可见性已实现。你的传统环境已为未来做好准备。现在是将洞察转化为行动的时候了！
