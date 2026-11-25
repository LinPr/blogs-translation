# 如何用 SQL 更深入地了解你的 Grafana 使用情况

> 原文标题：How to use SQL to learn more about your Grafana usage
> 原文链接：https://grafana.com/blog/how-to-use-slq-to-learn-more-about-your-grafana-usage/
> 发布日期：2025-08-08

---


## 核心要点

- 有了这些信息，我们就知道该如何通过提供恰当的培训来更好地支持用户
- Grafana 提供了一种通过 organization 来组织内容的好方式
- organization ID
- 某个 organization 内拥有 Admin 权限的用户列表
- 我们想了解一些总体信息，比如 users、dashboards 或 data_source 的数量

## 导读

有了这些信息，我们就知道该如何通过提供恰当的培训来更好地支持用户；Grafana 提供了一种通过 organization 来组织内容的好方式；organization ID。全文分 3 个小节展开。

---

## 组织、用户、dashboard 与数据源

首先，我们想了解一些总体信息，比如 `users`、`dashboards` 或 `data_source` 的数量。（Grafana 里有一张 pivot table，让多租户体验很好。）

Grafana 提供了一种通过 organization 来组织内容的好方式。例如，你的用户可能拥有对某个 organization 的访问权限，或者你的 dashboard 在某个特定 organization 中可见。我们先看看你实例中 organization、用户、dashboard 与数据源的数量：

### organization 的数量

```sql
grafana=> select count(*) from org;
 count
-------
    95
(1 row)
```

### 用户的数量

```sql
grafana=> select count(*) from "user";
 count
-------
  2165
(1 row)
```

注意 `双引号` 是必须的，因为 `user` 是 PostgreSQL 的保留关键字。不加引号，你的查询返回的是 PostgreSQL 内部信息，而不是 Grafana 的 `user` 表内容。

### dashboard 的数量

```sql
grafana=> select count(*) from dashboard where is_folder= 'f';
 count
-------
  3684
(1 row)
```

### `data_sources` 的数量

```sql
grafana=> select count(*) from data_source;
 count
-------
  1947
(1 row)
```

## 用 SQL join 深入挖掘

现在我们有了些总体信息，可以放大细看了。这可以用 SQL join 以任何你喜欢的方式做到。例如，我们可以试着找出用户最多的 organization，或者更具体地说，找出拥有 Admin 权限的用户最多的 organization。

### 每个 organization 的用户数

```sql
grafana=> select org_id, count(*) from org_user group by org_id order by count desc limit 5;
 org_id | count
--------+-------
      1 |  2118
     94 |   424
     96 |   222
      2 |   202
    106 |   156
(5 rows)
```

### 每个 organization 中拥有 `Admin` 权限的用户数

```sql
grafana=> select org_id, count(*) from org_user where role = 'Admin' group by org_id order by count desc limit 5;

 org_id | count

--------+-------

     96 |    30

     24 |    25

    537 |    23

    112 |    19

      4 |    16

(5 rows)
```

### 所有拥有 `Admin` 权限的用户列表

```sql
grafana=> select distinct(u.login) from "user" u join org_user ou on u.id = ou.user_id where ou.role = 'Admin'  limit 10;
       login
-------------------
 Bulbasaur
 Ivysaur
 Venusaur
 Charmander
 Charmeleon
 Charizard
 Squirtle
 Wartortle
 Blastoise
 Caterpie
(10 rows)
```

## 理解用户行为

现在让我们再深入一点，更好地理解我们的用户。例如，我们可能想知道每个 organization 最常使用的 data_source 类型。

```sql
grafana=> select type, count(*) from data_source group by type order by count desc limit 5;
             type              | count
-------------------------------+-------
 prometheus                    |   833
 grafana-opensearch-datasource |   349
 elasticsearch                 |   211
 opentsdb                      |   134
 marcusolsson-json-datasource  |    98
(5 rows)
```

有了这些信息，我们就知道该如何通过提供恰当的培训来更好地支持用户。不过我们还不知道哪个 organization 用得最多 `prometheus`。这个信息只差一条 SQL 查询。

