# Profiles 规范概览

> 原文: https://opentelemetry.io/docs/specs/otel/profiles/

**状态**: Alpha

---

## 目录

1. [什么是 Profile](#什么是-profile)
2. [设计目标](#设计目标)
3. [数据格式](#数据格式)
   - [与其他信号的主要设计差异](#与其他信号的主要设计差异)
   - [消息层级结构](#消息层级结构)
   - [已知字段值](#已知字段值)
4. [信号关联](#信号关联)
5. [结构示例](#结构示例)
6. [Mappings 属性规范](#mappings-属性规范)
   - [Build ID 属性](#build-id-属性)
   - [htlhash 算法](#htlhash-算法)
7. [pprof 兼容性](#pprof-兼容性)
8. [相关规范与参考](#相关规范与参考)

---

## 什么是 Profile

Profile（剖析数据）是从运行中的程序采集的一组堆栈跟踪（stack traces）及其关联值，用于捕获资源消耗情况和代码执行路径。采集通常通过**周期性采样**（periodic sampling）实现。

---

## 设计目标

Profiles 信号的设计遵循以下四个核心目标：

| 目标 | 说明 |
|---|---|
| **低开销**（Low overhead） | 适合在生产环境中持续使用，不会产生显著的性能影响 |
| **高效表示**（Efficient representation） | 使用字典表（dictionary tables）对跨采样（samples）的重复信息进行去重 |
| **格式兼容性**（Format compatibility） | 是 pprof 及其他成熟格式的超集，尽可能支持无损转换；当无损转换不可行时，`original_payload_format` 字段用于保留原始数据 |
| **信号关联**（Signal correlation） | Profiles **MUST** 通过共享的资源上下文（resource context）与 logs、metrics 和 traces 建立关联，并在适用情况下支持直接的 trace/span 引用 |

---

## 数据格式

OTel Profiles 格式基于 pprof 的 protobuf 格式构建并进行了扩展。这意味着 pprof 可以无歧义地映射到该格式，且当目标格式支持等效能力时，可实现无损的反向映射。

在 pprof 基础上新增的扩展如下：

| 扩展项 | 描述 |
|---|---|
| Resource 与 InstrumentationScope 上下文 | 每个 profile 批次携带一个 `Resource` 和 `InstrumentationScope`，与 logs、metrics 和 traces 所使用的模式保持一致 |
| 泛化字典（Generalized dictionary） | 对字符串及其他冗余消息进行去重，超越了 pprof 仅对字符串去重的能力 |
| 泛化属性（Generalized attributes） | 大多数消息通过 `KeyValueAndUnit` 类型支持携带属性及单位信息，遵循 OTel 约定 |
| Span 上下文引用 | 采样（Samples）**MAY** 包含一个 `Link`（携带 span ID + trace ID），将采样数据与特定的 trace/span 绑定 |

### 与其他信号的主要设计差异

由于 Profiles 会产生大量数据，该格式通过以下三点主要偏离其他 OTel 信号设计，优先考虑小载荷与低处理成本：

**嵌入策略**：使用两种方案：
- **直接嵌入**用于外层层级结构：`ProfilesData → ResourceProfiles → ScopeProfiles → Profile → Sample` 以及 `Location → Line`
- **基于索引的引用**：指向共享字典中的条目，用于其他所有内容（stacks、attributes、links）

**共享字典**（`ProfilesDictionary`）：顶层去重结构，包含基于数组的表（strings、functions、locations、stacks、mappings、links、attributes）。生产者通过索引引用条目，而非在每个采样中重复字节数据。

**两种属性类型**：
- 标准 `KeyValue` 对（用于 `Resource` 和 `InstrumentationScope`），通过字符串引用字段扩展，指向 `ProfilesDictionary.string_table`
- `KeyValueAndUnit`：Profile 专用属性，存储在 `attribute_table` 中，添加了可选的 UCUM 单位字段（例如：`allocation_size: 128 By`）

### 消息层级结构

| 消息类型 | 作用 |
|---|---|
| `ProfilesData` | 顶层容器 |
| `ProfilesDictionary` | 所有共享字典表 |
| `ResourceProfiles` | 按 resource 对 `ScopeProfiles` 进行分组 |
| `ScopeProfiles` | 按 instrumentation scope 对 profiles 进行分组 |
| `Profile` | 完整 profile：包含 samples、mappings、stacks 以及元数据 |
| `Sample` | 单个观测到的程序上下文及其值；通过索引引用 stack、attributes 和 link |
| `Stack` | 有序的 location 索引列表（叶节点优先，leaf first） |
| `Location` | 带调试信息的单个帧（frame）；内嵌 `Line` 对象 |
| `Line` | 源代码行，通过索引引用一个 `Function` |
| `Mapping` | 二进制内存映射，包含地址范围、文件偏移量、build ID |
| `Function` | 名称、系统名称、源文件路径、起始行号 |
| `ValueType` | 采样值的类型与单位描述符 |
| `KeyValueAndUnit` | 字典原生属性，携带可选单位 |
| `Link` | Profile 采样 → trace span 指针（`trace_id` + `span_id`） |

### 已知字段值

| 字段 | 可接受的值 |
|---|---|
| `original_payload_format` | `pprof`、`jfr`、`linux_perf` |

---

## 信号关联

Profiles 与其他 OTel 信号的关联方式如下：

**Profiles → Traces**：`Sample` 上的 `Link` 携带 `trace_id`/`span_id`，间接与共享相同 trace context 的 logs 和 metrics 建立关联。

**Traces/Logs → Profiles**：其他信号通过 `Profile` 上的 `profile_id` 字段引用 profile。该字段在数据源处为可选项，但可能在下游（例如在 Collector pipeline 中）被填充。

**Resource 上下文**：Profiles 与同一服务实例发出的其他信号共享相同的 `Resource`。

---

## 结构示例

### 简单 CPU Profile 示例（20Hz 采样器）

假设观测到两个唯一的调用栈：
- `main → foo → bar`（命中 3 次）
- `main → baz`（命中 2 次）

字符串表（string table）保存所有字符串值；functions、locations 和 stacks 均通过索引引用。`Profile` 包含两个 `Sample` 条目，每个条目携带 `stack_index` 和整型 `values` 数组。

`Profile` 上的关键字段：

| 字段 | 说明 | 示例值 |
|---|---|---|
| `sample_type` | 描述被测量内容的 `ValueType`（例如 "samples/count"） | `ValueType{type: "samples", unit: "count"}` |
| `period_type` | 采样间隔类型描述符 | `ValueType{type: "cpu", unit: "nanoseconds"}` |
| `period` | 采样间隔时长 | `50000000`（50ms → 20Hz） |
| `time_unix_nano` | 采集窗口开始时间（Unix 纳秒时间戳） | `1234567890000000000` |
| `duration_nano` | 采集窗口持续时长（纳秒） | `10000000000`（10秒） |

### 带资源属性与 Trace 关联的扩展示例

在基础示例之上，通过字符串引用（指向 `ProfilesDictionary.string_table`）添加 resource 属性（`service.name`、`process.executable.name`），并在其中一个采样上添加 `Link`，将其与特定 trace span 关联。

---

## Mappings 属性规范

本规范定义了 profiling 数据格式中 `Mapping` 消息的必要属性。

### Build ID 属性

`Mapping` 消息 **MUST** 至少包含以下属性之一：

- `process.executable.build_id.gnu`
- `process.executable.build_id.go`
- `process.executable.build_id.htlhash`

三者在条件允许时 **SHOULD** 同时存在。**RECOMMENDED** 在每个 `Mapping` 中都提供 `htlhash` 变体，以促进互操作性。`go` 变体的用途正在 [golang/go#68652](https://github.com/golang/go/issues/68652) 中跟踪。

### htlhash 算法

`htlhash` 算法专为 GNU/Go build ID 被剥离或不可用的环境（例如 Docker 中的 Alpine Linux）而设计。它通过对文件的部分内容进行哈希运算，生成确定性（deterministic）的 build ID。

**算法定义**：

```
Input   ← Concat(File[:4096], File[-4096:], BigEndianUInt64(Len(File)))
Digest  ← SHA256(Input)
BuildID ← Digest[:16]
```

**各步骤说明**：

| 步骤 | 描述 |
|---|---|
| `Input` | 文件的前 4096 字节 + 后 4096 字节（若文件较小可重叠，不进行填充）+ 8 字节大端序（big-endian）文件长度 |
| `Digest` | 对 `Input` 计算 SHA-256 哈希值 |
| `BuildID` | 取 `Digest` 的前 16 字节（128 位），以十六进制字符串表示 |

**设计说明**：

- 输入数据可能存在重叠（当文件大小 < 8192 字节时），算法不对此进行填充处理
- 最终 build ID 长度固定为 16 字节（128 位），以十六进制字符串形式存储
- 此算法在不依赖编译工具链特定特性的情况下提供确定性标识

---

## pprof 兼容性

**状态**: Alpha

原始 pprof 数据可转换为 OpenTelemetry Profiles 格式，并可无损地转换回 pprof（即可逆转换，而非线路格式兼容）。

此轮转换通过 OpenTelemetry Semantic Conventions 中发布的 pprof 专用指南来实现。详见：[profiles compatibility section](https://opentelemetry.io/docs/specs/semconv/general/profiles/#compatibility-with-pprof)。

---

## 相关规范与参考

| 资源 | 链接 |
|---|---|
| Profiles 概念介绍 | https://opentelemetry.io/docs/concepts/signals/profiles/ |
| Profiles 语义约定（Semantic Conventions） | https://opentelemetry.io/docs/specs/semconv/general/profiles/ |
| OTEP0212 Profiling Vision | https://github.com/open-telemetry/oteps/blob/main/text/profiles/0212-profiling-vision.md |
| pprof 兼容性语义约定 | https://opentelemetry.io/docs/specs/semconv/general/profiles/#compatibility-with-pprof |
| golang/go#68652（Go build ID 跟踪） | https://github.com/golang/go/issues/68652 |