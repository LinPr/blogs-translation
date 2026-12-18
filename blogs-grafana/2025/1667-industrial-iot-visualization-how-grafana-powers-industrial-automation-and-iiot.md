# 工业 IoT 可视化：Grafana 如何驱动工业自动化与 IIoT

> 原文标题：Industrial IoT visualization: How Grafana powers industrial automation and IIoT
> 原文链接：https://grafana.com/blog/industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot/
> 发布日期：2025-01-28

---


## 核心要点

- “客户对这套方案非常满意，它让我们的内部团队和客户都能确保设施 100% 正常运行
- “它每小时扫描约 10,000 件商品的条码、拍照，然后用 3D 扫描仪测量尺寸
- 对仓库智能平台提供商 Dexory 来说，可扩展性是它决定使用 Grafana Cloud 的重要因素
- 从实时资产监控到观测智能机器人，Grafana 已成为工业自动化与 IIoT 领域的首选可视化工具
- 景的一些主要原因、他们获得的收益，以及为什么制造业与工业自动化领域的组织越来越多地用 Grafana 为终端用户提供数据可视化、告警与报表能力

## 导读

从实时资产监控到观测智能机器人，Grafana 已成为工业自动化与 IIoT 领域的首选可视化工具。（全文分 1 个小节展开。）

---

