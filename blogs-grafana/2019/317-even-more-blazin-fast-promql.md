# 再快一步的 PromQL

> 原文标题：Even More Blazin’ Fast PromQL
> 原文链接：https://grafana.com/blog/even-more-blazin-fast-promql/
> 发布日期：2019-12-19

---

## 核心要点

- Grafana Labs 跑着约 10 个地理分布的 Kubernetes 集群、总计约 6m active series；跨全部集群查 `container_cpu_usage_seconds_total` 约 300k series，是「单查询别超 ~100k series」这条经验上限的 3 倍。
- 第一步是沿时间轴切分查询并缓存重复结果：同一个 7 天 `histogram_quantile` 查询从 **~5-6s** 降到 **~2s**，命中缓存后只要 **~100ms**。
- 第二步是聚合分片（aggregation sharding）：把 `sum(rate(foo[1m]))` 改写成 16 个带 `shard` 标签的 partial sum 再求和，测试与预发环境的高基数查询延迟降低 **约 5 倍**。
- Cortex 为了兼容性直接复用 Prometheus 的 PromQL 引擎，而该引擎是单 goroutine 的，所以性能只能靠上层的 query frontend 并行化与分片来拿。
- 并非所有查询都能直接分片：binary operation 不能切，`avg` 要先改写成 `sum / count`，partial 聚合之间的 label 传播也必须正确。

## 导读

2019 年 KubeCon 上那场 "Blazin' Fast PromQL" 的修订版讲的是什么？一句话：当数据量从「一台 Prometheus 自扫门前雪」变成「上百台实例汇总到一处」时，PromQL 引擎的单线程模型就成了瓶颈。作者的解法分两层——沿时间轴拆查询加结果缓存，解决「查询太长」；按聚合维度分片，解决「基数太高」。读完你能拿到一组可复现的 docker 命令去亲眼验证性能差异，也能理解为什么 Cortex 的 query frontend 正在长成一个带 MapReduce 味道的查询规划器。

---

在 KubeCon San Diego 上，我讲了一场更新并修订过的 "Blazin' Fast PromQL"。这篇博客是那场演讲的简要整理，以及你自己复现结果的步骤。

## 动机：高基数遇上单线程

在 Prometheus 的世界里有个经验法则：单个 PromQL 查询不要涉及超过约 100k 条 timeseries。考虑到 Prometheus 实例通常与被监控的业务部署在一起，这个限制是合理的——在多团队、多区域的部署形态下，单个 Prometheus 服务器里的数据量天然有上限。但当你想把一整批 Prometheus 实例的数据汇总到一处时，这套推理就不成立了：你必然会超出一台机器的存储与查询能力。

用数字说话：在 Grafana Labs，我们跑着约 10 个地理分布的 Kubernetes 集群，每个集群至少有 一对 Prometheus 实例。每个实例平均有约 300k active series，最大的一个约 2m，总计约 6m。在单个集群上查 `container_cpu_usage_seconds_total` 大约只涉及 ~30k series；跨全部集群就是 ~300k。

我们用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=even-more-blazin-fast-promql&plcmt=in-text) 的 Prometheus 服务把这些多实例的数据汇总到一处，既做长期存储，也为了能对全部数据跑查询。Grafana Cloud 的 Prometheus 服务基于 [Cortex——一个我三年多前发起的、用来构建水平可扩展高可用 Prometheus 服务的开源 CNCF 项目](https://cortexmetrics.io/)。Cortex 的目标是尽可能做到与 Prometheus 100% 兼容，因此我们直接复用了 Prometheus 自己的 PromQL 引擎（以及大部分存储格式）。

但 Prometheus 里的 PromQL 引擎是「单线程」的（好吧，是单 goroutine 的 :-)）。这对 Prometheus 本身一直不是问题，尤其是考虑到 Prometheus 走的是单二进制、单进程、无依赖、刻意回避分布式系统的路线。可是 CPU 核心正在变慢而数量在变多，我们不能指望摩尔定律来加速 PromQL 查询。本文余下的部分，讲的就是我们在多核（以及多机）上并行化、分片 PromQL 的各种技术。

> 💡 **译注**：这里的关键不是「Prometheus 写得不够快」，而是设计取舍。一条 PromQL 查询在引擎内部是一个执行计划：先取 series，再逐个 step 求值，状态（比如 `rate` 需要的前一个样本）在 goroutine 内是局部的。要并行化就得先解决「谁来切分、谁来合并、跨 shard 的 label 怎么对齐」——这些在单机单进程模型里根本不需要回答。Cortex 之所以能动手，正因为它本来就是个分布式系统，前面已经有一层可以拦截和改写查询的 frontend。

## 第一步：基于时间的并行化与缓存

