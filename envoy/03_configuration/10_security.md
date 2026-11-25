# Security Configuration

Envoy 的安全配置核心是 **Secret Discovery Service（SDS，密钥发现服务）**，它提供了一套动态管理 TLS 证书和验证上下文的机制。通过 SDS，运维团队无需重启 Envoy 实例即可完成证书轮换，极大简化了大规模服务网格中证书生命周期的管理。本文档涵盖 SDS 的核心概念、密钥类型、配置方式、轮换机制、按需证书（On-Demand）以及相关统计指标。

---

## 核心概念：为什么需要 SDS

传统方案中，TLS 证书以文件或 Kubernetes Secret 的形式挂载到代理进程，证书过期后需要更新配置并重启代理。在大规模环境中，这会带来以下问题：

- 每次证书轮换都需要滚动重启，影响服务可用性
- 证书分发逻辑分散，难以统一管控
- 私钥需要写入磁盘或挂载到容器，增加泄露风险

SDS 的设计目标是：**由中心化的 SDS 服务端主动推送最新证书到所有 Envoy 实例**，Envoy 无需重启即可立即应用新证书。这与 Envoy 整体的 xDS 动态配置理念一致。

### 初始化行为

SDS 对 Listener 和 Cluster 的初始化有特殊影响：

- **Listener（下游）**：在证书成功获取之前，Listener 不会开放端口监听。若获取失败，端口会打开但所有连接都会被重置。
- **Upstream Cluster（上游）**：在证书成功获取之前，Cluster 不会被标记为活跃。若获取失败，Cluster 虽然活跃，但所有请求会被拒绝。

> **重要约束**：如果一个静态 Cluster 使用了 SDS，其依赖的 SDS Cluster 定义必须在配置文件中位于该 Cluster 之前出现。

---

## 密钥类型（Secret Types）

SDS 支持两种密钥类型，均通过 `SdsSecretConfig` 引用：

| 类型 | Proto 消息 | 用途 |
|------|-----------|------|
| TLS Certificate | `TlsCertificate` | 客户端/服务端证书及私钥 |
| Validation Context | `CertificateValidationContext` | CA 证书包及证书哈希验证 |

### SdsSecretConfig 字段

`SdsSecretConfig` 包含两个字段：

- `name`（必填）：密钥的唯一标识符
- `sds_config`（可选）：若缺省，则从 `bootstrap.static_resources.secrets` 本地解析；若指定，则指向远程 `ConfigSource`（仅支持 gRPC）

在 `CommonTlsContext` 中的挂载方式：

- `tls_certificate_sds_secret_configs`：挂载 TLS 证书
- `validation_context_sds_secret_config`：挂载验证上下文

---

## SDS 服务端（SDS Server）

SDS 服务端必须实现 gRPC `SecretDiscoveryService` 接口，遵循与其他 xDS 协议相同的规范。**SPIRE**（SPIFFE 的参考实现）可作为 Envoy 的开箱即用 SDS 服务端。

### 连接安全要求

SDS 通道本身必须是安全的，否则密钥传输的意义全无。支持三种安全连接方式：

| 方式 | 适用场景 |
|------|---------|
| Unix Domain Socket（UDS） | 同主机部署，最简单 |
| mTLS（双向 TLS） | 跨主机，客户端证书必须静态配置 |
| AWS IAM SigV4 | AWS 环境 |

> **注意**：SDS 的 `api_config_source` 仅支持 gRPC，不支持 REST。

---

## 配置示例

### 示例 1：静态资源密钥（Static Resource Secrets）

证书直接内嵌在 bootstrap 配置中，无需远程获取：

```yaml
static_resources:
  secrets:
    - name: server_cert
      tls_certificate:
        certificate_chain: {filename: certs/servercert.pem}
        private_key: {filename: certs/serverkey.pem}
    - name: validation_context
      validation_context:
        trusted_ca: {filename: certs/cacert.pem}
```

在 Listener 或 Cluster 中通过密钥名称引用，`sds_config` 字段留空（本地解析）：

```yaml
tls_certificate_sds_secret_configs:
  - name: server_cert
```

### 示例 2：远程 SDS 服务端（三种访问方式）

