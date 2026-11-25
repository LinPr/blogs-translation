# Configuration Overview

Envoy 是一个强大的现代代理服务器，其配置系统基于 xDS（发现服务）API 构建。Envoy 的配置采用 **proto3 Protocol Buffers** 定义，支持多种配置传输方式和动态更新机制。本文档介绍 Envoy 配置系统的核心概念、启动配置、API 版本控制以及不同的资源发现机制。

## xDS API 简介

Envoy 的 xDS APIs 在 API 树中定义为 proto3 Protocol Buffers 格式。这种设计为 Envoy 提供了强大的动态配置能力和类型安全保证。

### 配置传输机制

Envoy 支持五种 xDS 传输机制，每种都适用于不同的使用场景：

1. **gRPC 流式传输** - 这是推荐的方式，能够显著降低资源开销并减少更新延迟。通过保持长连接，管理服务器可以实时推送配置变更。

2. **REST-JSON** - 基于 proto3 规范 JSON 映射派生的格式，适合与不支持 gRPC 的系统集成。

3. **Filesystem** - 基于文件系统的配置传输，适用于静态或外部管理的配置文件。

4. **gRPC State-of-the-World (SotW)** - 每次更新都传输完整状态的 gRPC 流式协议。

5. **gRPC Delta xDS** - 仅传输增量变更的 gRPC 协议，适用于大规模部署。

### 高级特性

Envoy 的 xDS API 提供了超越基本代理功能的高级能力：

- **扩展端点分配 API** - 支持复杂的负载均衡策略，包括基于权重、优先级和本地化的端点选择
- **负载和资源利用率报告** - Envoy 可以向管理服务器报告负载指标和资源使用情况，使控制平面能够做出更智能的决策
- **可配置的一致性保证** - 虽然 Envoy 采用最终一致性模型作为基础，但在需要时可以提供更强的一致性和顺序保证

### 配置 API 结构

Envoy 的配置参考文档按功能领域组织：

| 配置类别 | 涵盖范围 |
|---------|---------|
| Overview | Bootstrap 启动配置、版本控制、xDS 端点、管理服务器 |
| Listeners | 监听器配置，包括过滤器链和连接处理 |
| HTTP | HTTP 连接管理器和 HTTP 过滤器 |
| Upstream clusters | 上游集群和端点配置 |
| Observability | 统计指标、分布式追踪、日志记录 |
| Security | TLS 配置、RBAC 权限控制等 |
| Operations | 管理接口、运行时配置、热重启 |

## Bootstrap 启动配置

Bootstrap 配置是 Envoy 的根配置，提供静态服务器设置，并启用通过 xDS API 访问动态配置的能力。

### 配置文件加载

通过命令行参数指定 bootstrap 配置文件：

```bash
./envoy -c <path to config>.{json,yaml,pb,pb_text}
```

文件扩展名指示配置格式：
- `.json` - JSON 格式
- `.yaml` - YAML 格式
- `.pb` - Protocol Buffer 二进制格式
- `.pb_text` - Protocol Buffer 文本格式

### 静态资源 vs 动态资源

Bootstrap 配置的核心设计理念是区分静态资源和动态资源：

**静态资源（Static Resources）**

在 `static_resources` 字段中直接配置，包括：
- **Listeners** - 在启动时定义的监听器
- **Clusters** - 在启动时定义的上游集群
- 这些资源是固定的，不会在运行时改变

静态资源适用于：
- 引导 xDS 管理服务器的连接（xDS 集群本身必须是静态的）
- 简单的、不需要动态更新的部署场景
- 测试和开发环境

**动态资源（Dynamic Resources）**

在 `dynamic_resources` 字段中配置，通过 xDS 服务进行运行时更新：
- **LDS (Listener Discovery Service)** - 动态监听器发现
- **CDS (Cluster Discovery Service)** - 动态集群发现
- **RDS (Route Discovery Service)** - 动态路由发现
- **EDS (Endpoint Discovery Service)** - 动态端点发现
- **SDS (Secret Discovery Service)** - 动态密钥发现
- **SRDS (Scoped Route Discovery Service)** - 作用域路由发现
- **RTDS (Runtime Discovery Service)** - 运行时配置发现

动态资源的优势：
- 无需重启即可更新配置
- 支持大规模服务网格的配置管理
- 实现蓝绿部署、金丝雀发布等高级流量管理

### 设计理念

这种静态与动态的分离设计使 Envoy 能够：
1. 以已知的资源启动（静态资源提供启动保证）
2. 在运行时接收配置更新（动态资源提供运营灵活性）
3. 保持配置的一致性和可预测性

## API 版本控制

Envoy 的 xDS APIs 遵循在 `API_VERSIONING.md` 中定义的明确版本控制方案。理解版本控制对于构建稳定的 Envoy 部署至关重要。

