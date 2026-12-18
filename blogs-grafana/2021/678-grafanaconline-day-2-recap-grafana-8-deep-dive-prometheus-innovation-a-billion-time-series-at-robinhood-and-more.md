# GrafanaCONline 第二天回顾：Grafana 8 深潜、Prometheus 创新、Robinhood 的十亿时序等

> 原文标题：GrafanaCONline Day 2 recap: Grafana 8 deep dive, Prometheus innovation, a billion time series at Robinhood, and more
> 原文链接：https://grafana.com/blog/grafanaconline-day-2-recap-grafana-8-deep-dive-prometheus-innovation-a-billion-time-series-at-robinhood-and-more/
> 发布日期：2021-06-11

---

## 核心要点

- Grafana 8.0 深潜场讲清了新面板的分工：Time series、State timeline、Pie chart，以及**第一个能显示非时序数据的 Bar chart**。
- Grafana Enterprise 的两件事进入实操：reporting 改版，以及细粒度访问控制（fine-grained access control）以 beta 形式可用。
- Robinhood 的两人可观测性团队把时序规模从 Prometheus 上的 1 亿条做到 Cortex 上的 7 亿条，演讲时已到 10 亿条——靠的是迁到 Cortex 再迁到 Grafana Enterprise Metrics。
- Prometheus 侧的重点不是新功能而是活跃度：新 UI（含深色模式）、histogram、exemplars，以及如何参与社区；Cortex 侧的重点是跨租户查询联邦。
- Roblox 用「自定义指标 → node-exporter / Prometheus 暴露 → dashboard 展示」这条路，把内部反复被问的问题变成一张随时可查的图。
- 数据源查询缓存作为 Grafana Enterprise 的功能被单独拿出来讲：避免重复查询、避开限流、降低成本。

## 导读

这篇是 GrafanaCONline 2021 第二天的议程回顾，回答的是「Grafana 8 到底新在哪、大规模用户是怎么撑住的」。结论可以分成两层：产品层，Grafana 8 把「只能画时序」这个限制打破了（Bar chart 是标志），企业版则补齐了 reporting 与细粒度权限；规模层，Robinhood 的分享给出了一个可复用的迁移路径——Prometheus 撞墙后先上 Cortex，再上 Grafana Enterprise Metrics。此外这天还有 Prometheus / Cortex 双项目的近况、插件生态的进展，以及 Roblox 把监控数据变成「内部答疑工具」的做法。读完你会知道 Grafana 8 的哪个面板值得先试、1 亿到 10 亿时序这条路上有哪些坑，以及为什么「数据源查询缓存」这种不起眼的功能在企业里很值钱。

---

[GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text) 开局相当顺利！你可以[免费注册后现场观看](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text)，也可以注册以便在大会结束后收到全部回放上线的通知。

如果你错过了昨天的演讲，以下是你错过的第二天内容：

## [Grafana 8.0 深潜](https://grafana.com/go/grafanaconline/2021/grafana-8/?pg=blog&plcmt=in-text)