```yaml
# 方式一：通过 mTLS + TCP 连接 SDS 服务端
- name: sds_server_mtls
  transport_socket:
    name: envoy.transport_sockets.tls
    typed_config:
      common_tls_context:
        tls_certificates:
        - certificate_chain: {filename: certs/servercert.pem}
          private_key: {filename: certs/serverkey.pem}

# 方式二：通过 UDS 连接 SDS 服务端
- name: sds_server_uds
  load_assignment:
    endpoints:
    - lb_endpoints:
      - endpoint:
          address:
            pipe: {path: /tmp/uds_path}

# 方式三：Google gRPC 直连 UDS（无需定义 Cluster）
tls_certificate_sds_secret_configs:
- name: client_cert
  sds_config:
    api_config_source:
      api_type: GRPC
      grpc_services:
      - google_grpc:
          target_uri: unix:/tmp/uds_path
```

### 示例 3：文件系统 SDS（Filesystem-based SDS）

用于解决 xDS bootstrap 的"鸡生蛋"问题——SDS 无法管理用于连接自身的证书。此时使用文件路径引用密钥文件：

```yaml
tls_certificate_sds_secret_configs:
  name: tls_sds
  sds_config:
    path_config_source:
      path: /etc/envoy/tls_certificate_sds_secret.yaml
```

被引用的 YAML 文件内容：

```yaml
resources:
- "@type": "type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.Secret"
  name: tls_sds
  tls_certificate:
    certificate_chain: {filename: /certs/sds_cert.pem}
    private_key: {filename: /certs/sds_key.pem}
```

> **最佳实践**：文件系统 SDS 专为 xDS bootstrap 场景设计。对于其他场景，应优先使用 gRPC SDS。

---

## 证书轮换机制（Key Rotation）

SDS 支持两种证书轮换机制：

### gRPC SDS 轮换（推荐）

SDS 服务端主动推送新证书，Envoy 立即应用，无任何中断。这是推荐的生产环境方式。

### 文件系统轮换

适用于无法使用 gRPC SDS 的场景（如 bootstrap 阶段）。Envoy 使用 **inotify** 监视证书文件所在目录，当检测到文件移动（move）事件时重新加载证书。

默认监视目录为证书文件所在的目录，但可通过 `watched_directory` 字段覆盖，指定到父目录，从而支持 **符号链接原子替换（symlink-swap）**：

```yaml
tls_certificate:
  certificate_chain: {filename: /certs/current/sds_cert.pem}
  private_key: {filename: /certs/current/sds_key.pem}
  watched_directory: {path: /certs}   # 监视父目录，支持原子符号链接替换
```

对应的轮换命令：

```bash
ln -s <新证书目录路径> /certs/new && mv -Tf /certs/new /certs/current
```

> **设计原因**：直接原地替换文件（in-place replacement）无法保证原子性，可能导致 Envoy 读取到部分写入的证书。通过符号链接交换（symlink-swap）可以确保 Envoy 要么读到旧证书，要么读到完整的新证书，避免中间状态。

---

## 按需证书（On-Demand Certificates）

### 概念

默认情况下，SDS 会阻塞 Listener/Cluster 初始化，直到证书获取完毕。**On-Demand 模式**反转了这一行为：

1. 立即接受连接
2. 暂停 TLS 握手
3. 发起 SDS 请求（使用 SNI 或 filter state 推导密钥名称）
4. 证书到达后恢复握手

### 使用场景

多租户部署中，一个 Listener 需要为大量不同的域名/客户提供各自的 TLS 证书，不适合在启动时预加载全部证书。

### 约束与注意事项

- 应使用 `DELTA_GRPC`（而非 `GRPC`）协议类型，以便密钥被移除时能真正取消订阅
- **当前不支持 Session Resumption（会话恢复）**
- 父 TLS 上下文的设置（如 validation context）同样适用于按需证书

### Certificate Mapper 选项

| Mapper 类型 | 说明 |
|------------|------|
| `sni` | 使用 SNI 字段作为密钥名称 |
| `static_name` | 硬编码名称 |
| `filter_state_override` | 从下游 filter state 读取名称（用于上游 Cluster） |

### 下游配置示例（SNI Mapper）

