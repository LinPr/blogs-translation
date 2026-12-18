# 我们如何改进 Grafana 的告警状态历史，让你对告警数据获得更好的洞察

> 原文标题：How we improved Grafana’s alert state history to provide better insights into your alerting data
> 原文链接：https://grafana.com/blog/how-we-improved-grafanas-alert-state-history-to-provide-better-insights-into-your-alerting-data/
> 发布日期：2023-07-11

---


## 核心要点

- 9.0 发布后不久，我们就着手提升 Grafana Alerting 使用其 SQL 数据库的效率
- 在 Grafana 9.0 中，作为推出新版 Grafana Alerting 系统的一部分，我们引入了一个简单的引擎，用来存储告警规则状态变化的记录
- 但有了 Grafana 9.0 中 Grafana Alerting 增强后的灵活性，很快就显现出这个 UI 力不从心
- 自我们在 9.0 中发布新版 Grafana Alerting 体验以来，Grafana Alerting 比以往任何时候都更好用
- 它基于时间的保留策略也对我们有利：用 Loki 存储状态历史日志时，我们终于能保证一个固定的保留时间——在 Grafana Cloud 中长达 60 天

## 导读

Prometheus 告警模型是每个可观测性工具箱中一件灵活的工具。配上 Grafana 数据源之后，你可以用 Prometheus 定义的、久经战阵的标签语义与告警状态机，轻松地针对任何位置上的任何数据做告警。（全文分 3 个小节展开。）

---

工程师们常常想看到告警随时间的模式，以便观察趋势、做出预测，甚至调试那些触发过于频繁的告警。了解告警规则的行为，对维持系统健康、减少误报、以及对可观测性系统建立信心都至关重要。

正因如此，我们把 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt) 中的告警状态历史系统从底层彻底重做了。现在你可以利用 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 强大的查询能力，配合重新设计并增强的用户界面，在 Grafana OSS、Grafana Cloud 和 Grafana Enterprise 中分析、追踪告警行为，并围绕它构建仪表盘。

> 💡 **译注**：这里的「告警状态历史（alert state history）」容易和「告警历史」混淆，值得区分一下：
>
> - **告警历史**记录的是「告警事件」：什么时候触发了、什么时候恢复了、通知发给了谁。粒度是**事件**。
> - **告警状态历史**记录的是「状态迁移」：某条告警实例在某个时刻从 `Normal` 变成 `Alerting`、从 `Alerting` 变成 `Pending`，以及当时观测到的值是多少。粒度是**状态机的一次跳转**。
>
> 之所以需要后者，是因为一条多维告警规则（multi-dimensional rule）会产出**大量**告警实例——规则里每套标签组合都是一个独立实例。想回答「这条规则过去一天里抖动得有多厉害」「是哪个集群的实例在反复横跳」，光看触发事件是不够的，必须看状态迁移的完整流水。这也解释了后文的矛盾：用 SQL 存这些迁移，写入压力会高到不可接受。

## Grafana 告警状态历史：以前是怎么工作的

追踪告警规则历史的首要目的，是之后分析这些规则随时间的行为。可以把它理解为给告警活动记一本日志。例如，如果一条告警在 OK 与 Alerting 之间反复切换，这或许说明该告警的阈值离正常范围太近，需要调整。

在 Grafana 9.0 中，作为推出[新版 Grafana Alerting 系统](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=blog&plcmt=body-txt)的一部分，我们引入了一个简单的引擎，用来存储告警规则状态变化的记录。UI 则向用户提供一个列表，反映每条告警规则最近的状态变化。然而这个界面非常简陋；它只适合简单场景——规则不会产生很多告警实例、涉及的标签也只有几个。

但有了 Grafana 9.0 中 Grafana Alerting 增强后的灵活性，很快就显现出这个 UI 力不从心。复杂告警规则会产生大量告警实例，它们的状态变化很难监控。此外，展示给用户的状态变化列表也无法有效说明这些变化随时间是如何发生的。

