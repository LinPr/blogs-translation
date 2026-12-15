# ClickHouse 23.2 版本发布

> 原文标题：ClickHouse Release 23.2
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-02
> 发布日期：2023-03-08
> 原文作者：ClickHouse

---

## 核心要点

- 23.2 共包含 **18 个新功能、30 项性能优化、43 个 bug 修复**，重点在 SQL 语言能力与集成生态。
- `PREWHERE` 从固定两级读取改为**多级按列压缩大小排序的过滤**，需开启 `enable_multiple_prewhere_read_steps=1`，在大宽列上过滤时收益明显。
- 新增对 **Apache Iceberg** 格式的读取支持（目前仅 v1，v2 即将到来），入口是 `iceberg` 表函数与 `Iceberg` 表引擎。
- 新增聚合函数 `corrMatrix`，一条 SQL 就能算出多列之间的**皮尔逊相关系数矩阵**，替代过去需要多条查询或复杂 `arrayJoin` 的写法。
- 开源 Kafka Connect Sink 连接器现已兼容 **Amazon MSK**；Metabase 的 ClickHouse 插件正式 **GA**，并已进入 Metabase Cloud。
- 官方对该版本的定位是「多项 SQL 语言特性 + 更广泛的集成支持」，四组头条分别覆盖读取优化、数据湖格式、统计函数与连接器。

## 导读

这篇文章是 ClickHouse 23.2 版本的发布说明，逐项介绍该版本最值得关注的四类变化：查询读取优化、数据湖格式支持、统计函数、以及连接器生态。文章用英国房价数据集和 GitHub Events 数据集给出可直接复跑的例子，把每个特性的使用方式和收益量化出来。读者读完可以判断哪些新特性值得在自己的集群上打开、哪些还需要等待后续版本补全（例如 Iceberg v2 和快照查询）。最后附带版本变更日志、演示文稿与网络研讨会录像的链接。

---

## 发布概览

发布列车继续向前。我们非常高兴分享 23.2 中的更新。

