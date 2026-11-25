# Grafana Labs CEO Raj Dutt 访谈：公司为什么需要可观测性

> 原文标题：Watch Grafana Labs CEO, Co-founder Raj Dutt discuss why companies need observability
> 原文链接：https://grafana.com/blog/watch-grafana-labs-ceo-co-founder-raj-dutt-discuss-why-companies-need-observability/
> 发布日期：2022-11-02

---

## 核心要点

- Dutt 给出的可观测性动机非常直接：用户全靠手机办事，体验一旦变差就换竞品，所以「软件与基础设施是否正常运行」是每家公司的一号议题。
- Grafana Labs 的差异化在「大帐篷」：不要求客户把数据搬进自家平台，而是让客户自选厂商与技术，Grafana 负责在数据原地读懂系统。
- Grafana 开源项目自 2014 年由 Torkel Ödegaard 创建，全球安装量接近 **100 万**，活跃用户「数千万」级，付费客户 **10,000+**。
- 社区体量远大于付费客户群，Dutt 认为增长最快的正是社区，而非商业客户。
- ObservabilityCON 期间发布**两个全新开源项目**，本篇未点名，实为 Grafana Phlare 与另一项发布。

## 导读

这是一篇视频访谈的文字摘要，采访对象是 Grafana Labs 的 CEO 兼联合创始人 Raj Dutt，场合是纽约证券交易所的「NYSE Floor Talk」栏目，时间点在 ObservabilityCON 开幕前夕。内容分四块：可观测性为什么成了刚需、什么叫「大帐篷」哲学、Grafana 项目长到了什么体量、以及这次大会要发布什么。真正有信息量的是第三块——那组安装量、活跃用户和客户数字，以及 Dutt 对「社区比客户增长更快」的强调，这是理解 Grafana 商业模式的钥匙。

---

在 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2022/) 开幕前，Grafana Labs CEO 兼联合创始人 Raj Dutt 做客「NYSE Floor Talk」，讨论为什么越来越多的公司把可观测性当作提升客户满意度的手段。

在与「NYSE Floor Talk」主持人 [Judy Khan Shaw](https://twitter.com/judykshaw) 的对话中，Dutt 还谈到了 Grafana Labs 的大帐篷（big tent）哲学、Grafana Labs 与 Grafana 开源社区的增长，并提前透露了 ObservabilityCON 的看点。完整采访见下方视频，或继续读下去看要点回顾。

## 关于可观测性的必要性

我们所有人都在靠手机获取各种服务，无论是远程医疗、叫车还是点外卖。这种体验及其质量对每个人都至关重要。所以公司非常在意自己是否在线、应用是否响应够快、用户会不会烦躁然后转投竞品。因此，确保所有这些软件和基础设施正常运行，是每家公司最上心的事。

## 关于 Grafana Labs 的大帐篷哲学

我们优先考虑与更广泛生态的互操作性。可观测性领域的大多数公司，都要求你把所有数据发到他们的平台上才能用。我们相信数据无处不在，而我们的客户有很多厂商、很多数据库、很多团队在用不同技术。

我们的[大帐篷哲学](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/)是让客户自己拥有可观测性之旅——自己做选择、自己挑厂商、自己选技术，而 Grafana 帮你理解你的系统，不管数据在哪里，都不需要把所有东西合并进单一数据库。

## 关于 Grafana 的增长

我的联合创始人 [Torkel Ödegaard] [在 2014 年创建](https://grafana.com/blog/2019/10/04/grafana-labs-at-5-how-we-got-here-and-where-were-going/)的 Grafana 开源项目经历了惊人的增长。全球 Grafana 的安装量接近 100 万，活跃用户有数千万。我们有超过 10,000 家付费客户，但社区规模远远大于客户群，所以增长最快的就是社区，而软件被越来越多人采用才是最令人兴奋的事。

> 💡 **译注**：Dutt 反复强调「社区远大于客户」，这不是客套。Grafana 的商业模式是 open core：OSS 版本免费且功能完整到足够撑起日常运维，商业价值来自 Grafana Cloud、Enterprise 和 IRM 等托管 / 治理能力。社区越大，意味着潜在的数据源插件贡献者越多、招人越容易、迁移成本越低——「大帐篷」既是产品策略，也是分发策略。

## 关于 ObservabilityCON

能亲自来到纽约真好。这是疫情以来我们第一次把人聚在一起。我们有[很棒的客户到场](https://grafana.com/about/events/observabilitycon/2022/speakers/)，分享他们如何使用我们的软件、解决真实问题。像 JPMorgan、Banco Itaú、Wells Fargo、Adobe 这样的客户。所以我非常期待听到他们的分享，见到我们的用户和社区。

最后，我们会在会议期间发布两个全新的开源项目，这总是令人兴奋。团队在过去几个季度里做了很多创新……所以我们非常期待这一切。

*想了解 Grafana Labs 在可观测性方面最新最强的进展？[现在就报名](https://grafana.com/about/events/observabilitycon/2022/#virtual_keynote)观看 ObservabilityCON 主题演讲的直播！*

---

## 总结

- **论点是「体验即业务」**：Dutt 没有从技术指标讲起，而是从用户换 App 的动作讲起——可观测性的商业理由是可归因到收入的用户体验，而不是「监控更好看」。
- **「大帐篷」的实质是拒绝数据锁定**：与「把数据全发给我」的模式相反，Grafana 主张数据留在原地、由查询层聚合；代价是你要自己承担多后端的选择与集成成本。
- **数字里最值得记的不是 10,000 客户，而是 100 万安装量**：安装量代表了远超付费群体的分发面，这是 open core 模式的地基。
- **访谈的「钩子」在最后一段**：两个新开源项目在大会上首发，其中一个是 Grafana Phlare（持续 profiling 数据库）。
- **适用边界**：这是一篇观点访谈，没有技术细节与基准数据；要判断「大帐篷」是否适合自己，得看它对跨数据源查询性能与运维复杂度的实际影响。
