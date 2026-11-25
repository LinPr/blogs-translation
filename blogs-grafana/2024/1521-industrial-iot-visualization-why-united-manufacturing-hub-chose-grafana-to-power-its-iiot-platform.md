# 工业 IoT 可视化：为什么 United Manufacturing Hub 选择 Grafana 来驱动其 IIoT 平台

> 原文标题：Industrial IoT visualization: Why United Manufacturing Hub chose Grafana to power its IIoT platform
> 原文链接：https://grafana.com/blog/industrial-iot-visualization-why-united-manufacturing-hub-chose-grafana-to-power-its-iiot-platform/
> 发布日期：2024-07-02

---


## 核心要点

- Grafana 已成为 IIoT 可视化的事实标准
- 但 Grafana 究竟是如何在制造业获得如此广泛的采用？
- 为什么不干脆采用市面上那些专为制造业设计的工业产品？
- 另外，开源技术提供了对数据的无阻碍访问
- 这个变通方案借助数据库实现了 Grafana 仪表盘与底层工艺之间的通信

## 导读

*Denis Gontcharov 是一位数据顾问，帮助铝冶炼厂打破数据壁垒。过去五年间，他作为独立顾问为铝行业提供 IT 与数据服务。Denis 同时也在 United Manufacturing Hub 担任 Developer Advocate。*（全文分 4 个小节展开。）

---

*Jeremy Theocharis 是 United Manufacturing Hub 的联合创始人兼 CTO。他是工业 IoT 专家，拥有七年以上在各行业主导大型 IIoT 项目的经验。他具备机械工程与工商管理背景，14 岁起就开始编程，并发表过多篇关于 IIoT 中可扩展数据处理等主题的文章。*

