# Grafana 迎来 Sentry 数据源插件：把代码级问题带进统一视图

> 原文标题：Introducing the Sentry data source plugin for Grafana
> 原文链接：https://grafana.com/blog/introducing-the-sentry-data-source-plugin-for-grafana/
> 发布日期：2021-12-17
> 原文作者：Jay Goodson

---

## 核心要点

- Grafana Labs 与 Sentry 合作发布 Sentry 数据源插件，可免费安装，把代码级错误与性能问题数据接进 Grafana。
- Sentry 的核心价值是聚合：50,000 条错误会被归并成少数几个 issue，并附带引入错误的 commit、设备类型、release 版本、代码负责人等上下文。
- 插件暴露两类数据：Sentry 的 issue 列表与 organization 统计，可与基础设施指标、支持工单、Snowflake 里的业务数据放进同一张 dashboard。
- 官方示例把 Sentry 的错误率与 Snowflake 中已成交订单的销售数据并排，用来判断网站故障是否影响成交转化。
- 该插件由 Grafana Labs 维护，是 Grafana「大帐篷（big tent）」数据源策略的延续；Sentry 与 Grafana 同为开源项目。

## 导读

这是一篇产品发布公告，回答的问题很具体：团队已经用 Grafana 看指标和日志，代码层的异常该不该也搬进来一起看？答案是肯定的，理由不在于多一个面板，而在于「错误率」和「业务结果」放在同一屏才能看出因果。文章先解释 Sentry 如何把海量原始错误压成可处理的问题列表，再说明与 Grafana 组合后的实际用法，最后给出一个零售场景的示例 dashboard。读完你能判断这个插件适不适合自己的排障流程，以及接入的代价。

---

我们很高兴地宣布，Grafana 新增了 [Sentry 数据源插件](https://grafana.com/grafana/plugins/grafana-sentry-datasource/?pg=blog&plcmt=in-text)。Grafana Labs 与代码可观测性平台 [Sentry](https://sentry.io/) 合作，帮助开发团队在整个技术栈范围内看到真正重要的问题、更快地解决它们——从而打破数据孤岛、带信心地交付。

![Sentry 数据源插件在 Grafana 中的示例面板](https://a-us.storyblok.com/f/1022730/231ab618ee/sentry-plugin-dashboard.png)

## Sentry 是什么？

Sentry 是一个代码可观测性平台。凭借按优先级排序的视图、实时告警和深入的问题上下文，Sentry 让开发者获得应用代码级的可见性：看到真正要紧的崩溃、变慢和报错；凭借可执行的细节更快解决它们；并从历史趋势中学习，持续优化代码健康度。

![Sentry 的 issue 视图：崩溃、变慢与错误按影响范围排序](https://a-us.storyblok.com/f/1022730/bbcbde33bd/sentry-plugin-alerting.png)

上手 Sentry 很简单：只要往项目里加一小段代码，Sentry 就会开始采集你关心的事件信息，比如错误与性能问题。

随后 Sentry 会把这些事件智能地归组为 issue。于是你面对的不再是 50,000 条报错，而是应用中造成这些报错的少数几个 issue，并且每个 issue 都带有详细上下文：引入错误的那个 commit、设备类型、release 版本、代码负责人，以及问题发生前的用户操作与函数调用链。这样你就能更快地分派、排查和解决问题。

它的能力非常强；而且和 Grafana 一样，Sentry 是开源的，被数百万人用来理解发生在成百上千个平台上的数十亿个事件。

## 为什么要把 Sentry 和 Grafana 放在一起？

把 Sentry 的 issue 数据，与基础设施健康状况、支持工单等其他工具的信息一起汇总到 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 的单一视图中，你就能更快地发现并监控关键问题、衡量团队效能，并持续学习如何改善应用健康度与团队交付速度。这意味着更开心的开发者和更开心的用户。

## 开始使用

今天你就可以免费安装 [Sentry 插件](https://grafana.com/grafana/plugins/grafana-sentry-datasource/?pg=blog&plcmt=in-text)，开始可视化你的 Sentry issue 与组织统计数据。

举个例子：下面是一家线上五金店的示例 dashboard。既然我们可以把 Sentry 的错误率与存在 [Snowflake](https://grafana.com/grafana/plugins/grafana-snowflake-datasource/?pg=blog&plcmt=in-text) 数据仓库里的成交数据放在一起，就能很快判断网站问题是否正在影响成交率。

![错误率与成交数据并排：可以直接看出网站故障是否拉低转化](https://a-us.storyblok.com/f/1022730/de6acec28f/sentry-plugin-hardware-example.png)

随着 Sentry 加入 Grafana 的[「大帐篷（big tent）」](https://grafana.com/blog/2021/11/08/the-18-most-popular-data-source-plugins-for-grafana-in-2021/?pg=introducing-the-sentry-data-source-plugin-for-grafana&plcmt=in-text)，用户可以把 Sentry 中的关键数据与自己的其他可观测性数据并列查看——无论是存放在其他系统里的指标与日志提供的额外上下文，还是 Snowflake 这类数据仓库中的业务数据。

> 💡 **译注**：为什么把「错误」和「成交」画在一张图上，比多做一个 Sentry 面板更有意义？因为这两类数据的采样节奏天然不同：指标是等间隔的数值序列，错误是稀疏的事件流。Grafana 的数据源插件把 issue 侧的聚合结果也表达成时间序列，才让两者能在同一条时间轴上对齐、在同一套阈值告警下比较。这也解释了为什么插件要暴露「org 统计」而不只是 issue 列表——只有可时间化的数字才能参与联动与告警，纯事件列表只能看，不能算。

感谢 Sentry 团队与我们合作！Grafana Labs 承诺继续这一合作并维护该插件，我们也期待加入更多功能、与 Sentry 一起成长。

*想进一步了解 Grafana 的 Sentry 插件，请[立即报名](https://grafana.com/go/webinar/code-observability-with-sentry-plugin/?pg=blog&plcmt=in-text)我们与 Sentry 在 2022 年 1 月 13 日联合举办的免费网络研讨会。*

## 总结

- **定位**：这不是又一个「把日志搬进 Grafana」的插件，而是把 Sentry 已经归组好的 issue 与组织统计变成可查询、可时间化的数据源，重点是联动而非展示。
- **适用边界**：适合已经在用 Sentry 且排障需要跨系统对照的团队；如果错误只在 Sentry 里看、不需要和指标或业务数据同屏，插件的增量价值有限。
- **优势在归并**：50,000 条错误压成少数 issue，并自带 commit、release、代码负责人等上下文，这层归并发生在 Sentry 侧，Grafana 侧拿到的已经是收敛结果。
- **容易踩的坑**：issue 数据的「稀疏」特性会让它在等间隔的指标面板里显得断断续续，配图时不要用同一套阈值告警去套两类数据；另外 Snowflake 类业务数据的口径（如「已成交」的定义）需要与错误率的统计窗口对齐，否则相关性会被误读。
- **维护归属**：插件由 Grafana Labs 维护，属于官方「大帐篷」策略的一部分，长期支持有保障。
