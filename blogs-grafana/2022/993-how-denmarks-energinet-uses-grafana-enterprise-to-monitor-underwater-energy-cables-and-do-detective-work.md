# 丹麦 Energinet 如何用 Grafana Enterprise 监控海底电力电缆，顺便做「侦探工作」

> 原文标题：How Denmark’s Energinet uses Grafana Enterprise to monitor underwater energy cables — and do detective work
> 原文链接：https://grafana.com/blog/how-denmarks-energinet-uses-grafana-enterprise-to-monitor-underwater-energy-cables-and-do-detective-work/
> 发布日期：2022-08-20

---

## 核心要点

- 丹麦国有能源企业 Energinet 自 2022 年初起用 Grafana Enterprise 统一监控，把原本散落在 Excel 里的数据集中到 **一个** 平台。
- 看板聚合了约 **10 到 15 个** 数据源，覆盖高压开关设备的漏油等关键指标。
- 早期靠 Excel 做「看板」，版本管理与共享被形容为「不可能」「一场噩梦」；换成 Grafana 后有了实时流式刷新和更短的查询耗时。
- geomap 面板叠加电缆走向与保护区，告警触发后可定位肇事船舶位置、与历史数据交叉比对。
- 靠这套流程已经抓到多起拖锚船与渔船损坏电缆，责任方被判赔偿，金额可达数百万。
- 用户数从上线时约 **30 人** 增长到约 **120 人**，覆盖资产运维、系统运行和自动化部门，预期会到 250–300 人。

## 导读

一条穿过丹麦周边海域的电力电缆被过路船只撞坏时，它会「发出声音」吗？会——那是 Energinet 办公室里 Grafana 告警的提示音。这篇是客户案例：一家负责北海、波罗的海和斯卡格拉克海峡高压变电站与电缆的丹麦公共企业，如何把运维监控和事后追责放进同一套看板。读完之后你能拿到的不是配置步骤，而是「监控系统除了看曲线还能干什么」的一个具体样本：当指标变成证据，可观测性的价值半径会超出 SRE 的日常。

这条链路从场站数据出发，最终落到一次索赔：

![Energinet 的监控链路：10–15 个数据源的指标汇入 Grafana Enterprise，告警把工程师叫到现场，再用 geomap 与历史数据交叉比对完成溯源。](/images/posts/grafana/993-how-denmarks-energinet-uses-grafana-enterprise-to-monitor-underwater-energy-cables-and-do-detective-work/01-flow.svg)

如果一条穿过丹麦周边海域的电力电缆被过路船只撞坏，它会发出声音吗？

会……那是 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 告警在 [Energinet](https://energinet.dk/) 办公室里响起的提示音。Energinet 是一家独立的公共企业，归丹麦气候、能源与公用事业部所有。

这家公司维护着穿越北海、波罗的海以及斯卡格拉克海峡（丹麦、瑞典、挪威之间的海峡）的高压变电站与电缆。对 Energinet 的资产应急（Asset Preparedness）团队来说，持续掌握数据、确保一切正常运行至关重要——既要能察觉问题，也要知道问题的成因。毕竟，只要有一套系统停摆，公司的收入也会随之减少。Energinet 资产应急部门的电气工程师 Henrik Roland Hansen 说：「我们对保护自己的资产、以及在有人损坏电缆时提供证据，有着很强的诉求。」

Hansen 所在的团队负责管理和修复系统中的故障，并尽量缩短停电时间。自 2022 年初以来，帮助他们做到这一点的是一个监控工具：[Grafana Enterprise](https://grafana.com/products/enterprise/?pg=how-denmarks-energinet-uses-grafana-enterprise-to-monitor-underwater-energy-cables-and-do-detective-work&plcmt=in-text)。

能够按公司的具体需求搭建告警和定制化的监控方案，「让我们离自己的设备更近了」，他说。

## 仪表盘与侦探工作

在用上 Grafana 之前，Hansen 的团队用 Excel 收集数据，但他们的「仪表盘」并不是活的文档，因此实施版本变更、在团队成员之间共享，「不可能」，而且是「一场噩梦」。

相比之下，Grafana 对每个人都容易上手，支持实时流式刷新，还缩短了查询耗时。

在 Grafana 仪表盘里，Energinet 监控来自约 10 到 15 个不同数据源的数据，并针对高压开关设备漏油这类特殊指标接收告警。「这件事的威力在于，现在运维、资产状态评估和风险管理所需的全部数据都在一个集中管理的平台上，而不是几百个地方。」Hansen 说。

告警能力让 Hansen 的团队能在问题演变成大故障之前就发现它。「我们发现过油缆的泄漏，因为我们在 Grafana 里看到一个油罐的液位在快速下降。」他回忆道。

Grafana 的 [geomap](https://grafana.com/docs/grafana/latest/visualizations/geomap/?pg=how-denmarks-energinet-uses-grafana-enterprise-to-monitor-underwater-energy-cables-and-do-detective-work&plcmt=in-text) 面板是他在这套仪表盘上最喜欢的功能之一。「我把它做成了显示电缆和保护区的地图。」他说。当 Energinet 收到电缆故障告警后，Hansen 的团队就开始他们的侦探工作。通过分析他们在 Grafana 里监控的数据，他们可以判断故障是由内部原因造成的，还是——比如——某艘船的锚或渔具撞上了电缆。

团队能精确定位船舶的位置，并与该位置的历史数据交叉比对。这些年来，他们已经抓到好几艘拖锚船和渔船撞击、损坏电缆。责任方被判定负有责任，必须赔偿损失，金额可能高达数百万。

> 💡 **译注**：这里真正起作用的是「指标 + 空间维度 + 历史留存」三者的叠加。单纯一条「油罐液位下降」的告警只能告诉你设备坏了；要把一次损坏变成可索赔的证据链，需要把告警时刻、船舶 AIS 位置、电缆保护区几何范围和历史轨迹对上时间轴。这也是为什么作者强调 geomap 面板和「集中管理」——如果数据散在几百个 Excel 里，事后回溯时连「当时液位是多少」都说不清，更谈不上举证。监控系统在这里承担的其实是审计与取证的职责，而不只是发现故障。

## 展望

Energinet 刚上 Grafana 时，大约有 30 人在用。目前公司约有 120 名用户，分布在资产运维、系统运行和自动化部门。Hansen 预计这个数字会增长到 250 或 300。

他唯一不愿想象的是那样一个未来：没有 Grafana，又回到电子表格：「我和同事们会哭的。」

*想进一步了解 Energinet 如何使用 Grafana Enterprise，请阅读他们的* *[完整成功案例](https://grafana.com/success/energinet/?pg=blog&plcmt=body-txt)**。*

---

## 总结

- **替换的是「活文档」这件事**：Excel 的问题不是不会画图，而是版本无法并行、无法实时刷新、无法共享；Grafana 的收益首先来自协作方式，其次才是可视化能力。
- **收敛数据源本身就是能力**：从「几百个地方」收到一个平台，意味着排障时不必先花时间找数据在哪，告警才有意义。
- **告警前置了故障发现**：油罐液位快速下降这类指标，比「停电了」早得多，留给团队处置的窗口更长。
- **geomap 让指标带上空间语义**：电缆保护区叠加船舶位置后，监控系统同时成了取证工具，这是纯时序看板做不到的。
- **推广靠口碑与自助**：30 人 → 120 人 → 预期 300 人，没有集中式推行，说明易用性本身就是采纳率的驱动力。
- **适用边界**：这是客户案例，不含架构细节与配置；想复现要先确认自己的数据源能否统一接入，以及历史数据的留存周期是否够做回溯。
