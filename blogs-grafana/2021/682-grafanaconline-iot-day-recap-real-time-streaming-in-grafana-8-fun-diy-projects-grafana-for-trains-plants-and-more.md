# GrafanaCONline IoT Day 回顾：Grafana 8 的实时流、好玩的自制项目，以及 Grafana 用在火车、工厂和植物上

> 原文标题：GrafanaCONline IoT Day recap: Real-time streaming in Grafana 8, fun DIY projects, Grafana for trains, plants, and more
> 原文链接：https://grafana.com/blog/grafanaconline-iot-day-recap-real-time-streaming-in-grafana-8-fun-diy-projects-grafana-for-trains-plants-and-more/
> 发布日期：2021-06-17

---

## 核心要点

- 第四天的主题是 IoT：Grafana Labs 应用副总裁 Ryan McKinley 把 Grafana 8.0 面向工业场景的改动归纳为三件事——Grafana Live 实时流、新可视化、以及「尽量少做处理、让服务尽可能惰性」的平台优化。
- Grafana Live 是 Grafana 8.0 为 IoT 提供的主打能力，用途是把实时事件与数据广播到 dashboard；演讲还预告了 8.1+ 的后续方向。
- 自制项目专场给出的门槛判断是「会拼乐高、会复制粘贴代码就能做」，项目包括室内舒适度监控、酸面团发酵监控、时间追踪、宠物追踪，以及用 Grafana Cloud 远程吹灭一支蜡烛。
- Siemens Mobility UK 把列车当成「轮子上的数据中心」，其数据摄取栈每天消费超过 100 万个数据点，并用 Grafana Enterprise 做运力规划这类在保持社交距离时期尤其重要的分析。
- American Metal Processing 是一家有 75 年历史的热处理厂，用 Grafana Cloud 监控工厂炉子，靠 stat panel、time graph 和带告警的 process variable 让 18 人的团队维持 7×24 可见性。
- Safecast 在 2011 年福岛事故后自建辐射监测网，至今累积超过 1.6 亿个数据点，是史上最大的开源本底辐射数据库，前端就架在 Grafana 上。

## 导读

这篇是 GrafanaCONline 2021 第二周第四天的会议回顾，回答的是「IoT 这件事在 Grafana 生态里到底长什么样」。它把六场演讲压缩成六段摘要：一场讲平台侧的 Grafana Live 与 8.0 的实时能力，一场讲零基础 DIY 项目，剩下四场是真实用户的落地案例——铁路、热处理厂、民间辐射监测网，还有一场关于开源职业路径的圆桌。读完你能快速判断两件事：Grafana 8.0 为「设备数据」补了哪些平台能力，以及别人把这些能力用在了什么奇怪而有效的地方。

---

[GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=blog&plcmt=in-text) 第二周正进行得火热！想追直播——或者在 6 月 17 日 GrafanaCONline 结束后看全部点播视频——请[在这里注册](https://grafana.com/about/events/grafanacon/2021/?pg=grafanaconline-iot-day-recap-real-time-streaming-in-grafana-8-fun-diy-projects-grafana-for-trains-plants-and-more&plcmt=in-text)。

如果你没能赶上昨天的演讲，下面是大会第四天你错过的东西：

## [Grafana 里的 IoT：实时流、新可视化，还有更多](https://grafana.com/go/grafanaconline/2021/grafana-iot/?pg=blog&plcmt=in-text)

Grafana 通常被用在大型 IT 基础设施项目上，但很多人也发现它是监控物理设备的好工具。Grafana Labs 应用副总裁 Ryan McKinley 展示了 Grafana 为支持工业与 IoT 项目所做的根本性改动，包括实时流、新的可视化，以及一些基础平台层面的改进（例如减少处理开销、让服务尽可能惰性）。McKinley 展示了一些 dashboard 示例，并重点介绍了 [Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=blog&plcmt=in-text) 里面向 IoT 的主打功能：Grafana Live——用来把实时事件和数据广播到 dashboard 的核心平台。他还讲解了在 Grafana 8.0 中如何从传感器流式传输数据，随后软件工程师 Atif Ali 上台做了演示。这场分享最后预告了 Grafana 8.1+ 中即将到来的东西。

> 💡 **译注**：Grafana Live 之所以是 IoT 场景的关键，是因为它把「刷新」这个动作从轮询变成了推送。8.0 之前，dashboard 的实时性靠前端定时重发查询来伪装，刷新间隔最短也要按秒算，而且每次都要走一遍完整的查询链路；Grafana Live 建立了一条持久的双向通道（基于 WebSocket，底层是 Centrifuge 协议），服务端可以主动把数据点推给面板。对工业设备来说这个差别很实际：一台机器的振动或温度异常可能只持续几百毫秒，轮询根本抓不到，而推送能拿到每一个点。同一场演讲里提到的「减少处理、让服务惰性」也是为这个场景服务的——高频数据不该在服务端被无谓地反复加工。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/grafana-iot/?pg=blog%3Fpg&plcmt=in-text)。

