# 把 ClickHouse 当成流式 HTTP API

> 原文标题：ClickHouse as a streaming HTTP API
> 原文链接：https://clickhouse.com/blog/clickhouse-streaming-http-api
> 发布日期：2026-09-04

---

## 核心要点

- ClickHouse **26.8** 引入 `CREATE HANDLER`，可以用 `URL` / `URL REGEXP` 声明命名 HTTP 端点，支持 `GET`、`POST`、`PUT`、`DELETE`，把「接收 HTTP 参数 → 构造查询 → 返回结果」这一薄层直接下沉进数据库。
- 参数用 `{name:Type}` 语法声明类型（如 `{from:Date}`、`{minimum_price:UInt32}`），可来自 query string、`POST` 表单体，也可以用 `URL REGEXP` 从路径里按正则命名捕获。
- 26.8 新增 `filter`、`select`、`sort`、`order`、`page`、`output_format` 等结果改写设置，让使用者在不改原查询的前提下排序、过滤、分页、换格式；再打开 `http_allow_filters_as_unrecognized_url_parameters=1`，未识别的 URL 参数会被直接当成 `WHERE` 条件（`?price>1000000&date>=2024-01-01`）。
- 响应可以按 framing format 分帧流式返回：`JSONEachPacketString` 或 SSE 的 `EventStream`，同一路响应里同时携带数据、progress、totals、profile events 与异常；SSE 的 `data` 事件因协议面向行且要求 UTF-8，载荷会做 Base64 编码。
- 表本身也能当端点：打开全局 `http_allow_path_requests`，再给用户 `http_allow_table_as_file` 与 `http_allow_database_as_path`，就能用 `/default/uk_price_paid.csv?town=LONDON&sort=-price&limit=3` 直接查，`.csv` 后缀即输出格式。
- handler 没有独立的执行权限：任何能访问 HTTP 服务的人都能请求它的 URL，但查询以认证用户的权限执行；配合 `SQL SECURITY DEFINER` 视图，可以只暴露聚合结果而保留底层表的访问控制。

## 导读

很多团队会在 ClickHouse 前面搭一层薄 API：接 HTTP 参数、拼 SQL、返回 JSON。26.8 之后这层大部分可以被数据库自己吃掉——命名 handler 负责路由和参数绑定，结果改写设置负责排序/过滤/分页/换格式，framing format 负责流式推送进度与数据。这篇文章用英国房价数据集从建表一路做到带鉴权的生产形态 API，中间穿了一遍类型化参数、路径正则、动态过滤、表即端点、SSE 流式响应、`system.query_log` 观测，最后用 `SQL SECURITY DEFINER` 视图解决「只暴露聚合结果、不给原始交易表」的权限难题。读完你能判断自己的场景到底还需不需要那层应用服务。

---

在 ClickHouse 前面放一层薄 API 是很常见的做法：接收 HTTP 参数，构造查询，返回结果。到了 ClickHouse 26.8，其中大部分工作可以直接用命名 HTTP handler、结果改写和 framing 格式来做。

本文会用这些特性，围绕英国房价数据集搭一个流式 HTTP API。如果我们的 API 里含业务逻辑、编排或者应用特有的校验，那仍然需要应用层。但如果它只是暴露受控的 ClickHouse 查询，我们就可以从架构里去掉一层。

## 准备英国房价数据集

