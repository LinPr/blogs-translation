# 《The Story of Grafana》纪录片：从仪表盘到全栈可观测性，再到更远的地方

> 原文标题：'The Story of Grafana' documentary: From dashboards to full-stack observability and beyond
> 原文链接：https://grafana.com/blog/the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond/
> 发布日期：2024-02-07

---


## 核心要点

- 他的公司 Kausal 于 2018 年被 Grafana Labs 收购后，他加入了 Grafana Labs
- 更不用说它还能访问 100 多种不同的数据源
- 后院里的蜂巢、加州的火箭发射、玻璃罐里的酸面团酵头、巴黎集装箱里种的草莓
- 「你光凭一张图就能讲出的故事，真的令人惊讶，」Grafana 的创造者 Torkel Ödegaard 说
- 但在 Grafana 里都不是不可能 —— 这个无处不在的开源可视化工具并不只是用来监控应用

## 导读

后院里的蜂巢、加州的[火箭发射](https://grafana.com/blog/2023/04/21/how-grafana-helped-a-rocket-engineering-team-break-a-world-record/?pg=the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond&plcmt=in-text)、玻璃罐里的[酸面团酵头](https://grafana.com/blog/2022/06/09/how-to-monitor-a-sourdough-starter-with-prometheus-and-grafana-cloud/?pg=the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond&plcmt=in-text)、巴黎集装箱里种的草莓。（全文分 1 个小节展开。）

---

「你光凭一张图就能讲出的故事，真的令人惊讶，」Grafana 的创造者 Torkel Ödegaard 说。

但在 Grafana 里都不是不可能 —— 这个无处不在的开源可视化工具并不只是用来监控应用。「Grafana 里没有任何东西是专门为 IT 或可观测性做的，」Grafana Labs CEO 兼联合创始人 Raj Dutt 说。「它就是一个出色的通用可视化工具。」

在《The Story of Grafana》纪录片系列的最后一集 [《Evolution》](https://www.youtube.com/watch?v=Iy-3A10QPIo)中，我们探讨了 Grafana 如何演变为开源 Grafana LGTM 栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 做日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 做链路、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 做指标）中不可或缺的一部分 —— 这套栈同时支撑着全托管的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 可观测性平台以及自管理的 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 产品。「那真的是公司第二幕的开端：Grafana 变得远不止是指标 —— 当我们加上日志、加上链路，它就成了真正的可观测性方案，」Grafana Labs CTO Tom Wilkie 说。他的公司 Kausal 于 2018 年被 Grafana Labs 收购后，他加入了 Grafana Labs。

近几年，Grafana Cloud 也在成长，让你能轻松把可观测性栈扩展到包含 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond&plcmt=in-text)（事件管理）、[Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond&plcmt=in-text)（持续 profiling）与 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond&plcmt=in-text)（性能测试）等工具。

更不用说它还能访问 100 多种不同的数据源。「让 Grafana 与市面上其他一切工具真正不同的是，我们把与更广生态的互操作性放在首位，」Wilkie 说。「世界上几乎只有我们这么做。」

「这真的很不可思议，」Grafana Labs CTO 办公室的 Richard "RichiH" Hartmann 补充道。「它转化成了数以百万计、千万计的用户。」

同样也带来了同样多的可能性，Grafana Labs 首席工程师 Carl Bergquist 说。「产品显然从主要面向开源爱好者，演变为今天更聚焦更广泛的受众，并拥有更丰富的插件系统，让我们能以今天还想象不到的方式扩展 Grafana。」

## 关于《The Story of Grafana》纪录片

《The Story of Grafana》历时一年制作，是一部四集纪录片，深入 Grafana 的起源故事 —— 它始于一位想可视化时序数据的工程师，最终成长为一个拥有全球 2,000 多万用户的繁荣开源社区。

