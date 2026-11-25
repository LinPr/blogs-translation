# AngularJS 支持将在 Grafana 12 中移除：你需要了解的事项

> 原文标题：AngularJS support will be removed in Grafana 12: what you need to know
> 原文链接：https://grafana.com/blog/angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know/
> 发布日期：2025-04-04

---


## 核心要点

- 在 Grafana 12 之前规划迁移，避免意外
- 作为这一过渡的一部分，AngularJS 支持在 Grafana 11 中默认被禁用，但用户可以通过 angular_support_enabled=true 开关重新启用
- 我们会过一遍判断自己是否受影响的步骤，并提供迁移指导，帮你顺畅过渡到 Grafana 12
- 一旦 Grafana 12 发布，AngularJS 支持将被完全且永久地移除
- 在升级到 Grafana 12 之前，先在实例上尝试关闭 AngularJS 支持，以验证一切按预期工作

## 导读

去年，[我们详细说明了](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know?pg=angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know&plcmt=in-text)在 Grafana 中逐步淘汰遗留 AngularJS 支持的计划——它在 Grafana 9 中已被弃用，转而使用 React。作为这一过渡的一部分，AngularJS 支持在 Grafana 11 中默认被禁用，但用户可以通过 `angular_support_enabled=true` 开关重新启用。（全文分 4 个小节展开。）

---

随着 Grafana 12 的发布——计划在五月初，Grafana Cloud 实例会在四月先拿到更新——我们要走出最后一步：**AngularJS 支持将在所有 Grafana OSS、Cloud 与 Enterprise 实例中被完全移除**。

这意味着你将无法再在实例中启用 AngularJS。如果你仍依赖基于 Angular 的插件或 panel，现在就必须迁移，以避免中断。

本文中，我们会过一遍判断自己是否受影响的步骤，并提供迁移指导，帮你顺畅过渡到 Grafana 12。

## 我怎么知道自己在 Grafana 中使用了基于 Angular 的插件？

