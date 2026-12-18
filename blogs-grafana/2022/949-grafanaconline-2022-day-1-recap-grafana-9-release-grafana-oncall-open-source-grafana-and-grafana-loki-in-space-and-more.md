# GrafanaCONline 2022 第一天回顾：Grafana 9 发布、Grafana OnCall 开源、Grafana 与 Grafana Loki 上天，还有更多

> 原文标题：GrafanaCONline 2022 Day 1 recap: Grafana 9 release, Grafana OnCall open source, Grafana and Grafana Loki in space, and more!
> 原文链接：https://grafana.com/blog/grafanaconline-2022-day-1-recap-grafana-9-release-grafana-oncall-open-source-grafana-and-grafana-loki-in-space-and-more/
> 发布日期：2022-06-16

---

## 核心要点

- 第一天开幕主题演讲由 CEO Raj Dutt、CGO Torkel Ödegaard、高级工程经理 Myrle Krantz 主讲，一口气放出了 **Grafana 9.0** 发布、新版 **Grafana Alerting**、**Grafana OnCall 开源**三件事。
- Dish Network 的 Earth Station Operations 团队用 Grafana + Grafana Loki 监控上行站物理设备（天线运动、射频信号电平）与全部节目内容，支撑 800 万卫星电视用户的持续在线。
- 他们的 Grafana 从 1 个本地实例长成多服务器、多用户、多团队平台，用法包括提前发现硬盘容量问题、发现工作异常的天线，甚至监控航天器脱轨。
- 天文摄影场景里，导星相机持续向赤道仪发修正脉冲，产生的海量指标存进 Grafana Cloud 后可视化——这是「指标数据天然超出人力观察范围」的一个典型样本。
- Apeel Sciences 用 Grafana 低代码平台实时监控全球果蔬涂层的处理过程，其涂层可把保鲜期延长最多 **2 倍**；Cisco Live 现场则是 28,000 名参会者、2,300 个无线 AP、650 台交换机、17,000 名欧洲参会者规模。
- Varland Plating 把数据从 Opto22 PLC 搬进 InfluxDB 与 MQTT broker，用 Grafana 做统一可视化——原有软件只支持折线图，且必须手工配置并常驻运行环境。

## 导读

这是 GrafanaCONline 2022 第一天议程的回顾，本质上是一份「你没到场时错过了什么」的索引：每一节都对应一场可以点播的演讲。它的价值不在于讲了某个技术细节，而在于用几张真实用户的脸说明 Grafana 的适用边界有多宽——卫星地面站、天文摄影、股票与加密货币的实时行情、果蔬保鲜涂层、电镀厂的 PLC、Cisco Live 的现场网络。读完你至少能判断：这六七个场景里，哪个和你的运维问题最像，值不值得回去看点播。

---

GrafanaCONline 2022 开局非常精彩，来自 Grafana 宇宙各处的消息令人兴奋，满满一天的 dashboard 展示了 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 如何被用在太空、工业 IoT、现场活动，甚至用于减少食物浪费的努力中。

你可以[免费观看 GrafanaCONline 2022 直播](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)，收看今天的精彩演讲阵容；也可以注册以便在 GrafanaCONline 于 6 月 17 日结束后收到全部会议录播的点播通知。

如果你错过了 GrafanaCONline 2022 第一天，下面是你要点。

## [开幕主题演讲](https://grafana.com/go/grafanaconline/2022/keynote-whats-new-in-grafana-9/?pg=blog&plcmt=body-txt)

