# Grafana 12 新特性：Dynamic Dashboards——更智能、更易编辑、可按团队定制

> 原文标题：New in Grafana 12: Dynamic dashboards that are smarter, easier to edit, and can be customized for teams
> 原文链接：https://grafana.com/blog/dynamic-dashboards-grafana-12/
> 发布日期：2025-05-08

---


## 核心要点

- ）事实上，在我们的第三届年度可观测性调研中，我们发现 Grafana 用户平均配置 16 个数据源，而员工超过 5000 人的公司平均要应付 24 个数据源
- 在 Grafana 11 中，我们把 dashboard 架构迁移到 Scenes 库，为用户提供了更稳定、更灵活的 Grafana dashboard 基础
- 随着 Grafana 12 在 GrafanaCON 2025 发布，我们很高兴展示团队在此基础上构建的东西
- 为帮你锁定真正想看的数据，我们在 Grafana 12 中引入了条件渲染（conditional rendering）
- Grafana 12 中的 Dynamic Dashboards 引入了 auto-grid 选项——一种灵活的布局方式，能适应不同屏幕尺寸与动态内容

## 导读

在 [Grafana 11](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=dynamic-dashboards-grafana-12&plcmt=in-text) 中，我们把 dashboard 架构迁移到 [Scenes 库](https://grafana.com/blog/2024/10/31/grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui/?pg=dynamic-dashboards-grafana-12&plcmt=in-text)，为用户提供了更稳定、更灵活的 Grafana dashboard 基础。过去一年里，我们一直在 App Platform 之上构建新的 dashboard schema 与新 API。（全文分 5 个小节展开。）

---

随着 [Grafana 12 在 GrafanaCON 2025 发布](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=dynamic-dashboards-grafana-12&plcmt=in-text)，我们很高兴展示团队在此基础上构建的东西：

- 一整套 observability as code 工具，帮你像管理组织中的其它代码库一样对 dashboard 做版本管理、校验与部署。想了解更多，请看我们最新的 [observability as code 博客](https://grafana.com/blog/2025/05/07/observability-as-code-grafana-12/?pg=dynamic-dashboards-grafana-12&plcmt=in-text)。
- 全新的 dynamic dashboards 体验，重点改善用户浏览、消费与编辑 dashboard 的方式。

“虽然我们已在软件工程团队内部记录了可视化规范，但扩展并维持 dashboard 的一致性仍是一个挑战，”Teletracking 生产力工程软件工程总监 Oren Lion 说，“新的 dynamic dashboards 特性让我们更接近‘最佳实践’式的自动布局，目标是降低噪音、增强内聚，并让做一致的选择变得轻松。”

在深入介绍用户如何通过新的 dynamic dashboarding 体验实现上述一切之前（该特性目前在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 中是实验性特性）——我们先退一步，看看最初促使我们做这件事的用户问题。

## 构建大型 dashboard 的价值与挑战

随着用户群增长，我们看到越来越大的团队接入越来越多的数据源，进而产生了越来越复杂的 dashboard。（面板。真的。很多。面板。）事实上，在我们的[第三届年度可观测性调研](https://grafana.com/observability-survey/?pg=dynamic-dashboards-grafana-12&plcmt=in-text)中，我们发现 Grafana 用户平均配置 16 个数据源，而员工超过 5000 人的公司平均要应付 24 个数据源。

随着 dashboard 越来越全面，我们团队亲身经历、也在社区中观察到的常见挑战包括：

- 大型 dashboard 虽为多种用例提供了单一事实来源，但展示的信息中只有一部分对某个特定用户是相关的。
- 模板变量与可折叠行有助于减少视觉噪音，但它们也可能导致 dashboard 显示空白面板，令人困惑且沮丧。
- 某些 dashboard 布局不具响应性，难以针对不同屏幕尺寸调整面板布局，导致体验不一致且需要手动调整。
- 用户常常必须大量滚动、手动展开或折叠区块才能找到所需内容，这个过程耗时且低效。

为解决这些挑战，我们决定从零重新设计 Grafana dashboard 体验——目标不仅是解决上述问题，还要整体提升 Grafana 的用户体验。成果就是：Dynamic Dashboards，一个更直观、更精致的 dashboarding 体验，构建在 Scenes 库与[更新后的 dashboard schema](https://grafana.com/docs/grafana/latest/observability-as-code/schema-v2/?pg=dynamic-dashboards-grafana-12&plcmt=in-text) 这一坚实基础之上。

![](https://grafana.com/media/blog/2025/05/dynamic-dashboards/dynamic-dashboards-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 更好的 Grafana dashboard 导航

第一步是让 dashboard 更易于浏览与消费数据，尤其当它们在体量与复杂度上增长时。

![](https://grafana.com/media/blog/2025/05/dynamic-dashboards/dynamic-dashboards-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

除了 row（行），我们现在还引入 **tab（标签页）**，让你按上下文、用户群或用例切分 dashboard——而无需把指标拆散到多个 dashboard 中。tab 与 row 可无缝配合，甚至支持嵌套布局，让你按团队的工作流来组织数据。

为此我们还引入了 **dashboard outline（大纲）**——一个树形导航窗格，给你 dashboard 的快速结构概览，并允许你更快地在各区块间跳转。对于面对数百个面板的 dashboard 的用户来说，这是游戏规则改变者，终结了无休止的滚动与寻找特定指标。

为帮你锁定真正想看的数据，我们在 Grafana 12 中引入了**条件渲染（conditional rendering）**。现在面板甚至整行都可以基于变量选择、或基于面板是否有数据来显示或隐藏。这减少了杂乱，帮团队专注于最重要的内容——同时改善性能与整体用户体验。

## 强大而灵活的面板编辑

更好的数据消费必须配上更好的编辑体验。Grafana 12 中的 Dynamic Dashboards 引入了 **auto-grid** 选项——一种灵活的布局方式，能适应不同屏幕尺寸与动态内容。创建者现在可以定义最大列数或面板最大高度，让 dashboard 布局更具响应性、更易维护。

![](https://grafana.com/media/blog/2025/05/dynamic-dashboards/dynamic-dashboards-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们还重新构想了用户编辑与管理 dashboard 元素的方式。**上下文感知侧边栏（context-aware side pane）**会根据所选内容——tab、row 或 panel——呈现最相关的选项，让你无需进入完整编辑模式即可快速修改。

**把面板分组**到 tab 或 row 中，能让你把数据更好地组织成更有意义的区块。

## Grafana dashboard schema：可靠且面向未来的模型

Scenes 与新的 dashboard schema 给了我们自由去构想新工具与新体验，帮助更快地构建 dashboard 并改善团队间协作。现在我们深入看看 Grafana 12 中支撑这套体验的新 schema。

你很可能已经熟悉 Grafana 用来表示 dashboard 的现有 JSON schema。过去十年我们一直依赖同一套结构，并随着新特性上线而按需演进它。

如果你曾尝试用这套旧 schema 以代码方式管理 dashboard，你就知道当前设置会带来哪些痛苦：

- **噪音化的 diff**：最小的 UI 调整都可能触发大量 JSON 改动，其中许多与真正的编辑并不直接相关。
- **迁移头疼**：在实例之间迁移 dashboard 很困难，主要因为与数据源耦合紧密。
- **边界模糊**：面板级设置与整体 dashboard 配置之间缺乏清晰分离。

我们正通过一套新 dashboard schema 解决这些问题——它构建在 App Platform 之上，并受 Kubernetes 的 CRD（Custom Resource Definition）模型启发。

[新 schema](https://grafana.com/docs/grafana/latest/observability-as-code/schema-v2/?pg=dynamic-dashboards-grafana-12&plcmt=in-text) 的变化如下：

- **结构统一**：新 schema 围绕 Kubernetes 资源清单中的通用模式构建。所有重要部分都通过 kind 与 spec 模式表达。这一约定让你能快速理解当前看的是配置的哪一部分，也解决了现有 dashboard schema 中属性（如时间设置）结构不直观的问题。
- **面板结构**：我们也重新考虑了单个面板的结构。通用面板选项不再与可视化配置混在一起，从而把用户从当前 dashboard schema 最大的痛点之一中解放出来。布局坐标等可视化选项通过与你所用可视化面板对应的 kind 来表达。
- **数据定义与 dashboard 可移植性**：查询、转换与查询选项通过定义良好的 kind 表达。我们正在让 Grafana dashboard 更具可移植性——你不再需要为应执行查询的数据源指定 UID，只需提供数据源类型，Grafana 会据此决定使用哪个数据源。

这些改动不只是结构层面的——它们为以代码方式管理 dashboard 带来了显著更好的体验。更重要的是，它们为构建真正**动态、可组合、随系统一起扩展**的 dashboard 奠定了基础。

## 在 Grafana 12 中上手 dynamic dashboards

Dynamic Dashboards 目前作为实验性特性，对所有自建（on-prem）的 Grafana OSS 与 Grafana Enterprise 用户开放，同时对 Grafana Cloud 用户处于 private preview。如果你有兴趣试用，请填写这份 [dynamic dashboards 意向表](https://drive.google.com/open?id=1ZfOAn_jvmfO-YffgddpxGcIC3G1sM4DQJu2gOUdi2Ac)，我们会帮你上手，或者告知你是否符合 Grafana Cloud private preview 的条件。你也可以深入我们的 [dynamic dashboards 文档](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/create-dynamic-dashboard/?pg=dynamic-dashboards-grafana-12&plcmt=in-text)了解更多。

注意：由于这仍是**实验性特性**，我们强烈建议不要在生产环境使用——至少现在不要。

一旦在 Grafana 12 中启用，你保存的任何 dashboard 都会自动转换为新的 v2 schema。而且目前后端无法回滚这一改动。

虽然前端完全兼容 v1 与 v2 dashboard，但这一转变可能对你的自动化工作流产生显著影响，尤其是当你依赖 schema 相关工具或 dashboard-as-code pipeline 时。

更好的做法是在开发环境中安全试用。探索新结构、在你的设置上做实验，并告诉我们你的想法。我们正在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=dynamic-dashboards-grafana-12&plcmt=in-text) 的 #observability-as-code 频道积极收集反馈，很想听听你的看法。

关于 GrafanaCON 2025 上公布的 Grafana 12 完整特性列表，请看我们的 [Grafana 12 发布博客](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=dynamic-dashboards-grafana-12&plcmt=in-text)与 [GrafanaCON 公告博客](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=dynamic-dashboards-grafana-12&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意 Dynamic Dashboards 的布局层级，以及 v1 → v2 schema 的结构变化：

```
 布局层级（v2）                           v1 → v2 schema
 ┌───────────────────────────────┐      ┌──────────────────────────────┐
 │ Dashboard                     │      │ v1：扁平 JSON                │
 │  ├─ Tabs（新）                │      │  panels[]                    │
 │  │   ├─ Rows（原有）           │      │  templating{}                │
 │  │   │   ├─ Panels            │      │  time{} 混在顶层             │
 │  │   │   └─ Panels            │      │  datasource: {uid: "..."}    │
 │  │   └─ Rows                  │      └──────────────────────────────┘
 │  └─ Tabs                      │                    │
 │     └─ 可嵌套 tab / row       │                    ▼
 └───────────────────────────────┘      ┌──────────────────────────────┐
                                        │ v2：kind + spec（仿 K8s CRD）│
 条件渲染：panel/row 按变量或有无数据    │  kind: Dashboard             │
 显示或隐藏 ──▶ 减少空白面板与滚动      │  spec: { ... }               │
 auto-grid：只定义最多列数/最大高度     │  panel: kind 决定可视化      │
 ──▶ 布局自适应屏幕，不需手工摆坐标      │  datasource: 只写 type       │
                                        └──────────────────────────────┘
```

> 💡 **译注**：v2 schema 里"数据源只写 type、不写 UID"这条改动看似琐碎，实际是**可移植性的关键**。v1 中 dashboard 里硬编码了数据源 UID，导致同一份 dashboard 在 dev / staging / prod 三个实例间无法直接复用，必须有迁移脚本改写 UID。改成按 type 解析后，同一份 JSON 可以直接部署到任何环境。

> 💡 **译注**：文中那句"一旦保存就会转成 v2，且后端无法回滚"是最需要留意的操作风险。**前端兼容 v1/v2，但后端不可逆**——这意味着如果你的 dashboard-as-code pipeline 还在解析 v1 JSON，先在开发环境启用并跑一遍同步流程，确认工具链能处理 v2 之后再动生产。

> 💡 **译注**：`conditional rendering` 与 `auto-grid` 解决的是同一类问题的两面——前者减少"该显示什么"，后者解决"怎么排"。结合 tab，就能做到"一个人只看自己那一页、那一页里只显示有数据的面板、布局随窗口自适应"，这正是文中 Teletracking 所说的"让做一致的选择变得轻松"。

---

## 总结

**关键结论**

- ）事实上，在我们的第三届年度可观测性调研中，我们发现 Grafana 用户平均配置 16 个数据源，而员工超过 5000 人的公司平均要应付 24 个数据源
- 在 Grafana 11 中，我们把 dashboard 架构迁移到 Scenes 库，为用户提供了更稳定、更灵活的 Grafana dashboard 基础
- 随着 Grafana 12 在 GrafanaCON 2025 发布，我们很高兴展示团队在此基础上构建的东西

**行文脉络**

- 构建大型 dashboard 的价值与挑战
- 更好的 Grafana dashboard 导航
- 强大而灵活的面板编辑
- Grafana dashboard schema：可靠且面向未来的模型
- 在 Grafana 12 中上手 dynamic dashboards

*（本段由正文结构与核心要点自动整理。）*
