# Grafana 7.3 发布：支持 Grafana Tempo 追踪系统、全新配色、面向面板查看者的实时更新，以及更多

> 原文标题：Grafana 7.3 released: Support for the Grafana Tempo tracing system, new color palettes, live updates for dashboard viewers, and more
> 原文链接：https://grafana.com/blog/grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more/
> 发布日期：2020-10-30

---

## 核心要点

- 7.3 的主线是对 **Grafana Tempo** 的支持，把 7.0 引入的 trace viewer 接上了自家追踪后端；此前已有 Jaeger、Zipkin，本月早些时候还加了 AWS X-Ray。
- 新增**连续（渐变）配色**：按 min/max 值插值着色，可以把普通 table 面板变成热力图，且随浅色/深色主题自适应。
- **短链接**（社区贡献 PR #27409）解决 Explore 里 URL 过长、不好分享的问题；CSV 导出 Excel 也在社区催促下回归（PR #27284）。
- 表格新增 **image cell 模式**：字段值是图片 URL 或 base64 编码图片时，可直接渲染成图片；单元格内容过长会在 hover 时完整显示。
- **Auditing** 与 **data source usage insights** 两个 Enterprise 功能进入这一版：前者追踪用户操作，后者统计数据源的查询耗时、次数与错误数。
- **Live** 功能（feature flag 后）把面板更新的广播做进 Grafana：保存 dashboard 后所有查看者自动看到新版，本地有改动的人会收到继续编辑或丢弃改动的提示。

## 导读

这篇是 Grafana 7.3 的发布说明，回答的是「这一版除了追上 Tempo 还改了什么」。主线很清楚：2020 年 Grafana 把 metrics、logs、traces 三块拼图补齐，7.3 的重头戏就是让 trace viewer 与 Tempo 对接，并借 exemplar 打通从 trace 跳到 logs 的路径。其余是围绕日常使用的修补：渐变色让同一份数据换个视角就能当热力图看、短链接让 Explore 查询可分享、表格的图片单元让面板能直接展示截图或状态图。读完你会知道哪几个功能值得为它升级，以及哪些是企业版限定。

---

Grafana v7.3 已发布！

