# 宣布 On-Demand Compute：为最吃算力的负载提供即时算力

> 原文标题：Announcing On-Demand Compute: Instant compute for your most intensive workloads
> 原文链接：https://clickhouse.com/blog/on-demand-compute
> 发布日期：2026-09-10
> 原文作者：Melvyn Peignon

---

## 核心要点

- **ClickHouse On-Demand Compute** 进入 private preview：查询可以在自有集群之外、从共享的 ClickHouse worker 池里取算力，扩的是**查询**而不是整个 service。
- 用法只是加三个 `SETTINGS`：`make_distributed_plan = 1`、`distributed_plan_workers_num = 3`、`enable_parallel_replicas = 0`。
- worker 的最小租约是 **60 秒**，查询跑得久会自动续租；租约未到期时新查询**立即复用**，没有冷启动也没有发现延迟。
- 并发查询**共享**同一批 worker，池子按最大的那次请求扩张，而不是把各查询的请求相加。
- 实测（TPC-H SF10，25 并发 / 15 worker）与 5 节点 stateful 集群性能相当，但算力少用 **50%**。
- 目前支持 SharedMergeTree、Iceberg、Delta；偏向复杂 `JOIN`、`GROUP BY`、`ORDER BY`，纯简单读取的短查询在 stateful 集群上反而更好。

## 导读

ClickHouse Cloud 早就做了存算分离和自动扩缩容，但基于指标的自动扩缩容是**反应式**的：它得先观察到负载上来，才开始加机器。对那种「提交之前就知道很重」的查询，等待毫无必要。On-Demand Compute 把扩缩容的对象从 service 换成单条查询——从平台托管的共享池里租 worker，主 service 的规模不变。这篇文章讲了它的动机、三个 `SETTINGS` 的用法、租约与复用机制，以及一组跟自动扩缩容集群对打的 benchmark 结果。读完你能判断自己的负载适不适合用它，以及哪类查询会因此变快、哪类不会。

---

今天的发布有点让人兴奋：**ClickHouse On-Demand Compute** 开始 private preview。这是 ClickHouse Cloud 的一项新基础设施能力，让你的 service 可以在自有集群计算资源之外，于一个共享的 ClickHouse worker 池上执行查询。

你有没有过这样的念头：跑一条吃算力的临时查询，但不想打扰生产负载；想加算力，但不想等自动扩缩容触发；或者想像用 Athena 那样查询数据湖？有了 On-Demand Compute，你现在只要告诉查询要用几个 ClickHouse worker，剩下的交给 ClickHouse Cloud。

**但这还不是全部。On-Demand Compute 背后还有 ClickHouse 的两项重要能力：**

- 一个新的分布式查询执行框架，基于 ClickHouse 的多阶段查询执行（multistage query execution），让复杂查询可以跨多个节点运行。
- 一个新的基于成本的优化器（cost-based optimizer，CBO），它会评估不同的执行计划，挑出更高效的方式来跑你的查询。

