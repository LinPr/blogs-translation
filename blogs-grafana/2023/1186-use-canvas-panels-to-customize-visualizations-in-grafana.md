# 用 Canvas panel 定制 Grafana 中的可视化

> 原文标题：Use Canvas panels to customize visualizations in Grafana
> 原文链接：https://grafana.com/blog/use-canvas-panels-to-customize-visualizations-in-grafana/
> 发布日期：2023-05-12

---


## 核心要点

- 在今年早些时候的 Grafana 9.4 发布中，我们对 Canvas 做了一批重大增强，包括在元素之间绘制连接线、添加 data link，甚至新增了 server 元素
- Canvas panel 将在 Grafana 10 中正式可用（Generally Available），它把 Grafana 的能力与自定义元素的灵活性结合在一起
- 也会讨论用户如何从 Canvas panel 中获益，并回顾我们在 Grafana 9.5 所包含的 beta 版本中做出的几项升级
- 建议你看一下下面这个 Grafana 9.4 视频，它概述了元素间连接、server 元素类型集成等额外能力
- 这正是 Grafana 用户 Dave Pinnock（@dp106）在关于 Canvas panel 的活跃社区讨论中展示的做法

## 导读

Canvas panel 将在 Grafana 10 中正式可用（Generally Available），它把 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 的能力与自定义元素的灵活性结合在一起。[Canvas 可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)是可扩展的、由表单构建的面板，你可以用它把元素精确放置在静态与动态布局中。这让你能够以标准 Grafana 面板无法做到的方式设计自定义可视化并叠加数据，而且全部都在 Grafana 的 UI 中完成。（全文分 4 个小节展开。）

---

