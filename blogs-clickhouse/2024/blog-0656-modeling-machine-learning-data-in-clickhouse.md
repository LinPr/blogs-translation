# 在 OLAP 数据库里为机器学习数据建模

> 原文标题：Modeling Machine Learning Data in OLAP databases
> 原文链接：https://clickhouse.com/blog/modeling-machine-learning-data-in-clickhouse
> 发布日期：2024-08-08
> 原文作者：Dale McDiarmid

---

## 核心要点

- 把 ClickHouse 当作**离线特征存储**（offline store）用，核心是把特征的计算结果**落成表**，而不是每次训练时重算：一次 `INSERT INTO SELECT` 换来后续无数次迭代的快速读取。
- 建模流程拆成 5 个 ClickHouse 相关的步骤：探索 → 定特征与数据子集 → 建特征表 → 用 **`ASOF JOIN`** 按「等值键 + 最近时间戳」拼出模型表 → 用 `Row % 100` 切出训练/验证/测试集。
- 「特征子集表」是关键中间层：示例里把 1 亿行的 `web_events` 过滤成 4289 万行，`ReplacingMergeTree` 负责去重，查询时要配 `FINAL` 才能只数唯一行。
- 特征表有两种建法：**按特征建表**（便于 join、可用物化视图维护，但特征上千就表上千）与**按实体建表**（一张表装所有特征、可扩展，但当前不支持物化视图，需靠实验性的 Refreshable Materialized View）。
- 用增量物化视图维护聚合特征时，目标表要换成 **`AggregatingMergeTree` + `AggregateFunction`**，视图里用 `uniqExactState` 写、查询时用 `uniqExactMerge` 读——中间状态可合并，才能改算不同粒度。
- `ASOF JOIN` 是拼特征向量的关键算子：ClickHouse **24.7** 起为它加了 `full_sorting_merge` 算法，可利用表的排序顺序省掉排序阶段，同样的查询更快、更省内存。

## 导读

这篇文章讲一件很具体的事：把 ClickHouse 当作机器学习流水线的离线特征存储时，数据应该怎么建模。它不讨论模型本身，而是把「探索 → 定特征 → 建特征表 → 拼特征向量 → 切数据集」这五步逐一落到表结构、引擎和 SQL 上，并给出每一步的设计权衡。几个值得关注的结论是：中间落表比每次重算便宜得多；`ReplacingMergeTree` 做去重比 `GROUP BY` 省资源但要记得配 `FINAL`；聚合特征用 `AggregatingMergeTree` 保存中间态才能改算粒度；拼特征必须用 `ASOF JOIN` 而不是普通 join。全文围绕一个 1 亿行的公开 web analytics 数据集展开，所有数字和耗时都可以自行复现。

---

在这篇文章里，我们探索 MLOps 的世界，以及 OLAP 数据库中的数据如何被建模和转换，从而充当训练 ML 模型的高效特征存储。虽然这里分享的经验适用于一系列 OLAP 系统，但我们会以 ClickHouse 为例演示这些技术——原因无他，我们最熟悉它。

