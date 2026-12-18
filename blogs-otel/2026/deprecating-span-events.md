# 弃用 Span Events API

> 原文标题：Deprecating Span Events API
> 原文链接：https://opentelemetry.io/blog/2026/deprecating-span-events/
> 发布日期：文中未注明

---

## 核心要点

- 这是一次重大架构简化，目的是消除两个重叠 API 造成的混淆和重复
- 这确保用户可在需要时保持现有行为，同时新代码采用推荐的 Logs API
- 通过 context 关联到活动 span（包含 trace_id、span_id）
- 可在后端显示为 span timeline 上的事件（通过 trace_id/span_id 关联）
- 结果：日志记录自动包含 trace_id 和 span_id 属性，后端可将这些日志显示在对应 span 的时间线上

## 导读

OpenTelemetry 正在弃用 Span Event API。本文解释我们为何做出这一改变、它在高层面上意味着什么，以及你该如何准备。简而言之：（全文分 5 个小节展开。）

---

- 我们希望消除由于存在两种重叠的事件发送方式（span events 和基于日志的事件）而造成的混淆与重复。
- 新代码应将事件写为与当前 span 关联的 logs。
- 旧的“span events”方式将随时间逐步淘汰，但现有数据以及展示 span 上事件的视图将继续工作。

> 💡 **译注**：Span 是 OpenTelemetry 追踪（tracing）中的基本单元，代表一次操作。Span Event 之前是 Span 上记录附加事件的机制；Log-based event 是通过 Logs API 发出、并与当前 span 关联的事件。两者功能重叠，社区决定统一到 log-based event 上。

## 为什么弃用 Span Event API？

如今，OpenTelemetry 提供了两种主要方式来发出与 traces 关联的事件：

