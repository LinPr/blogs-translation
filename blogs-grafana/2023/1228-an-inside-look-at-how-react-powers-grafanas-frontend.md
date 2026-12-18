# 深入看看 React 如何驱动 Grafana 前端

> 原文标题：An inside look at how React powers Grafana’s frontend
> 原文链接：https://grafana.com/blog/an-inside-look-at-how-react-powers-grafanas-frontend/
> 发布日期：2023-06-29

---


## 核心要点

- 2018 年，团队来到一个十字路口：要么从 Angular 1 迁移到 Angular 2，要么考虑其他选项
- t 2023 上的演讲启发，我们将探讨为什么我们选择为 Grafana 使用 React，以及这一路走来的收益与挑战
- 话虽如此，在 GrafanaCON 2023 上我们发布了 Grafana 10，其中包含我们构建下一代仪表盘运行时库的方案：Scenes
- 1. React 的生态庞大
- 2. React 的性能让我们能扩展

## 导读

Grafana 仪表盘让数百万用户得以可视化与分析他们的数据。而在这套被广泛使用的开源平台幕后工作的，是 React——一个用于构建用户界面的前端 JavaScript 库。（全文分 4 个小节展开。）

---

这篇文章受我[近期在阿姆斯特丹 React Summit 2023 上的演讲](https://portal.gitnation.org/contents/how-grafana-uses-react-to-power-the-world-of-observability)启发，我们将探讨为什么我们选择为 Grafana 使用 React，以及这一路走来的收益与挑战。我们也会分享我们在新的仪表盘运行时 [Scenes](https://grafana.github.io/scenes/) 中如何应对这些挑战。

## 讲故事时间：Grafana 为什么用 React

Grafana 并非一直使用 React。最初，它用的是 Angular——一个构建 Web 应用的框架。

2018 年，团队来到一个十字路口：要么从 Angular 1 迁移到 Angular 2，要么考虑其他选项。最终，团队决定换成 React，因为工作量与 Angular 迁移相当，而 React 提供了我们想利用的一系列优势。今天，我们用 React 驱动 Grafana 的整个前端，从仪表盘到 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 再到 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)——它带来了三项显著收益。

