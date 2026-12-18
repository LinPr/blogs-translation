# ClickHouse Grafana 插件 2.0 发布

> 原文标题：ClickHouse Plugin for Grafana - 2.0 Release
> 原文链接：https://clickhouse.com/blog/clickhouse-grafana-plugin-2.0
> 发布日期：2022-09-02
> 原文作者：Dale McDiarmid

---

## 核心要点

- 2.0 用 ClickHouse 服务端的 `additional_table_filters` 设置取代了客户端 AST 解析，ad-hoc 过滤器的问题迎刃而解；该能力随 **ClickHouse 22.7** 引入（PR #38475）。
- 不再需要 JS 侧理解 SQL 结构：Grafana 只把 `{'表名': '条件'}` 这样的 map 通过 SETTINGS 发过去，由 ClickHouse 自己决定把条件注入到哪一层 WHERE / IN。
- 新增 **HTTP 传输**支持（借助 clickhouse-go 社区贡献），可在数据源级别选择 native 或 HTTP，HTTP/HTTPS 默认端口是 **8123/8443**；连接超时与查询超时也就此分开配置。
- 完整支持 **JSON 数据类型**（ClickHouse 22.6 引入），JSON 叶子节点可当普通列画图，JSON 对象/数组则按 Tuple/Nested 处理、在 Explore 和 Logs Panel 里以字符串展示。
- 变量 "All" 的自动优化被移除：需要用户自己用 `$__conditionalAll(...)` 包裹 `IN` 子句，选中 All 时该条件被替换成 `1=1`。
- 破坏性变更：Ad-hoc 过滤器依赖 ClickHouse ≥ 22.7；`additional_table_filters` 走 SETTINGS，只读用户需 `readonly=2` 才能用，因此对公共实例不推荐开启。

## 导读

这是一篇版本发布说明，讲的是 Grafana 官方 ClickHouse 数据源插件从 1.x 跨到 2.0 的变化。核心动作是把「怎么把过滤器塞进用户的 SQL」这件事从浏览器端的 AST 解析搬到了 ClickHouse 服务端：新加的 `additional_table_filters` 设置让查询自带过滤条件，由分析器负责注入。围绕这个改动，2.0 顺带补上了 HTTP 传输（便于过负载均衡和代理）、JSON 类型的完整支持，并把变量的 "All" 优化交给用户显式声明。读完你能判断升级前必须确认哪些前置条件，以及两个典型坑在哪。

---