我们在[之前的博客](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know&plcmt=in-text#how-to-tell-if-you-are-using-an-angular-based-plugin)中详细讲过这一点，这里简要回顾——有四种方式可以判断你的实例是否受影响：

- **[在 dashboard 中](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know&plcmt=in-text#in-dashboards)**：当编辑使用了 AngularJS panel 插件或数据源的 dashboard 时，会显示警告图标与横幅；当 dashboard 存在任何 AngularJS 插件依赖时，页面顶部会显示警告横幅。
- **[在 Grafana 的 Plugins 页面上](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know&plcmt=in-text#on-the-plugins-page-in-grafana)**：依赖 AngularJS 或已被弃用的插件会显示警告图标。
- **[查阅 Grafana 文档](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know&plcmt=in-text#in-grafana-documentation)**：我们[列出了每一个](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/angular-plugins/?pg=blog&plcmt=body-txt)曾经依赖 AngularJS 的插件。如果该插件后来已更新到 React，我们会提供需要升级到的最低插件版本，以及可用于替换原插件或提供类似功能的备选插件。
- **[列出所有依赖 Angular 的 dashboard](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know&plcmt=in-text#listing-all-of-your-dashboards-with-a-dependency-on-angular)**：我们做了 [`detect-angular-dashboards`](http://github.com/grafana/detect-angular-dashboards)，一个开源工具，可以对指定 Grafana 实例查询出所有依赖 AngularJS 插件的 dashboard 列表。

*注意：任何从 v11.0（2024 年 5 月发布）或其后续次版本开始使用 Grafana OSS、Cloud、Enterprise 的用户，AngularJS 都是默认禁用的，因此当 Grafana 12 移除 AngularJS 支持时，他们不应感觉到任何差别。*

## 如何规划 AngularJS 迁移

这个主题我们也在[之前的博客](https://grafana.com/blog/2024/03/11/removal-of-angularjs-support-in-grafana-what-you-need-to-know/?pg=angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know&plcmt=in-text#what-to-do-if-youre-using-an-angularjs-plugin)里详细讲过，这里做个总结：

- **检查你是否在用插件的最新版本**。大量基于 Angular 的插件已更新到 React，仅靠一次升级就能避免中断。
- **在我们的[文档](https://grafana.com/docs/grafana/latest/developers/angular_deprecation/angular-plugins/?pg=blog&plcmt=body-txt)中搜索该插件**，以找到可用的迁移建议。
- **开始迁移**。优先处理受影响的最重要 dashboard。如果你用的是 Grafana Enterprise 或 Grafana Cloud，可以用 [usage insights](https://grafana.com/docs/grafana/latest/dashboards/assess-dashboard-usage/?pg=blog&plcmt=body-txt) 来帮助排优先级。
- **在升级到 Grafana 12 之前，先在实例上尝试关闭 AngularJS 支持**，以验证一切按预期工作。

## 如何在 Grafana 中从 AngularJS 插件迁移

核心（预装）可视化 panel 会被自动迁移。自动迁移支持下表中列出的插件。每个目标插件也都内置于 Grafana，无需另行安装。

| Plugin | 迁移目标 |
|--------|----------|
| Graph (old) | Time series、Bar chart、Bar gauge、Histogram\* |
| Singlestat | Stat |
| Stat (old) | Stat |
| Table (old) | Table |
| Worldmap | Geomap |

*\*Graph (old) 的自动迁移会根据原 Graph 的配置，选择这四个 panel 中的一个作为目标。*

你需要点击 **Save** 来保存这些变更。如果不这样做，每次 dashboard 加载时迁移都会重跑，之后就很难区分哪些改动来自迁移、哪些是用户手动做的。

如果某个 dashboard 使用了上表之外的基于 Angular 的插件，就不会被自动迁移。你需要手动选择并配置替代插件：

- 对于**数据源插件**，你需要安装并配置合适的数据源，然后在 dashboard panel 的查询编辑器中选中它。
- 类似地，**panel 插件**需要先安装、选为使用的可视化类型，然后按需配置以展示你的数据。

### provisioned dashboard 的情况

即便适用自动迁移，你也无法通过 UI 保存 provisioned dashboard。这种情况下，你需要把自动迁移后的 dashboard JSON 复制粘贴到你的供给源（例如 Git 或配置文件），或者在源头手动更新该 dashboard。

## AngularJS 最终被移除时会发生什么？

如果你的实例一直在 AngularJS 被禁用的情况下运行，你不会看到任何差别，但我们仍鼓励你迁移所有受影响的 dashboard。不过，如果你为了让基于它的插件或 dashboard 继续工作而启用了 AngularJS，就会受影响。

依赖 AngularJS 的插件将无法加载。它们在插件目录中不会显示为已安装，之前使用这类插件配置的数据源不会出现在数据源列表中，任何需要这些插件的 dashboard panel 都会显示错误信息，例如 `Error loading: plugin_name` 或 `Panel plugin not found: plugin_name`。

会自动迁移到其 React 替代品的插件则会改为加载这些替代品。

配置不会丢失。`dashboard.json` 保持原样，可以编辑它改用替代插件。

## 总结

一旦 Grafana 12 发布，**AngularJS 支持将被完全且永久地移除**。届时没有任何办法重新启用它。请提前确保你的 dashboard 与插件已更新，以避免中断：

- 在 Grafana 12 之前规划迁移，避免意外。
- 通过产品内警告以及我们的工具，检查是否存在 AngularJS 插件依赖。
- 查阅指引，按需更新或迁移。

我们想重申：我们知道这种规模的弃用从来都不容易。希望这些指引有所帮助，但如果你有任何疑问或遇到任何问题，欢迎通过 [GitHub](https://github.com/grafana/grafana/issues) 或我们的[社区论坛](https://community.grafana.com/?pg=angularjs-support-will-be-removed-in-grafana-12-what-you-need-to-know&plcmt=in-text)联系我们。

---

下图梳理了 AngularJS 支持在各版本中的生命周期，以及移除后的加载行为：

```
  Grafana 9            Grafana 11               Grafana 12（2025-05）
  ─────────            ──────────               ────────────────────
  AngularJS 弃用 ────▶ 默认禁用，但可通过  ────▶ 完全移除，不可再启用
  （转向 React）       angular_support_               │
                       enabled=true 恢复              │
                                                     ▼
                              ┌──────────────────────────────────────┐
                              │ 仍依赖 AngularJS 的实例会发生什么    │
                              ├──────────────────────────────────────┤
                              │ 核心 panel（Graph/Singlestat/Table/  │
                              │ Worldmap）──▶ 自动迁移为 React panel │
                              │ 其它 Angular 插件 ──▶ 加载失败：     │
                              │   Error loading: <plugin>            │
                              │   Panel plugin not found: <plugin>   │
                              │ dashboard.json ──▶ 完好，可手动改    │
                              └──────────────────────────────────────┘
```

> 💡 **译注**：**provisioned dashboard**（供给式 dashboard）指的是通过配置文件、API 或 Git 同步（Grafana 的 provisioning 机制）自动加载的 dashboard，而非用户在 UI 里手工创建的。这类 dashboard 在 UI 中是只读的——你的修改会在下次同步时被覆盖，所以文中强调"要么把迁移后的 JSON 回写到源头，要么在源头手动改"。这也是"配置即代码"（config as code）模式下排查问题时的常见陷阱。

> 💡 **译注**：`detect-angular-dashboards` 这类工具之所以必要，是因为 Grafana 实例里的 dashboard 数量往往成千上万，而"是否依赖 Angular 插件"这一信息编码在 dashboard JSON 的 `panels[].type` 与 `type` 字段里，靠人工翻页面不现实。它通过 Grafana 的搜索 API 遍历 dashboard 并比对插件 type 清单，属于典型的"迁移前摸底"脚本。
