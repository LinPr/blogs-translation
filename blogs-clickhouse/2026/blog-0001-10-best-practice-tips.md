# ClickHouse 十大最佳实践

> 原文标题：Top 10 best practices tips for ClickHouse
> 原文链接：https://clickhouse.com/blog/10-best-practice-tips
> 发布日期：2026-07-14
> 原文作者：Yonatan Dolan

---

## 核心要点

- `ORDER BY` 是建表时最重要的一个决定：把排序列与常见查询对齐后，同一份 1.5 亿行的 Amazon reviews 数据集扫描量减少 **347 倍**、查询快 **3 倍**。
- 数据类型选小不选大、去 `Nullable`、低基数列用 `LowCardinality(String)`，存储从 **30.16 GB 降到 26.8 GB**，查询快 **2 倍**。
- 分区是数据管理功能，不是性能功能：按天分区的同一张表查询反而慢 **46 倍**（0.4s → 20s），加载时内存多占 **55%**。
- 跳过索引分轻重两档，`minmax` 这种几乎零成本的索引就能把扫描行数从 1.5 亿降到 2900 万（**-80%**）；`Text` 倒排索引自 **26.2** 起 GA。
- 写入优先列式格式与批量：加载同一数据集 Parquet/ORC **79 秒**、Avro **94 秒**、JSON **105 秒**；应用侧小批量写入要开 `async_insert`。
- `ReplacingMergeTree` 的 `FINAL` 性能随 part 数波动（9 个 part 时 1.5s，合并成 1 个 part 后 0.48s），`argMax` 在 9 个 part 时是 1.0s，更稳定。

## 导读

这篇是 ClickHouse 解决方案架构师从大量真实客户部署里反复回到的十条做法，回答的是一个很实际的问题：同一个数据库，为什么有的集群毫秒级返回、有的要几秒。结论是差距几乎全都来自设计决策而非硬件——排序键、数据类型、要不要分区、索引怎么加、数据怎么灌进去。文中所有数字都跑在同一个 1.5 亿行的 Amazon reviews 数据集上，因此可以直接横向对比各条优化的收益量级。读完你会有两张清单：建表时该先做什么（排序键 + 类型），以及哪些看起来很香、实际是坑的做法（过度分区、随手加 projection）。

---

**ClickHouse** 是一个开源列式数据库管理系统，为海量数据集上的实时分析查询而设计。它能在毫秒级聚合数十亿行，因此成为分析平台、可观测性系统、实时 dashboard 与数据仓库的常见选择。ClickHouse 靠列式存储格式、激进的压缩和向量化查询执行做到这一点，但要拿到最优性能，需要理解如何与它的架构配合。

虽然 ClickHouse 开箱即很快，但设计糟糕的 schema、低效的查询或不合适的配置，会把大量性能留在桌上。一张本可以毫秒返回的表可能要跑几秒；本可以压缩 50 倍的存储可能只压到 10 倍。差距往往归结为是否理解 ClickHouse 如何存储、压缩和查询数据，以及是否用对了手法让用例贴合它的长处。

无论你是每天插入数十亿条事件、跑复杂的分析查询，还是想压低存储成本，正确的优化都能同时大幅改善性能与效率。对数据类型、表引擎或排序键做点小改动，就可能带来数量级的提升。

本文分享我在 ClickHouse 做解决方案架构师、每天和客户一起动手时发现收益最大的 10 条最佳实践。这些不是理论建议，而是我在各种形态、各种规模的部署里一次次回到的模式，覆盖从 schema 设计与数据建模，到查询优化与监控。

