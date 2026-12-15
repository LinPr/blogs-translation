# ClickHouse 2022 年 3 月简报：窗口函数专治此症！

> 原文标题：ClickHouse Newsletter March 2022: There’s a window function for that!
> 原文链接：https://clickhouse.com/blog/clickhouse-newsletter-march-2022-theres-a-window-function-for-that
> 发布日期：2022-07-12

---

## 核心要点

- v22.2 的最大变化是 Projections 转正并默认开启：数据按另一种排序键或预聚合形式存在原表子目录里，查询会被自动重定向，用法上「几乎像魔法」。
- 新增 `insert_deduplication_token` 设置，可用自定义字符串判断某个 block 是否已插入，一个 INSERT 按约 100 万行切成多个 block（`max_insert_block_size` 控制），便于实现 exactly-once。
- 其余特性包括：默认表引擎（`default_table_engine`）、Ephemeral 列、实验性文本分类函数、`dictGet*` 的隐式类型转换。
- 本月查询用 UK Price Paid 数据集演示窗口函数的三种典型用法：与同邮编均价对比、用 `lagInFrame` 取上一次成交、在 `ORDER BY` 里按窗口结果排序。
- 一个有意思的数据点：Contentsquare 从 Elasticsearch 迁到 ClickHouse 后成本降 11 倍（数据量还多 6 倍）、速度提升 10 倍。
- `detectLanguage('Ich bin ein Berliner')` 返回 `'de'`——文本分类函数需要先 `SET allow_experimental_nlp_functions = 1`。

## 导读

这是 2022 年 3 月的月度简报，技术主线是 22.2 版本里的 Projections：它把「同一份数据按不同排序键再存一份」这件事变成了引擎内建的自动行为，查询优化器自己决定要不要改走 projection，用户不需要重写 SQL。本月的查询板块则是一趟窗口函数的速览，用英国房产成交的真实数据集演示三类过去很难写的查询——与分组均值对比、取同一实体的上一条记录、按窗口聚合结果排序。读完之后你对「什么时候该想起窗口函数」会有一个具体的印象。

---

欢迎阅读我们的 3 月简报，一份每月更新的 ClickHouse 好料汇总。下面你会看到我们发布的新特性、最近的 meetup 与网络研讨会录像、几个用窗口函数写成的漂亮查询，以及一些推荐阅读。

## **ClickHouse v22.2**

我们发布了 ClickHouse 22.2，你最喜欢的数据库的最新最强版本。亮点包括：

