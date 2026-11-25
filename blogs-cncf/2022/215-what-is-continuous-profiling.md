# 什么是持续剖析（continuous profiling）？

> 原文标题：What is continuous profiling?
> 原文链接：https://www.cncf.io/blog/2022/05/31/what-is-continuous-profiling/
> 发布日期：2022-05-31

---

## 核心要点

- 持续剖析 = 剖析（profiling）+ 时间维度：传统剖析回答「哪些代码最耗资源」，持续剖析回答「资源消耗随时间怎么变」，从而能定位、调试并修复性能问题。
- 概念并不新：Google 早在 2010 年就发表了《Google-Wide Profiling: A Continuous Profiling Infrastructure for Data Centers》，论证了把持续剖析加入应用的价值。
- 文中判断持续剖析已成为可观测性栈的组成部分，并引用 CNCF CTO Chris Aniszczyk、Grafana 的 Carl Bergquist、Honeycomb 的 Liz Fong-Jones 等人的观点，以及 Michael Hausenblas 在 AWS 发起的一项投票作为佐证。
- 与后端语言无关的存储引擎是 Pyroscope 的关键设计：rbspy、eBPF、Memray 等任意 profiler 的数据都能推入、压缩、存储并高效查询。
- Pyroscope 开源、免费，支持多语言、临时（ad-hoc）剖析与 profile 分享；作者建议从 GitHub `examples` 目录里最贴近自己场景的 docker 示例起步。
- 适用于任何规模：理解资源利用率并据此调整分配，可以决定一个组织是「用户和员工都满意」还是「所有人都在救火」。

## 导读

这篇文章回答的是「profiling 和持续剖析差在哪，为什么现在值得关注」。作者从自己在前端做性能优化的经历讲起，把持续剖析拆成两层：一层是技术定义（加上时间维度的剖析），一层是行业动向（Google 的论文、厂商的产品、从业者的判断）。后半段是 Pyroscope 的定位说明——开源、语言无关的存储引擎、易上手的 UI。读完你会知道持续剖析解决哪一类问题，以及它和你在浏览器 devtools 里点开 profiler 的那次体验有什么本质区别。

---

我从在 Grafana 做前端开发的经历出发，对开源性能监控并不陌生。我曾是负责 Grafana 整体用户体验的团队成员之一，性能是其中的关键考量。在这个过程中，我了解到一种叫剖析（profiling）的调试技术，用于监控应用性能，从此就喜欢上了它。

### 什么是持续剖析

「剖析」（profiling）是一种动态分析程序复杂度的方式，比如 CPU 利用率，或函数调用的频率与耗时。借助剖析，你可以精确定位应用的哪些部分消耗了最多资源。「持续剖析」（continuous profiling）是剖析更强大的版本，它增加了时间这个维度。通过理解系统资源随时间的变化，你就能定位、调试并修复与性能相关的问题。

作为前端开发者，我对剖析的经验仅限于浏览器。但在学习过程中，我发现了一种令人兴奋的新剖析模式——持续剖析。就像你用开发者控制台里的 profiler 理解前端性能问题一样，持续剖析让你可以对各种语言的服务端做 7×24 的剖析，并理解任意特定时刻的资源使用情况。

