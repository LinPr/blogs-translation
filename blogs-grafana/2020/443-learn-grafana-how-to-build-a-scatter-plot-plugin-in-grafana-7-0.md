# 学 Grafana：在 Grafana 7.0 里写一个散点图插件

> 原文标题：Learn Grafana: How to build a scatter plot plugin in Grafana 7.0
> 原文链接：https://grafana.com/blog/learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7-0/
> 发布日期：2020-06-25

---

## 核心要点

- Grafana 7.0 的 React 插件平台让面板本身就是 React 组件，写面板不再受 Angular 那一套约束，可以直接用 SVG + D3 画图。
- 用 `grafana-toolkit` 三步起步：`plugin:create` 建模板、选 Panel Plugin、`yarn install && yarn dev` 构建。
- 让 Grafana 加载插件：本地安装改配置里的插件目录，或者用 Docker 把插件目录挂到 `/var/lib/grafana/plugins`。
- D3 负责数据变换、React 负责渲染 DOM，是避免两者争抢 DOM 的推荐分工；想全交给 D3 就得用 `useEffect`。
- `scaleLinear` 把 0–100 的域映射成像素；y 轴 range 写成 `[height, 0]` 才能把 0 放到底部。
- 坐标轴必须靠 margin + 内层 `<g transform>` 才摆得对：SVG 原点在左上角，不给轴留空间，横轴就会跑到图顶部。

## 导读

这是一篇手把手教程：在 Grafana 7.0 上从零写一个散点图（scatter plot）面板插件。它解答的是一个很具体的问题——新的 React 插件体系里，图形到底该怎么画、数据该怎么映射到像素、坐标轴为什么总是不听话。结论是：用 `grafana-toolkit` 起模板，用 D3 的 scale 做坐标变换、用 React 输出 SVG 元素，再用一层带 `translate` 的 `<g>` 处理 margin。读完你会得到一个能画出点阵与坐标轴的可运行插件，也会明白 D3 与 React 的边界该划在哪里。

---

[Grafana 7.0](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7-0&plcmt=in-text) 有很多很棒的东西，但我最喜欢的功能之一是基于 React 的新插件平台。它带来了一组新的 API 和一套设计系统，帮你构建自己的插件。整个流程比以往更简单、更快速。

这篇文章里，我会演示如何创建一个用于可视化散点图的面板插件。

散点图是一类图表，它把（通常是）两个变量的取值表示为分布在横轴和纵轴上的一组点。散点图很适合用来发现变量之间的关系，比如一个国家的 GDP 与其预期寿命之间的关系。

