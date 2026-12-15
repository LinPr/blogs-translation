# 必备监控查询：在 ClickHouse Cloud 里搭一个监控仪表盘

> 原文标题：Essential Monitoring Queries: Creating a Dashboard in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/essential-monitoring-queries-creating-a-dashboard-in-clickHouse-cloud
> 发布日期：2025-05-20

---

## 核心要点

- 把散落在 `system` 表上的「必备监控查询」固化成 ClickHouse Cloud 仪表盘：一次搭好、反复复用，不必每次重新翻查历史查询。
- 起点是一条跑在 `clusterAllReplicas(default, system.parts)` 上的查询，按行数、数据量和主键内存占用列出集群里最大的表。
- 平均查询耗时 + 请求数适合做成时间序列折线图；「哪些用户最近跑查询最多」适合做成表格。
- 用 ClickHouse [Query Parameters](https://clickhouse.com/docs/sql-reference/syntax#defining-and-using-query-parameters) 给折线图挂一个时间过滤器，默认 3 天，仪表盘从静态报表变成可交互。
- 每个仪表盘有独立 URL，可在同一个 Cloud organization 内直接分享给同事。
- 产出是省下「翻旧查询」的时间，把它花在优化性能上。

## 导读

这篇是 ClickHouse Support 团队「必备监控查询」系列的延续：前一篇给了一堆可以直接粘贴的 SQL，这一篇示范怎么把它们组装成一个可持续使用的仪表盘。全文是一个操作流程——在 SQL 控制台里跑查询、保存、加进新仪表盘、选可视化类型、加图例和数字格式、最后用查询参数做时间过滤。它不讲原理，讲的是「点哪里」。读完你能在几分钟内复刻出同样的四组件仪表盘，并知道每个组件对应原文中哪条查询。

---

监控 ClickHouse 常常让人感觉东一块西一块，尤其是在 system 表和临时查询之间反复跳转的时候。在[之前的一篇博客](https://clickhouse.com/blog/monitoring-troubleshooting-select-queries-clickhouse)里，ClickHouse Support 团队给出了一些「必备监控查询」，帮用户借助 ClickHouse 强大的 system 表来监控自己的实例。本文则把上一篇里的那些必备查询，变成一个在 ClickHouse Cloud 里集中、可复用的仪表盘，让你几次点击就能拿到实时可见性。

下面是我们即将做出来的最终效果：

![Untitled2.gif](https://cms.clickhouse-dev.com:1337/uploads/Untitled2_daa070c137.gif)

我们先对 `system.parts` 跑一条查询，给我的集群一个全局概览。具体来说，它按行数、数据量和主键大小展示最大的那些表：

```sql
SELECT
    table,
    sum(rows) AS rows,
    max(modification_time) AS latest_modification,
    formatReadableSize(sum(bytes)) AS data_size,
    formatReadableSize(sum(primary_key_bytes_in_memory)) AS primary_keys_size,
    any(engine) AS engine,
    sum(bytes) AS bytes_size
FROM clusterAllReplicas(default, system.parts)
WHERE active
GROUP BY
    database,
    table
ORDER BY bytes_size DESC
```

在 ClickHouse Cloud 里，我们会保存这条查询，并把它加进一个新仪表盘——`Monitoring SELECT queries`：

![unnamed (1).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_1_efc260a1d6.png)

![unnamed (2).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_2_e88c2e9e9f.png)

当我导航到 Dashboards 标签页时，现在就能看到一块全新的仪表盘，里面带着我刚加的那个表格组件：

![unnamed (3).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_3_62ac8852c9.png)

我会继续把博客文章里的几条查询以表格形式加进这个仪表盘。接着做出第一张折线图，展示平均查询耗时和请求数——这类数据在 SQL 控制台里做成时间序列折线图效果很好：

![unnamed (4).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_4_50b86a0016.png)

我会把这个可视化加进仪表盘。同时加一个图例，并改一下序列的数字格式，这样鼠标悬停在序列上时只显示一位小数：

![unnamed (5).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_5_5c0d199cea.png)

最后，再加一张表，展示最近哪些用户跑的查询最多。现在我手上有一块可以随时回看、用来监控集群查询情况的仪表盘。作为最后一步，我会用 ClickHouse 的[查询参数](https://clickhouse.com/docs/sql-reference/syntax#defining-and-using-query-parameters)给折线图加一个基于时间的过滤器，让仪表盘变成可交互的。我会修改底层查询并保存：

![unnamed (6).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_6_a99e3a5922.png)

我会把这个过滤器的值来源配置成「Filter」，并保留 3 天的默认值：

![unnamed (7).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_7_726a732d61.png)

现在，看仪表盘的人可以自己切换折线图上显示几天的数据：

![unnamed (8).png](https://cms.clickhouse-dev.com:1337/uploads/unnamed_8_c76c2a1edf.png)

这就是最终成果！每块仪表盘都有自己的 URL，所以通过浏览器地址就能轻松分享给同一个 Cloud organization 里的同事：

![Untitled2.gif](https://cms.clickhouse-dev.com:1337/uploads/Untitled2_daa070c137.gif)

有了这块仪表盘，你花在翻找以前写过的查询上的时间会变少，花在优化性能上的时间会变多。可以拿示例查询试着搭一块自己的，或者按你具体的负载去定制这些查询。

> 💡 **译注**：为什么值得把查询「搬进」仪表盘，而不是留在查询历史里？因为这些监控查询的价值不在单次执行，而在**对比**——同一个数字昨天是多少、一小时前是多少。查询历史只能给你文本，仪表盘则固化了「查询 + 可视化 + 时间范围 + 参数」这一整套上下文，并且天生带 URL 可以分享。更重要的是，第一条查询用的是 `clusterAllReplicas`：单看某一台 replica 的 `system.parts` 会低估整表规模，只有跨副本聚合才能看到集群级的真实体量，而这个细节很容易在复制粘贴中丢掉。

## 总结

- **前一篇给查询，这一篇给容器**：`system.parts` 概览、耗时/请求数折线、用户排名这三类信息，各自适合的呈现形式不同（表格 / 时间序列 / 表格），选错类型会让同一份数据难读很多。
- **`clusterAllReplicas` 是集群视角的前提**：只在单副本上聚合，数字会显著偏小，因为每个副本各持有一部分 part 信息。
- **交互性靠查询参数而不是重写查询**：把时间范围抽成参数、值来源指向 Filter，一块仪表盘就同时服务了「看 1 天」和「看 30 天」两种需求。
- **可复用比可观测更重要**：文中反复强调的是「不用再翻旧查询」。监控查询一旦固化，团队里每个人拿到的口径就是一致的，这比多做几个漂亮图表更有价值。
- **适用边界**：这套做法面向的是「已知要监控什么」的场景。如果你还不知道该看哪些指标，应该先回到前一篇的查询清单里挑，而不是从仪表盘布局开始设计。
