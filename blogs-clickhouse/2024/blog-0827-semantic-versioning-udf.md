# 在 ClickHouse 里用 UDF 实现语义化版本排序

> 原文标题：Semantic Versioning UDF in ClickHouse
> 原文链接：https://clickhouse.com/blog/semantic-versioning-udf
> 发布日期：2024-09-30
> 原文作者：Juan S. Carrillo

---

## 核心要点

- 版本字符串按字典序排序是错的：`['1.0','2.0','3.0.0','10.0']` 倒序会得到 `3.0.0, 2.0, 10.0, 1.0`，`10.0` 被排到了 `2.0` 后面。
- 解法是把版本拆成整数数组再排序——ClickHouse 对 `Array(UInt32)` 的比较是逐元素的，`[10,0]` 自然大于 `[3,0,0]`，而且长度不同（`1.0` 与 `3.0.0`）也能正确比较。
- 最终 UDF 只有三行：`extract` 用正则 `(\d+(\.\d+)+)` 先抠出版本子串，`splitByChar('.', …)` 拆开，`arrayMap(x -> toUInt32OrZero(x), …)` 转成整数数组。
- 必须用 `toUInt32OrZero` 而不是 `toUInt32`：后者遇到 `production` 这种非数字段会直接抛 `Code: 6. DB::Exception: Cannot parse string 'production' as UInt32`。
- 正则外面那层括号不能省：写成 `'\d+(\.\d+)+'` 时 `extract` 只返回最后捕获组，`1.2.3.4.5.6.7-production` 会变成 `.7`。
- 这个方案不处理预发布后缀，`1.2.3-prod`、`1.2.3`、`1.2.3-stg` 会全部折算成 `[1,2,3]` 并列——同一批数据里版本命名规则统一时无所谓。

## 导读

这篇文章来自 Embrace 的工程师 Juan S. Carrillo，讲的是可观测性产品里一个很具体的问题：用户想按 App 版本排序，而版本号是语义化的 `<MAJOR>.<MINOR>.<PATCH>` 字符串，直接排序会把 `2.1.10` 排到 `2.1.2` 前面。ClickHouse 没有内置的 semver 排序，但可以用 v21.10 引入的 UDF 配合 lambda 自己造一个。文章的推进方式是逐步逼近：先证明字典序不行，再把版本转成整数数组，然后处理非数字段，最后用正则从复杂字符串里抽版本号——每一步都附了可以直接粘贴运行的 SQL 和真实输出。读完之后你不仅拿到那个三行的 `sortableSemVer` 函数，也能看清它在哪里会失效、为什么可以接受。

---

