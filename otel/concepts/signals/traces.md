# Traces（链路追踪）

> 原文: https://opentelemetry.io/docs/concepts/signals/traces/

链路追踪（Traces）为我们提供了请求在应用程序中的全局视图。无论您的应用是带有单个数据库的单体架构，还是复杂的服务网格，链路追踪对于理解请求在应用中经历的完整"路径"都是必不可少的。

让我们通过三个工作单元（Spans）来探索这个概念，它们的结构如下：

```
hello
  hello-greetings
  hello-salutations
```

这三个工作单元以嵌套的层级关系表示，其中 `hello-greetings` 和 `hello-salutations` 是 `hello` 的子 Span（Child Spans），而 `hello` 是根 Span（Root Span）。

一个 Trace（链路）是由多个 Span 组成的有向无环图（DAG），这些 Span 通过父子关系相互连接。例如，下面是 Jaeger 中的一个可视化示例，展示了链路中 Span 之间的关系：

```
[Span A]  ←←←(根 Span)
    |
    +------[Span B]
    |
    +------[Span C]
               |
               +------[Span D]
               |
               +------[Span E]
```

Span 就像结构化的日志，但它额外附带了上下文（context）、关联性（correlation）、层级结构（hierarchy）等信息，这些信息可以跨进程、跨服务、跨数据中心传递。

---

## TracerProvider（追踪器提供者）

TracerProvider 是进入追踪 API 的入口。它提供了对 `Tracer` 的访问能力。

在大多数应用中，TracerProvider 只初始化一次，其生命周期与应用保持一致。TracerProvider 的初始化还涵盖 Resource（资源）和 Exporter（导出器）的初始化。这通常是使用 OpenTelemetry 进行链路追踪的第一步。

---

## Tracer（追踪器）

Tracer 负责创建包含特定操作信息的 Span（跨度）。Tracer 由 TracerProvider 创建。

---

## Trace Exporters（链路导出器）

Trace Exporters 将追踪数据发送给消费方。消费方可以是调试和开发阶段的标准输出（stdout）、OpenTelemetry Collector，或您选择的任何开放式遥测后端（Open Source 或商业后端均可）。

---

## Context Propagation（上下文传播）

上下文传播是实现分布式链路追踪的核心机制。通过上下文传播，Span 可以关联起来并组装成一条完整的链路，即使这些 Span 是跨进程、跨网络边界生成的。

