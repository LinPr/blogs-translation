# OTLP 文件 Exporter 规范

> 原文: https://opentelemetry.io/docs/specs/otel/protocol/file-exporter/

**状态:** Development（开发中）

---

## 目录

1. [使用场景](#使用场景)
2. [Exporter 配置](#exporter-配置)
3. [JSON 文件序列化](#json-文件序列化)
   - [文件存储要求](#文件存储要求)
   - [遥测数据要求](#遥测数据要求)
4. [数据结构与示例](#数据结构与示例)
   - [Traces（追踪）](#tracestraces)
   - [Metrics（指标）](#metricsmetrics)
   - [Logs（日志）](#logslogs)
5. [Resource 结构](#resource-结构)

---

## 使用场景

文件 Exporter 解决了标准 OTLP 网络 Exporter 无法满足的场景：

- **FaaS（函数即服务）**：在无服务器（serverless）环境中，Collector 的网络访问可能不可用。
- **Kubernetes 日志抓取**：将数据写入 stdout 可与 Pod 日志抓取器兼容。现有的将 trace ID 追加到日志行的变通方案需要手动配置且容易出错。
- **可靠性**：部分运维人员更倾向于基于文件的写入方式，而非网络传输。

---

## Exporter 配置

- 指标 Exporter **MUST**（必须）支持 OTLP Exporter 规范中定义的环境变量。
- 当某语言通过 `OTEL_TRACES_EXPORTER` 支持自动处理器配对时，文件 Exporter **SHOULD**（应该）默认与批处理处理器（batching processor）配对使用。

### 程序化配置参数

| 要求级别 | 参数名称 | 描述 | 默认值 |
|---|---|---|---|
| MUST（必须） | `output stream`（或类似名称） | 配置输出流；**SHOULD**（应该）包含将输出流配置为文件的选项 | `stdout` |

---

## JSON 文件序列化

### 文件存储要求

文件格式采用 **JSON Lines 格式**（参见 [jsonlines.org](https://jsonlines.org)），具体要求如下：

- 编码：**UTF-8**
- 每行是一个有效的 JSON 值
- 行分隔符：`\n`
- 推荐文件扩展名：`.jsonl`

**流式写入与顺序：**
- 文件内容**不保证**任何排序
- 时间戳**不保证**单调递增

### 遥测数据要求

- 数据按照 OTLP JSON Protobuf 编码规范进行编码
- 只支持以下顶级对象：
  - `TracesData`
  - `MetricsData`
  - `LogsData`
- 文件 **MUST**（必须）只包含一种类型的数据：traces（追踪）、metrics（指标）或 logs（日志），不可混合存储

---

## 数据结构与示例

### Traces（追踪）

每行是一个 `resourceSpans` 对象，嵌套结构为 `resourceSpans` → `scopeSpans` → `spans`。

#### Span 字段

| 字段名 | 类型 | 描述 |
|---|---|---|
| `traceId` | string（hex） | Trace 唯一标识符 |
| `spanId` | string（hex） | Span 唯一标识符 |
| `parentSpanId` | string（hex） | 父 Span 标识符（根 Span 时为空） |
| `name` | string | Span 名称 |
| `startTimeUnixNano` | string | 开始时间（Unix 纳秒时间戳，字符串形式） |
| `endTimeUnixNano` | string | 结束时间（Unix 纳秒时间戳，字符串形式） |
| `droppedAttributesCount` | number | 被丢弃的属性数量 |
| `droppedEventsCount` | number | 被丢弃的事件数量 |
| `droppedLinksCount` | number | 被丢弃的链接数量 |

#### events[] 字段

| 字段名 | 类型 | 描述 |
|---|---|---|
| `timeUnixNano` | string | 事件时间（Unix 纳秒时间戳，字符串形式） |
| `name` | string | 事件名称 |
| `attributes[]` | array | 事件属性键值对 |
| `droppedAttributesCount` | number | 被丢弃的属性数量 |

#### links[] 字段

| 字段名 | 类型 | 描述 |
|---|---|---|
| `traceId` | string（hex） | 关联 Trace 的标识符 |
| `spanId` | string（hex） | 关联 Span 的标识符 |
| `attributes[]` | array | 链接属性键值对 |
| `droppedAttributesCount` | number | 被丢弃的属性数量 |

#### status 字段

| 字段名 | 类型 | 描述 |
|---|---|---|
| `message` | string | 状态描述信息 |
| `code` | number | 状态码（如 `2` = cancelled；空对象 `` 表示 OK） |

---

### Metrics（指标）

每行是一个 `resourceMetrics` 对象，嵌套结构为 `resourceMetrics` → `scopeMetrics` → `metrics`。

#### Metric 字段

| 字段名 | 类型 | 描述 |
|---|---|---|
| `name` | string | 指标名称 |
| `unit` | string | 指标单位 |

#### sum.dataPoints[] 字段

| 字段名 | 类型 | 描述 |
|---|---|---|
| `attributes[]` | array | 数据点属性键值对 |
| `startTimeUnixNano` | string | 开始时间（Unix 纳秒时间戳，字符串形式） |
| `timeUnixNano` | string | 数据点时间（Unix 纳秒时间戳，字符串形式） |
| `asInt` | string | 整数值（以字符串形式表示） |

#### sum 聚合字段

| 字段名 | 类型 | 描述 |
|---|---|---|
| `aggregationTemporality` | number | 聚合时间性（如 `2` = cumulative 累积型） |
| `isMonotonic` | boolean | 是否为单调递增 |

---

### Logs（日志）

每行是一个 `resourceLogs` 对象，嵌套结构为 `resourceLogs` → `scopeLogs` → `logRecords`。

#### LogRecord 字段

| 字段名 | 类型 | 描述 |
|---|---|---|
| `timeUnixNano` | string | 日志时间（Unix 纳秒时间戳，字符串形式） |
| `severityNumber` | number | 严重程度数字（如 `9` = Info） |
| `severityText` | string | 严重程度文本（如 `"Info"`） |
| `body` | object | 日志体，使用 `stringValue` 等类型包装 |
| `body.stringValue` | string | 字符串类型的日志体内容 |
| `attributes[]` | array | 日志属性键值对 |
| `droppedAttributesCount` | number | 被丢弃的属性数量 |
| `traceId` | string（hex） | 关联的 Trace 标识符（无关联时为空字符串 `""`） |
| `spanId` | string（hex） | 关联的 Span 标识符（无关联时为空字符串 `""`） |

---

## Resource 结构

所有信号类型（Traces、Metrics、Logs）的每个顶级对象都包含一个 `resource` 字段。

`resource.attributes[]` 是键值对数组，值使用类型包装器（typed wrappers），与 OTLP Protobuf 到 JSON 的映射规范一致：

| 类型包装器 | 对应类型 |
|---|---|
| `stringValue` | 字符串 |
| `intValue` | 整数 |
| `doubleValue` | 浮点数 |
| `boolValue` | 布尔值 |
| `arrayValue` | 数组 |
| `kvlistValue` | 键值列表 |
| `bytesValue` | 字节数组 |

### 示例结构

```json
{
  "resource": {
    "attributes": [
      {
        "key": "service.name",
        "value": {
          "stringValue": "my-service"
        }
      },
      {
        "key": "host.name",
        "value": {
          "stringValue": "my-host"
        }
      }
    ]
  }
}
```

---

## 合规性摘要

| 要求级别 | 条款 |
|---|---|
| **MUST** | 支持 OTLP Exporter 规范中定义的所有环境变量 |
| **MUST** | 提供 `output stream`（或类似名称）的程序化配置项 |
| **MUST** | 文件只包含单一类型的遥测数据（traces、metrics 或 logs 之一） |
| **SHOULD** | 输出流配置项应支持配置为文件输出 |
| **SHOULD** | 当语言支持 `OTEL_TRACES_EXPORTER` 自动配对时，默认与 batching processor 配对 |

---

## 参考规范

- [OTLP Exporter 规范](https://opentelemetry.io/docs/specs/otel/protocol/exporter/)
- [OTLP JSON Protobuf 编码规范](https://opentelemetry.io/docs/specs/otlp/#json-protobuf-encoding)
- [JSON Lines 格式](https://jsonlines.org)
