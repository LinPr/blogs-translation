# 流式二级索引：增量、按需的索引求值

> 原文标题：Streaming secondary indices: incremental, demand-driven index evaluation
> 原文链接：https://clickhouse.com/blog/streaming-secondary-indices
> 发布日期：2026-01-09

---

## 核心要点

- ClickHouse 25.9 起，二级索引（minmax、set、bloom filter、vector、text）不再于查询执行前被**完整扫一遍**，而是与表数据的读取**交错进行**，由 setting `use_skip_indexes_on_data_read` 控制。
- 旧行为的两笔固定开销：**启动延迟**（索引分析结束前查询一行都读不到）、以及 **LIMIT 查询的浪费**（结果只要 1 行，索引也要全扫完，还可能多选出一批 granule）。
- 新机制下，ClickHouse 在读取某个 granule 之前才去查它对应的二级索引项，索引说能跳过就**根本不读**；索引与数据读取是两个并发的流，凑够结果立刻双停。
- 官方演示数据集：**11 亿行**、`granularity 1` 的 Bloom filter 索引占 **2.21 GiB**；同一条 `LIMIT 1` 查询在 `max_threads = 1` 下从 **10.173 秒**降到 **2.471 秒**（>4 倍），峰值内存从 **8.90 MiB** 降到 **4.48 MiB**。
- 收益最大的是**大表上的提前退出查询（early-exit）**：当索引本身比查询真正要读的数据还大时，扫索引才是瓶颈，前置全扫的代价与结果规模完全脱钩。

## 导读

这条 changelog 级别的短文回答一个具体问题：为什么 ClickHouse 25.9 之前的 `LIMIT 1` 查询会慢到十几秒？答案是二级索引被当成一次性前置任务——查询还没开始，索引已经从头扫到尾。25.9 把索引求值改成增量、按需的：读哪个 granule 就查哪个索引项，凑够结果立即收手。文中给了一个可复现的 11 亿行实验，两个 setting 之差换来 4 倍速度和一半内存。读完你会知道这个行为由哪个参数控制，以及它为什么对超大表上的短路查询特别有效。

---

> **TL;DR**
>
> ClickHouse 过去会在查询执行前完整扫描二级索引。流式二级索引让索引求值变成增量、按需的，消除了不必要的前置工作，改善了延迟与内存占用。

## 过去：串行的索引扫描

在 ClickHouse 25.9 之前，**二级索引**（例如 minmax、set、bloom filter、vector、text）是在读取底层表数据**之前**求值的。

