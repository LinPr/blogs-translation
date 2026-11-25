# Architecture - Security

Envoy 提供了一套完整的安全架构，涵盖传输层加密（TLS）、JWT 认证、外部授权（ext_authz）、基于角色的访问控制（RBAC）以及明确的威胁模型。这些机制共同构成了 Envoy 在服务网格和边缘代理场景下的安全基础，支持从数据平面流量保护到扩展插件安全分级的全链路安全能力。

---

## TLS 支持概述

Envoy 支持对下游（Listener）进行 TLS 终止，也支持对上游（Cluster）发起 TLS 连接。核心能力包括：

- **可配置密码套件**：每个 Listener 或 Cluster 均可独立配置允许的加密算法
- **客户端证书（mTLS）**：支持双向 TLS，客户端需提供证书以完成身份验证
- **证书验证**：支持证书链验证、Subject Name 验证、Hash Pinning 以及 CRL（证书吊销列表）检查
- **ALPN**：通过应用层协议协商自动选择 HTTP/1.1 或 HTTP/2
- **SNI**：下游 Listener 和上游连接均支持 Server Name Indication
- **Session 恢复**：通过 TLS session tickets（RFC 5077）实现，在热重启和并行实例之间均有效
- **BoringSSL 私钥方法**：支持异步签名/解密，适用于 TPM 或硬件加速场景
- **OCSP Stapling**：在下游 TLS 上下文中支持 OCSP 装订

### TLS 底层实现

默认使用 **BoringSSL**。可通过 Bazel 构建参数 `--config=openssl` 切换到 OpenSSL，但 OpenSSL 模式存在限制：动态链接（非静态）、不支持 HTTP/3/QUIC，且**不在 Envoy 安全策略的覆盖范围内**。

### FIPS 140-2 合规

构建时使用 `--config=boringssl-fips` 启用 FIPS 模式（仅支持 Linux x86_64）。可通过 `envoy --version` 验证，输出中包含 `BoringSSL-FIPS` 字样。

> **注意**：FIPS 模块合规是必要条件但非充分条件，还需满足算法审批及密钥生成要求。FIPS 构建使用较旧版本的 BoringSSL，不包含最新的 QUIC API。

### 启用证书验证

**默认情况下证书验证是禁用的**，必须在 `validation_context` 中明确配置可信 CA 证书才会启用验证。

下游 Listener 配置示例（启用客户端证书验证）：

```yaml
transport_socket:
  name: envoy.transport_sockets.tls
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
    common_tls_context:
      tls_certificates:
      - certificate_chain: {filename: "certs/servercert.pem"}
        private_key: {filename: "certs/serverkey.pem"}
      validation_context:
        trusted_ca:
          filename: certs/cacert.pem
```

上游 Cluster 配置示例（SAN 验证 + OCSP Staple）：

```yaml
transport_socket:
  name: envoy.transport_sockets.tls
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.UpstreamTlsContext
    common_tls_context:
      tls_certificates:
      - certificate_chain: {"filename": "certs/servercert.pem"}
        private_key: {"filename": "certs/serverkey.pem"}
        ocsp_staple: {"filename": "certs/server_ocsp_resp.der"}
      validation_context:
        match_typed_subject_alt_names:
        - san_type: DNS
          matcher:
            exact: "foo"
        trusted_ca:
          filename: /etc/ssl/certs/ca-certificates.crt
```

> **警告**：仅配置 `trusted_ca` 只会验证证书链，不会验证 Subject Name 或 Hash。通常还需要额外配置 `match_typed_subject_alt_names` 等验证参数。

常见系统 CA 证书路径：

| 系统 | 路径 |
|---|---|
| Debian/Ubuntu | `/etc/ssl/certs/ca-certificates.crt` |
| CentOS/RHEL 7 | `/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem` |
| Fedora/RHEL 6 | `/etc/pki/tls/certs/ca-bundle.crt` |
| OpenSUSE | `/etc/ssl/ca-bundle.pem` |
| FreeBSD | `/usr/local/etc/ssl/cert.pem` |
| OpenBSD | `/etc/ssl/cert.pem` |

### 证书选择机制（下游）

`DownstreamTlsContext` 支持同时加载多个证书（如同时配置 RSA 和 ECDSA），以适配不同 SNI 和客户端能力。

选择逻辑：

