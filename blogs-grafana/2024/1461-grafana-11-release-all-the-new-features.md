# Grafana 11 发布：最新的可视化、由 Scenes 驱动的仪表盘、简化的访问控制，以及更多

> 原文标题：Grafana 11 release: The latest in visualizations, Scenes-powered dashboards, simple access controls, and more
> 原文链接：https://grafana.com/blog/grafana-11-release-all-the-new-features/
> 发布日期：2024-04-10

---


## 核心要点

- 例如，一个包含约 200 个 panel 的复杂 SLO 仪表盘，从耗时 7 分多钟降到只需 11 秒
- 000 万用户的 Grafana 社区
- 自从我们在 Grafana 9.x 引入 Canvas panel 以来，它的人气一路走高 —— 功能也在增长
- Grafana 11 新增了一项能力：在 table 可视化里使用 Colored background 单元格类型，为整行表格加颜色
- 在 GrafanaCON 2024 的开场主题演讲上，阿姆斯特丹的与会者抢先看到了 Grafana 11 里的一些最新功能 —— 它现在已进入预览阶段

## 导读

*更新：Grafana 11 现已正式可用！下方的下载链接已改为指向 Grafana 的最新版本。*（全文分 4 个小节展开。）

---

在 [GrafanaCON 2024 的开场主题演讲](https://grafana.com/blog/2024/04/09/grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs/?pg=grafana-11-release-all-the-new-features&plcmt=in-text)上，阿姆斯特丹的与会者抢先看到了 Grafana 11 里的一些最新功能 —— 它现在已进入预览阶段。

[Grafana：立即下载！](https://grafana.com/grafana/download/11.0.0?pg=blog&plcmt=body-txt-btn)

没能抢到这场售罄活动门票的同学别担心 —— 我们汇总了可视化方面的所有最新更新，让你在 Grafana 里创建漂亮仪表盘比以往任何时候都更容易。我们还引入了新的创新，帮助简化在规模化场景下的运行、管理与利用 Grafana 的能力。

你可以今天就[升级你的实例](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=body-txt)或[下载 Grafana 11-preview](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt) 来体验所有新功能。这个最新版本是预览版，你可以开始试用和把玩这些更新，但我们还不建议把它部署到生产环境。我们会持续做内部测试直到 5 月 14 日，届时 Grafana 11 将正式可用。

等不及要开始了？注册 Grafana Cloud —— 我们完全托管的可观测性平台，包含所有这些 Grafana 功能以及更多。我们提供慷慨的免费套餐，以及适配各种场景的方案。[今天就获取你的免费账号！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

## 更轻松地监控与排查数据

无论你是在监控太空中的火箭，还是在监控[孩子多久打扫一次房间](https://grafana.com/blog/2024/04/01/how-to-monitor-your-kids-chores-an-introduction-to-grafana-powered-parenting/?pg=grafana-11-release-all-the-new-features&plcmt=in-text)（两者难度相当），你都有了比以往更多的选项来探索、可视化数据并对其告警 —— 无论数据在哪里。

### 不写查询也能探索 Prometheus 指标

> **更新：** 截至 2025 年 2 月 20 日，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

我们知道用户有时觉得写 PromQL 很难。那如果能在 Prometheus 里查询和排查问题，而*不用*写 PromQL 呢？向 Explore Metrics 问个好吧 —— 这是 Grafana 11 里探索和钻取 Prometheus 指标的全新无查询（queryless）体验。

有了 Explore Metrics，你可以找到或选一个指标名，然后立刻看到合适的可视化 —— 不管你的指标是 gauge、counter 还是 histogram。你可以查看按各个 label 拆解的指标，从而轻易发现按 namespace、cluster 或任何其他属性呈现的异常。这是缩小延迟、错误或其他问题来源的高效方式 —— 而且全程都是点选操作。

想了解更多，请阅读我们的 [Explore Metrics 文档](https://grafana.com/docs/grafana/latest/explore/explore-metrics/?pg=blog&plcmt=body-txt)。

### 用 Canvas panel 做自定义可视化

自从我们在 Grafana 9.x 引入 Canvas panel 以来，它的人气一路走高 —— 功能也在增长。除了引入[平移与缩放](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-3/?pg=grafana-11-release-all-the-new-features&plcmt=in-text#canvas-visualization-supports-pan-and-zoom)以及[添加交互式按钮](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-2/?pg=blog&plcmt=body-txt#create-interactive-buttons-in-canvas-visualizations)的能力，我们很高兴为 Canvas panel 引入以下增强。

**流程图功能：** 这些改进在社区里呼声很高，包括新增：

- 常用元素：cloud、parallelogram 与 triangle。
- 中点控制，让连接线不再必须是一条直线。
- 更多连接线样式，包括虚线，以及圆角半径与方向控制。
- 连接线的水平与垂直吸附（snapping）。
- 元素的圆角样式。
- 在画布中旋转元素的能力。

**通用数据链接（data link）支持：** 我们更新了 data link，现在你几乎可以把它加到 Canvas panel 里任何与数据绑定的元素或元素属性上。以前你只能把 data link 加到文本元素或使用 `TextConfig` 对象的元素上，这次更新移除了这个限制。

**无限平移：** 有了这个新的编辑器选项，你现在可以查看并浏览非常大的画布。该选项在 **Pan and zoom** 开关启用时显示。想试一试，你需要开启 `canvasPanelPanZoom` feature toggle。

想进一步了解所有这些功能，请查看我们的 [Canvas panel 文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)。

### 给表格整行上色

Grafana 11 新增了一项能力：在 table 可视化里使用 Colored background 单元格类型，为整行表格加颜色。当你把表格里的字段配置为使用这种单元格类型时，就会出现一个把该单元格颜色应用到整行的选项。

这个功能在多种场景下都有用，包括把状态字段映射为颜色（例如 `info`、`debug`、`warning`），以及让整行基于阈值着色。这是我们让表格格式化更顺畅的方式之一，也让你能用 table 可视化快速扫读数据。

想了解更多，请参考 [table 可视化文档](https://grafana.com/docs/grafana/v11.0/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt#color-background-gradient-or-solid)。

### 更快的 AI 生成标题与描述

不用再纠结怎么写一个标题来概括你塞进仪表盘的所有数据了。Grafana 11 能帮你 —— 得益于一个新的 AI 工具，它会自动总结你 panel 与仪表盘里的信息，为你的仪表盘生成详细的标题与描述。

想试这个功能，你需要启用并配置 [Grafana 的 LLM app 插件](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/configure/llm-plugin/?pg=blog&plcmt=body-txt)。启用之后，在 panel 与仪表盘的 **Title** 和 **Description** 字段旁，或在你点击 **Save** 按钮时，就会看到 ✨**Auto generate** 选项。

### 用「Keep last state」排查告警

我们很高兴（重新）为 Grafana 托管的告警规则引入 **Keep last state** 功能。

这是 legacy alerting 时代很受欢迎的功能，在查询响应或数据源不稳定时帮助维持和管理告警。现在，当某条告警规则产生 `No Data` 或 `Error` 结果时，你可以选择保留该规则最后一次评估的状态。编辑规则时，只需为 no data 或 error 处理选择 **Keep last state** 选项即可。

关于告警规则状态与健康度的更多信息，请参考 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/state-and-health/?pg=blog&plcmt=body-txt)。

### 改进的告警规则详情总览

告警规则详情视图在 Grafana 11 里焕然一新！有用的元数据现在出现在详情视图顶部。namespace 与 group 信息显示在面包屑导航里，该导航也是可交互的，可用于按 namespace 或 group 过滤规则。其余告警详情内容被拆进几个 tab：

- **Query and conditions：** 查看告警规则所用查询的细节，包括表达式以及表达式流水线每一步的中间值。
- **Instances：** 对于多维告警规则，探索每个告警实例、它的状态、label 以及各种其他元数据。
- **History：** 探索该告警规则记录下来的历史。
- **Details：** 利用告警规则元数据进行调试或审计，并查看告警规则注解。

%3Aquality(90)%2F&w=3840&q=75)
> ### 从 legacy alerting 迁移到 Grafana Alerting
>
> 我们[此前宣布](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/legacy-alerting-deprecation?pg=grafana-11-release-all-the-new-features&plcmt=in-text)在 Grafana 9 中弃用 legacy alerting。legacy alerting 将从 Grafana 11 起正式从 Grafana 代码库中移除，Grafana 11 将于 5 月 14 日正式可用。请在 Grafana 10.4 及之前的任意版本中[升级](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/?pg=blog&plcmt=body-txt)到新的 Grafana Alerting，以确保告警系统不中断。更多信息请参考我们的 [legacy alerting 博客文章](https://grafana.com/blog/2024/04/04/legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting/?pg=grafana-11-release-all-the-new-features&plcmt=in-text)、[legacy alerting 弃用](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/legacy-alerting-deprecation/?pg=blog&plcmt=body-txt)文档，并了解如何[升级到 Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/?pg=blog&plcmt=body-txt#upgrade-alerting)。

## 更轻松地大规模管理

过去一年里，我们把重心放在那些规模化运维 Grafana 的平台可观测性团队身上 —— 无论规模是几十个、几百个还是几千个团队在用 Grafana 观测他们的软件与基础设施。为他们着想，我们优先改进了访问与授权，以及报表能力。

### 用子文件夹组织 Grafana 仪表盘

仪表盘放进文件夹里，而现在……文件夹也能放进文件夹里了！这听起来像个小改动，但影响很大。

有些人想要子文件夹是为了更整洁。仪表盘的失控增长很容易变得难以收拾，建立嵌套层级的文件夹有助于解决这个问题。

另一些人想要子文件夹是为了构造多层权限，让不同团队在不同层级上拥有访问权，从而反映组织的层级结构。

不过，所有人都会受益于子文件夹给 Grafana 带来的这层额外的组织与秩序，尤其当组织从几十个仪表盘扩展到几千个时。

未来，我们计划加上归档与恢复之类的功能，好让你安全地清理不再使用的仪表盘；也会改进搜索，让你快速找到想要的仪表盘。

### Azure Monitor 数据源中基于用户的认证

有了这个新的实验性功能，现在可以限制用户在 [Azure Monitor 数据源](https://grafana.com/docs/grafana/latest/datasources/azure-monitor/?pg=blog&plcmt=body-txt)中对某些数据的访问了。

如果你使用 Azure Monitor，可以把用户的凭证连同查询一起转发，这样每个使用 Grafana 的人只能访问他们在 Azure 控制台里能看到的那部分 Azure Monitor 遥测数据。

想了解更多，请阅读我们的 [Azure Monitor 文档](https://grafana.com/docs/grafana/next/datasources/azure-monitor/?pg=blog&plcmt=body-txt#configure-current-user-authentication)。

%3Aquality(90)%2F&w=3840&q=75)

### PDF 导出改进

受够了等 PDF 生成或报表发送？我们一直在对 Grafana 的仪表盘转 PDF 功能做大改，让更大、更复杂的仪表盘也能更快出结果。

结果就是：PDF 生成时间不再与仪表盘里的 panel 数量成正比。例如，一个包含约 200 个 panel 的复杂 SLO 仪表盘，从耗时 7 分多钟降到只需 11 秒。

这项更新（已进入公开预览）还修复了与「用变量重复的 panel 或行」渲染报表相关的所有坑，例如渲染折叠行里的重复 panel。

想试这项更新，请启用 `newPDFRendering` [feature toggle](https://grafana.com/docs/grafana/v11.0/setup-grafana/configure-grafana/feature-toggles/?pg=blog&plcmt=body-txt)。

## 更轻松地扩展 Grafana

如果你是那些扩展 Grafana 或为它贡献代码的人之一，谢谢你！我们感谢你参与这个如今已有 2,000 万用户的 Grafana 社区。为表感谢，我们一直在努力让通过插件以及更好的插件与 app 开发工具来扩展 Grafana 变得更容易。

### 由 Scenes 驱动的仪表盘

在 Grafana 10 里，Grafana 创始人 Torkel Ödegaard [宣布了 Scenes](https://grafana.com/blog/2023/08/03/new-in-grafana-10-grafana-scenes-for-building-dynamic-dashboarding-experiences/?pg=grafana-11-release-all-the-new-features&plcmt=in-text) —— 我们用于 Grafana 仪表盘的新前端框架。现在，构成一个仪表盘的一切 —— panel、变量、行、时间范围、transformations 与 sections —— 都是开发者可以嵌进自己 app 里的组件。

自那以后，我们一直在对仪表盘架构做大改，现在我们很自豪地宣布它已迁移到 Scenes 库。这次迁移给我们带来了更稳定、更动态、更灵活的 Scenes 驱动仪表盘。

要证据？这里是我们在 Grafana 11 中引入的两项改进：

- **编辑模式（Edit mode）：** 在仪表盘编辑过程中，想高效浏览所有可视化选项有时挺难。引入 Edit mode 后，我们想提供一种更简单的方式来发现和使用仪表盘编辑体验。
- **模板变量与时间选择器的固定定位：** 我们把时间选择器移进了仪表盘画布，现在它与模板变量一起，在你滚动仪表盘时会吸附在顶部。这历来是一个[呼声很高](https://github.com/grafana/grafana/issues/11166)的功能，我们很高兴终于为社区推出。

### 用 Saga Design System 构建更好的 app

我们最近[发布了 Saga Design System](https://grafana.com/blog/2023/11/07/saga-design-system-shaping-the-future-of-user-experiences-at-grafana-labs/?pg=grafana-11-release-all-the-new-features&plcmt=in-text) —— 一套设计元素、模式与指南，帮助为 Grafana Labs 的所有产品建立共同的视觉语言。它是面向 Grafanista 与社区的资源，提供预先建立的组件与原则，用来打造视觉上吸引人、易于使用的界面。

负责扩展和壮大这套设计系统的团队最近加入了 [organism 级模板](https://grafana.com/developers/saga/templates/overview/?pg=grafana-11-release-all-the-new-features&plcmt=in-text)，以加快更复杂页面的构建；加入了多种 pattern，确保 Grafana 体验在整个产品中一致且符合预期；以及 Figma 社区文件（[浅色主题](https://www.figma.com/community/file/1335283438027025375) 对比 [深色主题](https://www.figma.com/community/file/1335281252189110233/saga-ui-kit-dark-theme)），帮你在 Figma 里制作 Grafana 界面原型。请持续关注 Saga Design System 的成熟与扩展。

下图把 Grafana 11 的主要更新按「用 / 管 / 扩」三个方向归了一下类：

```
  ┌──────────────────────── Grafana 11（2024-05-14 GA）────────────────────────┐
  │                                                                           │
  │  ① 更轻松地监控与排查                                                       │
  │     ├─ Explore Metrics   不写 PromQL 也能钻取指标（gauge/counter/histogram）│
  │     ├─ Canvas panel      流程图元素 / 中点控制 / data link 通用化 / 无限平移  │
  │     ├─ Table             整行着色（Colored background cell type）            │
  │     ├─ AI 标题描述        LLM app 插件 + ✨Auto generate                     │
  │     ├─ Keep last state   No Data / Error 时保留上次状态                     │
  │     └─ 告警详情改版       Query / Instances / History / Details 四个 tab     │
  │                                                                           │
  │  ② 更轻松地大规模管理                                                       │
  │     ├─ 子文件夹           文件夹嵌套 → 更整齐 + 多层权限                     │
  │     ├─ Azure Monitor      按用户凭证限定数据可见范围（实验性）                │
  │     └─ PDF 导出           耗时不再随 panel 数线性增长（200 panel: 7min→11s） │
  │                                                                           │
  │  ③ 更轻松地扩展                                                             │
  │     ├─ Scenes 驱动        仪表盘架构迁移至 Scenes 库                         │
  │     └─ Saga Design System organism 模板 + Figma 套件                        │
  │                                                                           │
  └───────────────────────────────────────────────────────────────────────────┘

  迁移提醒：legacy alerting 在 11 里被移除
      10.4 及以下 ──升级──▶ Grafana Alerting ──再升级──▶ 11（安全）
      未升级 ─────────────────────────────────▶ 11（告警全部丢失）
```

三个方向对应三类读者：日常用 Grafana 的人、规模化运维平台的人、写插件和改源码的人。

> 💡 **译注**：几个要点。第一，**Scenes 迁移是这版的底层大动作**。Scenes 把仪表盘拆成可复用的组件（panel、变量、row、时间范围、transformation），所以这次才能顺手做出「时间选择器与变量吸附在顶部」这种以前很难做的效果 —— 那是布局架构变了，不是加了个 CSS。第二，**PDF 导出 7 分钟到 11 秒**这个数量级提升，关键在于不再「每渲染一个 panel 就截一次图」，而是渲染流程与 panel 数量解耦。第三，**Keep last state 是「回归」而非「新功能」**：legacy alerting 本来就有，Grafana Alerting 早期没带过来，所以原文写的是 (re)introduce。它解决的问题是数据源抖动时告警来回 flip-flop 刷屏。第四，**Azure Monitor 的用户级认证是实验性功能**，意味着配置项和 API 可能变；它把用户凭证透传给查询，所以每个用户在 Grafana 里看到的数据范围与其在 Azure 里的权限一致。第五，**Explore Metrics 与第 1460 篇的 Explore Logs 是同一批「无查询」应用**，都属于后来改名为 Drilldown 的那一族，它们生成的仍然是 PromQL/LogQL，只是不让你手写。

## 进一步了解 Grafana 11

要看 Grafana 11-preview 所有新功能的完整清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/v11.0/whatsnew/whats-new-in-v11-0/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/v11.0/whatsnew/whats-new-in-v11-0/?pg=blog&plcmt=body-txt)。

---

## 总结

**关键结论**

- 例如，一个包含约 200 个 panel 的复杂 SLO 仪表盘，从耗时 7 分多钟降到只需 11 秒
- 000 万用户的 Grafana 社区
- 自从我们在 Grafana 9.x 引入 Canvas panel 以来，它的人气一路走高 —— 功能也在增长

**行文脉络**

- 更轻松地监控与排查数据
- 更轻松地大规模管理
- 更轻松地扩展 Grafana
- 进一步了解 Grafana 11

*（本段由正文结构与核心要点自动整理。）*
