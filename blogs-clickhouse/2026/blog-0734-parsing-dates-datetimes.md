# 在 ClickHouse 中解析 Date 与 DateTime 的 5 种方式

> 原文标题：5 ways to parse Dates and DateTimes in ClickHouse
> 原文链接：https://clickhouse.com/blog/parsing-dates-datetimes
> 发布日期：2026-03-12
> 原文作者：Mark Needham

---

## 核心要点

- Unix 时间戳用 `fromUnixTimestamp` 得到 `DateTime`，毫秒用 `fromUnixTimestamp64Milli` 得到 `DateTime64(3)`，微秒用 `fromUnixTimestamp64Micro` 得到 `DateTime64(6)`——精度由函数名决定，不是由数据决定。
- 无分隔符的紧凑数字日期用 `YYYYMMDDToDate`，带时间用 `YYYYMMDDhhmmssToDateTime`，这类格式主要来自遗留数据库导出和大型机平面文件。
- 格式已知时用 `parseDateTime`（MySQL 风格格式串）或 `parseDateTimeInJodaSyntax`（Joda 风格），两者输出一致。
- 格式未知或混杂时用 `parseDateTimeBestEffort` 家族；遇到无法解析的值，裸版本直接抛异常，`OrNull` 返回 `NULL`，`OrZero` 回落到 1970-01-01 00:00:00。
- 不想在每条查询里写解析函数，可以把字符串直接 `::DateTime` 强转，但必须配 `cast_string_to_date_time_mode = 'best_effort'`；默认的 `basic` 只认 `YYYY-MM-DD` 和 `YYYY-MM-DD HH:MM:SS`。
- `best_effort` 模式并不是「永远不会失败」：完全非法的日期仍然抛异常，想要 `NULL` 还是得用 `OrNull` 系列。

## 导读

日期在真实数据里形态极其杂乱：事件流给的是 Unix 时间戳，遗留系统导出的是没有分隔符的数字日期，API 返回 ISO 8601 字符串，还有各家的自定义格式。这篇短文按「越明确越优先」的顺序，把 ClickHouse 里五条解析路径各演示一遍：从 `fromUnixTimestamp`、`YYYYMMDDToDate`、`parseDateTime` 这三条显式路线，讲到格式未知时的 `parseDateTimeBestEffort` 家族，最后讲到用 `cast_string_to_date_time_mode` 让类型强转也能容错。读完你能按数据形态直接选出对应函数，也知道每条路在遇到脏数据时会怎么失败。

---

日期有各种形状和大小——事件流里的 Unix 时间戳、遗留数据库导出里看着很怪的数字日期、API 返回的 ISO 8601 字符串，等等。幸运的是，ClickHouse 有一组丰富的函数来处理所有这些形态，这正是本文要探讨的内容。

我们从最显式的方式开始：用 `fromUnixTimestamp` 转换 Unix 时间戳，用 `YYYYMMDDToDate` 解析打包的数字日期，用 `parseDateTime` 解析已知格式串。然后再看 `parseDateTimeBestEffort` 家族——当格式未知或混杂时用它。

最后，我们会讲到在某些场景下，用 `cast_string_to_date_time_mode` 设置来做日期强转，可能比显式调用函数更合适。

