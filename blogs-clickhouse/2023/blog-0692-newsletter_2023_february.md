# ClickHouse 2023 年 2 月简报：社区动态的「抽样」一览

> 原文标题：ClickHouse Newsletter February 2023: A ‘Sample’ of What’s Happening in the Community
> 原文链接：https://clickhouse.com/blog/newsletter_2023_february
> 发布日期：2023-02-15

---

## 核心要点

- v23.1 三项重点特性：**倒排全文索引**（实验性，作为 data-skipping index）、**参数化视图**、**查询结果缓存**（Query Result Cache）。
- 本月查询演示 **`SAMPLE BY`**：在 4250 亿行、15 TB 未压缩的 Wikistat 数据集上，全表 `GROUP BY` 算均值要 **278 秒**，用 1% 采样只要 **6.27 秒**，结果仍然接近。
- 采样键必须在建表时定义，且必须是主键的一部分、返回整数——示例用 `cityHash64(path)` 让分布随机化。
- 用 `LIMIT 1000000` 做的「朴素采样」虽然 0.29 秒就返回，但均值偏差明显（约 2.3 而非 3.5），因为取的是前 100 万行而不是随机样本。
- 采样对 `avg` 这类比率型聚合可以直接用，但对 `sum` 这类总量型聚合必须按比例还原（示例中 1% 采样后乘以 100）。
- 采样是**确定性**的：相同采样值在不同表之间结果一致，同一个查询反复执行也不会抖动。

## 导读

这份 2 月简报的正文其实是一篇关于采样的小教程：当数据量大到「查询时间够你眨好几次眼」，而业务又能接受一定误差时，`SAMPLE BY` 是从工具箱里该拿出来的东西。文中用 Wikistat 这个 4250 亿行的真实数据集，把三次尝试摆在一起对比——全表算 278 秒、`LIMIT` 前 100 万行 0.29 秒但结果不可信、1% 随机采样 6.27 秒且结果接近。它顺手讲清了采样键的三条约束，以及「比率型聚合能直接用、总量型聚合必须按比例还原」这个容易踩的坑。此外还盘点了 v23.1 的三项新特性与一份 10 篇的阅读清单。

---