## [用 Grafana 做简单的 DIY IoT 项目](https://grafana.com/go/grafanaconline/2021/diy-iot/?pg=blog&plcmt=in-text)

Grafana Labs 高级工程经理 Ed Welch 和软件工程师 Ivana Huckova 分享了几个他们最喜欢的 IoT 项目，它们所需的投入和技术门槛都很低。（如果你会拼乐高、会复制粘贴代码，那你已经上路了。）Welch 简要介绍了 IoT 和 Arduino 这个开源电子平台，并给了一条实用建议：多订一些零件，并且做好弄坏东西的准备。他们的项目包括室内舒适度监控、[酸面团发酵监控](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/?pg=blog&plcmt=in-text)、时间追踪，以及一个用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 做的宠物追踪器。他们还演示了如何盯住一支正在燃烧的蜡烛——甚至隔着大洋把它吹灭。想了解这些项目的更多细节，看[这里](https://grafana.com/blog/2021/06/15/resources-for-easy-diy-iot-projects-with-grafana-arduino-prometheus-and-loki/?pg=blog&plcmt=in-text)。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/diy-iot/?pg=blog&plcmt=in-text)。

## [用 Grafana 从 IoT 列车传感器数据中创造价值](https://grafana.com/go/grafanaconline/2021/train-sensor-data/?pg=blog&plcmt=in-text)

你有没有想过，列车其实是「轮子上的数据中心」？Siemens Mobility UK 数字化开发与运营负责人 Martin Klimmek，以及 Siemens Mobility UK 云解决方案合作伙伴 Periscube, Ltd 的数据平台工程师 Haluk Tutuk 就是这么看的。Siemens 长期关注铁路领域的可观测性，Klimmek 解释了如今 Siemens Mobility 如何努力让开发者、客户和领域工程师之间的数据协作更顺畅。为了能主动出击，公司还想增强用数据去描述、解释和预测的能力，而 Grafana 帮他们做到了这一点。Klimmek 重点介绍了几个用例，包括 Siemens Mobility 如何用 Grafana 做运力规划——在保持社交距离的时期，这件事格外重要。随后 Tutuk 概述了公司的数据摄取栈（每天消费超过 100 万个数据点）和基础设施解决方案架构，其中包含 Grafana Enterprise。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/train-sensor-data/?pg=blog&plcmt=in-text)。

## [用 Grafana Cloud 提升制造工厂的效率](https://grafana.com/go/grafanaconline/2021/plant-efficiency-grafana-cloud/?pg=blog&plcmt=in-text)

在这场演讲中，American Metal Processing 总裁 Grant Pinkos 揭示了这家有 75 年历史的热处理公司如何使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 监控其制造工厂、确保高效运转。Pinkos 指出，Grafana 的好处之一是让数据采集变简单、能识别模式与预测性故障，并且摆脱了过时的数据采集与共享方式。他图解了他们用来监控公司炉子的信号链路，并谈到 7×24 的可见性（在工厂里和通过手机）如何帮助这个 18 人的团队掌握现场情况并及时响应。随后 Pinkos 分享了他们最常用的一些 Grafana dashboard 功能，包括 stat panel、time graph，以及带告警的 process variable。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/plant-efficiency-grafana-cloud/?pg=blog&plcmt=in-text)。

## [用 Grafana dashboard 让环境数据开放](https://grafana.com/go/grafanaconline/2021/open-environmental-data/?pg=blog&plcmt=in-text)

Safecast 的志愿站点可靠性工程师 Mat Schaffer 用一个简单的问题开场：你安全吗？你可能有四堵墙的物理保护，但他解释说，有很多东西是你未必看得见的，比如环境中的毒性来源。2011 年日本福岛第一核电站事故之后，公众拿不到可信的辐射信息——也没有足够的传感器去记录数据——于是一群志愿者成立了 [Safecast.org](http://Safecast.org)，自建了一套监测系统。这个最初靠胶带和旧手机起步的项目，如今拥有史上最大的开源本底辐射数据库，迄今已收集超过 1.6 亿个数据点。Schaffer 展示了他们用于数据采集的部分传感器（可以装在车里或户外），并概述了其数据摄取基础设施的运作方式。随后他演示了 Safecast 如何用各种 [Grafana dashboard](https://grafana.safecast.cc/) 可视化来自世界各地传感器的实时数据。

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/open-environmental-data/?pg=blog&plcmt=in-text)。

