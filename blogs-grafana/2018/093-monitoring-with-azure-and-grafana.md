# 用 Azure 与 Grafana 做监控

> 原文标题：Monitoring with Azure and Grafana
> 原文链接：https://grafana.com/blog/monitoring-with-azure-and-grafana/
> 发布日期：2018-06-01

---

## 核心要点

- 这是 Grafana Labs 首席工程师 Daniel Lee 在瑞典斯德哥尔摩 .NET 大会 Swetugg 2018 上的演讲录像，讲监控基本原理与 Azure Monitor 插件。
- 新 **Azure Monitor 插件**的关键能力是把 Azure Monitor 的资源指标与 Application Insights 的应用实时数据画进同一张图。
- 演讲包含现场 demo：Azure Monitor 插件演示、几个示例 dashboard、查询构建器的用法，以及用模板变量省下反复筛数据的时间。
- 演示之后转向开发侧：以 **Simple JSON Data Source** 插件为起点，用 ASP.NET Core MVC 搭一个自定义后端集成。
- 演讲同时给出白盒监控的定义与「我们为什么要监控系统」这两个前置问题的答案。

## 导读

这篇是演讲发布说明，篇幅很短，但它记录了一个具体的技术节点：2018 年年中，Grafana 通过 Azure Monitor 插件第一次能把「云平台侧的资源指标」和「应用侧的真实请求数据」合并到同一张图里。它回答的问题是「在 Azure 上做监控，Grafana 能接什么、怎么接、能不能自己扩展」。演讲分成两半，前半是产品能力演示（插件、dashboard、查询构建器、模板变量），后半是开发者视角的扩展教学（用 Simple JSON Data Source 加 ASP.NET Core MVC 自建数据源）。读完你能判断这个插件是否覆盖你的场景，也能知道从零写一个 Grafana 数据源的最小路径。

---

**什么是白盒监控？**

**我们为什么要监控系统？**

**Azure Monitor 插件是什么，我该怎么用它来监控自己的 Azure 资源？**

最近我在 Swetugg 2018 上做了演讲，这是一场在瑞典斯德哥尔摩举办的 .NET 大会，为的就是回答这几个问题。在这段视频里，你会学到一些基本的监控原则、我们用来监控系统的部分工具，并近距离看到 Grafana 新的 Azure Monitor 插件。Azure Monitor 插件让你可以把来自 Azure Monitor 的 Azure 资源指标，与来自 Application Insights 的应用实时数据，合并到同一张图里！

下图示意这个插件在「取数」这一段做了什么：

{{< figure src="/images/posts/grafana/093-monitoring-with-azure-and-grafana/01-azure-merge.svg" caption="Azure Monitor 插件把平台侧的资源指标与应用侧的请求数据汇入同一次查询，两者在同一条时间轴上对齐后才能直接看出因果。" >}}

插件把两条独立的取数通道抽象成一次查询视图，因此「资源指标」与「应用指标」能在同一时间轴上对齐比较。

#### 内容涵盖：

- Azure Monitor 插件的现场演示，以及几个示例 dashboard
- 查询构建器，以及如何把指标拼成一个自定义视图
- 模板变量入门，以及它如何在探索数据时帮你省下大量时间

演示之后，我们会更技术一些，看看如何开发自己的 Grafana 自定义集成。以 Grafana 的 Simple JSON Data Source 插件为起点，我们用 [ASP.NET](http://ASP.NET) Core MVC 搭一个简单的后端集成。

> 💡 **译注**：这里值得解释「白盒监控」为什么会被拿来当开场问题。白盒监控指系统自己暴露内部状态——应用打点上报的指标、埋的日志、吐出的 trace，都算白盒，因为你看得见内部。与之相对的**黑盒监控**是从外部探测：从多个地域 ping 你的域名、发一个 HTTP 请求看返回码和耗时，你不知道内部发生了什么，只知道「从外面看它还活着 / 它慢了」。两者的分工很清楚：白盒能告诉你「为什么慢」（哪一段 SQL、哪个下游超时），黑盒能告诉你「用户是不是已经感知到故障」——只有黑盒能覆盖「整个链路都挂了，所以连监控都没上报」这种情况。而 Azure Monitor 插件做的正是把云平台托管资源的白盒数据（你无权插桩的那部分）拉进 Grafana，让它在同一个视图里和自有应用的数据对齐。

希望你喜欢这场演讲。如果有任何问题或反馈，欢迎通过 Grafana [社区站点](https://community.grafana.com?pg=monitoring-with-azure-and-grafana&plcmt=in-text)联系我。

## 总结

- Azure Monitor 插件的价值在「合并」而非「采集」：Azure Monitor 给资源级指标，Application Insights 给应用级请求数据，同图展示才能把「虚机 CPU 飙高」直接对应到「接口 P99 变慢」。
- 模板变量被单独列为一个议题，说明在真实排障里「换一个资源 / 换一个时间窗再查一遍」的操作占了绝大多数时间，变量化省下的是重复劳作的成本而非查询本身的成本。
- Simple JSON Data Source 是自建数据源的最低门槛：只要后端按约定返回 JSON，就能被 Grafana 当作数据源使用，适合内部系统快速接入。
- 白盒与黑盒的分工在这篇里是隐含前提，但它是判断「该采集什么」的第一性问题——云上托管资源你无法插桩，只能走平台指标这条路。
