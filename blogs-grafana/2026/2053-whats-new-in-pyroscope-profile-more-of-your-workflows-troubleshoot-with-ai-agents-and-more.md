# Pyroscope 新特性：覆盖更多工作负载、用 AI agent 排障，以及更多

> 原文标题：What's new in Pyroscope: profile more of your workflows, troubleshoot with AI agents, and more
> 原文链接：https://grafana.com/blog/whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more/
> 发布日期：2026-11-13

---

## 核心要点

- Python SDK 现已支持内存 profiler：加一行 `mem_enabled=True` 即可看到哪段代码分配最多内存、以及谁分配的内存仍在使用；Rust SDK 则通过 jemalloc 上报 in-use 内存，用于追堆增长与内存泄漏
- .NET 支持 Windows：自 profiler 1.3.0 起支持 `x64`，.NET 8/9/10 与 Linux 上的 profile 类型一致，.NET Framework 4.7+ 提供 CPU 与 wall-time profiling（public preview）
- gcx（Grafana CLI）新增 `gcx profiles` 系列命令，能在 Claude Code、GitHub Copilot、Cursor 等 coding agent 里自动开启 agent mode
- exemplars 把聚合视图下钻到单个进程的单个 profile；配合 profile ID 可以直接查那一个 profile 的火焰图
- 新的 Call Tree 视图（Profiles Drilldown 2.3.0+、Grafana 13.3+）可以逐层跟出代码是经由哪条调用路径到达热点函数的
- 这些能力大多依赖 Pyroscope 2.0 的 v2 存储层——例如 exemplars 就要求它

## 导读

当应用变慢或者内存不断攀升时，知道是哪段代码造成的能让你更快修好，而持续性能分析（continuous profiling）提供的正是这种可见性。这篇文章汇总了 Pyroscope 近期的几项更新，可以概括为「两端加厚」：采集侧补上了 Python 与 Rust 的内存 profile、以及 Windows 上的 .NET 支持；消费侧则让 AI coding agent 能通过 gcx 直接查 profile，并在 UI 里加了 exemplars 与 Call Tree 两个下钻工具。文中每个特性都配了 PR、文档链接和可直接复制的命令，读完你能判断哪些值得马上用起来、以及它们对 Pyroscope 2.0 存储层的依赖关系。

---

当应用变慢、或者内存用量不断攀升时，知道哪段代码应该负责，能帮你更快找到修复办法。持续性能分析给了你这种可见性，让你看到应用把资源（比如 CPU 时间和内存）花在了哪里。

