# Advanced Configuration

本章涵盖 Envoy 三个高级配置主题：**替换格式化器（Substitution Formatter）**、**动态元数据（Dynamic Metadata）** 中的知名命名空间（Well-Known Dynamic Metadata），以及**元数据配置（Metadata Configurations）**。这三者共同构成了 Envoy 可观测性、策略执行与扩展机制的底层基础，理解它们对于构建高质量的 Envoy 配置至关重要。

---

## 替换格式化器（Substitution Formatter）

### 概述

替换格式化器允许在 Envoy 的各类配置字段（访问日志格式、请求/响应头注入、追踪标签等）中使用动态占位符，这些占位符在运行时被真实值替换。其核心思想是：用 `%COMMAND%` 形式的指令描述"我要什么数据"，Envoy 在处理每个请求时自动求值并填充。

### 基本语法

```
%COMMAND%
%COMMAND(PARAMETER)%
%COMMAND:Z%          # 截断到 Z 个字符
%COMMAND(PARAMETER):Z%
```

- `COMMAND` 是内置或扩展指令名
- `PARAMETER` 是可选参数（如 header 名称、元数据 key）
- `:Z` 表示最大输出长度（截断）

### 时间格式化

时间类指令支持 C++ `strftime` 格式串，并扩展了亚秒精度说明符：

| 说明符 | 含义 |
|--------|------|
| `%s`   | Unix epoch 秒 |
| `%3f`  | 毫秒（3 位） |
| `%6f`  | 微秒（6 位） |
| `%9f`  | 纳秒（9 位） |

示例：

```
%START_TIME(%Y/%m/%dT%H:%M:%S.%3f)%
```

### Header 访问

```
%REQ(X-Header-Name?X-Fallback):32%
%RESP(X-Response-Header)%
```

- `X?Y` 表示先尝试 header `X`，若不存在则取 header `Y`
- `:32` 表示截断到 32 字符

### 元数据访问

```
# 动态元数据（由 filter 在运行时写入）
%DYNAMIC_METADATA(namespace:key1:key2):Z%

# 集群元数据（来自控制平面 Cluster 对象）
%CLUSTER_METADATA(namespace:key):Z%

# 统一元数据指令（推荐）
%METADATA(TYPE:NAMESPACE:KEY):Z%
```

`TYPE` 可选值：`DYNAMIC`、`CLUSTER`、`ROUTE`、`UPSTREAM_HOST`、`LISTENER`、`VIRTUAL_HOST`。

### IP 地址掩码

通过 CIDR 前缀长度对 IP 进行脱敏/聚合：

```
# IPv4：/16 掩码，10.1.10.23 -> 10.1.0.0/16
%DOWNSTREAM_REMOTE_ADDRESS_WITHOUT_PORT(16)%

# IPv6：/64 掩码
%DOWNSTREAM_REMOTE_ADDRESS_WITHOUT_PORT(64)%
```

### 常用指令速查

**连接信息**

| 指令 | 说明 |
|------|------|
| `%DOWNSTREAM_REMOTE_ADDRESS%` | 客户端 IP:端口 |
| `%UPSTREAM_HOST%` | 上游服务器地址 |
| `%CONNECTION_ID%` | 唯一连接标识符 |
| `%STREAM_ID%` | 唯一请求/流标识符 |

**时序**

| 指令 | 说明 |
|------|------|
| `%DURATION%` | 请求总耗时（毫秒） |
| `%COMMON_DURATION(START:END:PRECISION)%` | 两个时间点之间的耗时，精度可选 `ms`/`us`/`ns`，时间点如 `DS_CX_BEG`、`US_TX_END` |

**响应详情**

| 指令 | 说明 |
|------|------|
| `%RESPONSE_CODE%` | HTTP 状态码；`0` 表示服务端从未发送响应起始行 |
| `%RESPONSE_FLAGS%` | 短标志（如 `UH`、`UF`、`DC`） |
| `%RESPONSE_FLAGS_LONG%` | 可读标志名（如 `NoHealthyUpstream`、`UpstreamConnectionFailure`） |

