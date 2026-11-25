# Baggage（行李）

> 原文: https://opentelemetry.io/docs/concepts/signals/baggage/

## 什么是 Baggage？

在 OpenTelemetry 中，**Baggage** 是与上下文（Context）一起传播的上下文信息。Baggage 是一个键值对存储，允许你在上下文传播过程中携带任意数据，使这些数据可跨服务和进程传递，并可用于丰富 Trace、Metric 和 Log 数据。

Baggage 是一种独立的信号类型，与 Trace、Metric 和 Log 并列，但它与其他信号共享上下文传播这一底层子系统。

---

## 使用场景

Baggage 最适合用于在请求开始时就已知、但需要在下游服务中使用的信息，例如：

- 用户 ID（User ID）
- 账户 ID（Account ID）
- 产品 ID（Product ID）
- 来源 IP（Origin IP）

**典型示例：**

假设你在请求入口处拥有一个 `clientId`，并希望在整个分布式追踪链路中都能使用它。如果不使用 Baggage，你需要在代码的每一层手动传递该值。使用 Baggage，你只需在请求开始时设置一次，上下文传播机制就会自动将其带到所有下游服务。

```
                   Request Start
                        |
                   Set clientId
                  in Baggage once
                        |
         +--------------+--------------+
         |              |              |
    Service A      Service B      Service C
   (can read    (can read      (can read
    clientId)    clientId)      clientId)
```

这样你就可以回答诸如"哪些用户正在经历最慢的数据库调用？"这类问题，而无需在代码中到处复制该值。

> 许多 Instrumentation 库会自动为你传播 Baggage，无需手动在代码中线程化这些值。

---

## Baggage 与 Span 属性的区别

Baggage **不等同于** Span 属性（Attributes）、Metric 属性或 Log 属性。

| 特性 | Baggage | Span/Metric/Log 属性 |
|------|---------|---------------------|
| 自动出现在遥测数据中 | 否 | 是（在各自的数据中） |
| 跨服务传播 | 是，通过上下文传播 | 否，仅限于当前 Span/Metric/Log |
| 需要显式读取和附加 | 是 | 否（直接记录） |
| 存储位置 | 独立的键值对存储 | 附属于各自的信号 |

**重要提示：** Baggage 是一个独立的键值对存储，与 Span、Metric 或 Log 上的属性没有关联，除非你**显式地读取并附加**它们。

部分语言提供了 **Baggage Span Processor**，可以在 Span 创建时自动将 Baggage 条目作为 Span 属性添加。

---

## Baggage 的工作原理

Baggage 通过上下文传播（Context Propagation）机制随请求一起传递，通常是通过 **HTTP 头部**进行传输。

传播流程：
1. 在请求入口处将数据设置到 Baggage 中
2. 上下文传播器（通常实现 W3C Baggage 规范）将 Baggage 序列化到 HTTP 头部
3. 下游服务从 HTTP 头部反序列化 Baggage，重建上下文
4. 下游服务可读取 Baggage 中的值，并将其用于丰富 Span、Metric 或 Log

---

## Baggage API

Baggage 是一个**不可变（immutable）**的名值对集合，绑定到分布式请求上。

### 核心数据规则

- 名称和值均为大小写敏感的 UTF-8 字符串
- 每个名称**恰好**对应一个值（比 W3C Baggage 规范更严格）
- 强烈建议使用字母数字名称，以确保兼容性

### 核心操作

Baggage 对象支持以下操作：

| 操作 | 说明 |
|------|------|
| **Get Value**（获取值） | 根据名称查找值，不存在时返回 null |
| **Get All Values**（获取所有值） | 返回所有键值对，顺序无语义意义 |
| **Set Value**（设置值） | 返回一个**新的** Baggage 对象，包含新增的条目（不可变模式）；可选接受不透明的元数据 |
| **Remove Value**（移除值） | 返回一个不包含指定名称条目的新 Baggage 对象 |

### 上下文交互

Baggage API 需要两个基本操作：
- 从 Context 中**提取** Baggage
- 将 Baggage **插入** Context 中

用户不应直接访问内部 Context 键。对于支持隐式上下文传播的语言，还应提供对活跃 Baggage 的 get/set 操作。

### 清除 Baggage

