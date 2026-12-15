# ClickHouse 26.10 发布：函数组合运算符、LATERAL JOIN 与列缓存

> 原文标题：ClickHouse release 26.10
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-10
> 发布日期：2026-11-06
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.10 包含 **104** 个新功能、**225** 项性能优化、**739** 个 bug 修复。
- 新增函数组合运算符 `|`：`arrayMap(lower | domainWithoutWWW | upper, urls)` 与嵌套 lambda 等价，`EXPLAIN SYNTAX` 可验证它被改写成嵌套表达式，运行行为完全一致。
- `IN` 子查询的集合可以落盘（`max_bytes_before_external_set`）：同一查询在 512 MiB 上限下从 OOM 变为 **3.185 秒 / 203.11 MiB**。
- `GROUP BY` 的 Top-K 动态过滤扩展到聚合查询并可用主键跳 granule，读取行数减少约 **94%**（3,045 万 → 173 万）；`LowCardinality` 多列分组提速约 **30%**。
- 实验性列缓存（`use_columns_cache`）缓存反序列化后的列数据，同一查询从 32–34 ms 降到 12 ms，3,718 个 granule 全部命中缓存。
- 其他：`LATERAL JOIN`、任意 `ON` 条件的 JOIN、`Freeform` 输入格式、SQLite 导入导出、扫描期字符串过滤（峰值内存从约 129 MiB 降到 2.54 MiB，降幅约 **98%**）、`sql_compatible_division_for_integers`、行数配额 `written_rows`。

## 导读

26.10 的四条线彼此独立但都指向同一件事：让 SQL 写起来更顺、跑起来更省。函数组合运算符把嵌套 lambda 摊平成管道，是可读性收益；任意 `ON` 条件的 JOIN 与 `LATERAL JOIN` 补上了此前需要应用侧拼 SQL 才能表达的查询形状——代价是前者可能退化成 cross join。性能侧最值得关注的是列缓存：它缓存的是**解码后的列数据**而不是查询结果，所以多个不同查询读同一列都能受益，这与 query cache / query condition cache 的语义完全不同。Top-K 动态过滤与 `IN` 子查询落盘则延续了「用已有信息提前停止」和「用磁盘换内存」两条老路。使用提醒：列缓存目前只支持 wide part，`LATERAL JOIN` 与列缓存都还是实验特性。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 26.10 版本包含 104 个新功能 🎃、225 项性能优化 🍂、739 个 bug 修复 🦉。

本次发布带来了让 SQL 更易读的函数组合、更灵活的 JOIN 条件，以及处理文本和 SQLite 文件的新方式。

我们还有更快的 `GROUP BY` 查询、`IN` 子查询的磁盘落盘，以及一个实验性的列缓存——它让同一份数据的重复读取不必再反序列化。

## 新贡献者

特别欢迎 26.10 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*ARON, Aarav, Abdullah Kaya, Akanshaak, Aleh Strakachuk, Aleksandr Efimov, Alexey Sitnikov, Andrea Debernardi, Andrew Wilkins, Angelica Ismailos, Armin Braun, Arvind Kumar, Ashish Choubey, Azarudeen Shariff A, Azhar Izzannada E, Bentsi Leviav, Chester, Craig Ringer, David Rolfe, Denis Voytyuk, Dimitri König, Frank Denis, Fábio Neves, GON, Gheorghe Pucea, Ilias, Ilias Aberkane, Javier G. Sogo, Jay Pokale, Jaysurya Ray, Jonathan Ackerman, Knut-Aage-Hofseth, Krithika Balagurunathan, LeeTeng2001, LyJacky, Maksim Andreev, Mike Lewis, Mishalski, Mohammed Sohail, Nick Akey, Oleg Milanov, Prince Maurya, RJ, Ray Winkelman, Rion Bora, Sam Wolfberg, Shahzeb Ali, Thomas Sileghem, Tom Alard, Unamed, Uwez Khan, Vadim Lopatin, Vector, Vitaly Pryakhin, Vlad, VrtxOmega, Zach Rippas, ZainnQureshii, ajay tomar, amogiska, antonioscaramuzzino, arc1999, artemkulyk, awss, azharizz, bentsileviav, bisht2050, clickgapai, comino, dhruvtaneja-ch, dosedaf, erezrokah, gonappuccino, jacky, linjiayu1025-collab, namtran1812, seva-potapov, sunliqiang, superdiaodiao, tianhui-fu, tridao, turbolytics, turbolytics.io, ultrabig, vector524*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=k30ikPXNpTQ)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.10)。

## 函数组合运算符

### 由 Ivan Esipov 和 Alexey Milovidov 贡献

