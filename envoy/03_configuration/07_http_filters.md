# HTTP Filters

Envoy 的 HTTP 过滤器（HTTP Filters）是 HTTP 连接管理器（HTTP Connection Manager）内部的核心扩展机制。它们以**过滤器链（filter chain）**的形式串联，每个过滤器按顺序对请求或响应进行处理，实现认证、限流、路由、可观测性等各种功能的模块化组合。HTTP 过滤器是 Envoy 实现高度可组合、可扩展代理能力的基础。

## 架构与过滤器链机制

HTTP 过滤器以有序链的形式运行，每个过滤器可以：

- **透传（pass-through）**：不修改数据，交给下一个过滤器
- **修改（modify）**：更改请求头、响应头或请求/响应体
- **终止（terminate）**：直接返回响应，不再继续向后传递

**Router 过滤器**始终位于链的末尾，作为终止过滤器负责将请求转发给上游服务。这是强制约束，不可更改。

过滤器可操作的数据面：

- 请求头（request headers）
- 请求体（request body）
- 响应头（response headers）
- 响应体（response body）
- 双向（bidirectional）

### Per-Route 配置覆盖

许多过滤器支持**每路由配置覆盖（per-route config）**，允许在不同路由上定制过滤器行为，无需为每种行为创建独立的 Listener 配置。这种设计大幅减少了配置冗余。

### 上游 HTTP 过滤器

部分过滤器也支持作为**上游 HTTP 过滤器（upstream HTTP filters）**使用，应用于上游连接侧，例如 AWS Lambda、AWS Request Signing、Lua、Header Mutation 等。

### 动态元数据（Dynamic Metadata）

过滤器间通信的主要机制是**动态元数据（dynamic metadata）**。一个过滤器可以将提取的信息写入 dynamic metadata，供后续过滤器读取和使用。例如，`header_to_metadata` 提取请求头写入元数据，`rate_limit` 过滤器读取元数据生成限速描述符。

### 条件执行：Composite 与 Filter Chain

标准过滤器链是线性的，无法条件执行。为此，Envoy 提供了两个特殊过滤器：

- **Filter Chain 过滤器**：嵌入一个子过滤器链，支持条件执行，提供独立统计数据
- **Composite 过滤器**：包装另一个过滤器，基于 per-route 配置条件激活

## 全量过滤器分类参考

### AI 与协议类

| 过滤器 | 说明 |
|--------|------|
| **A2A** | Agent-to-agent 协议支持 |
| **AI Protocol Manager** | 管理 AI 特定协议处理 |
| **Model Context Protocol (MCP)** | 支持 pass-through 和聚合 MCP 网关模式，对 MCP 流量执行策略 |
| **MCP Router** | 路由 MCP 请求，提供统计支持 |

### 认证与安全类

| 过滤器 | 说明 |
|--------|------|
| **API Key Auth** | 验证 API Key，支持 per-route 配置 |
| **Basic Auth** | HTTP Basic 认证，支持 per-route 配置 |
| **External Authorization (ext_authz)** | 将认证决策委托给外部服务（gRPC 或 HTTP） |
| **JWT Authentication** | 验证 JWT Token，可配置提取模式 |
| **OAuth2** | 完整 OAuth2 流程，基于 Cookie 的会话管理 |
| **GCP Authentication Filter** | 为上游请求附加 GCP 身份令牌 |
| **CSRF** | 跨站请求伪造防护，支持运行时开关 |
| **Credential Injector** | 向上游请求注入凭据（通用或 OAuth2 客户端凭据） |
| **RBAC** | 基于策略的访问控制，输出动态元数据，支持 per-route 配置 |
| **Upstream RBAC** | 与 RBAC 相同，但应用于上游过滤器链 |

#### ext_authz 安全注意事项

`ext_authz` 过滤器将认证决策委托给外部服务，需特别注意**请求头转发的安全性**：客户端可能伪造本应由 Envoy 设置的头（如 `x-forwarded-for`），配置时务必明确哪些头会被转发给认证服务，防止被绕过。

#### JWT extract-only 模式警告

JWT Authentication 过滤器支持"仅提取（extract-only）"模式，该模式提取 JWT 信息但不进行签名验证。**安全警告**：如果下游代码假定提取的 JWT 字段已经过验证，使用 extract-only 模式可能造成严重安全漏洞，除非明确理解其含义，否则不应使用该模式。

