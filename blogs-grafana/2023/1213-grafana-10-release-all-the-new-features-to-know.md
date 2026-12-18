# Grafana 10 发布：新面板、Grafana as code 更新、数据关联等

> 原文标题：Grafana 10 release: New panels, Grafana as code updates, data correlations, and more
> 原文链接：https://grafana.com/blog/grafana-10-release-all-the-new-features-to-know/
> 发布日期：2023-06-14

---

## 核心要点

- 无论你是 4 个还是 40 个，把来自多个数据源的信息关联起来的任务从未如此简单
- 在 Grafana 10 中，新的 trend 面板（公开预览）允许你对递增的数值型 X 轴数据作图，让可视化更具适应性
- 它在 GrafanaCON 2023 主题演讲中被重点介绍
- 无论你是 Grafana 的资深用户，还是刚踏上可观测性之旅，Grafana 10 都会赋能于你，帮助你最大化对数据的理解

## 导读

我们无比激动地宣布 Grafana 10 正式到来，它在 [GrafanaCON 2023 主题演讲](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text)中被重点介绍。这款广受欢迎的可视化与监控工具如今在全球已有超过 2000 万用户，而它的最新大版本不止是引入新功能——Grafana 10 更关乎让你**做成更多事**：更多分析、更多协作、更多洞察、更高效率，当然还有更漂亮的仪表盘。（全文分 7 个小节展开。）

---