本文讨论的方法来自[现有的 ClickHouse 用户](https://clickhouse.com/blog/transforming-ad-tech-how-cognitiv-uses-clickhouse-to-build-better-machine-learning-models)，感谢他们分享这些技法；同时也参考了开箱即用的特征存储。

我们聚焦于把 ClickHouse 用作数据源、离线存储和转换引擎。这几部分是特征存储的基础，决定了能否高效且正确地把数据交付给模型训练。多数开箱即用的特征存储提供的是抽象层，而我们把层次剥开，讲述数据如何被高效建模，以构建并服务特征。如果你打算自建特征存储，或者只是好奇现有特征存储内部用了什么技术，请继续往下读。

## 为什么是 ClickHouse？

我们在[之前的博客](https://clickhouse.com/blog/powering-featurestores-with-clickhouse)里探讨过特征存储是什么，建议读者先熟悉这个概念再读本文。最简单的定义是：特征存储是一个集中式的仓库，用于存储和管理训练 ML 模型要用的数据，目标是提升协作与复用、缩短模型迭代时间。

作为一个实时数据仓库，ClickHouse 除了充当数据源，还能满足特征存储的两个主要组件。

![feature_store_clickhouse.png](https://cms.clickhouse-dev.com:1337/uploads/feature_store_clickhouse_baabeb2e00.png)

1. **转换引擎**：ClickHouse 用 SQL 声明数据转换，并由其分析与统计函数优化。它支持从 Parquet、Postgres、MySQL 等多种来源查询数据，并对 PB 级数据做聚合。物化视图可以在插入时完成数据转换。此外，ClickHouse 还能通过 chDB 在 Python 里转换大型 dataframe。
2. **离线存储**：ClickHouse 可以通过 `INSERT INTO SELECT` 持久化查询结果，并自动生成表结构。它支持高效的数据迭代与扩展，特征通常以带时间戳的表形式表示，用于 point-in-time 查询。ClickHouse 的稀疏索引与 `ASOF LEFT JOIN` 子句让过滤和特征选择变快，从而优化训练管道的准备过程。这些工作会并行化并分布到集群上执行，使离线存储能扩展到 PB 级，同时让特征存储本身保持轻量。

本文展示如何在 ClickHouse 中建模和管理数据，以承担这些角色。

## 高层步骤

把 ClickHouse 作为离线特征存储的基础时，我们把训练模型的步骤理解为以下几项：

1. **探索** —— 用 SQL 查询熟悉 ClickHouse 中的源数据。

2. **确定数据子集与特征** —— 确定可能的特征、它们各自对应的实体，以及产出这些特征所需的数据子集。我们把这一步得到的子集称为「特征子集」。

3. **创建特征** —— 写出生成特征所需的 SQL 查询。

4. **生成模型数据** —— 把各个特征恰当地组合成一组特征向量，通常通过按公共键与时间戳邻近性做 ASOF JOIN 实现。

5. **生成测试集与训练集** —— 把「特征子集」切分成测试集与训练集（可能还有验证集）。

6. **训练模型** —— 用训练数据训练模型，可能尝试不同算法。

7. **模型选择与调参** —— 在验证集上评估模型、挑出最好的模型，并微调超参数。

8. **模型评估** —— 在测试集上评估最终模型。若性能足够就停；否则回到第 2 步。

我们关注第 (1) 到第 (5) 步，因为它们是 ClickHouse 相关的部分。上述流程的一个关键特性是**高度迭代**。第 (3)、(4) 步大致可称为「特征工程」，通常比选模型和调超参数更费时间。因此，优化这个过程、确保尽可能高效地使用 ClickHouse，能带来可观的时间与成本节省。

下图把这五步在 ClickHouse 里对应的表与算子连成一条链路——每一段箭头都是一次 `INSERT INTO SELECT`，产物是下一段的输入：

{{< figure src="/images/posts/clickhouse/blog-0656-modeling-machine-learning-data-in-clickhouse/01-flow.svg" caption="离线特征存储的五步数据流：原始事件先收窄成特征子集表，再按需生成特征表，用 ASOF JOIN 拼成模型表，最后按固定比例切成训练与测试集。" >}}


下面我们逐项展开，并提出一种能充分利用 ClickHouse 特性的灵活方案，让用户可以高效迭代。

## 数据集与示例

我们的示例使用下面这个 web analytics 数据集，说明见[此处](https://clickhouse.com/docs/en/getting-started/example-datasets/metrica)。该数据集包含 1 亿行，每一行事件代表对某个特定 URL 的一次请求。在 ClickHouse 中对 web analytics 数据训练机器学习模型，是我们从用户身上常见的用例（[1](https://clickhouse.com/blog/transforming-ad-tech-how-cognitiv-uses-clickhouse-to-build-better-machine-learning-models)、[2](https://clickhouse.com/blog/adgreetz-processes-millions-of-daily-ad-impressions)）。

由于表很大，下面只截取我们会用到的列。完整 schema 见[这里](https://pastila.nl/?00acf5da/2295705307eb4090c33cb5f0f5b8d472#kSJRFJM6RcULiQUo90npfA==)。

```sql
CREATE TABLE default.web_events
(
   `EventTime` DateTime,
   `UserID` UInt64,
   `URL` String,
   `UserAgent` UInt8,
   `RefererCategoryID` UInt16,
   `URLCategoryID` UInt16,
   `FetchTiming` UInt32,
   `ClientIP` UInt32,
   `IsNotBounce` UInt8,
   -- many more columns...
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(EventDate)
ORDER BY (CounterID, EventDate, intHash32(UserID))
```

为了演示建模步骤，假设我们想用这个数据集建一个模型，预测一次请求到达时用户是否会跳出（bounce）。对应到上面的源数据，这由 `IsNotBounce` 列表示。它就是我们要预测的目标类或标签。

> 我们不会真的训练这个模型、也不会给出 Python 代码，而是聚焦数据建模过程。因此我们的特征选择仅作示教用途。

## 第 1 步 —— 探索

探索和理解源数据，要求用户熟悉 ClickHouse SQL。我们建议在这一步熟悉 ClickHouse 丰富的[分析函数](https://clickhouse.com/docs/en/sql-reference/functions)。熟悉数据之后，就可以开始为模型识别特征，以及产出这些特征所需的数据子集。

## 第 2 步 —— 特征与子集

要预测一次访问是否会跳出，模型需要一个训练集，其中每个数据点包含恰当的特征、组成一个特征向量。通常这些特征基于数据的一个子集。

我们在其他博客里探讨过特征与特征向量的概念，以及它们如何粗略对应到**结果集**的一列和一行。重要的是，它们在训练时与请求时都必须可用。

![features.png](https://cms.clickhouse-dev.com:1337/uploads/features_7d40dbf1cd.png)

> 注意我们上面强调的是「结果集」。特征向量很少只是表里若干列中某一行；往往需要发出一条复杂查询，通过聚合或转换算出这个特征。

### 识别特征

在识别特征之前，我们应该了解两个会影响建模过程的关键性质：

* **与实体的关联** —— 特征通常与某个 `entity`（实体）关联，或者说「以之为键」。对我们的问题来说，用于预测的特征可能是用户维度与域名维度的混合。用户维度的特征是请求级的，例如用户年龄、客户端 IP、user agent。域名维度的特征与访问的页面关联，例如 `number of visits per year`（每年访问次数）。

    把特征关联到某个实体实例，要求实体有键或标识符。在我们的例子里，需要用户的标识符和一个域名值，它们分别来自 `UserID` 与 `URL` 列。域名可以用 ClickHouse 的 `domain(URL)` 函数从 URL 中提取。

* **动态且复杂** —— 某些特征相对静态，例如用户年龄；另一些则会随时间变化，例如客户端 IP。这种情况下，我们需要取得该特征在某个特定时间戳时的取值。这对于构造 point-in-time 正确的训练集至关重要。

    有些特征可能很简单，例如设备是否移动端或客户端 IP；另一些更复杂的特征需要随时间变化的聚合统计量——而这正是 ClickHouse 的强项！

### 示例特征

例如，假设我们认为下面这些特征对预测一次网站访问是否会跳出有用。所有特征都带时间戳，因为它们是动态的、会随时间变化。

* **这次访问的 user-agent** —— 关联用户实体，取自 `UserAgent` 列。
* **引荐来源类别** —— （例如搜索引擎、社交媒体、直接访问）。用户特征，可从 `RefererCategoryID` 列获得。
* **每小时访问的域名数** —— 在用户发出该请求的时刻。需要 `GROUP BY` 计算，属用户特征。
* **每小时访问该域名的唯一 IP 数** —— 域名特征，需要 `GROUP BY`。
* **页面类别** —— 用户特征，可从 `URLCategoryID` 列获得。
* **每小时该域名的平均请求时间** —— 需要从 `FetchTiming` 列 `GROUP BY` 计算。

> 这些特征未必理想，仅用于示教。把其中许多特征挂到用户实体上有些过于简化；例如有些特征更应关联到请求或会话实体。

### 特征子集

一旦对要用的特征有了想法，就可以确定构建它们所需的数据子集。这一步是可选的，因为有时用户希望用全量数据，或者数据不够大、不够复杂，不值得做这一步。

当我们采用这一步时，常见做法是为模型数据建表——我们称之为「特征子集」。它包含：

* 每个特征向量对应的实体值。
* 事件的时间戳（如果有）。
* 类标签。
* 产出计划特征所需的列。用户可能还会加上自己认为后续迭代会用到的其他列。

这种做法有几项好处：

* 允许数据按未来访问方式排序与优化。通常模型数据的读取与过滤方式跟源数据不同。这些表在产出最终训练集时，生成特征也比源数据更快。
* 模型可能需要一份子集或转换后的数据集。识别、过滤并转换这个子集可能是一条昂贵的查询。把数据插入中间模型表后，这条查询只需执行一次；后续生成特征和训练模型时，就能高效地从这张表取数。

    我们还可以用这一步做去重。原始数据可能没有重复，但如果我们只为特征抽取部分列，结果子集就可能出现重复。

假设为我们的模型建一张中间表 `predict_bounce_subset`。这张表需要 `EventTime`、标签 `IsNotBounce`，以及实体键 `Domain` 和 `UserID`。此外还包含简单特征列 `UserAgent`、`RefererCategoryID`、`URLCategoryID`，以及产出聚合特征所需的 `FetchTiming` 与 `ClientIP`。

```sql
CREATE TABLE predict_bounce_subset
(
  EventTime DateTime64,
  UserID UInt64,
  Domain String,
  UserAgent UInt8,
  RefererCategoryID UInt16,
  URLCategoryID UInt16,
  FetchTiming UInt32,
  ClientIP UInt32,
  IsNotBounce UInt8
)
ENGINE = ReplacingMergeTree
ORDER BY (EventTime, Domain, UserID, UserAgent, RefererCategoryID, URLCategoryID, FetchTiming, ClientIP, IsNotBounce)
PRIMARY KEY (EventTime, Domain, UserID)
```

我们用 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 作为表引擎。该引擎会对排序键列取值相同的行去重，去重是在后台 merge tree 时异步完成的，不过我们可以用 [`FINAL` 修饰符](https://clickhouse.com/docs/en/sql-reference/statements/select/from#final-modifier)确保查询时不出现重复。在这个场景下，这种做法比替代方案——在插入时用 `GROUP BY` 对要去重的列聚合——更节省资源。上面我们假设所有列都应参与唯一行判定。也可能出现 `EventTime`、`UserID`、`Domain` 相同的事件，例如访问某个域名时发出多次请求、`FetchTiming` 不同。

关于 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree) 的更多细节可以看这里。

> 作为一项优化，我们只用 `PRIMARY KEY` 子句把一部分排序键加载进主键（常驻内存）。默认情况下 `ORDER BY` 中的所有列都会加载。本例中我们很可能只会按 `EventTime`、`Domain`、`UserID` 查询。

假设我们只想用非机器人（以 `Robotness=0` 标识）的事件来训练跳出预测模型，同时要求 `Domain` 与 `UserID` 有值。

我们可以用 `INSERT INTO SELECT` 填充 `predict_bounce_subset`：从 `web_events` 读取行并施加过滤，把数据量降到 4200 万行。

```sql
INSERT INTO predict_bounce_subset SELECT
	EventTime,
	UserID,
	domain(URL) AS Domain,
	UserAgent,
	RefererCategoryID,
	URLCategoryID,
	FetchTiming,
	ClientIP,
	IsNotBounce
FROM web_events
WHERE Robotness = 0 AND Domain != '' AND UserID != 0

0 rows in set. Elapsed: 7.886 sec. Processed 99.98 million rows, 12.62 GB (12.68 million rows/s., 1.60 GB/s.)

SELECT formatReadableQuantity(count()) AS count
FROM predict_bounce_subset FINAL

┌─count─────────┐
│ 42.89 million │
└───────────────┘

1 row in set. Elapsed: 0.003 sec.
```

> 注意上面用了 `FINAL` 子句，以确保只统计唯一行。

### 更新特征子集

有些数据子集是静态的，有些则会随源表新事件到达而变化。因此在实践中，用户往往需要让子集保持最新。虽然可以用定时查询重建表（例如借助 dbt）来做到，但 ClickHouse 的（增量）物化视图也能维护这些表。

物化视图让用户可以把计算成本从查询时转移到插入时。ClickHouse 的物化视图本质上就是一个触发器：当数据块插入某张表（例如 `web_events`）时，运行一条查询；查询结果被插入第二张「目标」表——在我们的场景里就是子集表。如果再插入更多行，结果会再次送到目标表。这个合并后的结果，等价于对全部原始数据跑过一遍查询。

![feature_store_mv.png](https://cms.clickhouse-dev.com:1337/uploads/feature_store_mv_7b51b97cf9.png)

下面是一个维护 `predict_bounce_subset` 的物化视图：

```sql
CREATE MATERIALIZED VIEW predict_bounce_subset_mv TO predict_bounce_subset AS
SELECT
   EventTime,
   UserID,
   domain(URL) AS Domain,
   UserAgent,
   RefererCategoryID,
   URLCategoryID,
   FetchTiming,
   ClientIP,
   IsNotBounce
FROM web_events
WHERE Robotness = 0 AND Domain != '' AND UserID != 0
```

这是个简单示例，建议用户到[这里](https://clickhouse.com/docs/en/materialized-view)进一步了解物化视图的能力。后续步骤我们假设使用模型表 `predict_bounce_subset`。

## 第 3 步 —— 创建特征

为了模型训练，我们需要把计划好的特征组装成一组带标签 `IsNotBounce` 的特征向量，即：

![feature.png](https://cms.clickhouse-dev.com:1337/uploads/feature_9c3c5fe592.png)

注意我们是从多个实体的特征组装出特征向量。很多情况下，我们要找的是另一个实体在时间上最近的一个特征值。

一位熟悉 ClickHouse 的有经验 SQL 开发者大概能写出产出上述特征向量的查询。虽然可行，但这条查询必然是复杂且计算昂贵的——尤其在数十亿行的更大数据集上。

此外如前所述，我们的特征向量是动态的，在不同训练迭代中可能由任意数量的不同特征组合而成。而且理想情况下，不同的工程师和数据科学家应当使用同一个特征定义，并且尽可能写出最优的查询。

考虑到这些需求，把特征物化成表是合理的：用 `INSERT INTO SELECT` 把查询结果写入表。这实际上意味着特征生成只做一次，结果写入一张表，迭代时可以高效读取和复用。这也让我们可以把特征查询一次性、以最优方式声明出来，并把结果分享给其他工程师和科学家。

> 目前我们略过用户可能希望如何声明、版本控制与共享特征定义的问题。SQL 毕竟是代码。这个问题有多种解法，各自解决不同的挑战——参见「自建还是采用」。

### 特征表

特征表存放某个特征与某个实体关联的实例，可选地带时间戳。我们看到用户用过两种表的建模方式——**按特征**建表或**按实体**建表。两种方式各有优劣，下面分别探讨。两者都能让特征被复用，并且都能保证数据压缩良好。

> 你不需要为每个特征都建一张特征表。有些特征如果本身就是某一列的取值，可以直接从模型表消费。

### 特征表（按特征）

按特征建表时，表名就表示特征本身。这种做法的主要好处是可能简化后续的 join。此外，它意味着用户可以用物化视图在源数据变化时维护这些表——参见「更新」。

缺点是可扩展性不如「按实体」。有数千个特征的用户就会有数千张表。虽然或许还能管理，但为每张表都建物化视图维护是不现实的。

举例来说，考虑存放域名特征「每个域名的唯一 IP 数」的那张表。

```sql
CREATE TABLE number_unique_ips_per_hour
(
  Domain String,
  EventTime DateTime64,
  Value Int64
)
ENGINE = MergeTree
ORDER BY (Domain, EventTime)
```

我们选择这个 `ORDER BY` 键，是为了同时优化[压缩与后续读取](https://clickhouse.com/docs/en/data-modeling/schema-design#choosing-an-ordering-key)。可以用一条带聚合的简单 `INSERT INTO SELECT` 填充特征表。

```sql
INSERT INTO number_unique_ips_per_hour SELECT
   Domain,
   toStartOfHour(EventTime) AS EventTime,
   uniqExact(ClientIP) AS Value
FROM predict_bounce_subset FINAL
GROUP BY
   Domain,
   EventTime

0 rows in set. Elapsed: 0.777 sec. Processed 43.80 million rows, 1.49 GB (56.39 million rows/s., 1.92 GB/s.)

SELECT count()
FROM number_unique_ips_per_hour

┌─count()─┐
│  613382 │
└─────────┘
```

我们用 `Domain` 和 `Value` 作为实体与特征值的列名，这样后续查询会简单一点。用户也可能希望为所有特征用一套通用的表结构，用 `Entity` 和 `Value` 两列。

```sql
CREATE TABLE <feature_name>
(
  Entity Variant(UInt64, Int64, String),
  EventTime DateTime64,
  Value Variant(UInt64, Int64, Float64)
)
ENGINE = MergeTree
ORDER BY (Entity, EventTime)
```

这需要用 `Variant` 类型。该类型允许一列支持其他数据类型的联合，例如 `Variant(String, Float64, Int64)` 表示这一类型的每一行取值可能是 `String`、`Float64`、`Int64`，或者都不是（NULL）。

该特性目前是实验性的，对上文方式可选，但对下面要讲的「按实体」方式是必需的。

### 特征表（按实体）

按实体的做法是：所有关联到同一实体的特征共用一张表。这种情况下，我们用一列（下面的 `FeatureId`）来表示特征名。

这种做法的优势是可扩展性：一张表就能轻松容纳数千个特征。

主要缺点是当前这种方式不支持物化视图。

注意下面示例中的域名特征被迫使用了新的 `Variant` 类型。虽然这张表支持 `UInt64`、`Int64`、`Float64` 三类特征值，但理论上还能支持更多。

```sql
-- domain Features
SET allow_experimental_variant_type=1
CREATE TABLE domain_features
(
  Domain String,
  FeatureId String,
  EventTime DateTime,
  Value Variant(UInt64, Int64, Float64)
)
ENGINE = MergeTree
ORDER BY (FeatureId, Domain, EventTime)
```

这张表的 `ORDER BY` 针对「按特定 `FeatureId` 和 `Domain` 过滤」做了优化——这正是后面典型的访问模式。

要把「每个域名的唯一 IP 数」这个特征写进这张表，需要一条与之前类似的查询：

```sql
INSERT INTO domain_features SELECT
   Domain,
   'number_unique_ips_per_hour' AS FeatureId,
   toStartOfHour(EventTime) AS EventTime,
   uniqExact(ClientIP) AS Value
FROM predict_bounce_subset FINAL
GROUP BY
   Domain,
   EventTime

0 rows in set. Elapsed: 0.573 sec. Processed 43.80 million rows, 1.49 GB (76.40 million rows/s., 2.60 GB/s.)

SELECT count()
FROM domain_features

┌─count()─┐
│  613382 │
└─────────┘
```

> 刚接触 ClickHouse 的用户可能会问：「按特征」方式取特征是否比「按实体」方式更快？由于排序键与 ClickHouse 稀疏索引的作用，这里不应有差别。

### 更新特征表

有些特征是静态的，但我们常常希望它们在源数据或子集变化时更新。如前文「更新子集」所述，可以用物化视图实现。

对特征表而言，物化视图通常更复杂，因为结果往往是聚合结果，而不只是简单的转换与过滤。因此，物化视图执行的查询会产出**部分聚合状态**。这些部分聚合状态代表聚合的中间态，目标特征表可以把它们合并起来。这要求特征表使用 [AggregatingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/aggregatingmergetree)，并搭配恰当的 `AggregateFunction` 类型。

下面给出「按特征」表 `number_unique_ips_per_hour` 的示例。

```sql
CREATE TABLE number_unique_ips_per_hour
(
  Entity String,
  EventTime DateTime64,
  -- the AggregateFunction merges states produced by the view
  Value AggregateFunction(uniqExact, UInt32)
)
ENGINE = AggregatingMergeTree
ORDER BY (Entity, EventTime)

CREATE MATERIALIZED VIEW number_unique_ips_per_hour_mv TO number_unique_ips_per_hour AS
SELECT
   domain(URL) AS Entity,
   toStartOfHour(EventTime) AS EventTime,
   -- our view uses the -State suffix to generate intermediate states
   uniqExactState(ClientIP) AS Value
FROM predict_bounce_subset
GROUP BY
   Entity,
   EventTime
```

随着新行插入 `predict_bounce_subset`，我们的 `number_unique_ips_per_hour` 特征表会被更新。

查询 `number_unique_ips_per_hour` 时，我们必须使用 `FINAL` 子句或 `GROUP BY Entity, EventTime`，确保聚合状态被合并，同时搭配聚合函数的 [`-Merge`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/combinators#-merge) 变体（本例是 `uniqExact`）。如下所示，这会改变用来取实体的查询——细节见[此处](https://clickhouse.com/docs/en/materialized-view#a-more-complex-example)。

```sql
-- Select entities for a single domain
SELECT
   EventTime,
   Entity,
   uniqExactMerge(Value) AS Value
FROM number_unique_ips_per_hour
WHERE Entity = 'smeshariki.ru'
GROUP BY
   Entity,
   EventTime
ORDER BY EventTime DESC LIMIT 5

┌───────────────EventTime─┬─Entity────────┬─Value─┐
│ 2013-07-31 23:00:00.000 │ smeshariki.ru │  3810 │
│ 2013-07-31 22:00:00.000 │ smeshariki.ru │  3895 │
│ 2013-07-31 21:00:00.000 │ smeshariki.ru │  4053 │
│ 2013-07-31 20:00:00.000 │ smeshariki.ru │  3893 │
│ 2013-07-31 19:00:00.000 │ smeshariki.ru │  3926 │
└─────────────────────────┴───────────────┴───────┘

5 rows in set. Elapsed: 0.491 sec. Processed 8.19 thousand rows, 1.28 MB (16.67 thousand rows/s., 2.61 MB/s.)
Peak memory usage: 235.93 MiB.
```

虽然稍复杂一些，但中间聚合状态让我们能用上面这张表为不同时间生成特征。例如，我们可以用[这条查询](https://pastila.nl/?021fe212/fe019875509a4475994130627bae9798#rIizu/2ZAJI1h66cUUX/bQ==)从上表算出「每个域名每天的唯一 IP 数」——这是原始特征表做不到的。

用户可能会注意到，我们的子集表 `predict_bounce_subset` 本身已经由一个物化视图更新，而它又挂着物化视图。如下图所示，这意味着我们的物化视图实际上是「链式」的。关于链式物化视图的更多例子见[此处](https://clickhouse.com/blog/chaining-materialized-views)。

![chained_mvs.png](https://cms.clickhouse-dev.com:1337/uploads/chained_mvs_4878676d59.png)

### 更新按实体的特征表

上述「按特征」的建模方式意味着每个特征表一个物化视图（一个物化视图只能把结果送到一张表）。在更大的用例里，这会成为扩展性上的约束——物化视图会带来插入时的额外开销，我们不建议在单张表上挂超过 10 个。

「按实体」的特征表模型减少了特征表数量。若要为不同特征封装多条查询，就需要把 `Variant` 类型与 `AggregateFunction` 类型一起用。这目前还不支持。

作为替代，用户可以使用 Refreshable Materialized View（可刷新物化视图，目前是实验性的）。与 ClickHouse 的增量物化视图不同，这类视图会周期性地在整个数据集上执行视图查询，把结果存进一张目标表，并**原子替换**目标表内容。

![refreshable_views.png](https://cms.clickhouse-dev.com:1337/uploads/refreshable_views_1640f82594.png)

用户可以利用这个能力按计划定期更新特征表。下面给出一个例子，其中「每个域名的唯一 IP 数」每 10 分钟更新一次。

```sql
--enable experimental feature
SET allow_experimental_refreshable_materialized_view = 1

CREATE MATERIALIZED VIEW domain_features_mv REFRESH EVERY 10 MINUTES TO domain_features AS
SELECT
   Domain,
   'number_unique_ips_per_hour' AS FeatureId,
   toStartOfHour(EventTime) AS EventTime,
   uniqExact(ClientIP) AS Value
FROM predict_bounce_subset
GROUP BY
   Domain,
   EventTime
```

关于 Refreshable Materialized View 的更多细节见[此处](https://clickhouse.com/docs/en/materialized-view/refreshable-materialized-view)。

## 第 4 步 —— 生成模型数据

特征建好之后，我们就能把它们组合成模型数据——这将构成训练集、验证集与测试集的基础。

这张表里的行将构成模型的基础，每一行对应一个特征向量。要生成它，我们需要 join 各个特征。其中一些来自特征表，另一些直接来自我们的「特征子集」表，即上面的 `predict_bounce_subset`。

由于特征子集表包含了带标签、时间戳和实体键的事件，让它作为 join 的基表（左表）是合理的。它很可能也是最大的表，因此作为 [join 左表的合理选择](https://clickhouse.com/docs/en/guides/joining-tables#optimizing-join-performance)。

特征将按两个条件 join 到这张表上：

* 每个特征到特征子集表（`predict_bounce_subset`）该行的**最近时间戳**（`EventTime`）。
* 特征表对应的实体列，例如 `UserID` 或 `Domain`。

**要基于这种等值 join 加最近时间戳来 join，必须使用 `ASOF JOIN`。**

我们会用 `INSERT INTO` 把 join 结果送到一张表，称之为「模型表」。它将用于产出后续的训练集、验证集和测试集。

在展开 join 之前，先声明「模型表」`predict_bounce`。

```sql
CREATE TABLE predict_bounce_model (
   Row UInt64,
   EventTime DateTime64,
   UserID UInt64,
   Domain String,
   UserAgent UInt8,
   RefererCategoryID UInt16,
   URLCategoryID UInt16,
   DomainsVisitedPerHour UInt32 COMMENT 'Number of domains visited in last hour by the user',
   UniqueIPsPerHour UInt32 COMMENT 'Number of unique ips visiting the domain per hour',
   AverageRequestTime Float32 COMMENT 'Average request time for the domain per hour',
   IsNotBounce UInt8,
) ENGINE = MergeTree
ORDER BY (Row, EventTime)
```

这里的 `Row` 列将包含数据集中每一行的唯一值。我们把它放进 `ORDER BY`，后面会利用它高效地产出训练集与测试集。

### 连接与对齐特征

要基于实体键和时间戳连接并对齐特征，可以用 ASOF。join 怎么写取决于若干因素，尤其是用「按特征」还是「按实体」的特征表。

假设我们用的是「按特征」表，手上有：

* `number_unique_ips_per_hour` —— 包含**每个域名**每小时的唯一 IP 数。即上面的例子。
* `domains_visited_per_hour` —— **每个用户**在过去一小时内访问的域名数。用[这里的查询](https://pastila.nl/?02af4d88/82927122387952892b23b7e8e90738bd#tsngZtbhHCxFhr5mVuB07w==)生成。
* `average_request_time` —— **每个域名**每小时的平均请求时间。用[这里的查询](https://pastila.nl/?07708678/211b6c5f5d81b9818496b91efaaa78f7#SX1/LZuj+7fsAYPSsvu4qQ==)生成。

这里的 JOIN 相当直接：

```sql
INSERT INTO predict_bounce_model SELECT
   rand() AS Row,
   mt.EventTime AS EventTime,
   mt.UserID AS UserID,
   mt.Domain AS Domain,
   mt.UserAgent,
   mt.RefererCategoryID,
   mt.URLCategoryID,
   dv.Value AS DomainsVisitedPerHour,
   uips.Value AS UniqueIPsPerHour,
   art.Value AS AverageRequestTime,
   mt.IsNotBounce
FROM predict_bounce_subset AS mt FINAL
ASOF JOIN domains_visited_per_hour AS dv ON (mt.UserID = dv.UserID) AND (mt.EventTime >= dv.EventTime)
ASOF JOIN number_unique_ips_per_hour AS uips ON (mt.Domain = uips.Domain) AND (mt.EventTime >= uips.EventTime)
ASOF JOIN average_request_time AS art ON (mt.Domain = art.Domain) AND (mt.EventTime >= art.EventTime)

0 rows in set. Elapsed: 13.440 sec. Processed 89.38 million rows, 3.10 GB (6.65 million rows/s., 230.36 MB/s.)
Peak memory usage: 2.94 GiB.

SELECT * FROM predict_bounce_model LIMIT 1 FORMAT Vertical

Row 1:
──────
Row:               	57
EventTime:         	2013-07-10 06:11:39.000
UserID:            	1993141920794806602
Domain:            	smeshariki.ru
UserAgent:         	7
RefererCategoryID: 	16000
URLCategoryID:     	9911
DomainsVisitedPerHour: 1
UniqueIPsPerHour:  	16479
AverageRequestTime:	182.69382
IsNotBounce:       	0
```

如果用「按实体」的特征表，join 会类似但稍复杂（也更贵）。假设我们有特征表 `domain_features` 与 `user_features`，用[这些查询](https://pastila.nl/?00226ff6/666bf2f425b877ae8cdf08bf2dfa3ee5#0q0sxENDDPzchVE7DZZJRA==)填充。

```sql
INSERT INTO predict_bounce_model SELECT
   rand() AS Row,
   mt.EventTime AS EventTime,
   mt.UserID AS UserID,
   mt.Domain AS Domain,
   mt.UserAgent,
   mt.RefererCategoryID,
   mt.URLCategoryID,
   DomainsVisitedPerHour,
   UniqueIPsPerHour,
   AverageRequestTime,
   mt.IsNotBounce
FROM predict_bounce_subset AS mt FINAL
ASOF LEFT JOIN (
   SELECT Domain, EventTime, Value.UInt64 AS UniqueIPsPerHour
   FROM domain_features
   WHERE FeatureId = 'number_unique_ips_per_hour'
) AS df ON (mt.Domain = df.Domain) AND (mt.EventTime >= df.EventTime)
ASOF LEFT JOIN (
   SELECT Domain, EventTime, Value.Float64 AS AverageRequestTime
   FROM domain_features
   WHERE FeatureId = 'average_request_time'
) AS art ON (mt.Domain = art.Domain) AND (mt.EventTime >= art.EventTime)
ASOF LEFT JOIN (
   SELECT UserID, EventTime, Value.UInt64 AS DomainsVisitedPerHour
   FROM user_features
   WHERE FeatureId = 'domains_visited_per_hour'
) AS dv ON (mt.UserID = dv.UserID) AND (mt.EventTime >= dv.EventTime)

0 rows in set. Elapsed: 12.528 sec. Processed 58.65 million rows, 3.08 GB (4.68 million rows/s., 245.66 MB/s.)
Peak memory usage: 3.16 GiB.
```

> 上面的 join 使用哈希 join。24.7 为 `ASOF JOIN` 增加了对 `full_sorting_merge` 算法的支持。该算法能利用被 join 表的排序顺序，从而省掉 join 前的排序阶段。被 join 的表可以先按彼此的 join 键互相过滤，再做排序合并，以最小化处理的数据量。这能让上述查询在保持同样快的同时消耗更少资源。

## 第 5 步 —— 生成测试集与训练集

模型数据生成之后，我们就可以按需产出训练集、验证集和测试集。每一份都占不同的比例，例如 80/10/10。跨多次查询执行，这些结果必须保持一致——不能让测试数据渗进训练集，反之亦然。此外，结果集需要稳定——有些算法会受数据交付顺序影响，从而给出不同结果。

要在保证结果一致与稳定的同时让查询快速返回，我们可以利用 `Row` 和 `EventTime` 两列。

假设我们想按 `EventTime` 顺序取得 80% 的数据用于训练。这可以用一条对 `Row` 列做 `mod 100` 的简单查询从 `predict_bounce_model` 得到：

```sql
SELECT * EXCEPT Row
FROM predict_bounce_model
WHERE (Row % 100) < 80
ORDER BY EventTime, Row ASC
```

我们可以用几条简单查询确认这些行确实返回稳定结果：

```sql
SELECT
   groupBitXor(sub) AS hash,
   count() AS count
FROM
(
   SELECT sipHash64(concat(*)) AS sub
   FROM predict_bounce_model
   WHERE (Row % 100) < 80
   ORDER BY
       EventTime ASC,
       Row ASC
)

┌─────────────────hash─┬────count─┐
│ 14452214628073740040 │ 34315802 │
└──────────────────────┴──────────┘

1 row in set. Elapsed: 8.346 sec. Processed 42.89 million rows, 2.74 GB (5.14 million rows/s., 328.29 MB/s.)
Peak memory usage: 10.29 GiB.

--repeat query, omitted for brevity

┌─────────────────hash─┬────count─┐
│ 14452214628073740040 │ 34315802 │
└──────────────────────┴──────────┘
```

类似地，训练集与验证集各占 10%，可以用下面的查询取得：

```sql
-- validation
SELECT * EXCEPT Row
FROM predict_bounce_model
WHERE (Row % 100) BETWEEN 80 AND 89
ORDER BY EventTime, Row ASC
-- test
SELECT * EXCEPT Row
FROM predict_bounce_model
WHERE (Row % 100) BETWEEN 90 AND 100
ORDER BY EventTime, Row ASC
```

用户实际采用的方式可能取决于他们想怎么切训练集与测试集。对我们的模型来说，用某个固定时间点之前的全部数据做训练、之后的全部行做测试可能更好。上面我们的训练与测试样本都包含全时段的数据，这可能导致两个集合之间信息泄漏，例如同一次页面访问产生的事件。作为示例我们忽略了这一点。我们建议根据你打算如何使用行来调整模型表的排序键——排序键的选型建议见[此处](https://clickhouse.com/docs/en/data-modeling/schema-design#choosing-an-ordering-key)。

> 💡 **译注**：`Row % 100` 这个看似随意的技巧，解决的是「切分必须可重复」这个硬约束。如果用 `rand()` 或 `LIMIT` 随机采样，每次查询拿到的行都不一样，训练集和测试集就会互相污染，模型评估指标直接失真；而用一个**写入时就固定下来**的哈希/取模列做条件，等于给每行打了一个永久的「身份标签」，任何时候重跑查询都能拿到同一批行，而且条件本身可以利用 `ORDER BY (Row, EventTime)` 做索引过滤，不必全表扫描。代价是 `Row` 必须在生成模型表时一次性算好（示例里用了 `rand()`），一旦重算整张表，切分结果就变了。

## 自建还是采用

上述过程涉及多条查询和复杂流程。用 ClickHouse 构建离线特征存储时，用户通常会选以下一种路线：

1. **自建特征存储**：最先进也最复杂的方式，允许用户针对自己的数据优化流程与 schema。通常被那些特征存储对业务至关重要、数据量很大的公司采用，例如广告技术领域。

2. **Dbt + Airflow**：Dbt 在管理数据转换、处理复杂查询与数据建模方面很流行。与 Airflow 这个强大的工作流编排工具结合后，用户可以自动化并调度上述流程。这种做法提供模块化、可维护的工作流，在定制方案与现成工具之间取得平衡，既能处理大数据量与复杂查询，又不必完全自建特征存储，也不必接受既有方案强加的工作流。

3. **采用支持 ClickHouse 的特征存储**：Featureform 这类特征存储集成 ClickHouse 来做数据存储、转换和离线特征服务。这些存储管理流程、给特征做版本、执行治理与合规规则，降低数据科学家在数据工程上的复杂度。是否采用取决于这些抽象与工作流跟用例的契合度。

![featureform.png](https://cms.clickhouse-dev.com:1337/uploads/featureform_cf5b1cb84f.png)
_图片来源：Featureform Feature Store_

## 推理时的 ClickHouse

本文讨论的是把 ClickHouse 当作离线存储，用于生成模型训练所需的特征。模型训练好之后可以部署做预测，这时需要实时数据，例如用户 ID 和域名。像「过去一小时访问的域名数」这类预计算特征对预测是必需的，但在推理时现算代价太高。这些特征需要按最新的数据版本提供，实时预测尤其如此。

作为实时分析数据库，ClickHouse 凭借其 log-structured merge tree，能处理高并发、低延迟的查询和高写入负载，这让它适合在在线存储中服务特征。离线存储里的特征可以用现有能力物化到同一个 ClickHouse 集群或另一个实例的新表中。这个过程的更多细节将在后续文章中展开。

## 结语

本文概述了把 ClickHouse 用作离线特征存储与转换引擎时常见的数据建模方式。这些方式并不穷尽，但提供了一个起点，也与 Featureform 这类集成 ClickHouse 的特征存储所用技术一致。我们欢迎贡献和改进思路。如果你正在用 ClickHouse 做特征存储，请告诉我们！

了解如何在 ClickHouse 中为机器学习数据建模，以加速你的管道，并在可能数十亿行的规模上快速构建特征。

---

## 总结

- **核心思想是「一次算、多次读」**：把特征子集、特征、模型数据每一步都落成物理表，用 `INSERT INTO SELECT` 固化结果。这样特征工程这条最耗时的环节只跑一次，后续调模型、调超参、换算法都能直接读表，是最直接的降本方式。
- **特征子集表是可选但高性价比的中间层**：示例把 1 亿行过滤成 4289 万行。它既缩小了后续所有步骤的扫描量，又把「过滤 + 去重」这条昂贵查询变成一次性开销。用 `ReplacingMergeTree` 去重比插入时 `GROUP BY` 省资源，但查询必须配 `FINAL` 或 `GROUP BY` 才能看到唯一行。
- **两种特征表建模各有硬约束**：按特征建表便于 join、可用增量物化视图维护，但特征多则表多，且单表上的物化视图不建议超过 10 个；按实体建表可扩展但当前不支持物化视图，只能用实验性的 Refreshable Materialized View 定期整表重算并原子替换。
- **聚合特征要保存中间态**：目标表用 `AggregatingMergeTree` + `AggregateFunction`，写入用 `-State` 组合器、读取用 `-Merge` 组合器。好处是中间状态可合并，所以能从上表改算「每天」这种不同粒度；代价是查询写法变复杂，且必须 `FINAL` 或显式 `GROUP BY`。
- **拼特征向量只能用 `ASOF JOIN`**：条件是「实体键等值 + 最近时间戳」，普通 join 表达不了。ClickHouse 24.7 的 `full_sorting_merge` 算法可利用输入表排序顺序省掉排序阶段，同样查询更快更省内存。
- **切分必须可复现**：用写入时固定的 `Row` 列做 `mod 100` 条件，而不是运行时随机或 `LIMIT`。同时要警惕全时段随机切分带来的信息泄漏——更稳妥的做法是按时间点前后切分。
