# ClickHouse 工程团队的圣诞礼物

> 原文标题：Christmas gifts from the ClickHouse engineering team
> 原文链接：https://clickhouse.com/blog/christmas-gifts-2025
> 发布日期：2026-01-20
> 原文作者：Alexey Milovidov

---

## 核心要点

- 每年年底 ClickHouse 工程团队会集中交付一批被称为「圣诞礼物」的特性：可见的改进、可用性增强、或者等很久的东西。本文挑了几项最喜欢的。
- 两处终端体验改进：查询提示里的**数字按位组高亮**（不必再数位数）；在 ClickHouse 24.2 的 pretty 格式基础上，单列数值结果在水平空间足够时，**每一行都附上** `-- 277.28 trillion` 这类可读量级注释。
- **`distinctJSONPaths` 大幅优化**：ClickHouse 25.12 起不再扫描并解码 JSON 列的完整内部表示，而是读取 data part 级别的路径元数据并合并——BlueSky 数据集上从 **4.563 秒** 降到 **82 毫秒**，提升超过 50 倍。
- **LowCardinality 列的 `DISTINCT` 优化**：直接操作字典 ID 而非完整值，代价从「行数」变为「字典大小」，UK 房价数据集上多数列快 1.5–6 倍。
- **`SEMI JOIN` 谓词下推**：25.12 用「等价列集合」把过滤条件下推到表扫描，UK 房价查询最快从 1.134 秒降到 0.741 秒、读盘量减少约 30%。
- 优化并非无条件生效：`postcode1` 因为正好是排序键首列，唯一值从头到尾均匀分布，无法「提前退出」，反而比旧实现更慢。

## 导读

这是一篇按惯例发布的年末特性盘点，但和一般 release notes 不同，它把每项优化的**原理和实测数字放在一起**，还诚实地标出了唯一一处性能退步。四条主线分别是：终端体验上的两个小改进（数字分组高亮、数值量级注释），以及查询引擎上的三项优化（`distinctJSONPaths` 走元数据、`DISTINCT` 走字典 ID、`SEMI JOIN` 走等价列集下推）。读它最大的收获不是记住版本号，而是理解「优化为什么有效、以及在什么数据分布下会失效」——尤其是排序键与「提前退出」假设冲突的那一段，是判断自己表结构能否吃到这波红利的直接依据。

