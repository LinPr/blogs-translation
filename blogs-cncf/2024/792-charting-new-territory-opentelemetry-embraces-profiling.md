# 开辟新领域：OpenTelemetry 拥抱 profiling

> 原文标题：Charting new territory: OpenTelemetry embraces profiling
> 原文链接：https://www.cncf.io/blog/2024/04/11/charting-new-territory-opentelemetry-embraces-profiling/
> 发布日期：2024-04-11

---

## 核心要点

- OpenTelemetry 已把 **profiles 加入核心信号**，OTEP 正式合并，profiling 成为 logs、metrics、traces 之后的第四种信号，但当前仍处于**实验阶段**。
- 数据模型选择扩展 **pprof**（即 `pprof-extended`）而非沿用 JFR，因为 JFR 不是标准化格式、也没有公开文档，只活在 Java 平台运行时内部。
- 两条 profiling 路线各有取舍：**runtime profiler** 深度高（CPU、内存分配、堆、锁竞争、与 span 关联）但需手工插桩；**full-host profiler** 基于 eBPF、覆盖全系统、插桩成本低，但要处理符号管理与运行时兼容性。
- profile 进入 **OpenTelemetry Collector** 后会被拆解成统一的 `pdata` 内部格式，与其它信号走同一套 receiver → processor 处理链路。
- 作者对「fork pprof」这件事持保留意见，希望 Google 把 pprof 捐给 OpenTelemetry，而不是社区另起分支。

## 导读

这是一期播客节目的文字整理，讨论的问题是：为什么 logs、metrics、traces 都稳定了，社区还要再加一个 profiling 信号？两位嘉宾是 OpenTelemetry Profiling SIG 的成员 Felix Geisendörfer 和 Ryan Perry，他们从市场热度、两条技术路线（runtime profiler 与 eBPF 全主机 profiler）一路讲到最终的数据模型决策。文章最有价值的部分不是「profiling 很重要」这类共识，而是几处具体的工程取舍：为什么 flame graph 之外还需要 timeline 视图、为什么某些指标只有 profiling 能测（Go 的 GC 时间就是典型例子）、以及为什么最终选择了 pprof 而不是 JFR。读完你会明白这个「第四信号」在 OTel 体系里究竟被摆在了什么位置。

---

