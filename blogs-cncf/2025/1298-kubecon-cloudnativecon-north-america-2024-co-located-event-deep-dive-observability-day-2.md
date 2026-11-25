# KubeCon + CloudNativeCon North America 2025 同址活动深度介绍：Observability Day

> 原文标题：KubeCon + CloudNativeCon North America 2025 Co-Located Event Deep Dive: Observability Day
> 原文链接：https://www.cncf.io/blog/2025/09/19/kubecon-cloudnativecon-north-america-2024-co-located-event-deep-dive-observability-day-2/
> 发布日期：2025-09-19

---

## 核心要点

- Observability Day 起源于 **KubeCon Europe 2022（瓦伦西亚）的 FluentCon**，随后在 **KubeCon North America 2022** 扩展为 Open Observability Day，最终在 CNCF 协作下正式定名 Observability Day。
- 2025 年的定位是「社区驱动」的全天活动，主角是 Prometheus、Fluent Bit、Jaeger、Thanos 与 OpenTelemetry 五个项目的 maintainer 与终端用户。
- 今年内容变化的关键词是**广度与深度**：真实规模化挑战、成本友好的监控策略，以及 AI 可观测性这类新前沿。
- 关注重点是 **OpenTelemetry in action**——从快速落地模式到电信、移动端与企业系统中的进阶用例，并有 panel 与 lightning talk 提供坦诚的「什么在生产里行不通」。
- 全天节奏固定：开场致辞 + 项目更新 → 深度分享 / 案例 / panel → 下午终端用户实战 → 互动 panel 与闪电演讲 → 社区复盘收尾。
- 作者建议的准备工作很轻：了解 CNCF 可观测性版图、带上真实问题、补一点 OTel 基础、提前挑好议程。

## 导读

这是 CNCF 官方博客对 Observability Day 的深度介绍，由三位联合主席共同署名。文章把这场活动的来龙去脉讲清楚了：从只服务 Fluentd/Fluent Bit 的 FluentCon，一步步扩成覆盖整个 CNCF 可观测性项目的全天活动。今年特别强调两件事——真实的规模化与成本问题，以及 OpenTelemetry 在生产里的实际用法，并留了空间讨论「哪些做法其实不奏效」。如果你想判断这一天值不值得排进行程，看第三节「今年有什么不同」就够。

---

[Observability Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/observability-day/?ajs_aid=b4cbcea8-db3a-48a5-b9ca-81b8469a1e6a) 的根可以追溯到瓦伦西亚的 KubeCon Europe 2022，当时我们办了一场名叫 FluentCon 的同址活动，专门服务 Fluentd 与 Fluent Bit 两个项目。那次聚会很成功，社区反馈让我们清楚地看到：在 KubeCon 上，我们可以用更大的方式服务整个可观测性领域。为了实现这一点，我们扩展了关注范围，并邀请其他 CNCF 项目加入。

仅仅几个月后，在 KubeCon + CloudNativeCon North America 2022 上，我们推出了 Open Observability Day，把 Jaeger、Fluentd、Thanos、Prometheus 和 OpenTelemetry 等项目的 maintainer 与社区成员聚在一起。反响极为正面，很快大家就明白这件事需要演化成更正式、更有结构的形式。在与 CNCF 紧密合作下，这个愿景成为现实——Observability Day 正式诞生。

## **你希望参会者从这场活动里得到什么？**

我们希望参会者知道，Observability Day 是一场社区驱动的聚会：实践者、终端用户和项目 maintainer 聚到一起，共同塑造可观测性的未来。它不关乎某一个工具或某一个项目，而关乎互相学习、分享最佳实践，以及探索 CNCF 生态如何协同解决真实世界的难题。

无论你是刚接触可观测性，还是深度参与 Prometheus、Fluent Bit、Jaeger、Thanos、OpenTelemetry 这类项目，你离场时都会带走实用的洞察、有价值的人脉，以及对这一领域走向更清晰的判断。最重要的是，这是你直接接触「每天在用的工具背后那群人」的机会。

