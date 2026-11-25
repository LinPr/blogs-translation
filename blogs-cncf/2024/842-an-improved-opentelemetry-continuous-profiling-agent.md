# 一个改进版的 OpenTelemetry 持续剖析 agent

> 原文标题：An improved OpenTelemetry continuous profiling agent
> 原文链接：https://www.cncf.io/blog/2024/06/07/an-improved-opentelemetry-continuous-profiling-agent/
> 发布日期：2024-06-07
> 原文作者：Abhishek Singh、Christos Kalkanis、Alexander Wert、Bahubali Shetti（Elastic）

---

## 核心要点

- Elastic 把自家的**持续剖析 agent 捐给 OpenTelemetry**，这是 profiling 成为 OTel「第四种信号」的关键一步。
- 该 agent 基于 **eBPF**，无需代码插桩、无需重新编译、无需重启服务，生产环境 CPU 开销约 **1%**。
- 覆盖 **C/C++、Rust、Zig、Go、Java、Python、Ruby、PHP、Node.js、V8、Perl、.NET** 等运行时，包括第三方库与内核路径。
- 传统剖析方案的三大门槛是：插桩成本与性能开销、服务重启、第三方库不可见——eBPF 方案逐条绕开。
- 2023 年 3 月 OTel 合并 profiling 数据模型 OTEP；本次捐赠让「与 trace/metrics/logs 关联」有了厂商中立路径。
- Elastic 表示将继续与 OTel Profiling SIG 和 Collector SIG 合作，把 agent 接进更广的 OTel 生态。

## 导读

OpenTelemetry 一直有 traces、metrics、logs 三种信号，profiling 长期是「第四种」但迟迟没有稳定的采集端。这篇文章讲的是补齐这块拼图的一次具体动作：Elastic 把自研的持续剖析 agent 捐给 OpenTelemetry。它的技术卖点是 eBPF——不插桩、不重启、能看见第三方库和内核，生产环境 CPU 开销约 1%，因此可以「常开」而不是「按需采样」。文章同时列出了这项捐赠对用户的实际含义：更省钱的代码、更低的能耗、更快的排障，以及摆脱厂商私有 APM agent。读完你会知道为什么「无需插桩」不是体验优化而是能否上生产的分水岭。

---

