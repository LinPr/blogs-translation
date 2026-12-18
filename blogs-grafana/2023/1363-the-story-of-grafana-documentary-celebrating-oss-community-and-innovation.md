# 《The Story of Grafana》纪录片：致敬开源、社区与创新

> 原文标题：‘The Story of Grafana’ documentary: Celebrating OSS, community, and innovation
> 原文链接：https://grafana.com/blog/the-story-of-grafana-documentary-celebrating-oss-community-and-innovation/
> 发布日期：2023-12-06

---


## 核心要点

- 2013 年 12 月 5 日，Torkel Ödegaard 在 GitHub 上为一个个人项目做了第一次提交，这个项目后来成为了 Grafana
- 在接下来三周里，我们将陆续发布《The Story of Grafana》纪录片的更多集数，聚焦我们的社区、开源的商业逻辑，以及驱动未来十年及更远的创新
- 《The Story of Grafana》记录了这段流星般的旅程
- （另外，你还会学到一些 Grafana 民间传说，比如 Grafana 这个名字从何而来，以及「night sandwich」背后的故事
- 「我在 Grafana 上工作了很长时间，但这段经历难以置信，」Ödegaard 说

## 导读

2013 年 12 月 5 日，Torkel Ödegaard 在 GitHub 上为[一个个人项目做了第一次提交](https://github.com/grafana/grafana/commit/50e42c8bdd2099552dbc3e7a46f429d501f401ae)，这个项目后来成为了 Grafana。「很难相信 Torkel 发布 Grafana 已经十年了，它从一个小个子的大梦想，成长为世界上最流行的数据可视化软件，」Grafana Labs 联合创始人兼 CEO Raj Dutt 说。（全文分 1 个小节展开。）

---

《The Story of Grafana》记录了这段流星般的旅程。经过一年的制作，《The Story of Grafana》是一部四集纪录片，深入 Grafana 的起源故事 —— 它始于一位只想把时间序列数据可视化的工程师，最终成长为一个繁荣的开源项目，在全球拥有超过 2000 万用户的社区。

这部 Grafana 纪录片包含 20 多场访谈，包括 Ödegaard 及其 Grafana Labs 联合创始人 Raj Dutt、Anthony Woods；早期 Grafana 工程师 Carl Bergquist 与 Daniel Lee；以及来自全球开源社区中做出贡献、并持续塑造 Grafana 的其他声音。

「能见到一些对 Grafana 成功最具影响力的贡献者是一种享受，能参与讲述他们的故事是一种荣幸，」Grafana Labs 视频制作人 Collins Pace 说 —— 他担任这部 Grafana 纪录片的导演、制片与剪辑。

## 关于这部 Grafana 纪录片

第一集《Democratize Metrics》回顾了 Grafana 的早期岁月：从 Torkel 在 2013 年假期里最初连续 14 天提交代码，到 2015 年首届 GrafanaCON。

在接下来三周里，我们将陆续发布《The Story of Grafana》纪录片的更多集数，聚焦我们的社区、开源的商业逻辑，以及驱动未来十年及更远的创新。

（另外，你还会学到一些 Grafana 民间传说，比如 Grafana 这个名字从何而来，以及「night sandwich」背后的故事。）

「我在 Grafana 上工作了很长时间，但这段经历难以置信，」Ödegaard 说。「某种意义上什么都没怎么变。我几乎每天醒来还是做 Grafana —— 修 bug、看 PR、审 issue。」

但当你看到这个项目的规模、支持它的社区，以及人们做出来去做各种事的那些动态 dashboard —— 从监控 [NASA 火箭发射](https://grafana.com/blog/2023/09/26/celebrating-grafana-10-top-10-oh-my-grafana-dashboard-moments-of-the-decade/?pg=the-story-of-grafana-documentary-celebrating-oss-community-and-innovation&plcmt=in-text#6-nasa-launch-2022) 到[照顾一条宠物蟒蛇](https://grafana.com/blog/2022/09/09/monitoring-a-pet-python-with-grafana/?pg=the-story-of-grafana-documentary-celebrating-oss-community-and-innovation&plcmt=in-text) —— 毫无疑问 Grafana 早就不只是一个可视化工具了。

正如 Grafana Labs 首席工程师 Carl Berquist 所说：「这是一场文化革命。」

下图示意这部四集纪录片的时间线覆盖：

```
  2013 ────────────────────────────────────────────────▶ 2023
    │                                                      │
    │  12/05 第一次 commit                                  │
    │     │                                                │
    │     ▼                                                │
    │  ┌──────────────────┐                                │
    │  │ EP1              │  早期岁月                       │
    │  │ Democratize      │  · 假期里 14 天连续提交          │
    │  │ Metrics          │  · 2015 首届 GrafanaCON        │
    │  └──────────────────┘                                │
    │           │                                          │
    │           ▼                                          │
    │  ┌──────────────────┐  ┌──────────────────┐          │
    │  │ EP2              │  │ EP3              │          │
    │  │ 社区              │  │ 开源的商业逻辑     │          │
    │  └──────────────────┘  └──────────────────┘          │
    │           │                                          │
    │           ▼                                          │
    │  ┌──────────────────────────────────────┐            │
    │  │ EP4  下一个十年及更远的创新             │            │
    │  └──────────────────────────────────────┘            │
    │                                                      │
    └──── 20+ 场访谈：创始人 / 早期工程师 / 社区贡献者 ──────┘
```

四集分别对应「起源 → 社区 → 商业 → 未来」，构成从个人项目到生态的完整叙事弧。

> 💡 **译注**：「Democratize Metrics」（指标民主化）是 Grafana 早期的一句口号式表达，指让非专业运维人员也能自己看数据、自己搭 dashboard，而不必排队等数据团队出报表。这与后文 Carl Berquist 说的「文化革命」是同一件事的两个面向：技术上把查询与渲染解耦，组织上把看数据的权力下放。

---

## 总结

**关键结论**

- 2013 年 12 月 5 日，Torkel Ödegaard 在 GitHub 上为一个个人项目做了第一次提交，这个项目后来成为了 Grafana
- 在接下来三周里，我们将陆续发布《The Story of Grafana》纪录片的更多集数，聚焦我们的社区、开源的商业逻辑，以及驱动未来十年及更远的创新
- 《The Story of Grafana》记录了这段流星般的旅程

**行文脉络**

- 关于这部 Grafana 纪录片

*（本段由正文结构与核心要点自动整理。）*
