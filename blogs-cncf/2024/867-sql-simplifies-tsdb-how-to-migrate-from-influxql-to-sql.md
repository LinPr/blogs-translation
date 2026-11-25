# SQL 简化 TSDB——如何从 InfluxQL 迁移到 SQL

> 原文标题：SQL simplifies TSDB – how to migrate from InfluxQL to SQL
> 原文链接：https://www.cncf.io/blog/2024/07/10/sql-simplifies-tsdb-how-to-migrate-from-influxql-to-sql/
> 发布日期：2024-07-10

---

## 核心要点

- InfluxQL 不是 SQL 方言，只是长得像 SQL：它默认返回时间列并按时间升序、必须选到 field 列才有结果、用 `SLIMIT`/`SOFFSET` 按序列切分，这些都是为时序专门设计的语法。
- Flux 是 DataFrame 风格的语言，只存在于 InfluxDB V2，V1 没实现、V3 已放弃——官方理由是学习曲线太陡、维护成本不可持续。
- SQL 胜在五十多年的关系代数理论根基与生态：InfluxDB V3 与 GreptimeDB 都以 SQL 为主查询语言。
- 迁移差异集中在九处：时间列处理、序列切分、区间字面量、data/tag 列区分、函数名（`MEAN`→`AVG`）、标识符引号、`JOIN`、时间窗口、连续聚合。
- InfluxQL 不支持 `JOIN`；`SELECT * FROM "h2o_feet", "h2o_pH"` 只是分别读两个 measurement，不是关联查询。
- 时序场景 SQL 的短板是成本与开窗：需要靠 `RANGE QUERY` 这类扩展补上按时间窗口聚合的能力。

## 导读

这篇文章回答一个很具体的问题：数据已经用 InfluxDB line protocol 写进了时序库，怎么把手上那堆 InfluxQL 查询翻译成 SQL。作者先把三种查询语言摆在一起做能力与命运的对比（InfluxQL 是长得像 SQL 的 DSL，Flux 是学不动、已被官方放弃的 DSL，SQL 是有理论根基的通用语言），再给出九组逐条对照的迁移规则，每条都带可执行的 InfluxQL / SQL 代码。读完后你能直接照表改查询，也能理解为什么 InfluxDB V3 和 GreptimeDB 都往 SQL 上靠。

---

这篇文章介绍了 InfluxQL、Flux 与 SQL 作为查询语言之间的差异。SQL 是查询时序数据更常见、更通用的语言，因此从 InfluxQL 迁移到 SQL 正成为越来越明显的趋势。

GreptimeDB 以 SQL 作为主查询语言。用户一旦通过 InfluxDB line protocol 或其他 API 把数据写入 GreptimeDB，一个常见的问题就会出现：我要怎么分析写进去的数据？具体来说，已有的 InfluxQL 查询该怎么迁到 SQL 查询？

为了回答上面这个问题，本文梳理 InfluxDB 的查询语言（InfluxQL 或 Flux）与 SQL 之间的差异，并给出一份从 InfluxQL 迁到 SQL 的速查表。

## 查询语言概览

### InfluxQL

