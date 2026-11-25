# Life of a Request

本文档详细介绍了一个请求在 Envoy 中的完整生命周期，从下游连接建立到上游响应返回的整个过程。理解这个流程对于深入掌握 Envoy 的工作原理、调试问题和优化配置至关重要。

Envoy 采用事件驱动的线程模型，主线程负责生命周期管理、配置和统计，工作线程处理实际请求。每个下游 TCP 连接在其整个生命周期内由同一个工作线程处理，每个工作线程维护自己的上游连接池。

## 核心术语

在深入了解请求流程之前，需要理解以下关键术语：

- **Cluster（集群）**：一个逻辑服务，包含 Envoy 转发请求的多个端点
- **Downstream（下游）**：连接到 Envoy 的实体，可能是远程客户端或本地应用（在 sidecar 模式下）
- **Upstream（上游）**：Envoy 转发请求时连接的目标端点
- **Filter / Filter chain（过滤器/过滤器链）**：以管道方式组合的处理模块
- **Listener（监听器）**：绑定到 IP/端口，接受 TCP 连接，并协调下游请求处理

## 网络拓扑

Envoy 最初作为服务网格的 sidecar 代理设计。请求通过 ingress listener（从其他网格节点到本地应用）或 egress listener（从本地应用到其他节点）到达。除了服务网格场景，Envoy 还可以作为内部负载均衡器或边缘代理运行。

生产环境部署通常会组合这三种模式，请求可能会经过多个 Envoy 跳转，有时还会通过分层 Envoy 部署来实现可扩展性。

## 高层架构

Envoy 包含两个主要子系统：

### Listener 子系统
负责处理下游请求，管理请求生命周期，托管下游 HTTP/2 编解码器。

### Cluster 子系统
选择和配置上游连接，拥有负载均衡、健康检查和连接池功能，托管上游 HTTP/2 编解码器。

这两个子系统通过 **HTTP router filter** 桥接，该过滤器将 HTTP 请求从下游转发到上游。

### 线程模型

Envoy 使用事件驱动的线程模型：
- **主线程**：处理生命周期、配置和统计
- **工作线程**：处理请求，每个线程运行一个事件循环（基于 libevent）
- 给定的下游 TCP 连接在其整个生命周期内由一个工作线程处理
- 每个工作线程维护自己的上游连接池
- UDP 使用 `SO_REUSEPORT` 实现内核级别的工作线程亲和性

## 请求流程（11 个阶段）

### 阶段 1: Listener TCP Accept

`ListenerManager` 实例化绑定到 IP/端口的 `Listener` 对象。Listener 有三种状态：

- **Warming（预热中）**：等待配置依赖，尚未接受连接
- **Active（活跃）**：已绑定并接受连接
- **Draining（排空中）**：不接受新连接，现有连接优雅完成

每个工作线程都有自己的 `Listener` 实例。当连接到达时，`ActiveTcpListener::onAccept()` 在选定的工作线程上被调用。

### 阶段 2: Listener Filter Chain 和 Network Filter Chain 匹配

每个连接都会运行 listener filter chain。对于 TLS 连接，`tls_inspector` 过滤器会检查 TLS 握手以提取 SNI（Server Name Indication）和 ALPN（Application-Layer Protocol Negotiation）。提取的 SNI 用于匹配相应的 filter chain。

当需要基于 SNI/ALPN 的匹配时，Envoy 可以自动插入 TLS inspector。

Listener filters 实现以下接口：

```cpp
virtual FilterStatus onAccept(ListenerFilterCallbacks& cb) PURE;
```

过滤器可以暂停链的执行（例如等待 RPC 调用），然后稍后恢复。

### 阶段 3: TLS Transport Socket 解密

Transport socket 是可插拔的，通过 `TransportSocket` 接口实现。关键方法包括：

```cpp
virtual IoResult doRead(Buffer::Instance& buffer) PURE;
virtual IoResult doWrite(Buffer::Instance& buffer, bool end_stream) PURE;
```

当有可读数据时，`SslSocket::doRead()` 执行 TLS 握手并将解密后的字节流传递给 `Network::FilterManagerImpl`。所有操作都是非阻塞的，事件循环在等待数据时让出控制权并在数据到达时恢复。

### 阶段 4: Network Filter Chain 处理

`Network::FilterManagerImpl` 从工厂实例化 network filters，每个连接都是全新的实例。有三种过滤器类型：

