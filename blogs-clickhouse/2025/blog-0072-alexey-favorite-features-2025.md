# Alexey 眼中 2025 年最爱的 ClickHouse 功能

> 原文标题：Alexey's favorite features of 2025
> 原文链接：https://clickhouse.com/blog/alexey-favorite-features-2025
> 发布日期：2025-12-11
> 原文作者：Alexey Milovidov

---

## 核心要点

- 2025 年 ClickHouse 发了 **12 个版本**，合计 **277** 个新功能、**319** 项性能优化和 **1,051** 个 bug 修复。
- **轻量级更新**（25.7）用标准 `UPDATE` / `DELETE` 语法，底层只写极小的 patch part，不再重写整列；基准测试中声明式 UPDATE 相对经典 mutation 最多快 **1,000 倍**，与 PostgreSQL 对比批量更新最多快 **4,000 倍**。
- **数据湖**支持在 24.11 → 25.8 之间补齐了 REST / Polaris / Unity / Glue / Hive Metastore / OneLake 全系 catalog，以及分区裁剪、统计裁剪、Time Travel、位置删除、等值删除和写入能力。
- **文本索引**（25.9 实验、25.12 beta）在 **50 TB** 日志集上验证；**向量索引**在 25.8 正式 GA，支持 index-only 读取、fetch multiplier 和二进制量化，并新增可运行时调精度的 `QBit` 类型。
- **查询条件缓存**（25.3，默认开启）让重复 WHERE 条件变成临时索引，BlueSky 1 亿行数据上从 0.481 秒降到 0.037 秒。
- **Join 重排**（25.9）自动优化跨数十张表的 join 图，TPC-H 六表查询快约 **1,450 倍**、内存降约 **25 倍**；**惰性物化**（25.4）让 Amazon 评论查询从 219 秒降到 0.14 秒。

## 导读

又到年末，ClickHouse 在 2025 年发布了 12 个版本，Alexey Milovidov 挑出他个人最喜欢的几个功能做了一次盘点。主线很清晰：让 ClickHouse 从「只擅长追加写入的分析库」继续向通用数据库靠拢——标准 SQL 的 UPDATE/DELETE 有了可用的实现，数据湖从能读一张 Iceberg 表变成能接主流 catalog，全文检索和向量检索这两块长期欠账也在这一年补齐。每项功能他都给了实测数字，读者可以据此判断哪些值得升版本去试。读完这篇你能拿到一份 2025 年的功能地图，以及每个功能在哪个版本落地。

---

又是一年走到尽头，这意味着我们发布了 12 个版本，所以我想回顾一下自己最喜欢的几个功能。

2025 年的各个 ClickHouse 版本一共包含了 **277** 个新功能 🦃、**319** 项性能优化 ⏱ 和 **1,051** 个 bug 修复 🍄。

