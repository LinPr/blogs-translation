# Quick Start - Dynamic Configuration

Envoy 支持两种动态配置模式：**基于文件系统（Filesystem-based xDS）** 和 **基于控制平面（Control Plane xDS）**。与静态配置不同，动态配置允许在 Envoy 运行时无缝更新 Listener、Cluster 等资源，无需重启进程。本文综合官方 Quick Start 文档中的两个动态配置章节，系统介绍其核心概念、配置结构、工作机制及最佳实践。

---

## 动态配置概述

静态配置将所有 Listener 和 Cluster 信息写死在 bootstrap 文件中，每次变更都必须重启 Envoy。动态配置通过 **xDS（Discovery Service）协议** 解决了这个问题：Envoy 在运行时向外部数据源（文件或控制平面）订阅资源，当数据源发生变化时，Envoy 自动应用新配置，流量不中断。

xDS 是一族 API 的统称，常用的子协议包括：

- **LDS（Listener Discovery Service）**：动态发现 Listener 配置
- **CDS（Cluster Discovery Service）**：动态发现 Cluster 配置
- **RDS（Route Discovery Service）**：动态发现路由配置
- **EDS（Endpoint Discovery Service）**：动态发现后端端点
- **ADS（Aggregated Discovery Service）**：将多个 xDS 流聚合为单一 gRPC 流，减少竞态条件

---

## 方式一：基于文件系统的动态配置

### 工作原理

文件系统动态配置是最简单的动态配置方式。Envoy 监视指定路径上的配置文件，当文件被**原子替换（atomic replacement）**时，自动热加载新配置。

> **重要**：Envoy 只在文件被**替换**（atomic move，即 `mv` 或符号链接交换）时触发重载，**不**监听文件的原地修改（in-place edit）。这一设计保证了配置读取的原子性与一致性——Envoy 永远不会读取到写了一半的配置文件。

这种方式的典型使用场景：
- 本地开发和测试
- 配置由本地 agent（如 Consul Template、Helm 渲染脚本）生成并写入文件
- 不需要集中式控制平面的小规模部署

---

### Bootstrap 配置

启动 Envoy 所需的最小 bootstrap 文件结构包含三个核心节：`node`、`dynamic_resources` 和可选的 `admin`。

```yaml
# envoy-dynamic-filesystem-demo.yaml

node:
  cluster: test-cluster
  id: test-id

dynamic_resources:
  cds_config:
    path: /var/lib/envoy/cds.yaml
  lds_config:
    path: /var/lib/envoy/lds.yaml
```

- `node.cluster` 和 `node.id` 唯一标识该 Envoy 实例，在多实例部署或需要控制平面区分代理时尤为重要。
- `dynamic_resources.cds_config.path` 指定 CDS 文件路径，Envoy 从此文件读取 Cluster 定义。
- `dynamic_resources.lds_config.path` 指定 LDS 文件路径，Envoy 从此文件读取 Listener 定义。

---

### LDS 配置文件（Listener）

```yaml
# envoy-dynamic-lds-demo.yaml

resources:
- "@type": type.googleapis.com/envoy.config.listener.v3.Listener
  name: listener_0
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 10000
  filter_chains:
  - filters:
    - name: envoy.http_connection_manager
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
        stat_prefix: ingress_http
        http_filters:
        - name: envoy.router
          typed_config:
            "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
        route_config:
          name: local_route
          virtual_hosts:
          - name: local_service
            domains:
            - "*"
            routes:
            - match:
                prefix: "/"
              route:
                host_rewrite_literal: www.envoyproxy.io
                cluster: example_proxy_cluster
```

**关键点解析：**
- `"@type"` 字段使用 protobuf 全限定类型名，是 xDS v3 API 的要求，用于反序列化时的类型识别。
- `stat_prefix: ingress_http` 为该 HttpConnectionManager 生成的 metrics 添加前缀，便于监控区分。
- `host_rewrite_literal: www.envoyproxy.io` 在转发请求时重写 Host 头，常用于代理到外部服务。
- `cluster: example_proxy_cluster` 引用 CDS 文件中定义的 Cluster 名称，实现 Listener 与 Cluster 的解耦。

