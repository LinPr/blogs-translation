# ClickHouse 26.3 发布：MATERIALIZED CTE、异步插入默认开启与分桶 Map

> 原文标题：ClickHouse Release 26.3
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-03
> 发布日期：2026-05-08
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.3 包含 **27** 个新功能、**40** 项性能优化、**202** 个 bug 修复。
- **异步插入（asynchronous inserts）自 26.3 LTS 起默认开启**，服务端自动攒批，多数用户无需改配置就能减少小 part 的数量。
- 新增 `MATERIALIZED` CTE 语法（需 `SET enable_materialized_cte=1`）：CTE 只求值一次并落进临时表。UK 房价数据集上耗时从 2.6 秒降到 1.2 秒，峰值内存从 1.50 GiB 降到 87 MiB。
- **TTL DELETE 可以用垂直合并**：新 MergeTree 设置 `vertical_merge_optimize_ttl_delete` 默认启用，宽表按 TTL 删数据时的内存占用明显下降。
- JOIN 重排序从 INNER / LEFT / RIGHT 扩展到 **ANTI、SEMI、FULL**，代价估算依赖已开启的列统计。
- `Map` 类型引入**分桶存储**（`map_serialization_version = 'with_buckets'`），单键查找快 **2–49 倍**，且因为分桶只在后台合并时发生，写入不付额外代价。

## 导读

26.3 的重点是「把已经存在的机制再往前推一步」：异步插入这个从 22.x 就开始打磨的功能终于转为默认开启，CTE 从「每次引用都重算」变成可以显式物化，JOIN 重排序补齐了 ANTI / SEMI / FULL 这三类此前没有覆盖的 join。另外两条改动专为可观测性负载设计——TTL DELETE 走垂直合并、Map 按哈希桶切分存储，都是宽表 + 大量标签场景下的内存与扫描问题。读完这篇你会知道哪些开关该动、哪些行为已经默认变了，以及分桶 Map 为什么不会拖慢写入。

---

又过了一个月，又到了发布新版本的时候！

ClickHouse 26.3 版本包含 27 个新功能 🌷、40 项性能优化 🐇、202 个 bug 修复 🐝。

本次发布见证异步插入默认开启、针对 ANTI、SEMI、FULL 的 JOIN 重排序、物化 CTE，以及更多内容！

## 新贡献者

特别欢迎 26.3 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Alex Soffronow-Pagonidis, Alexey Smirnov, Amy Chen, Andrii Beskomornyi, Artem Brustovetskii, Artem Kytkin, Caio Ishizaka Costa, Cursor Agent, Daniel Q, Den Kalantaevskii, Desel72, Enric Calabuig, Finn, Fisnik Kastrati, François Martin, Herman Schaaf, JIaQi Tang, Maksim Kozlov, Nazarii Piontko, NeedmeFordev, Onyx2406, Riyane El Qoqui, Semen Checherinda, Vasily Chekalkin, Victor Zhou, Vikash, Yash, lioshik, martinfrancois, mcalfin, paf91, spider-yamet, tanner-bruce, vyalamar, wangzhibo*

提示：如果你好奇我们是怎么生成这份名单的……[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=_bY0ucNB1lQ)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.3/)。

## 物化 CTE

### 由 Dmitry Novik 贡献

26.3 版本引入 `MATERIALIZED` 子句，也就是说 CTE（`WITH` 子句里的子查询）只会被求值一次，并存储到临时表中。

我们来看看如何在 [UK 房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)上使用它。下面这条查询返回最贵的房产，以及这些房产所在郡在当年和历年的平均成交价。

