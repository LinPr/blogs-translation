# Siemens Mobility 如何用 Grafana Enterprise 把列车推向未来

> 原文标题：How Siemens Mobility is moving its trains into the future with Grafana Enterprise
> 原文链接：https://grafana.com/blog/how-siemens-mobility-is-moving-its-trains-into-the-future-with-grafana-enterprise/
> 发布日期：2023-02-28

---

## 核心要点

- Siemens Mobility 把列车称作「带轮子的数据中心」，用 Grafana Enterprise 在 3 秒内把来自在用列车传感器的数百万个数据点聚合起来。
- 规模：在英国维护约 500 组列车单元、每年 6500 万客运英里，服务 Eurostar、Trans Pennine Express 等客户，并与 3000 多个合作伙伴协作。
- 起点是 2019 年前后与云方案伙伴 Periscube 的合作：先做可自助访问的 portal 与 workbench，把云基础设施的可观测原则平移到列车。
- 成果不只是新车：老旧列车也做了「数字化改造」，用 Klimmek 的话说是「把笨列车变聪明」。
- 目标形态是全自助体系——员工与客户在同一个平台上跨数字与业务域协作，而不只是几个专家看 dashboard。

## 导读

这是一篇客户案例：英国的列车运维方 Siemens Mobility 面对的是「车上产生高频复杂数据，而运营方必须据此快速决策」的现实问题。他们的解法是把云基础设施那套可观测性做法原样搬到列车上——传感器数据进 Grafana Enterprise，几秒内聚合成可查的视图，再交给性能经理、技术工程师和外部客户使用。文章不长，但把「为什么是 Grafana 而不是自建 BI」讲得比较实在：不是缺图表工具，而是缺一个能同时服务内部专家与外部客户的共享观察面。

---

对铁路乘客来说，列车不过是把自己从一处送到另一处的方式；但在 [Siemens Mobility](https://www.mobility.siemens.com/global/en/portfolio/rail/rolling-stock/locomotives.html)——一家致力于提供可持续、智能化运输的轨道交通公司——列车远不止于此。

Siemens Mobility 与 3000 多个合作伙伴共事，其客户包括 Eurostar 和 Trans Pennine Express。在英国，Siemens Mobility 维护着约 500 组列车单元，每年记录 6500 万客运英里。要维持这样的运营，它的车辆（列车车厢）以及公司提供的服务不仅要让客户（也就是运营商）可用，还得让乘客觉得可靠、高效。

帮助确保这一切发生的人之一，是 Siemens Mobility UK 数字开发与运营负责人 Martin Klimmek。他说，他团队的使命「是让我们掌握的车辆数据、维护数据、维护日志，以及轨旁监控设备的数据，对那些每天在帮我们交付这些车队的同事来说尽可能有说服力、尽可能强大——同时也要为外部客户创造机会。」

Siemens Mobility 把自己的列车视为「带轮子的数据中心」，因此这家公司对可观测性充满热情。这不仅是让老旧列车尽可能长时间保持更新与可运行的关键，也是打造未来高科技车辆的基础。

让 Klimmek 的可观测性团队走上正轨的工具，是 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt)。

