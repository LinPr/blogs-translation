# Grafana 11.1 发布：新的可视化特性、Grafana Alerting 更新等

> 原文标题：Grafana 11.1 release: new visualization features, Grafana Alerting updates, and more
> 原文链接：https://grafana.com/blog/grafana-11-1-release-new-visualization-features-grafana-alerting-updates-and-more/
> 发布日期：2024-06-26

---


## 核心要点

- 立即下载 Grafana 11.1，或注册 Grafana Cloud 试用所有新特性——它提供真正有用的 Cloud 免费额度以及适配各种用例的方案
- XY chart——现已在 Grafana 11.1 中正式可用——帮助你在一张图中可视化任意的 x 与 y 取值，从而轻松展示两个变量之间的关系
- 除了带权限的规则级 silence 中的 Grafana 开源功能之外，你还可以通过以下权限决定谁能创建、编辑与读取 silence
- 禁止未做处理的 transition 与 animation，确保我们能持续支持减少动效
- 要了解本次发布所有变更的更多细节，请参阅 changelog 或新特性文档

## 导读

Grafana 11.1 这个小版本紧跟 GrafanaCON 上 [Grafana 11](https://www.youtube.com/watch?v=96ZXShRyMB8) 的发布而来，但它塞进了若干易用性方面的可视化改进、Grafana Alerting 的更新（我发现新增了一个设置页），以及一些影响 Grafana 整体可访问性的重要变化。（全文分 7 个小节展开。）

---

[Grafana 11.1：立即下载！](https://grafana.com/grafana/download/11.1.0/?pg=blog&plcmt=body-txt-btn)

要了解本次发布所有变更的更多细节，请参阅 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 或[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-1/?pg=blog&plcmt=body-txt)。

## Grafana 仪表盘与可视化的新内容

### 表格面板中的文本换行

*在所有版本的 Grafana 中均处于 public preview*

Grafana 社区呼声最高的特性之一来了！我们为[表格面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt)启用了单元格内文本换行，让冗长复杂的文本行更易阅读，不必横向滚动屏幕或扩宽列宽。

默认情况下，文本最长的列会被选为换行目标。另外，你也可以通过 field override 手动配置换行。

### 自定义 stat 面板中百分比变化的颜色

*在所有版本的 Grafana 中正式可用*

在 [stat 可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt)中，百分比变化的默认行为是把正向变化显示为绿色、负向变化显示为红色。不过，取决于你的用例，我们意识到你可能想自定义表示百分比变化的颜色。现在，你可以选择**反转**百分比变化的颜色，让正向变化显示为红色、负向变化显示为绿色。你也可以选择 **same as value**，让百分比变化统计值与其关联值的颜色一致。

### 在 XY chart 中可视化 x 与 y 取值

*在所有版本的 Grafana 中正式可用*

XY chart——现已在 Grafana 11.1 中正式可用——帮助你在一张图中可视化任意的 x 与 y 取值，从而轻松展示两个变量之间的关系。XY chart 通常用于创建散点图，但你也可以用它创建气泡图，此时字段取值决定每个气泡的大小。

要了解更多关于该面板的内容，请参阅[我们的 XY chart 文档](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/xy-chart/?pg=blog&plcmt=body-txt)。要使用新的 XY chart 可视化，你必须先启用 `autoMigrateXYChartPanel` [feature toggle](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/feature-toggles/?pg=blog&plcmt=body-txt)。

你也可以参考我们的 [Grafana 可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)文档，了解更多这些可视化特性。

## Grafana Alerting：新增与改进的特性

### Grafana 托管告警实例的全新整体视图

*在所有版本的 Grafana 中正式可用*

重新设计的设置页为你提供「Grafana 托管的告警实例被转发到哪里」的整体视图，让你可以：

下图示意告警实例从规则到各 Alertmanager 的转发关系：

```
  ┌──────────────────────────┐
  │ Grafana 托管告警规则     │
  │  （文件夹 A / B / C）    │
  └────────────┬─────────────┘
               │ 生成的告警实例
               ▼
  ┌────────────────────────────────────────────────┐
  │ 设置页：alert instances 转发目标               │
  │                                                │
  │  ┌──────────────────┐  ┌────────────────────┐  │
  │  │ 内置 Alertmanager│  │ 外部 Mimir / AM    │  │
  │  │ （版本快照 / 回滚│  │ （OAuth2 认证）    │  │
  │  │  / 可视化 diff） │  │                    │  │
  │  └──────────────────┘  └────────────────────┘  │
  └────────────────────────────────────────────────┘
```

- 管理哪些 Alertmanager 会收到来自 Grafana 托管规则的告警实例，无需跳转并编辑数据源。
- 管理内置 Alertmanager 的版本快照，使管理员可以回滚 Alertmanager 配置中非预期的改动或错误。
- 用可视化 diff 对比历史快照与最新配置，查看做了哪些变更。

### 通知消息的告警模板

*在所有版本的 Grafana 中正式可用*

告警模板选择器让你可以轻松选择在告警通知消息中使用哪些模板——只需在 Contact Points 表单中添加一个模板选择器。

你可以从现有模板中选择，或按需输入自定义模板。为方便起见，你可以在这两个标签页之间切换，浏览可用模板列表并复制到自定义版本中。

### Alertmanager 或 Grafana Mimir 的 OAuth2 认证

*在所有版本的 Grafana 中正式可用*

在 Grafana 11.1 中，你可以通过界面为任何 Alertmanager 或 Mimir receiver（在 Grafana 中称为 Contact Points）配置 OAuth2 认证。

*注：OAuth2* ***未*** *在 Grafana 内置 Alertmanager 中实现。*

### 改进的已暂停告警可见性

*在所有版本的 Grafana 中正式可用*

你可以直接从告警规则列表与详情视图暂停与恢复告警规则评估。把告警状态显示为「Paused」，有助于提升对告警规则何时被暂停的可见性。

### 带权限的规则级 silence

*在所有版本的 Grafana 中正式可用*

你现在可以直接从告警规则列表视图或详情页轻松创建告警 silence。这些规则级 silence 保证只作用于单条规则，而读取、创建、更新或删除的权限与该用户对该规则的权限绑定。

### 带 RBAC 的规则级 silence

*在 Grafana Enterprise 与 Grafana Cloud 中正式可用*

通过基于角色的访问控制（RBAC）管理 silence。除了**带权限的规则级 silence** 中的 Grafana 开源功能之外，你还可以通过以下权限决定谁能创建、编辑与读取 silence：

- 拥有 **alert.silences:create 权限**（限定在某个文件夹内）的用户，可以为该文件夹及其子文件夹内包含的规则创建 silence。
- 拥有 **alert.silences:read 权限**（限定在某个文件夹内）的用户，可以读取该文件夹及其子文件夹内包含的规则的 silence，以及通用 silence。
- 拥有 **alert.silences:write 权限**（限定在某个文件夹内）的用户，可以使该文件夹及其子文件夹内包含的规则的 silence 过期并重新创建。

## Grafana 的可访问性改进

Grafana 团队致力于改进我们的用户界面与整体体验，让产品对所有人都可用、可访问。随着 Grafana 11.1 的发布，我们很自豪地在所有版本的 Grafana 中正式提供以下特性。

### Geomap 键盘支持

[geomap 面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=blog&plcmt=body-txt)现在可以用键盘操作了！聚焦地图区域，用方向键移动，用 `+` 与 `-` 放大缩小。

### 面板快捷键键盘支持

我们有[面板快捷键](https://grafana.com/docs/grafana/latest/dashboards/use-dashboards/?pg=blog&plcmt=body-txt#keyboard-shortcuts)，此前只在你悬停的面板上生效。现在它也会考虑键盘焦点。

### 标题改进

大多数屏幕阅读器用户[通过标题在网页上查找内容](https://webaim.org/projects/screenreadersurvey10/#finding)。最近我们补齐了缺失的标题并修正了部分位置的标题层级，其中最值得注意的是面板标题。

### 减少动效支持

受到网站上大量动画困扰的用户，可以配置[减少动效设置](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)。Grafana 现在支持这一点，做法是简化动画或干脆移除动画。我们[实现了一条规则](https://github.com/grafana/grafana/tree/main/packages/grafana-eslint-rules#no-unreduced-motion)，禁止未做处理的 transition 与 animation，确保我们能持续支持减少动效。

## 进一步了解 Grafana 11.1

Grafana 11.1 的所有新特性列表，请查看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v11-1/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 Grafana Labs [社区论坛](https://community.grafana.com/?pg=grafana-11-1-release-new-visualization-features-grafana-alerting-updates-and-more&plcmt=in-text)。分享你使用新特性的体验，讨论最佳实践，探索把这些更新融入工作流的创意方式。你的洞察与用例对丰富 Grafana 生态极具价值。

## 升级到 Grafana 11.1

[立即下载 Grafana 11.1](https://grafana.com/grafana/download/11.1.0/?pg=blog&plcmt=body-txt)，或注册 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 试用所有新特性——它提供真正有用的 Cloud 免费额度以及适配各种用例的方案。今天就注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从更早版本升级的用户提供了分步说明，确保过渡顺畅。

## 特别感谢我们的社区

我们由衷感谢 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-11-1-release-new-visualization-features-grafana-alerting-updates-and-more&plcmt=in-text)！

从 pull request 到宝贵的反馈，你的贡献对持续改进 Grafana 至关重要。你的热情与投入激励着 Grafana Labs 不断创新、提升 Grafana。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的 Cloud 免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：注意 XY chart 在 11.1 里有个容易踩的坑：虽然已在**所有版本正式可用**，但要在老仪表盘里直接使用仍需打开 `autoMigrateXYChartPanel` feature toggle——这是为「老版 XY chart（依赖外部插件）」迁移保留的开关。另外「带 RBAC 的规则级 silence」只出现在 **Enterprise 与 Cloud**，OSS 用户只有「带权限的规则级 silence」，这是本篇文章里唯一明显区分版本的能力。

---

## 总结

**关键结论**

- 立即下载 Grafana 11.1，或注册 Grafana Cloud 试用所有新特性——它提供真正有用的 Cloud 免费额度以及适配各种用例的方案
- XY chart——现已在 Grafana 11.1 中正式可用——帮助你在一张图中可视化任意的 x 与 y 取值，从而轻松展示两个变量之间的关系
- 除了带权限的规则级 silence 中的 Grafana 开源功能之外，你还可以通过以下权限决定谁能创建、编辑与读取 silence

**行文脉络**

- Grafana 仪表盘与可视化的新内容
- Grafana Alerting：新增与改进的特性
- Grafana 的可访问性改进
- 进一步了解 Grafana 11.1
- 加入 Grafana Labs 社区
- 升级到 Grafana 11.1
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
