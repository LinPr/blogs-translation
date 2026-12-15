# ClickHouse Cloud 中的 Postgres Query Insights 正式登场

> 原文标题：Introducing Postgres Query Insights in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/postgres-query-insights-clickhouse-cloud
> 发布日期：2026-05-07

---

## 核心要点

- **Postgres Query Insights** 现已在 [ClickHouse Cloud Managed Postgres](https://clickhouse.com/cloud/postgres) 中进入 preview：把数据库跑过的每一条查询模式按影响排序，并给出「为什么慢」的完整诊断视图。
- 背后是开源扩展 [pg_stat_ch](https://github.com/clickhouse/pg_stat_ch)：它把逐语句的遥测数据流式写进 ClickHouse，这正是 Insights 能对十亿行做亚秒聚合的前提。
- 产品分三个界面，按实际使用顺序排列：**Overview**（查询量、错误率、缓存命中率、操作类型分布、延迟趋势）、**Slow patterns**（一条查询模式一行，可按总耗时／总 CPU／错误数／最大延迟／P95 排序）、**Detail**（p95/p99、CPU 时间去向、缓存与磁盘读取、临时块、并行 worker 数、WAL 量）。
- 一个 30 秒左右的端到端案例展示了排查路径：p50 正常而 p99 爬升 → 按总耗时排序定位到一条 `JOIN + ORDER BY + LIMIT` → flyout 里看到 `Temp block ops` 非零且实际启动的并行 worker 少于计划 → 用 `EXPLAIN (ANALYZE, BUFFERS)` 确认 `Sort Method: external merge`。
- pg_stat_ch 的归一化在 **Postgres 内部**完成：在 parse-analyze 阶段把字面量替换成 `$1`、`$2` 占位符，按 queryid 缓存在每个 backend 的 LRU 里，**带值的原始 SQL 从不离开数据库**，PII／PHI 按设计不进遥测流。
- 开销约**每条语句 3%**：入队走共享内存环形缓冲区的非阻塞 try-lock，抢不到锁就在本地排队到事务结束再刷；压力过大时用计数器丢弃事件，而不是对 Postgres 施加背压。

## 导读

Query Insights 想解决的是一个很具体的痛点：数据库「慢」是个笼统的结论，而 Postgres 已经把答案分散在一堆视图里——`pg_stat_statements`、`pg_stat_activity`、`EXPLAIN`、buffer 与 temp 计数器各说一半，运维得自己在脑子里做联表。这篇文章介绍 ClickHouse 如何用自家的列存去接住 Postgres 的逐语句遥测，把「哪条语句最贵」和「贵在哪一步」合并成同一个界面的两次点击。文中有一个完整的延迟回归案例，从打开图表到改索引／调 `work_mem` 收尾，可以当作排查模板直接复用。读的时候值得特别留意两处设计取舍：为什么归一化必须发生在数据库内部，以及为什么扩展在压力下选择丢事件而不是反压业务库。

---

一条查询慢，总是有原因的。Postgres 已经暴露了其中很多信号；**pg_stat_ch** 把它们按语句捕获下来，**Postgres Query Insights** 把它们拼在一起。

**Query Insights** 现在已为 [ClickHouse Cloud Managed Postgres](https://clickhouse.com/cloud/postgres) 提供预览：你的数据库跑过的每一种查询模式，按影响排序，并且附带「它为什么慢」的完整诊断画面。[pg_stat_ch](https://github.com/clickhouse/pg_stat_ch) 是我们为了让 Insights 成为可能而构建的开源扩展，它把逐语句遥测流式送进 ClickHouse。

## 你能得到什么 {#what-you-get}

三个界面，按你实际会用的顺序排列。

### 总览 {#overview}

![](https://clickhouse.com/uploads/pg_query_insights_may2026_image1_532736ce50.png)

打开 **Query insights** 标签页，你会落在一个一屏就能看完的数据库体检报告上：

- 查询量
- 错误率
- 缓存命中率
- 你的负载实际由哪些操作类型构成
- 你所选时间窗口内的延迟

一屏就能告诉你数据库是否健康。不用往下钻，不用交叉比对，也不用同时在脑子里按住好几个标签页。

### 慢模式 {#slow-patterns}

![](https://clickhouse.com/uploads/pg_query_insights_may2026_image2_b916e3ce03.png)

当总览指向了问题，调查的起点就是那张模式表。数据库跑过的每一种查询模式占一行，按你怀疑的维度排序：

- 总运行时间
- 总 CPU
- 错误数
- 最大延迟
- P95

按**总耗时**排序时，最上面那条通常就是「什么最花钱」的答案。它未必单次最慢。一条每天跑八百万次、每次 12 毫秒的查询，可能比一条只跑过一次、耗时 3 秒的查询更要紧。

每一种排序都是一个不同的透镜。**总 CPU** 显示计算密集的模式。**错误数**暴露反复出现的失败。**P95** 抓住最糟的离群值。合在一起，它们把「大概哪里不对」变成一个具体的下手点。

你还可以把表收窄到正在排查的那一片负载，依据是：

- 数据库
- 应用名
- 操作类型
- 用户

*「只给我看 orders 服务在 sales 库上做的事。」*

### 详情 {#detail}

![2026-05-07_11-52-56.png](https://clickhouse.com/uploads/2026_05_07_11_52_56_f30d449327.png)

点进某个模式的那一行，抽屉就会打开。调查就是在这里*落地*的。

抽屉会取出该模式在你所选时间范围内的每一次执行，把解释「为什么慢」的计数器聚合起来：

- 分位延迟（p95/p99）
- 时间花在哪了，按 CPU 拆
- 从缓存读到了什么，从磁盘读到了什么
- 什么溢写到了临时文件（blocks read）
- 该启动并行 worker 的地方有没有启动
- WAL 体积从哪来

诊断一个慢模式所需的一切，都在一个地方，一眼看完。

## 一次端到端的延迟回归 {#a-latency-regression-end-to-end}

下面是一个具体走查。你有一个托管 Postgres 实例，在支撑一个销售订单看板。过去一周，看板主接口的 p99 延迟一直在缓慢爬升。p50 正常。用户偶尔反馈查询慢和查询超时。你打开 Query Insights 想知道是哪条查询的责任。

**1. 打开标签页。**

你落在实例页，点 **Query insights**。统计网格显示：查询量平稳、错误率平稳、缓存命中率 99.4%。第一眼没什么可警惕的。

**2. 切换图表指标。**

默认图表是 `query_count`。你把它切成 `p99_duration`。曲线在这一周里向上倾斜。p50 保持平稳。回归是真的，而且在尾部。

**3. 找到慢模式。**

你把模式表按 **Total Duration** 或 **P99** 或 **Avg Duration** 降序排。最上面一行：

```sql
SELECT *
FROM orders
JOIN customers ON orders.customer_id = customers.id
WHERE orders.status = $1
ORDER BY orders.created_at DESC
LIMIT $2;
```

**4. 打开模式抽屉。**

- 平均延迟是健康的，个位数毫秒
- p99 在几百毫秒（尾部才是真问题）
- 缓存命中率接近 100%，所以瓶颈不是 shared buffer 的 I/O
- WAL 字节数为零，对只读查询来说符合预期

再钻进抽屉里的近期执行记录：

- `Temp block ops` 非零（排序在往磁盘溢写）
- `Parallel workers launched` 明显低于 `parallel workers planned`

这个组合很关键。它不是写问题。不是 buffer pool 问题。查询在排序时溢写，而溢写正是把尾部推上去的原因。

**5. 修复。**

一旦识别出溢写，下一步是用 `EXPLAIN (ANALYZE, BUFFERS)` 确认。执行计划会把 Sort 节点标记为溢写到磁盘，并给出排序在执行期间实际消耗了多少内存。你会看到 `Sort Method: external merge  Disk: NkB`，而健康的计划会显示 `Sort Method: quicksort  Memory: NkB`。Disk 那个数字告诉你排序写了多少临时文件。把它和你配置的 `work_mem` 对比：小幅超出是调参问题，超出好几倍是计划形状问题。

从这里往下，修法就清楚了：加一个能支撑过滤和排序的索引，让 Postgres 完全绕开排序；或者给合适的角色或会话调高 `work_mem`，让排序有足够空间在内存里跑；或者两者都做。Query Insights 把你指到那个模式上；EXPLAIN ANALYZE 告诉你怎么动手。

> 💡 **译注**：为什么先看 `Temp block ops` 而不是先加索引？因为索引只对「能靠索引消除排序」的形态有效。如果溢出的是哈希连接或聚合的中间结果，加索引毫无作用，反而白付写入代价。抽屉里「实际启动的并行 worker 少于计划」这一条才是判据所在：worker 没起来，说明并行度被内存或并发限制压住了，此时该调 `work_mem` 或 `max_parallel_workers`，而不是继续往索引上使劲。

## 健康的实例 {#healthy-instance}

修复上线后，差别会立刻在 Query Insights 里显现。溢写从该模式的详情里消失，并行 worker 按计划启动，p99 回落并与 p50 齐平。总览也确认了这一点：缓存命中率稳定，没有新错误，延迟全面走平。实例又健康了。

健康的实例有一种熟悉的样子。缓存命中率停在高位九十几。查询量随应用流量起伏，而不是与之相逆。错误率保持平稳或为零。模式表里没有单一的主导者：总耗时分散在许多模式上，没有一个明显甩开其余。各分位延迟彼此贴得紧，p99 保持在 p50 合理的倍数之内。当一切看起来都是这样时，Query Insights 正以最好的方式保持安静。

## 它是怎么构建的 {#how-its-built}

产品背后的几个设计取舍：

**我们用和客户同一个引擎。** Insights 的后端就是 ClickHouse Cloud——在我们所知范围内，是存储和查询这种形状、这种体量数据最快的方式。一个繁忙 Postgres 实例的逐查询遥测是每天数百万行。ClickHouse 从多个生产者接入，列式压缩让保留数月的逐执行明细依然便宜，十亿行上的聚合是亚秒级。当你在一个繁忙数据库上按周或按月切片每一条执行过的语句时，UI 仍然保持可交互：分位重算、排名重排、过滤切换都非常快。

**归一化在 Postgres 里、上线之前完成。** 我们钩住 parse-analyze 阶段——Postgres 刚解析完一条语句、并识别出查询文本中每个字面量位置的时刻。我们把每个字面量换成占位符（`$1`、`$2`……），并把生成的模式按 queryid 缓存在每个 backend 的 LRU 里。当执行器完成这条语句时，挂到事件上再入队的就是那个缓存下来的模式。带值的原始语句从不离开数据库。**PII 和 PHI 按设计不在遥测流里。**

**不挡数据库的路。** 每条语句约 3% 的生产者开销：入队路径在共享内存环形缓冲区上用非阻塞的 try-lock。如果锁有竞争，生产者就在本地排队，到事务结束时再刷，而不是自旋或阻塞。压力之下，扩展用计数器丢弃事件，而不是对 Postgres 施加背压。遥测的第一条规则：绝不要成为你本想测量的那个瓶颈。

**开源。** [pg_stat_ch](https://github.com/clickhouse/pg_stat_ch) 采用 Apache 2.0 许可。跑在任何 Postgres 上，送到任何 ClickHouse 里。

**原始事件，不是聚合。** pg_stat_ch 对每条执行语句（顶层与嵌套）发出一条原始事件，受采样控制。UI 里的每一个分位、每一次排名、每一份拆解，都是对着同一条事件流跑的 ClickHouse 查询。

> 💡 **译注**：为什么坚持存原始事件而不是预聚合？预聚合把问题提前定死了——你只能在写入时决定「按哪几个维度聚合」，之后想按应用名、用户、操作类型重新切片就没有数据可切。存原始事件则把聚合推迟到查询时，代价是存储与查询成本，而这两样恰好是列存最擅长的。这也解释了为什么整套产品的可行性建立在使用 ClickHouse 自身之上。

## 接下来 {#whats-next}

我们正在做的下一步包括：一个 **Open API**，把 UI 所运行的同一份数据暴露出来，专为 agent 时代而做。让你的 AI agent 直接访问模式聚合和逐执行计数器，它们就能在你的数据上推理、自主识别瓶颈，并对应用里慢掉或失败的部分采取行动。

下面是这个 Open API 的抢先预览，以及它如何赋能 agent。我们用一个叫 [HouseClick](https://github.com/ClickHouse/HouseClick) 的演示应用做了测试。

<iframe width="768" height="432" src="https://www.youtube.com/embed/8lwdCP8ELtY?si=WIRjNu0PBKuW4sYx" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

那个演示的 PR：[https://github.com/ClickHouse/HouseClick/pull/55](https://github.com/ClickHouse/HouseClick/pull/55)

我们也在做 **wait events**，用于按执行归因 Postgres 到底在等什么（I/O、锁、buffer pin、IPC、客户端），以覆盖那种「CPU 和 I/O 计数器都很小、查询却仍然花了几百毫秒」的 UI 场景。

我们还计划为较慢的查询暴露 EXPLAIN 计划，帮用户定位执行计划中的慢点。目标是让这件事可配置，以控制对数据库的负载，例如只开 `ANALYZE` 不开 `BUFFERS`，或为计划收集设置查询延迟阈值。

在这些数据之上，我们计划提供可执行的建议，例如索引提示、`work_mem` 调参建议、autovacuum 指导，以降低「接下来该做什么」的认知负担。我们还想加入回归告警，覆盖 p99 延迟翻倍、出现新的头号问题、错误数越过既定阈值这类情况。

## 试用 {#try-it}

注册 ClickHouse Cloud 并开一个 Postgres 服务即可试用 Query Insights。如果你已经有 Postgres 服务但看不到 Query Insights，请提一张支持工单，我们会为你启用。开始方式：

- [注册 Postgres managed by ClickHouse](https://clickhouse.com/cloud/postgres)
- [跟着快速开始走](https://clickhouse.com/docs/cloud/managed-postgres/quickstart)
- [浏览文档](https://clickhouse.com/docs/cloud/managed-postgres)

为 Postgres 的 Query Insights 提供动力的扩展在 [github.com/clickhouse/pg_stat_ch](https://github.com/clickhouse/pg_stat_ch)，Apache 2.0：提 issue、发 PR、跑在你自己的任意 Postgres 上。

---

## 注册 Postgres managed by ClickHouse

想进一步了解如何使用 Postgres managed by ClickHouse？

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-544-sign-up-for-postgres-managed-by-clickhouse-sign-up&utm_blogctaid=544)

---

## 总结

- **把分散的信号合到一个视口**：Query Insights 的价值不在于采集了新东西，而在于把查询量、错误率、缓存命中率、分位延迟和 CPU／临时块／WAL 计数器放进同一条时间轴，让「哪条语句贵」和「贵在哪一步」不再需要人工联表。
- **排序维度决定排查方向**：总耗时找「最花钱」，总 CPU 找计算密集，错误数找反复失败，P95 抓离群值。高频小查询常常比单次慢查询更值得优先处理。
- **溢写是尾部延迟的常见元凶**：`Temp block ops` 非零加上「实际并行 worker 少于计划」这个组合，说明问题在内存与并行度而非索引缺失；此时加索引无效，应先看 `work_mem` 与 `EXPLAIN (ANALYZE, BUFFERS)` 里的 `Sort Method` 行。
- **归一化必须在数据库内部完成**：把字面量在 parse-analyze 阶段替换成 `$1` 占位符，是 PII／PHI 不进入遥测流的根本保证，而不是事后再做脱敏。
- **遥测不能反压业务库**：3% 的每语句开销、非阻塞 try-lock 入队、压力下丢事件而非阻塞，这三条共同决定了这个扩展可以长期挂在生产实例上。
- **当前边界**：Query Insights 处于 preview；wait events、EXPLAIN 计划收集、可执行建议与回归告警都还在路线图上，Open API 是后续 agent 集成的前提。
