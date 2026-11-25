# Python SDK 快速入门

> 原文: https://opentelemetry.io/docs/languages/python/getting-started/

本指南将引导您对一个 Python Flask 应用程序进行插桩，使其能够发出追踪（Traces）、指标（Metrics）和日志（Logs）数据。

---

## 前提条件与环境准备

需要 Python 3 环境。按照以下步骤创建虚拟环境并安装 Flask：

```shell
mkdir otel-getting-started
cd otel-getting-started
python3 -m venv venv
source ./venv/bin/activate
pip install flask
```

---

## 示例应用程序

创建一个包含 `/rolldice` 端点的简单 Flask 应用，该端点返回 1 到 6 之间的随机数字，并支持可选的 `?player=` 查询参数（该参数会以警告级别写入日志）。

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

使用以下命令启动应用：

```shell
flask run -p 8080
```

---

## 零代码插桩（Zero-Code Instrumentation）

零代码插桩允许您在不修改应用代码的情况下添加遥测数据采集能力。

### 安装发行包

安装 `opentelemetry-distro` 包（该包捆绑了 API、SDK 及相关工具），然后使用 `opentelemetry-bootstrap` 自动检测并安装所需的插桩库（此处会自动安装 Flask 插桩）：

```shell
pip install opentelemetry-distro
opentelemetry-bootstrap -a install
```

### 运行已插桩的应用

使用 `opentelemetry-instrument` 命令启动应用，并将所有遥测数据（追踪、指标、日志）输出到控制台：

```shell
opentelemetry-instrument \
    --traces_exporter console \
    --metrics_exporter console \
    --logs_exporter console \
    --service_name dice-server \
    flask run -p 8080
```

### 控制台输出内容说明

启动后向应用发起请求，您将在控制台看到以下类型的输出：

| 输出类型 | 内容描述 |
|---------|---------|
| **Span JSON** | 包含 trace ID、span ID、HTTP 属性、时间信息等 |
| **日志记录** | 携带相同的 `otelTraceID` 和 `otelSpanID`，将日志与其父追踪关联 |
| **指标数据** | 请求后或服务关闭时出现，包括 `http.server.active_requests`、`http.server.duration` 等 |

日志记录中的 `otelTraceID` 和 `otelSpanID` 字段实现了日志与追踪之间的关联，这是可观测性的重要特性。

---

## 手动插桩（Manual Instrumentation）

手动插桩让您能够对应用代码进行更精细的控制，添加自定义的追踪和指标。

### 追踪（Traces）手动插桩

获取一个 `tracer` 对象，并在 `roll()` 函数内部创建子 Span：

```python
from opentelemetry import trace

tracer = trace.get_tracer("diceroller.tracer")

def roll():
    with tracer.start_as_current_span("roll") as rollspan:
        res = randint(1, 6)
        rollspan.set_attribute("roll.value", res)
        return res
```

**关键说明：**
- `trace.get_tracer("diceroller.tracer")` 获取一个命名追踪器
- `tracer.start_as_current_span("roll")` 创建一个名为 `roll` 的新 Span，并将其设为当前上下文中的活跃 Span
- `rollspan.set_attribute("roll.value", res)` 为 Span 添加自定义属性
- 生成的 `roll` Span 的 `parent_id` 会匹配 `/rolldice` 路由 Span 的 `span_id`，体现父子关系

### 指标（Metrics）手动插桩

添加一个计数器，跟踪每个骰子点数被掷出的次数：

```python
from opentelemetry import metrics

meter = metrics.get_meter("diceroller.meter")
roll_counter = meter.create_counter("dice.rolls", description="The number of rolls by roll value")
```

在路由处理函数中调用计数器：

```python
# 在路由处理函数内部，result 为骰子点数字符串
roll_counter.add(1, {"roll.value": result})
```

**输出示例：**  
输出中将包含 `dice.rolls` 计数器，并按骰子点数分别统计（例如：点数 `"5"` 被掷出 3 次，点数 `"6"` 被掷出 1 次等）。

---

## 将遥测数据发送至 OTel Collector

在生产环境中，推荐使用 OpenTelemetry Collector，它提供：
- 集中式数据接收端（centralized sink）
- 跨服务数据聚合
- 导出前的数据预处理能力

### Collector 配置文件

创建配置文件 `/tmp/otel-collector-config.yaml`：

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

**配置说明：**

| 配置项 | 说明 |
|-------|------|
| `receivers.otlp.protocols.grpc` | 监听 gRPC 协议，端口 4317 |
| `receivers.otlp.protocols.http` | 监听 HTTP 协议，端口 4318 |
| `exporters.debug.verbosity` | 调试导出器，详细输出模式 |
| `service.pipelines` | 分别为追踪、指标、日志配置独立的数据管道 |

### 通过 Docker 运行 Collector

```shell
docker run -p 4317:4317 \
    -v /tmp/otel-collector-config.yaml:/etc/otel-collector-config.yaml \
    otel/opentelemetry-collector:latest \
    --config=/etc/otel-collector-config.yaml
```

### 安装 OTLP 导出器并连接至 Collector

安装 OTLP 导出器包后，`opentelemetry-instrument` 代理会自动检测到它，并将导出目标切换为 OTLP/gRPC，默认连接到 `localhost:4317`：

```shell
pip install opentelemetry-exporter-otlp
opentelemetry-instrument --logs_exporter otlp flask run -p 8080
```

配置完成后，遥测数据将出现在 Collector 进程的输出中，而不再显示在 Flask 进程的控制台中。

---

## 下一步

完成本快速入门后，您可以继续探索以下主题：

| 主题 | 参考链接 |
|------|---------|
| 零代码插桩详细选项 | `/docs/zero-code/python/` |
| 完整手动插桩 API 文档 | `../instrumentation/` |
| 导出器配置详情 | `../exporters/` |
| 完整示例演示（含 Python 推荐服务和负载生成器） | `/docs/demo/` |
