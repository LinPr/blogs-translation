# eBPF profiling 的利与弊

> 原文标题：eBPF profiling pros and cons
> 原文链接：https://grafana.com/blog/ebpf-profiling-pros-and-cons/
> 发布日期：2022-09-30

---

## 核心要点

- eBPF profiler 以固定频率（如 100Hz）从内核抓取**整个系统**的栈，无需改一行应用代码，就能拿到全集群视角的 CPU 火焰图。
- eBPF 方案的代价有三条：强依赖特定 Linux 内核版本、无法给用户态代码打业务标签、对 Ruby/Python 这类解释型语言解析不出用户态栈。
- 语言级 profiler（pprof、async-profiler、rbspy、py-spy 等）恰好相反：能精细打标签、能做内存/goroutine 剖析，但要逐个服务接入，难以形成全集群视图。
- 两者是互补而非替代关系——一方的 cons 几乎就是另一方的 pros，因此 Pyroscope 同时支持两条取数路径，并在标签模型上把它们合并查询。
- 生产环境的最佳实践是混合采集：宏观用 eBPF 覆盖整个 Kubernetes 集群，微观用语言 SDK 补足 trace 级、Lambda 级的细节。
- 官方 demo 只需两行 helm 命令接入 Pyroscope eBPF 集成，即可按 `k8s_pod_namespace` 维度拆解 CPU 消耗。

## 导读

持续剖析要回答的问题是「哪些代码在消耗 CPU 和内存」，而回答这个问题有两条完全不同的取数路径：在内核里抓全系统栈，或者在语言运行时里埋点。这篇文章把两条路径的优劣逐条对照，指出它们恰好互为补集，并说明 Pyroscope 为什么选择「都支持再合并」。读完你能判断自己的场景该用哪一条，或者怎样组合使用。

---

