# 一个「捉虫人」的日常：诊断并修复 Grafana Loki 读路径的性能问题

> 原文标题：A (de)bug’s life: Diagnosing and fixing performance issues in Grafana Loki’s read path
> 原文链接：https://grafana.com/blog/a-debugs-life-diagnosing-and-fixing-performance-issues-in-grafana-lokis-read-path/
> 发布日期：2022-01-25

---

## 核心要点

- 故障现象是 QPS 近乎「停摆」而延迟飙升：读路径被堵住，查询在队列里堆着，所有查询类型一起变慢。
- 第二块看板（`Loki / Reads Resources`）显示 querier 内存直接顶到 limit，`Loki / Operational` 显示随之而来的 querier 重启——OOM 打断了其他租户的资源使用。
- 扩容 querier 后成功处理的 QPS 没有变化，说明瓶颈不是「车道不够」而是「有车堵在路上」。
- 用一条 LogQL 的 `topk(10, … | unwrap duration(duration))` 按 `org_id` 聚合，定位到单个租户贡献了绝大部分查询处理时间。
- 根因是回看窗口极长的昂贵查询（如 `[7d]` 的 `quantile_over_time`）：30 分钟一个区间，每段却要抓 7 天数据一遍。
- 主要修复动作：限缩该租户的 `max_query_parallelism`、建议改用 recording rules，并补了读路径的 metrics 埋点（PR #5124）。

## 导读

这是一篇难得的「全链路排查复盘」：从一条 paging 开始，先用 metrics 判断是「请求失败」还是「请求变慢」，再用三块 loki-mixin 看板把现象收敛到「querier 内存打满 → OOM → 重启 → 队列积压」，接着发现扩容无效，转而用 Loki 自己的日志做多租户归因，最后用一条 LogQL 揪出某个租户的长回看查询。文末还附了一条很实用的 SQL 式查询，可以直接算出「哪个租户贡献了 98% 的超 SLO instant 查询」。读完你拿到的是一套可复用的排查顺序，以及一组可以马上抄的 LogQL。

---

*嘀，嘀，嘀嘀嘀嘀。* *读路径 SLO 页面又* ***响了***。*而我差一点就找到那个吵闹的邻居了！*

