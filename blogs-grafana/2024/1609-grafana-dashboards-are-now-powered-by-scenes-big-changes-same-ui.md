# Grafana 仪表盘现已由 Scenes 驱动：底层大变，UI 不变

> 原文标题：Grafana dashboards are now powered by Scenes: big changes, same UI
> 原文链接：https://grafana.com/blog/grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui/
> 发布日期：2024-11-01

---


## 核心要点

- 到了 10 月，在这样干了五个月后，我们已经把 dashboardScene 发布给了 85% 的 Grafana Cloud 用户，这意味着迁移已经可以面向我们的自托管用户了
- 小型仪表盘（4 个面板）：生成时间从 11.87s 降到 7.07s
- 中型仪表盘（11 个面板）：生成时间从 25s 降到 6.3s
- 大型仪表盘（200 个面板）：生成时间从 7.5min 降到 11s
- 2023 年 1 月迁移项目启动时，我们一致认为：要充分利用 Scenes 库，最好的办法是完全替换核心仪表盘代码，创建一个基于 Scenes 的新仪表盘运行时

## 导读

下次登录时你可能不会立刻察觉，但 Grafana 的前端已经经历了一次重大升级。我们最近把仪表盘架构迁移到了 [Grafana Scenes 库](https://grafana.com/developers/scenes/?pg=blog&plcmt=body-txt)，从而能够构建更稳定、更动态、更灵活的 Scenes 驱动仪表盘。（全文分 5 个小节展开。）

---

没错，UI 基本没变；但在底层，那个负责为全球数百万用户可视化仪表盘的引擎，大部分已经被重写了。本文解释我们为什么做这个改动、新架构如何工作，以及它如何帮助所有人（包括我们和你）从仪表盘中获得更多价值。另外，我们也会聊聊这次迁移将在未来开启哪些新可能。

## 我们为什么把 Grafana 仪表盘迁移到 Scenes

经历过迁移的人都知道，它往往既困难又昂贵。那我们为什么还要做？

因为 Grafana 项目已经[走过了 10 年](https://grafana.com/blog/2024/02/12/the-story-of-grafana-documentary-from-one-developers-dream-to-20-million-users-worldwide/?pg=grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui&plcmt=in-text)！十年的代码对任何组织来说都意味着大量变更，而对一个开源项目来说尤其棘手。在幕后，我们必须在关键组件里穿行于层层复杂性的网络中，而多年来收到的许多出色功能请求，我们实在无法实现。

比如，我们会收到来自仪表盘创建者和编辑者的这些请求：

- 能不能在一个仪表盘上支持多个不同的时间范围？
- 那多组嵌套的变量作用域呢，比如行级和面板级上的变量依赖于更高层定义好的变量？
- 能不能为面板和行创建分组与层级？能不能把面板排布到标签页里？
- 能不能只给某一行或某个面板显示 annotation？

而我们的回答总是类似这样：

「我们能做……但要硬改代码去实现这些功能会影响到产品的稳定性，这意味着长期来看你会遇到更多 bug，用户体验也会下降 :(」

当然，我们知道这不是个好答案，我们必须想出解决方案。

### Grafana Scenes 库的历程

最初我们想全部推倒重来！但那样行不通，因为正如 [Tesler 定律](https://en.wikipedia.org/wiki/Law_of_conservation_of_complexity)所说：复杂性无法被消除，只能被转移。

于是我们创建了 Grafana Scenes 库，把可视化仪表盘的那个引擎的复杂性挪到别处。本质上，Scenes 是一个前端库，提供直观、声明式的 API，让开发者能构建动态的仪表盘体验。（你可以在[这篇关于该库正式 GA 的博客](https://grafana.com/blog/2023/09/12/grafana-scenes-is-generally-available-start-building-highly-interactive-apps-today/?pg=grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui&plcmt=in-text)中了解更多。）

Scenes 库的诞生也是为了服务两类主要用户：

- **插件开发者**：他们构建类仪表盘体验（应用），不需要深入了解 Grafana
- **Grafana 仪表盘开发者**：他们管理核心的仪表盘可视化引擎

下面的时间线描述了 Scenes 库的历程：

## 我们如何把 Grafana 核心仪表盘迁移到 Scenes

2023 年 1 月迁移项目启动时，我们一致认为：要充分利用 Scenes 库，最好的办法是完全替换核心仪表盘代码，创建一个基于 Scenes 的新仪表盘运行时。

项目立项时我们定下了这些方针：

- **复用行之有效的部分**：虽然目标是替换核心仪表盘代码，但我们意识到有些 UI 组件可以复用。这种做法帮我们节省了时间，避免重造已经运作良好的功能——例如管理 annotation 设置、变量设置、所有数据源查询编辑器等的 UI 组件。
- **核心能力依赖 Scenes**：既然 Scenes 已经处理了模板化（templating）、查询、数据转换、布局和渲染这些基础能力，我们就专注于集成它们，而不是从零开始。
- **功能对齐优先**：首要任务是确保新仪表盘在我们推进任何花哨升级之前，完整匹配旧仪表盘的功能。小的 UI 改进可以有，只要不拖慢我们。

### 迁移阶段

##### 功能对齐阶段

以功能对齐为指引，我们用功能开关（`dashboardScene` 与 `dashboardSceneForViewers`）让新旧两套架构并行运行。到今年 5 月 3 日，我们团队——10 名工程师、1 名工程经理、1 名技术文档作者和 1 名产品负责人——达成了这一里程碑，使我们能够在 Grafana 11 中以公开预览的形式发布新的 `dashboardScene`。

##### 基于滚动发布通道的分阶段上线

为了把 `dashboardScene` 带给云用户，我们遵循 Grafana Labs 的[滚动发布策略](https://grafana.com/docs/rolling-release/?pg=grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui&plcmt=body-txt)，基本上是这样：

- 我们先把迁移带到测试与 canary 实例。
- 在不再发现问题之后，我们按通道（fast、instant、steady）在生产实例上逐步上线 `dashboardScene`。

当然，如你所想，这个阶段对团队来说充满挑战。我们的日常工作大概长这样：

- 醒来，喝上咖啡因。☕
- 查看用户反馈、bug 报告，上报问题（*努力不哭*）。
- 按紧急程度分诊并排优先级（*全靠团队协作*）。
- 修 bug、查怪异现象、上报阻塞项。（努力*保持希望*）
- 洗把脸，睡觉，重复。

到了 10 月，在这样干了五个月后，我们已经把 `dashboardScene` 发布给了 85% 的 Grafana Cloud 用户，这意味着迁移已经可以面向我们的自托管用户了。

随后在 10 月 22 日，随着 Grafana v11.3.0（OSS 与 Enterprise）的发布，我们把几个此前藏在开关后面的功能对自托管用户正式 GA。这些功能开关包括（不分先后）：`dashboardSceneForViewers`、`dashboardScene`、`dashboardSceneSolo` 和 `publicDashboardsScene`。

## 这次迁移如何帮到我们——以及对你意味着什么

如前所述，这个新框架带来很多好处。先说说这次迁移会如何影响你，也就是我们的用户。

### 新框架，同样的 UI

乍看之下，Grafana 用户几乎不会注意到这次迁移带来的影响。这是好事！一致性是良好重构的关键原则之一，而我们确保新仪表盘体验在实质上与旧的一致。

话虽如此，我们确实做了一些小的 UI 改进，包括：

- **编辑模式（Edit mode）**：编辑仪表盘时，用户会在工具栏里看到一个全新的 `Edit` 按钮。我们注意到在仪表盘编辑过程中，有时很难高效地在所有可视化选项间导航，而编辑模式提供了更容易发现和操作仪表盘编辑体验的方式。
- **固定模板变量与时间选择器的位置**：我们把时间选择器移进了仪表盘画布，现在它与模板变量一起，会在你滚动仪表盘时固定在顶部。这历来是一个[呼声极高](https://github.com/grafana/grafana/issues/11166)的功能，我们很高兴终于把它交付给了社区。

但总体而言，Scenes 驱动的仪表盘看起来和旧仪表盘非常像。所以别担心，你熟悉的 Grafana 会继续按你期望的方式运作。如果你好奇仪表盘在新架构下长什么样，可以在 Grafana Play 里自己试试。点[这里](https://play.grafana.org/d/bf26a4fb-4c49-44b7-a9f2-8f6f57b4c847/kube-state-metrics-home?orgId=1&refresh=30s&var-datasource=grafanacloud-play-prom&var-cluster=play-db-cluster&var-instance=gke-raintank-dev-pla-raintank-dev-pla-92dee7ce-joec&var-lokids=ddhr3fttaw8aod&scenes=false)看旧架构，然后点[这里](https://play.grafana.org/d/bf26a4fb-4c49-44b7-a9f2-8f6f57b4c847/kube-state-metrics-home?orgId=1&refresh=30s&var-datasource=grafanacloud-play-prom&var-cluster=play-db-cluster&var-instance=gke-raintank-dev-pla-raintank-dev-pla-92dee7ce-joec&var-lokids=ddhr3fttaw8aod&scenes)看新架构。

最后但同样重要的一点：用户加载仪表盘时经常看到的「Services loading」界面被移除了。现在用户能更快看到仪表盘，因为变量是在后台运行的。

### 迁移之后还有更多增强吗？当然有！

这次迁移还带来了一些额外的用户收益。例如，Grafana Enterprise 客户会注意到 PDF 导出有巨大提升，这归功于[新的 PDF 生成架构](https://github.com/grafana/grafana-enterprise/issues/6104)：

- **小型仪表盘**（4 个面板）：生成时间从 11.87s 降到 7.07s
- **中型仪表盘**（11 个面板）：生成时间从 25s 降到 6.3s
- **大型仪表盘**（200 个面板）：生成时间从 7.5min 降到 11s

这次重构还解决了包含重复面板或重复行的报表渲染问题。如果你想试试，请把 `newPDFRendering` 功能开关与 `dashboardScene` 开关一起启用。

其他增强与 bug 修复还包括：

- 新增 URL `timezone` 参数，让用户可以通过 Grafana URL [设置仪表盘时区](https://github.com/grafana/grafana/issues/81538)。
- Kiosk 模式现在[默认](https://github.com/grafana/grafana/issues/20176)支持显示模板变量与仪表盘控制器；不过用户也可以配置为隐藏。
- 为重复面板（repeating panels）中的 **All** 选项[增加了支持](https://github.com/grafana/grafana-enterprise/issues/1429)。
- 修复了用户[无法把](https://github.com/grafana/grafana/issues/59293)已有仪表盘添加到 **General** 文件夹的问题。
- 修复了仪表盘中[重复面板定位](https://github.com/grafana/support-escalations/issues/8454)的问题。
- 修复了[从新仪表盘](https://github.com/grafana/grafana/issues/80415)点击 **Explore** 时缺少 **Unsaved changes** 对话框的问题。

### 已知限制

目前我们知道的主要限制是：[管理与检查变量](https://grafana.com/docs/grafana/latest/dashboards/variables/inspect-variable/?pg=blog&plcmt=body-txt)这一功能尚不可用。我们会研究这个功能过去是怎么被使用的，以及如何在新架构中最好地实现它。

### 更好的工作流也在帮我们这些仪表盘引擎维护者

切换到新的 `dashboardScene` 架构后，我们注意到它在几个方面对我们内部有益：

- 首先，Scenes 库把新的仪表盘架构当作一棵树来管理，让你能快速访问不同部分——可视化、变量、查询、时间范围——而不依赖那些可视化组件是否正在显示。
- 由于状态不再与组件绑定，我们可以在不同组件之间保留数据。这意味着当 React 组件卸载时，我们可以避免查询被重新执行。
- 在把仪表盘迁移到 Scenes 的过程中，我们可以复用所有[现有的可视化](https://grafana.com/developers/scenes/visualizations?pg=blog&plcmt=body-txt#standard-grafana-visualizations)，无需重写任何东西。
- 在做这次迁移的过程中，我们看到内部工程文化发生了变化。我们建立了更好的测试实践，了解到一些过去只有少数人知道的功能，也在迁移中获得了韧性与专业能力。

最终，这对我们为用户带来更多价值有帮助，因为它让我们未来能够快速高效地实现新东西。

## 新架构速览

我不打算深入 Scenes 库自身的技术细节，你可以在[这里](https://grafana.com/developers/scenes/core-concepts?pg=grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui&plcmt=in-text)了解更多。我想从代码角度，用简单的方式简要说明 Scenes 库是如何用在 **dashboards**（Grafana 的核心元素）中的。

### 新旧架构：仪表盘 JSON 仍是唯一事实来源

Grafana 仪表盘的事实来源一直是仪表盘 JSON。这些文件包含面板、模板变量、时间范围，以及任何能描述仪表盘应该长什么样的表示。

在旧架构中：

- 我们拿到那份仪表盘 JSON。
- 创建一个叫 `DashboardModel` 的实例。
- 然后用 React 渲染仪表盘。为了保持仪表盘更新，我们监听用户事件和数据事件并作出反应。

在新架构中，仪表盘 JSON 仍是事实来源，唯一的区别是用于渲染仪表盘的机制：

- 我们拿到仪表盘 JSON。
- [转换这份 JSON](https://github.com/grafana/grafana/blob/main/public/app/features/dashboard-scene/serialization/transformSaveModelToScene.ts)，创建一个 `dashboardScene` 对象。该对象是一棵树，其中节点代表仪表盘的不同方面——可视化、数据、变量和时间范围。
- 然后，用 Scenes 库渲染仪表盘。这里由库处理所有保持仪表盘更新的逻辑。

下图对比新旧两条渲染路径：

```
  旧架构（DashboardModel + React）
  ┌───────────────┐   new      ┌────────────────┐   render   ┌─────────┐
  │ dashboard.json│──────────▶│ DashboardModel │──────────▶│  React  │
  └───────────────┘            └───────┬────────┘            └────┬────┘
                                       │ 事件订阅                  │
                                       ▼                          ▼
                              ┌────────────────────┐      ┌──────────────┐
                              │ 用户事件 / 数据事件 │─────▶│ 手动 setState │
                              └────────────────────┘      └──────────────┘

  新架构（Scenes）
  ┌───────────────┐  transform ┌───────────────────────────────────────┐
  │ dashboard.json│───────────▶│ dashboardScene（树）                   │
  └───────────────┘            │  ├─ SceneTimeRange                    │
                               │  ├─ SceneVariableSet                  │
                               │  ├─ SceneQueryRunner                  │
                               │  └─ SceneFlexLayout                   │
                               │       └─ VizPanel …                   │
                               └──────────────┬────────────────────────┘
                                              │ Scenes 内部订阅/更新
                                              ▼
                                    ┌──────────────────┐
                                    │ 只重渲染脏节点    │
                                    └──────────────────┘
```

## 迁移之后有哪些可能？

虽然我们的主要精力放在功能对齐与稳定性上，以便让新架构成为默认，但把仪表盘迁移到 Scenes 库也打开了许多我们一直想探索的可能性。目前这些还没有正式进入路线图，但围绕大规模仪表盘已经有大量讨论。比如我们想：

- 提供用标签页更高效地组织仪表盘的可能。

  - 我们听到你们希望能在不同上下文中展示信息，或者面向不同受众，我们认为标签页能帮助实现这一点。
- 把交互式指标对比带入日常工作流。

  - 我们希望你能比较不同时间段的指标，或比较多组选中模板变量下的面板。
- 支持含有几十甚至上百个面板的大型仪表盘，提供聚焦重点的简便方式。

  - 例如，这可能意味着让你能在仪表盘内搜索并查看特定面板，同时动态调整视图。

这些是我们在仪表盘场景里希望帮你解决的其中一部分场景，而且我们预期能借助 Scenes 库构建出更多功能。目前，请期待 Grafana 核心仪表盘里一些激动人心的新功能。如果你有任何反馈，欢迎在[社区论坛](https://community.grafana.com/c/support/dashboards/61?pg=grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui&plcmt=in-text)分享；如果发现问题，可以向我们的 [GitHub 仓库](https://github.com/grafana/grafana/issues/new?template=0-bug-report.yaml)报告。

> 💡 **译注**：这篇文章值得留意的是它对 Tesler 定律的运用——「复杂性无法消除，只能转移」。Scenes 并没有让仪表盘引擎变简单，而是把以前散落在 React 组件生命周期里的状态与副作用，收拢进一棵可序列化的场景树。副作用是：状态与组件解耦后，组件卸载不再触发查询重跑；代价是调试时要理解「树 + 订阅」这套模型。文中 `dashboardScene` 等四个开关在 v11.3.0 GA，也意味着自托管用户升级后就是默认走新路径，没有回退开关可用了。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 到了 10 月，在这样干了五个月后，我们已经把 dashboardScene 发布给了 85% 的 Grafana Cloud 用户，这意味着迁移已经可以面向我们的自托管用户了
- 小型仪表盘（4 个面板）：生成时间从 11.87s 降到 7.07s
- 中型仪表盘（11 个面板）：生成时间从 25s 降到 6.3s

**行文脉络**

- 我们为什么把 Grafana 仪表盘迁移到 Scenes
- 我们如何把 Grafana 核心仪表盘迁移到 Scenes
- 这次迁移如何帮到我们——以及对你意味着什么
- 新架构速览
- 迁移之后有哪些可能？

*（本段由正文结构与核心要点自动整理。）*
