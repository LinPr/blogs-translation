# 2026 年 Golden Grot Awards 决赛入围者已揭晓：该投票了！

> 原文标题：The 2026 Golden Grot Awards finalists are here: It's time to vote!
> 原文链接：https://grafana.com/blog/vote-for-2026-golden-grot-awards/
> 发布日期：2026-03-06

---


## 核心要点

- 在经历了一次生还率大约 20% 的双重心梗之后，Guillermo Ruiz 转向了他最熟悉的学科：可观测性
- 现在 Aaron 不再猜测，而是做诊断
- 它监控 NOAA 太空天气数据、IMF Bz 磁场变化、Kp 指数地磁活动、云量预报以及月相——把它们合成为一个综合的 Go/No-Go 评分
- Gabriel Rios 把他的 homelab 变成了一个全量插桩的可观测性游乐场
- 他数字生活中的几乎每个服务和设备都在产出 metrics，其中许多由向 Prometheus 或 PostgreSQL 写入数据的自定义脚本驱动

## 导读

在经历了一次生还率大约 20% 的双重心梗之后，Guillermo Ruiz 转向了他最熟悉的学科：可观测性；现在 Aaron 不再猜测，而是做诊断；它监控 NOAA 太空天气数据、IMF Bz 磁场变化、Kp 指数地磁活动、云量预报以及月相——把它们合成为一个综合的 Go/No-Go 评分。全文分 1 个小节展开。

---

## 个人类别决赛入围者

### Gabriel Rios：一个 homelab 游乐场

Gabriel Rios 把他的 homelab 变成了一个全量插桩的可观测性游乐场。他的仪表盘包含来自 Google Nest Mini 的音乐收听指标、Docker 与 Prometheus 的健康状况、网络遥测、VPN 使用情况、智能插座电量追踪、设备存储、备份系统，甚至还有对他父母家设备的远程监控。他数字生活中的几乎每个服务和设备都在产出 metrics，其中许多由向 Prometheus 或 PostgreSQL 写入数据的自定义脚本驱动。

但让 Gabriel 的项目格外令人印象深刻的是他在技术上推进的深度。他为一部旧 iPhone 写了自定义越狱插件（jailbreak tweaks）来导出电池指标，并构建自动化通过智能插座控制充电阈值——这些全都呈现在 Grafana 中。起初只是好奇心，后来变成一个后端实验室，直接让他能够专业地构建生产级仪表盘。这是"通过给一切插桩来学习"的大师课。

