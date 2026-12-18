# 视频：如何在 Grafana 中配置 Prometheus 数据源

> 原文标题：Video: How to set up a Prometheus data source in Grafana
> 原文链接：https://grafana.com/blog/video-how-to-set-up-a-prometheus-data-source-in-grafana/
> 发布日期：2022-01-27

---

## 核心要点

- 在 Grafana 支持的 100 多个数据源中，Prometheus 是使用率最高、也是与 Grafana 组合最经典的一个。
- 官方用一支不到 60 秒的教程视频演示了完整配置：填写 Prometheus 连接地址、设置认证信息、调整抓取间隔。
- 认证与抓取间隔是数据源层面可定制的关键项，配好后 Explore 与 Dashboard 即可直接查询。
- 想深入细节可查阅 Grafana 官方 Prometheus 数据源文档，或观看另一支「Intro to metrics with Grafana」网络研讨会。
- Grafana Cloud 永久免费额度此时包含 10K 条 metric series、50GB 日志与 50GB trace。

## 导读

这篇是一个一分钟视频的配套文字说明，回答的是「把 Prometheus 接进 Grafana 到底要填哪几项」。它没有讲 PromQL，也不涉及查询设计，只聚焦数据源本身的配置：连接串、认证、抓取间隔，以及配完之后从哪里验证。篇幅很短，读它的价值在于快速确认配置项的边界，再把时间花到真正的查询与看板上。

---

[Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 可以与[超过 100 个数据源](https://grafana.com/grafana/plugins/?pg=blog&plcmt=in-text)互通。不过在我们「大帐篷（big tent）」理念所覆盖的这些数据源里，有一个始终稳居榜首：[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text)。

这并不奇怪：一旦把 Grafana 和 Prometheus 配置好，可能性就是无穷的。你可以给技术栈加上基础的[网络监控](https://grafana.com/blog/2022/01/19/a-beginners-guide-to-network-monitoring-with-grafana-and-prometheus/?pg=video-how-to-set-up-a-prometheus-data-source-in-grafana&plcmt=in-text)、[监控 GitHub 仓库](https://grafana.com/blog/2021/09/20/how-we-use-grafana-and-prometheus-to-monitor-the-traffic-of-our-many-github-repositories/?pg=video-how-to-set-up-a-prometheus-data-source-in-grafana&plcmt=in-text)，也可以去[跟踪 3D 打印项目的效率](https://grafana.com/blog/2020/09/24/how-im-using-grafana-and-prometheus-to-monitor-my-3d-printing/?pg=video-how-to-set-up-a-prometheus-data-source-in-grafana&plcmt=in-text)、[整蛊你的朋友](https://grafana.com/blog/2021/07/30/how-to-use-grafana-and-prometheus-to-rickroll-your-friends-or-enemies/?pg=video-how-to-set-up-a-prometheus-data-source-in-grafana&plcmt=in-text)。（不客气！）

在这支分步教程视频里，我们会演示如何把 Grafana 与 Prometheus 连接起来，并带你过一遍认证信息、抓取间隔等设置该怎么定制——全部在不到 60 秒内完成！

> 🎬 视频：[How to set up a Prometheus data source in Grafana](https://www.youtube.com/watch?v=PwGtkD0xRzk)（Grafana 官方 YouTube 频道）

下图是这三段配置各管什么：

![数据源配置把「问谁」和「怎么问」分开：Connection 填 Prometheus 的 HTTP 地址，认证与抓取间隔决定 Grafana 以什么身份、按什么节奏去取数。](/images/posts/grafana/844-video-how-to-set-up-a-prometheus-data-source-in-grafana/01-datasource-connect.svg)

> 💡 **译注**：为什么「抓取间隔（scrape interval）」要在数据源这一层配？它影响的是 Grafana 按什么步长去求值，而不是 Prometheus 实际多久抓一次目标——后者的节奏由 `scrape_configs` 决定，Grafana 这边改不动。官方文档的说法是：这里设得比 Prometheus 配置更大时，Grafana 就按这个间隔求值，得到的数据点更少。所以两者对不上时，最典型的现象是曲线变稀疏、出现台阶，看着像丢数据，实际是求值步长与采集节奏错开了。把它当成「查询精度」而不是「采集频率」来理解更准确。

想进一步了解如何配置 Prometheus 数据源，请参阅我们的[文档](https://grafana.com/docs/grafana/latest/datasources/prometheus/?pg=video-how-to-set-up-a-prometheus-data-source-in-grafana&plcmt=in-text)。你也可以观看「[Intro to metrics with Grafana: Prometheus, Graphite, and beyond](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-prometheus-graphite-and-beyond/?pg=blog&plcmt=in-text)」，看 Grafana 与 Prometheus 的实际配合。

*上手 Grafana 与 Prometheus 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)。我们的永久免费额度现在包含 10K 条 metric series、50GB 日志与 50GB trace。今天就[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)吧！*

## 总结

- **定位**：这是一篇一分钟视频的说明文，只解决「把 Prometheus 接进 Grafana」这一件事，不涉及查询写法与看板设计。
- **配置顺序**：先填 Connection（Prometheus 的 HTTP 地址），再处理认证，最后按查询精度需要调整抓取间隔。
- **容易混淆的点**：数据源里的 scrape interval 影响的是 Grafana 的求值步长，而不是 Prometheus 实际抓取目标的节奏；设得比采集节奏大，曲线就会变稀疏、出现台阶。
- **验证方式**：配好后在 Explore 里跑一条最简查询即可确认连通性，随后 Dashboard 复用同一个数据源。
- 一句话：先把连接打通，再谈查询优化——顺序反了，后面所有排查都会被数据源问题干扰。
