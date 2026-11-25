# Architecture - Observability

Envoy 将网络可观测性作为核心优先级，通过配置可以发出大量统计信息、访问日志和分布式追踪数据。可观测性架构包含三个主要组成部分：统计信息（Statistics）、访问日志（Access Logging）和分布式追踪（Tracing）。这些能力使开发者能够深入了解服务网格中的流量模式、性能瓶颈和调用链路，为故障诊断和性能优化提供关键数据支撑。

## 统计信息 (Statistics)

### 概述

Envoy 基于配置发出大量统计指标，这些指标分为三大类别：

- **Downstream（下游）**：与入站连接和请求相关，由 listeners、HTTP connection manager、TCP proxy filter 等组件发出
- **Upstream（上游）**：与出站连接和请求相关，由 connection pools、router filter、TCP proxy filter 等组件发出
- **Server（服务器）**：描述 Envoy 服务器实例本身的状态，如运行时间、分配的内存等

单个代理跳点通常同时涉及下游和上游统计信息，这样可以提供整个网格中网络健康状况的详细视图。

### 统计接收器 (Stat Sinks)

从 v2 API 开始，Envoy 支持自定义可插拔的统计接收器。系统内置了多个标准实现，部分接收器支持使用**标签/维度（tags/dimensions）**来发出统计信息。

统计信息在内部通过规范字符串表示进行标识。字符串中的动态部分会被剥离并转换为标签，可通过 Tag Specifier 配置进行自定义。

相关 API 配置：
- Stats sinks: `config.bootstrap.v3.bootstrap.stats_sinks`
- Tag Specifier: `config.metrics.v3.TagSpecifier`
- Sink implementations: `config.metrics.v3.StatsSink`

### 三种数值类型

Envoy 统计系统支持三种基本类型：

| 类型 | 行为特征 | 使用场景 |
|---|---|---|
| **Counter（计数器）** | 无符号整数，只能递增 | 总请求数 |
| **Gauge（仪表）** | 无符号整数，可增可减 | 当前活跃请求数 |
| **Histogram（直方图）** | 值流聚合成百分位数 | 上游请求耗时 |

**注意**：之前称为 *timers* 的类型现在统一为 histograms，唯一的区别只是单位。

### 性能优化

为了提升性能，Envoy 在内部对 counters 和 gauges 进行批处理，并定期刷新。而 histograms 则在接收到值时立即写入，不进行批处理。

## 访问日志 (Access Logging)

### 概述

HTTP connection manager、TCP proxy 和 Thrift proxy 都支持可扩展的访问日志功能。主要能力包括：

- 每个连接流可配置多个访问日志
- 可自定义过滤器将请求/响应路由到不同的日志
- 通过 listener access logs 独立记录下游连接日志

默认情况下，日志在每个 UDP 会话、TCP 连接或 HTTP 流结束时刷新。同时还支持周期性日志和会话开始日志，这两种模式可以独立启用。

### 会话开始访问日志 (Start-of-Session Access Logs)

每种代理类型都支持在连接/请求开始时发出一次性日志条目：

| 组件 | 触发时机 |
|---|---|
| UDP Proxy | 成功建立上游隧道连接后（需配置 HTTP tunneling） |
| TCP Proxy | 成功建立上游连接后立即触发 |
| HTTP Connection Manager | 新 HTTP 请求到达时，在过滤器链运行前触发 |
| HTTP Router Filter | 新上游流与下游流关联时触发 |

**重要说明**：
- 对于 HTTP Router，如果发生重试，每次重试尝试都会生成一条上游请求开始日志
- 在 HTTP CM 初始日志条目生成时，上游主机详细信息尚不可用

### 周期性访问日志 (Periodic Access Logs)

所有四个组件（UDP Proxy、TCP Proxy、HTTP CM、HTTP Router Filter）都支持基于时间间隔的日志记录：

- 可配置刷新间隔
- 对于 TCP Proxy 和 HTTP CM："第一条日志条目在接收到新连接后的一个间隔后生成，无论是否建立了上游连接"

### 访问日志过滤器 (Access Log Filters)

