# GrafanaCON 2026 公告：Grafana Labs 最新消息全指南

> 原文标题：GrafanaCON 2026 announcements: A guide to all the latest news from Grafana Labs
> 原文链接：https://grafana.com/blog/grafanacon-2026-announcements/
> 发布日期：2026-04-21

---


## 核心要点

- 开幕主题演讲只是本周 GrafanaCON 30 多场会议中的一场，这些会议将围绕开源技术提供技巧、窍门与更新
- 它跟踪温度传感器、加热器状态、功耗、电池储能以及飞行器姿态，贯穿从地球到月球的 60 天旅程
- 该 Grafana dashboard 对全任务团队开放，在操作期间提供了对热健康与风险状况的关键可见性，在月面着陆程序中充当主要决策支持工具
- 住在加拿大的 Mohamed Adem 厌倦了总是错过北极光
- 他没有在上打十几个网站之间手忙脚乱，而是构建了一个 dashboard，跟踪从太阳耀斑到可见天空条件的整条链路

## 导读

开幕主题演讲只是本周 GrafanaCON 30 多场会议中的一场，这些会议将围绕开源技术提供技巧、窍门与更新；它跟踪温度传感器、加热器状态、功耗、电池储能以及飞行器姿态，贯穿从地球到月球的 60 天旅程；该 Grafana dashboard 对全任务团队开放，在操作期间提供了对热健康与风险状况的关键可见性，在月面着陆程序中充当主要决策支持工具。全文分 1 个小节展开。

---

## 揭晓 2026 年 Golden Grot Awards 获奖者

这是我们第四届年度 Golden Grot Awards，我们不仅表彰那些志在星辰（或月球）的创意十足、影响深远的 Grafana dashboard，也认可 AI 可观测性领域的创新者与领导者。Grot 奖颁给……

### Mohamed Adem 的极光追踪器

住在加拿大的 Mohamed Adem 厌倦了总是错过北极光。他没有在上打十几个网站之间手忙脚乱，而是构建了一个 dashboard，跟踪从太阳耀斑到可见天空条件的整条链路。它监控 NOAA 太空天气数据、IMF Bz 磁场变化、Kp 指数地磁活动、云量预报以及月相——把它们组合成一个综合的 Go/No-Go 评分。

该系统完全基于公共 API，使用 Telegraf 与 InfluxDB Cloud，证明强大的洞察并不需要付费数据源。通过可视化太阳风、地磁扰动与可见度条件之间的相关性，Mohamed 既获得了更深的理解，也获得了更好的时机把握。这是科学、天文与可观测性的交汇，只为一个简单的问题：今晚我该出门吗？

### Jackson Sweeney（Firefly Aerospace）的 Blue Ghost Mission 1 月面着陆

Jackson Sweeney 的 dashboard 在 Firefly Aerospace 的 Blue Ghost Mission 1 月球着陆器任务中监控了 500 多个遥测点。它跟踪温度传感器、加热器状态、功耗、电池储能以及飞行器姿态，贯穿从地球到月球的 60 天旅程。

该 Grafana dashboard 对全任务团队开放，在操作期间提供了对热健康与风险状况的关键可见性，在月面着陆程序中充当主要决策支持工具。这不只是可观测性，它是帮助把航天器送上月球的关键任务基础设施。

### Oren Lion（TeleTracking）的 AI 可观测性先锋实践

TeleTracking 的使命是通过管理入院、转科、床旁护理协调、床位清洁等后勤事务，优化患者在医院系统中的流转。他们的平台就像医院的空中交通管制，并强调平台的可用性与性能至关重要，因为它们直接影响患者护理。

为了满足更快根因分析的需求——尤其是在处理关键问题时——TeleTracking 物流工程总监 Oren Lion 与他的团队把 Grafana Assistant 集成进运营工作流，把事故响应时间从 3 天缩短到 1 分钟。