[InfluxQL](https://docs.influxdata.com/influxdb/v1/query_language/) 是 InfluxDB V1 的主查询语言。它是一种类 SQL 的查询语言，但不是 SQL 方言。下面是几个 InfluxQL 查询的例子：

```
SELECT * FROM h2o_feet;
SELECT * FROM h2o_feet LIMIT 5;
SELECT COUNT("water_level") FROM h2o_feet;
SELECT "level description", "location", "water_level" FROM "h2o_feet";
SELECT *::field FROM "h2o_feet";
```

InfluxDB 设计开发的年代，数据库开发者远没有今天这么多。因此，尽管 InfluxQL 努力贴近 SQL 语法，要可靠地实现关系代数所支撑的基础 SQL 能力、再叠加时序查询扩展，难度相当大。

InfluxQL 转而实现了一套专为时序数据分析设计的功能与语法。举例来说，所有 InfluxQL 查询默认按时间戳升序返回时间列，并且所有查询都必须包含 field 列才会返回结果。

此外，它还专门设计了用于「按时间序列」而非「按行」查询的特殊语法。

本质上，InfluxQL 是从「以数值指标为核心的时序数据分析」这一原始需求中长出来的。随着 InfluxDB 演进，InfluxQL 也支持了连续查询（continuous query）和保留策略（retention policy），以解决部分实时数据处理需求。

虽然 InfluxQL 在 InfluxDB V2 里仍可使用，但它面临[一系列由模型不匹配带来的挑战](https://docs.influxdata.com/influxdb/v2/query-data/influxql/)，因为 InfluxDB V2 主要推行的是 Flux 查询语言。

继续阅读

- 把 Grafana 面板从 InfluxQL [转成 PromQL](https://www.cncf.io/blog/2023/03/10/open-source-metrics-monitoring-with-prometheus-influxdb-and-grafana/)
- 了解[基础设施监控基础](https://www.cncf.io/blog/2023/09/21/infrastructure-monitoring-basics-with-telegraf-influxdb-and-grafana/)
- 我们能否[标准化查询语言](https://www.cncf.io/blog/2023/08/03/streamlining-observability-the-journey-towards-query-language-standardization/)？
- 现在就注册 [KubeCon + CloudNativeCon North American 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

### Flux

[Flux](https://docs.influxdata.com/flux/v0/) 是 InfluxDB V2 的主查询语言。与 InfluxQL 那种类 SQL 语法不同，Flux 采用 DataFrame 风格的语法。写过 Elixir 程序的开发者会觉得这套语法很眼熟。以下是几个 Flux 查询的例子：

```
from(bucket: "example-bucket")
    |> range(start: -1d)
    |> filter(fn: (r) => r._measurement == "example-measurement")
    |> mean()
    |> yield(name: "_result")
```

Flux 的设计目标是支持跨多种数据源对时序数据做联合分析，因此用户可以同时从时序数据库（InfluxDB）、关系型数据库（PostgreSQL 或 MySQL）以及 CSV 文件里取数据来分析。例如，上面例子里的 `from(bucket)` 可以换成 `sql.from` 或 `csv.from`，从其他来源取数。

Flux 只能用于 InfluxDB V2；V1 里没有实现，到 [V3 已被放弃](https://docs.influxdata.com/flux/v0/future-of-flux/)。理由很明显：学习曲线太陡。没有专业的语言开发者，一边扩展语法、一边修各种设计与实现问题几乎是不可能的，工程成本因此不可持续。

### SQL

SQL（Structured Query Language，结构化查询语言）是数据分析师熟悉的东西，建立在关系代数之上。

与为特定业务场景量身定制的 DSL 不同，SQL 有坚实的理论基础。自 E. F. Codd 发表那篇开创性论文[《A Relational Model of Data for Large Shared Data Banks》](https://www.seas.upenn.edu/~zives/03f/cis550/codd.pdf)以来，关系型数据库的研究已经繁荣了五十多年。

尽管各家 SQL 数据库都有自己的扩展、有时也让用户困惑，但基础的查询与分析能力在所有 SQL 数据库里都是一致实现的，因为这些能力由关系代数支撑。一二十年前，也许还有人争论 SQL 是否还有价值；但今天，SQL 无疑已经重新确立了它作为数据分析默认选择的地位。多年间 SQL 被持续改进与扩展，并通过一系列经过验证的实现被全球广泛采用。

SQL 是 InfluxDB V3 与 GreptimeDB 的主查询语言。两者现在都建议用户用 SQL 分析时序数据。

在 GreptimeDB 里，[你可以用标准 SQL 查询数据](https://docs.greptime.com/user-guide/query-data/sql)：

```
SELECT ts, idc, AVG(memory_util)
FROM system_metrics
GROUP BY idc
ORDER BY ts ASC;
```

SQL 坚实的理论基础，帮助新兴时序数据库可靠地实现复杂的查询逻辑与数据管理任务。同时，更广阔的 SQL 生态也让新兴时序数据库能快速接入数据分析技术栈。例如，在之前的[输入行为分析演示](https://greptime.com/blogs/2024-03-19-keyboard-monitoring)中，我们利用 GreptimeDB 对 MySQL 协议的支持，展示了 GreptimeDB 与 Streamlit 的集成，用来做时序可视化。

## 时序分析的挑战

### SQL

虽然 SQL 有坚实的理论基础和更广的分析生态，传统 SQL 数据库在处理时序数据时却会吃亏，主要原因是数据体量太大。

时序数据单个数据点提供的价值往往非常低。设备上传的多数指标并不会被专门处理，上报的健康状态也不需要特别关注。因此，时序数据存储的成本效率至关重要。如何利用现代云的通用存储来降低成本、如何用时序专用压缩算法，是时序数据库的关键命题。

此外，要从海量时序数据里高效提取关键信息，往往需要特定的查询扩展来做优化。GreptimeDB 对 [RANGE QUERY](https://docs.greptime.com/user-guide/query-data/sql#aggregate-data-by-time-window) 的支持——帮助用户在指定时间窗口内做数据聚合——就是这样一个例子。

> 💡 **译注**：为什么「单个数据点价值很低」这句话决定了整个时序数据库的设计？因为它把优化目标从「查询灵活性」换成了「每字节成本 × 每查询扫描量」。一个每秒采一次的指标，一天 86400 个点，其中 86399 个点都在说「一切正常」——为它们保留精确到毫秒的索引和行式存储，纯属浪费。这也是时序库普遍采用列式存储 + 时间分区 + 专用编码（delta-of-delta 时间戳、Gorilla/XOR 浮点）的原因：查询通常只碰少数几列、且总按时间范围裁剪，行式布局会把这些优势全部浪费掉。反过来说，当你需要 JOIN 大量维度表、做即席分析时，时序库的这套取舍就变成了短板——这就是下文要迁移到 SQL 生态、同时又要保留 `RANGE QUERY` 这类扩展的原因。

### Flux

学习曲线本身就基本宣判了这门方言的死刑。如前所述，作为只由单一厂商支持的 DSL，Flux 在语言健壮性、性能优化和生态建设上都面临巨大挑战。而这家唯一的支持厂商已经放弃了 Flux 的后续开发，使它成了一门属于过去的语言。

### InfluxQL

虽然 InfluxQL 语法看起来像 SQL，但那些微妙的差异会让人很挫败。尽管它努力模仿 SQL 语法，InfluxQL 本质上仍是一门为「以指标为核心的时序分析」量身定制的 DSL。它在开发与维护成本上的挑战，和 Flux 面临的是同一类问题。

例如，InfluxQL 不支持 `JOIN` 查询。虽然你可以写 `SELECT * FROM "h2o_feet", "h2o_pH"` 这样的语句，但它只是分别从两个 measurement 读取数据：

```
> SELECT * FROM "h2o_feet", "h2o_pH"

name: h2o_feet
--------------
time                   level description      location       pH   water_level
2015-08-18T00:00:00Z   below 3 feet           santa_monica        2.064
2015-08-18T00:00:00Z   between 6 and 9 feet   coyote_creek        8.12
[...]
2015-09-18T21:36:00Z   between 3 and 6 feet   santa_monica        5.066
2015-09-18T21:42:00Z   between 3 and 6 feet   santa_monica        4.938

name: h2o_pH
------------
time                   level description   location       pH   water_level
2015-08-18T00:00:00Z                       santa_monica   6
2015-08-18T00:00:00Z                       coyote_creek   7
[...]
2015-09-18T21:36:00Z                       santa_monica   8
2015-09-18T21:42:00Z                       santa_monica   7
```

此外，尽管 InfluxDB V3 因用户强烈的迁移需求而仍然支持 InfluxQL，但 V3 主要推行的是基于 SQL 的查询。因此可以说，InfluxQL 同样在退场。

## 迁移到 SQL 分析

今天，许多既有的时序数据分析逻辑是用 InfluxQL 写的。本节梳理 InfluxQL 与 SQL 的核心差异，并说明如何从 InfluxQL 迁到 SQL。

下图把九项差异按「InfluxQL 隐式约定 → SQL 显式写法」逐条对齐，并标出哪些只是改写、哪些真的改变了语义：

{{< figure src="/images/posts/cncf/867-sql-simplifies-tsdb-how-to-migrate-from-influxql-to-sql/01-mapping.svg"
    caption="InfluxQL 到 SQL 的迁移映射：左列是 InfluxQL 的隐式约定，右列是 SQL 里必须显式写出的等价形式，中间一列标注差异项；橙色项是真的改变了语义、结果会不同，灰色项只是语法改写。" >}}

### 时间戳列

应用逻辑迁移时的一个关键差异是：**SQL 不会特殊对待时间列，而 InfluxQL 默认返回时间列并按时间戳升序排序**。SQL 查询需要显式指定时间列才能把时间戳带进结果集，也需要手动指定排序逻辑。

```
-- InfluxQL
SELECT "location", "water_level" FROM "h2o_feet";
-- SQL
SELECT ts, location, water_level FROM h2o_feet ORDER BY ts ASC;
```

写入数据时，InfluxQL 会自动用当前时间填充时间列，而 SQL 需要手动指定时间列的值。如果要用当前时间，必须显式写出来：

```
-- InfluxQL
INSERT INTO "measurement" (tag, value) VALUES ('my_tag', 42);
-- SQL
INSERT INTO measurement (ts, tag, value) VALUES (NOW(), 'my_tag', 42);
```

InfluxQL 不支持在一条 INSERT 语句里插入多行，而 SQL 数据库通常支持：

```
INSERT INTO measurement (ts, tag, value) VALUES (NOW(), 'my_tag_0', 42), (NOW(), 'my_tag_1', 42);
```

另外，InfluxQL 用 `tz()` 函数指定查询时区，SQL 通常有其他设置时区的方式。GreptimeDB 支持 [MySQL](https://docs.greptime.com/user-guide/clients/mysql#time-zone) 与 [PostgreSQL](https://docs.greptime.com/user-guide/clients/postgresql#time-zone) 语法来设置时区。

### 时间序列

InfluxQL 实现了按时间序列粒度查询的语法，例如 `SLIMIT` 和 `SOFFSET`。

`SLIMIT` 限制结果集中每条时间序列返回的数据点数量。例如 `SLIMIT 1` 表示：对每条满足过滤条件的时间序列，最多返回一个结果。

SQL 并非专为时序分析设计，因此需要一些变通写法：

```
SELECT DISTINCT ON (host) * FROM monitor ORDER BY host, ts DESC;
```

这个查询为每条以 host 标签区分的时间序列返回一条结果：

```
+-----------+---------------------+------+--------+
| host      | ts                  | cpu  | memory |
+-----------+---------------------+------+--------+
| 127.0.0.1 | 2022-11-03 03:39:58 |  0.5 |    0.2 |
| 127.0.0.2 | 2022-11-03 03:39:58 |  0.2 |    0.3 |
+-----------+---------------------+------+--------+
```

### 区间字面量

InfluxQL 的区间语法形如 `1d` 或 `12m`，而 SQL 有标准的时间区间语法：

```
INTERVAL '1 DAY'
INTERVAL '1 YEAR 3 HOURS 20 MINUTES'
```

### 数据列与标签列

InfluxQL 在模型层面区分数据列（data column）与标签列（tag column）；只 SELECT 标签列的查询不会返回数据。InfluxQL 还支持 `::field` 与 `::tag` 后缀来指定数据列或标签列，从而允许同名列共存。

SQL 标准不区分数据列与标签列，把它们都当作普通列处理。不过具体实现可能会以不同方式映射这些概念。例如 GreptimeDB 的[数据模型](https://docs.greptime.com/user-guide/concepts/data-model)就区分时间戳列、标签列与数据列，并有相应的映射规则。

### 函数名

有些函数名在 InfluxQL 与 SQL 中不同。例如 InfluxQL 的 `MEAN` 函数对应 SQL 的 `AVG` 函数。

不过许多其他函数，比如 `COUNT`、`SUM`、`MIN`，在两种语言里是一样的。

### 标识符

在 InfluxQL 里，标识符总是用双引号包裹；而 SQL 支持不带引号的标识符。

值得注意的是，SQL 标识符默认大小写不敏感。如果需要区分大小写，标识符应当用合适的引号包裹。在 GreptimeDB 中默认使用双引号；但当通过 MySQL 或 PostgreSQL 客户端连接时，会遵循对应方言的语法。

InfluxQL 与 SQL 在标识符用法上的差异示例如下：

{{< figure src="/images/posts/cncf/867-sql-simplifies-tsdb-how-to-migrate-from-influxql-to-sql/02-identifiers.svg"
    caption="标识符规则对比：InfluxQL 强制双引号且大小写敏感；SQL 允许裸标识符并按方言折叠大小写（MySQL/PostgreSQL 行为不同），写迁移脚本时这是最容易静默出错的一处。" >}}

### JOIN

InfluxQL 不支持 JOIN 查询，而 JOIN 支持正是 SQL 数据库的基础能力之一：

```
-- Select all rows from the system_metrics table and idc_info table where the idc_id matches
SELECT a.* FROM system_metrics a JOIN idc_info b ON a.idc = b.idc_id;

-- Select all rows from the idc_info table and system_metrics table where the idc_id matches, and include null values for idc_info without any matching system_metrics
SELECT a.* FROM idc_info a LEFT JOIN system_metrics b ON a.idc_id = b.idc;

-- Select all rows from the system_metrics table and idc_info table where the idc_id matches, and include null values for idc_info without any matching system_metrics
SELECT b.* FROM system_metrics a RIGHT JOIN idc_info b ON a.idc = b.idc_id;
```

这些是 [GreptimeDB 中的 JOIN 查询](https://docs.greptime.com/reference/sql/join)示例，它支持：

- INNER JOIN
- LEFT JOIN
- RIGHT JOIN
- FULL OUTER JOIN

### 时间窗口查询

InfluxQL 的 `GROUP BY` 语句支持传入时间窗口，以便在指定长度的时间窗口内聚合数据。

SQL 没有这样专门的查询能力；最接近的等价物是 `OVER ... PARTITION BY` 语法，但理解起来相当复杂。

GreptimeDB 实现了自己的 [RANGE QUERY 扩展语法](https://docs.greptime.com/user-guide/query-data/sql#aggregate-data-by-time-window)：

```
SELECT 
    ts, 
    host, 
    avg(cpu) RANGE '10s' FILL LINEAR
FROM monitor
ALIGN '5s' TO '2023-12-01T00:00:00' BY (host) ORDER BY ts ASC;
```

### 连续聚合

InfluxQL 支持[连续聚合](https://docs.influxdata.com/influxdb/v1/query_language/continuous_queries/)，它对应 SQL 中物化视图（materialized view）这一标准概念。

不过大多数 SQL 数据库里物化视图的实现仍相当脆弱，属于需要进一步探索的领域。[GreptimeDB 支持连续聚合](https://greptime.com/blogs/2024-06-04-flow-engine)，基于其流引擎来满足这类需求。

## 结论

至此可以把三种查询语言的差异收在一起看。InfluxQL 与 Flux 由 InfluxDB 使用、专为处理时序数据而创造，而 SQL 是关系型数据库中广泛使用的查询语言。它坚实的理论基础与丰富的生态，让数据分析师能快速上手，并用有效的工具做时序数据分析。

GreptimeDB 原生支持 SQL 查询。想了解更多请访问我们的[主页](https://greptime.com/)，或[创建一个免费的云服务](https://console.greptime.cloud/signup)实例开始试用。

#### 关于 Greptime

我们帮助那些产生大量时序数据的行业——例如车联网（CV）、IoT 与可观测性——高效地实时挖掘数据中隐藏的价值。

从任何设备访问[最新版本](https://www.greptime.com/resources)即可开始，充分利用你的数据。

- [GreptimeDB](https://github.com/GreptimeTeam/greptimedb)，用 Rust 编写，是一个分布式开源时序数据库，为可伸缩性、效率与强大分析能力而设计。
- [边云一体 TSDB](https://greptime.com/product/carcloud) 专为 IoT 中边缘存储与计算的独特需求而设计。它通过把多模态边缘侧数据库与云端 GreptimeDB Enterprise 集成，应对边缘数据的指数级增长。这一组合降低了流量、计算与存储成本，同时提升了数据时效性与业务洞察。
- [GreptimeCloud](https://www.greptime.com/product/cloud) 是基于 GreptimeDB 构建的全托管云数据库即服务（DBaaS）方案。它高效支撑可观测性、IoT 与金融等领域的应用。

在 [GitHub](https://github.com/GreptimeTeam/greptimedb) 上给我们点星，或加入 GreptimeDB 社区的 [Slack](https://www.greptime.com/slack) 与大家交流。你也可以到我们的[贡献页面](https://github.com/GreptimeTeam/greptimedb/contribute)找些有趣的 issue 开始参与。

---

## 总结

- 先分清定位：InfluxQL 是「长得像 SQL 的时序 DSL」，Flux 是 DataFrame 风格的 DSL，SQL 是通用关系代数语言。前两者是单一厂商的方言，后者是行业共同资产。
- 两种 DSL 退场的机制不同但结局相同：Flux 因学习曲线与维护成本被官方放弃，InfluxQL 因模型不匹配在 V2/V3 里退居兼容位。
- 迁移的真正工作量集中在「隐式约定变显式」：时间列要自己选、自己排序、自己在 INSERT 里填值，序列粒度要用 `DISTINCT ON` 之类变通、开窗要用 `RANGE QUERY` 扩展。
- 最容易被静默搞错的两处是标识符大小写与 `MEAN`→`AVG` 这类函数改名——它们不会报错，只会算错或返回空结果。
- 收益是 JOIN、物化视图（连续聚合）和整个 SQL 工具生态；代价是时序场景要额外靠 `RANGE QUERY` 这类扩展补回开窗聚合能力。
- 一句话概括：SQL 不是为时序发明的，但它的理论根基让时序数据库能在「通用的分析能力」与「专用的存储优化」之间各取所需。