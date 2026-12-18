# GrafanaCONline 第九天回顾：Prometheus rate 查询详解，以及一家公司如何落地统一遥测平台

> 原文标题：GrafanaCONline Day 9 recap: Prometheus rate queries explained, and inside one company’s adoption of a central telemetry platform
> 原文链接：https://grafana.com/blog/grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform/
> 发布日期：2020-05-29

---

## 核心要点

- Grafana Labs 首席软件工程师 Björn "Beorn" Rabenstein 在白板上讲清了 range vector 与 instant vector、range query 与 instant query 的区别，落点是「Grafana 究竟怎样把 Prometheus 的数据画成图」。
- 同一场里他还重点演示了 Grafana 7.0 新增的 Query Inspector，用来查看面板背后真正发出、真正返回的东西。
- Bloomberg LP 的生产可视化经理 Stig Sorenson 复盘了四年历程：让 6000 多名工程师接受一套用开源软件自建的统一遥测平台。
- 他的讲述重点不是工具选型，而是过程中的关键决策、取舍和踩过的坑。
- 次日两场：Dieter Plaetinck 讲 Grafana Cloud 上 Graphite 与 Metrictank 的新进展，ML6 讲用 Grafana 加机器学习减少葡萄酒浪费。

## 导读

这篇是 GrafanaCONline 第九天的回顾，两场演讲恰好对应两个层次：一场讲单条 PromQL 在 Grafana 里如何被求值，一场讲一套遥测平台如何在组织里被接受。前者是技术细节，后者是组织工程，共同点是都在解释「为什么你在 Grafana 上看到的是这条曲线」。读完你会知道 `rate` 查询的难点到底在哪、Query Inspector 能帮你确认什么，以及一次 6000 人规模的平台推广需要多少耐心。

---

我们已经进入 GrafanaCONline 的第三周，也是最后一周！希望你没有错过我们安排的精彩[线上场次](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text#schedule)。

如果你没来得及看昨天的场次（或者想再看一遍），这里是大会第九天的回顾：

## Grafana 中的 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text) rate 查询

Grafana Labs 首席软件工程师 Björn "Beorn" Rabenstein 直接上白板，把 Prometheus rate 查询里你需要知道的东西讲了一遍。他讨论了 range vector 与 instant vector、range query 与 instant query 之间那些微妙和不那么微妙的差别，目的就是讲清楚 Grafana 到底是怎么把来自 Prometheus 的东西画出来的。他还重点介绍了 Query Inspector，这是 [Grafana v7.0](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text) 的新特性之一。

> 💡 **译注**：为什么这两组概念值得单独开一场？因为 Grafana 画一条曲线时，并不是把 PromQL 原样发给 Prometheus 就完事。它先按面板宽度和 `max data points` 算出一个 step，然后带着 step 调 `/api/v1/query_range`，让 Prometheus 在每个 step 时间点上求值一次。
>
> 麻烦就出在 `rate()` 上：`rate` 只能吃 range vector，所以你的窗口（比如 `[5m]`）和 Grafana 算出来的 step 是两个独立的数——窗口是「往前看多久」，step 是「隔多久取一个点」。当窗口比 step 大不了多少时，相邻两个求值点看到的样本集合高度重叠，曲线平滑；反过来当 step 远大于窗口、或者窗口内压根凑不到两个样本点时，就会出现跳点、断线甚至空结果。这就是为什么同一条 `rate(http_requests_total[1m])` 在 5 分钟视图上好看、切到 7 天视图就变成锯齿——不是数据错了，是窗口与 step 的比例变了。Query Inspector 的价值正在这里：它把 Grafana 实际发出的查询和 Prometheus 的原始响应摊开给你看，你能直接确认 step 是多少、返回了几个点，而不是靠猜。

观看他的完整演讲[点这里](https://grafana.com/go/grafanaconline/prometheus-rate-queries-in-grafana/?isource=blog&pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text)。

## 如何让一个组织接受统一遥测方案

Bloomberg LP 生产可视化负责人 Stig Sorenson 讲了他们是如何说服 Bloomberg 6000 多名工程师，去接受一套用开源软件自建的集中式遥测方案的。他还披露了过程中的一些关键决策与取舍，以及这四年旅程里学到的教训。

查看这份演讲[点这里](https://grafana.com/go/grafanaconline/how-to-get-an-organization-to-adopt-a-central-telemetry-solution/?isource=blog&pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text)。

## 今天的场次

- [Grafana Cloud 上 Graphite 与 Metrictank 的新进展](https://grafana.com/go/grafanaconline/whats-new-with-graphite-and-metrictank/?isource=blog&pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text)，主讲人是 Grafana Labs 首席软件工程师 **Dieter Plaetinck**，太平洋时间 9:30 / 东部时间 12:30 / UTC 16:30

- [用 Grafana 和机器学习减少葡萄酒浪费](https://grafana.com/go/grafanaconline/reducing-wine-waste-with-grafana-and-machine-learning/?isource=blog&pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text)，主讲人是 ML6 的 **Rebecca Brooke** 和 **Jeffrey Hagen**，太平洋时间 10:30 / 东部时间 13:30 / UTC 17:30

别忘了，活动期间你可以在 Slack 上和 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。在[这里](https://slack.grafana.com/?pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text)注册并加入 `#grafanaconline` 频道。

完整日程见[这里](https://grafana.com/about/events/grafanacon/2020/?pg=grafanaconline-day-9-recap-prometheus-rate-queries-explained-and-inside-one-companys-adoption-of-a-central-telemetry-platform&plcmt=in-text#schedule)。

## 总结

- **`rate` 的坑几乎都出在窗口与 step 的比例上**：Grafana 自己算 step，你只控制窗口；同一查询在不同时间范围下表现不同，是这套机制的正常结果。
- **Query Inspector 是第一个该打开的东西**：曲线不对时先确认 Grafana 发了什么、Prometheus 回了什么，比反复调窗口猜原因快得多。
- **组织采纳是另一类工程**：Bloomberg 用四年时间推 6000 人规模的平台，说明这类项目的瓶颈在迁移路径和信任，而不在技术选型。
- **这是一篇回顾，硬信息有限**：两场演讲的实质内容都在录像里，本文给的是问题框架和入口。