那就是我。而且未来某个时刻大概还会是我。随着我们在 Grafana Labs 持续扩张构建和运行 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 的团队，我决定记录下自己是如何发现和诊断 Loki 中的问题的。这可以一举多得：它逼我把调查中看到的模式写下来，也让我能把这份知识分享给[我们不断壮大的团队](https://grafana.com/about/careers/open-positions/?pg=blog&plcmt=in-text)和社区——那些在工作中、在家里、或者在任何地方运行 Loki 的人。

下面我要完整走一遍我为 [Grafana Cloud Logs](https://grafana.com/products/cloud/features/?pg=a-debugs-life-diagnosing-and-fixing-performance-issues-in-grafana-lokis-read-path&plcmt=in-text#cloud-logs/?pg=blog) 做过的一次真实调查，用来说明我们如何常态化地用 metrics 指出方向，再用 logs 验证猜测。

下面描述的场景中，一个租户过度消耗资源，拖慢了所有人的速度。这个案例研究用到 Grafana 看板、[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text) 和 Loki，后者跑在一个 Kubernetes 集群里。

## 识别问题

当团队被 paging 叫醒时，我们要做的第一件事是弄清面对的是哪一类问题。基本上：请求是完成了，还是只是*很慢很慢*？一堆 HTTP 5xx 比一些慢查询可怕得多，所以我们就从这个角度切入。

我们先看 `Loki / Reads` [看板](https://github.com/grafana/loki/blob/main/production/loki-mixin/dashboards/loki-reads.libsonnet)，它包含在 `loki-mixin` 里：

看起来在那段时间里，我们的 QPS（每秒查询数）几乎*停摆*，同时延迟飙升。这让我认为读路径发生了拥塞，查询在排队，导致真正执行的查询非常慢。我们注意到在这波高峰期间所有查询类型的延迟都在上升，这支持了「要么 querier 数量不够、要么 querier 过载」的判断。

接下来，我们切到 `Loki / Reads Resources` [看板](https://github.com/grafana/loki/blob/main/production/loki-mixin/dashboards/loki-reads-resources.libsonnet)，它同样包含在 `loki-mixin` 里。这个看板展示资源使用情况：

哎哟，内存用了这么多！看起来在这段高资源消耗期，querier pod 直接顶到了 limit。再切到 `Loki / Operational` [看板](https://github.com/grafana/loki/blob/main/production/loki-mixin/dashboards/dashboard-loki-operational.json)，我们还能看到这导致了不少 querier 重启！

好吧，这算是把「坏」变成「更坏」的一种方式。

![Loki 读路径的四个环节：query-frontend 拆分并排队查询，query-scheduler 暴露积压，querier 是内存大户，最终向 ingester / 对象存储拉取 chunk。](/images/posts/grafana/841-a-debugs-life-diagnosing-and-fixing-performance-issues-in-grafana-lokis-read-path/01-read-path.svg)

到这一步，我相当确信读路径被昂贵查询彻底打满了，这些查询让 querier 因内存耗尽而重启。这反过来又阻止了其他租户使用这些资源，直到 querier 重启完成。之后，我们看到更多查询在 query scheduler 里排队等待：

## 即时处置

我们已经把症状判定为拥塞，那该采取什么应对？看着等待中的请求队列，扩读路径是个好主意，尤其是 querier。这会提升这个 Loki 集群的查询处理能力，短期内应该能缓解一部分负载。

## 揪出元凶

加了一些 querier 节点之后，我们用同样的看板发现：问题并没有消退。即使我们加了 querier，成功处理的 QPS 数量也没变。这是一个强烈的信号——如果给高速公路加了车道，但通过的车辆并没有变多，那多半是前方堵车了。

我的第一个想法（纯粹是因为我以前遇到过）是：也许某个租户提交的查询绕过了我们的吵闹邻居控制。在一个多租户环境里，我们无法区分某个租户分到了多少内存或 CPU，那该怎么定位问题？

我们首先回到 Grafana 看板，选中 Prometheus 指标对应的合适时间范围，然后用「Explore」把这个时间范围记下来：

有了合适的时间范围，切到 Loki 数据源，从同一时间段的 querier 日志里提取一些指标。这些指标能帮我们回答一个问题：*哪些租户消耗了集群读路径中大部分的查询处理时间？* 下面是这条 LogQL 查询：

```logql
# 谁在吃掉读路径 >:(
topk(10, sum(sum_over_time(
{cluster="<cluster>", namespace="<namespace>", container="querier"}
  |= "metrics.go"
  | logfmt
  | unwrap duration(duration)
  [5m]
)) by (org_id))
```

查询结果如下所示。租户标识已隐去：

正如我们在这张图上看到的，有一个租户明显从其他租户中凸显出来！然后我把 `<cluster>`、`<namespace>` 和 `<offending_tenant>` 字段填上，再跑一次 LogQL，看看正在执行的是哪类查询：

```logql
{cluster="<cluster>", namespace="<namespace>", container="query-frontend"}
  |= "metrics.go"
  | logfmt
  | org_id="<offending_tenant>"
```

结果是：有很多昂贵查询，它们的回看窗口（lookback interval）极长。想象一下 `quantile_over_time(0.99, {foo=”bar”} | json | unwrap duration(response_time) [7d])` 这样的查询。Loki 会按时间把它切开，然后每个数据点都要处理 7 天的数据，而其中大部分是重复的。即使我们把区间切到大约 30 分钟，每一个 30 分钟的窗口仍然要抓取最近 7 天的日志。

找到了！我们有了根因。

> 💡 **译注**：为什么这条查询这么致命？`quantile_over_time` 是**滑动窗口**聚合：`[7d]` 配 30 分钟的 step，意味着 timeline 上每个点都要重扫一遍前 7 天。区间切分把「一次大扫描」变成了「很多次互相重叠的大扫描」，重叠部分就是纯浪费。所以长回看的 range 查询成本近似随 `lookback / step` 放大，这也解释了为什么单纯加 querier 反而把内存压力摊得更开。

## 缓解措施

短期内，我们可以：

- 扩容读路径。
- 调低该问题租户的 `max_query_parallelism`，这样他们无法一次调度那么多查询，把更多读路径让给邻近租户。
- 建议他们对这些周期性、昂贵的查询改用 recording rules。

长期来看，我们可以：

- 扩容读路径。
- 更好地给读路径加埋点，以便更快、更深入地识别/理解这些问题。这次调试结束后我开了这个 [PR](https://github.com/grafana/loki/pull/5124)！
- 找到更有效的方式来并行化这类昂贵查询，尤其是那些跨长时间区间查询的。
- 实现更好的 QoS（服务质量）控制，让某个租户在集群承压时更难以过度使用其「公平份额」之外的资源。

## 一点感想

呼，写了这么多。感谢你读到这里！我总是低估记录问题和解决方案有多难，但希望它能帮助其他人理解我的思路，并更快地排查日志问题。

作为彩蛋，我再留一条有趣的查询。（请不要吐槽我对「有趣」这个词的定义。）

```logql
# 按租户统计超出 SLO 的 instant 查询
sum(count_over_time({cluster="prod-us-central-0",job="loki-prod/query-frontend"} |= "metrics.go" | logfmt | range_type="instant" and duration > 10s [1h])) by (org_id)
/ on () group_left
sum(count_over_time({cluster="prod-us-central-0",job="loki-prod/query-frontend"} |= "metrics.go" | logfmt | range_type="instant" and duration > 10s [1h]))
* 100
```

这条查询告诉我们，超出 SLO 的 instant 查询中，各个租户分别占多少百分比。我最近用它取得了很好的效果：发现在一个小时里，有一个租户要为 98% 的超 SLO instant 查询负责！

*上手 Grafana Loki 最简单的方式是用* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)**。我们有一个慷慨的永久免费层，包含 50GB 日志，并且有针对各种用例的套餐。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)**！*

---

## 总结

- 排查顺序值得背下来：**先分类**（失败 vs 变慢）→ **看读路径看板**（QPS × 延迟）→ **看资源看板**（内存是否顶 limit）→ **看 Operational 看板**（是否重启）→ **看队列**（积压是否增长）。
- 「扩容无效」是最重要的分叉点。如果加了 querier 而成功 QPS 不变，就不要再扩容，去查「谁在占用」——问题已经从容量变成了隔离。
- 多租户归因要善用 Loki 自己：`metrics.go` 日志里带着 `org_id` 和 `duration`，`| logfmt | unwrap duration(duration)` + `topk` 就能做成本归因，不需要额外埋点。
- 长回看窗口的 range 查询是 Loki 读路径的经典陷阱，`[7d]` + 30 分钟 step 的重叠扫描成本会急剧放大；对策是调低 `max_query_parallelism`、改用 recording rules，或从查询设计上缩短回看。
- metrics 指方向、logs 做验证，这是作者反复强调的分工；只靠监控图能看出「有事」，但定位到具体租户和具体查询模式必须靠日志。
