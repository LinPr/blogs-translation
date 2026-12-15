# Ibis 入门指南

> 原文标题：An introduction to Ibis
> 原文链接：https://clickhouse.com/blog/introduction-to-ibis
> 发布日期：2024-08-05
> 原文作者：Mark Needham

---

## 核心要点

- Ibis 是开源的 DataFrame 库，支持 **20 多种后端**（Polars、DataFusion、ClickHouse 等），以 **SQL** 作为中间表示语言，因此同一份 Python 表达式可以换后端执行。
- 装好即可连通：`pip install 'ibis-framework[clickhouse,examples]'` + 一个本地 ClickHouse 服务，用 `ibis.connect("clickhouse://")` 建立连接。
- 表达式是**惰性求值**的，可以像搭积木一样保存中间变量（如 `routes_by_carrier`）再叠加过滤、分组、聚合；`ibis.to_sql()` 能打印出最终下发的 SQL。
- 类型问题由 Ibis 在表达式层修补（`cast(int).coalesce(0)`），但**不会改动数据库里的真实列类型**。
- 连远端只需换连接串：`clickhouse://play:clickhouse@play.clickhouse.com:443?secure=True` 即可查询 ClickHouse Playground 上包括 `uk_price_paid` 在内的公开数据集。
- `topk()` 只适用于单列分组，多列分组仍要用 `agg()`。

## 导读

这篇文章回答一个具体问题：如果团队已经会用 pandas 式 API，能不能不写 SQL 就直接查 ClickHouse？作者 Mark Needham 用 Ibis 自带的 `nycflights13` 航班数据集和 ClickHouse Playground 的英国房价数据，把从建连接、建表、探查 schema、分组聚合到多表 union 的完整链路走了一遍。读完之后你能判断 Ibis 是否值得引入，也能看懂它生成的 SQL 长什么样——这一步往往决定了你要不要在生产里用它。文末还点出了 Ibis 与 ClickHouse 组合的几个局限，例如生成的 SQL 子查询偏多。

---

Ibis 是一个开源的数据帧（data frame）库，设计目标是能对接任意数据系统。它支持 20 多种后端，包括 Polars、DataFusion 和 ClickHouse。它提供 Pythonic 的接口，支持关系代数运算，这些运算会被翻译成 SQL 并下推到数据库执行。

