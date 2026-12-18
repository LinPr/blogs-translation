# Grafana 文档改版：新设计长什么样

> 原文标题：Grafana documentation: A look at the new and improved design
> 原文链接：https://grafana.com/blog/grafana-documentation-a-look-at-the-new-and-improved-design/
> 发布日期：2023-02-04

---

## 核心要点

- Grafana Labs 上线了技术文档的新设计，目标是更易访问、更现代、可随规模扩展。
- 左侧边栏改成「主题 + 嵌套子主题」的信息架构，让读者的浏览路径与真实搜索习惯一致。
- 目录从页面顶部的静态列表改成右侧浮动 TOC，滚动时始终能看到自己在哪一节。
- 每页页脚现在生成两组资源：基于 Hugo taxonomy 的「相关文档」和来自 Grafana Labs 的博客、网络研讨会等「相关资源」。
- 反馈入口被加强，贡献者的改进建议显著增加；写作团队规模在一年多里增长了三倍以上。
- 过去六个月还重构了 Grafana 开源文档的整体结构，为后续版本迭代做了准备。

## 导读

这是一篇产品公告：讲 Grafana 技术文档站点为什么改版、改了哪几处、以及改完之后观察到了什么。改版的核心不是换字体，而是信息架构——侧边栏按主题嵌套、右侧浮动目录、页脚关联资源，三处改动都指向同一个目标：让读者不丢失上下文。文中还给了参与贡献的入口，也就是 Writers' Toolkit。

---

我们最近为技术文档上线了新设计。这次改版的目标是：随着规模增长，让我们的技术文档更易访问、更现代、也更可扩展。

除了新外观（新字体和新布局），更新后的文档页面也体现了我们团队在演进和增强技术文档方面所做的底层工作。这一切都属于我们持续的承诺：打造帮助用户充分利用我们的开源项目与产品的技术文档。

## 为易用性做的设计改进

在着手为技术文档做新设计时，我们的写作团队和贡献者共同列出了一份改进需求清单。清单既包含长期目标，也包含短期修复项，重点放在易用性与可读性上。

### 更好的导航

用户查找信息的原因各式各样——解决问题、回答疑问，或者更深入地理解他们正在使用的工具。他们使用的方法也多种多样，最常用的是搜索引擎，但也会从我们的文档首页导航到感兴趣的不同主题。

因此，用户处于技术文档站点哪个位置，这个上下文很重要。在旧设计中，用户点开不同链接、深入到相关子主题时，我们常常把他们从原本要找的主主题上带偏。

我们希望文档站点上的用户旅程能更好地反映用户的需求与搜索习惯。于是我们把左侧边栏设计成：上层宽泛地列出关键主题，下面嵌套相关主题。这样围绕一个主题就形成了一个文档生态，更便于查阅和导航。

### 增加了浮动目录

页面顶部那种静态目录被我们换掉了，改成每页右侧的浮动目录。现在你滚动页面时，可以看到自己身处页面的什么位置。你也能看到接下来会有哪些主题，这有助于改善用户体验。

### 更好的资源获取

我们现在会在每页底部生成两组不同的资源：「相关文档」（由 [Hugo](https://gohugo.io/) 的 taxonomy 驱动）以及来自 Grafana Labs 的「相关资源」，其中包括[博客文章](https://grafana.com/blog/?pg=grafana-documentation-a-look-at-the-new-and-improved-design&plcmt=in-text)、[网络研讨会](https://grafana.com/videos/?pg=grafana-documentation-a-look-at-the-new-and-improved-design&plcmt=in-text)等，供用户继续探索。

> 💡 **译注**：为什么要特意提 Hugo 的 taxonomy？因为「相关文档」不是手工维护的列表，而是构建时由内容的前置元数据（分类、标签）反查出来的关联。这意味着作者只要写对 taxonomy 字段，关联关系就会自动出现——这是文档规模变大后仍能维持「相关阅读」质量的关键，否则每新增一篇都要人工回填链接。

### 更多反馈机会

这次改版有一个令人兴奋的结果：我们能更直接地听到社区的声音。我们一直在向用户征求反馈，但通过增强反馈功能、增加更直接的提示，我们经历了贡献者告知我们希望改进哪些具体主题的数量显著增长。写作团队很高兴能与用户建立直接联系，也期待收到更多反馈。

我们也欢迎你的贡献！可以先从我们的 [Writers' Toolkit](https://grafana.com/docs/writers-toolkit/?pg=grafana-documentation-a-look-at-the-new-and-improved-design&plcmt=in-text) 里了解我们的写作流程。

### Grafana Labs 文档的下一步

新的文档设计体现了我们对 Grafana Labs 文档所做的一些整体改进。过去六个月里，我们重构了 Grafana 开源文档的组织方式，这为它随未来 Grafana 版本继续成长和演进打下了良好基础。

面向 Grafana Cloud 用户的技术文档也在持续改进。不仅结构上更有逻辑，我们还在积极推进更多改动，帮助用户在 Grafana Cloud 中快速上手。

总的来说，我们致力于产出并维护尽可能好的技术文档。在一年多一点点的时间里，我们的文档团队规模增长了三倍以上，我们都很期待与你协作。

*开始为 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=grafana-documentation-a-look-at-the-new-and-improved-design&plcmt=in-text)、[Grafana](https://grafana.com/docs/grafana/latest/?pg=grafana-documentation-a-look-at-the-new-and-improved-design&plcmt=in-text)、[Grafana Tempo](https://grafana.com/docs/tempo/latest/?pg=grafana-documentation-a-look-at-the-new-and-improved-design&plcmt=in-text) 或 [Grafana Mimir](https://grafana.com/docs/mimir/latest/?pg=grafana-documentation-a-look-at-the-new-and-improved-design&plcmt=in-text) 做贡献吧！[Writers' Toolkit](https://github.com/grafana/writers-toolkit) 面向任何想为 Grafana Labs 文档做贡献、想了解我们如何构建文档、或者想用技术文档解决一个有趣问题的人。*

---

## 总结

- **改版的实质是信息架构，不是视觉**：侧边栏按主题分组、右侧浮动目录，解决的同一个问题是「读者滚动或跳转时不要丢失自己在哪」。
- **导航设计要对着真实行为做**：文中明确说用户主要从搜索引擎进来，所以侧边栏被设计成「主题 + 嵌套」，让落地页与上级主题之间始终有路径。
- **关联资源靠 taxonomy 自动化**：Hugo taxonomy 让「相关文档」在构建时生成，避免随文档量增长而失控的人工维护。
- **反馈通道变强会带来更多输入**：改版后具体改进建议明显增加，这是文档团队扩容（一年多增长三倍以上）之外的另一条改进来源。
- 适用边界：这是产品公告与设计说明，没有给出指标口径或 A/B 数据，效果判断以定性描述为主。
- 一句话：文档改版的价值不在于「看起来更现代」，而在于让读者在越来越大的文档体系里始终知道自己在哪、下一步去哪。