关于这一主题的更多详情，请参阅[上下文传播](https://opentelemetry.io/docs/concepts/context-propagation/)概念页面。

---

## Spans（跨度）

Span 代表链路中的一个工作单元或操作。Span 是构成链路的基本构建块。在 OpenTelemetry 中，它们包括以下信息：

- **名称（Name）**
- **父 Span ID**（如果是根 Span 则为空）
- **开始时间和结束时间戳**
- **[Span 上下文（Span Context）](#span-context)**
- **[属性（Attributes）](#attributes)**
- **[Span 事件（Span Events）](#span-events)**
- **[Span 链接（Span Links）](#span-links)**
- **[Span 状态（Span Status）](#span-status)**

下面是一个示例 Span 的 JSON 表示：

```json
{
  "name": "/v1/sys/health",
  "context": {
    "trace_id": "7bba9f33312b3dbb8b2c2c62bb7abe2d",
    "span_id": "086e83747d0e381e"
  },
  "parent_id": "",
  "start_time": "2021-10-22 16:04:01.209458162 +0000 UTC",
  "end_time": "2021-10-22 16:04:01.209514132 +0000 UTC",
  "status_code": "STATUS_CODE_OK",
  "status_message": "",
  "attributes": {
    "net.transport": "IP.TCP",
    "net.peer.ip": "172.17.0.1",
    "net.peer.port": "51820",
    "net.host.ip": "10.177.2.152",
    "net.host.port": "26040",
    "http.method": "GET",
    "http.target": "/v1/sys/health",
    "http.server_name": "mortar-gateway",
    "http.route": "/v1/sys/health",
    "http.user_agent": "Consul Health Check",
    "http.scheme": "http",
    "http.host": "10.177.2.152:26040",
    "http.flavor": "1.1"
  },
  "events": [
    {
      "name": "",
      "message": "OK",
      "timestamp": "2021-10-22 16:04:01.209512872 +0000 UTC"
    }
  ]
}
```

Span 可以通过父 Span ID 的存在而嵌套。拥有父 Span ID 的 Span 就是子 Span。没有父 Span ID 的 Span 是根 Span（Root Span）。

以下是 `hello` 追踪中所有 Span 的 JSON 示例，这三个 Span 共享同一个 `trace_id`：

**根 Span（hello）：**

```json
{
  "name": "hello",
  "context": {
    "trace_id": "5b8aa5a2d2c872e8321cf37308d69df2",
    "span_id": "051581bf3cb55c13"
  },
  "parent_id": null,
  "start_time": "2022-04-29T18:52:58.114201Z",
  "end_time": "2022-04-29T18:52:58.114687Z",
  "attributes": {
    "http.route": "some_route1"
  },
  "events": [
    {
      "name": "Guten Tag!",
      "timestamp": "2022-04-29T18:52:58.114561Z",
      "attributes": {
        "event_attributes": 1
      }
    }
  ]
}
```

**子 Span（hello-greetings）：**

```json
{
  "name": "hello-greetings",
  "context": {
    "trace_id": "5b8aa5a2d2c872e8321cf37308d69df2",
    "span_id": "5fb397be34d26b51"
  },
  "parent_id": "051581bf3cb55c13",
  "start_time": "2022-04-29T18:52:58.114304Z",
  "end_time": "2022-04-29T22:52:58.114561Z",
  "attributes": {
    "http.route": "some_route2"
  },
  "events": [
    {
      "name": "hey there!",
      "timestamp": "2022-04-29T18:52:58.114561Z",
      "attributes": {
        "event_attributes": 1
      }
    },
    {
      "name": "bye now!",
      "timestamp": "2022-04-29T18:52:58.114585Z",
      "attributes": {
        "event_attributes": 1
      }
    }
  ]
}
```

**子 Span（hello-salutations）：**

```json
{
  "name": "hello-salutations",
  "context": {
    "trace_id": "5b8aa5a2d2c872e8321cf37308d69df2",
    "span_id": "93564f51e1abe1c2"
  },
  "parent_id": "051581bf3cb55c13",
  "start_time": "2022-04-29T18:52:58.114492Z",
  "end_time": "2022-04-29T18:52:58.114631Z",
  "attributes": {
    "http.route": "some_route3"
  },
  "events": [
    {
      "name": "hey there!",
      "timestamp": "2022-04-29T18:52:58.114561Z",
      "attributes": {
        "event_attributes": 1
      }
    }
  ]
}
```

注意，所有三个 Span 共享相同的 `trace_id`，`hello-greetings` 和 `hello-salutations` 的 `parent_id` 均指向 `hello` 的 `span_id`，体现了父子层级关系。

---

## Span Context（Span 上下文）

Span Context 是每个 Span 上的不可变对象，包含以下内容：

| 字段 | 说明 |
|---|---|
| **Trace ID** | 链路的唯一标识符，在整条链路中所有 Span 共享 |
| **Span ID** | 当前 Span 的唯一标识符 |
| **Trace Flags** | 包含追踪标志的二进制编码，例如是否被采样 |
| **Trace State** | 可选的键值对列表，可用于传递自定义追踪信息 |

Span Context 是 [Span Link](#span-links) 中的一部分，也是通过[上下文传播](#context-propagation)向外传播的内容。

---

## Attributes（属性）

Attributes 是包含元数据的键值对，您可以使用它们来注释 Span，以便携带关于所追踪操作的信息。

例如，如果某个 Span 追踪的是在电商系统中向用户购物车添加商品的操作，您可以捕获用户 ID、添加的商品 ID 以及购物车 ID：

```json
{
  "attributes": {
    "user.id": "12345",
    "product.id": "67890",
    "cart.id": "abc123"
  }
}
```

Attributes 有以下规则：

- **键（Keys）** 必须是非空字符串（non-null strings）
- **值（Values）** 必须是非空（non-null）的以下类型之一：
  - 字符串（string）
  - 布尔值（boolean）
  - 浮点数（float）
  - 整数（integer）
  - 上述类型的数组（array of the above）

此外，还有[语义属性约定（Semantic Attribute Conventions）](https://opentelemetry.io/docs/specs/semconv/)，它们是跨不同追踪数据的常见操作和数据所使用的已知命名约定。尽可能使用语义属性命名约定，这有助于跨系统标准化追踪数据。

> **提示**：在创建 Span 时或创建后均可添加 Attributes。但建议尽可能在创建 Span 时添加，以便采样器（Sampler）能够访问这些属性并根据它们做出采样决策。

---

## Span Events（Span 事件）

Span Event 可以理解为 Span 上的一个结构化日志消息（或注释），通常用于表示 Span 持续时间内某个有意义的时间点。

例如，考虑 Web 浏览器中的两种场景：

1. 跟踪页面加载
2. 标示页面何时变为可交互状态

Span Event 最适合用于以下情况：

- **当特定操作完成的时间戳有意义时**，使用 Span Event
- **当操作的时间戳不重要时**，使用 Span Attribute

例如，以下是带有两个事件的 `hello-greetings` Span 示例：

```json
{
  "name": "hello-greetings",
  "context": {
    "trace_id": "5b8aa5a2d2c872e8321cf37308d69df2",
    "span_id": "5fb397be34d26b51"
  },
  "parent_id": "051581bf3cb55c13",
  "start_time": "2022-04-29T18:52:58.114304Z",
  "end_time": "2022-04-29T22:52:58.114561Z",
  "attributes": {
    "http.route": "some_route2"
  },
  "events": [
    {
      "name": "hey there!",
      "timestamp": "2022-04-29T18:52:58.114561Z",
      "attributes": {
        "event_attributes": 1
      }
    },
    {
      "name": "bye now!",
      "timestamp": "2022-04-29T18:52:58.114585Z",
      "attributes": {
        "event_attributes": 1
      }
    }
  ]
}
```

每个 Span Event 包含：
- **name**：事件名称
- **timestamp**：事件发生的时间戳
- **attributes**：与事件相关的键值对元数据

---

## Span Links（Span 链接）

Links 是可选的，允许您将一个 Span 与一个或多个 Span 关联起来，从而暗示它们之间存在因果关系。

例如，假设我们有一个分布式系统，其中某些操作是由消息队列（message queue）触发的。

生产者（Producer）Service 创建并向队列发送消息后，其追踪上下文被序列化并存储在消息元数据中。消费者（Consumer）Service 读取消息后，会创建一个新的追踪，开始处理该消息。消费者的根 Span 会通过 Span Link 关联到生产者的 Span，以在两者之间保留因果关系。

**Links 与嵌套子 Span 的区别：**

在 `batch` 操作中，如果批量操作是由多个不同的来源触发的，则不应将它们作为各自父追踪的子 Span 来建模，而应使用 Span Links 将批量操作 Span 与每个单独的触发 Span 关联起来。

使用场景总结：

| 场景 | 建议方案 |
|---|---|
| 同步调用、嵌套工作 | 使用父子 Span（Parent-Child Span）|
| 异步操作、消息队列、批量处理 | 使用 Span Links |

---

## Span Status（Span 状态）

每个 Span 都有状态。Span 状态有三个可能的值：

| 状态 | 说明 |
|---|---|
| **Unset** | 默认值。Span 已完成且没有发生错误。 |
| **Error** | Span 完成但发生了错误。 |
| **Ok** | 开发者明确将 Span 标记为成功，是对成功的明确声明。 |

当一个异常被处理时，Span 状态可以设置为 `Error`。关于如何处理异常，请参阅各语言的 API 文档。

`Ok` 状态较为特殊：当开发者希望显式标记 Span 已成功完成，且不希望有其他解读时才应使用 `Ok`。在大多数情况下，不必显式标记 Span 为 `Ok`，因为 `Unset` 已经意味着 Span 已成功完成——只有在开发者希望做出"最终明确声明"时才使用 `Ok`。

状态的设置规则：

- **由插桩库（Instrumentation Libraries）** 根据 OpenTelemetry API 中的规则，根据实际发生的情况设置状态
- **当 `Ok` 被设置后**，该状态不应再被覆盖

---

## Span Kind（Span 类型）

创建 Span 时，可以指定 `Client`、`Server`、`Internal`、`Producer` 或 `Consumer` 之一。Span Kind 为追踪后端提供了提示，说明如何组装链路。根据 OpenTelemetry 规范，服务器（Server）Span 的父 Span 通常是远程客户端（Remote Client）Span，而客户端（Client）Span 的子 Span 通常是服务器（Server）Span。如果未提供，则默认 Span Kind 为 `Internal`。

各 Span Kind 的含义如下：

| Span Kind | 说明 |
|---|---|
| **Client** | 表示同步出站远程调用（如出站 HTTP 请求或数据库调用）。 |
| **Server** | 表示同步入站远程调用（如入站 HTTP 请求或远程过程调用）。 |
| **Internal** | 表示不跨越进程边界的内部操作（如函数调用的插桩）。默认值。 |
| **Producer** | 表示某个异步消息的创建，即使消息可能在创建后的很长时间之后才被接收。 |
| **Consumer** | 表示某个异步消息的处理，可能在消息创建后的很长时间才发生。 |

---

## 完整示例参考

### 示例链路层级结构

以下三个 Span 构成一条完整的链路，共享 `trace_id: 5b8aa5a2d2c872e8321cf37308d69df2`：

```
hello (根 Span, span_id: 051581bf3cb55c13, parent_id: null)
├── hello-greetings (子 Span, span_id: 5fb397be34d26b51, parent_id: 051581bf3cb55c13)
└── hello-salutations (子 Span, span_id: 93564f51e1abe1c2, parent_id: 051581bf3cb55c13)
```

### 完整 Span 示例（HTTP 健康检查端点）

以下是一个展示完整语义约定（Semantic Conventions）属性用法的 Span 示例，追踪 `/v1/sys/health` 端点：

```json
{
  "name": "/v1/sys/health",
  "context": {
    "trace_id": "7bba9f33312b3dbb8b2c2c62bb7abe2d",
    "span_id": "086e83747d0e381e"
  },
  "parent_id": "",
  "start_time": "2021-10-22 16:04:01.209458162 +0000 UTC",
  "end_time": "2021-10-22 16:04:01.209514132 +0000 UTC",
  "status_code": "STATUS_CODE_OK",
  "status_message": "",
  "attributes": {
    "net.transport": "IP.TCP",
    "net.peer.ip": "172.17.0.1",
    "net.peer.port": "51820",
    "net.host.ip": "10.177.2.152",
    "net.host.port": "26040",
    "http.method": "GET",
    "http.target": "/v1/sys/health",
    "http.server_name": "mortar-gateway",
    "http.route": "/v1/sys/health",
    "http.user_agent": "Consul Health Check",
    "http.scheme": "http",
    "http.host": "10.177.2.152:26040",
    "http.flavor": "1.1"
  },
  "events": [
    {
      "name": "",
      "message": "OK",
      "timestamp": "2021-10-22 16:04:01.209512872 +0000 UTC"
    }
  ]
}
```

---

## 相关资源

- [上下文传播（Context Propagation）](https://opentelemetry.io/docs/concepts/context-propagation/)
- [语义属性约定（Semantic Conventions）](https://opentelemetry.io/docs/specs/semconv/)
- [各语言 SDK 插桩指南](https://opentelemetry.io/docs/languages/)
- [OpenTelemetry 规范 - Trace API](https://opentelemetry.io/docs/specs/otel/trace/api/)
- [OpenTelemetry 规范 - Trace SDK](https://opentelemetry.io/docs/specs/otel/trace/sdk/)