### 两个版本维度

Envoy 的 API 版本控制包含两个独立但相关的维度：

**1. Transport API Version（传输 API 版本）**

- 控制 Envoy 与管理服务器之间的**线协议**（wire protocol）
- 定义 `DiscoveryRequest` 和 `DiscoveryResponse` 消息的格式
- 影响如何传输数据

**2. Resource API Version（资源 API 版本）**

- 控制资源本身的**结构和模式**
- 定义 Listener、Cluster、Route 等配置对象的字段和语义
- 影响传输什么数据

### 版本策略的重要性

这种双维度版本控制的设计原因：

1. **独立演进** - 传输机制和资源定义可以独立升级，不会相互干扰
2. **向后兼容** - 允许新版本 Envoy 与旧版本管理服务器通信，反之亦然
3. **渐进式迁移** - 可以分阶段升级系统的不同部分

### 统一的支持和弃用政策

两个版本维度遵循相同的支持和弃用政策：

- 版本生命周期明确定义
- 弃用时间线提前公告
- 为 API 消费者提供稳定性保证

这种"明确定义"的方案为运维团队提供了可预测性，可以安全地规划升级路径。

## xDS API 端点

Envoy 通过不同类型的 xDS 服务端点获取各种配置资源。

### gRPC 流式端点（State-of-the-World）

每个发现服务都有专用的 gRPC 流式端点：

| 服务 | gRPC 端点 |
|------|----------|
| CDS | `envoy.service.cluster.v3.ClusterDiscoveryService/StreamClusters` |
| EDS | `envoy.service.endpoint.v3.EndpointDiscoveryService/StreamEndpoints` |
| LDS | `envoy.service.listener.v3.ListenerDiscoveryService/StreamListeners` |
| RDS | `envoy.service.route.v3.RouteDiscoveryService/StreamRoutes` |
| SRDS | `envoy.service.route.v3.ScopedRoutesDiscoveryService/StreamScopedRoutes` |
| SDS | `envoy.service.secret.v3.SecretDiscoveryService/StreamSecrets` |
| RTDS | `envoy.service.runtime.v3.RuntimeDiscoveryService/StreamRuntime` |

激活方式：在 Bootstrap 的 `dynamic_resources` 或相关过滤器配置中设置 `api_type: GRPC`。

### REST 端点

REST 变体使用 POST 请求到特定类型的路径：

- `/v3/discovery:clusters` - 集群发现
- `/v3/discovery:endpoints` - 端点发现
- `/v3/discovery:listeners` - 监听器发现
- `/v3/discovery:routes` - 路由发现

触发方式：设置 `api_type: REST` 并配置 `cluster_names`。管理服务器必须：
- 返回 HTTP 200 和 `DiscoveryResponse`（有更新时）
- 返回 HTTP 304 和空 body（配置未变化时）

### 聚合发现服务（ADS）

ADS 是一个关键的协调机制，它将所有 xDS 资源类型复用到**单个双向 gRPC 流**到一个管理服务器。

**核心问题**：在没有 ADS 的情况下，CDS/EDS/RDS 流可能指向不同的服务器或需要分布式同步的独立连接。

**ADS 解决方案**：

端点：`envoy.service.discovery.v3.AggregatedDiscoveryService/StreamAggregatedResources`

**顺序保证的重要性**：

ADS 提供的顺序保证实现了无中断配置更新。例如，将 `foo.com` 从集群 X 重新路由到集群 Y 需要：

1. 首先通过 CDS/EDS 更新，同时携带集群 X 和 Y 的配置
2. 然后通过 RDS 更新路由配置

ADS 确保这些更新按正确顺序在单个流上到达，避免了短暂的配置不一致导致的流量丢失。

**配置方式**：

一旦通过 `ads_config` 配置，各个资源（如 LDS）可以从显式的 `api_config_source` 块切换到简单的 `{ads: {}}`，将该流定向到共享的 ADS 通道。

**限制**：ADS 仅支持 gRPC，不支持 REST。

### Delta xDS

Delta xDS 在 Envoy 1.12.0 引入，解决了 SotW 协议的扩展性问题。

**SotW 的限制**：

State-of-the-World 在每次更新时都传输完整状态。例如，每个 CDS 响应必须包含每个集群，省略意味着删除。对于频繁变更的大规模部署，"这些完整状态更新可能很笨重"。

**Delta xDS 的优势**：

每次更新仅发送添加、更改或删除的资源。这显著减少了：
- 网络带宽使用
- 序列化/反序列化开销
- 配置应用延迟

**技术特点**：

- 使用不同的 proto 类型（`DeltaDiscoveryRequest`/`DeltaDiscoveryResponse`）
- 仅支持 gRPC 协议
- 与 SotW 在线协议层面不兼容

