# 把数据导入 ClickHouse（第一部分）

> 原文标题：Getting Data Into ClickHouse - Part 1
> 原文链接：https://clickhouse.com/blog/getting-data-into-clickhouse-part-1
> 发布日期：2022-08-25
> 原文作者：Dale McDiarmid

---

## 核心要点

- 只要数据「足够结构化、基本干净」，`INSERT INTO ... SELECT FROM url(...)` 一条语句就能把 **2873 万行 / 4.6 GB** 的 Hacker News 数据集导进 ClickHouse——本文的实测耗时是 **203 秒**（约 14.1 万行/秒）。
- `clickhouse-local` 不用部署服务端就能直接查本地文件：`SELECT * FROM file('x.csv.gz', CSVWithNames)` 会自动按扩展名识别 gzip，并**自动推断 schema**。
- schema 推断是「尽力而为」，不是长期方案：推断出的 `id` 是 `Nullable(Float64)`、`time` 是 `Nullable(String)`，白白浪费空间也让 `toYYYYMM()` 之类的函数用不了。
- 显式定义 schema（`id UInt32`、`time DateTime`、`type Enum(...)`、`by LowCardinality(String)`、`ORDER BY id`）之后，同样的 2873 万行从本地文件导入只需 **93.8 秒**，比走 `url()` + 推断 schema 的 203 秒快了一倍多。
- `time` 被声明为 `DateTime` 之后才能用 `toYYYYMM()` 做按月聚合；用 `ILIKE '%ClickHouse%'` 扫 2873 万行耗时 **1.7 秒**。
- CSV、Parquet、ndJSON（`JSONEachRow`）都是 ClickHouse 一等公民；Parquet 因为格式自带的类型系统，推断出的 schema 与 CSV 不同，主键可能变成 `Nullable`，需要 `allow_nullable_key = 1`。

## 导读

这是「把数据塞进 ClickHouse」系列的第一篇，回答一个新手最常问的问题：怎么高效地把数据加载进去。作者刻意从最省事的路子开始——不写 schema、靠推断、一条 SQL 直接从远程 URL 拉数据，量出 203 秒这个基线；然后对照着说明「推断出来的类型有多糟」，再换成手写 schema 重跑一遍，拿到 93.8 秒。之后用 Hacker News 数据集做了几个像模像样的查询，最后对比 CSV、Parquet、ndJSON 三种格式的导入差异。读完你能拿到一条清晰的取舍线：探索数据时用推断，长期使用必须显式定义 schema，并且知道这一改动值多少秒。

---

本文是这个系列的一部分：

