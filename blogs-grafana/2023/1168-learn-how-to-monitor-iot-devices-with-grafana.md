# 学习如何用 Grafana 监控 IoT 设备

> 原文标题：Learn how to monitor IoT devices with Grafana
> 原文链接：https://grafana.com/blog/learn-how-to-monitor-iot-devices-with-grafana/
> 发布日期：2023-04-25

---

## 核心要点

- GrafanaCON 2023 于 6 月 12 日至 14 日线上直播，本文挑出四场面向 IoT 用户的议程。
- Daimler Truck 的案例规模最具参考价值：8,000 多辆联网巴士、约 300,000 条消息/秒（峰值 7 MB）、车端到可消费数据平均延迟约 5 秒。
- 其技术栈是 Grafana + Grafana Loki + Prometheus（借助 Grafana Mimir）+ Pyrra，跑在 Kubernetes 上，并用三套独立 Grafana 实例区分 dev/int/prod，通过 Grafana API 同步仪表盘。
- 另外三场覆盖卫星追踪（SatNOGS）、树莓派 + Grafana Cloud 的家庭自动化，以及用 Prometheus + Python + Grafana Cloud 做铁人三项训练分析。

## 导读

IoT 设备的价值在于数据，麻烦也在于数据：量级大、来源散、任何一环断了你都不会立刻知道。本文是 GrafanaCON 2023 的议程导览，但顺手把四个真实场景的技术细节摆了出来——从南非的水培农场、俄亥俄的电镀厂，到 8,000 辆巴士组成的车队。最值得迁移的是 Daimler Truck 那一场：它把「多环境、多实例、配置同步」这套工程实践讲得最具体。读完之后，你可以按自己的规模找到对应的参照系。

---

IoT 设备打开了各种各样的计算可能性，但它们也会产生海量遥测数据，用户必须正确地采集与监控这些数据，才能确保设备正常工作。

