# Architecture - Listeners

Envoy 的 Listener（监听器）是其网络代理架构的核心组件，负责接收来自下游客户端的连接请求。每个 Envoy 进程可以配置任意数量的 Listener，每个 Listener 独立监听一个网络端口，并通过可插拔的 Filter Chain（过滤器链）机制对连接和流量进行处理。Listener 支持 TCP 和 UDP 两种协议，并可通过 Listener Discovery Service（LDS）动态下发配置，是 Envoy 实现灵活流量治理的基础。

---

## 设计理念与核心原则

Envoy 的官方推荐部署方式是每台机器运行一个 Envoy 进程，这样做有两个主要优势：

1. **统一统计（Unified Statistics）**：所有流量数据汇聚到单个进程，便于监控与分析。
2. **运维简化（Simplified Operations）**：减少进程数量，降低配置复杂性。

尽管如此，Envoy 本身支持在单个进程内配置多个 Listener，以满足多端口、多协议的复杂场景需求。

---

## TCP Listener

### 基本工作原理

TCP Listener 是最常见的 Listener 类型，其处理流程如下：

1. 新的 TCP 连接到达 Listener 所监听的端口
2. Envoy 根据 `filter_chain_match` 规则选择最匹配的 Filter Chain
3. 为该连接实例化一个专属的 Filter 栈（Filter Stack）
4. 该连接后续的所有事件均通过这个 Filter 栈进行处理

这种"每连接独立 Filter 栈"的设计保证了连接间的状态隔离，同时允许 Filter 在连接生命周期内维护本地状态。

### Filter Chain 选择机制

每个 TCP Listener 可以配置多个 `FilterChain`，并可设置一个可选的默认 FilterChain。匹配规则遵循"最具体优先"原则：

- 匹配规则由 `filter_chain_match` 字段定义，可基于目标 IP、端口、SNI、ALPN 等元数据进行匹配
- 若多条规则都匹配，选择最具体（条件最多）的那条
- 若没有任何规则匹配且未配置默认 FilterChain，**连接将被直接关闭**

> **重要提示**：务必配置一个兜底的默认 FilterChain，避免因规则漏配导致合法连接被意外拒绝。

### Listener Filters（监听器过滤器）

Listener Filter 运行在 Network Filter **之前**，在连接刚被接受（accepted）但尚未进入 Filter Chain 处理时执行。其主要职责是：

- 读取或修改连接的元数据（如 TLS SNI、原始目标地址）
- 将这些元数据提供给后续的 Network Filter 或集群选择逻辑使用
- 可以**暂停（stop）**和**恢复（resume）**迭代，适用于需要调用外部服务（如限流服务）的场景

Listener Filter 的设计使得系统集成可以在不修改 Envoy 核心代码的情况下完成，体现了 Envoy 的扩展性理念。

### 常见使用场景

通过 TCP Listener 的 Filter Chain 架构，可以实现：

| 场景 | 实现方式 |
|---|---|
| 速率限制 | Listener Filter + 限流服务调用 |
| TLS 客户端认证 | TLS Inspector Listener Filter + TLS Filter Chain |
| HTTP 流量管理 | HTTP Connection Manager Network Filter |
| MongoDB 协议嗅探 | MongoDB Proxy Network Filter |
| 原始 TCP 代理 | TCP Proxy Network Filter |

### 动态配置：LDS

TCP Listener 可以通过 **Listener Discovery Service（LDS）** 动态下发，无需重启 Envoy 进程即可增删改 Listener 配置。这是 Envoy xDS 动态配置体系的重要组成部分。

---

## UDP Listener

### 与 TCP 的核心差异

UDP 是无连接协议，因此 UDP Listener 的生命周期模型与 TCP 有根本性不同：

- UDP Listener Filter 在每个 **Worker 线程**初始化时实例化**一次**（而非每条连接一次）
- 该 Worker 收到的**所有 UDP 数据报**都由同一个 Filter 实例处理
- Filter 是 **Worker 全局的（global to that worker）**，而非连接局部的

### SO_REUSEPORT 与会话一致性

UDP Listener 通常配置 `SO_REUSEPORT` socket 选项，这使得内核可以将同一个 UDP 四元组（源IP + 源端口 + 目标IP + 目标端口）的数据报一致性地哈希到同一个 Worker，从而模拟出类似"会话（session）"的行为。

这一机制使得 UDP 代理（UDP Proxy Filter）能够在无连接的 UDP 协议上维护类似连接的状态，例如 UDP 会话跟踪和超时管理。

---

## Network (L3/L4) Filters

Network Filter 工作在 OSI 第三层（网络层）和第四层（传输层），直接处理原始字节流和连接事件。

### 三种工作模式

| 模式 | 触发时机 |
|---|---|
| **Read** | 从下游客户端接收到入站数据时触发 |
| **Write** | 向下游客户端发送数据之前触发 |
| **Read/Write** | 双向均触发 |

### 处理内容

Network Filter 可以处理：
- 原始字节数据（Raw bytes）
- TLS 握手完成事件
- 连接断开事件
- 同一连接上下文内的静态和动态状态共享

### 内置 Network Filter 一览

