# ClickHouse 与「十亿行挑战」

> 原文标题：ClickHouse and The One Billion Row Challenge
> 原文链接：https://clickhouse.com/blog/clickhouse-one-billion-row-challenge
> 发布日期：2024-01-22
> 原文作者：Dale McDiarmid

---

## 核心要点

- 面对 Gunnar Morling 提出的「1BRC」挑战——从 13GB 文本文件里算出 413 个气象站的最低／平均／最高温度——ClickHouse Local 只用一条 SQL 就在 8 核 32GB 的 CCX33 上跑出 **19.9 秒**，而 Java 基线在同一档硬件上要约 **2 分 59 秒**。
- 最有效的单点优化是**跳过 CSV 解析器**：数据本身不用转义，改用 `LineAsString` 逐行读、再用 `substringIndex` 按 `;` 切列，耗时从 27.6 秒降到 19.9 秒。
- 生成 10 亿行测试数据这一步，用 `INSERT INTO FUNCTION file` 加 Box–Muller 变换复刻原文的高斯采样，只要 **57.9 秒**，比原版 Java 工具（395.9 秒）快 6.8 倍。
- 「先导入表再查」在这个场景下没有收益：导入本身 21.2 秒 + 查询 3.0 秒，合计超过 19.9 秒，因为它本质上是第二次扫描数据。
- 用物化视图在插入时预聚合成 `AggregatingMergeTree`，查询只要 **0.014 秒**，但插入耗时 26.6 秒——把延迟挪到写入端，总量上仍然打不过直接扫文件的方案。
- 结论很克制：ClickHouse Local 不是这个挑战的最快解，但它用几行 SQL 就达到了同一数量级，且顺带获得了一个可对数据做任意查询的表。

## 导读

这是一篇「参赛记」：Decodable 的 Gunnar Morling 在 2024 年 1 月发起 1BRC 挑战，要求用 Java 读取 10 亿行温度数据并按气象站聚合。ClickHouse 团队的回应没有停在「我们更快」上，而是把每一档优化都拆开量化了：为什么不用 CSV 解析器能省 8 秒，为什么先导入表反而更慢，为什么物化视图把查询压到 0.014 秒却仍然输。读完你能拿到的不只是几个跑分数字，还有一套「在文件分析场景里逐层挤压扫表成本」的具体手法，以及关于 `randNormal` 使用限制、`CustomSeparated` 输出格式构造这类冷知识。

---