> **Note**
> 在把 ClickHouse 和 AI agent 一起用？如果你是在 AI agent 或 LLM 应用里查询 ClickHouse，可以看 [ClickHouse best practices for AI agents](https://clickhouse.com/blog/introducing-clickhouse-agent-skills)，那里有针对该场景的指导。

## 1. 选对主键与 ORDER BY {#choose_the_right_primary_key_and_order_by}

在 ClickHouse 里，表定义中的 `ORDER BY` 子句是你做出的最重要的决定之一。它决定数据在存储中的物理排序，而这个顺序直接决定了查询能通过主索引裁剪多高效地跳过无关数据。它还影响压缩效率——排序后的数据压缩率好得多，因为相邻行常常共享相似的值。

ClickHouse 写入数据时，会按 `ORDER BY` 列排序，并在内存中记下每个 granule（默认 8192 行）的首个值。查询时，对这些列的过滤条件让 ClickHouse 能整段跳过不可能含匹配数据的 granule。

{{< figure src="/images/posts/clickhouse/blog-0001-10-best-practice-tips/01-flow.svg" caption="ORDER BY 的作用链：写入时按排序键落序，切成 8192 行的 granule 并记录每段首值，查询时用稀疏索引整段裁剪——所以排序键才是决定扫描量的那一层。" >}}

关键是把 `ORDER BY` 与最常见的查询模式对齐。把 `tenant_id`、`region`、`category` 这类低基数列放在前面，随后是时间类列。避免用 UUID 或 timestamp 这类高基数字段打头，它们几乎带不来裁剪收益。

以 [Amazon reviews 数据集](https://www.kaggle.com/datasets/kritanjalijain/amazon-reviews)为例，它有略多于 1.5 亿行。若一张默认表按 `(marketplace, customer_id, review_date)` 排序，下面这条查询：

```sql
SELECT product_category,
       toStartOfMonth(review_date) AS month,
       count()                     AS review_count,
       avg(star_rating)            AS avg_rating
FROM   amazon_reviews
WHERE  product_category = 'Electronics'
       AND toYear(review_date) = 1999
GROUP  BY product_category,
          month
ORDER  BY month;
```

会做全表扫描，为找一小片数据而遍历全部 1.5 亿行。如果我们改用 `ORDER BY (product_category, review_date)` 的表，查询就能按这两列过滤，同一条查询**快 3 倍**，同时扫描的数据量减少 **347 倍**。同样的查询、同样的数据集，只因贴合了查询模式，差别可以巨大。

![ClickHouse Blog Banner-Tips-1.jpg](https://clickhouse.com/uploads/Click_House_Blog_Banner_Tips_1_e37027a209.jpg)

## 2. 使用高效的数据类型 {#use_efficient_data_types}

ClickHouse 的数据类型不只关乎正确性，它们直接影响存储大小、压缩率和查询速度。选择能装下数据的最小类型、除非 null 真的有业务含义否则别用 `Nullable`、低基数文本列用 `LowCardinality(String)`、固定取值集合优先用 `Enum` 而非自由文本，都能实打实地改善性能与存储效率。整数同理：取值范围允许时用 UInt8 或 UInt32 代替 UInt64，意味着每次查询要读取、解压、处理的数据都更少。

标记为 `Nullable` 的列要求 ClickHouse 额外存一列 `UInt8` 来跟踪 null 值，给存储和查询执行都加了开销。所以除非 null 确实有含义，最好不要用它。大多数情况下，一个合理的默认值就能替代：文本字段用空字符串，计数用 `0`，若 0 是合法 ID 则用 `-1` 这样的哨兵值。对于取值集合有限的字符串列，`LowCardinality(String)` 底层用字典编码，在去重值少于约 10,000 个时效率高得多。

继续用 1.5 亿行的 Amazon reviews 数据集举例。一张设计糟糕的表——大量列是 `Nullable`、数值字段超宽、低基数文本列是普通 `String`——占 **30.16 GB**。优化它、换成更贴合的类型：去掉 `Nullable`、把数值列调到合适宽度、该用的地方套上 `LowCardinality(String)`，存储降到 **26.8 GB**。但价值不只在存储，如下例所示性能也有显著提升，查询快了 **2 倍**。

![](https://clickhouse.com/uploads/Click_House_Blog_Banner_Tips_2_4eb06c0819.jpg)

## 3. 想清楚分区策略，或者干脆不分 {#consider_your_partitioning_strategy_or_avoid_one}

分区是 ClickHouse 里被误解最深的特性之一，最常见的错误就是把它当成性能优化手段。ClickHouse 的分区本质上是**数据管理**功能，不是通用的性能加速器。ClickHouse 靠主索引裁剪跳过数据本来就极快，在这之上再加分区很少有帮助，而且经常有害。原因是 ClickHouse 需要大的 part（最大可到 150GB，常常是数十亿行）才能高效压缩与查询，而 part 从不跨分区边界合并。过度分区——比如按天分，或按 `tenant_id` 这种高基数列分——常常导致大量小 part、合并变慢、内存占用升高、查询性能下降。一条好的经验法则：如果你建出了几十个以上的分区，多半就是过度分区了。

那什么时候该分区？有两种情况分区是有价值的。第一是**基于 TTL 的数据过期**：按月或按年分区，可以让丢弃整段老数据变得高效，不触发 mutation 或 merge，对大数据集来说远比行级 TTL 划算。第二是配合面向合并的表引擎，如 ReplacingMergeTree、CollapsingMergeTree 或 AggregatingMergeTree——让历史分区只保留一个 part，对带 `FINAL` 的查询有可观收益。

除这两种场景外，加 `PARTITION BY` 之前请三思。默认不分区，或者简单地按月/按年分区，往往就是正确选择。

为了说明无谓分区的代价，我们在两张完全相同的表上测了同一份 1.5 亿行 Amazon reviews 数据集：一张按 `review_date` 的月份分区，一张不分区。写入耗时大致相当（294s 对 314s），但分区表在加载期间内存多占 **55%**（4.71 GB 对 3.03 GB）。真正的伤害出现在查询时。一个跨所有 `product_category` 值的简单聚合，在未分区表上 0.4 秒跑完，在分区表上要 20 秒——尽管扫描的行数完全相同，却慢了 **46 倍**。按 `helpful_votes` 取 top-100 的排序呈现类似但没那么夸张的结果：未分区 40 秒，分区 92 秒。同样的数据、同样的查询，慢了一倍。分区没有带来任何裁剪收益，因为两条查询都没有按 `review_date` 过滤，而碎片化的 part 给每次扫描都加上了合并与调度的开销。

![ClickHouse Blog Banner Tips-3.jpg](https://clickhouse.com/uploads/Click_House_Blog_Banner_Tips_3_71645c4500.jpg)

## 4. 用跳过索引优化数据扫描 {#optimize_data_scans_with_skipping_indexes}

ClickHouse 的主索引是建立在 `ORDER BY` 列上的稀疏索引，是你快速访问数据最有力的工具。但实践中查询并不总按主键列过滤，一旦不是，跳过索引就能把同样的 granule 裁剪能力扩展到 schema 里的任意列。跳过索引是随数据一起存放的二级索引，不改变数据的存储与排序方式。

它有若干类型，把它们分成**轻量**和**重量**两桶来理解会很有帮助。轻量索引对写入性能和存储的影响极小，凡是能帮上忙的地方都可以随手加。重量索引在存储开销和写放大上代价更高，只有当查询加速足以证明这笔交易划算时才值得加。

**轻量索引：**

* **`minmax`** —— 记录每个 granule 的最小值和最大值。最适合数值或日期列，对字符串也有用。构建与维护极其便宜，存储开销可以忽略。
* **`set`** —— 记录每个 granule 的一小组去重值。最适合你经常过滤、但不在 `ORDER BY` 里的低基数列。用 `set(0)` 存全部去重值，或用 `set(N)` 设上限，超限时退化为全扫描。

**重量索引：**

* **`bloom_filter`** —— 一种概率结构，回答"这个值是否**肯定不**在这个 granule 里？"。最适合 ID、URL 这类高基数文本列。允许假阳性，但绝不漏报。会带来可观的存储与写入开销，所以只在扫描量减少足以抵消成本的地方加。
* **`ngrambf_v1` / `tokenbf_v1`** —— 为自由文本列上的 `LIKE` 或 `hasToken` 查询优化的 bloom filter 变体。对子串与 token 检索很强大，但构建和存储都贵——只用在你确实会检索的列上。
* **`Text`** —— 一个较新（自 **26.2** 版起 GA）的全文倒排索引，类似 Lucene/Elasticsearch 这类系统里的东西。支持精确词项、前缀和子串匹配，精度高。是文本检索场景里最强的选项，但也是存储与写放大最重的。当 `bloom_filter` 对你的场景不够快时再用它。

{{< figure src="/images/posts/clickhouse/blog-0001-10-best-practice-tips/02-layers.svg" caption="跳过索引按成本分三档：minmax/set 几乎不增加写入负担，bloom filter 系列开始有写放大，Text 倒排索引最重——选型的依据是「能省下多少扫描」而不是「能加多少索引」。" >}}

Amazon reviews 数据集能很好地说明跳过索引的收益。一条按 `total_votes > 1000` 过滤、没有跳过索引的查询会全表扫描全部 1.5 亿行。在 `total_votes` 列上加一个 `minmax` 索引——你能加的最便宜的索引之一——就把扫描行数降到 2900 万，减少 **80%**，而开销极小甚至没有。

![](https://clickhouse.com/uploads/Click_House_Blog_Banner_Tips_4_fixed_42ce02cb87.jpg)

> 💡 **译注**：为什么 `minmax` 这么便宜还有效？因为 granule 是按 `ORDER BY` 排序后的连续 8192 行，同一列上的取值天然聚集；即使 `total_votes` 不在排序键里，够大的批次写入也会让它近似单调。`minmax` 只存两个值（每 granule 一份），查询时比较一次区间就能判断整段是否可能命中。反过来说，如果数据的物理顺序完全随机（比如写入前被 shuffle 过），`minmax` 的区间会撑满全域，收益立刻退化为零——这也解释了为什么"先设计好排序键，再加跳过索引"的顺序不能颠倒。

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1308-get-started-today-sign-up&utm_blogctaid=1308)

---

## 5. 半结构化数据用 JSON 类型 {#leveraging_the_json_data_type_for_semi_structured_data}

ClickHouse 原生的 `JSON` 类型是处理半结构化数据的有力工具——键不可预测、随时间变化，或值的类型不固定。它在插入时自动推断类型，并把发现的每个路径存成独立的 subcolumn（数量受 `max_dynamic_paths` 限制），让动态数据也能享受列式性能。

但这份灵活性是有代价的。`JSON` 类型在每次插入时都做类型推断，相比静态 schema 多了开销；当某个路径下的值不止一种类型时，它还会占用更多存储。对于结构已知且一致的数据，哪怕它是 JSON 格式进来的，显式列类型的静态 schema 也总会更优。

用 JSON 时要理解的一个关键参数是 `max_dynamic_paths`，它控制 ClickHouse 把多少个不同的 JSON 路径存成独立 subcolumn。默认情况下，一旦超过这个上限，多出来的路径会被塞进一个共享结构里，查询起来效率更低。默认值是 1024，但对于路径集合有界且已知的 payload，把它设低一些会让结构更紧凑、更可预测。当你知道某些路径一定存在、类型也固定时，可以用 JSON hints 显式声明它们，例如：

```sql
CREATE TABLE events (
  id UInt64,
  payload JSON(`timestamp` DateTime, `level` LowCardinality(String))
)
ENGINE = MergeTree
ORDER BY id;
```

hints 让 ClickHouse 对这些路径掌握更多信息，它们像普通列一样存储和压缩，payload 的其余部分则完全保持动态。
把 Amazon Reviews 数据集转成基于文档的数据集时，用 hints 相比不用 hints 存储减少了 **38%**，示例查询在用了 hints 后快 **26%**。

```sql
SELECT count(*),
       review_data.product_category PC
FROM   amazon_reviews_json
GROUP  BY pc
```

不过这不只是存储和性能的问题：被 hint 的路径也是跳过索引的可靠目标，而完全动态的路径在不同 granule 之间可能不一致，索引效果更差。需要指出的是，你可以在任意 JSON 路径上加跳过索引，但需要做类型转换。
结论是：如果数据是扁平的、结构可预测，就用显式列。如果它有可预测的核心加动态变化，考虑对已知部分用静态列、其余用一个 `JSON` 列。只有当 schema 真的不可预测时，才把整列交给完全动态的 `JSON`。

## 6. 用正确的方式把数据灌进 ClickHouse {#getting_data_into_clickhouse_the_right_way}

高效写入 ClickHouse 是一个重要话题。有四类常见的摄入模式，每类都有推荐做法和最佳实践。

**对象存储**（Amazon S3、GCS、Azure Blob）是批量加载最常见的来源之一。格式可选时，优先用 Parquet 或 ORC 这类列式格式，而不是 JSON 或 Avro 这类行式格式；ClickHouse 从 Parquet 和 ORC 里只读它需要的列，其余完全跳过，而 JSON 需要解析每一行的每个字段。但即使加载全部列，列式格式依然更快，因为数据到达时就已经按 ClickHouse 内部存储的方式组织好了，减少了摄入过程中的转换开销。加载 Amazon reviews 数据集清楚地说明了这点：Parquet 和 ORC 用了 **79 秒**，Avro **94 秒**，JSON **105 秒**。

![](https://clickhouse.com/uploads/Click_House_Blog_Banner_Tips_5_f05b99b445.jpg)

对于从对象存储持续进行的托管摄入，ClickPipes 直接支持 S3 和 GCS 源。

**数据库 CDC**（Postgres、MySQL、MongoDB 等）与**事件流**（Kafka、Kinesis 等）最好通过 [ClickPipes](https://clickhouse.com/docs/integrations/clickpipes) 处理，它是 ClickHouse Cloud 原生的托管摄入服务。ClickPipes 开箱处理 schema 映射、offset 管理、错误处理和回压。具体到 CDC，它使用基于日志的方式捕获每一行级变更，对源库的负载极小。如果你的数据库位于私有 VPC 中，ClickPipes 支持反向 PrivateLink，可以在不把数据库暴露到公网的前提下安全连通。

**后端应用**直连 ClickHouse 写入是很常见的用法，但需要考虑几点。ClickHouse 针对大批次、低频次的写入优化，而不是应用代码里典型的小批次、高频次插入。每次插入至少会在存储层产生一个 part，过多的小 part 会带来合并压力、内存占用升高，最终触发插入限流。两个解决方案：在客户端攒批（累积行数，每几秒或每几千行 flush 一次），或开启 **async inserts**，让 ClickHouse 缓冲传入的插入并自动按批 flush：

```sql
SET async_insert = 1;
SET wait_for_async_insert = 1;
```

配 `wait_for_async_insert = 1` 时，客户端会等待数据确实刷入 part 的确认，既享受到小写入的便利，又有正确的确认语义和可靠的错误处理。你可以通过 `system.asynchronous_insert_log` 监控 async insert 的行为，据此为你的负载调整 flush 间隔与缓冲大小。

无论用哪种摄入方式：避免一次插一行；能选 native 二进制格式就别用 JSON；并监控 `system.parts` 中的 part 数量，尽早发现摄入问题。

## 7. 写时计算：用 materialized view 与 projection 换取更快的读 {#compute_on_write_faster_reads_with_materialized_views_and_projections}

materialized view 和 projection 遵循同一个核心思路：在插入时把活干完，让读取更快、计算更轻。不再在查询时扫描聚合，而是随着数据到达预先计算并存储结果。两者的权衡也一样：更快的读，换来更大的存储和额外的写入开销。

**Projection** 是物理存储在同一张表内的另一种排序顺序或预聚合。ClickHouse 执行查询时，如果有 projection 匹配查询的过滤和排序模式，它会自动选择最优的那个，因此查询本身无需改动。这让它对应用透明、容易采纳。代价是每次插入都得为每个 projection 写入并排序数据，增加插入延迟和存储占用。在围绕 projection 制定查询优化策略之前，值得先确认它们在查询时真的被选中了。最简单的方式是用：

```sql
SET force_optimize_projection = 1;
```

开启这个设置后，如果查询找不到合适的 projection，ClickHouse 会直接报错，这样某个 projection 是被用了还是被静默忽略，一眼就能看清。

关于 projection 有一点要特别提醒：它们经常是"以防万一"加上去的，这会实打实地影响存储和插入成本。正确的顺序是先把主键设计好、找出真正慢的查询，然后只在需要的地方加 projection。让真实的使用数据来指导 projection 的定义。

**Materialized view** 有两种形态。**Refreshable materialized views（可刷新物化视图）** 的行为和传统数据仓库一样，按调度重算结果，适合复杂变换，但往往需要你自己管理 bookmark（哪些已处理、哪些还没）、在数据迟到或回溯历史时需要重跑，并且强烈建议把幂等性考虑进去。**Incremental materialized views（增量物化视图）** 更 ClickHouse 特有、也更灵活，但需要更刻意的设计。它们充当插入触发器，对每个进入的批次执行一段 `SELECT`，把结果写到目标表，因此非常适合随数据到达持续维护聚合、摘要或扇出管道。重要的约束是：它们只在插入时触发，源表的删除和更新不会被传播，所以最适合追加写或不可变的数据模式。

增量物化视图里的 JOIN 值得单独提醒：只有 join 左侧的表会触发视图。如果右侧变了，物化视图不会更新。另外值得一提的是物化视图组合得很好：一张源表可以扇出到多个 MV，各自维护不同的聚合或变换；来自不同源表的多个 MV 也可以写入同一张目标表，这使它们成为构建更复杂数据管道的强力积木。

ClickHouse 里一个常见模式是用物化视图维护给 dashboard 和高频查询用的预聚合汇总表，同时保留原始表用于临时探索。

## 8. 熟悉你的 system 表 {#know_your_system_tables}

ClickHouse 的 system 表是它最强大的内置特性之一。集群里发生的一切——查询、合并、后台活动、错误——都被记录下来，且可以用标准 SQL 查询，让你用标准 SQL 获得深度可观测性。

在多副本服务上，查询 system 表只会看到你这条查询所连副本的日志。要获得所有副本的完整视图，用 `clusterAllReplicas`。另外很多 system 表会轮转，除非你用 `merge` 表函数显式跨表合并，否则历史数据可能查不到。下面是一个查询 `system.query_log`、确保拿到该表全部服务日志的例子：

```sql
SELECT event_time, query_id, query, type
FROM   clusterAllReplicas('default', merge('system', '^query_log*'))
WHERE  event_time > Now() - toIntervalMinute(5);
```

最值得熟悉的两张 system 表是 `system.query_log` 和 `system.parts`。

**`system.query_log`** 是理解查询行为的主要工具。每条查询会为每个事件产生一行：`QueryStart`、`QueryFinish`、`ExceptionBeforeStart` 或 `ExceptionWhileProcessing`，给出服务上每条查询的完整生命周期视图。每行记录耗时（`query_duration_ms`）、资源使用（`read_rows`、`read_bytes`、`memory_usage`）、查询文本本身，以及涉及哪些数据库、表、列和 projection。排查错误时可用 `exception_code`、`exception` 和 `stack_trace`。`ProfileEvents` 列更深一层——它是一张底层执行计数器的 map，能精确揭示时间花在哪里，从 CPU 周期到 I/O 读再到缓存命中。当查询比预期慢时，`ProfileEvents` 常常能告诉你是 I/O、CPU 还是网络成了瓶颈。

**`system.parts`** 暴露所有 MergeTree 家族表在存储中每个物理 part 的详细信息。每行对应一个 part，因此它是监控存储、诊断合并行为、了解表健康状况的首选表。最需要知道的列：`active` 表示 part 当前是否存活，还是某次已完成合并的残留，因此用 `active = 1` 过滤能让查询聚焦在相关 part 上；`partition` 和 `partition_id` 显示每个 part 属于哪个分区；`rows`、`bytes_on_disk`、`data_compressed_bytes` 和 `data_uncompressed_bytes` 清晰反映大小与压缩效率；`part_type` 区分 `Wide` 和 `Compact`，这影响列的存储方式。在 `Wide` 格式下每列存在自己独立的文件里，这是较大 part 的标准格式，能在读取时高效裁剪列。`Compact` 格式把所有列存在一个文件里（默认小于 10MB），减少了文件句柄数，对小行数的 part 更高效。

两条值得常备的查询：

**每张表的 part 数与大小：**

```sql
SELECT table, count() AS parts, sum(rows) AS total_rows,
       formatReadableSize(sum(bytes_on_disk)) AS size_on_disk
FROM   system.parts
WHERE  active
GROUP  BY table
ORDER  BY parts DESC;
```

**过度分区的表：**

```sql
SELECT table, partition, count() AS parts
FROM   system.parts
WHERE  active
GROUP  BY table, partition
HAVING parts > 10
ORDER  BY parts DESC;
```

## 9. 用好 ReplacingMergeTree {#perfecting_replacingmergetree}

`ReplacingMergeTree` 是较受欢迎的表引擎之一，用于支持需要去重或 upsert 的用例。这个引擎按指定列（如 version/timestamp）为每行保留最新版本。去重基于所定义 `ORDER BY` 列的唯一性。旧重复行的丢弃发生在后台合并期间。要记住的是这些合并是异步的，意味着查询时可能仍存在重复行。拿到正确结果需要使用 `FINAL` 或 `argMax` 模式，并理解两者的权衡。

`FINAL` 是最简单的做法，加进查询里，ClickHouse 会透明地处理去重。代价是 `FINAL` 在返回结果前必须对所有 part 做归并，其性能直接取决于查询时刻存在多少 part。在一张合并良好的表上、分区内只有一个 part 时，`FINAL` 和不用 `FINAL` 一样快。而在写入进行中、part 很多的表上，它会带来显著开销。

```sql
SELECT star_rating
FROM   mytests.amazon_reviews_rmt FINAL
WHERE  review_id = '<review_id>'
```

`argMax` 模式是一种替代方案，把去重折进聚合本身，从版本最高的那行取值：

```sql
SELECT argMax(star_rating, review_date)
FROM   mytests.amazon_reviews_rmt
WHERE  review_id = '<review_id>'
```

在 1.52 亿行（1.5 亿原始 + 200 万重复）的 Amazon reviews 数据集上，两种方式的差异高度依赖表的状态。在 9 个未合并 part 时，上述用 `FINAL` 的查询耗时 1.5 秒，`argMax` 是 1.0 秒。
为了演示 part 较少时的差异，我们强制把 part 合并成一个，两者都降到大致同一水平：0.48s 对 0.40s。结果会随查询形态、基数和 part 数变化，但模式是稳定的：`argMax` 在不管合并状态下都更一致，而 `FINAL` 会随着 part 合并显著改善。

实践中，对偶发查询或表已合并良好时，`FINAL` 是更简单的选择；当你需要在一张持续写入的表上获得可预测的延迟时，`argMax` 更值得一用。

在生产中降低 `FINAL` 波动性的一种方式，是让后台合并对更老的数据更激进。默认情况下 ClickHouse 依内部启发式合并 part，考虑 part 大小、数量和年龄，但没有义务把某个分区合并到只剩一个 part。这意味着表可能长期处于每个分区有多个 part 的状态，一直背着 `FINAL` 的开销。`min_age_to_force_merge_seconds` 设置改变这一行为，它强制 ClickHouse 持续合并超过指定阈值的 part，直到每个分区只剩一个：

```sql
min_age_to_force_merge_seconds = 600,
min_age_to_force_merge_on_partition_only = 1;
```

请留意这会增加后台合并负载，因为 ClickHouse 会持续合并直到每个分区只剩一个 part，消耗本可用于查询或插入的 CPU 和 I/O。

`min_age_to_force_merge_on_partition_only = 1` 这个 flag 确保只在所有 part 都足够老的分区上触发，避免干扰仍在积极写入的分区。需要指出的是，要让这个设置在实践中真正生效，表必须分区。不分区的话所有数据都在一个分区里，可能积累到过大。由于 ClickHouse 默认不会合并出超过 150GB 的 part，把整个不分区表合到一个 part 并不现实。按月或按年分区后，每个分区都处在可控的大小范围内，合并到单 part 才是可实现的——而那正是 `FINAL` 表现最好的状态。

## 10. 优化你的 join {#optimize_your_joins}

历史上，ClickHouse 里的 JOIN 是建议用户谨慎对待的东西，常见指导是尽量通过反范式、字典或物化视图避开它们。那条建议在当时是合理的，但引擎层面的重大改进让 JOIN 对高并发生产负载越来越可行。Analyzer（查询规划器）成为默认查询执行层，给 join 规划带来了重大改进：ClickHouse **24.4** 引入了更好的谓词下推，把过滤条件推到 JOIN 两侧，可带来 10 倍的查询提升；**24.12** 能自动重排两张表的 join，把小表放到右侧；**25.9** 把这扩展到三张及以上的表。再加上覆盖面广的 join 算法以适配不同的内存与性能权衡，今天 ClickHouse 的 JOIN 比一年前明显更强、也更容易用对。

即便如此，在分析型数据库里 JOIN 仍有代价，有几条原则值得遵循。对毫秒延迟至关重要的实时负载，把每条查询的 join 数控制在最多 3 到 4 个。此外，反范式、字典或预聚合的物化视图仍是值得考虑的工具，用于换取更快的查询性能。

对静态或变化缓慢的查找，推荐用字典。当你要用一张小的参考表为一张大表补充数据、而参考表不常变化时，字典会优于常规 join。字典整个加载进内存，通过 `dictGet` 访问，完全绕过 hash join 过程。在补充了客户元数据的 Amazon reviews 数据集上，差异很显著：对 1.5 亿行做常规 `JOIN` 耗时 **2.3 秒**，join 一张字典表 **1.36 秒**，`dictGet` 只用了 **0.86 秒**——比基线 join 快近 3 倍，而底层数据没有任何改动。

![ClickHouse Blog Banner Tips-6.jpg](https://clickhouse.com/uploads/Click_House_Blog_Banner_Tips_6_6243a66bcb.jpg)

## 结语 {#wrapping_up}

ClickHouse 开箱极快，但要把它用到位，需要理解它如何存储、合并和查询数据。本文的最佳实践不是彼此孤立的技巧，它们层层叠加：选好 `ORDER BY` 往往让跳过索引更有效；好的数据类型减少物化视图和 projection 要做的工作；合理的分区让 ReplacingMergeTree 与基于 TTL 的过期干净地工作；把摄入做对能保持 part 数健康，进而让 `FINAL` 保持快速。

文中反复使用的 Amazon reviews 数据集基准说明这些不是边际收益：对的主键扫描量少 347 倍，对的数据类型让存储降 12%、查询时间缩短 50%，不必要的分区能让查询慢 46 倍，字典查找比常规 join 快 3 倍。这些是数量级的差异，纯粹来自设计决策，而非硬件。

如果你刚起步，先把前两条做好：主键设计与数据类型。它们影响面最广，适用于你创建的每一张表。在此基础上，在查询需要的地方加跳过索引，只在有明确理由时才分区，并按用例需要去用物化视图和 ReplacingMergeTree。

ClickHouse 会回报理解它架构的人。你的 schema 和查询与 ClickHouse 管理数据的方式越对齐，系统就越快、越高效。最好的情况下，这意味着你可以摄入数十亿行，并在毫秒内查询它们。

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1309-get-started-today-sign-up&utm_blogctaid=1309)

---

## 总结

- **收益有明显的优先级**：先把 `ORDER BY` 和数据类型做对（347x 扫描量、2x 查询、12% 存储），再谈跳过索引与引擎选择；在此之后的优化边际收益都小得多。
- **分区只该为两件事存在**：按分区粒度做过期（替代行级 TTL），以及使用 `ReplacingMergeTree` / `CollapsingMergeTree` / `AggregatingMergeTree` 时让 `FINAL` 面对更少的 part。把它当性能开关，结果可能慢 46 倍。
- **"写时计算"是核心取舍**：materialized view 与 projection 都把成本从读移到写，判断标准永远是"读的频率是否高到值得付这份写放大"；上线前用 `force_optimize_projection = 1` 验证 projection 真的被选中。
- **数字的量级可信，绝对值不可搬迁**：所有数据来自同一个 1.5 亿行数据集与单机测试，`argMax` 与 `FINAL` 的对比只对 `ReplacingMergeTree` 的去重语义成立。
- **最常见的"ClickHouse 慢"其实是摄入姿势错**：应用侧逐行插入导致 part 爆炸，再连带拖慢合并与 `FINAL`。改用攒批或 `async_insert`，并盯住 `system.parts`。
- **注意几个沉默失效点**：`min_age_to_force_merge_seconds` 在未分区表上永远合不到单 part（150GB 上限）；增量物化视图只跟随 join 左侧表、只响应 insert，不适合会被 `UPDATE` / `DELETE` 的表。
