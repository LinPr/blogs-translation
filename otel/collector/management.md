# Collector 管理

> 原文: https://opentelemetry.io/docs/collector/management/

## 大规模管理 OpenTelemetry Collector

本页面介绍如何大规模管理 OpenTelemetry Collector 部署，重点讲解 OpAMP（开放代理管理协议）。

---

## 核心代理管理任务

在大规模场景下管理遥测代理（如 OpenTelemetry Collector），通常需要完成以下五项核心任务：

1. **查询代理信息与配置** — 获取代理的版本、操作系统详情、能力列表及数据管道配置
2. **升级/降级代理** — 更新代理的基础功能及插件
3. **推送配置** — 因环境变更或策略调整而下发新的配置
4. **健康与性能监控** — 监控 CPU/内存使用率、数据处理速率、背压指标（建议通过 OTel 自身实现）
5. **连接管理** — TLS 证书轮换与吊销

---

## OpAMP（开放代理管理协议）

**OpAMP** 是一种新兴的开源标准，用于对遥测代理（包括 Collector、Fluent Bit 等）进行大规模集群管理。

OpAMP 是一种**客户端/服务器协议**，支持通过 **HTTP** 或 **WebSocket** 进行通信。

### 架构组成

| 组件 | 角色 | 说明 |
|------|------|------|
| OpAMP Server | 控制平面 | 负责编排管理一组遥测代理 |
| OpAMP Client（进程内） | 数据平面 | 直接集成在 Collector 进程内 |
| OpAMP Client（进程外/Supervisor） | 数据平面 | 以独立 Supervisor 二进制文件运行，负责与 Server 通信并控制代理 |

**Supervisor** 处理与 OpAMP Server 的通信，并负责控制代理行为（配置下发、升级等）。Supervisor 与代理之间的通信方式不在 OpAMP 规范范围内。

---

## 快速上手：配置 OpAMP

> 前置要求：Go 1.22 或更高版本

### 第一步：启动 OpAMP Server

克隆 `opamp-go` 仓库并运行示例服务器：

```sh
git clone https://github.com/open-telemetry/opamp-go.git
```

进入示例服务器目录并启动：

```sh
# 在 ./opamp-go/internal/examples/server 目录下执行
go run .
```

服务器将在端口 `4320` 上监听 OpAMP 连接，并在 `http://localhost:4321/` 提供管理 UI。

### 第二步：安装 OTel Collector Contrib

下载并安装 OpenTelemetry Collector Contrib 发行版，将其可执行文件路径记录为 `$OTEL_COLLECTOR_BINARY`。

### 第三步：下载 OpAMP Supervisor

根据操作系统和架构下载对应的 `opampsupervisor` 二进制文件（版本 v0.157.0）：

| 平台 | 架构 | 下载地址 |
|------|------|----------|
| Linux | amd64 | `https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/cmd%2Fopampsupervisor%2Fv0.157.0/opampsupervisor_0.157.0_linux_amd64` |
| Linux | arm64 | `https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/cmd%2Fopampsupervisor%2Fv0.157.0/opampsupervisor_0.157.0_linux_arm64` |
| Linux | ppc64le | `https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/cmd%2Fopampsupervisor%2Fv0.157.0/opampsupervisor_0.157.0_linux_ppc64le` |
| macOS | amd64 | `https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/cmd%2Fopampsupervisor%2Fv0.157.0/opampsupervisor_0.157.0_darwin_amd64` |
| macOS | arm64 | `https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/cmd%2Fopampsupervisor%2Fv0.157.0/opampsupervisor_0.157.0_darwin_arm64` |
| Windows | amd64 | `https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/cmd%2Fopampsupervisor%2Fv0.157.0/opampsupervisor_0.157.0_windows_amd64.exe` |

**Windows 特别说明：** 下载后需解除文件锁定：

```powershell
Invoke-WebRequest -Uri "https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/cmd%2Fopampsupervisor%2Fv0.157.0/opampsupervisor_0.157.0_windows_amd64.exe" -OutFile "opampsupervisor.exe"
Unblock-File -Path "opampsupervisor.exe"
```

### 第四步：创建 supervisor.yaml

创建 Supervisor 配置文件 `supervisor.yaml`：

