# Grafana UI 改版初探：打造更清晰、更一致的用户体验

> 原文标题：An early look at the Grafana UI refresh: Building a clearer, more consistent user experience
> 原文链接：https://grafana.com/blog/an-early-look-at-the-grafana-ui-refresh-building-a-clearer-more-consistent-user-experience/
> 发布日期：2026-11-12

---

## 核心要点

- 这是自 Grafana 7 以来最大的一次视觉改版，第一阶段随 Grafana 13.3 发布，目前在 Grafana Cloud 与自建版中都处于 public preview
- 三处最直观的变化：全新的默认浅色与深色主题（配色按可访问性合规来设计）、减少可用的 UI 组件及其变体、重做字体 / 边框 / 阴影等视觉基础元素
- 这是一次视觉改版（visual refresh），不是重新设计（redesign）：导航结构不变，对插件没有破坏性变更
- 自建版可用 `grafana.visualDesignRefresh` feature toggle 开启，随时可以切回旧样式
- 方法上先做内部 dogfooding 再公开预览，通过社区 Slack 与临时应用内问卷收集反馈，并公开讨论这些反馈
- 团队的直接动因是设计债：快速迭代导致视觉线索、工作流与 GUI 不一致甚至相互冲突

## 导读

Grafana 支持的用例越来越多，界面也随之积累了设计债——同样的交互在不同页面长得不一样，多个区域同时争夺注意力。这篇文章解释了团队为什么选择在这个时点做自 Grafana 7 以来最大的一次视觉改版，以及「审美」为什么被当成可用性问题而不是装饰问题。文中给出的理由之一是：当越来越多工作流迁移到终端和 agentic 聊天界面后，仍然留在传统 UI 里的那些旅程，必须把清晰与一致做到极致。读完你能知道第一阶段改了什么、怎么开启、以及这次改动的边界在哪（不改导航、不破坏插件）。

---

