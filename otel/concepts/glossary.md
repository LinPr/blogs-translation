# 术语表（Glossary）

> 原文: https://opentelemetry.io/docs/concepts/glossary/

本术语表收录了 OpenTelemetry 项目中使用的术语及其定义。如需新增术语或修改现有定义，请通过 GitHub 提交贡献。

---

## A

### Aggregation（聚合）

将一个时间间隔内的多个测量值合并为精确或估算的统计数据的过程。由 Metric 数据源使用。

### API（应用程序编程接口）

Application Programming Interface 的缩写。在 OpenTelemetry 中，API 定义了每种数据源的遥测数据生成方式。

### Application（应用程序）

由一个或多个 Service 构成，面向终端用户或其他应用程序提供服务。

### APM（应用性能监控）

Application Performance Monitoring 的缩写。涵盖软件的速度、可靠性与可用性监控，以及告警和根因分析工具。

### Attribute（属性）

OpenTelemetry 对 Metadata 的称谓。以键值对的形式附加到产生遥测数据的实体上，在各 Signal 和 Resource 中通用。

### Automatic instrumentation（自动埋点）

无需修改源代码即可完成遥测数据采集的方式。具体实现技术因编程语言而异，例如 Java 的字节码注入（bytecode injection）、Python 的猴子补丁（monkey patching）等。

---

## B

### Baggage（行李/上下文传递载体）

一种用于传播 Metadata 的机制，用于帮助建立事件与服务之间的因果关系。

---

## C

### Cardinality（基数）

给定 Attribute 或属性集合的唯一值数量。高基数属性（如 `user_id`）会对后端存储和 SDK 内存造成较大压力；低基数属性（如 `status_code`）则不会。

### Cardinality limit（基数限制）

每个 Metric 数据流所跟踪的唯一属性组合数量的可配置上限。超出上限的属性组合将被合并为一个单一数据点，并标记 `otel.metric.overflow=true`。

### Client library（客户端库）

参见 Instrumented library。

### Client-side app（客户端应用）

运行在私有基础设施之外、直接由终端用户使用的应用组件，包括浏览器应用、移动应用和 IoT 设备等。

### Collector（采集器）

"一种与厂商无关的遥测数据接收、处理和导出实现方案。" 可作为 Agent 或 Gateway 部署。在指代 OpenTelemetry Collector 时，首字母始终大写。

### Contrib（贡献组件）

与核心 Instrumentation Library 和 Collector 并行维护的独立仓库，包含非核心能力，如厂商专属的 Exporter 等。

### Context propagation（上下文传播）

一种贯穿 Transaction 生命周期的底层共享机制，用于存储和访问状态，所有数据源均可使用。

---

## D

### DAG（有向无环图）

Directed Acyclic Graph 的缩写。

### Data source（数据源）

参见 Signal。

### Dimension（维度）

Metrics 专用术语。参见 Attribute。

### Distributed tracing（分布式追踪）

在一个 Request（即 Trace）跨越进程、网络和安全边界经过多个 Service 时对其进行追踪的能力。

### Distribution（发行版）

对上游 OpenTelemetry 仓库的封装，加入了额外的自定义内容。

---

## E

### Entity（实体）

用于标识某个物理或逻辑对象（如 CPU 实体或 Service 实体）的属性集合，通常与遥测数据相关联。

### Event（事件）

具有事件名称和明确结构的 Log Record（如浏览器事件遵循特定命名和数据规范）。

### Exporter（导出器）

将遥测数据发送给消费方，可以是推送（push）模式或拉取（pull）模式。

---

## F

### Field（字段）

Logs 专用术语。通过已定义的字段（包括 Attributes、Resource、严重级别和 Trace 信息）附加到 Log Record 的 Metadata。

---

## G

### gRPC

高性能、开源的通用 RPC 框架。

---

## H

### HTTP

Hypertext Transfer Protocol 的缩写，超文本传输协议。

---

## I

### Instrumented library（被埋点库）

其遥测信号（Traces、Metrics、Logs）正在被采集的目标库。

### Instrumentation library（埋点库）

为特定 Instrumented library 提供埋点能力的库。如果某个库内置了 OpenTelemetry 埋点，则该库同时充当 Instrumented library 和 Instrumentation library。

---

## J

### JSON

JavaScript Object Notation 的缩写，JavaScript 对象表示法。

---

## L

### Label（标签）

Metrics 专用术语。参见 Metadata。

### Language（语言）

编程语言。

### Library（库）

通过接口调用的、特定编程语言的行为集合。

### Log（日志）

有时指 Log Record 的集合，有时指单条记录。为避免歧义，建议使用 "Log record"。

### Log record（日志记录）

带时间戳和严重级别标注的数据记录。在与 Trace 关联时，可包含 Trace ID 和 Span ID。

---

## M

### Metadata（元数据）

附加到产生遥测数据的实体上的键值对（如 `foo="bar"`）。在 OpenTelemetry 中称为 Attributes；在 Metrics 中也称为 Dimensions 或 Labels；在 Logs 中也称为 Fields。

### Metric（指标）

