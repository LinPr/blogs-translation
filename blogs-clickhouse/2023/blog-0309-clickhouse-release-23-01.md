# ClickHouse 23.1 发布

> 原文标题：ClickHouse Release 23.1
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-01
> 发布日期：2023-01-30

---

## 核心要点

- 23.1 是 23.x 系列的首个版本，共 **17** 项新特性、**17** 项性能优化、**78** 个 bug 修复。
- **倒排全文索引**（Inverted Index）以实验特性加入，作为跳数索引使用，可加速 `multiSearchAny`、`hasToken` 以及 `LIKE`/`IN`/`==` 的 token 匹配，官方示例中扫描行数从 3395 万降到 607 万。
- **参数化视图**允许在查询时传入参数（如 `{text:String}`），同一视图可服务任意关键词搜索，不必为每个条件各建一个视图。
- **查询结果缓存**（Query Result Cache）随 23.1 引入，`SELECT` 可带 TTL，同一个查询在 TTL 内只计算一次；这是非事务一致的缓存，底层数据变化不会让缓存条目失效。
- 倒排索引不存储 term 位置，因此不支持短语匹配与 `multiSearchAllPositions` 优化，也没有相关性打分。

## 导读

这是 23.1 的发布说明。三个头条特性都在回答同一个问题：怎么让 ClickHouse 在「文本检索」这类过去不属于它强项的工作上更实用。倒排索引把 token 匹配从全表扫描变成索引裁剪；参数化视图让视图从「写死的查询」变成「可复用的模板」；查询结果缓存则直接跳过重复计算。文章对每一项都给了可执行的示例与 EXPLAIN 输出，也明确标出了实验特性的边界——比如没有位置信息、没有相关性打分。读完之后你能判断哪些场景可以立刻受益，哪些还是别急着替换搜索引擎。

---

