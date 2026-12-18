# ClickHouse 25.11 发布：ACME 自动证书、小 GROUP BY 并行合并、投影当二级索引

> 原文标题：ClickHouse Release 25.11
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-11
> 发布日期：2025-12-04
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 25.11 包含 **24** 个新功能 🦃、**27** 项性能优化 ⌚、**97** 个 bug 修复 🍄。
- 新增 **ACME（Let's Encrypt）集成**：ClickHouse 可自动申请并续期 TLS 证书，证书通过 ClickHouse Keeper 在集群内共享，支持 Let's Encrypt、ZeroSSL 等 CA。
- 8 位 / 16 位整数键的 `GROUP BY`（`FixedHashMap`）**合并阶段改为并行**：UK 房价数据集上 `uniqExact` 查询从 **0.143 s** 降到 **0.089 s**，约 **40%** 提速，峰值内存从 152 MB 降到 112 MB。
- 基于 `_part_offset` 的轻量投影支持 **granule 级裁剪**，不再只能整 part 跳过：同时按日期和城镇过滤的查询从 **0.077 s** 降到 **0.010 s**（**90%** 提速），只读约 **1.6 万行**而非全表 **3000 万行**。
- `DISTINCT` 也能自动改走投影：`SELECT DISTINCT town` 从 **0.062 s** 降到 **0.003 s**（约 **96%** 提速），读取行数从 3070 万降到 9760。
- 新增 `argAndMax` / `argAndMin` 聚合函数、**分数 `LIMIT` / `OFFSET`**（`LIMIT 0.1` 表示前 10%），以及 `EXECUTE AS <user>` 用户代执行。

## 导读

25.11 的两条主线是「继续抠查询性能」和「补齐运维能力」。性能侧三处改动——小整数键的 `GROUP BY` 合并并行化、`_part_offset` 投影升级到 granule 级裁剪、`DISTINCT` 纳入「自动选最便宜数据源」——都在公开数据集上给出了可复现的加速比。运维侧 ACME 让证书签发续期自动化，`EXECUTE AS` 补上了应用层代用户执行 SQL 的能力。语法糖方面，`argAndMax` / `argAndMin` 和分数 `LIMIT`/`OFFSET` 能让不少日常查询少写一层子查询。读完这篇你能判断哪个特性值得先在测试环境开起来。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 25.11 版本包含 **24** 个新功能 🦃、**27** 项性能优化 ⌚、**97** 个 bug 修复 🍄。

本次发布带来了 ACME（Let's Encrypt）集成、小 GROUP BY 的并行合并、把投影当作二级索引使用，以及更多内容！

## 新贡献者

特别欢迎 25.11 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*AbdAlRahman Gad, Aleksei Shadrunov, Alex Bakharew, Alex Shchetkov, Animesh, Animesh Bilthare, Antony Southworth, Cheuk Fung Keith (Chuck) Chow, Danylo Osipchuk, David K, John Zila, Josh, Julian Virguez, Kaviraj Kanagaraj, Ken LaPorte, Leo Qu, Lin Zhong, Manuel, Mohammad Lareb Zafar, Nihal Z. Miaji, NilSper, Nils Sperling, Saksham10-11, Saurav Tiwary, Sergey Lokhmatikov, Shreyas Ganesh, Spencer Torres, Tanin Na Nakorn, Taras Polishchuk, Todd Dawson, Zacharias Knudsen, Zicong Qu, luxczhang, r-a-sattarov, tiwarysaurav, tombo, wake-up-neo, zicongqu*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/embed/9HF2ObDX-RA)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.11/)。

## ACME（Let's Encrypt）集成

### 由 Konstantin Bogdanov、Sergey Lokhmatikov 贡献

ClickHouse 25.11 引入了自动签发并使用 TLS 证书的能力。证书通过 ClickHouse Keeper 在集群内共享，并与 Let's Encrypt、ZeroSSL 等提供商集成。

下面是一个配置示例：

```yaml
# /etc/clickhouse-server/config.d/ssl.yaml
http_port: 80
acme:
  email: feedback@clickhouse.com
  terms_of_service_agreed: true
  # zookeeper_path: '/clickhouse/acme' # by default
  domains:
    - domain: play.clickhouse.com
```

