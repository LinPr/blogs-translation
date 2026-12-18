# Grafana meetup 回顾：SLO 技巧、Agrology 的 IoT 监控方案与宽时间序列格式

> 原文标题：Grafana meetup recap: SLO tips, Agrology’s IoT monitoring setup, and wide time series format
> 原文链接：https://grafana.com/blog/grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format/
> 发布日期：2021-08-19

---

## 核心要点

- Grafana Labs 在 2021 年 8 月办了首场 East Coast Virtual Meetup，正式启动 Grafana Meetup Program，形式是「用户社区 + Grafana Labs 团队的短演讲 + 分组讨论」。
- Agrology 用低成本 IoT 传感器网络为农场、葡萄园、果园做气候预测，整套后端是 AWS Lambda 的 100% serverless 架构，靠 AWS CloudWatch 数据源监控。
- Agrology 的「Data Comparator」仪表盘用两个并排 graph panel 加模板变量，实现跨传感器、跨站点的同类指标对比。
- Jacob Plicque III 的 SLO 分享给出的核心问题是「多可靠才算够可靠」，答案来自 SLO 目标与 error budget，而不是拍脑袋定 SLA。
- Stephanie Closson 讲清了 v7.5 引入的 wide time series 格式：multi-frame 按序列拆分，wide 按公共时间戳分组，升级后旧面板做 transformation 出问题就出在这里。
- 活动本身是社区运营信号：疫情期间线下停摆一年多后，Grafana 把 meetup 全面搬到线上。

## 导读

这篇是 Grafana 首场东海岸线上 meetup 的回顾，回答了「Grafana 社区活动长什么样、讲了什么」这个问题。三场分享分别覆盖 IoT 农业监控的真实落地、SLO/SLI 的方法论、以及 Grafana 内部数据格式从 multi-frame 到 wide 的迁移坑。对读者的实际价值在后两场：一场给出「SLO 目标怎么定」的思考框架，一场直接对应升级 Grafana 后旧面板图表画不出来、transformation 失效的排查路径。读完你能判断自己该用 wide 还是 multi-frame，也能理解 SLO 落地为什么首先是组织问题而不是工具问题。

---

上周在 Grafana Labs，我们用一场 East Coast Virtual Meetup 启动了新的 Grafana Meetup Program。把社区聚到一起办这个系列活动的第一场非常有趣，但走到这一步其实是一段不短的旅程。

作为一家社区驱动的公司，一年多没有任何线下活动，对我们这些 Grafanista 来说挺难熬的。我去年在 COVID-19 疫情刚开始时加入 Grafana Labs，当时就已经有启动全球 meetup 项目的雄心勃勃的计划了。但疫情带来了大量不确定性，我们只能先把最初的发布搁置，同时想清楚活动方案的未来形态。