![23.1 Release Post.png](https://clickhouse.com/uploads/23_1_Release_Post_9b8030390c.png)

新年到了！同时也是 ClickHouse 的新版本。我们很高兴推出 23.x 系列的第一个版本：23.1。

和往常一样，我们举办了 ClickHouse 社区电话会议，讲解这个版本、做了现场演示并回答了大家的问题。

请留意 23.2 发布网络研讨会的公告。另外，如果你想更深入了解 ClickHouse 基础，看看这些即将开始的培训：

* [ClickHouse Workshop（太平洋时间上午 11 点）——2 月 1 日和 2 日](https://clickhouse.com/company/events/2023-02-01-clickhouse-workshop)
* [ClickHouse Cloud Onboarding（格林尼治时间下午 3 点）——2 月 8 日](https://clickhouse.com/company/events/2023-02-08-clickhouse-onboarding-workshop)

<iframe width="764" height="430" src="https://www.youtube.com/embed/zYSZXBnTMSE" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## 发布摘要

- 17 项新特性。
- 17 项性能优化。
- 78 个 bug 修复。

当然，还有大量性能改进。

如果这还不足以让你想试一试，看看这些头条条目：

## 倒排全文索引——Larry Luo、Harry Lee

是的，你没看错。在这个版本里，我们为 ClickHouse 加入了倒排索引的实验性支持，作为数据跳过索引（data-skipping index）使用。虽然这不会让 ClickHouse 变成完整的搜索引擎，但它为提升特定 token 查询的性能带来了不少有趣的可能性。如果你的数据集里有大段文本、并且要在上面做 token 匹配，这个特性就是为你准备的。

这个索引可以用来加速任何做 token 匹配的 String 函数，具体是 [multiSearchAny](https://clickhouse.com/docs/en/sql-reference/functions/string-search-functions/#multisearchanyhaystack-needle1-needle2--needlen) 和 [hasToken]()。这应该能让你构造出相当复杂的布尔条件，如下所示。此外，`LIKE`、`IN` 和 `==` 这些等值运算符也都受益，即：

```sql
SELECT * from tab WHERE s == 'Hello World';
SELECT * from tab WHERE s IN ('Hello', 'World');
SELECT * from tab WHERE s LIKE '%Hello%';
```

演示这个特性最简单的方式是用一份文本量够大的数据集。还有什么比我们最爱的 Hacker News 数据更合适？

看这个在我们的 [sql.clickhouse.com](https://sql.clickhouse.com?query_id=VWNMT1VWGJACNVNNPZYMFD) 环境里、找出所有提到 ClickHouse 的帖子随时间变化的查询：

```
SELECT
    toYYYYMM(toDateTime(time)) AS monthYear,
    bar(count(), 0, 120, 20) AS count
FROM hackernews
WHERE (text ILIKE '%ClickHouse%')
GROUP BY monthYear
ORDER BY monthYear ASC

│    201910 │ ▊                    │
│    201911 │ ██▊                  │
│    201912 │ █▎                   │
│    202001 │ ███████████▏         │
│    202002 │ ██████               │
│    202003 │ ███████████▌         │
│    202004 │ ███████▏             │
│    202005 │ █████▋               │
│    202006 │ █████▊               │
│    202007 │ ███████▎             │
│    202008 │ ███▌                 │
│    202009 │ ██▊                  │
│    202010 │ ████▌                │
│    202011 │ ████▋                │
│    202012 │ ███▏                 │
│    202101 │ ██▊                  │
│    202102 │ ████████▎            │
│    202103 │ ████████████▏        │
│    202104 │ ██▌                  │
│    202105 │ ████████████▏        │
│    202106 │ ██▏                  │
│    202107 │ ████▏                │
│    202108 │ ████                 │
│    202109 │ ████████████████▎    │
│    202110 │ ████████████████████ │
│    202111 │ ███████████▌         │
│    202112 │ ███████████▏         │
│    202201 │ ██████▊              │
│    202202 │ ███████              │
│    202203 │ ████▊                │
│    202204 │ █████████▋           │
│    202205 │ █████████████        │
│    202206 │ █████████████▊       │
│    202207 │ ████████████▌        │
│    202208 │ ██████▊              │
│    202209 │ █████████▊           │
│    202210 │ ████████████████████ │
│    202211 │ ██████▏              │
│    202212 │ █▋                   │
└───────────┴──────────────────────┘

67 rows in set. Elapsed: 0.561 sec. Processed 33.95 million rows, 11.62 GB (60.53 million rows/s., 20.72 GB/s.)
```

除了我们越来越有新闻价值这件事之外，注意这里的耗时。尽管已经很快，这个查询在当前形态下需要对整个文档集做线性扫描。我们可以用跳过索引的常规语法，把倒排索引加到 text 和 title 字段上：

```sql
ALTER TABLE hackernews ADD INDEX inv_idx(text) TYPE inverted;
ALTER TABLE hackernews MATERIALIZE INDEX inv_idx;
```

```sql
SELECT
    toYYYYMM(toDateTime(time)) AS monthYear,
    bar(count(), 0, 120, 20) AS count
FROM hackernews_indexed
WHERE multiSearchAny(text, ['ClickHouse', 'Clickhouse', 'clickHouse', 'clickhouse'])
GROUP BY monthYear
ORDER BY monthYear ASC

│    202210 │ ████████████████████ │
│    202211 │ ██████▏              │
│    202212 │ █▋                   │
└───────────┴──────────────────────┘

72 rows in set. Elapsed: 0.285 sec. Processed 6.07 million rows, 2.18 GB (21.27 million rows/s., 7.65 GB/s.)
```

要检查索引是否被使用，可以在查询前面加上 `EXPLAIN indexes=`，即：

```sql
EXPLAIN indexes = 1
SELECT
    toYYYYMM(toDateTime(time)) AS monthYear,
    bar(count(), 0, 120, 20) AS count
FROM hackernews_indexed
WHERE text LIKE '%clickhouse%'
GROUP BY monthYear
ORDER BY monthYear ASC

┌─explain──────────────────────────────────────────────────────┐
│ Expression ((Projection + Before ORDER BY [lifted up part])) │
│   Sorting (Sorting for ORDER BY)                             │
│     Expression (Before ORDER BY)                             │
│       Aggregating                                            │
│         Expression (Before GROUP BY)                         │
│           ReadFromMergeTree (default.hackernews_indexed)     │
│           Indexes:                                           │
│             PrimaryKey                                       │
│               Condition: true                                │
│               Parts: 1/1                                     │
│               Granules: 4150/4150                            │
│             Skip                                             │
│               Name: inv_idx                                  │
│               Description: inverted GRANULARITY 1            │
│               Parts: 1/1                                     │
│               Granules: 4150/4150                            │
└──────────────────────────────────────────────────────────────┘
```

一些限制（毕竟它还是实验性的）：

- 我们的倒排列表（postings）不存储 term 的位置，因此无法做短语匹配，也无法优化 [multisearchallpositions](https://clickhouse.com/docs/en/sql-reference/functions/string-search-functions/#multisearchallpositions) 这类函数。
- 我们没有相关性计算——要做到这一点，需要持久化 term 统计信息，这在第一轮迭代中被认为超出范围。目前这个索引纯粹用于加速匹配。
- 文本要么按空白切分成 token，要么在你需要子串匹配时使用[可配置的 n-gram 长度](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/invertedindexes/)。文本处理不可配置，因此这个特性无法与 Lucene 这类自然语言引擎相比。

总结一下：如果你需要加速简单的 token 匹配，这个特性就是为你准备的。你可能会问「那日志数据呢？」我们会在[可观测性系列]()的后续文章里讨论。

如果你需要相关性功能以及更细腻的文本匹配（例如电商场景），那也许还别急着换掉你的搜索引擎……但请保持关注；我们预期这个特性在未来几个版本里会持续改进，而 ClickHouse 的变化很快 :)

我们预计很多人会好奇这个特性是怎么实现的。请期待很快会有一篇讲内部实现的后续博客。

{{< figure src="/images/posts/clickhouse/blog-0309-clickhouse-release-23-01/01-inverted-index.svg" caption="倒排索引作为跳数索引的工作方式：查询先由索引把 granule 裁剪到候选集，再只对候选 granule 做文本匹配，省掉全表线性扫描。" >}}

> 💡 **译注**：把倒排索引做成「跳数索引」而不是独立索引结构，是这里最关键的设计选择。ClickHouse 的数据天然按 granule（默认 8192 行）组织，跳数索引的契约就是「告诉我哪些 granule 不可能命中」，于是倒排索引只需要回答「某个 token 出现在哪些 granule 里」，不必维护行级位置。这解释了为什么它没有短语匹配能力——要知道两个词是否相邻，必须知道每个词在文档里的偏移，而 granule 级的倒排列表把这个信息丢掉了。换来的是索引体积小、可以和 `MergeTree` 的其他跳过索引共用同一套合并与物化流程。

## 参数化视图——Smita Kulkarni

任何写了很多 SQL 的人都会很快体会到视图的好处。它让用户把复杂查询抽象出来，用表语法暴露，从而可以由组件拼出更复杂的查询，而不必被几页 SQL 淹没。
到目前为止，用户只能创建静态视图。随着 ClickHouse 23.1 发布，我们可以基于查询时传入的参数创建动态视图。

假设我们想要一个用于搜索 Stack Overflow 数据集的视图。这个数据集可以在 [https://archive.org/details/stackexchange](https://archive.org/details/stackexchange) 获取，并有[一篇帖子做了描述](https://meta.stackexchange.com/questions/2677/database-schema-documentation-for-the-public-data-dump-and-sede)。

下面这个例子是静态的，只能搜索 `ClickHouse` 相关的帖子。

```
CREATE VIEW search_clickhouse_stackoverflow AS
SELECT
    Id,
    CreationDate,
    Title,
    LastActivityDate,
    ViewCount,
    AnswerCount,
    Score
FROM stackoverflow
WHERE (PostTypeId = 1) AND multiSearchAny(Body, ['ClickHouse'])

SELECT *
FROM search_clickhouse_stackoverflow
LIMIT 1
FORMAT Vertical

Row 1:
──────
Id:               71655910
CreationDate:     2022-03-29 02:50:35.920000000
Title:            How to execute "with" query locally in ClickHouse？
LastActivityDate: 2022-03-29 03:08:04.863000000
ViewCount:        48
AnswerCount:      0
Score:            0

1 row in set. Elapsed: 1.445 sec. Processed 200.26 thousand rows, 276.42 MB (138.60 thousand rows/s., 191.31 MB/s.)
```

理想情况下，我们希望这个视图比「只搜 ClickHouse 帖子」更灵活。使用参数化视图，我们现在可以把它泛化：

```
CREATE VIEW search_stackoverflow AS
SELECT
    Id,
    CreationDate,
    Title,
    LastActivityDate,
    ViewCount,
    AnswerCount,
    Score
FROM stackoverflow
WHERE (PostTypeId = 1) AND multiSearchAny(Body, splitByWhitespace({text:String}))

SELECT *
FROM search_stackoverflow(text = 'ClickHouse MergeTree')
ORDER BY Score DESC
LIMIT 1 FORMAT Vertical

Row 1:
──────
Id:               40592010
CreationDate:     2016-11-14 15:13:55.310000000
Title:            Multiple small inserts in clickhouse
LastActivityDate: 2021-01-06 09:14:48.947000000
ViewCount:        15849
AnswerCount:      5
Score:            15

1 row in set. Elapsed: 0.594 sec. Processed 5.79 million rows, 8.10 GB (9.75 million rows/s., 13.62 GB/s.)
```

注意我们还把查询字符串按空白切分，以利用 `multiSearchAny` 函数。我们还用倒排索引做了优化。这代表一种粗糙的搜索能力，但希望能给你一点如何组合这些特性的思路。

## 查询结果缓存——Robert Schutze、Mikhail Stetsyuk

为了达到极致性能，分析型数据库会优化其内部数据存储与处理管线的每一步。但数据库能做的最好的工作，是根本不做的工作！缓存是一种特别流行的技术，通过保存先前计算的结果或访问成本高昂的远程数据来避免不必要的工作。ClickHouse 大量使用缓存，例如缓存 DNS 记录、本地与远程（S3）数据、推断出的 schema、编译后的查询以及正则表达式。在 23.1 中，我们为 ClickHouse 的缓存家族引入了一位新成员：查询结果缓存！

查询缓存基于这样一个想法：有时候，把昂贵 `SELECT` 查询的结果缓存起来是可以接受的，这样后续执行同样的查询就能直接从缓存返回。取决于查询类型，这能显著降低 ClickHouse 服务器的延迟与资源消耗。举个例子，考虑 Grafana 或 Apache Superset 这样的数据可视化工具，它展示一份过去 24 小时聚合销售额的报告。多数情况下，一天之内的销售数字变化相当慢，我们完全可以只每隔（比如）三小时刷新一次报告。从 ClickHouse v23.1 开始，`SELECT` 查询可以指定一个「存活时间」（time-to-live），在此期间服务端只会计算查询的第一次执行，后续执行直接从缓存返回而不再计算。

用户应当注意，这不是事务一致的缓存——如果底层数据变化，缓存条目**不会**被移除。这是有意为之，并且有若干理由支持。作为 OLAP 数据库，我们容忍轻微不准确的结果，以换取性能和缓存可扩展性。ClickHouse 还有后台操作，例如可能改变数据的 collapsing merge，这会让事务一致的缓存很可能失效。因此缓存条目只基于 TTL，TTL 到期后条目被移除。

由于这是个相当大的特性，有很多可调设置，我们很快会有一篇专门的博客来讲。

> 💡 **译注**：为什么不做事务一致？因为「谁负责失效」这件事在 OLAP 里没有便宜的答案。OLTP 里数据行少、变更点明确，可以用日志或版本号精确判断某条缓存是否过期；ClickHouse 的一张表背后是成千上万个 part，后台 merge 随时可能把几个 part 合并重写，任何按 part 版本做的失效判断都会被 merge 打断。与其做一套注定不精确的失效机制，不如把选择权交给用户：TTL 由你按数据变化的真实节奏设定，慢变报表设几小时，快变指标干脆别开缓存。

## 有用链接

* [23.1 发布 changelog](https://github.com/ClickHouse/ClickHouse/blob/master/CHANGELOG.md#231)
* [23.1 发布演示](https://presentations.clickhouse.com/release_23.1/)
* [ClickHouse 23.1 发布网络研讨会](https://www.youtube.com/watch?v=zYSZXBnTMSE&list=PL0Z2YDlm0b3jAlSy1JxyP8zluvXaN3nxU&index=1)

## 总结

- 倒排索引解决的是「大文本字段上的 token 匹配」这一个窄场景，实测把扫描量从 3395 万行降到 607 万行、耗时从 0.561 秒降到 0.285 秒；它不是搜索引擎替代品。
- 用 `EXPLAIN indexes = 1` 确认 `inv_idx` 出现在 Skip 段里，是验证索引生效的唯一可靠方式；只加索引不做 `MATERIALIZE INDEX` 对已有数据无效。
- 倒排索引的边界由「不存位置」决定：短语匹配、`multiSearchAllPositions`、相关性打分都不支持，n-gram 是子串匹配的唯一手段。
- 参数化视图用 `{text:String}` 这样的占位符把视图变成模板，查询时以 `view(text = '...')` 传参；它和倒排索引组合起来，能拼出一个粗糙但够用的站内搜索。
- 查询结果缓存是非事务一致的，只按 TTL 失效。它适合慢变的报表类查询，不适合「数据一写就必须看见」的场景。
- 23.1 仍是 23.x 的开局版本，倒排索引被明确标为实验特性，生产使用前应评估后续版本的行为变化。
