# KubeCon 上的 Grafana Labs：Cortex 的查询性能是怎么练成的

> 原文标题：Grafana Labs at KubeCon: Awesome Query Performance with Cortex
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-awesome-query-performance-with-cortex/
> 发布日期：2019-05-31

---

## 核心要点

- Cortex 内嵌 Prometheus 的 PromQL 引擎，外接自己的 scale-out 存储引擎，因此查询能力与用户自建 Prometheus 保持特性兼容。
- 最初的查询路径是「label matcher 找 series → 二级索引找 chunk → 拉进内存做 merge 与 dedupe → 交给 PromQL 引擎」，而单纯增加无状态查询副本只提升并发查询数，单条查询仍由一个进程处理。
- 优化一：把「内存里解压后合并」换成 batch iterator 流式去重——纯 iterator 方案内存极省但堆操作开销巨大，批量化之后既拿到了接近原方案的速度，又保住了接近纯 iterator 的内存占用。
- 优化二：在索引前、chunk 前到处加 memcached，并让 ingester 对已写入索引的数据多保留 15 分钟，使 chunk index 条目在 15 分钟内可视为有效，从而可被缓存。
- 优化三：新增 query frontend，负责对齐（把起止时间对齐到 step）、拆分（大时间范围切成并行子查询）、缓存（含部分重叠结果拼接）、按租户排队（防止单个大查询饿死别人的小查询）。
- 效果：Grafana Cloud 上 Cortex 平均响应时间 <50ms、p99 <500ms；下一步与 Thanos 团队合作，在 PromQL 层进一步并行化大查询。

## 导读

这是 KubeCon + CloudNativeCon EU（巴塞罗那）上一场 Cortex 深入演讲的整理稿，回答的问题是：Cortex 作为 Prometheus 的长期存储，为什么查询还能这么快？文章把一年的优化拆成三块讲透——流式合并的 batch iterator、几乎无处不在的 memcached、以及引入 query frontend 做对齐/拆分/缓存/排队——最后给出线上 <50ms 平均、p99 <500ms 的实测数字。读完你能理解「查询慢」在长期存储里通常不是引擎慢，而是 IO 放大、内存爆炸和调度不公，也能判断哪些优化可以直接搬到自己的 Prometheus 兼容系统里。

---

