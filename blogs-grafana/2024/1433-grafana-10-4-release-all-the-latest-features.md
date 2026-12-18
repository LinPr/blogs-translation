# Grafana 10.4 发布：Grafana Alerting 改进、可视化更新、新插件等

> 原文标题：Grafana 10.4 release: Grafana Alerting improvements, visualization updates, new plugin, and more
> 原文链接：https://grafana.com/blog/grafana-10-4-release-all-the-latest-features/
> 发布日期：2024-03-07

---


## 核心要点

- Grafana 10.4 来了！
- 这个最新版本带来了特性更新、一个新插件，并预览了我们打算在 Grafana 11 中正式推出的一些能力 —— 后者将在 4 月的 GrafanaCON 2024上重点展示
- 下载 Grafana 10.4
- 在此之前，Grafana 10.4 这个版本包含对 canvas、geomap 与 table 可视化的升级
- 关于 Grafana 10.4 中所有新特性的详细列表，请看我们的 Grafana 文档、Grafana changelog，或我们的 What's New 文档

## 导读

Grafana 10.4 来了！这个最新版本带来了特性更新、一个新插件，并预览了我们打算在 Grafana 11 中正式推出的一些能力 —— 后者将在 4 月的 [GrafanaCON 2024](https://grafana.com/about/events/grafanacon/2024/?pg=blog&plcmt=body-txt)上重点展示。（全文分 8 个小节展开。）

---

[下载 Grafana 10.4](https://grafana.com/grafana/download?pg=blog&plcmt=body-txt-btn)

在此之前，Grafana 10.4 这个版本包含对 canvas、geomap 与 table 可视化的升级。Grafana Alerting 中有了更快速设置告警通知的方式，还有用于配置 SSO 的新 UI。

关于 Grafana 10.4 中所有新特性的详细列表，请看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-4/?pg=blog&plcmt=body-txt)。

我们深入看看 10.4！

## 📊Grafana 可视化

### Canvas panel

*在所有版本的 Grafana 中正式可用*

Canvas panel 在 Grafana 10 中正式可用，它是一种可通过表单向导构建的可扩展可视化，让你能在静态与动态布局中显式放置元素。这让你能设计自定义可视化并以标准 Grafana panel 做不到的方式叠加数据，而且全部在 Grafana UI 内完成。

在这个版本中，元素现在会在 canvas 内自动吸附到位、彼此自动对齐，让你能更精确地往 panel 里添加自定义组件。这是对近期[平移与缩放](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-3/?pg=grafana-10-4-release-all-the-latest-features&plcmt=in-text#canvas-visualization-supports-pan-and-zoom)能力以及往 Canvas panel [添加交互式按钮](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-2/?pg=grafana-10-4-release-all-the-latest-features&plcmt=in-text#create-interactive-buttons-in-canvas-visualizations)能力的延续。

更多信息见[文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)。

### Geomap 更新

*在所有版本的 Grafana 中正式可用*

geomap 的 geojson 图层现在支持样式设置，例如多边形、点颜色/大小，以及线串（line string）。

想了解更多，[请参考文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=grafana-10-4-release-all-the-latest-features&plcmt=in-text#geojson-layer)。

%3Aquality(90)%2F&w=3840&q=75)

### Table panel 改进

*在所有版本的 Grafana 中正式可用*

你现在可以行内查看 data link，帮助你的表格保持视觉上的简洁。

你还可以使用新的「group to nested tables」transform 从数据中创建子表。要使用该特性，请启用 `groupToNestedTableTransformation` [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/feature-toggles/?pg=blog&plcmt=body-txt#preview-feature-toggles)。

## 🚨Grafana Alerting

*注意：我们[此前已宣布](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/legacy-alerting-deprecation/?pg=blog&plcmt=body-txt)在 Grafana 9 中弃用 legacy alerting。**从 Grafana 11 起，legacy alerting 将正式从 Grafana 代码库中移除。** 我们建议你尽快[升级](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/?pg=blog&plcmt=body-txt)到新的 Grafana Alerting，以确保告警系统不中断。更多信息请参考 [legacy alerting 弃用](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/legacy-alerting-deprecation/?pg=blog&plcmt=body-txt)文档，并了解如何[更新 Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/?pg=grafana-10-4-release-all-the-latest-features&plcmt=in-text#upgrade-alerting)。*

### Grafana Alerting 升级：规则预览

*在所有版本的 Grafana 中正式可用*

希望从 legacy alerting 迁移到 Grafana Alerting 的用户，可以借助迁移预览工具放心地完成迁移。Grafana Alerting 迁移预览工具让用户能查看、编辑并删除已迁移的规则，全部作为切换前的测试。

更多信息请看[文档](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/?pg=blog&plcmt=body-txt#upgrade-with-preview-recommended)。

另请注意：如果你还没有从 legacy alerting 升级到 Grafana Alerting，Grafana 会在实例每次启动时执行一次升级的 dry run。dry run 会记录升级尝试的结果，并指出在你成功执行升级之前需要关注的问题。dry run 期间不会做任何改动。

你可以用 feature flag `alertingUpgradeDryrunOnStart` 关闭这一行为。

### 简化的告警通知路由

*在所有版本的 Grafana 中正式可用*

该特性简化了「告警规则触发时，通知发到哪里」这一配置的选项。你可以在告警规则创建表单里直接选择已有的 contact point（换句话说：不用再为通知策略做 label 匹配了！）。你还可以在告警规则内设置可选的静音（muting）、分组（grouping）与时间（timing）设置。

简化路由还继承了告警规则的 RBAC，增强了对通知路由的管控，同时防止误改通知策略，并确保关键通知不会被漏掉。

要试用简化告警通知路由，请启用 `alertingSimplifiedRouting` feature toggle。

## 🔌 新的 Grafana 插件：SurrealDB

*在所有版本的 Grafana 中处于实验阶段*

SurrealDB 数据源已[加入插件目录](https://grafana.com/grafana/plugins/grafana-surrealdb-datasource/?pg=grafana-10-4-release-all-the-latest-features&plcmt=in-text)，把 [SurrealDB](https://surrealdb.com/)（一个实时、多模型数据库）与 Grafana 的可视化能力集成起来。这个新的数据源插件让用户能用 SurrealDB 的查询语言，直接在 Grafana 中查询并可视化 SurrealDB 的数据。

%3Aquality(90)%2F&w=3840&q=75)

SurrealDB 数据源目前发布时只包含最基础的能力。你可以用内置查询编辑器写 SurrealQL 查询，不过像 macro 这类许多 Grafana 功能暂时还不支持。

你可以在 [GitHub](https://github.com/grafana/surrealdb-datasource) 上找到更多信息以及如何配置该插件。也可以看我们的[文档](https://grafana.com/grafana/plugins/grafana-surrealdb-datasource/?pg=blog&plcmt=body-txt)和[最近的博客文章](https://grafana.com/blog/2024/03/05/how-to-visualize-surrealdb-data-with-grafana/?pg=blog&plcmt=body-txt)。

## 🔐认证与授权

### OAuth provider 配置更容易

*在所有版本的 Grafana 中处于 public preview*

配置 OAuth provider、为你的实例设置 SSO 现在更容易了。

我们在 Grafana 中引入自助式的 OAuth 配置选项。当前所有受支持的 OAuth provider 现在都可以通过 Grafana UI 中的 SSO 设置、Terraform，以及 API 来配置。在 UI 中，你现在还可以管理 Generic OAuth provider 的全部设置。

%3Aquality(90)%2F&w=3840&q=75)
> ## Grafana 中的 AngularJS 弃用：如何准备
>
> Grafana 中的 AngularJS 支持在 Grafana 9 中被弃用，并将在 Grafana 11 中默认关闭。当这一刻到来时，**任何依赖 AngularJS 的插件都不会被加载，仪表盘 panel 也不会显示数据。**
>
> 为帮助完成这次过渡，Grafana 现在会在任何依赖 AngularJS 插件的仪表盘中显示警告横幅。在 panel 插件或底层数据源插件存在 AngularJS 依赖的 panel 中也会出现警告图标。
>
> 
>
> 这是对管理菜单下 **Plugins** 页面上已有警告的补充。
>
> 我们还开发了一个开源工具来[检测 Angular 仪表盘](https://github.com/grafana/detect-angular-dashboards)。它可以针对任何 Grafana 实例运行，生成一份报告，列出所有存在 AngularJS 插件依赖的仪表盘，以及正在使用哪些插件。该工具还能检测有 AngularJS 依赖的[私有插件](https://grafana.com/legal/plugins/?pg=blog&plcmt=body-txt)；不过这个特定能力只在 Grafana 10.1 或更高版本上可用。
>
> 为避免你的 Grafana 仪表盘出现任何中断，我们鼓励你迁移到基于 React 的[可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)与[数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=grafana-10-4-release-all-the-latest-features&plcmt=in-text) —— Grafana 内置的，或来自 [Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)的。
>
> 想了解更多，请参考 [Angular 支持弃用文档](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/?pg=blog&plcmt=body-txt)，其中包含[推荐的替代插件](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/angular-plugins/?pg=blog&plcmt=body-txt)。

## 更多了解 Grafana 10.4

关于 Grafana 10.4 中所有新特性的详细列表，请看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-4/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新特性的体验、讨论最佳实践，并探索把这些更新融入你工作流的有创意的方式。你的洞见与用例对丰富 Grafana 生态极其宝贵。

## 升级到 Grafana 10.4

今天就[下载 Grafana 10.4](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)，或注册 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 体验所有新特性 —— 它提供真正有用的永久免费套餐以及适配各种场景的方案。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从旧版本升级的人提供了分步说明，确保过渡顺畅。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-10-4-release-all-the-latest-features&plcmt=in-text)致以衷心感谢！

你们的贡献 —— 从 pull request 到宝贵的反馈 —— 对持续改进 Grafana 至关重要。而你们的热情与投入激励着 Grafana Labs 不断创新、不断提升 Grafana 平台。

下图把这版更新按「谁能用、处于什么阶段」排开：

```
 ┌──────────────────────────────────────────────────────────────┐
 │ 正式可用（GA，所有版本）                                       │
 │  · Canvas panel：元素自动吸附对齐                              │
 │  · Geomap：geojson 图层支持样式（多边形/点/线串）               │
 │  · Table：data link 行内显示 + group to nested tables transform│
 │  · Alerting：迁移预览工具、简化通知路由                         │
 ├──────────────────────────────────────────────────────────────┤
 │ Public preview（所有版本）                                     │
 │  · OAuth / SSO 自助配置（UI、Terraform、API）                  │
 ├──────────────────────────────────────────────────────────────┤
 │ Experimental（所有版本）                                       │
 │  · SurrealDB 数据源（SurrealQL，暂无 macro / Query Builder）   │
 ├──────────────────────────────────────────────────────────────┤
 │ 需要显式开启 feature toggle                                    │
 │  · groupToNestedTableTransformation                          │
 │  · alertingSimplifiedRouting                                 │
 │  · alertingUpgradeDryrunOnStart（用于关闭 dry run）            │
 ├──────────────────────────────────────────────────────────────┤
 │ 时间炸弹：Grafana 11 移除 legacy alerting、默认关闭 AngularJS   │
 └──────────────────────────────────────────────────────────────┘
```

表格最后一行是这版最需要提前处理的事 —— 它不是新功能，而是两条「到点就断」的线。

> 💡 **译注**：两个需要区分的概念：**feature toggle**（功能开关）是 Grafana 自身的配置项，开启后才会出现某些 UI 或行为，属于「功能还没默认打开」；**public preview / experimental** 则是功能成熟度的官方声明，跟是否需要开开关是两回事 —— 有的 preview 功能默认就开，有的 GA 功能仍保留开关。另外 legacy alerting 的移除值得特别注意：Grafana 11 起它会从代码库中彻底删除，所以「升级版本」这一步如果跳过迁移，告警规则会直接消失。文中的 dry run 机制就是为了让你在真正切换前先在日志里看到会发生什么。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Grafana 10.4 来了！
- 这个最新版本带来了特性更新、一个新插件，并预览了我们打算在 Grafana 11 中正式推出的一些能力 —— 后者将在 4 月的 GrafanaCON 2024上重点展示
- 下载 Grafana 10.4

**行文脉络**

- 📊Grafana 可视化
- 🚨Grafana Alerting
- 🔌 新的 Grafana 插件：SurrealDB
- 🔐认证与授权
- 更多了解 Grafana 10.4
- 加入 Grafana Labs 社区
- 升级到 Grafana 10.4
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