这部 Grafana 纪录片包含 20 多场访谈，其中包括 Grafana Labs 的联合创始人们、Grafana 早期工程师 Carl Bergquist 与 Daniel Lee，以及来自全球开源社区、做出贡献并持续塑造 Grafana 的其他声音。

第一集[《Democratize Metrics》](https://grafana.com/blog/2023/12/05/the-story-of-grafana-documentary-celebrating-oss-community-and-innovation/?pg=the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond&plcmt=in-text)回顾了 Grafana 的早期岁月，从 2013 年假期里 Torkel 最初那 14 天连续提交，到 2015 年首届 GrafanaCON。《The Story of Grafana》纪录片还聚焦了[开源社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond&plcmt=in-text)与[开源的商业面](https://grafana.com/blog/2024/01/18/the-story-of-grafana-documentary-the-business-of-open-source/?pg=the-story-of-grafana-documentary-from-dashboards-to-full-stack-observability-and-beyond&plcmt=in-text)。

你可以在[我们的 YouTube 频道](https://www.youtube.com/channel/UCYCwgQAMm9sTJv0rgwQLCxw)或[我们的网站](https://grafana.com/story-of-grafana/?pg=blog&plcmt=body-txt)上观看《The Story of Grafana》纪录片的全部集数。

社区是 Grafana 的核心。了解你今天如何[加入我们这个充满热情、不断成长的社区](https://grafana.com/community/?pg=blog&plcmt=body-txt)。

下图按时间把 Grafana 的演进路线梳理出来：

```
 2013            2015            2018              2020–2021          2023–2024
  │               │               │                  │                  │
  ▼               ▼               ▼                  ▼                  ▼
 ┌──────┐    ┌─────────┐    ┌──────────┐      ┌────────────┐    ┌──────────────┐
 │ 假期  │    │ 首届     │    │ Kausal   │      │ Loki(日志)  │    │ IRM 事件管理   │
 │ 14 天 │    │ Grafana │    │ 被收购   │      │ Tempo(链路) │    │ Profiles      │
 │ 连续  │    │ CON     │    │ Wilkie   │      │ Mimir(指标) │    │ Cloud k6      │
 │ 提交  │    │         │    │ 加入     │      │ 组成 LGTM  │    │ 100+ 数据源    │
 └──────┘    └─────────┘    └──────────┘      └────────────┘    └──────────────┘
     │            │               │                  │                  │
     └────────────┴───────────────┴──────────────────┴──────────────────┘
                                    │
                       第一幕：指标可视化工具
                       第二幕：真正的可观测性方案
                       第三幕：?（插件系统 + 通用可视化）
```

第一集到第四集正好对应上面这条时间线的四个阶段 —— 「Evolution」这一集讲的是第三次转折。

> 💡 **译注**：*LGTM* 是 Loki、Grafana、Tempo、Mimir 的首字母缩写，也是英文「looks good to me」的常用梗。这个栈的定位是「开源自托管版的完整可观测性后端」，与商业 SaaS 相比差异主要在运维成本而非功能覆盖。文中 Dutt 那句「Grafana 里没有任何东西是专门为 IT 做的」值得玩味 —— 正因为核心是一个通用的数据查询与绘图引擎，它才能被拿去监控蜂巢、酸面团和集装箱农场，而这些「非典型」用法反过来也验证了插件与数据源架构的通用性。

社区是 Grafana 的核心。今天就[加入我们这个充满热情、不断成长的社区](https://grafana.com/community/?pg=blog&plcmt=body-txt)。

---

## 总结

**关键结论**

- 他的公司 Kausal 于 2018 年被 Grafana Labs 收购后，他加入了 Grafana Labs
- 更不用说它还能访问 100 多种不同的数据源
- 后院里的蜂巢、加州的火箭发射、玻璃罐里的酸面团酵头、巴黎集装箱里种的草莓

**行文脉络**

- 关于《The Story of Grafana》纪录片

*（本段由正文结构与核心要点自动整理。）*