**TLS 信息**

| 指令 | 说明 |
|------|------|
| `%DOWNSTREAM_PEER_SUBJECT%` | 客户端证书 Subject |
| `%DOWNSTREAM_TLS_CIPHER%` | 协商的密码套件 |
| `%TLS_JA3_FINGERPRINT%` | JA3 TLS 指纹 |
| `%TLS_JA4_FINGERPRINT%` | JA4 增强指纹（格式 `a_b_c`） |

### 高级操作符

**COALESCE — 取第一个非空值**

```yaml
format: >
  %COALESCE({"operators": [
    "REQUESTED_SERVER_NAME",
    {"command": "REQ", "param": ":authority"}
  ]})%
```

当 `REQUESTED_SERVER_NAME` 为空时，自动回退到 `:authority` header，避免日志出现空字段。

**CEL — Common Expression Language 求值**

```
%CEL(response.code)%
%CEL(request.headers['x-custom'])%
```

**TYPED_CEL** 与 `CEL` 相同，但在 JSON 日志中保留原生类型（数字、布尔、null），而不将所有值序列化为字符串。

### 协议支持说明

各指令对协议（HTTP/TCP/UDP/Thrift）的支持程度不同，不支持的情况下通常返回 `"-"` 或 `0`，在解析日志时需注意区分"未设置"与"真实零值"。

### 扩展格式化器

`%FILE_CONTENT%`、`%SECRET%` 等扩展格式化器需要在配置中显式声明才能使用，默认不启用。

### 最佳实践

- 使用 Typed JSON 日志输出时，数值字段会保留类型，便于下游（如 Elasticsearch）正确索引。
- 涉及证书字段（如 `%DOWNSTREAM_PEER_SUBJECT%`）时，需确保下游连接已完成 TLS 握手且证书链已验证，否则字段为空。
- Filter state 和 dynamic metadata 必须由上游 filter 在请求处理阶段写入后，才能在访问日志阶段读取到。

---

## 知名动态元数据（Well-Known Dynamic Metadata）

### 什么是动态元数据

动态元数据（Dynamic Metadata）是 filter 在请求处理过程中通过 `StreamInfo` 接口的 `setDynamicMetadata` 方法写入的结构化数据。它的核心价值在于**实现 filter 间的松耦合通信**：上游 filter 生产数据，下游 filter 消费数据，无需直接依赖。

一个典型的模式是：RBAC filter 将 shadow 规则匹配结果写入元数据，访问日志 filter 读取并记录；或者 RBAC filter 读取 MongoDB/MySQL proxy filter 产生的操作元数据，据此决定是否放行数据库操作。

### 命名空间机制

每个 filter 将元数据写入自己独占的命名空间（namespace），防止不同 filter 间的键名冲突。读取时也按命名空间隔离。

### MCP Filter 元数据

**命名空间：`envoy.filters.http.mcp`**

当处理 MCP（Model Context Protocol）JSON-RPC 请求时发出：

| Key | 类型 | 用途 |
|-----|------|------|
| `method` | string | JSON-RPC 方法名，如 `tools/call`；响应消息使用 `__jsonrpc_response` |
| `id` | number 或 string | 请求 ID；标准请求为数字，服务端响应路由使用字符串（如 `time__42`） |
| `params` | struct | JSON-RPC 请求的完整 params 对象 |

此元数据主要由 MCP 路由 filter 内部消费，也可用于 RBAC 策略或访问日志。

### 共享元数据

**命名空间：`envoy.common`**

供多个 filter 共同读写的公共命名空间：

| Key | 类型 | 用途 | 合并规则 |
|-----|------|------|----------|
| `access_log_hint` | boolean | 提示访问日志 filter 是否应记录本次请求 | `true` 不可被 `false` 覆盖；`false` 可被 `true` 覆盖 |

