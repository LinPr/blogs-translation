# OTel 终端用户工作组呈现：可观测性未来圆桌讨论

> 原文标题：OTel End User Working Group Presents: The Future of Observability Panel Discussion
> 原文链接：https://opentelemetry.io/blog/2023/euwg-future-of-observability-panel/
> 发布日期：2023-10

---

## 核心要点

- 讨论涵盖了 OpenTelemetry 出现前的挑战、OpenTelemetry 带来的变革、Collector 的应用、采用过程中的意外挑战，以及可观测性实施中的组织文化问题
- 核心结论是：可观测性不仅是技术问题，更是人员和组织文化问题
- 帮助新用户了解采用路径和最佳实践
- 收集和分享终端用户的实践经验
- 为项目发展提供真实场景的反馈
- 可观测性（Observability）是指通过系统的外部输出来理解系统内部状态的能力

## 导读

过去几年里，OpenTelemetry 极大地影响了[可观测性](https://opentelemetry.io/docs/concepts/observability-primer/)领域。虽然它为遥测数据的生成与采集引入了开放标准，但真正改善可观测性团队工作的是什么？（全文分 6 个小节展开。）

---

嘉宾 [David Wynn](https://www.linkedin.com/in/davidbwynn/)、[Austin Parker](https://www.linkedin.com/in/austinlparker/)、[Vijay Samuel](https://www.linkedin.com/in/vjsamuel/)、[Nočnica Mellifera](https://www.linkedin.com/in/otel-mom/) 和 [Iris Dyrmishi](https://www.linkedin.com/in/iris-dyrmishi-b15a9a164/) 在这场由 [OpenTelemetry 终端用户工作组](https://opentelemetry.io/community/end-user/)主持的圆桌讨论中齐聚一堂，分享他们在可观测性实践演进方面的经验与见解。讨论围绕他们与 OpenTelemetry 的旅程以及 OpenTelemetry 如何塑造他们的可观测性实践展开。观看完整录像：

<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden;">
			<iframe allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share; fullscreen" loading="eager" referrerpolicy="strict-origin-when-cross-origin" src="https://www.youtube.com/embed/zSeKL2-_sVg?autoplay=0&amp;controls=1&amp;end=0&amp;loop=0&amp;mute=0&amp;start=0" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" title="YouTube video"></iframe>
		</div>


<br/>快速摘要请查看下方讨论的关键要点。

## 1- OpenTelemetry 之前的可观测性

嘉宾们首先谈到了 OpenTelemetry 出现之前的经历。挑战包括缺乏标准化、使用专有客户端，以及监控大型复杂系统的困难。可观测性实践往往由特定工具与技术驱动，导致方案碎片化。

像 [eBay](https://opentelemetry.io/blog/2022/why-and-how-ebay-pivoted-to-opentelemetry/) 和 [Farfetch](https://opentelemetry.io/blog/2023/end-user-q-and-a-03/) 这样的公司，由于 OpenTelemetry 对遥测数据的标准化和厂商中立性，在采用它时发现了价值。

## 2- OpenTelemetry 作为变革者

OpenTelemetry 作为一种变革性的可观测性解决方案出现。它提供了一种标准化的应用插桩方式。采用 OpenTelemetry 可以在各种系统和语言之间实现无缝集成。OpenTelemetry 社区驱动和开源的本质吸引了许多组织，使可观测性更易用、更友好于开发者。

## 3- OpenTelemetry Collector

嘉宾们谈到了 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)，以及他们如何用它替代厂商专有的 agent。一些组织使用 [Collector Builder 工具](https://opentelemetry.io/docs/collector/extend/ocb/) 构建自己的 Collector 发行版以满足自身需求。这样，他们可以只包含适用于自己用例的组件，包括使用自定义 processor。

> 💡 **译注**：OpenTelemetry Collector 是厂商无关的遥测数据处理/转发组件，内部由 receiver（接收）、processor（处理）、exporter（导出）等构成一条 pipeline。下图为典型数据流：

```
      应用/agent                Collector                          后端
      ┌──────────┐    OTLP    ┌────────────────�─┐    OTLP     ┌────────┐
      │ traces  │────────────▶│ receiver        │────────────▶│Jaeger/ │
      │ metrics │             │ → processor     │             │Tempo/  │
      │ logs    │             │ → exporter      │             │Promo/  │
      └──────────┘             └─────────────────┘             └────────┘
```

## 4- OpenTelemetry 采用中令人意外的方面

挑战包括说服团队采用 OpenTelemetry，尤其是当 [Logs](https://opentelemetry.io/docs/concepts/signals/logs/) 等组件尚未稳定时。OpenTelemetry 不断演进，有时让人难以跟上新功能和更新的步伐，同时又要确保团队不落后。

## 5- 可观测性中的人的问题

可观测性，就像科技行业中的许多问题一样，与其说是技术问题，不如说是人的问题。成功的 OpenTelemetry 采用与实施需要解决文化与组织方面的挑战，包括领导层的认同和开发者的接受。

## 加入我们！

如果你有关于在你所在组织使用 OpenTelemetry 的故事想分享，我们很愿意倾听！分享方式：

- 加入 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上的 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 加入我们每月的[终端用户讨论组会议](https://opentelemetry.io/community/end-user/discussion-group/)
- 加入我们的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 环节
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/954103a7444d691db3967121f0f1cb194af1dccb/README.md#submitting-a-blog-post)上分享你的故事
- 如有其他想看的会议形式，请通过 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 联系我们！

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [LinkedIn](https://www.linkedin.com/company/opentelemetry/) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

也别忘了订阅我们的 [YouTube 频道](https://youtube.com/@otel-official)，获取更多精彩的 OpenTelemetry 内容！

---

## 总结

**关键结论**

- 讨论涵盖了 OpenTelemetry 出现前的挑战、OpenTelemetry 带来的变革、Collector 的应用、采用过程中的意外挑战，以及可观测性实施中的组织文化问题
- 核心结论是：可观测性不仅是技术问题，更是人员和组织文化问题
- 帮助新用户了解采用路径和最佳实践

**行文脉络**

- 1- OpenTelemetry 之前的可观测性
- 2- OpenTelemetry 作为变革者
- 3- OpenTelemetry Collector
- 4- OpenTelemetry 采用中令人意外的方面
- 5- 可观测性中的人的问题
- 加入我们！

*（本段由正文结构与核心要点自动整理。）*
