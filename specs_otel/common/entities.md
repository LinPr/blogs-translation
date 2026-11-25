# 实体（Entities）规范

> 原文: https://opentelemetry.io/docs/specs/otel/entities/

## 概述

Entity（实体）表示"与产生的遥测数据相关联的关注对象"，涵盖 traces、metrics、logs、profiles 以及类似的信号。

### 两种实例化模型

- **Pull-based（拉取式）**：实体通过检查运行时上下文、系统属性、元数据服务以及其他可用来源，从环境中自我发现。
- **Push-based（推送式）**：实体由外部来源显式提供，通常通过环境变量或配置，使得跨进程边界传播成为可能。

### 子规范

本规范包含以下子规范：

- **Data Model（数据模型）** - 实体的核心数据结构
- **Entity Events（实体事件）** - 如何将实体信息作为结构化日志事件进行通信
- **Entity Propagation（实体传播）** - 推送式实例化模型的详细说明

---

## 数据模型（Data Model）

**状态：** Development

### 核心概念

实体表示与产生的遥测数据相关联的关注对象 - traces、metrics、profiles 或 logs。例如，使用 OTel SDK 插桩的应用程序与 `service` 实体相关联，而系统指标映射到 `host` 实体。实体也可以间接关联：一个 service 运行在一个 process 中，该 process 运行在一个 host 上，形成实体关系链。

### 数据模型字段

每个实体具有三个逻辑字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| **Type** | string | 必需，非空。在实体的生命周期内 MUST NOT 改变。例如 `"service"` 或 `"host"` |
| **ID** | map<string, attribute value> | 标识属性。至少需要一个。在生命周期内 MUST NOT 改变。SHOULD 遵循 OTel 语义约定。 |
| **Description** | map<string, attribute value> | 非标识性的描述性属性。可能随时间改变。可以为空。 |

### 身份规则

#### 最小充分身份（Minimally Sufficient Identity）

实体 ID SHOULD 仅包含唯一标识实体所需的最小属性集。添加冗余属性（例如，当 `process.pid` + `process.start_time` 已经足够时添加 `process.executable.name`）违反此规则。

#### 可重复身份（Repeatable Identity）

标识属性"SHOULD 是观察者可以重复获得的值"。无论是由 SDK、Collector 还是其他系统报告，相同的进程都应能被一致地标识。

### 标识属性（语义约定要求）

- 语义约定 **MUST** 为每个实体类型定义标识属性键。
- 属性名称 **SHOULD** 使用实体类型作为前缀（例如，`k8s.node.uid` 用于 `k8s.node` 实体）。

当多个观察者可以发出相同实体时：
- 报告相同实体的所有观察者"MUST 能够为所有标识属性提供相同的值"。
- 如果观察者无法可靠地获得一个或多个标识属性，则它 **MUST NOT** 发出该实体类型的遥测数据。它应该委托给能够完成的观察者，或使用它可以完全填充的不同实体类型。

### Resource 和 Entities

以前，信号在每个信号上使用扁平化的 Resource 属性。使用实体后，单个信号可以表示多个不同但相关的基础设施组件（例如 `k8s.cluster`、`k8s.node`、`host`、`container`），每个都有自己的身份和元数据。

#### 属性引用模型

在 OTLP 中，实体不直接携带自己的键值对 - 它们引用 `resource.attributes` 中的键以保持与 OTLP 1.x 的向后兼容性。这避免了重复和不一致。

#### 共享描述性属性的放置规则

当多个实体可以引用具有冲突值的相同描述性属性键时，它"MUST 逻辑上仅属于其中**一个**" - 具体来说是拓扑上最具体的实体（最接近信号关联实体）。例如，如果 `k8s.cluster` 和 `k8s.node` 都可以声明 `cloud.availability_zone`，则只有 `k8s.node` 应该引用它。

### 合并实体

实体仅在满足以下**所有三个**条件时才可以合并：
1. 相同的 `type`
2. 相同的标识属性键和值
3. 相同的 `schema_url`