[英国房价数据集](https://clickhouse.com/docs/get-started/sample-datasets/uk-price-paid)包含 1995 年以来在英国售出的房产明细。先建表：

```sql
CREATE TABLE uk_price_paid
(
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8(
        'terraced' = 1,
        'semi-detached' = 2,
        'detached' = 3,
        'flat' = 4,
        'other' = 0
    ),
    is_new UInt8,
    duration Enum8(
        'freehold' = 1,
        'leasehold' = 2,
        'unknown' = 0
    ),
    addr1 String,
    addr2 String,
    street LowCardinality(String),
    locality LowCardinality(String),
    town LowCardinality(String),
    district LowCardinality(String),
    county LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, addr1, addr2);
```

源 CSV 没有表头，所以 ClickHouse 的 schema 推断会把列名依次定为 `c1` 到 `c16`。我们在导入数据时就借用这些位置名来转换源字段：

```sql
INSERT INTO uk_price_paid
SELECT
    toUInt32(c2) AS price,
    toDate(c3) AS date,
    splitByChar(' ', c4)[1] AS postcode1,
    splitByChar(' ', c4)[2] AS postcode2,
    transform(
        c5,
        ['T', 'S', 'D', 'F', 'O'],
        ['terraced', 'semi-detached', 'detached', 'flat', 'other']
    ) AS type,
    c6 = 'Y' AS is_new,
    transform(
        c7,
        ['F', 'L', 'U'],
        ['freehold', 'leasehold', 'unknown']
    ) AS duration,
    c8 AS addr1,
    c9 AS addr2,
    c10 AS street,
    c11 AS locality,
    c12 AS town,
    c13 AS district,
    c14 AS county
FROM url(
    'http://prod1.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com/pp-complete.csv',
    'CSV'
)
SETTINGS
    schema_inference_make_columns_nullable = 0,
    max_http_get_redirects = 10;
```

## 几条探索性查询

先跑几条探索查询感受一下数据，从交易总数以及最早、最晚一笔交易开始：

```sql
SELECT
    count() AS transactions,
    min(date) AS first_transaction,
    max(date) AS last_transaction
FROM uk_price_paid;
```

```shell
┌─transactions─┬─first_transaction─┬─last_transaction─┐
│     30452463 │        1995-01-01 │       2025-07-31 │
└──────────────┴───────────────────┴──────────────────┘
```

下面这条查询算出数据占用的磁盘空间：

```sql
SELECT formatReadableSize(sum(bytes_on_disk)) AS size_on_disk
FROM system.parts
WHERE database = 'default' AND table = 'uk_price_paid' AND active;
```

```shell
┌─size_on_disk─┐
│ 339.08 MiB   │
└──────────────┘
```

如果想找出 2024 年 1 月 1 日以来平均成交价最高的城镇和区，用这条查询：

```sql
SELECT town, district, count() AS sales, round(avg(price)) AS average_price
FROM uk_price_paid
WHERE date >= '2024-01-01'
GROUP BY ALL
HAVING sales >= 100
ORDER BY average_price DESC
LIMIT 20;
```

```shell
┌─town───────────────┬─district───────────────┬─sales─┬─average_price─┐
│ LONDON             │ CITY OF WESTMINSTER    │  3830 │       2627535 │
│ LONDON             │ CITY OF LONDON         │   367 │       2523498 │
│ LONDON             │ KENSINGTON AND CHELSEA │  2694 │       2149896 │
│ PURFLEET-ON-THAMES │ THURROCK               │   126 │       1813003 │
│ VIRGINIA WATER     │ RUNNYMEDE              │   114 │       1600253 │
│ LONDON             │ CAMDEN                 │  3200 │       1331681 │
│ LEATHERHEAD        │ ELMBRIDGE              │   111 │       1273186 │
│ BARNET             │ ENFIELD                │   116 │       1235428 │
│ COBHAM             │ ELMBRIDGE              │   330 │       1222086 │
│ RADLETT            │ HERTSMERE              │   228 │       1219858 │
│ LONDON             │ RICHMOND UPON THAMES   │   708 │       1204016 │
│ BEACONSFIELD       │ BUCKINGHAMSHIRE        │   384 │       1160016 │
│ LONDON             │ HOUNSLOW               │   660 │       1157176 │
│ TRING              │ DACORUM                │   365 │       1082008 │
│ LONDON             │ HAMMERSMITH AND FULHAM │  3312 │       1059507 │
│ ESHER              │ ELMBRIDGE              │   418 │       1017787 │
│ RICHMOND           │ RICHMOND UPON THAMES   │   886 │        988095 │
│ WEYBRIDGE          │ ELMBRIDGE              │   612 │        980195 │
│ LEATHERHEAD        │ GUILDFORD              │   162 │        973938 │
│ ASCOT              │ BRACKNELL FOREST       │   147 │        962569 │
└────────────────────┴────────────────────────┴───────┴───────────────┘
```

## 配置 API 用户

我们创建一个 `api_user`，所有打到 API 端点的查询都用它执行。这个用户的默认输出格式是 `JSONEachRow`，默认行数上限是 10：

```sql
CREATE USER api_user
IDENTIFIED WITH no_password
HOST LOCAL
SETTINGS default_format = 'JSONEachRow', limit = 10;
```

除非请求显式指定了别的上限，否则 `limit` 设置会把返回给该用户的每个结果截断到 10 行。

然后给这个用户查询 `uk_price_paid` 的权限：

```sql
GRANT SELECT ON uk_price_paid TO api_user;
```

## 创建一个命名 HTTP 端点

我们可以用 26.8 引入的 [`CREATE HANDLER`](https://clickhouse.com/docs/reference/statements/create/handler) 语句创建 HTTP 端点。一个 handler 需要 URL 和要执行的查询。还可以指定它支持哪些 HTTP 方法；不指定时默认是 `GET`。

> **Note**
>
> 支持的方法是 `GET`、`POST`、`PUT` 和 `DELETE`。

下面这个 handler 返回 2024 年 1 月 1 日以来最贵的区域，调用方式是向 `/api/expensive-areas` 发 `GET` 请求：

```sql
CREATE HANDLER expensive_areas
URL '/api/expensive-areas'
METHODS (GET)
AS
SELECT town, district, count() AS sales, round(avg(price)) AS average_price
FROM uk_price_paid
WHERE date >= '2024-01-01'
GROUP BY ALL
HAVING sales >= 100
ORDER BY average_price DESC;
```

> **Note**
>
> 创建 handler 时会对查询做语法正确性检查，但不做语义分析。比如 ClickHouse 不会在 API 端点被调用之前检查引用的表和列是否存在。
>
>
> 另外注意，我们的 handler 查询里没有 `LIMIT` 子句。API 用户的 `limit` 设置作用在最终结果上，也就是在 HTTP 层的过滤和排序之后生效。它提供了一个 10 行的默认上限，我们可以在单个请求里覆盖它。

用 cURL 查这个端点：

```bash
curl --silent --user 'api_user:' 'http://localhost:8123/api/expensive-areas'
```

```shell
{"town":"LONDON","district":"CITY OF WESTMINSTER","sales":3830,"average_price":2627535}
{"town":"LONDON","district":"CITY OF LONDON","sales":367,"average_price":2523498}
{"town":"LONDON","district":"KENSINGTON AND CHELSEA","sales":2694,"average_price":2149896}
{"town":"PURFLEET-ON-THAMES","district":"THURROCK","sales":126,"average_price":1813003}
{"town":"VIRGINIA WATER","district":"RUNNYMEDE","sales":114,"average_price":1600253}
{"town":"LONDON","district":"CAMDEN","sales":3200,"average_price":1331681}
{"town":"LEATHERHEAD","district":"ELMBRIDGE","sales":111,"average_price":1273186}
{"town":"BARNET","district":"ENFIELD","sales":116,"average_price":1235428}
{"town":"COBHAM","district":"ELMBRIDGE","sales":330,"average_price":1222086}
{"town":"RADLETT","district":"HERTSMERE","sales":228,"average_price":1219858}
```

这是个不错的起点，但查询里的日期和成交笔数是硬编码的，实用性受限。接下来看看怎么解决。

## 类型化参数

和普通查询一样，handler 查询也可以带参数。下面这个 handler 的查询按传入的城镇、日期和价格过滤交易：

```sql
CREATE HANDLER town_sales
URL '/api/town-sales'
METHODS (GET)
AS
SELECT
    date, price, type, duration,
    concat(postcode1, ' ', postcode2) AS postcode,
    district, street, addr1, addr2
FROM uk_price_paid
WHERE town = upperUTF8({town:String})
AND date >= {from:Date}
AND price >= {minimum_price:UInt32}
ORDER BY price DESC;
```

然后这样调用 API 端点，把参数放在 query string 里：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales' \
  --data-urlencode 'town=London' \
  --data-urlencode 'from=2024-01-01' \
  --data-urlencode 'minimum_price=1000000'
```

```shell
{"date":"2024-03-20","price":164300000,"type":"other","duration":"leasehold","postcode":"E14 5GX","district":"TOWER HAMLETS","street":"WATER STREET","addr1":"15","addr2":""}
{"date":"2024-03-20","price":164300000,"type":"other","duration":"leasehold","postcode":"E14 5GX","district":"TOWER HAMLETS","street":"WATER STREET","addr1":"15","addr2":""}
{"date":"2024-03-20","price":161890000,"type":"other","duration":"leasehold","postcode":"E14 5GX","district":"TOWER HAMLETS","street":"WATER STREET","addr1":"UNIT D1.1, 14","addr2":""}
{"date":"2024-12-13","price":138900000,"type":"other","duration":"leasehold","postcode":"NW1 4NT","district":"CITY OF WESTMINSTER","street":"INNER CIRCLE","addr1":"THE HOLME COTTAGE","addr2":""}
{"date":"2024-01-31","price":129706651,"type":"other","duration":"leasehold","postcode":"SW1A 2WH","district":"CITY OF WESTMINSTER","street":"THE MALL","addr1":"ADMIRALTY ARCH HOTEL","addr2":""}
{"date":"2025-03-31","price":124519556,"type":"other","duration":"freehold","postcode":"WC2E 7PS","district":"CITY OF WESTMINSTER","street":"TAVISTOCK STREET","addr1":"15","addr2":""}
{"date":"2024-01-23","price":115000000,"type":"other","duration":"freehold","postcode":"SW1Y 4SP","district":"CITY OF WESTMINSTER","street":"HAYMARKET","addr1":"HAYMARKET HOUSE, 28 - 29","addr2":"FIRST FLOOR"}
{"date":"2025-01-22","price":109500000,"type":"other","duration":"freehold","postcode":"EC2R 8EJ","district":"CITY OF LONDON","street":"POULTRY","addr1":"1","addr2":""}
{"date":"2024-07-05","price":101000000,"type":"other","duration":"freehold","postcode":"EC1R 5EN","district":"CAMDEN","street":"BACKHILL","addr1":"6","addr2":""}
{"date":"2024-11-30","price":93836616,"type":"other","duration":"leasehold","postcode":" ","district":"WANDSWORTH","street":"NINE ELMS LANE","addr1":"BUILDING A01 EMBASSY GARDENS","addr2":""}
```

我们也可以把参数作为 `POST` 请求体里的表单字段传入，不过本文不会演示 `POST` 端点。

## URL 路径里的类型化参数

参数还可以写在 URL 路径里。下面这个 handler 从请求的 URL 中捕获 `town` 和 `district_path`：

```sql
CREATE HANDLER town_sales_path
URL REGEXP '/api/town-sales/(?P<town>[^/]+)(?P<district_path>(?:/[^/]+)?)'
METHODS (GET)
AS
SELECT date, price, type, duration,
      concat(postcode1, ' ', postcode2) AS postcode,
      town, district, street, addr1, addr2
FROM uk_price_paid
WHERE town = upperUTF8({town:String})
AND (
    {district_path:String} = ''
    OR district = upperUTF8(substring({district_path:String}, 2))
);
```

城镇必须提供，区是可选的。如果不提供，查询就只按城镇过滤。

下面这条查询找伦敦的成交记录：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON'
```

```shell
{"date":"2010-10-15","price":420000,"type":"terraced","duration":"freehold","postcode":" ","town":"LONDON","district":"ISLINGTON","street":"ST CLEMENTS STREET","addr1":"1","addr2":""}
{"date":"2010-12-17","price":250000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"TOWER HAMLETS","street":"BALTIMORE WHARF","addr1":"1","addr2":"APARTMENT 703"}
{"date":"2012-12-06","price":320000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"BARNET","street":"LICHFIELD GROVE","addr1":"1","addr2":"FLAT 2"}
{"date":"2023-06-13","price":240000,"type":"other","duration":"leasehold","postcode":" ","town":"LONDON","district":"CITY OF LONDON","street":"GREAT ST THOMAS APOSTLE","addr1":"1 - 7","addr2":"COMMERCIAL UNIT 2"}
{"date":"2013-04-30","price":250000,"type":"semi-detached","duration":"freehold","postcode":" ","town":"LONDON","district":"GREENWICH","street":"MYRA STREET","addr1":"1 UNITY MEWS","addr2":""}
{"date":"2009-02-05","price":554000,"type":"detached","duration":"freehold","postcode":" ","town":"LONDON","district":"HACKNEY","street":"ANDRE STREET","addr1":"10","addr2":""}
{"date":"2022-12-15","price":1630000,"type":"other","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"BLOOMSBURY WAY","addr1":"10","addr2":"EIGHTH FLOOR"}
{"date":"2011-07-11","price":610000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"WILMOT PLACE","addr1":"10","addr2":"GROUND  FLOOR  FLAT"}
{"date":"2022-12-15","price":1630000,"type":"other","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"BLOOMSBURY WAY","addr1":"10","addr2":"NINTH FLOOR"}
{"date":"2023-08-04","price":537500,"type":"other","duration":"leasehold","postcode":" ","town":"LONDON","district":"ISLINGTON","street":"DRAYTON PARK","addr1":"100","addr2":"PARKING SPACE 35"}
```

如果想进一步收窄到 Camden，可以这样：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON/CAMDEN'
```

```shell
{"date":"2002-09-25","price":900000,"type":"detached","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"KILBURN HIGH ROAD","addr1":"1 - 4","addr2":"UNITS"}
{"date":"2002-03-19","price":235000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"GREENCROFT GARDENS","addr1":"106","addr2":"FLAT 7"}
{"date":"2002-05-31","price":248000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"CROFTDOWN ROAD","addr1":"11","addr2":"FIRST FLOOR FLAT"}
{"date":"2004-03-12","price":285000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"CROFTDOWN ROAD","addr1":"11","addr2":"SECOND FLOOR FLAT"}
{"date":"2002-05-17","price":215000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"HAVERSTOCK HILL","addr1":"119","addr2":"STUDIO B"}
{"date":"2002-06-26","price":239000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"FITZROY STREET","addr1":"12 - 16","addr2":"FLAT 83"}
{"date":"2003-08-18","price":290000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"FITZROY STREET","addr1":"12 - 16","addr2":"FLAT 88"}
{"date":"2004-09-17","price":625000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"WEDDERBURN ROAD","addr1":"13","addr2":"FIRST FLOOR FLAT"}
{"date":"2005-03-08","price":290000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"ABBEY ROAD","addr1":"132","addr2":"BASEMENT FLAT"}
{"date":"2003-06-27","price":310000,"type":"flat","duration":"leasehold","postcode":" ","town":"LONDON","district":"CAMDEN","street":"ABBEY ROAD","addr1":"132","addr2":"SECOND FLOOR FLAT"}
```

## 结果改写的通用设置

在 ClickHouse 26.8 之前，ClickHouse 就已经支持用 `limit` 和 `offset` 参数在查询外改写结果。

26.8 增加了新的查询设置（`filter`、`select`、`sort`、`order` 和 `page`），以及显式覆盖输出数据格式的 `output_format`。其他新设置涉及压缩和输入格式，在这个只读 API 示例里不做探讨。

先看怎么用这些设置，从 `order` 和 `limit` 开始：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON' \
  --data-urlencode 'order=price DESC' \
  --data-urlencode 'limit=3'
```

```shell
{"date":"2017-07-31","price":594300000,"type":"other","duration":"leasehold","postcode":"W1U 8EW","town":"LONDON","district":"CITY OF WESTMINSTER","street":"BAKER STREET","addr1":"55","addr2":"UNIT 53"}
{"date":"2018-02-08","price":569200000,"type":"other","duration":"freehold","postcode":"W1J 7BT","town":"LONDON","district":"CITY OF WESTMINSTER","street":"STANHOPE ROW","addr1":"2","addr2":""}
{"date":"2019-11-20","price":542540820,"type":"other","duration":"freehold","postcode":"NW5 2HB","town":"LONDON","district":"CAMDEN","street":"FORTESS ROAD","addr1":"36","addr2":""}
```

如上所见，`order` 接受 SQL 排序表达式。`sort` 用的是更简洁、对 URL 更友好的语法，字段前加 `-` 表示降序：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON' \
  --data-urlencode 'sort=-price' \
  --data-urlencode 'limit=3'
```

我们也可以过滤结果，只保留成交价超过 1,000,000 英镑的房产：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON' \
  --data-urlencode 'order=date' \
  --data-urlencode 'limit=3' \
  --data-urlencode 'filter=price > 1000000'
```

```shell
{"date":"1995-01-06","price":1250000,"type":"semi-detached","duration":"freehold","postcode":"W9 1AL","town":"LONDON","district":"CITY OF WESTMINSTER","street":"","addr1":"WHITE LODGE, 19A","addr2":""}
{"date":"1995-01-06","price":1252500,"type":"semi-detached","duration":"leasehold","postcode":"NW1 7SR","town":"LONDON","district":"CAMDEN","street":"PRINCE ALBERT ROAD","addr1":"7","addr2":""}
{"date":"1995-01-06","price":1600000,"type":"terraced","duration":"freehold","postcode":"SW10 9SW","town":"LONDON","district":"KENSINGTON AND CHELSEA","street":"HARLEY GARDENS","addr1":"2","addr2":""}
```

可以叠加多个过滤器，下面的查询返回 2024 年及以后成交价超过 1,000,000 英镑的房产。我们同时加一个次级排序字段：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON' \
  --data-urlencode 'order=date, price DESC' \
  --data-urlencode 'limit=3' \
  --data-urlencode 'filter=price > 1000000' \
  --data-urlencode "filter=date >= '2024-01-01'"
```

```shell
{"date":"2024-01-02","price":6000000,"type":"flat","duration":"leasehold","postcode":"NW8 7HN","town":"LONDON","district":"CITY OF WESTMINSTER","street":"ST JOHNS WOOD ROAD","addr1":"60","addr2":"APARTMENT 94"}
{"date":"2024-01-02","price":2400000,"type":"flat","duration":"leasehold","postcode":"SW19 5EF","town":"LONDON","district":"MERTON","street":"HIGH STREET WIMBLEDON","addr1":"EAGLE HOUSE","addr2":"7"}
{"date":"2024-01-02","price":1470000,"type":"flat","duration":"leasehold","postcode":"E14 9LX","town":"LONDON","district":"TOWER HAMLETS","street":"PARK DRIVE","addr1":"1","addr2":"APARTMENT 5402"}
```

另外，也可以用 `AND` 关键字把两个过滤条件合并成一条：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON' \
  --data-urlencode 'order=date, price DESC' \
  --data-urlencode 'limit=3' \
  --data-urlencode "filter=price > 1000000 AND date >= '2024-01-01'"
```

`select` 让我们选择返回哪些列：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON' \
  --data-urlencode 'order=date, price DESC' \
  --data-urlencode 'limit=3' \
  --data-urlencode "filter=price > 1000000 AND date >= '2024-01-01'" \
  --data-urlencode "select=date,price,postcode"
```

```shell
{"date":"2024-01-02","price":6000000,"postcode":"NW8 7HN"}
{"date":"2024-01-02","price":2400000,"postcode":"SW19 5EF"}
{"date":"2024-01-02","price":1470000,"postcode":"E14 9LX"}
```

`page` 让我们能翻页。下面的请求取接下来的三条结果。我们在排序里补了额外字段，让日期和价格相同的行以确定的顺序返回：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON' \
  --data-urlencode 'order=date, price DESC, postcode, district, street, addr1, addr2' \
  --data-urlencode 'limit=3' \
  --data-urlencode 'page=2' \
  --data-urlencode "filter=price > 1000000 AND date >= '2024-01-01'" \
  --data-urlencode "select=date,price,postcode"
```

```shell
{"date":"2024-01-02","price":1300000,"postcode":"E1W 1AG"}
{"date":"2024-01-02","price":1300000,"postcode":"NW1 1NB"}
{"date":"2024-01-02","price":1300000,"postcode":"W6 8JN"}
```

我们还可以改输出格式：

```bash
curl --silent --user 'api_user:' --get 'http://localhost:8123/api/town-sales/LONDON' \
  --data-urlencode 'order=date, price DESC' \
  --data-urlencode 'limit=3' \
  --data-urlencode "filter=price > 1000000 AND date >= '2024-01-01'" \
  --data-urlencode 'output_format=JSONCompactColumns'
```

```shell
[
	["2024-01-02", "2024-01-02", "2024-01-02"],
	[6000000, 2400000, 1470000],
	["flat", "flat", "flat"],
	["leasehold", "leasehold", "leasehold"],
	["NW8 7HN", "SW19 5EF", "E14 9LX"],
	["LONDON", "LONDON", "LONDON"],
	["CITY OF WESTMINSTER", "MERTON", "TOWER HAMLETS"],
	["ST JOHNS WOOD ROAD", "HIGH STREET WIMBLEDON", "PARK DRIVE"],
	["60", "EAGLE HOUSE", "1"],
	["APARTMENT 94", "7", "APARTMENT 5402"]
]
```

## 动态过滤数据

26.8 还新增了一个设置 `http_allow_filters_as_unrecognized_url_parameters`。开启后，ClickHouse 会把未识别的 URL 参数解释成 `WHERE` 过滤条件。我们可以这样给 `api_user` 打开它：

```sql
ALTER USER api_user
ADD SETTINGS http_allow_filters_as_unrecognized_url_parameters = 1;
```

于是前面那些用 `filter` 设置的查询都简化了：

```bash
curl --silent --user 'api_user:' --get "http://localhost:8123/api/town-sales/LONDON" \
  --data-urlencode 'order=date,price DESC' \
  --data-urlencode 'limit=3' \
  --data-urlencode 'price>1000000' \
  --data-urlencode 'date>=2024-01-01'
```

> 💡 **译注**：为什么这里要强调「把设置挂在**用户**上」而不是在查询里写？因为 `limit`、`filter`、`select`、`sort` 这些改写类设置如果允许任意请求方在 URL 里随意指定，就等于把一个「能执行任意 SQL」的口子开到了 HTTP 层——攻击者可以借此绕开 handler 原本限定的投影和行数上限，做出代价极高的扫描。把它们绑到 `api_user` 上，再由 handler 和该用户的可授予权限共同收口，才是安全边界所在；`http_allow_filters_as_unrecognized_url_parameters` 同理，是有意为之的显式开关，不是默认行为。

## 列出 handler

可以查 `system.handlers` 表看我们创建了哪些 handler：

```sql
SELECT name, url, methods
FROM system.handlers
ORDER BY name;
```

```shell
┌─name────────────┬─url───────────────────────────────────────────────────────────┬─methods─┐
│ expensive_areas │ /api/expensive-areas                                          │ ['GET'] │
│ town_sales      │ /api/town-sales                                               │ ['GET'] │
│ town_sales_path │ /api/town-sales/(?P<town>[^/]+)(?P<district_path>(?:/[^/]+)?) │ ['GET'] │
└─────────────────┴───────────────────────────────────────────────────────────────┴─────────┘
```

## 把一张表变成 API 端点

除了自定义端点，我们还可以把一张表直接变成 API 端点。这需要打开全局设置 `http_allow_path_requests`：

`config.d/http-path-requests.yaml`

```yaml
http_allow_path_requests: 1
```

由于 `http_allow_path_requests` 不能在服务运行中修改，需要重启 ClickHouse 才能生效。

我们还得给 `api_user` 再开几个设置：

```sql
ALTER USER api_user
ADD SETTINGS
    http_allow_table_as_file = 1,
    http_allow_database_as_path = 1;
```

* `http_allow_table_as_file` 把路径的最后一段解释为 table、table.format 或 table.format.compression。
* `http_allow_database_as_path` 把路径开头的 `/database/` 段解释为当前数据库。

做完这些，我们就能写一条返回伦敦最贵房产、格式为 CSV 的查询：

```bash
curl --silent --user 'api_user:' 'http://localhost:8123/default/uk_price_paid.csv?town=LONDON&sort=-price&limit=3'
```

```shell
594300000,"2017-07-31","W1U","8EW","other",0,"leasehold","55","UNIT 53","BAKER STREET","","LONDON","CITY OF WESTMINSTER","GREATER LONDON"
569200000,"2018-02-08","W1J","7BT","other",0,"freehold","2","","STANHOPE ROW","","LONDON","CITY OF WESTMINSTER","GREATER LONDON"
542540820,"2019-11-20","NW5","2HB","other",0,"freehold","36","","FORTESS ROAD","","LONDON","CAMDEN","GREATER LONDON"
```

除了把格式写成表名后缀，我们还能用 `format` 参数控制输出格式。和自定义端点一样，也可以用 `select` 参数指定应返回哪些字段：

```bash
curl --silent \
    --user 'api_user:' \
    --get 'http://localhost:8123/default/uk_price_paid' \
    --data-urlencode 'town=LONDON' \
    --data-urlencode 'sort=-price' \
    --data-urlencode 'limit=3' \
    --data-urlencode 'select=date,price,postcode1' \
    --data-urlencode 'format=JSONEachRow'
```

```shell
{"date":"2017-07-31","price":594300000,"postcode1":"W1U"}
{"date":"2018-02-08","price":569200000,"postcode1":"W1J"}
{"date":"2019-11-20","price":542540820,"postcode1":"NW5"}
```

## 流式 HTTP 响应

现在 HTTP 响应流可以同时携带数据、进度、总量、profile events、服务端日志和异常。

framing 格式把查询的常规输出包进一串有类型的包（packet）里。下面的例子里，`data` 包装着 `JSONEachRow` 结果，`progress` 包报告 ClickHouse 做了多少工作。为简洁起见我们关掉了 profile event 包。

```bash
curl --no-buffer --silent --user 'api_user:' --get \
    'http://localhost:8123/api/town-sales/LONDON' \
    --data-urlencode 'sort=-price' \
    --data-urlencode 'limit=3' \
    --data-urlencode 'select=date,price,postcode' \
    --data-urlencode 'framing_output_format=JSONEachPacketString' \
    --data-urlencode 'send_profile_events=0'
```

```shell
{"packet":"data","data":"{\"date\":\"2017-07-31\",\"price\":594300000,\"postcode\":\"W1U 8EW\"}\n{\"date\":\"2018-02-08\",\"price\":569200000,\"postcode\":\"W1J 7BT\"}\n{\"date\":\"2019-11-20\",\"price\":542540820,\"postcode\":\"NW5 2HB\"}\n"}
{"packet":"progress","progress":{"read_rows":"2867200","read_bytes":"39810980","total_rows_to_read":"2867200","result_rows":"3","result_bytes":"902","elapsed_ns":"10055000","memory_usage":"1860249"}}
```

`packet` 字段标识每个包装的是什么。这里第一个包是查询结果，第二个是最终的进度计数器。我们用了 curl 的 `--no-buffer` 选项，让每个包一到就显示出来。

我们还可以把 framing 输出格式指定为 `EventStream`，以 Server-Sent Events（SSE）形式返回查询响应：

```bash
curl --no-buffer --silent --user 'api_user:' --get \
    'http://localhost:8123/api/town-sales/LONDON' \
    --data-urlencode 'sort=-price' \
    --data-urlencode 'limit=3' \
    --data-urlencode 'select=date,price,postcode' \
    --data-urlencode 'framing_output_format=EventStream' \
    --data-urlencode 'send_profile_events=0'
```

```shell
event: data
data: eyJkYXRlIjoiMjAxNy0wNy0zMSIsInByaWNlIjo1OTQzMDAwMDAsInBvc3Rjb2RlIjoiVzFVIDhFVyJ9CnsiZGF0ZSI6IjIwMTgtMDItMDgiLCJwcmljZSI6NTY5MjAwMDAwLCJwb3N0Y29kZSI6IlcxSiA3QlQifQp7ImRhdGUiOiIyMDE5LTExLTIwIiwicHJpY2UiOjU0MjU0MDgyMCwicG9zdGNvZGUiOiJOVzUgMkhCIn0K

event: progress
data: {"read_rows":"2867200","read_bytes":"39810980","total_rows_to_read":"2867200","result_rows":"3","result_bytes":"902","elapsed_ns":"9820000","memory_usage":"1862345"}
```

你会注意到 `data` 事件里是 Base64 编码的值。SSE 是面向行、要求 UTF-8 的文本协议，而 ClickHouse 的输出可能包含多行、非法 UTF-8 或任意二进制数据。因此 ClickHouse 对每个数据包的载荷做 Base64 编码，好让它能安全地装进单个 SSE 字段传输，并由客户端逐字节还原。其他事件（比如 `progress`）仍然是可读的 JSON。

上一节的例子跑得太快，ClickHouse 来不及返回中间进度包。想看到它们，可以用下面这条查询扫全量数据，按年份和类型算成交笔数、平均价和中位价：

```bash
curl --no-buffer --silent --user 'api_user:' --get \
    'http://localhost:8123/' \
    --data-urlencode 'query=SELECT toYear(date) AS year, type, count() AS sales, round(avg(price)) AS average_price, quantileExact(0.5)(price) AS median_price FROM uk_price_paid GROUP BY year, type ORDER BY year, type' \
    --data-urlencode 'framing_output_format=EventStream' \
    --data-urlencode 'send_profile_events=0' \
    --data-urlencode 'interactive_delay=50000' \
    --data-urlencode 'max_threads=1'
```

`interactive_delay=50000` 允许每 50 毫秒发一个进度包，`max_threads=1` 把查询拖慢到让这些包可见。这些设置只用于演示——别在生产里这么干！

```shell
event: progress
data: {"read_rows":"1177362","read_bytes":"8241534","total_rows_to_read":"6501466","elapsed_ns":"51300000"}

event: progress
data: {"read_rows":"14466268","read_bytes":"101263876","total_rows_to_read":"23712297","elapsed_ns":"252277000"}

event: progress
data: {"read_rows":"30452463","read_bytes":"213167241","total_rows_to_read":"30452463","elapsed_ns":"399507000"}

event: data
data: eyJ5ZWFy...Cg==

event: progress
data: {"read_rows":"30452463","read_bytes":"213167241","total_rows_to_read":"30452463","result_rows":"10","result_bytes":"917","elapsed_ns":"409242000","memory_usage":"19570057"}
```

进度包在 ClickHouse 扫描表的过程中陆续到达。因为这是一个聚合查询，数据包在接近末尾时才到——等 ClickHouse 算完最终的分组。

## 观测 API 请求

打到命名 handler 和表级直连 API 路径的请求都会记录在 `system.query_log` 里。我们可以用下面的查询查看最近的、成功的 HTTP 请求：

```sql
SYSTEM FLUSH LOGS;

SELECT event_time, http_handler_name, http_request_url, query_duration_ms, read_rows, result_rows
FROM system.query_log
WHERE (type = 'QueryFinish') AND (http_request_url != '')
ORDER BY event_time DESC
LIMIT 3;
```

```shell
┌──────────event_time─┬─http_handler_name─┬─http_request_url───────────┬─query_duration_ms─┬─read_rows─┬─result_rows─┐
│ 2026-09-02 12:28:58 │ town_sales        │ /api/town-sales            │                12 │   2300102 │          10 │
│ 2026-09-02 12:28:16 │                   │ /default/uk_price_paid.csv │                26 │  26946287 │           3 │
│ 2026-09-02 12:28:12 │ town_sales_path   │ /api/town-sales/LONDON     │                15 │    647168 │       13958 │
└─────────────────────┴───────────────────┴────────────────────────────┴───────────────────┴───────────┴─────────────┘
```

对命名 handler 来说，`http_handler_name` 里是处理该请求的 handler。表级直连 API 请求的这个字段为空，但 `http_request_url` 仍会记录请求路径（不含 query string）。

26.8 还引入了一张新的系统表 `system.user_query_log`，让用户无需访问完整 query log 也能看到自己的查询历史。因此我们可以这样拉出 `api_user` 执行过的全部 API 请求：

```bash
./clickhouse client --user api_user <<'SQL'
SELECT
    event_time, http_handler_name, http_request_url,
    query_duration_ms, read_rows, result_rows
FROM system.user_query_log
WHERE type = 'QueryFinish' AND http_request_url != ''
ORDER BY event_time DESC
LIMIT 3 FORMAT Pretty;
SQL
```

## 控制 handler 的访问权限

任何能访问到 HTTP 服务的人都可以请求 handler 的 URL，但它的查询是以通过认证的那个用户的权限运行的。调用某个具体 handler 并没有单独的权限项。

为了看清这一点，我们再建一个没有 `uk_price_paid` 访问权的 API 用户：

```sql
CREATE USER restricted_api_user
IDENTIFIED WITH no_password
HOST LOCAL
SETTINGS default_format = 'JSONEachRow', limit = 10;
```

可以这样确认它的授权：

```sql
SHOW GRANTS FOR restricted_api_user;
```

```shell
Ok.

0 rows in set. Elapsed: 0.002 sec.
```

现在用这个用户调用 `expensive_areas` handler：

```bash
curl --silent --user 'restricted_api_user:' 'http://localhost:8123/api/expensive-areas'
```

我们会看到如下输出：

```shell
Code: 497. DB::Exception: restricted_api_user: Not enough privileges. To execute this query, it's necessary to have the grant SELECT ON default.uk_price_paid. (ACCESS_DENIED) (version 26.9.1.466 (official build))
```

除了包装针对表的查询，handler 也可以包装针对视图的查询——这是在暴露整张表之外，提供查询访问权的一种有用方式。比如我们可以建一个视图，只暴露 `expensive_areas` 背后的聚合结果，而不是底层的交易明细。

先创建一个视图的属主用户。这个用户能查 `uk_price_paid`，但 `HOST NONE` 使得没人能直接登录这个账号：

```sql
CREATE USER api_view_owner
IDENTIFIED WITH no_password
HOST NONE;

GRANT SELECT ON uk_price_paid
TO api_view_owner;
```

接下来创建一个 definer 视图，里面是允许执行的查询：

```sql
CREATE VIEW expensive_areas_api
DEFINER = api_view_owner
SQL SECURITY DEFINER
AS
SELECT town, district, count() AS sales, round(avg(price)) AS average_price
FROM uk_price_paid
WHERE date >= '2024-01-01'
GROUP BY ALL
HAVING sales >= 100;
```

`SQL SECURITY DEFINER` 表示视图底层的查询以 `api_view_owner` 的权限运行，而不是调用者的权限。

然后把这个视图的访问权授予 `restricted_api_user`：

```sql
GRANT SELECT ON expensive_areas_api
TO restricted_api_user;
```

接下来把这个最初的 handler 改成查 `expensive_areas_api`，而不是直接查 `uk_price_paid`：

```sql
ALTER HANDLER expensive_areas
AS
SELECT *
FROM expensive_areas_api
ORDER BY average_price DESC;
```

现在受限用户就能调用这个 handler 了：

```bash
curl --silent --user 'restricted_api_user:' 'http://localhost:8123/api/expensive-areas'
```

```shell
{"town":"LONDON","district":"CITY OF WESTMINSTER","sales":3830,"average_price":2627535}
{"town":"LONDON","district":"CITY OF LONDON","sales":367,"average_price":2523498}
{"town":"LONDON","district":"KENSINGTON AND CHELSEA","sales":2694,"average_price":2149896}
{"town":"PURFLEET-ON-THAMES","district":"THURROCK","sales":126,"average_price":1813003}
{"town":"VIRGINIA WATER","district":"RUNNYMEDE","sales":114,"average_price":1600253}
{"town":"LONDON","district":"CAMDEN","sales":3200,"average_price":1331681}
{"town":"LEATHERHEAD","district":"ELMBRIDGE","sales":111,"average_price":1273186}
{"town":"BARNET","district":"ENFIELD","sales":116,"average_price":1235428}
{"town":"COBHAM","district":"ELMBRIDGE","sales":330,"average_price":1222086}
{"town":"RADLETT","district":"HERTSMERE","sales":228,"average_price":1219858}
```

但查不了底层的表：

```bash
./clickhouse client -mn --user restricted_api_user --query "SELECT * FROM uk_price_paid"
```

```shell
Received exception from server (version 26.9.1):
Code: 497. DB::Exception: Received from localhost:9000. DB::Exception: restricted_api_user: Not enough privileges. To execute this query, it's necessary to have the grant SELECT ON default.uk_price_paid. (ACCESS_DENIED)
(query: SELECT * FROM default.uk_price_paid LIMIT 1)
```

这样就把用户限制在视图暴露的数据范围内，而不只是限制在 handler 的 URL 上。`restricted_api_user` 可以直连查询 `expensive_areas_api` 视图，但仍然访问不到底层的房产交易。

## 总结

- **能省掉的那一层，是「只做参数拼装与透传」的服务。** 当 API 只是把 HTTP 参数映射成受控的 ClickHouse 查询时，`CREATE HANDLER` 加结果改写设置已经覆盖了路由、参数绑定、限行、排序、过滤、分页和换格式，多写一个应用服务只是把同样的白名单逻辑抄一遍。
- **省不掉的那一层，是有业务逻辑的那一层。** 业务校验、跨系统编排、应用特有的鉴权与审计，仍然属于应用层；判断标准不是「能不能在 SQL 里做」，而是「这份逻辑是否应该由数据库承担」。
- **类型化参数是安全性的基础，不是便利性。** `{name:Type}` 让参数以声明类型进入查询而不是字符串拼接，`URL REGEXP` 的命名捕获同理；这也解释了为什么改写类设置要绑在用户上而不是无条件开放。
- **默认值本身就是 API 契约的一部分。** `api_user` 上的 `limit = 10` 作用在 HTTP 层过滤与排序**之后**，handler 里没有 `LIMIT` 也能保证返回有界；把默认值和覆盖规则写清楚，比在文档里叮嘱「记得加 limit」可靠。
- **可观测性与权限必须一起设计。** 命名 handler 的名字会落到 `system.query_log.http_handler_name`，`system.user_query_log` 让用户只看自己的历史；而 handler 本身没有独立执行权限，想只暴露聚合结果就得靠 `SQL SECURITY DEFINER` 视图加 `HOST NONE` 的属主账号。
- **流式返回改变的是交互形态，不只是传输格式。** `JSONEachPacketString` 与 `EventStream` 让数据、progress、totals 和异常同行返回，长查询可以先给进度再给结果；但 SSE 是行式 UTF-8 协议，数据包必须 Base64 编码，客户端要按字节还原。

一句话概括：把受控查询下沉成数据库端点，把业务逻辑留在应用层——26.8 的 handler、结果改写与 framing 格式，让这条分界线第一次可以画得足够靠下。

---

## 立即开始

想看看 ClickHouse 在你自己的数据上表现如何？几分钟内即可上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1772-get-started-today-sign-up&utm_blogctaid=1772)

---
