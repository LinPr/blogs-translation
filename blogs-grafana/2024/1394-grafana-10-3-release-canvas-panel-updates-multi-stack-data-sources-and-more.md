# Grafana 10.3 发布：Canvas 面板更新、多 stack 数据源等

> 原文标题：Grafana 10.3 release: Canvas panel updates, multi-stack data sources, and more
> 原文链接：https://grafana.com/blog/grafana-10-3-release-canvas-panel-updates-multi-stack-data-sources-and-more/
> 发布日期：2024-01-24

---


## 核心要点

- Grafana 10.3 来了！
- 下载 Grafana 10.3
- 关于 Grafana 10.3 的详细概览，参考我们的 What's New 文档与 changelog
- 一起来看看 Grafana 10.3 带来了什么！
- 1. 把所有表格数据作为 PDF 附录嵌入，在保持 dashboard 布局不变的同时，在同一份文档中提供完整数据

## 导读

Grafana 10.3 来了！；下载 Grafana 10.3；关于 Grafana 10.3 的详细概览，参考我们的 What's New 文档与 changelog。全文分 8 个小节展开。

---

Grafana 10.3 来了！

[下载 Grafana 10.3](https://grafana.com/grafana/download/?pg=blog&plcmt=body-txt-btn)

最新版本的 Grafana 为你的 Grafana 实例带来匿名访问的高级控制，以及在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中多 stack 数据源配置的新选项。

这次发布也增强了 Grafana 可视化，新增 canvas 面板的平移与缩放、更新的 tooltip 以更好地解读数据。此外，[Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt) 与日志分析能力的改进提供了更高效的监控与排障工具。

关于 Grafana 10.3 的详细概览，参考我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-3/?pg=blog&plcmt=body-txt)与 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)。

一起来看看 Grafana 10.3 带来了什么！

