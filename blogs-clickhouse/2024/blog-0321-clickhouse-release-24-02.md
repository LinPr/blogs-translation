# ClickHouse 24.2 版本发布

> 原文标题：ClickHouse Release 24.2
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-02
> 发布日期：2024-03-07

---

## 核心要点

- 24.2 包含 **18 个新特性、18 项性能优化、49 个缺陷修复**。
- **文件格式自动识别**：`file()` / `url()` / `s3()` / `hdfs()` / `azureBlobStorage()` 在文件没有合法扩展名时也能自动判定格式（JSON lines、Parquet 等）。
- **视图支持 `SQL SECURITY` / `DEFINER`**：用 `DEFINER = alice SQL SECURITY DEFINER` 定义的视图，可让 Bob 在不拥有底表权限的前提下查询视图结果。
- **距离函数向量化 + `dotProduct` 修复**：`cosineDistance`、`dotProduct`、`L2Distance` 在 x86 上利用 AVX-512 的 FMA 与 horizontal add-reduce，ARM 上走自动向量化；`dotProduct` 移除多余的内存拷贝后基准测试提速 **270 倍**，glove 数据集上余弦检索从 0.407 秒降到 0.286 秒（超过 25%）。
- **自适应异步插入（adaptive async insert）**：缓冲刷写超时从固定的 200 ms / 1000 ms 改为从 50 ms 起步、按插入频率自适应升降；示例中稀疏插入的延迟从 2.03 秒降到 0.07 秒。

## 导读

这是 24.2 的月度发布说明，回答的是「这一版里哪些改动会实际影响你的吞吐和延迟」。文章用五段可复现的实测展开：格式自动识别如何省掉每次都要写的 `FORMAT`、视图权限如何从「必须有权访问底表」变成「只授权视图」、向量检索为什么在内存装得下的数据集上会变成 CPU 受限，以及异步插入的固定超时为什么对稀疏写入特别不友好。读完你能判断该在什么时候打开自适应超时、什么时候该用归一化后的 `dotProduct` 替代 `cosineDistance`。

---

你能相信已经三月了吗？！时间过得真快，但一个月过去的好处是，我们又有一版 ClickHouse 让你把玩！

ClickHouse 24.2 包含 **18 个新特性** 🎁 **18 项性能优化** 🛷 **49 个缺陷修复** 🐛

## 新贡献者

一如既往，我们特别欢迎 24.2 中所有的新贡献者！ClickHouse 的流行在很大程度上要归功于社区的努力。看着这个社区不断成长，总让人心怀敬意。

以下是新贡献者的名字：

> johnnymatthews, AlexeyGrezz, Aris Tritas, Charlie, Fille, HowePa, Joshua Hildred, Juan Madurga, Kirill Nikiforov, Nickolaj Jepsen, Nikolai Fedorovskikh, Pablo Musa, Ronald Bradford, YenchangChan, conicliu, jktng, mikhnenko, rogeryk, una, Кирилл Гарбар_

提示：如果你好奇我们是怎么生成这份名单的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

如果你在这份名单里看到自己的名字，请联系我们……不过我们也会在 Twitter 等地方找到你。