### 限流与流量控制类

| 过滤器 | 说明 |
|--------|------|
| **Rate Limit** | 全局限速，通过外部 Rate Limit Service (RLS)；基于描述符；支持动态元数据和运行时覆盖 |
| **Local Rate Limit** | 单 Envoy 实例本地限速，使用令牌桶；支持描述符；无需外部服务 |
| **Rate Limit Quota** | 基于配额的限速，显式处理故障模式 |
| **Adaptive Concurrency** | 根据延迟测量动态调整并发限制 |
| **Admission Control** | 基于近期成功率拒绝请求，保护过载上游 |
| **Bandwidth Limit** | 限制每个连接/流的带宽 |
| **Bandwidth Share** | 跨连接共享带宽 |

### 可观测性与元数据类

| 过滤器 | 说明 |
|--------|------|
| **Header-To-Metadata** | 将请求头值提取到动态元数据 |
| **Json-To-Metadata** | 将 JSON 请求体字段提取到动态元数据 |
| **Thrift-To-Metadata** | 将 Thrift 字段提取到动态元数据 |
| **SSE-To-Metadata** | 解析 Server-Sent Events，提取数据到元数据；有性能和安全注意事项 |
| **Proto Message Extraction** | 将 proto 消息字段提取到元数据用于可观测性 |
| **IP Tagging** | 根据 IP 范围为请求打标签 |
| **IP Geolocation (Geoip)** | 根据客户端 IP 丰富地理数据；可插拔 provider |
| **gRPC Statistics** | 发出每 RPC 统计数据；支持 Connect RPC |
| **Health Check** | 本地响应健康检查请求，不转发上游 |
| **Tap** | 捕获请求/响应数据用于检查；支持 admin handler、缓冲、流式匹配和采样 |
| **Language** | 从请求头检测请求语言 |

### 转换与操作类

| 过滤器 | 说明 |
|--------|------|
| **Header Mutation** | 添加/删除/修改请求头；支持上游模式；per-route 配置；有安全注意事项 |
| **Transform** | 请求/响应体和头的转换，支持增强替换格式；per-route 配置 |
| **Custom Response Filter** | 用自定义内容覆盖响应 |
| **Set Metadata** | 设置动态元数据，支持合并规则 |
| **Set-Filter-State** | 向 filter state 对象写入值；使用 object/factory key 概念 |
| **Compressor** | 压缩响应（或请求）体；支持多种算法；per-route 配置；处理 ETags |
| **Decompressor** | 解压缩请求/响应体；支持按方向配置 |
| **Fault Injection** | 注入延迟和中止用于测试；可通过 HTTP 头和运行时标志控制 |
| **Buffer** | 在转发前缓冲完整请求体；per-route 配置 |
| **File System Buffer** | 使用磁盘缓冲大型请求体；说明了权衡和内部机制 |
| **Checksum** | 验证请求体校验和 |
| **Proto API Scrubber** | 从 API 请求中删除受限 proto 字段；层级限制规则、字段掩码、matcher 引用 |
| **gRPC-JSON Transcoder** | 将 HTTP/JSON 转换为 gRPC；需要 proto descriptor；可配置路由匹配 |
| **gRPC-JSON Reverse Transcoder** | 反向：gRPC 转 HTTP/JSON |
| **gRPC HTTP/1.1 Bridge** | 将 gRPC 封装在 HTTP/1.1 上；支持 protobuf 升级和忽略查询参数 |
| **gRPC HTTP/1.1 Reverse Bridge** | 为 HTTP/1.1 后端解封 gRPC 帧；支持 per-route 禁用 |
| **gRPC Field Extraction** | 从 gRPC 消息中提取字段 |
| **gRPC-Web** | 将 gRPC-Web 协议转换为标准 gRPC |
| **Connect-gRPC Bridge** | 将 Connect RPC 桥接到 gRPC；支持 HTTP GET |

### 路由与服务发现类

| 过滤器 | 说明 |
|--------|------|
| **Router** | 终止过滤器；处理上游转发、重试、超时；设置/消费特定请求头；统计和运行时配置 |
| **Dynamic Forward Proxy** | 通过 DNS 动态解析上游主机；支持 filter state 主机解析和熔断器 |
| **On-demand VHDS/S-RDS/CDS Updates** | 触发控制平面对虚拟主机、路由、集群的按需更新 |
| **Stateful Session** | 使用 Cookie 或请求头将请求固定到特定上游主机；可插拔会话状态 |
| **Filter Chain** | 嵌入条件执行的子过滤器链；提供统计数据 |
| **Composite Filter** | 包装另一个过滤器实现条件激活（如基于 per-route 配置） |

