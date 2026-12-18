# Grafana Scenes 正式 GA：今天就开始构建高度交互的应用

> 原文标题：Grafana Scenes is generally available: start building highly interactive apps today
> 原文链接：https://grafana.com/blog/grafana-scenes-is-generally-available-start-building-highly-interactive-apps-today/
> 发布日期：2023-09-13

---


## 核心要点

- 经过 3 个月的 private preview，我们很高兴宣布 Grafana Scenes 正式升级为 general availability
- 1. 大幅减少重复劳动：变量支持、时间范围管理等常见功能都由库提供，你可以把更多时间花在应用的核心价值上，而不是重复造轮子
- 2. 为 Grafana 用户提供熟悉的体验：使用 Scenes 的应用与 Grafana 原生集成，外观与交互和 Grafana 核心产品保持一致
- 4. 从底层就以可扩展性为设计目标：在库的核心功能之上，Scenes API 还允许你用自己的定制功能去扩展它
- rafana 10 时介绍了 Grafana Scenes

## 导读

Grafana Scenes 是一个前端库，让你可以毫不费力地扩展 Grafana，实现那些过去被 Grafana 应用插件开发者视为不可企及、或者极其困难的能力。（全文分 4 个小节展开。）

---

我们最早在 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=blog&plcmt=body-txt) 发布 [Grafana 10](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=blog&plcmt=body-txt) 时介绍了 Grafana Scenes。经过 3 个月的 private preview，我们很高兴宣布 [Grafana Scenes](https://grafana.github.io/scenes/?pg=blog&plcmt=body-txt) 正式升级为 general availability。

下面我们仔细看看 Grafana Scenes 如何丰富 Grafana 应用与插件开发体验。

## 什么是 Grafana 应用？

要完整理解 Grafana Scenes 的影响，先得弄清 Grafana 应用。

Grafana 开箱就带很多优秀工具，但有时你会想在它已有能力之上叠加自己的功能。[Grafana 应用](https://grafana.com/grafana/plugins/app-plugins/?pg=blog&plcmt=body-txt)就是这样一种[插件类型](https://grafana.com/docs/grafana/latest/developers/plugins/?pg=blog&plcmt=body-txt)。

应用超越了新的可视化或数据源，提供额外功能或与外部服务集成的能力。借助 Grafana 应用，你几乎可以在 Grafana 平台之上构建任何东西 —— 我们构建 Grafana 新功能时用的也是同样的结构。我们自己构建的一个 Grafana 应用例子是 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/monitor-public-endpoints/?pg=blog&plcmt=body-txt) —— 作为 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 一部分提供的黑盒监控方案，让组织可以主动监控其 Web 应用与服务的性能与可用性。

有了 Grafana Scenes，扩展 Grafana 的可能性又被推得更远。

## 什么是 Grafana Scenes？

Scenes 是一个前端库，在「基于 Grafana 构建」这件事上开启了前所未有的可能。它正是我们自己构建 Grafana 应用的方式 —— 过去几个月里，我们已经把这套方式用在了 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、[Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/monitor-public-endpoints/?pg=blog&plcmt=body-txt) 和 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt) 等 Grafana 方案中。Grafana Labs 联合创始人、Grafana 的创造者 Torkel Ödegaard 最近分享了他使用 Scenes 的体验：

周六早早起床，趁孩子醒来前写点 @grafana 代码。用 scenes 架构重写看板核心功能。太有趣了，一切都变得如此干净、简单。

—— Torkel Ödegaard (@torkelo) 2023 年 9 月 2 日

Scenes 提供了直观的声明式 API，让你可以直接在应用里构建动态看板体验。几行代码就能在 Grafana 应用中快速搭出交互式体验，包括数据查询、时间范围控制和可视化：


```typescript
const queryRunner = new SceneQueryRunner({
	datasource: { uid: "gdev-testdata", type: "testdata" },
	queries: [
		{
			refId: "A",
			scenarioId: "random_walk",
			seriesCount: 5,
			alias: "${seriesToShow}",
		},
	],
});

const customVariable = new CustomVariable({
	name: "seriesToShow",
	label: "Series to show",
	value: "__server_names",
	query: "Server Names : __server_names, House locations : __house_locations",
});

const scene = new EmbeddedScene({
	$timeRange: new SceneTimeRange(),
	$variables: new SceneVariableSet({ variables: [customVariable] }),
	$data: queryRunner,
	body: new SceneFlexLayout({
		children: [
			new SceneFlexItem({
				minHeight: 300,
				body: PanelBuilders.timeseries()
					.setTitle("${seriesToShow}")
					.build(),
			}),
		],
	}),
	controls: [
		new VariableValueSelectors({}),
		new SceneTimePicker({}),
		new SceneRefreshPicker({}),
	],
});
```

