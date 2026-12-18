# 用 Grafana 从工业 IoT 数据里挖出更多洞察

> 原文标题：Get better insights from industrial IoT data with Grafana
> 原文链接：https://grafana.com/blog/industrial-iot-monitoring-with-grafana-inside-varland-platings-observability-stack/
> 发布日期：2022-10-19

---

## 核心要点

- Varland Plating 是 1946 年成立的**电镀**工厂，要求每单 3–5 天交付，必须全程追踪温度、pH、电流等工艺指标。
- 原有 Opto22 PLC 能控制工艺，但**数据可视化能力有限**；迁移后采用 **Telegraf + InfluxDB + Grafana（TIG）** 栈。
- 开源版 Grafana 计算开销极小，**10 分钟内就能跑起来**，作者称「大约一小时就被震撼到」、「几乎没有入门门槛」。
- Grafana 侧提供 histogram、state timeline、彩色折线、table 等可视化，并用 query options 做聚合与更大时间范围的对比。
- 结论：Grafana 以**极低预算**满足了小公司的可视化需求，把「能控制工艺」升级为「能基于数据做业务决策」。

## 导读

这是一篇客户案例：一家辛辛那提的电镀车间如何把老旧的、几乎不提供观测能力的 Opto22 系统，换成 Telegraf + InfluxDB + Grafana 的三件套。文章的价值不在技术细节——TIG 栈本身并不新鲜——而在于它给出了一个「小预算、非互联网行业、真金白银的产线」为何选 Grafana 的判断过程：入门成本、可视化表达力、以及把数据从工艺控制层搬到决策层之后发生的事情。读完后你会更清楚：当数据源已经存在、缺的只是最后一段展示与聚合时，该从哪里下手。

---

[Varland Plating](https://varland.com/) 从 1946 年起就在做[电镀](https://en.wikipedia.org/wiki/Electroplating)生意。在俄亥俄州辛辛那提的工业加工车间里，他们对钢、黄铜和铜制零件做复杂的电化学处理，产品从耐腐蚀建材到装饰性金属件都有。

Varland 团队的目标是每单在 3 到 5 天内交付。要在这个服务水平上保证质量，他们必须追踪并可视化电镀工艺每一步的指标——温度、pH 值、电流大小等等。他们的 Opto22 可编程逻辑控制器（PLC）足以驱动实际的电镀流程，但数据可视化能力非常有限，这拖住了 Varland 做出更好的、数据驱动的业务决策。

在最近一次 GrafanaCONline 演讲「[用 Grafana 可视化实现工业 IoT 监控现代化](https://grafana.com/go/grafanaconline/2022/varland-plating-modernizes-industrial-iot-visualization-use-case/?pg=blog&plcmt=body-txt)」中，Varland Plating 技术副总裁 Toby Varland 分享了这家工业电镀车间如何为工业 IoT 监控需求迁移到 Telegraf-InfluxDB-Grafana（TIG）栈。他还谈到，他们如何以 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 作为主要可视化平台，彻底改变了分析和可视化车间里每一个数据点的能力。

## 「Grafana 几乎没有什么入门门槛」

在 Varland 遗留的 Opto22 系统里，只有一款软件负责管理来自房间大小级别机器的数据采集、记录与可视化——这些机器运行着变量众多的复杂工艺。由于那款软件并不是为监控而设计的，要产出有限的遥测数据就得做大量配置。

通过搭建 TIG 栈（Telegraf 负责数据采集、InfluxDB 负责存储、Grafana 负责把数据语境化并展示），Varland 造出了一套自动化程度高得多的系统，可视化体验也更好、更可定制。Varland 选择 Grafana 的部分原因就是它太容易上手了。

「这东西几乎没有什么入门门槛，」Varland 说。他还补充道，[开源版 Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 只需要很少的算力，10 分钟内就能跑起来。最妙的是，他马上就看到了价值。「我大概用了一个小时就被震撼到了，」Varland 说，「几乎没有什么东西挡在你开始使用的前面。」

## 用高影响力的 Grafana dashboard 优化自动化

在新的架构里，一切都针对运行在相互独立、各司其职的组件上做了优化。整套设计支持多个远程客户端同时连接，而最重要的是，他们可以用 Grafana 做任何需要的可视化。

「你能想到的图，大概都能找到现成的。就算没有，也有一大堆教你如何自己搭的资源，」Varland 说。借助 Grafana，团队可以做出使用 [histogram](https://grafana.com/blog/2020/06/23/how-to-visualize-prometheus-histograms-in-grafana/?pg=blog&plcmt=body-txt)、折线图和[表格](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt)的可视化，把关键指标一次性展示出来。Varland 用到的形式从 [state timeline](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/state-timeline/?pg=blog&plcmt=body-txt) 到[带颜色标记的折线图](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=blog&plcmt=body-txt#color-options)都有，用来可视化关键统计量并在全公司范围内共享指标。

> 💡 **译注**：这里值得注意的不是「Grafana 支持很多图表类型」，而是为什么工业场景会同时需要 state timeline 和折线图。电镀槽的运行状态是**离散的状态机**（升温、浸泡、断电、异常），用折线图画出来读者根本分不清「稳住了」和「卡住了」；而温度、pH、电流是**连续量**，必须看趋势和超限。TIG 栈的分工也对应同一个逻辑：Telegraf 采集、InfluxDB 存时序、Grafana 负责把同一批数据按不同语义（状态 vs 数值）分别渲染——这正是「把数据语境化」的实际含义。

Varland 现在还能更稳健地聚合和分析数据。Grafana 提供[查询选项](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/?pg=blog&plcmt=body-txt)和各类定制能力，让团队能做出最贴合自己数据的可视化；他们也可以查看覆盖大得多的时间范围的数据，从而得到更好的洞察。

总的来说，从遗留方案迁移到以 Grafana 为主要可视化平台的 TIG 栈，改变了 Varland Plating 监控数据、并用数据做出更好业务决策的方式。「Grafana 对我这家公司来说真是天赐之物，」Varland 说，「我们是家小公司，这类事情上没有无限预算。Grafana 真的满足了我们的需求。」

*[观看完整演讲](https://grafana.com/go/grafanaconline/2022/varland-plating-modernizes-industrial-iot-visualization-use-case/?pg=blog&plcmt=body-txt)，可以看到更多 Varland Plating 的工业 IoT 监控 dashboard，并听他们讲如何用模板（templates）和变量（variables）快速生成可视化。我们 [GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt) 的全部场次现在都可以点播。*

---

## 总结

- **问题不在采集，在呈现**：Opto22 能跑工艺但几乎不提供观测能力，瓶颈是「看得见」而不是「采得到」。
- **TIG 的选型逻辑**：Telegraf 采集、InfluxDB 存时序、Grafana 展示——三段各管一件事，替换任意一段不影响其他两段。
- **入门成本是决定性因素**：开源版 Grafana 算力需求极低、10 分钟起步，这对没有专职平台团队的小公司比功能清单更有说服力。
- **状态与数值要分开画**：工艺状态用 state timeline，连续量用折线图 / histogram，混着画会丢失语义。
- 一句话：当数据已经在库里、缺的只是最后一段展示与聚合时，迁移到 Grafana 的投入产出比往往高于继续改造遗留软件。
