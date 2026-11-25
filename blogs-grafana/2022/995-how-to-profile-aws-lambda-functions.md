# 如何给 AWS Lambda 函数做性能剖析

> 原文标题：How to profile AWS Lambda functions
> 原文链接：https://grafana.com/blog/how-to-profile-aws-lambda-functions/
> 发布日期：2022-08-24

---

## 核心要点

- AWS Lambda 把服务器运维、自动扩缩容、容量预置都接走了，代价是成本、性能、可靠性三维度都变成「黑盒」。
- 持续剖析（continuous profiling）能给出「哪几行代码消耗了最多 CPU 或内存」的拆解，正好对上 Lambda 按资源计费的模式。
- 直接在函数进程内接 Pyroscope agent 会给 critical path 增加开销；官方方案是改用 **Pyroscope AWS Lambda extension**。
- 扩展把采集之后的处理与上报放到异步通道，函数的关键路径继续跑，profiling 在后台完成。
- 接入只需两步：在函数设置里加一层 extension layer，再用环境变量指定上报到 Pyroscope Cloud 或自建 Pyroscope server。
- 最终产出是可交互火焰图，并可在 Pyroscope UI 里用 FlameQL 标签、时间筛选、diff 视图做进一步分析。

## 导读

Serverless 的成本模型是「按你消耗的资源计费」，可你恰恰看不见自己消耗了什么——这正是本文要解决的问题。文章先说明 Lambda 为什么天然是黑盒（成本、性能、可靠性三条都不透明），再解释持续剖析为什么在语义上刚好匹配这种计费模式，最后给出不拖慢关键路径的接法：用 Lambda extension 把 profile 采集与上报挪到异步通道。步骤只有两步，读完你就能给自己的函数接上火焰图。

关键在于「谁占用函数的计费时间」：

{{< figure src="/images/posts/grafana/995-how-to-profile-aws-lambda-functions/01-extension-flow.svg"
    caption="Pyroscope Lambda 扩展的执行路径：扩展随执行环境启动、按 INVOKE 事件采集 profile，上报走异步通道，不占用函数的 critical path。" >}}

