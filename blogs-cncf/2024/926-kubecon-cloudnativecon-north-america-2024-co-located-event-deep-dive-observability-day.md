# KubeCon + CloudNativeCon 北美 2024 同场活动深度解读：Observability Day

> 原文标题：KubeCon + CloudNativeCon North America 2024 co-located event deep dive: Observability Day
> 原文链接：https://www.cncf.io/blog/2024/09/11/kubecon-cloudnativecon-north-america-2024-co-located-event-deep-dive-observability-day/
> 发布日期：2024-09-11

---

## 核心要点

- Observability Day 于 **2024 年 11 月 12 日**在犹他州盐湖城举办，是 KubeCon 北美站的同场活动，今年**扩到两个会议室**并行技术专场。
- 活动起点是 2022 年瓦伦西亚 KubeCon 欧洲站的 **FluentCon**（只面向 Fluentd / Fluent Bit），同年北美站升级为 **Open Observability Day**，随后在 CNCF 支持下正式定名 Observability Day。
- 议程结构固定：主会场开场 + 各 CNCF 项目 maintainer 的进展更新 → 两个分会场并行技术演讲。
- 面向对象不设门槛：老手和刚入门的人都能听，重点是「别用错工具」而不是工具本身。
- 今年最大的变化是投稿数量与议题均衡度显著提升，而不是形式改动；官方明确表示不需要提前做功课，但建议先看议程排路线。

## 导读

这是一篇同场活动预告，回答三个问题：Observability Day 是从哪来的、这天具体怎么过、值不值得占掉 KubeCon 前一天。三位联合主席（Eduardo Silva、Austin Parker、Anna Kapuscinska）给出的信息很实在：它起源于 2022 年只讲 Fluentd / Fluent Bit 的 FluentCon，因为社区反馈「可观测性要讲的东西远不止日志采集」，才逐步扩成 Open Observability Day、再到今天的 Observability Day。今年的变化不在形式，而在投稿质量——议题覆盖面明显比往年均衡。对参会者来说，这是一次能同时听到 Jaeger、Prometheus、Thanos、OpenTelemetry、Fluentd 等项目 maintainer 直接讲进展的场合，而且是少数明确欢迎提问、鼓励在走廊里继续讨论的活动。

---

*联合主席：Eduardo Silva（Chronosphere）、Austin Parker（Honeycomb）、Anna Kapuscinska（Isovalent at Cisco）*
*2024 年 11 月 12 日*
*犹他州盐湖城*

可观测性是一段旅程，在我们这样多元的生态里，很容易感到困惑，也很容易针对具体问题用错工具。[Observability Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/observability-day/) 是一个开放空间，我们可以一起学习、建立有价值的连接，并塑造可观测性的未来。而且你会惊讶地发现，有多少新项目特性正是在这场活动之后、在走廊里的反馈和讨论中诞生的。

Observability Day 的源头可以追溯到 2022 年瓦伦西亚的 KubeCon 欧洲站，当时我们办了 [FluentCon](https://events.linuxfoundation.org/fluentcon-europe/)，一个只面向 [Fluentd](https://fluentd.org) 和 [Fluent Bit](https://fluentbit.io) 项目的同场活动。那场活动很成功，在收到社区的有价值反馈之后，我们意识到可以在 KubeCon 上为可观测性实践者提供更多内容。为此我们决定拓宽关注点，邀请其他 CNCF 项目加入。

仅仅几个月后，在 2022 年的 KubeCon 北美站，我们推出了 [Open Observability Day](https://events.linuxfoundation.org/open-observability-day-north-america)，把 Jaeger、Fluentd、Thanos、Prometheus 和 OpenTelemetry 等项目的 maintainer 与社区成员聚在一起。活动取得了巨大成功，也让我们清楚看到需要一种更有结构的方式来组织它——于是我们与 [CNCF](https://www.cncf.io/) 紧密合作，Observability Day 就此诞生。

到 2023 和 2024 年，活动自然生长到今天的规模：Observability Day 现在有两个会议室，出席率也很高。

> 💡 **译注**：这个「从单一项目会扩成多项目会」的演化路径值得留意。FluentCon 只讲日志采集，但真实排障时日志、指标、链路是同一件事的三个视角——只优化其中一环，问题依然定位不了。所以活动的扩张不是「凑热闹」，而是承认可观测性的知识必须跨信号组织：你在 Fluent Bit 里配的 parser 决定了日志能不能被正确解析，而它能不能和 trace 关联，又取决于 OpenTelemetry 的 Resource 约定。这类跨项目细节，只有在同一场活动里才能一次问清。

**谁最能从这个活动中获益？**

这场活动适合任何对可观测性感兴趣的人，无论你是经验丰富的实践者还是刚刚入门。如果你正在应对监控的复杂性、在用各种工具、在寻找创新方案，或者只是想多了解可观测性，这场活动对你都有价值。

**今年有什么新内容、有什么不同？**

今年新的、不同的是演讲的多样性与质量。投稿数量之高、议题覆盖之均衡，让我们感到惊喜。这相比往年是显著改善，为参会者提供了更丰富、更多样的学习体验。

**这一天会是什么样子？**

活动将在主会场以联合主席的简短欢迎开场。随后，来自各个 CNCF 项目的 maintainer 会介绍他们的最新进展。之后我们将进入技术专场，在两个专门的会议室同时进行。这样的安排保证了现场动态与参与感，也让参会者有广泛的主题可选。

**我需要提前做功课吗？**

不需要任何特定的准备，但我们强烈建议参会者提前看一下议程，规划好这一天、把各场次的价值吃满——尤其是在两个会议室之间切换的时候。如果你有兴趣与任何一位 Observability Day 的演讲者建立联系，这是绝佳机会！记得在 Slack 或他们偏好的渠道上主动联系，把对话开起来。

**关于这场活动，你还有什么想说的？**

这场活动是为你办的！带着开放的心态来，准备好交换想法、与同行可观测性实践者建立连接。无论你是这个领域的新人还是老手，总有新东西可学、可分享。所以来吧，参与进来，把这次机会用足！🙂

*本文由联合主席提交，他们期待继续帮助建设一个强大的社区。*

[别忘了注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/) KubeCon + CloudNativeCon 北美 2024。

---

## 总结

- **血统清楚**：FluentCon（2022 瓦伦西亚，只管 Fluentd / Fluent Bit）→ Open Observability Day（2022 北美，纳入 Jaeger、Thanos、Prometheus、OpenTelemetry）→ Observability Day（与 CNCF 合作定名、结构化管理）。
- **规模是自然生长出来的**：2023–2024 扩到两个会议室，说明「多信号一起讲」的需求真实存在，而不是主办方单方面加内容。
- **议程节奏值得提前规划**：开场统一听 maintainer 更新，之后两个会场并行——后半段必须做取舍，所以提前看议程不是客套话。
- **参会门槛为零，但收益与准备成正比**：官方说不需要功课，同时建议提前排路线、提前联系演讲者，这两句并不矛盾。
- **它的真正产出在会场之外**：文中明说许多新特性来自活动后走廊里的讨论，这意味着「社交与提问」是这场活动的核心功能之一。
- 一句话：如果你只参加 KubeCon 前一天的一场同场活动，而你的工作是监控、日志或链路追踪，这场是覆盖面最广的选择。