在这篇文章里，我们来看看怎么把 [Ibis](https://ibis-project.org/) 和 ClickHouse 一起用。

原文此处嵌入了一段 YouTube 视频：<https://www.youtube.com/embed/9RRP0kc1rh8>。

## 可组合数据生态

Ibis 是所谓[「可组合数据生态」（the composable data ecosystem）](https://ibis-project.org/concepts/composable-ecosystem)的一部分。下图展示了它的位置：

![Intro to Ibis.png](https://clickhouse.com/uploads/Intro_to_Ibis_996e3e461f.png)

在这张图里，Ibis 扮演的是用户接口的角色。与大多数其他 DataFrame 库不同的是，Ibis 用 SQL 作为中间表示语言（intermediate representation），这让它更容易和不同的后端沟通。

> 💡 **译注**：这一选择是 Ibis 能在 20 多个后端之间切换的根本原因。多数 DataFrame 库（比如 pandas）把算子写成 Python 函数调用，每换一个后端就要重写一套执行器；Ibis 则统一先把表达式降成一棵抽象语法树，再序列化成各后端方言的 SQL。代价是表达能力被 SQL 的边界约束，好处是「一次编写、多引擎执行」以及可以直接复用数据库自身的优化器。

{{< figure src="/images/posts/clickhouse/blog-0590-introduction-to-ibis/01-flow.svg" caption="Ibis 的执行链路：Python 表达式先构建成与后端无关的抽象语法树，再编译成目标方言的 SQL 下发，最终由 ClickHouse 完成压缩与向量化执行。" >}}

## 安装 Ibis 与 ClickHouse

先安装 Ibis、它的示例数据，以及 ClickHouse。

```
pip install 'ibis-framework[clickhouse,examples]'
```

如果还没有运行中的 ClickHouse Server，先启动一个：

```
curl https://clickhouse.com/ | sh
./clickhouse server
```

ClickHouse 跑起来之后，我们就可以开始了！

## 把一个 Ibis 示例数据集导入 ClickHouse

Ibis 自带若干示例数据集。我们准备把 `nycflights13_flights` 导入 ClickHouse。

首先导入 Ibis，并创建到 ClickHouse 的连接：

```python
import ibis
from ibis import _

con = ibis.connect("clickhouse://")
```

如果要用的是跑在别处的 ClickHouse 服务，可以在连接串里带上 URL 和凭据。下一步是建表：

```python
con.create_table(
    "flights",
    ibis.examples.nycflights13_flights.fetch().to_pyarrow(),
    overwrite=True
)
```

这条命令把数据集导入到一张名为 `flights` 的表里，如果表已存在则替换。

在另一个标签页里连上 ClickHouse，看看这条命令到底做了什么：

```bash
./clickhouse client -m

ClickHouse client version 24.7.1.2215 (official build).
Connecting to localhost:9000 as user default.
Connected to ClickHouse server version 24.7.1.
```

连接成功之后，可以列出表清单：

```sql
SHOW TABLES

   ┌─name────┐
1. │ flights │
   └─────────┘

1 row in set. Elapsed: 0.002 sec.
```

## 探查 Ibis 的 flights 数据集

我们来看看 `flights` 表里有哪些字段：

```sql
DESCRIBE TABLE flights
SETTINGS describe_compact_output = 1

Query id: 7d497dee-ea8d-4b07-8b32-3f32f775ca32

    ┌─name───────────┬─type────────────────────┐
 1. │ year           │ Nullable(Int64)         │
 2. │ month          │ Nullable(Int64)         │
 3. │ day            │ Nullable(Int64)         │
 4. │ dep_time       │ Nullable(String)        │
 5. │ sched_dep_time │ Nullable(Int64)         │
 6. │ dep_delay      │ Nullable(String)        │
 7. │ arr_time       │ Nullable(String)        │
 8. │ sched_arr_time │ Nullable(Int64)         │
 9. │ arr_delay      │ Nullable(String)        │
10. │ carrier        │ Nullable(String)        │
11. │ flight         │ Nullable(Int64)         │
12. │ tailnum        │ Nullable(String)        │
13. │ origin         │ Nullable(String)        │
14. │ dest           │ Nullable(String)        │
15. │ air_time       │ Nullable(String)        │
16. │ distance       │ Nullable(Int64)         │
17. │ hour           │ Nullable(Int64)         │
18. │ minute         │ Nullable(Int64)         │
19. │ time_hour      │ Nullable(DateTime64(6)) │
    └────────────────┴─────────────────────────┘
```

到目前为止一切顺利。回到 Python REPL，更深入地探查 `flight` 数据。首先创建指向这张表的引用：

```python
flights = con.table("flights")
flights.schema()
```

```text
ibis.Schema {
  year            int64
  month           int64
  day             int64
  dep_time        string
  sched_dep_time  int64
  dep_delay       int64
  arr_time        string
  sched_arr_time  int64
  arr_delay       int64
  carrier         string
  flight          int64
  tailnum         string
  origin          string
  dest            string
  air_time        string
  distance        int64
  hour            int64
  minute          int64
  time_hour       timestamp(6)
}
```

现在看一眼表里的一行数据：

```python
flights.head(n=1).to_pandas().T
```

```text

                                  0
year                           2013
month                             1
day                               1
dep_time                        517
sched_dep_time                  515
dep_delay                         2
arr_time                        830
sched_arr_time                  819
arr_delay                        11
carrier                          UA
flight                         1545
tailnum                      N14228
origin                          EWR
dest                            IAH
air_time                        227
distance                       1400
hour                              5
minute                           15
time_hour       2013-01-01 10:00:00
```

`dep_delay` 和 `arr_delay` 虽然是 `string` 类型，里面的值却是数字。在 Ibis 里可以把这两个字段 cast 成 `int` 类型来修正。

> 请注意，这并不会改变数据库中底层列的类型。

```python
flights = (flights.mutate(
  dep_delay = _.dep_delay.cast(int).coalesce(0),
  arr_delay = _.arr_delay.cast(int).coalesce(0)
))
```

接下来，试着写几个针对 `flights` 表的查询。动手之前先把 Ibis 切到交互模式，设置下面这个参数：

```python
ibis.options.interactive = True
```

[这个参数](https://ibis-project.org/reference/options)的作用是：

> 在 REPL 中求值表达式时，显示结果的前几行。

我们先算一下哪个机场的进港航班最多：

```python
(flights
  .group_by(flights.dest)
  .count()
  .order_by(ibis.desc("CountStar()"))
.limit(5)
)
```

```text
┏━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━┓
┃ dest   ┃ CountStar(flights) ┃
┡━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━┩
│ string │ int64              │
├────────┼────────────────────┤
│ ORD    │              17283 │
│ ATL    │              17215 │
│ LAX    │              16174 │
│ BOS    │              15508 │
│ MCO    │              14082 │
└────────┴────────────────────┘
```

按这个指标，芝加哥奥黑尔机场（Chicago O'Hare）拔得头筹。我们可以用 `agg` 函数把这个查询改写成这样：

```
(flights.group_by(flights.dest)
  .agg(flightCount = _.count())
  .order_by(ibis.desc(_.flightCount))
  .limit(5)
)
```

或者用 `topk` 函数进一步简化：

```python
flights.dest.topk(k=5)
```

`topk` 函数只在按单列分组时可用。如果要按多列分组，仍然得用 `agg` 函数。

如果想看这段代码执行时底层真正跑的 SQL，可以用 `ibis.to_sql` 函数：

```python
print(ibis.to_sql(flights.dest.topk(k=5)))
```

```sql
SELECT
  *
FROM (
  SELECT
    "t1"."dest",
    COUNT(*) AS "CountStar()"
  FROM (
    SELECT
      "t0"."year",
      "t0"."month",
      "t0"."day",
      "t0"."dep_time",
      "t0"."sched_dep_time",
      COALESCE(CAST("t0"."dep_delay" AS Nullable(Int64)), 0) AS "dep_delay",
      "t0"."arr_time",
      "t0"."sched_arr_time",
      COALESCE(CAST("t0"."arr_delay" AS Nullable(Int64)), 0) AS "arr_delay",
      "t0"."carrier",
      "t0"."flight",
      "t0"."tailnum",
      "t0"."origin",
      "t0"."dest",
      "t0"."air_time",
      "t0"."distance",
      "t0"."hour",
      "t0"."minute",
      "t0"."time_hour"
    FROM "flights" AS "t0"
  ) AS "t1"
  GROUP BY
    "t1"."dest"
) AS "t2"
ORDER BY
  "t2"."CountStar()" DESC
LIMIT 5
```

这比我们手写的要复杂，子查询多到我不太喜欢，不过它确实能用！

## 组合 Ibis 表达式

Ibis 表达式是惰性求值的，也就是说我们可以把一个表达式存进变量，然后在程序的后续位置再对它施加其他操作。

举个例子，假设我们创建一个名为 `routes_by_carrier` 的变量，它按 `dest`、`origin` 和 `carrier` 对航班分组，并统计每个分组键的行数：

```python
routes_by_carrier = (flights
  .group_by([flights.dest,flights.origin, flights.carrier])
  .agg(flightCount = _.count())
)
routes_by_carrier
```

```text
┏━━━━━━━━┳━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━┓
┃ dest   ┃ origin ┃ carrier ┃ flightCount ┃
┡━━━━━━━━╇━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━┩
│ string │ string │ string  │ int64       │
├────────┼────────┼─────────┼─────────────┤
│ BNA    │ JFK    │ MQ      │         365 │
│ MKE    │ LGA    │ 9E      │         132 │
│ SBN    │ LGA    │ EV      │           6 │
│ CLE    │ LGA    │ EV      │         419 │
│ AVL    │ EWR    │ EV      │         265 │
│ FLL    │ EWR    │ B6      │        1386 │
│ IAH    │ JFK    │ AA      │         274 │
│ SAV    │ EWR    │ EV      │         736 │
│ DFW    │ EWR    │ UA      │        1094 │
│ BZN    │ EWR    │ UA      │          36 │
│ …      │ …      │ …       │           … │
└────────┴────────┴─────────┴─────────────┘
```

后面我们可能想只找 `carrier` 为 American Airlines 或 Delta Airlines 的航班。可以这样写：

```python
(routes_by_carrier
  .filter(_.carrier.isin(["AA", "DL"]))
  .group_by([_.origin, _.dest])
  .agg(flightCount = _.flightCount.sum())
  .order_by(ibis.desc(_.flightCount))
  .limit(5)
)
```

```text
┏━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━┓
┃ origin ┃ dest   ┃ flightCount ┃
┡━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━┩
│ string │ string │ int64       │
├────────┼────────┼─────────────┤
│ LGA    │ MIA    │        5781 │
│ JFK    │ LAX    │        5718 │
│ LGA    │ ORD    │        5694 │
│ LGA    │ ATL    │        5544 │
│ LGA    │ DFW    │        4836 │
└────────┴────────┴─────────────┘
```

Ibis 表之间也可以组合。举例来说，假设我们为纽约三个机场的出发航班各建了一个变量：

```python
jfk_flights = flights.filter(_.origin == "JFK")
lga_flights = flights.filter(_.origin == "LGA")
ewr_flights = flights.filter(_.origin == "EWR")
```

我们可以在这几张表上继续构建表达式，也可以用 `union` 函数把它们拼起来再施加其他操作。如果要算三个机场的平均起飞延误，可以这样写：

```python
(jfk_flights
  .union(lga_flights, ewr_flights)
  .agg(avgDepDelay = _.dep_delay.mean())
)
```

```text
┏━━━━━━━━━━━━━┓
┃ avgDepDelay ┃
┡━━━━━━━━━━━━━┩
│ float64     │
├─────────────┤
│   12.329263 │
└─────────────┘
```

也可以按机场分别求平均延误：

```python
(jfk_flights
  .union(lga_flights, ewr_flights)
  .group_by(_.origin)
  .agg(avgDepDelay = _.dep_delay.mean())
)
```

```text
┏━━━━━━━━┳━━━━━━━━━━━━━┓
┃ origin ┃ avgDepDelay ┃
┡━━━━━━━━╇━━━━━━━━━━━━━┩
│ string │ float64     │
├────────┼─────────────┤
│ EWR    │   14.702983 │
│ JFK    │   11.909381 │
│ LGA    │   10.035170 │
└────────┴─────────────┘
```

接下来，如果只想返回平均延误最大和最小的机场，可以写：

```python
(jfk_flights
  .union(lga_flights, ewr_flights)
  .group_by(_.origin)
  .agg(avgDepDelay = _.dep_delay.mean())
).agg(
  minDelayOrigin = _.origin.argmin(_.avgDepDelay),
  minDelay = _.avgDepDelay.min(),
  maxDelayOrigin = _.origin.argmax(_.avgDepDelay),
  maxDelay = _.avgDepDelay.max()
)
```

```text
┏━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ minDelayOrigin ┃ minDelay ┃ maxDelayOrigin ┃ maxDelay  ┃
┡━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━┩
│ string         │ float64  │ string         │ float64   │
├────────────────┼──────────┼────────────────┼───────────┤
│ LGA            │ 10.03517 │ EWR            │ 14.702983 │
└────────────────┴──────────┴────────────────┴───────────┘
```

## 把 Ibis 连到已有的 ClickHouse 表

Ibis 也可以连到已有的 ClickHouse 表。我们在 `play.clickhouse.com` 上托管了一个数据集 Playground，来创建一个新连接：

```python
remote_con = ibis.connect(
  "clickhouse://play:clickhouse@play.clickhouse.com:443?secure=True"
)
```

然后列出那台服务器上的表：

```python
remote_con.tables
```

```text
Tables
------
- actors
- all_replicas_metric_log
- benchmark_results
- benchmark_runs
- cell_towers
- checks
- cisco_umbrella
- covid
- dish
- dns
- dns2
- github_events
- hackernews
- hackernews_changes_items
- hackernews_changes_profiles
- hackernews_changes_to_history
- hackernews_history
- hackernews_top
- lineorder
- loc_stats
- menu
- menu_item
- menu_item_denorm
- menu_page
- minicrawl
- newswire
- ontime
- opensky
- pypi
- query_metrics_v2
- rdns
- recipes
- repos
- repos_history
- repos_raw
- run_attributes_v1
- stock
- tranco
- trips
- uk_price_paid
- uk_price_paid_updater
- wikistat
- workflow_jobs
```

我们看一下 `uk_price_paid` 表，里面存的是英国已售房屋的价格。先为这张表创建引用，再打印 schema：

```python
uk_price_paid = remote_con.table("uk_price_paid")
uk_price_paid.schema()
```

```text
ibis.Schema {
  price      !uint32
  date       !date
  postcode1  !string
  postcode2  !string
  type       !string
  is_new     !uint8
  duration   !string
  addr1      !string
  addr2      !string
  street     !string
  locality   !string
  town       !string
  district   !string
  county     !string
}
```

下面这个查询可以找出英国房价最高的地区：

```python
(uk_price_paid
  .group_by([_.postcode1, _.postcode2])
  .agg(
    maxPrice = _.price.max(),
    avgPrice = _.price.mean().cast(int)
  )
  .order_by(ibis.desc(_.maxPrice))
  .limit(5)
)
```

```text
┏━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ postcode1 ┃ postcode2 ┃ maxPrice  ┃ avgPrice  ┃
┡━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━┩
│ !string   │ !string   │ !uint32   │ int64     │
├───────────┼───────────┼───────────┼───────────┤
│ TN23      │ 7HE       │ 900000000 │ 100115111 │
│ CV33      │ 9FR       │ 620000000 │ 206978541 │
│ W1U       │ 8EW       │ 594300000 │ 297192000 │
│ W1J       │ 7BT       │ 569200000 │  82508532 │
│ NW5       │ 2HB       │ 542540820 │  22848445 │
└───────────┴───────────┴───────────┴───────────┘
```

## 小结

希望这篇博客能让你对 Ibis 以及它的工作方式有一个不错的整体印象。Ibis 最近推出了 [Ibis ML](https://github.com/ibis-project/ibis-ml)，后续文章里我们会学习如何把它用在 ClickHouse 数据上。

---

## 总结

- **Ibis 的价值在于「一份表达式，多个引擎」**：它用 SQL 作为中间表示，所以同一套 Python 代码可以在 ClickHouse、Polars、DataFusion 之间切换；换来的是与数据库优化器共享执行计划，代价是表达能力受 SQL 边界约束。
- **惰性求值是可以工程化的**：表达式存进变量不会立即执行，中间变量可以反复叠加 `filter`/`group_by`/`agg`，只有在交互模式或取结果时才真正下发 SQL。
- **类型修补只发生在表达式层**：`cast(int).coalesce(0)` 修正的是 Ibis 看到的类型，数据库里的列仍是 `Nullable(String)`，下游直接用 SQL 查询时问题依旧存在，两边 schema 需要对账。
- **先看 `ibis.to_sql()` 再上生产**：这篇示例里 `topk` 生成的 SQL 带了三层嵌套子查询，比手写复杂得多；ClickHouse 的优化器通常能吃下这种形态，但在大表上仍需确认索引裁剪是否生效。
- **API 边界要记清**：`topk()` 只支持单列分组，多列分组必须走 `agg()`；远端连接靠连接串（含 `secure=True`）区分，不需要另写适配器。
- **适合的场景**：数据科学家用熟悉的 DataFrame 心智写查询、同时希望下推计算到 ClickHouse；不适合需要精细控制 SQL 形态或依赖冷门 ClickHouse 语法特性的场景。