[YouTube 视频：24.2 发布概览](https://www.youtube.com/watch?v=iN2y-TK8f3A)

你也可以[查看演示文稿](https://presentations.clickhouse.com/release_24.2/#)。

好，进入特性介绍！

## 自动识别文件格式

### 由 Pavel Kruglov 贡献

处理文件时，ClickHouse 会自动判断文件类型，即使它没有合法的扩展名。例如下面这个文件 `foo` 里装的是 JSON lines 格式的数据：

```bash
$ cat foo

{"name": "John Doe", "age": 30, "city": "New York"}
{"name": "Jane Doe", "age": 25, "city": "Los Angeles"}
{"name": "Jim Beam", "age": 35, "city": "Chicago"}
{"name": "Jill Hill", "age": 28, "city": "Houston"}
{"name": "Jack Black", "age": 40, "city": "Philadelphia"}
```

我们用 `file` 函数处理这个文件试试：

```sql
SELECT *
FROM file('foo')

┌─name───────┬─age─┬─city─────────┐
│ John Doe   │  30 │ New York     │
│ Jane Doe   │  25 │ Los Angeles  │
│ Jim Beam   │  35 │ Chicago      │
│ Jill Hill  │  28 │ Houston      │
│ Jack Black │  40 │ Philadelphia │
└────────────┴─────┴──────────────┘

5 rows in set. Elapsed: 0.003 sec.
```

挺酷。现在我们把这些内容写成 Parquet 格式：

```sql
SELECT *
FROM file('foo')
INTO OUTFILE 'bar'
FORMAT Parquet
```

那么我们能在不告诉 ClickHouse 格式的情况下读它吗？

```sql
SELECT *
FROM file('bar')

┌─name───────┬─age─┬─city─────────┐
│ John Doe   │  30 │ New York     │
│ Jane Doe   │  25 │ Los Angeles  │
│ Jim Beam   │  35 │ Chicago      │
│ Jill Hill  │  28 │ Houston      │
│ Jack Black │  40 │ Philadelphia │
└────────────┴─────┴──────────────┘

5 rows in set. Elapsed: 0.003 sec.
```

当然可以！自动识别从 URL 读取时同样有效。我们起一个本地 HTTP 服务来托管上面的文件：

```bash
python -m http.server
```

然后就可以这样读：

```sql
SELECT *
FROM url('http://localhost:8000/bar')

┌─name───────┬─age─┬─city─────────┐
│ John Doe   │  30 │ New York     │
│ Jane Doe   │  25 │ Los Angeles  │
│ Jim Beam   │  35 │ Chicago      │
│ Jill Hill  │  28 │ Houston      │
│ Jack Black │  40 │ Philadelphia │
└────────────┴─────┴──────────────┘
```

例子暂时给到这里，你也可以在 [`s3`](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)、[`hdfs`](https://clickhouse.com/docs/en/sql-reference/table-functions/hdfs) 和 [`azureBlobStorage`](https://clickhouse.com/docs/en/sql-reference/table-functions/azureBlobStorage) 表函数上用这个能力。

## Pretty 格式更好看了

### 由 RogerYK 贡献

如果你曾经需要快速解读查询结果里的大数字，这个特性就是为你准备的。
当你返回单个数值列时，如果该列的值大于 100 万，可读数量会以注释形式显示在数值旁边。

```sql
SELECT 765432198

┌─765432198─┐
│ 765432198 │ -- 765.43 million
└───────────┘
```

## 视图的安全控制

### 由 Artem Brustovetskii 贡献

在这个版本之前，如果你在表上定义了视图，用户要访问该视图，还必须拥有对底层表的访问权限。这并不理想，所以 24.2 为 [`CREATE VIEW`](https://clickhouse.com/docs/en/sql-reference/statements/create/view) 查询增加了 [`SQL SECURITY` 和 `DEFINER` 两项声明](https://clickhouse.com/docs/en/sql-reference/statements/create/view#sql_security)来解决这个问题。

假设我们公司有一张 payroll（工资）表，包含员工姓名、部门、薪资和地址信息。我们可能想让人事团队访问全部信息，同时允许其他用户只看到员工姓名和部门。

先建表并填充数据：

```sql
CREATE TABLE payroll (
  name String,
  address String,
  department LowCardinality(String),
  salary UInt32
)
Engine = MergeTree
ORDER BY name;
```

```sql
INSERT INTO payroll (`name`, `address`, `department`, `salary`) VALUES
('John Doe', '123 Maple Street, Anytown, AT 12345', 'HR', 50000),
('Jane Smith', '456 Oak Road, Sometown, ST 67890', 'Marketing', 55000),
('Emily Jones', '789 Pine Lane, Thistown, TT 11223', 'IT', 60000),
('Michael Brown', '321 Birch Blvd, Othertown, OT 44556', 'Sales', 52000),
('Sarah Davis', '654 Cedar Ave, Newcity, NC 77889', 'HR', 53000),
('Daniel Wilson', '987 Elm St, Oldtown, OT 99000', 'IT', 62000),
('Laura Martinez', '123 Spruce Way, Mytown, MT 22334', 'Marketing', 56000),
('James Garcia', '456 Fir Court, Yourtown, YT 33445', 'Sales', 51000);
```

我们有两个用户：人事团队的 Alice，以及工程团队的 Bob。Alice 有人事权限、可以访问 payroll 表，Bob 不行！

```sql
CREATE USER alice IDENTIFIED WITH sha256_password BY 'alice';
GRANT SELECT ON default.payroll TO alice;
GRANT SELECT ON default.employees TO alice  WITH GRANT OPTION;

CREATE USER bob IDENTIFIED WITH sha256_password BY 'bob';
```

Alice 创建一个叫 employees 的视图：

```sql
CREATE VIEW employees
DEFINER = alice SQL SECURITY DEFINER
AS
SELECT name, department
FROM payroll;
```

然后 Alice 把该视图的访问权限授予自己和 Bob：

```sql
GRANT SELECT ON default.employees TO alice;
GRANT SELECT ON default.employees TO bob;
```

接着我们以 Bob 登录：

```sql
clickhouse client -u bob
```

他可以查询 `employees` 表：

```sql
SELECT *
FROM employees

┌─name───────────┬─department─┐
│ Daniel Wilson  │ IT         │
│ Emily Jones    │ IT         │
│ James Garcia   │ Sales      │
│ Jane Smith     │ Marketing  │
│ John Doe       │ HR         │
│ Laura Martinez │ Marketing  │
│ Michael Brown  │ Sales      │
│ Sarah Davis    │ HR         │
└────────────────┴────────────┘
```

但他不能查询底层的 payroll 表，这正是我们期望的：

```sql
SELECT *
FROM payroll

Received exception from server (version 24.3.1):
Code: 497. DB::Exception: Received from localhost:9000. DB::Exception: bob: Not enough privileges. To execute this query, it's necessary to have the grant SELECT(name, address, department, salary) ON default.payroll. (ACCESS_DENIED)
```

## 向量化距离函数

### 由 Robert Schulze 贡献

在最近的博客里，我们[探讨过 ClickHouse 如何作为向量数据库使用](https://clickhouse.com/blog/vector-search-clickhouse-p2)——当用户需要高性能线性扫描来获得精确结果，或者需要把向量检索与基于 SQL 的元数据过滤、聚合结合起来时，这些能力可以为 RAG（检索增强生成）流水线给基于 LLM 的应用提供上下文。我们对向量检索底层支持的投资仍在继续，近期重心是提升线性扫描的性能，特别是计算两个向量之间距离的[那一族距离函数](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions)。作为背景，我们推荐[这篇博客](https://clickhouse.com/blog/vector-search-clickhouse-p2)，以及我们自家 Mark 最近的视频：

[YouTube 视频：ClickHouse 向量检索](https://www.youtube.com/watch?v=BFtWe2xG5cU)

对于较大的数据集，向量检索的查询性能很容易受限于 I/O；但许多用户只是用 SQL 检索能装进内存的较小数据集。在这些情况下，ClickHouse 的性能瓶颈会变成 CPU。因此，确保这段代码正确向量化、用上最新指令集可以带来显著提升，并把性能瓶颈推到内存带宽上——对使用 DDR-5 的机器来说，这意味着更高的扫描性能。

在 24.2 中，我们很高兴地宣布 `cosineDistance`、`dotProduct` 和 `L2Distance`（欧氏距离）这三个函数都已优化，能利用最新指令集。在 x86 上这意味着使用融合乘加（FMA）和水平加-归约（horizontal add-reduce）操作配合 AVX-512 指令；在 ARM 上则走自动向量化。

作为潜在提升的示例，考虑下面这个在几乎已经成为官方标准的 [ANN 基准](https://github.com/erikbern/ann-benchmarks)里被广泛使用的 [glove 数据集](https://nlp.stanford.edu/projects/glove/)。我们把这个特定的子集[以 Parquet 形式提供](https://datasets-documentation.s3.eu-west-3.amazonaws.com/glove/glove_100.parquet)（2.5GiB），它由从 840B 个 CommonCrawl token 训练出的 210 万个向量组成。集合中每个向量有 300 维，代表一个单词。由于模式很简单，把它加载进 ClickHouse 只需要几秒钟：

```sql
CREATE TABLE glove
(
  `word` String,
  `vector` Array(Float32)
)
ENGINE = MergeTree
ORDER BY word;
```

```sql
INSERT INTO glove SELECT *
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/glove/glove_840b_300d.parquet')

0 rows in set. Elapsed: 49.779 sec. Processed 2.20 million rows, 2.66 GB (44.12 thousand rows/s., 53.44 MB/s.)
Peak memory usage: 1.03 GiB.
```

_机器规格：`i3en.3xlarge - 12vCPU Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz, 96GiB RAM`_

我们可以通过「找出与某个词的向量最接近的词」来比较不同 ClickHouse 版本之间的性能。例如在 23.12 中：

```sql
WITH 'dog' AS search_term,
(
  SELECT vector
  FROM glove
  WHERE word = search_term
  LIMIT 1
) AS target_vector
SELECT word, cosineDistance(vector, target_vector) AS score
FROM glove
WHERE lower(word) != lower(search_term)
ORDER BY score ASC
LIMIT 5

┌─word────┬──────score─┐
│ dogs    │ 0.11640692 │
│ puppy   │ 0.14147866 │
│ pet     │ 0.19425482 │
│ cat     │ 0.19831467 │
│ puppies │ 0.24826884 │
└─────────┴────────────┘

5 rows in set. Elapsed: 0.407 sec. Processed 2.14 million rows, 2.60 GB (5.25 million rows/s., 6.38 GB/s.)
Peak memory usage: 248.94 MiB.
```

这里重要的是这个数据集能装进文件系统缓存，从它在磁盘上的压缩后大小就能看出来：

```sql
SELECT
	name,
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table LIKE 'glove'
GROUP BY name
ORDER BY name DESC

┌─name───┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ word   │ 13.41 MiB       │ 18.82 MiB         │   1.4 │
│ vector │ 2.46 GiB        │ 2.47 GiB          │     1 │
└────────┴─────────────────┴───────────────────┴───────┘

2 rows in set. Elapsed: 0.003 sec.
```

word 与 vector 两列的总大小约 2.65 GB，可以舒适地放进内存。

在 24.2 上，同一个查询提升了超过 25%：

```sql
5 rows in set. Elapsed: 0.286 sec. Processed 1.91 million rows, 2.32 GB (6.68 million rows/s., 8.12 GB/s.)
Peak memory usage: 216.89 MiB.
```

这些差异会随处理器、数据集大小、向量基数和内存性能而变化。

### 关于点积的一点小注

在 24.2 之前，[dotProduct 函数](https://clickhouse.com/docs/en/sql-reference/functions/tuple-functions#dotproduct)[没有向量化](https://github.com/ClickHouse/ClickHouse/pull/60202)。在确保它尽可能高效的过程中，我们注意到这个函数还会对任何 const 参数（最常见的情况，即我们传一个常量向量去做比较）执行必要的解包，从而导致不必要的内存拷贝。这意味着函数的实际运行时间被内存操作主导——在这种情况下，向量化带来的收益相对很小。把这部分[消除之后，在自动化基准测试上性能提升了惊人的 270 倍](https://github.com/ClickHouse/ClickHouse/pull/60928)！

对这个函数来说，与之前版本比较性能并不太值得（它们有点令人难为情 🙂），但我们想借这个机会指出：这些改进让我们能演示一个用户如今可以利用的漂亮性能优化。

读者可能记得，余弦距离和点积关系密切。更具体地说，余弦距离度量的是多维空间中两个向量夹角的余弦值。它由余弦相似度导出，余弦距离定义为 `1 - 余弦相似度`。余弦相似度等于两向量的点积除以它们模长的乘积，即 `1- ((a.b)/||a||||b||)`。反过来，点积度量的两个数字序列对应项乘积之和——也就是向量 A 和 B 的分量分别为 aᵢ 和 bᵢ 时，点积为 A⋅B=∑aᵢbᵢ。

当你对向量做归一化（即两个向量的模长都为 1）时，余弦距离和点积的关系就变得特别紧密。这时余弦相似度正好等于点积，因为余弦相似度公式里的分母（两个向量的模长）都是 1，于是相互抵消。我们的余弦距离因此简化为 `1-(a.b)`。

**那怎么利用这一点呢？**

我们可以在插入时用 [L2Norm 函数](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions#l2norm)（向量模长）对向量做归一化，这样在查询时就能使用 `dotProduct` 函数。主要动机是 `dotProduct` 的计算更简单（不必为每个向量计算模长），因此可能省下一点查询时间。

在插入时做归一化：

```sql
INSERT INTO glove
SETTINGS schema_inference_make_columns_nullable = 0
SELECT
	word,
	vector / L2Norm(vector) AS vector
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/glove/glove_840b_300d.parquet')
SETTINGS schema_inference_make_columns_nullable = 0

0 rows in set. Elapsed: 51.699 sec. Processed 2.20 million rows, 2.66 GB (42.48 thousand rows/s., 51.46 MB/s.)
```

那么先前的查询就变成：

```sql
WITH
	'dog' AS search_term,
	(
    	SELECT vector
    	FROM glove
    	WHERE word = search_term
    	LIMIT 1
	) AS target_vector
SELECT
	word,
	1 - dotProduct(vector, target_vector) AS score
FROM glove
WHERE lower(word) != lower(search_term)
ORDER BY score ASC
LIMIT 5

┌─────────┬─────────────────────┐
│ word    │ score               │
├─────────┼─────────────────────┤
│ dogs    │ 0.11640697717666626 │
│ puppy   │ 0.1414787769317627  │
│ pet     │ 0.19425475597381592 │
│ cat     │ 0.19831448793411255 │
│ puppies │ 0.24826878309249878 │
└─────────┴─────────────────────┘


5 rows in set. Elapsed: 0.262 sec. Processed 1.99 million rows, 2.42 GB (7.61 million rows/s., 9.25 GB/s.)
Peak memory usage: 226.29 MiB.
```

这个查询耗时 0.262 秒，而使用余弦相似度是 0.286 秒——相比最初的查询省了一点点时间，但每一毫秒都算数！

还有一个 [PR 仍在等待合并](https://github.com/ClickHouse/ClickHouse/pull/60928)，它会同时修复 `dotProduct` 函数的正确性与性能，应该很快会合入。

> 💡 **译注**：归一化能让 `dotProduct` 等价于余弦相似度，是因为余弦公式的分母 `||a||·||b||` 在模长为 1 时恒等于 1。工程上的价值在于：分母一旦消失，查询时就省掉了每个待比较向量的开方与除法——在 210 万 × 300 维的规模上，这相当于把每次比较的算术量砍掉一半以上。代价被转移到写入侧：归一化在 `INSERT` 时做一次，之后所有查询都受益。真正的坑在于「归一化必须是全量的」——只要表里混进未归一化的向量，`1 - dotProduct` 就不再是余弦距离，结果会静默错误而不是报错。

## 自适应异步插入

### 由 Julia Kartseva 贡献

使用传统的插入查询时，数据是被[同步](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#synchronous-data-inserts-primer)写入表的：ClickHouse 收到查询后，数据立即以 data part 的形式写入数据库存储。为了达到最优性能，[数据需要被攒批](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)，一般来说我们应当避免过于频繁地产生大量小插入。

异步插入把数据攒批从客户端侧转移到了服务器侧：插入查询的数据先写进缓冲区，之后再异步写入数据库存储。这很有用，特别是当大量并发客户端频繁向表插入数据、数据需要被实时分析、而客户端侧攒批带来的延迟又不可接受时。举个[例子](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#example-application-and-benchmark-setup)，observability 场景常常涉及数千个监控 agent 持续发送少量事件与指标数据。这类场景可以利用异步插入模式，如下图所示：

![01.png](https://clickhouse.com/uploads/01_2fb5e510c3.png)

在上图所示的示例场景中，ClickHouse 在针对某张表的一段无插入活动期之后，收到了一条针对该表的异步插入查询 1。收到插入查询 1 之后，该查询的数据被写入内存缓冲区，默认的[缓冲刷写超时](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-ms)计时器开始计时。在计时结束（也就是缓冲区被刷写）之前，来自同一客户端或其它客户端的其它异步插入查询的数据都可以被收集进缓冲区。刷写缓冲区会在磁盘上创建一个 data part，其中包含刷写之前收到的所有插入查询的数据。

注意在[默认返回行为](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#default-return-behavior)下，所有插入查询都只在缓冲区刷写发生之后，才向发送方返回插入确认。换句话说，发送插入查询的客户端侧调用会[阻塞](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#disadvantage)，直到下一次缓冲区刷写发生。其后果是，稀疏插入的延迟更高。我们把它画在下面：

![02.png](https://clickhouse.com/uploads/02_4cbac33f6b.png)

上面这个极端场景展示了稀疏的插入查询。ClickHouse 在针对某张表的一段无插入活动期之后收到一条异步插入查询 1。这会以默认的[缓冲刷写超时](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-ms)触发一轮新的缓冲区刷写周期，意味着该查询的发送方需要等满整个默认刷写时间（OSS 为 200 ms，ClickHouse Cloud 为 1000 ms）才能收到插入确认。类似地，插入查询 2 的发送方也会经历很高的插入延迟。

ClickHouse 24.2 引入的[自适应异步插入缓冲刷写超时](https://clickhouse.com/docs/en/operations/settings/settings#allow-experimental-async-insert-adaptive-busy-timeout)用一个自适应算法解决了这个问题，它会基于插入频率自动调整缓冲刷写超时：

![03.png](https://clickhouse.com/uploads/03_0e6a6407e8.png)

对于前面展示过的那个包含若干稀疏插入查询的极端场景，缓冲区刷写超时计时器现在从一个[最小值](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-min-ms)（50 ms）开始计时。因此这些查询的数据会更快地写入磁盘。由于频率很低，几乎立刻把小批量数据写入磁盘是没问题的，因此不存在触发 `Too many parts` [保护机制](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#parts-to-throw-insert)的风险。

频繁插入的表现和以前一样。它们会被延迟并合并：

![04.png](https://clickhouse.com/uploads/04_31798ba4da.png)

当 ClickHouse 在针对某张表的一段无插入活动期之后收到插入查询 1 时，缓冲区刷写超时计时器从一个[最小值](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-min-ms)开始，随后在有频繁的额外插入时自动[上调](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-increase-rate)至[最大值](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-max-ms)（当插入频率下降时也会再[下调](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-decrease-rate)）。

总而言之，频繁插入的表现和以前一样，它们会被延迟并合并在一起。但稀疏插入不会被延迟太久，表现得就像同步插入。你只需要打开异步插入，然后就不用操心了。😀

我们用一个例子来演示。为此我们启动一个 ClickHouse 24.2 实例，并创建我们 UpClick [observability 示例应用](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#example-application-and-benchmark-setup)中那张表的简化版本：

```sql
CREATE TABLE default.upclick_metrics (
    `url` String,
    `status_code` UInt8,
    `city_name_en` String
) ENGINE = MergeTree
ORDER BY (url, status_code, city_name_en);
```

现在我们可以用下面这个简单的 Python 脚本（使用 ClickHouse Connect [Python 驱动](https://clickhouse.com/docs/en/integrations/python)）向 ClickHouse 实例发送 10 次小批量异步插入。注意我们通过把 [`wait_for_async_insert`](https://clickhouse.com/docs/en/cloud/bestpractices/asynchronous-inserts) 设为 1 来显式启用[默认返回行为](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#default-return-behavior)，同时把缓冲刷写超时提高到 2 秒（为了更好地演示自适应异步插入）。

```python
import clickhouse_connect
import time

client = clickhouse_connect.get_client(...)

for _ in range(10):
    start_time = time.time()
    client.insert(
        database='default',
        table='upclick_metrics',
        data=[['clickhouse.com', 200, 'Amsterdam']],
        column_names=['url', 'status_code', 'city_name_en'],
        settings={
            'async_insert':1,
            'wait_for_async_insert':1,
            'async_insert_busy_timeout_ms':2000,
            'async_insert_use_adaptive_busy_timeout':0}
    )
    end_time = time.time()
    print(str(round(end - start, 2)) + ' seconds')
    time.sleep(1)
```

这个脚本测量并打印每次插入的延迟（单位秒），然后休眠一秒来模拟稀疏插入。

我们在关闭自适应异步插入缓冲刷写超时（[`async_insert_use_adaptive_busy_timeout`](https://clickhouse.com/docs/en/operations/settings/settings#allow-experimental-async-insert-adaptive-busy-timeout) 设为 0）的情况下运行脚本，输出是：

```text
2.03 seconds
2.02 seconds
2.03 seconds
2.02 seconds
2.04 seconds
2.02 seconds
2.03 seconds
2.03 seconds
2.03 seconds
2.03 seconds
```

可以看到稀疏插入有 2 秒的高延迟。

然而，当我们在启用自适应异步插入缓冲刷写超时（`async_insert_use_adaptive_busy_timeout` 设为 1）、其它设置与上面完全相同的情况下运行脚本时，输出是：

```text
0.07 seconds
0.06 seconds
0.08 seconds
0.08 seconds
0.07 seconds
0.07 seconds
0.07 seconds
0.07 seconds
0.07 seconds
0.08 seconds
```

稀疏插入的延迟被大幅降低了。

这里我们没有精确看到 [50 ms 的最小缓冲刷写超时](https://clickhouse.com/docs/en/operations/settings/settings#async-insert-busy-timeout-min-ms)，因为还有 Python 驱动机制、服务器端查询解析、把查询发送到 ClickHouse 等额外延迟开销。

> 💡 **译注**：固定超时的问题在于它假设了「插入频率大致恒定」——超时窗口既负责攒批，又直接决定了确认要等多久。频率高时窗口越长越好（批更大），频率低时窗口就纯粹是延迟浪费。自适应算法的做法是让超时本身成为频率的函数：从 50 ms 起步，连续有插入就按增长率上调到上限，插入变稀就按衰减率下调回来。这样「攒批能力」和「稀疏场景的延迟」不再互相拉扯。要注意它需要配合 `wait_for_async_insert = 1` 才有效果，如果关掉等待，客户端根本不会感知刷写时机，这个优化也就无从体现。

## 总结

- **格式自动识别是省事而非提速**：`file()` / `url()` / `s3()` / `hdfs()` / `azureBlobStorage()` 都能不写 `FORMAT` 就读，但识别本身要探测文件内容，对大文件、高频查询的场景显式指定格式仍然更快、更确定。
- **视图的 `DEFINER` 是权限收敛工具**：它让「按列裁剪后授权」成为可能，Bob 能查 `employees` 却不能查 `payroll`。但要注意视图定义者的权限变更会即时影响所有使用者，视图本身也不做行级过滤。
- **向量化的收益取决于瓶颈在哪**：glove 这类装得进内存的数据集，瓶颈从 I/O 移到 CPU 再到内存带宽，AVX-512 的 FMA 才有用武之地；数据集超出内存后，收益会被磁盘 I/O 淹没。
- **`dotProduct` 的 270 倍来自去掉内存拷贝，而不是向量化**：函数里对 const 参数的重复解包让运行时间被内存操作主导，消除之后才轮到指令集发挥作用。这也是归一化「写入侧付一次、查询侧一直受益」这条优化路径成立的原因。
- **自适应异步插入是稀疏写入的解法**：示例中 2.03 秒 → 0.07 秒，但密集写入行为不变（仍然延迟攒批）。如果你的写入本来就频率很高，这个特性不会带来可见变化。