另外，23.3 的发布日期已经确定，请[立即注册](https://clickhouse.com/company/events/v23-3-release-webinar)，参加 3 月 30 日上午 9:00（PST）/ 下午 6:00（CEST）的社区电话会议。

<iframe width="720" height="405" src="https://www.youtube.com/embed/2o0vRMMIrkY" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## 发布摘要

- 18 个新功能。

- 30 项性能优化。

- 43 个 bug 修复。

其中包含多项 SQL 语言特性与更广泛的集成支持。不过和往常一样，有几个头条项值得单独一看：

## 多级 PREWHERE（Alexander Gololobov）

`PREWHERE` 子句从 ClickHouse 的第一个开源版本起就已经存在。这项优化的目的是减少查询需要读取的行数，在 22.2 之前它采用两步执行流程。查询运行时，首先用表的主键确定需要读取的 granule。这会得到一组 granule，每个包含若干行（默认 8192 行）。然而，这些 granule 内部并非所有行都匹配主键上的过滤条件——因为一个 granule 可能覆盖一个取值区间，也可能因为 WHERE 条件并没有用到主键。为了挑出正确的行、并且在读取 `SELECT` 涉及的列之前就完成裁剪，再做一层过滤是有价值的。这一步在读取的第二阶段由 PREWHERE 完成，它允许在 WHERE 子句中对主键列和非主键列做进一步过滤。这要求 granule 被读取并以线性扫描的方式过滤。

ClickHouse 会基于内部启发式规则把列挪到 PREWHERE 阶段。当自动选择效果不佳时，用户也可以用显式的 `PREWHERE` 子句手动指定列。这些列各自在这第二阶段独立过滤，只有同时满足管线后段所有条件的行才会保留。

下面是我们对它的示意：

![single-step-prewhere(1).png](https://clickhouse.com/uploads/single_step_prewhere_1_e6154d44c9.png)

在 23.2 中，这个 prewhere 优化被拆分成多个步骤。列按**非压缩大小从小到大**的顺序依次过滤。在某一列上应用过滤后识别出的行，可以用来进一步减少后续步骤要扫描的 granule。由于每一步都变得更高效，所有步骤加起来的总成本反而下降了。下面是我们对它的示意：

![multi-step-prewhere.png](https://clickhouse.com/uploads/multi_step_prewhere_c39d7d2f2f.png)

这一行为目前需要通过设置 `enable_multiple_prewhere_read_steps=1` 手动开启。开启后，在多数情况下同时设置 `move_all_conditions_to_prewhere` 是合理的。虽然它还没有默认打开，但我们建议用户在自己的查询上试一试，并把结果反馈到我们的 [Slack 社区](https://clickhousedb.slack.com/signup#/domain-signup)或 [GitHub issue](https://github.com/ClickHouse/ClickHouse/issues/new?assignees=&labels=performance&template=70_performance-issue.md&title=)。我们预期能看到可观的性能提升，尤其是在按大列过滤时。

> 💡 **译注**：为什么要「从小到大」排？因为多级 PREWHERE 每多做一步，后续步骤能跳过的 granule 就更多；把开销最小、选择性最高的列放在最前面，可以用几乎免费的扫描先砍掉绝大部分行，后面的步骤即使扫描大列也只剩很少数据。反过来说，如果先扫一个几十 GB 的 String 列，前一步的收益就抵不上它的开销了——这也是官方只敢让用户手动开启、暂不默认启用的原因。

## Iceberg，就在前方——支持 Apache Iceberg（ucasFL）

23.2 带来了对 [Apache Iceberg 格式](https://iceberg.apache.org/)的读取支持。

### 什么是 Apache Iceberg？

Apache Iceberg 最初由 Netflix 开发，是一种高性能表格式，独立于任何特定的 SQL 引擎——因此任何 SQL 引擎都可以查询它，现在也包括 ClickHouse。

这种表格式越来越流行，并且迅速成为数据湖中管理数据的行业标准。虽然 Parquet 已经确立了作为数据湖首选数据文件格式的地位，但「表」通常只是表示成桶或目录中的一组文件。对于临时查询这通常够用，但管理大规模数据集很笨重，也意味着像 ClickHouse 这样的工具所提供的表抽象充其量只是松散约定，既不支持 schema 演进，也没有写入一致性保证。对 ClickHouse 来说最关键的是，这种方式依赖文件列举操作——在 s3 这类对象存储上代价可能很高。数据过滤要求把所有数据都打开读一遍，除了按命名规则用 glob 模式做有限的文件裁剪之外别无他法。

Iceberg 的目标是以开放、可访问的方式把类 SQL 表的能力带给数据湖中的文件，从而解决这些挑战。具体来说，Iceberg 提供：

- 支持 schema 演进，能追踪表随时间发生的变化
- 能够为数据创建快照，每个快照定义一个特定版本。这些版本可以被查询，让用户在多个世代之间「时间旅行」。
- 支持快速回滚到数据的先前版本
- 自动对文件分区以辅助过滤——历史上用户需要手工完成这件容易出错的事，并在每次更新时维护它。
- 元数据，查询引擎可以利用它做更高级的规划与过滤。

这些表能力由 manifest 文件提供。manifest 维护底层数据文件的历史，并完整描述它们的 schema、分区和文件信息。这层抽象支撑了不可变快照，并以层级结构高效组织、追踪一张表随时间的所有变化。

重要的是，底层文件格式并不改变，Apache Iceberg 支持 Parquet、ORC 和 Avro。

### ClickHouse 的支持

ClickHouse 目前支持读取 Iceberg 格式的 v1（v2 支持即将到来！），入口是 `iceberg` 表函数和 `Iceberg` 表引擎。下面我们以[英国房价数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)为例，计算英格兰过去 20 年平均房价最贵的城镇以及它们最贵的街道。该数据集是公开的，这些查询在你自己的 ClickHouse 实例上应当可以复现。

使用表函数：

```sql
SELECT
    town,
    round(avg(price)) AS avg_price,
    argMax(street, price) AS street
FROM iceberg('https://datasets-documentation.s3.eu-west-3.amazonaws.com/house_prices_iceberg/')
GROUP BY town
HAVING street != ''
ORDER BY avg(price) DESC
LIMIT 10

┌─town──────────────┬─avg_price─┬─street─────────┐
│ GATWICK           │  28232812 │ NORTH TERMINAL │
│ VIRGINIA WATER    │    903457 │ WEST DRIVE     │
│ CHALFONT ST GILES │    830274 │ PHEASANT HILL  │
│ COBHAM            │    720600 │ REDHILL ROAD   │
│ BEACONSFIELD      │    690689 │ AYLESBURY END  │
│ ESHER             │    638641 │ COPSEM LANE    │
│ KESTON            │    606303 │ WESTERHAM ROAD │
│ GERRARDS CROSS    │    601461 │ NARCOT LANE    │
│ ASCOT             │    559106 │ BAGSHOT ROAD   │
│ WEYBRIDGE         │    552827 │ THE HEIGHTS    │
└───────────────────┴───────────┴────────────────┘

10 rows in set. Elapsed: 18.151 sec. Processed 27.07 million rows, 1.37 GB (1.49 million rows/s., 75.50 MB/s.)
```

等价的表引擎写法：

```sql
CREATE TABLE house_iceberg
ENGINE = Iceberg('https://datasets-documentation.s3.eu-west-3.amazonaws.com/house_prices_iceberg/')

SELECT
    town,
    round(avg(price)) AS avg_price,
    argMax(street, price) AS street
FROM house_iceberg
GROUP BY town
HAVING street != ''
ORDER BY avg(price) DESC
LIMIT 10
```

除了 v2 支持，我们还计划在后续版本中支持查询指定快照——目前 ClickHouse 只查询最新快照。此外，Iceberg 提供的元数据文件包含数据文件本身的列统计信息，例如列的上界，我们计划利用它们来避免不必要的数据读取操作。

## 相关系数矩阵支持（来自腾讯的 FFFFFFFHHHHHHH）

在 23.2 中，我们新增了计算相关系数矩阵的能力。回顾一下，相关系数矩阵是一张表，包含表中所有可选值两两之间的相关系数。这是概括大数据集、识别强正相关或负相关列的一种简便方式。它被多种统计分析技术使用，而在过去，这一计算在 ClickHouse 里要么需要非常复杂的查询，要么需要多条查询。借助新的 `corrMatrix` 函数，这个查询现在变得轻而易举。

在下面的示例中，我们计算若干开发者常关注的 GitHub 指标的相关系数矩阵——其中最受关注的是 star 数。我们把范围限制在至少 100 个 star 的仓库。为此我们使用 GitHub Events 数据集，它作为我们的[测试数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/github-events)之一有文档说明，并且在我们的演示环境 [sql.clickhouse.com](https://sql.clickhouse.com?query_id=JAUTYJJXBOSATPJD9B624X) 中可供查询。

```sql
SELECT arrayMap(x -> round(x, 3), arrayJoin(corrMatrix(stars, issue_raised, follows, prs, forks, commit_comment_event, issues_commented))) AS correlation_matrix
FROM
(
    SELECT
        countIf(event_type = 'WatchEvent') AS stars,
        countIf(event_type = 'IssuesEvent') AS issue_raised,
        countIf(event_type = 'FollowEvent') AS follows,
        countIf(event_type = 'PullRequestEvent') AS prs,
        countIf(event_type = 'ForkEvent') AS forks,
        countIf(event_type = 'CommitCommentEvent') AS commit_comment_event,
        countIf(event_type = 'IssueCommentEvent') AS issues_commented
    FROM github_events
    GROUP BY repo_name
    HAVING stars > 100
)

┌─correlation_matrix──────────────────────┐
│ [1,0.298,0.003,0.22,0.552,0.063,0.291]  │
│ [0.298,1,0.035,0.376,0.223,0.104,0.557] │
│ [0.003,0.035,1,0.004,0.004,0.015,0.003] │
│ [0.22,0.376,0.004,1,0.277,0.151,0.685]  │
│ [0.552,0.223,0.004,0.277,1,0.057,0.262] │
│ [0.063,0.104,0.015,0.151,0.057,1,0.175] │
│ [0.291,0.557,0.003,0.685,0.262,0.175,1] │
└─────────────────────────────────────────┘

7 rows in set. Elapsed: 44.847 sec. Processed 5.72 billion rows, 51.60 GB (127.65 million rows/s., 1.15 GB/s.)
```

回想一下，矩阵中每个元素的值表示[皮尔逊相关系数](https://en.wikipedia.org/wiki/Pearson_correlation_coefficient)，其中 1 表示强线性关系，-1 表示负相关，0 表示完全不相关。

上面的矩阵最好用热力图来呈现。下面我们使用 Superset。

<a href='/uploads/corelation_matrix_v2_b114c5186e.png' target='_blank'><img src='/uploads/corelation_matrix_v2_b114c5186e.png'></a>

结论留给读者自己判断，但 star 数似乎与其他仓库活动的相关性都不高，可能唯一的例外是 fork 数量。

## 支持 Amazon MSK（Mark Zitnik）

上个月，我们[宣布](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once)了面向 ClickHouse 的开源 Kafka Connect Sink 进入 beta。为回应社区需求，我们现在宣布该连接器与 AWS 的托管服务 MSK 完全兼容。

## Metabase 插件 GA 发布（Serge Klochkov）

在 ClickHouse，我们坚信支持开源生态对技术被采纳、对用户成功都是根本性的。本着这一精神，本月我们[宣布](https://clickhouse.com/blog/metabase-clickhouse-plugin-ga-release)面向开源可视化工具 Metabase 的 ClickHouse 插件正式 GA。在与 Metabase 团队合作下，该插件现在也可在 Metabase Cloud 中使用。需要为 ClickHouse 寻找可视化工具的用户，我们建议观看我们与 Metabase 朋友们的[近期网络研讨会](https://www.youtube.com/watch?v=9-KtOJbszwY)。

## 实用链接

* [23.2 版本变更日志](https://github.com/ClickHouse/ClickHouse/blob/master/CHANGELOG.md#232)
* [23.2 版本演示文稿](https://presentations.clickhouse.com/release_23.2/)
* [ClickHouse 23.2 版本网络研讨会](https://www.youtube.com/watch?v=2o0vRMMIrkY)

## 总结

- 23.2 的规模是 18 个新功能、30 项优化、43 个修复，属于「数量不大但含金量高」的一个版本，头条集中在多级 `PREWHERE` 与 Iceberg 读取上。
- 多级 `PREWHERE` 需要显式设置 `enable_multiple_prewhere_read_steps=1`，配合 `move_all_conditions_to_prewhere` 使用；建议先在测试查询上验证再上生产，官方仍在收集社区反馈。
- Iceberg 支持目前只覆盖 v1 读取，且只读最新快照；如果业务依赖 snapshot 时间旅行或 v2 的删除文件，需要等后续版本。
- `corrMatrix` 把「多列两两相关」从多条查询压缩成一条，示例中扫了 57.2 亿行、51.6 GB 数据只用了约 45 秒，适合做探索性分析的第一刀。
- 生态侧的两个进展——Kafka Connect Sink 兼容 MSK、Metabase 插件 GA——不涉及引擎内部，但对「把 ClickHouse 接进现有数据栈」的团队更直接有用。
