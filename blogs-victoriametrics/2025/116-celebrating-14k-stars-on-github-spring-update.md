# 庆祝 GitHub 14K Star：春季更新

> 原文标题：Celebrating 14K Stars on GitHub: Spring Update
> 原文链接：https://victoriametrics.com/blog/celebrating-14k-stars-on-github-spring-update/
> 发布日期：2025-05-21

---


## 核心要点

- 2. 我们将首次举办「功能与社区电话会议（Features & Community Call）」
- 3. 我们传统的 VictoriaMetrics 线上见面会将于 6 月 19 日举办，届时会讨论产品与路线图更新
- 也为下一个 10,000 star！
- 线上社区见面会，聊了第一季度产品中实现的新酷功能
- victoriametrics

## 导读

看到 VictoriaMetrics 产品在全球工程师中如此受欢迎，真是太棒了：就在一年多以前我们达到 10K star，而随着 VictoriaLogs 的普及，star 数现在已超过 14K。我们不把这些 GitHub Star 里程碑当作理所当然：看到这些数字在社区用户的推动下自然增长，感觉很棒。非常感谢大家！（全文分 2 个小节展开。）

---

## 这个春天还发生了什么有趣的事？

### 很酷的新功能

- 想理解你的数据复杂度与读取模式是否匹配？VictoriaMetrics 的 [Cardinality Explorer](https://docs.victoriametrics.com/victoriametrics/#cardinality-explorer) 是理解已存数据及其对资源使用影响的有用工具。在最新更新中，我们把[跟踪指标名使用情况](https://docs.victoriametrics.com/victoriametrics/#track-ingested-metrics-usage)（也就是 unused metrics）的功能与基数结合了起来。现在你可以看到哪些指标拥有最多的 time series，同时还能看到它们出现在查询中的次数。
- 自从我们发布两个 MCP server 之后，VictoriaMetrics 与 VictoriaLogs 对新手更友好了：[mcp-victoriametrics](https://github.com/VictoriaMetrics-Community/mcp-victoriametrics) 与 [mcp-victorialogs](https://github.com/VictoriaMetrics-Community/mcp-victorialogs)。它为在你的 VictoriaLogs 实例里管理日志、可观测性与调试任务提供了完整接口，同时为工程师与工具（以及想深入探索的人）提供了高级自动化与交互能力。
- 看看 VictoriaMetrics Cloud 的新功能：为更好协作而重构的 Organizations 功能、无缝的 OpenTelemetry 集成、强大的新 Explore 标签页，以及增强自动化与控制的新 API 端点，还有大量基于你们宝贵反馈的改进。[详情见这篇文章](https://victoriametrics.com/blog/q1-2025-whats-new-victoriametrics-cloud/)。

### 我们的团队在路上，也在线上与用户交流

- VictoriaMetrics 赞助了 SCaLE22x——北美最大的社区运营开源与自由软件大会。我们很享受与社区聊开源、监控、可观测性、golang……以及我们最爱的那些话题！没有人是空手走的，贴纸管够 😎

- 我们举办了今年第一场 VictoriaMetrics 线上社区见面会，聊了第一季度产品中实现的新酷功能。
  回放已发布在我们的 [YouTube 频道](https://www.youtube.com/@victoriametrics/videos)，别错过 Natan Yellin 的精彩演示：[用 AI + VictoriaMetrics 回答开发者问题](https://www.youtube.com/watch?v=33z8e6ZEeWk&list=PLXT8DSiuv5yl47-tv4Tl1Uty6nLNX6ar1&index=14)！

- 我们的产品有很多有趣但不为人知的功能，所以今年[我们启动并举办了四场 VictoriaMetrics Tech Talk 系列](https://www.youtube.com/watch?v=deDo_keTxjs&list=PLXT8DSiuv5ymWbr02i0rqcGimDppvdre5&index=4)——线上分享，你可以看到 VictoriaMetrics 在 blackbox 监控中如何工作、探索 VictoriaLogs 如何让日志管理变得轻松，等等。
- 很高兴在 KubeCon 2025 与大家见面、听到你们的反馈、讨论开源可观测性！我们非常兴奋地分享了 VictoriaMetrics 与 VictoriaLogs 的最新创新，并与社区重新连接——尤其是在 KubeCon Salt Lake City 2024 之后。KubeCon 一直是与社区交流开源方案、探讨如何支持你们监控与可观测性目标的绝佳机会。[观看精彩集锦](https://youtu.be/0pZ1kEIupI4)，今年秋天 KubeCon NA 见！

## 展望未来

近期还有几场有意思的活动。

1. 别错过第 5 期 Tech Talks：[「精通 vmalert：有效告警的最佳实践」](https://www.youtube.com/watch?v=zpjBSZ8TkGU)，就在本周举办。
2. 我们将首次举办[「功能与社区电话会议（Features & Community Call）」](https://www.youtube.com/watch?v=yfNa9cvUAVQ)。我们会聊新功能与改进，并回答社区里有趣和常见的问题。

3. 我们传统的 [VictoriaMetrics 线上见面会将于 6 月 19 日举办](https://youtube.com/live/Y8OG1JnEKA0)，届时会讨论产品与路线图更新。别错过 Eric Deleforterie 分享他在公司内采用 VictoriaMetrics 产品的故事，以及 Alexander Marshalov 关于用 MCP server 操作 VictoriaMetrics 的演示！

我们对旅程的下一章感到兴奋——当然，也为下一个 10,000 star！

下图梳理这个春天的进展与接下来的安排：

```
  ┌────────────────────────── 2025 春季 ──────────────────────────┐
  │  GitHub Stars                              10K ──▶ 14K+        │
  │                                              （VictoriaLogs   │
  │                                                带动增长）      │
  │                                                                │
  │  产品                                                          │
  │  · Cardinality Explorer：基数 + 指标名使用次数合并            │
  │  · MCP server：mcp-victoriametrics / mcp-victorialogs          │
  │  · Cloud：Organizations / OTel / Explore / API                 │
  │                                                                │
  │  社区活动                                                      │
  │  · SCaLE22x 赞助        · 首场线上社区见面会                   │
  │  · 4 场 Tech Talk       · KubeCon 2025                         │
  └────────────────────────────────────────────────────────────────┘
                              │
                              ▼
  ┌────────────────────────── 接下来 ─────────────────────────────┐
  │  1. Tech Talk #5  vmalert 告警最佳实践                         │
  │  2. 首次 Features & Community Call                             │
  │  3. 6/19 线上见面会：路线图 + 用户案例 + MCP 演示              │
  └────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：Cardinality Explorer 里的「基数」（cardinality）指的是 time series 的总数量，即 `指标名 × 各标签值组合` 的数量；它与内存占用、索引大小、查询耗时几乎成正比，是 Prometheus 类系统最常见的成本来源。文中提到把「unused metrics（从未被查询过的指标）」与基数结合，意义在于：一个高基数指标如果从没被任何查询或规则用到，那它就是纯粹的成本浪费，可以安全删除或降采样。

- [github](https://victoriametrics.com/blog/tags/github/)
- [stars](https://victoriametrics.com/blog/tags/stars/)
- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [victorialogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [achievements](https://victoriametrics.com/blog/tags/achievements/)

---

## 总结

**关键结论**

- 2. 我们将首次举办「功能与社区电话会议（Features & Community Call）」
- 3. 我们传统的 VictoriaMetrics 线上见面会将于 6 月 19 日举办，届时会讨论产品与路线图更新
- 也为下一个 10,000 star！

**行文脉络**

- 这个春天还发生了什么有趣的事？
- 展望未来

*（本段由正文结构与核心要点自动整理。）*
