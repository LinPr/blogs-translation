# 包/库布局规范

> 原文: https://opentelemetry.io/docs/specs/otel/library-layout/

本文档描述了 OpenTelemetry 项目基本布局的"外观与风格"规范，为 OpenTelemetry API 和 SDK 包提供通用的目录结构指南。该包布局设计为**语言无关**的，不强制规定语言特定的结构，命名约定（小写、camelCase 或 snake_case）取决于所使用的编程语言的惯用风格。

---

## API 包结构

以下是 OpenTelemetry API 包的通用包结构提案。

```
api
   ├── context
   │   └── propagation
   ├── metrics
   ├── trace
   │   └── propagation
   ├── baggage
   │   └── propagation
   ├── internal
   └── logs
```

> **注意**：使用小写、camelCase 还是 snake_case 命名取决于所使用的编程语言。

### `/api/context`

该目录描述了提供**进程内上下文传播（in-process context propagation）**的 API。

### `/api/metrics`

该目录描述了用于记录应用程序指标的 **Metrics API**。

相关规范：[Metrics API](./metrics/api.md)

### `/api/trace`

**Trace API** 由以下几个主要类组成：

- `Tracer`：用于所有追踪操作。详见 [Tracer](trace/api.md#tracer) 章节。
- `Span`：一个可变对象（mutable object），存储当前操作执行的相关信息。详见 [Span](trace/api.md#span) 章节。

相关规范：[Trace API](trace/api.md)

### `/api/baggage`

该目录描述了用于管理**上下文传播（context propagation）**和**指标事件属性（metric event attributes）**的 **Baggage API**。

相关规范：[Baggage API](baggage/api.md)

### `/api/internal`（可选）

存放**库的内部组件和实现**，这些内容不应暴露给使用者。

> **注意**：如果某编程语言有内部组件的惯用布局方式，请遵循该语言的惯用风格。

### `/api/logs`（未来规划）

> TODO: logs operations

---

## SDK 包结构

以下是 OpenTelemetry SDK 包的通用包结构提案。

```
sdk
   ├── context
   ├── metrics
   ├── resource
   ├── trace
   ├── baggage
   ├── internal
   └── logs
```

> **注意**：使用小写、camelCase 还是 snake_case 命名取决于所使用的编程语言。

### `/sdk/context`

该目录描述了 `api/context` 的 SDK 实现。

### `/sdk/metrics`

该目录描述了 `api/metrics` 的 SDK 实现。

### `/sdk/resource`

`resource` 目录主要定义了一个 `Resource` 类型，用于捕获被记录统计数据或追踪信息的实体的相关信息。

**示例**：由 Kubernetes 容器暴露的指标可以关联到一个 `Resource`，该 `Resource` 指定了集群名称（cluster）、命名空间（namespace）、Pod 名称（pod）和容器名称（container name）。

相关规范：
- [resource 目录](resource/sdk.md)
- [Resource 概述](overview.md#resources)

### `/sdk/baggage`

> TODO

### `/sdk/trace`

该目录描述了 **Tracing SDK** 的实现。

相关规范：[Tracing SDK](trace/sdk.md)

### `/sdk/internal`（可选）

存放**库的内部组件和实现**，这些内容不应暴露给使用者。

> **注意**：如果某编程语言有内部组件的惯用布局方式，请遵循该语言的惯用风格。

### `/sdk/logs`（未来规划）

> TODO: logs operations

---

## 相关规范链接

| 规范文档 | 路径 |
|---|---|
| Metrics API | `./metrics/api.md` |
| Baggage API | `baggage/api.md` |
| Trace API | `trace/api.md` |
| Tracer 接口 | `trace/api.md#tracer` |
| Span 接口 | `trace/api.md#span` |
| Resource SDK | `resource/sdk.md` |
| Resource 概述 | `overview.md#resources` |
| Tracing SDK | `trace/sdk.md` |
