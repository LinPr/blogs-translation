# GrafanaCONline 第十天回顾：Grafana Cloud Graphite 与 Metrictank 的新进展

> 原文标题：GrafanaCONline Day 10 recap: what’s new in Grafana Cloud Graphite and Metrictank
> 原文链接：https://grafana.com/blog/grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank/
> 发布日期：2020-05-30

---

## 核心要点

- 第十天的主场是 Grafana Cloud Graphite（及 Metrictank），新特性集中在三块：meta tags、series Lineage、查询性能优化。
- meta tags 让大规模环境下按标签筛选 series，而不再依赖点分路径的命名约定。
- series Lineage 与 Grafana 打通，用来回答「这条返回的 series 是从哪些原始 series 聚合/派生出来的」，是排查查询问题的入口。
- 查询性能侧讲了 request performance metadata、aggregators 和 normalization 三件事。
- ML6 用 Grafana + 机器学习帮 Accolade Wines 在头六个月做到 200% ROI，减少财务损失约 £75,000。

## 导读

这是 GrafanaCONline 第三天、也是最后一周的日程回顾，回答的是「昨天错过了什么、今天还赶得上什么」。技术含量最高的一场是 Dieter Plaetinck 讲 Grafana Cloud Graphite 与 Metrictank 的新特性，本质上都在解决同一个问题：当 series 数量大到无法靠命名约定管理时，怎么找到、怎么定位、怎么查得更快。读完你会知道 meta tags、Lineage、aggregators 各自填的是哪个坑，也能顺带看到一个把 Grafana 用在酒庄减损上的远程案例。当天还有两场：文档团队讲「单一事实来源」，CEO 与人事负责人闭幕。

---

欢迎来到 GrafanaCONline 的第三周、也是最后一周！希望你能赶上今天的[最后一天线上分享](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text#schedule)。

如果你没来得及看昨天的场次（或者想再看一遍），以下是大会第十天你错过的东西：

## Grafana Cloud Graphite 和 Metrictank 有什么新东西

Grafana Labs 首席软件工程师 [Dieter Plaetinck](https://grafana.com/blog/2019/11/08/meet-the-grafana-labs-team-dieter-plaetinck/?pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text) 介绍了 [Grafana Cloud Graphite](https://grafana.com/docs/grafana-cloud/hosted-metrics/graphite/?isource=blog&pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text)（以及 Metrictank）的几个重要新特性，包括：meta tags 以及如何在大规模环境下用好它；用 series Lineage 及其 Grafana 集成来诊断查询问题；以及通过 request performance metadata、aggregators 和 normalization 来优化查询性能。

完整网络研讨会看[这里](https://grafana.com/go/grafanaconline/whats-new-with-graphite-and-metrictank/?isource=blog&pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text)。

> 💡 **译注**：Graphite 体系里 series 的身份就是一个点分路径字符串（`servers.web01.cpu.user`），要按「哪个集群、哪个 region」筛选，只能靠人去遵守命名约定。规模一大，这套约定必然被破坏，而且历史数据改不回来。meta tags 把维度从路径里拆出来变成独立索引，代价是索引体积和写入开销——这正是它只在「大规模环境」才有意义的原因。Series Lineage 解决的是另一半问题：一条聚合后的 series 其数值异常时，你得能倒推是哪些原始 series 贡献的，否则只能挨个试。

## 用 Grafana 和机器学习减少葡萄酒浪费

你知道 Grafana 和好酒很搭吗？[机器学习公司 ML6](https://grafana.com/blog/2020/04/20/how-ml6-used-grafana-to-deliver-a-200-roi-for-accolade-wines/?pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text) 在与客户 Accolade Wines 合作时就发现了这一点。Accolade Wines 是一家屡获殊荣的澳大利亚葡萄酒生产商，目标是降低其全球运营中产生的浪费。ML6 团队负责人 Rebecca Brooke 和 ML6 高级机器学习工程师 Jeffrey Hagen 讲述了他们如何用 Grafana 和机器学习减少葡萄酒浪费，并在头六个月为 Accolade Wines 带来 200% 的投资回报，把公司的财务损失估计降低了 £75,000。

完整演讲看[这里](https://grafana.com/go/grafanaconline/reducing-wine-waste-with-grafana-and-machine-learning/?isource=blog&pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text)。

## 今天的场次

- [社区与文档](https://grafana.com/go/grafanaconline/community-and-documentation/?isource=blog&pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text)，讲者 Grafana Labs 高级技术文档工程师 **Diana Payton**，时间 9:30am PT / 12:30 ET / 16:30 UTC
- [Grafana Labs 的人与业务，暨闭幕](https://grafana.com/go/grafanaconline/the-business-of-grafana-labs-conference-closing/?isource=blog&pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text)，讲者 Grafana Labs 联合创始人兼 CEO **Raj Dutt** 与 Grafana Labs 人事运营副总裁 **Alice Farrell**，时间 10:30am PT / 1:30pm ET / 17:30 UTC

别忘了，活动期间你可以在 Slack 上与 Grafana 社区交流，并获取 Grafana Labs 团队的最新动态。在[这里](https://slack.grafana.com/?pg=grafanaconline-day-10-recap-whats-new-in-grafana-cloud-graphite-and-metrictank&plcmt=in-text)注册，然后加入 `#grafanaconline` 频道。

---

## 总结

- **三条新特性对应三个不同层次的痛点**：meta tags 管「怎么找到 series」，Lineage 管「异常了怎么倒推」，aggregators / normalization 管「怎么少算一点、算快一点」。它们不是同一件事的三个选项。
- **meta tags 的价值与规模强相关**：series 只有几千条时，点分路径命名约定够用；到了百万级、多团队共用一套 Graphite 时，标签索引才是唯一可运维的方案，代价是额外的索引成本。
- **Lineage 是排障工具，不是查询加速工具**：它解决的是「这条曲线为什么长这样」，别指望它让查询变快。
- **案例数字来自厂商自述**：200% ROI、£75,000 都是 Accolade Wines 与 ML6 的口径，没有披露测算方法，引用时注意这一点。
- 一句话：这一场讲的是 Graphite 从「靠命名约定活着」转向「靠索引和血缘活着」。
