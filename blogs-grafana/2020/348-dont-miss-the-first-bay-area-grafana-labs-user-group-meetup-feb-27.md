# 别错过 2 月 27 日首届湾区 Grafana Labs 用户组聚会

> 原文标题：Don’t Miss the First Bay Area Grafana Labs User Group Meetup Feb. 27
> 原文链接：https://grafana.com/blog/dont-miss-the-first-bay-area-grafana-labs-user-group-meetup-feb-27/
> 发布日期：2020-02-14

---

## 核心要点

- Grafana Labs 首届湾区用户组聚会在 2020 年 2 月 27 日（周四）15:00–19:00 举办，场地在旧金山 Strava 总部（208 Utah St., San Francisco, CA 94103）。
- 议程以一场两小时的 Prometheus + Grafana 圆桌开场，参与者包括 Grafana Labs 工程师与重度用户。
- 随后由作者讲「Grafana Labs 在可观测性上的下一步」，再进入分会场，主题包括 logging 最佳实践和 Prometheus 横向扩展。
- 收尾是 happy hour，可与 Grafanistas 及其他终端用户当面交流。
- 报名通过站内 `/go/sf-user-group/` 页面完成。

## 导读

这是一则线下活动通知，信息量集中在「什么时候、在哪、聊什么」。真正值得留意的不是时间地点，而是议程透露的方向：两小时圆桌都给了 Prometheus，分会场把「logging 最佳实践」和「Prometheus 扩容」并列——大体对应当时 Grafana Labs 的两条主线：Loki 补 logging，Cortex 补 Prometheus 的规模化。读完你能判断这场活动是否值得跑一趟，也能从议题设置里读出当时的社区关注点。

---

把日历标出来！Grafana Labs 将于 2 月 27 日（周四）在湾区举办我们有史以来第一场用户组聚会。来参加这个信息密度极高的动手下午吧：我们聊聊可观测性里真正管用的东西，也会深入 metrics、logs 和 tracing 的具体细节。

下午以一场两小时的圆桌开始，聚焦 [Prometheus](https://grafana.com/oss/prometheus/) 和 Grafana，台上是 Grafana Labs 的工程师和重度用户。接下来我会讲一讲 Grafana Labs 在可观测性上的下一步。然后进入分会场，主题包括 logging 最佳实践、Prometheus 横向扩展等。

聚会最后是 happy hour，你可以和 Grafanistas（Grafana 人）以及同场的终端用户见面、闲聊。

期待见到你！

[点此报名参加](https://grafana.com/go/sf-user-group/)

## 时间

2 月 27 日（周四），15:00 至 19:00

## 地点

Strava HQ, 208 Utah St., San Francisco, CA 94103

> 💡 **译注**：为什么分会场会把「Prometheus 横向扩展」单列出来？因为 Prometheus 本身是单机设计：TSDB 落在本地磁盘，抓取与查询都在同一个进程里，没有原生集群能力，单实例的指标量级和保留时长都有上限。2020 年前后业界的解法基本分为 remote write 落外部存储、以及 Thanos / Cortex 这类把多个 Prometheus 拼成全局视图的方案——Cortex 正是 Grafana Labs 主推的那一支。所以这个议题在当时不是「进阶话题」，而是所有规模上去之后的团队都会撞上的门槛。

---

## 总结

- **这是一则纯活动通告，不含产品发布**：文中没有版本号、没有新功能，唯一可执行的信息是时间、地点与报名链接。
- **议程本身就是信号**：圆桌全给 Prometheus 说明它仍是 Grafana 的核心数据源；把 logging 与 Prometheus 扩容并列为分会场主题，对应的是当时 Loki 与 Cortex 两条产品线的推广节奏。
- **对今天读者的价值只剩历史参照**：活动日期早已过去，文中的报名链接只是当时的入口；若要追溯 Grafana Labs 社区运营的起点，这篇是标记时间的位置。
- 一句话：2020 年 2 月 27 日下午的旧金山，是 Grafana Labs 第一次在湾区以用户组的形式面对社区。
