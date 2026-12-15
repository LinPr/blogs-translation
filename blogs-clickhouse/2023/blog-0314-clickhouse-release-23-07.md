# ClickHouse 23.7 版本发布

> 原文标题：ClickHouse Release 23.7
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-07
> 发布日期：2023-08-30
> 原文作者：ClickHouse

---

## 核心要点

- 23.7 包含 **31 个新功能、16 项性能优化、47 个 bug 修复**，重点在 Parquet 写入、稀疏列编码和查询语言扩展。
- **Parquet 写入最高提速 6 倍**：英国房价数据集（2827 万行、4.66 GB）在 23.6 上导出耗时 19.9 秒，23.7 上降到 11.6 秒，吞吐从 142 万行/秒升到 242 万行/秒。
- **稀疏列（Sparse columns）默认启用**：触发阈值 `ratio_of_defaults_for_sparse_serialization` 从 `1.0`（等于关闭）改为 `0.9375`，默认值占比超过 93.75% 即只写非默认值。
- 稀疏编码只落盘非默认值，另写一条 offsets 流记录「每个非默认值前有多少个默认值」，查询时合并还原，对用户完全透明。
- **PRQL 进入实验性支持**：一种编译到 SQL 的管道式查询语言，由社区贡献；`clickhouse-client` 会把 PRQL 编译出的等价 SQL 一并打印出来。
- 收益最大的场景是 schema 不严格的写入（如键变化极大的 JSON），列里只有少数行有值时几乎不需要付出额外存储代价。

## 导读

这是 ClickHouse 23.7 的发布说明，全文只挑了三件事细讲，但每件都带着可复跑的数据。第一条是 Parquet 写入：此前几个版本的重点一直在「读得更快」，这次补上了「写得更快」，用英国房价数据集把 19.9 秒压到 11.6 秒。第二条是稀疏列默认开启——一个此前需要手动改设置才能真正生效的压缩特性，文章的图示解释了它为什么能在只写非默认值的同时仍然还原出完整列。第三条是实验性的 PRQL 支持，作者顺带表达了对 SQL 生命力的判断。读完你能判断哪些特性可以在自己的集群上直接享受，哪些还要等（比如 PRQL 只是实验性）。

---

## 发布摘要

31 个新功能。

16 项性能优化。

47 个 bug 修复。

下面只是精选特性中的一小部分。但值得注意的是，有几项特性现在已经生产可用，或者已经被默认启用。你可以在本文末尾找到它们。

## 新贡献者

特别欢迎所有在 23.7 中首次贡献代码的人！ClickHouse 的流行很大程度上归功于社区的努力。看着社区成长，总是让人心存敬畏。

如果你在这里看到了自己的名字，请联系我们……当然，我们也会在 Twitter 等地方找到你。

*Alex Cheng, AlexBykovski, Chen768959, John Spurlock, Mikhail Koviazin, Rory Crispin, Samuel Colvin, Sanjam Panda, Song Liyong, StianBerger, Vitaliy Pashkov, Yarik Briukhovetskyi, Zach Naimon, chen768959, dheerajathrey, lcjh, pedro.riera, therealnick233, timfursov, velavokr, xiao, xiaolei565, xuelei, yariks5s*

<iframe width="768" height="432" src="https://www.youtube.com/embed/TI1kONfON18?si=4CUzB4ReFEOOG6vx" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## Parquet 写入改进（Michael Kolupaev）