**设计意图**：`access_log_hint` 的合并规则（`true` 粘性）保证了安全语义——一旦有任何限制性 filter 标记"需要记录"，宽松 filter 无法取消该决定，防止审计日志被意外抑制。

RBAC HTTP filter 和 RBAC 网络 filter 均会写入此字段；Metadata Access Log Filter 消费它。

### 生产与消费关系速查

**产生动态元数据的 filter：**
- Ext AuthZ（外部认证）
- Header-To-Metadata
- JWT Authentication
- Mongo/MySQL/Postgres Proxy
- RBAC（HTTP + Network）
- ZooKeeper Proxy
- MCP Filter

**消费动态元数据的 filter：**
- Ext AuthZ（通过 metadata context namespaces）
- RateLimit（limit override）
- Original Destination 监听器 filter
- TLS Inspector 监听器 filter
- Metadata Access Log Filter

### 最佳实践

- 自定义 filter 应使用完整的反向域名风格命名空间（如 `com.example.myfilter`），避免与官方命名空间冲突。
- 在 filter chain 中，元数据生产者必须排在消费者之前；访问日志在请求结束后运行，因此可消费所有 filter 阶段写入的元数据。
- 利用 `access_log_hint` 实现条件日志记录时，注意其"true 粘性"特性：只要有一个 filter 设为 true，请求就会被记录。

---

## 元数据配置（Metadata Configurations）

### 概述

Envoy 的元数据配置（Metadata）用于将**任意的非类型化或类型化数据**从控制平面传递到 Envoy 数据平面。与其他配置字段不同，Envoy 核心不定义元数据的具体语义——用户和扩展自由决定如何使用它。这种设计提供了极大的灵活性，无需修改 Envoy 核心 API 即可传递自定义数据。

### 可应用元数据的位置

- `Listener`（监听器）
- `Cluster`（集群）
- `Route`（路由）
- `VirtualHost`（虚拟主机）
- `Endpoint`（端点）
- 其他资源对象

### 配置结构

元数据使用 `Metadata` 消息类型，包含两个字段：

```yaml
metadata:
  typed_filter_metadata:   # 类型化数据（推荐）
    some.namespace:
      "@type": type.googleapis.com/...
      # 具体字段
  filter_metadata:         # 非类型化数据（Struct 格式）
    some.namespace:
      key: value
```

- `typed_filter_metadata`：数据有明确的 protobuf 类型，Envoy 可进行类型校验和解析
- `filter_metadata`：以 `google.protobuf.Struct` 存储，灵活但无类型安全保障

### 知名元数据：envoy.stats_matcher

**类型：** `envoy.config.metrics.v3.StatsMatcher`

**适用对象：** `Cluster.metadata`、`Listener.metadata`

**用途：** 控制特定资源创建哪些统计指标。**每个资源的 matcher 会替换（而非补充）全局 stats matcher**，并由子作用域继承，除非被显式覆盖。

这一设计解决了高基数资源（如大量 cluster 或 listener）产生过多 stats 导致内存和 CPU 开销过大的问题。

#### Cluster 示例：仅保留连接数统计

```yaml
clusters:
- name: my_cluster
  connect_timeout: 0.25s
  type: STATIC
  lb_policy: ROUND_ROBIN
  metadata:
    typed_filter_metadata:
      envoy.stats_matcher:
        "@type": type.googleapis.com/envoy.config.metrics.v3.StatsMatcher
        inclusion_list:
          patterns:
          - prefix: "cluster.my_cluster.upstream_cx"
  load_assignment:
    cluster_name: my_cluster
    endpoints:
    - lb_endpoints:
      - endpoint:
          address:
            socket_address:
              address: 127.0.0.1
              port_value: 10001
```

