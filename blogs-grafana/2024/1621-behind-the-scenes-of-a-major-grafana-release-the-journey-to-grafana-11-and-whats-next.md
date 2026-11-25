# 一次重大 Grafana 发布背后的故事：通往 Grafana 11 的旅程与下一步

> 原文标题：Behind the scenes of a major Grafana release: the journey to Grafana 11 and what’s next
> 原文链接：https://grafana.com/blog/behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next/
> 发布日期：2024-11-16

---


## 核心要点

- 今年早些时候我们发布 Grafana 11 时，心里有三个主要目标
- 在「Grafana's Big Tent」播客第 7 集中，一群 Grafanista 回答了这个问题以及更多
- 这群人深入探讨了 Grafana 11 的细节，涵盖从 Explore Metrics 到万众期待的子文件夹功能的落地
- 这是我们反复听到的诉求……而事实证明迁移过程可能成为一道障碍
- 而你们中的一些人——尤其是那些刚开始探索最新 Grafana 大版本中所有新功能的人——可能会想：我们究竟是如何实现这三个目标的？

## 导读

今年早些时候我们发布 Grafana 11 时，心里有三个主要目标；在「Grafana's Big Tent」播客第 7 集中，一群 Grafanista 回答了这个问题以及更多；这群人深入探讨了 Grafana 11 的细节，涵盖从 Explore Metrics 到万众期待的子文件夹功能的落地。全文分 5 个小节展开。

---

> 注意：截至 2025 年 2 月 20 日，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

今年早些时候我们[发布 Grafana 11](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text) 时，心里有三个主要目标：

1. 让探索、可视化和告警你的数据变得更容易
2. 让大规模管理 Grafana 变得更容易
3. 通过插件以及更好的插件与应用开发工具，让扩展 Grafana 的能力变得更容易

你可能已经感觉到这里有某种共性。而你们中的一些人——尤其是那些刚开始探索最新 Grafana 大版本中所有新功能的人——可能会想：我们究竟是如何实现这三个目标的？

在「Grafana's Big Tent」播客第 7 集中，一群 Grafanista 回答了这个问题以及更多。本期主持人是 Grafana Labs 工程总监 Mat Ryer 与 Grafana Labs CTO Tom Wilkie，嘉宾是 Grafana 高级产品总监 Mitch Seaman 以及 Grafana Labs 联合创始人、Grafana 的创造者 Torkel Ödegaard。

