# Resource SDK 规范

> 原文: https://opentelemetry.io/docs/specs/otel/resource/sdk/

## 概述

[Resource](../overview.md#resources) 是对产生遥测数据的被观测实体的不可变表示，以 [Attributes](../common/README.md#attribute)（属性）的形式表达。例如，运行在 Kubernetes 容器中的进程拥有 Pod 名称、所属命名空间，以及可能所属的 Deployment 名称。所有这三个属性都可以包含在 `Resource` 中。请注意，某些[属性](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/resource/README.md)具有预定义的含义。

将 Resource 作为 SDK 中的一等概念，其主要目的是将资源信息的发现与 Exporter 解耦。这允许独立开发，并使需要集成闭源环境的用户能够轻松定制。SDK MUST 支持创建 `Resource` 并将其与遥测数据关联。

**与分布式追踪的关联**：Resource 可以在创建 [TracerProvider](../trace/api.md#tracerprovider) 时与其关联。该关联一旦建立就不能更改。当与 `TracerProvider` 关联后，由该 Provider 的任何 `Tracer` 产生的所有 `Span` MUST 与此 `Resource` 关联。

**与指标的关联**：类似于分布式追踪，Resource 可以与 `MeterProvider` 关联。当与 [`MeterProvider`](../metrics/api.md#meterprovider) 关联后，由该 Provider 的任何 `Meter` 产生的所有指标都将与此 `Resource` 关联。

**与日志的关联**：类似地，Resource 可以与 `LoggerProvider` 关联。当与 [`LoggerProvider`](../logs/api.md#loggerprovider) 关联后，由该 Provider 的任何 `Logger` 产生的所有日志记录都将与此 `Resource` 关联。

---

## SDK 提供的 Resource 属性

SDK MUST 提供访问一个 Resource 的能力，该 Resource 至少包含[具有 SDK 提供的默认值的语义属性](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/resource/README.md#semantic-attributes-with-sdk-provided-default-value)中列出的属性。如果用户未显式指定其他 Resource，此 Resource MUST 与 `TracerProvider`、`MeterProvider` 或 `LoggerProvider` 关联。

> **注意**：这意味着可以创建并关联一个不包含所有或任何 SDK 提供属性的 Resource。但这在默认情况下不会发生。如果用户希望将自定义属性与默认 Resource 合并，可以使用 [`Merge`](#merge) 与其自定义 Resource 合并，或通过实现[自定义 Resource Detector](#从环境中检测-resource-信息) 来指定其属性，而不是显式关联一个 Resource。

---

## Resource 创建

SDK MUST 支持两种实例化新 Resource 的方式：

### Create

接口 MUST 提供创建新 Resource 的方式。示例包括 Resource 对象的工厂方法或构造函数。推荐使用工厂方法以支持对象缓存。

**参数：**

| 参数 | 状态 | 说明 |
|------|------|------|
| `Attributes` | Stable | 属性集合，参见 [Attributes](../common/README.md#attribute) |
| `schema_url` | Stable（自 1.4.0 起）| 可选。指定应记录在所发出 Resource 中的 Schema URL。若未指定 `schema_url` 参数，则创建的 Resource 的 Schema URL 为空。 |
| `Entities` | **Development**（自 1.60.0 起）| 可选。指定应记录在所发出 Resource 中的 [entities](data-model.md)。若未指定 `entities` 参数，则创建的 Resource 不包含任何 entities。 |

**`Entities` 与 `Attributes` 同时提供时的行为：**

当在 `create` 方法中同时提供 `Entities` 和 `Attributes` 时，系统 MUST 的行为如同：先仅用 `Attributes` 创建一个 Resource，再与仅用 `Entities` 创建的另一个 Resource 进行合并。

---

### Merge

接口 MUST 提供将旧 Resource 与更新 Resource 合并为新 Resource 的方式。

> **注意**：此操作旨在用于合并属性来自不同来源的 Resource，例如环境变量，或从主机或容器中提取的元数据。

**必填参数：**

- **旧 Resource（old resource）**：被合并的基础 Resource
- **更新 Resource（updating resource）**：其属性具有优先权的 Resource

**分支逻辑：**

- 若任一 Resource 包含 `Entities`，则 MUST 使用[包含 Entities 的合并行为](#包含-entities-的合并行为)
- 否则 MUST 使用[不包含 Entities 的合并行为](#不包含-entities-的合并行为)

#### 不包含 Entities 的合并行为

结果 Resource MUST 包含两个输入 Resource 上的所有属性。若某个 key 同时存在于旧 Resource 和更新 Resource 中，则 MUST 选取更新 Resource 的值（即便更新后的值为空）。

结果 Resource 的 Schema URL 按以下规则计算：

1. 若旧 Resource 的 Schema URL 为空，则结果 Resource 的 Schema URL 设置为更新 Resource 的 Schema URL；
2. 否则，若更新 Resource 的 Schema URL 为空，则结果 Resource 的 Schema URL 设置为旧 Resource 的 Schema URL；
3. 否则，若旧 Resource 和更新 Resource 的 Schema URL 相同，则该值作为结果 Resource 的 Schema URL；
4. 否则，这是一个**合并错误**（即旧 Resource 和更新 Resource 的 Schema URL 均非空且不同的情况）。结果 Resource 是未定义的，其内容由具体实现决定。

#### 包含 Entities 的合并行为

**状态**：[Development](../document-status.md)

当任一 Resource 包含 entities 时，合并操作 MUST 遵循 [Resource 数据模型的合并算法](./data-model.md#merging-resources)。

结果的 `SchemaURL` MUST 与合并算法中定义的行为一致。

> **注意**：Resource 上的 `SchemaURL` 作为向后兼容性措施而保留。在 entity 感知系统中不使用该字段，因为多个 `SchemaURL` 会应用于 `Resource`。

---

### Empty Resource（空 Resource）

推荐但不要求提供快速创建空 Resource 的方式。

---

## 从环境中检测 Resource 信息

与通用平台（如 Docker、Kubernetes）或特定厂商环境（如 EKS、AKS、GKE）相关的自定义 Resource Detector MUST 作为独立于 SDK 的包来实现。

**Resource Detector 包的要求：**

- MUST 提供一个返回 Resource 的方法，该方法可随后与上述 `TracerProvider`、`MeterProvider` 或 `LoggerProvider` 实例关联。
- MAY 从多个可能的来源检测资源信息，并使用上述 `Merge` 操作合并结果。

**性能与错误处理：**

Resource 检测逻辑预期可以快速完成，因为该代码将在应用程序初始化期间运行。错误应按照[错误处理原则](../error-handling.md#basic-error-handling-principles)进行处理：
- 未能检测到任何资源信息 MUST NOT 被视为错误；
- 尝试检测资源信息期间发生的错误 SHOULD 被视为错误。

**Schema URL 要求：**

根据 OpenTelemetry 语义约定填充资源属性的 Resource Detector MUST 确保 Resource 的 Schema URL 设置为与语义约定匹配的值。若满足以下任一条件，SHOULD 使用空 Schema URL：
- Detector 未使用任何已知的具有语义约定的属性填充 Resource；
- Detector 不知道将填充哪些属性（例如，从环境变量读取属性的 Detector 不知道应使用什么 Schema URL）。

若多个 Detector 被组合且使用不同的非空 Schema URL，则 MUST 报错，因为无法合并此类 Resource。结果 Resource 是未定义的，其内容由具体实现决定。

---

### Resource Detector 名称

**状态**：[Development](../document-status.md)

Resource Detector SHOULD 具有唯一名称以供配置中引用。例如，用户在[声明式配置](../configuration/README.md#declarative-configuration)中通过名称列出和配置各个 Resource Detector。

**命名规则：**

- 名称 SHOULD 采用 [snake_case](https://en.wikipedia.org/wiki/Snake_case)，由小写字母数字字符和 `_` 组成，以确保符合声明式配置的[属性名称要求](https://github.com/open-telemetry/opentelemetry-configuration/blob/main/CONTRIBUTING.md#property-name-case)。
- 名称 SHOULD 反映其填充属性的[根命名空间](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/general/naming.md#general-naming-considerations)。例如，名为 `os` 的 Resource Detector 填充 `os.*` 属性。
- 填充来自多个根命名空间属性的 Resource Detector SHOULD 选择一个能恰当传达其目的的名称。

**名称冲突处理：**

若 SDK 识别到多个同名 Resource Detector，SHOULD 报告错误。为限制冲突，Resource Detector SHOULD 以易于发现的方式记录其名称。Resource Detector 的作者应检查现有 Resource Detector，确保其目标名称尚未被使用。

**保留的内置 Detector 名称：**

以下 Detector 名称保留用于随语言 SDK 发布的内置 Resource Detector：

| 名称 | 填充的属性 |
|------|-----------|
| `container` | [container.*](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/resource/container.md) 属性 |
| `host` | [host.*](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/resource/host.md) 和 [os.*](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/resource/os.md) 属性 |
| `process` | [process.*](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/resource/process.md) 属性 |
| `service` | 基于 [OTEL_SERVICE_NAME](../configuration/sdk-environment-variables.md#general-sdk-configuration) 环境变量填充 `service.name`；按[此处定义](https://github.com/open-telemetry/semantic-conventions/blob/main/docs/registry/attributes/service.md#service-attributes)填充 `service.instance.id` |

---

## 通过环境变量指定 Resource 信息

SDK MUST 从 `OTEL_RESOURCE_ATTRIBUTES` 环境变量中提取信息，并将其作为次级 Resource 与用户提供的任何资源信息[合并](#merge)，即用户提供的资源信息具有更高优先级。

**环境变量格式：**

`OTEL_RESOURCE_ATTRIBUTES` 环境变量的内容为键值对列表，格式为：

```
key1=value1,key2=value2
```

**解析规则：**

- 所有属性值 MUST 被视为字符串类型。
- key 和 value 中的 `,` 和 `=` 字符 MUST 进行[百分比编码（percent encoding）](https://datatracker.ietf.org/doc/html/rfc3986#section-2.1)。
- 其他字符 MAY 进行百分比编码，例如 ANSI 字符集之外的值。
- 若发生任何错误（例如解码过程中的失败），整个环境变量值 SHOULD 被丢弃，并 SHOULD 按照[错误处理原则](../error-handling.md#basic-error-handling-principles)报告错误。

---

## Resource 操作

Resource 是不可变的。因此，除了 Resource 创建之外，只应提供以下操作：

### Retrieve Attributes（获取属性）

SDK SHOULD 提供获取与 Resource 关联的只读属性集合的方式。

- 无需保证属性的顺序。
- 当 entities 被启用且 Resource 存在 entities 时，此列表 MUST 包含所有属性，包括与 entities 关联的那些属性。
- 获取属性时最常见的操作是枚举遍历。因此，推荐针对快速枚举而非其他方面（如通过特定 key 快速检索值）来优化结果集合。

---

### Retrieve Entities（获取 Entities）

**状态**：[Development](../document-status.md)

SDK SHOULD 提供获取与 Resource 关联的 entities 的方式。

无需保证 entities 的顺序。

---

### Retrieve Unassociated Attributes（获取非关联属性）

**状态**：[Development](../document-status.md)

SDK SHOULD 提供获取 Resource 中**未**与任何 entity 关联的属性的方式。

无需保证属性的顺序。

---

## 状态说明

本规范中使用的状态标识：

| 状态 | 含义 |
|------|------|
| **Stable** | 稳定，已完成标准化 |
| **Development** | 开发中，可能发生变更 |

本文档整体状态为 **Stable**，除非特别注明其他状态。

---

## 一致性要求级别说明

本规范遵循 [RFC 2119](https://www.ietf.org/rfc/rfc2119.txt) 的要求级别定义：

| 关键词 | 含义 |
|--------|------|
| **MUST** / **REQUIRED** / **SHALL** | 绝对要求，必须实现 |
| **MUST NOT** / **SHALL NOT** | 绝对禁止 |
| **SHOULD** / **RECOMMENDED** | 在特定情况下可能有正当理由不遵循，但需充分理解并权衡其含义 |
| **SHOULD NOT** / **NOT RECOMMENDED** | 在特定情况下可能有正当理由实施，但需充分理解并权衡其含义 |
| **MAY** / **OPTIONAL** | 可选，实现者可自行决定是否支持 |
