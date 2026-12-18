# OpenTelemetry 日志与你

> 原文标题：OpenTelemetry Logging and You
> 原文链接：<https://opentelemetry.io/blog/2025/opentelemetry-logging-and-you/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 官方澄清了日志（Logs）和事件（Events）的设计理念
- 日志是通过日志管道发射的任何遥测数据，通过调用 Logs API 创建
- Logs vs Spans：Spans 有持续时间，Events 没有；Spans 有显式层级关系，Events 没有
- Logs vs Metrics：Metrics 是随时间变化的数值序列，Logs 可以转换为 Metrics，但这是下游处理
- 用户有两种使用方式：将现有日志库桥接到 OTel，或使用 Logs API 直接发射事件或日志记录

## 导读

如果你关注 OpenTelemetry 已有一段时间，你可能已经听到了很多关于日志的讨论。[Log bridge](https://opentelemetry.io/docs/specs/otel/glossary/#log-appender--bridge)、 [Logs API](https://opentelemetry.io/docs/specs/otel/logs/api)、[events](https://opentelemetry.io/docs/concepts/glossary/#event)——应有尽有，我们都讨论过。本篇博客旨在讨论 OpenTelemetry 中日志的缘由和当前设计方向。（全文分 4 个小节展开。）

---

如果你关注 OpenTelemetry 已有一段时间，你可能已经听到了很多关于日志的讨论。[Log bridge](https://opentelemetry.io/docs/specs/otel/glossary/#log-appender--bridge)、
[Logs API](https://opentelemetry.io/docs/specs/otel/logs/api)、[events](https://opentelemetry.io/docs/concepts/glossary/#event)——应有尽有，我们都讨论过。本篇博客旨在讨论 OpenTelemetry 中日志的缘由和当前设计方向。

## 定义

让我们先从 OpenTelemetry 如何看待日志的基本定义开始。广义上，日志是通过日志管道输出的任何遥测数据，通过调用 Logs API 创建。我们打算让用户通过两种方式来实现：

- 将 Logs API 用作现有日志框架的 sink（将现有日志发送到 OpenTelemetry）
- 使用 Logs API 输出
  [events](https://opentelemetry.io/docs/concepts/glossary/#event) 或日志记录

无论来源如何，所有通过 Logs API 输出的日志都能参与 OpenTelemetry Context。日志记录与 metric 或 span 共享相同的事务或线程上下文。这是 OpenTelemetry 设计的基础——你所有的遥测信号都可以通过上下文进行关联。

那么，日志和事件的区别是什么？其实相当直接——事件是
[OpenTelemetry 能做出保证的](https://opentelemetry.io/docs/specs/otel/logs/data-model/#events)
日志。事件有一个必填的名称和一个由 schema 定义的结构，类似于今天语义约定的定义方式。虽然 OpenTelemetry 中的所有日志记录都是结构化的，但只有事件具有这种已定义的 schema。我们使用"事件"一词是因为它最清楚地描述了事件是什么——发生的某件事，没有持续时间，并且可以被命名。

**我们相信大多数日志记录应该是事件。**

## 与其他信号有何不同？

日志和 span 常被认为是概念上的孪生体，特别是当你开始讨论事件时。毕竟，一个 span 不就是一个有着特别详细 schema 的事件吗？它们之间的一个关键区别是 **span 有持续时间**。事件没有明确的持续时间；它们可以表示一个真正的瞬时发生，也可以是数分钟、数小时或数天工作的结果。另一个重大区别是 **span 有明确的层级关系**。span 与其他 span 有连接，而一个没有连接的 span 仍然是一个完整的 trace。事件没有这个属性——你无法仅从查看一个事件本身知道它如何与其他事件关联。

日志和 metrics 在概念上的区别更为明显——metric 是跨时间的一系列数值。虽然可以将日志转换为 metrics，但这在遥测本身的定义之后。

从根本上说，OpenTelemetry 建立在所有信号一起解读而非分开解读的概念之上。事件可以被视为其所属 span 的一部分，可以用来表示从异常、安全数据、访问日志到计时信息等一切内容。这不意味着事件本身没有用——例如，前端开发者可能希望为屏幕上的每次点击或触控输出交互事件，而这些事件不属于某个 span——但这确实意味着，如果一个事件在某个 span _期间_ 发生，它可以被认为是该 span 的"一部分"。

> 💡 **译注**：OpenTelemetry 的 Context Propagation（上下文传播）是其核心设计之一——通过 W3C TraceContext 标准，所有信号（traces、metrics、logs、profiles）可以共享同一个上下文。这意味着一条日志记录可以自动关联到产生它的请求的 trace 和 span，实现跨信号关联。

## 我们将如何称呼这些？

如果说过去七年我在 OpenTelemetry 中学到了什么，那就是人们对于事物应该如何命名有着非常强烈的意见——尤其是在日志方面。当涉及日志领域时，我们不可能满足所有人的期望或已有的心理预期。因此，我们将努力使用本篇文章中阐述的术语。

**日志是通过 Logging Provider 发送的任何内容，事件是一种特殊类型的日志。并非所有日志都是事件，但所有事件都是日志。**

语义约定和插桩作者应使用事件。日志应仅限于将现有日志库桥接到 OpenTelemetry，或在无法应用其他可能的信号时使用。更多信息请参阅
[日志规范](https://opentelemetry.io/docs/specs/otel/logs)。

## 有意见？

我们已开设一个
[GitHub issue 来讨论本篇文章](https://github.com/open-telemetry/community/issues/2679)，
欢迎你的反馈。

```
   ┌─────────────────────────────────────────────────────┐
   │              OpenTelemetry 信号类型                   │
   ├──────────┬──────────┬──────────┬──────────────────────┤
   │  Traces  │  Metrics │   Logs   │       Events         │
   │ (有持续时间)│(数值序列) │(通过API输出)│(有 schema 的日志)    │
   │ (有层级) │           │(可关联   │                      │
   │          │           │ context) │                      │
   └──────────┴──────────┴──────────┴──────────────────────┘
         │                                    │
         └──── 共享 Context ──────────────────┘
              (通过 W3C TraceContext 关联)
```

---

## 总结

**关键结论**

- OpenTelemetry 官方澄清了日志（Logs）和事件（Events）的设计理念
- 日志是通过日志管道发射的任何遥测数据，通过调用 Logs API 创建
- Logs vs Spans：Spans 有持续时间，Events 没有；Spans 有显式层级关系，Events 没有

**行文脉络**

- 定义
- 与其他信号有何不同？
- 我们将如何称呼这些？
- 有意见？

*（本段由正文结构与核心要点自动整理。）*