上面的代码就是一个 Scenes 定义，包含查询、时间范围控制和一个时间序列面板。在下图中，我们能看到一个用 Scenes 创建的简单 Grafana 应用插件：

%3Aquality(90)%2F&w=3840&q=75)

Scenes 支持你熟悉的看板功能，包括：

- [数据查询与转换](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/?pg=blog&plcmt=body-txt)
- [时间范围](https://grafana.com/docs/grafana/latest/dashboards/use-dashboards/?pg=blog&plcmt=body-txt/#time-units-and-relative-ranges)与[变量管理](https://grafana.com/docs/grafana/latest/dashboards/variables/add-template-variables/?pg=blog&plcmt=body-txt)
- [面板与数据可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/?pg=blog&plcmt=body-txt/)
- 灵活的布局选项

用 Scenes 构建的应用还与 Grafana UI 和导航功能无缝集成，包括带 tab 的动态页面和下钻视图。

下图示意 Scenes 在 Grafana 前端架构中的位置：

```
  ┌─────────────────────────────────────────────────────┐
  │  Grafana App Plugin（你的应用）                     │
  │  ┌───────────────────────────────────────────────┐  │
  │  │  Scenes                                        │  │
  │  │  EmbeddedScene                                 │  │
  │  │   ├── $data     → SceneQueryRunner             │  │
  │  │   ├── $timeRange→ SceneTimeRange               │  │
  │  │   ├── $variables→ SceneVariableSet             │  │
  │  │   └── body      → SceneFlexLayout / Panel      │  │
  │  └───────────────────────────────────────────────┘  │
  │                        │                            │
  │                        ▼                            │
  │  Grafana 运行时（数据源、Panel、路由、UI 组件）     │
  └─────────────────────────────────────────────────────┘
```

Scenes 并不是一个独立的渲染引擎，它复用 Grafana 运行时里的数据源、Panel 与 UI 组件，因此产出的体验与核心 Grafana 一致。

## Scenes 如何让扩展 Grafana 变简单

Scenes 是今后构建 Grafana 应用的方式。得益于其覆盖几乎所有看板功能的通用 API，Scenes 对应用开发流程有实质性影响，因为：

1. **大幅减少重复劳动：**变量支持、时间范围管理等常见功能都由库提供，你可以把更多时间花在应用的核心价值上，而不是重复造轮子。
2. **为 Grafana 用户提供熟悉的体验：**使用 Scenes 的应用与 Grafana 原生集成，外观与交互和 Grafana 核心产品保持一致。
3. **带来构建应用的新可能：**包括下钻体验，让构建丰富、数据驱动的应用变得更容易。
4. **从底层就以可扩展性为设计目标：**在库的核心功能之上，Scenes API 还允许你用自己的定制功能去扩展它。

## 上手

想进一步了解 Grafana Scenes，请查阅我们的 [Scenes 文档](https://grafana.com/developers/scenes/?pg=blog&plcmt=body-txt)，并观看 GrafanaCON 2023 点播场次「[How to build dynamic, customizable dashboards with Grafana Scenes](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=blog&plcmt=body-txt)」。近期的一期「[Grafana Office Hours](https://grafana.com/blog/2023/08/03/new-in-grafana-10-grafana-scenes-for-building-dynamic-dashboarding-experiences/?pg=grafana-scenes-is-generally-available-start-building-highly-interactive-apps-today&plcmt=in-text)」，以及我们 [Scenes 应用插件示例的 GitHub 仓库](https://github.com/grafana/grafana-plugin-examples/tree/main/examples/app-with-scenes)，也都是很好的资源。

> 💡 **译注**：Grafana 插件分三类 —— panel（可视化）、datasource（数据源）与 app（应用）。app 插件能注册自己的页面、导航与后端资源，适合承载一整套功能（如 Synthetic Monitoring）。Scenes 是这类 app 插件的前端构建库，把「看板级」能力（查询、时间范围、变量、布局）以声明式 API 形式暴露出来。

*上手 Grafana 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) —— 慷慨的永久免费套餐加上覆盖各种场景的付费方案。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 经过 3 个月的 private preview，我们很高兴宣布 Grafana Scenes 正式升级为 general availability
- 1. 大幅减少重复劳动：变量支持、时间范围管理等常见功能都由库提供，你可以把更多时间花在应用的核心价值上，而不是重复造轮子
- 2. 为 Grafana 用户提供熟悉的体验：使用 Scenes 的应用与 Grafana 原生集成，外观与交互和 Grafana 核心产品保持一致

**行文脉络**

- 什么是 Grafana 应用？
- 什么是 Grafana Scenes？
- Scenes 如何让扩展 Grafana 变简单
- 上手

*（本段由正文结构与核心要点自动整理。）*
