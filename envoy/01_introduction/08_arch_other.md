# Architecture - Other Features & Protocols

Envoy 除了核心的 HTTP 代理能力外，还提供了丰富的扩展特性和对多种非 HTTP 协议的原生支持。

---

## 其他特性（Other Features）

### 本地限速（Local Rate Limiting）

在单个 Envoy 实例级别对请求速率进行限制，无需访问外部服务。适用于保护本地资源，防止单节点过载。通过 `local_ratelimit` network filter 或 HTTP filter 配置，支持令牌桶算法。

### 全局限速（Global Rate Limiting）

通过外部限速服务（Rate Limit Service，RLS）实现跨多个 Envoy 实例的分布式限速。

- **Per connection 或 per HTTP request**：可在 L4（连接级）或 L7（请求级）触发限速
- **基于配额的限速（Quota-based rate limiting）**：支持更灵活的配额管理模型
- 限速决策通过 gRPC 调用外部 RLS 服务获取

### 带宽限制（Bandwidth Limiting）

对上下游连接的数据传输速率进行限制，防止单个连接占用过多带宽资源。

### 脚本扩展（Scripting）

Envoy 支持通过 **Lua** 脚本在 HTTP filter 链中执行自定义逻辑，无需重新编译 Envoy：

- 访问和修改请求/响应 headers
- 访问请求/响应 body
- 调用异步 HTTP 子请求
- 适合轻量级的自定义处理逻辑

### IP 透传（IP Transparency）

在代理场景中保留原始客户端 IP 信息：

**HTTP Headers 方式：**
- `x-forwarded-for`：记录请求经过的每跳 IP
- `x-real-ip`：记录最原始的客户端 IP

**Proxy Protocol 方式：**
在 TCP 连接建立时在 header 中传递原始源地址，支持 v1 和 v2 格式。

**Original Source Listener Filter：**
在透明代理场景下，让 Envoy 使用原始客户端 IP 作为连接上游的源 IP（需要特殊的网络配置支持）。

**Original Source HTTP Filter：**
HTTP 级别的原始 IP 透传。

### 压缩库（Compression Libraries）

Envoy 支持对响应进行压缩，降低网络传输量：

- **Gzip**：最广泛支持的压缩格式
- **Brotli**：Google 开发的现代压缩算法，通常比 Gzip 有更好的压缩率
- **Zstd**：Facebook 开发，速度和压缩率兼顾
- **Qatzip/Qatzstd**：利用 Intel QAT 硬件加速的压缩实现

压缩在 HTTP filter 层实现，可按 content-type、最小响应大小等条件触发。

---

## 其他协议（Other Protocols）

### gRPC

Envoy 对 gRPC 提供一流支持：

**gRPC 桥接（gRPC Bridge）：**
允许不支持 HTTP/2 的 gRPC 客户端（如某些 gRPC-Web 客户端）通过 Envoy 与 gRPC 服务端通信。Envoy 将 gRPC-Web 或 gRPC-JSON 转换为标准 gRPC。

**gRPC JSON 转码：**
将 HTTP/JSON 请求自动转换为 gRPC 请求，无需客户端实现 gRPC 协议。

**gRPC 服务（gRPC Services）：**
Envoy 本身将一些内部管理 API（如 xDS、健康检查服务）以 gRPC 形式暴露。

**统计支持：**
异常检测对 gRPC 支持特殊处理：将 `grpc-status` header 映射到 HTTP 状态码进行错误计数。

### MongoDB

Envoy 提供 MongoDB 协议级别的代理支持：

- 解析 MongoDB wire protocol
- 提供详细的操作统计（查询、插入、更新、删除等）
- 支持异常检测
- 可在不修改应用的情况下获得 MongoDB 操作的可观测性

### DynamoDB

对 AWS DynamoDB HTTP API 提供协议感知代理：

- 解析 DynamoDB 请求/响应
- 收集 per-table、per-operation 统计指标
- 支持错误率统计

### Redis

对 Redis 协议提供全面的代理支持：

**核心能力：**
- Redis 协议完整解析（inline 和 resp 格式）
- 支持 Redis Cluster 模式（自动 slot 路由）
- 支持事务（MULTI/EXEC）