```sql
grafana=> select org_id, count(*) from data_source where type = 'prometheus' group by org_id order by count desc limit 5;
 org_id | count
--------+-------
      1 |   206
    112 |    72
      4 |    57
    695 |    37
      2 |    31
(5 rows)
```

很好，我们拿到了 organization ID，但这还不足以知道该给谁做培训。通过 join `user`、`org_user` 与 `org` 这三张表，我们可以用一条语句同时得到：

- organization ID
- organization 名称
- 某个 organization 内拥有 `Admin` 权限的用户列表

```sql
grafana=> select o.id as org_id, o.name as org_name, array_agg(u.login) as admin from "user" u join org_user ou on u.id = ou.user_id join org o on o.id = ou.org_id where ou.role = 'Admin' group by o.name, ou.role, o.id  order by 1, 2 limit 3;
 org_id |             org_name              |                    admin
--------+-----------------------------------+----------------------------------------------
      1 | Foo                               | {Bulbasaur,Charmander}
      2 | Bar                               | {Charmeleon,Squirtle,Blastoise}
     12 | Baz                               | {Venusaur}
(3 rows)
```

如你所见，探索 Grafana 的数据库能让你学到很多。要理解你的 Grafana 实例是如何被使用的，还有很多事情可做，但查询会变得越来越难写、难读、难懂。这个我们留到以后再讲……

或者不必。下面是我们 OVHcloud 在 3000 块 dashboard 中最常用的 panel 类型：

```sql
grafana=> SELECT
  elements.value AS panel_type,
  COUNT(*) AS count
FROM
  dashboard,
  jsonb_array_elements_text(jsonb_path_query_array(data::jsonb, '$.panels[*].type ? (@ != "row")')) AS elements
GROUP BY
  elements.value
ORDER BY
  count DESC;
              panel_type               | count
---------------------------------------+-------
 timeseries                            | 16045
 stat                                  |  7007
 table                                 |  2630
 graph                                 |  1691
 gauge                                 |  1443
 singlestat                            |   972
 text                                  |   937
 piechart                              |   906
 bargauge                              |   603
 barchart                              |   311
 grafana-piechart-panel                |   197
 state-timeline                        |   135
 table-old                             |   132
 heatmap                               |   123
 dashlist                              |    76
 petrslavotinek-carpetplot-panel       |    55
 logs                                  |    43
 status-history                        |    42
 grafana-clock-panel                   |    37
 geomap                                |    26
 alertlist                             |    25
 netsage-sankey-panel                  |    24
 marcusolsson-treemap-panel            |    21
 histogram                             |    20
 grafana-polystat-panel                |    14
 knightss27-weathermap-panel           |     8
 grafana-worldmap-panel                |     6
 natel-discrete-panel                  |     5
 trend                                 |     4
 xychart                               |     4
 welcome                               |     3
 traces                                |     2
 jdbranham-diagram-panel               |     2
 flant-statusmap-panel                 |     2
 yesoreyeram-boomtable-panel           |     2
 alexanderzobnin-zabbix-triggers-panel |     1
 nodeGraph                             |     1
 canvas                                |     1
(38 rows)

Time: 1413.119 ms (00:01.413)
```

---

下图示意 Grafana 内部这几张元数据表之间的关联：

```
                       ┌──────────────┐
                       │     org      │  organization 元数据
                       │  id · name   │
                       └──────┬───────┘
                              │ 1
                              │
                              │ n
                       ┌──────▼───────┐        ┌────────────────────┐
                       │   org_user   │        │       "user"       │
                       │ org_id       │ n ◀───▶│ id · login         │
                       │ user_id      │    1   │ （注意加双引号，     │
                       │ role         │        │  user 是 PG 保留字）│
                       └──────────────┘        └────────────────────┘

                       ┌──────────────┐        ┌────────────────────┐
                       │  dashboard   │        │    data_source     │
                       │ data (JSONB) │        │ org_id · type      │
                       │ is_folder    │        │ uid · name         │
                       └──────┬───────┘        └────────────────────┘
                              │
                              │ jsonb_path_query_array(data::jsonb,
                              │   '$.panels[*].type')  → 拆出 panel 类型
                              ▼
                     timeseries / stat / table / gauge …
```

