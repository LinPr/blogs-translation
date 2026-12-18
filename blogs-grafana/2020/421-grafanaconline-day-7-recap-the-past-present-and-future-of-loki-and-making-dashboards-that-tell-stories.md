# GrafanaCONline 第七天回顾：Loki 的过去、现在与未来，以及让 dashboard 讲故事

> 原文标题：GrafanaCONline Day 7 recap: The past, present and future of Loki, and making dashboards that tell stories
> 原文链接：https://grafana.com/blog/grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories/
> 发布日期：2020-05-23

---

## 核心要点

- 这场 Loki 演讲紧接 [Loki v1.5.0 发布](https://grafana.com/blog/2020/05/20/loki-v1.5.0-released-with-no-more-dependency-on-a-separate-index-store/)之后，由 Loki tech lead Ed Welch 与 maintainer Cyril Tovena 主讲。
- 内容分三段：项目历史、当前新特性、以及下一步计划——包括 40GB/s 量级的查询并行化测试和 LogQL 查询语言的扩展。
- Julien Pivotto（Inuits 开源顾问、Prometheus maintainer）主讲 Powerful graph representations in Grafana，强调 dashboard 要给「很多人」读得懂，而不只是给作者自己看。
- 他给出的方法是针对不同场景选不同的可视化形式，并用 Grafana 的高级功能降低阅读门槛。
- 第三周从周二开始，首两场是 Dominik Prokop 的 Grafana plugins 与 Matti Paksula 的 Chrome browsing data to Grafana。

## 导读

这是 GrafanaCONline 第七天的回顾，两场演讲恰好一头一尾：Ed Welch 和 Cyril Tovena 讲 Loki 这个项目的来路与去向，Julien Pivotto 讲 dashboard 这种产物的表达质量。前者的信息密度在数字上——1.5.0 刚刚发版，查询并行化已经在按 40GB/s 的量级做测试，LogQL 还要继续扩。后者没有新功能，讲的是一件更难量化的事：一张图被陌生人打开时能不能直接读懂。读完你会知道 2020 年年中 Loki 的技术重心在哪，以及「让 dashboard 讲故事」这句口号落到具体操作上是什么。

---

GrafanaCONline 正在直播！希望你能赶上我们全部的精彩[线上场次](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories&plcmt=in-text#schedule)。

如果你还没跟上这些演讲，这里是会议第七天你错过内容：

## Loki 的未来（以及过去与现在）

作为 [Loki v1.5.0 发布](https://grafana.com/blog/2020/05/20/loki-v1.5.0-released-with-no-more-dependency-on-a-separate-index-store/?isource=blog&pg=grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories&plcmt=in-text)的完美后续，Loki tech lead Ed Welch 与 Loki maintainer Cyril Tovena 联袂带来一场演讲，讲这个项目的历史、当下有什么新东西、以及接下来是什么——包括 40GB/s 量级的查询并行化测试，以及 LogQL 查询语言的扩展。

> 💡 **译注**：把「40GB/s」和「LogQL 扩展」放在一起看，能看出 Loki 当时的两条主线。Loki 的索引只存标签、日志正文压进对象存储，这个设计让写入极为便宜，代价是查询必须真的去扫 chunk——所以查询性能几乎完全取决于「能不能把一次查询拆到足够多的并行任务上」。40GB/s 说的是扫描吞吐能力，不是单查询延迟；它的意义在于大范围时间窗的 grep 从「等几分钟」变成「等几秒」。而 LogQL 的扩展是另一侧：既然扫描这么贵，就要让用户尽可能在扫描阶段多过滤、少回传，语法上多出来的能力本质上都是在减少需要解压和传输的字节数。

点此查看他们的演讲[这里](https://grafana.com/go/grafanaconline/loki-future/?isource=blog&pg=grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories&plcmt=in-text)。

## 用 dashboard 讲故事

Inuits 的开源顾问、同时也是 Prometheus maintainer 的 Julien Pivotto 讨论了 Grafana 中图形表达的力量。他强调，让 dashboard 讲故事、并且能被许多不同的人读懂，这一点非常重要。随后他分享了如何用 Grafana 的高级功能为不同情境做可视化、并让它们易读的技巧。

点播完整演讲在[这里](https://grafana.com/go/grafanaconline/powerful-graph-representations-in-grafana/?isource=blog&pg=grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories&plcmt=in-text)。

## 第三周从周二开始，场次如下

- [Grafana plugins](https://grafana.com/go/grafanaconline/grafana-plugins/?isource=blog&pg=grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories&plcmt=in-text)，演讲者是 Grafana Labs 软件工程师 **Dominik Prokop**

- [Chrome browsing data to Grafana — as you browse](https://grafana.com/go/grafanaconline/chrome-browsing-data-to-grafana-as-you-browse/?isource=blog&pg=grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories&plcmt=in-text)，演讲者是 [supervisor.com](http://supervisor.com) CTO **Matti Paksula**

别忘了，活动期间你可以在 Slack 上和 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

完整日程见[这里](https://grafana.com/about/events/grafanacon/2020/?pg=grafanaconline-day-7-recap-the-past-present-and-future-of-loki-and-making-dashboards-that-tell-stories&plcmt=in-text#schedule)。

---

## 总结

- **1.5.0 与「Loki 的未来」是一次连贯叙事**：演讲紧接发版，讲的历史和下一步都能在刚刚发布的版本里找到落点，而不是空谈路线图。
- **40GB/s 是扫描吞吐，不是查询延迟**：理解 Loki「只索引标签、正文进对象存储」的前提，才能正确解读这个数字对应的用户收益。
- **LogQL 扩展的方向是「少传数据」**：新增语法能力大多服务于在扫描阶段多做过滤，这与 Loki 的成本结构直接相关。
- **「让 dashboard 讲故事」是可操作的**：Pivotto 的做法是按场景选图形、用高级功能压降阅读门槛，前提是承认读者不是作者本人。
- **两场演讲的分工**：一场在优化「数据怎么被存和查」，一场在优化「结果怎么被读懂」——这正是可观测性两端最容易各自失焦的地方。
- 一句话：第七天先看 Loki 怎么把日志查得更快，再看 dashboard 怎么让人看得懂。