**启用方式**：

在 `ApiConfigSource` 中设置 `api_type: DELTA_GRPC`。适用于单个 xDS 服务和 ADS（通过 `DynamicResources.ads_config`）。

### xDS TTL（生存时间）

xDS TTL 允许临时资源覆盖，在控制平面不可达时自动过期。

**关键行为**：

TTL 过期时，资源被**删除**（而非恢复到先前版本）。这使其最适合"缺失优于陈旧"的场景。

**主要用例**：RTDS 运行时覆盖 - 临时调整限流、熔断等参数。

**实现方式**：

- **Delta xDS**：直接在响应中的 `Resource` proto 上设置 TTL
- **SotW**：服务器将单个资源包装在 `Resource` proto 中以附加 TTL
- 服务器可以通过发送相同版本的新响应来刷新 TTL，无需重新包含资源有效载荷

### 版本控制和最终一致性

Envoy 使用最终一致性模型。`DiscoveryRequest`/`DiscoveryResponse` 中的 version 字段使管理服务器能够检测客户端是否已拥有当前配置：

- 在 REST 中启用 304 响应（未修改）
- 在 gRPC 中支持 ACK/NACK 逻辑

**ADS 增强一致性**：通过将节点固定到单个管理服务器以获取所有 API 更新，ADS 加强了一致性保证，实现了正确的跨资源排序。

## 配置示例模式

### 完全静态配置

最小的完全静态 bootstrap，适用于简单场景：

```yaml
admin:
  address:
    socket_address:
      address: 127.0.0.1
      port_value: 9901

static_resources:
  listeners:
  - name: listener_0
    address:
      socket_address:
        address: 127.0.0.1
        port_value: 10000
    filter_chains:
    - filters:
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
          codec_type: AUTO
          stat_prefix: ingress_http
          route_config:
            name: local_route
            virtual_hosts:
            - name: local_service
              domains: ["*"]
              routes:
              - match:
                  prefix: "/"
                route:
                  cluster: some_service
          http_filters:
          - name: envoy.filters.http.router

  clusters:
  - name: some_service
    connect_timeout: 0.25s
    type: STATIC
    lb_policy: ROUND_ROBIN
    load_assignment:
      cluster_name: some_service
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address:
                address: 127.0.0.1
                port_value: 1234
```

**关键组件**：
- **Admin**：管理接口监听 9901 端口
- **Listener**：在 10000 端口接受连接，使用 `HttpConnectionManager` 和 `codec_type: AUTO`
- **Route**：匹配前缀 `/` → 转发到集群 `some_service`
- **Cluster**：类型 `STATIC`，`ROUND_ROBIN` 负载均衡，端点在 `127.0.0.1:1234`，连接超时 0.25 秒

### 静态配置 + 动态 EDS

扩展静态示例，通过 gRPC EDS 管理服务器替换集群的端点发现：

```yaml
static_resources:
  clusters:
  - name: some_service
    connect_timeout: 0.25s
    type: EDS
    eds_cluster_config:
      eds_config:
        resource_api_version: V3
        api_config_source:
          api_type: GRPC
          grpc_services:
          - envoy_grpc:
              cluster_name: xds_cluster

  - name: xds_cluster
    connect_timeout: 0.25s
    type: STATIC
    typed_extension_protocol_options:
      envoy.extensions.upstreams.http.v3.HttpProtocolOptions:
        "@type": type.googleapis.com/envoy.extensions.upstreams.http.v3.HttpProtocolOptions
        explicit_http_config:
          http2_protocol_options:
            connection_keepalive:
              interval: 30s
              timeout: 5s
    upstream_connection_options:
      tcp_keepalive: {}
    load_assignment:
      cluster_name: xds_cluster
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address:
                address: 127.0.0.1
                port_value: 5678
```

**重要配置**：

- `some_service` 集群改为 `type: EDS`，其 `eds_config` 指向 `xds_cluster`
- 新的静态 `xds_cluster` 配置了：
  - 通过 `explicit_http_config.http2_protocol_options` 强制使用 HTTP/2
  - Keep-alive：`interval: 30s`，`timeout: 5s`
  - `tcp_keepalive: {}` 检测到 xDS 管理服务器的半开 TCP 连接

**最佳实践**：设置适当的 TCP Keep-Alive 选项很重要，因为它们"有助于检测到 xDS 管理服务器的 TCP 半开连接"。

### 完全动态配置

除了 xDS 集群本身外，所有资源都通过 xDS 发现：

