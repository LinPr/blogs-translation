# HTTP Connection Manager - Configuration Reference

HTTP Connection Manager（HCM）是 Envoy 最核心的 network filter，将原始 TCP 字节流转换为完整的 HTTP 语义处理。几乎所有 HTTP 代理功能都通过 HCM 及其内部 HTTP filter chain 实现。

---

## HCM 在 Listener 中的位置

HCM 作为 network filter 配置在 listener 的 filter chain 中：

```yaml
listeners:
- name: http_listener
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 8080
  filter_chains:
  - filters:
    - name: envoy.filters.network.http_connection_manager
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
        stat_prefix: ingress_http
        codec_type: AUTO          # 自动检测 HTTP/1.1 或 HTTP/2
        route_config: ...
        http_filters: ...
```

---

## 路由与流量控制

### 路由匹配（Route Matching）

请求按以下顺序匹配：
1. 虚拟主机（virtual host）：基于 `:authority` / `Host` header
2. 路由规则：在匹配的 virtual host 中按顺序匹配

支持的匹配类型：
- **前缀匹配（prefix）**：`:path` 以指定字符串开头
- **精确匹配（path）**：`:path` 完全匹配
- **安全正则匹配（safe_regex）**：正则表达式匹配，防止 ReDoS
- **Header 匹配**：任意 header 的存在、值、范围等

### 流量迁移/分流

**运行时分数迁移（两个集群之间）：**
```yaml
routes:
- match:
    prefix: /
    runtime_fraction:
      default_value:
        numerator: 50
        denominator: HUNDRED
  route:
    cluster: new_service
- match:
    prefix: /
  route:
    cluster: old_service
```

**加权集群分流（多个集群）：**
```yaml
route:
  weighted_clusters:
    clusters:
    - name: cluster_a
      weight: 80
    - name: cluster_b
      weight: 20
```

---

## Header 处理

### 伪 Header（Pseudo-headers）

Envoy 内部使用 HTTP/2 伪 header 语义（`:scheme`、`:path`、`:method`、`:authority`）处理所有协议。

### Envoy 专用 Header（x-envoy-*）

| Header | 方向 | 用途 |
|--------|------|------|
| `x-envoy-upstream-service-time` | 响应 | 上游处理时间（ms） |
| `x-envoy-overloaded` | 响应 | 触发了熔断 |
| `x-envoy-retry-on` | 请求 | 覆盖重试策略 |
| `x-envoy-max-retries` | 请求 | 覆盖最大重试次数 |
| `x-envoy-upstream-rq-timeout-ms` | 请求 | 覆盖超时（ms） |
| `x-envoy-expected-rq-timeout-ms` | 请求 | Envoy 设置，告知上游期望超时 |
| `x-envoy-immediate-health-check-fail` | 响应 | 上游通知立即标记健康检查失败 |
| `x-envoy-original-url` | 内部重定向 | 保存原始 URL |

### 转发 Header

- `x-forwarded-for`：记录请求经过的所有代理 IP
- `x-forwarded-proto`：记录原始请求的协议（http/https）
- `x-request-id`：请求唯一标识（用于追踪和日志关联）

### Header 清洗（Header Sanitizing）

HCM 会清洗可能影响安全的 header（如 `x-envoy-*` 内部 header），防止下游客户端伪造。`internal_address_config` 和 `skip_xff_append` 等选项控制具体行为。

### Header 大小写格式化

HTTP/1.1 header 名称的大小写格式化：
- **无状态格式化（Stateless formatters）**：按规则转换（如首字母大写）
- **有状态格式化（Stateful formatters）**：保留原始客户端发来的大小写

### 自定义请求/响应 Header

在路由或虚拟主机级别添加/删除 header：
```yaml
virtual_hosts:
- name: my_service
  response_headers_to_add:
  - header:
      key: x-custom-header
      value: my-value
  request_headers_to_remove:
  - x-internal-debug
```

---

## 本地响应修改（Local Reply Modification）

修改 Envoy 内部生成的错误响应（如路由未找到、超时等）的内容和格式：

```yaml
local_reply_config:
  mappers:
  - filter:
      status_code_filter:
        comparison:
          op: EQ
          value:
            default_value: 404
            runtime_key: not_found_code
    status_code: 200
    body:
      inline_string: '{"error": "not found"}'
    headers_to_add:
    - header:
        key: content-type
        value: application/json
```

---

## 可观测性

### 统计指标

HCM 生成丰富的统计指标，以 `stat_prefix` 为前缀：

**连接统计（`<stat_prefix>.`）：**
- `downstream_cx_total` — 总连接数
- `downstream_cx_active` — 活跃连接数
- `downstream_cx_http1_total` / `downstream_cx_http2_total` — 按协议分类
- `downstream_cx_destroy_remote_with_active_rq` — 带活跃请求的远端断开

