# Metrics 语义约定要求级别

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/metric-requirement-level/

> **注意：** 本规范页面已被标记为 **Deprecated（已废弃）**，其内容已由通用的 [Signal Requirement Level](https://opentelemetry.io/docs/specs/semconv/general/signal-requirement-level/) 规范所取代。以下内容保留原规范的完整技术细节，供参考使用。

---

## 概述

本文档定义了 OpenTelemetry 语义约定中用于描述 metric（指标）发出行为的三个要求级别。这些级别基于 [RFC 2119](https://www.ietf.org/rfc/rfc2119.txt) 关键词（MUST、SHOULD、MAY）来表达一致性约束。

所有实现（instrumentation）在决定是否发出某个 metric 时，MUST 遵守该 metric 对应的要求级别所规定的行为。

---

## 要求级别定义

### 1. Required（必须）

**定义：** 所有 instrumentation MUST 发出该 metric。

**适用条件：** 期望绝大多数（an absolute majority of）instrumentation 库和应用程序能够高效地发出该 metric。

**规范要求：**
- 所有 instrumentation **MUST** emit the metric.

**说明：** Required 级别适用于那些对于可观测性目标至关重要、且在实际运行环境中几乎总是可以低开销获取的指标。如果一个 metric 被标记为 Required，则任何声称符合该语义约定的 instrumentation 都不得省略它。

---

### 2. Recommended（推荐）

**定义：** Instrumentation 在默认情况下 SHOULD 发出该 metric，前提是该 metric 容易获取且可以高效发出。

**规范要求：**

- Instrumentation **SHOULD** emit the metric by default if it's readily available and can be efficiently emitted.
- Instrumentation **MAY** offer a configuration option to disable Recommended metrics.
- 如果由于性能（performance）、安全（security）或隐私（privacy）方面的顾虑，instrumentation 在默认情况下不发出某个 Recommended metric，则在逻辑适用时，instrumentation **SHOULD** allow for opting in to emitting them，遵循 Opt-In 级别的规则。

**说明：** Recommended 是默认的要求级别。标记为 Recommended 的 metric 对于大多数用户场景而言是有价值的，但在某些特定情况下（例如高频率采集带来的性能负担、或涉及敏感信息），instrumentation 可以提供配置项允许用户禁用它们。

---

### 3. Opt-In（需显式启用）

**定义：** Instrumentation SHOULD 仅在用户显式配置后才发出该 metric。

**规范要求：**

- Instrumentation **SHOULD** emit the metric if and only if the user configures the instrumentation to do so.
- 不支持配置（configuration）的 instrumentation **MUST NOT** emit Opt-In metrics.

**适用场景：** Opt-In 级别适用于以下类型的 metric：
- 采集成本特别高昂（particularly expensive to retrieve）的 metric；
- 可能引发安全（security）或隐私（privacy）风险的 metric。

**设计意图：** 这类 metric 应当仅在用户经过充分了解后主动做出决策时才被启用（should therefore only be enabled deliberately by a user making an informed decision）。

---

## 要求级别汇总

| 级别 | 默认发出 | 可配置禁用 | 需显式启用 | 典型适用场景 |
|------|----------|------------|------------|--------------|
| **Required** | MUST | 不允许省略 | 不适用 | 核心可观测性指标，低开销，普遍可用 |
| **Recommended** | SHOULD | MAY 提供禁用选项 | 可回退为 Opt-In | 默认有价值，但可能有性能/隐私顾虑 |
| **Opt-In** | MUST NOT（无配置时） | 不适用 | SHOULD 仅在配置后发出 | 高开销、敏感数据、非必要指标 |

---

## 关键术语说明

本规范中使用的要求级别关键词含义遵循 [RFC 2119](https://www.ietf.org/rfc/rfc2119.txt)：

- **MUST** / **REQUIRED** / **SHALL**：绝对要求，实现者必须遵守。
- **MUST NOT** / **SHALL NOT**：绝对禁止，实现者绝不可违反。
- **SHOULD** / **RECOMMENDED**：强烈建议，在特定情况下可以有合理理由不遵守，但必须完全理解其含义并仔细权衡后再做选择。
- **SHOULD NOT** / **NOT RECOMMENDED**：强烈不建议，同上，特定情况下可有合理理由实施，但需完全理解含义。
- **MAY** / **OPTIONAL**：可选项，实现者可以自行决定是否实现。

---

## 废弃说明与迁移

本页面（`/docs/specs/otel/metrics/metric-requirement-level/` 及 `/docs/specs/semconv/general/metric-requirement-level/`）已被标记为 **Deprecated**。

其功能已被通用的 **Signal Requirement Level** 规范所取代，后者将相同的要求级别框架扩展适用于所有 OpenTelemetry signal 类型，包括：

- Metrics（指标）
- Spans（追踪跨度）
- Log Events（日志事件）
- Entities（实体）

**新规范地址：** https://opentelemetry.io/docs/specs/semconv/general/signal-requirement-level/

新规范中对 **Recommended** 和 **Opt-In** 的定义与本文档一致：

- **Recommended** signal：instrumentation 在启用时 **SHOULD** 默认发出；适用于易于获取、非敏感、对可观测性目标至关重要的数据；可通过配置禁用。
- **Opt-In** signal：仅在用户显式配置后才发出；不支持配置的 instrumentation **MUST NOT** emit `Opt-In` signals；适用于开销大、敏感或非必要、需要用户主动选择的数据。
