# ClickHouse 2022 年 8 月通讯：航空公司也许没那么糟

> 原文标题：ClickHouse Newsletter August 2022: Airlines are maybe not that bad
> 原文链接：https://clickhouse.com/blog/newsletter_2022_august
> 发布日期：2022-08-10
> 原文作者：Christoph Wurm

---

## 核心要点

- **ClickBench** 正式发布：这是面向分析型数据库的基准测试，数据集基于真实的 Web 分析负载，结果在 benchmark.clickhouse.com 公开对比。
- **22.7 版本**带来九项变化，其中「位置参数」默认开启（可以写 `SELECT ... ORDER BY 1, 2`），同时**弃用 Ordinary 数据库引擎**与旧的 `*MergeTree` 语法。
- 22.7 新增**两个 JOIN 算法**（`direct` 与 `full_sorting_merge`）、**MongoDB 表函数**、**额外过滤条件**（`additional_table_filters` / `additional_result_filter`）、内置 Play UI 的简易图表，以及 clickhouse-go 的 HTTP 支持。
- 本月查询挑战用 **OnTime** 数据集（**2 亿多条**美国商业航班记录，可回溯到 1987 年）验证「航班排期是否排得太紧」。
- 结论：延误超过 60 分钟的航班里，有 **6,884,070** 架次随后恶化到延误超 90 分钟，但有 **7,264,056** 架次随后恢复到了 30 分钟以内——追回进度的情况反而更多。
- 一个容易被忽略的细节：数据集中 1995 年之前没有尾号，且 `Tail_Number != ''` 过滤不掉 `#N/A`、`(null)`、`XXXXXX` 这类脏值，必须用正则 `match()` 白名单筛。

## 导读

这是 ClickHouse 2022 年 8 月的月度通讯，也是这批译文里唯一一篇带完整 SQL 示例的通讯。它有三条并列的主线：ClickBench 基准测试的发布、22.7 版本的功能清单，以及一次用真实航班数据做的查询练习。最值得读的是第三部分——作者没有直接给出「航空业很糟」的结论，而是先用几条简单查询摸清数据集的边界（哪些年份没有尾号、脏值长什么样），再用 `sequenceMatch` 回答「延误会不会在一天内累积」。这个顺序本身就是方法论的示范：想知道答案，先搞清数据能不能支撑这个问题。读完你能拿到一段可复用的「陌生数据集探查」流程。

---

