# Certificate Management

Envoy 提供了灵活的证书管理机制，支持静态配置和动态加载两种方式。证书管理是 TLS/SSL 通信的核心，直接影响到服务的安全性和运维便利性。本文详细介绍 Envoy 中证书的配置方法、轮换机制以及最佳实践。

## 证书管理的两种核心方式

Envoy 支持两种主要的证书管理方式，各有其适用场景和权衡。

### 1. 静态证书配置 (Static Certificate Configuration)

静态证书通过 `CommonTlsContext` 在配置文件中引用。这种方式简单直观，但存在操作上的限制：

**关键特性：**
- 证书**不会自动重新加载** (will not reload automatically)
- 证书更新需要以下操作之一：
  - 重启整个代理进程
  - 重新加载引用该证书的特定 clusters 或 listeners
- **推荐做法**：使用热重启 (hot restart) 机制来更新证书，避免流量中断

**适用场景：**
- 证书更新频率低的环境
- 简单的部署架构
- 对动态性要求不高的场景

**局限性：**
静态证书的最大问题是缺乏灵活性。每次证书更新都需要人工干预，这在需要频繁轮换证书的环境中（如短期证书、自动化 PKI 系统）会带来运维负担。虽然热重启可以缓解这个问题，但相比原生的动态加载机制，仍然增加了操作复杂度。

### 2. Secret Discovery Service (SDS)

SDS 提供了更动态的证书管理能力，是生产环境的推荐方案。SDS 有两种实现方式：

#### 基于文件的 SDS (File-based SDS)

证书以文件形式存储，当**父目录被移动**时自动触发重新加载。这种机制利用了文件系统的原子性操作。

**配置示例：**

```yaml
static_resources:
  secrets:
    - name: server_cert
      tls_certificate:
        certificate_chain:
          filename: certs/servercert.pem
        private_key:
          filename: certs/serverkey.pem
```

**原子轮换模式（使用符号链接）：**

```yaml
tls_certificate:
  certificate_chain:
    filename: /certs/current/sds_cert.pem
  watched_directory:
    path: /certs
```

执行轮换：
```bash
ln -s <new secrets path> /certs/new && mv -Tf /certs/new /certs/current
```

这种模式利用符号链接的原子性保证证书更新的一致性，避免出现部分写入或不一致状态。

#### 外部 SDS 服务器 (External SDS Server)

通过 gRPC 从外部 SDS 服务器动态获取证书，实现集中式证书分发。

**配置示例：**

```yaml
tls_certificate_sds_secret_configs:
- name: server_cert
  sds_config:
    api_config_source:
      api_type: GRPC
      grpc_services:
      - envoy_grpc:
          cluster_name: sds_server_mtls
```

**SDS 服务器要求：**
- 必须实现 `SecretDiscoveryService` gRPC 服务
- 与 SDS 服务器的连接必须是安全的（Unix Domain Socket 或 mTLS）
- 支持的认证方式：mTLS 或 AWS IAM SigV4

## SDS 工作机制

### 初始化行为

SDS 的初始化过程对服务启动有直接影响：

**Listener 行为：**
- 配置了 SDS 证书的 listener 在成功获取证书之前**不会激活或打开端口**
- 如果证书获取失败，listener 会打开端口但会重置所有连接
- 这种设计避免了使用无效证书接受连接的风险

**Cluster 行为：**
- 类似 listener，在证书到达之前会拒绝请求
- 保证不会使用未配置的证书发起上游连接

### 证书轮换支持

SDS 支持以下类型的证书动态轮换：
- `TlsCertificate` - 服务端/客户端证书和私钥
- `CertificateValidationContext` - CA 证书和验证规则

**默认监控行为：**
对于路径 `/foo/bar/baz/cert.pem`，Envoy 会监控目录 `/foo/bar/baz` 的文件系统移动事件。这要求证书更新必须通过目录级别的原子操作完成，而不是直接覆盖文件。

### 文件系统路径配置的证书轮换

