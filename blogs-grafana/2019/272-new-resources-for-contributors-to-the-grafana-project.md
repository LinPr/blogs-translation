# Grafana 项目为贡献者准备的新资源

> 原文标题：New Resources for Contributors to the Grafana Project
> 原文链接：https://grafana.com/blog/new-resources-for-contributors-to-the-grafana-project/
> 发布日期：2019-10-08

---

## 核心要点

- 2019 年 10 月，Grafana 项目补齐了四样贡献基础设施：`#docs` Slack 频道、贡献指南、文档风格指南，以及常用术语表（Glossary）。
- 贡献的门槛被明确摊开：测 UI 并报 issue、修 bug、改文档都算贡献，其中文档是当时缺口最大的一块。
- 文档风格指南覆盖语态、时态、文件命名约定与用词，且因为绝大多数既有文档写于指南之前，它同时也是「找出旧文档不一致」的工具。
- Grafana 6.0 大改了 UI 但没同步改文档，导致大量截图、操作步骤与细节过时或碎片化，这是当时最集中的可贡献点。
- 可对照的自查方式是拿正式文档站和 [Grafana Play](http://play.grafana.org) 这个 demo 版逐屏比对，差异「相当明显」。

## 导读

这是一篇面向潜在贡献者的招募文，但它真正有价值的地方不是「来帮忙」，而是把一个开源项目如何降低参与门槛讲清楚了：先给沟通渠道，再给入门路径，再给写作规范，最后指出具体哪里最缺人。文章回答的是「我想给 Grafana 做贡献，但从哪开始」这个问题，结论是文档是当年最容易切入、也最急需人手的入口。读完你能拿到三样东西：Grafana 官方认可的四类贡献方式、文档风格指南的实际作用，以及一个判断「哪页文档该改」的实用方法——把它和 Grafana Play 对照着看。

---

本月早些时候，Grafana 的初级开发者之一 Ivana Huckova 写了一篇[初级开发者如何给 Grafana 做贡献](https://medium.com/@ivanahuckova/how-to-contribute-to-grafana-as-junior-dev-c01fe3064502)的文章。作为一个由全球工程师共同支撑的开源项目，Grafana 非常鼓励任何人参与。顺便一提，可以帮上忙的地方有很多：测试 UI 并报问题、找出并修复 bug、改进文档，这些只是其中几项。

最近你逛过 Grafana 的 Slack 或 GitHub 仓库吗？你可能会注意到一些支持新贡献者的新资源，尤其是给技术写作者的：

- 新增 `#docs` Slack 频道
- [Contributing to Documentation](https://github.com/grafana/grafana/blob/master/contribute/documentation.md)
- [Documentation Style Guide](https://github.com/grafana/grafana/blob/master/contribute/style-guides/documentation-style-guide.md)
- 常用术语的[术语表](https://grafana.com/docs/guides/glossary/?pg=new-resources-for-contributors-to-the-grafana-project&plcmt=in-text)

## `#docs` Slack 频道

如果你和我们一样成天泡在 Slack 里，你就知道有一个可以随时抛出问题和想法的团队有多管用。我们为所有想更了解 Grafana、更了解我们的文档、以及想直接与核心团队互动的人建了一个 Slack 频道。

不管你是想打听 GitHub 上某个你想认领的 issue，还是想补一篇缺失的文档，核心团队（以及若干志愿贡献者）都在那儿帮忙。

在[这里](http://slack.raintank.io/)申请加入 Grafana 公开 Slack 频道的邀请。

## 贡献文档

改进后的[通用贡献指南](https://github.com/grafana/grafana/blob/master/CONTRIBUTING.md)，加上[文档贡献指南](https://github.com/grafana/grafana/blob/master/contribute/documentation.md)，回答的是每一个开源贡献者都会问的问题：我从哪开始？

你会在里面看到若干当前需要帮忙的 open issue 链接，包括给还在熟悉工具的人准备的、标了 “beginner friendly” 的那些。它还给出了几条准则，包括我们在文档里如何组织结构、如何确定风格。

## 文档风格指南

当你准备好真正钻进文档动手改动时，搞清楚「什么在风格上是对的、什么可能有问题」就很重要了。我们的[文档风格指南](https://github.com/grafana/grafana/blob/master/contribute/style-guides/documentation-style-guide.md)放在 GitHub 上，给出了 Grafana 专属风格的规则。语态、时态、文件命名约定、用词，都涵盖在这份持续更新的文档里。

这份风格指南不只帮那些从零开始为 Grafana 工具某个领域写文档的贡献者，它同时也是一个更好的方式，用来识别既有文档里的不一致。Grafana 的文档几乎全是在这份风格指南出现之前写的，所以有大量机会帮忙让每一页「在同一页上」——姑且这么说。

## 呼叫所有文档爱好者！

任何好产品都需要出色的文档来支撑它的开发者和用户。在 [Grafana 6.0 发布](https://grafana.com/blog/2019/02/25/grafana-v6.0-released/?pg=new-resources-for-contributors-to-the-grafana-project&plcmt=in-text)时，UI 做了大幅更新，但文档没有跟上。这导致大量图片、操作演示和细节过时，或者严重碎片化。有很多章节的格式不一致，也和文档站的其他部分不搭。

去看看 Grafana 文档站，再看一眼 [Grafana Play](http://play.grafana.org)——它是 Grafana 的 demo 版。两者的差异相当明显。

想帮我们一把？[文档贡献指南](https://github.com/grafana/grafana/blob/master/contribute/documentation.md)和[文档风格指南](https://github.com/grafana/grafana/blob/master/contribute/style-guides/documentation-style-guide.md)就是让你现在就能开始贡献的入口，以你力所能及的任何方式。如果你对记录开源项目有手感（或者想借机学会），请务必跟我们说一声。到我们的 “docs” Slack 里参与讨论，从这里开始。

*Brenda Harjala 是一位技术写作者，2019 年 9 月开始为 Grafana 的文档做贡献，并立刻把重心放在让别人也能更容易地参与进来。*

> 💡 **译注**：为什么「文档风格指南」这种看起来最无聊的东西值得单独写一节？因为文档类贡献的返工成本极高，而返工几乎都来自约定不统一。如果一个项目没有明说「用第二人称、现在时、文件名用什么分隔符」，那么 100 个贡献者会写出 100 种风格，维护者就得在评审里反复解释同一件事——这是社区项目最常见的隐性税。Grafana 的做法是把规范沉淀成一份可链接的文档：新人先读它，评审时直接引用它，争论就从「我喜欢哪种写法」变成「指南第几节怎么规定」。附带的好处是它可以反过来当审计工具用：既有文档写于指南之前，所以「哪页不符合指南」本身就是一份待办清单。这也是为什么文章最后建议拿文档站和 Grafana Play 逐屏对比——UI 变了而截图没变，是最容易发现、也最容易修的一类贡献点。

## 总结

- 这篇文章列出的四件东西构成一条完整的入门链路：找渠道（`#docs`）→ 找任务（beginner friendly issue）→ 学规范（风格指南）→ 查术语（Glossary）。任何社区项目想让新人上手，这套组合都是最小可用集。
- 「文档跟不上产品」是版本迭代的常态而非意外：Grafana 6.0 改了 UI，文档就在同一时刻开始欠债。判断一个项目文档健康度，看它有没有把这份欠债显式列成可认领的任务。
- 风格指南的最大价值是消灭评审中的主观争论，把讨论从审美偏好转成规则引用；它同时天然是一份既有文档的审计清单。
- 想贡献但不确定从哪下手时，最快的路径是拿文档截图和真实运行的 demo（这里是 Grafana Play）对照，差异处就是 PR 的候选项。
- 注意区分文中说的时间点：这些资源是 2019 年 10 月的状态，Slack 邀请链接（`slack.raintank.io`）和 GitHub 路径都可能已经迁移，实操时以仓库当前结构为准。