持续 profiling 这个话题，在可观测性圈子里已经讨论了一段时间。我在 2021 年就说过 [profiling 将成为可观测性中的下一种主要遥测信号](https://logz.io/blog/continuous-profiling-new-observability-signal-in-opentelemetry/?utm_medium=referral&utm_source=cncf)，而事实上自那以后，人们对 profiles 的兴趣确实一直在增长。

创业公司和大型可观测性厂商都已经进入这个领域。近期一个重要的进展是，[OpenTelemetry 项目](https://logz.io/learn/opentelemetry-guide/?utm_medium=referral&utm_source=cncf)决定把 profiles 加入它的核心信号，并为此正式定义了开放、统一的规范。

我主持了一期 OpenObservability Talks 的特别圆桌节目，专门看 profiling 的现状以及 OpenTelemetry 在这方面的工作。我的嘉宾是 OpenTelemetry 为此成立的特别兴趣小组（SIG）的两位成员：Felix Geisendörfer 和 Ryan Perry。

## 持续 profiling 的兴起

我首先回顾了持续 profiling 日益增长的关注度——创业公司和主要厂商都在往这个领域投入。Ryan 分享了他的创业历程：从看到持续 profiling 尚未被开发的潜力，到创办 Pyroscope，再到后来加入 Grafana Labs。这个故事与 Intel 收购 Granulate、Elastic 收购 Optimyze 等事件一起，构成了一个热闹的市场。

Profiling 在历史上与性能分析和成本分析绑定，如今已经演化出更宽的使用场景，包括信号关联、事件响应和资源消耗分析。

Ryan 强调了向持续 profiling 的转变，这条曲线与 logs、metrics、traces 走过的轨迹相似。profiling 数据与其他信号关联之后，能让人更深入地理解应用行为，从而支撑根因分析和性能优化。用例从识别 CPU 尖刺、内存问题，到理解 mutex 争用、网络抖动和 goroutine 行为。eBPF 技术在这个领域也获得了大量关注。

## 运行时与 eBPF 全主机两种 profiling 路线

Felix 深入讨论了不同 profiling 方法的细微差别，把 runtime profiler 与 full-host profiler 做了对比。

**Runtime profiler** 基于特定编程语言的 [instrumentation](https://logz.io/blog/where-are-apps-traces-instrumentation/?utm_medium=referral&utm_source=cncf) 与 SDK，因此能提供关于 CPU、内存分配、堆、锁争用的深度数据，可以与单个 span 关联，也有针对特定编程语言裁剪的能力。但用户可能需要做一些手工插桩，才能把这份潜力完全发挥出来。

**Full-host profiler** 基于 [eBPF 自动插桩](https://logz.io/blog/ebpf-auto-instrumentation-pixie-kubernetes-observability/?utm_medium=referral&utm_source=cncf)，因此能提供整个系统的全面可见性，用户侧的插桩成本更低。但符号管理、运行时兼容性这类挑战，凸显了 eBPF 路线的复杂度。

> 💡 **译注**：这里的取舍本质上是「知道得多」与「管得少」的权衡。runtime profiler 拿到的是语言运行时自己认识的栈帧，符号天然完整、还能顺手记下分配对象类型和锁的持有者；代价是每种语言都要单独写一套 SDK，且用户得先接进来。eBPF 全主机 profiler 挂在系统调用和内核探针上，什么进程都能看、一行代码不用改，但它看到的是机器码地址，必须靠符号表还原成函数名——一旦遇到 JIT、strip 过的二进制或容器里缺失的 debug info，栈就断了。所以两者不是替代关系，实践中常常并存。

## 把 profiling 数据变成可观测性洞察

讨论随后扩展到 flame graph 之外的新式可视化手法。timeline 视图把程序中单个线程或 goroutine 随时间的行为画出来，提供对资源利用和线程交互的细粒度洞察。Felix 描述了这种细粒度排查流程：「如果它在 CPU 上，它在做什么、做了多久；如果它不在 CPU 上，它在等什么？在等定时器？在等网络？还是在等一把让它阻塞的 mutex？」这还可以延伸到排查这些 goroutine 之间的连接关系以及它们如何通信。

我们还讨论了把 profiling 数据转成 metrics 的潜力，因为有些东西确实只能靠 profiling 来测量。Go 上测量垃圾回收器完成的工作量就是个好例子。Go runtime 并不掌握 GC（或其它）goroutine 在操作系统层面的调度信息，而这个时间用 profiling 很容易就能拿到。

## OpenTelemetry 增加对持续 profiling 的支持

随着 OpenTelemetry 的第一份 charter 在 2022 年底接近正式可用，社区开始探讨路线图，并把持续 profiling 认定为 logs、metrics、traces 之外的下一类信号。这延续了 Sean Marciniak（人称 MovieStoreGuy）在 2020 年提出的[早期提案](https://github.com/open-telemetry/oteps/issues/139)。

这件事随后以 OpenTelemetry Enhancement Proposal（OTEP）的形式被规范化，并最终促成了 SIG Profiles 的成立——专门负责把持续 profiling 落地到 OpenTelemetry 里。

起初有一些基础问题：到底该怎么把持续 profiling 做进 OpenTelemetry？是搭在既有的 logs 或其它信号的模型上，还是从零构建一个全新的模型？

SIG 需要在 profiling 领域自身的约定与 OpenTelemetry 框架层面的约定之间取得平衡。他们还要弄清楚：数据模型和规范应该从[现有的众多 profiling 格式](https://profilerpedia.markhansen.co.nz/)里派生一个，还是另造新格式。

正如 Felix 所说：「我们需要一个格式，能完整规定 flame graph 里必须包含的所有内容，而 pprof 是我们唯一可以拿来做基础的选择。JFR 是个很好的格式，但 JFR 不是标准化格式。它基本上没有文档，只存在于 Java 平台的运行时内部。」

另一方面，SIG 还必须让 profiling 的做法与既有 OpenTelemetry 信号的处理方式保持一致。在兼顾性能目标的前提下达成这种平衡，是一项精细的工作。

最终，决策落在扩展 **pprof** 规范上，小组称之为「pprof-extended」。[pprof](https://github.com/google/pprof) 是 Google 出品的一个成熟的开源工具，用于 profiling 数据的可视化与分析。SIG 的选择并非完全对齐 pprof，而是对它做了扩展。

实际上这就是一个 fork——在我看来这并不理想。我希望看到 Google 加入这项计划，把 pprof 捐出来、使其成为 OpenTelemetry 的一部分，让两个项目的开源生态都能受益。

> 💡 **译注**：作者对 fork 的介意，来自格式分叉的真实成本。profiling 数据的消费者——pprof 的 `go tool pprof`、火焰图工具、各家商业平台的导入器——都按 pprof 的 proto 定义解析文件。一旦 OTel 的 `pprof-extended` 加了 pprof 不认识的字段，这些工具要么忽略它们（无损但丢信息），要么直接报错。让上游把这些字段吸收进 pprof，才能避免出现「OTel 导出的 profile 在标准工具里打不开」这种生态割裂。这也是为什么后面那句话值得注意：OTEP 合并只是规范层面的事，工具链的互认还要时间。

然后，当 profile 数据到达 [OpenTelemetry Collector](https://logz.io/learn/opentelemetry-guide/#collector?utm_medium=referral&utm_source=cncf) 时，它会以与其它信号类似的方式被接收和处理。这意味着数据会被拆解成 collector 内部的 `pdata` 数据格式。之后，receiver 之后的各个 processor 就能对数据做一些有意思的处理了。

> 💡 **译注**：`pdata` 是 Collector 内部所有信号的统一内存表示——traces、metrics、logs、profiles 最终都被转成 pdata 里的对应结构，processor 才能不关心来源地做批量、过滤、脱敏。为什么这件事重要？因为它意味着 profile 一旦进入 Collector，就复用了整条既有的处理链路，不必为它单独写一套 processor 生态。反过来说，profiles 的 pdata 结构还在演进，跨版本升级时 processor 的行为需要额外验证。

最大的新闻是 OTEP 已经合并，[**OpenTelemetry 现在正式支持持续 profiling**](https://www.cncf.io/blog/2024/03/19/opentelemetry-announces-support-for-profiling/)，尽管仍处于实验阶段。向 SIG 成员和所有贡献者致敬，他们达成了这个重要的里程碑。

想了解更多？去听这期 OpenObservability Talks：*[Charting New Territory: OpenTelemetry Embraces Profiling](https://podcasters.spotify.com/pod/show/openobservability/episodes/Charting-New-Territory-OpenTelemetry-Embraces-Profiling---OpenObservability-Talks-S4E10-e2gtttb)*。

---

## 总结

- **profiling 的位置被正式确定了**：它不再是 OTel 之外的第三方能力，而是与 logs、metrics、traces 并列的第四信号；但「OTEP 合并」只代表规范层面就位，实现仍是实验状态。
- **选 pprof 是工程妥协的结果，不是技术最优**：JFR 在 Java 上信息更全，但缺乏标准化与文档，无法作为跨语言基础；pprof 是唯一同时具备开放实现与工具生态的选择。
- **两条采集路线要按场景选**：需要与 span 精确关联、深挖内存分配与锁行为，用 runtime profiler；需要覆盖历史遗留二进制、又想零改造，用 eBPF 全主机方案，但要先接受符号管理的成本。
- **timeline 视图补的是 flame graph 的盲区**：火焰图回答「CPU 花在哪」，timeline 回答「线程这 100 毫秒在等什么」——on-CPU 与 off-CPU 的区分是排查延迟的关键。
- **有些指标只能靠 profiling 拿到**：GC 的实际工作时间就是例子，runtime 的 metrics 里看不到它，因为那属于操作系统调度层面的事实。
- 一句话概括：**profiling 让可观测性从「哪个服务有问题」推进到「哪几行代码有问题」，而 OTel 这次做的是给这段下钻铺一条标准轨道。**
