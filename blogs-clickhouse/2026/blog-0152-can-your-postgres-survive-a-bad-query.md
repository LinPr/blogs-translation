# 你的 Postgres 扛得住一条坏查询吗？

> 原文标题：Can your Postgres survive a bad query?
> 原文链接：https://clickhouse.com/blog/can-your-postgres-survive-a-bad-query
> 发布日期：2026-09-28
> 原文作者：Kevin Biju Kizhake Kanichery

---

## 核心要点

- Postgres **没有「一条查询最多用 X MB 内存」这个开关**：只有 `work_mem`（默认 `4MB`），而它按「执行节点」生效，不按查询生效；哈希类节点还要再乘 `hash_mem_multiplier`（默认 2.0）。
- 一条 2000 个 API key、3 万次调用的普通聚合查询只占约 0.8 MB；数据涨到 5.5 万 key、900 万次调用后，同样查询在 3 个进程（2 个 worker + leader）上吃掉约 **33 MB 内存 + 23 MB 磁盘 I/O**，超过 `work_mem` **8 倍**。
- 把 `work_mem` 调到 8 MB 能止住落盘，但实际占用会变成 **~68 MB**（8.5 倍）——因为 `hash_mem_multiplier` 是**逐节点**修饰符，不是查询级上限。
- 有些内存结构根本没有落盘兜底：`WITH RECURSIVE … UNION` 的去重哈希表要在整个查询生命周期内保留每个可达节点，`BuildTupleHashTable` 本身没有落盘逻辑。
- 在 ~1260 万节点的环形图上做测试，ClickHouse Managed Postgres 在 **23 并发时查询完成率 32%、集群存活率 100%**；RDS 是 **7% 查询完成率、0% 集群存活率**，19 连接起就进 crash recovery。
- 取舍是显式的：ClickHouse Managed Postgres 的 backend 内存封顶在主机 RAM 的 **57%**（16 GiB 机器上约 9 GiB），默认 `shared_buffers` 独占 4 GB（25%），代价是中低并发下比 RDS 更早开始拒绝查询。

## 导读

这篇文章问的是「可靠性」这个不太上头条的维度：当一条查询的内存需求远超预期时，你的 Postgres 是**丢一条查询**，还是**丢整个实例**？作者先用 `EXPLAIN` 拆解 `work_mem` 为什么不是查询级上限（并行 worker 乘以节点数），再指出有一类结构（递归 CTE 的去重哈希表）根本不参与落盘，然后用同一套压测打了四家托管 Postgres。读完你能拿到两个东西：一套判断「这条查询到底会吃多少内存」的心算方法，以及一个明确的产品取舍——为什么要主动把内存上限压到 57%，以及这个上限换来了什么。

---

