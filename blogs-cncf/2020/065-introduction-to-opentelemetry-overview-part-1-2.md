# OpenTelemetry 入门（概览·上篇）

> 原文标题：Introduction to OpenTelemetry (Overview Part 1/2)
> 原文链接：https://www.cncf.io/blog/2020/05/11/introduction-to-opentelemetry-overview-part-1-2/
> 发布日期：2020-05-11
> 原文作者：Ran Ribenzaft（Epsagon 联合创始人兼 CEO，原文发布于 Epsagon blog）

---

## 核心要点

- OpenTelemetry 是 OpenCensus 与 OpenTracing 两个项目**合并**的产物，由 CNCF 托管，目标是让「插桩」与「数据导出」彻底解耦，从而消除 vendor lock-in。
- 生态分五层：Standards/Specification → API（含 no-op 实现，便于单测）→ SDK（API 的具体可执行实现）→ Exporters → Collector。
- 关键抽象变化：OpenTracing 的 `tag` 演化为更通用的 annotation；`span.kind` 这种只靠约定的字段，在 OTel 里被提升为 API 级的 `SpanKind` 属性。
- 异步事件在 OTel 里是一等公民，通过 Links API 建模因果关系，取代 OpenTracing 的 `ChildOf` / `FollowsFrom` 二元区分。
- Auto-instrumentation 靠动态 patch 常见库（HTTP client/server、Web 框架、数据库客户端）来传播 trace context，对 node.js 这类长期缺少 thread-local storage 的语言尤其关键。
- Collector 用厂商无关的协议把「采集」与「导出/转换」分开，换后端时**不需要改代码**。

## 导读

这篇回答的是「OpenTelemetry 到底是什么、为什么在 OpenCensus 和 OpenTracing 之后还需要第三个项目」。作者按组件逐层拆解：先讲标准与 API 的分工，再讲 SDK 如何把 exporter、metrics、tracing、auto-instrumentation 粘在一起，最后讲 Collector 为什么是这一代最重要的新东西。文中还解释了三个具体的设计取舍——为什么 tag 要变成 annotation、为什么 `SpanKind` 要进 API、为什么异步事件需要 Links API。读完你能画出 OTel 的整体分层，也能判断自己选用的语言当前支持到什么程度（这是 2020 年的状态，各语言的成熟度当时差异很大）。

---

