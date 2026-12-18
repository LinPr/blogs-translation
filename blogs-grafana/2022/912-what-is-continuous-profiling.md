# 什么是持续性能分析（Continuous Profiling）？

> 原文标题：What is continuous profiling?
> 原文链接：https://grafana.com/blog/what-is-continuous-profiling/
> 发布日期：2022-04-28

---

## 核心要点

- 「Profiling」是分析程序复杂度的动态方法（CPU 占用、函数调用频次与耗时）；「持续性能分析」在它之上加了**时间维度**，7×24 小时对服务采样，从而能回答「某个时刻资源到底被谁吃了」。
- 概念并不新：Google 早在 2010 年就发表了 *Google-Wide Profiling: A Continuous Profiling Infrastructure for Data Centers*，论证了在数据中心级别持续采集 profile 的价值。
- 行业侧已有共识雏形：CNCF CTO Chris Aniszczyk 说它是可观测性栈不可分割的一部分，AWS 的 Michael Hausenblas 则用投票指出 profiling 正在成为工程团队的日常实践——两人发声时间都在 2021 年底。
- Pyroscope 的差异点是**语言无关的存储引擎**：rbspy、eBPF、Bloomberg 的 Memray 等各来源的 profile 都能压缩、存储、查询，不绑定某一种语言。
- 上手成本低：装 Pyroscope + 跑 examples 目录里对应语言的 Docker 示例即可，同时提供多语言支持、临时（ad-hoc）profiling、profile 分享。

## 导读

这篇文章是 Pyroscope 团队（Grafana Labs 于 2023 年收购 Pyroscope）写的一篇科普：profiling 与 continuous profiling 到底差在哪，为什么这个 2010 年就有的想法在 2022 年突然成了热点，以及它凭什么值得进你的可观测性栈。作者从自身「前端开发者只会用浏览器 profiler」的经历出发，落到一个具体结论：只有把 profile 按时间连续采集下来，「服务器在某个特定时刻为什么慢」这个问题才有答案。

---

