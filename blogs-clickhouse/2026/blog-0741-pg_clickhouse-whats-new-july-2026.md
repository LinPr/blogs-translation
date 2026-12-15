# pg_clickhouse v0.10.0 新特性：子查询、TPC-H 提速、C 驱动与聚合

> 原文标题：What's new in pg_clickhouse v0.10.0: Subqueries, TPC-H Speedups, C Driver, and Aggregates
> 原文链接：https://clickhouse.com/blog/pg_clickhouse-whats-new-july-2026
> 发布日期：2026-08-11

---

## 核心要点

- 在 TPC-H 计分板上，完全下推的查询从 22 条中的 12 条推进到 **16 条**，只剩 **6 条**（Q13、Q15、Q16、Q18、Q20、Q21）。
- Q17 是最亮眼的数字：相关子查询在 0.3 版本要 **32.7 秒**，完全下推后只需 **37 毫秒**；Q2 从 3,446ms 降到 24ms，Q22 从 1,415ms 降到 45ms。
- `SubPlan` 下推（[#289](https://github.com/ClickHouse/pg_clickhouse/pull/289)）让 Postgres 的子查询变成 ClickHouse 的子查询，前提是 ClickHouse 25.8+，否则在计划阶段回退到本地求值。
- `NOT IN` 的正确实现（[#315](https://github.com/ClickHouse/pg_clickhouse/pull/315)、[#317](https://github.com/ClickHouse/pg_clickhouse/pull/317)）解决了 Postgres 三值逻辑与 ClickHouse 二值 `IN` 的冲突：无法证明操作数非 NULL 时插入 `CASE WHEN` 守卫，能证明时用裸 `IN`；并给默认 `pg_clickhouse.session_settings` 加了 `transform_null_in 0`。
- binary 驱动在 v0.3.1 起改用 [ClickHouse/clickhouse-c](https://github.com/ClickHouse/clickhouse-c)（纯 C 客户端，git submodule 引入），HTTP 驱动也改说 Native 格式；两个驱动的 `fetch_size` 因此废弃。
- 内置函数下推改为**显式登记**（[#245](https://github.com/ClickHouse/pg_clickhouse/pull/245)）：起因是 `asin`/`acos` 等三角函数在 Postgres 越界报错、在 ClickHouse 返回 `NaN`。

## 导读

这是 pg_clickhouse 的月度进展汇报，主线仍是把 TPC-H 22 条查询逐条推下去。文章前半段讲子查询相关的两个硬骨头——`SubPlan` 与 `NOT IN` 的语义对齐；后半段讲广度：统计聚合、有序集聚合、分区聚合，以及驱动层换掉 C++ 库的原委。如果你只关心一件事，那就看 `NOT IN` 那一节：它解释了为什么「下推」这件事真正的风险不是性能，而是**悄悄算错**。

---

延续我们在 pg_clickhouse 上的投入，扩大分析负载的下推覆盖率始终是我们的头号重点，而直接的衡量指标就是 TPC-H 基准集上能否全部下推。自[六月](https://clickhouse.com/blog/pg_clickhouse-whats-new-june-2026)上次更新以来我们进展不少，包括 TPC-H 计分板——自从去年 12 月[介绍性文章](https://clickhouse.com/blog/introducing-pg_clickhouse#semi-join-pushdown)之后我们其实一直没细说这块，所以就从这里开始。随着 v0.10.0 发布，我们的计分板从 22 条 TPC-H 查询中完全下推 12 条推进到 16 条，只剩 **6** 条就能收齐。

一路上，我们还

- 把 binary 驱动重建在一个新的纯 C 客户端库之上，
- 让可下推的函数与聚合的覆盖面翻了一倍多，
- 加固 binary 驱动，修掉了两个并发 bug，下面会细说。

## 计分板

又有三条 TPC-H 查询现在可以完全下推。这三条此前效率极低，因为受查询形态所限，pg_clickhouse 不得不从 ClickHouse 逐行取回全部数据，再在本地对每一行求值那个子查询（[完整表格](https://github.com/ClickHouse/pg_clickhouse/#test-case-tpc-h)）：

| Query | PostgreSQL | pg_clickhouse 0.3 | pg_clickhouse 0.10 | Pushdown |
| :---- | ----: | ----: | ----: | :---: |
| Q2 | 588 ms | 3,446 ms | 24 ms | ✔ |
| Q17 | 2107 ms | 32,709 ms | 37 ms | ✔ |
| Q22 | 270 ms | 1,415 ms | 45 ms | ✼ |

（ ✔ = 整条查询是单个 foreign scan ）
（ ✼ = 已下推，但拆成多个远程查询；典型形态是一个外层扫描加一个 `InitPlan` 扫描。）

Q17 是战利品：一个对每个 part 求 `l_quantity` 平均值的相关子查询，在 scale factor 1（600 万条 line item）下按外层行逐次求值时要跑 **32.7 秒**。完全下推后是 **37 毫秒**。三个数量级的差距，也清楚展示了 pg_clickhouse 在同一个查询上跑赢原生 PostgreSQL 自身计划的场景（2.1 秒）。

还剩六条查询未下推：Q13、Q15、Q16、Q18、Q20、Q21。Q16 与 Q18 指明了下一步方向；pg_clickhouse **已经能下推**它们所需的 SQL 形态（`IN` 与 `NOT IN` 被反解析成反连接/半连接，如同 Q2 与 Q17），卡住它们的是：PostgreSQL 会把这些子查询展平成反连接/半连接，而**这些连接的输入本身又是连接**，反解析器目前还不会在连接的两侧各走一遍连接树。Q15 与 Q20 撞上的是同一个问题的变体。这就是子查询下推下一块完整拼图。

## 补完子查询这块拼图

[去年 12 月的头条特性](https://clickhouse.com/blog/introducing-pg_clickhouse#semi-join-pushdown)是教会规划器把整个相关 `EXISTS` 子查询作为一个 `LEFT SEMI JOIN` 下推，而不是用嵌套循环、每外层行走一次 ClickHouse 往返。这让 TPC-H 从 22 条里的 3 条一路推进到 12 条。剩下十条共有一个问题：规划器根本无法把子查询折叠进连接，于是留下一个 `SubPlan`。`SubPlan` 是查询计划的一部分，它描述了一个独立查询的完整计划，而这个独立查询会在执行整个查询的过程中跑起来——通常是每行一次。把它也下推是路线图上的第五项，我们在最新的 0.10.0 里把它干掉了（[#289](https://github.com/ClickHouse/pg_clickhouse/pull/289)）。现在，Postgres 里的子查询会变成 ClickHouse 里的子查询：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT s.sale_id, s.amount FROM sales s
WHERE s.amount > (SELECT 1.5 * avg(s2.amount) FROM sales s2
                  WHERE s2.item_id = s.item_id)
ORDER BY s.sale_id;
```

```
 Foreign Scan on subplan_test.sales s
   Output: s.sale_id, s.amount
   Remote SQL: SELECT sale_id, amount FROM subplan_test.sales r1 WHERE ((r1.amount > (SELECT (1.5 * avg(q1_1.amount)) FROM subplan_test.sales q1_1 WHERE ((q1_1.item_id = (r1.item_id)))))) ORDER BY r1.sale_id ASC NULLS LAST
   SubPlan expr_1
     ->  Foreign Scan
           Output: ((1.5 * avg(s2.amount)))
           Relations: Aggregate on (sales s2)
           Remote SQL: SELECT (1.5 * avg(amount)) FROM subplan_test.sales WHERE ((item_id = {p1:Int32}))
(8 rows)
```

`EXPLAIN` 里仍然能看到 `SubPlan` 节点（那只是 PostgreSQL 为相关性做的记账），但你能看到顶层 `Remote SQL` 把整个比较连同子查询都包含在了发给 ClickHouse 的那一条语句里。同一套机制让 pg_clickhouse 能下推整个 TPC-H Q2：一个 `Foreign Scan`、一条远程查询。只要规划器能证明改写是安全的，`NOT IN` 也会通过 `LEFT ANTI JOIN`（v0.1.0 半连接的反面表亲）得到同样的待遇。

> **Note**：这些在 ClickHouse 25.8 以下全部不可用——旧版本不支持相关子查询这种 SQL 形态；`pg_clickhouse` 会在计划阶段检查服务端版本，在旧服务端上回退到本地求值，这与它一贯对不支持形态的处理方式相同。

{{< figure src="/images/posts/clickhouse/blog-0741-pg_clickhouse-whats-new-july-2026/01-compare.svg" caption="NOT IN 下推的语义鸿沟：Postgres 用三值逻辑（结果可能是 NULL），ClickHouse 的 IN 是二值逻辑，裸下推会在涉及 NULL 时把结果反转，所以要在表达式周围注入 CASE WHEN 守卫。" >}}

### NOT IN 的正确实现

把 SQL 推下去是简单的那一半。更难的是确保它算出的答案和 PostgreSQL 一致（[#315](https://github.com/ClickHouse/pg_clickhouse/pull/315)、[#317](https://github.com/ClickHouse/pg_clickhouse/pull/317)），这又是另一个兔子洞。ClickHouse 的 `IN` 走两值逻辑，PostgreSQL 走三值。这意味着 `x NOT IN (1, NULL)` 在 PostgreSQL 里可能是 `FALSE`（当 `x=1`）或 `NULL`，但永远不会是 `TRUE`。如果天真地下推，这些表达式在比较中一旦涉及 `NULL` 就可能悄悄把结果反转：`WHERE NOT IN` 会返回 PostgreSQL 本该过滤掉的行，`GROUP BY` 会把 `NULL` 组并进 `FALSE`，等等。这些在常规测试里根本不会暴露，而这正是它在下推扩展里最危险的原因：计划看着没问题，输出却微妙地错了。

v0.10 的修法是跟踪每个表达式的结果**如何被消费**，从而知道这条查询需要做多少对冲才能保住结果一致。这是个越挖越像[门格海绵](https://en.wikipedia.org/wiki/Menger_sponge)的兔子洞：

- 过滤条件可以免费地把 `NULL` 当成 `FALSE`，所以在 `NOT` 之外的条件下，ClickHouse 的行为没问题。
- 值位置或取反场景需要额外检查空值，才能把正确的 Postgres 值注入结果。
- 如果 pg_clickhouse 能证明操作数不可能是 `NULL`（追溯到非 NULL 常量、带 `NOT NULL` 约束且没被外连接重新置空的列、或这些之上的不可空运算……），就可以跳过那些注入 Postgres 行为的守卫。

所以一条带守卫、实现了 Postgres 行为的查询长这样：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id FROM tnull WHERE xn NOT IN (1, NULL) ORDER BY id;
```

```
 Foreign Scan on in_null_test.tnull
   Output: id
   Remote SQL: SELECT id FROM in_null_test.tnull WHERE ((CASE WHEN xn IS NULL AND notEmpty([1,NULL]) THEN NULL WHEN countEqual([1,NULL], xn) > 0 THEN false WHEN countEqual([1,NULL], NULL) > 0 THEN NULL ELSE true END)) ORDER BY id ASC NULLS LAST
(3 rows)
```

而一个常见、无 NULL 的场景可以直接下推成原生 `IN`：

```sql
EXPLAIN (VERBOSE, COSTS OFF)
SELECT id FROM tnull WHERE xn NOT IN (1, 500) ORDER BY id;
```

```
 Foreign Scan on in_null_test.tnull
   Output: id
   Remote SQL: SELECT id FROM in_null_test.tnull WHERE ((xn NOT IN (1,500))) ORDER BY id ASC NULLS LAST
(3 rows)
```

一个后续改动（[#317](https://github.com/ClickHouse/pg_clickhouse/pull/317)）把这套行为推广到了整个 `IN` 家族（`IN`、`NOT IN`、`= ANY`、`= ALL`、`<> ANY`、`<> ALL`），标量形式和数组形式都一样，使它们可以无条件下推，而不必在无法证明非空性时退回本地求值。

另外还有个小 bug：`<> ANY(array)` 实际算的是 `<> ALL`，我们顺手在这个区域里把它修了。

所有这些都建立在一个假设之上：ClickHouse 的 `IN` 确实按我们描述的两值方式工作。但有一个服务端级别设置（`transform_null_in`）能改掉这一点。所以我们给默认的 `pg_clickhouse.session_settings` 加上了 `transform_null_in 0`，确保 ClickHouse 服务端的 profile 不会悄悄把我们刚说的这些守卫抽掉。

> 💡 **译注**：为什么不能干脆「一律加守卫」？因为守卫不是免费的：`countEqual([1,NULL], xn)` 会为每一行构造一个数组并扫描它，在大表上等于把一次集合查找变成一次线性扫描，下推省下的时间会在这里还回去。所以实现里要给「能证明非 NULL」的情况留快路径——这也是为什么 `NOT IN (1, 500)` 和 `NOT IN (1, NULL)` 生成的 `Remote SQL` 完全不同。真正的工程难度不在写出那条 `CASE WHEN`，而在于**何时有把握不加**。

---

## 立即上手 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-1503-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=1503)

---

## 扩大下推范围

在连接与子查询之外，可下推的单个函数、运算符与聚合列表也大幅增长。多到没法在这里列全（细节见 [CHANGELOG](https://github.com/ClickHouse/pg_clickhouse/blob/main/CHANGELOG.md)），下面是覆盖面来源的抽样：

* **正则：** 我们在[早前的新文章](https://clickhouse.com/blog/introducing-pg_re2-regex-in-postgres)里写过很多更新，去看那篇！

* **聚合：**
  * **统计聚合（[#290](https://github.com/ClickHouse/pg_clickhouse/pull/290)）**
    * `corr`、`covar_pop`/`samp`
    * `stddev_pop`/`samp`
    * `var_pop`/`samp`
    * `any_value`
  * **有序集聚合（[#291](https://github.com/ClickHouse/pg_clickhouse/pull/291)）：** 映射到 ClickHouse 的参数化形式。
    * `percentile_cont`/`disc` → `quantile(s)`/`quantileExactLow`

* **分区级聚合（[#298](https://github.com/ClickHouse/pg_clickhouse/pull/298)）：** 如果你把分析重的分区搬到了 ClickHouse、把事务重的分区留在 Postgres，这个就有用。
  * **外部分区计算：** 对一张混合了本地分区与外部分区的分区表做聚合，现在会在 ClickHouse 上算出外部分区那一份，而不是把它的行拉回来。
    * 适用于可分解的聚合，比如整数上的 `count`、`sum`、`min`、`max`、`avg`。
    * 需要开启 `enable_partitionwise_aggregate`。

* **其他：**
  * **格式化与编码：** `encode(bytea, 'hex'|'base64'|'base64url')`（[#302](https://github.com/ClickHouse/pg_clickhouse/pull/302)）。
  * **字符串：** 三参数的 `ltrim`/`rtrim`/`btrim`（[#307](https://github.com/ClickHouse/pg_clickhouse/pull/307)）。
  * **代价估算：** 修正了一些代价函数，让规划器在 ClickHouse 上做 MIN/MAX 时继续选更便宜的方案。（[#310](https://github.com/ClickHouse/pg_clickhouse/pull/310)）
  * **日期与时间：**
    * 区间运算扩展到 `date`/`timestamp` 操作数与减法（[#301](https://github.com/ClickHouse/pg_clickhouse/pull/301)）。
    * 重新调整了 `CURRENT_*`/`now()`/`clock_timestamp()` 这一族函数对会话时区与亚秒精度的处理。

在这一切之下是一个重要的架构变更：内置函数下推现在是**显式登记**的（[#245](https://github.com/ClickHouse/pg_clickhouse/pull/245)）。早期只要 Postgres 内置函数的名称与某个 ClickHouse 函数对上，就默认下推——这意味着签名或行为差异可能悄悄改变结果。迫使这次改动的具体案例是三角函数（`asin`/`acos`/`atanh`/`acosh`）：Postgres 对超出定义域的值会报错，而 ClickHouse 返回 `NaN`。自 v0.3.0 起，函数只有在被显式映射时才会下推——这让清单增长得更慢，但也意味着这份清单在保持 Postgres 语义这件事上是可信的。

## 驱动更新

我们的介绍性文章提到过，在旧 clickhouse\_fdw 血统上做现代化的一部分工作，是采用 `clickhouse-cpp` 来做原生协议访问。这已经过时了：在 v0.3.1 里我们用 [ClickHouse/clickhouse-c](https://github.com/ClickHouse/clickhouse-c) 整体替换掉了它——一个新的 C 客户端，以 git submodule 方式引入（[#254](https://github.com/ClickHouse/pg_clickhouse/pull/254)）。这次切换不只是换个依赖：C++ 异常处理与 PostgreSQL 自己那套基于 `setjmp`/`longjmp` 的错误处理混在一起，一直是崩溃的来源；而 clickhouse-cpp 单体式的全量结果缓冲，意味着内存占用会随结果集大小线性增长。相比之下，clickhouse-c 是逐块流式读取结果，还把这份内置库的构建时间与体积减少了 75% 以上。

在最初切到 clickhouse-c 之后，我们继续做这种合并：HTTP 驱动现在也说 ClickHouse 的 Native 格式了——和 binary 驱动已经在用的同一套编解码，取代了过去基于 TSV 的路径（[#328](https://github.com/ClickHouse/pg_clickhouse/pull/328)）。这次改动的一个牺牲品是 `fetch_size`，也就是 HTTP 驱动早先流式工作里的那个批量参数。原生解码器本来就是一个 curl chunk 一个 chunk 地流式处理，这个设置已经没有可配置的余地，因此被废弃。写侧，binary 驱动现在会在缓冲的 `INSERT`/`COPY FROM` 数据超过 64MiB 时刷出（[#303](https://github.com/ClickHouse/pg_clickhouse/pull/303)），而不是把整批数据都攥在内存里。两个驱动都获得了显式的 `compression`（none/lz4/zstd）（[#268](https://github.com/ClickHouse/pg_clickhouse/pull/268)）与 TLS 控制（`secure` = on/off/auto、`min_tls_version`）（[#272](https://github.com/ClickHouse/pg_clickhouse/pull/272)），取代了此前从主机名与端口推断 TLS 的启发式规则。类型覆盖也变宽了：两个驱动的读与写都支持多维数组（[#233](https://github.com/ClickHouse/pg_clickhouse/pull/233)），binary 协议下可以插入 `Array(Nullable(T))`（[#316](https://github.com/ClickHouse/pg_clickhouse/pull/316)）。

两个驱动共用同一条二进制编码路径，也是这一轮能做出若干可靠性修复的原因。binary 驱动上的并发 foreign scan（比如一个相关子查询，或跨两张外部表的嵌套循环连接）过去会在一条共享连接上互相碰撞并崩溃；现在每个并发扫描都有自己的连接（[#296](https://github.com/ClickHouse/pg_clickhouse/pull/296)），这也顺带修掉了一个相关的 use-after-free（发生在外来扫描被重新扫描时的批内存上下文里）。我们还修了一种特定查询结构在执行期失败的问题，原因是选择以哪个用户执行查询时挑到了非法的 relation OID（[#319](https://github.com/ClickHouse/pg_clickhouse/pull/319)）。

再往细里说，我们还修掉了通过 HTTP 插入时间戳时丢失亚秒精度的问题（[#300](https://github.com/ClickHouse/pg_clickhouse/pull/300)），最后，一次范围更广的代码库静态分析扫出了另外几个潜伏 bug 并已修复（[#313](https://github.com/ClickHouse/pg_clickhouse/pull/313)）；这些在生产里还没暴露过，但在暴露之前修掉是值得的。

## 新增的能力面

还有几项新增扩展了你能**做**的事，而不只是自动下推的范围：`clickhouse_query(server, sql)` 可以对一个已配置的 server 执行任意查询，并按你给的列定义列表为结果定型，现在也支持 binary 驱动了（[#309](https://github.com/ClickHouse/pg_clickhouse/pull/309)）。那个列定义列表无法省掉（Postgres 需要在开始取行之前就知道行的形状），但这也意味着 `clickhouse_query()` 没法执行 `CREATE TABLE` 这类不返回行、也没有形状可声明的语句。这正是它新的搭档 `clickhouse_perform(server, sql)` 的用途：一个用 `CALL` 而不是 `SELECT` 调用的过程，专供那些为了副作用而不是为了取行而执行的语句（[#329](https://github.com/ClickHouse/pg_clickhouse/pull/329)）。此外，主要供条件逻辑内部使用，`clickhouse_server_version(server)` 会报告所连服务端的版本（[#293](https://github.com/ClickHouse/pg_clickhouse/pull/293)）。

如果你一直用 `clickhouse_raw_query()` 做这件事，它现在已废弃，下个版本会被移除（[#329](https://github.com/ClickHouse/pg_clickhouse/pull/329)）。改用 `clickhouse_query()` 或 `CALL clickhouse_perform()`；两者都走已配置的 foreign server，自带连接处理与驱动选择，而不是一条原始的、临时拼出的连接串。

## 旧的能力面

过去几个版本里的不少特性我们都在别处写过，但忘了在这里提，现在补上以正视听。

* **JSON：**
  * **运算符与函数：** `->`/`->>` 与 `jsonb_extract_path[_text]()` 映射到 ClickHouse 的[子列语法](https://clickhouse.com/docs/sql-reference/data-types/newjson#reading-json-paths-as-sub-columns)（[#169](https://github.com/ClickHouse/pg_clickhouse/pull/169)、[#176](https://github.com/ClickHouse/pg_clickhouse/pull/176)）。
  * **类型：** ClickHouse 原生的 `JSON` 类型映射到 Postgres 的 `json`，运算符支持相同。

* **数组：**
  * **新函数与运算符：** 十多个函数可以下推：
    * `array_cat`
    * `append`
    * `remove`
    * `to_string`
    * `length`
    * `hasAll`/`hasAny`，对应 `@>`/`<@`/`&&`
    * 切片语法（`arr[L:U]`）对应 `arraySlice()`
    * 还有更多……

* **聚合：**
  * **窗口函数（[#175](https://github.com/ClickHouse/pg_clickhouse/pull/175)）：** 整套都可以下推，包括下面这些及其同类：
    * `ROW_NUMBER`
    * `RANK`
    * `LEAD`/`LAG`
    * `NTILE`
  * **布尔与字符串**（[#184](https://github.com/ClickHouse/pg_clickhouse/pull/184)）：`bool_and`、`bool_or`、`string_agg`

* **其他：**
  * 带格式字符串校验的 `to_char()`（[#244](https://github.com/ClickHouse/pg_clickhouse/pull/244)）
  * `split_part()`（[#206](https://github.com/ClickHouse/pg_clickhouse/pull/206)）
  * `fuzzystrmatch` 的 `soundex()`/`levenshtein()`（[#210](https://github.com/ClickHouse/pg_clickhouse/pull/210)）。

## 还剩什么

除了剩下的六条 TPC-H 查询，[最初的路线图](https://clickhouse.com/blog/introducing-pg_clickhouse#semi-join-pushdown)里还有不少没做：尚未覆盖的 PostgreSQL 函数、轻量级 `DELETE`/`UPDATE`，以及 `UNION` 下推。挡在 Q15/16/18/20 前面的「连接两侧的连接树」限制是最关键的一块，如果下个版本没能把六条全清掉，它自然就是本系列下一篇的主题。

---

## 总结

- **TPC-H 计分板是这套工程的度量尺**：从 12/22 到 16/22，剩下 6 条的共同障碍是「连接的输入本身又是连接」，反解析器还不会在两侧各走一遍连接树。这不是新特性缺失，而是同一个能力的最后一段。
- **`SubPlan` 下推是这一版的分水岭**：此前子查询只能逐行往返，Q17 的 32.7 秒就是这么来的；下推后 37 毫秒，比原生 PostgreSQL 的 2.1 秒还快一个多数量级。
- **`NOT IN` 说明了「下推」真正的风险**：两值逻辑与三值逻辑的差异不会让查询报错，只会让结果错——`WHERE NOT IN` 多返回行、`GROUP BY` 把 NULL 组并进 FALSE。守卫必须加，但不能无脑加。
- **`transform_null_in 0` 是这套守卫的前提条件**：它被写进默认 `session_settings`，因为服务端一个 profile 就能把这个前提推翻，让守卫失效而查询看起来一切正常。
- **HTTP 驱动的 `fetch_size` 已废弃**：两个驱动都改走 Native 格式，按 curl chunk 流式处理，没有批量参数可调了；写侧则改成超过 64MiB 就刷出。
- 一句话：这一版把「子查询」从不可下推的类别里划掉了，代价是必须先把两套 NULL 语义对齐。
