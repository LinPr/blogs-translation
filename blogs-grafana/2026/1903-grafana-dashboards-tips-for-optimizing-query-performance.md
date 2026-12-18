# Grafana 仪表盘：优化查询性能的技巧

> 原文标题：Grafana dashboards: tips for optimizing query performance
> 原文链接：https://grafana.com/blog/grafana-dashboards-tips-for-optimizing-query-performance/
> 发布日期：2026-01-07

---


## 核心要点

- Grafana Cloud 提供了若干系统级设置和选项，可以改善平台上的最终用户体验
- Grafana 为 Prometheus 数据源支持增量查询（incremental querying）（beta）
- 这些选项可能比修改仪表盘或查询层更快落地，但它们应当与查询、仪表盘的改动配合使用，才能取得最佳效果
- Recording rules（记录规则） 让你预先计算昂贵的表达式，并把结果保存为新的时间序列指标
- 因为规则是持续求值的（而不是每次打开仪表盘时重算），仪表盘取结果可以快得多

## 导读

Grafana Cloud 提供了若干系统级设置和选项，可以改善平台上的最终用户体验；Grafana 为 Prometheus 数据源支持增量查询（incremental querying）（beta）；这些选项可能比修改仪表盘或查询层更快落地，但它们应当与查询、仪表盘的改动配合使用，才能取得最佳效果。全文分 1 个小节展开。

---

## **3. Grafana Cloud 的配置选项**

Grafana Cloud 提供了若干系统级设置和选项，可以改善平台上的最终用户体验。这些选项可能比修改仪表盘或查询层更快落地，但它们应当与查询、仪表盘的改动配合使用，才能取得最佳效果。

### **使用 recording rules**

[Recording rules（记录规则）](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/alerting-rules/create-recording-rules/?pg=blog&plcmt=body-txt) 让你预先计算昂贵的表达式，并把结果保存为新的时间序列指标。因为规则是持续求值的（而不是每次打开仪表盘时重算），仪表盘取结果可以快得多。

> **专业提示：** Grafana 有两种 recording rules：较新的 Grafana 托管型 recording rules，以及更传统的 datasource 托管型 recording rules。我们[建议](https://grafana.com/blog/grafana-alerting-save-time-and-effort-with-grafana-managed-recording-rules/?pg=grafana-dashboards-tips-for-optimizing-query-performance&plcmt=in-text)尽可能使用 Grafana 托管型 recording rules，因为它们支持非 Prometheus 格式的数据源，例如 MySQL。

### **启用增量查询**

Grafana 为 Prometheus 数据源支持[增量查询（incremental querying）](https://grafana.com/docs/grafana/latest/datasources/prometheus/configure/?pg=blog&plcmt=body-txt)（beta）。启用后，后续查询只获取新的数据点，而不是重新拉取整个时间范围。

### **启用数据源缓存**

Grafana Cloud [支持](https://grafana.com/blog/2021/09/02/reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud/?pg=grafana-dashboards-tips-for-optimizing-query-performance&plcmt=in-text)数据源查询缓存，从而获得更好的查询性能。如果某个查询被反复执行，其结果将存放在 Grafana 缓存中，而不是每次都去数据源取。

这项功能在 Grafana Cloud Metrics、Logs 和 Traces 中已经开箱即用，因此在那些地方你无需任何额外配置就已受益于缓存。不过，如果你有连接到 Grafana Cloud 的自建 Prometheus 数据源，或者 MySQL 之类其他数据库，那么数据源缓存会有帮助。

下图示意这些优化手段在请求链路上分别作用于哪一层：

```
  浏览器 / 仪表盘
        │
        │ 1) recording rules：读的是预计算结果，不再现算
        │ 2) 增量查询：只取新增数据点
        ▼
  ┌──────────────────┐
  │ Grafana 查询层   │
  └────────┬─────────┘
           │ 3) 数据源缓存：命中则直接返回
           ▼
  ┌──────────────────┐
  │ Data source      │  Prometheus / Loki / Tempo / MySQL …
  └──────────────────┘
```

> 💡 **译注**：这四种手段解决的是不同层次的问题。recording rules 把重计算从"每次看板加载"搬到了"后台持续求值"，属于把成本前移；增量查询减少的是重复拉取的历史区间；缓存减少的是对同一查询的重复执行。它们可以叠加使用，但对"首屏第一次查询本来就慢"这种场景，只有 recording rules 和优化查询本身有效。

---

## 总结

**关键结论**

- Grafana Cloud 提供了若干系统级设置和选项，可以改善平台上的最终用户体验
- Grafana 为 Prometheus 数据源支持增量查询（incremental querying）（beta）
- 这些选项可能比修改仪表盘或查询层更快落地，但它们应当与查询、仪表盘的改动配合使用，才能取得最佳效果

**行文脉络**

- **3. Grafana Cloud 的配置选项**

*（本段由正文结构与核心要点自动整理。）*
