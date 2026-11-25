# 用 Grafana 做 IoT 监控：Eurac 如何观测阿尔卑斯山的气候变化

> 原文标题：IoT monitoring with Grafana: How Eurac observes climate change in the Alps
> 原文链接：https://grafana.com/blog/iot-monitoring-with-grafana-how-eurac-observes-climate-change-in-the-alps/
> 发布日期：2021-01-05

---

## 核心要点

- 意大利阿尔卑斯山的 Matsch/Mazia 研究站自 2014 年成为 LT(S)ER 长期生态研究站点，由 24 台自动微气候站组成，海拔跨度 1000 m 到 2700 m，每 15 分钟记录一次气象与生物物理变量。
- 站点靠太阳能电池板与蓄电池供电、走不稳定的移动网络、环境温度 -30 °C 到 +35 °C、积雪超过 3 m，还要承受动物、雪崩与风暴的冲击——Grafana dashboard 在这里是**关键的运维工具**，不是展示屏。
- 团队用 Grafana 做三件事：基础设施监控与维护、趋势与模式分析、对公众开放 dashboard。
- 站点沿海拔梯度分布，因此 Grafana 不仅能看时间变化，还能看空间趋势：把同一变量在所有站点上分组，就能近实时地对比雪高与植被高度。
- 数据被集成进 [data browser](https://browser.lter.eurac.edu/)，并以 [public dashboard](https://dashboard.alpenv.eurac.edu/d/pv9WwNWGk/homepage-public?orgId=1) 形式向公众与利益相关方开放。

## 导读

这是一篇来自 Eurac Research 的客座文章，回答的是「在极端环境里做长期生态监测，监控面板到底承担什么角色」。结论很直接：当传感器靠太阳能供电、网络时断时续、数据每 15 分钟才落地一次，Grafana 就从「可视化工具」变成了「知道野外那台机器还活着没有」的运维界面。读完你会看到一个真实的 IoT 数据链路如何用 InfluxDB + Grafana 搭起来，也会明白科学数据里「好数据、坏数据、丑数据」的区分为什么必须先画出来才能判断。

---

*本文中的工作由 [Eurac Research](http://www.eurac.edu/en/pages/default.aspx) 的多位同事共同完成。幕后是一支很棒的团队：Luca Cattani、Martin Palma、Norbert Andreatta、Alessandro Zandonai、Johannes Klotz、Georg Niedrist。*

## 数据是研究的基础

2014 年，位于意大利阿尔卑斯山的 Mazia（Matsch）研究站被正式接纳为 [Long Term Socio Ecological Research](http://lter.eurac.edu/en/) LT(S)ER 站点。这套监测基础设施由 [Eurac Research](http://www.eurac.edu/en/Pages/default.aspx) 与 [博尔扎诺大学](https://www.unibz.it/) 共同运营，由 24 台自动微气候站组成，分布在从海拔 1000 m 到 2700 m 的山地生态系统中，每 15 分钟记录若干气象与生物物理变量。主要目标是积累知识基础、刻画这一阿尔卑斯生态系统的趋势与时空动态，并在长期尺度上研究气候与土地利用的变化。

*原文配图：研究站 Matsch/Mazia（意大利南蒂罗尔）海拔 2700 m 的最高监测站。*

## Grafana 是怎么用起来的

Eurac Research 团队把 Grafana 用在好几个不同目的上。除了基础设施监控与维护，我们还把 Grafana 当作数据分析工具来识别趋势和模式，并把 dashboard 公开分享出去，让我们的数据更容易被访问。

## 好数据、坏数据、丑数据

我们按照「数据优先」的原则建立了这套监测网络，尽管我们的数据流一点也不像典型的 IoT。事实上，为了在某些相当不寻常的条件下稳定、规律地把数据喂进后端的 InfluxDB，团队不得不做了一些「特技动作」。我们说的是：靠太阳能（蓄电池加光伏板）运行的传感器和数据记录器；偏远阿尔卑斯山谷里不稳定的移动电话网络；-30 °C 到 +35 °C 的温度；超过 3 m 的积雪；以及时不时狠狠来一下的动物、雪崩和风暴。（这就是我们说的「特技动作」。）在这类条件下，我们的 Grafana dashboard 就成了关键的维护工具——监控基础设施，让团队能快速响应告警和问题。

我们采集到的经验数据本身无所谓好坏丑。做研究我们要的是好数据；做维护，我们需要快速把坏数据画出来。丑数据不一定带负面含义，它可能只是把意外摆到你面前——比如一个土壤温度传感器在半夜记录到温度峰值，原因是有一头奶牛选错了地方当厕所。是的，这件事 Grafana 也能帮上忙。

*原文配图（好数据）：Grafana 帮助在不同传感器、不同时间尺度之间探索模式。图中用 [plotly](/grafana/plugins/natel-plotly-panel?pg=iot-monitoring-with-grafana-how-eurac-observes-climate-change-in-the-alps&plcmt=in-text) 插件展示了土壤含水量与土壤水势之间的关系（即所谓的水分保持曲线）。*

下图是这个监测系统的数据链路：

{{< figure src="/images/posts/grafana/569-iot-monitoring-with-grafana-how-eurac-observes-climate-change-in-the-alps/01-dataflow.svg" caption="Eurac 的监测链路：24 台太阳能供电的微气候站每 15 分钟采一次样，经不稳定移动网络回传，写入后端 InfluxDB，再由 Grafana 同时承担运维监控、趋势分析与公众展示三种用途。" >}}

> 💡 **译注**：这条链路上真正决定成败的不是 Grafana，而是「数据能不能按时到」。传感器靠太阳能供电意味着冬季日照不足时会掉电，移动网络不稳定意味着回传会积压甚至丢包，而 15 分钟的采样间隔意味着一次掉线要等好几个周期才能在面板上看出异常。正因如此，团队才把 dashboard 当成维护工具来用：不是看「科学结论」，而是看哪台站的最后一个数据点停在几小时前——这类指标（last sample age、station heartbeat）在科研 IoT 里往往比任何气象变量都被更频繁地查看。

## 一张 dashboard 胜过一千张照片

和照片相比，图表有一种独特能力：展示随时间的变化。但在我们这套具体部署里，自动微气候站在空间上沿 1000 m 到 2700 m 的海拔梯度分布，因此我们还能刻画空间趋势与模式。一张图已经很有力，而把多张图组合成动态 dashboard，就形成了一条叙事线索——山脉连同其中相互关联的生物物理过程，仿佛在和我们对话。

借助 Grafana，我们做了多个 dashboard 来探索各传感器之间的趋势与模式。我们还设计了专题 dashboard 来探索空间与海拔梯度上的模式。在 Grafana 里，把某一个被所有监测站测量的变量分组这件事看起来毫不费力，这让我们能以接近实时的方式探索积雪高度、植被高度等变量的时空数据（仅举几例）。

*原文配图（专题 dashboard）：展示从 1000 m 到 2700 m 不同位置的雪高（以及融雪后的植被高度）。*

## 对外传播：公众参与这道难题

我们致力于公开分享监测活动，既是为了证明公共资金用得其所，也是为了把公众和利益相关方拉进数据驱动的研究里。我们把 dashboard 集成进了我们的 [data browser](https://browser.lter.eurac.edu/)，借助它漂亮的设计和易用的特性，Grafana 帮我们做出了有吸引力的 [public dashboard](https://dashboard.alpenv.eurac.edu/d/pv9WwNWGk/homepage-public?orgId=1)，用户可以在这条美丽的[登山山谷](https://eng.bergsteigerdoerfer.org/58-1-About-the-village.html)里，探索分布在各处的监测站的多项气象变量。

---

## 总结

- **面板的用途决定了该放什么指标**：科研场景要的是数据质量线索（最后一笔数据多久前到的、传感器是否掉电），而不是好看的折线。
- **海拔梯度是一维的「空间维度」**：24 个站点沿 1000–2700 m 排开，把同一变量在所有站点上分组，就等于免费获得了一张空间分布图。
- **极端环境把运维压力转移到了数据链路**：太阳能、移动网络、积雪与动物，这些都不是 Grafana 能解决的问题，但它们是 dashboard 上首先必须被看见的问题。
- **「丑数据」值得保留**：半夜的土壤温度尖峰可能是奶牛造成的，这类异常若不画出来就会被当成传感器故障处理掉，反而丢掉一条真实观测。
- 一句话：在 Eurac 这套系统里，Grafana 同时是运维控制台、分析工作台和公众科普窗口，三者的需求并不相同，但共用同一份 InfluxDB 数据。