每年年底，ClickHouse 工程团队都会做一些我们称之为[圣诞礼物](https://github.com/ClickHouse/ClickHouse/pulls?q=is:pr+label:%22%F0%9F%8E%85+%F0%9F%8E%81+gift%F0%9F%8E%84%22+is:closed%20)的特性。它们是改进明显可见的特性、可用性特性，或者大家等了很久的东西。

在这篇博客里，我们挑几项最喜欢的来讲。

> 另外别忘了，2025 年每一次发布的发布说明都可以通过下面的链接查看：
[25.1](https://clickhouse.com/blog/clickhouse-release-25-01)、[25.2](https://clickhouse.com/blog/clickhouse-release-25-02)、[25.3 LTS](https://clickhouse.com/blog/clickhouse-release-25-03)、[25.4](https://clickhouse.com/blog/clickhouse-release-25-04)、[25.5](https://clickhouse.com/blog/clickhouse-release-25-05)、[25.6](https://clickhouse.com/blog/clickhouse-release-25-06)、[25.7](https://clickhouse.com/blog/clickhouse-release-25-07)、[25.8 LTS](https://clickhouse.com/blog/clickhouse-release-25-08)、[25.9](https://clickhouse.com/blog/clickhouse-release-25-09)、[25.10](https://clickhouse.com/blog/clickhouse-release-25-10)、[25.11](https://clickhouse.com/blog/clickhouse-release-25-11)、[25.12](https://clickhouse.com/blog/clickhouse-release-25-12)

## 在查询提示中高亮数字的位组

### 由 Alexey Milovidov 贡献

查询提示中的数字内部的位组现在会被高亮，方式与结果中数字的格式化类似。

下面的视频展示了它的效果：

<video autoplay="1" muted="1" loop="1" controls="0">
  <source src="https://clickhouse.com/uploads/Christmas_Gifts_266b26f6c6.mp4" type="video/mp4" />
</video>

## 当只有末列且水平空间足够时显示数值提示

### 由 Cole Smith 贡献

从 [ClickHouse 24.2](https://clickhouse.com/blog/clickhouse-release-24-02#pretty-format-is-even-prettier) 起，当你返回单个数值列时，如果该列中的值大于 100 万，可读的量级会以注释形式显示在数值旁边。

```sql
SELECT 277282240574747
```

```shell
┌─arrayJoin([277282240574747])─┐
│              277282240574747 │ -- 277.28 trillion
└──────────────────────────────┘
```

但如果我们返回多个值，就不显示数值提示：

```sql
SELECT arrayJoin([
 277282240574747,
 2772822,
 1543210
]);
```

```shell
┌─arrayJoin([2⋯, 1543210])─┐
│          277282240574747 │
│                  2772822 │
│                  1543210 │
└──────────────────────────┘
```

现在，只要水平空间足够，每一行都会带上数值提示：

```shell
┌─arrayJoin([2⋯, 1543210])─┐
│          277282240574747 │ -- 277.28 trillion
│                  2772822 │ -- 2.77 million
│                  1543210 │ -- 1.54 million
└──────────────────────────┘
```

## 优化 distinctJSONPaths 聚合函数

### 由 Pavel Kruglov 贡献

[distinctJSONPaths](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/distinctjsonpaths) 函数返回 JSON 列中出现过的唯一 JSON 路径集合。

从 ClickHouse 25.12 起，这个函数被显著优化。ClickHouse 不再扫描并解码 [JSON 列的完整内部表示](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#true-columnar-json-storage)，而是依赖已经在 data part 级别维护好的元数据。

每个 data part 都会跟踪它包含的 JSON 路径集合。当 `distinctJSONPaths` 执行时，ClickHouse 只需读取并合并各 part 的这份元数据，完全不访问 JSON 列数据本身。

让我们用 BlueSky 数据集看看性能影响。下面的查询把 1000 万行摄入一张表：

```sql
CREATE TABLE bluesky
ORDER BY ()
AS
SELECT *
FROM s3(
  'https://clickhouse-public-datasets.s3.amazonaws.com' ||
  '/bluesky/file_{0001..0010}.json.gz',
  'JSONAsObject'
)
SETTINGS
    input_format_allow_errors_num = 100,
    input_format_allow_errors_ratio = 1;
```

接下来我们通过执行下面的查询来计算这个数据集里的唯一 JSON 路径：

```sql
SELECT length(distinctJSONPaths(json))
FROM bluesky;
```

如果我们在 ClickHouse 25.11 上把这个查询跑三次：

```shell
┌─length(disti⋯aths(json))─┐
│                      224 │
└──────────────────────────┘

1 row in set. Elapsed: 4.978 sec. Processed 9.97 million rows, 21.21 GB (2.00 million rows/s., 4.26 GB/s.)
Peak memory usage: 1.24 GiB.

1 row in set. Elapsed: 4.563 sec. Processed 9.99 million rows, 21.26 GB (2.19 million rows/s., 4.66 GB/s.)
Peak memory usage: 1.26 GiB.

1 row in set. Elapsed: 4.926 sec. Processed 9.94 million rows, 21.14 GB (2.02 million rows/s., 4.29 GB/s.)
Peak memory usage: 1.24 GiB.
```

然后在 ClickHouse 25.12 上跑三次：

```shell
┌─length(disti⋯aths(json))─┐
│                      224 │
└──────────────────────────┘

1 row in set. Elapsed: 0.082 sec.

1 row in set. Elapsed: 0.099 sec.

1 row in set. Elapsed: 0.100 sec.
```

我们最快的一次结果从 4.563 秒降到 82 毫秒，提升超过 50 倍。

> 💡 **译注**：这里省掉的不只是 CPU 时间，而是「读数据」这件事本身。旧实现要解码 21 GB 的 JSON 内部表示，所以耗时几乎线性于数据量；新实现只碰每个 part 的一份路径位图，n 个 part 合并一下就出结果——结果集大小不变，耗时却从「扫全表」变成了「扫元数据」。这也是为什么 25.12 的三次结果连 `Processed ... rows` 都不再打印：查询根本没碰行级数据。此类「把聚合下推到元数据」的优化在多 part 的情况下尤其明显，因为成本只随 part 数量增长，而 part 数量受合并策略控制，通常远小于行数。

## 为 LowCardinality 列优化 DISTINCT 变换

### 由 Nihal Z. Miaji 贡献

[LowCardinality](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality) 列使用[**字典编码**](https://en.wikipedia.org/wiki/Dictionary_coder)存储值：每个唯一值在字典中存一次，各行通过一个小整数 ID 引用它。

从 ClickHouse 25.12 起，LowCardinality 列上的 `DISTINCT` 查询会**利用这种字典表示**做优化。

ClickHouse 不再扫描所有行并比较完整值，而是直接操作**字典 ID**：

* 它跟踪哪些字典项已经被见过

* 每个字典值最多被返回一次

* 一旦所有字典项都被遇到，扫描就可以提前结束

因此，`DISTINCT` 的代价主要取决于**字典大小**，而不是行数。

让我们用 [UK 房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)看看效果。这个数据集里以下列的类型是 `LowCardinality`：

```shell
postcode1 LowCardinality(String)
postcode2 LowCardinality(String)
street LowCardinality(String)
locality LowCardinality(String)
town LowCardinality(String)
district LowCardinality(String)
county LowCardinality(String)
```

我们会在每一列上把下面的查询跑三次：

```sql
SELECT DISTINCT <field>
FROM uk.uk_price_paid
FORMAT NULL;
```

对每个字段，在 25.11 和 25.12 上各记录最快的一次。结果见下表：

| Field | Unique values | 25.11 | 25.12 |
| :---- | :---- | :---- | :---- |
| postcode1 | 2,392 | 0.017 sec | 0.033 sec |
| postcode2 | 4,005 | 0.121 sec | 0.043 sec |
| street | 334,642 | 0.186 sec | 0.084 sec |
| locality | 24,001 | 0.149 sec | 0.070 sec |
| town | 1,172 | 0.141 sec | 0.046 sec |
| district | 467 | 0.144 sec | 0.046 sec |
| county | 132 | 0.141 sec | 0.023 sec |

可以看到，除了 `postcode1`，每个列的查询都变快了。

这张表的排序键是 `(postcode1, postcode2, addr1, addr2)`，这解释了为什么优化在 `postcode1` 列上不那么有效。

「提前退出」优化假设你会较早发现所有唯一值。但对 `postcode1` 做 `DISTINCT` 时，唯一值按定义是从头到尾分布的。我们不得不扫描（几乎）全部数据。

因此，对 `postcode1` 来说，我们既付了跟踪字典索引的开销，又仍然扫描了几乎整列，于是比之前扫描所有行的实现更慢。

> 💡 **译注**：这一小段是全文最值得读的地方——它把「优化生效的隐含前提」摊开讲了。字典编码的 DISTINCT 本质上是「用空间换时间」的赌注：赌你能在扫完之前集齐所有字典项。一旦这一列的物理顺序与取值分布正相关（排序键首列就是典型），提前退出就永远等不到，你只剩额外维护一个「已见集合」的成本。所以见到新版本变快，别急着全表升级；先看你要 DISTINCT 的列是不是排序键的前缀列。

## 用等价集合为 SEMI JOIN 下推过滤条件

### 由 Dmitry Novik 贡献

semi join 是一种根据「另一行集中是否存在对应行」来过滤当前行集的方式。

`LEFT SEMI JOIN` 返回左表中「在右表存在匹配行」的那些行。`RIGHT SEMI JOIN` 返回右表中「在左表存在匹配行」的那些行。

> 更详细的解释可以看我们 [ClickHouse join 系列的第一部分](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#left--right-semi-join)。

让我们看每种 semi join 的例子，先从 `LEFT SEMI JOIN` 开始：

```sql
-- 返回有订单的用户
SELECT * FROM users
LEFT SEMI JOIN orders ON users.id = orders.user_id
```

以及 `RIGHT SEMI JOIN`：

```sql
-- 返回有匹配用户的订单
SELECT * FROM users
RIGHT SEMI JOIN orders ON users.id = orders.user_id
```

ClickHouse 25.12 通过把过滤条件下推到查询执行的更早阶段来优化 `SEMI JOIN` 查询。这意味着当你的 SEMI JOIN 带有过滤条件时，优化器现在能用「等价列集合」——通过 join 条件已知相等的那些列——把这些条件下推到表扫描层。

没有谓词下推时，你可能要先扫完整个右表（或左表）才做过滤。有了这项优化，先过滤，再拿更小的数据集去检查存在性。

让我们借 UK 房价数据集看看这项优化如何工作。下面的查询找出「2023 年成交、且该房产在 2022 年也成交过」的记录：

```sql
 SELECT DISTINCT street, town, postcode1, date, price
  FROM uk_price_paid p1
  LEFT SEMI JOIN uk_price_paid p2
    ON p1.addr1 = p2.addr1
    AND p1.street = p2.street
    AND p1.postcode1 = p2.postcode1
    AND p2.date BETWEEN '2022-01-01' AND '2022-12-31'
  WHERE p1.date BETWEEN '2023-01-01' AND '2023-12-31'
  ORDER BY p1.price DESC
  LIMIT 10;
```

```shell
┌─street────────────┬─town─────────┬─postcode1─┬───────date─┬────price─┐
│ MOULSECOOMB WAY   │ BRIGHTON     │ BN2       │ 2023-05-03 │ 97483948 │
│ GLEBE PLACE       │ LONDON       │ SW3       │ 2023-10-18 │ 68250000 │
│ THREE QUEENS LANE │ BRISTOL      │ BS1       │ 2023-12-28 │ 55859292 │
│ MARGATE ROAD      │ BROADSTAIRS  │ CT10      │ 2023-04-20 │ 54077847 │
│ BATH ROAD         │ WEST DRAYTON │ UB7       │ 2023-10-20 │ 54000000 │
│ PARK STREET       │ LONDON       │ W1K       │ 2023-09-07 │ 52625000 │
│ LINKS ROAD        │ MORPETH      │ NE65      │ 2023-02-28 │ 50090677 │
│ BILTON WAY        │ ENFIELD      │ EN3       │ 2023-08-18 │ 50017255 │
│ OLYMPIC WAY       │ WEMBLEY      │ HA9       │ 2023-08-04 │ 43096020 │
│ BLACKACRE ROAD    │ IPSWICH      │ IP6       │ 2023-11-14 │ 36990000 │
└───────────────────┴──────────────┴───────────┴────────────┴──────────┘
```

如果在 25.11 上跑这个查询：

```shell
10 rows in set. Elapsed: 1.134 sec. Processed 59.22 million rows, 1.22 GB (52.22 million rows/s., 1.08 GB/s.)

10 rows in set. Elapsed: 1.295 sec. Processed 57.69 million rows, 1.18 GB (44.56 million rows/s., 913.69 MB/s.)

10 rows in set. Elapsed: 1.320 sec. Processed 60.90 million rows, 1.26 GB (46.13 million rows/s., 952.93 MB/s.)
```

然后在 25.12 上：

```shell
10 rows in set. Elapsed: 0.818 sec. Processed 60.18 million rows, 940.56 MB (73.55 million rows/s., 1.15 GB/s.)

10 rows in set. Elapsed: 0.800 sec. Processed 60.90 million rows, 953.67 MB (76.12 million rows/s., 1.19 GB/s.)

10 rows in set. Elapsed: 0.741 sec. Processed 55.61 million rows, 856.55 MB (75.02 million rows/s., 1.16 GB/s.)
```

取各自最快的一次，查询在 ClickHouse 25.12 上快了约 30%。我们也能看到从磁盘读取的数据量减少了约 30%。

## 总结

- 这四项里真正的「礼物」是三项引擎优化，而不是两项终端显示改进——数字分组高亮和数值提示改善的是读结果集的体验，`distinctJSONPaths`、`DISTINCT`、`SEMI JOIN` 改善的是账单和延迟。
- **优化是否生效取决于数据布局，而非版本号**：`distinctJSONPaths` 收益随 part 数量而非行数增长；LowCardinality `DISTINCT` 收益取决于唯一值能否被提前集齐；`SEMI JOIN` 下推收益取决于 join 列与过滤列是否构成等价集合。
- **唯一退步值得记住**：`postcode1` 从 0.017 秒变成 0.033 秒。原因是它是排序键首列，唯一值均匀铺满整列，「提前退出」的假设直接失效，只剩额外开销。
- **读性能数据要看第二行**：`SEMI JOIN` 例子里行数几乎没变（约 6000 万），但读盘从 1.22 GB 降到 856 MB——收益来自列裁剪与扫描范围收缩，不是行数减少。
- **适用边界**：这些是 25.11 → 25.12 的对比数据。打算升级时，先用自己表上的真实查询验证，尤其是依赖排序键顺序的 `DISTINCT`、以及 JSON 列 part 数量已经很多（频繁小批量写入）的场景。
