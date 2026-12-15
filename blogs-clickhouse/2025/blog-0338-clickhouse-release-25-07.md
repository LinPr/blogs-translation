# ClickHouse 25.7 发布：标准 SQL UPDATE、AI 生成 SQL 与新一轮 JOIN 优化

> 原文标题：ClickHouse Release 25.7
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-07
> 发布日期：2025-08-07
> 原文作者：ClickHouse

---

## 核心要点

- 25.7 包含 **27 项新功能、26 项性能优化、98 个 bug 修复**。
- 新增**轻量级 patch part** 机制，让 ClickHouse 首次支持大规模的标准 SQL `UPDATE`：不再重写整列，只写入一份极小的 patch part，在后台 merge 时把变更「贴」到 data part 上；官方基准中声明式 UPDATE 的可见延迟最高提升 **1,000 倍**，且对 merge 前的查询影响极小。
- 同一条机制让 `DELETE` 变得更便宜：只写一个把 `_row_exists` 置 0 的 patch part，行在下次后台 merge 时真正消失。
- `clickhouse client` 与 `clickhouse-local` 支持 **`??` 前缀的 AI 生成 SQL**，可读取 `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`，先生成 schema 发现调用、再产出查询。
- `count()` 聚合不再经过全局内存 arena：计数直接存在哈希表单元里，实测在 **AWS m6i.8xlarge** 上查询耗时从 0.407 s 降到 0.269 s（**快 1.51 倍**），峰值内存少 **21.5%**。
- 并行 hash join 再做四项底层优化，单键 JOIN 约 **1.37 倍**、带 OR 条件的多条件 JOIN 最高 **1.5 倍**、大结果行 JOIN **1.3–1.4 倍**；此外 Parquet 的 WKB 编码 Geo 类型可原生读回、新增两个多边形相交函数，以及参数化建用户和 S3 读写分离授权。

## 导读

25.7 的主题是「把更新变成插入」的最终落地。前作讲了三篇 UPDATE 原理，这个版本把标准 SQL `UPDATE` 真正做成可用特性：写入的是 patch part，代价接近于一次插入，合并时再和 data part 对齐。第二个重点是 `count()` 这类最简单的聚合也能再挤出 20–30%——因为它把「聚合状态必须放进 arena」这个隐含前提去掉了。剩下的部分是长期的 JOIN 优化、AI 生成 SQL 的开发者体验，以及 Geo 类型、权限模型上的若干补齐。读完后你能判断哪些特性立刻可用、哪些还需要设置开关。

---

又过了一个月，又到了发布新版本的时候！

ClickHouse 25.7 版本包含 **27 个新功能** 🌺 **26 项性能优化** 🍦 **98 个 bug 修复** 🐞

本次发布带来了以下内容：

## 新贡献者

特别欢迎 25.7 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

以下是新贡献者的名字：

*Alon Tal, Andrey Volkov, Damian Maslanka, Diskein, Dominic Tran, Fgrtue, H0uston, HumanUser, Ilya fanyShu, Joshie, Mishmish Dev, Mithun P, Oleg Doronin, Paul Lamb, Rafael Roquetto, Ronald Wind, Shiv, Shivji Kumar Jha, Surya Kant Ranjan, Ville Ojamo, Vlad Buyval, Xander Garbett, Yanghong Zhong, ddavid, e-mhui, f2quantum, jemmix, kirillgarbar, lan, wh201906, xander, yahoNanJing, yangjiang, yangzhong, 思维*

提示：如果你好奇我们是怎么生成这份名单的……[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=P1TsTzktl0Q)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.7/)。

## 轻量级更新

### 由 Anton Popov 贡献

ClickHouse 现在支持**大规模的标准 SQL UPDATE 语句**，由新的轻量级 **patch-part** 机制驱动。与重写整列的经典 mutation 不同，这类更新只写入极小的「patch part」，几乎瞬间生效，对查询性能的影响也很小。

