# 如何用 Grafana、Grafana Loki、Prometheus 与 Pyrra 监控 SLO：走进 Daimler Truck 可观测性技术栈

> 原文标题：How to monitor SLOs with Grafana, Grafana Loki, Prometheus, and Pyrra: Inside the Daimler Truck observability stack
> 原文链接：https://grafana.com/blog/how-to-monitor-slos-with-grafana-grafana-loki-prometheus-and-pyrra-inside-the-daimler-truck-observability-stack/
> 发布日期：2023-09-26

---


## 核心要点

- 在峰值时，tb.lx 服务的吞吐量约为每秒 3,000 条消息，即 7 MB 数据
- 例如，99% 的请求延迟应低于 300 毫秒
- %3Aquality(90)%2F&w=3840&q=75)
- 他们的架构建立在用于指标的 Prometheus 与用于日志的 Grafana Loki 之上，两者都是高可用部署，数据保留 30 天
- 1. 可用性 2. 延迟 3. 及时性 4. 成本

## 导读

为了让 [Daimler Truck](https://www.daimlertruck.com/en) 的车队经理能管理其庞大互联车辆服务的日常运营，他们使用 [tb.lx](https://www.tblx.io/) —— 一家数字产品工作室，为全球卡车与客车网络提供近实时数据与有价值的洞察。（全文分 4 个小节展开。）

---

每辆互联车辆都装有 cTP 这一技术装置，它会产生像小山一样的 telemetry 数据，包括速度、GPS 位置、加速度值、制动力等。所有这些数据都必须在近实时下完成摄入、存储、处理、分析与共享。在峰值时，tb.lx 服务的吞吐量约为每*秒* 3,000 条消息，即 7 MB 数据。

在近期 GrafanaCON 2023 的演讲「[在 Daimler Truck 用 Grafana 技术栈监控高吞吐实时 telemetry 数据](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)」（现已可点播观看）中，首席工程师 Adrien Bestel 分享了他们团队如何用 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt/?pg=blog&plcmt=body-txt)、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Prometheus](https://prometheus.io/) 与 [Pyrra](https://www.pyrratech.com/) 监控运行在 [Kubernetes](https://kubernetes.io/) 上的 tb.lx，并概述了他们用来定义、实施与监控 SLO 的四步流程，以保持高可用与低延迟。

%3Aquality(90)%2F&w=3840&q=75)

## 第 1 步：用 Grafana 构建你的可观测性技术栈

通过基于 Grafana Labs 的开源技术构建，Bestel 与团队打造了一套能无缝协同、且易于与其他方案对接的可观测性技术栈。「我们尽量保持厂商中立，」Bestel 说。「我们更倾向于选择与 Grafana 集成更好、且整体上比开箱方案更便宜的方案。」

他们的架构建立在用于指标的 [Prometheus](https://prometheus.io/) 与用于日志的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 之上，两者都是高可用部署，数据保留 30 天。随后一切通过 [Grafana 看板](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)监控。「Grafana 是通过告警与看板把一切串起来的核心，」Bestel 说。

%3Aquality(90)%2F&w=3840&q=75)

## 第 2 步：定义 SLO 与错误预算

开发初期，Bestel 的团队聚焦四个关键领域：

1. 可用性
2. 延迟
3. 及时性
4. 成本

