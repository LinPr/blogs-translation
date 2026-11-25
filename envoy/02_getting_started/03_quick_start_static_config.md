# Quick Start - Static Configuration

Envoy 支持两种配置模式：**静态配置（Static Configuration）** 和 **动态配置（Dynamic Configuration）**。静态配置是最简单的起点，所有资源（listeners、clusters 等）都在启动时通过配置文件一次性加载，运行期间不会改变。本文档详细介绍如何使用 `static_resources` 构建一个完整的 Envoy 静态配置，并通过一个将请求代理到 `www.envoyproxy.io` 的完整示例说明各关键部分的作用。

---

## 静态配置概述

在 Envoy 的 Bootstrap 配置中，`static_resources` 是存放所有静态资源定义的根键。与动态配置（通过 xDS 控制平面在运行时推送）不同，静态配置中的所有资源在 Envoy 进程启动时即被完全加载，之后不再动态更新。

**适用场景：**
- 开发和测试环境，拓扑简单且变化不频繁
- 不需要服务发现的小型部署
- 作为学习 Envoy 配置结构的入门方式

**核心结构：**

```yaml
static_resources:
  listeners:
    # 一个或多个 listener 定义
  clusters:
    # 一个或多个 cluster 定义
```

`static_resources` 下包含两个最重要的子键：
- `listeners`：定义 Envoy 监听哪些端口/地址，以及如何处理入站连接
- `clusters`：定义 Envoy 可以将流量转发到的上游服务端点

---

## listeners（监听器）

`listeners` 定义了 Envoy 如何接收并处理入站流量。每个 listener 绑定到一个网络地址和端口，并通过 **filter chain（过滤器链）** 对流量进行处理。

### 核心概念

| 概念 | 说明 |
|------|------|
| `address` | listener 绑定的 IP 地址和端口 |
| `filter_chains` | 匹配条件 + 一组网络过滤器，决定如何处理连接 |
| `HttpConnectionManager` | 最常用的 L7 网络过滤器，解析 HTTP 并支持路由、访问日志、HTTP 过滤器链 |
| `route_config` | 定义 HTTP 路由规则（虚拟主机、路由匹配、目标 cluster） |
| `http_filters` | HTTP 层过滤器，如 `router`（必须为最后一个，负责实际转发） |
| `access_log` | 访问日志配置，示例中将日志输出到 stdout |

### 完整 listener 配置示例

```yaml
  listeners:
  - name: listener_0
    address:
      socket_address:
        address: 0.0.0.0
        port_value: 10000
    filter_chains:
    - filters:
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
          stat_prefix: ingress_http
          access_log:
          - name: envoy.access_loggers.stdout
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.access_loggers.stream.v3.StdoutAccessLog
          http_filters:
          - name: envoy.filters.http.router
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
          route_config:
            name: local_route
            virtual_hosts:
            - name: local_service
              domains: ["*"]
              routes:
              - match:
                  prefix: "/"
                route:
                  host_rewrite_literal: www.envoyproxy.io
                  cluster: service_envoyproxy_io
```

### 配置解析

**监听地址：**
- `address: 0.0.0.0` — 监听所有网络接口
- `port_value: 10000` — 监听 10000 端口

**HttpConnectionManager 关键字段：**
- `stat_prefix: ingress_http` — 为该 HCM 实例生成统计指标时使用的前缀名称，用于在 admin 界面区分不同的 listener
- `access_log` — 配置访问日志，此处使用 `envoy.access_loggers.stdout` 将日志写到标准输出，便于容器化部署时通过 `docker logs` 查看

**路由配置（route_config）：**
- `domains: ["*"]` — 匹配所有 Host 头，接受任意域名的请求
- `match.prefix: "/"` — 匹配所有路径（前缀为 `/`）
- `host_rewrite_literal: www.envoyproxy.io` — 在将请求转发给上游时，将 HTTP `Host` 请求头重写为 `www.envoyproxy.io`。这是必要的，因为上游服务（如本例的 `www.envoyproxy.io`）通常通过 `Host` 头来路由请求，如果不重写，上游会收到客户端原始的 Host 值（如 `localhost:10000`），可能导致请求被拒绝或返回错误
- `cluster: service_envoyproxy_io` — 将匹配的请求转发到名为 `service_envoyproxy_io` 的 cluster

