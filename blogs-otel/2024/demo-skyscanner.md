# 让可观测性有趣起来：我们如何通过一场游戏提升工程师的事件管理信心

> 原文标题：Making observability fun: How we increased engineers' confidence in incident management using a game
> 原文链接：https://opentelemetry.io/blog/2024/demo-skyscanner/
> 发布日期：文中未注明

---

## 核心要点

- Skyscanner 在完成向 OpenTelemetry 标准迁移后，面临如何培训工程师适应新可观测性生态的挑战
- 传统 runbook（应对已知故障模式）在复杂分布式系统中往往不够用，因为大多数错误是未知的
- Game Master 可引导使用不同工具视角进行知识分享

## 导读

在 [Skyscanner](https://www.skyscanner.net)，就像许多组织一样，团队往往针对个别故障模式遵循特定的 runbook（运维手册）。在现代复杂的分布式系统中，这带来的弊端是大多数错误都是未知错误，导致 runbook 只能部分适用。（全文分 4 个小节展开。）

---

在 Skyscanner 把我们的遥测数据迁移到 OpenTelemetry 标准后，我们现在拥有更丰富的插桩，可以直接依赖可观测性。因此，我们准备好采用一种新的
[可观测性思维](https://charity.wtf/2019/09/20/love-and-alerting-in-the-time-of-cholera-and-observability/)，
这需要训练我们的工程师在新生态系统中高效工作。这使他们能够高效应对任何已知或未知问题，即使身处压力之下。

为实现这一点，我们相信获取知识的最佳方式不是一次性地查看文档或视频，而是通过包含前所未见（或至少很少见到）的问题的实战练习。这有助于公司缩短事件缓解时间（TTM，Time To Mitigate），该时间从第一响应者确认事件开始，到用户不再受事件影响为止。

## 环境

首先，我们需要搭建一个环境，演示使用 OpenTelemetry 插桩和可观测性进行监控和调试的最佳实践。为此，我们建议使用官方的
[OpenTelemetry Demo](https://opentelemetry.io/docs/demo/)，这是一个名为 Astronomy Shop 的分布式系统示例。得益于
[OpenTelemetry Protocol](https://opentelemetry.io/docs/specs/otlp/)（OTLP），我们只需把 Collector 中的标准 OTLP exporter 指向
[New Relic](https://newrelic.com/)——我们在 Skyscanner 选择的可观测性平台，它与其他平台一样，正全面拥抱开放标准以接收遥测数据。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OTel 的标准数据传输协议，使不同系统和后端之间可以统一传输 traces/metrics/logs 等遥测数据。

该系统包含可注入平台的回归问题，帮助我们演示服务级别目标（SLO）、tracing、logs、metrics 等的重要性。例如，我们可以观察流量在各组件间的流转，如下图所示。由于 OpenTelemetry 生态系统的一部分是开源的，我们可以轻松引入任何将由 OpenTelemetry 贡献者审查的新功能。

![Astronomy Shop 中的分布式追踪示例](https://opentelemetry.io/blog/2024/demo-skyscanner/tracing-example.png)

## 可观测性游戏日

环境搭建好后，我们可以引入可观测性游戏日（Observability Game Day），这是一项基于 Google 所用并在
[Site Reliability Engineering 一书](https://sre.google/books/)
中描述的"厄运之轮"（Wheel of Misfortune）实践的活动。

这个游戏模拟一次生产事件，由一名被称为游戏大师（GM，Game Master）的主持人主持，观众中有人转动轮子并讲解一个事件或故障。参与者被分成若干团队，任务是尽快识别并解决问题。如果解决方案不是最优的，GM 可以通过引入一个新工具或视角来提供帮助，从而给出处理事件的不同视角（知识分享）。这个练习可以针对不同事件多次重复。

![厄运之轮示例](https://opentelemetry.io/blog/2024/demo-skyscanner/wheel.png)

## 结果

多个 Skyscanner 团队已经完成了可观测性游戏日，每个团队的可观测性专家（ambassador）主持活动。参与者给出了非常正面的反馈，其中 90% 的受访者表示在游戏日之后，他们对调试生产系统更有信心，并希望有更多类似活动。

- 对真实服务运行并进行不同调试方法的比较和对照非常有价值。我确信每个人，无论技术水平如何，都能从这次活动中有所收获——我知道我确实有！感谢你们花时间为我们设置并推广这个活动 -
  [Dominic Fraser](https://github.com/dominicfraser)（Senior Software Engineer）
- 这是一个非常棒的（全公司范围的）举措，让人们提升在可观测性和 OpenTelemetry/New Relic 方面的技能，我个人觉得非常有用，也非常有趣！:D - Polly Yankova（Software Engineer）

此外，我们了解到：

1. OTLP 使标准应用与可观测性厂商的集成变得极其简单。只需把它指向正确的 endpoint，就大功告成。
2. 我们的获胜团队主要依靠 tracing 数据分析回归问题，这帮助他们更快理解根因。Tracing FTW！
3. 前端工程师认为游戏日缺乏对客户端可观测性的关注，因此我们决定向上游贡献（见下方后续步骤）。这是我第一次为项目贡献代码，体验非常棒！维护者非常热情，帮助我测试和发布。感谢！

## 后续步骤

下一步是为公司所有工程团队举办活动，并将其转化为 Skyscanner 的学习课程。这样，这些内容可以在新员工入职时使用，也可供老员工随时作为复习材料。此外，在观察到常见反馈后，我们发现把当前事件扩展以包含更多前端特定事件（例如由浏览器流量触发的事件）会很有益。为此，我们向 OpenTelemetry Demo 做了贡献，并为其他感兴趣的方面启用了这些功能。更多信息请查看
[提交的 PR](https://github.com/open-telemetry/opentelemetry-demo/pull/1345)。

---

## 总结

**关键结论**

- Skyscanner 在完成向 OpenTelemetry 标准迁移后，面临如何培训工程师适应新可观测性生态的挑战
- 传统 runbook（应对已知故障模式）在复杂分布式系统中往往不够用，因为大多数错误是未知的
- Game Master 可引导使用不同工具视角进行知识分享

**行文脉络**

- 环境
- 可观测性游戏日
- 结果
- 后续步骤

*（本段由正文结构与核心要点自动整理。）*
