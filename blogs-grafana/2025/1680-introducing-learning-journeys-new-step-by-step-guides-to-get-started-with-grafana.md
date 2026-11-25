# 全新推出 Learning journeys：一步步带你上手 Grafana 的新指南

> 原文标题：Introducing Learning journeys: New step-by-step guides to get started with Grafana
> 原文链接：https://grafana.com/blog/introducing-learning-journeys-new-step-by-step-guides-to-get-started-with-grafana/
> 发布日期：2025-02-15

---


## 核心要点

- 提供资源来讲解我们产品的范围、平台的可扩展性、可用数据源的多样性，以及 Grafana 支持的众多定制能力——同时鼓励协作
- 不过，这种灵活性有时也会给新用户带来复杂性，并使得为每一种潜在用例提供全面文档变得困难
- 性工具威力的过程中更好地支持社区——理解这些工具如何配合使用、找到解决具体问题的最佳方法，并确保最新特性无缝融入我们的内容
- Learning journeys是分步指南，提供清晰、结构化的路径，带用户从入门概念走到高级用例
- 如果你遇到障碍，我们会提供上下文相关的排障指引帮你继续

## 导读

我们的 Big Tent 理念为我们这个广泛、模块化且灵活的可观测性平台奠定了基础。借助 Grafana 与各类数据源、工具和插件集成的强大能力，你可以按自己独特的需求打造定制化方案。（全文分 3 个小节展开。）

---

我们的文档体现了这种灵活性，提供资源来讲解我们产品的范围、平台的可扩展性、可用数据源的多样性，以及 Grafana 支持的众多定制能力——同时鼓励协作。

不过，这种灵活性有时也会给新用户带来复杂性，并使得为每一种潜在用例提供全面文档变得困难。

Grafana Labs 技术写作团队的使命很简单：通过清晰、有效的技术文档，帮助用户用好 Grafana Labs 的可观测性工具。使命简单，但范围广阔。我们的产品、项目与特性高度动态，要维护不会很快过时或失真的文档，需要持续保持警惕。

