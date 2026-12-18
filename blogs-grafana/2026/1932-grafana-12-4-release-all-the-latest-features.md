# Grafana 12.4 发布：更快更易的数据可视化、observability as code 更新，以及更多

> 原文标题：Grafana 12.4 release: faster and easier data visualization, observability as code updates, and more
> 原文链接：https://grafana.com/blog/grafana-12-4-release-all-the-latest-features/
> 发布日期：2026-02-25

---


## 核心要点

- 更快扩展（Scale faster）：相比仅使用 SAML 的客户，SCIM 的早期采用者在 90 天内看到更多活跃用户，因为消除了手工摩擦，加速了平台采用
- Zabbix data source for Grafana 6.1 版来了，提供了更广的分享能力与更好的稳定性，带来更顺畅的监控体验
- 今天就来下载 Grafana 12.4，或者注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费层以及适用于各种场景的套餐
- 随着 Grafana 12.4 中转为正式可用，我们消除了"首次登录"这个瓶颈
- 下图汇总 12.4 各部分改动的分布

## 导读

最后，Grafana 新增了两个时间范围的键盘快捷键。输入 `t+` 放大到当前时间范围的一半，相反输入 `t-` 缩小到当前时间范围的两倍。（全文分 7 个小节展开。）

---

时间范围的平移与缩放适用于所有支持时间序列数据的可视化：

- Candlestick
- Heatmap
- State timeline
- Status history
- Time series

## 更高效、更灵活的日志探索

Grafana 12.4 为日志数据探索提供了新的、更可定制的选项，对使用 OpenTelemetry 或 Grafana Logs Drilldown 免查询应用（queryless app）的团队尤其有用。

### OpenTelemetry 日志行的增强显示

*在所有 Grafana 版本中为实验性功能*

Grafana 现在为浏览 OpenTelemetry 日志行提供了更智能的默认展示，针对 OTel 组织日志数据的方式做了优化。

OpenTelemetry 日志生产者发送时，log body 里的信息更少，更多数据以 structured metadata 的形式呈现，也就是 resource attributes、log fields 与 log attributes 的键值对。此前，这些信息中有许多只有在展开日志行时才可见，导致重要上下文容易被错过。

现在，Grafana 会识别 OTel 日志行，并直接在日志视图中呈现相关元数据。总体而言，这一改动让 OpenTelemetry 日志更易浏览、更快理解，默认就更有用，在高基数或高度结构化的日志环境中尤其明显。

