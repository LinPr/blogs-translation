# Grafana dashboard 的 2022：年度最值得回味的用例

> 原文标题：Grafana dashboards in 2022: Memorable use cases of the year
> 原文链接：https://grafana.com/blog/grafana-dashboards-in-2022/
> 发布日期：2022-12-31

---

## 核心要点

- 2022 年社区用 Grafana dashboard 盯的东西跨度极大：从独居老人的起居、Tesla Model 3、酸面团酵种，到 NERSC 的高性能计算（HPC）机房。
- Theia Scientific 把机器学习、计算机视觉与 Grafana 组合做显微镜图像的实时分析，某些场景下把人工成本降低 80%，结果从「以年 / 月计」缩短到「以秒计」。
- NERSC 用 Grafana 做出了实时的 psychrometric chart（湿空气状态图），把数据中心送风状态可视化，用于维持 HPC 系统的严格容差。
- 农业、海事、卫星通信、医疗健康服务等场景都出现了「把实时数据搬到 dashboard 上」的共同模式：传感器 / 设备 → 边缘或云端存储 → Grafana 可视化与告警。
- Cisco Live 一场活动要监控 28,000 人、2,300 个无线接入点、650 台网络交换机，dashboard 同时承担对外展示与对内决策两种职责。
- Energinet 用 Grafana Enterprise 的 geomap panel 不只发现海底电缆泄漏，还能反推是谁或什么造成了电缆故障。

## 导读

这是一篇年度用例合集，价值不在技术深度，而在于展示同一个工具在完全不同的领域里被用成什么样。作者按场景串起了十几个案例，每个都指向同一套模式：把物理世界的量变成时序数据，再让 dashboard 承担「看一眼就知道是否正常」的职责。读完后你可以对比自己团队的用法，尤其是在「给非技术干系人看的 dashboard 该长什么样」这件事上，这些案例提供了不少参照。

---

在 Grafana Labs，我们最喜欢的事情之一就是看到 Grafana dashboard 真正被用起来。过去一年里，Grafana 社区的成员 —— 公司内外都有 —— 分享了他们使用 dashboard 的独特方式，从照看年迈父母的家、监控一辆 Tesla，到盯着一条名叫 Pretzel 的蟒蛇。让我们回顾一些既吸睛又有信息量的成果：

## [照顾所爱之人](https://grafana.com/blog/2022/03/16/taking-care-of-your-loved-ones-with-grafana-and-other-open-source-solutions/?pg=blog&plcmt=body-txt)

