# OONI 用 ClickHouse 支撑其互联网审查测量

> 原文标题：OONI Powers its Measurement of Internet Censorship with ClickHouse
> 原文链接：https://clickhouse.com/blog/ooni-analyzes-internet-censorship-data-with-clickhouse
> 发布日期：2023-05-19
> 原文作者：Elissa Weve

---

## 核心要点

- OONI 用一张 **14 亿行、32 列**的 `fastpath` 表（`ReplacingMergeTree`，`ORDER BY (measurement_start_time, report_id, input)`）承载全部测量元数据，取代了此前 MongoDB + PostgreSQL + 平文件的拼装。
- 一条扫过约 **5900 万行**的按天聚合查询在 **600 毫秒**内返回；此前同类重查询在 PostgreSQL 上最长要 **20 分钟**。
- 换到 ClickHouse 后磁盘占用降为原来的 **1/2**。
- 此前为了在 PostgreSQL 上做聚合，他们必须维护预计算好的 counter 表；现在可以直接在明细数据集上聚合，数据管道因此简化。
- 架构收敛成「原始数据留 S3 + 元数据进一张主表」，一次简化让研究者迭代更快，也支撑了测量的实时发布。
- 这套能力直接服务于人权工作：审查事件发生时，研究者能立刻在 10 亿行量级的数据上看出封锁模式。

## 导读

OONI（Open Observatory of Network Interference）是一个非营利的自由软件项目，靠全球志愿者的 OONI Probe 测量各网络的审查与干扰情况，并把结果作为开放数据发布。随着测量量涨到上亿行，他们原先由平文件、MongoDB 和 PostgreSQL 组成的数据架构开始跟不上——尤其是「在明细数据上做任意聚合」这件核心诉求。这篇文章讲他们如何把这些分散的存储收敛成一张 14 亿行的 ClickHouse 主表、性能与磁盘占用各改善了多少，以及聚合查询从「必须预计算 counter 表」变成「直接查明细」对研究流程意味着什么。

---

