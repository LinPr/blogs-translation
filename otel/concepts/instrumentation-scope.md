# Instrumentation Scope（插桩作用域）

> 原文: https://opentelemetry.io/docs/concepts/instrumentation-scope/

## 概述

插桩作用域（Instrumentation Scope）是软件中的一个逻辑边界，用于将发出的遥测数据与其来源关联起来。它可以表示一个模块、包、类、库或框架——任何对开发者有意义的边界，用于区分不同的遥测数据来源。

---

## 作用域标识（Scope Identity）

一个作用域由以下四元组定义：

```
(name, version, schema_url, attributes)
```

其中后三个字段均为可选项，只有 `name` 是必填的。

| 字段 | 是否必填 | 说明 |
|---|---|---|
| `name` | 必填 | 唯一标识该软件单元，推荐使用完全限定名称（fully qualified name） |
| `version` | 可选 | 该库的语义化版本号（semver 字符串），强烈建议填写 |
| `schema_url` | 可选 | 指向该遥测数据所遵循的 telemetry schema 的链接 |
| `attributes` | 可选 | 附加元数据，例如库的仓库 URL 等 |

该四元组应唯一标识发出遥测数据的逻辑软件单元。

**获取方式：** 当你从 Provider 请求 Tracer、Meter 或 Logger 时，需要附加一个作用域。该实例产生的每一个信号（Span、Metric、Log Record）都将携带该作用域的标识，且作用域在该实例的整个生命周期内保持不变。

---

## 推荐命名规范（Recommended Naming Conventions）

### 库与框架

使用库的完全限定名称（fully qualified name）和版本号。推荐使用反向域名表示法（reverse-domain notation）或包名。

- 示例：`io.opentelemetry.contrib.jdbc`、`com.mycompany.http-client`

如果你在为一个没有原生 OTel 支持的库编写插桩包装器（instrumentation wrapper），应使用**包装器自身**的名称和版本，而非被包装库的名称。

### 应用代码

常见模式是使用类名或模块名，例如 `CheckoutService`。

### 注意事项

- **避免**使用通用名称，如 `"tracer"` 或 `"logger"`。
- **避免**使用服务名称，如 `"order-api"`——服务标识应属于 Resource Attributes，而不是作用域名称。
- **始终**填写版本字段，即使它在技术上是可选的。没有版本号，你将无法区分是哪个版本的插桩库产生了某个信号。
- **保持**作用域名称在不同版本间的稳定性——更改名称会破坏现有的查询和仪表板。
- **永远不要**使用运行时值（如请求 ID、租户 ID）作为作用域名称；这会创建无限数量的 Tracer 实例并耗尽内存。作用域名称应该是编译时常量。

---

## 代码示例（Code Examples）

### Python

```python
http_tracer = trace.get_tracer(
    "com.mycompany.http-client",
    "2.1.0",
    schema_url="https://opentelemetry.io/schemas/1.21.0",
)
```

### Java

```java
this.tracer = openTelemetry.getTracer(INSTRUMENTATION_NAME, INSTRUMENTATION_VERSION);
```

### Node.js

```js
const tracer = trace.getTracer('com.mycompany.http-client', '2.1.0');
```

---

## 为什么重要（Why It Matters）

后端系统可以按作用域对遥测数据进行过滤、分组和比较，使你能够：

- **精确定位**哪个库版本引入了延迟
- **隔离**来自单个模块的信号
- **跨版本比较**同一组件的行为
- **过滤**所有来自某个可疑 bug 库版本的 Span
- **对比**分阶段发布过程中 `v2.1.0` 与 `v2.2.0` 的错误率
- **识别**哪个插桩库正在产生遥测量激增
- **追踪**通过查询 `service.name` 与 `scope.version` 来了解新库版本在整个集群中的采用情况

---

## 追踪中的作用域（Scopes in a Trace）

下图展示了一个追踪瀑布图示例，其中包含六个按颜色区分的作用域：

| 作用域 | 产生的 Span |
|---|---|
| `http-framework` | 根 Span：`/api/placeOrder` |
| `CheckoutService` | `placeOrder`、`prepareOrderItems`、`checkout`（均来自同一个 Tracer 实例） |
| `CartService` | 来自购物车组件的一个 Span |
| `ProductService` | 来自产品组件的一个 Span |
| `Cache library` | 按库名和版本分组的 Span |
| `DB library` | 按库名和版本分组的 Span |

`CheckoutService` 的多个 Span 共享同一个作用域，因为它们都来自使用名称 `"CheckoutService"` 获取的同一个 Tracer 实例——这说明**作用域跟随 Provider 实例，而非单个调用点**。

---

## 指标与作用域（Metrics and Scope）

每个 Meter 都有其作用域，这**防止了命名冲突**。两个 Meter 可以各自创建一个名为 `duration` 的直方图（histogram），并通过各自的作用域加以区分——无需全局唯一的指标名称。

---

## 自动插桩（Auto-instrumentation）

自动插桩库会自动设置其自身的作用域（例如 `opentelemetry.instrumentation.flask`）。你的手动插桩代码应定义一个**独立的作用域**，用于标识你自己的代码，而非复用或覆盖已有库的作用域。

---

## 传输格式（Wire Format）

在 OTLP 导出中，Span 在协议层面按作用域分组，而不是每个 Span 重复携带作用域元数据，从而减少数据冗余：

```json
"scopeSpans": [
  {
    "scope": { "name": "com.mycompany.http-client", "version": "2.1.0" },
    "spans": [...]
  }
]
```

这种分组方式使后端能够按作用域名称/版本建立索引，以支持精确查询。

---

## Collector 侧过滤（Collector-side Filtering）

OpenTelemetry Collector 的 `filter` 处理器支持基于作用域的条件过滤：

```yaml
processors:
  filter/drop-noisy:
    trace_conditions:
      - 'scope.name == "com.thirdparty.verbose-lib"'
```

`transform` 处理器可以根据作用域前缀对 Span 进行标记，例如区分内部插桩与第三方插桩。

---

## 常见使用场景（Common Use Cases）

插桩作用域适用于以下场景：

- **插桩库**：标识提供插桩能力的库本身
- **数据库访问层**：如 JDBC、SQLAlchemy 等
- **数据生产者/消费者客户端**：标识发送或接收数据的客户端库
- **内部应用组件**：需要区分同一类型的多个实例时

---

## 最佳实践总结（Best Practices Summary）

| 实践 | 说明 |
|---|---|
| 每个库使用一个作用域 | 不要在同一个库内创建多个不同名称的 Tracer |
| 始终设置版本字段 | 即使技术上可选，也应填写 |
| 保持作用域名称稳定 | 更改名称会破坏现有查询和仪表板 |
| 不要使用运行时值 | 请求 ID、租户 ID 等不应作为作用域名称 |
| 区分应用代码与库代码 | 手动插桩应有独立作用域，不与自动插桩混用 |
| 使用 Span/Metric 属性传递运行时上下文 | 不应将运行时上下文放入作用域 |

---

## 相关规范参考

- [OpenTelemetry 规范：Instrumentation Scope](https://opentelemetry.io/docs/specs/otel/common/instrumentation-scope/)
- [OpenTelemetry 规范：概览](https://opentelemetry.io/docs/specs/otel/overview/)
- [OTLP 与非 OTLP 格式的转换映射](https://opentelemetry.io/docs/specs/otel/common/mapping-to-non-otlp/)