索引条目会被**提前**扫描一遍，用来决定哪些 [granule](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes#data-is-organized-into-granules-for-parallel-data-processing)（ClickHouse 中最小的并行处理单元，通常每个覆盖 8,192 行）可能包含符合查询 WHERE 过滤条件的行。

下面的动画演示了这一过程：

![Blog-release-25.9-animation-01.gif](https://clickhouse.com/uploads/Blog_release_25_9_animation_01_5495b32bde.gif)

① **索引扫描与 granule 选取** —— ClickHouse 逐个检查索引条目，判断要读哪些 granule。只有命中的 granule 被选中，其余跳过。

② **查询执行** —— 被选中的 granule 被[流式](https://clickhouse.com/docs/optimize/query-parallelism)送进查询引擎，处理成最终结果。

这种前置的索引求值有几个缺点：

* **启动延迟：** 索引分析发生在真正的查询执行开始之前。

* **索引扫描开销大：** 某些情况下（例如在超大表上用高选择性的 WHERE 过滤），扫索引的成本可能比扫描并处理被选中的数据本身还高。

* **对 LIMIT 不友好：** 即使查询因为 LIMIT 提前结束，ClickHouse 仍然要把整个索引先扫完（而且可能选出比实际需要更多的数据）。

## 流式二级索引是怎么工作的

ClickHouse 25.9 通过把数据读取与索引检查交错执行来消除这些缺点，如下图所示：

![Blog-release-25.9-animation-02.gif](https://clickhouse.com/uploads/Blog_release_25_9_animation_02_1e370aca28.gif)

① **索引扫描、granule 选取**与 ② **查询执行（并发）** —— 当 ClickHouse 即将读取某个表数据 granule 时（例如它已被[主索引分析](https://clickhouse.com/docs/primary-indexes)选中），它会先检查该 granule 对应的二级索引项（如果存在）。如果二级索引表明这个 granule 可以跳过，那它**永远不会被读**；否则这个 granule 被读出并交给查询引擎处理，同时索引扫描继续走向后面的 granule。

这种增量的双流过程——一边读表 granule，一边查它们对应的二级索引项——就是我们把该特性叫做**流式二级索引**（由 setting [`use_skip_indexes_on_data_read`](https://clickhouse.com/docs/operations/settings/settings#use_skip_indexes_on_data_read) 控制）的原因。

*（注：为简化起见，动画展示的是单线程查询引擎，但实际上多个线程会并发处理大量 granule。）*

**这种并发执行消除了启动延迟，也避免了白做功。** 例如对那些因 LIMIT 提前结束的查询，ClickHouse 一旦结果凑齐就同时停止索引检查和 granule 读取。

{{< figure src="/images/posts/clickhouse/blog-0849-streaming-secondary-indices/01-flow.svg" caption="两种索引求值顺序：左侧是 25.9 之前「先扫完整个索引再开始执行」，右侧是 25.9 起「读一个 granule 先查一个索引项，凑够 LIMIT 就双停」。">}}

## 演示：流式二级索引带来的更快结果

在版本发布网络研讨会上，Alexey [演示](https://www.youtube.com/live/LCHEPNXo8kQ?si=uyYeTXZpDioXHbHN&t=1081)了在超大规模 ClickHouse 表上使用*流式二级索引*的效果——这些表存着由 pull request 和 commit 触发的测试运行产生的数万亿条日志记录。在这类数据集上，单单某几个二级索引压缩后就超过 **6 TB**。

由于复现这个规模并不现实，我们用一个可以自己跑起来的简化人造例子。

实验跑在 AWS EC2 `m6i.8xlarge` 实例上（32 vCPU，128 GiB 内存）。

首先，我们建了一张带 String 列的表，并在该列上加了 Bloom filter 索引：

```sql
CREATE TABLE test (
  s String,
  index s_idx s type bloom_filter(0.0001) granularity 1
)
ENGINE = MergeTree
ORDER BY ()
SETTINGS index_granularity = 1024;
```

接着插入十亿行：

```sql
INSERT INTO test
SELECT if(number % 1024 == 0, 'needle', randomPrintableASCII(64))
FROM numbers_mt(1_000_000_000);
```

我们可以确认 Bloom filter 索引现在的大小超过 2 GiB：

```sql
SELECT
  name,
  type_full,
  formatReadableSize(data_uncompressed_bytes) AS size
FROM system.data_skipping_indices
WHERE database = 'default' AND table = 'test';
```

```text
   ┌─name──┬─type_full────────────┬─size─────┐
1. │ s_idx │ bloom_filter(0.0001) │ 2.21 GiB │
   └───────┴──────────────────────┴──────────┘
```

为了让对比公平，下面两次测试查询运行之前我们都清空了操作系统页缓存：

```bash
echo 3 | sudo tee /proc/sys/vm/drop_caches >/dev/null
```

**不使用流式索引**（`use_skip_indexes_on_data_read = 0`）时，用 `LIMIT 1` 找一行花了约 10 秒。

*注意我们设置了 `max_threads = 1`，并关闭了[查询条件缓存](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache)，以便隔离并突出二级索引处理这一项的影响。*

```sql
SELECT * FROM test WHERE s = 'needle' LIMIT 1
SETTINGS
  max_threads = 1,
  use_query_condition_cache = 0,  use_skip_indexes_on_data_read = 0;
```

```text
   ┌─s──────┐
1. │ needle │
   └────────┘

1 row in set. Elapsed: 10.173 sec. Processed 29.70 thousand rows, 2.14 MB (2.92 thousand rows/s., 210.00 KB/s.)
Peak memory usage: 8.90 MiB.
```

**使用流式索引**（`use_skip_indexes_on_data_read = 1`）时，同样的查询约 2.4 秒返回——快了 4 倍以上，用的内存还更少。

```sql
SELECT * FROM test WHERE s = 'needle' LIMIT 1
SETTINGS
  max_threads = 1,
  use_query_condition_cache = 0,  use_skip_indexes_on_data_read = 1;
```

```text
   ┌─s──────┐
1. │ needle │
   └────────┘

1 row in set. Elapsed: 2.471 sec. Processed 29.70 thousand rows, 2.14 MB (12.02 thousand rows/s., 864.57 KB/s.)
Peak memory usage: 4.48 MiB.
```

> 💡 **译注**：演示里那两个 `granularity` / `index_granularity` 参数是这道题的关键，也是理解「为什么扫索引会很贵」的入口。`index_granularity = 1024` 把 11 亿行切成约 95 万个 granule；索引声明写成 `granularity 1` 意味着**每个 granule 一个索引条目**，于是 Bloom filter 要为 95 万个 granule 各存一份位图——按 1024 个不同取值的 `bloom_filter(0.0001)` 估算，单条约 2.4 KB，合起来就是那 2.21 GiB。换句话说，这个例子里索引体积是整张表数据的量级，扫完索引本身就得读 2 GiB 磁盘；而 `LIMIT 1` 真正需要的可能只是最前面几个 granule。索引粒度越细、表越大，前置全扫索引的代价就越不成比例，这正是流式求值要解决的问题。

## 为什么实际会更快

回顾一下，观察到的加速来自两个机制（① 和 ②）：

* **不使用流式索引**：查询处理还没开始，ClickHouse 必须完整扫描并处理索引，才能确定所有命中的 granule。

* **使用流式索引**：
  ① ClickHouse 并发地扫描索引，同时在查询引擎里处理命中的 granule。
  ② 一旦找到第一条命中行（`LIMIT 1`），它立刻停止扫描后续索引条目和 granule，不再做无用功。

## 要点

通过把索引检查与数据读取从串行改为并发，ClickHouse 消除了启动延迟，并在 LIMIT 条件满足时立即停止，从而同时降低查询时间和内存占用。
这对大表上的提前退出查询尤其有用。

---

## 总结

- **改的是求值时序，不是索引结构。** Bloom filter、minmax、set、vector、text 这些索引类型本身没变，变的是「先全扫完再执行」还是「读到哪查到哪」。
- **开关是 `use_skip_indexes_on_data_read`。** 排障时先把 `max_threads` 和 `use_query_condition_cache` 固定住，否则并发和缓存会把索引处理的效果盖住——官方实验就是这么做的。
- **收益与「索引/数据比例」正相关。** 索引条目越多、表越大、过滤越选择性，前置全扫的浪费就越明显；小表上很难看出差别。
- **对 `LIMIT`、`EXISTS`、带强过滤条件的点查最有用。** 这类查询本来只需要最前面一小段数据，旧行为却要为它们扫完整份索引。
- **易踩的坑：** 别把这次优化当成「索引不重要了」——`granularity` 依然决定每个 granule 的定位精度，粒度太粗会让索引漏掉可跳过的 granule，那是另一个方向的损失。
