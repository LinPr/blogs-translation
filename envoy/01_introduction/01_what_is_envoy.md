# What is Envoy

Envoy 是一个面向大型现代服务架构的 L7 代理和通信总线。其核心设计理念是：**网络对应用程序应该是透明的**，当问题出现时，故障来源应该易于定位。Envoy 作为独立进程运行在每个应用服务旁边，以 sidecar 模式工作，使应用程序只需与 localhost 通信，而无需关心底层网络拓扑。

---

## 设计目标与核心理念

### 进程外架构（Out-of-process Architecture）

Envoy 以独立进程的形式运行，作为每个应用服务器的 sidecar 伴随部署。应用程序只与 localhost 通信，网络拓扑对应用完全不可见。

**这样设计的原因：**
- 传统的网络库（in-process library）与应用代码紧耦合，升级困难
- 不同语言生态的应用需要各自维护网络库，造成重复工作
- 进程外架构使得网络层可以独立于业务逻辑进行升级和维护

### 语言无关性（Language Agnostic）

一套 Envoy 部署方案可以同时服务于 Java、C++、Go、PHP、Python 等任何语言编写的应用，不存在库耦合问题。这对多语言的微服务架构尤为重要。

### 独立升级（Independent Upgrades）

Envoy 可以跨整个基础设施滚动升级，完全不需要修改任何应用代码。这大幅降低了运维复杂度，提升了系统的可演进性。

---

## 协议支持

### L3/L4 过滤器链（Filter Chain）

Envoy 在 L3/L4 层提供可插拔的过滤器链架构，支持以下协议：

- **TCP / UDP**：基础传输层代理
- **TLS**：传输层安全加密与终止
- **Redis**：Redis 协议代理，支持命令级路由
- **MongoDB**：MongoDB wire protocol 代理
- **PostgreSQL**：Postgres 协议感知代理

### HTTP 支持

Envoy 对 HTTP 提供一流的原生支持：

| 协议 | 支持状态 |
|------|---------|
| HTTP/1.1 | 完全支持 |
| HTTP/2 | 完全支持（一流支持） |
| HTTP/3 | Alpha（自 1.19.0 起） |

Envoy 能够在任意 HTTP 版本之间进行透明转换，例如：
- HTTP/1.1 客户端 → HTTP/2 后端
- HTTP/2 客户端 → HTTP/1.1 后端

### gRPC 支持

Envoy 对 gRPC 提供完整支持（gRPC 使用 HTTP/2 作为传输层），包括：
- gRPC 流式请求的代理
- gRPC-Web 到标准 gRPC 的转换
- gRPC 与 REST/JSON 之间的转码（transcoding）

> **推荐实践：** 在所有 Envoy 实例之间的服务对服务通信中使用 HTTP/2，以充分利用多路复用（multiplexing）和持久连接（persistent connections），从而减少延迟和资源消耗。

---

## 流量管理

### HTTP L7 路由（HTTP Routing）

Envoy 支持基于多种条件的精细化 HTTP 路由：

- **路径（path）**：按 URL 路径前缀或精确匹配路由
- **authority / Host**：按请求的 Host 头路由
- **Content-Type**：按内容类型路由
- **Runtime values**：基于运行时参数的动态路由（用于流量切分、A/B 测试）

### 弹性机制（Resilience Mechanisms）

| 机制 | 说明 |
|------|------|
| 自动重试（Automatic Retries） | 对失败请求自动重试，可配置重试条件与次数 |
| 熔断（Circuit Breaking） | 防止级联故障，限制待处理请求数和连接数 |
| 请求镜像（Request Shadowing） | 将流量镜像到影子集群，用于测试或流量录制 |
| 全局限流（Global Rate Limiting） | 通过外部限流服务控制全局请求速率 |
| 异常点检测（Outlier Detection） | 被动式健康检查，自动驱逐异常的上游主机 |

---

## 服务发现与动态配置

### xDS API

Envoy 提供了一套动态配置 API（统称 xDS），支持以下资源的动态更新，无需重启：

| xDS API | 说明 |
|---------|------|
| **LDS** (Listener Discovery Service) | 动态配置 Listeners（监听器） |
| **RDS** (Route Discovery Service) | 动态配置路由规则 |
| **CDS** (Cluster Discovery Service) | 动态配置上游集群 |
| **EDS** (Endpoint Discovery Service) | 动态配置集群中的主机端点 |
| **SDS** (Secret Discovery Service) | 动态配置 TLS 证书等敏感材料 |