这群人深入探讨了 Grafana 11 的细节，涵盖从 [Explore Metrics](https://grafana.com/blog/2024/05/14/how-to-explore-metrics-without-promql-queries-in-grafana/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text) 到万众期待的[子文件夹](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text#organize-grafana-dashboards-with-subfolders)功能的落地。他们还带我们看了 Grafana Labs 团队如何构建新功能的管线（提示：社区和 hackathon 扮演了重要角色）、预览了 Grafana 12 会有什么，以及（很重要的）他们对 Oasis 重组巡演的看法。

本文分享节目中的一些亮点。你也可以在下面观看完整播客。

> *注意：以下是「Grafana's Big Tent」播客第二季第 7 集的亮点。为篇幅与清晰起见，下面的文字稿经过编辑。*

**Mitch Seaman**：Torkel，十年前多一点[你开始做 Grafana](https://grafana.com/blog/2023/12/05/the-story-of-grafana-documentary-celebrating-oss-community-and-innovation/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text) 的时候，你想过十年多一点之后你还在做它吗？

**Torkel Ödegaard**：没有。它当时就像个业余项目，也许在我所在的团队里能有点用……所以我完全没想过。

**Mat Ryer**：一个彻底失控的业余项目。

**Torkel**：不过还挺好玩的，因为我的日常和早期并没有本质不同——我主要还是写代码、看 PR，也许帮团队处理一些棘手的改动。但没错，还是在看 UX 挑战和 UI 上的事，努力让 Grafana 每天好一点。

## Grafana 11：亮点

**Tom Wilkie**：好了，怀旧到此为止。Mitch，Grafana 11 里有什么新东西？

**Mitch**：嗯，从高层看，我们在 Grafana 11 里想做的事是确保帮助新用户更容易地监控和排障。而「新」这个词其实很宽泛。它可能真的指新用户，也可能只是指那些耐心稍差一点的用户。Grafana 已经走过了早期采用者阶段——那个阶段有很多喜欢往深处钻的折腾型用户。所以我们就是想磨平一些粗糙的边缘。最粗的那条边缘就是学 PromQL 和 LogQL，以及执行你的第一个查询。

然后我们也改进了 Grafana 的管理——改进了认证，以及设置单点登录这类东西的方式。我们还做了一个非常好用的工具，用来从 Grafana 开源版或 Grafana Enterprise 迁移到 Grafana Cloud，这在很多方面都很棒，而且对大多数人免费。

我们总爱说「不管 Grafana 世界里还在发生什么，我们一直在做新的数据源和新的可视化」。所以我们有一批新数据源，还有一些新面板以及面板里更好的功能。

然后发生的一件大事（我们一直在做）是让 Grafana 本身可扩展得多，也可以说是重构我们的后端，让构建「看起来、用起来就像 Grafana 原生功能一样」的应用变得容易得多。

### 易用性改进：Explore Metrics、更顺畅的 Grafana Cloud 迁移，等等

**Tom**：从你提到的第一点开始吧，易用性功能。我猜你指的是新的 Explore 功能？Torkel，Explore Metrics 的第一个原型其实是你做的，对吧？

**Torkel**：对，那也是我在 Grafana 11 里最兴奋的功能——Explore Metrics，它真正解决的是「上手」体验。但我也喜欢它同时面向新用户和非常有经验的用户：它替你做了很多活，你不必自己写 Prometheus 查询。你可以从某个指标所有可能的维度去看它，按任意维度拆解或分组，而不必搭一个复杂仪表盘、加一堆 group-by 变量或做大量工作。

所以即便你是经验丰富的 PromQL 用户，也能从这个 UI 获得很多收益——用它来排障，弄清在高度聚合的图上到底是什么 pod 造成了尖峰。

**Tom**：我很清楚地记得你做这个的时候，因为你当时就坐在我旁边（在伦敦）。你对它兴奋得不行。

**Torkel**：是啊，大部分是在一次管理层 offsite 期间做的，那期间我没怎么注意你和房间里其他人说的话，因为我太投入了，而且看到它填补了通往终极目标的巨大鸿沟：排障时你真正想用的是什么？比如能从一张图快速走到「到底是什么造成了尖峰」，而且不用手动跳到 Explore、改查询，或者搭建细致的下钻仪表盘。让 Grafana 替你做完这些，那真是……很神奇。

**Tom**：我自认是 PromQL 专家，但连我都觉得 Explore Metrics 超级有用。你可以拿一个 histogram，在新的 Explore Metrics 里比自己去写正确的查询、搞对 group-by、再手动配置面板快得多、也容易得多地看到它的热力图。事实上我发现自己几乎每天都在用它，尽管我自己能写 PromQL。

所以这是……我想是一月份，你做了第一个原型。然后我们搞了一次 [hackathon](https://grafana.com/blog/2022/06/17/inside-grafana-labs-hackathons-how-they-work-and-what-projects-ended-up-on-the-product-roadmap/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text)，你从 Explore Metrics 得到灵感，做了 [Explore Logs](https://grafana.com/blog/2024/04/09/find-your-logs-data-with-explore-logs-no-logql-required/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text)，对吧 Mat？

**Mat**：就是这样。同一个思路，看他们在 Explore Metrics 里做了什么，以及这种新的观察方式。Cyril Tovena（Grafana Labs 高级软件工程师）对我说：「如果我们对日志做和 Explore Metrics 一样的事会怎样？」结果效果非常好。就是同一个想法换个对象。那个项目确实赢了 hackathon。然后已经有一个团队接手了，干得很棒，在 GrafanaCON 上把 [Explore Logs 推到公开预览](https://grafana.com/blog/2024/04/09/find-your-logs-data-with-explore-logs-no-logql-required/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text)。

**Tom**：我觉得我们现在真的打破了 Grafana 里的一道心理屏障，因为这也是 Grafana 最早一批高度「数据源特定」的功能之一。这是一个专为 Prometheus 打造、专为 Loki 打造的体验，[现在也轮到 Tempo 和 Pyroscope](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text) 了。Torkel，我说得对吗？我们以前真没做过类似的事，对吧？

**Torkel**：对，没有。我想以前有些功能的数据源支持有限，但从来没有像这样一个主线功能，我们会想「就只为 Prometheus 建它。从这里开始。真正把这个难题解决掉。以后再考虑其他数据源，如果有的话……但先看看只专注一个数据源和一个问题时我们能走到哪。」

**Tom**：对。而结果是我们走得相当远。当你把挑战的范围收窄，你就能做出更丰富的方案。

**Mitch**：对，而且在每一个正试着第一次学 PromQL 的 Grafana 用户背后，都有一支搭好了可观测性工具的站点可靠性工程师团队。特别是在大公司里，你有一个核心团队——也许五六个人——他们懂一些可观测性，也懂怎么运维我们的栈。而对做 Grafana 的我们来说，正是这些人我们交流得最多，因为他们在努力给用户提供真正好用的服务。我们也想确保给他们提供好工具。

所以这一轮我们重点做的事都与易用性有关。我们推出了新的单点登录 UI。

但我想我最兴奋去讲、也最紧张去演示的，是 [cloud migration 应用](https://grafana.com/docs/grafana-cloud/account-management/migration-guide/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text#grafana-cloud-migration-assistant)。这是我们反复听到的诉求……而事实证明迁移过程可能成为一道障碍。于是我们开始做工具。重点是能一键把我整个 Grafana 实例迁到 Grafana Cloud。

### 子文件夹：看似细微却很有分量的功能

**Tom**：我觉得 GitHub 上 Grafana 呼声最高的功能之一就是[子文件夹](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text#organize-grafana-dashboards-with-subfolders)，对吧？

**Mitch**：没错。你当然可以把它归为管理类功能，但它影响每个人。显然，做出这个功能花了巨量工作，因为文件夹——Torkel，是吧？——曾经是仪表盘，或者说现在仍然是仪表盘？

**Torkel**：嗯，我们最初那一版的想法是它们就是仪表盘，某种意义上你可以在那里建更好的层级。所以一个概览仪表盘其实也像一个容器。我们后来确实放弃了这个想法，但它们还是有点住在同一张仪表盘表里。我们从没真正把它重构掉，所以它们仍住在仪表盘表里，后来制造了各种麻烦。

**Mitch**：对。所以两年、几千小时后，你现在可以把文件夹放进文件夹里——听起来很细微，但非常重要。而这类功能执行起来出人意料地难。一旦做出来，你会觉得它们本来一直就该在。

### 数据可视化的更新

**Mat**：随着越来越多人开始用 Grafana，似乎有一类「更成熟」功能的需求。但「日常」层面的改进——也就是数据可视化——也总有一堆，对吧？

**Torkel**：对。这是我们一直在做的事——给可视化加新选项。但每个加进可视化的新功能都必须真正证明自己有必要。我有时会在 PR 很后期才进来说：「但这真的需要吗？」因为从 Grafana 一开始我就担心功能蔓延。

要判断该追求哪个新选项总是很难。尤其如果它是一个 UI 选项，我会问它是否真的必要。但很多时候答案是「需要」，因为它解决了一个很多用户和客户都遇到的普遍问题。

所以 Canvas 面板有了[新的按钮功能](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text#custom-visualizations-with-canvas-panel)。你可以添加按钮和动作，这真的很酷。而 [XY chart](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/xy-chart/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text) 是一个图表/绘图面板，在「可视化什么类型的数据」上灵活得多。它不只做时序。X 轴和 Y 轴上可以放任何东西，它面向的是非时序图。

**Mitch**：我觉得这些就是亮点。另外我要说，不管别的在发生什么，Grafana 里总有一批团队在稳定地交付并改进[数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text)和面板。这是公司的根。有意思的是我们聊了很多新东西、炫的东西，但真到对外讲一次发布时，数据可视化团队和数据源团队在做的事才是真正的「面包和黄油」。

## 新 Grafana 功能的灵感来自哪里？

**Mat**：那么，想法从哪来？这是怎么发生的？你如何挑选什么是重要的、什么能进最终发布？

**Mitch**：简短回答：到处都有。

**Torkel**：对，我们从 GitHub 收集反馈，那是最直接的渠道。我们看一个 GitHub issue 有多少点赞、多少评论等等。显然，我们也从通过 Grafana Cloud 使用 Grafana 的客户以及 Twitter 那里得到大量反馈。开大会时，我们从参会者那里得到很多想法，这些会影响我们构建什么。内部也有很多。我们自己是 Grafana 的重度用户，通过我们的 hackathon、以及各个团队解决自己的问题和痛点，我们会冒出很多好想法。

**Mitch**：Grafana 11 里有两个功能特别有意思：它们是大客户要求的，结果在社区里反响很大。Torkel，你提到了按钮面板。有个客户说：「嘿，我们有个老旧的 IT 监控工具，上面有个很好用的按钮，能让我们启动、停止或重启服务器。」我们说：「这听起来很危险。」他们说：「可我们真的很需要。」于是我们想，在我们最灵活的面板——Canvas 面板——里给你一个创建按钮的选项怎么样？你可以把它当 Postman 用；你可以打一个 API，我们甚至给你一些 basic auth 之类的东西。结果发现，能在 Grafana 仪表盘上放一个可交互的按钮，威力相当大。

然后是 cloud migration。我们听到很多客户说想迁到 Grafana Cloud。尤其在早期迭代里，它甚至对只想迁到 [Grafana Cloud 免费层](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)的爱好者也很有用。

## 我们如何交付新功能

**Tom**：过去一年我们构建 Grafana 的方式有很多变化。在 Grafana Labs 我们开始做了哪些不一样的事？

**Torkel**：最重大的变化其实是我们现在怎么把软件发布到云端。我们定期做——每周、几乎每天，取决于改了什么——并让它成为我们构建软件的方式。也就是：「好吧，这个东西必须先在 Grafana Cloud 上跑通。」

**Mitch**：对，然后对开源发布，每两个月做一次引入新功能的 minor 发布，在中间那些月份里，做一次只包含 bug 修复的计划内 patch 发布。

**Tom**：这意味着我们发布的开源软件质量——它事先已经和我们的 Grafana Cloud 用户一起被测过了，对吧？所以意味着我们开始走得更快，发布质量更高的软件。而作为 Grafana Labs 的工程师，你能比自己构建的新功能「等到一次发布、等某人升级、用了、再报 bug」快得多地发现问题。

**Mitch**：完全正确。内部一直存在一点差异：我们在 Grafana Cloud 里构建的一些新应用和 Grafana OSS 之间——Grafana OSS 被绑在每月或每六周一次的发布周期上。这让我们很难获得反馈，最重要的是很难在软件面对真正广泛受众之前测试可靠性。

**Tom**：那么当我们把这些功能都发到 Grafana Cloud 里时，一次「重大」发布现在意味着什么？

**Mitch**：对，这让 [GrafanaCON 主题演讲](https://grafana.com/events/grafanacon/2024/keynote-grafana-11/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text)的气势稍微泄了点儿，因为云用户会说：「这功能我已经用了三四星期了。」但这意味着发布本身稳定得多。我们说的是 bug 大幅减少，以及结果上更快的升级——因为人们更有信心。

**Tom**：那太酷了。那我们怎么管理 Grafana 里这种变更流？我们每天或每周往 Grafana Cloud 里发东西。它什么时候会到开源用户和 Grafana Enterprise 用户手里？

**Mitch**：具体日期和时点在细节里，但我尽量说清。我们在 Grafana Cloud 里有发布通道。我们有一个 fast 通道，大致每天升级；stable 通道每周升级；slow 通道每月升级。然后 Grafana 开源版和 Enterprise 按那种双月节奏发布，至少新功能是这样。所以发布是在循环的，比如我认为 stable 通道里的功能大致是过去（再说一次）一周的。总之，minor 发布拿到的软件至少已经在 Grafana Cloud 里跑了一周。这是极简版。

## 关于 Angular 弃用你需要知道的

**Tom**：Grafana 11 里有一个功能、一件内部行话级别的事，我想花了七年，还没人提到。Torkel，你知道我在说什么吗？

**Torkel**：是 Angular 吗？

**Tom**：对，跟我们讲讲 [Angular 弃用](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text)。

**Torkel**：就像我们前面说的，Grafana 快 11 岁了。这段时间里技术变了。早期我们用的前端框架叫 Angular 1。后来有一个新的、现代的 Angular，那和它不是同一个库。这个是 Google 弃用掉的库，被一个完全不同的新版 Angular 取代了。所以我们从 2018 年开始把 Grafana 切换到并重写为 React，一个组件一个组件地替换，同时也开始做基于 React 的新面板与插件架构。这花了很长时间，因为就像在赛车高速行驶时把它的所有零件换掉。而且它还得兼容人们通过 Grafana 插件给「车」加装的各种扩展，这非常有挑战。

我们非常努力地不去破坏现有部署、现有插件和现有仪表盘，因为我们希望人们升级、拿到新功能、用上新能力。所以对向后兼容的强关注让这个过程比本来要长得多。但没错，这段旅程现在终于走到头了。

## 下一步是什么？

**Tom**：Grafana 的近期未来是什么？Grafana 12 里会有什么？

**Torkel**：现在我们大致把新的仪表盘架构和向它的迁移收尾了，我们到了一个我很兴奋的节点。我们可以去探索有影响力的新仪表盘功能和改动了——这是很久没做过的事，因为旧的仪表盘架构还深深缠在旧 Angular 的工作方式里。

所以这就是新的 [Scenes 架构](https://grafana.com/blog/2023/09/12/grafana-scenes-is-generally-available-start-building-highly-interactive-apps-today/?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text)做的事……它让添加更动态的功能更容易。其中让我兴奋的一点是更容易构建更动态的面板布局，也许是标签页式布局，以及更灵活的面板定位——这可能让「把仪表盘定义为代码」变得更容易。

**Mitch**：当然。我们在内部大量讨论如何让 Grafana 在云上易于运维和扩展，这当然意味着代码库的速度和可靠性这类好事，但也从中冒出来一些很酷的机会，比如能按多得多的属性搜索 Grafana 里的任何资源——让搜索更快、更强、也更易用一点。

**Tom**：你还提到了一个[数据源路线图](https://github.com/orgs/grafana/projects/619/views/1?pane=info)。你知道哪些快来了吗？

**Mitch**：数据源团队在背后改进了他们交付和管理数据源的方式，这让快速交付一大批成为可能。听听这个清单。这些是今年到目前为止已经出来的数据源。作为参考，我们通常一年出四五个。我们有 PagerDuty、SurrealDB、DynamoDB、Infinity 插件得到支持、CosmosDB、Yugabyte、Catchpoint、Cloudflare、Adobe Analytics、CockroachDB、Netlify、Drone、Zendesk 和 Atlassian Statuspage。我们在说上半年 15 个数据源。所以有很多要出来。

接下来也有一些不错的。基本上我们正在走到可观测性工具长尾的末端。我们花很多时间覆盖数据库，比如直接集成数据库，让你能可视化应用数据，然后我们在开发者工具上有一些很有意思的探索。可能[公开路线图](https://github.com/orgs/grafana/projects/619/views/1?pane=info)里还有更多，但数据源这块动静很大。几乎像另一档播客了。

下图示意本次讨论里提到的「发布到云优先」的变更流：

```
  工程师提交改动
        │
        ▼
  ┌──────────────── Grafana Cloud 发布通道 ────────────────┐
  │  fast   ── 约每天升级   ──┐                            │
  │  stable ── 每周升级     ──┼──▶ 云端用户先吃到          │
  │  slow   ── 每月升级     ──┘                            │
  └──────────────────────────┬─────────────────────────────┘
                             │ 至少稳定运行一周
                             ▼
  ┌──────────── OSS / Enterprise 发布节奏 ────────────────┐
  │  minor（每两个月）── 引入新功能                        │
  │  patch（间隔月份）── 仅 bug 修复                       │
  └───────────────────────────────────────────────────────┘
```

*「Grafana's Big Tent」播客想听到你的声音。如果你有精彩的故事要分享、想加入对话，或有任何反馈，请联系 Big Tent 团队：* *[bigtent@grafana.com](https://grafana.com/blog/2024/08/23/grafanas-big-tent-podcast-season-2-is-here/bigtent@grafana.com?pg=behind-the-scenes-of-a-major-grafana-release-the-journey-to-grafana-11-and-whats-next&plcmt=in-text)**。你也可以在* *[Apple Podcasts](https://podcasts.apple.com/us/podcast/grafanas-big-tent/id1616725129)* *和* *[Spotify](https://open.spotify.com/show/3beQvS8to0rYs1gxOnPrfD?si=bf046f54fe214615)**上补听「Grafana's Big Tent」第一季和第二季。*

> 💡 **译注**：这篇里最能落到实践的一条信息，是「先上云、后进 OSS」的发布策略带来的质量差异。Mitch 说的机制是：新代码先在 Grafana Cloud 的 fast 通道跑，再经 stable 通道至少一周，才随 OSS 的 minor 发布出去。对自托管用户的含义是：你拿到的 11.x.0 里，那些功能其实已经在多租户云环境里被大量用户用过一段时间了。这也解释了为什么「大版本发布」的戏剧性下降了——真正的曝光发生在云上，而不在发布日。另一处值得注意的伏笔是 Angular 到 React 的七年迁移：它之所以拖这么久，核心不是技术，而是「不能破坏现有插件与仪表盘」这一向后兼容承诺，这也解释了为什么 Scenes 架构要到 11.3 才 GA。

---

## 总结

**关键结论**

- 今年早些时候我们发布 Grafana 11 时，心里有三个主要目标
- 在「Grafana's Big Tent」播客第 7 集中，一群 Grafanista 回答了这个问题以及更多
- 这群人深入探讨了 Grafana 11 的细节，涵盖从 Explore Metrics 到万众期待的子文件夹功能的落地

**行文脉络**

- Grafana 11：亮点
- 新 Grafana 功能的灵感来自哪里？
- 我们如何交付新功能
- 关于 Angular 弃用你需要知道的
- 下一步是什么？

*（本段由正文结构与核心要点自动整理。）*