> *注：为解决 Grafana 发布包管理流程中的一个技术问题，我们同时发布 Grafana 10.3.0 与 [Grafana 10.3.1](https://grafana.com/grafana/download/10.3.1/?pg=blog&plcmt=body-txt)。*
>
> *Grafana 10.3.1 相对 10.3.0 没有任何破坏性或功能性变更。请参考 [Grafana 10.3.0 的 What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-3/?pg=blog&plcmt=body-txt)了解 Grafana 10.3.1 版本中的新特性与变更详情。*

## Grafana 可视化 📈

### 数据可视化 tooltip 改进

*在所有版本的 Grafana 中公开预览*

Grafana 中新的 tooltip 具备颜色指示以方便区分数据、跨面板统一的时间显示，并支持更长的标签。这些更新在所有 Grafana 面板中提供更详细的信息与更一致的用户体验。

起先可用于[可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=blog&plcmt=body-txt)如 time series、trend、heatmap、status history、candlestick、state timeline 与 XY chart，增强后的 tooltip 之后也会扩展到更多可视化类型。

在我们的[文档](https://grafana.com/docs/grafana-cloud/whats-new/?pg=grafana-10-3-release-canvas-panel-updates-multi-stack-data-sources-and-more&plcmt=in-text#improved-tooltips-in-visualizations)中进一步了解 tooltip。

### Canvas 面板：新的缩放与平移功能

*在所有版本的 Grafana 中公开预览*

Canvas 面板是一种可扩展的表单式可视化，允许你在静态与动态布局中放置元素。现在你可以在其中平移出画布视图、并缩放数据。这让你能创建更复杂的视觉布局，同时保持导航数据、下钻到细粒度细节的能力。

这个特性对处理大规模或高度精细 canvas 可视化的人尤其有价值。

要为你的 canvas 面板启用平移与缩放，你必须先启用 `canvasPanelPanZoom` [feature toggle](https://grafana.com/docs/grafana/next/setup-grafana/configure-grafana/feature-toggles/?pg=grafana-10-3-release-canvas-panel-updates-multi-stack-data-sources-and-more&plcmt=in-text)，或联系 Grafana Support 在 Grafana Cloud 中启用此特性。

在我们的[文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/visualizations/canvas/?pg=blog&plcmt=body-txt)中进一步了解 canvas 面板。

### 在 stat 面板中追踪指标随时间的变化

*在所有版本的 Grafana 中正式可用*

在 Grafana 10.3 中，你可以在 stat 可视化中查看百分比变化，让理解指标如何演变更容易。

我们为百分比变化集成了颜色指示，给你一种快速、直观的方式来发现数据中的趋势。如果你的 stat 可视化没有背景色或渐变，百分比变化会以红色或绿色显示 —— 取决于该值是负还是正。

你可以在 Grafana dashboard 的 stat styles 编辑器中启用百分比变化显示。了解更多请查看我们的 [stat 面板文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt)。

### 可视化系统状态与服务健康

*在所有版本的 Grafana 中正式可用*

在 time series 与 state timeline 可视化中绘制 enum 值，对可视化系统状态（例如服务状态或设备健康）很有用。

无论你是把服务状态追踪为 `on`、`standby` 还是 `off`，还是监控设备的整体健康，这个特性都为你的可视化带来新的维度。Grafana 提供 convert field transformation 来显示 enum 值，让你能把期望的字段转换成 enum 字段类型。

借助 enum transformation 编辑器还可以做进一步定制，在那里你可以重排、删除或添加自定义值，以贴合你的需求调整可视化。这个特性不止于 time series 可视化；它也适用于 state timeline 可视化，让你能在其他指标数据旁边看到某个资源随时间的状态。

了解更多请阅读我们的[转换文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt)。

## 管理 Grafana 实例 🤓

### 通过匿名访问更好地控制实例

*在 Grafana 开源版与 Grafana Enterprise 中正式可用*

我们发现了一类需求：启用了匿名认证的用户想要监控连接到其 Grafana 实例的匿名设备。匿名访问让你能密切监控与管理 Grafana 实例上的匿名用户。你还能直接在用户页面看到最近 30 天内匿名访问过 Grafana 的设备，并附有设备数量之类的使用统计。

另外，你现在可以限制连接到实例的匿名设备数量。一旦达到上限，任何额外尝试连接的匿名设备都会被阻止，直到有位置释放。这让你能更好地控制实例的安全与资源管理。

了解更多请阅读我们的[匿名访问文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/grafana/?pg=grafana-10-3-release-canvas-panel-updates-multi-stack-data-sources-and-more&plcmt=in-text#anonymous-devices?pg=blog&plcmt=body-txt)。

### 跨多 stack 数据源查询

*在 Grafana Cloud 中公开预览*

如果你在 Grafana Cloud 中跨多个 tenant 管理指标或日志，配置多 stack 数据源可以简化你的查询流程。这个特性让你能同时跨不同 stack 查询数据，让从多个来源获取洞察更简单、更快速。

多 stack 数据源是为拥有多个 tenant 的用户设计的，在优化成本与合规的同时改善查询体验。（*注：如果你是 Grafana Cloud Free 用户，该特性可用，但由于只有一个 stack 的限制，可能适用性较低。*）

了解更多请阅读我们的[多 stack 数据源文档](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/multi-stack-data-sources/?pg=blog&plcmt=body-txt)。

### 在 PDF 报告中分享完整表格数据

*在所有版本的 Grafana 中公开预览*

我们改进了报告体验：创建报告时你会发现两个新选项：

1. 把所有表格数据作为 PDF 附录嵌入，在保持 dashboard 布局不变的同时，在同一份文档中提供完整数据。
2. 为表格数据生成单独的 PDF，为详细表格信息提供一个清晰、专门的文档。

当你的受众需要完整访问数据、又不想折腾 CSV 导出时，这个特性尤其有用。它确保所有干系人都能轻松理解并分析所呈现的数据。

要启用这个特性，只需在配置文件中激活 `pdfTables` feature toggle。了解更多请阅读我们的[报告文档](https://grafana.com/docs/grafana/latest/dashboards/create-reports/?pg=grafana-10-3-release-canvas-panel-updates-multi-stack-data-sources-and-more&plcmt=in-text#table-data-in-pdf?pg=blog&plcmt=body-txt)。

## Grafana Alerting 🔔

### 告警 contact point：更好的组织与可见性

*在所有版本的 Grafana 中正式可用*

改版后的告警 contact point UI 简化并改善了告警管理体验，为告警 contact point 提供更好的组织与可见性。

这次更新为 contact point 与 notification template 引入了两个新标签页，以及一个便捷的搜索功能，可按名称或 receiver 类型轻松找到告警 contact point。

UI 现在清晰显示哪些通知策略链接到每个 contact point，以及关于该集成的有用元数据，让理解告警配置更容易。

此外，这次更新还能识别未使用的告警 contact point，并改进了与 Grafana OnCall 的集成，简化你的告警管理流程。

了解更多请查看我们的 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)。

## 日志分析 🪵

### 用 popover 菜单改进搜索与查询

*在所有版本的 Grafana 中公开预览*

有了 Grafana 中新的 popover 菜单，日志分析变得更容易。

当你选中日志行的一部分时，popover 菜单会出现，并自动提供复制所选文本，以及添加匹配或排除所选文本的过滤条件等选项。这让细化搜索、调整查询更容易，也免去了微调查询时的一部分手工编辑。它兼容多种日志数据源，例如 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 与 Elasticsearch，并在单一数据源与混合数据源模式下都能高效工作。

## 进一步了解 Grafana 10.3

关于 Grafana 10.3 全部新特性的详尽清单，请查看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-3/?pg=blog&plcmt=body-txt)。

下图把这版更新的特性按「可用范围」分层列出来：

```
  ┌───────────────────────────────────────────────────────────────┐
  │ 正式可用（GA）                                                 │
  │  · stat 面板百分比变化 + 红绿色指示                             │
  │  · enum 值绘制（time series / state timeline）                  │
  │  · 匿名设备可见性与数量上限（OSS + Enterprise）                  │
  │  · alerting contact point UI 改版（全部版本）                    │
  ├───────────────────────────────────────────────────────────────┤
  │ 公开预览（public preview）                                     │
  │  · 新 tooltip（颜色指示 / 统一时间 / 长标签）                    │
  │  · canvas 面板平移与缩放（需 canvasPanelPanZoom）               │
  │  · PDF 报告包含完整表格（需 pdfTables）                         │
  │  · 日志行 popover 菜单（Loki / Elasticsearch）                  │
  ├───────────────────────────────────────────────────────────────┤
  │ 仅 Grafana Cloud                                               │
  │  · 多 stack 数据源同时查询（多 tenant 用户）                     │
  └───────────────────────────────────────────────────────────────┘
```

分层很重要 —— 标着预览或 Cloud 专属的能力，在你的自建实例上升级后未必立刻就能看到。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-10-3-release-canvas-panel-updates-multi-stack-data-sources-and-more&plcmt=in-text)。分享你使用新特性的经验、讨论最佳实践，并探索把这些更新融入工作流的创意方式。你的洞察与用例对丰富 Grafana 生态极为宝贵。

## 升级到 Grafana 10.3

今天就[下载 Grafana 10.3](https://grafana.com/grafana/download/10.3.1?pg=blog&plcmt=body-txt)，或注册 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 体验所有新特性 —— 它提供真正有用的永久免费套餐以及适配各种场景的方案。今天就注册一个[免费 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为想从更早版本升级的人提供了分步说明，以确保平滑过渡。

> 💡 **译注**：Grafana 发布说明里的 GA（Generally available）、public preview 与 feature toggle 是三件不同的事。GA 表示接口与行为已稳定；public preview 表示可以试用但后续可能调整；而 feature toggle 是代码里的开关，即使版本已升级，未显式启用 `canvasPanelPanZoom`、`pdfTables` 这类开关时功能不会出现。另外本文的「stack」指 Grafana Cloud 中的一个独立租户单元（各自的 metrics/logs 存储与端点），「多 stack 数据源」就是让一个 dashboard 同时查询多个租户。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-10-3-release-canvas-panel-updates-multi-stack-data-sources-and-more&plcmt=in-text)致以衷心感谢！

你们的贡献，从 pull request 到宝贵的反馈，对持续改进 Grafana 至关重要。而你们的热情与投入，激励着 Grafana Labs 不断创新并提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Grafana 10.3 来了！
- 下载 Grafana 10.3
- 关于 Grafana 10.3 的详细概览，参考我们的 What's New 文档与 changelog

**行文脉络**

- Grafana 可视化 📈
- 管理 Grafana 实例 🤓
- Grafana Alerting 🔔
- 日志分析 🪵
- 进一步了解 Grafana 10.3
- 加入 Grafana Labs 社区
- 升级到 Grafana 10.3
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