[获取 7.3](https://grafana.com/get/?utm_source=blog&utm_campaign=v73)

在 Grafana 7.0 中，我们让追踪成为 Grafana 里与 metrics、logs 并列的[一等公民](https://grafana.com/blog/2020/05/22/new-in-grafana-7.0-trace-viewer-and-integrations-with-jaeger-and-zipkin/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)，从而补齐了我们的可观测性故事。那次发布包含与 Jaeger、Zipkin 的集成；本月早些时候，我们宣布了[与 AWS X-Ray 的集成](https://grafana.com/blog/2020/10/05/introducing-the-aws-x-ray-integration-with-grafana/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)。周一在 ObservabilityCON 上，我们宣布了 [Grafana Tempo——我们新的开源分布式追踪系统](https://grafana.com/blog/2020/10/27/announcing-grafana-tempo-a-massively-scalable-distributed-tracing-system/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)。Tempo 可大规模扩展、成本可控、易于运维。

我们把 Grafana 打造成了开放、可组合的可观测性平台，让你可以挑选适合自己需求的数据源。但我们也有自己精挑细选、优先推荐的可观测性栈——[Grafana](https://grafana.com/oss/grafana?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)、[Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)、[Loki](https://grafana.com/oss/loki/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)，以及现在的 [Tempo](https://grafana.com/oss/tempo/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)——它驱动着我们的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text) 和 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text) 产品，同时也能与你在 metrics、logs、tracing 上的其他选择和平共处。

7.3 的大新闻就是围绕 Tempo 的支持。这条下钻路径大体是这样：

![从指标下钻到 trace 再跳到日志：exemplar 在采样点上携带 trace id，Tempo 靠这个 id 去对象存储取整条 trace，再用同一批 service/pod 标签把视图落到 Loki。](/images/posts/grafana/535-grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more/01-trace-path.svg)

想抢先了解 Tempo 如何使用 exemplars、以及从 traces 到 logs 的工作流，可以点播这场 ObservabilityCON 演讲[《用 Grafana 让追踪变简单》](https://grafana.com/go/observabilitycon/2020/tracing-made-simple-with-grafana/?pg=blog&plcmt=body-txt)。想看 7.3 的演示，请点播[《Grafana：开放、可组合的可观测性平台》](https://grafana.com/go/observabilitycon/2020/grafana-the-open-and-composable-observability-platform/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)。

> 💡 **译注**：为什么 7.3 单为一个后端发版？因为 trace viewer 在 7.0 里只能读 Jaeger、Zipkin 这类「自带索引」的后端，而 Tempo 故意不建全量索引——它只按 trace id 去对象存储取数据。所以必须有人告诉 Grafana「这条 trace 的 id 在哪」，exemplar 就是那个连接件：Prometheus 在采样点上挂一个 trace id，Grafana 从曲线的某个点直接跳到对应 trace，再由 trace 里的 service name 关联到 Loki 日志。7.3 支持 Tempo，等价于把「指标 → trace → 日志」这条跳转链路接完整。

这次发布还有不少其他很棒的功能，以下是要点：

- [**可视化的新配色**](#new-color-palettes-for-visualization)
- [**短链接**](#short-links)
- [**表格改进与新的图片单元格模式**](#table-improvements-and-new-image-cell-mode)
- [**新的转换：拼接字段**](#new-transformation-concatenate-fields)
- [**Grafana Enterprise 中的审计**](#auditing-in-grafana-enterprise)
- [**Grafana Enterprise 中的数据源使用洞察**](#data-source-usage-insights-in-grafana-enterprise)
- [**Elasticsearch 中的多重 pipeline 聚合**](#multiple-pipeline-aggregations-in-elasticsearch)
- [**面向 AWS 用户的 Sigv4 认证**](#sigv4-authentication-for-aws-users)
- [**面向 Excel 的 CSV 导出**](#csv-exports-for-excel)
- [**插件签名**](#plugin-signing)
- [**向 dashboard 广播实时更新**](#live-updates-broadcast-to-dashboards)

## 可视化的新配色

Grafana 7.3 提供了新的标准化颜色选项，让你对可视化的着色有更多控制。除了按调色板或按阈值着色之外，你现在还可以选择连续（渐变）配色方案。Grafana 根据 min/max 值来解释颜色，所以你可以把一个普通的 table 面板变成热力图。这些调色板还会感知主题：它们会根据查看者使用的浅色或深色主题自动适配。这是我们已经想做很久的功能。能让 dashboard 保持视觉一致，感觉很好。

更多信息请参考 Grafana 文档中的[配色方案](https://grafana.com/docs/grafana/latest/panels/field-options/standard-field-options/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text#color-scheme)。

## 短链接

这个社区贡献（[感谢 MisterSquishy](https://github.com/grafana/grafana/pull/27409)！）让你在分享 dashboard、面板或 Explore 查询时可以生成[短链接](https://grafana.com/docs/grafana/latest/explore/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)。它在 Explore 里尤其有用，因为那里的链接会变得非常长。

## 表格改进与新的图片单元格模式

以前，如果 table 面板里的内容太大，就会被截断。现在，整个单元格的内容在 hover 时都能看全。这是一个小而好的改进，提升了用户体验与可访问性。

此外还有新的图片单元格显示模式。如果字段值是图片 URL 或 base64 编码的图片，你可以把表格配置成以图片形式展示它。

## 新的转换：拼接字段（Concatenate fields）

配合 [reduce 转换器的改进](https://github.com/grafana/grafana/pull/27875)，Grafana 现在支持更健壮的显示选项。例如，假设你的查询返回两个 frame，每个 frame 有两个字段：

现在你可以用新的 **Reduce fields** 选项把每个字段折叠成单独一行：

要在单个 frame 里访问所有值，你可以使用新的 **Concatenate fields** 转换器，把字段对齐到同一个 frame 里：

## Grafana Enterprise 中的数据源使用洞察

这个功能面向持有 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text) 许可的客户，让你跟踪数据源的查询耗时、查询次数和错误次数，从而更好地理解它在组织内是怎样被使用的。这样你就能做出必要的调整，让数据源对团队保持可靠、有用。更多信息见[文档](https://grafana.com/docs/grafana/latest/enterprise/usage-insights/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text#data-source-insights)。

## Grafana Enterprise 中的审计

审计日志让你可以追踪 Grafana 实例里的用户操作——你的日志与指标里可能含有敏感信息。使用这个 Enterprise 功能，你可以更容易地发现和缓解可疑活动，并满足合规要求。更多信息请[阅读文档](https://grafana.com/docs/grafana/latest/enterprise/auditing/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)。

## 面向 AWS 用户的 Sigv4 认证

如果你在用 AWS Elasticsearch，这条消息值得注意：这个版本[启用了 Sigv4 认证](https://github.com/grafana/grafana/pull/27552)，即 AWS 事实上的请求签名流程。在 Grafana 7.3 中，你可以把 Elasticsearch 数据源配置成直接访问你的 Amazon Elasticsearch Service 集群。更多细节请参考 [Elasticsearch 文档](https://grafana.com/docs/grafana/latest/datasources/elasticsearch/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text#aws-signature-version-4-authentication)。

## Elasticsearch 中的多重 pipeline 聚合

这是来自 simianhacker 的[社区贡献](https://github.com/grafana/grafana/pull/27945)。这个高级用户功能让你可以把多个 pipeline 聚合串起来，并把一个聚合的结果用于另一个聚合的结果。例如，用户现在可以通过串联两个 derivative 来计算指标的二阶导数。

假设你在监控服务器的 RAM 使用量，这就让你能洞察每秒分配了多少内存（一阶导数），以及这个分配速度以什么速率变化（加速度，二阶导数）。

## 面向 Excel 的 CSV 导出

在 v7.0 中，我们引入了新的 table 面板和 inspect 模式，其中包含 Download CSV。但「导出 CSV 给 Excel 用」这个能力被去掉了。事实证明，Grafana 用户很爱他们的 Excel！在大量请求之后，这个来自 tomdaly 的[社区贡献](https://github.com/grafana/grafana/pull/27284)把它加了回来。

更多信息请参考 Grafana 文档中的[把原始查询结果下载为 CSV](https://grafana.com/docs/grafana/latest/panels/inspect-panel/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text#download-raw-query-results-as-csv)。

## 插件签名

从 7.0 起，Grafana 就具备在加载后端插件前[验证其签名](https://grafana.com/docs/grafana/latest/plugins/plugin-signature-verification/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)的能力，从而让用户确信自己没有在服务器上运行未经验证的代码。Grafana 插件作者请注意：[在不久的将来，我们会要求所有插件都必须签名](https://docs.google.com/document/d/16WahA8Np76-PjXm-utxucqyDWj6b50j1ebzpQEtW4GE/edit#)。

## 向 dashboard 广播实时更新

最后但绝不是最不重要的：这个很棒的新功能在 7.3 里藏在 feature flag 后面，但我们很兴奋地给你预览一下。**Live** 功能允许你把 dashboard 上的任何更新广播给所有正在看这个 dashboard 的人。你只需要保存 dashboard，所有人就自动看到更新。如果查看者正处于编辑模式、或者有本地未提交的改动，他们会看到一个弹窗，提示要么继续编辑，要么丢弃本地改动以查看更新后的 dashboard。

> 💡 **译注**：实现上它不是「刷新页面」，而是通过 Grafana Live 的 WebSocket 通道推送 dashboard 版本变更事件，客户端收到后决定是重载还是弹窗。这带来一个不明显的边界：广播的是**已保存的版本**，所以未保存的本地编辑不会丢，但也意味着两个人同时编辑会互相覆盖——7.3 的 Live 只解决「看到最新的」，不解决协同编辑的冲突。

## Changelog

完整的新功能、变更与 bug 修复列表见 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 升级 Grafana

[今天就下载 Grafana 7.3，或者在云端试用](https://grafana.com/get/?utm_source=blog&utm_campaign=v73&pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)。

升级 Grafana 安装的更多信息请参考[升级文档](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=grafana-7-3-released-support-for-the-grafana-tempo-tracing-system-new-color-palettes-live-updates-for-dashboard-viewers-and-more&plcmt=in-text)。

想开始用 Grafana？[看这个 webinar](https://grafana.com/go/getting-started-with-grafana/?pg=blog&plcmt=body-txt)，里面有界面与配置的演示。

## 致谢

非常感谢所有通过提交 PR、bug 报告和反馈做出贡献的 Grafana 用户！

---

## 总结

- **7.3 是「追踪闭环」的一版**：Tempo 支持让 7.0 的 trace viewer 有了自家后端，配合 exemplar 形成 指标 → trace → 日志 的下钻路径，这是升级的首要理由。
- **渐变色不只为了好看**：连续配色按 min/max 插值，等于给 table 面板加了一个热力图模式，一眼就能看出分布里的异常区域。
- **社区贡献是这一版的主力**：短链接、CSV 导出 Excel、多重 pipeline 聚合都来自社区 PR，说明 7.x 的扩展点足够让人自己补功能。
- **企业能力继续加厚**：Auditing 与 data source usage insights 都是 Enterprise 限定，OSS 用户看不到——评估升级时要分清版本边界。
- **Live 还在 feature flag 后面**：它能广播已保存的版本，但不做协同编辑冲突处理，生产启用前先在团队内部试。
- 一句话：7.3 不是功能大爆发，而是把 7.0 留下的「追踪最后一公里」接上，并顺手修了一批日常体验。
