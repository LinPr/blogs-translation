# Grafana 3.1 Beta 发布

> 原文标题：Grafana 3.1 Beta Released
> 原文链接：https://grafana.com/blog/grafana-3-1-beta-released/
> 发布日期：2016-06-24

---

## 核心要点

- 3.1 beta 的整条主线是「让 dashboard 能被传播」：Grafana.net 上线 Dashboard Repository，支持浏览、搜索、上传、下载仪表盘。
- 导出格式升级：导出的 JSON 会记录每个 panel 用到哪些 **data source 类型**，导入时据此弹出向导让人选数据源、填 metric prefix。
- 导入只接受 **v3.1+ 导出**的 dashboard 文件，因为更早的 JSON 里没有 data source 类型信息。
- 当前 time range 与全部 template variable 的值**始终同步进 URL**，复制地址栏即可分享当前视图，不再依赖 Share 弹窗。
- 新增 **Constant** 模板变量（常用来表示 metric prefix），让同一张 dashboard 能套用到不同前缀的 Graphite 部署。
- 三项破坏性变更：日志格式改变、Graph panel 移除 Graphite PNG 渲染、不再支持从 1.x（ES / Influx 0.8 存储）迁移 dashboard；alerting 仍不在 3.1 里。

## 导读

这篇是 3.1 beta 的发布说明，回答的问题是「dashboard 怎么从一个人的屏幕搬到另一个人的屏幕上」。结论是 Grafana 把这件事拆成了三段：导出时把数据源依赖写进 JSON，Grafana.net 做中转与发现，导入时用向导补齐本地差异（数据源映射、metric prefix）。除此之外还有两个顺手但影响深远的改动——URL 变成视图状态的完整载体，Constant 变量让「同一张图、不同前缀」不再需要复制粘贴。读完你能判断自己的 dashboard 生态是否已经准备好迁移，也能知道升级前必须先处理哪几处破坏性变更。

---

Grafana 3.1 beta 现在可以下载了！这个版本我们把重点放在「让监控更协作」上：让 Grafana 用户能轻松分享和发现 dashboard 定义。Grafana.net 上新增了 dashboard 专区，你可以在那里发现并分享面向常见基础设施与服务器应用的仪表盘。

## 版本亮点

