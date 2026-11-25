# PromCon 回顾：Prometheus 生态的几项重要更新

> 原文标题：PromCon recap: Prometheus ecosystem updates
> 原文链接：https://www.cncf.io/blog/2023/11/23/promcon-recap-prometheus-ecosystem-updates/
> 发布日期：2023-11-23
> 原文作者：Dotan Horovits

---

## 核心要点

- Prometheus 维护者在 PromCon 次日的 DevDay 上决定推进 **Prometheus 3.0**，目标是在 2024 年巴黎 KubeCon Europe 上宣布，且承诺不带破坏性变更。
- Prometheus Operator 新增 `scrape config` 自定义资源，把 Prometheus 支持的全部服务发现机制都搬到 Operator 里，首次让「监控 Kubernetes 之外的 VM」变得可行。
- 告警规则分片长期缺失，是许多团队不敢采用 Prometheus Operator 的主要原因；Amadeus 与 Shopify 都各自内部造了轮子。
- native histogram 趋于稳定并将默认启用，但经典 histogram 保留不动，以兼容存量用户。
- Prometheus 3.0 将默认开启 OpenTelemetry 原生支持（含接收 OTLP metrics），并力争成为存储 OpenTelemetry metrics 的默认后端。
- 新版 UI 会整合 PromLens 的查询构建与调试能力，Alertmanager 则计划用 React 重写界面。

## 导读

这篇是 PromCon 2023 的会后回顾，形式是 Logz.io 的播客对话，嘉宾是 Prometheus 维护者 Augustin Husson。内容分两条线：会议现场值得关注的议题（OpenTelemetry 融合、Operator 的 scrape config、告警分片、native histogram），以及会议结束后维护者闭门 DevDay 定下的路线图（Prometheus 3.0 的时间点与范围）。适合想知道 Prometheus 未来一年往哪走、以及该不该现在迁移到 Operator 或 native histogram 的读者。

---

