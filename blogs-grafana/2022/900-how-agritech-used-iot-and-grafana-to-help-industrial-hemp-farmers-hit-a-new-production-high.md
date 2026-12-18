# AgriTech 如何用 IoT 与 Grafana 帮工业大麻种植者把产量推到新高

> 原文标题：How AgriTech used IoT and Grafana to help industrial hemp farmers hit a new production high
> 原文链接：https://grafana.com/blog/how-agritech-used-iot-and-grafana-to-help-industrial-hemp-farmers-hit-a-new-production-high/
> 发布日期：2022-04-15

---

## 核心要点

- 起点是一个私人项目：2019 年 Alexander Mann 在微芯片行业上 12 小时班，没时间打理菜园，于是自建带多种环境传感器的「garden bot」，一年内跑通。
- 采集链路是 Raspberry Pi + Home Assistant OS，Grafana 以本地容器方式跑在同一台 Pi 上；Tempest 气象站的数据经其 API 直接进 InfluxDB，再进 Grafana，目标节奏是每 60 秒约 70 个环境数据点。
- 成效有具体数字：2020 年 Pure Shenandoah 试种 15 英亩，产出约 8,800 磅纤维；2021 年扩到 200 多英亩，产出 750,000 磅；2022 年计划在弗吉尼亚 20 多个合作农场种下超过 800 英亩。
- 价值不只在「看图」：把温度上升与湿度骤降同屏可视化，农户能立刻判断某个时刻需要补水以抵消蒸发；Grafana 告警则让问题在作物真正受损之前被发现。
- 工业大麻此前被禁种多年，套用其他作物的种植知识行不通，靠 Grafana 长期记录的数据，农户正在把「最佳实践」重新积累回来。

## 导读

这是一篇客户故事，但技术细节足够具体：一个业余园艺项目如何变成一家农业科技咨询公司的生产系统。文章交代了 AgriTech 从 Raspberry Pi、Home Assistant 到 InfluxDB 与 Grafana 的完整数据通路，也给出了合作农场 Pure Shenandoah 三年间从 15 英亩到 800 英亩、产量从 8,800 磅到 750,000 磅的变化。读完能明白「把传感器读数画成图」为什么足以改变一个种植决策的时机，以及告警在这种慢变化、高损失的场景里为什么比仪表盘更关键。

---

2019 年，Alexander Mann 还在微芯片行业工作，每天 12 小时的班次让他根本抽不出时间打理自己那片大菜园。「我开始琢磨有没有办法远程浇水、或者远程查看我的植物。」他说。

能帮到他的产品，要么对业余园艺爱好者来说太贵，要么需要特殊的网络连接，于是 Mann 决定自己去了解 IoT，并搭一套自己的方案。不到一年，他就有了自己的「garden bot」，上面挂着一堆环境传感器。再配上一台无人机，即使人不在，他也能照料菜园。