此配置将 `my_cluster` 的统计指标限制为仅以 `cluster.my_cluster.upstream_cx` 开头的条目，抑制其他所有 cluster 统计，从而降低该集群的 stats 内存占用。

#### Listener 示例：仅保留下游连接统计

```yaml
listeners:
- name: my_listener
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 8080
  stat_prefix: my_listener
  metadata:
    typed_filter_metadata:
      envoy.stats_matcher:
        "@type": type.googleapis.com/envoy.config.metrics.v3.StatsMatcher
        inclusion_list:
          patterns:
          - prefix: "listener.my_listener.downstream_cx"
  filter_chains: []
```

### 典型使用场景

| 场景 | 做法 |
|------|------|
| 路由归属信息 | 在 route metadata 中记录路由所有者、上游服务维护者 |
| 访问日志自定义字段 | 将业务标签写入元数据，通过 `%CLUSTER_METADATA(...)%` 格式化到日志 |
| StatsD 上报属性 | 在元数据中携带自定义维度，由 stats sink 读取 |
| 自定义 filter/扩展逻辑 | 在元数据中传递 filter 行为参数，filter 读取后调整处理逻辑 |
| 高基数资源 stats 裁剪 | 使用 `envoy.stats_matcher` 精确控制每个 cluster/listener 的 stats 集合 |

### 重要注意事项

- `envoy.stats_matcher` 是**替换**语义，不是追加。资源级别的 matcher 生效后，全局 matcher 对该资源不再适用。
- `typed_filter_metadata` 优先于 `filter_metadata`；两者不应为同一命名空间都设值。
- 元数据对 Envoy 核心是透明的——核心只负责传递，不解释（除了知名命名空间如 `envoy.stats_matcher`）。
- 通过 xDS 动态下发的元数据与静态配置的元数据具有相同的语义，可在 EDS、CDS、LDS 等响应中携带。

---

## 三者关系

```
控制平面
  └─ Metadata Configurations（静态/xDS 下发）
        ├─ Cluster/Listener/Route metadata → filter 读取配置参数
        └─ envoy.stats_matcher → 控制 stats 创建

数据平面（请求处理中）
  └─ Dynamic Metadata（filter 运行时写入）
        ├─ 生产：RBAC / JWT / Ext AuthZ / Proxy filters...
        └─ 消费：后续 filter / Access Log filter

日志/可观测性输出
  └─ Substitution Formatter（读取上述所有元数据）
        ├─ %DYNAMIC_METADATA(...)%
        ├─ %CLUSTER_METADATA(...)%
        └─ %METADATA(TYPE:NAMESPACE:KEY)%
```

替换格式化器是最终的"输出层"，它可以读取静态元数据配置和动态运行时元数据，将其注入到访问日志、header、追踪等各类输出中。

---

## 相关主题

- [访问日志配置](../07_http_filters.md) — access log filter 的完整配置，消费 dynamic metadata 和 formatter
- [RBAC 过滤器](../10_security.md) — 产生并消费 dynamic metadata 的典型 filter
- [统计指标配置](../08_upstream_clusters.md) — cluster 级 stats_matcher 的上下文
- [xDS API](../02_xds_api.md) — 元数据通过 CDS/LDS/EDS/RDS 动态下发的机制
- [Ext AuthZ](../10_security.md) — 通过 metadata context namespaces 传递认证上下文
- [Header-To-Metadata filter](../07_http_filters.md) — 将 HTTP header 转换为动态元数据
- Envoy 官方文档：
  - [Substitution Formatter](https://www.envoyproxy.io/docs/envoy/latest/configuration/advanced/substitution_formatter)
  - [Well-Known Dynamic Metadata](https://www.envoyproxy.io/docs/envoy/latest/configuration/advanced/well_known_dynamic_metadata)
  - [Metadata Configurations](https://www.envoyproxy.io/docs/envoy/latest/configuration/advanced/metadata_configurations)
