# KubeCon + CNC Europe 同场活动深度解读：Observability Day Europe

> 原文标题：KubeCon + CNC Europe co-located event deep dive: Observability Day Europe
> 原文链接：https://www.cncf.io/blog/2024/02/20/kubecon-cnc-europe-co-located-event-deep-dive-observability-day-europe/
> 发布日期：2024-02-20

---

## 核心要点

- Observability Day Europe 于 2024 年 3 月 19 日在巴黎举行，作为 KubeCon + CloudNativeCon Europe 的同场活动（co-located event）。
- 2024 年是该活动规模最大的一届，首次开设两条 track，演讲数量翻倍。
- 主题集中在 OpenTelemetry（OTel）、Prometheus、Fluent 与 eBPF 等新兴可观测性技术，并配大量最终用户案例。
- 议程刻意做成「不用二选一」：关注 Prometheus 和关注 OTel 的听众不必在两条线之间取舍，因为 deep dive 与入门演讲都有。
- 午餐时段设置 talk tables，模拟「birds of a feather」式的非正式交流；维护者到场，是参与贡献的入口。

## 导读

这是一篇活动宣传稿，但里面藏着一个有用的判断：云原生生态早就不是「只有 Kubernetes」了。随着 OpenTelemetry、Prometheus、Fluent 的爆发式增长，可观测性已经成为云原生系统的核心能力，而 Observability Day 就是围绕这一点长出来的同场活动。作者是本届联席主席之一，他在文中回答了四个很实际的问题：谁该来、今年有什么不同、一天怎么安排、需不需要提前做功课。如果你在评估要不要把可观测性当作一项「一等公民」的平台能力来投入，这篇的时间地点与议程结构就是最直接的决策依据。

---

活动将于 2024 年 3 月 19 日在巴黎举行。

*联席主席：Austin Parker 与 Eduardo Silva*

[Observability Day Europe](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/observability-day/#about) 是一个让人兴奋的提醒：云原生生态早已成长到超出 Kubernetes 的范围。OpenTelemetry（OTel）、Prometheus、Fluent 这类项目经历了爆发式增长，如今可观测性显然是云原生系统的核心能力。如果你一直想弄清楚如何让可观测性成为云原生战略中一等公民的一部分，这场活动就是为你准备的。

## 哪些人参加 Observability Day Europe 收获最大？

站点可靠性工程师（SRE）、运维从业者、平台工程师，以及任何正在构建云原生平台的人，都能在这一天的议程里找到足够多的兴趣点。此外，编写云原生软件的开发者同样会从参会中受益。

## 今年有什么新的、不同的？

这是迄今规模最大的一届 Observability Day！今年我们开设了两条 track，意味着演讲数量是往年的两倍。你会听到大量关于新兴可观测性技术的内容，包括 Prometheus、Fluent、OTel 和 eBPF。同时请准备好迎接许多最终用户故事——我们认为，听到处于可观测性旅程不同阶段的组织现身说法，是非常重要的。

## 这一天会是什么样？

节奏会很快，开场是可观测性各项目的进展更新、重要版本发布和路线图信息。我们在排议程时刻意做了设计：无论你的关注点是 Prometheus 还是 OTel，都不必在两者之间做选择。当然还会有 lightning talk，以及午餐时段的 talk tables，让参会者可以就刚学到的东西进行即兴交流。可以把它理解成「birds of a feather」式的社交。

> 💡 **译注**：为什么「不用二选一」值得主席专门写一段？因为双 track 会议最常见的问题是 track 之间时间冲突——对同时用 Prometheus 和 OTel 的人来说，这正是痛点。OTel 与 Prometheus 在 2024 年正处于互操作的交汇点上（OTel 采集、Prometheus 存储/查询的分工在成型），把两者的 deep dive 错开排期，实际上是在承认「这两个栈已经需要一起看」这一现实。

## 我需要提前做点功课吗？

当然，熟悉 OTel 和 Prometheus 的现状总是好的，但我们保证演讲者会交代好上下文，不会满口术语地东拉西扯。如果你只是听说过可观测性、刚刚起步，这些演讲也能让你有所收获——我们会同时安排 deep dive 和入门级演讲。另外，如果你有兴趣为这些项目做贡献，这也是一个好去处，因为会有很多维护者到场演讲和参会。

## 想找社区？

我们对 Observability Day Europe 的成长感到非常兴奋。没有社区积极的反馈，这件事不可能实现。

*本文由联席主席 Austin Parker 撰写。他从未去过巴黎，正期待着做些标志性的事：塞纳河游船，以及享受美酒、奶酪和云原生社区。*

CTA：现在报名 KubeCon + CloudNativeCon Paris 2024 还不算晚。详细信息见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)！

## 总结

- **可观测性已从「附属能力」变成「独立议程」**：Observability Day 能撑起双 track，本身就是生态成熟度的度量；它的存在前提是 OTel、Prometheus、Fluent 这些项目各自都有了足够深的实践话题。
- **规模信号**：双 track、演讲数量翻倍、新增大量最终用户故事，说明投稿量与社区参与度都上了一个台阶。
- **排期即表态**：明确承诺「关注 Prometheus 与关注 OTel 的听众不必二选一」，反映的是这两套栈正在合流，而不是互斥。
- **门槛被有意压低**：deep dive 与入门演讲并存、演讲者被要求交代上下文，意味着不需要预先精读规范就能听懂。
- **落地的价值点**：talk tables 与非正式交流被放在议程里，对想找维护者、想参与贡献的人来说，这类活动的实际收益往往不在演讲厅里。
- 一句话：如果你在 2024 年把可观测性当作平台的一等能力来建设，这场巴黎的同场活动提供了半天内对齐项目现状与社区节奏的机会。
