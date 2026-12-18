# Grafana panel 标题：为什么我们从居中改为左对齐

> 原文标题：Grafana panel titles: Why we changed from center to left-aligned
> 原文链接：https://grafana.com/blog/grafana-panel-titles-why-we-changed-from-center-to-left-aligned/
> 发布日期：2023-11-09

---


## 核心要点

- 1. 提升菜单的可发现性 2. 为每个元素分配独立空间 3. 让每个元素只对应一种鼠标交互
- 2020 年，用户群体中开始浮现可用性与可访问性问题
- %3Aquality(90)%2F&w=3840&q=75)
- 自从 Grafana 创造者 Torkel Ödegaard 在 10 年前向 Grafana 提交第一个 commit以来，我们一直重视社区反馈
- 感谢你参与 Grafana 今年的变革之旅 —— 也感谢过去 10 年的陪伴

## 导读

随着 Grafana 这些年不断演进，我们的 panel header 也在变化。为了改进，我们不断添加设计选项，这让 panel 更全面，但界面也愈发复杂。这是一个没有路线图的持续适配过程 —— 初衷良好，却开始带来意料之外的挑战。（全文分 3 个小节展开。）

---

我们试图通过 [Grafana 9.5 版本中重新设计的 panel header](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v9-5/?pg=grafana-panel-titles-why-we-changed-from-center-to-left-aligned&plcmt=in-text#redesigned-dashboard-panel-is-generally-available)来解决这些挑战。该重设计意在支撑这些年涌现出的各种 Grafana 用例。如今，我们重设计的 panel header 已被广泛用于 dashboard 之外的场景，包括我们的 [React 与 Angular panel](https://grafana.com/developers/plugin-tools/migration-guides/migrate-angularjs-to-react/?pg=blog&plcmt=body-txt)；Grafana 的其他部分也开始整合它们。例如 [Grafana app 插件](https://grafana.com/grafana/plugins/app-plugins/?pg=blog&plcmt=body-txt)已成功采用新的 panel header，暗示了它可观的潜力。

话虽如此，发布这个新的 panel 设计的过程就像坐过山车。我们收到社区各式各样的反应 —— 有对新改进的正面反馈，也有对适应新细节（比如标题位置）的不满。此外，我们听说这次重设计带来了学习成本，对长期使用 Grafana 的用户尤其如此。

通过这篇博客，我们希望达成几件事。第一，提供一些背景，带你了解最近 panel header 重设计背后的「为什么」与「怎么做」。第二，讨论一个简单的设计元素如何对 Grafana 动态的未来产生重大影响。

## Grafana panel header：简史

先解释一下 panel header 重设计背后的历史。

2020 年，用户群体中开始浮现可用性与可访问性问题。一个重要问题围绕 panel 菜单展开。要访问它，用户必须点击 panel 标题；这个操作会显示一个只在 hover 时可见的小箭头图标 —— 一个反直觉的流程，既无法用键盘访问，也偏离了熟悉的菜单模式。

%3Aquality(90)%2F&w=3840&q=75)

麻烦不止于此。没有标题的 panel 也带来问题 —— 菜单与拖拽区域最终与 panel 的可视内容重叠。panel 元素缺少专属空间，导致布局杂乱：链接与描述挤在一起，描述图标在标记错误时消失，某些元素同时响应拖拽与点击动作。

同时，社区对更可扩展的 panel header 的需求也在增长。比如对插件开发者 —— 那些让外部服务能与 Grafana 连接起来的人 —— 我们的默认选项尤其有限。除了显示标题，用户还在 panel header 里加入描述、panel 链接、time shift、流式状态与告警，以便为 dashboard 增加更多上下文与功能。

结果就是一个越来越复杂的 panel header —— 以及一个无法回避的事实：必须重设计，才能造出更友好的 Grafana 界面。

## Grafana panel header 重设计：穿越雷区

启动重设计任务时，我们聚焦三个目标：

1. 提升菜单的可发现性
2. 为每个元素分配独立空间
3. 让每个元素只对应一种鼠标交互

第一个挑战是元素摆放。扫描 Grafana 中形形色色的 panel —— 从 dashboard 与 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 到 [app 插件](https://grafana.com/grafana/plugins/app-plugins/?pg=blog&plcmt=body-txt)与原生功能 —— 我们注意到它们有三个共同点：标题、操作区、可视化。

我们意识到 panel 本质上就是一张卡片，而卡片是一种常见 UI 元素：标题在左、菜单在右。这个简单的观察指引我们把菜单放在右侧，也正是用户直觉上会去找的位置。

%3Aquality(90)%2F&w=3840&q=75)

我们同样把左上角 —— 视野的焦点 —— 分配给 panel 标题。这个位置节省空间、能容纳长标题和 time shift 之类的附加元素，也与应用中 panel 的单列布局很契合。

%3Aquality(90)%2F&w=3840&q=75)

我们确实意识到移动标题位置可能有风险。这与传统居中标题差异很大，而那是长期用户熟悉、并围绕其搭建了大量 dashboard 的布局。