![sampling.jpg](https://clickhouse.com/uploads/sampling_860f8460e8.jpg)

怎么就已经 2023 年了？而且，居然已经到今年第二份简报的时间了！这个月整理阅读清单特别困难，因为内容实在太多了。如果你还没盯紧我们的[博客](https://clickhouse.com/blog)或社交媒体，那你应该盯一下。接下来几周会非常精彩：有网络研讨会、线下活动，当然……还有即将发布的 23.2。

如果你想继续收到这些更新，请[点这里](https://discover.clickhouse.com/newsletter.html?utm_medium=email&utm_source=clickhouse&utm_campaign=newsletter)确认你的邮件偏好。

## 即将举行的活动

把这些活动记进日历：

- **ClickHouse v23.02 发布网络研讨会**——2 月 23 日（周四）9 AM PST / 6 PM CET，[在这里注册](https://clickhouse.com/company/events/v23-2-release-webinar)。
- **ClickHouse Meetup——阿姆斯特丹**——3 月 9 日（周四）6 PM CET，[在这里注册](https://www.meetup.com/clickhouse-netherlands-user-group/events/291485868/)。
- **ClickHouse Meetup——旧金山**——3 月 14 日（周二）6 PM PST，[在这里注册](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/291490121/)。
- **ClickHouse Meetup——奥斯汀**——3 月 16 日（周四）6 PM CET，[在这里注册](https://www.meetup.com/clickhouse-austin-user-group/events/291486654/)。

### 即将开始的免费培训

- **ClickHouse Cloud 上手**——2 月 28 日（周二）8 AM PST，[在这里注册](https://clickhouse.com/company/events/2023-02-28-clickhouse-onboarding-workshop)。
- **ClickHouse 实战工作坊**——2023 年 3 月 8 日 + 9 日，8 AM PST，[在这里注册](https://clickhouse.com/company/events/2023-03-08-clickhouse-workshop)。

## ClickHouse v23.1

和往常一样，1 月的版本没有让人失望。新一年的良好开局，带来了若干重要特性。去看看[博客文章](https://clickhouse.com/blog/clickhouse-release-23-01)。

1. **倒排全文索引**——在这个版本里，我们为 ClickHouse 增加了倒排索引的实验性支持，作为一种 data-skipping index（数据跳过索引）。这并不会让 ClickHouse 变成完整的搜索引擎，但它为提升特定基于 token 的查询性能带来了一些有意思的可能性。
2. **参数化视图**——写过大量 SQL 的人很快就学会欣赏视图。它们让用户能把复杂查询抽象出来，并以表的语法暴露。到目前为止，用户只能创建静态视图。在 ClickHouse 23.1 里，我们可以创建基于查询时传入参数的动态视图。
3. **查询结果缓存**——为了达到极致性能，分析型数据库会优化其内部数据存储与处理管线的每一步。但数据库能做的最好的工作，是那些根本不用做的工作！在 23.1 里，我们为 ClickHouse 的缓存家族引入了一位新成员：查询结果缓存（Query Result Cache）！

值得花时间看看现场演示的[录像](https://www.youtube.com/watch?v=zYSZXBnTMSE)，并且请升级——除非你想留在[长期支持（LTS）版本](https://clickhouse.com/docs/en/faq/operations/production/#how-to-choose-between-clickhouse-releases)上。

## 本月查询：「新上下文源自旧数据」

可能很难相信，但有时候数据会多到无法在要求的响应时间内查完——即使用 ClickHouse 也一样。那么，当你被一个「查询响应时间里够你眨好几次眼」的结果震惊过之后，还有什么选择呢？！这时候我们就会打开 ClickHouse 工具箱，抽出 **SAMPLE BY**。

我们经常不需要精确答案，尤其是当你源数据本来就不精确、近似答案已经够用时。在 PB 甚至 TB 规模下，有些企业愿意接受一定的不精确，以换取成本的显著下降。反过来，严格的延迟要求也可能比完全准确更重要。这就是 SAMPLE BY 的精神。

考虑 Wikistat 数据集。它为我们提供了 2015 年 5 月到 2022 年 4 月期间，维基百科上每个页面每小时一行的记录，包含访问次数。这是一个规模相当可观的数据集，约 4250 亿行、未压缩 15 TB。对于有空闲时间的读者，可以按[这里的说明](https://clickhouse.com/docs/en/getting-started/example-datasets/wikistat)下载并导入 ClickHouse。

假设我们想计算 2015 年以来每月的平均页面访问量。这需要全表扫描才能算出答案。在一台 60 核、未做任何调优的机器上，ClickHouse 跑这条查询用了不到 5 分钟（受 I/O 限制）：

```
SELECT
	month,
	avg(hits)
FROM wikistat
GROUP BY toStartOfMonth(time) AS month
ORDER BY month ASC

┌──────month─┬──────────avg(hits)─┐
│ 2015-05-01 │  3.617108988953329 │
│ 2015-06-01 │ 3.4978754072915894 │
│ 2015-07-01 │ 3.3329051255889595 │
│ 2015-08-01 │ 3.3877185707856237 │
│ 2015-09-01 │ 3.4814217901734508 │
…
│ 2022-11-01 │ 3.5633514296196567 │
│ 2022-12-01 │ 3.5317530490738696 │
│ 2023-01-01 │ 3.5829006605488463 │
│ 2023-02-01 │ 3.4581641236938476 │
└────────────┴────────────────────┘

94 rows in set. Elapsed: 278.166 sec. Processed 425.11 billion rows, 5.10 TB (1.53 billion rows/s., 18.34 GB/s.)
```

即使我们能通过一些调优加快它，也不太可能获得足以让这条查询进入「一分钟以内」的性能提升（除非用 projection，例如 `ORDER BY (cityHash64(path), time)`）。但假设我们满足于这些数值的近似结果。我们可能会朴素地尝试手动采样，只取前 100 万行。

```
 SELECT
   month,
   avg(hits)
   FROM ( SELECT time, hits FROM wikistat LIMIT 1000000 )
GROUP BY toStartOfMonth(time) AS month
ORDER BY month ASC
┌──────month─┬──────────avg(hits)─┐
│ 2015-05-01 │  2.359986873769416 │
│ 2015-06-01 │  2.292891439278604 │
│ 2015-07-01 │ 2.3796534376746785 │
│ 2015-08-01 │  2.229300091491308 │
...
│ 2022-01-01 │  2.395112662646779 │
│ 2022-02-01 │ 2.5044186449488826 │
│ 2022-03-01 │  2.168976377952756 │
│ 2022-04-01 │  2.182795698924731 │
└────────────┴────────────────────┘
84 rows in set. Elapsed: 0.290 sec. Processed 4.91 million rows, 58.87 MB (16.91 million rows/s., 202.88 MB/s.)
```

从 300 秒到 0.2 秒是相当大的提速，但结果明显不精确——无论省下多少成本和延迟，你的经理都不太可能接受这样的误差！这可以归因于这里缺少随机性，也就是说，我们只是简单地取了前 100 万行。

为了解决这个问题，ClickHouse 提供了原生随机采样。它允许用户只在一份随机比例的数据（样本）上执行查询。这要求我们在建表时定义一个采样键，为了获得最佳性能，它最好是主键的前缀。

```
CREATE TABLE default.wikistat_sampled (
   `time` DateTime CODEC(Delta(4), ZSTD(3)),
   `project` LowCardinality(String),
   `subproject` LowCardinality(String),
   `path` String CODEC(ZSTD(3)),
   `hits` UInt64 CODEC(ZSTD(3))
) ENGINE = MergeTree ORDER BY (cityHash64(path), time) SAMPLE BY cityHash64(path)
```

这里有几个要点：

* `SAMPLE BY` 表达式必须是主键的一部分，并且返回整数——因此我们用了 [cityHash64 函数](https://clickhouse.com/docs/en/sql-reference/functions/hash-functions/#cityhash64)。确保它不是递增的数字，而是在取值空间里随机分布的——小技巧：用一个哈希把自增整数随机化。
* 它应当在其数据类型的定义域内均匀分布。在这个例子里，`path` 其实并不完美，因为它的分布并不完全满足这一性质，但对我们的示例来说够用了。分布越均匀的值，采样效果越好、估算越准确。
* 如果需要最佳的采样性能（就像我们的例子），`SAMPLE BY` 列应当是 `ORDER BY` 键的第一个元素。如果你需要针对按 `path` 匹配做优化，可以把它放在第二位，或者直接用 `cityHash64(path)=cityHash64("value")`。无论你怎么放，都要确保低基数列排在前面，以便[使用通用排除算法](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-cardinality)。

现在我们可以只在一部分数据上查询——采样既可以表示为[绝对行数](https://clickhouse.com/docs/en/sql-reference/statements/select/sample/#sample-n)，也可以表示为 [0 到 1 之间的比例](https://clickhouse.com/docs/en/sql-reference/statements/select/sample/#sample-k)。下面我们用值 0.01，即 1% 的数据。

```
SELECT
	month,
	avg(hits)
FROM wikistat_sampled SAMPLE 0.01
GROUP BY toStartOfMonth(time) AS month
ORDER BY month ASC


┌──────month─┬──────────avg(hits)─┐
│ 2015-05-01 │ 3.2243997815421004 │
│ 2015-06-01 │ 3.1547988082990828 │
│ 2015-07-01 │ 2.9813449766968887 │
│ 2015-08-01 │ 3.0210786179578397 │
│ 2015-09-01 │ 3.1277045971550463 │

│ 2022-11-01 │ 3.4243634422663884 │
│ 2022-12-01 │  3.415336905631455 │
│ 2023-01-01 │ 3.4066985347564027 │
│ 2023-02-01 │  3.254118466286919 │
└────────────┴────────────────────┘

94 rows in set. Elapsed: 6.272 sec. Processed 4.26 billion rows, 179.40 GB (679.64 million rows/s., 28.60 GB/s.)
```

注意结果精度是合理的，同时性能提升非常显著。这种采样完全是确定性的，并且对于相同的采样值，在不同表之间保持一致。最后补充一点：上面的做法对平均值没问题，但对其他计算（比如 `sum`），我们必须在计算中考虑「我们只用了样本」这一事实。考虑把上面的查询改成计算每月访问量：

```
SELECT
	month,
	sum(hits)
FROM wikistat
GROUP BY toStartOfMonth(time) AS month
ORDER BY month ASC

┌──────month─┬───sum(hits)─┐
│ 2015-05-01 │ 18505958911 │
│ 2015-06-01 │ 16325574540 │
│ 2015-07-01 │ 15541045668 │
│ 2015-08-01 │ 15763416762 │

│ 2022-10-01 │ 16041055714 │
│ 2022-11-01 │ 16195366347 │
│ 2022-12-01 │ 15383779088 │
│ 2023-01-01 │ 16631174276 │
│ 2023-02-01 │  5061601075 │
└────────────┴─────────────┘

94 rows in set. Elapsed: 289.147 sec. Processed 425.11 billion rows, 5.10 TB (1.47 billion rows/s., 17.64 GB/s.)
```

```
SELECT
	month,
	sum(hits) * 100
FROM wikistat_sampled
SAMPLE 1 / 100
GROUP BY toStartOfMonth(time) AS month
ORDER BY month ASC

┌──────month─┬─multiply(sum(hits), 100)─┐
│ 2015-05-01 │          	16546351200 │
│ 2015-06-01 │          	14769222800 │
│ 2015-07-01 │          	13938421600 │
│ 2015-08-01 │          	14087318900 │

│ 2022-10-01 │          	15483441000 │
│ 2022-11-01 │          	15595982500 │
│ 2022-12-01 │          	14908441500 │
│ 2023-01-01 │          	15842792600 │
│ 2023-02-01 │           	4772219400 │
└────────────┴──────────────────────────┘
94 rows in set. Elapsed: 6.184 sec. Processed 4.26 billion rows, 179.40 GB (689.32 million rows/s., 29.01 GB/s.)
```

> 💡 **译注**：这里的关键区别是**聚合的可加性**。`avg` 是「比率型」聚合：它只依赖被选中那部分数据的比例关系，所以 1% 采样算出来的均值本身就是一个无偏估计，不用做任何还原。而 `sum` 是「总量型」聚合：样本里的总和天然只有全量的约 1%，必须乘回 1/0.01 才能还原量级——这也是为什么例子里要写 `sum(hits) * 100`。同样的道理适用于 `count`（要放大）和 `quantile`、`uniq` 这类近似聚合函数（它们本身就能在样本上直接跑，但会带采样误差）。判断依据很简单：这个聚合的结果会不会随数据行数线性增长？会，就得按比例还原。

## 阅读清单

过去一个月里我们最喜欢的一些读物。

1. [ClickHouse 23.1 发布](https://clickhouse.com/blog/clickhouse-release-23-01) 新年来了！ClickHouse 也迎来了新版本。我们很高兴推出 23.x 系列的第一个版本 23.1。
2. [认识 ClickHouse 查询缓存](https://clickhouse.com/blog/introduction-to-the-clickhouse-query-cache-and-design) 查询缓存基于这样的想法：在某些情况下，缓存昂贵 `SELECT` 查询的结果是可以接受的，这样同一查询的后续执行可以直接从缓存返回。
3. [在 ClickHouse 中使用聚合组合器（Aggregate Combinators）](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states) 组合器可以扩展、混合聚合，以应对各种各样的数据结构。这个能力让我们能调整查询而不是调整表，来回答哪怕最复杂的问题。
4. [用 ClickHouse 分析 AWS Flow Logs](https://clickhouse.com/blog/analyzing-aws-fow-logs-using-clickhouse) 排查安全组问题、监控出入向流量、检查跨可用区流量，目的都是降低云上开销。AWS VPC Flow Logs 能让你捕获 VPC 网络接口出入 IP 流量的详细信息。
5. [认识 ClickHouse 的倒排索引](https://clickhouse.com/blog/clickhouse-search-with-inverted-indices) 经过长期开发，ClickHouse v23.1 交付了一个备受期待的特性——倒排索引的实验性支持。特别感谢 IBM，他们在过去六个月里开发并贡献了倒排索引的代码。
6. [ClickHouse 与 dbt——来自社区的礼物](https://clickhouse.com/blog/clickhouse-dbt-project-introduction-and-webinar) 作为一家信奉开源精神的公司，重要的不只是接受社区的请求，还要接受社区贡献的特性和新集成。这篇文章里我们探讨了 dbt、它与 ClickHouse 结合可能带来的价值，以及一段支持更高级能力不断演进的小故事。
7. [用 TTL 管理 ClickHouse 中的数据生命周期](https://clickhouse.com/blog/using-ttl-to-manage-data-lifecycles-in-clickhouse) 如果你在 ClickHouse 里分析的数据随着时间增长，可能就需要按计划迁移、删除或汇总旧数据。ClickHouse 有一个简单但强大的数据生命周期管理工具，通过 DDL 语句的 `TTL` 子句来配置。
8. [ClickHouse 数据格式入门](https://clickhouse.com/blog/data-formats-clickhouse-csv-tsv-parquet-native) 刚接触 ClickHouse 的用户常常惊讶于它支持的数据格式数量，但有时也需要帮助来判断加载数据的最佳、最简便方式。这篇文章简要介绍了 ClickHouse 对各种格式的广泛支持，以及如何加载本地文件。
9. [ClickHouse Fiddle——ClickHouse 的 SQL 游乐场](https://clickhouse.com/blog/clickhouse-fiddle-sql-playground) 有时我们想在线跑 SQL 来验证它、分享给别人，或者只是懒得在本地装一个数据库。在线 SQL 游乐场可以帮到我们。
10. [在 ClickHouse 中使用物化视图](https://clickhouse.com/blog/using-materialized-views-in-clickhouse) 现实世界里，数据不仅要存，还要处理。这篇文章里我们探讨物化视图，以及如何用它们在 ClickHouse 里加速查询，并完成数据转换、过滤和路由任务。

感谢阅读，下个月见。

ClickHouse 团队

---

## 总结

- **`SAMPLE BY` 解决的是「数据大到无法在响应时间内精确查询」的问题**：在 Wikistat 上，全表 278 秒 vs 1% 采样 6.27 秒，两个数量级的差距。
- **采样键必须建表时定义**：它必须是主键的一部分、返回整数，而且要在值域内分布均匀，否则采样会有系统性偏差。
- **`LIMIT n` 不是采样**：取前 100 万行虽然只要 0.29 秒，但结果是「最早的 100 万行」，均值偏差近 30%，不能当近似答案用。
- **比率型聚合可直接用，总量型聚合必须还原**：`avg` 无需乘以比例，`sum`/`count` 必须乘 1/采样比例，判断标准是结果是否随行数线性增长。
- **采样是确定性的**：相同采样比例在不同表之间结果一致，这既保证了可复现性，也意味着同一份查询不会因为重跑而抖动。
- **v23.1 的三个新特性方向各异**：倒排索引补的是文本检索短板（实验性），参数化视图补的是 SQL 复用能力，查询结果缓存补的是「重复查询不必重算」。
