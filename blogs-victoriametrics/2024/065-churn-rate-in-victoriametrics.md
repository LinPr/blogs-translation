# 社区问题：没有新 time series，为什么 churn rate 还很高？

> 原文标题：Community Question: High Churn Rate Without New Time Series?
> 原文链接：https://victoriametrics.com/blog/churn-rate-in-victoriametrics/
> 发布日期：2024-09-05

---


## 核心要点

- 用户每次生成 downsampling 数据，都会同时记录到缓存和 inverted index，缓存 TTL 为 30 分钟
- 30 分钟后缓存过期。一小时后用户生成新的 downsampling 数据时，缓存里找不到，但在（每日的）inverted index 里仍能命中
- 在代码里快速搜索后，我发现 TTL 由 cacheExpireDuration 参数控制，默认值是 30 分钟
- 所以基本上，VictoriaMetrics 会在 indexdb 轮转前 1 小时为次日预填新的 inverted index
- 最后 1 小时内出现的数据会提前插入新索引

## 导读

上周，我看到有用户在 [Slack](https://victoriametrics.slack.com/archives/CGZF1H6L9/p1722389004202069) 上求助：（全文分 6 个小节展开。）

---

*「我的 VictoriaMetrics 集群每天 0 点的 churn rate 都非常高。但当我打开 `-logNewSeries` 后，发现这些『新』time series 其实早就存在了。这是为什么？」*

[](https://victoriametrics.com/blog/churn-rate-in-victoriametrics/high_churn_rate_at_0.webp)注意：截图取自 UTC+8 时区，所以 8:00 AM 的高 churn rate 实际对应 UTC 0:00 AM。

## 什么是 Churn Rate

在 time series 数据库中，[churn rate](https://docs.victoriametrics.com/faq/#what-is-high-churn-rate) 指新 time series 出现并替换旧 time series 的速率。

如果旧 time series 不断以很高频率被新 time series 取代，这种状态就称为高 churn rate。高 churn rate 会带来以下负面后果：

- 数据库中存储的 time series 总数增加。
- inverted index 体积增大。
- 查询变慢，尤其是长时间范围查询。

在 VictoriaMetrics 中，你可以用下面的 MetricsQL 表达式查看 churn rate：

```
sum(rate(vm_new_timeseries_created_total))
```

[](https://victoriametrics.com/blog/churn-rate-in-victoriametrics/churn_rate.webp)

回到用户的问题，**如果确实没有新 time series 出现，churn rate 不应该是 0 吗**？

理论上是的。要回答这个问题，我们得先理解 churn rate 是如何计算的。

## VictoriaMetrics 中 churn rate 如何计算

要区分「已见过」和「新」time series，我们必须把它注册到索引里。当一个 time series 到达时，我们查询 inverted index，检查这个 time series 之前是否见过。

在此基础上，最常见的优化手段是使用内存缓存。于是我们可以画出下面这个流程图：

[](https://victoriametrics.com/blog/churn-rate-in-victoriametrics/time_series_exist.webp)

如果一个 time series 被判定为「新」，说明它在缓存与 inverted index 中都不存在。

## 根因

随着我深入代码，发现了下面这段：

```
        // Search for TSID for the given mr.MetricNameRaw in the indexdb.
        if is.getTSIDByMetricName(&genTSID, metricNameBuf, date) {
            // Slower path - the TSID has been found in indexdb.
            ...
        }

        // Slowest path - the TSID for the given mr.MetricNameRaw isn't found in indexdb. Create it.
        ...
```

`date` 这个参数很扎眼，它表明**数据是按日期查询的**。如果真是这样，那就意味着每天午夜时分每个 time series 都会被视为「新」的，这正好对应用户描述的场景。

为了确认这一点，我查看了我们内部的 VictoriaMetrics 集群监控仪表盘。奇怪的是，churn rate 看起来相当平稳，每天午夜并没有出现尖峰。

[](https://victoriametrics.com/blog/churn-rate-in-victoriametrics/healthy_churn_rate.webp)

inverted index 里有什么秘密吗？接着我注意到了这个方法：

```
func (s *Storage) prefillNextIndexDB(rows []rawRow, mrs []*MetricRow) error {
    d := s.nextRetentionSeconds()
    if d >= 3600 {
        // Fast path: nothing to pre-fill because it is too early.
        // The pre-fill is started during the last hour before the indexdb rotation.
        return nil
    }

    // Slower path: less than hour left for the next indexdb rotation.
    // Pre-populate idbNext with the increasing probability until the rotation.
    ...
}
```

所以基本上，VictoriaMetrics 会在 indexdb 轮转前 **1 小时**为次日**预填新的 inverted index**。最后 1 小时内出现的数据会提前插入新索引。这个做法：

- 避免每天午夜出现的 churn rate 尖峰。
- 防止某些过期的 time series 被预填进新索引。

对于用户描述的问题场景，可以推断：

1. 绝大多数时候，数据存在于 inverted index 或缓存中。
2. 到了午夜，数据既不在预填的 inverted index 里，也不在缓存里。

[](https://victoriametrics.com/blog/churn-rate-in-victoriametrics/time_series_create.webp)注意：IndexDB 的预填只发生在每日轮转前 1 小时。

我们现在已经非常接近根因了。「但为什么用户的 time series 不在预填索引和缓存里？」

我重新看了一遍用户提供的信息，发现下面这句：

*「我（有问题的）VictoriaMetrics 集群主要用于存储 **downsampling 数据**，这些数据**每小时生成一次**。」*

这是关键线索：因为**索引预填只发生在轮转前 1 小时**，所以完全可能**错过那批数据**。至于缓存，如果它有 TTL（Time To Live），**一小时（downsampling 间隔）可能超过 TTL 时长**。

在代码里快速搜索后，我发现 TTL 由 `cacheExpireDuration` 参数控制，默认值是 **30 分钟**。

至此，问题的原因就清楚了：

- 用户每次生成 downsampling 数据，都会同时记录到缓存和 inverted index，缓存 TTL 为 30 分钟。
- 30 分钟后缓存过期。一小时后用户生成新的 downsampling 数据时，缓存里找不到，但在（每日的）inverted index 里仍能命中。
- 由于查询依赖的是**每日 inverted index**，即使有索引预填优化，到了午夜也找不到。这导致数据被当作新 time series，从而产生高 churn rate。

为了确认，我让用户检查缓存使用率，看它是否在每次数据生成时上升、30 分钟后下降。结果如下：

[](https://victoriametrics.com/blog/churn-rate-in-victoriametrics/cache_usage.webp)

## 如何修复

很简单——根据实际的数据生成间隔，把 `cacheExpireDuration` 调整到合适的时长。

## 结论

在这篇博文中，我们探讨了一个由**每日索引**、**缓存 TTL** 与**数据摄取间隔**共同导致的高 churn rate 问题。按这么长的间隔摄取样本**并不常见**，这会迫使样本走最慢的摄取路径。但这个案例仍很好地说明了 churn rate 的概念以及它在 VictoriaMetrics 中的统计方式。

在实践中，VictoriaMetrics 处理每个 time series 的过程更复杂。详细实现请参考 [add](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/bdc0e688e8eda34f1afd3f9061d3158b052c44cb/lib/storage/storage.go#L1773) 函数。

## 彩蛋

用户把 `cacheExpireDuration` 调整为 90 分钟、覆盖了 downsampling 数据的生成间隔之后，缓存使用率理想情况下应该保持平稳。然而如图所示的缓存使用率呈现出不同的趋势。你知道为什么吗？

[](https://victoriametrics.com/blog/churn-rate-in-victoriametrics/cache_usage_2.webp)

提示：[expirationWatcher](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/7e1dd8ab9d792b9c6250e0bf4c5b9cbadaeaf529/lib/workingsetcache/cache.go#L135)。

```
   一条 time series 到达
          │
          ▼
   ┌──────────────┐  命中   ┌───────────────┐
   │  内存缓存     │────────▶│ 判定为「旧」    │
   │ （TTL 30min） │         └───────────────┘
   └──────┬───────┘
          │ 未命中
          ▼
   ┌──────────────┐  命中   ┌───────────────┐
   │ inverted     │────────▶│ 判定为「旧」    │
   │ index (按日)  │         └───────────────┘
   └──────┬───────┘
          │ 未命中（午夜未预填的数据）
          ▼
   ┌──────────────┐
   │ 判定为「新」   │──▶ vm_new_timeseries_created_total +1
   └──────────────┘
```

上图是「已存在/新」的判定路径；问题场景中，数据落在最后一步，因为缓存已过期、而当日 inverted index 尚未包含它。

> 💡 **译注**：VictoriaMetrics 的 indexdb 按天轮转（daily rotation），每个 indexdb 只服务一天的数据，这也是 `getTSIDByMetricName(..., date)` 要带日期参数的根源。预填（prefill）机制在轮转前 1 小时内逐步把数据写入下一个 indexdb，从而把午夜的一次性压力摊平。如果你的写入周期恰好大于 1 小时且小于 TTL，就会卡在这个「预填窗口之外、缓存已过期」的缝隙里——这是理解本文的关键时序。

- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [time series database](https://victoriametrics.com/blog/tags/time-series-database/)
- [community](https://victoriametrics.com/blog/tags/community/)

---

## 总结

**关键结论**

- 用户每次生成 downsampling 数据，都会同时记录到缓存和 inverted index，缓存 TTL 为 30 分钟
- 30 分钟后缓存过期。一小时后用户生成新的 downsampling 数据时，缓存里找不到，但在（每日的）inverted index 里仍能命中
- 在代码里快速搜索后，我发现 TTL 由 cacheExpireDuration 参数控制，默认值是 30 分钟

**行文脉络**

- 什么是 Churn Rate
- VictoriaMetrics 中 churn rate 如何计算
- 根因
- 如何修复
- 结论
- 彩蛋

*（本段由正文结构与核心要点自动整理。）*