*本文最初发表于 [pyroscope.io](http://pyroscope.io)，作者为 Uchechukwu Obasi 和 Ekaterina Patrice。Grafana Labs 已于 2023 年收购 Pyroscope。*

我们俩都是从 Grafana 的前端开发者转过来的，对开源性能监控并不陌生。我们曾是负责 Grafana 整体用户体验的团队成员，而性能是其中最关键的考量之一。在这个过程中，我们了解到一种叫 profiling 的调试技术，用来监控应用性能，从此就爱上了它。

## 什么是持续性能分析？

「Profiling」是一种动态分析程序复杂度的方法，比如 CPU 利用率，或者函数调用的频次与时长。借助 profiling，你可以精确定位应用里哪些部分在消耗最多的资源。「持续性能分析」（continuous profiling）是 profiling 的一个更强大的版本，它**增加了时间这一维度**。通过理解系统资源随时间的变化，你才能定位、调试并修复与性能相关的问题。

作为前端开发者，我们对 profiling 的经验仅限于浏览器。但我们发现了一种令人兴奋的新 profiling 模式——持续性能分析。就像你用 dev console 里的 profiler 去理解前端性能问题一样，持续性能分析让你能对多种语言的服务做 7×24 小时的 profiling，并理解任意特定时刻的资源使用情况。

虽然持续性能分析对很多人来说还很新，但它的概念其实相当古老。2010 年，Google 发表了一篇论文 [「Google-Wide Profiling: A Continuous Profiling Infrastructure for Data Centers」](https://research.google/pubs/google-wide-profiling-a-continuous-profiling-infrastructure-for-data-centers/)，论证了为应用加上持续性能分析的价值。

## 持续性能分析的行业势头

自那以后，许多主流性能监控方案也陆续推出了持续性能分析产品。随着时间推移，持续性能分析这个领域越来越热，各家公司和 VC 为了跟上这类监控的需求，正在更频繁地对它做出重大投入。

![持续性能分析的发展时间线](https://a-us.storyblok.com/f/1022730/c14d37663a/continuous-profiling-timeline.png)

对持续性能分析感到兴奋的不只是大型云厂商和风投，行业领袖们同样热情高涨！

> 「关于持续性能分析的现状」，@mhausenblas 的一篇好文——大概是时候更新云原生全景图，加上这一类可观测性了 <https://t.co/5NCjYbIU44>
>
> —— Chris Aniszczyk (@cra@macaw.social) (@cra)，2021 年 12 月 23 日

云原生计算基金会（CNCF）CTO Chris Aniszczyk 也认同，持续性能分析是可观测性栈不可或缺的一部分。

> 你在 Kubernetes 集群里采集的是哪些信号类型（基础设施级还是工作负载级）？#Kubernetes #monitoring
>
> —— Michael Hausenblas (@mhausenblas)，2021 年 11 月 20 日

AWS 解决方案工程负责人 Michael Hausenblas 发起的这个投票，很好地证明了持续性能分析正在成为大多数工程团队文化的一部分。

> 我猜明年会有大量关于 profiling 的投稿，因为 parca、pyroscope 和 pixie 都在获得更多关注。
>
> —— Carl Bergquist (@CarlBergquist)，2022 年 2 月 6 日

就连 Grafana Labs 的首席工程师 Carl Bergquist 也预测，未来热门的 FOSDEM 大会上会出现更多关于 profiling 的议题。

**一句话概括：持续性能分析是应用性能评估的未来。**

## 用 Pyroscope 做持续性能分析

下图是持续性能分析的数据流——采样在进程内持续发生，因此历史任意时刻都能回查：

![持续性能分析的数据流：语言 SDK 或 eBPF agent 周期性采样，Pyroscope Server 按标签聚合后压缩落盘，UI 按时间范围查询火焰图。](/images/posts/grafana/912-what-is-continuous-profiling/01-profiling-flow.svg)

在 Pyroscope，我们确实在用 Pyroscope 分析自己的服务器，并且遇到过很多次这样的情形：profiling 帮我们找出性能问题，省下大量时间和金钱。话说回来，在任何组织里，理解资源利用率并由此做高效分配，可能就是「一家健康、用户（和员工）都开心的公司」与「一家混乱、所有人到处救火、用户受罪的公司」之间的差别。

在这些场合，没有什么工具比持续性能分析更能起到决定性作用。不管你在组织里承担什么职责，把持续性能分析放进可观测性栈都能带来实实在在的收益。

![持续性能分析给组织带来的收益](https://a-us.storyblok.com/f/1022730/38d0881e4f/continuous-profiling-benefits.jpg)

Pyroscope 还提供多语言支持、临时（ad-hoc）profiling、profile 分享等能力。

## Pyroscope 的独特之处

Pyroscope 是开源的，这意味着它比云厂商提供的 profiler 更容易上手试起来。Pyroscope 的[自研存储引擎](https://grafana.com/docs/pyroscope/latest/?pg=what-is-continuous-profiling&plcmt=in-text)是**语言无关**的，所以任何来源的 profiling 数据——从 [rbspy](https://rbspy.github.io/) 到 [eBPF](https://ebpf.io/)，甚至像 Bloomberg 的 [Memray](https://bloomberg.github.io/memray/) 这类新 profiler——都能方便地把数据发给 Pyroscope，并由它高效地压缩、存储和查询。

![多种来源的 profiling 数据汇入 Pyroscope](https://a-us.storyblok.com/f/1022730/a9da0cc004/pyroscope-agents.png)

Pyroscope 在设计上也力求人人都能用。尤其是 Pyroscope UI，被设计得足够直观，任何人都可以拿它来把玩、分析和理解 profile。

无论你在小规模还是企业级规模上运行，持续性能分析的能力都能快速且容易地降低基础设施成本、提升可伸缩性。借助 Pyroscope，你可以构建高性能应用，提升客户满意度，把价值重新带回你的业务。

> 💡 **译注**：这里「语言无关的存储引擎」是关键设计取舍。多数 profiler 把「采集格式」和「存储格式」绑在一起，换一种语言就得换一套后端；Pyroscope 的做法是把不同采样器（rbspy、eBPF、Memray……）产出的 profile 都归一到「按标签分组的调用栈 + 采样值」这一抽象上，压缩和查询只针对这个抽象做。附带的好处是能跨语言比较——Go 服务调 Python 服务的链路上，两边的火焰图可以用同一套标签对齐着看。

## 如何开始使用 Pyroscope

上手持续性能分析最简单的方式之一就是安装 Pyroscope。想了解如何在你的代码或应用里使用持续性能分析，我们建议你跑一跑 [GitHub 上的 examples 目录](https://github.com/grafana/pyroscope/tree/main/examples)里最贴近你场景的 Docker 化示例，或者看看[这里的安装指南](https://grafana.com/docs/pyroscope/latest/get-started/?pg=what-is-continuous-profiling&plcmt=in-text)。

如果上手过程中需要帮助，可以加入[社区 Slack](https://pyroscope.slack.com/join/shared_invite/zt-188djmr07-fGVF19hFTPZrLCFJAgwPyw#/shared-invite/email)，或者在 [GitHub](https://github.com/grafana/pyroscope) 上关注 Pyroscope！

---

## 总结

- **区别只在「时间」这一维**：单次 profiling 回答「现在哪里慢」，持续 profiling 回答「昨天 14:03 那次超时是不是因为这行代码」，后者才能和告警、事件对上时间。
- **它是第四种信号，不是 traces 的替代品**：traces 告诉你调用链上哪个环节慢，profiling 告诉你那个环节内部哪一行函数在消耗 CPU/内存——两者靠时间范围和标签关联，粒度不同、互补。
- **「老概念、新热度」的典型**：Google 2010 年就论证过，但直到 eBPF 让零侵入采集变便宜、容器化让常驻 agent 变可行，才真正铺开。
- **选型先看存储而非采集器**：语言无关的存储意味着你换语言、混语言都不必换后端；这也解释了 Pyroscope 为什么把「接受任意 profiler 的数据」当作核心卖点。
- **成本要先算清楚**：7×24 连续采样会产生持续的数据流，落盘前必须做聚合与压缩，否则 profiling 自己就会变成一笔可观的基础设施开销。

一句话概括：持续性能分析把「profiling 这一刻的快照」变成「可回查的性能历史」，让性能问题第一次能像指标一样被时间轴对齐着排查。