“用 Grafana 构建的 Dashboard 展示了制造企业各层的数据：从董事会一直到车间现场，”United Manufacturing Hub（UMH）的开发者关系负责人 Denis Gontcharov 与联合创始人兼 CTO Jeremy Theocharis 在一篇近期[博客文章](https://grafana.com/blog/2024/07/01/industrial-iot-visualization-why-united-manufacturing-hub-chose-grafana-to-power-its-iiot-platform/?pg=industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot&plcmt=in-text)中写道。UMH 是一家把 Grafana 作为其开源 IT/OT 集成平台一部分的初创公司。“当 CEO 观察公司高层财务 KPI 时，机器操作员可以密切关注关键参数。”

本文探讨企业选择 Grafana 用于 IIoT 场景的一些主要原因、他们获得的收益，以及为什么制造业与工业自动化领域的组织越来越多地用 Grafana 为终端用户提供数据可视化、告警与报表能力。

## 为什么工业自动化与 IIoT 选择 Grafana

### 实时数据的集中视图

为多样化的数据集提供集中视图一直是 Grafana 的核心特性。但对 IIoT 与制造业垂直领域的企业来说，这一特性尤其宝贵——这些领域的数据来自各种各样的系统、机器与传感器。

“鉴于 Grafana 在数据集成上采用 single-pane-of-glass 的思路，可视化来自不同来源的数据非常方便：无需先在后端存储或某些厂商的数据库里合并数据，”UMH 的 Gontcharov 与 Theocharis 写道。“你可以在数据所在之处把它统一起来。”

Grafana 是 UMH 开源 [IT/OT 集成平台](https://www.umh.app/)的核心组件。该系统从各种来源（例如[可编程逻辑控制器（PLC）](https://en.wikipedia.org/wiki/Programmable_logic_controller)）提取数据，然后把数据汇聚到一个称为 *[Unified Namespace](https://learn.umh.app/lesson/chapter-2-the-rise-of-the-unified-namespace/)* 的中央集成点。该框架使用 [MQTT](https://mqtt.org/) 与 [Kafka](https://kafka.apache.org/) 来保证健壮的数据处理。

> 💡 **译注**：Unified Namespace（统一命名空间）是对 ISA-95 分层金字塔的反转：过去数据要逐层从 PLC 经 SCADA、MES 汇总到 ERP，跨层取数必须点对点集成；UNS 让所有设备把数据发布到同一棵 MQTT/Kafka 主题树，任何消费方按主题订阅即可。正因如此，Grafana 才能「在数据所在之处」直接可视化，而不必先把数据搬进某个厂商的数据库。

在这个 Unified Namespace 内，时间序列数据被系统地组织与存储。Grafana 与 [TimescaleDB](https://timescale.com/) 一起，构成了这套开源方案的重要部分，帮助用户可视化来自制造设备与 IIoT 设备的时间序列数据。

![](https://grafana.com/media/blog/2025/01/iiot/iiot-umh.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

“Grafana 擅长为重要的过程指标与 KPI（例如温度、流速与整体设备效率）制作漂亮的实时可视化，”Gontcharov 与 Theocharis 解释道。“这样操作员就能快速检查并诊断生产过程。”

下图示意 UMH 平台从 PLC 到 Grafana 的数据路径：

```
  ┌──────────┐   ┌──────────┐   ┌──────────────────┐   ┌────────────┐
  │  PLC /   │   │  MQTT /  │   │ Unified Namespace│   │            │
  │  sensor  │──▶│  Kafka   │──▶│  (topic 树 +     │──▶│  Grafana   │
  │          │   │          │   │   TimescaleDB)   │   │ Dashboard  │
  └──────────┘   └──────────┘   └──────────────────┘   └────────────┘
       车间层         传输层            集成/存储层           展示层
```

数据从车间层的 PLC 出发，经 MQTT/Kafka 进入 Unified Namespace，最终在 Grafana 中形成面向操作员与管理者两类受众的 Dashboard。

### 为终端用户提供开箱即用的可视化、告警等能力

越来越多的公司借助 Grafana 为自己的商业应用与服务提供支撑，面向工业自动化与 IIoT 市场。

这些公司通过 [OEM 合作](https://grafana.com/partnerships/oem-partners/?pg=industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot&plcmt=in-text)与 Grafana Labs 合作，通常会把 Grafana 嵌入、白标或随自己的产品一起分发，从而直接向终端用户提供数据可视化、告警与报表能力。

例如，在转型木材加工领域处于领先地位的 Comact，就把 Grafana 白标并分发作 [OPER8](https://www.comact.com/en/digital-technologies/oper8/) 的监控界面——OPER8 是他们的 IIoT 解决方案，为客户提供生产与资产健康度的实时可见性。

“我们把 Grafana OEM 选为我们 IIoT 产品之上的可视化层，是因为我们对实时数据可视化、告警与 RBAC 有明确要求，”Comact 数字技术副总裁 David Gauthier 说。“客户对这套方案非常满意，它让我们的内部团队和客户都能确保设施 100% 正常运行。”

与此同时，Canon 的 Global BPO 业务部门借助 Grafana [为客户提供服务](https://cbps.canon.com/)，其中也包括制造业客户。

“Grafana 让我们对客户环境有了更多洞察，并能把这些洞察直接分享给客户，使我们得以提供更全面的服务，”Canon Business Services 的系统管理工程师 Roy Wong 说。

还有工业自动化领域的全球领导者 Siemens，它把 Grafana 嵌入 [Dashboard Designer](https://www.youtube.com/watch?v=diB1u3F7OH0)——这是其 [Insights Hub IIoT](https://plm.sw.siemens.com/en-US/insights-hub/) 平台的可视化组件。该应用让工业制造商可以创建 Dashboard，监控从整体设备效率（OEE）到单个设备能耗的一切。

![](https://grafana.com/media/blog/2025/01/iiot/iiot-siemens.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

*有意与 Grafana Labs 建立 OEM 合作？请联系你的 Grafana Labs 客户团队获取支持。*

### 规模化可观测性

IIoT 设备可能产生海量数据。因此，要有效采集与分析这些数据，你需要一个能够扩展的可观测性平台。

对仓库智能平台提供商 Dexory 来说，可扩展性是它决定使用 Grafana Cloud 的重要因素。Dexory 部署自主机器人车队，帮助全球一些最大的物流提供商与制造商监控仓库运营与商品库存。

“我们安装好这台机器人，然后每天夜里它会自行在你的仓库里巡视，盘点仓库中以及货架上存放的所有物品，”Dexory 软件副总裁 Matt MacLeod 在 [ObservabilityCON on the Road 伦敦站](https://grafana.com/events/observabilitycon-on-the-road/2024/london/dexory-observability-at-scale-for-autonomous-robots/?pg=videos&plcmt=ondemand)上解释道。“它每小时扫描约 10,000 件商品的条码、拍照，然后用 3D 扫描仪测量尺寸。”

为了确保这些机器人保持最佳状态，并为制造商提供优化运营所需的洞察与数据，Dexory 也需要自己的可观测性方案。

“没有可观测性，这支机器人车队就像一个黑盒，”MacLeod 说。

该公司最初在 2019 年用 [TICK stack](https://www.influxdata.com/blog/introduction-to-influxdatas-influxdb-and-tick-stack/)——Telegraf、InfluxDB、Chronograf 与 Kapacitor——构建了一套指标系统，用于车队状态通知，例如连接丢失或意外断电。虽然这套方案起初运行良好，但由于可靠性要求以及必须自行维护系统，扩展成了难题。

于是 Dexory 转向了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot&plcmt=in-text)。

![](https://grafana.com/media/blog/2025/01/iiot/iiot-dexory.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

“你的数据量增长会超出你的想象，因此具备应对这种扩展的工具非常重要，”MacLeod 说，并补充道：“回到我们为什么使用 Grafana Cloud，这是关键原因之一：它确实是那种能让我们快速扩展的东西。”

### 易用性

企业选择 Grafana 用于 IIoT 场景的另一个常见原因是易用性。

“一旦数据在 Grafana 中可用，创建漂亮的可视化就很容易，”Gontcharov 与 Theocharis 写道。

事实上，多年来制造业与 IIoT 领域的许多公司——包括 [Varland Plating](https://grafana.com/blog/2022/10/18/industrial-iot-monitoring-with-grafana-inside-varland-platings-observability-stack/?pg=industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot&plcmt=in-text) 与 [American Metal Processing](https://grafana.com/blog/2021/06/29/how-grafana-cloud-drives-manufacturing-plant-efficiency-at-american-metal-processing/?pg=industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot&plcmt=in-text)——都把低门槛与简化的数据采集列为采用 Grafana 的最重要因素之一。

Grafana 周围[庞大的开源社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot&plcmt=in-text)也是新用户可以借力的强大资源。

“公开知识的可得性让经验不足的用户也能轻松找到帮助并快速上手，”Gontcharov 与 Theocharis 解释道。“这意味着制造商不会卡在某些冷门的边缘情况上。”

*想进一步了解如何在 IIoT 场景中使用 Grafana，请查看[这些博客文章](https://grafana.com/tags/iot/?pg=industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot&plcmt=in-text)与[案例研究](https://grafana.com/success/?industry=iot&language=en&pg=industrial-iot-visualization-how-grafana-powers-industrial-automation-and-iiot&plcmt=in-text)*。

---

## 总结

**关键结论**

- “客户对这套方案非常满意，它让我们的内部团队和客户都能确保设施 100% 正常运行
- “它每小时扫描约 10,000 件商品的条码、拍照，然后用 3D 扫描仪测量尺寸
- 对仓库智能平台提供商 Dexory 来说，可扩展性是它决定使用 Grafana Cloud 的重要因素

**行文脉络**

- 为什么工业自动化与 IIoT 选择 Grafana

*（本段由正文结构与核心要点自动整理。）*
