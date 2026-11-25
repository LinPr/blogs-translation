# Grafana Metrics Drilldown 新特性：高级过滤选项、UI 增强等

> 原文标题：What's new in Grafana Metrics Drilldown: advanced filtering options, UI enhancements, and more
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-metrics-drilldown-advanced-filtering-options-ui-enhancements-and-more/
> 发布日期：2025-05-30

---


## 核心要点

- 在本月早些时候的 GrafanaCON 2025 上，我们重点介绍了 Metrics Drilldown 的一些近期更新
- 例如，当你想缩小问题范围、判断某个问题是影响一个容器还是另一个容器时，你可能想查看与特定 label（如 k8s_container_name）关联的指标
- Grafana Metrics Drilldown 为浏览兼容 Prometheus 的指标提供了无查询体验
- 自一年前发布 Metrics Drilldown 以来，我们一直在努力工作，加入新特性与 UI 增强，让你更容易在大规模数据中穿行并快速定位最重要的指标
- 我们在 Metrics Drilldown 应用中新增了一个侧边栏菜单（下图绿色高亮），帮你更容易聚焦到特定指标

## 导读

Grafana Metrics Drilldown 为浏览兼容 Prometheus 的指标提供了无查询体验。借助 Metrics Drilldown——它属于我们的 [Grafana Drilldown 应用套件](https://grafana.com/blog/2025/02/20/grafana-drilldown-apps-the-improved-queryless-experience-formerly-known-as-the-explore-apps/?pg=whats-new-in-grafana-metrics-drilldown-advanced-filtering-options-ui-enhancements-and-more&plcmt=in-text)——你只需简单几次点击就能快速找到相关指标，无需编写 PromQL 查询。（全文分 4 个小节展开。）

---

自一年前发布 [Metrics Drilldown](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt) 以来，我们一直在努力工作，加入新特性与 UI 增强，让你更容易在大规模数据中穿行并快速定位最重要的指标。

在本月早些时候的 [GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt) 上，我们[重点介绍了 Metrics Drilldown 的一些近期更新](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=whats-new-in-grafana-metrics-drilldown-advanced-filtering-options-ui-enhancements-and-more&plcmt=in-text#metrics-drilldown)。本文我们会更细致地看看这些新东西，以及如何用它们仅靠几次点击缩小指标规模（以及更多）。你也可以在下面的视频中看到这些新特性的演示。

## 用侧边栏菜单与过滤器更快找到关键指标

首先，我们在 Metrics Drilldown 应用中新增了一个**侧边栏菜单**（下图绿色高亮），帮你更容易聚焦到特定指标。

这个侧边栏可以折叠，让你能把更多屏幕空间留给过滤，从而专注于最重要的数据。你可以按指标名的前缀与后缀过滤，利用指标命名约定的组织力。前缀通常用于给指标分类，而后缀通常表示度量单位，例如 `_seconds` 表示与时长相关的指标，`_bytes` 表示存储类指标。

当你选择这些过滤器时，指标计数会实时更新，让你立即看到选择带来的影响。你也可以按规则过滤，包括 recording rule 与非规则指标。

总的来说，新的侧边栏与过滤能力让你能精炼搜索、更精准地命中你找的数据。

## 按 label 分组，更有效地组织指标

我们最近加入 Metrics Drilldown 的另一个特性是 **Group by labels**。它允许你按特定 label 名对指标分组，更容易识别模式与异常。例如，当你想缩小问题范围、判断某个问题是影响一个容器还是另一个容器时，你可能想查看与特定 label（如 `k8s_container_name`）关联的指标。借助这个新的分组功能，你可以快速定位到自己领域内的指标。

你可以把这些 label 值直接加入过滤器做进一步精炼。对于处理大数据集的人，我们还为包含大量指标分组的 panel 加上了分页。

## 用更直观的排序定制视图

默认情况下指标按字母顺序排列，最近选择过的指标显示在顶部。但现在你还可以按指标关联的 dashboard 与相关告警排序。这帮你快速识别正在被主动监控、或与关键告警绑定的指标，从而更高效地排查问题，并优先查看使用最密集的指标。

## 今天就开始使用

有了这些新的 Metrics Drilldown 特性，发现你需要的洞察变得更简单、更快速、更直观。想象你是一名正在排查延迟问题的 SRE：你可以先过滤掉非规则指标，再按前缀与后缀缩小范围，然后按 label 分组，最后按使用情况排序——这些特性被设计成能无缝协同工作。

希望你今天就去试试，并告诉我们你的想法！你可以在我们的[技术文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt)中进一步了解 Metrics Drilldown，也可以在 [Grafana Play](https://play.grafana.org/a/grafana-metricsdrilldown-app/drilldown?nativeHistogramMetric=&layout=grid&filters-rule=&filters-prefix=&filters-suffix=&from=now-1h&to=now&timezone=utc&var-otel_resources=&var-filters=&var-otel_and_metric_filters=&var-deployment_environment=undefined&var-labelsWingman=%28none%29&search_txt=&var-metrics-reducer-sort-by=default&var-ds=grafanacloud-demoinfra-prom&var-other_metric_filters=) 中亲手体验演示。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图展示了 Metrics Drilldown 的过滤漏斗：从全量指标逐步收敛到目标指标：

```
 ┌──────────────────────────────────────────────────────────────┐
 │ Metrics Drilldown                                            │
 │                                                              │
 │  ◀ 侧边栏（可折叠）                                          │
 │  ┌────────────────────┐   ┌────────────────────────────────┐ │
 │  │ filters-rule       │   │  指标列表（计数实时变化）      │ │
 │  │  ○ 全部            │   │  ┌──────────────────────────┐  │ │
 │  │  ○ recording rule  │   │  │ http_request_duration_…  │  │ │
 │  │  ○ 非规则指标      │   │  │ node_cpu_seconds_total   │  │ │
 │  ├────────────────────┤   │  │ container_memory_bytes   │  │ │
 │  │ filters-prefix     │   │  └──────────────────────────┘  │ │
 │  │  http_ / node_ / … │   │                                │ │
 │  ├────────────────────┤   │  Group by labels:              │ │
 │  │ filters-suffix     │   │   k8s_container_name / pod / … │ │
 │  │  _seconds / _bytes │   │                                │ │
 │  ├────────────────────┤   │  排序：字母 / 关联 dashboard / │ │
 │  │ 排序方式           │   │        相关告警 / 使用量       │ │
 │  └────────────────────┘   └────────────────────────────────┘ │
 └──────────────────────────────────────────────────────────────┘
        │                    │                     │
        ▼                    ▼                     ▼
   ① 按规则筛选    ② 按前后缀收敛   ③ 分组 + 排序 → 目标指标
```

> 💡 **译注**：按前缀 / 后缀过滤这件事看着简单，实际是最有杠杆的一招。它利用了 Prometheus 指标的**命名约定**（`<namespace>_<subsystem>_<name>_<unit>`），所以用户不需要知道具体指标名，只需按"单位是秒"或"属于 http"来切。指标规模上千时，这比搜索框有效得多。

> 💡 **译注**："按关联 dashboard 与相关告警排序"这个功能回答的是一个很现实的问题：**哪些指标值得先看**。字母序是随机的，按使用量排也可能偏。而"被多少 dashboard 引用 / 挂了多少告警"实际上是**团队注意力分布的代理指标**——被大量引用的指标往往就是核心业务指标。

> 💡 **译注**：Group by labels 的价值在基数管理上。当你怀疑"问题只出在某个容器"，按 `k8s_container_name` 分组能立刻把"一条聚合曲线"拆成"N 条容器曲线"。但要注意：分组会**放大返回的序列数**，所以文中提到要为分组多的 panel 加分页——这既是 UI 问题，也是后端查询成本问题。

> 💡 **译注**：注意这个功能是 Grafana 12 的一部分，而 Metrics Drilldown 本身在 Grafana Cloud 里有原生集成。Drilldown 系列的定位是"无查询探索"，它与 Explore 的关系不是替代，而是**面向不同熟练度的入口**——SRE 熟手用 Explore 写 PromQL，值班新人用 Drilldown 点几下就能定位。

---

## 总结

**关键结论**

- 在本月早些时候的 GrafanaCON 2025 上，我们重点介绍了 Metrics Drilldown 的一些近期更新
- 例如，当你想缩小问题范围、判断某个问题是影响一个容器还是另一个容器时，你可能想查看与特定 label（如 k8s_container_name）关联的指标
- Grafana Metrics Drilldown 为浏览兼容 Prometheus 的指标提供了无查询体验

**行文脉络**

- 用侧边栏菜单与过滤器更快找到关键指标
- 按 label 分组，更有效地组织指标
- 用更直观的排序定制视图
- 今天就开始使用

*（本段由正文结构与核心要点自动整理。）*