但我们发现，这种传统布局最终是对空间的不高效利用，也无法容纳越来越多在开发更复杂 panel 的社区成员。所以我们为重设计设定了更宏大的目标：*新的 panel header 应该对所有人都可用，无论他们做的是 dashboard、插件，还是用 [Grafana Scenes](https://grafana.com/blog/2023/08/03/new-in-grafana-10-grafana-scenes-for-building-dynamic-dashboarding-experiences/?pg=grafana-panel-titles-why-we-changed-from-center-to-left-aligned&plcmt=in-text) 做的 [scenes](https://grafana.com/developers/scenes/core-concepts/?pg=blog&plcmt=body-txt#scene)**。

### 技术挑战

设计之旅接下来把我们带到实现环节。我们面对的是：

- 过时的组件，比如菜单、标题、错误提示、链接，全都同居在 Grafana dashboard 的核心代码里
- 无法创建能模仿 panel header 观感的自定义插件
- 充满 bug 的代码，损害用户体验与可访问性

本着「永远让代码比你发现它时更好」的信条，我们选择投入时间做真正的改造，而不是快速打补丁。

改变 panel header 的对齐方式需要在共享组件中实现，而我们 Grafana UI 包中的 **PanelChrome** 组件成了理想候选。该包中的组件（包括 **PanelChrome**）本就被设计为广泛使用：不仅用于 Grafana dashboard，也用于插件或 Grafana Scenes。

**PanelChrome** 的结构高度灵活，其 API 允许开发者传入任何内容，但它并不保证产品范围内统一的 panel header 外观。所以我们必须弄清如何把 panel header 中展示的选项标准化，同时保留组件在 dashboard 页面之外使用时的灵活性。

最终，我们为 Grafana panel header 设计的新架构，是声明式 API 与属性之间的混合体 —— 既结构化，又给插件开发者和 Grafana Scenes 等项目留出灵活性。

## Grafana panel header：讨论仍在继续

令我们兴奋的是，panel header 重设计的影响超出了最初预期，并在 Grafana 下一代[插件开发](https://grafana.com/docs/grafana/latest/developers/plugins/?pg=blog&plcmt=body-txt)中发挥作用。更多增强正在路上，比如 [UI extensions](https://grafana.com/developers/plugin-tools/ui-extensions/?pg=blog&plcmt=body-txt)。

但我们很想听到你更多的想法。自从 Grafana 创造者 Torkel Ödegaard 在 10 年前[向 Grafana 提交第一个 commit](https://grafana.com/blog/2023/06/16/celebrating-grafana-10-torkels-top-10-moments-from-a-decade-of-dashboarding/?pg=grafana-panel-titles-why-we-changed-from-center-to-left-aligned&plcmt=in-text)以来，我们一直重视社区反馈。我们想进一步了解你在新的、改进后的 Grafana panel header 上的具体体验。我们的重设计没有覆盖哪些用例？它在哪些地方表现优秀？为便于交流，我们提供了一个[社区链接](https://community.grafana.com/t/the-panel-title-is-not-centered/85506/?pg=blog&plcmt=body-txt)来收集你的宝贵洞察。

我们的方法是理解并评估用户与 panel header 的广泛交互方式。我们乐于了解更多用例，因为这能为关于未来发展的讨论提供输入。

感谢你参与 Grafana 今年的变革之旅 —— 也感谢过去 10 年的陪伴。为即将到来的更多进步干杯。❣️

下图对比重设计前后的 header 结构：

```
  旧结构（标题居中，菜单藏在标题点击里）
  ┌────────────────────────────────────────────────┐
  │             Panel 标题  ⌄                       │
  │  （点击标题才出菜单，chevron 仅 hover 可见）      │
  │  链接 + 描述挤在一起；无标题时与图形重叠          │
  └────────────────────────────────────────────────┘

  新结构（标题左对齐，菜单独立在右）
  ┌────────────────────────────────────────────────┐
  │  Panel 标题  [timeshift] [streaming]      ⋮ 菜单 │
  │  ────────────────────────────────────────────── │
  │  每个元素独占空间，且只对应一种鼠标交互           │
  │  ────────────────────────────────────────────── │
  │                可视化区域                        │
  └────────────────────────────────────────────────┘
```

左对齐不只是审美选择：它把「标题 / 附加信息 / 操作」三块空间分离，从而同时解决了可发现性、空间分配与交互歧义三个问题。

> 💡 **译注**：`PanelChrome` 是 Grafana UI 包中包裹 panel 的「外框」组件（chrome 这里指窗口边框/装饰，不是浏览器 Chrome）。它负责渲染标题、菜单、加载态、错误态等外壳，而面板内容由插件或场景自行填充。把对齐逻辑放进 `PanelChrome` 而不是 dashboard 页面，才能让插件和 Grafana Scenes 复用同一套 header 行为。

---

## 总结

**关键结论**

- 1. 提升菜单的可发现性 2. 为每个元素分配独立空间 3. 让每个元素只对应一种鼠标交互
- 2020 年，用户群体中开始浮现可用性与可访问性问题
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- Grafana panel header：简史
- Grafana panel header 重设计：穿越雷区
- Grafana panel header：讨论仍在继续

*（本段由正文结构与核心要点自动整理。）*