- [把数据导入 ClickHouse — 第二部分 — JSON 绕行](https://clickhouse.com/blog/getting-data-into-clickhouse-part-2-json)
- [把数据导入 ClickHouse — 第三部分 — 使用 S3](https://clickhouse.com/blog/getting-data-into-clickhouse-part-3-s3)

## 把数据导入 ClickHouse

刚开始用 ClickHouse 的用户最常问的一个问题就是：怎么高效地把数据加载进去。在这个系列里，我们会演示完成这件事的几种方式：从 `clickhouse-client` 到官方支持的客户端库。本篇先从最简单的做法开始——依赖 schema 推断，并假设我们的数据集结构足够好、足够干净（差不多吧）、可以直接插入。后续文章会介绍数据清洗和 schema 优化的进阶技巧。

作为 ClickHouse 用户兼数据爱好者，我们总在寻找体量足够大、能给 ClickHouse 制造挑战的有趣数据集：我们甚至在主仓库上用一个专门的 [GitHub 标签](https://github.com/ClickHouse/ClickHouse/issues?q=is%3Aopen+is%3Aissue+label%3Adataset)来记录这些「好玩的机会」。本文就源自[这个 issue](https://github.com/ClickHouse/ClickHouse/issues/29693)，用来探索 [Hacker News 数据](https://github.com/HackerNews/API)。为了简单起见，我们以多种格式分发了这份数据集的干净版本。所有示例读者都应当能复现。

所有示例都使用一个 ClickHouse Cloud 实例，客户端跑在一台 16 核、32GB 内存的 [c5ad.4xlarge](https://aws.amazon.com/ec2/instance-types/c5/) 上。所有命令同样兼容自管理的 ClickHouse 集群。高配机器能加快过程，但这些步骤在一台普通笔记本上也能跑。

### 下载

数据集的 CSV 版本可以从[这里](https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz)下载，或者执行这条命令：

```bash
wget https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz
```

这个压缩文件 4.6 GB、2873 万行，下载大概要 5 到 10 分钟。

### 采样

[clickhouse-local](https://clickhouse.com/docs/en/operations/utilities/clickhouse-local/) 让用户无需部署和配置 ClickHouse 服务端就能对本地文件做快速处理。

在把任何数据存进 ClickHouse 之前，先用 clickhouse-local 对文件采样。在 clickhouse-local 控制台里执行：

```bash
clickhouse-local
```

```sql
SELECT *
FROM file('hacknernews.csv.gz', CSVWithNames)
LIMIT 2
SETTINGS input_format_try_infer_datetimes = 0
FORMAT Vertical


Row 1:
──────
id:          344065
deleted:     0
type:        comment
by:          callmeed
time:        2008-10-26 05:06:58
text:        What kind of reports do you need?<p>ActiveMerchant just connects your app to a gateway for cc approval and processing.<p>Braintree has very nice reports on transactions and it's very easy to refund a payment.<p>Beyond that, you are dealing with Rails after all–it's pretty easy to scaffold out some reports from your subscriber base.
dead:        0
parent:      344038
poll:        0
kids:        []
url:
score:       0
title:
parts:       []
descendants: 0

Row 2:
──────
id:          344066
deleted:     0
type:        story
by:          acangiano
time:        2008-10-26 05:07:59
text:
dead:        0
parent:      0
poll:        0
kids:        [344111,344202,344329,344606]
url:         http://antoniocangiano.com/2008/10/26/what-arc-should-learn-from-ruby/
score:       33
title:       What Arc should learn from Ruby
parts:       []
descendants: 10
```

这条命令里藏着不少细节。[file](https://clickhouse.com/docs/en/sql-reference/functions/files/#file) 表函数让我们能从本地磁盘读取文件，只需指定格式 `CSVWithNames`。最重要的是，schema 会从文件内容自动推断出来。另外注意 clickhouse-local 能读取压缩文件，并从扩展名推断出 gzip 格式。我们为了让输出好读用了 Vertical 格式。

除了推断结构，schema 推断还会为每一列确定类型。

细心的读者可能注意到我们用了 `input_format_try_infer_datetimes=0` 这个设置。它关闭了 schema 推断期间的日期解析，因为在撰写本文时（22.8），这个 CSV 文件里的日期时间无法被自动解析。后续版本已经解决了这个问题。

### 加载数据

我们最简单也最强大的数据加载工具是 [clickhouse-client](https://clickhouse.com/docs/en/interfaces/cli/#clickhouse-client)：一个功能丰富的原生命令行客户端。要加载数据，我们可以再次利用 schema 推断，让 ClickHouse 自己决定列的类型。

在下面的命令里，我们创建一张表，直接从远程 CSV 文件插入数据，内容通过 [url](https://clickhouse.com/docs/en/sql-reference/table-functions/url) 函数访问。schema 被推断出来，数据毫不费力地插入表中。在 clickhouse-client 控制台执行：

```sql
CREATE TABLE hackernews ENGINE = MergeTree ORDER BY tuple
(
) EMPTY AS SELECT * FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz', 'CSVWithNames');
```

这会用从数据推断出的 schema 创建一张空表。`DESCRIBE` 命令可以让我们了解被赋予的类型。

```sql
DESCRIBE TABLE hackernews
┌─name────────┬─type─────────────────────┬
│ id          │ Nullable(Float64)        │
│ deleted     │ Nullable(Float64)        │
│ type        │ Nullable(String)         │
│ by          │ Nullable(String)         │
│ time        │ Nullable(String)         │
│ text        │ Nullable(String)         │
│ dead        │ Nullable(Float64)        │
│ parent      │ Nullable(Float64)        │
│ poll        │ Nullable(Float64)        │
│ kids        │ Array(Nullable(Float64)) │
│ url         │ Nullable(String)         │
│ score       │ Nullable(Float64)        │
│ title       │ Nullable(String)         │
│ parts       │ Array(Nullable(Float64)) │
│ descendants │ Nullable(Float64)        │
└─────────────┴──────────────────────────┴
```

插入时我们可以使用 [INSERT INTO, SELECT](https://clickhouse.com/docs/en/sql-reference/statements/insert-into/#inserting-the-results-of-select)，把数据直接从 url 流式写入。

```sql
INSERT INTO hackernews SELECT *
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.csv.gz', 'CSVWithNames')

0 rows in set. Elapsed: 203.682 sec. Processed 28.74 million rows, 15.15 GB (141.09 thousand rows/s., 74.40 MB/s.)
```

这张表的 schema 远谈不上最优，插入速度其实还能靠几个简单设置显著提升。这个任务留给后面的文章。不过无论如何，我们用一条命令就把 2873 万行插进了 ClickHouse！

我们来采样看看 Hacker News 的 story 和指定的几列。

```sql
SELECT
    id,
    title,
    type,
    by,
    time,
    url,
    score
FROM hackernews
WHERE type = 'story'
LIMIT 3
FORMAT Vertical

Row 1:
──────
id:    2596866
title:
type:  story
by:
time:  1306685152
url:
score: 0

Row 2:
──────
id:    2596870
title: WordPress capture users last login date and time
type:  story
by:    wpsnipp
time:  1306685252
url:   http://wpsnipp.com/index.php/date/capture-users-last-login-date-and-time/
score: 1

Row 3:
──────
id:    2596872
title: Recent college graduates get some startup wisdom
type:  story
by:    whenimgone
time:  1306685352
url:   http://articles.chicagotribune.com/2011-05-27/business/sc-cons-0526-started-20110527_1_business-plan-recession-college-graduates
score: 1
```

schema 推断是初期探索数据的好工具，但它是「尽力而为」，不能长期替代为数据定义最优 schema。

### 定义 schema

一个明显且立刻能做的优化，是为每个字段定义类型。除了把时间字段声明为 `DateTime`，我们在删除现有数据集之后，为下面每个字段都定义了合适的类型。另外注意，我们通过 `ORDER BY` 子句为数据定义了主键 id。这稍微超出了本文范围，但建议读者阅读我们关于 [ClickHouse 主键](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-intro)的入门文章。简单说，这会让部分查询更快，也有助于压缩。

```sql
DROP TABLE IF EXISTS hackernews;

CREATE TABLE hackernews
(
   `id` UInt32,
   `deleted` UInt8,
   `type` Enum('story' = 1, 'comment' = 2, 'poll' = 3, 'pollopt' = 4, 'job' = 5),
   `by` LowCardinality(String),
   `time` DateTime,
   `text` String,
   `dead` UInt8,
   `parent` UInt32,
   `poll` UInt32,
   `kids` Array(UInt32),
   `url` String,
   `score` Int32,
   `title` String,
   `parts` Array(UInt32),
   `descendants` Int32
)
ENGINE = MergeTree
ORDER BY id
```

有了优化后的 schema，现在来演示从本地文件系统插入数据。我们再次使用 clickhouse-client，通过 [INFILE](https://clickhouse.com/docs/en/sql-reference/statements/insert-into/#inserting-data-from-a-file) 子句配合显式的 [INSERT INTO](https://clickhouse.com/docs/en/sql-reference/statements/insert-into/#inserting-data-from-a-file) 插入文件。这同样能读取 gz 文件。

```sql
INSERT INTO hackernews FROM INFILE '/data/hacknernews.csv.gz' FORMAT CSVWithNames

Query id: 35fa5a90-68ea-466f-bdb5-cdd24f33f047

Ok.

28737557 rows in set. Elapsed: 93.824 sec.
```

这个 schema 还有很多可以优化——加编解码器、为 `text` 列支持分词只是起步，但我们留到后面的文章再探讨。

{{< figure src="/images/posts/clickhouse/blog-0497-getting-data-into-clickhouse-part-1/01-flow.svg" caption="两条导入路径的实测对比：同样 2873 万行 CSV，走远程 url() 加自动推断是 203.7 秒且关键列被推成 Nullable，走本地 INFILE 加显式 schema 是 93.8 秒。" >}}


> 💡 **译注**：为什么仅仅改类型就能快一倍多？两个原因。一是 `Nullable(Float64)` 承载 `id`，每行要多存一个 null 标记位，读的时候还要逐行判断，而 `UInt32` 只要 4 字节；二是更重要的，推断出的 `time` 是 `String`，`DateTime` 才是 4 字节的整数，且 `WHERE time >= ...` 这类过滤可以直接在整数上比较、还能命中主键索引。`ORDER BY id` 又把插入时的排序成本和查询时的扫描组织成有序块，压缩率也跟着上去。注意这里的 93.8 秒还包含了「从本地磁盘读」的差异，不能把全部提升都归给 schema，但方向是确定的：**先定 schema，再谈调参**。

### 简单查询

我们[最初的想法](https://github.com/ClickHouse/ClickHouse/issues/29693#issuecomment-933086439)是考察 ClickHouse 在 Hacker News 上作为话题有多普遍，以及这个热度是否随时间增长。[score](https://github.com/HackerNews/API) 字段给了我们故事的流行度指标，而 id 字段配合 [|| 连接运算符](https://clickhouse.com/docs/en/sql-reference/operators/#concatenation-operator)可以用来生成指向原帖的链接。

```sql
SELECT
    time,
    score,
    descendants,
    title,
    url,
    'https://news.ycombinator.com/item?id=' || toString(id) AS hn_url
FROM hackernews
WHERE (type = 'story') AND (title ILIKE '%ClickHouse%')
ORDER BY score DESC
LIMIT 5 FORMAT Vertical

Row 1:
──────
time:        1632154428
score:       519
descendants: 159
title:       ClickHouse, Inc.
url:         https://github.com/ClickHouse/ClickHouse/blob/master/website/blog/en/2021/clickhouse-inc.md
hn_url:      https://news.ycombinator.com/item?id=28595419

Row 2:
──────
time:        1614699632
score:       383
descendants: 134
title:       ClickHouse as an alternative to Elasticsearch for log storage and analysis
url:         https://pixeljets.com/blog/clickhouse-vs-elasticsearch/
hn_url:      https://news.ycombinator.com/item?id=26316401

Row 3:
──────
time:        1465985177
score:       243
descendants: 70
title:       ClickHouse – high-performance open-source distributed column-oriented DBMS
url:         https://clickhouse.yandex/reference_en.html
hn_url:      https://news.ycombinator.com/item?id=11908254

Row 4:
──────
time:        1578331410
score:       216
descendants: 86
title:       ClickHouse cost-efficiency in action: analyzing 500B rows on an Intel NUC
url:         https://www.altinity.com/blog/2020/1/1/clickhouse-cost-efficiency-in-action-analyzing-500-billion-rows-on-an-intel-nuc
hn_url:      https://news.ycombinator.com/item?id=21970952

Row 5:
──────
time:        1622160768
score:       198
descendants: 55
title:       ClickHouse: An open-source column-oriented database management system
url:         https://github.com/ClickHouse/ClickHouse
hn_url:      https://news.ycombinator.com/item?id=27310247
```

ClickHouse 产生的「噪声」是不是随时间越来越多？注意这里的关键在于我们把 `time` 字段做成了 `DateTime`——用了正确的数据类型，才能用 `toYYYYMM()` 函数。

```sql
SELECT
   toYYYYMM(time) AS monthYear,
   bar(count(), 0, 120, 20)
FROM hackernews
WHERE (type IN ('story', 'comment')) AND ((title ILIKE '%ClickHouse%') OR (text ILIKE '%ClickHouse%'))
GROUP BY monthYear
ORDER BY monthYear ASC

Query id: 9c7a0bb3-2a16-42dd-942f-fa9e03cad2c9

┌─monthYear─┬─bar(count(), 0, 120, 20)─┐
│    201606 │ ██▎                      │
│    201607 │ ▏                        │
│    201610 │ ▎                        │
│    201612 │ ▏                        │
│    201701 │ ▎                        │
│    201702 │ █                        │
│    201703 │ ▋                        │
│    201704 │ █                        │
│    201705 │ ██                       │
│    201706 │ ▎                        │
│    201707 │ ▎                        │
│    201708 │ ▏                        │
│    201709 │ ▎                        │
│    201710 │ █▌                       │
│    201711 │ █▌                       │
│    201712 │ ▌                        │
│    201801 │ █▌                       │
│    201802 │ ▋                        │
│    201803 │ ███▏                     │
│    201804 │ ██▏                      │
│    201805 │ ▋                        │
│    201806 │ █▏                       │
│    201807 │ █▌                       │
│    201808 │ ▋                        │
│    201809 │ █▌                       │
│    201810 │ ███▌                     │
│    201811 │ ████                     │
│    201812 │ █▌                       │
│    201901 │ ████▋                    │
│    201902 │ ███                      │
│    201903 │ ▋                        │
│    201904 │ █                        │
│    201905 │ ███▋                     │
│    201906 │ █▏                       │
│    201907 │ ██▎                      │
│    201908 │ ██▋                      │
│    201909 │ █▋                       │
│    201910 │ █                        │
│    201911 │ ███                      │
│    201912 │ █▎                       │
│    202001 │ ███████████▋             │
│    202002 │ ██████▌                  │
│    202003 │ ███████████▋             │
│    202004 │ ███████▎                 │
│    202005 │ ██████▏                  │
│    202006 │ ██████▏                  │
│    202007 │ ███████▋                 │
│    202008 │ ███▋                     │
│    202009 │ ████                     │
│    202010 │ ████▌                    │
│    202011 │ █████▏                   │
│    202012 │ ███▋                     │
│    202101 │ ███▏                     │
│    202102 │ █████████                │
│    202103 │ █████████████▋           │
│    202104 │ ███▏                     │
│    202105 │ ████████████▋            │
│    202106 │ ███                      │
│    202107 │ █████▏                   │
│    202108 │ ████▎                    │
│    202109 │ ██████████████████▎      │
│    202110 │ ▏                        │
└───────────┴──────────────────────────┘

62 rows in set. Elapsed: 1.725 sec. Processed 28.74 million rows, 10.35 GB (16.66 million rows/s., 6.00 GB/s.)
```

看起来在「制造 Hacker News 讨论」这件事上我们正走在正确的方向上。尽管 `text` 字段上的 `ILIKE` 条件效率不高，1.7 秒的成绩仍然相当快。后续文章会针对这个分词场景做优化。

那 ClickHouse 相关帖子下最活跃的评论者是谁？

```sql
SELECT
   by,
   count() AS comments
FROM hackernews
WHERE (type IN ('story', 'comment')) AND ((title ILIKE '%ClickHouse%') OR (text ILIKE '%ClickHouse%'))
GROUP BY by
ORDER BY comments DESC
LIMIT 5

Query id: 1460bb8d-3263-4521-ace5-9e2300289bb0

┌─by──────────┬─comments─┐
│ hodgesrm    │       78 │
│ zX41ZdbW    │       45 │
│ manigandham │       39 │
│ pachico     │       35 │
│ valyala     │       27 │
└─────────────┴──────────┘

5 rows in set. Elapsed: 1.809 sec. Processed 28.74 million rows, 10.72 GB (15.88 million rows/s., 5.92 GB/s.)
```

其中有一些知名的社区成员，但更要紧的问题是：谁的评论引发的关注最多？

```sql
SELECT
	by,
	sum(score) AS total_score,
	sum(length(kids)) AS total_sub_comments
FROM hackernews
WHERE (type IN ('story', 'comment')) AND ((title ILIKE '%ClickHouse%') OR (text ILIKE '%ClickHouse%'))
GROUP BY by
ORDER BY total_score DESC
LIMIT 5

Query id: e9500734-469e-402b-a22a-153914cbe72f

┌─by───────┬─total_score─┬─total_sub_comments─┐
│ zX41ZdbW │     	571 │             	50 │
│ jetter   │     	386 │             	30 │
│ hodgesrm │     	312 │             	50 │
│ mechmind │     	243 │             	16 │
│ tosh 	│     	198 │             	12 │
└──────────┴─────────────┴────────────────────┘

5 rows in set. Elapsed: 1.864 sec. Processed 28.74 million rows, 11.16 GB (15.42 million rows/s., 5.99 GB/s.)
```

### 其他格式

ClickHouse 的强项之一是能处理[数量众多的格式](https://clickhouse.com/docs/en/interfaces/formats/)。我们清楚 CSV 是个相当理想的用例，同时它也不是最高效的数据交换格式。Parquet 和 JSON 因不同原因都是常见的交换格式。Parquet 是高效的列式格式，而 JSON 已经成为半结构化信息和 Web 上数据传输的主流方式。ClickHouse 两者都支持。

Parquet 的类型[很少](https://parquet.apache.org/docs/file-format/types/)，ClickHouse 必须尊重它们。这些类型信息编码在格式自身里。对 Parquet 文件做类型推断，必然会得到略微不同的 schema。下面我们演示以 Parquet 格式读取同样的数据，同样用 url 函数读取远程数据。注意由于 Parquet 格式的限制，我们必须接受键可能是 Null（尽管数据里其实不是）。

```sql
DROP TABLE IF EXISTS hackernews;

CREATE TABLE hackernews
ENGINE = MergeTree
ORDER BY id
SETTINGS allow_nullable_key = 1 EMPTY AS
SELECT *
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.parquet', 'Parquet')

INSERT INTO hackernews SELECT *
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.parquet', 'Parquet')

Ok.

0 rows in set. Elapsed: 314.165 sec. Processed 28.74 million rows, 13.95 GB (91.47 thousand rows/s., 44.39 MB/s.)
```

得到的 schema 是：

```sql
DESCRIBE TABLE hackernews

┌─name────────┬─type───────────────────┬
│ id          │ Nullable(Int64)        │
│ deleted     │ Nullable(UInt8)        │
│ type        │ Nullable(String)       │
│ time        │ Nullable(Int64)        │
│ text        │ Nullable(String)       │
│ dead        │ Nullable(UInt8)        │
│ parent      │ Nullable(Int64)        │
│ poll        │ Nullable(Int64)        │
│ kids        │ Array(Nullable(Int64)) │
│ url         │ Nullable(String)       │
│ score       │ Nullable(Int32)        │
│ title       │ Nullable(String)       │
│ parts       │ Array(Nullable(Int64)) │
│ descendants │ Nullable(Int32)        │
└─────────────┴────────────────────────┴
```

ndJson 是一种常见的交换格式。ClickHouse 通过 `JSONEachRow` 格式支持解析这类数据。作为示例，我们从磁盘加载该文件的 ndjson 版本。

```sql
wget https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.json.gz

DROP TABLE IF EXISTS hackernews;
CREATE TABLE hackernews
(
  `id` UInt32,
  `deleted` UInt8,
  `type` Enum('story' = 1, 'comment' = 2, 'poll' = 3, 'pollopt' = 4, 'job' = 5),
  `by` LowCardinality(String),
  `time` DateTime,
  `text` String,
  `dead` UInt8,
  `parent` UInt32,
  `poll` UInt32,
  `kids` Array(UInt32),
  `url` String,
  `score` Int32,
  `title` String,
  `parts` Array(UInt32),
  `descendants` Int32
)
ENGINE = MergeTree
ORDER BY id;

INSERT INTO hackernews FROM INFILE '/data/hacknernews.json.gz' FORMAT JSONEachRow

Ok.

28737557 rows in set. Elapsed: 94.491 sec.
```

### 小结

在这篇文章里，我们探索了如何从本地和远程文件把数据导入 ClickHouse。我们利用了 schema 推断，并演示了对几种流行文件格式的支持。后续文章里，我们会先优化 schema 与插入/读取性能，再演示用其他客户端加载数据。

## 总结

- **从推断开始，但不要停在那里**：`ENGINE = MergeTree ORDER BY tuple () EMPTY AS SELECT * FROM url(...)` 能在不写一行 DDL 的情况下建表，适合探索；但推断出的 `Nullable(Float64)`、`Nullable(String)` 会成为长期负担。
- **两个数字值得记住**：同一份 2873 万行数据，走远程 `url()` + 推断 schema 是 **203.7 秒**，走本地 `INFILE` + 显式 schema 是 **93.8 秒**。这个对比包含了「远程 vs 本地」的差异，但显式类型的收益是确定的。
- **类型决定能不能用函数**：`time` 是 `String` 时 `toYYYYMM(time)` 无从谈起，声明成 `DateTime` 之后按月聚合才成立；`by` 用 `LowCardinality(String)` 能显著降低重复字符串的存储。
- **`ORDER BY` 就是主键**：`ORDER BY id` 既让点查和范围扫描走稀疏索引，又提高压缩率。文中没有展开稀疏索引原理，但明确建议了入门阅读。
- **格式不是中立的**：Parquet 的类型系统会强迫你把主键变成 `Nullable`（需要 `allow_nullable_key = 1`），导入耗时 314 秒；ndJSON 走 `JSONEachRow` 是 94.5 秒。选格式时要同时考虑上下游生态和 ClickHouse 侧的类型代价。
- **compressed 文件可以直接读**：`file()` / `url()` / `INFILE` 都能按扩展名识别 gzip，不需要先解压，这一点对加载大文件非常实用。