* **[Projections](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#projections)** 已可用于生产并默认启用。它们允许你把表的一部分存在原表的子目录里，通常使用不同的排序键或对原始数据做聚合——类似于物化视图，但没有那么多额外开销。用法简单得让人耳目一新：查询会被自动分析，如果需要读取的数据更少就能产出相同结果，就会被重定向到 projection。几乎像魔法一样！
* **插入时的自定义去重**——一个[新设置](https://clickhouse.com/docs/en/operations/settings/settings/#insert_deduplication_token) `insert_deduplication_token` 允许你指定一个自定义 token（任意字符串），用来判断某个 block 是否已经被插入过。如果已插入，那么后续任何带相同 token 的 block 都会被丢弃。任何 insert 语句都会创建一个 block，但大的 insert 会被切分成多个约 100 万行的 block（由 [max_insert_block_size](https://clickhouse.com/docs/en/operations/settings/settings/#settings-max_insert_block_size) 控制）。这让在 ClickHouse 里实现 exactly-once 语义更容易。注意：默认情况下 ClickHouse 已经会对完全相同的插入 block（由相同行、相同顺序组成）做去重。这个新设置在你需要时给你更多控制权。
* **默认表引擎**——你现在可以设置一个默认表引擎，这样建表时就不必再指定了。例如：

```
SET default_table_engine = 'MergeTree'
CREATE TABLE table1 (x int PRIMAY KEY (x))

```

* **[Ephemeral 列](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#ephemeral)** 可以在插入时用来计算其它列，但自身不被存储。
* **[文本分类](https://github.com/ClickHouse/ClickHouse/pull/33314)**——新增了用于检测语言、字符集、情感极性和编程语言的实验性函数。例如：

```
SET allow_experimental_nlp_functions = 1
SELECT detectLanguage('Ich bin ein Berliner')
// returns 'de'

```

* **[dictGet\* 函数里的隐式类型转换](https://github.com/ClickHouse/ClickHouse/pull/33672)**，现在你可以简化查询了！例如，当你有一个以 UInt32 为主键的字典时，可以用下面任意一种方式访问它：

```
dictGetOrNull(dict, attr, 1)
dictGetOrNull(dict, attr, '1')
dictGetOrNull(dict, attr, 1.0)
dictGetOrNull(dict, attr, toUInt8(1))
dictGetOrNull(dict, attr, toInt256(1))
```

更多细节请看[发布博文](https://clickhouse.com/blog/clickhouse-22-2-released/)和 [changelog](https://clickhouse.com/docs/en/whats-new/changelog/#clickhouse-release-v22-2-2022-02-17)。

> 💡 **译注**：Projections 的「几乎像魔法」背后其实是一个很朴素的优化：它在 `ProjectionDescription` 里保存了一份与主表不同的排序键（或聚合定义），写入时随 part 一起生成对应的 projection part。查询进来后，优化器估算「走主表要扫多少行」与「走某个 projection 要扫多少行」，选更便宜的那条路径。这就是它和物化视图的关键区别——物化视图是**另一张表**，你得自己决定查它，还要自己负责回填历史数据；projection 是 part 的一部分，对 SQL 透明，也不会出现「物化视图落后于主表」的时间窗。代价写在磁盘上：同一份数据被按多种顺序存了几份，写入放大与存储开销随之上升，所以 projections 适合「少数几个高频查询模式」，不适合给每个查询都建一个。

## Meetup 与网络研讨会

过去几周 ClickHouse 世界里办了不少 meetup 和网络研讨会。看看录像吧（喜欢的话可以 2 倍速，我们不评判）：

* [与 Contentsquare 的线上 meetup](https://youtu.be/bTz--qJpQHs)，我们了解到他们如何用 ClickHouse 支撑其体验分析平台。这是一段令人印象深刻的历程：从 Elasticsearch 迁到 ClickHouse，成本降低 11 倍（数据量还多 6 倍），速度快了 10 倍！我们还听到了 ClickHouse Proxy（Chproxy）项目，以及 Alexey 眼中 2021 与 2022 年最喜欢的 ClickHouse 特性。_亮点：从 [1:20:12](https://youtu.be/bTz--qJpQHs?t=4811) 开始听我们关于新 JSON 数据类型的计划。_
* 在 [v22.02 发布网络研讨会](https://youtu.be/6EG1whSTPg)上了解我们发布的新特性，其中包括[42:05](https://youtu.be/6EG1whSTPg?t=2525) 处关于在 S3 之上运行 ClickHouse 的即将到来的性能改进（要说的话，那些性能数字非常惊人！）。
* 旧金山湾区 meetup [请来了客座讲者](https://youtu.be/6mvngWsOd30)，来自 Materialize 和 FastNetMon。

即将举行的网络研讨会：

**ClickHouse v22.3 发布网络研讨会**
 * **时间？** 3 月 17 日（周四）8 am PDT / 4 pm GMT
[加到你的日历](https://calendar.google.com/calendar/u/0/r/eventedit?dates=20220317T160000Z/20220317T170000Z&text=ClickHouse+v22.3+Release+Webinar&location=https://zoom.us/j/91955953263?pwd%3DSXBKWW5ETkNMc1dmVWUxTUJKNm5hUT09&details=Please+click+the+link+below+to+join+the+webinar:%0D%0Ahttps://zoom.us/j/91955953263?pwd%3DSXBKWW5ETkNMc1dmVWUxTUJKNm5hUT09%0D%0A%0D%0APasscode:+139285%0D%0A%0D%0AOr+One+tap+mobile+:+%0D%0A++++US:+%2B12532158782,,91955953263%23,,,,*139285%23++or+%2B13462487799,,91955953263%23,,,,*139285%23+%0D%0A%0D%0AOr+Telephone:%0D%0A++++Dial(for+higher+quality,+dial+a+number+based+on+your+current+location):%0D%0A++++++++US:+%2B1+253+215+8782++or+%2B1+346+248+7799++or+%2B1+669+900+9128++or+%2B1+301+715+8592++or+%2B1+312+626+6799++or+%2B1+646+558+8656+%0D%0A%0D%0AWebinar+ID:+919+5595+3263%0D%0APasscode:+139285%0D%0A++++International+numbers+available:+https://zoom.us/u/asrDyM28Q&sf=true)

## 本月查询：窗口函数专治此症！

你知道 ClickHouse 有窗口函数吗？这是一个相对较新（2021 年初）但非常强大的特性。让我们快速巡览一遍那些以前难得多的事情现在能怎么做到。注意：我们会使用英国过去几十年全部房产成交的 [UK Price Paid 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid/)，所以你可以随手复现这些查询！

**查询 1：与同群组均值对比**

```
SELECT avg(price) OVER(PARTITION BY postcode1) AS postcode_avg, *
FROM uk_price_paid
WHERE type = 'flat'
ORDER BY price DESC
```

这条查询会显示英国有史以来卖出的最贵公寓，同时把所在邮编的均价作为第一列显示出来。于是我们就能看到谁真的买贵了！

**查询 2：这套房产上一次是什么时候卖掉的？**

```
SELECT
lagInFrame(date) OVER (PARTITION BY postcode1, postcode2, addr1, addr2 ORDER BY date ASC) AS previous_date,
lagInFrame(price) OVER (PARTITION BY postcode1, postcode2, addr1, addr2 ORDER BY date ASC) AS previous_price,
* FROM uk_price_paid
```

对这样的时序数据集，我们常常会想看某个实体的上一条记录。用 `lagInFrame` 就能做到。如果我们用 `first_value`，拿到的会是这套房产第一次卖出的时间（数据集只回溯到 1995 年）。

**查询 3：用窗口函数排序**

你还可以按窗口函数排序。例如，这条查询显示最贵邮编里最贵的子邮编（英国的邮编有两段）：

```
SELECT DISTINCT
    postcode1,
    postcode2,
    avg(price) OVER (PARTITION BY postcode1, postcode2) AS avg_price
FROM uk_price_paid
WHERE type = 'flat'
ORDER BY
    avg(price) OVER (PARTITION BY postcode1) DESC,
    avg_price DESC
```

注意 `ORDER BY` 子句里用了两个窗口函数。熟悉伦敦的人不会意外，这条查询排出来的是 W1S——Mayfair 与 Soho 交界处的那个邮编。

> 💡 **译注**：查询 1 里那个看起来很随意的 `PARTITION BY postcode1` 其实点出了窗口函数与 `GROUP BY` 的根本差别：`GROUP BY` 会把多行压成一行，`OVER(...)` 则把聚合值**附加**在每一行旁边，原行全部保留。这正是「最贵的公寓 + 它所在邮编的均价」能出现在同一行里的原因——用 `GROUP BY` 加自连接也能写，但要多扫一遍表、多一次 join。查询 3 更进一步：窗口函数出现在 `ORDER BY` 里，意味着排序键本身就是聚合结果，需要先算完窗口再排；这也是它能做到「先按大邮编的均价排、再按子邮编均价排」这种两层排序的原因。另外 `lagInFrame` 而不是别的数据库里的 `lag`，是 ClickHouse 窗口帧语义的实现细节：它按当前窗口帧取前一行，配合 `PARTITION BY` 在超宽表上比自连接省得多。

## 阅读角

我们最近在读：

1. [我们如何横向扩展 ClickHouse 集群](https://engineering.contentsquare.com/2022/scaling-out-clickhouse-cluster/)，来自 Contentsquare 的朋友们。他们做了一个漂亮的「ClickHouse resharding-cooker」，把 `clickhouse-backup` 和 `clickhouse-copier` 结合起来。如果你在跑 ClickHouse 集群，非常值得一读！
2. [Opensee：用 ClickHouse 每天分析 TB 级金融数据](https://clickhouse.com/blog/en/2022/opensee-analyzing-terabytes-of-financial-data-a-day-with-clickhouse/)，来自金融分析公司 Opensee 的朋友们。他们多年来一直用 ClickHouse 分析金融机构的风险画像。
3. [ClickHouse 22.2 发布博文](https://clickhouse.com/blog/clickhouse-22-2-released/)——了解最新的 ClickHouse 版本和令人兴奋的新特性，包括可用于生产的 projections、自定义去重和弹性内存限制。

[ClickHouse 新采纳者](https://clickhouse.com/docs/en/introduction/adopters/)：欢迎 [Gigasheet](https://www.gigasheet.co/)。也把你自己加进去吧！

感谢阅读。下个月见！

ClickHouse 团队

图片：由 [Fernando Venzano](https://unsplash.com/@fernandovenzano?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText) 拍摄，来自 [Unsplash](https://unsplash.com/?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText)

---

## 总结

- **Projections 的定位是「透明的物化视图」**：它省掉了手工选表与回填历史的负担，但存储与写入放大的代价仍在，只值得给少数高频查询模式建。
- **`insert_deduplication_token` 让 exactly-once 变得可控**：默认去重只认同行同序的 block，跨批次重试、或者需要按业务键去重时，自定义 token 才是可用的那一层。
- **窗口函数是「保留原行 + 附加聚合」的工具**：需要把聚合结果和明细放在同一行时（比如「这套房 vs 区域均价」），它比 `GROUP BY` 加自连接更省。
- **`lagInFrame` 是查「上一条记录」的正解**，配合实体级的 `PARTITION BY`，在房产、设备、账户这类有稳定主键的时序数据上尤其顺手。
- **`ORDER BY` 里可以直接放窗口函数**，这让多层排序（先按大区域、再按子区域）不必写子查询。
- **别忽略那段 Contentsquare 的数字**：11 倍成本下降之外还有 6 倍数据量增长，说明迁移收益不能只看单条查询的快慢。
