# 参加我们的线上 meetup，了解 Grafana Cloud 监控、k6 负载测试以及更多

> 原文标题：Learn about monitoring with Grafana Cloud, load testing with k6, and more at our virtual meetups
> 原文链接：https://grafana.com/blog/learn-about-monitoring-with-grafana-cloud-load-testing-with-k6-and-more-at-our-virtual-meetups/
> 发布日期：2021-12-01

---

## 核心要点

- Grafana Meetup Program 在 2021 年 8 月启动，年底收官的两场线上 meetup 分别在 12 月 8 日（EMEA，18:30 CET）和 12 月 9 日（West Coast/Rockies，18:30 PT / 19:30 MT）举行。
- EMEA 场有来自 AWS、Red Hat 和 Open Payd 的嘉宾，主题覆盖 Amazon Managed Grafana 看板分析微服务、用 Loki 做 Kubernetes 日志、负载测试、Prometheus 可观测性，以及用 Grafana Cloud 监控室内植物。
- West Coast/Rockies 场由 Grafana Labs 团队演示 Tempo（trace）、Loki（log）和 k6（负载测试），Ascend.io 的 Joe Stevens 讲为什么构建 scrape config（从而拥有统一 label）对打通 metrics、logs、traces 至关重要。
- 两场都有实时 Q&A 环节，参与者有机会获得 Grafana 周边礼品。
- 想在未来的 meetup 上演讲，可以填写嘉宾讲师申请表。

## 导读

这是一篇活动预告：Grafana 社区在 2021 年 12 月安排了两场线上 meetup，一场面向 EMEA 时区，一场面向美国西海岸/落基山时区。虽然形式是活动通知，但两场的议题清单本身就反映了当时 Grafana 生态的关注点——托管 Grafana、Loki 日志、Tempo trace、k6 负载测试，以及「用统一 label 把三类信号串起来」这个至今仍然关键的话题。如果你在评估 2021 年底 Grafana 生态的能力边界，或者只是想看看社区那段时间在讲什么，这份议程可以当作一个切片。

---

又到了线上 Grafana meetup 的季节！

在 8 月成功启动 [Grafana Meetup Program](https://grafana.com/blog/2021/08/18/grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format/?pg=learn-about-monitoring-with-grafana-cloud-load-testing-with-k6-and-more-at-our-virtual-meetups&plcmt=in-text) 之后，我们打算用两场聚会为这一年收尾：把 EMEA 和 West Coast/Rockies 地区的 Grafana 社区聚到一起，分享 Grafana 与 k6 团队专家的技巧，听听来自不同组织的可观测性从业者在做什么，参与实时 Q&A，并帮助 Grafana 用户之间建立新的联系。

另外，我们有没有提到还有机会赢取一些很酷的 [Grafana 周边](https://stores.kotisdesign.com/grafana/)？

别错过，赶紧报名下面两场 12 月的 meetup 之一：

## [Grafana EMEA 线上 meetup](https://grafana.com/go/grafana-meetup-emea-december-2021/?pg=blog&plcmt=in-text)

**2021 年 12 月 8 日 | 18:30 CET**

![Grafana EMEA 线上 meetup](https://a-us.storyblok.com/f/1022730/15a8d7b8ac/grafana-emea-virtual-meetup-1.png)

这场中欧时间专场既有 Grafanista，也有来自 AWS、Red Hat 和 Open Payd 的嘉宾讲师，他们会深入一系列话题，例如如何用 [Amazon Managed Grafana](https://grafana.com/blog/2020/12/15/announcing-amazon-managed-service-for-grafana/?pg=learn-about-monitoring-with-grafana-cloud-load-testing-with-k6-and-more-at-our-virtual-meetups&plcmt=in-text) 的看板分析你的微服务、[用 Loki 做 Kubernetes 日志](https://grafana.com/blog/2019/08/21/how-grafana-labs-effectively-pairs-loki-and-kubernetes-events/?pg=learn-about-monitoring-with-grafana-cloud-load-testing-with-k6-and-more-at-our-virtual-meetups&plcmt=in-text)的最佳实践、负载测试、用 Prometheus 做可观测性，以及用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 监控室内植物（是的，真的）。

## [Grafana West Coast/Rockies 线上 meetup](https://grafana.com/go/grafana-meetup-west-coast-rockies-december-2021/?pg=blog&plcmt=in-text)

**2021 年 12 月 9 日 | 18:30 PT、19:30 MT**

![Grafana West Coast/Rockies 线上 meetup](https://grafana.com/static/assets/img/blog/grafana-meetup_-west-coast-_-rockies.png)

Grafana Labs 团队会展示用于 trace 的 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)、用于 log 的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)，以及 Grafana Labs 的开源[负载测试工具](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=learn-about-monitoring-with-grafana-cloud-load-testing-with-k6-and-more-at-our-virtual-meetups&plcmt=in-text) [k6](https://k6.io/)。随后，[Ascend.io](http://Ascend.io) 的基础设施技术负责人 Joe Stevens 会解释为什么构建一份 scrape config（从而拥有统一的 label）对于用 Grafana 把 metrics、logs 和 traces 串到一起至关重要。最后，我们会办一场加长的 Q&A，听听社区在想什么、交换彼此的想法。

> 💡 **译注**：为什么「构建 scrape config」会被单独拿出来讲，还被提到「统一 label」？因为 metrics、logs、traces 三类信号天生用不同的方式描述「这条数据属于谁」：Prometheus 的 scrape config 决定 target 上附加哪些 label，Loki 的日志流靠 label 集合分片，Tempo 则主要靠 trace ID 关联。如果这三套标识各写各的——比如服务名在指标里叫 `service`、在日志里叫 `app`、在 trace 里叫 `service.name`——那么 Grafana 里的「从指标跳到日志再跳到 trace」就只能靠人肉猜。把 scrape config 统一设计，本质上是在采集端就把三者的关联键对齐，这比事后在查询层做映射可靠得多，成本也低得多。

*如果你有兴趣在未来的 Grafana Meetup 上演讲，记得把演讲想法填进我们的[嘉宾讲师申请表](https://grafana-labs.typeform.com/to/VG7Zhmqp)。*

*想了解 Grafana Labs 所有即将举行的 meetup、网络研讨会和在线演示，请查看我们的[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=in-text)。*

---

## 总结

- **这是一篇活动预告，不是技术文章**：两场线上 meetup 分别覆盖 EMEA（12 月 8 日 18:30 CET）和 West Coast/Rockies（12 月 9 日 18:30 PT）时区，报名走各自的注册链接。
- **议程本身就是一份生态切片**：Amazon Managed Grafana、Loki 做 Kubernetes 日志、Tempo trace、k6 负载测试、Prometheus 可观测性——2021 年底 Grafana 生态的主要叙事基本都在里面。
- **最值得留意的是「统一 label」那条**：Joe Stevens 讲的 scrape config 话题点出了 metrics/logs/traces 关联的真正难点在采集端的标识设计，而不是查询层。这个判断到今天依然成立。
- **注意演讲者构成**：EMEA 场有 AWS、Red Hat、Open Payd 的外部嘉宾，West Coast 场是 Grafana Labs 团队 + Ascend.io，两场的深度与视角并不相同。
- 一句话：如果你想复现当时的社区关注点，直接从这份议程里挑题目去查对应产品的文档，比看活动页更有收获。
