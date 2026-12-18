# 帮我们了解你如何使用 OpenTelemetry 的生态列表

> 原文标题：Help us understand how you use OpenTelemetry's ecosystem lists
> 原文链接：<https://opentelemetry.io/blog/2026/ecosystem-lists-user-feedback/>
> 发布日期：2026-10-23

---

## 核心要点

- OpenTelemetry 官网有五个「生态清单」页面：Registry、Vendors、Distributions、Integrations、Adopters
- 项目决定冻结这五个页面的内容更新，同时向社区征集反馈：这些页面到底有多大用？
- 反馈渠道是 opentelemetry.io 仓库的 issue 11377

## 导读

你在使用 OpenTelemetry 的 registry 或生态列表吗？**[在 issue 下留言][issue]，告诉我们你需要哪些页面，以及为什么。**（全文分 3 个小节展开。）

---

我们正在重新审视这些页面的未来。了解人们如何使用它们，能帮助我们把有限的维护者时间用在最需要的地方。

## 涉及哪些页面？

在我们考虑退役或改造以下列表期间，已冻结其新条目与更新：

- [Registry](https://opentelemetry.io/ecosystem/registry/)：用于接入和扩展 OpenTelemetry 的 libraries、Collector 组件和其他工具。
- [Vendors](https://opentelemetry.io/ecosystem/vendors/)：提供消费 OpenTelemetry 的解决方案的组织。
- [Distributions](https://opentelemetry.io/ecosystem/distributions/)：OpenTelemetry 组件的第三方发行版。
- [Integrations](https://opentelemetry.io/ecosystem/integrations/)：带有 OpenTelemetry 支持的软件。
- [Adopters](https://opentelemetry.io/ecosystem/adopters/)：使用 OpenTelemetry 的组织。

[该 issue][issue] 描述了每个列表当前的方向，其中包括以 [OpenTelemetry Ecosystem Explorer](https://explorer.opentelemetry.io/) 取代 registry 的计划。其他列表的未来仍在讨论中。

下图示意这五个页面的现状：

```
  OpenTelemetry 网站的「生态」页面
  ┌─────────────────────────────────────────────────────┐
  │ Registry       libraries、Collector 组件与其他工具  │
  │ Vendors        消费 OpenTelemetry 的厂商方案        │
  │ Distributions  OpenTelemetry 组件的第三方发行版     │
  │ Integrations   带有 OpenTelemetry 支持的软件        │
  │ Adopters       使用 OpenTelemetry 的组织            │
  └─────────────────────────────────────────────────────┘
      五个列表的新条目与更新已全部冻结，维护者带宽是硬约束：
      先弄清这些页面被谁使用、用来做什么，再决定退役还是改造。
      Registry → 由 Ecosystem Explorer 取代
      Vendors / Distributions / Integrations / Adopters → 尚未决定
```

## 为什么需要你的反馈

维护这些列表需要时间：审阅提交、保持条目更新，以及支撑必要的基础设施。网站维护者团队的带宽有限，其中也包括校验被收录项目的精力。我们需要了解这些页面为使用者提供了什么价值，才能就「把时间花在哪里」做出有依据的决定。

> 💡 **译注**：OpenTelemetry 的 registry 长期采用「自助提交 + 维护者人工审阅」的模式，收录量大但缺乏自动化校验手段，导致条目是否仍然可用、是否真的兼容，很难持续确认。同一批维护者的精力被分散在收录审阅、链接巡检和站点开发之间，这正是这次「冻结 + 征集使用反馈」的直接原因。想了解更多背景，可以阅读同期的 [探索插桩生态](https://opentelemetry.io/blog/2026/exploring-instrumentation-ecosystem/) 一文。

## 告诉我们你的用法

几句话描述你的经历就够了。可以试着回答这些问题：

- **你用哪个页面？** 说出列表的名字，或者说明你消费的是哪些数据。
- **它帮你做什么？** 分享一个具体例子，比如找到一个插桩库，或为你所在组织评估采用情况。
- **你多久用一次？** 每天、每月，还是项目期间用过一次？即便只访问过一次，只要它帮你做出了重要决定，这份价值依然是真实的。
- **如果它消失了，你会失去什么？** 会阻塞你的工作、增加耗时，还是影响不大？有没有别的资源能满足同样的需求？

如果你试过某个页面但没能满足需求，请告诉我们缺了什么。如果你代表某个被收录的项目或组织，也请说明你自己是否使用该页面，以及它如何帮到你。

我们也欢迎关于替代方案的建议。请把它们与所要解决的用户需求关联起来，并说明长期由谁维护和运营。我们的约束是运行这些方案所需的带宽，因此了解真实的使用情况此刻尤为宝贵。

**[在 issue #11377 分享你的经历][issue]**，帮助我们了解哪些页面对你重要，以及为什么重要。

[issue]: https://github.com/open-telemetry/opentelemetry.io/issues/11377

---

## 总结

**关键结论**

- OpenTelemetry 官网有五个「生态清单」页面：Registry、Vendors、Distributions、Integrations、Adopters
- 项目决定冻结这五个页面的内容更新，同时向社区征集反馈：这些页面到底有多大用？
- 反馈渠道是 opentelemetry.io 仓库的 issue 11377

**行文脉络**

- 涉及哪些页面？
- 为什么需要你的反馈
- 告诉我们你的用法

*（本段由正文结构与核心要点自动整理。）*
