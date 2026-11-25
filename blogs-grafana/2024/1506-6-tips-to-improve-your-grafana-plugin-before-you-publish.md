# 发布前改进 Grafana 插件的 6 个建议

> 原文标题：6 tips to improve your Grafana plugin before you publish
> 原文链接：https://grafana.com/blog/6-tips-to-improve-your-grafana-plugin-before-you-publish/
> 发布日期：2024-06-07

---


## 核心要点

- 最近发布的 plugin-e2e 库让你能轻松创建面向多个 Grafana 版本的端到端测试，并把这些测试作为你的 CI 流程的一部分运行，从而持续验证插件在这些版本上工作正常
- 其次，我们想提供一些指引，让你把插件发布到我们的目录这件事变得前所未有的简单
- 如何贡献：给用户提供清晰的反馈、报 bug、与你协作的渠道，永远是个好主意。在 README 里告诉用户可以到哪里、以什么方式联系你
- 你们是让 Grafana 成为真正开放、可扩展可观测性平台的重要一环
- 如果你正在为插件提交审核与发布做最后打磨，那你来对地方了

## 导读

无论是帮你接入外部数据源，还是为仪表盘增加一种新的可视化类型，插件都是定制与扩展 Grafana 价值的强大方式。（全文分 7 个小节展开。）

---

今天你可以选择的 Grafana 插件生态非常丰富（且持续演进）。其中一些插件由 Grafana Labs 团队创建与维护，而许多则来自我们的商业伙伴与社区成员。

首先，我们要感谢所有已经开发、或正在开发本平台插件的合作伙伴与社区成员。你们是让 Grafana 成为真正开放、可扩展可观测性平台的重要一环。

其次，我们想提供一些指引，让你把插件发布到[我们的目录](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)这件事变得前所未有的简单。如果你正在为插件提交审核与发布做最后打磨，那你来对地方了。

本文给出六个重要建议，帮你为审核流程做好准备、让插件顺利发布，并被全球数百万 Grafana 用户发现。

