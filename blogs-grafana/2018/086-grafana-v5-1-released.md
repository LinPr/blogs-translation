# Grafana v5.1 正式发布

> 原文标题：Grafana v5.1 Released
> 原文链接：https://grafana.com/blog/grafana-v5-1-released/
> 发布日期：2018-04-27

---

## 核心要点

- 5.1 的定位不是加功能而是「磨边」：5.0 是一次大重构，5.1 专心把重构留下的粗糙处打磨掉，只引入两个新特性。
- 两个新特性是 **Prometheus 直方图可在 Heatmap 面板渲染** 与全新的 **Microsoft SQL Server（MSSQL）核心数据源**，后者支持 SQL Server 2005 及以上（含 Azure SQL Database）。
- Docker 镜像是破坏性变更：容器内 grafana 用户的 UID 变了，5.1 之前建的数据卷文件权限不再正确，升级必须按官方迁移文档处理。
- 滚动体验回退到「原生滚动 + 局部自定义滚动条」：5.0 引入的滚动条组件接管了整页滚动，造成大量问题。
- panel 支持跨 dashboard 复制粘贴，Graph 面板的左右 Y 轴零点对齐在 issue 躺了三年多之后终于实现。

## 导读

这是 Grafana v5.1 的官方发布公告。它回答的问题是：在 5.0 这次「大重构」之后，5.1 到底补了什么、升级要不要小心。文章的口径很明确——5.1 是一次「收敛版」，重点是把 5.0 引入的新功能磨平，所以全文只列了两个真正的新特性：Prometheus 直方图终于能画成热力图，以及内置的 MSSQL 数据源。这两件事的分量其实都不轻：前者让「延迟分布随时间的变化」第一次能在 Grafana 里直接看，后者把 Grafana 推进了大量以 SQL Server 为数据仓库的企业环境。另外三件值得注意的事是：滚动体验回归原生、panel 支持跨 dashboard 粘贴、以及 Docker 镜像的破坏性权限变更。读完你能拿到 5.1 的完整特性清单，也能明确升级前必须先做的那一步——迁移数据卷的文件属主。

---

5.0 这次大版本包含了很多新功能，因此 Grafana 5.1 的发布重点放在「把粗糙的边角磨平」以及对部分新功能做迭代上。

**立即下载 Grafana 5.1**

## 发布亮点

本次包含两个新特性：对 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-v5-1-released&plcmt=in-text) 的 Heatmap 支持，以及一个面向 Microsoft SQL Server 的新核心数据源。

另一个亮点是 Grafana docker 容器的改版，让它更容易运行和管控；但要注意这里有一个关于文件权限的破坏性变更，会影响已经带数据卷的现有容器。