兼容性检查伪代码：
```
can_merge(current_entity, new_entity) {
  current_entity.type == new_entity.type &&
  current_entity.schema_url == new_entity.schema_url &&
  has_same_attributes(current_entity.identity, new_entity.identity)
}
```

合并时，描述属性被组合，新实体的值优先于冲突的值：
```
merge(current_entity, new_entity) {
  if can_merge(current_entity, new_entity) {
    for attribute in new_entity.description {
      // 新实体的描述优先
      current_entity.description.insert(attribute)
    }
  }
}
```

如果 `schema_url` 不同，应在合并前将实体转换为通用 schema 版本。

### 实体示例（非规范性）

| 实体 | Type | 标识属性 | 示例描述性属性 |
|------|------|----------|----------------|
| Container | `container` | `container.id` | `container.image.id`, `container.name`, `container.runtime`, `oci.manifest.digest` 等 |
| Host | `host` | `host.id` | `host.arch`, `host.name`, `host.type`, `host.image.id/name/version` |
| Kubernetes Node | `k8s.node` | `k8s.node.uid` | `k8s.node.name` |
| Kubernetes Pod | `k8s.pod` | `k8s.pod.uid` | `k8s.pod.name`, `k8s.pod.label.{key}`, `k8s.pod.annotation.{key}` |
| Service Instance | `service.instance` | `service.instance.id`, `service.name`, `service.namespace` | `service.version` |

关键设计目标：与现有 Resource 属性的向后兼容性，通过属性引用避免数据重复，独立观察者之间的一致身份，以及共享属性的明确所有权规则。

---

## 实体事件（Entity Events）

**状态：** Development

### 概述

实体事件将实体信息作为结构化日志事件进行通信，使用 OTel Logs Data Model - 具体来说是具有定义的 `EventName` 和属性结构的 Events。这是通过 Resource 数据定义实体的补充。

### 何时使用实体事件

四个主要用例：

1. **无关联遥测** - 实体没有信号，或实体数据比遥测更重要
2. **复杂的描述性信息** - Resource 属性是简单字符串，但实体描述支持 maps、arrays、嵌套结构（例如 Kubernetes ConfigMap 内容）
3. **实体关系** - Resource 数据无法编码关系；实体事件可以
4. **生命周期跟踪** - 独立于遥测的创建、状态变化、删除的显式跟踪

实体事件可以与遥测信号共存以提供补充上下文。

### 事件类型

#### 1. Entity State Event (`entity.state`)

在创建、属性更改时发出，或定期发出以确认存在。

**必需属性：**

| 属性 | 类型 | 描述 |
|------|------|------|
| `entity.type` | string | 实体类型（例如 "service"、"host"、"k8s.pod"）。在实体生命周期内 MUST NOT 改变。 |
| `entity.id` | map<string, string> | 标识属性。MUST NOT 改变。MUST 包含至少一个条目。键和值 MUST 是字符串。SHOULD 遵循 OTel 语义约定。 |

**可选属性：**

| 属性 | 类型 | 描述 |
|------|------|------|
| `entity.description` | map<string, AnyValue> | 非标识性描述性属性。每个事件携带**完整的当前状态**。缺失 = 空 map。值遵循 AnyValue：标量、数组、嵌套 maps。 |
| `entity.relationships` | array of maps | 与其他实体的关系。缺失 = 空数组。 |
| `entity.report.interval` | int64（秒） | 报告周期。存在时 MUST 为非负数。`0` = 无定期事件。正数 = 定期事件之间的间隔。缺失 = 未知间隔。 |

**时间戳：** `LogRecord.Timestamp` = 事件生成/发送的时间。

**发出规则：**
- SHOULD 在描述性属性更改时发出
- SHOULD 按 `entity.report.interval` 定期发出
- SHOULD 在实体被删除时发出删除事件

**未来：** 如果可扩展性成为问题，完整状态事件可能会由"补丁"机制补充。

#### 2. Entity Delete Event (`entity.delete`)

表示特定实体已消失。

**必需属性：**

