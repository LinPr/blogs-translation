# 语义约定规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/semantic-conventions/

**状态:** 开发中 (Development)

---

## 目录

- [概述](#概述)
- [保留属性](#保留属性)
- [保留命名空间](#保留命名空间)
- [覆盖领域](#覆盖领域)
- [基于信号的约定](#基于信号的约定)
- [通用属性](#通用属性)
- [追踪语义约定](#追踪语义约定)
- [数据库语义约定](#数据库语义约定)
- [HTTP 语义约定](#http-语义约定)
- [消息队列语义约定](#消息队列语义约定)
- [RPC 语义约定](#rpc-语义约定)
- [资源语义约定](#资源语义约定)
- [异常语义约定](#异常语义约定)
- [迁移指南](#迁移指南)

---

## 概述

语义约定 (Semantic Conventions) 规范定义了用于描述常见应用概念、协议和操作的标准化键和值。完整的定义存放在专用的 GitHub 仓库中。

语义约定建立了一套共享属性集，为遥测数据在采集、生产和消费过程中赋予统一含义。它们覆盖以下内容：

- **Span 名称与类型** — 追踪 span 的标准命名与分类
- **指标工具与单位** — 指标的标准化定义与度量单位
- **属性名称、类型、含义及有效值** — 统一的属性语义

核心价值在于提供"可在代码库、库和平台之间标准化的通用命名规范"，从而更便于关联和消费可观测性数据。

---

## 保留属性

每个语义约定实现都必须包含以下属性：

### 稳定属性 (Stable)

| 属性 | 说明 |
|---|---|
| `error.type` | 错误类型标识 |
| `exception.message` | 异常消息文本 |
| `exception.stacktrace` | 异常堆栈跟踪信息 |
| `exception.type` | 异常类型名称 |
| `server.address` | 服务端域名（如无需反向 DNS 查找）、IP 地址或 Unix 套接字名称 |
| `server.port` | 服务端端口号（如 80、443、8080） |
| `service.name` | 服务名称标识 |
| `telemetry.sdk.language` | 遥测 SDK 所用编程语言 |
| `telemetry.sdk.name` | 遥测 SDK 名称 |
| `telemetry.sdk.version` | 遥测 SDK 版本号 |
| `url.scheme` | URL 协议方案（如 http、https） |

### 开发中保留属性 (In-Development)

| 属性 | 说明 |
|---|---|
| `service.instance.id` | 标识服务的特定运行实例，用于区分同一服务的多个实例 |

### 必需事件 (Required Event)

- **`exception`** — 在 span 上记录异常的标准事件，与 span 异常强绑定。

---

## 保留命名空间

`otel.*` 命名空间专门保留，用于与非 OpenTelemetry 技术的桥接兼容。

**重要规则：** 不得将 `otel.*` 命名空间用于自定义属性。该命名空间仅用于 OpenTelemetry 内部的兼容性桥接目的。

---

## 覆盖领域

语义约定覆盖以下技术领域：

| 领域 | 说明 |
|---|---|
| **General（通用）** | 基础通用语义约定 |
| **CI/CD** | 流水线和构建系统 |
| **Cloud Providers（云服务商）** | 云服务商特定库的约定 |
| **CloudEvents** | CloudEvents 规范相关约定 |
| **Database（数据库）** | 数据库操作约定 |
| **Exceptions（异常）** | 错误和异常处理约定 |
| **FaaS（函数即服务）** | 函数即服务操作约定（如 AWS Lambda） |
| **Feature Flags（功能标志）** | 功能标志评估约定 |
| **Generative AI（生成式 AI）** | 已迁移至独立的 `semantic-conventions-genai` 仓库 |
| **GraphQL** | GraphQL 实现相关约定 |
| **HTTP** | 客户端和服务端 HTTP 操作约定 |
| **Messaging（消息队列）** | 消息系统和操作约定 |
| **Object Stores（对象存储）** | 对象存储操作约定 |
| **RPC** | 远程过程调用操作约定 |
| **System（系统）** | 系统级别约定 |

---

## 基于信号的约定

语义约定按遥测信号类型组织：

| 信号类型 | 说明 |
|---|---|
| **Events（事件）** | 事件相关的语义约定 |
| **Logs（日志）** | 日志数据的语义约定 |
| **Metrics（指标）** | 指标测量的语义约定 |
| **Profiles（性能剖析）** | 性能剖析数据的语义约定 |
| **Resources（资源）** | 资源描述的语义约定 |
| **Traces/Spans（追踪/跨度）** | 分布式追踪的语义约定 |

---

## 通用属性

通用属性适用于多种 span 类型，按类别组织如下。

### 服务端与客户端属性 (Stable)

**服务端属性：**

| 属性 | 说明 | 状态 |
|---|---|---|
| `server.address` | 服务端域名（无需反向 DNS 查找时），否则为 IP 地址或 Unix 套接字名 | 稳定 |
| `server.port` | 服务端端口号（如 80、443、8080） | 稳定 |

- 这些属性表示逻辑服务器名称和端口，应反映代理等中间件后面的实际服务器。

**客户端属性：**

| 属性 | 说明 | 状态 |
|---|---|---|
| `client.address` | 客户端域名、IP 地址或 Unix 套接字名 | 稳定 |
| `client.port` | 客户端端口号 | 稳定 |

- 从服务端通过中间件观察时，应表示代理后面的实际客户端。

**源/目标属性（无明确客户端/服务端关系时使用）：**

| 属性 | 说明 | 状态 |
|---|---|---|
| `source.address` | 发送方地址 | 开发中 |
| `source.port` | 发送方端口 | 开发中 |
| `destination.address` | 接收方地址 | 开发中 |
| `destination.port` | 接收方端口 | 开发中 |

### 网络核心属性 (Stable)

| 属性 | 说明 | 状态 |
|---|---|---|
| `network.local.address` | 本地端点地址 | 稳定 |
| `network.local.port` | 本地端点端口 | 稳定 |
| `network.peer.address` | 远端对等体地址 | 稳定 |
| `network.peer.port` | 远端对等体端口 | 稳定 |
| `network.transport` | OSI 传输层协议（tcp、udp、pipe、quic、unix） | 稳定 |
| `network.protocol.name` | 应用层协议（http、amqp、mqtt） | 稳定 |
| `network.protocol.version` | 实际使用的协议版本 | 稳定 |
| `network.type` | 网络层类型（ipv4、ipv6） | 稳定 |

### 移动网络连接属性 (Development)

| 属性 | 说明 |
|---|---|
| `network.carrier.name` | 移动运营商名称 |
| `network.carrier.mcc` | 移动国家代码 |
| `network.carrier.mnc` | 移动网络代码 |
| `network.carrier.icc` | ISO 3166-1 国家代码 |
| `network.connection.type` | 连接类型（wifi、cell、wired、unknown、unavailable） |
| `network.connection.subtype` | 详细连接类型（LTE、5G NR、EDGE 等） |

### 服务对等体属性 (Development, Opt-In)

用于访问远程服务的操作：

| 属性 | 说明 |
|---|---|
| `service.peer.name` | 另一端的逻辑服务名称 |
| `service.peer.namespace` | 远程服务的逻辑命名空间 |

### 线程属性 (Development)

| 属性 | 说明 |
|---|---|
| `thread.id` | 当前托管线程 ID（平台特定，如 JVM 中的 `Thread.currentThread().threadId()`） |
| `thread.name` | 当前线程名称（如 "main"） |

### 源代码属性 (Release Candidate)

允许报告负责该操作的代码单元，为 span 提供额外的上下文信息，说明哪个方法或函数发起了该 span。

### 属性设计原则

- 地址属性应包含基于 IP 的协议的 IP 级地址
- 不应进行反向 DNS 查找
- 适用时值应规范化为小写
- 属性应反映逻辑端点，并考虑代理等中间件的影响

---

## 追踪语义约定

**状态:** 混合 (Mixed)

追踪语义约定为分布式追踪中的 span 定义标准属性。

### 目的

- 为知名协议（HTTP、数据库调用）提供一致的属性定义
- 支持监控系统中 span 的正确表示
- 统一跨语言的遥测采集
- 支持多语言环境的交叉分析

### 约定分类

| 类别 | 说明 |
|---|---|
| **General（通用）** | 描述各种操作的通用语义属性 |
| **Compatibility（兼容性）** | 用于 OpenTracing Shim 层等兼容组件 |
| **CloudEvents** | CloudEvents span 的约定 |
| **Cloud Providers（云服务商）** | 云服务商特定的 span 约定 |
| **Database（数据库）** | SQL 和 NoSQL 客户端调用 span 的约定 |
| **Exceptions（异常）** | 与 span 关联的异常记录约定 |
| **FaaS** | 函数即服务约定（如 AWS Lambda） |
| **HTTP** | HTTP 客户端和服务端 span 约定 |
| **Messaging（消息队列）** | 消息系统（队列、发布/订阅）span 约定 |
| **Object Stores（对象存储）** | 对象存储 span 约定 |
| **RPC/RMI** | 远程过程调用约定（如 gRPC） |

---

## 数据库语义约定

**状态:** 混合 (Mixed)

数据库语义约定涵盖数据库客户端 span、指标和日志的标准定义。

### 信号覆盖

| 信号 | 说明 |
|---|---|
| DB Spans | 数据库客户端 span 的约定 |
| DB Metrics | 数据库操作指标的约定 |
| DB Exceptions | 数据库客户端异常的约定 |

### 特定技术约定

针对以下数据库技术提供了专用约定文档：

| 数据库技术 | 说明 |
|---|---|
| AWS DynamoDB | 亚马逊 DynamoDB 约定 |
| Cassandra | Apache Cassandra 约定 |
| Azure Cosmos DB | 微软 Azure Cosmos DB 约定 |
| CouchDB | CouchDB 约定 |
| Elasticsearch | Elasticsearch 约定 |
| HBase | Apache HBase 约定 |
| MongoDB | MongoDB 约定 |
| Microsoft SQL Server | 微软 SQL Server 约定 |
| Oracle Database | Oracle 数据库约定 |
| Redis | Redis 约定 |
| SQL（通用） | 通用 SQL 约定 |
| MariaDB | MariaDB 约定 |
| MySQL | MySQL 约定 |
| PostgreSQL | PostgreSQL 约定 |

### 迁移指南（数据库）

使用 v1.24.0 或更早版本的现有仪表化实现应遵循分阶段推出方法：

- **不要静默升级** — 在当前主版本中继续发出现有的实验性约定。
- **引入 `OTEL_SEMCONV_STABILITY_OPT_IN`** 环境变量（逗号分隔）来控制行为：
  - `database` — 仅发出新的稳定约定
  - `database/dup` — 同时发出旧约定和新约定（用于分阶段推出）；若两者同时存在，此项优先
  - 默认（未设置值）— 继续使用之前的实验性约定
- **在开始双重发出后，至少维护现有主版本 6 个月**（最低进行安全补丁维护）。
- 完全迁移到稳定约定后，可在下一个主版本中**移除**该环境变量。

---

## HTTP 语义约定

**状态:** 混合 (Mixed)

HTTP 语义约定覆盖 HTTP/HTTPS 协议以及 HTTP 1.1、HTTP/2 和 SPDY 版本的 span、指标和日志。

### 信号覆盖

| 信号 | 范围 |
|---|---|
| HTTP Spans | 客户端和服务端 span 约定 |
| HTTP Metrics | 客户端和服务端指标约定 |
| HTTP Exceptions | 客户端和服务端异常约定 |

### 迁移指南（HTTP）

使用 v1.20.0 或更早版本的仪表化实现应遵循以下迁移路径：

- **避免**在 HTTP 约定达到稳定状态之前更改已发出的约定版本。
- **引入 `OTEL_SEMCONV_STABILITY_OPT_IN`** 环境变量（逗号分隔），支持以下值：
  - `http` — 仅发出新的稳定约定，丢弃旧的实验性约定
  - `http/dup` — 同时发出旧约定和稳定约定（若两者同时设置，此项优先）
  - 默认（未设置值）— 继续发出之前使用的实验性约定
- **在开始双重发出后，至少维护现有主版本 6 个月**（最低进行安全补丁维护）。
- 在下一个主版本中移除该环境变量。

---

## 消息队列语义约定

**状态:** 开发中 (Development)

消息队列语义约定为消息系统的 span、指标和日志定义标准化约定，涵盖通用消息模式和特定技术的消息系统。

### 信号覆盖

| 信号 | 文档 |
|---|---|
| Spans | messaging-spans.md |
| Metrics | messaging-metrics.md |
| Exceptions | messaging-exceptions.md |

### 特定技术约定

针对以下消息系统提供了专用约定：

| 消息系统 | 状态 |
|---|---|
| Apache Kafka | 开发中 |
| RabbitMQ | 开发中 |
| Apache RocketMQ | 开发中 |
| Amazon SNS | 开发中 |
| Amazon SQS | 开发中 |
| Google Cloud Pub/Sub | 开发中 |
| Azure Service Bus | 开发中 |
| Azure Event Hubs | 开发中 |

所有规范目前处于开发中 (Development) 状态，在声明为稳定之前可能会发生变更。

### 迁移指南（消息队列）

使用 v1.24.0 或更早版本的仪表化实现应遵循谨慎的过渡路径：

- 在规范标记为稳定之前，默认继续发出旧约定。
- **引入 `OTEL_SEMCONV_STABILITY_OPT_IN`** 环境变量（逗号分隔），支持以下值：
  - `messaging` — 切换到新的稳定约定，丢弃旧约定
  - `messaging/dup` — 同时发出旧约定和新约定（若两者同时设置，此项优先）
  - 默认行为 — 继续发出之前使用的版本
- **在开始双重发出后，至少维护现有主版本 6 个月**（最低进行安全补丁维护）。
- 在下一个主版本中移除该环境变量。
- 当 `messaging/dup` 激活时，为 span 名称、span 类型和其他单值概念发出新的稳定值。

---

## RPC 语义约定

**状态:** 候选发布 (Release Candidate)

RPC 语义约定覆盖远程过程调用 (RPC) 和远程方法调用 (RMI) 的语义约定。

### 信号覆盖

| 信号 | 文档 |
|---|---|
| Spans | RPC 客户端和服务端 span |
| Metrics | RPC 指标 |
| Exceptions | RPC 客户端和服务端异常 |

### 特定技术约定

针对以下 RPC 框架提供了专用约定：

| 框架 | 说明 |
|---|---|
| Connect RPC | Connect 协议约定 |
| Apache Dubbo | Dubbo 框架约定 |
| gRPC | Google RPC 框架约定 |
| JSON-RPC | JSON-RPC 协议约定 |

### 迁移指南（RPC）

使用 v1.37.0 或更早版本的仪表化实现应遵循以下步骤：

- **避免**在当前主版本内更改已发出的约定版本。
- **引入 `OTEL_SEMCONV_STABILITY_OPT_IN`** 环境变量（逗号分隔），支持以下值：
  - `rpc` — 发出稳定约定，丢弃旧的实验性约定
  - `rpc/dup` — 同时发出两套约定（若两者同时存在，此项优先）
  - 默认（未设置值）— 继续发出之前使用的实验性约定
- **在开始双重发出后，至少维护现有主版本 6 个月**（最低进行安全补丁维护）。
- 可在下一个主版本中移除该环境变量，并仅发出稳定约定。

---

## 资源语义约定

**状态:** 混合 (Mixed)

资源语义约定定义了描述 OpenTelemetry 资源的标准属性。大多数属性源自 OpenCensus 资源标准。属性按概念类型分组，共享通用前缀（例如 `k8s.` 表示 Kubernetes 属性）。

### 特殊处理属性

以下两个属性获得专项处理：

- `service.name` — 可通过专用环境变量配置，且 SDK 必须提供默认值
- `telemetry.sdk` 组 — 同样必须由 SDK 默认提供

### 遥测 SDK 属性 (`telemetry.sdk`) — 稳定 (Stable)

描述用于捕获仪表化数据的 SDK：

| 属性 | 要求级别 | 类型 |
|---|---|---|
| `telemetry.sdk.language` | 必需 (Required) | string |
| `telemetry.sdk.name` | 必需 (Required) | string |
| `telemetry.sdk.version` | 必需 (Required) | string |

SDK 名称 `"opentelemetry"` 为保留名称 — 分支版本或厂商 SDK 必须使用自己的完全限定标识符。标识符"应在不同版本之间保持稳定"。

支持的语言值：`cpp`、`dotnet`、`erlang`、`go`、`java`、`kotlin`、`nodejs`、`php`、`python`、`ruby`、`rust`、`swift`、`webjs`

### 遥测发行版属性 (`telemetry.distro`) — 稳定 (Stable)

涵盖自动仪表化代理或发行版：

| 属性 | 要求级别 | 类型 |
|---|---|---|
| `telemetry.distro.name` | 推荐 (Recommended) | string |
| `telemetry.distro.version` | 推荐 (Recommended) | string |

官方发行版应以 `opentelemetry-` 为名称前缀（例如 `opentelemetry-java-instrumentation`）。

### 版本属性 — 稳定 (Stable)

版本字段（如 `service.version`）为纯字符串，表示确切的制品版本——语义版本（`1.2.3`）、git 哈希（`8ae73a`）或任意字符串均有效。

### 计算单元属性 (Development)

覆盖容器化或无服务器计算的属性：

- **Container（容器）** — 容器相关属性
- **FaaS（函数即服务）** — 无服务器函数属性
- **Process（进程）** — 进程相关属性
- **Web engine（Web 引擎）** — Web 引擎属性

### 计算实例属性 (Development)

- **Host（主机）** — 主机相关属性

### 环境属性 (Development)

- 操作系统 (Operating System)
- 设备 (Device)
- 云平台 (Cloud)
- CI/CD

**部署环境：**
- Kubernetes
- OpenShift
- CloudFoundry
- 浏览器 (Browser)

### 云服务商特定属性 (Development)

云服务商特定属性存放于 `cloud-provider` 目录下，支持的云服务商包括：

| 云服务商 | 属性前缀 |
|---|---|
| 阿里云 (Alibaba Cloud) | `alibaba_cloud` |
| 亚马逊云 (AWS) | `aws` |
| 谷歌云 (GCP) | `gcp` |
| 微软 Azure | `azure` |
| 腾讯云 (Tencent Cloud) | `tencent_cloud` |
| Heroku | Heroku dyno 相关属性 |

### 待解决事项

规范中提到以下尚未解决的问题：

- 添加 AppEngine 计算单元支持
- Web 浏览器属性支持
- 确定字符串的大小写规范化方式
- 定义哪些属性组合是必须一起提供的（例如提供 Kubernetes 资源时）

---

## 异常语义约定

**状态:** 稳定 (Stable)

异常语义约定为两种信号定义了标准：

- **Spans（span 事件）** — 已废弃 (Deprecated)，不推荐使用
- **Logs（日志）** — 当前推荐的方式

### 信号迁移

现有将异常记录为 span 事件的仪表化实现获得了分阶段迁移路径：

**通过 `OTEL_SEMCONV_EXCEPTION_SIGNAL_OPT_IN` 环境变量控制行为：**

| 值 | 行为 |
|---|---|
| `logs` | 仅将异常作为日志发出 |
| `logs/dup` | 同时发出 span 事件和日志（用于逐步推出） |
| 默认（未设置值） | 保持现有 span 事件行为 |

**重要说明：**
- 仪表化实现"应在启用双重发出后，至少维护其现有主版本 6 个月"（最低进行安全补丁维护）。
- 可在下一个主版本中移除该环境变量，完全切换到日志方式。
- 即使仪表化迁移到仅使用日志，OTel SDK 层仍可将基于日志的异常路由回 span 事件——从而在无需更改仪表化的情况下保留下游行为。

### 子规范

- **Exceptions on Spans（span 上的异常）** — 已废弃的约定
- **Exceptions in Logs（日志中的异常）** — 当前推荐的约定

---

## 迁移指南

### 总体原则

OpenTelemetry 语义约定的迁移遵循以下通用原则：

1. **不要静默升级** — 在当前主版本中保持发出已有约定，避免破坏现有用户。

2. **使用环境变量控制迁移** — 引入 `OTEL_SEMCONV_STABILITY_OPT_IN`（或特定信号的变体），以逗号分隔的值控制迁移行为：
   - `<signal>` — 仅发出新的稳定约定
   - `<signal>/dup` — 同时发出旧约定和新约定（用于分阶段推出）
   - 默认值 — 继续使用旧约定

3. **维护现有版本** — 在开始双重发出后，至少维护现有主版本 6 个月（最低进行安全补丁维护）。

4. **完成迁移后清理** — 在下一个主版本中移除环境变量，仅发出稳定约定。

### 各信号迁移环境变量汇总

| 信号领域 | 环境变量 | 可用值 |
|---|---|---|
| 数据库 (Database) | `OTEL_SEMCONV_STABILITY_OPT_IN` | `database`、`database/dup` |
| HTTP | `OTEL_SEMCONV_STABILITY_OPT_IN` | `http`、`http/dup` |
| 消息队列 (Messaging) | `OTEL_SEMCONV_STABILITY_OPT_IN` | `messaging`、`messaging/dup` |
| RPC | `OTEL_SEMCONV_STABILITY_OPT_IN` | `rpc`、`rpc/dup` |
| 异常 (Exceptions) | `OTEL_SEMCONV_EXCEPTION_SIGNAL_OPT_IN` | `logs`、`logs/dup` |

---

## 附加资源

- [如何编写语义约定](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/README.md) — 编写新语义约定的指南
- [非规范性补充信息](https://opentelemetry.io/docs/specs/semconv/) — 补充性非规范信息
- [属性注册表](https://opentelemetry.io/docs/specs/semconv/attributes-registry/) — 完整的属性注册表
- [GitHub 仓库](https://github.com/open-telemetry/semantic-conventions) — 语义约定规范的完整源码

---

## 版本信息

当前稳定版本：**v1.43.0**

语义约定规范持续演进，各部分处于不同的成熟度状态：

| 状态 | 说明 |
|---|---|
| **Stable（稳定）** | 约定已稳定，不会有破坏性变更 |
| **Release Candidate（候选发布）** | 约定接近稳定，可能有少量变更 |
| **Development（开发中）** | 约定仍在积极开发，可能有重大变更 |
| **Deprecated（已废弃）** | 约定已废弃，应迁移到推荐的替代方案 |

---

*本文档为 OpenTelemetry 语义约定规范的中文概览，基于官方规范撰写。如需查阅完整规范，请访问原文链接或相关 GitHub 仓库。*