作为本职工作的一部分，[SmartLiving.Rocks](https://smartliving.rocks/) 创始人 Amon Reich 参与过一个关于 Ambient Assisted Living（AAL，环境辅助生活）的政府项目 —— 也就是用智能技术来支持和照护独居在家的老年人。当他自己需要想办法留意年迈父亲的健康与活动情况时，他的私人生活和工作生活汇合了。

在一篇[客座博客](https://grafana.com/blog/2022/03/16/taking-care-of-your-loved-ones-with-grafana-and-other-open-source-solutions/?pg=blog&plcmt=body-txt)中，他解释了如何通过改造父亲已有的智能家居设备（原先主要用来控制灯光）并把它接到 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) dashboard 上，搭建出 [SeniorenSmarthome](https://github.com/SeniorenSmarthome/Grafana/) 系统。借助传感器和 Grafana，他可以追踪移动侦测、咖啡机是否开着、浴室湿度是否升高（这意味着父亲在洗澡）等信息。「这些信息让我知道他正按日常节奏生活，不只是让我安心，」他说，「而且比请护工或让父亲搬离自己的家要便宜得多。」

## [分析科学图像](https://grafana.com/blog/2022/04/29/how-theia-scientific-and-volkov-labs-use-grafana-and-ai-to-analyze-scientific-images/?pg=blog&plcmt=body-txt)

在一篇[客座文章](https://grafana.com/blog/2022/04/29/how-theia-scientific-and-volkov-labs-use-grafana-and-ai-to-analyze-scientific-images/?pg=blog&plcmt=body-txt)以及 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上的一场[演讲](https://grafana.com/go/grafanaconline/2022/theia-scientific-ml-for-image-analysis-use-case/?pg=blog&plcmt=body-txt)中，[Theia Scientific](https://www.theiascientific.com/) 总裁、管理成员兼首席开发者 Chris Field 和 Volkov Labs 创始人兼 CEO Mikhail Volkov 分享了他们如何用 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 与机器学习[做实时的显微图像分析](https://grafana.com/go/grafanaconline/2022/theia-scientific-ml-for-image-analysis-use-case/?pg=blog&plcmt=body-txt) —— 这种技术在制造业质量控制、学术研究等场景都有应用。流程是用 PC、iPad 或相机这类数字设备在显微镜上捕获图像，然后基于图像统计或测量其中某些特征的大小。

通过把机器学习、计算机视觉和 Grafana 结合起来，他们实现了工作流自动化，从而能对显微图像做实时或「在线」分析。在某些场景下这降低了 80% 的人工成本，并帮助把分析结果从以年 / 月计缩短到以秒计交付。

## [盯住一辆 Tesla](https://grafana.com/blog/2022/06/02/how-to-monitor-a-tesla-with-grafana-cloud/?pg=blog&plcmt=body-txt)

[高级解决方案工程师 Matt Stewart](https://grafana.com/author/matt_stewart/?pg=grafana-dashboards-in-2022&plcmt=in-text) 3 月加入 Grafana Labs 时，决定通过监控自己的 Tesla Model 3 来更好地了解 Grafana。「看到 Tesla 的 API 是可以用的，我觉得这是个不错的学习机会，」他说。「而且我觉得看看能收集到哪些有趣的用量洞察会很有意思，比如 OTA 升级是否成功、追踪充电状态、上个月开了多少英里、有没有哪扇门忘了锁等等。」在[他的文章](https://grafana.com/blog/2022/06/02/how-to-monitor-a-tesla-with-grafana-cloud/?pg=blog&plcmt=body-txt)里，他完整走了一遍自己的配置：一个 [Grafana Cloud 账户](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)、[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)（装在树莓派上）以及一个 [teslafi\_exporter](https://github.com/neredera/teslafi_exporter)。

## [追踪酸面团酵种的生长](https://grafana.com/blog/2022/06/09/how-to-monitor-a-sourdough-starter-with-prometheus-and-grafana-cloud/?pg=blog&plcmt=body-txt)

作为她 [2020 年那篇酸面团酵种监控文章](https://grafana.com/blog/2020/06/17/how-to-monitor-a-sourdough-starter-with-grafana/?pg=grafana-dashboards-in-2022&plcmt=in-text)的[续篇](https://grafana.com/blog/2022/06/09/how-to-monitor-a-sourdough-starter-with-prometheus-and-grafana-cloud/?pg=blog&plcmt=body-txt)，Grafana Labs 软件开发工程师 [Ivana Huckova](https://grafana.com/author/ivana/?pg=grafana-dashboards-in-2022&plcmt=in-text) 分享了她如何升级自己用来追踪酵种温度、湿度和高度的装置。「现在采集到的数据会进入 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) —— 那个存储 Prometheus 指标的开源时间序列数据库 —— 位于 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中，数据再在 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 里被可视化成漂亮的图表，」她说。「在 Grafana 里，你可以追踪指标随时间的变化，甚至可以设置告警，提醒你什么时候该喂酵种了。」

## [掌握硬水软化器的状态](https://grafana.com/blog/2022/06/24/monitoring-a-hard-water-softener-at-home-with-grafana-cloud/?pg=blog&plcmt=body-txt)

你知道 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 能帮忙避免皮肤干燥和管道损坏吗？高级解决方案工程师 [Willie Engelbrecht](https://grafana.com/author/willie_engelbrecht/?pg=grafana-dashboards-in-2022&plcmt=in-text) 就发现了这一点：他用一块 ESP32 微控制器和 Grafana Cloud 搭了一套系统，监控家里的硬水软化器，追踪水箱里盐块的高度，并在需要更换时给他发告警。

「多亏了 Grafana Cloud，我再也不会忘记及时换盐了，」他[在文章里](https://grafana.com/blog/2022/06/24/monitoring-a-hard-water-softener-at-home-with-grafana-cloud/?pg=blog&plcmt=body-txt)说。「我一家人的皮肤、我们的管道和电器都非常感谢，而且我现在也不必担心将来要为修复硬水造成的损坏花钱。」

## [让宠物蟒蛇住得舒服](https://grafana.com/blog/2022/09/09/monitoring-a-pet-python-with-grafana/?pg=blog&plcmt=body-txt)

一条名叫 Pretzel 的蛇是这篇[客座文章](https://grafana.com/blog/2022/09/09/monitoring-a-pet-python-with-grafana/?pg=blog&plcmt=body-txt)的主角，作者是 IT 顾问 Paul Leroy 和他的女儿 Astri。当 Astri 想要一条宠物蟒蛇时，Paul 意识到得花些功夫才能确保它在英国家里那个温控饲养箱中过得舒服。两人用传感器加上 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、InfluxDB、Mosquitto 和 Node-RED 搭了一套监控与告警系统。这套系统是移动的，而且简单到 Astri（一名中学生）都能用。

在他们的一块 dashboard 里，他们设置了几个关键 panel，用来显示饲养箱的湿度以及不同区域的温度。图表追踪湿度与温度随时间的变化，供告警做分析；他们还能看到输入数据（以及数据缺口）和 Influx 测试点，后者让 Paul 知道是传感器还是 Node-RED 丢了数据。

尽管 Paul 说还有些地方需要调整，他报告说：「Pretzel 状态不错。」

## [把健身指标可视化](https://grafana.com/blog/2022/09/26/how-runners-and-cyclists-can-sync-garmin-devices-to-grafana-cloud-to-analyze-fitness-metrics/?pg=blog&plcmt=body-txt)

Grafana Labs 的解决方案工程师、跑友 [Emil A. Siemes](https://grafana.com/author/emil_siemes_en/?pg=grafana-dashboards-in-2022&plcmt=in-text) 和 [Stefan Kupstaitis-Dunkler](https://grafana.com/author/stefan_kupstaitis_dunkler/?pg=grafana-dashboards-in-2022&plcmt=in-text) 合作了一个项目：用 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 和一块 IoT 传感器 —— 一只 Garmin 运动手表 —— 把跑步指标可视化到 Grafana dashboard 上。

在他们的[博客文章](https://grafana.com/blog/2022/09/26/how-runners-and-cyclists-can-sync-garmin-devices-to-grafana-cloud-to-analyze-fitness-metrics/?pg=blog&plcmt=body-txt)里，他们走了一遍自己的配置，并指出这个项目有一个更广的适用场景，不局限于运动追踪器或人体遥测：「这套架构可以作为 IoT 的范例，适用范围要广得多：简单设备没有直连互联网的能力，它们与算力更强、能上网的边缘设备通信。」

下图是这类「边缘转发」模式的通用形态，文中多个用例都是它的变体：

![这些用例共用的模式：传感器或设备先把数据交给边缘节点，边缘节点再接上网络把数据写入 Grafana Cloud，最后由 dashboard 与告警对外呈现。](/images/posts/grafana/1088-grafana-dashboards-in-2022/01-edge-iot-pattern.svg)

## [监控高性能计算系统](https://grafana.com/blog/2022/10/14/how-to-monitor-high-performance-computing-system-health-with-grafana-and-psychrometric-charts/?pg=blog&plcmt=body-txt)

美国国家能源研究科学计算中心（[NERSC](http://nersc.gov/)）是一座现代数据中心，承载着两套强大的高性能计算（HPC）系统，服务于全球的遗传学、物理学、地质学等科学研究。任何偏离特定空气条件参数的情况都可能让 NERSC 的 HPC 系统性能下降，因此监控温度与湿度至关重要。NERSC 关键设施工程师 Nicolas Ventura 贡献了一篇[客座文章](https://grafana.com/blog/2022/10/14/how-to-monitor-high-performance-computing-system-health-with-grafana-and-psychrometric-charts/?pg=blog&plcmt=body-txt)，介绍了他们如何把空气条件数据图表与 Grafana 集成，快速、轻松地监控 HPC 系统的送风条件。

数据中心遵循一套标准化的环境参数，以帮助维持效率并最大化计算设备的寿命。「这些参数不只是干球温度，还包括湿球温度、露点温度和相对湿度，」Ventura 解释道。「它们被称为湿空气状态变量，组合起来就是[湿空气状态](https://www.sciencedirect.com/topics/engineering/psychrometrics)。我们的系统对空气状态有严格的容差要求，所以把状态可视化能帮我们快速采取行动，让数据中心保持健康。」

Ventura 说，他们其实只需要知道两个湿空气属性就能「确定状态」，也就是说，其余所有状态变量都可以由其中任意两个推算出来。他们通过一张[湿空气状态图](https://www.sciencedirect.com/topics/engineering/psychrometric-chart)来完成这件事。

「我在楼宇基础设施组的一些同事很久以来一直想要一张实时的湿空气状态图 —— 于是我们用 Grafana 做出了这个方案，」他说。他解释了自己如何构建了一个名为「Psychart」的项目，目标是把湿空气状态图集成进 Grafana（如下图所示）。

> 💡 **译注**：湿空气状态图把干球温度、湿度比、相对湿度、露点、焓值等参数画在同一张图上，任意两条线相交就唯一确定了空气状态。对机房来说「看图」比「读数值」快得多：一眼就能看出当前状态是否偏离推荐包络区，这也是 NERSC 愿意为此专门做一个 Grafana 项目的原因。

「[这个项目是开源的、可免费下载](https://github.com/nicfv/Psychart)，对我们冷却站以及许多其他场景来说，它已被证明是一个极其有用的可视化工具，」他说。

## 而这还不是全部……

2022 年，我们还重点介绍了大量[客户成功案例](https://grafana.com/success/?pg=blog&plcmt=body-txt)。来看看其中一些令人印象深刻的 dashboard：

## [远程监控农作物](https://grafana.com/blog/2022/04/14/how-agritech-used-iot-and-grafana-to-help-industrial-hemp-farmers-hit-a-new-production-high/?pg=blog&plcmt=body-txt)

农业科技咨询公司 [AgriTech](https://www.smartgrowagritech.com/) 使用传感器数据分析、AI、IoT 和 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)，帮助农民 —— 比如弗吉尼亚州最大的工业大麻纤维种植者之一 [Pure Shenandoah](https://pureshenandoah.com/) —— 改善作物健康、最大化产量（以及由此带来的利润）、降低成本并抵消 CO2 排放。

## [追踪下一代海事船舶](https://grafana.com/blog/2022/05/06/monitoring-next-generation-maritime-vessels-at-royal-ihc-with-grafana-cloud/?pg=blog&plcmt=body-txt)

海事技术供应商 [Royal IHC](https://www.royalihc.com/en) 以为客户那些装满传感器的疏浚船提供可靠、集成的解决方案而闻名。借助 Grafana —— 先是 [OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt)，然后是 [Grafana Cloud Advanced](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 套餐 —— 他们做出了既能提供船队整体视图、又能展示生产、燃油消耗、服务时长、大气条件和告警状态等关键性能指标的 dashboard。

## [用实时数据提升可用性](https://grafana.com/blog/2022/07/21/how-to-improve-uptime-with-real-time-monitoring-grafana-dashboards-and-grafana-loki-inside-dish-networks-observability-stack/?pg=blog&plcmt=body-txt)

对 [Dish Network](https://grafana.com/blog/2022/07/21/how-to-improve-uptime-with-real-time-monitoring-grafana-dashboards-and-grafana-loki-inside-dish-networks-observability-stack/?pg=grafana-dashboards-in-2022&plcmt=in-text) 来说 —— 这家公司提供的产品从 Dish 与 Sling TV 一直到零售无线服务和 5G 网络 —— 监控卫星通信设备对维持 Dish 全美 2,000 万用户的极高可用性来说是任务关键。

在 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 的一场题为「[Grafana and Grafana Loki in space: Monitoring Earth Station Operations for Dish Network](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)」（可[点播观看](https://grafana.com/go/grafanaconline/2022/dish-network-earth-station-operations-monitoring-use-case/?pg=blog&plcmt=body-txt)）的演讲中，系统管理工程师 Ted Raymond 分享了他们团队如何用 Grafana 配合实时 dashboard，从上行链路设备性能到天气状况都看得见，从而把本已出色的可用性再推高一步。

## [检测泄漏，也顺便破案](https://grafana.com/blog/2022/08/19/how-denmarks-energinet-uses-grafana-enterprise-to-monitor-underwater-energy-cables-and-do-detective-work/?pg=blog&plcmt=body-txt)

[Energinet](https://energinet.dk/) 是一家由丹麦气候、能源与公用事业部拥有的独立公共企业，负责维护穿越北海、波罗的海以及 Skagerrak（丹麦、瑞典、挪威之间的海峡）的高压变电站与电缆。多亏了 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=grafana-dashboards-in-2022&plcmt=in-text)，Energinet 现在有了能向团队成员告警高压开关设备泄漏的 dashboard，而且借助 Grafana 的 [geomap](https://grafana.com/docs/grafana/latest/visualizations/geomap/?pg=grafana-dashboards-in-2022&plcmt=in-text) panel，还能帮他们判断是谁或什么造成了电缆故障。

## [为大型线下活动提供数据可见性](https://grafana.com/blog/2022/09/12/building-grafana-dashboards-for-a-large-scale-deployment-in-a-tight-timeline-inside-cisco-live/?pg=blog&plcmt=body-txt)

[GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上那场题为「[28,000 people, 2300 wireless access points, 650 network switches, and jumbo dashboards: How Grafana provides data visibility at Cisco Live](https://grafana.com/go/grafanaconline/2022/cisco-live-telemetry-visualization-use-case/?pg=blog&plcmt=body-txt)」的演讲，揭示了 Cisco 如何打造有吸引力的 Grafana dashboard，既让公司年度活动的参会者觉得有趣，又为团队成员和干系人提供任务关键的洞察。

## [查看网站性能](https://grafana.com/blog/2022/10/26/reduce-mttr-and-improve-ux-with-grafana-enterprise-inside-optums-observability-stack/?pg=blog&plcmt=body-txt)

总部位于美国的健康服务企业 [Optum](https://www.optum.com/) 一直在用 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 构建一套网站性能监控系统，让组织内从高管层到管理员再到开发团队的人都能轻松访问并解读数据，从而做出更好的决策。

[GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 上的演讲「[How Optum uses Grafana Enterprise for a top-to-bottom view of its healthcare website](https://grafana.com/go/grafanaconline/2022/optum-portal-monitoring-with-grafana-enterprise-use-case/?pg=blog&plcmt=body-txt)」解释了 Optum 制作 dashboard 的团队如何确保所有信息都被放进上下文，让查看者能快速把当前指标与历史数据对比，看出性能随时间的变化。

我们期待 2023 年看到更多出色的作品！

*想和社区分享你的 Grafana 故事和 dashboard 吗？给我们发个邮件到* *[stories@grafana.com](mailto:stories@grafana.com)**。*

---

## 总结

- **这套模式的复用性来自「传感器 → 时序数据 → dashboard」这条最小链路**：老人起居、酵种、软化器、蟒蛇饲养箱、跑步手表，形态各异但链路完全一致，说明门槛不在数据规模，而在能否把物理量稳定地变成指标。
- **dashboard 的读者决定它的设计**：给高管看的 Optum 页面要做历史对比与上下文，给 Astri 用的饲养箱 dashboard 要能在手机上用，给 Cisco Live 参会者看的要好看 —— 同一个工具，三种完全不同的取舍。
- **「数据缺口」也是指标**：Paul 在饲养箱 dashboard 上专门放了 Influx 测试点，用来区分是传感器没数据还是 Node-RED 掉了 —— 监控系统本身也需要被监控。
- **边缘转发让老设备接入**：Garmin 那个案例的架构（无直连能力的设备 → 边缘节点 → 云端）是小规模 IoT 接入的通用解法，比给每个设备配网关更现实。
- **用 Grafana 解决专业问题时，往往需要先做一个可视化原语**：NERSC 的 Psychart 就是把湿空气状态图这种行业既有表达搬进 Grafana，而不是硬用折线图去凑。
