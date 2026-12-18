# Elastic 将其持续性能分析 Agent 捐赠给 OpenTelemetry

> 原文标题：Elastic Contributes its Continuous Profiling Agent to OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2024/elastic-contributes-continuous-profiling-agent/>
> 发布日期：文中未注明

---

## 核心要点

- 低开销：生产环境下 CPU 占用约 1%，内存占用低
- 基于 eBPF：内核级观测，无需代码插桩
- 全栈覆盖：观测应用代码、第三方库、内核操作和系统资源

## 导读

在 [Elastic](https://www.elastic.co/observability-labs/blog/elastic-donation-proposal-to-contribute-profiling-agent-to-opentelemetry) 与 [OpenTelemetry 性能分析社区](https://opentelemetry.io/blog/2024/profiling/)之间经过深入合作（包括完整的审查流程）之后，我们很高兴地宣布 OpenTelemetry 项目已接受 [Elastic 捐赠其持续性能分析 Agent](https://github.com/open-telemetry/community/issues/1918)。（全文分 4 个小节展开。）

---

这标志着将 Profiling 确立为 OpenTelemetry 核心遥测信号的一个重要里程碑。Elastic 的[基于 eBPF](https://ebpf.io/) 的性能分析 Agent 能够以低 CPU 和内存开销在生产环境中观察跨不同编程语言和运行时、第三方库、内核操作以及系统资源的代码行为。SRE 和开发者现在都可以从中受益：快速识别性能瓶颈、最大化资源利用率、减少碳足迹并优化云支出。

> 💡 **译注**：Profiling（性能分析）是 OpenTelemetry 定义的第四类 Signal（信号），与 traces、metrics、logs 并列。持续性能分析通过定期采样程序的调用栈，刻画各函数的 CPU/内存消耗分布，帮助开发者定位热点代码。eBPF 使这一过程无需修改业务代码、无需重启服务即可在内核态低开销完成。

Elastic 决定将项目捐赠给 OpenTelemetry 是为了加速 OpenTelemetry 的使命，通过高质量、可移植的遥测实现有效的可观测性。这次合作也展现了对厂商中立和社区驱动开发的承诺，旨在增强整体性能分析和可观测性生态系统。

本次捐赠通过 Elastic 与 OpenTelemetry 社区之间建设性的合作得以完成。我们期待共同将持续性能分析确立为 OpenTelemetry 不可或缺的一部分。

随着今日的接受，Elastic 的持续性能分析 Agent 将被捐赠给 OpenTelemetry。该 Agent 将由 Elastic 团队以及来自不同公司的多位官方维护者共同维护：

- Dmitry Filimonov (Grafana Labs)
- Felix Geisendörfer (Datadog)
- Jonathan Halliday (Red Hat)
- Christos Kalkanis (Elastic)

## 什么是持续性能分析？

[持续性能分析](https://www.cncf.io/blog/2022/05/31/what-is-continuous-profiling/)是一种通过随时间收集软件应用执行信息来理解其行为的技术，包括追踪函数调用时长、内存使用、CPU 使用以及其他系统资源及相关元数据。

## 持续性能分析的好处

传统性能分析方案通常用于一次性的开发时优化，在生产环境中有显著缺陷，限制了其采用：

- 因代码插桩带来的显著成本和性能开销
- 需要中断式服务重启
- 无法获得第三方库的可见性

而持续性能分析在后台运行，开销极低，提供实时、可操作的洞察，无需在单独环境中复现问题。

这让 SRE、DevOps 和开发者能够看到代码如何影响性能和成本，使代码和基础设施改进更加容易。

## 全面的性能分析能力

Elastic 捐赠的持续性能分析 Agent [基于 eBPF](https://ebpf.io/)，是一个全系统、始终在线的解决方案，可观察代码和第三方库、内核操作以及你不拥有的其他代码。它消除了代码插桩（运行时/字节码）、重新编译或服务重启的需要，在生产环境中具有低开销、低 CPU（约 1%）和低内存使用。

捐赠的性能分析 Agent 可帮助识别非最优代码路径、揭示"未知的未知"，并对所有应用的运行时行为提供全面可见性。持续性能分析 Agent 支持广泛的运行时和语言，包括：

- C/C++
- Rust
- Zig
- Go
- Java
- Python
- Ruby
- PHP
- Node.js / V8
- Perl
- .NET

## 对 OpenTelemetry 的益处

这项贡献不仅推动了可观测性领域持续性能分析的标准化，还加速了其作为 OpenTelemetry 关键信号的采用。客户受益于厂商中立的性能分析数据采集方式，可将其与现有信号（traces、metrics、logs）关联，为可观测性洞察和更高效的故障排查体验开辟了新可能。

### OpenTelemetry Profiling 对用户的益处

基于 OpenTelemetry 的持续性能分析为用户解锁了以下可能：

- 持续性能分析数据通过提供服务行为的详细、代码级洞察，补充了现有信号（traces、metrics 和 logs）。
- 与 OpenTelemetry 其他信号（如 traces）的无缝关联，提升保真度和调查深度。
- 评估环境影响：将性能分析数据与 OpenTelemetry 的 resource 信息（即 resource 属性）结合，可推导出服务碳足迹的洞察。

> 💡 **译注**：Resource（资源）是 OpenTelemetry 中描述遥测数据来源实体的概念，以键值对属性表示（如 `service.name`、`host.name`）。通过 Profiling 采样数据与 Resource 属性的关联，可以精确归因每段 CPU 开销到具体服务实例，从而估算碳排放。

- 通过对服务资源利用率的详细分解，性能分析数据为性能优化机会提供可操作的信息。
- 改善厂商中立性：基于 eBPF 的厂商中立性能分析 Agent 免除了依赖专有 Agent 采集性能分析遥测的需要。

有了这些益处，SRE、开发者和 DevOps 可以在确保工程团队优化应用整体效率的同时，管理应用在云上的整体效率。

作为下一步，Elastic 参与的 OpenTelemetry Profiling SIG 将共同致力于将捐赠的 Agent 集成到 OpenTelemetry 的组件生态中。我们期待尽快为用户提供一个完全集成、可用的新 OpenTelemetry eBPF 性能分析 Agent 版本。

---

## 总结

**关键结论**

- 低开销：生产环境下 CPU 占用约 1%，内存占用低
- 基于 eBPF：内核级观测，无需代码插桩
- 全栈覆盖：观测应用代码、第三方库、内核操作和系统资源

**行文脉络**

- 什么是持续性能分析？
- 持续性能分析的好处
- 全面的性能分析能力
- 对 OpenTelemetry 的益处

*（本段由正文结构与核心要点自动整理。）*
