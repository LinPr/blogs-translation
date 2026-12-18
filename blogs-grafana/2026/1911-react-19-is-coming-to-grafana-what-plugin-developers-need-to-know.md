# React 19 即将来到 Grafana：插件开发者需要了解什么

> 原文标题：React 19 is coming to Grafana: what plugin developers need to know
> 原文链接：https://grafana.com/blog/react-19-is-coming-to-grafana-what-plugin-developers-need-to-know/
> 发布日期：2026-01-22

---


## 核心要点

- 因此，React 库的作者们开始停止对 React 18 的支持，这反映了社区对新版本的采用
- 作为 4 月即将发布的 Grafana 13 的一部分，我们将升级到 React 19——这个用于构建用户界面的前端库最新的主版本
- 对大多数 Grafana 插件来说，这次更新只需要少量代码改动和一次依赖审计，以确保与 React 19 兼容，但我们希望提供一些指引，让这个过程对开发者社区尽可能顺畅
- React 19 于 2024 年 12 月发布，为开源前端社区带来了新功能与性能改进
- 拖延 React 升级会增加 Grafana 受性能问题、bug 或已在 React 19 及更新版本 React 依赖中修复的漏洞影响的可能性

## 导读

作为 4 月即将发布的 Grafana 13 的一部分，我们将升级到 React 19——这个用于构建用户界面的前端库[最新的主版本](https://react.dev/versions)。Grafana [使用 React](https://grafana.com/blog/an-inside-look-at-how-react-powers-grafanas-frontend/?pg=react-19-is-coming-to-grafana-what-plugin-developers-need-to-know&plcmt=in-text)作为其前端 UI 及活跃插件生态的核心技术。这次升级确保我们与更广泛的 React 生态保持一致，并让我们得以利用 React 持续的性能增强与新 API 功能。（全文分 3 个小节展开。）

---

我们想先说一句：感谢我们不断壮大的插件开发者社区。你们的工作是 Grafana 如此强大的重要组成部分，我们也清楚，这样的升级需要你们投入一些时间和精力。对大多数 Grafana 插件来说，这次更新只需要少量代码改动和一次依赖审计，以确保与 React 19 兼容，但我们希望提供一些指引，让这个过程对开发者社区尽可能顺畅。

下面具体看看 Grafana 插件将如何受到即将到来的 React 19 更新的影响、如何为你的插件做依赖审计，以及如何处理过程中可能遇到的常见挑战。

## 为什么要升级 React？

React 19 [于 2024 年 12 月发布](https://react.dev/blog/2024/12/05/react-19)，为开源前端社区带来了新功能与性能改进。因此，React 库的作者们开始停止对 React 18 的支持，这反映了社区对新版本的采用。

如果 Grafana 不保持 React 更新，前端代码及其 React 依赖就有变得过时的风险。拖延 React 升级会增加 Grafana 受性能问题、bug 或已在 React 19 及更新版本 React 依赖中修复的漏洞影响的可能性。

## 这次更新如何影响插件？

### **Grafana 插件中的 React 版本**

Grafana 在运行时与所有已加载的插件共享同一个 React 实例。这意味着在插件 `package.json` 中更新 React 版本并不会改变运行时版本。相反，目标是向 Grafana 的运行时对齐，并专注于编写向前兼容的代码。

**重要：** 不要尝试强制使用不同的 React 版本，也不要打包 React。在本地固定另一个版本会导致测试环境与 Grafana 运行时环境不一致。

### **React 19 的破坏性变更**

React 19 引入了以下可能影响插件功能的破坏性变更：

- 移除 `propTypes` 检查以及函数组件上的 `defaultProps`
- 移除旧版 context API（`contextTypes` 与 `getChildContext`）
- 移除字符串 refs
- 移除 `createFactory`
- 移除 `ReactDOM.findDomNode`
- 移除 `ReactDOM.render` 与 `ReactDOM.unmountComponentAtNode`
- 重命名内部 React API `__SECRET_INTERNALS_DO_NOT_USE`

React 19 破坏性变更的完整列表见[此处](https://react.dev/blog/2024/04/25/react-19-upgrade-guide)。

### **生态风险**

依赖 React 内部实现的库也可能阻碍升级。我们已经替换掉了 Grafana 代码库中一个这样的依赖（`rc-time-picker`）。

## 如何判断你的插件是否受影响

为了让这个过程尽可能顺畅，我们创建了 `@grafana/react-detect` 工具，帮你了解这次更新对你插件的影响。该工具会扫描插件构建后的 JavaScript 文件与源码，定位潜在的兼容性问题。只需在插件根目录（`package.json` 所在处）执行以下命令：

1. `npm run build`
2. `npx -y @grafana/react-detect@latest`

CLI 工具的输出会帮助识别源码或依赖中使用了可能受 React 19 破坏性变更影响的位置。

**注意：** 该 CLI 工具可能产生误报，尤其是当你的源码或某个依赖同时支持多个 React 版本时。它的定位是识别不兼容代码可能存在位置的第一步。

react-detect 会打印出与它发现的破坏性变更相关的各类消息。我们建议遵循它的建议和给出的链接来处理被标记的问题。随着你开始处理插件中的问题，如果你想重新运行 react-detect CLI，请确保先执行 `npm run build`。

下面是该 CLI 工具输出的示例类型。

下图示意插件与 Grafana 共享 React 实例的运行时关系：

```
     ┌──────────────────────────────────────────┐
     │        Grafana 前端运行时（Grafana 13）  │
     │        React 19（唯一实例）              │
     └───────┬───────────────┬──────────────┬───┘
             │               │              │
       ┌─────▼─────┐   ┌─────▼─────┐  ┌─────▼─────┐
       │ 插件 A    │   │ 插件 B    │  │ 插件 C    │
       │ 不打包    │   │ 不打包    │  │ 不打包    │
       │ React     │   │ React     │  │ React     │
       └───────────┘   └───────────┘  └───────────┘
        ↑ 本地 package.json 里的版本只影响构建/测试，不影响运行时
```

### 未检测到 React 19 破坏性变更

> 💡 **译注**：理解"共享单一 React 实例"是这次升级的关键。插件如果把 React 打进自己的 bundle，页面上就会同时存在两个 React 实例，导致 hooks 报错、context 失效等诡异问题——这也是为什么官方明确要求"不要打包 React、不要固定版本"。你的 `package.json` 里的 React 版本只是给本地构建和测试用的，真正的运行时版本由 Grafana 决定。

---

## 总结

**关键结论**

- 因此，React 库的作者们开始停止对 React 18 的支持，这反映了社区对新版本的采用
- 作为 4 月即将发布的 Grafana 13 的一部分，我们将升级到 React 19——这个用于构建用户界面的前端库最新的主版本
- 对大多数 Grafana 插件来说，这次更新只需要少量代码改动和一次依赖审计，以确保与 React 19 兼容，但我们希望提供一些指引，让这个过程对开发者社区尽可能顺畅

**行文脉络**

- 为什么要升级 React？
- 这次更新如何影响插件？
- 如何判断你的插件是否受影响

*（本段由正文结构与核心要点自动整理。）*