GrafanaCONline 2022 以[开幕主题演讲](https://grafana.com/go/grafanaconline/2022/keynote-whats-new-in-grafana-9/?pg=blog&plcmt=body-txt)正式开场，出场的是 Grafana Labs CEO 兼联合创始人 Raj Dutt、首席 Grafana 官（CGO）兼联合创始人 Torkel Ödegaard，以及高级工程经理 Myrle Krantz。他们不仅预告了备受期待的 [Grafana 9.0 发布](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt)和全新改进的 [Grafana Alerting](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=grafanaconline-2022-day-1-recap-grafana-9-release-grafana-oncall-open-source-grafana-and-grafana-loki-in-space-and-more&plcmt=in-text) 体验，还为我们开源社区带来了一个好消息：[Grafana OnCall](https://github.com/grafana/oncall) 成为我们开源家族的最新成员，[把值班管理带给了开源社区](https://grafana.com/blog/2022/06/14/introducing-grafana-oncall-oss-open-source/?pg=blog&plcmt=body-txt)。

想看到 Grafana 9.0 最新功能的演示，请收看今天的「[Deep dive into Grafana 9](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt)」。想了解 Grafana Alerting 最新更新的实际效果，请报名 6 月 16 日（周四）08:00 PDT、17:00 CEST、15:00 UTC 的「[Alerting in Grafana 9: What's new and improved](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)」。

[注册](https://grafana.com/go/grafanaconline/2022/keynote-whats-new-in-grafana-9/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [Grafana 与 Grafana Loki 上天：监控 Dish Network 的地面站运营](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)

一个团队如何让 800 万卫星电视用户始终满意，靠持续在线让他们看上自己最爱的节目？答案是部署 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 来监控 Dish Network 上行站设施的物理部件（比如天线转动、射频信号电平等等），以及 Dish Network 的全部内容。

Dish Network 地面站运营部的系统管理工程师 Ted Raymond，介绍了 Grafana 和 Grafana Loki 如何帮助他的团队发现硬盘容量消耗异常、在天线工作不正常酿成问题之前就发现它、识别出整个组织中发射机性能的差异，甚至用 Grafana 监控航天器的脱轨过程。随着时间推移，他们从 1 个本地 Grafana 实例成长为多服务器、多用户、多团队的平台——而且还在继续扩张，因为用 Ted 的话说，Grafana「太简单了，它自己就建起来了」。

[注册](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [跟着星星走，用 Grafana Cloud 提升你的天文摄影](https://grafana.com/go/grafanaconline/2022/grafana-cloud-astrophotography-star-tracking/?pg=blog&plcmt=body-txt)

即便是业余爱好者，天文摄影也需要昂贵花哨的器材、赤道仪和相机。要拍出真正好的照片，你需要一台非常稳定且精准的赤道仪。你还需要一台导星相机，追踪某颗恒星的运动并向赤道仪发送修正脉冲，从而精确跟随它。这个追踪并发送导向脉冲的过程会产生海量指标数据——这些数据可以存进 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 并做可视化。在这场演讲中，高级解决方案工程师 Willie Engelbrecht 展示了导星出问题时会发生什么（星星糊掉、拖线的照片）、一些失败但仍然很酷的星系照片，以及那些星星排成一线、Grafana 帮助他拍出好照片的时刻。

[注册](https://grafana.com/go/grafanaconline/2022/grafana-cloud-astrophotography-star-tracking/?pg=blog&plcmt=body-txt)以获取点播观看权限。

> 💡 **译注**：导星（guiding）本质上是一个闭环控制系统——相机每几百毫秒测一次恒星偏离量，算出修正量，再驱动赤道仪。这意味着一晚上的拍摄会稳定产出上万条「误差—修正」时序记录，人眼根本看不过来，只能靠指标存储加阈值告警。这也是为什么天文摄影会出现在可观测性产品的用户案例里：它需要的正是「高频采集、长期保留、异常识别」这三件事。

## [用 Grafana Cloud 实时监控股票与加密货币](https://grafana.com/go/grafanaconline/2022/grafana-cloud-stocks-and-crypto-monitoring/?pg=blog&plcmt=body-txt)

在 Grafana Labs [最近的一次全公司黑客松](https://grafana.com/blog/2021/10/08/grafana-labs-hackathon-2021-meet-team-stonks-n-crypto/?pg=blog&plcmt=body-txt)上，一组工程师决定挑一个时序数据量极大的场景，而且那里的人们喜欢整天盯着时序图（最好是向右上走），并且最新信息（实时数据！）至关重要：机构与散户的股票、加密货币交易。在这场演讲中，这支黑客松团队展示了他们构建的实时股票/加密货币监控平台，把 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 和 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 通过 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 组合在一起。

[注册](https://grafana.com/go/grafanaconline/2022/grafana-cloud-stocks-and-crypto-monitoring/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [Apeel Sciences 如何用 Grafana 优化处理流程、减少食物浪费](https://grafana.com/go/grafanaconline/2022/apeel-sciences-automation-alerting-use-case/?pg=blog&plcmt=body-txt)

Apeel Sciences 是一家位于圣巴巴拉的农业科技公司，使命是与自然合作减少食物浪费、为所有人创造丰盛。Apeel 是一系列植物提取的涂层，用于新鲜果蔬。它由你每天吃的果蔬每一口里都存在的材料制成，在新果蔬表面形成一层可食用的「果皮」，帮助加固原有表皮、延缓腐败。受 Apeel 保护的农产品能保持新鲜美味长达两倍时间，从而帮助避免浪费，进而节约水这类宝贵资源、减少温室气体排放，助力缓解气候变化。

在这场演讲中，你会看到这家公司如何利用 Grafana 的低代码平台实时监控全球各地的食品处理过程，并在分散的运营团队之间建立协作。演讲还演示了 Apeel 团队如何用 Grafana 衡量特定时间窗口内、各地分支中任一食品的吞吐量。

[注册](https://grafana.com/go/grafanaconline/2022/apeel-sciences-automation-alerting-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [用 Grafana 可视化让工业 IoT 监控现代化](https://grafana.com/go/grafanaconline/2022/varland-plating-modernizes-industrial-iot-visualization-use-case/?pg=blog&plcmt=body-txt)

Varland Plating 是一家只有 60 名员工的电镀公司，几十年来一直使用 Opto22 制造的可编程逻辑控制器（PLC）。他们很喜欢这条产品线，投入太深，不可能把所有控制编程迁移到另一条线上。但简单说，他们觉得 Opto22 的数据可视化软件不够用：只有折线图，而且必须配置好图、还要有一个运行时环境在跑，数据才能被采集并绘制出来。

Varland Plating 技术副总裁 Toby Varland 介绍了他的团队如何开始把数据从 Opto22 PLC 迁移到 InfluxDB、MQTT broker 等地方以扩展能力——而这一切之所以可行，是因为有 Grafana 作为所有这些数据的统一可视化平台。成功的标志？Varland 的生产人员很喜欢它，不停追问什么时候能把工厂里的一切都换过来。Toby 说：「Grafana 真的满足了我们的一个刚需。」

[注册](https://grafana.com/go/grafanaconline/2022/varland-plating-modernizes-industrial-iot-visualization-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## [28,000 人、2,300 个无线接入点、650 台网络交换机，还有巨型 dashboard：Grafana 如何为 Cisco Live 提供数据可见性](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=blog&plcmt=body-txt)

Cisco Live 是网络行业规模最大的活动，在美国聚集超过 28,000 名参会者，在欧洲则是 17,000 名。这场为期一周的活动包括培训、新产品发布、现场实验室、主题演讲、合作伙伴产品展示、娱乐活动——以及超过 2,300 个无线接入点和 650 台网络交换机。

网络运营中心（NOC）团队把 Cisco 的商业管理产品与包括 Grafana 在内的开源方案并用，采集网络统计信息并展示关于大会的有趣指标。一面大型视频墙轮播一组 dashboard，展示活动统计——性能、消耗、设备数量、可用性和延迟测量。Cisco 杰出工程师兼 NOC 运营负责人 Jason Davis 重点介绍了 Grafana 在可视化网络、无线、计算、存储和参会者指标方面所扮演的重要角色。

[注册](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=blog&plcmt=body-txt)以获取点播观看权限。

## 别错过今天的 GrafanaCONline 2022 演讲！

[Deep dive into Grafana 9](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt) 8:00 PDT、17:00 CEST、15:00 UTC，讲者：Grafana Labs 的 Ivana Huckova、Torkel Ödegaard、Giordano Ricci

[Using Grafana and machine learning for real-time microscopy image analysis](https://grafana.com/go/grafanaconline/2022/theia-scientific-ml-for-image-analysis-use-case/?pg=blog&plcmt=body-txt) 8:55 PDT、17:55 CEST、15:55 UTC，讲者：Theia Scientific 的 Christopher Field 与 Volkov Labs 的 Mikhail Volkov

[How to get started in minutes with Grafana Mimir, our new horizontally scalable TSDB](https://grafana.com/go/grafanaconline/2022/grafana-mimir-migrate-your-metrics-in-minutes/?pg=blog&plcmt=body-txt) 9:25 PDT、18:25 CEST、16:25 UTC，讲者：Grafana Labs 的 Marco Pracucci 和 Peter Štibraný

[A beginner's guide to hacking electronics to display Grafana dashboards](https://grafana.com/go/grafanaconline/2022/wix-electronics-hacking-to-display-grafana-dashboards-use-case/?pg=blog&plcmt=body-txt) 9:55 PDT、18:55 CEST、16:55 UTC，讲者：[Wix.com](http://Wix.com) 的 Yonatan Mevorach

[Beyond tracing with Grafana Tempo: What do we do with all this data?](https://grafana.com/go/grafanaconline/2022/grafana-tempo-new-distributed-tracking-features/?pg=blog&plcmt=body-txt) 10:30 PDT、19:30 CEST、17:30 UTC，讲者：Grafana Labs 的 Annanay Agarwal、Marty Disibio、Joe Elliott、Koenraad Verheyden

[How Optum uses Grafana Enterprise for a top-to-bottom view of its healthcare website](https://grafana.com/go/grafanaconline/2022/optum-portal-monitoring-with-grafana-enterprise-use-case/?pg=blog&plcmt=body-txt) 11:00 PDT、20:00 CEST、18:00 UTC，讲者：Optum Digital 的 Mark G. Smith

[How Grafana helped me get healthier](https://grafana.com/go/grafanaconline/2022/physical-fitness-metrics-monitoring/?pg=blog&plcmt=body-txt) 11:30 PDT、20:30 CEST、18:30 UTC，讲者：Grafana Labs 的 Kristina Durivage

[Grafana Labs hackathon showcase: Doomfana, real-time drone tracking, and a panel plugin for geospatially aware data](https://grafana.com/go/grafanaconline/2022/hackathon-showcase-doom-drone-tracking-and-more/?pg=blog&plcmt=body-txt) 12:00 PDT、21:00 CEST、19:00 UTC，讲者：Grafana Labs 的 Stephanie Closson、Tabor Henderson、David Kim、Domas Lapinskas、Nathan Marrs、Bogdan Matei、Kostas Pelelis

完整 GrafanaCONline 2022 日程见[这里](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)。

另外别忘了，活动期间你可以在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=blog&plcmt=body-txt) 上与 Grafana 社区交流、获取 Grafana Labs 团队的最新消息。加入 #grafanacon 频道。

---

## 总结

- **三件大事同台**：Grafana 9.0 发布、Grafana Alerting 改版、Grafana OnCall 开源都放在第一天开幕主题演讲里，说明 2022 年 Grafana 的重心是「开箱可用」与「往告警、值班这类工作流上游延伸」。
- **监控对象的边界被反复试探**：卫星地面站的天线射频、天文摄影的导星脉冲、交易行情的实时数据、电镀厂的 PLC 寄存器——共同点是数据产生速度远超人工观察，才需要常驻的时序存储加 dashboard。
- **真实收益长什么样**：Apeel 的涂层让保鲜期延长最多 2 倍；Cisco Live 的 2,300 个 AP 与 650 台交换机靠一面视频墙看住；Varland 的工人在原软件只有折线图、还要求运行时环境时选择了 Grafana。
- **平台会自己长大**：Dish Network 从 1 个本地实例扩到多服务器、多团队，路径很朴素——先解决一个具体设备的可见性，再逐步纳入更多设备和团队。
- 对今天的读者，这篇回顾的主要用途是当索引用：遇到与自己场景相近的那一节，直接去看点播比读摘要有效得多。
