# 用 Hardware Sentry、Grafana 与 OpenTelemetry 降低数据中心碳排放

> 原文标题：Reducing data center carbon emissions with Hardware Sentry, Grafana, and OpenTelemetry
> 原文链接：https://grafana.com/blog/reducing-data-center-carbon-emissions-with-hardware-sentry-grafana-and-opentelemetry/
> 发布日期：2023-10-03

---


## 核心要点

- 最终结果是数据中心空调能耗降低 19%，相当于同比减少 7% 的二氧化碳排放
- 借助开放标准与 Grafana Labs 技术，他们开发了一套带 Grafana 看板的监控系统，更高效地监控用电量，进而安全地把消耗降低了 19%
- 关键在于「先看见、再调整」：没有可观测数据就无法确认更高温度是否安全，也就无法拿到 19% 的节能
- Sentry Software 只有 30 名员工，或许算家小公司，但他们在可持续性上的雄心事大
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

[Sentry Software](https://www.sentrysoftware.com/) 只有 30 名员工，或许算家小公司，但他们在可持续性上的雄心事大。作为 IT 监控软件 Hardware Sentry 的开发商，他们很大一部分业务依赖于维持数据中心的理想温度条件 —— 而这项运营正是公司整体碳足迹的来源之一。（全文分 3 个小节展开。）

---

最近，他们踏上了一段旅程：通过调节巴黎主数据中心的电力消耗来减少碳足迹。借助开放标准与 Grafana Labs 技术，他们开发了一套[带 Grafana 看板的监控系统](https://grafana.com/grafana/dashboards/17229-hardware-sentry-site/?pg=blog&plcmt=body-txt)，更高效地监控用电量，进而安全地把消耗降低了 19%。

在[近期 GrafanaCON 2023 的演讲](https://grafana.com/about/events/grafanacon/2023/session/grafana-opentelemetry-to-reduce-electricity-usage-at-sentry-software/?pg=blog&plcmt=body-txt)中，Sentry Software CEO Bertrand Martin 详细分享了公司怎么做到这一点，以及为什么对开源与开放标准的依赖成了关键差异。

%3Aquality(90)%2F&w=3840&q=75)

## 把目光投向可持续性

作为[科学碳目标倡议（SBTi）](https://sciencebasedtargets.org/)的参与方，Sentry Software 每年测量自身碳排放并设定减排目标。过去一年，Sentry Software 锁定了新目标：减少运营碳足迹。

「运营碳足迹是指运行实体设备所需能源或电力生产所造成的碳排放，」Martin 说。由于大部分员工远程办公，Sentry Software 碳排放的主要来源就是数据中心的运营开销。「许多数据中心供应商用智能插座、数据中心基础设施管理（DCMI）软件和 Excel 来跟踪与上报用电细节，」Martin 解释道。但这种传统做法成本高、难度大、维护痛苦。于是 Sentry Software 决定拥抱开源技术，用更聪明的方式监控用电。

## 基于开放标准构建能耗监控

Sentry Software 的开发者们做的第一件事，是把自有的监控工具 [Hardware Sentry](https://www.sentrysoftware.com/products/hardware-sentry.html) 重写为一个 Prometheus exporter。随后他们设计了 [Grafana 看板](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)来展示 Hardware Sentry 采集的所有指标。通过遵循 [OpenTelemetry 指南](https://opentelemetry.io/)，甚至为硬件指标贡献语义约定，系统管理员得以为任何遵循相同约定的人[构建自动可用的 Grafana 看板](https://grafana.com/grafana/dashboards/17229-hardware-sentry-site/?pg=blog&plcmt=body-txt)。「这正是使用开放标准而非专有方案的美妙之处，」Martin 说。

%3Aquality(90)%2F&w=3840&q=75)

Sentry Software 还写了几个自定义脚本，其中一个从电力传感器提取数值，另一个采集供电方的碳强度 —— 即每消耗一千瓦时电力所排放的二氧化碳克数。借助这些硬件指标，系统管理员构建了 Grafana 看板，展示公司数据中心能耗与碳排放的详细数据。

## 用数据驱动决策降低碳排放

一旦系统管理员能更好地监控数据中心的碳足迹，团队就有能力做出高影响的减排变更。「典型数据中心维持在 18 摄氏度（64 华氏度），」Martin 说。团队想知道是否有足够余量，可以安全地把机房跑在更高温度 —— 从而降低能耗。

借助 PromQL 以及 [Grafana 的查询与数据转换](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/?pg=blog&plcmt=body-txt)能力，他们计算了每个系统的感知温度及其升温余量 —— 也就是该系统温度还能提高多少摄氏度。

他们用收集到的数据优化系统布局，并逐步提高机房温度。他们还为每个系统的传感器创建了告警：当接近关键温度阈值时就会通知他们。「我们每天把温度提高一点，直到 Grafana 告诉我们停下 —— 停在 27 摄氏度！」Martin 说。

%3Aquality(90)%2F&w=3840&q=75)

最终结果是数据中心空调能耗降低 19%，相当于同比减少 7% 的二氧化碳排放。最妙的是？由于整套监控系统构建在开源方案与开放标准之上，任何人都能复制 Sentry Software 的成功。「这个故事可以变成你的故事，而且你不需要复杂的企业级方案，」Martin 说。

公司已将 [Hardware Sentry 免费提供](https://www.sentrysoftware.com/products/hardware-sentry.html)，让任何组织都能更好地追踪其 IT 基础设施的碳排放并采取减排行动。再加上开源的 Grafana 技术，你所需的一切都已具备。「这只是我们走向碳中和 IT 旅程中的一步，」Martin 说。「但这是重要的一步，我们真心希望更多组织尽力做到。」

下图示意这套监控与决策闭环：

```
   ① 采集                     ② 存储/查询              ③ 可视化/告警
   ┌──────────────────┐      ┌──────────────────┐    ┌─────────────────┐
   │ Hardware Sentry  │      │ Prometheus       │    │ Grafana 看板    │
   │ （Prometheus     │─────▶│ TSDB             │───▶│  · 每个系统温度 │
   │   exporter）     │      │                  │    │  · 升温余量     │
   │  · 电力传感器    │      │ PromQL 计算      │    │  · 碳强度 × 能耗│
   │  · 碳强度脚本    │      │ 感知温度/余量    │    │  · 阈值告警     │
   └──────────────────┘      └──────────────────┘    └────────┬────────┘
            ▲                                                  │
            │                    ④ 行动：每天升温一点，直到告警  │
            └──────────────────────────────────────────────────┘
                         18 °C  ──▶  27 °C（空调能耗 -19%）
```

关键在于「先看见、再调整」：没有可观测数据就无法确认更高温度是否安全，也就无法拿到 19% 的节能。

> 💡 **译注**：这里用到的「碳强度（carbon intensity）」是电力侧指标，单位 gCO₂/kWh，随电网中化石能源占比实时波动。它与数据中心自身的 PUE（电能利用效率）结合，才能算出真实的运营碳排放 —— 只看耗电量会忽略「用的电是否干净」。

*想看到 Sentry Software 全部的能耗看板并了解更多他们对开放标准的采用，请[观看完整演讲](https://grafana.com/about/events/grafanacon/2023/session/grafana-opentelemetry-to-reduce-electricity-usage-at-sentry-software/?pg=blog&plcmt=body-txt)。[GrafanaCON 2023 的所有会议现已可点播](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)。*

---

## 总结

**关键结论**

- 最终结果是数据中心空调能耗降低 19%，相当于同比减少 7% 的二氧化碳排放
- 借助开放标准与 Grafana Labs 技术，他们开发了一套带 Grafana 看板的监控系统，更高效地监控用电量，进而安全地把消耗降低了 19%
- 关键在于「先看见、再调整」：没有可观测数据就无法确认更高温度是否安全，也就无法拿到 19% 的节能

**行文脉络**

- 把目光投向可持续性
- 基于开放标准构建能耗监控
- 用数据驱动决策降低碳排放

*（本段由正文结构与核心要点自动整理。）*