最初的告警状态历史系统是用 [Annotations API](https://grafana.com/docs/grafana/latest/developers/http_api/annotations/?pg=blog&plcmt=body-txt) 构建的——那是 Grafana 里一项允许存储系统内事件少量元数据的功能。这个做法的优点是简单：存储基础设施已经就绪，API 也开箱可用。

然而这个做法在灵活性和性能上都有局限。我们受限于 API 规定的数据格式，这又限制了我们加入更多数据做深入分析的能力。而且随着 Grafana Alerting 使用量上升，性能问题开始浮现。具体来说，我们开始收到关于 annotations 写入操作性能欠佳的反馈。

考虑到所有这些问题，我们决定开发一个更好的 Grafana 告警状态历史版本。

### 存储告警状态变化的挑战

9.0 发布后不久，我们就着手提升 Grafana Alerting 使用其 SQL 数据库的效率。尽管在这方面我们取得了不小的改进，但有一处一直是问题来源：Annotations API 背后的 `annotations` 表。

我们注意到，当使用基数和维度都很高的[多维规则](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/alert-instances/?pg=blog&plcmt=body-txt#alert-instances)时，这些问题往往更明显。也就是说，如果一条规则产生大量告警实例、每个实例又有许多不同的标签集，那么每个实例的记录都得单独插入 `annotations` 表。即便用了批量写入，我们发现这张表的整体变更压力（churn）仍然高得不可接受。

除此之外，我们还发现很难按想要的粒度查询 annotations。Grafana Alerting 遵循 [Prometheus 告警模型](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/?pg=blog&plcmt=body-txt)，这意味着每条告警可能带有一组任意的键值对——也就是标签——而我们想按这些标签过滤。

在大规模场景下，这在 SQL 里是个出了名难解的问题。[星型模型](https://en.wikipedia.org/wiki/Star_schema)是个常见解法，但采用它会导致更多数据库写入，只会加重现有的写入压力。况且，当前的 annotation 表在构造细粒度查询时有多处困难。它主要由简单的元数据构成，编码成人类可读的字符串格式。annotations 表里许多额外字段还高度特定于 Grafana 仪表盘，Grafana Alerting 系统基本用不到它们。

最后，annotations 使用的保留（retention）策略常常被证明是不够用的。为了让数据库体积可控，我们最多只存一定数量的 annotations。超出这个数量的任何额外写入，都会导致最老的 annotations 被删除。然而对于高基数告警，这个上限过于严格。规则很多的使用者会发现自己的状态历史只保留一天左右就被删掉了。更糟的是，Grafana 里除 Alerting 之外的其他组件也在用 annotations。结果就是我们实际上在和这些组件争抢总的 annotation 额度，常常导致各个与告警无关的地方出现意料之外的数据删除。

下图对比了旧方案的数据路径与瓶颈所在：

```
旧方案：一切都压在 SQL 的 annotations 表上

  告警规则评估
  ┌───────────────────────────────────────┐
  │ 规则 A ──▶ 实例 a1 a2 a3 ...（标签组合）│
  │ 规则 B ──▶ 实例 b1 b2 b3 ...           │
  └──────────────────┬────────────────────┘
                     │ 每个实例的每次状态迁移
                     │ 都是一次独立 INSERT
                     ▼
        ┌────────────────────────────┐
        │   SQL: annotations 表      │  ◀── 全局配额上限
        │   ┌──────────────────────┐ │      （按条数封顶）
        │   │ 状态历史 + 仪表盘注释 │ │
        │   │ 共用同一张表与同一配额 │ │
        │   └──────────────────────┘ │
        └────────────┬───────────────┘
                     │ 超配额时
                     ▼
              最老的记录被删除
        （高基数场景下历史只剩约 1 天）

  瓶颈：① 写入 churn 高  ② 标签过滤在 SQL 里难做
        ③ 与其他组件抢配额  ④ 无法按标签/状态细粒度查询
```

## 为 Grafana 告警状态历史引入 Loki

我们着手设计一种新方式来存储告警状态迁移的事件日志。幸运的是，Grafana Labs 维护着一个专为日志而生的数据库——你好，[Grafana Loki](https://github.com/grafana/loki)！

Loki 干净地解决了我们在当前 SQL 实现中面对的许多问题。[LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=blog&plcmt=body-txt)——Loki 那门表达力强且功能强大的查询语言——天生就擅长过滤任意形状的数据。它可以用来以惊人细的粒度过滤状态历史日志，从而带来旧系统无法获得的新洞察。例如，你现在可以按单个标签、状态、值和错误来过滤告警。你还可以从日志中派生出指标，从而把随时间的变化画成图、做统计分析、比较趋势。（下面还有更多示例。）

Loki 在突发式大量日志摄入方面也有出色的性能特征，这即便对规模最大的 Grafana Alerting 用户来说也够用。它基于时间的保留策略也对我们有利：用 Loki 存储状态历史日志时，我们终于能保证一个固定的保留时间——在 Grafana Cloud 中长达 60 天。

### 轻松管理多种存储后端

Grafana 的灵活性与随处运行的能力是关键，我们也努力确保它一如既往地易于运行。并非每个人都能为他们的 Grafana 安装额外跑一个 Loki 实例作为依赖。尽管如此，我们仍希望把新的告警状态历史完全保留在 Grafana OSS 之内。

为解决这个问题，我们引入了多种可插拔的告警状态历史存储后端，可以通过 Grafana 配置文件切换。默认情况下，OSS 用户继续使用现有的、基于 SQL 的告警状态存储后端。不过，如果你有一个想用来存告警状态历史的 Loki 实例，现在已经有把它接上 Grafana 的选项了！迁移可能很复杂，所以我们还[支持同时使用多个存储后端的模式](https://grafana.com/docs/grafana/next/alerting/set-up/configure-alert-state-history/?pg=blog&plcmt=body-txt)。这允许同时写入 SQL 与 Loki，而只从其中一个读取，从而简化测试与向新系统的过渡。

如果你是 Grafana Cloud 用户，则不必担心！现在所有 Grafana Cloud 实例都预置了一个 Loki 后端，它与 Grafana Cloud Logs 是分开的。此外，我们还为你提供了一个全新的告警状态历史 Loki 数据源，让你可以探索告警历史并围绕它构建仪表盘。

三种存储后端配置对应三种迁移阶段：

```
① sql（默认）        ② 双写 + 单读           ③ loki
┌──────────┐        ┌──────────┐           ┌──────────┐
│ Grafana  │        │ Grafana  │           │ Grafana  │
└────┬─────┘        └────┬─────┘           └────┬─────┘
     │ 写读              │ 写 ┌────────┐        │ 写读
     ▼                   ├───▶│  SQL   │◀─读?   ▼
┌──────────┐             │    └────────┘     ┌────────┐
│   SQL    │             └───▶┌────────┐     │  Loki  │
└──────────┘             │    │  Loki  │◀─读? └────────┘
                         │    └────────┘
                         └─ 一个写、一个读，可随时切换

  迁移路径：先双写 → 验证 Loki 里数据正确 → 把读切到 Loki → 再关掉 SQL 写
```

这种「双写单读」的设计是数据迁移里的常见手法，好处是**切换读取来源可以即时回滚**：只要读还是从旧库来，新库写歪了也不影响用户。

### Grafana 告警状态历史的新 UI

新的存储引擎与 API 就位之后，我们着手做 UI 增强，以利用新后端的能力。目标是提供告警规则状态变化随时间的全面概览，特别强调在时间轴上把这些变化可视化出来。所有这些都重点关注[多维告警规则](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/alert-instances/?pg=blog&plcmt=body-txt)。

我们意识到，仅用状态变化的时间轴表示，无法提供我们想要的那么多关于每次变化的细节。因此我们选择做一个两者兼备的视图——一个简洁的状态变化时间轴表示，联动到能提供更多细节的变化日志。

新 UI 由两部分构成：

1. **时间轴（Timeline）**：展示告警实例的状态随时间如何变化，让用户获得该告警规则在一段时间内行为的快照。
2. **日志记录（Log record）**：按时间戳对告警实例的状态变化分组，便于观察哪些实例在同一时刻发生了状态变化。

鼠标悬停在时间轴区域上，会立即显示该时间戳对应的日志记录，在两个元素之间无缝衔接，带来更连贯的分析体验。

两个区域是靠**共享时间戳**关联的：

```
┌─ 时间轴（Timeline）─────────────────────────────┐
│ 规则 web-errors                                │
│  a1 ██████░░░░██████░░░░░░░░░░                 │
│  a2 ░░░░████████████░░░░░░░░░░                 │
│  a3 ░░░░░░░░████░░░░██████████                 │
│         ▲        ▲                             │
│         │ hover  │                             │
└─────────┼────────┼─────────────────────────────┘
          │        │  同一时间戳
          ▼        ▼
┌─ 日志记录（Log record）─────────────────────────┐
│ 12:04:00  a1 Normal → Alerting  value=184320   │
│ 12:04:00  a2 Pending → Alerting value=52011    │
│ 13:17:00  a3 Alerting → Normal  value=7302     │
└────────────────────────────────────────────────┘
   █ = Alerting   ░ = Normal/Pending
```

### Loki 存储后端带来的无限可能

LogQL 的灵活性也让你能对状态历史做各种自定义分析。

现在你可以基于告警上的标签，跨多条或全部规则查询历史。把它与[指标查询](https://grafana.com/docs/loki/latest/logql/metric_queries/?pg=blog&plcmt=body-txt)结合起来，就能利用一个特别强大的模式——把告警随时间的趋势可视化出来。例如，如果你的告警带有一个 `cluster` 标签，表示它们运行在哪个区域，你可以用类似下面的查询，查看该集群中所有规则触发告警的聚合速率：

```
sum(count_over_time({from="state-history"} | json | labels_cluster="prod-eu-west-3" | current="Alerting" [$__range]))
```

你现在可以同时对一或多个告警属性做正则查询：

```
{from="state-history", group=~"Website.*"} | json | labels_alertname=~".*Errors.*" | current=~".*MissingSeries.*"
```

日志流现在也包含来自告警的观测值，所以你甚至可以按查询节点的值过滤。这可以用来找出过去那些显著的离群告警，无论实际规则阈值是多少：

```
{from="state-history"} | json | current="Alerting" | values_B0 > 184000
```

在 Grafana Cloud 中，我们会自动为你准备好一个包含这些数据的 Loki 数据源。这让你开箱就能试验如何利用这些数据！它让你更容易上手，在 Grafana Cloud 中创建自己的自定义查询、仪表盘和告警数据可视化。

> 💡 **译注**：上面三条 LogQL 有个共同结构值得拆开看：`{...} | json | ...`。
>
> - `{from="state-history"}` 是**流选择器**，只按标签定位到 Loki 中的某条流，这一步走的是索引，很快。
> - `| json` 是**解析器**，把日志行当作 JSON 解析，解析出的字段成为可过滤的标签（如 `labels_cluster`、`current`、`values_B0`），但这只发生在过滤阶段，不参与索引。
> - 后面的 `| labels_cluster="..." | current="Alerting"` 才是**行过滤**，逐行判断。
>
> 这个顺序决定了性能：流选择器越窄越好，`| json` 之后的条件虽然表达力强但需要逐行扫描。所以 `values_B0 > 184000` 这类数值过滤很适合用在已经用 `current="Alerting"` 缩小过范围之后，而不是一上来就靠它。另外 `$__range` 是 Grafana 的宏，会被替换成面板当前选中的时间范围。

## 深入了解 Grafana Alerting

自我们在 9.0 中发布[新版 Grafana Alerting 体验](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=blog&plcmt=body-txt)以来，Grafana Alerting [比以往任何时候都更好用](https://grafana.com/blog/2023/03/06/grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever/?pg=blog&plcmt=body-txt)。想了解更多，请查看我们的 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)，或者我们在 GrafanaCON 2022 上对 [Grafana Alerting 的深度剖析](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)。

最后，如果你想对告警状态历史功能提供反馈，或者只是想为 Grafana Alerting 请求一个通用新特性，请告诉我们！你可以在 [Grafana GitHub 仓库](https://github.com/grafana/grafana)开一个 issue，或者在 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=how-we-improved-grafanas-alert-state-history-to-provide-better-insights-into-your-alerting-data&plcmt=in-text)的 [#alerting 频道](https://grafana.slack.com/archives/C043CEX9MBK)里提问。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与仪表盘的最简单方式。我们有慷慨的永久免费额度和适合各种使用场景的方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 9.0 发布后不久，我们就着手提升 Grafana Alerting 使用其 SQL 数据库的效率
- 在 Grafana 9.0 中，作为推出新版 Grafana Alerting 系统的一部分，我们引入了一个简单的引擎，用来存储告警规则状态变化的记录
- 但有了 Grafana 9.0 中 Grafana Alerting 增强后的灵活性，很快就显现出这个 UI 力不从心

**行文脉络**

- Grafana 告警状态历史：以前是怎么工作的
- 为 Grafana 告警状态历史引入 Loki
- 深入了解 Grafana Alerting

*（本段由正文结构与核心要点自动整理。）*
