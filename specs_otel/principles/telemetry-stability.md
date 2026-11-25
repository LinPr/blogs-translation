# 遥测数据稳定性

> 原文: https://opentelemetry.io/docs/specs/otel/telemetry-stability/

**状态**: [Development](document-status.md)

---

本节定义了 OpenTelemetry instrumentation 所产生遥测数据的稳定性要求。

所有由 OpenTelemetry 编写的 instrumentation 均会被标记为 `Unstable`（不稳定）或 `Stable`（稳定），标记维度为其所产生的遥测数据视角。

以下变更被视为**累加性（additive）、非破坏性（non-breaking）变更**，对 `Unstable` 和 `Stable` instrumentation 均始终允许：

- 新增 metrics、spans、span events 或 log records
- 向 spans、span events、log records 或 resources 新增新的 attributes

其他对所产生遥测数据的变更，受以下规则约束。

---

## Unstable Instrumentations

不稳定 telemetry 生产型 instrumentation（简称 unstable instrumentations）SHOULD 通过 instrumentation 作者认为对其语言惯用的任何方式进行清晰标记，例如通过版本号、artifact 名称、文档等方式。

Unstable instrumentations 对其产生的遥测数据的形态以及该形态随时间、版本间如何变化不提供任何保证。Span 或 metric 的名称、任意遥测数据项的 attributes 均可不受任何限制地发生变更。所产生的遥测数据 MAY 指定一个 Schema URL（前提是遥测数据符合特定 Schema）。

由 OpenTelemetry 编写的 unstable instrumentations MAY 产生未被 OpenTelemetry semantic conventions 描述的额外遥测数据。

> **TODO**: 决定是否有必要在 wire 层面标识所产生的遥测数据来自 unstable instrumentation。

---

## Stable Instrumentations

> **[WARNING]**
> 目前对依赖 schema transformations 实现遥测数据稳定性存在 **moratorium（暂停令）**。

稳定 telemetry 生产型 instrumentation（简称 stable instrumentations）SHOULD 通过 instrumentation 作者认为对其语言惯用的任何方式进行清晰标记，例如通过版本号、artifact 名称、文档等方式。

Stable instrumentations 分为两类：**Fixed Schema Producers** 和 **Schema-File Driven Producers**。

由 OpenTelemetry 编写的 stable instrumentations SHOULD NOT 产生未被 OpenTelemetry semantic conventions 描述的遥测数据。然而，若违反了该规则，无论 instrumentation 属于 Fixed Schema Producer 还是 Schema-File Driven Producer，均 MUST NOT 更改此类遥测数据。一旦所产生的遥测数据被纳入 semantic conventions，则允许按下文描述进行变更。

---

### Fixed Schema Telemetry Producers

被标记为 `Stable` 且在所产生遥测数据中**不包含** Schema URL 的 instrumentation，称为 **Fixed Schema Telemetry Producers**。

此类 instrumentation **禁止（prohibited）对任何已产生的遥测数据进行变更**。即使规范随时间演进、semantic conventions 更新，该 instrumentation 仍被禁止采用这些变更。若 instrumentation 希望采用 semantic conventions 的变更，必须首先通过在所产生的遥测数据中添加适当的 Schema URL，转变为 [Schema-File Driven Telemetry Producer](#schema-file-driven-telemetry-producers)。

---

### Schema-File Driven Telemetry Producers

在所产生遥测数据中**包含** Schema URL 的 stable instrumentation，称为 **Schema-File Driven Telemetry Producers**。

在 moratorium 解除之前，此类 instrumentation **禁止（prohibited）更改已产生的遥测数据**，且在此期间受到与 [Fixed Schema Telemetry Producers](#fixed-schema-telemetry-producers) 完全相同的限制。

**moratorium 解除后**，stable instrumentations 在满足以下**所有**条件的情况下，方可变更所产生的遥测数据：

1. 该变更是 OpenTelemetry semantic conventions 的一部分，且已包含在规范的已发布版本中。
2. 该变更有对应的已[发布（published）](schemas/README.md#opentelemetry-schema) OpenTelemetry Schema File 描述该变更。
3. 所产生的遥测数据正确指定了相应的 Schema URL。

---

## 术语速查

| 英文术语 | 说明 |
|---|---|
| `Unstable` | 不稳定 instrumentation，对遥测数据形态不提供任何保证 |
| `Stable` | 稳定 instrumentation，对遥测数据形态提供稳定性保证 |
| Fixed Schema Telemetry Producer | 不含 Schema URL 的 stable instrumentation，禁止变更任何已产生遥测数据 |
| Schema-File Driven Telemetry Producer | 含 Schema URL 的 stable instrumentation，moratorium 解除后可在满足条件时变更遥测数据 |
| Schema URL | 遥测数据所遵循的 Schema 的标识符 URL |
| Schema File | 描述 telemetry schema 及其变更的文件，由 OpenTelemetry 发布 |
| moratorium | 当前对依赖 schema transformations 实现遥测数据稳定性的暂停令 |
| semantic conventions | OpenTelemetry 语义约定，定义遥测数据的标准命名和结构 |
| additive change | 累加性变更，指新增 metrics/spans/attributes 等，始终允许 |
| MUST | RFC 2119 强制要求 |
| MUST NOT | RFC 2119 强制禁止 |
| SHOULD | RFC 2119 建议要求 |
| SHOULD NOT | RFC 2119 建议禁止 |
| MAY | RFC 2119 可选允许 |