我在 [Embrace](https://embrace.io/) 工作，我们基于 OpenTelemetry（OTel）构建了唯一的、以用户为中心的移动 App 可观测性方案。我们用 ClickHouse 支撑时序分析类产品。

对 Embrace 的用户来说，最重要的排序维度之一是 App 版本。App 版本通常遵循[语义化版本](https://semver.org/)，格式为 `<MAJOR>.<MINOR>.<PATCH>`。递增规则如下：

1. 做出不兼容的 API 变更时递增 MAJOR
2. 以向后兼容的方式增加功能时递增 MINOR
3. 做向后兼容的缺陷修复时递增 PATCH

我们希望 App 版本能按 2.1.0、2.1.2、2.1.10 的顺序排列，而不是按字典序排出来的 2.1.0、2.1.10、2.1.2。

ClickHouse 本身不提供开箱即用的语义化版本排序。不过你可以用[用户定义函数](https://clickhouse.com/docs/en/sql-reference/functions/udf)（UDF），它从 ClickHouse [v21.10](https://clickhouse.com/blog/click-house-v2110-released) 开始引入，来解决这个问题。

我们最终使用的 UDF 就在下面。如果你想知道它是怎么一步步建起来的，以及我们在查询方式和思考方式上做了哪些改进，请继续往下读。

```sql
CREATE FUNCTION sortableSemVer AS version ->
  arrayMap(
    x -> toUInt32OrZero(x),
    splitByChar('.', extract(version, '(\\d+(\\.\\d+)+)'))
  )
```

## 字符串里装着整数的版本号

版本号在数据库里最常见的存法是字符串。很多人应该都知道，用字典序对版本字符串排序不会得到预期结果。

```sql
SELECT *
FROM
(
    SELECT ['1.0', '2.0', '3.0.0', '10.0'] AS versions
)
ARRAY JOIN versions
ORDER BY versions DESC

┌─versions─┐
│ 3.0.0    │
│ 2.0      │
│ 10.0     │ << ???
│ 1.0      │
└──────────┘
```

基本思路是改用整数数组来排序。如果我们把语义化版本重写成整数数组，排序就正常了。甚至不同长度的版本号也能正确比较！

```sql
SELECT *
FROM
(
    SELECT [[1, 0], [2, 0], [3, 0, 0], [10, 0]] AS versions
)
ARRAY JOIN versions
ORDER BY versions DESC

┌─versions─┐
│ [10,0]   │
│ [3,0,0]  │
│ [2,0]    │
│ [1,0]    │
└──────────┘
```

我们来写一个 lambda，把版本字符串转换成整数数组。

```sql
SELECT
    version,
    arrayMap(x -> toUInt32(x), splitByChar('.', version)) AS sem_ver_arr
FROM
(
    SELECT ['1.0', '2.0', '3.0.0', '10.0'] AS version
)
ARRAY JOIN version
ORDER BY sem_ver_arr DESC

┌─version─┬─sem_ver_arr─┐
│ 10.0    │ [10,0]      │
│ 3.0.0   │ [3,0,0]     │
│ 2.0     │ [2,0]       │
│ 1.0     │ [1,0]       │
└─────────┴─────────────┘
```

拆开来看：

1. `splitByChar('.', version)` 以句点 `.` 为分隔符把版本字符串切成字符串数组，`10.0` 变成 `['10', '0']`
2. `arrayMap(x -> toUInt32(x), arr)` 把每个数字字符串转成 int32

定义一个 UDF 可以少打点字：

```sql
CREATE FUNCTION sortableSemVer AS version ->
  arrayMap(x -> toUInt32(x), splitByChar('.', version));
```

用起来：

```sql
SELECT
    version,
    sortableSemVer(version) AS sem_ver_arr
FROM
(
    SELECT ['1.0', '2.0', '3.0.0', '10.0'] AS version
)
ARRAY JOIN version
ORDER BY sem_ver_arr DESC

┌─version─┬─sem_ver_arr─┐
│ 10.0    │ [10,0]      │
│ 3.0.0   │ [3,0,0]     │
│ 2.0     │ [2,0]       │
│ 1.0     │ [1,0]       │
└─────────┴─────────────┘
```

你甚至可以把 `sem_ver_arr` 这一列完全省掉，只在 `ORDER BY` 子句里用 `sortableSemVer`。

```sql
SELECT version
FROM
(
    SELECT ['1.0', '2.0', '3.0.0', '10.0'] AS version
)
ARRAY JOIN version
ORDER BY sortableSemVer(version) DESC

┌─version─┐
│ 10.0    │
│ 3.0.0   │
│ 2.0     │
│ 1.0     │
└─────────┘
```

如果你的版本号格式规范，到这里就可以收工了。但如果你的版本字符串长这样 `my-app-1.2.3(456)-alpha-45dbbdf9ab`，请继续读下去。

> 💡 **译注**：这里的关键是 ClickHouse 的数组比较规则——按元素逐个比，第一个不相等的元素决定大小，若一方是另一方的前缀则短的小。所以 `[2,1,10] > [2,1,2]` 成立，`[1,0] < [1,0,0]` 也成立。这正是「把版本号拆成整数数组」能替代语义化版本比较的原因：它把「字符串整体比较」拆成了「每一段独立比较」，而语义化版本的比较语义本来就是逐段进行的。反过来说，只要某一段不是纯数字，这个模型就失效了——这就是下一节要处理的问题。

## 复杂字符串里的版本号

先看一个更简单的例子：`1.2.3.production`。我们之前的函数会失败，因为 `production` 不是合法的数字。

```sql
select arrayMap(x -> toUInt32(x), splitByChar('.', '1.2.3.production'));

Received exception from server (version 23.8.15):
Code: 6. DB::Exception: Received from localhost:9000. DB::Exception: Cannot parse string 'production' as UInt32: syntax error at begin of string. Note: there are toUInt32OrZero and toUInt32OrNull functions, which returns zero/NULL instead of throwing exception.: while executing 'FUNCTION toUInt32(x :: 0) -> toUInt32(x) UInt32 : 1': while executing 'FUNCTION arrayMap(__lambda :: 1, splitByChar('.', '1.2.3.production') :: 0) -> arrayMap(lambda(tuple(x), toUInt32(x)), splitByChar('.', '1.2.3.production')) Array(UInt32) : 2'. (CANNOT_PARSE_TEXT)
```

我们可以把 `toUInt32` 换成 `toUInt32OrZero`，它对非数字字符串取默认值 0。实际上这还顺带让我们能处理完全不包含数字的字符串。

```sql
SELECT
    version,
    arrayMap(x -> toUInt32OrZero(x), splitByChar('.', version)) AS sem_ver_arr
FROM
(
    SELECT [
        '1.0', '2.0', '3.0.0',
        '10.0', 'production', '1.2.3.production'
        ] AS version
)
ARRAY JOIN version
ORDER BY sem_ver_arr DESC

┌─version──────────┬─sem_ver_arr─┐
│ 10.0             │ [10,0]      │
│ 3.0.0            │ [3,0,0]     │
│ 2.0              │ [2,0]       │
│ 1.2.3.production │ [1,2,3,0]   │
│ 1.0              │ [1,0]       │
│ production       │ [0]         │
└──────────────────┴─────────────┘
```

当然，如果版本号是 `1.2.3-production`，我们会丢掉 patch 号，因为我们是按句点切分的。可以用 `extract` 函数配正则，把看起来像语义化版本的部分抽出来。下面这个正则会抓取字符串开头的语义化版本。

```sql
SELECT extract('1.2.3-production', '^\\d+\\.\\d+\\.\\d+')

┌─extract('1.2.3-production', '^\\d+\\.\\d+\\.\\d+')─┐
│ 1.2.3                                              │
└────────────────────────────────────────────────────┘
```

我们可以再调整正则，让出现在字符串其他位置的语义化版本也能被识别。

```sql
SELECT extract('my-app1.2.3-production', '\\d+\\.\\d+\\.\\d+')

┌─extract('my-app1.2.3-production', '\\d+\\.\\d+\\.\\d+')─┐
│ 1.2.3                                                   │
└─────────────────────────────────────────────────────────┘
```

继续改，允许语义化版本包含两段或更多子段。

```sql
SELECT extract('1.2.3.4.5.6.7-production', '(\\d+(\\.\\d+)+)')

┌─extract('1.2.3.4.5.6.7-production', '(\\d+(\\.\\d+)+)')─┐
│ 1.2.3.4.5.6.7                                           │
└─────────────────────────────────────────────────────────┘
```

注意我们在整个正则外面包了一层括号，用来捕获完整的版本号，而不是那个重复的第二分组。否则你只会拿到正则的最后一部分。

```sql
SELECT extract('1.2.3.4.5.6.7-production', '\\d+(\\.\\d+)+')

┌─extract('1.2.3.4.5.6.7-production', '\\d+(\\.\\d+)+')─┐
│ .7                                                    │
└───────────────────────────────────────────────────────┘

^--- 剩下的部分去哪儿了？！？
```

我们把新的正则能力加进原来的 UDF 里！

```sql
--- Drop the previous definition
DROP FUNCTION IF EXISTS sortableSemVer;

--- Create the new definition
CREATE FUNCTION sortableSemVer AS version ->
  arrayMap(
    x -> toUInt32OrZero(x),
    splitByChar('.', extract(version, '(\\d+(\\.\\d+)+)'))
  );
```

{{< figure src="/images/posts/clickhouse/blog-0827-semantic-versioning-udf/01-flow.svg" caption="sortableSemVer 的三段处理：正则先把版本段抽出来，splitByChar 按点切开，arrayMap 逐段转成整数，最后交给 ORDER BY 做逐元素比较。" >}}

再加一些版本字符串，看看它的表现。

```sql
SELECT
    version,
    sortableSemVer(version) AS sem_ver_arr
FROM
(
    SELECT [
        '1.0', '2.0', '3.0.0', '10.0', 'production', '1.2.3.production',
        'my-app-1.2.3-prod', '3.5.0(ac22da)-test', '1456', '1.2.3.45', ''
        ] AS version
)
ARRAY JOIN version
ORDER BY sem_ver_arr DESC
```

![Screenshot 2024-09-30 at 11.27.13.png](https://clickhouse.com/uploads/Screenshot_2024_09_30_at_11_27_13_84fd01a82e.png)

当然，它不可能对一切都有效。下面这类版本字符串就解析不正确：

```sql
SELECT sortableSemVer('100.731a9bd8-5edbc015-SNAPSHOT') AS sem_ver_arr

┌─sem_ver_arr─┐
│ [100,731]   │
└─────────────┘
```

而且也没办法按后缀正确排序，因为后缀被剥掉了：

```sql
SELECT
    version,
    sortableSemVer(version) AS sem_ver_arr
FROM
(
    SELECT ['1.2.3-prod', '1.2.3', '1.2.3-stg'] AS version
)
ARRAY JOIN version
ORDER BY sem_ver_arr DESC

┌─version────┬─sem_ver_arr─┐
│ 1.2.3-prod │ [1,2,3]     │
│ 1.2.3      │ [1,2,3]     │
│ 1.2.3-stg  │ [1,2,3]     │
└────────────┴─────────────┘
```

不同的版本命名方案之间也会打平：

```sql
SELECT
    version,
    sortableSemVer(version) AS sem_ver_arr
FROM
(
    SELECT [
        'my-app-1.2.3-prod',
        '1.2.3',
        '1.2.3(af012342)-ALPHA'
        ] AS version
)
ARRAY JOIN version
ORDER BY sem_ver_arr DESC

Query id: 5bce759d-8ddb-4327-8e84-6f682b71b022

┌─version───────────────┬─sem_ver_arr─┐
│ my-app-1.2.3-prod     │ [1,2,3]     │
│ 1.2.3                 │ [1,2,3]     │
│ 1.2.3(af012342)-ALPHA │ [1,2,3]     │
└───────────────────────┴─────────────┘
```

不过这通常不是问题，因为客户往往使用同一套版本命名规则。ClickHouse 的 UDF 是用 lambda 处理数据的强大手段。可以拿本文里的这几个来试，调整成最适合你的版本。就我们的场景而言，这个方案已经足够好用。

## 总结

- **排序失败的根因是类型错了，不是函数少了**：版本号在库里是 `String`，`ORDER BY` 就按字符逐个比；`10.0` 的首字符 `1` 小于 `2`，于是它排到了 `2.0` 后面。把它变成 `Array(UInt32)` 只是把比较的粒度从字符换成了语义段。
- **`toUInt32` 与 `toUInt32OrZero` 的取舍要显式做**：前者对脏数据"炸出来"，适合拿来做数据质量校验；后者静默归零，适合查询时容错。生产环境里如果版本字段是外部写入的，建议两条路都留着——写入前用严格版校验，查询时用宽松版排序。
- **正则捕获组决定 `extract` 返回什么**：`extract` 返回的是**整个匹配**还是**第一个捕获组**，取决于正则有几层括号。要整段版本号就必须 `(\d+(\.\d+)+)` 把外层括起来，这是最容易踩、也最难从报错里看出来的一个坑。
- **这个方案丢弃预发布标识**：`1.2.3-alpha` 和 `1.2.3` 并列，排序结果不稳定。如果业务上需要区分预发布版本，得把后缀也编码进数组（比如把 `alpha/beta/rc/stable` 映射成固定整数，追加到数组尾部），否则只能靠第二排序键兜底。
- **UDF 的边界由数据决定**：同一套版本命名规则下它很稳；混用多种命名方案（带哈希的、纯数字的、带括号 build 号的）时，脏字符串会被悄悄解析成错误但合法的数组。先 `SELECT version, sortableSemVer(version)` 抽查一遍再上生产，比事后解释"为什么排序怪怪的"便宜得多。
- 一句话概括：语义化版本排序的本质是"逐段数值比较"，ClickHouse 的数组比较恰好就是这个语义——UDF 只是把字符串转换成这个语义的适配层。