| Filter 名称 | 功能描述 |
|---|---|
| **TCP Proxy** | 下游客户端与上游集群之间的 1:1 TCP 代理；遵守集群连接限制 |
| **UDP Proxy** | 通过 UDP Proxy Listener Filter 实现 UDP 流量代理 |
| **DNS Filter** | 响应 `A`/`AAAA` 正向 DNS 查询，支持静态配置、集群或外部 DNS；响应上限 512 字节 |
| **Connection Limit** | 本地 L4 连接数限制；亦支持通过 runtime 动态限流 |
| **HTTP Connection Manager** | HTTP/1.1、HTTP/2、HTTP/3 连接管理，是最复杂也最常用的 Network Filter |
| **MongoDB Proxy** | MongoDB 协议代理与监控 |

---

## Filter Chain 的动态更新机制

Filter Chain 的动态更新是 Envoy 零停机运维能力的关键。当 Envoy 检测到配置变更时：

### 仅 Filter Chain 更新

若变更**仅涉及** Filter Chain（Listener 级别配置不变），Envoy 执行细粒度更新：

1. **新增**的 Filter Chain 直接添加
2. **修改**的 Filter Chain 更新配置
3. **删除**的 Filter Chain 上的现存连接进入 Drain（排水）流程，待连接自然结束后移除

### Protobuf 等价判断

如果新旧 Filter Chain 在 protobuf 层面完全等价（内容相同），**现有连接将被保留**，不会被强制断开。这是实现无损配置更新的重要保障。

### Listener 级别变更

如果变更涉及 **Listener 级别的元数据**（如监听地址、端口等），则整个 Listener 必须完整执行 Drain 和重建流程，代价相对较高。

> **最佳实践**：将频繁变更的逻辑放在 Filter Chain 层（如路由规则、超时配置），避免频繁修改 Listener 级别配置，以最小化连接中断风险。

---

## 配置结构概览

以下是一个典型的 TCP Listener 配置结构示意（伪代码，展示关键字段层级关系）：

```yaml
static_resources:
  listeners:
    - name: main_listener
      address:
        socket_address:
          address: 0.0.0.0
          port_value: 10000
      listener_filters:
        - name: envoy.filters.listener.tls_inspector
          typed_config:
            "@type": type.googleapis.com/envoy.extensions.filters.listener.tls_inspector.v3.TlsInspector
      filter_chains:
        - filter_chain_match:
            server_names: ["example.com"]
          filters:
            - name: envoy.filters.network.http_connection_manager
              typed_config:
                "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
                stat_prefix: ingress_http
                route_config:
                  name: local_route
                  virtual_hosts:
                    - name: backend
                      domains: ["*"]
                      routes:
                        - match:
                            prefix: "/"
                          route:
                            cluster: some_cluster
                http_filters:
                  - name: envoy.filters.http.router
                    typed_config:
                      "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
        - filters:  # 默认 FilterChain（无 filter_chain_match）
            - name: envoy.filters.network.tcp_proxy
              typed_config:
                "@type": type.googleapis.com/envoy.extensions.filters.network.tcp_proxy.v3.TcpProxy
                stat_prefix: ingress_tcp
                cluster: default_cluster
```

### 关键配置字段说明

| 字段 | 说明 |
|---|---|
| `listener_filters` | Listener 级别过滤器，在 Filter Chain 选择前执行 |
| `filter_chains` | Filter Chain 列表，包含匹配规则和 Network Filter 列表 |
| `filter_chain_match` | Filter Chain 选择条件（SNI、目标端口、ALPN 等） |
| `filters` | Network Filter 列表，按顺序执行 |

---

## 重要注意事项与最佳实践

1. **始终配置默认 FilterChain**：避免因规则未覆盖而导致连接被静默丢弃，增加排查难度。

2. **Listener Filter 的暂停/恢复机制**：当 Listener Filter 需要调用外部服务（如 RBAC 鉴权、限流）时，可以暂停连接处理并异步等待结果，避免阻塞 Worker 线程。

3. **UDP 的 SO_REUSEPORT**：在生产环境中务必为 UDP Listener 启用 `SO_REUSEPORT`，否则无法保证同一会话的数据报路由到同一 Worker，导致会话状态错乱。

4. **DNS Filter 的响应大小限制**：DNS Filter 的响应被硬性限制在 512 字节以内，对于记录数量较多的域名可能导致截断，需注意。

5. **Filter Chain 更新粒度**：优先将变更控制在 Filter Chain 层面，利用 Envoy 的细粒度更新机制，最小化对现有连接的影响。

6. **每机器单 Envoy 进程**：官方推荐每台机器部署一个 Envoy 进程，统一收集监控统计，降低运维复杂度。

---

## 相关主题

- [Listeners 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listeners)
- [Network Filters 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/network_filters/network_filters)
- [UDP Filters 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/udp_filters/udp_filters)
- [HTTP Connection Manager](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man)
- [Listener Discovery Service (LDS)](https://www.envoyproxy.io/docs/envoy/latest/configuration/overview/xds_api)
- [TLS Inspector Listener Filter](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listener_filters/tls_inspector)
- [架构概述 - 连接处理](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/connection_pooling)
- [xDS 动态配置概述](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/dynamic_configuration)