无论你是在调查一次故障，还是只是在探索数据，一个清晰、一致的 UI 都能帮你更快地在工作流之间切换、找到关键信息。随着 Grafana 成长为支持更多用例，我们看到了改进这一体验的机会。所以在 [Grafana 13.3 发布](https://grafana.com/blog/grafana-13-3-release-all-the-latest-features/?pg=an-early-look-at-the-grafana-ui-refresh-building-a-clearer-more-consistent-user-experience&plcmt=in-text)中，我们推出了自 Grafana 7 以来最大一次视觉改版的第一阶段。

我们分阶段推进这项工作，改版后的 UI 目前已在 Grafana Cloud 与自建版 Grafana 中处于 public preview，你的反馈将在很大程度上决定接下来怎么做。

本文会带你更仔细地看：我们为什么决定现在做这个改动、为什么认为视觉美学对 UI 很重要，以及它会给 Grafana 的用户体验带来什么影响。你还可以对照官方发布的演示，看看其中部分视觉更新。

## 从「为什么」开始

> "Purposes are deduced from behavior, not from rhetoric or stated goals."
> 目的要从行为反推，而不是从修辞或宣称的目标。
> ——[Donella Meadows](https://www.chelseagreen.com/product/thinking-in-systems/)

在 Grafana Labs，我们的文化鼓励个人与团队去识别用户需求、快速构建方案、迭代交付、并公开地工作。这让 Grafana 覆盖了非常广泛的用例。但快速前进也会带来挑战，其中之一就是设计债——它导致视觉线索、工作流与 GUI 不一致，有时甚至相互冲突。我们清楚这些挑战，但我们的注意力始终坚定地放在提供新功能、支持尽可能多的用例上。

与此同时，在过去一年里，产品设计团队与工程师合作，为 [Grafana Assistant](https://grafana.com/products/cloud/ai-assistant/?pg=an-early-look-at-the-grafana-ui-refresh-building-a-clearer-more-consistent-user-experience&plcmt=in-text) 和 [Assistant Workspace](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/workspace/?pg=an-early-look-at-the-grafana-ui-refresh-building-a-clearer-more-consistent-user-experience&plcmt=in-text) 这类 AI 方案构建了新的交互模式。构建这些模式打开了一扇好奇心之门，我们开始试验新的视觉形式、颜色、形状与效果，为这次改版打下了基础。

通过这项工作，我们对 UI 风格与美学的取向发生了演进，目的也随之演进：除了支持新的工作流与用例，我们还想让 Grafana 各处的交互与设计模式更加一致。这次改版就是朝这个目标迈出的第一步。

## 视觉风格与可用性

> "The aesthetic quality of a product is integral to its usefulness."
> 产品的美学品质是其有用性不可分割的一部分。
> ——[Dieter Rams](https://www.vitsoe.com/us/about/good-design)

那么，为什么要投入视觉风格？为了保持相关性？为了促进销售对话？因为看起来酷？

这些理由都成立，但在 Grafana Labs，产品设计师首先是功利主义者。我们相信数字产品应当带着清晰的目的与功能存在。我们认为每一种颜色、字体样式和线条都应该建立起清晰的信息层级，帮助用户快速理解页面上有什么，最终让我们的产品更易用。

随着越来越多工作流转向终端和 agentic 聊天界面，我们认为现在投入视觉风格，是 Grafana 未来可用性的基础。当更少的用户旅程依赖传统 UI 时，那些仍然依赖它的旅程必须把清晰与一致做到极致。

### 新在哪里：更近地看

这次改版的第一阶段聚焦于让 Grafana UI 在各类工作流与组件之间更清晰、更一致，同时给你时间适应这些变化。以下是一些亮点：

- **全新的默认浅色与深色主题：** 这些主题使用全新的配色方案，在设计上就具备更好的可访问性合规性。
- **组件之间更一致：** 我们已经开始减少可用的 UI 组件及其变体数量。这意味着用户只需要学一次某个交互或模式，就能在整个平台里复用。
- **新的字体样式、边框与阴影：** 通过重做视觉基础元素、让它们以成比例且可扩展的方式工作，我们建立起层级与视觉信息的层次。在审计过程中，我们注意到 UI 里有很多区域在争夺用户的注意力。我们正在走向这样一个状态：你能立刻理解页面上最重要的是什么，从而更快、更高效地完成任务。你会在 Grafana 的组成单元——包括卡片、panel 和抽屉（drawer）——中看到这些变化。

我们正在逐步推出这次视觉改版，让 Grafana 贡献者与用户有时间适应，而不至于打断关键工作流。重要的是，这是一次视觉改版，不是重新设计。现有的导航保持不变，对插件也没有破坏性变更。

要在自建版 Grafana 里试用新 UI，启用 `grafana.visualDesignRefresh` feature toggle 即可。你随时可以切回之前的样式。

public preview 的完整变更列表请[见我们的文档](https://grafana.com/whats-new/2026-10-26-grafana-visual-ui-refresh/?pg=an-early-look-at-the-grafana-ui-refresh-building-a-clearer-more-consistent-user-experience&plcmt=in-text)。

> 💡 **译注**：这里「visual refresh 而非 redesign」的区分不只是措辞洁癖，它决定了升级的风险面。redesign 通常意味着信息架构、导航层级、交互流程的重新组织，代价是用户的肌肉记忆作废、插件依赖的 DOM 结构与样式钩子可能失效；visual refresh 只动视觉层（配色、字体、间距、阴影、圆角），语义与结构保持，所以能有 feature toggle 这种「随时切回」的退路。同时也能理解为什么团队先做内部 dogfooding：审美改动的分歧往往是主观的，等做到「完美」再发布几乎不可能收敛，先在内部让不同团队用起来、把冲突意见摊开，比闭门迭代一年更快逼近可用版本。文中引用的 Donella Meadows 那句「目的要从行为反推，而不是从声称的目标」正是这个意思——真实诉求写在用户怎么用上，而不在需求文档里。

## 好奇心、监测与反馈

> "There are three key practices needed in order to build and maintain a circle of competence: curiosity and a desire to learn, monitoring, and feedback."
> 要建立并维持一个能力圈，需要三项关键实践：好奇心与求知欲、监测、反馈。
> ——[Shane Parrish & Rhiannon Beaubien](https://www.penguinrandomhouse.com/books/755611/the-great-mental-models-volume-1-by-shane-parrish-and-rhiannon-beaubien/9780593720011/)

好奇心是 Grafana Labs 产品设计师的关键特质，而我们知道，统一 Grafana 的外观与手感意味着要做出可能引发强烈反应的选择。这就是为什么学习、收集反馈、监测反应一直是我们的流程核心。

我们本可以花一年时间去打磨一个自认为完美的新视觉风格、跑上数百轮内部迭代，但我们选择从改版 UI 的早期内部 dogfooding 开始。这带来了公司里各位 Grafanista 坦诚的讨论与意见，帮助我们把视觉改版快速迭代到一个「不公开工作就不可能达到」的版本。

现在改版已进入 public preview，你的反馈对于我们如何继续打磨视觉风格至关重要。通过我们的[社区 Slack](https://slack.grafana.com/?pg=an-early-look-at-the-grafana-ui-refresh-building-a-clearer-more-consistent-user-experience&plcmt=in-text) 和一个临时的应用内问卷，你可以直接告诉我们哪些做得好、哪些需要改进、以及我们可能漏掉了什么。我们会公开地监测并讨论这些反馈，帮助放大你的声音、并在整个组织内分享。你的回应将深刻影响改版未来的迭代方向。

我们非常期待听到你的想法，也期待继续朝一个对所有 Grafana 用户都更大胆的视觉体验演进。

---

## 总结

- **这是一次视觉层改动，风险可控。** 导航不变、插件无破坏性变更、feature toggle 可随时回退——这三点决定了升级到 Grafana 13.3 之后你可以放心先开起来看，不满意就关掉。
- **改动的三个抓手值得记住：** 主题（配色重做，按可访问性合规设计）、组件收敛（减少组件与变体数量，一个交互学一次）、视觉基础元素（字体 / 边框 / 阴影按比例化重构，建立层级）。前两项影响「学一次用到处」，第三项影响「一眼看出什么最重要」。
- **「审美即可用性」在这个时点有具体背景。** 当越来越多工作流搬到终端和 agentic 对话里，留在图形界面上的旅程变少了，但它们往往是更需要精确判断的那些；此时界面的清晰度对整体效率的边际影响反而变大。
- **设计债的成因值得对照自己的项目。** 文章把设计债归因于「快速前进 + 优先新功能 + 支持尽可能多用例」这组组合，这在任何长期演进的产品里都成立。它不会立刻造成故障，但会持续抬高每次新增功能的心智成本。
- **反馈渠道是这次改版的一部分，而不只是客套。** 社区 Slack 加临时应用内问卷、并公开讨论收集到的意见，说明第一阶段之后还有若干个阶段，具体往哪走取决于实际使用反馈。
