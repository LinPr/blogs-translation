# Grafana 11.6 发布：全新数据可视化特性、指标数据源 LBAC、告警更新等

> 原文标题：Grafana 11.6 release: new data visualization features, LBAC for metrics data sources, alerting updates, and more
> 原文链接：https://grafana.com/blog/grafana-11-6-release-all-the-latest-features/
> 发布日期：2025-03-27

---


## 核心要点

- 例如，下面的 GIF 演示了 1,000 个标记层在切换到 WebGL 之前与之后的表现
- 自 11.6 发布起，以下可视化的动作也已 GA，让你可以从 dashboard panel 触发基础的无鉴权 API 调用
- 立即下载 Grafana 11.6，或注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费额度以及适合各种用例的套餐
- 但与此同时，Grafana 11.6 已经正式到来，值得期待的地方很多
- Grafana 11.6：立即下载

## 导读

我们的工程团队正全力投入 Grafana 12——这个开源数据可视化平台的下一个大版本，将在[今年五月的 GrafanaCON](https://grafana.com/events/grafanacon/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text) 上发布。但与此同时，Grafana 11.6 已经正式到来，值得期待的地方很多。（全文分 8 个小节展开。）

---

这个最新的次版本带来了若干新的 dashboard 特性，包括一键数据链接与一键动作（actions），此外还有安全、告警等方面的其它重要更新。

[Grafana 11.6：立即下载](https://grafana.com/grafana/download/11.6.0/?pg=blog&plcmt=body-txt)

下面是 Grafana 11.6 的一些亮点。如果你想了解本次发布所有改动的更多细节，请参阅 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 或[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-6/?pg=blog&plcmt=body-txt)。

## Dashboard 与可视化的增强

### 可视化中的一键数据链接与动作

*在所有版本 Grafana 中正式可用（GA）*

在 Grafana 中可视化数据时，[数据链接](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=blog&plcmt=body-txt)是一个很有用的工具，可以在保持源 panel 上下文的同时跳转到其它 panel、dashboard 和外部资源。

去年，我们分别为 canvas 可视化引入了处于 public preview 与实验阶段的[一键数据链接](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-12-improvements-in-canvas-visualizations/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)与[动作](https://grafana.com/docs/grafana-cloud/whats-new/2024-08-23-canvas-actions/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)。打开 **One click** 开关后，单击一次即可打开数据链接或触发动作——现在这两项能力都已正式可用。

随着晋升为 GA，**One click** 开关已移到你在元素层级配置数据链接或动作的对话框中。

除 canvas 之外，以下可视化类型现在也支持一键数据链接：

- Time series（时间序列）
- Bar chart（柱状图）
- Candlestick（K 线图）
- State timeline（状态时间线）
- Status history（状态历史）
- Trend（趋势）
- XY chart（XY 图）

*注意：一键数据链接只能有一个，因此如果你为某个链接启用它，其它链接上的该能力将被自动禁用。*

自 11.6 发布起，以下可视化的动作[也已 GA](https://grafana.com/docs/grafana-cloud/whats-new/2025-02-26-visualization-actions-are-now-ga/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)，让你可以从 dashboard panel 触发基础的无鉴权 API 调用：

- Time series
- Bar chart
- Candlestick
- State timeline
- Status history
- Table
- Trend
- XY chart

你可以在 panel 编辑面板的 **Data links and actions** 区域找到动作（该区域以前叫 **Data links**）。

关于如何添加数据链接与动作，详见[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/configure-data-links/?pg=blog&plcmt=body-txt/#add-a-data-link)。

### 表格可视化的新 Actions 单元格类型

*在所有版本 Grafana 中正式可用（GA）*

说到动作，table 可视化现在包含一个 Actions 单元格类型，让你直接在表格单元格中触发动作。这项增强允许你在表格列内定义自定义动作，例如触发外部工作流。

### 用 Cron 语法更精细地控制注解的时间区域

*在所有版本 Grafana 中正式可用（GA）*

[注解（Annotations）](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/build-dashboards/annotate-visualizations/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)是一种在数据可视化中标注"某些事件曾经发生"的方式（可以把它想成贴在 Grafana 上的便利贴！）。当你在可视化中把鼠标悬停在注解上，会看到事件描述与事件标签，以及一个可以包含指向其它系统详细信息的文本字段。

在新增或编辑注解时，你可以把 **Query type** 设为 **Time regions** 来[定义重复的时间区域](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/build-dashboards/annotate-visualizations/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text#add-time-regions)，然后通过 **From** 与 **To** 段设置一周中的哪几天与哪个时间。

现在，借助 Grafana 11.6，你可以用 [Cron 语法](https://crontab.run/)来定义粒度细得多的调度规则。例如，现在可以通过单个时间区域查询标记特定时段，比如"每隔一个月的第二个周二 21:00"或"工作日 9 点到 5 点"。

想试用该特性，请创建一条注解并打开 **Advanced** 开关。

关于如何添加时间区域，详见[技术文档](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/build-dashboards/annotate-visualizations/?pg=blog&plcmt=body-txt/#add-time-regions)。

### geomap 可视化的性能改进

*在所有版本 Grafana 中正式可用（GA）*

当你拥有的数据包含位置信息，并希望把数据呈现在地图上时，[Geomap](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text) 就是 Grafana 的首选可视化。在 geomap 中，你可以使用名为[标记层（marker layer）](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text#markers-layer)的特性，把数据点显示为不同的标记形状，如圆形、方形、三角形或星形。

为改善 11.6 中标记层的性能，我们已正式迁移到 [Web Graphics Library (WebGL)](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API)——一个用于渲染高性能交互式 3D 与 2D 图形的 JavaScript API。

这一改动在性能与稳定性上都有显著提升，在较大数据集上尤其明显。例如，下面的 GIF 演示了 1,000 个标记层在切换到 WebGL 之前与之后的表现。

**WebGL 之前**：

**WebGL 之后**：

关于 geomap 的更多信息，请参阅[技术文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)。

### Dashboard 变量现已支持所有 transformations

*在所有版本 Grafana 中正式可用（GA）*

[变量（Variables）](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)能让你的 Grafana dashboard 更具动态性，使你无需修改查询即可筛选与搜索最关心的数据。而 [transformations](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text) 则是 Grafana 另一项实用特性，让你在应用可视化之前对查询返回的数据做加工处理。

在之前的版本中，我们为少数几个 transformation 增加了对 dashboard 变量的支持。现在，这项能力已经加到*所有*可以用变量的 transformation 上。

transformation 中所有文本输入框都接受[变量语法](https://grafana.com/docs/grafana-cloud/visualizations/dashboards/variables/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)。

![](https://grafana.com/media/blog/2025/03/grafana-11-6-release/grafana-11-6-release-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

当你在 transformation 中使用 dashboard 变量时，变量会在 transformation 作用于数据之前自动完成插值。

想了解更多，请查看[文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt/#dashboard-variables-in-transformations)。

## 安全、访问与认证更新

### 指标数据源的 LBAC

*在所有版本 Grafana 中为实验特性*

我们知道，当团队使用大量不同数据源时，在 dashboard 上协作会变得困难。为帮助解决这个问题，我们推出了面向指标数据源的基于标签的访问控制（Label Based Access Control，LBAC），也就是用 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text) 创建的数据源。

该特性允许通过按标签过滤指标，对数据源实施细粒度访问控制。它让管理员可以为团队配置访问规则，确保用户只能查询与其被授予的标签权限相关的数据。

特性亮点包括：

- 团队可以针对同一数据源、在应用不同 LBAC 规则的情况下查看查询结果
- 通过 API 与 UI 进行配置
- 简化的 LBAC 记法会自动转换为正确的自定义 header

使用该特性时，我们还建议遵循以下最佳实践：

- 只为需要 LBAC 规则的团队添加查询权限，并移除默认的 `Viewer` 与 `Editor` 查询权限。
- 初始配置时，为每个团队定义尽可能少的规则，确保规则是叠加关系而不是相互抵消。
- 验证规则时，在 [Explore 视图](https://grafana.com/docs/grafana/latest/explore/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)中逐条测试。这样你就能看到该规则下会返回哪些指标。

关于该特性的更多信息，请查看[技术文档](https://grafana.com/docs/grafana/latest/administration/data-source-management/teamlbac/?pg=blog&plcmt=body-txt)。

### API Key 已完全弃用并自动迁移到 Service Account

我们已在 Grafana 中完全弃用 API key，所有现存 API key 都已自动迁移到 [service account](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)。别担心，你不需要做任何操作。你的 API 集成将继续无缝工作，同时受益于更强的安全性与管理能力。

把 API key 迁移到 service account 实际上带来了几项好处，包括：

- **基于角色的访问控制（RBAC）**：分配角色（如 Viewer、Editor 或 Admin），并把访问范围限定到特定团队，以提升安全性。
- **可审计的自动化**：service account 与 Grafana 的身份管理系统集成，所有动作都会被记录，便于追踪与合规。
- **无缝的 token 轮转**：可以轻松为每个 service account 管理多个 token，实现无停机的平滑轮转。

想了解更多，请参阅[这篇博客](https://grafana.com/blog/2024/06/12/grafana-update-service-account-tokens-are-replacing-api-keys/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)以及我们的[文档](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)。

## Grafana 插件的标准化链接

*在所有版本 Grafana 中为 public preview*

我们很高兴分享 [Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)的一项重大改进，它同时惠及 Grafana 用户与插件开发者：在插件详情页引入标准化链接。

这一改动让用户更容易与开发者互动，并找到用好插件所需的关键信息；而开发者反过来也能获得更有价值的反馈与来自社区的支持。

之前，Grafana 目录中的插件详情页依赖开发者自行提供的自定义链接，导致可用信息不一致。这些链接仍然可配置，但现在会为关键要素补充标准链接，例如提 issue，或在插件开源时跳转到源代码仓库。

![](https://grafana.com/media/blog/2025/03/grafana-11-6-release/grafana-11-6-release-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

我们建议插件开发者到目录中查看自己的插件，核对推断出的链接。想了解更多，请参阅[文档](https://grafana.com/docs/grafana-cloud/whats-new/2025-03-12-plugin-details-links-improvements/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)。

## 新的告警特性

*在所有版本 Grafana 中正式可用（GA）*

最后，Grafana 11.6 为 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 带来了以下新特性：

- **[支持 Jira Service Management contact point](https://grafana.com/docs/grafana-cloud/whats-new/2025-03-05-alerting-support-for-jira-service-management-contact-point/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)**：为应对近期 [OpsGenie 的弃用公告](https://community.atlassian.com/forums/Opsgenie-articles/Opsgenie-Login-Deprecation-Announcement/ba-p/2698526)，Grafana Alerting 现在支持把 Jira Service Management 作为 Grafana 托管的 [contact point](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)。你可以把 OpsGenie contact point 更新为使用 Jira Service Management，以确保不会漏掉任何关键告警。
- **[告警规则版本历史](https://grafana.com/docs/grafana-cloud/whats-new/2025-03-05-alert-rule-version-history/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)**：Grafana 托管的告警现在支持版本历史。只需进入任意 Grafana 托管告警规则的 Alert details 视图，点击 **Version** 标签页，即可查看、比较并恢复告警的历史版本。

## 深入了解 Grafana

关于 Grafana 全部新特性的详细清单，请查看 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 或[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-6/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新特性的体验，讨论最佳实践，并探索把这些更新融入工作流的创意方式。你的洞察与用例对丰富 Grafana 生态弥足珍贵。

## 升级到 Grafana 11.6

立即下载 [Grafana 11.6](https://grafana.com/grafana/download/11.6.0?pg=blog&plcmt=body-txt)，或注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费额度以及适合各种用例的套餐。今天就来注册[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

对于希望从早期版本升级的用户，我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也提供了分步说明，确保迁移顺畅。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-11-6-release-all-the-latest-features&plcmt=in-text)致以由衷的感谢！

从 pull request 到宝贵的反馈，你的贡献对持续改进 Grafana 至关重要。你的热情与投入激励着 Grafana Labs 不断创新，把 Grafana 平台推向更高处。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图概括了 11.6 中新能力的归属关系——哪些是 GA、哪些还是实验或 preview：

```
                    Grafana 11.6 特性成熟度分布
 ┌────────────────────────────┬──────────────┬────────────────────────┐
 │ 特性                       │ 状态         │ 生效范围               │
 ├────────────────────────────┼──────────────┼────────────────────────┤
 │ 一键数据链接 / 动作        │ GA           │ canvas + 7 种可视化    │
 │ Table Actions 单元格       │ GA           │ 所有版本               │
 │ 注解 Cron 时间区域         │ GA           │ 所有版本               │
 │ geomap 迁移 WebGL          │ GA           │ 所有版本               │
 │ 变量支持全部 transformation│ GA           │ 所有版本               │
 │ Jira SM contact point      │ GA           │ 所有版本               │
 │ 告警规则版本历史           │ GA           │ 所有版本               │
 ├────────────────────────────┼──────────────┼────────────────────────┤
 │ 插件标准化链接             │ public prev. │ 所有版本               │
 │ 指标数据源 LBAC            │ 实验         │ 所有版本（需 Mimir）   │
 └────────────────────────────┴──────────────┴────────────────────────┘

    安全侧的另一条主线（无需你操作，自动生效）：
    API key ──自动迁移──▶ service account
              ▲              ▲
              │              └─ RBAC / 审计 / 多 token 轮转
              └─ 原集成继续可用
```

> 💡 **译注**：Grafana 的发布说明里常见四个成熟度词：**Experimental**（实验，可能随时改动或移除）、**Public preview**（公开预览，功能基本可用但配置项仍可能变）、**GA / Generally available**（正式可用，受向后兼容承诺保护）、**Deprecated**（弃用，仍可用但将来会删）。选型或写运维文档时务必区分，否则容易把 preview 特性当作 SLA 覆盖的功能。

> 💡 **译注**：LBAC（Label Based Access Control）与 RBAC 的差别在于控制粒度：RBAC 管的是"你能不能访问这个数据源 / 这个 dashboard"，LBAC 管的是"你能在这个数据源里查到哪些序列"。在 Grafana Mimir 中，LBAC 规则会被翻译成 `X-Scope-OrgID` 之外的查询 header（例如 `X-Prometheus-Remote-Read` 风格的 label matcher），由后端强制注入到每次查询中，因此它属于服务端强制，而不能靠客户端自觉。

---

## 总结

**关键结论**

- 例如，下面的 GIF 演示了 1,000 个标记层在切换到 WebGL 之前与之后的表现
- 自 11.6 发布起，以下可视化的动作也已 GA，让你可以从 dashboard panel 触发基础的无鉴权 API 调用
- 立即下载 Grafana 11.6，或注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费额度以及适合各种用例的套餐

**行文脉络**

- Dashboard 与可视化的增强
- 安全、访问与认证更新
- Grafana 插件的标准化链接
- 新的告警特性
- 深入了解 Grafana
- 加入 Grafana Labs 社区
- 升级到 Grafana 11.6
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