1. **精确 SNI 匹配** → 检查 OCSP 策略 + 密钥类型（若客户端支持 P-256/384/521 则优先选择 ECDSA）
2. **通配符匹配**（仅支持一级通配，`*.com` 不匹配 `test.example.com`）
3. 若仍无匹配：使用候选证书，或根据 `full_scan_certs_on_sni_mismatch` 决定是否全量扫描
4. 客户端未发送 SNI → 始终执行全量扫描
5. 全量扫描后无匹配则回退到第一个证书
6. 最终选中的证书必须满足 OCSP 策略，否则拒绝连接

> **注意**：`full_scan_certs_on_sni_mismatch` 默认为 `false`。启用后每次握手的复杂度为 O(n)，在大规模部署时可能成为 DoS 攻击向量。

`UpstreamTlsContext` 只支持单个 TLS 证书。

### Secret Discovery Service（SDS）

证书可以静态配置，也可以通过 SDS 远程获取。SDS 支持通过文件系统或服务端推送实现证书轮转，无需重启 Envoy 进程。

### OCSP Stapling

- 通过 `ocsp_staple` 字段为每个证书提供预计算的 DER 格式 OCSP 响应
- `ocsp_staple_policy` 控制响应缺失或过期时的行为
- 标记为 `must-staple`（RFC 7633）的证书始终要求有效的 OCSP 响应
- 一旦 must-staple 证书的 OCSP 响应过期，Envoy 将停止为新连接使用该证书
- 仅当客户端通过 `status_request` 扩展表明支持时，才会附加 OCSP 响应
- `UpstreamTlsContext` 忽略 OCSP 响应

### 自定义证书验证器

通过 `CertificateValidationContext` 上的 `envoy.tls.cert_validator` 扩展点，可接入自定义验证器。典型用例：在单个 Listener 或 Cluster 上支持多个 SPIFFE 信任域进行对等验证。

### 自定义握手扩展

`CommonTlsContext.custom_handshaker` 允许完全覆盖 SSL 握手行为。实现者可继承 `SslHandshakerImpl` 来避免重新实现完整的 `Ssl::ConnectionInfo` 接口；自定义握手器未声明的能力由默认握手器管理（通过 `HandshakerCapabilities` 声明）。

### TLS 故障排查

TLS 错误在访问日志中通过以下字段记录：
- 上游错误：`UPSTREAM_TRANSPORT_FAILURE_REASON`
- 下游错误：`DOWNSTREAM_TRANSPORT_FAILURE_REASON`

常见错误对照：

| 错误字符串 | 含义 |
|---|---|
| `Secret is not supplied by SDS` | 等待 SDS 提供密钥/证书中 |
| `SSLV3_ALERT_CERTIFICATE_EXPIRED` | 对端证书已过期 |
| `SSLV3_ALERT_CERTIFICATE_UNKNOWN` | 对端证书不在配置的 SPKI 中 |
| `SSLV3_ALERT_HANDSHAKE_FAILURE` | 上游要求客户端证书但未提供 |
| `TLSV1_ALERT_PROTOCOL_VERSION` | TLS 版本不匹配 |
| `TLSV1_ALERT_UNKNOWN_CA` | 对端证书的 CA 不在可信 CA 列表中 |

---

## JWT 认证

Envoy 提供 JWT Authentication HTTP filter，用于验证请求中携带的 JSON Web Token。

### 核心功能

该 filter 依据配置验证 JWT 的签名、受众（audiences）和签发者（issuer）。对于验证失败的请求，可配置为立即拒绝，也可将 JWT payload 传递给后续 filter 做进一步决策。

### 主要特性

- **条件检查**：支持仅对特定路径检查 JWT，从而允许公开端点（无需认证的路径）绕过验证
- **灵活的 JWT 提取方式**：可从请求的多个位置（Header、Query 参数等）提取 JWT，且支持对单个请求组合多个 JWT 需求
- **JWKS 支持**：用于签名验证的 JSON Web Key Set 可以内联在 filter 配置中，也可以通过 HTTP/HTTPS 从远程服务器动态拉取
- **与下游 filter 集成**：验证成功后，JWT 的 Header 和 Payload 可写入 Dynamic State，供后续 filter 使用

JWT 认证基于 RFC 7519（JWT 标准）和 RFC 7517（JWKS 标准）实现。

---

## 外部授权（External Authorization / ext_authz）

`ext_authz` filter 将授权决策委托给外部服务，在请求进入后续 filter 链之前完成鉴权。

### 部署模式

