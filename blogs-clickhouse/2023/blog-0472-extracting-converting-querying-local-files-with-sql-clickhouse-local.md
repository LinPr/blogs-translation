# 用 clickhouse-local 提取、转换和查询本地文件中的数据

> 原文标题：Extracting, Converting, and Querying Data in Local Files using clickhouse-local
> 原文链接：https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local
> 发布日期：2023-01-04
> 原文作者：Denys Golotiuk

---

## 核心要点

- `clickhouse-local` 是**不带服务端进程**的 ClickHouse：同一个引擎、同一套 SQL 和函数，直接在笔记本上对着文件跑，不需要部署数据库、也不用写 Python 脚本。
- 一条 `curl https://clickhouse.com/ | sh` 就能装好；装载入口是 `file()`、`url()`、`s3()`、`mysql()` 这些**表函数**，文件名直接当表名用。
- 输入输出格式有几十种，`CSV`、`CSVWithNames`、`Parquet`、`SQLInsert`、`JSON`、`BSON`、MySQL dump 都支持，而且**按文件扩展名自动推断**，转了格式也不用显式写 `FORMAT`。
- 支持通配符（`events-*.csv`）、花括号多文件（`{first,other}.csv`）、虚拟列 `_file` / `_path`，以及用 `UNION ALL` 合并不同结构与格式的文件。
- 同结构 CSV 转 Parquet 的体积差很直观：**826K → 432K**；压缩文件也能直接读（示例 gz 文件约 **4.6GB**、2873 万行），输出同样可以按扩展名自动 gzip。
- 大文件场景的关键不是运算而是 IO：直接 `file()` 跑三条不同查询都要 **33–37 秒**，因为时间几乎全花在加载上；先 `CREATE TABLE AS SELECT` 灌进 `MergeTree`（68 秒），同样三条查询降到 **0.184 / 2.625 / 5.844 秒**。

## 导读

手边有一个 CSV 或 Parquet，想用 SQL 查一下、顺手转个格式，却不想为此装数据库——这篇文章讲的就是这个场景下 `clickhouse-local` 怎么用。作者从一次最简单的 `SELECT * FROM file(...) LIMIT 2` 开始，逐步展开到带表头的 CSV、按列序号引用、输出格式控制、`INTO OUTFILE`、格式互转、多文件合并与 join、管道输入、HTTP 与 S3、MySQL/Postgres 联邦查询。最后两节最有参考价值：一是大文件下「先灌表再查询」为什么能把 35 秒变成 0.2 秒，二是把本地处理结果直接 `| clickhouse-client` 灌进生产集群。读完你基本可以拿它替掉一大半临时脚本。

---