*在此[了解更多关于 Gabriel 的仪表盘](https://www.reddit.com/r/homelab/comments/1mjow2x/finally_got_a_nice_grafana_setup_going_for_my/)*

### Niklas Lücke：把地球当作分布式系统

Niklas Lücke 提出了一个大胆的问题：如果地球是一个分布式系统会怎样？他的仪表盘 "A Planet Under Load" 把经典的 SRE 信号——负载、错误、饱和度、延迟与韧性——应用到全球行星数据上。地震、野火、地磁扰动、灾害告警、天气事件与互联网健康状况被综合进一个实时的"行星健康分"（planet health score）。

项目运行在一台 Debian VM 上，从公开 API 拉取数据并推送到 Grafana Cloud，技术上轻量但概念上很有力量。它用可观测性的视角重新框定气候事件，让行星数据瞬间可读。当分数下降时，你会本能地想去排查——而有时你会发现有东西真的在着火。

*Niklas 的完整仪表盘可在[这里](https://svanfr.grafana.net/public-dashboards/0f63e206cd904cef8d091a40a7fc1ff5)找到*

### Guillermo Ruiz：心脏病康复

在经历了一次生还率大约 20% 的双重心梗之后，Guillermo Ruiz 转向了他最熟悉的学科：可观测性。他的心脏康复仪表盘追踪血压、ECG 振幅、HRV 趋势、运动负荷、睡眠阶段与恢复评分——全部设计用来在小的变化变成真实风险之前捕捉它们。

系统以 InfluxDB 与 Grafana 在本地的 Raspberry Pi 上运行，把他的身体当作关键基础设施来对待。随着时间推移，仪表盘把焦虑转化为清晰与可度量的进展。它帮他重建信心、调节用力程度，并相信恢复趋势而不是对状态差的日子作出反应。它不只是一个仪表盘，而成了一条生命线。

### Aaron Zamora：调试马拉松训练

在为东京和纽约马拉松训练时，Aaron Zamora 构建了一个仪表盘来回答一个令人沮丧的问题：为什么有些跑步就是感觉糟透了？他从 Strava、Garmin 和 Oura 拉取了 339 次跑步、超过 1,400 英里的数据，把仪表盘组织得像一次生产环境的根因调查——把用力程度、地形、天气、补给、睡眠，甚至啤酒都隔离开来。

结果很开眼。他的"轻松区间百分比"指标显示，他在恢复日跑得过于用力。补给分析显示他碳水补充不足。天气相关性量化了性能影响。现在 Aaron 不再猜测，而是做诊断。这是把工程严谨性应用到个人表现的绝佳例子。

*Aaron 的完整仪表盘可在[这里](https://zamorofthat.grafana.net/public-dashboards/f4052f8e76e348b490364c0ee91d9125)查看*

### Mohamed Adem：极光追逐者

住在加拿大的 Mohamed Adem 受够了总是错过北极光。与其在十几个网站之间来回切，他构建了一个仪表盘，追踪从太阳耀斑到可见天空条件的整条链路。它监控 NOAA 太空天气数据、IMF Bz 磁场变化、Kp 指数地磁活动、云量预报以及月相——把它们合成为一个综合的 Go/No-Go 评分。

系统完全依靠公开 API 运行，使用 Telegraf 与 InfluxDB Cloud，证明强大的洞察并不需要付费数据源。通过可视化太阳风、地磁扰动与可见条件之间的相关性，Mohamed 既获得了更深的理解，也获得了更好的时机判断。这是科学、天文与可观测性的汇流，最终收敛成对一个问题的简单回答：今晚我该出门吗？

*Mohamed 的完整仪表盘可在[这里](https://madem.grafana.net/public-dashboards/d217c0575f0244e8b31d1e03c8927c8f)查看*

下图概括五件个人类别入围作品的"被观测对象—信号来源"结构：

```
  Gabriel Rios   homelab 全家桶      Nest Mini / Docker /
                                     Prometheus / 智能插座 / 越狱 iPhone
  Niklas Lücke   地球（行星级）      地震 / 野火 / 地磁 / 天气 / 网络健康
                                     → planet health score
  Guillermo Ruiz 身体（心脏康复）    血压 / ECG / HRV / 睡眠 / 恢复评分
                                     Raspberry Pi + InfluxDB
  Aaron Zamora   马拉松训练          Strava + Garmin + Oura
                                     → 根因式分析：用力/地形/天气/补给/睡眠
  Mohamed Adem   极光可见性          NOAA 太空天气 / IMF Bz / Kp / 云量 / 月相
                                     Telegraf + InfluxDB Cloud
```

> 💡 **译注**：这五件作品有一个共同的方法论：**先定义"什么是异常"，再倒推该采集什么信号**。Niklas 借用 SRE 的四大信号（负载、错误、饱和度、延迟）映射到行星数据，Aaron 把训练表现当作待排查的生产事故，Guillermo 把身体当作关键基础设施——都不是"先有数据再想画什么"，而是"先有问题模型再选指标"。这也是公共仪表盘（public dashboards）值得一看的原因：它们展示了在不掌握数据源、只能靠公开 API 的条件下，如何用极少的信号组合出可判读的结论（如 Go/No-Go 评分、行星健康分这类复合指标）。

---

## 总结

**关键结论**

- 在经历了一次生还率大约 20% 的双重心梗之后，Guillermo Ruiz 转向了他最熟悉的学科：可观测性
- 现在 Aaron 不再猜测，而是做诊断
- 它监控 NOAA 太空天气数据、IMF Bz 磁场变化、Kp 指数地磁活动、云量预报以及月相——把它们合成为一个综合的 Go/No-Go 评分

**行文脉络**

- 个人类别决赛入围者

*（本段由正文结构与核心要点自动整理。）*
