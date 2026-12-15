# ClickHouse 2022 年 2 月简报：你知道怎么搜索整张表吗？

> 原文标题：ClickHouse Newsletter February 2022: Do you know how to search a table?
> 原文链接：https://clickhouse.com/blog/clickhouse-newsletter-february-2022-do-you-know-how-to-search-a-table
> 发布日期：2022-07-12

---

## 核心要点

- 2021 年 ClickHouse 发了 12 个版本，官方从中挑出 5 个最喜欢的特性：ClickHouse Keeper、异步插入、UDF、三种新数据类型、位置参数。
- ClickHouse Keeper 已功能完备，与 Apache ZooKeeper 协议完全兼容，因此也能拿去给 Hadoop 或 Kafka 部署用；从此 ClickHouse 是「真正的」单二进制。
- 异步插入（`async_insert`）专治大量小 INSERT 触发的 `Too many parts` 错误，不必再自己攒批。
- 本月查询给出三种「一次搜索全表」的写法，第三种用 `arrayExists` + 数组规避了前两种的跨列误匹配问题。
- 下一版 v22.2 预计带来文本分类函数与弹性内存限制，发布日期 2 月 17 日。
- 读 Hacker News 数据集时，三种写法都能找到那条「I love clickhouse」的评论。

## 导读

这是 2022 年 2 月的月度简报，开头替读者补上了 2021 年一年的账：12 个版本里最值得知道的 5 个特性，以及它们各自解决了什么问题。本月的技术板块是一个很实用的命题——怎么像搜索引擎那样一次搜遍整张表的所有列。文中给出三种 SQL 写法，并且点明了前两种的隐患（列分隔符本身可被搜到，造成跨列误匹配），第三种用数组结构规避。读完你能直接挑一种写法套到自己的宽表上。

---

新春快乐（农历）！2021 年对我们来说是重要的一年：我们成立了公司，也带来了 12 个新版本。既然假期结束大家都回来了，是不是想补补课？

下面是我们最喜欢的几个特性，还有本月网络研讨会的邀请、本月的查询技巧，以及更多内容。欢迎收下你每月一份的 ClickHouse 好料。

## **2021 年 ClickHouse 的 5 大新特性**

在 12 个月度版本里，ClickHouse 团队和了不起的社区贡献者发布了数百个特性和改进。以下是我们最喜欢的：

