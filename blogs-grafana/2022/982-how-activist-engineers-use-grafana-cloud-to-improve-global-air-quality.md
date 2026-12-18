# 行动派工程师如何用 Grafana Cloud 改善全球空气质量

> 原文标题：How activist engineers use Grafana Cloud to improve global air quality
> 原文链接：https://grafana.com/blog/how-activist-engineers-use-grafana-cloud-to-improve-global-air-quality/
> 发布日期：2022-08-03

---

## 核心要点

- 哈佛大学 2021 年的一项研究显示，化石燃料造成的空气污染要为全球每 5 例死亡中的 1 例负责；这个数字直接催生了 DesignSpark 的「Air Quality Project」。
- DesignSpark 是英国 RS Components 旗下的设计工程社区，有 120 万工程师，每月新增约 1 万名成员；Pete Wood 的提法是培养一批「行动派工程师」（activist engineers）。
- 硬件是开源的 Environmental Sensor Design Kit（ESDK），用 DesignSpark 的 CAD 工具设计，测三类室内指标：颗粒物、VOC（挥发性有机物）、CO₂。传感器不做校准，因此看的是趋势而非精度。
- 数据链路的落点是 Grafana Cloud：传感器数据存进托管的 Prometheus（由 Grafana Mimir 驱动），再用可定制的 Grafana dashboard 画折线图和柱状图。
- 项目分两阶段：第一阶段把套件发给全球 12 位工程领域 KOL 做出示范项目；第二阶段再开放给 50 名工程师，并把数据公开，最后要用 Grafana dashboard 给全球约 10 个 hack space 排「空气最干净」排行榜。

## 导读

这是一篇用户案例，主角不是 Grafana 的技术细节，而是一个「传感器 + 公民科学 + 托管可观测性后端」的组合：便宜的、不校准的传感器负责产生趋势数据，Grafana Cloud 负责存储与呈现，社区负责扩大样本量。文中有两个值得留意的判断：一是设计者明确承认精度不够、只看趋势，这决定了这套数据能用来做什么、不能用来做什么；二是第一阶段用 12 位有影响力的工程师做示范项目、第二阶段再放开并公开数据，是一种很典型的社区冷启动路径。如果你在做 IoT 或环境监测类项目，这条链路的组件选择可以直接参考。

---