可以看看 [Gapminder 的世界健康图表](https://www.gapminder.org/fw/world-health-chart/)，了解散点图能怎么用。（那张图其实是一个*气泡图*——用每个圆的面积来编码第三个变量的散点图。）

学完这篇教程，你会做出一个散点图，大致是这个样子。

**注意：** 本文假定你具备 [ReactJS](https://reactjs.org/docs/getting-started.html#learn-react) 与 [TypeScript](https://www.typescriptlang.org/)（或 JavaScript）的基础知识。我也建议你在动手做自己的插件之前，先完成 [Build a panel plugin](https://grafana.com/tutorials/build-a-panel-plugin?pg=learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7-0&plcmt=in-text) 教程。

软件要求：

- Docker Engine（或本地安装一份 Grafana）
- NodeJS 12.x LTS（带 NPM）

## 开始上手

开始为 Grafana 构建插件最简单的方式，是使用 [grafana-toolkit](https://www.npmjs.com/package/@grafana/toolkit/)，这是一个用来加速 Grafana 插件开发的命令行应用。

1. 在你选择的终端里执行下面的命令，从插件模板创建一个插件：

```
npx @grafana/toolkit plugin:create scatterplot
```

2. 在提示中选 **Panel Plugin**，从我们的某个模板创建插件。
3. 进入新目录，安装依赖并构建插件：

```
cd scatterplot
yarn install
yarn dev
```

接下来，你需要告诉 Grafana 去哪里找你的插件。如果你机器上已经装了 Grafana，可以在 Grafana 配置文件里设置[插件目录的路径](https://grafana.com/docs/grafana/latest/installation/configuration/?pg=learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7-0&plcmt=in-text#plugins)。不过这个例子我们用 Docker。

1. 用 Docker 启动 Grafana，把包含你插件的目录挂载到容器内的 `/var/lib/grafana/plugin`：

```
docker run -d -p 3000:3000 -v YOUR_PLUGIN_DIRECTORY:/var/lib/grafana/plugins --name=grafana grafana/grafana:7.0.0
```

2. 浏览 <http://localhost:3000>，登录，新建一个 dashboard。步骤与 [Getting started](https://grafana.com/docs/grafana/latest/getting-started/getting-started/?pg=learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7-0&plcmt=in-text) 里的类似。
3. 添加一个新面板，在 **Visualizations** 列表里选择 scatterplot 插件。

这个起步插件立刻就把插件开发的环境给你配好了，你可以直接开始画散点图。

## 用 SVG 和 React 作图

在浏览器里创建图表、做数据可视化，有数不清的库和框架，各有各的强项。幸运的是，Grafana 给你自由，可以挑最适合你插件的那个。

这篇教程里你要用 SVG 和 [D3.js](https://d3js.org/)，这是为浏览器做交互式可视化时很流行的一套组合。

SVG（Scalable Vector Graphics）是一种用来为 Web 定义矢量图形的图像格式。由于 SVG 基于 XML，你可以为图形元素创建 React 组件。

例如，下面是一个渲染圆形的 React 组件：

```tsx
export const Circle: React.FC<Props> = ({ width, height }) => {
  return (
    <svg width={width} height={height}>
    <circle cx={width / 2} cy={height / 2} r={5} />
    </svg>
  );
};
```

自 Grafana 7.0 发布起，面板就是 React 组件了，这意味着上面的示例可以原样用在你的插件里。这就打开了很大的空间：你可以直接用 React 社区开发的组件来做自定义可视化。

创建可视化的 React 组件可以在 `src` 目录下的 `SimplePanel.tsx` 里找到。插件模板已经给了你一些代码，但在这个例子里，我们要从头开始。

1. 把 Circle 组件的代码加到 `SimplePanel` 组件里。
2. 重新构建插件，刷新浏览器就能看到改动。如果你还没保存过 dashboard，可能会被提示保存。

你也可以用 `yarn watch` 代替 `yarn dev`，这样每次改完代码都会自动重新构建。

### 用 D3 变换数据

一个圆挺好，但我们想画的不止于此，而且不想自己去算坐标。

D3.js 是一个广受欢迎的库，用来创建*数据驱动的文档*。严格来说它不是图表库，但常被用来以编程方式生成 SVG 图表。（想了解 D3 能做什么，可以看 [D3 Gallery](https://observablehq.com/@d3/gallery)。）

接下来，我会演示如何把 D3 和 React 一起用，做出更复杂的、基于 SVG 的图形。

#### 把 D3 引入你的插件

Grafana 已经打包了 D3 依赖，插件加载时就能用，但你仍需要安装 TypeScript 类型用于开发：

```
yarn add --dev @types/d3
```

你还需要在 `SimplePanel.tsx` 里引入 D3：

```ts
import * as d3 from "d3";
```

#### 用 scale 变换数据

要用 D3 动态绘制大量数据，最简单的办法是使用 *scales*。

简单说，scale 是一个把一段取值域映射到另一段取值域的函数。在这里，你要把一组取值映射成它们在面板中的像素位置。

1. 为横轴加一个 D3 scale，把 0 到 100 之间的值映射成面板内的坐标：

```ts
const xScale = d3.scaleLinear().domain([0, 100]).range([0, width]);
```

2. 再为纵轴加一个 scale。注意 range 是从 `height` 到 `0`。这样就把 scale 翻转过来，让 `0` 从底部开始：

```ts
const yScale = d3
  .scaleLinear()
  .domain([0, 100])
  .range([height, 0]);
```

现在 scale 都配好了，可以用它们来计算一个数据集的 x 和 y 位置。

1. 生成几个可视化用的数据点：

```ts
let points: any = [];
for (let i = 0; i < 100; i++) {
	points.push({ x: i * Math.random(), y: i * Math.random() });
}
```

2. 从点数据生成 `circle` 标签，放进一个 SVG group `g` 里：

```tsx
<g>
  {points.map((point: any) => (
    <circle cx={xScale(point.x)} cy={yScale(point.y)} r={5} />
  ))}
</g>
```

3. 重新构建插件并刷新浏览器，更新面板。

如果你已经有一些 D3 经验，上面的代码可能和你习惯的写法不一样。因为 D3 和 React 都想更新 DOM，你需要划定边界，别让它们互相踩脚。

解决这个问题有几种方式。我偏好的方案是只让 D3 做数据变换，把渲染元素交给 React。如果你更希望连元素渲染也交给 D3，[React + D3.js](https://wattenberger.com/blog/react-and-d3/) 这篇指南讲了怎么用 `useEffect` hook 来实现。

#### 生成坐标轴

做图表的一个好习惯是：为每个被可视化的变量都配上一条坐标轴。没有坐标轴，你无法判断被可视化的值之间的实际距离。

幸运的是，D3 提供了生成图表坐标轴的辅助函数。

1. 用前面创建的 scale 生成一条横轴和一条纵轴：

```ts
const xAxis = d3.axisBottom(xScale);
const yAxis = d3.axisLeft(yScale);
```

2. 通过给 `g` 元素传一个匿名函数作为 `ref`，来生成每条坐标轴的元素：

```tsx
<g
  ref={node => {
    d3.select(node).call(xAxis as any);
  }}
/>
```

> 💡 **译注**：这里的 `ref` 回调是 D3 与 React 交接控制权的关键点。React 不认得 `<g>` 里面该有什么刻度，它只保证这个节点被挂到 DOM 上；回调触发时节点已存在，于是把节点的所有权临时交给 D3，让它往里塞 `<path>`、`<text>`。代价是 React 从此不再管理这些子节点——所以坐标轴内容不能依赖 React 状态，一旦数据变化就必须重新调用 axis（这正是 `useEffect` 方案要处理的问题）。另外 `as any` 是因为 D3 的 axis 类型签名与 React 的 `select` 类型并不完全对齐，属于当时的类型权宜。

### 变换 SVG 元素

不巧的是，如果你把两条轴都加进图里，它们大概不会出现在你预期的位置。比如 SVG 坐标系的原点在左上角，这意味着横轴现在跑到了图表顶部。

不过我们先处理纵轴。虽然线是画出来了，但数字没出来。解决办法是给图表加一些边距。

1. 定义图表的边距：

```ts
const margin = { left: 30, top: 30, right: 30, bottom: 30 };
```

2. 用减去边距后的尺寸算出内部图表的宽高：

```ts
const chartWidth = width - (margin.left + margin.right);
const chartHeight = height - (margin.top + margin.bottom);
```

3. 用另一个 `g` 标签把点与坐标轴包起来，这次带上 `transform` 属性来平移内部元素，从而加上边距：

```tsx
<g transform={`translate(${margin.left}, ${margin.top})`}>
  ...
</g>
```

4. 把 scale 更新为使用内部图表的尺寸：

```ts
const xScale = d3.scaleLinear().domain([0, 100]).range([0, chartWidth]);

const yScale = d3.scaleLinear().domain([0, 100]).range([chartHeight, 0]);
```

5. 最后处理那条横轴，把它平移到图表底部：

```tsx
<g
  transform={`translate(0, ${chartHeight})`}
  ref={node => {
    d3.select(node).call(xAxis as any);
  }}
/>
```

下图把这几层的关系画清楚：

![三层结构：外层 SVG 是整块画布，内层 g 用 translate 让出 margin 后成为绘图区，点和两条轴都挂在内层坐标系里；y 轴靠 range 反转方向。](/images/posts/grafana/443-learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7-0/01-svg-coordinates.svg)

就这样，你现在已经构建出一个使用 D3.js 和 SVG 为 Grafana 生成散点图可视化的面板插件。

但显然，在插件完成之前还有更多要做的事。比如现在我们是自己生成点，而真实场景里你会想用某个数据源返回的数据。

> 💡 **译注**：这段代码里有一个容易被忽略的边界问题：`points` 在每次 React 重渲染时都会重新执行 `Math.random()`，因为组件函数体里的循环没有放进 `useMemo` 也没依赖任何 props。真实插件里数据来自 `PanelProps` 的 `data` 字段，重渲染频率很高（拖拽、缩放都会触发），若沿用这种写法，点会不停跳动。教程故意用随机点是为了先把绘图链路跑通（上面 `circle` 的属性按文末链接的示例源码补全），这个顺序是合理的，但别把这段代码当成数据接入的模板。

## 下一步

在接下来的一篇文章里，我会帮你继续改进这个散点图，改用某个数据源返回的数据。我还会解释如何让面板可以由用户配置。

在此期间，可以看看本文这个散点图插件的[源码](https://github.com/grafana/grafana-plugin-examples/blob/65cbd2e3f7b9223454911d52075c1ad5852a9317/scatterplot/src/ScatterPanel.tsx#L10-L58)。

如果你已经掌握了 [构建面板插件](https://grafana.com/tutorials/build-a-panel-plugin?pg=learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7-0&plcmt=in-text) 的教程，可以去 [Build a plugin](https://grafana.com/docs/grafana/latest/developers/plugins/?pg=learn-grafana-how-to-build-a-scatter-plot-plugin-in-grafana-7-0&plcmt=in-text) 页面看我们更进阶的插件开发指南。

---

## 总结

- **7.0 的分水岭是「面板即 React 组件」**：图表库可以自选，模板只提供骨架，SVG 元素直接写在 JSX 里，这比 Angular 时代通过 directive 操作 DOM 简单得多。
- **D3 与 React 必须划清 DOM 边界**：推荐 D3 只做数据变换（scale）、React 输出元素；只有坐标轴这类 D3 自己生成的子树才通过 `ref` 交出所有权。两者都抢 DOM 就会出现重复渲染或节点被清空。
- **坐标轴错位是坐标系问题，不是代码写错了**：SVG 原点在左上角且 y 向下增长，所以横轴默认贴在顶部、纵轴刻度跑到画布外。修法是标准三步——减 margin 算内层尺寸、外层 `<g translate>` 平移、横轴再 `translate(0, chartHeight)`。
- **`range([height, 0])` 的反转是散点图正确性的前提**：写反了图只是上下颠倒，肉眼很容易忽略，但会直接让「值越大越靠上」的直觉失效。
- **教程代码不是生产代码**：随机点、`as any`、每次渲染重新生成数据，都是为教学服务的简化。接真实数据时要处理 `PanelProps.data`、数据帧结构、以及重渲染时的记忆化。