```yaml
server:
  endpoint: wss://127.0.0.1:4320/v1/opamp
  tls:
    insecure_skip_verify: true

capabilities:
  accepts_remote_config: true
  reports_effective_config: true
  reports_own_metrics: false
  reports_own_logs: true
  reports_own_traces: false
  reports_health: true
  reports_remote_config: true

agent:
  executable: $OTEL_COLLECTOR_BINARY   # 替换为实际的 Collector 可执行文件路径

storage:
  directory: ./storage
```

**配置项说明：**

| 配置项 | 说明 |
|--------|------|
| `server.endpoint` | OpAMP Server 的 WebSocket 端点地址 |
| `server.tls.insecure_skip_verify` | 是否跳过 TLS 证书验证（仅用于本地测试） |
| `capabilities.accepts_remote_config` | 是否接受来自 Server 的远程配置 |
| `capabilities.reports_effective_config` | 是否向 Server 上报当前生效的配置 |
| `capabilities.reports_own_metrics` | 是否上报 Supervisor 自身的指标 |
| `capabilities.reports_own_logs` | 是否上报 Supervisor 自身的日志 |
| `capabilities.reports_own_traces` | 是否上报 Supervisor 自身的链路追踪数据 |
| `capabilities.reports_health` | 是否上报代理健康状态 |
| `capabilities.reports_remote_config` | 是否向 Server 上报当前远程配置 |
| `agent.executable` | Collector 可执行文件的路径 |
| `storage.directory` | Supervisor 存储目录（用于保存配置、日志等） |

### 第五步：启动 Supervisor

```sh
./opampsupervisor --config=./supervisor.yaml
```

Supervisor 启动后将自动拉起 Collector。访问 `http://localhost:4321/`，可在管理 UI 的代理列表中看到已连接的 Collector。

### 第六步：通过 UI 推送远程配置

在管理 UI 的 **"Additional Configuration"** 输入框中粘贴以下配置，然后点击 **"Save and Send to Agent"**：

```yaml
receivers:
  hostmetrics:
    collection_interval: 10s
    scrapers:
      cpu:

exporters:
  debug:
    verbosity: detailed

service:
  pipelines:
    metrics:
      receivers: [hostmetrics]
      exporters: [debug]
```

**验证配置是否生效：**

- 通过 HTTP 接口查看指标：
  ```sh
  curl localhost:8888/metrics
  ```
- 查看代理日志：
  ```sh
  cat ./storage/agent.log
  ```

---

## OpAMP 协议详解

### 通信模型

OpAMP 采用客户端/服务器架构，支持两种传输方式：

| 传输方式 | 特点 | 适用场景 |
|----------|------|----------|
| **WebSocket** | 全双工、异步 | 需要服务器主动推送时优先使用 |
| **Plain HTTP** | 半双工、同步 | 客户端轮询服务器（默认间隔 30 秒） |

- 默认 URL 路径：`/v1/opamp`
- 默认端口：`4320`

### 消息格式

#### WebSocket 消息格式

每条 WebSocket 消息包含：
1. **头部（Header）** — 一个 varint 编码的无符号 64 位整数（当前值固定为 `0`，其他值保留）
2. **数据（Data）** — Protobuf 编码的 `AgentToServer` 或 `ServerToAgent` 消息

数据字段大小 = 消息总大小 - 头部字节大小

#### HTTP 传输

- 客户端以 `POST` 请求发送数据
- Content-Type：`application/x-protobuf`
- 支持 gzip 压缩：`Content-Encoding: gzip`
- 客户端应在请求头中设置 `OpAMP-Instance-UID`（UUID v7 格式的实例唯一标识符）

---

## 核心消息结构

### AgentToServer（代理到服务器）

| 字段 | 说明 |
|------|------|
| `instance_uid` | UUID v7 格式，代理实例的全局唯一标识符 |
| `sequence_num` | 单调递增序列号，服务器用于检测消息丢失 |
| `agent_description` | 代理类型、版本、操作系统、标识属性等 |
| `capabilities` | `AgentCapabilities` 标志位掩码 |
| `health` | `ComponentHealth` 健康状态树 |
| `effective_config` | 当前生效的配置 |
| `remote_config_status` | 最近一次服务器配置的应用状态（已应用/应用中/失败） |
| `package_statuses` | 每个已知包的状态 |
| `agent_disconnect` | 断开连接前的最后一条消息中必须设置此字段 |
| `flags` | 标志位，如 `RequestInstanceUid`（请求服务器分配新 UID） |

### ServerToAgent（服务器到代理）

