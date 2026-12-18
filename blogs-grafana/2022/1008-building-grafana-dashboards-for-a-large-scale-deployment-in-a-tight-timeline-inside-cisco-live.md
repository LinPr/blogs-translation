# 紧凑工期下为大规模部署构建 Grafana 仪表盘：走进 Cisco Live

> 原文标题：Building Grafana dashboards for a large-scale deployment in a tight timeline: Inside Cisco Live
> 原文链接：https://grafana.com/blog/building-grafana-dashboards-for-a-large-scale-deployment-in-a-tight-timeline-inside-cisco-live/
> 发布日期：2022-09-13

---

## 核心要点

- Cisco Live 是网络行业最大的年度活动，现场约 **28,000** 名参会者、**2,300** 个无线接入点、**650** 台网络交换机，构成一个必须在五天内持续可用的临时大规模网络。
- 团队从 **2019** 年开始用 Grafana 实时展示监控数据，2022 年把主要版本从 **Grafana 6.1 升级到 8.4**，以使用新的可视化能力。
- 面向专业观众的面板盯的是 CPU、内存、错误、信号强度、敏感设备附近的环境温度；面向非网络背景观众的面板则把流量换算成「多少页文本」「几部莎士比亚全集」「多少部漫威电影」。
- 2022 年新增的可用能力包括 90 年代复古风格的 LED 柱状图、雷达图、candlestick 图，以及借助 series override / transform / inverse plot 在不写复杂数学的前提下画进出流量。
- 团队已迁移到 Grafana Cloud 并与本地部署并行双写，目的是验证「未来活动全部放到云上」是否可行。
- 作者给出的核心建议是「从意图出发」（start with your intent）：先想清楚要传达什么，再挑选能共鸣的可视化形式。

## 导读

一场五天的万人大会，背后是一张临时搭建、却要求零中断的大规模网络：2,300 个 AP、650 台交换机、数字标牌、录制系统和演讲用电脑全跑在上面。Cisco 杰出工程师 Jason Davis 的团队用 Grafana 把这张网络的实时状态搬上大屏，既要给网络专业观众看关键指标，也要让非专业观众觉得有趣。这篇文章讲的是他们在 2022 年这次活动的做法：从 6.1 升到 8.4、把流量换成「漫威电影」这种可感知的单位、以及用双写方式试探云端的可行性。

---

> 说明：原文含若干 Cisco Live 仪表盘截图，staging 抓取时图片链接已损坏、无法还原，故本文未收录。

28,000 名参会者在为期五天的 Cisco Live 期间产生的互联网流量，相当于多少部漫威电影？

用一张 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 仪表盘就能算出来。

