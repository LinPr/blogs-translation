# xDS API & Management Server

本文档综合整理 Envoy 的 xDS API 端点、Management Server 交互机制以及扩展配置（Extension Configuration）三部分内容。xDS（发现服务）是 Envoy 与控制平面之间的核心通信协议，支持动态下发 Listener、Cluster、Endpoint、Route、Secret 等各类配置资源，是实现服务网格动态管控的基础。

---

## xDS API 概述

xDS 是 Envoy 与管理服务器（Management Server）之间的一套资源发现协议。Envoy 作为客户端，向管理服务器发送 `DiscoveryRequest`，管理服务器返回 `DiscoveryResponse`。协议支持 gRPC 流式传输和 REST-JSON 两种传输方式，当前推荐使用 v3 transport API。

---

## gRPC 流式端点

当在 bootstrap 配置中填写对应字段后，Envoy 会作为 gRPC 客户端连接到以下端点：

| 端点 | 触发配置字段 | Proto 定义 |
|---|---|---|
| `ClusterDiscoveryService/StreamClusters` | `dynamic_resources.cds_config` | cds.proto |
| `EndpointDiscoveryService/StreamEndpoints` | `eds_cluster_config.eds_config` | eds.proto |
| `ListenerDiscoveryService/StreamListeners` | `dynamic_resources.lds_config` | lds.proto |
| `RouteDiscoveryService/StreamRoutes` | `HttpConnectionManager.rds` | rds.proto |
| `ScopedRoutesDiscoveryService/StreamScopedRoutes` | `HttpConnectionManager.scoped_routes` | srds.proto |
| `SecretDiscoveryService/StreamSecrets` | `SdsSecretConfig` 消息内（如 `CommonTlsContext`） | sds.proto |
| `RuntimeDiscoveryService/StreamRuntime` | `rtds_layer` 字段 | rtds.proto |

所有 gRPC 流式端点均使用 `api_type: GRPC`，并通过 `grpc_services` 块指向一个 `envoy_grpc` cluster。典型配置示例：

```yaml
api_config_source:
  api_type: GRPC
  grpc_services:
  - envoy_grpc:
      cluster_name: xds_cluster
```

---

## REST 端点

对于不支持或不便使用 gRPC 的场景，xDS 同样支持 REST-JSON 轮询方式：

| 端点 | 使用场景 |
|---|---|
| `POST /v3/discovery:clusters` | `cds_config` 设置 `api_type: REST` |
| `POST /v3/discovery:endpoints` | `eds_config` 设置 `api_type: REST` |
| `POST /v3/discovery:listeners` | `lds_config` 设置 `api_type: REST` |
| `POST /v3/discovery:routes` | `rds` 配置设置 `api_type: REST` |

REST 配置示例：

```yaml
api_config_source:
  api_type: REST
  cluster_names: [some_xds_cluster]
```

**重要行为说明：** 管理服务器必须返回 HTTP 200 并附带 `DiscoveryResponse`。若配置相对于 Envoy 客户端所提供的版本未发生变化，服务器可返回空 body 并附带 HTTP 304。

---

## Aggregated Discovery Service (ADS)

ADS（聚合发现服务）允许将多个 xDS API 及其资源通过单条双向 gRPC 流进行下发，提供两项核心优势：

1. **有序更新（Sequenced updates）** — 实现无损配置变更。例如，若要将 `foo.com` 的流量从 cluster X 切换到 cluster Y，需要先通过 CDS/EDS 下发包含两个 cluster 的更新，再下发 RDS 更新。ADS 在同一条流上保证这一顺序，从而避免流量中断。
2. **单一管理服务器亲和性** — 若不使用 ADS，EDS 资源请求可能被分散到多条流或多个服务器，增加分布式协调复杂度。

ADS 仅支持 gRPC（不支持 REST）。其端点为：

```
POST /envoy.service.discovery.v3.AggregatedDiscoveryService/StreamAggregatedResources
```

Bootstrap 配置启用 ADS：

```yaml
ads_config:
  api_type: GRPC
  grpc_services:
  - envoy_grpc:
      cluster_name: xds_cluster
```

一旦配置了 ADS，各个资源配置可通过简写 `{ads: {}}` 委托给 ADS：

```yaml
lds_config: {ads: {}}
```