我们从了不起的社区收到了大量有用的改进建议、bug 报告和 Pull Request。谢谢大家！更多细节见[完整 changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

- [改进的滚动体验](#改进的滚动体验)
- [改进的 docker 镜像](#改进的-docker-镜像)——带破坏性变更！
- [Prometheus 的 Heatmap 支持](#prometheus-的-heatmap-支持)
- [Microsoft SQL Server](#microsoft-sql-server) 作为指标与表格数据源！
- [面板的复制粘贴](#向-dashboard-添加新面板)以及向 dashboard 添加面板时的其他改进
- [Graph 面板左右 Y 轴零点对齐](#graph-面板左右-y-轴零点对齐)

## 改进的滚动体验

在 Grafana v5.0 里我们引入了一个新的滚动条组件。不幸的是这带来了大量问题，在某些场景下还让原生滚动功能失效了。Grafana v5.1 为所有页面提供了原生滚动条，同时为 dashboard 网格与面板提供一个不会覆盖原生滚动功能的滚动条组件。我们希望这些改动与改进能让 Grafana 的用户体验好得多！

## 改进的 Docker 镜像

Grafana v5.1 带来了改进后的官方 docker 镜像，它应当能让 Grafana docker 镜像更容易运行和使用，同时给用户更多控制权去决定怎么用、怎么跑它。

我们更换了在 docker 容器内运行 Grafana 的 grafana 用户的 id。不幸的是，这意味着 5.1 之前创建的文件在后续版本里不再拥有正确权限，从而引入了一个破坏性变更。我们做这个改动，是为了让你更容易控制 Grafana 以哪个用户身份运行。

请阅读[更新后的文档](https://grafana.com/docs/installation/docker/?pg=grafana-v5-1-released&plcmt=in-text#migration-from-a-previous-version-of-the-docker-container-to-5-1-or-later)，其中包含迁移说明与更多信息。

> 💡 **译注**：这条权限变更的坑在于它「不像破坏性变更」——容器照样能起来，只是 Grafana 写不进自己的 sqlite（`grafana.db`），表现为启动日志里反复出现权限错误、或者你已经建好的 dashboard 忽然全不见了。根因是宿主机上的数据卷目录属主仍是旧 UID，新容器里的 grafana 进程以新 UID 运行、对目录无写权限。修复要在**宿主机**上对数据卷里的文件重新 `chown`，而不是进容器里改；另外如果你用 Kubernetes 的 `securityContext.fsGroup` 或在 Deploy 里钉死了 `runAsUser`，也需要跟着新 UID 一起改，否则下次滚动更新又会翻车。

## Prometheus 的 Heatmap 支持

Prometheus 数据源现在支持把 Prometheus 直方图转换到 Heatmap 面板。Prometheus 直方图是一个强大的特性，我们非常高兴终于能让用户把它们渲染成热力图。[Heatmap 面板文档](https://grafana.com/docs/features/panels/heatmap/?pg=grafana-v5-1-released&plcmt=in-text#pre-bucketed-data)里有更多关于如何使用它的信息。

下图示意直方图的累积桶如何变成热力图的一格：

![Prometheus 的直方图是累积桶（_bucket{le=...}），Grafana 先取差值得到每桶增量，再把「桶边界 × 时间片」铺成网格——颜色深浅就是该时间片落入该桶的请求数，这比 P99 单线更能看出分布的双峰与长尾。](/images/posts/grafana/086-grafana-v5-1-released/01-histogram-heatmap.svg)

另一个改进是 Prometheus 查询编辑器现在支持模板变量的自动补全。更多信息见 [Prometheus 数据源文档](https://grafana.com/docs/features/datasources/prometheus/?pg=grafana-v5-1-released&plcmt=in-text)。

## Microsoft SQL Server

Grafana v5.1 现在内置了一个 Microsoft SQL Server（MSSQL）数据源插件，可以查询并可视化任何 Microsoft SQL Server 2005 或更新版本中的数据，包括 Microsoft Azure SQL Database。你的 MSSQL 里有指标或日志数据吗？现在你就能把这些数据可视化，并像使用 Grafana 其他核心数据源那样在上面定义告警规则。

[在 Grafana 中使用 Microsoft SQL Server 的文档](https://grafana.com/docs/features/datasources/mssql/?pg=grafana-v5-1-released&plcmt=in-text)有更详细的上手信息。

### 向 Dashboard 添加新面板

向 dashboard 添加新面板的控件现在包含面板搜索，并且已经可以在 dashboard 之间复制粘贴面板。

通过在某个 dashboard 中复制面板，它会被显示在 `Paste` 标签页里。当你切换到另一个 dashboard 时，就可以把复制的面板粘贴进去。

### Graph 面板左右 Y 轴零点对齐

让 Graph 面板左右 Y 轴的零点对齐的这个[功能请求](https://github.com/grafana/grafana/issues/1271)已经挂了三年多。现在它终于实现了——更多信息见 [Graph 面板文档](https://grafana.com/docs/features/panels/graph/?pg=grafana-v5-1-released&plcmt=in-text)。

## 其他亮点

- **Table 面板**：新增的增强包括支持把数值/数值范围映射为文本，以及额外的单位。更多信息见 [Table 面板文档](https://grafana.com/docs/features/panels/table_panel/?pg=grafana-v5-1-released&plcmt=in-text#string)。
- **新的变量插值语法**：我们现在支持一个新的变量渲染选项，让用户完全控制值该如何渲染。更多细节见[变量文档](https://grafana.com/docs/reference/templating/?pg=grafana-v5-1-released&plcmt=in-text#advanced-formatting-options)。
- **改进的 provisioned dashboard 工作流**。更多细节见[这里](https://grafana.com/docs/v5.1/guides/whats-new-in-v5-1/?pg=grafana-v5-1-released&plcmt=in-text#improved-workflow-for-provisioned-dashboards)。

## Changelog

完整的特性、变更与 bug 修复列表请看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)。

## 总结

- 5.1 是「收敛版」而非「功能版」：两个新特性之外，其余全是对 5.0 新功能的打磨，升级风险主要来自兼容性而非新代码。
- Prometheus 直方图进 Heatmap 是这一版最实用的能力，它把「延迟分布」从单一分位数曲线变成可看双峰与长尾的二维热力图。
- MSSQL 数据源让 Grafana 能直接读企业既有的 SQL Server 数据，把「指标在业务库里」的场景纳入了同一套 dashboard 与告警。
- Docker 镜像的 UID 变更是唯一必须提前处理的事项：宿主机上数据卷的文件属主、K8s 里的 `runAsUser`/`fsGroup` 都要同步更新。
- 零线对齐这种「三年的老 issue」被修掉，说明 5.1 的迭代重心确实在体验细节上——这类改动不会出现在功能列表里，但会明显影响读图时的判断。
