# GrafanaCONline 2021 议程公布

> 原文标题：Introducing the GrafanaCONline 2021 lineup
> 原文链接：https://grafana.com/blog/introducing-the-grafanaconline-2021-lineup/
> 发布日期：2021-05-07

---

## 核心要点

- GrafanaCONline 2021 于 6 月 7 日至 17 日举行，共 30 多场 session、70 位讲者，全部来自线上。
- 时点是 Grafana 8.0 发布前夕，官方专场会专门深挖 8.0 的新功能。
- Grafana 的活跃安装量已超过 70 万；今年嘉宾演讲申请量比去年增长 90%。
- 面向社区的议程跨度极大：从国际空间站的紫外传感器、到 NBA TopShot 背后的 Dapper Labs 全栈可观测性。
- 去年的 Grafana、Prometheus、Loki workshop 场场爆满，今年直接扩了容量。
- 注册免费，完整日程已可查阅。

## 导读

这篇是 GrafanaCONline 2021 的议程公告，回答的是「今年这场大会有什么值得看」。结论是内容分两条线：Grafana Labs 官方给出 Grafana 8.0 的深度拆解和扩容后的 workshop，社区侧则拿出两个极端案例——太空里的传感器和 NFT 平台的全栈观测。数字上有两个可参考的坐标：70 万活跃安装量、嘉宾申请量同比 +90%。读完你能判断该不该腾出 6 月 7–17 日这段时间，以及哪些 session 需要提前占位。

---

我们正在为即将发布的 Grafana 8.0 做准备，同时也在筹办史上最大的一场 Grafana 社区大会！今年的 [GrafanaCONline](https://grafana.com/about/events/grafanacon/2021/) 将于 6 月 7 日至 17 日举行，包含 30 多场 session、70 位来自世界各地的讲者。Grafana 的活跃安装量已超过 700,000，而今年嘉宾演讲的申请量相比去年增长了 90%——过去一年大家在 Grafana 里做出来的东西，让我们非常惊讶！

从用 Grafana 监测疫情的经济影响、到保护国际空间站的部分设施，再到高性能计算和超大规模 IT 基础设施，这份议程对每个人都有可看之处。希望你和我们一样期待！话不多说，下面是内容预告。

## 来自 Grafana Labs 团队

### [开场 keynote](https://grafana.com/go/grafanaconline/2021/keynote/)

在 GrafanaCONline 2021 的正式开场，我们会回顾过去一年、为社区喝彩、分享在野外发现的那些 dashboard，做一些令人兴奋的发布，并预告接下来的方向。

### [Grafana 8.0](https://grafana.com/go/grafanaconline/2021/grafana-8/)

Grafana 团队会深入讲解我们最新大版本里所有令人兴奋的新功能。

> 💡 **译注**：把 8.0 的专场放在大会中段而不是结尾，是有讲究的——8.0 是 Grafana 从「可视化面板工具」转向「统一可观测性平台」的关键版本（告警统一、Loki/Alerting 深度整合、实时流式能力都在这一代成形）。官方选择在用户大会而不是发布博客里做深度拆解，等于把「怎么用」和「为什么这么设计」一起交付。对使用者来说，这场通常是判断要不要升级的最可靠依据。

### [Workshops，workshops，还是 workshops！](https://grafana.com/about/events/grafanacon/2021/workshops/)

我们在 ObservabilityCON 上办的 Grafana、Prometheus 和 Loki workshop 很快就报满了！今年的 GrafanaCONline 我们扩大了容量，让社区里更多人能学会怎么上手 Grafana Stack。

## 来自社区

### [太空中的一年：用 Grafana 分析国际空间站上的紫外传感器](https://grafana.com/go/grafanaconline/2021/year-in-space-iss/)

你怎么测量紫外线对国际空间站的影响？当然是用 Grafana。在这场「脱离地球」的 session 里，你会看到整整一年时间里，数据是如何从国际空间站上的传感器直接流入地球上的 Grafana dashboard，以及这次任务究竟得出了什么研究结论。

> 💡 **译注**：这个案例有意思的地方不在「Grafana 能画太空数据」，而在链路：传感器 → 空间站本地采集 → 下行链路 → 地面接收 → 时序库 → dashboard，中间任何一环断了数据就有空洞。所以这场分享本质上是在讲「高延迟、间歇连通环境下的可观测性」，和常规数据中心里的场景差别很大，值得一听的是他们怎么处理断连与补数。

### [精简高效、覆盖全规模的监控机器：任意规模下的 Grafana](https://grafana.com/go/grafanaconline/2021/dapper-labs-grafana-cloud/)

你知道 Dapper Labs 的全栈可观测性方案跑在 Grafana Cloud 上吗？也就是说，如果你玩过 NBA TopShot 或任何一款 NFT，它能正常运行，背后靠的就是 [Grafana Cloud](https://grafana.com/products/cloud/)。来听听 Grafana Loki、Grafana Tempo 和 [Cortex](https://grafana.com/oss/cortex/) 是如何把 logs、metrics、traces 汇聚成 Dapper 的核心可观测性栈的。

## GrafanaCONline 见！

全世界 Grafana 粉丝等待的时刻到了：去看 [GrafanaCONline 2021 完整日程](https://grafana.com/about/events/grafanacon/2021/sessions/)！如果还没注册，[现在就免费注册](https://grafana.com/about/events/grafanacon/2021/)。

---

## 总结

- **这是一场 8.0 的前哨战**：官方专场直接拆解大版本新功能，判断「要不要升级、什么时候升」看这一场最省时间。
- **规模信号比议程本身更值得注意**：70 万活跃安装、嘉宾申请量同比 +90%，说明 Grafana 的用户基数和使用深度在这一年里有明显跃迁。
- **社区案例的两个极端很有代表性**：国际空间站代表「受限网络 + 高延迟」场景，Dapper Labs 代表「云原生全栈 + 高并发业务」场景，两者都用同一套 Loki/Tempo/Cortex 组合，说明这套栈的适配面确实宽。
- **workshop 要尽早占位**：去年的教训是 Grafana、Prometheus、Loki 三个 workshop 都报满，今年虽扩容但仍按先到先得。
- 一句话：6 月 7–17 日，30 多场 session，全部免费线上——这是一年里了解 Grafana 生态最集中的窗口。
