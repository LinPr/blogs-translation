# 搭建你的 Grafana k6 性能测试套件：JavaScript 工具、共享库与其他

> 原文标题：Setting up your Grafana k6 performance testing suite: JavaScript tools, shared libraries, and more
> 原文链接：https://grafana.com/blog/setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more/
> 发布日期：2024-05-03

---


## 核心要点

- 尽管 k6 并不运行在 NodeJS 上，JavaScript 与 NodeJS 依然提供了丰富的工具生态，可用于增强我们的测试体验
- 例如，你可能会安装 k6 的 TypeScript 定义，以启用 Intellisense，并在你的 IDE 中获得 k6 自动补全与文档支持
- k6-jslib-aws：使用 Webpack 把 TypeScript 转译为 CommonJS 模块
- k6-rollup-example：使用 Rollup 把 test-commons 中的多个模块合并成单个模块文件
- 2017 年我们开源 Grafana k6 时，有一个简单而雄心勃勃的计划：让我们造一个开发者真正喜欢用、并且能帮工程团队构建更可靠软件的性能测试工具

## 导读

*编者按：本文是关于用 Grafana k6 组织性能测试套件的系列文章的第二篇。如果你还没读过，务必先看*[*系列第一篇*](https://grafana.com/blog/2024/04/30/organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text)*，它探讨了如何在测试套件中实现可复用的测试模式与其他最佳实践。*（全文分 5 个小节展开。）

---

2017 年我们开源 Grafana k6 时，有一个简单而雄心勃勃的计划：让我们造一个开发者*真正喜欢用*、并且能帮工程团队构建更可靠软件的性能测试工具。

我们已经实现了这个目标，从早期日子到现在走了很长的路。然而，我们依然收到大量关于如何最好地组织 [Grafana k6](https://grafana.com/oss/k6/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text) 性能测试套件的问题。

本文中，我们来看大型测试套件的一些基础要素，包括能提升代码质量的工具、搭建仓库、共享库等。这些方面对更好的维护至关重要，尤其是多人协作编写测试时。

无论你用的是开源 Grafana k6 还是 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text)——我们完全托管的性能测试平台——这些工具与实践都能帮你更快地规划并提速。

## 提升代码质量的 JavaScript 工具：Linter 与 Prettier

尽管 [k6 并不运行在 NodeJS 上](https://grafana.com/docs/k6/latest/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text#what-k6-does-not)，JavaScript 与 NodeJS 依然提供了丰富的工具生态，可用于增强我们的测试体验。

[ESLint](https://eslint.org/) 与 [Prettier](https://prettier.io/) 是多数 JavaScript 项目用来分析与更新 JavaScript 代码的两件必备工具。ESLint——一类被称为 *linter* 的工具——帮助识别并修复 JavaScript 错误，而 Prettier 确保你的测试代码按照你期望的风格保持一致格式。

这两个工具都运行在 NodeJS 上，通常通过各自的 npm 包安装。为了配置项目相关工具（以及依赖），把 k6 测试当作一个基于 npm 的项目来管理会很有优势。

在根目录运行 `npm init` 创建 `package.json`，然后安装你想在测试项目中使用的任何工具。例如，你可能会安装 k6 的 TypeScript 定义，以启用 [Intellisense](https://grafana.com/docs/k6/latest/misc/intellisense/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text)，并在你的 IDE 中获得 k6 自动补全与文档支持。

ESLint 与 Prettier 的配置说明我就略过了，因为相关教程已经很多。作为参照，这里给出软件质量专家 [Stuart Thomas](https://www.thequalityduck.co.uk/how-to-lint-k6-tests-and-add-a-pre-commit-hook/) 与 Grafana k6 Champion [Grzegorz Piechnik](https://sii.pl/blog/en/performance-under-control-with-k6-framework-initialization/) 的相关文章，以及 k6 示例中使用的 [eslintrc.js](https://github.com/grafana/k6-docs/blob/main/src/data/markdown/.eslintrc.js)。

*注意：对于刚接触 k6 的用户，我们要强调 k6 并不运行在 NodeJS 上，k6 CLI 也不应通过 npm 模块安装。更多信息请查阅*[*k6 安装文档*](https://grafana.com/docs/k6/latest/set-up/install-k6/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text)*。*

## 多仓库与中心团队

组织测试套件时的一个关键决策是：是做一个统一的套件，还是按项目分布多个测试套件。注意不要把它与 monorepo 对 multi-repo 的争论混淆——二者有关联，但那是另一个独立的架构决策。

Monorepo 通常更易搭建与管理。然而，把所有测试集中在单独仓库里，可能因为可见性更低、自主性更小而妨碍其他团队的参与。

我们的建议是**与你组织中其他测试项目的结构保持一致。** 通常，测试项目与被测代码库放在一起，因此建议遵循这一惯例。不过有时测试项目也会作为独立项目管理，这种做法也完全没问题。记住，在组织测试项目这件事上没有「一刀切」的方案。

首要目标应当是降低负责构建与测试系统的团队的参与门槛。适配现有的组织与项目结构、把测试放在离工程师更近的地方，会促进跨团队与跨项目的采用。性能测试绝不应该是一个孤岛式的项目。目标在于把它整合进各项目与团队的流程，从而把可靠性构建进系统的各个部分。

不过，跨职能项目常见的挑战是缺乏归属感，以及容易在其他优先级面前落后。**这正是可靠性（Reliability）与质量（Quality）领导者组成的中心小组能发挥关键作用的地方。** 他们引领全公司范围的努力，确保最佳实践在工程组织内落地。通常，这个中心团队负责维护共享库与推荐实践。

总结一下，对大型项目我们建议：

- 使用多个测试仓库，与你现有的测试项目结构对齐。
- 共享由中心团队维护的通用库。

## 打包并共享库

本节中，我们探讨用 bundler 构建共享库、并把它们导入测试项目的各种方案。我们建议先在一个独立仓库中试验，直到你的测试搭建足够稳定，再推广到其他项目。

在大型应用中，我们既要端到端地测试系统，也要独立测试系统与不同应用范围的各个部分。通常，每个项目有自己的一套性能测试，并在各测试项目之间共享自定义库。

在 k6 中，复用 JS 库最简单也最推荐的方式是从 URL [远程导入](https://grafana.com/docs/k6/latest/using-k6/modules/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text#remote-https-modules)。这个 URL 可以是 GitHub 这类公开位置、一台托管服务器，或任何 CDN。

```javascript
import { randomItem } from "https://jslib.k6.io/k6-utils/1.2.0/index.js";

export default function () {
	randomItem();
}
```

如果你的 JS 库由拆分成多个文件的若干 JavaScript 模块组成，你多半会想把它们打包并作为一个或多个公开模块发布，以便使用。为此通常用 [Rollup](https://rollupjs.org/) 与 [Webpack](https://webpack.js.org/) 这类模块打包器（module bundler），它们主要完成两件事：

- 在不同 JS 格式之间转译代码，例如把 TypeScript 转成纯 JavaScript。
- 把多个文件打包成一个或几个文件以便公开发布。

作为参照，这里给出两个把公开版本作为 GitHub release 资产托管的示例：

- [k6-jslib-aws](https://github.com/grafana/k6-jslib-aws)：使用 Webpack 把 TypeScript 转译为 CommonJS 模块。
- [k6-rollup-example](https://github.com/grafana/k6-rollup-example)：使用 Rollup 把 `test-commons` 中的多个模块合并成单个模块文件。

如果你访问这些项目的 GitHub release 页面，会发现打包好的公开模块以 release 资产形式提供。

复制该 release 资产的链接，并用这个 URL 在你的 k6 测试中导入远程模块：

```javascript
import http from "k6/http";
import {
	WorkloadConfig,
	sayHello,
} from "https://github.com/grafana/k6-rollup-example/releases/download/v0.0.2/index.js";

export const options = {
	stages: WorkloadConfig.smoke,
};

export default function () {
	console.log(sayHello());
	http.get("https://pizza.grafana.fun/");
}
```

但如果你在开发测试时想本地使用这个库呢？

一种做法是把该库作为基于 npm 的项目分发。JS 生态极其庞大，所以毫无疑问还存在其他做法，我也很想了解。

把它设置为 npm 项目后，你可以通过 `npm` 把库安装到本地 `node_modules` 目录，然后这样导入：

```javascript
import { WorkloadConfig, sayHello } from "test-commons";
```

棒！但先别急。记住 k6 既不运行在 NodeJS 上，也不会按 NodeJS 的模块解析算法导入模块。因此上面的 `import` 会失败。不过，这正是 JS bundler 出马的地方。

例如，`k6-rollup-example` 使用 [@rollup/plugin-node-resolve](https://www.npmjs.com/package/@rollup/plugin-node-resolve) 来定位测试中从 `node_modules` 目录导入的模块。你只需一条额外命令，就能把测试与其依赖一起打包：

```
npm run rollup -- --input samples/import-npm-test.js
```

`Rollup` 会在 `dist` 目录中生成一个与依赖一起打包的新测试文件。现在你可以像平常那样运行打包后的测试：

```
k6 run dist/import-npm-test.js
```

下图示意共享库从源码到测试执行的两种分发路径：

```
        ┌──────────────────────────────────────────┐
        │      共享库源码 (TypeScript / 多文件)   │
        └───────────────────┬──────────────────────┘
                            │
                    bundler (Rollup / Webpack)
                            │
          ┌─────────────────┴──────────────────┐
          ▼                                    ▼
  ┌───────────────────┐              ┌────────────────────┐
  │ 发布为 CDN /      │              │ 发布为 npm 包      │
  │ GitHub release    │              │ → node_modules     │
  │ 资产 (index.js)   │              │                    │
  └─────────┬─────────┘              └─────────┬──────────┘
            │                                  │
   远程 import (推荐)              需再打包测试 (Rollup)
            │                                  │
            └──────────────┬───────────────────┘
                           ▼
                  k6 run 执行测试脚本
```

第一种路径是 k6 原生支持的、最省事的方式；第二种路径适合要本地开发与调试库的场景，代价是每次运行前多一步打包。

## TypeScript 支持

TypeScript 对较大项目很有价值，因为类型安全能在使用库时帮助预防错误，并让代码更具可读性。

如果你想用 TypeScript 写 k6 测试，就需要上文提到的 bundler。这次 bundler 会把 TypeScript 代码转换成 [ES modules](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules) 或采用 CommonJS 模块的纯 JavaScript（ES5.1）；两种格式都兼容 k6。

作为参照，可以看看 [k6-template-typescript](https://github.com/grafana/k6-template-typescript)，它用 Webpack 作为 bundler。或者，你也可以在前面的 Rollup 示例中配置 [@rollup/plugin-typescript](https://github.com/rollup/plugins/tree/master/packages/typescript)。

好消息是 TypeScript 支持即将到来，这意味着你不再需要自定义的 bundler 配置。如果你已经在用 k6 扩展，可以现在就试用 [GitHub 上的 xk6-ts](https://github.com/grafana/xk6-ts)，它预计将在不久的将来被集成进 k6。

## 下一步：与社区分享

希望这些建议对你有用，并能帮你打造更好、更灵活的测试套件。实现你自己的框架与库，是在整个工程组织内采用并维护性能测试实践的关键。如果你想获得更多指引，务必看看我们[关于自动化性能测试的指南](https://grafana.com/docs/k6/latest/testing-guides/automated-performance-testing/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text)，它给出了建立可重复性能测试流程的指引。另外再强调一次，如果你还没读过我们[此前那篇博客](https://grafana.com/blog/2024/04/30/organizing-your-grafana-k6-performance-testing-suite-best-practices-to-get-started/?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text)，请务必看看，讲的是如何用 k6 组织性能测试套件。

特别感谢 Grafana k6 Champions Grzegorz Piechnik、Krzysztof Widera、Paul Maxwell-Walters 与 Sahani Perera，他们分享专业知识与经验，帮助塑造了这篇文章！

如果你有自己的建议或最佳实践想分享，请把它们加到我们的 [awesome k6 示例](https://github.com/grafana/awesome-k6?tab=readme-ov-file#examplestemplates)清单里，也在 [Slack](https://k6io.slack.com/) 与我们的[社区论坛](https://community.grafana.com/c/grafana-k6/70?pg=setting-up-your-grafana-k6-performance-testing-suite-javascript-tools-shared-libraries-and-more&plcmt=in-text)分享。你的洞见不仅对同行用户有用，也为 k6 团队考虑未来改进提供了重要信息。

以及，正如我们一直说的：从简单开始，然后迭代。测试愉快！

> 💡 **译注**：k6 的运行时不是 NodeJS，而是一个用 Go 写的、基于 Sobek JavaScript 引擎的运行时。因此 k6 既不读 `node_modules`，也不支持 CommonJS 的 `require()`；所有导入必须是 ES module 语法，且模块来源要么是 k6 内置模块、要么是可访问的远程 URL、要么是本地相对路径文件。这正是为什么用 npm 包分发共享库时，必须先经过 Rollup/Webpack 把依赖「摊平」成单文件，才能交给 k6 执行。

---

## 总结

**关键结论**

- 尽管 k6 并不运行在 NodeJS 上，JavaScript 与 NodeJS 依然提供了丰富的工具生态，可用于增强我们的测试体验
- 例如，你可能会安装 k6 的 TypeScript 定义，以启用 Intellisense，并在你的 IDE 中获得 k6 自动补全与文档支持
- k6-jslib-aws：使用 Webpack 把 TypeScript 转译为 CommonJS 模块

**行文脉络**

- 提升代码质量的 JavaScript 工具：Linter 与 Prettier
- 多仓库与中心团队
- 打包并共享库
- TypeScript 支持
- 下一步：与社区分享

*（本段由正文结构与核心要点自动整理。）*
