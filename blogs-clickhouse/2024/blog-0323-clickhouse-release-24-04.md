# ClickHouse 24.4 版本发布

> 原文标题：ClickHouse Release 24.4
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-04
> 发布日期：2024-05-05
> 原文作者：ClickHouse

---

## 核心要点

- 24.4 包含 **13 个新特性、16 项性能优化、65 个缺陷修复**。
- 新增**递归 CTE**（`WITH RECURSIVE`），遵循 SQL:1999 语法，通过了 PostgreSQL 的全部递归 CTE 测试，且在某些方面比 PostgreSQL 支持得更好（`UNION ALL` 下半部分可写多个任意复杂的查询）。
- 新增 **`QUALIFY` 子句**，可以直接对窗口函数的结果做过滤，不必再套一层 CTE。
- **JOIN 谓词下推**加强：`r.origin = 'KSFO'` 这类条件现在能推导到 JOIN 左侧，示例查询从 0.656 秒降到 0.079 秒（约 8 倍）；`SELECT *` 场景从 4 秒降到 0.4 秒（10 倍）。
- **`OUTER JOIN` 自动转 `INNER JOIN`**：当 JOIN 之后的谓词会过滤掉未匹配行时自动改写，示例查询从 1.937 秒降到 0.762 秒，内存峰值从 2.84 GiB 降到 9.00 MiB。

## 导读

ClickHouse 24.4 的发布说明，主线是 **Analyzer 转正之后开始吐红利**。上个月 Analyzer 刚默认开启，这个月它的能力就直接变成了用户可见的语法：递归 CTE 与 `QUALIFY` 都是只有在新分析器上才能实现的特性。另一半内容是 JOIN 优化——谓词跨侧下推、外连接自动降级为内连接，两处都给出了 3 到 10 倍的实测差距。读完你能知道递归 CTE 的执行模型（迭代式自连接，直到没有新行或触发终止条件），以及为什么一个加了 `r.callsign` 过滤条件就能让内存峰值从 GB 级掉到 MB 级。

---

又一个月过去了，又到了新版本发布的时候！

ClickHouse 24.3 版本包含 **13 个新特性** 🎁 **16 项性能优化** 🛷 **65 个缺陷修复** 🐛

> 💡 **译注**：原文这一句写的是 24.3，但这是 24.4 的发布帖，统计口径也与其他月份不同，应属官方笔误。译文按原文照抄，不做修改，读者按 24.4 理解即可。

## 新增贡献者

和往常一样，我们要特别欢迎 24.4 的所有新贡献者！ClickHouse 的流行很大程度上归功于社区的努力。看到社区不断壮大，总是让人心怀谦卑。

以下是新贡献者名单：

_Alexey Katsman, Anita Hammer, Arnaud Rocher, Chandre Van Der Westhuizen, Eduard Karacharov, Eliot Hautefeuille, Igor Markelov, Ilya Andreev, Jhonso7393, Joseph Redfern, Josh Rodriguez, Kirill, KrJin, Maciej Bak, Murat Khairulin, Paweł Kudzia, Tristan, dilet6298, loselarry_

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