*注：本文假设你已对 Grafana 插件的不同类型及如何构建有一定了解。如果你想进一步了解如何创建第一个插件，建议阅读[入门](https://grafana.com/developers/plugin-tools/?pg=blog&plcmt=body-txt)指南与[插件开发简介](https://grafana.com/developers/plugin-tools/introduction/?pg=blog&plcmt=body-txt)页面。*

下图示意从开发到发布的完整生命周期：

```
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │ 开发插件     │──▶│ README/元数据│──▶│ 本地验证     │
  │ create-plugin│   │ plugin.json  │   │ plugin-validator
  └──────────────┘   └──────────────┘   └──────┬───────┘
                                               ▼
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │ 出现在        │◀──│ 审核 & 发布  │◀──│ CI + Release │
  │ Grafana 目录 │   │ (Cloud 提交) │   │ GitHub Actions│
  └──────────────┘   └──────────────┘   └──────────────┘
```

## 建议 1：写一份完整的 README

想一想，一个人装好你的插件后，从零到「啊哈」应该花多长时间。你要确保用户能拿到配置并开始使用插件所需的一切信息，而且尽可能高效。

这在很大程度上靠一份写得好的 README 来实现——它基本上就是你插件的橱窗。我们为插件开发者提供了这份 [README 模板](https://raw.githubusercontent.com/grafana/plugin-tools/main/packages/create-plugin/templates/common/src/README.md)，由 `create-plugin tool` 生成，这样你就清楚该包含哪些信息。

除了插件的基本概述、用例与运行的核心要求之外，我们建议在 GitHub 上的 README 中包含以下内容：

- **截图（甚至视频）**：有时帮别人上手插件的最好方式是*展示*而不是*告知*。虽然不是硬性要求，但在 README 中放截图、甚至 YouTube 视频链接，是直观地带用户了解插件能力、帮他们更快上手的好办法。
- **动态徽章**：徽章是向浏览 README 的人提供一眼可见的有用信息的流行方式（这些徽章在 Grafana 插件目录中也会显示）。例如，一个徽章可以传达插件的最新版本、下载量，或者表明插件通过了某些代码与安全检查——这也有助于建立潜在用户的信任。你可以用 [Shields.io](http://shields.io) 上的生成器配合 [Grafana.com](https://grafana.com/?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text) 的 API，做出在你向市场发布新版本时自动更新的动态徽章。
- **如何贡献**：给用户提供清晰的反馈、报 bug、与你协作的渠道，永远是个好主意。在 README 里告诉用户可以到哪里、以什么方式联系你。

## 建议 2：添加元数据以提升可发现性

`plugin.json` 文件定义了插件的重要元数据，包括显示名称、描述，以及其他会影响用户如何找到你插件的重要组成。

发布时值得关注的 `plugin.json` 属性包括：

- `name`：这是插件的可读名称，会在[目录](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)中展示给用户。尽量取个合乎逻辑的名字！
- `description`：用来说明插件是做什么的、为什么值得使用。尽量不超过两句话。
- `keywords`：这些让你可以针对目录中的搜索词做优化，使插件更容易被发现。例如，如果你的插件处理 JSON 数据，就把 JSON 放进 keywords，这样用户搜索该词时更可能找到它。不过我们在审核时会检查相关性，所以请不要堆砌关键词！

想进一步了解 `plugin.json` 文件，请查看我们的[开发者文档](https://grafana.com/developers/plugin-tools/reference/plugin-json?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text)。

## 建议 3：声明插件兼容哪些 Grafana 版本（并针对它们做测试）

`plugin.json` 文件还允许你把插件可安装所需的最低 Grafana 版本指定为 `grafanaDependency`。最近发布的 [plugin-e2e](https://grafana.com/developers/plugin-tools/e2e-test-a-plugin?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text) 库让你能轻松创建面向多个 Grafana 版本的端到端测试，并把这些测试作为[你的 CI 流程](https://grafana.com/developers/plugin-tools/e2e-test-a-plugin/ci?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text)的一部分运行，从而持续验证插件在这些版本上工作正常。

## 建议 4：用 provision 提供测试环境

完全透明地说：我们很难给插件开发者提供审核流程耗时的具体时间线。不过，你可以采取一些步骤来缩短周期——用 provision 提供测试环境就是很重要的一项。

Provisioning 指的是在插件的 Docker 开发环境中准备并配置一个测试环境。这些测试环境对我们验证插件行为、确认其按预期工作至关重要；如果你在提交前做了 provisioning，审核周期总会更短。

但 provisioning 还有别的好处，包括：

- **鼓励贡献**：开箱即用的测试环境让社区成员与潜在贡献者更容易试验新特性或提交 pull request。
- **更容易搭建端到端测试**：通过在测试环境中 provision 示例仪表盘，你就为在本地开发与 CI 流水线中针对特定场景运行端到端测试做好了准备。
- **提升清晰度**：总的来说，provision 过的插件让技术型用户更容易理解插件如何工作。例如，如果用户是开发者，他可能会参考 provisioning 文件来弄清插件到底如何配置，并查看示例仪表盘。

想进一步了解插件 provisioning，请访问我们的[开发者文档](https://grafana.com/developers/plugin-tools/publish-a-plugin/provide-test-environment?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text)。

## 建议 5：验证你的插件

你可以在本机或 CI 工作流中运行我们的[插件验证器（plugin validator）](https://github.com/grafana/plugin-validator)工具，生成一份报告，列出可能阻止插件发布的任何安全或结构问题。该工具会运行一系列[分析器（analyzer）](https://github.com/grafana/plugin-validator#analyzers)，确保插件遵循某些最佳实践，并满足[我们与发布相关的要求](https://grafana.com/developers/plugin-tools/publish-a-plugin/publishing-and-signing-criteria/?pg=blog&plcmt=body-txt)。

运行该工具最简单的方式是使用 Docker 镜像，因为它包含了所有必要的依赖。例如：

```bash
docker run --pull=always grafana/plugin-validator-cli -sourceCodeUri https://github.com/grafana/clock-panel/tree/v2.1.2 https://github.com/grafana/clock-panel/releases/download/v2.1.2/grafana-clock-panel-2.1.2.zip
```

完整用法说明见我们的 [GitHub 仓库](https://github.com/grafana/plugin-validator)。

*注：如果你使用了下一个建议中讨论的 GitHub workflow，那么你在发布过程中其实已经验证过插件了。*

## 建议 6：用 GitHub Actions 自动化发布

要把插件发布到目录，你需要构建、签名并打包插件。打包有误的插件是我们在提交发布时最常发现的问题之一。

如果你的插件在 GitHub 上，请务必把[用于插件开发的 GitHub Actions workflow](https://grafana.com/developers/plugin-tools/create-a-plugin/set-up-github-workflows?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text) 加到仓库里。这个 [CI workflow](https://grafana.com/developers/plugin-tools/create-a-plugin/set-up-github-workflows?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text#the-ci-workflow) 会在每次提交时构建并测试插件，帮你尽早发现错误。

准备好发布时，使用 [release workflow](https://grafana.com/developers/plugin-tools/create-a-plugin/set-up-github-workflows?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text#the-release-workflow) 在提交审核之前完成签名、打包与 lint。该 workflow 会创建一个 GitHub release 草稿，并把签名打包后的插件作为 release asset。release workflow 甚至会用上面提到的插件验证器工具对插件做 lint。

## 下一步

当你把以上事项都勾选完成、准备好发布插件时，直接前往你的 Grafana Cloud 账号，[提交插件以供审核](https://grafana.com/developers/plugin-tools/publish-a-plugin/publish-a-plugin?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text#publish-your-plugin)。

如果你想了解改进插件的其他方式，请查看 [Grafana 开发者门户](https://grafana.com/developers?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text)以及 [GitHub 上的插件示例](https://github.com/grafana/grafana-plugin-examples/)。如果你对开发或发布流程有任何疑问，欢迎[在我们的社区论坛提问](https://community.grafana.com/c/plugin-development/30?pg=6-tips-to-improve-your-grafana-plugin-before-you-publish&plcmt=in-text)。

***编者注***：*本文最初由 Grafana Labs 前开发者关系倡导者 Marcus Olsson 于 2021 年 1 月撰写，2024 年 6 月更新，以反映发布 Grafana 插件的最新最佳实践。*

> 💡 **译注**：插件签名（signing）是这条流水线里最容易被忽视的一环：Grafana 后端插件需要私有签名密钥在发布时进行签名，公共目录中的插件由 Grafana 统一签名。如果本地自行构建却忘了签名，插件装到实例上会因签名校验失败而无法加载——这正是「打包有误」在所有审核驳回原因中占比很高的原因。

---

## 总结

**关键结论**

- 最近发布的 plugin-e2e 库让你能轻松创建面向多个 Grafana 版本的端到端测试，并把这些测试作为你的 CI 流程的一部分运行，从而持续验证插件在这些版本上工作正常
- 其次，我们想提供一些指引，让你把插件发布到我们的目录这件事变得前所未有的简单
- 如何贡献：给用户提供清晰的反馈、报 bug、与你协作的渠道，永远是个好主意。在 README 里告诉用户可以到哪里、以什么方式联系你

**行文脉络**

- 建议 1：写一份完整的 README
- 建议 2：添加元数据以提升可发现性
- 建议 3：声明插件兼容哪些 Grafana 版本（并针对它们做测试）
- 建议 4：用 provision 提供测试环境
- 建议 5：验证你的插件
- 建议 6：用 GitHub Actions 自动化发布
- 下一步

*（本段由正文结构与核心要点自动整理。）*