- **[Grafana.net](https://grafana.net) 上的 Dashboard Repository**：现在可以浏览和上传 dashboard。
- **Dashboard** 的 time range 与变量取值现在**始终**与 URL 同步。
- 新增 **Constant Template Variable**，让 dashboard 更容易分享（可当作 metric prefix 使用）。
- **Singlestat** 现在可以把数值区间映射成文本。
- **Metrics**：Grafana 现在支持上报自身的指标。
- [完整 changelog](https://github.com/grafana/grafana/blob/master/CHANGELOG.md)

### Dashboard 的导出与导入

导出功能现在从 share 菜单进入。

从 Grafana 3.1 导出的 dashboard 比以前更容易移植，别人也更容易导入。导出过程会从 dashboard 中提取信息，比如各个 panel 使用了哪些数据源类型，这些信息会被写进导出的 dashboard 定义里。于是当你或别人导入这张 dashboard 时，系统会要求选择数据源，以及填写可选的 metric prefix。

原文配图展示的是新的导入弹窗，它给出三种导入 dashboard 的方式。值得一提的新增能力是：可以直接从 [Grafana.net](https://grafana.net) 导入 dashboard。

导入流程的下一步：

在这里你可以修改 dashboard 的名字，并挑选这张 dashboard 要使用哪些数据源。原文配图展示的是一张面向 Graphite 的 CollectD dashboard，它要求指定一个 metric prefix。

> 💡 **译注**：为什么非要等到 3.1 才能「自动提示选数据源」？因为 dashboard JSON 里存的是 `datasource` 这个名字，而名字是每个 Grafana 实例的本地配置——同一张图在我这儿叫 `Graphite Prod`，到你那儿可能叫 `graphite`。早期版本导出的 JSON 连「这是哪一类数据源」都没记，导入方只能靠猜或用错的源渲染出一片空图，所以以前的分享基本靠口头交代。3.1 的做法是把「类型」也写进 JSON（名字仍然只是提示），导入时由向导做一次显式映射，把机器无法猜测的那部分交回给人。

{{< figure src="/images/posts/grafana/026-grafana-3-1-beta-released/01-dashboard-portability.svg" caption="dashboard 的传播链路：3.1 在导出时把 panel 依赖的 data source 类型写进 JSON，Grafana.net 承担中转与发现，导入向导再把本地数据源和 metric prefix 映射回去。" >}}

### 发现 dashboard

在 [Grafana.net](https://grafana.net) 上，你现在可以浏览和搜索 dashboard。我们已经先放了一些上去，而且每天都有更多在上传。要导入一张 dashboard，只需复制它的 URL 然后回到 Grafana：打开 Dashboard Search -> Import -> 粘贴 [Grafana.net](http://Grafana.net) Dashboard URL。

### 分享 dashboard

如果你有一张很棒的 MongoDB、Nginx 或 Cassandra dashboard，为什么不分享给全世界呢？

先注册一个 [Grafana.net](https://grafana.net) 账号并登录，然后进入你的个人主页。

在那里点击 Dashboards，再点 `Add Dashboard` 按钮。

选择你从 Grafana 导出的 dashboard JSON 文件。目前我们只接受从 Grafana v3.1+ 导出的 dashboard，因为只有这些 dashboard 才包含 panel 所用数据源类型的信息。

点下 `Upload Dashboard` 按钮后，你会进到 dashboard 页面，在那里可以修改 dashboard 名称、描述，添加截图，最重要的是你可以写一份详细的 README（Markdown 格式），说明你为指标采集器（CollectD 或类似工具）用的是哪套配置。

一切满意之后，你就可以发布（publish）这张 dashboard，让它公开可访问。

> 💡 **译注**：注意这里的「发布」是不可逆的公开动作，只有上传者自己能撤销。README 之所以被专门强调，是因为 dashboard 只描述「怎么展示」，不描述「数据是怎么产生的」——同一份 CollectD 模板，配上 `collectd_default` 前缀和配上按主机切分的前缀，得到的是完全不同的图。不把采集端配置写清楚，别人导入后大概率看到一张全空的 dashboard，然后来问你。

### Dashboard URL

在 Grafana 3.1 里，当前 time range 与模板变量的取值始终同步到 URL 上。这意味着你随时可以复制当前的 Grafana URL 发给同事，而不必再走 Share 弹窗。

> 💡 **译注**：这一条看着小，实际改的是 Grafana 的「状态模型」：以前 URL 只标识 dashboard，视图状态活在浏览器内存里，所以「分享当前视图」必须借 Share 弹窗生成一次性的快照链接（把整份 dashboard 数据推到 snapshot.raintank.io 换回一个短链）。把 time range 与变量值放进 URL 之后，URL 就成了一整份可复现的视图描述——刷新不丢状态、后退能回到上一个时间窗，也顺带让监控面板可以当告警工单里的证据链接用。

### 内部指标

你想不想要「关于看指标这件事」的指标？你当然想！这个版本里我们加入了对把 Grafana 自身指标发送到 graphite 的支持。发送间隔和服务器地址在配置文件里设置。

### 破坏性变更

- **Logging**：日志格式有改动，以改进日志过滤。
- **Graphite PNG**：Graph panel 移除了对 Graphite PNG 的支持（请改用 Grafana 原生的 PNG 渲染）。
- **Migration**：不再支持从 1.x（存放在 ES 或 Influx 0.8 中）迁移 dashboard。

> 💡 **译注**：三项里最容易在升级时被忽略的是 Migration 这一条——它不是「迁移会变慢」，而是「迁移代码被直接删掉了」。如果你的 Grafana 还连着 1.x 时代的 Elasticsearch 或 InfluxDB 0.8 元数据存储，升级到 3.1 之后那些 dashboard 就再也拉不出来了，唯一路径是先在旧版本（2.x）里完成迁移并导出成 JSON。另外 Graphite PNG 下线是因为它把渲染责任交给 graphite-web：图上的时间轴、图例、阈值线都不受 Grafana 控制，和 panel 内的其他图表永远对不齐，官方原生 PNG 渲染才是统一画法的那条路。

### Alerting 进展

我们已经在 alerting 上投入了很长时间，目前进展可观。这是个被寄予厚望、也很重要的功能，我们想把它做对。它还没准备好随 v3.1 发布，但我们希望在 3.1 稳定版发布后不久就把它合并进 master。

下面是进展演示：你可以通过可视化地拖拽分级手柄来设置告警阈值。

> 原文此处另有若干操作截图（导入弹窗的三选一、导入第二步的数据源选择、Grafana.net 上的 dashboard 列表、上传页、以及拖拽设置告警阈值的演示），原文未提供可引用的图片地址，故此处以文字说明代替。

### 致谢

非常感谢所有通过提交 PR、bug 报告和反馈来参与贡献的 Grafana 用户！

下载 Grafana 3.1。Live Demo。

---

## 总结

- **3.1 的增量是「可移植性」而不是「新面板」**：核心变化在于 dashboard 定义本身变得更自描述（带数据源类型），从而让导入向导能替人做一部分决策。
- **分享有版本门槛**：只有 v3.1+ 导出的 JSON 才能上传到 Grafana.net，也无法从更早的版本「后来补上」——要分享就得先用 3.1 重新导出一次。
- **导入不是一键还原**：数据源名称、metric prefix 这些实例级差异必须由人确认，向导只负责把它们问出来，不会替你猜。
- **URL 同步改变了协作方式**：从此「把地址栏复制给同事」就能复现同一视图，这比生成快照链接更轻，也意味着 URL 长度会随 template variable 数量增长。
- **升级前先处理迁移路径**：从 1.x（ES / Influx 0.8）迁移 dashboard 的能力已被移除，必须在 2.x 上完成导出再上 3.1；同时检查是否有面板依赖 Graphite PNG。
- 一句话：3.1 把 dashboard 从「一台实例上的配置」变成了「可以在人之间流动的产物」，代价是导入环节多了一步人工映射。