### Dhananjay Yadav（NeoSapien）的 AI 可观测性卓越实践

NeoSapien 正在构建一个 AI 原生的可穿戴平台，用语音转文字与 LLM pipeline 把实时对话转化为结构化、可行动的洞察。为了在生产中运行这些复杂的多阶段工作流，他们的团队把 AI 可观测性当作核心学科，使用 Grafana Cloud 监控从转录延迟到 LLM 性能、输出质量以及每次交互成本的各个方面。借助 Grafana Assistant Investigations，NeoSapien 能快速检测、诊断并解决其 AI 系统中的问题——无论是延迟尖峰、模型输出质量下降，还是意外的成本异常。这种可见性让他们能在产品扩展的同时持续优化性能与可靠性。

祝贺所有获奖者！

开幕主题演讲只是本周 GrafanaCON 30 多场会议中的一场，这些会议将围绕开源技术提供技巧、窍门与更新。查看[完整议程](https://grafana.com/events/observabilitycon/agenda/?pg=grafanacon-2026-announcements&plcmt=in-text)，想了解更多 GrafanaCON 信息，请阅读我们[关于该活动的新闻稿](https://grafana.com/press/?pg=grafanacon-2026-announcements&plcmt=in-text)。

下图示意四个获奖 dashboard 各自解决的"信号→决策"闭环：

```
  ① Aurora tracker（Mohamed Adem）
     NOAA 太空天气 + IMF Bz + Kp + 云量 + 月相
        └─▶ 合成 Go/No-Go 评分 ─▶ 决策："今晚出门吗？"

  ② Blue Ghost Mission 1（Jackson Sweeney / Firefly）
     500+ 遥测点：温度 / 加热器 / 功耗 / 电池 / 姿态
        └─▶ 热健康与风险可见性 ─▶ 决策：着陆程序能否继续？

  ③ TeleTracking（Oren Lion）
     医院物流平台事件 + Grafana Assistant
        └─▶ 根因分析自动化 ─▶ 响应时间 3 天 → 1 分钟

  ④ NeoSapien（Dhananjay Yadav）
     转录延迟 / LLM 性能 / 输出质量 / 每次交互成本
        └─▶ Assistant Investigations ─▶ 持续优化性能与成本
```

> 💡 **译注**：这四份获奖作品的共同点不是"图做得好看"，而是**每一个都把遥测数据压缩成了一个可执行的决策**——极光的 Go/No-Go、着陆的热风险判断、事故的根因定位、AI 系统的质量与成本平衡。这其实是 dashboard 设计里最难也最容易遗漏的一步：多数 dashboard 止步于"展示数据"，而这四个都走到了"回答一个问题"。另外注意奖项设置的演变：这一届新增了"AI 可观测性先锋"和"AI 可观测性卓越"两个类别，而这两个获奖案例（TeleTracking 的 3 天→1 分钟、NeoSapien 的 AI pipeline 监控）都是**把 AI 用在观测上**和**把 AI 系统本身当作观测对象**，方向正好相反却都成立。还有一个细节值得留意：Mohamed 的极光项目完全基于公共 API、用免费/低成本组件搭成——说明决定 dashboard 价值的从来不是预算规模，而是对数据之间相关性的理解（太阳风、地磁扰动、可见度三者如何联动）。

---

## 总结

**关键结论**

- 开幕主题演讲只是本周 GrafanaCON 30 多场会议中的一场，这些会议将围绕开源技术提供技巧、窍门与更新
- 它跟踪温度传感器、加热器状态、功耗、电池储能以及飞行器姿态，贯穿从地球到月球的 60 天旅程
- 该 Grafana dashboard 对全任务团队开放，在操作期间提供了对热健康与风险状况的关键可见性，在月面着陆程序中充当主要决策支持工具

**行文脉络**

- 揭晓 2026 年 Golden Grot Awards 获奖者

*（本段由正文结构与核心要点自动整理。）*