2023 年 3 月，OpenTelemetry 朝着这个目标迈出了一大步：合并了 profiling 数据模型的 OTEP，并向稳定的规范与实现推进。今天，OpenTelemetry profiling 又迈出一大步——随着 [Elastic 持续剖析 agent 的捐赠](https://www.elastic.co/observability-labs/blog/elastic-donation-proposal-to-contribute-profiling-agent-to-opentelemetry)，profiling 正式确立了其作为 OpenTelemetry 第四种遥测信号的地位。SRE 现在可以受益于这些能力：快速定位性能瓶颈、最大化资源利用率、减少碳足迹、优化云支出。

## 什么是持续剖析？

剖析（profiling）是一种通过收集程序执行信息来理解软件行为的技术，包括跟踪函数调用耗时、内存使用、CPU 使用以及其他系统资源。

然而，传统剖析方案有明显缺陷，限制了它在生产环境中的采用：

- 代码插桩带来的显著成本与性能开销
- 中断性的服务重启
- 无法获得第三方库内部的可观测性

传统剖析往往只在特定开发阶段或受控测试条件下进行；持续剖析不同，它在后台以极低开销运行，无需在独立环境中复现问题，就能提供实时、可行动的洞察。SRE、DevOps 和开发者可以看到代码如何影响性能与成本，从而更容易地改进代码和基础设施。

{{< figure src="/images/posts/cncf/842-an-improved-opentelemetry-continuous-profiling-agent/01-traditional-vs-continuous.svg"
    caption="传统剖析与持续剖析的分野：插桩式方案要改代码、重启服务，且看不见第三方库；eBPF 全系统方案绕开插桩，在生产环境常开运行。" >}}

## 生产级特性的贡献

Elastic 的持续剖析 agent [基于 eBPF](https://ebpf.io/)，是一个全系统、常开的方案，可以观察代码与第三方库、内核操作以及其他你不拥有的代码。它消除了代码插桩（运行期/字节码）、重新编译或服务重启的需要，在生产环境下开销低、CPU 占用低（约 **1%**）、内存占用也低。

该剖析 agent 有助于识别非最优代码路径、挖掘「未知的未知」，并对所有应用的运行时行为提供全面的可见性。Elastic 的持续剖析 agent 支持广泛的运行时和语言，例如 C/C++、Rust、Zig、Go、Java、Python、Ruby、PHP、Node.js、V8、Perl 和 .NET。

此外，组织可以通过最小化计算浪费来达成可持续性目标，确保与其战略性 [ESG](https://en.wikipedia.org/wiki/Environmental,_social,_and_corporate_governance) 目标无缝对齐。

继续阅读

- 回顾 [OTel 路线图](https://www.cncf.io/blog/2022/07/07/opentelemetry-roadmap-and-latest-updates/)
- 关于[数据采集](https://www.cncf.io/blog/2023/09/13/a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/)的实用指南
- OTel 已经[拥抱 profiling](https://www.cncf.io/blog/2024/04/11/charting-new-territory-opentelemetry-embraces-profiling/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## 对 OpenTelemetry 社区的价值

这次捐赠推动了持续剖析在可观测性领域的标准化，也加速了 profiling 作为 OTel 第四种关键信号的落地采用。客户现在有了一个厂商中立的方式来采集剖析数据，并能与现有信号（trace、metrics、logs）建立关联。

基于 OTel 的持续剖析为用户解锁了以下可能：

- **改善客户体验**：通过持续剖析交付一致的服务质量与性能，确保客户的应用保持最优表现、响应及时且可靠。

- **最大化毛利率**：企业可以通过减少运行应用所需的计算资源来优化云支出、提升盈利能力。全系统持续剖析是在跨多个云厂商的多样环境中定位最昂贵函数（精确到代码行）的一种方式。在云上，每一个省下的 CPU 周期都对应省下的钱。

- **最小化环境影响**：与计算相关的能源消耗日益受到关注（来源：[MIT Energy Initiative](https://energy.mit.edu/news/energy-efficient-computing/)）。更高效的代码意味着更低的能耗，有助于减少碳（CO2）足迹。

- **加速工程工作流**：持续剖析提供细颗粒度的洞察，帮助更快排查复杂问题、指导开发，并提升整体代码质量。
- **提升厂商中立性与效率**：基于 OTel 的 eBPF 剖析 agent 消除了使用私有 APM agent 的需要，并提供更高效的方式来采集剖析遥测。

有了这些收益，客户现在可以管理应用在云上的整体效率，同时确保工程团队对它进行优化。

接下来，Elastic 将继续与 OTel Profiling SIG 和 Collector SIG 紧密合作，确保剖析 agent 顺利集成进更广的 OTel 生态。

> 💡 **译注**：为什么「无需插桩」是分水岭而不是体验优化？插桩式剖析（无论是运行期 agent 还是字节码改写）有三个连锁后果：一是开销随插桩点数量线性增长，通常远超 1%，只能按需短时开启；二是开启往往伴随重启或至少 JIT 退化，在生产环境有风险；三是只能看见自己编译的代码，第三方依赖和内核里的时间消耗是黑盒。eBPF 从内核侧采样调用栈，恰好同时解决这三点——代价是它依赖内核版本与 BTF 支持，并且对某些托管运行时（如部分 JVM 内联后的栈）需要额外的符号还原。这也解释了为什么 OTel 要先稳定 profiling 数据模型（OTEP）再接采集端：模型不统一的话，换一个 agent 就等于换一套数据。

---

## 总结

- **信号地位的变化**：profiling 从「辅助工具」变成 OTel 的第四种信号，本次捐赠提供的是可落地的采集端，而不只是一个数据模型。
- **eBPF 是技术路线选择**：全系统视角、约 1% CPU、无插桩无重启，让「常开」成为可能；代价是对内核能力（BTF、内核版本）有依赖。
- **覆盖面比语言列表更重要**：第三方库与内核路径也可见，这才是它能挖出「未知的未知」的原因。
- **商业叙事与技术叙事一致**：省 CPU 周期 = 省钱 = 降碳，这条链路正是把 profiling 从「性能工程师的工具」推向「成本与可持续性指标」的关键。
- **待观察的点**：捐赠是起点，真正决定采用的是 OTel Collector 里的 receiver/processor 形态、数据模型稳定性，以及与 trace 的关联粒度——文章给出的时间点是「继续与两个 SIG 合作」，尚无版本号。