## [圆桌：开源领域的职业路径](https://grafana.com/go/grafanaconline/2021/careers-open-source/?pg=blog&plcmt=in-text)

Grafana Labs 高级社区经理 Sam Coren 主持了一场讨论，参与者是四位 Grafana Labs 团队成员：高级工程经理 Myrle Krantz、软件工程师 Uchechukwu Obasi 和 Vicky Lee，以及高级软件工程师、Prometheus maintainer Goutham Veeramacheneni。他们聊了一个略带争议的话题：靠开源拿薪水。小组先从各自加入 Grafana Labs 的迥异路径谈起。Veeramacheneni 坦率讲了第一次给开源做贡献时的挣扎，由此引出了关于导师制价值的讨论。随后 Coren 把话题转向对开源项目的非代码贡献，比如组织活动与会议、建设社区。小组还谈到了在开源世界与闭源世界工作的差异、开源社区带来的分享与反馈的好处，以及开源如何改变了他们的人生。

（有兴趣来 Grafana Labs 工作吗？我们在招人！去我们的[招聘页面](https://grafana.com/about/careers/?pg=blog&plcmt=in-text)看看开放职位。）

这场分享的点播[在这里](https://grafana.com/go/grafanaconline/2021/careers-open-source/?pg=blog&plcmt=in-text)。

## 今天的议程

[Grafana 告警的下一步](https://grafana.com/go/grafanaconline/2021/alerting/?pg=blog&plcmt=in-text)，讲者 Myrle Krantz、Oana Mangiurea、Sofia Papagiannaki、Josue Abreu 和 Kyle Brandt（Grafana Labs），太平洋时间 9:00 / 东部时间 12:00 / UTC 16:00

[把 dashboard 代码化，简化版](https://grafana.com/go/grafanaconline/2021/dashboards-as-code/?pg=blog&plcmt=in-text)，讲者 Jessica Brown、Malcolm Holmes、Sam Boyer 和 Ying Wang（Grafana Labs），太平洋时间 9:45 / 东部时间 12:45 / UTC 16:45

[如何用 Grafana Cloud 大规模搭建并可视化 synthetic monitoring](https://grafana.com/go/grafanaconline/2021/synthetic-monitoring-grafana-cloud/?pg=blog&plcmt=in-text)，讲者 Yashvardhan Kukreja（Grofers），太平洋时间 10:30 / 东部时间 13:30 / UTC 17:30

[用 Grafana 近乎实时地向公众通报 Covid 的经济影响](https://grafana.com/go/grafanaconline/2021/covid-public-dashboard/?pg=blog&plcmt=in-text)，讲者 Dénes Csala（兰卡斯特大学），太平洋时间 10:55 / 东部时间 13:55 / UTC 17:55

[SOFIA 空中天文台上的 Grafana](https://grafana.com/go/grafanaconline/2021/airborne-astronomical-observatory/?pg=blog&plcmt=in-text)，讲者 Ronan Higgings（科隆大学），太平洋时间 11:20 / 东部时间 14:20 / UTC 18:20

[用 Grafana Stack 搭建 360 度可观测性平台](https://grafana.com/go/grafanaconline/2021/360-observability-grafana-stack/?pg=blog&plcmt=in-text)，讲者 Boris Gdalevich（KKR），太平洋时间 11:45 / 东部时间 14:45 / UTC 18:45

完整的 GrafanaCONline 2021 日程看[这里](https://grafana.com/about/events/grafanacon/2021/sessions/?pg=blog&plcmt=in-text)。

另外别忘了，你可以在活动期间通过 Slack 与 Grafana 社区交流、获取 Grafana Labs 团队的最新动态。[在这里注册](https://slack.grafana.com/?pg=blog&plcmt=in-text)并加入 #grafanaconline 频道。

---

## 总结

- **平台能力的核心增量是 Grafana Live**：Grafana 8.0 为 IoT 补的不是某个面板，而是一条服务端主动推送的通道，这才让「几百毫秒级的设备异常」变得可观测。
- **案例的跨度说明了适用面**：从 18 人热处理厂到每天百万数据点的铁路车队，再到民间辐射监测网，共同点是「数据源在物理世界、看的人不在机房」。
- **Siemens 那条最值得学的是目标而不是工具**：他们明确把数据能力分成描述、解释、预测三层，Grafana 只是最上面那层展示，底下摄入栈要自己搭。
- **Safecast 是「传感器不足时自建」的样板**：1.6 亿个数据点靠志愿者与旧手机攒出来，说明开放数据的瓶颈往往在采集端而不是可视化端。
- **别把回顾当教程**：这里每段只有半页，真正的操作细节都在各自的点播链接里。
- 一句话：这一天的主题不是「Grafana 能做 IoT」，而是「当数据来自物理设备时，实时性和惰性处理比功能数量更重要」。
