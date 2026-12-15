# 用日志聚类提升日志压缩率

> 原文标题：Improve logs compression with log clustering
> 原文链接：https://clickhouse.com/blog/improve-compression-log-clustering
> 发布日期：2025-10-30
> 原文作者：Lionel Palacin

---

## 核心要点

- 用 Drain3 + ClickHouse UDF 把原始应用日志自动结构化：先挖出日志模板，再把关键字段抽成列。
- 效果是把原本只有 19 倍的压缩比提到 **45 倍**（对比基准是 `raw_logs` 表的压缩体积），同时日志仍可查询、也能完整还原。
- 全部结构化日志塞进一张表只能拿到 22 倍；**按服务拆表**、为每个服务单独定制数据类型与排序键后，才跳到 45 倍。
- 还原原始日志靠 `ALIAS` 列：不占磁盘、查询时才用模板拼回去，查询体验与原始表一致。
- Drain3 通过 `executable_pool` 类型的 UDF 跑在 ClickHouse 内部，Cloud 上只需提供 `requirements.txt` 就能部署。
- 未匹配模板的长尾日志（本例约 0.03%）保留原样，不影响整体结论；把这套东西做成产品级特性是 ClickStack 团队在考虑的事。

## 导读

上一篇 ClickHouse 博客用 Nginx access log 做出了 178 倍压缩，但那是因为 Nginx 日志格式规整、字段可预知。这篇文章要回答的是：换成格式毫无规律的自定义应用日志，同一套「结构化 + 列式存储」的思路还能不能奏效。答案是能，但需要引入日志聚类——先用 Drain3 从海量文本里挖出模板，再用物化视图把模板中的可变部分抽成列，并且必须按服务分表才能拿到最好的排序键。读完能拿到的是完整的可复现流程：UDF 怎么注册、物化视图怎么写、`ALIAS` 怎么还原原文，以及 19 倍 → 22 倍 → 45 倍这三个数字分别对应哪种设计取舍。