如果你用过流行的 UI 与网页设计工具，那么设计 Canvas panel 会让你觉得非常熟悉。下面我们来看看这个特性是如何开发出来的，也会讨论用户如何从 Canvas panel 中获益，并回顾我们在 [Grafana 9.5](https://grafana.com/blog/2023/04/26/grafana-9.5-release/?pg=use-canvas-panels-to-customize-visualizations-in-grafana&plcmt=in-text) 所包含的 beta 版本中做出的几项升级。

## Grafana Canvas panel 的由来

在不算太久远的过去，大多数商业软件都是用 Windows Form Designer 实现的。这个工具让非程序员也能通过基本的点击式 [WYSIWYG](https://en.wikipedia.org/wiki/WYSIWYG) 编辑器实现复杂的用户界面。虽然很多人不喜欢它，但其强大与灵活是显而易见的。Grafana 支持用高层可视化组件创建仪表盘，我们当初创建[最初的 canvas panel](https://github.com/grafana/grafana/pull/37279)，正是为了对更小的元素提供显式控制。

> 💡 **译注**：WYSIWYG（What You See Is What You Get）即「所见即所得」。在 Grafana 的语境里，标准面板（time series、stat、table 等）是「给数据、自动排版」；Canvas 则相反——你先画布局，再把数据绑到元素属性上，类似 Figma 或画布式设计工具，因此更适合机房平面图、产线示意、架构拓扑这类需要精确摆放的场景。

## 早期开发

Canvas panel 的核心结构从一开始就是稳定的。它包含一个 scene 类，持有画布上所有元素的树形结构。从 Canvas panel 的 JSON 中可以清楚看到这个结构。这些元素又各自拥有属性——比如背景图、颜色、文本等——这些属性可以绑定到数据，也可以是固定值。

即使结构稳定，我们在开发早期也需要做出一些关键决策。首先，我们必须确定[如何处理元素移动与管理选中状态](https://github.com/grafana/grafana/pull/40179)。虽然我们可以自己写这套功能，但那会让开发延迟好几个月。在尝试了几种不同方案后，我们最终选择了 [Moveable](https://github.com/daybrush/moveable/) 与 [Selecto](https://github.com/daybrush/selecto) 这两个库。

在底层，当你点击拖拽某个元素时，moveable 库会捕获拖拽事件，并仅对 DOM 元素应用一个 CSS transform。但仅应用 transform 不足以让改动持久化。在拖拽结束事件中，我们会把元素的位置「保存」进面板的 JSON 模型。

接下来，我们必须[实现一个基础版的约束系统](https://github.com/grafana/grafana/pull/40404)，用它决定元素如何响应面板尺寸的变化。这个系统后来变得复杂得多，我们在本文后面会讲到。这个基础约束系统表现为每个元素上的 anchor 对象，带有 top、bottom、left、right 这些基本布尔属性。

在基础约束系统之外，我们还需要[实现一个编辑器来管理 canvas 元素属性](https://github.com/grafana/grafana/pull/40404)。有了这个基础编辑器，用户就可以往画布上添加新元素、修改属性、管理图层顺序。

基础约束系统有固有的局限。如果我们[想支持响应式、灵活的布局](https://github.com/grafana/grafana/pull/47911)，就必须做得更好。经过调研与排查，我们最终采纳了 [Figma 对约束的理解](https://help.figma.com/hc/en-us/articles/360039957734-Apply-constraints-to-define-how-layers-resize)。从高层看，canvas 元素有一个 constraint 属性，分为垂直与水平两类约束。把约束拆到两个轴上，可以让你做出更灵活的设计。

核心布局引擎就位后，我们得以专注于各种其他改进，包括加入内联编辑器、右键菜单，以及[指标值（metric value）之类能让你快速接入数据的元素](https://github.com/grafana/grafana/pull/55205)。

用 Canvas panel，你可以把元素精确放置在静态与动态布局中。这样你就能以标准 Grafana 面板无法做到的方式设计自定义可视化并叠加数据。举例来说，假设你想对 SQL 可用性组有一个整体视角：先用 Canvas panel 搭出系统的高层视图，再把数据绑定到可视化上、设置颜色阈值，就能一眼看出系统状态。这正是 Grafana 用户 Dave Pinnock（[@dp106](https://github.com/dp106)）在[关于 Canvas panel 的活跃社区讨论](https://github.com/grafana/grafana/discussions/56835?sort=new#discussioncomment-5242332)中展示的做法。

Canvas panel 并不只适用于经典的合成监控（synthetic monitoring）场景，它同样可以延伸到对真实物理系统的监控。例如，我们见过用户[构建面板](https://github.com/grafana/grafana/discussions/56835?sort=new#discussioncomment-5023690)，基于 InfluxDB 中存储的传感器数据展示办公室工位与房间的占用情况。这些只是人们利用自定义背景图与自定义元素叠加来绑定数据的部分用法。

## 近期开发进展

在今年早些时候的 [Grafana 9.4 发布](https://grafana.com/blog/2023/02/28/grafana-9.4-release/?pg=use-canvas-panels-to-customize-visualizations-in-grafana&plcmt=in-text)中，我们对 Canvas 做了一批重大增强，包括在元素之间绘制连接线、添加 data link，甚至新增了 server 元素。

内容很多，我们逐一来看看！首先，建议你看一下下面这个 Grafana 9.4 视频，它概述了元素间连接、server 元素类型集成等额外能力。

### 连接属性

连接线支持基于固定值或字段值设置大小与颜色，因此你可以轻松地把数据的含义可视化出来。例如在 service graph 中，你可以根据连接线的大小与颜色，毫不费力地看出哪条路径的请求更多。

### Data link

Canvas 现在允许用户方便地加入 data link，这能显著提升面板的功能与实用性。通过在 canvas 元素（例如指标值元素）上添加 data link，你可以无缝跳转到 Grafana 内的相关仪表盘。

这个新特性不仅为用户提供了更全面、更准确的信息，也带来了更直观、更顺畅的体验。在关闭内联编辑的情况下，你只需把鼠标悬停在已连接的元素上，就能快速访问 data link，让跟进复杂系统状态比以往更容易。

下图示意 Canvas panel 的组成结构与数据绑定关系：

```
   一个 Canvas panel = scene（树形结构）
   ┌──────────────────────────────────────────────────────────┐
   │ scene                                                    │
   │  ├─ element: background（自定义背景图 / 固定值）        │
   │  ├─ element: metric value  ──▶ 绑定 PromQL 查询          │
   │  │     ├─ constraint: 水平 left/right                    │
   │  │     ├─ constraint: 垂直 top/bottom                    │
   │  │     └─ data link ──▶ 跳转相关 dashboard              │
   │  ├─ element: server        ──▶ 绑定字段值                │
   │  └─ connection             ──▶ 大小/颜色随字段值变化     │
   └──────────────────────────────────────────────────────────┘
              │                            ▲
              │ 面板尺寸变化               │ 数值 / 阈值颜色
              ▼                            │
      Figma 式双轴约束重排            底层数据源（Prometheus 等）
```

布局由约束驱动，外观由数据驱动，这是 Canvas 与标准面板最本质的分工差异。

## 更多内容即将到来

Grafana 中的 Canvas panel 自诞生以来已经走了很远，如今是创建自定义可视化的强大工具。它的灵活与多能使其独树一帜，让用户能够轻松创建复杂布局与设计。加上最近引入的连接线与 data link 等改进，Canvas panel 的能力比以往更强。

展望未来，我们计划与社区合作来共同塑造这个面板的发展。我们也在考虑改进画布设计的用户体验，包括加入新的元素类型、探索根据数据形状自动生成布局的方法，以及改善与其他可视化软件的集成。

我们迫不及待想看用户用这些新工具创造出什么，以及他们会如何继续拓展 Grafana 的可能性边界。与此同时，我们非常希望听到你对 Canvas 的反馈。请看[这个 Github 讨论](https://github.com/grafana/grafana/discussions/56835)并加入对话！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 在今年早些时候的 Grafana 9.4 发布中，我们对 Canvas 做了一批重大增强，包括在元素之间绘制连接线、添加 data link，甚至新增了 server 元素
- Canvas panel 将在 Grafana 10 中正式可用（Generally Available），它把 Grafana 的能力与自定义元素的灵活性结合在一起
- 也会讨论用户如何从 Canvas panel 中获益，并回顾我们在 Grafana 9.5 所包含的 beta 版本中做出的几项升级

**行文脉络**

- Grafana Canvas panel 的由来
- 早期开发
- 近期开发进展
- 更多内容即将到来

*（本段由正文结构与核心要点自动整理。）*