每个版本的发布博客都可以从下面的链接找到：
[25.1](https://clickhouse.com/blog/clickhouse-release-25-01)、[25.2](https://clickhouse.com/blog/clickhouse-release-25-02)、[25.3 LTS](https://clickhouse.com/blog/clickhouse-release-25-03)、[25.4](https://clickhouse.com/blog/clickhouse-release-25-04)、[25.5](https://clickhouse.com/blog/clickhouse-release-25-05)、[25.6](https://clickhouse.com/blog/clickhouse-release-25-06)、[25.7](https://clickhouse.com/blog/clickhouse-release-25-07)、[25.8 LTS](https://clickhouse.com/blog/clickhouse-release-25-08)、[25.9](https://clickhouse.com/blog/clickhouse-release-25-09)、[25.10](https://clickhouse.com/blog/clickhouse-release-25-10)、[25.11](https://clickhouse.com/blog/clickhouse-release-25-11)

25.12 的发布博客会在 2026 年初发布。

## 新贡献者

特别欢迎 2025 年所有的新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是今年新贡献者的名字：

0xgouda, AbdAlRahman Gad, Agusti Bau, Ahmed Gouda, Albert Chae, Aleksandr Mikhnenko, Aleksei Bashkeev, Aleksei Shadrunov, Alex Bakharew, Alex Shchetkov, Alexander Grueneberg, Alexei Fedotov, Alon Tal, Aly Kafoury, Amol Saini, Andrey Nehaychik, Andrey Volkov, Andrian Iliev, Animesh, Animesh Bilthare, Antony Southworth, Arnaud Briche, Artem Yurov, Austin Bonander, Bulat Sharipov, Casey Leask, ChaiAndCode, Cheryl Tuquib, Cheuk Fung Keith (Chuck) Chow, Chris Crane, Christian Endres, Colerar, Damian Maslanka, Dan Checkoway, Danylo Osipchuk, Dasha Wessely, David E. Wheeler, David K, DeanNeaht, Delyan Kratunov, Denis, Denis K, Denny [DBA at Innervate], Didier Franc, Diskein, Dmitry Novikov, Dmitry Prokofyev, Dmitry Uvarov, Dominic Tran, Drew Davis, Dylan, Elmi Ahmadov, Engel Danila, Evgenii Leko, Felix Mueller, Fellipe Fernandes, Fgrtue, Filin Maxim, Filipp Abapolov, Frank Rosner, GEFFARD Quentin, Gamezardashvili George, Garrett Thomas, George Larionov, Giampaolo Capelli, Grant Holly, Greg Maher, Grigory Korolev, Guang, Guang Zhao, H0uston, Hans Krutzer, Harish Subramanian, Himanshu Pandey, Huanlin Xiao, HumanUser, Ilya Kataev, Ilya fanyShu, Isak Ellmer, Ivan Nesterov, Jan Rada, Jason Wong, Jesse Grodman, Jia Xu, Jimmy Aguilar Mena, Joel Höner, John Doe, John Zila, Jony Mohajan, Josh, Joshie, Juan A. Pedreira, Julian Meyers, Julian Virguez, Kai Zhu, Kaviraj, Kaviraj Kanagaraj, Ken LaPorte, Kenny Sun, Konstantin Dorichev, KovalevDima, Krishna Mannem, Kunal Gupta, Kyamran, Leo Qu, Lin Zhong, Lonny Kapelushnik, Lucas Pelecq, Lucas Ricoy, Luke Gannon, László Várady, Manish Gill, Manuel, Manuel Raimann, Mark Roberts, Marta Paes, Maruth Goyal, Max Justus Spransy, Melvyn Peignon, Michael Anastasakis, Michael Ryan Dempsey, Michal Simon, Mikhail Kuzmin, Mikhail Tiukavkin, Mishmish Dev, Mithun P, Mohammad Lareb Zafar, Mojtaba Ghahari, Muzammil Abdul Rehman, NamHoaiNguyen, Narasimha Pakeer, Neerav, Nick, Nihal Z., Nihal Z. Miaji, Nikita Vaniasin, Nikolai Ryzhov, Nikolay Govorov, NilSper, Nils Sperling, Oleg Doronin, Olli Draese, Onkar Deshpande, ParvezAhamad Kazi, Patrick Galbraith, Paul Lamb, Pavel Shutsin, Pete Hampton, Philip Dubé, Q3Master, Rafael Roquetto, Rajakavitha Kodhandapani, Raphaël Thériault, Raufs Dunamalijevs, Renat Bilalov, RinChanNOWWW, Rishabh Bhardwaj, Roman Lomonosov, Ronald Wind, Roy Kim, RuS2m, Rui Zhang, Sachin Singh, Sadra Barikbin, Sahith Vibudhi, Saif Ullah, Saksham10-11, Sam Radovich, Samay Sharma, Sameer Tamsekar, San Tran, Sante Allegrini, Saurav Tiwary, Sav, Sergey, Sergey Lokhmatikov, Sergio de Cristofaro, Shahbaz Aamir, Shakhaev Kyamran, Shankar Iyer, Shaohua Wang, Shiv, Shivji Kumar Jha, Shreyas Ganesh, Shruti Jain, Somrat Dutta, Spencer Torres, Stephen Chi, Sumit, Surya Kant Ranjan, Tanin Na Nakorn, Tanner Bruce, Taras Polishchuk, Tariq Almawash, Todd Dawson, Todd Yocum, Tom Quist, Vallish, Vico.Wu, Ville Ojamo, Vlad Buyval, Vladimir Baikov, Vladimir Zhirov, Vladislav Gnezdilov, Vrishab V Srivatsa, Wudidapaopao, Xander Garbett, Xiaozhe Yu, Yanghong Zhong, YjyJeff, Yunchi Pang, Yutong Xiao, Zacharias Knudsen, Zakhar Kravchuk, Zicong Qu, Zypperia, abashkeev, ackingliu, albertchae, alburthoffman, alistairjevans, andrei tinikov, arf42, c-end, caicre, chhetripradeep, cjw, codeworse, copilot-swe-agent[bot], craigfinnelly, cuiyanxiang, dakang, ddavid, demko, dollaransh17, dorki, e-mhui, f.abapolov, f2quantum, felipeagfranceschini, fhw12345, flozdra, flyaways, franz101, garrettthomas, gvoelfin, haowenfeng, haoyangqian, harishisnow, heymind, inv2004, jemmix, jitendra1411, jonymohajanGmail, jskong1124, kirillgarbar, krzaq, lan, lomik, luxczhang, mekpro, mkalfon, mlorek, morsapaes, neeravsalaria, nihalzp, ollidraese, otlxm, pheepa, polako, pranav mehta, r-a-sattarov, rajatmohan22, randomizedcoder dave.seddon.ca@gmail.com, restrry, rickykwokmeraki, rienath, romainsalles, roykim98, samay-sharma, saurabhojha, sdairs, shanfengp, shruti-jain11, sinfillo, somrat.dutta, somratdutta, ssive7b, sunningli, talmawash, tdufour, tiwarysaurav, tombo, travis, wake-up-neo, wh201906, wujianchao5, xander, xiaohuanlin, xin.yan, yahoNanJing, yangjiang, yanglongwei, yangzhong, yawnt, ylw510, zicongqu, zlareb1, zouyunhe, |2ustam, Андрей Курганский, Артем Юров, 思维

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

我最近在 ClickHouse 旧金山 meetup 上分享了自己最喜欢的这些功能，你也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-meetupsf-3/top_features/#23)。

下面是今年的我最喜欢的功能。

## 轻量级更新

在规模化场景下使用标准 SQL UPDATE 语句（也就是轻量级更新）的能力，是在 [ClickHouse 25.7](https://clickhouse.com/blog/clickhouse-release-25-07#lightweight-updates) 中引入的。

> 演讲视频：[Watch on YouTube](https://www.youtube.com/watch?v=E65dBI495PE)

它们由[轻量级 patch part 机制](https://clickhouse.com/docs/sql-reference/statements/update)驱动。与重写整列的经典 mutation 不同，这些更新只写入极小的「patch part」，几乎瞬间就能插入，对查询性能的影响也极小。

如果我们想更新某一行，现在可以这样写查询：

```sql
UPDATE orders
SET discount = 0.2
WHERE quantity >= 40;
```

在底层，ClickHouse 会插入一个紧凑的 patch part，在 merge 期间对 data part 打补丁，**只应用发生变化的数据**。

![Blog-release-25.7.001.png](https://clickhouse.com/uploads/Blog_release_25_7_001_d9f45d41b0.png)

merge 本来就在后台运行，现在它们还会应用 patch part，在合并 part 的过程中高效地更新基础数据。

更新是立刻可见的——尚未合并的 patch part 会被匹配并单独应用，作用对象是每个数据流中每个数据范围，精准而定向，从而确保更新被正确应用，同时不破坏并行性：

![Blog-release-25.7.002.png](https://clickhouse.com/uploads/Blog_release_25_7_002_ec850c7205.png)

同样，你可以用标准 SQL 语法删除数据：

```sql
DELETE FROM orders
WHERE order_id = 1001
AND item_id = 'mouse';
```

ClickHouse 会创建一个 patch part，为被删除的行设置 `_row_exists = 0`。这些行会在下一次后台 merge 时被丢弃。

关于这个功能的更多细节可以阅读 [ClickHouse 25.7 发布博客](https://clickhouse.com/blog/clickhouse-release-25-07#lightweight-updates)。如果你想更深入，可以看 Tom Schreiber 关于 ClickHouse 快速 UPDATE 的三篇系列文章：

* [第 1 篇：专用引擎](https://clickhouse.com/blog/updates-in-clickhouse-1-purpose-built-engines)
  了解 ClickHouse 如何通过基于插入的引擎（如 ReplacingMergeTree、CollapsingMergeTree 和 CoalescingMergeTree）绕开缓慢的行级更新。
* [第 2 篇：声明式 SQL 风格的 UPDATE](https://clickhouse.com/blog/updates-in-clickhouse-2-sql-style-updates)
  探索我们如何借助 patch part，以极小的开销把标准 UPDATE 语法带到 ClickHouse。
* [第 3 篇：基准测试](https://clickhouse.com/blog/updates-in-clickhouse-3-benchmarks)
  看看它到底有多快。我们对每种方案都做了基准测试，包括声明式 UPDATE，最高实现 1,000 倍加速。
* [附加篇：ClickHouse vs PostgreSQL](https://clickhouse.com/blog/update-performance-clickhouse-vs-postgresql)
  我们在相同硬件、数据对齐的条件下，把 ClickHouse 的新 SQL UPDATE 与 PostgreSQL 在点更新上正面对比，批量变更场景下最多快 4,000 倍。

{{< figure src="/images/posts/clickhouse/blog-0072-alexey-favorite-features-2025/01-flow.svg"
    caption="轻量级更新的写入路径：UPDATE 只落一个记录变更行的小 patch part，后台 merge 时应用到 data part，未合并的补丁在读取时即时对齐。" >}}

> 💡 **译注**：为什么非要引入 patch part，而不是直接在行上改？因为 ClickHouse 的列存布局把同一列的所有行连续放在一起，改一行意味着读出整列、改一个值、再写回整列——这就是经典 mutation 昂贵的根源，成本与列宽和数据量成正比，而不是与命中行数成正比。patch part 把「改哪几行」的记录与「原始列数据」分离，写入量与命中行数成正比，代价只是把合并推迟到本来就要做的后台 merge 里。这也是它能在「读时对齐未合并补丁」的同时不破坏并行扫描的原因。

## 数据湖支持

我们几年前就已经知道，像 Iceberg 和 Delta Lake 这样的开放表格式在数据生态中获得了显著的关注。

直接查询 Iceberg 的支持在 23.2 版本引入，但到 2024 年底，情况已经很清楚：要与这些表格式正确集成，完整的 catalog 层支持是必不可少的。

整个 2025 年，我们快速扩展了数据湖能力。年初支持 REST 和 Polaris catalog，到年底，ClickHouse 已经为主要 catalog 系统都加上了 database engine：

* [REST](https://clickhouse.com/docs/use-cases/data-lake/rest-catalog) 与 Polaris catalog（自 [24.12](https://clickhouse.com/blog/clickhouse-release-24-12#iceberg-rest-catalog-and-schema-evolution-support)）
* [Unity catalog](https://clickhouse.com/docs/use-cases/data-lake/unity-catalog)（自 [25.3](https://clickhouse.com/blog/clickhouse-release-25-03#aws-glue-and-unity-catalogs)）
* [Glue catalog](https://clickhouse.com/docs/use-cases/data-lake/glue-catalog)（自 [25.3](https://clickhouse.com/blog/clickhouse-release-25-03#aws-glue-and-unity-catalogs)）
* Hive Metastore catalog（自 [25.5](https://clickhouse.com/blog/clickhouse-release-25-05#hive-metastore-catalog-for-iceberg)）
* [Microsoft OneLake](https://clickhouse.com/docs/use-cases/data-lake/onelake-catalog)（自 [25.11](https://presentations.clickhouse.com/2025-release-25.11/#27)）

数据湖功能在 24.11 与 25.8 两个版本之间的变化是巨大的。下表展示了 ClickHouse 如何从最小的数据湖支持走到完整的功能覆盖：

| 功能 | ClickHouse 24.11 | ClickHouse 25.8 |
|---------|------------------|-----------------|
| Catalog（Unity、Rest catalog、Polaris 等） | ❌ | ✅ |
| 分区裁剪 | ❌ | ✅ |
| 基于统计的裁剪 | ❌ | ✅ |
| 缓存改进 | ❌ | ✅ |
| Schema Evolution | ❌ | ✅ |
| Time Travel | ❌ | ✅ |
| 内省（Introspection） | ❌ | ✅ |
| 位置删除（Positional Deletes） | ❌ | ✅ |
| 等值删除（Equality Deletes） | ❌ | ✅ |
| 写入支持 | ❌ | ✅ |

## 文本索引

ClickHouse 走向全文检索的旅程漫长而曲折。开发始于 2022 年，Harry Lee 和 Larry Luo 在 2023 年做出了原型。此后这个功能并没有连续推进——在接下来的几年里断断续续地进行。

最终，这个功能被完全重写，以达到可用于生产的状态。它在 [25.9 版本](https://clickhouse.com/blog/clickhouse-release-25-09#a-new-text-index)作为实验性功能引入，并将在 ClickHouse 25.12 中升级为 beta 状态。

文本索引可以像这样定义在表的某一列上：

```sql
CREATE TABLE hackernews
(
    `id` Int64,
    `deleted` Int64,
    `type` String,
    `by` String,
    `time` DateTime64(9),
    `text` String,
    `dead` Int64,
    `parent` Int64,
    `poll` Int64,
    `kids` Array(Int64),
    `url` String,
    `score` Int64,
    `title` String,
    `parts` Array(Int64),
    `descendants` Int64,
    INDEX inv_idx(text)
    TYPE text(tokenizer = 'splitByNonAlpha')
    GRANULARITY 128
)
ORDER BY time;
```

之后它就能加速使用以下文本函数的查询：

```sql
SELECT by, count()
FROM hackernews
WHERE hasToken(text, 'OpenAI')
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```sql
SELECT by, count()
FROM hackernews
WHERE hasAllTokens(text, ['OpenAI', 'Google'])
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

```sql
SELECT by, count()
FROM hackernews
WHERE hasAnyTokens(text, ['OpenAI', 'Google'])
GROUP BY ALL
ORDER BY count() DESC
LIMIT 10;
```

我们在一个 50 TB 的日志数据集上测试了文本索引，大规模下表现良好。下面的动画展示了不使用索引、使用 bloom filter 和使用文本索引三种方式执行同一个查询的对比：

> 演示视频：[在线播放](https://clickhouse.com/uploads/o11y_fts_aed2920d33.mp4)

下图展示了三种方式的相对性能：

![FTS Presentation.png](https://clickhouse.com/uploads/FTS_Presentation_74951aadb9.png)

## 向量索引

ClickHouse 中的向量搜索同样酝酿了多年。第一个实验版本早在 22.9 就出现了，归功于 Arthur Filatenkov、Vladimir Makarov、Danila Mishin、Nikita Vasilenko、Alexander Piachonkin、Nikita Evsiukov 和 Hakob Sagatelyan 的工作。

一年后的 23.8，Davit Vardanyan 集成了 USearch 库，为平台带来了更稳健的向量相似度能力。

真正的势头在这一年才起来。25.1 对向量索引做了显著的性能改进，由 Shankar Iyer、Robert Schulze 和 Michael Kolupaev 贡献。到 25.5，这个功能进入 beta 状态，新增了 prefiltering、postfiltering 和 rescoring——这些是生产用例的关键能力——由 Shankar Iyer 和 Robert Schulze 开发。

最后在 25.8，向量搜索正式 GA，带来了 index-only 读取、fetch multiplier 支持和二进制量化，性能与效率进一步提升。

在撰写本文时，唯一支持的近似搜索方法是 HNSW——一种流行且先进的近似向量搜索技术，基于层次化邻近图。我们可以像这样在一列上定义向量索引：

```sql
CREATE TABLE wikiEmbeddings (
  id Int32,
  title String,
  text String,
  url String,
  wiki_id Int32,
  views Float32,
  paragraph_id Int32,
  langs Int32,
  emb Array(Float32),
  INDEX emb_hnsw emb TYPE vector_similarity('hnsw', 'L2Distance', 768)
)
ORDER BY id;
```

然后就可以写一个用到该索引的查询：

```sql
WITH (SELECT emb FROM wikiEmbeddings WHERE id = 120356) AS lookup
SELECT id, title, text, url, L2Distance(emb, lookup) AS dist
FROM wikiEmbeddings
ORDER BY dist
LIMIT 3
FORMAT Vertical;
```

这个领域另一个有意思的进展是 Raufs Dunamalijevs 引入的 [QBit](https://clickhouse.com/blog/clickhouse-release-25-10#qbit-data-type)，它是一种用于向量嵌入的数据类型，可以在运行时调节搜索精度。

我们可以创建一个使用该类型的列：

```sql
CREATE TABLE vectors (
    id UInt64, name String, ...
    vec QBit(BFloat16, 1536)
) ORDER BY ();
```

在查询时，我们指定取多少个（最高有效）位：

```sql
SELECT id, name FROM vectors
ORDER BY L2DistanceTransposed(vector, target, 10)
LIMIT 10;
```

## 查询条件缓存

[查询条件缓存](https://clickhouse.com/blog/introducing-the-clickhouse-query-condition-cache)在 ClickHouse 25.3 中引入，它让 ClickHouse 记住 data part 中哪些 granule 范围满足 WHERE 子句的条件，并把这份信息当作临时索引，供后续查询复用。

> 演讲视频：[Watch on YouTube](https://www.youtube.com/watch?v=MG15Ioq708E)

这让它对真实负载很有价值，比如仪表盘、告警或交互式分析——这些场景会针对同一份数据或持续增长的数据反复执行相同的过滤条件（WHERE 条件），可观测性场景尤其如此。

这个缓存[默认开启](https://clickhouse.com/docs/operations/settings/settings#use_query_condition_cache)，在我们的实验中，它带来了数量级的查询性能提升。

我们在一个 1 亿行的 BlueSky 数据集上，分别在有和没有查询条件缓存的情况下执行了下面的查询：

```sql
SELECT count()
FROM bluesky
WHERE
    data.kind = 'commit'
    AND data.commit.operation = 'create'
    AND data.commit.collection = 'app.bsky.feed.post'
    AND data.commit.record.text LIKE '%????%'
```

第一次运行时查询耗时 0.481 秒，但在开启查询条件缓存后，后续运行只需约 0.037 秒，快了 10 倍以上。

## Join 重排

[ClickHouse 25.9](https://clickhouse.com/blog/clickhouse-release-25-09#join-reordering) 为许多 ClickHouse 用户带来了期待已久的功能——自动全局 join 重排。

ClickHouse 现在可以重排横跨数十张表的复杂 join 图，覆盖最常见的 join 类型（inner、left outer、right outer、cross、semi 和 anti）。自动全局 join 重排利用了「两张以上表之间的 join 具有[结合性](https://en.wikipedia.org/wiki/Associative_property)」这一事实。

两个新设置控制全局 join 重排：

* [query_plan_optimize_join_order_limit](https://clickhouse.com/docs/operations/settings/settings#query_plan_optimize_join_order_limit)——取值是应用重排的最大表数。
* [allow_statistics_optimize](https://clickhouse.com/docs/operations/settings/settings#allow_statistics_optimize)——允许使用统计信息来优化 join 顺序

我们在 TPC-H join 基准中一个连接六张表的查询上测试了这个功能。该查询比之前快约 1,450 倍，内存占用减少约 25 倍。

更多关于 join 重排的内容可以阅读 [25.9 发布博客](https://clickhouse.com/blog/clickhouse-release-25-09#join-reordering)。

## 惰性读取 / 惰性物化

ClickHouse [25.4](https://clickhouse.com/blog/clickhouse-release-25-04#lazy-materialization) 引入了[惰性物化](https://clickhouse.com/blog/clickhouse-gets-lazier-and-faster-introducing-lazy-materialization)。这意味着我们不再直接读取某一列的数据，而是先记录「应该读哪些数据」的信息，只在真正需要时才读取。

列的取值可以被携带、被过滤，但在查询流水线的最后阶段之前不会参与计算。

> 演讲视频：[Watch on YouTube](https://www.youtube.com/watch?v=xoYUHT_ISOU)

我们在一个查询上试验了这个功能，该查询要找出「有用投票数」最高的 Amazon 评论，返回前 3 条的标题、摘要和全文。

```sql
SELECT helpful_votes, product_title, review_headline, review_body
FROM amazon.amazon_reviews
ORDER BY helpful_votes DESC
LIMIT 3
FORMAT Null;
```

没有惰性物化时，这个查询耗时 219 秒。开启惰性物化后，它耗时 0.14 秒。这是 1,576 倍的加速，同时还少用了 40 倍的 I/O 和 300 倍的内存。

---

## 总结

- **更新的语义补齐是 2025 年最大的变化**：标准 `UPDATE` / `DELETE` 落地（25.7），配合 1,000 倍级的基准提升，让「需要修改历史数据」不再是 ClickHouse 的结构性短板。
- **检索能力双线补齐**：文本索引从 25.9 的实验性走向 25.12 的 beta，向量索引在 25.8 正式 GA；做全文或语义搜索不必再外挂一套系统。
- **优化器变聪明了**：join 重排（25.9）、惰性物化（25.4）、查询条件缓存（25.3）三项叠加，实际收益常常比换硬件更划算——尤其查询条件缓存默认开启，升级即得。
- **数据湖的判据是 catalog，不是格式**：能读 Iceberg 文件只是起点，接上 Unity / Glue / Polaris / OneLake 这些 catalog 才算真正可运维。
- 容易踩的坑：轻量级更新依赖后台 merge 才最终落盘，未合并的补丁要在读取时对齐，因此不要指望它替代批量重写；patch part 数量过多时仍会拖慢查询，需要关注 part 的合并节奏。
- 一句话：2025 年的 ClickHouse 在「能改、能搜、能连数据湖、能自己优化」四条线上同时前进，而这些能力几乎都是增量的，不需要用户改动既有表结构。