---

### CDS 配置文件（Cluster）

```yaml
# envoy-dynamic-cds-demo.yaml

resources:
- "@type": type.googleapis.com/envoy.config.cluster.v3.Cluster
  name: example_proxy_cluster
  type: STRICT_DNS
  typed_extension_protocol_options:
    envoy.extensions.upstreams.http.v3.HttpProtocolOptions:
      "@type": type.googleapis.com/envoy.extensions.upstreams.http.v3.HttpProtocolOptions
      explicit_http_config:
        http2_protocol_options: {}
  load_assignment:
    cluster_name: example_proxy_cluster
    endpoints:
    - lb_endpoints:
      - endpoint:
          address:
            socket_address:
              address: www.envoyproxy.io
              port_value: 443
  transport_socket:
    name: envoy.transport_sockets.tls
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
      sni: www.envoyproxy.io
```

**关键点解析：**
- `type: STRICT_DNS`：Envoy 持续解析目标 hostname，DNS 变更后自动更新后端 IP，适合动态 IP 的外部服务。
- `http2_protocol_options: {}`：显式启用 HTTP/2，空对象表示使用默认 HTTP/2 参数。Envoy 默认不强制 HTTP/2，需要显式声明。
- `transport_socket` + `UpstreamTlsContext`：配置上游 TLS，`sni` 用于 TLS SNI 握手，确保访问正确的虚拟主机。

---

## 方式二：基于控制平面的动态配置

### 工作原理

控制平面模式通过 **gRPC + ADS** 将配置集中管理。Envoy 启动后连接到控制平面，订阅所需的资源类型（LDS、CDS 等）。控制平面根据 `node` 信息识别代理实例，并推送对应的配置。当配置变更时，控制平面主动推送更新，Envoy 在线热加载。

**选择控制平面的原因：**
- 大规模集群中统一管理数百/数千个 Envoy 实例
- 需要基于服务发现（Service Registry）自动生成配置
- 需要流量策略（熔断、重试、灰度发布）的集中管控

### 兼容的控制平面实现

官方文档列出了以下选项：

| 控制平面 | 特点 |
|---|---|
| **Envoy Gateway** | Envoy 项目官方出品，实现了 Kubernetes Gateway API |
| **Istio** | 最流行的服务网格，内置 Envoy 作为数据面 |
| 社区/厂商实现 | 见 Envoy 社区页面 |
| **Go Control Plane** | 官方参考实现库，适合自定义开发 |

---

### Bootstrap 配置

控制平面模式的 bootstrap 需要 `node`、`dynamic_resources` 和 `static_resources` 三个核心节：

**`node` — 代理身份标识**

```yaml
node:
  cluster: test-cluster
  id: test-id
```

控制平面通过 `cluster` 和 `id` 区分不同的 Envoy 实例，并据此下发对应的配置。

**`dynamic_resources` — 声明动态资源来源**

```yaml
dynamic_resources:
  ads_config:
    api_type: GRPC
    grpc_services:
    - envoy_grpc:
        cluster_name: xds_cluster
  cds_config:
    ads: {}
  lds_config:
    ads: {}
```

- `api_type: GRPC`：使用 gRPC 流式传输，支持服务端推送（server push），避免轮询带来的延迟。
- `grpc_services.envoy_grpc.cluster_name: xds_cluster`：指定承载 ADS 连接的 Cluster 名称（在 `static_resources` 中定义）。
- `cds_config: ads: {}` 和 `lds_config: ads: {}`：将 CDS 和 LDS 都委托给 ADS，由 ADS 统一调度，避免多流之间的竞态条件（race condition）。

**`static_resources` — 定义 xDS Cluster**

```yaml
static_resources:
  clusters:
  - type: STRICT_DNS
    typed_extension_protocol_options:
      envoy.extensions.upstreams.http.v3.HttpProtocolOptions:
        "@type": type.googleapis.com/envoy.extensions.upstreams.http.v3.HttpProtocolOptions
        explicit_http_config:
          http2_protocol_options: {}
    name: xds_cluster
    load_assignment:
      cluster_name: xds_cluster
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address:
                address: my-control-plane
                port_value: 18000
```