[Grafana：立即下载！](https://grafana.com/grafana/download/10.0.0/?pg=blog&plcmt=button)

无论你是 Grafana 的资深用户，还是刚踏上可观测性之旅，Grafana 10 都会赋能于你，帮助你最大化对数据的理解。

我们来看看 Grafana 10 提供的一些新能力吧。你可以通过[升级你的实例](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=body-txt)或[下载 Grafana 10](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt) 来探索*全部*新特性。或者最简单的上手方式就是注册 Grafana Cloud——它有慷慨的永久免费额度，并为各种使用场景准备了方案。[立即获取免费账号！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

*关于 Grafana 10 的完整演示，请观看 GrafanaCON 议程「**[深入 Grafana 10](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text)**」。*

> 💡 **译注**：Grafana 的发布说明里会反复出现三种状态词，理解它们有助于判断「能不能上生产」：**Generally available（GA，正式可用）**——功能稳定、API 不再大改，可以放心用于生产；**Public preview（公开预览）**——功能可用但接口或行为仍可能调整，通常需开启 feature toggle；**Experimental（实验性）**——探索性质，随时可能大改甚至移除。本文里 trend panel 是公开预览、datagrid panel 是实验性、canvas panel 则从预览转为 GA，正好三种状态各一例。

下图示意 Grafana 10 这批能力在「产出链条」上的分层：

```
   数据接入层                 分析与编排层                产出与共享层
 ┌──────────────┐      ┌──────────────────────┐     ┌──────────────────┐
 │ 数据源        │      │  可视化新面板        │     │  Public          │
 │ · 私有网络数据│─────▶│  · trend（预览）     │────▶│  Dashboards      │
 │   源 via PDC  │      │  · datagrid（实验）  │     │  · 折叠行/隐藏查询│
 │ · SAML 自助   │      │  · canvas（GA）      │     │  · 面板缩放      │
 │   SSO 配置    │      │  · time series 时区  │     │  · 邮件发送      │
 └──────────────┘      └──────────┬───────────┘     └──────────────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    ▼                           ▼
          ┌──────────────────┐       ┌──────────────────────┐
          │ Correlations     │       │ Grafana as code      │
          │ 跨数据源跳转关联 │       │ · Grafana Scenes     │
          │ （Explore 内定义）│       │ · Grafonnet / TF     │
          └──────────────────┘       │ · 子文件夹 + 权限    │
                                     └──────────────────────┘
```

从下往上的顺序很关键：先能安全地**连到**数据，再能**分析**它，最后才谈得上**共享**出去。

## Grafana 仪表盘：关联、可视化与共享数据的新方式

新可视化面板？有。把散落数据聚合起来的新特性？有。让你能把仪表盘分享给外部团队、利益相关方，或那些至今仍不太明白你做什么的亲戚？也有。

总的来说，Grafana 10 在仪表盘方面的这些新进展不仅让数据好看。当你的团队利用 Grafana 仪表盘提升效率、改善响应时间、自信地做出数据驱动的决策时，团队本身也会更好看。

### 用新的 Grafana 面板为实时数据构建动态仪表盘

*在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中可用*

一个 Grafana 版本怎么能没有新的可视化？在 Grafana 10 中，新的 **[trend 面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/trend/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text)**（公开预览）允许你对递增的数值型 X 轴数据作图，让可视化更具适应性。

**[datagrid 面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/datagrid/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text)**（实验性）是数据管理上的颠覆者，它提供类似电子表格的界面，让你能在每张仪表盘内编辑、微调与组织数据。

再加上 **[canvas 面板](https://grafana.com/blog/2023/05/11/use-canvas-panels-to-customize-visualizations-in-grafana/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text)**（现已 GA）、对 **[time series 面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/time-series/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text)**的更新——你可以添加时间区间（time region）了！——等等，Grafana 10 让你能构建更动态、更自定义的仪表盘，用来呈现实时数据，并增强团队形成全面洞察的能力。

想了解更多最新的可视化更新，请查看我们的 [Grafana 10 新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-0/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text#dashboards-and-visualizations/)。

### 用 Public Dashboards 共享 Grafana 仪表盘

*公开预览在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中可用*

我们对 [Public Dashboards](https://grafana.com/blog/2022/08/17/new-in-grafana-9.1-share-your-grafana-dashboard-with-anyone-via-public-dashboards/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text)（让你把 Grafana 仪表盘分享给组织外的任何人）做了最新更新，新增了对更多功能的支持，例如折叠行、隐藏查询以及缩放面板。管理公共仪表盘也变得更容易，因为它们都在 Grafana UI 的 **Dashboards** 下被单独归类。

此外，Grafana Cloud Pro 与 Advanced 用户现在可以通过电子邮件发送仪表盘。这样一来，你就能为客户与外部利益相关方准备更全面的报告与分析，其中包含支撑你洞察与信息的数据可视化。

想试用，请启用 `publicDashboards` feature toggle。如果你使用 Grafana Cloud 并希望启用该功能，请联系客户支持。

### 用 Correlations 统一数据，无论它在哪里

*公开预览在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中可用*

根据我们近期的[可观测性调查报告](https://grafana.com/observability-survey-2023/?pg=blog&plcmt=body-txt)，超过三分之二的活跃 Grafana 用户为其栈配置了至少四个数据源。无论你是 4 个还是 40 个，把来自多个数据源的信息关联起来的任务从未如此简单。借助 **Correlations** 功能，你只需在 Explore 中定义数据源之间的关系，然后就能在不同数据源之间无缝跳转与关联。

所以，无论是一个系统里的应用性能指标、另一个系统里的服务器日志，还是又一个系统里的用户活动数据，所有数据的统一视图都会帮助你在数据集之间建立有意义的连接。

想试用 [Correlations](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-0/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text#correlations)，Grafana OSS 与 Enterprise 请启用 `correlations` feature toggle。如果你使用 Grafana Cloud，请联系客户支持。

## 用 Grafana as code 等能力优化开发

利用 Grafana 10 的力量简化你的开发与维护流程。我们增强的插件平台与开发工具，让你能以最少的维护成本构建健壮的应用。此外，Grafana as code 特性——例如我们生成的库、Grafonnet 以及改进的 Terraform provider——让方案与产品的开发与部署变得顺畅。

### 用 Grafana Scenes 从 Grafana 应用插件构建仪表盘

*公开预览在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中可用*

[Grafana Scenes](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-0/?pg=blog&plcmt=body-txt#scenes) 是一个新的前端库，让你能基于 Grafana 应用插件构建动态、自定义的「类仪表盘」体验。现在你可以轻松创建与 Grafana 仪表盘体验一致的应用，具备模板变量支持、灵活布局、动态面板渲染等等。

想了解更多，请查看 [GitHub 上的 Grafana Scenes](https://grafana.github.io/scenes/)，或观看 GrafanaCON 议程[「如何用 Grafana Scenes 构建动态、可自定义的仪表盘」](https://grafana.com/about/events/grafanacon/2023/session/dynamic-dashboards-with-grafana-scenes/?pg=grafana-10-release-all-the-new-features-to-know&plcmt=in-text)。

### 用 as code 自动化实现更好的仪表盘管理

*公开预览在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中可用*

管理仪表盘感觉像在仓鼠轮里打转？我们听到了你的反馈，正在把它变好。认识一下 Grafana 全新改进的代码库（code libraries），目标是让仪表盘管理不再那么笨重。

不必再和复杂的 JSON 搏斗，也不必重写代码。相反，我们引入了一个专注于「以代码方式管理仪表盘」的第二套 Grafana 接口，帮你毫不费力地让一切保持最新。

我们还揭晓了[重构版的 Grafonnet 库](https://grafana.github.io/grafonnet/)以及[用于编配仪表盘的 Terraform provider](https://registry.terraform.io/providers/grafana/schemas/latest)。最棒的是，秉持始终指引 Grafana Labs 的开源精神，我们把整个框架公开了。这意味着你可以获得「文档即代码」——既作为 schema 的一部分，也会与库一同生成——所以在用代码写仪表盘时，不必再猜某个字段该怎么用。

### 更新的 Grafana 插件开发工具

*在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中正式可用*

得益于我们的「大帐篷」理念，插件在 Grafana 生态中扮演着关键角色。目前插件目录中已有 150 多个插件，而且还在增长。在 Grafana 10 中，我们在插件开发上迈了一大步，为社区提供提升插件速度、质量与可靠性的工具。我们的插件 SDK 增强与 `Create-Plugin` 工具，通过新增的分布式追踪与调试能力，能快速诊断并解决 Grafana 插件的问题。

## Grafana 改进后的用户体验

为了在 Grafana 中持续营造更直观的体验，最新大版本带来了导航更新，降低上手仪表盘的门槛，并提升你找到数据的能力。

对 Grafana 新用户（欢迎！），我们实现了新的引导式上手体验，包含引导式工作流与 UI 中更好的提示，简化学习过程。对资深用户，新的子文件夹特性与数据源更新让仪表盘管理和数据检索不再那么费力。

对所有人？Grafana 10 在 Grafana 内部提供了更一致的用户体验，让你轻松找到所需内容，并在产品内不同工具之间跳转。

想看到 Grafana 10 全部的导航改进，请参加我们的 GrafanaCON 议程[「Grafana 的新导航：一段用户体验、设计与持续改进之旅」](https://grafana.com/about/events/grafanacon/2023/session/new-grafana-10-product-navigation/?pg=blog&plcmt=body-txt)。

### 增强的导航与无缝上手

*在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中正式可用*

优化 Grafana 中的导航体验是本轮发布的一大重点。这一增强且直观的体验——包括带搜索的新头部、面包屑以及重组后的菜单——意味着更少的麻烦，把更多时间留给真正重要的事：从数据中提炼有意义的洞察。

但这不仅仅是为了改善资深用户的日常。第一印象同样重要。我们打磨了上手流程，让开始构建 Grafana 仪表盘、配置数据源变得更容易，UI 中有了更好的提示与更新后的数据源选择器。目标是让数据源、集成与 agent 配置的过程在 Grafana 各处成为更连贯、更无缝的体验。

### 用 Grafana 子文件夹轻松组织、增强安全

*公开预览在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中可用*

不必再到处找你需要的 Grafana 仪表盘。借助 Grafana 的子文件夹特性，资源管理更简单：你可以按业务单元、部门、团队，或任何最适合你团队的方式来把仪表盘组织进文件夹。

子文件夹的设计让你能在 Grafana UI 中镜像组织结构，从而为团队打造更自助的可观测性方案。但也在合理范围内——你现在还能在文件夹层级分配用户、团队或按角色的权限。因此，你可以把每个文件夹中敏感信息的访问限定给获授权人员，同时增强数据的整体安全性。

有了这些用户友好的文件夹结构，在仪表盘中翻找正确的可视化变得更容易，既节省时间（也保住你的理智），又保护机密数据。

要开始创建子文件夹，请启用 `nestedFolders` feature toggle。如果你使用 Grafana Cloud 并希望启用该功能，请联系客户支持。我们建议只在测试或开发实例上启用该功能。

## 更安全、更可扩展的认证

针对大型组织与 Grafana Cloud 用户面临的常见挑战，Grafana 10 带来了重构的认证能力，包括自助式 SAML UI。通过精简认证工作流、鼓励团队自助操作，你能在组织成长的同时保持细粒度且定制化的访问控制，并提升组织效率。

### 在不暴露网络的情况下查询私有数据源

*公开预览在 Grafana Cloud Pro 与 Advanced 中可用*

在当今数据驱动的世界里，数据安全与隐私已成为关键因素。确保你能在不牺牲信息安全的前提下连接数据源，至关重要。

但有些数据源运行在私有网络中，例如本地网络或虚拟私有云（VPC）。要从 Grafana Cloud 查询这些数据源，你原先必须把私有网络开放给一批 IP 地址——这对许多 IT 安全团队来说是不可接受的。难题就是：如何在不暴露网络的情况下，从 Grafana Cloud 连接到你的私有数据？

在 Grafana 10 中，我们用 Private Data Source Connect（PDC）提升了数据安全的门槛。PDC 使用 SOCKS over SSH，在你部署于自己网络中的一个轻量 PDC agent 与你的 Grafana Cloud stack 之间建立安全连接。有了 PDC，你现在就能从 Grafana Cloud 查询私有数据源，同时与私有数据源保持安全连接。

### 在 Grafana UI 中轻松配置 SAML 认证

*在 Grafana OSS、Grafana Cloud（Free、Pro、Advanced）与 Grafana Enterprise 中正式可用*

在 Grafana 10 中，我们给你工具，让你能独立为团队配置 SAML 认证。新的引导式配置体验精简了 SAML 配置流程，免去了重启 Grafana 的需要，也降低了引入错误的可能性。

这个更新后的 UI 让 SAML 认证配置既快速又安全，增强了 Grafana 部署的安全性。

## 开始使用 Grafana 10

无论你管理海量数据、分析指标，还是单纯热爱创建引人入胜的仪表盘，Grafana 10 都带来了新能力，帮你超越「只是把数据可视化」。你将能编织出讲得通复杂信息的叙事、把洞察分享给更广泛的受众，或推动更有影响力、更有把握的决策。

完整的特性清单，请查看 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、我们的 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或 [Grafana 10.0 新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-0/?pg=blog&plcmt=body-txt)。

你也可以加入我们的 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)，讨论任何新特性、工作流，或如何把这些变化融入你的仪表盘、查询与可视化。

想看到所有最新特性的实时演示，请查看我们的 GrafanaCON 2023 议程[「深入 Grafana 10」](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)。

## 今天就升级 Grafana

[立即下载最新版 Grafana](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)，或在 Grafana Cloud 上试用——它有慷慨的永久免费额度，并为各种使用场景准备了方案。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

关于升级 Grafana 安装的更多信息，请参考我们的[升级文档](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=blog&plcmt=body-txt)。

## 谢谢大家！

衷心感谢所有通过提交 PR、bug 报告与反馈做出贡献的 Grafana 用户！过去十年里你们的参与与支持，让每个版本的 Grafana 都变得更好。

---

## 总结

**关键结论**

- 无论你是 4 个还是 40 个，把来自多个数据源的信息关联起来的任务从未如此简单
- 在 Grafana 10 中，新的 trend 面板（公开预览）允许你对递增的数值型 X 轴数据作图，让可视化更具适应性
- 它在 GrafanaCON 2023 主题演讲中被重点介绍

**行文脉络**

- Grafana 仪表盘：关联、可视化与共享数据的新方式
- 用 Grafana as code 等能力优化开发
- Grafana 改进后的用户体验
- 更安全、更可扩展的认证
- 开始使用 Grafana 10
- 今天就升级 Grafana
- 谢谢大家！

*（本段由正文结构与核心要点自动整理。）*
