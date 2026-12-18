# Grafana 10.2.3 发布：新功能与破坏性变更

> 原文标题：Grafana 10.2.3 release: new features and breaking changes
> 原文链接：https://grafana.com/blog/grafana-10-2-3-release-new-features-and-breaking-changes/
> 发布日期：2024-01-09

---


## 核心要点

- 2023 年 12 月 18 日，我们在 Grafana 10.2.3 补丁版本中无意间引入了一些新功能和两项轻微的破坏性变更
- 这些变更原本是为 Grafana 10.3 准备的 —— 我们计划本月晚些时候发布 —— 但由于我们发布流程中的一个失误，这些提交被提前合并进了 10.2.3 的发布分支
- 因为 Grafana 10.2.3 引入的变更比典型补丁版本更多，所以存在比预期更多 bug 的风险
- 更新 field override。Issue 76899
- 在 panel.json 或 dashboard.json 中把该时间字段编辑为用于 transformation 的 Time。Issue 76641

## 导读

2023 年 12 月 18 日，我们在 [Grafana 10.2.3 补丁版本](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)中无意间引入了一些新功能和两项轻微的破坏性变更。这些变更原本是为 Grafana 10.3 准备的 —— 我们计划本月晚些时候发布 —— 但由于我们发布流程中的一个失误，这些提交被提前合并进了 10.2.3 的发布分支。（全文分 3 个小节展开。）

---

因为 Grafana 10.2.3 引入的变更比典型补丁版本更多，所以存在比预期更多 bug 的风险。但我们决定保留这个版本，以避免打断流水线或 Docker tag，同时也因为这些新功能和破坏性变更已经在 Grafana Cloud 中发布并测试了数周。

不过，请务必查看 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md#breaking-changes) 中的新功能与破坏性变更，并**把升级到 10.2.3 补丁版本当作升级一个小版本对待**。破坏性变更尤其值得注意，下面列出。

## Grafana 10.2.3：破坏性变更

### Transformations

