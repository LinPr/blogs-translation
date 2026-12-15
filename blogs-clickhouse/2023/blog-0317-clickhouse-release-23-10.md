# ClickHouse 23.10 版本发布

> 原文标题：ClickHouse Release 23.10
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-10
> 发布日期：2023-11-13
> 原文作者：ClickHouse

---

## 核心要点

- 23.10 包含 **23 个新功能、26 项性能优化、60 个 bug 修复**，三个精选特性是 LTTB 降采样函数、`arrayFold` 和 `npy` 文件读取。
- **`largestTriangleThreeBuckets`**（LTTB）把 4537 个点降到 50 个点时，仍保留了原始曲线的局部极值，优于「每 10 分钟取平均」这种朴素降采样。
- 搭配 `clickhouse local` 与 `uplot`，一条 SQL 加一条管道命令就能画出折线图，无需额外可视化栈。
- **`arrayFold`** 等价于 JavaScript 的 `Array.reduce`，接受 lambda 与初始累加值，能实现聚合、过滤、映射、分组乃至重建任意版本的文本。
- 用 `groupArray` + `arrayFold` + `arrayJoin` 的组合，只存「每行的变更」就能还原出任意历史版本的全文，示例中 7 条变更即可推演出 4 行文本。
- **`npy` 支持**让 Hugging Face 上「向量存 npy、元数据存 Parquet」的数据集可以直接用 SQL 合并；但为了按行号 join 必须设 `max_threads = 1`，示例 282 万行耗时 168.9 秒。

## 导读

这是 ClickHouse 23.10 的发布说明，三个特性分别对应三种不同的使用姿态。LTTB 是给「可视化数据太多、画不动」的人的：算法本身不新，但被做成了 SQL 函数，配合 clickhouse local 与 uplot 就构成一条极简的作图流水线。`arrayFold` 是给「想在 SQL 里表达累积状态」的人的：文章用求和的例子入门，再用一个「无限版本回溯的文本编辑器」把它推到极限，最后落到一年前那道 git blame 挑战题上。`npy` 支持是给「向量检索与机器学习数据集」的人的：它把原本需要写 Python 才能做的 npy + Parquet 合并变成了纯 SQL，但也诚实地说明了性能还不如专用脚本。读完你能知道这三件事各自的门槛在哪。

---

## 发布摘要

23 个新功能。26 项性能优化。60 个 bug 修复。