| 属性 | 类型 | 描述 |
|------|------|------|
| `entity.type` | string | 已删除实体的类型 |
| `entity.id` | map<string, string> | 已删除实体的标识属性 |

**可选属性：**

| 属性 | 类型 | 描述 |
|------|------|------|
| `entity.delete.reason` | string | 删除原因。示例："terminated"、"expired"、"evicted"、"user_requested"、"scaled_down" |

**时间戳：** `LogRecord.Timestamp` = 实体被删除的时间。

**传递保证：**
- **不**保证传递
- 接收者 MUST 通过使实体过期来处理删除事件的缺失（使用 `entity.report.interval` 计算过期时间）
- 接收者 MUST 处理乱序的删除事件（例如，删除在最终状态之前到达）
- 当删除在状态事件之前到达时，SHOULD 仍然应用状态更新 - "每个 Entity State 事件表示完整的当前状态"

### 实体关系

关系描述实体之间的连接，嵌入在 Entity State 事件中。

#### 关系结构

`entity.relationships` 中的每个条目都是一个 map，包含：

| 字段 | 类型 | 必需 | 描述 |
|------|------|------|------|
| `relationship.type` | string | 是 | 语义含义（例如 "scheduled_on"、"contains"、"depends_on"） |
| `entity.type` | string | 是 | 目标实体类型 |
| `entity.id` | map<string, string> | 是 | 目标实体标识属性 |

**方向：** `source --[type]--> target`，其中 source = 发出状态事件的实体，target = 引用的实体。

#### 标准关系类型

开放枚举。标准类型 SHOULD 在 OTel 语义约定中定义。MAY 为特定领域的用途定义自定义类型。

#### 关系放置

优先将关系放置在**生命周期较短**或**变化率较高**的实体上。

理由：每次关系更改都需要一个新的状态事件，因此将关系附加到稳定/长寿命的实体会在短寿命实体来去时导致过多的事件量。

| 优先 | 避免 | 原因 |
|------|------|------|
| `k8s.pod -> part_of -> k8s.replicaset` | `k8s.replicaset -> contains -> k8s.pod` | Pods 变化频繁；replicaset 需要在每次 pod 更改时更新 |
| `container -> part_of -> k8s.pod` | `k8s.pod -> contains -> container` | 容器可能独立重启 |
| `process -> runs_on -> host` | `host -> hosts -> process` | 进程频繁启动/停止；主机是长寿命的 |

当生命周期相似时，任一方向都可接受。语义约定 SHOULD 为常见实体类型指导放置。

#### 关系生命周期

- **创建：** 在下一个 Entity State 事件中包含在 `entity.relationships` 中
- **更新：** 使用更新的数组发出新的状态事件
- **删除：** 发出从数组中删除关系的新状态事件
- **隐式删除：** 当实体被删除时，其所有关系都会被隐式删除。后端 SHOULD 相应处理。

### 示例（逻辑/语义结构 - 非 OTLP 线格式）

#### Kubernetes Pod State

```
LogRecord:
  Timestamp: 2026-01-12T10:30:00.000000000Z
  EventName: entity.state
  Resource:
    k8s.cluster.name: prod-cluster
  Attributes:
    entity.type: k8s.pod
    entity.id:
      k8s.pod.uid: abc-123-def-456
    entity.description:
      k8s.pod.name: nginx-deployment-66b6c
      k8s.pod.labels:
        app: nginx
        version: "1.21"
        tier: frontend
      k8s.pod.phase: Running
    entity.report.interval: 60
    entity.relationships:
      - relationship.type: scheduled_on
        entity.type: k8s.node
        entity.id:
          k8s.node.uid: node-001
      - relationship.type: part_of
        entity.type: k8s.replicaset
        entity.id:
          k8s.replicaset.uid: rs-456
```

#### Service / Process 关系（三实体模式）

主机级 collector 通过读取 OS 元数据（例如 Linux 上的 `/proc`）发出 `process` 实体：

```
  entity.type: process
  entity.id:
    process.pid: 4821
    process.start_time: 1736928900
  entity.description:
    process.executable.name: payment-service
    process.command_line: /usr/bin/payment-service --port 8080
  entity.report.interval: 300
```

