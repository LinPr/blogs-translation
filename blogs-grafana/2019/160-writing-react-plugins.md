# 用 React 编写 Grafana 插件

> 原文标题：Writing React Plugins
> 原文链接：https://grafana.com/blog/writing-react-plugins/
> 发布日期：2019-03-27

---

## 核心要点

- Grafana 6.0 起插件可以用 React 写，不再只能用 AngularJS；配套发布了 `@grafana/ui` npm 包，2019 年 3 月时仍是 Alpha，React 插件框架还在做破坏性变更。
- Grafana 6.0 要求插件目录移出 Grafana 项目目录，必须改 `grafana/conf/custom.ini` 里的 `plugins = <path>` 并重启 grafana-server 才认得到。
- 插件最小结构是 `src/plugin.json` + `src/module.tsx`；`module.tsx` 里用 `new PanelPlugin()` 挂上 panel，再 `setEditor()`、`setDefaults()`。
- Panel 通过 `@grafana/ui` 导出的 `PanelProps` 拿到 height/width，用 `componentDidUpdate` 在 props 变化时重新拉数据。
- Editor 通过 `PanelEditorProps` 拿到 `onChange`，把新 options 合并回去触发 panel 重绘；最后必须用 webpack 把 TypeScript 转成 JavaScript 才能被 Grafana 加载。

## 导读

这是一篇动手向的入门文，回答"在 Grafana 6.0 上怎么从零写一个 React panel 插件"。结论落在三段式结构上：`module.tsx` 负责注册，Panel 负责画，Panel Editor 负责收集配置，三者通过 `PanelProps` / `PanelEditorProps` 两个接口串起来。读完你能拿到一份可跑通的最小骨架（官方示例仓库里有完整代码），也能知道几个当年必须注意的坑：插件目录位置、`custom.ini` 覆盖、webpack 构建、以及 `@grafana/ui` 当时还在 Alpha。

---

