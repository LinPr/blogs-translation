# 生产环境中的持续 profiling：一个衡量收益与成本的真实案例

> 原文标题：Continuous profiling in production: A real-world example to measure benefits and costs
> 原文链接：https://grafana.com/blog/continuous-profiling-in-production-a-real-world-example-to-measure-benefits-and-costs/
> 发布日期：2026-02-09

---


## 核心要点

- 默认每 15 秒把 profile 刷到后端
- 默认每 15 秒刷到后端
- 这比"某个服务正在占用 80% CPU"这种认知高出一个层级
- 有了持续 profiling，你能看到哪些函数、哪些请求该为这 80% 负责
- 采样型 profiler 的设计目标就是极低的内存开销，通常每 pod 少于 50 MB

## 导读

我将涵盖：为什么 profiling 如此有价值、"成本"在资源占用与工程投入上究竟意味着什么，并分享我们在 Grafana Labs 大规模运行持续 profiling 的自身经验。（全文分 2 个小节展开。）

---

## **为什么要在生产环境使用持续 profiling？**

在谈成本之前，先探讨部署持续 profiling 究竟有什么收益。

持续 profiling 给你的是**一条关于应用在哪里消耗资源的时间序列，细到代码行**。这比"某个服务正在占用 80% CPU"这种认知高出一个层级。有了持续 profiling，你能看到*哪些*函数、*哪些*请求该为这 80% 负责。这又让你无需在预发环境复现问题、也无需新增埋点，就能定位根因。你能识别出影响最大的修复（或放心回滚），从而缩短 MTTR。

