# ClickHouse 24.9 版本发布

> 原文标题：ClickHouse Release 24.9
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-09
> 发布日期：2024-10-03
> 原文作者：ClickHouse

---

## 核心要点

- 24.9 包含 **23 项新功能、14 项性能优化、76 个 bug 修复**。
- 可刷新物化视图（Refreshable Materialized Views）新增 **`APPEND`** 关键字：`REFRESH EVERY 10 SECOND APPEND TO events_snapshot` 会把新行追加到表尾，而不是整体替换视图内容，适合做时点快照。
- schema 推断现在可以推断出 **`Variant`** 类型，由设置 `input_format_try_infer_variants=1` 开启；同一列在不同行既有数组又有字符串时不再报 `TYPE_MISMATCH`。
- 新增三个分析 JSON 的聚合函数：`distinctJSONPaths`、`distinctJSONPathsAndTypes`、`distinctDynamicTypes`。
- `url` 表函数新增 `_headers` 虚拟列，可直接读取 HTTP 响应头。
- 新增字符串函数 `overlay(str, replacement, offset, length)`，按位置替换字串片段。

## 导读

24.9 是一篇"填坑 + 补齐"型的发布说明：没有架构级新特性，但每个改动都在消除平时的摩擦。最值得注意的是 `Variant` 进入了自动 schema 推断——此前读一份 JSON 字段类型混杂的文件会直接报错，必须先手写 `schema_inference_hints`。其次是可刷新物化视图的 `APPEND` 模式，它把"覆盖式快照"变成"追加式快照"，这两者在时序分析里的用法完全不同。剩下的 JSON 解析函数、`_headers` 虚拟列和 `overlay` 都是小而实用的补充。

---

又过了一个月，又到了新版本发布的时候！

ClickHouse 24.9 包含 **23 项新功能** 🎁 **14 项性能优化** 🛷 **76 个 bug 修复** 🐛

在这个版本里，我们带来了可刷新物化视图的 `APPEND` 子句、`JSON` 数据类型的新函数，以及自动 schema 推断可以返回 `Variant` 类型了。

## 新贡献者

一如既往，我们要特别欢迎 24.9 中所有的新贡献者！ClickHouse 的流行很大程度上归功于社区贡献者的努力。看到社区不断壮大，总是让人心生敬意。

以下是新贡献者的名字：

_1on, Alexey Olshanskiy, Alexis Arnaud, Austin Bruch, Denis Hananein, Dergousov, Gabriel Mendes, Konstantin Smirnov, Kruglov Kirill, Marco Vilas Boas, Matt Woenker, Maxim Dergousov, Michal Tabaszewski, NikBarykin, Oleksandr, Pedro Ferreira, Rodrigo Garcia, Samuel Warfield, Sergey (Finn) Gnezdilov, Tuan Pham Anh, Zhigao Hong, baolin.hbl, gao chuan, haozelong, imddba, kruglov, leonkozlowski, m4xxx1m, marco-vb, megao, mmav, neoman36, okunev, siyuan_

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

<iframe width="768" height="432" src="https://www.youtube.com/embed/ray6wJGCHbs?si=LR9zkciylnIYcb0X" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

你也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/release_24.9)。

## 可刷新物化视图的 APPEND 支持

### 由 Michael Kolupaev 贡献

