# 来 FOSDEM 找我们！

> 原文标题：Meet Us at FOSDEM!
> 原文链接：https://grafana.com/blog/meet-us-at-fosdem/
> 发布日期：2020-01-30

---

## 核心要点

- Grafana Labs 连续第四年在 FOSDEM 设展台，2020 年位置在布鲁塞尔的 **K 楼 2 层**，会发贴纸。
- 会议时间是 2 月 1–2 日；展台之外，也可以在 Twitter 上找团队约见面。
- Monitoring and Observability Devroom 已连办四年，今年 tracing 相关投稿数量明显上升。
- Grafana 团队 2 月 2 日（周日）在 UD2.120（Chavanne）连讲 5 场，覆盖 metrics/logs/traces 关联、Prometheus histogram、Grafana-as-Code。
- 周六上午 Infrastructure Management Devroom 另有两场 Tanka 分享（10:30–10:55）。

## 导读

这是一篇会议行程公告，回答的是「FOSDEM 2020 上在哪里能找到 Grafana Labs 的人、听哪些分享」。文中给出的信息很具体：展台位置、五场分享的时间与会议室、以及两位同事在另一个 devroom 的 Tanka 场次。对当时的使用者来说，它的价值不在于产品新闻，而在于一次面对面反馈的机会——Grafana、Prometheus、Graphite、Cortex、Metrictank、Loki、Tanka 的维护者会集中在同一个展台。读完之后你还能顺带看到一件有意思的事：这一年 tracing 的投稿突然变多，说明社区的注意力正在从指标转向链路追踪。

---

考虑到 Grafana Labs 参与的开源项目实在太多，我们每年都非常期待参加 [FOSDEM](https://fosdem.org/2020/)。这是一场很棒的会议，每个人都能在这里交流想法、获得反馈，并与其他社区成员协作。对我们来说，它同时也是一个与 Grafana Labs 其他同事线下见面的机会——作为一家 remote-first 公司，我们平时并没有太多这样的机会。

2 月 1–2 日会议在布鲁塞尔举行期间，你可以在我们的展台找到我们，也可以[在 Twitter 上](https://twitter.com/grafana)ping 我们约个时间见面。

## 我们的展台

这是我们在 FOSDEM 设展台的第四年。每年来展台和我们聊天的人多到让我们一直很惊讶。我们很愿意听你聊关于 Grafana、Prometheus、Graphite、Cortex、Metrictank、Loki、Tanka 或我们正在做的任何其他项目的问题、反馈和想法。

今年我们的展台在 [**K 楼 2 层**](https://nav.fosdem.org/l/c:2:161.25:292.97/)。

当然，会有贴纸。:)

## Monitoring and Observability Devroom

我和 Brian Brazil、Ben Kochie、Richard Hartmann、Fabian Stäber 一起组织了四年的 Monitoring and Observability Devroom，而今年的阵容是迄今最好的一届！今年我们看到关于 tracing 的投稿数量陡增，很高兴能请到在这个主题上如此有分量的讲者。

完整日程在[这里](https://fosdem.org/2020/schedule/track/monitoring_and_observability/)。

> 💡 **译注**：FOSDEM 的 devroom 不是厂商赞助的分会场，而是由社区组织者自己征集议题、自己排期的整天 track，讲者靠 CFP 选出来、没有 keynote 名额。所以一个 devroom 的投稿结构本身就是社区注意力的采样：2020 年 tracing 投稿陡增，背后是 OpenTelemetry 把链路追踪从「少数大厂的自研能力」推向「默认该有的第三个信号」，两年后 Grafana 把 Tempo 补进产品线正是顺着这条曲线走的。

## Grafana 同事的分享

Grafana Labs 的几位成员也会在 2 月 2 日（周日）于 UD2.120（Chavanne）会议室做分享，都在 Monitoring and Observability Devroom 里。日程记好：

- 9:00 - 9:05 **Monitoring & Observability Devroom Opening** - Richard Hartmann
- 9:50 - 10:15 [**Grafana: Successfully Correlate Metrics, Logs, and Traces**](https://fosdem.org/2020/schedule/event/tracing_grafana/) - Andrej Ocenas
- 11:10 - 11:35 [**Stories Around ModBus**](https://fosdem.org/2020/schedule/event/modbus_2020/) - Richard Hartmann
- 13:10 - 13:35 [**Secret History of Prometheus Histograms**](https://fosdem.org/2020/schedule/event/histograms/) - Björn “Beorn” Rabenstein
- 15:50 - 16:15 [**Grafana-As-Code: Fully Reproducible Grafana Dashboards with Grafonnet**](https://fosdem.org/2020/schedule/event/grafana_as_code/) - Malcolm Holmes（与 Julien Pivotto）

周六上午，还有两位 Grafana Labs 成员会在 Infrastructure Management Devroom 讲 Tanka：

- 10:30 - 10:55 [**Introducing Tanka, a Scalable Jsonnet-Based Tool for Deploying and Managing Kubernetes Infrastructure**](https://fosdem.org/2020/schedule/event/tanka/) - Tom Braack 和 Malcolm Holmes

希望能在布鲁塞尔见到你！

---

## 总结

- **这是一次纯线下的反馈窗口，不是发布**：整篇没有任何版本或功能发布，价值在于把维护者和使用者放到同一张桌子前。
- **展台位置与时间要按年份核对**：文中提到「第四年」，位置是当年的 K 楼 2 层，换一年就作废，别当通用信息引用。
- **五场分享覆盖的是三条主线**：信号关联（metrics/logs/traces）、Prometheus histogram 的历史包袱、以及 dashboard 的代码化（Grafonnet / Tanka），恰好对应 Grafana 后来三年的产品走向。
- **devroom 的议题结构比日程本身更有信息量**：2020 年 tracing 投稿陡增，是最早能观察到「第三个信号」进入主流的时间点之一。
- 一句话：想理解 Grafana 生态 2020 年的关注点在哪，看这五场分享的题目就够了。
