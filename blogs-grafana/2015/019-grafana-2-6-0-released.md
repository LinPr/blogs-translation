# Grafana 2.6.0 发布

> 原文标题：Grafana 2.6.0 Released
> 原文链接：https://grafana.com/blog/grafana-2-6-0-released/
> 发布日期：2015-12-15

---

## 核心要点

- v2.6.0 稳定版发布，主角是全新的 Table panel：把 time series 与 logs 渲染成表格，并支持多种列组合方式。
- 同时重写了 InfluxDB 的 query editor，demo 站上另有 "New Features in v2.6" dashboard 可直接试玩新面板与编辑器。
- Elasticsearch 数据源开始支持 pipeline aggregations，CloudWatch 数据源开始支持配置多套凭据。
- 从任意 2.x 版本升级都是安全的，dashboard 向后兼容；提供 Debian/Ubuntu、RPM 系发行版与 Docker 三种安装方式。
- 剩余部分是大量小修复与改进，逐条明细见仓库里的 `CHANGELOG.md`。

## 导读

这是一篇 2.6.0 的发布公告，回答的是「这次升级能多看到什么、要付多少升级成本」。结论有两半：功能上真正新增的只有 Table panel 和重写的 InfluxDB 查询编辑器，外加两个数据源能力补强；而升级成本几乎为零，因为 2.x 之间的 dashboard 保持向后兼容。读完你会知道 Table panel 补上的到底是哪块空白、pipeline aggregation 为什么要在数据源侧做而不是在 Grafana 里算、以及多套 CloudWatch 凭据解决了什么现实问题。

---

我们很高兴地宣布 v2.6.0 稳定版发布。这个版本包含一个全新的 [Table panel](https://grafana.com/docs/reference/table_panel?pg=grafana-2-6-0-released&plcmt=in-text)（原文此处附有示例截图）。

这个新面板相当灵活，提供了多种把 time series 和 logs 以表格形式可视化的方式。本次发布还包括新的 InfluxDB query editor、对 Elasticsearch pipeline aggregations 的支持、对 CloudWatch 多套凭据的支持，以及大量的小修复与改进。

新特性的更多说明请看 [What's New In Grafana v2.6](https://grafana.com/docs/guides/whats-new-in-v2-6?pg=grafana-2-6-0-released&plcmt=in-text) 一文。demo 站上还有一个 [Demo dashboard](https://play.grafana.org/dashboard/db/new-features-in-v2-6)，可以在里面直接试玩新面板和 InfluxDB 编辑器。

![2.6 改动的四处落点：面板侧新增 Table，query editor 侧重写 InfluxDB，数据源侧补上 ES pipeline aggregation 与 CloudWatch 多凭据；查询仍由后端代理转发。](/images/posts/grafana/019-grafana-2-6-0-released/01-panel-to-datasource.svg)

> 💡 **译注**：Table panel 补的是一块长期缺失的空白。在此之前，Grafana 的面板基本只有「画趋势」（Graph）和「显示单个数字」（Singlestat）两类表达，想在 dashboard 里看表格——比如逐行核对某个时间点的数值、把日志按列摊开、或者同时展示多组 series 的字段——通常只能装第三方 table 插件，或者干脆把查询结果导出去看。Table 进入核心面板之后，「看趋势」和「看具体一行数据」可以在同一个 dashboard、同一套查询里完成，这也是它比单纯的图形面板更接近「日志/明细视图」的地方。

> 💡 **译注**：pipeline aggregation 是 Elasticsearch 里的一类聚合，它不直接扫描文档，而是在其他聚合已经算出的结果之上再算一层——典型的如 moving average、derivative，也就是「对桶序列做二次运算」。Grafana 支持它的意义在于把这类计算下推到 Elasticsearch 侧执行：原来要画移动平均曲线，得在 Grafana 里拿原始点自己加工，或者提前在 ES 里建好管道；现在查询里写一条管道聚合，图上的线就是 ES 算完返回的。代价是这依赖 ES 集群版本本身支持管道聚合（该能力自 ES 2.0 引入），老集群上这条选项用不了。

**立即下载 Grafana 2.6**

从任意之前的 2.x 版本升级都是安全的，dashboard 向后兼容。

- [在 Debian / Ubuntu 上安装](https://grafana.com/docs/installation/debian/?pg=grafana-2-6-0-released&plcmt=in-text)
- [在 RPM 系 Linux 上安装（CentOS、Fedora、OpenSuse、RedHat）](https://grafana.com/docs/installation/rpm/?pg=grafana-2-6-0-released&plcmt=in-text)
- [通过 Docker 安装](https://grafana.com/docs/installation/docker/?pg=grafana-2-6-0-released&plcmt=in-text)

### Changelog

2.6 版本所包含全部内容的详细清单以及对应 GitHub issue 链接，请查看 [CHANGELOG.md](https://github.com/grafana/grafana/blob/master/CHANGELOG.md) 文件。

---

#### 感谢项目赞助商

- [Raintank](http://raintank.io)
- [Squarespace](http://www.squarespace.com)
- [Dreamhost](http://www.dreamhost.com)
- [Demonware](http://www.demonware.net)
- [Mediamath](https://developer.mediamath.com/OpenSource)

---

## 总结

- **升级成本为零，收益集中在「看得见的数据形态」**：2.x 内部升级只需换包，dashboard 不需要改；而 2.6 新增的 Table panel 让 dashboard 第一次能正经展示表格化的明细，日志和逐点数值不必再导出去看。
- **Table panel 有适用边界**：它适合「行数可控、需要逐行核对」的场景；把一个大时间范围、高基数的 series 直接塞进表格，只会得到一张又长又难读的表——趋势仍然该交给 Graph。
- **pipeline aggregation 是「把计算挪到数据源」**：好处是传输与前端计算的成本都下降，代价是绑定了 ES 集群版本；如果你的集群还不支持管道聚合，功能开了也用不上。
- **多套 CloudWatch 凭据解决的是多账号/多区域问题**：以前一个数据源一套凭据，跨 AWS 账号看指标要建多个数据源来回切；在同一数据源里放多套凭据，才能在同一个面板里拼不同账号的指标。
- 一句话：2.6 没有架构变更，它是在既有面板—查询编辑器—数据源这条链路上，把每一段的表达能力各补了一块。