> 💡 **译注**：ACME 走的是 HTTP-01 挑战，所以配置里必须先有一个明文 `http_port: 80` 让 CA 回调验证域名归属——证书签发成功之前，80 端口不能关。证书本身放在 Keeper 里而不是每台机器的磁盘上，是为了让新增副本直接读到同一份证书，避免 ack 集群里出现某台机器证书过期、其余正常的不一致状态。

## 小 GROUP BY 的并行合并

### 由 Jianfei Hu 贡献

> “我们优化 ClickHouse，然后再优化一遍，还是不满意，于是再优化一遍！”——ClickHouse 创造者 Alexey Milovidov，在最近的[发布网络研讨会](https://www.youtube.com/live/9HF2ObDX-RA?si=t0q_bCI4LdFgmTBJ&t=1235)上

**GROUP BY** 一直是 [ClickHouse 中最重要的关系算子之一](https://clickhouse.com/blog/clickhouse-parallel-replicas#why-group-by-is-the-beating-heart-of-analytics)。它拥有最丰富的[特化实现](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)、最多样的算法，并且持续获得性能改进。

继最近[降低了简单 count() 聚合的 GROUP BY 内存与 CPU 占用](https://clickhouse.com/blog/clickhouse-release-25-07#speed-up-for-simple-aggregations)之后，本次发布又带来一项提升：针对 **8 位和 16 位小整数键**的 `GROUP BY` 更快了。做法是为其中一种特化的聚合结构**并行化合并步骤**。

*（这项优化天然只惠及较窄的一类查询，但在 ClickHouse，[我们会抓住每一个让查询更快的机会](https://clickhouse.com/docs/concepts/why-clickhouse-is-so-fast#meticulous-attention-to-detail)，无论收益是巨大的还是高度特化的。）*

在用一个具体例子演示之前，我们先简单看看这项优化内部是怎么做的。

### 目前 GROUP BY 如何并行执行

正如之前一篇发布文章[解释过的](https://clickhouse.com/blog/clickhouse-release-25-07#parallel-aggregation-in-clickhouse)，ClickHouse 会在所有 CPU 核心上高度并行地执行 `GROUP BY`：

![image3.gif](https://clickhouse.com/uploads/image3_2eafcbd029.gif)

① 数据以 block 为单位流式进入引擎，② 每个 CPU 核心处理自己的一段（过滤、聚合、排序），③ 所有流的**部分聚合状态**被合并成 ④ 最终结果。

在聚合步骤内部，① 每个流维护自己的哈希表，把每个键映射到一个部分聚合状态。例如 `avg()` 为每个键保存本地的 sum 和 count。这些部分状态随后被 ② 合并、③ 最终化：

![image1.gif](https://clickhouse.com/uploads/image1_22f08c4ca7.gif)

在**一般**情况下，ClickHouse 使用两级哈希表，键指向存放在共享内存 arena 中的聚合状态：

![image4.png](https://clickhouse.com/uploads/image4_47dbc05bee.png)

在一般情况下，合并步骤本身（上面动画里的 ②）**会在多个合并线程之间并行**。

*（另外，如果查询计算**多个聚合**，比如 COUNT、SUM、MAX，每个聚合维护自己的部分状态，它们的**合并彼此并行**。）*

### 但 GROUP BY 被高度特化

ClickHouse 并不只使用一种哈希表实现，而是有[**30 多种特化变体**](https://clickhouse.com/blog/hash-tables-in-clickhouse-and-zero-cost-abstractions)，根据以下因素自动选择：

* 键的类型，
* 预期基数，
* 使用的聚合函数，
* 以及其它查询特征。

例如：

* 对 `GROUP BY … count()`，ClickHouse [完全跳过](https://clickhouse.com/blog/clickhouse-release-25-07#optimization-for-count)内存 arena，直接把计数存在哈希表的单元格里。

* 对按小整数键（8 位、16 位）分组的查询，ClickHouse 使用高度优化的 **FixedHashMap**，本质上是一个直接以键值作下标的数组。

正是这种特化造成了问题。

虽然一般两级哈希表的合并步骤是并行的，但在本次发布之前，当聚合使用 FixedHashMap 时，合并步骤是单线程的。

这意味着按小整数分组的查询（在维度和枚举类分析中很常见）享受不到多线程合并。

### 25.11 的新东西：FixedHashMap 的并行合并

ClickHouse 25.11 为使用 8 位和 16 位小键的 `GROUP BY` 查询并行化了合并步骤。每个处理流仍然构建自己的 FixedHashMap，但现在最终合并可以由多个线程在这些映射的**互不重叠区间**上同时进行。

### 例子：按房产类型计算平均价格

这是一个使用 8 位键的例子：在 [UK 房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)上按房产类型计算平均价格：

```sql
SELECT
    type,
    avg(price) AS price_avg
FROM uk_price_paid
GROUP BY type
```

`type` 列[是](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid#create-table)一个 Enum8（'terraced' = 1、'semi-detached' = 2、'detached' = 3、'flat' = 4、'other' = 0），内部[以](https://clickhouse.com/docs/sql-reference/data-types/enum)8 位整数存储。

执行上面的查询时，每个处理流把部分状态存进一个 FixedHashMap，即一个直接用键作下标的数组。这让插入/查找极快，而且关键在于，它让多个合并线程可以安全地操作**不同的键区间**而不产生锁竞争。

下面三张图展示了三个并行流（在一台三核机器上）各自产生的部分 avg 状态。

![image7.png](https://clickhouse.com/uploads/image7_a16fd688b4.png)

随后 ClickHouse 用三个并行合并线程合并这些部分状态。每个合并线程分配到一个 ID（0–2），只处理与该 ID 对应位置的数据。例如线程 0 处理位置 0、3、6……，线程 1 处理 1、4、7……，线程 2 处理 2、5、8……。

下图展示了三个线程（用三种颜色表示）如何跨映射合并对应条目：

![image5.png](https://clickhouse.com/uploads/image5_ecd1e64ff3.png)

实践中，所有部分映射会被合并进一个结果 FixedHashMap：合并线程把每个键的最终平均值写进这个映射，而该设计允许它们安全地并行处理不同部分（普通哈希表做不到这一点，因为它们在插入时[不是线程安全的](https://en.wikipedia.org/wiki/Thread_safety)）。

> 💡 **译注**：这里的关键不是「多线程更快」，而是**数组能按下标切分**。FixedHashMap 的槽位由键值直接决定，128 个槽位切成 3 段互不重叠，三个线程只要各写自己那段就无冲突，所以不需要锁；两级哈希表的槽位分布由哈希函数决定，线程间可能写到同一个 bucket，才必须靠锁或分区。代价是这项优化只能覆盖「键是小整数且基数可控」的一小类查询——换来的是这些查询里合并阶段几乎线性加速。

### 性能收益

这项优化对合并操作本身较重的聚合函数最明显。在典型的 `GROUP BY` 查询里，合并阶段只是全部工作的一部分，此外还有读取数据、计算表达式和排序。对 `count`、`avg`、`max`、`min` 这类简单聚合，合并步骤在总查询时间里占比很小。相反，像 `uniqExact` 这种部分状态很大的聚合，花在合并上的时间显著更多，因此从这个改进中受益最大。

为了把效果讲清楚，我们用 `uniqExact`——它的部分状态保存原始去重值（或它们的哈希，取决于类型），并通过去重并集来合并。

我们在一台 AWS m6i.8xlarge EC2 实例（32 核、128 GB 内存）上、配合一块 gp3 EBS 卷（16k IOPS、最高 1000 MiB/s 吞吐）做了基准测试，使用下面这个查询：

```sql
SELECT
    type,
    uniqExact(street) AS u
FROM uk.uk_price_paid
GROUP BY type
ORDER BY u ASC;
```

*（你可以按[这里的说明](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)自己建表并导入数据。）*

在 **25.10** 上，三次运行中最快的一次（每次先清空 OS 页缓存）耗时 **0.143 秒**：

```shell
5 rows in set. Elapsed: 0.159 sec. Processed 30.73 million rows, 100.09 MB (193.80 million rows/s., 631.22 MB/s.)
Peak memory usage: 153.28 MiB.

5 rows in set. Elapsed: 0.143 sec. Processed 30.73 million rows, 100.09 MB (214.45 million rows/s., 698.48 MB/s.)
Peak memory usage: 152.92 MiB.

5 rows in set. Elapsed: 0.148 sec. Processed 30.73 million rows, 100.09 MB (207.14 million rows/s., 674.66 MB/s.)
Peak memory usage: 154.35 MiB.
```

在 **25.11** 上，同样条件下最快的一次是 **0.089 秒**：

```shell
5 rows in set. Elapsed: 0.101 sec. Processed 30.73 million rows, 100.09 MB (302.84 million rows/s., 986.37 MB/s.)
Peak memory usage: 113.11 MiB.

5 rows in set. Elapsed: 0.089 sec. Processed 30.73 million rows, 100.09 MB (344.56 million rows/s., 1.12 GB/s.)
Peak memory usage: 112.69 MiB.

5 rows in set. Elapsed: 0.092 sec. Processed 30.73 million rows, 100.09 MB (335.41 million rows/s., 1.09 GB/s.)
Peak memory usage: 112.61 MiB.
```

结果：**0.089 s 对 0.143 s——大约 40% 的提速。**

另外，如果我们在开启 trace 日志的情况下跑这个查询（`SETTINGS send_logs_level = 'trace'`），25.11 会明确显示走了并行合并路径：

```shell
...
AggregatingTransform: Use parallel merge for single level fixed hash map.
...
```

一句话：**现在每个按小整数键的 GROUP BY 都走全并行合并路径**，从而获得额外的加速。

> 想深入了解这项优化的工程实现，见[为固定哈希表并行化 ClickHouse 聚合合并](https://clickhouse.com/blog/parallelizing-fixed-hashmap-aggregation-merge-in-clickhouse)。

## 把投影当作二级索引

### 由 Amos Bird 贡献

[主索引](https://clickhouse.com/docs/primary-indexes)是 ClickHouse 加速带过滤查询的最重要机制。但由于该索引依赖表的物理排序顺序，**每张表只能有一个主索引**。

为了加速那些过滤条件与该单一索引不对齐的查询，ClickHouse 提供了[**投影**](https://clickhouse.com/docs/sql-reference/statements/alter/projection)——自动维护的、以不同排序顺序存储的隐藏表副本。自 **25.6** 起，ClickHouse 可以创建[行为像二级索引的轻量投影](https://clickhouse.com/blog/clickhouse-release-25-06#filtering-by-multiple-projections)，只存排序键加一个指回基表的[`_part_offset`](https://clickhouse.com/docs/data-modeling/projections#smarter_storage_with_part_offset) 指针，大幅降低存储开销。

到目前为止，这个机制只能跳过整个 part。本次发布之后，基于 `_part_offset` 的投影支持 **granule 级裁剪**，从而实现细得多的过滤和显著更快的查询。

**结果：** 在 UK 房价数据集上，用两个轻量投影（`by_time` 和 `by_town`），一个同时按日期和城镇过滤的查询获得 **90% 提速**（0.010 s 对 0.077 s），只读取约 1.6 万行，而不是扫描全部约 3000 万行。ClickHouse 把**两个**投影的主索引都当作二级索引，用来裁剪基表的 granule。

有两个新设置控制这项优化：

* `max_projection_rows_to_use_projection_index`：使用投影索引之前，从投影读取的最大预估行数
* `min_table_rows_to_use_projection_index`：考虑投影索引之前，表的最小预估行数

ClickHouse 的表曾经只有**一个**主索引。现在可以有**多个**，每一个的行为都像主索引，而当你的查询有多个过滤条件时，ClickHouse 会**把它们全部**用上。

**[阅读关于「投影作二级索引」的完整深度文章 →](https://clickhouse.com/blog/projections-secondary-indices)**

## 用投影加速 DISTINCT

### 由 Nihal Z. Miaji 贡献

本次发布包含第二项基于投影的优化。

如上一节所述，投影是自动维护的隐藏表副本，以不同的排序顺序存储，甚至可以采用预聚合布局，用来加速那些能从中受益的查询。

查询运行时，ClickHouse 会自动选择最便宜的数据路径，从基表读或从投影读，以最小化扫描的数据量。

在本次发布中，同一套逻辑现在也加速 `DISTINCT` 查询：如果从投影中获取全部去重值需要读取的行数更少，ClickHouse 就会自动使用它。

减少 `DISTINCT` 所需行数的一个常见做法，是定义一个投影，用包含该去重键的 `GROUP BY` 预聚合数据。这样的投影仍然含每一个去重值，但行数远少于基表，因此显然是更便宜的来源。

为了演示，我们再一次使用 [UK 房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)，这次在定义表时带一个 sales 投影：

```sql
CREATE TABLE uk.uk_price_paid_with_sales_proj
(
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8(
      'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4, 'other' = 0),
    is_new UInt8,
    duration Enum8('freehold' = 1, 'leasehold' = 2, 'unknown' = 0),
    addr1 String,
    addr2 String,
    street LowCardinality(String),
    locality LowCardinality(String),
    town LowCardinality(String),
    district LowCardinality(String),
    county LowCardinality(String),
    PROJECTION sales (
        SELECT count(), sum(price), avg(price)
        GROUP BY county, town, district
    )
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2);
```

然后按[这里的说明](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)导入数据。

这个投影并不是专门为 `DISTINCT` 查询创建的，那只是顺带的好处。它的主要用途是高效回答诸如「找出英国最贵的地区」「最赚钱的区域」这类查询。

> 对于 `DISTINCT` 加速而言，投影的 `SELECT` 子句无关紧要；重要的是去重键出现在投影的 `GROUP BY` 里。

注意 `GROUP BY` 的键不必列在投影的 `SELECT` 子句里。它们隐式构成投影的排序键，并在其上构建主索引以支持快速过滤，而且从投影读取时查询仍然可以选出这些列：

```sql
SELECT
    type,
    sorting_key
FROM system.projections
WHERE (database = 'uk') AND (`table` = 'uk_price_paid_with_sales_proj') AND (name = 'sales');
```

```shell
   ┌─type──────┬─sorting_key──────────────────┐
1. │ Aggregate │ ['county','town','district'] │
   └───────────┴──────────────────────────────┘
```

于是，所有去重的 county、town、district 值都出现在投影表里，但行数少得多：

```sql
SELECT sum(rows)
FROM system.projection_parts
WHERE (database = 'uk') AND (`table` = 'uk_price_paid_with_sales_proj') AND (name = 'sales') AND active;
```

```shell
   ┌─sum(rows)─┐
1. │      9761 │
   └───────────┘
```

注意，随着后台 part 合并持续增量地应用预聚合，这个行数还会进一步下降。

投影的基表超过 3000 万行：

```sql
SELECT count() from uk.uk_price_paid_with_sales_proj;
```

```shell
   ┌──count()─┐
1. │ 30729146 │ -- 30.73 million
   └──────────┘
```

*我们在 AWS m6i.8xlarge EC2 实例（32 核、128 GB 内存）上、配合 gp3 EBS 卷（16k IOPS、最高 1000 MiB/s 吞吐）对下面的查询做了基准测试。*

我们先在基表上跑一次 `town` 列的 `DISTINCT` 查询，并禁用投影：

```sql
SELECT DISTINCT town
FROM uk.uk_price_paid_with_sales_proj
SETTINGS
    optimize_use_projections = 0;
```

三次运行中最快的是 **0.062 秒**：

```shell
1173 rows in set. Elapsed: 0.062 sec. Processed 30.73 million rows, 61.46 MB (494.48 million rows/s., 988.97 MB/s.)
Peak memory usage: 2.11 MiB.

1173 rows in set. Elapsed: 0.064 sec. Processed 30.73 million rows, 61.46 MB (483.01 million rows/s., 966.02 MB/s.)
Peak memory usage: 1.51 MiB.

1173 rows in set. Elapsed: 0.063 sec. Processed 30.73 million rows, 61.46 MB (487.14 million rows/s., 974.28 MB/s.)
Peak memory usage: 1.20 MiB.
```

注意，这是一次全表扫描，读取了基表全部约 3000 万行。

现在开启投影跑同一个 `DISTINCT` 查询：

```sql
SELECT DISTINCT town
FROM uk.uk_price_paid_with_sales_proj
SETTINGS
    optimize_use_projections = 1; -- the default value
```

```shell
1173 rows in set. Elapsed: 0.003 sec. Processed 9.76 thousand rows, 59.46 KB (3.29 million rows/s., 20.05 MB/s.)
Peak memory usage: 472.22 KiB.

1173 rows in set. Elapsed: 0.003 sec. Processed 9.76 thousand rows, 59.46 KB (3.29 million rows/s., 20.01 MB/s.)
Peak memory usage: 472.22 KiB.

1173 rows in set. Elapsed: 0.003 sec. Processed 9.76 thousand rows, 59.46 KB (3.37 million rows/s., 20.54 MB/s.)
Peak memory usage: 472.22 KiB.
```

三次运行中最快的是 **0.003 秒**——**大约 96% 的提速。**

这一次，ClickHouse 没有为了找出不同的城镇而扫描基表全部 3000 万行，而是选择只读取投影表的全部 9760 行，因为这条路径需要的数据少得多。**这就是投影的魔力：ClickHouse 只是挑更便宜的来源。**

## argAndMin 与 argAndMax

### 由 AbdAlRahman Gad 贡献

ClickHouse 25.11 引入了 [argAndMax](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argandmax) 和 [argAndMin](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/argandmin) 函数。我们用 [UK 房价数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)来看看这两个函数。

> 演示视频：[YouTube 回放](https://www.youtube.com/embed/ZpGfIZNGQYk)

假设我们想找出 2025 年售出的最贵房产。可以这样写：

```sql
SELECT max(price)
FROM uk_price_paid
WHERE toYear(date) = 2025;
```

```shell
┌─max(price)─┐
│  127700000 │ -- 127.70 million
└────────────┘
```

但如果我们还想知道最高价对应的城镇呢？可以用 `argMax` 函数：

```sql
SELECT argMax(town, price)
FROM uk_price_paid
WHERE toYear(date) = 2025;
```

```shell
┌─argMax(town, price)─┐
│ PURFLEET-ON-THAMES  │
└─────────────────────┘
```

`argAndMax` 函数让我们**同时**拿到城镇和对应的最高价：

```sql
SELECT argAndMax(town, price)
FROM uk_price_paid
WHERE toYear(date) = 2025;
```

```shell
┌─argAndMax(town, price)───────────┐
│ ('PURFLEET-ON-THAMES',127700000) │
└──────────────────────────────────┘
```

同样地，`argAndMin` 可以找出城镇和对应的最低价：

```sql
SELECT argAndMin(town, price)
FROM uk_price_paid
WHERE toYear(date) = 2025;
```

```shell
┌─argAndMin(town, price)─┐
│ ('CAMBRIDGE',100)      │
└────────────────────────┘
```

这看起来是条脏数据，因为 2025 年以 100 英镑成交一套房产实在不太可能。

## 分数 LIMIT 与 OFFSET

### 由 Ahmed Gouda 贡献

ClickHouse 25.11 还引入了分数形式的 limit 和 offset。仍然用房价数据集，我们可以写下面这个查询，通过给出 `0.1` 的 limit，拿到按平均房价排名前 10% 的郡：

```sql
SELECT county, round(avg(price), 0) AS price
FROM uk_price_paid
GROUP BY county
ORDER BY price DESC
LIMIT 0.1;
```

```shell
┌─county──────────────────────────────┬──price─┐
│ GREATER LONDON                      │ 431459 │
│ WINDSOR AND MAIDENHEAD              │ 427476 │
│ WEST NORTHAMPTONSHIRE               │ 417312 │
│ BOURNEMOUTH, CHRISTCHURCH AND POOLE │ 403415 │
│ SURREY                              │ 386667 │
│ BUCKINGHAMSHIRE                     │ 349638 │
│ CENTRAL BEDFORDSHIRE                │ 343227 │
│ NORTH NORTHAMPTONSHIRE              │ 338155 │
│ WOKINGHAM                           │ 332415 │
│ WEST BERKSHIRE                      │ 326481 │
│ BEDFORD                             │ 318778 │
│ OXFORDSHIRE                         │ 317245 │
│ HERTFORDSHIRE                       │ 317055 │
│ BATH AND NORTH EAST SOMERSET        │ 304950 │
└─────────────────────────────────────┴────────┘
```

我们也可以指定分数形式的 offset。例如想按平均房价取 10 个郡，但从列表中间开始，可以给出 `0.5` 的 offset：

```sql
SELECT county, round(avg(price), 0) AS price
FROM uk_price_paid
GROUP BY county
ORDER BY price DESC
LIMIT 10
OFFSET 0.5;
```

```shell
┌─county───────────────────┬──price─┐
│ TORBAY                   │ 170050 │
│ CITY OF NOTTINGHAM       │ 169037 │
│ PEMBROKESHIRE            │ 167116 │
│ WEST MIDLANDS            │ 166271 │
│ LUTON                    │ 165885 │
│ NORTHUMBERLAND           │ 164153 │
│ NORTHAMPTONSHIRE         │ 164133 │
│ EAST RIDING OF YORKSHIRE │ 163334 │
│ ISLE OF ANGLESEY         │ 162621 │
│ DERBYSHIRE               │ 161320 │
└──────────────────────────┴────────┘
```

## EXECUTE AS 用户

### 由 Shankar 贡献

ClickHouse 25.11 还引入了 `EXECUTE AS <user>`，让一个用户代表另一个用户执行查询。

当应用以某个用户身份认证，但需要以其它已配置用户的身份执行任务，以便套用其访问权限、限额、设置、配额和审计记录时，这个能力很有用。

我们可以通过执行下面的查询把这能力授予某个用户：

```sql
GRANT IMPERSONATE ON user1 TO user2;
```

然后就能以别人的身份执行单条查询，像这样：

```sql
EXECUTE AS target_user
SELECT * FROM table;
```

或者为整个会话设置这些权限：

```sql
EXECUTE AS target_user;
```

之后每个后续查询都以 `target_user` 身份运行。

> 💡 **译注**：`EXECUTE AS` 与在连接串里直接换用户名的区别在于「谁在认证、谁在授权」。前者只要求代执行的用户拿到 `IMPERSONATE` 权限，真正的口令认证仍由原用户完成，因此可以安全地把多租户应用收敛到一个数据库账号上，再按租户切换身份；后者则需要应用持有每个租户的口令。要注意的是，切换后**所有**权限检查（行策略、配额、`readonly`）都按目标用户算，原用户的高权限不会被继承——这正是审计需要的行为。

## 总结

- **性能收益集中在「小基数键 + 重合并」的组合上**：8/16 位整数键的 `GROUP BY` 合并改为并行后，`uniqExact` 这类部分状态大的聚合收益最大（约 40%）；`count`、`avg` 这种合并本身就便宜的函数几乎看不出差别，因为合并不是瓶颈。
- **投影从「整 part 跳过」升级为「granule 级裁剪」**，这是 `_part_offset` 轻量投影真正能与二级索引对标的一步：多条件过滤时 ClickHouse 会同时使用多个投影的主索引，只读约 1.6 万行就能回答原本要扫 3000 万行的问题。
- **`DISTINCT` 也能命中预聚合投影**，但前提是去重键出现在投影的 `GROUP BY` 里（`SELECT` 子句写什么无所谓）。把维度类的 `DISTINCT` 交给投影，是最省事的一次性优化。
- **ACME 集成依赖 80 端口做域名验证**，签发前必须保留明文 `http_port`；证书存 Keeper，多副本自动一致，但要保证 Keeper 可用否则续期会卡住。
- **`EXECUTE AS` 需要显式 `GRANT IMPERSONATE`**，且切换后权限按目标用户计算，原身份的高权限不会穿透——这既是安全边界，也是容易误判的地方。
- **两个语法糖值得记住**：`argAndMax`/`argAndMin` 一次返回「极值 + 对应维度值」，省掉自连接；`LIMIT 0.1` / `OFFSET 0.5` 让「前 10%」「从中间开始」这类查询不必先算总数。
