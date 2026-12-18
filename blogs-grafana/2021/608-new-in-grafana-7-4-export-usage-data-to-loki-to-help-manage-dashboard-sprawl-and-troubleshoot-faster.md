# Grafana 7.4 新特性：把使用数据导出到 Loki，治理 dashboard 蔓延并更快排障

> 原文标题：New in Grafana 7.4: Export usage data to Loki to help manage dashboard sprawl and troubleshoot faster
> 原文链接：https://grafana.com/blog/new-in-grafana-7-4-export-usage-data-to-loki-to-help-manage-dashboard-sprawl-and-troubleshoot-faster/
> 发布日期：2021-03-03

---

## 核心要点

- Grafana 7.4 起，Grafana Enterprise 客户可以把 usage insights 的**原始事件**以日志形式导出到 Loki，不再只能看内置的聚合视图。
- 推动这个功能的是一个数字：管理员估计**近 60% 的 dashboard 可能根本没人用**。
- 导出的日志包含每一次 dashboard 访问与数据源查询的明细，够用来做「最慢的查询」「最热门的 dashboard」「用户遇到最多的错误」三类面板，且可按数据源维度拆分。
- 原始数据落在 Loki 之后，用 LogQL 就能临时查询、直接在 Grafana 里出图，不需要外部工具或额外插件；做了高可用的部署还能按 host 区分。
- 7.0 的 usage insights 刻意只做聚合、零外部依赖；之所以到 7.4 才开放原始日志，是因为内部先为审计日志（audit logs）写了 Loki exporter，同一条通道可以直接复用。

## 导读

这篇是 Grafana 7.4 里 usage insights 日志导出功能的发布说明，回答的是「dashboard 太多、没人清理、坏了也查不出来」这类组织级问题该怎么用数据下手。结论是：把每次访问和每次查询的原始事件导进 Loki，让管理员像查日志一样查 Grafana 自己的使用情况，从「猜哪个 dashboard 重要」变成「按访问量、错误率、查询耗时排序」。读完你会知道这个功能只对 Enterprise 客户开放、能回答哪几类问题，以及为什么 7.0 先做聚合、到 7.4 才开放原始数据。

---