本月早些时候，来自 Decodable 的 [Gunnar Morling](https://www.linkedin.com/in/gunnar-morling-2b44b7229/) 为 1 月发起了一项挑战，并引起了大量关注——写一个 Java 程序，从一个 10 亿行的文本文件中读取温度测量值，并按气象站计算最低、平均和最高温度。虽然我们远不是 Java 专家，但作为一家既热爱大数据又热爱速度测试的公司，我们觉得应该组织一个 ClickHouse 的官方回应！

> 虽然原始挑战限定用 Java，Gunnar 已经开了一个 [「Show & Tell」](https://github.com/gunnarmorling/1brc/discussions/categories/show-and-tell) 的 GitHub discussion，允许更广泛的技术方案参与。我们也想感谢社区——他们[同样提交了回应](https://github.com/gunnarmorling/1brc/discussions/80)。

## 遵守规则

在回应这个挑战时，我们尽量保持在[原始挑战](https://github.com/gunnarmorling/1brc#rules-and-limits)的精神之内。因此，我们把任何处理时间或数据加载时间都计入了最终成绩。举例来说，如果只报告数据已加载进表之后的查询响应时间、而不计插入耗时，感觉有点像……嗯，作弊 :)

Gunnar 的测试在 [Hetzner AX161](https://www.hetzner.com/dedicated-rootserver/ax161) 上进行，执行限制在 8 核。尽管我很想为一场互联网挑战专门采购一台裸金属服务器，但最后还是觉得这有点过于奢侈。为了尽量可比，我们的例子使用了一台 Hetzner 虚拟实例（独占 CPU）CCX33，8 核 32GB 内存。尽管是虚拟实例，这些实例用的是较新的 AMD EPYC-Milan（Zen3 架构）处理器——比 Hetzner AX161 提供的 AMD EPYC-Rome 7502P 更新。

## 生成（或者干脆下载）数据

用户可以按原始说明[生成这 10 亿行数据集](https://github.com/gunnarmorling/1brc#running-the-challenge)。这需要 Java 21，并需要执行几条命令。

_写这篇文章的过程中，我发现 [sdkman](https://sdkman.io/jdks)，它可以简化 Java 的安装，适合那些当前没有 Java 环境的读者。_

不过，生成这个 13GB 的 `measurements.txt` 文件相当慢：

```bash
# clone and build generation tool. Output omitted.
git clone git@github.com:gunnarmorling/1brc.git
./mvnw clean verify
./create_measurements.sh 1000000000

Created file with 1,000,000,000 measurements in 395955 ms
```

出于好奇 ClickHouse Local 生成这个文件能有多快，我们看了[源码](https://github.com/gunnarmorling/1brc/blob/main/src/main/java/dev/morling/onebrc/CreateMeasurements.java#L30)。气象站列表及其平均温度被编译进了代码里，随机点则通过对[均值和方差均为 10](https://github.com/gunnarmorling/1brc/blob/main/src/main/java/dev/morling/onebrc/CreateMeasurements.java#L29-L32) 的高斯分布采样产生。把原始气象站数据导出成 CSV 放到 S3 上，我们就能用 `INSERT INTO FUNCTION FILE` 复刻这套逻辑。注意这里用 `s3` 函数把气象站数据读进一个 CTE，再用随机函数对结果采样。

```sql
INSERT INTO FUNCTION file('measurements.csv', CustomSeparated)
WITH (
	SELECT groupArray((station, avg)) FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/1brc/stations.csv')
) AS averages
SELECT
    	averages[floor(randUniform(1, length(averages)))::Int64].1 as city,
    	round(averages[floor(randUniform(1, length(averages)))::Int64].2 + (10 * SQRT(-2 * LOG(randCanonical(1))) * COS(2 * PI() * randCanonical(2))), 2) as temperature
FROM numbers(1_000_000_000)
SETTINGS format_custom_field_delimiter=';', format_custom_escaping_rule='Raw'

0 rows in set. Elapsed: 57.856 sec. Processed 1.00 billion rows, 8.00 GB (17.28 million rows/s., 138.27 MB/s.)
Peak memory usage: 36.73 MiB.
```

快了 6.8 倍，看起来值得分享一下！

> 有经验的 ClickHouse 用户在这里可能会想到 [`randNormal`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions#randnormal) 函数。遗憾的是它目前要求均值和方差必须是常量。因此我们改用 [`randCanonical`](https://clickhouse.com/docs/en/sql-reference/functions/random-functions#randcanonical) 函数，用它通过 [Box–Muller 变换](https://en.wikipedia.org/wiki/Box%E2%80%93Muller_transform)对高斯分布采样。

另一种选择是，读者可以直接从[这里](https://datasets-documentation.s3.eu-west-3.amazonaws.com/1brc/measurements.txt.gz)下载我们生成好文件的 gzip 压缩版本 :)

## 只用 ClickHouse Local

许多用户熟悉的是部署在服务器上作为实时数据仓库的 ClickHouse，但它也可以作为本地二进制程序「ClickHouse Local」使用，用来对文件做即席数据分析。自从我们[一年多前的博客介绍了这个用法](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local)以来，这已经成为 ClickHouse 越来越流行的应用方式。

ClickHouse Local 有控制台模式（运行 `clickhouse local` 进入），可以建表并得到交互式的查询反馈；也有一个为脚本和外部工具集成而设计的命令行接口。我们用后者来采样 `measurements.txt`。设置 `format_csv_delimiter=';'` 可以指定 CSV 文件的分隔符。

```bash
clickhouse local --query "SELECT city, temperature FROM file('measurements.txt', CSV, 'city String, temperature DECIMAL(8,1)') LIMIT 5 SETTINGS format_csv_delimiter=';'"
Mexicali    44.8
Hat Yai    29.4
Villahermosa    27.1
Fresno    31.7
Ouahigouya    29.3
```

计算每个城市温度的最小、最大和平均值只需要一个简单的 `GROUP BY` 查询。我们用 `-t` 确保包含计时信息。挑战要求输出成特定格式：

```bash
{Abha=-23.0/18.0/59.2, Abidjan=-16.2/26.0/67.3, Abéché=-10.0/29.4/69.0, Accra=-10.1/26.4/66.4, Addis Ababa=-23.7/16.0/67.0, Adelaide=-27.8/17.3/58.5, ...}
```

为了得到这个格式，我们可以使用 [CustomSeparated](https://clickhouse.com/docs/en/sql-reference/formats#format-customseparated) 输出格式和 [format](https://clickhouse.com/docs/en/sql-reference/table-functions/format) 函数。这样就避免了使用 `groupArray` 这类会把多行折叠成单行的函数。下面的例子用的是 ClickHouse Local 的控制台模式。

```sql
SELECT format('{}={}/{}/{}', city, min(temperature), round(avg(temperature), 2), max(temperature))
FROM file('measurements.txt', CSV, 'city String, temperature DECIMAL(8,1)')
GROUP BY city
ORDER BY city ASC
FORMAT CustomSeparated
SETTINGS
  format_custom_result_before_delimiter = '{',
  format_custom_result_after_delimiter = '}',
  format_custom_row_between_delimiter = ', ',
  format_custom_row_after_delimiter = '',
  format_csv_delimiter = ';'

{Abha=-34.6/18/70.3, Abidjan=-22.8/25.99/73.5, Abéché=-25.3/29.4/80.1, Accra=-25.6/26.4/76.8, Addis Ababa=-38.3/16/67, Adelaide=-33.4/17.31/65.5, …}

413 rows in set. Elapsed: 27.671 sec. Processed 1.00 billion rows, 13.79 GB (36.14 million rows/s., 498.46 MB/s.)
Peak memory usage: 47.46 MiB.
```

27.6 秒是我们的基线。作为对比，Java 基线在同一硬件上要花将近 3 分钟。

```bash
./calculate_average_baseline.sh

real    2m59.364s
user    2m57.511s
sys    0m3.372s
```

## 提升性能

我们可以通过观察到一个事实来改进上面的性能：我们的 CSV 文件不使用值转义。因此 CSV 读取器是不必要的——我们可以简单地把每一行当作字符串读取，再用分隔符 `;` 取对应的子串。

```sql
SELECT format('{}={}/{}/{}', city, min(temperature), round(avg(temperature), 2), max(temperature))
FROM
(
	SELECT
    	substringIndex(line, ';', 1) AS city,
   	substringIndex(line, ';', -1)::Decimal(8, 1) AS temperature
	FROM file('measurements.txt', LineAsString)
)
GROUP BY city
ORDER BY city ASC FORMAT CustomSeparated
SETTINGS
  format_custom_result_before_delimiter = '{',
  format_custom_result_after_delimiter = '}',
  format_custom_row_between_delimiter = ', ',
  format_custom_row_after_delimiter = '',
  format_csv_delimiter = ';'

413 rows in set. Elapsed: 19.907 sec. Processed 1.00 billion rows, 13.79 GB (50.23 million rows/s., 692.86 MB/s.)
Peak memory usage: 132.20 MiB.
```

这把执行时间压到了 20 秒以内！

{{< figure src="/images/posts/clickhouse/blog-0296-clickhouse-one-billion-row-challenge/01-flow.svg" caption="ClickHouse Local 的 1BRC 处理链路：用 LineAsString 绕过 CSV 解析器，按 ; 切列后 GROUP BY 聚合，最后用 CustomSeparated 直接产出挑战要求的 {city=min/avg/max, ...} 格式。" >}}

## 测试其他方案

我们的 ClickHouse Local 方案对整个文件做了一次完整的线性扫描。另一种思路是先把文件导入表中，再对表跑查询。不出意外，这没有带来什么实际收益，因为查询本质上是第二次扫描数据。加载加查询的总耗时因此超过了 19 秒。

```sql
CREATE TABLE weather
(
	`city` String,
	`temperature` Decimal(8, 1)
)
ENGINE = Memory

INSERT INTO weather SELECT
	city,
	temperature
FROM
(
	SELECT
    	splitByChar(';', line) AS vals,
    	vals[1] AS city,
    	CAST(vals[2], 'Decimal(8, 1)') AS temperature
	FROM file('measurements.txt', LineAsString)
)

0 rows in set. Elapsed: 21.219 sec. Processed 1.00 billion rows, 13.79 GB (47.13 million rows/s., 650.03 MB/s.)
Peak memory usage: 26.16 GiB.

SELECT
	city,
	min(temperature),
	avg(temperature),
	max(temperature)
FROM weather
GROUP BY city
ORDER BY city ASC
SETTINGS max_threads = 8
413 rows in set. Elapsed: 2.997 sec. Processed 970.54 million rows, 20.34 GB (323.82 million rows/s., 6.79 GB/s.)
Peak memory usage: 484.27 KiB.
```

> 注意这里我们用 Memory 表而不是经典的 MergeTree。考虑到数据集能装进内存、查询里也没有过滤条件（因此无法从 MergeTree 的稀疏索引中获益），我们可以用这种引擎类型来避免 I/O。

上面的方案有一个明显的好处：数据一旦进表，用户就可以对它发起任意查询。

最后，如果计算最小、最大和平均值的这条目标查询性能仍然不够，我们可以借助[物化视图](https://clickhouse.com/blog/using-materialized-views-in-clickhouse)把这项工作挪到插入时完成。在这种情况下，物化视图 `weather_mv` 会在数据插入时计算统计量。更具体地说，我们之前那条聚合查询会在每个插入的数据块上执行，结果（实际是[聚合状态](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction)）通过 [AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree) 表引擎写入目标表 `weather_results`。在该表上查询会利用结果已预先计算好的事实，从而显著加快执行。

作为一项优化，接收数据的 `weather` 表可以使用 Null 引擎。这会让行被丢弃，从而节省内存。

```sql
CREATE TABLE weather
(
    `city` String,
    `temperature` Decimal(8, 1)
)
ENGINE = Null

CREATE TABLE weather_results(
	city String,
	max AggregateFunction(max, Decimal(8, 1)),
	min AggregateFunction(min, Decimal(8, 1)),
	avg AggregateFunction(avg, Decimal(8, 1))
) ENGINE = AggregatingMergeTree ORDER BY tuple()

CREATE MATERIALIZED VIEW weather_mv TO weather_results
AS SELECT city, maxState(temperature) as max, minState(temperature) as min, avgState(temperature) as avg
FROM weather
GROUP BY city

INSERT INTO weather SELECT
	city,
	temperature
FROM
(
	SELECT
    	splitByChar(';', line) AS vals,
    	vals[1] AS city,
    	CAST(vals[2], 'Decimal(8, 1)') AS temperature
	FROM file('measurements.txt', LineAsString)
)

0 rows in set. Elapsed: 26.569 sec. Processed 2.00 billion rows, 34.75 GB (75.27 million rows/s., 1.31 GB/s.)
```

对 `weather_results` 的后续查询需要用到 `merge-` 系列函数来合并聚合状态。

```sql
SELECT format('{}={}/{}/{}', city, minMerge(min), round(avgMerge(avg), 2), maxMerge(max))
FROM weather_results
GROUP BY city
ORDER BY city ASC
FORMAT CustomSeparated
SETTINGS format_custom_result_before_delimiter = '{', format_custom_result_after_delimiter = '}', format_custom_row_between_delimiter = ', ', format_custom_row_after_delimiter = '', format_csv_delimiter = ';'

413 rows in set. Elapsed: 0.014 sec.
```

这样我们得到了一个名义上的执行时间，这个数字也被[其他实验](https://github.com/gunnarmorling/1brc/discussions/244)报告过。然而，把它和 26 秒的加载时间加在一起，我们仍然打不过那条简单的 ClickHouse Local 查询。

> 💡 **译注**：这几种方案的差别，本质上是**把成本放在扫描的哪一侧**。ClickHouse 的 `GROUP BY` 之所以能做到 3 秒扫完 10 亿行，靠的是向量化执行加多线程并行——但并行不减少总 I/O，只压缩单位字节的 CPU 成本。物化视图把计算挪到插入端，看起来「查询免费」，可插入时同样要读一遍全文并多写一份 `AggregatingMergeTree`（注意 2.00 billion rows / 34.75 GB，正是因为它写了两遍）。所以当目标是「一次性得到答案」时，预聚合永远赢不了单次扫描；它只在「反复查询同一批数据」时才回本。这也是文章最后诚实地承认打不过简单方案的原因。

## 结论

我们把对十亿行挑战的回应正式化了。我们证明了 ClickHouse Local 在与挑战规则可比的硬件上，用大约 19 秒解决了这个问题。虽然它无法与那些专用解法竞争，但它只需要几行 SQL。我们也想借此机会感谢 Gunnar 在这场挑战中投入的思考与时间。

## 总结

- 单条 `clickhouse local` 查询就能在 8 核 32GB 上以 19.9 秒完成 13GB / 10 亿行的按站聚合，约为同硬件 Java 基线的 1/9。
- 最有价值的单项优化是绕过 CSV 解析器：`LineAsString` + `substringIndex` 省掉 7.8 秒（27.6 → 19.9），前提是数据本身不需要转义的引号和换行。
- 「先入库再查」在本场景没有意义——多花一次全量扫描，还要 26GiB 内存；它的价值只在于之后能对数据做任意即席查询。
- 物化视图 + `AggregatingMergeTree` 能把查询压到 0.014 秒，但写入要 26.6 秒且数据被处理两遍，只在「同一结果被反复查询」时才划算。
- 两个实用冷知识：`randNormal` 目前要求均值和方差为常量，需要变参数高斯采样时用 `randCanonical` 加 Box–Muller 变换；`CustomSeparated` 加 `format()` 函数可以直接把结果集拼成自定义的嵌套文本格式，不必用 `groupArray` 折叠成单行。
- 边界要说清楚：这是「几行 SQL 换一个数量级」的演示，不是对 1BRC 榜单纯粹性能的挑战；真正的冠军解仍是针对数据格式手写的并行程序。