[可刷新物化视图](https://clickhouse.com/docs/en/materialized-view/refreshable-materialized-view)（Refreshable Materialized Views）是物化视图的实验性版本，它把查询结果存下来，方便之后快速取用。在这个版本中，我们新增了 `APPEND` 功能：不再替换整个视图内容，而是把新行追加到表尾部。

这个特性的用途之一是记录某些值在某一时点的快照。例如，假设我们有一张 `events` 表，数据来自 Redpanda、Kafka 或其他流式数据平台的消息流。

```sql
SELECT *
FROM events
LIMIT 10

Query id: 7662bc39-aaf9-42bd-b6c7-bc94f2881036

┌──────────────────ts─┬─uuid─┬─count─┐
│ 2008-08-06 17:07:19 │ 0eb  │   547 │
│ 2008-08-06 17:07:19 │ 60b  │   148 │
│ 2008-08-06 17:07:19 │ 106  │   750 │
│ 2008-08-06 17:07:19 │ 398  │   875 │
│ 2008-08-06 17:07:19 │ ca0  │   318 │
│ 2008-08-06 17:07:19 │ 6ba  │   105 │
│ 2008-08-06 17:07:19 │ df9  │   422 │
│ 2008-08-06 17:07:19 │ a71  │   991 │
│ 2008-08-06 17:07:19 │ 3a2  │   495 │
│ 2008-08-06 17:07:19 │ 598  │   238 │
└─────────────────────┴──────┴───────┘
```

这份数据集在 `uuid` 列上有 `4096` 个取值，我们可以写下面这条查询找出总计 count 最高的那些：

```sql
SELECT
    uuid,
    sum(count) AS count
FROM events
GROUP BY ALL
ORDER BY count DESC
LIMIT 10

┌─uuid─┬───count─┐
│ c6f  │ 5676468 │
│ 951  │ 5669731 │
│ 6a6  │ 5664552 │
│ b06  │ 5662036 │
│ 0ca  │ 5658580 │
│ 2cd  │ 5657182 │
│ 32a  │ 5656475 │
│ ffe  │ 5653952 │
│ f33  │ 5653783 │
│ c5b  │ 5649936 │
└──────┴─────────┘
```

假设我们想每 10 秒抓一次每个 `uuid` 的 count，存到一张叫 `events_snapshot` 的新表里。`events_snapshot` 的表结构会是这样：

```sql
CREATE TABLE events_snapshot (
    ts DateTime32,
    uuid String,
    count UInt64
)
ENGINE = MergeTree
ORDER BY uuid;
```

然后我们可以创建一个可刷新物化视图来填充这张表：

```sql
SET allow_experimental_refreshable_materialized_view=1;

CREATE MATERIALIZED VIEW events_snapshot_mv
REFRESH EVERY 10 SECOND APPEND TO events_snapshot
AS SELECT
    now() AS ts,
    uuid,
    sum(count) AS count
FROM events
GROUP BY ALL;
```

接着就可以查询 `events_snapshot`，得到某个 `uuid` 的 count 随时间的变化：

```sql
SELECT *
FROM events_snapshot
WHERE uuid = 'fff'
ORDER BY ts ASC
FORMAT PrettyCompactMonoBlock

┌──────────────────ts─┬─uuid─┬───count─┐
│ 2024-10-01 16:12:56 │ fff  │ 5424711 │
│ 2024-10-01 16:13:00 │ fff  │ 5424711 │
│ 2024-10-01 16:13:10 │ fff  │ 5424711 │
│ 2024-10-01 16:13:20 │ fff  │ 5424711 │
│ 2024-10-01 16:13:30 │ fff  │ 5674669 │
│ 2024-10-01 16:13:40 │ fff  │ 5947912 │
│ 2024-10-01 16:13:50 │ fff  │ 6203361 │
│ 2024-10-01 16:14:00 │ fff  │ 6501695 │
└─────────────────────┴──────┴─────────┘
```

> 💡 **译注**：`APPEND` 与默认的覆盖行为差别不只是「留不留历史」。覆盖式刷新每次都把视图内容整体替换，语义上等价于「当前状态的物化视图」，存储规模恒等于一次查询结果；`APPEND` 则每轮刷新都新增一批行，存储随刷新次数线性增长，好处是留下了时间维度——像上面那样按 `ts` 排序就能看到 count 的演化曲线。代价也很明显：`REFRESH EVERY 10 SECOND` 意味着一天就是 8640 批数据，长期跑下去必须自己加 TTL 或定期清理，否则表会无界膨胀。

## schema 推断中的 Variant 类型

### 由 Shaun Struwig 贡献

ClickHouse 现在支持在 schema 推断中自动使用 `Variant` 数据类型。该特性默认关闭，通过设置 `input_format_try_infer_variants` 开启。

看看读取下面这个文件时它是怎么工作的：

_data1.json_
```json
{"id": [1], "name": "Mark"}
{"id": "agerty", "name": "Dale"}
```

`id` 字段在第一行是整数数组，第二行是字符串。我们查询这个文件并返回 `id` 列的类型：

```sql
select *, toTypeName(id)
FROM file('data1.json')
SETTINGS input_format_try_infer_variants=1;

┌─id─────┬─name─┬─toTypeName(id)──────────────────────────┐
│ [1]    │ Mark │ Variant(Array(Nullable(Int64)), String) │
│ agerty │ Dale │ Variant(Array(Nullable(Int64)), String) │
└────────┴──────┴─────────────────────────────────────────┘
```

如果在不设置 `input_format_try_infer_variants=1` 的情况下执行这条查询，我们会看到下面这样的错误：

```text
Received exception:
Code: 636. DB::Exception: The table structure cannot be extracted from a JSON format file. Error:
Code: 53. DB::Exception: Automatically defined type String for column 'id' in row 1 differs from type defined by previous rows: Array(Int64). You can specify the type for this column using setting schema_inference_hints. (TYPE_MISMATCH) (version 24.9.1.3278 (official build)).
You can specify the structure manually: (in file/path/to/24.9/data1.json). (CANNOT_EXTRACT_TABLE_STRUCTURE)
```

请记住，`Variant` 数据类型不会在你希望（甚至预期）的地方总被推断出来。例如，如果 `id` 字段的值都能转换成 `String`，那么即使 `Variant` 类型也能被推断，最终推断出的仍是 `String`。下面这个文件就是这种情况：

_data2.json_
```json
{"id": 1, "name": "Mark"}
{"id": "agerty", "name": "Dale"}
{"id": "2021-01-04", "name": "Tom"}
```

如果我们运行下面这条查询：

```sql
select *, toTypeName(id)
FROM file('data2.json')
SETTINGS input_format_try_infer_variants=1;

┌─id─────────┬─name─┬─toTypeName(id)───┐
│ 1          │ Mark │ Nullable(String) │
│ agerty     │ Dale │ Nullable(String) │
│ 2021-01-04 │ Tom  │ Nullable(String) │
└────────────┴──────┴──────────────────┘
```

`id` 列被推断为 `Nullable(String)`，因为每个值都能转成字符串。你仍然可以让它把 `id` 列推断为 `Variant`，但需要提供提示：

```sql
SET allow_experimental_variant_type=1;

SELECT *, toTypeName(id)
FROM  file('data2.json')
SETTINGS schema_inference_hints='id Variant(String, Int64, Date)';

┌─id─────────┬─name─┬─toTypeName(id)───────────────┐
│ 1          │ Mark │ Variant(Date, Int64, String) │
│ agerty     │ Dale │ Variant(Date, Int64, String) │
│ 2021-01-04 │ Tom  │ Variant(Date, Int64, String) │
└────────────┴──────┴──────────────────────────────┘
```

## 分析 JSON 的聚合函数

### 由 Pavel Kruglov 贡献

在 [24.8 的发布说明](https://clickhouse.com/blog/clickhouse-release-24-08)中，我们了解了新的 `JSON` 数据类型。这个版本带来了更多用于操作 `JSON` 和 `Dynamic` 类型数据的函数。看看在下面这份样例数据集上怎么用它们：

_data3.json_
```json
{"id": 1, "name": "Mark"}
{"id": "agerty", "name": "Dale"}
{"id": "2021-01-04", "name": "Tom"}
{"id": ["1", 2, "3"], "name": "Alexey", "location": "Netherlands"}
```

我们有 [`distinctJSONPaths`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/distinctjsonpaths) 函数，它返回去重后的 JSON 路径。

```sql
SELECT distinctJSONPaths(json)
FROM file('data3.json', JSONAsObject)
FORMAT Vertical;

Row 1:
──────
distinctJSONPaths(json): ['id','location','location.city','location.country','name']
```

如果你还想返回类型，`distinctJSONPathsAndTypes` 可以做到：

```sql
SELECT distinctJSONPathsAndTypes(json)
FROM file('data3.json', JSONAsObject)
FORMAT Vertical;

Row 1:
──────
distinctJSONPathsAndTypes(json): {'id':['Array(Nullable(String))','Int64','String'],'location':['String'],'location.city':['String'],'location.country':['String'],'name':['String']}
```

最后还有 [`distinctDynamicTypes`](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/distinctdynamictypes)，它返回 `Dynamic` 列中的去重类型。

```sql
SELECT distinctDynamicTypes(json.id)
FROM file('data3.json', JSONAsObject)
FORMAT Vertical

Row 1:
──────
distinctDynamicTypes(json.id): ['Array(Nullable(String))','Int64','String']
```

## URL 引擎的 _headers 列

### 由 Flynn 贡献

查询 `url` 表函数时，你现在可以通过 `_headers` 虚拟列访问响应头：

```sql
SELECT _headers
FROM url(
'https://en.wikipedia.org/w/api.php?action=query&list=recentchanges&rcprop=title%7Cids%7Csizes%7Cflags%7Cuser%7Cuserid%7Ctimestamp&format=json&rcdir=newer'
)
LIMIT 1
FORMAT Vertical;


Row 1:
──────
_headers: {'accept-ranges':'bytes','age':'0','cache-control':'private, must-revalidate, max-age=0','content-disposition':'inline; filename=api-result.json','content-type':'application/json; charset=utf-8','date':'Tue, 01 Oct 2024 15:32:59 GMT','nel':'{ "report_to": "wm_nel", "max_age": 604800, "failure_fraction": 0.05, "success_fraction": 0.0}','report-to':'{ "group": "wm_nel", "max_age": 604800, "endpoints": [{ "url": "https://intake-logging.wikimedia.org/v1/events?stream=w3c.reportingapi.network_error&schema_uri=/w3c/reportingapi/network_error/1.0.0" }] }','server':'mw-api-ext.codfw.main-54d5bc66d9-98km5','server-timing':'cache;desc="pass", host;desc="cp3067"','set-cookie':'WMF-Last-Access=01-Oct-2024;Path=/;HttpOnly;secure;Expires=Sat, 02 Nov 2024 12:00:00 GMT','strict-transport-security':'max-age=106384710; includeSubDomains; preload','transfer-encoding':'chunked','vary':'Accept-Encoding,Treat-as-Untrusted,X-Forwarded-Proto,Cookie,Authorization','x-cache':'cp3067 miss, cp3067 pass','x-cache-status':'pass','x-client-ip':'82.35.72.115','x-content-type-options':'nosniff','x-frame-options':'DENY'}
```

## overlay 函数

如果你需要用一个字符串片段替换另一个，现在有了 `overlay` 函数就简单多了。你提供原始字符串、替换字符串，以及替换从哪个索引开始、要替换掉多少个字符。

我们可以用这个函数来确保所有人都知道 [chDB](https://clickhouse.com/docs/en/chdb) 同样很酷！

```sql
SELECT overlay('ClickHouse is cool', 'and chDB are', 12, 2) AS res

┌─res──────────────────────────┐
│ ClickHouse and chDB are cool │
└──────────────────────────────┘
```

> 💡 **译注**：`overlay` 的第 3、4 个参数是「1 起始的偏移」和「要替换的字符数」，这与多数语言里 `substr(s, start, length)` 的直觉一致，但和 `replace(s, from, to)` 的「匹配子串」语义完全不同——上面例子替换的不是 `is` 这两个字母的匹配，而是第 12 位开始的两个字符，恰好也是 `is`。写错参数会出现"看似能跑、结果错位"的情况，尤其在多字节字符（中文）上，ClickHouse 的偏移按字符而非字节计算，比按字节切的实现更安全。

---

## 总结

- **`APPEND` 把可刷新物化视图从「状态快照」变成「时间序列快照」**：存储随刷新轮次线性增长，高频刷新（10 秒级）必须配 TTL 或定期清理。
- **`Variant` 推断是尽力而为**：只有当各行的类型无法统一到某个「更宽的」公共类型时才会推断出 `Variant`；全部可转 `String` 时仍然会给 `Nullable(String)`，需要 `schema_inference_hints` 显式指定。
- **打开 `input_format_try_infer_variants` 后仍要给 `Variant` 本身开实验开关**（`allow_experimental_variant_type`），两个开关是独立的。
- **JSON 分析三件套的用途不同**：`distinctJSONPaths` 看有哪些路径（排查 schema 漂移）、`distinctJSONPathsAndTypes` 看每个路径出现过哪些类型（判断要不要加类型提示）、`distinctDynamicTypes` 只看 `Dynamic` 列的取值类型分布。
- **`_headers` 让 `url` 表函数可用于调试和条件判断**，比如检查 `content-type` 或缓存命中状态，不必再跳出 SQL 用 `curl`。
- 24.9 仍是常规版本（非 LTS），适合尝鲜与测试；要长期支持请留在 24.8 LTS。
