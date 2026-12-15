# JSONBench 回归，ClickHouse 依旧领先

> 原文标题：JSONBench is back, and ClickHouse still leads
> 原文链接：https://clickhouse.com/blog/jsonbench-is-back-clickhouse-still-leads
> 发布日期：2026-11-16

---

## 核心要点

- 开源 JSON 基准 [JSONBench](https://benchmark.clickhouse.com/json/) 从最初 **5 个引擎**扩展到 **27 个引擎**，新增 OpenSearch、Apache Doris、Databend、SingleStore、SQLite、Umbra 等。
- 十亿条 Bluesky 文档的同一组聚合查询，在相同机型上 **ClickHouse 冷跑 661 ms，MongoDB 32 分 26 秒**。
- 首轮上榜的 5 个系统（ClickHouse、MongoDB、Elasticsearch、DuckDB、PostgreSQL）用更新版本与配置重测，ClickHouse 仍然领先。
- 从首发至今，ClickHouse 原生 JSON 类型累计合入 **178 项改动**：更快的读取与更低内存、JSON 字段名与字段值上的新索引、Parquet 直接读 JSON、以及不重写历史数据也能加类型提示（type hint）。
- 榜单分数是 JSONBench 的**综合评分**（cold/hot 查询时长 + 加载时间 + 存储体积），不是查询耗时倍数，失败查询和未完成加载都会受罚。
- 基准的数据、查询、配置与结果全部公开，任何人可以复现、也可以把自己系统加进去。

## 导读

JSONBench 2025 年 1 月首次发布时只有五个参赛者，那时 ClickHouse 的结论是「比文档数据库快上千倍」。将近两年过去，竞品有足够时间追赶，于是 ClickHouse 创始人 Alexey Milovidov 重启了这个基准，把参赛引擎从 5 个扩到 27 个，并用新版本重测老选手。这篇文章给出的答案没变：在十亿文档规模上，ClickHouse 仍居首位。读完之后你能知道这个结论是怎么测出来的、综合评分怎么算、以及为什么它能站得住——以及 ClickHouse 自己在这两年里改了什么。

---

## TL;DR

[JSONBench](https://benchmark.clickhouse.com/json/) 从五个引擎长到了 27 个。首秀将近两年之后，在相同硬件上进行的十亿文档对比中，ClickHouse 仍然领先。你可以运行这个开源基准、复现结果，或者把自己的系统加进去。

JSON 是现代系统处理半结构化和非结构化数据的通用语，从日志与可观测性，到实时流处理、移动应用存储和机器学习流水线，背后都有它。

像 MongoDB 这样的文档数据库让上手 JSON 变得容易。服务器跑起来之后，你插入文档时不需要预先声明字段或类型。文档之间也不必结构一致。起步阶段确实简单得让人耳目一新。

```text
# Connect to the local MongoDB server
mongosh

/* Create a collection */
db.createCollection("bluesky");

/* Insert JSON documents */
db.bluesky.insertMany([
  {"id":1,"author":"Tom","text":"I like pretzels 🥨"},
  {"id":2,"author":"Mark","text":"I like coffee ☕️"}
]);
```

ClickHouse 也能做到。建一张只带一个 JSON 列的表，就可以在文档到达时直接写入，无论其结构如何，都不必预先定义里面的字段。

```text
# Connect to the local ClickHouse server
clickhouse client

/* Create a table with a JSON column */
CREATE TABLE bluesky (data JSON);

/* Insert JSON documents */
INSERT INTO bluesky FORMAT JSONAsObject
[
  {"id":1,"author":"Tom","text":"I like pretzels 🥨"},
  {"id":2,"author":"Mark","text":"I like coffee ☕️"}
];
```

最初的几条文档很容易。接下来，我们就在 MongoDB 和 ClickHouse 上各跑一次覆盖十亿条文档的聚合。

## JSONBench：十亿文档测试

下面这条查询来自 [JSONBench](https://benchmark.clickhouse.com/json/)，也就是我们那个针对 JSON 分析的开源基准。

这个测试用的是真实的 [Bluesky](https://bsky.app/) 事件，保留其原始的嵌套 JSON 结构，而不是上面那种简化过的帖子。每条文档代表一个事件，比如 `post`、`like` 或 `repost`。我们要数的是哪类事件出现得最多。

对应的 MongoDB 查询：

```javascript
db.bluesky.aggregate([
  {$group: {_id: "$commit.collection", count: {$sum: 1}}},
  {$sort: {count: -1}}
]);
```

ClickHouse 查询：

```sql
SELECT data.commit.collection AS event, count() AS count
FROM bluesky
GROUP BY event
ORDER BY count DESC;
```

结果是一张事件类型及其数量的列表，按出现次数从多到少排列。

```text
event                      count
app.bsky.feed.like          …
app.bsky.graph.follow       …
app.bsky.feed.post          …
…                           …
```

ClickHouse 冷跑 **661 ms** 返回结果。MongoDB 需要 **32 分 26 秒**。两者跑在相同机型上，用的是[公开的基准配置](https://github.com/ClickHouse/ClickBench/tree/main/json)。热跑成绩在图中并列展示。

> 📊 **图表**：Aggregating one billion JSON documents（原文此处为内嵌交互式图表，可前往 [JSONBench](https://benchmark.clickhouse.com/json/) 查看实时版本）

ClickHouse 把原生的列式存储、压缩与并行查询引擎[带到了](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse) JSON 上。文档保留其灵活性，而查询则受益于[只读取和处理它需要的字段](https://clickhouse.com/blog/json-data-type-gets-even-better)。

> 💡 **译注**：661 ms 对 32 分 26 秒这种量级的差距，原因不是「ClickHouse 的 CPU 更快」，而是**读取模式完全不同**。MongoDB 要把每条文档的 JSON 解出来、逐条过 `commit.collection`；ClickHouse 的 JSON 类型在写入时就把每条路径拆成了独立子列，聚合时只需要读 `commit.collection` 这一列的编码块——扫描的数据量少了几个数量级，压缩率的差别又在此基础上再放大一次。这也是为什么换硬件改变不了这个比例，只有换存储模型才能。

## JSONBench 起初只有五个系统

我们在 2025 年 1 月[推出](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql) JSONBench，当时只有五个系统：**ClickHouse**、**MongoDB**、**Elasticsearch**、**DuckDB** 和 **PostgreSQL**。每个系统都在同一份 Bluesky 数据上、针对五条分析查询做了测试。

在最初的对比中，ClickHouse 在查询性能和存储效率上稳定胜过所有被测的 JSON 数据存储。分析查询的加速比达到数千倍，而[存储的 JSON 甚至比压缩后的源文件还小](https://clickhouse.com/blog/json-bench-clickhouse-vs-mongodb-elasticsearch-duckdb-postgresql#storage-sizes-with-the-best-possible-compression)。

图表使用 JSONBench 的[综合评分](https://github.com/ClickHouse/ClickBench/blob/main/README.md#results-usage-and-scoreboards)，它把冷跑与热跑的查询时长、加载时间、存储体积综合在一起。分数越低越好。历史图表用今天的算法套在当初的测量值上，但因为当时没有记录加载时间，这一项被略去了。

> 📊 **图表**：JSONBench at one billion documents · January 2025（原文为内嵌交互式图表）

## 将近两年后：27 个系统，ClickHouse 仍然领先

竞争对手有将近两年时间去追赶。ClickHouse 的发明者 Alexey Milovidov 现在重启了 JSONBench，合并了社区贡献并加入了更多系统。最初的五个系统用更新的版本和配置重新测过。在他们那组十亿文档的对比中，ClickHouse 仍然领先。

> 📊 **图表**：JSONBench at one billion documents · Almost two years later（原文为内嵌交互式图表）

参赛范围从五个系统扩到了[27 个数据库引擎](https://github.com/ClickHouse/ClickBench/blob/main/json/data.generated.js)，包括 **OpenSearch**、**Apache Doris**、**Databend**、**SingleStore**、**SQLite** 和 **Umbra**。下图展示的是其中 14 个在相同机型上有十亿文档成绩的条目。ClickHouse 在这个更大的对比里同样领先。

> 📊 **图表**：JSONBench at one billion documents（原文为内嵌交互式图表）

现在的图表展示的是以 ClickHouse = 1.0 为基准的综合评分。分数越低越好。这些是基准评分，不是查询耗时倍数；失败的查询和未完成的加载都会被扣分。

## 我们也没有原地踏步

自 JSONBench 首发起，我们为 ClickHouse 原生 JSON 类型合入了 [178 项改动](https://pastila.nl/?cafebabe/cdb762cca05d3a72cd2415eef55c9853.md#Rggd4nKl5Ipp61CruvsSqQ==GCM)，涵盖性能提升、新功能和修复。

其中包括更快的读取和更低的内存占用、[JSON 字段名](https://github.com/ClickHouse/ClickHouse/pull/98886)与[字段值](https://github.com/ClickHouse/ClickHouse/pull/100730)上的新索引、[Parquet](https://github.com/ClickHouse/ClickHouse/pull/79649) 中对 JSON 的直接支持，以及[添加类型提示](https://github.com/ClickHouse/ClickHouse/pull/122711)而不必重写历史数据的能力。

下图里黄色是 JSON 相关的 pull request，灰色是支撑它的 [Dynamic](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#building-block-2---dynamic-type) 类型上的工作。当某个 JSON 字段在不同文档里装着不同类型的值时，Dynamic 负责保留其原始类型。

> 📊 **图表**：JSON development since JSONBench（原文为内嵌交互式图表）

而且我们还没做完。[JSON 汇总 issue](https://github.com/ClickHouse/ClickHouse/issues/68428) 记录着正在进行的工作，也欢迎提交功能需求。

JSONBench 现在也是我们 [Versions Benchmark](https://benchmark.clickhouse.com/versions/#version=-&dataset=+jsonbench&metric=hot&queries=-) 的一部分，你可以在那里跟踪各个版本之间 JSON 查询性能的变化。

## 运行 JSONBench，加入你的系统

JSONBench 是一个开源基准，[数据、查询、配置和结果全部公开](https://github.com/ClickHouse/ClickBench/tree/main/json)。你可以复现测量结果、查看每个系统是怎么被测的，也可以贡献改进。

如果你知道某个系统本可以表现更好，就提交一份更好的配置或查询。如果你的数据库不在榜上，就把它加进去。厂商和社区贡献者都欢迎。

## ClickHouse 速度下的 JSON 灵活性

JSON 是日志、事件、应用和机器学习流水线的通用语。ClickHouse 把「文档按原样到达就能存」的灵活性与规模化下的快速分析和高效存储结合在一起。这让人类和 agent 有一个共同的分析引擎，用来支撑他们构建的应用、观测的系统和调查的安全事件。

---

## 总结

- **结论未变，但这次更可信**：从 5 个引擎扩到 27 个、老选手全部用新版本重测之后，ClickHouse 在十亿文档规模上仍然第一，说明 2025 年那轮结论不是「选错了对手」。
- **差距的机制是存储模型，不是硬件**：661 ms 对 32 分 26 秒来自「只读一列」对「逐文档解 JSON」，同机型对比排除了算力因素。
- **看分要看综合评分**：JSONBench 的分数混合了冷热查询、加载时间和存储体积，且对失败查询、未完成加载扣分——所以它衡量的是「能不能用」，而不是「单条查询多快」。
- **两年 178 项改动**：JSON 字段名/值索引、Parquet 原生读 JSON、不重写历史数据就能加类型提示，这些是让「通用 JSON 列」在真实负载里可用的关键拼图。
- **可复现是这类基准的价值所在**：数据、查询、配置公开，允许竞品提交更优配置，也允许新引擎随时上榜——这让「领先」这个说法有了被推翻的通道。
- 一句话：JSON 的灵活性不再需要用分析性能来换，这是 JSONBench 想证明的核心命题。