### 降级策略

当动态配置不可用时，Envoy 支持两种降级方式：
1. **DNS 发现**：退回到基于 DNS 的服务发现
2. **静态配置文件**：完全使用静态配置启动，不依赖任何控制平面

---

## 健康检查

Envoy 支持对上游集群进行**主动健康检查（Active Health Checking）**。其工作方式为：

1. 定期向上游端点发送健康探测请求（HTTP、TCP、gRPC 等）
2. 将健康检查结果与服务发现数据相结合
3. 综合判断后决定哪些端点是有效的负载均衡目标

> **重要说明：** Envoy 官方建议将服务发现视为**最终一致性（eventually consistent）过程**，因此必须将其与主动健康检查配合使用，以确保流量不会被路由到不健康的实例。

---

## 可观测性（Observability）

### 统计指标（Statistics）

Envoy 为其所有子系统内置了丰富的统计指标，包括：
- 连接数、请求数、错误率
- 延迟分位数（P50/P95/P99）
- 上游/下游流量统计

支持输出到兼容 **statsd** 格式的多种 sink。

### 分布式追踪（Distributed Tracing）

Envoy 通过第三方 provider 支持分布式追踪，兼容主流追踪系统：
- Zipkin
- Jaeger
- Datadog
- OpenTelemetry

### 管理接口（Admin Interface）

Envoy 提供一个专用的管理端口（Administration Port），用于：
- 实时查看运行时统计信息
- 查看当前配置
- 执行运行时操作（如修改日志级别、手动触发健康检查等）

---

## 典型使用场景

### 1. Service Mesh Sidecar

这是 Envoy 最典型的使用场景。每个服务实例旁边都运行一个 Envoy 进程，所有服务间的通信都经过 Envoy 代理，形成一个**透明的通信网格（transparent communication mesh）**。

优势：
- 应用代码无需任何修改
- 统一的流量管理、安全和可观测性
- 故障隔离与弹性自动生效

### 2. 前端/边缘代理（Front / Edge Proxy）

Envoy 可以部署在网络边界，作为 API Gateway 或 Ingress 使用：
- **TLS 终止**：在边缘处理 HTTPS，后端使用 HTTP
- **HTTP 路由**：基于路径、Host 等条件路由到不同后端服务
- **统一可观测性**：在入口处收集所有外部请求的指标和追踪数据

### 3. 协议桥接（Protocol Bridging）

Envoy 能够在不同协议版本之间进行透明转换：
- HTTP/1.1 客户端 ↔ HTTP/2 后端
- gRPC 客户端 ↔ REST/JSON 后端
- 遗留系统与现代服务之间的协议适配

---

## 架构优势总结

| 特性 | 传统方案 | Envoy |
|------|---------|-------|
| 网络库升级 | 需修改各应用 | 独立升级，应用无感知 |
| 多语言支持 | 各语言维护各自库 | 统一 sidecar，语言无关 |
| 协议支持 | 应用内实现 | 代理层透明处理 |
| 可观测性 | 各应用自行埋点 | 代理层统一收集 |
| 故障处理 | 应用内逻辑 | 代理层自动重试/熔断 |

---

## 相关主题

- [Architecture Overview](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/arch_overview) — Envoy 整体架构概述
- [Listener Filters](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/listeners/listeners) — 监听器与过滤器链
- [HTTP Connection Management](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/http/http_connection_management) — HTTP 连接管理
- [HTTP Routing](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/http/http_routing) — HTTP 路由
- [Load Balancing](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancing) — 负载均衡
- [Circuit Breaking](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking) — 熔断机制
- [Outlier Detection](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/outlier) — 异常点检测
- [Health Checking](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/health_checking) — 健康检查
- [Dynamic Configuration (xDS)](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration) — xDS 动态配置 API
- [TLS](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/security/ssl) — TLS/SSL 支持
- [gRPC](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/other_protocols/grpc) — gRPC 支持
- [Tracing](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/tracing) — 分布式追踪
- [Statistics](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/statistics) — 统计指标
- [Admin Interface](https://www.envoyproxy.io/docs/envoy/latest/operations/admin) — 管理接口