在 2023 年 PromCon 回顾的[第一部分](https://logz.io/blog/promcon-recap-perses-project/)里，我们在 OpenObservability Talks 中探讨了 Perses 开源项目。我们看到不少 Grafana 开源版的深度用户正被大量 dashboard 的管理问题困扰，[并需要以 GitOps 方式把 dashboard 当作代码来管理](https://logz.io/blog/promcon-recap-perses-project/)。

在这第二部分，我想聊聊 Prometheus 与 [OpenTelemetry](https://logz.io/learn/opentelemetry-guide/) 集成、抓取配置与告警规则的共享、native histogram 支持等方面的其他重要进展。本期嘉宾是 Augustin Husson，他既是 Prometheus 维护者，也是 Amadeus 的首席工程师。Augustin 带我们梳理了大会走廊对话（hallway track）中值得关注的发展与有趣的讨论。

此外，他还独家分享了 DevDay 的见闻——那是 PromCon 之后的一场聚会，[Prometheus](https://logz.io/kubernetes-monitoring-and-observability-with-logz-io/) 的维护者们聚在一起，确定 Prometheus 未来的战略与路线图，其中就包括 Prometheus 3.0 发布计划这一重头戏。

## OpenTelemetry 是 PromCon 2023 的焦点话题

Augustin 提到，OpenTelemetry 是贯穿今年 PromCon 多场演讲的主题。围绕 OpenTelemetry 的热情非常明显，许多精彩演讲都在说明它正在被越来越多地采用。

它最初主要是处理 traces 的工具，如今已扩展到 metrics。有意思的是，与会者强烈希望看到 Prometheus 充当存储 OpenTelemetry metrics 的后端，这说明用户对两者协作的胃口正在变大。

这一协作的重要一步，是 Prometheus [近期宣布](https://horovits.medium.com/prometheus-now-supports-opentelemetry-metrics-83f85878e46a)支持接收 OTLP metrics。这方面其他值得注意的进展还包括：提供 OpenTelemetry metrics 与 tracing 支持的 Prometheus Java client（v1.0.0），以及一种新的基于 Arrow 的 OTLP 协议——它号称能带来可观的性能提升，例如把带宽占用与 CPU 成本减半。这些说法自然引起了与会者的兴趣，也为大会增添了令人兴奋的维度。

今年的会议还有最终用户分享他们运行 OpenTelemetry 与 Prometheus 的实践经验，并就两个项目如何在生产场景中有效协作积极提出建议。这些讨论深入到协议层与领域层的兼容性问题，让对话更有深度和实质。

> 💡 **译注**：为什么「Prometheus 能收 OTLP」值得单独拿出来讲？因为在此之前，两边的数据模型是有缝的：OTel 的 metrics 有 resource、scope 与增量聚合语义，Prometheus 只有 labels 与样本。用户要么在 Collector 里做一次 convert（丢元数据、改指标名），要么放弃其中一个。原生接收 OTLP 意味着这条转换链可以被省掉——数据生成端写 OTel SDK，存储与查询端继续用 PromQL，而不必二选一。

## Prometheus Operator、抓取分片与监控 VM 的更新

在 Prometheus 这一侧，今年大会上备受关注的关键议题是 Prometheus Operator——它是产品化与运维效率的关键组件。抢尽风头的一项重大更新是引入新的 `scrape config` 自定义资源。这一创新标志着重大的转变：它让用户能够监控 Kubernetes 之外的虚拟机（VM），而这件工作过去被视为噩梦般的苦差事。

在此之前，监控 Kubernetes 之外的 VM 是相当艰巨的挑战，让许多人望而却步。而随着 scrape config 的引入，可能性被打开了。这项增强不仅简化了流程，还把支持范围扩展到 Prometheus 所支持的每一种服务发现机制。

「在 Prometheus Operator 里支持所有服务发现是可能的，」Augustin 说，「这对新贡献者来说是巨大的机会，可以在 Prometheus、尤其是在 Prometheus Operator 里启动一个新项目。」

## 告警分片与 native histogram 更新

大会还触及了告警规则分片这个重要话题。缺乏健壮的告警规则分片支持，一直是许多团队的重大障碍，导致他们对采用 Prometheus Operator 犹豫不决。Augustin 在 Amadeus 亲身经历过这种痛苦：「你不想把 Alertmanager 实例交给所有人，因为那意味着别人按一个按钮就能关掉你整个数据中心的监控，这可不怎么妙。」

Shopify 在他们 PromCon 的最终用户演讲中也分享了同样的痛点，以及他们为跨过这道坎所做的内部开发。把这个能力做成开源项目的一部分，责任在 Prometheus 社区。我不禁想：Amadeus 和 Shopify 能不能在这个问题上合作，用一份共同方案替掉各自内部造的轮子。

在 Prometheus 不断演进的过程中，native histogram 的集成也迈出了重要一步，这在社区里引发了兴奋与期待。native histogram 的概念[并不算全新](https://logz.io/blog/prometheus-roadmap-latest-updates/)，但它的稳定性与默认启用是一个值得记下的里程碑。重要的是，这并不意味着经典 histogram 会被移除——为了向后兼容存量用户，它会保留。

更多更新可以看[这篇文章](https://logz.io/blog/prometheus-roadmap-latest-updates/)。

## Prometheus 3.0 已在门外：来自维护者 DevDay 的消息

当掌声散去、PromCon 的与会者都离开之后，真正的乐趣才开始：维护者在第二天聚到一起，开了内部的 DevDay，就战略与路线图做出最重要的决定。

DevDay 最亮眼的成果无疑是关于 Prometheus 3.0 的决定，这是这个强大的监控工具演进过程中的重要里程碑。雄心勃勃的目标是在 2024 年巴黎 KubeCon Europe 上宣布 Prometheus 3.0。让我们祈祷一切顺利。

这个大版本一直是社区里讨论与梦想的话题，现在它终于要变成现实了。团队对这次发布的思路强调用户连续性，向用户保证迁移到 Prometheus 3.0 会是无缝的，不会有破坏性变更。

Prometheus 3.0 最突出的特性之一是改版后的用户界面。维护者设想了一个清新、直观的 UI，并整合 PromLens——这是用户一直呼吁的工具，因为它在查询构建与调试方面能力很强。路线图里还包括基于 React 的新 Alertmanager UI，这是因为他们意识到现有的 ELM 框架并没有作为一种通用语言获得采用。

Prometheus 3.0 还带来对 OpenTelemetry 的原生支持，这是迈向无缝集成与统一监控的重要一步。值得注意的是，这项支持会默认启用，为想要利用 OpenTelemetry metrics 的用户打下稳定基础。此外，Prometheus 还希望成为存储 OpenTelemetry metrics 的默认后端，这一动向意味着对希望获得统一 OpenTelemetry 监控体验的用户来说，一个新时代正在到来。

想了解更多？请收听 OpenObservability Talks 最新一期 *PromCon Recap: Unveiling Perses and Prometheus Ecosystem Updates*。

---

## 总结

- **路线图的关键日期**：Prometheus 3.0 定在 2024 年巴黎 KubeCon Europe 宣布，措辞是「无破坏性变更」，所以升级预期应该是平滑的，但具体范围以届时公告为准。
- **Operator 的短板正在补上**：`scrape config` CRD 解决了「Kubernetes 之外的 VM 怎么被 Operator 管」这个长期缺口，并复用了 Prometheus 全部服务发现；告警规则分片仍在社区讨论阶段，Amadeus 与 Shopify 各自有内部实现，尚未统一。
- **native histogram 是渐进式替换**：默认启用不等于经典 histogram 退役，两者会长期共存，现有 recording rule 与 dashboard 无需立即改写。
- **OTel 与 Prometheus 的关系是「分工」而非「取代」**：OTel 负责采集与协议，Prometheus 负责存储与 PromQL 查询，OTLP 原生接收正是把这条链路接通的关键一环。
- **易混淆点**：文中提到的 ELM 是 Alertmanager 现有 UI 框架，React 重写只是前端技术栈变化，不影响告警配置格式。