你可以[登记 private preview 等待列表](https://clickhouse.com/cloud/on-demand-compute-waitlist)。

## 为什么要做这个？
构建 ClickHouse Cloud 时，我们的主要目标之一，是让用户在成本高效、可扩展的存储之上获得 ClickHouse 的能力。[SharedMergeTree](https://clickhouse.com/docs/products/cloud/features/infrastructure/shared-merge-tree) 给了我们原生的存算分离，让 service 可以独立地扩缩计算与存储。

之后我们加入了[自动扩缩容](https://clickhouse.com/docs/products/cloud/features/autoscaling/overview)，让计算能随需求增减。但基于指标的自动扩缩容是反应式的：service 必须先观察到需求上来，才会扩。对大多数负载来说，这正是你想要的。可要是你**事先就知道**某条查询需要更多资源呢？既然可以一开始就申请算力，为什么要等自动扩缩容？

说起来容易做起来难。额外的算力通常需要先被开通、上线，查询才能用上。于是你只有三个都不完美的选项：为峰值过度预留、等自动扩缩容、或者让重查询跟关键负载抢资源。

这就是我们做 ClickHouse On-Demand Compute 的动机。不去扩整个 service，而是扩查询本身。一条符合条件的查询可以从 ClickHouse 托管的池子里申请额外 worker，减轻主 service 上的资源竞争，又不必永久性地把它做大。

这让 On-Demand Compute 适用于以下几种负载形态：

- **临时查询（Ad hoc queries）。** 在额外 worker 上跑探索性或一次性的查询。
- **负载卸载（Workload offloading）。** 把选定的读负载挪到额外 worker 上，减少与关键负载的竞争。
- **数据湖负载（Data lake workloads）。** 在额外 worker 上对受支持的 Apache Iceberg 与 Delta Lake 数据跑符合条件的查询。

## 它是怎么工作的？
使用 On-Demand Compute 简单到只需给查询加几个设置：

```sql
SELECT
    l_returnflag,
    l_linestatus,
    sum(l_quantity) AS sum_qty,
    avg(l_extendedprice) AS avg_price
FROM lineitem
GROUP BY l_returnflag, l_linestatus
SETTINGS
    make_distributed_plan = 1,
    distributed_plan_workers_num = 3,
    enable_parallel_replicas = 0;
```

On-Demand Compute 支持：

- SharedMergeTree
- Iceberg
- Delta

> 💡 **译注**：`distributed_plan_workers_num` 之所以能「想用几个就写几个」，前提是查询的执行计划本身可以被切碎分派。`make_distributed_plan = 1` 走的是 multistage query execution：把一条查询拆成若干 stage，stage 之间靠交换数据串联，于是同一个计划既可以跑在单节点，也可以摊到 N 个 worker 上；而 `enable_parallel_replicas = 0` 是在关掉原本那条「单节点内并行副本」的加速路径，避免两套并行机制重复切分同一份工作。换句话说，这三个参数一起用，才是把扩展单位从节点换成查询的完整开关。

## worker 与租约
上面那条查询运行时，On-Demand Compute 会从池子里申请三个 worker。每个 worker 的最短租约是 60 秒，如果查询跑得更久，租约会自动续期。

![on-demand-compute-workers-leased.png](https://clickhouse.com/uploads/on_demand_compute_workers_leased_a131c69e71.png)

查询完成后，worker 仍处于租用状态，但空闲。

![on-demand-compute-workers-inactive.png](https://clickhouse.com/uploads/on_demand_compute_workers_inactive_c6048b4af9.png)

有意思的地方就在这里：如果你在租约仍然有效时发来新查询，这些 worker 会被**立即复用**，**没有冷启动，也没有发现延迟**。租约到期时，worker 被释放回池并终止。这让 ClickHouse 更快，因为下一条查询可以马上开始，而不必等新 worker 上线。

![on-demand-compute-workers-reused.png](https://clickhouse.com/uploads/on_demand_compute_workers_reused_d95761d17b.png)

有一个重要的行为要记住：并发查询会**共享** worker，而不是各自拿一套。举例来说，如果两条并发查询都请求三个 worker，它们会共用同样的三个。如果第三条并发查询请求五个 worker，它会用那三个再加上另外两个。也就是说，池子会按最大的那次请求扩张，而不是把每个查询的请求加总。

### worker 池不够用怎么办？
在 private preview 期间，我们还在调优池子的自动扩缩容，所以偶尔你会申请到超过池子能提供的 worker。如果发生这种情况，查询仍会用它当前能拿到的 worker 跑完。比如你请求五个 worker 但只有三个可用，查询就在那三个上跑。

## On-Demand Compute 实战
### 环境准备
我们来看看怎么用 On-Demand Compute 支撑你的负载。

在这个场景里，我们用 SharedMergeTree 作为存储，数据集是 TPC-H SF10。

我们用两个集群，配置如下：

On-Demand Compute 集群：

- 1 个节点
- 静态规格 32 GB / 8 CPU
- 最多可用 15 个 worker（32 GB / 8 CPU）

自动扩缩容集群：

- 5 个节点
- 节点最小规格 32 GB / 8 CPU
- 节点最大规格 64 GB / 16 CPU

实验相当简单：我们在两个集群上分别以不同并发度多次跑这个 benchmark。对 On-Demand Compute 集群，我们随查询并发升高而增加 worker 数量：

| 轮次 | 查询并发（两个集群相同） | On-Demand Compute worker 数 |
| :-------- | :-------------------------------- | :------------------------ |
| 1         | 1                                 | 5                         |
| 2         | 3                                 | 5                         |
| 3         | 5                                 | 10                        |
| 4         | 10                                | 10                        |
| 5         | 20                                | 10                        |
| 6         | 25                                | 15                        |

这测试的是 ClickHouse 使用超出预期算力的能力。

### 结果
### CPU 使用率
先看两个集群的 CPU 使用率。下面第一张图比较 On-Demand Compute 与 stateful 自动扩缩容集群的 CPU 用量。在并发度为 1 和 3 时，两者消耗的 CPU 大致相同。

在第二轮接近结束时，自动扩缩容集群开始扩容。它采用「先建后拆（make-before-break）」的方式，先把新容量上线再移除旧容量。这解释了使用率在稳定到约 80 个 CPU 核之前的那段陡增。

与自动扩缩容集群相比，On-Demand Compute（黄色）呈现不同的行为。那些下凹是因为 ClickHouse worker 是在租约期内被占用的。当租约在两次运行之间的停顿期到期，这些 worker 会被释放，负载空闲时 CPU 使用率随之下降。这意味着你在查询需要时才用算力（按需！），而不是在两次突发之间一直维持着额外容量。

自动扩缩容也需要时间。benchmark 结束几个小时后，自动扩缩容器仍在建议 80 个 CPU 核，尽管突发早已结束。集群扩起来很快，但把那份额外容量留住的时间更长。

![on-demand-compute-cpu-usage.png](https://clickhouse.com/uploads/on_demand_compute_cpu_usage_bdf5fe843b.png)

### 查询性能
第二张图比较 benchmark 性能。对这个特定负载，On-Demand Compute 更快。

![on-demand-compute-query-performance.png](https://clickhouse.com/uploads/on_demand_compute_query_performance_347c5795bd.png)

新的分布式查询计划与基于成本的优化器（CBO）解释了大部分差异。这两者在 stateful 集群上都还没启用。它们共同挑出更高效的计划，并把工作分摊到可用的 worker 上。

随着并发提高，新分布式查询执行框架的性能优势收窄。在 25 并发、15 个 worker 的情况下，它的性能与 stateful 集群的单节点执行相当，但算力少了 50%。

同样重要的是，这些结果会随 benchmark 不同而变化。通常，复杂的 `JOIN`、`GROUP BY` 和 `ORDER BY` 查询用新的分布式计划表现更好，而那些主要做简单读取和分析的短查询，在 stateful 集群上很可能表现更好。

## 下一步是什么？
这是 On-Demand Compute 的第一个版本。我们知道这个特性的第一版范围有限，但我们希望尽快把它交到你手上，让你可以试验、开始基于它构建，并就我们该改进什么、该优先做什么给出反馈！

现在就登记 private preview，我们会在 2026 年 9 月 24 日的网络研讨会之后开始逐步推出该特性：在[这里](https://clickhouse.com/company/events/202609-AMER-Webinar-On-Demand-Compute?utm_medium=event&utm_source=qr-code&utm_campaign=202606-AMER-Open-House-Road-Show-NYC)登记。想进一步了解这个特性，请查阅文档：[On-Demand Compute 文档](https://clickhouse.com/docs/products/cloud/features/infrastructure/on-demand-compute)。

## 总结

- **扩的对象变了。** 自动扩缩容是反应式的、以 service 为单位；On-Demand Compute 是主动式的、以查询为单位。知道查询很重，就不要等指标告诉平台。
- **三个参数即全部接口。** `make_distributed_plan = 1` 打开多阶段分布式计划，`distributed_plan_workers_num` 指定 worker 数，`enable_parallel_replicas = 0` 关掉旧的并行副本路径——三者配合才完整。
- **租约机制决定了成本曲线的形状。** 60 秒最短租约 + 到期释放，使得突发之间有凹谷，空闲时不花钱；这也是它比自动扩缩容在事后更快回落的原因（后者几小时后仍在建议 80 核）。
- **共享而非隔离是必须知道的行为。** 并发查询共用同一批 worker，池子按最大请求扩张。别指望「两条查询各要 3 个」能得到 6 个独立 worker。
- **不是万能的加速器。** 复杂 `JOIN` / `GROUP BY` / `ORDER BY` 受益明显，纯简单读取的短查询在 stateful 集群上更合适；并发很高时优势也会收窄。
- **preview 阶段要有降级预期。** 池子不够时会用当前能拿到的 worker 跑完，而不是报错——这保持了可用性，但也意味着资源不保证。