- **ReadFilter**：当数据到达时调用 `onData()`
- **WriteFilter**：在数据发送前调用 `onWrite()`
- **Filter**：同时实现读写接口

过滤器返回 `FilterStatus` 来控制管道流程（例如，等待限流响应时返回 `StopIteration`，然后稍后调用 `continueReading()`）。在响应路径上，network filter chain 以相反的顺序运行。

**HTTP Connection Manager (HCM)** 是 HTTP 流量最重要的网络过滤器，通常是最后一个。它创建 HTTP/2 编解码器并管理 HTTP filter chain。

### 阶段 5: HTTP/2 Codec 解码

Envoy 的 HTTP/2 编解码器基于 nghttp2。HCM 将明文字节传递给编解码器，编解码器解码 HTTP/2 帧并将 TCP 连接解复用为独立的流——每个请求/响应对一个流。

编解码器还处理 settings 帧和流量控制。关键的是，它为上层提供了跨 HTTP/1、HTTP/2 和 HTTP/3 的统一抽象。

### 阶段 6: HTTP Filter Chain 处理

对于每个 HTTP 流，HCM 实例化一个下游 HTTP filter chain。有三种过滤器接口：

- **StreamDecoderFilter**：请求处理回调
- **StreamEncoderFilter**：响应处理回调
- **StreamFilter**：同时实现两者

关键的 decoder 回调：

```cpp
virtual FilterHeadersStatus decodeHeaders(RequestHeaderMap& headers, bool end_stream) PURE;
virtual FilterDataStatus decodeData(Buffer::Instance& data, bool end_stream) PURE;
virtual FilterTrailersStatus decodeTrailers(RequestTrailerMap& trailers) PURE;
```

请求头按顺序流经 decoder/encoder-decoder filters；响应头以相反顺序流经 encoder/encoder-decoder filters。

当 router filter 的 `decodeHeaders()` 被调用时，路由选择最终确定。HCM 在 filter chain 执行开始时计算缓存的路由；上游过滤器可以清除缓存并触发重新评估，或通过 `setRoute` 直接设置路由。

Router filter 向 `ClusterManager` 请求 HTTP 连接池，构建 `UpstreamRequest`，并调用 `UpstreamRequest::encodeHeaders` 将请求头转发到上游。

Router filter 拥有完整的上游请求生命周期：超时、重试和亲和性。它还创建并运行上游 HTTP filter chain。上游过滤器为每次重试尝试运行（允许每次重试的头部操作），但与下游过滤器不同，它们不能更改路由。

### 阶段 7: 负载均衡

每个 cluster 都有一个负载均衡器（加权轮询、Maglev、最少负载、随机等），从静态配置、DNS 或 xDS（CDS/EDS）和健康检查中获取端点分配。

选择端点后，会检查其连接池。如果池为空或达到流容量，则创建新连接，除非达到最大连接数的熔断器限制。配置的最大生命周期流限制会排空 HTTP/2 连接并分配新连接。还会评估其他熔断器（例如最大并发请求数）。

### 阶段 8: HTTP/2 Codec 编码（上游）

选定连接的编解码器将新请求流与到同一上游的其他流进行多路复用——与阶段 5 相反。它将 Envoy 的内部 HTTP 抽象映射到 HTTP/2 帧。

### 阶段 9: TLS Transport Socket 加密（上游）

上游 transport socket 加密编解码器输出的字节并将其写入上游 TCP socket。使用与下游相同的 `TransportSocket` 接口；上游 cluster 配置指定 transport socket。

### 阶段 10: 响应路径和 HTTP 生命周期

响应通过 HTTP 和 network filters 向下游流动，顺序与请求相反。在整个过程中触发 decoder/encoder 生命周期回调（例如，当响应 trailers 或流式体块到达时）。随着请求进展，端点的异常检测状态会更新。

流销毁时机：

- **HTTP/2 / HTTP/3 启用独立半关闭**：请求和响应都到达流结束且响应为 2xx 后销毁流——在 `FilterManager::checkAndCloseStreamIfFullyClosed()` 中处理
- **HTTP/1 或禁用独立半关闭**：响应完成时销毁流，即使请求仍在进行中——在 `Router::Filter::onUpstreamComplete()` 中处理

提前终止的原因包括：请求超时、上游流重置、HTTP 过滤器重置、熔断、缺少 cluster、无健康端点、DoS 保护、协议违规或本地回复（例如限流器返回 429）。如果尚未发送上游响应头，Envoy 可能生成内部响应；否则重置流。

