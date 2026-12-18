# 「The Story of Grafana」纪录片：开源这门生意

> 原文标题：'The Story of Grafana' documentary: The business of open source
> 原文链接：https://grafana.com/blog/the-story-of-grafana-documentary-the-business-of-open-source/
> 发布日期：2024-01-19

---


## 核心要点

- 今天，Grafana Labs 有 80% 的工程资源投入到我们发起的开源项目中，我们也为可观测性领域的其他项目（如 Prometheus、OpenTelemetry）做贡献
- Grafana Labs（原名 Raintank）成立于 2014 年，初心只有一个：围绕开源项目 Grafana 打造一门可持续的生意，并用商业产品带来的收入反哺技术
- 从 Grafana Labs 的联合创始人到第 31 号员工（你好，Peter Holmberg！
- 这些年来，Grafana Labs 采取了「大帐篷」战略，让 Grafana 可与100 多个数据源插件互通
- 从一开始，开源社区就接受了这个想法

## 导读

Grafana Labs（原名 Raintank）成立于 2014 年，初心只有一个：围绕开源项目 Grafana 打造一门可持续的生意，并用商业产品带来的收入反哺技术。（全文分 1 个小节展开。）

---

从一开始，开源社区就接受了这个想法。在 2015 年首届 GrafanaCON 上，「那时客户寥寥无几，但那个房间里的每个人都热心于帮助我们这家公司，」Grafana Labs CEO 与联合创始人 Raj Dutt 说。「这件事真的让我体会到了公司与社区之间的那种互动关系。」

这种互动正是「[Open (source) for business](https://www.youtube.com/watch?v=Q0q0pBnO-6E)」的焦点 —— 它是「The Story of Grafana」纪录片系列的第三集。从 Grafana Labs 的联合创始人到第 31 号员工（你好，Peter Holmberg！），你会听到各种各样的视角，讲述 Grafana Labs 如何成长为一家成功的开源公司 —— 即使当时路线图并不清晰。

「有一段时间，既有『开源项目开始有势头、开始滚雪球』的正面喜悦，同时我们又在恐慌，」Dutt 承认。「我们真的搞不清要如何把它变现、如何转化为营收。」

这些年来，Grafana Labs 采取了「大帐篷」战略，让 Grafana 可与[100 多个数据源插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)互通。我们也建起了商业选项，例如全托管的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 平台与自托管的 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 产品，而它们全都由开源的 Grafana LGTM Stack 驱动（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 用于 logs、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用于可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 用于 traces、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 用于 metrics）。

结果是，Grafana Labs 吸引了 10,000 多家客户，包括 Bloomberg、Citigroup、Dell Technologies、Salesforce 和 TomTom。今天，Grafana Labs 有 80% 的工程资源投入到我们发起的开源项目中，我们也为可观测性领域的其他项目（如 Prometheus、OpenTelemetry）做贡献。

在这一路的成功中，我们始终聚焦于核心战略之一。「我们不是为买方构建技术，」Dutt 说。「我们为实践者构建技术。」

## 关于「The Story of Grafana」纪录片

「The Story of Grafana」历时一年制作，是一部四集纪录片，深入 Grafana 的起源故事 —— 它始于一位想可视化时间序列数据的工程师，最终成长为一个拥有全球 2,000 多万用户的蓬勃开源社区。

这部 Grafana 纪录片包含 20 多场访谈，其中有 Grafana Labs 的联合创始人、早期 Grafana 工程师 Carl Bergquist 和 Daniel Lee，以及来自全球开源社区的其他声音 —— 他们做出了贡献，并继续塑造着 Grafana。

第一集「[Democratize Metrics](https://grafana.com/blog/2023/12/05/the-story-of-grafana-documentary-celebrating-oss-community-and-innovation/?pg=the-story-of-grafana-documentary-the-business-of-open-source&plcmt=in-text)」回顾了 Grafana 的早期日子，从 2013 年假期里 Torkel 最初连续 14 天的提交，到 2015 年史上第一届 GrafanaCON。「The Story of Grafana」纪录片也突显了[开源社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=the-story-of-grafana-documentary-the-business-of-open-source&plcmt=in-text)，并将让你一窥驱动 Grafana 未来十年及更久远的创新。

你可以在[我们的 YouTube 频道](https://www.youtube.com/channel/UCYCwgQAMm9sTJv0rgwQLCxw)或[我们的网站](https://grafana.com/story-of-grafana/?pg=blog&plcmt=body-txt)上观看「The Story of Grafana」纪录片的所有集数。

下图把这集纪录片讲述的商业化路径画出来：

```
  开源内核                    商业产品                    反哺
  ┌──────────────┐        ┌──────────────────┐      ┌──────────────┐
  │ Grafana OSS  │        │ Grafana Cloud    │      │ 80% 工程资源  │
  │ 100+ 数据源   │───────▶│ (全托管)          │─────▶│ 回投开源项目   │
  │ 插件          │        ├──────────────────┤      │              │
  │              │        │ Grafana          │      │ Prometheus    │
  │ LGTM Stack   │        │ Enterprise       │      │ OpenTelemetry │
  │ Loki/Tempo/  │        │ (自托管)          │      └──────────────┘
  │ Mimir        │        └──────────────────┘
  └──────────────┘                 │
        ▲                          │ 收入
        │                          ▼
        │                 ┌──────────────────┐
        └─────────────────│ 10,000+ 客户      │
           社区反馈与贡献   │ Bloomberg 等     │
                          └──────────────────┘
```

这条闭环的关键在于「为实践者构建技术」—— 使用者先爱上开源，公司再向其中一部分人售卖托管与治理能力。

> 💡 **译注**：「大帐篷」（big tent）是 Grafana Labs 常提的战略说法，指不强迫用户只用自己的全套产品，而是尽量兼容外部数据源与协议，让所有人都能进到这顶帐篷里。另外标题里的双关值得一说：`Open (source) for business` 是把英文常见的店铺招牌「Open for business」（营业中）与「open source」拼在一起，暗示「开源本身就是一种商业模式」。

*社区是 Grafana 的核心。了解你今天如何[加入我们这个充满热情、不断成长的社区](https://grafana.com/community/?pg=blog&plcmt=body-txt)。*

---

## 总结

**关键结论**

- 今天，Grafana Labs 有 80% 的工程资源投入到我们发起的开源项目中，我们也为可观测性领域的其他项目（如 Prometheus、OpenTelemetry）做贡献
- Grafana Labs（原名 Raintank）成立于 2014 年，初心只有一个：围绕开源项目 Grafana 打造一门可持续的生意，并用商业产品带来的收入反哺技术
- 从 Grafana Labs 的联合创始人到第 31 号员工（你好，Peter Holmberg！

**行文脉络**

- 关于「The Story of Grafana」纪录片

*（本段由正文结构与核心要点自动整理。）*
