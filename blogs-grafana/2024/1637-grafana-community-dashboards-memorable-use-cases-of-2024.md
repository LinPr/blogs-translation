# Grafana 社区 dashboard：2024 年令人难忘的用例

> 原文标题：Grafana community dashboards: Memorable use cases of 2024
> 原文链接：https://grafana.com/blog/grafana-community-dashboards-memorable-use-cases-of-2024/
> 发布日期：2024-12-10

---


## 核心要点

- 「路况可能从 25 分钟变成一小时，在这个区间里浮动
- 他们有超过 6,000 个 dashboard、近 1,500 名活跃用户
- GrafanaCON 2024 的亮点之一，是公布了当年 Golden Grot Awards 的入围者
- 2024 年 1 月 19 日，日本成为第五个把航天器送上月球的国家
- 两人做这个项目做得不亦乐乎，并在 GrafanaCON 2024 的分享中聊到了它

## 导读

每年我们都积累到更多证据，说明 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 的用法无穷无尽。要监控钢合金中的缺陷？没问题。想记录鸟鸣？它也能干这个。我们很喜欢发现世界各地社区成员出于职业需要或个人兴趣，用 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt) 做出的创意玩法。下面回顾我们在 2024 年见到的一些最有用、最新颖、最出人意料（监控孩子做家务！）的项目。（全文分 4 个小节展开。）

---

## 获奖作品

[GrafanaCON 2024](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt) 的亮点之一，是公布了当年 [Golden Grot Awards](https://grafana.com/events/grafanacon/2024/golden-grot-awards/?pg=blog&plcmt=body-txt) 的入围者。这项年度赛事分「个人」和「专业」两个类别评选最佳 dashboard，大奖得主可获得前往阿姆斯特丹参会的机会。

### [为早晨通勤做准备](https://grafana.com/blog/2024/05/31/monitoring-your-morning-commute-with-grafana-the-story-of-a-golden-grot-awards-winner/?pg=blog&plcmt=body-txt)

在个人 dashboard 类别中，获奖者是常驻亚特兰大的 SRE Ruben Fernandez。他用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 和 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)，出于一个非常实用、也很有共鸣的理由：为通勤做准备。「路况可能从 25 分钟变成一小时，在这个区间里浮动。于是我就在想，每天早上我需要查什么？天气怎么样？路况怎么样？我的通勤要多久？」他说。

