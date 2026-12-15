# ClickHouse 26.8 发布：后台查询、流水线 SQL 与中日文分词器

> 原文标题：ClickHouse release 26.8
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-08
> 发布日期：2026-09-11
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.8 包含 **98** 个新功能、**128** 项性能优化、**556** 个 bug 修复，并且是一个**长期支持（LTS）**版本。
- `run_query_in_background = 1` 让查询立即返回并在后台跑到完成，客户端断连也不再中断导入/导出；用 `system.processes` 跟踪进度、`system.query_log` 核对最终耗时。
- `CREATE MATERIALIZED VIEW ... POPULATE` 的竞态被修掉（`materialized_views_populate_atomically`）：填充期间并发写入的行**恰好投递一次**，示例中 `dst` 从丢失 50 行变为 100050 行全对。
- 分词器大扩容：新增 `japanese`（依赖 MeCab + 外部词典）、`chinese`（内置 cppjieba 词典 + HMM，支持 `coarse_grained`/`fine_grained`）、`icu(locale)` 与 `splitByRegexp`，解决中日泰等无空格语言与 `C++`/`C#` 的分词退化。
- 数据湖侧补齐写能力：`S3 Tables` 与 `Snowflake Horizon` 可通过 `DataLakeCatalog` 读写 Iceberg；新增 `Puffin` 文件格式读取删除向量、Iceberg manifest 预取。
- Parquet 原生读取加入惰性物化（S3 读取从约 6.6–6.7 GB 降到 1.5 GB）与字典过滤（数据页从 226 降到 12）；`GROUP BY` 与 JOIN 有一批性能优化；其他还包括 PostgreSQL 风格正则运算符 `~`/`~*`/`!~`/`!~*`、数组下标传数组、`parseQueryToJSON`/`formatQueryFromJSON` 与 `clickhouse_json` 方言、`CREATE USER ... VALID FOR`、`system.user_query_log`、`URL` 数据库引擎、`bigquery` 表函数。

## 导读

26.8 是 LTS 版本，特性密度明显高于常规月份，主线可以归成三束。第一束是「把长任务和结构化输入从客户端手里拿走」：后台查询让 ETL 不再依赖客户端长连接，`clickhouse_json` 方言让程序可以发 AST 而不是拼 SQL 字符串，`system.user_query_log` 则让普通用户能看到自己的查询历史。第二束是文本检索的国际化——`japanese`、`chinese`、`icu` 三个分词器把此前只能按字符切的日文、中文、泰文变成真正的词级索引，`splitByRegexp` 则修好了 `C++`/`C#` 这类被默认分词器切碎的术语。第三束是数据湖：S3 Tables 与 Snowflake Horizon 从只读变成可读写，配合 Puffin 格式与 manifest 预取，把 Iceberg 的元数据开销压下来。读这篇时建议按「自己会不会用到」分档，LTS 意味着这些行为会稳定存在较长时间。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 26.8 版本包含 98 个新功能 🍇、128 项性能优化 🌠、556 个 bug 修复 🐝，并且是一个长期支持版本。

本次发布带来了后台查询、流水线 SQL、新的文本分词器、扩展的数据湖集成，以及 Parquet、`GROUP BY` 和 join 的性能改进。

## 新贡献者 {#new-contributors}

特别欢迎 26.8 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Aashish Kohli, AbdullahKaya, Alex Budkar, Alex Kalmakov, Alexey Elkin, Amog Iska, Amogh-Bharadwaj, Andrey Tsarevskiy, Andy Bradshaw, Avinash Kamath, Bartok, Bartok9, Chris Lu, Christian Bianchi, ClickGap, Daniel Q. Kim, David Dallakyan, Dean Chen, Dergousov Maksim, Diego Gomes Tomé, Dmitrii Tunikov, Eduardo Gómez, Emil Sadek, George MacRorie, Hamid, Hank Cui, Haowen Feng (from Dev Box), Ilia Demianenko, Ivan Shelestov, James Sanders, Jose Muñoz, KD2YCU, Kirill Shcherbatov, Kirill Shokhin, Konstantin Plis, Kseniia, Nikolai Ovchinnikov, Nishant, Nishant Agarwal, Nuno Adrego, Perfloop Agent, Rahul Malik, RamiDarwiche, Raymond Lee, Ria Khatoniar, Ria-K912, Rohith Pariki, RohithPariki, Schum, Sean Reid, Sergey Chernov, Shawn Chen, Stanislav, Steve Lerner, Tod Trevillian, UberDever, Utkal Singh, Valery Petrov, VighneshPath, Vladimir Chemeris, William Hatcher, Yecine Megdiche, Yiyang Shao, ZachEddy, Zeynel Koca, a.akhondi, addshore, amirreza1307, avinash, deusgaudio, francisconeves-clickhouse, gelsonbagetti, gudauu, kalyanamdewri, locadex-agent\[bot\], pavol kutaj, quantrail-admin, vahid, vahid sohrabloo, yisamlee, yiyang-shao, zainulabidin302, Éco*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=5A9gRYE0v2M)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.8)。

## 在后台运行查询 {#run_a_query_in_the_background}

### 由 Miсhael Stetsyuk 贡献

现在可以在后台运行查询了。查询会立即返回，然后一直跑到完成，不管你的连接发生了什么。

这个特性适用于那些往 ClickHouse 导入数据或从中导出数据的长时间查询，让它们在客户端断开后仍能继续。