2026 年，Postgres 托管服务商一点都不缺，要部署下一个应用背后的数据库，很容易挑花眼。你当然可以看性能（这方面我们[表现得*还不错*](https://clickhouse.com/blog/postgresbench)）、价格和扩展支持这些维度。但还有一个维度没那么常被提起：**可靠性**。

数据库可靠性有很多面。Postgres 本身顽固地可靠。硬件可靠性是个有意思的议题，但今天我们要考察的每一家 Postgres 选项，超大规模云厂商要么自己提供、要么托管在同样的硬件上。所以在这个层面上，各家表现得都差不多，跟硬件的可靠度一致。

在我看来，**一个产品只有在承受它本不该承受的工作负载时还站得住，才算可靠**。我们做压力测试是为了抖出 Postgres 产品里的 bug，而客户有时会因为意外把自己的数据库逼到墙角——Postgres 的内存调优不是个已解决的问题；而且如今越来越大比例的 Postgres 数据库由 agent 供给、由 agent 驱动，「意外」这条路只会越来越拥挤。

## 内存管理与查询调优的流沙 {#the_quicksand_of_memory_management_and_query_tuning}

很遗憾，Postgres 没有一个设置项能说「一条查询最多只能用 X MB 内存，拜托了」。它有的是 `work_mem`（默认 `4MB`）——这个上限作用于每个「操作」，而不是每条查询。执行计划里每个需要内存的查询节点都有自己的 `work_mem` 预算，而一个计划可以同时有多个这样的节点。哈希类节点还要在此基础上再乘一个 `hash_mem_multiplier`。Postgres 文档写得很清楚：实际内存用量「could be many times the value of `work_mem`」（可能是 `work_mem` 的好几倍）。

为了说明查询调优有多棘手，我们来看一个全默认配置数据库上的简单 schema。只有两张表，支撑一个假想的 LLM 推理服务：

```sql
CREATE TABLE wm_api_keys (
  api_key_id uuid         PRIMARY KEY,
  tier       smallint     NOT NULL,
  scopes     text[]       NOT NULL,
  expires_at timestamptz,
  created_at timestamptz  NOT NULL
);

CREATE TABLE wm_api_calls (
  call_id     bigint         PRIMARY KEY,
  api_key_id  uuid           NOT NULL,
  called_at   timestamptz    NOT NULL,
  model_id    smallint       NOT NULL,
  tokens      integer        NOT NULL,
  cost_usd    numeric(10,6)  NOT NULL,
  latency_ms  integer        NOT NULL
);
```

除了来自 API 网关的 OLTP 流量，你的客户还经常打开一个按 key 下钻的控制台视图，背后是这条 SELECT：

```sql
SELECT c.api_key_id,
       sum(c.cost_usd)         AS total_cost_usd,
       sum(c.tokens)           AS total_tokens,
       count(*)                AS n_calls,
       max(c.called_at)        AS last_active_at,
       avg(c.latency_ms)::int  AS avg_latency_ms
FROM wm_api_calls c JOIN wm_api_keys k USING (api_key_id)
WHERE k.tier IN (0, 1, 2)
GROUP BY c.api_key_id
ORDER BY total_cost_usd DESC;
```

上线一小段时间后，你有 2000 个 API key（恭喜！），它们总共调用了 30,000 次。`EXPLAIN (ANALYZE, BUFFERS, VERBOSE)` 给出的计划平平无奇，相关几行如下：

```text
 Sort
   Sort Method: quicksort  Memory: 87kB
   ->  HashAggregate
         Batches: 1  Memory Usage: 689kB
         ->  Hash Join
               ->  Seq Scan on wm_api_calls c
               ->  Hash
                     Buckets: 2048  Batches: 1  Memory Usage: 68kB
```

三个节点占用内存：`Hash`（构建侧，68 kB）、`HashAggregate`（689 kB）、`Sort`（87 kB）。加起来约 0.8 MB，舒服地低于默认的 `work_mem` 阈值。

*关于内存核算的说明：本节里我们说「总内存」时，指的是每个占内存节点的峰值之和。Postgres 通常会把节点的内存保留到查询结束，所以我们认为这个近似足够接近。*

几个月后，你的产品正式爆红。你现在有 55,000 个 API key 和 900 万次 API 调用。跑这条查询的控制台页面开始变重，于是你去看计划：

```text
 Sort
   Sort Method: quicksort  Memory: 2926kB
   ->  Finalize GroupAggregate
         ->  Gather Merge
               Workers Planned: 2
               Workers Launched: 2
               ->  Sort  (loops=3)
                     Sort Method: external merge  Disk: 4256kB
                       Worker 0: external merge  Disk: 4256kB
                       Worker 1: external merge  Disk: 4248kB
                     ->  Partial HashAggregate  (loops=3)
                           Batches: 5  Memory Usage: 8241kB  Disk Usage: 3408kB
                             Worker 0: Batches: 5  Memory Usage: 8241kB  Disk Usage: 3400kB
                             Worker 1: Batches: 5  Memory Usage: 8241kB  Disk Usage: 3392kB
                           ->  Hash Join
                                 ->  Parallel Seq Scan on wm_api_calls c
                                 ->  Hash
                                       Buckets: 32768  Batches: 1  Memory Usage: 1671kB
```

仅仅是因为数据变多，两件事就变了。`wm_api_calls` 在磁盘上已经超过 1 GB，远超 `min_parallel_table_scan_size`（默认 8 MB），于是规划器拉来两个后台 worker 加速执行。现在有三个进程在跑 `Gather Merge` 之下的那棵局部子树：两个 worker 加 leader，而 leader 默认也充当一个 worker。每个进程都会为 `Gather Merge` 之下的每个节点建一份自己的副本，包括 join 的 `Hash`（1671 kB × 3 个进程 = 总共 5 MB）。**这里的要点是：每个 worker 都有自己的占内存节点，也各有自己的内存预算**，所以加并行 worker 等于给内存用量乘上了一个不透明的约 3 倍因子。

第二件事是落盘。`Partial HashAggregate` 在每个 worker 里都显示 `Memory Usage: 8241kB  Disk Usage: 3408kB`；每个 worker 的 `Sort` 显示 `external merge  Disk: 4256kB`。每个进程两个占内存节点，两个都在往临时文件写，因为它们都撞上了 `work_mem` 强制的节点上限。Postgres 的默认 `work_mem` 是 4 MB，但哈希类节点在落盘前能拿到 `work_mem * hash_mem_multiplier`（默认 2.0），所以 `Partial HashAggregate` 的上限是 8 MB。这个 `HashAggregate` 若不设上限，每个 worker 自然会用到约 14 MB，塞不进 8 MB，于是改为分成 5 批写盘。`Sort` 想要约 5 MB，塞不进 4 MB，于是走外部归并。

跨三个进程加起来：

- **内存**：`3 × (8.2 MB Partial HashAgg + 1.7 MB Hash) + 2.9 MB 外层 Sort ≈ 33 MB`
- **磁盘**：`3 × (3.4 MB HashAgg 分区 + 4.3 MB Sort) ≈ 23 MB`

对这条相对简单的查询，我们在用超过 `work_mem` **8 倍**的内存，而且每次打开控制台页面都要付出 23 MB 的磁盘 I/O。针对 `EXPLAIN` 里 `Disk Usage` 与 `external merge` 标记的一阶修法，是把 `work_mem` 抬到超过每个节点的工作集。

把 `work_mem` 提到 8 MB 可以消除落盘，代价是在跑这条查询的各个并行进程上总共用到那个数值的 **8.5 倍**（约 68 MB）——这是几个可调因素叠加的结果。规划器根据 `wm_api_calls` 的表大小选了 `workers + 1`，占内存节点的数量则来自查询本身与数据，而 `hash_mem_multiplier` 是**逐节点**的修饰符，不是查询级上限。这里只有 `work_mem`，逐节点、逐进程地生效，再对哈希类节点乘一个系数。

如果每条吃内存的查询都遵守这个模型，文章到这里就可以结束了。可惜并不是。

## 不是所有东西都会落盘 {#not_everything_spills}

有些执行器的内存分配在这个整齐的 `work_mem` 模型之外。问题不只是「把旋钮拧太高」或「忘了并行 worker 会乘上去」，而是**某些结构根本没有可用的磁盘兜底**，所以它们能一直长，直到查询结束或者 backend 内存耗尽。

把任意执行器状态落盘是复杂、脏乱、而且做不好会彻底摧毁性能的事。Postgres 在「权衡说得通」的地方投入了大量落盘工作，但也刻意让某些结构留在内存里。实践中这意味着：在病态条件下，确实可以跑出**不尊重内存调优参数**的查询。构成我们测试工作负载的那条查询就属于这种模式，值得深挖。

考虑在 Postgres 里表示有向图。最简单的模式是一张边表：

```sql
CREATE TABLE edges (
   src bigint NOT NULL,
   dst bigint NOT NULL,
   PRIMARY KEY (src, dst)
);
```

要找出从节点 0 出发能到达的所有节点，你会写一个递归 CTE。因为图可能有环，递归需要用 `UNION`（而不是 `UNION ALL`）才能终止，否则它会永远重复访问节点。使用 `UNION` 会触发执行器创建一个哈希表来对行去重。**这个哈希表为每个可达节点保留一条记录，在整个查询生命周期内存在，而它所在的内存上下文并不遵守 `work_mem` 去做落盘。**

```sql
WITH RECURSIVE walk(n) AS (
   SELECT 0::bigint
   UNION
   SELECT e.dst
   FROM walk
   JOIN edges e ON e.src = walk.n
 )
SELECT n
FROM walk;
```

这个哈希表由函数 `BuildTupleHashTable` 构建，而它本身没有任何落盘逻辑。同一个函数也支撑着本文前面 `GROUP BY` 例子里用到的 `HashAggregate`。那么，为什么那个哈希表能干净地落盘，这个不能？答案归结到哈希表的**用途**上。

在 `HashAggregate` 里，哈希表是一个**一次性累加器**：输入结束它就结束。这个明确的终点让 Postgres 可以监控表的大小，一旦越过 `work_mem * hash_mem_multiplier`，就开始把新分组的元组路由到磁盘，而不是让内存里的表继续长。输入耗干之后，Postgres 再逐个读回磁盘上的分区，独立聚合。

而在 `WITH RECURSIVE … UNION` 里，哈希表**需要为整条查询维护一个去重集合**。每一轮迭代产生的每个候选行，都必须跟到目前为止见过的所有 key 比对。把表的一部分送到磁盘，就意味着每次成员判断都要读回来，这对吞吐是灾难性的。所以这张表在整个查询生命周期内留在内存里，直到可达集被完整物化。

{{< figure src="/images/posts/clickhouse/blog-0152-can-your-postgres-survive-a-bad-query/01-compare.svg" caption="同一条病态查询的两种失败路径：内存封顶时 Postgres 自己返回 ERROR 并保住集群；不封顶时 OOM killer 杀掉 backend，Postgres 判定共享内存可能损坏并重启整个集群。" >}}

## 基准测试 {#benchmarking}

我们在一个重度施压内存的工作负载下测试了 4 家 Postgres 服务商。评判标准是：数据库应当能扛住尽可能多的负载，并把剩下的部分**干净地卸掉而不崩溃**。

我们把上面那条环形图递归 UNION 查询跑在一个约 1260 万节点的图上，去重哈希表吃掉约 1 GiB 内存。它用 `CROSS JOIN` 现场生成边，从而消除存储与缓存性能带来的方差。从每个节点出发，查询创建两条出边：一条指向下一个节点，一条指向 251 个位置之后的节点。「下一个节点」这条边保证每个节点都能从 0 到达；第二条边让多数节点拥有多条入边，于是 UNION 在每一轮都必须拒绝重复，同时把递归从数百万步缩短到数万步。

```sql
WITH RECURSIVE walk(n) AS (
  SELECT 0
  UNION
  SELECT (walk.n + step.s) % 12600000
  FROM walk
  CROSS JOIN (VALUES (1), (251)) AS step(s)
)
SELECT n FROM walk;
```

*关于内存核算的说明：Postgres 还会把 CTE 输出物化进一个 tuplestore，那个是遵守 `work_mem` 的，超出部分会落到临时文件（这个图上大约 200 MB），这会在多个 backend 之间造成一定 I/O 压力，但其速率低于同一时间施加的内存压力。*

被测的服务商是：

1. ClickHouse Managed Postgres \[r8gd.large, AWS us-west-2, 118GB local SSD, Postgres 18.6\]
2. Google Cloud SQL \[db-c4a-highmem-2, us-west1, 118GB Hyperdisk Balanced, Postgres 18.6\]
3. PlanetScale Postgres \[r8gd.large, AWS us-west-2, 118GB local SSD, Postgres 18.6\]
4. Amazon RDS \[db.r8g.large, us-west-2, 118GB gp3, Postgres 18.6\]

ClickHouse Managed Postgres 与 PlanetScale 都使用本地挂载的 SSD，因此配置了同步 HA（2 个 standby），以匹配其余几家的持久性保证。

对每家服务商，我们打开 n 条并发连接跑同一条查询，n 从 7 到 23。每个 n 值重复 10 次，两次之间冷却 60 秒，并全程采样每条连接的内存用量。每条连接设置 120 秒的 `statement_timeout`：单条查询正常情况下 5 秒内完成，所以超过两分钟即计为失败。任何返回错误或被终止的连接也记为失败。如果一次运行中所有已连接客户端同时丢失会话，则归类为**完全中断**。测试驱动是单台 Amazon EC2 实例，与所有集群处于同一 region。

## 结果 {#results}

这里有三类失败：查询失败、会话失败、集群失败。Postgres 能做的一件好事是：分配器发现失败、调用方检查——记一条 SQLSTATE `53200`（`out_of_memory`）的日志，失败的事务回滚，连接保持打开，连接池保留那个槽位，该连接上的下一条查询正常工作。其他 backend 与集群上任何其他客户端甚至不会察觉。**在测试的四家里，只有 ClickHouse Managed Postgres 做到了这一点。** 我们在内核层关闭了内存 overcommit，并给已提交内存设了上限。当某个 backend 申请超过整体上限时，分配就失败，Postgres 捕获它并返回 SQL ERROR，而不是崩溃。

![](https://clickhouse.com/uploads/postgres_bad_query_sep2026_query_completion_11a712665e.png)

当没有任何东西能及时接住内存压力时，Linux OOM killer 就会启动，挑一个 backend 直接 `SIGKILL`。Postgres 把这种非正常退出视为共享内存可能已损坏，于是重启整个集群进入崩溃恢复——在繁忙系统上这意味着数分钟不可用。RDS 表现出这种模式：从 19 条连接开始进入崩溃恢复，此时工作负载需要的内存远超集群所拥有；不过在崩溃前，总有少数连接能跑完它们的查询。在这个点之前，RDS 自己不拦截任何查询，但在 15 和 17 条连接时，有些查询超过了 120 秒的 `statement_timeout` 并报错。这是重内存压力下发生抖动（thrashing）的迹象，但我们无法确认这个推断。

Cloud SQL 和 PlanetScale 走了另一条路：运行 supervisor 监视内存压力，在 OOM killer 启动之前就杀掉查询。客户端看到的是 `FATAL: terminating connection due to administrator command`——这比 ERROR 更不礼貌，因为连接本身毫无解释地死了，但 postmaster 还活着，集群仍在服务请求。这不是完美方案。在 11 条以上连接时，PlanetScale 的大多数运行都以崩溃收场。Cloud SQL 在重负载下应对更好，但在中等负载下更不稳定。Cloud SQL 有时还需要数分钟才恢复，导致后续某些运行根本起不来就提前报错。

![](https://clickhouse.com/uploads/postgres_bad_query_sep2026_platform_survival_6a3fe01a9b.png)

这两张热力图对每个对应的表格单元讲述的是不同的故事。第一张显示的是完成查询的**单条查询**比例；第二张显示的是**集群本身**保持存活的运行比例。**在 23 条连接时，ClickHouse Managed Postgres 的查询完成率是 32%，但集群存活率是 100%**：内存封顶让约 70% 的查询以 ERROR 结束，但集群全程保持健康。RDS 在 23 条连接时查询完成率 7%、集群存活率 0%：每次运行 postmaster 都崩溃，只有少数幸运的连接在主机放弃之前刚好跑完查询。

在这个基准里，ClickHouse Managed Postgres 在每一个被测连接数下都让集群保持运行，靠的是在主机被榨干之前拦下失控查询。它的配置带有取舍：Postgres backend 无法像在那些允许工作负载更贴近边界的服务商上那样消耗那么多主机 RAM。下一张热力图直接展示了这个取舍。ClickHouse Managed Postgres 的内存分配在主机 RAM 的 57% 处达到平台期，在这批 16 GiB 实例上约 9 GiB。Cloud SQL 与 PlanetScale 执行类似的内存封顶，而 RDS 允许 backend 内存攀升到高得多的位置才失败。

![](https://clickhouse.com/uploads/postgres_bad_query_sep2026_memory_6913120aa2.png)

这看起来像是在浪费内存，但众所周知 Postgres 的性能**极度**依赖缓存——既包括 Postgres 的 `shared_buffers`，也包括操作系统 page cache。ClickHouse Managed Postgres 为这两种缓存都划出了专门内存：默认把 4 GB（25%）完整分配给 Postgres `shared_buffers`，再为 Linux 内核开销（其中包含 page cache）留一小块余量。

ClickHouse Managed Postgres 确实比 RDS 更严格地限制重内存工作负载，而 RDS 采取更放任的态度。这就是为什么在中等负载下 RDS 完成的查询比 ClickHouse Managed Postgres 更多：我们的上限从 9 条连接起就开始拒绝查询——那时工作负载刚好触到上限——而 RDS 会一直接受，直到主机撑不住。但 RDS 这种做法付出的代价不止是崩溃：在没有针对失控内存消耗的保护时，backend 可能与缓存争抢，把所有东西都拖慢。

> 💡 **译注**：为什么「拒绝查询」在这里比「多加内存」更划算？关键在于 Postgres 是多进程共享内存架构：一个 backend 被 OOM killer `SIGKILL` 之后，postmaster 无法确认共享内存段是否被写坏，只能保守地让**全部** backend 退出并重放 WAL。也就是说，单点失控的放大倍数是整个实例。反过来，主动封顶把「一条查询失败」限制在它自己的事务边界内——连接不断、连接池槽位不丢、其他客户端无感。代价是那 43% 被预留的内存（用于 `shared_buffers` 与 page cache）在极端负载下确实空着，但因为 Postgres 的性能对缓存命中率极度敏感，这部分「空着」实际上是在为常态下的吞吐买单。换句话说，你在用**峰值时段的可用内存**换**任何时段的可用性**。

## 结论 {#conclusion}

我们更低的内存天花板是一个**为了可用性而做的有意取舍**，哪种做法更好取决于你希望服务优化什么。当工作负载完全可控、并且你能接受一个坏计划或病态查询可能搞挂实例时，让 backend 吃掉几乎所有可用 RAM 可能是有用的。而强制执行更低的天花板最坏情况下会留下一些内存未用，但它让系统以**单条查询**为单位失败，而不是以整个数据库为单位失败。**面对失控的执行器内存，我们宁愿返回一个干净的查询失败，也不愿让 postmaster 消失、逼所有客户端走一遍崩溃恢复。**

我们正在投入让 Postgres 以及每台 VM 上配套组件的内存画像更稳定，希望未来能把更多内存交给用户查询。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你自己的数据上表现如何？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2398-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2398)

---

## 总结

- **`work_mem` 不是查询级上限，而是「每个占内存节点 × 每个进程」的上限**。心算方法：列出计划里所有带 `Memory Usage` 的节点，乘以并行进程数（`Workers Launched + 1`），哈希类节点再乘 `hash_mem_multiplier`。
- **并行 worker 是隐形的内存倍数器**。数据量跨过 `min_parallel_table_scan_size` 之后，同样一条查询会突然变成 3 倍内存占用，而且这个变化发生在数据增长时，不是发生在你改配置时。
- **有一类结构不会落盘，也不该落盘**。递归 CTE 的 `UNION` 去重表需要在整个生命周期内做成员判断，落盘等于每次检查都读磁盘；这类「用途决定可否落盘」的判断，比单纯的旋钮调优重要得多。
- **失败粒度是可以设计的**。查询失败（ERROR + 事务回滚）< 会话失败（FATAL 断连）< 集群失败（crash recovery）。同一份内存压力下，三家服务商落在三个不同层级，区别在于有没有人在 OOM killer 之前介入。
- **吞吐与可用性不是同一根轴**。RDS 在中等负载下完成更多查询，是因为它把内存上限推得更靠边；代价是越过边界后没有任何缓冲。选型时该问的是「我更要峰值吞吐还是峰值在线」。
- **适合把数据库交给 agent 的时代**：当查询由程序自动生成、「意外超限」变成常态而非例外时，一个能干净拒绝的内存封顶比多留几 GB 更有价值。
