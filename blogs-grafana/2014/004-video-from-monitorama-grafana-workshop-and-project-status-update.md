# Monitorama Grafana workshop 视频与项目状态更新

> 原文标题：Video from Monitorama Grafana workshop and project status update
> 原文链接：https://grafana.com/blog/video-from-monitorama-grafana-workshop-and-project-status-update/
> 发布日期：2014-05-26

---

## 核心要点

- Monitorama 大会的演讲视频已发布在 [vimeo.com/monitorama](http://vimeo.com/monitorama)，没到现场也能看完整议程。
- 演讲结尾谈到了 Grafana 的未来，其中最关键的一条是：7 月底前作者将全职投入 Grafana 及相关工作。
- 过去 3–4 周 PR 进度慢，原因是准备会议与美国行程，加上此前长期只在晚上和周末开发、没有休息时间。
- 当时 GitHub 上仍有超过 150 个 open issue，几乎全是大小不一的增强与改进想法。
- 作者公开征集赞助与合作，并预告夏天之后可提供 meetup、workshop 与 Graphite coaching；末尾提到 InfluxDB 刚推出托管服务并支持 Grafana。

## 导读

这篇是 Monitorama 演讲之后的项目状态通报，回答的是「Grafana 现在什么状况、接下来往哪走」。结论有两条：一是开发节奏即将改变，7 月底作者转全职，这是项目从个人业余项目变成全职投入的转折点；二是需求侧积压严重，150 多个 open issue 几乎都是「能改变我们消费、可视化、分享指标方式」的改进，而不是 bug 清理。读完你能理解 2014 年年中 Grafana 的真实处境——想法远多于产能，以及作者当时靠什么方式（赞助、咨询、托管服务生态）维持项目。

---

Monitorama 大会非常精彩。如果你没能到场，仍然可以在 [vimeo.com/monitorama](http://vimeo.com/monitorama) 看到全部演讲。

在演讲结尾，我聊了一点 Grafana 的未来。特别值得注意的是：7 月底之前，我会全职投入 Grafana 以及相关的事情。

> 💡 **译注**：这句话在 2014 年是个不小的信号。Grafana 当时还没有公司背景，作者是拿业余时间在做，一个全职投入意味着 issue 处理、PR review 和版本节奏都会上一个量级——后来 Grafana Labs 的成立正是从这一步延伸出来的。读早期的发布说明时，这条时间线能解释为什么 2014 年上半年版本很碎、下半年功能密度突然变大。

对 pull request 进展缓慢，我表示歉意。过去 3–4 周一直在忙着准备会议（以及美国之行），同时也在从一段相当紧张的时期里恢复——那段时间所有 Grafana 的工作都靠晚上和周末完成，完全没有空闲或放松的时间。接下来几周情况应该会好转，7 月之后更是如此！

目前有超过 150 个 open 的 GitHub issue。几乎全都是大大小小的增强和通用改进想法。所以有太多有趣的事情可以做，它们真的能大幅改变我们消费、可视化、分享指标的方式。我对接下来几个月无比期待。

如果你有兴趣赞助 Grafana 的开发，或者以任何方式合作，请[告诉我](mailto:torkel@grafana.org)。夏天之后我也可以参加 meetup、workshop，以及做 Graphite 方面的辅导。

PS：[InfluxDB](http://influxdb.org) 刚刚推出了 InfluxDB 与 Grafana 的托管服务。

---

## 总结

- **核心事实是产能变化，不是功能**：7 月底转全职，比这篇里任何一条技术信息都更影响后续版本。
- **150+ open issue 说明瓶颈在人力而非方向**：积压的几乎全是增强需求，作者自己判断这些都是「能改变指标消费方式」的改进，而不是待修的 bug。
- **慢的成因要说清**：会议与跨国行程是短期因素，长期只靠晚上和周末才是结构性因素，两者叠加才导致 PR 积压。
- **商业化路径已经露头**：公开征集赞助、提供 workshop 与 Graphite coaching、以及 InfluxDB 托管服务的出现，说明当时 Grafana 的可持续性依赖生态里的托管与咨询，而不是软件本身收费。
- 一句话：这是一份「人」的状态更新，而非「代码」的更新——但它解释了 Grafana 之后为什么能加速。
