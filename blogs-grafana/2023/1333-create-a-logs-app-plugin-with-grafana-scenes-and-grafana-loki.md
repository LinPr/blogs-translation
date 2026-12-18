# 用 Grafana Scenes 与 Grafana Loki 构建日志应用插件

> 原文标题：Create a logs app plugin with Grafana Scenes and Grafana Loki
> 原文链接：https://grafana.com/blog/create-a-logs-app-plugin-with-grafana-scenes-and-grafana-loki/
> 发布日期：2023-11-01

---


## 核心要点

- 有了运行中的 Loki 实例后，我们把它作为数据源加到空项目中：访问 <http://localhost:3000（别告诉别人，默认凭证是 admin/admin 🤐）
- 可选：Yarn 1 或 npm
- 要确认你的 Grafana 实例正在运行你的项目，在 <http://localhost:3100 的实例中进入左侧菜单的 Apps
- %3Aquality(90)%2F&w=3840&q=75)
- 提供一些关于如何处理数据的定制

## 导读

Grafana 的插件工具帮助开发者扩展 Grafana 的核心功能，并以现代化的构建配置与零配置方式更快地创建插件。与此同时，Grafana Scenes 是一个新的前端库，[随 Grafana 10 引入](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=blog&plcmt=body-txt)，让开发者能在 Grafana 应用插件内直接构建类似 dashboard 的体验 —— 例如查询与转换、动态面板渲染、时间范围等。（全文分 5 个小节展开。）

---