OTel SDK 是 `service.instance` 的权威来源 - 它知道自己的身份以及它运行在哪个进程中。它拥有 `runs_on`（到 process）和 `part_of`（到逻辑 service）：

```
  entity.type: service.instance
  entity.id:
    service.name: payment-service
    service.namespace: prod
    service.instance.id: payment-service-prod-abc123
  entity.relationships:
    - relationship.type: runs_on
      entity.type: process
      entity.id: { process.pid: 4821, process.start_time: 1736928900 }
    - relationship.type: part_of
      entity.type: service
      entity.id: { service.name: payment-service, service.namespace: prod }
```

逻辑 `service` 实体（无关系，稳定）：

```
  entity.type: service
  entity.id:
    service.name: payment-service
    service.namespace: prod
  entity.report.interval: 300
```

#### Entity Delete

```
LogRecord:
  EventName: entity.delete
  Attributes:
    entity.type: k8s.pod
    entity.id:
      k8s.pod.uid: abc-123-def-456
    entity.delete.reason: terminated
```

---

## 实体传播（Entity Propagation）

**状态：** Development

### 核心目的

实体传播通过环境变量实现跨进程边界传递实体信息，允许父进程与子进程共享实体上下文。

### 用例

规范确定了这些场景：
- 容器编排（编排器知道容器元数据）
- CI/CD 管道（构建工具知道作业/环境详细信息）
- 批处理（调度器知道任务上下文）
- 使用实体上下文生成的命令行工具

选择环境变量是因为它们"自动由子进程继承并在进程初始化期间可用"。

### OTEL_ENTITIES 环境变量

#### 必需的 SDK 组件

具有环境变量访问权限的 SDK **MUST** 提供一个 `EnvEntityDetector`，它使用 `OTEL_ENTITIES` 来发现实体并将其与资源关联。

#### 格式结构

每个实体遵循此模式：
```
type{id_key1=id_value1,id_key2=id_value2}[desc_key1=desc_value1,desc_key2=desc_value2]@schema_url
```

**组件：**
- `type`：实体类型（必需）- 示例："service"、"host"、"container"
- `{...}`：标识属性作为逗号分隔的 key=value 对（必需，至少一对）
- `[...]`：描述性属性作为逗号分隔的 key=value 对（可选）
- `@schema_url`：实体的 Schema URL（可选）

多个实体由分号（`;`）分隔

#### 语法定义

```
entities      := entity (";" entity)*
entity        := type id_attrs desc_attrs? schema_url? | ""
type          := [a-zA-Z][a-zA-Z0-9._-]*
id_attrs      := "{" key_value_list "}"
desc_attrs    := "[" key_value_list "]"
schema_url    := "@" url_string
key_value_list := key_value ("," key_value)*
key_value     := key "=" value
key           := [a-zA-Z][a-zA-Z0-9._-]*
value         := [^{}[\]@;,=]*
url_string    := [^;]*
```

#### 格式示例

**单个 service 实体：**
```bash
OTEL_ENTITIES="service{service.name=my-app,service.instance.id=instance-1}[service.version=1.0.0]"
```

**具有 schema URL 的多个实体：**
```bash
OTEL_ENTITIES="service{service.name=my-app,service.instance.id=instance-1}[service.version=1.0.0]@/schemas/1.21.0;host{host.id=host-123}[host.name=web-server-01]"
```

**Kubernetes pod 实体：**
```bash
OTEL_ENTITIES="k8s.pod{k8s.pod.uid=pod-abc123}[k8s.pod.name=my-pod,k8s.pod.label.app=my-app]"
```

**容器与主机：**
```bash
OTEL_ENTITIES="container{container.id=cont-456};host{host.id=host-789}[host.name=docker-host]"
```

**最小实体：**
```bash
OTEL_ENTITIES="service{service.name=minimal-app}"
```

**允许空字符串：**
```bash
OTEL_ENTITIES=";service{service.name=app1};;host{host.id=host-123};"
```