我们对 [Pyroscope](https://grafana.com/docs/pyroscope/latest/?pg=pyroscope-2-0-release&plcmt=in-text)——我们的开源持续性能分析数据库——做了一些更新，让你更容易地分析应用、找到性能瓶颈、优化代码，无论这些工作是你亲手做，还是交给 AI agent。

亮点包括：

- **覆盖更多工作负载：** Python 与 Rust 的内存性能分析、以及 Windows 上的 .NET 支持，帮你跨更多服务找到性能瓶颈。
- **让 AI agent 使用你的 profile 数据：** Grafana CLI [gcx](https://github.com/grafana/gcx) 里的 Pyroscope 命令让 agent 可以直接查询你的 profile。
- **在 Grafana 里看到更多 profile 数据：** exemplars 与新的 Call Tree 视图帮你以可视化方式探索 profile——无论是自己调查，还是看 agent 发现了什么。

这些能力中很多直接构建在 [Pyroscope 2.0](https://grafana.com/blog/pyroscope-2-0-release/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text) 之上。Pyroscope 2.0 是对 Pyroscope 的彻底重构，让持续性能分析在大规模下更具成本效益（在我们的生产环境里，它把符号存储占用降低了最多 95%）。举例来说，[exemplars](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text) 需要 Pyroscope 2.0 所构建的 v2 存储层。

下图示意这条链路的四个环节，以及这一轮更新分别落在哪一端：

{{< figure src="/images/posts/grafana/2053-whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more/01-pipeline.svg"
    caption="profile 从 SDK 上报到 Pyroscope 存储，再经由 Grafana UI 或 gcx 被读取；这一轮能力集中在采集侧（内存、Windows）与消费侧（gcx 命令、exemplars、Call Tree）。" >}}

继续读下去了解这些最新更新。完整的近期变更列表见 [Pyroscope](https://grafana.com/docs/pyroscope/latest/release-notes/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text) 与 [Profiles Drilldown](https://github.com/grafana/profiles-drilldown/releases) 的 release notes。

## 给更多工作负载做性能分析

内存性能分析和 Windows 支持是 Pyroscope 被请求最多的几个特性。

如果你运行 Python 或 Rust 服务，现在可以用 [Pyroscope SDK](https://grafana.com/docs/pyroscope/latest/configure-client/language-sdks/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text) 看到内存去了哪里，而不只是 CPU 时间。如果你在 Windows 上运行 .NET 应用，现在也可以对它们做性能分析了。

### 找内存泄漏与大量分配：Python 的内存性能分析

只看指标，内存问题往往很难定位。容器的内存曲线会告诉你用量在爬升，却不会告诉你是哪段代码在分配这些内存。CPU profile 也回答不了这个问题，因为它展示的是代码在哪里花时间。内存 profile 展示的是哪些代码路径分配了最多的内存、以及哪些代码分配的内存仍在使用中——当服务的内存持续增长、或者它的分配推高了垃圾回收开销时，这正是你需要的。

Python SDK 现在支持内存性能分析，于是你可以在已经采集的 CPU profile 旁边，看到哪段代码分配了最多内存、哪段代码分配的内存仍在使用。用 `mem_enabled=True` 开启：

```
pyroscope.configure(
    application_name = "my.python.app",
    server_address   = "http://my-pyroscope-server:4040",
    mem_enabled      = True,
)
```

想了解更多，见 [PR](https://github.com/grafana/pyroscope-python/pull/83) 和 [Python SDK 文档](https://grafana.com/docs/pyroscope/latest/configure-client/language-sdks/python/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#configure-memory-profiling)。

### 找内存泄漏与堆增长：Rust 的内存性能分析

除了 CPU 性能分析，Pyroscope Rust SDK 现在还通过 [jemalloc](https://jemalloc.net/) 分配器支持内存性能分析。它上报 in-use 内存，于是你能看到哪些代码路径分配了最多的存活内存，并追查堆增长与内存泄漏。

想了解更多，见 [PR](https://github.com/grafana/pyroscope-rs/pull/378)、[Rust SDK 文档](https://grafana.com/docs/pyroscope/latest/configure-client/language-sdks/rust/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#add-memory-profiling-with-jemalloc)，以及 [jemalloc 示例](https://github.com/grafana/pyroscope-rs/blob/main/examples/jemalloc.rs)。

### 在 Windows 上分析 .NET 应用

如果你在 Windows 上运行 .NET 应用（包括托管在 IIS 里的 .NET Framework 应用），现在可以把它们的 profile 发送到 Pyroscope 并找到热点，而不必先把它们迁移过来。

Windows 支持面向 `x64`，从 profiler 1.3.0 版本起提供。在 .NET 8、9、10 上，Windows 提供的 profile 类型与 Linux 上一致，用同样的环境变量启用。在 .NET Framework 4.7 及更高版本上，可用的是 CPU 与 wall-time 性能分析。

想了解更多，见 [PR](https://github.com/grafana/pyroscope-dotnet/pull/354) 和 [.NET SDK 文档](https://grafana.com/docs/pyroscope/latest/configure-client/language-sdks/dotnet/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#windows-public-preview)。注意：该特性目前处于 public preview。

> 💡 **译注**：为什么「内存 profile」和「CPU profile」不能互相替代？因为两者测的是不同的东西。CPU profile 是按固定频率对调用栈采样、统计「哪些栈在消耗 CPU」，它天然会把「睡在 I/O 上但持有大量分配」的代码忽略掉；而内存 profile 记录的是分配事件（以及 jemalloc 这类分配器的 in-use 统计），回答的是「谁分配、分配了多少、其中多少还没释放」。这也解释了文中对 Python 与 Rust 的措辞差异：Python 侧讲的是「分配最多」与「仍在使用」，Rust 侧明确说是 **in-use 内存**。Rust 走 jemalloc 是因为它默认的分配器不暴露这些统计口径，接上 jemalloc 的 profiling hook 才能拿到按调用栈归属的存活内存量。对排查「内存缓慢爬升、重启后恢复」这类问题的读者，先看 in-use 曲线再抓火焰图，比盲猜代码更省时间。

## 让 AI agent 处理你的性能分析数据

在没有 profile 访问能力的情况下，一个 AI coding agent 只能依据眼前的代码推理服务为什么慢，或者你得手工把火焰图和数字复制到对话里。而有了 profile 访问能力，它就能用和你一样的数据来工作，看到哪些服务占用资源最多、哪些函数该负责、以及某个特定时刻的某个 profile 长什么样。

[gcx](https://github.com/grafana/gcx) 是 Grafana CLI，它让你和你的 AI coding agent 以结构化的方式访问你的 Grafana 实例——从 dashboard 和告警，到指标、日志、trace 和 profile。gcx 会在[许多 coding agent](https://github.com/grafana/gcx/blob/main/docs/design/environment-variables.md#supported-harness-names) 里自动开启 agent mode，例如 Claude Code、GitHub Copilot 和 Cursor；对其他 agent，你可以用 `--agent` 自己开启。

gcx 现在还包含了一组 `gcx profiles` 命令，用来查询 Pyroscope。想看 gcx 配合 Pyroscope 的实际操作——终端里的和配 AI agent 的都有——可以看[这场 community call](https://www.youtube.com/watch?v=QnBuJfik4j4&list=PLDGkOdUX1UjrPL-rwssw1Oj8O7fzxQvyS&index=4)。

下面是一些用 gcx 处理 profile 数据的方式，你可以自己执行这些命令，也可以让 agent 替你执行。试用它们并不需要跑自己的技术栈。[Grafana Play](https://play.grafana.org/) 有可以查询的 demo 数据，所以你只要加一个 `play` context 就能让 gcx 指向它：

```
gcx config set stacks.play.grafana.server https://play.grafana.org
gcx config set stacks.play.grafana.org-id 1
gcx config set contexts.play.stack play
export GCX_CONTEXT=play
```

`GCX_CONTEXT` 会为这个终端会话里的命令选择 `play` context，而不改变你的默认 context。下面的命令还使用了 Play 的 profiles 数据源 `grafanacloud-profiles`。

要使用你自己的数据，打开一个新终端，去掉 `-d grafanacloud-profiles`，并修改服务名即可。

### 从最耗资源的服务入手

当你运行很多服务时，并不总是清楚该先看哪一个。`gcx profiles metrics --top` 会按某个 profile 类型（比如 CPU）在一个时间窗口内对你的服务排名，于是你或你的 agent 可以从最耗资源的那些开始：

```
gcx profiles metrics '{}' \
  -d grafanacloud-profiles \
  --profile-type process_cpu:cpu:nanoseconds:cpu:nanoseconds \
  --since 1h \
  --top
```

想用你的 AI coding agent 配合 Grafana Play 数据试试，可以用这个 prompt：

```
Using gcx with the play context, find which services used the most CPU over the last hour in the grafanacloud-profiles datasource.
```

想了解更多，见 [PR](https://github.com/grafana/gcx/pull/302) 和 `gcx profiles metrics` 的 [CLI 参考文档](https://grafana.com/docs/grafana/latest/ai-tools/grafana-cli/gcx/cli-reference/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#gcx-profiles-metrics)。

### 用 exemplars 从合并视图走到那个确切的 profile

一个聚合 profile 会把某个服务在时间范围内的每个实例混在一起，于是单个行为异常的进程很难被发现。exemplars 展示的是单个 profile，按你查询的 profile 类型（比如 CPU 时间或内存）的取值排序，于是你或你的 agent 可以直接去看最贵的那些、看它们各自发生了什么，而不是只看合并后的总量。

下图示意这条下钻路径：

{{< figure src="/images/posts/grafana/2053-whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more/02-drilldown.svg"
    caption="聚合视图把同一时间范围内的所有实例合并，exemplars 保留了单个 profile 并按其取值排序，拿到 profile ID 后即可只查那一个 profile 的火焰图，或用 -o pprof 导出。" >}}

`gcx profiles exemplars` 会列出最贵的单个 profile，你可以把其中一个的 profile ID 传给 `gcx profiles query`，只看那一个 profile 里最顶部的函数：

```
gcx profiles exemplars profile '{service_name="checkoutservice"}' \
  -d grafanacloud-profiles \
  --profile-type process_cpu:cpu:nanoseconds:cpu:nanoseconds \
  --since 1h
```

```
gcx profiles query '{service_name="checkoutservice"}' \
  -d grafanacloud-profiles \
  --profile-type process_cpu:cpu:nanoseconds:cpu:nanoseconds \
  --since 1h \
  --profile-id <PROFILE_ID>
```

如果你的 profile 已经与 trace 关联，你还可以把查询收窄到单个 span 或 trace，看看在一次慢操作或慢请求期间跑了哪些代码。

想用你的 AI coding agent 配合 Grafana Play 数据试试，可以用这个 prompt：

```
Use exemplars to find the most expensive CPU profile for checkoutservice in the grafanacloud-profiles datasource in the last hour, and summarize its most CPU-intensive functions.
```

想了解更多，见关于 [exemplars](https://github.com/grafana/gcx/pull/566)、[profile ID](https://github.com/grafana/gcx/pull/700)、以及 [span 与 trace 选择器](https://github.com/grafana/gcx/pull/979)的 PR。另见 `exemplars` 的 [CLI 参考文档](https://grafana.com/docs/grafana/latest/ai-tools/grafana-cli/gcx/cli-reference/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#gcx-profiles-exemplars)和 query 的 [CLI 参考文档](https://grafana.com/docs/grafana/latest/ai-tools/grafana-cli/gcx/cli-reference/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#gcx-profiles-query)。

### 导出 profile 供其他工具使用

有时你要的就是原始 profile：在已经在用的工具里打开它、把它附到 issue 上，或者保留一份变更前的快照以便之后对比。给 `gcx profiles query` 加上 `-o pprof` 就能把 profile 下载成 pprof 文件，你可以用 `go tool pprof` 打开它。

你也可以从 Grafana UI 开始。随着 10 月 Profiles Drilldown 3.0 发布，你可以点击火焰图上方的 **Export profile data** 下载图标并选择 **gcx command**，它会复制一条 `gcx profiles query` 命令，用来把你正在看的那个 profile 下载成 pprof 文件。在 diff 火焰图视图里，**gcx commands** 会复制两条命令，一条对应基线 profile、一条对应用于对比的 profile。

想了解更多，见 [-o pprof](https://github.com/grafana/gcx/pull/697) 与[复制 gcx 命令](https://github.com/grafana/profiles-drilldown/pull/1088)的 PR、Profiles Drilldown 文档里的 [Export profile data](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/profiles/choose-a-view/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#export-profile-data)，以及 gcx profiles query 的 [CLI 参考文档](https://grafana.com/docs/grafana/latest/ai-tools/grafana-cli/gcx/cli-reference/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#gcx-profiles-query)。

## 在 Grafana 里看到更多性能分析数据

Grafana UI 现在包含 exemplars，让你一次看一个 profile；也包含 [Call Tree](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/flame-graph/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#call-tree-mode)，让你沿着代码究竟是怎么到达某个昂贵函数的路径一路跟下去。你可以自己用它们，也可以用它们去看 agent 发现了什么、亲眼看到同一份数据。

### 用 exemplars 一次看一个 profile

`gcx profiles exemplars` 返回的那些单个 profile 同样也在 Grafana UI 里。当你在看一个尖峰时，exemplars 让你看到那一刻来自单个进程的单个 profile，而不只是整个时间范围的合并总量。

exemplars 会以标记点的形式出现在时间序列上，按每个 profile 的取值绘制。在 [Profiles Drilldown](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/profiles/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text) 里，它们在 **Flame graph** 和 **Labels** 视图里默认开启，在其他视图里你也可以手动开启。点击一个标记可以看它的标签，比如主机名，或者如果你跑在 Kubernetes 上，就是 pod 与 namespace。然后选择 **View profile** 就能只看那一个 profile 的火焰图。在 Explore 里，在 Pyroscope 查询的 **Options** 下开启 **Exemplars**。

想了解更多，见我们的文档：[exemplars 概念](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/profiles/concepts/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#exemplars)、[下钻到单个 profile](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/profiles/investigate/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#drill-down-to-an-individual-profile)、[可用视图](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/profiles/choose-a-view/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#available-views)，以及[这场 community call](https://www.youtube.com/watch?v=yWdXYU4TxOw&list=PLDGkOdUX1UjrPL-rwssw1Oj8O7fzxQvyS&index=7)。

### 用 Call Tree 视图跟随调用路径

火焰图和 top 表格很擅长展示资源花在哪里，但在深或宽的栈里，很难跟出你的代码究竟是经由哪条确切的路径到达某个昂贵函数的。新的 Call Tree 视图把同样的数据展示成一棵可展开的树，于是你可以一次一层调用地跟过去。它在 Profiles Drilldown 2.3.0 及更高版本、Explore 中可用，并且在[从 Grafana 13.3 起](https://grafana.com/blog/grafana-13-3-release-all-the-latest-features/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text)的火焰图 panel 里也可用。

在更早的 Grafana 版本上，启用 `flameGraphWithCallTree` [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/feature-toggles/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text)。

当一个昂贵函数（比如序列化或日志调用）被很多地方调用时，用 **Show callers** 可以看到通向它的每一条路径、以及哪个调用方影响最大。你也可以把 Call Tree 与火焰图并排显示，两者在你聚焦某个函数时会保持同步。

想了解更多，见 [PR](https://github.com/grafana/grafana/pull/118419)、[call tree 模式](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/flame-graph/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text#call-tree-mode)文档，以及[八月的 community call](https://www.youtube.com/watch?v=m8Bw-JWt-GA&list=PLDGkOdUX1UjrPL-rwssw1Oj8O7fzxQvyS&index=3)。

## 如何了解更多

完整的近期改进与修复列表，请参考 [Pyroscope](https://grafana.com/docs/pyroscope/latest/release-notes/?pg=whats-new-in-pyroscope-profile-more-of-your-workflows-troubleshoot-with-ai-agents-and-more&plcmt=in-text) 与 [Profiles Drilldown](https://github.com/grafana/profiles-drilldown/releases) 的 release notes，以及 [gcx 仓库](https://github.com/grafana/gcx)。

如果你想知道更多 Pyroscope 的消息，欢迎加入 [Grafana Labs Community Slack](https://grafana.slack.com/archives/C049PLMV8TB)，或者在 [GitHub Discussions](https://github.com/grafana/pyroscope/discussions) 里发起讨论。我们很想听听你的想法。

---

## 总结

- **这轮更新的主线是「两头加厚」。** 采集侧补了 Python / Rust 的内存 profile 与 Windows 上的 .NET；消费侧补了 gcx 的 `profiles` 命令、exemplars 与 Call Tree。中间那段（存储与查询）没有变，仍然是 Pyroscope 2.0 的 v2 存储层。
- **内存 profile 与 CPU profile 是互补而非替代。** CPU profile 看时间花在哪，内存 profile 看内存被谁分配、谁还持有。Rust 走 jemalloc 的 in-use 统计，Python 则是分配量与仍在使用量——两者口径不同，读图时要留意。
- **exemplars 解决的是「聚合掩盖个体」的问题。** 一个时间范围内的合并 profile 会把 20 个健康实例和 1 个作乱实例平均掉，exemplar 保留单次 profile 的原始值并按大小排序，于是你可以直接跳到最贵的那个。它要求 v2 存储层，这是升级到 2.0 之后才能用的功能。
- **gcx 的价值是让 agent 用与你相同的数据。** 没有 profile 访问能力时，agent 只能对着代码猜；有了 `gcx profiles` 之后，它可以先 `metrics --top` 找出最耗资源的服务、再 `exemplars` 找最贵的单次 profile、最后 `query --profile-id` 看那一个的火焰图。这套流程和人工排查是同一条路径。
- **Windows 上的 .NET 支持仍是 public preview。** 而且能力按运行时版本分层：.NET 8/9/10 在 Windows 上的 profile 类型与 Linux 一致，.NET Framework 4.7+ 只有 CPU 与 wall-time profiling。生产环境采用前需要按自己的运行时版本核对。
- **想零成本试玩：** 用 Grafana Play 加 `play` context 就能跑通文中所有 gcx 命令，不需要自己的 Pyroscope 实例。这对评估「值不值得接进 agent 工作流」很友好。
