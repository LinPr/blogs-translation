# 用 Docsy 带来更好的文档体验

> 原文标题：A Better Docs UX With Docsy
> 原文链接：https://kubernetes.io/blog/2020/06/better-docs-ux-with-docsy/
> 发布日期：2020-06-15
> 原文作者：Zach Corleissen（Cloud Native Computing Foundation）

---

## 核心要点

- Kubernetes 官网在 2020 年 6 月切换到 [Docsy](https://docsy.dev) Hugo 主题，这是站点四年来第一次有实质意义的 UX 改进。
- 最直接的收益是「右侧页内导航栏」：长文档不必再滚回顶部去找锚点，单页内的可跳转性明显提升。
- 主题还带来组织与可达性上的改善，并为「从 OpenAPI spec 自动生成 API 参考」打开了一条路——靠的是 Docsy 内置的 `swaggerui` shortcode。
- API 参考这项工作的落地要依赖 Google Season of Docs（GSoD）的人手，CNCF 正与该计划合作争取名额，目标时间点是当年 Q4，Google 于 8 月 16 日公布入选项目。
- 施工细节：SIG Docs 技术负责人 Karen Bradshaw 修掉了大量站点兼容性问题，包括 2018 年 Jekyll→Hugo 迁移遗留的最后一批 legacy 片段；Tim Bannister 与 Taylor Dolezal 负责评审。
- 主题的实际移植由 CNCF 委托加拿大维多利亚的 Gearbox 完成；Björn-Erik Pedersen 提供了 Hugo 0.60.0 之后升级路径的建议。

## 导读

一次「换主题」的公告，但换的东西是 Kubernetes 官网本身，所以值得一看。文章交代了三件事：换成了什么（Docsy，Hugo 生态里专为技术文档设计的主题）、换来了什么（页内导航、更好的组织、以及通向自动生成 API 参考的能力）、以及怎么换的（谁修兼容性、谁做评审、谁实际施工）。最有信息量的是那个 `swaggerui` shortcode：它意味着 API 参考可以从 OpenAPI spec 直接渲染，而不是靠人手维护一堆静态页面——这也是作者从 2017 年参与 SIG Docs 起就惦记的目标。

---

*编者按：Zach 是 Kubernetes 文档特别兴趣小组（SIG Docs）的主席之一。*

我很高兴地宣布，[Kubernetes 网站](https://kubernetes.io)现在用上了 [Docsy Hugo 主题](https://docsy.dev)。

Docsy 主题改善了站点的组织与可导航性，并为改进 API 参考打开了一条路。在四年多几乎没有实质性 UX 改进之后，Docsy 落地了一些技术内容的最佳实践。这个主题让 Kubernetes 站点更易读，也让单篇文章更易导航。它给站点做了急需的一次整容。

举个例子：给页面右侧加了一条用于导航页内主题的栏。再也不用滚回顶部去找路了！

这个主题也为网站未来的改进打开了通路。我最兴奋的 Docsy 能力是该主题的 [`swaggerui` shortcode](https://www.docsy.dev/docs/adding-content/shortcodes/#swaggerui)，它原生支持从 OpenAPI spec 生成 API 参考。CNCF 正在与 [Google Season of Docs](https://developers.google.com/season-of-docs)（GSoD）合作，为「今年 Q4 让更好的 API 参考成为现实」这件事争取人力。我们希望能被选中，也期待 Google 在 8 月 16 日公布入选项目名单。自从 2017 年我开始参与 SIG Docs 工作以来，更好的 API 参考一直是我的个人目标。看到这个目标近在咫尺，令人兴奋。

> 💡 **译注**：这里说的「path to improved API references」之所以重要，是因为 Kubernetes 的 API 参考长期是一套由 spec 一次性生成、再单独维护的静态页面，spec 一改，页面就得跟着重新生成或手工修补，两边很容易漂移。`swaggerui` shortcode 把「OpenAPI spec → 可交互文档」这一步交给主题内置能力，意味着 API 参考可以和 spec 保持同步，而不是一份需要单独维护的快照。

SIG Docs 的技术负责人之一 [Karen Bradshaw](https://github.com/kbhawkey) 做了大量繁重的工作，修掉了一系列站点兼容性问题，其中还包括我们在 2018 年[从 Jekyll 迁移到 Hugo](https://kubernetes.io/blog/2018/05/05/hugo-migration/) 时遗留的最后一批 [legacy 片段](https://github.com/kubernetes/website/pull/21359)。我们的其他技术负责人 [Tim Bannister](https://github.com/sftim) 与 [Taylor Dolezal](https://github.com/onlydole) 提供了大量评审。

也要感谢 [Björn-Erik Pedersen](https://bep.is/)，他就如何把 Hugo 升级到 [0.60.0](https://gohugo.io/news/0.60.0-relnotes/) 以上版本提供了极其宝贵的建议。

CNCF 与位于不列颠哥伦比亚省维多利亚市的 [Gearbox](https://gearboxbuilt.com/) 签约，由他们把主题应用到站点上。感谢 Aidan、Troy 以及团队其他成员的所有付出！

---

## 总结

- **换主题的真正收益是导航结构**：右侧页内目录解决了长文档里「滚回顶部找锚点」的老问题，这类改动对文档站的价值远大于视觉翻新。
- **`swaggerui` shortcode 是这次升级的长期赌注**：它把 API 参考从「手工维护的静态产物」变成「由 OpenAPI spec 渲染的视图」，一旦落地，spec 与文档之间就不会再漂移。
- **落地依赖外部人力**：Q4 的目标靠 GSoD 的人手，8 月 16 日的名单是这条路上的关键节点——这类公告里的时间点值得留意，它们决定了能力什么时候才真正可用。
- **兼容性债务被顺手还掉了一部分**：2018 年 Jekyll→Hugo 迁移遗留的 legacy 片段在这次一并清理，说明主题升级往往也是清理历史包袱的好时机。
- **分工很清楚**：SIG Docs 负责修站点与评审，CNCF 出钱、Gearbox 施工，社区成员提供 Hugo 升级经验——这是 Kubernetes 项目里典型的「志愿者 + 外包」协作模式。
- 一句话：一次主题升级，同时解决了「现在读起来难受」和「以后 API 文档没法维护」两个问题。
