# 你的插件还兼容 Grafana 吗？现在有工具能查了

> 原文标题：Is your plugin compatible with Grafana? There’s a tool for that!
> 原文链接：https://grafana.com/blog/is-your-plugin-compatible-with-grafana-theres-a-tool-for-that/
> 发布日期：2022-09-15

---

## 核心要点

- Grafana Labs 把内部用于检测破坏性变更的工具 **Levitate** 开放给插件开发者：一条 `npx @grafana/levitate@latest is-compatible` 就能检查插件与 Grafana plugins API 的兼容性。
- 检查对象是插件源码（如 `src/module.ts`）对 `@grafana/data`、`@grafana/ui`、`@grafana/runtime` 的用法，可与「最新 API」比，也可用 `--target @grafana/data@9.0.5` 这样的形式**锁定某个 Grafana 版本**比对。
- 该工具此前已接入 Grafana 仓库 CI，每个相关 pull request 都会产出破坏性变更报告；现在同一能力下放成本地 CLI 或 CI 步骤。
- 官方明确表示**不追求 100% 正确**：受 AST 静态解析的限制，目标是尽可能提升开发者的信心，而非穷尽运行时问题。
- 对插件作者的直接收益是：在用户发现插件装不上之前，先知道自己漏了哪些 API、哪些签名变了。

## 导读

Grafana 每升级一次，插件作者就得重新回答一个问题：我这套代码在新版本上还跑得动吗？过去只能靠人工读 changelog 或者等用户报错。Levitate 把这件事变成一个可自动化的检查步骤——解析插件的 import 和调用，与指定版本的插件 API 逐项比对。这篇文章讲了它怎么用、能查到什么程度，以及为什么不承诺 100% 准确。

---

在 Grafana Labs，我们一直在努力减少维护[插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)时需要投入的工作量——尤其是在跨越[不同 Grafana 版本](https://grafana.com/blog/2022/08/16/grafana-9.1-release/?pg=blog&plcmt=body-txt)的时候。这就是为什么我们很高兴提供一个工具，让你可以[检查插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)与最新 Grafana plugins API 的兼容性。

我们知道，开发者发现别人用不了自己的插件是件很挫败的事。过去几个月里，我们一直在做「一旦出现破坏性变更就立刻检测出来」这件事。为此我们开发了一个叫 [Levitate](https://github.com/grafana/levitate) 的工具，把它接进了我们的 CI 流水线，现在 Grafana 仓库里每一个相关 pull request 都会产出一份破坏性变更报告。它具体怎么工作，可以看[这里](https://github.com/grafana/grafana/blob/main/contribute/breaking-changes-guide.md)。

今天我们要宣布的是，我们给这个工具加了新能力——插件开发者可以用它来检查自己的插件在更老的以及更新版本的 Grafana 上能否正常工作。这个工具既可以接进 CI 工作流，也可以在本地机器上当作 CLI 使用。我们希望它能让开发者更好地理解 Grafana 里到底变了什么、更快地适配代码，并且对插件能正常工作这件事更有信心。

下图是这条检查链路的样子：

![Levitate 解析插件源码的 AST，取出它对 @grafana/* 包的实际用法，再与 --target 指定的那版 API 逐项比对，最后输出缺失的 API 或签名不匹配。](/images/posts/grafana/1010-is-your-plugin-compatible-with-grafana-theres-a-tool-for-that/01-levitate-flow.svg)

### 用起来就这么简单：

`npx @grafana/levitate@latest is-compatible --path src/module.ts --target @grafana/data,@grafana/ui,@grafana/runtime`

### 你也可以指定要对比的 Grafana 版本：

`npx @grafana/levitate@latest is-compatible --path src/module.ts --target @grafana/data@9.0.5,@grafana/ui@9.0.5,@grafana/runtime@9.0.5`

如何在本地运行以及如何接进 GitHub Actions 工作流，可以看[这里](https://github.com/grafana/grafana-plugin-examples/#api-compatibility)。

一次插件兼容性检查的输出长这样：

![一次插件兼容性检查的终端输出](https://a-us.storyblok.com/f/1022730/b1559e169f/output.gif)

> 💡 **译注**：`--target` 不带版本号时比对的是「最新」的 plugins API，相当于问「我的插件还能跟着 Grafana 一直往上升级吗」；带上 `@9.0.5` 这种版本号则是问「我的插件在某个具体版本上能用吗」。两种问法的用途不同：前者用于提前发现未来会踩的坑，后者用于确定自己支持的版本区间、写进 `plugin.json` 的 `grafanaDependency`。

## 这个工具能解决所有兼容性问题吗？

不能。我们并不追求 100% 的正确性，而是在 AST 树解析的限制下，尽可能、尽最大可能地提升开发者的信心。

欢迎告诉我们你对这个工具的想法！可以在[这里](https://github.com/grafana/grafana/discussions/53898)留下反馈。

想了解如何利用 Grafana 的插件生态接入 80+ 数据源，包括 Datadog、Splunk、MongoDB 等插件？看看[这场 webinar](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-emea/?pg=blog&plcmt=body-txt)。

---

## 总结

- **定位是「静态检查」而非「运行时验证」**：Levitate 只解析 AST，看得到 import 的符号和调用形状，看不到动态 require、反射式调用和运行时行为差异，所以官方坦承不承诺 100% 正确。
- **两种用法对应两种问题**：本地一次性排查用 CLI，长期防回归则接进 CI，把 `is-compatible` 变成一个会失败的步骤。
- **`--target` 是核心参数**：不写版本 = 对最新 API 检查；写 `@grafana/ui@9.0.5` = 对固定版本检查，后者适合用来确定插件声明的兼容区间。
- **它检查的是插件 API 契约，不是 Grafana 的行为变更**：面板渲染、数据源请求行为之类「API 没变但语义变了」的问题它抓不到，仍需靠 changelog 与人工测试补齐。
- 一句话概括：在用户报「插件装了但打不开」之前，用一条命令把最廉价的那部分兼容性检查自动化掉。