1. **[ClickHouse Keeper](https://clickhouse.com/docs/en/operations/clickhouse-keeper/)**，我们用来替代 Apache ZooKeeper 的方案，功能已完备！现在 ClickHouse 是「真正的」单二进制，不需要任何别的东西就能跑起来。Keeper 与原版 ZooKeeper 协议完全兼容——所以你也可以把它用在 Hadoop 或 Kafka 部署里。
2. **[异步插入](https://clickhouse.com/docs/en/operations/settings/settings/#async-insert)** 模式让「向 ClickHouse 集群做大量小 INSERT」不再撞上那个可怕的 `Too many parts` 错误。用 `async_insert` 设置打开它。
3. **[用户自定义函数（UDF）](https://clickhouse.com/docs/en/sql-reference/functions/#user-defined-functions)** 让你能给 ClickHouse 补上任何需要的额外能力！UDF 可以定义成 lambda 表达式，也可以调用任意编程语言写的外部脚本。后者让它对各类 ML/AI/NLP 用例特别好用。教程见[这里](https://clickhouse.com/learn/lessons/whatsnew-clickhouse-21.10/#3--creating-user-defined-functions-udfs)。
4. **新数据类型：[Map](https://clickhouse.com/docs/en/sql-reference/data-types/map/)、[Bool](https://github.com/ClickHouse/ClickHouse/issues/30684)、[UInt128](https://clickhouse.com/docs/en/sql-reference/data-types/int-uint/)** 让把所有数据摄取进 ClickHouse 更简单了。而且 [Nested](https://clickhouse.com/docs/en/sql-reference/data-types/nested-data-structures/nested/) 数据类型现在支持任意层级的嵌套。
5. **支持[位置参数](https://clickhouse.com/docs/en/operations/settings/settings/#enable-positional-arguments)了！** 对熟悉其它数据库的用户来说这是个不大但有用的特性，用 `enable_positional_arguments` 设置打开。

关于过去一年我们给你最喜欢的数据库加了什么，想了解更多可以看我们的[博客](https://clickhouse.com/blog/en/)、在[YouTube 频道](https://www.youtube.com/c/ClickHouseDB)看发布网络研讨会的录像，或者钻进（很深的）细节去看 [changelog](https://clickhouse.com/docs/en/whats-new/changelog/2021/)。

## **即将发布的 v22.2**

下一个月度版本就在眼前！我们预期会加上文本分类函数和弹性内存限制。照例我们会办一场发布网络研讨会，你可以在线提问并当场得到答复。

**时间**：2 月 17 日，9 a.m. PST / 5:00 p.m. GMT

**如何参加**：把[邀请加到你的日历](https://www.google.com/calendar/render?action=TEMPLATE&text=ClickHouse+v22.2+Release+Webinar&details=Join+from+a+PC%2C+Mac%2C+iPad%2C+iPhone+or+Android+device%3A%0A%C2%A0+%C2%A0+Please+click+this+URL+to+join.%C2%A0%0Ahttps%3A%2F%2Fzoom.us%2Fj%2F92785669470%3Fpwd%3DMkpCMU9KSmpNTGp6WmZmK2JqV0NwQT09%0A%0A%C2%A0+%C2%A0+Passcode%3A+139285%0A%0A%C2%A0Description%3A+Connect+with+ClickHouse+experts+and+test+out+the+newest+features+and+performance+gains+in+the+v22.2+release.%0A%0AOr+One+tap+mobile%3A%0A%C2%A0+%C2%A0+%2B12532158782%2C%2C92785669470%23%2C%2C%2C%2C%2A139285%23+US+%28Tacoma%29%0A%C2%A0+%C2%A0+%2B13462487799%2C%2C92785669470%23%2C%2C%2C%2C%2A139285%23+US+%28Houston%29%0A%0AOr+join+by+phone%3A%0A%C2%A0+%C2%A0+Dial%28for+higher+quality%2C+dial+a+number+based+on+your+current+location%29%3A%0A%C2%A0+%C2%A0+%C2%A0+%C2%A0+US%3A+%2B1+253+215+8782+or+%2B1+346+248+7799+or+%2B1+669+900+9128+or+%2B1+301+715+8592+or+%2B1+312+626+6799+or+%2B1+646+558+8656%C2%A0%0A%C2%A0+%C2%A0%C2%A0%0A%C2%A0+%C2%A0+Webinar+ID%3A+927+8566+9470%0A%C2%A0+%C2%A0+Passcode%3A+139285%0A%C2%A0+%C2%A0+International+numbers+available%3A+https%3A%2F%2Fzoom.us%2Fu%2FalqvP0je9&location=https%3A%2F%2Fzoom.us%2Fj%2F92785669470%3Fpwd%3DMkpCMU9KSmpNTGp6WmZmK2JqV0NwQT09&dates=20220217T170000Z%2F20220217T180000Z)，或者在 2 月 17 日[点这个链接](https://zoom.us/j/92785669470)。

> 💡 **译注**：这一条日历链接里塞满了 URL 编码的会议细节（Zoom ID、密码、各地区的拨入号码），看着杂乱但都是原文的一部分，所以原样保留。它同时也说明了一件事：这类月报里的活动信息是有时效的——本文写于 2022 年 2 月，链接对应的会议早已结束，读的时候按历史资料看即可。

## **本月查询：全表搜索**

你有没有想过怎么能像搜索引擎那样一次搜索表里的所有列？用 ClickHouse 可以做到！有几种做法，都用到了一些你可能（还）不知道的 ClickHouse 特性。

**方案 1：**

```
SELECT * FROM hackernews WHERE formatRow('TSV', *) ILIKE '%i love clickhouse%'
```

这条查询用 [formatRow](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions/#formatrow) 函数把所有列拼成一个用 Tab 分隔的长字符串，然后用 `ILIKE` 在里头搜索。

**方案 2：**

```
SELECT * FROM hackernews WHERE concat(* APPLY x -> concat(toString(x), '<<>>')) ILIKE '%i love clickhouse%'
```

这条查询我们同样拼接了所有列，但分隔符不再用 Tab，而是可以自己指定，这里用的是 `<<>>`。[APPLY](https://clickhouse.com/docs/en/sql-reference/statements/select/#apply-modifier) 是个非常好用的修饰符，它能对任意表达式调用一个函数（这里是一个[高阶 lambda 表达式](https://clickhouse.com/docs/en/sql-reference/functions/#higher-order-functions)）——本例中是所有列，但你也可以用名字很贴切的 [COLUMNS 表达式](https://clickhouse.com/docs/en/sql-reference/statements/select/#columns-expression)指定一个列子集。

**方案 3：**

```
SELECT * FROM hackernews WHERE (arrayExists(x -> positionCaseInsensitiveUTF8(x, 'i love clickhouse') > 0, array(* APPLY x -> toString(x))))
```

你注意到前两种方案可能出什么问题了吗？因为所有列被简单拼成一个大字符串，一旦有人（有意或无意地）搜索的内容里包含了列分隔符，就可能跨越列边界匹配。最后这条查询改用数组把所有列装起来，再用 [arrayExists](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/#arrayexistsfunc-arr1) 函数检查是否存在某个元素包含我们要搜的短语，从而消除了这个问题。

在 [Hacker News 数据集](https://github.com/ClickHouse/ClickHouse/issues/29693)上跑这几条查询，它们都能找到那条评论：「I love clickhouse: it's simple yet flexible enough and free software.」哎呀，我们也爱 ClickHouse！

你最近写过什么觉得别人能从中受益的有趣查询吗？[在 twitter 上告诉我们](https://twitter.com/clickhousedb)，我们很想听！

> 💡 **译注**：三种写法的差别不在「能不能搜到」，而在**误匹配的来源**。方案 1、2 都是把整行压成一个字符串再做子串匹配，于是 `%` 之外还有一层隐患：分隔符本身。假如某列的值以 Tab 结尾、下一列的开头恰好是 `i love clickhouse` 的前半段，字符串拼接后就会出现原文中并不存在的连续短语。方案 3 保留列边界——`arrayExists` 是逐元素判断，元素之间天然不会拼在一起。代价是每列都要单独做一次大小写不敏感的 UTF-8 定位，宽表上比一次性字符串匹配更费 CPU。所以这类「全表搜索」适合快速排障，不适合当常规查询路径反复跑。

## **阅读角**

年初这段时间我们在读：

1. [ClickHouse 22.1 有什么新东西](https://clickhouse.com/blog/en/2022/clickhouse-v22.1-released/)——我们的 v22.1 发布博文，宣布了自动 schema 推断、跨多副本的并行查询处理、一个新的 ClickHouse 诊断工具，以及更多！
2. [Admixer 用 ClickHouse 每天聚合超过 10 亿独立用户](https://clickhouse.com/blog/en/2022/a-mixer-aggregates-over-1-billion-unique-users-a-day-using-clickhouse/)——广告技术平台 Admixer 从 MSSQL 和 Azure Table Storage 迁到 ClickHouse，现在每秒摄取超过 100 万行。
3. [把报表查询从 MongoDB 迁到 ClickHouse](https://vkontech.com/migrating-your-reporting-queries-from-a-general-purpose-db-mongodb-to-a-data-warehouse-clickhouse-performance-overview/)——MongoDB 与 ClickHouse 的分析查询基准对比。剧透：ClickHouse 更快！
4. [规模化历史流量分析：把 ClickHouse 与 ntopng 一起用](https://www.ntop.org/ntop/historical-traffic-analysis-at-scale-using-clickhouse-with-ntopng/)——用 ClickHouse 做高速 flow 采集与存储。
5. [ClickHouse Inc. 如何打造一流的工程文化](https://www.indexventures.com/perspectives/how-clickhouse-inc-is-building-a-best-in-class-engineering-culture/)——由我们自己的 Yury Izrailevsky 讲讲我们在 ClickHouse 怎么搭工程团队。（剧透：重点不是每天告诉别人该做什么。）

[ClickHouse 新采纳者](https://clickhouse.com/docs/en/introduction/adopters/)：ntop、Superwall、Muse 和 NLMK。也把你自己加进去吧！

感谢阅读。下个月见！

ClickHouse 团队

图片：由 [Fabien Maurin](https://unsplash.com/@fabienmaurin?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText) 拍摄，来自 [Unsplash](https://unsplash.com/?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText)

---

## 总结

- **2021 年最值得记住的是 Keeper**：它让 ClickHouse 真正成为单二进制，且因为协议兼容，顺手给了 Hadoop / Kafka 用户一个 ZooKeeper 的替代品。
- **`Too many parts` 的正解是 `async_insert`**：不要再在客户端手写攒批逻辑，服务端本来就是最适合做这件事的位置。
- **全表搜索优先选数组方案**：`formatRow` / `concat` 的字符串拼接会出现跨列误匹配，`arrayExists` 保住了列边界，代价是宽表上 CPU 更高。
- **`APPLY` + `COLUMNS` 是这类查询的地基**：它让你不必写 20 个列名就能把函数套到整行或某个子集上，理解了这个修饰符，三种写法一眼就懂。
- **月报里的活动信息只对当时有效**：日历链接、Zoom 房间、报名入口都会过期，读历史简报时把它们当史料。