Envoy 提供内置过滤器和运行时注册的扩展过滤器，可通过 v3 API 中的 `AccessLogFilter` 进行配置。这些过滤器允许根据请求/响应特征进行选择性日志记录。

### 访问日志接收器 (Access Logging Sinks)

| 接收器类型 | 关键特征 |
|---|---|
| File | 异步 I/O（非阻塞），可自定义格式，支持 HTTP 头 |
| gRPC | 将日志发送到 gRPC Access Log Service |
| Stdout | 异步 I/O，可自定义格式，跨平台支持 |
| Stderr | 异步 I/O，可自定义格式，跨平台支持 |
| Fluentd | 使用 Fluentd Forward Protocol 通过 TCP 发送日志；根据刷新间隔批量发送条目 |

Fluentd 接收器传输 Forward Mode 事件流，每个事件可能包含多个日志条目。

### 设计要点

- **Listener access logs 与 filter access logs 独立运行**：可以单独启用以捕获下游连接数据
- **会话开始日志和周期性日志是正交特性**：启用其中一个不会影响另一个
- **所有文件/流接收器使用异步 I/O**：避免阻塞网络线程

## 分布式追踪 (Distributed Tracing)

### 概述

分布式追踪为开发者提供了跨大型面向服务架构的调用流可见性，帮助诊断序列化、并行化和延迟来源。Envoy 支持三个核心追踪能力：

- **请求 ID 生成**：生成 UUID 并放入 `x-request-id` 头中，实现跨服务的统一日志记录和追踪。行为可通过扩展在每个 HTTP connection manager 中配置
- **客户端追踪 ID 关联**：`x-client-trace-id` 头将不受信任的外部请求 ID 链接到受信任的内部 `x-request-id`
- **外部追踪服务集成**：支持可插拔的提供者，分为两类：
  - 内置：Zipkin、Jaeger、Datadog、SkyWalking、AWS X-Ray、Fluentd
  - 第三方插件：例如 Instana

### 发起追踪

HTTP connection manager 必须配置 `tracing` 对象。追踪可以通过以下方式发起：

- 外部客户端使用 `x-client-trace-id` 头
- 内部服务使用 `x-envoy-force-trace` 头
- 通过 `random_sampling` 运行时设置进行随机采样

### 追踪上下文传播

服务必须在入站和出站请求之间转发追踪头，以便来自不同代理的 span 可以关联。无论使用哪个提供者，都应始终传播 `x-request-id` 头。

**请求 ID 行为的重要说明：**

- 默认的 `UuidRequestIdConfig` 实现将追踪原因打包到 UUID4 中，从而在 Envoy 集群中实现稳定采样
- 如果必须保留外部生成的请求 ID，可以通过 `pack_trace_reason: false` 禁用此功能——代价是失去稳定的追踪原因传播
- Envoy 的采样策略默认由 `x-request-id` 驱动，这仅在全 Envoy 集群中才能一致工作。在混合代理网格中，设置 `use_request_id_for_trace_sampling: false` 以遵从追踪提供者自己的采样策略

**各提供者的头传播要求：**

| 提供者 | 必需头 |
|---|---|
| LightStep | `x-ot-span-context` |
| Zipkin | `x-b3-traceid`, `x-b3-spanid`, `x-b3-parentspanid`, `x-b3-sampled`, `x-b3-flags`（或单个 `b3` 头） |
| Datadog | `x-datadog-trace-id`, `x-datadog-parent-id`, `x-datadog-sampling-priority` |
| SkyWalking | `sw8` |
| AWS X-Ray | `x-amzn-trace-id` |

**Zipkin W3C 互操作性**：`trace_context_option` 字段可设置为 `USE_B3_WITH_W3C_PROPAGATION` 以实现：
- 入站请求时优先从 B3 头提取，失败时回退到 W3C `traceparent`/`tracestate`
- 出站请求时同时注入 B3 和 W3C 头

默认值为 `USE_B3` 以保持向后兼容性。

### Span 数据内容

每个 Envoy 生成的 span 包含以下信息：