对于 xDS 连接，可以通过文件系统路径配置实现自动轮换：

```yaml
sds_config:
  path_config_source:
    path: /etc/envoy/tls_certificate_sds_secret.yaml
```

## 按需证书获取 (On-Demand Certificates)

对于多租户场景，Envoy 支持在 TLS 握手期间根据 SNI 等字段按需获取证书：

```yaml
custom_tls_certificate_selector:
  name: on-demand
  typed_config:
    "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.cert_selectors.on_demand_secret.v3.Config
    certificate_mapper:
      name: sni
      typed_config:
        "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.cert_mappers.sni.v3.SNI
```

**重要特性：**
- 暂停 TLS 握手以获取证书，然后恢复握手
- 应使用 `DELTA_GRPC` 以正确处理 secret 删除管理
- 当前**不支持会话恢复** (session resumption)
- 必须禁用无状态和有状态会话恢复

**适用场景：**
- 大规模多租户环境，每个租户有独立证书
- 证书数量庞大，无法全部预加载
- 需要根据请求特征动态选择证书

**性能考虑：**
按需获取会增加首次连接的延迟，因为需要暂停握手等待证书。对于高频访问的域名，考虑预加载证书或使用缓存机制。

## TLS 参数配置

`TlsParameters` 控制协议版本和密码套件协商：

```yaml
tls_parameters:
  tls_minimum_protocol_version: TLSv1_2
  tls_maximum_protocol_version: TLSv1_3
  cipher_suites:
    - "[ECDHE-ECDSA-AES128-GCM-SHA256|ECDHE-ECDSA-CHACHA20-POLY1305]"
    - ECDHE-RSA-AES256-GCM-SHA384
  ecdh_curves:
    - X25519
    - P-256
```

**默认行为：**
- 客户端和服务端的最小版本默认为 TLSv1_2
- 客户端最大版本默认为 TLSv1_2，服务端为 TLSv1_3

## 证书验证上下文 (CertificateValidationContext)

配置对等证书的验证规则，这是保证通信安全的关键：

```yaml
validation_context:
  trusted_ca:
    filename: /etc/envoy/certs/ca.crt
  match_typed_subject_alt_names:
    - san_type: DNS
      matcher:
        exact: "api.example.com"
  verify_certificate_spki:
    - "NvqYIYSbgK2vCJpQhObf77vv+bQWtc5ek5RIOwPiC9A="
  crl:
    filename: /etc/envoy/certs/revoked.pem
  trust_chain_verification: VERIFY_TRUST_CHAIN
  only_verify_leaf_cert_crl: false
  max_verify_depth: 3
  allow_expired_certificate: false
```

**关键配置项：**

- `trusted_ca` - 受信任的 CA 证书，必须配置
- `match_typed_subject_alt_names` - SAN (Subject Alternative Name) 匹配规则
- `verify_certificate_spki` - SPKI (Subject Public Key Info) 固定
- `crl` - 证书吊销列表

**安全最佳实践：**

1. **SAN 验证不足以保证安全**：仅配置 SAN 匹配不足以验证证书的可信性，必须配合 `trusted_ca`
2. **优先使用 SPKI 固定**：相比完整证书哈希固定，SPKI 固定更灵活。使用相同密钥更新证书时，SPKI 保持不变，无需更新固定值
3. **CRL 的链完整性**：如果为链中任何 CA 提供了 CRL，则该链中的所有 CA 都需要 CRL，除非设置 `only_verify_leaf_cert_crl: true`

## 私钥提供者 (PrivateKeyProvider)

对于硬件支持或异步密钥操作（如 TPM），可以使用私钥提供者：

```yaml
private_key_provider:
  provider_name: my_tpm_provider
  typed_config:
    "@type": type.googleapis.com/...
  fallback: true  # 如果提供者不可用，回退到 BoringSSL
```

这种机制支持将私钥存储在硬件安全模块 (HSM) 中，提高密钥安全性。

## PKCS12 格式支持

除了分离的证书链和私钥文件，Envoy 也支持 PKCS12 格式：