随后，Bestel 的团队把这些关键指标转译成[服务等级目标（SLO）](https://grafana.com/blog/2022/04/18/service-level-objectives-how-slos-have-changed-the-business-of-observability/?pg=blog&plcmt=body-txt)。例如，99% 的请求延迟应低于 300 毫秒。基于这些 SLO，团队再为项目制定错误预算。

「当我们的某个 SLO 开始出现失败时，错误预算就被消耗。恢复正常后，错误预算会恢复并再次增长，」Bestel 说。通过为每个关键指标设定目标，团队就有了清晰定义的基线，可据此监控并持续改进性能。

## 第 3 步：用 Pyrra、Kubernetes 与 Grafana 实施 SLO

Bestel 的团队使用了 Pyrra —— 一个专为跟踪 SLO 设计、且易于与 Grafana 集成的[开源工具](https://github.com/pyrra-dev/pyrra)。具体做法是先在 Kubernetes 中把每个 SLO 手动定义为一个 custom resource。

%3Aquality(90)%2F&w=3840&q=75)

custom resource 落地之后，Pyrra 会对其做 reconcile，自动创建把 SLO 表达出来的 Prometheus recording rule，以及用于在 Grafana 内监控 SLO 的通用规则。Prometheus 执行这些 recording rule，所有结果再喂进一组 Grafana 看板做可视化。

下图示意从 SLO 定义到可视化的链路：

```
   ① 定义                    ② 转换                      ③ 求值              ④ 展示
   ┌──────────────┐        ┌───────────────────┐      ┌────────────┐     ┌──────────┐
   │ SLO CRD      │        │ Pyrra reconcile   │      │ Prometheus │     │ Grafana  │
   │ (Kubernetes) │───────▶│ 自动生成          │─────▶│ 执行       │────▶│ 看板     │
   │ kind: SLO    │        │ recording rules   │      │ recording  │     │ 错误预算 │
   └──────────────┘        └───────────────────┘      │ rules      │     │ 燃烧率   │
                                                       └────────────┘     └──────────┘
```

Pyrra 的价值在于把「SLO 定义」与「告警规则实现」解耦：你只声明目标，规则由工具生成，避免了手写 PromQL 出错。

## 第 4 步：用 Grafana 看板与频繁测试守护 SLO

tb.lx 团队通过细致的监控、调整与测试来守护 SLO。Bestel 的团队通过 [histogram](https://grafana.com/blog/2020/06/23/how-to-visualize-prometheus-histograms-in-grafana/?pg=blog&plcmt=body-txt)、智能告警以及 Grafana 中的错误预算图表，监控系统的可用性、延迟与数据实时性。

%3Aquality(90)%2F&w=3840&q=75)

他们在适用处使用标准阈值来调整 SLO，然后基于两个问题做修正：我的产品是如何坏的？我怎样才能知道它坏了？他们也会频繁运行端到端测试，并在开发、预发、生产三个不同环境中各维护一套 Grafana 实例。

「定义服务等级目标能确保客户成功，」Bestel 说。「用 Prometheus、Pyrra 与 Grafana 来实施和监控都很容易，并且为运维提供了清晰的指引。」

> 💡 **译注**：错误预算（error budget）= 1 − SLO。若 SLO 是 99%，则预算为 1%。它的用处是**把可靠性决策量化**：预算充足时可以激进发布，预算烧尽则冻结变更。Pyrra 这类工具通常还会输出燃烧率（burn rate）告警 —— 即「按当前消耗速度，预算还能撑多久」，比单纯看剩余百分比更能提前预警。

*想了解更多 tb.lx 如何用 Grafana 看板监控 SLO、并听到他们在错误预算、延迟等方面的具体目标，请[观看完整 GrafanaCON 演讲](https://grafana.com/about/events/grafanacon/2023/session/real-time-telemetry-data-at-daimler-truck/?pg=blog&plcmt=body-txt)。[GrafanaCON 2023 的所有会议现已可点播](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)。*

---

## 总结

**关键结论**

- 在峰值时，tb.lx 服务的吞吐量约为每秒 3,000 条消息，即 7 MB 数据
- 例如，99% 的请求延迟应低于 300 毫秒
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 第 1 步：用 Grafana 构建你的可观测性技术栈
- 第 2 步：定义 SLO 与错误预算
- 第 3 步：用 Pyrra、Kubernetes 与 Grafana 实施 SLO
- 第 4 步：用 Grafana 看板与频繁测试守护 SLO

*（本段由正文结构与核心要点自动整理。）*