- 控制平面的 Cluster 必须放在 `static_resources` 中，因为 Envoy 启动时需要立即连接控制平面，此时还没有动态配置。这是一个"先有鸡还是先有蛋"的问题，静态定义是唯一出路。
- `address: my-control-plane` 替换为实际控制平面地址（DNS 名称或 IP）。
- `port_value: 18000` 是 Go Control Plane 的默认 gRPC 端口，根据实际情况调整。
- **gRPC 必须使用 HTTP/2**：`http2_protocol_options: {}` 显式启用，否则 gRPC 连接无法建立。
- `type: STRICT_DNS`：控制平面地址通常是 DNS 名称，STRICT_DNS 支持动态解析，适合容器化部署中 IP 变化的场景。

---

## Admin 接口（可选但推荐）

两种动态配置模式都可以添加 `admin` 节，提供运行时监控和调试能力：

```yaml
admin:
  address:
    socket_address:
      address: 127.0.0.1
      port_value: 9901
```

通过 Admin API 可以：
- 查看当前生效的 Listener 和 Cluster 配置（`/config_dump`）
- 查看 metrics 和统计数据（`/stats`）
- 动态修改日志级别（`/logging`）
- 健康检查（`/healthcheck`）

> **安全警告**：Admin 接口应绑定到 `127.0.0.1` 而非 `0.0.0.0`，避免暴露到外部网络，因为它包含修改 Envoy 行为的敏感操作。

---

## 两种动态配置方式对比

| 维度 | 文件系统方式 | 控制平面方式 |
|---|---|---|
| 复杂度 | 低，无需额外组件 | 高，需要部署和维护控制平面 |
| 实时性 | 依赖文件替换触发 | gRPC 推送，近实时 |
| 规模 | 适合单机或小规模 | 适合大规模集群 |
| 配置来源 | 本地文件（脚本生成） | 控制平面（服务发现集成） |
| 原子性保证 | 依赖 OS atomic move | xDS 协议内置版本管理 |
| 典型场景 | 本地开发、简单代理 | Kubernetes 服务网格 |

---

## 关键设计原则与最佳实践

1. **原子替换文件**：文件系统模式下，始终使用 `mv`（atomic move）或符号链接交换替换配置文件，绝不原地编辑（`sed -i`、`echo >` 等），否则 Envoy 可能读取到不完整的配置。

2. **使用 ADS 聚合 xDS**：控制平面模式下，将 LDS 和 CDS 都配置为 `ads: {}`，由 ADS 统一下发。这样可以保证 Listener 引用的 Cluster 在 Listener 生效前已经就绪，避免配置依赖顺序问题。

3. **node 身份唯一性**：`node.cluster` 和 `node.id` 的组合应在整个部署中唯一，便于控制平面和日志系统追踪特定实例。

4. **xds_cluster 必须是静态资源**：控制平面的连接信息只能放在 `static_resources` 中，动态资源依赖控制平面连接，形成循环依赖，因此 bootstrap 阶段必须静态提供。

5. **显式声明 HTTP/2**：gRPC 依赖 HTTP/2，Envoy 对上游连接不自动升级协议，必须通过 `http2_protocol_options: {}` 显式启用，否则 ADS 连接会静默失败。

---

## 相关主题

- [Envoy 静态配置 Quick Start](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/configuration-static)
- [xDS REST and gRPC 协议参考](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol)
- [LDS（Listener Discovery Service）API](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/lds)
- [CDS（Cluster Discovery Service）API](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cds)
- [Go Control Plane 参考实现](https://github.com/envoyproxy/go-control-plane)
- [Envoy Gateway 项目](https://gateway.envoyproxy.io/)
- [Istio 服务网格](https://istio.io/)
- [Admin 接口参考](https://www.envoyproxy.io/docs/envoy/latest/operations/admin)
- [Runtime 配置（符号链接原子替换详解）](https://www.envoyproxy.io/docs/envoy/latest/configuration/operations/runtime)
