# SDK 配置规范

> 原文: https://opentelemetry.io/docs/specs/otel/configuration/

## 目录

- [概述](#概述)
- [配置接口](#配置接口)
  - [编程式配置](#编程式配置)
  - [环境变量配置](#环境变量配置)
  - [声明式配置](#声明式配置)
  - [其他机制](#其他机制)
- [配置数据模型](#配置数据模型)
  - [文件格式](#文件格式)
  - [环境变量替换](#环境变量替换)
- [环境变量规范](#环境变量规范)
  - [通用 SDK 配置](#通用-sdk-配置)
  - [批处理器配置](#批处理器配置)
  - [属性与限制](#属性与限制)
  - [导出器选择](#导出器选择)
  - [指标配置](#指标配置)
  - [声明式配置文件](#声明式配置文件)
  - [类型规则](#类型规则)
- [OTLP 导出器配置](#otlp-导出器配置)
  - [端点配置](#端点配置)
  - [安全与认证](#安全与认证)
  - [传输设置](#传输设置)
  - [HTTP 端点 URL 构建规则](#http-端点-url-构建规则)
  - [协议选择](#协议选择)
  - [重试行为](#重试行为)
  - [User-Agent 头](#user-agent-头)
- [配置 SDK](#配置-sdk)
  - [内存中配置模型](#内存中配置模型)
  - [SDK 操作](#sdk-操作)
  - [插件组件提供者](#插件组件提供者)
- [Instrumentation 配置 API](#instrumentation-配置-api)
  - [ConfigProvider](#configprovider)
  - [ConfigProperties](#configproperties)
- [补充指南](#补充指南)
  - [配置接口优先级](#配置接口优先级)
  - [编程式自定义](#编程式自定义)
  - [严格 YAML 解析](#严格-yaml-解析)

---

## 概述

OpenTelemetry SDK 配置规范定义了 SDK 组件的标准配置方式，旨在提供跨语言一致的配置体验。本规范并不规定每个可配置项的细节，而是定义配置机制本身的规范。

配置接口被分为三类主要机制，并允许各语言 SDK 在此基础上提供额外的惯用配置方式。

---

## 配置接口

### 编程式配置

SDK **必须（MUST）** 为所有配置项提供编程式接口，且该接口使用 SDK 所在语言编写。编程式配置是所有其他配置机制的基础——其他机制（如环境变量、配置文件）最终都会通过调用编程式接口来生效。

典型示例：CLI 工具读取 YAML/JSON/TOML 格式的配置文件，将其转换为结构体，再传递给编程式接口（如 Builder 类）。

### 环境变量配置

环境变量配置是一种**语言无关**的配置方式，适用于常见的配置目标。详细的变量列表和语义由 [SDK 环境变量规范](#环境变量规范) 单独定义。

### 声明式配置

声明式配置比环境变量方案更具**表达力**，比编程式配置更具**语言无关性**。它由以下三个组件构成：

| 组件 | 描述 |
|------|------|
| **数据模型** | 定义用于描述 SDK 与 instrumentation 预期配置的数据结构，包含基于文件的表示形式 |
| **Instrumentation 配置 API** | 供 instrumentation 库在初始化时读取配置选项 |
| **配置 SDK** | 涵盖配置文件解析、内存模型管理、自定义插件支持等能力 |

### 其他机制

SDK **应当（SHOULD）** 以各语言惯用的格式/风格提供额外的配置机制。例如 Java 可以支持系统属性，Go 可以支持结构体标签等。

---

## 配置数据模型

数据模型通过 JSON Schema 在 `opentelemetry-configuration` 仓库中定义，提供了一种结构化、可验证的方式来描述 SDK 配置。

### 文件格式

配置文件使用 **YAML**（规范版本 >= 1.2），文件扩展名应为 `.yaml` 或 `.yml`，使用 YAML v1.2 核心 schema 进行解析。

示例配置文件结构：

```yaml
# OpenTelemetry SDK 配置示例
file_format: "0.3"
sdk:
  traces:
    sampler:
      name: parentbased_traceidratio
      args:
        ratio: 0.1
  metrics:
    readers:
      - pull:
          exporter:
            prometheus:
              host: 0.0.0.0
              port: 9464
  logs:
    processors:
      - batch:
          exporter:
            otlp:
              protocol: http/protobuf
              endpoint: http://localhost:4318
```

### 环境变量替换

配置文件中支持引用环境变量，语法如下：

| 语法 | 说明 |
|------|------|
| `${ENV_NAME}` | 引用环境变量 `ENV_NAME` 的值 |
| `${env:ENV_NAME}` | 带 `env:` 前缀的引用（通用前缀） |
| `${ENV_NAME:-fallback}` | 若变量未定义，使用默认值 `fallback` |
| `$$` | 转义序列，输出字面量 `$` |

**替换规则：**

- 替换仅适用于**标量值**（scalar），不适用于映射键（mapping key）
- 未定义且无默认值的变量解析为空字符串（YAML 将其解释为 `null`）
- 替换**不递归**——变量值中包含 `${...}` 不会被二次展开
- 无法通过环境变量注入 YAML 结构（仅支持标量注入）
- 节点类型（bool、int、float）在替换**完成后**再进行解析

**转义行为示例：**

| 表达式 | 结果 |
|--------|------|
| `$${FOO}` | 字面量字符串 `${FOO}` |
| `$$${FOO}` | `$` 加上 `FOO` 变量的值 |

**语言特定前缀：** 各语言实现可添加额外前缀，例如 Java 使用 `sys:` 引用系统属性（`${sys:property.name}`）。

**无效引用处理：** 当替换引用格式非法时（如 `${STRING_VALUE:?error}`），解析器必须返回空结果和错误，不允许返回部分结果。

---

## 环境变量规范

### 通用 SDK 配置

以下环境变量适用于所有 OpenTelemetry SDK：

| 环境变量 | 描述 | 默认值 |
|---------|------|--------|
| `OTEL_SDK_DISABLED` | 禁用 SDK（值为 `true` 时） | - |
| `OTEL_SERVICE_NAME` | 服务名称（设置 `service.name` 资源属性） | - |
| `OTEL_LOG_LEVEL` | SDK 日志级别（`none`, `error`, `warn`, `info`, `debug`） | `info` |
| `OTEL_PROPAGATORS` | 传播器列表，逗号分隔 | `tracecontext,baggage` |
| `OTEL_TRACES_SAMPLER` | 采样器类型 | `parentbased_always_on` |
| `OTEL_TRACES_SAMPLER_ARG` | 采样器参数（如 TraceIdRatioBased 的比率） | - |

**OTEL_TRACES_SAMPLER 支持的值：**

- `always_on` - 始终采样
- `always_off` - 永不采样
- `traceidratio` - 基于 Trace ID 的比率采样
- `parentbased_always_on` - 父级采样时跟随，否则始终采样
- `parentbased_always_off` - 父级采样时跟随，否则不采样
- `parentbased_traceidratio` - 父级采样时跟随，否则基于比率

### 批处理器配置

#### Span 批处理器 (BSP)

| 环境变量 | 描述 | 默认值 |
|---------|------|--------|
| `OTEL_BSP_SCHEDULE_DELAY` | 导出间隔（毫秒） | `5000` |
| `OTEL_BSP_EXPORT_TIMEOUT` | 导出超时（毫秒） | `30000` |
| `OTEL_BSP_MAX_QUEUE_SIZE` | 队列最大大小 | `2048` |
| `OTEL_BSP_MAX_EXPORT_BATCH_SIZE` | 单次导出最大批量 | `512` |

#### 日志记录批处理器 (BLRP)

| 环境变量 | 描述 | 默认值 |
|---------|------|--------|
| `OTEL_BLRP_SCHEDULE_DELAY` | 导出间隔（毫秒） | `1000` |
| `OTEL_BLRP_EXPORT_TIMEOUT` | 导出超时（毫秒） | `30000` |
| `OTEL_BLRP_MAX_QUEUE_SIZE` | 队列最大大小 | `2048` |
| `OTEL_BLRP_MAX_EXPORT_BATCH_SIZE` | 单次导出最大批量 | `512` |

### 属性与限制

#### 通用属性限制

| 环境变量 | 描述 | 默认值 |
|---------|------|--------|
| `OTEL_ATTRIBUTE_VALUE_LENGTH_LIMIT` | 属性值最大长度 | 无限制 |
| `OTEL_ATTRIBUTE_COUNT_LIMIT` | 属性最大数量 | `128` |

#### Span 限制

| 环境变量 | 描述 | 默认值 |
|---------|------|--------|
| `OTEL_SPAN_ATTRIBUTE_VALUE_LENGTH_LIMIT` | Span 属性值最大长度 | 无限制 |
| `OTEL_SPAN_ATTRIBUTE_COUNT_LIMIT` | Span 属性最大数量 | `128` |
| `OTEL_SPAN_EVENT_COUNT_LIMIT` | Span 事件最大数量 | `128` |
| `OTEL_SPAN_LINK_COUNT_LIMIT` | Span 链接最大数量 | `128` |
| `OTEL_EVENT_ATTRIBUTE_COUNT_LIMIT` | 事件属性最大数量 | `128` |
| `OTEL_LINK_ATTRIBUTE_COUNT_LIMIT` | 链接属性最大数量 | `128` |

#### 日志记录限制

| 环境变量 | 描述 | 默认值 |
|---------|------|--------|
| `OTEL_LOGRECORD_ATTRIBUTE_VALUE_LENGTH_LIMIT` | 日志记录属性值最大长度 | 无限制 |
| `OTEL_LOGRECORD_ATTRIBUTE_COUNT_LIMIT` | 日志记录属性最大数量 | `128` |

### 导出器选择

| 环境变量 | 描述 | 默认值 | 支持的值 |
|---------|------|--------|---------|
| `OTEL_TRACES_EXPORTER` | Trace 导出器 | `otlp` | `otlp`, `console`, `zipkin`, `none` |
| `OTEL_METRICS_EXPORTER` | Metric 导出器 | `otlp` | `otlp`, `console`, `prometheus`, `none` |
| `OTEL_LOGS_EXPORTER` | Log 导出器 | `otlp` | `otlp`, `console`, `none` |

**多导出器：** 可用逗号分隔多个导出器，如 `OTEL_TRACES_EXPORTER=otlp,console`。

### 指标配置

| 环境变量 | 描述 | 默认值 |
|---------|------|--------|
| `OTEL_METRICS_EXEMPLAR_FILTER` | Exemplar 过滤器 | `trace_based` |
| `OTEL_METRIC_EXPORT_INTERVAL` | 指标导出间隔（毫秒） | `60000` |
| `OTEL_METRIC_EXPORT_TIMEOUT` | 指标导出超时（毫秒） | `30000` |

**OTEL_METRICS_EXEMPLAR_FILTER 支持的值：**

- `trace_based` - 仅在有活动 Trace 上下文时记录 Exemplar
- `always_on` - 始终记录 Exemplar
- `always_off` - 不记录 Exemplar

### 声明式配置文件

| 环境变量 | 描述 |
|---------|------|
| `OTEL_CONFIG_FILE` | 指向配置文件的路径 |

当设置 `OTEL_CONFIG_FILE` 时，它会**覆盖所有其他 SDK 配置环境变量**。支持自动配置的 SDK 会自动检测此变量并进行初始化，无需额外的语言特定配置代码。

### 类型规则

环境变量的类型解析规则：

| 类型 | 规则 |
|------|------|
| **布尔型** | 仅 `true`（不区分大小写）为真，其他所有值为假 |
| **枚举型** | 不区分大小写 |
| **数值型** | 无法解析时应发出警告并忽略该变量 |
| **空值** | 空字符串视为未设置 |

---

## OTLP 导出器配置

OTLP 导出器支持 gRPC 和 HTTP 两种协议，用于发送 Trace、Metric 和 Log 数据。

### 端点配置

| 环境变量 | 协议 | 默认值 | 说明 |
|---------|------|--------|------|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | gRPC/HTTP | gRPC: `http://localhost:4317`<br>HTTP: `http://localhost:4318` | 通用端点，适用于所有信号 |
| `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` | gRPC/HTTP | - | Trace 专用端点 |
| `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT` | gRPC/HTTP | - | Metric 专用端点 |
| `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT` | gRPC/HTTP | - | Log 专用端点 |

**优先级：** 信号专用端点变量优先于通用端点变量。

### 安全与认证

| 环境变量 | 描述 |
|---------|------|
| `OTEL_EXPORTER_OTLP_INSECURE` | 是否禁用 TLS（仅 gRPC，默认 `false`） |
| `OTEL_EXPORTER_OTLP_CERTIFICATE` | TLS 验证所用的受信任证书文件路径 |
| `OTEL_EXPORTER_OTLP_CLIENT_KEY` | mTLS 所用私钥文件路径（PEM 格式） |
| `OTEL_EXPORTER_OTLP_CLIENT_CERTIFICATE` | mTLS 所用客户端证书/证书链文件路径（PEM 格式） |

以上每个变量均有信号专用变体，将 `OTLP` 替换为 `OTLP_TRACES`、`OTLP_METRICS` 或 `OTLP_LOGS`。

### 传输设置

| 环境变量 | 描述 | 默认值 |
|---------|------|--------|
| `OTEL_EXPORTER_OTLP_HEADERS` | 请求头，W3C Baggage 格式（`key1=value1,key2=value2`） | - |
| `OTEL_EXPORTER_OTLP_COMPRESSION` | 压缩方式：`none` 或 `gzip` | - |
| `OTEL_EXPORTER_OTLP_TIMEOUT` | 导出等待超时时间 | `10000`（毫秒） |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | 传输协议：`grpc`、`http/protobuf`、`http/json` | `http/protobuf` |

同样，以上每个变量均有信号专用变体。

**请求头格式：** 遵循 W3C Baggage 格式，使用逗号分隔键值对：
```
OTEL_EXPORTER_OTLP_HEADERS="Authorization=Bearer token123,x-custom-header=value"
```
不支持分号分隔的元数据，所有值均为字符串类型。

### HTTP 端点 URL 构建规则

**使用信号专用变量时：** 直接使用变量值，仅当路径为根路径 `/` 时不追加信号路径。

**使用通用端点变量时：** 以通用端点为基础 URL，自动追加信号路径：

| 信号 | 追加路径 |
|------|---------|
| Trace | `/v1/traces` |
| Metric | `/v1/metrics` |
| Log | `/v1/logs` |

**示例：**

```bash
# 设置通用端点
OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318

# 实际发送地址：
# Trace: http://collector:4318/v1/traces
# Metric: http://collector:4318/v1/metrics
# Log:    http://collector:4318/v1/logs
```

### 协议选择

- SDK **应当** 同时支持 `grpc` 和 `http/protobuf`
- SDK **必须** 至少支持其中一种（优先推荐 `http/protobuf`）
- `http/json` 为可选支持

### 重试行为

导出器必须对瞬时错误实现带抖动的指数退避重试：

- **gRPC：** 针对规范中定义的可重试状态码进行重试
- **HTTP：** 针对以下状态码重试：`408`（请求超时）、`429`（请求过多）、`502`（网关错误）、`503`（服务不可用）、`504`（网关超时），以及连接失败

### User-Agent 头

导出器发送请求时应包含以下格式的 User-Agent 头：

```
OTel-OTLP-Exporter-{Language}/{Version}
```

示例：`OTel-OTLP-Exporter-Python/1.2.3`

若使用发行版，可在前面追加发行版标识：

```
MyDistribution/x.y.z OTel-OTLP-Exporter-Python/1.2.3
```

---

## 配置 SDK

配置 SDK 实现了 Instrumentation Config API，并提供了一套完整的配置管理能力。

### 内存中配置模型

SDK **应当** 提供类型化的、遵循 schema 的内存配置表示。推荐的类/接口名称为 `Configuration`。

与 `ConfigProperties`（无 schema 约束）不同，此模型反映完整的 schema 结构，提供编译时类型安全和 IDE 自动补全支持。

### SDK 操作

#### Parse（解析）

将配置文件解析为内存中的配置模型。

**输入：**
- 文件路径或流
- 可选的格式类型（如 `yaml`）

**输出：**
- 内存中的配置模型（`Configuration` 对象）

**行为：**
- **必须** 执行环境变量替换
- **必须** 区分属性缺失与显式设置为 `null`
- **应当** 在遇到无效文件或 schema 违规时返回错误

**使用示例：**

```python
# Python 示例
config = parse_config_file("/path/to/config.yaml")
```

#### Create（创建）

根据内存配置模型创建 SDK 组件。

**输入：**
- 内存中的配置模型（`Configuration` 对象）

**输出：**
- `TracerProvider` - Trace 提供者
- `MeterProvider` - Metric 提供者
- `LoggerProvider` - Log 提供者
- `Propagators` - 传播器集合
- 可选：解析后的 `Resource` 和 `ConfigProvider`

**Null 属性处理：**
- 使用 `nullBehavior` 指定的行为
- 回退到 `defaultBehavior`

**插件组件处理：**
- 对于无法识别的插件组件，**必须** 委托给已注册的 `PluginComponentProvider`
- 如果没有注册对应的 Provider，**应当** 返回错误

**错误处理：**
- **应当** 在遇到配置错误时返回错误（快速失败原则）

**使用示例：**

```python
# Python 示例
providers = create_sdk_components(config)
tracer_provider = providers.tracer_provider
meter_provider = providers.meter_provider
logger_provider = providers.logger_provider
```

#### RegisterPluginComponentProvider（注册插件组件提供者）

注册自定义插件组件的实现。

**参数：**
- `plugin_component_provider` - 插件组件提供者实例
- `type` - 组件类型（如 `span_exporter`、`sampler`）
- `name` - 组件名称（如 `jaeger`、`custom_sampler`）

**行为：**
- `type` + `name` 的组合作为唯一键
- 注册重复的键**必须**返回错误
- 注册方式可能是自动的（如 Java SPI）或手动的，具体取决于语言生态

**使用示例：**

```python
# Python 示例
register_plugin_component_provider(
    plugin_component_provider=MyCustomExporter(),
    type="span_exporter",
    name="custom"
)
```

### 插件组件提供者

`PluginComponentProvider` 允许注册和调用自定义插件实现（导出器、处理器、采样器等）。

#### 支持的插件类型

- `SpanExporter` - Span 导出器
- `SpanProcessor` - Span 处理器
- `Sampler` - 采样器
- `IdGenerator` - ID 生成器
- `TextMapPropagator` - 文本映射传播器
- `PullMetricExporter` - 拉取式 Metric 导出器
- `PushMetricExporter` - 推送式 Metric 导出器
- `MetricProducer` - Metric 生产者
- `LogRecordExporter` - Log 记录导出器
- `LogRecordProcessor` - Log 记录处理器
- `ResourceDetector` - 资源检测器

#### Create Component 操作

`PluginComponentProvider` 必须实现以下操作：

**输入：**
- `properties: ConfigProperties` - 配置属性

**输出：**
- 已配置的插件实例

**行为：**
- 若缺少必需属性或类型不匹配，**应当**返回错误

**示例实现：**

```python
class CustomSpanExporterProvider(PluginComponentProvider):
    def create_component(self, properties: ConfigProperties):
        endpoint = properties.get_string("endpoint")
        timeout = properties.get_int("timeout", default=30)
        
        if not endpoint:
            raise ValueError("endpoint is required")
        
        return CustomSpanExporter(endpoint=endpoint, timeout=timeout)
```

### 使用模式

#### 基于配置 API

```python
# 1. 解析配置文件
config = parse("/path/to/config.yaml")

# 2. 可选：合并多个配置文件
config2 = parse("/path/to/override.yaml")
merged_config = merge_configs(config, config2)

# 3. 创建 SDK 组件
providers = create(merged_config)

# 4. 使用创建的 Provider
tracer = providers.tracer_provider.get_tracer("my-service")
```

#### 基于 OTEL_CONFIG_FILE 环境变量

```bash
# 设置环境变量
export OTEL_CONFIG_FILE=/path/to/config.yaml

# 运行应用
python app.py  # SDK 自动检测并初始化
```

支持自动配置的 SDK 会检测 `OTEL_CONFIG_FILE` 环境变量，无需编写任何语言特定的初始化代码。

---

## Instrumentation 配置 API

Instrumentation 配置 API 是声明式配置接口的组成部分，允许 instrumentation 库在初始化时读取相关配置选项。

### ConfigProvider

**状态：** 开发中（Development）

`ConfigProvider` 是 Instrumentation 配置 API 的入口点，供 instrumentation 库在初始化时访问。

**访问方式：**
- 作为参数传入 instrumentation 库
- 或通过全局默认 ConfigProvider 访问

**规范要求：**
- API **应当（SHOULD）** 提供访问全局默认 `ConfigProvider` 的方式
- API **应当** 提供设置/注册全局默认 `ConfigProvider` 的方式

**主要操作：Get instrumentation config**

返回表示配置模型中 `.instrumentation` 映射节点的 `ConfigProperties` 对象。

- 若 `.instrumentation` 节点未设置，返回空的 `ConfigProperties`

**使用示例：**

```python
# instrumentation 库初始化时读取配置
class HttpClientInstrumentation:
    def initialize(self, config_provider: ConfigProvider):
        props = config_provider.get_instrumentation_config()
        
        # 读取要捕获的请求头列表
        capture_headers = props.get_string_list(
            "http.client.capture_request_headers"
        )
        self.capture_headers = capture_headers or []
```

**用例说明：** HTTP 客户端 instrumentation 库可以通过配置读取需要捕获哪些请求/响应头，而不是将此行为硬编码到库中。

### ConfigProperties

**状态：** 稳定（Stable）

`ConfigProperties` 是 YAML 映射节点的编程式表示，提供类型安全的属性访问接口。

**必须提供的访问器：**

| 访问器类型 | 描述 |
|-----------|------|
| 字符串（string） | 读取字符串标量值 |
| 布尔型（boolean） | 读取布尔标量值 |
| 双精度浮点数（double） | 读取浮点数标量值 |
| 64 位整数（int64） | 读取整数标量值 |
| 映射（mapping） | 返回嵌套的 `ConfigProperties` |
| 标量序列（sequence of scalars） | 返回标量列表 |
| 映射序列（sequence of mappings） | 返回 `ConfigProperties` 列表 |
| 属性键集合（property keys） | 返回所有存在的属性名列表 |

**规范要求：**
- **应当** 以类型安全、语言惯用的方式暴露属性
- **应当** 让调用方区分属性**缺失**与属性**显式设置为 null** 这两种情况

**ConfigProperties 示例：**

假设以下配置文件片段：

```yaml
instrumentation:
  http:
    capture_request_headers:
      - content-type
      - authorization
    timeout: 30
    enabled: true
    nested:
      key: value
```

对应的 ConfigProperties 访问方式（伪代码）：

```python
http_props = config_provider.get_instrumentation_config()
              .get_mapping("http")

headers = http_props.get_string_list("capture_request_headers")
# => ["content-type", "authorization"]

timeout = http_props.get_int("timeout")
# => 30

enabled = http_props.get_bool("enabled")
# => True

nested = http_props.get_mapping("nested")
nested_value = nested.get_string("key")
# => "value"

keys = http_props.get_keys()
# => ["capture_request_headers", "timeout", "enabled", "nested"]
```

---

## 补充指南

本节为补充性文档，不增加新的规范要求，仅对配置 API 和 SDK 规范进行说明和补充。

### 配置接口优先级

声明式配置通过将职责分离来消除优先级歧义：

| 操作 | 职责 |
|------|------|
| `parse` | 配置文件解析 + 环境变量替换 |
| `create` | 解读内存数据模型，构建 SDK 组件 |

这种分离消除了早期基于环境变量配置方案中的优先级混乱问题。

**优先级规则：**

1. 当设置 `OTEL_EXPERIMENTAL_CONFIG_FILE`（或正式版的 `OTEL_CONFIG_FILE`）时，**完全忽略**基于环境变量的配置方案
2. 在 `create` 之后通过编程式方式进行的更新**优先于**声明式配置

**注意：** 编程式更新如何与现有组件合并的语义不在声明式配置的范围内。

### 编程式自定义

在 `create` 操作中使用可选的编程式自定义钩子**应当被视为代码坏味道（code smell）**。

**推荐做法：** 优先改进声明式配置数据模型本身。例如，通过添加身份验证插件组件，而不是依赖编程式变通方案。

**背景：** 声明式配置的目标是成为充分表达性的配置方式，当需要编程式自定义时，应当考虑是否可以扩展数据模型来满足需求。

### 严格 YAML 解析

配置文件作者应坚持使用 YAML 1.2 Core Schema 的最小类型集合（字符串、整数、浮点数、布尔值、null），以避免以下问题：

#### 类型强制转换陷阱

YAML 1.1（旧版本）中的某些值会被意外地解析为布尔类型：

```yaml
# YAML 1.1 陷阱：以下值被解析为布尔 false
country_code: NO   # 原意是挪威的国家代码，被解析为 false！
answer: off        # 被解析为 false
status: n          # 被解析为 false
```

使用 YAML 1.2 可避免此类问题。

#### 安全风险

避免使用语言特定的反序列化标签：

```yaml
# 危险！允许任意代码执行（Python）
data: !!python/object/apply:os.system ["rm -rf /"]

# 危险！Java 对象实例化
data: !!java.net.URL ["http://attacker.com"]
```

#### 锚点/别名的风险

在处理不受信任的输入时，YAML 锚点和别名可能导致意外行为（如"十亿笑"攻击）：

```yaml
# 危险的 YAML bomb
a: &a ["lol","lol","lol","lol","lol"]
b: &b [*a,*a,*a,*a,*a]
c: &c [*b,*b,*b,*b,*b]
```

#### 推荐实践

在可用的情况下，使用"安全"或"严格"解析模式：

```python
# Python - 使用安全加载
import yaml
config = yaml.safe_load(config_file)  # 推荐

# 而不是
config = yaml.load(config_file)  # 危险！
```

```java
// Java - 使用安全构造器
Yaml yaml = new Yaml(new SafeConstructor());
```

---

## 相关规范

| 规范 | 路径 |
|------|------|
| Instrumentation 配置 API | `/docs/specs/otel/configuration/api/` |
| 配置数据模型 | `/docs/specs/otel/configuration/data-model/` |
| 配置 SDK | `/docs/specs/otel/configuration/sdk/` |
| 配置类型参考 | `/docs/specs/otel/configuration/types/` |
| 通用配置规范 | `/docs/specs/otel/configuration/common/` |
| 环境变量规范 | `/docs/specs/otel/configuration/sdk-environment-variables/` |
| 补充指南 | `/docs/specs/otel/configuration/supplementary-guidelines/` |
| OTLP 导出器规范 | `/docs/specs/otel/protocol/exporter/` |

---

*本文档基于 OpenTelemetry 配置规范整理，翻译自 https://opentelemetry.io/docs/specs/otel/configuration/*
