# 项目进展与 GrafanaCon

> 原文标题：Project Update & GrafanaCon
> 原文链接：https://grafana.com/blog/project-update-grafanacon/
> 发布日期：2016-10-12

---

## 核心要点

- 下一个大版本 Grafana 4.0 的核心是告警（alerting），节奏是 10 月底出 beta、GrafanaCon（11 月 30 日–12 月 1 日）之前出 stable。
- 告警被定位成与数据可视化并列的基础能力，因此团队把时间花在打磨 alert rule model 与 execution engine 的设计上，优先保证「未来很多年还能演进」而不是抢工期。
- 想提前试用 4.0 的告警，nightly builds 里已经可用，不必等 beta。
- 第二届 GrafanaCon 回到纽约，两天分别采用单轨（大众话题）与双轨（深入主题），另设 Plugin Lounge，参展项目覆盖 Prometheus、Graphite、InfluxDB、worldPing、Intel、Kentik、Voxter。
- 生态侧同期补了两期 screencast（Ep 9 Elasticsearch、Ep 10 dashboard 的分享与发现）、两个新面板插件（D3 Gauge Panel、Diagram Panel），以及 Prometheus + cAdvisor 的现成 dashboard。
- 作者承认近期 PR 处理滞后，承诺在 v4 发布之后改善。

## 导读

这是一篇 4.0 发布前的进度通报，回答两个问题：告警什么时候能用，以及为什么它比预期慢。结论很明确——beta 定在 10 月底、stable 定在 GrafanaCon 之前，延误的原因是团队选择先把 alert rule model 和 execution engine 的设计做扎实，而不是先堆一个能跑的原型。公告的后半段转向社区：纽约 GrafanaCon 的议程安排、两期新 screencast、两个新面板插件和一批现成 dashboard。读完你会知道 2016 年秋天 Grafana 的能力边界在哪、该去哪些地方找现成资产，以及为什么「先定模型再写引擎」这个决定值得等待。

---

我知道很多人都在等 Grafana 的下一个版本，它会把大家期待已久的告警（alerting）功能和许多其他改进一起带进来。除了数据可视化，我们希望告警也成为 Grafana 的一项基础能力——一项在未来很多年里持续演进、持续变好的能力。这正是我们肯花这么多时间去把 alert rule model（告警规则模型）和 execution engine（执行引擎）的设计做到尽可能扎实、尽可能经得起未来考验的原因。

我们正在赶 10 月底的 beta 版本，目标是让 stable 版本赶在 GrafanaCon 之前发布！你现在已经可以在 [nightly builds](/grafana/download?pg=project-update-grafanacon&plcmt=in-text) 里试用它。

> 💡 **译注**：这里值得留意的不是「晚了多久」，而是为什么要为一套还没露面的功能反复改设计。alert rule model 决定了一条规则如何被表达——查什么、隔多久查、条件怎么组合、状态怎么存、由谁通知；execution engine 决定这条规则如何被调度、被求值、在多副本之间怎么去重。这两样东西一旦对外暴露（写进 API、写进 dashboard JSON、写进配置文件），后面所有 UI、通知渠道、HA 方案都得围着它转，改一次等于让全世界的存量规则跟着迁移。所以在 4.0 之前把模型定死、把引擎的可扩展点留够，比早两个月发一个「能弹出告警」的版本划算得多。

{{< figure src="/images/posts/grafana/029-project-update-grafanacon/01-release-timeline.svg" caption="4.0 的发布节奏：nightly builds 已可试用告警，10 月底 beta，GrafanaCon 之前转 stable；被优先打磨的是 alert rule model 与 execution engine 这两层。" >}}

## 纽约 GrafanaCon（11 月 30 日 – 12 月 1 日）

11 月 30 日（周三）和 12 月 1 日（周四），来纽约参加我们第二届年度 GrafanaCon，与 Grafana 团队以及数百位监控与数据爱好者聚在一起。这场为期两天的活动会带来来自整个 Grafana 社区的内容和讲者，由我——Grafana 的创造者兼项目负责人 Torkel Ödegaard——来主持。

