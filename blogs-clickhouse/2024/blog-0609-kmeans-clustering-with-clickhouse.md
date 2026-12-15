# 如何只用 ClickHouse SQL 扩展 K-Means 聚类

> 原文标题：How to Scale K-Means Clustering with just ClickHouse SQL
> 原文链接：https://clickhouse.com/blog/kmeans-clustering-with-clickhouse
> 发布日期：2024-04-10

---

## 核心要点

- 只用 ClickHouse SQL 就能实现 K-Means：一次迭代等价于一条 `INSERT INTO SELECT`，Materialized View 负责增量维护质心，**不需要额外的 Python 计算框架**。
- 170M 行 NYC 出租车数据在 **60 核** ClickHouse 服务上、k=5 时约 **3 分钟**跑完聚类；同样任务在 64 核 `m5d.16xlarge` 上用 scikit-learn 需要 **6132 秒**，慢 34 倍以上。
- 3M 行子集在 12 vCPU ClickHouse Cloud 节点上约 **30 次迭代、20 秒**收敛；而同样资源的 scikit-learn 需要 100 分钟以上、90 GB 内存。
- 关键技巧是用 `avgForEachState` / `avgForEachMerge` 存取**聚合状态**而不是平均值——平均值的平均是错的，状态可以继续合并。
- 把 `centroids` 表按 `ORDER BY (k, iteration, centroid)` 组织，一张表就能同时保存多个 K、多次迭代的中间态，最终行数很小，查询极快。
- 收敛判定不看「零移动」，而是设阈值：每 5 次迭代检查一次，若移动的点少于 **1000** 个就停。

## 导读

这篇文章在回答一个原本不属于 OLAP 数据库的问题：能否不离开 SQL，就把 K-Means 跑在上亿甚至数十亿行上？作者的切入点很实用——他们最初只是帮用户算「每个客户的向量质心」，而质心计算恰好是 K-Means 的核心步骤。于是依次解决了三件事：用 `avgForEachState` 把质心计算挪到写入时（比直接 `GROUP BY` 快 1700 倍以上）、用 `AggregatingMergeTree` 按 `(k, iteration, centroid)` 组织中间态、用一条 `INSERT INTO SELECT` 表达一次迭代。最后在 NYC 出租车数据上验证到 170M 行，并给出 SSE 肘部法选 K 和用 SQL 做聚类画像的完整查询。读完可以照着 notebook 复现整套流程。

---

## 引言

最近在帮一位用户从 ClickHouse 中存放的向量计算质心时，我们意识到同样的解法也可以用来实现 K-Means 聚类。他希望在可能高达数十亿个数据点的规模上解决这个问题，同时确保内存可以被严格控制。本文中，我们尝试只用 SQL 实现 K-Means 聚类，并展示它可以扩展到数十亿行。

> 在撰写本文的过程中，我们了解到 Boris Tyshkevich 所做的工作。虽然本文采用了不同的方法，但我们仍要对 Boris 的工作表示认可——他比我们早得多就有了这个想法！

在用 ClickHouse SQL 实现 K-Means 的过程中，我们在 3 分钟内完成了 170M 条 NYC 出租车行程的聚类。同样资源下的 scikit-learn 等效操作需要 100 分钟以上，并且要求 90GB 内存。在没有内存限制、且 ClickHouse 会自动分发计算的前提下，我们展示了 ClickHouse 可以加速机器学习负载并缩短迭代时间。