难怪这么多个人和企业把 Grafana 用在 IoT 场景里——无论是在南非开一座[鱼菜共生农场](https://grafana.com/blog/2023/03/20/from-fish-tanks-to-data-banks-finding-grafana-on-a-farm/?pg=blog&plcmt=body-txt)，还是在俄亥俄管理一座工业规模的[电镀工厂](https://grafana.com/blog/2022/10/18/industrial-iot-monitoring-with-grafana-inside-varland-platings-observability-stack/?pg=blog&plcmt=body-txt)，又或者只是盯着英国家里那条叫 Pretzel 的[宠物蟒蛇](https://grafana.com/blog/2022/09/09/monitoring-a-pet-python-with-grafana/?pg=blog&plcmt=body-txt)。

这也是 IoT 成为我们一年一度最大社区活动——[GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)（6 月 12 日至 14 日线上直播）——上重要议题的原因。无论你是想让个人的 IoT 小项目跑起来，还是需要管理一支遍布全球（甚至更远）的设备队伍，我们都有对应的内容。今天就注册 GrafanaCON，来看看这几场 IoT 用户不想错过的议程。

[注册 GrafanaCON](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=button)

## Grafana + IoT

### [在 Libre Space Foundation 用 Grafana 追踪卫星](https://grafana.com/about/events/grafanacon/2023/session/satellite-tracking-dashboards-at-libre-space-foundation/?pg=blog&plcmt=body-txt)

6 月 13 日，星期二 | 08:15 PDT、17:15 CEST、15:15 UTC

Libre Space Foundation 核心贡献者 Patrick Dohmen 将讲述 SatNOGS——全球最大的开源卫星地面站网络——如何用 Grafana 仪表盘帮助研究人员识别与追踪自己的卫星，并利用采集到的数据。Grafana 仪表盘是社区的关键连接点，Patrick 会展示你同样可以如何用 Grafana 参与「猎星」。

### [在 Daimler Truck 用 Grafana Stack 监控高吞吐实时遥测数据](https://grafana.com/about/events/grafanacon/2023/session/real-time-telemetry-data-at-daimler-truck/?pg=blog&plcmt=body-txt)

6 月 14 日，星期三 | 08:00 PDT、17:00 CEST、15:00 UTC

Daimler Truck 管理着欧洲 8,000 多辆联网巴士的匿名化数据。他们采集车速、GPS 位置、加速度值、制动力等遥测数据，吞吐量约每秒 300,000 条消息——峰值 7 MB——从车辆到数据可供消费的平均延迟约为 5 秒。他们在 Kubernetes 环境中完成这些工作，并用 Grafana、Grafana Loki、Prometheus（借助 Grafana Mimir）与 Pyrra 组成的栈做近乎实时的监控。

来听听 tb.lx by Daimler Truck 的首席工程师 Adrien Bestel 演示他们如何运行三套环境（dev / int / prod）、使用三个独立的 Grafana 实例，以及如何通过 Grafana API 同步对应的仪表盘。

> 💡 **译注**：这里「三个独立 Grafana 实例 + API 同步仪表盘」的做法值得留意。仪表盘在 Grafana 里本质是一份 JSON，而多环境部署的真实痛点不是「怎么建环境」，而是「改了 dev 的仪表盘，怎么保证 int 和 prod 不漂移」。用 API 做同步，等于把仪表盘当成配置来管理——这是从「手工点界面」到「可重复交付」的分界线。

### [用 Raspberry Pi 与 Grafana Cloud 入门家庭自动化](https://grafana.com/about/events/grafanacon/2023/session/raspberry-pi-grafana-cloud-to-visualize-monitor-home-smart-devices/?pg=blog&plcmt=body-txt)

6 月 14 日，星期三 | 12:30 PDT、21:30 CEST、19:30 UTC

家庭自动化的宇宙不断扩张，这场分享会帮你迈出第一步：用几台家里可能已经有的智能设备，开始做可视化与监控。Grafana Labs 首席解决方案工程师 Navish Bahl 将展示他用 Raspberry Pi、Grafana Cloud、Ring 家庭安防系统、Ecobee 恒温器、两个智能插座（供电视使用）、家用路由器、HP 打印机、Macbook，甚至他妻子的血糖仪能做出什么。

### [用 Prometheus、Python 与 Grafana Cloud 做数据驱动的铁人三项训练](https://grafana.com/about/events/grafanacon/2023/session/triathlon-training-with-prometheus-python-grafana-cloud/?pg=blog&plcmt=body-txt)

6 月 14 日，星期三 | 13:00 PDT、22:00 CEST、20:00 UTC

Kyle Shelton 白天是 Toyota Racing Development 的高级 DevOps 工程师，业余时间是铁人三项运动员。他在赛道上和赛道外都由数据驱动，很乐意分享自己如何把这两种热爱结合在一起……

Kyle 将演示他如何用生成式 AI 写 Python 脚本，从 trainingpeaks 这类健身 API 拉取数据，以及如何用 Grafana Cloud 与 Prometheus 构建自定义仪表盘来监控自己的进展。他还会分享一些技巧，教你如何利用 Grafana 的可组合特性，为个人项目与工作项目构建有用的仪表盘。

*GrafanaCON 上还有更多可学的内容。查看[完整日程](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)看看我们还准备了什么；如果还没有，[现在就免费注册](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)吧。*

---

## 总结

- **IoT 监控的难点不在画图，而在链路**：设备 → 采集 → 时序存储 → 仪表盘，任何一段的延迟和丢数据都会让图失去意义。Daimler Truck 明确给出了端到端延迟（约 5 秒）这个可直接对标的指标。
- **规模差异决定方案差异**：家庭场景一台树莓派加 Grafana Cloud 就够；车队场景需要 Kubernetes、Loki、Mimir 与 Pyrra 组合，还要处理多环境隔离。
- **多环境仪表盘要靠 API 同步**，手点界面必然导致 dev / int / prod 之间漂移。
- **Grafana 的可组合性是被反复提到的优势**：数据源可以换（InfluxDB、Prometheus、Grafana Cloud），外面的壳子始终是同一套面板与变量模型。
- 注意：本文是活动导览，技术细节只到「他们用了什么栈」这一层；想拿实现细节，需要看对应场次的录像。
