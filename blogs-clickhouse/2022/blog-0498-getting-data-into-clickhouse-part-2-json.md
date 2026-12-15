# 把数据导入 ClickHouse 之二：一次 JSON 绕路

> 原文标题：Getting Data Into ClickHouse - Part 2 - A JSON detour
> 原文链接：https://clickhouse.com/blog/getting-data-into-clickhouse-part-2-json
> 发布日期：2022-09-01
> 原文作者：Dale McDiarmid

---

## 核心要点

- ClickHouse 22.8 引入的 `JSON` 数据类型（即 `Object('JSON')` 的缩写）让表结构可以只声明一个列，其余子列由数据自动推断、自动创建，代价是需要 `SET allow_experimental_object_type = 1` 且**仍属实验特性，不可用于生产**。
- 内部表示并不神秘：`DESCRIBE ... SETTINGS describe_extend_object_types = 1` 显示 `JSON` 列底层就是 `Tuple(by String, dead Int8, ..., kids Array(Int32), ...)`，即 Tuple + Array + Nested 的组合。
- 动态 schema 换来的是无法用子列做主键、也无法给子列指定 codec。作者的折中方案是**把稳定的字段显式声明成普通列**，只把易变的字段留在 `JSON` 里，从而恢复 `ORDER BY (time, type)`。
- 这个折中在示例里把同一条查询从 **2.626 秒**（`ORDER BY tuple()`）降到 **0.742 秒**，扫描行数从 2874 万降到 793 万。
- 类型推断按观测到的最小位宽选型，新数据到来时会**静默升级**：`likes` 从 `Int8` 变成 `Int32`；但只要出现一条脏数据把字段写成字符串，整列就会变成 `String`，依赖数值的查询会直接失效。

## 导读

Hacker News 数据集本来就是以 JSON 分发的，所以作者干脆用这 2874 万行数据做一次绕路实验：ClickHouse 的 `JSON` 类型到底能替你省掉多少建表工作，又会在哪里让你付出代价。阅读下面的内容你能看到 `JSONEachRow`、`JSONAsObject`、`JSONAsString` 三种读法的区别，看到 `JSON` 列被展开成 Tuple 之后究竟长什么样，以及为什么「把确定结构抽出来做普通列」是当时唯一能同时拿到动态 schema 和主键的方案。最后那段关于类型静默升级的坑，对任何打算把日志原样灌进 ClickHouse 的人来说都是必读的。

---

