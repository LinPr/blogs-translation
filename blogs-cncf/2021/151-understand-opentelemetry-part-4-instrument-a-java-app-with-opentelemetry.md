# 理解 OpenTelemetry 第 4 部分：用 OpenTelemetry 为 Java 应用插桩

> 原文标题：Understand OpenTelemetry part 4: Instrument a Java app with OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2021/09/22/understand-opentelemetry-part-4-instrument-a-java-app-with-opentelemetry/
> 发布日期：2021-09-22
> 原文作者：Jack Berg

---

## 核心要点

- OpenTelemetry Java 由 API（`opentelemetry-java`）与 SDK 两部分组成：库和应用的作者用 API 写插桩代码，SDK 提供实现并决定数据如何加工与导出。
- API 默认返回的是 no-op 实现，所有记录的数据会被直接丢弃——不配置 SDK，插桩代码等于没写。
- Java agent（`opentelemetry-java-instrumentation`）通过修改字节码自动采集流行库与框架的遥测，只需少量配置就能拿到大量信息，思路对标 New Relic Java Agent。
- 因为 API 暴露的是静态初始化方法，SDK 必须在应用生命周期中尽早配置，否则插桩会早于 SDK 初始化，落进 no-op 分支。
- Trace 侧要配置六件事：resource、span limits、context propagation、sampling、span processor、exporting；Metric 侧是三件：resource、views、exporting。
- 自动插桩覆盖不到的地方，用 API 手工补自定义插桩，两者混用是常态。

## 导读

这是「理解 OpenTelemetry」系列第四篇，前三篇讲概念与数据源，这一篇开始动手。它把 Java 侧两条插桩路径——手写 API + 配置 SDK、以及直接挂 Java agent——并排讲清楚，并逐项列出 SDK 配置里真正要决策的参数。读完你能判断自己的应用该从哪条路切入，以及为什么「装了 agent 却没数据」往往不是 agent 的问题，而是 SDK 初始化顺序和 no-op 默认值在作怪。

---