## **今年有什么新的、不一样的东西？**

今年新的地方在于社区驱动内容的广度与深度。Observability Day 2025 把 CNCF 项目放在正中央，maintainer 与实践者分享最新更新和经验教训。你会看到不止于理论的分享——覆盖真实的规模化挑战、成本高效的监控策略，以及 AI 可观测性这类新前沿。

对 **OpenTelemetry in action** 的强调也更强了：从快速采用的模式，到电信、移动端与企业系统中的进阶用例。Panel 和闪电演讲把多元的声音聚在一起，给新兴项目留出空间，也留出坦诚讨论「生产里到底什么行得通、什么行不通」的余地。

简而言之，今年的活动是为了帮社区把跨项目的点连起来、从真实经验里学习，并一起塑造可观测性的未来。

> 💡 **译注**：议程里专门留位置讲「什么行不通」，是这类社区会议最有价值的部分之一。可观测性落地最大的成本往往不是采集，而是**基数（cardinality）与存储**——标签设计不当、指标维度爆炸、日志无限留存，这些坑在厂商 demo 里永远不会出现。只有终端用户愿意公开讲自己的翻车经验，后来者才能提前避坑。

## **这一天会是什么样？**

Observability Day 是一场全天、社区驱动的聚会，聚焦 CNCF 可观测性项目与真实世界的实践。议程从开场致辞和项目更新开始，然后进入深度分享、案例研究与 panel 的混合，覆盖从 OpenTelemetry 规模化到成本、性能与 AI 可观测性的全部话题。

下午的场次突出终端用户和贡献者的实战教训，随后是互动 panel 与闪电演讲，展示正在冒头的新想法。一天以社区复盘收尾，让参会者带着新鲜的洞察和新的连接继续往前走。

## **我需要先做功课吗？**

参会者不需要繁重准备，但一点底子会让体验更有价值。我们建议：

- 过一遍 CNCF 可观测性版图——熟悉 Prometheus、Fluent Bit、Jaeger、Thanos、OpenTelemetry 这些项目，因为很多场次会深入它们。
- 带上真实的问题或挑战——panel 和社区讨论是直接向 maintainer 与实践者请教实操建议的好地方。
- 了解一下 OpenTelemetry 基础——很多分享会讲 OTel 的采用与用例，有基本概念会更容易跟上。
- 扫一遍议程——提前挑出和你工作最相关的场次，别错过对你最重要的那些。

最重要的是，带着连接、分享经验和向社区学习的心态来——这一天的真正价值正来自这里。

## **认识你的社区！**

Observability Day 的核心是社区与协作。这里是 maintainer、实践者和终端用户唯一能聚在一起互相学习、分享来自一线的坦诚经验、并影响 CNCF 可观测性项目未来的地方。

无论你是为了技术深度、项目更新，还是单纯想和面对同样挑战的人交流，这场活动都同时提供实用干货和有意义的连接。我们很期待看到这一天的对话与想法如何扩散到更广的社区。

希望今年你能来参加 [Observability Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/observability-day/?ajs_aid=b4cbcea8-db3a-48a5-b9ca-81b8469a1e6a)！

---

## 总结

- **谱系清晰**：FluentCon（KubeCon EU 2022）→ Open Observability Day（KubeCon NA 2022）→ Observability Day，这条演化路径说明 CNCF 的同址活动是从单一项目社区长成跨项目平台的。
- **内容重心在「生产实况」**：规模化、成本、AI 可观测性三块是今年的新增焦点，而不是又一轮项目功能宣讲。
- **OpenTelemetry 是隐含主线**：五个被点名的项目里有 OTel，电信/移动/企业三类进阶用例也全部围绕 OTel 展开，符合当前生态重心。
- **议程结构可预期**：上午项目更新与深度分享，下午终端用户实战加 panel/闪电演讲，收尾做社区复盘——适合按自己的关注点只挑半天。
- 一句话：如果你在权衡「采集更多」和「花得更少」，这一天的案例分享比任何 benchmark 都更贴近现实。