- **Network filter**：未授权的请求导致连接直接关闭
- **HTTP filter**：未授权的请求返回 `403 Forbidden`
- 两种模式可以同时激活

> **最佳实践**：建议将 ext_authz 配置为 filter 链中的**第一个** filter，确保鉴权在任何其他处理之前完成。

### 失败行为控制

通过 `failure_mode_allow` 配置当授权服务不可达时的行为：

- `false`（默认）：授权服务不可达时**拒绝**请求（fail closed，安全优先）
- `true`：授权服务不可达时**放行**请求（fail open，可用性优先）

### 服务发现

授权 Cluster 可以静态定义，也可通过 CDS 动态发现。

### 通信协议

流量上下文以 `CheckRequest` 的形式发送给授权服务，其中携带 `AttributeContext`，包含：

- `AttributeContext.Peer`：对端信息
- `AttributeContext.Request` / `AttributeContext.HttpRequest`：请求详情
- `AttributeContext.TLSSession`：TLS 会话数据

授权服务响应 `CheckResponse`，Envoy 根据结果使用 `OkHttpResponse` 或 `DeniedHttpResponse` 处理请求。

相关配置 API：
- `extensions.filters.network.ext_authz.v3.ExtAuthz`
- `extensions.filters.http.ext_authz.v3.ExtAuthz`

---

## 基于角色的访问控制（RBAC）

RBAC filter 在进程内执行授权检查，基于 filter 配置中定义的策略进行决策，无需调用外部服务。

### 部署模式

- **Network filter**：未授权 → 关闭连接
- **HTTP filter**：未授权 → 返回 `403 Forbidden`
- 两种模式可同时使用

### 规则配置方式

**方式一：Policies（策略列表）**

每个 Policy 对象结合：
- **Permissions**：允许的操作（如 HTTP 方法、路径）
- **Principals**：请求来源（如客户端 TLS 证书中的 URI SAN）

只有当 Permissions 和 Principals **同时匹配**时，Policy 才生效。

**方式二：Matching API**

使用 Matcher 框架替代 Policies 配置。Network 层输入适用于两种 filter 类型；HTTP 层输入仅适用于 HTTP filter。注意：RBAC matcher 扩展与 Matching API **不兼容**。

### Shadow Policy / Shadow Matcher（影子策略）

影子配置以**仅观察模式**运行：只记录统计指标和日志，不实际拒绝流量。适用于在生产环境正式上线前验证新规则的行为。

### CEL 条件表达式

Policy 可附加一个用 Common Expression Language（CEL）编写的可选条件，该条件是 Policy 生效的额外判断依据。

示例：检查 `request.path` 是否以 `/v1/` 开头：

```
request.path.startsWith("/v1/")
```

Envoy 将请求属性暴露给 CEL 表达式使用。大多数属性为可选，具有类型默认值。可通过 `has()` 语法检查属性是否存在，例如：`has(request.referer)`。

---

## 威胁模型（Threat Model）

### 核心安全优先级

Envoy 将**数据机密性和完整性**的损失视为最高优先级安全事项。可用性问题（DoS、资源耗尽）同样严重，尤其是在边缘部署场景中。

安全发布流程在以下情况下触发：
- 任何导致数据机密性或完整性损失的问题
- 影响已加固组件、符合其信任边界，且满足放大倍数阈值（相对于客户端输入，内存或 CPU 消耗放大 100 倍）的可用性问题

暴力破解攻击（放大倍数低于 100 倍）被认为在云/僵尸网络场景中是大概率发生的，会公开处理而非保密，除非对现有部署存在明确风险。

> **重要**：Envoy 默认配置不被认为是可用性安全的。运营者必须**显式配置** watermarks、overload manager 和 circuit breakers。

### 不在范围内的问题

- Debug assertion 失败（在 Release 构建中已编译移除）
- 非 BoringSSL TLS 库的问题
- 仅通过 protobuf 已弃用字段（deprecated 注解）才能复现的问题
- 需要默认值为 `false` 的 runtime flag 才能触发的问题

### 数据平面 vs 控制平面信任模型

- **数据平面**被视为**不可信**环境——不可信的下游客户端和上游服务器是主要威胁向量
- **控制平面**（xDS 管理服务器）通常被视为**可信**，因此针对 xDS 协议的传输层攻击不在考虑范围内
- 但通过 xDS 下发的配置可能来自不可信来源（例如多租户场景下 `RouteConfiguration` 中的 regex），Envoy 应能对此类恶意配置保持健壮性
- 外部调用服务（external auth、rate limiting、credential suppliers）默认被视为可信，除非扩展明确声明否则

