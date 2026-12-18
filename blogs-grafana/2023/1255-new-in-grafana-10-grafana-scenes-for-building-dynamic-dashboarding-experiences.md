# Grafana 10 新特性：用 Grafana Scenes 构建动态的仪表盘体验

> 原文标题：New in Grafana 10: Grafana Scenes for building dynamic dashboarding experiences
> 原文链接：https://grafana.com/blog/new-in-grafana-10-grafana-scenes-for-building-dynamic-dashboarding-experiences/
> 发布日期：2023-08-04

---


## 核心要点

- 随着 Grafana 10——我们这个数据可视化平台的最新大版本——的发布，我们想探索一些赋能开发者社区的新方式
- 当前的目标是用 Scenes 框架替换现有的仪表盘运行时，然后再看看如何启用 Scenes 框架提供的这些新布局与新特性
- 等这件事做完，我们就能探索加入一些现有仪表盘架构没能支持、或做起来极其困难的新特性，比如条件面板，以及更好的下钻支持
- 值得注意的是，Grafana Scenes 还拥抱了「可扩展性」这一理念，让开发团队能构建高度动态、可定制的仪表盘体验
- 这是一档每周直播节目，讨论可观测性相关的最佳实践

## 导读

随着 [Grafana 10](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=blog&plcmt=body-txt)——我们这个数据可视化平台的最新大版本——的发布，我们想探索一些赋能开发者社区的新方式。一个典型例子就是 [Grafana Scenes](https://grafana.github.io/scenes/?pg=blog&plcmt=body-txt)：一个新的前端库，让开发者可以直接在自己的 Grafana 应用插件里，创建类似仪表盘的体验——包括查询与转换、动态面板渲染、时间范围等。

---

值得注意的是，Grafana Scenes 还拥抱了「可扩展性」这一理念，让开发团队能构建高度动态、可定制的仪表盘体验。

「Grafana 非常重视开源，所以插件生态以及应用对我们来说同样不可或缺——它们是 Grafana 之所以出色的关键，」高级开发者关系工程师 Nicole van der Hoeven 在最近一期 *Grafana Office Hours* 中说道。这是一档每周直播节目，讨论可观测性相关的最佳实践。「如果这个平台没有这么强的可扩展性，它就不会有现在一半的出色。所以我们想让[开发者]更容易做他们想做的事，而不必自己从头写一遍。」

在这一期 *Office Hours* 中，Nicole 与 Grafana Labs 联合创始人、Grafana 的创造者 Torkel Ödegaard 坐下来聊了 Scenes 究竟是如何做到这一点的。他们还在一场实时 Q&A 中回答了社区的问题。想了解更多 Grafana Scenes 的内容，请看下面摘自该期 *Office Hours* 的节选与演示。你也可以在这里观看完整节目：

*注意：以下节选经过编辑，以控制篇幅并提升清晰度。*

**Nicole：你能详细说说 Scenes 到底是什么，以及它如何影响开发者社区吗？**

**Torkel：** Scenes 是我们把新的仪表盘架构抽出去做成的一个独立库，目的是让它易于被应用插件消费。所以它是一个 TypeScript 库，包含新的 API 与新的组件，使应用插件能够基本上嵌入一整套仪表盘——带模板变量、时间范围、可视化与布局，还部分支持下钻页面与标签页（tabs）。这基本可以用声明式的方式完成，在状态层面需要手工串联的地方极少。它既是状态系统，也是组件系统：你声明想要的可视化状态、想要的查询与时间范围。

接下来酷的地方在于，你可以在此基础上加各种动态行为。比如有条件地显示仪表盘的某一部分，或根据用户操作动态改变它——你可以往面板上加按钮，而对普通仪表盘你显然做不到这一点。你可以加上这些程序化的层次，做出动态得多、用户友好得多的仪表盘，或者说「数据应用」——我更愿意这么叫它。

**Nicole：所以 Scenes 让构建应用插件更容易了？**

**Torkel：** 是的，而且它极其声明式。如果你只想要标签页和几个仪表盘视图、再加一点点额外逻辑，那差不多 99% 都是声明式的。你只要定义模型，然后可以用普通仪表盘来构建你想要的可视化与查询——把那些你想纳入 Scenes 应用的面板的相关 JSON 模型复制过来就行。

**Nicole：如果我想开始用 Scenes，但以前从没创建过插件呢？**

**Torkel：** 要真正利用好它，你得是一名插件开发者，而且得从应用插件入手。我们有一些 Scenes 示例——我知道 [create-plugin](https://github.com/grafana/plugin-tools/blob/main/packages/create-plugin/README.md) 工具带一个 Scenes 起步模板——我们也有讲基础功能的[文档](https://grafana.github.io/scenes/docs/getting-started/?pg=blog&plcmt=body-txt)。但懂 TypeScript、会一点前端开发会很有帮助。所以能真正用起来、并做出有意思东西的门槛目前还是比较高。长期来看，我们想探索如何以真正声明式、非插件的方式实现其中一部分能力。

这样你就能拿到条件面板、这些布局以及部分动态行为的好处，但仍然是以——比如说——JSON 格式、或某种更可序列化的简单声明式模型来做。但我认为那可能还需要一年以上。当前的目标是用 Scenes 框架替换现有的仪表盘运行时，然后再看看如何启用 Scenes 框架提供的这些新布局与新特性。在那之后，我想我们会考虑如何通过持久化的仪表盘 schema 模型来启用这些动态运行时行为。

**Nicole：能从 Scenes 的使用场景出发，多谈谈「应用」与「插件」的区别吗？**

**Torkel：** 好，所谓 Grafana 应用，我们指的是 Grafana 的 app 插件，它只是运行在 Grafana 内部的一种插件形式。

Scenes 框架依赖 Grafana 运行时。这一点未必永远成立；我们有兴趣探索让它依赖一个独立运行时的可能。它仍然需要查询 Grafana 后端，也需要有个地方加载插件，因为 Scenes 框架本身不含任何可视化，也不含任何数据源——这些东西也必须从运行时加载，我指的是执行它们所需的实际前端代码得被加载进来。所以如果我们有办法在一个可嵌入第三方应用的独立运行时里做到这一点，就能开启那个场景。

**Nicole：关于 Grafana 仪表盘原生支持 Scenes，有路线图吗？**

**Torkel：** 有。核心仪表盘体验是我们的首要目标，优先级高于支撑插件场景。在一个功能开关后面，你可以用 Scenes 框架加载普通仪表盘，并获得一些性能收益，但它还不完整：编辑模式没做完，也缺 annotations 与 ad-hoc 查询这类功能。所以我们正在让 Scenes 框架与现有仪表盘功能对齐，也就是能打开现有仪表盘、100% 兼容、行为一致。这需要一些时间。

等这件事做完，我们就能探索加入一些现有仪表盘架构没能支持、或做起来极其困难的新特性，比如条件面板，以及更好的下钻支持。

> 💡 **译注**：Torkel 这段话里藏着一条容易被忽略的工程原则：**先做「运行时替换」，再做「新特性」**。
>
> 理由是：把仪表盘运行时换成 Scenes，是纯粹的**内部重构**，用户不该察觉任何变化——这给了团队一个非常硬的验收标准（100% 兼容、行为一致）。反过来，如果同时上「新运行时 + 条件面板 + 下钻」，「某个仪表盘显示不对」这件事就变成了两难排查的问题：是新运行时的 bug，还是新特性本身的设计问题？
>
> 也正因如此，条件面板（conditional panels）在原文里被反复提到却一直没落地。对普通仪表盘，添加「条件显示」这个能力看似很小，但现有架构是围绕「静态 JSON 模型 → 一次性渲染」建立的：
>
> | 需求 | 静态 JSON 模型下的处境 |
> |------|----------------------|
> | 面板根据查询结果决定显不显示 | 渲染时不知道结果，没有回写模型的通道 |
> | 面板上放按钮 / 下钻 | 面板是叶子节点，没有可挂载交互的位置 |
> | 标签页、多视图切换 | 模型里没有「容器」这层概念 |
>
> Scenes 的解法是把仪表盘从「一份被渲染的文档」变成「一棵持续运行的状态树」，容器、按钮、条件显示都只是树上的节点或节点上的逻辑。这也是为什么它「既是状态系统，也是组件系统」——两件事在同一个模型里表达，才能让动态行为与声明式定义共存。文中那句「99% 声明式」正是指这个平衡：常规布局仍然只是写模型，需要动态时再挂一小段程序化逻辑。

**Nicole：开发者今天怎么开始用 Scenes？**

**Torkel：** 看 [GitHub 仓库](https://github.com/grafana/scenes)和[文档](https://grafana.github.io/scenes/?pg=blog&plcmt=body-txt)。我认为[项目仓库](https://github.com/grafana/scenes)里有一个演示应用，覆盖了 Scenes 的不同功能。但最简单的方式是用 [create-plugin](https://github.com/grafana/plugin-tools/blob/main/packages/create-plugin/README.md) 工具，从 Scenes 应用起步插件模板开始，或者用 [Scenes app 插件示例](https://github.com/grafana/grafana-plugin-examples/tree/main/examples/app-with-scenes)。

下面这幅图概括了 Scenes 应用的结构：它不是一个「页面」，而是一棵由你声明、在 Grafana 运行时里持续运行的状态树。

```
  ┌──────────────────────── Grafana 运行时 ────────────────────────┐
  │                                                                │
  │   你的 app 插件                                                 │
  │   ┌──────────────────────────────────────────────────────┐    │
  │   │  root scene（声明式定义）                             │    │
  │   │                                                      │    │
  │   │   ├── 时间范围（time range）                          │    │
  │   │   ├── 模板变量（variables）                           │    │
  │   │   ├── 标签页 tab-1                                   │    │
  │   │   │     ├── 面板 A  ← 从普通仪表盘复制的 panel JSON   │    │
  │   │   │     └── 面板 B  ← 可挂按钮 / 条件显示             │    │
  │   │   └── 标签页 tab-2                                   │    │
  │   │         └── 下钻页面                                 │    │
  │   └──────────────────────────────────────────────────────┘    │
  │                          ▲                                     │
  │                          │ 程序化逻辑（那 1%）                │
  │                          │ 按用户操作改状态、条件渲染          │
  │                                                                │
  │   数据源 / 可视化实现由运行时加载（Scenes 本身不提供）          │
  └────────────────────────────────────────────────────────────────┘

  普通仪表盘：静态 JSON ──▶ 一次性渲染       （改不动，没有交互挂载点）
  Scenes 应用：声明模型 ──▶ 持续运行的状态树  （可读写、可响应）
```

*Grafana Scenes 目前处于公开预览阶段，可用于* *[Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=in-text)**,* *[Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text)**, 以及* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)* *（Free、Pro、Advanced）。想在我们永久免费的 Grafana Cloud 层级里试用 Grafana Scenes，* *[请在此注册！](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)*

*想了解更多 Scenes 的内容，请观看* *[GrafanaCON 2023 的这场点播会议](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=blog&plcmt=body-txt)**。想了解更多整个 Grafana LGTM 技术栈（**[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)* *做日志,* *[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)* *做可视化,* *[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)* *做追踪,* *[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)* *做指标），请看* *[这场网络研讨会](https://grafana.com/go/webinar/scaling-your-observability-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)**。*

---

## 总结

**关键结论**

- 随着 Grafana 10——我们这个数据可视化平台的最新大版本——的发布，我们想探索一些赋能开发者社区的新方式
- 当前的目标是用 Scenes 框架替换现有的仪表盘运行时，然后再看看如何启用 Scenes 框架提供的这些新布局与新特性
- 等这件事做完，我们就能探索加入一些现有仪表盘架构没能支持、或做起来极其困难的新特性，比如条件面板，以及更好的下钻支持

*（本段由正文结构与核心要点自动整理。）*