OpenTelemetry 是一个令人兴奋的新可观测性生态，背后站着一批领先的监控公司。它是 CNCF 支持的、与厂商无关的可观测性方案，代表着开放可观测性在 OpenCensus 与 OpenTracing 之后的**第三次演进**。OpenTelemetry 同时提供 tracing 与 metrics 的 API，为多种编程语言提供丰富的自动插桩能力与 SDK，目标是支持与厂商无关的插桩——借助它的 [OpenTelemetry collector](https://github.com/open-telemetry/opentelemetry-collector/blob/master/README.md)，你可以避免被单一厂商锁定。

本文提供 OpenTelemetry 及其主要组件的技术概览：metrics、tracing、SDK，以及 collector agent。文章解释为什么需要一种新的遥测（telemetry）思路，讨论它当前的状态与支持的语言，并说明它某些实现细节背后的理由。最后，我们也会谈到上手 OpenTelemetry 时需要注意的一些事项。

下图是本文要讲的整体分层，从标准往下逐层落到可执行代码：

```
┌─────────────────────────────────────────────────────────────┐
│ Standards / Specification   跨语言的行为约定，不含代码        │
├─────────────────────────────────────────────────────────────┤
│ API                         语言相关类型 + no-op 实现        │
├─────────────────────────────────────────────────────────────┤
│ SDK                         API 的具体可执行实现             │
│   ├── Metrics  ├── Tracing  ├── Auto-Instrumentation        │
│   └── Exporters（把数据转成目标协议/厂商格式）                │
├─────────────────────────────────────────────────────────────┤
│ Collector                   接收 → 处理 → 导出，厂商无关      │
└─────────────────────────────────────────────────────────────┘
        应用只插桩一次 ──────────────▶ 后端可随时替换
```

每一层都只依赖它上面那一层的约定，所以「换后端」只需改最下面的配置，不必回头动业务代码。

## 什么是 OpenTelemetry？

OpenTelemetry 是一组标准、库、SDK 与 agent，提供完整的应用级可观测性。它沿用 OpenCensus 与 OpenTracing 那套基于标准的做法，通过解耦「应用插桩」与「数据导出」来避免 vendor lock-in。OpenTelemetry 庞大的生态由以下部分组成：

- 标准 / 规范（Standards/Specifications）
- API
- SDK——API 的具体实现
  - Metrics
  - Tracing
  - Auto-Instrumentation
  - Exporters
- [Collector](https://github.com/open-telemetry/opentelemetry-collector)

### 标准与规范

OpenTelemetry 在实现上采用基于标准的路线。对 OpenTelemetry 来说，对标准的重视尤其重要，因为它要求 tracing 能跨语言互操作。许多语言自带可用于实现的类型定义（例如接口），这些定义可以用来构建可复用的组件。

### API：语言相关的类型与接口

每种语言都通过自己的 API 来实现[规范](https://github.com/open-telemetry/opentelemetry-specification)。API 包含语言相关的类型与接口定义——抽象类、类型和接口，供具体的语言实现去消费。它们也包含 no-op（空操作）实现，以便本地测试，并提供单元测试的工具。API 的定义位于各语言的实现里。正如 [OpenTelemetry Python Client](https://github.com/open-telemetry/opentelemetry-python) 所述：

> 「opentelemetry-api 包包含抽象类与 no-op 实现，它们按照[规范](https://github.com/open-telemetry/opentelemetry-specification)构成 OpenTelemetry API。」

在 OpenTelemetry Javascript Client 里可以看到类似的定义：

> 「这个包提供与 OpenTelemetry API 交互所需的一切，包括所有 TypeScript 接口、枚举和 no-op 实现。它既可用于服务端，也可用于浏览器。」

> 💡 **译注**：为什么 API 包里一定要有 no-op 实现？因为插桩代码要能「永远被调用」而「不一定有后端在收」。库作者在代码里调用 `tracer.startSpan(...)`，如果用户根本没装 SDK，no-op 实现会让调用直接返回一个空 Span，既不抛错也几乎零开销。这让「是否启用可观测性」变成部署期决定，而不是编译期决定——库不需要为了可测试性引入依赖注入，用户也不需要为了跑单测去 mock 一整套遥测栈。

### SDK：规范的可导出实现

SDK 是把 exporter 与 API 粘起来的那层胶水。SDK 是 API 的具体、可执行的实现。本节剩余部分将逐一探讨 OpenTelemetry 的主要组件：exporters、metrics、tracing、auto-instrumentation 与 collector。

#### Exporters

Exporter 让你能把数据从应用中取出，并转换成特定插桩协议与厂商的格式。这里的 exporter 概念与 OpenCensus、OpenTracing 中的一致。因此，你可以用 OpenTelemetry 给应用做插桩，然后配置一个 exporter 来决定 OpenTelemetry 数据被发往哪里。这就把插桩与任何特定厂商或协议解耦，避免了 vendor lock-in。

#### Metrics

如果你已经用过 OpenCensus，应该对 [metrics](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/trace/api.md) 非常熟悉了。在 OpenTelemetry 中，把 measure（实际发生的 metric 事件）与 exporter 组合起来的原语叫做 [Meter](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/trace/api.md)。metric 原语被设计得足够通用，以覆盖各式各样的 metric 事件。

#### Tracing

OpenTelemetry 中的 tracing 与 OpenTracing 中的非常相似。OpenTelemetry 引入了 TracerProvider 的概念，它可以以单例模式建模全局 tracer 实例，类似于 OpenTracing 的 global tracer。OpenTelemetry 还引入了额外的抽象，例如 SpanProcessors——exporter 正是通过它挂到 OpenTelemetry 的 API 调用上的。

#### Auto-Instrumentation

Auto-instrumentation 指的是为追踪的目的，动态地给语言相关的库做插桩的能力。为追踪给库做插桩，需要在所有调用点传播 trace context。要改代码来传播它，在遗留项目与大型项目里都很困难，在某些语言里更是极其困难——比如 node.js 历史上就缺少 [thread-local storage](https://en.wikipedia.org/wiki/Thread-local_storage)。Auto-instrumentation 会自动 patch 常见库（例如 HTTP 客户端/服务端、Web 框架、数据库客户端），自动把追踪加进去。

Epsagon 也在把自己的语言相关自动插桩框架并入 Python、Ruby、Java、Go、Node.js、PHP 与 .NET，这大幅缩短了给追踪做插桩所需的时间。

#### Collectors

OpenTelemetry 最大的新特性之一是 agent 的概念。Agent 是独立的守护进程，用来采集 metrics。为了支撑 agent，OpenTelemetry 创造了它那套厂商无关的协议：[collectors](https://github.com/open-telemetry/opentelemetry-collector)。这些组件把[遥测的采集与导出/转换解耦](https://github.com/open-telemetry/opentelemetry-collector/blob/master/docs/design.md)。OpenTelemetry 还随 collector 一起提供了一套新的、厂商无关的协议。尽管该协议仍处于早期阶段，但目标是进一步把可观测性插桩与具体厂商解耦。

下图示意 Collector 在链路中的位置与作用：

```
  应用进程                     Collector                    后端
 ┌────────────┐   OTLP     ┌────────────────────┐  OTLP   ┌──────────┐
 │ SDK        │            │ receiver           │         │ Jaeger   │
 │ ├ tracer   │ ─────────▶ │   ↓                │ ──────▶ │ Tempo    │
 │ ├ meter    │            │ processor（批/采样）│         │ Prometheus│
 │ └ exporter │            │   ↓                │         │ 其他厂商 │
 └────────────┘            │ exporter           │         └──────────┘
                           └────────────────────┘
        插桩只写一次                    换后端只改这一段
```

Collector 把「数据从哪来」和「数据到哪去」拆成两段配置，因此应用侧的 exporter 可以始终指向本地 Collector，而下游后端的变更全部收敛在 Collector 里。

## 为什么要 OpenTelemetry？

以下是 CNCF 推动这个项目的一些理由。

### 标准的演进

出现这些新组件与抽象，一个原因是标准的演进。OpenCensus [始于 Google](https://opencensus.io/#who-is-behind-it)，它的策略体现为一个为贴合 Google 自家 tracing 实现而定制的 tracing 实现。随后 OpenTracing 是 OpenCensus 的演进，采用基于标准的路线来实现 tracing。两个项目都继承了「exporter」的概念，并把插桩与导出解耦。OpenTelemetry 是这两个框架的合并。一旦 OpenTelemetry 稳定，就不应该再有使用多个框架的需要；但在它稳定之前，[同时考虑 OpenCensus 和 OpenTracing](https://epsagon.com/blog/distributed-tracing-the-right-framework-and-getting-started/) 仍然很重要。

### 多厂商支持

OpenTelemetry 的核心，是把语言插桩代码与厂商解耦。有了 OpenTelemetry，应用只需插桩一次，与后端提供方无关。这让企业可以[按自己的需要挑选最合适的提供方](https://epsagon.com/blog/zipkin-or-jaeger-the-best-open-source-tools-for-distributed-tracing/)，甚至可以只做极小的代码改动就更换提供方。而如果用的是 OpenTelemetry Collector，则**完全不需要**改代码。

### 更通用的 API

OpenTelemetry 还演进了 OpenTracing 与 OpenCensus 的若干 API，引入了新的概念与抽象。举例来说，OpenTracing 有 span「tag」的概念，这是一种给单个 span 附加键值数据的方式。[选择 tag 的最佳实践没有变](https://epsagon.com/blog/tagging-traces-in-distributed-applications/)，但 tag 这个概念被替换成了「annotation」——一种更通用的「tag」形式。OpenTelemetry 为好几个不同的组件引入了更通用的抽象。

此外，它把过去只是约定的概念编码进了 OpenTelemetry API，比如 OpenTracing 的语义约定（semantic conventions）。在 OpenTracing 中，[span.kind](https://github.com/opentracing/specification/blob/master/semantic_conventions.md) 这个 tag 只是一种约定，API 并不强制，但它在某些 tracing 提供方那里具有重要意义（OpenCensus 规定了 SpanKind）。OpenTelemetry 把这个概念从 OpenCensus 拉进 API，使 [SpanKind](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/trace/api.md) 成为 span 的一个属性。原文此处配有示意图，展示在 OpenTelemetry 中显式指定 kind 的样子。

> 💡 **译注**：为什么「把约定变成 API 里的强类型属性」值得单独拿出来讲？因为约定只能靠文档传播，写了 `span.kind=server` 和写 `span.kind=server `（多一个空格）、或写成 `spanKind`，在对端看来是完全不同的东西，而且没人会在编译期报错。一旦它成为 span 的字段，拼错就是类型错误；跨语言 SDK 也能保证同一语义落到同一位置。这直接决定了 tracing 数据能否在不同厂商后端之间无损互认——而这正是 OTel 想解决的问题。

### 异步事件

OpenTelemetry 通过它的 [Links API](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/trace/api.md) 把[异步事件](https://github.com/open-telemetry/opentelemetry-specification/blob/master/specification/trace/api.md)当作一等公民对待。在 [OpenTracing 里，有两条路径](https://epsagon.com/blog/distributed-tracing-in-asynchronous-applications/)来[建模 span 之间的因果关系](https://github.com/opentracing/specification/blob/master/specification.md#references-between-spans)。这个关系在创建 span 的 `Tracer.StartSpan()` 调用时指定：

- `ChildOf`：父 span 依赖新 span 的结果。
- `FollowsFrom`：父 span 不依赖新 span 的结果。

OpenTelemetry 通过 Links API 显式地建立因果关系，从而抹掉了这个区分。下面的例子展示了创建[新 span 并指定 links](https://github.com/open-telemetry/opentelemetry-go/blob/a485d0ec64a48f6b7d5344790ba6c4b85f154e8e/sdk/trace/trace_test.go) 的 Golang API。

## 支持的语言

OpenTelemetry 支持所有主流编程语言。关于各项目状态的详细信息，可以在 [OpenTelemetry 网站](https://opentelemetry.io/project-status/)以及各语言的 GitHub 页面上查到。

进展很快，所以要经常回来看看。今天还缺的功能，很可能几天或几周内就被实现了。

## 上手 OpenTelemetry

由于这仍是一个年轻的项目，上手之前你需要做一些背景调研。比较好的做法是：

- 查看 OpenTelemetry 的语言版本。
- 查看目标语言的功能支持情况。
- 查看目标语言可用的 exporters。

做完这些之后，你应该到所选语言的 GitHub 仓库里去看例子。

## 结论

OpenTelemetry 具备成为一站式可观测性方案所需的全部组件：

- 标准优先的路线
- 语言相关的 SDK
- Metrics
- Traces
- Collectors
- Auto-instrumentation

OpenTelemetry 的目标是体现可观测性三大支柱中的两个：metrics 与 tracing。但在切换之前，务必确认它支持你要用的语言——因为每种语言处于不同的实现阶段，某些功能未必在所有语言上都可用。OpenTelemetry 在过去六个月里取得了显著进展，并且仍在继续。如果你打算落地，它还同时提供了对 OpenCensus 与 OpenTracing 的向后兼容，降低了上手时的摩擦。

## 总结

- **分层是这套设计的全部要害。** 标准 → API → SDK → Exporter → Collector，每一层只依赖上一层，所以「换后端」这件事被压缩成了配置变更，而不是代码重构。
- **API 与 SDK 分离的真正收益是可测试性与可弃用性。** API 里的 no-op 实现让插桩代码在没装 SDK 时依然安全，这让库作者可以无条件插桩。
- **抽象在收敛，粒度在变粗。** tag → annotation、`span.kind` 约定 → `SpanKind` 属性、`ChildOf`/`FollowsFrom` → Links，方向都是「把隐式约定变成显式类型」。
- **Auto-instrumentation 是采用率的关键。** 手写 context 传播在遗留项目和大型代码库上成本极高，动态 patch 常见库是唯一现实路径。
- **注意适用边界：这是 2020 年的状态。** 当时各语言成熟度差异很大、Collector 协议仍处早期；文中的「支持所有主流语言」不等于「各语言功能对齐」。
- **容易踩的坑**：以为「装了 SDK 就有数据」——还得配 exporter 且后端可达；以为「Collector 只是转发」——它同时承担批处理、采样、转换，配置错了比不装更难排查。