本文中，我们将探索如何结合 [Grafana 插件工具](https://grafana.com/developers/plugin-tools/?pg=blog&plcmt=body-txt)、[Grafana Scenes](https://grafana.com/developers/scenes/?pg=blog&plcmt=body-txt) 与 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) —— 我们这个可水平扩展、高可用、多租户的开源日志聚合系统 —— 来创建一个用于查询与可视化日志的日志应用插件。

## 工具与需求

开始之前，你需要准备好以下工具：

- Node.js 的 [LTS](https://nodejs.org/en) 版本
- 可选：[Yarn 1](https://classic.yarnpkg.com/lang/en/docs/install) 或 [npm](https://www.npmjs.com/)
- [Docker](https://docs.docker.com/get-docker/)

装好这些之后，我们就可以创建一个空项目并搭建本地开发环境。

## 创建空项目

要创建空项目，如果使用 npm 就先运行 `npx @grafana/create-plugin@latest`，如果使用 Yarn 就运行 `yarn create @grafana/plugin`。

命令成功运行后，我们需要提供插件的**名称**、**组织名称**、**描述**与插件**类型**。插件类型请选择 **scenesapp**。

对本应用，后端（backend）选项选 **No**，其余选项按你的偏好完成。

接下来，我们需要把当前目录切换到项目根目录、安装 Node 依赖，并启动 Docker（`docker-compose up -d`）与 Node（`yarn run dev` 或 `npm run dev`）。

## 配置 Loki 数据源

为简单起见，我们跳过搭建 Loki 实例与向它写入数据的过程，不过[我们的文档](https://grafana.com/docs/loki/latest/setup/install/?pg=blog&plcmt=body-txt)可以帮你上手 Loki 与 Promtail。

或者，如果你更想得到一个能跑的应用插件、而不是真实数据，可以用 [Grafana 的 Docker 开发环境](https://github.com/grafana/grafana/tree/main/devenv)快速获得一个带示例数据的 Loki 实例。搭建过程可能简单到只需在控制台运行 `make devenv sources=loki`。

有了运行中的 Loki 实例后，我们把它作为数据源加到空项目中：访问 <http://localhost:3000>（别告诉别人，默认凭证是 admin/admin 🤐）。然后：

1. 在左侧菜单点击 **Connections**
2. 选择 **Add new connection**
3. 选择 **Loki data source**
4. 选择 **Create Loki data source**

进入 Loki 数据源配置页后，给数据源起个名字，在 URL 字段填入 [http://LOKI_HOST_OR_IP:3100](http://loki_host_or_ip:3100)（其中 LOKI_HOST_OR_IP 是你 Loki 实例的 IP 或主机名），然后点击 **Save and test**。

***注意：**如果你把 Loki 跑在另一个 Docker 容器里，请确保 Loki 与插件应用两个容器[连接在同一网络中且彼此可见](https://stackoverflow.com/questions/42385977/accessing-a-docker-container-from-another-container)。*

## 在 Grafana Scenes 中组合一个 scene

Grafana Scenes 中的 [scene](https://grafana.com/developers/scenes/core-concepts/?pg=blog&plcmt=body-txt#scene) 是一组对象的集合（这些对象称为 scene object），分别代表数据、时间范围、变量、布局与可视化等不同组件。本节我们将逐步为 Loki 应用组合一个 scene。

### scene 的首页

要确认你的 Grafana 实例正在运行你的项目，在 <http://localhost:3100> 的实例中进入左侧菜单的 **Apps**。到那里你应该看到一个链接，名字就是创建空项目时你配置的名称。脚手架生成的 Scenes 应用自带三个路由：**Page with tabs**、**Page with drilldown** 与 **Hello world**，如下图所示。（如果还没做，现在正是熟悉 Scenes [目录结构](https://grafana.com/developers/plugin-tools/get-started/folder-structure/?pg=blog&plcmt=body-txt)与随附示例代码的好时机。）

本示例中，我们聚焦位于 `src/pages/Home.tsx` 的 **Home** 路由 —— 也就是用户浏览应用插件默认页面时渲染的组件。

该组件中最重要的对象是：

- `SceneApp`：负责顶层页面路由。
- `scene.Component`：在渲染函数中用于渲染你的 `SceneApp`。

接下来，自定义应用的标题与副标题，改动应反映在你的开发实例中。

%3Aquality(90)%2F&w=3840&q=75)

最后，我们要加一个对 Loki 数据源是否存在的检查，并确保在没有时显示告警。虽然对本示例并非必需，但它能避免意外错误，并确认你的本地实例已准备好开发应用。


```typescript
import { DataSourceInstanceSettings } from '@grafana/data';

function hasLoggingDataSources(dataSources: Record<string, DataSourceInstanceSettings>) {
    return Object.entries(dataSources).some(([_, ds]) => ds.type === 'loki');
}
```

然后更新你的 `HomePage` 组件。


```typescript
export const HomePage = () => {
	const scene = useMemo(() => getScene(), []);
	const hasDataSources = useMemo(
		() => hasLoggingDataSources(config.datasources),
		[]
	);

	return (
		<>
			{!hasDataSources && (
				<Alert title={`Missing logging data sources`}>
					This plugin requires a Loki data source. Please add and
					configure a Loki data source to your Grafana instance.
				</Alert>
			)}
			<scene.Component model={scene} />
		</>
	);
};
```

如果你的本地环境配置正确，你不应看到告警。否则会显示错误：

%3Aquality(90)%2F&w=3840&q=75)

如果你确实遇到了这个错误，请回到上面「配置 Loki 数据源」一节，确保所有步骤都照做了。

一旦配置全部正确，我们就准备好自定义基础 scene 了。

### 为 Loki 应用构建 scene

这一步我们聚焦 `src/pages/Home/scenes.tsx` 文件，我们在其中导出 `getBasicScene()` 函数，供首页的 `SceneAppPage` 使用。

我们从与宇宙同样古老的要素开始：时间。我们发出的每个请求都需要时间，对本应用我们需要一个时间区间，用来取出 Loki 中该范围内的数据。

- `SceneTimeRange` 管理用于查询请求的时间选择，也用于 `SceneTimePicker` 控件。在本示例中，我们创建一个表示「从现在到一小时前」的实例。这个范围可以按你的需要设定。不用担心这个固定值，因为我们会让用户自定义选择。


```typescript
import { SceneTimeRange } from "@grafana/scenes";

const timeRange = new SceneTimeRange({
	from: "now-1h",
	to: "now",
});
```

接下来我们需要用户输入。为此我们会用不同类型的控件来创建变量，每个变量都有一个名字与一个变量值。

- `DataSourceVariable` 让用户从该 Grafana 实例已配置的数据源中选择一个。选中数据源后会创建一个变量。该变量有名字，并可在查询与其他组件中插值。你可以在我们的文档中了解更多关于 [Grafana 变量](https://grafana.com/developers/scenes/variables/?pg=blog&plcmt=body-txt)的内容，包括如何[添加与管理它们](https://grafana.com/docs/grafana/latest/dashboards/variables/add-template-variables/?pg=blog&plcmt=body-txt)。


```typescript
import { DataSourceVariable } from "@grafana/scenes";

const dsHandler = new DataSourceVariable({
	label: "Data source",
	name: "ds", // being $ds the name of the variable holding UID value of the selected data source
	pluginId: "loki",
});
```

- `QueryVariable` 让你在下拉框中展示由查询生成的一组值，比如指标名或服务器名。本例中我们会让 Loki 返回 stream selector 的名称。你可以在我们的[变量](https://grafana.com/developers/scenes/variables/?pg=blog&plcmt=body-txt)与 [Loki 文档](https://grafana.com/docs/loki/latest/get-started/labels/?pg=blog&plcmt=body-txt)中读到更多。


```typescript
import { QueryVariable } from "@grafana/scenes";

const streamHandler = new QueryVariable({
	label: "Source stream",
	name: "stream_name", // $stream_name will hold the selected stream
	datasource: {
		type: "loki",
		uid: "$ds", // here the value of $ds selected in the DataSourceVariable will be interpolated.
	},
	query: "label_names()",
});
```

- `TextBoxVariable` 是一个自由文本输入框。本应用里我们用选择所选 stream 的值。


```typescript
import { TextBoxVariable } from "@grafana/scenes";
const streamValueHandler = new TextBoxVariable({
	label: "Stream value",
	name: "stream_value", // $stream_value will hold the user input
});
```

到这里，变量里已经有时间与用户输入。下一步是用时间与用户输入来构建查询，而有一个 scene 组件正是干这个的。

- `SceneQueryRunner` 会查询选中的 Loki 数据源，并把结果提供给一个（或多个）可视化。每个查询是一个 JSON 对象，带引用 ID（refid）与包含实际待执行查询的表达式。


```typescript
import { SceneQueryRunner } from "@grafana/scenes";

const queryRunner = new SceneQueryRunner({
	datasource: {
		type: "loki",
		uid: "$ds", // here the value of $ds selected in the DataSourceVariable will be interpolated.
	},
	queries: [
		{
			refId: "A",
			expr: "your query here",
		},
	],
});
```

现在到了有趣的部分：终于该可视化这些数据了。

`PanelBuilders` API 支持为受支持的可视化类型构建可视化对象，对本应用来说是 `Stat`、`TimeSeries` 与 `Logs`。

#### 1. Stat 面板

我们要创建的第一个可视化是 [stat](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt)。Stat 展示一个醒目的大数值，可选配一条图形 sparkline。你可以用阈值或 override 控制背景色或数值颜色。为此，我们会组合一个 `QueryRunner` 与一个 `PanelBuilder`。

查询方面，我们会用[指标查询](https://grafana.com/docs/loki/latest/query/metric_queries/?pg=blog&plcmt=body-txt)。Loki 允许你把日志信息转成时间序列，从而以多种方式绘图。本示例中我们想可视化这些日志在所选时间段内的速率。


```typescript
import { SceneQueryRunner, PanelBuilders } from "@grafana/scenes";
import { BigValueGraphMode } from "@grafana/schema";

const statQueryRunner = new SceneQueryRunner({
	datasource: {
		type: "loki",
		uid: "$ds",
	},
	queries: [
		{
			refId: "A",
			expr: 'sum(rate({$stream_name="$stream_value"} [$__auto]))',
		},
	],
});

const statPanel = PanelBuilders.stat()
	.setTitle("Logs rate / second")
	.setData(statQueryRunner)
	.setOption("graphMode", BigValueGraphMode.None)
	.setOption("reduceOptions", {
		values: false,
		calcs: ["mean"],
		fields: "",
	});
```

如前所述，查询 `sum(rate({$stream_name="$stream_value"} [$__auto]))` 中的变量会被用户输入替换。`$__auto` [是一个 Grafana 变量](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/data-sources/loki/template-variables?pg=create-a-logs-app-plugin-with-grafana-scenes-and-grafana-loki&plcmt=in-text#use-__auto-variable-for-loki-metric-queries)，为你的 `rate()` 查询提供合适的时长值。

***注意：**取决于 Grafana 版本，`$__auto` 可能不可用。如果你的查询报错，试试 `$__interval`。*

关于面板，Scenes API 表达力强且语义自明，但我们还是可以逐步过一遍：

- 从 `PanelBuilder` 请求一个 `Stat`。
- 提供标题。
- 告诉它从哪儿取数据。
- 告诉它我们不想看 sparkline，只要那个大数字。
- 提供一些关于如何处理数据的定制。

最后这条定制会告诉 stat 面板计算所提供值的[平均值（mean）](https://en.wikipedia.org/wiki/Mean)。因为指标查询返回[时间序列](https://en.wikipedia.org/wiki/Time_series)，而 stat 面板只能显示单个数值，所以本示例中我们想看到所有值的平均。

#### 2. 时间序列

我们要用的第二个可视化是 `TimeSeries` 面板，因为我们想看数据随时间的变化。


```typescript
import { SceneQueryRunner, PanelBuilders } from "@grafana/scenes";

const timeSeriesQueryRunner = new SceneQueryRunner({
	datasource: {
		type: "loki",
		uid: "$ds",
	},
	queries: [
		{
			refId: "B",
			expr: 'count_over_time({$stream_name="$stream_value"} [$__auto])',
		},
	],
});

const timeSeriesPanel = PanelBuilders.timeseries()
	.setTitle("Logs over time")
	.setData(timeSeriesQueryRunner);
```

这个更简单，重复了与 stat 类似的模式，但没有任何定制。我们就喜欢它这个样子。

#### 3. 日志面板

最后是压轴：日志面板。配方相同：[日志查询](https://grafana.com/docs/loki/latest/query/log_queries/?pg=blog&plcmt=body-txt) + 日志可视化。


```typescript
import { SceneQueryRunner, PanelBuilders } from "@grafana/scenes";

const logsQueryRunner = new SceneQueryRunner({
	datasource: {
		type: "loki",
		uid: "$ds",
	},
	queries: [
		{
			refId: "A",
			expr: '{$stream_name="$stream_value"}',
			maxLines: 20, // Use up to 5000
		},
	],
});

const logsPanel = PanelBuilders.logs()
	.setTitle("Logs")
	.setData(logsQueryRunner);
```

### 编排 scene

现在我们已经具备创建应用所需的全部积木。最后一幕需要把所有这些对象交给 Scenes 库，并定义如何在 UI 中组织它们。

为编排这些条目，我们会用[网格布局（grid layout）](https://grafana.com/developers/scenes/scene-layout/?pg=blog&plcmt=body-txt#grid-layout)。这是 Grafana 中 dashboard 的默认行为，网格布局让你在 scene 里获得类似体验。我们会在一个 `SceneGridLayout` 里放三个 `SceneGridItem` 组件。

为把变量交给 scene，我们会把它们放进一个 `SceneVariableSet`。

最后，我们要编排 scene，使用户能访问一些控件，具体是：

- `VariableValueSelectors` 用于修改变量控件。
- `SceneControlsSpacer` 用于在对象之间留一点空气。
- `SceneTimePicker` 用于自定义时间选择。

最终结果应如下：


```typescript
export function getBasicScene() {
	// Everything before goes over here
	return new EmbeddedScene({
		$timeRange: timeRange,
		$variables: new SceneVariableSet({
			variables: [dsHandler, streamHandler, streamValueHandler],
		}),
		body: new SceneGridLayout({
			children: [
				new SceneGridItem({
					height: 8,
					width: 8,
					x: 0,
					y: 0,
					body: statPanel.build(),
				}),
				new SceneGridItem({
					height: 8,
					width: 16,
					x: 8,
					y: 0,
					body: timeSeriesPanel.build(),
				}),
				new SceneGridItem({
					height: 8,
					width: 24,
					x: 0,
					y: 4,
					body: logsPanel.build(),
				}),
			],
		}),
		controls: [
			new VariableValueSelectors({}),
			new SceneControlsSpacer(),
			new SceneTimePicker({ isOnCanvas: true }),
		],
	});
}
```

如果一切顺利，你应该看到类似这样的东西：

%3Aquality(90)%2F&w=3840&q=75)

最后提醒一点，别忘了给 stream value 输入框填一个值，这样 Loki 才知道要取哪些数据。

下图示意 scene 对象的组合关系：

```
                    ┌──────────────────────────────────┐
                    │        EmbeddedScene             │
                    ├──────────────────────────────────┤
     $timeRange ───▶│ SceneTimeRange (now-1h → now)    │
                    ├──────────────────────────────────┤
     $variables ───▶│ SceneVariableSet                 │
                    │  ├─ DataSourceVariable  ($ds)    │
                    │  ├─ QueryVariable  ($stream_name)│
                    │  └─ TextBoxVariable($stream_value)│
                    ├──────────────────────────────────┤
         body ─────▶│ SceneGridLayout                  │
                    │  ┌────────┬───────────────┐     │
                    │  │ Stat   │ TimeSeries    │     │
                    │  │ (8×8)  │ (16×8)        │     │
                    │  └────────┴───────────────┘     │
                    │  ┌─────────────────────────┐    │
                    │  │ Logs (24×8)             │    │
                    │  └─────────────────────────┘    │
                    ├──────────────────────────────────┤
     controls ─────▶│ VariableValueSelectors           │
                    │ SceneControlsSpacer              │
                    │ SceneTimePicker                  │
                    └──────────────────────────────────┘
                                  │
                                  ▼  每个 panel 内建 SceneQueryRunner
                    ┌──────────────────────────────────┐
                    │ Loki 数据源（$ds / $stream_name / │
                    │ $stream_value 插值进 LogQL）      │
                    └──────────────────────────────────┘
```

三个面板各自持有一个 `SceneQueryRunner`，所以它们可以独立刷新，但共享同一套时间范围与变量。

> 💡 **译注**：`$__auto` 与 `$__interval` 的区别在于：`$__auto` 会考虑 Loki 返回的数据点数量上限，动态算出能让图「好看」的步长；`$__interval` 则纯粹按 dashboard 的时间范围与面板像素宽度计算。做 `rate()`/`count_over_time()` 这类区间聚合时，`$__auto` 通常更合适，但需要较新的 Grafana 版本支持。

## 收尾

关于插件、Scenes 与 Loki，我们还能说太多太多，但那就是一本书 —— 而不是一篇博客了。

希望你已经了解到构建 Grafana 插件有多么容易、Scenes 库在构建带可视化的动态用户界面时表达力有多强，以及如何把这些概念与 Grafana Loki 结合，创建一个与日志协作的应用。你可以在[这个 GitHub 仓库](https://github.com/grafana/hackathon-2023-08-logs-access/)中了解更多关于创建日志应用插件的内容。

你也可以进一步了解 Grafana Scenes —— 它在九月[正式可用](https://grafana.com/blog/2023/09/12/grafana-scenes-is-generally-available-start-building-highly-interactive-apps-today/?pg=create-a-logs-app-plugin-with-grafana-scenes-and-grafana-loki&plcmt=in-text) —— 看看最近的这期 [Grafana Office Hours](https://grafana.com/blog/2023/08/03/new-in-grafana-10-grafana-scenes-for-building-dynamic-dashboarding-experiences/?pg=create-a-logs-app-plugin-with-grafana-scenes-and-grafana-loki&plcmt=in-text)。

感谢一路跟随！

*上手 Grafana 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，它有慷慨的永久免费套餐，且各种场景都有对应套餐。[今天就来免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 有了运行中的 Loki 实例后，我们把它作为数据源加到空项目中：访问 <http://localhost:3000（别告诉别人，默认凭证是 admin/admin 🤐）
- 可选：Yarn 1 或 npm
- 要确认你的 Grafana 实例正在运行你的项目，在 <http://localhost:3100 的实例中进入左侧菜单的 Apps

**行文脉络**

- 工具与需求
- 创建空项目
- 配置 Loki 数据源
- 在 Grafana Scenes 中组合一个 scene
- 收尾

*（本段由正文结构与核心要点自动整理。）*
