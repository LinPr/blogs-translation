# 《The Story of Grafana》纪录片：代码背后的社区

> 原文标题：‘The Story of Grafana’ documentary: The community behind the code
> 原文链接：https://grafana.com/blog/the-story-of-grafana-documentary-the-community-behind-the-code/
> 发布日期：2023-12-13

---


## 核心要点

- 1. 工程师在产品特性揭晓时集体起立、大声欢呼
- 2. 在行业会议上人们排起长队只为见你一面
- 3. 每次发版，社交媒体通知就把你的手机刷爆
- 今天，Grafana 社区有超过 2,000 名贡献者，他们乐于提 PR、试新东西，甚至 —— 没错 —— 一起把事情搞坏
- 当社区想要一个 AWS CloudWatch 数据源时，2015 年站出来的是社区成员

## 导读

1. 工程师在产品特性揭晓时集体起立、大声欢呼；2. 在行业会议上人们排起长队只为见你一面；3. 每次发版，社交媒体通知就把你的手机刷爆。全文分 1 个小节展开。

---

你如何知道自己的开源项目被社区热情地接纳了？

1. 工程师在产品特性揭晓时集体起立、大声欢呼。
2. 在行业会议上人们排起长队只为见你一面。
3. 每次发版，社交媒体通知就把你的手机刷爆。

如果你是 Grafana 创始人 [Torkel Ödegaard](mailto:torkel@grafana.com)，答案是 D）以上全是。

在《The Story of Grafana》纪录片的第二集中，我们探索 Grafana 开源社区的力量，听早期贡献者讲述他们做过的事 —— 从修正拼写错误，到为 OpenTSDB 构建数据库支持，再到启发我们「大帐篷」（big tent）理念 —— 这一理念主张在更广的生态中促进互操作性。

「过去十年里有不少人一直以多种方式处在核心圈子里，即使他们并不在 Grafana Labs 工作，」Grafana Labs CEO 兼联合创始人 Raj Dutt 说。「我希望他们对自己参与过的这一段感到自豪。」

Grafana 把不同的数据源聚到一起，而开源项目把世界各地的开发者聚到一起。今天，Grafana 社区有超过 2,000 名贡献者，他们乐于提 PR、试新东西，甚至 —— 没错 —— 一起把事情搞坏。

「每当我有问题，或者有个我和 Grafana 都没试过的想法，我们总想一起去试试，」Volkov Labs CEO 兼创始人 Mikhail Volkov 说。「借助社区的力量，你可以用 Grafana 做任何你想做的事。」

当社区想要一个 AWS CloudWatch 数据源时，2015 年站出来的是社区成员。「这是我第一次给 Grafana 这样的大型 OSS 项目做贡献，」GREE, Inc. 首席工程师 Mitsuhiro Tanda 说。「社区聚到一起共同讨论。一起把东西建起来的感觉非常好。这是一种非常 Grafana 式的社区形态。」

今天依然如此。「我看到、并且真正享受的是，最开始回复我的那些人，他们依然很活跃。他们依然在回复，」O11y 首席软件架构师兼联合创始人 Julien Pivotto 说。「看到人们如此长久地坚守一个项目，真的很了不起…… 这说明有一些东西超越了代码本身。」

## 关于《The Story of Grafana》纪录片

经过一年的制作，《The Story of Grafana》是一部四集纪录片，深入 Grafana 的起源故事 —— 它始于一位只想把时间序列数据可视化的工程师，最终成长为一个繁荣的开源社区，在全球拥有超过 2000 万用户。

这部 Grafana 纪录片包含 20 多场访谈，包括 Grafana Labs 的联合创始人们；早期 Grafana 工程师 Carl Bergquist 与 Daniel Lee；以及来自全球开源社区中做出贡献、并持续塑造 Grafana 的其他声音。

第一集[《Democratize Metrics》](https://grafana.com/blog/2023/12/05/the-story-of-grafana-documentary-celebrating-oss-community-and-innovation/?pg=the-story-of-grafana-documentary-the-community-behind-the-code&plcmt=in-text)回顾了 Grafana 的早期岁月：从 Torkel 在 2013 年假期里最初连续 14 天提交代码，到 2015 年首届 GrafanaCON。在接下来两周里，我们将发布《The Story of Grafana》纪录片的更多集数，还将聚焦开源的商业逻辑，以及驱动未来十年及更远的创新。

你可以在[我们的 YouTube 频道](https://www.youtube.com/channel/UCYCwgQAMm9sTJv0rgwQLCxw)观看《The Story of Grafana》纪录片的全部集数。

下图示意本集出现的几位社区贡献者与他们的切入点：

```
  ┌─────────────────────────────────────────────────────────────┐
  │  社区贡献的不同深度                                          │
  ├─────────────────────────────────────────────────────────────┤
  │  修拼写错误              ← 最低门槛，但也是入口              │
  │        │                                                    │
  │        ▼                                                    │
  │  为 OpenTSDB 加数据库支持 ← 填补产品缺口                     │
  │        │                                                    │
  │        ▼                                                    │
  │  2015 年社区自建 AWS CloudWatch 数据源                        │
  │  （Mitsuhiro Tanda，GREE）                                   │
  │        │                                                    │
  │        ▼                                                    │
  │  启发「big tent」理念     ← 影响产品哲学                     │
  │  （Mikhail Volkov / Julien Pivotto 见证长期活跃）             │
  └─────────────────────────────────────────────────────────────┘
```

从修 typo 到影响产品哲学，贡献的深度跨度很大，但入口始终是同一个：看到缺口就动手补。

> 💡 **译注**：「big tent」（大帐篷）是 Grafana 的核心理念之一，指不要求用户把所有数据都迁进某一个数据库，而是让 Grafana 作为统一查询与可视化层，接纳 Prometheus、Loki、Tempo、Mimir、Elasticsearch、PostgreSQL 等异构数据源共存。这也是它被社区称作「数据源越多越有用」的原因 —— 每接入一个新数据源，整张帐篷对所有人就更有价值。

*社区是 Grafana 的核心。现在就来了解如何[加入我们热情且不断壮大的社区](https://grafana.com/community/?pg=the-story-of-grafana-documentary-the-community-behind-the-code&plcmt=in-text)。*

---

## 总结

**关键结论**

- 1. 工程师在产品特性揭晓时集体起立、大声欢呼
- 2. 在行业会议上人们排起长队只为见你一面
- 3. 每次发版，社交媒体通知就把你的手机刷爆

**行文脉络**

- 关于《The Story of Grafana》纪录片

*（本段由正文结构与核心要点自动整理。）*