虽然持续剖析对许多人来说很新，但它的概念实际上相当古老。2010 年，Google 发表了一篇题为[《Google-Wide Profiling: A Continuous Profiling Infrastructure for Data Centers》](https://research.google/pubs/pub36575/)的论文，论证了把持续剖析加入应用的价值。

### 持续剖析的行业 traction

此后，许多主流性能监控方案也陆续推出了持续剖析产品。随着时间推移，持续剖析这个领域越来越热，各类公司/VC 更频繁地对持续剖析做出重大投入，以满足这类监控的需求。

对持续剖析感到兴奋的不只是大型云厂商和风险投资人，我们的行业领袖同样对它充满热情！

CNCF（Cloud Native Computing Foundation）CTO Chris Aniszczyk 认同持续剖析是可观测性栈不可或缺的一部分。

AWS 解决方案工程负责人 Michael Hausenblas 的[这项投票](https://twitter.com/mhausenblas/status/1462047847776407556?s=20&t=a9a2tnE9ULgIiMqHYamy5Q)很好地证明了持续性能剖析正在成为大多数工程团队的文化。

就连 Grafana 的首席工程师 Carl Bergquist 也预测，广受欢迎的 FOSDEM 大会未来会出现更多剖析相关的演讲。

而且像 Honeycomb 首席开发者布道师 Liz Fong-Jones 一样，技术圈里许多人都对持续剖析「议论纷纷」！

**简而言之，持续剖析是应用性能评估的未来**

### 用 Pyroscope 做持续剖析

在 Pyroscope，我们实际上[用 Pyroscope 剖析自己的服务器](https://pyroscope.io/blog/profile-continuous-profiler/)，并发现了很多剖析帮我们节省大量时间和金钱、定位性能问题的案例。话虽如此，*在任何组织里*，理解资源利用率并据此高效分配，都可能决定一家公司是「用户（和员工）都满意的健康状态」，还是「所有人四处救火、最终用户受苦」的混乱状态。

在这些情形下，没有比持续剖析更好的工具来成为那个改变局面的因素。无论你在组织里承担什么职能，把持续剖析纳入可观测性栈都仍然非常有价值。

Pyroscope 还提供多语言支持、临时剖析、profile 分享等功能！

### Pyroscope 的独特之处

Pyroscope 是开源的，这意味着它比云厂商的 profiler 更容易上手试用。Pyroscope 的[自研存储引擎](https://pyroscope.io/docs/storage-design/)与语言无关，因此*任何剖析数据*——从 [rbspy](https://rbspy.github.io/) 到 [eBPF](https://ebpf.io/)，乃至 Bloomberg 的 [Memray](https://bloomberg.github.io/memray/) 这样的新 profiler——都可以轻松地把数据发给 Pyroscope，并被高效压缩、存储和查询。

下图示意这条链路：

{{< figure src="/images/posts/cncf/215-what-is-continuous-profiling/01-pipeline.svg" caption="持续剖析的数据链路：任意语言的 profiler 把采样结果推给服务端，由语言无关的存储引擎压缩落盘，查询侧再按时间与标签回溯热点。" >}}

Pyroscope 在设计上也力求让所有人都容易使用。特别是 Pyroscope 的 UI，目标就是让任何人都能直观地上手、分析和理解 profile。

无论你是在小规模还是企业级场景下运行，持续剖析的能力都能快速、轻松地降低基础设施成本并提升可伸缩性。借助 Pyroscope，你可以构建高性能应用，提升客户满意度，把价值返还给业务。

> 💡 **译注**：为什么「与语言无关的存储引擎」值得单独强调？绝大多数 profiler 的输出格式都与运行时强绑定：Go 的 pprof、Ruby 的 rbspy、Python 的 Memray 各自有自己的栈帧表示与符号体系。如果存储层按某种格式建模，换一种语言就得重写一遍摄入与查询路径。Pyroscope 把「profile 的结构」抽出来作为通用模型，语言差异被压缩在采集器一侧——这才是它能同时接纳 eBPF 与 Memray 的原因。

### 如何开始用 Pyroscope

作为一名本身对剖析相对新手的开发者，我上手持续剖析最简单的方式就是安装 pyroscope。想学习如何在你的代码或应用中使用持续剖析，我建议你运行 [GitHub 上 examples 目录里](https://github.com/pyroscope-io/pyroscope/tree/main/examples)最贴近你场景的 docker 化示例，或者看看[这里的安装指南](https://pyroscope.io/docs/installing-pyroscope-overview/)。

Pyroscope 提供了一些有用的功能，让剖析变得有趣且令人兴奋。借助 Pyroscope，我能够理解我的应用、服务器和代码是如何运行的。最棒的是，我可以免费使用 Pyroscope——它完全免费！

如果你在上手过程中需要帮助，加入[社区 slack](https://pyroscope.io/slack)，或者在 [Github](https://github.com/pyroscope-io/pyroscope) 和 [Twitter](https://twitter.com/PyroscopeIO) 上关注 Pyroscope！

---

## 总结

- **持续剖析补的是时间维度，不是精度维度。** 单次剖析已经能告诉你「哪个函数最热」，持续剖析的价值在于把这个视角拉长，看出「什么时候变热的、什么时候变冷的」，从而区分偶发抖动和持续劣化。
- **它的成本主要在采集与存储，不在查询。** 采样频率越高、保留时间越长，开销越大；生产环境通常用较低的采样频率换取长期留存，需要精确定位时再开临时剖析。
- **这篇是 2022 年的社区投稿，带明显的产品推广色彩。** 文中关于行业趋势的判断来自若干从业者的观点与一条投票，不是系统性调研，读者宜把它当作「当时的风向」而非结论。
- **容易踩的坑：把 profile 当成 trace 用。** profile 是聚合后的资源归因（哪个函数花了多少 CPU/内存），没有单次请求的因果链；排查「这一条慢请求卡在哪」要靠 trace，profile 回答的是「整体上钱花在哪」。
- **上手路径很轻。** 跑一个 docker 示例就能拿到第一份 profile，比搭一套完整的可观测性后端门槛低得多。

一句话概括：持续剖析把「性能优化」从一次性排查变成一项可以长期观察的基础设施指标。