**http_filters：**
- `envoy.filters.http.router` 是 HTTP 过滤器链中的**终止过滤器**，必须放在最后，负责根据 `route_config` 将请求路由到目标 cluster

---

## clusters（集群）

`clusters` 定义了 Envoy 可以将流量转发到的上游服务。每个 cluster 包含端点（endpoints）信息、服务发现类型、负载均衡策略，以及可选的 TLS 传输配置。

### 核心概念

| 概念 | 说明 |
|------|------|
| `type` | 服务发现类型，常见值：`STATIC`、`LOGICAL_DNS`、`STRICT_DNS`、`EDS` |
| `dns_lookup_family` | DNS 查询地址族：`V4_ONLY`（IPv4）、`V6_ONLY`（IPv6）、`AUTO` |
| `load_assignment` | 定义端点列表（当 `type` 为 `STATIC` 或 `DNS` 时使用） |
| `transport_socket` | 传输层安全配置，用于配置上游 TLS（mTLS、SNI 等） |
| `UpstreamTlsContext` | 上游 TLS 上下文，`sni` 字段用于 TLS SNI 扩展 |

### 完整 cluster 配置示例

```yaml
  clusters:
  - name: service_envoyproxy_io
    type: LOGICAL_DNS
    # Comment out the following line to test on v6 networks
    dns_lookup_family: V4_ONLY
    load_assignment:
      cluster_name: service_envoyproxy_io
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

### 配置解析

**服务发现类型 `LOGICAL_DNS`：**
- Envoy 在建立新连接时解析 DNS，但**不**像 `STRICT_DNS` 那样将所有 DNS 返回的 IP 都加入负载均衡池
- `LOGICAL_DNS` 只取 DNS 返回的第一个 IP 地址用于建立连接，适合代理具有单一逻辑地址的外部服务（如公共 API）
- 对比 `STATIC`：`STATIC` 类型要求直接写死 IP 地址，不做 DNS 解析

**DNS 查询地址族：**
- `dns_lookup_family: V4_ONLY` — 强制只解析 IPv4 地址
- 如需在 IPv6 网络中测试，注释掉此行，Envoy 将使用默认的 `AUTO` 模式（优先 IPv6）

**端点配置（load_assignment）：**
- `cluster_name` 需与父级 `name` 保持一致
- `address: www.envoyproxy.io` + `port_value: 443` — 定义上游服务的地址和端口（HTTPS 默认端口 443）

**上游 TLS（transport_socket）：**
- 通过 `envoy.transport_sockets.tls` 启用上游 TLS，Envoy 与上游之间的连接将通过 TLS 加密
- `sni: www.envoyproxy.io` — 设置 TLS SNI（Server Name Indication）扩展，告诉上游服务器使用哪个证书。这在上游服务器托管多个 HTTPS 域名（虚拟主机）时尤为重要，没有正确的 SNI 值可能导致 TLS 握手失败

> **注意：** 此示例中未配置 `validation_context`（上游证书验证），这意味着 Envoy 不会验证上游服务器的 TLS 证书。在生产环境中，应配置 `validation_context` 来验证上游证书，防止中间人攻击。

---

## 完整的 envoy-demo.yaml

将以上所有部分组合在一起，即为完整的静态配置文件 `envoy-demo.yaml`，也是 Envoy 官方 Docker 镜像所附带的默认配置：

```yaml
static_resources:

  listeners:
  - name: listener_0
    address:
      socket_address:
        address: 0.0.0.0
        port_value: 10000
    filter_chains:
    - filters:
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
          stat_prefix: ingress_http
          access_log:
          - name: envoy.access_loggers.stdout
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.access_loggers.stream.v3.StdoutAccessLog
          http_filters:
          - name: envoy.filters.http.router
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
          route_config:
            name: local_route
            virtual_hosts:
            - name: local_service
              domains: ["*"]
              routes:
              - match:
                  prefix: "/"
                route:
                  host_rewrite_literal: www.envoyproxy.io
                  cluster: service_envoyproxy_io

  clusters:
  - name: service_envoyproxy_io
    type: LOGICAL_DNS
    # Comment out the following line to test on v6 networks
    dns_lookup_family: V4_ONLY
    load_assignment:
      cluster_name: service_envoyproxy_io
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

---

## admin（管理接口，可选）

