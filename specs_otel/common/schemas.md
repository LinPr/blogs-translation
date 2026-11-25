# Telemetry Schemas 规范

> 原文: https://opentelemetry.io/docs/specs/otel/schemas/

## 目录

- [动机](#动机)
- [工作原理](#工作原理)
- [范围之外](#范围之外)
- [使用场景](#使用场景)
- [Schema URL](#schema-url)
- [Schema 版本号](#schema-版本号)
- [OTLP 支持](#otlp-支持)
- [API 支持](#api-支持)
- [OpenTelemetry Schema 发布](#opentelemetry-schema-发布)
- [Schema 文件格式 1.0.0](#schema-文件格式-100)
- [Schema 文件格式 1.1.0](#schema-文件格式-110)

---

## 动机

遥测系统中存在三个紧密耦合的参与方：OTel 语义约定（semantic conventions）、遥测数据源（telemetry sources）和遥测消费者（telemetry consumers）。若约定中的属性名称或 metric 结构发生变化，除非三方同步演进，否则下游消费者将会中断。Schema 系统旨在解耦这种演进过程。

已识别的需求包括：

- 语义约定必须能够随时间演进并纠正错误。
- 遥测数据源可能希望按自己的节奏对齐更新后的约定。
- 单个可观测性系统中可能同时存在多个 schema 版本。
- 消费者需要一种方式来识别某段遥测数据符合哪个 schema，并能在版本之间进行转换。

上述需求已在 **OTEP0152** 中被接受。

---

## 工作原理

- OTel 为遥测 schema 定义了一种带版本的**文件格式**。
- Schema 显式定义版本之间的**转换（transformations）**；若无法转换，则视为破坏性变更（breaking change）。
- 每个 schema 版本由唯一的 **Schema URL** 标识。
- 遥测数据源在发出的遥测数据中嵌入 schema URL。
- 消费者可以将接收到的遥测数据转换为目标版本（例如，某个仪表板期望特定版本）。
- OTel 在 `/schemas/<version>` 路径发布自己的 schema，版本号与语义约定发布版本一致。
- OTel instrumentation 库在所有发出的遥测数据中包含 OTel Schema URL（进行中）。
- OTLP 支持携带 `schema_url` 字段。
- 建议第三方库发布自己的 schema 或复用 OTel schema，并在发出的遥测数据中包含其 URL。

---

## 范围之外

- 不涉及对遥测数据完整形态的描述（所有有效属性值、数据类型等）——这不是目标。
- 重点仅在于 schema 的**变更**，而非完整的静态状态。
- 转换类型被刻意保持最小化；新类型"MUST be proposed and added in the future... when there is evidence that they are necessary。"

---

## 使用场景

### 完整 Schema 感知系统

遥测数据源发出符合 schema v1.2.0 的 span（例如，使用 `deployment.environment`）。Schema 转换器将 `schema_url` 与消费者的目标版本（v1.1.0）进行比较，应用声明的转换，在存储前将属性重命名为 `environment`。查询同样可以跨 schema 版本进行转换。

### Collector 辅助的 Schema 转换

对于不感知 schema 的后端，OTel Collector 的 "Schema Translate Processor" 可配置目标 `schema_url`。所有经过的遥测数据将透明地转换为目标 schema。

---

## Schema URL

- Schema URL MUST 是可获取的 URL（HTTP/HTTPS），而不仅仅是 URI。
- 获取方 "MUST follow the HTTP standard and honour the redirect response。"
- 格式：`http[s]://server[:port]/path/<version>`
- `<version>` 之前的部分是 **Schema Family 标识符**——在同一 family 的所有版本之间共享。
- 创建新版本：复制最后一个 schema 文件，添加新版本定义，并在新 URL 处发布。
- "Schema files are immutable once they are published。" 建议永久缓存。文件可以在构建时打包。

---

## Schema 版本号

- 遵循 `MAJOR.MINOR.PATCH` 格式，类似于 SemVer 2.0。
- 排序遵循 [SemVer 2.0 规范第 11 条](https://semver.org/#spec-item-11)；用于转换顺序（Order of Transformations）。
- 版本号除排序外不承载额外语义。
- OTel schema 版本号与 OTel 语义约定版本号一致。

---

## OTLP 支持

`schema_url` 字段出现在以下 OTLP 消息中：

| 消息 | 适用范围 |
|---|---|
| `ResourceSpans`、`ResourceMetrics`、`ResourceLogs` | 所含的 Resource、Span、SpanEvent、Metric、LogRecord |
| `InstrumentationLibrarySpans` | 所含的 Span 和 SpanEvent |
| `InstrumentationLibraryMetrics` | 所含的 Metric |
| `InstrumentationLibraryLogs` | 所含的 LogRecord |

若 `schema_url` 在 `Resource*` 消息和其所含的 `InstrumentationLibrary*` 消息中均非空，则以 `InstrumentationLibrary*` 中的值优先。

---

## API 支持

OTel API 支持获取与特定 Schema URL 关联的 Tracer 或 Meter（详见 Tracer 和 Meter API 文档）。

---

## OpenTelemetry Schema 发布

- 发布于 `opentelemetry.io/schemas/<version>`。
- 每次语义约定发布 MUST 有对应的 schema 发布。
- 若某次发布未引入任何变更，则该版本在 schema 文件中的 `changes` 部分为空。

---

## Schema 文件格式 1.0.0

**状态：** Development

### 概述

Schema 文件是一个 YAML 文档，描述特定版本的 schema 以及将同一 schema family 中任意旧版本的遥测数据转换为当前版本所需的转换操作。

### 顶层文件结构

| 字段 | 要求 | 描述 |
|---|---|---|
| `file_format` | MUST 为 `1.0.0` | 声明文件格式版本 |
| `schema_url` | 必填 | 文件发布的 URL；URL 中的版本 MUST 与 `versions` 中的最高版本一致 |
| `versions` | 必填 | 版本定义的映射，按 semver 规则排序 |

```yaml
file_format: 1.0.0
schema_url: /schemas/<version>
versions:
  <version_last>:
    # definitions
  <version_previous>:
    # definitions
  <version_first>:
    # first version
```

### 每个版本的结构

每个版本条目支持六个子节：

| 子节 | 适用范围 |
|---|---|
| `all` | 所有遥测类型（resources、spans、span events、metrics、logs） |
| `resources` | 仅 Resource 数据 |
| `spans` | 仅 Span 数据 |
| `span_events` | 仅 Span Event 数据 |
| `metrics` | 仅 Metric 数据 |
| `logs` | 仅 Log Record 数据 |

每个子节包含一个 `changes` 键，持有一个转换序列。

### 各节详情与支持的转换类型

#### `all`

仅支持 `rename_attributes`。

```yaml
all:
  changes:
    - rename_attributes:
        attribute_map:
          old_name: new_name
```

适用范围：resource 属性、span 属性、span event 属性、log 属性、metric 属性。

**排序规则：** `all` 的转换始终在任何特定节的转换**之前**应用。

#### `resources`

仅支持 `rename_attributes`。结构与 `all` 相同，但作用域限于 Resource 数据。

```yaml
resources:
  changes:
    - rename_attributes:
        attribute_map:
          old_name: new_name
```

#### `spans`

仅支持 `rename_attributes`。

```yaml
spans:
  changes:
    - rename_attributes:
        attribute_map:
          old_name: new_name
        apply_to_spans:       # 可选，span 名称列表
          - "Span Name"
```

`apply_to_spans`：若缺省，转换适用于所有 span；若存在，仅适用于名称匹配的 span。

#### `span_events`

支持两种转换：`rename_events` 和 `rename_attributes`。

**rename_events：**

```yaml
span_events:
  changes:
    - rename_events:
        name_map:
          old_event_name: new_event_name
```

**rename_attributes：**

```yaml
span_events:
  changes:
    - rename_attributes:
        attribute_map:
          old_name: new_name
        apply_to_spans:    # 可选
          - "Span Name"
        apply_to_events:   # 可选
          - "event.name"
```

`apply_to_spans` 和 `apply_to_events` 均为可选。若两者均指定，则两个条件都必须匹配。

#### `metrics`

支持两种转换：`rename_metrics` 和 `rename_attributes`。

**rename_metrics：**

```yaml
metrics:
  changes:
    - rename_metrics:
        old.metric.name: new.metric.name
```

**rename_attributes：**

```yaml
metrics:
  changes:
    - rename_attributes:
        attribute_map:
          old_name: new_name
        apply_to_metrics:    # 可选
          - metric.name
```

`apply_to_metrics`：若缺省，适用于所有 metric；若存在，仅适用于列出的 metric 名称。

#### `logs`

仅支持 `rename_attributes`。

```yaml
logs:
  changes:
    - rename_attributes:
        attribute_map:
          old_name: new_name
```

### 转换顺序

**跨版本：** 从版本 X 转换到版本 Y 时，转换按顺序应用：X→X+1，X+1→X+2，……，Y-1→Y。

**版本内的顺序：**
1. `all` —— 始终最先执行
2. `spans` —— 在 `span_events` 之前
3. `span_events` —— 在 `spans` 之后
4. `resources`、`metrics`、`logs` —— 三者之间的顺序未定义（无相互依赖）
5. 每个节的 `changes` 列表内：从上到下

**反向转换：** 从较新版本 Y 转换到较旧版本 X 时，整个顺序反转，且每个独立转换也反向执行。

### 可逆性

`rename_attributes` 通常是可逆的。例外情况：若前一版本中的两个或多个属性在新版本中被重命名为**同一个**属性，则反向转换存在歧义，因此不可逆。这构成**不兼容变更**，MAJOR 版本号 SHOULD 递增。

### `file_format` 版本语义（MAJOR.MINOR.PATCH）

当前值：`1.0.0`。

| 版本组件 | 何时递增 |
|---|---|
| PATCH | 变更对现有消费者无影响（例如，全新的可安全忽略的节） |
| MINOR | 以向后兼容方式新增可选配置；默认行为与之前一致 |
| MAJOR | 不兼容变更（例如，在 `changes` 中新增转换类型） |

**消费者行为：**

- 若 MAJOR 与消费者支持的版本不同（更高或更低），MUST NOT 解释该文件
- 若 MINOR 高于消费者支持的版本，MUST NOT 解释该文件
- 对于 PATCH 差异，MAY 忽略

| 文件格式版本 | 消费者期望版本 | 是否可读 |
|---|---|---|
| `1.0.0` | `1.0.0` | 是 |
| `1.0.x` | `1.0.y` | 是（任意 x、y） |
| `1.a.x` | `1.b.x` | 若 a < b 则是；否则否 |
| `2.0.0` | `1.x.y` | 否 |

`file_format` 值的任何变更 "MUST follow the OTEP process and be published in the specification。"

### Schema URL 规则

`schema_url` 中嵌入的版本号 "MUST match the highest version number in the 'versions' section。" 明确指出该版本与 `file_format` 值无关。

### 附录 A —— 完整示例

```yaml
file_format: 1.0.0
schema_url: /schemas/1.1.0

versions:
  1.1.0:
    all:
      changes:
        - rename_attributes:
            k8s.cluster.name: kubernetes.cluster.name
            k8s.namespace.name: kubernetes.namespace.name
            k8s.node.name: kubernetes.node.name
            k8s.node.uid: kubernetes.node.uid
            k8s.pod.name: kubernetes.pod.name
            k8s.pod.uid: kubernetes.pod.uid
            k8s.container.name: kubernetes.container.name
            k8s.replicaset.name: kubernetes.replicaset.name
            k8s.replicaset.uid: kubernetes.replicaset.uid
            k8s.cronjob.name: kubernetes.cronjob.name
            k8s.cronjob.uid: kubernetes.cronjob.uid
            k8s.job.name: kubernetes.job.name
            k8s.job.uid: kubernetes.job.uid
            k8s.statefulset.name: kubernetes.statefulset.name
            k8s.statefulset.uid: kubernetes.statefulset.uid
            k8s.daemonset.name: kubernetes.daemonset.name
            k8s.daemonset.uid: kubernetes.daemonset.uid
            k8s.deployment.name: kubernetes.deployment.name
            k8s.deployment.uid: kubernetes.deployment.uid

    resources:
      changes:
        - rename_attributes:
            telemetry.auto.version: telemetry.auto_instr.version

    spans:
      changes:
        - rename_attributes:
            attribute_map:
              peer.service: peer.service.name
            apply_to_spans:
              - "HTTP GET"

    span_events:
      changes:
        - rename_events:
            name_map: {stacktrace: stack_trace}
        - rename_attributes:
            attribute_map:
              peer.service: peer.service.name
            apply_to_events:
              - exception.stack_trace

    metrics:
      changes:
        - rename_metrics:
            container.cpu.usage.total: cpu.usage.total
            container.memory.usage.max: memory.usage.max
        - rename_attributes:
            attribute_map:
              status: state
            apply_to_metrics:
              - system.cpu.utilization
              - system.memory.usage
              - system.memory.utilization
              - system.paging.usage

    logs:
      changes:
        - rename_attributes:
            attribute_map:
              process.executable_name: process.executable.name

  1.0.0:
    # 该 schema family 的第一个版本。
```

---

## Schema 文件格式 1.1.0

### 顶层结构

Schema 文件是一个 YAML 文档，包含三个必填的顶层键：

- `file_format` —— MUST 为 `1.1.0`
- `schema_url` —— 文件发布的 URL；URL 中的版本 MUST 与 `versions` 中的最高版本号一致
- `versions` —— 有序的版本条目映射，按 semver 规则排序

schema URL 中的版本与 `file_format` 值相互无关。

### 版本条目结构

每个版本键映射到最多 6 个子节：

```
all | resources | spans | span_events | metrics | logs
```

每个子节包含一个 `changes` 键，持有一个转换序列。转换描述自 family 中紧邻前一版本以来发生的变更。

### 各节与支持的转换类型

**`all`** —— 适用于 resource 属性、span 属性、span event 属性、log 属性和 metric 属性。
- 仅支持 `rename_attributes`

**`resources`** —— 仅适用于 Resource 数据。
- 仅支持 `rename_attributes`

**`spans`** —— 仅适用于 Span 数据。
- `rename_attributes` —— 带可选的 `apply_to_spans` 列表；若缺省，适用于所有 span。

**`span_events`** —— 仅适用于 Span Event 数据。
- `rename_events` —— 通过 `name_map`（旧名称 → 新名称）重命名事件
- `rename_attributes` —— 带可选的 `apply_to_spans` 和 `apply_to_events` 过滤器；若均指定，两者都必须匹配。

**`metrics`** —— 仅适用于 Metric 数据。
- `rename_metrics` —— 旧 metric 名称 → 新 metric 名称的映射
- `rename_attributes` —— 带可选的 `apply_to_metrics` 列表
- `split` —— 通过消除一个属性将一个 metric 拆分为多个：
  - `apply_to_metric`：旧 metric 名称
  - `by_attribute`：用于拆分的属性（从输出中移除）
  - `metrics_from_attributes`：新 metric 名称 → 旧属性值的映射

**`logs`** —— 仅适用于 Log Record 数据。
- 仅支持 `rename_attributes`

### `rename_attributes` 结构（通用形式）

```yaml
- rename_attributes:
    attribute_map:
      old_name: new_name
    apply_to_spans:   # 可选，用于 spans 节
    apply_to_events:  # 可选，用于 span_events 节
    apply_to_metrics: # 可选，用于 metrics 节
```

对于 `all` 和 `resources`，映射直接位于 `rename_attributes` 下，不使用 `attribute_map` 包裹。

### 转换顺序

从版本 X 转换到版本 Y 时：

1. 按顺序应用每个版本步骤：X→X+1，X+1→X+2，……，Y-1→Y
2. 每个版本步骤内：
   - `all` 始终最先运行
   - `spans` 在 `span_events` 之前运行
   - `resources`、`metrics`、`logs` 相互之间以及与 `spans` 之间的顺序未定义（无相互依赖）
3. 每个节的 `changes` 列表内：从上到下

反向转换（Y→X）将上述所有内容完全反转，且每个转换也反向执行。

### 可逆性

`rename_attributes` 通常是可逆的。当前一版本中的两个或多个属性在新版本中映射到同一名称时，变为不可逆（不兼容变更）——反向转换存在歧义。发生不兼容变更时，MAJOR 版本 "SHOULD be increased。"

### `file_format` 版本规则（MAJOR.MINOR.PATCH）

| 组件 | 何时递增 |
|---|---|
| PATCH | 变更对现有消费者无影响；新内容"completely and safely ignorable" |
| MINOR | 以向后兼容方式新增配置或转换（新配置可选，默认行为与之前一致） |
| MAJOR | 不兼容变更，需要不同的解析或解释方式 |

**消费者行为：**
- 若 MAJOR 与支持版本不同（更高或更低），MUST NOT 解释文件
- 若 MINOR 高于支持版本，MUST NOT 解释文件
- 对于 PATCH 差异，MAY 忽略

兼容性矩阵：

| 文件版本 | 消费者期望版本 | 是否可读 |
|---|---|---|
| 1.0.0 | 1.0.0 | 是 |
| 1.0.x | 1.0.y | 是（任意 x、y） |
| 1.a.x | 1.b.x | 若 a < b 则是；否则否 |
| 2.0.0 | 1.x.y | 否 |

### 关键 MUST/SHOULD/MAY 要求汇总

- `file_format` MUST 设置为 `1.1.0`
- `schema_url` 中的版本 MUST 与 `versions` 中的最高版本一致
- `file_format` 的任何变更 MUST 在规范中发布
- 发生不兼容变更时，MAJOR SHOULD 递增
- 新增向后兼容内容时，MINOR SHOULD 递增
- 对消费者无影响的变更时，PATCH SHOULD 递增
- 消费者 SHOULD NOT 读取 MAJOR 不同或 MINOR 更高的文件
- 消费者 MAY 忽略 PATCH 差异

### `split` 转换示例

（来自规范示例，参考 opentelemetry-specification PR #2617）

```yaml
- split:
    apply_to_metric: system.paging.operations
    by_attribute: direction
    metrics_from_attributes:
      system.paging.operations.in: in
      system.paging.operations.out: out
```

此转换消除 `direction` 属性，并创建两个新 metric，每个属性值对应一个。
