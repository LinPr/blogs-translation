# 伙计，我的错误去哪了？OpenTelemetry 如何记录错误

> 原文标题：Dude, where's my error? How OpenTelemetry records errors
> 原文链接：https://opentelemetry.io/blog/2024/otel-errors/
> 发布日期：文中未注明

---

## 核心要点

- 不同编程语言对"错误"和"异常"有不同定义和处理机制（如 Go 无异常、Java/Python 有异常），OpenTelemetry 通过规范统一了跨语言的错误记录方式
- 选择哪种取决于团队习惯、采样策略、后端支持（logs/traces 关联能力）
- 为各语言实现提供蓝图，标准化跨语言行为
- 原则上禁止实现 spec 未覆盖的功能（少数例外：原型设计、语言惯用法）
- 示例：大多数语言实现 RecordException，Go 实现 RecordError（功能相同）
- 查看 Spec Compliance Matrix 了解各语言实现状态

## 导读

![一只困惑的企鹅正在学习错误和异常的知识。图片由 AI 通过 Dalle3 via Bing Copilot 生成](https://opentelemetry.io/blog/2024/otel-errors/penguin-chalkboard.jpg)（全文分 5 个小节展开。）

---

根据你习惯使用的编程语言，你可能会对什么是错误、什么构成异常以及如何处理异常有某些既定观念。例如，Go 没有异常，部分原因是为了不鼓励程序员把太多普通错误标记为异常。另一方面，Java 和 Python 等语言提供了内置的抛出和捕获异常支持。

当不同语言对错误或异常是什么以及如何处理存在分歧时，在用这些语言编写的微服务之间需要标准化遥测和错误报告时，你该用什么？OpenTelemetry 就是我们用来解决以下问题的工具：

- 错误在后端可视化呈现的位置可能不是你以为的地方，样子也可能和你期望的不同。
- Span kind 如何影响错误报告。
- Span 上报的错误与日志上报的错误之间的区别。

## 错误与异常

在深入 OTel 如何处理错误和异常之前，让我们先明确它们是什么以及彼此的区别。虽然这些术语的定义存在差异，但我们在此文中采用以下定义。注意，这**不是**官方 OTel 术语，而是一般行业定义：

**错误（error）** 是程序中阻碍其执行的意外问题。例子包括语法错误（比如缺失分号或缩进错误），以及由逻辑错误导致的运行时错误。

**异常（exception）** 是一种打断程序正常流程的运行时错误。例子包括除以零或访问无效内存地址。

某些语言（如 Python 和 JavaScript）把错误和异常视为同义词；而另一些语言（如 PHP 和 Java）则不这样。理解错误与异常之间的区别对于有效的错误处理至关重要，因为它使你能够采用更细致的策略来处理和恢复应用程序中的故障。

## OTel 中的错误处理

那么 OTel 如何处理不同语言间的这些概念差异呢？这时就要用到[规范](https://opentelemetry.io/docs/specs/otel/)（简称 "spec"）。规范为参与项目各部分的开发者提供了蓝图，并标准化了所有语言的实现。

由于语言 API 和 SDK 是规范的实现，因此有一项一般性规则：不实现规范中未涵盖的内容。这为组织项目贡献提供了指导原则。实际上也有一些例外；例如，某种语言可能作为向规范添加新功能的一部分而进行原型开发，但该功能可能在对应语言添加之前就已发布（通常作为 alpha 或实验性）。

另一个例外是某种语言可能决定偏离规范。虽然通常不建议这样做，但有时确实有强烈的语言特定理由需要采用不同做法。这样，规范允许每种语言尽可能以符合其习惯的方式实现功能。例如，大多数语言都实现了 `RecordException`（例如
[Python](https://opentelemetry-python.readthedocs.io/en/latest/_modules/opentelemetry/sdk/trace.html#Span.record_exception)），而 Go 实现了
[`RecordError`](https://github.com/open-telemetry/opentelemetry-go/blob/61f0e4855c3ab6997d6e1a1e9d3aebc636040240/sdk/trace/span.go?from_branch=main)，两者做的是同一件事。

你可以查看所有语言规范的[合规矩阵](https://github.com/open-telemetry/opentelemetry-specification/blob/af2606810c19c31850738d1fd105b4eca7aa8c98/spec-compliance-matrix.md?from_branch=main)，但最及时的信息还是要查看各语言仓库。现在我们可以开始探讨如何在 OTel 中处理错误，先从如何上报错误开始：

- Span
- 日志

### Span 中的错误

在 OTel 中，span 是分布式链路追踪的基本构建块，表示分布式系统中的单个工作单元。各 span 通过 context 相互关联并与 trace 关联。简单来说，context 是把一组数据粘合成统一 trace 的粘合剂。Context propagation（上下文传播）允许我们跨多个系统传递信息，从而把它们关联起来。Trace 可以通过元数据和 span 事件告诉我们应用的各种信息。

![展示一个 trace 中各 span 的图](https://opentelemetry.io/blog/2024/otel-errors/OTel-spans.png)

> 💡 **译注**：Span 是分布式链路追踪中的一个工作单元；多个 Span 通过 Context Propagation（上下文传播）串联成一条 Trace。SpanContext 是承载追踪上下文的核心数据结构。

### 用元数据增强 span

OTel 允许你以键值对形式的元数据（[attributes](https://opentelemetry.io/docs/concepts/signals/traces/#attributes)）增强 span。通过把相关信息附加到 span 上（例如用户 ID、请求参数或环境变量），你可以更深入地了解错误发生时的情形，并快速定位根因。这种元数据丰富的错误处理方式可以显著减少诊断和解决问题所需的时间和精力，最终提升应用的可靠性和可维护性。

Span 还有一个 [span kind](https://opentelemetry.io/docs/concepts/signals/traces/#span-kind) 字段，提供额外的元数据帮助开发者排查错误。OTel 定义了多种 span kind，每种对错误报告有不同影响：

- **client**：用于发出的同步远程调用（例如发出的 HTTP 请求或 DB 调用）
- **server**：用于接收的同步远程调用（例如进入的 HTTP 请求或远程过程调用）
- **internal**：用于不跨越进程边界的操作（例如插桩一个函数调用）
- **producer**：用于创建一个可能稍后被异步处理的作业（例如把作业插入作业队列）
- **consumer**：用于处理由 producer 创建的作业，可能在 producer span 结束很久之后才开始

Span kind 由所使用的插桩库自动确定。

Span 还可以通过 [span status](https://opentelemetry.io/docs/concepts/signals/traces/#span-status) 进一步增强。默认情况下，span status 标记为 `Unset`，除非另有指定。如果该 span 表示一个错误，你可以将 span status 标记为 `Error`；如果该 span 无错误，则标记为 `Ok`。

### 用 span 事件增强 span

[span 事件](https://opentelemetry.io/docs/concepts/signals/traces/#span-events)是嵌入在 span 中的结构化日志消息。Span 事件通过提供关于 span 的描述性信息来增强 span。[Span 事件也可以有自己的属性](https://opentelemetry.io/docs/languages/ruby/instrumentation/#add-span-events)。

前面我们提到过一个叫 `RecordException` 的方法。根据[规范](https://opentelemetry.io/docs/specs/otel/trace/api/#record-exception)（重点为我们所加）：“为便于记录异常，**如果语言使用异常**，语言应提供 RecordException 方法……该方法的签名由每种语言决定，并可适当重载。”

由于 Go 不支持“传统”意义上的异常概念，它转而支持
[`RecordError`](https://github.com/open-telemetry/opentelemetry-go/blob/61f0e4855c3ab6997d6e1a1e9d3aebc636040240/sdk/trace/span.go?from_branch=main#L445-L467)，两者在习惯用法上基本等价。你必须额外调用一次以把 status 设为 `Error`（如果应该如此），因为它不会自动设置为该值。类似地，`RecordException` 可以在不把 span 状态设为 `Error` 的情况下记录 span 事件，这意味着你可以用它记录关于 span 的任何附加数据。

通过把 span status 与 span exception 发生时自动设置为 `Error` 解耦，你可以支持这样一种用例：存在一个状态为 `Ok` 或 `Unset` 的 exception 事件。这给插桩作者提供了最大的灵活性。

### 日志中的错误

在 OTel 中，日志是由服务或其他组件发出的结构化、带时间戳的消息。最近 OTel 新增了日志支持，给了我们另一种上报错误的方式。传统上日志有不同的严重级别来表示所发消息的类型，例如 `DEBUG`、`INFO`、`WARNING`、`ERROR` 和 `CRITICAL`。

OTel 允许把日志与 trace 关联起来，通过 trace context correlation，一条日志消息可以与 trace 中的某个 span 关联。因此，查找一条级别为 `ERROR` 或 `CRITICAL` 的日志消息，可以通过调出关联的 trace 来获得更多关于错误起因的信息。

要在日志中记录一个错误，必须提供 `exception.type` 或 `exception.message`，同时建议提供 `exception.stacktrace`。更多信息请参见
[Logs 中异常的 Semantic Conventions](https://opentelemetry.io/docs/specs/semconv/exceptions/exceptions-logs/)。

> 💡 **译注**：Semantic Conventions（语义约定，SemConv）是 OTel 对遥测属性名称和取值的标准化约定，保证跨语言、跨系统的数据可互操作。

## 用日志还是 span 来捕获错误？

说了这么多，你可能会问：到底该用哪种信号来捕获错误——span 还是日志？答案是：“视情况而定！”也许你的团队主要用 trace；也许主要用日志。

Span 很适合捕获错误，因为如果操作出错，把 span 标记为错误能让它脱颖而出，从而更容易被发现。另一方面，如果你没有对 trace 进行过滤或尾部采样，且你的系统每分钟产生数千个 span，你可能会错过那些不常发生但仍需处理的错误。

那用 span 事件还是日志呢？同样要看情况。使用 span 事件可能更方便，因为当 span status 被设为 `Error` 时，会自动创建一个包含异常消息（以及其他你想捕获的元数据）的 span 事件。

另一个考虑因素是你的可观测性后端。你的后端是否同时展示日志和 trace？你的日志、span 和 span 事件有多容易被查询或发现？是否支持日志与 trace 的关联？

## 在不同后端中可视化错误

虽然 OTel 提供了系统发出的原始遥测数据，但它不提供数据可视化或解释。这由可观测性后端完成。由于 OTel 是厂商中立的，同一份发出的信息可以被不同后端可视化和解释，而无需重新插桩你的应用。

### Jaeger

让我们看看一个 OTel 错误在
[Jaeger](https://www.jaegertracing.io/) 中是什么样子。这些错误数据由
[这个仓库](https://github.com/avillela/otel-errors-talk) 中的代码生成。以下是服务
[py-otel-server](https://github.com/avillela/otel-errors-talk/blob/6eced0ad6585da19595b1c702fb9232851a9aa59/src/python/server.py?from_branch=main)
的 trace 视图。如下所示，错误 span 显示为红点：

![Jaeger UI 中的 trace 列表](https://opentelemetry.io/blog/2024/otel-errors/jaeger-high-level-view.png)

如果我们下钻并聚焦于错误 span，可以点击 `Logs`（这是 span 事件在 Jaeger 中的表达方式），查看其上捕获的信息：

![Jaeger 中错误 span 的 attributes 及其他元数据](https://opentelemetry.io/blog/2024/otel-errors/jaeger-error.png)

该 span 被明确标记为错误，并包含一个记录了异常的 span 事件。Jaeger 把 span 事件表达为 log，但不展示 span 之外的日志。

### 专有后端

如果你一直在使用专有 agent 监控你的应用，并最近迁移到 OTel，你可能会注意到，与专有 agent 捕获的同一错误相比，OTel 错误在你可观测性后端中的表达方式可能与你期望的不同。这很可能是因为 OTel 对错误建模的方式与厂商以往的建模方式不同。

作为一个宽泛的例子，厂商可能对应用中什么构成一个逻辑工作单元有自己的概念。你可能熟悉 `transaction` 这个术语，它在不同厂商之间含义略有不同。在 OTel 中，这由 trace 表示。你可能已经注意到，随着厂商调整其平台以将 OTLP 作为一等公民数据类型，你的数据可视化体验有所不同。

更具体的例子是，OTel 的 span kind 概念可能会影响 OTel 错误在后端的表达方式。例如，如果你的一个 trace 中有一个异常，位于一个 internal span 上且其状态设为 `Error`，你应该会看到该 trace 被标记为错误，但它可能不会被计入你的整体应用错误率。这是因为厂商可能认为只有入口 span（server span）和 consumer span 上的错误才应计入你的错误率。

如果你的后端支持 trace 和日志关联，你应该能从日志导航到关联的 trace，反之亦然。此外，虽然 Jaeger 把 span 事件可视化为日志，但某些厂商可能把 span 事件合成为一种它自己的数据类型而非日志数据类型，这会影响你查询该数据的方式。

## 结论

我们刚刚探讨了在微服务架构中跨不同编程语言处理错误和异常的挑战，并介绍了 OTel 作为标准化遥测和错误报告的解决方案。OTel 规范作为跨语言标准化错误处理的蓝图，提供了实现指南，同时允许一定程度的灵活性。

你可以通过使用你所用语言的 SDK 的 `RecordException` 或其等价方法在 span 上记录错误，并通过添加自定义属性进一步丰富 span 事件。你也可以通过添加 `exception.type` 或 `exception.message` 在日志上记录错误，并通过添加 `exception.stacktrace` 捕获堆栈跟踪，以获得更多关于发生了什么的信息。

一旦这些数据进入你的可观测性后端，如果你之前使用过其专有监控 agent，你可能会注意到 OTel 插桩的错误可视化方式与 agent 插桩的错误可视化方式存在差异。这主要是因为 OTel 对错误建模的方式与厂商以往的做法不同。

通过利用 OTel 通过日志和 span 记录错误的能力，并用元数据增强它们，你可以更深入地洞察应用行为，更高效地排查问题。你将更好地构建和维护在今天动态且要求严苛的环境中的弹性、可靠、高性能的软件应用。要了解更多，请参见
[Error handling in OpenTelemetry](https://opentelemetry.io/docs/specs/otel/error-handling/)。

_本文的一个版本[最初发布](https://newrelic.com/blog/how-to-relic/dude-wheres-my-error)在 New Relic 博客上。_

---

## 总结

**关键结论**

- 不同编程语言对"错误"和"异常"有不同定义和处理机制（如 Go 无异常、Java/Python 有异常），OpenTelemetry 通过规范统一了跨语言的错误记录方式
- 选择哪种取决于团队习惯、采样策略、后端支持（logs/traces 关联能力）
- 为各语言实现提供蓝图，标准化跨语言行为

**行文脉络**

- 错误与异常
- OTel 中的错误处理
- 用日志还是 span 来捕获错误？
- 在不同后端中可视化错误
- 结论

*（本段由正文结构与核心要点自动整理。）*