这个私人项目很快长成了 [AgriTech](https://www.smartgrowagritech.com/)——Mann 在弗吉尼亚创办的农业科技咨询公司。公司用传感器数据分析、AI、IoT 和 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 帮农户改善作物健康、把产量（以及随之而来的利润）最大化、降低成本，并抵消碳排放。

如今，AgriTech 与 [Pure Shenandoah](https://pureshenandoah.com/) 建立了紧密合作，后者是弗吉尼亚最大的工业大麻纤维种植者之一。与更广为人知的开花型大麻植株不同，工业大麻不是供人食用的。它的原纤维可以加工成建筑材料（hemp-crete，大麻混凝土！）、编织布料、卫生纸等等。工业大麻的种植曾被禁止多年，Mann 说，他们用 Grafana 监控的数据，让农户得以把关于最佳种植实践的知识重新拿回来。

2020 年，Pure Shenandoah 作为试点项目种了 15 英亩，产出约 8,800 磅工业大麻纤维。在 AgriTech 的帮助下，2021 年他们把规模扩大到略超 200 英亩，产出 750,000 磅纤维。今年，Pure Shenandoah 有望在弗吉尼亚 20 多个合作农场上种下超过 800 英亩工业大麻纤维。

## 开发的种子

为了搭建自己的监控方案，Mann 从一块 Raspberry Pi 和基于 Python 的 Home Assistant OS 起步，然后开始把 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 插件以本地容器的形式跑在这台 Raspberry Pi 服务器上。他装了一台 Tempest 气象站来监控温度等数据，并利用 Tempest 的 API 把数据直接送进 InfluxDB，再从那里直接进 Grafana。

Mann 的目标是理想情况下每 60 秒有约 70 个环境数据点进来，他们还会深挖土壤 pH 值和紫外线暴露这类细节。

下图的数据通路概括了这套采集链路：

![AgriTech 的采集链路：Tempest 气象站与各类环境传感器把读数通过 Tempest API 写入 InfluxDB，同一台 Raspberry Pi 上的 Grafana 容器直接查询 InfluxDB 出图并触发告警。](/images/posts/grafana/900-how-agritech-used-iot-and-grafana-to-help-industrial-hemp-farmers-hit-a-new-production-high/01-data-path.svg)

原文展示的那张仪表盘，给出了 Pure Shenandoah 一座温室 90 天数据点的快照，可视化温度与湿度传感器、降雨、风速等指标。

## 收获成果

Mann 为 Pure Shenandoah 搭建的管理系统自带一个应用，内含多张定制的 Grafana 仪表盘，把信息集中起来，以便更快、更好地决策。

把一座温室里温度上升与湿度快速下降实时可视化（原文附有截图），农户就能一眼看出植物在某个具体时刻需要补水，以抵消蒸发。Mann 还在 Grafana 里配置了告警，让 Pure Shenandoah 团队能在植物（和利润）受到真正损害之前就发现问题。

> 💡 **译注**：这类农业场景的数据有鲜明的特征——变化慢、采样稀疏（每 60 秒一批）、但单次判断失误的代价极高（一茬作物可能几天内报废）。它和互联网服务的指标监控正好相反：不需要高基数、不需要毫秒级延迟，需要的是「长窗口保留 + 阈值告警 + 人能看懂的图」。这也解释了为什么 Raspberry Pi 加本地 InfluxDB 就够用，为什么告警比仪表盘更重要——没人会 24 小时盯着温室的曲线，但一次夜间的湿度骤降必须叫醒人。

## 播下未来

Mann 相信 AgriTech 能帮助创造就业、支持农户、让社区更富足。「我真的很想尽我所能，让人们了解工业大麻的好处，以及技术如何在农业领域被用于正道。」他说。

*想进一步了解 AgriTech 如何使用 Grafana，请阅读他们的[完整成功案例](https://grafana.com/success/agritech/?pg=blog&plcmt=body-txt)。*

---

## 总结

- **技术选型的逻辑是「够用就好」**：Raspberry Pi + Home Assistant OS + 容器化 Grafana + InfluxDB，全部跑在一台单板机上，先把通路跑通再谈规模，这对农场这类边缘现场是合理的成本结构。
- **数据通路的关键一环是 API 而非自建采集**：Tempest 气象站通过官方 API 直接把读数写进 InfluxDB，省掉了自己写驱动、做协议转换的工作。
- **告警是这套系统真正的价值点**：仪表盘负责让人理解趋势，告警负责在没人看的时候替人值守，两者在农业场景里不能互相替代。
- **量化收益来自规模化验证**：15 英亩 / 8,800 磅 → 200 多英亩 / 750,000 磅 → 计划 800 英亩，数据监控与面积扩张是同步发生的，这比任何「提升效率」的定性说法都更有说服力。
- **这是知识重建而不只是效率工具**：被禁种多年的作物没有现成的种植手册，长期留存的数据本身就是这个行业重新积累经验的基础。
