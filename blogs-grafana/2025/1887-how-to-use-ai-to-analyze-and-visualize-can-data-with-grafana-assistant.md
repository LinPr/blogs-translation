# 如何用 AI 结合 Grafana Assistant 分析和可视化 CAN 数据

> 原文标题：How to use AI to analyze and visualize CAN data with Grafana Assistant
> 原文链接：https://grafana.com/blog/how-to-use-ai-to-analyze-and-visualize-can-data-with-grafana-assistant/
> 发布日期：2025-12-12

---


## 核心要点

- 只能手工上传小文件（例如 100 MB 的 CSV）
- 应对这个挑战的一种方案是用 ChatGPT 帮忙分析数据，我们在2023 年的一篇文章中写过
- 关键变化在于：不再需要把数据导出到外部工具做分析，提问和出图都在 Grafana 内部闭环
- 他们可以用 CANedge 采集海量 CAN/LIN 数据，但接下来必须跨多个设备、数千个日志文件、数月（甚至数年）的数据去探索或可视化
- 输出是"静态的"（例如 Python 生成的图）

## 导读

***注：*** *本文的一个版本最初发表在 [CSS Electronics 博客](https://www.csselectronics.com/pages/grafana-assistant-can-bus-data-ai-llm-dashboards)上。*（全文分 1 个小节展开。）

---

*Martin Falch 是 CSS Electronics 的合伙人兼销售与市场负责人，也是 [CAN bus 数据](https://www.csselectronics.com/pages/can-bus-simple-intro-tutorial)方面的专家。Martin 与终端用户（通常是各行业的 OEM 工程师，涵盖汽车、海事和工业领域）紧密合作。他热衷于数据可视化与 AI，并且已经深入使用 Grafana Assistant 做了大量工作。*

在 CSS Electronics，我们制造专业规格、简单易用的 [CAN bus 数据记录仪](https://www.csselectronics.com/pages/can-bus-hardware-products)，可选配 WiFi/LTE/GPS。简而言之，[CAN bus](https://www.csselectronics.com/pages/can-bus-simple-intro-tutorial) 是一种用于在车辆与机械内部传输传感器数据的协议，涵盖[卡车](https://www.csselectronics.com/pages/j1939-data-logger-wifi-telematics-fleet-management)、[汽车](https://www.csselectronics.com/pages/obd2-data-logger-sd-memory-convert)、[船舶](https://www.csselectronics.com/pages/marine-telematics-boat-data)和[机器人](https://www.csselectronics.com/pages/canopen-data-logger)。

我们的终端用户包括汽车与工业制造商（OEM）的工程师，他们需要对现场资产进行监控，用于研发、诊断或[预测性维护](https://www.csselectronics.com/pages/predictive-maintenance-can-bus-iot)。我们的用户中有很大一部分还通过 Grafana 仪表盘（使用 Amazon Athena 或 Google BigQuery 数据源）来可视化数据（详见我们[之前的博客文章](https://grafana.com/blog/2024/09/13/how-to-visualize-vehicle-can-bus-data-with-the-amazon-athena-data-source-for-grafana/?pg=how-to-use-ai-to-analyze-and-visualize-can-data-with-grafana-assistant&plcmt=in-text)）。

本文展示如何用 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant?pg=blog&plcmt=body-txt) 轻松释放 AI 在数据分析与仪表盘可视化上的能力——而且就在 Grafana 里完成！

下图示意 CAN 数据从采集到 AI 分析的链路：

```
  ┌──────────────┐   USB/SD    ┌──────────────┐   S3/BigQuery  ┌──────────┐
  │ CANedge      │────────────▶│ 日志文件     │───────────────▶│ Athena / │
  │ 记录仪(车/船)│             │ (数千个)     │                │ BigQuery │
  └──────────────┘             └──────────────┘                └────┬─────┘
                                                                    ▼
                                            ┌───────────────────────────────┐
                                            │ Grafana + Grafana Assistant   │
                                            │  · 自然语言提问               │
                                            │  · 生成/迭代仪表盘            │
                                            └───────────────────────────────┘
```

关键变化在于：不再需要把数据导出到外部工具做分析，提问和出图都在 Grafana 内部闭环。

## 为什么用 Grafana Assistant 分析 CAN 数据？

我们的用户面临一个挑战：他们可以用 CANedge 采集海量 CAN/LIN 数据，但接下来必须跨多个设备、数千个日志文件、数月（甚至数年）的数据去探索或可视化。

我们的用户大多是工程师，但不是数据科学家。即便他们真是数据科学家，统计式的数据分析/可视化也可能极其耗时。

### 为什么不用 ChatGPT？

应对这个挑战的一种方案是用 ChatGPT 帮忙分析数据，我们在[2023 年的一篇文章](https://www.csselectronics.com/pages/chatgpt-can-bus-data-time-series-code-interpreter)中写过。然而 ChatGPT 有一些实际限制：

- 只能手工上传小文件（例如 100 MB 的 CSV）

- 分析结果不容易分享

- 输出是"静态的"（例如 Python 生成的图）

### Grafana Assistant 的关键能力

> 💡 **译注**：CAN（Controller Area Network）总线是车辆与工业设备内部的主干通信协议，一个 CAN 帧只携带"ID + 最多 8 字节数据"，语义完全依赖 DBC 文件定义。因此做可观测性时通常需要先用 DBC 解码成物理量（转速、温度、电压），再落到时间序列数据库里分析——这也是此类场景偏爱 Athena/BigQuery + Grafana 的原因：海量原始帧需要列式存储与按需查询。

---

## 总结

**关键结论**

- 只能手工上传小文件（例如 100 MB 的 CSV）
- 应对这个挑战的一种方案是用 ChatGPT 帮忙分析数据，我们在2023 年的一篇文章中写过
- 关键变化在于：不再需要把数据导出到外部工具做分析，提问和出图都在 Grafana 内部闭环

**行文脉络**

- 为什么用 Grafana Assistant 分析 CAN 数据？

*（本段由正文结构与核心要点自动整理。）*
