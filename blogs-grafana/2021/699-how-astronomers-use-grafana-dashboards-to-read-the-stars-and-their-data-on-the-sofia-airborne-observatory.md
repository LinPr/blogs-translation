# 天文学家如何用 Grafana 仪表盘读懂星空（以及他们的数据）：来自 SOFIA 机载天文台的故事

> 原文标题：How astronomers use Grafana dashboards to read the stars (and their data) on the SOFIA airborne observatory
> 原文链接：https://grafana.com/blog/how-astronomers-use-grafana-dashboards-to-read-the-stars-and-their-data-on-the-sofia-airborne-observatory/
> 发布日期：2021-07-14

---

## 核心要点

- SOFIA 是 NASA 与德国航空航天中心（DLR）联合运营的机载天文台：一架改装的 Boeing 747SP，搭载 2.7 米反射望远镜，天文学家随机上机观测。
- 改造前的痛点是各子系统各有一套日志与绘图系统，数据难以汇到一处；现在每次飞行约 2GB 数据统一流入 InfluxDB + Grafana，由一个界面监控机上多个子系统。
- 监控栈的核心目标不是「看图好看」，而是保证数据质量：噪声水平超阈值意味着基线异常，会直接影响科学解读的可靠性。
- 使用时序面板的关联能力可以在飞行途中即时判断异常来源——是接收机状态变了、天气变了，还是飞机爬升了。
- 团队下一步是把 Grafana 的告警系统用于飞行中的数据质量标记，并计划开发自定义插件，把数据点与天文数据关联、把 Grafana 当作时间序列展示后端来搭建交互式归算流水线（reduction pipeline）。
- 作者观察到天文学界正在整体转向基于 Grafana 的系统级监控，而 SOFIA 团队自认仍只是「新手用户」。

## 导读

这篇文章记录了科隆大学天文学家 Ronan Higgins 在 GrafanaCONline 2021 上的分享：一架飞在平流层上的天文台，如何用 Grafana 盯住每次飞行采集的 2GB 数据。它回答的问题很具体——机载观测中仪器多、子系统杂、故障现场无法返工，怎样才能在飞行途中就判断出数据是否可信。读完你会拿到一个非典型但很有说服力的 Grafana 用例：把「数据质量」当成被监控的指标本身。

---

观星和 SOFIA 是两回事。

SOFIA 机载天文台是 NASA 与德国航空航天中心（German Aerospace Center）的联合项目：一架改装的 Boeing 747SP 飞机，搭载一台 2.7 米反射望远镜，机上还有一支天文学家团队。

「机载天文学的好处是，你像卫星一样身处大气层之上，但同时你还能飞回家、还能更换不同的仪器。」科隆大学天文学家 Ronan Higgins 说。

SOFIA 同时也是新型仪器、接收机和探测器更即时的试验平台。「它提供了卫星系统所没有的灵活性。」Higgins 说。

在 [GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text) 上，Higgins 以[《机载天文台上的数据监控》为题的演讲](https://grafana.com/go/grafanaconline/2021/airborne-astronomical-observatory/?pg=blog&plcmt=in-text)开场，介绍了 [Grafana](https://grafana.com/grafana/?pg=blog&plcmt=in-text)——它作为 upGREAT 仪器软件栈的一部分部署——如何成为 SOFIA 机上不可或缺的资产。

「我们最初遇到的问题之一是，有太多不同的子系统，每个都自带一套日志和绘图系统，要把这些数据汇到一起就变得很成问题。」Higgins 说。

于是在过去三年里，Higgins 和他的团队把每次飞行采集的约 2GB 数据持续导入 InfluxDB 与 Grafana，从而在一个统一的地方监控 SOFIA 上的多个子系统。

接着 Higgins 用真实案例讲解了 SOFIA 上的天文学家如何用 Grafana 仪表盘做数据可视化、以及如何在仍处于飞行状态时排查数据质量问题。

数据质量是这套监控栈「主要目标之一」。「我们希望拿到最好的数据质量，」Higgins 解释道，「问题在于，当数据质量不佳时，你会想把这个[问题]和飞机上发生的某件事关联起来，或者至少吸取教训，好让下一次能修好它。」

一个例子是监控噪声表现。如果噪声水平超过某个阈值，就说明存在基线问题，而这个问题随后会干扰对本次飞行所采数据的科学解读。

在上面的 Grafana 仪表盘里，曲线本应是平的，但出现了一段扰动，之后又恢复了平稳。「这正是我们会在飞行途中跟进的那类问题，」Higgins 解释道，「我们该做什么？要改变接收机的状态吗？是天气变了吗？是我们爬升了吗？我们知道自己可以借助 Grafana 把[这个问题]与系统的不同状态关联起来。」

最后，Ronan 谈到了 Grafana 与 SOFIA 未来的「星象」。作为自称的「新手用户」，Higgins 说团队计划更多地依靠 Grafana 的告警系统，在飞行途中标记数据质量问题。除了使用 Grafana 现有工具之外，他们还有志于开发一个自定义插件，把数据点与天文数据关联起来；以及搭建一条交互式归算流水线（reduction pipeline），用 Grafana 作为时间序列展示后端。

> 💡 **译注**：天文学里的「归算」（reduction）不是「简化」，而是把探测器输出的原始计数经过定标、去噪、扣除仪器响应后变成可做科学分析的数据。之所以想把它做成「交互式」并以 Grafana 为时间序列展示后端，是因为归算的每一步都要人看着曲线判断取舍——而 Grafana 恰好擅长在同一时间轴上叠加多个来源的序列。

「这就是 Grafana 为天文学家打开的世界。」Higgins 说。

而且有越来越多的天文学家加入 Grafana 宇宙。「天文学界有一个普遍趋势，就是转向基于 Grafana 的系统级监控，」Higgins 说，「这对我们来说绝对是很大的进步，让我们的日子轻松多了。」

*想进一步了解 Grafana 在 SOFIA 机载天文台上如何工作，欢迎观看**[完整场次的视频](https://grafana.com/go/grafanaconline/2021/airborne-astronomical-observatory/?pg=blog&plcmt=in-text)**。GrafanaCONline 2021 的所有场次现已可点播。*

## 总结

- **场景决定了这套用法的价值**：机载观测无法「重跑一遍」，所以监控的目的不是事后复盘，而是在飞行途中就能判断这趟数据能不能用。
- **把数据质量当成一等指标**：噪声基线这类指标本身没有业务含义，但它决定了科学结论是否成立，因此必须进仪表盘、并且要和飞机状态（天气、高度、接收机设置）放进同一个时间轴。
- **统一采集先行**：先解决「各子系统各自一套日志和绘图」的问题，把数据汇到 InfluxDB，Grafana 才有东西可看——这一步通常是同类项目里最被低估的工作量。
- **适用边界**：文中每趟飞行的数据量约 2GB，量级不大，方案重点在实时可观测而非海量存储；换成 PB 级观测数据，存储与查询层的选型会完全不同。
- **容易踩的坑**：把「看板」当成终点。这支团队真正想要的是告警与交互式归算流水线，看板只是中间形态。