我们对这个问题的第一次尝试，是像 [Trickster](https://github.com/Comcast/trickster) 那样缓存重复查询的结果，并沿时间轴把长的 PromQL 查询切开。这给绝大多数查询带来了巨大的性能提升，但并没有解决上面说的高基数问题。这些技术的细节我们已经在[之前的一篇文章里深入讲过](https://grafana.com/blog/2019/09/19/how-to-get-blazin-fast-promql/?pg=even-more-blazin-fast-promql&plcmt=in-text)，这里不再重复。

作为这次演讲的一部分，我们演示了把并行化、带缓存的 query frontend 架在一个普通 Prometheus 服务器前面——证明这些技术并不只适用于 Cortex。你可以自己试：

```
$ # Run a Grafana instance to compare the results
$ docker run -d -p 3000:3000 grafana/grafana

$ # Grab & build Cortex, and run an instance of the query frontend
$ git clone https://github.com/cortexproject/cortex
$ cd cortex
$ go build ./cmd/cortex
$ ./cortex \
  -config.file=./docs/configuration/prometheus-frontend.yml \
  -frontend.downstream-url=http://demo.robustperception.io:9090
```

打开 <http://localhost:3000>，用用户名/密码 "admin/admin" 登录。添加两个 Prometheus 数据源，一个指向 <http://demo.robustperception.io:9090>，另一个指向 <http://host.docker.internal:9091>。

用 Grafana 的 explore 模式，对 Robust Perception 的 Prometheus 实例跑一条覆盖 7 天的查询：`histogram_quantile(0.50, sum by (job, le) (rate(prometheus_http_request_duration_seconds_bucket[1m])))`。它大概要花 **~5-6 秒**。现在把同样的查询打到本地的 Cortex frontend 上，应该只要 **~2 秒**。在缓存冷的情况下，这体现的就是并行化查询的效果。再跑一次同样的查询——这次命中缓存结果——你会看到它只要 **~100ms**。

别盯着这些耗时数字的绝对值看——它们相当偶然，取决于你的网络状况、有多少人在用那个 Prometheus 实例，而且会随 Prometheus 版本变化。但几个月来，它们之间的相对差距一直相当稳定。

现在就把 query frontend 部署到你所有 Prometheus 实例（甚至 Thanos）前面，然后看着 Prometheus 实例上的负载下降、所有 dashboard 渲染变快。

下面的图把这两步叠加后的查询路径画在一起：

![query frontend 拦下 PromQL：先按时间切分并查缓存，再按聚合维度拆成 N 个带 shard 标签的 partial 查询并行下发，最后合并 partial 结果并做二次聚合。](/images/posts/grafana/317-even-more-blazin-fast-promql/01-query-frontend.svg)

## 第二步：聚合分片

KubeCon 演讲里新增的内容是聚合分片（aggregation sharding）的概念。本质上就是把这样的查询……

```
sum(rate(foo{bar=”baz”}[1m]))
```

……改写成这样的查询……

```
sum(
  sum(rate(foo{bar=”baz”, shard=”1”}[1m]))
  “+”
  sum(rate(foo{bar=”baz”, shard=”2”}[1m]))
  ...
  sum(rate(foo{bar=”baz”, shard=”16”}[1m]))
)
```

……然后把每个 partial 聚合放到不同的 worker 上执行。测试与预发环境的早期结果表明，对于高基数查询，这能带来**约 5 倍的查询延迟下降**。

这里面有很多微妙之处：保证 label 在 partial 聚合之间被正确地传播；保证 binary operation 这类东西不被分片；把不容易直接分片的查询改写成可以分片的形式（比如把 average 改写成 sum 除以 count）。Cortex 的 query frontend 正越来越像一个查询规划器，还掺了一大勺 MapReduce 的味道……

这项工作仍在进行中，我要特别感谢 Owen Diehl 和 Cyril Tovena 做出的出色工作。等我们在 Cortex 里把它投入生产之后，我们非常期待把这项技术也带到 Thanos 之类的系统上——那样就可以把 partial 聚合推到边缘的 Prometheus 实例上，不必再跨越广域网搬运 chunk 数据。

> 💡 **译注**：为什么「把 avg 改写成 sum/count」是必须的？因为分片的本质是「部分结果可加」。`sum` 天然可加，16 个 partial sum 相加必得全局 sum；而 `avg` 不可加——16 个分片的平均值取平均，只有在每个分片样本数相同时才等于全局平均，实际几乎总是不成立。改写成 `sum(x) / count(x)` 后，分子分母各自可加，再相除才安全。同理，`max`/`min` 可加（取 max/min 即可），`count_distinct`、分位数（quantile）不可直接拆，这也是分片规则必须按函数白名单来写的原因。

## TLDR；更快的查询，更高的基数

如果你读到了这里——干得漂亮！

在这篇博客里，我们让你看到我们在怎样把 Prometheus 查询语言的能力边界往前推。基于时间的并行化、结果缓存，加上聚合分片的组合，能让你以亚秒级延迟执行那些原本要花几十秒的查询。这使用户可以一次查询你全部的 Prometheus 数据——这正是容量规划和性能回归分析这类场景的关键。我们致力于把这项技术开放给整个 Prometheus 生态——不只是 Cortex，还有「普通」的 Prometheus、Thanos 等等。

---

## 总结

- **瓶颈的成因要说清楚**：PromQL 引擎是单 goroutine 的，而汇总多集群数据必然把基数推过 100k series 的经验线；这不是配置问题，是架构层面的单机上限。
- **两级手段解决两个不同的问题**：时间切分 + 缓存对付「查询窗口太长、重复请求太多」，聚合分片对付「单次求值的 series 太多」；只做前者，高基数查询依旧慢。
- **分片的前提是「部分结果可加」**：`sum`/`count`/`min`/`max` 可以拆，`avg` 必须改写成 `sum/count`，binary operation 与分位数类函数不能拆——分片规则要按函数白名单实现，而不是按查询形态猜。
- **这些技术不绑定 Cortex**：文章给的 docker 演示就是把 query frontend 架在普通 Prometheus 前面，所以别把它当成 Grafana Cloud 的专属优化。
- **别拿演示里的绝对耗时当基准**：作者自己强调数字受网络和下游实例负载影响，只有相对差距稳定；做容量评估要用自己环境的数据。
- 一句话：PromQL 的加速思路是把「一个引擎跑一条查询」换成「规划器拆查询、多 worker 跑 partial、再合并」。