除 `static_resources` 之外，还可以在同一个 Bootstrap 配置文件中添加 `admin` 部分，用于暴露 Envoy 的监控和统计接口。`admin` 不是基本运行所必需的，但在调试和运维中非常有用。

```yaml
admin:
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 9901
```

通过访问 `http://localhost:9901` 可以查看：
- 实时统计指标（`/stats`）
- 当前配置快照（`/config_dump`）
- 健康检查状态（`/healthcheck`）
- 集群信息（`/clusters`）

> **安全警告：** `admin` 接口拥有对 Envoy 的完全管理权限（包括修改配置、关闭进程），**不应暴露在公网**。生产环境中应将其绑定到 `127.0.0.1` 或通过网络策略限制访问。

---

## 静态配置 vs 动态配置

| 特性 | 静态配置 | 动态配置（xDS） |
|------|----------|----------------|
| 配置来源 | 启动时读取文件 | 运行时从控制平面（如 Istio、go-control-plane）推送 |
| 变更方式 | 需重启 Envoy 进程 | 无需重启，热更新 |
| 适用规模 | 小型、拓扑固定的部署 | 大规模、动态的服务网格 |
| 复杂度 | 低，配置直观 | 高，需要运行控制平面 |
| 服务发现 | 手动维护端点列表 | 自动发现和注册 |

静态配置是理解 Envoy 工作原理的最佳起点，掌握 `listeners` 和 `clusters` 的结构后，迁移到动态配置（通过 `dynamic_resources` 和 xDS API）会更加自然。

---

## 关键设计决策说明

**为什么使用 `typed_config` 和 `@type` 字段？**

Envoy 的配置采用 **Protobuf Any** 类型来支持插件扩展。`@type` 字段包含完整的 Protobuf 类型 URL，使 Envoy 能够在运行时动态识别并反序列化具体的配置类型。这种设计让 Envoy 可以在不修改核心代码的情况下支持任意扩展（过滤器、传输套接字、访问日志等）。

**为什么 router filter 必须放在最后？**

`envoy.filters.http.router` 是 HTTP 过滤器链的"终止器"，它负责根据路由配置将请求实际发送出去。放在最后确保所有其他过滤器（认证、限流、日志等）都先完成处理，最终由 router 执行转发动作。

**为什么需要 `host_rewrite_literal`？**

HTTP/1.1 规范要求 `Host` 头携带目标服务器的主机名。当 Envoy 接收到客户端请求时，`Host` 可能是 `localhost:10000`，而上游服务器 `www.envoyproxy.io` 需要正确的 `Host` 头才能响应。`host_rewrite_literal` 确保上游收到期望的主机名。

---

## 最佳实践

1. **`stat_prefix` 要有意义** — 为每个 HCM 实例设置描述性的 `stat_prefix`，便于在 admin 接口中区分来自不同 listener 的统计指标
2. **生产环境启用 TLS 验证** — 配置 `validation_context` 对上游证书进行验证，避免使用未验证的 TLS 连接
3. **IPv6 兼容** — 默认使用 `V4_ONLY` 可能在纯 IPv6 环境中失败，按需调整 `dns_lookup_family`
4. **admin 接口安全** — 绑定到 loopback 地址（`127.0.0.1`），不对外暴露
5. **访问日志** — 开发阶段使用 stdout 日志，生产环境考虑使用文件日志或结构化日志格式（JSON），便于日志系统采集

---

## 相关主题

- [Quick Start - Run Envoy](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/run-envoy) — 如何启动 Envoy 并验证配置
- [Quick Start - Dynamic Configuration (Filesystem)](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/configuration-dynamic-filesystem) — 从文件系统动态加载配置
- [Quick Start - Dynamic Configuration (Control Plane)](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/configuration-dynamic-control-plane) — 通过 xDS 控制平面动态管理配置
- [Bootstrap Configuration](https://www.envoyproxy.io/docs/envoy/latest/operations/configuration) — Envoy Bootstrap 配置全貌
- [Listener Configuration](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listeners) — listener 完整配置参考
- [Cluster Configuration](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cluster) — cluster 完整配置参考
- [HttpConnectionManager](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man) — HTTP 连接管理器配置参考
- [Admin Interface](https://www.envoyproxy.io/docs/envoy/latest/operations/admin) — Envoy 管理接口文档
- [Transport Socket TLS](https://www.envoyproxy.io/docs/envoy/latest/configuration/security/secret) — TLS 传输套接字配置参考
