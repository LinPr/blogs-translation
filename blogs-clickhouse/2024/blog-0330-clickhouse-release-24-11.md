# ClickHouse 24.11 版本发布

> 原文标题：ClickHouse Release 24.11
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-11
> 发布日期：2024-12-05
> 原文作者：ClickHouse

---

## 核心要点

- 24.11 共包含 **9 项新功能、15 项性能优化、68 个 bug 修复**。
- **并行 hash join 成为默认 join 策略**，取代原来的 hash join；块在线程间散列分发改用零拷贝，不再逐列复制。
- `ORDER BY ... WITH FILL` 新增 `STALENESS` 修饰符：与上一行原始数据的差值超过阈值就停止补行，适合补「热点时段」而不是整段空白时间轴。
- HTTP 接口现在能可靠检测**结果已开始流式输出之后**的错误：同一条 `throwIf` 查询，从「exit code 0 但尾部附一段异常文本」变成 curl 的 **18**（传输被提前关闭）。
- mark cache 可以预热：新设置 `mark_cache_prewarm_ratio`（默认 95%）在每次 insert / merge / 拉取 data part 时顺手把 mark 搬进内存，新命令 `SYSTEM PREWARM MARK CACHE t` 则一次性装满。
- 新增 `BFloat16` 数据类型（需 `SET allow_experimental_bfloat16_type=1`）：2800 万条 384 维向量的全量最近邻扫描从 0.146 s 降到 0.061 s，单机 c7a.metal-48xl 上约 2.4 倍。

## 导读

又是一月一度的版本发布。24.11 最有分量的改动是让 24.7 开始铺路的并行 hash join 正式成为默认策略，并顺手用零拷贝削掉了它散列分发块时的复制开销。第二类改动围绕「少读一点」：`WITH FILL` 的 `STALENESS` 让补行在数据变稀疏时自动收手，mark cache 预热让索引定位的元数据常驻内存。此外还有两个偏工程正确性的修改——HTTP 接口不再把流式输出中途的异常吞成 exit code 0，以及为向量检索新增 `BFloat16`。读完这篇，你能判断升级到 24.11 后哪些查询会变快、哪些内存预算要重新算。

---

又过了一个月，又到了新版本发布的时候！

ClickHouse 24.11 包含 **9 项新功能** 🦃 **15 项性能优化** ⛸️ **68 个 bug 修复** 🏕️

在这个版本里，并行 hash join 成为默认 join 策略，`WITH FILL` 获得 `STALENESS` 修饰符，你可以预热 mark cache，而向量搜索借助 `BFloat16` 数据类型变得更快。

## 新贡献者

一如既往，我们要特别欢迎 24.11 中所有的新贡献者！ClickHouse 的流行很大程度上归功于社区贡献者的努力。看到社区不断壮大，总是让人心生敬意。

以下是新贡献者的名字：

*0xMihalich, Max Vostrikov, Payam Qorbanpour, Plasmaion, Roman Antonov, Romeo58rus, Zoe Steinkamp, kellytoole, ortyomka, qhsong, udiz, yun, Örjan Fors, Андрей*

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

<iframe width="768" height="432" src="https://www.youtube.com/embed/0hpTvtq__4g?si=gu_2qx4YGy77r0ND" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

你也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/release_24.11/)。

## 并行 hash join 成为默认 join 策略

### 由 Nikita Taranov 贡献

并行 hash join 算法现在是默认的 join 策略，取代了原来的 hash join。

并行 hash join 算法是 hash join 的一个变体：它把输入数据切分开，并发地构建多个哈希表，以更高的内存占用为代价换取 join 速度的提升。下图是该算法的查询管道：