（原文此处嵌入一段 YouTube 视频：[5 ways to parse Dates and DateTimes in ClickHouse](https://www.youtube.com/watch?v=hVEAzVz_xIY)）

## Unix 时间戳 {#unix_timestamps}

先说 Unix 时间戳！Unix 时间戳表示自 1970 年 1 月 1 日以来经过的秒数。我们可以用 [`fromUnixTimestamp`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#fromUnixTimestamp) 函数来转换：

```sql
SELECT
    fromUnixTimestamp(1704067295) AS val1, toTypeName(val1);
```

返回的是 `DateTime` 类型。如果你手上的数字是自 1970 年 1 月 1 日以来的毫秒数，有另一个函数——[`fromUnixTimestamp64Milli`](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#fromUnixTimestamp64Milli)——返回类型是 `DateTime64(3)`，其中 `3` 表示精度到毫秒。

```sql
SELECT
    fromUnixTimestamp64Milli(1704067295123) AS val2, toTypeName(val2);
```

微秒则用 [`fromUnixTimestamp64Micro`](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#fromUnixTimestamp64Micro)，返回 `DateTime64(6)`：

```sql
SELECT
    fromUnixTimestamp64Micro(1704067295123456) AS val3, toTypeName(val3);
```

> 💡 **译注**：为什么这里要分成三个函数，而不是一个函数加精度参数？因为时间戳的「单位」在实际数据里几乎是不可推断的——1704067295 和 1704067295123 都是合法整数，只看数值无法判断是秒还是毫秒。让函数名承载单位，就避免了在查询时再做一次猜测（那正是所有时间戳错位事故的来源）。

## 数字日期格式 {#numeric_date_formats}

有时日期被表示成一个普通数字，把年、月、日编码进去——没有任何分隔符或格式。这在遗留数据库导出或大型机平面文件里很常见。函数 [`YYYYMMDDToDate`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#YYYYMMDDToDate) 专门处理这种格式：

```sql
SELECT
    YYYYMMDDToDate(20240115) AS val1, toTypeName(val1);
```

如果这个数字里还带了时间信息，[`YYYYMMDDhhmmssToDateTime`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#YYYYMMDDhhmmssToDateTime) 也能处理：

```sql
SELECT
    YYYYMMDDhhmmssToDateTime(20240115143022) AS val2, toTypeName(val2);
```

## 已知格式串 {#known_format_strings}

API 经常把日期作为字符串返回。如果你知道格式，可以用 [`parseDateTime`](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#parseDateTime)，配一个 MySQL 风格的日期格式串：

```sql
SELECT
    parseDateTime('15/01/2024 14:30:22', '%d/%m/%Y %H:%i:%s') AS val1,
    toTypeName(val1);
```

这会返回带时区的 `DateTime`。

如果你更习惯 Joda 风格的日期格式串，可以用 [`parseDateTimeInJodaSyntax`](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#parseDateTimeInJodaSyntax)，输出完全一样：

```sql
SELECT
    parseDateTimeInJodaSyntax('15/01/2024 14:30:22', 'dd/MM/yyyy HH:mm:ss') AS val2,
    toTypeName(val2);
```

> 💡 **译注**：为什么同时提供 MySQL 和 Joda 两套格式串？因为迁移项目里「格式串」往往是从上游系统直接抄过来的：从 MySQL 迁来的 ETL 写的是 `%Y-%m-%d`，从 Java 迁来的服务写的是 `yyyy-MM-dd`。让 ClickHouse 两种都认，就省掉了在迁移脚本里批量改写格式串这一步——而这一步恰恰最容易写错且不容易被发现。

## 尽力而为地解析 DateTime {#best_effort_parsing}

前面三种方式都假设我们确切知道日期格式。但如果我们不知道呢？这就是 [`parseDateTimeBestEffort`](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#parseDateTimeBestEffort) 家族的用武之地。假设我们有格式混杂的日期：

```sql
WITH dates AS (
    SELECT '2024-01-15T14:30:22.000Z' AS raw
    UNION ALL
    SELECT '2024-01-15' AS raw
    UNION ALL
    SELECT '1704067295' AS raw
)
SELECT raw, parseDateTimeBestEffort(raw) AS val, toTypeName(val)
FROM dates;
```

我们也可以用 [`parseDateTimeBestEffort64`](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#parseDateTime64BestEffort) 转成 `DateTime64`，和前面的函数一样：

```sql
WITH dates AS (
    SELECT '2024-01-15T14:30:22.000Z' AS raw
    UNION ALL
    SELECT '2024-01-15' AS raw
    UNION ALL
    SELECT '1704067295' AS raw
)
SELECT raw, parseDateTime64BestEffort(raw) AS val, toTypeName(val)
FROM dates;
```

如果混进一个完全非法的日期会怎样？

```sql
WITH dates AS (
    SELECT '2024-01-15T14:30:22.000Z' AS raw
    UNION ALL
    SELECT '2024-01-15' AS raw
    UNION ALL
    SELECT '1704067295' AS raw
    UNION ALL
    SELECT 'not a date' AS raw
)
SELECT raw, parseDateTime64BestEffort(raw) AS val, toTypeName(val)
FROM dates;
```

ClickHouse 会抛异常！

我们可以用 [`parseDateTimeBestEffort64OrNull`](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#parseDateTime64BestEffortOrNull) 变体绕过，它返回 `NULL`：

```sql
WITH dates AS (
    SELECT '2024-01-15T14:30:22.000Z' AS raw
    UNION ALL
    SELECT '2024-01-15' AS raw
    UNION ALL
    SELECT '1704067295' AS raw
    UNION ALL
    SELECT 'not a date' AS raw
)
SELECT raw, parseDateTime64BestEffortOrNull(raw) AS val, toTypeName(val)
FROM dates;
```

或者，如果你更希望拿到一个真实的日期时间值，[`parseDateTimeBestEffort64OrZero`](https://clickhouse.com/docs/en/sql-reference/functions/type-conversion-functions#parseDateTime64BestEffortOrZero) 会回落到 1970 年 1 月 1 日零点：

```sql
WITH dates AS (
    SELECT '2024-01-15T14:30:22.000Z' AS raw
    UNION ALL
    SELECT '2024-01-15' AS raw
    UNION ALL
    SELECT '1704067295' AS raw
    UNION ALL
    SELECT 'not a date' AS raw
)
SELECT raw, parseDateTime64BestEffortOrZero(raw) AS val, toTypeName(val)
FROM dates;
```

> 💡 **译注**：`OrNull` 和 `OrZero` 的区别看起来只是返回值不同，实际决定的是下游怎么处理坏数据。`OrNull` 会让列变成 `Nullable(DateTime64)`，后续聚合会自动跳过坏行，但代价是所有读写都背上 NULL 的开销；`OrZero` 保持非空类型、性能更好，但 1970-01-01 这个值会静默混进 `min()`、按天分桶的统计里。要做数据质量告警就选 `OrNull`，要跑批处理、只关心整体趋势就选 `OrZero`。

## 类型强转 {#casting}

如果你不想在每条查询里到处调用显式解析函数，可以直接用 `::DateTime` 把字符串值强转成日期类型。不过这里有一个重要的设置需要留意：`cast_string_to_date_time_mode`。

它默认是 `basic`，能处理 `YYYY-MM-DD` 和 `YYYY-MM-DD HH:MM:SS` 这类标准格式，其他格式一律失败。想要更宽的格式支持，就把它改成 `best_effort`。注意这个设置对完全非法的日期仍然会抛异常。

你可以在单条查询里内联传入这个设置：

```sql
WITH dates AS (
    SELECT '2024-01-15T14:30:22.000Z' AS raw
    UNION ALL
    SELECT '2024-01-15' AS raw
    UNION ALL
    SELECT '1704067295' AS raw
)
SELECT raw, raw::DateTime AS val, toTypeName(val)
FROM dates
SETTINGS cast_string_to_date_time_mode = 'best_effort';
```

也可以在会话级别配置，这样就不必每条查询都写：

```sql
SET cast_string_to_date_time_mode = 'best_effort';
```

之后同样的查询不带 `SETTINGS` 子句也能工作：

```sql
WITH dates AS (
    SELECT '2024-01-15T14:30:22.000Z' AS raw
    UNION ALL
    SELECT '2024-01-15' AS raw
    UNION ALL
    SELECT '1704067295' AS raw
)
SELECT raw, raw::DateTime AS val, toTypeName(val)
FROM dates;
```

最后，假设我们有下面这个包含多种日期形态的文件：

*dates.csv*
```csv
raw
2024-01-15T14:30:22.000Z
2024-01-15
1704067295
```

我们可以用同样的方式解析这个文件里的日期：

```sql
SELECT raw, raw::DateTime AS val, toTypeName(val)
FROM file('dates.csv', CSVWithNames);
```

```shell
┌─raw──────────────────────┬─────────────────val─┬─toTypeName(val)─┐
│ 2024-01-15T14:30:22.000Z │ 2024-01-15 14:30:22 │ DateTime        │
│ 2024-01-15               │ 2024-01-15 00:00:00 │ DateTime        │
│ 1704067295               │ 2024-01-01 00:01:35 │ DateTime        │
└──────────────────────────┴─────────────────────┴─────────────────┘
```

> 💡 **译注**：注意输出里 `1704067295` 变成了 2024-01-01 00:01:35——它是按 Unix 时间戳解释的，而不是按紧凑数字日期。`best_effort` 是靠「形状」来猜的：长得像 `YYYYMMDD` 的数字当日期，位数像时间戳的按秒数处理。这套规则本身是确定的，但对读代码的人不可见，而且一旦某个业务 ID 恰好长得像日期，它就会被静默解释成某个 20xx 年。所以同一列里如果混着不同语义的数字，要么在写入前统一格式，要么对纯数字列单独用 `fromUnixTimestamp`，别把判断权交给自动猜测。

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 上开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-100-get-started-today-sign-up&utm_blogctaid=100)

---

## 总结

- **按「信息量」选函数**：知道单位就用 `fromUnixTimestamp*`，知道是紧凑数字就用 `YYYYMMDD*`，知道格式串就用 `parseDateTime*`，什么都不知道才退到 `parseDateTimeBestEffort*`。越显式，出错时的报错越早、越准。
- **精度靠函数名而不是参数**：秒、毫秒、微秒分别对应 `DateTime`、`DateTime64(3)`、`DateTime64(6)`，写错一个后缀就是几十年的偏差，而且不会报错。
- **`BestEffort` 不等于「不会失败」**：裸函数遇到脏数据直接抛异常，生产环境要么用 `OrNull` 显式处理，要么用 `OrZero` 接受一个可识别的哨兵值。
- **强转路线更省事但更隐晦**：`::DateTime` 配合 `cast_string_to_date_time_mode = 'best_effort'` 能把查询写得很干净，代价是解析行为藏在 session 设置里，换一个会话或换一个客户端就可能行为不同——生产上建议用 `SET LOCAL` 在事务内限定作用域。
- **纯数字列不要依赖自动判别**：数字既可能是紧凑日期也可能是 Unix 时间戳，`best_effort` 的选择顺序固定但对人不可见，混入两种语义时结果不可预期。