更多信息参见我们的[新特性页面](https://grafana.com/whats-new/2026-01-05-enhanced-display-for-opentelemetry-log-lines/?pg=grafana-12-4-release-all-the-latest-features&plcmt=in-text)。

### Logs Drilldown 更新

*在所有 Grafana 版本中为公开预览*

使用 Grafana Logs Drilldown，你无需编写 LogQL 查询即可可视化与探索日志。作为我们 Grafana Drilldown 系列应用（免查询、点选式数据探索）的一部分，Logs Drilldown 现在允许你：

- **配置默认列**：你现在可以直接在插件配置页为 Logs Drilldown [配置默认列](https://grafana.com/whats-new/2026-02-13-default-columns-configuration-for-logs-drilldown/?pg=blog&plcmt=body-txt)。这让管理员能基于所选标签集合定义默认显示哪些字段（或列），确保用户立刻看到与其场景最相关的信息。
- **保存并恢复日志探索**：你现在可以在 Logs Drilldown 中[保存一次日志探索](https://grafana.com/whats-new/2026-02-13-save-and-resume-log-explorations-in-logs-drilldown/?pg=blog&plcmt=body-txt)，之后回来继续。保存的探索包含你当时生效的筛选条件，因此不必每次调查问题时重建同一个视图。

请查阅我们的[技术文档](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/logs/?pg=blog&plcmt=body-txt)以了解更多 Logs Drilldown 内容。

## 身份与访问管理增强

下面介绍一些最新特性，帮你加固 Grafana 环境并管理用户访问。

### SCIM 用户与团队同步

*在 Grafana Cloud 与 Grafana Enterprise 中正式可用*

你现在可以直接从身份提供方（IdP）自动化整个用户生命周期与团队结构。

我们去年以公开预览形式[引入了 SCIM](https://grafana.com/blog/introducing-scim-provisioning-in-grafana-enterprise-grade-user-management-made-simple/?pg=grafana-12-4-release-all-the-latest-features&plcmt=in-text)，随着 Grafana 12.4 中转为正式可用，我们消除了"首次登录"这个瓶颈。这让集中式运维者能在用户打开应用之前就完成账号的创建、配置与安全设定。

不必再管理复杂的同步管道、也不必等用户登录后才分配权限，你现在可以在几分钟内构建、测试并扩展整个工程组织结构。关键收益包括：

- **即刻入职（Onboard instantly）**：用户与团队在被加入 IdP 的那一刻就被创建，从而可以在 IRM 等工具中立即完成配置。
- **自动化撤销（Automate deprovisioning）**：用户在 IdP 中被停用的那一秒就自动回收席位、立即移除访问，让人安心。
- **更快扩展（Scale faster）**：相比仅使用 SAML 的客户，SCIM 的早期采用者在 90 天内看到更多活跃用户，因为消除了手工摩擦，加速了平台采用。

了解更多，请查阅我们的[文档](https://grafana.com/docs/grafana/next/setup-grafana/configure-access/configure-scim-provisioning/?pg=blog&plcmt=body-txt)和[这篇博客](https://grafana.com/blog/the-grafana-cloud-identity-blueprint-balancing-security-and-scale/?pg=grafana-12-4-release-all-the-latest-features&plcmt=in-text)。

### Saved queries 的 RBAC

*在 Grafana Cloud 与 Grafana Enterprise 中为公开预览*

[Saved queries](https://grafana.com/blog/faster-more-collaborative-data-exploration-introducing-saved-queries-in-grafana-cloud/?pg=grafana-12-4-release-all-the-latest-features&plcmt=in-text)——Grafana 中让查询易于保存、分享和复用的功能——现在[支持基于角色的访问控制（RBAC）](https://grafana.com/whats-new/2026-02-17-role-based-access-control-for-saved-queries/?pg=blog&plcmt=body-txt)，为团队提供了更清晰、更安全的查询分享与管理方式。

提供两个自定义角色：

- **Writer**：创建、更新和删除 saved queries
- **Reader**：复用已有的 saved queries

这取代了此前按查询设置分享勾选框的做法，改为一致的、基于角色的权限，让协作编辑 saved queries 更容易，同时不会带来意外改动的风险。

了解更多，请查阅 saved queries [文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/?pg=blog&plcmt=body-txt/#saved-queries)。

## 扩展 Grafana：数据源更新

我们相信，无论数据存放在哪里，你都应该能查询并可视化它。因此我们一直在扩展和增强 Grafana 的数据源阵容。

下面是最新更新。

### Zabbix data source for Grafana 新版本

*在所有 Grafana 版本中正式可用*

[Zabbix data source for Grafana](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/?pg=blog&plcmt=body-txt) 6.1 版来了，提供了更广的分享能力与更好的稳定性，带来更顺畅的监控体验。

关键更新包括：

- **把仪表盘分享给任何人**：你现在可以在外部分享面向 Zabbix 的 Grafana 仪表盘，无需接收方拥有你的 Grafana 组织访问权限。

- **更强的稳定性与性能**：新的查询护栏（query guardrails）会在查询可能超出 Zabbix API 限制时主动给出警告，帮你避免性能退化与意外的资源消耗。你还可以在配置中显式设置查询超时，防止长时间运行的查询影响系统。

- **用 host tags 做细粒度筛选**：你现在可以在 Grafana 的 Zabbix 查询中直接使用 Zabbix host tags，从而实现更细粒度、更灵活的数据筛选与可视化。

关于 Zabbix 数据源的更多内容见我们的[文档](https://grafana.com/docs/plugins/alexanderzobnin-zabbix-app/latest/?pg=blog&plcmt=body-txt)。

### Google Sheets 数据源的默认表格

*在所有 Grafana 版本中正式可用*

你现在可以在创建 Google Sheets 数据源时[设置一个默认表格](https://grafana.com/whats-new/2026-02-06-default-spreadsheets-in-the-google-sheets-data-source/?pg=blog&plcmt=body-txt)，从而在该数据源被使用时自动可用。这意味着不必反复选择同一个文件，你可以定义一次，然后在仪表盘、面板和查询中复用。

结果是常见场景的工作流更顺畅，比如在共享表格中跟踪 KPI、可视化运营检查清单，或基于协作维护的数据构建内部仪表盘。

想更多了解面向 Grafana 的 Google Sheets 数据源，请访问我们的[文档](https://grafana.com/docs/plugins/grafana-googlesheets-datasource/latest/?pg=blog&plcmt=body-txt)。

## 进一步了解 Grafana

关于 Grafana 所有新特性的详尽清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v12-4/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新特性的体验、讨论最佳实践，并探索把这些更新融入工作流的创意方式。你的洞察与用例对丰富 Grafana 生态极有价值。

## 升级到 Grafana 12.4

今天就来下载 [Grafana 12.4](https://grafana.com/grafana/download/12.4.0?pg=blog&plcmt=body-txt)，或者注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费层以及适用于各种场景的套餐。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为想从更早版本升级的用户提供了分步说明，确保平稳过渡。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-12-4-release-all-the-latest-features&plcmt=in-text)致以衷心感谢！

你们的贡献——从 pull request 到宝贵的反馈——对持续增强 Grafana 至关重要。你们的热情与投入激励着 Grafana Labs 不断创新并提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)** 是上手 metrics、logs、traces、仪表盘等能力最简单的方式。我们提供慷慨的永久免费层以及适用于各种场景的套餐。* *[现在就免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图汇总 12.4 各部分改动的分布：

```
  Grafana 12.4
  ├─ 可视化体验
  │   ├─ 时间范围平移/缩放快捷键（t+ / t-）
  │   └─ 适用 candlestick/heatmap/state timeline/
  │       status history/time series
  ├─ 日志探索
  │   ├─ OTel 日志行结构化元数据直出（实验性）
  │   └─ Logs Drilldown：默认列 + 保存探索（预览）
  ├─ 身份与访问
  │   ├─ SCIM 用户/团队同步（GA）
  │   └─ Saved queries RBAC：Writer / Reader（预览）
  └─ 数据源
      ├─ Zabbix 6.1：外部分享/查询护栏/host tags
      └─ Google Sheets：默认表格
```

> 💡 **译注**：这一版有三处值得留意。其一，OTel 日志的"增强显示"解决的是 OTel 日志语义带来的展示错位——OTel 倾向把上下文放进 structured metadata 而不是 body，旧的日志视图只渲染 body，于是大量有用信息被折叠在展开层；识别 OTel 日志行并直出元数据，本质是让 UI 匹配数据模型。其二，SCIM 转为 GA 的实际意义是消除了"首次登录"依赖：用户被加入 IdP 时即被创建，因此可以在其首次登录前完成配置，这也是"90 天内活跃用户更多"的原因。其三，Saved queries 从"按查询分享勾选框"改为 Writer/Reader 角色，属于权限模型收敛，迁移时需检查既有分享关系是否被等价映射。

---

## 总结

**关键结论**

- 更快扩展（Scale faster）：相比仅使用 SAML 的客户，SCIM 的早期采用者在 90 天内看到更多活跃用户，因为消除了手工摩擦，加速了平台采用
- Zabbix data source for Grafana 6.1 版来了，提供了更广的分享能力与更好的稳定性，带来更顺畅的监控体验
- 今天就来下载 Grafana 12.4，或者注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费层以及适用于各种场景的套餐

**行文脉络**

- 更高效、更灵活的日志探索
- 身份与访问管理增强
- 扩展 Grafana：数据源更新
- 进一步了解 Grafana
- 加入 Grafana Labs 社区
- 升级到 Grafana 12.4
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
