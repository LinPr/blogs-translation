# Deployment Types

Envoy 支持多种部署模式，适应从简单的服务内部通信到复杂的全球分布式流量管理等不同场景。本文介绍三种核心部署类型：**Service-to-Service（服务间代理）**、**Front Proxy（前端代理）** 和 **Double Proxy（双层代理）**。这三种模式可以单独使用，也可以组合叠加，构成完整的网络代理体系。

---

## Service-to-Service 部署

### 概述

Service-to-Service 是最基础的 Envoy 部署模式，将 Envoy 作为服务化架构（SOA / microservices）中的内部通信总线。每个服务实例旁边都运行一个 Envoy sidecar，所有进出服务的流量均通过本地 Envoy 进行代理，业务代码完全不感知网络拓扑。

### 三种 Listener 类型

#### 1. Egress Listener（出站 — 调用其他服务）

应用程序将所有对其他服务的调用路由到一个本地固定端口（例如 `localhost:9001`）。Envoy 通过 HTTP `host` 头或 HTTP/2 `:authority` 伪头字段来判断目标 cluster，然后自动完成服务发现、负载均衡和限流操作。

**设计意义：** 服务代码无需了解任何网络拓扑或部署环境信息，只需知道本地 Envoy 的地址即可。当拓扑变化（扩缩容、迁移机房）时，业务代码无需修改。

#### 2. Ingress Listener（入站 — 接收来自其他 Envoy 的请求）

远端 Envoy 通过固定端口（例如 `servicename:9211`）连接到本服务的 Envoy。本地 Envoy 接收后，将流量转发到对应的本地服务端口。

关键特性：
- 支持多端口，可处理混合的 HTTP 和 gRPC 工作负载
- Envoy 在此层处理请求缓冲（buffering）和熔断（circuit breaking）
- 提供统一的可观测性入口，便于采集 metrics 和 tracing

#### 3. External Service Egress Listener（出站 — 调用外部依赖，可选）

对于每一个外部服务（如 DynamoDB、S3 等第三方 API），单独分配一个本地端口（例如 `localhost:9250` → DynamoDB）。

**为什么不复用通用 egress？**
某些外部服务的 SDK 不支持通过 `host` 头进行路由，因此需要用独立端口来区分目标。官方建议对所有外部依赖统一使用本地端口路由策略，避免混用两种方式带来的运维复杂性。

### 关键设计决策

| 决策 | 说明 |
|------|------|
| **Envoy 实例间默认使用 HTTP/2** | 无论应用层使用的是 HTTP/1.1 还是 gRPC，Envoy 之间始终优先使用 HTTP/2 进行通信，利用多路复用（multiplexing）和持久连接提升性能，并通过显式 RST 信令减少连接异常带来的等待 |
| **推荐使用外部 Discovery Service** | 所有 cluster 的成员信息通过外部发现服务（EDS/CDS）下发，让 Envoy 获得最丰富的负载均衡数据和统计信息 |
| **应用与基础设施解耦** | 应用代码只需知道本地 Envoy 地址，完全不依赖部署拓扑细节 |

### 架构示意

```
[Service A]
    |
    | (localhost:9001 — egress, 调用其他服务)
    v
[Envoy Sidecar A] ─── HTTP/2 ──→ [Envoy Sidecar B] (serviceb:9211 — ingress)
    ↑                                       |
    | (localhost:9250 — external egress)    v
    |                               [Service B] (localhost:8080)
[DynamoDB]
```

---

## Front Proxy 部署

### 概述

Front Proxy 是在 Service-to-Service 拓扑的基础上，在入口处额外增加一层 HTTP L7 反向代理集群。这一层负责处理来自外部（互联网或其他系统）的流量，是整个服务网格的边缘入口。

### 核心能力

- **TLS 终止（TLS Termination）**：在边缘统一处理 TLS 握手，后端服务间可以使用明文或内部 mTLS
- **多协议支持**：同时支持 HTTP/1.1、HTTP/2 和 HTTP/3
- **HTTP L7 完整路由**：基于路径、头部、方法等进行精细化路由决策

### 关键设计洞察：运维一致性（Operational Uniformity）

Front Proxy 最重要的设计理念是 **它与 sidecar Envoy 的行为完全一致**。Front Envoy 主机通过标准的 ingress 端口连接后端服务，并通过同一套发现服务（Discovery Service）查找主机信息。

> "Front proxy hosts connect to backend services via the standard ingress port and use the discovery service for host lookup. This means they are operated in the same way and emit the same statistics as any other Envoy host — the only distinction is they run without a collocated service."

**为什么这很重要？**
- Front Proxy 不是一个"特殊"组件，运维和监控体系完全统一
- 同样的 metrics、同样的 tracing、同样的告警规则，无需为边缘流量单独建设观测体系
- 降低了运维复杂度，工程师只需掌握一套 Envoy 操作范式

### 与 Service-to-Service 的关系

```
外部流量
    |
    v
[Front Envoy Cluster]   ← 无 collocated service，仅做代理
    |
    | HTTP/2 (via ingress port + discovery)
    v
[Envoy Sidecar + Service A]
[Envoy Sidecar + Service B]
[Envoy Sidecar + Service C]
```

Front Proxy 是走向更高级的 **Double Proxy** 部署的基础步骤。

---

## Double Proxy 部署

### 概述

Double Proxy（双层代理）是在 Front Proxy 基础上进一步演进的模式，在全球不同地理位置额外部署一层区域性的 Envoy 代理（Regional Front Proxy），将 TLS 终止和客户端连接的处理移到距离用户最近的节点完成。