Grafana Labs 团队演示了最新的主版本 [Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=blog&plcmt=in-text)。专业服务总监 Alex Martin 重点讲了那些让应用更易读、更易导航的新特性，以及 Prometheus 全新改进的 metrics picker。她也介绍了几个新面板：Time series、State timeline、Pie chart（她引用的那篇讲「如何正确使用饼图」的文章在[这里](https://grafana.com/blog/2015/12/04/friends-dont-let-friends-abuse-pie-charts/?pg=blog&plcmt=in-text)），以及备受期待的 Bar chart——第一个能够展示非时序数据的面板。软件工程师 Tania Batieva 与工程经理 Vardan Torosyan 展示了 Grafana Enterprise 的新东西，包括 reporting 的改动，以及目前已进入 beta 的细粒度访问控制。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/grafana-8/?pg=blog&plcmt=in-text)。

## [插件展示：打造可观测性的单一视图](https://grafana.com/go/grafanaconline/2021/plugins/single-pane-of-glass-observability/?pg=blog&plcmt=in-text)

Grafana Labs 插件团队与 Volkov Labs 创始人 Mikhail Volkov 联手，讨论并演示了一些热门插件与新版插件的关键特性。高级解决方案工程师 Christine Wang 重点讲了 Jira 插件——它是较新的企业版插件之一，也正好证明了 Grafana 不只是给时序数据用的。软件工程师 Kevin Minehart 讲了数据源查询缓存（data source query caching），这是 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text) 的功能，好处包括避免重复查询与触发限流、降低成本。软件工程师 Stephanie Closson 梳理了数据源插件查询编辑器的设计准则与最佳实践（她的第一条建议：用 Grafana 内置的 UI）。Volkov 则讲了[新版 Redis 插件如何以新的方式把 Grafana 接到 Redis 上](https://grafana.com/blog/2021/05/24/new-plugins-connect-almost-all-of-redis-for-monitoring-and-visualization-in-grafana/?pg=grafanaconline-day-2-recap-grafana-8-deep-dive-prometheus-innovation-a-billion-time-series-at-robinhood-and-more&plcmt=in-text)。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/plugins/single-pane-of-glass-observability/?pg=blog&plcmt=in-text)。

## [Prometheus 与 Cortex 的创新节奏](https://grafana.com/go/grafanaconline/2021/prometheus-cortex/?pg=blog&plcmt=in-text)

这场议程里，Grafana Labs 团队介绍了 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text) 与 [Cortex](https://grafana.com/oss/cortex/?pg=blog&plcmt=in-text) 的近况。同时是这两个项目 maintainer 的高级软件工程师 Goutham Veeramacheneni 开场，先看了 Prometheus 历年活跃度的增长，再讲了新 UI 与新特性（你好，深色模式）、histogram 和 exemplars。（关于 exemplars 的更多内容，可以看 [Open source distributed tracing with Grafana Tempo](https://grafana.com/go/grafanaconline/2021/grafana-tempo/?pg=blog&plcmt=in-text) 那场。）他也讲了普通开发者如何参与 Prometheus 社区。来自 Grafana Enterprise Metrics 团队的软件工程师 Christian Simon 聚焦 Cortex，具体讲了跨租户查询联邦（cross-tenant query federation）——它允许用户查询其他团队的指标。软件工程师 Suraj Nath 讲了 synthetic monitoring：它利用 Prometheus、Cortex 和 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)，让你能轻松监控 Web 服务的可用性。他还预告了带 synthetic monitoring 的 Traceroute。高级软件工程师 Russ DuBrock 接着做了演示。最后，高级云集成工程师 Jacob Plicque III 讲了 Grafana Cloud integrations 如何帮用户快速上手，以及后续规划。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/prometheus-cortex/?pg=blog&plcmt=in-text)。

## [Robinhood 如何用 Grafana Enterprise Metrics 把时序规模从 1 亿扩到 7 亿](https://grafana.com/go/grafanaconline/2021/robinhood-gem/?pg=blog&plcmt=in-text)

今年早些时候，股票交易应用 Robinhood 被 GameStop 相关的交易洪流淹没，可观测性一下子成了生死攸关的事。Robinhood 的工程经理 Austin McKinley 与软件工程师 Stanley Kwong 讲了他们公司使用 Prometheus 的历史，以及 Kwong 口中 Robinhood 那个「最火的 GitHub issue」。在 Robinhood 再也无法靠 Prometheus 扩下去之后，这个只有两个人的可观测性团队接下了这个挑战：先迁到 Cortex，再迁到 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=in-text)，把规模从 Prometheus 上的 1 亿条时序做到 Cortex 上的 7 亿条——现在是 10 亿条了！

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/robinhood-gem/?pg=blog&plcmt=in-text)。

> 💡 **译注**：Prometheus 撞上的墙不是写入吞吐，而是单机内存里的**索引与标签基数**——每条时序（label set）都要占用内存中的倒排索引条目，1 亿条时序基本就是单实例的上限量级。Cortex 之所以能接住，是因为它把索引外置（chunks + index 分离、按租户分片），单实例的压力被摊到一组 ingester 和 querier 上；而 Grafana Enterprise Metrics 在此基础上补了企业侧要的东西：多租户隔离、查询上限、SLO 化的运维边界。对读者来说，这条路径的意义是——「Prometheus 满了就换 Prometheus」的下一步，是一套按租户切分的分布式架构，而不是换一个更快的单机。

