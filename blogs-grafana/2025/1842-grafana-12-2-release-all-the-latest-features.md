# Grafana 12.2 发布：LLM 驱动的 SQL expressions、canvas 与 table 可视化更新、简化报表等

> 原文标题：Grafana 12.2 release: LLM-powered SQL expressions, updates to canvas and table visualizations, simplified reporting, and more
> 原文链接：https://grafana.com/blog/grafana-12-2-release-all-the-latest-features/
> 发布日期：2025-09-25

---

## 核心要点

- 现在，随着 Grafana 12.2 的发布，这个重构后的 table 可视化已经 GA，并包含社区强烈要求的新功能，帮助你更灵活地构建和格式化可视化
- Grafana 12.2 已经到来，带来了一批新功能，帮助你与团队比以往更快地从数据走向决策
- [Grafana 12.2：立即下载！
- 如果你想探索 12.2 的全部更新，请参阅 changelog 或我们的 What's New 文档，也别忘了看下面的 TL;DR 视频

## 导读

Grafana 12.2 已经到来，带来了一批新功能，帮助你与团队比以往更快地从数据走向决策。（全文分 8 个小节展开。）

---

[Grafana 12.2：立即下载！](https://grafana.com/grafana/download/12.2.0/?pg=blog&plcmt=body-txt)

下面只是本次 Grafana 发布中的一部分亮点。如果你想探索 12.2 的**全部**更新，请参阅 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v12-2/?pg=blog&plcmt=body-txt)，也别忘了看下面的 TL;DR 视频。

## 可视化、过滤与从数据中获取价值的新方式

Grafana 12.2 中很多数据可视化方面的更新，都是对今年早些时候推出的功能的扩展与增强——增加了新能力、更顺畅的工作流和更深的集成。从 LLM 驱动的 SQL expressions 到重构后的 table 可视化，下面是几种从数据中挖掘洞察的强大新方式。

### SQL expressions：更直观、由 LLM 驱动的体验

*在所有版本的 Grafana 中均为 public preview*

SQL expressions [在 Grafana 12 中以 private preview 形式推出](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=grafana-12-2-release-all-the-latest-features&plcmt=in-text#join-and-transform-data-from-multiple-sources)，让你可以用熟悉的 SQL 语法，轻松 join 和 transform 来自任意数据源的数据。比如你可以从 Salesforce 取出原始数据，join 到 MongoDB 的数据上，再按你想要的方式 group 或格式化。

现在，SQL expressions 正式进入 **public preview**，我们也从几个方面改进了整体体验。亮点包括：

- 将 **Grafana LLM app plugin** 直接集成进编辑器，让你可以用自然语言生成 SQL 查询，并即时获得对现有查询的解释。
- 更直观的编辑器，支持结构良好的格式化、快速复制、方便展开，以及一键立即运行查询的快捷键。
- 支持列/字段自动补全，可以通过 `sqlExpressionsColumnAutoComplete` feature toggle 启用（目前为实验性）。

想更深入了解 SQL expressions，请参阅我们的[技术文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/sql-expressions/?pg=blog&plcmt=body-txt)。

### table 可视化的高级格式化

*在所有版本的 Grafana 中 GA*

今年早些时候，我们[重构了 table 可视化](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=grafana-12-2-release-all-the-latest-features&plcmt=in-text#table-panels-faster-and-more-r)以使用 react-data-grid 库，带来了显著的性能提升。现在，随着 Grafana 12.2 的发布，这个重构后的 table 可视化已经 GA，[并包含社区强烈要求的新功能](https://grafana.com/whats-new/2025-09-05-new-table-visualization-is-generally-available/?pg=grafana-12-2-release-all-the-latest-features&plcmt=in-text)，帮助你更灵活地构建和格式化可视化。

table 可视化的更新包括：

- **新的 cell 类型**：新的 **Pill cell** 类型会把逗号分隔字符串中的每一项显示为一个彩色块；而 **Markdown + HTML** **cell** 类型可以显示按 GitHub-Flavored Markdown 规范渲染的富文本 Markdown 或 HTML 内容。
- **表头文字换行**：可以在 table 层级（而不只是 cell 层级）对表头文字做换行。
- **冻结列**：从表格左侧开始冻结列（想冻几列都行！）。
- **定义最大行高**：当你对一个或多个列应用文字换行时，可以设置最大行高。
- **从字段渲染 tooltip**：可以用表格中的任意字段作为 tooltip 内容的来源。

此外，table 可视化现在有了**更新后的 footer**（那个显示字段的计算与 reducer 函数结果的元素），并允许你**同时应用多个计算或 reducer**。

想了解更多 table 可视化的内容，请访问我们的[文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt)。

### canvas 可视化的用户体验改进

这个月，围绕 [canvas 可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt) 我们有一些令人兴奋的更新——这是一种可扩展的可视化类型，允许你在非结构化的静态与动态布局中任意添加和排列元素。

**更灵活的平移与缩放体验**

*在所有版本的 Grafana 中均为 public preview*

canvas 可视化编辑器现在提供了一套完全[重新设计的平移与缩放体验](https://grafana.com/whats-new/2025-07-31-canvas-pan-and-zoom-improvements/?pg=blog&plcmt=body-txt)，让你可以把元素放到任何位置——甚至超出面板边缘——而不会破坏连线或布局。背景图保持一致，连线锚点会随元素旋转，还有一个可选的 **Zoom to content** 开关可以自动把 canvas 内容适配到任意视口。

得益于一个透明的根容器，约束关系依然完好，确保布局行为在平移与缩放操作中保持可靠。

想试用这个功能，请启用 `canvasPanelPanZoom` feature toggle。

**对连线与 tooltip 的更多控制**

*在所有版本的 Grafana 中 GA*

你现在可以[控制 canvas 元素之间连线的方向](https://grafana.com/whats-new/2025-08-21-dynamic-connection-direction-in-canvas-visualizations/?pg=blog&plcmt=body-txt)——这个功能在可视化实时数据流、系统状态或状态迁移时特别有用，因为这类场景里方向性会随指标变化。

要控制方向，你把方向映射到某个具体的字段值。正值让连线箭头朝前画，负值让它反向画，值为零则完全去掉方向箭头。你也可以直接指定一个固定的方向值。

此外，你现在可以通过 **Tooltip mode** 设置在 canvas 可视化里[选择启用或禁用 tooltip](https://grafana.com/whats-new/2025-07-30-disable-tooltips-in-canvas-visualizations/?pg=blog&plcmt=body-txt)——也就是鼠标悬停在数据点上时出现的信息浮层。你还可以用 **Disable for one-click elements** 选项，选择性地在启用了单击功能的元素上隐藏 tooltip。这样能避免 tooltip 干扰单击交互，同时在其他元素上照常保留。

你可以在我们的[文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)中进一步了解 canvas 可视化。

### 增强的 ad hoc filter 支持

*在所有版本的 Grafana 中 GA*

在 Grafana 中，[ad hoc filter](https://grafana.com/docs/grafana/latest/dashboards/variables/add-template-variables/?pg=blog&plcmt=body-txt/#add-ad-hoc-filters) 属于最复杂也最灵活的 [variable](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt) 选项之一。它会为数据源查询返回的所有维度自动生成 key-value 对形式的变量。这免去了「为每个想过滤的维度单独建一个变量」的麻烦，让你能在整个 dashboard 范围内应用过滤。

传统上，ad hoc filter 在 SQL 数据源上无法可靠实现。现在，随着 Grafana 12.2 发布，你可以先用一个 SQL 数据源的初始 panel 查出一个数据集，然后在这个数据集之上搭建 dashboard 的其余部分，并用 ad hoc filter 来细化和下钻数据。

这由两项关键增强实现：

- **dashboard 数据源支持**：你现在可以在使用 **-- Dashboard --** 数据源的 dashboard 中定义 ad hoc filter。
- **可以从条形图 tooltip 设置过滤**：以前只能在 table 可视化上设置 ad hoc filter 的值，现在你也可以从条形图里这么做。

[这些更新](https://grafana.com/whats-new/2025-09-05-enhanced-ad-hoc-filter-support/?pg=blog&plcmt=body-txt)一起解锁了一套灵活的工作流：由一个 source panel 定义数据集，然后用 ad hoc filter 轻松探索与细化。

想进一步了解 ad hoc filter，请访问我们的[文档](https://grafana.com/docs/grafana/latest/dashboards/variables/add-template-variables/?pg=blog&plcmt=body-txt/#add-ad-hoc-filters)。

### 保存、复用与共享查询

*在 Grafana Enterprise 与 Grafana Cloud 中为 public preview*

为数据源写查询的时候，何必每次都重造轮子？

现在你可以[在 Grafana dashboard 与 Explore 里保存、复用和共享查询](https://grafana.com/whats-new/2025-09-05-save--reuse--and-share-queries-in-dashboards-and-explore/?pg=blog&plcmt=body-txt)了。这帮助组织内的人在不写自己的查询、也不懂查询语言的情况下构建 dashboard 或在 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 中找到洞察。它也能避免多个用户为同一个数据源反复构建同样的查询。

在新的 **Saved queries** 抽屉里，你可以：

- 按数据源名称、查询内容、标题或描述搜索查询。
- 按字母顺序或创建日期对查询排序。
- 按数据源名称、作者名和 tag 过滤（tag 过滤器使用 OR 运算符，其他使用 AND 运算符）。
- 把查询设为收藏。
- ……以及更多。

请参阅我们的[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/?pg=blog&plcmt=body-txt/#saved-queries)了解更多。

## 无需查询的数据洞察：Grafana Drilldown 更新

我们这套 [Grafana Drilldown 应用](https://grafana.com/blog/2025/02/20/grafana-drilldown-apps-the-improved-queryless-experience-formerly-known-as-the-explore-apps/?pg=blog&plcmt=body-txt) 的设计目标，是帮你在**不写复杂查询**的前提下快速从可观测性数据里找到洞察。我们也一直在不断加入新功能与增强，让 Drilldown 体验更强大。

### 在 Logs Drilldown 中过滤与分析 JSON 日志数据

*在所有版本的 Grafana 中 GA*

Logs Drilldown 里的 [JSON log line viewer](https://grafana.com/whats-new/2025-09-03-json-log-line-viewer-in-logs-drilldown-is-now-generally-available/?pg=blog&plcmt=body-txt) 大幅简化了你调试与分析 JSON 日志数据的方式。

它以结构化、可折叠的视图展示数据，让你能聚焦到特定的日志行，或 JSON 日志中的特定字段与值。这意味着你可以一次点击就过滤出特定信息，并通过包含或排除特定字段与值，让相关的可视化更贴题、更聚焦。

请查看我们的[文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/viewing-json-logs/?pg=blog&plcmt=body-txt)了解更多。

### 用 Metrics Drilldown 简化告警创建

*在所有版本的 Grafana 中 GA*

创建有效的告警规则，通常要求你事先就知道该写什么查询。但有时候你需要先探索数据，才能理解指标的行为、发现模式，并对自己这套监控思路建立信心。

现在，[你可以用 Metrics Drilldown](https://grafana.com/whats-new/2025-08-06-grafana-metrics-drilldown-entry-point-from-alerting-rule/?pg=blog&plcmt=body-txt) 把可视化的数据探索直接带进告警创建流程，只需几次简单点击就能找到相关指标。你可以可视化指标在各 label 上的分布，当你找到那个完美的可视化时，一键跳到 Explore 里拿到底层查询，用到你的告警规则里。

你可以在我们的[文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt)中进一步了解 Metrics Drilldown。

## 简化的一页式报表

*在 Grafana Enterprise 与 Grafana Cloud 中为 public preview*

在 Grafana 中，报表功能允许你从任意 dashboard 发送自动化的定时邮件，方便与利益相关方共享洞察与数据。现在，我们[重新设计了这个功能](https://grafana.com/whats-new/2025-06-24-new-and-improved-reporting/?pg=blog&plcmt=body-txt)，让报表创建过程更快、更直观。

关键更新包括：

- 在保持 dashboard 上下文的同时从 dashboard 创建报表
- 方便地访问组织级报表设置

在这次更新中，我们还移除了报表向导，替换成一个单页表单。这个页面有几个可展开/折叠的区域，让你在一页之内轻松访问所有报表选项。

重新设计后的报表功能位于 `newShareReportDrawer` [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/feature-toggles/?pg=grafana-12-2-release-all-the-latest-features&plcmt=in-text) 之下，**默认启用**。你可以在我们的[文档](https://grafana.com/docs/grafana/next/dashboards/create-reports/?pg=blog&plcmt=body-txt)中了解更多关于创建与管理报表的内容。

## 扩展 Grafana：数据源有什么新东西

我们相信，无论数据在哪里，你都应该能查询并可视化它。因此我们一直在扩展和增强 Grafana 数据源阵容。

下面是最新更新。

### 可视化 Jenkins 数据

*在 Grafana Enterprise 与 Grafana Cloud 中为 public preview*

像 [Jenkins](https://www.jenkins.io/) 这样的持续集成工具在软件开发生命周期中扮演关键角色，它们也承载着大量信息（比如 [DORA 指标](https://grafana.com/blog/2024/03/26/ci/cd-observability-extracting-dora-metrics-from-a-cd-pipeline/?pg=grafana-12-2-release-all-the-latest-features&plcmt=in-text)），能帮助你提升团队软件交付流程的有效性。借助新的 [Jenkins Enterprise 数据源](https://grafana.com/grafana/plugins/grafana-jenkins-datasource/?pg=blog&plcmt=body-txt)，你可以把这些信息与应用及基础设施的健康状况放在一起可视化。

这个数据源包含两个内置 dashboard，帮你快速上手可视化 Jenkins 数据：

- **Jenkins Overview dashboard**：提供 Jenkins 实例的概览，包括所有项目、节点、executor 状态与构建队列。
- **Jenkins DORA Metrics dashboard**：提供用于评估软件开发团队表现的四个关键指标：部署频率、变更前置时间、变更失败率、以及服务恢复时间。

想了解更多 Jenkins Enterprise 数据源的内容，请查看我们的[文档](https://grafana.com/docs/plugins/grafana-jenkins-datasource/latest/?pg=grafana-12-2-release-all-the-latest-features&plcmt=in-text)。

### Infinity 数据源的 action 认证

*在所有版本的 Grafana 中为 public preview*

[可视化 action](https://grafana.com/whats-new/2025-09-03-actions-authentication-with-the-infinity-data-source/?pg=blog&plcmt=body-txt) 现在通过与 [Infinity 数据源](https://grafana.com/grafana/plugins/yesoreyeram-infinity-datasource/?pg=grafana-12-2-release-all-the-latest-features&plcmt=in-text) 集成，**支持需要认证的 HTTP 请求**。这让你可以复用预先配置好的 Infinity 数据源连接，执行那些需要认证的 action。

想试用这个功能，请启用 `vizActionsAuth` feature toggle。注意 Viewer 角色的用户看不到也无法执行 action。你也可以访问我们的[文档](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/?pg=blog&plcmt=body-txt)进一步了解 Infinity 数据源。

---

下图把 12.2 这批更新按「你操作的层次」归一下类，可以看出它们分布在可视化、数据接入、探索与运维四个面上：

```
┌──────────────────────────────────────────────────────────────────┐
│                      Grafana 12.2 更新地图                        │
└──────────────────────────────────────────────────────────────────┘

  ① 可视化层（你看到的东西）
  ┌────────────────────────────────────────────────────────────────┐
  │ table：Pill / Markdown+HTML cell、冻结列、最大行高、多 reducer  │
  │ canvas：平移缩放重构、连线方向映射、tooltip 开关                │
  └────────────────────────────────────────────────────────────────┘

  ② 数据变换层（你怎么算出结果）
  ┌────────────────────────────────────────────────────────────────┐
  │ SQL expressions（public preview）                              │
  │   任意数据源 → SQL join/transform → 输出                        │
  │        └─ 内置 Grafana LLM app plugin：自然语言 → SQL          │
  │ ad hoc filter：SQL 数据源可用 + 支持 -- Dashboard -- 数据源     │
  └────────────────────────────────────────────────────────────────┘

  ③ 数据接入层（数据从哪来）
  ┌────────────────────────────────────────────────────────────────┐
  │ Jenkins Enterprise 数据源（内置 Overview / DORA Metrics 面板）  │
  │ Infinity 数据源 → 让可视化 action 支持带认证的 HTTP 请求        │
  └────────────────────────────────────────────────────────────────┘

  ④ 探索与协作层（怎么用起来）
  ┌────────────────────────────────────────────────────────────────┐
  │ Logs Drilldown：JSON log line viewer（结构化、可折叠）          │
  │ Metrics Drilldown：从告警创建入口进入可视化探索                 │
  │ Saved queries：跨 dashboard / Explore 保存、复用、共享查询      │
  │ Reporting：一页式表单取代报表向导                               │
  └────────────────────────────────────────────────────────────────┘

  横切关注点：feature toggle 控制新功能开关
    canvasPanelPanZoom / sqlExpressionsColumnAutoComplete
    vizActionsAuth   / newShareReportDrawer（默认开）
```

**注意**：这些功能的状态分三档——**public preview**（SQL expressions、canvas 平移缩放、报表、Jenkins、Infinity 认证）、**GA**（table 重构、ad hoc filter、Drilldown 的两项）、以及**实验性**（列自动补全）。上线前要按档位判断风险。

## 进一步了解 Grafana

想获得 Grafana 全部新功能的详细清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v12-2/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你对新功能的使用体验、讨论最佳实践、探索把这些更新集成进你工作流的创造性方式。你的洞察与用例对丰富 Grafana 生态极其宝贵。

## 升级到 Grafana 12.2

今天就[下载 Grafana 12.2](https://grafana.com/grafana/download/12.2.0?pg=blog&plcmt=body-txt)，或注册 Grafana Cloud 来体验所有最新功能——它提供了一个真正有用的永久免费套餐，以及适配各种用例的方案。现在就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt) 也为想从早前版本升级的用户提供了分步说明，确保平滑过渡。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-12-2-release-all-the-latest-features&plcmt=in-text) 致以最诚挚的感谢！

你们的贡献——从 pull request 到宝贵的反馈——对持续改进 Grafana 至关重要。而你们的热情与投入，正是激励我们 Grafana Labs 不断创新、提升 Grafana 平台的动力。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

> 💡 **译注**：**这批更新里最值得单独理解的是 SQL expressions —— 因为它改变了 Grafana 的一个根本假设：数据必须先落到某个"数据源"里，才能在同一个 panel 里被一起查询**。**以前的做法是**：**你想把 Salesforce 的数据和 MongoDB 的数据放在一起看，要么在外部做 ETL 写进同一个库，要么得用 Grafana 的 join transform（而那是基于"已经分两次查回来的结果集"在内存里做合并，受限于每个数据源各自返回的结构）**。**SQL expressions 的做法是**：**把查询结果当成"表"，然后允许你用 SQL 对这些表做 join / group / 格式化**。**这听起来像个小改进，但它把"跨源关联"从"ETL 工程"降级成了"写一句 SQL"**。**而 LLM 集成（自然语言 → SQL）在这里不是噱头，它解决的是一个真实门槛**：**知道要 join 什么、但记不住/不想写 SQL 语法的人，现在可以描述意图**。**这是 Grafana 里 LLM 最合适的落点之一——把结构化查询语言的语法门槛消掉，而不是让它去编造数据**。**不过要留意 public preview 的性质**：**SQL expressions 的语法子集、性能特征、以及各数据源的兼容程度都还在演进**，**在生产 dashboard 里大量依赖之前，建议先确认它支持的 SQL 方言范围**。

> 💡 **译注**：**table 可视化里那两个新 cell 类型（Pill 与 Markdown + HTML）看起来是"外观选项"，但它们各自解决了一类真实的数据表达问题**。**先说 Pill cell**：**它把逗号分隔字符串里的每一项显示成一个彩色块**。**这个能力的存在本身说明了一个常见的数据形态**：**很多系统把"多个值"塞进一个字符串字段里存**（比如 `tags="prod,critical,db"`、`roles="admin,editor"`）。**在 table 里这种字段是一坨难读的文本**；**Pill 把它拆成视觉上可扫的标签块，让人一眼看出"这条记录有几个 tag、分别是什么"**。**它本质上是在可视化层面做了一次轻量的"解析与展开"**。**再说 Markdown + HTML cell**：**它让你可以在单元格里渲染富文本**——**链接、加粗、代码、甚至内嵌 HTML**。**这解决的是"table 只能显示纯文本"这个限制**，**典型用法是状态列渲染成带图标/颜色的标记、或者把某个 ID 渲染成可点击的链接**。**注意它用的是 GitHub-Flavored Markdown 规范**，**这意味着它支持的是一套有明确定义的子集，而不是"任意 HTML"**——**从安全角度看这是好事（避免 XSS 的主要风险面），但如果你需要复杂的 HTML 结构，可能还是会受限**。**顺带说，这两个能力加上"冻结列""多 reducer 同时生效""从字段渲染 tooltip"，都是在同一个方向上做加法：让 table 从"数据显示器"变成"轻量应用界面"**。

> 💡 **译注**：**canvas 那个「控制连线方向」的细节值得单独看，因为它的设计方式（把方向映射到字段值）本身就是个好例子**。**注意原文的说法**：**"正值让连线箭头朝前、负值反向、零则完全去掉箭头"，并且"你也可以直接指定一个固定的方向值"**。**为什么这个映射式设计很聪明**？**因为它没有引入一个新的"方向配置面板"，而是复用了 Grafana 已有的「值 → 视觉属性」映射机制**。**这带来两个好处**：**（1）它是动态的**——**方向可以随指标实时变化**（比如流量为正时箭头向前，反向同步时为负值箭头向后），**这就把"静态示意图"变成了"实时状态图"**。**（2）它和 Grafana 的其他能力天然组合**——**既然方向是个"值"，那它就能被阈值、单位、颜色映射等一整套机制处理**。**这个用例原文说得很准**：**"可视化实时数据流、系统状态或状态迁移，其中方向性会随指标变化"**。**具体想象一下**：**两个服务之间的数据同步，正常情况下 A→B；当主备切换发生时，变成 B→A**。**用固定箭头你画不出来；用值映射，箭头会自己转过去**。**而那个 tooltip 开关（特别是 `Disable for one-click elements`）暴露的是一个真实的设计冲突**：**tooltip 和单击交互会互相干扰**——**鼠标悬停时 tooltip 弹出、可能挡住元素，让人点不准**。**这个选项的思路不是"二选一"，而是"按元素逐个决定"**，**这是处理这类 UI 冲突时通常最实用的做法**。

> 💡 **译注**：**「ad hoc filter 现在能在 `-- Dashboard --` 数据源上用」这一条，理解它的前提是先搞清 `-- Dashboard --` 这个特殊数据源是什么**。**它的作用是：把一个 panel 的查询结果，当作另一个 panel 的数据源**。**也就是原文说的那个工作流**：**"一个 SQL 数据源的初始 panel 查出一个数据集，然后在这个数据集之上搭建 dashboard 的其余部分"**。**为什么这个组合有分量**？**因为它把「昂贵的查询」和「便宜的过滤」分开了**：**你的 SQL 查询（可能扫几百万行、跑好几秒）只在那个 source panel 里跑一次，结果缓存在 dashboard 层面；后面所有 panel 都是在**这份已经取回的结果集**上做过滤与下钻，成本极低**。**而 ad hoc filter 正好是这个模式的绝配**——**它天生就是"在已有结果集上按 key-value 过滤"的机制**，**而它之前最大的限制恰恰是"用在 SQL 数据源上不可靠"**（因为 SQL 数据源要求过滤条件能被翻译进 SQL WHERE，而自动生成的 ad hoc 条件未必能正确翻译）。**用 `-- Dashboard --` 数据源就绕开了这个问题：数据已经在内存里了，过滤是本地做的，不涉及 SQL 生成**。**这是一个很好的架构观察：当某个能力在"远程/声明式"场景下不可靠时，把它挪到"本地/命令式"场景下就可靠了**。**另外那条"可以从条形图 tooltip 设置过滤"也在做同一件事——降低"设置过滤"的摩擦**，**因为看到一根柱子异常时，你的下一个动作就是想"只看这个维度"，让这个动作能在原地完成，比让你滚到顶部去找变量下拉框要顺畅得多**。

> 💡 **译注**：**最后谈谈「Saved queries」，以及它所在的那个版本边界：public preview 且仅 Grafana Enterprise 与 Grafana Cloud**。**先说功能本身为什么有价值**：**它解决的是"查询知识的孤岛问题"**。**在真实组织里，一个数据源该查哪张表、哪些 label 是关键的、哪些过滤条件是必须的——这些知识往往只存在某个人的脑子里**。**结果就是**：**新人要么去问他，要么自己瞎试，要么（最常见）复制粘贴别人 dashboard 里的查询然后改坏**。**Saved queries 把这些查询变成一等对象：有名字、有描述、有 tag、可搜索、可收藏**。**于是"怎么写这个查询"从口口相传变成了可检索的组织资产**。**再看那个过滤语义的细节**——**"tag 过滤器使用 OR 运算符，其他使用 AND 运算符"**。**这个设计不是随意定的**：**tag 天然是多值的、可选的关系（"我要看和 prod 或 db 相关的"），所以 OR 合理**；**而数据源、作者、文本这些是"限定条件"，多个条件同时成立才符合直觉，所以 AND 合理**。**不过这是个需要用户记住的不一致点**，**实践中容易出错（以为两个 tag 是 AND）**。**最后那个版本边界值得警惕**：**Saved queries 只在 Enterprise 与 Cloud 里可用，不在 OSS 里**。**这意味着如果你的团队部分人用 OSS 自建、部分人用 Cloud，这个功能的可用性是割裂的**——**而"查询资产"这种东西，一旦不能共享，价值就掉了一大半**。**所以评估一个 Grafana 新功能时，"是不是 GA"之外还得看两件事：在哪些 edition 可用、在哪种部署形态可用**。

---

## 总结

**关键结论**

- 现在，随着 Grafana 12.2 的发布，这个重构后的 table 可视化已经 GA，并包含社区强烈要求的新功能，帮助你更灵活地构建和格式化可视化
- Grafana 12.2 已经到来，带来了一批新功能，帮助你与团队比以往更快地从数据走向决策
- [Grafana 12.2：立即下载！

**行文脉络**

- 可视化、过滤与从数据中获取价值的新方式
- 无需查询的数据洞察：Grafana Drilldown 更新
- 简化的一页式报表
- 扩展 Grafana：数据源有什么新东西
- 进一步了解 Grafana
- 加入 Grafana Labs 社区
- 升级到 Grafana 12.2
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