上周在巴塞罗那的 KubeCon + CloudNativeCon 上，Weaveworks 的 Bryan Boreham 和我做了一场关于 [Cortex](https://github.com/cortexproject/cortex) 的深入演讲。Cortex 是一个 Apache 许可的 OSS 项目，也是 [CNCF Sandbox 项目](https://www.cncf.io/sandbox-projects/)：一个水平可扩展、高可用、面向 Prometheus 的长期存储。Grafana Cloud 的托管 Prometheus 就是由 Cortex 驱动的。

在那场演讲里，我们重点讲了为了让 Cortex 的查询性能变得出色，我们做了哪些事。

Cortex 内嵌了 [Prometheus](/oss/prometheus/?pg=grafana-labs-at-kubecon-awesome-query-performance-with-cortex&plcmt=in-text) 的 PromQL 引擎，并把它与 Cortex 自己的 scale-out 存储引擎对接起来。这让我们在查询上保持与用户自建 Prometheus 实例的特性兼容。查询由一组无状态、可水平扩展的查询任务来处理。你可以增加更多副本去「提升」性能——但这只提升并发查询的处理能力，单条查询仍然由一个进程完成。

下图是一条查询在 Cortex 里走过的路径——注意它只依赖用户查询里给出的信息：

{{< figure src="/images/posts/grafana/200-grafana-labs-at-kubecon-awesome-query-performance-with-cortex/01-query-path.svg" caption="Cortex 的查询路径：label matcher 先定位 series，再用二级索引按时间范围找 chunk，多副本 chunk 在内存里合并去重成引擎可读格式，最后交给 PromQL 引擎。" >}}

听起来可能很显然，但我们必须做到：仅凭用户查询里的信息——label matchers 和时间范围——就能在 Cortex 里回答查询。首先我们用 matcher 找到匹配的 series，然后用二级索引找出这些 series 在所需时间范围内的所有 chunk。接着把这些 chunk 取到内存里，合并并去重成 Prometheus PromQL 引擎能理解的格式。最后把它交给 PromQL 引擎执行，把结果返回给用户。

*（原文此处有一张标为「Query Path 2018」的配图）*

过去一年里，我们做了若干项优化。

## 优化一：用 batch iterator 合并结果

Cortex 把你发送的数据以高度压缩的 chunk 形式存了多份副本。要执行查询，就必须把这些数据取出来、合并、去重。

最初的做法很朴素：在内存里解压数据，然后合并解压后的数据。这非常快，但吃内存很厉害——当大查询打过来时，会把查询进程直接 OOM 掉。

于是我们改用 iterator，以流式方式对压缩 chunk 去重，完全不整体解压。这非常高效、内存占用极小——但性能糟糕透顶。我们用堆（heap）来存这些 iterator，而堆上的操作（找出下一个 iterator）开销大得离谱。

接着我们转向了 batch-iterator 方案：不是每次迭代只取一个样本，而是一次取一批。我们仍然用堆，但用的次数少得多。这几乎和最初那套方案一样快，而内存占用几乎和纯 iterator 方案一样低。

## 优化二：把……所有东西都缓存起来

如前所述，Cortex 会先查索引确定要取哪些 chunk，然后取 chunk、合并，再在结果上执行查询。

我们在所有可能的位置都加了一系列 memcached 集群——索引前面、chunk 前面，等等。这些缓存在削峰上非常有效，也大幅改善了平均查询延迟。

缓存层叠在写入与读取之间，形态如下图：

```
                    ┌────────────┐
   query ──────────▶│ memcached  │──命中──▶ 直接返回
                    └─────┬──────┘
                          │ 未命中
                          ▼
   ┌────────────┐   ┌────────────┐   ┌──────────────┐
   │ 索引读取   │   │ chunk 读取 │   │ merge/dedupe │
   └────────────┘   └────────────┘   └──────────────┘
        ▲                 ▲
        │                 │
   各自前置 memcached 集群（削峰 + 降平均延迟）
```

在 Cortex 里，索引是不断变化的。我们不得不调整写入路径来确保索引可被缓存：必须让 ingester 把它们已经写入索引的数据再多保留 15 分钟，这样 chunk index 里的条目就可以被认为在至多 15 分钟内是有效的。

*（原文此处有一张标为「More Caching」的配图）*

## 优化三：查询并行化与结果缓存

我们在查询流水线里新增了一个角色：query frontend。

它负责对查询做对齐、拆分、缓存和排队。

{{< figure src="/images/posts/grafana/200-grafana-labs-at-kubecon-awesome-query-performance-with-cortex/02-query-frontend.svg" caption="query frontend 位于查询真正执行之前：对齐时间范围、把大查询拆成并行子查询、短路重复查询，并按租户排队之后才派发给无状态查询服务。" >}}

**对齐（Aligning）**：我们把进来的查询的起止时间对齐到它的 step 上。这能让结果更容易被缓存。Grafana 6.0 现在默认就会做这件事。

**拆分（Splitting）**：把时间范围很大的查询拆成多个更小的查询，这样它们可以并行执行。

**缓存（Caching）**：如果完全相同的查询被问了两次，我们可以直接返回上一次的结果。我们还能检测「发来的查询」与「已缓存结果」之间的部分重叠，把缓存结果与查询服务返回的结果拼接起来。

**排队（Queuing）**：我们把查询放进按租户划分的队列，确保某个客户的一条大查询不会把其他客户的小查询 DoS 掉。然后我们按顺序、并行地派发查询。

## 其他优化

我们还做了许多别的调整来提升性能。

我们优化了 JSON 的序列化与反序列化——对于返回极多 series 的查询，这一项影响很大。

我们加了 HTTP 响应压缩，这样链路较慢的用户也能拿到较快的查询响应。

我们对索引行做了哈希与分片，以保证索引上更好的负载分布；同时也意味着可以并行查找更小的行。

一句话：栈的每一层都被优化过了。

结果也很清楚：运行在 Grafana Cloud 里的 Cortex，在我们所有生产集群上平均响应时间 <50ms、99 分位响应时间 <500ms。我们对这个结果相当自豪，也希望你能感受到这些改进。

但我们还没做完。我们计划与 Thanos 团队合作，在 PromQL 层进一步并行化大查询。这应该能让 Cortex 在高基数（high cardinality）负载下表现更好。

大多数大规模、集群化的 TSDB 谈的都是*写入*性能——事实上，每秒摄入数百万样本确实很难。Cortex 生命里的前三年，我们谈的都是摄入挑战。现在我们转向谈*查询*性能了。我认为这是 Cortex 项目成熟度的一个好迹象，也让我感觉不错。

想了解更多关于 Cortex 的内容，可以看[我们博客上的文章](/tags/cortex/?pg=grafana-labs-at-kubecon-awesome-query-performance-with-cortex&plcmt=in-text)，也欢迎到 [GitHub](https://github.com/cortexproject/cortex) 上参与进来。

> 💡 **译注**：为什么「加查询副本」救不了慢查询，而 query frontend 能？因为这两者解决的是不同层面的问题。增加无状态查询副本只是让系统能同时处理更多条查询——吞吐上去了，但任何单条大查询（比如一次拉一周的高基数数据）仍然在单个进程里从索引一路扫到 PromQL 引擎，耗时不变。要想缩短单条查询的墙钟时间，只能让这条查询本身被切成多段并行执行，这正是 query frontend 的「拆分」在干的事；而「对齐到 step」和「结果缓存/部分拼接」则是从另一个方向省时间——让重复计算不再发生。这也是为什么文中说索引条目要在 ingester 里多留 15 分钟：缓存的有效期不能长于数据的稳定性，否则缓存会把「还没落定」的索引状态当成真相锁住，产生错误结果。

## 总结

- Cortex 的查询路径本质是「用索引换 IO」：只用 label matchers 和时间范围定位 series 与 chunk，再把多副本数据 merge 去重后喂给 PromQL 引擎，这条路径决定了所有优化的着力点。
- 流式合并的性能拐点很典型：纯 iterator 省内存但堆操作太贵，整体解压快但会 OOM，batch iterator 是两者的折中——把「每次迭代取一个」改成「取一批」，是这类优化里最通用的手法。
- 缓存一切的前提是「可缓存」：索引本来一直在变，靠让 ingester 多保留 15 分钟，才把一份持续变化的数据变成「15 分钟内有效」的稳定条目。
- query frontend 的四个职责（对齐、拆分、缓存、排队）其实分别对应四类问题：缓存命中率、单查询墙钟时间、重复计算、租户间公平性；把它们放在一个独立角色里，是因为这些决策发生在真正执行查询之前。
- 15 分钟保留期与「索引可缓存」是一组耦合的取舍：保留期越长，缓存命中越好，但查询看到的数据可能越旧——这个不一致窗口必须在设计时明确接受。
- 剩余工作是让 PromQL 层本身也能并行，这在高基数场景下才真正见效；也就是说文中 <50ms 的数字是在当时负载特征下取得的，不能直接外推到任意基数。

