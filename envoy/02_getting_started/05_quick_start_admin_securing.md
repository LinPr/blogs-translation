# Quick Start - Admin & Securing

本文综合介绍 Envoy 的两个核心运维主题：**管理接口（Admin Interface）** 与 **TLS 安全配置（Securing）**。管理接口提供对 Envoy 运行时状态的可观测性与控制能力；安全配置则通过 TLS、mTLS、SNI、证书验证等机制保护上下游流量。两者共同构成生产环境中 Envoy 部署的基础运维体系。

---

## Admin 接口概览

Envoy 的管理接口（admin interface）是一个**可选**的 HTTP 服务，监听在独立端口上，提供以下能力：

- 查看运行时配置（config_dump）
- 查询统计指标（stats）
- 修改服务器行为（如修改日志级别）
- 对流量进行 tap（抓包分析）
- 健康检查端点（/ready）

> **警告：** Admin 接口暴露了服务的内部私有信息，允许运行时修改配置，甚至可以关闭服务器。该接口**没有内置认证机制**，必须通过网络层手段（如绑定 localhost、防火墙规则）限制访问范围。

---

## Admin 接口配置

在 bootstrap 配置的顶层通过 `admin` 字段启用，`address` 指定监听的 socket：

```yaml
admin:
  address:
    socket_address:
      protocol: TCP
      address: 127.0.0.1
      port_value: 9901
```

将 `address` 绑定为 `127.0.0.1` 是最基本的安全实践，确保管理接口只在本机可访问。

### 使用 `allow_paths` 限制暴露的端点

通过 `allow_paths` 字段，可以将管理接口限制为只暴露特定路径，适用于仅需健康检查或部分指标的场景：

```yaml
admin:
  address:
    socket_address:
      protocol: TCP
      address: 127.0.0.1
      port_value: 9901
  allow_paths:
  - exact: /ready
  - prefix: /stats
  profile_path: /tmp/envoy.prof
```

- 使用 `exact` 匹配精确路径（如 `/ready`）
- 使用 `prefix` 匹配前缀路径，适合带查询参数的端点（如 `/stats?filter=...`）
- `profile_path` 指定性能剖析文件的输出路径

---

## `stat_prefix` 配置

`HttpConnectionManager` 的 `stat_prefix` 字段是**必填项**，它作为该 listener 产生的所有统计指标的前缀键，便于在查询 stats 端点时按来源过滤：

```yaml
stat_prefix: ingress_http
```

例如，所有经过该 HCM 的请求统计都会以 `http.ingress_http.` 为前缀，方便区分不同 listener 的流量指标。

---

## Admin 端点：`/config_dump`

`/config_dump` 返回 Envoy 当前完整的运行时配置，格式为 JSON，特别适合在使用动态配置（xDS）时检查当前状态。

列出所有可用的配置类型：

```bash
curl -s http://localhost:9901/config_dump | jq -r '.configs[] | .["@type"]'
```

常见返回类型包括：`BootstrapConfigDump`、`ClustersConfigDump`、`ListenersConfigDump` 等。

查询特定资源，例如动态 listener 的监听地址：

```bash
curl -s http://localhost:9901/config_dump?resource=dynamic_listeners \
  | jq '.configs[0].active_state.listener.address'
```

---

## Admin 端点：`/stats`

Stats 端点以 `key: value` 形式返回指标，key 采用分层的点分格式（dotted keys）。值类型分三种：

| 类型 | 说明 |
|------|------|
| `counter` | 单调递增计数器，如请求总数 |
| `histogram` | 直方图，用于延迟分布等 |
| `gauge` | 可增可减的当前值，如活跃连接数 |

列出所有顶级分类：

```bash
curl -s http://localhost:9901/stats | cut -d. -f1 | sort | uniq
```

使用正则表达式过滤：

```bash
curl -s "http://localhost:9901/stats?filter='^http\.ingress_http'"
```

请求 JSON 格式输出：

```bash
curl -s "http://localhost:9901/stats?filter=http.ingress_http.rq&format=json" | jq '.stats'
```

### Admin Web UI

直接在浏览器访问 `http://localhost:9901` 可以使用图形化界面查看和修改设置与统计数据，适合开发调试场景。

---

## TLS 安全：上下游区分

Envoy 对 TLS 的配置分为两个方向，这是理解 Envoy 安全模型的关键：

| 方向 | 含义 | 配置位置 | TLS Context 类型 |
|------|------|----------|-----------------|
| **Downstream** | 客户端连接到 Envoy | listener 的 `transport_socket` | `DownstreamTlsContext` |
| **Upstream** | Envoy 连接到后端服务 | cluster 的 `transport_socket` | `UpstreamTlsContext` |

> **最佳实践：** 对于不受信任的网络，必须同时启用加密和双向认证（mTLS），并尽可能对证书进行验证。

---

## Downstream TLS 配置（接收客户端连接）

在 listener 上配置 `transport_socket`，使 Envoy 以 TLS 服务端身份运行：

```yaml
transport_socket:
  name: envoy.transport_sockets.tls
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
    common_tls_context:
      tls_certificates:
      - certificate_chain:
          filename: certs/servercert.pem
        private_key:
          filename: certs/serverkey.pem
```

---

## Upstream TLS 配置（连接到后端服务）

在 cluster 上配置 `transport_socket`，使 Envoy 以 TLS 客户端身份连接上游：

```yaml
transport_socket:
  name: envoy.transport_sockets.tls
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
```