下面只是精选特性中的一小部分……但这次发布还涵盖新的 `SHOW MERGES` 和 `SHOW SETTINGS` 命令，新的 `byteSwap`、`arrayRandomSample`、`jsonMergePatch`、`formatQuery`、`formatQuerySingleLine` 函数，`argMin` 与 `argMax` 作为 combinator，带分区的参数化 `ALTER` 命令，能返回更好列名的 `untuple` 函数，强制使用 projection，允许没有主键的表，以及更多更多（详见[变更日志](https://clickhouse.com/docs/en/whats-new/changelog#clickhouse-release-2310-2023-11-02)）。

## 新贡献者

和往常一样，特别欢迎所有在 23.10 中首次贡献代码的人！ClickHouse 的流行很大程度上归功于社区的努力。看着社区成长，总是让人心存敬畏。

如果你在这里看到了自己的名字，请联系我们……当然，我们也会在 Twitter 等地方找到你。

*AN, Aleksa Cukovic, Alexander Nikolaev, Avery Fischer, Daniel Byta, Dorota Szeremeta, Ethan Shea, FFish, Gabriel Archer, Itay Israelov, Jens Hoevenaars, Jihyuk Bok, Joey Wang, Johnny, Joris Clement, Lirikl, Max K, Priyansh Agrawal, Sinan, Srikanth Chekuri, Stas Morozov, Vlad Seliverstov, bhavuk2002, guoxiaolong, huzhicheng, monchickey, pdy, wxybear, yokofly*

<iframe width="768" height="432" src="https://www.youtube.com/embed/PGQS6uPb970?si=qYjNqsq6q7htSB5j" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## Largest Triangle Three Buckets


#### 由 Sinan 贡献

Largest Triangle Three Buckets 是一种对数据降采样、以便更易可视化的算法。它试图在减少点数的同时保留原始数据在视觉上的相似性。特别值得一提的是，它非常擅长保留局部最小值和最大值，而这两类特征在其他降采样方法里常常被抹掉。

我们借助 [Kaggle SF Bay Area Bike Share](https://www.kaggle.com/datasets/benhamner/sf-bay-area-bike-share?select=status.csv) 数据集来看它是怎么工作的。这份数据集包含一个 CSV 文件，按分钟跟踪每个站点的可用车桩数量。

先建一个数据库：

```sql
CREATE DATABASE BikeShare;
USE BikeShare;
```

然后建一张 `status` 表，用 status.csv 填充：

```sql
create table status engine MergeTree order by (station_id, time) AS
from file('Bay Area Bikes.zip :: status.csv', CSVWithNames)
SELECT *
SETTINGS schema_inference_make_columns_nullable=0;

SELECT formatReadableQuantity(count(*))
FROM status

┌─formatReadableQuantity(count())─┐
│ 71.98 million                   │
└─────────────────────────────────┘
```

原始数据。

我们先看某个站点在几天时间里的原始数据。下面的查询会返回 4,537 个点，存放在文件 raw.sql 中：

```sql
from BikeShare.status select toUnixTimestamp64Milli(time), docks_available
where toDate(time) >= '2013-08-29' and toDate(time) <= '2013-09-01'
and station_id = 70
FORMAT CSV
```

我们可以通过下面的查询把可用车桩数随时间的变化可视化出来：

```shell
clickhouse local --path bikeshare.chdb < raw.sql |
uplot line -d, -w 100 -t "Raw Data"
```

![triangle_01.png](https://clickhouse.com/uploads/triangle_01_739d2cbad6.png)

接下来看看把点数减少约 10 倍会发生什么。做法是对每 10 分钟一桶内的点取平均。这个查询存放在文件 avg.sql 中：

```sql
WITH buckets AS (
  SELECT
    toStartOfInterval(time, INTERVAL 10 minute) AS bucket,
    AVG(docks_available) AS average_docks_available,
    AVG(toUnixTimestamp64Milli(time)) AS average_bucket_time
  FROM BikeShare.status
  where toDate(time) >= '2013-08-29' and toDate(time) <= '2013-09-01'
  AND (station_id = 70)
  GROUP BY bucket
  ORDER BY bucket
)
SELECT average_bucket_time, average_docks_available
FROM buckets
FORMAT CSV
```

可以这样生成可视化：

```shell
clickhouse local --path bikeshare.chdb < avg.sql |
uplot line -d, -w 100 -t "Average every 5 mins"
```
![triangle_04.png](https://clickhouse.com/uploads/triangle_04_baee8d72d9.png)

这种降采样还不算差，但它丢失了曲线形状中一些更微妙的变化。丢失的变化在原始数据可视化上用红圈标了出来：

![triangle_02.png](https://clickhouse.com/uploads/triangle_02_f206756fe7.png)

看看 Largest Triangle Three Buckets 算法表现如何。查询（lttb.sql）如下：

```sql
from BikeShare.status
select untuple(arrayJoin(
  largestTriangleThreeBuckets(50)(
    toUnixTimestamp64Milli(time), docks_available
)))
where toDate(time) >= '2013-08-29' and toDate(time) <= '2013-09-01' AND station_id = 70
FORMAT CSV
```
可以这样生成可视化：

```shell
clickhouse local --path bikeshare.chdb < lttb.sql |
uplot line -d, -w 100 -t "Largest Triangle Three Buckets"
```

![triangle_05.png](https://clickhouse.com/uploads/triangle_05_36cb979221.png)

从视觉上检查，这个版本的可视化只丢失了下面这些局部最小值：

![triangle_03.png](https://clickhouse.com/uploads/triangle_03_60769582cc.png)

> 💡 **译注**：LTTB 的关键在于「怎么挑点」。朴素降采样（取平均、等间隔抽样）会把一段尖峰摊平——平均值永远落在尖峰旁边，而等间隔抽样的采样点大概率错过峰顶。LTTB 的做法是把数据按数量分成桶，每个桶里选出与「前一个选中点 + 后一个桶的均值点」构成的三角形面积最大的那个点：面积最大意味着这个点离前后两点的连线最远，也就是视觉上最不可替代的那一个。这样它天然偏好极值点，代价是算法需要知道后一个桶的位置，所以在 SQL 里它是个聚合函数而不是标量函数。

## arrayFold

#### 由 Lirikl 贡献

ClickHouse 为 SQL 提供了大量扩展和强大的改进，使它更适合分析型任务。这种「SQL 超集」的一个例子是对数组的广泛支持。数组对 Python、JavaScript 等语言的用户来说并不陌生，它们通常很适合以优雅简洁的方式建模和解决各类问题。ClickHouse [拥有](https://clickhouse.com/docs/en/sql-reference/functions/array-functions) 70 多个处理数组的函数，其中很多是[高阶函数](https://clickhouse.com/docs/en/sql-reference/functions#higher-order-functions---operator-and-lambdaparams-expr-function)，提供了很高的抽象层次，让你能以简洁、声明式的方式表达对数组的复杂操作。我们很自豪地宣布，这一族数组函数现在有了一个新的、[期盼已久](https://clickhouse.com/docs/en/getting-started/example-datasets/github#git-blame)、也最强大的成员：[arrayFold](https://clickhouse.com/docs/en/sql-reference/functions/array-functions#arrayfold)。

`arrayFold` 等价于 JavaScript 中的 [Array.reduce 函数](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Array/reduce)，它通过把 [lambda 函数](https://clickhouse.com/docs/en/sql-reference/functions#higher-order-functions---operator-and-lambdaparams-expr-function)累积地应用到数组元素上，从左到右折叠（fold）或归约（reduce）数组中的元素——从最左边的元素开始，每处理一个元素就累积一份结果。这个累积过程可以理解为把数组元素「折叠」到一起。

下面是一个简单的例子，用 `arrayFold` 计算数组 `[10, 20, 30]` 所有元素的和：

```sql
SELECT arrayFold((acc, v) -> (acc + v), [10, 20, 30],  0::UInt64) AS sum

┌─sum─┐
│  60 │
└─────┘
```

注意在上面的 `arrayFold` 调用中，我们同时传入了 lambda 函数 `(acc, v) -> (acc + v)` 和初始累加值 `0`。

随后 lambda 函数被调用，`acc` 设为初始累加值 `0`，`v` 设为第一个（最左边）数组元素 `10`。接着 lambda 函数再次被调用，`acc` 设为上一步的结果，`v` 设为第二个数组元素 `20`。这个过程持续下去，从左到右迭代地折叠数组元素，直到数组末尾，产出最终结果 `60`。

下图可视化了 lambda 函数体中的 `+` 运算符如何从初始累加值开始，从左到右累积地作用到所有数组元素上：

![arrayfold.png](https://clickhouse.com/uploads/arrayfold_b10298dc1d.png)

上面这个例子只是入门。我们本来可以用 [arraySum](https://clickhouse.com/docs/en/sql-reference/functions/array-functions#arraysum) 或 [arrayReduce(`sum`)](https://clickhouse.com/docs/en/sql-reference/functions/array-functions#arrayreduce) 来计算所有数组元素的和。但 `arrayFold` 的能力远不止于此。它是 ClickHouse 数组函数家族中最通用、最灵活的成员之一，可以用来对数组执行范围广泛的操作，例如聚合、过滤、映射、分组，以及更复杂的任务。

能够 (1) 以 lambda 函数的形式提供自定义的折叠函数，并且 (2) 在每次迭代中持有、检视、塑造折叠状态（累加器），这个组合非常强大，能以简洁且可组合的方式完成复杂的数据处理。我们用一个更复杂的例子来演示。差不多正好一年前，我们[发起挑战](https://clickhouse.com/blog/clickhouse-git-community-commits)，请社区写出一条重建 `git blame` 命令的查询，第一个给出解法的人可以得到一件 T 恤。我们当时甚至提到：

> 「从提交历史重建这个结果特别有挑战——尤其是 ClickHouse 目前还没有那种会带着当前状态迭代的 arrayFold 函数。」

那么，现在就是[赢取](https://clickhouse.com/blog/clickhouse-git-community-commits#a-challenge) T 恤的机会了 🤗

下面是一个相关但简化了的例子：它建模一个由 ClickHouse 驱动的文本编辑器，提供无限的时间/版本穿梭能力——我们只存储每行的变更，并用 `arrayFold` 轻松重建任意版本（或任意时间点）的完整文本。

我们先建表来存储行变更历史（按版本记录，也可以用 DateTime 字段来跟踪变更时间）：

```sql
CREATE OR REPLACE TABLE line_changes
(
    version UInt32,
    line_change_type Enum('Add' = 1, 'Delete' = 2, 'Modify' = 3),
    line_number UInt32,
    line_content String
)
ENGINE = MergeTree
ORDER BY time;
```

我们存入一段行变更历史：

```sql
INSERT INTO default.line_changes VALUES
(1, 'Add'   , 1, 'ClickHouse provides SQL'),
(2, 'Add'   , 2, 'with improvements'),
(3, 'Add'   , 3, 'that makes it more friendly for analytical tasks.'),
(4, 'Add'   , 2, 'with many extensions'),
(5, 'Modify', 3, 'and powerful improvements'),
(6, 'Delete', 1, ''),
(7, 'Add'   , 1, 'ClickHouse provides a superset of SQL');
```

我们再创建三个用户定义函数来操纵数组内容（创建这些 UDF 只是为了可读性；也可以把它们的主体内联到下面的主查询里）：

```sql
-- add a string (str) into an array (arr) at a specific position (pos)
CREATE OR REPLACE FUNCTION add AS (arr, pos, str) ->
  arrayConcat(arraySlice(arr, 1, pos-1), [str], arraySlice(arr, pos));

-- delete the element at a specific position (pos) from an array (arr)
CREATE OR REPLACE FUNCTION delete AS (arr, pos) ->
  arrayConcat(arraySlice(arr, 1, pos-1), arraySlice(arr, pos+1));

-- replace the element at a specific position (pos) in an array (arr)
CREATE OR REPLACE FUNCTION modify AS (arr, pos, str) ->
  arrayConcat(arraySlice(arr, 1, pos-1), [str], arraySlice(arr, pos+1));
```

再创建一个参数化视图，主查询里用到了 `arrayFold`：

```sql
CREATE OR REPLACE VIEW text_version AS
WITH T1 AS (
  SELECT arrayZip(
    groupArray(line_change_type),
    groupArray(line_number),
    groupArray(line_content)) as line_ops
  FROM (SELECT * FROM line_changes
        WHERE version <= {version:UInt32} ORDER BY version ASC)
)
SELECT arrayJoin(
  arrayFold((acc, v) ->
    if(v.'change_type' = 'Add',       add(acc, v.'line_nr', v.'content'),
    if(v.'change_type' = 'Delete', delete(acc, v.'line_nr'),
    if(v.'change_type' = 'Modify', modify(acc, v.'line_nr', v.'content'), []))),
    line_ops::Array(Tuple(change_type String, line_nr UInt32, content String)),
    []::Array(String))) as lines
FROM T1;
```

我们在文本版本之间穿梭：

```sql
SELECT * FROM text_version(version = 2);

┌─lines─────────────────────────────────────────────┐
│ ClickHouse provides SQL                           │
│ that makes it more friendly for analytical tasks. │
└───────────────────────────────────────────────────┘


SELECT * FROM text_version(version = 3);

┌─lines─────────────────────────────────────────────┐
│ ClickHouse provides SQL                           │
│ with improvements                                 │
│ that makes it more friendly for analytical tasks. │
└───────────────────────────────────────────────────┘


SELECT * FROM text_version(version = 7);

┌─lines─────────────────────────────────────────────┐
│ ClickHouse provides a superset of SQL             │
│ with many extensions                              │
│ and powerful improvements                         │
│ that makes it more friendly for analytical tasks. │
└───────────────────────────────────────────────────┘
```

在上面这个主查询里，我们用了一个 ClickHouse 的典型设计模式：用 [groupArray](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/grouparray) 聚合函数（临时）把表中的特定行值转成数组，这样就可以方便地用数组函数处理，再把结果通过 [arrayJoin](https://clickhouse.com/docs/en/sql-reference/functions/array-join) 聚合函数转回单独的表行。注意我们如何用 `arrayFold` 累积地重建某个文本版本：从空数组作为初始累加值开始，并用累加器数组内部的位置来表示行号。

> 💡 **译注**：这段示例的巧妙之处在于把「版本」换成了「变换序列」。数据库里只存了 7 条变更，但每一次 `text_version(version = N)` 都会把前 N 条变更依次折叠到一个字符串数组上——`add` 在指定位置插入、`delete` 移除、`modify` 替换，而数组下标天然就是行号。这就是为什么它能支持「任意时间点回溯」而不需要为每个版本存一份快照：存储量随变更数线性增长，而不是随版本数 × 文本长度增长。代价是重建某个早期版本仍要重放全部前缀变更，所以它适合变更不频繁、或需要审计轨迹的文本，而不是高频编辑的协作文档。

## 摄取 Numpy 数组

#### 由 Yarik Briukhovetskyi 贡献

今年早些时候，我们通过[两篇](https://clickhouse.com/blog/vector-search-clickhouse-p1)[系列文章](https://clickhouse.com/blog/vector-search-clickhouse-p2)探讨了 ClickHouse 对向量的支持。其中我们把来自 [LAION 数据集](https://laion.ai/blog/laion-5b/)的超过 20 亿条向量及其附属元数据加载进了 ClickHouse。这份数据集包含 20 多亿张图片及其说明文字（caption）的向量嵌入，采集自一次[分布式爬取](https://laion.ai/blog/laion-5b/#distributed-processing-of-common-crawl)。这些嵌入由一个多模态模型生成，使用户可以用文本搜索图片，反之亦然。

这些向量以 Numpy 数组的形式、通过流行的平台 HuggingFace 以[ `npy` 格式分发](https://huggingface.co/datasets/laion/laion2b-en-vit-l-14-embeddings/tree/main/img_emb)。每条向量还有以 [Parquet 文件形式提供的附属元数据](https://huggingface.co/datasets/laion/laion2b-en-vit-l-14-embeddings/tree/main/metadata)，包含说明文字、图片宽高，以及图片与文本之间的相似度得分等属性。

当时为了把这些数据插入 ClickHouse，我们不得不[写 Python 代码](https://github.com/ClickHouse/laion/blob/main/process.py)把 `npy` 文件与 Parquet 合并，目标是得到一张包含所有列的表。虽然 ClickHouse 对 Parquet 的支持很好，但并不支持 `npy` 格式。更麻烦的是，`npy` 文件被设计成只包含浮点数组，因此合并数据集必须按行号进行。对于涉及 2300 多个文件组、且能在文件级别轻松并行的场景，Python 方案已经够用，但当我们不能只用 clickhouse local 解决问题时，总感到沮丧！这个问题在其他由嵌入 + 元数据构成的 Hugging Face 数据集上也很常见。因此，一种轻量、无需写代码就能把这些数据加载进 ClickHouse 的方式是很有价值的。

在 23.10 中，ClickHouse 现在支持 `npy` 文件，让我们可以重新面对这个问题。

对 LAION 数据集来说，文件以 4 位数字后缀编号，例如 `text_emb_0023.npy`、`metadata_0023.parquet`，相同后缀表示同一个子集。每个子集有 3 个文件：一个装图片嵌入的 `npy`、一个装文本嵌入的 `npy`，以及一个 Parquet 元数据文件。

```sql
SELECT array AS text_emb
FROM file('input/text_emb/text_emb_0000.npy')
LIMIT 1
FORMAT Vertical

Row 1:
──────
text_emb: [-0.0126877,0.0196686,..,0.0177155,0.00206757]

1 row in set. Elapsed: 0.001 sec.


SELECT *
FROM file('input/metadata/metadata_0000.parquet')
LIMIT 1
FORMAT Vertical
SETTINGS input_format_parquet_skip_columns_with_unsupported_types_in_schema_inference = 1

Row 1:
──────
image_path:   	185120009
caption:     	Color version PULP FICTION alternative poster art
NSFW:        	UNLIKELY
similarity:  	0.33966901898384094
LICENSE:     	?
url:         	http://cdn.shopify.com/s/files/1/0282/0804/products/pulp_1024x1024.jpg?v=1474264437
key:         	185120009
status:      	success
width:       	384
height:      	512
original_width:  768
original_height: 1024
exif:        	{"Image Orientation": "Horizontal (normal)", "Image XResolution": "100", "Image YResolution": "100", "Image ResolutionUnit": "Pixels/Inch", "Image YCbCrPositioning": "Centered", "Image ExifOffset": "102", "EXIF ExifVersion": "0210", "EXIF ComponentsConfiguration": "YCbCr", "EXIF FlashPixVersion": "0100", "EXIF ColorSpace": "Uncalibrated", "EXIF ExifImageWidth": "768", "EXIF ExifImageLength": "1024"}
md5:         	46c4bbab739a2b71639fb5a3a4035b36

1 row in set. Elapsed: 0.167 sec.
```

ClickHouse 的文件读取与查询执行高度并行化以追求性能。乱序读取通常是快速解析与读取的关键。然而要合并这些数据集，我们需要确保所有文件都按顺序读取，才能按行号 join。因此我们必须使用 `max_threads=1`。窗口函数 `row_number() OVER () AS rn` 给出一个行号，我们据此 join 数据集。于是，替代我们自定义 Python 的查询是：

```sql
INSERT INTO FUNCTION file('0000.parquet')
SELECT *
FROM
(
	SELECT
    	row_number() OVER () AS rn,
    	*
	FROM file('input/metadata/metadata_0000.parquet')
) AS metadata
INNER JOIN
(
	SELECT *
	FROM
	(
    	SELECT
        	row_number() OVER () AS rn,
        	array AS text_emb
    	FROM file('input/text_emb/text_emb_0000.npy')
	) AS text_emb
	INNER JOIN
	(
    	SELECT
        	row_number() OVER () AS rn,
        	array AS img_emd
    	FROM file('input/img_emb/img_emb_0000.npy')
	) AS img_emd USING (rn)
) AS emb USING (rn)
SETTINGS max_threads = 1, input_format_parquet_skip_columns_with_unsupported_types_in_schema_inference = 1

0 rows in set. Elapsed: 168.860 sec. Processed 2.82 million rows, 3.08 GB (16.68 thousand rows/s., 18.23 MB/s.)
```

这里我们把后缀为 `0000` 的 `npy` 文件与 parquet 文件 join 起来，并把结果输出到新的 `0000.parquet` 文件。这个例子很容易改造成[直接从 Hugging Face 读取文件](https://clickhouse.com/blog/query-analyze-hugging-face-datasets-with-clickhouse)。

关于性能还有一点小说明。上面的做法并不比原来的 Python 实现（耗时 227 秒）快很多，内存效率也更差——因为 Python 实现是逐 block 完成 join 的，在这一点上我们的 Python 脚本因为是针对问题定制的方案而占了优势。我们还被迫用单线程读取以保留行序。不过它是通用的，对大多数数据集已经够用。对于那些想跨多个文件并行处理的人，也可以用一条相对简单的 bash 命令实现。

{{< figure src="/images/posts/clickhouse/blog-0317-clickhouse-release-23-10/01-flow.svg" caption="npy 合并链路的约束：npy 只有浮点数组、没有列名，因此只能靠 row_number 对行号 join，而保序又要求 max_threads = 1，并行度与正确性在这里互斥。" >}}

---

## 总结

- **LTTB 是「保形降采样」而不是「平滑」**：它按桶挑出构成最大三角形面积的点，因而偏好极值；4537 点降到 50 点时仍保留了主要的局部峰谷，但仍会丢失个别细节。
- **`arrayFold` 让 SQL 有了显式的累积状态**：`f(acc, v)` 加初始值的形式与 JS 的 `reduce` 一致，`acc` 可以是数组、元组等任意结构，因此能承载「逐行重放」这种有状态逻辑。
- **`groupArray` → `arrayFold` → `arrayJoin` 是 ClickHouse 的常用组合**：先把行聚成数组以便整体处理，折叠完成后再拆回行；这类写法在需要顺序语义的批处理里很好用。
- **`npy` 支持解决的是「无代码合并嵌入与元数据」**：它把原本必须写 Python 的流程搬进 SQL，代价是要用 `max_threads = 1` 保序，性能未必优于专用脚本（示例 168.9 秒 vs Python 227 秒，差距不大且内存更差）。
- **这两条路径的取舍是一致的**：想在 SQL 里表达复杂逻辑，就要接受「顺序」带来的并行度损失；想并行，就得让每一步都无状态、可乱序。

一句话概括：23.10 的三个特性都在扩张 SQL 的表达边界——把降采样、折叠、向量文件读取变成一条查询。
