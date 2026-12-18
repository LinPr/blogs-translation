# 观看 Grafana 10 演示：新可视化、插件工具，以及最新版本里的更多内容

> 原文标题：Watch Grafana 10 demos: New visualizations, plugin tools, and more from the latest Grafana release
> 原文链接：https://grafana.com/blog/watch-grafana-10-demos-new-visualizations-plugin-tools-and-more-from-the-latest-grafana-release/
> 发布日期：2023-06-30

---


## 核心要点

- Grafana 10 本月在 GrafanaCON 2023 上揭晓，当然也不例外
- 从更直观的导航到更新的插件开发工具，Grafana 10 的增强让新老用户都能受益
- 该节目受「k6 Office Hours」启发——后者是一档主要聚焦 k6 性能与负载测试工具的直播，Grafana Labs 于 2021 年收购了 k6
- 了解一些具有变革性的 Grafana 10 更新
- 每一次 Grafana 大版本发布，我们都力求为用户带来更宽广、更强大、更精简的数据可视化特性

## 导读

每一次 Grafana 大版本发布，我们都力求为用户带来更宽广、更强大、更精简的数据可视化特性。[Grafana 10](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=watch-grafana-10-demos-new-visualizations-plugin-tools-and-more-from-the-latest-grafana-release&plcmt=in-text#share-grafana-dashboards-with-public-dashboards) 本月在 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt) 上揭晓，当然也不例外。

---

从更直观的导航到更新的插件开发工具，Grafana 10 的增强让新老用户都能受益。与 Grafana 10 发布同步的，是 [Grafana OSS 的十周年](https://grafana.com/about/press/2023/06/13/grafana-ships-v10-on-10-year-anniversary-as-it-surpasses-20-million-users/?pg=blog&plcmt=body-txt)——对这项如今无处不在的可观测性技术而言，这是一个重要里程碑：它拥有超过 2,000 万用户，以及面向 150 多个数据源的插件。

「这个产品现在已经非常成熟，而我记得很多年前试用它时还缺这些成熟度，」Grafana k6 高级开发者倡导者 Nicole van der Hoeven 在 YouTube 最近一期「Grafana Office Hours」中说，「光是插件的那些[更新]就足以说明这个生态成熟到什么程度。当你已经走到这一步——不只是团队在构建核心特性，你还在为社区提供工具，让他们想加什么特性就加什么特性——你就知道自己手里有很不错的东西了。」

在这期 Office Hours 中，van der Hoeven 与 Grafana 产品总监 Mitch Seaman 坐下来，重点聊了 Grafana 10 带来的一些最新、最棒的特性。*（注：「Grafana Office Hours」是由 Grafana Labs 团队成员主持的每周直播，讨论可观测性相关最佳实践。该节目受「k6 Office Hours」启发——后者是一档主要聚焦 k6 性能与负载测试工具的直播，[Grafana Labs 于 2021 年收购了 k6](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=watch-grafana-10-demos-new-visualizations-plugin-tools-and-more-from-the-latest-grafana-release&plcmt=in-text)。）*

下面看看这期 Office Hours 的节选与演示，了解一些具有变革性的 Grafana 10 更新。你也可以在这里观看完整一期。

*注：以下节选为篇幅与清晰度做过编辑。*

**Nicole：在较高层面，Grafana 10 你主要关注了哪些方面？**

**Mitch：** 我们一年做一次大版本发布，发布本身会带来很多功能，但现实是每一次大版本更像是我们整年工作的汇合。所以 Grafana 10 的规划基本上在[我们发布 Grafana 9](https://grafana.com/about/press/2022/06/14/grafana-labs-announces-release-of-grafana-9.0-featuring-new-visualizations-and-alerting-improvements-and-expands-its-open-source-offerings-with-on-call-management/?pg=blog&plcmt=body-txt)之后立刻就开始了。主要目标——我们去年开始研究、想在产品里改进的东西——第一是让上手 Grafana 更容易。我们注意到的一件事是，Grafana 是个高级用户工具。从一开始，它就是开源领域里由开发者打造、为开发者服务的工具。

所以有很多人完全习惯 DIY 的方式，自己做集成、自己往里插东西。但我们越来越注意到，有一整批新用户开始了解 Grafana，并且对可视化数据感兴趣，无论数据在哪里。而且他们不再只是工程师——还包括业务分析师、财务分析师，或者能源领域做科研、[想把数据接进来](https://grafana.com/about/events/grafanacon/2023/session/grafana-opentelemetry-to-reduce-electricity-usage-at-sentry-software/?pg=blog&plcmt=body-txt)的人。他们对数据库怎么工作并不熟悉，更别说该用哪种连接与认证方式去连 InfluxDB 了。所以我们今年投入了不少，去帮助全新的用户——尤其是那些对 Grafana 各种话题并不熟知的用户——上手、连上他们的数据，并成功创建第一个仪表盘。

**Nicole：那是不是意味着 UI 有很多变化？**

**Mitch：** 我用起来的时候，Grafana OSS 与 Grafana Cloud 的首页都会引导我去连接数据。但我们注意到很多用户会这么做：「你看，我是新用户，我来这个工具是为了创建仪表盘。」于是他们从仪表盘页面开始——你会注意到 Grafana 10 里那个页面看起来和以前相当不同。以前那里只有一个面板——像角落里一个矩形——你会立刻进入某种编辑面板的状态。

而这对于一个用户的第一体验来说真的很棘手，因为他们不只是要学着怎么创建仪表盘，他们甚至可能根本还没把 Grafana 实例连到任何数据源。所以我们做了一个全新的入门体验，来选择你的第一个数据源。

这挺好，因为有时我打开这个工具是因为手上有数据迫不及待想可视化，但有时我只是在探索，看看这是不是我会想用的工具。我可以把各种数据可视化与布局选项都玩一遍，先熟悉这个工具，而不用先配数据源。

**Nicole：还有别的 UI 改进想重点提一下吗？**

**Mitch：**[Grafana 新的导航](https://grafana.com/about/events/grafanacon/2023/session/new-grafana-10-product-navigation/?pg=blog&plcmt=body-txt)里有几处变得更好了、更顺滑了。我只重点提一个：面包屑（breadcrumbs），它对于知道自己在 app 里的位置、以及四处跳转非常方便，尤其是当你在看某个文件夹里的仪表盘时。你可以导航回那个文件夹，看看其他所有仪表盘。这一点尤其重要，因为我们近期在 Grafana 开源版里以 feature flag 形式引入了嵌套文件夹。所以，随着我们让创建层级、以及更深的导航层级变得更容易，能用这些面包屑在其中导航就非常好。

**Nicole：换个话题，能聊聊新的 Canvas 面板吗？**

**Mitch：** 我很喜欢 [Canvas](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)，因为它让你能以完全自定义的方式，去可视化那些你希望别人理解的数据。而数据可视化根本上就是帮人们理解数据、并让数据可用。Canvas 做到了我们过去用其他可视化一直做不到的事：你可以自己发明你数据的表现形式。

所以你能加入的动画类型是有一些具体的限定，但我其实不认为动画是 Canvas 最有价值的部分。最有价值的是能够以自定义方式布局数据。

**Nicole：说到数据可视化，公共仪表盘有哪些最新更新？**

**Mitch：**[公共仪表盘（Public dashboards）](https://grafana.com/docs/grafana/latest/dashboards/dashboard-public/?pg=blog&plcmt=body-txt)是一种把仪表盘公开到互联网上可访问的方式。所以它在仪表盘的分享选项里。公共仪表盘仍处于 feature flag 之后，而且我认为它会一直如此，因为在很多情况下，你根本不希望任何人能把仪表盘公开分享出去。但在很多场景下——比如 [Golden Grot Awards 的获奖者](https://grafana.com/blog/2023/06/15/meet-our-golden-grot-awards-grand-prize-winners/?pg=watch-grafana-10-demos-new-visualizations-plugin-tools-and-more-from-the-latest-grafana-release&plcmt=in-text)——让用户能分享就非常好。所以我们在公共仪表盘上投入了很多精力，因为我们希望人们能把自己的数据分享给世界。这是很多人想要做很久的事。同时我们也用心处理了查询缓存、以及限制公共仪表盘观看人数这类事情，因为我们不希望你的数据源被大量加载打爆。所以公共仪表盘带有一些额外的缓存与安全特性，确保人们不会对你的实例有过多访问。

**Nicole：Grafana Scenes 是 Grafana 10 另一个重大公布。能聊聊它吗？**

**Mitch：**[Scenes](https://grafana.github.io/scenes/) 以现在的形态来说，是一个前端 JavaScript 框架，用于在 Grafana 的 app 插件里构建类似仪表盘的体验。Scenes 由一堆组件构成——panel 是组件，时间范围选择器是组件，模板变量是组件，tab 也是组件。你可以使用这些组件，在我们为 Scenes 提供的示例 app 里能看到其中很多。

Torkel Ödegaard 在[另一期近期的 Office Hours](https://www.youtube.com/watch?v=pJlWAD5SUYA) 里详细讲了如何真正创建一个使用 Scenes 的应用。但要看到成果——我是说，那相当令人惊叹。

**Nicole：这次发布在插件方面还有什么新东西？**

**Mitch：** 所以 Scenes 是影响插件开发者的最大增强之一——大概也是最大的公布。我们另外在做的，基本上就是让开始构建 Grafana 插件变得更容易，以及让它们在新版本 Grafana 出来时保持兼容。有一个可以运行的[新命令](https://www.npmjs.com/package/@grafana/create-plugin)，还有一个新的插件开发者工具包。你运行 `yarn create @grafana/plugin`，就会得到一系列选项：你想创建哪种插件、插件是否需要后端、以及是否要跑一个 GitHub workflow（那是一套 API 兼容性检查）。我们也有一些[自动化工具](https://grafana.com/blog/2022/09/14/is-your-plugin-compatible-with-grafana-theres-a-tool-for-that/?pg=watch-grafana-10-demos-new-visualizations-plugin-tools-and-more-from-the-latest-grafana-release&plcmt=in-text)帮你按 Grafana Labs 的公开上架标准来审查插件，这样你自己就能判断这个插件是否已经可以发布。例如，如果你做了一个数据源插件，用来集成你公司做的某个工具，并想把它提供给社区、让它在 [Grafana.com](https://grafana.com/?pg=watch-grafana-10-demos-new-visualizations-plugin-tools-and-more-from-the-latest-grafana-release&plcmt=in-text) 上可用，你就可以检查它的兼容性，检查它是否已具备发布条件。到了要把它放到[我们的上架页面](https://grafana.com/orgs/grafana/plugins/?pg=blog&plcmt=body-txt)时，与 Grafana Labs 团队对接就轻松多了。

*（注：想了解更多插件更新内容，请看[这期「Grafana Office Hours」](https://www.youtube.com/watch?v=MliUlT3UNdM)，嘉宾是 Grafana Labs 高级产品经理 David Harris。）*

**Nicole：关于 Grafana 10 或 Grafana OSS 十周年，有什么收尾想法吗？**

**Mitch：** 这次发布对用户来说真的很令人兴奋。上手更容易，数据可视化方面有一大堆非常强大的特性。对想在这个平台上构建更多自定义东西的开发者来说更容易。事件响应以及你能用 Grafana 做的所有核心事情都有改进。而我特别期待看到人们用 Scenes 这个应用框架创造出各种新东西。

> 💡 **译注**：Mitch 反复提到的「让上手更容易」，背后其实是一个产品定位的转变，值得点出来：Grafana 早期是**「专家工具」**——它的默认假设是「你已经知道自己要连什么数据源、要画什么」。所以旧版空状态直接把你扔进面板编辑器，编辑器的第一个动作就是「写查询」。这对熟悉 PromQL 的人是高效的，但对「我只想看看这些数据长什么样」的人是一堵墙。
>
> Grafana 10 的改法是把这条路径拆成两步：
>
> 1. **先选数据源，且允许「不选」**——你可以先把 Canvas、布局、可视化类型玩一遍，不配任何数据源。
> 2. **再进面板**——进入时上下文已明确。
>
> 顺带说清三个容易混的发布状态概念，本文都出现了：
>
> - **feature flag 之后**（public dashboards、嵌套文件夹）：代码已合入，但默认关闭，需在配置里显式开启。适合「功能可用但存在安全或稳定性顾虑」的场景——公共仪表盘就是典型，因为它会把你的数据暴露到公网。
> - **experimental / 实验性**：默认可用，但 API 可能变，不承诺兼容（例如此前 k6 的 `experimental/grpc`）。
> - **GA / 正式可用**：API 稳定，承诺向后兼容（例如本文提到的 Grafana 10.1 里 metrics explorer 将 GA）。

*想了解更多 Grafana 10，请查看我们在 GrafanaCON 2023 的点播场次「**[深入 Grafana 10](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)**」。你也可以今天就[下载最新版 Grafana](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)，或者在 Grafana Cloud 上试用——它有慷慨的永久免费额度，以及适合各种使用场景的方案。[今天就免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- Grafana 10 本月在 GrafanaCON 2023 上揭晓，当然也不例外
- 从更直观的导航到更新的插件开发工具，Grafana 10 的增强让新老用户都能受益
- 该节目受「k6 Office Hours」启发——后者是一档主要聚焦 k6 性能与负载测试工具的直播，Grafana Labs 于 2021 年收购了 k6

*（本段由正文结构与核心要点自动整理。）*
