# Logs 数据模型规范

> 原文: https://opentelemetry.io/docs/specs/otel/logs/data-model/

## 文档状态和目的

本规范状态为 **Stable**（稳定）。该数据模型用于表示来自各种来源的日志,包括应用程序日志文件、机器生成的事件和系统日志。该模型能够从现有日志格式进行无歧义的映射,并在目标格式具有等效能力时允许反向映射。

## 设计要求

该模型满足三个关键要求:

1. 与现有日志格式的无歧义双向映射
2. 保留元素语义的语义化映射
3. 存储和传输的高效表示(考虑 CPU 和空间)

目标日志类型包括:系统格式(例如 Syslog)、第三方应用程序(例如 Apache)和第一方应用程序。

## Events(事件)

Events 是 OpenTelemetry 为 LogRecords 标准化的格式。规范规定:"为日志定义的所有语义约定 SHOULD 格式化为 Events"。Events "旨在供 OpenTelemetry 插桩使用",但"并非所有 LogRecords 都必须格式化为 Events"。

## 字段架构

数据模型定义了两种字段类型:

1. **命名顶级字段**(Named top-level fields) - 具有特定类型和含义
2. **属性集合**(Attribute Collections) - 值为 AnyValue 类型,具有针对众所周知字段的语义约定

顶级命名字段的标准:

- MUST 对所有记录强制要求,或在众所周知的格式中频繁出现
- 语义 MUST 在所有已知格式中相同,具有直接、无歧义的映射

## 完整字段定义

### Timestamp

- **类型**: uint64 纳秒(自 UNIX 纪元起)
- **描述**: 事件发生的时间,由源时钟测量
- **可选性**: 如果源时间戳未知,可能缺失

### ObservedTimestamp

- **类型**: uint64 纳秒(自 UNIX 纪元起)
- **描述**: 收集系统观察到事件的时间
- **行为**: 对于 OpenTelemetry 源生成的事件,通常等于 Timestamp;对于外部事件,表示 OpenTelemetry 代码观察到它的时间
- **要求**: "该字段 SHOULD 在事件被 OpenTelemetry 观察到时设置"

**转换逻辑**:如果 `Timestamp` 存在则使用它,否则使用 `ObservedTimestamp`。

### Trace Context 字段

#### TraceId

- **类型**: 字节序列
- **描述**: 根据 W3C Trace Context 规范的请求跟踪 ID
- **可选性**: 可为属于请求处理一部分的日志设置

#### SpanId

- **类型**: 字节序列
- **描述**: 属于特定处理 span 的日志的 Span ID
- **要求**: "如果 SpanId 存在,TraceId SHOULD 也存在"
- **可选字段**

#### TraceFlags

- **类型**: 字节
- **描述**: 根据 W3C Trace Context 的 Trace flag(当前定义 SAMPLED flag)
- **可选字段**

### 严重性字段

#### SeverityText

- **类型**: 字符串
- **描述**: 来自源的严重性(日志级别)的原始字符串表示
- **替换规则**: 如果缺失但 SeverityNumber 存在,可以用对应 SeverityNumber 的短名称替代
- **可选字段**

#### SeverityNumber

- **类型**: 数字(整数)
- **描述**: 归一化到指定范围的数值严重性值
- **语义**: 较小的值 = 较不严重;较大的值 = 更严重
- **可选字段**
- **特殊值**: "SeverityNumber=0 MAY 用于表示未指定的值"

**严重性数字范围**:

| 范围 | 名称 | 含义 |
|------|------|------|
| 1-4 | TRACE | 细粒度的调试事件。在默认配置中通常被禁用 |
| 5-8 | DEBUG | 调试事件 |
| 9-12 | INFO | 信息事件。表示发生了一个事件 |
| 13-16 | WARN | 警告事件。不是错误,但可能比信息事件更重要 |
| 17-20 | ERROR | 错误事件。出现了问题 |
| 21-24 | FATAL | 致命错误,如应用程序或系统崩溃 |

#### 严重性映射要求