### AWS 集成类

| 过滤器 | 说明 |
|--------|------|
| **AWS Lambda** | 将请求代理到 Lambda 函数；支持上游过滤器模式；记录凭据 provider 顺序 |
| **AWS Request Signing** | 使用 SigV4 签名请求；凭据 provider 链；上游过滤器模式；区域配置 |
| **AWS EventStream Parser** | 解析 AWS EventStream 二进制帧（用于 Bedrock 流式传输）；有安全注意事项 |

### 其他过滤器

| 过滤器 | 说明 |
|--------|------|
| **CDN-Loop** | 检测并拒绝陷入 CDN 转发循环的请求；记录响应码详情 |
| **Cache Filter** | HTTP 缓存，可插拔存储后端；架构和扩展点有详细说明 |
| **CacheV2 Filter** | 更新的缓存实现，采用相同扩展模型 |
| **CORS** | 跨域资源共享（CORS）策略执行；运行时开关；提供统计数据 |
| **DynamoDB** | DynamoDB 特定请求解析和统计 |
| **File Server** | 直接从 Envoy 提供静态文件服务 |
| **Golang** | 嵌入 Go 插件实现自定义过滤器逻辑；说明插件构建过程和可扩展配置 |
| **Lua** | 嵌入 Lua 脚本实现自定义逻辑；丰富的 API 接口，包括头、缓冲区、元数据、流信息、SSL、统计和虚拟主机对象 |
| **Wasm** | 嵌入 WebAssembly 模块实现自定义过滤器逻辑 |
| **Kill Request** | 收到请求时终止 Envoy worker 进程；可通过请求头触发；用于混沌测试 |
| **Original Source** | 为上游连接保留原始客户端 IP；需要额外的 OS 层配置；有 IP 版本注意事项 |
| **SXG** | 用于 Web 打包的签名交换（Signed Exchanges） |
| **Upstream Codec** | 管理 codec 交互的终止上游过滤器 |

## 配置示例

### 基本过滤器链配置

```yaml
http_filters:
- name: envoy.filters.http.header_to_metadata
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.header_to_metadata.v3.Config
    request_rules:
    - header: x-version
      on_header_present:
        metadata_namespace: envoy.lb
        key: version
        type: STRING
- name: envoy.filters.http.local_ratelimit
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.local_ratelimit.v3.LocalRateLimit
    stat_prefix: http_local_rate_limiter
    token_bucket:
      max_tokens: 10000
      tokens_per_fill: 1000
      fill_interval: 1s
- name: envoy.filters.http.router
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
```

### JWT 认证配置示例

```yaml
http_filters:
- name: envoy.filters.http.jwt_authn
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.jwt_authn.v3.JwtAuthentication
    providers:
      provider_name:
        issuer: https://example.com
        audiences:
        - api.example.com
        remote_jwks:
          http_uri:
            uri: https://example.com/.well-known/jwks.json
            cluster: jwks_cluster
            timeout: 1s
          cache_duration: 300s
    rules:
    - match:
        prefix: /api
      requires:
        provider_name: provider_name
- name: envoy.filters.http.router
```

### External Authorization 配置示例

```yaml
http_filters:
- name: envoy.filters.http.ext_authz
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.ext_authz.v3.ExtAuthz
    grpc_service:
      envoy_grpc:
        cluster_name: ext_authz_cluster
      timeout: 0.5s
    failure_mode_allow: false
    with_request_body:
      max_request_bytes: 8192
      allow_partial_message: true
- name: envoy.filters.http.router
```

## 关键设计原则

### 1. 模块化与可组合性

HTTP 过滤器采用链式设计，每个过滤器专注单一职责（认证、限流、路由等），通过组合实现复杂功能。这种设计避免了功能耦合，开发者可以独立开发、测试、部署新过滤器。

### 2. Per-Route 配置的灵活性

支持 per-route 配置是关键设计理念。在不需要为每种行为创建独立 Listener 的前提下，可以为不同路由定制过滤器行为。例如，某些路由可能需要更严格的限流策略，而其他路由可以宽松对待。

### 3. 动态元数据作为通信机制