![Parallel Hash Join.png](https://clickhouse.com/uploads/Parallel_Hash_Join_4b3e255dda.png)

你可以在 [ClickHouse Joins Under the Hood - Hash Join, Parallel Hash Join, Grace Hash Join](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2) 这篇博客里进一步了解并行 hash join。

除了成为默认策略，这个算法还做了一处性能优化：在并行处理时散列分发给各线程的块，现在[改用零拷贝](https://github.com/ClickHouse/ClickHouse/pull/67782/files)，不再每次都复制块的各列。

> 💡 **译注**：把并行 hash join 设为默认，本质是把「内存换速度」的取舍方向调了一档——它要同时维护 N 份哈希表（N 由 `max_threads` 决定），所以峰值内存会比单表 hash join 更高，但建表和探测都并行了。更值得注意的是它是**静默的策略变更**：用户没有改任何设置，升级后 join 的执行计划就换了。如果你的 join 本来就在内存边缘，升级到 24.11 后可能第一次看到 OOM；这时显式写 `SETTINGS join_algorithm='hash'` 就能退回旧行为。反过来，如果内存充裕而 join 慢，那就什么都不用做，白拿这波提速。

## ORDER BY WITH FILL 的 STALENESS 修饰符

### 由 Mikhail Artemenko 贡献

这个版本给 `WITH FILL` 引入了 `STALENESS` 子句。我们借用 [MidJourney 数据集](https://huggingface.co/datasets/vivym/midjourney-messages)来看看怎么用。假设已经下载了 Parquet 文件，可以用下面的查询建表并灌入数据：

```sql
CREATE TABLE images (
    id String,
    timestamp DateTime64,
    height Int64,
    width Int64,
    size Int64

)
ENGINE = MergeTree
ORDER BY (size, height, width);


INSERT INTO images WITH data AS (
  SELECT
    assumeNotNull(timestamp) AS ts,
    assumeNotNull(id) AS id,
    assumeNotNull(height) AS height,
    assumeNotNull(width) AS width,
    assumeNotNull(size) AS size,
    parseDateTime64BestEffort(ts) AS ts2
  FROM file('data/0000{00..55}.parquet')
)
SELECT id, ts2 AS timestamp,  height, width, size
FROM data;
```

假设我们想统计 2023 年 3 月 24 日某一秒内生成的图片数量。先用参数定义起止时间：

```sql
SET param_start = '2023-03-24 00:24:02',
    param_end = '2023-03-24 00:24:03';
```

然后就可以写这样一个查询，按 100 毫秒统计数量，并用 `WITH FILL` 把空桶填成 0：

```sql
SELECT
    toStartOfInterval(timestamp, toIntervalMillisecond(100)) AS bucket,
    count() AS count, 'original' as original
FROM MidJourney.images
WHERE (timestamp >= {start: String}) AND (timestamp <= {end: String})
GROUP BY ALL
ORDER BY bucket ASC
WITH FILL
FROM toDateTime64({start:String}, 3)
TO toDateTime64({end:String}, 3) STEP toIntervalMillisecond(100);
```

```text
┌──────────────────bucket─┬─count─┬─original─┐
│ 2023-03-24 00:24:02.000 │     0 │          │
│ 2023-03-24 00:24:02.100 │     0 │          │
│ 2023-03-24 00:24:02.200 │     0 │          │
│ 2023-03-24 00:24:02.300 │     3 │ original │
│ 2023-03-24 00:24:02.400 │     0 │          │
│ 2023-03-24 00:24:02.500 │     0 │          │
│ 2023-03-24 00:24:02.600 │     1 │ original │
│ 2023-03-24 00:24:02.700 │     1 │ original │
│ 2023-03-24 00:24:02.800 │     2 │ original │
│ 2023-03-24 00:24:02.900 │     0 │          │
└─────────────────────────┴───────┴──────────┘

```

这个版本引入了 `STALENESS` 子句。文档中是这么描述的：

> 当定义了 `STALENESS const_numeric_expr` 时，查询会持续生成行，直到与原始数据中上一行的差值超过 `const_numeric_expr`。

`STALENESS` 不能与 `WITH FILL...FROM` 子句同时使用，所以得把 `FROM` 去掉，查询就变成这样：

```sql
SELECT
    toStartOfInterval(timestamp, toIntervalMillisecond(100)) AS bucket,
    count() AS count, 'original' as original
FROM MidJourney.images
WHERE (timestamp >= {start: String}) AND (timestamp <= {end: String})
GROUP BY ALL
ORDER BY bucket ASC
WITH FILL
TO toDateTime64({end:String}, 3) STEP toIntervalMillisecond(100);
```

去掉 `WITH FILL...FROM` 意味着结果集会从第一个真实值开始，而不是一直往回把 0 填到指定时间戳：

```text
┌──────────────────bucket─┬─count─┬─original─┐
│ 2023-03-24 00:24:02.300 │     3 │ original │
│ 2023-03-24 00:24:02.400 │     0 │          │
│ 2023-03-24 00:24:02.500 │     0 │          │
│ 2023-03-24 00:24:02.600 │     1 │ original │
│ 2023-03-24 00:24:02.700 │     1 │ original │
│ 2023-03-24 00:24:02.800 │     2 │ original │
│ 2023-03-24 00:24:02.900 │     0 │          │
└─────────────────────────┴───────┴──────────┘
```

现在再加上 `STALENESS` 值 200 毫秒，它就只会填充空行，直到与上一行的差值超过 200 毫秒：

```sql
SELECT
    toStartOfInterval(timestamp, toIntervalMillisecond(100)) AS bucket,
    count() AS count, 'original' as original
FROM MidJourney.images
WHERE (timestamp >= {start: String}) AND (timestamp <= {end: String})
GROUP BY ALL
ORDER BY bucket ASC
WITH FILL
TO toDateTime64({end:String}, 3) STEP toIntervalMillisecond(100)
STALENESS toIntervalMillisecond(200);
```

```text
┌──────────────────bucket─┬─count─┬─original─┐
│ 2023-03-24 00:24:02.300 │     3 │ original │
│ 2023-03-24 00:24:02.400 │     0 │          │
│ 2023-03-24 00:24:02.600 │     1 │ original │
│ 2023-03-24 00:24:02.700 │     1 │ original │
│ 2023-03-24 00:24:02.800 │     2 │ original │
│ 2023-03-24 00:24:02.900 │     0 │          │
└─────────────────────────┴───────┴──────────┘
```

结果集里少了这一行：

```text
│ 2023-03-24 00:24:02.500 │     0 │          │
```

> 💡 **译注**：`WITH FILL` 的默认语义是「缺哪一行就补哪一行」，于是稀疏数据会被补成一条看似连续的曲线——图上很好看，但那片空白其实是「没数据」而不是「值为 0」。`STALENESS` 解决的就是这个语义歧义：只在数据仍然算「连续」的区间内补行，一旦发现相邻真实数据之间隔得比阈值还远，就认定这段区间不该插值、直接跳过。所以它本质上是给补行加了一个「连续性假设」的边界，比死板地指定 `FROM` 更能适应一天内多个热点时段各自独立的情况。

## HTTP 接口中的异常

### 由 Sema Checherinda 贡献

HTTP 接口现在即使在结果已经开始流式发给客户端之后，也能可靠地检测到错误。在之前的版本里，如果对 ClickHouse Server 执行下面这条查询：

```bash
curl http://localhost:8123/?output_format_parallel_formatting=0 -d "SELECT throwIf(number > 100000) FROM system.numbers FORMAT Values"
```

我们会看到一串值，末尾再附上这样一条错误信息：

```text
Code: 395. DB::Exception: Value passed to 'throwIf' function is non-zero: while executing 'FUNCTION throwIf(greater(number, 100000) :: 2) -> throwIf(greater(number, 100000)) UInt8 : 1'. (FUNCTION_THROW_IF_VALUE_IS_NON_ZERO) (version 24.3.1.465 (official build))
```

退出码是 0，看起来像是这条查询成功执行了。从 24.11 开始，我们会看到这样的输出：

```text
Code: 395. DB::Exception: Value passed to 'throwIf' function is non-zero: while executing 'FUNCTION throwIf(greater(__table1.number, 100000_UInt32) :: 0) -> throwIf(greater(__table1.number, 100000_UInt32)) UInt8 : 1'. (FUNCTION_THROW_IF_VALUE_IS_NON_ZERO) (version 24.11.1.2557 (official build))
curl: (18) transfer closed with outstanding read data remaining
```

而且拿到了非零的退出码 18。

## 预热 Mark cache

### 由 Anton Popov 贡献

mark 把主键映射到每列文件中的偏移量，构成表索引的一部分。表的每一列对应一个 mark 文件。这些内容可能占用相当多的内存，因此会有选择地加载进 mark cache。

从 24.11 起，你可以用 `mark_cache_prewarm_ratio` 设置来预热这个缓存，它默认是 95%。

服务端会在每次 insert、merge 或拉取 data part 时，主动把 mark 搬进内存缓存，直到缓存几乎填满为止。

还有一个新的系统命令 `SYSTEM PREWARM MARK CACHE t,`，会立即把所有 mark 加载进缓存。

> 💡 **译注**：mark 是稀疏主键索引的落盘单位——ClickHouse 不为每行建索引，而是每 8192 行（一个 granule）记一条 mark，查询时先用它把「要扫哪些 granule」算出来，再去读数据。问题在于这份索引本身也躺在磁盘上：冷启动后第一批查询要为「定位」先付一次 IO，之后才轮到真正读数据。预热的意义就是把这次 IO 从「用户查询的延迟里」挪到「后台空闲时」——`mark_cache_prewarm_ratio` 让它在日常 insert / merge 时慢慢攒，`SYSTEM PREWARM MARK CACHE` 则在发布、切主、扩容这种可预期的时间点一次装满。

## BFloat16 数据类型

### 由 Alexey Milovidov 贡献

[BFloat16 数据类型](https://en.wikipedia.org/wiki/Bfloat16_floating-point_format)由 Google Brain 开发，用于表示向量嵌入。顾名思义，它由 16 位组成——1 个符号位、8 位指数，然后是 7 位尾数。

![2024-12-05_13-19-27.png](https://clickhouse.com/uploads/2024_12_05_13_19_27_8032f8f0bb.png)

它与 Float32（单精度浮点数）有相同的指数范围，但尾数位数更少（7 位而不是 23 位）。

这个数据类型现在可以在 ClickHouse 中使用，将有助于 AI 和向量搜索场景。要使用这个新类型，需要配置如下设置：

```sql
SET allow_experimental_bfloat16_type=1;
```

我们在单台机器 AWS c7a.metal-48xl 上，对 2800 万条 384 维向量做了全量扫描的最近邻搜索，结果如下：

```bash
clickhouse-benchmark --query "WITH
[-0.02925783360957671,-0.03488947771094666,...,0.032484047621093616]::Array(BFloat16)
AS center SELECT d FROM (SELECT cosineDistance(vector, center) AS d
    FROM hackernews_llama_memory ORDER BY d LIMIT 10
) SETTINGS allow_experimental_bfloat16_type = 1"
```

```text
BFloat16: 0.061 sec, 301 GB/sec.
Float32: 0.146 sec, 276 GB/sec.
```

> 💡 **译注**：BFloat16 的设计取舍很明确——**保留指数位、砍尾数位**。Float32 的 23 位尾数对向量嵌入来说是浪费：嵌入向量的每个分量只需要大致量级正确，余弦距离这类度量对低位精度并不敏感；而指数位决定了能表示多大的数，砍掉它就会溢出。所以 BFloat16 保留 8 位指数（与 Float32 同范围），把尾数从 23 位压到 7 位——这一刀直接把数据量减半，扫描时 DRAM 带宽压力减半。上面那组数字里 301 GB/s vs 276 GB/s 说明单次扫描的带宽其实接近饱和，真正的收益来自「数据变小后同样时间内扫得完」，0.061 s 对 0.146 s 就是这么来的。

---

## 总结

- **并行 hash join 默认化是静默的行为变更**：升级后 join 的执行计划会换，内存占用随之上升（多份哈希表）；内存吃紧的部署要评估峰值，必要时用 `join_algorithm='hash'` 回退。零拷贝分发则让这次切换的复制开销几乎归零。
- **`STALENESS` 是给补行加「连续性假设」**：它和 `WITH FILL...FROM` 互斥，与 `TO`/`STEP` 搭配使用；适合一天内多个离散热点时段的场景，不适合需要严格等距时间轴的报表。
- **HTTP 接口的退出码语义修好了**：以前流式输出中途异常只能靠人眼在响应体尾部发现，脚本会误判成功；24.11 起 curl 返回 18。依赖「HTTP 接口 + 解析输出」的管道可以据此做真正的错误检测。
- **mark cache 预热是延迟的搬运而非消除**：`mark_cache_prewarm_ratio` 默认 95% 意味着它只会填到接近满，留出余量；如果 mark 总量远超可用内存，预热反而会挤压查询内存，此时应调低该比例。
- **`BFloat16` 目前仍需显式开启**（`allow_experimental_bfloat16_type=1`），且在距离计算上的结果与 Float32 有细微差异——用在召回阶段没问题，用在需要精确复现的离线评测里要留意。
- 24.11 是常规月度版本，不是 LTS；想拿长期支持基线请等 25.x 的 LTS 版本。