*本文最初发表在* *[pyroscope.io](https://pyroscope.io/)**。Grafana Labs 于 2023 年收购了 Pyroscope。*

## 什么是 eBPF？

从根上讲，eBPF 借用的是内核的特权能力：内核本来就负责俯瞰并控制整个系统。借助 eBPF，你可以在操作系统内核这样的特权上下文中运行沙箱化的程序。想更全面地理解它的意义和用法，可以看 Grafana Labs 博客上那篇专门讲 eBPF 的文章，那里讲得详细得多。对剖析来说，这通常意味着运行一个程序，按固定速率（例如 100Hz）拉取整个系统的调用栈。

在 eBPF 的用例版图里，最流行的几类集中在网络、安全，以及与本篇最相关的领域——可观测性（日志、指标、链路追踪和 profile）。

> 💡 **译注**：为什么「内核级抓栈」这件事值得单独讨论？因为应用内部的 profiler 只能看见自己进程里的栈，一个用户态 profiler 天然无法知道同一台机器上别的进程在干什么。而 CPU 是节点级共享资源——你要回答「这个 Kubernetes 集群的 CPU 都花在谁身上了」，就必须有一个站在内核视角、能同时观测所有进程的采集点。eBPF 的价值不在于「性能更好」，而在于它把观测的**粒度从进程提升到了节点**；代价也随之而来：内核只看得见机器码层的栈帧，看不见语言运行时自己维护的语义（函数名、协程、对象分配），这正是后文解释型语言吃亏的原因。

## eBPF profiling 的生态版图

过去几年，profiling 领域和 eBPF 领域都有显著增长，在两者交叉处做创新的公司和开源项目也出现了不少，例如：

- [Pyroscope](https://github.com/grafana/pyroscope)
- [Pixie](https://github.com/pixie-io/pixie)
- [Parca](https://github.com/parca-dev/parca)
- Prodfiler（闭源）

这种集体增长反映了该领域关注度的快速上升：Pyroscope、Pixie、Parca 等项目在这段时间里都获得了可观的采用。

还值得说明的是，profiling 的增长并不局限于 eBPF；profiling 工具的普及程度已经发展到——几乎任何语言或运行时都能找到对应工具。结果是，profiling 越来越频繁地被当作可观测性套件里的一等公民来考虑。

例如，OpenTelemetry 已经启动了[标准化 profiling](https://github.com/open-telemetry/oteps/blob/main/text/profiles/0212-profiling-vision.md) 的工作，以支撑更有效的可观测性。想了解这些工作的进展，可以加入 CNCF Slack 的 [#otel-profiling](https://cloud-native.slack.com/archives/C03J794L0BV) 频道。

## eBPF 与非 eBPF profiling 的利弊

谈到现代的持续剖析，获取剖析数据有两种方式：

- 用户态层面：pprof、async-profiler、rbspy、py-spy、pprof-rs、dotnet-trace 等流行 profiler 在这一层工作
- 内核层面：eBPF profiler 和 Linux perf 能从内核拿到整个系统的调用栈

Pyroscope 被设计成语言无关的，支持接收来自上述任一种方式、或两者兼有的 profile。

不过，每种方式都带着自己的一组利弊：

### 原生语言级 profiling 的利弊

优势：

- 能以灵活的方式给应用代码打标签（例如标记 span、controller、函数）
- 能剖析代码中各种特定片段（例如 Lambda 函数、测试套件、脚本）
- 能剖析其他类型的数据（例如内存剖析、goroutine），且用法简单
- 在本地开发中使用简单

劣势：

- 大型多语言系统要获得全机群视图相当复杂
- 给基础设施元数据（例如 Kubernetes）自动打标签的能力受限
- 跨所有语言访问符号的一致性难以保证

### eBPF profiling 的利弊

优势：

- 能轻松获得全机群、全系统的指标
- 能在剖析整个系统时自动打上当时可得的元数据标签（例如 Kubernetes Pod、namespace）
- 在基础设施层面接入剖析很简单（例如多语言系统）
- 跨所有语言访问符号的一致性
- 在本地开发中使用简单

劣势：

- 对特定 Linux 内核版本有要求
- 给用户级代码打标签的能力受限
- 以高性能方式获取某些 profile 类型（例如内存、goroutine）受限
- 开发者本地开发困难

## Pyroscope 的解法：把 eBPF profiling 与原生语言级 profiling 合并

我们认为 eBPF 与原生语言级 profiling 各有价值，长期方向是在 Pyroscope 中把二者无缝整合起来。eBPF profiling 的劣势正是原生语言级 profiling 的优势，反之亦然。因此，要从 profiling 本身获得最大价值，最好的做法实际上是把两者结合起来。

两条路径的取舍关系可以一眼看清：

![语言级 profiler 与内核级 eBPF profiler 的能力对照：前者的强项（业务标签、profile 类型）正是后者的弱项，反之亦然。](/images/posts/grafana/1021-ebpf-profiling-pros-and-cons/01-native-vs-ebpf.svg)

### 剖析编译型语言（Golang、Java、C++ 等）

在剖析 Golang 这类编译型语言时，eBPF profiler 能拿到与原生 profiler 非常接近的信息。

### 剖析解释型语言（Ruby、Python 等）

对于 Ruby 或 Python 这样的解释型语言，其运行时里的调用栈不容易从内核侧访问。结果是，eBPF profiler 无法为解释型语言解析用户态调用栈。从下面的例子中，你能看到内核如何解读编译型语言（Go）的栈，以及它如何解读解释型语言（Ruby/Python）的栈。

> 💡 **译注**：这条限制的根源不是「eBPF 不行」，而是「栈的形态不同」。编译型语言的函数调用最终落在机器码上，内核顺着栈帧指针或 DWARF 信息就能还原出函数名；而 Ruby/Python 的解释器是一个 C 程序，用户写的函数对它来说只是解释器循环里的一次数据分发——内核看到的始终是解释器那一层的少数几个 C 函数。要还原解释器内部的语义栈，必须理解该解释器的字节码结构，这已经超出 eBPF 通用机制的范畴。

## 如何用 eBPF 做集群级剖析

使用 Pyroscope eBPF 集成中的自动打标签能力，你可以按 Kubernetes 元数据拆解 CPU 用量。在下面的例子里，我们只用两行代码就把 Pyroscope 接入 [demo 实例](https://demo.pyroscope.io/explore?query=rideshare-cluster-ebpf.cpu%7B%7D&groupBy=k8s_pod_namespace&groupByValue=All)，之后就能看到哪个 namespace 消耗的 CPU 资源最多：

```
# Add Pyroscope eBPF integration to your kubernetes cluster
helm repo add pyroscope-io https://pyroscope-io.github.io/helm-chart
helm install pyroscope-ebpf pyroscope-io/pyroscope-ebpf
```

你还可以查看代表整个集群 CPU 利用率的火焰图。

在内部，我们用多种集成并行：既要有集群整体的高层概览，也要针对每个所用运行时的细节视图：

- 对 Kubernetes 集群，使用 eBPF 集成
- 对 k8s 服务和 GitHub Action 测试套件，使用带标签的 [RubyGems](https://grafana.com/docs/pyroscope/latest/configure-client/language-sdks/ruby/)、[pip package](https://grafana.com/docs/pyroscope/latest/configure-client/language-sdks/python/)、[Go client](https://grafana.com/docs/pyroscope/latest/configure-client/language-sdks/go_push/) 和 [Java client](https://grafana.com/docs/pyroscope/latest/configure-client/language-sdks/java/)
- 使用 otel-profiling 集成（Go、Java），在链路追踪内部拿到与 span 绑定的 Profile
- 使用 [Lambda extension](https://github.com/grafana/pyroscope-lambda-extension) 剖析 Lambda 函数里的代码

这套混合策略的分工关系如下：

![Pyroscope 的混合采集：eBPF 负责集群级宏观视图，语言 SDK / otel-profiling / Lambda extension 负责按业务维度的微观视图，最终在同一套标签模型下汇总。](/images/posts/grafana/1021-ebpf-profiling-pros-and-cons/02-hybrid-collection.svg)

## 下一步演进：合并内核级与用户态 profiling

在社区帮助下，我们规划出了几条很有前景的路径，用于在集成内部合并 eBPF 与用户态 profile。其中最有希望的一种做法是：

- 用非 eBPF 的语言专属集成获得更细粒度的控制与分析能力（即动态标签与 label）
- 用 eBPF 集成获得整个集群的全局视图

后续进展敬请期待。在此期间，可以先看文档上手 [eBPF](https://grafana.com/docs/pyroscope/latest/configure-client/grafana-agent/ebpf/#running-ebpf-profiler-on-kubernetes)，或者其他集成。

## 总结

- **eBPF 换的是观测视角，不是性能**：它把采集点从进程提升到节点，所以能做全集群归因；也正是这个视角决定了它看不见语言运行时的语义。
- **两条路径的取舍是结构性的**：内核只看得到机器码层栈帧，因此解释型语言、内存剖析、业务标签这三类需求必须回到语言级 SDK。
- **不要二选一**：生产环境通常是 eBPF 做底（覆盖所有工作负载，零接入成本）+ 语言 SDK 做尖（补足关键服务的细粒度视图）。
- **内核版本是硬约束**：eBPF profiler 对内核版本有要求，老内核发行版上这条路径可能直接不可用，需要提前确认。
- **接入成本极低**：两行 helm 命令即可在 Kubernetes 集群上启用 eBPF 采集，这是它相对语言级方案最实际的优势。