```yaml
tls_certificates:
  - pkcs12:
      filename: /etc/envoy/certs/server.p12
    password:
      inline_string: "p12-password"
```

**注意**：不能同时配置 `pkcs12` 和 `certificate_chain` + `private_key`。

## 监控指标 (Statistics)

### 下游指标（Listener 命名空间）

- `ssl_context_update_by_sds` - SSL 上下文更新次数
- `downstream_context_secrets_not_ready` - 因证书缺失而重置的连接数

### 上游指标（Cluster 命名空间）

- `ssl_context_update_by_sds` - SSL 上下文更新次数
- `upstream_context_secrets_not_ready` - 因证书缺失而拒绝的连接数
- `key_rotation_failed` - 文件系统轮换失败次数

### 按需证书指标

- `cert_requested` - 证书请求次数
- `cert_updated` - 证书更新次数
- `cert_active` - 活跃证书数量

这些指标对于监控证书轮换的健康状况至关重要，建议设置告警规则。

## 合规策略 (Compliance Policies)

Envoy 内置三种合规策略，可通过 `compliance_policies` 应用并覆盖其他 TLS 参数：

- **FIPS_202205** — TLS 1.2/1.3，AES-GCM 密码套件，P-256/P-384 曲线
- **CNSA1_202603** — TLS 1.2/1.3，仅 AES-256-GCM，ML-KEM-1024 或 P-384
- **CNSA2_202603** — 仅 TLS 1.3，AES-256-GCM，ML-KEM-1024，P-384 签名

这些策略用于满足特定的安全合规要求，如美国联邦信息处理标准 (FIPS) 或商业国家安全算法 (CNSA)。

## 设计决策的原因

### 为什么 SDS 优于静态配置？

1. **零停机更新**：证书轮换无需重启或重新加载，避免流量中断
2. **自动化友好**：支持与自动化 PKI 系统（如 cert-manager、Vault）集成
3. **集中管理**：外部 SDS 服务器允许统一管理大规模部署的证书
4. **缩短证书生命周期**：自动轮换使得使用短期证书成为可能，提高安全性

### 为什么监控父目录而不是文件本身？

文件系统的 inode 通知机制在文件被覆盖写入时可能产生竞态条件。通过监控父目录的移动事件，结合原子性的目录操作（如 `mv`），可以保证 Envoy 在证书完全写入后才进行加载，避免加载不完整或损坏的证书。

### 为什么按需证书不支持会话恢复？

按需证书在握手期间动态获取，会话恢复需要缓存证书信息。如果证书在两次连接之间发生变化，会话恢复可能使用过期的证书信息，导致安全问题。因此当前实现禁用了会话恢复以保证安全性。

## 最佳实践

1. **生产环境使用 SDS**：除非有特殊限制，应优先使用 SDS 而非静态证书配置
2. **使用原子操作进行证书轮换**：通过符号链接和 `mv` 命令确保更新的原子性
3. **监控证书过期时间**：设置提前告警，避免证书过期导致服务中断
4. **启用详细的验证规则**：配置 SAN 匹配、SPKI 固定等增强安全性
5. **测试证书轮换流程**：在生产环境前验证证书轮换是否能正常工作
6. **保护 SDS 连接**：确保 SDS 服务器连接使用 mTLS 或 UDS，防止证书泄露
7. **监控相关指标**：跟踪 `ssl_context_update_by_sds` 和轮换失败指标

## 相关主题

- **CommonTlsContext API 参考** - TLS 上下文的完整 API 文档
- **Hot Restart 架构** - Envoy 的热重启机制详解
- **Secret Discovery Service 配置** - SDS 的详细配置指南
- **UpstreamTlsContext 和 DownstreamTlsContext** - 上游和下游 TLS 配置
- **Traffic Tapping** - 流量捕获和分析
- **Performance** - Envoy 性能优化
- **TLS Inspector Listener Filter** - 基于 SNI 的路由
- **Certificate Validation Context** - 证书验证的高级配置