---

## 证书验证（Certificate Validation）

**重要：** Envoy 默认**不验证**上游证书。这意味着在没有显式配置的情况下，存在中间人攻击风险。

### 配置 CA 验证 + SAN 匹配

```yaml
typed_config:
  "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
  common_tls_context:
    validation_context:
      trusted_ca:
        filename: certs/cacert.pem
      match_typed_subject_alt_names:
      - san_type: DNS
```

- `trusted_ca`：指定信任的 CA 证书，用于验证对端证书的签发链
- `match_typed_subject_alt_names`：验证证书的 SAN（Subject Alternative Name），防止证书替换攻击

### SAN 验证优先级（从高到低）

1. `auto_san_validation` — 自动从下游请求的 `host`/`:authority` header 推导
2. `auto_sni_san_validation` — 使用发送的 SNI 值进行匹配
3. `match_typed_subject_alt_names` — 显式指定的 SAN 列表

---

## mTLS：强制客户端证书认证（Downstream）

在 `DownstreamTlsContext` 中设置 `require_client_certificate: true`，要求所有连接到 Envoy 的客户端提供有效证书，并可进一步限制允许的 SAN：

```yaml
typed_config:
  "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
  require_client_certificate: true
  common_tls_context:
    validation_context:
      trusted_ca:
        filename: certs/cacert.pem
      match_typed_subject_alt_names:
      - san_type: DNS
        matcher:
          exact: proxy-postgres-frontend.example.com
    tls_certificates:
    - certificate_chain:
        filename: certs/servercert.pem
      private_key:
        filename: certs/serverkey.pem
```

此配置实现了完整的双向 TLS（mTLS）：
- Envoy 向客户端提供服务端证书
- 要求客户端也提供证书
- 仅允许 SAN 精确匹配 `proxy-postgres-frontend.example.com` 的客户端

---

## mTLS：Envoy 连接上游时携带客户端证书

```yaml
typed_config:
  "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
  common_tls_context:
    tls_certificates:
    - certificate_chain:
        filename: certs/clientcert.pem
```

适用于 Envoy 作为服务网格 sidecar 或代理，需要向上游服务证明自身身份的场景。

---

## SNI：单 IP 多 TLS 域名

SNI（Server Name Indication）是 TLS 扩展，允许客户端在握手阶段声明目标域名，服务端据此选择对应的证书，从而在同一 IP 上托管多个 TLS 域名。

### Downstream：基于 SNI 的 filter_chain 选择

```yaml
filter_chain_match:
  server_names:
  - my-service-name.example.com
transport_socket:
  name: envoy.transport_sockets.tls
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
    common_tls_context:
      ...
```

Envoy 根据客户端 TLS Hello 中携带的 SNI 值匹配 `server_names`，选择对应的 filter chain 及证书。

### Upstream：发送 SNI 给上游

```yaml
typed_config:
  "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
  sni: www.envoyproxy.io
```

`sni` 值必须与目标 listener 的 `filter_chain_match.server_names` 匹配。

### SNI 推导优先级（从高到低）

1. `auto_sni` — 自动从下游请求的 `host`/`:authority` header 推导（会覆盖固定的 `sni` 字段）
2. `auto_host_sni` — 使用上游 endpoint 的主机名
3. 固定的 `sni` 字段（在 `UpstreamTlsContext` 中显式指定）

还可以通过 `override_auto_sni_header` 字段指定用于替代 `host`/`:authority` 的自定义 header。

---

## 设计哲学与最佳实践

### Admin 接口

- Admin 接口是**强大但危险**的工具，应视为特权内部端点
- 生产环境中建议使用 `allow_paths` 将暴露面最小化（例如仅暴露 `/ready` 供 Kubernetes liveness probe 使用）
- `stat_prefix` 是必填项，良好的命名规范有助于在多 listener 场景下快速定位指标
- `config_dump` 是排查 xDS 动态配置问题的首选工具

### TLS 安全

- **始终验证上游证书**：不要依赖默认的无验证行为，务必配置 `trusted_ca`
- **配合 SAN 验证**：仅验证 CA 链不足以防止证书替换攻击，应同时验证 SAN
- **凡是自控两端，均应启用 mTLS**：服务网格内部通信、数据库连接等场景应要求双向认证
- **使用 SNI 托管多域名**：避免为每个域名分配独立 IP，SNI 是更经济的方案
- **证书链的完整性由运维人员负责**：Envoy 不会自动轮换证书，需要结合证书管理系统（如 cert-manager、Vault）实现自动化

---

## 相关主题

- [Envoy Admin Interface 完整文档](https://www.envoyproxy.io/docs/envoy/latest/operations/admin)
- [Envoy TLS 配置参考](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/transport_sockets/tls/v3/tls.proto)
- [DownstreamTlsContext API](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/transport_sockets/tls/v3/tls.proto#envoy-v3-api-msg-extensions-transport-sockets-tls-v3-downstreamtlscontext)
- [UpstreamTlsContext API](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/transport_sockets/tls/v3/tls.proto#envoy-v3-api-msg-extensions-transport-sockets-tls-v3-upstreamtlscontext)
- [Bootstrap 配置参考](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/bootstrap/v3/bootstrap.proto)
- [HttpConnectionManager 过滤器](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man)
- [JWT 认证过滤器](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/jwt_authn_filter)
- [RBAC 过滤器](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/rbac_filter)
- [Quick Start 系列其他文档](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/)