我们最初在 [Grafana 7.0](https://grafana.com/docs/grafana/latest/enterprise/usage-insights/) 中发布了 usage insights 这项 Enterprise 功能，起因是客户反馈：他们希望更清楚地了解自己的用户是怎么使用 Grafana 的——访问了哪些 dashboard、查询了哪些信息、在什么地方遇到问题。

我们从中得到的结论是：dashboard 蔓延（dashboard sprawl）是个真问题。**管理员估计，将近 60% 的 dashboard 可能根本没有人用。**

dashboard 越多，效率也越低；反过来，**usage insights 可以成为修复坏掉的 dashboard 和数据源的起点，或者说一种变通手段**。借助[改进后的 dashboard 排序](https://grafana.com/docs/grafana/latest/enterprise/usage-insights/improved-search/)，管理员可以聚焦在报错最多的那些 dashboard 上；而[数据源洞察（data source insights）](https://grafana.com/docs/grafana/latest/enterprise/usage-insights/dashboard-datasource-insights/#data-source-insights)把每个数据源的全部信息集中在一处，让管理员既能优先处理最容易出错的面板，也能更了解它们的使用情况。

但客户想要更细的用量数据和更强的定制能力。虽然像上面说的那样，一部分 usage insights 已经可以可视化，但用户拿不到原始数据，所以能做的事很有限。

于是有了 [Grafana 7.4](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/)。在这个版本里，Grafana Enterprise 客户可以把[原始的 usage insights 事件以日志形式导出](https://grafana.com/docs/grafana/latest/enterprise/usage-insights/export-logs/)到 [Loki](https://grafana.com/oss/loki/)，再用这些数据做出细粒度的 dashboard，展示用户究竟是怎样在 Grafana 里工作的。

![usage insights 的原始事件由 Grafana Enterprise 内的 Loki exporter 以日志形式写出，落进 Loki 后再用 LogQL 查询、在 Grafana 里出图——观测对象从「被监控系统」变成了「Grafana 自己」。](/images/posts/grafana/608-new-in-grafana-7-4-export-usage-data-to-loki-to-help-manage-dashboard-sprawl-and-troubleshoot-faster/01-usage-insights-to-loki.svg)

日志包含每次 dashboard 访问和每次数据源查询的细节，因此 Grafana 管理员可以更快地排障、更快地帮到具体某个用户。管理员也可以按自己的需要组织和展示这些数据，例如：

- 最慢的查询（全部数据源，或按单个数据源拆开看）
- 最受欢迎的 dashboard
- 用户遇到最多的错误（全部数据源，或按单个数据源拆开看）

管理员还能做临时查询、直接搭建 Grafana dashboard，不需要外部工具或额外插件。对于把 Grafana 配成高可用的用户，还可以按 host 方便地区分各自的数据。

> 💡 **译注**：这里的关键不是「多了一个导出开关」，而是把治理对象换了个方向。7.0 的 usage insights 只给出预先算好的聚合数——访问次数、错误次数——你能看到排名，但没法回答「上周三 A 团队那批慢查询到底慢在哪条语句上」。日志形态保留了每一次事件的原始字段，于是同一个 Loki 数据源既支持按时间范围过滤，也支持按用户、数据源、dashboard 任意切片，这正是「临时查询」敢承诺不用外部工具的前提。反过来说，代价是你要自己承担 Loki 的存储与保留策略：事件量和使用人数成正比，长期留存并不便宜。

Loki 里的用量数据还能帮你找出网络里那些在不同方面特别擅长使用 Grafana 的人。人们常把管理员当成 Grafana 万事通，但事实未必如此。usage insights 能让你更清楚地看到谁在下面这些方面用得多、用得溜：

- 某个特定的数据源
- dashboard
- 某些特定的应用

在 Grafana 7.0 里，我们从基于聚合数据、没有任何外部依赖的 usage insights 功能做起；但给客户开放这些明细日志，一直是我们想做的事。后来我们在内部为审计日志写了一个 Loki exporter，把这套支持扩展到 usage insights、允许把原始数据导出到 Loki，就变得容易多了。

> 💡 **译注**：为什么先有审计日志、后有使用日志？两者共享同一套「Grafana 内部事件 → exporter → Loki」的管线，差别只在事件类型与字段结构。文中明确说，内部为 audit logs 写出 Loki exporter 之后，把这套支持扩展到 usage insights 就容易多了——先把最难的那段基础设施做出来，后面的功能只需接上去，这是产品演进里很常见的顺序。

## 进一步了解 Grafana Enterprise Logs

这个功能的发布，恰好赶上 [Grafana Enterprise Logs](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/) 上线。Grafana Enterprise Logs 建立在 Loki 之上，在日志索引、存储和管理控制上走的是一条独特的路子，让企业能够安全地大规模运行它。组织里的每个人都能访问到与自己相关的全部日志数据；而那些有特定安全策略、或身处受监管行业的公司，可以借助内置的 Grafana 界面轻松管理权限和设置、把资源授权给需要的人，同时不牺牲成本。

我要感谢我的同事 Jon Gyllenswärd 和 Joan López de la Franca 在这个功能上的工作，以及 Michelle Tan 和 Mitch Seaman 对这篇博文的帮助。

3 月 18 日我们有一场一小时的网络研讨会，会更深入地讲 Grafana Enterprise Logs。现在就注册[「Grafana Enterprise Logs: Logging with security and scale」](https://grafana.com/go/webinar/grafana-enterprise-logs-logging-with-security-and-scale/)。

你也可以[进一步了解 Grafana Enterprise Logs](https://grafana.com/docs/enterprise-logs/latest/)，如果想试用，[联系我们](https://grafana.com/contact?about=grafana-enterprise-logs)。

---

## 总结

- **这是一次「把可观测性用在自己身上」的动作**：Grafana 用 Loki + LogQL 观察 Grafana，治理的是组织内部的 dashboard 资产，而不是外部服务。
- **前提是先承认 dashboard 会腐烂**：近 60% 的 dashboard 可能没人在用这个数字，说明靠「建之前想清楚」解决不了问题，只能靠持续用数据清理。
- **边界很清楚**：功能只对 Grafana Enterprise 开放；日志导出到 Loki 之后，存储成本、保留周期、Loki 集群容量都归你自己管。
- **原始日志 > 预聚合指标，但两者不冲突**：日常巡检看 7.0 就有的聚合视图（零依赖、开箱即用），需要追个案、做定制报表时再下钻到 Loki 里的原始事件。
- **高可用部署记得按 host 分**：多副本场景下同一份使用数据会从不同实例写出，按 host 拆分才能定位到具体节点。
- 一句话：7.4 把 Grafana 自身的使用行为变成了可被 Grafana 查询的数据。
