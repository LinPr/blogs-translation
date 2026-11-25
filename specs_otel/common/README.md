# 通用概念规范

> 原文: https://opentelemetry.io/docs/specs/otel/common/

## AnyValue

`AnyValue` 是一种灵活的值类型,可以包含以下内容:

- **基本类型**: string、boolean、double (IEEE 754-1985) 或有符号 64 位整数
- **同类型基本类型数组**(不允许混合类型)
- **字节数组**
- **`AnyValue` 数组**(支持任意嵌套)
- **`map<string, AnyValue>`**
- **空值/null 值**(在语言支持的情况下)

零值、空字符串和空数组都是有意义的,规范要求:"MUST be stored and passed on to processors / exporters."(必须被存储并传递给处理器/导出器)

### map<string, AnyValue>

键是唯一且区分大小写的。实现 **MUST** 默认强制执行键的唯一性(例如通过去重),尽管 **MAY** 提供一个可选的允许重复键的模式,但需要适当的文档说明。映射的相等性比较是无序的。

### 非 OTLP 编码规则

当使用非 OTLP 格式表示 `AnyValue` 时,应遵循以下规则:

| 类型 | 表示方式 |
|---|---|
| String | 原样表示(不使用 JSON 引号) |
| Boolean | JSON `true`/`false` |
| Integer | JSON number |
| Float | JSON number; NaN/Infinity 表示为裸标记(不加引号) |
| Byte array | Base64 编码的字符串 |
| Empty | 空字符串 |
| Array | JSON array (NaN/Infinity 在数组内部变成带引号的字符串) |
| Map | JSON object |

**注意**: 这种编码方式是有损的——类型信息不会被保留。

---

## Attribute

Attribute 是一个键值对,其中:

- **键** MUST 是非 null、非空的字符串(区分大小写)
- **值** MUST 是有效的 `AnyValue`

当键和值都匹配时,两个 attribute 被认为是相等的。

### 非 OTLP 单属性字符串表示

对于非 OTLP 格式的单个属性字符串表示,推荐的形式是包含一个成员的 JSON 对象,例如:

```json
{"http.request.method": "GET"}
```

---

## Attribute Collections

Attribute Collections 用于以下实体中:

- Resources
- Scopes
- Metric points
- Spans
- Events
- Links
- Log Records

需要注意,这些是顶层结构,与嵌套的 `map<string, AnyValue>` 不同。

### 规则

- 实现 **MUST** 默认强制执行键的唯一性
- 通过 API 设置重复键时 "**SHOULD** overwrite the existing attribute's value."(应该覆盖现有属性的值)
- 相等性比较是无序的
- 对于非 OTLP 表示:序列化为 JSON object,遵循与 map 相同的规则

---

## Attribute Limits

默认的 SDK 行为应该应用截断来防止内存耗尽。

### 值长度限制

超过限制的字符串和字节数组 **MUST** 被截断。限制递归应用于:

- 字符串数组
- `AnyValue` 数组
- 映射(maps)

### 数量限制

如果添加一个属性会超过限制,SDK **MUST** 丢弃该属性。数量限制仅应用于顶层属性,不适用于嵌套映射的内容。

### 日志警告

截断/丢弃时 **MAY** 发出日志警告,但 "**MUST NOT** be emitted more than once per record."(每条记录不得发出超过一次)

### 可配置参数

- **`AttributeCountLimit`** — 默认值: 128
- **`AttributeValueLengthLimit`** — 默认值: Infinity (无限)

当同时存在模型特定的限制(例如 `SpanAttributeCountLimit`)和通用限制时,模型特定的限制具有优先权。

### 豁免实体

以下实体目前不受这些限制的约束:

- Resource attributes
- Metrics attributes

---

## 相关规范

- Attribute Naming (属性命名)
- Attribute Requirement Levels (属性需求级别)
- Instrumentation Scope (仪器作用域)
- Attribute Type Mapping (属性类型映射)
- Mapping to non-OTLP Formats (映射到非 OTLP 格式)