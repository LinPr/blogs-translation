# 用 SQL 实现 LSH 与随机投影的 ANN 向量检索

> 原文标题：ANN Vector Search with SQL-powered LSH & Random Projections
> 原文链接：https://clickhouse.com/blog/approximate-nearest-neighbour-ann-with-sql-powered-local-sensitive-hashing-lsh-random-projections
> 发布日期：2023-12-05
> 原文作者：Dale McDiarmid & Alexey Milovidov

---

## 核心要点

- 核心思路是把每个 300 维向量压成 **128 位哈希**（`UInt128`）：随机取 128 组超平面，逐位记录向量落在哪一侧，于是「相近」变成「位序列相近」，距离估计退化为[汉明距离](https://en.wikipedia.org/wiki/Hamming_distance)。
- 索引体积极小：`bits` 列压缩后在磁盘上约 **13.67 MiB**，而 `vector` 列要 **1.48 GiB**——索引比数据小 100 倍以上。
- 纯汉明距离排序比暴力余弦扫描快约 **6 倍**（0.079s vs 0.474s），但结果质量明显下滑；改成「`PREWHERE` 限位差 ≤ 5 再用余弦重排」，速度提升到 **10 倍**且质量接近精确结果。
- 位差阈值不能盲目用 5：在 GloVe 2.1M 词的分布下，距离 5 以内只有 **52 行**（1+2+2+10+37），部分搜索词会漏结果；取 10 更稳，但加速比降到约 **4 倍**。
- 用 `bitHammingDistance` 对 `UInt128` 操作需要 **ClickHouse 23.11** 及以上；更早版本要用 `bitCount(bitXor(bits, target))` 代替。
- 关键在于 `ORDER BY (bits, word)` 展开的两步过滤：`PREWHERE` 先并行扫 13 MiB 的位列定位 granule，1.5 GiB 的向量列只对命中 granule 加载——这才是 10 倍加速的真正来源。

## 导读

这是一篇「反 HNSW」的实践文。作者没有去实现更复杂的图索引，而是回到问题本质：向量检索要的是「近似找最近邻」，那么能不能用几行 SQL 把高维空间随机切碎、用位运算做粗筛，再对一小撮候选做精确重排？答案是能，而且索引只有 13 MiB、完全不用常驻内存、插入新向量时顺手算一次哈希即可。文章给出了从建表、造超平面、生成位哈希、查询、调阈值到分析局限性的完整 SQL，也诚实地说清了它为什么打不过 HNSW：随机切平面不理解数据分布，会把簇切开。

---

## 引言

今年早些时候，我们探索了 ClickHouse 里的向量检索能力。那一次主要聚焦在暴力线性扫描上——把搜索向量与 ClickHouse 中每一个满足其他过滤条件的向量做比较——同时也提到了新近加入的实验性近似最近邻（ANN）技术，目前支持 Annoy 与 HNSW。

一篇更传统的博客可能会深入这些算法本身、它们的实现以及在 ClickHouse 中的用法。但我们的 CTO 兼创始人 Alexey Milovidov 相信，大多数数据问题都能用 SQL 解决。几个月前，他在西班牙的一场 meetup 上，展示了一种用随机投影和 SQL 构建向量索引的替代方案。本文就来探索 Alexey 的方法，并测试评估它的效果。

## 快速回顾

向量嵌入是对某个概念的数值表示，由一串浮点数（可能上千个）构成，代表高维空间中的一个位置。这些嵌入通常由 Amazon Titan 这类机器学习模型生成，可以为任何媒介（文本、图像等）创建。在这个高维空间中彼此靠近的向量代表相似的概念。对于三个维度（大多数人能理解的最高维数），可以这样可视化：

![三维向量空间示意](https://clickhouse.com/uploads/simple_vector_43a56564a4.png)

我们在[之前的一篇文章](https://clickhouse.com/blog/vector-search-clickhouse-p1)中详细探讨过这个概念，包括它为什么有用。在向量检索中，问题归结为在一个大集合里找出与搜索向量（或输入向量）相似的嵌入。这个搜索向量通常是用同一个模型对一次查询生成的。于是我们实际上是在找与搜索查询相似的向量，进而是相似的内容——而这次查询同样可以是任何媒介。

同理，在这个语境下，这等同于两个向量之间的距离或夹角。计算这些统计量用的是数学（通常是余弦相似度或欧氏距离），并且能扩展到 N 维。这个问题最简单的解法就是一次线性扫描：

![线性扫描：搜索向量与每一个向量比较](https://clickhouse.com/uploads/linear_scan_099bf3b634.png)

## 向量索引

线性扫描可以非常快，也足够用——尤其是在 ClickHouse 这样高度并行化的系统里。但确实存在一些数据结构能潜在地降低 O(n) 复杂度。这些数据结构，也就是向量索引，被近似算法所利用；而近似算法通常必须在高召回率（在假定一个最小相似度的前提下，检索到的相关记录数占相关记录总数的比例）与低延迟之间做取舍。

> 这类近似算法一般被称为近似最近邻（Approximate Nearest Neighbor, ANN）。这个名字指的正是「试图近似地找到最近的向量」这一通用问题。

我们的线性扫描方案是 100% 召回，但要在数十亿行上达到可接受的延迟是有挑战的。理论上，这些算法以牺牲部分召回率为代价，用更低的计算成本换来更低延迟的响应。实际效果是它们返回一个近似的结果集——只要足够比例的「最好结果」还在里面，这个结果集可能就够用了。

通常，这类算法的质量用召回率-延迟曲线来呈现，或者用召回率-QPS（每秒查询数）曲线：

![召回率-延迟曲线（ANN benchmarks）](https://clickhouse.com/uploads/performance_ann_894615eccf.png)

_参见 [ANN benchmarks](https://ann-benchmarks.com/index.html)_

这给了我们一个性能度量，但它通常代表一个理想化的场景。它没有衡量在生产环境中才会浮现的其他重要因素。例如，这些算法对「向量能否更新」的支持程度各不相同，以及它们能否方便地持久化到磁盘，还是必须完全在内存中运行。我们这套简单的线性扫描不存在其中任何一个限制。

我们认可 HNSW 这类算法的价值（也正因此把它加进了 ClickHouse），但也许我们可以回到问题的基本原理，在加速向量搜索的同时，保留轻松更新向量集合的能力，并且不受内存束缚。

本着这个精神，也因为 Alexey 喜欢凡事都用 SQL 做，他提出了一个基于[局部敏感哈希（Local Sensitive Hashing, LSH）](https://en.wikipedia.org/wiki/Locality-sensitive_hashing)与随机投影的简单向量索引。

## 随机投影下的局部敏感哈希（LSH）

下面这个方法的核心目标，是把向量编码成一种表示，既降低维度，又保留它们彼此的分布与局部性。在这种低维表示下，我们应当能更高效地计算它们的相似度（内存和 CPU 两方面都是）。虽然我们预期这会降低相似度计算的准确度和召回率（因为降维带来了信息损失，它变成了一个估计值），但我们期待质量足够好，同时还能享受更快的搜索速度。正如我们后面会展示的，还可以把这个方法跟精确距离计算结合起来。

这个方法依赖局部敏感哈希，即 LSH。LSH 是一种哈希函数，它把数据向量变换成更低维的哈希表示，使得原本在原始域中彼此接近的向量，在生成的哈希中也接近。这实际上与传统哈希函数的思路相反——后者追求最小化碰撞，确保相似性不被保留。在我们的场景里，LSH 基于随机投影，产出的哈希是一个位序列。原始空间中彼此接近的向量，其位序列中 0 和 1 的排列应当相似。

![LSH 用随机投影把向量压成位序列](https://clickhouse.com/uploads/lsh_function_63a56e9178.png)

这里的实现相对简单，把我们带回了一些高中数学。假设我们的向量在高维空间中大致均匀分布（如果不是，见[优势与局限](#benefits--limitations)）。

目标是用 N 个随机超平面切分高维空间，N 由用户配置。这些平面确定之后，我们用简单的 1 或 0 记录每个向量位于每个平面的哪一侧。这就为每个向量给出了一个位集合表示，每个位位置描述该向量落在某个随机平面的哪一侧。因此，我们的位序列长度等于所选超平面的数量。

看一个简化的例子，假设向量只有两个维度。此时我们的超平面就是由一条过原点 (0,0) 的向量定义的直线。

![二维下三条随机直线把空间切成区域](https://clickhouse.com/uploads/simple_random_projections_f77af1da27.png)

我们有三个平面 p1、p2、p3，于是每个向量得到 3 位序列。对于每个平面，我们记录向量位于线的上方还是下方，上方记 1，下方记 0。「moonlight」的向量位于所有线之上，因此位序列是 111。相反，「Flashlight」在 p1 之下、p2 和 p3 之上，得到 011。以上假设向量都落在单位空间内，即 -1 到 1（并不总是如此），并且我们有一套「线的上方与下方」的定义（上面的例子可能很直观，但对空间里所有向量并不稳健）。

于是这里产生两个问题：**如何计算一个向量在线的上方还是下方？** 以及 **如何选择这些线？**

选择线有几种做法。如果向量已归一化（-1 到 1），我们可以从归一化分布中采样一个[空间中的随机点](https://mathworld.wolfram.com/SpherePointPicking.html)。我们希望这些向量理想上是[在空间表面上均匀分布](https://mathworld.wolfram.com/HyperspherePointPicking.html)的（实际上就是[单位球面](https://mathworld.wolfram.com/UnitSphere.html)）。要做到这一点需要用到[范数](https://mathworld.wolfram.com/VectorNorm.html)。这个点可以被看作一个穿过原点的随机投影，通过作为正交/法向量，在高维空间中定义我们的线与超平面。这个法向量将用于把它与其他向量相对线/平面做比较。

不过 Alexey 的例子假设向量并未归一化。因此他采用的方案，是设法把向量平移得更接近归一化空间。这虽不能造出对归一化空间的完美均匀性，但确实改善了随机性。做法是在空间中取两个随机向量 `v1` 和 `v2`，计算它们的差，并把它当作法向量（`(v1 - v2)`），由它定义超平面。同时计算这两个向量的偏移量或中点（`(v1 + v2) / 2`），在比较时通过减去它把向量有效地投影到这个范围内。

![用两随机向量的差作 normal、中点作 offset](https://clickhouse.com/uploads/normalized_projections_d3e02ef5e0.png)

我们可以用上面定义的法向量做一次简单的[点积](https://en.wikipedia.org/wiki/Dot_product)，来计算向量 v 位于线/平面的上方还是下方。点积是两个向量对应分量两两乘积之和，这个标量值表示两个输入向量的相似度或对齐程度。如果两个向量指向同一方向，值为正（1 表示方向完全相同）。负值意味着方向相反（-1 是完全相反），而 0 表示它们正交。于是我们可以用正值表示「在上方」，0 或负值表示「在下方」。

对于上面未归一化的情况，我们计算 `normal` 与 (`v - offset`) 的点积。**后文我们将采用这个更稳健的方案，之后再回到简单情形，展示它可能更简洁的语法和略好的性能。**

显然，此时我们必须去想象更高维的情况。但原理不变：我们在空间中选两个随机点，计算它们之间的向量，记录中点。我们用这个平面信息来计算各点是否与该线正交。

上述计算实际上已经充当了我们的 LSH 函数，把每个向量投影到一个低维空间，结果是每个向量得到一个以位序列表示的哈希。这个序列可以对表中的每一个向量嵌入计算，也可以对为搜索查询生成的嵌入计算。反过来，我们可以通过比较位序列来估计两个向量的接近程度。理论上，位序列重叠越多，共享同一超平面同侧的次数就越多。这里用一个简单的[汉明距离](https://en.wikipedia.org/wiki/Hamming_distance)——衡量有多少位不同——就足够了。

![位序列之间用汉明距离衡量差异](https://clickhouse.com/uploads/hamming_distance_315a0f4311.png)

## 纯 SQL 实现 ANN

整个流程可以概括成四步，下面依次用 SQL 实现：

{{< figure src="/images/posts/clickhouse/blog-0099-approximate-nearest-neighbour-ann-with-sql-powered-local-sensitive-hashing-lsh-r/01-flow.svg" caption="LSH 版向量索引的两级结构：先用 128 组随机超平面把每个向量压成 UInt128 位签名，查询时以汉明距离在 13 MiB 的位列上做 PREWHERE 粗筛，只把命中的 granule 交给 1.5 GiB 的向量列做精确余弦重排。" >}}

### 定义平面

上面的逻辑用 Python 或任何编程语言实现都相对简单。但 ClickHouse 非常适合做这件事。我们不仅能用几行 SQL 就把上面的东西定义出来，还能享受 ClickHouse 的所有好处，包括按元数据过滤、聚合，以及不受内存束缚。插入新向量时，也需要在插入时点为该行的嵌入计算序列。

测试数据集我们用 [GloVe 的一个测试集](https://nlp.stanford.edu/projects/glove/)，包含从 840B 个 [CommonCrawl](https://commoncrawl.org/) token 训练出的 210 万个向量。这个集合里每个向量有 300 维，代表一个单词。

测试用一台 16 核的 ClickHouse Cloud 实例。

目标表用下面的 schema。正如前几篇文章讨论过的，ClickHouse 里的向量就是 32 位浮点数的数组。

```sql
CREATE TABLE glove
(
  `word` String,
  `vector` Array(Float32)
)
ENGINE = MergeTree
ORDER BY word
```

要加载这个数据集，我们可以用 `clickhouse local` 配合字符串与数组函数把单词和向量提取出来，再把结果通过管道传给客户端。

```bash
clickhouse local --query "SELECT trim(splitByChar(' ', line)[1]) as word, arraySlice(splitByChar(' ', line),2) as vector FROM file('glove.840B.300d.zip :: glove.840B.300d.txt','LineAsString') FORMAT Native" | clickhouse client --host <host> --secure --password '<password>' --query "INSERT INTO glove FORMAT Native"
```

加载完成后，我们需要定义平面。为了快速查找，把它们存进一张表：

```sql
CREATE TABLE planes (
  normal Array(Float32),
  offset Array(Float32)
)
ENGINE = MergeTree
ORDER BY ()
```

这里的 offset 和 normal 就是前面说的两个随机向量的中点与差。我们用一条简单的 `INSERT INTO SELECT` 来填充。注意此时需要确定我们想用多少个平面来切分空间。

下面的例子里，我们先从 128 个平面开始。这样每个向量的位掩码是 128 位，可以用 `UInt128` 表示。要造 128 个平面，需要 256 个随机向量（每平面 2 个）。我们用表达式 `intDiv(rowNumberInAllBlocks(), 2)` 对这组随机数据分组，并用 `min` 和 `max` 函数保证每个随机点选到的是不同的向量。

```sql
SELECT min(vector) AS v1, max(vector) AS v2
FROM
(
	SELECT vector
	FROM glove
	ORDER BY rand() ASC
	LIMIT 256
)
GROUP BY intDiv(rowNumberInAllBlocks(), 2)
```

上面的查询给出 128 行，每行带两个随机向量 `v1` 和 `v2`。我们需要做向量减法来算出 `normal` 列，一个简单的减法就够了。中点（上面表里的 `offset`）可以用 `(v1 + v2)/2` 计算。

```sql
INSERT INTO planes SELECT v1 - v2 AS normal, (v1 + v2) / 2 AS offset
FROM
(
	SELECT
    	  min(vector) AS v1,
    	  max(vector) AS v2
	FROM
	(
    	  SELECT vector
    	  FROM glove
    	  ORDER BY rand() ASC
    	  LIMIT 256
	)
	GROUP BY intDiv(rowNumberInAllBlocks(), 2)
)

0 rows in set. Elapsed: 0.933 sec. Processed 2.20 million rows, 2.65 GB (2.35 million rows/s., 2.84 GB/s.)
Peak memory usage: 4.11 MiB.
```

> 在 Alexey 最初的演讲里，他用表达式 `arrayMap((x, y) -> (x - y), v1, v2)` 和 `arrayMap((x, y) -> ((x + y) / 2), v1, v2)` 来计算向量差与中点。后来[向量运算被加进了 ClickHouse](https://github.com/ClickHouse/ClickHouse/issues/49939)，允许直接用 `+`、`-`、`/` 构造这些操作。附带的额外好处是快得多！

### 构建位哈希

平面创建好之后，我们就可以为已有的每个向量生成位哈希。为此我们按前面的 schema 建一张新表 `glove_lsh`，加一个 `bits` 字段，类型为 `UInt128`（因为我们有 128 个平面）。这实际上就是我们的索引。注意我们按该列对表排序，以加速后续的过滤操作。这一点的好处详见「优势与局限」。

```sql
CREATE TABLE glove_lsh
(
  `word` String,
  `vector` Array(Float32),
  `bits` UInt128
)
ENGINE = MergeTree
ORDER BY (bits, word)
SETTINGS index_granularity = 128
```

我们同时把这张表的 [index_granularity](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage) 降到 128。这被认定是一项重要的优化：通常我们只返回少量结果，而相关的向量应当分布在相同的 granule 集合里，即拥有相近的位哈希。修改这个设置缩小了 granule 尺寸，从而在更少的行上做二次扫描。后面会看到，我们可能还想用距离函数对向量重新打分（以获得更准确的相关性分数）。这个函数计算量大，减少执行它的行数有利于缩短响应时间。

要填充这张表，我们需要为每个向量计算位掩码。注意这里我们用的是 16 核实例，100 秒内加载 200 万个向量。

```sql
INSERT INTO glove_lsh
WITH
   128 AS num_bits,
   (
       SELECT
           groupArray(normal) AS normals,
           groupArray(offset) AS offsets
       FROM
       (
           SELECT *
           FROM planes
           LIMIT num_bits
       )
   ) AS partition,
   partition.1 AS normals,
   partition.2 AS offsets
SELECT
   word,
   vector,
   arraySum((normal, offset, bit) -> bitShiftLeft(toUInt128(dotProduct(vector - offset, normal) > 0), bit), normals, offsets, range(num_bits)) AS bits
FROM glove
SETTINGS max_block_size = 1000

0 rows in set. Elapsed: 100.082 sec. Processed 2.20 million rows, 2.69 GB (21.94 thousand rows/s., 26.88 MB/s.)
```

查询的第一部分用了一个 CTE 和 [groupArray](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/grouparray) 函数，把我们的平面组织成一行两列，每列装 128 个向量。这两列持有前面讨论过的全部中点与差向量。在这种结构下，我们就能把它们传进负责为每个向量计算位哈希的表达式：

```sql
arraySum((normal, offset, bit) -> bitShiftLeft(toUInt128(dotProduct(vector - offset, normal) > 0), bit), normals, offsets, range(num_bits)) AS bits
```

这个表达式对每一行执行。`arraySum` 对一个含 128（`num_bits`）个元素的数组求和。求和通过一个 lambda 函数完成：对每个数组元素 `i`，计算 `(vector - offset) ⋅ normal`，其中 offset 和 normal 是第 i 个平面的向量。这就是我们前面描述的点积计算，用来判定向量落在平面的哪一侧。计算结果与 0 比较，得到一个布尔值，我们用 `toUInt128` 函数把它转成 `UInt128`。这个值左移 n 位，得到一个仅在点积为真时第 i 位为 1、否则为 0 的数值。这个第 i 位实际上表示该向量与第 i 个平面的关系。我们把这些整数求和，得到十进制 `UInt128`，它的二进制表示就是我们的位哈希。

![向量如何逐步编码成 128 位整数](https://clickhouse.com/uploads/vectors_to_bits_a487482942.png)

> 在上面的插入中，我们把 [max_block_size](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size) 降到 1000。这是因为 `arraySum` 函数的状态由于平面常驻内存而有较高的内存开销。因此，行数很多的大 block 可能非常昂贵。通过减小 block 大小，我们减少了单次处理的行数与状态数。

```sql
SELECT *
FROM glove_lsh
LIMIT 1
FORMAT Vertical

Row 1:
──────
word:   CountyFire
vector: [-0.3471,-0.75666,...,-0.91871]
bits:   6428829369849783588275113772152029372 <- how bit hash in binary
```

索引建好之后，我们用下面的查询评估它的体积：

```sql
SELECT name, formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table LIKE 'glove_lsh'
GROUP BY name
ORDER BY name DESC

┌─name───┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ word   │ 8.37 MiB    	   │ 12.21 MiB     	   │  1.46 │
│ vector │ 1.48 GiB    	   │ 1.60 GiB      	   │  1.08 │
│ bits   │ 13.67 MiB   	   │ 21.75 MiB     	   │  1.59 │
└────────┴─────────────────┴───────────────────┴───────┘
```

我们的 `bits` 列比 `vector` 小 100 倍以上。现在的问题是：这个压缩后的空间表示，查询起来是不是更快……

### 查询

在使用索引之前，我们先跑一次基于余弦距离的暴力搜索（这是 GloVe 的推荐距离），作为绝对质量基准，也就是我们可以视作权威的结果。下面的例子里，我们搜索与单词 "dog" 相似的词：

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
   cosineDistance(vector, target_vector) AS score
FROM glove
WHERE lower(word) != lower(search_term)
ORDER BY score ASC
LIMIT 5


┌─word────┬──────score─┐
│ dogs    │ 0.11640698 │
│ puppy   │ 0.14147866 │
│ pet     │ 0.19425482 │
│ cat     │ 0.19831467 │
│ puppies │ 0.24826884 │
└─────────┴────────────┘

10 rows in set. Elapsed: 0.515 sec. Processed 2.21 million rows, 2.70 GB (2.87 million rows/s., 3.51 GB/s.)
Peak memory usage: 386.24 MiB.
```

> 为简单起见，我们用 glove 索引来查结果。在真实的搜索场景里，我们的词大概率不在索引中，需要另外生成向量嵌入，例如用 `embed` UDF 函数。

对于同一个查询，我们需要用索引为搜索词构造上面的位哈希。在计算目标向量位哈希与每一行位哈希的汉明距离时，我们用 [bitHammingDistance](https://clickhouse.com/docs/en/sql-reference/functions/bit-functions#bithammingdistance) 函数。

**_对 `UInt128` 使用 `bitHammingDistance` 函数[需要 ClickHouse 23.11](https://github.com/ClickHouse/ClickHouse/pull/57073)。更早版本的用户应对 `UInt128` 用 `bitCount(bitXor(bits, target))` 来算汉明距离。_**

```sql
WITH 'dog' AS search_term,
   (
       SELECT vector
       FROM glove
       WHERE word = search_term
       LIMIT 1
   ) AS target_vector,
   128 AS num_bits,
   (
       SELECT
           groupArray(normal) AS normals,
           groupArray(offset) AS offsets
       FROM
       (
           SELECT *
           FROM planes
           LIMIT num_bits
       )
   ) AS partition,
   partition.1 AS normals,
   partition.2 AS offsets,
   (
       SELECT arraySum((normal, offset, bit) -> bitShiftLeft(toUInt128(dotProduct(target_vector - offset, normal) > 0), bit), normals, offsets, range(num_bits))
   ) AS target
SELECT word
FROM glove_lsh WHERE word != search_term
ORDER BY bitHammingDistance(bits, target) ASC
LIMIT 5

┌─word─────┐
│ animal   │
│ pup 	   │
│ pet 	   │
│ kennel   │
│ neutered │
└──────────

5 rows in set. Elapsed: 0.086 sec. Processed 2.21 million rows, 81.42 MB (25.75 million rows/s., 947.99 MB/s.)
Peak memory usage: 60.40 MiB.
```

快多了！结果与 [cosineDistance](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions#cosinedistance) 返回的精确结果不同，但大体上说得通。

这种距离估计给出的质量，很可能取决于向量空间本身，以及随机平面切分它的效果如何。也有些情况这种估计质量不够。如果质量不佳，或者我们需要更精确的排序，这个索引也可以用来先预过滤结果集，再对匹配结果重新打分，甚至限制在满足某个阈值的结果上。这是常见的技术，也是历史上许多传统搜索系统的做法：先用词项查找命中，再用向量（或其他相关性）函数对一个窗口重新打分。

```sql
WITH
   'dog' AS search_term,
   (
       SELECT vector
       FROM glove
       WHERE word = search_term
       LIMIT 1
   ) AS target_vector,
   128 AS num_bits,
   (
       SELECT
           groupArray(normal) AS normals,
           groupArray(offset) AS offsets
       FROM
       (
           SELECT *
           FROM planes
           LIMIT num_bits
       )
   ) AS partition,
   partition.1 AS normals,
   partition.2 AS offsets,
   (
       SELECT arraySum((normal, offset, bit) -> bitShiftLeft(toUInt128(dotProduct(target_vector - offset, normal) > 0), bit), normals, offsets, range(num_bits))
   ) AS target
SELECT
   word,
   bitHammingDistance(bits, target) AS approx_distance,
   cosineDistance(vector, target_vector) AS score
FROM glove_lsh
PREWHERE approx_distance <= 5
WHERE word != search_term
ORDER BY score ASC
LIMIT 5

┌─word───┬─approx_distance─┬──────score─┐
│ dogs   │           	4  │ 0.11640698 │
│ pet	 │           	3  │ 0.19425482 │
│ cat	 │           	4  │ 0.19831467 │
│ pup	 │           	2  │ 0.27188122 │
│ kennel │           	4  │  0.3259402 │
└────────┴─────────────────┴────────────┘

5 rows in set. Elapsed: 0.079 sec. Processed 2.21 million rows, 47.97 MB (28.12 million rows/s., 609.96 MB/s.)
Peak memory usage: 32.96 MiB.
```

于是我们拿到了 10 倍的性能提升，同时保住了质量。

眼尖的读者会注意到按 5 这个值过滤——它实际上意味着允许有多少位不同。这是在 128 的最大范围内取的。我们是怎么选出这个值的？

试错。这个值应在不同搜索词之间都稳健，但它取决于你空间中向量的分布。值太高，过滤不掉足够多的行，距离打分前几乎没有性能收益；值太低，想要的结果会被过滤掉。这时一个展示取值分布的查询就有帮助了。这个分布是正态的（更准确说是二项分布）：

```sql
WITH
   'dog' AS search_term,
   (
       SELECT vector
       FROM glove
       WHERE word = search_term
       LIMIT 1
   ) AS target_vector,
   128 AS num_bits,
   (
       SELECT
           groupArray(normal) AS normals,
           groupArray(offset) AS offsets
       FROM
       (
           SELECT *
           FROM planes
           LIMIT num_bits
       )
   ) AS partition,
   partition.1 AS normals,
   partition.2 AS offsets,
   (
       SELECT arraySum((normal, offset, bit) -> bitShiftLeft(toUInt128(dotProduct(target_vector - offset, normal) > 0), bit), normals, offsets, range(num_bits))
   ) AS target
SELECT
    bitCount(bitXor(bits, target)) AS approx_distance,
    bar(c,0,200000,100) as scale,
    count() c
FROM glove_lsh
GROUP BY approx_distance ORDER BY approx_distance ASC

┌─approx_distance─┬──────c─┬─scale─────────────────────────────────────────────────────────────────────────┐
│           	0 │  	        1 │                                                                              │
│           	2 │  	        2 │                                                                              │
│           	3 │  	        2 │                                                                              │
│           	4 │ 	       10 │                                                                              │
│           	5 │ 	       37 │                                                                              │
│           	6 │	       106 │                                                                              │
│           	7 │	       338 │ ▏                                                                            │
│           	8 │	       783 │ ▍                                                                            │
│           	9 │   	     1787 │ ▉                                                                            │
│          	  10 │   	     3293 │ █▋                                                                           │
│          	  11 │   	     5735 │ ██▊                                                                          │
│          	  12 │   	     8871 │ ████▍                                                                        │
│          	  13 │  	    12715 │ ██████▎                                                                      │
│          	  14 │  	    17165 │ ████████▌                                                                    │
│          	  15 │  	    22321 │ ███████████▏                                                                 │
│          	  16 │  	    27204 │ █████████████▌                                                               │
│          	  17 │  	    32779 │ ████████████████▍                                                            │
│          	  18 │  	    38093 │ ███████████████████                                                          │
│          	  19 │  	    44784 │ ██████████████████████▍                                                      │
│          	  20 │  	    51791 │ █████████████████████████▉                                                   │
│          	  21 │  	    60088 │ ██████████████████████████████                                               │
│          	  22 │  	    69455 │ ██████████████████████████████████▋                                          │
│          	  23 │  	    80346 │ ████████████████████████████████████████▏                                    │
│          	  24 │  	    92958 │ ██████████████████████████████████████████████▍                              │
│          	  25 │   	  105935 │ ████████████████████████████████████████████████████▉                        │
│          	  26 │   	  119212 │ ███████████████████████████████████████████████████████████▌                 │
│          	  27 │   	  132482 │ ██████████████████████████████████████████████████████████████████▏          │
│          	  28 │   	  143351 │ ███████████████████████████████████████████████████████████████████████▋     │
│          	  29 │   	  150107 │ ███████████████████████████████████████████████████████████████████████████   │
│          	  30 │   	  153180 │ ████████████████████████████████████████████████████████████████████████████▌ │
│          	  31 │   	  148909 │ ██████████████████████████████████████████████████████████████████████████▍   │
│          	  32 │   	  140213 │ ██████████████████████████████████████████████████████████████████████       │
│          	  33 │   	  125600 │ ██████████████████████████████████████████████████████████████▊              │
│          	  34 │   	  106896 │ █████████████████████████████████████████████████████▍                       │
│          	  35 │  	    87052 │ ███████████████████████████████████████████▌                                 │
│          	  36 │  	    66938 │ █████████████████████████████████▍                                           │
│          	  37 │  	    49383 │ ████████████████████████▋                                                    │
│          	  38 │  	    35527 │ █████████████████▊                                                           │
│          	  39 │  	    23526 │ ███████████▊                                                                 │
│          	  40 │  	    15387 │ ███████▋                                                                     │
│          	  41 │   	     9405 │ ████▋                                                                        │
│          	  42 │   	     5448 │ ██▋                                                                          │
│          	  43 │   	     3147 │ █▌                                                                           │
│          	  44 │   	     1712 │ ▊                                                                            │
│          	  45 │	      925 │ ▍                                                                            │
│          	  46 │	      497 │ ▏                                                                            │
│          	  47 │	      245 │                                                                              │
│          	  48 │	      126 │                                                                              │
│          	  49 │    	     66 │                                                                              │
│          	  50 │    	     46 │                                                                              │
│          	  51 │    	     16 │                                                                              │
│          	  52 │    	      6 │                                                                              │
│          	  53 │    	      5 │                                                                              │
│          	  54 │    	      3 │                                                                              │
│          	  55 │    	      6 │                                                                              │
│          	  56 │    	      1 │                                                                              │
│          	  60 │    	      1 │                                                                              │
└─────────────┴────────┴──────────────────────────────────────────────────────────────────────────────┘

57 rows in set. Elapsed: 0.070 sec. Processed 2.21 million rows, 44.11 MB (31.63 million rows/s., 630.87 MB/s.)
```

正态分布在这里很明显，大多数词的距离在 30 位左右。这里可以看到，即便距离取 5，也把我们的过滤结果限制到了 52 行（`1+2+2+10+37`）。

这个距离上限在其他查询上也稳健吗？下面展示多个搜索词在几种做法下的结果：(1) 暴力搜索后按余弦距离排序，(2) 按汉明距离排序，(3) 距离 ≤ 5 过滤后按余弦距离重排，(4) 距离 ≤ 10 过滤后按余弦距离重排。我们还给出了每种做法的响应时间。

| 搜索词 | ORDER BY cosine | 响应时间 (s) | ORDER BY hamming distance | 响应时间 (s) | `WHERE distance <= 5` ORDER BY cosine | 响应时间 (s) | `WHERE distance <= 10` ORDER BY cosine | 响应时间 (s) |
|---|---|---|---|---|---|---|---|---|
| cat | cats kitten dog kitty pet | 0.474 | animal pup pet abusive kennel | 0.079 | dog kitty petfeline pup | 0.055 | cats kittendog kitty pet | 0.159 |
| frog | frogstoad turtle monkey lizard | 0.480 | peacock butterfly freshwater IdahoExterior terrestrial | 0.087 | butterflypeacockfreshwater | 0.073 | frogstoadturtlemonkey lizard | 0.101 |
| house | houses home apartment bedroom residence | 0.446 | People other laughing Registered gyrating | 0.080 | oneput areahadeveryone | 0.063 | houseshomeresidencehomes garage | 0.160 |
| mouse | micerat cursor keyboard rabbit | 0.499 | operational upheld Foley Mouse redundant | 0.073 | statusredundantwebcamsoperational digger | 0.045 | rat cursorhamsterrodenttyping | 0.141 |
| table | tables diningchairs chairdesk | 0.488 | oven xb saki truck ids chairs | 0.083 | oven | 0.068 | tableschairschairsofafurniture | 0.117 |

这里有几个观察：

* 按汉明距离排序比简单的暴力余弦距离搜索快约 6 倍。但结果质量明显下降，而且正如我们后面会解释的，这种质量不太可能稳健。
* 过滤到距离 5 再按余弦距离重排，结果质量比按汉明距离排序更好。性能也更优，响应时间比暴力搜索快最多 10 倍。但结果质量在我们的搜索词上并不一致地稳健，这促使我们把最小距离提高到 10。
* 按距离 10 过滤再按余弦距离重排，能稳定给出高质量结果。这种做法比标准余弦距离快 4 倍。

{{< figure src="/images/posts/clickhouse/blog-0099-approximate-nearest-neighbour-ann-with-sql-powered-local-sensitive-hashing-lsh-r/02-compare.svg" caption="以 cat 为例的两条执行路径：暴力 cosine 扫描要读 2.70 GB、210 万行全部参与计算；LSH 层把 PREWHERE 距离条件压在 13 MiB 的位列上，只读约 48 MB 的窗口再重算精确 cosine，用一点召回率换 3–9 倍响应时间。" >}}

### 更简单的平面

我们之前用中点创建平面的做法相对复杂。如前所述，如果向量已归一化（GloVe 就是如此），平面创建可以简单到在空间中生成代表其法向量的随机点。这些点需要归一化到 -1 到 1 之间，并从正态分布中选取，即我们实际上想从单位球面上均匀采样。从[数学上](https://math.stackexchange.com/questions/444700/uniform-distribution-on-the-surface-of-unit-sphere)说，这要求我们[使用向量的范数](https://stackoverflow.com/questions/59954810/generate-random-points-on-10-dimensional-unit-sphere)，在 ClickHouse 里就是 [L2Norm](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions#l2norm) 函数。下面这条 `INSERT INTO` 用 ClickHouse 的 [randNormal](https://clickhouse.com/docs/en/sql-reference/functions/random-functions#randnormal) 与 [L2Norm](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions#l2norm) 函数，在单位球面上生成 128 个点/平面，每个 300 维。这里用数组函数有一点复杂度——为控制篇幅，我们把它留给读者自行拆解。

```sql
INSERT INTO planes_simple SELECT projection / L2Norm(projection) AS projection
FROM
(
    SELECT arrayJoin(arraySplit((x, y) -> y, groupArray(e), arrayMap(x -> ((x % 300) = 0), range(128 * 300)))) AS projection
    FROM
    (
        SELECT CAST(randNormal(0, 1), 'Float32') AS e
        FROM numbers(128 * 300)
    )
)
```

在这种情况下，我们的平面只由一个点构成。这简化了填充 `glove_lsh_simple` 位哈希表所需的查询。这个简化显著改善了插入时间——现在只要 43 秒（从 100 秒降下来）。

```sql
INSERT INTO glove_lsh_simple
WITH
    128 AS num_bits,
    (
        SELECT groupArray(projection) AS projections
        FROM
        (
            SELECT *
            FROM planes_simple
            LIMIT num_bits
        )
    ) AS projections
SELECT
    word,
    vector,
    arraySum((projection, bit) -> bitShiftLeft(toUInt128(dotProduct(vector, projection) > 0), bit), projections, range(num_bits)) AS bits
FROM glove
SETTINGS max_block_size = 1000

0 rows in set. Elapsed: 43.425 sec. Processed 2.20 million rows, 2.69 GB (50.57 thousand rows/s., 61.95 MB/s.)
```

查询也更直白，结果相当：

```sql
WITH
    'dog' AS search_term,
    (
        SELECT vector
        FROM glove
        WHERE word = search_term
        LIMIT 1
    ) AS target_vector,
    128 AS num_bits,
    (
        SELECT groupArray(projection) AS projections
        FROM
        (
            SELECT *
            FROM planes_simple
            LIMIT num_bits
        )
    ) AS projections,
    (
        SELECT arraySum((projection, bit) -> bitShiftLeft(toUInt128(dotProduct(target_vector, projection) > 0), bit), projections, range(num_bits))
    ) AS target
SELECT word
FROM glove_lsh_simple
WHERE word != search_term
ORDER BY bitCount(bitXor(bits, target)) ASC
LIMIT 5

┌─word────┐
│ dogs    │
│ puppy   │
│ pet     │
│ doggy   │
│ puppies │
└─────────┘

5 rows in set. Elapsed: 0.066 sec. Processed 2.21 million rows, 81.26 MB (33.63 million rows/s., 1.24 GB/s.)
Peak memory usage: 53.71 MiB.
```

注意这里我们也拿到了小幅性能提升，原因是查询复杂度下降了。

## 优势与局限

相比 HNSW 这类更复杂的 ANN 算法，这个方法有不少优点。我们已经看到，当配合一个窗口上的重新打分时，它能保住相关性准确度，同时拿到不错的加速——大约 4 倍。上面的结果也显示我们的查询内存开销非常低，约 50 MiB。这可以归因于 ClickHouse 并不把所有位集合都存进内存，同时索引表示本身也非常高效，每个向量只有 128 位。这个方法还不需要把索引常驻内存，磁盘上的表示非常紧凑，如下所示：

```sql
SELECT
    table,
    name,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size
FROM system.columns
WHERE table = 'glove_lsh'
GROUP BY table, name

┌─table─────┬─name───┬─compressed_size─┬─uncompressed_size─┐
│ glove_lsh │ word   │ 8.37 MiB        │ 12.21 MiB         │
│ glove_lsh │ vector │ 1.48 GiB        │ 1.60 GiB          │
│ glove_lsh │ bits   │ 13.67 MiB       │ 21.75 MiB         │
└───────────┴────────┴─────────────────┴───────────────────┘

5 rows in set. Elapsed: 0.024 sec.
```

从上表可以看到，我们的 bits 列（也就是索引）在磁盘压缩后约 13 MiB，而存储向量需要 1.5 GiB。此外，追加新行也很简单、计算便宜——我们在插入时计算 bits 列。最后，这个方法天然契合 ClickHouse 的并行执行模型，也容易分布式部署。这可以通过给节点加更多核（即纵向扩展）或把数据分片到多个节点来实现。另一种方式是 ClickHouse Cloud：数据只有一份副本存在对象存储里，计算与存储分离，用户可以动态扩展节点。以上任一种方式都能让工作并行化，从而加速查询或支撑更高的 QPS。

最后，可能有意思的一点是这个方法如何特别契合 ClickHouse 及其磁盘上的列式结构。眼尖的读者会注意到我们按 bits 列本身对表排序，即 `ORDER BY (bits, word)`。当按距离 N 过滤并重新打分头部结果时，我们的查询可以利用这个排序来加速，避免完整的线性扫描。我们的距离条件写在 `PREWHERE` 条件里，这实际上意味着先（并行地）扫描位列以定位匹配的 granule。考虑到这一列的大小（约 13 MiB），在 ClickHouse 高度向量化的查询流水线里做这件事极快。向量列（大得多，1.5 GiB）只会为那些匹配 `PREWHERE` 距离条件的 granule 加载并扫描。这种两步过滤把需要加载的数据量降到最低，也是我们性能的来源之一。

![PREWHERE 先扫位列定位 granule，再按需加载向量列](https://clickhouse.com/uploads/prewhere_ann_02eedc484b.png)

> 💡 **译注**：这里的加速来自「列存 + 排序键 + PREWHERE」三件事的叠加，而不是位运算本身有多快。位列按 `bits` 排序，意味着汉明距离相近的向量在物理上聚集在同一批 granule 里；`PREWHERE` 让 ClickHouse 只读位列就能判断哪些 granule 可能命中，从而跳过大得多的向量列。换句话说，真正省钱的是 I/O 跳过率——13 MiB 的位列扫一遍几乎免费，而省下的 1.5 GiB 向量列读取才是 10 倍加速的主体。这也解释了为什么阈值取太大（比如 30）就看不出收益：命中 granule 太多，等于又退化成全扫。

尽管上面这串优点很有说服力，也存在一些局限。我们没有严格评估召回率，但这个方法不太可能和 HNSW 这类基于图的方案一样有效。所有 ANN 算法都要在「参数化程度」与「用于划分和表示高维空间的数据结构大小」之间妥协。基于图的算法高度参数化，能算出空间更细粒度的表示。

最重要的是，这类方法总是能更好地表达「邻居」这个概念。我们这种相当粗糙的空间划分，假设了对空间一无所知，把它切成随机生成的平面（尽管我们的中点方案用到了空间的一些信息，但也相当粗糙）。如果向量在每个维度上都是均匀分布，这完全没问题。不幸的是，现实并非如此，成簇的向量更常见。如果平面把这些簇切开，两个相邻向量的邻近性实际上可能在编码中丢失。例如，考虑下图：

![随机平面把「狗」相关的一簇切开](https://clickhouse.com/uploads/splitting_clusters_ann_88bdb9b548.png)

在这个例子里，我们丢掉了一些与 "dog" 相似的概念，因为它们落在划分平面的两侧。随着平面数量增加，这个问题会变轻，例如再有 127 个平面的话，不太可能全都恰好切开这两个点。但它们很可能仍以不完美的方式划分空间，从而带来不完美的相关性。

更进一步，我们的距离度量相当粗糙，无法在不同搜索之间比较。一个具体的距离值，对「接近」或两个向量是否「相邻」的含义，取决于它在空间中的位置。例如距离 4 在空间的稀疏区域可能代表一个近邻，反之在向量密集的区域可能毫无意义。

一个可能的类比是：人的「邻居」概念相对于人口密度而言——在纽约，邻居大概就是对面公寓里的人；在怀俄明州的偏远地区，大概是几十英里外。HNSW 这类基于图的算法通过使用更多参数、更细致地映射空间、更好地划分点，解决了这个问题，从而给出更优的最近邻度量。不过它们在更新和高效持久化到磁盘上更昂贵。

这些因素使得我们用汉明距离算出的距离度量粗糙，只是一个估计。我们用精确余弦距离做重新打分，确实很好地缓解了这个问题，同时保住了性能收益。

## 调参

最后，我们简要回答一个问题：到底需要多少个超平面，也就是位哈希应该多长。这足以写一篇更长的博客，但总结来说，它同时取决于向量数量和维度。一般地，位越多 = 搜索质量（与召回率）越好，因为对空间的参数化和划分更充分，同时 LSH 值碰撞更少，代价是查询性能更慢。

对 GloVe，我们的 LSH 有 128 位，等于给哈希约 `2^128 = 3.4e38` 个桶。配合 200 万个向量，碰撞概率应该极低。哈希或许可以降到 32 位（用 `UInt32` 表示），只要桶数足够使碰撞最小。不过我们在 GloVe 上的简短测试表明，尽管大多数桶从未被填满，128 位仍给出了最好的结果质量——每个桶的向量数可以用对位列做一次简单聚合计数得出。虽然平均每个桶不到一个向量、没有碰撞，但把分辨率提高到避免碰撞所需的水平之上，能改善桶的精度与对空间的划分。

更高维向量的用户可能想试试更多位，例如用 `UInt256` 取 256 位。更大的空间需要更多平面才能有效划分向量。但要注意，这需要更多计算开销，因为要比较更多位。总之，位数/平面数往往依赖数据集，需要做一些测试（尤其在结合距离阈值和重新打分时），不过 128 看起来是个不错的起点。

## 结语

本文我们看了 ClickHouse 用户如何仅用 SQL 就建出向量索引来加速最近邻搜索。更具体地说，通过在高维空间中创建随机超平面并计算位序列，我们可以用汉明距离计算来估计向量之间的距离。这个方法能把向量搜索最高加速 10 倍，若要与精确结果对齐则约 4 倍。我们给出了这个方法的优缺点。欢迎告诉我们它是否有用，以及你是否在自己的数据集上试过。

## 总结

- **「用位运算粗筛 + 精确重排」是这套方案的全部精髓**。单靠汉明距离排序快但质量差（约 6 倍加速，结果不稳定）；加上 `PREWHERE approx_distance <= N` 再按余弦重排，才能同时拿到速度与质量。两步缺一不可。
- **阈值 N 必须按数据集调，不能照抄**。GloVe 2.1M 词上，距离 ≤ 5 只剩 52 行，部分搜索词会漏；取 10 才稳定，但加速比从 10 倍回落到 4 倍。上线前应该先用 `GROUP BY approx_distance` 看分布。
- **加速的主要来源是 I/O 跳过，而不是位运算**。`ORDER BY (bits, word)` + `PREWHERE` 让 13 MiB 的位列先筛出 granule，1.5 GiB 的向量列只对命中部分加载。位数列越小、越有序，这一层收益越明显，这也是它比「把索引全塞内存」更省的原因。
- **它打不过 HNSW 的地方是清晰的：空间划分是随机的**。随机超平面不理解数据分布，会切开本该相近的簇；汉明距离也是「绝对」度量，无法跨搜索比较（距离 4 在稀疏区是近邻，在密集区毫无意义）。用精确余弦重排可以缓解，但召回率上限仍在。
- **工程上它有几个别人给不了的好处**：索引只有 13.67 MiB，不需要常驻内存，不需要专门的索引构建/合并流程，插入时顺手算一次 `bits` 即可，天然并行与可分片。对一个已经有 ClickHouse、不想再引一套向量库的团队，这是最低摩擦的起点。
- **版本注意**：对 `UInt128` 用 `bitHammingDistance` 需要 ClickHouse **23.11+**（PR #57073），更早版本用 `bitCount(bitXor(bits, target))`。另外插入时记得把 `max_block_size` 降到 1000，否则 `arraySum` 携带的平面状态会撑爆内存。