#### 解析算法

规范定义了一个 5 步解析过程：

1. 按分号（`;`）分割输入以获取单个实体定义
2. 对于每个实体定义：
   - a. 如果为空则跳过（允许连续分号、前导/尾随分号）
   - b. 提取实体类型（第一个 `{` 之前的所有内容）
   - c. 从 `{...}` 块提取标识属性
   - d. 从 `[...]` 块提取描述性属性（如果存在）
   - e. 从 `@...` 部分提取 schema URL（如果存在）
3. 使用逗号（`,`）分隔符和等号（`=`）进行赋值来解析键值列表
4. 验证每个实体具有非空类型和至少一个标识属性
5. 创建实体对象并与资源关联

#### 字符编码规则

**核心要求：** 所有属性值 **MUST** 被视为字符串。`baggage-octet` 范围之外的字符 **MUST** 按照 W3C Baggage 规范进行百分比编码。

**保留字符编码** - 这些在属性值中 **MUST** 进行百分比编码：
- `{` → `%7B`
- `}` → `%7D`
- `[` → `%5B`
- `]` → `%5D`
- `@` → `%40`
- `;` → `%3B`
- `,` → `%2C`
- `=` → `%3D`

**带有保留字符的示例：**
```bash
OTEL_ENTITIES="service{service.name=my%2Capp,service.instance.id=inst-1}[config=key%3Dvalue%5Bprod%5D]"
# 解析为：service.name="my,app", config="key=value[prod]"
```

#### 验证要求

- 实体类型 **MUST NOT** 为空且 **MUST** 匹配模式 `[a-zA-Z][a-zA-Z0-9._-]*`
- `{...}` 块中 **MUST** 存在至少一个标识属性
- 属性键 **MUST NOT** 为空且 **SHOULD** 遵循 OpenTelemetry 语义约定
- Schema URL（如果存在）**MUST** 是有效的 URI
- 实体类型 **SHOULD** 遵循现有的 OpenTelemetry 实体命名约定（例如 "service"、"host"、"container"、"k8s.pod"）

#### 错误处理规范

SDK **SHOULD** 对格式错误的输入具有弹性，遵循以下规则：

**1. 无效语法：** SDK **SHOULD** 记录警告并忽略格式错误的部分，同时处理有效部分
- 示例：`"service{service.name=app1};invalid{syntax;service{service.name=app2}"` 处理第一个有效实体，跳过格式错误的部分

**2. 缺少必需字段：** SDK **SHOULD** 记录警告并跳过缺少类型或标识属性的实体
- 示例：`"service{};host{host.id=123}"` 跳过 service 实体（无标识属性），处理 host 实体

**3. 重复实体：** 对于具有相同标识属性的相同类型，SDK **SHOULD** 使用最后一次出现并 **SHOULD** 记录警告
- 示例：`"service{service.name=app1}[version=1.0];service{service.name=app1}[version=2.0]"` 使用 `version=2.0`

**4. Schema URL 验证：** 如果存在 schema URL 但无效，SDK **SHOULD** 记录警告并忽略 URL，同时处理实体
- 示例：`"service{service.name=app1}@invalid-url"` 处理实体但忽略无效 URL

**5. 冲突的标识属性：** 对于相同类型，相同标识属性键具有不同值时，SDK **SHOULD** 记录警告并仅保留最后一个实体
- 示例：`"service{service.name=app1};service{service.name=app2}"` 仅创建 service.name=app2 实体

**6. 冲突的描述性属性：** 对于相同描述性属性键具有不同值时，SDK **SHOULD** 使用最后一个实体定义的值并 **SHOULD** 记录警告。冲突属性 **SHOULD NOT** 记录到除最后一个实体之外的其他实体
- 示例：`"service{service.name=app1}[version=1.0];service{service.name=app2}[version=2.0]"` 结果为 app1 service 没有 version 属性，app2 service 具有 `version=2.0`

### EnvEntityDetector

规范说明此部分为"TODO: fill out" - 尚未提供实现细节。

---

**文档状态：** Development