# pg_clickhouse 与 chdb 更新：编码、嵌套与类型

> 原文标题：pg_clickhouse & chdb updates: Encoding, nesting, and types
> 原文链接：https://clickhouse.com/blog/pg_clickhouse-chdb
> 发布日期：2026-09-30

---

## 核心要点

- [pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) v0.11.0 与 [chdb 扩展](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/) v0.1.2 已发布在 GitHub 与 PGXN，主线仍是跨库兼容，多数改动来自 header-only 的 C 库 [clickhouse-c](https://github.com/serprex/clickhouse-c) 与 [pg-clickhouse-c](https://github.com/ClickHouse/pg-clickhouse-c/)。
- 新增 foreign server 选项 `check_encoding`，四档取值 `fail`（默认）/`remove`/`replace`/`truncate`；在 UTF-8 数据库里 `replace` 会用 Unicode 替换字符 `�` 顶掉非法字节，其他编码下等同 `remove`。
- ClickHouse 的整套 `Interval*` 类型（从 `IntervalNanosecond` 到 `IntervalYear`）首次可以导入成 Postgres 的 `interval` 列，也可以选择映射为 `bigint`；`start_at + duration < date_trunc(...)` 这类表达式能整体下推到 ClickHouse。
- ClickHouse 25.3+ 的参数化 JSON 列此前无法导入，v0.11.0 起直接映射成 `jsonb`（或 `json`），于是 `ORDER BY data ->> 'name'` 不再报错，而是正确下推。
- `flatten_nested=0` 的 Nested 列现在有两种映射：默认映射为二维文本数组 `text[][]`，或按字段顺序、类型、命名完全对齐的自定义 composite type 数组，后者的类型信息不会丢。
- 附带变更：`clickhouse_raw_query()` 被移除（改用 `clickhouse_query()` 读行、`CALL clickhouse_perform()` 执行无返回语句）；放弃 PostgreSQL 13；社区贡献补上了 `sha224()`/`sha256()`/`sha384()`/`sha512()` 的下推。

## 导读

这是一篇版本更新说明，只挑了 v0.11.0 / v0.1.2 里的三个改动细讲：字符编码校验、interval 类型、以及对 JSON 与 Nested 嵌套结构的支持。三个改动的共同线索是「Postgres 与 ClickHouse 语义不一致的地方，该由谁来兜」——报错、删字节、替换、还是截断，作者把选择权留给了 `check_encoding` 配置。读完之后你会知道哪些旧表会因为新的编码校验而突然报错、`flatten_nested=0` 的两种映射各自丢什么，以及 `clickhouse_raw_query()` 的用户该往哪迁。

---

GitHub 与 PGXN 上现在可以拿到 [pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) v0.11.0 与 [chdb 扩展](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/) v0.1.2，它们延续了我们对跨数据库兼容性的执着。这轮改进里有不少来自我们的 header-only C 库：[clickhouse-c](https://github.com/serprex/clickhouse-c) 与 [pg-clickhouse-c](https://github.com/ClickHouse/pg-clickhouse-c/)。下面只挑其中三个改动来看看。

## 字符编码这档事 {#what_a_character}

先说字符编码。在给 [chdb 扩展那篇文章](https://clickhouse.com/blog/introducing-chdb-postgres)做基准测试的过程中，我发现 [pg-clickhouse-c](https://github.com/ClickHouse/pg-clickhouse-c/) 并没有校验 text 列上的字符编码。我的同事 [Philip](https://clickhouse.com/authors/philip-dube) 很快给这个库打了补丁：只要任何文本类或 JSON 类[^json]类型中含有违反数据库编码的字节，就抛出异常。

这个修复在 [chdb v0.1.1](https://pgxn.org/dist/chdb/0.1.1/) 里已经发布，但我们把 pg_clickhouse 这边推迟了一点，免得那些已有 foreign table 正在读取非法编码数据的用户突然报错。[pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) v0.11.0 新增了一个 [foreign server](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/reference#create-server) 选项 `check_encoding`，用来提供编码错误的处理方式。可选值有：

*   `fail`（默认）：抛出错误
*   `remove`：删除非法字节
*   `replace`：在 UTF-8 编码下，把非法字节替换为 Unicode 替换字符（`�`）；其他编码下等同于 `remove`
*   `truncate`：在第一个非法字节处截断文本

[chdb_hook](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook) v0.1.2 为它的 [COPY](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook#copy-overloading) 与 [CREATE TABLE](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook#create-table-overloading) 命令提供了同一个选项。两者都能让你处理掉这样的错误：

```shell
ERROR:  invalid byte sequence for encoding "UTF8": 0x81
```

改一下 pg_clickhouse 的 server 配置 `check_encoding` 就能消掉这些错误。可读性最好的方案是 `replace`：

```sql
ALTER SERVER ch_server_name OPTIONS (ADD check_encoding 'replace');
```

对 chdb_hook，则把它作为 [COPY](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook#copy-overloading) 或 [CREATE TABLE](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook#create-table-overloading) 的选项传入：

```sql
CREATE TABLE logs () WITH (
    copy_from      = 's3://chdb-lakedata-public/logs/logs-2026-08-26.csv',
    format         = 'CSVWithNames',
    check_encoding = 'replace'
);
```

对于 UTF-8 编码的数据库，非法字节会被替换成 `�`：

```shell
try=# SELECT * FROM ch_table ORDER BY id;
 id |   name
----+---------
  1 | Barrack
  2 | Ale�y
  3 | Leopold
  4 | An�n�e
```

对于其他数据库编码，出问题的字符会被直接删掉：

```shell
try=# SELECT * FROM ch_table ORDER BY id;
 id |   name
----+---------
  1 | Barrack
  2 | Aley
  3 | Leopold
  4 | Ann
```

反过来说，如果你需要保留字节级兼容，就得把出问题的列映射成 `bytea`：

```sql
ALTER FOREIGN TABLE ch_table ALTER name TYPE bytea;
```

这样会原样保留逐字节的二进制数据：

```shell
try=# SELECT * FROM ch_table ORDER BY id;
id |      name
----+------------------
  1 | \x4261727261636b
  2 | \x416c650079
  3 | \x4c656f706f6c64
  4 | \x416e006e8165
(4 rows)
```

但要注意，这些列再转成 text 就会失败。

> 💡 **译注**：这里的关键不是「哪个选项更好看」，而是**错误该在哪一层被发现**。驱动层校验编码，意味着非法字节永远进不了 Postgres 的 text 表示；一旦用 `bytea` 绕过，你保住的是字节，失去的是「这列是字符串」这个语义，后续任何 `::text`、`length()`、比较都会失败。所以 `check_encoding` 的默认值必须是 `fail`——静默丢字节和静默替换字符都会让数据悄悄失真，只有先报错，用户才有机会选择自己承担哪种后果。

## 区间类型 {#intervalid}

ClickHouse 支持一整套[区间类型](https://clickhouse.com/docs/reference/data-types/special-data-types/interval)：`IntervalNanosecond`、`IntervalHour`、`IntervalDay`、`IntervalYear`，以及中间的所有粒度。在之前的版本里，pg_clickhouse 不支持这些类型；尝试[导入](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/reference#import-foreign-schema)一个用到它们的 ClickHouse 表会直接报错。

现在不会了。[pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) v0.11.0 与 [chdb_hook](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook) 0.1.2 会把这类类型导入为 Postgres 的 `interval` 列。比如有一个 ClickHouse 表用了 `IntervalMillisecond`，就像下面这个 `duration` 列：

```sql
CREATE TABLE logs (
    req_id    Int64                NOT NULL,
    start_at  DateTime64(6, 'UTC') NOT NULL,
    duration  IntervalMillisecond  NOT NULL,
    resource  Text                 NOT NULL,
    method    Enum8('GET' = 1, 'HEAD', 'POST', 'PUT', 'DELETE', 'PATCH') NOT NULL,
    node_id   Int64                NOT NULL,
    response  Int32                NOT NULL
) ENGINE = MergeTree
  ORDER BY start_at;
```

导入时，pg_clickhouse 会创建一张带 `duration interval` 列的表：

| Column  |            Type             | Nullable |
| --- | --- | --- |
| req_id   | bigint                      | not null |
| start_at | timestamp(6) with time zone | not null |
| duration | interval                    | not null |
| resource | text                        | not null |
| method   | text                        | not null |
| node_id  | bigint                      | not null |
| response | integer                     | not null |

当然，下推也照常工作。假设你想统计昨天结束之前*完成*的所有事务，只要把 duration 加到起始时间上：

```shell
try=# EXPLAIN (VERBOSE, COSTS OFF)
 SELECT COUNT(*)
   FROM logs
  WHERE start_at + duration < date_trunc('day', now());
                                                QUERY PLAN
-----------------------------------------------------------------------------------------------------------
 Foreign Scan
   Output: (count(*))
   Relations: Aggregate on (logs)
   Remote SQL: SELECT count(*) FROM "default".logs WHERE (((start_at + duration) < toStartOfDay(now64())))
(4 rows)
```

`EXPLAIN (VERBOSE)` 的输出显示了真正在 ClickHouse 上执行的远程查询，可以清楚看到 `start_at + duration` 被下推给 ClickHouse 执行（当然，还有 `COUNT()` 聚合[^ival_agg]）。

同样的模式也适用于 [chdb_hook](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook) v0.1.2：它会把 chDB 的[区间类型](https://clickhouse.com/docs/reference/data-types/special-data-types/interval)导入为 Postgres 的 `interval` 值。两个扩展也都允许把这类类型导入成 `bigint`：只要把 foreign table 或 copy 目标表的那一列声明为 `duration bigint`，剩下的扩展会处理。

## 嵌套的本能 {#nesting_instinct}

pg_clickhouse 的 http 驱动从 v0.1 起就支持 [JSON 类型](https://clickhouse.com/docs/reference/data-types/newjson)，binary 驱动从 v0.3 起支持。不过，虽然它会下推 JSON 属性访问器，例如：

```sql
SELECT * FROM things ORDER BY data ->> 'name';
```

ClickHouse 却会返回错误：

```shell
DB::Exception: Data types Variant/Dynamic are not allowed in ORDER BY keys, because it can lead to unexpected results.
Consider using a subcolumn with a specific data type instead
```

这个错误源于 ClickHouse 对 JSON 对象的实现方式：ClickHouse 在排序时需要知道某个 JSON 属性确实存在。ClickHouse 25.3+ 的参数化子列可以保证属性存在。举个例子：

```sql
CREATE TABLE things (
    id    Int32 NOT NULL,
    data  JSON(
      id      UInt32,
      name    String,
      size    Enum('small', 'medium', 'large'),
      stocked Bool
    ) NOT NULL
) ENGINE = MergeTree PARTITION BY id ORDER BY (id);
```

此前 [pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) 无法导入参数化的 JSON 列，但 v0.11.0（以及 [chdb_hook](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook) v0.1.2）把它直接映射为 jsonb（或 json），现在对某个属性做 `ORDER BY` 可以正确下推了：

```shell
try=# SELECT * FROM things ORDER BY data ->> 'name';
 id |                              data
----+-----------------------------------------------------------------
  4 | {"id": 4, "name": "doodad", "size": "large", "stocked": false}
  3 | {"id": 3, "name": "gizmo", "size": "medium", "stocked": true}
  2 | {"id": 2, "name": "sprocket", "size": "small", "stocked": true}
  1 | {"id": 1, "name": "widget", "size": "large", "stocked": true}
(4 rows)
```

同样地，[pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) v0.11.0 与 [chdb_hook](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook) v0.1.2 也改进了对未展平[嵌套类型](https://clickhouse.com/docs/reference/data-types/nested-data-structures)的支持，比如这个例子：

```sql
CREATE TABLE visits(
    visit_id  UInt64,
    user_id   UInt64,
    goals     Nested(
        serial    UInt32,
        order_id  String
    )
) ENGINE = MergeTree ORDER BY visit_id SETTINGS flatten_nested = 0;
```

[`flatten_nested=0`](https://clickhouse.com/docs/reference/settings/session-settings/other#flatten_nested) 让 ClickHouse 只创建一个 `goals` 列，其格式为 `Tuple(serial UInt32, order_id String)` 的数组（而不是给每个字段各建一个数组列）。此前两个扩展都不支持这种结构。现在它们提供两种映射。

默认情况下，[IMPORT FOREIGN SCHEMA](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/reference#import-foreign-schema) 以及 [chdb_hook](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook) 的 [COPY](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook#copy-overloading) 与 [CREATE TABLE](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook#create-table-overloading) 命令会把未展平的 Nested 列映射成二维文本数组：

|  Column  |     Type      |
| -------- | ------------- |
| visit_id | numeric(20,0) |
| user_id  | numeric(20,0) |
| goals    | text[][]      |

这会把 Nested 值中的每一项映射成一个数组，数组里是各类型对应的文本表示：

```shell
try=# SELECT * FROM nest_bin.visits WHERE visit_id < 3 ORDER BY visit_id;
 visit_id | user_id |      goals
----------+---------+-----------------
        1 |       1 | {{1,xx},{2,yy}}
(1 row)
```

`goals` 数组包含两个数组，每个数组里有两个文本值，第一个对应 `serial`，第二个对应 `order_id`。这种结构保住了数据，代价是丢了类型信息——不过在 pg_clickhouse 表上执行 INSERT 时，扩展会在写入 ClickHouse 之前正确转换类型：

```sql
INSERT INTO visits
VALUES (2, 2, ARRAY[ ['3', 'aa'], ['4', 'bb'] ]);
```

但我们能做得更好。[pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) v0.11.0 还允许把 Nested 值映射到自定义的 [composite type](https://www.postgresql.org/docs/current/rowtypes.html)，前提是字段顺序、类型和命名完全对齐。给定 `goals` 上的 Nested 类型定义：

```shell
Tuple(serial UInt32, order_id String)
```

我们可以创建一个名字与类型都对应的类型，再把它塞进 foreign table：

```sql
CREATE TYPE goal_type AS (serial bigint, order_id text);
ALTER FOREIGN TABLE visits ALTER goals TYPE goal_type[];
```

现在 Nested 里的元组会翻译成这个 composite type：

```shell
try=# SELECT * FROM nest_bin.visits WHERE visit_id < 3 ORDER BY visit_id;
 visit_id | user_id |        goals
----------+---------+---------------------
        1 |       1 | {"(1,xx)","(2,yy)"}
        2 |       2 | {"(3,aa)","(4,bb)"}
```

自然，也能用这个格式插入数据：

```sql
INSERT INTO visits
VALUES (3, 3, ARRAY[row(5, 'jj'), row(6, 'zz')]::goal_type[]);
```

同样的模式适用于 [chdb_hook](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/chdb_hook) v0.1.2：处理从 ClickHouse 或 chDB 导出的嵌套数据时，Postgres 目标表既可以用多维值数组，也可以用结构合适的 composite type 数组：

```sql
CREATE TYPE event_status AS ENUM ('new', 'done');
CREATE TYPE event_point AS (x integer, y integer);
CREATE TYPE event_label AS (key text, value bigint);
CREATE TYPE event_item AS (id integer, name text);

CREATE TABLE events (
    status event_status,
    point  event_point,
    labels event_label[],
    items  event_item[]
);
```

然后在 `COPY` 查询里用对应的类型定义（或者干脆依赖某个 `*WithNamesAndTypes` 格式）来导入数据。

```sql
COPY events FROM 's3://chdb-lakedata-public/examples/events.parquet' (
    structure $$
        status Enum8('new' = 1, 'done' = 2),
        point  Tuple(Int32, Int32),
        labels Map(String, Int64),
        items  Array(Tuple(id Int32, name String))
    $$
);
```

这里我们对嵌套类型用了 `Array()`；如果数据是从 ClickHouse 以未展平（[`flatten_nested=0`](https://clickhouse.com/docs/reference/settings/session-settings/other#flatten_nested)）结构导出的，那就可以改用 `Nested`：

```sql
COPY events FROM 's3://chdb-lakedata-public/examples/events.parquet' (
    structure $$
        status Enum8('new' = 1, 'done' = 2),
        point  Tuple(Int32, Int32),
        labels Map(String, Int64),
        items  Nested(id Int32, name String)
    $$
);
```

## 零碎改动 {#odds_and_ends}

[pg_clickhouse](https://clickhouse.com/docs/products/managed-postgres/extensions/pg_clickhouse/) v0.11.0 还带了若干值得一提的改进：

*   眼尖的读者大概已经注意到，除了[区间类型映射](#intervalid)，大整数类型现在也映射到合适的 Postgres numeric，另外还有一批 ClickHouse 数据类型映射到了对应的 Postgres 类型：

    |   ClickHouse    |  PostgreSQL   |
    |---------------- | ------------- |
    | Int128          | numeric(39,0) |
    | Int256          | numeric(77,0) |
    | UInt64          | numeric(20,0) |
    | UInt128         | numeric(39,0) |
    | UInt256         | numeric(78,0) |
    | BFloat16        | float4        |
    | Time            | time          |
    | Time64(P)       | time          |
    | Tuple(...)      | text[]        |
    | Map(K,V)        | text[][]      |
    | LineString      | path          |
    | MultiLineString | path[]        |
    | MultiPolygon    | polygon[][]   |
    | Point           | point         |
    | Ring            | polygon       |
    | Polygon         | polygon[]     |

    同样的映射也适用于 [chdb 扩展](https://clickhouse.com/docs/products/managed-postgres/extensions/chdb/) v0.1.2。

*   最初的 `clickhouse_raw_query()` 函数（在 v0.10.0 里已标记废弃）已被移除。请更新你的代码：读行用 `clickhouse_query(server, sql)`，执行不返回结果的语句用 `CALL clickhouse_perform(server, sql)`。

*   这个版本放弃了对 PostgreSQL 13 的支持，Postgres 社区自 2025 年 9 月起就不再维护它了。

*   一个[社区贡献](https://github.com/ClickHouse/pg_clickhouse/pull/360)为 PostgreSQL 的 `sha224()`、`sha256()`、`sha384()`、`sha512()` 函数加上了下推，同时也支持 [pgcrypto](https://www.postgresql.org/docs/current/pgcrypto.html) 扩展里 `digest()` 函数在算法为常量时的那类调用。

完整的 [pg_clickhouse 变更](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.0)与 [chdb 变更](https://github.com/ClickHouse/pg_chdb/releases/tag/v0.1.2)（包括 bug 修复）见发布页，细节更多。然后从老地方把它们装起来。pg_clickhouse：

*   [PGXN](https://pgxn.org/dist/pg_clickhouse/)
*   [GitHub](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.11.0)
*   [Docker](https://github.com/ClickHouse/pg_clickhouse/pkgs/container/pg_clickhouse)

chdb 扩展：

*   [PGXN](https://pgxn.org/dist/chdb/)
*   [GitHub](https://github.com/ClickHouse/pg_chdb/releases/tag/v0.1.2)

[^json]: 当然，JSON 按定义就是[偏好 UTF-8](https://www.rfc-editor.org/info/rfc7159/#section-8.1) 的——除非它不是。而 [Postgres 里的 JSON 数据](https://www.postgresql.org/docs/current/datatype-json.html)必须始终使用数据库编码。

[^ival_agg]: 遗憾的是，ClickHouse 的区间类型目前还不支持聚合本身，所以 `avg(duration)` 这样的写法会失败。不过可以留意 26.10 里对 [`avg`](https://github.com/ClickHouse/ClickHouse/pull/121458) 和 [`sum`](https://github.com/ClickHouse/ClickHouse/pull/121600) 的支持。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2467-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2467)

---

## 总结

- **编码校验是新增的默认行为**：`check_encoding` 默认为 `fail`，所以升级后那些一直在读非法编码数据的旧 foreign table 会立刻报错。要么给 server 加上 `replace`/`remove`/`truncate`，要么把列改成 `bytea`——但 `bytea` 之后转 text 会失败。
- **`replace` 只在 UTF-8 下真的「替换」**：其他编码下它等同于 `remove`，非法字符直接消失。跨编码部署时别指望两边行为一致。
- **interval 支持的价值在下推而不是导入**：能把 `Interval*` 读进来只是第一步，真正省时间的是 `start_at + duration` 这类表达式整体下推；同时注意区间类型本身还不支持聚合，`avg(duration)` 仍会失败。
- **Nested 的两种映射是「保数据」与「保类型」的取舍**：`text[][]` 简单、通用，但一切皆文本；composite type 保住了类型，代价是名字、顺序、类型必须与 ClickHouse 的 `Tuple` 完全对齐，改一个字段名就要重建类型。
- **参数化 JSON 列是解开 `ORDER BY` 的钥匙**：报错不是因为排序不支持，而是 ClickHouse 需要知道属性一定存在；25.3+ 的参数化子列提供了这个保证，导入端把它映射成 jsonb 即可。
- 一句话：这次更新的主题是「把语义差异显式化」——编码、区间、嵌套，都是以前被悄悄糊过去的地方。