他通过 API 和 GTFS 实时数据流，从 [weather.gov](https://www.weather.gov/) 和[亚特兰大大都会交通局](https://www.itsmarta.com/)拉数据，又从 Google Maps 和 Bing Maps 取驾车时长与路况信息，然后就能看着自己的 [dashboard](https://cuponesruben.grafana.net/public-dashboards/bc2d84c6d80e4acf9e826a32c4620351?orgId=1&refresh=5s) 决定何时出门去办公室、该开车、坐火车还是坐公交。「把所有信息放在一处，我就能更容易看清自己该做什么。」

### [识别钢合金中的缺陷](https://grafana.com/blog/2024/05/24/how-to-monitor-steel-alloys-with-grafana-the-story-of-a-golden-grot-awards-winner/?pg=blog&plcmt=body-txt)

在当年 Golden Grot Awards 的专业 dashboard 类别中，获奖者是 [Theia Scientific](https://www.theiascientific.com/) 联合创始人兼总裁 Christopher Field。他与哥哥、核科学家 Kevin 一起创业。Christopher 说，他们的目标是从根本上改变科学家和工程师的工作流——这些人通过观察图像，来监控面向下一代核裂变反应堆与聚变能的钢合金因辐照而产生的缺陷增长。

他们构建的软件帮助研究者把房间大小的电子显微镜图像流式送入时序数据库和机器学习模型，从而即时识别缺陷。Christopher 说，有了 Grafana dashboard，「他们可以在材料还在运行时就完成这项分析并判断它是不是好材料。以前，要等上一年半到两年才能有这个发现。」

## 家庭项目

把 Grafana dashboard 用于工作的社区成员，常常会被启发去做一些用在家里、用来监控东西——以及人——的 dashboard。今年我们介绍过的创意项目中，有[让 YouTube 粉丝看到喜欢的创作者何时发布新内容](https://grafana.com/blog/2024/04/12/how-to-monitor-your-favorite-youtube-channels-in-grafana/?pg=blog&plcmt=body-txt)的，也有[帮旅行者跟踪汇率](https://grafana.com/blog/2024/07/11/observing-exchange-rates-how-to-keep-tabs-on-currencies-during-the-summer-travel-season/?pg=blog&plcmt=body-txt)的。说到旅行，我们还重点介绍过一个用来[用 Grafana Cloud 从任何地方监控家庭 VPN](https://grafana.com/blog/2024/02/23/how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud/?pg=blog&plcmt=body-txt) 的 dashboard。

### [用 dashboard 育儿](https://grafana.com/blog/2024/04/01/how-to-monitor-your-kids-chores-an-introduction-to-grafana-powered-parenting/?pg=grafana-community-dashboards-memorable-use-cases-of-2024&plcmt=in-text)

没错，Grafana 驱动的育儿如今成真了——至少对 Grafana Labs 高级解决方案工程师、两个孩子的父亲 Brian LeBlanc 来说是这样（他去年分享过[监控自家游泳池水位](https://grafana.com/blog/2023/08/14/how-to-monitor-pool-water-levels-from-anywhere-with-grafana/?pg=blog&plcmt=body-txt)的 dashboard）。他的目标是利用 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 跟踪儿子们有没有打扫房间，如果没做就自动通知他们。

在[一篇博客](https://grafana.com/blog/2024/04/01/how-to-monitor-your-kids-chores-an-introduction-to-grafana-powered-parenting/?pg=grafana-community-dashboards-memorable-use-cases-of-2024&plcmt=in-text)中，LeBlanc 拆解了他所谓的 Roboparenting 方案。它涉及带动态元素的 Slack 消息（回调一个用 Python 写的自定义 endpoint）、一个 MySQL 数据库、一个用 Python 写的 Prometheus 自定义 exporter、[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，以及 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)——后者包含 [Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=blog&plcmt=body-txt) 和 [Grafana Incident](https://grafana.com/docs/grafana-cloud/alerting-and-irm/incident/?pg=blog&plcmt=body-txt)。最重要的是，它还需要孩子们的积极参与（他们挺投入的）。现在 LeBlanc 有了一个 dashboard，可以快速可视化当前房间状态、要求达到的房间状态，以及房间合规状态。

「我们还处在推广初期，正在摸索最好的告警方式与时机，确保每个人每天早上都响应，」他在四月写道。「谁知道呢——等我们达成一个双方都能接受的服务等级协议（SLA）后，我说不定还会搞点绩效惩罚或奖励 😉。」

### [把智能家居设备集中可视化](https://grafana.com/blog/2024/01/10/how-to-set-up-home-automation-a-beginners-guide-with-grafana-cloud-and-home-assistant/?pg=grafana-community-dashboards-memorable-use-cases-of-2024&plcmt=in-text)

早在加入 Grafana Labs 之前，首席解决方案工程师 Navish Bahl 就已经见过在 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) dashboard 里可视化整套家庭自动化的可能性。成为 Granfanista 之后，他决定自己动手。「我在家庭自动化方面从零基础学到了中等熟练度，并配上了相应的 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)，」他写道。他的项目依赖 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)、[Home Assistant](https://www.home-assistant.io/)（一个免费开源的家庭自动化软件）、一台 Raspberry Pi、Wi-Fi 路由器、若干智能插座与智能开关、一个 Ecobee 温控器、一套 Ring 安防系统、一台 HP 打印机和一台 MacBook。

在[这篇可作为新手入门指南的博客](https://grafana.com/blog/2024/01/10/how-to-set-up-home-automation-a-beginners-guide-with-grafana-cloud-and-home-assistant/?pg=grafana-community-dashboards-memorable-use-cases-of-2024&plcmt=in-text)里，他把整套搭建过程走了一遍，包括如何让 Home Assistant 服务器通过集成把可访问的数据做成 Prometheus 指标，以及如何配置 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt)，让你在系统出问题后片刻就能得知。最终，Bahl 能在一处同时观察客厅温度、湿度、有人/无人状态、HVAC 风扇状态，以及家里的安防系统。

### [识别鸟鸣](https://grafana.com/blog/2024/07/12/obirdability-how-to-build-an-observability-system-for-bird-songs/?pg=blog&plcmt=body-txt)

曾好奇窗外啾啾叫的是什么鸟吗？Grafana Labs 高级软件工程师 Ivana Huckova 和资深软件工程师 Sven Großmann 也好奇，于是他们把好奇心变成了一个面向鸟鸣的可观测性系统——也就是 obirdability。在[一篇博客](https://grafana.com/blog/2024/07/12/obirdability-how-to-build-an-observability-system-for-bird-songs/?pg=blog&plcmt=body-txt)中，他们演示了如何用一支廉价麦克风、一台 Raspberry Pi 4，加上 BirdNET（一个 AI 驱动的鸟声识别框架）、[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 和 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 等开源工具来监控和分析鸟叫。他们还配置了告警，这样一旦检测到喜欢的鸟种就能知道。

两人做这个项目做得不亦乐乎，并在 [GrafanaCON 2024 的分享](https://www.youtube.com/watch?v=mInRa1salmY)中聊到了它。同好们可以直接复用他们创建的两个 [dashboard 模板](https://grafana.com/grafana/dashboards/21232-obirdability-bird-song-monitoring/?pg=blog&plcmt=body-txt)（包括下面这个）来复刻他们的成果。

## 环游世界——甚至更远

Grafana dashboard 可以翻译成多种语言，但无论你说什么语言，每个人都能欣赏 dashboard 里柱状图、热力图、geomap 或直方图的美感。

今年我们在博客上重点介绍过的全球用户之一，是德国创业公司 United Manufacturing Hub，他们[选择 Grafana 来支撑其 IIoT 平台](https://grafana.com/blog/2024/07/01/industrial-iot-visualization-why-united-manufacturing-hub-chose-grafana-to-power-its-iiot-platform/?pg=blog&plcmt=body-txt)。同时，[GrafanaCon 2024](https://grafana.com/events/grafanacon/2024/?pg=blog&plcmt=body-txt) 上的客户演讲包括：总部位于苏黎世的食品科技公司 Planted，[把 Grafana 作为所有生产数据的单一玻璃窗](https://grafana.com/events/grafanacon/2024/planted-food-tech-utilizes-grafana-as-single-pane-of-glass/?pg=blog&plcmt=body-txt)；位于法瑞边境的欧洲核子研究组织（CERN），[用 Grafana 和 Mimir 监控世界最大的计算网格](https://grafana.com/events/grafanacon/2024/cern-monitors-largest-computing-grid-with-grafana-and-mimir/?pg=blog&plcmt=body-txt)；以及荷兰国家图书馆，他们[用 Grafana 做可视化](https://grafana.com/events/grafanacon/2024/data-management-and-monitoring-at-national-library-of-the-netherlands/?pg=blog&plcmt=body-txt)、用 [Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 管指标、用 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 管日志，以便深入洞察其数字版图。

### [实时监控登月](https://grafana.com/blog/2024/08/01/how-japans-space-agency-used-grafana-to-monitor-its-first-moon-landing-in-real-time/?pg=blog&plcmt=body-txt)（日本）

2024 年 1 月 19 日，日本成为第五个把航天器送上月球的国家。日本航天局 JAXA 的研究人员和工程师用 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt) 实时监控了整个操作，跟踪其 [SLIM（Smart Lander for Investigating Moon）](https://global.jaxa.jp/projects/sas/slim/)航天器的各子系统（例如供电与导航），以及针对发射、运行、巡航三个主要阶段的独立 dashboard。JAXA 的关键目标之一是让 SLIM 完成世界首次「精准」月面着陆——在距预定目标 100 米以内触地。在该机构的众多创新 dashboard 中，下面这个的右侧有一个 panel，让控制室里的 JAXA 团队能观察 SLIM 接近并着陆月面的过程。

JAXA 宇宙科学研究所（ISAS）副高级研究员 Satoshi Nakahira 在 [GrafanaCON 2024 的演讲](https://grafana.com/events/grafanacon/2024/grafana-used-to-monitor-japan-slim-moon-lander/?pg=grafana-community-dashboards-memorable-use-cases-of-2024&plcmt=in-text)中分享了该机构可观测性系统和登月 dashboard 的细节。他坦言，Grafana「在我们的任务中发挥了重要作用」。

### [帮助制造商可视化传感器数据](https://grafana.com/blog/2024/09/13/how-to-visualize-vehicle-can-bus-data-with-the-amazon-athena-data-source-for-grafana/?pg=blog&plcmt=body-txt)（丹麦）

[控制器局域网（CAN）总线](https://www.csselectronics.com/pages/can-bus-hardware-products)是一种在车辆和机械内部传输传感器数据的协议，包括[卡车](https://www.csselectronics.com/pages/j1939-data-logger-wifi-telematics-fleet-management)、[汽车](https://www.csselectronics.com/pages/obd2-data-logger-sd-memory-convert)、[船舶](https://www.csselectronics.com/pages/marine-telematics-boat-data)和[机器人](https://www.csselectronics.com/pages/canopen-data-logger)。丹麦公司 CSS Electronics 面向终端用户制造专业级、易上手的 [CAN 总线数据记录器](https://www.csselectronics.com/pages/can-bus-hardware-products)，其用户包括汽车与工业制造商（OEM）的工程师，他们出于研发、诊断或[预测性维护](https://www.csselectronics.com/pages/predictive-maintenance-can-bus-iot)的需要，要监控现场资产。「我们的用户中有很大一部分也通过 Grafana dashboard 可视化他们的数据，」CSS Electronics 共同所有者兼销售与市场负责人 Martin Falch 说。

在[一篇博客](https://grafana.com/blog/2024/09/13/how-to-visualize-vehicle-can-bus-data-with-the-amazon-athena-data-source-for-grafana/?pg=blog&plcmt=body-txt)中，Falch 说明了为什么面向 Grafana 的 [Amazon Athena 数据源](https://grafana.com/grafana/plugins/grafana-athena-datasource/?pg=grafana-community-dashboards-memorable-use-cases-of-2024&plcmt=in-text)对其用户而言是可视化与分析 CAN 总线数据的一种高性价比且快速的方式。他还分享了公司的[公开 Grafana-Athena dashboard playground](https://grafana.csselectronics.stellarhosted.com/d/obd2-gps-car/obd2-gps-car)，任何人都可以去看看它到底长什么样。

### [用信息赋能内部用户](https://grafana.com/blog/2024/08/09/empowering-every-user-how-schwarz-it-harnesses-grafana-enterprise-for-their-diverse-observability-needs/?pg=blog&plcmt=body-txt)（德国）

当 Schwarz IT 的团队——德国跨国零售集团 Schwarz Group 的内部 IT 服务提供方——想向内部客户（既有技术员工也有非技术员工）传递信息时，他们的首选工具就是 Grafana。它这么好用的一个原因是什么？灵活性。「因为你可以用 Grafana 做太多不同的事，我们把它当作一切的可视化层，」Schwarz IT 的监控专家 Felix Spitzer 在[一次采访](https://grafana.com/blog/2024/08/09/empowering-every-user-how-schwarz-it-harnesses-grafana-enterprise-for-their-diverse-observability-needs/?pg=blog&plcmt=body-txt)中说。

如今，[Grafana Enterprise](https://grafana.com/products/enterprise/?pg=grafana-community-dashboards-memorable-use-cases-of-2024&plcmt=in-text) 已被 Schwarz IT 内部 100 多个组织使用。他们有超过 6,000 个 dashboard、近 1,500 名活跃用户。用例因国家而异，取决于不同零售门店需要监控什么。例如，网站团队用 Grafana 总览 JavaScript 错误，另一个团队用 Grafana 跟踪订单、检查 Lidl 食品零售的资源与仓库。还有一个 Grafana dashboard 用于总览德国 Kaufland 门店的 IoT 设备、库存和不间断电源（UPS）（见下图）。

## 野外发现

虽然客户和其他社区成员经常主动联系我们，想在会议演讲或博客里分享他们的 Grafana dashboard，但有时我们是通过其他博客、新闻报道和社交媒体帖子的提及才发现用户的。我们知道 [Hootsuite](https://medium.com/hootsuite-engineering/performance-regression-in-a-react-app-investigation-and-remediation-strategies-24d9cbe6fdb3)、[Cloudflare](https://blog.cloudflare.com/alerts-observability/) 等大牌科技公司都在用 Grafana，不过下面这三个个人项目在今年吸引了我们的注意。

### [意大利阿尔卑斯山的气候测量](https://www.nature.com/articles/s41597-024-03580-x)

七月，科学期刊 Nature 刊载了[一篇文章](https://www.nature.com/articles/s41597-024-03580-x)，作者是一支研究团队，他们多年来在意大利阿尔卑斯山沿海拔梯度布设的测量站收集高分辨率气候数据。这些已积累数年的数据，可以通过他们 [IT25 LT(S)ER Matsch|Mazia](http://lter.eurac.edu/en/) 监测网络的[网站](https://dashboard.alpenv.eurac.edu/d/pv9WwNWGk/homepage-public?orgId=1)供内部与公众访问。传感器采集气温、相对湿度、风速与阵风、降水等指标，每小时传输到文件服务器并存入时序数据库。作者写道，Grafana dashboard「让数据能通过图表快速可视化，也让人能分析数据中的趋势，多个测量值可以在同一个 panel 内关联起来」。

该网站收录了 20 多个 dashboard 的链接，例如[这个](https://dashboard.alpenv.eurac.edu/d/qIFuqeoGk/station-p2?orgId=1)：

### [跟踪一名糖尿病患儿的健康](https://www.linkedin.com/feed/update/urn:li:activity:7177334597356007426/)

荷兰科技高管 Erich Radstake 有一个患 1 型糖尿病的女儿。他在 LinkedIn 的一篇帖子中写道，她胰岛素泵的监控与跟踪软件可用性「糟糕透顶」，在她睡觉时漏掉了关键的低血糖事件。

Radstake 决定自己做工具，用 Grafana 加上「更高效地」使用 API 实现。他写道：「我的 dashboard 把所有关键数据整合进一个易读的总览。无论你用手机、电脑、电视还是平板，都能无缝跟踪血糖、胰岛素剂量和整体健康状况。诚然，作为一个纯技术人，我的设计功力可能比不上 UX 专家，但它已经远远领先于官方替代品。」

### [研究电磁炉的效率](https://switchedon.reneweconomy.com.au/content/how-much-power-and-energy-does-an-induction-cooktop-use-to-cook-chorizo-and-eggplant-pasta)

五月，关注能源效率的澳大利亚网站 SwitchedOn 刊载了一篇报道，讲述一个人试图回答这个问题：「用电磁炉做西班牙辣香肠茄子意面要用多少电和能量？」在这篇报道中，电动车与可再生能源爱好者 Tim Eden 讲述了他从燃气灶换到电磁炉的经历。「我想更好地理解电磁炉做一顿晚饭要用多少功率和能量，因为这能帮我估算将来装家用电池后的用电情况，」他说。

他用的是一套带用电监测的 Enphase 太阳能系统，以及他自己写的软件，把数据采集下来并用 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 和 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 存储。做完一盘「美味」的辣香肠茄子意面后，他就能在 dashboard 上观察这段时间家里的功率与用电量。

下图归纳了 2024 年这些社区用例的大致版图：

```
┌─────────────────────────────────────────────────────────────┐
│ 个人 / 家庭                                                 │
│   通勤准备 · 孩子家务 · 智能家居 · 鸟鸣识别 · 外汇汇率      │
├─────────────────────────────────────────────────────────────┤
│ 专业 / 工业                                                 │
│   钢合金缺陷（Theia）· CAN 总线（CSS Electronics）          │
│   Schwarz IT 6,000+ dashboard · United Manufacturing Hub    │
├─────────────────────────────────────────────────────────────┤
│ 科研 / 公共                                                 │
│   JAXA SLIM 登月 · CERN 计算网格 · 阿尔卑斯气候 · 荷兰国家  │
│   图书馆                                                    │
├─────────────────────────────────────────────────────────────┤
│ 民间「野外」发现                                            │
│   Nature 论文 · 糖尿病患儿 · 电磁炉能耗                     │
└─────────────────────────────────────────────────────────────┘
        共同点：任意数据源 → Prometheus/时序库 → Grafana 可视化
```

我们期待 2025 年出现的所有 dashboard 视觉盛宴！

> 💡 **译注**：这份清单里藏着一条有用的技术规律：几乎所有项目的链路都是「某个数据源 → Prometheus/时序库 → Grafana」。Ruben 的通勤数据来自 GTFS 与地图 API，BirdNET 的输出被转成指标，电磁炉的数据来自自己写的采集程序——它们都不原生是「监控数据」，但只要能转成带时间戳的数值序列，就能进 Prometheus，进而获得 Grafana 的告警、关联、注释（annotation）等能力。所以判断一个东西能不能用 Grafana 监控，问题不是「它是不是 IT 系统」，而是「它的状态能不能定期采样成一个数」。Brian LeBlanc 的育儿 dashboard 就是把「房间是否打扫」这个布尔状态采成了 0/1 指标，还顺手引入了 SLA 这个概念——这大概是这份清单里最有教育意义的玩笑。

*想和社区分享你的 Grafana 故事和 dashboard 吗？给我们写信：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- 「路况可能从 25 分钟变成一小时，在这个区间里浮动
- 他们有超过 6,000 个 dashboard、近 1,500 名活跃用户
- GrafanaCON 2024 的亮点之一，是公布了当年 Golden Grot Awards 的入围者

**行文脉络**

- 获奖作品
- 家庭项目
- 环游世界——甚至更远
- 野外发现

*（本段由正文结构与核心要点自动整理。）*