近几个月，ClickHouse 对 Parquet 文件格式做了大量读取侧的改进。除了[把读取按 row group 并行化](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups#parallelized-reads)和[利用元数据做过滤](https://github.com/ClickHouse/ClickHouse/pull/52951)之外，我们甚至还专门确保了对 [Hugging Face 数据集的查询得到优化](https://github.com/ClickHouse/ClickHouse/pull/53281)。我们清楚这种文件格式无处不在，并且常常是 clickhouse-local 本地分析、数据迁移这类任务的基础。我们对改进 Parquet 支持的持续投入，以及对速度的执念，已经带来了回报，并体现在最近[公开基准测试](https://benchmark.clickhouse.com/)中的进步。

![benchmark_23_7.png](https://clickhouse.com/uploads/benchmark_23_7_21ca5bbf57.png)

当然，读 Parquet 只是故事的一半。用户总需要把 ClickHouse 数据写成 Parquet，往往是在反向 ETL 流程里，或者需要把分析结果分享出去。因此我们很高兴地宣布，从 23.7 起，写 Parquet 的速度最高提升到 6 倍。

我们用[英国房价数据](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)举个例子。下面用 `clickhouse-local` 从一个公开托管在 S3 上的 Parquet 文件导入数据。

```sql
CREATE TABLE uk_house_price
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2)
SETTINGS allow_nullable_key = 1 AS
SELECT *
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices.parquet')

0 rows in set. Elapsed: 40.550 sec. Processed 28.28 million rows, 4.67 GB (697.33 thousand rows/s., 115.15 MB/s.)
```

用 23.6 导出这份数据集，速度依然相当可观，接近 150 万行/秒。

```sql
SELECT *
FROM uk_house_price
INTO OUTFILE 'london-prices.parquet'

28276228 rows in set. Elapsed: 19.901 sec. Processed 28.20 million rows, 4.66 GB (1.42 million rows/s., 233.98 MB/s.)
```

用 23.7 导出同一份数据集，改进非常显著，总耗时几乎减半！实际效果会因场景而异，最高可以看到 6 倍提升。

```sql
SELECT *
FROM uk_house_price
INTO OUTFILE 'london-prices.parquet'
28276228 rows in set. Elapsed: 11.649 sec. Processed 28.24 million rows, 4.66 GB (2.42 million rows/s., 400.39 MB/s.)
```

## 稀疏列默认启用（Anton Popov）

稀疏列在 ClickHouse 里[已经存在一段时间](https://clickhouse.com/blog/whats-new-in-clickhouse-22-1#sparse-encoding-for-columns)，但在 23.7 之前需要显式开启。这项优化的目标是减少一列写入的总数据量：当检测到大量默认值时，动态切换编码格式。除了提升压缩率，它还能改善查询性能与内存效率。

在 23.7 中，该特性默认启用。在能应用这种编码的场景下，用户会立即看到压缩与性能的改善。

在写入 data part 时（插入与 merge 时都会发生），ClickHouse 会计算每一列默认值的比例。如果超过配置的阈值，就只写入该列的非默认值。为了保留哪些行是默认值，会额外写一条包含 offsets 编码的流。这些信息在查询时合并，因此这项优化对用户完全透明。下图展示了这一过程：

![sparse_columns.png](https://clickhouse.com/uploads/sparse_columns_b0922ab125.png)

*对于 ① 列 `s` 这种包含稀疏值的列，ClickHouse 只把非默认值写入 ② 磁盘上的列文件，同时写入 ③ 一个额外文件，其中包含非默认值位置的稀疏编码：对每个非默认值，记录它前面紧挨着多少个默认值。查询时，我们依据这份编码构造出 ④ 带直接 offset 的内存表示。磁盘上的稀疏编码变体仍然包含重复值。*

在 23.7 之前，用户必须显式修改控制稀疏列编码触发阈值的设置来启用稀疏列——[ratio_of_defaults_for_sparse_serialization](https://clickhouse.com/docs/zh/operations/settings/merge-tree-settings#ratio_of_defaults_for_sparse_serialization)。该设置的默认值是 1.0，等于实际上禁用了这个特性。在 23.7 中，这个值默认为 0.9375。

我们预期稀疏列即使对高度结构化的数据也有收益，但对于 schema 不那么严格的写入场景（例如键变化极大的 JSON），改进会更明显。在这些场景里，一列只有少数几行有值，用户几乎不需要为它付出额外开销——可能带来显著的空间节省。

> 💡 **译注**：为什么阈值是 0.9375 而不是更低？稀疏编码并不「免费」：它要为每个非默认值额外记录「前面有多少个默认值」，这份 offsets 流的开销随非默认值数量线性增长，而省下的只是默认值占用的空间。只有当默认值占比高到一定程度、省下的空间大于 offsets 的开销时，总大小才会真正下降。1.0 意味着「100% 都是默认值才启用」，实际上等于关闭；0.9375 相当于「超过 15/16 是默认值就启用」，把那些 90% 以上为空的列纳入优化范围。这也是为什么收益最明显的是 JSON 这类键稀疏的场景——列里绝大多数行都是空值。

{{< figure src="/images/posts/clickhouse/blog-0314-clickhouse-release-23-07/01-flow.svg" caption="稀疏列的写入与查询路径：写入 data part 时按列统计默认值占比，超过阈值就只落非默认值并另写一条 offsets 流，查询时合并两条流还原出完整列。" >}}

虽然我们预期公开的 ClickBench 基准测试会有改善，但默认启用这项优化带来的收益幅度[仍然是个惊喜](https://pastila.nl/?00c2279f/0f8724ee7e39d8abfcb76ebad2f7f382.html)。

![benchmark_2_23_7.png](https://clickhouse.com/uploads/benchmark_2_23_7_3af0e4b9ea.png)

## PRQL 实验性支持（János Benjamin Antal）

在 ClickHouse，我们坚信 SQL 是所有查询语言中的教父，几乎能解决任何数据问题。历史上曾有无数语言试图与 SQL 比肩或取代它，成败各异。新的查询语言层出不穷，但往往同样迅速地消失。SQL 的生命力，以及它在各个版本中被纳入众多数据存储系统的事实，证明了它的持久意义。不过，我们也承认在用户熟悉的地盘上与他们互动很重要，也清楚有些语言确实比 SQL 更适合某些用例。如果我们看到某个查询语言获得足够的采用与需求，就会考虑提供支持，并且一直欢迎社区 PR！正是得益于这样一份社区贡献，PRQL 现在以实验性特性的形式在 ClickHouse 中得到了支持。

[PRQL](https://prql-lang.org/)（Pipelined Relational Query Language，读作 "Prequel"）把自己定位为「一个简单、强大、管道式的 SQL 替代品」。这种管道式的[语法已被证明很受欢迎](https://github.com/PRQL/prql)，贡献者社区也在不断壮大。通过把变换串成管道，原本复杂的 SQL 查询可以被优雅地组合出来。在 ClickHouse，我们能看到这种查询构造方式有一些潜在的有趣应用，尤其是在用户做搜索与探索的用例里——可观测性也许就是其中之一？

PRQL 除了[文档完善](https://prql-lang.org/book/)，用户还可以在[公开的 playground](https://prql-lang.org/playground/) 里试用。我们用英国房价数据集看几个简单的例子。假设我们想找出伦敦房价最高的几个区：

```sql
from uk_house_price

filter town == 'LONDON'
group district (
  aggregate {
	avg_price = average price
  }
)
sort {-avg_price}
take 1..10


SELECT
	district,
	AVG(price) AS avg_price
FROM uk_house_price
WHERE town = 'LONDON'
GROUP BY district
ORDER BY avg_price DESC
LIMIT 10

┌─district───────────────┬──────────avg_price─┐
│ CITY OF LONDON     	 │  2016389.321229964 │
│ CITY OF WESTMINSTER	 │  1107261.809839673 │
│ KENSINGTON AND CHELSEA │ 1105730.3371717487 │
│ CAMDEN             	 │  752077.7613715645 │
│ RICHMOND UPON THAMES   │  644835.3877018511 │
│ HAMMERSMITH AND FULHAM │  590308.6679440506 │
│ HOUNSLOW           	 │  574833.3599378078 │
│ ISLINGTON          	 │   531522.146523729 │
│ HARLOW             	 │         	   500000 │
│ WANDSWORTH         	 │  464798.7692006684 │
└────────────────────────┴────────────────────┘

10 rows in set. Elapsed: 0.079 sec.
```

如上所示，ClickHouse 会把 PRQL 查询编译成的等价 SQL 语句一并返回给我们。

还有一个对经验不足的 SQL 用户来说更有挑战的查询：在每个分组内，找出某一列最大的一行。例如下面这段，找出英国每个邮编下最贵的房子，再按价格排序：

```sql
from uk_house_price
filter town == 'LONDON'
filter postcode1 != ''
select {
  postcode1, street, price
}
group postcode1 (
  sort {-price}
  take 1
)
sort {-price}
take 1..10

WITH table_0 AS
	(
    	SELECT
        	postcode1,
        	street,
        	price
    	FROM uk_house_price
    	WHERE (town = 'LONDON') AND (postcode1 != '')
    	ORDER BY
        	postcode1 ASC,
        	price DESC
    	LIMIT 1 BY postcode1
	)
SELECT
	postcode1,
	street,
	price
FROM table_0
ORDER BY price DESC
LIMIT 10

┌─postcode1─┬─street──────────┬─────price─┐
│ W1U   	│ BAKER STREET	  │ 594300000 │
│ W1J   	│ STANHOPE ROW	  │ 569200000 │
│ SE1   	│ SUMNER STREET   │ 448500000 │
│ E1    	│ BRAHAM STREET   │ 421364142 │
│ EC2V  	│ GRESHAM STREET  │ 411500000 │
│ SE10  	│ WATERVIEW DRIVE │ 400000000 │
│ EC1Y  	│ MALLOW STREET   │ 372600000 │
│ SW1H  	│ BROADWAY    	  │ 370000000 │
│ W1S   	│ NEW BOND STREET │ 366180000 │
│ EC4V  	│ CARTER LANE 	  │ 337000000 │
└───────────┴─────────────────┴───────────┘

10 rows in set. Elapsed: 0.498 sec. Processed 25.32 million rows, 574.02 MB (50.83 million rows/s., 1.15 GB/s.)
Peak memory usage: 60.70 MiB.
```

上面这段查询相对于等价 SQL 的简洁程度，相当有说服力。

作为一门编译到 SQL 的语言，我们很期待看到 PRQL 如何发展，以及在 ClickHouse 上会被用在哪些场景。如果你觉得 PRQL 有用，或者它帮你解决了什么问题，欢迎告诉我们！

---

## 总结

- **23.7 的三个重点是「写得更快、压得更小、写得顺手」**：Parquet 写出提速最高 6 倍，稀疏列默认开启，PRQL 成为实验性查询语言。31 个新功能、16 项优化、47 个修复是这一版的量级。
- **Parquet 写入的收益取决于数据形态**：官方示例里 2827 万行的导出从 19.9 秒降到 11.6 秒（约 1.7 倍），而 6 倍是上限而非保底，列数、类型、压缩设置都会影响结果。
- **稀疏列默认开启后无需改配置**，但如果你的列普遍接近稠密（默认值占比低于 93.75%），这项编码不会触发，行为与之前一致；想强制关闭可把 `ratio_of_defaults_for_sparse_serialization` 调回 `1.0`。
- **稀疏编码的代价是查询时要合并两条流**：只写非默认值省的是磁盘，读的时候仍要按 offsets 还原完整列，所以它的价值在「列很空」的数据上最大，而不是所有列都值得应用。
- **PRQL 目前只是实验性特性**，官方也明确表示是否支持一门新查询语言取决于采用度与需求；它适合探索式、管道式的查询构造，不适合作为生产环境的唯一入口。

一句话概括：23.7 把「读 Parquet 快」的优势补齐到了「写 Parquet 也快」，同时让一个长期存在但默认关闭的压缩优化真正开始发挥作用。
