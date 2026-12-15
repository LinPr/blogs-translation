# ClickHouse v21.10 发布

> 原文标题：ClickHouse v21.10 Released
> 原文链接：https://clickhouse.com/blog/click-house-v2110-released
> 发布日期：2022-07-12
> 原文作者：Rich Raposa

---

## 核心要点

- 21.10 是 [宣布成立 ClickHouse, Inc](https://clickhouse.com/blog/en/2021/clickhouse-inc/) 之后的第一个版本，实际发布日为 **2021-10-17**。
- 本版共 **79 位贡献者**、**1255 次提交**、**211 个 pull request**。
- UDF 支持用 lambda 表达式定义，例如 `CREATE FUNCTION plus_one as (a) -> a + 1`。
- 新增两个表引擎 **Executable** 与 **ExecutablePool**，可以把查询结果流式喂给自定义 shell 脚本。
- 新增 `log_queries_probability` 设置，按 0.0–1.0 的概率对查询日志采样，不必全量落盘。
- `GROUP BY`、`ORDER BY`、`LIMIT BY` 支持位置参数，`ORDER BY 2,3` 直接按第 2、3 列排序。

## 导读

这篇是 ClickHouse 21.10 的发布说明，篇幅不长，但每一项都指向一个具体的使用痛点：UDF 用 lambda 定义让函数注册变轻；Executable/ExecutablePool 把「查询结果交给外部脚本」变成引擎能力；`log_queries_probability` 解决高 QPS 下查询日志本身成为负担的问题；位置参数则是纯粹的 SQL 书写便利。读完你能判断这个版本里哪几项值得立刻升级来用，以及官方的学习资源和贡献入口在哪。

---

很高兴与你分享我们[宣布成立 ClickHouse, Inc](https://clickhouse.com/blog/en/2021/clickhouse-inc/) 以来的第一个版本。21.10 版本包含来自多位贡献者（其中很多来自我们的社区）的新提交，感谢你们持续的想法、开发和支持。我们的工程团队始终把全部注意力放在为社区和用户提供最快、最具扩展性的 OLAP DBMS 上，同时实现众多新特性。在 21.10 版本中，我们共有 **79 位贡献者**，完成了 **211 个 pull request** 中的 **1255 次提交**——多么出色的社区，我们珍视你们的每一份贡献。

下面重点介绍 21.10 中一些令人兴奋的新能力：

* 用户定义函数（UDF）现在可以[用 lambda 表达式创建](https://clickhouse.com/docs/en/sql-reference/functions/#higher-order-functions)。例如 `CREATE FUNCTION plus_one as (a) -> a + 1`。
* 两个新的表引擎：Executable 与 ExecutablePool，它们允许你把查询结果以流的方式交给自定义 shell 脚本处理。
* 不必再记录每一条查询（那可能产生海量日志！），现在可以对查询做随机采样记录。记录多少条由 0.0（不记录任何查询）到 1.0（记录全部查询）之间的概率决定，使用新设置 `log_queries_probability` 配置。
* `GROUP BY`、`ORDER BY` 与 `LIMIT BY` 子句现在支持位置参数。例如 `SELECT foo, bar, baz FROM my_table ORDER BY 2,3` 会按 bar 与 baz 这两列排序结果（不必再写一遍列名！）。

> 💡 **译注**：`log_queries_probability` 之所以值得注意，是因为查询日志本身是一条写入路径：高 QPS 场景下 `system.query_log` 的写入量可能和业务数据同一量级，磁盘与 merge 压力都算在你头上。采样在**写入侧**就把量砍掉，而不是事后查询时过滤，代价是丢失单条查询的可追溯性——所以它适合「统计趋势」而不是「审计某一条慢查询」。真要审计，就该把概率设回 1.0 或改走其他链路。

我们也非常高兴地宣布，在 Learn ClickHouse 门户中为你提供了一些新的免费培训：[https://clickhouse.com/learn/lessons/whatsnew-clickhouse-21.10/](https://clickhouse.com/learn/lessons/whatsnew-clickhouse-21.10/)

我们始终在倾听新的想法，也乐于欢迎新的贡献者加入 ClickHouse 项目。无论是提交代码，还是改进我们的文档和示例，都请通过给我们发 pull request 或提交 issue 来参与。我们的新开发者贡献指南可以帮你上手：[https://clickhouse.com/docs/en/development/developer-instruction/](https://clickhouse.com/docs/en/development/developer-instruction/)

## ClickHouse 发布说明

版本 21.10

发布日期：2021-10-17

发布说明：[21.10](https://github.com/ClickHouse/ClickHouse/blob/master/CHANGELOG.md)

## 总结

- **版本定位**：21.10 是公司化之后的首个版本，2021-10-17 发布，79 位贡献者、211 个 PR、1255 次提交。
- **UDF 更轻**：`CREATE FUNCTION ... AS (a) -> a + 1` 让简单函数不必落地成 XML 配置或外部脚本。
- **外接脚本成引擎**：Executable / ExecutablePool 把「查询结果流给 shell 脚本」标准化，适合把 ClickHouse 接到既有命令行工具链上。
- **日志可采样**：`log_queries_probability` 在 0.0–1.0 之间取舍可观测性与写入成本，注意采样后不能用于单条查询审计。
- **SQL 书写便利**：位置参数省掉重复列名，但列顺序一变语义就变，生产 SQL 里仍建议显式写列名。
- 配套资源是 Learn ClickHouse 的《What's New in 21.10》课程与新开发者贡献指南；页头 2022-07-12 为博客归档时间戳，真实发布日期为 2021-10-17。