为避免数据泄露，API 必须提供一种清除所有条目的方式，可通过以下方式实现：
- 插入一个空的 Baggage 对象
- 或通过专用的 API 调用

### 冲突解决

当设置重复名称时，**新的键值对必须优先**，替换先前的值，无论其来源如何。

### 传播器

Baggage 使用实现 W3C Baggage 规范的 `TextMapPropagator`：
- 元数据在 W3C 规范中没有被赋予语义含义
- 在提取时，元数据按条目存储
- 在注入时，元数据按规范格式追加

### API 无 SDK 运行

Baggage API 必须在没有安装 SDK 的情况下也能正常工作，从而实现透明的跨进程传播。

---

## 安全注意事项

在使用 Baggage 时，需要特别关注以下安全风险：

### 1. HTTP 头部可见性

Baggage 通过 HTTP 头部传输，因此**对任何能够检查网络流量的人都是可见的**。不应将敏感信息（如密码、令牌、密钥）放入 Baggage 中。

### 2. 第三方 API 泄露风险

由于自动 Instrumentation 会将 Baggage 包含在大多数出站请求中，这意味着 Baggage 数据可能会被发送到**第三方 API**，从而造成敏感数据泄露。

> 敏感的 Baggage 条目可能会与预期之外的资源共享，例如第三方 API。

### 3. 无完整性校验

Baggage **没有内置的完整性检查机制**，因此无法验证 Baggage 条目是否来自可信来源。接收到的 Baggage 值应被视为**不可信输入**进行处理。

### 安全风险矩阵

| 风险场景 | 风险级别 | 缓解措施 |
|----------|----------|----------|
| 完全私有网络内传播 | 较低 | 仍需注意下游服务可能向外传播 |
| 包含第三方 API 调用 | 较高 | 避免在 Baggage 中存储敏感数据 |
| 公网暴露的服务 | 高 | 在边界处清除或过滤 Baggage |

**最佳实践：**
- 只在 Baggage 中存储非敏感的标识符（如用户 ID、请求 ID）
- 在服务边界处审查哪些 Baggage 条目应该被传播
- 将传入的 Baggage 值视为不可信数据进行验证

---

## 与其他 OpenTelemetry 概念的关系

### Baggage 与 Trace Context

Baggage 通常与 Trace Context（追踪上下文）一起传播，但它们是**独立的概念**：

- **Trace Context** 携带追踪标识符（Trace ID、Span ID、Trace Flags），用于关联分布式系统中的各个操作
- **Baggage** 携带用户自定义的业务数据，用于丰富遥测信息

两者都通过上下文传播机制传递，但用途不同。

### Baggage 与 Resource 属性

- **Resource 属性** 描述产生遥测数据的实体（如服务名称、实例 ID），在整个服务生命周期内保持不变
- **Baggage** 携带请求级别的数据，随每个请求变化

### Baggage 作为 OpenTelemetry 信号

在 OpenTelemetry 的最高架构层面，客户端被组织为多种信号。每种信号提供一种特定形式的可观测性：
- **Trace**（追踪）：记录请求的执行路径
- **Metric**（指标）：记录数值型测量数据
- **Log**（日志）：记录离散的事件
- **Baggage**（行李）：在信号之间传播上下文数据

---

## 规范参考

Baggage 的完整规范可参考：
- [OpenTelemetry Baggage 规范](https://opentelemetry.io/docs/specs/otel/overview/#baggage-signal)
- [OpenTelemetry Baggage API 规范](https://opentelemetry.io/docs/specs/otel/baggage/api/)
- [W3C Baggage 规范](https://www.w3.org/TR/baggage/)

---

## 总结

| 要点 | 说明 |
|------|------|
| **本质** | 随上下文传播的键值对存储 |
| **传播方式** | 通过 HTTP 头部（W3C Baggage 格式） |
| **主要用途** | 跨服务传递请求级别的标识符和上下文信息 |
| **与属性的关系** | 独立存储，需显式附加到 Span/Metric/Log |
| **不可变性** | Set/Remove 操作返回新对象 |
| **安全性** | 明文传输，无完整性校验，避免存储敏感数据 |
| **自动化** | Instrumentation 库自动处理传播，部分语言支持 Baggage Span Processor |