| 字段 | 说明 |
|------|------|
| `instance_uid` | 回显代理的 UID |
| `error_response` | 处理失败时设置，与其他字段互斥 |
| `remote_config` | 向代理提供的配置 |
| `connection_settings` | 更新后的连接凭证/端点信息 |
| `packages_available` | 可用包列表 |
| `flags` | 标志位，如 `ReportFullState`（请求代理重新上报完整状态） |
| `capabilities` | 服务器能力标志位掩码 |
| `agent_identification` | 可用于覆盖代理的 `instance_uid` |
| `command` | 命令，如 `Restart`（重启代理） |

---

## 代理能力（AgentCapabilities）标志位

| 标志位 | 值 | 说明 |
|--------|----|------|
| `ReportsStatus` | 0x01 | 上报状态（必选） |
| `AcceptsRemoteConfig` | 0x02 | 接受远程配置 |
| `ReportsEffectiveConfig` | 0x04 | 上报当前生效配置 |
| `AcceptsPackages` | 0x08 | 接受包更新 |
| `ReportsPackageStatuses` | 0x10 | 上报包状态 |
| `ReportsOwnTraces` | 0x20 | 上报自身链路追踪数据 |
| `ReportsOwnMetrics` | 0x40 | 上报自身指标 |
| `ReportsOwnLogs` | 0x80 | 上报自身日志 |
| `AcceptsOpAMPConnectionSettings` | 0x100 | 接受 OpAMP 连接设置更新 |
| `AcceptsRestartCommand` | 0x400 | 接受重启命令 |
| `ReportsHealth` | 0x800 | 上报健康状态 |
| `ReportsRemoteConfig` | 0x1000 | 上报远程配置 |
| `ReportsHeartbeat` | 0x2000 | 发送心跳 |

---

## 状态上报

客户端必须在以下情况下发送状态报告：
- 建立连接后立即发送（作为第一条消息）
- 代理状态发生变化时

服务器始终会对每条 `AgentToServer` 消息返回 `ServerToAgent` 响应。

### 状态压缩

未发生变化的子消息（如 `AgentDescription`、`ComponentHealth`、`EffectiveConfig` 等）可以省略，以减少传输数据量。

服务器通过 `sequence_num` 检测消息丢失；若检测到序列号不连续，服务器将发送 `ReportFullState` 标志，要求客户端重新上报完整状态。

> **重要规则：** 如果处理某条 `ServerToAgent` 消息后代理状态没有发生任何实际变化，客户端**不得**发送状态报告，否则将导致无限消息循环。

---

## 远程配置管理

远程配置是可选功能。服务器在 `ServerToAgent` 消息中通过 `AgentRemoteConfig` 字段下发配置。代理将远程配置与本地配置合并，形成**生效配置（Effective Configuration）**，并将其上报给服务器。

配置以命名文件映射的形式表示：

```
AgentRemoteConfig
  └── AgentConfigMap
        └── AgentConfigFile
              ├── body (原始字节内容)
              └── content_type (MIME 类型，可选)
```

- 文件名在集合中必须唯一
- 单文件配置可使用空字符串作为 key

---

## 连接设置管理

服务器可为三类目标更新连接设置：

| 目标类型 | 说明 |
|----------|------|
| OpAMP Server 自身 | 端点、请求头、TLS 证书、心跳间隔 |
| 自身遥测后端 | 代理自身指标、链路追踪、日志的独立 OTLP 端点 |
| 其他命名目标 | 代理特定的目标，如 OTel Collector 导出器 |

> 服务器只能为代理已声明支持的能力提供连接设置。

### OpAMP 连接设置更新流程（服务器发起）

1. 服务器生成新凭证并保存
2. 服务器在 `ServerToAgent` 中发送 `ConnectionSettingsOffers`
3. 客户端将新设置保存为"候选设置"，然后断开连接
4. 客户端使用新设置重新连接
5. **连接成功：** 双方删除旧凭证；客户端将新设置标记为"有效"
6. **连接失败：** 客户端回退到旧设置

> **注意：** 仅使用临时存储的代理应拒绝证书更新请求，以避免重启后丢失访问权限。

### 首次信任（TOFU - Trust On First Use）

没有客户端证书的代理将在无证书状态下连接，发送状态报告，并等待服务器审批。审批通过后，执行标准的连接设置更新流程。

### 首次使用注册（Registration On First Use）

代理出厂时携带共享的引导凭证。首次连接时，服务器立即将其轮换为每个代理独有的凭证。

