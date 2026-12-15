# 正式发布 pg_re2：在 Postgres 里用 RE2 驱动的高速正则

> 原文标题：Introducing pg_re2, fast, RE2-powered regular expressions in Postgres
> 原文链接：https://clickhouse.com/blog/introducing-pg_re2-regex-in-postgres
> 发布日期：2026-07-08
> 原文作者：David Wheeler and Philip Dubé

---

## 核心要点

- `pg_re2` 是一个 PostgreSQL 扩展，把 [RE2](https://github.com/google/re2/wiki/Syntax) 正则引擎带进 Postgres，可用 `CREATE EXTENSION re2;` 启用，PGXN 与 GitHub 可装，ClickHouse Managed Postgres 已内置。
- 速度：在 AWS m6g.2xlarge + PostgreSQL 18 上，RE2 在全部基准测试中都快于 Postgres 内置函数，快 1.8x–8.6x；其中 `extract_all` 提升最大（7.2–8.6x）。
- v0.4.0 增加了匹配操作符 `@~` 与 btree/GIN 索引支持，带索引时再快 1.1x–1.8x。
- 兼容性才是第二个、也是更微妙的动机：Postgres 的 POSIX 正则与 ClickHouse 的 RE2 正则在语法上差异很大（`\b` 在两者中含义完全不同），这正是 `pg_clickhouse` 下推时出现「同一条 SQL 两个结果」的根因。
- `pg_clickhouse` v0.3.0 起支持 `pg_re2` 函数下推：用 `re2match()` 替代 `~`，在 Postgres 本地执行与下推到 ClickHouse 执行会得到一致结果。
- 结论：只要可能，就用 `pg_re2` 的函数；分析查询尤其如此——等数据迁到 ClickHouse 之后，语义和性能都不会变。

## 导读

正则引擎的选择看起来是纯性能问题，其实同时是语义问题。这篇文章讲两件事：一是为什么 RE2 的原生实现比 PostgreSQL 的 POSIX 正则快，快到什么程度（横向对比 + 索引对比两轮基准）；二是为什么当同一条 SQL 一部分在 Postgres 执行、一部分被下推到 ClickHouse 执行时，`by ~ 'Quake\b'` 会在两边给出相反答案。文中给了完整的反斜杠特性差异表和 flag 差异表，还说明了如何用 `re2match()` 把语义统一到一边。如果你的系统里有跨 Postgres 与 ClickHouse 的查询下推，这两张表基本就是必查清单。

---

速度是驱动 ClickHouse 大量产品设计与工程决策的一个特性。这种对性能的执着在基准测试的开发上就能看出来，比如 [ClickBench](https://benchmark.clickhouse.com "ClickBench — a Benchmark For Analytical DBMS") 和 [PostgresBench](https://postgresbench.clickhouse.com "PostgresBench — A Reproducible Benchmark for Postgres Services")，其中一些已经成为行业标准。不出意料，这种气质渗透到产品最深的缝隙里，一直到 SQL 函数和操作符。

本着这个精神，我们推出了 [pg_re2](https://pgxn.org/dist/re2/ "re2 extension on PGXN")，一个在 Postgres 中提供由 [RE2](https://github.com/google/re2/wiki/Syntax "RE2 Syntax") 驱动的高速[正则表达式](https://en.wikipedia.org/wiki/Regular_expression "Wikipedia: Regular expression")的 Postgres 扩展。可以从 [PGXN](https://pgxn.org/dist/re2/ "re2 extension on PGXN") 或 [GitHub](https://github.com/ClickHouse/pg_re2 "re2 extension on GitHub") 安装；[ClickHouse Managed Postgres](https://clickhouse.com/docs/cloud/managed-postgres "ClickHouse Docs: Managed Postgres") 已经内置了它。

可以这样安装：

```sql
CREATE EXTENSION re2;
```

然后就能用了！

```sql
SELECT 'HouseQuake' @~ 'Quake\b';
```

```shell
 ?column?
----------
 t
(1 row)
```

完整特性列表见[文档](https://pgxn.org/dist/re2/doc/re2.html "re2 extension Documentation")。

当然，Postgres 本身就提供了丰富的[正则操作符和函数](https://www.postgresql.org/docs/current/functions-matching.html#FUNCTIONS-POSIX-REGEXP)。为什么要另做一个？两个理由：速度，当然；但还有兼容性。

## 为什么需要速度 {#the-need-for-speed}

归根到底，Postgres 与 RE2 的正则引擎建立在根本不同的搜索算法之上。Postgres 的 [POSIX](https://www.regular-expressions.info/posix.html "POSIX Basic Regular Expressions") 正则依赖[回溯](https://en.wikipedia.org/wiki/Backtracking "Wikipedia: Backtracking")，返回最长匹配；而 RE2 依赖[有限自动机](https://en.wikipedia.org/wiki/Finite-state_machine "Wikipedia: Finite-state machine")。2010 年 [Russ Cox](https://swtch.com/~rsc/ "Russ Cox") 在[宣布 RE2 的文章](https://swtch.com/~rsc/regexp/regexp3.html "Regular Expression Matching in the Wild")里这样总结：

> RE2 证明了用自动机理论可以实现现代回溯式正则库（如 PCRE）几乎所有的特性。因为它扎根于自动机的理论基础，RE2 在执行时间上提供了比临时拼凑的实现更强的保证，也使得那些难以或不可能用临时实现完成的高层次分析成为可能。最后，RE2 是[开源的](https://github.com/google/re2/blob/main/LICENSE "RE2's BSD 3-Clause License")。祝你玩得开心！

这些发现正是我们用 RE2 来支撑 ClickHouse 的[字符串搜索](https://clickhouse.com/docs/sql-reference/functions/string-search-functions "ClickHouse Docs: Functions for Searching in Strings")、[字符串替换](https://clickhouse.com/docs/sql-reference/functions/string-replace-functions "ClickHouse Docs: Functions for string replacement")、[字符串提取](https://clickhouse.com/docs/sql-reference/functions/string-functions#regexpExtract "ClickHouse Docs: regexpExtract")和[字符串切分](https://clickhouse.com/docs/sql-reference/functions/splitting-merging-functions "ClickHouse Docs: Functions for splitting strings")的原因。我们也想给 Postgres 用户带来同样的好处。

{{< figure src="/images/posts/clickhouse/blog-0579-introducing-pg_re2-regex-in-postgres/01-compare.svg" caption="两种引擎的根本差别：Postgres POSIX 正则靠回溯求最长匹配，最坏情况随模式复杂度指数恶化；RE2 把模式编译成有限自动机后逐字符推进，执行时间对输入长度保持线性。" >}}

### 基准测试 {#benchmark}

[pg_re2 项目](https://github.com/ClickHouse/pg_re2 "re2 extension on GitHub")自然包含一个[基准测试](https://github.com/ClickHouse/pg_re2/tree/main/benchmark)，用来比较它基于 RE2 的正则函数与 Postgres 原生函数的裸性能。下面这张图汇总了在 AWS m6g.2xlarge 实例、PostgreSQL 18 上的横向加速比：

![RE2 Speedup over PostgreSQL Builtin Regex](https://clickhouse.com/uploads/pg_re2_jul2026_image1_fa7bcb65f4.png)

结论：

*   **RE2 在每一项测试中都胜出**，性能是 Postgres 的 1.8 倍到 8.6 倍。

*   提升最大的是 **`extract_all`**（7.2–8.6 倍），它直接返回数组；与此对照的 Postgres `regexp_matches(..., 'g')` 走的是集合返回（set-returning），这个对比*确实不算公平*，开销落在了集合返回机制上。

#### 索引 {#indexing}

[pg_re2 v0.4.0](https://github.com/ClickHouse/pg_re2/releases/tag/v0.4.0 "pg_re2 v0.4.0 on GitHub") 增加了一个匹配操作符 `@~`，与 Postgres 的 `~` 互补，同时加上了 btree 与 GIN 的[索引支持](https://pgxn.org/dist/re2/0.4.0/doc/re2.html#Index.Support "re2 Documentation: Index Support")，减少求值 RE2 正则时的全表扫描。第二个基准在同一台服务器上比较 RE2 与 Postgres 正则索引的性能：

![RE2 Index Scan Speedup over PostgreSQL](https://clickhouse.com/uploads/pg_re2_jul2026_image2_9fd86a3a47.png)

结论：

*   **RE2 再次在每项测试中胜出**，相对等价的 Postgres 操作加速 1.1 倍到 1.8 倍。

*   **前缀**匹配走 btree 索引时，整体加速与全表扫描相近，因为两者都是把裸执行速度作用在索引项上。

*   `gin_re2_ops` GIN 操作符类受益于它收集的是**RE2 所需的字节等价 trigram**，包括跨标点的 trigram，因此像 `error_code=42[0-9]` 这样的模式能用上索引；而在 `pg_trgm` 操作符类上，Postgres 正则遇到这种模式会退化成全表扫描。

*   在**纯单词模式**上，RE2 的 `gin_re2_ops` 与 Postgres 的 `pg_trgm` 操作符类提取的键相近，此时 `pg_trgm` 更便宜的 consistent 检查反而可能赢（见上文的 `error_code=123`）。

总体而言，Russ Cox 指出的性能提升，在 Postgres 的正则上同样成立。

## 我们很兼容 {#we-are-so-compatible}

做 pg_re2 的第二个驱动，是与 ClickHouse 正则函数的兼容性。事实证明，[RE2](https://github.com/google/re2/wiki/Syntax "RE2 Syntax") 与 [Postgres 的 POSIX 表达式](https://www.postgresql.org/docs/current/functions-matching.html#FUNCTIONS-POSIX-REGEXP)的差异不只在速度上，还在语法上。这些差异之所以重要，是因为 [pg_clickhouse v0.2.0](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.2.0 "pg_clickhouse v0.2.0 on GitHub") 为若干 PostgreSQL 操作符和函数加上了[下推](https://whatisdatabase.com/optimizing-database-performance-with-pushdown-techniques "Optimizing Database Performance with Pushdown Techniques")。对简单的正则，它工作得很好：

```sql
SELECT id, by FROM log.entries WHERE by ~ 'Click' ORDER BY id;
```

```shell
 id |     by
----+------------
  1 | ClickHouse
  5 | MouseClick
 (2 rows)
```

如果你想跟着做，下面的例子基于这张 ClickHouse 表：

```sql
CREATE TABLE entries (
    id UInt32 NOT NULL,
    by String NOT NULL
) ENGINE = MergeTree ORDER BY (id);

INSERT INTO entries VALUES
    ( 1, 'ClickHouse' ),
    ( 2, 'HouseQuake' ),
    ( 3, 'HouseQuake' ),
    ( 4, 'QuakerOats' ),
    ( 5, 'MouseClick' );
```

以及 Postgres 里这个 pg_clickhouse 外部表配置：

```sql
CREATE EXTENSION pg_clickhouse;
CREATE EXTENSION re2;
CREATE SERVER ch FOREIGN DATA WRAPPER clickhouse_fdw OPTIONS(driver 'binary');
CREATE USER MAPPING FOR CURRENT_USER SERVER ch;
CREATE SCHEMA log;
IMPORT FOREIGN SCHEMA "default" FROM SERVER ch INTO log;
```

对 `^` 和 `$` 这类简单的锚定表达式，它同样好用：

```sql
SELECT id, by FROM log.entries WHERE by ~ '^House' ORDER BY id;
```

```shell
 id |     by
----+------------
  2 | HouseQuake
  3 | HouseQuake
 (2 rows)
```

但有时候 pg_clickhouse 会返回出人意料的结果：

```sql
SELECT id, by ~ 'Quake\b' FROM log.entries WHERE by ~ 'Quake\b';
```

```shell
 id | ?column?
----+----------
  2 | f
  3 | f
(2 rows)
```

这里 `WHERE` 子句里的 `by ~ 'Quake\b'` 被下推到 ClickHouse，两行都返回 true；但同样是这个表达式，放在 select list 里由 Postgres 执行，却出人意料地返回 false！这怎么可能？

## Postgres POSIX vs. ClickHouse RE2 {#postgres-posix-vs-clickhouse-re2}

这个令人困惑的结果源自两个引擎之间的一个差异。在 ClickHouse 中，`\b` 表示词边界；而在 Postgres 中，它表示退格字符。于是下推到 ClickHouse 的 `WHERE` 表达式返回 true，而在 Postgres 中执行的 `SELECT` 表达式不返回 true。

这两个引擎之间存在一大堆这类差异。相当多的反斜杠特性在其中一个引擎里行为不同、或者根本不存在：

|    特性       |               Postgres                |           ClickHouse          |
| ------------- | ------------------------------------- | ----------------------------- |
| `\b`          | 退格                                  | 词边界                        |
| `\B`          | 反斜杠                                | 非词边界                      |
| `\cx`         | 低 5 位与 `x` 相同                    | 🚫                            |
| `\C`          | 🚫                                    | 匹配单个字节                  |
| `\uwxyz`      | 十六进制值为 `0xwxyz` 的字符          | 🚫                            |
| `\Ustuvwxyz`  | 十六进制值为 `0xstuvwxyz` 的字符      | 🚫                            |
| `\m`          | 词首                                  | 🚫                            |
| `\M`          | 词尾                                  | 🚫                            |
| `\y`          | 词边界                                | 🚫                            |
| `\Y`          | 非词边界                              | 🚫                            |
| `\Z`          | 字符串结尾                            | 🚫                            |
| `\1`, `\2` …  | 引用第 n 个捕获组                     | 🚫                            |
| `\f`          | 换页                                  | 换页                          |
| `\Q...\E`     | 🚫                                    | 字面文本                      |
| `\p{Foo}`     | 🚫                                    | Unicode 字符类 `Foo`          |
| `\pF`         | 🚫                                    | Unicode 字符类 `F`            |
| `[:ascii:]`   | ASCII 字符                            | ASCII 字符                    |

两者也都支持通过 `(?xyz)` 或 Postgres 函数额外参数传入的 flag。但 flag 的差异相当大：

| Flag |               Postgres              |             ClickHouse           |
| ---- | ----------------------------------- | -------------------------------- |
| `b`  | 后续正则为基本正则                  | 🚫                               |
| `c`  | 区分大小写匹配                      | 🚫                               |
| `e`  | 后续正则为扩展正则                  | 🚫                               |
| `g`  | 返回所有匹配                        | 🚫                               |
| `i`  | 不区分大小写匹配                    | 不区分大小写                     |
| `m`  | `n` 的历史同义词                    | `^` 与 `$` 匹配行的起止          |
| `n`  | 换行敏感匹配                        | 🚫（请用 `m`）                   |
| `p`  | 部分换行敏感匹配                    | 🚫                               |
| `q`  | 后续正则为字面文本                  | 🚫                               |
| `s`  | 非换行匹配（默认）                  | 让 `.` 匹配 `\n`（默认）         |
| `t`  | 紧凑语法（例如不做展开）            | 🚫                               |
| `w`  | 反向的部分换行敏感匹配              | 🚫                               |
| `x`  | 展开语法                            | 🚫                               |
| `U`  |  🚫                                 | ungreedy（非贪婪）               |

两个引擎都支持的 flag，其措辞不同，但*看起来*说的是相同行为。例如 PostgreSQL 的术语「非换行匹配」意指模式对换行不敏感、因此*确实*会匹配换行。这些文档措辞上的差异，让行为验证在没有实测的情况下变得困难！

但还不止这些！再看几个例子：

*   ClickHouse 不支持任意的前瞻/后顾断言（`(?=re)`、`(?!re)`、`(?<=re)`、`(?<!re)`）
*   ClickHouse 不支持反向引用（`\1`、`\2` 等），比如用来配对引号的那种写法 `(["'])(.*?)\1`；不过两者在替换表达式里都支持反向引用
*   Postgres 字符类里包含哪些非 ASCII 字符由 collation 与 locale 决定，而 ClickHouse 的 RE2 字符类只包含 ASCII 字符

## 后果 {#consequences}

这些差异构成了两个正则引擎之间差异的一部分。查询 [pg_clickhouse](https://clickhouse.com/docs/cloud/managed-postgres/extensions/pg_clickhouse "ClickHouse Docs: pg_clickhouse reference documentation") 表时，显然必须警惕它们。请彻底测试你的正则，尤其是在用到 flag、字符类和反斜杠特性时。

> 💡 **译注**：这里的危险性在于「下推是隐式发生的、而语义差异是隐式的」这两件事叠加。`pg_clickhouse` 会根据代价估算决定哪部分 SQL 下发到 ClickHouse，于是同一条 `by ~ 'Quake\b'`，在 `WHERE` 里可能下发、在 select list 里可能本地执行——同一份代码因为优化器选择不同而得到不同结果，而且不会报错。跨引擎做查询下推时，正则、日期/时区、整数除法、NULL 排序这些都是经典的「静默不一致」来源，应当优先统一到一套实现上，而不是依赖测试去发现。

为了简化这个问题（或者说，制造[两个问题](https://regex.info/blog/2006-09-15/247 "Source of the famous \"Now you have two problems\" quote")），我们在 [pg_clickhouse v0.3.0](https://github.com/ClickHouse/pg_clickhouse/releases/tag/v0.3.0 "pg_clickhouse v0.3.0 on GitHub") 里加上了 [pg_re2](https://pgxn.org/dist/re2/ "re2 extension on PGXN") 函数下推。对 [pg_clickhouse](https://clickhouse.com/docs/cloud/managed-postgres/extensions/pg_clickhouse "ClickHouse Docs: pg_clickhouse reference documentation") 表的列使用 [pg_re2](https://pgxn.org/dist/re2/ "re2 extension on PGXN") 函数，比下推 Postgres 正则函数有多个好处：

*   不必再判断下推到底发生了没有，因为行为在两个数据库上一致
*   RE2 提供渐近意义上更好的性能；我们可能已经[提过](#the-need-for-speed)这个事实
*   面向 ClickHouse 的场景，只需要应对一套正则语法

回到[本节开头](#we-are-so-compatible)那些意料之外的结果，好处就很明显了：

```sql
SELECT id, by ~ 'Quake\b' FROM log.entries WHERE by ~ 'Quake\b';
```

```shell
 id | ?column?
----+----------
  2 | f
  3 | f
(2 rows)
```

再次注意，`~` 下推到 ClickHouse 时返回 true，在 Postgres 中执行时返回 false。把 Postgres 的 `~` 操作符换成 re2 扩展的 `re2match()` 函数，它依然会下推到 ClickHouse 的 [match 函数](https://clickhouse.com/docs/sql-reference/functions/string-search-functions#match "ClickHouse Docs: match")：

```sql
SELECT id, re2match(by, 'Quake\b')
FROM log.entries where re2match(by, 'Quake\b');
```

```shell
 id | re2match
----+----------
  2 | t
  3 | t
(2 rows)
```

但因为 re2 扩展与 ClickHouse 用的是同一个 [RE2](https://github.com/google/re2/wiki/Syntax "RE2 Syntax") 库，查询现在返回一致的结果：`re2match()` 在 Postgres 中执行返回 true，下推到 ClickHouse 也*同样*返回 true。

## 出发吧 {#lets-go}

[re2 扩展](https://pgxn.org/dist/re2/ "re2 extension on PGXN")源于一个目标：把 Postgres 与 ClickHouse 综合成同一个高性能数据平台中互相协作的两部分。因此它复刻了 ClickHouse 文档里[字符串搜索](https://clickhouse.com/docs/sql-reference/functions/string-search-functions "ClickHouse Docs: Functions for Searching in Strings")、[字符串替换](https://clickhouse.com/docs/sql-reference/functions/string-replace-functions "ClickHouse Docs: Functions for string replacement")、[字符串提取](https://clickhouse.com/docs/sql-reference/functions/string-functions#regexpExtract "ClickHouse Docs: regexpExtract")和[字符串切分](https://clickhouse.com/docs/sql-reference/functions/splitting-merging-functions "ClickHouse Docs: Functions for splitting strings")里描述的一整套 ClickHouse 正则函数，测试套件也从 ClickHouse 现有的正则测试中取材。

因此我们完全推荐在可能的地方使用 [pg_re2](https://pgxn.org/dist/re2/ "re2 extension on PGXN")，让 Postgres 上的正则执行更快。对分析查询更是如此——数据迁到 ClickHouse 之后，性能与下推行为都能保持一致。

---

## 试用由 ClickHouse 托管的 Postgres

ClickHouse + Postgres 已经成为需要横向扩展的应用的统一数据栈。Managed Postgres 现已在 ClickHouse Cloud 上线，这套栈可以在第一天就定下来。

[注册](https://clickhouse.com/cloud/postgres?loc=blog-cta-1234-try-postgres-managed-by-clickhouse-sign-up&utm_blogctaid=1234)

---

## 总结

- **两轮基准都全胜**：裸函数调用快 1.8x–8.6x，带索引快 1.1x–1.8x；`extract_all` 的差距最大，但作者也承认那部分对比不完全公平（对方是集合返回函数）。
- **速度差异来自算法**：POSIX 回溯求最长匹配，最坏情况会退化；RE2 的有限自动机保证线性时间。这条性质在输入长度不可控（比如用户提供的字符串）时，比平均速度更重要。
- **索引要选对操作符类**：`gin_re2_ops` 收集跨标点的 trigram，所以 `error_code=42[0-9]` 能用索引；纯单词模式上 `pg_trgm` 可能反超，别默认认为新的一定快。
- **真正的杀手锏是语义统一**：`\b`、`\B`、反向引用、前瞻断言、字符类是否含非 ASCII —— 这些在 Postgres 与 ClickHouse 之间都不等价。用 `re2match()` 系列函数代替 `~`，才能让「本地执行」和「下推执行」给出同一答案。
- **迁移时的正确姿势**：把正则统一到 RE2 语法再迁数据；如果沿用 `~`，就必须接受优化器可能在任意一侧执行表达式带来的静默差异。
- 一句话：`pg_re2` 不只是把正则加速了，它把跨 Postgres/ClickHouse 的正则语义收敛到了一套实现上。