**源格式映射**:根据范围表中的含义进行映射。如果源具有多个匹配一个范围的严重性,则按重要性/严重性在范围内分配数值。

**单一严重性建议**:"建议将该严重性分配为范围的最小值"

**缺失严重性处理**:没有严重性概念的格式 MAY 省略 SeverityNumber 和 SeverityText。后端"可能将缺少 `SeverityNumber` 和 `SeverityText` 字段的日志记录解释为 `SeverityNumber` 等于 INFO(数值 9)"

**反向映射**:当 SeverityNumber 缺少相应的映射条目时,"建议选择在相同严重性范围内且数值上最接近的目标严重性"

#### 错误语义

"如果 `SeverityNumber` 存在且值为 ERROR(数值 17)或更高,则表明日志记录代表错误情况"

对于没有严重性概念的错误事件:"建议将 `SeverityNumber` 设置为 ERROR(数值 17)"。对于非错误事件:该字段可以省略或设置为低于 17 的值;"在这种情况下建议值为 INFO(数值 9)"

#### 严重性显示

**短名称映射**(1-24):

- 1-4: TRACE, TRACE2, TRACE3, TRACE4
- 5-8: DEBUG, DEBUG2, DEBUG3, DEBUG4
- 9-12: INFO, INFO2, INFO3, INFO4
- 13-16: WARN, WARN2, WARN3, WARN4
- 17-20: ERROR, ERROR2, ERROR3, ERROR4
- 21-24: FATAL, FATAL2, FATAL3, FATAL4

**显示建议**:

- 同时显示 SeverityText 和 SeverityNumber:格式化为"短名称后跟括号中的 `SeverityText`"
- 示例:"INFO (Informational)"
- 如果 SeverityNumber 已定义但 SeverityText 缺失:仅显示短名称
- 下拉列表:优先使用短名称而非不同的 SeverityText 值

#### 严重性比较

"在严重性参与小于/大于比较的上下文中,应使用 `SeverityNumber` 字段。" 对于 SeverityNumber=0(未指定)可能应用特殊处理。

### Body

- **类型**: AnyValue
- **描述**: 日志记录的主体值
- **内容**: 可以是人类可读的字符串(包括多行)或结构化数据(数组/映射)
- **要求**: "Body MUST 支持 [AnyValue] 以保留结构化日志的语义"
- **可变性**: 可以在同一来源的不同出现中变化
- **可选字段**

### Resource

- **类型**: Resource
- **描述**: 描述日志源(资源);来自同一源的多个事件共享相同的 Resource 值
- **设计考虑**: "表示此数据模型的数据格式可以设计为允许每批次仅记录一次 `Resource` 字段"
- **要求**: "SHOULD 遵循 OpenTelemetry 的 Resources 语义约定"
- **可选字段**

### InstrumentationScope

- **类型**: Instrumentation Scope
- **描述**: 插桩范围;来自同一范围的多个事件共享相同的值
- **可选字段**

### Attributes

- **类型**: Attribute Collection
- **描述**: 关于特定事件出现的附加信息
- **区别**: 与 Resource(每个源固定)不同,Attributes 可以在每次出现时变化
- **内容**: 可以包含超出 Trace Context Fields 的请求上下文信息
- **可选字段**

#### Attributes 中的错误和异常

异常信息 MAY 包含在 Attributes 结构化数据中。"如果包含,它们 MUST 遵循 OpenTelemetry 的异常相关属性语义约定"

### EventName

- **类型**: 字符串
- **描述**: "标识 Event 的类/类型的名称"
- **要求**: "此名称 SHOULD 唯一标识事件结构(包括属性和主体)"
- **定义**: "具有非空事件名称的日志记录是一个 Event"

## 参考

本规范参考了 OpenTelemetry Enhancement Proposals 中的 OTEP 0097(Log Data Model)。

## 附加上下文

规范包括示例映射的附录(附录 A)和 SeverityNumber 映射示例(附录 B),并在协议文档中参考了 JSON 文件序列化示例。