第一天是单轨形式，若干场面向普遍兴趣的演讲和 panel 讨论；第二天则让你撸起袖子，采用双轨形式，讲更细的话题、做更深的剖析。现场还会有一个 Plugin Lounge，展出 Grafana 生态里的各类项目，包括 Prometheus、Graphite、InfluxDB、worldPing、Intel、Kentik、Voxter 等等。

注册费用包含两天的全部内容、一场 after-party，以及茶点。

如果你有意在 GrafanaCon 上演讲，现在提交议题还来得及。

场地和初步的讲者日程很快就会公布。

去 [GrafanaCon.org](https://grafanacon.org) 注册早鸟票。

预注册

### 新 screencast

#### Ep 9 – Elasticsearch

```
在这一集里，我们详细讲了在 Grafana 中使用 Elasticsearch 的多种方式。既覆盖了
graph panel 的基础 metric 查询，也覆盖了更进阶的 templating 与 annotation 查询。
最后我们演示了如何用 table panel 直接展示来自 Elasticsearch 的原始 json 数据。
```

#### Ep 10 – Dashboard 的分享与发现

```
在这一集里，我演示了如何在 Grafana.net 上找到现成的 dashboard，并把它们
极其方便地导入你自己的 Grafana 服务器。同时我也走了一遍任何人都可以
在 Grafana.net 上把自己的 dashboard 分享给整个 Grafana 用户社区的过程。
```

### 新插件

新的 panel、data source 和 app 一直在被加进 [Grafana.net](https://grafana.net?utm_source=Grafana_blog) 上的 [Plugins Repository](https://grafana.net/plugins?utm_source=Grafana_blog)。下面是最近新增的一部分。

```
D3 Gauge Panel

Diagram Panel
```

### 新 dashboard

[Grafana.net](https://grafana.net?utm_source=Grafana_blog) 上的 [Dashboard Repository](https://grafana.net/dashboards?utm_source=Grafana_blog) 正在迅速变成一座宝库，里面是各种 collector 和 data source 的现成、可复用的 dashboard。

[Prometheus](/oss/prometheus/?pg=project-update-grafanacon&plcmt=in-text) 和 cAdvisor。

还有更多 dashboard 值得点出来。与其在这里一一列举，不如直接去 [Grafana.net](https://grafana.net/dashboards?utm_source=Grafana_blog) 看完整列表。

{{< figure src="/images/posts/grafana/029-project-update-grafanacon/02-community-entries.svg" caption="公告里提到的三条社区入口：screencast 教怎么用、插件扩展面板与数据源、dashboard 仓库提供开箱即用的成品，三者都汇聚在 Grafana.net。" >}}

### 致谢

衷心感谢所有热情的 Grafana 用户和开发者，你们一直在提交 bug report、feature request 和 pull request。我知道我们最近在处理 PR 上是落后的，希望能在 v4 发布之后把这件事改善起来。

下次见，继续画图！

Torkel Ödegaard

---

## 总结

- **这次公告真正的信息是节奏，不是功能**：beta 10 月底、stable 赶在 GrafanaCon 前，等于把 4.0 的公众可用时间钉在了 2016 年 11 月底；谁要评估告警能不能替代外部告警系统，得按这个时间表安排。
- **「先定模型再写引擎」是有代价的选择**：换来的是未来多年不用推翻重来的规则语义，代价是功能面世被推迟，以及 PR 积压进一步恶化——公告里作者自己也承认了这一点。
- **nightly builds 是当时唯一的提前通道**：不想等 beta 的团队只能跟 nightly，而这批构建不带任何稳定性承诺，不适合放进生产。
- **生态资产已经在成型**：screencast（Ep 9/10）、插件（D3 Gauge、Diagram）、dashboard 仓库三处入口都挂在 Grafana.net 上，说明 2016 年的 Grafana 竞争点已从「能画图」转向「有多少现成东西可以直接拿来用」。
- 一句话：4.0 的告警还没到，但它的设计取舍已经先摆在了台面上。