**请求统计：**
- `downstream_rq_total` — 总请求数
- `downstream_rq_active` — 活跃请求数
- `downstream_rq_http1_total` / `downstream_rq_http2_total`
- `downstream_rq_2xx` / `downstream_rq_4xx` / `downstream_rq_5xx`
- `downstream_rq_timeout` — 超时请求数

**Per User-Agent 统计：**
通过 `user_agent` 配置启用，按 User-Agent 字符串分类统计。

### 运行时（Runtime）

HCM 支持通过运行时覆盖部分行为，例如：
- `http_connection_manager.normalize_path` — 路径规范化
- `http_connection_manager.path_with_escaped_slashes_action` — 转义斜杠处理

---

## 服务发现（RDS / VHDS）

### RDS（Route Discovery Service）

动态路由配置，替代静态 `route_config`：

```yaml
rds:
  config_source:
    api_config_source:
      api_type: GRPC
      grpc_services:
      - envoy_grpc:
          cluster_name: xds_cluster
  route_config_name: my_route_config
```

**RDS 统计指标：**
- `rds.<route_config_name>.update_attempt`
- `rds.<route_config_name>.update_success`
- `rds.<route_config_name>.update_failure`
- `rds.<route_config_name>.version` — 当前配置版本

### VHDS（Virtual Host Discovery Service）

在 RDS 之上的增量虚拟主机动态配置，适用于虚拟主机数量极大、频繁变化的场景。

命名规范：`<route_config_name>/<virtual_host_name>`

资源订阅模型：按需（on-demand）请求单个虚拟主机配置，而非批量获取全部。

---

## 重要配置字段

### 编解码器设置

```yaml
codec_type: AUTO           # AUTO / HTTP1 / HTTP2 / HTTP3
http2_protocol_options:
  max_concurrent_streams: 100
  initial_stream_window_size: 65535
  initial_connection_window_size: 1048576
```

### 请求/连接超时

```yaml
stream_idle_timeout: 5m   # 流空闲超时（默认5分钟）
request_timeout: 0s        # 整个请求超时（0=禁用）
request_headers_timeout: 10s  # 请求头接收超时
drain_timeout: 5s          # GOAWAY 到连接关闭的超时
delayed_close_timeout: 1s  # 半关闭后等待时间
```

### 路径处理

```yaml
normalize_path: true        # 规范化 URL 路径（推荐）
merge_slashes: true         # 合并连续斜杠
path_with_escaped_slashes_action: UNESCAPE_AND_FORWARD
```

### 请求 ID 生成

```yaml
request_id_extension:
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.request_id.uuid.v3.UuidRequestIdConfig
    use_request_id_for_trace_sampling: true
```

### HTTP Filter Chain

```yaml
http_filters:
- name: envoy.filters.http.router    # 必须是最后一个 filter
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
```

常见 filter 配置顺序：
1. ext_authz（外部认证）
2. ratelimit（限速）
3. fault（故障注入，用于测试）
4. router（路由，必须最后）

### 追踪（Tracing）

```yaml
tracing:
  provider:
    name: envoy.tracers.zipkin
    typed_config:
      "@type": type.googleapis.com/envoy.config.trace.v3.ZipkinConfig
      collector_cluster: zipkin
      collector_endpoint: "/api/v2/spans"
      collector_endpoint_version: HTTP_JSON
  random_sampling:
    value: 1.0    # 采样率（百分比）
  custom_tags:
  - tag: my_tag
    literal:
      value: my_value
```

支持的追踪系统：Zipkin、Jaeger、Datadog、OpenTelemetry、SkyWalking、AWS X-Ray。

---

## 响应码详情（Response Code Details）

HCM 在内部为每个响应记录详细的响应原因（response code details），可在访问日志中通过 `%RESPONSE_CODE_DETAILS%` 获取，用于调试：

| 响应码详情 | 含义 |
|----------|------|
| `via_upstream` | 来自上游的正常响应 |
| `route_not_found` | 没有匹配的路由 |
| `request_overall_timeout` | 请求总超时 |
| `upstream_reset_before_response_started` | 上游在响应前 reset |
| `http1.codec_error` | HTTP/1.1 解析错误 |
| `http2.too_many_headers` | HTTP/2 header 数量超限 |

---

## 相关主题

- `01_introduction/04_arch_http.md` — HTTP 架构概述
- `03_configuration/07_http_filters.md` — HTTP filter 详细列表
- `03_configuration/03_listeners.md` — Listener 配置
- `03_configuration/02_xds_api.md` — RDS/VHDS xDS API 配置
- `05_faq/03_debugging.md` — 常见 HTTP 问题调试