### Alpha 特性

Alpha 特性仅在可信部署中受支持，不享有威胁模型保护。

---

## 扩展安全分级（Extension Security Categories）

Envoy 将扩展按安全加固程度分为五个等级：

### `robust_to_untrusted_downstream_and_upstream`
对上下游均具有防护能力，包括：
- 核心 HTTP filter：`envoy.filters.http.router`、`ext_authz`、`ext_proc`、`decompressor`
- 核心 transport socket：TLS、QUIC、raw buffer、ALTS
- 核心 Cluster 类型：static、EDS、DNS 变体
- 负载均衡策略：round robin、maglev、ring hash 等

### `data_plane_agnostic`
不暴露于数据平面攻击向量，包括：
- 资源监控器（heap、CPU、cgroup memory）
- Stat sink（statsd、dog_statsd、metrics_service、OpenTelemetry）
- Watchdog actions

### `robust_to_untrusted_downstream`
对下游具有防护能力，假设上游可信，包括：
- HTTP filter：JWT auth、RBAC、OAuth2、rate limit、fault、CORS、CSRF、compression
- Network filter：HTTP connection manager、TCP proxy、ext_authz、local rate limit
- 访问日志记录器、健康检查器、链路追踪（Datadog、Zipkin、X-Ray）

### `requires_trusted_downstream_and_upstream`
仅在完全可信环境中安全使用，包括：
- 协议专用代理：Redis、Mongo、Thrift、MySQL、Postgres、Dubbo、ZooKeeper
- Dynamic module 扩展（alpha）
- Golang 和 WASM 类 filter
- Tap transport socket、stateful session

### `unknown`
安全姿态尚未评估，包括：
- WASM 类 filter 及运行时（v8、wamr、wasmtime）
- Adaptive concurrency、admission control、bandwidth limit
- 各类 alpha 匹配输入和 MCP 相关 filter
- 新增 AI 相关 filter（`a2a`、`ai_protocol_manager`）

> **注意**：Contrib 扩展不在 Envoy 安全团队的威胁模型覆盖范围内，所有安全说明均为尽力而为（best-effort）。

---

## 动态代码扩展（WASM 和 Lua）

Envoy 支持两种动态加载的代码运行时：

- **Lua**：假设已加载的脚本本身是可信的，在此前提下运行时应能"对不可信数据平面流量保持健壮"
- **WASM**：仍在向类似 Lua 的安全姿态演进中，当前均假设加载的代码本身是可信的

---

## 外部依赖

Envoy 的安全相关外部依赖按类别分组：

| 类别 | 说明 |
|---|---|
| `dataplane_core` | BoringSSL/FIPS 等核心数据平面库 |
| `dataplane_ext` | Brotli、Zstd、Lua、CEL、Hyperscan、Wasmtime/V8/WAMR 等 |
| `controlplane` | xDS 控制平面相关库 |
| `observability_core` | OpenTelemetry、Datadog、Zipkin、SkyWalking 等 |
| `observability_ext` | MaxMind GeoIP 等扩展可观测性库 |
| `api` | gRPC 转码库、Kafka/MySQL/PostgreSQL 代理相关 |

---

## Google Patch Reward Program（PRP）

Envoy 参与 Google Patch Reward Program，面向安全研究人员提供奖励机制，覆盖范围包括：威胁模型范围内的漏洞、执行环境要求、研究目标以及 Docker 镜像使用规范。

---

## 相关主题

- [TLS 配置详解（DownstreamTlsContext / UpstreamTlsContext）](https://www.envoyproxy.io/docs/envoy/latest/api-v3/extensions/transport_sockets/tls/v3/tls.proto)
- [Secret Discovery Service（SDS）](https://www.envoyproxy.io/docs/envoy/latest/configuration/security/secret)
- [JWT Authentication Filter 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/jwt_authn_filter)
- [External Authorization Filter 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/ext_authz_filter)
- [RBAC Filter 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/rbac_filter)
- [Threat Model 详细说明](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/security/threat_model)
- [Extension Security Postures](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/security/security#extension-security-categories)
- [Overload Manager 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/operations/overload_manager/overload_manager)
- [Circuit Breaker 配置](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/circuit_breaking)
- [BoringSSL 错误列表](https://boringssl.googlesource.com/boringssl/+/refs/heads/master/crypto/err/ssl.errordata)
