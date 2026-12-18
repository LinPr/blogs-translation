# 你的 Grafana dashboard 准备好发现混乱了吗？

> 原文标题：Is your Grafana dashboard ready to spot chaos?
> 原文链接：https://grafana.com/blog/is-your-grafana-dashboard-ready-to-spot-chaos/
> 发布日期：2020-08-05

---

## 核心要点

- 传统自动化 QA 无法覆盖分布式系统快速变化的环境，Chaos Engineering 通过主动注入故障来提前暴露架构弱点，是对测试策略的补位而非替代。
- Netflix 2010 年上云时开发的 Chaos Monkey 会伪随机地终止实例与服务，这一做法后来演化为 Chaos Engineering 方法论及配套工具生态。
- Gremlin 是该领域最流行的托管方案之一，Expedia、Mailchimp、Target 等团队在用；Grafana 是 Gremlin 社区使用最多的三大监控工具之一。
- 两者联合 webinar「Running Chaos Engineering experiments with Gremlin and Grafana」于 2020 年 8 月 12 日举行，Gremlin 的 Jason Yee 与 Grafana Labs 的 Marcus Olsson 主讲。
- 核心待答问题：你现有的监控栈，能不能在故障真正发生时把它看出来。

## 导读

这篇文章要回答的是一个自查问题：如果明天有人往你的系统里注故障，你的 dashboard 会不会「一片安静」？作者的论证路径是——微服务化之后测试策略没跟上，于是团队转向主动注入故障，而注入故障的前提是你能观测到它。文末给出一个具体行动：8 月 12 日 Gremlin 与 Grafana 的联合 webinar。读完你会明白 Chaos Engineering 与监控的绑定关系，以及为什么「能看见故障」比「故障不发生」更值得设计。

---

说到系统可靠性，你通常不会觉得「再多制造点混乱」是件有用的事，对吧？过去十年里，随着越来越多工程团队为了云上应用[转向基于微服务的架构](https://thenewstack.io/migrating-to-microservices/)，很多团队并没有同步改变自己的测试策略。有些人是用很痛的方式才明白这一点的——靠无数个通宵救火的夜晚，或者靠事后写 postmortem——传统的自动化 QA 测试并没有考虑分布式系统这种快速变化的环境。

2010 年 Netflix 大举上云时，他们选择了一条完全不同的路：开发了一个新的测试工具，叫 [Chaos Monkey](https://github.com/Netflix/chaosmonkey)。借助 Chaos Monkey，Netflix 的工程师可以伪随机地终止实例和服务。这些有意为之的系统故障，让他们能够定位架构里的薄弱环节，并想出新的办法来避免未来可能发生的故障。

Chaos Monkey 催生了一套新的方法论，叫做 [Chaos Engineering](http://gremlin.com/chaos-engineering/)（混沌工程），随之而来的是一整套新工具，SRE 和 DevOps 团队依靠它们注入各种不同类型的故障来把宕机时间压到最低。

不出意料，那些真正在意系统可靠性的工程师，往往也同样在意自己的监控栈。Chaos Engineering 领域最流行的工具之一是 [Gremlin](https://www.gremlin.com/)，它提供全托管的方案，让你能在复杂系统上安全地做实验，Expedia、Mailchimp、Target 等公司的工程团队都在用它。而 Grafana 恰好是 Gremlin 社区使用最多的三大监控工具之一。

> 💡 **译注**：Chaos Engineering 常被误解成「随机搞破坏」，但它其实是一套受控实验：先提出「系统在 X 故障下应保持 Y 行为」的假设，再在限定爆炸半径（blast radius）内注入故障，最后用监控数据判定假设成立与否。所以实验的价值完全取决于观测能力——没有指标、日志、trace 作为判据，注入故障只是制造了一次事故，而不是一次实验。这也是本文把「监控栈」放在「注入工具」同等位置讨论的原因。

毕竟，如果一个 Chaos Engineering 实验无法让你看清它究竟对你的系统做了什么，那这个实验又有什么用呢？反过来讲，你又怎么知道当前的监控配置能不能帮你发现一次故障？本着社区之间知识共享的精神，我们决定联合举办一场特别的线上 webinar——[「Running Chaos Engineering experiments with Gremlin and Grafana」](https://grafana.com/go/chaos-engineering-with-gremlin-and-grafana/?pg=blog&plcmt=body-txt)，时间是 8 月 12 日。

欢迎参加 Gremlin 的 Advocacy 总监 [Jason Yee](http://twitter.com/gitbisect) 与 Grafana Labs 的 Developer Advocate [Marcus Olsson](https://grafana.com/author/marcusolsson/?pg=is-your-grafana-dashboard-ready-to-spot-chaos&plcmt=in-text) 带来的这场面向初学者的分享，他们会讲清 Chaos Engineering 如何通过更好的监控与测试来改进你的故障响应方式。你准备好往自己的 Grafana dashboard 上放点混乱了吗？[点此注册](https://grafana.com/go/chaos-engineering-with-gremlin-and-grafana/?pg=blog&plcmt=body-txt)。

## 总结

- **测试策略要跟上架构变化**：微服务把「环境」变成了持续变动的对象，传统 QA 的固定用例假设不再成立，这是混沌工程出现的直接原因。
- **故障注入与可观测性是一体两面**：实验需要判据，判据来自监控。没有 dashboard、日志与 trace 支撑的注入只是事故演练，产不出任何结论。
- **验证「能不能看见」比验证「会不会挂」更实际**：本文的落点是自查监控覆盖度——一个故障如果仪表盘上毫无反应，那你的告警永远也不会响。
- **从小爆炸半径开始**：Chaos Monkey 的伪随机终止之所以可行，是因为它有稳态指标做兜底；照搬「随机杀实例」而跳过稳态假设，风险不可控。
- 一句话：混沌工程问的不是「系统会不会坏」，而是「系统坏了你看不看得见」。