**配置方式：**
```yaml
# network filter 示例
filter_chains:
- filters:
  - name: envoy.filters.network.redis_proxy
    typed_config:
      "@type": type.googleapis.com/envoy.extensions.filters.network.redis_proxy.v3.RedisProxy
      stat_prefix: redis
      settings:
        op_timeout: 5s
      prefix_routes:
        routes:
        - prefix: "user:"
          cluster: redis_users
        catch_all_route:
          cluster: redis_default
```

**故障模式：**
- 连接失败：返回错误给客户端
- 超时：可配置操作超时
- 支持健康检查（PING/PONG 或 EXISTS key）

**已支持的命令：** 覆盖主要的 Redis 命令集，部分不支持的命令会返回错误。

### PostgreSQL

对 PostgreSQL 前端/后端协议提供代理支持：

- 解析 PostgreSQL wire protocol（前端/后端消息）
- 收集连接和查询统计指标
- 支持会话统计（登录、注销等）
- 观测性增强，无需修改应用

### Kafka

Envoy 提供 Kafka 协议代理（Kafka Mesh filter）：

- 代理 Kafka 客户端与 broker 之间的流量
- 支持多个 broker 的流量汇聚
- 适用于 Kafka 流量的可观测性和访问控制

### Thrift

对 Apache Thrift 协议提供代理支持：

- 解析 Thrift binary/compact/JSON 格式
- 支持多种传输层（framed, header, unframed）
- 提供 Thrift 级别的路由、统计和异常检测
- 支持 Thrift filter chain

### Dubbo

对 Apache Dubbo RPC 协议提供代理支持：

- 解析 Dubbo protocol
- 支持路由和负载均衡
- 提供服务级别的统计指标

---

## 高级特性（Advanced）

### 动态元数据（Dynamic Metadata）

Envoy filter 可以通过动态元数据机制在 filter chain 内部共享状态信息。元数据以 namespace 为键，存储任意结构化数据，可被下游 filter 读取用于路由决策、访问控制等。

**知名动态元数据键（Well-Known Dynamic Metadata）：**
Envoy 定义了一组标准命名空间，各内置 filter 按规范写入，便于跨 filter 协作。

### Filter State 对象（Well-Known Filter State Objects）

Filter state 是 per-request 的可共享状态存储，支持序列化（用于日志）和跨 filter 传递。与动态元数据的区别在于 filter state 可存储任意类型对象（不仅是 proto struct）。

### Wasm 扩展

Envoy 支持通过 WebAssembly (Wasm) 编写自定义 filter：

- 支持多种语言编写（C++、Rust、Go 等，编译为 Wasm）
- 在沙箱中运行，安全隔离
- 可访问 HTTP 请求/响应、连接信息、共享数据
- 支持异步操作（HTTP 调用、定时器）
- 可动态加载（通过 remote data source 或 xDS）

```yaml
http_filters:
- name: envoy.filters.http.wasm
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.wasm.v3.Wasm
    config:
      vm_config:
        runtime: "envoy.wasm.runtime.v8"
        code:
          local:
            filename: "/etc/envoy/filter.wasm"
```

### io_uring

在支持的 Linux 内核（5.1+）上，Envoy 可通过 `io_uring` 接口提升 I/O 性能，减少系统调用开销。

### VCL Socket Interface 与 Sockmap

用于高性能场景的特殊 socket 接口：
- **VCL**：Cisco VPP 的 Vector Packet Processing 集成
- **Sockmap**：eBPF sockmap 加速，在同节点通信时可绕过完整网络栈

### 反向隧道（Reverse Tunnels）

允许 Envoy 接受来自上游服务的反向连接，用于防火墙穿透等场景，上游服务主动连接 Envoy 而非被动等待。

### 内部 Listener（Internal Listener）

允许 Envoy 内部的 filter 将流量路由到另一个 Envoy listener，无需经过网络。用于构建复杂的多级 filter 处理管道。

---

## 相关主题

- `03_configuration/12_other_features.md` — 其他特性配置参考
- `03_configuration/05_network_filters.md` — Network filter 列表
- `03_configuration/07_http_filters.md` — HTTP filter 列表
- `01_introduction/07_arch_security.md` — 安全特性架构