在 [GrafanaCON 2025 的一场演讲](https://grafana.com/blog/2025/09/30/how-to-boost-observability-roi-with-continuous-profiling-and-grafana-drilldown/?pg=blog&plcmt=body-txt)中，我们解释了持续 profiling 如何独特地同时改善 ROI 等式的两端：

- **收入/可靠性：** 更高吞吐、更低延迟、更好的用户体验。
- **成本：** 更少的资源浪费、更低的基础设施支出、更快的事故发现与解决。

所以真正的问题不是持续 profiling 有没有开销（它有），而是这个开销是否足够小且可预测，以致于优化带来的收益大于成本。

## **持续 profiling 的成本等式**

人们在讨论持续 profiling 的"开销"时，通常指的是对应用的运行时影响：CPU、内存和延迟。但还有后端成本（例如存储和查询 profile），以及人力成本（也就是团队的时间）。

让我们从节点上发生的事情开始，逐项深入。

### CPU 与延迟开销：在几个百分点之内

围绕持续 profiling 与开销的许多犹豫，源自老式 profiler——它们对每次调用都插桩、写入巨大 trace，或者定期暂停应用执行。

Pyroscope 的模型不同：它依赖**采样型 profiler（sampling profilers）**，每秒抓取 100 次栈回溯（100 Hz）。这足以得到良好的统计图景，又不必触碰每一个函数调用。

在最近一篇由 Grafana Labs Staff Software Engineer Oleg Kozliuk 撰写的深度文章[用 eBPF 做原生代码 profiling](https://grafana.com/blog/2025/11/14/continuous-profiling-for-native-code-understanding-the-what-why-and-how/?pg=continuous-profiling-in-production-a-real-world-example-to-measure-benefits-and-costs&plcmt=in-text)中，我们考察了在开启与关闭 profiling 两种情况下做过基准测试的真实工作负载。两种情况下对吞吐和延迟的影响都在几个百分点之内。该测试通过 [Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 使用 eBPF 与 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles/?pg=blog&plcmt=body-txt)（由 Pyroscope 驱动的托管持续 profiling 工具），但机制是相同的：周期性栈采样 + 轻量元数据。

实践中，典型配置下的 CPU 与延迟开销落在低个位数百分比，通常小到你需要合成基准测试才能看出来。

### 内存开销：几十 MB，而不是几十 GB

采样型 profiler 的设计目标就是极低的内存开销，通常每 pod 少于 50 MB。

内部实际发生的是：

- 以约 100 Hz 采样栈回溯。
- 采样内存分配与锁事件。
- 样本存储在内存中。
- 默认每 15 秒把 profile 刷到后端。

主要的内存成本是进程内缓冲区，而不是巨大的内存火焰图。在 Grafana Labs 的实践中，这个开销常常小到相对于应用自身内存占用而言，profiler 的内存使用在 profile 里几乎看不出来。

### 内部机制：这些开销从何而来？

要理解开销*为什么*低（以及什么会让它变高），看一下 profiler 的控制循环会有帮助。

**1. 采样循环**

大多数持续 profiler 的核心：

- 一个定时器以固定频率触发（例如 100 Hz）。
- profiler 捕获当前调用栈（可能还带一些元数据）。
- 这次栈回溯成为一个样本。

这一步被刻意做得轻量：

- 它抓的是栈回溯，而非整个堆或对象图。
- 它尽可能避免阻塞你的关键路径。

**2. 进程内聚合与缓冲**

Pyroscope 客户端不是逐个流式发送样本，而是：

- 把样本聚合成紧凑结构。
- 在内存中缓冲。
- 默认每 15 秒刷到后端。

上传使用多个线程，但 Pyroscope 客户端的指导原则是绝不导致用户应用崩溃：宁可丢弃 profile 而失败，也不伤害你的应用。

**3. 语言与 profiler 的差异**

开销还取决于你如何采集数据：

- **Go**：使用 Go 内置的采样 profiler（有时也用 eBPF）。注意把 profile 发送到 Pyroscope 有 push（通过 SDK）和 pull（通过 Alloy 的 `pyroscope.scrape` 组件）两种方式。
- **Java**：通过 Pyroscope Java agent（在 JVM 进程内）使用 AsyncProfiler 或 Java Flight Recorder，或者用 Alloy 的 `pyroscope.java` 组件做自动插桩，从外部以 AsyncProfiler attach 到运行中的 JVM。
- **.NET、Python、Ruby、Node.js、Rust**：按平台不同，使用运行时 profiler 或基于 eBPF 的方案。
- **eBPF / 全系统**：Pyroscope 的 eBPF 集成（通过 Alloy 与 `pyroscope.ebpf`）在内核层挂接 perf 事件，跨进程采样栈回溯，不修改应用代码。

各自特性不同，但共享同一哲学：采样，而非深度插桩。

### 真正驱动成本的是什么？

即便在同一种语言内，开销也会变化。主要可调项是：

**采样率**

- **更高频率**（例如 200 Hz）→ 更好分辨率，更多 CPU 开销。
- **更低频率**（例如 50 Hz）→ 更少开销，更粗的视图。

默认 100 Hz 对多数团队都够用。如果你对延迟极度敏感，可以针对特定服务降低采样率。

**Profile 类型**

更多 profile 类型 = 更多工作：

- **CPU** profile 最便宜、也最常见。
- **Allocation/heap** profile 会增加记账成本。
- **Mutex/block/goroutine** profile 会增加锁与调度的数据。

在 Grafana Labs，我们常常默认开启多种 profile 类型：CPU、allocations、goroutines、mutex、block，每 pod 内存占用仍然保持在约 50 MB 以下。

如果你对成本敏感：

- 从仅 CPU 开始。
- 在有针对性实验中（某部分服务或某个 namespace）再开启额外 profile 类型。

下图示意采样型 profiler 的采集与控制回路：

```
  应用进程
  ┌──────────────────────────────────────────────┐
  │  timer @100Hz                                │
  │     │                                        │
  │     ▼                                        │
  │  抓取当前调用栈 ──▶ 样本（stack trace）      │
  │     │                                        │
  │     ▼                                        │
  │  进程内聚合 + 环形缓冲（< 50MB / pod）       │
  └──────────────────┬───────────────────────────┘
                     │ 每 15s flush（丢样本也不崩）
                     ▼
              Alloy / SDK 上传
                     │
                     ▼
            Grafana Cloud Profiles
            （Pyroscope 后端：存储 + 查询）
```

> 💡 **译注**：理解成本的关键是分清"采样"与"插桩"：老式 profiler 在每个函数调用点植入代码并记录每次调用，开销随调用次数线性增长；采样型 profiler 只是按固定频率（100 Hz，即每 10 ms）看一眼当前栈，开销与请求量基本无关，只与"频率 × 栈深度"相关。这解释了为什么文中反复强调"开销可预测"——你可以通过调采样率精确控制上界。另外注意"宁可丢弃 profile 也不影响应用"的失败策略：profiler 是观测组件，绝不能成为故障源。

---

## 总结

**关键结论**

- 默认每 15 秒把 profile 刷到后端
- 默认每 15 秒刷到后端
- 这比"某个服务正在占用 80% CPU"这种认知高出一个层级

**行文脉络**

- **为什么要在生产环境使用持续 profiling？**
- **持续 profiling 的成本等式**

*（本段由正文结构与核心要点自动整理。）*
