# 在 NVIDIA Vera CPU 上跑 ClickHouse：你常用的数据库扛得住吗？

> 原文标题：Running ClickHouse on NVIDIA Vera CPU: Is your favorite database up to the challenge?
> 原文链接：https://clickhouse.com/blog/clickhouse-performance-on-nvidia-vera
> 发布日期：2026-10-21

---

## 核心要点

- NVIDIA 提供了一台 **Vera CPU** 平台的早期访问服务器，ClickHouse 用官网的标准二进制、**不做任何针对性优化**直接跑 ClickBench，结果以很大优势登顶 ClickBench 硬件排行榜。
- Vera 单路 88 个全 Arm-v9.2 兼容的 NVIDIA Olympus 核，双路系统共 **176 核 / 352 硬件线程**；每核 96/64 kB L1 数据/指令缓存、2 MB L2，共享 **164 MB L3**；内存带宽 1.0–1.2 TB/s。
- 第一个微基准（`LIKE '%ab%'` 子串过滤，1 TB / 625 亿行）在 **64 线程处撞墙**：从 16 线程的 3.25 秒只降到 1.11 秒，吞吐停在 **813–901 GB/s**，正好是 Vera 的物理内存带宽——说明查询变成了内存带宽受限。
- 换成 CPU 密集的正则 `match(s, '[0-9][a-z][A-Z]')` 后，扩展近乎完美：1 线程 1209.7 秒 → 176 物理核 7.4 秒（**163.47 倍**，效率 92.88%）；超过 176 核后 SMT 线程只能再挤出 10–30%。
- 聚合微基准（255 个分组 + `sipHash64`）和 JOIN 微基准（事实表 JOIN 62.5 万行维表）同样在 176 核前保持 **~99–102% 效率**，之后因 SMT 下降。
- 关闭自动向量化后同一条过滤查询从 0.42 秒变成 1.48 秒（**3.5 倍**），证明 Vera 的 128-bit NEON 让 ClickHouse 一次比较 4 个 32-bit 整数；更强的 6×128-bit SVE2 支持正在[PR #122860](https://github.com/ClickHouse/ClickHouse/pull/122860) 中与社区一起推进。

## 导读

这篇文章回答一个很具体的问题：当硬件厂商把核数、缓存、内存带宽同时翻倍时，数据库能不能跟着线性变快？作者 Robert Schulze 用一个刻意做得极简的实验来回答——数据全放 `Memory` 引擎以排除磁盘 I/O，然后用三个微基准（WHERE 过滤、GROUP BY 聚合、JOIN）分别测多线程和 SIMD 两条并行路径。结论分两层：在物理核范围内 ClickHouse 几乎线性扩展，说明软件没浪费硬件；一旦越过 176 个物理核或撞上内存带宽，曲线就压平，而这两条天花板都是硬件而非引擎造成的。读完你会知道该用什么指标判断"是不是内存带宽受限"，以及为什么 SMT 对计算密集型查询只能补 10–30%。

---

ClickHouse 的工程师对性能有执念。每个版本我们都在找新办法，让 ClickHouse 在底层硬件上跑得更快、扩得更好。当 NVIDIA 最近给我们一台即将推出的 Vera CPU 平台的早期访问服务器时，我们做了理所当然的事：在上面跑 ClickBench——我们那个流行的分析基准。用的是官网上的标准 ClickHouse 二进制，没有为 NVIDIA Vera 做任何优化或定制。[结果自己会说话](https://x.com/ClickHouseDB/status/2095640541858078755)：

![](https://clickhouse.com/uploads/vera_oct2026_clickbench_tweet_2f8f39ce6f.png)

NVIDIA Vera 一上来就以很大优势登顶 ClickBench 硬件排行榜。

任何数据库工程师都会承认，Vera 是一个真正令人印象深刻的平台。它有 88 个完全兼容 Arm-v9.2 的 NVIDIA Olympus 核。在双路系统里，借助 NVIDIA Spatial Multithreading，总共是 176 核、352 个硬件线程。每个核可以访问 96/64 kB 的 L1 数据/指令缓存、2 MB L2 缓存，以及 164 MB 共享 L3 缓存。最大内存带宽在 1.0 TB/s 到 1.2 TB/s 之间，取决于系统里 DRAM 的容量。

你可能会说：更多 CPU 核、更多缓存、更高内存带宽，任何基准自然都会跑得更快。这话有一定道理，但真正的挑战在于让数据库性能随机器资源**线性**扩展。说白了：如果一台机器的能力翻倍——核数翻倍、缓存翻倍、内存带宽翻倍等等——你会期望查询变快一倍，而不只是快一个不到两倍的系数。数据在磁盘上如何组织、在内存里如何表示、如何处理——所有这些都影响数据库能否扩展。如果每一层都没有仔细的工程，数据库就无法利用 Vera 数量庞大的核与内存带宽，性能潜力可能被白白浪费。

更强的硬件有助于实时分析、数据仓库、可观测性和机器学习里那些新的数据密集、计算密集型场景。虽然传统上大部分查询来自仪表盘（如 Grafana、Superset）或 BI 工具（如 Tableau、Looker），我们越来越多地在 ClickHouse Cloud 上看到 agent 自主回答数据问题。从数据库角度看，agent 查询有三个特征：第一，它们比常规查询"即席"得多，比如形状复杂，而且查询之间形状变化很大。第二，它们到达的时间不可预测，而且常常成批出现。第三，大量 agent 查询通常并行运行，因为 agent 会派生子 agent，子 agent 又并行执行。

为了测 ClickHouse 在 Vera 上的可扩展性，我写了三个微基准，模拟大多数常规查询和基于 agent 的查询里常见的基础数据库操作。

1. 过滤求值（SQL `WHERE` 子句），
2. 聚合（SQL `GROUP BY` 子句），
3. JOIN（SQL `JOIN` 子句）。

合成数据集应完全存放在内存里，这样磁盘 I/O（对象存储或本地 SSD）就不会成为人为瓶颈。幸运的是，ClickHouse 正好提供了 [Memory 表引擎](https://clickhouse.com/docs/reference/engines/table-engines/special/memory)用于此目的。ClickHouse 的查询处理层与存储层完全解耦。假设存储带宽充足，这些基准结果可以映射到 [ClickHouse Cloud](https://clickhouse.com/cloud) 或 [ClickHouse 开源版](https://github.com/clickhouse/clickhouse)里的普通 [MergeTree](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/mergetree) 表上。

### 建表

测试表只有一列，包含 625 亿个随机字符串，每个字符串长度在 5 到 10 个 ASCII 字符之间。表大小正好 1 TB。字符串以未压缩形式存储（Memory 引擎里压缩是可选项）。

```
CREATE TABLE default.strings
(
    `s` String
)
ENGINE = Memory;

INSERT INTO strings SELECT randomPrintableASCII(5 + (rand() % 6))
FROM numbers_mt(62500000000);
```

## 微基准 1：过滤求值 {#microbenchmark_1_filter_evaluation}

我跑的第一个微基准是一条简单的 LIKE 查询：

```
SELECT count()
FROM strings
WHERE s LIKE '%ab%';  -- how many strings contain sub-string ‘ab’
```

我用不同的线程数（设置 [max_threads](https://clickhouse.com/docs/reference/settings/session-settings/max-threads#max_threads)）测量查询耗时：

| max_threads | 耗时      | 加速比  | 效率       |
| ----------- | --------- | ------- | ---------- |
| 1           | 50.44 秒  | 1.00x   | 100.00%    |
| 4           | 13.19 秒  | 3.82x   | 95.60%     |
| 16          | 3.25 秒   | 15.52x  | 97.00%     |
| 64          | 1.23 秒   | 41.01x  | 64.08%     |
| 256         | 1.11 秒   | 45.44x  | 17.75%     |

"耗时"是查询的运行时间。"加速比"表示相对于 `max_threads = 1` 快了多少。"效率"是实测加速比与期望加速比的比值。例如用了 32 个线程时，期望加速比是 32x。加速比更低意味着效率低于 100%。

耗时随查询线程数成比例下降……直到 64 线程处撞上一道墙。把线程数继续加到 256 并不能带来显著的额外加速。这种行为通常意味着查询是 I/O 受限的——核处理数据的速度比内存总线从 DRAM 读出/写入的速度更快。我们可以快速验证：用总数据量（1 TB）除以查询执行时间。

| max_threads | 耗时      | 加速比  | 效率       | 吞吐        |
| ----------- | --------- | ------- | ---------- | ----------- |
| 1           | 50.44 秒  | 1.00x   | 100.00%    | 19.83 GB/s  |
| 4           | 13.19 秒  | 3.82x   | 95.60%     | 75.82 GB/s  |
| 16          | 3.25 秒   | 15.52x  | 97.00%     | 307.69 GB/s |
| 64          | 1.23 秒   | 41.01x  | 64.08%     | 813.01 GB/s |
| 256         | 1.11 秒   | 45.44x  | 17.75%     | 900.90 GB/s |

确实，当查询停止扩展时，内存 I/O 是 813 GB/s（64 核）、900 GB/s（256 核）。这个值与 Vera 系统的物理内存带宽大致相当。这说明查询是内存受限的——加更多核也不会让它更快。

为了确保在这个上限之外也能把 CPU 资源用满，我把查询改得更消耗 CPU：

```
SELECT count()
FROM strings
WHERE match(s, '[0-9][a-z][A-Z]'); -- how many strings match this regular expression?
```

前一条查询做的是简单的子串搜索，这条查询要对表里每个字符串求值一个昂贵的正则。结果如下：

| max_threads | 耗时    | 加速比  | 效率       |
| ----------- | ------- | ------- | ---------- |
| 1           | 1209.7  | 1.00    | 100.00%    |
| 2           | 598     | 2.02    | 101.15%    |
| 4           | 302.9   | 3.99    | 99.84%     |
| 8           | 150.9   | 8.02    | 100.21%    |
| 16          | 75.5    | 16.02   | 100.14%    |
| 32          | 37.8    | 32.00   | 100.01%    |
| 64          | 19.1    | 63.34   | 98.96%     |
| 128         | 9.8     | 123.44  | 96.44%     |
| 176         | 7.4     | 163.47  | 92.88%     |
| 256         | 5.6     | 216.02  | 84.38%     |
| 352         | 5.3     | 228.25  | 64.84%     |

现在执行时间几乎完美地随 CPU 核数扩展。嗯，几乎总是……从 176 核（Vera 机器里的物理核数）开始，效率逐渐下降。超过这个核数之后，更多的软件线程由逻辑硬件线程而不是物理硬件线程服务。逻辑硬件线程（或 SMT 线程）与其他逻辑硬件线程共享物理核。虽然逻辑硬件线程非常适合掩盖停顿——比如缓存未命中、分支预测失败或远程数据访问——但对过滤查询这种计算密集型负载，它只能带来中等帮助（大概 10–30% 加速）。这正是我们在这里观察到的。

查询处理的并行化方式很直观：ClickHouse 把表切成 352 个等大的虚拟块，然后并发地同时过滤。这在 [EXPLAIN PIPELINE](https://clickhouse.com/docs/reference/statements/explain#explain-pipeline) 输出里可以看到：

```
EXPLAIN PIPELINE
SELECT count()
FROM strings
WHERE match(s, '[0-9][a-z][A-Z]')
SETTINGS max_threads = 352;
```

```shell
┌─explain───────────────────────────┐
│ (Expression)                      │
│ ExpressionTransform               │
│   (Aggregating)                   │
│   Resize 352 → 1                  │
│     AggregatingTransform × 352    │
│       (Expression)                │
│       ExpressionTransform × 352   │
│         (Filter)                  │
│         FilterTransform × 352     │
│           (ReadFromMemoryStorage) │
└───────────────────────────────────┘
```

不细讲各个计划算子的含义，每个算子后面的 `x 352` 表示这 352 个虚拟表块是并行处理的。最后的 `Resize` 算子把 352 个局部结果汇总成最终结果。

## 微基准 2：聚合 {#microbenchmark_2_aggregation}

接下来我测一条聚合查询：

```
SELECT ascii(s) AS first_char, count(), sum(sipHash64(s))
FROM strings
GROUP BY first_char;
```

这条查询按首字符把字符串分组（即 255 个分组），同时返回分组大小和每个字符串 [(sip)hash](https://en.wikipedia.org/wiki/SipHash) 值的和。255 个分组是数据库工程师所说的"低基数"聚合。高基数聚合——比如上百万个分组——从数据库角度看是更大的挑战，但在实践中低基数聚合常见得多，比如按小时对数据集分组。为了避免再次陷入内存受限，哈希计算让查询故意更消耗 CPU。

下面是不同查询线程数的结果：

| max_threads | 耗时  | 加速比  | 效率       |
| ----------- | ----- | ------- | ---------- |
| 1           | 884.1 | 1.00    | 100.00%    |
| 2           | 437.6 | 2.02    | 101.02%    |
| 4           | 221.3 | 4.00    | 99.88%     |
| 8           | 110.6 | 7.99    | 99.92%     |
| 16          | 55.7  | 15.87   | 99.20%     |
| 32          | 27.4  | 32.27   | 100.83%    |
| 64          | 13.9  | 63.60   | 99.38%     |
| 128         | 7.2   | 122.79  | 95.93%     |
| 176         | 5.4   | 163.72  | 93.02%     |
| 256         | 4.9   | 180.43  | 70.48%     |
| 352         | 4.9   | 180.43  | 51.26%     |

耗时同样几乎完美地随核数扩展。Vera 的神经分支预测和精细的预取帮助 ClickHouse 高效地读写哈希表，并掩盖数据倾斜造成的访问延迟。和前一条查询一样，超过物理核之后效率开始下降，因为计算密集型查询只能有限地从 SMT 获益。

这是 EXPLAIN PIPELINE 的输出：

```
EXPLAIN PIPELINE
SELECT
    ascii(s) AS first_char,
    count(),
    sum(sipHash64(s))
FROM strings
GROUP BY first_char
SETTINGS max_threads = 352;
```

```shell
┌─explain─────────────────────────┐
│ (Expression)                    │
│ ExpressionTransform × 352       │
│   (Aggregating)                 │
│   Resize × 14 26 → 26           │
│     AggregatingTransform × 352  │
│       (Expression)              │
│       ExpressionTransform × 352 │
│         (ReadFromMemoryStorage) │
└─────────────────────────────────┘
```

这个计划最好从下往上读。`ExpressionTransform` 在 352 条并行流里为每一行计算 `ascii`（分组 key）和 `sipHash`（`sum` 的参数）。`AggregatingTransform` 随后为每条流创建哈希表，当最后一条流处理完成后，把它们合并成一个总的哈希表。这两个算子都完全并行化，充分利用了硬件资源。计划里还有两个算子：`Resize` 把合并后的哈希表再次拆分，把条目分散到下一个算子——即那些 `ExpressionTransform`——的输入上。这条查询里哈希表只有很少几个条目（256 个），但 ClickHouse 仍无条件地把 resize 算子插进查询计划，因为哈希表大小要到运行时才知道。`ExpressionTransform`（在流水线最末端）求值 SELECT 列表里的额外表达式。这条查询的 SELECT 列表直接引用了分组表达式和聚合结果——聚合之后没有额外计算，所以这个算子基本不做事。但假设它确实要做些工作，`ExpressionTransform` 同样会以最大并行度运行。

## 微基准 3：JOIN {#microbenchmark_3_joins}

第三个也是最后一个微基准，是与一张较小表做 JOIN。这代表事实表与维表 JOIN 这个常见场景。我从原表采样，建了一张 62.5 万行（原表的 0.001%）的维表：

```
CREATE TABLE strings_tiny
(
    s String
)
ENGINE = Memory;

INSERT INTO strings_tiny
SELECT s FROM strings
WHERE rand() % 99999 = 0
LIMIT 625000;
```

接下来跑一条简单的 JOIN 查询：

```
SELECT count()
FROM strings AS big JOIN strings_tiny AS small ON big.s = small.s;
```

结果如下：

| max_threads | 耗时   | 加速比  | 效率       |
| ----------- | ------ | ------- | ---------- |
| 1           | 1132.6 | 1.00    | 100.00%    |
| 2           | 554    | 2.04    | 102.22%    |
| 4           | 286.1  | 3.96    | 98.97%     |
| 8           | 138.7  | 8.17    | 102.07%    |
| 16          | 71.2   | 15.91   | 99.42%     |
| 32          | 35.9   | 31.55   | 98.59%     |
| 64          | 17.8   | 63.63   | 99.42%     |
| 128         | 9.3    | 121.78  | 95.14%     |
| 176         | 7.3    | 155.15  | 88.15%     |
| 256         | 6.1    | 185.67  | 72.53%     |
| 352         | 6.1    | 185.67  | 52.75%     |

耗时几乎与查询线程数成比例下降。换句话说，ClickHouse 扩展得完美。

这条查询的 EXPLAIN PIPELINE 相当复杂，这里就略过了。JOIN 使用了 ClickHouse 的 `parallel_hash` 连接算法（在[这里](https://clickhouse.com/blog/clickhouse-release-25-01#faster-parallel-hash-join)有描述），确保哈希表由所有查询线程并行构建。它还构建了一个[运行时过滤器](https://clickhouse.com/blog/clickhouse-release-25-10#bloom-filters-in-joins)来加速哈希表探测。实践中，JOIN 列通常是事实表主键的一部分（"外键 JOIN"）。这个实验里没有任何表有主键，但如果真有，它会解锁我们最近引入的[另一项性能优化](https://clickhouse.com/blog/clickhouse-release-26-07#the-right-side-of-a-join-can-now-prune-the-left)。

## 附加：SIMD 向量化 {#bonus_simd_vectorization}

上面三个微基准主要依靠多线程来加速查询处理。另一条正交的并行数据处理路径是 SIMD——单指令多数据。ClickHouse 充分利用硬件的 SIMD 能力，用[编译器自动向量化](https://en.wikipedia.org/wiki/Automatic_vectorization)或 [intrinsics](https://en.wikipedia.org/wiki/Intrinsic_function) 加速热点循环。在这些被频繁重复的代码段里，CPU 一次处理多个值，而不是逐个处理。

所以作为附加项，我在 Vera 机器上跑了下面这条简单的过滤查询，用来展示 SIMD 的好处。为了演示，我把多线程关掉了：

```
CREATE TABLE t (x UInt32) ENGINE = Memory;
INSERT INTO t SELECT rand() FROM numbers(2500000000);

SELECT count()
FROM t
WHERE x > 2000000000
FORMAT Null
SETTINGS max_threads = 1;
```

这条查询 0.42 秒完成。

接着我打开 ClickHouse [C++ 代码里 WHERE 过滤的实现](https://github.com/ClickHouse/ClickHouse/blob/93c3c0a91e84ba81a0b940e7f5fa9c3469a2dbb0/src/Functions/FunctionsComparison.h#L261-L276)：

```cpp
/// From src/Functions/FunctionsComparison.h
static void const ContainerA & a, B b, PaddedPODArray<UInt8> & c)
{
    size_t size = a.size();
    const A * __restrict a_pos = a.data();
    UInt8 * __restrict c_pos = c.data();
    const A * a_end = a_pos + size;

    while (a_pos < a_end)
    {
        *c_pos = Op::apply(*a_pos, b);
        ++a_pos;
        ++c_pos;
    }
}))
```

`a` 和 `b` 代表过滤条件的左右两侧——也就是 `x` 和 `2000000000`。`Op::apply`（"应用操作"）对一批输入行计算 `a < b`，把结果写入 `c` 返回。

为了演示 ClickHouse 如何从强大的 SIMD 指令中获益，我让编译器禁用自动向量化：直接在 while 循环前插入 `Pragma("clang loop vectorize(disable) interleave(disable)")`。这会让 ClickHouse 顺序比较输入值，不使用 SIMD 指令。结果，查询变成 1.48 秒，比之前慢 3.5 倍。开着自动向量化时，ClickHouse 使用 Vera 的 128-bit NEON 指令一次比较四个 32-bit 整数（理论加速比 4 倍）。除了 NEON，Vera 还提供了强大的 6×128-bit SVE2 实现，能在其执行单元上实现显著更高的向量处理吞吐。ClickHouse 对这些指令的支持正在与开源社区一起添加：[PR #122860](https://github.com/ClickHouse/ClickHouse/pull/122860)。

> 💡 **译注**：为什么"撞到 176 核"和"撞到 813 GB/s"是两个完全不同的天花板？前者是软件线程数超过物理核、开始共享同一个核的执行单元（SMT），对计算密集负载只能多挤出 10–30%；后者是内存总线被吃满，加核反而只是让更多核排队等数据。作者用两个微基准把这两条边界分别隔离出来：`LIKE` 查询在 16 线程就已经把带宽吃满（307 GB/s → 813 GB/s 只用了 4 倍核换 2.6 倍吞吐），说明它一开始就不缺算力；而正则查询一直到 176 核都是 ~100% 效率，说明它缺的从来不是带宽。判断你的查询属于哪一类，只需算一下 `数据量 / 耗时` 是否已经接近硬件内存带宽。

## 小结 {#summary}

> "NVIDIA Vera 是一台快得难以置信、强大得难以置信的服务器平台——是我们迄今见过最快的。ClickHouse 致力于把它的巨大潜力转化为世界级的分析性能。"
>
> —— Alexey Milovidov，ClickHouse CTO

虽然 ClickHouse 今天在高核数机器上已经跑得很好，ClickHouse 的工程团队当然会持续质疑现状。查询执行过程中还有低效之处吗？查询流水线的某些步骤还没有充分利用硬件并行吗？数据结构能做得更紧凑、从而更缓存友好吗？数据库能更好地利用压缩、异步处理、批处理或缓存吗？请期待后续一篇关于 ClickHouse 性能工程的博客，我们会揭示如何在 ClickHouse 大规模地分析、优化和测试查询性能。

关于 NVIDIA Vera 的更多信息：https://developer.nvidia.com/blog/nvidia-vera-cpu-boosts-ai-factory-throughput-to-accelerate-agentic-workloads/

---

## 总结

- **物理核是第一条线，内存带宽是第二条线，两条都不能靠加核突破**。正则过滤到 176 核时效率仍有 92.88%（163.47 倍），越过 176 后 SMT 只能补 10–30%，到 352 线程效率跌到 64.84%；而 `LIKE` 查询早在 64 线程就以 813 GB/s 撞上内存带宽，加到 256 线程也只到 900 GB/s。先判断瓶颈在哪条线上，再决定要不要加核。
- **"标准二进制、零定制"是这个结果最重要的限定词**。作者反复强调没为 Vera 做任何优化，所以 176 核前的近线性扩展说明 ClickHouse 的执行模型（每核一条流水线 + 可合并局部状态）本身没有系统性瓶颈，而不是某个针对 Vera 的补丁起了作用。
- **同一条查询换一种写法，瓶颈属性就变了**。`LIKE '%ab%'` 是内存带宽受限，正则 `match()` 是 CPU 受限，两者在同一台机器上给出完全相反的可扩展性曲线。做容量规划时，用「数据量 ÷ 耗时」和硬件内存带宽比一比，就能快速归类。
- **SMT 对分析负载是补丁而不是倍增器**。176 → 352 线程在过滤查询上只从 7.4 秒降到 5.3 秒，在聚合和 JOIN 上甚至完全不再改善（4.9 秒、6.1 秒原地不动）。把线程数设成硬件线程数并不等于拿到两倍算力。
- **SIMD 是与多线程正交的另一条路径，且收益可量化**。同一条过滤查询关掉自动向量化后从 0.42 秒变 1.48 秒，128-bit NEON 一次比较 4 个 32-bit 整数正好对应约 4 倍理论加速；6×128-bit SVE2 的支持还在 [PR #122860](https://github.com/ClickHouse/ClickHouse/pull/122860) 里推进，这部分性能尚未被这次测试吃到。
- 一句话概括：Vera 证明了 ClickHouse 的软件扩展性已经接近硬件极限——剩下的空间在 SIMD 与更紧凑的数据结构里，而不在"再加几个核"。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2757-get-started-today-sign-up&utm_blogctaid=2757)

