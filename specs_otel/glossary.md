# 规范术语表

> 原文: https://opentelemetry.io/docs/specs/otel/glossary/

## 用户角色

**Application Owner（应用所有者）** — 维护应用程序或服务的人员；负责配置和管理 OpenTelemetry SDK 的生命周期。

**Library Author（库作者）** — 维护被许多应用程序依赖的共享库的人员，这些库是 OpenTelemetry 插桩的目标对象。

**Instrumentation Author（插桩作者）** — 维护针对 OTel API 编写的 OpenTelemetry 插桩的人员。可能在应用程序代码、共享库或插桩库中工作。

**Plugin Author（插件作者）** — 维护针对 SDK 插件接口编写的 OpenTelemetry SDK 插件的人员。

---

## 通用术语

**Signals（信号）** — 遥测数据的类别。例如：metrics（指标）、logs（日志）、traces（追踪）、profiles（性能剖析）、baggage（行李）。每个信号都是"一组连贯的、独立的功能集合"，具有自己的生命周期和稳定性级别。

**Packages（包）** — 表示单个可导入依赖项的一组代码。在某些语言中可能映射为"模块"。

**ABI Compatibility（ABI 兼容性）** — ABI 定义了软件组件在机器码级别的交互方式（例如，应用程序可执行文件 ↔ 共享库二进制文件）。ABI 兼容性意味着新编译的库版本可以链接到现有的可执行文件而无需重新编译。主要与编译为机器码的语言相关。

**In-band Data（带内数据）** — 在分布式系统组件之间作为业务消息的一部分传递的数据（例如，HTTP 头中的追踪上下文或 baggage）。用于关联；本身不包含遥测数据。

**Out-of-band Data（带外数据）** — 遥测数据本身："通过专用消息从应用程序传输，通常由后台例程异步传输。"发送到后端的 metrics、logs 和 traces 都是带外数据。

**Manual Instrumentation（手动插桩）** — 直接针对 OTel API（Tracing API、Metrics API 等）编写代码，从最终用户代码或共享框架收集遥测数据。

**Automatic Instrumentation（自动插桩）** — 在不修改应用程序源代码的情况下收集遥测数据。技术因语言而异：编译时/运行时代码操作、monkey patching、eBPF 程序。同义词：*Auto-instrumentation*。

**Natively Instrumented（原生插桩）** — 直接使用 OTel API 进行内置插桩的库或应用程序，使被插桩库和插桩库合二为一。即使插件由同一作者编写，需要单独插桩插件的库也不是原生插桩的。

**Telemetry SDK（遥测 SDK）** — 实现 OpenTelemetry API 的库。

**Constructors（构造器）** — 应用所有者用于初始化和配置 OTel SDK 和 contrib 包的公共代码。例如：配置对象、环境变量、构建器。

**SDK Plugins（SDK 插件）** — 扩展 OTel SDK 的库。插件接口示例：`SpanProcessor`、`Exporter`、`Sampler`。

**Exporter Library（导出器库）** — 实现 `Exporter` 接口的 SDK 插件；将遥测数据发送给消费者。

**Instrumented Library（被插桩库）** — 为其收集遥测信号（traces、metrics、logs）的库。OTel API 调用可能由库本身或单独的插桩库进行。示例：`org.mongodb.client`。

**Instrumentation Library（插桩库）** — 为给定的被插桩库提供插桩的库。如果插桩是内置的,可能是同一个库。同义词：*Instrumenting Library*。示例：`io.opentelemetry.contrib.mongodb`。

**Tracer / Meter / Logger Name（Tracer / Meter / Logger 名称）** — 创建 `Tracer`、`Meter` 或 `Logger` 时提供的 `name` 和可选的 `version` 参数。名称/版本对标识 **Instrumentation Scope**（例如，插桩库或应用程序范围的其他单元）。

**Execution Unit（执行单元）** — 多任务上下文中最小顺序代码执行单元的总称。例如：threads（线程）、coroutines（协程）、fibers（纤程）。

---

## Logs（日志）

**Log Record（日志记录）** — 事件的记录，通常包括时间戳和描述性数据。同义词：*Log Entry*。

**Log（日志）** — 有时指 Log Records 的集合；有时指单个记录。谨慎使用；在可能产生歧义时添加限定词。

**Embedded Log（嵌入式日志）** — 嵌入在 Span 对象的 Events 列表中的 Log Records。

**Standalone Log（独立日志）** — 未嵌入在 Span 中的 Log Records；记录在其他地方。

**Log Attributes（日志属性）** — Log Record 中包含的键值对。

**Structured Logs（结构化日志）** — 具有明确定义结构的格式的日志，用于区分元素（时间戳、属性等）。RFC 5424（Syslog）是一个示例。

**Flat File Logs（平面文件日志）** — 文本文件中的日志，通常每条记录一行（也可能是多行）。对于结构化格式的文本文件（例如 JSON）是否符合条件，业界没有共识；在区分重要时请明确说明。

**Log Appender / Bridge（日志追加器 / 桥接器）** — 通过 Log API 将现有日志库的日志桥接到 OpenTelemetry 的组件。"Log bridge" 和 "log appender" 可互换使用；后者反映了日志领域的常见术语。

---

## Profiles（性能剖析）

**Profiles（性能剖析信号）** — 用于性能剖析数据的 OpenTelemetry 信号。

**Profile（剖析数据）** — 持有 OpenTelemetry 插桩范围的一个或多个 samples（带有相关元数据的堆栈跟踪）。

**Profiling（剖析）** — 收集通过 profiles 信号报告的数据的过程。