[开放网络干扰观测站（Open Observatory of Network Interference，OONI）](https://ooni.org/)是一个非营利的自由软件项目，它赋能去中心化的努力，在全球范围记录互联网审查。OONI 提供自由软件工具，让用户测试自己的网络连接质量、检测审查、测量网络干扰。这些测试可以揭示被封锁或受限的网站、应用或服务，并帮助识别技术性的审查手段。

OONI 用 ClickHouse 处理海量数据，作为其数据存储与分析引擎。ClickHouse 让 OONI 能对其网络测量测试所收集的庞大数据执行复杂查询。它还支持生成可视化，这有助于识别数据中的趋势与模式。

## OONI 的使命与全球影响
OONI 成立于十多年前，目标是提升全球互联网审查的透明度。他们的工具之一 [OONI Probe](https://ooni.org/install/) 让用户运行网络实验，判定在所在网络上哪些网站、即时通讯应用和规避工具受到限制。

OONI 收集其全球志愿者网络产生的数据，进行分析，作为[开放数据](https://ooni.org/data/)发布，并产出[研究报告](https://ooni.org/reports/)，把发现放回具体国家、地区以及正在进行的社会或政治事件的语境中。该组织还与全球 43 个[合作组织](https://ooni.org/partners)协作，传播结论、开展倡导，并支持政策制定与法律行动。

## 从 PostgreSQL 到 ClickHouse：提升性能，简化架构
_![OONI image1.png](https://clickhouse.com/uploads/OONI_image1_ba7403f291.png)
OONI 的测量聚合工具（MAT）展示了 twitter.com 在中国、伊朗、缅甸和俄罗斯被封锁的情况[（查看看板）](https://explorer.ooni.org/chart/mat?since=2023-04-09&until=2023-05-09&time_grain=day&axis_x=measurement_start_day&axis_y=probe_cc&test_name=web_connectivity&domain=twitter.com)。_

[OONI Explorer](https://explorer.ooni.org/) 是一个开放数据平台，让用户探索已收集的数据，理解审查是通过什么技术手段实现的。他们需要一个方案，既能在 10 亿行以上的数据集上支持搜索与聚合、支撑复杂的数据可视化，又能简化他们的架构。

在 ClickHouse 之前，OONI 用平文件、MongoDB 和 PostgreSQL 存储测量实验的元数据。但由于数据集庞大，他们遭遇了性能问题。当数据集增长到数亿行，性能问题随之出现，这要求[从 OLTP 数据库迁移到 OLAP](https://clickhouse.com/blog/adding-real-time-analytics-to-a-supabase-application) 数据库。

> 💡 **译注**：这里的转折点不是「行数变多」，而是「查询形态变了」。在 PostgreSQL 上，每加一个用户可选的聚合维度（国家、ASN、测试类型、时间粒度），预计算的 counter 表就要多一套组合，组合数随维度数量指数膨胀；而 ClickHouse 的列存 + 排序键让同一张明细表能直接回答任意维度的聚合。所以迁移收益不是「快了几倍」，而是「不再需要为每种查询形态预先建表」——这才是数据管道能简化的原因。

## 数据管道：把 ClickHouse 接入 OONI 的工作流
ClickHouse 精简了 OONI 的架构，让研究者能更容易地访问数据。OONI 的首席开发者 Arturo Filastò 说：「能用一张主表简化架构，让我们迭代得更快，也能直接在数据集上跑任何查询。」Filastò 还指出，ClickHouse 的效率显著改善了他们的问题调查。「把全部数据都放在 ClickHouse 里，意味着我们能迅速回答问题，不必等查询跑几个小时才收敛，这极大地改进了我们内部的数据分析工作。」

![OONI_architecture3.jpg](https://clickhouse.com/uploads/OONI_architecture3_8c08837ddd.jpg)
_OONI 数据管道的架构：探针运行在用户设备上，定期执行测量并把结果上传到 OONI 的测量收集 API。_

[原始数据](https://github.com/ooni/spec/tree/master/nettests)（压缩后的 [JSON 文件](https://github.com/ooni/spec/tree/master/data-formats)）[存放在 S3 上](https://ooni.org/post/mining-ooni-data)，而元数据存放在一张大表里。这张表包含分析与聚合所需的全部相关元数据，比如国家、网络、时间戳、目标以及分析结果。这张大表的 schema 如下：

```sql
    CREATE TABLE fastpath
    (
        `measurement_uid` String,
        `report_id` String,
        `input` String,
        `probe_cc` String,
        `probe_asn` Int32,
        `test_name` String,
        `test_start_time` DateTime,
        `measurement_start_time` DateTime,
        `filename` String,
        `scores` String,
        `platform` String,
        `anomaly` String,
        `confirmed` String,
        `msm_failure` String,
        `domain` String,
        `software_name` String,
        `software_version` String,
        `control_failure` String,
        `blocking_general` Float32,
        `blocking_type` String,
        `test_version` String,
        `test_runtime` Float32,
        `architecture` String,
        `engine_name` String,
        `engine_version` String
    )
    ENGINE = ReplacingMergeTree
    ORDER BY (measurement_start_time, report_id, input)
    SETTINGS index_granularity = 8192;
```

这张表有 14 亿条记录、32 列，被用在大量聚合查询中，为 OONI 的[测量聚合工具（MAT）](https://explorer.ooni.org/chart/mat)和他们的内部数据分析工具提供支撑。在这份数据集上运行的聚合查询，是基于用户可配置的参数构建的，高层结构如下：

```
SELECT
countIf(anomaly = 't' AND confirmed = 'f' AND msm_failure = 'f') AS anomaly_count,
countIf(confirmed = 't' AND msm_failure = 'f') AS confirmed_count,
countIf(msm_failure = 't') AS failure_count,
countIf(anomaly = 'f' AND confirmed = 'f' AND msm_failure = 'f') AS ok_count,
COUNT(*) AS measurement_count,
[user configured grouping parameter_a],
[user configured grouping parameter_b]
WHERE
[user configured filter]
GROUP BY [user configured grouping parameter_a], [user configured grouping parameter_b]
```

下面是一个更具体的例子，读者可以自己试。OONI 界面上的下面这张可视化，产出的就是之后写的查询：
[https://explorer.ooni.org/chart/mat?test_name=web_connectivity&axis_x=measurement_start_day&since=2023-04-12&until=2023-05-12&time_grain=day](https://explorer.ooni.org/chart/mat?test_name=web_connectivity&axis_x=measurement_start_day&since=2023-04-12&until=2023-05-12&time_grain=day)

```
SELECT
	countIf (anomaly = 't' AND confirmed = 'f'
    	AND msm_failure = 'f') AS anomaly_count,
	countIf (confirmed = 't' AND msm_failure = 'f') AS confirmed_count,
	countIf (msm_failure = 't') AS failure_count,
	countIf (anomaly = 'f'	AND confirmed = 'f'
    	AND msm_failure = 'f') AS ok_count,
	COUNT(*) AS measurement_count,
	toDate (measurement_start_time) AS measurement_start_day
FROM	fastpath
WHERE
	measurement_start_time >= '2023-04-12 00:00:00'
	AND measurement_start_time < '2023-05-12 00:00:00'
	AND test_name IN ['web_connectivity']
GROUP BY	measurement_start_day
ORDER BY	measurement_start_day
```

这条查询扫描了约 5900 万行，耗时 600 毫秒。

切换到 ClickHouse 后他们看到，某些以前在 PostgreSQL 上要跑 20 分钟的重查询，在 ClickHouse 里只需几百毫秒。他们还看到数据库的磁盘占用减少了 2 倍。

在用 PostgreSQL 存实验元数据时，他们在构建 [MAT](https://explorer.ooni.org/chart/mat) 的过程中遇到性能问题，无法直接对 SQL 表做聚合。为了绕开这一点，他们用了带预计算计数的 counter 表，但这个方案依然复杂且低效。ClickHouse 让他们能直接在数据集上做聚合，不必维护中间的 counter 表示，从而简化了数据管道。

借助 ClickHouse，OONI 改进了架构，实现了更快的数据访问与分析。这让测量结果可以实时发布，帮助人权捍卫者快速响应世界各地的审查事件。

了解更多：[https://ooni.org/](https://ooni.org/)

## 总结

- **收益的实质是「查询自由度」，不只是速度。** 从 20 分钟到几百毫秒当然重要，但更关键的是 counter 表被删掉了：不用再为每种可能的聚合维度组合预先建表，研究问题可以随时变。
- **schema 设计就是查询设计。** `ORDER BY (measurement_start_time, report_id, input)` 把最常用的时间范围过滤放在排序键最左，所以那条扫 5900 万行的查询能只读相关的 granule；`ReplacingMergeTree` 则用来消解测量上报带来的重复行。
- **明细表可以替代汇总表，前提是扫描够便宜。** 列存 + 压缩让「每次查询都扫明细」变得可行，而磁盘占用反而只有原来的一半——这正是放弃预聚合的底气。
- **架构简化本身就是收益。** 平文件 + MongoDB + PostgreSQL 三套存储换成「S3 存原始数据 + 一张主表存元数据」，减少的不只是组件数量，还有每次 schema 变更时要同步的维护面。
- **开放数据的实时性有实际影响。** 测量结果能实时发布，意味着审查事件发生后研究者几乎立刻能定位模式，而不必等一批离线作业跑完。
