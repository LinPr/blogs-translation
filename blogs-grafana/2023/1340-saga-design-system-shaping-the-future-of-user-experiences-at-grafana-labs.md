# Saga 设计系统：塑造 Grafana Labs 用户体验的未来

> 原文标题：Saga Design System: shaping the future of user experiences at Grafana Labs
> 原文链接：https://grafana.com/blog/saga-design-system-shaping-the-future-of-user-experiences-at-grafana-labs/
> 发布日期：2023-11-08

---


## 核心要点

- 这次发布体现了我们对提升透明度、赋能团队、拥抱开源原则与促进多样性的承诺，同时交付卓越的用户体验
- Saga 团队与设计师、开发者保持开放的沟通渠道很重要，这能提升所有人的认知、使用与采用
- 未来几个月，我们计划扩充设计系统中的内容，引入新的组件、指南与工具（例如用于提升页面间一致性的页面模板），赋能每个人创新并交付更卓越的用户体验
- 灵活（Flexible）。 Saga 组件被设计为能从单个组件支持广泛的配置组合，以适配尽可能多的用例
- 它是一份指引性资源，为 Grafanista 与社区提供预先建立的组件与原则，用来打造美观且易用的界面

## 导读

在 Grafana Labs，我们希望让 Grafanista 与社区能最大化利用 Grafana LGTM 栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 管日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 管可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 管 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 管指标）。作为这项工作的一部分，我们最近[上线了新的 Grafana 开发者门户](https://grafana.com/blog/2023/10/26/the-grafana-developer-portal-your-gateway-to-enhanced-plugin-development/?pg=blog&plcmt=body-txt)。而现在，我们高兴地宣布推出 Saga 设计系统，它为 Grafana Labs 所有产品建立了共同的视觉语言。（全文分 3 个小节展开。）

---

借助 [Saga](https://grafana.com/developers/saga/About/overview?pg=blog&plcmt=body-txt)，我们正在构建一套组织良好的设计元素、模式与指南，确保所有产品的视觉与功能一致性。它是一份指引性资源，为 Grafanista 与社区提供预先建立的组件与原则，用来打造美观且易用的界面。这次发布体现了我们对提升透明度、赋能团队、拥抱开源原则与促进多样性的承诺，同时交付卓越的用户体验。

## 为什么我们创建 Saga 设计系统

Grafana Labs 很久以来就已具备典型设计系统的若干关键要素 —— 可复用组件、文档，甚至 Figma 库。然而一直缺失的，是一个中心化的枢纽，把所有这些资源连接起来，并且超越「如何实现某个组件」与「有哪些组件 props」这类说明。

Saga 填补了这一空白：它把我们的设计与开发资源与文档连接起来，而文档不止讲*如何*使用某个组件，还深入讲*为什么*要以某种方式使用它。一个例子是我们的 [Alert](https://grafana.com/developers/saga/Components/alert?pg=blog&plcmt=body-txt) 组件。Saga 文档强调了不同的用法，并提供了如何撰写消息文案的背景知识，甚至细到列出何时使用哪个版本的 alert。这些额外的背景与指南有助于确保 Grafana 的 UI 与 UX 在整个产品中保持一致。

在我们为 Storybook React 组件库（[grafana/ui](https://developers.grafana.com/ui/latest/index.html?path=%2Fdocs%2Fdocs-overview-intro--page&pg=saga-design-system-shaping-the-future-of-user-experiences-at-grafana-labs&plcmt=in-text)）添加文档与组件示例的内部工作基础上，Saga 又往前走了一步。通过一个集中化的设计组件、模式与指南仓库，Saga 确保工程师与设计师能更高效地创造一致的体验，无论身处哪个产品领域。

在内部，我们一直在用 Saga 构建并支撑我们的应用与插件。通过这次公开发布，我们希望分享我们的设计系统，让每个人都能用同样出色的体验来创建应用与插件。

## Saga 设计系统如何运作

我们致力于帮助 Grafanista 与社区成功采用 Saga 资产。为确保做到这点，Saga 团队管理与支持 Figma 资产与 React 组件。而随着 Saga 成长并解决更复杂的问题，我们依靠以下指导原则来确保尽可能为用户提供最大价值：

- **通用（Universal）。** Saga 中没有任何部分或方案是 Grafana 某个单一产品功能专属的。它们都能被 Grafana Labs 的其他产品使用。
- **可访问（Accessible）。**[可访问性](https://grafana.com/developers/saga/Foundations/Accessibility/accessibility-overview?pg=blog&plcmt=body-txt)不是事后补丁，而是每个组件与模式的根本组成部分。我们致力于做出尽可能包容的产品，随着 Saga 迭代，Grafana 及运行于其中的应用与插件会变得越来越可访问。
- **灵活（Flexible）。** Saga 组件被设计为能从单个组件支持广泛的配置组合，以适配尽可能多的用例。
- **一致（Coherent）。** 我们遵循 Grafana 中已建立的视觉样式与模式，以维持一致的体验。
- **明确（Defined）。** Saga 组件的文档写清了明确的限制，因此很容易理解一个组件应如何、何时使用，以及为什么它比其他相似组件或模式更好。
- **独特（Distinct）。** 每个组件或模式都填补了一个独特的空缺，而该空缺无法由现有组件/模式合理解决。

### 我们如何支持使用与采用

Saga 团队与设计师、开发者保持开放的沟通渠道很重要，这能提升所有人的认知、使用与采用。我们计划通过多种方式保持参与：

- 我们的 [GitHub 项目](https://github.com/orgs/grafana/projects/176/views/4)对所有人可见，可以了解我们现在和未来在做什么。这是跟踪任何贡献工作的好地方。
- 我们鼓励向 [Saga](https://github.com/grafana/design-system) 及其[组件](https://github.com/grafana/grafana/tree/main/packages/grafana-ui/src/components)贡献代码。
- 在内部，我们有专门的 Slack 频道，并经常举办反馈会来收集建设性反馈并迭代工作。

## Saga 的下一步

在揭幕 Saga 的同时，我们对卓越与持续改进的承诺始终坚定。这只是我们提升所有 Grafana 产品用户体验与设计旅程的开端。未来几个月，我们计划扩充设计系统中的内容，引入新的组件、指南与工具（例如用于提升页面间一致性的页面模板），赋能每个人创新并交付更卓越的用户体验。

你可以在 [Saga 站点](https://grafana.com/developers/saga/About/overview?pg=blog&plcmt=body-txt)的[路线图](https://grafana.com/developers/saga/About/roadmap?pg=blog&plcmt=body-txt)上找到我们的季度计划。我们坚持迭代式方法，让 Saga 始终处于设计创新的前沿、与我们的核心价值观紧密对齐，并为用户提供尽可能最佳、最顺畅的体验。

下图示意 Saga 在设计到交付之间的位置：

```
  ┌───────────────────────────────────────────────────────┐
  │  Saga 设计系统                                         │
  │                                                       │
  │  ┌──────────────┐   ┌──────────────────────────────┐  │
  │  │ Figma 资产    │   │ Storybook / grafana/ui        │  │
  │  │ （设计侧）     │   │ （React 组件，开发侧）          │  │
  │  └──────┬───────┘   └──────────────┬───────────────┘  │
  │         │                          │                  │
  │         └────────────┬─────────────┘                  │
  │                      ▼                                │
  │  ┌──────────────────────────────────────────────────┐ │
  │  │ 文档层：不只有「怎么用」，还有「为什么这样用」      │ │
  │  │ ├─ 组件 usage / 限制                             │ │
  │  │ ├─ 文案撰写指引（如 Alert 各版本何时用）           │ │
  │  │ └─ Foundations：可访问性等                        │ │
  │  └──────────────────┬───────────────────────────────┘ │
  │                     ▼                                 │
  │  ┌──────────────────────────────────────────────────┐ │
  │  │ 产出：Grafana 主体 + 各类应用/插件共享同一套体验    │ │
  │  └──────────────────────────────────────────────────┘ │
  └───────────────────────────────────────────────────────┘
```

设计资产与代码组件由同一份文档串联，这是让「设计稿」与「实际实现」不漂移的关键。

> 💡 **译注**：设计系统（design system）与组件库（component library）不是一回事。组件库只给出可用的代码，设计系统还要回答「什么时候该用它、什么时候不该用、文案怎么写」。Saga 的差异化正在于后者 —— 它把「为什么」写进文档，而不仅是 API 说明。

务必在下一个项目中使用 [Saga](https://grafana.com/developers/saga/About/overview?pg=saga-design-system-shaping-the-future-of-user-experiences-at-grafana-labs&plcmt=in-text)，并持续关注以了解更多信息、掌握它的进展。

---

## 总结

**关键结论**

- 这次发布体现了我们对提升透明度、赋能团队、拥抱开源原则与促进多样性的承诺，同时交付卓越的用户体验
- Saga 团队与设计师、开发者保持开放的沟通渠道很重要，这能提升所有人的认知、使用与采用
- 未来几个月，我们计划扩充设计系统中的内容，引入新的组件、指南与工具（例如用于提升页面间一致性的页面模板），赋能每个人创新并交付更卓越的用户体验

**行文脉络**

- 为什么我们创建 Saga 设计系统
- Saga 设计系统如何运作
- Saga 的下一步

*（本段由正文结构与核心要点自动整理。）*