- Service cluster（`--service-cluster`）和 node（`--service-node`）
- 请求开始时间和持续时间
- Downstream cluster（从 `x-envoy-downstream-service-cluster` 获取）
- HTTP URL、方法、协议、user-agent
- Upstream cluster 名称、可观测性名称和地址
- HTTP 响应状态码
- gRPC 响应状态和消息（如果存在）
- HTTP 5xx 或非 OK gRPC 响应的错误标签
- 通过 `custom_tags` 配置的自定义标签
- 追踪系统元数据

Span 名称默认为调用服务的 host。可以通过路由上的 `config.route.v3.Decorator` 覆盖，或在请求时使用 `x-envoy-decorator-operation` 头覆盖。

Span 通过收集器使用 `x-request-id`（LightStep）或追踪 ID 配置（Zipkin、Datadog）拼接在一起。

### Baggage

Baggage 在整个追踪过程中携带元数据，注入到实际请求上下文中，并在整个请求生命周期内对应用程序可用——无需应用程序特定修改即可实现传播。

提供者支持情况：

- LightStep 和 OpenTelemetry 兼容的追踪器：完全的读/写支持
- Zipkin：尚未实现
- AWS X-Ray、Fluentd：不支持 baggage

### Span 类型

追踪系统（SkyWalking、Zipkin、OpenTelemetry 等）使用 CLIENT 和 SERVER span 类型：

- **CLIENT span**：由发送请求到服务器的请求方生成
- **SERVER span**：由处理入站请求的接收方生成

良好形式的追踪链遵循以下模式：

```
-> [SERVER -> CLIENT] -> [SERVER -> CLIENT] -> ...
        App A                 App B
```

SERVER span 的父级应始终是 CLIENT span。

### Envoy 部署模式与追踪行为

**模式 1 — Sidecar（单跳）**：Sidecar 及其应用程序被视为一个逻辑跳点。入站 sidecar 产生 SERVER span；出站 sidecar 产生 CLIENT span。应用程序传播上下文但不生成 span。

```
-> [[SERVER (inbound sidecar) -> App -> CLIENT (outbound sidecar)]] -> ...
```

**模式 2 — Gateway 或独立跳点 sidecar**：Envoy 被视为独立跳点。它为下游生成 SERVER span，为上游生成 CLIENT span。应用程序也可以生成自己的 span。

```
-> [SERVER->CLIENT] -> [SERVER->CLIENT] -> [SERVER->CLIENT] -> [SERVER->CLIENT] -> ...
      Gateway         Inbound Sidecar          App           Outbound Sidecar
```

要启用模式 2，在 HTTP connection manager 的追踪配置中设置 `spawn_upstream_span: true`。这指示提供者为上游请求发出 CLIENT span，并将 Envoy 视为独立的追踪跳点。

## 为什么这样设计

Envoy 的可观测性架构设计体现了几个关键原则：

1. **全面性**：通过三个维度（统计、日志、追踪）提供完整的可观测性覆盖，满足不同场景的诊断需求
2. **灵活性**：可插拔的接收器架构允许集成各种后端系统，而不绑定特定厂商
3. **性能优先**：批处理统计信息、异步 I/O 日志写入等设计确保可观测性开销最小化
4. **服务网格感知**：区分上游/下游统计信息，支持多种部署模式的追踪，体现了对现代微服务架构的深刻理解
5. **可扩展性**：标签/维度支持、自定义过滤器、可配置采样策略等特性使系统能适应复杂的生产环境需求

## 最佳实践

- **统计信息**：合理配置标签以便于多维度聚合分析，但避免高基数标签导致的存储压力
- **访问日志**：根据流量特征选择合适的日志模式（会话结束/开始/周期性），使用过滤器控制日志量
- **分布式追踪**：
  - 在混合代理环境中禁用 `use_request_id_for_trace_sampling`
  - 确保所有服务正确传播追踪头
  - 根据部署模式正确配置 `spawn_upstream_span`
  - 使用合理的采样率平衡可见性和性能开销

## 相关主题

- Statistics Configuration Reference
- Access Log Filter Configuration
- HTTP Connection Manager Configuration
- Tracing Provider Configurations (Zipkin, Jaeger, Datadog, etc.)
- Request ID Configuration (UuidRequestIdConfig)
- Tag Specifier Configuration
- Access Log Format Strings
- gRPC Access Log Service Protocol
- W3C Trace Context Specification
