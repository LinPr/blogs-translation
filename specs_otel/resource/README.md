# Resource 规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/resource/

## 目录

1. [核心定义](#核心定义)
2. [Resource 数据模型](#resource-数据模型)
3. [Resource SDK 规范](#resource-sdk-规范)
4. [Resource 语义约定](#resource-语义约定)
5. [环境变量配置](#环境变量配置)
6. [Resource 探测器](#resource-探测器)

---

## 核心定义

Resource（资源）代表**被观测的实体**（observed entity），即遥测数据所描述的来源实体——而非产生遥测数据的代理程序本身。

**关键区分**：遥测数据的发射方（emitter）与 Resource 所描述的实体可以不同。例如，在 eBPF 自动插桩场景中，插桩代理代表被观测的工作负载产生遥测数据，此时 Resource 描述的是被观测的进程，而非 eBPF 代理本身。

### 两大核心要求

**1. 身份标识（Identity）**

Resource **MUST** 标识正在产生遥测数据的被观测实体。SDK 通过将相同的标识属性附加到所有遥测数据上，使 Resource 成为跨信号（traces、metrics、logs）的主要关联轴。

**2. 导航能力（Navigation）**

Resource **SHOULD** 允许用户确定该实体在基础设施中的位置，帮助用户在工具和 UI 中定位实际实体。

### 导航示例

一个 Resource 可以同时包含多个基础设施层级：

- 进程（Process）
- 容器（Container）
- Kubernetes Pod 名称
- 命名空间（Namespace）
- 部署（Deployment）

这种分层描述帮助用户通过 `kubectl` 或 Kubernetes UI 找到产生遥测数据的具体进程。

> **设计原则**：可观测性信号 **SHOULD** 是可操作的（actionable）。仅知道某个进程存在问题，不如同时知道如何扩容对应的 Deployment 更有实际价值。

### 伸缩式身份标识（Telescoping Identity）

OpenTelemetry 提供灵活性，允许用户决定哪些信息随信号传输，哪些信息在后端进行关联（join）。用户可以通过 SDK 和 Collector 中的 Resource Detection 配置来控制 Resource 的粒度：

- **最小化**：仅包含 `service.instance.id`
- **最大化**：包含每个基础设施层级的完整属性集

极端情况：为每个系统生成 UUID，通过侧信道传输标识属性。这种方式优化了运行时性能，但要求下游系统进行关联查询，对于告警等高性能场景代价较高。

---

## Resource 数据模型

> **状态**: Development（开发中）

### 概念

Resource 由以下部分组成：

- 0 个或多个 **Entity（实体）**
- 0 个或多个不关联任何 Entity 的**原始属性（raw Attributes）**

### 数据模型字段

| 字段 | 类型 | 描述 |
|------|------|------|
| `Entities` | `set<Entity>` | 与该 Resource 关联的 Entity 集合 |
| `Attributes` | `map<string, attribute value>` | 额外的标识属性；**MUST NOT** 在 Resource 生命周期内发生变化 |

### 身份标识规则

Resource 的身份由其包含的 Entity 集合决定：

- 若两个 Resource 中，一个包含另一个不具备的 Entity，则二者为不同 Resource
- 原始属性（raw Attributes）也具有身份标识作用——不同的键值对意味着不同的 Resource

### Resource 合并算法

合并算法的设计目标是在扩展上下文（telescoping）的同时保留已有身份标识。

> SDK **SHOULD NOT** 在提供完整 Entity SDK 支持之前更新其合并算法。

**合并 Entity 到 Resource 的算法步骤：**

1. 构建现有 Entity 集合 `E`
2. 按优先级顺序对每个 `new_entity` 执行：
   - 若 `E` 中已存在相同类型的 Entity → 尝试执行 Entity DataModel Merge；若不兼容则跳过
   - 否则 → 将 `new_entity` 添加到 `E`
3. 更新 Resource：
   - 若所有 Entity 共享相同的 `schema_url`，则使用该 URL；否则置空
   - 从 `Attributes` 中移除所有出现在某个 Entity 的 identity 或 description 中的属性
4. 解决属性键冲突：若两个 Entity 共享同一属性键，则丢弃优先级较低的 Entity

**优先级**通常由已配置的 Resource Detector 顺序隐式决定。

### 冲突解决示例

**示例 1 — Entity 替换原始属性**

场景：资源中有一个原始属性 `host.name`，合并时引入了一个包含 `host.name` 的 `host` Entity。

结果：原始属性 `host.name` 被替换为 `host` Entity 的描述。不重叠的原始属性（如 `env`）得以保留。

**示例 2 — 原始属性替换 Entity**

场景：将一个原始属性 `host.id` 合并到已包含 `host` Entity（该 Entity 拥有 `host.id`）的 Resource 中。

结果：由于属性键冲突，整个 `host` Entity 被移除；无冲突的 `process` Entity 保留。

**示例 3 — 身份冲突与属性键冲突**

场景：
- `host` Entity（`host.id: "H2"`）尝试合并到已有 `host` Entity（`host.id: "H1"`）的 Resource 中 → 身份不匹配，合并失败，无变化
- `service` Entity 的 `env` description key 与现有 `host` Entity 的 `env` key 冲突 → 优先级较低的 `service` Entity 被完全丢弃

---

## Resource SDK 规范

### 核心概念

Resource 是一个**不可变的（immutable）**属性集合，描述产生遥测数据的实体。Resource 在创建 `TracerProvider`、`MeterProvider` 或 `LoggerProvider` 时关联，之后**不可更改**。

### 创建（Create）

```
Resource Create(attributes, schema_url)
```

**参数：**
- `attributes`：`Attributes` 类型，描述资源的键值对集合
- `schema_url`（可选）：Schema URL，默认为空字符串

**规范要求：**
- 推荐使用工厂方法（factory method）而非构造函数，以支持对象缓存（object caching）
- 推荐（但不强制）提供空 Resource 的便捷创建方法

### 合并（Merge）

```
Resource Merge(old_resource, updating_resource)
```

**合并规则：**
- 当两个 Resource 存在相同属性键时，`updating_resource` 的值优先
- Schema URL 解析规则：

| old schema_url | updating schema_url | 结果 |
|----------------|---------------------|------|
| 空 | 非空 | 使用 updating 的 URL |
| 非空 | 空 | 使用 old 的 URL |
| 相同（均非空）| 相同（均非空）| 使用该 URL |
| 不同（均非空）| 不同（均非空）| 合并错误，结果未定义 |

### 操作

Resource 不可变，创建后唯一支持的操作是获取**只读的属性集合**。

> 由于枚举（enumeration）是主要使用场景，属性集合的实现 **SHOULD** 针对**迭代（iteration）**而非键查找（key lookup）进行优化。

---

## Resource 探测器（Resource Detectors）

### 规范要求

- 平台/供应商探测器（如 Kubernetes、EKS、GKE 等）**MUST** 与 SDK 位于**独立的包（separate packages）**中
- 探测必须快速完成；未发现任何信息不视为错误，但探测过程中发生的错误 **SHOULD** 被视为错误处理
- 填充语义约定属性的探测器 **MUST** 设置匹配的 `schema_url`；合并时若两个探测器的非空 `schema_url` 冲突，则视为错误
- 探测器 **SHOULD** 具有唯一的 `snake_case` 名称

**保留的内置探测器名称（不可用于自定义）：**

- `container`
- `host`
- `process`
- `service`

---

## 环境变量配置

### `OTEL_RESOURCE_ATTRIBUTES`

**格式：**

```
key1=value1,key2=value2,...
```

**规范要求：**

- 所有值均为字符串类型
- `,` 和 `=` 字符在值中 **MUST** 进行百分比编码（percent-encoded）
- 用户通过代码提供的 Resource 信息优先级**高于**环境变量值
- 若解析失败，**SHOULD** 丢弃整个变量值

**示例：**

```bash
OTEL_RESOURCE_ATTRIBUTES="service.name=my-service,service.version=1.0.0,k8s.namespace.name=production"
```

---

## Resource 语义约定

### 特殊属性

- `service.name`：可通过环境变量配置，SDK **MUST** 提供默认值
- `telemetry.sdk` 属性组：SDK **MUST** 提供

### Telemetry SDK 属性（稳定版 Stable）

**类型前缀：** `telemetry.sdk`

| 属性 | 类型 | 要求级别 | 描述 |
|------|------|----------|------|
| `telemetry.sdk.language` | `string` | Required | SDK 语言；若存在已知值则 **MUST** 使用已知值 |
| `telemetry.sdk.name` | `string` | Required | SDK 名称；官方 SDK **MUST** 使用 `"opentelemetry"` |
| `telemetry.sdk.version` | `string` | Required | SDK 版本，如 `1.2.3` |

**`telemetry.sdk.language` 已知值：**

| 值 | 说明 |
|----|------|
| `cpp` | C++ |
| `dotnet` | .NET |
| `erlang` | Erlang |
| `go` | Go |
| `java` | Java |
| `kotlin` | Kotlin |
| `nodejs` | Node.js |
| `php` | PHP |
| `python` | Python |
| `ruby` | Ruby |
| `rust` | Rust |
| `swift` | Swift |
| `webjs` | Web JavaScript |

> 自定义 SDK fork **MUST NOT** 将 `telemetry.sdk.name` 重用为 `"opentelemetry"` 标识符。

### Telemetry Distro 属性（稳定版 Stable）

| 属性 | 类型 | 要求级别 | 描述 |
|------|------|----------|------|
| `telemetry.distro.name` | `string` | Recommended | 发行版名称；官方发行版 **SHOULD** 以 `opentelemetry-` 为前缀 |
| `telemetry.distro.version` | `string` | Recommended | agent/发行版的版本字符串 |

### 版本属性（稳定版 Stable）

版本属性为普通字符串类型，支持任意格式：

- 语义化版本（semver），如 `1.2.3`
- Git commit hash
- 任意构建字符串

### 概念分组（Concept Groups）

#### 计算单元（Compute Unit）— Development 状态

| 分组 | 说明 |
|------|------|
| `container` | 容器 |
| `faas` | 函数即服务（Function as a Service） |
| `process` | 进程 |
| `webengine` | Web 引擎 |

#### 计算实例（Compute Instance）— Development 状态

| 分组 | 说明 |
|------|------|
| `host` | 主机 |

#### 环境（Environment）— Development 状态

| 分组 | 说明 |
|------|------|
| `os` | 操作系统 |
| `device` | 设备 |
| `cloud` | 云平台 |
| `cicd` | CI/CD 系统 |
| `k8s` | Kubernetes |
| `openshift` | OpenShift |
| `cloudfoundry` | CloudFoundry |
| `browser` | 浏览器 |
| `deployment` | 部署环境 |

#### 云服务商（Cloud Providers）— Development 状态

| 支持的云服务商 |
|----------------|
| Alibaba Cloud（阿里云） |
| AWS |
| GCP |
| Azure |
| Tencent Cloud（腾讯云） |
| Heroku |

---

## 规范合规级别说明

本文档中使用的规范语言遵循 RFC 2119 定义：

| 关键词 | 含义 |
|--------|------|
| **MUST** | 绝对要求，实现必须遵守 |
| **MUST NOT** | 绝对禁止，实现不得执行 |
| **SHOULD** | 强烈推荐，特殊情况下可忽略但须权衡 |
| **SHOULD NOT** | 强烈不推荐，特殊情况下可执行但须权衡 |
| **MAY** | 可选，实现可自由选择是否支持 |

---

## 参考链接

- [Resource 数据模型规范](https://opentelemetry.io/docs/specs/otel/resource/data-model/)
- [Resource SDK 规范](https://opentelemetry.io/docs/specs/otel/resource/sdk/)
- [Resource 语义约定](https://opentelemetry.io/docs/specs/otel/resource/semantic_conventions/)