> 💡 **译注**：**"`user` 必须加双引号"这一条是查元数据库时的高频踩坑点**，值得记住它的成因。PostgreSQL 在解析 SQL 时，未加引号的标识符会被**折叠成小写**，并且如果撞上保留关键字（`user`、`order`、`group`、`table` 都是）就会按关键字语义解析。所以 `select count(*) from user;` 实际上问的是"当前数据库用户"，返回一行一列，看起来"能跑"，但**结果完全没有意义**——这类错误最危险的地方就是它不报错。Grafana 建表时用 `user` 这个名字是历史遗留，所以对着 Grafana 库写 SQL 时，养成给 `"user"` 加引号的习惯。

> 💡 **译注**：**`where is_folder = 'f'` 这个条件不能漏**。Grafana 在 5.0 引入 folder 之后，把"文件夹"也存进了 `dashboard` 表（用 `is_folder` 区分），所以不加这个条件的 `count(*)` 会把文件夹也算成 dashboard。文中 3684 这个数字之所以可信，正是因为加了过滤。类似地，统计"有多少块 dashboard 真的有人在看"时还要再叠加 `dashboard_version`、`star` 或 usage stats 这些表——**元数据库的自查统计，条件写错比不写更误导**。

> 💡 **译注**：最后那条"最常用 panel 类型"的查询是全文最有技巧性的一条，值得拆开讲。`jsonb_path_query_array(data::jsonb, '$.panels[*].type ? (@ != "row")')` 做了三件事：把 `dashboard.data` 从文本转成 `jsonb`；用 JSON Path 取出**所有 panel 的 type 字段**组成数组；用过滤表达式 `? (@ != "row")` 排除掉 `row` 类型（row 只是布局容器，不是真正的可视化）。之后 `jsonb_array_elements_text(...)` 把这个数组**展开成多行**，才能配合 `COUNT(*)` 做聚合。这个"**为了聚合，先把数组展开成行**"的模式，是所有"存储在 JSON 列里的半结构化数据要做统计分析"时的通用套路。

> 💡 **译注**：这份输出本身就能读出很有意思的存量画像，注意几个信号。**`graph` 有 1691 个、`singlestat` 有 972 个、`table-old` 有 132 个**——这三个都是 Grafana 已废弃的旧 panel 类型，说明这 3000 块 dashboard 里有相当一部分是多年未重写过面板的老资产；而 `timeseries`（`graph` 的继任者）有 16045 个，说明新写的部分已经全面转向新类型。另外 `grafana-piechart-panel`、`grafana-worldmap-panel`、`flant-statusmap-panel` 这些是**社区插件**，它们出现在榜单里意味着这台实例依赖外部插件生态——**升级 Grafana 前必须逐一确认这些插件是否还有兼容版本**，否则升级后这些 panel 会直接空白。

> 💡 **译注**：**"用 SQL 直接查 Grafana 元数据库"这种做法的适用边界要说清楚**。它非常适合"存量盘点"这类一次性的运营分析——有多少 org、谁在用哪个数据源、老 panel 占比多少——因为这些问题的答案就在库里，绕过 API 最快。但它有两条硬边界：其一，**表结构不是公开契约**，Grafana 大版本升级时可能改列名或迁移数据（虽然对核心表相当保守），所以这类脚本要当作"会随版本失效的一次性工具"而非长期监控；其二，**大实例上直接查库有性能风险**，那条 panel 统计用了 1.4 秒（文中 `Time: 1413.119 ms`），在几千块 dashboard 上做全表 JSON 解析，随意执行可能影响正在服务的查询。

---

## 总结

**关键结论**

- 有了这些信息，我们就知道该如何通过提供恰当的培训来更好地支持用户
- Grafana 提供了一种通过 organization 来组织内容的好方式
- organization ID

**行文脉络**

- 组织、用户、dashboard 与数据源
- 用 SQL join 深入挖掘
- 理解用户行为

*（本段由正文结构与核心要点自动整理。）*