**设计原因：** 在没有 ADS 的情况下，CDS、EDS、LDS、RDS 可能由不同的 gRPC 流处理，管理服务器无法保证跨流的更新顺序，容易造成短暂的配置不一致（如 cluster 尚未存在但 route 已引用）。ADS 通过单流多路复用彻底解决这一问题。

---

## Delta xDS 端点

传统 xDS 使用"全量状态"（State of the World, SotW）模式 — 每次响应必须包含完整的资源集合，资源的缺失即意味着删除。在资源数量庞大、变更频繁的大型部署场景下，这会带来显著的带宽和处理开销。

自 Envoy 1.12.0 起，引入了 **delta（增量）** 变体，每次更新仅传输新增、变更或删除的资源。关键特性：

- 仅支持 gRPC（不支持 REST 和文件系统）
- 使用独立的 `DeltaDiscoveryRequest` / `DeltaDiscoveryResponse` proto（与 SotW proto 不同）
- 在概念上是独立的传输类型，与 static、filesystem、REST、gRPC-SotW 并列
- 兼容独立 xDS 服务和 ADS

启用方式：在 `ApiConfigSource` 中设置 `api_type: DELTA_GRPC`；对于 ADS，在 `DynamicResources.ads_config` 上设置。

---

## xDS TTL（生存时间）

TTL 允许临时下发的 xDS 资源在指定时间后自动过期，从而在控制平面不可用且无法撤回变更时提供保护。

**TTL 到期时的当前行为：** 资源被*移除*，而非回滚到先前版本。因此 TTL 最适合用于"资源缺失优于临时版本残留"的场景 — 典型用例是 RTDS 运行时覆盖（runtime overrides）。

TTL 在 `Resource` proto 上指定：
- **Delta xDS：** TTL 直接在响应中设置
- **SotW xDS：** 服务器需将单个资源包装在 `Resource` 消息中以附加 TTL 值

服务器可通过针对同一版本再次下发响应来刷新或延长 TTL，此时无需重新发送资源 payload 本身。

---

## Management Server 管理服务器

### 连接不可达时的行为

当 Envoy 与管理服务器之间的连接断开时，Envoy 会沿用最后一次已知的配置，同时在后台持续重试连接。

**最佳实践：** 建议在管理服务器 cluster 上配置 TCP keepalive 或 HTTP/2 keepalive，以帮助 Envoy 及时检测到不健康的连接。

失败的连接尝试以 debug 级别记录日志。`connected_state` 统计指标（1 = 已连接，0 = 已断开）是监控连接健康状态的主要信号。

### Management Server 统计指标

统计指标以 `control_plane.` 为根前缀：

| 指标名 | 类型 | 含义 |
|---|---|---|
| `connected_state` | Gauge | 连接状态（1 已连接 / 0 已断开）|
| `rate_limit_enforced` | Counter | 触发限流的次数 |
| `pending_requests` | Gauge | 限流期间排队的请求数 |
| `identifier` | TextReadout | 最后一次发现响应来自的控制平面 ID |

### xDS 订阅统计指标

Envoy 通过 xDS 发现动态资源，订阅方式包括文件系统监听、gRPC 流、REST-JSON 轮询。以下指标对所有订阅类型均适用：

| 指标名 | 类型 | 含义 |
|---|---|---|
| `config_reload` | Counter | 产生配置变更的 fetch 次数 |
| `config_reload_time_ms` | Gauge | 最后一次 reload 的 epoch 毫秒时间戳 |
| `init_fetch_timeout` | Counter | 初始 fetch 超时次数 |
| `update_attempt` | Counter | 总 fetch 尝试次数 |
| `update_success` | Counter | 成功的 fetch 次数 |
| `update_failure` | Counter | 因网络错误导致的失败次数 |
| `update_rejected` | Counter | 因 schema/校验错误导致的拒绝次数 |
| `update_time` | Gauge | 最后一次成功 fetch 的 epoch 毫秒时间戳（即使无实际变更也刷新）|
| `version` | Gauge | 最后一次成功 fetch 配置的哈希值 |
| `version_text` | TextReadout | 最后一次成功 fetch 的版本字符串 |
| `control_plane.connected_state` | Gauge | 连接状态镜像（1/0）|

---

## Extension Configuration 扩展配置

### 核心概念

每个 Envoy 配置资源都携带一个 `typed_config` 字段，其中包含一个 type URL，用于唯一标识应由哪个扩展（extension）处理该配置。`name` 字段是可选的，用作该扩展实例的标识符或注解。

### 两种配置风格