```sql
WITH county_year_avg AS MATERIALIZED
    (
        SELECT county, toYear(date) AS year, avg(price) AS avg_price
        FROM uk_price_paid3
        GROUP BY county,year
    )
SELECT p.price, p.addr1, p.town,
    p.county,
    toYear(p.date) AS year,
    round(cya.avg_price) AS countyYear,
    round(ca.avg_price) AS countyAllTime
FROM uk_price_paid3 AS p
INNER JOIN county_year_avg AS cya
ON (p.county = cya.county) AND (toYear(p.date) = cya.year)
INNER JOIN
(
    SELECT county, avg(avg_price) AS avg_price
    FROM county_year_avg
    GROUP BY county
) AS ca ON p.county = ca.county
ORDER BY p.price DESC
LIMIT 10;
```

只有当配置了下面这个设置时，CTE 才会被物化：

```sql
SET enable_materialized_cte=1;
```

运行该查询的结果如下：

```shell
┌─────price─┬─street────────────┬─p.county───────┬─year─┬─ctyYear─┬─ctyAllTime─┐
│ 900000000 │ VICTORIA ROAD     │ KENT           │ 2021 │  457070 │     251980 │
│ 594300000 │ BAKER STREET      │ GREATER LONDON │ 2017 │  797029 │     466002 │
│ 569200000 │ STANHOPE ROW      │ GREATER LONDON │ 2018 │  821394 │     466002 │
│ 542540820 │ FORTESS ROAD      │ GREATER LONDON │ 2019 │  837867 │     466002 │
│ 523000000 │ NINE ELMS LANE    │ GREATER LONDON │ 2021 │  800579 │     466002 │
│ 494400000 │ NEWMARKET LANE    │ WEST YORKSHIRE │ 2019 │  244610 │     154516 │
│ 494400000 │ NEWMARKET LANE    │ WEST YORKSHIRE │ 2019 │  244610 │     154516 │
│ 480000000 │ SUTHERLAND AVENUE │ WEST MIDLANDS  │ 2022 │  343339 │     170087 │
│ 480000000 │ COOPER STREET     │ WEST MIDLANDS  │ 2022 │  343339 │     170087 │
│ 480000000 │ SUTHERLAND AVENUE │ WEST MIDLANDS  │ 2022 │  343339 │     170087 │
└───────────┴───────────────────┴────────────────┴──────┴─────────┴────────────┘
```

CTE 未物化时的运行时间：

```shell
10 rows in set. Elapsed: 2.590 sec. Processed 91.36 million rows, 892.55 MB (35.27 million rows/s., 344.56 MB/s.)
Peak memory usage: 1.50 GiB.

10 rows in set. Elapsed: 2.707 sec. Processed 91.36 million rows, 892.55 MB (33.75 million rows/s., 329.71 MB/s.)
Peak memory usage: 1.50 GiB.

10 rows in set. Elapsed: 2.636 sec. Processed 91.36 million rows, 892.55 MB (34.66 million rows/s., 338.59 MB/s.)
Peak memory usage: 1.50 GiB.
```

物化时的运行时间：

```shell
10 rows in set. Elapsed: 1.243 sec. Processed 60.91 million rows, 679.63 MB (49.02 million rows/s., 546.98 MB/s.)
Peak memory usage: 87.40 MiB.

10 rows in set. Elapsed: 1.219 sec. Processed 60.91 million rows, 679.63 MB (49.98 million rows/s., 557.68 MB/s.)
Peak memory usage: 88.97 MiB.

10 rows in set. Elapsed: 1.229 sec. Processed 60.91 million rows, 679.63 MB (49.58 million rows/s., 553.17 MB/s.)
Peak memory usage: 87.43 MiB.
```

物化版本快了一倍多。这个数据集只有 3000 万条记录，规模不大，数据量再大一些提升会更明显。

> 💡 **译注**：为什么物化能同时省时间又省内存？上面这条查询把同一个 CTE 引用了两次（一次和 `uk_price_paid3` join，一次又被聚合成 `ca`），未物化时 `county_year_avg` 会被完整求值两遍——91.36 million 行就是两遍扫描的合计；物化后只算一次（60.91 million 行），第二次直接读临时表。内存差异更直观：默认的 CTE 是惰性内联，两次求值可能同时存活两份中间聚合状态，峰值 1.50 GiB 基本是两倍关系。要注意代价是「物化会把结果写进临时表」，CTE 结果很小、被引用很多次时收益最大；如果 CTE 本身接近全表，这份临时表的 IO 反而可能抵掉收益，因此它没有默认开启。

