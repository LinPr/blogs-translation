# Architecture - HTTP

Envoy 对 HTTP 协议提供了全面的原生支持，包括 HTTP/1.1、HTTP/2、HTTP/3 和 WebSocket。其 HTTP 子系统围绕一个协议无关的内部编解码 API 构建，使得上层逻辑可以统一处理不同协议版本的流量。

---

## HTTP 连接管理（HTTP Connection Management）

### 核心概念

HTTP 连接管理器（HCM）是 Envoy 的一个 **network filter**，将原始字节流转换为 HTTP 消息和事件（请求头、请求体、trailer）。它处理所有 HTTP 连接的通用功能：

- 访问日志（Access logging）
- 请求 ID 生成
- 分布式追踪（Tracing）
- Header 操作与清洗（sanitizing）
- 路由表管理
- 统计信息收集

### 协议支持

原生支持 HTTP/1.1、HTTP/2、HTTP/3 和 WebSocket。内部使用 HTTP/2 的术语作为协议无关表示层（编解码 API）。

### 请求生命周期

代理从请求头解码后开始：

- **HTTP/2 或 HTTP/3 + 独立半关闭（independent half-close）启用**：流在请求和响应均到达 end-of-stream、且响应为 2xx 时销毁
- **HTTP/1 或禁用独立半关闭**：流在响应完成后即销毁，即使请求未完成（请求会被 reset）

### 路由配置

两种方式：
- **静态定义**：初始配置文件中写死
- **动态 RDS**：通过 Route Discovery Service API 动态获取

---

## HTTP 过滤器（HTTP Filters）

HTTP 过滤器在 HCM 内部构成一个处理链，对 HTTP 消息执行 L7 处理。与 network filter 相比，HTTP filter 可访问完整的 HTTP 语义（headers、body、trailers）。

### 过滤器顺序与条件化

- 过滤器按配置顺序执行
- 支持基于路由的条件化过滤（per-route filter config）
- 过滤器可修改路由决策（filter route mutation）

---

## HTTP 路由（HTTP Routing）

### 概述

Envoy 路由过滤器（router filter）负责高级路由，将请求匹配到上游集群、获取连接池并转发。支持边缘代理和服务网格两种场景。

### 路由匹配能力

- 前缀匹配、精确匹配、安全正则匹配（path）
- 大小写敏感/不敏感匹配
- 任意 Header 匹配
- Cookie 匹配（无需手动解析 `Cookie` header）

### 重写与重定向

- 前缀重写、正则捕获组路径重写
- 自动或显式 Host 重写（基于上游 DNS 名）
- 路径/Host 重定向；TLS 重定向在 virtual host 级别
- 直接响应（`direct_response`）：不经代理直接返回预设响应，支持任意状态码，内容可内联或文件，默认 body 大小限制 4KB

### 超时与重试

- 超时和重试策略可通过 header 或路由配置设定
- 重试默认使用指数退避（可由上游 header 覆盖）
- **所有重试受总请求超时约束**

重试配置关键点：

| 配置 | 行为 |
|------|------|
| max_retries | 不限制绝对次数，受总超时约束 |
| retry_on | 网络失败、5xx、幂等4xx 等条件 |
| retry budgets | 限制并发重试占活跃请求的比例 |
| host selection plugins | 重试时跳过已尝试过的主机 |

### 流量迁移/分流

- **运行时分数迁移（Runtime fraction shifting）**：在两个上游之间按比例切换
- **加权集群分流（Weighted cluster splitting）**：跨多个上游按权重分发

### 请求对冲（Request Hedging）

当配置了对冲策略时，Envoy 同时向多个上游发起请求并返回第一个可接受的响应。当前仅由 per-try 超时触发。原始请求不会被取消——两个请求均在竞速。

### 优先级路由

支持 `default` 和 `high` 两个优先级，每个优先级有独立的连接池和熔断器设置。

### 路由范围（Scoped Routing）

限制 domain/route 搜索空间，每个 `ScopedRouteConfiguration` 将一个计算出的 key 映射到一张路由表。

HCM 使用 `ScopeKeyBuilder` 从请求头中计算 scope key（例如从 header 值按 `;` 分割提取 `key=value` 对）。

```yaml
scope_key_builder:
  fragments:
  - header_value_extractor:
      name: Addr
      element_separator: ";"
      element:
        key: x-foo-key
        separator: "="
```

对于 `Addr: foo=1;x-foo-key=bar`，计算出的 scope key 为 `bar`。

Scoped routes 可通过 `OnDemand` filter 按需加载，并通过 SRDS API 动态管理。

### 通用匹配（Generic Matching / Match Tree）

更强大的路由引擎替代方案。支持对任意 header 进行次线性匹配（原始引擎仅对 `:authority` 有限支持）。

在 virtual host 上指定 `matcher` 替代 `routes`。动作解析为 `Route` 或 `RouteList` proto。

```yaml
matcher:
  matcher_tree:
    input:
      typed_config:
        "@type": ...HttpRequestHeaderMatchInput
        header_name: :path
    exact_match_map:
      map:
        "/new_endpoint/foo":
          action:  # → cluster_0
```

---

## 内部重定向（Internal Redirects）

Envoy 可在内部捕获3xx响应、合成新请求并返回最终响应，无需将重定向暴露给下游。通过 `internal_redirect_policy` 配置。

### 成功重定向的条件

1. 响应码匹配 `redirect_response_codes`（默认302，可选301/302/303/307/308）
2. `location` header 包含合法的完整 URL
3. 请求已完整处理
4. 请求小于 `per_request_buffer_limit_bytes`
5. `allow_cross_scheme_redirect` 为 true 或协议一致
6. 未超过 `max_internal_redirects`
7. 所有 predicate 接受目标路由

### HTTP 303 处理

若原始请求不是 GET/HEAD，则以无 body 的 GET 方式重定向；否则保留原方法。

---

## HTTP 升级（HTTP Upgrades）

- WebSocket over HTTP/2 or HTTP/3 hops
- `CONNECT` 支持
- TCP over HTTP 隧道
- `CONNECT-UDP` 支持
- UDP over HTTP 隧道

---

## 重试插件（Retry Plugins）

### Host Predicates（主机拒绝策略）

所有 predicate 必须接受，才使用该主机：

- **PreviousHostsPredicate**：拒绝已尝试过的主机
- **OmitCanaryHostsPredicate**：拒绝 canary 主机（endpoint 元数据 `canary: true`）
- **OmitHostMetadataConfig**：基于元数据条件拒绝主机

```yaml
retry_host_predicate:
- name: envoy.retry_host_predicates.previous_hosts
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.retry.host.previous_hosts.v3.PreviousHostsPredicate
host_selection_retry_max_attempts: 3
```

### Priority Predicates（优先级调整）

重试时调整优先级负载（只能有一个）：

- **PreviousPrioritiesConfig**：后续重试尝试不同的优先级

---

## 相关主题

- `03_configuration/06_http_conn_manager.md` — HTTP 连接管理器配置参考
- `03_configuration/07_http_filters.md` — HTTP 过滤器列表
- `01_introduction/03_arch_listeners.md` — Listener 和 filter chain
- `01_introduction/05_arch_upstream.md` — 上游集群与负载均衡
