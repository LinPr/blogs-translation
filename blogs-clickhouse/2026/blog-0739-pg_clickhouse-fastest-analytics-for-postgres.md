# pg_clickhouse 是 ClickBench 上最快的 Postgres 扩展

> 原文标题：pg_clickhouse is the fastest Postgres extension on ClickBench
> 原文链接：https://clickhouse.com/blog/pg_clickhouse-fastest-analytics-for-postgres
> 发布日期：2026-08-17

---

## 核心要点

- 在 ClickBench 全部 42 条查询上，pg_clickhouse 是**最快的 PostgreSQL 扩展**，性能只略慢于原生 ClickHouse，且在 ARM64（c8g）与 AMD64（c6a）两种实例上都紧跟其后。
- 它的架构核心是「把分析执行整体下推」：Postgres 只负责改写查询、发起网络往返、把结果转回 Postgres，自身不执行分析负载，因此不与应用的事务查询争抢同一节点的资源。
- 与「在 Postgres 里内嵌列式存储和执行引擎」的扩展不同，这条路可以独立扩缩容；数据量到 TB 或数十 TB 时，资源争用才是主要瓶颈。
- ClickBench 用的是单张反规范化表、没有 `JOIN`，所以它的成绩证明的不是 join 下推，而是**聚合与表达式下推的覆盖度**：`COUNT`/`SUM`/`AVG`/`COUNT(DISTINCT)`、`GROUP BY`、`HAVING`、`ORDER BY COUNT()`、`EXTRACT`/`DATE_TRUNC`、`LIKE`/`REGEXP_REPLACE`、`CASE WHEN` 等都能下推。
- 子查询与 CTE 的下推正在开发中；最近一次发布是 v0.1.4。

## 导读

这是一篇基准测试结论文，回答的问题是：把分析负载留在 Postgres 里做，还是推到 ClickHouse 上做，代价差多少？答案是 pg_clickhouse 在 ClickBench 上跑到了所有 Postgres 扩展里的第一名，且只比原生 ClickHouse 略慢。读完之后你会明白这个成绩为什么主要归功于「下推」而不是某种缓存或索引魔法，以及在什么数据规模上这种架构差异才会真正显现。

---