## 更漂亮的 EXPLAIN

### 由 Kirill Kopnev 贡献

26.3 版本在使用 `EXPLAIN` 子句时还引入了新的设置：

* `pretty=1` —— 树状缩进输出。
* `compact=1` —— 折叠 Expression 步骤。

如果我们给上一节的查询加上前缀：

```sql
EXPLAIN indexes=1, pretty=1, compact=1
```

未物化 CTE 的输出如下：

![2026-03-30_12-38-17.png](https://clickhouse.com/uploads/2026_03_30_12_38_17_9f6175afa7.png)

物化后的输出如下：

![2026-03-30_12-38-05.png](https://clickhouse.com/uploads/2026_03_30_12_38_05_15e7da3a8d.png)

## 自然排序

### 由 Nazarii Piontko 贡献

`naturalSortKey` 函数提供符合人类直觉的排序。

比如，如果我们想弄清 Geospatial 系列函数是什么时候加入 ClickHouse 的，可以写下面这条查询：

```sql
SELECT introduced_in, count()
FROM system.functions
WHERE categories LIKE '%Geo%'
GROUP BY ALL
ORDER BY introduced_in;
```

```shell
┌─introduced_in─┬─count()─┐
│ 1.1.0         │       5 │
│ 20.1.0        │      10 │
│ 20.3.0        │       6 │
│ 20.4.0        │       1 │
│ 21.11.0       │       4 │
│ 21.4.0        │      24 │
│ 21.9.0        │      11 │
│ 22.1.0        │       3 │
│ 22.2.0        │       5 │
│ 22.6.0        │      15 │
│ 25.10.0       │       4 │
│ 25.11.0       │       6 │
│ 25.12.0       │       1 │
│ 25.6.0        │       2 │
│ 25.7.0        │       2 │
└───────────────┴─────────┘
```

在普通排序下，`21.11.0` 排在 `21.4.0` 和 `21.9.0` 前面，这不符合我们的预期。我们可以用这个新函数按预期顺序排序：

```sql
SELECT introduced_in, count()
FROM system.functions
WHERE categories LIKE '%Geo%'
GROUP BY ALL
ORDER BY naturalSortKey(introduced_in);
```

```shell
┌─introduced_in─┬─count()─┐
│ 1.1.0         │       5 │
│ 20.1.0        │      10 │
│ 20.3.0        │       6 │
│ 20.4.0        │       1 │
│ 21.4.0        │      24 │
│ 21.9.0        │      11 │
│ 21.11.0       │       4 │
│ 22.1.0        │       3 │
│ 22.2.0        │       5 │
│ 22.6.0        │      15 │
│ 25.6.0        │       2 │
│ 25.7.0        │       2 │
│ 25.10.0       │       4 │
│ 25.11.0       │       6 │
│ 25.12.0       │       1 │
└───────────────┴─────────┘
```

## JSONExtract 支持 JSON 类型

### 由 Fisnik Kastrati 贡献

在 ClickHouse 26.3 之前，[`JSONExtract` 函数](https://clickhouse.com/docs/sql-reference/functions/json-functions#JSONExtract)只能用于从 JSON 字符串里提取字段，如下例所示：

```sql
WITH '{"ClickHouse":{"version":"26.3"}}' AS s
SELECT s, toTypeName(s), JSONExtractString(s, 'ClickHouse', 'version');
```

```shell
┌─s─────────────────────────────────┬─toTypeName(s)─┬─JSONExtractS⋯ 'version')─┐
│ {"ClickHouse":{"version":"26.3"}} │ String        │ 26.3                     │
└───────────────────────────────────┴───────────────┴──────────────────────────┘
```

如果你试图用这个函数从 JSON 类型中提取字段，会得到下面这个异常：

```sql
WITH '{"ClickHouse":{"version":"26.3"}}'::JSON AS s
SELECT s, toTypeName(s), JSONExtractString(s, 'ClickHouse', 'version');
```

```shell
Received exception:
Code: 43. DB::Exception: The first argument of function JSONExtractString should be a string containing JSON, illegal type: JSON: In scope WITH CAST('{"ClickHouse":{"version":"26.3"}}', 'JSON') AS s SELECT JSONExtractString(s, 'ClickHouse', 'version'). (ILLEGAL_TYPE_OF_ARGUMENT)
```

如果在 26.3 中运行同样的查询，会返回如下输出：

```shell
┌─s─────────────────────────────────┬─toTypeName(s)─┬─JSONExtractS⋯ 'version')─┐
│ {"ClickHouse":{"version":"26.3"}} │ JSON          │ 26.3                     │
└───────────────────────────────────┴───────────────┴──────────────────────────┘
```

## WebAssembly UDF

### 由 Vladimir Cherkasov、Alexey Smirnov、Vasily Chekalkin 贡献

从 26.3 起，你可以用 WebAssembly 创建用户定义函数（UDF）。你可以用任何能编译到 WASM 的语言编写 UDF。这些函数的执行由 Wasmtime 提供沙箱隔离。

这是一项实验性功能，因此需要先在服务器级别启用：

*config.d/webassembly.xml*

```xml
<clickhouse>
   <allow_experimental_webassembly_udf>true</allow_experimental_webassembly_udf>
   <webassembly_udf_engine>wasmtime</webassembly_udf_engine>
</clickhouse>
```

完成上述配置后，运行下面这条查询就能看到已注册的 WebAssembly UDF：

```sql
SELECT *
FROM system.webassembly_modules;
```

```shell
┌─name────┬─code─┬──────────────────────────────────────────────────────────────────────────hash─┐
│ collatz │      │ 72604391076586157580802760480449151909954051103190340835087306247242304166984 │
└─────────┴──────┴───────────────────────────────────────────────────────────────────────────────┘
```

你可以跟着 [WebAssembly User-Defined Functions](https://clickhouse.com/docs/sql-reference/functions/wasm_udf) 指南一步步试一遍这个功能。

## TTL DELETE 的垂直合并

### 由 murphy-4o 贡献

在 ClickHouse 中，每次 INSERT 都会创建一个新的[数据 part](https://clickhouse.com/docs/parts)，按表的排序键排序。为了让插入保持[快速](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-concurrent-inserts-are-isolated-from-each-other)，额外的数据处理被[推迟](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-merge-time-computation)到[后台 part 合并](https://clickhouse.com/docs/merges)。

这些合并持续运行，把小 part 合成大 part。在这个过程中，ClickHouse 不仅改善数据布局以便[数据跳过](https://clickhouse.com/docs/primary-indexes)，还执行维护工作，例如[替换行](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)、[删除行](https://clickhouse.com/docs/guides/developer/ttl)、[更新行](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)或[预聚合数据](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)。

为了高效执行合并，ClickHouse 会根据表宽、行数和数据大小等因素，自动在两种合并算法中选择一种：

### **1. 水平合并**

* **一次性读取并合并所有列**，逐块（block）进行

* 把合并后的数据写回磁盘

### **2. 垂直合并**

* **先只读取并合并排序键列**

* 临时记录其余列的最终行顺序

* 然后**逐列**处理和写入剩余列

为了更清楚地看出差异，我们来看每种合并策略在实践中怎么工作。

### 水平合并：简单且 CPU 高效

水平合并很直接。由于所有 part 已按同一排序键排好序，ClickHouse 只需做一次线性合并，类似于[归并排序](https://en.wikipedia.org/wiki/Merge_sort)：

* part 被顺序读取

* 行在读取过程中即时比较

* 写出一个新的合并后的 part

下面的动画用一张排序键为 `(town, street)` 的表的示例 part 演示了这一点：

> 动画（原文以视频形式给出）：[水平合并演示](https://clickhouse.com/uploads/Blog_release_26_03_animation_01_f97b6f50a5.mp4)

动画展示了水平合并过程的三个步骤：

**① 合并数据块**

来自多个 part 的数据按块读取，并在内存中按排序键、经过一次线性合并完成合并。为简洁起见，动画展示的是完整的 part，而不是逐块处理。

**② 把数据块写入新 part**

合并后的数据写入一个新的数据 part。同样为简洁起见，动画把这画成一步。

**③ 停用旧 part**

合并完成后，原来的 part 被标记为 inactive，最终被移除。

> 对宽表（例如 100+ 列）来说，这种方式可能很吃内存。

由于合并以行块为单位操作，ClickHouse 必须把宽行的整个块加载进内存。表越宽，代价越高。

为了解决这个问题，ClickHouse 使用了另一种合并策略。

### 垂直合并：为宽表优化的内存占用

垂直合并通过分列处理来降低内存使用。

下图（原文同样以动画给出）展示了排序键为 `(town, street)` 的表上的过程。为简洁起见，只展示一个额外列 `price`，其他列的处理方式相同。

> 动画：[垂直合并演示](https://clickhouse.com/uploads/Blog_release_26_03_animation_02_bc2e57e442.mp4)

动画展示了垂直合并过程的五个步骤：

**① 先合并排序键列**

来自多个 part 的数据按块读取，并在内存中按排序键、经过一次线性遍历完成合并。为简洁起见，动画展示的是完整的列，而不是若干个列块。

**② 记录行序并写入排序键列**

最终得到的行顺序被临时保存下来，合并好的排序键列被写入新的数据 part。

**③ 按记录的行序合并下一列**

剩余的列逐一处理。对每一列，数据从所有 part 中按块读取，并按此前记录的最终行序合并。动画把这一步画成一步，并且只画了一列。

**这种「逐列 + 逐块」的组合，正是垂直合并内存高效的原因。**

**④ 把列数据追加到新 part**

每处理完一列，合并后的列数据就被追加到新的数据 part 中。

**⑤ 停用旧 part**

所有列处理完毕后，原来的 part 被标记为 inactive，最终被移除。

> 这种合并策略对宽表更高效——一次性加载所有列会非常吃内存。

实践中，ClickHouse 只在预计有益时才使用垂直合并。

{{< figure src="/images/posts/clickhouse/blog-0346-clickhouse-release-26-03/01-flow.svg" caption="垂直合并的顺序：先按排序键合出最终行序并写键列，再按这个行序逐列回填其余列，因此内存里同时只驻留一列的一个块，而不是整行。" >}}

### ClickHouse 什么时候用垂直合并？

在默认设置下，当待合并的 part 合计至少包含 [131,072 行](https://clickhouse.com/docs/operations/settings/merge-tree-settings#vertical_merge_algorithm_min_rows_to_activate)，或者至少包含 [11 个非主键列](https://clickhouse.com/docs/operations/settings/merge-tree-settings#vertical_merge_algorithm_min_columns_to_activate)时，就有资格使用垂直合并。

换句话说，对于那些「省下的内存预计能超过额外记账开销」的合并，ClickHouse 会自动切换到更省内存的垂直合并算法。

这在 TTL 驱动的工作负载中很常见：数据随时间大量累积，而且往往存在宽表里。

### 宽表的高效 TTL DELETE

在 ClickHouse 中，你可以定义 [TTL 规则](https://clickhouse.com/docs/guides/developer/ttl)，在某个时间之后[自动删除表数据](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree#mergetree-removing-expired-data)。

这对天然会过期的数据特别有用，例如日志、事件、遥测流或滚动分析数据集。

这类工作负载通常会随时间累积大量数据，而在现代可观测性场景中，这些数据常常以[宽事件（wide events）](https://clickhouse.com/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures)的形式存储——[每行包含大量属性](https://clickhouse.com/blog/scaling-observability-beyond-100pb-wide-events-replacing-otel)。

因此，基于 TTL 的删除经常作用在大而宽的表上，这些表上的合并操作很容易吃内存。

如前所述，[TTL DELETE 是在后台合并期间执行的](https://clickhouse.com/docs/knowledgebase/when_is_ttl_applied)，尽管它并不合并 part，而是读取单个 part、按 TTL 规则过滤、再重写回去。

> 从 26.3 版本开始，TTL DELETE 操作可以使用垂直合并，从而降低这些操作期间的内存占用。

这一行为由新的 [`vertical_merge_optimize_ttl_delete`](https://clickhouse.com/docs/operations/settings/merge-tree-settings#vertical_merge_optimize_ttl_delete) MergeTree 设置控制（默认启用）。

## 异步插入默认开启

### 由 Sema Checherinda 贡献

如上一节「TTL DELETE 的垂直合并」所述，ClickHouse 通过写入彼此独立的[数据 part](https://clickhouse.com/docs/parts)、之后再在后台[合并](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-merge-time-computation)它们，来实现[高插入吞吐](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#storage-layer-concurrent-inserts-are-isolated-from-each-other)。

在很短的时间窗口内创建并合并大量小 part 非常消耗资源，因此[为了最佳性能，插入应当攒批](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)。

攒批可以在客户端做，也可以使用 ClickHouse 的异步插入。

[异步插入](https://clickhouse.com/docs/optimize/asynchronous-inserts)把数据攒批从客户端挪到服务端：insert 语句的数据先写入缓冲区，然后在下次缓冲区刷盘时写入存储，触发条件是超时、累积数据量或插入次数。

![Screenshot 2026-04-06 at 15.02.48.png](https://clickhouse.com/uploads/Screenshot_2026_04_06_at_15_02_48_25984a0ae6.png)

自从我们最早[写博客介绍](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)异步插入以来，我们一直在细化和优化它。

例如，从 24.2 起，异步插入使用[自适应算法](https://clickhouse.com/blog/clickhouse-release-24-02#adaptive-asynchronous-inserts)，根据插入频率自动调整缓冲区刷盘超时。

在 26.1 版本中，我们为带物化视图的异步插入引入了[一致性去重机制](https://clickhouse.com/blog/clickhouse-release-26-01#deduplication-of-asynchronous-inserts-with-materialized-views)。

**而现在，从 26.3 LTS 开始，异步插入默认开启。**

ClickHouse 会自动为小插入攒批，减少频繁写入产生的 part 数量，而大多数用户不需要改任何配置。

> 💡 **译注**：为什么这件事值得单列一条？因为「默认值」决定的是绝大多数部署的实际行为。此前异步插入要显式开 `async_insert=1`，很多人不知道，于是每秒几百次单行写入直接把 part 数量打爆，后台合并追不上，最终触发 `Too many parts`。默认开启意味着**不做任何事也能拿到攒批收益**；反过来说，如果你的写入本来就是大批量（比如每批 10 万行），或者依赖「插入立即可见」的语义，就要显式关掉它——异步插入会让数据在缓冲区停留一小会儿，`SELECT` 不保证马上读到。

## ANTI、SEMI、FULL 的 JOIN 重排序

### 由 Hechem Selmi 贡献

> 「你们什么时候才不再优化 join 性能？」永远不会！

一路走来的不只有异步插入。最近几个月 JOIN 重排序也取得了显著进展（顺带一提，就在上个月我们还[优化](https://clickhouse.com/blog/clickhouse-release-26-02#faster-right-and-full-join)了 RIGHT OUTER 和 FULL OUTER JOIN 的性能）。

### JOIN 重排序入门

快速回顾一下：当多张表做 join 时，join 顺序不影响正确性，但会极大地影响性能。因为不同的 join 顺序会产生数量差异巨大的中间数据。ClickHouse 默认的[基于哈希的 join 算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2)要为每个 join 的一侧在内存中构建结构，因此选一个能让 build 侧输入尽可能小的 join 顺序，对快速、高效的执行至关重要。

### ClickHouse 中 JOIN 重排序的演进

ClickHouse 的 JOIN 重排序在最近几个版本中演进显著：

* 最早引入的是针对两张 join 表的**局部自动 JOIN 重排序**，让优化器能把两张表中较小的那张移到右侧（build 侧），从而减少构建哈希表的开销。（[24.12](https://clickhouse.com/blog/clickhouse-release-24-12#automatic-join-reordering)）

* 随后是**全局自动 JOIN 重排序**，可以高效优化横跨几十张表的复杂 join 图，并**覆盖最常见的几类 join**（inner、outer、cross、semi、anti）。（[25.09](https://clickhouse.com/blog/clickhouse-release-25-09#join-reordering)）

> 这带来了显著提升，例如在一条 TPC-H 示例查询上实现了 [1,450 倍加速和 25 倍内存下降](https://clickhouse.com/blog/clickhouse-release-25-09#benchmarks-tpc-h-results)。

* 为了进一步改善决策质量，ClickHouse 引入了**自动列统计**，使 join 排序的代价估算更准。（[25.10](https://clickhouse.com/blog/clickhouse-release-25-10#automatically-build-column-statistics-for-mergetree-tables)）

* 最后，为 INNER JOIN 加入了更强大的 join 重排序算法（**DPsize**），它探索更大的 join 顺序空间，往往能产出更高效的执行计划。（[25.12](https://clickhouse.com/blog/clickhouse-release-25-12#faster-joins-with-a-more-powerful-join-reordering-algorithm)）

### 现在：覆盖 ClickHouse 支持的所有主要 JOIN 类型

ClickHouse 现在可以重排序**所有主要 [join 类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)**，包括 **ANTI、SEMI 和 FULL** join。

此前重排序仅限于 INNER 与 LEFT/RIGHT join，现在优化器会在所有主要 join 类型上自动选择最高效的 build 侧，产出更好的计划并降低内存占用。

这依赖于表上[已启用统计信息](https://clickhouse.com/blog/clickhouse-release-25-10#automatically-build-column-statistics-for-mergetree-tables)。

## 分桶 Map（Sharded Map）

### 由 Pavel Kruglov 贡献

这个版本不仅引入了对可观测性负载特别有用的「TTL DELETE 的垂直合并」，还改进了 ClickHouse `Map` 数据类型的内部存储，加速了这类负载中常见的访问模式。

### 可观测性负载中的 Map

可观测性数据，例如 [OpenTelemetry（OTEL）事件](https://clickhouse.com/blog/clickhouse-and-open-telemtry)，往往包含大量 [tag](https://opentelemetry.io/docs/languages/dotnet/instrumentation/)。这些 tag 是简单的键值对，为每条被记录的事件提供额外上下文。

由于 tag 本质上是扁平的，它们无法从 [JSON](https://clickhouse.com/docs/sql-reference/data-types/newjson) 这类支持深层嵌套结构的类型中获益。

相反，[Map](https://clickhouse.com/docs/sql-reference/data-types/map) 类型——键值对的集合——天然贴合 tag 的结构。

### 目前 Map 是如何存储的

在 ClickHouse 内部，Map 就是 [Array](https://clickhouse.com/docs/sql-reference/data-types/array)([Tuple](https://clickhouse.com/docs/sql-reference/data-types/tuple)(Key, Value))。下图展示了两行数据插入到一张带 `Map` 类型 `tags` 列的表中时，在磁盘上如何存储。

![Screenshot 2026-04-13 at 17.41.17.png](https://clickhouse.com/uploads/Screenshot_2026_04_13_at_17_41_17_78c89f50f9.png)

如图所示，Map 列在磁盘上存储为两个独立数组：一个包含所有 key，一个包含对应的 value。这两个数组配一个 offsets 文件，把条目映射回它们所属的表行。

### 局限

实践中，查询通常只访问 map 中很小一部分 key。由于 key 和 value 都以普通数组形式存储、没有任何索引，每次查找都要扫描整个数组，导致不必要的数据读取。

### 解决方案

为了解决这个问题，新的存储格式按哈希把 key 分到多个桶（bucket），从而把 map 数据拆成多个子数组。这样一来，访问单个 key（例如 `tags['status']`）只需要读取对应的桶，而不是整列。

> 这显著减少了常见查找模式下需要处理的数据量。

### 写入不受惩罚

重要的是，这个优化不影响插入性能。新数据仍然按现有格式写入，分桶布局是在之后的后台合并中应用的。

下面这张图示意了向一张带 `Map` 类型 `tags` 列的表中做两次插入的过程。

![Screenshot 2026-04-13 at 17.41.46.png](https://clickhouse.com/uploads/Screenshot_2026_04_13_at_17_41_46_9a3d02007a.png)

这张图展示了三个步骤：

**① 插入 → Level 0 part（默认格式）**

每次插入都会创建一个新的[数据 part](https://clickhouse.com/docs/parts)，使用标准 Map 布局：key 和 value 存成两个扁平数组，没有任何分桶。

**② 再插入一次 → 又一个 Level 0 part**

第二次插入产生另一个同样格式的 part。在这个阶段，所有 map 数据仍然以完整的 key 数组和 value 数组存储。

此时访问单个 key 需要扫描整个数组，但这通常**不是问题，因为 Level 0 的 part 都很小**。

**③ 后台合并 → 分桶的 Map 存储**

在下一次[后台合并](https://clickhouse.com/docs/merges)中，ClickHouse 重新组织 Map 数据，把 key 按哈希拆到多个桶里。每个桶把一部分 key 及其对应的 value 存在更小的数组中。

当访问 `tags['status']` 这样的 key 时，ClickHouse 用 key 的哈希定位到对应的桶（例如 `bucket 3`），只读取这些数组，从而显著减少需要扫描的数据量。

### 性能影响

实践中，视 map 大小不同，单键查找快 2–49 倍。

### 配置

这一行为由新的 [`map_serialization_version`](https://clickhouse.com/docs/operations/settings/merge-tree-settings#map_serialization_version) MergeTree 设置控制，取值为 `with_buckets`；[`max_buckets_in_map`](https://clickhouse.com/docs/operations/settings/merge-tree-settings#max_buckets_in_map) 指定数据最多被切成多少个桶（默认 `32`）。

更多设置可以进一步控制具体布局。上面图中的分桶结构就来自下面的配置：

* map_serialization_version_for_zero_level_parts = 'basic'
* map_serialization_version = 'with_buckets'
* max_buckets_in_map = 3
* map_buckets_strategy = 'const'
* map_buckets_min_avg_size = 0.

---

## 总结

- **异步插入的改变最值得先确认**：26.3 LTS 起默认开启，如果你的写入本来就是大批量、或者依赖插入后立即可读，记得显式关掉；反之什么都不做就能避开小 part 堆积。
- **`MATERIALIZED` CTE 是「按引用次数换收益」**：同一个 CTE 被引用多次时收益最大（示例里 2.6 秒 → 1.2 秒、1.50 GiB → 87 MiB），只引用一次时基本没有好处，还会多一次临时表写入。
- **TTL DELETE 与分桶 Map 都是可观测性场景的定向优化**：前者让宽表的 TTL 清理走垂直合并（`vertical_merge_optimize_ttl_delete` 默认开），后者让单个 tag 查询只读一个桶；两者都在后台合并里落地，不改变写入路径。
- **JOIN 重排序要看到效果，得先有统计**：ANTI / SEMI / FULL 的 build 侧选择依赖 25.10 引入的自动列统计，没有统计时优化器只能退回到基于启发式的判断。
- **WebAssembly UDF 仍属实验**：需要服务端开 `allow_experimental_webassembly_udf` 并用 Wasmtime 作为引擎，适合把重计算逻辑搬进沙箱，但目前不适合当作稳定依赖。
