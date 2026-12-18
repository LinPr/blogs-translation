# OpenTelemetry Profiles 进入公开 Alpha 阶段

> 原文标题：OpenTelemetry Profiles Enters Public Alpha
> 原文链接：https://opentelemetry.io/blog/2026/profiles-alpha/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Profiles 信号正式进入 Public Alpha 阶段，成为继 traces、metrics、logs 之后的第四个官方信号类型
- 该信号旨在建立生产环境持续性能剖析的行业标准，统一历史上碎片化的 profiling 格式（如 JFR、pprof）
- Profiles 格式设计平衡了多种需求：支持采样和追踪模式、原生和解释型运行时、数据传输效率与可读性

## 导读

自 OpenTelemetry 首次[介绍](https://opentelemetry.io/blog/2024/profiling/) Profiles 以来，构建一个与 traces、metrics、logs 并列的统一行业持续生产性能剖析（continuous production profiling）标准的势头不断增强。今天，Profiling SIG 很高兴地宣布，Profiles 信号已正式进入[公开 Alpha](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.55.0/oteps/0232-maturity-of-otel.md#alpha) 阶段，我们已准备好接受更广泛的社区使用与反馈。（全文分 7 个小节展开。）

---

> 💡 **译注**：Profiles（性能剖析信号）是 OpenTelemetry 继 traces、metrics、logs 之后引入的第四类遥测信号，用于持续捕获程序运行时的调用栈信息（如 CPU 热点、内存分配、锁等待等），以便在生产环境中定位性能瓶颈。Profiling SIG 是负责该信号标准制定与实现的工作组。

## 面向所有人的生产级性能剖析

在生产环境中持续捕获低开销的性能剖析，是一项[已有数十年历史](https://www.waldspurger.org/carl/papers/dcpi-sosp97.pdf)的技术。它有助于排查生产事故、通过让软件更快来改善用户体验，并通过让同样的工作消耗更少资源来降低计算成本。长期以来，尽管 JFR、pprof 等格式很流行，但行业一直缺乏一个通用的持续剖析框架与协议。

借助 OpenTelemetry Profiles，我们正在引入一个面向生产剖析的行业级标准，具备真正的厂商中立性，并得到社区与生态系统的支持。要让这一切成为现实，涉及几个关键部分：

- 创建一个统一的数据[表示](https://github.com/open-telemetry/opentelemetry-proto/blob/v1.10.0/opentelemetry/proto/profiles/v1development/profiles.proto)，用于性能剖析数据，并与 pprof 等现有格式兼容。
- 引入一个新颖的、基于 eBPF 的参考剖析器[实现](https://github.com/open-telemetry/opentelemetry-ebpf-profiler)。
- 让 Profiles 成为 OpenTelemetry 生态系统的有机组成部分，例如与 OTel Collector 集成。

以上各项在 Alpha 版本中都已得到大幅改进，下面我们来看看我们做的工作！

## 标准化数据表示

创建一个统一的剖析格式是一项重大挑战，因为它必须作为行业标准服务于多样化的环境。工作组需要协调众多需求：采样与追踪、原生运行时与解释型运行时、网络/内存大小效率与数据可读性之间的权衡，以及其他类似方面。

最终形成的 Profiles Alpha [格式](https://github.com/open-telemetry/opentelemetry-proto/blob/v1.10.0/opentelemetry/proto/profiles/v1development/profiles.proto)提供了一套平衡的特性集，可高效捕获剖析数据：

- 调用栈表示经过去重，每个唯一调用栈只存储一次，从而能高效编码多样化的剖析数据。
- 其他常见实体的字典表（dictionary tables）也支持高效的数据归一化。
- 虽然主要聚焦于编码聚合数据，但该格式也允许捕获带时间戳的事件数据，以支持记录单独的（即使是经过采样的）off-CPU 事件等用例。

> 💡 **译注**：off-CPU 事件指线程因等待（如 I/O、锁、定时器）而离开 CPU 的时刻。与 on-CPU 剖析（关注线程在 CPU 上执行什么）互补，off-CPU 剖析用于定位线程“卡”在哪里。

- 资源属性（Resource attributes）允许用额外信息扩充数据模型。字符串字典支持高效的（[网络体积小 40%](https://github.com/open-telemetry/sig-profiling/blob/ec8a031b86205e905a1211e162f6f7691a6ff5d2/otlp-bench/reports/2025-11-27-gh733-resource-attr-dict/README.md?from_branch=main)）将剖析数据关联到发出对应 logs、metrics 或 traces 的同一 [resource](https://opentelemetry.io/docs/concepts/resources/)。

> 💡 **译注**：Resource 是 OpenTelemetry 数据模型中描述遥测数据来源实体的概念，例如一个服务实例、一个 Kubernetes Pod 或一台主机。把剖析数据关联到 resource，就能把 profile 与同一来源的 traces/metrics/logs 联系起来。

- 剖析样本还可以进一步通过 Tracing 的 `trace_id` / `span_id` 属性关联，实现数据的跨信号关联。
- [语义约定（Semantic Conventions）](https://github.com/open-telemetry/semantic-conventions)为最常见的剖析专用属性提供了定义。

> 💡 **译注**：SemConv（语义约定）是 OpenTelemetry 对属性命名与取值的标准化规范，确保不同语言、不同厂商对同一概念使用一致的属性名，便于跨工具互操作。

OTLP Profiles 最初受 pprof 格式启发，并与 `pprof` 维护者协作开发，现已演进为一个独立标准，能够满足 OpenTelemetry 生态系统的广泛需求。原始 pprof 格式的数据可以无损地双向转换为 OTLP Profiles。为此，现已包含一个新的原生[转换器](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/cc10682103a84a8d7700d6e64c469d7a1469af49/pkg/translator/pprof?from_branch=main)，以确保无缝互操作。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OpenTelemetry 的标准数据传输协议，用于在 SDK、Collector 与后端之间传输 traces、metrics、logs、profiles 等信号。

为保证数据质量与易于采用，我们还发布了一款[一致性检查工具](https://github.com/open-telemetry/sig-profiling/tree/3ee8c0d4f303285cb72e0b3b934f8b20b209edaa/profcheck?from_branch=main)，用于校验导出的剖析数据是否符合 OpenTelemetry Profiles 的技术规范与语义约定。

## 借助 eBPF 剖析代理实现零摩擦洞察

Elastic 将其 [eBPF 剖析代理](https://github.com/open-telemetry/opentelemetry-ebpf-profiler)[捐赠](https://opentelemetry.io/blog/2024/elastic-contributes-continuous-profiling-agent/)给 OpenTelemetry，并与 OTel Collector 集成后，每位 OpenTelemetry 用户都能在 Linux 上获得低开销、全系统级的持续剖析能力，支持最广泛使用的语言运行时，且无需任何额外插桩。

> 💡 **译注**：eBPF（extended Berkeley Packet Filter）是 Linux 内核的可编程虚拟机，允许在不修改应用代码、甚至不重启应用的前提下，在内核态采集系统级事件。基于 eBPF 的剖析器可同时观测多种语言运行时，开销极低。

Alpha 版本带来了若干重要改进：

- eBPF 代理现在可作为 OpenTelemetry Collector 的 receiver 运行，复用 OpenTelemetry 既有的 metrics 和 K8s 元数据处理管道，并作为官方 [collector 发行版](https://github.com/open-telemetry/opentelemetry-collector-releases/tree/4c40558ecfad1e7ae8b535013ef3cd14ae763ff9/distributions/otelcol-ebpf-profiler?from_branch=main)发布。

> 💡 **译注**：Receiver、Processor、Exporter 是 OpenTelemetry Collector 管道的三大组件类型：receiver 负责接收数据，processor 负责处理，exporter 负责导出到后端。eBPF 代理作为 receiver，意味着它能把内核采集到的剖析数据直接送入 Collector 管道处理。

- Go 可执行文件的在目标符号化（on-target symbolization）

> 💡 **译注**：符号化（symbolization）是把剖析样本中的内存地址映射回函数名、源文件等可读符号的过程。

- 支持 Node.js V8 的 ARM64
- 初步支持 BEAM（Erlang/Elixir）
- 支持 .NET 9 与 10
- 修复并改进 Ruby 的栈回退（unwinding）与符号化

## Profiles 在 OTel 生态中的位置

OpenTelemetry 是一个由多个协同部分组成的整体生态系统。像 Profiles 这样的新信号能够无处不在地集成至关重要，这样所有信号才能相互受益。Alpha 版本在 OTel 世界的多个维度上带来了多项改进。

Profiles 横向集成的若干典型案例包括：

- OTel Collector 现支持以特定格式接收 Profiles 数据，或用基础设施信息补充剖析数据。
  - [pprof receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/cb1f1bb54ee849b4c569eb8f6a950c0f9c7c6d43/receiver/pprofreceiver?from_branch=main) 可接收 pprof 格式文件的剖析数据。
  - [k8sattributesprocessor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/cc10682103a84a8d7700d6e64c469d7a1469af49/processor/k8sattributesprocessor?from_branch=main) 可用 Kubernetes 元数据补充剖析数据。
  - [OTTL](https://opentelemetry.io/docs/collector/transforming-telemetry/) 支持可构建自定义规则来转换或过滤剖析数据。

> 💡 **译注**：OTTL（OpenTelemetry Transformation Language）是 Collector 中用于在管道内对遥测数据进行条件判断、修改、过滤的领域专用语言。

- OTLP Resource 模型已更新，以支持高效的信息共享，包括更新 Collector 以透明地为 Profiles 信号启用该优化。

## 如何开始

要了解更多关于 OpenTelemetry Profiles 的信息，可以访问 OpenTelemetry [文档](https://opentelemetry.io/docs/)中的 [profiles 概念](https://opentelemetry.io/docs/concepts/signals/profiles)页面。

开始实际部署的最简单方式，是将 OpenTelemetry [eBPF profiler](https://github.com/open-telemetry/opentelemetry-ebpf-profiler) 与一个支持 OTLP Profiles 的后端结合使用。由于该信号仍在开发中，生产可用的后端尚未出现，但多家厂商正在支持 OpenTelemetry Profiles。

为加速开发与实验，Elastic 开源了一款名为 [devfiler](https://github.com/elastic/devfiler) 的桌面应用，它重新实现了 eBPF profiler 的后端部分（采集、数据存储、符号化与 UI）。请注意，devfiler 并非真正的生产后端，不应作为生产用途使用。更多说明请参考 eBPF profiler [仓库](https://github.com/open-telemetry/opentelemetry-ebpf-profiler)。

![Devfiler 示例](https://opentelemetry.io/blog/2026/profiles-alpha/devfiler-latest.png)

## 致谢

这样的项目离不开许多人的贡献。感谢所有让这一切成为可能的人，包括：

- [Alexey Alexandrov](https://github.com/aalexand)（Google）
- [Ivo Anjo](https://github.com/ivoanjo)（Datadog）
- [Frederic Branczyk](https://github.com/brancz)（Polar Signals）
- [Roger Coll](https://github.com/rogercoll)（Elastic）
- [Dmitry Filimonov](https://github.com/petethepig)（Grafana Labs）
- [Felix Geisendörfer](https://github.com/felixge)（Datadog）
- [Nayef Ghattas](https://github.com/Gandem)（Datadog）
- [Jonathan Halliday](https://github.com/jhalliday)（Red Hat）
- [Dale Hamel](https://github.com/dalehamel)（Shopify）
- [Joel Höner](https://github.com/athre0z)（Zymtrace）
- [Christos Kalkanis](https://github.com/christos68k)（Elastic）
- [Florian Lehner](https://github.com/florianl)（Elastic）
- [Damien Mathieu](https://github.com/dmathieu)（Elastic）
- [Greg Mefford](https://github.com/GregMefford)（Adobe）
- [Tigran Najaryan](https://github.com/tigrannajaryan)（Splunk）
- [Tommy Reilly](https://github.com/gnurizen)（Polar Signals）
- [Tim Rühsen](https://github.com/rockdaboot)（Zymtrace）
- [Josh Suereth](https://github.com/jsuereth)（Google）
- [Timo Teräs](https://github.com/fabled)（Elastic）
- [Brennan Vincent](https://github.com/umanwizard)（Polar Signals）

## 下一步

我们鼓励构建剖析工具和产品的团队开始使用 OpenTelemetry Profiles。你可以通过以下方式参与：

- 在你的工具中添加 OTel Profiles 作为导出或接收选项。这已经在发生（例如 [async-profiler](https://github.com/async-profiler/async-profiler/blob/b3f58429f5c0252e9ced3f0fcb444fed17671321/docs/OutputFormats.md?from_branch=master)）！
- 测试 eBPF 代理与 OTel Collector（v0.148.0 或更新版本）对 Profiles 的支持，并报告问题，甚至提交 PR！
- 审阅信号文档，提出改进建议。

请注意，由于该版本处于 Alpha 状态，该信号不应用于关键生产工作负载。详见 OpenTelemetry 中关于 [Alpha 成熟度等级的定义](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.55.0/oteps/0232-maturity-of-otel.md#alpha)。

同时，在迈向下一个里程碑的过程中，还有许多令人兴奋的工作正在进行：

- 由于信号间的关联对可观测性的成功至关重要，目前[正在进行工作](https://github.com/open-telemetry/opentelemetry-specification/pull/4855)，在基于 eBPF 的代理（如 [OBI](https://opentelemetry.io/docs/zero-code/obi/) 和 Profiling Agent）之间共享信息。

> 💡 **译注**：OBI（OpenTelemetry eBPF Instrumentation）是 OTel 旗下基于 eBPF 的零代码插桩项目，可在不修改应用代码的情况下采集网络与系统级遥测数据。

- 符号化是每个生产剖析栈的关键组件，因此我们正在讨论标准化其 API、存储格式，并发布参考实现。
- 在进程内 SDK 代码与 eBPF 代理之间共享运行时信息对于跨信号关联至关重要，这样可以回答诸如“99% 延迟的 trace 对应的 off-CPU 事件是什么？”这类问题。用于启用此能力的 [Process context](https://github.com/open-telemetry/opentelemetry-specification/pull/4719) 与 [thread context](https://github.com/open-telemetry/opentelemetry-specification/pull/4947) 共享 OTEP 正在推进中。

而这一切都需要你的反馈！可以通过在 [OTLP](https://github.com/open-telemetry/opentelemetry-proto) 或 [Profiling SIG](https://github.com/open-telemetry/sig-profiling) 仓库提 GitHub issue 联系我们。这将帮助该信号更好地契合行业需求，并稳步向下一个高度——Beta 与 GA 版本——演进！

---

## 总结

**关键结论**

- OpenTelemetry Profiles 信号正式进入 Public Alpha 阶段，成为继 traces、metrics、logs 之后的第四个官方信号类型
- 该信号旨在建立生产环境持续性能剖析的行业标准，统一历史上碎片化的 profiling 格式（如 JFR、pprof）
- Profiles 格式设计平衡了多种需求：支持采样和追踪模式、原生和解释型运行时、数据传输效率与可读性

**行文脉络**

- 面向所有人的生产级性能剖析
- 标准化数据表示
- 借助 eBPF 剖析代理实现零摩擦洞察
- Profiles 在 OTel 生态中的位置
- 如何开始
- 致谢
- 下一步

*（本段由正文结构与核心要点自动整理。）*