*本文最初发表在* *[pyroscope.io](http://pyroscope.io)**。Grafana Labs 于 2023 年收购了 Pyroscope。*

AWS Lambda 是一项流行的无服务器计算服务，让你可以用任何语言写代码并在 AWS 上运行。这里的「无服务器」指的是：你不必管理一台或一组服务器，而是让代码按需跑在云端的高可用机器上。

Lambda 替你管理无服务器基础设施，包括：

- 服务器维护
- 自动扩缩容
- 容量预置
- 等等

## AWS Lambda 函数是个「黑盒」

不过，使用 AWS Lambda 带来的权衡是：正因为 AWS 替你承担了这么多基础设施和管理工作，它在以下几个方面就变得有点像「黑盒」：

- **成本**：你对 Lambda 函数的开销几乎没有洞察。
- **性能**：函数运行时，你可能撞上难以调试的延迟或内存问题。
- **可靠性**：函数为什么失败，你几乎看不到原因。

取决于可用资源的状况，这些问题会随着时间不断放大，直到它们变成一层昂贵的地基；而等到你的大部分基础设施都依赖这些函数时，再回头分析和修复就非常困难了。

> 💡 **译注**：这就是 serverless 的结构性矛盾——你把运维外包出去的同时，也把可观测性一起外包了。传统主机上出了问题可以 ssh 上去 top、perf、看 /proc；Lambda 的执行环境是别人管的、随时会被冻结和回收，你连「进机器看一眼」这条路都没有。所以这类场景的解法不是更强的排查手段，而是把观测能力提前做进运行时：这就是后文要引入 Lambda extension 的原因。

## Lambda 的持续剖析：给无服务器「黑盒」开一扇窗

持续剖析是一种分析应用性能的方法，它能给你一份拆解：哪些代码行消耗了最多的 CPU 或内存资源，以及每种资源各被消耗了多少。既然按定义来说，Lambda 函数就是一堆按需消耗资源（并产生费用）的代码行，那么用剖析来理解如何优化函数、如何给它分配资源，就是顺理成章的事。

你其实已经可以用我们各种语言专用的集成来剖析 Lambda 函数，但在原生做法下，加入 Pyroscope 会给关键路径带来额外开销，原因与 [Lambda 执行生命周期](https://docs.aws.amazon.com/lambda/latest/dg/runtimes-extensions-api.html#:~:text=Each%20phase%20starts%20with%20an%20event%20from%20Lambda%20to%20the%20runtime%20and%20to%20all%20registered%20extensions.%20The%20runtime%20and%20each%20extension%20signal%20completion%20by%20sending%20a%20Next%20API%20request.%20Lambda%20freezes%20the%20execution%20environment%20when%20each%20process%20has%20completed%20and%20there%20are%20no%20pending%20events.)的工作方式有关：

不过，我们推出了一个更优的方案，让你能洞察 Lambda 的「黑盒」，又不给函数的关键路径增加额外开销：我们的 [Pyroscope AWS Lambda extension](https://github.com/grafana/pyroscope-lambda-extension)。

## Pyroscope Lambda 扩展在不影响关键路径性能的前提下加入剖析能力

这套方案利用扩展把与剖析相关的任务委派到异步路径上，这样关键路径可以继续运行，而剖析相关的活动在后台完成。之后你就可以用 Pyroscope UI 深入查看各种 profile，并做出必要的修改来优化你的 Lambda 函数。

{{< figure src="/images/posts/grafana/995-how-to-profile-aws-lambda-functions/02-compare.svg"
    caption="两种接入方式的对比：原生集成让采集与上报都落在函数进程内，扩展则把它们移到随环境启动的独立进程里。" >}}

## 如何把 Pyroscope 的 Lambda 扩展加进你的 Lambda 函数

Pyroscope 的 Lambda 扩展可与我们的各种 agent 配合使用，如何与这些 agent 集成的文档见我们[文档](/docs/pyroscope/latest/?pg=how-to-profile-aws-lambda-functions&plcmt=in-text)的集成章节。把 agent 加进代码之后，要用上这套剖析扩展只有两步。

### 第一步：在函数设置中新增一个 layer

用我们 [releases 页面](https://github.com/grafana/pyroscope-lambda-extension/releases)上最新的「layer name」新增一个 layer。

### 第二步：添加环境变量，配置剖析数据发往哪里

你可以把数据发到 Pyroscope Cloud，也可以发到任何正在运行的 Pyroscope server。这是通过环境变量配置的，像这样：

> 💡 **译注**：选择扩展而不是进程内 agent，本质是把「观测开销」从计费时间轴上挪走。Lambda 的计费只算函数代码执行的时间，扩展进程在函数返回后仍可继续工作，这段时间不进入你的关键路径。但要注意它并不是免费的——扩展自身的运行同样消耗执行环境的资源，只是不再阻塞请求的响应延迟。所以「零开销」应理解为「不在关键路径上」，而不是「没有成本」。

## Lambda 函数的 profile

把扩展加到 Lambda 函数之后，你最终会得到这样的[交互式火焰图输出](https://flamegraph.com/share/dd8ebc7e-21d9-11ed-9ae5-a2e2e05ea833)：

虽然这张火焰图是为本文导出的，但在 Pyroscope UI 里你还有更多分析 profile 的工具，例如：

- 用标签配合 FlameQL，查看函数 CPU 性能或内存随时间的变化
- 时间控件，用于选择并筛选你关心的时间段
- diff 视图，用于比较两份 profile 并看出它们之间的差异
- 以及更多！

---

## 总结

- **黑盒的根源是「看不见资源消耗」**：Lambda 把运维接走的同时也接走了观测，成本、性能、可靠性三个维度的信息都需要额外手段才能拿回来。
- **剖析与计费模型天然对齐**：既然按 CPU/内存消耗计费，那么「哪几行代码在吃资源」就是最直接的优化依据，比日志和指标更贴近成本。
- **扩展解决的是开销归属问题**：不是把采集做得更轻，而是把上报挪出关键路径；理解这一点才能正确评估它的收益边界。
- **接入成本很低**：一个 layer + 一组环境变量，不需要改函数框架；但 agent 仍需先加进代码，扩展只负责采集与发送。
- **产出要看趋势而不是单张图**：火焰图是入口，真正有用的是 FlameQL 标签、时间段筛选和 diff 对比——单次 profile 只能告诉你「现在慢在哪」。
- **适用边界**：本文面向 Pyroscope 生态；Grafana Labs 在 2023 年收购 Pyroscope，如今对应的是 Grafana Pyroscope，扩展的仓库与发行方式可能已随之变化。

一句话概括：给 Lambda 做剖析的难点不在采集，而在别让采集进入你付费的那段时间。