### 阶段 11: 请求后处理

流销毁后：

- **统计信息**更新（时间、活跃请求计数等）；统计信息被批处理并由主线程定期写入接收器（例如 statsd）
- **访问日志**写入配置的接收器（例如文件）
- **追踪 span**完成——span 在请求头处理期间由 HCM 创建，在此处关闭

## 配置示例

以下是一个典型的配置示例，展示了 listener、filter chains、cluster 等关键组件：

```yaml
static_resources:
  listeners:
  - name: https_listener
    address:
      socket_address:
        address: 0.0.0.0
        port_value: 443
    listener_filters:
    - name: envoy.filters.listener.tls_inspector
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.listener.tls_inspector.v3.TlsInspector
    filter_chains:
    - filter_chain_match:
        server_names: ["acme.com"]
      transport_socket:
        name: envoy.transport_sockets.tls
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
          common_tls_context:
            tls_certificates:
            - certificate_chain:
                filename: "/etc/certs/cert.pem"
              private_key:
                filename: "/etc/certs/key.pem"
      filters:
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
          stat_prefix: ingress_http
          codec_type: AUTO
          access_log:
          - name: envoy.access_loggers.file
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.access_loggers.file.v3.FileAccessLog
              path: "/var/log/envoy/access.log"
          http_filters:
          - name: envoy.filters.http.router
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
          route_config:
            name: local_route
            virtual_hosts:
            - name: backend
              domains: ["*"]
              routes:
              - match:
                  prefix: "/foo"
                route:
                  cluster: some_service

  clusters:
  - name: some_service
    type: STRICT_DNS
    http2_protocol_options: {}
    load_assignment:
      cluster_name: some_service
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address:
                address: 10.1.2.10
                port_value: 10002
        - endpoint:
            address:
              socket_address:
                address: 10.1.2.11
                port_value: 10002
    transport_socket:
      name: envoy.transport_sockets.tls
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
```

该配置包含：
- 单个监听器，监听 443 端口（TCP、TLS）
- `tls_inspector` listener filter 用于 SNI 提取
- 基于 SNI `acme.com` 的 filter chain 匹配
- 使用证书/密钥文件的下游 TLS
- HCM 作为唯一的 network filter，启用 HTTP/2、文件访问日志，以及将 `/foo` 路由到 `some_service` 的路由配置
- HTTP router filter
- 上游 cluster `some_service`，启用 TLS、HTTP/2，包含两个静态端点

## 关键设计原则

### 无处不在的非阻塞设计
TLS 握手、过滤器暂停和所有 I/O 操作都是事件驱动的，没有任何操作真正阻塞线程。这确保了 Envoy 能够高效处理大量并发连接。

### 每个工作线程隔离
工作线程很少共享状态，这使得系统能够随 CPU 核心数近乎线性扩展。每个工作线程维护自己的连接池和统计信息，减少了锁竞争。

### 统一的编解码器抽象
HTTP/1、HTTP/2 和 HTTP/3 对上层过滤器提供相同的接口。这种抽象使得过滤器可以透明地处理不同版本的 HTTP 协议，简化了开发和维护。

### 可扩展性
每一层（transport socket、network filter、HTTP filter、load balancer）都是可插拔的扩展点。这使得 Envoy 能够通过自定义扩展满足各种特殊需求。

### 过滤器链对称性
响应路径以相反的过滤器顺序镜像请求路径。这种对称设计使得过滤器的行为更容易理解和预测。

### 连接生命周期管理
Envoy 精心管理连接的整个生命周期，包括连接池、熔断、健康检查和优雅关闭。这确保了系统在各种故障场景下的稳定性。

## 相关主题

- **Listeners** - 监听器配置和管理
- **Network Filters** - 网络过滤器开发和使用
- **HTTP Connection Manager** - HTTP 连接管理器详解
- **HTTP Filters** - HTTP 过滤器开发和配置
- **Clusters** - 集群配置和管理
- **Load Balancing** - 负载均衡算法和策略
- **Health Checking** - 健康检查机制
- **Circuit Breaking** - 熔断器配置
- **TLS Configuration** - TLS/SSL 配置
- **HTTP/2 Protocol** - HTTP/2 协议支持
- **Access Logging** - 访问日志配置
- **Distributed Tracing** - 分布式追踪集成
- **Statistics** - 统计信息收集和导出
- **Thread Local Storage** - 线程本地存储机制
- **Connection Pooling** - 连接池管理