借助 Grafana，Siemens Mobility 能在三秒内把来自在用列车传感器的数百万个数据点汇聚到一起。随后它可以拿这些信息帮客户识别潜在故障。（该公司在这方面的工作，正是 GrafanaCONline 2021 演讲「[用 Grafana 从 IoT 列车传感器数据中创造价值](https://grafana.com/go/grafanaconline/2021/train-sensor-data/?pg=blog&plcmt=in-text)」的主题，该演讲可点播观看。）

Grafana Enterprise 不仅很适合 Siemens Mobility 最高科技的车辆，还帮公司给老旧列车做了一次「数字化改造」——用 Klimmek 的话说，「把笨列车变聪明」。

## 起点

Siemens Mobility 转向 Grafana 时，正在设法解决几个高层面的问题。其中一个主要问题是：他们的列车会产生复杂、高频的数据，而他们需要一种方式，去帮助那些必须依据手上相关信息快速决策的客户。

大约在 2019 年，Klimmek 开始与来自 Periscube, Ltd 的数据平台工程师 Haluk Tutuk 合作，后者是 Siemens Mobility UK 的云解决方案伙伴。两人共同构想了一套可自助访问的 portal 与 workbench，既能自己用，也能分享出去，用来观测所有重要的列车传感器数据。Grafana 当时已经用于监控公司的云基础设施，但他们意识到它能做得更多。「没有理由说，让云基础设施变得可观测的那套原则，不能同样用在列车上。」Klimmek 说。

> 💡 **译注**：这里最值得留意的判断是「把云基础设施的可观测原则平移到物理资产」。列车传感器和云主机在数据形态上其实一致：都是高频时间序列加事件日志，都需要按资产维度聚合，也都需要区分「现在正常吗」与「历史上怎么样」。所以真正被复用的不是某个工具的具体用法，而是那套建模方式——把每个列车单元当成一个有标签（label）的时间序列源，按车型、线路、单元编号下钻就变成了标签过滤，Grafana 的原生能力可以直接吃下这套数据，不必为铁路单独写一套 BI。

## 平稳运行

借助 Grafana，Klimmek 的团队已经能实时从列车生成数据，用来优化维护排序——这项工作是为支持性能经理与技术工程师而设计的。

下面是几幅 dashboard 示例，展示了 Siemens Mobility 如何用 Grafana 观测数据（译注：原文此处附图，抓取时未保留）。

公司的专家可以深入挖掘列车单元产生的数据，找出现场响应与主动优化的机会。

针对具体系统的 dashboard 也让领域专家可以监控特定状况、集成分析输出并设置告警。

## 展望未来

随着这套基于 Grafana 的铁路可观测性方案上线，Siemens Mobility 的数字团队离他们的愿景更近了一步：建立一个完整的自助体系，让员工与客户能够在数字域与业务域之间协作、互动。

在 Klimmek 看来，使用 Grafana——并且能实时呈现当前物理服务的状态——为 Siemens Mobility 带来了「一种关于『可能性之艺术』的新视野」。

想进一步了解 Siemens Mobility 如何使用 Grafana，请阅读他们的[完整成功案例](https://grafana.com/success/siemens/?pg=blog&plcmt=body-txt)。

下图是这条数据链路的形态：

```
      列车车队（约 500 组）         数据平台（Periscube）            观察面
                       高频遥测                        查询
  ┌──────────────────┐          ┌──────────────────┐          ┌──────────────────┐
  │ 车载传感器       │          │ 数据平台         │          │ Grafana          │
  │ 牵引 / 制动 / 门 │────────▶│ 采集与聚合       │────────▶│ Enterprise       │
  │ HVAC / 轨旁监测  │          │ 百万点 3 秒内    │          │ dashboard        │
  └──────────────────┘          └──────────────────┘          └──────────────────┘
                                                                        │
                                              百万级数据点 3 秒内聚合
                                                                        ▼
                                                             ┌─────────────────────┐
                                                             │ 内部专家 / 性能经理 │
                                                             │ 外部客户 / 运营商   │
                                                             └─────────────────────┘
```

从图上可以看出这套系统的价值点不在存储，而在「同一个观察面同时服务内外两类读者」——内部专家用它排维护顺序，外部运营商用它识别潜在故障。

---

## 总结

- **「带轮子的数据中心」是个可用的建模类比**：列车单元被当成带标签的时间序列源，按车型、线路、单元编号下钻就是标签过滤，Grafana 原生能力直接可用。
- **迁移的是方法，不是工具**：2019 年前他们已经用 Grafana 监控云基础设施，把同一套原则挪到列车传感器上，才省掉了从零设计指标体系的成本。
- **性能指标要给到「决策者」而不只是「专家」**：案例里反复强调的是帮客户快速决策、帮性能经理排维护顺序，而不是做更花哨的图。
- **从可视化走到自助体系**：终态是全自助的 portal 与 workbench，让员工与客户在同一个平台上协作；dashboard 只是这条路径的第一站。
- **老设备同样受益**：这套方案不只服务于最新车型，老旧列车的「数字化改造」说明可观测性的投入回报与车龄无关，只与是否采得到数据有关。