1. **React 的生态庞大。** 你知道那句常说的话「总有个 app 能干这个」吗？React 也是这样——只不过变成了「总有个第三方库能干这个」。接入这个生态让我们能更快交付特性、减少技术债。例如，我们想做一个叫 [canvas](https://grafana.com/blog/2023/05/11/use-canvas-panels-to-customize-visualizations-in-grafana/?pg=an-inside-look-at-how-react-powers-grafanas-frontend&plcmt=in-text) 的新面板类型，让用户自定义布局与 UI。一个叫 [Moveable](https://github.com/daybrush/moveable) 的第三方库帮了我们大忙，让我们比原本早几个月进入 beta 阶段。
2. **React 的性能让我们能扩展。** 内置的渲染优化，以及类组件的 `shouldComponentUpdate` 与 hooks 的依赖数组，让我们更容易优化代码性能，最终提供出色的用户体验。
3. **React 被广泛使用。** 由于 Grafana 是开源的，基于最流行的前端库这一点有助于促进社区对 Grafana 的贡献。

## 使用 React 的挑战

不过，Grafana Labs 在使用 React 时也遇到了一些挑战，尤其是在状态管理方面。

与 Angular 不同，React 从不自称框架，因此「用 React 时如何管理复杂的应用状态」这个问题长期没有定论。在 context 之前有 Redux，在 Redux 之前有那种老派的、单向传递 props 的做法。

Grafana 对此的做法是什么？把它们混着用——Redux、RxJS、props 与 context。随着 Grafana 逐渐成熟，这种做法是否可持续还有待观察。总的来说，我们认为团队应当使用最适合自身问题空间的状态管理工具。

> 💡 **译注**：这里说的「混着用」不是偷懒，而是 Grafana 的历史包袱与插件生态决定的。Grafana 的**面板插件是跨版本长期存在的第三方代码**，它们依赖旧的状态获取方式；同时 Grafana 的 app 里既有需要全局共享的状态（时间范围、变量、用户偏好），又有只属于单个面板的局部状态。于是：
>
> - **Redux**：全局、需被多个插件读取的状态（较早引入，历史存量最多）
> - **RxJS**：响应式数据流，尤其适合「时间范围变了 → 所有查询重新触发」这类扇出
> - **props**：最简单的父子传值
> - **context**：跨越中间层级的隐式传值
>
> 问题在于：**四条通路并存意味着「这个值到底从哪来」变得难以回答**——新同学要读一个变量，得先猜它走的是哪条路。这正是 Scenes 想收口的东西：把所有状态统一收敛到 RxJS 状态模型里，只留一条路。

选择用哪个方案的模糊性，是通用型开源库与平台的经典问题。Grafana 本身秉持[「大帐篷」理念](https://grafana.com/blog/2022/04/04/welcome-to-grafanas-big-tent-a-podcast-about-people-community-tech-and-tools-around-observability/?pg=an-inside-look-at-how-react-powers-grafanas-frontend&plcmt=in-text)，尽可能支持整个可观测性生态。这为我们的用户在可视化数据时提供了极大的灵活性，无论数据源是什么——Kubernetes 集群、树莓派、各种云服务，甚至 Google Sheets。但与此同时，当终端用户试图为自己构建最佳可观测性方案时，这也可能带来困惑。

我们在 React 上遇到的另一个挑战是它的 [hooks 范式](https://react.dev/learn#using-hooks)。

Grafana Labs 内部有些人对 hooks 表达了不满，因为它们引入了过期闭包（stale closure），并且需要学习与掌握 hook 规则。所谓的函数式组件，很少真的是纯函数。

Hooks 还引入了比以往更强的、对 React 运行时的耦合。「hook」这个名字就说明了这一点：你是在挂进 React 的内部，所以你需要理解那些内部。Hooks 远不是一种函数式抽象，因为你需要了解它们实现的内部细节。（当你试图单独测试一个 hook 时，这一点会更明显。）React 一直遵循函数式编程范式，而随着 hooks 的引入，它可能正在偏离那个范式、进入框架的领地。

尽管存在一些顾虑，hooks 对我们的开发者来说仍是一件强大的工具。和任何工具一样，它可能有学习曲线，但一旦掌握，就能极大提升开发过程。在 Grafana Labs，我们认识到探索与试验新工具、新方法论对持续改进开发流程的重要性。我们认可 hooks 为开发工作流带来的好处，并继续探索增强工具与流程的新方式。

## 新的仪表盘运行时：Grafana Scenes

话虽如此，在 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt) 上我们发布了 [Grafana 10](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-0/?pg=blog&plcmt=body-txt)，其中包含我们构建下一代仪表盘运行时库的方案：[Scenes](https://grafana.github.io/scenes/docs/getting-started)。这个方案简化了开发流程，降低了开发者的学习曲线。

在 Scenes 库中，每个组件订阅用 RxJS 构建的状态、渲染标记，并把回调通过管道送回状态模型。Scenes 并不取代 React，但它消除了使用复杂 hook 范式（例如 `useEffect` 与 `useCallback`）的必要，促成更干净的代码与更好的关注点分离。状态模型会负责处理必要的挂载副作用（mount effects），让开发过程更直观、更高效。

下图示意 Scenes 的单向数据流与 React hooks 的差别：

```
 React hooks 方式（组件自己管副作用）
 ┌──────────────────────────────────────────┐
 │  组件                                      │
 │   ├── useState（局部状态）                 │
 │   ├── useEffect（挂载/更新副作用）  ◀──┐  │
 │   └── useCallback（记忆化，防重渲染）  │  │
 │        └── 依赖数组写错 → 过期闭包 ────┘  │
 └──────────────────────────────────────────┘
   状态逻辑散落在各组件内部，难复用、难测试

 Scenes 方式（状态与视图分离）
 ┌────────────────┐   订阅    ┌──────────────┐
 │ 状态模型（RxJS）│─────────▶│   组件       │
 │  ├── 时间范围   │           │  只负责渲染  │
 │  ├── 变量       │◀─────────│  标记        │
 │  └── 查询结果   │  回调      └──────────────┘
 └────────────────┘
   挂载副作用由状态模型统一处理
   → 组件近乎纯函数，可单独测试
```

关键差别在「谁负责副作用」：hooks 让组件自己承担，Scenes 把它收到状态模型里。

我们相信新库会对我们的开发者产生变革性影响，也相信这种简化的做法会带来更积极的开发体验。尽管这个库仍处于早期开发阶段，我们很期待看到它继续演进，并改善我们构建仪表盘的方式。

想了解更多关于 Grafana Scenes——我们新的仪表盘运行时库——的内容，请查看近期 [GrafanaCON 2023 大会](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)上的[这场点播场次](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=blog&plcmt=body-txt)。

## 结论

尽管有挑战，React 仍是实现与维护复杂前端的强大工具。React 的通用性是关键，有了它，你就有自由去考虑无数种状态管理方案，并挑选最合理的那一个。

展望未来，重要的是要认识到：作为开源社区，我们有选择权。当某个工具不再能解决我们部署它要解决的问题时，我们可以重新审视问题，看哪里需要改进。但就目前而言，我们对改用 React 的决定很满意，并会在它对我们的用例仍然合理的前提下继续使用它。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与仪表盘的最简单方式。我们近期为慷慨的永久免费额度新增了特性，包括三个用户可使用全部企业级插件。而且有适合各种使用场景的方案。[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 2018 年，团队来到一个十字路口：要么从 Angular 1 迁移到 Angular 2，要么考虑其他选项
- t 2023 上的演讲启发，我们将探讨为什么我们选择为 Grafana 使用 React，以及这一路走来的收益与挑战
- 话虽如此，在 GrafanaCON 2023 上我们发布了 Grafana 10，其中包含我们构建下一代仪表盘运行时库的方案：Scenes

**行文脉络**

- 讲故事时间：Grafana 为什么用 React
- 使用 React 的挑战
- 新的仪表盘运行时：Grafana Scenes
- 结论

*（本段由正文结构与核心要点自动整理。）*
