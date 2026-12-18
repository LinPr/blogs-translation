# Grafana 1.6.0 发布

> 原文标题：Grafana 1.6.0 released.
> 原文链接：https://grafana.com/blog/grafana-1-6-0-released/
> 发布日期：2014-06-17

---

## 核心要点

- v1.6.0 是当时一个相当大的版本，包含大量小改进与新功能，可[下载](https://grafana.com/get?pg=grafana-1-6-0-released&plcmt=in-text)。
- 首次支持 [OpenTSDB](http://opentsdb.net/) 作为指标数据源，Grafana 从「Graphite 前端」变成多数据源前端。
- row 编辑改为右侧菜单，可直接上移/下移、设置高度、添加 panel、删除，行的添加与移动一并改进。
- InfluxDB 侧连补三项：查询编辑器更紧凑、可按列 group by 把单条 series 拆成多条、可用 filtering（templated queries）。
- `graphite` panel 正式更名为 `graph`，老 dashboard 仍可正常打开。

## 导读

这篇是 1.6.0 的发布说明，回答的是「这一版给 Grafana 加了什么能力」。最重要的不是某个界面细节，而是数据源从 Graphite 一家扩到三家：OpenTSDB 的加入，加上 InfluxDB 侧的 group by 与模板化查询，让 Grafana 开始具备「同一个 dashboard 里对不同后端做同一套可视化」的雏形。同时 `graphite` 面板改名 `graph` 是个小而关键的信号——面板不再绑定具体后端。读完你能知道升级后哪些编辑动作变快了、InfluxDB 的 group by 解决的是什么问题，以及这次改名对老 dashboard 有无影响。

---

今天发新版本！v1.6.0 现在可以[下载](https://grafana.com/get?pg=grafana-1-6-0-released&plcmt=in-text)。

这是一个相当大的版本，包含许多小的改进和新功能。

### OpenTSDB

这个版本是首个初步支持 [OpenTSDB](http://opentsdb.net/) 作为指标数据源的版本。配置方法见文档中的[如何配置 opentsdb](https://grafana.com/docs/features/opentsdb?pg=grafana-1-6-0-released&plcmt=in-text)。

> 💡 **译注**：在 1.6.0 之前，Grafana 的查询模型基本是照着 Graphite 的 `/render` 接口长的——target 就是一串 Graphite 函数表达式。接入 OpenTSDB 意味着要抽象出「metric + tags + aggregator + downsample」这套别后端的概念，并把面板的查询编辑器按数据源拆开。这是 Grafana 后来能同时支持 Prometheus、Loki、Tempo 的起点：面板只负责画，查询语言交给数据源插件。

### Dashboard 编辑改进

添加、移动、修改 row 设置以及添加 panel 都有大幅改进。row 右侧的编辑图标改成了一个菜单，里面有上移/下移 panel、设置高度、添加 panel 和删除的快捷操作。

### InfluxDB 查询编辑器改进

查询编辑器增强了，空间利用更高效。

### InfluxDB group by

现在你可以点击加号图标并指定一个用于 group by 的列，把单条 InfluxDB series 拆成多条 Grafana series。

### InfluxDB filtering / templated queries

现在可以在 InfluxDB 上使用 filtering 功能（templated queries）。

### 变更

graphite panel 现在被重命名为 `graph`。老 dashboard 仍然可以正常工作。

这个版本还有很多其他改动与改进，完整 changelog 见[下载](https://grafana.com/get?pg=grafana-1-6-0-released&plcmt=in-text)页。

---

![1.6.0 的分层：查询编辑器从 Graphite 专用逻辑里抽出，成为数据源可选的一层，Graphite 与 InfluxDB 各自实现自己的编辑器。](/images/posts/grafana/005-grafana-1-6-0-released/01-datasource-layers.svg)

## 总结

- **这一版的实质是数据源解耦**：OpenTSDB 支持迫使查询编辑器与面板分离，`graphite` 改名 `graph` 是同一件事在命名上的体现，老 dashboard 不受影响。
- **InfluxDB 支持在 1.6.0 才算能用**：group by 解决的是「一条 series 里混了多个维度、需要拆线画」这个具体问题，模板化查询则让面板能随变量切换。
- **编辑体验的收益是操作次数**：row 的移动、高度、加 panel、删除从「点进设置页」变成右侧菜单一步到位，改布局的成本明显下降。
- **适用边界**：这里说的是「初步支持」，OpenTSDB 的查询能力当时远不及 Graphite 侧成熟，别指望功能对等。
- 一句话：1.6.0 让 Grafana 从「Graphite 的可视化前端」变成了「多数据源的可视化前端」。