在使用 extract fields transformation 的 panel 中，如果某个被提取出的名字与已存在的字段冲突，被提取的字段会被重命名。Issue [#77569](https://github.com/grafana/grafana/issues/77569)

如果你使用 Table 可视化，你可能会在 panel 中看到一些不一致。我们更新了表格列的命名方式。这可能影响字段变换和/或字段覆盖（field override）。要解决它，可以：

- 更新你正在使用的 transformation
- 更新 field override。Issue [#76899](https://github.com/grafana/grafana/issues/76899)

使用带 Time 字段的 transformations 的用户可能会发现 transformation 不工作了。那些 transformation 损坏的 panel 会渲染失败。这是因为我们改变了字段键（field key）。相关 PR：[#69865](https://github.com/grafana/grafana/pull/69865)。要解决它，可以：

- 删除受影响的 panel 并重新创建
- 重新选择 Time 字段
- 在 panel.json 或 dashboard.json 中把该时间字段编辑为用于 transformation 的 Time。Issue [#76641](https://github.com/grafana/grafana/issues/76641)

### 数据源权限

以下数据源权限 endpoint 已被移除：

- GET /datasources/:datasourceId/permissions
- POST /api/datasources/:datasourceId/permissions
- DELETE /datasources/:datasourceId/permissions
- POST /datasources/:datasourceId/enable-permissions
- POST /datasources/:datasourceId/disable-permissions

请改用以下 endpoint：

- GET /api/access-control/datasources/:uid 用于列出数据源权限
- POST /api/access-control/datasources/:uid/users/:id、POST /api/access-control/datasources/:uid/teams/:id 和 POST /api/access-control/datasources/:uid/buildInRoles/:id 用于添加或移除数据源权限

如果你使用 Terraform 的 Grafana provider 来管理数据源权限，你需要把 provider 升级到 [2.6.0 版本](https://registry.terraform.io/providers/grafana/grafana/2.6.0/docs)或更新，以确保数据源权限的 provisioning 继续工作。Issue [#5880](https://github.com/grafana/grafana-enterprise/pull/5880)

## Grafana 10.2.3：新功能

我们会在 1 月晚些时候发布的 10.3 博文中分享更多关于最新 Grafana 功能的细节。在那之前，这里快速概览一些你可以在 Grafana 10.2.3 中试用的新功能：

### Grafana Enterprise 中的新功能

如果你在 Grafana Enterprise 中允许匿名访问，现在你可以看到有多少设备、哪些设备访问了你的实例。详见 [Grafana 文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/grafana/?pg=blog&plcmt=body-txt#anonymous-devices)。

### Azure Monitor 数据源中的 dashboard

[Azure Monitor 数据源](https://grafana.com/docs/grafana/latest/datasources/azure-monitor/?pg=blog&plcmt=body-txt)现在包含一组新的默认 dashboard，这要感谢 Microsoft 的 [yves-chan](https://github.com/yves-chan) 的贡献。[查看详情](https://github.com/grafana/grafana/issues/75916)，并在[数据源配置](https://grafana.com/docs/grafana/latest/administration/data-source-management/?pg=grafana-10-2-3-release-new-features-and-breaking-changes&plcmt=in-text#data-source-management)页面的 Dashboards 标签中找到这些默认 dashboard。

### 最新的 Grafana 数据可视化能力

我们对 Grafana 的数据可视化体验做了不少改进：

- **把数据变换应用到 annotation 数据上。**例如，你现在可以配置 exemplar 数据如何在 tooltip 中显示。[了解更多](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt#data-visualization-quality-of-life-improvements)。
- **在 time series 与 state timeline 可视化中绘制 enum 值。**当你想可视化系统的状态时会很有用，例如某个服务的状态或某台设备的健康状况。例如，你可以用这个功能把服务状态可视化为 ON、STANDBY 或 OFF。[了解更多](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt#plot-enum-values-in-your-time-series-and-state-timeline-visualizations)。
- **改进的 tooltip。**作为标准化倡议的一部分，我们统一了 tooltip 架构，让各 panel 有一致的用户体验。tooltip 包含颜色指示、时间统一性以及对长 label 更好的支持等功能。[了解更多](https://grafana.com/docs/grafana-cloud/whats-new/?pg=blog&plcmt=body-txt#improved-tooltips-in-visualizations)。
- **用 transformation 做回归分析。**这个功能增加了一个 transformation，可以对 X/Y 数据拟合一个数学函数。[了解更多](https://github.com/grafana/grafana/pull/78457)。

### Grafana 托管告警更新

对于 Grafana 托管的告警，Opsgenie contact point 已扩展，让用户可以选择为自己的集成填写 responder 信息。Responder 告诉 Opsgenie 根据其升级策略与路由规则，告警应该通知谁。[查看详情](https://github.com/grafana/grafana/issues/77159)。

## 进一步了解 Grafana 10.2.3

Grafana 10.2.3 的完整变更列表请参考 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)。

今天就可以下载 [Grafana 10.2.3](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt)。关于如何升级你当前的 Grafana 环境，请参考我们的[升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)。

下图示意这次「补丁版本意外夹带了小版本内容」的成因与影响范围：

```
  正常发布流程
  ┌──────────────┐        ┌──────────────┐        ┌──────────────┐
  │ 10.3 分支     │───────▶│ 10.3 测试     │───────▶│ 10.3 发布     │
  │ (新功能/破坏)  │        │              │        │              │
  └──────────────┘        └──────────────┘        └──────────────┘

  本次实际发生
  ┌──────────────┐
  │ 10.3 分支     │──┐
  │ (新功能/破坏)  │  │  发布流程失误
  └──────────────┘  │  commit 提前合入
                    ▼
  ┌──────────────┐        ┌──────────────┐
  │ 10.2.3 分支   │───────▶│ 10.2.3 发布   │
  │ 意外带上 10.3 │        │ 按小版本对待   │
  └──────────────┘        └──────────────┘

  影响面
  ├─ Transformations：字段命名 / 字段键变化 → 部分 panel 渲染失败
  ├─ 数据源权限：旧 endpoint 移除 → 需改 API 或升级 Terraform provider
  └─ 其他：已随 Grafana Cloud 灰度数周，故保留该版本
```

保守的做法是把 10.2.3 当成一个小版本来验证，而不是当成一次无风险的补丁更新。

> 💡 **译注**：语义化版本里补丁位（patch）本应只含 bug 修复，所以运维侧通常会放心地自动升级补丁版本。这次事件破坏了这个隐含契约 —— 因此 Grafana 官方特意提示「treat the upgrade as a minor version」。文中提到的 Grafana Cloud 已灰度数周，是官方敢于保留该版本的主要理由：变更在托管环境中已被验证，但自建用户的升级习惯未必与之匹配。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 2023 年 12 月 18 日，我们在 Grafana 10.2.3 补丁版本中无意间引入了一些新功能和两项轻微的破坏性变更
- 这些变更原本是为 Grafana 10.3 准备的 —— 我们计划本月晚些时候发布 —— 但由于我们发布流程中的一个失误，这些提交被提前合并进了 10.2.3 的发布分支
- 因为 Grafana 10.2.3 引入的变更比典型补丁版本更多，所以存在比预期更多 bug 的风险

**行文脉络**

- Grafana 10.2.3：破坏性变更
- Grafana 10.2.3：新功能
- 进一步了解 Grafana 10.2.3

*（本段由正文结构与核心要点自动整理。）*