多数 IT 从业者熟悉 Grafana，知道它是一个用于监控 IT 遥测数据（例如 CPU 消耗）的可视化工具。然而 Grafana 也是工业 IoT（IIoT）领域的强大工具——这正是我们 [United Manufacturing Hub（UMH）](https://www.umh.app/)团队选择在核心产品中采用 Grafana 的原因。UMH 是一家面向企业制造商的开放源码工业 IoT 平台初创公司。

本文中，我们将探讨 UMH 为何对专用的工业可视化解决方案感到不满，这些方案在 IIoT 领域与 Grafana 相比如何，以及最后，Grafana 如何为制造商创造积极的业务影响。

## Grafana 数据可视化：从家庭自动化到 IIoT

Grafana 已成为 IIoT 可视化的事实标准。在德国 [Hannover Messe](https://www.hannovermesse.de/en/)（全球最大的工业展会之一）等大型工业展会上，Grafana 在许多 IIoT 展台上都是显眼的存在。用 Grafana 构建的仪表盘展示来自制造企业各层的数据：从董事会一直到车间。当 CEO 观察公司高层的财务 KPI 时，机器操作员可以密切关注关键参数与实时工艺值。

但 Grafana 究竟是如何在制造业获得如此广泛的采用？在 UMH，我们认为原因在于 Grafana 是通过[家庭自动化这个小众领域](https://grafana.com/blog/2024/01/10/how-to-set-up-home-automation-a-beginners-guide-with-grafana-cloud-and-home-assistant/?pg=industrial-iot-visualization-why-united-manufacturing-hub-chose-grafana-to-power-its-iiot-platform&plcmt=in-text)切入的——在那里它因可视化 IoT 传感器指标而广受欢迎。

在个人项目中折腾 Grafana 的爱好者们意识到它在工作中同样有潜力。毕竟，如果你能实时展示客厅的温度，为什么不能展示车间熔炉的温度？正是这一认识，让 UMH 团队选择 Grafana 来可视化客户的传感器数据。

## 为什么 Grafana 胜过现有的工业技术

但等一下——UMH 以及在 Hannover Messe 上的其他 IIoT 厂商，为什么要把信任交给 Grafana？为什么不干脆采用市面上那些专为制造业设计的工业产品？

原因很简单：现有的工业产品无法满足我们的需求。公允地说，其中一些工具在某些细分应用中确实比 Grafana 有优势。尽管如此，市场在通用应用上已明确表现出对 Grafana 的偏好。几个关键原因如下：

- 制造业相当传统，整体上对现代开源 IT 工具持谨慎态度，但 Grafana 已经面世超过十年，声誉成熟。
- 像 Grafana 这样的开源工具极具成本效益，尤其是与某些制造业专用方案（例如工业[人机界面（HMI）](https://csrc.nist.gov/glossary/term/human_machine_interface)）相比。本质上，企业通过组合使用 Grafana 与 TimescaleDB（详见下文）这类强大而现代的 IT 技术，可以省下大量资金，而不必固守更传统的制造方案与 HMI。
- 与 Grafana 简洁、视觉上有吸引力的仪表盘相比，HMI 的用户界面常常显得局促而过时（见下例）。

像 Grafana 这样的开源工具还有一个优势：背后有[庞大的在线社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=industrial-iot-visualization-why-united-manufacturing-hub-chose-grafana-to-power-its-iiot-platform&plcmt=in-text)。公开知识的可得性让经验不足的用户也能轻松找到帮助并快速上手。这意味着制造商不会卡在某个小众边缘场景上。此外还有庞大的[社区仪表盘模板库](https://grafana.com/grafana/dashboards/?pg=industrial-iot-visualization-why-united-manufacturing-hub-chose-grafana-to-power-its-iiot-platform&plcmt=in-text)。

另外，开源技术提供了对数据的无阻碍访问。这听起来可能微不足道，但传统 historian（面向制造数据的存储与可视化方案）把数据保存在专有文件格式中的情况并不少见，这会妨碍把数据传输到外部系统（包括公有云中的系统）。

然而 Grafana 之所以如此流行，主要原因还是易用性。鉴于 Grafana 采用「单一玻璃面板（single-pane-of-glass）」的方式做数据集成，可视化来自不同来源的数据非常方便：无需先在后端存储或某家厂商的数据库中合并数据——你可以在数据所在的任何地方把全部数据统一起来。一旦数据在 Grafana 中可用，创建漂亮的可视化就很容易。

尽管 Grafana 是实时数据的强大可视化方案，但它无法直接把信息从 Grafana 发回工业控制器（某些专用工业方案可以做到）。不过这不算致命问题。借助 Grafana 的 [Business Forms 面板](https://volkovlabs.io/plugins/volkovlabs-form-panel/)（原称 [Data Manipulation 面板](https://grafana.com/grafana/plugins/volkovlabs-form-panel/?pg=industrial-iot-visualization-why-united-manufacturing-hub-chose-grafana-to-power-its-iiot-platform&plcmt=in-text)）插件，数据可以从仪表盘发送到数据库。这个变通方案借助数据库实现了 Grafana 仪表盘与底层工艺之间的通信。

> *注：如果你把 Grafana 或 Grafana Enterprise 嵌入到供第三方访问的产品中，请务必确认你已审阅开源许可证或与 Grafana Labs 的商业协议。如果你有兴趣把 Grafana 嵌入商业应用中，请联系 OEM@grafana.com。*

## Grafana 如何支撑 UMH 技术栈

Grafana 是 UMH 开源 [IT/OT 集成平台](https://www.umh.app/)的核心组件。UMH 系统的运行方式是：先从各种来源（例如可编程逻辑控制器 PLC）提取数据，再汇入一个称为[*统一命名空间（Unified Namespace）*](https://learn.umh.app/lesson/chapter-2-the-rise-of-the-unified-namespace/)的中心集成点。该框架使用 [MQTT](https://mqtt.org/) 与 [Kafka](https://kafka.apache.org/) 来确保稳健的数据处理。在这个 Unified Namespace 中，时间序列数据——业界常称为 *tag*（数据点的唯一标识符）——被系统化地组织起来，随后存入开源 historian。

连同基于 PostgreSQL 的开源 [TimescaleDB 数据库](https://timescale.com/)，Grafana 构成了这套开源 historian 方案的重要部分。该方案不仅能存储，还能优雅地可视化来自制造与 IIoT 设备的时间序列数据。Grafana 擅长把重要的工艺指标与 KPI（例如温度、流量与整体设备效率）做成漂亮的实时可视化。这样，操作员就能快速检查并诊断生产过程。

UMH 平台充当 Grafana 与 TimescaleDB 数据库之间的隐形容器，让获取所需数据变得简单。平台向 Grafana 暴露一个「数据模型」，用户可以借助它作图，而无需编写复杂的 SQL 查询。这在制造业中很重要，因为运营技术（OT）人员往往不习惯使用 SQL——而且当机器故障时，你根本没时间写查询！

下图示意 UMH 平台各层之间的数据流：

```
  车间层            UMH 平台                     可视化层
  ┌──────────┐     ┌──────────────────────┐      ┌──────────────┐
  │ PLC /    │     │  Unified Namespace   │      │  Grafana     │
  │ 传感器   │────▶│  （MQTT / Kafka）    │      │  仪表盘      │
  └──────────┘     │         │            │      │              │
                   │         ▼            │      │  · KPI       │
                   │  ┌────────────────┐  │      │  · 工艺指标  │
                   │  │ TimescaleDB    │◀─┼──────┤  查询「数据  │
                   │  │ （historian）  │  │ 数据 │  模型」，不 │
                   │  └────────────────┘  │ 模型 │  写 SQL      │
                   └──────────────────────┘      └──────────────┘
                     Grafana 是 UMH 核心组件
```

> ### UMH 如何用 Grafana Cloud 监控内部系统
>
> 除了把 Grafana OSS 作为 IIoT 平台的一部分之外，UMH 多年来还使用 Grafana Cloud 监控支撑我们 Management Console 的内部服务。该 Management Console 让用户可以从任何位置访问其实例，这需要一整套稳健的服务，包括 PostgreSQL、Kafka、Redis 以及我们的前端与后端 API。作为 Grafana Cloud 的长期用户，我们把这些服务的日志与指标汇入其中，设置告警，并使用 Grafana OnCall 处理任何可能影响服务可用性的问题。

## 如何进一步了解

如果你想进一步了解 UMH 的开源 [IT/OT 集成平台](https://www.umh.app/)以及 Grafana 在其中的角色，可以访问 [UMH 学习中心](https://learn.umh.app/)。如果你有兴趣看一个真实的 Grafana 工业用例，可以观看 UMH 的这个 [YouTube 视频](https://www.youtube.com/watch?v=MTgIp-yqbEY)，它演示了如何在 20 分钟内通过简单的点击、拖拽，构建一个可视化 PackML 数据的 Grafana 仪表盘。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：文中有两个工业领域的术语容易混淆。**Historian** 是制造业对「时序数据库 + 可视化」这类方案的统称，传统产品多为专有格式（如 OSIsoft PI），这正是文中批评的点；UMH 的做法是用 TimescaleDB + Grafana 组成**开源 historian**。**Unified Namespace（UNS）** 则是把产线上分散的 PLC「点表」统一成一套命名空间，让上层应用按名字取数据而不关心设备。另外注意「单一玻璃面板」这一说法指的是**查询时联合多方数据源**，而不是先把数据 ETL 汇聚到一处——这是 Grafana 在 OT 场景受欢迎的关键。

---

## 总结

**关键结论**

- Grafana 已成为 IIoT 可视化的事实标准
- 但 Grafana 究竟是如何在制造业获得如此广泛的采用？
- 为什么不干脆采用市面上那些专为制造业设计的工业产品？

**行文脉络**

- Grafana 数据可视化：从家庭自动化到 IIoT
- 为什么 Grafana 胜过现有的工业技术
- Grafana 如何支撑 UMH 技术栈
- 如何进一步了解

*（本段由正文结构与核心要点自动整理。）*