```yaml
common_tls_context:
  custom_tls_certificate_selector:
    name: on-demand
    typed_config:
      "@type": ...on_demand_secret.v3.Config
      config_source:
        api_config_source:
          api_type: DELTA_GRPC
          grpc_services:
          - envoy_grpc: {cluster_name: some_xds_cluster}
      certificate_mapper:
        name: sni
        typed_config:
          "@type": ...cert_mappers.sni.v3.SNI
          default_value: "default_host"
      prefetch_secret_names:
      - default_host
disable_stateless_session_resumption: true
disable_stateful_session_resumption: true
```

---

## 统计指标（Statistics）

### 下游统计（Listener）

前缀：`listener.<LISTENER_IP>.server_ssl_socket_factory.*`

| 指标名 | 说明 |
|--------|------|
| `ssl_context_update_by_sds` | 通过 SDS 更新 SSL 上下文的次数 |
| `downstream_context_secrets_not_ready` | 因证书未就绪而重置的连接数 |

### 上游统计（Cluster）

前缀：`cluster.<CLUSTER_NAME>.client_ssl_socket_factory.*`

| 指标名 | 说明 |
|--------|------|
| `ssl_context_update_by_sds` | 通过 SDS 更新 SSL 上下文的次数 |
| `upstream_context_secrets_not_ready` | 因证书未就绪而拒绝的请求数 |

### SDS 密钥统计

前缀：`sds.<SECRET_NAME>.*`

包含标准 xDS 订阅统计指标，以及：

| 指标名 | 说明 |
|--------|------|
| `key_rotation_failed` | 文件系统轮换（SDS 更新之外）失败次数 |

### On-Demand 统计

前缀：`listener.<stat_prefix>.on_demand_secret.*` / `cluster.<stat_prefix>.on_demand_secret.*`

| 指标名 | 说明 |
|--------|------|
| `cert_requested` | 证书请求次数 |
| `cert_updated` | 证书成功更新次数 |
| `cert_active` | 当前活跃的按需证书数量 |

---

## 最佳实践与注意事项

1. **优先使用 gRPC SDS**：除 bootstrap 阶段外，始终优先选择 gRPC SDS 而非文件系统 SDS，以获得更好的实时性和可靠性。

2. **保障 SDS 传输安全**：SDS 通道必须加密（UDS、mTLS 或 IAM），否则传输过程中私钥面临泄露风险，完全失去使用 SDS 的意义。

3. **静态 Cluster 声明顺序**：如果静态 Cluster 使用了 SDS，其依赖的 SDS Cluster 必须在配置中先声明。

4. **文件轮换使用 symlink-swap**：文件系统轮换时配置 `watched_directory` 指向父目录，使用 `mv -Tf` 原子替换符号链接，避免读取到不完整证书。

5. **On-Demand 必须用 DELTA_GRPC**：确保密钥删除事件能正确传达，防止资源泄漏。

6. **On-Demand 需禁用会话恢复**：当前实现不支持 Session Resumption，务必显式禁用：
   ```yaml
   disable_stateless_session_resumption: true
   disable_stateful_session_resumption: true
   ```

7. **SDS 不支持 REST**：`api_config_source` 中的 `api_type` 必须为 `GRPC` 或 `DELTA_GRPC`。

---

## 相关主题

- [TLS 配置概览](https://www.envoyproxy.io/docs/envoy/latest/configuration/security/tls) — CommonTlsContext、UpstreamTlsContext、DownstreamTlsContext 的详细配置
- [xDS 协议](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xDS_protocol) — SDS 所遵循的 xDS 通用协议规范
- [Listener 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/listeners) — 下游 TLS 与 SDS 的集成配置
- [Cluster 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/upstream/cluster_manager/cluster) — 上游 TLS 与 SDS 的集成配置
- [SPIFFE/SPIRE](https://spiffe.io/) — 可用作 Envoy SDS 服务端的身份认证框架
- [Bootstrap 配置](https://www.envoyproxy.io/docs/envoy/latest/configuration/overview/bootstrap) — `static_resources.secrets` 的完整 bootstrap 配置参考
- [统计指标参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/security/secret#statistics) — SDS 相关统计指标的完整列表