### 核心问题：跨地域连接的性能损耗

当用户（客户端）与主数据中心在地理上相距较远时，常规部署存在以下开销：
1. **TLS 握手的多次往返（RTT）**：TLS 1.2 需要 2-RTT，TLS 1.3 需要 1-RTT，这些 RTT 全部跨洲际网络完成，延迟极高
2. **TCP 慢启动（Slow Start）**：每次新建 TCP 连接，拥塞窗口从小值开始缓慢增长
3. **丢包风险**：长距离网络路径经过更多节点，丢包概率更高，影响吞吐

### Double Proxy 的解决方案

**在用户附近终止连接**，将跨地域的长链路转变为两段：
- 段一（用户 → 区域 Front Proxy）：短距离，低延迟，TLS 握手快
- 段二（区域 Front Proxy → 主数据中心 Front Proxy）：使用 **持久化的 HTTP/2 或 HTTP/3 连接**，连接复用，无需每次重建

```
[User / Client]
      |
      | 短距离，低 RTT，TLS 握手快
      v
[Regional Front Proxy]  ← 地理上靠近用户
      |
      | 持久化 HTTP/2 / HTTP/3 连接（multiplexed，跨数据中心）
      v
[Main DC Front Proxy]   ← 主数据中心
      |
      v
[Service Mesh / Sidecar Envoys]
```

### 信任与认证机制

区域 Front Proxy 与主数据中心 Front Proxy 之间通过 **TLS 双向认证（mutual TLS）加证书固定（pinned certificates）** 建立互信。

这种信任关系的实际意义：
- 主数据中心的 Proxy 可以信任来自区域 Proxy 的请求元数据，例如 `x-forwarded-for` 头（该头在普通场景下不可信，因为任何人都可以伪造）
- 基于 mTLS + 证书固定，双方身份得到强验证，无法被中间人伪造
- 从而实现正确的客户端 IP 传递、访问控制等安全功能

### 性能收益总结

| 优化点 | 说明 |
|--------|------|
| **TLS 握手 RTT 缩短** | 握手发生在用户附近的区域节点，不跨越洲际网络 |
| **TCP 拥塞窗口更快扩展** | 短距离连接丢包率低，cwnd 增长更快，吞吐更高 |
| **减少丢包风险** | 用户到区域节点的路径短，不经过复杂的跨洲际路由 |
| **持久连接复用** | 区域节点到主 DC 之间维持长连接，避免重复建连开销 |

### 代价与权衡

Double Proxy 以**更高的基础设施复杂度**换取边缘性能提升：
- 需要在多个地理区域部署和维护 Envoy 集群
- 需要管理跨区域的 mTLS 证书（pinned certificates）
- 增加了排查问题时的调用链层数

这种模式特别适合：用户地理位置分散，且主数据中心集中在单一或少数地域的场景。

### 配置示例

Envoy 源代码发布包中附带了 double proxy 的示例配置文件，可通过官方 sandboxes 文档获取完整的可运行示例。

---

## 部署模式对比

| 特性 | Service-to-Service | Front Proxy | Double Proxy |
|------|--------------------|-------------|--------------|
| **应用场景** | 服务间内部通信 | 外部流量入口 | 跨地域边缘加速 |
| **TLS 终止位置** | 可选（服务间 mTLS） | 边缘单点 | 靠近用户的区域节点 |
| **主要收益** | 解耦、可观测性 | 统一入口、L7 路由 | 低延迟、高吞吐 |
| **复杂度** | 低 | 中 | 高 |
| **适合规模** | 任意 | 中大型 | 全球分布式 |
| **核心协议** | HTTP/2（Envoy 间） | HTTP/1.1 + HTTP/2 + HTTP/3 | HTTP/2 或 HTTP/3（跨 DC）|

---

## 最佳实践与注意事项

1. **外部服务使用独立端口路由**：对于不支持 `host` 头路由的外部 SDK，务必使用独立本地端口，不要混用两种路由策略。

2. **统一 Discovery Service**：无论哪种部署模式，都应使用外部发现服务（xDS）管理 cluster 成员，避免静态配置在动态环境下的维护困难。

3. **Front Proxy 不特殊化**：保持 Front Proxy 与 sidecar Envoy 的配置和运维方式一致，享受统一观测体系的红利。

4. **Double Proxy 的证书管理**：区域 Front Proxy 的 pinned certificates 需要建立严格的轮换和分发机制，证书泄露会直接破坏跨区域信任链。

5. **逐步演进**：建议按照 Service-to-Service → Front Proxy → Double Proxy 的顺序逐步引入，每一步都在前一步稳定运行后再扩展，避免一次性引入过多复杂性。

---

## 相关主题

- [Envoy Sandboxes — Front Proxy 示例配置](https://www.envoyproxy.io/docs/envoy/latest/start/sandboxes/front_proxy)
- [Envoy Sandboxes — Double Proxy 示例配置](https://www.envoyproxy.io/docs/envoy/latest/start/sandboxes/double-proxy)
- [Service Discovery（服务发现）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/service_discovery)
- [Load Balancing（负载均衡）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/overview)
- [TLS（传输层安全）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/security/ssl)
- [HTTP/2（协议支持）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/http/http_connection_management)
- [Circuit Breaking（熔断）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking)
- [xDS API（动态配置协议）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration)
- [Observability（可观测性）](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/observability/statistics)