![Blog post.png](https://clickhouse.com/uploads/Blog_post_4b5c626548.png)

[今年 5 月](https://grafana.com/blog/2022/05/05/introducing-the-official-clickhouse-plugin-for-grafana/)，我们发布了[第一方的 ClickHouse Grafana 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)，由 Grafana 与 ClickHouse 合作开发。作为维护并改进这个插件的承诺的一部分，我们很高兴宣布 2.0 版本发布。

这个主版本包含一项根本性变化：解析 ClickHouse 查询的方式改了，这应该能解决用户围绕 ad-hoc 过滤器遇到的一类常见问题。我们还新增了以 HTTP 作为传输协议的支持，并增强了对 ClickHouse 数据类型的支持，包括 JSON。

## 一种更好的过滤器处理方式

最初开发插件时，我们想用上 Grafana 最新的插件框架。这样可以确保我们支持 Alerting 这类有服务端依赖的特性。通过这个新框架，我们实现了 ad-hoc 过滤器的初版。这个强大的 Grafana 特性[只对最流行的数据源开放](https://grafana.com/docs/grafana/latest/variables/variable-types/add-ad-hoc-filters/)，它允许用户通过选择列、运算符和值来过滤所有可视化。我们的初版大体可用，但它依赖客户端的 [AST](https://en.wikipedia.org/wiki/Abstract_syntax_tree) 实现去解析 SQL 查询。即便对有经验的开发者，这也是个复杂问题——尤其因为 ClickHouse SQL 为帮助用户构建分析查询而做了若干扩展。这个实现随后成了[若干 issue](https://github.com/grafana/clickhouse-datasource/issues?q=is%3Aissue+label%3A%22AST+2.0%22+) 的来源，主要集中在[Grafana 变量、模板](https://grafana.com/docs/grafana/latest/variables/)和子查询的使用上。

与其继续在 AST 解析器上投入时间，我们联系了一个已经最优地解决了这个问题的团队：ClickHouse 核心开发团队的朋友们。经过一些[简短讨论](https://github.com/ClickHouse/ClickHouse/issues/29922)，`additional_table_filters` [在 22.7 中诞生了](https://github.com/ClickHouse/ClickHouse/pull/38475)。它允许任意过滤器作为 SETTINGS 的一部分随查询一起发送。ClickHouse 在解析查询时，可以把这些过滤器注入到合适的子句里。

欢迎在 [sql.clickhouse.com](https://sql.clickhouse.com) 上测试下面的任何示例。所有表都在 `blogs` 库里，所以 `FROM <table>` 子句需要相应调整，即改成 `FROM blogs <table>`。

看一个来自[英国房产价格数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)的简单查询。

```sql
SELECT
    toStartOfYear(date) AS time,
    town,
    round(avg(price)) AS price
FROM uk.uk_price_paid
WHERE town IN (
    SELECT town
    FROM uk.uk_price_paid
    WHERE town != 'GATWICK'
    GROUP BY town
    ORDER BY avg(price) DESC
    LIMIT 10
)
GROUP BY
    time,
    town
ORDER BY time ASC
```

这个简单查询告诉我们，全英最贵的 10 个城镇随时间变化的平均房价。注意我们排除了 Gatwick，因为它是个异常值。这在 Grafana 里自然会渲染成面积图或折线图。一个合理的过滤器是让用户按城镇过滤。要保证它被注入到查询的正确位置，本身就是个挑战。基于 JavaScript 的方案虽然可行，但得覆盖所有边角情况。比如这里，最优做法是把城镇过滤条件注入到 `IN` 子句里，并与 `town != 'Gatwick'` 做 AND。

![prices_per_town.png](https://clickhouse.com/uploads/prices_per_town_a74296ab09.png)

> **Note**：由于权限不足，无法使用 `additional_table_filters`，若以 sql.clickhouse.com 作为 ClickHouse 数据源，Adhoc 过滤器将不会生效。详见下文"注意变更"一节。

添加一个 ad hoc 过滤器并选择 `town=London`，会让 Grafana 发送如下查询：

```sql
SELECT toStartOfYear(date) AS time, town, round(avg(price)) AS price
FROM uk_price_paid
WHERE town IN (SELECT town
               FROM uk_price_paid
               WHERE uk_price_paid.town != 'GATWICK'
               GROUP BY town
               ORDER BY avg(price) DESC
               LIMIT 10)
GROUP BY time, town
ORDER BY time SETTINGS additional_table_filters = {'uk_price_paid' : 'town = \'LONDON\' '}
```

接下来由 ClickHouse 去做这件苦活：搞清楚这个子句该加在哪里——注意过滤器被写成一个 map，键等于表名 `uk_price_paid`。

![filtered_london.png](https://clickhouse.com/uploads/filtered_london_13f9c3c9b2.png)

![2.0 的 ad-hoc 过滤器链路：Grafana 只把「表名 → 条件」的 map 塞进 SETTINGS，由 ClickHouse 分析器在解析阶段决定注入到哪个 WHERE 或 IN 子句。](/images/posts/clickhouse/blog-0275-clickhouse-grafana-plugin-2.0/01-flow.svg)

继续添加过滤器也很轻松。下面的例子里，我们按 district 过滤，聚焦到 Hackney。

```sql
SELECT toStartOfYear(date) AS time, town, round(avg(price)) AS price
FROM uk_price_paid
WHERE town IN (SELECT town
               FROM uk_price_paid
               WHERE uk_price_paid.town != 'GATWICK'
                 AND uk_price_paid.town == 'LONDON'
               GROUP BY town
               ORDER BY avg(price) DESC
               LIMIT 10)
GROUP BY time, town
ORDER BY time settings additional_table_filters = {'uk_price_paid' : 'town = \'LONDON\' AND district = \'HACKNEY\' '}
```

![filtered_camden.png](https://clickhouse.com/uploads/filtered_camden_7919d081a8.png)

为了得到正确结果，ClickHouse 需要确保过滤器被注入到顶层的 WHERE 子句。

虽然这个功能是为满足 Grafana 的需求而加的，但它同样可供更广泛的工具生态利用，用来改进它们的产品。如果它对你有用，请告诉我们！

> 💡 **译注**：为什么把过滤逻辑挪到服务端是关键改进？因为"把条件插进哪一段 SQL"本质上需要完整理解 SQL 方言——子查询、CTE、别名、UNION 都能改变正确插入点。客户端 AST 解析器必须自己复刻这套语义，一旦 ClickHouse 加了新语法就会失配。交给 ClickHouse 自己做就不存在语义鸿沟：过滤器作为 SETTINGS 传入，分析器在生成执行计划前把它们拼进对应表的 WHERE 里，`IN` 子查询里的同名表也会一并命中。

## 为什么需要 HTTP

在底层，Grafana 插件使用 [clickhouse-go](https://github.com/ClickHouse/clickhouse-go) 客户端向 ClickHouse 发送查询。历史上这个客户端通过 native 格式走 ClickHouse 二进制协议通信。这是最高效的通信方式，当初也是出于性能考虑选择的。这对 INSERT 密集的场景很合理，但对 Grafana 常用的聚合查询就没那么必要了。我们的用户经常要求流量走 HTTP，以便开启负载均衡器，或使用 [ch-proxy](https://www.chproxy.org/) 这类代理方案。

得益于[社区贡献](https://github.com/ClickHouse/clickhouse-go/issues/597)，clickhouse-go 驱动现在支持通过 HTTP 传输 native 格式。这项能力如今在 Grafana 里也暴露出来，可以在数据源级别选择。

![config_datasource.png](https://clickhouse.com/uploads/config_datasource_2fa482a6bf.png)

尝试这个特性的同学请记住，HTTP 使用的端口与 Native 不同——默认 HTTP/HTTPS 是 8123/8443。最后，我们把此前共用同一数值的连接超时和查询超时拆开了。

## 欢迎半结构化数据

ClickHouse 22.6 增加了对 [JSON](https://clickhouse.com/blog/getting-data-into-clickhouse-part-2-json) 数据类型支持。在处理复杂嵌套、且结构可能变化的数据时，JSON Object 类型很有优势。该类型在插入时从结构自动推断列，并把它们合并进已有表结构。列会按需创建，用户因此无需维护 schema 就能处理半结构化数据。这个能力有很多用途，尤其是简化把 ClickHouse 当作日志存储引擎来用。

在它进入 ClickHouse 后不久，clickhouse-go 客户端也加上了 JSON 支持。这项支持现已在我们插件的 v2.0 中实现。

JSON 叶子节点现在可以像其他等价基础类型的列一样用于画图。表示 JSON 对象或 JSON 对象列表的列，会分别按 ClickHouse 的 Tuple 和 Nested 类型处理。在 Grafana 里，这意味着把它们渲染成 JSON 字符串。虽然这不兼容 Grafana 的图表，但 JSON 对象可以在 [Explore 视图](https://grafana.com/docs/grafana/latest/explore/logs-integration/#logs-visualization)或 [Logs 面板](https://grafana.com/docs/grafana/latest/visualizations/logs-panel/)里展示——对于把结构化日志存在 ClickHouse 的用户来说，这是个有用的补充。

想测试这个特性，用户可以用[这里](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-other-approaches)描述的日志数据集的一个子集。我们用一个简单 schema：

```sql
SET allow_experimental_object_type=1;

CREATE TABLE http_logs
(
    `message` JSON,
    `timestamp` DateTime
)
ENGINE = MergeTree()
ORDER BY timestamp;

INSERT INTO http_logs (timestamp, message) SELECT
    `@timestamp` AS timestamp,
    concat('{"status":', toString(status), ', "size":', toString(size), ', "clientip": "', toString(clientip), '", "request": ', toJSONString(request), '}') AS message
FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/http/documents-01.ndjson.gz', 'JSONEachRow')
```

上面的数据我们从公开的 S3 bucket 插入——随意实验，或者改用 [sql.clickhouse.com](https://sql.clickhouse.com)！注意我们确保有一个独立于 JSON 的时间列 `timestamp`。由于所有列都被挪到了 message 字段下，每一行看起来是这样：

```
{"message":{"clientip":"40.135.0.0","request":{"method":"GET","path":"\/images\/hm_bg.jpg","version":"HTTP\/1.0"},"size":24736,"status":200},"timestamp":"1998-04-30 19:30:17"}
```

这些 JSON 日志现在可以在 Explore 视图或 Logs 面板里渲染了。我们从响应状态推断出一个 "level" 字段，用来控制颜色渲染。我们建议给所有查询加上 LIMIT 以避免超时，因为 Grafana 需要把完整结果集转换成 frame。

Explore 视图的直方图渲染基于返回结果，不过我们计划在后续版本中像 [Loki 和 Elasticsearch 那样](https://grafana.com/docs/grafana/latest/explore/logs-integration/#logs-visualization)计算完整的区间对数分布。为了不让用户必须在 Grafana 里调整时间范围，我们用数据集的最大日期把这份数据平移到当前时间段。

```sql
SELECT
    now() - (toDateTime('1998-05-08 13:44:46') - timestamp) AS log_time,
    multiIf(message.status > 500, 'critical', message.status > 400, 'error', message.status > 300, 'warning', 'info') AS level,
    message.request.method AS method,
    message.status AS status,
    message.size AS size,
    message.request AS log
FROM logs.http_logs
ORDER BY timestamp DESC
LIMIT 10000
```

![explore.png](https://clickhouse.com/uploads/explore_d50f59fbad.png)

Logs 面板和 Explore 视图都对字段名敏感。要让结果以 Explore 的日志可视化模式（包括直方图）展示，行里必须包含 `log_time` 字段，并按其排序。

JSON 支持要求我们重写插件内部处理 ClickHouse 类型的方式。现在覆盖面应该是完整的，所有类型都支持，包括 Tuple 和 Nested 这类我们因 JSON 工作不得不支持的复杂类型。

## 变量的变化

历史上，我们依赖 AST 来自动优化 WHERE 子句中 `IN` 条件的"用户为变量选了 All"这一情形。插件会把该变量从所有 WHERE 子句中移除，从而避免发送这个条件。这虽然是个好特性，但它依赖 AST，并假定插件完整理解 ClickHouse SQL 方言。在 2.0 中，我们把这项优化交给用户：使用变量的 `IN` 子句应该用宏 `__conditionalAll` 包裹。

举例，假设我们在可视化伦敦的房价，并希望允许按用户选择的 district 过滤，即通过 `district IN (${district:singlequote})`：

![district.png](https://clickhouse.com/uploads/district_3281661460.png)

我们的变量过滤器会是这样——注意可以选择 "All" 选项：

![filter_district.png](https://clickhouse.com/uploads/filter_district_b9843fd471.png)

如果选中 All，查询会变成：

```sql
SELECT
    toStartOfYear(date) AS time,
    district,
    round(avg(price)) AS price
FROM uk.uk_price_paid
WHERE (district IN (
    SELECT district
    FROM uk.uk_price_paid
    WHERE town = 'LONDON'
    GROUP BY district
    ORDER BY avg(price) DESC
    LIMIT 10
)) AND (district IN ('TOWER HAMLETS', 'HACKNEY', 'NEWHAM', 'CITY OF LONDON', 'WALTHAM FOREST', 'REDBRIDGE', 'BARKING AND DAGENHAM', 'HAVERING', 'HARINGEY', 'EPPING FOREST', 'ISLINGTON', 'CAMDEN', 'CITY OF WESTMINSTER', 'BARNET', 'HARROW', 'HILLINGDON', 'ENFIELD', 'EALING', 'HOUNSLOW', 'HAMMERSMITH AND FULHAM', 'LEWISHAM', 'BRENT', 'WANDSWORTH', 'SOUTHWARK', 'LAMBETH', 'GREENWICH', 'KENSINGTON AND CHELSEA', 'MERTON', 'BROMLEY', 'RICHMOND UPON THAMES', 'CROYDON', 'BEXLEY', 'KINGSTON UPON THAMES', 'HARLOW', 'SUTTON', 'CITY OF BRISTOL', 'MALVERN HILLS', 'THURROCK', 'RHONDDA CYNON TAFF'))
GROUP BY
    time,
    district
ORDER BY time ASC
```

对于只有少数取值的变量（比如伦敦的 district）这没问题，但列表一长就成了性能负担。要优化，用户可以用 `__conditionalAll` 包住这个子句，例如：

```sql
SELECT toStartOfYear(date) AS time,
       town,
       round(avg(price))   AS price
FROM uk_price_paid
WHERE town IN (
    SELECT town
    FROM uk_price_paid
    WHERE town != 'GATWICK' AND $__conditionalAll(district IN (${district:singlequote}), $district)
    GROUP BY town
    ORDER BY avg(price) DESC
    LIMIT 10
)
GROUP BY time, town
ORDER BY time ASC
```

选中 "All" 时，district 限制会被直接替换成 `1=1` 条件。

```sql
SELECT
    toStartOfYear(date) AS time,
    district,
    round(avg(price)) AS price
FROM uk.uk_price_paid
WHERE (district IN (
    SELECT district
    FROM uk.uk_price_paid
    WHERE uk_price_paid.town = 'LONDON'
    GROUP BY district
    ORDER BY avg(price) DESC
    LIMIT 10
)) AND (1 = 1)
GROUP BY
    time,
    district
ORDER BY time ASC
```

## 注意变更

除了上面描述的大幅新增，这个版本还修复了[若干 bug](https://github.com/grafana/clickhouse-datasource/issues?q=is%3Aissue+label%3Abug+is%3Aclosed)。移除 AST 具体意味着这个版本确实带有一些破坏性变更——除了需要手动优化 IN 过滤器之外，用户还应注意：

* 新的 Adhoc 过滤器实现依赖 `additional_table_filters` 特性，因此需要 ClickHouse 22.7。更早版本的 ClickHouse 不会填充过滤器。如果你不能升级到大于等于该版本的 ClickHouse，请不要升级插件。
* `additional_table_filters` 是随查询在 SETTINGS 里传的。除非设置 [readonly=2](https://clickhouse.com/docs/en/operations/settings/permissions-for-queries/#settings_readonly)，否则只读用户不允许这样做。这并不理想，我们不建议对公开的 ClickHouse 实例这样设置。我们知道这里需要改进，[敬请期待](https://github.com/ClickHouse/ClickHouse/issues/40244)。

基于上述原因，Adhoc 过滤器对 sql.clickhouse.com 不会生效。

对于想贡献或跟进最新 issue 和改进的用户，官方 ClickHouse 插件是一个[开源项目](https://github.com/grafana/clickhouse-datasource)，托管在 GitHub 上，用 TypeScript 和 Go 实现。我们始终重视你的反馈，也鼓励用户提 issue，这样我们才能持续改进插件。

---

## 总结

- **2.0 的架构拐点是服务端过滤**：Grafana 不再解析 SQL，只把 `additional_table_filters` 以 SETTINGS map 形式传下去，ClickHouse 负责注入到正确的 WHERE / IN 位置，从根上解决了变量、模板和子查询引发的错位。
- **升级前提必须确认 ClickHouse ≥ 22.7**：低于该版本过滤器会被静默忽略——查询能跑通但没有过滤效果，这是最容易误判的坑。
- **只读用户会踩权限坑**：`additional_table_filters` 属于 SETTINGS，`readonly=1` 会被拒绝，需要 `readonly=2`；作者明确不建议在公开实例上放开，因此公共 play 环境里 ad-hoc 过滤器不可用。
- **HTTP 传输是为了基础设施适配而非性能**：native 格式走 HTTP 让流量可以过负载均衡器和 ch-proxy，端口从 native 的 9000 变为 8123/8443。
- **JSON 支持带来类型系统的重写**：叶子节点当基础类型画图，JSON 对象/列表退化为 Tuple/Nested 的字符串展示，适合在 Explore 和 Logs 面板里看日志，但别指望用它们画时间序列。
- **变量的 "All" 优化从自动变为显式**：用 `$__conditionalAll(cond, var)` 包裹，代价是用户要从"插件帮我优化"切换到"我知道自己在优化什么"。