原文此处嵌入了一段 YouTube 演示视频：[ClickHouse 24.4 版本发布讲解](https://www.youtube.com/watch?v=dtUqgcfOGmE)。

你也可以[查看这次演讲的幻灯](https://presentations.clickhouse.com/release_24.4/)。

## 递归 CTE

### 由 Maksim Kita 贡献

[SQL:1999](https://en.wikipedia.org/wiki/SQL:1999) 为[层次查询](https://en.wikipedia.org/wiki/Hierarchical_and_recursive_queries_in_SQL)引入了递归公共表表达式（CTE），这让 SQL 成为一种[图灵完备](https://en.wikipedia.org/wiki/Turing_completeness)的编程语言。

此前，ClickHouse 一直通过[层次字典](https://clickhouse.com/docs/en/sql-reference/dictionaries#hierarchical-dictionaries)来支持层次查询。随着我们新的查询分析与优化基础设施[默认启用](https://clickhouse.com/blog/clickhouse-release-24-03#analyzer-enabled-by-default)，我们终于具备了引入递归 CTE 这类期待已久且能力强大的特性的全部条件。

ClickHouse 的递归 CTE [具备](https://en.wikipedia.org/wiki/Hierarchical_and_recursive_queries_in_SQL)标准 SQL:1999 语法，并且[通过](https://www.youtube.com/live/dtUqgcfOGmE?si=Dzg93iQE3a5XCutn&t=2813)了 PostgreSQL 针对递归 CTE 的全部测试。更进一步说，ClickHouse 现在对递归 CTE 的支持比 PostgreSQL 更好：在 CTE 的 `UNION ALL` 子句下半部分可以写多个（任意复杂的）查询，CTE 基表可以被多次引用，等等。

递归 CTE 能优雅而简单地解决层次问题。例如，它们可以轻松回答[层次数据模型](https://en.wikipedia.org/wiki/Hierarchical_database_model)（比如树和图）上的可达性问题。

> 具体来说，递归 CTE 可以计算关系的[传递闭包](https://en.wikipedia.org/wiki/Transitive_closure)。以[伦敦地铁](https://en.wikipedia.org/wiki/London_Underground)的站点连接作为二元关系的例子，你可以想象所有直接相连的站点构成的集合：`Oxford Circus -> Bond Street`、`Bond Street -> Marble Arch`、`Marble Arch -> Lancaster Gate`，如此等等。这些连接的传递闭包则包含这些站点之间所有可能的连接，例如 `Oxford Circus -> Lancaster Gate`、`Oxford Circus -> Marble Arch` 等等。

为了演示，我们使用一份[数据集](https://github.com/nicola/tubemaps/blob/master/datasets/london.connections.csv)的改编版，它为伦敦地铁的所有连接建模，每条记录代表两个直接相连的站点。接着我们就可以用递归 CTE 轻松回答这样的问题：

**从 [Oxford Circus 站](https://tfl.gov.uk/tube/stop/940GZZLUOXC/oxford-circus-underground-station) 出发，沿 [Central Line](https://www.london-tube-map.info/central-line/) 最多换乘五站，能到达哪些站？**

我们用一张 Central Line 站点图截图来可视化这个问题：

![unnamed2.png](https://clickhouse.com/uploads/unnamed2_16f66d4149.png)

我们创建一张 ClickHouse 表来存放伦敦地铁连接数据集：

```sql
CREATE OR REPLACE TABLE Connections (
    Station_1 String,
    Station_2 String,
    Line String,
    PRIMARY KEY(Line, Station_1, Station_2)
);
```

> 细心的读者会发现，上面这条 DDL 语句里我们没有指定表引擎（从 ClickHouse [24.3](https://clickhouse.com/docs/en/whats-new/changelog#improvement-1) 起可以这样做），并且在列定义里用了 `PRIMARY KEY` 语法（从 ClickHouse [23.7](https://clickhouse.com/docs/en/whats-new/changelog/2023#new-feature-5) 起可以这样做）。这样一来，不仅是递归 CTE，我们的 ClickHouse 建表语法也符合 SQL 标准。

借助 [url 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/url)和[自动 schema 推断](https://clickhouse.com/docs/en/interfaces/schema-inference)，我们把数据集直接加载进表里：

```sql
INSERT INTO Connections
SELECT * FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/london_underground/london_connections.csv')
```

加载后的数据长这样：

```sql
SELECT
    *
FROM Connections
WHERE Line = 'Central Line'
ORDER BY Station_1, Station_2
LIMIT 10;

    ┌─Station_1──────┬─Station_2────────┬─Line─────────┐
 1. │ Bank           │ Liverpool Street │ Central Line │
 2. │ Bank           │ St. Paul's       │ Central Line │
 3. │ Barkingside    │ Fairlop          │ Central Line │
 4. │ Barkingside    │ Newbury Park     │ Central Line │
 5. │ Bethnal Green  │ Liverpool Street │ Central Line │
 6. │ Bethnal Green  │ Mile End         │ Central Line │
 7. │ Bond Street    │ Marble Arch      │ Central Line │
 8. │ Bond Street    │ Oxford Circus    │ Central Line │
 9. │ Buckhurst Hill │ Loughton         │ Central Line │
10. │ Buckhurst Hill │ Woodford         │ Central Line │
    └────────────────┴──────────────────┴──────────────┘
```

现在用递归 CTE 来回答上面的问题：

```sql
WITH RECURSIVE Reachable_Stations AS
(
    SELECT Station_1, Station_2, Line, 1 AS stops
    FROM Connections
    WHERE Line = 'Central Line'
      AND Station_1 = 'Oxford Circus'
    UNION ALL
    SELECT rs.Station_1, c.Station_2, c.Line, rs.stops + 1 AS stops
    FROM Reachable_Stations AS rs, Connections AS c
    WHERE rs.Line = c.Line
      AND rs.Station_2 = c.Station_1
      AND rs.stops < 5
)
SELECT DISTINCT (Station_1, Station_2, stops) AS connections
FROM Reachable_Stations
ORDER BY stops ASC;
```

结果如下：

```
    ┌─connections────────────────────────────────┐
 1. │ ('Oxford Circus','Bond Street',1)          │
 2. │ ('Oxford Circus','Tottenham Court Road',1) │
 3. │ ('Oxford Circus','Marble Arch',2)          │
 4. │ ('Oxford Circus','Oxford Circus',2)        │
 5. │ ('Oxford Circus','Holborn',2)              │
 6. │ ('Oxford Circus','Bond Street',3)          │
 7. │ ('Oxford Circus','Lancaster Gate',3)       │
 8. │ ('Oxford Circus','Tottenham Court Road',3) │
 9. │ ('Oxford Circus','Chancery Lane',3)        │
10. │ ('Oxford Circus','Marble Arch',4)          │
11. │ ('Oxford Circus','Oxford Circus',4)        │
12. │ ('Oxford Circus','Queensway',4)            │
13. │ ('Oxford Circus','Holborn',4)              │
14. │ ('Oxford Circus','St. Paul\'s',4)          │
15. │ ('Oxford Circus','Bond Street',5)          │
16. │ ('Oxford Circus','Lancaster Gate',5)       │
17. │ ('Oxford Circus','Tottenham Court Road',5) │
18. │ ('Oxford Circus','Notting Hill Gate',5)    │
19. │ ('Oxford Circus','Chancery Lane',5)        │
20. │ ('Oxford Circus','Bank',5)                 │
    └────────────────────────────────────────────┘
```

递归 CTE 的执行逻辑很简单，就是基于迭代：它的行为像一个自我 self-self-...-self 连接，一旦找不到新的连接对象或者满足中止条件就停止自连接。为此，我们上面的 CTE 会先执行 `UNION ALL` 子句的上半部分，在 `Connections` 表里查出 Central Line 上与 `Oxford Circus` 站直接相连的所有站点。这会返回一张绑定到 `Reachable_Stations` 标识符上的表，长这样：

```
 Initial Reachable_Stations table content
 ┌─Station_1─────┬─Station_2────────────┐
 │ Oxford Circus │ Bond Street          │
 │ Oxford Circus │ Tottenham Court Road │
 └───────────────┴──────────────────────┘
```

从此往后，只会（递归地）执行 CTE 的 `UNION ALL` 子句下半部分：

`Reachable_Stations` 与 `Connections` 表做连接，在 `Connections` 表里找出那些 `Station_1` 值等于 `Reachable_Stations` 中 `Station_2` 值的连接对象：

```
Connections table join partners

┌─Station_1────────────┬─Station_2─────┐
│ Bond Street          │ Marble Arch   │
│ Bond Street          │ Oxford Circus │
│ Tottenham Court Road │ Holborn       │
│ Tottenham Court Road │ Oxford Circus │
└──────────────────────┴───────────────┘
```

通过 `UNION ALL` 子句，这些连接对象被加入 `Reachable_Stations` 表（`Station_1` 列被替换成 `Oxford Circus`），我们递归 CTE 的第一次迭代就完成了。在下一次迭代中，同样执行 CTE `UNION ALL` 子句的下半部分，`Reachable_Stations` 再次与 `Connections` 表连接，找出（并加入 `Reachable_Stations`）`Connections` 表里所有 `Station_1` 值等于 `Reachable_Stations` 中 `Station_2` 值的**新**连接对象。这些迭代会一直持续，直到找不到新的连接对象或者满足停止条件。在我们上面的查询里，我们用一个 `stops` 计数器，在达到指定的"从起点站出发允许的站数"时中止 CTE 的迭代循环。

注意结果里把 `Oxford Circus` 列为从 `Oxford Circus` 出发、经过 2 站和 4 站可以到达的站点。这在理论上正确，但不太实用，原因是我们的查询不关心方向，也不排除环路。我们把这个留作读者的趣味练习。

作为附加问题，我们想知道从 Central Line 的 `Oxford Circus` 站出发到 `Stratford` 站需要几站。这里再用 Central Line 的线路图来可视化：

![ (5).png](https://clickhouse.com/uploads/5_406bc6cf00.png)

为此，我们只需要修改递归 CTE 的中止条件（一旦有以 `Stratford` 为目标站的连接对象加入 CTE 表，就停止 CTE 的连接迭代）：

```sql
WITH RECURSIVE Reachable_Stations AS
(
    SELECT Station_1, Station_2, Line, 1 AS stops
    FROM Connections
    WHERE Line = 'Central Line'
      AND Station_1 = 'Oxford Circus'
  UNION ALL
    SELECT rs.Station_1 c.Station_2, c.Line, rs.stops + 1 AS stops
    FROM Reachable_Stations AS rs, Connections AS c
    WHERE rs.Line = c.Line
      AND rs.Station_2 = c.Station_1
      AND 'Stratford' NOT IN (SELECT Station_2 FROM Reachable_Stations)
)
SELECT max(stops) as stops
FROM Reachable_Stations;
```

结果显示需要 9 站，与上面 Central Line 的线路图一致：

```
   ┌─stops─┐
1. │     9 │
   └───────┘
```

递归 CTE 还能轻松回答这份数据集上更有意思的问题。例如，可以用数据集[原始版本](https://github.com/nicola/tubemaps/blob/master/datasets/london.connections.csv)里的相对通行时间，找出从 `Oxford Circus` 站到 `Heathrow Airport` 站最快（并且可跨线路）的换乘方案。解法会在后续一篇独立文章里给出，敬请期待。

> 💡 **译注**：递归 CTE 为什么必须等 Analyzer？因为它的执行计划需要引用一张"正在生成中的表"，而且这张表的 schema 要从 `UNION ALL` 上半部分的输出推导出来。旧查询运行时把 CTE 当作文本替换的子查询，没有"迭代到不动点"这样的算子，也做不到在递归过程中反复物化并重读同一张中间结果。所以这篇文章把递归 CTE 放在 Analyzer 默认启用之后，不是时间上的巧合，而是依赖关系。

## QUALIFY

### 由 Maksim Kita 贡献

本次发布新增的另一个特性是 `QUALIFY` 子句，它让我们能基于窗口函数的值做过滤。

我们借助 [Window Functions - Rankings](https://github.com/ClickHouse/examples/tree/main/LearnClickHouseWithMark/WindowFunctions-Ranking) 这个示例来看怎么用它。数据集里是虚构的足球运动员及其薪资。我们可以这样导入 ClickHouse：

```sql
CREATE TABLE salaries ORDER BY team AS
FROM url('https://raw.githubusercontent.com/ClickHouse/examples/main/LearnClickHouseWithMark/WindowFunctions-Aggregation/data/salaries.csv')
SELECT * EXCEPT (weeklySalary), weeklySalary AS salary
SETTINGS schema_inference_make_columns_nullable=0;
```

快速看一眼 `salaries` 表里的数据：

```sql
SELECT * FROM salaries LIMIT 5;
```

```
   ┌─team──────────────┬─player───────────┬─position─┬─salary─┐
1. │ Aaronbury Seekers │ David Morton     │ D        │  63014 │
2. │ Aaronbury Seekers │ Edwin Houston    │ D        │  51751 │
3. │ Aaronbury Seekers │ Stephen Griffith │ M        │ 181825 │
4. │ Aaronbury Seekers │ Douglas Clay     │ F        │  73436 │
5. │ Aaronbury Seekers │ Joel Mendoza     │ D        │ 257848 │
   └───────────────────┴──────────────────┴──────────┴────────┘
```

接下来，计算每个球员按位置划分的薪资排名。也就是说，相对于踢同一个位置的人，他们的收入如何？

```sql
SELECT player, team, position AS pos, salary,
       rank() OVER (PARTITION BY position ORDER BY salary DESC) AS posRank
FROM salaries
ORDER BY salary DESC
LIMIT 5
```

```
   ┌─player──────────┬─team────────────────────┬─pos─┬─salary─┬─posRank─┐
1. │ Robert Griffin  │ North Pamela Trojans    │ GK  │ 399999 │       1 │
2. │ Scott Chavez    │ Maryhaven Generals      │ M   │ 399998 │       1 │
3. │ Dan Conner      │ Michaelborough Rogues   │ M   │ 399998 │       1 │
4. │ Nathan Thompson │ Jimmyville Legionnaires │ D   │ 399998 │       1 │
5. │ Benjamin Cline  │ Stephaniemouth Trojans  │ D   │ 399998 │       1 │
   └─────────────────┴─────────────────────────┴─────┴────────┴─────────┘
```

假设我们想过滤 `posRank`，只返回每个位置上薪资前三的球员。我们可能想加个 `WHERE` 子句来做这件事：

```sql
SELECT player, team, position AS pos, salary,
       rank() OVER (PARTITION BY position ORDER BY salary DESC) AS posRank
FROM salaries
WHERE posRank <= 3
ORDER BY salary DESC
LIMIT 5
```

```
Received exception:
Code: 184. DB::Exception: Window function rank() OVER (PARTITION BY position ORDER BY salary DESC) AS posRank is found in WHERE in query. (ILLEGAL_AGGREGATION)
```

这么做不行，因为 `WHERE` 子句在窗口函数求值之前执行。在 24.4 之前，我们可以通过引入一个 CTE 绕过这个问题：

```sql
WITH salaryRankings AS
    (
        SELECT player,
               if(
                 length(team) <=25,
                 team,
                 concat(substring(team, 5), 1, '...')
               ) AS team,
               position AS pos, salary,
               rank() OVER (
                 PARTITION BY position
                 ORDER BY salary DESC
               ) AS posRank
        FROM salaries
        ORDER BY salary DESC
    )
SELECT *
FROM salaryRankings
WHERE posRank <= 3
```

```
    ┌─player────────────┬─team────────────────────┬─pos─┬─salary─┬─posRank─┐
 1. │ Robert Griffin    │ North Pamela Trojans    │ GK  │ 399999 │       1 │
 2. │ Scott Chavez      │ Maryhaven Generals      │ M   │ 399998 │       1 │
 3. │ Dan Conner        │ Michaelborough Rogue... │ M   │ 399998 │       1 │
 4. │ Benjamin Cline    │ Stephaniemouth Troja... │ D   │ 399998 │       1 │
 5. │ Nathan Thompson   │ Jimmyville Legionnai... │ D   │ 399998 │       1 │
 6. │ William Rubio     │ Nobleview Sages         │ M   │ 399997 │       3 │
 7. │ Juan Bird         │ North Krystal Knight... │ GK  │ 399986 │       2 │
 8. │ John Lewis        │ Andreaberg Necromanc... │ D   │ 399985 │       3 │
 9. │ Michael Holloway  │ Alyssaborough Sages     │ GK  │ 399984 │       3 │
10. │ Larry Buchanan    │ Eddieshire Discovere... │ F   │ 399973 │       1 │
11. │ Alexis Valenzuela │ Aaronport Crusaders     │ F   │ 399972 │       2 │
12. │ Mark Villegas     │ East Michaelborough ... │ F   │ 399972 │       2 │
    └───────────────────┴─────────────────────────┴─────┴────────┴─────────┘
```

这个查询能用，但相当笨重。现在我们有了 `QUALIFY` 子句，不必再引入 CTE 就能过滤数据，如下所示：

```
SELECT player, team, position AS pos, salary,
       rank() OVER (PARTITION BY position ORDER BY salary DESC) AS posRank
FROM salaries
QUALIFY posRank <= 3
ORDER BY salary DESC;
```

我们会得到与之前相同的结果。

## JOIN 性能改进

### 由 Maksim Kita 贡献

本次发布还为非常特定的 JOIN 使用场景带来了一些性能改进。

第一项是更好的谓词下推——Analyzer 能推断出某个过滤条件可以同时应用到 JOIN 的两侧。

我们用 [The OpenSky 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/opensky)看个例子，它包含 2019–2021 年的空中交通数据。我们想找出十条经过旧金山（San Francisco）的航班，可以用下面这个查询：

```sql
SELECT
    l.origin,
    r.destination AS dest,
    firstseen,
    lastseen
FROM opensky AS l
INNER JOIN opensky AS r ON l.destination = r.origin
WHERE notEmpty(l.origin) AND notEmpty(r.destination) AND (r.origin = 'KSFO')
LIMIT 10
SETTINGS optimize_move_to_prewhere = 0
```

我们关闭了 `optimize_move_to_prewhere`，以免 ClickHouse 执行另一项优化，导致我们看不到 JOIN 改进带来的收益。如果在 24.3 上跑这个查询，输出如下：

```
    ┌─origin─┬─dest─┬───────────firstseen─┬────────────lastseen─┐
 1. │ 00WA   │ 00CL │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 2. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 3. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 4. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 5. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 6. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 7. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 8. │ 00WA   │ YSSY │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 9. │ 00WA   │ YSSY │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
10. │ 00WA   │ YSSY │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
    └────────┴──────┴─────────────────────┴─────────────────────┘

10 rows in set. Elapsed: 0.656 sec. Processed 15.59 million rows, 451.90 MB (23.75 million rows/s., 688.34 MB/s.)
Peak memory usage: 62.79 MiB.
```

再看看 24.4：

```
    ┌─origin─┬─dest─┬───────────firstseen─┬────────────lastseen─┐
 1. │ 00WA   │ 00CL │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 2. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 3. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 4. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 5. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 6. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 7. │ 00WA   │ ZGGG │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 8. │ 00WA   │ YSSY │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
 9. │ 00WA   │ YSSY │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
10. │ 00WA   │ YSSY │ 2019-10-14 21:03:19 │ 2019-10-14 22:42:01 │
    └────────┴──────┴─────────────────────┴─────────────────────┘

10 rows in set. Elapsed: 0.079 sec.
```

也就是快了大约 8 倍。如果我们用 `SELECT *` 返回所有列，这个查询在 24.3 里耗时超过 4 秒，在 24.4 里是 0.4 秒，提升 10 倍。

我们来看看为什么变快了。关键的是这两行：

```sql
INNER JOIN opensky AS r ON l.destination = r.origin
WHERE notEmpty(l.origin) AND notEmpty(r.destination) AND (r.origin = 'KSFO')
```

`WHERE` 子句的最后一个谓词是 `r.origin = 'KSFO'`。上一行我们说了，只有当 `l.destination = r.origin` 时才做连接，这意味着同时也有 `l.destination = 'KSFO'`。24.4 的 Analyzer 知道这一点，因此可以更早地过滤掉大量行。

换句话说，在 24.4 里我们的 `WHERE` 子句实际上等价于：

```
INNER JOIN opensky AS r ON l.destination = r.origin
WHERE notEmpty(l.origin) AND notEmpty(r.destination)
AND (r.origin = 'KSFO') AND (l.destination = 'KSFO')
```

第二项改进是：如果 JOIN 之后的谓词会过滤掉所有未匹配的行，Analyzer 现在会自动把 `OUTER JOIN` 转换成 `INNER JOIN`。

举例来说，假设我们最初写了一个查询，要找出旧金山与纽约之间的航班，既包含直飞也包含经停。

```sql
SELECT
    l.origin,
    l.destination,
    r.destination,
    registration,
    l.callsign,
    r.callsign
FROM opensky AS l
LEFT JOIN opensky AS r ON l.destination = r.origin
WHERE notEmpty(l.destination)
AND (l.origin = 'KSFO')
AND (r.destination = 'KJFK')
LIMIT 10
```

后来我们又加了一个额外过滤条件，只返回 `r.callsign = 'AAL1424'` 的行。

```sql
SELECT
    l.origin,
    l.destination AS leftDest,
    r.destination AS rightDest,
    registration AS reg,
    l.callsign,
    r.callsign
FROM opensky AS l
LEFT JOIN opensky AS r ON l.destination = r.origin
WHERE notEmpty(l.destination)
AND (l.origin = 'KSFO')
AND (r.destination = 'KJFK')
AND (r.callsign = 'AAL1424')
LIMIT 10
SETTINGS optimize_move_to_prewhere = 0
```

由于我们现在要求 JOIN 右侧的 `callsign` 列必须有值，`LEFT JOIN` 就可以转换成 `INNER JOIN`。我们来看看 24.3 和 24.4 上的查询性能。

24.3

```
    ┌─origin─┬─leftDest─┬─rightDest─┬─reg────┬─callsign─┬─r.callsign─┐
 1. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 2. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 3. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 4. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 5. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 6. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
 7. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
 8. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
 9. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
10. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
    └────────┴──────────┴───────────┴────────┴──────────┴────────────┘

10 rows in set. Elapsed: 1.937 sec. Processed 63.98 million rows, 2.52 GB (33.03 million rows/s., 1.30 GB/s.)
Peak memory usage: 2.84 GiB.
```

24.4

```
    ┌─origin─┬─leftDest─┬─rightDest─┬─reg────┬─callsign─┬─r.callsign─┐
 1. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 2. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 3. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 4. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 5. │ KSFO   │ 01FA     │ KJFK      │ N12221 │ UAL423   │ AAL1424    │
 6. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
 7. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
 8. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
 9. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
10. │ KSFO   │ 01FA     │ KJFK      │ N87527 │ UAL423   │ AAL1424    │
    └────────┴──────────┴───────────┴────────┴──────────┴────────────┘

10 rows in set. Elapsed: 0.762 sec. Processed 23.22 million rows, 939.75 MB (30.47 million rows/s., 1.23 GB/s.)
Peak memory usage: 9.00 MiB.
```

24.4 快了不到三倍。

如果你想进一步了解 JOIN 性能改进是如何实现的，可以[读一读 Maksim Kita 的博客文章](https://www.tinybird.co/blog-posts/clickhouse-joins-improvements)，里面解释了一切。

24.4 版本的内容就到这里。我们很希望你能参加 5 月 30 日的 24.5 版本电话会议。[记得注册，以便拿到 Zoom 网络研讨会的全部细节](https://clickhouse.com/company/events/v24-5-community-release-call)。

---

## 总结

- **语法层面的新能力都是 Analyzer 的衍生品。** 递归 CTE 和 `QUALIFY` 都不是"再加一个子句"那么简单，而是需要重新设计列解析与算子执行顺序。升级到 24.4 之后如果发现某条查询行为变化，先怀疑 Analyzer 的语义差异，而不是数据。
- **递归 CTE 的执行模型是"迭代式自连接 + 中止条件"。** 它先跑 `UNION ALL` 上半部分建立初值，然后反复用当前结果与基表连接、把新行追加进来，直到不再产生新行或满足条件。写这类查询时务必确认基表上有可用的索引或至少能收敛，否则迭代次数会不可控。
- **`QUALIFY` 是窗口函数过滤的标准答案。** 它解决的是"`WHERE` 早于窗口函数求值"这个执行顺序问题；过去只能靠 CTE 包一层，现在直接写在 `QUALIFY` 里，可读性和执行计划都更干净。
- **跨侧谓词下推和 OUTER→INNER 改写都是"用语义换性能"。** 前者依赖等值条件把过滤条件拷贝到另一侧，后者依赖 JOIN 后谓词排除了未匹配行。两者都要求 `JOIN` 条件本身是等值条件，非等值（如 `<`）的 JOIN 在 24.4 里还不支持。
- **性能数字要看内存而不是只看耗时。** 第二个例子里耗时从 1.937 秒降到 0.762 秒（约 2.5 倍），但内存峰值从 2.84 GiB 掉到 9.00 MiB——量级差别来自不再保留未匹配行的右侧数据，这类改进在并发场景下的价值远大于单查询耗时。