我们准备了一台 ClickHouse 服务器，导入 [UK 房产价格数据集](https://clickhouse.com/docs/get-started/sample-datasets/uk-price-paid)，然后用下面的查询复制了几次：

```sql
ALTER TABLE uk_price_paid
ATTACH PARTITION ID 'all'
FROM uk_price_paid;
```

这样我们得到略多于 2.4 亿行：

```sql
SELECT count() FROM uk_price_paid;
```

```shell
┌───count()─┐
│ 243619704 │
└───────────┘
```

接下来，我们可以运行下面的查询，把 `uk_price_paid` 表里的数据写到本机 HTTP 服务器上的一个文件里。

```sql
INSERT INTO FUNCTION url('http://localhost:8080/uploads/london-sales.parquet', 'Parquet')
SELECT * FROM uk_price_paid
SETTINGS run_query_in_background = 1;
```

```shell
Query id: 59eabb9f-33f4-412b-b2f3-b090fe7b4bbf

Ok.

0 rows in set. Elapsed: 0.001 sec.
```

我们可以查询 `system.processes` 来检查后台查询的进度：

```sql
SELECT query_id, query,
      round(elapsed, 2) AS elapsed_seconds,
      read_rows, written_rows
FROM system.processes
WHERE query NOT ILIKE '%system.processes%'
ORDER BY elapsed DESC;
```

```shell
Row 1:
──────
query_id:        59eabb9f-33f4-412b-b2f3-b090fe7b4bbf
query:           INSERT INTO FUNCTION url('http://localhost:8080/uploads/uk.parquet', 'Parquet')
SELECT * FROM uk_price_paid
SETTINGS run_query_in_background = 1;
elapsed_seconds: 8.52
read_rows:       179243204 -- 179.24 million
written_rows:    179243204 -- 179.24 million
```

查询完成后，我们可以查 `system.query_log` 看它跑了多久：

```sql
SELECT event_time, type, query_duration_ms,
      read_rows, result_rows
FROM system.query_log
WHERE query_id = '59eabb9f-33f4-412b-b2f3-b090fe7b4bbf'
ORDER BY event_time;
```

```shell
┌──────────event_time─┬─type────────┬─query_duration_ms─┬─read_rows─┬─result_rows─┐
│ 2026-09-03 12:32:05 │ QueryStart  │                 0 │         0 │           0 │
│ 2026-09-03 12:32:17 │ QueryFinish │             11798 │ 243619704 │   243619704 │
└─────────────────────┴─────────────┴───────────────────┴───────────┴─────────────┘
```

## PostgreSQL 风格的正则运算符 {#postgresql-style_regular-expression_operators}

### 由 Alexey Milovidov 贡献

ClickHouse 现在支持以下 PostgreSQL 风格的正则运算符：

* `~` 在字符串匹配正则表达式时返回 1，区分大小写。
* `~*` 在字符串匹配正则表达式时返回 1，不区分大小写。
* `!~` 在字符串不匹配正则表达式时返回 1，区分大小写。
* `!~*` 在字符串不匹配正则表达式时返回 1，不区分大小写。

下面的查询展示了如何用全部四个运算符来匹配 `Baker Street` 的各个部分：

```sql
SELECT
      'Baker Street' ~ 'street$' AS matchesCaseSensitively,
      'Baker Street' ~* 'street$' AS matchesCaseInsensitively,
      'Baker Street' !~ 'street$' AS doesNotMatchCaseSensitively,
      'Baker Street' !~* 'street$' AS doesNotMatchCaseInsensitively
FORMAT Vertical;
```

```shell
Row 1:
──────
matchesCaseSensitively:        0
matchesCaseInsensitively:      1
doesNotMatchCaseSensitively:   1
doesNotMatchCaseInsensitively: 0
```

> **一点免责声明：** 这些运算符附有实现者 Alexey 的免责声明：他并不喜欢它们，认为它们让 SQL 看起来太像 Bash 或 Perl。这一轮是 PostgreSQL 兼容性赢了。
> 同一项改动还意味着，通过 PostgreSQL 线协议连接 ClickHouse 时，`\d`、`\dt`、`\dv` 这类 `psql` 命令现在可以用了。不过 `\d <table>` 仍会用到一些 ClickHouse 尚不支持的 PostgreSQL 语法。

## 数组作为数组下标 {#array_as_an_array_subscript}

### 由 folly 贡献

下标运算符现在接受一个索引数组，返回所有给定位置上的元素。这使得在单个表达式里聚集、重排或采样数组元素成为可能，配合 `arraySort` 和 `topK` 类函数时很方便。

看一个简单的例子：

```sql
WITH arrayMap(x -> rand(x), range(1, 10)) AS random_values
SELECT random_values[[1, 3, 5]];
```

```shell
┌─arrayElement(ran⋯ues, [1, 3, 5])─┐
│ [344408953,1157293782,407846805] │
└──────────────────────────────────┘
```

更贴近实际的用法是从月度时间序列里取季度检查点。下面的查询为每个区构建按序排列的月度中位价数组，然后在一个表达式里选出 1 月、4 月、7 月和 10 月：

```sql
WITH monthlyPrices AS
(
    SELECT district, toStartOfMonth(date) AS month,
           round(median(price)) AS medianPrice
    FROM uk_price_paid
    WHERE town = 'LONDON'
      AND district IN ('CAMDEN', 'CITY OF WESTMINSTER', 'KENSINGTON AND CHELSEA')
      AND date >= '2024-01-01' AND date < '2025-01-01'
    GROUP BY district, month
)
SELECT district,
       arraySort(groupArray((month, medianPrice)))[[1, 4, 7, 10]] AS quarterlyPrices
FROM monthlyPrices
GROUP BY district
HAVING count() = 12
ORDER BY district;
```

```shell
Row 1:
──────
district:        CAMDEN
quarterlyPrices: [('2024-01-01',760000),('2024-04-01',731000),('2024-07-01',762500),('2024-10-01',805000)]

Row 2:
──────
district:        CITY OF WESTMINSTER
quarterlyPrices: [('2024-01-01',1215000),('2024-04-01',1037500),('2024-07-01',935000),('2024-10-01',875000)]

Row 3:
──────
district:        KENSINGTON AND CHELSEA
quarterlyPrices: [('2024-01-01',1205000),('2024-04-01',1187500),('2024-07-01',1100000),('2024-10-01',1200000)]
```

## 从查询到 JSON，再从 JSON 回到查询 {#query_to_json_to_query}

### 由 Alexey Milovidov、Nikita Fomichev 贡献

现在可以把一条查询转换成 JSON 形式的抽象语法树，也可以用 JSON 形式的抽象语法树来查询 ClickHouse。

`parseQueryToJSON` 函数返回 JSON 格式的抽象语法树。我们用最简单的 `count()` 来演示，因为输出会极其冗长：

```sql
SELECT parseQueryToJSON($sql$
SELECT count() FROM uk_price_paid
$sql$)::JSON
FORMAT Vertical;
```

```json
{
  "type": "SelectWithUnionQuery",
  "union_mode": "UNION_DEFAULT",
  "list_of_selects": {
    "type": "ExpressionList",
    "children": [
      {
        "type": "SelectQuery",
        "select": {
          "type": "ExpressionList",
          "children": [
            {"type": "Function", "name": "count",
             "arguments": {"type": "ExpressionList"}}
          ]
        },
        "tables": {
          "type": "TablesInSelectQuery",
          "children": [
            {"type": "TablesInSelectQueryElement",
             "table_expression": {
               "type": "TableExpression",
               "database_and_table_name": {
                 "type": "TableIdentifier", "name": "uk_price_paid"}}}
          ]
        }
      }
    ]
  }
}
```

这份 JSON 把查询描述成一棵带类型节点的树：标识符、字面量、函数和子句。

因为它是普通的 JSON，任何有 JSON 库的语言都可以分析、校验、改写或生成查询，而无须内嵌一个 SQL 解析器。

转换是双向的：`formatQueryFromJSON` 把树变回 SQL，所以你总能读回自己构建的内容：

```sql
SELECT formatQueryFromJSON(parseQueryToJSON($sql$
SELECT count() FROM uk_price_paid
$sql$));
```

```shell
┌─formatQueryFromJ⋯_price_paid\n'))─┐
│ SELECT count() FROM uk_price_paid │
└───────────────────────────────────┘
```

ClickHouse 26.8 还新增了实验性方言 `clickhouse_json`，让你可以直接发送 JSON AST 而不是 SQL。它由 `enable_json_ast_dialect` 设置控制，然后像其他方言一样被选中：

```sql
SET enable_json_ast_dialect = 1, dialect = 'clickhouse_json';
```

如果我们把前面为 `SELECT count() FROM uk_price_paid` 创建的 AST 粘进去，会得到：

```shell
┌───count()─┐
│ 243619704 │
└───────────┘
```

我们并不是指望你开始用 JSON 语法树来写查询！这个特性更多是给机器用的，不是给人用的。

任何生成查询的东西都可以生成 JSON 语法树而不是 SQL，这就意味着不需要字符串拼接、不再有可怕的转义 bug，而且可能最重要的是——不再有 SQL 注入面。

> 💡 **译注**：这个特性的价值不在「手写」，而在于把「拼字符串」这个最脆弱的一环去掉。传统做法里，查询生成器要靠加引号、转义、白名单来防注入，任何一处漏写就是漏洞；换成 AST 之后，值只作为带类型的字面量节点存在，结构由类型系统保证，注入面在结构上消失了。它同时让「改写查询」变得可行——把 AST 当数据遍历、替换表名或加谓词，再 `formatQueryFromJSON` 变回 SQL，比正则改 SQL 稳得多。

## CREATE USER ... VALID FOR {#create_user__valid_for}

### 由 Alexey Milovidov 贡献

在 ClickHouse 26.8 之前，已经可以用 `VALID UNTIL` 语法创建有时间限制的用户：

```sql
CREATE USER mark
IDENTIFIED WITH no_password
VALID UNTIL '2026-10-04';
```

ClickHouse 26.8 增加了 `VALID FOR INTERVAL` 语法，从当前时间开始计算截止时刻。所以要让用户从现在起两周内有效，我们这样写：

```sql
CREATE USER mark
IDENTIFIED WITH no_password
VALID FOR INTERVAL 2 WEEKS;
```

然后我们可以查这个用户有效到什么时候：

```sql
SHOW CREATE USER mark
FORMAT LineAsString;
```

这条查询的输出会全在一行上，我们手工格式化了一下以便阅读：

```shell
CREATE USER mark
IDENTIFIED WITH no_password
VALID UNTIL '2026-09-18 10:06:29'
```

修改用户时也可以用这个语法。要让用户改为从现在起一周内有效，我们这样写：

```sql
ALTER USER mark VALID FOR INTERVAL 1 WEEK;
```

```shell
CREATE USER mark
IDENTIFIED WITH no_password
VALID UNTIL '2026-09-11 10:08:34'
```

## 流水线 SQL {#pipelined_sql}

### 由 Alexey Milovidov 贡献

ClickHouse 26.8 引入了流水线 SQL，让你可以自上而下地写查询，每一步都接在前一步之后。

更多内容见博客文章 [Pipelined SQL in ClickHouse 26.8](https://clickhouse.com/blog/pipelined-sql-26.8)。

## 把 ClickHouse 当作流式 HTTP API {#clickhouse_as_a_streaming_http_api}

### 由 Alexey Milovidov 贡献

ClickHouse 26.8 还引入了若干特性，让你可以相对容易地在自己的表和常用查询之上加一层轻量 HTTP API。

更多内容见博客文章 [ClickHouse as a streaming HTTP API](https://clickhouse.com/blog/clickhouse-streaming-http-api)。

## system.user_query_log {#systemuser_query_log}

### 由 Yue Ni、Alexey Milovidov 贡献

ClickHouse 26.8 还引入了新的系统表 `system.user_query_log`，它只包含当前用户的查询。

这意味着每个用户都可以看到自己的查询历史，而无需访问 `system.query_log` 表。

如果你的用户没有 `system.query_log` 的访问权限，查询那张表仍然会返回权限拒绝异常。

## 原子的 POPULATE {#atomic_populate}

### 由 Alexey Milovidov 贡献

[增量物化视图](https://clickhouse.com/docs/concepts/features/materialized-views/incremental-materialized-view)等价于一个触发器，在数据块插入表时对它运行查询。

创建增量物化视图并在创建时填充（populate）它时，一个竞态条件会让它漏掉填充期间插入的记录。在 ClickHouse 26.8 中这已修复。

当你调用 `CREATE MATERIALIZED VIEW ... POPULATE` 时，视图会在源表上订阅新插入，同时对已有数据做快照——两件事在源表上的一把短暂排他锁内一起完成，因此每一行与填充并发的插入都会被**恰好投递一次**。

该功能默认开启，但我们可以把 `materialized_views_populate_atomically` 设为 `0` 来关掉它，从而演示之前的行为。

先建一张含 100,000 行的源表：

```sql
CREATE TABLE src (id UInt64)
ORDER BY id;
INSERT INTO src
SELECT number FROM numbers(100000);
```

再建目标表：

```sql
CREATE TABLE dst (id UInt64)
ORDER BY id;
```

接着，我们让一条查询插入 50 行，另一条查询创建物化视图来填充 `dst` 表。

一行要掉进这个缝隙，它的 `INSERT` 必须在 `POPULATE` 对源表做快照时仍在执行中。大多数插入结束得太快，所以我们用 `sleepEachRow` 把 50 行摊到约两秒半，并在那次插入仍在运行时启动 `CREATE`。

我们同时把 `POPULATE` 和 `TO` 一起用，这在 26.8 之前是语法错误。视图会用 `src` 里已有的数据回填已存在的 `dst` 表。

```bash
./clickhouse client -q "
  INSERT INTO src SELECT number + 100000 FROM numbers(50)
  WHERE sleepEachRow(0.05) = 0;" &

sleep 0.5

./clickhouse client -m -q "
  SET materialized_views_populate_atomically = 0;
  CREATE MATERIALIZED VIEW mv TO dst
  POPULATE AS SELECT id FROM src;"

wait
```

跑完之后，我们可以把源表和目标表比一比：

```sql
SELECT (SELECT count() FROM src) AS sourceRows,
       (SELECT count() FROM dst) AS dstRows,
       (SELECT uniqExact(id) FROM dst) AS dstDistinct,
       sourceRows - dstRows AS lost,
       dstRows - dstDistinct AS duplicated
FORMAT PrettyCompact;
```

```shell
┌─sourceRows─┬─dstRows─┬─dstDistinct─┬─lost─┬─duplicated─┐
│     100050 │  100000 │      100000 │   50 │          0 │
└────────────┴─────────┴─────────────┴──────┴────────────┘
```

50 条记录全在源表里，但一条也不在目标表里。那次插入在 `mv` 存在之前就开始了，所以它没有推给 `mv`；而它又在填充快照之后才提交，所以回填也没看到它。

正好是 50 条，是因为一次插入在查询开始时**一次性**决定哪些视图会收到它的数据，而不是按行或按块决定。所以整次插入要么都到达，要么都没到达。

如果我们 drop 掉 `mv`、`src`、`dst`，再重建 `src` 和 `dst`，就可以创建物化视图，但这次把 `materialized_views_populate_atomically` 设为 `1`：

```bash
./clickhouse client -q "
  INSERT INTO src SELECT number + 100000 FROM numbers(50)
  WHERE sleepEachRow(0.05) = 0;" &

sleep 0.5

./clickhouse client -m -q "
  SET materialized_views_populate_atomically = 1;
  CREATE MATERIALIZED VIEW mv TO dst
  POPULATE AS SELECT id FROM src;"

wait
```

这次统计两张表的记录数会得到：

```shell
┌─sourceRows─┬─dstRows─┬─dstDistinct─┬─lost─┬─duplicated─┐
│     100050 │  100050 │      100050 │    0 │          0 │
└────────────┴─────────┴─────────────┴──────┴────────────┘
```

## 日文与中文分词器支持 {#japanese_and_chinese_tokenizer_support}

### 由 Robert Schulze、Amos Bird、Jimmy Aguilar Mena 贡献

ClickHouse 的默认分词器（`tokens`、`hasAllTokens`、`hasAnyTokens` 函数使用）是 `splitByNonAlpha`，它按空白和标点字符把字符串切成子串数组。与英文及其他印欧语言不同，中文和日文文本词与词之间没有空格，因此需要专门的分词器。

26.8 用两个定制分词器解决了这个问题：

* **japanese**——日文分词器依赖 MeCab 形态素分析器，需要在服务器配置里指定一个外部 MeCab 词典。
* **chinese**——jieba 风格的分词器，结合词典与 HMM（隐马尔可夫模型）来切分未知序列，例如把 `ClickHouse是一个快速的开源数据库` 切成 `ClickHouse`、`是`、`一个`、`快速`、`的`、`开源`、`数据库`，而不是一整块或单字。

#### 日文

要使用日文分词器，首先需要配置一个词典。这个例子里我们用 [UniDic](https://clrd.ninjal.ac.jp/unidic/)。从网站下载 .zip 压缩包后，你需要算出该压缩包的 SHA256，ClickHouse 会在加载词典前用它做校验：

```bash
sha256sum /var/lib/clickhouse/unidic-cwj-202512.zip
```

```shell
d94216b589d15d05c408ed59abc5259086703ebbac14e225b5314e4cd106c4db
```

在 `/etc/clickhouse-server/config.d/tokenizers.xml` 里新增一个分词器，定义一个自定义配置，它会在服务器启动时合并进你的主 `config.xml`。

```xml
<clickhouse>
  <tokenizer>
    <japanese>
      <dictionary_location>file:///var/lib/clickhouse/unidic-cwj-202512.zip</dictionary_location>
      <dictionary_sha>d94216b589d15d05c408ed59abc5259086703ebbac14e225b5314e4cd106c4db</dictionary_sha>
    </japanese>
  </tokenizer>
</clickhouse>
```

> **Note**
>
> 你也可以通过 HTTP/HTTPS URL 或 S3 兼容存储来指定词典。

如果你的服务器已经在运行，记得重启使配置生效。现在可以创建文本索引并这样查询：

```sql
CREATE TABLE reviews
(
    id UInt64,
    text String,
    INDEX text_idx text TYPE text(tokenizer = 'japanese')
)
ENGINE = MergeTree
ORDER BY id;

INSERT INTO reviews VALUES
(1, '渋谷の新しい寿司屋で美味しいうにを食べた'),      -- "ate" (食べた)
(2, '大阪のラーメンは最高だった、また食べたい'),      -- "want to eat" (食べたい)
(3, '京都で抹茶アイスを食べながら散歩した'),          -- "while eating" (食べながら)
(4, '新幹線に乗って富士山を見に行った');              -- 与「吃」无关

SELECT id, text
FROM reviews
WHERE hasAnyTokens(text, ['食べ'], 'japanese')
ORDER BY id;
```

| id | text |
| :--- | :--- |
| 1 | 渋谷の新しい寿司屋で美味しいうにを食べた |
| 2 | 大阪のラーメンは最高だった、また食べたい |
| 3 | 京都で抹茶アイスを食べながら散歩した |

3 rows in set. Elapsed: 0.007 sec.

在上面的例子里，`食べた`、`食べたい`、`食べながら` 都是动词 `食べる`（吃）的不同形态，但分词器会把它们各自切成词干 `食べ` 加一个独立的活用助词。所以单 token 搜索 `食べ` 能正确召回第 1–3 行，并跳过第 4 行。

更多细节见[日文分词器文档](https://clickhouse.com/docs/reference/engines/table-engines/mergetree-family/textindexes#japanese-tokenizer-dictionary)。

#### 中文

与需要下载外部词典压缩包并在服务器 XML 配置里声明它的日文分词器不同，中文分词器不需要任何服务器配置。它内嵌的词典和隐马尔可夫模型数据（来自 cppjieba）直接编译进了 ClickHouse。

`chinese` 分词器允许你指定一个粒度参数。默认是 `coarse_grained`，但如果你传 `fine_grained`，它会把重叠的子词也索引进去，以提升检索召回，代价是索引更大。

下面的查询创建两张表。第一张的索引使用 `chinese` 分词器，粒度参数取默认的 `coarse_grained`；第二张使用 `fine_grained`。

四行字符串插入两张表，分别包含：单独出现的词 `大学`（第 1 行）、嵌在更长复合词里的 `大学`（第 2、3 行），以及完全没提到它的（第 4 行）。

```sql
CREATE TABLE table_coarse
(
    key UInt64,
    str String,
    INDEX text_idx str TYPE text(tokenizer = chinese) -- 默认：coarse_grained
)
ENGINE = MergeTree ORDER BY key;

CREATE TABLE table_fine
(
    key UInt64,
    str String,
    INDEX text_idx str TYPE text(tokenizer = chinese('fine_grained'))
)
ENGINE = MergeTree ORDER BY key;

INSERT INTO table_coarse VALUES
    (1, '他考上了大学，很开心'), -- 单独出现的 大学
    (2, '北京邮电大学的通信工程专业很强'), -- 复合词 北京邮电大学
    (3, '我毕业于北京大学计算机系'), -- 复合词 北京大学
    (4, '今天天气不错，适合散步'); -- 没有提到

INSERT INTO table_fine SELECT * FROM table_coarse;
```

下面的查询用 `hasAllTokens` 函数搜索 `大学`，先在索引为默认 `coarse_grained` 参数的第一张表上查，再在第二张表上用 `fine_grained` 参数查。

对于第一张表，只返回 `他考上了大学，很开心`——也就是单独提到 `大学` 的那句。对于第二张表，单独提到 `大学` 的句子和复合词提到它的句子都会被返回：

```sql
SELECT
    key,
    str
FROM table_coarse
WHERE hasAllTokens(str, '大学')
ORDER BY key ASC;
```

Query ID: `7e348059-9cd1-4f72-8026-8d76266050e4`

| key | str |
| :--- | :--- |
| 1 | 他考上了大学，很开心 |

1 row in set. Elapsed: 0.002 sec.

```sql
SELECT
    key,
    str
FROM table_fine
WHERE hasAllTokens(str, '大学')
ORDER BY key ASC;
```

Query ID: `4da23c89-8a10-4099-9637-bd2a14f6aa1b`

| key | str |
| :--- | :--- |
| 1 | 他考上了大学，很开心 |
| 2 | 北京邮电大学的通信工程专业很强 |
| 3 | 我毕业于北京大学计算机系 |

3 rows in set. Elapsed: 0.002 sec.

这是因为 `chinese` 分词器在粗粒度模式下把 `北京大学` 和 `北京邮电大学` 当作词典里的单个 token，所以在粗粒度分词下单独搜子 token `大学` 永远匹配不到这些行——尽管人读句子时知道两句都和「大学」相关。`fine_grained` 模式正是额外把这些复合词拆成重叠子词（`北京`、`邮电`、`大学`）的设置，这就是为什么它能召回第 2、3 行。

## 新分词器：`icu` 与 `splitByRegexp` {#new_tokenizers_icu_and_splitbyregexp}

### 由 Jimmy Aguilar Mena 贡献

Jieba 面向简繁中文，MeCab 主要面向日文，而 [ICU](https://icu.unicode.org/)（International Components for Unicode）是一个通用的、基于规则的多语言库，使用标准的边界分析算法。那么我们自然会问：对于泰文、老挝文、高棉文或缅甸文这些同样不在词之间放空格的语言，该怎么分词？

26.8 增加了新的 `icu(locale)` 分词器，用该库的 Unicode 词切分把字符串切成词 token。对于不用空格分隔词的文字，ICU 会应用基于词典的切分，确保文本被切成有意义的多字符词而不是单字。

在 26.8 之前，如果你试图用 `asciiCJK` 这类非 ASCII 分词器给泰文、老挝文、高棉文或缅甸文分词，就会遇到单字符碎片问题，因为 `asciiCJK` 把每个非 ASCII 字符都当成自己的 token。以泰文词 `บ้าน`（房子）为例：

```sql
SELECT tokens('บ้าน', 'asciiCJK');
```

```shell
┌─tokens('บ้าน', 'asciiCJK')─┐
│ ['บ','้','า','น']          │
└───────────────────────────┘
```

`บ` 和 `น` 是辅音，`้` 是声调符号，`า` 是元音符号，于是分词把这个词碎成了四块无意义的碎片。`hasAllTokens` 只检查每个待查碎片是否**在某处**出现在该行里，所以两个毫不相关的真实泰文词可以各自贡献一个碎片，从而让「house」的检索在一句完全无关的「The horse is on the mountain」上误报：

```sql
-- "ม้าอยู่บนภูเขา" = "The horse is on the mountain"（没有用到 "house"）
SELECT tokens('ม้าอยู่บนภูเขา', 'asciiCJK');
```

```shell
┌─tokens('ม้าอยู่บนภูเขา', 'asciiCJK')──────────────────────┐
│ ['ม','้','า','อ','ย','ู','่','บ','น','ภ','ู','เ','ข','า'] │
└───────────────────────────────────────────────────────┘
```

```sql
SELECT hasAllTokens('ม้าอยู่บนภูเขา', 'บ้าน', 'asciiCJK');
```

```shell
┌─hasAllTokens⋯'asciiCJK')─┐
│                        1 │
└──────────────────────────┘
-- 误报
```

对比一下 `icu` 分词器在 `locale` 设为 `th` 时的表现：

```sql
SELECT tokens('ม้าอยู่บนภูเขา', 'icu', 'th');
```

```shell
┌─tokens('ม้าอยู่⋯icu', 'th')─┐
│ ['ม้า','อยู่','บน','ภูเขา']  │
└──────────────────────────┘
-- "马"、"在"、"上面"、"山"
```

```sql
SELECT hasAllTokens('ม้าอยู่บนภูเขา', 'บ้าน', 'icu(''th'')');
```

```shell
┌─hasAllTokens⋯u(\'th\')')─┐
│                        0 │
└──────────────────────────┘
```

> **Tip**
>
> 你可以查询 `system.collations` 表来获取所有受支持的 ICU locale 列表。

对于需要更多控制的情形，26.8 引入了 `splitByRegexp` 分词器，允许你用正则表达式作为分隔符把文本切成 token。

ClickHouse 的默认分词器 `splitByNonAlpha` 在每个非字母数字的 ASCII 字符上切分，这意味着 `C++`、`C#` 和 `F#` 这类文本都会塌缩到同一个裸字母：

```sql
SELECT
    tokens('C++', 'splitByNonAlpha'),
    tokens('C#', 'splitByNonAlpha'),
    tokens('F#', 'splitByNonAlpha')
FORMAT Vertical;
```

```shell
tokens('C++'⋯yNonAlpha'): ['C']
tokens('C#',⋯yNonAlpha'): ['C']
tokens('F#',⋯yNonAlpha'): ['F']
```

实践中这意味着搜「C#」可能误报出「I am an expert in C++」：

```sql
SELECT hasAllTokens('I am an expert in C++', 'C#', 'splitByNonAlpha');
```

```shell
┌─hasAllTokens⋯yNonAlpha')─┐
│                        1 │
└──────────────────────────┘
```

此外，`hasToken` 会拒绝包含分隔符字符的待查词，所以用 `splitByNonAlpha` 根本无法搜索字面量 `C++` 或 `C#`。

用 `splitByRegexp`，你可以显式定义分隔符模式，让字符 `#` 和 `+` 被视为单词的一部分：

```sql
CREATE TABLE hold_my_beer
(
id UInt64,
description String,
INDEX idx description TYPE text(tokenizer = splitByRegexp('[^\p{L}\p{N}#+]+'))
)
ENGINE = MergeTree ORDER BY id;

INSERT INTO hold_my_beer VALUES
    (1, 'I am an expert in C++'),
    (2, 'I am an expert in C#'),
    (3, 'I use Arch');

SELECT id, description FROM hold_my_beer WHERE hasAllTokens(description, 'C++') OR hasAllTokens(description, 'C#');
```

```shell
┌─id─┬─description───────────┐
│  1 │ I am an expert in C++ │
│  2 │ I am an expert in C#  │
└────┴───────────────────────┘
```

## `URL` 数据库引擎 {#the_url_database_engine}

### 由 Alexey Milovidov 贡献

在上个月的 [26.7 发布博客](https://clickhouse.com/blog/clickhouse-release-26-07#unification-of-url)里，我们写到 `url` 表函数和 `URL` 表引擎现在可以根据 URL scheme 分派到正确后端，除 HTTP 外还支持文件路径、S3、GCS、Azure 和 HDFS。

26.8 引入了新的 `URL` **数据库引擎**，允许你指定一个 URL 前缀，并把远程服务器上的任意路径当作表来查询。

上个月的文章里我们的例子展示了如何用 `url` 表函数直接查询一个 S3 bucket：

```sql
SELECT count(), avg(star_rating) FROM url('s3://datasets-documentation/amazon_reviews/amazon_reviews_2015.snappy.parquet');
```

现在你可以把 `s3://datasets-documentation/amazon_reviews` 作为前缀，把 bucket 里的每个文件当作独立的表来查询：

```sql
CREATE DATABASE datasets
ENGINE = URL('https://datasets-documentation.s3.eu-west-3.amazonaws.com/amazon_reviews/');
USE datasets;

SELECT count() FROM 'amazon_reviews_2015.snappy.parquet';
```

```shell
┌──count()─┐
│ 41905631 │ -- 4191 万
└──────────┘
```

```sql
SELECT count()
FROM 'amazon_reviews_2014.snappy.parquet';
```

```shell
┌──count()─┐
│ 44127569 │ -- 4413 万
└──────────┘
```

在 `clickhouse-local` 里，默认数据库现在也是 `URL` 之上的一层叠加，让你可以方便地查询本地文件、URL、S3 数据或默认库里的普通表：

```sql
SELECT * FROM 'hits.tsv';
SELECT * FROM 'https://example.com/hits.tsv';
SELECT * FROM 's3://mybucket/hits.tsv';
SELECT * FROM table;
```

## `bigquery` 表函数与 `BigQuery` 表引擎 {#bigquery_table_function_and_bigquery_table_engine}

### 由 Alexey Milovidov 贡献

对还没把负载从 BigQuery 迁移到 ClickHouse 的人，26.8 通过引入 `bigquery` 表函数和 `BigQuery` 表引擎让这件事比以往更容易。

我们用一个现成的 Stack Overflow 帖子 BigQuery 项目来看看它怎么工作（[配置步骤](https://pastila.nl/?003f30a0/ab5c593a768497695e7e0c9957cf118d#2FvhCYiX4UryqoULfQ/vfA==GCM)）。

我们先借助 `bigquery` 表函数看一眼数据形状。为此需要给 `bigquery` 表函数传一个服务密钥。

创建一个 named collection，把下面的 `your_service_key` 换成从 Google 控制台拿到的 `.json` 服务密钥内容：

```xml
<clickhouse>
    <named_collections>
        <bigquery_credentials>
            <project>bigquery-clickhouse</project>
            <dataset>stackoverflow</dataset>
            <table>badges</table>
            <service_account_key><![CDATA[your_service_key]]></service_account_key>
        </bigquery_credentials>
    </named_collections>
</clickhouse>
```

确认你的 named collection 已存在：

```sql
SELECT *
FROM system.named_collections;
```

```shell
┌─name────────┬─collection───────────────────────────────────────────────────────────────────┬─source─┬─create_query─┐
│ my_bigquery │ {'dataset':'[HIDDEN]','project':'[HIDDEN]','service_account_key':'[HIDDEN]'} │ CONFIG │              │
└─────────────┴──────────────────────────────────────────────────────────────────────────────┴────────┴──────────────┘
```

现在把这个 named collection 作为 `bigquery` 表函数的参数，看看数据形状：

```sql
DESCRIBE TABLE bigquery(bigquery_credentials);
```

```shell
Query id: dd1e8285-b286-4892-8770-eeed49ef6919

┌─name─────┬─type───────────────────────────┬─default_type─┬─default_expression─┬─comment─┬─codec_expression─┬─ttl_expression─┐
│ Id       │ Nullable(Int64)                │              │                    │         │                  │                │
│ UserId   │ Nullable(Int64)                │              │                    │         │                  │                │
│ Name     │ Nullable(String)               │              │                    │         │                  │                │
│ Date     │ Nullable(DateTime64(6, 'UTC')) │              │                    │         │                  │                │
│ Class    │ Nullable(Int64)                │              │                    │         │                  │                │
│ TagBased │ Nullable(Int64)                │              │                    │         │                  │                │
└──────────┴────────────────────────────────┴──────────────┴────────────────────┴─────────┴──────────────────┴────────────────┘

6 rows in set. Elapsed: 0.602 sec.
```

现在你可以很容易地在本地建出同样的表并插入数据：

```sql
CREATE TABLE bq_badges
(
    Id       Int64,
    UserId   Int64,
    Name     LowCardinality(String),
    Date     DateTime64(6, 'UTC'),
    Class    Int64,
    TagBased Int64
)
ENGINE = MergeTree
ORDER BY (Id);

INSERT INTO bq_badges SELECT * FROM bigquery(bigquery_credentials) LIMIT 5; -- 不想把信用卡刷爆

SELECT * FROM bq_badges;
```

```shell
┌───────Id─┬───UserId─┬─Name────────┬───────────────────────Date─┬─Class─┬─TagBased─┐
│  3336768 │  1033808 │ Copy Editor │ 2012-05-03 22:19:43.187000 │     1 │        0 │
│  6687355 │    19299 │ .net        │ 2013-06-15 03:03:52.690000 │     1 │        1 │
│ 12885730 │  3892259 │ Copy Editor │ 2015-01-31 14:43:59.373000 │     1 │        0 │
│ 39830489 │ 10659482 │ Copy Editor │ 2020-12-09 11:16:11.410000 │     1 │        0 │
│ 40413130 │  1386551 │ Copy Editor │ 2021-01-29 18:00:54.783000 │     1 │        0 │
└──────────┴──────────┴─────────────┴────────────────────────────┴───────┴──────────┘

5 rows in set. Elapsed: 0.005 sec.
```

## S3 Tables {#s3_tables}

### 由 Konstantin Vedernikov 贡献

ClickHouse 26.8 增加了对 Amazon S3 Tables（AWS 的 Iceberg 表托管服务）的写入支持。除了查询已有的表，你现在可以插入数据并创建新表。

先开启 Iceberg catalog 集成与写入：

```sql
SET allow_database_iceberg = 1;
SET allow_insert_into_iceberg = 1;
```

在配置好访问 table bucket 的 AWS 凭据后，我们可以用 `DataLakeCatalog` 数据库引擎连接。把下面的 region 与 warehouse ARN 换成你自己的：

```sql
CREATE DATABASE tables
ENGINE = DataLakeCatalog(
    'https://s3tables.us-east-1.amazonaws.com/iceberg'
)
SETTINGS
    catalog_type = 's3tables',
    region = 'us-east-1',
    warehouse = 'arn:aws:s3tables:us-east-1:123456789012:bucket/analytics';
```

然后我们可以列出可用的表并查询其中一张。例如，如果你的 bucket 在 `ns` 命名空间里有一张 `events` 表：

```sql
SHOW TABLES FROM tables;

SELECT *
FROM tables.`ns.events`
LIMIT 10;
```

我们现在也可以往表里写，提供符合其 schema 的值：

```sql
-- 把 … 换成与你的表列匹配的值。
INSERT INTO tables.`ns.events` VALUES (…);
```

## Snowflake Horizon {#snowflake_horizon}

### 由 Melvyn Peignon 贡献

ClickHouse 26.8 增加了通过 Snowflake Horizon catalog 读写 Iceberg 表的支持。ClickHouse 直接从对象存储读取底层数据文件。

我们先开启 Iceberg catalog 集成与写入，然后连接 catalog。把下面的账户端点、数据库名、个人访问令牌和 Snowflake 角色换成你自己的。该角色需要能访问你要用的 Iceberg 表。

```sql
SET allow_database_iceberg = 1;
SET allow_insert_into_iceberg = 1;

CREATE DATABASE horizon
ENGINE = DataLakeCatalog(
    'https://<org>-<account>.snowflakecomputing.com/polaris/api/catalog'
)
SETTINGS
    catalog_type = 'horizon',
    warehouse = 'ICEBERG_DB',
    catalog_credential = '<PAT>',
    auth_scope = 'session:role:<ROLE>',
    vended_credentials = 1;
```

然后我们可以列出可用的表并查询其中一张。例如，如果你的 catalog 在 `schema` 命名空间里有一张 `trades` 表：

```sql
SHOW TABLES FROM horizon;

SELECT *
FROM horizon.`schema.trades`
LIMIT 10;
```

要插入数据，提供符合表 schema 的值：

```sql
-- 把 … 换成与你的表列匹配的值。
INSERT INTO horizon.`schema.trades` VALUES (…);
```

ClickHouse 通过 Horizon catalog 提交更改。

## Puffin 文件格式 {#puffin_file_format}

### 由 Konstantin Vedernikov 贡献

ClickHouse 26.8 增加了对 Puffin 文件格式的支持，Apache Iceberg 用它存储统计信息和删除向量。

我们用 ClickHouse 测试套件里的一个小样例文件看看它怎么工作：

```sql
SELECT referenced_data_file, deleted_rows
FROM url(
    'https://raw.githubusercontent.com/ClickHouse/ClickHouse/693dee22dda0d7ff23343c326754ccfc24f3237f/tests/queries/0_stateless/data_puffin/file_properties_ok.puffin',
    'Puffin'
);
```

```shell
┌─referenced_data_file───────────┬─deleted_rows─┐
│ /data/table/part-00000.parquet │ [2,5]        │
└───────────────────────────────┴──────────────┘
```

这告诉我们被引用 Parquet 文件里第 2 和第 5 个行位置被标记为已删除。我们不需要访问那个 Parquet 文件——删除信息存在 Puffin 文件本身里。这有助于解释为什么数据文件里存在的行在查询 Iceberg 表时却不出现。

我们还可以用 `PuffinMetadata` 格式查看 blob 的类型与属性：

```sql
SELECT blob_type, properties
FROM url(
    'https://raw.githubusercontent.com/ClickHouse/ClickHouse/693dee22dda0d7ff23343c326754ccfc24f3237f/tests/queries/0_stateless/data_puffin/file_properties_ok.puffin',
    'PuffinMetadata'
);
```

对这个文件，blob 类型是 `deletion-vector-v1`，其属性包含 `cardinality` 为 `2`，与上面两个被删除的行位置一致。

## Iceberg 中的 manifest 文件预取 {#prefetching_manifest_files_in_iceberg}

### 由 Asya Shneerson 和 Konstantin Vedernikov 贡献

在从 Iceberg 表读取数据之前，ClickHouse 会读取描述其数据文件和删除文件的 manifest 文件。拉取并处理这些元数据会增加明显的启动时间，尤其在需要向对象存储发起大量请求时。

在 26.8 中，ClickHouse 在解析当前 manifest 文件的同时预取下一个，让存储读取与 CPU 工作重叠。

删除 manifest 也会并发读取与解码。由于它们必须在读取数据文件之前处理完，这能帮助那些删除文件很多的表更快启动。`iceberg_delete_manifest_decode_concurrency` 设置控制同时解码多少个删除 manifest，默认是 `4`。

本次发布还修复了数据湖 catalog 的 S3 bucket 区域缓存，避免反复请求来确定 bucket 所在区域。

## 原生 Parquet 改进 {#native_parquet_improvements}

### 由 Alexey Milovidov 和 Vasily Chekalkin 贡献

ClickHouse 26.8 为 Parquet 读取带来了若干改进，帮助查询跳过不需要的数据。

对于带 `ORDER BY` 和 `LIMIT` 的查询，ClickHouse 可以先读排序和过滤所需的列，然后只为通过 limit 的行取其余列。该优化默认开启。

我们在一个公开 Parquet 数据集里找最新的十个事件，用 `WatchID` 破除并列：

```sql
SELECT URL, Title
FROM s3(
    'https://clickhouse-public-datasets.s3.amazonaws.com/hits_compatible/hits.parquet',
    NOSIGN
)
ORDER BY EventTime DESC, WatchID DESC
LIMIT 10
SETTINGS query_plan_optimize_lazy_materialization_for_object_storage = 1;
```

把 `query_plan_optimize_lazy_materialization_for_object_storage` 设为 `0` 可以对比关闭惰性读取的情形。在 ClickHouse 26.8.2.7 上反复检查，关闭优化时该查询从 S3 读取约 6.6–6.7 GB，开启时读取 1.5 GB，返回的十行相同。

基于字典的过滤也能帮助 ClickHouse 为等值和 `IN` 条件跳过数据。我们来找某个特定手机型号的行：

```sql
SELECT count()
FROM s3(
    'https://clickhouse-public-datasets.s3.amazonaws.com/hits_compatible/hits.parquet',
    NOSIGN
)
WHERE MobilePhoneModel = 'GT-C3262';
```

```shell
┌─count()─┐
│     200 │
└─────────┘
```

当一个列块被完整字典编码时，如果请求的值不在字典里，ClickHouse 就可以跳过它的 row group。这甚至在 min/max 统计无法排除匹配、Bloom filter 又不可用时也有帮助。

开启字典过滤后，这条查询处理了 12 个数据页，关闭时是 226 个。两条查询都返回 `200`。`input_format_parquet_dictionary_filter_push_down` 设置默认为 `1048576`（1 MiB 的字典页上限）；设为 `0` 可关闭该优化。

GeoParquet 查询也能从空间裁剪中获益。ClickHouse 使用边界框信息跳过不相关的 row group 和页，并在读取行时应用空间谓词。

## GROUP BY 性能改进 {#group_by_performance_improvements}

### 由 Nihal Z. Miaji、Dmitriy Terenichev、Konstantin Bogdanov、Harikrishnan Prabakaran 贡献

26.8 还带来了一系列 `GROUP BY` 性能改进，包括：

* 一个并行 `GROUP BY` 的新算法，自适应地组合 merging 与 splitting 聚合器采用的方法。
* 26.7 为按 key 排序的表把 `GROUP BY` 与 `ORDER BY LIMIT` 融合在一起。26.8 对任意读取顺序都做到了，并裁剪掉不可能出现在结果里的分组。
* 单字符串 key 的 `GROUP BY` 现在使用小得多的 hash 表单元。
* 并行 `GROUP BY` 查询的最后合并步骤现在使用多线程，避免它成为单线程瓶颈。

我们会另写一篇文章更详细地介绍这些优化。

## Joins {#joins}

### 由 Han Fei、Anton Popov、Robert Schulze、Alexey Milovidov、Vladimir Cherkasov、Alexander Gololobov 贡献

和每个版本一样，我们还有更多 join 相关的改进，包括：

* 列统计现在默认在 `INSERT` 时为小表构建，在所有 TPC-H 基准上带来 29% 的提升。
* 条件为两个不等式比较的 JOIN 过去会作为带过滤的 `CROSS JOIN` 执行，现在会改用基于排序的 `IEJoin` 算法。
* 新的 merge join 算法 `parallel_full_sorting_merge`，在所有核心上运行。输入按 key 的 hash 分片成彼此独立的按分片 merge join。
* 分布式查询计划的基于代价的优化器。这个新优化器用基数估算来决定分布式 join、聚合、排序和数据移动应如何执行。

我们也会另写一篇文章更详细地介绍这些特性。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内用 ClickHouse Cloud 起步，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1966-get-started-today-sign-up&utm_blogctaid=1966)

## 总结

- **后台查询改变的是失败语义，不只是便利性**：`run_query_in_background = 1` 之后查询立即返回，客户端断连不再杀掉导入/导出；但要记得用 `system.processes` 看进度、`system.query_log` 看结果，因为它不会再把错误报给已经断开的客户端。
- **`POPULATE` 原子化是行为修正，值得复核旧建表脚本**：旧行为下 `POPULATE` 与并发 `INSERT` 之间的窗口会**静默丢行**（示例里正好 50 行全丢），如果历史上依赖它做过回填，建议核对数据完整性。注意 `POPULATE` + `TO` 在 26.8 之前是语法错误。
- **分词器选择是「召回 vs 索引大小」的取舍**：`chinese` 的 `coarse_grained` 索引小但搜不到复合词内部的子词，`fine_grained` 能召回但索引更大；日文分词器额外引入外部依赖（MeCab 词典 + SHA256 校验 + 重启生效），部署成本高于中文。
- **`icu` 与 `splitByRegexp` 解决的是默认分词器的结构性缺陷**：`asciiCJK` 会把泰文等文字碎成单字符并产生 `hasAllTokens` 误报；`splitByNonAlpha` 让 `C++`/`C#`/`F#` 塌缩成同一个字母且无法按字面量搜索——这两类问题不是调参能绕过的。
- **数据湖写入要显式开两个开关**：`allow_database_iceberg` 与 `allow_insert_into_iceberg` 都置 1 才能真正写入 S3 Tables 或 Snowflake Horizon；读取侧则靠 Puffin 与 manifest 预取降低元数据开销。
- **Parquet 的两项读优化开关含义不同**：惰性物化（`query_plan_optimize_lazy_materialization_for_object_storage`）省的是 S3 流量（约 6.6 GB → 1.5 GB），字典过滤（`input_format_parquet_dictionary_filter_push_down`）省的是数据页（226 → 12），两者可以同时受益。
