# OpenTelemetry 终端用户讨论纪要：2023 年 4 月

> 原文标题：OpenTelemetry End-User Discussions Summary for April 2023
> 原文链接：https://opentelemetry.io/blog/2023/end-user-discussions-04/
> 发布日期：2023-05-18

---

## 核心要点

- 这是 2023 年 4 月的 OpenTelemetry 终端用户讨论小组会议摘要，本月只有亚太地区（APAC）的会议，因 KubeCon EU 会议冲突其他地区未举行
- 讨论采用 Lean Coffee 形式，由参与者投票决定议题
- 核心建议是强调开放标准的价值、使用采样技术降低数据量、利用 Collector 的优化特性，以及从小处着手建立信心
- 主要话题包括：如何在大型组织中推广 OpenTelemetry 的采用、如何在大规模场景下优化可观测性数据成本

## 导读

2023 年 4 月，OpenTelemetry 终端用户小组会议面向亚太（APAC）地区用户召开。由于 KubeCon EU 的缘故，AMER 和 EMEA 场次本月未举行；不过 5 月将恢复全部 3 个地区的会议。（全文分 5 个小节展开。）

---

讨论采用 [Lean Coffee 形式](https://agilecoffee.com/leancoffee/)，受邀者在[这样的 Agile Coffee 看板上](http://agile.coffee/?http_ok#2f83c1c1-918c-4c78-8671-194b2e9d8e54)发布话题，与会者对自己想讨论的话题进行投票。

## 我们讨论了什么

我们谈到了在大组织内部推广 OpenTelemetry 的采用，还讨论了如何在规模上优化可观测性数据。

## 讨论要点

以下是本月讨论的总结。

<i>注：回答由 OTel 社区成员和终端用户根据自身所知提供，并非 OpenTelemetry 的官方建议。</i>

### 在大组织中推广 OpenTelemetry

**问：** 如何在大组织中推广 OpenTelemetry 的采用？

**答：** 在大组织中，第一步是向领导层指出当前可观测性的痛点。拥有一个开源的可观测性标准是有好处的。如果没有统一标准，不同团队之间沟通会非常困难。如果使用 OpenTelemetry，你就不必依赖任何厂商的 agent，并且可以灵活地把数据发送到多个后端。

### 如何在规模上优化可观测性数据？

**问：** 在大组织中，可观测性数据可能达到每天 TB 级，伴随相应的成本。但总有一种感觉：80% 的采集数据是不可用的。没有任何厂商帮助了解哪些数据被访问、以及如何把这种可见性带给发送数据的工程团队。

**答：** 在规模上优化可观测性的一种方式是采样。这里有一篇关于[用 OpenTelemetry 做尾部采样](https://opentelemetry.io/blog/2022/tail-sampling/)的文章。在 SDK 层和 Collector 层都有多种方式可以降低数据量。

> 💡 **译注**：尾部采样（tail sampling）是指在 trace 完整结束后再决定是否保留，能基于整条 trace 的属性做更智能的决策；与之相对的是头部采样（head sampling），在 trace 开始时就决定。

此外，OpenTelemetry Collector 方面也在积极推进相关工作，以更高效地处理规模数据。例如，正在探索使用 [Apache Arrow](https://github.com/open-telemetry/oteps/pull/171) 做序列化以优化网络成本。

另一种在规模上优化可观测性数据的方式是决定你要为未来用途存储多少数据。应当优化数据存储以降低成本。

## 其他重要讨论点

### OpenTelemetry 成熟度模型

**问：** 有没有关于了解在组织内采用 OTel 到达某个成熟度水平的步骤的资料？例如，我应该能到一个团队说"先从 X 开始，然后做 Y 继续推进"。在大企业里，你必须给人们一些东西，让他们理解 OpenTelemetry 的成熟度。

**答：** 对于采用 OpenTelemetry 的团队，好的做法是从最小的改动开始。例如，团队可以从具有自动插桩（auto-instrumentation）支持的语言开始。从小改动中看到价值，能让团队更有信心深入采用 OpenTelemetry。

此外还有若干 OpenTelemetry receiver [可用](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/944d4a82c408d58f9d8ba1a1d4783094301af0de/receiver?from_branch=main)。这些 receiver 帮助收集终端用户已有的遥测数据。例如，[Prometheus receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/c9585747e97d1ba5a0aae3bee72eaf76438951f4/receiver/prometheusreceiver/README.md?from_branch=main) 可以帮助接收 Prometheus 格式的指标数据。利用这些 receiver，你可以开始从应用的不同组件发送遥测数据。

## 会议纪要与录像

如需更深入了解上述话题，请查看：

- [APAC](https://docs.google.com/document/d/1eDYC97LfvE428cpIf3A_hSGirdNzglPurlxgKCmw8o4) 会议纪要

## 加入我们！

如果你有关于在组织内使用 OpenTelemetry 的故事想分享，我们很乐意倾听！分享途径：

- 在 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上加入 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 加入我们每月的[终端用户讨论组电话](https://opentelemetry.io/community/end-user/discussion-group/)
- 加入我们的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 环节
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/954103a7444d691db3967121f0f1cb194af1dccb/README.md#submitting-a-blog-post)上分享你的故事

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [Twitter](https://twitter.com/opentelemetry) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

---

## 总结

**关键结论**

- 这是 2023 年 4 月的 OpenTelemetry 终端用户讨论小组会议摘要，本月只有亚太地区（APAC）的会议，因 KubeCon EU 会议冲突其他地区未举行
- 讨论采用 Lean Coffee 形式，由参与者投票决定议题
- 核心建议是强调开放标准的价值、使用采样技术降低数据量、利用 Collector 的优化特性，以及从小处着手建立信心

**行文脉络**

- 我们讨论了什么
- 讨论要点
- 其他重要讨论点
- 会议纪要与录像
- 加入我们！

*（本段由正文结构与核心要点自动整理。）*