过滤器之间不直接耦合，而是通过**动态元数据**共享信息。上游过滤器可以读取下游过滤器写入的元数据。这种解耦设计使得过滤器可以独立演进，同时保持协作能力。

### 4. 运行时标志的动态控制

许多过滤器（如 CORS、CSRF、Fault Injection、Rate Limit）支持运行时标志，允许在不重启 Envoy、不修改配置文件的情况下动态开关功能或调整参数。这对生产环境的灵活控制至关重要。

### 5. 安全性优先

过滤器文档中明确标注了安全注意事项，例如：

- **ext_authz** 明确哪些请求头会被转发给认证服务，防止客户端伪造头绕过认证
- **JWT extract-only 模式**有专门警告，避免下游误用未验证的 JWT 数据
- **Header Mutation** 和 **AWS EventStream Parser** 都记录了安全考量

这种"安全优先"的设计哲学贯穿整个过滤器体系。

### 6. 条件执行与嵌套链

为了突破线性链的限制，Envoy 引入了 **Filter Chain** 和 **Composite** 过滤器，支持条件执行和嵌套过滤器链。这使得复杂的流量控制逻辑成为可能，同时保持配置的清晰性。

## 重要注意事项与最佳实践

### Router 过滤器必须在最后

Router 是终止过滤器，必须位于过滤器链的末尾。这是强制要求，任何试图在 Router 之后添加过滤器的配置都会失败。

### 过滤器顺序影响行为

过滤器的执行顺序直接影响行为结果。例如：

1. 应该先执行认证过滤器（JWT、ext_authz），再执行限流（rate limit）
2. Header-To-Metadata 应该在需要读取元数据的过滤器之前
3. 缓冲类过滤器（Buffer、File System Buffer）会影响整体延迟，需谨慎放置

### 注意性能开销

某些过滤器有显著的性能影响：

- **Buffer** 和 **File System Buffer** 会等待完整请求体，增加延迟
- **Tap** 过滤器捕获完整请求/响应数据，资源消耗高
- **SSE-To-Metadata** 解析 Server-Sent Events 有性能和安全考量
- **Compressor/Decompressor** 对 CPU 有一定消耗

生产环境应根据实际需求权衡功能与性能。

### 使用 Local Rate Limit 降低外部依赖

如果不需要全局一致性的限速，优先使用 **Local Rate Limit** 而非 **Rate Limit**。前者不需要外部 Rate Limit Service，降低了架构复杂度和故障点。

### 善用 Per-Route 覆盖

充分利用 per-route 配置覆盖能力，避免为不同行为创建多个 Listener 或 HTTP Connection Manager。这不仅简化配置，也降低了资源开销。

### 凭据与密钥管理

使用凭据注入类过滤器（Credential Injector、AWS Request Signing、GCP Authentication）时，务必通过 Secret Discovery Service (SDS) 或环境变量安全管理凭据，避免硬编码在配置文件中。

## 扩展机制

Envoy 提供多种方式扩展 HTTP 过滤器功能：

1. **Lua 过滤器**：嵌入 Lua 脚本，适合轻量级、快速迭代的逻辑
2. **Golang 过滤器**：使用 Go 编写插件，性能较好，但需要单独编译
3. **Wasm 过滤器**：使用 WebAssembly，语言中立，隔离性好，是未来推荐方向
4. **Native C++ 过滤器**：最高性能，但需要编译进 Envoy 主程序

选择扩展方式时需要权衡开发效率、运行性能、部署复杂度等因素。

## 相关主题

- **HTTP Connection Manager**：HTTP 过滤器的容器，负责管理过滤器链的生命周期
- **Router 配置**：路由表配置，与 Router 过滤器配合实现流量转发
- **Upstream Clusters**：上游集群配置，Router 过滤器转发的目标
- **Runtime Configuration**：运行时配置，用于动态控制过滤器行为
- **Dynamic Metadata**：动态元数据机制，过滤器间通信的核心
- **External Dependencies**：外部依赖（如 ext_authz、Rate Limit Service）的配置
- **Security Best Practices**：Envoy 安全最佳实践指南
- **Performance Tuning**：性能调优指南，包括过滤器性能优化建议
- **Observability**：可观测性配置，与 Tap、统计类过滤器相关
- **Extending Envoy**：扩展 Envoy 的开发指南（Lua/Golang/Wasm/C++）