幸运的是，我们已经摸索出流程：我们的 [Writers' Toolkit](https://grafana.com/docs/writers-toolkit/?pg=introducing-learning-journeys-new-step-by-step-guides-to-get-started-with-grafana&plcmt=in-text)，以及与工程师、开发者倡导者、广泛贡献者网络的协作，让我们能持续产出可靠、高质量的文档。我们还引入了 [Grot guides](https://grafana.com/docs/writers-toolkit/write/grot-guides/?pg=introducing-learning-journeys-new-step-by-step-guides-to-get-started-with-grafana&plcmt=in-text)——这是一种交互式决策指南，通过一系列问题帮助社区把需求映射到合适的文档上。到目前为止，这些工具与系统运转良好——而且持续运转。

但像 Alexander Hamilton 那样，我们并不满足。

我们希望在你们探索 Grafana Labs 可观测性工具威力的过程中更好地支持社区——理解这些工具如何配合使用、找到解决具体问题的最佳方法，并确保最新特性无缝融入我们的内容。我们的目标是帮你快速、有效地取得成功。

## 隆重推出 Learning journeys

[Learning journeys](https://grafana.com/docs/learning-journeys/?pg=introducing-learning-journeys-new-step-by-step-guides-to-get-started-with-grafana&plcmt=in-text)是分步指南，提供清晰、结构化的路径，带用户从入门概念走到高级用例。每条 journey 都经过精心编排，在合适的时间给用户合适的工具，确保学习体验连贯且有吸引力。

作为我们文档的自然延伸，Learning journeys 建立在技术内容的基础之上，把必要的工具与资源编织在一起，帮助具体用例成功——无论是[为 Linux 服务器设置监控](https://grafana.com/docs/learning-journeys/linux-server-integration/?pg=introducing-learning-journeys-new-step-by-step-guides-to-get-started-with-grafana&plcmt=in-text)，还是在 Grafana Cloud 实例与私有网络内受保护的数据源之间[建立私有、安全的连接](https://grafana.com/docs/learning-journeys/private-data-source-connect/?pg=introducing-learning-journeys-new-step-by-step-guides-to-get-started-with-grafana&plcmt=in-text)。

这个框架内容全面但不耗时，混合了文字与视频内容来帮你走完每一项任务。我们简化了导航并加入清晰的里程碑，让你始终知道自己在流程中的位置，增强参与感，并在旅程被打断时能灵活地从上次处继续。

![](https://grafana.com/media/blog/2025/02/learning-journeys/learning-journeys-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

如果你遇到障碍，我们会提供上下文相关的排障指引帮你继续。为了帮你合理规划时间，每条 journey 都会自动更新每页的预计耗时。这样即使 journey 随时间更新，显示的预计总阅读时间仍然准确。

![](https://grafana.com/media/blog/2025/02/learning-journeys/learning-journeys-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## Learning as code

在 Grafana Labs，我们的产品、项目与特性在持续演进，因为我们不断改进用户体验并创新。为了跟上这些变化，我们为所有产品维护持续的文档更新。为支撑这一点，我们在 docs-as-code 环境中工作；为了高效开发 Learning journeys，我们创建了 learning-as-code 框架。该框架承认我们的文档、视频与其他资源不断演变的特性，拥抱这种变化，确保学习内容保持相关且最新。

> 💡 **译注**：值得单独抽出一层 learning-as-code，是因为 journey 里的大部分内容——前置条件、配置片段、排障提示——本来就存在于产品文档中：若把 journey 当独立文章手写，同一事实就有了两份副本，源文档一改就开始腐烂。做成从源文档拼装的构建产物之后，连「预计耗时」这类派生数据也能随内容变更自动重算，而不必指望有人记得回头改那个数字。

该框架被设计为灵活且可扩展，随时支撑未来的项目与扩展。通过确保它能适应不断变化的源内容，我们创造更有吸引力、更有效的学习体验。随着我们持续创新并扩展 Grafana 的能力，我们的 Learning journeys 将保持最新并与最新进展对齐。

展望未来，我们还计划扩展 Learning journeys，覆盖更高级的用例，并与 Grafana 的新特性集成。

## 加入 Grafana 社区

准备好开始了吗？访问我们的 [Learning journeys 页面](https://grafana.com/docs/learning-journeys/?pg=introducing-learning-journeys-new-step-by-step-guides-to-get-started-with-grafana&plcmt=in-text)，浏览可用路径，选择最符合你需求的那一条，今天就开启一段学习旅程！

我们相信文档是社区驱动的努力。我们在 learning journeys 上才刚起步，并期待构建更多内容。我们欢迎你对新 learning journeys 的所有想法，以及对现有内容的反馈。在 learning journey 末尾，你可以建议新的 journey。你也可以发邮件到 [docs@grafana.com](mailto:docs@grafana.com)，或在 Grafana Labs Community Slack 的 [#docs 频道](https://grafana.slack.com/archives/CNCRV74GP)贡献。

下图示意 Learning journey 的组织方式：

```
  ┌──────────────────────────────────────────────────┐
  │  Learning journey（例如：Linux 服务器监控）      │
  ├──────────────────────────────────────────────────┤
  │ ① 前置条件      ├─ 文档段落 + 视频片段           │
  │ ② 配置数据源    ├─ 可复制的配置片段              │
  │ ③ 部署采集器    ├─ 里程碑：验证数据到达          │
  │ ④ 导入 Dashboard├─ 上下文排障提示                │
  │ ⑤ 设置告警      └─ 预计耗时自动汇总              │
  └──────────────────────────────────────────────────┘
         ▲                              │
         └──── learning-as-code 框架 ────┘
              源文档变更 → 内容自动重建 → 耗时自动重估
```

每条 journey 不是独立写死的文章，而是由底层技术文档拼装生成，所以上游文档一改，journey 就跟着更新。

---

## 总结

**关键结论**

- 提供资源来讲解我们产品的范围、平台的可扩展性、可用数据源的多样性，以及 Grafana 支持的众多定制能力——同时鼓励协作
- 不过，这种灵活性有时也会给新用户带来复杂性，并使得为每一种潜在用例提供全面文档变得困难
- 性工具威力的过程中更好地支持社区——理解这些工具如何配合使用、找到解决具体问题的最佳方法，并确保最新特性无缝融入我们的内容

**行文脉络**

- 隆重推出 Learning journeys
- Learning as code
- 加入 Grafana 社区

*（本段由正文结构与核心要点自动整理。）*
