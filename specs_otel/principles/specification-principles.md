# 规范原则

> 原文: https://opentelemetry.io/docs/specs/otel/specification-principles/

## OpenTelemetry 核心价值观

OpenTelemetry 规范建立在五个基础价值观之上：

- **"Telemetry should be easy"** - 遥测应该简单易用
- **"Telemetry should be universal"** - 遥测应该通用
- **"Telemetry should be vendor-neutral"** - 遥测应该供应商中立
- **"Telemetry should be loosely-coupled"** - 遥测应该松耦合
- **"Telemetry should be built-in"** - 遥测应该内置

工程价值观包括：兼容性（compatibility）、稳定性（stability）、弹性（resilience）和性能（performance）。

## 五大规范原则

### 1. Be User Driven（以用户为驱动）

规范 MUST 关注真实世界的用例和实际用户需求。变更 MUST 能够在整个 OpenTelemetry 生态系统中实现。

#### Prototype 要求

**API/SDK 变更**要求在三种语言中提供原型，覆盖：
- 类型化的面向对象生态系统（Typed Object-Oriented ecosystems）：Java、.NET
- 动态类型生态系统（Dynamically typed ecosystems）：Python、JavaScript
- 结构化生态系统（Structural ecosystems）：Go、Rust

**Protocol 变更**要求同时提供客户端和服务器端原型。

原型可以是未合并的 PR 或现有项目，但 MUST 能够演示功能的可行性。

指导原则：**"think 'end-to-end' not 'add this one little thing'"** - 从端到端思考，而不是"只添加这一个小功能"。

### 2. Be General（保持通用性）

规范 MUST 能够在不同的语言、框架和社区中实现。它 SHOULD 为不同生态系统中的用户提供惯用的（idiomatic）体验。

焦点要求：规范 **"should focus on *what* not *how*"** - 应该专注于"做什么"而不是"如何做"。

规定性的实现细节（prescriptive implementation details）属于非规范性语言或补充指南。

### 3. Be Stable（保持稳定）

核心原则：**"Don't. Break. Users."** - 不要破坏用户体验。

稳定性对于实现内置遥测的使命至关重要。不稳定性会损害信任，阻止应用程序和库作者采用。

当变更必要时，规范和实现 MUST 处理复杂性，以确保为用户提供无缝体验。

### 4. Be Consistent（保持一致性）

用户不应该在每个功能中遇到新的概念和行为。三个子原则：

- 偏好简单、广泛适用的功能
- 在信号（signals）之间优先选择相似的概念和行为
- 在信号和组件之间重用命名约定

### 5. Be Simple（保持简单）

**"Simple is better than complicated. Abstractions should pay for themselves."** - 简单胜于复杂。抽象应该物有所值。

鉴于 OpenTelemetry 的庞大范围，简单的设计减少了维护负担，并使未来演进更容易。

规范语言中的复杂性会导致混乱和糟糕的用户体验，因为各个部分会被误解。

## 原则之间的相互作用

文档承认原则有时会发生冲突（例如，稳定性 vs. 简单性）。

**"These principles are a rubric to guide design"** - 这些原则是指导设计的标准。

它们形成了一个用于评估规范变更的评判谱系（spectrum）。

---

## 关键术语说明

- **MUST** - 表示绝对要求
- **SHOULD** - 表示强烈建议，但在特定情况下可能存在正当理由忽略
- **MAY** - 表示可选项

这些术语遵循 RFC 2119 中定义的规范级别要求。