本文是 [Understand OpenTelemetry 系列](https://newrelic.com/blog/best-practices/what-is-opentelemetry)的一部分。

[第 1 部分](https://newrelic.com/blog/best-practices/what-is-opentelemetry)概述了 [OpenTelemetry](https://opentelemetry.io/)，并讨论了它为什么是插桩的未来。
[第 2 部分](https://newrelic.com/blog/best-practices/opentelemetry-concepts)探讨了 OpenTelemetry 开源项目的核心组件。
[第 3 部分](https://newrelic.com/blog/best-practices/opentelemetry-data-sources)聚焦于 OpenTelemetry 的主要数据源：traces、metrics 和 logs。

现在你已经对 OpenTelemetry 及其核心概念有了不错的理解，可以动手干活了！在第 4 部分，你可以研究一些用 OpenTelemetry 插桩的可运行 Java 示例应用。

[OpenTelemetry Java](https://opentelemetry.io/docs/java/) 是 OpenTelemetry 在 Java 上的语言实现。和所有语言一样，它有一套应用编程接口（API）和一套软件开发工具包（SDK），两者都可以在 [opentelemetry-java](https://github.com/open-telemetry/opentelemetry-java) 项目里看到。库和应用的作者用 API 来插桩代码，SDK 定义 API 的实现。应用通过配置 SDK 来描述如何处理并导出生成的遥测数据。

此外，OpenTelemetry 还提供了一个 [Java agent（opentelemetry-java-instrumentation）](https://github.com/open-telemetry/opentelemetry-java-instrumentation)，它类似于 [New Relic Java Agent](https://docs.newrelic.com/docs/agents/java-agent/)。当它挂载到应用上时，会修改各种流行库和框架的字节码，以捕获遥测数据。这种更自动化的插桩通常被称为「自动插桩」（auto-instrumentation），它之所以流行，是因为只需一点配置就能拿到大量关于应用的有用信息。在自动插桩覆盖不足或不适合你需求的场景里，你可以用 OpenTelemetry API 手工添加自定义插桩。

本文中，我们会先走一遍如何用 OpenTelemetry Java 项目手工插桩一个应用（配置 API 与 SDK），再看如何用 Java agent 做自动插桩。我们会引用 [newrelic-opentelemetry-examples](https://github.com/newrelic/newrelic-opentelemetry-examples) GitHub 仓库中的示例源码，该仓库包含各种与 OpenTelemetry 和 New Relic 相关的示例。

## OpenTelemetry 示例视频

下面的视频演示了一个简单应用，以及用 OpenTelemetry Java API 和 SDK 添加的一些自定义逻辑。

### 今天就开始

- 阅读 [OpenTelemetry 快速入门指南](https://docs.newrelic.com/docs/integrations/open-source-telemetry-integrations/opentelemetry/opentelemetry-quick-start/)。
- 查看 [New Relic 的 OpenTelemetry 示例](https://github.com/newrelic/newrelic-opentelemetry-examples)。
- 申请 New Relic 的[原生 OTLP 接入端点](https://forms.gle/fa2pWcQxgVQYMggEA)。

## 手动插桩

`sdk-nr-config` 示例演示了如何通过 OpenTelemetry API 手工插桩 Java 应用，并通过 OpenTelemetry SDK 完成配置。构建用 Gradle，因为项目中有多个示例共享代码，所以是一个多项目构建。要看全貌，请细看 `:sdk-nr-config` 模块和根模块中的 `build.gradle` 文件。

根模块的 `build.gradle` 为所有子项目引入了一条指向 [OpenTelemetry BOM（bill of materials）](https://opentelemetry.io/docs/java/#releases)的 platform 依赖。BOM 提供了一种便捷的方式让各个 OpenTelemetry 组件的版本保持同步，从而允许你省略具体依赖的版本号。

### Tracing API

要建立自定义 tracing，先为你正在插桩的库建立一个 tracer。有了 tracer，你就能构建 span，并设置 span context。设置 span context 可以确保在代码路径上后续建立的 span 具有正确的父子关系。

一定要看一眼 Trace Semantic Conventions（Trace 语义约定），确保自定义 tracing 插桩遵循针对相应操作的既有约定。语义约定让 New Relic 这类可观测性平台能以更有意义的方式解释数据，提供更好的使用体验。

概念说明和更多示例见 [OpenTelemetry Java Tracing](https://opentelemetry.io/docs/java/manual_instrumentation/) 文档。

### Metrics API

要建立自定义 metrics，先为你正在插桩的库建立一个 meter。有了 meter，你就能创建各种 instrument。用 instrument 记录数据，并可以选择性地附加 attributes，描述数据被记录时所处上下文的关键维度。

与 trace 一样，也有一组 Metric Semantic Conventions（Metric 语义约定）描述如何为常见操作添加 metrics 插桩。在适用处务必遵循这些约定。

概念说明和更多示例见 [OpenTelemetry Java Metrics](https://opentelemetry.io/docs/java/manual_instrumentation/#metrics-alpha-only) 文档。OpenTelemetry Metrics 仍在推进中，因此这个示例的细节在未来几个月还会变化。

下面的视频演示如何建立 OpenTelemetry 的 tracer 和 meter。

### 配置 OpenTelemetry SDK

默认情况下，OpenTelemetry API 返回的是这些类的 no-op 实现，也就是说所有被记录的数据都会被直接丢弃。配置 OpenTelemetry SDK 之后，数据才能以有用的方式被加工和导出。

注意，OpenTelemetry API 暴露的是用于初始化 tracing 和 metrics 插桩的静态方法。正因如此，你要尽可能早地在应用生命周期里配置好 SDK，否则插桩有可能在 SDK 实现就位之前就完成初始化。

更多信息见 [OpenTelemetry Java SDK 配置](https://opentelemetry.io/docs/java/manual_instrumentation/#tracing-sdk-configuration)文档。

手动插桩的数据会经过下面这条链路：

{{< figure src="/images/posts/cncf/151-understand-opentelemetry-part-4-instrument-a-java-app-with-opentelemetry/01-manual-pipeline.svg" caption="API 只负责在业务代码里产生 span 与指标，SDK 决定聚合与采样策略，最后由 exporter 送出应用。" >}}

下面的视频解释了为什么必须在发送数据之前配置好 Java SDK，并演示具体做法。

#### Trace 配置

为 tracing 配置 OpenTelemetry SDK 时，需要考虑以下内容：

- resource 定义 trace 数据所关联的软件实体。
- span limits 用于对与 span 关联的数据施加限制，包括 attributes、events 和 links 的最大数量。
- context propagation 描述分布式追踪时 trace 状态如何跨应用边界传播。
- sampling 决定在不适合全量追踪时该采集哪些 trace。
- span processor 提供了一种在 span 开始与结束时挂钩并执行任意逻辑的手段。
- exporting 定义 trace 数据如何被导出到应用之外。

#### Metric 配置

为 metrics 配置 OpenTelemetry SDK 时，需要考虑以下内容：

- resource 定义 metric 数据所关联的软件实体。
- views 让你自定义 metric 数据的聚合方式，包括聚合类型（summary、counter、histogram）、聚合时序（cumulative 或 delta）以及保留哪些 attributes。
- exporting 定义 metric 数据如何被导出到应用之外。

因为 OpenTelemetry Metrics 仍在推进中，metrics SDK 配置的细节在未来几个月还会变化。

## 自动插桩

`agent-nr-config` 示例演示如何通过 [OpenTelemetry Java Agent](https://github.com/open-telemetry/opentelemetry-java-instrumentation) 实现自动插桩。支持的库和框架清单见 [Libraries / Frameworks](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/main/docs/supported-libraries.md#libraries--frameworks)。

要使用该 agent，一般走下面的流程：

1. [下载](https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases) agent 的 JAR 文件。
2. 设置环境变量或系统属性，配置 agent 如何使用 OpenTelemetry SDK。
3. 运行应用，在 JVM 的 `-javaagent` 参数里引用 agent jar 的路径。

示例项目通过 Gradle 构建中定义的任务完成这些步骤。你需要改造它们，以适配你自己应用的构建与环境。

两条路径的分工可以这样理解：

{{< figure src="/images/posts/cncf/151-understand-opentelemetry-part-4-instrument-a-java-app-with-opentelemetry/02-manual-vs-auto.svg" caption="自动插桩负责覆盖主流库与框架的调用边界，手动插桩负责补齐业务语义与自定义属性，生产环境通常两者并用。" >}}

下面的视频演示如何用 Java agent 运行 OpenTelemetry。

现在你已经掌握了用自动和手动两种方式为 Java 应用插桩，请留意我们的下一篇博客，你将学到如何在本地搭建一个 collector，并把数据发到后端平台做可视化与分析。

## 后续步骤

- 阅读 [OpenTelemetry 快速入门指南](https://docs.newrelic.com/docs/integrations/open-source-telemetry-integrations/opentelemetry/opentelemetry-quick-start/)。
- 查看 [New Relic 的 OpenTelemetry 示例](https://github.com/newrelic/newrelic-opentelemetry-examples)。
- 注册 [New Relic 免费版](https://newrelic.com/signup?utm_source=cncf&utm_medium=content&utm_campaign=amer-fy22-q2-cncf&utm_content=blog)。
- 申请 New Relic 的[原生 OTLP 接入端点](https://forms.gle/fa2pWcQxgVQYMggEA)。
- 查看系列中的[第 5 部分](https://newrelic.com/blog/best-practices/opentelemetry-collector-visualize)，把 OpenTelemetry 数据发到你的后端平台。

> 💡 **译注**：为什么「API 默认是 no-op」这个设计值得单独记一笔？因为插桩代码通常写在被复用的库或框架里，库里不能假设宿主应用一定会配 SDK——一旦假设，库就没法被没有 OTel 的应用使用。于是 OTel 把 API 做成一个全局注册表：SDK 未安装时，所有 `tracer` / `meter` 调用都落到空实现上，业务代码零成本地安全降级。代价就是初始化顺序变得敏感，SDK 必须抢在第一次取 tracer 之前装配好。

---

## 总结

- **先分清 API 与 SDK 的职责**：API 是插桩时的门面（建 tracer、建 span、加 attribute），SDK 才是实现（采样、加工、导出）。只加依赖不配 SDK，数据就静默丢弃。
- **初始化顺序是第一个坑**：API 的静态初始化方法一旦在 SDK 装配前被调用，拿到的是 no-op 实例，后续所有 span 都不会出现。把 SDK 配置放在 `main` 的最前面是成本最低的保险。
- **自动插桩打底、手动补细节**：agent 能覆盖主流库与框架的调用边界，但业务语义（订单号、租户 ID、关键分支）只能靠 API 手工补，二者不互斥。
- **配置项要按信号分开看**：trace 关注 sampling、context propagation、span limits 与 span processor；metrics 关注 views 的聚合类型与时序（cumulative / delta），两者共用 resource 与 exporter。
- **注意版本阶段**：文中明确说明 Metrics 当时仍是 alpha / 进行中状态，照着旧示例写代码时先核对当前版本，别把当时的 API 形态当成稳定契约。