[Cisco Live](https://www.ciscolive.com/) 是网络行业规模最大的年度盛会，用整整一周的主题演讲、产品发布、娱乐活动等编程内容，为全球技术创新者提供教育与灵感。活动在多个场馆举办，需要一支专职 IT 支持团队不知疲倦地工作，为数字标牌、录制系统和演讲用电脑提供全面的无线连接与不间断服务。

这支团队由 Cisco 杰出工程师 Jason Davis 带领，他们还会构建并展示实时 Grafana 仪表盘，呈现从数据量到无线信号强度等各种与活动相关的指标。在题为「[28,000 人、2300 个无线接入点、650 台网络交换机，以及巨型仪表盘：Grafana 如何在 Cisco Live 提供数据可见性](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=blog&plcmt=body-txt)」的 GrafanaCONline 演讲中（[现已可点播观看](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=blog&plcmt=body-txt)），Davis 分享了他们团队如何打造引人入胜的 Grafana 仪表盘——既让参会者感到有趣，也为团队成员和利益相关方提供关键洞察。

## 为 28,000 名来宾实时可视化性能监控

在 Cisco Live 2022 之前，上一场线下活动举办于 2019 年。正是在那时，Davis 和团队开始用 Grafana 仪表盘实时可视化监控数据，并展示给来宾。

在网络设备、无线连接，以及管理网络活动的控制器之间，这场会议有太多东西需要监控。「需要关注的指标和你监控一台服务器时其实没有太大区别，」Davis 说。2019 年，Davis 构建的 Grafana 仪表盘追踪了从 CPU、内存使用率到错误、信号强度，以及敏感设备附近环境温度的各种信息。这些仪表盘在整个活动期间显示在巨型屏幕上，用来吸引网络专业人士这一受众。

「不可避免地，也会有并不从事网络专业的人来参加这些活动，」Davis 说。因此团队还构建了一些能吸引更广泛受众的 Grafana 仪表盘。[Jerry Lewis Telethon 仪表盘](https://en.wikipedia.org/wiki/The_Jerry_Lewis_MDA_Labor_Day_Telethon#Tote_board)是对那场著名募捐活动中大屏幕计数板的深情致意，用来展示活动期间使用了多少互联网流量。而一个备受粉丝喜爱的可视化，则把互联网流量数据换算成等价的「多少页文本」「几部莎士比亚全集」，以及「多少部漫威电影」。

## 借助 Grafana Cloud 做出更大、更好、更大胆的仪表盘

为 2022 年的活动，Davis 和团队从 Grafana 6.1 升级到 Grafana 8.4，以便用上新的可视化与功能。「我非常喜欢那个 90 年代复古 LED 风格的[柱状图](https://grafana.com/docs/grafana/latest/visualizations/bar-chart/?pg=blog&plcmt=body-txt)，我们也在想办法把雷达图可视化用在一些独特的地方，」Davis 说。他还试用了 series override / transform / inverse plot 功能，在不使用复杂数学的前提下构建新仪表盘来处理进出流量的差异。「这对 Grafana 来说是一个相当不错的特性补充，」Davis 说。

> 💡 **译注**：inverse plot（反向绘制）解决的是一个很实际的展示问题：入向流量和出向流量若画在同一坐标轴上，出向往往只有入向的十分之一，被压成一条贴地的直线。反向绘制把其中一条序列的值取负后在同一个轴上呈现，两条曲线就变成上下对称的镜像，比例差异一目了然，也不需要为它单独做一个 Y 轴或写除法算百分比。这属于「用可视化技巧代替数学变换」的典型取舍。

他们还迁移到了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，用它来增强本地部署。通过并行推送重复的数据，团队得以验证未来活动是否有可能把所有东西都放到云上处理。

结果如何？今年在拉斯维加斯的活动上，他们拿出了更大、更好、更大胆的 Grafana 仪表盘与参会者分享。Jerry Lewis Telethon 仪表盘有了新外观，Davis 的团队还用新的 [candlestick 图](https://grafana.com/docs/grafana/latest/visualizations/candlestick/?pg=blog&plcmt=body-txt)和 LED 图更新了展示 CPU、内存和光功率水平（optical power levels）的可视化。

通过思考自己的受众、并找出哪些可视化能与他们产生共鸣，Davis 和团队打造出了极具吸引力的仪表盘，每年都让 Cisco Live 的参会者眼前一亮。对于构建自己的高影响力可视化，他最好的建议是什么？「从你的意图出发，」Davis 说。然后「看看手头有哪些有意思的东西可用，尤其是当你把多个来源的数据混搭在一起的时候——我就喜欢这个。」

*[观看完整演讲](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=building-grafana-dashboards-for-a-large-scale-deployment-in-a-tight-timeline-inside-cisco-live&plcmt=in-text)，了解更多来自 Cisco Live 团队的专家技巧，并看看那个著名的 Jerry Lewis Telethon 仪表盘的 2022 版本。我们 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=building-grafana-dashboards-for-a-large-scale-deployment-in-a-tight-timeline-inside-cisco-live&plcmt=in-text) 的所有场次现已可点播观看。*

---

## 总结

- **「大屏仪表盘」和「运维仪表盘」是两种产品**：前者要在 3 秒内让路过的人看懂，后者要在 30 秒内让值班的人定位故障。Cisco Live 的团队把两者分开做，专业面板保留 CPU、信号强度、温度这些硬指标，公众面板负责把流量翻译成可感知的单位。
- **升级的动机往往是可视化而不是性能**：从 6.1 到 8.4 跨了多个大版本，团队的收益点是 LED 柱状图、雷达图、candlestick 和 transform 能力——这些直接决定了「能不能把想讲的故事讲清楚」。
- **「单位换算」是最便宜的讲故事手法**：把字节换成「几部莎士比亚全集」「几部漫威电影」，不需要任何新数据，只需要一层展示侧的换算，却显著提升了非专业观众的参与度。
- **双写是迁移云之前最稳的试探方式**：本地与 Grafana Cloud 同时接收同样的数据，等于用真实负载做了一次影子验证，确认没问题再把关键路径切过去。
- **视觉技巧可以替代数学变换**：inverse plot 把进出流量镜像到同一轴上，避免为量级相差一个数量级的序列设计双 Y 轴或百分比换算——但这也意味着读图的人需要知道这是取负后的结果。
- 一句话概括：先想清楚「要让谁在几秒内看出什么」，再回头选图表类型——这正是 Davis 说的「从意图出发」。