在[最近一篇博客](https://clickhouse.com/blog/log-compression-170x)里，我们在一个 Nginx access log 样本数据集上做到了 **170 倍以上**的日志压缩。做法是把原始日志变成结构化数据，从而高效地存进列式数据库。每一列都做过优化和排序，以拿到尽可能好的压缩率。

那件事相对简单，因为 Nginx 日志是良定义的。每一行都遵循一致的模式，很容易把关键字段抽出来、映射到结构化格式。

> 这篇博客探索一种在 ClickHouse 中自动做日志聚类以提升压缩率的方法。它在技术上是可行的，但要把它做成生产级特性是另一回事——那是 ClickStack 团队在为未来产品开发考虑的问题。

## 超越结构化日志：应用日志

下一个问题是：能不能把同样的方法用到可观测性平台要接入的任何一种应用日志上？像 Nginx 这类第三方系统的日志格式是可预期的，而自定义应用日志很少保持一致。它们形态各异，往往没有预定义结构。

挑战在于：在海量非结构化日志中自动识别模式、抽取出有意义的信息，并高效地以列式格式存储。有意思的是，日志聚类正是大规模识别这类模式的强手段。

本文将探索如何用日志聚类把非结构化日志变成适合列式存储的结构化数据，以及如何把这一过程自动化以用于生产。

## 什么是日志聚类？

日志聚类是一种基于结构与内容自动把相似日志行归组的技术。目标是在不依赖预定义解析规则的前提下，在海量非结构化日志中找到反复出现的模式。

看一个具体例子。下面是来自一个自定义应用的几行日志：

```
AddItemAsync called with userId=ea894cf4-a9b8-11f0-956c-4a218c6deb45, productId=0PUK6V6EV0, quantity=4
GetCartAsync called with userId=7f3e16e6-a9f9-11f0-956c-4a218c6deb45
AddItemAsync called with userId=a79c1e20-a9a0-11f0-956c-4a218c6deb45, productId=LS4PSXUNUM, quantity=3
GetCartAsync called with userId=9a89945c-a9f9-11f0-8bd1-ee6fbde68079
```

看这些行，可以看出两类明显不同的日志，各遵循一种特定模式。

第一种模式：`AddItemAsync called with userId={*}, productId={*}, quantity={*}`

第二种模式：`GetCartAsync called with userId={*}`

每种模式定义了一个聚类，而其中的可变部分（`{*}` 里的内容）就是可以抽成独立列、做结构化存储的动态字段。这个技术听起来对我们的实验很有前景，我们来看看如何大规模实现它并自动化。

> 日志聚类除了压缩之外还有若干好处。它能帮助尽早发现异常模式，并通过把相似事件归组来加快排障。不过本文只聚焦它如何通过把重复日志变成结构化数据来提升压缩率。

ClickStack 已经在用[事件模式识别](https://clickhouse.com/docs/use-cases/observability/clickstack/event_patterns)来辅助根因分析。它会自动把相似日志归组，并追踪这些聚类随时间如何变化，从而更容易发现反复出现的问题、看清异常在何时何地发生。这可以加快日志分析。

下面是 HyperDX 中事件模式识别的截图。

![HyperDX 中的事件模式识别](https://clickhouse.com/uploads/blog_cluster_1_ea691124e3.png)

**今天就试试 ClickStack**：上手这个号称世界上最快的可扩展开源可观测性栈，只需要一条命令。[从这里开始](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started?loc=blog-o11y-global-cta&utm_source=clickhouse&utm_medium=web&utm_campaign=blog)

## 用 Drain3 挖掘模式

视用例而定，实现日志聚类可能涉及构建一整套日志接入管线，执行语义与语法比较、情感分析和模式抽取。在我们的场景里，我们只关心识别模式，以便高效地把日志结构化后存储。[Drain3](https://github.com/logpai/Drain3) 这个 Python 包正是为这个任务而生的。Drain3 是一个流式日志模板挖掘器，能规模化地从日志消息流中抽取模板。ClickStack 实现事件模式识别用的正是这个包。

你可以在本机测试 Drain3，看看它从一组日志中抽取模板有多快。

先下载一份日志样本。这些日志行是用 OpenTelemetry demo 产生的。

```
wget https://datasets-documentation.s3.eu-west-3.amazonaws.com/otel_demo/logs_recommendation.sample
```

然后写一个简单的 Python 脚本，用 Drain3 从 stdin 挖掘日志。

```
#!/usr/bin/env python3
import sys
from collections import defaultdict
from drain3 import TemplateMiner
from drain3.template_miner_config import TemplateMinerConfig

def main():
    lines = [ln.strip() for ln in sys.stdin if ln.strip()]
    cfg = TemplateMinerConfig(); cfg.config_file = None
    miner = TemplateMiner(None, cfg)

    counts, templates, total = defaultdict(int), {}, 0
    for raw in lines:
        r = miner.add_log_message(raw)
        cid = r["cluster_id"]; total += 1
        counts[cid] += 1
        templates[cid] = r["template_mined"]

    items = [ (cnt, templates[cid]) for cid, cnt in counts.items() ]
    items.sort(key=lambda x: (-x[0], x[1]))

    for cnt, tmpl in items:
        cov = (cnt / total * 100.0) if total else 0.0
        print(f"{cov:.2f}\t{tmpl}")

if __name__ == "__main__":
    main()
```

现在用日志样本跑一下这个 Python 脚本。

```
$ cat logs_recommendation.sample | python3 drain3_min.py
50.01	2025-09-15 <*> INFO [main] [recommendation_server.py:47] <*> <*> resource.service.name=recommendation trace_sampled=True] - Receive ListRecommendations for product <*> <*> <*> <*> <*>
49.99	Receive ListRecommendations for product <*> <*> <*> <*> <*>
```

输出显示有两个日志模板，以及各自覆盖的日志百分比。很好，本地已经跑通了，接下来把它放到 ClickHouse 上实现。

## 在 ClickHouse 中挖掘日志

本地跑 Drain3 对测试有用，但理想情况下我们想直接在 ClickHouse 里做模式识别——日志本来就在那儿。

ClickHouse 支持通过[用户定义函数](https://clickhouse.com/docs/sql-reference/functions/udf)（UDF）运行自定义代码，包括 Python 代码。

> 下面的例子使用本地 ClickHouse Server，但同样的方法在 [ClickHouse Cloud](https://clickhouse.com/docs/sql-reference/functions/udf#user-defined-functions-in-clickhouse-cloud) 上也适用。

### 部署 UDF 函数

要在本地部署一个 UDF，需在 XML 文件里定义它（例如 `/etc/clickhouse-server/drain3_miner_function.xml`）。下面的例子演示如何注册一个基于 Python、使用 Drain3 的日志模板挖掘器。该函数接收一个字符串数组（原始日志）作为输入，返回抽取出的模板数组。

```
<functions>
  <function>
    <type>executable_pool</type>
    <name>drain3_miner</name>
    <return_type>Array(String)</return_type>
    <return_name>result</return_name>
    <argument>
      <type>Array(String)</type>
      <name>values</name>
    </argument>
    <format>JSONEachRow</format>
    <command>drain3_miner.py</command>
    <execute_direct>1</execute_direct>
    <pool_size>1</pool_size>
    <max_command_execution_time>100</max_command_execution_time>
    <command_read_timeout>100000</command_read_timeout>
    <send_chunk_header>false</send_chunk_header>
  </function>
</functions>
```

接着，把 Python 脚本复制到 `/var/lib/clickhouse/user_scripts/drain3_miner.py`。这个脚本比前面那个例子更完整，太长不便在此列出。你可以在[这个链接](https://raw.githubusercontent.com/ClickHouse/examples/refs/heads/main/blog-examples/log_clustering/drain3_miner.py)找到完整源码。

确保 ClickHouse 服务器上安装了 Drain3 Python 包。它必须系统级安装，才能被所有用户使用。在 ClickHouse Cloud 中，你只需提供一个列出所需依赖的 `requirements.txt` 文件。

```
# Install drain3 for all users
sudo pip install drain3

# Verify the clickhouse user has access to it
sudo -u clickhouse python3 -c "import drain3"
```

### 接入原始日志

为了演示这个例子，我们先接入样本日志。我们准备了一个样本数据集，把 Nginx access log 与 [OpenTelemetry demo](https://opentelemetry.io/docs/demo/) 中多个服务的日志合在一起。下面是把这些日志接入一张简单表的 SQL 语句。

```sql
-- Create table
CREATE TABLE raw_logs
(
    `Body` String,
    `ServiceName` String
)
ORDER BY tuple();

-- Insert nginx access logs
INSERT INTO raw_logs SELECT line As Body, 'nginx' as ServiceName FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/http_logs/nginx-66.log.gz', 'LineAsString')

-- Insert recommendation service logs
INSERT INTO raw_logs SELECT line As Body, 'recommendation' as ServiceName FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/otel_demo/logs_recommendation.log.gz', 'LineAsString')

-- Insert cart service logs
INSERT INTO raw_logs SELECT line As Body, 'cart' as ServiceName FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/otel_demo/logs_cart.log.gz', 'LineAsString')
```

### 挖掘日志模板

现在 UDF 已就绪，来自不同服务的原始日志都已进入同一张表，我们可以开始实验了。下图展示了这条管线的高层概览。

![日志聚类管线高层概览](https://clickhouse.com/uploads/blog_cluster_2_23e0ab748d.jpg)

下面看看如何执行。以下 SQL 语句为 recommendation 服务抽取日志模板。

```sql
WITH drain3_miner(groupArray(Body)) AS results
SELECT
    JSONExtractString(arrayJoin(results), 'template') AS template,
    JSONExtractUInt(arrayJoin(results), 'count') AS count,
    JSONExtractFloat(arrayJoin(results), 'coverage') AS coverage
FROM
(
    SELECT Body
    FROM raw_logs
    WHERE (ServiceName = 'recommendation') AND (randCanonical() < 0.1)
    LIMIT 10000
)
FORMAT VERTICAL
```

```
Row 1:
──────
template: <*> <*> INFO [main] [recommendation_server.py:47] <*> <*> resource.service.name=recommendation trace_sampled=True] - Receive ListRecommendations for product <*> <*> <*> <*> <*>
count:    5068
coverage: 50.68

Row 2:
──────
template: Receive ListRecommendations for product <*> <*> <*> <*> <*>
count:    4931
coverage: 49.31

Row 3:
──────
template: 2025-09-27 02:00:00,319 WARNING [opentelemetry.exporter.otlp.proto.grpc.exporter] [exporter.py:328] [trace_id=0 span_id=0 resource.service.name=recommendation trace_sampled=False] - Transient error StatusCode.UNAVAILABLE encountered while exporting logs to my-hyperdx-hdx-oss-v2-otel-collector:4317, retrying in 1s.
count:    1
coverage: 0.01
```

可以看到，两个日志模板覆盖了 recommendation 服务日志数据集的 99.99%。我们就用这两个模板。那些没被模板覆盖的长尾日志可以原样保留。

## 即时结构化日志

现在我们知道如何从已存的日志里识别模板了，就可以用这些模板自动把进来的原始日志变成结构化数据，从而更高效地存储。

下面是我们在规模化场景下实现这一点的接入管线高层概览。

![接入管线高层概览](https://clickhouse.com/uploads/blog_cluster_3_c1aef7b179.jpg)

{{< figure src="/images/posts/clickhouse/blog-0556-improve-compression-log-clustering/01-flow.svg" caption="日志聚类接入管线：原始日志先经 Drain3 UDF 挖出模板，再由物化视图按模板抽取字段写入结构化表，Body 列用 ALIAS 在查询时还原。" >}}

### 应用日志模板

我们定义一个[物化视图](https://clickhouse.com/docs/materialized-views)，每当有新日志写入原始表时它自动运行。这个 MV 用前面识别出的日志模板，从每条日志中抽取值分组，存进独立字段。在这个例子里，所有结构化日志都写入同一张表，抽取出的值放在 [Map(K,V)](https://clickhouse.com/docs/sql-reference/data-types/map) 里。

在创建视图之前，先建目标表 `logs_structured`。

```sql
CREATE TABLE logs_structured
(
    `ServiceName` LowCardinality(String),
    `TemplateNumber` UInt8,
    `Extracted` Map(LowCardinality(String), String)
) ORDER BY (ServiceName, TemplateNumber)
```

现在可以创建视图了。下面是一个只支持单个服务的最小版本；覆盖全部服务的 SQL 语句请看[这个链接](https://raw.githubusercontent.com/ClickHouse/examples/refs/heads/main/blog-examples/log_clustering/mv.sql)。

```sql
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_logs_structured_min
TO logs_structured
AS
SELECT
    ServiceName,
    /* which template matched */
   multiIf(m1, 1, m2, 2, 0) AS TemplateNumber,
    /* extracted fields as Map(LowCardinality(String), String) */
    CAST(
    multiIf(
      m1,
      map(
        'date',           g1_1,
        'time',           g1_2,
        'service_name',   g1_3,
        'trace_sampled',  g1_4,
        'prod_1',         g1_5,
        'prod_2',         g1_6,
        'prod_3',         g1_7,
        'prod_4',         g1_8,
        'prod_5',         g1_9
      ),
      m2,
      map(
        'prod_1', g2_1,
        'prod_2', g2_2,
        'prod_3', g2_3,
        'prod_4', g2_4,
        'prod_5', g2_5
      ),
      map()                   -- else: empty map
    ),
    'Map(LowCardinality(String), String)'
  ) AS Extracted
FROM
(
    /* compute once per row */
    WITH
        '^([^\\s]+) ([^\\s]+) INFO \[main\] \[recommendation_server.py:47\] \[trace_id=([^\\s]+) span_id=([^\\s]+) resource\.service\.name=recommendation trace_sampled=True\] - Receive ListRecommendations for product ids:\[([^\\s]+) ([^\\s]+) ([^\\s]+) ([^\\s]+) ([^\\s]+)\]$' AS pattern1,
        '^Receive ListRecommendations for product ([^\\s]+) ([^\\s]+) ([^\\s]+) ([^\\s]+) ([^\\s]+)$' AS pattern2

    SELECT
        *,
        match(Body, pattern1) AS m1,
        match(Body, pattern2) AS m2,

        extractAllGroups(Body, pattern1) AS g1,
        extractAllGroups(Body, pattern2) AS g2,

        /* pick first (and only) match’s capture groups */
        arrayElement(arrayElement(g1, 1), 1) AS g1_1,
        arrayElement(arrayElement(g1, 1), 2) AS g1_2,
        arrayElement(arrayElement(g1, 1), 3) AS g1_3,
        arrayElement(arrayElement(g1, 1), 4) AS g1_4,
        arrayElement(arrayElement(g1, 1), 5) AS g1_5,
        arrayElement(arrayElement(g1, 1), 6) AS g1_6,
        arrayElement(arrayElement(g1, 1), 7) AS g1_7,
        arrayElement(arrayElement(g1, 1), 7) AS g1_8,
        arrayElement(arrayElement(g1, 1), 7) AS g1_9,

        arrayElement(arrayElement(g2, 1), 1) AS g2_1,
        arrayElement(arrayElement(g2, 1), 2) AS g2_2,
        arrayElement(arrayElement(g2, 1), 3) AS g2_3,
        arrayElement(arrayElement(g2, 1), 4) AS g2_4,
        arrayElement(arrayElement(g2, 1), 5) AS g2_5

    FROM raw_logs where ServiceName='recommendation'
) WHERE m1 OR m2;
```

> 在完整版本里，这种做法可能扩展性不佳，因为每个模式都要对全部日志求值一次，即使根本不可能匹配。稍后我们会看一个能缓解这一点的优化方案。

我们重新把数据写入 `raw_logs` 表，以触发物化视图。

```sql
CREATE TABLE raw_logs_tmp as raw_logs
EXCHANGE TABLES raw_logs AND raw_logs_tmp
INSERT INTO raw_logs SELECT * FROM raw_logs_tmp
```

用完整的物化视图跑完之后，我们可以在 `logs_structured` 表里看到结果。对每个服务，我们都解析掉了大部分日志。`TemplateNumber=0` 的日志是没能解析的，它们可以被单独处理。

```sql
SELECT
    ServiceName,
    TemplateNumber,
    count()
FROM logs_structured
GROUP BY
    ServiceName,
    TemplateNumber
ORDER BY
    ServiceName ASC,
    TemplateNumber ASC
```

```
┌─ServiceName────┬─TemplateNumber─┬──count()─┐
│ cart           │              0 │    66162 │
│ cart           │              3 │ 76793139 │
│ cart           │              4 │ 61116119 │
│ cart           │              5 │ 41877952 │
│ cart           │              6 │  1738375 │
│ nginx          │              0 │       16 │
│ nginx          │              7 │ 66747274 │
│ recommendation │              0 │     5794 │
│ recommendation │              1 │ 10537999 │
│ recommendation │              2 │ 10565640 │   └────────────────┴────────────────┴──────────┘
```

### 在查询时还原原始日志

我们已经用自动化方式从日志中抽取了有意义的值，但在这个过程中丢失了原始消息。这不太妙。幸运的是，ClickHouse 支持一个叫 [ALIAS](https://clickhouse.com/docs/sql-reference/statements/create/table#alias) 的特性，在这里非常有用。

alias 列定义的表达式只在被查询时求值。它不在磁盘上存任何数据，值在查询时才计算。

下面看看如何利用这个特性，用我们解析时所用的同一批日志模板，在查询时还原原始日志消息。

我们可以把 Alias 列加到现有的 `logs_structured` 表上。

```sql
ALTER TABLE logs_structured
ADD COLUMN  Body String ALIAS multiIf(
        TemplateNumber=1,
        format('{0} {1} INFO [main] [recommendation_server.py:47] resource.service.name={2} trace_sampled={3}] - Receive ListRecommendations for product {4} {5} {6} {7} {8}',Extracted['date'],Extracted['time'],Extracted['service_name'],Extracted['trace_sampled'],Extracted['prod_1'],Extracted['prod_2'],Extracted['prod_3'],Extracted['prod_4'],Extracted['prod_5']),
        TemplateNumber=2,
        format('Receive ListRecommendations for product {0} {1} {2} {3} {4}',Extracted['prod_1'],Extracted['prod_2'],Extracted['prod_3'],Extracted['prod_4'],Extracted['prod_5']),
        TemplateNumber=3,
        format('GetCartAsync called with userId={0}',Extracted['user_id']),
        TemplateNumber=4,
        'info: cart.cartstore.ValkeyCartStore[0]',
        TemplateNumber=5,
        format('AddItemAsync called with userId={0}, productId={1}, quantity={2}', Extracted['user_id'], Extracted['product_id'], Extracted['quantity']),
        TemplateNumber=6,
        format('EmptyCartAsync called with userId={0}',Extracted['user_id']),
        TemplateNumber=7,
        format('{0} - {1} [{2}] "{3} {4} {5}" {6} {7} "{8}" "{9}"', Extracted['remote_addr'], Extracted['remote_user'], Extracted['time_local'], Extracted['request_type'], Extracted['request_path'], Extracted['request_protocol'], Extracted['status'], Extracted['size'], Extracted['referer'], Extracted['user_agent']),
        '')
```

现在我们可以像最初那样查询日志，得到相似的结果。

```sql
SELECT Body
FROM logs_structured
WHERE ServiceName = 'nginx'
LIMIT 1
FORMAT vertical
```

```
Row 1:
──────
Body: 66.249.66.92 - - [2019-02-10 03:10:02] "GET /static/images/amp/third-party/footer-mobile.png HTTP/1.1" 200 62894 "-" "Googlebot-Image/1.0"
```

再把这个结果和原始日志对比一下。

```sql
SELECT Body
FROM raw_logs
WHERE Body = '66.249.66.92 - - [2019-02-10 03:10:02] "GET /static/images/amp/third-party/footer-mobile.png HTTP/1.1" 200 62894 "-" "Googlebot-Image/1.0"'
LIMIT 1
FORMAT vertical
```

```
Row 1:
──────
Body: 66.249.66.92 - - [2019-02-10 03:10:02] "GET /static/images/amp/third-party/footer-mobile.png HTTP/1.1" 200 62894 "-" "Googlebot-Image/1.0"
```

## 压缩结果

端到端流程已经跑完了：原始日志变成了结构化数据，而且我们还能透明地还原原始日志。现在的问题是，对压缩率的影响如何？

我们看看 `logs_structured` 和 `raw_logs` 这两张表，理解一下这项工作带来的效果。

> 本例中只有极小一部分日志（约 0.03%）没能解析，可以认为对压缩结果没有实质影响。

```sql
SELECT
    `table`,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size
FROM system.parts
WHERE ((`table` = 'raw_logs') OR (`table` = 'logs_structured')) AND active
GROUP BY `table`
FORMAT VERTICAL
```

```
Row 1:
──────
table:             raw_logs
compressed_size:   2.00 GiB
uncompressed_size: 37.67 GiB

Row 2:
──────
table:             logs_structured
compressed_size:   1.71 GiB
uncompressed_size: 29.95 GiB
```

嗯，有点让人失望：虽然我们成功把数据存成了列式格式，但压缩率的提升很有限。来算一下数字。

```
Uncompressed original size: 37.67 GiB
Compressed size on raw logs: 2.00 GiB - (18x compression ratio)
Compressed size on structured logs: 1.71 GiB - (22x compression ratio)
```

我们拿到了 3 倍的压缩收益提升，不算理想，但也不完全意外。正如[上一篇博客](https://clickhouse.com/blog/log-compression-170x#conclusion)所示，最大的压缩收益来自为日志字段选对数据类型，以及对数据做高效排序。

### 每个服务一张表

我们把实验再往前推一步，把之前学到的东西应用上来。要做到这一点，需要把解析后的日志按服务存进不同的表，这样才能按服务定制数据类型和排序键。

流程和把所有结构化日志存进一张表类似，只是拆成了每个服务一张表、一个物化视图。这种做法还有助于可扩展性：每个服务的日志只针对它自己的那组模式求值，而不是把每个模式都套到每一行日志上。

![按服务拆分表后的管线](https://clickhouse.com/uploads/blog_cluster_4_61924d2f3b.jpg)

我们来看看 cart 服务的表和物化视图。

```sql
-- Create table for cart service logs
CREATE TABLE logs_service_cart
(
    TemplateNumber UInt8,
    `user_id` Nullable(UUID),
    `product_id` String,
    `quantity` String,
    Body ALIAS multiIf(
        TemplateNumber=1, format('GetCartAsync called with userId={0}',user_id),
        TemplateNumber=2, 'info: cart.cartstore.ValkeyCartStore[0]',
        TemplateNumber=3, format('AddItemAsync called with userId={0}, productId={1}, quantity={2}', user_id, product_id, quantity),
        TemplateNumber=4, format('EmptyCartAsync called with userId={0}',user_id),
        '')
)
ORDER BY (TemplateNumber, product_id, quantity)


-- Create materialized view for cart service logs
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_logs_cart
TO logs_service_cart
AS
SELECT
   multiIf(m1, 1, m2, 2, m3, 3, 0) AS TemplateNumber,
   multiIf(m1, g1_1, m2, Null, m3, g3_1, m4, g4_1, Null) AS user_id,
   multiIf(m1, '', m2, '', m3, g3_2, '') AS product_id,
   multiIf(m1, '', m2, '', m3, g3_3, '') AS quantity

FROM
(
    WITH
        '^[\\s]*GetCartAsync called with userId=([^\\s]*)$' AS pattern1,
        '^info\: cart.cartstore.ValkeyCartStore\[0\]$' AS pattern2,
        '^[\\s]*AddItemAsync called with userId=([^\\s]+), productId=([^\\s]+), quantity=([^\\s]+)$' AS pattern3,
        '^[\\s]*EmptyCartAsync called with userId=([^\\s]*)$' AS pattern4
    SELECT
        *,
        match(Body, pattern1) AS m1,
        match(Body, pattern2) AS m2,
        match(Body, pattern3) AS m3,
        match(Body, pattern4) AS m4,
        extractAllGroups(Body, pattern1) AS g1,
        extractAllGroups(Body, pattern2) AS g2,
        extractAllGroups(Body, pattern3) AS g3,
        extractAllGroups(Body, pattern4) AS g4,

        arrayElement(arrayElement(g1, 1), 1) AS g1_1,
        arrayElement(arrayElement(g3, 1), 1) AS g3_1,
        arrayElement(arrayElement(g3, 1), 2) AS g3_2,
        arrayElement(arrayElement(g3, 1), 3) AS g3_3,
        arrayElement(arrayElement(g4, 1), 1) AS g4_1
    FROM raw_logs where ServiceName='cart'
);
```

现在我们可以为这张表里存的日志类型定制数据类型和排序键了。对有多个日志模板的服务，排序键的第一列总是模板编号。这把相似日志归到一起，从而提升压缩效率。

你可以在[这个链接](https://raw.githubusercontent.com/ClickHouse/examples/refs/heads/main/blog-examples/log_clustering/one_table_service.sql)找到按服务建表并配套物化视图的完整说明。

等所有结构化日志都写进各自的表之后，我们再查一次压缩率。

```sql
WITH (
        SELECT sum(data_uncompressed_bytes)
        FROM system.parts
        WHERE (`table` = 'raw_logs') AND active
    ) AS raw_uncompressed
SELECT
    label AS `table`,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_bytes,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_bytes,
    sum(rows) AS nb_of_rows,
    toUInt32(round(raw_uncompressed / sum(data_compressed_bytes))) AS compression_from_raw
FROM
(
    SELECT
        if(match(`table`, '^logs_service_'), 'logs_service_*', `table`) AS label,
        data_uncompressed_bytes,
        data_compressed_bytes,
        rows
    FROM system.parts
    WHERE active AND ((`table` IN ('raw_logs', 'logs_structured')) OR match(`table`, '^logs_service_'))
)
GROUP BY label
ORDER BY label ASC
```

```
    ┌─table───────────┬─uncompressed─┬─compressed─┬─nb_of_rows─┬─compression_from_raw─┐
│ logs_service_*  │ 16.58 GiB    │ 865.16 MiB │  269448454 │                   45 │
│ logs_structured │ 29.95 GiB    │ 1.71 GiB   │  269448470 │                   22 │
│ raw_logs        │ 37.71 GiB    │ 2.01 GiB   │  269448470 │                   19 │   └─────────────────┴──────────────┴────────────┴────────────┴──────────────────────┘
```

压缩比好多了。在这个例子里我们能拿到最高 45 倍。

最后，ClickHouse 允许你用 [merge](https://clickhouse.com/docs/sql-reference/table-functions/merge) 函数透明地查询这些表。

![用 merge 函数统一查询](https://clickhouse.com/uploads/blog_cluster_6_33a2d94ce1.jpg)

下面是查询数据的 SQL 语句。每张表都有自己的 Body 列，因此我们能轻松取回任意服务的原始日志。

```sql
SELECT Body
FROM merge(currentDatabase(), '^logs_service_')
ORDER BY rand() ASC
LIMIT 10
FORMAT TSV
```

```
info: cart.cartstore.ValkeyCartStore[0]
AddItemAsync called with userId={userId}, productId={productId}, quantity={quantity}
AddItemAsync called with userId=6dd06afe-a9da-11f0-8754-96b7632aa52f, productId=L9ECAV7KIM, quantity=4
info: cart.cartstore.ValkeyCartStore[0]
GetCartAsync called with userId=c6a2e0fc-a9e5-11f0-a910-e6976c512022
info: cart.cartstore.ValkeyCartStore[0]
GetCartAsync called with userId=0745841e-a970-11f0-ae33-92666e0294bc
info: cart.cartstore.ValkeyCartStore[0]
84.47.202.242 - - [2019-02-21 05:01:17] "GET /image/32964?name=bl1189-13.jpg&wh=300x300 HTTP/1.1" 200 8914 "https://www.zanbil.ir/product/32964/63521/%D9%85%D8%AE%D9%84%D9%88%D8%B7-%DA%A9%D9%86-%D9%85%DB%8C%D8%AF%DB%8C%D8%A7-%D9%85%D8%AF%D9%84-BL1189" "Mozilla/5.0 (Windows NT 6.1; WOW64; rv:64.0) Gecko/20100101 Firefox/64.0"
GetCartAsync called with userId={userId}
```

> 💡 **译注**：为什么「按服务拆表」能多出 2 倍压缩率？关键在于排序键。压缩器（LZ4/ZSTD）对「相邻且相似」的数据最有效，而把 cart、nginx、recommendation 三种日志混在同一张表里时，任何排序键都无法让同一模板的行连续排列。拆表后，`ORDER BY (TemplateNumber, ...)` 让同一模板的日志在物理上紧挨着，模板里的常量部分变成重复度极高的前缀，ZSTD 的字典和匹配窗口就能高效吃掉它们；同时 `Nullable(UUID)`、`LowCardinality` 这类按字段定制类型也才有地方落地。**压缩率的瓶颈从来不是引擎，而是物理行序。**

## 结论

用日志聚类把原始日志自动变成结构化数据，确实能提升压缩率，尽管它比不上[上一篇](https://clickhouse.com/blog/log-compression-170x)里对 Nginx 日志达到的 178 倍。在应用日志上做到同样效果更难，因为它们的结构一致性差得多。

不过，在不损失精度的前提下做到接近 50 倍压缩，同时通过把关键字段抽成列获得更强的查询灵活性，依然是个有意思的结果。它说明结构化日志能在保持数据完整的同时显著加快查询。

Drain3 是自动识别日志模板的有效工具。用 UDF 直接在 ClickHouse 里跑它，能让我们构建一条从日志接入到结构化存储的全自动管线。

话虽如此，这个过程目前还不简单。我们没有处理未解析日志的长尾，这部分可以单独处理，比如存进一张专门的表，既保留可见性又不影响结构化数据集。

这项工作更像是探索性的，但它为规模化的自动化日志聚类以提升压缩率打下了坚实基础。它有可能成为 [ClickStack](https://clickhouse.com/use-cases/observability) 未来某个组件的基础。

## 总结

- **45 倍 vs 178 倍的差距有明确原因**：Nginx 日志字段可预知，能直接给每列定最省的类型；应用日志的模板一致率只有 99.99% 这一层「行级」，字段级的类型定制空间小得多。
- **三个数字对应三种设计**：`raw_logs` 19 倍、单表结构化 22 倍、按服务拆表 45 倍。真正值钱的一跳是从「一张表」到「每服务一张表」——它同时带来更好的排序键与更少的无效模式匹配。
- **`ALIAS` 是这套方案能落地的前提**：结构化最怕「丢了原文就查不了原文」。ALIAS 列不占磁盘、查询时才用 `format()` 拼回去，让新旧查询方式共存。
- **UDF 把 Python 生态搬进了 ClickHouse**：`executable_pool` 类型 + `drain3_miner.py` + `sudo pip install drain3`，本地和 Cloud 路径都通；Cloud 上只需一个 `requirements.txt`。
- **别忘长尾**：约 0.03% 未匹配的日志应该单独存表，否则既污染结构化数据集，又会让 `TemplateNumber=0` 变成没人看的垃圾场。
- **这是原型不是产品**：作者明确说每个模式都全量求值是扩展性瓶颈，把每服务独立模式集、以及自动发现新模板，才是走向生产要解决的下一步。
