# GrafanaCon 前瞻：议题、早鸟截止日，以及新冠疫情更新

> 原文标题：GrafanaCon preview: Session topics, early-bird deadline, and a coronavirus update
> 原文链接：https://grafana.com/blog/grafanacon-preview-session-topics-early-bird-deadline-and-a-coronavirus-update/
> 发布日期：2020-03-10

---

## 核心要点

- GrafanaCon 2020 仍计划于 5 月 13–14 日在阿姆斯特丹举行，是否照办会在 3 月 31 日之前给出最终决定。
- 已放出 5 个议题方向：Grafana 7.0 全解、Prometheus 的未来、Graphite/Metrictank 1.0 与元数据、Loki 新特性、Tanka 与 dashboards as code。
- 早鸟票 299€，比常规价省 200€，优惠到 3 月 27 日截止。
- 如果会议取消或延期，注册费全额退还。

## 导读

这是一份会议公告，回答的是「GrafanaCon 2020 还办不办、值不值得现在买票」。结论是主办方倾向按原计划在阿姆斯特丹开，但把最终决策点定在 3 月 31 日，并用「取消即全额退款」把参会者的购票风险兜住。议题清单本身也有信息量：Grafana 7.0、Prometheus、Metrictank 1.0、Loki、Tanka 五条线正好对应当时 Grafana Labs 的产品重心。读完你会知道该在什么时间点做决定，以及这届大会打算讲什么。

---

关于 COVID-19 可能如何影响我们对 GrafanaCon 2020 的安排，请查看我们在 [GrafanaCon 站点上的完整声明](https://grafana.com/about/events/grafanacon/covid-19/?pg=grafanacon-preview-session-topics-early-bird-deadline-and-a-coronavirus-update&plcmt=in-text)。我们目前的意向是照常在 5 月 13–14 日于阿姆斯特丹举办大会；最终决定将在 3 月 31 日之前做出。

以下是 5 月 13 日和 14 日已排定议题的抢先预览：

- 关于 Grafana 7.0 你需要知道的一切
- Prometheus 的未来
- 来自 Graphite/Metrictank 世界的消息：Metrictank 1.0 与项目进展、Grafana 集成、series lineage 与元数据、meta tags，以及更多内容
- Loki 特性：有什么新东西，接下来还有什么
- Tanka 与 dashboards as code

> 💡 **译注**：Graphite 的数据模型里，指标的身份完全由名字字符串决定——`servers.web01.cpu.user` 这种点分层级就是它全部的「模式信息」，没有标签、没有维度。所以「series lineage 与元数据」在 Graphite/Metrictank 语境下不是可选装饰：要回答「这台机器的 CPU 属于哪个机房、哪个服务」，只能反过来解析名字，或者额外挂一份元数据。Metrictank 走到 1.0 才把这件事列成议题，说明此前 Graphite 生态的元数据能力一直是靠约定俗成的命名规范硬撑的。

随着 5 月临近，我们会持续放出更多细节。与此同时，如果你还没注册，可以趁早鸟价 299€——优惠持续到 3 月 27 日——比常规价格省下 200€。

[立即注册！](https://ti.to/grafanacon/2020)

*如果我们需要取消或推迟大会，注册费将全额退还。*

---

## 总结

- **决策点比会议日期更值得记住**：3 月 31 日是主办方给自己划的线，在那之前买票并不等于锁定行程，退款条款把风险转移回了主办方。
- **早鸟价的窗口很短**：299€ 只到 3 月 27 日，比最终决策日还早 4 天，也就是说「等确定办不办再买」和「拿到早鸟价」在时间上无法兼得，必须自己权衡。
- **议题清单是产品路线图的侧写**：Grafana 7.0、Prometheus、Metrictank 1.0、Loki、Tanka 这五条线，恰好是 2020 年 Grafana Labs 投入最重的方向。
- **这类公告没有技术结论**：它不解释任何机制，价值在于时间节点与承诺条款，不要指望从中读出产品细节。
- 一句话：一届被疫情阴影笼罩、但用退款条款把不确定性挡在购票环节之外的大会。
