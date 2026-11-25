# Grafana Cloud 更新：重新设计的仪表盘过滤器、更多 RBAC 用法等

> 原文标题：Grafana Cloud updates: redesigned dashboard filters, more ways to use RBAC, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-redesigned-dashboard-filters-more-ways-to-use-rbac-and-more/
> 发布日期：2024-11-14

---


## 核心要点

- 2024 年 11 月 25 日至 2024 年 12 月 2 日
- 2024 年 12 月 19 日至 2025 年 1 月 2 日
- 从 Grafana 11.3 起，你不必再眯着眼看了——直接 inspect 那个单元格！
- Bar gauge 可视化现在支持 legend，这一更新延续了我们统一 legend 并让它可用于更多面板的努力
- 在 Inspect value 抽屉中新增了两个标签页：Plain text 与 Code editor

## 导读

我们持续在 Grafana Cloud 中推出有用的更新和有趣的功能——Grafana Cloud 是由开源 Grafana LGTM Stack 驱动的全托管可观测性平台（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）。（全文分 4 个小节展开。）

---

以防你错过了，这里是我们每月对 Grafana Cloud 最新最强更新的汇总。你也可以在我们的 [Grafana Cloud 新特性文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt)中了解我们为 Grafana Cloud 添加的所有功能。

如果你还不是 Grafana Cloud 用户，[立即注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号！用我们慷慨的 Cloud Free 免费套餐，你可以免费试用这里提到的任何功能（以及更多）。

## 仪表盘与可视化的改进

本月我们分享一些新功能，让 Grafana Cloud 用户更容易处理仪表盘过滤器，在使用 correlation 时更灵活，等等。

### 重新设计的仪表盘过滤器

在 Grafana Cloud 中创建仪表盘过滤器现在是一个更顺畅、更快速的过程（需要点击的次数更少）。

我们[重新设计了过滤器](https://grafana.com/docs/grafana-cloud/whats-new/2024-10-28-redesigned-filters-for-dashboards/?pg=blog&plcmt=body-txt)，让它在你仪表盘上更显眼，同时让基于同一个 ad hoc filter 变量的过滤器之间的关系更清晰。在新设计中，你可以点击 **filter** 字段的任意位置开始创建过滤器，Grafana 会自动识别你正在设置过滤器的哪一部分。

另一个显著的更新是，借助新的**多选操作符**，label 现在可以有多个值。

要试用这些重新设计的过滤器，请启用 `newFiltersUI` 功能开关。

### Bar gauge 可视化支持 legend

Bar gauge 可视化现在支持 legend，这一更新延续了我们统一 legend 并让它可用于更多面板的努力。你可以在**面板**选项的 **Legend** 区域自定义 legend。

你还可以隐藏每个 bar gauge 中的名称，因为它们与 legend 重复。做法是在 **Name placement** 选项中选择 **Hidden**。

### 自动格式化的表格单元格值

在紧凑的表格里扫读很长的 JSON 片段或堆栈跟踪是很痛苦的。从 [Grafana 11.3](https://grafana.com/blog/2024/10/23/grafana-11.3-release-all-the-new-features/?pg=grafana-cloud-updates-redesigned-dashboard-filters-more-ways-to-use-rbac-and-more&plcmt=in-text) 起，你不必再眯着眼看了——直接 inspect 那个单元格！我们改进了表格可视化中的值检查体验，在 **Inspect value** 抽屉中新增了两个标签页：**Plain text** 与 **Code editor**。

打开 **Cell inspect value** 开关后，点击单元格中的 **inspect** 图标即可打开抽屉。Grafana 会自动识别单元格中的数据类型，并打开抽屉并显示对应的标签页。额外的好处：你可以在两个标签页之间来回切换。

更多信息请查看我们的[表格文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt#cell-value-inspect)。

### 在 Explore 中为 external URL 添加 correlation

在 Grafana 中，[correlation](https://grafana.com/docs/grafana/latest/administration/correlations/?pg=blog&plcmt=body-txt) 是一种在数据源之间建立链接的方式——例如点击日志行里的客户 ID，在 Explore 中打开该客户的 Salesforce 查询。过去，生成的链接只能从一个查询指向另一个查询，也就是说某个查询的结果只能生成链接去打开另一个 Explore 面板并展示其他查询结果。

现在你可以创建链接到 external URL 的 correlation。例如，你可以把那个客户 ID 直接链接到 Salesforce 本身，只需把客户 ID 插入 URL。格式遵循 Grafana 使用变量的标准格式，就像[数据链接](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=blog&plcmt=body-txt)里那样。

## 插件 RBAC

插件现在可以利用 [Grafana 的角色基于访问控制](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/?pg=grafana-cloud-updates-redesigned-dashboard-filters-more-ways-to-use-rbac-and-more&plcmt=in-text#about-rbac)（RBAC），让插件开发者可以定义角色和权限，以控制对[路由](https://grafana.com/developers/plugin-tools/how-to-guides/data-source-plugins/add-authentication-for-data-source-plugins?pg=grafana-cloud-updates-redesigned-dashboard-filters-more-ways-to-use-rbac-and-more&plcmt=in-text)的访问。

要定义角色及其默认分配，你可以在 `plugin.json` 文件中添加 `roles` 段。Grafana 之后会自动注册这些角色，并把它们分配给对应的基础角色：`Viewer`、`Editor`、`Admin` 和 `Grafana Admin`。

如果你想测试并进一步探索插件 RBAC，可参考这个[插件示例](https://github.com/grafana/grafana-plugin-examples/blob/main/examples/app-with-rbac/README.md)作为指引。你也可以查看[我们的文档](https://grafana.com/docs/grafana-cloud/whats-new/2024-10-21-rbac-for-plugins/?pg=blog&plcmt=body-txt)了解更多。

## Grafana Alerting 中通知的 RBAC

说到 RBAC，管理员现在可以通过角色基于访问控制（RBAC）管理 contact point、mute timing 和通知模板。你现在可以用权限或固定角色来选择谁可以创建、编辑和读取 contact point、mute timing 和通知模板。

对于 mute timing 和通知模板，你可以授予所有用户全部权限或完全不授予权限。对于 contact point，你可以把权限扩展到单个 contact point，或将其限制在单个 contact point。

该功能目前在 Grafana Cloud 中处于公开预览阶段。要了解更多，请参阅我们的[技术文档](https://grafana.com/docs/grafana/latest/alerting/set-up/configure-rbac/?pg=blog&plcmt=body-txt)。

## Grafana 假日季发布冻结

每年我们会实行两次发布冻结以配合假日季。今年 Grafana Cloud 的发布冻结将落在：

- **2024 年 11 月 25 日至 2024 年 12 月 2 日**
- **2024 年 12 月 19 日至 2025 年 1 月 2 日**

在这些时间段内不会执行任何计划内发布。不过这并不适用于运营事故或安全事件过程中可能需要的变更。

你可以在这篇[博客文章](https://grafana.com/blog/2024/11/08/grafana-release-cycle-end-of-year-update/?pg=grafana-cloud-updates-redesigned-dashboard-filters-more-ways-to-use-rbac-and-more&plcmt=in-text)中了解更多。

下图示意本次更新的四类能力分别作用在哪一层：

```
  ┌──────────────── 用户体验层 ─────────────────┐
  │  仪表盘过滤器重设计（newFiltersUI）          │
  │   · 点击即建，自动识别字段                   │
  │   · multi-select 操作符                      │
  │  bar gauge legend / 表格 Inspect value 分页  │
  └────────────────────┬────────────────────────┘
                       │
  ┌────────────────────▼────────────────────────┐
  │  数据关联层                                  │
  │  correlation → 查询到查询 / 查询到 external URL│
  └────────────────────┬────────────────────────┘
                       │
  ┌────────────────────▼────────────────────────┐
  │  权限与治理层                                │
  │  插件 RBAC（plugin.json 的 roles 段）        │
  │  Alerting 通知 RBAC（contact point 粒度）    │
  └─────────────────────────────────────────────┘
```

> 💡 **译注**：插件 RBAC 这段的关键是 `plugin.json` 里的 `roles` 段——它把「插件自己定义的权限点」注册进 Grafana 的 RBAC 体系，再映射到 `Viewer`/`Editor`/`Admin` 这些基础角色上。好处是插件不必自建一套授权模型，就能复用组织级的角色分配；而路由级的粒度意味着同一个插件里的不同 API 端点可以有不同权限要求。注意与后面 Alerting 通知 RBAC 的区别：后者限制的是「谁能改通知配置」，前者限制的是「谁能调插件接口」。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- 2024 年 11 月 25 日至 2024 年 12 月 2 日
- 2024 年 12 月 19 日至 2025 年 1 月 2 日
- 从 Grafana 11.3 起，你不必再眯着眼看了——直接 inspect 那个单元格！

**行文脉络**

- 仪表盘与可视化的改进
- 插件 RBAC
- Grafana Alerting 中通知的 RBAC
- Grafana 假日季发布冻结

*（本段由正文结构与核心要点自动整理。）*