不知你是否有过这样的经历：通过邮件里的 "View in Browser" 链接打开了这个页面。那可真不巧。你只要点这个链接，就能找到[12 月通讯](https://clickhouse.com/blog/newsletter_2022_december)。

在 ClickHouse，我们非常高兴线下 meetup 终于回来了。确实有时候它们会撞上 38 摄氏度（100 华氏度）的高温——比如上个月我们在伦敦的那场。但话说回来，这就是为什么它们排在晚上，而且还有披萨。如果条件允许，就去参加附近的 [ClickHouse meetup](https://www.meetup.com/pro/clickhouse) 小组吧！

我们还上线了新网页！它比旧版时髦多了，去看看：<https://clickhouse.com/>

继续往下读，了解我们的新基准测试、快速掌握 ClickHouse 22.7 的新内容、弄清航空公司是不是真像传说中那么糟，并为你的阅读清单添点夏日素材。

顺便说一句，如果你是在我们的网站上读到这篇的，你知道每月通讯也可以直接投递到你的邮箱吗？在[这里](https://discover.clickhouse.com/newsletter.html)订阅。

## 近期活动 {#upcoming-events}

**ClickHouse v22.8 版本发布会（Webinar）**

- **什么时候？** 8 月 18 日（周四）上午 9 点 PST / 下午 6 点 CEST
- **怎么参加？** 在[这里](https://clickhouse.com/company/events/v22-8-release-webinar)报名。

## ClickBench —— 分析型数据库的基准测试 {#clickbench}

你知道我们在 ClickHouse 对性能有多执着吗？在我们的[变更日志](https://clickhouse.com/docs/en/whats-new/changelog/)里，每个版本都有一整个 "Performance Improvement" 章节，而且往往非常长。这就是为什么有[那么多](https://clickhouse.com/docs/en/about-us/adopters/)公司用 ClickHouse 处理需要对大量数据做快速查询的[用例](https://clickhouse.com/customer-stories)。这也是为什么我们的 T 恤背面印着这段文字：

```
12 rows in set.
Elapsed: 0.920 sec.
Processed: 107.43 billion rows.
214.86 GB (116.80 billion rows/s, 233.61 GB/s)
```

为了持续追踪 ClickHouse 的性能并与其他系统对比，我们推出了 ClickBench——面向分析型数据库的基准测试。数据集基于一个真实的 Web 分析负载，也就是 ClickHouse 常被用于的那类场景。许多其他用例也有类似的数据与查询，例如网络流量、结构化日志和事件数据。

在[这里](https://github.com/ClickHouse/ClickBench/)了解背景与方法论，在 <https://benchmark.clickhouse.com/> 查看当前结果。

顺便说一句，你知道[解析 JSON 最快的方式就是不解析 JSON](https://youtu.be/JBomQk4Icjo?t=3284) 吗？

## ClickHouse v22.7 {#clickhouse-v227}

和往常一样，我们的月度版本塞满了功能：

1. **位置参数**现在默认开启，所以你可以写 `SELECT ... ORDER BY 1, 2`。但正如我们自己也在体会的，旧习惯难改！
2. [**弃用 Ordinary**](https://github.com/ClickHouse/ClickHouse/pull/38335)：只有老用户才知道这件事——Ordinary 数据库引擎和旧的 `*MergeTree` 语法现在已弃用。如果你还有熬过无数次升级的老数据库，现在是时候改造它们了。
3. [**窗口函数中的表达式**](https://github.com/ClickHouse/ClickHouse/pull/37848)现在已支持。
4. **不止一个，而是两个新的 join 算法**——[`direct`](https://github.com/ClickHouse/ClickHouse/pull/35363) 与 [`full_sorting_merge`](https://github.com/ClickHouse/ClickHouse/pull/35796)，试试看！后面还会有更多。
5. [**MongoDB 表函数**](https://github.com/ClickHouse/ClickHouse/pull/37213)，可以从 ClickHouse 查询 MongoDB。更妙的是，可以把数据从 MongoDB 读出来写入 ClickHouse 以获得更好的查询性能！尤其是聚合，在 ClickHouse 里应该会快得多、快得多。
6. [**额外过滤条件**](https://github.com/ClickHouse/ClickHouse/pull/38475)：从表读取数据时（`additional_table_filters`）或在结果集上（`additional_result_filter`）透明地施加过滤条件。
7. [**简易图表**](https://github.com/ClickHouse/ClickHouse/pull/38197)：内置的 Play UI（例如 [`http://localhost:8123/play`](http://localhost:8123/play)）现在能画一些基础图表了。
8. **[HTTP 支持](https://github.com/ClickHouse/clickhouse-go/issues/597) Go**：官方的 [clickhouse-go](https://github.com/ClickHouse/clickhouse-go) 驱动现在支持 HTTP。
9. [**ClickHouse + Superset**](https://github.com/ClickHouse/clickhouse-connect)：我们有了新的 Superset 连接器 [clickhouse-connect](https://github.com/ClickHouse/clickhouse-connect)。请试用并反馈问题。

看一下[版本发布会幻灯片](https://presentations.clickhouse.com/release_22.7/)、[录像](https://youtu.be/IOJyo14BpTQ)，并且请升级（除非你想留在 LTS 版本上）。

> 💡 **译注**：两个新 join 算法值得单独说一句「为什么」。`direct` 走的是把右表整体构造成哈希表再逐行探测的思路，适合右表小、能装进内存的情况；`full_sorting_merge` 则是把两侧都按 join key 排序后归并，适合两侧都很大、无法放进内存的场景。在此之前，ClickHouse 的 join 基本只有一种主力实现，遇到大表对打就只能靠调 `max_memory_usage` 或者退化到非 join 写法。多算法并存的意义是让优化器（或用户）能按数据规模选路径，而不是被迫在全内存哈希上撞墙。

## 本月查询：航空公司也许没那么糟 {#query-of-the-month}

普遍的看法是航空公司很糟，而且只会越来越糟。从行李到机上饮用水，样样都要额外收费；座椅的腿部空间一年比一年小；而航班排期排得密不透风，导致无穷无尽的延误。前两点确实如此，但第三点呢？我们可以用 ClickHouse 来查一查！

ClickHouse 文档里的示例数据集之一是 [OnTime](https://clickhouse.com/docs/en/getting-started/example-datasets/ontime)。它包含美国 **2 亿多条**商业航班记录，可回溯到 1987 年。每条记录包含一个航班的信息，包括航班日期与时间、起降机场、航班号，以及更多内容。对我们来说最重要的是：其中有字段表示该航班相对计划时间延误了多久（如果有的话）。

我们想验证航班排期是否排得太紧，导致很多飞机被卷入延误、并在一天之内不断恶化。为此，我们需要把单架飞机区分出来。幸运的是，数据集里包含尾号（tail number），它唯一标识一架特定的飞机。让我们用几个查询来熟悉数据：

```sql
-- Total number of unique aircraft in the dataset
SELECT count(DISTINCT Tail_Number) FROM ontime

-- Number of unique tail numbers by year
SELECT Year, count(DISTINCT Tail_Number) count FROM ontime GROUP BY Year
ORDER BY count DESC
```

第一个查询显示数据集里有 18,531 个不同的尾号。注意，实际飞机的总数会不一样——飞机可以也确实会更换尾号，例如在更换承运商或注册国时。这也大概是第二个查询显示 2002 年出现 7,768 个不同尾号的历史高点、远高于次高的 2019 年 5,892 个的原因。2002 年对航空业是特别糟糕的一年，很多飞机很可能换了主人。

第二个查询还显示，1995 年之前的数据集不含任何尾号。所以我们应当把查询限制在有尾号的那些行上。我们可能会以为 `WHERE Tail_Number != ''` 就能起作用，但它不行：

```sql
SELECT DISTINCT Tail_Number FROM ontime WHERE Tail_Number != '' ORDER BY Tail_Number
-- Top results: #N/A, '144DA, (null), -N037M

SELECT DISTINCT Tail_Number FROM ontime WHERE Tail_Number != '' ORDER BY Tail_Number DESC
-- Top results: �NKNO�, XXXXXX, Unknow, UNKNOW
```

大量取值根本不像是合法尾号！与其过滤掉我们不要的，不如只过滤出我们想要的，也就是合法的尾号。幸运的是，尾号有统一的结构：字母表示注册国，若干数字与更多字母通常表示航空公司。末尾的字母是可选的。所以我们可以这样只选出尾号合法的行：

```sql
SELECT DISTINCT Tail_Number FROM ontime WHERE match(Tail_Number,
'^[A-Z]+[0-9]+[A-Z0-9]*$') ORDER BY Tail_Number
-- Top results: A367NW, D942DN, M67153, etc. - all valid
```

到目前为止我们跑的这类简单查询，在使用一个新数据集时非常重要，用来了解它的内容与局限——没有哪个数据集是完美的，越早发现麻烦在哪里越好。

在继续读最后一步之前，先去 `sequenceMatch` 函数的文档[看这里](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/parametric-functions/#sequencematchpatterntimestamp-cond1-cond2-)。这是个巧妙的函数，让你能检查一个有序的行集合是否包含符合某个条件序列的行。它常用于识别用户行为，例如你可以用它找出某个网店里「先搜索了某个词或短语、然后看了商品详情页、加进购物车、最后购买」的所有用户。你也可以检查主序列的子序列，看哪一步的流失最大。

`sequenceMatch` 是 ClickHouse 目前内置 1261 个函数之一（`SELECT count() FROM system.functions`）。其中一些是著名的 SQL 函数（`count`、`sum`、`avg` 等），但很多是 ClickHouse 特有的，我敢打赌你并不全知道！我花了六个多月才注意到 `sequenceMatch`。偶尔翻翻函数列表，很有可能学到新东西。

回到我们的数据集。我们可以用 `sequenceMatch` 检查飞机的延误在一天之内如何演变——它们倾向于变糟还是变好？在第一个查询里，我们检查有多少架延误超过 60 分钟的飞机随后延误超过 90 分钟：

```sql
WITH (
	DepDelayMinutes > 60 AS delay,
	DepDelayMinutes > 90 AS longer_delay
)
SELECT sum(c) FROM (
	SELECT count() c FROM ontime
	WHERE match(Tail_Number, '^[A-Z]+[0-9]+[A-Z0-9]*$')
	GROUP BY FlightDate, Tail_Number
	HAVING sequenceMatch('(?1)(?2)')(toDateTime(DepTime), delay, longer_delay)
)
```

结果是 6,884,070。那么延误变短、降到 30 分钟以内的呢：

```sql
WITH (
	DepDelayMinutes > 60 AS delay,
	DepDelayMinutes < 30 AS shorter_delay
)
SELECT sum(c) from (
	SELECT count() c FROM ontime
	WHERE match(Tail_Number, '^[A-Z]+[0-9]+[A-Z0-9]*$')
	GROUP BY FlightDate, Tail_Number
	HAVING sequenceMatch('(?1)(?2)')(toDateTime(DepTime), delay, shorter_delay)
)
```

这里的结果是 7,264,056。看来有相当多的飞机确实能在一天之内追回进度。也许航空业并不像我们以为的那么糟。不过话说回来，延误这些年来确实在恶化，如今的平​​均延误大约是 90 年代的两倍：

```sql
SELECT Year, avg(DepDelayMinutes) FROM ontime GROUP BY Year ORDER BY Year DESC
```

今天就到这里。下次你被困在机场时，启动 ClickHouse 探索一番吧！

## 阅读角 {#reading-corner}

我们最近在读的东西：

1. [DeepL 与 ClickHouse 的旅程](https://clickhouse.com/blog/deepls-journey-with-clickhouse)：DeepL 引入 ClickHouse、Kafka 和 Metabase，转向数据驱动的开发方式，以打造世界上最好的机器翻译。
2. [NANO Corp：从试验到生产，通往 Supercolumn 的旅程](https://clickhouse.com/blog/from-experimentation-to-production-the-journey-to-supercolumn)：看看 NANO Corp 如何在被所有其他替代方案折磨之后偶然遇到 ClickHouse，并因为它是实时监控千兆网络的完美选择而留下。
3. [快速、功能丰富且可变更：ClickHouse 支撑 Darwinium 的安全与反欺诈分析用例](https://clickhouse.com/blog/fast-feature-rich-and-mutable-clickhouse-powers-darwiniums-security-and-fraud-analytics-use-cases)：数字风险平台 Darwinium 选择 ClickHouse，用于向数千列的宽表做高吞吐、低延迟的写入。
4. [ClickHouse 与开源现代数据栈](https://blog.luabase.com/clickhouse-for-data-nerds/)：区块链分析服务商 Luabase 因为速度选择 ClickHouse，并带我们过了一遍若干巧妙查询，包括数据透视。
5. [新的 ClickHouse 采用者](https://clickhouse.com/docs/en/introduction/adopters/)：欢迎开源特性开关与实验平台 [GrowthBook](https://www.growthbook.io/)。也把你自己加进去吧！

感谢阅读。我们下个月见！

ClickHouse 团队

## 总结

- **22.7 的弃用项比新增项更需要注意**：Ordinary 数据库引擎与旧 `*MergeTree` 语法被弃用，意味着依赖这些写法的老库要么改造、要么被卡在旧版本上；位置参数默认开启则可能改变既有查询里 `ORDER BY 1` 的含义。
- **ClickBench 的定位是「公开可复现的对比」**：它用真实 Web 分析负载而不是合成数据，好处是结果更接近生产，代价是它只代表这一类负载，别把它当成全场景排名。
- **本月查询的方法论比结论更有价值**：先摸清数据边界（1995 年前无尾号）、再处理脏值（`!= ''` 不管用，要用 `match()` 白名单）、最后才回答问题——顺序颠倒就会得出错误结论。
- **`sequenceMatch` 是这次用到的关键工具**：它判断「有序行集里是否存在符合某条件序列的行」，适合做行为漏斗与状态演变分析，而不是简单的计数聚合。
- **关于「航空公司没那么糟」这个结论要谨慎**：两个数（6,884,070 恶化 vs 7,264,056 恢复）只统计了「延误超 60 分钟后」的后续走向，且只覆盖有合法尾号的记录；同时平均延误确实是 90 年代的两倍，两者并不矛盾。
- **`system.functions` 值得偶尔翻一翻**：ClickHouse 的 1261 个函数里有大量特有实现，它们往往能用一条 SQL 替掉外部脚本。