![clickhouse-local](https://clickhouse.com/uploads/clickhouse_local_754f4824bd.png)

## 什么是 clickhouse-local？

有时候我们不得不和文件打交道，比如本机上的 CSV 或 Parquet、S3 上随手可取的对象，或者从 MySQL、Postgres 里导出来的数据。如果有个工具能用 SQL 和 ClickHouse 的全套函数来分析、转换这些文件里的数据，又不需要部署一整个数据库服务、也不必写定制 Python 代码，那该多好？

幸运的是，`clickhouse-local` 正是为此而生！名字里的「local」表示它面向的是用你笔记本或工作站本地的算力做数据分析。这篇博客会介绍 `clickhouse-local` 的能力，以及它如何提升数据科学家和工程师在这类场景下的效率。

{{< figure src="/images/posts/clickhouse/blog-0472-extracting-converting-querying-local-files-with-sql-clickhouse-local/01-flow.svg" caption="clickhouse-local 的结构：输入侧全部通过表函数接入（本地文件、HTTP、S3、MySQL/Postgres），中间是与 server 同源的向量化引擎，输出侧可以是文件、管道或远端表——全程没有常驻服务进程。" >}}

## 安装

```bash
curl https://clickhouse.com/ | sh
```

现在就可以用了：

```bash
./clickhouse local --version
ClickHouse local version 22.13.1.530 (official build).
```

### 快速示例

假设我们有一个简单的 [CSV 文件](https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/sample.csv)想查询：

```bash
./clickhouse local -q "SELECT * FROM file(sample.csv) LIMIT 2"
```

它会打印出 `sample.csv` 里的前两行：

```text
1 story pg  2006-10-09 21:21:51.000000000
2 story phyllis 2006-10-09 21:30:28.000000000
3 story phyllis 2006-10-09 21:40:33.000000000
```

用来加载数据的 [`file()`](https://clickhouse.com/docs/en/sql-reference/table-functions/file/) 函数，第一个参数是文件路径，第二个可选参数是文件格式。

## 处理 CSV 文件

现在换一个更真实的数据集。[Hackernews 数据集](https://clickhouse.com/blog/getting-data-into-clickhouse-part-1)的一个样本，只保留与 ClickHouse 相关的帖子，可以在[这里](https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/clickhouse_hacker_news.csv)下载。这个 CSV 带表头行。这种情况下，我们可以额外把 [`CSVWithNames`](https://clickhouse.com/docs/en/interfaces/formats/#csvwithnames) 格式作为第二个参数传给 `file` 函数：

```bash
./clickhouse local -q "SELECT id, type, time, by, url FROM file(hackernews.csv, CSVWithNames) LIMIT 5"
```

注意这时我们可以直接用列名引用列：

```text
18346787  comment 2018-10-31 15:56:39.000000000 RobAtticus
18355652  comment 2018-11-01 16:29:16.000000000 jeroensoeters
18362819  comment 2018-11-02 13:26:59.000000000 arespredator
21938521  comment 2020-01-02 19:01:23.000000000 lykr0n
21942826  story 2020-01-03 03:25:46.000000000 phatak-dev  http://blog.madhukaraphatak.com/clickouse-clustering-spark-developer/
```

如果遇到的 CSV 没有表头行，直接使用 `CSV` 格式即可（甚至可以省略，ClickHouse 能自动识别格式）：

```bash
./clickhouse local -q "SELECT * FROM file(hackernews.csv, CSV)"
```

这种情况下，我们可以用 `c` 加列序号来引用特定列（`c1` 是第一列，`c2` 是第二列，以此类推）。列类型依然会从数据中自动推断。要选第一列和第三列：

```bash
./clickhouse local -q "SELECT c1, c3 FROM file(file.csv)"
```

## 用 SQL 查询文件中的数据

任何 SQL 查询都可以用来从文件中取数和转换数据。我们来查一下 Hacker News 帖子里最热门的被链接域名：

```bash
./clickhouse local -q "SELECT id, type, time, by, url FROM file(hackernews.csv, CSVWithNames) LIMIT 1"
```

注意这时我们可以直接用列名引用列：

```text
┌─d─────────────────┬──t─┐
│ github.com        │ 14 │
└───────────────────┴────┘
```

或者我们可以统计帖子的小时分布，看看哪些时段发帖最多、哪些最少：

```bash
./clickhouse local -q "SELECT toHour(time) h, count(*) t, bar(t, 0, 100, 25) as c FROM file(hackernews.csv, CSVWithNames) GROUP BY h ORDER BY h"
```

看起来下午 4 点是最冷门的发帖时段：

```text
┌──h─┬───t─┬─c─────────────────────────┐
│  0 │  38 │ █████████▌                │
│  1 │  36 │ █████████                 │
│  2 │  29 │ ███████▏                  │
│  3 │  41 │ ██████████▎               │
│  4 │  25 │ ██████▎                   │
│  5 │  33 │ ████████▎                 │
│  6 │  36 │ █████████                 │
│  7 │  37 │ █████████▎                │
│  8 │  44 │ ███████████               │
│  9 │  38 │ █████████▌                │
│ 10 │  43 │ ██████████▋               │
│ 11 │  40 │ ██████████                │
│ 12 │  32 │ ████████                  │
│ 13 │  59 │ ██████████████▋           │
│ 14 │  56 │ ██████████████            │
│ 15 │  68 │ █████████████████         │
│ 16 │  70 │ █████████████████▌        │
│ 17 │  92 │ ███████████████████████   │
│ 18 │  95 │ ███████████████████████▋  │
│ 19 │ 102 │ █████████████████████████ │
│ 20 │  75 │ ██████████████████▋       │
│ 21 │  69 │ █████████████████▎        │
│ 22 │  64 │ ████████████████          │
│ 23 │  58 │ ██████████████▍           │
└────┴─────┴───────────────────────────┘
```

要了解文件结构，可以用 `DESCRIBE` 查询：

```bash
./clickhouse local -q "DESCRIBE file(hackernews.csv, CSVWithNames)"
```

它会打印出列名和类型：

```text
┌─name────────┬─type────────────────────┬
│ id          │ Nullable(Int64)         │
│ deleted     │ Nullable(Int64)         │
│ type        │ Nullable(String)        │
│ by          │ Nullable(String)        │
│ time        │ Nullable(DateTime64(9)) │
│ text        │ Nullable(String)        │
│ dead        │ Nullable(Int64)         │
│ parent      │ Nullable(Int64)         │
│ poll        │ Nullable(Int64)         │
│ kids        │ Array(Nullable(Int64))  │
│ url         │ Nullable(String)        │
│ score       │ Nullable(Int64)         │
│ title       │ Nullable(String)        │
│ parts       │ Nullable(String)        │
│ descendants │ Nullable(Int64)         │
└─────────────┴─────────────────────────┴
```

### 输出格式化

默认情况下 `clickhouse-client` 以 TSV 格式输出，但我们可以用[众多可用的输出格式](https://clickhouse.com/docs/en/interfaces/formats/)中的任意一种：

```bash
./clickhouse local -q "SELECT event, value FROM file(events.csv, CSVWithNames) WHERE value < 1e5 FORMAT SQLInsert"
```

这会以标准 SQL 格式输出结果，可以直接拿去喂给 MySQL 或 Postgres 这类 SQL 数据库：

```text
INSERT INTO table (`event`, `value`) VALUES ('click', 71364)...
```

### 把输出保存到文件

用 `INTO OUTFILE` 子句可以把输出保存到文件：

```bash
./clickhouse local -q "SELECT id, url, time FROM file(hackernews.csv, CSVWithNames) INTO OUTFILE 'urls.tsv'"
```

这会生成一个 `urls.tsv` 文件（TSV 格式）：

```text
clickhouse@clickhouse-mac ~% head urls.tsv

18346787    2018-10-31 15:56:39.000000000
18355652    2018-11-01 16:29:16.000000000
18362819    2018-11-02 13:26:59.000000000
21938521    2020-01-02 19:01:23.000000000
21942826  http://blog.madhukaraphatak.com/clickouse-clustering-spark-developer/ 2020-01-03 03:25:46.000000000
21953967    2020-01-04 09:56:48.000000000
21966741    2020-01-06 05:31:48.000000000
18404015    2018-11-08 02:44:50.000000000
18404089    2018-11-08 03:05:27.000000000
18404090    2018-11-08 03:06:14.000000000
```

### 从 CSV 和其他文件中删除数据

把查询过滤和结果保存结合起来，就能从本地文件里删数据。我们来删掉 `hackernews.csv` 里 `url` 为空的行。做法很简单：只过滤出我们要保留的行，把结果存成一个新文件：

```bash
./clickhouse local -q "SELECT * FROM file(hackernews.csv, CSVWithNames) WHERE url != '' INTO OUTFILE 'clean.csv'"
```

新的 `clean.csv` 里不会再有 `url` 为空的行，等原文件不再需要时删掉即可。

## 在格式之间转换

ClickHouse 支持几十种输入输出格式（包括 CSV、TSV、Parquet、JSON、BSON、MySQL dump 文件等），所以在格式之间转换很容易。我们把 `hackernews.csv` 转成 Parquet：

```bash
./clickhouse local -q "SELECT * FROM file(hackernews.csv, CSVWithNames) INTO OUTFILE 'hackernews.parquet' FORMAT Parquet"
```

可以看到它生成了一个新的 `hackernews.parquet` 文件：

```text
clickhouse@clickhouse-mac ~% ls -lh hackernews*
-rw-r--r--  1 clickhouse  clickhouse   826K 27 Sep 16:55 hackernews.csv
-rw-r--r--  1 clickhouse  clickhouse   432K  4 Jan 16:27 hackernews.parquet
```

注意 Parquet 格式占用的空间比 CSV 少得多。转换时可以省略 `FORMAT` 子句，ClickHouse 会根据文件扩展名自动识别格式。我们把 `Parquet` 再转回 `CSV`：

```bash
./clickhouse local -q "SELECT * FROM file(hackernews.parquet) INTO OUTFILE 'hn.csv'"
```

它会自动生成一个 `hn.csv`：

```text
clickhouse@clickhouse-mac ~% head -n 1 hn.csv
21942826,0,"story","phatak-dev","2020-01-03 03:25:46.000000","",0,0,0,"[]","http://blog.madhukaraphatak.com/clickouse-clustering-spark-developer/",1,"ClickHouse Clustering from Hadoop Perspective","[]",0
```

## 处理多个文件

我们经常需要同时处理多个文件，它们的结构可能相同也可能不同。

### 合并结构相同的文件

假设有几个结构相同的文件，我们想一次性从它们全部加载数据，当成一张表来操作：

![file-list](https://clickhouse.com/uploads/file_list_9f37719331.png)

可以用 `*` 按 [glob 模式](https://clickhouse.com/docs/en/sql-reference/table-functions/file/#globs-in-path)引用所有需要的文件：

```bash
./clickhouse local -q "SELECT count(*) FROM file('events-*.csv', CSV)"
```

这条查询会快速统计所有匹配到的 CSV 文件的行数。我们也可以指定多个文件名来加载数据：

```bash
./clickhouse local -q "SELECT count(*) FROM file('{first,other}.csv')"
```

这会统计 `first.csv` 和 `other.csv` 两个文件的所有行。

### 合并结构或格式不同的文件

我们还可以用 [UNION](https://clickhouse.com/docs/en/sql-reference/statements/select/union/) 子句从不同格式、不同结构的文件里加载数据：

```bash
./clickhouse local -q "SELECT * FROM ((SELECT c6 url, c3 by FROM file('first.csv')) UNION ALL (SELECT url, by FROM file('third.parquet'))) WHERE not empty(url)"
```

> 💡 **译注**：`UNION ALL` 之所以在这里能直接成立，是因为 ClickHouse 解析表函数时只看**子查询输出的列名和类型**，不看物理文件长什么样——`first.csv` 是无表头 CSV，所以用 `c6`、`c3` 按位置取列；`third.parquet` 自带列名，直接用 `url`、`by`。两边在子查询里已经对齐成同名的 `url` 和 `by`，联合才不需要额外做类型转换。这也说明「按位置取列」是 CSV 无表头时唯一的锚点，一旦列顺序变了，查询就会静默取错列。

> **Note**：原文在此处又重复了一遍上面的引导段落与同一条查询，属于编排时的复制残留，译文不再重复。

### 虚拟列 `_file` 和 `_path`

处理多个文件时，可以访问虚拟列 `_file` 和 `_path`，它们分别表示对应的文件名和完整路径。这在需要按文件统计时很有用，比如计算所有被引用 CSV 文件各自的行数。下面的查询会打印每个文件的行数：

```bash
clickhouse@clickhouse-mac ~ % ./clickhouse local -q "SELECT _file, count(*) FROM file('*.csv', CSVWithNames) GROUP BY _file FORMAT PrettyCompactMonoBlock"
┌─_file──────────┬─count()─┐
│ hackernews.csv │    1280 │
│ sample.csv     │       4 │
│ clean.csv      │     127 │
│ other.csv      │     122 │
│ first.csv      │      24 │
└────────────────┴─────────┘
```

### 关联多个文件的数据

有时我们需要把某个文件的列和另一个文件的列关联起来，就像表之间的 join。`clickhouse-local` 可以轻松做到。

假设有一个 `users.tsv`（TSV 格式）文件，里面存着全名：

```bash
./clickhouse local -q "SELECT * FROM file(users.tsv, TSVWithNames)"
pg  Elon Musk
danw  Bill Gates
jwecker Jeff Bezos
danielha  Mark Zuckerberg
python_kiss Some Guy
```

`users.tsv` 里有一个 `username` 列，我们想拿它和 `hackernews.csv` 里的 `by` 列做 join：

```bash
./clickhouse local -q "SELECT u.full_name, h.text FROM file('hackernews.csv', CSVWithNames) h JOIN file('users.tsv', TSVWithNames) u ON (u.username = h.by) WHERE NOT empty(text) AND length(text) < 50"
```

这会打印出短消息及其作者全名（数据不是真的）：

![fake-user-data](https://clickhouse.com/uploads/fake_user_data_28b0541d5d.png)

## 把数据管道进 clickhouse-local

我们也可以把数据通过管道喂给 `clickhouse-local`。这种情况下，要引用虚拟表 `table`，管道进来的数据就存在里面：

```bash
./clickhouse local -q "SELECT * FROM table WHERE c1 = 'pg'" < users.tsv
```

如果希望显式指定数据结构，可以用 `--structure` 和 `--format` 参数分别指定列与格式。这种情况下 ClickHouse 会使用 [CSVWithNames](https://clickhouse.com/docs/en/interfaces/formats/#csvwithnames) 输入格式和给定的结构：

```bash
./clickhouse local -q "SELECT * FROM table LIMIT 3" --input-format CSVWithNames --structure "id UInt32, type String" < unknown.file

"id", "type"
1, "story"
2, "story"
3, "story"
```

我们也可以把任意流管道给 `clickhouse-local`，比如直接从 `curl`：

```bash
curl -s https://datasets-documentation.s3.amazonaws.com/hackernews/clickhouse_hacker_news.csv | ./clickhouse local --input-format CSVWithNames -q "SELECT id, url FROM table WHERE by = '3manuek' AND url != '' LIMIT 5 FORMAT PrettyCompactMonoBlock"
```

这样会在数据流过时即时过滤并输出结果：

```text
┌───────id─┬─url───────────────────────────────────────┐
│ 14703044 │ http://www.3manuek.com/redshiftclickhouse │
│ 14704954 │ http://www.3manuek.com/clickhousesample   │
└──────────┴───────────────────────────────────────────┘
```

## 处理 HTTP 与 S3 上的文件

`clickhouse-local` 可以用 [`url()`](https://clickhouse.com/docs/en/sql-reference/table-functions/url/) 函数处理 HTTP 上的文件：

```bash
./clickhouse local -q "SELECT id, text, url FROM url('https://datasets-documentation.s3.amazonaws.com/hackernews/clickhouse_hacker_news.csv', CSVWithNames) WHERE by = '3manuek' LIMIT 5"
14703044    http://www.3manuek.com/redshiftclickhouse
14704954    http://www.3manuek.com/clickhousesample
```

从 S3 读文件并传入凭证同样很简单：

```bash
./clickhouse local -q "SELECT id, text, url FROM s3('https://datasets-documentation.s3.amazonaws.com/hackernews/clickhouse_hacker_news.csv', 'key', 'secret', CSVWithNames) WHERE by = '3manuek' LIMIT 5"
```

[`s3()`](https://clickhouse.com/docs/en/integrations/s3/s3-table-functions) 函数也支持写数据，所以我们可以转换本地文件的数据，把结果直接放进 S3 桶：

```bash
./clickhouse local -q "INSERT INTO TABLE FUNCTION s3('https://clickhousetests.s3.eu-central-1.amazonaws.com/hackernews.parquet', 'key', 'secret') SELECT * FROM file(hackernews.csv, CSVWithNames)"
```

这会在我们的 S3 桶里生成一个 `hackernews.parquet` 文件：

![s3_bucket](https://clickhouse.com/uploads/s3_bucket_466c15bc2d.png)

## 处理 MySQL 与 Postgres 表

`clickhouse-local` 继承了 ClickHouse 的能力：可以通过函数或表引擎轻松对接 MySQL、[Postgres](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres)、MongoDB 以及许多其他外部数据源。这些数据库自己也有导出工具，但它们无法把数据转换并写出成同样的格式。举个例子，用 `clickhouse-local` 把 MySQL 数据直接导出成 Parquet 就是这么简单：

```bash
clickhouse-local -q "SELECT * FROM mysql('127.0.0.1:3306', 'database', 'table', 'username', 'password') INTO OUTFILE 'test.pqt' FORMAT Parquet"
```

## 处理大文件

一个常见的例行工作是拿一个源文件做清洗，为数据流里的后续步骤做准备。这类清洗在大文件上往往很有挑战。`clickhouse-local` 受益于 ClickHouse 的全部性能优化，以及我们对「尽可能快」的执念，因此非常适合处理大文件。

很多情况下，大文本文件是压缩形式。`clickhouse-local` 能处理多种压缩格式。多数情况下，它会根据文件扩展名自动识别压缩方式。

下面示例中使用的文件可以从[这里](https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz)下载。这是 HackerNews 帖子的一个更大的子集，约 4.6GB。

```bash
./clickhouse local -q "SELECT count(*) FROM file(hackernews.csv.gz, CSVWithNames)"
28737557
```

在扩展名不清晰的情况下，也可以显式指定压缩类型：

```bash
./clickhouse local -q "SELECT count(*) FROM file(hackernews.csv.gz, CSVWithNames,'auto', 'gzip')"
28737557
```

有了这个能力，我们可以轻松地从大型压缩文件里提取和转换数据，并把输出保存成所需格式。我们也可以按扩展名生成压缩文件，比如下面用 `gz`：

```bash
./clickhouse local -q "SELECT * FROM file(hackernews.csv.gz, CSVWithNames) WHERE by = 'pg' INTO OUTFILE 'filtered.csv.gz'"

ls -lh filtered.csv.gz
-rw-r--r--  1 clickhouse  clickhouse   1.3M  4 Jan 17:32 filtered.csv.gz
```

这会从 `hackernews.csv.gz` 生成一个只含过滤结果的压缩文件 `filtered.csv.gz`。

## 大文件上的性能

我们用上一节的 [hackernews.csv.gz](https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz) 文件做些测试（在一台配置普通的笔记本上完成：8G 内存、SSD、4 核）：

| 查询 | 耗时 |
|------|------|
| `./clickhouse local -q "SELECT count(*) FROM file(hn.csv.gz, CSVWithNames) WHERE by = 'pg'"` | 37 秒 |
| `./clickhouse local -q "SELECT * FROM file(hn.csv.gz, CSVWithNames) WHERE by = 'pg' AND text LIKE '%elon%' AND text NOT LIKE '%tesla%' ORDER BY time DESC LIMIT 10"` | 33 秒 |
| `./clickhouse local -q "SELECT by, AVG(score) s FROM file(hn.csv.gz, CSVWithNames) WHERE text LIKE '%clickhouse%' GROUP BY by ORDER BY s DESC LIMIT 10"` | 34 秒 |

可以看到，结果波动不超过 10%，所有查询都在 35 秒左右。这是因为大部分时间花在从文件加载数据上，而不是执行查询。要了解每条查询本身的性能，我们应该先把大文件加载进一张临时表，再在上面查询。这可以用 `clickhouse-local` 的交互模式做到：

```bash
clickhouse@clickhouse-mac ~ % ./clickhouse local
ClickHouse local version 22.13.1.160 (official build).

clickhouse-mac :)
```

这会打开一个控制台，可以在里面执行 SQL 查询。首先，把文件加载进一张 [MergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/) 表：

```bash
CREATE TABLE tmp
ENGINE = MergeTree
ORDER BY tuple() AS
SELECT *
FROM file('hackernews.csv.gz', CSVWithNames)

0 rows in set. Elapsed: 68.233 sec. Processed 20.30 million rows, 12.05 GB (297.50 thousand rows/s., 176.66 MB/s.)
```

这里用了 [CREATE…SELECT](https://clickhouse.com/docs/en/sql-reference/statements/create/table/#from-select-query) 特性，根据给定的 SELECT 查询来建表并写入数据。数据加载完成后，我们执行同样的查询看性能：

| 查询 | 耗时 |
|------|------|
| `SELECT count(*) FROM tmp WHERE by = 'pg'` | 0.184 秒 |
| `SELECT * FROM tmp WHERE by = 'pg' AND text LIKE '%elon%' AND text NOT LIKE '%tesla%' ORDER BY time DESC LIMIT 10` | 2.625 秒 |
| `SELECT by, AVG(score) s FROM tmp WHERE text LIKE '%clickhouse%' GROUP BY by ORDER BY s DESC LIMIT 10` | 5.844 秒 |

我们还可以利用合适的[主键](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#primary-keys-and-indexes-in-queries)进一步改善查询性能。当我们退出 `clickhouse-local` 控制台（用 `exit;` 命令）时，所有创建的表都会被自动删除：

```bash
clickhouse-mac :) exit
Happy new year.
```

## 为测试生成随机数据文件

使用 `clickhouse-local` 的另一个好处是，它支持与 ClickHouse 同样强大的[随机函数](https://clickhouse.com/blog/generating-random-test-distribution-data-for-clickhouse)。这些函数可以用来生成接近真实世界的数据，供测试使用。我们来生成一个含 100 万条记录、多个不同类型列的 CSV：

```bash
./clickhouse local -q "SELECT number, now() - randUniform(1, 60*60*24), randBinomial(100, .7), randomPrintableASCII(10) FROM numbers(1000000) INTO OUTFILE 'test.csv' FORMAT CSV"
```

不到一秒，我们就有了一个可用于测试的 `test.csv` 文件：

```text
clickhouse@clickhouse-mac ~ % head test.csv
0,"2023-01-04 16:21:09",59,"h--BAEr#Uk"
1,"2023-01-04 03:23:09",68,"Z*}D+B$O {"
2,"2023-01-03 23:36:32",62,"$9}4_8u?1^"
3,"2023-01-04 10:15:53",62,"sN=h\K3'X/"
4,"2023-01-04 15:28:47",69,"l9gFX4J8qZ"
5,"2023-01-04 06:23:25",67,"UPm5,?.LU."
6,"2023-01-04 10:49:37",78,"Wxx\7m-UVG"
7,"2023-01-03 19:07:32",66,"sV/I9:MPLV"
8,"2023-01-03 23:25:08",66,"/%zy\|,9/^"
9,"2023-01-04 06:13:43",81,"3axy9 \M]E"
```

我们也可以用任意[可用的输出格式](https://clickhouse.com/docs/en/interfaces/formats/)生成其他格式的文件。

## 把数据加载进 ClickHouse 服务端

用 `clickhouse-local`，我们可以先把本地文件准备好，再灌进生产环境的 ClickHouse 节点。可以把 `clickhouse-local` 的输出直接管道给 `clickhouse-client`，把数据摄入表中：

```bash
clickhouse-local -q "SELECT id, url, by, time FROM file(hn.csv.gz, CSVWithNames) WHERE not empty(url)" | clickhouse-client --host test.eu-central-1.aws.clickhouse.cloud --secure --port 9440 --password pwd -q "INSERT INTO hackernews FORMAT TSV"
```

在这个例子里，我们先过滤本地的 `hn.csv.gz`，再把结果直接管道到 ClickHouse Cloud 节点上的 `hackernews` 表。

## 小结

处理本地或远程文件中的数据时，`clickhouse-local` 是最合适的工具——它让你拿到 SQL 的全部能力，而不必在本地部署数据库服务。它支持非常丰富的输入输出格式，包括 CSV、Parquet、SQL、JSON 和 BSON。它还支持对各种系统（包括 Postgres、MySQL、MongoDB）执行联邦查询，并把数据导出到本地文件做分析。最后，复杂的 SQL 查询可以在本地文件上以 ClickHouse 一流的性能直接执行。

---

## 总结

- **它解决的问题是「不想为一次分析装一个数据库」**：同一个引擎、同一套函数，`file()` / `url()` / `s3()` / `mysql()` 把各种来源都变成可以 `SELECT` 的表。
- **格式推断是第一层便利，`INTO OUTFILE` 是第二层**：前者让你省略 `FORMAT`，后者让「读进来、过滤、写成另一种格式」成为一条命令；同结构数据 CSV→Parquet 能省掉一半体积。
- **多文件的两条常用路子**：结构相同时用 glob 或花括号一次加载；结构不同时先在各子查询里把列对齐（无表头 CSV 只能靠 `c1`/`c2` 的位置），再 `UNION ALL`。
- **大文件的关键认知是「IO 主导」**：三条完全不同的查询都花 33–37 秒，说明时间不在计算上。先 `CREATE TABLE ... ENGINE = MergeTree` 灌一遍（68 秒），后续查询就从几十秒降到 0.2–6 秒；`clickhouse-local` 退出时这些临时表会自动丢弃。
- **它和 `clickhouse-client` 是互补而非替代**：本地做清洗、聚合、脱敏，再用管道把结果灌进生产集群，比在服务端跑大文件转换更划算。
- **两个容易忽略的细节**：`LIMIT` 早于过滤的情况下样本行数可能不符合预期（原文首个示例即 `LIMIT 2` 却打出 3 行）；以及无表头 CSV 靠列序号引用时，一旦源文件列顺序变化就会静默取错列。