2025 年 12 月，我们发布了 [pg_clickhouse](https://github.com/ClickHouse/pg_clickhouse)——一个可以让你直接从 Postgres 查询 ClickHouse 的 PostgreSQL 扩展。它的首要目标是尽可能减小把分析负载从 Postgres 迁到 ClickHouse 所需的迁移工作量。在设计 pg_clickhouse 时，我们做了刻意的架构选择，确保你既能继续用熟悉的 Postgres 接口处理事务查询与分析查询，又能借助 ClickHouse 的全部能力做分析。

本文就来审视这些设计选择，并通过在 [ClickBench](https://benchmark.clickhouse.com/) 上对 pg_clickhouse 做基准测试，展示它们的性能影响。

{{< figure src="/images/posts/clickhouse/blog-0739-pg_clickhouse-fastest-analytics-for-postgres/01-flow.svg" caption="pg_clickhouse 的下推路径：分析查询在 Postgres 里被改写后整体发往 ClickHouse 执行，Postgres 只承担路由与结果转换，因此分析负载不消耗 Postgres 自身的 CPU 与内存。" >}}

## 查询下推 vs. 把分析硬塞进 Postgres

我们把 **pg_clickhouse** 设计成尽量把分析执行卸载到 ClickHouse，从而把 Postgres 的负载降到最低。它不在 Postgres 内部跑重量级分析、消耗其资源，而是重写查询交给 ClickHouse 执行，只把结果取回来——在尽力而为的前提下。

这个架构与大多数分析扩展形成对比：后者把列式存储和分析执行引擎直接嵌在 Postgres 里。这类做法虽然能加速分析，但它们依然依赖 Postgres 的资源，最终受限于单个共享节点。当数据量增长到 TB 乃至数十 TB 级别，分析负载开始与事务负载争抢同一套系统资源。

通过把执行委托给 ClickHouse，pg_clickhouse 让两者可以独立扩缩容，并避免了 Postgres 内部的资源争用。这种模式对扫描数百万乃至数十亿行的重聚合查询尤其有效。在这个语境下，有效的**查询下推**才是核心挑战——不只是过滤条件，聚合尤其如此。

## pg_clickhouse 是 ClickBench 上最快的 Postgres 扩展

为了评估这些设计选择的影响，我们最近把 pg_clickhouse 加进了 ClickBench——一个分析型 DBMS 的标准基准。

截至 1 月底，结果出来了：***pg_clickhouse 是[最快的 PostgreSQL 扩展](https://benchmark.clickhouse.com/#system=+gkus|_b|pnc|saB&type=-&machine=-ca2l|6t|g4e|6ax|ae-l|6ale|g-l|3al&cluster_size=-&opensource=-&hardware=+c&tuned=+n&metric=combined&queries=-)，胜过所有其他 Postgres 分析扩展，性能只比原生 ClickHouse 略慢。*** 在全部 42 条 ClickBench 查询上，无论 ARM64（c8g）还是 AMD64（c6a）实例，性能都紧贴 ClickHouse。

![pg_clickhouse 与 ClickHouse 在 arm64（c8g）与 amd64（c6a）服务器上的 ClickBench 性能对比截图。](https://clickhouse.com/uploads/clickbench_2026_02_02_c689143402.png)

这些结果印证了 pg_clickhouse 确实把整个查询执行下推到了 ClickHouse。唯一可测量的额外开销来自查询改写、网络往返，以及把结果转换成 Postgres 类型。Postgres 自己不执行分析负载，它纯粹扮演路由与结果层的角色。

> 💡 **译注**：这就是「扩展」这个词在两种架构里含义不同的地方。内嵌列式引擎的扩展是在 Postgres 进程里抢 CPU 和 buffer，本质上仍然是单机扩展；而 pg_clickhouse 把 Postgres 降级成一个 SQL 前端，真正的并行、向量化、列式扫描都发生在另一台（或一组）ClickHouse 节点上。所以「只略慢于原生 ClickHouse」这句话的含义是：跨库调用的固定成本（往返 + 类型转换）在 42 条查询里被摊薄到接近零，而不是说 Postgres 变快了。

## 全面的聚合与表达式下推

ClickBench 用的 schema 相对简单：一张反规范化表，没有 `JOIN`。这虽然回避了 join 下推的复杂度，但也凸显了另一个同样重要的东西：*全面的聚合与表达式下推*。

这个基准覆盖了 pg_clickhouse 完全交由 ClickHouse 执行的一系列操作，包括：

*   `COUNT()`、`SUM()`、`AVG()`、`COUNT(DISTINCT)`
*   `MIN()`、`MAX()`
*   `GROUP BY`
*   `ORDER BY`（包括 `ORDER BY COUNT()`）
*   `HAVING`
*   `EXTRACT()`、`DATE_TRUNC`
*   日期比较
*   `LIKE`、`REGEXP_REPLACE()`
*   `CASE WHEN`

这些只是目前已支持的聚合、函数与表达式的一部分。我们会继续扩大覆盖范围、记录已支持的模式、补上剩余的缺口——最近的一次就是[昨天的 0.1.4 发布](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.1.4)。

而且我们不会停在这里。支持更复杂查询形态的工作已经在进行，包括子查询与 [CTE](https://www.postgresql.org/docs/current/queries-with.html)。未来几个月我们会分享更多进展。

## 开始使用

想开始用 **pg_clickhouse**，可以跟着[这份快速上手指南](https://github.com/ClickHouse/pg_clickhouse/blob/main/doc/tutorial.md)试用开源版本。**pg_clickhouse** 也已经包含在我们的[托管 Postgres 服务](https://clickhouse.com/cloud/postgres)里。

---

## 试用 ClickHouse 托管的 Postgres

对于需要规模化的应用，ClickHouse + Postgres 已成为统一数据栈。随着 Managed Postgres 在 ClickHouse Cloud 上线，这套栈从第一天起就是可选项。

[获取访问权限](https://clickhouse.com/cloud/postgres?loc=blog-cta-1557-try-postgres-managed-by-clickhouse-get-access&utm_blogctaid=1557)

---

## 总结

- **成绩的性质要看清**：ClickBench 是单表、无 join 的负载，所以第一名证明的是聚合与表达式下推的完整度，而不是「pg_clickhouse 擅长 join」。join 与子查询的下推当时仍在开发中。
- **架构差异只在特定规模下才显现**：小结果集的聚合查询走哪条路都快，因为瓶颈不在执行；当数据涨到 TB 级、分析开始与事务争抢同一节点的 CPU 和内存时，「执行在哪台机器上」才成为决定性因素。
- **Postgres 仍然是路由层而非执行层**：可测量的额外开销只有查询改写、网络往返、结果类型转换三项——这也意味着如果结果集本身很大，往返与转换成本会重新变成瓶颈（此时该考虑流式或直接连 ClickHouse）。
- **下推是渐进工程，不是一次性开关**：v0.1.4 仍在补函数覆盖，子查询与 CTE 还在路上；遇到没覆盖的表达式，回退到本地求值的结果就是性能断崖式下跌。
- 一句话：它把「Postgres 做分析」这个问题的解法从「给 Postgres 加引擎」换成了「让 Postgres 别做」。