随着气候变化和其他环境因素推动污染率和地面臭氧水平上升，糟糕的空气质量正成为日益严重的全球问题。事实上，根据哈佛大学开展的一项 [2021 年研究](https://www.hsph.harvard.edu/c-change/news/fossil-fuel-air-pollution-responsible-for-1-in-5-deaths-worldwide/)，化石燃料造成的空气污染要为全球每 5 例死亡中的 1 例负责。

这个惊人的数字启发了 [Air Quality Project](https://www.rs-online.com/designspark/air-quality-project)，它是设计工程社区 [DesignSpark](https://www.rs-online.com/designspark/home) 发起的第一个「行动派工程」（activist engineering）计划。DesignSpark 隶属于英国电子、电气与工业元件分销商 RS Components。

「我们的社区里有 120 万名工程师，每月还有 1 万名新成员进入平台，」DesignSpark Experience 负责人 Pete Wood 说。「我们怎么帮助、影响、推广并赋能这些设计工程师，让他们以更可持续的方式思考和设计，从而作为一个集体联合起来，构建这样一场行动派工程师的运动？」

## 「一件推动正向行动的工具」

在 GrafanaCONline 2022 的演讲[「用公民科学与 Grafana Cloud 激发行动派工程，改善全球空气质量」](https://grafana.com/go/grafanaconline/2022/design-spark-air-quality-monitoring-use-case/?pg=blog&plcmt=body-txt)（现在可以[按需观看](https://grafana.com/go/grafanaconline/2022/design-spark-air-quality-monitoring-use-case/?pg=blog&plcmt=body-txt)）中，Wood 讲述了全托管的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 平台和 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt) 如何在 DesignSpark 打造 Environmental Sensor Design Kit（用于测量室内空气污染物）的过程中发挥关键作用。

这套开源传感器套件使用 DesignSpark 的 CAD 工具设计，可评估颗粒物水平（大气空气质量）、VOC（Volatile Organic Chemicals，即会向室内空气释放「off-gas」的挥发性有机化合物）以及 CO₂ 水平（室内二氧化碳浓度过高已被证明与[认知和健康问题](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3548274/)相关）。「这些传感器没有校准，所以它关注的完全是趋势，而不是精度，」Wood 说。「它是一件帮助推动正向行动的工具。」

为了启动这项计划，套件被寄给了全球 12 位工程领域有影响力的人。「我们请他们做一些真正酷的项目，用上我们的 ESDK 套件，」Wood 说。「然后我们想让他们分享自己的故事和数据，从而激励社区里的其他人来参与下一阶段。」

这些 beta 测试者的创新项目包括英国工程师 Michael Omotosho 的 Mindful Droid，用来提升人们对学校周边污染的关注。它的灵感来自 [2013 年那场悲剧性的死亡](https://www.theguardian.com/environment/2020/dec/16/girls-death-contributed-to-by-air-pollution-coroner-rules-in-landmark-case)：9 岁的 Ella Kissi-Debrah 因伦敦住处附近空气污染过重引发哮喘而去世。伦敦工程师 Jude Pullen 的 CO2 Canary 则在 CO₂ 水平过高时提醒用户。「我想大家都听说过矿井里的金丝雀这个说法，」Wood 说。「这就是那只探测 CO₂ 水平的金丝雀。」

为了存储并可视化工程师们采集到的宝贵数据，DesignSpark 在 Grafana Cloud 里找到了一个一体化方案。除了把传感器数据存进托管的 Prometheus 时序数据库（由 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 驱动），DesignSpark 团队还利用了 Grafana 可定制的 dashboard，因为「你能很快用折线图和柱状图以简单的方式把东西可视化出来，」Wood 说。「限制只在于你的想象力。这个平台能做的事太多了。」

下图是这套链路的数据流向——从 DIY 传感器到公开 dashboard：

![传感器套件采集颗粒物、VOC、CO₂ 三类指标，数据写入 Grafana Cloud 托管的 Prometheus（由 Mimir 驱动），再由 Grafana dashboard 以折线图/柱状图呈现，最后以公开数据的形式回馈社区。](/images/posts/grafana/982-how-activist-engineers-use-grafana-cloud-to-improve-global-air-quality/01-data-flow.svg)

## 接下来

在第二阶段，DesignSpark 把他们的空气质量实验开放给另外 50 名工程师，随后把这些数据发布到公共领域，以激励更多人加入空气监测网络。「我们大概有来自世界各地的 10 个 hack space，」Wood 解释道。「我们打算在 Grafana dashboard 里为所有 hack space 做一个排行榜，把它游戏化，看谁的空气最干净。」

Wood 把 DesignSpark 这次踏入行动派工程的尝试归功于 Grafana Cloud。「Grafana Cloud 平台在让我们的项目落地这件事上非常出色，」Wood 说。「我知道我们只是刚刚触到它能力的表面。」

*想进一步了解 DesignSpark 的空气质量监测项目、以及 Grafana dashboard 如何帮助创造正向改变，请[观看完整场次](https://grafana.com/go/grafanaconline/2022/design-spark-air-quality-monitoring-use-case/?pg=how-activist-engineers-use-grafana-cloud-to-improve-global-air-quality&plcmt=in-text)。所有 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=how-activist-engineers-use-grafana-cloud-to-improve-global-air-quality&plcmt=in-text) 场次现在都可按需观看。*

> 💡 **译注**：为什么 Wood 要强调「不校准，只看趋势」？这不是谦虚，而是这类项目成立的前提。校准过的颗粒物/VOC 传感器价格高一个数量级，社区项目铺不开量；不校准的传感器则有漂移和个体差异，绝对值不可比，但同一支传感器随时间的相对变化仍然可信。所以这套设计只能回答「我这里的空气今天比上周差吗」「哪个 hack space 相对更干净」，不能回答「PM2.5 是否达到某个法定限值」。把这条边界说清楚，既避免了数据被误用，也让低成本方案有了正当的适用场景——这正是「公民科学」数据常见的取舍。

---

## 总结

- **一个统计数字可以成为项目的起点**：哈佛 2021 年「化石燃料污染占全球死亡 1/5」的研究，是 DesignSpark 发起 Air Quality Project 的直接动因；而 9 岁女孩 Ella Kissi-Debrah 的案例则成了具体项目 Mindful Droid 的灵感来源。
- **低成本传感器 + 明确的数据边界 = 可用的公民科学**：套件测颗粒物、VOC、CO₂ 三类室内指标，但明确不校准，只用于看趋势。这条边界决定了它的结论只能做相对比较，不能做合规判定。
- **托管后端把「做项目」的门槛压到最低**：数据存进 Grafana Cloud 里由 Mimir 驱动的托管 Prometheus，可视化直接用 Grafana dashboard 的折线图/柱状图，团队不必自建时序库和前端。
- **社区冷启动靠「示范 + 开放」两步**：先找 12 位有影响力的工程师做示范项目、分享故事和数据，再开放给 50 人并把数据放到公共领域，最后用排行榜（gamify）驱动持续参与。
- **规模数据本身就说明了选题的合理性**：120 万工程师的社区、每月 1 万新增成员，这既是 DesignSpark 的资产，也是「行动派工程师」这个提法能成立的前提。