![train](https://clickhouse.com/uploads/large_train_g63180fbf5_1920_3325f12d5d.jpg)

本篇是「把数据导入 ClickHouse」系列的一部分：

- [把数据导入 ClickHouse 之一](https://clickhouse.com/blog/getting-data-into-clickhouse-part-1)
- [把数据导入 ClickHouse 之三：使用 S3](https://clickhouse.com/blog/getting-data-into-clickhouse-part-3-s3)

本文继续「把数据导入 ClickHouse」这个系列。在上一篇里，我们演示了加载 Hacker News 数据集的基础操作。除了向刚入门的用户展示 schema 推断的威力，我们也强调了为了高效查询执行而显式定义 schema 的必要性。在深入 schema 优化和主键选择这些更复杂的话题之前，我们先利用 Hacker News 数据集以 JSON 分发这个事实，做一次小小的绕路，探索 ClickHouse 最近加入的 JSON 能力。

JSON 文件格式因为既可读、又自描述，已经成为编码结构化日志等数据集的通用格式。ClickHouse 也日渐成为分析以 JSON 编码的日志与事件时流行的数据存储。JSON 数据类型在已有 JSON 能力之上更进一步：允许从数据中自动推断并创建列，也就是说，除了把一个列声明为 `JSON`，你不需要做任何额外声明。这使 ClickHouse 能够应对那些列不断新增、删除的动态 schema。在本文中，我们通过 Hacker News 数据集来演示这些能力。

虽然下面的示例是在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 上执行的，但所有命令同样适用于跑在任何一台能上网的普通笔记本上的自管理 ClickHouse 集群。我们的客户端跑在一台 [c5ad.4xlarge](https://aws.amazon.com/ec2/instance-types/c5/) 上，16 核、32GB 内存。

截至 22.8 版本，JSON 数据类型在 ClickHouse 中仍是实验性的。因此该特性尚不可用于生产环境。我们鼓励用户进行实验并提供反馈，以推动它走向生产可用。

## 下载

我们的所有示例都通过 `url` 函数直接访问文件，不需要用户显式下载数据集。不过好奇心更强的读者可以从这里下载 JSON 版本的数据集。压缩后 4.9GB、2874 万行，下载大约需要 5–10 分钟。

## 读取 JSON

我们的 Hacker News 数据实际上是 ndjson，每行一个 JSON 记录。这等价于 ClickHouse 的 `JSONEachRow` 格式。用 `DESCRIBE` 命令，我们可以在采样一行之前先看看 schema 推断给每列分配了什么类型。

```
DESCRIBE TABLE url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.json.gz', 'JSONEachRow');

┌─name────────┬─type─────────────────────|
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
└─────────────┴──────────────────────────|
```

```
SELECT *
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.json.gz', JSONEachRow)
LIMIT 1
FORMAT Vertical;

Row 1:
──────
id:          11132929
deleted:     0
type:        story
by:          brakmic
time:        2016-02-19 11:40:55
text:
dead:        1
parent:      0
poll:        0
kids:        [11133170]
url:         https://www.washingtonpost.com/news/morning-mix/wp/2016/02/18/s-f-tech-bro-writes-open-letter-to-mayor-i-shouldnt-have-to-see-the-pain-struggle-and-despair-of-homeless-people/
score:       3
title:       SF ‘tech bro’ writes to mayor: ‘I shouldn’t have to see the despair of homeless’
parts:       []
descendants: 0
```

读过本系列[上一篇博客](https://clickhouse.com/blog/getting-data-into-clickhouse-part-1)的读者会注意到，这和我们的 CSV 示例并没有本质区别——每一列都由 schema 推断分配了类型。虽然我们是按 JSON 在读数据，但并没有把它当作一个 JSON 对象来对待。要做到这一点，我们得引入 `JSONAsObject` 格式。

```
DESCRIBE TABLE url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.json.gz', 'JSONAsObject', 'post JSON');

┌─name──┬─type───────────|
│ post │ Object('json')  │
└───────┴────────────────┴
```

```
SELECT *
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.json.gz', 'JSONAsObject', 'post JSON')
LIMIT 1
FORMAT JSONEachRow;

{"post":{"by":"brakmic","dead":1,"deleted":0,"descendants":0,"id":11132929,"kids":[11133170],"parent":0,"poll":0,"score":3,"text":"","time":"2016-02-19 11:40:55","title":"SF ‘tech bro’ writes to mayor: ‘I shouldn’t have to see the despair of homeless’","type":"story",
"url":"https:\/\/www.washingtonpost.com\/news\/morning-mix\/wp\/2016\/02\/18\/s-f-tech-bro-writes-open-letter-to-mayor-i-shouldnt-have-to-see-the-pain-struggle-and-despair-of-homeless-people\/"}}

1 row in set. Elapsed: 3.456 sec.
```

这里我们需要为 JSON 指定一个目标字段，本例中是 `post`。注意我们还可以通过复用 `JSONEachRow` 格式，要求把输出也以 JSON 返回。关键观察是：`post` 列被赋予了新类型 `Object('json')`。

{{< figure src="/images/posts/clickhouse/blog-0498-getting-data-into-clickhouse-part-2-json/01-flow.svg" caption="同一份 ndjson 的两种读法：JSONEachRow 按字段拆成物理列、类型在读取时固定；JSONAsObject 把整行留成一个 Object('json')，子列随数据出现而自动创建。" >}}

## 以对象方式处理 JSON

上面我们引入了 `Object('json')` 类型来表示一行 JSON。假设我们把 Hacker News 的每一行都映射到这个类型，schema 定义就变得微不足道了。这才是这个类型真正的威力：数据现在被当作半结构化数据处理，任何子列都会被自动创建，其类型从数据中推断出来。

```
DROP TABLE IF EXISTS hackernews;

SET allow_experimental_object_type = 1;

CREATE TABLE hackernews
(
   `post` JSON
)
ENGINE = MergeTree
ORDER BY tuple();
```

这里有几个重要观察。我们用 `JSON` 类型作为 `Object('JSON')` 的缩写——未来我们可能会在 JSON 之外增加更多 Object 表示。其次，由于该类型是实验性的，我们必须设置 `allow_experimental_object_type = 1` 才能使用它。最后，注意我们无法把 `post` 的任何子列用作主键，因此把 `ORDER BY` 定义成了 `tuple()`，也就是没有主键。这个限制我们稍后处理。

表建好之后，插入就变得很简单。

```
INSERT INTO hackernews SELECT post
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.json.gz', 'JSONAsObject', 'post JSON')

0 rows in set. Elapsed: 214.846 sec. Processed 28.74 million rows, 13.42 GB (133.76 thousand rows/s., 62.46 MB/s.)
```

查询单行可以让我们看清 JSON 在 ClickHouse 内部是如何表示的。

```
SELECT *
FROM hackernews
LIMIT 1
FORMAT Vertical

Row 1:
──────
post: ('brakmic',1,0,0,11132929,[11133170],0,[],0,3,'','2016-02-19 11:40:55','SF ‘tech bro’ writes to mayor: ‘I shouldn’t have to see the despair of homeless’','story','https://www.washingtonpost.com/news/morning-mix/wp/2016/02/18/s-f-tech-bro-writes-open-letter-to-mayor-i-shouldnt-have-to-see-the-pain-struggle-and-despair-of-homeless-people/')
```

用 `DESCRIBE` 命令并设置 `describe_extend_object_types=1`，可以确认内部表示用的是 Tuple：

```
DESCRIBE TABLE hackernews
FORMAT Vertical
SETTINGS describe_extend_object_types = 1

Query id: bcbf8c48-82eb-4916-869c-842a32445711

Row 1:
──────
name:               post
type:               Tuple(by String, dead Int8, deleted Int8, descendants Int16, id Int32, kids Array(Int32), parent Int32, parts Array(Int32), poll Int32, score Int16, text String, time String, title String, type String, url String)
```

这个类型不仅通过在底层使用 Tuple、Array 和 Nested 列给出了 JSON 的干净表示，还保证了新列会在数据中出现时被自动创建并推断类型。截至 22.8，类型推断对数值和字符串都有效：数值类型会依据观测到的数据分配尽可能小的位宽。

## 查询 JSON

要在每一行内查询这些列，需要用点号表示法来指定 JSON 中的字段路径。下面我们重复本系列第一篇里的一个查询，统计有多少帖子在讨论 ClickHouse。由于我们的 `time` 列被映射成了 `String`，就不得不在查询时用 [parseDateTimeBestEffort](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions/#parsedatetimebesteffort) 函数来解析它——这会强制一次线性扫描。为了简洁，我们也把结果限制在最近 2 年。

```
SELECT
    toYYYYMM(parseDateTimeBestEffort(post.time)) AS monthYear,
    bar(count(), 0, 120, 20)
FROM hackernews
WHERE (post.type IN ('story', 'comment')) AND ((post.title ILIKE '%ClickHouse%') OR (post.text ILIKE '%ClickHouse%')) AND (monthYear > '201908')
GROUP BY monthYear
ORDER BY monthYear ASC

┌─monthYear─┬─bar(count(), 0, 120, 20)─┐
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

26 rows in set. Elapsed: 2.626 sec. Processed 28.74 million rows, 11.47 GB (10.94 million rows/s., 4.37 GB/s.)
```

## 绕开限制

如上所述，由于 ClickHouse 在建表时并不知道那些潜在的动态列，我们目前无法把 JSON 子列用作主键。出于同样的原因，我们也无法为子列指定 codec。为了绕过这一限制，我们建议用户对行中那些**会变化**的半结构化部分使用 `JSON` 类型，而对那些可以声明可靠结构与类型的部分显式指定列。例如在下面，我们显式定义了 `time` 和 `type` 两列，其余字段交给 `post` 列去捕获。这样一来，我们就可以把这两列定义为主键的组成部分。

```
SET allow_experimental_object_type = 1;

DROP TABLE IF EXISTS hackernews;

CREATE TABLE hackernews
(
   `post` JSON,
   `type` String,
   `time` DateTime
)
ENGINE = MergeTree ORDER BY (time, type);
```

插入数据时我们需要使用 `JSONAsString` 格式，它把每一行当作单个 JSON 字符串来处理。这允许使用 [JSONExtract* ](https://clickhouse.com/docs/en/sql-reference/functions/json-functions/)系列函数来提取特定字段。ClickHouse 的未来版本会支持这些函数配合 `JSONAsObject` 使用。为了清晰起见，我们把 `url` 函数可选的 `post String` 组件也写了出来；如果不写，ClickHouse 会推断出一个名为 `json` 的列。

```
INSERT INTO hackernews SELECT
   post::JSON,
   JSONExtractString(post, 'type') AS type,
   toDateTime(JSONExtractString(post, 'time')) AS time
FROM url('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/hacknernews.json.gz', 'JSONAsString', 'post String')

0 rows in set. Elapsed: 335.605 sec. Processed 28.74 million rows, 16.24 GB (85.63 thousand rows/s., 48.38 MB/s.)
```

重复之前的查询，并针对新的字段名做调整，就能看出把结构化字段单独管理并纳入主键带来的性能收益（注意提速了！）。

```
SELECT
   toYYYYMM(time) AS monthYear,
   bar(count(), 0, 120, 20)
FROM hackernews
WHERE (type IN ('story', 'comment')) AND ((post.title ILIKE '%ClickHouse%') OR (post.text ILIKE '%ClickHouse%')) AND (monthYear > '201908')
GROUP BY monthYear
ORDER BY monthYear ASC

// 为简洁起见省略结果

26 rows in set. Elapsed: 0.742 sec. Processed 7.93 million rows, 3.09 GB (10.69 million rows/s., 4.17 GB/s.)
```

> 💡 **译注**：为什么这里能从 2.6 秒压到 0.7 秒？差别不在 JSON 本身，而在**有没有跳过数据的依据**。第一版的 `time` 藏在 `JSON` 列里，查询必须把 2874 万行的 `post.time` 全部解析成日期才能过滤，等于强制全表线性扫描；第二版把 `time` 提成真正的 `DateTime` 列并放进 `ORDER BY (time, type)`，ClickHouse 的稀疏主键索引就能直接跳过 `monthYear > '201908'` 之外的大部分 granule。扫描行数从 2874 万掉到 793 万、数据量从 11.47 GB 掉到 3.09 GB，比例大致就是这个过滤的选择性。这也是这类「半结构化列 + 关键字段提列」模式的核心动机：**JSON 类型负责接住变化，普通列负责让你能跳过数据**。

## 几个坑

ClickHouse 只能基于它已经见过的数据来推断类型。对数值类型，我们通过分配尽可能小的位宽来尽量降低资源占用（磁盘和内存）。但如果之后来了一个需要更宽位宽的新值，类型会透明地发生变化。举例来说，假设我们的数据有一次更新，Hacker News 新增了等价的功能，于是多了一个 `likes` 列。

如果我们插入一条 2 个赞的评论，这个新列最初会被表示为 `Int8`。

```
INSERT INTO hackernews(post, type, time) FORMAT JSONEachRow {"post":{"by":"zX41ZdbW","id":20684796,"text":"ClickHouse is happy to use multiple cores if the query is heavy enough.","likes":2},"type":"comment","time":"2022-08-12 11:48:08"};
```

```
DESCRIBE TABLE hackernews
FORMAT Vertical
SETTINGS describe_extend_object_types = 1

Query id: c1a80073-b5c3-48c1-aa77-7cef5f3eb2d1

Row 1:
──────
name:               post
type:               Tuple(by String, dead Int8, deleted Int8, descendants Int16, id Int32, kids Array(Int32), likes Int8, parent Int32, parts Array(Int32), poll Int32, score Int16, text String, time String, title String, type String, url String)
default_type:
default_expression:
comment:
codec_expression:
ttl_expression:
```

但是，假设第二条评论收到了几千个赞。

```
INSERT INTO hackernews(post, type, time) FORMAT JSONEachRow {"post":{"by":"dalem","id":1111111,"text":"ClickHouse is just the best OLAP DB ever!!!!!.","likes":2000000},"type":"comment","time":"2022-08-13 11:48:08"};
```

```
DESCRIBE TABLE hackernews
FORMAT Vertical
SETTINGS describe_extend_object_types = 1

Query id: 3056120f-1e7c-4494-b43a-510518c93380

Row 1:
──────
name:               post
type:               Tuple(by String, dead Int8, deleted Int8, descendants Int16, id Int32, kids Array(Int32), likes Int32, parent Int32, parts Array(Int32), poll Int32, score Int16, text String, time String, title String, type String, url String)
default_type:
default_expression:
comment:
codec_expression:
ttl_expression:
```

我们的列已经被透明地映射成了 `UInt32`。

这个行为很少影响查询。但是，如果这个值是以字符串形式发来的（比如因为某一条「脏」文档），它就会透明地把整列转成 `String` 类型。这有可能破坏那些依赖数值的查询。要么勤勤恳恳地清洗数据，要么在 JSON 之外显式声明列来强制类型正确。

## 小结

在本文中，我们探索了如何读取 JSON 数据集以及 JSON 对象类型。我们演示了这个类型的灵活性、它对变化数据的适应能力，也演示了一些限制以及如何绕过它们。在后续文章中，一旦它不再是实验特性，我们会更充分地利用这一能力来解决「把 ClickHouse 当作日志存储」之类的问题。

希望进一步了解 ClickHouse JSON 能力的用户，可以看我们更新过的[文档](https://clickhouse.com/docs/en/guides/developer/working-with-json)，其中描述了处理半结构化数据的几种替代方案。

---

## 总结

- **`JSON` 类型解决的是「schema 会变」，不是「查询要快」**。它让你免去写 DDL，但子列不能进主键、不能设 codec，也就是拿不到 ClickHouse 最核心的性能武器。真正好用的写法是混合：稳定的字段提成普通列，易变的字段留在 `JSON` 里。
- **三种读法对应三种层次**：`JSONEachRow` 把 JSON 当列读（等价于 CSV，最省事但最死板）、`JSONAsObject` 把整行读成一个 `Object('json')`、`JSONAsString` 把整行读成一个字符串以便用 `JSONExtract*` 二次解析。作者用 `JSONAsString` 只是因为在 22.8 版本里 `JSONAsObject` 还不能直接产出显式列的派生值。
- **`JSON` 列的底层就是 Tuple**。`describe_extend_object_types = 1` 是排查 JSON 表结构的第一把工具：只有看到展开后的完整 Tuple 定义，你才知道某个字段此刻到底是 `Int8` 还是已经被撑成 `Int32`。
- **类型静默升级是这条路线上最现实的坑**。数值加宽（`Int8` → `Int32`）通常无害；一条字符串脏数据把整列变成 `String` 则会静默击穿依赖数值语义的查询。对流水线数据，显式列 + 强制类型比事后 debug 便宜得多。
- **22.8 时这套能力有明确的生产禁区**：必须 `SET allow_experimental_object_type = 1`，且官方明说不可用于生产。本文的所有结论都应以这个版本前提来读。