![kmeans_cluster_1.png](https://clickhouse.com/uploads/kmeans_cluster_1_b68b16e5d0.png)

本文所有代码都可以在[这个 notebook](https://github.com/ClickHouse/examples/blob/main/blog-examples/kmeans/kmeans.ipynb) 中找到。

## 为什么要在 ClickHouse SQL 里做 K-Means？

用 ClickHouse SQL 做 K-Means 的核心动机是：训练过程不受内存限制，凭借质心的增量计算（并通过设置限制内存开销），使得聚类 PB 级数据集成为可能。相比之下，用基于 Python 的方案把这套负载分布到多台服务器上，需要额外的框架和额外的复杂度。

此外，我们可以轻松提高[聚类过程中的并行度](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)，从而用满一个 ClickHouse 实例的全部资源。如果需要处理更大的数据集，我们只需扩容数据库服务——在 ClickHouse Cloud 上这是一个简单操作。

为 K-Means 变换数据只是一条简单的 SQL 查询，每秒可以处理数十亿行。当质心和点都存放在 ClickHouse 中时，我们可以只用 SQL 计算模型误差等统计量，并可能把这些簇用于其他操作，例如向量搜索中的乘积量化（product quantization）。

## K-Means 回顾

K-Means 是一种[无监督机器学习算法](https://cloud.google.com/discover/what-is-unsupervised-learning)，用于把数据集划分成 K 个互不重叠的子群（簇），每个数据点归属于均值最近的那个簇（即该簇的质心）。过程从随机或基于某种启发式初始化 K 个质心开始，这些质心作为各簇的初始代表。随后算法在两个主要步骤之间迭代，直至收敛：分配（assignment）与更新（update）。

在分配步骤中，每个数据点根据它与各质心之间的欧氏距离（或其他距离度量）被分到最近的簇。在更新步骤中，质心被重新计算为分到各自簇的全部点的均值，其位置可能发生移动。

这个过程保证收敛：点对簇的归属最终会稳定下来，不再在迭代之间发生变化。簇的个数 K 需要事先指定，并极大地影响算法效果，最优值取决于数据集与聚类目标。更多细节推荐这篇[出色的综述](https://medium.com/@dilekamadushan/introduction-to-k-means-clustering-7c0ebc997e00)。

## 点与质心

我们这位用户提出的关键问题是能高效地计算质心。假设我们有一张简单的 `transactions` 表 schema，其中每一行代表某个客户的一笔银行交易。ClickHouse 中的向量用 `Array` 类型表示。

```sql
CREATE TABLE transactions
(
  id UInt32,
  vector Array(Float32),
  -- e.g.[0.6860357,-1.0086979,0.83166444,-1.0089169,0.22888935]
  customer UInt32,
  ...other columns omitted for brevity
)
ENGINE = MergeTree ORDER BY id
```

这位用户想找出每个客户的质心，也就是与该客户关联的所有交易向量的逐位置平均。要得到这组平均向量，我们可以使用 [`avgForEach`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/avg) 函数。例如，考虑 3 个向量（每个含 4 个元素）求平均的例子：

```sql
WITH vectors AS
   (
       SELECT c1 AS vector
       FROM VALUES([1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12])
   )
SELECT avgForEach(vector) AS centroid
FROM vectors

┌─centroid──┐
│ [5,6,7,8] │
└───────────┘
```

在我们最初的 `transactions` 表上，按客户计算平均就变成：

```sql
SELECT customer, avgForEach(vector) AS centroid FROM transactions GROUP BY customer
```

这种做法虽然简单，但有几个局限。第一，对非常大的数据集，当 `vector` 含有很多 `Float32` 点、且 `customer` 列有很多唯一值（高基数）时，这个查询会非常吃内存。第二，也许与 K-Means 更相关：新数据插入后我们必须重跑这个查询，效率低下。我们可以通过 Materialized View 和 AggregatingMergeTree 引擎来解决这些问题。

### 用 Materialized View 增量计算质心

Materialized View 让我们可以把计算质心的成本转移到插入时刻。与其他数据库不同，ClickHouse 的 Materialized View 只是一个触发器：当数据块被插入某张表时，它对这批数据运行一个查询，查询结果被插入第二张「目标」表。在本例中，Materialized View 的查询会计算质心，并把结果插入 `centroids` 表。

![Incremental computing centroids with MV.png](https://clickhouse.com/uploads/Incremental_computing_centroids_with_MV_ca482bcd3f.png)

这里有几个重要细节：

* 计算质心的查询必须以「能与后续结果集合并」的形式产出结果集——因为每个被插入的数据块都会产出一个结果集。我们不是简单地把平均值发到 `centroids` 表（[平均值的平均是错的](https://www.stevefenton.co.uk/blog/2020/02/can-you-average-averages-in-your-analytics/)），而是发送[「平均值状态」（average state）](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states#working-with-aggregation-states)。平均值状态的表示中包含向量每个位置的和，以及一个计数。这通过 [`avgForEachState`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators#-state) 函数实现——注意到我们只是在函数名后追加了 `State`！存储这些聚合状态需要 AggregatingMergeTree 表引擎，下面我们会进一步探讨。
* 整个流程是增量的，`centroids` 表最终保存最终状态，即每个质心一行。读者会注意到，接收插入的表使用 Null 表引擎——这会让插入的行被直接丢弃，从而省去每次迭代都写入完整数据集所伴随的 IO。
* Materialized View 的查询只会在数据块被插入时执行。每个块的行数会因插入方式而异。如果由客户端侧构造数据块（例如使用 Go 客户端），我们建议每块至少 1000 行。如果由服务端构造数据块（例如通过 HTTP 插入），块的大小也[可以指定](https://clickhouse.com/docs/en/operations/settings/settings#max_insert_block_size)。
* 如果使用 `INSERT INTO SELECT`，且 ClickHouse 从另一张表或外部源（如 S3）读取行，块大小可以由几个关键参数控制，详情见[之前的博客](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#shifting-gears)。这些设置（以及[插入线程数](https://clickhouse.com/docs/en/operations/settings/settings#max-insert-threads)）对内存占用（块越大 = 内存越多）和摄入速度（块越大 = 越快）都有显著影响。这意味着内存用量[可以被精细控制](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#formula-one)，代价是性能。

### AggregatingMergeTree

我们的目标表 `centroids` 使用 [AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree) 引擎：

```sql
CREATE TABLE centroids
(
   customer UInt32,
   vector AggregateFunction(avgForEach, Array(Float32))
)
ENGINE = AggregatingMergeTree  ORDER BY customer
```

这里的 `vector` 列存放的是上面 [`avgForEachState`](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states) 函数产生的聚合状态。这些是中间质心，必须合并才能得到最终答案。该列必须使用合适的类型 [`AggregateFunction(avgForEach, Array(Float32))`](https://clickhouse.com/docs/en/sql-reference/data-types/aggregatefunction)。

与所有 ClickHouse 的 MergeTree 表一样，AggregatingMergeTree [把数据存成需要合并的 parts](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)，并在后台透明合并，以便更高效地查询。合并含有聚合状态的 parts 时，必须保证只有属于同一 customer 的状态被合并。这实际上是通过 `ORDER BY` 子句按 `customer` 列排序表来实现的。在查询时，我们同样必须确保中间状态被分组并合并，这可以通过对 `customer` 列 `GROUP BY` 并使用 `avgForEach` 的 Merge 等价函数 `avgForEachMerge` 来实现。

```sql
SELECT customer, avgForEachMerge(vector) AS centroid
FROM centroids GROUP BY customer
```

> 所有聚合函数都有对应的 state 函数，只要在函数名后追加 `State`；它产生一个中间表示，可被存储，之后再用 `Merge` 等价函数取出并合并。更多细节推荐[这篇博客](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states)以及我们[自家的 Mark](https://www.youtube.com/watch?v=7ApwD0cfAFI) 的视频。

与我们之前的 `GROUP BY` 相比，这条查询会非常快。计算平均的大部分工作已经被挪到插入时刻，只剩少量行需要在查询时合并。看看下面两种做法在 48GiB、12 vCPU 的 Cloud 服务上处理 1 亿条随机交易时的表现。数据的加载步骤见[这里](https://gist.github.com/gingerwizard/f92337c1d0b04372adff8c2821cab46a)。

对比从 `transactions` 表计算质心的性能：

```sql
SELECT customer, avgForEach(vector) AS centroid
FROM transactions GROUP BY customer
ORDER BY customer ASC
LIMIT 1 FORMAT Vertical

10 rows in set. Elapsed: 147.526 sec. Processed 100.00 million rows, 41.20 GB (677.85 thousand rows/s., 279.27 MB/s.)

Row 1:
──────
customer: 1
centroid: [0.49645231463677153,0.5042792240640065,...,0.5017436349466129]

1 row in set. Elapsed: 36.017 sec. Processed 100.00 million rows, 41.20 GB (2.78 million rows/s., 1.14 GB/s.)
Peak memory usage: 437.54 MiB.
```

与 `centroids` 表相比，后者快 1700 倍以上：

```sql
SELECT customer, avgForEachMerge(vector) AS centroid
FROM centroids GROUP BY customer
ORDER BY customer ASC
LIMIT 1
FORMAT Vertical

Row 1:
──────
customer: 1
centroid: [0.49645231463677153,0.5042792240640065,...,0.5017436349466129]

1 row in set. Elapsed: 0.085 sec. Processed 10.00 thousand rows, 16.28 MB (117.15 thousand rows/s., 190.73 MB/s.)
```

## 把它们组装起来

既然已经能增量计算质心，接下来聚焦 K-Means 聚类。假设我们要对一张 `points` 表做聚类，每行都有一个向量表示。这里我们是按相似性聚类，而不像处理 transactions 时那样只按 customer 计算质心。

### 单次迭代

我们需要能在算法的每次迭代后保存当前质心。**眼下先假设我们已经确定了最优的 K 值。** 我们的质心目标表大致如下：

```sql
CREATE TABLE centroids
(
  k UInt32,
  iteration UInt32,
  centroid UInt32,
  vector AggregateFunction(avgForEach, Array(Float32))
)
ENGINE = AggregatingMergeTree
ORDER BY (k, iteration, centroid)
```

`k` 列的值设为我们选定的 K。这里的 `centroid` 列表示质心编号本身，取值在 0 到 `K-1` 之间。我们不为算法的每次迭代单独建表，而是简单地加一个 `iteration` 列，并让排序键为 `(k, iteration, centroid)`。ClickHouse 会确保中间状态只在每个唯一的 K、centroid 和 iteration 组合内合并。这意味着最终行数会很小，从而保证这些质心的查询速度。

用于计算质心的 Materialized View 应该看起来很熟悉，只需小幅调整，加上 `GROUP BY k, centroid, iteration`：

```sql
CREATE TABLE temp
(
   k UInt32,
   iteration UInt32,
   centroid UInt32,
   vector Array(Float32)
)
ENGINE = Null

CREATE MATERIALIZED VIEW centroids_mv TO centroids
AS SELECT k, iteration, centroid, avgForEachState(vector) AS vector
FROM temp GROUP BY k, centroid, iteration
```

注意我们的查询是在插入 `temp` 表的数据块上执行，而不是在数据源表 transactions 上执行——后者没有 `iteration` 或 `centroid` 列。这张 temp 表接收我们的插入，并同样使用 Null 表引擎以避免写入数据。有了这些积木，我们可以把假设 `K = 5` 时的单次迭代画出来：

![kmeans_clickhouse.png](https://clickhouse.com/uploads/kmeans_clickhouse_59999c3dc2.png)

上图展示了我们如何向 temp 表插入、从而通过以 `points` 表为数据源执行 `INSERT INTO SELECT` 来计算质心。**这次插入实质上代表算法的一次迭代。** 这里的 `SELECT` 查询至关重要，因为它需要指明交易向量及其当前所属质心与迭代号（以及固定的 K 值）。后两者该怎么算？完整的 `INSERT INTO SELECT` 如下：

```sql
INSERT INTO temp
WITH
  5 as k_val,
  -- (1) obtain the max value of iteration - will be the previous iteration
  (
      SELECT max(iteration)
      FROM centroids
      -- As later we will reuse this table for all values of K
      WHERE k = k_val
  ) AS c_iteration,
  (
      -- (3) convert centroids into a array of tuples 
      -- i.e. [(0, [vector]), (1, [vector]), ... , (k-1, [vector])]
      SELECT groupArray((centroid, position))
      FROM
      (
         -- (2) compute the centroids from the previous iteration
          SELECT
              centroid,
              avgForEachMerge(vector) AS position
          FROM centroids
          WHERE iteration = c_iteration AND k = k_val
          GROUP BY centroid
      )
  ) AS c_centroids
SELECT
  k_val AS k,
  -- (4) increment the iteration
  c_iteration + 1 AS iteration,
  -- (5) find the closest centroid for this vector using Euclidean distance
  (arraySort(c -> (c.2), arrayMap(x -> (x.1, L2Distance(x.2, vector)), c_centroids))[1]).1 AS centroid,
  vector AS v
FROM points
```

首先，在 (1) 处，这个查询找出上一次迭代的编号。随后在 (2) 处的 CTE 中使用它，借助前面展示过的同一个 `avgForEachMerge` 查询，确定该次迭代（以及所选 K）产生的质心。这些质心通过 `groupArray` 查询折叠成一行、内含一个 Tuple 数组，以便与点做匹配。在 `SELECT` 中，我们递增迭代编号 (4)，并针对每个点、用[`L2Distance`](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions#l2distance) 函数计算欧氏距离、配合 [`arrayMap`](https://clickhouse.com/docs/en/sql-reference/functions/array-functions#sort) 与 [`arraySort`](https://clickhouse.com/docs/en/sql-reference/functions/array-functions#sort) 函数，算出新的最近质心 (5)。

通过把带有「基于上一次迭代的质心归属」的行插入 temp，我们就让 Materialized View 计算出了新的质心（迭代值 +1）。

### 初始化质心

上面假设我们已有第 1 次迭代的初始质心，用来计算归属。这需要我们对系统做初始化。做法很简单：用下面的查询选出 K 个随机点插入即可（k=5）：

```sql
INSERT INTO temp WITH
  5 as k_val,
  vectors AS
  (
      SELECT vector
      FROM points
      -- select random points, use k to make pseudo-random
      ORDER BY cityHash64(concat(toString(id), toString(k_val))) ASC
      LIMIT k_val -- k
  )
SELECT
  k_val as k,
  1 AS iteration,
  rowNumberInAllBlocks() AS centroid,
  vector
FROM vectors
```

> 成功的聚类对质心的初始位置非常敏感；糟糕的初始分配会导致收敛缓慢或聚类效果欠佳。我们稍后会讨论这一点。

### 质心归属与何时停止迭代

以上所有内容构成单次迭代（以及初始化步骤）。每次迭代之后，我们都需要基于「聚类是否已收敛」的经验测量来决定是否停止。最简单的做法是：当点不再改变所属质心（因而不再改变所属簇）时就停止。

> 要判断哪些点属于哪些质心，我们可以随时复用前面 `INSERT INTO SELECT` 里的那个 `SELECT`。

要计算上一次迭代中有多少点换了簇，我们先算出前两次迭代（1）与（2）的质心。再用它们分别确定每个点在每次迭代中的质心归属（3）与（4）。若两者相同（5），返回 0，否则返回 1。对这些值求和（6），就得到换簇点的数量。

```sql
WITH 5 as k_val,
(
      SELECT max(iteration)
      FROM centroids
) AS c_iteration,
(
  -- (1) current centroids
  SELECT groupArray((centroid, position))
  FROM
  (
      SELECT
          centroid,
          avgForEachMerge(vector) AS position
      FROM centroids
      WHERE iteration = c_iteration AND k = k_val
      GROUP BY centroid
  )
) AS c_centroids,
(
  -- (2) previous centroids
  SELECT groupArray((centroid, position))
  FROM
  (
      SELECT
          centroid,
          avgForEachMerge(vector) AS position
      FROM centroids
      WHERE iteration = (c_iteration-1) AND k = k_val
      GROUP BY centroid
  )
) AS c_p_centroids
-- (6) sum differences
SELECT sum(changed) FROM (
  SELECT id,
  -- (3) current centroid for point
  (arraySort(c -> (c.2), arrayMap(x -> (x.1, L2Distance(x.2, vector)), c_centroids))[1]).1 AS cluster,
  -- (4) previous centroid for point
  (arraySort(c -> (c.2), arrayMap(x -> (x.1, L2Distance(x.2, vector)), c_p_centroids))[1]).1 AS cluster_p,
  -- (5) difference in allocation
  if(cluster = cluster_p, 0, 1) as changed
  FROM points
)
```

## 一个测试数据集

以上大多是理论。让我们看看它在真实数据集上是否真的可行！为此我们使用广受欢迎的 NYC 出租车数据集的一个 3M 行子集，希望这些簇更容易让人产生联想。从 S3 建表并插入数据：

```sql
CREATE TABLE trips (
  trip_id         	UInt32,
  pickup_datetime 	DateTime,
  dropoff_datetime	DateTime,
  pickup_longitude	Nullable(Float64),
  pickup_latitude 	Nullable(Float64),
  dropoff_longitude   Nullable(Float64),
  dropoff_latitude	Nullable(Float64),
  passenger_count 	UInt8,
  trip_distance   	Float32,
  fare_amount     	Float32,
  extra           	Float32,
  tip_amount      	Float32,
  tolls_amount    	Float32,
  total_amount    	Float32,
  payment_type    	Enum('CSH' = 1, 'CRE' = 2, 'NOC' = 3, 'DIS' = 4, 'UNK' = 5),
  pickup_ntaname  	LowCardinality(String),
  dropoff_ntaname 	LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (pickup_datetime, dropoff_datetime);

INSERT INTO trips SELECT trip_id, pickup_datetime, dropoff_datetime, pickup_longitude, pickup_latitude, dropoff_longitude, dropoff_latitude, passenger_count, trip_distance, fare_amount, extra, tip_amount, tolls_amount, total_amount, payment_type, pickup_ntaname, dropoff_ntaname
FROM gcs('https://storage.googleapis.com/clickhouse-public-datasets/nyc-taxi/trips_{0..2}.gz', 'TabSeparatedWithNames');
```

### 特征选择

特征选择对好的聚类至关重要，因为它直接影响所形成簇的质量。这里我们不深入讨论如何选择特征；感兴趣的读者可以在 [notebook](https://github.com/ClickHouse/examples/blob/main/blog-examples/kmeans/kmeans.ipynb) 中找到说明。我们最终得到如下 `points` 表：

```sql
CREATE TABLE points
(
   `id` UInt32,
   `vector` Array(Float32),
   `pickup_hour` UInt8,
   `pickup_day_of_week` UInt8,
   `pickup_day_of_month` UInt8,
   `dropoff_hour` UInt8,
   `pickup_longitude` Float64,
   `pickup_latitude` Float64,
   `dropoff_longitude` Float64,
   `dropoff_latitude` Float64,
   `passenger_count` UInt8,
   `trip_distance` Float32,
   `fare_amount` Float32,
   `total_amount` Float32
) ENGINE = MergeTree ORDER BY id
```

为了填充这张表，我们使用一条 `INSERT INTO SELECT` SQL 查询，它负责创建特征、做缩放，并过滤掉异常值。注意我们最终的列同时也被编码进一个 `vector` 列。

> 链接里的查询是我们第一次尝试生成特征。我们预期这里还有更多可做的工作，可能产出比文中更好的结果。欢迎提出建议！

### 一点点 Python

我们已经描述了算法的一次迭代如何归结为一条 `INSERT INTO SELECT`，由 Materialized View 负责维护质心。这意味着我们需要把这句语句调用 N 次，直到收敛发生。

> 我们没有等到「没有任何点在质心之间移动」这一状态，而是使用 1000 作为阈值，即若移动簇的点少于 1000 个就停止。该检查每 5 次迭代做一次。

由于大部分工作由 ClickHouse 完成，针对特定 K 值执行 K-Means 的伪代码变得非常简单。

```python
def kmeans(k, report_every = 5, min_cluster_move = 1000):
   startTime = time.time()
   # INITIALIZATION QUERY
   run_init_query(k)
   i = 0
   while True:
       # ITERATION QUERY
       run_iteration_query(k)
       # report every N iterations
       if (i + 1) % report_every == 0 or i == 0:
           num_moved = calculate_points_moved(k)
           if num_moved <= min_cluster_move:
               break
       i += 1
   execution_time = (time.time() - startTime))
   # COMPUTE d^2 ERROR
   d_2_error = compute_d2_error(k)
   # return the d^2, execution time and num of required iterations
   return d_2_error, execution_time, i+1
```

这个循环的完整代码（包括各项查询）可以在 [notebook](https://github.com/ClickHouse/examples/blob/main/blog-examples/kmeans/kmeans.ipynb#feature-engineering) 中找到。

### 选择 K

到目前为止，我们都假设 K 已经确定。确定 K 最优值有几种技术，其中最简单的一种是对每个 K 值计算各点与其所属簇之间距离的平方和（SSE）。这给我们一个希望最小化的成本指标。方法 `compute_d2_error` 用下面的 SQL 查询计算它（假设 K 取 5）：

```sql
WITH 5 as k_val,
(
       SELECT max(iteration)
       FROM centroids WHERE k={k}
) AS c_iteration,
(
   SELECT groupArray((centroid, position))
   FROM
   (
       SELECT
           centroid,
           avgForEachMerge(vector) AS position
       FROM centroids
       WHERE iteration = c_iteration AND k=k_val
       GROUP BY centroid
   )
) AS c_centroids
SELECT
   sum(pow((arraySort(c -> (c.2), arrayMap(x -> (x.1, L2Distance(x.2, vector)), c_centroids))[1]).2, 2)) AS distance
FROM points
```

> 随着 K 增大，这个值必然会下降。例如把 K 设为点的数量，每个簇就只有 1 个点，误差为 0。可惜这样的模型对数据毫无泛化能力！

随着 K 增大，SSE 通常会下降，因为数据点离各自簇的质心更近。目标是找到「肘点」（elbow point），即 SSE 下降速率发生明显变化的位置。这个点表明继续增大 K 的收益在递减。在肘点处选定 K，可以得到一个既能捕捉数据固有分组、又不过拟合的模型。识别肘点的一个简单方法是画出 K 与 SSE 的关系图、目视找出该值。对我们的 NYC 出租车数据，我们测量并绘制了 K 从 2 到 20 的 SSE：

![k_vs_d_2.png](https://clickhouse.com/uploads/k_vs_d_2_db70f33f8d.png)

这里的肘点不像我们希望的那样清晰，但 5 看起来是个合理的候选值。

> 以上结果基于对每个 K 值做的一次端到端运行。K-Means 可能收敛到局部最优，且不保证邻近的点会落在同一个簇里。建议对每个 K 值多跑几次、每次使用不同的初始质心，以找出最佳候选。

### 结果

如果我们选 5 作为 K 值，算法在一个 12 vCPU 的 ClickHouse Cloud 节点上大约经过 30 次迭代、20 秒收敛。这一做法在每次迭代中都会考虑全部 300 万行。

```none
k=5
initializing...OK
Iteration 0
Number changed cluster in first iteration: 421206
Iteration 1, 2, 3, 4
Number changed cluster in iteration 5: 87939
Iteration 5, 6, 7, 8, 9
Number changed cluster in iteration 10: 3610
Iteration 10, 11, 12, 13, 14
Number changed cluster in iteration 15: 1335
Iteration 15, 16, 17, 18, 19
Number changed cluster in iteration 20: 1104
Iteration 20, 21, 22, 23, 24
Number changed cluster in iteration 25: 390
stopping as moved less than 1000 clusters in last iteration
Execution time in seconds: 20.79200577735901
D^2 error for 5: 33000373.34968858
```

要把这些簇可视化，我们需要降维。为此我们使用[主成分分析（PCA）](https://en.wikipedia.org/wiki/Principal_component_analysis)。我们把 PCA 的 SQL 实现留到另一篇博客，这里只用 Python 在 10,000 个随机点的样本上做。我们可以通过检查主成分解释了多少方差，来评估 PCA 捕捉数据本质属性的效果。82% 低于通常采用的 90% 阈值，但足以理解我们聚类的有效性：

```none
Explained variances of the 3 principal components: 0.824
```

用这 3 个主成分，我们可以画出同样的 10,000 个随机点，并按各自所属簇着色。

![kmeans_1.png](https://clickhouse.com/uploads/kmeans_1_26cf9b1a0b.png)

聚类的 PCA 可视化显示出一个横跨 PC1 与 PC3 的密集平面，干净地分成四个不同的簇，暗示这些维度内方差受限。沿第 2 个主成分（PC2），可视化变得更稀疏，其中有一个簇（编号 3）偏离主群，可能特别值得关注。

要理解我们的簇，需要标签。理想情况下，我们会通过探索每个簇中每一列的分布、寻找独特特征与时空模式来生成这些标签。我们试着用一条 SQL 查询简洁地了解每个簇中每一列的分布。至于关注哪些列，我们可以检查 PCA 各成分的取值，找出占主导的维度。相关代码可在 notebook 中找到，结论如下：

```none
PCA1:: ['pickup_day_of_month: 0.9999497049810415', 'dropoff_latitude: -0.006371842399701939', 'pickup_hour: 0.004444108327647353', 'dropoff_hour: 0.003868258226185553', …]

PCA 2:: ['total_amount: 0.5489526881298809', 'fare_amount: 0.5463895585884886', 'pickup_longitude: 0.43181504878694826', 'pickup_latitude: -0.3074228612885196', 'dropoff_longitude: 0.2756342866763702', 'dropoff_latitude: -0.19809343490462433', …]

PCA 3:: ['dropoff_hour: -0.6998176337701472', 'pickup_hour: -0.6995098287872831', 'pickup_day_of_week: 0.1134719682173672', 'pickup_longitude: -0.05495391127067617', …]
```

对 PCA1 而言，`pickup_day_of_month` 很重要，暗示关注的是月内的什么时间。对 PC2 而言，上车与下车的位置、以及行程费用似乎贡献很大，这个成分大概聚焦于某种特定的行程类型。最后对 PC3，行程发生的小时似乎最相关。要理解这些列在每个簇之间随时间、日期与价格如何不同，我们同样只需一条 SQL 查询：

```sql
WITH
   5 AS k_val,
   (
       SELECT max(iteration)
       FROM centroids
       WHERE k = k_val
   ) AS c_iteration,
   (
       SELECT groupArray((centroid, position))
       FROM
       (
           SELECT
               centroid,
               avgForEachMerge(vector) AS position
           FROM centroids
           WHERE (iteration = c_iteration) AND (k = k_val)
           GROUP BY centroid
       )
   ) AS c_centroids
SELECT
   (arraySort(c -> (c.2), arrayMap(x -> (x.1, L2Distance(x.2, vector)), c_centroids))[1]).1 AS cluster,
   floor(avg(pickup_day_of_month)) AS pickup_day_of_month,
   round(avg(pickup_hour)) AS avg_pickup_hour,
   round(avg(fare_amount)) AS avg_fare_amount,
   round(avg(total_amount)) AS avg_total_amount
FROM points
GROUP BY cluster
ORDER BY cluster ASC

┌─cluster─┬─pickup_day_of_month─┬─avg_pickup_hour─┬─avg_fare_amount─┬─avg_total_amount─┐
│   	0 │              	11  │          	14    │          	11  │           	13 │
│   	1 │               	3   │          	14    │          	12  │           	14 │
│   	2 │              	18  │          	13    │          	11  │           	13 │
│   	3 │              	16  │          	14    │          	49  │           	58 │
│   	4 │              	26  │          	14    │          	12  │           	14 │
└─────────┴─────────────────────┴─────────────────┴─────────────────┴──────────────────┘

9 rows in set. Elapsed: 0.625 sec. Processed 2.95 million rows, 195.09 MB (4.72 million rows/s., 312.17 MB/s.)
Peak memory usage: 720.16 MiB.
```

簇 3 显然与更昂贵的行程相关。考虑到行程费用关联到一个主成分，而该成分同时把上车与下车位置也识别为关键，这些大概对应某种特定行程类型。其他簇需要更深入的分析，但看起来聚焦于月度模式。我们可以只把簇 3 的上车与下车位置画到地图上。下图中蓝色点代表上车位置，红色点代表下车位置：

![clusters_nyc_map.png](https://clickhouse.com/uploads/clusters_nyc_map_8c69700732.png)

仔细观察这张图可以发现，这个簇对应的是往返 JFK 机场的行程。

## 扩展性

前面例子只用了 NYC 出租车行程的 3M 行子集。在更大的数据集上测试——2009 年全部出租车行程（170M 行）——使用一个 60 核的 ClickHouse 服务，我们可以在约 3 分钟内完成 k=5 的聚类。

```none
k=5
initializing...OK
…
Iteration 15, 16, 17, 18, 19
Number changed cluster in iteration 20: 288
stopping as moved less than 1000 clusters in last iteration
Execution time in seconds: 178.61135005950928
D^2 error for 5: 1839404623.265372
Completed in 178.61135005950928s and 20 iterations with error 1839404623.265372
```

这产生的簇与之前较小规模子集的结果相似。在 64 核 `m5d.16xlarge` 上用 scikit-learn 跑同样的聚类需要 6132 秒，慢了 34 倍以上！复现这个基准的步骤可以在 notebook 末尾找到，scikit-learn 部分则参照[这些步骤](https://gist.github.com/gingerwizard/979e8e10fca6e0d186bf3eb848eb2628)。

{{< figure src="/images/posts/clickhouse/blog-0609-kmeans-clustering-with-clickhouse/01-flow.svg" caption="K-Means 的一次迭代：从 points 表选出每个点的最近质心写入 Null 引擎的 temp 表，Materialized View 用 avgForEachState 把质心以聚合状态增量写入 AggregatingMergeTree，下一轮再 Merge 回来继续。" >}}

> 💡 **译注**：这里真正的杠杆不在「SQL 能不能训模型」，而在成本曲线的形状。scikit-learn 的 K-Means 要把全部点读进内存、反复在进程内迭代，于是内存和核数都是硬墙；ClickHouse 把每次迭代变成一次顺序扫描加一次聚合状态写入，内存只跟「块大小 × 并发度」有关，与总行数无关。所以 3M 行到 170M 行不是靠加内存撑过去的，而是靠扫描更快、块大小可调。代价是每轮都要全量扫一遍 points——这也是为什么它适合「一次性聚类 + 周期重训」，而不是在线逐点更新。

## 可能的改进与后续工作

聚类对初始点的选择非常敏感。K-Means++ 是对标准 K-Means 的改进，它通过引入更聪明的初始化过程来应对这一问题：让初始质心尽量分散，降低初始位置不佳的可能性，从而更快收敛，也可能得到更好的聚类。我们把它留给读者作为改进练习。

K-Means 也难以处理类别型变量。这可以通过 one-hot 编码（在 SQL 中同样可行）以及为这类数据设计的专用算法（如 [KModes 聚类](https://www.analyticsvidhya.com/blog/2021/06/kmodes-clustering-algorithm-for-categorical-data/)）在一定程度上解决。针对特定领域、替代欧氏距离的自定义距离函数也很常见，应当可以用用户定义函数（UDF）实现。

最后，探索其他软聚类算法也可能有意思，例如适用于正态分布特征的高斯混合模型，或层次聚类中的凝聚聚类（Agglomerative clustering）。后一类方法还能克服 K-Means 的一个主要局限——必须事先指定 K。我们很乐意看到有人尝试用 ClickHouse SQL 实现它们！

---

## 总结

- **可行性与性能**：纯 SQL 实现 K-Means 在 170M 行上 3 分钟完成（60 核），对比 scikit-learn 在同一量级任务上慢 34 倍以上；优势来自不受内存约束的顺序扫描，而非更聪明的算法。
- **增量质心是关键**：用 `avgForEachState` 把质心计算推到写入时，查询侧只做 `avgForEachMerge`，实测比直接 `GROUP BY` 快 1700 倍以上；绝不能存平均值本身，平均值的平均是错的。
- **一张表存全部中间态**：`AggregatingMergeTree` 按 `(k, iteration, centroid)` 排序，多个 K、多次迭代共用一张 `centroids` 表，最终行数极少。
- **控制内存的三个旋钮**：插入块大小（`max_insert_block_size`）、插入线程数、以及 `INSERT INTO SELECT` 的读侧参数；块越大越快但越吃内存。
- **收敛与选 K**：用「移动点数 < 1000」代替「零移动」，每 5 次迭代检查一次；K 用 SSE 肘部法，NYC 数据上肘点不明显，5 是合理猜测。
- **容易踩的坑**：初始质心对结果影响极大（建议 K-Means++ 或多跑几次）、单次运行的 SSE 不能作为定论、类别特征必须先编码或换算法。

