# Logs 数据模型附录

> 原文: https://opentelemetry.io/docs/specs/otel/logs/data-model-appendix/

**注意：** 本文档不是规范（NOT a spec），仅用于支持 Logs [数据模型](./data-model.md) 规范说明。此处提供的示例纯粹用于演示目的，并非详尽无遗或权威规范；如需确切细节，请参阅相应的导出器文档。

---

## 目录

- [附录 A. 示例映射](#附录-a-示例映射)
  - [RFC5424 Syslog](#rfc5424-syslog)
  - [Windows Event Log](#windows-event-log)
  - [SignalFx Events](#signalfx-events)
  - [Splunk HEC](#splunk-hec)
  - [Log4j](#log4j)
  - [Zap](#zap)
  - [Apache HTTP Server access log](#apache-http-server-access-log)
  - [CloudTrail Log Event](#cloudtrail-log-event)
  - [Google Cloud Logging](#google-cloud-logging)
  - [Elastic Common Schema](#elastic-common-schema)
  - [ETW (Event Tracing for Windows)](#etw-event-tracing-for-windows)
- [附录 B: `SeverityNumber` 示例映射](#附录-b-severitynumber-示例映射)
- [参考资料](#参考资料)

---

## 附录 A. 示例映射

本节包含将其他事件和日志格式映射到统一数据模型的示例。

### RFC5424 Syslog

| Property | Type | 描述 | 映射到统一模型字段 |
|----------|------|------|------------------|
| TIMESTAMP | Timestamp | 事件发生时由原始时钟测量的时间 | Timestamp |
| SEVERITY | enum | 定义事件的重要程度。示例：`Debug` | Severity |
| FACILITY | enum | 描述事件的来源。UNIX 进程的预定义列表，是事件源标识的一部分。示例：`mail system` | `Attributes["syslog.facility"]` |
| VERSION | number | 元数据：协议版本，与事件本身正交 | `Attributes["syslog.version"]` |
| HOSTNAME | string | 描述事件发生的位置，可能的值包括 FQDN、IP 地址等 | `Resource["host.name"]` |
| APP-NAME | string | 用户定义的应用名称，是事件源标识的一部分 | `Resource["service.name"]` |
| PROCID | string | 定义不明确。可用作协议操作的元字段，也可作为事件源标识的一部分 | `Attributes["syslog.procid"]` |
| MSGID | string | 定义事件类型，是事件源标识的一部分。示例：`"TCPIN"` | `Attributes["syslog.msgid"]` |
| STRUCTURED-DATA | array of maps of string to string | 依据 SD-ID 有多种用途：可描述事件源标识；可包含描述特定事件发生情况的数据；可作为元信息，如时间戳值的质量等 | SD-ID `origin.swVersion` 映射到 `Resource["service.version"]`；SD-ID `origin.ip` 映射到 `Attributes["client.address"]`；其余 SD-ID 映射到 `Attributes["syslog.*"]` |
| MSG | string | 关于事件的自由格式文本消息，通常为人类可读格式 | Body |

### Windows Event Log

| Property | Type | 描述 | 映射到统一模型字段 |
|----------|------|------|------------------|
| TimeCreated | Timestamp | 标识事件被记录时间的时间戳 | Timestamp |
| Level | enum | 包含事件的严重性级别 | Severity |
| Computer | string | 事件发生的计算机名称 | `Resource["host.name"]` |
| EventID | uint | 提供者用于标识事件的标识符 | `Attributes["winlog.event_id"]` |
| Message | string | 消息字符串 | Body |
| Rest of the fields | any | 事件中的所有其他字段 | `Attributes["winlog.*"]` |

### SignalFx Events

| Field | Type | 描述 | 映射到统一模型字段 |
|-------|------|------|------------------|
| Timestamp | Timestamp | 由原始时钟测量的事件发生时间 | Timestamp |
| EventType | string | 描述事件类型的简短机器可读字符串。SignalFx 特有概念，无命名空间。示例：k8s Event Reason 字段 | `Attributes["com.splunk.signalfx.event_type"]` |
| Category | enum | 描述事件来源及原因。SignalFx 特有概念。示例：AGENT | `Attributes["com.splunk.signalfx.event_category"]` |
| Dimensions | map\<string, string\> | 与 EventType 和 Category 一起帮助定义事件源的标识。来自同一事件源的多次事件可在不同时间发生，它们的 Dimensions 值相同 | Resource |
| Properties | map\<string, any\> | 关于特定事件发生的附加信息。与用于固定特定事件源的 Dimensions 不同，Properties 对于来自同一事件源的每次事件可以有不同的值 | Attributes |

### Splunk HEC

将 HEC 映射到统一模型时，使用以下映射：

| Field | Type | 描述 | 映射到统一模型字段 |
|-------|------|------|------------------|
| time | numeric, string | 以 epoch 时间格式表示的事件时间，单位为秒 | Timestamp |
| host | string | 分配给事件数据的 host 值，通常是发送数据的客户端主机名 | `Resource["host.name"]` |
| source | string | 分配给事件数据的 source 值。例如，若从正在开发的应用发送数据，可将此键设置为应用名称 | `Resource["com.splunk.source"]` |
| sourcetype | string | 分配给事件数据的 sourcetype 值 | `Resource["com.splunk.sourcetype"]` |
| event | any | 事件原始消息体的 JSON 表示。可以是字符串、数字、字符串数组、数字数组、JSON 对象或 JSON 数组 | Body |
| fields | map\<string, any\> | 包含显式自定义字段的 JSON 对象 | Attributes |
| index | string | 事件数据要被索引的索引名称。若令牌设置了 indexes 参数，此处指定的索引必须在允许的索引列表中 | `Attributes["com.splunk.index"]` |

从统一模型映射到 HEC 时，使用以下附加映射：

| 统一模型元素 | Type | 描述 | 映射到 HEC |
|------------|------|------|-----------|
| SeverityText | string | 以人类可读字符串表示的事件严重性 | `Fields["otel.log.severity.text"]` |
| SeverityNumber | string | 以数字表示的事件严重性 | `Fields["otel.log.severity.number"]` |
| Name | string | 不包含可变部分的简短事件标识符 | `Fields["otel.log.name"]` |
| TraceId | string | 请求追踪 ID | `Fields["trace_id"]` |
| SpanId | string | 请求 span ID | `Fields["span_id"]` |
| TraceFlags | string | W3C trace flags | `Fields["trace_flags"]` |

### Log4j

| Field | Type | 描述 | 映射到统一模型字段 |
|-------|------|------|------------------|
| Instant | Timestamp | 由原始时钟测量的事件发生时间 | Timestamp |
| Level | enum | 日志级别 | Severity |
| Message | string | 人类可读消息 | Body |
| All other fields | any | 结构化数据 | Attributes |

### Zap

| Field | Type | 描述 | 映射到统一模型字段 |
|-------|------|------|------------------|
| ts | Timestamp | 由原始时钟测量的事件发生时间 | Timestamp |
| level | enum | 日志级别 | Severity |
| caller | string | 调用函数的文件名和行号 | Attributes，key=TBD |
| msg | string | 人类可读消息 | Body |
| All other fields | any | 结构化数据 | Attributes |

### Apache HTTP Server access log

| Field | Type | 描述 | 映射到统一模型字段 |
|-------|------|------|------------------|
| `%t` | Timestamp | 由原始时钟测量的事件发生时间 | Timestamp |
| `%a` | string | 客户端地址 | `Attributes["network.peer.address"]` |
| `%A` | string | 服务器地址 | `Attributes["network.local.address"]` |
| `%h` | string | 客户端主机名 | `Attributes["client.address"]` |
| `%m` | string | 请求方法 | `Attributes["http.request.method"]` |
| `%v,%p,%U,%q` | string | 可组合成 URL 的多个字段 | `Attributes["url.full"]` |
| `%>s` | string | 响应状态码 | `Attributes["http.response.status_code"]` |
| All other fields | any | 结构化数据 | Attributes，key=TBD |

### CloudTrail Log Event

| Field | Type | 描述 | 映射到统一模型字段 |
|-------|------|------|------------------|
| eventTime | string | 请求发出的日期和时间，采用协调世界时（UTC） | Timestamp |
| eventSource | string | 请求发送至的服务，通常是不含空格的服务名称简称加上 `.amazonaws.com` | `Resource["service.name"]`? |
| awsRegion | string | 请求发送至的 AWS 区域，如 `us-east-2` | `Resource["cloud.region"]` |
| sourceIPAddress | string | 发出请求的 IP 地址 | `Attributes["client.address"]` |
| errorCode | string | 请求返回错误时的 AWS 服务错误码 | `Attributes["cloudtrail.error_code"]` |
| errorMessage | string | 请求返回错误时的错误描述 | Body |
| All other fields | * | — | `Attributes["cloudtrail.*"]` |

### Google Cloud Logging

| Field | Type | 描述 | 映射到统一模型字段 |
|-------|------|------|------------------|
| timestamp | string | 日志条目描述的事件发生时间 | Timestamp |
| resource | MonitoredResource | 产生此日志条目的受监控资源 | Resource |
| log_name | string | `log_name` 字段中经 URL 编码的 LOG_ID 后缀，标识该条目属于哪个日志流 | `Attributes["gcp.log_name"]` |
| json_payload | google.protobuf.Struct | 以 JSON 对象表达的结构表示的日志条目载荷 | Body |
| proto_payload | google.protobuf.Any | 以 protocol buffer 表示的日志条目载荷 | Body |
| text_payload | string | 以 Unicode 字符串（UTF-8）表示的日志条目载荷 | Body |
| severity | LogSeverity | 日志条目的严重性 | Severity |
| trace | string | 与日志条目关联的追踪（如有） | TraceId |
| span_id | string | 与日志条目关联的追踪中的 span ID | SpanId |
| labels | map\<string,string\> | 提供日志条目附加信息的用户自定义键值数据集合 | Attributes |
| http_request | HttpRequest | 与日志条目关联的 HTTP 请求（如有） | `Attributes["gcp.http_request"]` |
| trace_sampled | boolean | 与日志条目关联的追踪的采样决策 | TraceFlags.SAMPLED |
| All other fields | — | — | `Attributes["gcp.*"]` |

### Elastic Common Schema

| Field | Type | 描述 | 映射到统一模型字段 |
|-------|------|------|------------------|
| @timestamp | datetime | 事件被记录的时间 | Timestamp |
| message | string | 任意类型的消息 | Body |
| labels | key/value | 与事件相关的任意标签 | `Attributes[*]` |
| tags | array of string | 与事件相关的值列表 | ? |
| trace.id | string | Trace ID | TraceId |
| span.id\* | string | Span ID | SpanId |
| agent.ephemeral_id | string | Agent 创建的临时 ID | \*\*Resource |
| agent.id | string | 该 agent 的唯一标识符 | \*\*Resource |
| agent.name | string | 赋予 agent 的名称 | `Resource["telemetry.sdk.name"]` |
| agent.type | string | Agent 的类型 | `Resource["telemetry.sdk.language"]` |
| agent.version | string | Agent 的版本 | `Resource["telemetry.sdk.version"]` |
| source.ip, client.ip | string | 发出请求的 IP 地址 | `Attributes["client.address"]` |
| cloud.account.id | string | 给定云中账户的 ID | `Resource["cloud.account.id"]` |
| cloud.availability_zone | string | 此主机运行所在的可用区 | `Resource["cloud.zone"]` |
| cloud.instance.id | string | 主机的实例 ID | \*\*Resource |
| cloud.instance.name | string | 主机的实例名称 | \*\*Resource |
| cloud.machine.type | string | 主机的机器类型 | \*\*Resource |
| cloud.provider | string | 云提供商名称，示例值：aws、azure、gcp 或 digitalocean | `Resource["cloud.provider"]` |
| cloud.region | string | 主机运行所在的区域 | `Resource["cloud.region"]` |
| cloud.image.id\* | string | — | `Resource["host.image.name"]` |
| container.id | string | 唯一的容器 ID | `Resource["container.id"]` |
| container.image.name | string | 构建容器所用镜像的名称 | `Resource["container.image.name"]` |
| container.image.tag | Array of string | 容器镜像标签 | \*\*Resource |
| container.labels | key/value | 镜像标签 | `Attributes[*]` |
| container.name | string | 容器名称 | `Resource["container.name"]` |
| container.runtime | string | 管理此容器的运行时，示例：`"docker"` | \*\*Resource |
| destination.address | string | 事件的目标地址 | `Attributes["destination.address"]` |
| error.code | string | 描述错误的错误码 | `Attributes["error.code"]` |
| error.id | string | 错误的唯一标识符 | `Attributes["error.id"]` |
| error.message | string | 错误消息 | `Attributes["error.message"]` |
| error.stack_trace | string | 纯文本格式的错误堆栈跟踪 | `Attributes["error.stack_trace"]` |
| host.architecture | string | 操作系统架构 | \*\*Resource |
| host.domain | string | 主机所属域的名称。例如，在 Windows 上可以是主机的 Active Directory 域或 NetBIOS 域名；在 Linux 上可以是主机 LDAP 提供商的域 | \*\*Resource |
| host.name | string | 主机的主机名，通常包含主机上 hostname 命令的返回值 | `Resource["host.name"]` |
| host.id | string | 唯一主机 ID | `Resource["host.id"]` |
| host.ip | Array of string | 主机 IP | `Resource["host.ip"]` |
| host.mac | array of string | 主机的 MAC 地址 | `Resource["host.mac"]` |
| host.type | string | 主机类型 | `Resource["host.type"]` |
| host.uptime | string | 主机已运行的秒数 | ? |
| service.ephemeral_id | string | 此服务的临时标识符 | \*\*Resource |
| service.id | string | 运行中服务的唯一标识符。若服务由多个节点组成，所有节点的 service.id 应相同 | \*\*Resource |
| service.name | string | 数据采集来源服务的名称 | `Resource["service.name"]` |
| service.node.name | string | 提供该服务的特定节点 | `Resource["service.instance.id"]` |
| service.state | string | 服务的当前状态 | `Attributes["service.state"]` |
| service.type | string | 数据采集来源服务的类型 | \*\*Resource |
| service.version | string | 数据采集来源服务的版本 | `Resource["service.version"]` |

\* 尚未正式纳入 ECS。

\*\* 在 [OpenTelemetry resource semantic convention](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/resource/README.md) 中不存在对应的资源。

以上为最相关字段的选取。完整字段参考请参见 [ECS 字段参考](https://www.elastic.co/docs/reference/ecs/ecs-field-reference)。

### ETW (Event Tracing for Windows)

下表展示了 ETW 事件各字段如何映射到日志数据模型。ETW 头部元数据保存在 `etw.*` 属性下，TDH 解码的 TraceLogging 载荷字段以其字段名为键添加为属性。

| ETW Field | Type | 描述 | 映射到统一模型字段 |
|-----------|------|------|------------------|
| TimeStamp | Timestamp | `EVENT_HEADER.TimeStamp` 根据追踪/会话时间戳元数据（如 QPC、系统时间或 CPU 周期计数器）转换为 UNIX epoch 纳秒 | Timestamp |
| Level | uint8 | 事件严重性/详细程度级别 | Severity（`SeverityNumber` + `SeverityText`）以及 `Attributes["etw.level"]` |
| Event name | string | TraceLogging 事件名称（通过 TDH）；若无则回退为 `etw.<EventId>` | `EventName` |
| Payload | any | ETW 没有单一的消息字段；解码后的字段进入 `Attributes`；`Body` 留空 | Body |
| ProviderId | GUID | Provider GUID，格式为连字符分隔的十六进制字符串 | `Attributes["etw.provider.id"]` |
| EventId | uint16 | 来自事件描述符的事件标识符 | `Attributes["etw.event.id"]` |
| Opcode | uint8 | 来自事件描述符的操作码 | `Attributes["etw.opcode"]` |
| Version | uint8 | 来自事件描述符的版本 | `Attributes["etw.version"]` |
| Keywords | uint64 | 来自事件描述符的关键字位掩码 | `Attributes["etw.keywords"]` |
| ProcessId | uint32 | 事件头中的发送进程 ID | `Attributes["etw.process.id"]` |
| ThreadId | uint32 | 事件头中的发送线程 ID | `Attributes["etw.thread.id"]` |
| ActivityId | GUID | 相关性 ID；仅在非零时发出 | `Attributes["etw.activity.id"]` |
| Decoded payload fields | any | TDH 解码的 TraceLogging 字段，以字段名为键 | `Attributes[<field name>]` |

ETW `Level` 是一个 8 位值，其含义由 [`EVENT_DESCRIPTOR`](https://learn.microsoft.com/windows/win32/api/evntprov/ns-evntprov-event_descriptor) 定义。`SeverityText` 携带原始 ETW 级别名称（如来源端所知）。

**ETW Level 到 SeverityNumber 的映射表：**

| ETW Level | ETW Name | SeverityNumber | SeverityText |
|-----------|----------|----------------|--------------|
| 0 | LOG_ALWAYS | 0 (UNSPECIFIED) | LOG_ALWAYS |
| 1 | CRITICAL | 21 (FATAL) | CRITICAL |
| 2 | ERROR | 17 (ERROR) | ERROR |
| 3 | WARNING | 13 (WARN) | WARNING |
| 4 | INFO | 9 (INFO) | INFO |
| 5 | VERBOSE | 5 (DEBUG) | VERBOSE |
| 6–15 | reserved | 0 (UNSPECIFIED) | (none) |
| 16–255 | provider-defined | 0 (UNSPECIFIED) | provider-defined（如有） |

**关于 Level 0 的特殊说明：**

`Level 0`（`LOG_ALWAYS`）**不是**严重性级别——它是一个过滤指令。由于 ETW 在 `event.level <= session.level` 时传递事件，level-0 事件无论配置的会话级别如何都会被传递。它不携带严重性信息，因此 `SeverityNumber` 映射为 `UNSPECIFIED (0)`，而非强行指定某个严重性；原始来源名称仍记录在 `SeverityText` 中，值为 `LOG_ALWAYS`。

**关于 Level 6–15 的说明：**

Level 6–15 由 Microsoft 保留，不可用于 provider 定义，因此没有名称。

**关于 Level 16–255 的说明：**

Level 16–255 是[提供商自定义级别](https://learn.microsoft.com/windows/win32/wes/defining-severity-levels)；每个 provider 的 manifest 可以分配一个名称（如 `NotValid`），但没有跨 provider 标准化的名称，因此 `SeverityText` 为该 provider 为该级别定义的名称（如有）。这两个范围都不携带标准化的严重性，均映射为 `UNSPECIFIED (0)`。在所有情况下，原始 ETW level 均保存在 `Attributes["etw.level"]` 中，以保持映射的可逆性。

此映射的一个示例实现是 OpenTelemetry otel-arrow 项目中的 [ETW receiver](https://github.com/open-telemetry/otel-arrow/tree/main/rust/otap-dataflow/crates/contrib-nodes/src/receivers/etw_receiver)。此参考为说明性质，非规范性；上述映射不与任何特定实现绑定。

---

## 附录 B: `SeverityNumber` 示例映射

下表展示了各日志框架的严重性级别与 OTel `SeverityNumber` 之间的对应关系：

| Syslog | WinEvtLog | ETW | Log4j | Zap | java.util.logging | .NET (Microsoft.Extensions.Logging) | SeverityNumber |
|--------|-----------|-----|-------|-----|-------------------|-------------------------------------|----------------|
| — | — | — | TRACE | — | FINEST | LogLevel.Trace | TRACE (1) |
| Debug (7) | Verbose | VERBOSE | DEBUG | Debug | FINER | LogLevel.Debug | DEBUG (5) |
| — | — | — | — | — | FINE | — | DEBUG2 (6) |
| — | — | — | — | — | CONFIG | — | DEBUG3 (7) |
| Informational (6) | Information | INFO | INFO | Info | INFO | LogLevel.Information | INFO (9) |
| Notice (5) | — | — | — | — | — | — | INFO2 (10) |
| Warning (4) | Warning | WARNING | WARN | Warn | WARNING | LogLevel.Warning | WARN (13) |
| Error (3) | Error | ERROR | ERROR | Error | SEVERE | LogLevel.Error | ERROR (17) |
| Critical (2) | Critical | — | — | Dpanic | — | — | ERROR2 (18) |
| Alert (1) | — | — | — | Panic | — | — | ERROR3 (19) |
| Emergency (0) | — | CRITICAL | FATAL | Fatal | — | LogLevel.Critical | FATAL (21) |

**关键对齐说明：**

- `DEBUG` = SeverityNumber 5
- `INFO` = SeverityNumber 9
- `WARN` = SeverityNumber 13
- `ERROR` = SeverityNumber 17
- `FATAL` = SeverityNumber 21

各框架严重性级别的具体映射关系：
- Syslog Emergency(0) 对应 FATAL (21)
- WinEvtLog 没有直接对应 FATAL 的级别（最高为 Critical，对应 ERROR2 (18)）
- ETW CRITICAL 对应 FATAL (21)，ETW VERBOSE 对应 DEBUG (5)
- Log4j FATAL 对应 FATAL (21)，Log4j TRACE 对应 TRACE (1)
- Zap Fatal 对应 FATAL (21)，Zap Dpanic 对应 ERROR2 (18)，Zap Panic 对应 ERROR3 (19)
- java.util.logging FINEST 对应 TRACE (1)，SEVERE 对应 ERROR (17)
- .NET LogLevel.Critical 对应 FATAL (21)，LogLevel.Trace 对应 TRACE (1)

---

## 参考资料

- [OTEP0097 Log Data Model, Appendix A. Example Mappings](https://github.com/open-telemetry/opentelemetry-specification/tree/v1.59.0/oteps/logs/0097-log-data-model.md#appendix-a-example-mappings)