### 工作原理

Patch part 把 [ReplacingMergeTree 这类专用引擎](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)背后的原则推广到了一般情形，并通过[标准 SQL](https://www.w3schools.com/sql/sql_update.asp) 暴露出来：

```sql
UPDATE orders
SET discount = 0.2
WHERE quantity >= 40;
```

- 插入[很快](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#inserts-are-so-fast-we-turned-updates-into-inserts)。
- merge [持续在跑](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#merges-are-fast-thanks-to-sorted-parts)。
- part [不可变且有序](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines#inserts-create-sorted-and-immutable-parts)。

所以 ClickHouse 并不去「定位并修改行」，而只是插入一个紧凑的 patch part——名字就说明了它做的事：**它在 merge 过程中修补 data part，只应用发生变化的那部分数据**：

![Blog-release-25.7.001.png](https://clickhouse.com/uploads/Blog_release_25_7_001_d9f45d41b0.png)

merge 本来就在后台跑，于是我们让它多干一点活，额外开销接近零。现在 merge 会顺带应用 patch part，在合并 part 的同时高效更新基础数据。

更新**立刻可见**：尚未 merge 的 patch part 会被逐条[数据流](https://clickhouse.com/docs/optimize/query-parallelism#distributing-work-across-processing-lanes)中的**每一个数据范围独立匹配并应用**，做法精准而有针对性，因此能在不打乱并行度的前提下保证更新被正确应用：

![Blog-release-25.7.002.png](https://clickhouse.com/uploads/Blog_release_25_7_002_ec850c7205.png)

在我们的基准中，这让声明式更新的可见延迟最高提升到原来的 **1,000 倍快**，而且对 merge 之前的查询影响极小。

无论你更新一行还是一百万行，现在都快、都省，并且完全声明式。

{{< figure src="/images/posts/clickhouse/blog-0338-clickhouse-release-25-07/01-flow.svg" caption="轻量级 UPDATE 的路径：语句不修改原 data part，只写一份 patch part；后台 merge 时按行范围把 patch 应用到 data part，删除则体现为 _row_exists=0。" >}}

> 💡 **译注**：为什么 UPDATE 要绕这么一大圈？因为 MergeTree 的 part 一旦落盘就不可变且按主键有序，原地改一行意味着重写整列（经典 mutation），代价与列宽、part 大小成正比。而「插入 + 后台合并」本来就是 MergeTree 最擅长、最便宜的路径：写入只追加，合并时数据已经在内存里被顺带处理。patch part 只是把「合并」这个已有动作扩展成「顺便把变更贴上去」，所以新增成本几乎为零，也解释了为什么更新可见延迟能比等一次 mutation 快上百倍。

### DELETE 迎来 ~~轻量级~~ 羽量级

对于下面这种[标准 SQL 语法](https://www.w3schools.com/sql/sql_delete.asp)的 DELETE：

```sql
DELETE FROM orders WHERE order_id = 1001 AND item_id = 'mouse';
```

ClickHouse 只创建一个 patch part，把被删行的 `_row_exists` 置为 `0`。该行会在下一次后台 merge 时被真正丢弃：

![Blog-release-25.7.003.png](https://clickhouse.com/uploads/Blog_release_25_7_003_40d94e2146.png)

### 快速 UPDATE 的内幕

想深入一点？可以看我们关于 ClickHouse 快速 UPDATE 的三篇系列文章：

* [第 1 篇：专用引擎](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)<br/>
了解 ClickHouse 如何借助 ReplacingMergeTree、CollapsingMergeTree、CoalescingMergeTree 这类基于插入的引擎绕开低效的行级更新。

* [第 2 篇：声明式 SQL 风格 UPDATE](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)<br/>看看我们如何用 patch part 以极小开销把标准 UPDATE 语法带进 ClickHouse。

* [第 3 篇：基准测试](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)<br/>
看它到底有多快。我们压测了所有方案，包括声明式 UPDATE，最高拿到 1,000 倍提速。

* [番外：ClickHouse vs PostgreSQL](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql)<br/>
我们在相同硬件、相同数据上把 ClickHouse 的新 SQL UPDATE 和 PostgreSQL 正面对比——单点更新打平，批量变更最高快 4,000 倍。

## AI 驱动的 SQL 生成

### 由 Kaushik Iska 贡献

ClickHouse client 和 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 现在支持 [AI 驱动的 SQL 生成](https://clickhouse.com/docs/use-cases/AI/ai-powered-sql-generation)。用 `??` 前缀即可启用；如果环境里有 `OPENAI_API_KEY` 或 `ANTHROPIC_API_KEY`，它会问你要不要用。

例如，先连到 ClickHouse SQL Playground：

```bash
./clickhouse client -mn
--host sql-clickhouse.clickhouse.com
--secure
--user demo --password ''
```

然后我们问：2025 年 7 月最热门的仓库是哪个：

```sql
?? what was the most popular github repository in July 2025?;
```

它会先向你确认是否使用 API key：

```text
AI SQL generation will use openai API key from environment variable.
Do you want to continue? [y/N] y
```

然后就开始干活，一路把它的思考打印出来：

```text
• Starting AI SQL generation with schema discovery...
─────────────────────────────────────────────────
🧠 thinking..[INFO] Text generation successful - model: gpt-4o, response_id: chatcmpl-BxBDkKy9sNi1Bw8E26UC8RXNBMrPT
🔧 Calling: list_databases [call_IXv...]
✓ list_databases completed
  └─ Found 37 databases: - amazon - bluesky - country - covid - default - dns - en...
🔧 Calling: list_databases [call_IXv...]
🧠 thinking...✓ list_databases completed
  └─ Found 37 databases: - amazon - bluesky - country - covid - default - dns - en...
🧠 thinking..[INFO] Text generation successful - model: gpt-4o, response_id: chatcmpl-BxBDmOwzsHgBNHtOiT8tEIhjJoMXV
🔧 Calling: list_tables_in_database [call_pRq...]
  └─ Args: {"database":"github"}
🧠 thinking...✓ list_tables_in_database completed
  └─ Found 19 tables in database 'github': - actors_per_repo - actors_per_repo_mv ...
🔧 Calling: list_tables_in_database [call_pRq...]
  └─ Args: {"database":"github"}
✓ list_tables_in_database completed
  └─ Found 19 tables in database 'github': - actors_per_repo - actors_per_repo_mv ...
🧠 thinking...[INFO] Text generation successful - model: gpt-4o, response_id: chatcmpl-BxBDo0qbEkfvzTl6vgrA49fgjVVfo
🔧 Calling: get_schema_for_table [call_NKK...]
  └─ Args: {"database":"github","table":"repo_events_per_day"}
🧠 thinking✓ get_schema_for_table completed
  └─ Schema for github.repo_events_per_day: CREATE TABLE github.repo_events_per_da...
🔧 Calling: get_schema_for_table [call_NKK...]
  └─ Args: {"database":"github","table":"repo_events_per_day"}
✓ get_schema_for_table completed
  └─ Schema for github.repo_events_per_day: CREATE TABLE github.repo_events_per_da...
🧠 thinking.[INFO] Text generation successful - model: gpt-4o, response_id: chatcmpl-BxBDpMp0HpRmFZK2VBZG5y6sWMCsF
─────────────────────────────────────────────────
• ✨ SQL query generated successfully!
```

它最终给出的查询是：

```sql
SELECT
    repo_name,
    sum(count) AS total_events
FROM github.repo_events_per_day
WHERE (created_at >= '2025-07-01') AND (created_at <= '2025-07-31')
GROUP BY repo_name
ORDER BY total_events DESC
LIMIT 1;
```

```text
┌─repo_name───────────────────┬─total_events─┐
│ freefastconnect/fastconnect │       333215 │
└─────────────────────────────┴──────────────┘
```

我个人还会再加一个按事件类型的过滤，只保留 `WatchEvent`，不过开个头已经不错了。去试试，然后告诉我们你的体验！

## 简单聚合的提速

### 由 Amos Bird 贡献

这个版本针对 `count()` 聚合做了一项定向优化，降低内存与 CPU 开销，让这类查询更快。

### ClickHouse 中的并行聚合

ClickHouse 本来就用高度并行的方式执行这类查询：吃满所有可用 CPU 核心、把工作切分到各个处理 lane，把硬件推到接近极限。

通常的流程是这样的：

![Blog-release-25.7-animation-01.gif](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_7_animation_01_08dacee576.gif)

**① 数据流式读入**<br/>
数据按 block 流式进入引擎。

**② 并行处理**<br/>
每个 CPU 核心处理一段互不重叠的数据范围：独立完成过滤、聚合和排序。

**③ 部分结果合并为 ④ 最终结果**<br/>
每个 lane 产出部分聚合状态（例如 `avg()` 需要的 sum 与 count）。<br/>
这些中间状态再合并成唯一的最终结果。

现在我们把注意力收窄到这条流水线的**聚合**阶段：各 CPU 核心为自己的那一片数据累计部分结果（如 sum、count），之后再合并成最终答案。

### 为什么需要部分聚合状态

> 正是部分聚合状态让这种高度并行的处理模型成为可能：它让每个 CPU 核心独立工作，同时仍能贡献正确的最终结果。

要理解为什么用部分状态，考虑这个计算[各城镇平均房价](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)的查询：

```sql
SELECT
    town,
    avg(price) AS avg_price
FROM uk_price_paid
GROUP BY town;
```

假设我们想用两个 CPU 核心算出伦敦的平均价格：

![Blog-release-25.7.004.png](https://clickhouse.com/uploads/Blog_release_25_7_004_d5a6838a81.png)

**① 并行处理 + ② 部分聚合状态**

Lane 1 看到两行伦敦数据 → sum = 500,000，count = 2

Lane 2 看到一行伦敦数据 → sum = 400,000，count = 1

**③ 合并为 ④ 最终状态**

最终 avg = (500,000 + 400,000) / (2 + 1) = 300,000

> 你**必须**合并 sum 和 count，而**不是**合并中间的平均值，否则就会出现这种错误：<br/><br/>(250,000 + 400,000) / 2 = 325,000 ← 错误

### GROUP BY 聚合在底层如何工作

现在再往里看一层，进入**聚合阶段的内部实现**：看看每个处理 lane 如何维护自己的哈希表、独立构建聚合状态。

GROUP BY 查询由每个 lane 用哈希聚合算法独立处理：每个 lane 维护一张[哈希表](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)，每个键（比如 town）指向一个聚合状态。

在我们的例子里，当某个 lane 在输入中遇到 LONDON：

* 如果键在 ① 哈希表中不存在，就新建一个条目，并在 ② 全局内存 arena 中分配一个聚合状态，哈希表里存的是指向该状态的**指针**。

* 如果键已存在，就用这个指针在 arena 中**查找并更新**已有的聚合状态。

![Blog-release-25.7.005.png](https://clickhouse.com/uploads/Blog_release_25_7_005_0cd6d4a724.png)

### 针对 count() 的优化

这个版本改进的地方就在这里。

对于这个查询：

```sql
SELECT
    town,
    count() AS count
FROM uk_price_paid
GROUP BY town;
```

……ClickHouse 会完全跳过内存 arena。

因为 `count()` 是[加性函数](https://en.wikipedia.org/wiki/Additive_function)，它不需要复杂的聚合状态就能在一组 lane 之间正确合并部分结果。`count()` 只需要存一个 64 位整数（计数本身），而在 64 位系统上这不会比一个指针更大，于是 ClickHouse 可以：

* 把计数**直接**存进哈希表单元
* 跳过在内存 arena 中分配空间
* 跳过指针间接寻址

![Blog-release-25.7.006.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_7_006_89cd529cab.png)

这样就把内存分配和指针追逐一起省掉了，CPU 与内存开销都下降。

在我们的测试里，`count()` 聚合现在比之前**快 20–30%**，内存占用更低，CPU 周期更少。

### 为什么这很重要

**count 聚合无处不在**：从按活跃用户数或[下载量](https://clickhouse.com/blog/clickhouse_vs_elasticsearch_mechanics_of_count_aggregations#count-aggregations-in-clickhouse-and-elasticsearch)排行的看板，到追踪异常事件频率的告警系统。不管是分析、可观测性还是搜索，几乎每个系统都依赖快速高效的 count 查询。所以这里即便小幅改进，影响也会被放大。

### 真实场景结果

我们用一条典型的 Web 分析查询来演示这项优化，它通过 `count()` 聚合返回最活跃的 10 个用户：

```sql
SELECT UserID, count()
FROM hits
GROUP BY UserID
ORDER BY count() DESC
LIMIT 10;
```

*（你可以自己[建表](https://github.com/ClickHouse/ClickBench/blob/83d5a48f7a29703064e27a44f1cb918d9f53ff43/clickhouse/create.sql)并[导入数据](https://github.com/ClickHouse/ClickBench/blob/83d5a48f7a29703064e27a44f1cb918d9f53ff43/clickhouse/benchmark.sh#L36)来跑这条查询）*

我们用 **AWS m6i.8xlarge** EC2 实例（32 核、128 GB 内存）配 **gp3 EBS 卷**（16k IOPS，最大吞吐 1000 MiB/s）来跑这条查询。

在 **ClickHouse 25.6** 上跑 3 次，下面是 clickhouse-client 返回的运行统计：

```text
10 rows in set. Elapsed: 0.447 sec. Processed 100.00 million rows, 799.98 MB (223.49 million rows/s., 1.79 GB/s.)
Peak memory usage: 2.50 GiB.

10 rows in set. Elapsed: 0.391 sec. Processed 100.00 million rows, 799.98 MB (255.79 million rows/s., 2.05 GB/s.)
Peak memory usage: 2.52 GiB.

10 rows in set. Elapsed: 0.383 sec. Processed 100.00 million rows, 799.98 MB (261.21 million rows/s., 2.09 GB/s.)
Peak memory usage: 2.51 GiB.
```

然后在 **ClickHouse 25.7** 上跑同样的查询 3 次：

```text
10 rows in set. Elapsed: 0.305 sec. Processed 100.00 million rows, 799.98 MB (327.54 million rows/s., 2.62 GB/s.)
Peak memory usage: 2.00 GiB.

10 rows in set. Elapsed: 0.265 sec. Processed 100.00 million rows, 799.98 MB (377.43 million rows/s., 3.02 GB/s.)
Peak memory usage: 1.96 GiB.

10 rows in set. Elapsed: 0.237 sec. Processed 100.00 million rows, 799.98 MB (422.34 million rows/s., 3.38 GB/s.)
Peak memory usage: 1.96 GiB.
```

来分析一下这几轮结果：

> 💡 **译注**：下面两个小节的标题写的是 24.06 / 24.07，与正文的 25.6 / 25.7 不符——这是原文沿用了旧版本号忘记改，数据本身对应的是 25.6 与 25.7 的对比。

#### ClickHouse 24.06

| Run | Time (s) | Rows/s (M) | GB/s | Memory (GiB) |
|-----|----------|------------|------|---------------|
| 1   | 0.447    | 223.49     | 1.79 | 2.50          |
| 2   | 0.391    | 255.79     | 2.05 | 2.52          |
| 3   | 0.383    | 261.21     | 2.09 | 2.51          |

**平均值：**

* 耗时：0.407 s

* 行/秒：246.83 M

* GB/s：1.98 GB/s

* 内存：2.51 GiB

#### ClickHouse 24.07

| Run | Time (s) | Rows/s (M) | GB/s | Memory (GiB) |
|-----|----------|------------|------|---------------|
| 1   | 0.305    | 327.54     | 2.62 | 2.00          |
| 2   | 0.265    | 377.43     | 3.02 | 1.96          |
| 3   | 0.237    | 422.34     | 3.38 | 1.96          |

**平均值：**

* 耗时：0.269 s

* 行/秒：375.77 M

* GB/s：3.01 GB/s

* 内存：1.97 GiB

#### 从 24.06 到 24.07 的改进

| 指标         | 24.06 平均   | 24.07 平均   | 改进                   |
|----------------|-------------|-------------|--------------------------|
| **查询时间** | 0.407 s     | 0.269 s     | **快 1.51 倍**（快 34%） |
| **行/秒**     | 246.83 M    | 375.77 M    | **高 1.52 倍**         |
| **GB/s**       | 1.98 GB/s   | 3.01 GB/s   | **高 1.52 倍**         |
| **内存占用** | 2.51 GiB  | 1.97 GiB    | **内存少 21.5%**    |

## JOIN 的优化

### 由 Nikita Taranov 贡献。

过去几个月，提升 JOIN 性能一直是我们持续的重点。默认 JOIN 策略——[并行哈希 JOIN](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)——经历了稳步优化：

* 24.7 版[改进了哈希表分配](https://clickhouse.com/blog/clickhouse-release-24-07#faster-parallel-hash-join)。

* 24.12 版加入[自动 join 重排序](https://clickhouse.com/blog/clickhouse-release-24-12#automatic-join-reordering)，智能地为 build 阶段挑选最优的表。

* 25.1 和 25.2 版继续做底层增强，分别[加快了 join 的 probe 阶段](https://clickhouse.com/blog/clickhouse-release-25-01#faster-parallel-hash-join)和[消除了 build 阶段的线程争用](https://clickhouse.com/blog/clickhouse-release-25-02#faster-parallel-hash-join)。

这些在并行度、查询规划和算法效率上的持续改进，稳步提升了 JOIN 速度。ClickHouse 25.7 延续这一趋势，为哈希 JOIN 带来**四项额外的底层优化**：

### 1. 单键 JOIN 更快

消除了单键列 JOIN 时的一个内部循环和不必要的 null 检查，减少了 CPU 指令数，加快单列 JOIN。

[PR](https://github.com/ClickHouse/ClickHouse/pull/82308) 的测试截图里每根柱子都对比了旧版与新版 JOIN 性能，整体约 **1.37 倍**提速。

![Joins-01.png](https://clickhouse.com/uploads/Joins_01_915a71fa40.png)

### 2. 多 OR 条件 JOIN 提速

把上一项的单键优化扩展到了 `ON` 子句带多个 OR 条件的 JOIN。这些查询现在也能享受同样的底层改进，多 OR 条件的 JOIN 更高效。

多条件 JOIN 现在最高快 **1.5 倍**。[PR](https://github.com/ClickHouse/ClickHouse/pull/83041) 的性能测试截图里每根柱子都展示了 `ON` 子句含 OR 条件的查询提速，原因是降低了指令开销、让 join 循环执行得更紧凑。

![Joins-02.png](https://cms.clickhouse-dev.com:1337/uploads/Joins_02_002d7f7e23.png)

### 3. 降低 join 处理中的 CPU 开销

去掉了 join tracking 过程中重复的哈希计算，减少无用工作，提升 JOIN 吞吐。

[PR](https://github.com/ClickHouse/ClickHouse/pull/83043) 的性能测试截图显示，两个大输入表的 join 查询在减少哈希重算开销后提速 **1.5–1.8 倍**。这类改进针对匹配基数很高的 join——此前重复哈希占据了主要 CPU 周期。

![Joins-03a.png](https://clickhouse.com/uploads/Joins_03a_f75f788a04.png)
![Joins-03b.png](https://clickhouse.com/uploads/Joins_03b_5d0f19d912.png)

### 4. 降低 join 结果的内存占用

现在会在确定匹配数量之后精确地设定结果缓冲区大小，避免浪费并提升性能——对于 `JOIN ... USING` 查询或合成列造成的宽行、重复列、填充列尤其明显。

[PR](https://github.com/ClickHouse/ClickHouse/pull/83304) 的性能测试截图显示，结果行较宽的 JOIN 现在快了 **1.3–1.4 倍**，原因是结果缓冲区尺寸更精确。这类查询此前会为 join 后的行过度分配内存，尤其在大量列被重复或填充时。该优化降低了内存占用，也加快了稀疏或宽 join 的处理。

![Joins-04a.png](https://clickhouse.com/uploads/Joins_04a_bc2b7400ef.png)
![Joins-04b.png](https://clickhouse.com/uploads/Joins_04b_a0cd927b2f.png)

我们还没结束。JOIN 性能仍是最高优先级，后续版本会继续优化并行哈希 JOIN 以及其他策略。

**即将推出**：我们正在写一篇技术深潜，逐一讲解过去几个月的所有 JOIN 改进，包括基准和实用示例。敬请期待！

## 原生支持 Geo Parquet 类型

### 由 Konstantin Vedernikov 贡献

在 ClickHouse 25.5 中，ClickHouse [增加了读取 Parquet 文件 Geo 类型的能力](https://clickhouse.com/blog/clickhouse-release-25-05#geo-types-in-parquet)。那个版本只是把 Parquet 的 Geo 类型读进别的 ClickHouse 类型，例如 tuple 或 list。

从 25.7 起，ClickHouse 能把所有 [WKB 编码的 Geo 类型](https://libgeos.org/specifications/wkb/#geometry-types)读成等价的 ClickHouse Geo 类型。

看一下它是怎么工作的。下面这条查询把每种 ClickHouse Geo 类型写入一个 Parquet 文件：

```sql
SELECT (10, 10)::Point as point,
  [(0, 0), (10, 0), (10, 10), (0, 10)]::LineString AS lineString,
  [
    [(0, 0), (10, 0), (10, 10), (0, 10)],
    [(1, 1), (2, 2)]
  ]::MultiLineString AS multiLineString,
  [[(20, 20), (50, 20), (20, 50)], [(30, 30), (50, 50), (50, 30)]]::Polygon AS polygon,
  [ [[(0, 0), (10, 0), (10, 10), (0, 10)]],
    [[(20, 20), (50, 20), (50, 50), (20, 50)],[(30, 30), (50, 50), (50, 30)]]
  ]::MultiPolygon AS multiPolygon,
  [(0, 0), (10, 0), (10, 10), (0, 10)]::Ring AS ring
INTO OUTFILE 'geo.parquet' TRUNCATE;
```

然后我们把这个 Parquet 文件读回来：

```sql
DESCRIBE file('geo.parquet');
```

```text
┌─name────────────┬─type────────────────────────┐
│ point           │ Point                       │
│ lineString      │ LineString                  │
│ multiLineString │ MultiLineString             │
│ polygon         │ Polygon                     │
│ multiPolygon    │ MultiPolygon                │
│ ring            │ Array(Tuple(               ↴│
│                 │↳    `1` Nullable(Float64), ↴│
│                 │↳    `2` Nullable(Float64))) │
└─────────────────┴─────────────────────────────┘
```

除了 `Ring`，所有类型都读回了各自的 Geo 类型。[Parquet 中的 Geo 类型通常使用 WKB 编码](https://libgeos.org/specifications/wkb/#geometry-types)，而 WKB 并不支持 Ring 类型。

## 新的地理空间函数

### 由 Paul Lamb 贡献

新增两个判断两个多边形是否相交的函数：`polygonIntersectsCartesian` 和 `polygonIntersectsSpherical`。前者用笛卡尔（平面）几何做计算，后者用球面几何。

我们用两个覆盖伦敦市中心的矩形来看看 `polygonIntersectsSpherical` 怎么用：

```sql
select polygonsIntersectSpherical(
  [[[(-0.140, 51.500), (-0.140, 51.510), (-0.120, 51.510), (-0.120, 51.500), (-0.140, 51.500)]]],
  [[[(-0.135, 51.505), (-0.135, 51.515), (-0.115, 51.515), (-0.115, 51.505), (-0.135, 51.505)]]]
);
```

```text
┌─polygonsInte⋯51.505)]]])─┐
│                        1 │
└──────────────────────────┘
```

再用 `polygonIntersectsCartesian`，坐标取两个在球场两侧的足球运动员的假想位置：

```sql
select polygonsIntersectCartesian(
[[[(0.0, 0.0), (0.0, 64.0), (45.0, 64.0), (45.0, 0.0), (0.0, 0.0)]]],
[[[(55.0, 0.0), (55.0, 64.0), (100.0, 64.0), (100.0, 0.0), (55.0, 0.0)]]]
);
```

```text
┌─polygonsInte⋯51.505)]]])─┐
│                        1 │
└──────────────────────────┘
```

## 安全特性

### 由 Artem Brustovetskii / Diskein 贡献

这个版本有两项安全特性。

第一，现在可以用参数化查询动态创建用户，让用户开通更灵活：

```sql
SET param_username = 'test123';
CREATE USER {username:Identifier};
```

该特性支持用变量用户名以编程方式创建用户，增强了用户管理流程的自动化能力。

第二，现在可以为外部数据源配置 READ 和 WRITE 授权。此前外部数据访问是用粗粒度权限管理的：

```sql
GRANT S3 ON *.* TO user
```

在 25.7 中，可以在配置里开启新的读/写授权特性：

```yaml
# config.d/read_write_grants.yaml
access_control_improvements:
  enable_read_write_grants: true
```

然后这样授权：

```sql
GRANT READ, WRITE ON S3 TO user;
```

## 总结

- **UPDATE / DELETE 的代价模型变了**：标准 SQL `UPDATE` 现在写入紧凑的 patch part，后台 merge 时应用，官方基准最高快 1,000 倍；`DELETE` 复用同一机制，只写 `_row_exists=0` 的 patch，行在下次 merge 时消失。适用前提是「能接受更新在 merge 前以独立 patch 的形式存在」，而查询侧已经保证更新立即可见。
- **`count()` 少了一次内存分配与指针追逐**：计数直接放进哈希表单元，省掉 arena 分配。100M 行 ClickBench 查询从 0.407 s 降到 0.269 s、内存从 2.51 GiB 降到 1.97 GiB。这类聚合成败在 20–30% 区间，但对满负荷的看板与告警系统是实打实的余量。
- **JOIN 优化继续累积**：单键 1.37 倍、多 OR 条件 1.5 倍、重复哈希消除 1.5–1.8 倍、结果缓冲区精确化 1.3–1.4 倍。这些改动都作用在默认的并行哈希 JOIN 上，不需要改 SQL。
- **AI 生成 SQL 是开发者体验向的补充**：`??` 前缀、可选 `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`，会先做 schema 发现再产查询。适合探索性查询，生成结果仍建议人工复核。
- **生态与合规补齐**：Parquet Geo 类型（WKB）可原生读回（`Ring` 除外）、新增笛卡尔/球面两个多边形相交函数、参数化 `CREATE USER`、S3 的 READ/WRITE 分离授权。其中 S3 读写分离需要先在配置里开启 `enable_read_write_grants`。
- 一句话：25.7 把「更新即插入」从原理讲到了可用特性，并在最普通的 `count()` 上又挤出一层性能。