## [Prometheus + Grafana：用数据和可视化回答 Roblox 的常见问题](https://grafana.com/go/grafanaconline/2021/prometheus-grafana-roblox/?pg=blog&plcmt=in-text)

Roblox 首席流量工程师 Adam Mills 讲了如何用 Prometheus 和 Grafana 做出对自己、对客户都有用的 dashboard。作为 Roblox 数据中心网络里的负载均衡工程师，他经常被内部团队问各种问题，而过去找答案要花不少时间。他详细讲了如何通过创建自定义指标（通过 node-exporter 和 Prometheus 暴露）再放进 dashboard 展示，让这些信息立即可得。举例来说，Roblox 能在一张地图上看到全球各地玩家的页面加载性能，从而给公司高管一个整体基础设施运行状况的全景。

本场回放将[在这里提供](https://grafana.com/go/grafanaconline/2021/prometheus-grafana-roblox/?pg=blog&plcmt=in-text)。

## 今天的议程

[Open source distributed tracing with Grafana Tempo](https://grafana.com/go/grafanaconline/2021/grafana-tempo/?pg=blog&plcmt=in-text)，PT 9:00 / ET 12:00 / UTC 16:00，讲者：Grafana Labs 的 Joe Elliot、Callum Styan、Marty Disibio、Mario Rodriguez

[Monitoring global e-commerce Magento sites with Grafana and Loki](https://grafana.com/go/grafanaconline/2021/ecommerce-grafana-loki/?pg=blog&plcmt=in-text)，PT 9:45 / ET 12:45 / UTC 16:45，讲者：Pernod Ricard 的 Laurent Bel、Hakim Rouatbi、Tony Khosravi

[Predicting air quality (and pollution) with Grafana](https://grafana.com/go/grafanaconline/2021/air-quality-grafana/?pg=blog&plcmt=in-text)，PT 10:30 / ET 13:30 / UTC 17:30，讲者：Aire Logic Limited 的 Jodie Barnsley

[Lightning talks: 5 quick ways to uplevel your use of Grafana](https://grafana.com/go/grafanaconline/2021/advanced-grafana/?pg=blog&plcmt=in-text)，PT 10:55 / ET 13:55 / UTC 17:55，讲者：Grafana Labs 的 Oana Mangiuria、Alex Martin、Anthony Woods、John O'Brien、Dave Schmid

[Lean, mean, monitoring machine](https://grafana.com/go/grafanaconline/2021/dapper-labs-grafana-cloud/?pg=blog&plcmt=in-text)，PT 11:40 / ET 14:40 / UTC 18:40，讲者：Dapper Labs 的 Andrew Burien

完整的 GrafanaCONline 2021 日程在[这里](https://grafana.com/about/events/grafanacon/2021/sessions/?pg=blog&plcmt=in-text)。

另外别忘了，大会期间你可以在 Slack 上与 Grafana 社区交流、获取 Grafana Labs 团队的最新动态。在[这里](https://slack.grafana.com/?pg=blog&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

---

## 总结

- **Grafana 8 的分水岭是 Bar chart**：Time series / State timeline / Pie chart 只是把老 Graph 面板的能力拆分细化，而 Bar chart 第一次让 Grafana 能画非时序数据——这意味着它开始从「时序看板」转向「通用数据展示」，Jira 插件这类非指标数据源才有意义。
- **企业版的增量集中在「治理」而不是「图表」**：细粒度访问控制、reporting、数据源查询缓存，三件事都在回答同一个问题——当 Grafana 被全公司共用时，谁看得到什么、报表怎么出、查询怎么不乱花配额。
- **1 亿到 10 亿时序的关键不是换软件而是换架构**：Robinhood 的路径说明，Prometheus 单实例撞墙后需要的是按租户分片的分布式后端，Cortex 是过渡，Grafana Enterprise Metrics 是补齐运维边界后的终点。
- **跨租户查询联邦值得留意**：Cortex 的这项能力让一个团队能查到别的团队的指标，在「平台团队替业务团队看数据」的场景里非常实用，但也意味着权限模型要跟上。
- **Roblox 那场是方法论而非产品介绍**：把反复被问的问题变成自定义指标 + dashboard，本质是把「答疑」变成「自助查询」，这条思路与工具无关。
- 一句话：第二天讲的是「Grafana 8 能画什么」和「规模上去了怎么不塌」这两件事。