**直接类型化配置（Direct typed config）** — 当控制平面具备 schema 定义时使用：

```yaml
typed_config:
  "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
```

**通用容器（Generic container）** — 当控制平面缺少 schema 定义时，使用 `xds.type.v3.TypedStruct` 作为包装器。内部的 `type_url` 告知客户端如何解释 payload，实际配置放在 `value` 字段下。

### 动态发现（ECDS）

扩展可以通过 ExtensionConfiguration Discovery Service（ECDS）从 xDS 管理服务器动态下发。在这种情况下，`name` 字段作为资源标识符使用。

**缺失配置时的行为因 filter 类型而异：**

| Filter 类型 | 缺失配置时的行为 |
|---|---|
| TCP Listener filters | 连接被拒绝 |
| Network filters（downstream）| 连接被拒绝 |
| HTTP filters | 返回 HTTP 500 |
| UDP session filters | 会话被移除 |

**重要注意事项：** 对于 network filters，配置更新仅作用于**新建连接** — 已有连接保持旧配置不变。

### Extension 统计指标

统计指标以 `extension_config_discovery.<stat_prefix>.<extension_config_name>` 为根：

| stat_prefix 值 | Filter 类型 |
|---|---|
| `tcp_listener_filter` | TCP listener filters |
| `network_filter` | Downstream network filters |
| `upstream_network_filter` | Upstream network filters |
| `http_filter` | Downstream HTTP filters |
| `upstream_http_filter` | Upstream HTTP filters |
| `udp_session_filter` | UDP session filters |

主要计数器：
- `config_reload` — 成功更新次数
- `config_fail` — 失败更新次数
- `config_conflict` — 当新 listener 因 type URL 无效无法复用已订阅的扩展配置时触发

连接关闭相关统计位于 `listener.<address>`（或设置了 `stat_prefix` 则为 `listener.<stat_prefix>.`）下：
- `extension_config_missing`
- `network_extension_config_missing`

---

## 最佳实践与注意事项

1. **优先使用 ADS：** 对于需要有序更新的生产环境，强烈建议使用 ADS，避免因跨流更新顺序不一致导致的流量中断。
2. **配置 keepalive：** 在管理服务器 cluster 上配置 TCP keepalive 或 HTTP/2 keepalive，确保 Envoy 能快速感知连接断开。
3. **监控 `connected_state`：** 将 `control_plane.connected_state` 纳入告警体系，连接断开时及时介入。
4. **大规模部署使用 Delta xDS：** 资源数量超过数千时，Delta xDS 可显著降低带宽消耗和处理延迟。
5. **TTL 适用场景：** TTL 不提供回滚保障（到期后资源被删除而非恢复），仅适合"无资源优于残留临时配置"的场景，如 RTDS 运行时覆盖。
6. **ECDS 更新仅影响新连接：** 通过 ECDS 动态更新 network filter 配置时，需注意已有连接不受影响，规划变更时需考虑连接的生命周期。
7. **合理使用 `update_rejected`：** 该指标升高通常表明控制平面下发了不合法的配置，需重点排查控制平面侧的 schema 兼容性。

---

## 相关主题

- [xDS REST and gRPC protocol](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol) — xDS 协议的详细规范，包括 SotW 与 Delta 的完整交互流程
- [Bootstrap configuration](https://www.envoyproxy.io/docs/envoy/latest/configuration/overview/bootstrap) — Envoy 启动配置，`dynamic_resources` 和 `ads_config` 的配置入口
- [Dynamic configuration (filesystem)](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/configuration-dynamic-filesystem) — 基于文件系统的动态配置方式
- [Dynamic configuration (control plane)](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/configuration-dynamic-control-plane) — 基于控制平面的动态配置方式
- [Cluster Manager](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/cluster_manager) — cluster 管理架构，与 CDS/EDS 密切相关
- [HTTP Connection Manager](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/http_conn_man) — RDS/SRDS 的主要使用者
- [Secret Discovery Service (SDS)](https://www.envoyproxy.io/docs/envoy/latest/configuration/security/secret) — TLS 证书动态下发
- [Runtime (RTDS)](https://www.envoyproxy.io/docs/envoy/latest/configuration/operations/runtime) — 运行时特性标志的动态下发，TTL 的典型应用场景
- [Extension configuration (ECDS)](https://www.envoyproxy.io/docs/envoy/latest/configuration/listeners/ecds) — 扩展配置动态发现的详细说明