本文将带你了解如何用 [ReactJS](https://reactjs.org) 为 Grafana 编写插件。文中假设你对用 React 编写组件已有一些基础知识。

*（本文所用示例的完整代码可以在[这里](https://github.com/grafana/simple-react-panel)找到。）*

在 Grafana 6.0 中，我们开始了向使用 React 迁移的工作。这让你可以用 React 而不是 AngularJS 来编写插件。我们还在通过发布 Grafana 组件库——新的 [@grafana/ui](https://www.npmjs.com/package/@grafana/ui) npm 包——来降低编写 React 插件的难度。这个新的 npm 包仍处于 Alpha 阶段，我们正在对 React 插件框架做破坏性变更。但我们希望鼓励大家试用它，并尽早给我们反馈。

下面我们来看看如何用 React 和 TypeScript 构建你自己的插件。

## 环境准备

编写新插件时有几件事需要考虑。在 Grafana 6.0 中，我们需要把插件目录移到 Grafana 项目目录之外。你可以把插件目录放在平时存放代码的任何位置。接下来，我们要告诉 Grafana 去哪里找插件。Grafana 在 `grafana/conf/` 里自带一个 `defaults.ini` 文件，我们可以通过创建并修改 `custom.ini` 来覆盖它。所以先进入 `grafana/conf` 目录，执行 `cp defaults.ini custom.ini`。

用你惯用的编辑器打开 `custom.ini`，搜索这句话：

`Directory where grafana will automatically scan and look for plugins`

把下面那一行改成：

`plugins = <path to your plugins directory>`

改完后重启你的 grafana-server。

现在可以继续了！

## 目录结构

Grafana 需要你的插件具备一些基本的项目结构。Grafana 会去找位于 `src` 目录下的 `plugin.json`。`plugin.json` 里应该包含关于插件的一些信息；更多细节可以看[这里](/docs/plugins/developing/plugin.json/)。

同样在 `src` 目录下，我们还需要一个 `module.tsx` 文件。在这个文件里，我们将引入刚发布的 `@grafana/ui` 包带来的第一处魔法。

```
import { PanelPlugin } from '@grafana/ui';

import { RssPanel } from './components/RssPanel';
import { RssPanelEditor } from './components/RssPanelEditor';

import { defaults, RssOptions } from './types';

export const reactPanel = new PanelPlugin(RssPanel);

reactPanel.setEditor(RssPanelEditor);
reactPanel.setDefaults(defaults);
```

我们来逐行看看这个文件做了什么：

- 首先，我们创建了一个 `ReactPanelPlugin` 的新实例，这是一个从 `@grafana/ui` 导入的类。我们把 option 类型传了进去（这里就是 `RssOptions`，稍后会讲到）。
- 接着，我们用 `setEditor()` 函数为插件设置 editor 组件。
- 最后，我们设置可能有的默认 option。

就这样！

Grafana 加载插件并渲染出 panel 的链路，可以概括成下面三段：

{{< figure src="/images/posts/grafana/160-writing-react-plugins/01-flow.svg" caption="插件的三段式结构：module.tsx 向 Grafana 注册，Panel 用 PanelProps 渲染，Editor 通过 onChange 把新 options 写回 panel。" >}}

> 💡 **译注**：为什么这段十几行的文件是整个插件的入口？因为 Grafana 本身不编译插件代码，它只负责"在运行时按约定路径加载一个 JS bundle，并从里面取出一个已注册的插件描述对象"。`module.tsx` 的职责就是把"我这个插件是谁、panel 长什么样、配置界面长什么样、默认值是什么"这四件事声明清楚，交给 `PanelPlugin` 打包成一个对象导出。Grafana 拿到这个对象之后，剩下的渲染和配置交互全部由它驱动。所以你不需要写任何"注册到某个全局变量"的代码——导出即可，这是 Grafana 6.0 插件框架相对 AngularJS 时代最省事的一点。

## Panel

现在到了有趣的部分。这里你可以尽情发挥创造力。在这个示例里，我们要构建一个 RSS panel，需要某种表格来展示结果。我们会使用 `@grafana/ui` 导出的一个叫 `PanelProps` 的接口。它会提供我们需要的 props，例如 height 和 width。我不会具体讲怎么写 React 组件，但会强调我们为了让用 React 写的 panel 正常工作所做的几件事。

Panel 类的基础设置：

```
interface Props extends PanelProps {}
interface State {}

export class RssPanel extends PureComponent<Props, State> {}
```

使用 React 的生命周期方法很重要，这样才能保证组件在 props 变化时更新。我们在 Rss panel 示例里通过调用 `componentDidUpdate` 做到这一点。所以当用户更新 RSS feed 的 url 时，我们会更新 panel，从新的 url 拉取 RSS feed。在这个示例里，我们用了一个叫 `rss-to-json` 的库来拉取 RSS feed 并转换成 JavaScript 对象。

## Panel editor

为了给插件添加配置项，我们用了一个叫 Editor 的概念。在这个示例里我们会创建一个叫 `<RssPanelEditor />` 的组件。`@grafana/ui` 里同样为 Editor 提供了一个接口，叫 `PanelEditorProps`。如果我们把 option 类型提供给这个接口，就能获得 `onChange` 方法，用来在改动 option 时更新我们的 panel。

```
export class RssPanelEditor extends PureComponent<PanelEditorProps {
  onUpdatePanel = () => this.props.onChange({
    ...this.props.options,
    feedUrl: 'this new rss feed url'
  });
}
```

## 类型

我们强烈建议在 panel 里使用类型。这能让你和其他人更容易发现潜在的 bug。在这个示例里我们为 `RssFeed`、`RssFeedItem` 和 `RssOptions` 添加了一些类型。它们位于 `src/types.ts`。

## 构建

为了能让插件被加载，Grafana 期望代码是纯 JavaScript。在我们的 RSS 插件示例里，我们用 webpack 作为构建步骤，把 TypeScript 转译成 JavaScript。

## 测试

再次启动你的 grafana-server，确认插件已经注册。

`Registering plugin logger=plugins name="Rss Panel"`

在 dashboard 里新增一个 panel，然后在可视化选择器里找到你的新 panel。

## 总结

- 三段式结构是这套框架的全部：`module.tsx` 声明插件，Panel 负责渲染，Panel Editor 负责收集配置。理解这一点，后面所有 API 都只是往这三个位置上挂东西。
- 最容易卡住新人的不是代码而是环境：Grafana 6.0 要求插件目录位于 Grafana 项目目录之外，并且必须通过 `custom.ini` 里的 `plugins=` 显式指路，改完还要重启进程。
- `PanelProps` 给的是尺寸等渲染上下文，`PanelEditorProps` 给的是 `onChange`；两边都必须用 `componentDidUpdate` 之类的生命周期让"配置变了 → 重新取数 → 重绘"这条链路闭合，否则会出现改了 url 但图没变的错觉。
- 别忘了构建这一步：Grafana 只加载 JavaScript，TypeScript 必须经 webpack 转译，光有 `.tsx` 源码是不会被识别的。
- 文中示例来自 2019 年 Alpha 期的框架，`@grafana/ui` 当时明确说明会有破坏性变更；今天若要照着写，请以当前版本的插件文档为准，尤其是插件脚手架和打包方式已经完全不同。