### 代理发起的 CSR 流程（开发中）

1. 代理生成密钥对和 CSR（证书签名请求）
2. 通过 `AgentToServer` 发送 CSR 给服务器
3. 服务器验证后签发证书（自签名或通过 CA 签发）
4. 服务器通过 `ConnectionSettingsOffers` 将证书发回给代理
5. **私钥始终保留在代理侧，服务器不持有私钥**

若 CSR 中嵌入了 `instance_uid`，服务器将验证其是否与连接代理的 UID 匹配。更改 AUID 需要重新生成 CSR。

---

## 自身遥测上报

服务器通过 `own_metrics`、`own_traces`、`own_logs` 字段提供 OTLP 目标端点。

代理应按照 OTel 进程约定上报自身进程指标（建议每约 10 秒上报一次），同样适用于链路追踪和日志数据。`AgentDescription` 中的所有 `identifying_attributes` 应出现在 OTLP 资源属性中。

---

## 健康状态上报

`ComponentHealth` 是一个嵌套结构，支持递归描述各子组件的健康状态：

| 字段 | 类型 | 说明 |
|------|------|------|
| `healthy` | bool | 是否健康 |
| `start_time_unix_nano` | uint64 | 启动时间（纳秒时间戳） |
| `last_error` | string | 不健康时的错误信息 |
| `status` | string | 代理自定义的状态字符串 |
| `status_time_unix_nano` | uint64 | 状态更新时间（纳秒时间戳） |
| `component_health_map` | map | 子组件健康状态的递归映射 |

---

## 包管理（Beta）

服务器可通过 `PackagesAvailable` 提供包更新。代理在 `PackageStatuses` 中逐包上报状态。

每个 `PackageStatus` 包含：

| 字段 | 说明 |
|------|------|
| 已安装版本/哈希 | 当前已安装的包版本和内容哈希 |
| 服务器提供的版本/哈希 | 服务器端最新可用版本和内容哈希 |
| 状态 | `INSTALLED` / `INSTALL_PENDING` / `INSTALLING` / `INSTALL_FAILED` / `DOWNLOADING` |
| `download_details` | 当状态为 `DOWNLOADING` 时的下载进度（百分比、速率等） |

`server_provided_all_packages_hash`（所有包的聚合哈希）允许服务器检测是否需要发送完整的包更新列表。

---

## 关键 Protobuf 消息参考

| 消息类型 | 说明 |
|----------|------|
| `AgentToServer` | 代理到服务器的顶层消息 |
| `ServerToAgent` | 服务器到代理的顶层消息 |
| `AgentDescription` | 代理的标识属性和非标识资源属性 |
| `ComponentHealth` | 递归健康状态树 |
| `EffectiveConfig → AgentConfigMap → AgentConfigFile` | 生效配置结构 |
| `RemoteConfigStatus` | 远程配置状态：UNSET / APPLIED / APPLYING / FAILED |
| `ConnectionSettingsOffers` | 连接设置更新：包含哈希、OpAMP、自身遥测端点、其他连接 |
| `OpAMPConnectionSettings` | OpAMP 连接配置：端点、请求头、TLS 证书、心跳间隔、代理等 |
| `TelemetryConnectionSettings` | OTLP 连接配置：端点、请求头、证书、TLS、代理等 |
| `TLSCertificate` | PEM 证书、私钥、CA 证书 |
| `TLSConnectionSettings` | CA PEM、TLS 最低/最高版本、密码套件、跳过验证标志 |
| `ProxyConnectionSettings` | 代理 URL 及 CONNECT 请求头 |
| `ServerToAgentCommand` | 当前仅支持 `Restart`（重启代理） |
| `ServerErrorResponse` | 错误类型：UNKNOWN / BAD_REQUEST / UNAVAILABLE，含可选的 `RetryInfo` |

---

## 安全注意事项

远程配置功能被规范标注为"潜在危险操作"。一个被攻击者控制的 OpAMP Server 可能指示代理读取并上传本地敏感文件。实现者在部署时应充分考虑此威胁模型，并采取适当的安全措施。

---

## 延伸阅读

- **博客文章：** OpAMP 现状（2023 年）
- **博客文章：** 动态修改 Collector 服务遥测配置
- **视频：** 使用 OpAMP Supervisor 实现平滑扩展
- **视频：** 通过 OpAMP 实现远程控制
- **视频：** BindPlane 简介
- **视频：** OpAMP 协议闪电演讲
