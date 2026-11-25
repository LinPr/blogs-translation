# 自监控补充指南

> 原文: https://opentelemetry.io/docs/specs/otel/self-observability-supplementary-guidelines/

---

> **注意：** 本文档是支持 [Self-Observability 规范](self-observability.md) 的非规范性补充文档。它不在现有规范之外增加任何新的要求。

---

## 目录

1. [信号范围与生命周期顺序](#1-信号范围与生命周期顺序)
2. [获取自监控所用的 Meter / Logger](#2-获取自监控所用的-meter--logger)
3. [避免遥测诱发的遥测循环](#3-避免遥测诱发的遥测循环)
4. [将自监控视为与其他 SDK 功能相同的稳定性对象](#4-将自监控视为与其他-sdk-功能相同的稳定性对象)
5. [参考资料](#5-参考资料)

---

## 1. 信号范围与生命周期顺序

### 1.1 信号范围

SDK 自监控目前主要通过 [SDK 自监控指标语义约定](https://opentelemetry.io/docs/specs/semconv/otel/sdk-metrics/) 以 **metrics（指标）** 的形式表达。未来的约定 MAY 增加 **events（事件）** 或 **spans（跨度）**；SDK 实现者不应假设自监控仅限于 metrics 这一种信号形式。

### 1.2 生命周期顺序问题

记录型 provider（`MeterProvider`、`LoggerProvider`，以及潜在的 `TracerProvider`）是相互独立地被构造和关闭的。这会在生命周期边界造成遥测数据的缺口，具体表现如下：

- 若 `MeterProvider` 先被构造，则其 setup 阶段产生的自监控 **events** 尚无法经由 `LoggerProvider` 流转（此时 `LoggerProvider` 还不存在）。
- 若 `LoggerProvider` 先被构造，则其 setup 阶段产生的自监控 **metrics** 尚无法经由 `MeterProvider` 流转（此时 `MeterProvider` 还不存在）。

任何构造顺序都无法完全规避上述缺口：

- 后启动的 provider 会丢失它存在之前那段时间窗口内的遥测。
- 先关闭的 provider 会丢失它关闭之后那段时间窗口内的遥测。

**结论：** 在生命周期边界处产生的自监控遥测天然是 **尽力而为（best-effort）** 的，具体的处理策略由 SDK 自行决定。

### 1.3 事件的回退路径

如果 SDK 已经通过非 OpenTelemetry 的路径输出诊断信息——例如语言原生日志、生态系统常用库（如 Rust 中 Tokio 的 `tracing` crate），或 `stdout`/`stderr`——那么该路径天然适合作为如下场景的回退方案：

- 在 `LoggerProvider` 安装之前需要发出的事件。
- 在 `LoggerProvider` 关闭之后需要发出的事件。

这类原生路径通常在整个进程生命周期内均可用，且几乎没有可能产生外部依赖故障的环节。

---

## 2. 获取自监控所用的 Meter / Logger

SDK 在创建自监控所用的 `Meter` 或 `Logger` 时，有两种主要的获取策略。

### 2.1 方案 A — 使用全局 Provider

**示例：** `GlobalMeterProvider.Get(...)`

**特点：**

- 自监控数据与用户遥测数据流经 **同一条管道（pipeline）**。
- 实现最简单，无需额外配置。

**权衡：**

- 用户难以将 SDK 自监控数据单独路由到不同的后端。
- 更容易产生 **遥测诱发的遥测（telemetry-induced-telemetry）** 循环问题（详见第 3 节）。

### 2.2 方案 B — 使用显式提供的 Provider

通过专用的配置项接受外部传入的 `MeterProvider` 或 `LoggerProvider`。

**特点：**

- 支持独立管道模式，可将自监控数据路由至不同的后端，并独立配置保留策略和采样策略。

**权衡：**

- 引入额外的配置接口。
- 需要明确决定当未传入 provider 时的回退行为：回退到全局 provider，还是不发出任何遥测。

### 2.3 两种方案均有效

两种方案本身均是合理的选择，具体取决于 SDK 的受众群体以及是否需要独立路由的诉求。

### 2.4 组合模式（推荐常见模式）

接受显式传入的 `MeterProvider` / `LoggerProvider`，若未提供则回退到全局 provider。这是 instrumentation 库中的常见模式：运维人员可在需要时进行独立路由，而不强迫不需要此功能的用户额外配置。

---

## 3. 避免遥测诱发的遥测循环

### 3.1 问题描述

当 SDK 通过自身的 pipeline 发出自监控遥测时，这些数据会被同一条 pipeline 处理，从而产生反馈循环：

- 处理一条遥测数据的过程本身会产生新的遥测数据。
- 新产生的遥测数据又触发新一轮处理，如此递归，形成无界循环。

**影响范围：**

- **Events（事件）和 Traces（跟踪）：** 受影响最严重，每次处理产生的事件/span 都可能导致无界递归。
- **Metrics（指标）：** 实际中受影响较小。

### 3.2 预防模式

#### 模式 1：使用专用的、隔离的 Provider

为自监控创建专用的 `LoggerProvider`（或 `TracerProvider`），使其与用户的 pipeline 相互隔离，从而防止自监控遥测数据回流进入用户 pipeline。

#### 模式 2：使用 OpenTelemetry Context 携带抑制标志

利用 OpenTelemetry `Context` 携带一个抑制标志，标记当前代码正在 SDK 自身的 pipeline 内部执行。当检测到该标志时，跳过自监控遥测的记录。

> **注意：** 目前尚无标准化的规范（跟踪 issue：[opentelemetry-specification#530](https://github.com/open-telemetry/opentelemetry-specification/issues/530)），但多个 SDK 已独立实现了该模式。

### 3.3 各 SDK 的现有实现

| SDK | 实现方式 |
|-----|---------|
| .NET | `SuppressInstrumentationScope` |
| Rust | `Context::enter_telemetry_suppressed_scope` |
| Python | `_SUPPRESS_INSTRUMENTATION_KEY` |
| Java | `InstrumentationUtil.suppressInstrumentation` |

**各 SDK 源码参考：**

- **.NET：** `opentelemetry-dotnet` core-1.15.3，文件：`SuppressInstrumentationScope.cs`
- **Rust：** `opentelemetry-rust` 0.32.0，文件：`context.rs`
- **Python：** `opentelemetry-python` v1.42.1，文件：`opentelemetry/context/__init__.py`
- **Java：** `opentelemetry-java` v1.63.0，文件：`InstrumentationUtil.java`

---

## 4. 将自监控视为与其他 SDK 功能相同的稳定性对象

### 4.1 核心原则

自监控与 SDK 的任何其他功能一样，受相同的 SDK 稳定性保证约束——"不弱于、不区别于"其他功能。

### 4.2 三项具体要求

1. **开发中或实验性的指标、属性或语义约定 MUST 以 opt-in（显式启用）的方式提供。**

2. **当自监控接口中既有 stable（稳定）部分又有 experimental（实验性）部分时，默认情况下 SHOULD 只启用 stable 的部分；experimental 的部分 MUST 保持 opt-in。**

3. **不得以"只是诊断数据"为由豁免稳定性规则。** Breaking change 就是 breaking change，无论被变更的是何种类型的数据。

### 4.3 Opt-in 机制示例

如何暴露 opt-in 接口由各 SDK 自行决定。现有示例如下：

- **环境变量：** 使用 SDK 的实验性功能命名约定。  
  示例：OpenTelemetry Go 的 `OTEL_GO_X_OBSERVABILITY`

- **编译期功能标志（build-time feature flag）：**  
  示例：OpenTelemetry Rust 中的实验性 Cargo feature

---

## 5. 参考资料

| 资源 | 链接 |
|------|------|
| Self-Observability 规范 | `self-observability.md` |
| SDK 自监控指标语义约定 | [/docs/specs/semconv/otel/sdk-metrics/](https://opentelemetry.io/docs/specs/semconv/otel/sdk-metrics/) |
| 版本控制与稳定性规范 | `versioning-and-stability.md` |
| 标准化抑制机制 open issue | [opentelemetry-specification#530](https://github.com/open-telemetry/opentelemetry-specification/issues/530) |
