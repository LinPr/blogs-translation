# 来自纽约现场：ObservabilityCON 2022 来了！

> 原文标题：Live from New York, it’s ObservabilityCON 2022!
> 原文链接：https://grafana.com/blog/live-from-new-york-its-observabilitycon-2022/
> 发布日期：2022-08-27

---

## 核心要点

- ObservabilityCON 2022 从线上搬到线下，**11 月 1–2 日**在纽约市举办，这是这场开源可观测性会议首次线下举行。
- 11 月 1 日是可选的工作坊（dashboarding 实战为主），11 月 2 日是正式议程：主题演讲、技术专场、用户案例、现场 demo 与「Ask the Experts」咨询台。
- 主题演讲由 Grafana Labs 技术 VP Tom Wilkie 及团队带来，聚焦开源可观测性的最新进展。
- 技术专场覆盖指标成本治理、Grafana k6 性能测试，以及 Grafana、Loki、Tempo、Mimir 的最新更新。
- 现场可以免费获得 **LGTM 栈（Loki-Grafana-Tempo-Mimir）**维护者的一对一技术建议。
- 席位「极为有限」，早鸟折扣窗口很短；演讲征集的截止日期是 **9 月 9 日**，时长 30 分钟。

## 导读

这是一篇活动公告，但信息密度不高——真正值得记的是三条硬信息：时间（11 月 1–2 日）、地点（纽约）、以及两个会过期的截止日期（早鸟注册与 9 月 9 日的演讲征集）。文中列出的议程也顺带透露了 Grafana Labs 在 2022 年下半年想强调的技术重点：指标成本、k6 性能测试，和 LGTM 四件套的更新。如果你在评估要不要去，或者只是想跟进这些议题，下面这段逐段的公告原文加上最后的总结足够用。

---

消息要传开了……ObservabilityCON 2022 要来纽约了！

没错，这场首屈一指的开源可观测性会议，终于要从虚拟世界走进物理世界。**11 月 1–2 日**，我们将在纽约市[现场举办 ObservabilityCON 2022](https://grafana.com/about/events/observabilitycon/2022/)。

ObservabilityCON 2022 所有活动的席位都极为有限，早鸟折扣价只在一个非常短的时间窗口内提供。[现在就登记](https://grafana.com/about/events/observabilitycon/2022/#register)，我们会把你放进一份特别名单，注册一开放就第一时间通知你。

## 可以期待什么：ObservabilityCON 2022 议程亮点

今年，ObservabilityCON 将包含一个下午的工作坊，随后是一整天的线下技术演讲、动手 demo 和专家建议。

11 月 1 日会有可选的工作坊，你可以在主活动之前磨炼 dashboard 技能，向开源可观测性社区里最优秀的人学习。

ObservabilityCON 的正式议程在 11 月 2 日，全天安排得满满当当：demo、技术深度解析、社区成功案例，以及大量在 Grafana Labs「Ask the Experts」展台把你的可观测性问题问清楚的机会。下面是部分预告：

- **ObservabilityCON 主题演讲**：Grafana Labs 技术 VP Tom Wilkie 及团队，讲开源可观测性的最新进展。
- **技术专场**：专家分享如何驯服不断上涨的指标成本、用 [Grafana k6](https://k6.io/) 做性能测试，以及 [Grafana](https://grafana.com/oss/grafana)、[Grafana Loki](https://grafana.com/oss/loki/)、[Grafana Tempo](https://grafana.com/oss/tempo/)、[Grafana Mimir](https://grafana.com/oss/mimir/) 的全部最新更新。
- **用户成功案例**：充满专家在各自可观测性旅程中总结出的宝贵经验。
- **免费技术咨询**：在 Ask the Experts 展台，向 Grafana LGTM 栈（Loki-Grafana-Tempo-Mimir）的维护者当面提问。
- **互动 demo**：亲手试用新的可观测性工具，看 Grafana Labs 的最新创新。

整个 ObservabilityCON 期间，你会听到业界领袖谈开源可观测性将走向何方，技术专家分享达成业务目标的最佳实践与新方法，你还会（面对面地！）认识这个充满活力的开源社区。

离开今年的 ObservabilityCON 时，你会带着可以落地的新策略，也会被那些用 [Grafana Labs 的「大帐篷」](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx#.Yv5qfxzMLIV)思路在可观测性上取胜的社区成员所鼓舞——把彼此割裂的数据源汇聚到一个可组合的可观测性平台上。

## 申请在 ObservabilityCON 2022 演讲

如果你和你的团队最近解决了某些可观测性难题，或在 SLO 管理、负载测试这类主题上有最佳实践可以分享，欢迎申请在纽约的 ObservabilityCON 2022 上向社区做 30 分钟的演讲。

[演讲申请](https://grafana-labs.typeform.com/to/Wf7fDb5i)现已开放，截止到 **9 月 9 日**，面向现场观众。

> 💡 **译注**：这篇公告里有两处值得留意的信号，而不是单纯的活动宣传。一是议程选题——「驯服上涨的指标成本」被单独列为一个技术专场，说明 cardinality / 指标成本在 2022 年已经是客户最痛的问题之一，这也解释了此后 Grafana Cloud 在 Adaptive Metrics 上的投入方向。二是「大帐篷」（big tent）这个提法：它指的是 Grafana Labs 不要求用户把所有数据迁到自家后端，而是通过统一查询层把 Prometheus、Loki、Tempo、Mimir 乃至外部数据源拼成一个平台——这才是「可组合」在商业上的含义，也是它和「全家桶式」厂商的核心分歧。

记好日程（并[登记](https://grafana.com/about/events/observabilitycon/2022/#register)以便注册开放时收到通知），因为你会想参与其中：ObservabilityCON 要来纽约了——我们迫不及待想在那里见到你。

---

## 总结

- **时间地点是硬信息**：11 月 1 日工作坊（可选）、11 月 2 日正式议程，纽约市线下举行，为期两天。
- **两个会过期的截止日期**：早鸟折扣窗口很短，演讲征集截止 9 月 9 日；这两件事都需要提前动作，错过就只能等下一届。
- **议程透露了技术重点**：指标成本治理、k6 性能测试、Grafana/Loki/Tempo/Mimir 更新——这三块基本就是 Grafana Labs 2022 年下半年的产品叙事。
- **现场价值在「人」而不在「内容」**：Ask the Experts 展台能直接问到 LGTM 栈维护者，这是录播视频给不了的；如果只为听演讲，事后看录像成本更低。
- **「大帐篷」是这篇公告里唯一有长期价值的概念**：它解释了这个平台为什么强调「可组合」而不是「统一存储」。
