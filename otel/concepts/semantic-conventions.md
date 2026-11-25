# 语义约定（Semantic Conventions）

> 原文: https://opentelemetry.io/docs/concepts/semantic-conventions/

## 目录

1. [概述](#概述)
2. [信号类型覆盖范围](#信号类型覆盖范围)
3. [通用属性](#通用属性)
4. [HTTP 语义约定](#http-语义约定)
5. [数据库语义约定](#数据库语义约定)
6. [消息系统语义约定](#消息系统语义约定)
7. [资源语义约定](#资源语义约定)
8. [稳定性等级说明](#稳定性等级说明)

---

## 概述

OpenTelemetry 语义约定（Semantic Conventions）为不同类型的操作和数据提供**统一的命名标准**，使不同代码库、库和平台之间能够使用一致的术语。

核心价值在于标准化——团队采用共享词汇表，而不是各自发明属性名称。这使得：
- 跨服务的遥测数据可以自动关联
- 可观测性工具可以提供开箱即用的仪表板
- 团队无需协商即可理解彼此的遥测数据

语义约定定义在专用规范路径 `/docs/specs/semconv/` 下，当前最新版本为 **v1.43.0**。

---

## 信号类型覆盖范围

语义约定覆盖五种信号类型：

| 信号类型 | 描述 |
|---------|------|
| **Traces（追踪）** | 分布式请求的端到端追踪，包括 Span 名称、属性和状态 |
| **Metrics（指标）** | 量化测量数据，包括仪器类型、单位和属性 |
| **Logs（日志）** | 结构化日志事件，包括字段名称和值类型 |
| **Profiles（性能剖析）** | 性能剖析数据的命名约定 |
| **Resources（资源）** | 描述产生遥测数据的实体，如服务、主机、容器 |

领域覆盖范围包括：
- 通用属性（General）
- HTTP、RPC、数据库（Database）
- 消息系统（Messaging）
- 函数即服务（FaaS）
- GraphQL
- 云提供商（Cloud Providers）
- CloudEvents
- CI/CD
- 特性标志（Feature Flags）
- 对象存储（Object Stores）
- 生成式 AI（已移至专用仓库）

---

## 通用属性

> 状态：**Development（开发中）**

### 1. 服务端、客户端和共享网络属性

适用于基于连接的网络交互（TCP、UDP/QUIC、DNS），其中一方发起连接。在理想情况下，`server.*` 属性在客户端和服务端双方应该相同。

#### 1.1 服务端属性（server.*）

| 属性 | 稳定性 | 要求级别 | 类型 | 描述 | 示例 |
|------|--------|----------|------|------|------|
| `server.address` | Stable | Recommended | string | 服务器域名（不做反向 DNS 解析）；否则为 IP 或 Unix socket 名称 | `example.com`, `10.1.2.80`, `/tmp/my.sock` |
| `server.port` | Stable | Recommended | int | 服务器端口号 | `80`, `8080`, `443` |

**注意事项：**
- 客户端侧通过中间层（代理）时，两个属性均应尽可能反映代理背后实际服务器的地址/端口
- `server.address` 和 `server.port` 表示逻辑服务器名称/端口
- 对于 IP 通信：使用服务的 DNS 主机名（不做反向 DNS 解析）
- 连接 `https://example.com/foo` 时，两端的 `server.address` 均为 `"example.com"`
- 若只有 IP 可用，则填写 IP；不应进行反向 DNS 查找
- 对于 `network.transport = "pipe"`：使用绝对文件路径；对于匿名管道，显式设置为空字符串

#### 1.2 客户端属性（client.*）

| 属性 | 稳定性 | 要求级别 | 类型 | 描述 | 示例 |
|------|--------|----------|------|------|------|
| `client.address` | Stable | Recommended | string | 客户端域名（不做反向 DNS）；否则为 IP 或 Unix socket | `client.example.com`, `10.1.2.80`, `/tmp/my.sock` |
| `client.port` | Stable | Recommended | int | 客户端端口号 | `65123` |

**注意：** 服务端侧通过中间层时，两个属性均应尽可能表示代理背后客户端的地址/端口。

#### 1.3 源和目标属性（source.* / destination.*）

用于没有明确客户端/服务器关系的场景，例如底层包追踪、单向 UDP、点对点通信。

**源（Source）：**

| 属性 | 稳定性 | 要求级别 | 类型 | 描述 | 示例 |
|------|--------|----------|------|------|------|
| `source.address` | Development | Recommended | string | 源域名（不做反向 DNS）；否则为 IP 或 Unix socket | `source.example.com`, `10.1.2.80`, `/tmp/my.sock` |
| `source.port` | Development | Recommended | int | 源端口号 | `3389`, `2888` |

**目标（Destination）：**

| 属性 | 稳定性 | 要求级别 | 类型 | 描述 | 示例 |
|------|--------|----------|------|------|------|
| `destination.address` | Development | Recommended | string | 目标域名（不做反向 DNS）；否则为 IP 或 Unix socket | `destination.example.com`, `10.1.2.80`, `/tmp/my.sock` |
| `destination.port` | Development | Recommended | int | 目标端口号 | `3389`, `2888` |

#### 1.4 核心网络属性（network.*）

| 属性 | 稳定性 | 要求级别 | 类型 | 描述 | 示例 |
|------|--------|----------|------|------|------|
| `network.local.address` | Stable | Recommended | string | 本地 IP 地址或 Unix socket 名称 | `10.1.2.80`, `/tmp/my.sock` |
| `network.local.port` | Stable | Recommended | int | 本地端口号 | `65123` |
| `network.peer.address` | Stable | Recommended | string | 对端 IP 地址或 Unix socket 名称 | `10.1.2.80`, `/tmp/my.sock` |
| `network.peer.port` | Stable | Recommended | int | 对端端口号 | `65123` |
| `network.protocol.name` | Stable | Recommended | string | OSI 应用层或等效协议（小写标准化） | `amqp`, `http`, `mqtt` |
| `network.protocol.version` | Stable | Recommended | string | 实际协商的协议版本；未知时省略 | `1.1`, `2` |
| `network.transport` | Stable | Recommended | string | OSI 传输层或 IPC 方式（小写标准化） | `tcp`, `udp` |
| `network.type` | Stable | Recommended | string | OSI 网络层或等效类型（小写标准化） | `ipv4`, `ipv6` |

**`network.transport` 知名值（均为 Stable）：** `pipe`, `quic`, `tcp`, `udp`, `unix`

**`network.type` 知名值（均为 Stable）：** `ipv4`, `ipv6`

**说明：**
- `network.peer.*` 通过 `getpeername()` 获取；`network.local.*` 通过 `getsockname()` 获取
- 对于 `AF_INET`，`network.peer.address/port` 映射到 `sockaddr_in` 的 `sin_addr/sin_port`

#### 1.5 网络连接和运营商属性

| 属性 | 稳定性 | 要求级别 | 类型 | 描述 | 示例 |
|------|--------|----------|------|------|------|
| `network.carrier.icc` | Development | Recommended | string | 移动运营商 ISO 3166-1 alpha-2 国家代码 | `DE` |
| `network.carrier.mcc` | Development | Recommended | string | 移动运营商国家代码 | `310` |
| `network.carrier.mnc` | Development | Recommended | string | 移动运营商网络代码 | `001` |
| `network.carrier.name` | Development | Recommended | string | 移动运营商名称 | `sprint` |
| `network.connection.subtype` | Development | Recommended | string | 连接类型详情（如蜂窝技术） | `LTE` |
| `network.connection.type` | Development | Recommended | string | 互联网连接类型 | `wifi` |

**`network.connection.subtype` 知名值：** `cdma`, `cdma2000_1xrtt`, `edge`, `ehrpd`, `evdo_0`, `evdo_a`, `evdo_b`, `gprs`, `gsm`, `hsdpa`, `hspa`, `hspap`, `hsupa`, `iden`, `iwlan`, `lte`, `lte_ca`, `nr`, `nrnsa`, `td_scdma`, `umts`

**`network.connection.type` 知名值：** `cell`, `unavailable`, `unknown`, `wifi`, `wired`

### 2. 通用远程服务属性

#### 2.1 服务对端（service.peer.*）

适用于任何访问远程服务的操作。用户根据自身分布式系统语义定义服务名称。

| 属性 | 稳定性 | 要求级别 | 类型 | 描述 | 示例 |
|------|--------|----------|------|------|------|
| `service.peer.name` | Development | Opt-In | string | 远程服务逻辑名称；应等于远程的 `service.name` 资源属性 | `shoppingcart` |
| `service.peer.namespace` | Development | Opt-In | string | 远程服务逻辑命名空间；应等于远程的 `service.namespace` 资源属性 | `Shop` |

### 3. 通用线程属性

可在任何操作上使用，记录启动 Span 的线程信息。

| 属性 | 稳定性 | 要求级别 | 类型 | 描述 | 示例 |
|------|--------|----------|------|------|------|
| `thread.id` | Development | Recommended | int | 当前"托管"线程 ID（非 OS 线程 ID） | `42` |
| `thread.name` | Development | Recommended | string | 当前线程名称 | `main` |

**各平台的 `thread.id` 来源：**

| 平台 | 来源 |
|------|------|
| JVM | `Thread.currentThread().threadId()` |
| .NET | `Thread.CurrentThread.ManagedThreadId` |
| Python | `threading.current_thread().ident` |
| Ruby | `Thread.current.object_id` |
| C++ | `std::this_thread::get_id()` |
| Erlang | `erlang:self()` |

**各平台的 `thread.name` 来源：**

| 平台 | 来源 |
|------|------|
| JVM | `Thread.currentThread().getName()` |
| .NET | `Thread.CurrentThread.Name` |
| Python | `threading.current_thread().name` |
| Ruby | `Thread.current.name` |
| Erlang | `erlang:process_info(self(), registered_name)` |

### 4. 源码属性

> 状态：**Release Candidate（候选发布）**

Span 通常对应于负责被描述操作的特定代码单元（例如服务端 Span 对应 HTTP 处理函数）。`code.*` 属性命名空间允许记录该代码单元以提供额外上下文。

---

## HTTP 语义约定

### HTTP Span 约定

#### Span 命名规则

Span 名称遵循总体指南，格式为 `{method} {target}`（当存在低基数目标时），否则仅为 `{method}`。

- `{method}` 等于 `http.request.method`（已知时）；方法为 `_OTHER` 时使用 `HTTP`
- `{target}` 解析优先级：服务端 Span 使用 `http.route`；客户端 Span 使用 `url.template`（Development）；或通过钩子自定义
- URI 路径**默认不得**用作 `{target}`

#### Span 状态规则

- 1xx、2xx、3xx 响应：不设置 Span 状态（除非发生其他错误，如网络错误或超过最大重定向次数）
- 4xx 响应：`SpanKind.SERVER` 保持不设置；`SpanKind.CLIENT` 应设置为 `Error`
- 5xx 或无法解释的响应：应设置为 `Error`
- 当原因可从 `http.response.status_code` 推断时，不设置 Span 状态描述
- 通过上下文取消或中止信号取消的请求**不应**视为错误

---

### HTTP 客户端 Span

**Span Kind：** CLIENT

两种实现方式：
1. 每次发送尝试一个 Span（推荐）；重发遵循重发规范
2. 若无法实现按尝试的 Span，则为顶层操作创建一个 Span；`url.full` 必须是重定向前的原始 URL

#### 必要属性（Required）

| 属性 | 类型 | 描述 | 示例 |
|------|------|------|------|
| `http.request.method` | string | HTTP 请求方法 | `GET`, `POST`, `HEAD` |
| `server.address` | string | 服务器域名或 IP/socket，不做反向 DNS | `example.com`, `10.1.2.80` |
| `server.port` | int | 服务器端口号 | `80`, `8080`, `443` |
| `url.full` | string | 符合 RFC3986 的绝对 URL | `https://www.foo.bar/search?q=OpenTelemetry` |

#### 条件必要属性（Conditionally Required）

| 属性 | 条件 | 类型 | 描述 |
|------|------|------|------|
| `error.type` | 请求以错误结束时 | string | 错误类别 |
| `http.request.method_original` | 与 `http.request.method` 不同时 | string | 原始发送的方法 |
| `http.response.status_code` | 收到/发送时 | int | HTTP 响应状态码 |
| `network.protocol.name` | 非 `http` 且设置了版本时 | string | OSI 应用层协议 |

#### 推荐属性（Recommended）

| 属性 | 条件 | 类型 | 描述 | 示例 |
|------|------|------|------|------|
| `http.request.resend_count` | 请求被重试时 | int | 序数重发尝试编号 | `3` |
| `network.peer.address` | — | string | 对端 IP 或 socket | `10.1.2.80` |
| `network.peer.port` | 若设置了 `network.peer.address` | int | 对端端口 | `65123` |
| `network.protocol.version` | — | string | 协商的协议版本 | `1.1`, `2` |

#### 可选属性（Opt-In，Stable）

| 属性 | 类型 | 描述 |
|------|------|------|
| `http.request.header.<key>` | string[] | 小写标准化的请求头名称/值 |
| `http.response.header.<key>` | string[] | 小写标准化的响应头名称/值 |
| `network.transport` | string | OSI 传输层（`tcp`, `udp` 等） |
| `url.scheme` | string | URI scheme 组件 |
| `user_agent.original` | string | HTTP User-Agent 头的值 |

#### 可选属性（Opt-In，Development）

| 属性 | 类型 | 描述 |
|------|------|------|
| `http.request.body.size` | int | 请求有效负载字节数（编码时为压缩后大小） |
| `http.request.size` | int | 线上传输的总请求字节数 |
| `http.response.body.size` | int | 响应有效负载字节数 |
| `http.response.size` | int | 线上传输的总响应字节数 |
| `url.template` | string | 低基数绝对路径模板，例如 `/users/{id}` |
| `user_agent.synthetic.type` | string | 合成流量类别：`bot` 或 `test` |

#### `http.request.method` 注意事项

- 应为 RFC9110、RFC5789 中的"已知"方法
- 未知方法必须使用 `_OTHER`
- 可通过环境变量 `OTEL_INSTRUMENTATION_HTTP_KNOWN_METHODS`（逗号分隔，区分大小写）覆盖已知方法列表
- 方法名区分大小写；规范等效项必须同时设置 `http.request.method_original`

#### `url.full` 注意事项

- 格式：`scheme://host[:port][path][?query][#fragment]`
- 凭证**必须**脱敏：`https://REDACTED:REDACTED@www.example.com/`
- 以下查询参数默认脱敏（键保留，值替换为 `REDACTED`）：`X-Amz-Signature`, `X-Amz-Credential`, `X-Amz-Security-Token`, `sig`, `X-Goog-Signature`

---

### HTTP 客户端 Span 时长

- Span 应在发送第一个请求字节之前开始（可选包含连接时间）
- Span 应在 HTTP 响应头完全读取后（或读取失败时）结束
- 不应在异步清理期间结束；结束时间应与应用代码执行相关联
- 库应记录其 Span 结束行为

---

### HTTP 请求重试和重定向

当同一 API 调用触发多个物理请求（重定向、认证挑战、503、网络问题等）时，请求被视为"重发"。

- 每个重发 Span 应包含 `http.request.resend_count`，设置为序数尝试编号

---

### HTTP 服务端 Span

**Span Kind：** SERVER

#### 服务端 `server.address` 和 `server.port` 填充优先级

1. `Forwarded#host`、`X-Forwarded-Host` 或类似头（来自反向代理）
2. `:authority` 伪头（HTTP/2 或 HTTP/3）
3. `Host` 头

#### 必要属性（Required）

| 属性 | 类型 | 描述 | 示例 |
|------|------|------|------|
| `http.request.method` | string | HTTP 请求方法 | `GET`, `POST` |
| `url.path` | string | URI 路径组件 | `/search` |
| `url.scheme` | string | URI scheme（可来自 `X-Forwarded-Proto`） | `http`, `https` |

#### 条件必要属性（Conditionally Required）

| 属性 | 条件 | 类型 | 描述 |
|------|------|------|------|
| `error.type` | 请求以错误结束时 | string | 错误类别 |
| `http.request.method_original` | 与标准化方法不同时 | string | 原始方法值 |
| `http.response.status_code` | 发送/接收时 | int | HTTP 响应状态 |
| `http.route` | 若可用 | string | 低基数匹配路由模板 |
| `network.protocol.name` | 非 `http` 且设置了版本时 | string | 应用层协议 |
| `server.port` | 若可用且设置了 `server.address` | int | 本地服务器端口 |
| `url.query` | 发送/接收时 | string | URI 查询组件 |

#### 推荐属性（Recommended）

| 属性 | 类型 | 描述 | 示例 |
|------|------|------|------|
| `client.address` | string | 原始客户端 IP（代理后如已知） | `83.164.160.102` |
| `network.peer.address` | string | 直接对端 IP 或 socket | `10.1.2.80` |
| `network.peer.port` | int | 对端端口（若设置了地址） | `65123` |
| `network.protocol.version` | string | 协商的协议版本 | `1.1`, `2` |
| `server.address` | string | 本地服务器名称 | `example.com` |
| `user_agent.original` | string | HTTP User-Agent 头的值 | （浏览器字符串） |

#### 可选属性（Opt-In，Stable）

| 属性 | 类型 | 描述 |
|------|------|------|
| `client.port` | int | 捕获的客户端端口（中间层后如已知） |
| `http.request.header.<key>` | string[] | 仅通过显式配置的请求头 |
| `http.response.header.<key>` | string[] | 仅通过显式配置的响应头 |
| `network.local.address` | string | 本地 socket 地址（多 IP 主机时有用） |
| `network.local.port` | int | 本地 socket 端口 |
| `network.transport` | string | OSI 传输层 |

#### `http.route` 注意事项

- 框架不支持时，**不得**填充
- 若适用，应包含应用根路径
- 静态段：固定的低基数值（如 `/users/`）
- 动态段：高基数占位符
- 若在 Span 创建时已知，必须在创建时提供；否则可在 Span 结束前任意时间填充

---

### HTTP 示例

#### HTTP 客户端-服务端示例

请求 `https://example.com:8080/webshop/articles/4?s=1&t=2`（来自 `192.0.2.4`）：

**客户端 Span** — 名称：`GET`

| 属性 | 值 |
|------|-----|
| `http.request.method` | `GET` |
| `network.protocol.version` | `1.1` |
| `url.full` | `https://example.com:8080/webshop/articles/4?s=1&t=2` |
| `server.address` | `example.com` |
| `server.port` | `8080` |
| `network.peer.address` | `192.0.2.5` |
| `network.peer.port` | `8080` |
| `http.response.status_code` | `200` |

**服务端 Span** — 名称：`GET /webshop/articles/:article_id`

| 属性 | 值 |
|------|-----|
| `http.request.method` | `GET` |
| `network.protocol.version` | `1.1` |
| `url.path` | `/webshop/articles/4` |
| `url.query` | `s=1&t=2` |
| `server.address` | `example.com` |
| `server.port` | `8080` |
| `url.scheme` | `https` |
| `http.route` | `/webshop/articles/:article_id` |
| `http.response.status_code` | `200` |
| `client.address` | `192.0.2.4` |
| `network.peer.address` | `192.0.2.5`（客户端经过代理） |
| `user_agent.original` | `Mozilla/5.0 Firefox/72.0`（缩写） |

#### HTTP 客户端重试示例

每次重试获得独立 Span，`http.request.resend_count` 递增。有活跃父追踪时，所有重试 Span 共享同一 trace ID；无父追踪时，每次尝试开启新追踪。

#### HTTP 客户端认证重试示例

401 响应触发重试。第二次尝试携带 `http.request.resend_count=1`。

#### HTTP 客户端重定向示例

302 响应触发对新位置的后续请求，携带 `http.request.resend_count=1`。

#### HTTP 客户端 DNS 错误示例

请求 `https://does-not-exist-123.com`：

| 属性 | 值 |
|------|-----|
| `http.request.method` | `GET` |
| `url.full` | `https://does-not-exist-123.com` |
| `server.address` | `does-not-exist-123.com` |
| `error.type` | `java.net.UnknownHostException` |

#### HTTP 客户端 500 错误示例

| 属性 | 值 |
|------|-----|
| `http.request.method` | `GET` |
| `url.full` | `https://example.com` |
| `server.address` | `example.com` |
| `http.response.status_code` | `500` |
| `error.type` | `500` |

#### HTTP 服务端连接中断示例

Span 名称：`POST /uploads/:document_id`

| 属性 | 值 |
|------|-----|
| `http.request.method` | `POST` |
| `url.path` | `/uploads/4` |
| `url.scheme` | `https` |
| `http.route` | `/uploads/:document_id` |
| `http.response.status_code` | `201` |
| `error.type` | `WebSocketDisconnect` |

---

### HTTP 指标约定

#### HTTP 服务端指标

##### `http.server.request.duration`

- **仪器类型：** Histogram
- **单位：** `s`（秒）
- **稳定性：** Stable
- **状态：** Recommended
- **建议桶边界：** `[0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1, 2.5, 5, 7.5, 10]`
- 与服务端 Span 一起报告时，值应与 Span 时长一致

属性：

| 属性 | 类型 | 要求级别 | 备注 |
|------|------|----------|------|
| `http.request.method` | string | Required | 已知 HTTP 方法；未知 → `_OTHER` |
| `url.scheme` | string | Required | URI scheme（如 `http`, `https`） |
| `error.type` | string | Conditionally Required | 请求以错误结束时 |
| `http.response.status_code` | int | Conditionally Required | 若收到/发送了状态码 |
| `http.route` | string | Conditionally Required | 若可用；必须是低基数 |
| `network.protocol.name` | string | Conditionally Required | 若非 `http` 且设置了版本 |
| `network.protocol.version` | string | Recommended | 协商的协议版本 |
| `server.address` | string | Opt-In | 本地服务器名称/IP ⚠️ 基数风险 |
| `server.port` | int | Opt-In | 本地服务器端口 ⚠️ 基数风险 |
| `user_agent.synthetic.type` | string | Opt-In | `bot` 或 `test`；Development 稳定性 |

##### `http.server.active_requests`

- **仪器类型：** UpDownCounter
- **单位：** `{request}`
- **稳定性：** Development
- **状态：** Opt-In
- 计算正在处理的活跃 HTTP 服务端请求数

属性：`http.request.method`（Required）、`url.scheme`（Required）、`server.address`（Opt-In）、`server.port`（Opt-In）

##### `http.server.request.body.size`

- **仪器类型：** Histogram
- **单位：** `By`（字节）
- **稳定性：** Development
- **状态：** Opt-In
- 测量请求有效负载字节数（不含头部；使用传输编码时为压缩后大小）

##### `http.server.response.body.size`

- **仪器类型：** Histogram
- **单位：** `By`（字节）
- **稳定性：** Development
- **状态：** Opt-In
- 测量响应有效负载字节数（不含头部；使用传输编码时为压缩后大小）

#### HTTP 客户端指标

##### `http.client.request.duration`

- **仪器类型：** Histogram
- **单位：** `s`（秒）
- **稳定性：** Stable
- **状态：** Recommended
- **建议桶边界：** 同服务端

属性：

| 属性 | 类型 | 要求级别 | 备注 |
|------|------|----------|------|
| `http.request.method` | string | Required | 同服务端规则 |
| `server.address` | string | Required | 请求目标或 `Host`/`:authority` 头中的主机 |
| `server.port` | int | Required | 请求目标或头中的端口 |
| `error.type` | string | Conditionally Required | 请求以错误结束时 |
| `http.response.status_code` | int | Conditionally Required | 若收到/发送 |
| `network.protocol.name` | string | Conditionally Required | 若非 `http` 且设置了版本 |
| `network.protocol.version` | string | Recommended | 协商的版本 |
| `url.scheme` | string | Opt-In | URI scheme |
| `url.template` | string | Opt-In | 低基数路径模板；Development 稳定性 |

##### `http.client.request.body.size` / `http.client.response.body.size`

- **仪器类型：** Histogram
- **单位：** `By`（字节）
- **稳定性：** Development
- **状态：** Opt-In

##### `http.client.open_connections`

- **仪器类型：** UpDownCounter
- **单位：** `{connection}`
- **稳定性：** Development
- **状态：** Opt-In
- 追踪当前活跃或空闲的出站连接数

属性：

| 属性 | 要求级别 |
|------|----------|
| `http.connection.state` | Required（值：`active` 或 `idle`） |
| `server.address` | Required |
| `server.port` | Required |
| `network.protocol.version` | Recommended |
| `network.peer.address` | Opt-In |
| `url.scheme` | Opt-In |

##### `http.client.connection.duration`

- **仪器类型：** Histogram
- **单位：** `s`（秒）
- **稳定性：** Development
- **状态：** Opt-In
- 成功建立的出站连接的时长
- **建议桶边界：** `[0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 30, 60, 120, 300]`

##### `http.client.active_requests`

- **仪器类型：** UpDownCounter
- **单位：** `{request}`
- **稳定性：** Development
- **状态：** Opt-In
- 计算活跃（进行中）的 HTTP 客户端请求数

#### HTTP 迁移说明

从 1.20.0 之前版本迁移的实现应使用环境变量 `OTEL_SEMCONV_STABILITY_OPT_IN`：
- `http`：仅发出新约定
- `http/dup`：同时发出两套约定（若两者都设置，优先级更高）

---

## 数据库语义约定

> 状态：**Stable**

### Span 命名规则

Span 名称按以下优先级确定：

1. `{db.query.summary}` — 若摘要可用
2. `{db.operation.name} {target}` — 若有低基数操作名
3. `{target}` 单独使用 — 若操作名不可用
4. `{db.system.name}` — 兜底（操作名和目标均不可用时）

`{target}` 解析优先级：
- `db.collection.name` — 针对特定集合的操作
- `db.stored_procedure.name` — 存储过程操作
- `db.namespace` — 命名空间范围的操作
- `server.address:server.port` — 其他所有操作

若某操作没有匹配的目标，则省略 `{target}`。例如：`SELECT * FROM (SELECT * FROM table) t` 的 Span 名称仅为 `SELECT`。

### Span 定义

**Span Kind：** 应为 `CLIENT`；内存数据库调用可为 `INTERNAL`。

**Span 状态：** 遵循 Recording Errors 文档。

#### 属性列表

| 键 | 类型 | 要求级别 | 描述 | 示例 |
|----|------|----------|------|------|
| `db.system.name` | string | Required | 客户端检测到的 DBMS 产品标识 | `other_sql`, `mysql`, `postgresql` |
| `db.collection.name` | string | Conditionally Required（单集合且易获取时） | 集合/表名 | `public.users`, `customers` |
| `db.namespace` | string | Conditionally Required（若可用） | 完全限定的数据库名 | `customers`, `test.users` |
| `db.operation.name` | string | Conditionally Required（若有单一操作名） | 操作或命令名称 | `findAndModify`, `SELECT` |
| `db.response.status_code` | string | Conditionally Required（操作失败且有状态码时） | 数据库响应状态码 | `102`, `ORA-17002`, `404` |
| `error.type` | string | Conditionally Required（操作失败时） | 错误类别 | `timeout`, `500` |
| `server.port` | int | Conditionally Required（非默认端口且设置了 `server.address`） | 服务器端口号 | `80`, `443` |
| `db.operation.batch.size` | int | Recommended | 批处理中的操作数量 | `2`, `3`, `4` |
| `db.query.summary` | string | Recommended（若可用或可生成） | 低基数查询摘要 | `SELECT wuser_table` |
| `db.query.text` | string | Recommended（若已脱敏或参数化） | 数据库查询文本 | `SELECT * FROM wuser_table where username = ?` |
| `db.stored_procedure.name` | string | Recommended（若适用） | 存储过程名称 | `GetCustomer` |
| `network.peer.address` | string | Recommended（若适用） | 数据库节点的对端地址 | `10.1.2.80`, `/tmp/my.sock` |
| `network.peer.port` | int | Recommended（仅设置了 `network.peer.address` 时） | 对端端口号 | `65123` |
| `server.address` | string | Recommended | 数据库主机名 | `example.com`, `10.1.2.80` |
| `db.query.parameter.<key>` | string | Opt-In | 按名称或索引标识的查询参数 | `someval`, `55` |
| `db.response.returned_rows` | int | Opt-In | 操作返回的行数 | `10`, `1000` |

**建议在 Span 创建时提供的属性**（用于采样决策）：
`db.collection.name`, `db.namespace`, `db.operation.name`, `db.query.summary`, `db.query.text`, `db.system.name`, `server.address`, `server.port`

### 关键属性说明

**`db.system.name`：** 实际 DBMS 可能与客户端标识的不同——例如，连接到 CockroachDB 的 PostgreSQL 库会上报 `postgresql`。

**`db.collection.name`：** 系统支持非批处理操作中的多集合查询时，不应从 `db.query.text` 中提取。按原样捕获，不做大小写标准化。

**`db.namespace`：** 多命名空间组件应从最通用到最具体依次拼接，用 `|` 分隔。省略缺失组件及其分隔符。

**`db.operation.name`：** 非批处理场景中可能有多个操作时，不应从查询文本中提取。将连续空格标准化为单个空格。批处理时操作名相同则加前缀 `BATCH `；否则使用 `BATCH`。

**`db.response.status_code`：** 表示错误、部分成功、警告或结果区分。含义因系统而异。

**`error.type`：** 应匹配 `db.response.status_code` 或规范的异常名称。存在包装时，优先使用最具体/原始的异常。

**`db.operation.batch.size`：** 批处理要求单次调用中有两个或更多明确独立的操作。接受多个操作数的单操作 API（如 Redis `MGET`）不是批处理。单参数集参数化调用不是批处理。空批处理请求设置为 `0`。非批处理操作**不应**设置此属性。

**`db.query.summary`：** 批处理时摘要相同则加前缀 `BATCH `；否则使用 `BATCH`。

**`db.query.text`：** 非参数化文本默认不应采集，除非已脱敏。参数化文本应默认采集。批处理时文本相同则使用该文本；否则用 `; ` 拼接。

**`db.query.parameter.<key>`：** 未命名参数使用从 0 开始的索引作为键。批处理操作上**不应**捕获。

**`db.response.returned_rows`：** Span 结束时观测到的行数。

### `db.system.name` 知名标识符

若列出的值适用，则**必须**使用。自定义值必须全小写，不含版本号。`other_sql` 仅作为未知 SQL 兼容系统的兜底——若已知具体 DBMS，必须使用其标识符。

**Stable 值：**

| 值 | 数据库 |
|----|--------|
| `mariadb` | MariaDB |
| `microsoft.sql_server` | Microsoft SQL Server |
| `mysql` | MySQL |
| `postgresql` | PostgreSQL |

**Development 值（部分）：**

| 值 | 数据库 |
|----|--------|
| `aws.dynamodb` | Amazon DynamoDB |
| `aws.redshift` | Amazon Redshift |
| `azure.cosmosdb` | Azure Cosmos DB |
| `cassandra` | Apache Cassandra |
| `clickhouse` | ClickHouse |
| `cockroachdb` | CockroachDB |
| `couchbase` | Couchbase |
| `couchdb` | Apache CouchDB |
| `elasticsearch` | Elasticsearch |
| `gcp.spanner` | Google Cloud Spanner |
| `hbase` | Apache HBase |
| `hive` | Apache Hive |
| `ibm.db2` | IBM Db2 |
| `influxdb` | InfluxDB |
| `memcached` | Memcached |
| `mongodb` | MongoDB |
| `neo4j` | Neo4j |
| `opensearch` | OpenSearch |
| `oracle.db` | Oracle Database |
| `other_sql` | 未知 SQL 兼容 DBMS 兜底 |
| `redis` | Redis |
| `sqlite` | SQLite |
| `trino` | Trino |

完整列表还包括：`actian.ingres`, `derby`, `firebirdsql`, `geode`, `h2database`, `hsqldb`, `ibm.informix`, `ibm.netezza`, `instantdb`, `intersystems.cache`, `sap.hana`, `sap.maxdb`, `softwareag.adabas`, `teradata`

### 数据库客户端 Span 时长

Span 应覆盖调用方观测到的对应 API 调用的完整时长，包括对瞬态问题的任何重试。若客户端库可能在初始调用返回后异步清理响应，Span 应在初始返回时或之后结束，而非在异步清理期间结束。

### `db.query.text` 脱敏

默认仅在脱敏能去除敏感数据时采集 `db.query.text`。脱敏必须将所有字面量（字符串、数字、日期/时间、布尔、区间、二进制、十六进制）替换为占位符，默认为 `?`，除非 `?` 在目标系统中有定义含义。

参数化查询文本**不应**脱敏——使用参数化本身表明敏感数据在参数中而非查询结构中。

IN 子句可选择性折叠，例如 `IN (?, ?, ?)` → `IN (?)`，以控制非常长的子句和基数。实现可为性能考虑截断脱敏后的值。

### 查询摘要生成

`db.query.summary` 提供缩短的、低基数表示。不应包含动态或敏感数据。

- `db.query.text` 标识单个查询（可能高基数，可能很长）
- `db.query.summary` 是 Span 名称和指标属性的分组键——只有对性能有重大影响的信息才应出现

摘要格式：`{operation1} {target1} {operation2} {target2} ...`

操作和目标的值应按提供的原样捕获，不做大小写标准化。摘要应截断至 255 个字符（不在 token 中间截断）。

**示例：**

| 查询 | `db.query.summary` |
|------|---------------------|
| `SELECT * FROM wuser_table WHERE username = ?` | `SELECT wuser_table` |
| `INSERT INTO shipping_details ... SELECT ... FROM orders ...` | `INSERT shipping_details SELECT orders` |
| `SELECT * FROM songs, artists WHERE ...` | `SELECT songs artists` |
| `SELECT order_date FROM (SELECT * FROM orders JOIN customers ...)` | `SELECT SELECT orders customers` |
| `SELECT * FROM "song list", 'artists'` | `SELECT "song list"'artists'` |
| JDBC 存储过程调用 `{call some_stored_procedure}` | `call some_stored_procedure` |
| MS SQL Server `CommandType.StoredProcedure` with `some_stored_procedure` | `EXECUTE some_stored_procedure` |

### 上下文传播

> 状态：**Development**

#### SQL Commenter

实现可通过 SQL commenter 传播上下文，即在执行前向 SQL 查询注入注释。默认**不应**启用，可作为可选项。

注释应追加到查询末尾。用户提供的传播器可覆盖全局传播器。

**示例：**

W3C TraceContext：
```sql
SELECT * FROM songs /*traceparent='00-4bf92f...', tracestate='congo%3D...'*/
```

自定义传播器（`service.name=shoppingcart`）：
```sql
SELECT * FROM songs /*service.name='shoppingcart'*/
```

**注意：** 包含 `traceparent` 等高基数注释可能会降低 MySQL 预处理语句、Oracle 和 SQL Server 的性能。

### 迁移/稳定性指南

使用 v1.24.0 或更早版本的实现：
- 在当前主版本内**不应**更改发出的约定版本
- 应引入环境变量 `OTEL_SEMCONV_STABILITY_OPT_IN`（逗号分隔）：
  - `database`：仅发出稳定约定，停止发出旧的实验性约定
  - `database/dup`：同时发出两套（若两者都设置，优先级更高）
  - 默认（无值）：继续发出之前的实验性约定
- 在双发出开始后至少六个月内，应维护现有主版本（至少提供安全补丁）
- 可在下一主版本中删除环境变量，仅发出稳定约定

---

## 消息系统语义约定

> 状态：**Development**

### 基本概念定义

**消息（Message）：** 可能包含元数据（键/值形式）的信封（正文可为空）。由生产者发送到物理代理和逻辑目标。可传递给 0、1 或多个消费者。

**生产者（Producer）：** 创建并将消息或批次传输到中间层或消费者的特定实例或进程。某些系统称之为"发布"。

**消费者（Consumer）：** 接收消息、处理消息并确认消息。接收 = 从中间层获取；处理 = 对内容采取行动；确认 = 通知中间层成功。

**中间层（Intermediary）：** 仅用于将消息转发给下一个接收者（另一个中间层或消费者）。

**目标（Destinations）：** 消息发送和消费的实体，通过名称标识（URL 或简单标识符）。例如：Kafka 主题、RabbitMQ 队列。

**消息消费：** 分多步进行：底层接收，然后逻辑处理。
- **消费者组（Consumer Groups）：** 用于负载均衡、广播和独立偏移管理的逻辑分组
- **订阅（Subscriptions）：** 允许多个消费者通过负载均衡、持久化、过滤等从主题接收消息的实体

**会话（Conversations）：** 通过回复关系分组的消息，通常通过"In-Reply-To"元数据或关联/会话 ID。可跨越多个目标。

**临时/匿名目标：** 短生命周期的目标，通常未命名或自动命名，为特定通信伙伴建立。

### 上下文传播

*消息创建上下文*由生产者创建并传播给消费者。它使生产者和消费者追踪之间的关联独立于传输层。生产者应以防篡改的方式将此上下文附加到每条消息。

### Span 命名规则

格式：`{messaging.operation.name} {destination}`

目标优先级：
1. `messaging.destination.template`（推荐）
2. `messaging.destination.name`（若非临时/匿名）
3. `server.address:server.port`（仅当没有特定目标时）

示例：`publish shop.orders`、`process topic with spaces`、`settle AuthenticationRequest-Conversations`

### 操作类型

| 类型 | 描述 |
|------|------|
| `create` | 消息创建/传递给客户端库；始终单消息；为批次提供唯一创建上下文 |
| `send` | 一条或多条消息提供给中间层；若为单消息可作为创建上下文 |
| `receive` | 消费者基于拉取的检索 |
| `process` | 推送给消费者（回调/处理器） |
| `settle` | 一条或多条消息被确认 |

### Span Kind

| 操作 | Span Kind |
|------|-----------|
| `create` | `PRODUCER` |
| `send` | `PRODUCER`（若用作创建上下文），否则 `CLIENT` |
| `receive` | `CLIENT` |
| `process` | `CONSUMER` |
| `settle` | `CLIENT` |

### 追踪结构

#### 生产者 Span

- **"Create" Span：** 可选，仅单消息，用于批处理场景中的唯一创建上下文
- **"Send" Span：** 发布时必需；可覆盖单条或批量消息
- 若用户提供了自定义创建上下文，**不应**修改它，也不应创建"Create" Span
- "Send" Span **应**始终链接到注入消息的创建上下文
- 单消息 API：推荐只创建"Send" Span
- 批处理 API：推荐为每条消息创建一个"Create" Span，再加一个"Send" Span

#### 消费者 Span

- **"Receive" Span：** 拉取场景，应用主动检索
- **"Process" Span：** 推送场景（回调/处理器）。也可补充"Receive" Span
- 预取/缓存消息在转发给调用者之前，两者都不必创建
- 两者可覆盖单条消息、批次，甚至零消息
- 每个都应链接到各消息的创建上下文
- Span 链接是默认关联机制，原因：(a) 适用于所有消息模型；(b) 处理批次（Span 只有一个父级）；(c) 当处理发生在另一个活跃上下文内时有效（如 HTTP 服务端 Span）

#### Settle Span

- 每次手动或自动确认都**应**创建
- 单个 Span 可覆盖一条或多条消息
- **可**链接到每条消息的创建上下文

### 消息系统属性

命名空间：`messaging.message`、`messaging.destination`、`messaging.batch`、`messaging.consumer`，以及系统专属的 `messaging.{system}`。

#### 必要属性（Required）

| 属性 | 类型 | 描述 | 示例 |
|------|------|------|------|
| `messaging.operation.name` | string | 系统特定的操作名称 | `ack`, `nack`, `send` |
| `messaging.system` | string | 客户端检测到的消息系统标识 | `activemq`, `aws.sns`, `aws_sqs` |

#### 条件必要属性（Conditionally Required）

| 属性 | 类型 | 条件 | 描述 | 示例 |
|------|------|------|------|------|
| `error.type` | string | 操作失败时 | 操作结束时的错误类别 | `amqp:decode-error`, `KAFKA_STORAGE_ERROR` |
| `messaging.batch.message_count` | int | Span 描述批处理操作时 | 批次中发送/接收/处理的消息数 | `0`, `1`, `2` |
| `messaging.consumer.group.name` | string | 若适用 | 消费者组名称 | `my-group`, `indexer` |
| `messaging.destination.anonymous` | boolean | 若为 true | 目标是否为匿名 | — |
| `messaging.destination.name` | string | 若为单消息或批次中所有消息相同 | 消息目标名称（队列/主题标识符） | `MyQueue`, `MyTopic` |
| `messaging.destination.subscription.name` | string | 若适用 | 消费消息的订阅名称 | `subscription-a` |
| `messaging.destination.template` | string | 若可用 | 目标名称的低基数表示 | `/customers/{customerId}` |
| `messaging.destination.temporary` | boolean | 若为 true | 目标是否为临时的 | — |
| `messaging.operation.type` | string | 若适用 | 消息操作类型；自定义时必须低基数 | `create`, `send`, `receive` |
| `server.address` | string | 若可用 | 代理域名（不做反向 DNS）或 IP/socket | `example.com`, `10.1.2.80` |

#### 推荐属性（Recommended）

| 属性 | 类型 | 描述 | 示例 |
|------|------|------|------|
| `messaging.client.id` | string | 客户端唯一标识符 | `client-5`, `myhost@8742@s8083jm` |
| `messaging.destination.partition.id` | string | 分区标识符，在目标名称中唯一 | `1` |
| `messaging.message.conversation_id` | string | 会话/关联 ID | `MyConversationId` |
| `messaging.message.id` | string | 单消息 Span 推荐；消息的系统标识符 | `452a7c7c7c7048c2f887f61572b18fc2` |
| `network.peer.address` | string | 操作使用的中间层节点对端地址 | `10.1.2.80`, `/tmp/my.sock` |
| `network.peer.port` | int | 仅设置了 `network.peer.address` 时必需 | `65123` |
| `server.port` | int | 服务器端口；客户端侧应反映代理后的端口 | `80`, `8080`, `443` |

#### 可选属性（Opt-In）

| 属性 | 类型 | 描述 | 示例 |
|------|------|------|------|
| `messaging.message.body.size` | int | 消息正文大小（字节）；若两者已知优先未压缩 | `1439` |
| `messaging.message.envelope.size` | int | 正文 + 元数据大小（字节）；若两者已知优先未压缩 | `2738` |

#### `messaging.operation.type` 知名值

`create`、`send`、`receive`、`process`、`settle` — 均为 Development 稳定性

#### `messaging.system` 知名值

`activemq`, `aws.sns`, `aws_sqs`, `eventgrid`, `eventhubs`, `gcp_pubsub`, `jms`, `kafka`, `pulsar`, `rabbitmq`, `rocketmq`, `servicebus` — 均为 Development 稳定性

### 批处理操作中的单条消息属性记录

批处理时，若属性值在所有消息中相同，则设置在批次 Span 上。若值不同，则设置在描述各条消息的 Span 链接上。某些系统（Kafka、Azure Event Grid）允许批量发送到不同主题，使目标属性在单次操作中可变。

### 消息系统示例

#### 多消费者主题（RabbitMQ）

生产者发布到主题 "T"；两个消费者各自接收。

- 生产者：`publish T`，SpanKind `PRODUCER`
- 消费者 1 和 2：`consume T`，SpanKind `CONSUMER`，父级 = 生产者 Span，链接 = 生产者 Span
- 两个消费者共享 `messaging.message.id = "a"`，`messaging.system = "rabbitmq"`

#### 批量接收（Kafka）

生产者向主题 "Q" 发送两条消息（a1, a2）；消费者在一个批次中接收两者。

- 生产者 A 和 B：`send Q`，SpanKind `PRODUCER`，各有消息 ID
- 消费者：`poll Q`，SpanKind `CLIENT`，链接到两个生产者 Span，链接上有 `messaging.message.id`，`messaging.batch.message_count = 2`

#### 带"Create" Span 的批量发布（Kafka）

两个"Create" Span（每条消息一个）加一个"Send" Span；两个独立消费者各接收一条消息。

- Create A 和 B：`create Q`，SpanKind `PRODUCER`
- Send：`send Q`，SpanKind `CLIENT`，链接到两个 Create Span，`messaging.batch.message_count = 2`
- 消费者 1 和 2：`poll Q`，SpanKind `CLIENT`，各自链接到对应的 Create Span

#### 不带"Create" Span 的批量发布（Kafka）

单个"Send" Span 上下文注入到两条消息；两个消费者各接收一条。

- 生产者：`send Q`，SpanKind `PRODUCER`，`messaging.batch.message_count = 2`
- 消费者 1 和 2：`poll Q`，SpanKind `CLIENT`，各自链接到 Send Span，各有 `messaging.message.id` 值

---

## 资源语义约定

资源表示产生遥测数据的实体的属性集合。例如，在 Kubernetes 上的容器中运行的生产进程，其资源可包含：进程名称、Pod 名称、命名空间、部署名称等。

### 服务（Service）

> 详见 `service.md`

逻辑组件的分组。

### Telemetry SDK（Stable）

描述捕获检测数据的 SDK。

| 属性 | 要求级别 | 类型 | 说明 |
|------|----------|------|------|
| `telemetry.sdk.language` | Required | string | SDK 语言（如 `python`, `go`, `java`） |
| `telemetry.sdk.name` | Required | string | 官方 SDK 必须为 `"opentelemetry"` |
| `telemetry.sdk.version` | Required | string | 版本字符串，如 `1.2.3` |

**语言知名值（均为 Stable）：**
`cpp`, `dotnet`, `erlang`, `go`, `java`, `kotlin`, `nodejs`, `php`, `python`, `ruby`, `rust`, `swift`, `webjs`

**命名注意：** 自定义 SDK 必须使用完全限定的类/模块标识符——`"opentelemetry"` 为保留值，不得重用。

### Telemetry Distro（Stable）

描述包装 SDK 的发行版。

| 属性 | 要求级别 | 类型 | 说明 |
|------|----------|------|------|
| `telemetry.distro.name` | Recommended | string | 官方发行版应以 `opentelemetry-` 开头 |
| `telemetry.distro.version` | Recommended | string | 版本字符串，如 `1.2.3` |

### 计算单元（Compute Unit）

> 状态：**Development**

覆盖：容器（Container）、函数即服务（FaaS）、进程（Process）、Web 引擎（Web Engine）。

### 计算实例（Compute Instance）

> 状态：**Development**

覆盖：主机（Host）属性。

### 环境（Environment）

> 状态：**Development**

覆盖：操作系统（OS）、设备（Device）、云（Cloud）、CI/CD、部署（Kubernetes、OpenShift、CloudFoundry）、浏览器（Browser）。

### 版本属性（Stable）

版本字段（如 `service.version`）为纯字符串——语义版本、git 哈希或任意标识符均有效。

### 云提供商专属属性（Development）

适用于有效 `cloud.provider` 值：
- `alibaba_cloud`（阿里云）
- `aws`（亚马逊云）
- `gcp`（谷歌云）
- `azure`（微软 Azure）
- `tencent_cloud`（腾讯云）
- Heroku dyno

### 特殊处理属性

**专用环境变量：** `service.name` 可通过 OTel 环境变量规范中的环境变量配置。

**SDK 提供的默认值：** SDK 必须提供 `service.name` 以及 `telemetry.sdk` 组中的所有属性。

### 资源约定分区页面

以下领域有独立规范页面：
Android、Browser、CI/CD、Cloud、Cloud Provider、CloudFoundry、Container、Deployment、Device、FaaS、Host、Kubernetes、OS、Process、Service、Webengine、z/OS Software

---

## 稳定性等级说明

OpenTelemetry 语义约定的属性和功能按以下稳定性等级分类：

| 等级 | 含义 |
|------|------|
| **Stable（稳定）** | 已完成，向后兼容，可在生产中安全使用 |
| **Release Candidate（候选发布）** | 接近稳定，可能有细微调整，但不会有重大破坏性变更 |
| **Development（开发中）** | 实验性，可能在未来版本中发生变更，谨慎用于生产 |

### 要求级别说明

| 级别 | 含义 |
|------|------|
| **Required** | 必须提供此属性 |
| **Conditionally Required** | 在满足特定条件时必须提供 |
| **Recommended** | 推荐提供，但不强制 |
| **Opt-In** | 可选，仅在配置启用时提供 |

### 迁移策略

各领域（HTTP、数据库等）均提供 `OTEL_SEMCONV_STABILITY_OPT_IN` 环境变量来帮助从旧约定迁移到新约定：

- **默认（无值）：** 继续发出旧的实验性约定（向后兼容）
- **`{domain}`：** 仅发出新的稳定约定
- **`{domain}/dup`：** 同时发出新旧两套约定（迁移过渡期使用）

---

## 参考链接

- [OpenTelemetry 语义约定规范](https://opentelemetry.io/docs/specs/semconv/)
- [通用属性](https://opentelemetry.io/docs/specs/semconv/general/attributes/)
- [HTTP Span 约定](https://opentelemetry.io/docs/specs/semconv/http/http-spans/)
- [HTTP 指标约定](https://opentelemetry.io/docs/specs/semconv/http/http-metrics/)
- [数据库客户端 Span](https://opentelemetry.io/docs/specs/semconv/database/database-spans/)
- [消息系统 Span](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/)
- [资源约定](https://opentelemetry.io/docs/specs/semconv/resource/)
- [生成式 AI 约定（独立仓库）](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/gen-ai/)

---