如果你用过 ClickHouse 的高阶函数，比如 [`arrayMap`](https://clickhouse.com/docs/reference/functions/regular-functions/array-functions#arrayMap) 和 [`arrayFilter`](https://clickhouse.com/docs/reference/functions/regular-functions/array-functions#arrayFilter)，就会知道传进去的 lambda 很快就会变成层层嵌套的函数调用。ClickHouse 26.10 增加了[函数组合运算符](https://clickhouse.com/docs/reference/operators#function-composition-operator)，也就是说我们现在可以用 `|` 运算符把函数串成管道，让这些 lambda 更易读。

我们从一些 URL 里提取站点名，对比两种写法。要做的是：把 URL 转小写、去掉 `www` 前缀、取第一个有效子域，然后转大写。

```sql
WITH [
    'https://WWW.ClickHouse.com/docs',
    'https://GitHub.com/ClickHouse/ClickHouse',
    'https://www.anthropic.com/news'
] AS urls
SELECT
    arrayMap(x -> upper(firstSignificantSubdomain(domainWithoutWWW(lower(x)))), urls) AS with_lambda,
    arrayMap(lower | domainWithoutWWW | firstSignificantSubdomain | upper, urls) AS with_composition
FORMAT Vertical;
```

```text
Row 1:
──────
with_lambda:      ['CLICKHOUSE','GITHUB','ANTHROPIC']
with_composition: ['CLICKHOUSE','GITHUB','ANTHROPIC']
```

两列结果相同，但组合写法读起来更像一串步骤。这里的每个函数都可以只传入被传递的那个值，所以我们不需要说明它该放到哪。

要给函数传额外参数，用 `_` 标记管道值的位置。例如 `substring(_, 1, 3)` 取传入字符串的前三个字符：

```sql
WITH ['ClickHouse', 'Anthropic', 'OpenAI'] AS companies
SELECT
    arrayMap(x -> substring(upper(x), 1, 3), companies) AS with_lambda,
    arrayMap(upper | substring(_, 1, 3), companies) AS with_composition
FORMAT Vertical;
```

```text
Row 1:
──────
with_lambda:      ['CLI','ANT','OPE']
with_composition: ['CLI','ANT','OPE']
```

高阶函数还可以接收多个等长数组，按位置逐个处理。这种情况下，用 `_1` 表示第一个数组的元素、`_2` 表示第二个数组的对应元素，依此类推。我们来算订单的行小计——把每个单价乘以数量，再把结果格式化成价格：

```sql
WITH
    [49.99, 189.00, 19.50] AS prices,
    [2, 1, 4] AS quantities
SELECT
    arrayMap(multiply(_1, _2) | toString | concat('$', _), prices, quantities) AS line_totals;
```

```text
┌─line_totals─────────────┐
│ ['$99.98','$189','$78'] │
└─────────────────────────┘
```

占位符也可以单独使用，不加 `|`，作为写 lambda 的更短方式。例如 `_1 * _2` 与 `(price, quantity) -> price * quantity` 等价，如下例所示：

```sql
WITH
    ['Keyboard', 'Monitor', 'Mouse'] AS products,
    [49.99, 189.00, 19.50] AS prices,
    [2, 1, 4] AS quantities
SELECT
    arrayMap(_1 * _2, prices, quantities) AS line_totals,
    arrayMap(concat(_1, ' x', toString(_2)), products, quantities) AS order_lines
FORMAT Vertical;
```

```text
Row 1:
──────
line_totals: [99.98,189,78]
order_lines: ['Keyboard x2','Monitor x1','Mouse x4']
```

在底层，ClickHouse 在查询分析阶段就把这条管道变成普通 lambda。把 [`EXPLAIN SYNTAX`](https://clickhouse.com/docs/reference/statements/explain#explain-syntax) 配上 `run_query_tree_passes = 1` 就能看到——它显示分析器改写后的查询：

```sql
EXPLAIN SYNTAX run_query_tree_passes = 1
SELECT arrayMap(
    lower | domainWithoutWWW | firstSignificantSubdomain | upper,
    ['https://WWW.ClickHouse.com/docs']
) AS sites;
```

```text
SELECT arrayMap(lambda(tuple(__composed_arg_1), upper(firstSignificantSubdomain(domainWithoutWWW(lower(__composed_arg_1))))), _CAST(['https://WWW.ClickHouse.com/docs'], 'Array(String)')) AS sites
FROM system.one AS __table1
```

`|` 链条已经变成一个和我们最初写法相同的嵌套表达式 lambda，所以两种写法运行方式完全一样，你可以挑自己喜欢的那种。

> 💡 **译注**：这条语法的收益纯粹在「读」，不在「跑」——`EXPLAIN SYNTAX` 已经把底牌摊开了：分析器把管道直接改写成嵌套 lambda，因此没有任何运行期差别，也不存在性能取舍。真正值得留意的是 `_`、`_1`、`_2` 的语义：`_` 是单值管道里的「那个值」，`_1`/`_2` 是多数组按位置处理的第 N 个数组元素。它们既是组合管道里的占位符，也可以脱离管道单独当作 lambda 简写，所以迁移旧代码时可以两种写法混用，按可读性取舍即可。

## 插入行数的配额

### 由 Alexey Milovidov 贡献

[配额](https://clickhouse.com/docs/reference/statements/create/quota)让你限制用户在给定时间区间内能做的事情。ClickHouse 26.10 增加了 `written_rows` 计数器，于是你可以按用户写入的行数来限制摄取量。

我们建一张表和一个 `ingest` 用户，每分钟最多写 100,000 行、最多 250 次插入：

```sql
CREATE TABLE events (id UInt64)
ORDER BY id;
```

```sql
CREATE USER ingest IDENTIFIED WITH no_password;
GRANT INSERT, SELECT ON default.events TO ingest;
```

```sql
CREATE QUOTA ingest_limit
FOR INTERVAL 1 minute MAX written_rows = 100000, query_inserts = 250
TO ingest;
```

第一次插入 60,000 行顺利通过：

```sql
INSERT INTO events
SELECT number
FROM numbers(60000);
```

但如果我们在一分钟内再跑一次同样的插入，就会超限：

```text
Received exception:
Code: 201. DB::Exception: Quota for user `ingest` for 60s has been exceeded: written_rows = 120000/100000. Interval will end at 2026-10-23 14:00:00. Name of quota template: `ingest_limit`. (QUOTA_EXCEEDED)
```

被拒绝的插入不写入任何数据，所以表里仍然是 60,000 行。和其他配额一样，你可以在 [`system.quotas_usage`](https://clickhouse.com/docs/reference/system-tables/quotas_usage) 里看到每个用户离上限还有多远：

```sql
SELECT quota_name, written_rows, max_written_rows, query_inserts, max_query_inserts
FROM system.quotas_usage
WHERE quota_name = 'ingest_limit'
FORMAT Vertical;
```

```text
Row 1:
──────
quota_name:        ingest_limit
written_rows:      120000
max_written_rows:  100000
query_inserts:     2
max_query_inserts: 250
```

## 新的 Array 与 Map 函数

### 由 Minh Vu、Jimmy Aguilar Mena、UnamedRus 和 Alexey Milovidov 贡献

26.10 还带来了一批处理数组和 map 的新函数。

[`arrayMinIndex`](https://clickhouse.com/docs/reference/functions/regular-functions/array-functions#arrayMinIndex) 和 [`arrayMaxIndex`](https://clickhouse.com/docs/reference/functions/regular-functions/array-functions#arrayMaxIndex) 返回最小和最大元素的位置，可选地先对每个元素应用一个 lambda。[`arrayRemoveAt`](https://clickhouse.com/docs/reference/functions/regular-functions/array-functions#arrayRemoveAt) 删除给定位置上的元素，负值位置从末尾往前数。

看它们在一些小数组上各自返回什么：

```sql
WITH [2,5,10,9,7] AS values

SELECT
    arrayMinIndex(values) AS min_index,
    arrayMaxIndex(values) AS max_index,
    arrayMaxIndex(x -> length(x), ['a', 'abc', 'ab', 'abcd']) AS longest_index,
    arrayRemoveAt(values, 2) AS remove_second,
    arrayRemoveAt(values, -1) AS remove_last
FORMAT Vertical;
```

```text
Row 1:
──────
min_index:     1
max_index:     3
longest_index: 4
remove_second: [2,10,9,7]
remove_last:   [2,5,10,9]
```

> ClickHouse 的数组索引从 1 开始，所以数组里第一个位置上的最小值 `2` 的索引是 `1`。

接着我们可以把结果直接传进另一个数组去取对应的值。下面的例子里，我们找出这一周最冷和最暖的日子，然后把周五从列表里去掉：

```sql
WITH
    ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'] AS days,
    [18.5, 21.2, 16.9, 24.3, 22.0] AS temps
SELECT
    days[arrayMinIndex(temps)] AS coldest,
    days[arrayMaxIndex(temps)] AS warmest,
    arrayRemoveAt(days, -1) AS without_friday;
```

```text
┌─coldest─┬─warmest─┬─without_friday────────────┐
│ Wed     │ Thu     │ ['Mon','Tue','Wed','Thu'] │
└─────────┴─────────┴───────────────────────────┘
```

对 map 而言，[`mapRemove`](https://clickhouse.com/docs/reference/functions/regular-functions/tuple-map-functions#mapRemove) 删除一个键，[`mapEntries`](https://clickhouse.com/docs/reference/functions/regular-functions/tuple-map-functions#mapEntries) 把键值对作为元组数组返回，[`mapContainsKeyValue`](https://clickhouse.com/docs/reference/functions/regular-functions/tuple-map-functions#mapContainsKeyValue) 检查 map 是否包含特定的键值对：

```sql
WITH map('env', 'prod', 'region', 'eu-west-1', 'team', 'payments') AS labels
SELECT
    mapRemove(labels, 'team') AS without_team,
    mapEntries(labels) AS entries,
    mapContainsKeyValue(labels, 'env', 'prod') AS is_prod
FORMAT Vertical;
```

```text
Row 1:
──────
without_team: {'env':'prod','region':'eu-west-1'}
entries:      [('env','prod'),('region','eu-west-1'),('team','payments')]
is_prod:      1
```

`mapContainsKeyValue` 还能利用[文本索引](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/textindexes)，这让你在行数很多时按标签过滤快得多。

最后，[`-Map` 组合器](https://clickhouse.com/docs/reference/functions/aggregate-functions/combinators#-map)不再需要 `Map` 列了。你可以把键作为最后一个参数传入，这样就很容易直接从行里按 key 聚合：

```sql
SELECT
    sumMap(views, country) AS views_by_country,
    argMaxMap(page, views, country) AS top_page_by_country
FROM VALUES('country String, page String, views UInt32',
    ('UK', '/docs', 120), ('UK', '/blog', 340),
    ('US', '/docs', 910), ('US', '/pricing', 450),
    ('DE', '/blog', 75));
```

```text
┌─views_by_country─────────────┬─top_page_by_country──────────────────────┐
│ {'DE':75,'UK':460,'US':1360} │ {'DE':'/blog','UK':'/blog','US':'/docs'} │
└──────────────────────────────┴──────────────────────────────────────────┘
```

## SQL 兼容的整数除法

### 由 Ilya Yatsishin 贡献

在 ClickHouse 里，一个整数除以另一个整数一直返回浮点数，所以 `7 / 2` 得到 `3.5`。而 PostgreSQL、SQL Server 和 SQLite 都会把它截断成 `3`。

Alexey 在发布电话会上的看法是 ClickHouse 是对的、其他人都错了。但如果你正在从别的数据库迁移查询、需要它们以同样的方式「错」，现在有一个设置可以做到。这是默认行为：

```sql
SELECT 7 / 2, -7 / 2, 7 / 2.0, toTypeName(7 / 2);
```

```text
┌─divide(7, 2)─┬─divide(-7, 2)─┬─divide(7, 2.)─┬─toTypeName(divide(7, 2))─┐
│          3.5 │          -3.5 │           3.5 │ Float64                  │
└──────────────┴───────────────┴───────────────┴──────────────────────────┘
```

如果你更喜欢 PostgreSQL 的做法，可以启用 [`sql_compatible_division_for_integers`](https://clickhouse.com/docs/reference/settings/session-settings/other#sql_compatible_division_for_integers)：

```sql
SET sql_compatible_division_for_integers = 1;

SELECT 7 / 2, -7 / 2, 7 / 2.0, toTypeName(7 / 2);
```

```text
┌─divide(7, 2)─┬─divide(-7, 2)─┬─divide(7, 2.)─┬─toTypeName(divide(7, 2))─┐
│            3 │            -3 │           3.5 │ UInt8                    │
└──────────────┴───────────────┴───────────────┴──────────────────────────┘
```

结果向零截断并保持整数类型，而除以浮点数仍然得到浮点数。开启该设置后，除以零会抛错而不是返回 `inf`：

```sql
SET sql_compatible_division_for_integers = 1;

SELECT 1 / 0;
```

```text
Received exception:
Code: 153. DB::Exception: Division by zero: In scope SELECT divideExact(1, 0) AS `divide(1, 0)`. (ILLEGAL_DIVISION)
```

该设置默认关闭。视图和其他已存储的定义保留它们创建时的除法行为，所以开启它不会改变既有视图的结果。

## IN 子查询可以落盘

### 由 Nihal Z. Miaji 贡献

当我们用 `IN` 加子查询时，ClickHouse 会为该子查询返回的值构建一个集合，并用它检查外层查询的行。大集合可能吃掉大量内存。ClickHouse 26.10 增加了[把这个集合溢写到磁盘](https://clickhouse.com/docs/reference/statements/in#in-in-external-memory)的能力，让查询在更低的内存上限下也能完成。

我们用 [UK 房产价格数据集](https://clickhouse.com/docs/get-started/sample-datasets/uk-price-paid)试试，它包含 1995 年以来英格兰和威尔士的房产销售。我们要统计 2024 年成交、且同一地址在 2024 年之前也有成交记录的销售笔数。我们按邮编和两个地址字段 `addr1`、`addr2` 匹配——它们标识建筑，在适用时也标识公寓单元。这是按地址匹配而不是永久房产标识，而且我们统计的是成交笔数而非不同房产数。

首先，给查询 4 GiB 内存上限，并关闭落盘：

```sql
SELECT count() AS repeat_address_sales_2024
FROM uk_price_paid
WHERE date >= '2024-01-01'
  AND date < '2025-01-01'
  AND (postcode1, postcode2, addr1, addr2) IN
  (
      SELECT postcode1, postcode2, addr1, addr2
      FROM uk_price_paid
      WHERE date < '2024-01-01'
  )
SETTINGS max_threads = 2,
         max_memory_usage = '4Gi',
         max_bytes_before_external_set = 0;
```

```text
┌─repeat_address_sales_2024─┐
│                    558458 │
└───────────────────────────┘

1 row in set. Elapsed: 5.777 sec. Processed 60.90 million rows, 966.34 MB (10.54 million rows/s., 167.27 MB/s.)
Peak memory usage: 1.96 GiB.
```

子查询读取 2,930 万笔更早的成交来构建地址集合。在 ClickHouse 26.10 上，这条查询峰值内存用了 1.96 GiB。看看把内存上限降到 512 MiB 会怎样：

```sql
SELECT count() AS repeat_address_sales_2024
FROM uk_price_paid
WHERE date >= '2024-01-01'
  AND date < '2025-01-01'
  AND (postcode1, postcode2, addr1, addr2) IN
  (
      SELECT postcode1, postcode2, addr1, addr2
      FROM uk_price_paid
      WHERE date < '2024-01-01'
  )
SETTINGS max_threads = 2,
         max_memory_usage = '512Mi',
         max_bytes_before_external_set = 0;
```

```text
Elapsed: 0.978 sec. Processed 7.93 million rows, 122.04 MB (8.10 million rows/s., 124.75 MB/s.)

Received exception:
Code: 241. DB::Exception: Query memory limit exceeded: would use 537.51 MiB (attempt to allocate chunk of 63.96 MiB), maximum: 512.00 MiB: While executing CreatingSetsTransform. (MEMORY_LIMIT_EXCEEDED)
```

ClickHouse 内存耗尽。现在我们可以通过设置 [`max_bytes_before_external_set`](https://clickhouse.com/docs/reference/settings/session-settings/max-bytes#max_bytes_before_external_set) 开启落盘。用 128 MiB 阈值，同时保持查询整体内存上限 512 MiB：

```sql
SELECT count() AS repeat_address_sales_2024
FROM uk_price_paid
WHERE date >= '2024-01-01'
  AND date < '2025-01-01'
  AND (postcode1, postcode2, addr1, addr2) IN
  (
      SELECT postcode1, postcode2, addr1, addr2
      FROM uk_price_paid
      WHERE date < '2024-01-01'
  )
SETTINGS max_threads = 2,
         max_memory_usage = '512Mi',
         max_bytes_before_external_set = '128Mi';
```

```text
┌─repeat_address_sales_2024─┐
│                    558458 │
└───────────────────────────┘

1 row in set. Elapsed: 3.185 sec. Processed 60.90 million rows, 966.48 MB (19.12 million rows/s., 303.44 MB/s.)
Peak memory usage: 203.11 MiB.
```

这次峰值内存是 203 MiB。它高于我们 128 MiB 的落盘阈值——阈值是告诉 ClickHouse 何时开始落盘，而不是强加一道硬内存上限。查询还需要内存来读取和处理数据，所以我们把落盘阈值设在整体 512 MiB 上限之下。

如果我们在查询运行时按空格键看 profile events，会看到 ClickHouse 把一个集合溢写到磁盘并写了四个分片：

```text
SetsSpilledToDisk:          1
ExternalSetWritePart:       4
ExternalSetCompressedBytes: 470342352
```

下表总结了我们用到的各种配置：

| 内存上限 | 落盘 | 结果 | 峰值内存 |
|---|---|---|---|
| 4 GiB | 关闭 | 558,458 | 1.96 GiB |
| 512 MiB | 关闭 | 内存上限超限 | — |
| 512 MiB | 128 MiB | 558,458 | 203 MiB |

## 用 LowCardinality 列加速 GROUP BY

### 由 artemkulyk、Samuel Krempaský 和 Alexey Milovidov 贡献

ClickHouse 26.10 改进了按多个 [`LowCardinality`](https://clickhouse.com/docs/reference/data-types/lowcardinality) 列分组。它可以直接从字典序列化分组键，并缓存重复键组合的聚合状态查找。

我们复用 `uk_price_paid` 表，为每个 county、district、town 和 outward postcode 的组合统计成交量并计算平均价格。四个分组列的列类型都是 `LowCardinality(String)`：

```sql
SELECT
    county,
    district,
    town,
    postcode1,
    count() AS sales,
    avg(price) AS average_price
FROM uk_price_paid
GROUP BY county, district, town, postcode1
SETTINGS use_query_cache = 0
FORMAT Null;
```

我们用 [`FORMAT Null`](https://clickhouse.com/docs/reference/formats/Null) 跑查询而不打印它的 15,409 行结果，这样终端输出不会影响对比。

在 ClickHouse 26.9 上跑三次：

```text
0 rows in set. Elapsed: 0.289 sec. Processed 30.45 million rows, 331.39 MB (105.20 million rows/s., 1.14 GB/s.)
Peak memory usage: 170.67 MiB.

0 rows in set. Elapsed: 0.269 sec. Processed 30.45 million rows, 331.39 MB (113.29 million rows/s., 1.23 GB/s.)
Peak memory usage: 171.81 MiB.

0 rows in set. Elapsed: 0.255 sec. Processed 30.45 million rows, 331.39 MB (119.19 million rows/s., 1.30 GB/s.)
Peak memory usage: 177.98 MiB.
```

再在 ClickHouse 26.10 上用相同数据和表结构跑三次。两个版本都用了我这台机器默认的 12 个线程：

```text
0 rows in set. Elapsed: 0.242 sec. Processed 30.45 million rows, 331.39 MB (125.90 million rows/s., 1.37 GB/s.)
Peak memory usage: 128.49 MiB.

0 rows in set. Elapsed: 0.181 sec. Processed 30.45 million rows, 331.39 MB (168.49 million rows/s., 1.83 GB/s.)
Peak memory usage: 124.16 MiB.

0 rows in set. Elapsed: 0.171 sec. Processed 30.45 million rows, 331.39 MB (178.37 million rows/s., 1.94 GB/s.)
Peak memory usage: 127.35 MiB.
```

取每个版本的最好成绩，26.9 上耗时 255 毫秒、26.10 上 171 毫秒，也就是 26.10 快了 30% 多一点。

## GROUP BY 的 Top-K 动态过滤

### 由 Alexey Milovidov 和 Konstantin Bogdanov 贡献

[ClickHouse 25.12](https://clickhouse.com/blog/clickhouse-release-25-12) 为 `ORDER BY … LIMIT` 查询引入了动态过滤，用当前的 Top-K 边界避免不必要的列读取，并通过 minmax 索引跳过 granule。ClickHouse 26.10 把这个思路扩展到 `GROUP BY` 查询，并增加了通过[主键索引](https://clickhouse.com/docs/concepts/core-concepts/primary-indexes)跳过 granule 的能力。

我们复用 UK 房产数据，找有成交记录的最新十个日期，以及各自的成交量和平均价格。我们另建一张只含查询所需两列、按 `date` 排序的表。这个布局让 ClickHouse 能同时用上两个机制：在读取价格之前过滤掉更早的成交，并用主键索引跳过日期整体都早于截止点的 granule。

```sql
CREATE TABLE uk_price_paid_by_date
ENGINE = MergeTree
ORDER BY date
AS SELECT date, price FROM uk_price_paid;

OPTIMIZE TABLE uk_price_paid_by_date FINAL;
```

这复制了全部 3,000 万笔成交，并把新表合并成一个 part。我们在 ClickHouse 26.10 上跑这条查询，先看看输出长什么样：

```sql
SELECT
    date,
    count() AS sales,
    round(avg(price)) AS average_price
FROM uk_price_paid_by_date
GROUP BY date
ORDER BY date DESC
LIMIT 10
SETTINGS
    enable_group_by_top_k_dynamic_filtering = 0,
    use_query_condition_cache = 0,
    use_query_cache = 0;
```

查询返回以下十个日期：

```text
┌───────date─┬─sales─┬─average_price─┐
│ 2025-07-31 │    26 │        300021 │
│ 2025-07-30 │    39 │        316864 │
│ 2025-07-29 │    92 │        344986 │
│ 2025-07-28 │   220 │        317645 │
│ 2025-07-27 │     4 │        242998 │
│ 2025-07-25 │   926 │        316243 │
│ 2025-07-24 │   388 │        358814 │
│ 2025-07-23 │   437 │        347647 │
│ 2025-07-22 │   373 │        332035 │
│ 2025-07-21 │   662 │        337260 │
└────────────┴───────┴───────────────┘
```

接下来用 clickhouse-local 在开启和关闭优化两种情况下测。耗时来自 CLI 的 `--time` 输出，读取行数与峰值内存来自 `--print-profile-events`：

| 轮次 | 查询耗时 | 读取行数 | 处理数据量 | 峰值内存 |
|---|---|---|---|---|
| 1 | 45 ms | 30,452,463 | 182.71 MB | 7.18 MiB |
| 2 | 27 ms | 30,452,463 | 182.71 MB | 7.26 MiB |
| 3 | 31 ms | 30,452,463 | 182.71 MB | 7.26 MiB |

把 [`enable_group_by_top_k_dynamic_filtering`](https://clickhouse.com/docs/reference/settings/session-settings/enable#enable_group_by_top_k_dynamic_filtering) 改成 `1` 后：

| 轮次 | 查询耗时 | 读取行数 | 处理数据量 | 峰值内存 |
|---|---|---|---|---|
| 1 | 9 ms | 1,728,263 | 10.37 MB | 7.30 MiB |
| 2 | 8 ms | 1,793,672 | 10.50 MB | 7.30 MiB |
| 3 | 10 ms | 1,728,263 | 10.11 MB | 7.24 MiB |

从结果表可以看到，开启过滤后 ClickHouse 读取的行数少了约 94%。开启优化的三轮分别跳过了 3,529、3,521 和 3,529 个 granule，而不开启时没有 granule 被跳过。具体工作量会波动，因为并行聚合的各个流是各自发现并发布自己的截止点的。

我们可以用 `TopKGranulesSkippedByPrimaryKey` profile event 确认整块 granule 被跳过。加上 `--print-profile-events --profile-events-delay-ms=-1`，CLI 会报告最终的事件总数。开启后的第一轮，相关数值是：

```text
SelectedRows:                     1728263
SelectedBytes:                    10369578
TopKGranulesSkippedByPrimaryKey:  3529
```

> 💡 **译注**：Top-K 动态过滤之所以能省下 94% 的读取，靠的是「先看便宜的列，再读昂贵的列」。查询只要 `date` 用来分组排序、`price` 用来算平均价；一旦当前的 Top-K 边界已经确定（比如已经凑齐十个最新日期且边界是 `2025-07-21`），任何日期早于边界的 granule 都不再需要读 `price`，甚至可以被主键索引整块跳过。要注意工作量的波动（173 万 vs 179 万行）不是 bug：各并行流独立发现截止点，谁先发现谁就提前停，所以结果一致但读量略有差异。

## 列缓存

### 由 Alexey Milovidov 贡献

ClickHouse 26.10 引入了实验性的列缓存，它把反序列化后的列数据留在内存里，让后续查询不必再解压和反序列化同一份数据。

我们复用 UK 房产数据集，统计 `addr1` 里包含 `HOUSE` 的成交量。我们建一份只含价格和地址列的副本，保持原排序顺序：

```sql
CREATE TABLE uk_price_paid_columns_cache
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2)
SETTINGS min_bytes_for_wide_part = 0,
         min_rows_for_wide_part = 0
AS SELECT postcode1, postcode2, addr1, addr2, price FROM uk_price_paid;
```

该缓存目前支持 [wide MergeTree part](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/mergetree#data-storage)。把两个大小阈值都设为 `0` 会强制使用这种格式。

首先，在关闭列缓存的情况下跑这条查询：

```sql
SELECT count() AS house_sales
FROM uk_price_paid_columns_cache
WHERE addr1 LIKE '%HOUSE%'
SETTINGS use_columns_cache = 0,
         use_query_cache = 0,
         use_query_condition_cache = 0,
         log_queries = 1,
         log_profile_events = 1,
         log_comment = 'sorted-columns-cache:off-1';
```

```text
┌─house_sales─┐
│      904871 │
└─────────────┘
```

在跑一次不计时的预热以填充文件系统缓存后，我们把这条查询跑三次，分别用 `sorted-columns-cache:off-1`、`sorted-columns-cache:off-2`、`sorted-columns-cache:off-3` 作为日志注释。

然后我们把 [`use_columns_cache`](https://clickhouse.com/docs/reference/settings/session-settings/use#use_columns_cache) 改成 `1`，再跑三次，注释用 `sorted-columns-cache:on-1`、`sorted-columns-cache:on-2`、`sorted-columns-cache:on-3`。开启后的第一次运行填充列缓存，接下来的两次复用它。

开启缓存后，查询会缓存 `addr1`。它不读 `price`，所以那一列不会被缓存。但如果我们对 `price` 加一个条件，那么从那一列读到的任何数据也会被缓存。

开启查询日志后，我们可以用下面的查询从 [`system.query_log`](https://clickhouse.com/docs/reference/system-tables/query_log) 里取出耗时和缓存计数器：

```sql
SYSTEM FLUSH LOGS;

SELECT
    log_comment AS run,
    query_duration_ms AS queryTime,
    ProfileEvents['ColumnsCacheHits'] AS cacheHits,
    ProfileEvents['ColumnsCacheMisses'] AS cacheMisses,
    ProfileEvents['SelectedRows'] AS selectedRows
FROM
(
    SELECT *
    FROM system.query_log
    WHERE type = 'QueryFinish'
      AND startsWith(log_comment, 'sorted-columns-cache:')
      AND log_comment != 'sorted-columns-cache:warmup'
    ORDER BY query_start_time_microseconds DESC
    LIMIT 6
)
ORDER BY query_start_time_microseconds
FORMAT Markdown;
```

| run | queryTime | cacheHits | cacheMisses | selectedRows |
|:-|-:|-:|-:|-:|
| sorted-columns-cache:off-1 | 34 | 0 | 0 | 30452463 |
| sorted-columns-cache:off-2 | 32 | 0 | 0 | 30452463 |
| sorted-columns-cache:off-3 | 33 | 0 | 0 | 30452463 |
| sorted-columns-cache:on-1 | 37 | 0 | 3718 | 30452463 |
| sorted-columns-cache:on-2 | 12 | 3718 | 0 | 30452463 |
| sorted-columns-cache:on-3 | 12 | 3718 | 0 | 30452463 |

关闭列缓存时，查询耗时 32–34 毫秒。`cacheHits` 是 0，因为 ClickHouse 根本没有去查缓存。

填充缓存的那次运行耗时 37 毫秒，随后两次使用缓存的运行各耗时 12 毫秒，`addr1` 的全部 3,718 个 granule 都从列缓存读取。

`SelectedRows` 保持不变：ClickHouse 仍然对全部 3,045 万行求值过滤条件，但它可以复用已解码的地址数据。缓存存的是列数据而不是查询结果，所以读同一份数据的其他查询也能受益。

## LATERAL JOIN

### 由 Dimitri König 和 Alexey Milovidov 贡献

ClickHouse 26.10 增加了对 [`LATERAL JOIN`](https://clickhouse.com/docs/reference/statements/select/join#lateral-join) 的实验性支持，它允许子查询引用出现在它之前的表里的列。通过设置 `allow_experimental_lateral_join = 1` 开启。

我们用 [joins 示例里的 IMDb 数据集](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#test-data-and-resources)来找三位演员各自评分最高的三部电影。`actors` 表存他们的名字，`movies` 存影片详情和评分，`roles` 把演员和他们出演的影片关联起来。

```sql
SELECT
    concat(a.first_name, ' ', a.last_name) AS actor,
    top_titles.name AS title,
    top_titles.year AS year,
    round(top_titles.rank, 1) AS rating
FROM actors AS a
JOIN LATERAL
(
    SELECT m.id, m.name, m.year, m.rank
    FROM roles AS r
    INNER JOIN movies AS m ON r.movie_id = m.id
    WHERE r.actor_id = a.id
      AND m.rank IS NOT NULL
    GROUP BY m.id, m.name, m.year, m.rank
    ORDER BY m.rank DESC, m.year DESC, m.id
    LIMIT 3
) AS top_titles ON true
WHERE (a.first_name, a.last_name) IN
    (('Tom', 'Hanks'), ('Meryl', 'Streep'), ('Denzel', 'Washington'))
ORDER BY actor, rating DESC, year DESC, top_titles.id
SETTINGS allow_experimental_lateral_join = 1;
```

第 12 行是关键的一行：`WHERE r.actor_id = a.id`。`a.id` 的值来自外层查询里的 `actors AS a`。`LATERAL` 让我们的内层查询可以用这个值，于是我们找到的是「这位演员」评分最高的三部电影。`LIMIT 3` 按演员生效，而不是在整个数据集里选三部电影。

对每一位被选中的演员，内层查询找到他们的角色，关联到影片详情，并排除没有评分的影片。`GROUP BY` 去掉一位演员有多条角色记录造成的重复影片。然后按评分排序，用年份和影片 ID 破除并列，返回前三部。

```text
┌─actor─────────────┬─title──────────────────┬─year─┬─rating─┐
│ Denzel Washington │ Glory                  │ 1989 │    8.1 │
│ Denzel Washington │ Much Ado About Nothing │ 1993 │    7.5 │
│ Denzel Washington │ Antwone Fisher         │ 2002 │    7.4 │
│ Meryl Streep      │ Manhattan              │ 1979 │    8.2 │
│ Meryl Streep      │ Deer Hunter, The       │ 1978 │    8.1 │
│ Meryl Streep      │ Adaptation.            │ 2002 │    7.9 │
│ Tom Hanks         │ Saving Private Ryan    │ 1998 │    8.3 │
│ Tom Hanks         │ Green Mile, The        │ 1999 │    8.1 │
│ Tom Hanks         │ Toy Story 2            │ 1999 │    8.1 │
└───────────────────┴────────────────────────┴──────┴────────┘
```

我们得到九行：每位演员三部电影。

## 任意条件的 JOIN

### 由 Vladimir Cherkasov 和 Alexey Milovidov 贡献

ClickHouse 26.10 还支持[任意 `ON` 条件的 JOIN](https://clickhouse.com/docs/reference/statements/select/join#join-with-an-arbitrary-on-condition)，包括表之间没有等值条件的情况。我们用它按 URL 模式给网站流量分类。

先建一张包含页面浏览量的表：

```sql
CREATE TABLE page_views
(
    path String,
    views UInt64
);

INSERT INTO page_views VALUES
    ('/docs/getting-started', 1200),
    ('/docs/sql-reference/functions', 850),
    ('/blog/clickhouse-release-26-10', 2400),
    ('/pricing', 600),
    ('/about', 300);
```

我们把分类规则存在另一张表里。`%` 通配符匹配任意字符序列：

```sql
CREATE TABLE page_categories
(
    pattern String,
    category String
);

INSERT INTO page_categories VALUES
    ('/docs/%', 'Documentation'),
    ('/blog/%', 'Blog'),
    ('/pricing', 'Pricing');
```

现在可以用 [`LIKE`](https://clickhouse.com/docs/reference/functions/regular-functions/string-search-functions#like) 把每条路径匹配到一个分类：

```sql
SELECT p.path, p.views, c.category
FROM page_views AS p
LEFT JOIN page_categories AS c ON p.path LIKE c.pattern
ORDER BY p.views DESC;
```

```text
┌─path───────────────────────────┬─views─┬─category──────┐
│ /blog/clickhouse-release-26-10 │  2400 │ Blog          │
│ /docs/getting-started          │  1200 │ Documentation │
│ /docs/sql-reference/functions  │   850 │ Documentation │
│ /pricing                       │   600 │ Pricing       │
│ /about                         │   300 │               │
└────────────────────────────────┴───────┴───────────────┘
```

记住，任意连接的灵活性可能代价很高：block nested loop join 会检查每一对行，所以它可能和 cross join 一样慢，查询规划器把它当作最后手段。

## Freeform 输入格式

### 由 Tri Dao 和 Alexey Milovidov 贡献

ClickHouse 26.10 还增加了 `Freeform` 输入格式，它从结构一致的文本中推断列及其类型。

我们把 `ls -l` 的输出通过管道喂给 [clickhouse-local](https://clickhouse.com/docs/concepts/features/tools-and-utilities/clickhouse-local) 看看它怎么工作。管道输入会以 `table` 的形式可用，可以像任何其他表一样查询。下面的查询描述了 `ls -l` 的输出：

```bash
ls -l **/*.parquet |
./clickhouse --input-format Freeform --query "DESCRIBE TABLE table"
```

```text
c0	String
c1	Int64
c2	String
c3	String
c4	Int64
c5	Int64
c6	String
c7	Int64
c8	Int64
c9	String
```

从这个输出可以看到 `ls -l` 输出 10 列，命名为 `c0` 到 `c9`。我们可以这样查询 `table` 返回所有列：

```bash
ls -l **/*.parquet |
./clickhouse --input-format Freeform --query "FROM table FORMAT Vertical"
```

```text
Row 1:
──────
c0: -rw-r--r--@
c1: 1
c2: markhneedham
c3: staff
c4: 2048074919 -- 20.48 亿
c5: 30
c6: Oct
c7: 16
c8: 23
c9: benchmarks/amazon-columns-cache/data/amazon_reviews_2010.snappy.parquet

Row 2:
──────
c0: -rw-r--r--@
c1: 1
c2: markhneedham
c3: staff
c4: 3013406813 -- 30.13 亿
c5: 30
c6: Oct
c7: 16
c8: 27
c9: benchmarks/amazon-columns-cache/data/amazon_reviews_2011.snappy.parquet
```

我们给列起有意义的名字、格式化文件大小，并把日期字段合成一个时间戳。这个列表不含年份，所以对这些近期文件我们使用当前年份：

```bash
ls -l **/*.parquet |
./clickhouse --input-format Freeform --query "
    SELECT
        c9 AS file,
        formatReadableSize(c4) AS size,
        parseDateTimeBestEffort(
            format('{} {} {} {}:{}', c5, c6, toYear(today()), c7, c8)
        ) AS modified
    FROM table
    ORDER BY c4 DESC
    FORMAT Vertical"
```

```text
Row 1:
──────
file:     benchmarks/amazon-columns-cache/data/amazon_reviews_2011.snappy.parquet
size:     2.81 GiB
modified: 2026-10-30 16:27:00

Row 2:
──────
file:     benchmarks/amazon-columns-cache/data/amazon_reviews_2010.snappy.parquet
size:     1.91 GiB
modified: 2026-10-30 16:23:00
```

## SQLite 导入与导出

### 由 Yue Ni 和 Alexey Milovidov 贡献

ClickHouse 早已能通过[数据库引擎](https://clickhouse.com/docs/reference/engines/database-engines/sqlite)、[表引擎](https://clickhouse.com/docs/reference/engines/table-engines/integrations/sqlite)和[表函数](https://clickhouse.com/docs/reference/functions/table-functions/sqlite)查询 SQLite 数据库。26.10 版把 [SQLite 增加为输入与输出格式](https://clickhouse.com/docs/reference/formats/SQLite)，让我们可以[把查询结果导出](https://clickhouse.com/docs/reference/statements/select/into-outfile)成 SQLite 数据库文件，随时用 SQLite 工具打开或分享给别人。

我们复用 IMDb 的 `movies` 表，统计 1990 年代每一年的影片数量与平均评分：

```sql
SELECT
    year,
    toInt64(count()) AS films,
    round(avg(rank), 2) AS average_rating
FROM movies
WHERE year BETWEEN 1990 AND 1999
GROUP BY year
ORDER BY year
INTO OUTFILE 'films.sqlite'
SETTINGS output_format_sqlite_table_name = 'films_by_year';
```

ClickHouse 因为输出文件的 `.sqlite` 扩展名而使用 SQLite 格式，但我们也可以在文件名后面显式指定 `FORMAT SQLite`。我们把十条结果写入一张名为 `films_by_year` 的表。

我们可以用 `sqlite3` 命令行工具打开该文件并查询：

```bash
sqlite3 -header -column films.sqlite \
  'SELECT * FROM films_by_year ORDER BY year LIMIT 5;'
```

```text
year  films  average_rating
----  -----  --------------
1990  6098   5.33
1991  6068   5.69
1992  6580   5.53
1993  6900   5.55
1994  7502   5.43
```

ClickHouse 也能把它读回来，并推断列名与类型：

```sql
SELECT *
FROM file('films.sqlite')
ORDER BY year
LIMIT 5;
```

```text
┌─year─┬─films─┬─average_rating─┐
│ 1990 │  6098 │           5.33 │
│ 1991 │  6068 │           5.69 │
│ 1992 │  6580 │           5.53 │
│ 1993 │  6900 │           5.55 │
│ 1994 │  7502 │           5.43 │
└──────┴───────┴────────────────┘
```

## 扫描期间的字符串过滤

### 由 Alexey Milovidov 贡献

ClickHouse 26.10 可以在反序列化一列的同时检查 `LIKE`、`startsWith`、`endsWith` 这类字符串过滤条件，避免把不匹配的字符串复制到内存里。该优化通过 `apply_string_filters_during_scan` 默认开启。

我们用 [Amazon reviews 数据集](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)试试。我们把 Freeform 例子里 2010 和 2011 年的 Parquet 文件加载进一张 MergeTree 表，共 998 万条评论：

```sql
CREATE TABLE amazon_reviews
ENGINE = MergeTree
ORDER BY tuple()
AS SELECT *
FROM file('benchmarks/amazon-columns-cache/data/amazon_reviews_{2010,2011}.snappy.parquet');
```

我们要统计包含 `disappointed` 这个词的评论数。首先关掉该优化，同时关掉列缓存、查询缓存和查询条件缓存：

```sql
SELECT count() AS matching_reviews
FROM amazon_reviews
WHERE review_body LIKE '%disappointed%'
SETTINGS apply_string_filters_during_scan = 0,
         use_columns_cache = 0,
         use_query_cache = 0,
         use_query_condition_cache = 0;
```

```text
┌─matching_reviews─┐
│           293115 │
└──────────────────┘
```

我们在 ClickHouse 26.10 上用默认的 12 个线程跑了这条查询，表已合并成一个 Wide part。每种设置各做一次预热后，我们交替进行三轮实测，分别在关闭和开启优化的情况下跑。下面的耗时与峰值内存数据来自 `system.query_log`。

`apply_string_filters_during_scan = 0` 时：

| 轮次 | 查询耗时 | 峰值内存 |
|---|---|---|
| 1 | 1.204 秒 | 128.66 MiB |
| 2 | 1.303 秒 | 127.93 MiB |
| 3 | 1.251 秒 | 129.05 MiB |

把 `apply_string_filters_during_scan` 改成 `1` 后：

| 轮次 | 查询耗时 | 峰值内存 |
|---|---|---|
| 1 | 1.091 秒 | 2.54 MiB |
| 2 | 1.333 秒 | 2.54 MiB |
| 3 | 1.232 秒 | 2.54 MiB |

每一轮都返回同样的 293,115 个匹配。执行时间相近，但峰值内存从约 129 MiB 降到 2.54 MiB，降幅约 98%。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内用 ClickHouse Cloud 起步，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-2892-get-started-today-sign-up&utm_blogctaid=2892)

## 总结

- **函数组合纯粹是可读性收益**：`EXPLAIN SYNTAX` 显示 `|` 管道被改写成嵌套 lambda，两种写法运行行为完全一致，因此可以放心混用，按可读性选择。
- **任意 `ON` 条件的 JOIN 是最后手段**：它由 block nested loop join 实现，逐对检查行，可能和 cross join 一样慢；只有等值条件无法表达时才用它，且要评估表规模。
- **列缓存与 query cache 语义不同**：列缓存存的是**解码后的列数据**，因此不同查询读同一列都能命中（`SelectedRows` 不变但耗时从 32–34 ms 降到 12 ms）；它目前只支持 wide MergeTree part，需要把 `min_bytes_for_wide_part` 与 `min_rows_for_wide_part` 设为 `0` 才能强制该格式。
- **Top-K 动态过滤的读量会波动**：并行聚合各流独立发布截止点，官方基准里三轮读取行数是 172.8 万、179.4 万、172.8 万，结果一致但工作量略有差异，属于预期行为。
- **`IN` 子查询落盘同样受「阈值 ≠ 上限」的约束**：128 MiB 阈值配 512 MiB 上限得到 203 MiB 峰值，若把上限压到阈值附近，失败点会从构建集合转移到读回数据。
- **`sql_compatible_division_for_integers` 只影响新查询**：视图和其他已存储定义保留创建时的除法语义，所以开启它不会悄悄改变既有视图的数值结果。