```yaml
dynamic_resources:
  lds_config:
    resource_api_version: V3
    api_config_source:
      api_type: GRPC
      grpc_services:
      - envoy_grpc:
          cluster_name: xds_cluster
  cds_config:
    resource_api_version: V3
    api_config_source:
      api_type: GRPC
      grpc_services:
      - envoy_grpc:
          cluster_name: xds_cluster

static_resources:
  clusters:
  - name: xds_cluster
    # ... (与上述相同的 xDS 集群配置)
```

**管理服务器响应序列**：

| 请求类型 | 返回资源 |
|---------|---------|
| LDS | `Listener` 配置，包含 `HttpConnectionManager` 和指向 `xds_cluster` 的 RDS 配置 |
| RDS | `RouteConfiguration`，虚拟主机将 `/` 路由到 `some_service` |
| CDS | `Cluster` 类型 `EDS`，eds_config 通过 `xds_cluster` |
| EDS | `ClusterLoadAssignment` 包含端点 `127.0.0.1:1234` |

所有响应都携带 `version_info: "0"`。

### YAML 特殊用法：`!ignore` 标签

Envoy 的 YAML 加载器将标记为 `!ignore` 的映射键视为非模式内容，它们"完全从原生配置树中省略"。这允许在被忽略的部分中定义 YAML 锚点，作为别名在模式验证部分中引用。

示例模式：

```yaml
!ignore dynamic_sockets:
- &admin_address {address: 127.0.0.1, port_value: 9901}
- &listener_address {address: 127.0.0.1, port_value: 10000}
- &lb_address {address: 127.0.0.1, port_value: 1234}

admin:
  address:
    socket_address: *admin_address

static_resources:
  listeners:
  - address:
      socket_address: *listener_address
  clusters:
  - load_assignment:
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address: *lb_address
```

**警告**：外部 YAML 加载器可能需要显式注册 `!ignore` 标签。对于 PyYAML：

```python
yaml.SafeLoader.add_constructor('!ignore', yaml.loader.SafeConstructor.construct_scalar)
```

这在加载期间将被忽略的节点视为简单标量。

## 设计决策的理由

### 为什么采用最终一致性模型？

Envoy 选择最终一致性作为基础模型，原因包括：

1. **可扩展性** - 强一致性需要分布式协调，在大规模部署中会成为瓶颈
2. **可用性** - 即使部分管理服务器不可用，Envoy 也能继续使用缓存的配置运行
3. **灵活性** - 通过 ADS 在需要时可以选择性地加强一致性保证

### 为什么区分传输和资源版本？

分离传输和资源版本控制允许：

1. **协议演进** - 可以改进传输效率（如引入 Delta xDS）而不影响资源定义
2. **资源演进** - 可以添加新的资源字段或弃用旧字段，而不改变传输机制
3. **互操作性** - 不同版本的 Envoy 和控制平面可以协商兼容的传输和资源版本

### 为什么推荐 gRPC 而非 REST？

gRPC 提供的优势：

1. **效率** - Protocol Buffers 比 JSON 更紧凑，序列化更快
2. **流式** - 长连接减少了连接建立开销，支持服务器推送
3. **类型安全** - 编译时类型检查减少了运行时错误
4. **高级功能** - ADS 和 Delta xDS 仅支持 gRPC

## 最佳实践

1. **使用 ADS 进行复杂部署** - 当配置更新需要跨多个资源类型协调时，ADS 的顺序保证至关重要

2. **为 xDS 集群配置 Keep-Alive** - TCP keep-alive 参数有助于及时检测管理服务器连接问题

3. **考虑 Delta xDS** - 在大规模环境或频繁配置更改时，Delta xDS 显著降低带宽和处理开销

4. **谨慎使用 TTL** - 仅在"缺失优于陈旧"的场景中使用 xDS TTL，如临时覆盖

5. **分阶段迁移到动态配置** - 从静态配置开始，逐步引入动态资源（先 EDS，然后 CDS/LDS）

6. **监控版本信息** - 跟踪 `version_info` 和 ACK/NACK 状态以诊断配置分发问题

7. **使用 YAML 锚点减少重复** - 利用 `!ignore` 标签和 YAML 锚点使配置更易维护

## 相关主题

- **xDS Protocol** - xDS 协议的详细规范，包括 SotW 和 Delta 变体
- **Configuration Examples** - 更多实际配置示例和模式
- **Listener Configuration** - 监听器和过滤器链的详细配置
- **Cluster Configuration** - 集群、负载均衡和健康检查配置
- **HTTP Connection Manager** - HTTP 路由、过滤器和连接管理
- **Admin Interface** - 管理 API 和运行时诊断
- **API Reference** - proto3 定义的完整 API 参考文档
- **Migration Guides** - API 版本迁移指南和最佳实践
- **Service Mesh Integration** - 与 Istio、Consul Connect 等服务网格的集成
- **Control Plane Development** - 构建自定义 xDS 控制平面的指南