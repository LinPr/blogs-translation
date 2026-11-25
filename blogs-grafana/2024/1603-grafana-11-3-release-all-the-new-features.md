# Grafana 11.3 发布：Scenes 驱动的仪表盘、可视化与面板更新，以及更多

> 原文标题：Grafana 11.3 release: Scenes-powered dashboards, visualization and panel updates, and more
> 原文链接：https://grafana.com/blog/grafana-11-3-release-all-the-new-features/
> 发布日期：2024-10-24

---

## 核心要点

- Grafana 11.3 来了，它标志着 Scenes 驱动的仪表盘正式 GA，也为我们对 Grafana 仪表盘未来的设想奠定了地基
- [Grafana 11.3：立即下载！
- 1. View 模式与 Edit 模式，让你高效穿行于仪表盘编辑流程，轻松访问添加面板、修改设置等选项
- 2. Template variables 与时间范围选择器在滚动仪表盘时会一直保持可见

## 导读

Grafana 11.3 来了，它标志着 Scenes 驱动的仪表盘正式 GA，也为我们对 Grafana 仪表盘未来的设想奠定了地基；[Grafana 11.3：立即下载！；](https://grafana.com/grafana/download/11.3.0/?pg=blog&plcmt=body-txt)。全文分 12 个小节展开。

---

> 说明：自 2025 年 2 月 20 日起，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

铺红毯吧！[Grafana 11.3 来了](https://grafana.com/grafana/download/11.3.0/?pg=blog&plcmt=body-txt)，它标志着 Scenes 驱动的仪表盘正式 GA，也为我们对 Grafana 仪表盘未来的设想奠定了地基。

不过当前形态的 Grafana 仪表盘本来就已经很不错了。仪表盘体验有所改进，包括借助新的 **Actions** 选项，在许多可视化里从任意 canvas 元素触发 API 调用。此外还有面向 Grafana 托管告警的 recording rule，以及所有人都能开始使用 Explore Logs——它是 Grafana 中 [Explore apps 套件](https://grafana.com/blog/2024/10/22/from-multi-line-queries-to-no-code-investigations-meeting-grafana-users-where-they-are/?pg=grafana-11-3-release-all-the-new-features&plcmt=in-text)的一部分，在 [ObservabilityCON](https://grafana.com/blog/2024/09/24/observabilitycon-2024-announcements/?pg=grafana-11-3-release-all-the-new-features&plcmt=in-text) 上亮相，能快速、轻松地从你的数据中提取洞察——完全不需要复杂的查询语言。

[Grafana 11.3：立即下载！](https://grafana.com/grafana/download/11.3.0/?pg=blog&plcmt=body-txt)

以下是本次 Grafana 发布的一些亮点。如果你想了解本次所有变更的更多细节，请查阅 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 或 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-3/?pg=blog&plcmt=body-txt)。

## Scenes 驱动的 Grafana 仪表盘

*在 Grafana 所有版本中 Generally available*

Grafana 仪表盘的架构已迁移到 Scenes 库，它为你带来更稳定、更动态、更灵活的仪表盘。以下是 Grafana 仪表盘立刻可见的四项改进：

1. **View 模式与 Edit 模式**，让你高效穿行于仪表盘编辑流程，轻松访问添加面板、修改设置等选项。
2. **Template variables 与时间范围选择器**在滚动仪表盘时会一直保持可见。这是一个[社区长期呼吁的功能](https://github.com/grafana/grafana/issues/11166)，我们非常高兴能把它交付出来！
3. Grafana URL 中的**时区参数**，让共享仪表盘时可以指定时区。有了新的时区 URL 参数 `tz`，你能确保接收者看到的是按预期时区渲染的仪表盘，而不管他本地设置是什么。
4. **[Kiosk 模式](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/use-dashboards/?pg=blog&plcmt=body-txt#dashboard-feature-overview)**在播放 playlist 或全屏展示仪表盘时会显示仪表盘控件。如果你希望在 playlist 播放期间隐藏部分或全部控件，新的配置项让你可以选择播放时显示哪些控件。

想了解更多，请阅读我们的[仪表盘文档](https://grafana.com/docs/grafana/latest/dashboards/?pg=blog&plcmt=body-txt)。关于上述改进与已知限制的更多细节，请见 Grafana 11.3 的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-3/?pg=blog&plcmt=body-txt#scenes-powered-dashboards-are-generally-available)。

## 可视化与 Grafana 仪表盘的新内容

### 表格单元格值自动格式化

*在 Grafana 所有版本中 Generally available*

在紧凑的表格里扫读长 JSON blob 或堆栈跟踪确实费劲。从 11.3 起，你不用再眯眼睛了——直接查看那个单元格吧！我们改进了表格可视化中的 inspect value 体验，在 **Inspect value** 抽屉里新增了标签页：**Plain text** 与 **Code editor**。

当 **Cell inspect value** 开关打开后，点击单元格里的 inspect 图标就会打开抽屉。Grafana 会自动识别单元格中的数据类型，并以对应标签页打开抽屉。额外好处：你可以在标签页之间来回切换。

更多信息请查阅我们的[表格文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt#cell-value-inspect)。

### Canvas 面板及其他可视化中的 Actions

*在 Grafana 所有版本中 Experimental*

我们更新了 canvas 面板，现在你可以给 canvas 元素添加动作，例如在 GitHub 里开 issue，或调用任意 API。**Selected element** 配置里现在有 **Data links and actions** 区块，可以在其中为元素添加动作。每个动作都可以配置为调用某个 API endpoint。

动作还可以配置为单击即触发。要启用这个能力，在 **Selected element** 的 data links and actions 选项中，于 **One-click** 区块里选择 **Action**。

如果一个元素有多个动作，列表中第一个动作具有单击触发能力。你也可以通过拖放来调整动作在 tooltip 中的显示顺序。

以下这些[可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)也增加了 actions 能力：

- Bar chart
- Candlestick
- Heatmap
- State timeline
- Status history
- Time series
- Trend
- XY chart

想试用这个功能，请启用 `vizActions` feature toggle。想了解更多，请阅读我们的 [canvas 面板文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)。

### Bar gauge 可视化支持图例

*在 Grafana 所有版本中 Generally available*

Bar gauge 可视化现在支持图例，这体现了我们持续在做的努力：把图例标准化，并让更多面板可用。你可以进入面板选项的 **Legend** 区块自定义图例。

你也可以隐藏每个 bar gauge 里的名称，因为它们与图例重复。要做到这点，在 **Name placement** 选项里选 **Hidden**。

关于图例选项的更多内容，请参考我们的[可视化文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/bar-gauge/?pg=blog&plcmt=body-txt#legend-options)。

### 一次对多个数值字段施加二元运算转换

*在 Grafana 所有版本中 Generally available*

当你用 **Add field from calculation** 转换设置二元运算时（例如把每一列除以某个值），现在有了新的 **All number fields** 选项可选。你可以用它同时对多个数值字段施加数学运算符。当你在缩放或平移包含多个动态命名字段的数据时，这个功能特别有用——它让转换能处理未知的字段名。

想了解更多，请深入阅读我们的[转换文档](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt#add-field-from-calculation)。

## Explore Logs 默认可用

*在 Grafana 所有版本中 Generally available*

用 Explore Logs，你可以可视化并探索日志来做排障，而无需写任何查询。现在发现日志量尖峰、过滤日志、定位有问题的日志行，比以往更容易。

在 Grafana 11.3 中，Explore Logs 会自动安装到所有自建实例。你现在可以把 Explore Logs 与 [Explore Metrics](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=grafana-11-3-release-all-the-new-features&plcmt=in-text#explore-metrics) 一起使用，不必再手动安装。

这由 Grafana 配置中的 `preinstall` [配置参数](https://github.com/grafana/grafana/blob/9ece88d5852dceb90f83271e66902eece24f908f/conf/defaults.ini#L1748)控制。

想了解 Explore Logs 如何工作，请参考[文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/?pg=blog&plcmt=body-txt)。

## 为外部 URL 添加 Correlations

*在 Grafana 所有版本中 Generally available*

你可以用 Correlations 在数据源之间建立链接——例如点击日志行里的 customer ID，在 Explore 中打开针对该客户的 Salesforce 查询。此前，生成的链接只能是一个查询指向另一个查询，也就是说某个查询的结果只能生成「打开另一个 Explore 面板并带入其他查询结果」的链接。

现在你可以创建指向任意 URL 的 correlation。例如，你可以把那个 customer ID 直接链接到 Salesforce 本身，只要把 customer ID 插入 URL。格式遵循 Grafana 使用变量的标准写法，与 [data links](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=blog&plcmt=body-txt) 中一致。

关于这个功能的全部内容，请阅读我们的 [correlations 文档](https://grafana.com/docs/grafana/latest/administration/correlations/?pg=grafana-11-3-release-all-the-new-features&plcmt=in-text)。

## Grafana Alerting：最新更新

### 告警规则创建中简化的查询区块

*在 Grafana 所有版本中 Generally available*

在 Grafana 11.3 中，创建 Grafana 托管告警规则时，你可以使用简化版的查询与告警条件步骤。默认选项用一个更清爽的表头和单个查询与条件来精简规则创建流程。对更复杂的规则，切到高级选项即可添加多个查询与表达式。

要在 Grafana OSS 与 Grafana Enterprise 中使用这个功能，你必须启用 `alertingQueryAndExpressionsStepMode` feature toggle。更多内容见我们的[告警文档](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=blog&plcmt=body-txt)。

### Grafana Alerting 中通知的基于角色的访问控制

*在 Grafana Enterprise 与 Grafana Cloud 中 Public preview*

管理员可以通过基于角色的访问控制（RBAC）来管理 contact point、mute timing 与通知模板。你现在可以用权限或固定角色来选择谁可以创建、编辑与读取 contact point、mute timing、通知模板。

对 mute timing 与通知模板，你可以授予所有用户全部权限，或不授予权限。对 contact point，你可以把权限扩展到单个 contact point，或限制到单个 contact point。

### Grafana 托管告警的 recording rule

*在 Grafana 所有版本中 Generally available*

你可以为 Grafana 托管告警规则创建 recording rule，把经常需要的表达式或计算代价高昂的表达式预先算好，并把结果保存为一组新的时间序列。这样一来，查询这组新时间序列会更快，仪表盘尤其受益，因为它们在每次刷新时都要查询同样的表达式。此前，这个能力只对数据源托管的告警规则可用。

在 Grafana OSS 与 Enterprise 中，只要启用 `grafanaManagedRecordingRules` feature flag，你就能同时创建 Grafana 托管与数据源托管的 recording rule。

想了解更多配置，请查阅我们的[告警文档](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-mimir-loki-managed-recording-rule/?pg=blog&plcmt=body-txt)。

## Grafana 中的公告横幅

*在 Grafana Enterprise 与 Grafana Cloud 中 Public preview*

Grafana 管理员一直很难通过邮件、Slack 这类传统渠道，有效地向用户传达重要更新与维护信息。现在你可以在 Grafana 界面内显示自定义横幅，确保关键信息及时可见。这样能保证所有用户立刻得知重要更新、维护窗口、合规信息或其他重要消息，减少漏看沟通的可能，并提升整体用户知情度与参与度。

默认情况下只有管理员能创建公告横幅。不过你可以通过[基于角色的访问控制](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/?pg=blog&plcmt=body-txt)把创建公告横幅的权限授予用户。

要在自管理 Grafana 中使用公告横幅，请在 Grafana 11.3 或更高版本中打开 `notificationBanner` feature toggle，然后在 Grafana 实例中进入 **Admin** > **General** > **Announcement Banner**。

## Grafana 数据源的最新内容

### GitHub 数据源的 GitHub App 认证

*在 Grafana 所有版本中 Generally available*

你可以用 GitHub App 来认证 GitHub 数据源，从而增强安全性。作为个人访问令牌（PAT）的替代方案，GitHub App 认证降低了权限过大的风险。

更多信息请参考 [GitHub 数据源文档](https://grafana.com/docs/plugins/grafana-github-datasource/latest/setup/token/?pg=blog&plcmt=body-txt#using-github-app-authentication)，其中有设置 GitHub App 认证的详细说明。你也可以查阅我们的 [GitHub 数据源文档](https://grafana.com/docs/plugins/grafana-github-datasource/latest/?pg=blog&plcmt=body-txt)了解更多。

## 认证与授权

### 通过 UI 配置 LDAP

*在 Grafana 所有版本中 Public preview*

你可以用新的 UI 把 LDAP server 设置为身份提供商（Identity Provider），这让配置过程更顺畅，也让你能快速确认它是否正常工作。

新界面让每个选项的作用清晰得多，各类配置的设置过程也更透明。额外好处：新设置生效不再需要重启 Grafana 实例。

要在 UI 中使用 LDAP，请启用 `ssoSettingsLDAP` feature toggle。

下图示意 11.3 中几条主线功能各自落在哪一层：

```
   ┌──────────────────────────────────────────────────────────┐
   │ Grafana 11.3                                              │
   ├──────────────────────────────────────────────────────────┤
   │ 仪表盘内核      │ Scenes 库（GA）                          │
   │                 │  · View/Edit 模式                        │
   │                 │  · 变量与时间选择器吸顶                   │
   │                 │  · URL 参数 tz                           │
   │                 │  · Kiosk 播放控件可配                     │
   ├─────────────────┼────────────────────────────────────────┤
   │ 可视化          │ 表格单元格 inspect 标签页（GA）           │
   │                 │ Actions on canvas（Experimental）        │
   │                 │ Bar gauge 图例（GA）                     │
   │                 │ 多字段二元运算（GA）                      │
   ├─────────────────┼────────────────────────────────────────┤
   │ 应用 / 探索     │ Explore Logs 默认安装（GA）               │
   │                 │ Correlations 可指向外部 URL（GA）         │
   ├─────────────────┼────────────────────────────────────────┤
   │ 告警            │ 简化查询区块（GA，需 toggle）              │
   │                 │ 通知 RBAC（Public preview）               │
   │                 │ Grafana 托管 recording rule（GA）         │
   ├─────────────────┼────────────────────────────────────────┤
   │ 平台            │ 公告横幅（Public preview）                │
   │                 │ LDAP 通过 UI 配置（Public preview）        │
   └─────────────────┴────────────────────────────────────────┘
```

## 进一步了解 Grafana 11.3

想获得 Grafana 11.3 所有新功能的详尽清单，请查看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-3/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新功能的体验，讨论最佳实践，探索把这些更新融入你工作流的有创意的方式。你的洞察与用例对丰富 Grafana 生态无比宝贵。

## 升级到 Grafana 11.3

[今天就下载 Grafana 11.3](https://grafana.com/grafana/download?pg=blog&plcmt=body-txt)，或者注册 Grafana Cloud 体验所有新功能——它提供一个真正有用的永久免费层，以及适配各种用例的套餐。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从早期版本升级的人提供了分步说明，确保过渡顺利。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-11-3-release-all-the-new-features&plcmt=in-text)致以诚挚的感谢！

你的贡献——从 pull request 到宝贵的反馈——对持续改进 Grafana 至关重要。你的热情与投入激励着 Grafana Labs 不断创新、持续提升 Grafana 平台。

> 💡 **译注**：Scenes 是 Grafana 内部的一套前端库，把「仪表盘」从一整个整体拆成可组合的场景（scene）树：根 scene、面板 scene、查询 scene 各自管理自己的状态。这正是「变量与时间选择器吸顶」「View/Edit 模式切换」这类改进能实现的前提——以前它们是页面级的，现在可以挂在 scene 树上按需渲染。文中提到的 feature toggle 是 Grafana 的运行时开关（`[feature_toggles]` 配置段），Experimental 与 Public preview 的功能通常都要先打开才能看到。

我们很想听听你对可观测性现状的看法。点击下面的按钮，今天就参与我们的年度 Observability Survey！

---

## 总结

**关键结论**

- Grafana 11.3 来了，它标志着 Scenes 驱动的仪表盘正式 GA，也为我们对 Grafana 仪表盘未来的设想奠定了地基
- [Grafana 11.3：立即下载！

**行文脉络**

- Scenes 驱动的 Grafana 仪表盘
- 可视化与 Grafana 仪表盘的新内容
- Explore Logs 默认可用
- 为外部 URL 添加 Correlations
- Grafana Alerting：最新更新
- Grafana 中的公告横幅
- Grafana 数据源的最新内容
- 认证与授权

*（本段由正文结构与核心要点自动整理。）*