以时序形式记录的、附带 Metadata 的数据点（原始值或预聚合值）。

---

## O

### OC

OpenCensus 的缩写。

### Observability backend（可观测性后端）

负责接收、处理、存储和查询遥测数据的平台组件。示例包括 Jaeger、Prometheus 等。OpenTelemetry 本身不是后端。

### Observability frontend（可观测性前端）

为可视化和分析遥测数据提供用户界面的平台组件，通常与商业后端捆绑提供。

### OpAMP

Open Agent Management Protocol 的缩写，开放代理管理协议。正确写法为 "OpAMP"，而非 "OPAMP" 或 "opamp"。

### OpenCensus

OpenTelemetry 的前身项目之一。

### OpenTelemetry

由 OpenTracing 与 OpenCensus 合并而成，是"一组用于对应用进行埋点、生成、采集和导出遥测数据（指标、日志、追踪）的 API、SDK 和工具集合"。始终写作一个不带连字符的单词，首字母大写。

### OpenTracing

OpenTelemetry 的前身项目之一。

### OT

OpenTracing 的缩写。

### OTel

OpenTelemetry 的缩写。正确写法为 "OTel"，而非 "OTEL"。

### OTelCol

OpenTelemetry Collector 的缩写。

### OTEP

OpenTelemetry Enhancement Proposal 的缩写，OpenTelemetry 增强提案。复数形式为 "OTEPs"。

### OTLP

OpenTelemetry Protocol 的缩写，OpenTelemetry 协议。

---

## P

### Propagators（传播器）

用于在 Span 内序列化和反序列化遥测数据部分内容（如 Span context、Baggage）的组件。

### Proto

在 `opentelemetry-proto` 仓库中定义的与语言无关的接口类型。

---

## R

### Receiver（接收器）

Collector 侧用于描述遥测数据摄入方式的术语，可以是推送（push）模式或拉取（pull）模式。

### Request（请求）

参见 Distributed Tracing。

### Resource（资源）

用于标识或描述产生遥测数据的对象的实体或属性集合。

### REST

Representational State Transfer 的缩写，表现层状态转移。

### RPC

Remote Procedure Call 的缩写，远程过程调用。

---

## S

### Sampling（采样）

用于控制遥测数据导出量的机制，最常应用于 Tracing。

### SDK（软件开发工具包）

Software Development Kit 的缩写。在 OpenTelemetry 中，SDK 是实现 OTel API 的库。

### Semantic conventions（语义约定）

为 Metadata 定义的标准名称和取值规范，使遥测数据能够以与厂商无关的方式被理解和处理。

### Service（服务）

Application 的组成部分，通常以多实例方式部署以保障可用性和可扩展性。

### Signal（信号）

OpenTelemetry 的三种核心遥测类型之一：Traces（追踪）、Metrics（指标）或 Logs（日志）。

### Span（跨度）

Trace 中的单个操作单元。

### Span link（Span 链接）

在具有因果关系但非严格父子关系的 Span 之间建立的关联。

### Specification（规范）

跨语言的需求与期望文档，适用于所有 OpenTelemetry 实现。

### Status（状态）

操作的结果，通常用于指示是否发生了错误。

---

## T

### Tag（标签）

参见 Metadata。

### Trace（追踪/链路）

由父子边连接的 Span 构成的有向无环图（DAG）。

### Tracer（追踪器）

负责创建 Span 的组件。

### Transaction（事务）

参见 Distributed Tracing。

---

## Z

### zPages

一种进程内替代外部 Exporter 的方案，在后台采集并聚合 Tracing 和 Metrics 数据，并通过网页按需提供查询服务，无需将数据导出到外部后端。

---

## 术语关系速查表

| 术语 | 所属 Signal | 说明 |
|------|------------|------|
| Span | Traces | Trace 中的单个操作 |
| Trace | Traces | 由 Span 构成的 DAG |
| Metric | Metrics | 时序数据点 |
| Log record | Logs | 带时间戳的数据记录 |
| Attribute | 全部 | 键值对形式的元数据 |
| Dimension | Metrics | 同 Attribute |
| Label | Metrics | 同 Attribute/Metadata |
| Field | Logs | 同 Metadata |
| Tag | 通用 | 同 Metadata |
| Resource | 全部 | 产生遥测数据的实体描述 |
| Baggage | 全部 | 跨服务传播的上下文数据 |

## 缩写速查表

| 缩写 | 全称 |
|------|------|
| OTel | OpenTelemetry |
| OTelCol | OpenTelemetry Collector |
| OTLP | OpenTelemetry Protocol |
| OTEP | OpenTelemetry Enhancement Proposal |
| OT | OpenTracing |
| OC | OpenCensus |
| OpAMP | Open Agent Management Protocol |
| APM | Application Performance Monitoring |
| API | Application Programming Interface |
| SDK | Software Development Kit |
| DAG | Directed Acyclic Graph |
| RPC | Remote Procedure Call |
| REST | Representational State Transfer |
| HTTP | Hypertext Transfer Protocol |
| JSON | JavaScript Object Notation |