在 2020 年 10 月办了 [Grafana ObservabilityCON](https://grafana.com/about/events/observabilitycon/2020/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text)、又在今年 6 月办了第二届纯线上的 [GrafanaCONline](https://grafana.com/about/events/grafanacon/2021/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text) 之后，我们看明白了一件事：如果想在 2021 年于两场大会之外再组织任何社区 meetup，也只能在线上办。在出色的 Grafana Labs 同事和可爱的社区帮助下，这个月我们终于让 meetup 的齿轮转了起来，第一场面向美国东部和加拿大时区。这场办得很成功，后面还会有很多场。

每场 meetup 都包含来自用户社区和 Grafana Labs 成员的「一口大小」演讲，之后是参会者自选主题的分组讨论。毕竟 meetup 的重点就是 *meet*（见面）。我们希望创造机会（哪怕是线上的），让 Grafana 社区的成员彼此连接、分享自己在做什么、学到了什么。

如果你想在未来的 Grafana Meetup 上演讲，别忘了填这份[演讲嘉宾申请表](https://grafana-labs.typeform.com/to/VG7Zhmqp)，写下你的议题想法。

如果你错过了上周的活动，下面是我们 2021 年 8 月 Grafana East Coast Virtual Meetup 的回顾，附各场演讲视频。

## Agrology 如何用 Grafana、机器学习和 IoT 帮农民应对气候变化

***演讲幻灯片在[这里](https://docs.google.com/presentation/d/1DfXL0ZjGCEe06Xa1cHamzyYKkaAWM9HmpfnOfBelq4Y/edit?usp=sharing)*** ***。***

[Agrology](https://www.agrology.ag/) 是一家总部位于华盛顿特区的农业科技创业公司，通过一套价格亲民的传感器 IoT 平台，帮助农场、葡萄园和果园应对气候变化、最大化作物产量。Agrology 的 COO Emma Sagan 开场介绍了他们的 Grower 软件订阅服务：从客户农场安装的传感器采集数据，再用机器学习给出预测性建议，告诉客户在农场的哪个区域、在什么时间该用多少水、肥料、杀虫剂/杀菌剂和生物刺激素。由于很多农场（尤其是美国西部的）正在承受气候变化的影响，Emma 分享了 Agrology 移动 App 目前如何给客户提供及时建议：干旱时什么时候该调整灌溉计划，以及 App 里的告警如何帮他们抢在野火这一持续威胁之前行动。

随后 Agrology 的 CTO Tyler Locke 深入讲了支撑整个平台的硬件传感器网络的开发过程。这套网络针对三个目标做了优化：价格可负担、能效、以及在各种环境条件下都能撑住。Tyler 讲解了平台的高层架构，以及传感器网络如何连接到软件应用面向客户的前端视图。在 Q&A 环节，Emma 和 Tyler 分享了团队在硬件侧克服的一些独特挑战：COVID 导致的芯片短缺，以及苏伊士运河堵塞造成的供应链中断。

在浏览完软硬件组件之后，云咨询公司 Vigra 的创始人 James Ranson 深入展示了他为 Agrology 团队构建的 Grafana 仪表盘，用于监控客户现场 Agrology 传感器采集的数据。James 提到，由于 Agrology 拿到了美国国家科学基金会（NSF）的资助，这些 Grafana 仪表盘让他们能把传感器和训练数据的报告发回 NSF。这轮令人印象深刻的仪表盘浏览中，一个亮点是「Data Comparator」：并排两个 graph panel，配合 Grafana 模板[变量](https://grafana.com/docs/grafana/latest/variables/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text)生成下拉菜单，让 Agrology 团队可以跨同一站点的不同传感器、或不同站点的传感器，对比不同指标（比如气压、湿度）的数据。

除了通过传感器网络监控客户现场，Agrology 也用 Grafana 仪表盘盯自己的后端基础设施：他们的 AWS Lambda 是 100% serverless 架构，通过 [AWS CloudWatch 数据源](https://grafana.com/docs/grafana/latest/datasources/cloudwatch/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text)接入。James 最后分享了团队排期中的几个 Grafana 相关项目，比如把[机器学习](https://grafana.com/go/grafanaconline/2021/machine-learning/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text)输出自动灌进 Grafana，以及从自建 Grafana 迁到托管服务以降低运维负担。

## SLO、SLI，以及去哪里找它们

Agrology 的分享之后，Grafana Labs 高级云集成工程师 Jacob Plicque III 对 Service-Level Objective（SLO）和 Service-Level Indicator（SLI）做了一次很棒的入门讲解。他谈到在负责可靠性的各团队之间推行激励机制时需要考虑的文化因素，以及把这类工作的取舍与其他工程投入讲清楚有多重要。接着他深入讲了创建 [SLO 目标和 error budget](https://grafana.com/blog/2021/07/23/how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text) 的过程如何回答那个所有面向客户的服务等级协议（SLA）都依赖的难题：「多可靠才算够可靠？」随后 Jacob 演示了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text) 团队如何用 synthetic monitoring 为可用性指标引入一种「外部视角」。在 Q&A 环节，我们聊了规模扩张过程中出现的「成长烦恼」、它们对 SLI 和 SLO 的影响，以及在团队和公司成长时 SLO 应该在什么时候、以什么方式演进。

## WTF！迁移到 Grafana 的宽时间序列格式

Grafana Labs 企业版团队的软件工程师 Stephanie Closson 用一场短演讲收尾，讲的是 Grafana [v7.5](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v7-5/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text) 引入的 wide time series 格式。Grafana 支持多种数据源，每种都有自己的数据模型。自 v7.0 起，Grafana 会把各数据源的查询结果统一收敛到一种叫 [data frame](https://grafana.com/docs/grafana/latest/developers/plugins/data-frames/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text) 的数据结构里，方便在 panel 中做可视化。

这场分享中，Stephanie 解释了 data frame 目前用到的两种格式：multi-frame time series 和 wide time series。multi-frame 格式按每条独立序列拆成单独的 data frame，而 wide time series 格式按公共时间戳对 data frame 分组。

> 💡 **译注**：这个区别之所以会变成「升级后图表画不出来」的故障，是因为它决定了**一行数据到底代表什么**。multi-frame 里每个 frame 只有一列数值加一列时间，时间戳允许各不相同；wide 里一行是一个时间戳、多列是多个序列，要求所有序列在同一时间戳上对齐。旧的 panel 插件和 transformation 是按 multi-frame 的假设写的，一旦数据源改为返回 wide 格式，取值逻辑就会错位——所以排查时先看 frame 的形状，比看查询语句更快。

如果你在升级 Grafana 到较新版本后，发现旧版 panel 可视化用 data transformation 出问题，可以看上面视频里 Stephanie 的演示，里面有排查技巧：什么时候该用 wide time series，什么时候该用 multi-frame。

*我们目前正在筹备今年晚些时候的西海岸线上 meetup！想了解后续的 meetup、webinar 和 demo，请查看 Grafana Labs 的[活动日历](https://grafana.com/about/events/?pg=grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format&plcmt=in-text)。*

---

## 总结

- **三场分享，三种可迁移的经验**：IoT 农业场景说明 Grafana 能同时覆盖业务侧（传感器数据、作物建议）和基础设施侧（Lambda、CloudWatch）；SLO 分享说明可靠性目标要先解决组织共识；wide time series 分享说明格式变更会直接打断存量 panel。
- **SLO 的落点不是数字，而是取舍**：Jacob 的提问顺序值得借鉴——先问「多可靠才够」，再用 error budget 把「够」量化成可执行的额度，最后才轮到用 synthetic monitoring 之类的手段补上外部视角。
- **wide vs multi-frame 的判断依据是数据形状**：需要多条序列共享时间轴、需要行列式取值时选 wide；每条序列时间戳独立、要逐条处理时选 multi-frame。升级 Grafana 后 transformation 失效，先怀疑 frame 形状而不是查询。
- **容易踩的坑**：把数据源升级当成纯版本升级，忽略了 panel 对 data frame 形状的隐式依赖；以及只监控客户侧现场、忘了把自己后端的 serverless 组件一起纳入监控。
- 一句话概括：meetup 的这三场分享，分别对应「监控什么」「监控到什么程度」「监控数据以什么形状流动」三个层次的问题。