- Span events，通过 [Tracing API](https://opentelemetry.io/docs/specs/otel/trace/api) 使用 `Span.AddEvent` 或 `Span.RecordException` 方法创建。
- Log-based events，通过 [Logs API](https://opentelemetry.io/docs/specs/otel/logs/api)（直接或通过桥接到 OpenTelemetry 的日志库）发出，并与活动上下文关联。

对同一概念存在两套相互竞争的 API 有若干缺点：

- **对插桩作者的指导分裂**：库与框架作者必须在两种发出非常相似数据的方式之间选择。不同的选择导致生态系统中用户体验不一致。
- **对用户的概念重复**：运维者必须同时理解 span events 和 log events，它们如何导出，以及后端如何处理它们。
- **演进更慢**：事件模型的改进（例如围绕 schema、属性和向后兼容性）必须在两处分别规范和实现。

OpenTelemetry 社区已逐渐趋同于一个更简洁的心智模型：**事件是带有名称的 logs**，通过 Logs API 发出，通过 context 与 traces 和 metrics 关联，而不是作为 span 上的特殊情况。这一变化意义重大，因为它统一了 OpenTelemetry 表示事件的方式。关于这一方向的更多背景，请参见早前的博客文章 [OpenTelemetry Logging and You](https://opentelemetry.io/blog/2025/opentelemetry-logging-and-you/)。

> 💡 **译注**：Context Propagation（上下文传播）是 OpenTelemetry 的核心机制，指 trace context（包括 trace_id、span_id、采样标志等）在进程内与跨进程间传递的能力。log-based event 通过参与 context 与当前 span 自动关联，从而与 trace 建立联系。

同时，我们认识到 span events 如今仍被广泛使用。许多后端在专门的 trace 视图中展示 span events，一些用户依赖事件与其父 span 在同一 OTLP 导出 payload 中发送。

[OTEP 4430: Span Event API deprecation plan][OTEP] 中的计划旨在平衡这些目标：

- 提供**清晰、一致的指导**：新事件应通过 Logs API 发出。
- **保留依赖 span events 的现有工作流**，通过兼容层实现。

简而言之，我们弃用的是记录 span events 的 **API**，而不是在 span 上查看事件的能力。

## 哪些会变？

弃用聚焦于**新事件如何记录**：

- OTLP 对 log-based events 的支持已稳定，Logs API 能捕获 span events 历史上承载的一切，且具备更丰富的元数据以及更灵活的导出与过滤能力。
- Tracing 规范将弃用 `Span.AddEvent` 和 `Span.RecordException` 等 API，改为发出 log-based events。
- 各语言 API 和 SDK 将让 log-based events 成为一等公民，并提供兼容性选项，在需要时仍可将这些事件呈现为 span events。
- 插桩库和语义约定将在其下一个主版本中逐步从 span events 迁移到 log-based events，同时在此之前保持现有行为稳定。

## 哪些保持不变？

尽管 Span Event API 被弃用，用户体验的若干重要方面被刻意保留：

- **跨信号关联继续以同样方式工作**：log-based events 仍参与 OpenTelemetry context。
- **现有数据仍然有效**：已使用 span events 的数据仍是受支持的 OTLP trace 模型的一部分。

弃用是关于为新事件提供单一推荐方式，而非移除在 span 上查看事件的能力。

## 你该做什么？

首先，我们希望这一过渡是安全的、渐进的，并与你今天依赖的工作流兼容。

根据你的角色，以下是即将到来的变化可能如何影响你以及你能做什么。

### 运维者

如果你主要在仪表盘和分析工具中消费 traces、logs 和 metrics：

- 你不应立即需要更改应用或仪表盘。
- 升级时，你的插桩库可能将异常和其他事件作为 log-based events 而非 span events 发出。请验证事件是否仍出现在你依赖的视图中（例如 span 时间线和事件视图）。

### 应用开发者

如果你维护一个自己插桩的应用：

- 你不应立即需要更改代码。
- 关注插桩库的新版本，因为它们可能开始发出 log-based events。不过，它们可能仍提供选项以继续使用 span events。
- SDK 会提供一种方式将 log-based events 转回 span events。

如果你维护自定义插桩：

- 对新事件和异常，优先使用 Logs API。
- 避免新增对 span event 方法的依赖，尤其是那些已被标记为弃用的方法。

### 可观测性厂商

如果你构建可观测性后端或服务：

- 支持接收 log-based events。
- 确保在用户期望看到 span 事件的现有面向 span 的视图中，log-based events 仍能呈现。

### 插桩作者

如果你编写 OpenTelemetry 插桩：

- 目前保持现有稳定主版本行为兼容。
- 考虑在当前主版本中加入可选机制（如 [`OTEL_SEMCONV_EXCEPTION_SIGNAL_OPT_IN`](https://opentelemetry.io/docs/specs/semconv/exceptions)），在现有 span events 之外同时发出 log-based events。
- 对于下一个主版本，计划按更新后的语义约定将事件和异常迁移到 Logs API，而非新增 span events。

### 语义约定作者

如果你定义或维护 OpenTelemetry 语义约定：

- 将事件记录为 log-based events，为日志记录指定属性和事件名称，而非使用 span events。
- 当演进现有依赖 span events 的约定时，提供清晰的 log-based 等价物指导。

### OpenTelemetry 维护者

如果你维护 OpenTelemetry 语言 API 和 SDK：

- 暴露并稳定 Logs API，使最终用户能方便地发出 log-based events。
- 为弃用 `Span.AddEvent` 和 `Span.RecordException` 等 span event 方法做准备，改为 log-based events，同时在需要处保持兼容性。
- 提供辅助工具或配置，将 log-based events 转回 span events，以服务仍依赖该表示的用户和后端。

## 结语

请在 [community#3312](https://github.com/open-telemetry/community/issues/3312) 分享你的需求和关切。我们特别想了解哪些兼容性方面对你最重要，例如你是否依赖在 trace 视图中直接看到 span 上的事件、依赖事件与其父 span 在同一 OTLP 导出 payload 中、或依赖当前工具链的其他行为。

这里的弃用**并非**移除 span events。它是关于把新事件的推荐方式转向 Logs API。

我们的目标是让 OpenTelemetry 中的事件**更简洁、更一致、更强大**，同时提供向新建议的平滑过渡。

[OTEP]:
  https://github.com/open-telemetry/opentelemetry-specification/blob/fd43145dde7e5192ebc59a20992d98a3e6af5553/oteps/4430-span-event-api-deprecation-plan.md

---

## 总结

**关键结论**

- 这是一次重大架构简化，目的是消除两个重叠 API 造成的混淆和重复
- 这确保用户可在需要时保持现有行为，同时新代码采用推荐的 Logs API
- 通过 context 关联到活动 span（包含 trace_id、span_id）

**行文脉络**

- 为什么弃用 Span Event API？
- 哪些会变？
- 哪些保持不变？
- 你该做什么？
- 结语

*（本段由正文结构与核心要点自动整理。）*
