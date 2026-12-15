# 用窗口函数与数组函数分析 Git 提交序列

> 原文标题：Window and array functions for Git commit sequences
> 原文链接：https://clickhouse.com/blog/clickhouse-window-array-functions-git-commits
> 发布日期：2022-11-16
> 原文作者：Dale McDiarmid and Tom Schreiber

---

## 核心要点

- 窗口函数自 ClickHouse **21.5** 起可用，能在不把行合并成单行输出的前提下，基于「当前行周围的行」做计算。
- 解题分两步：先用 `PARTITION BY author` + `ROWS BETWEEN 1 PRECEDING AND CURRENT ROW` 的 `any(day)` 造出「上一次提交日」，再用 `dateDiff` + `if` 把它变成 0/1 的 `consecutive` 列。
- 第二步把 0/1 序列交给数组函数：`groupArray` 聚成数组、`arraySplit` 按 0 切段、`arrayMap` 求各段长度、`arrayMax` 取最大值再减 1。
- 在 ClickHouse 自身的 61.90 千行提交数据上，完整查询耗时 **0.028 秒**，直接给出连续提交天数排名。
- 最终答案：`kssenii` 以 **32 天**连续提交位居第一，Alexey Milovidov 以 30 天紧随其后。
- 这套「窗口函数造差分 + 数组函数找连续段」的模式可以迁移到任何序列型数据，不限于 Git 记录。

## 导读

这篇文章回答一个看起来很像面试题的问题：谁在 ClickHouse 仓库里连续提交的天数最多？作者用这道题同时演示两类能力——窗口函数如何在分区内看到相邻行，数组函数如何把一串 0/1 切成连续段并取最长。关键不在于写出那条 SQL，而在于理解为什么必须先用 `ORDER BY` 给分区排序、为什么 `arraySplit` 的结果要减 1。读完你可以把同样的两步法套到登录连续天数、监控连续告警、设备连续在线时长这类序列问题上。

---

![window-function-2.jpg](https://clickhouse.com/uploads/large_window_function_2_d386c8752c.jpg)

## 引言

在今天的文章里，我们聚焦一个针对 ClickHouse 仓库分析的查询。它基于 ClickHouse 随附的 `git-import` 工具抓取的数据，并已在[本系列上一篇文章](https://clickhouse.com/blog/clickhouse-git-community-commits)中介绍过。这个查询用到了 ClickHouse 的两项强大能力：窗口函数与数组函数。

窗口函数从 21.5 起就在 ClickHouse 中可用。[PostgreSQL 的文档](https://www.postgresql.org/docs/9.1/tutorial-window.html)很好地总结了这项 SQL 能力：

> 窗口函数对一组与当前行存在某种关联的表行执行计算。这在类型上与聚合函数所做的计算类似。但与普通聚合函数不同，使用窗口函数不会让行被归并成一行输出——行会保留各自的身份。窗口函数能够访问的不只是查询结果中的当前行。

我们常常发现新用户借助一个例子能更充分地理解这项能力的威力及其核心概念。本文会用「哪位作者的提交连续天数最多？」这一问题的解法来介绍窗口函数，该问题来自我们最近对 ClickHouse Git 仓库的分析。这个查询同时也让我们有机会用上[数组函数](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/#arraycountfunc-arr1-)：当某个特定算子不存在时，有经验的用户会求助的 ClickHouse 强大特性。

所有示例都可以在我们的 [play.clickhouse.com](https://sql.clickhouse.com?query_id=DCQPNPAIMAQXRLHYURLKVJ) 环境中复现（见 `git_clickhouse` 数据库）。另外，如果你想更深入地研究这份数据集，[ClickHouse Cloud](https://clickhouse.com/cloud) 是个不错的起点——用免费试用起一个集群，[把数据加载进去](https://clickhouse.com/docs/en/getting-started/example-datasets/github/#downloading-and-inserting-the-data)，基础设施交给我们，然后开始查询。

## 构造序列

窗口函数允许用户基于当前查询结果中捕获的周边行，对当前行执行计算。参与计算的行数由一个「窗口」控制，窗口可以用 `ROWS` 或 `RANGE` 定义。还可以针对某一列的每个唯一值分别创建窗口——与聚合函数类似，通过 `PARTITION BY` 子句实现。随后可以对窗口内的取值施加某个函数，为当前行算出一个值。下图用一些人造数据把窗口这个概念可视化出来。例子中有三列，其中 `country` 列用于把数据分区成多个窗口。

一个显而易见的例子是按国家计算移动平均——下面这个子句计算每个国家最近 5 个点的温度移动平均。

```sql
avg(temperature) OVER (PARTITION BY country ORDER BY day ASC
Rows BETWEEN 5 PRECEDING AND CURRENT ROW) AS moving_avg_temp
```

![window-function-example.png](https://clickhouse.com/uploads/window_function_example_e60ebbc235.png)

语法中有几个关键部分：

* `OVER` 子句创建窗口本身
* `PARTITION BY` 为 `country` 的每个取值创建一个窗口
* `ORDER BY` 控制与当前列同属一组的行的顺序。没有它，结果中其他所有值都会被当作同组
* `ROWS` 子句定义要考虑的行数，也就是所谓的 frame。我们有[多种选项](https://clickhouse.com/docs/en/sql-reference/window-functions/#functions)来定义范围。这里用 `BETWEEN 5 PRECEDING AND CURRENT ROW` 指定一个从前 5 行到当前行的 frame（见上图中橙色高亮的部分）。`RANGE` 子句是它的替代方案，把行定义成与当前行的某种关系，例如取值差。

现在把这套能力用到我们的 Git 提交上，用它来解决前面的问题。你可能还记得[上一篇博客](https://clickhouse.com/blog/clickhouse-git-community-commits)和[文档](https://clickhouse.com/docs/en/getting-started/example-datasets/github)：`git-import` 工具会为仓库中的每一次提交生成一行。要回答我们的问题，只需要两个字段：`time` 和 `author`。用它们，我们需要每个「作者 / 天」组合一行。这用一个平凡的 `GROUP BY` 配合 [toStartOfDay](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions/#tostartofday) 函数就能解决。

```sql
SELECT author, toStartOfDay(time) AS day
FROM git.commits
GROUP BY author, day
ORDER BY author ASC, day ASC
LIMIT 10
```

```text
┌─author──────────────────────┬─────────────────day─┐
│ 1lann                       │ 2022-03-07 00:00:00 │
│ 20018712                    │ 2020-09-17 00:00:00 │
│ 243f6a8885a308d313198a2e037 │ 2020-12-10 00:00:00 │
│ 3ldar-nasyrov               │ 2021-03-16 00:00:00 │
│ 821008736@qq.com            │ 2019-04-26 00:00:00 │
│ ANDREI STAROVEROV           │ 2021-05-09 00:00:00 │
│ ANDREI STAROVEROV           │ 2021-05-10 00:00:00 │
│ ANDREI STAROVEROV           │ 2021-05-11 00:00:00 │
│ ANDREI STAROVEROV           │ 2021-05-13 00:00:00 │
│ ANDREI STAROVEROV           │ 2021-05-14 00:00:00 │
└─────────────────────────────┴─────────────────────┘

10 rows in set. Elapsed: 0.362 sec. Processed 61.90 thousand rows, 389.87 KB (171.06 thousand rows/s., 1.08 MB/s.)
```

对每一行，我们现在需要判断它是否连续，也就是是否比上一个值晚 1 天。为此需要通过 `PARTITION BY` 为每个作者创建一个窗口，然后简单地用 [any](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/any/) 函数抓取前一行，即：

```sql
any(day) OVER (PARTITION BY author ORDER BY day ASC ROWS BETWEEN 1
PRECEDING AND CURRENT ROW) AS previous_commit
```

我们把这一步可视化在下面。注意 `ORDER BY` 的重要性——它负责对每个分区窗口内的值排序：

![window-function-example-2.png](https://clickhouse.com/uploads/window_function_example_2_9dd318d7f0.png)

现在既然已经有了 `previous_commit` 这一列表示上一天，就可以用 [dateDiff](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions/#date_diff) 函数计算它和当前值相差的天数。最后，我们[用条件表达式](https://clickhouse.com/docs/en/sql-reference/functions/conditional-functions/#if)新增一个 `consecutive` 列——差值为 1 时置 1，否则置 0。

```sql
SELECT
    author,
    toDate(day) as day,
    any(day) OVER (PARTITION BY author ORDER BY day ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS previous_commit,
    dateDiff('day', previous_commit, day) AS day_diff,
    if(day_diff = 1, 1, 0) AS consecutive
FROM
(
   SELECT author, toStartOfDay(time) AS day FROM git.commits GROUP BY author, day ORDER BY author ASC, day ASC
)
LIMIT 10
```

```text
┌─author──────────────────────┬────────day─┬─previous_commit─┬─day_diff─┬─consecutive─┐
│ 1lann                       │ 2022-03-07 │      2022-03-07 │        0 │           0 │
│ 20018712                    │ 2020-09-17 │      2020-09-17 │        0 │           0 │
│ 243f6a8885a308d313198a2e037 │ 2020-12-10 │      2020-12-10 │        0 │           0 │
│ 3ldar-nasyrov               │ 2021-03-16 │      2021-03-16 │        0 │           0 │
│ 821008736@qq.com            │ 2019-04-26 │      2019-04-26 │        0 │           0 │
│ ANDREI STAROVEROV           │ 2021-05-09 │      2021-05-09 │        0 │           0 │
│ ANDREI STAROVEROV           │ 2021-05-10 │      2021-05-09 │        1 │           1 │
│ ANDREI STAROVEROV           │ 2021-05-11 │      2021-05-10 │        1 │           1 │
│ ANDREI STAROVEROV           │ 2021-05-13 │      2021-05-11 │        2 │           0 │
│ ANDREI STAROVEROV           │ 2021-05-14 │      2021-05-13 │        1 │           1 │
└─────────────────────────────┴────────────┴─────────────────┴──────────┴─────────────┘

10 rows in set. Elapsed: 0.020 sec. Processed 61.90 thousand rows, 389.87 KB (3.04 million rows/s., 19.17 MB/s.)
```

到这里，我们的数据已经组织成一种结构，答案本身就藏在里面。我们只需要找出每个作者的 `consecutive` 列中最长的「1」序列。要解决这个问题，我们转向数组函数。

## 统计连续值

数组在 ClickHouse 里是一等公民，可以用[大量函数](https://clickhouse.com/docs/en/sql-reference/functions/array-functions)来处理。这些函数意味着，把数据组织成数组往往是解决看起来很复杂的问题的捷径。把前面的查询放进一个名为 `commit_days` 的 CTE，几行代码就能解决连续 1 的问题：

```sql
WITH commit_days AS
    (
        // earlier query
    )
SELECT
    author,
    arrayMax(arrayMap(x -> length(x), arraySplit(x -> (x = 0), groupArray(consecutive)))) - 1 AS max_consecutive_days
FROM commit_days GROUP BY author ORDER BY max_consecutive_days DESC
LIMIT 10
```

这里发生了很多事情，而它们被一个事实掩盖了：许多数组函数接受[高阶函数](https://clickhouse.com/docs/en/sql-reference/functions/#higher-order-functions)（在这里就是另一个数组函数）作为输入。下面以 `myrcc` 为例，展示它是怎么运作的：

- 用 [groupArray](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference/grouparray/) 函数为每个作者生成一行，`consecutive` 的取值组成一个数组

- 用 [arraySplit](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/#arraysplitfunc-arr1-) 函数把这个数组转成一串子数组，切分依据是一个按 0 拆分的 lambda 条件

- 任何连续的 1 序列都会变成一个以 0 开头的子数组

- 接着由 [arrayMap](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/#arraymapfunc-arr1-) 函数把它转成子数组长度的列表

- 这个列表中的最大值（减 1）实际上就是该作者最长的连续提交序列。[arrayMax](https://clickhouse.com/docs/en/sql-reference/functions/array-functions/#arraymax) 函数让这一步变得轻而易举。

![Bite-sized_git-array-functions_v2.png](https://clickhouse.com/uploads/Bite_sized_git_array_functions_v2_4dec386f4a.png)

把这一切放在一起，我们需要按最大连续天数倒序排列。那么，谁的连续工作天数最长？

```sql
WITH commit_days AS
    (
        SELECT
            author,
            toDate(day) AS day,
            any(day) OVER (PARTITION BY author ORDER BY day ASC ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS previous_commit,
            dateDiff('day', previous_commit, day) AS days_since_last,
            if(days_since_last = 1, 1, 0) AS consecutive
        FROM
        (
            SELECT
                author,
                toStartOfDay(time) AS day
            FROM git.commits
            GROUP BY
                author,
                day
            ORDER BY
                author ASC,
                day ASC
        )
    )
SELECT
    author,
    arrayMax(arrayMap(x -> length(x), arraySplit(x -> (x = 0), groupArray(consecutive)))) - 1 AS max_consecutive_days
FROM commit_days
GROUP BY author
ORDER BY max_consecutive_days DESC
LIMIT 5
```

```text
┌─author───────────┬─max_consecutive_days─┐
│ kssenii          │                   32 │
│ Alexey Milovidov │                   30 │
│ alesapin         │                   26 │
│ Azat Khuzhin     │                   23 │
│ Nikolai Kochetov │                   15 │
└──────────────────┴──────────────────────┘
5 rows in set. Elapsed: 0.028 sec. Processed 61.90 thousand rows, 389.87 KB (2.19 million rows/s., 13.78 MB/s.)
```

恭喜 [Kssenii](https://github.com/kssenii)！

## 结论

本文演示了如何用窗口函数与数组函数解决 ClickHouse 中的序列问题。在我们的例子里，我们找出了在自己仓库中连续提交天数最多的作者。不过，类似的技术也可以应用到其他数据集上，用来发现序列模式。

{{< figure src="/images/posts/clickhouse/blog-0379-clickhouse-window-array-functions-git-commits/01-flow.svg" caption="两步法的数据形态：窗口函数先为每个作者造出「上一次提交日」，再由 dateDiff 与 if 折叠成 0/1 序列；数组函数把这条序列按 0 切成若干连续段，各段长度取最大值减 1 即最长连续天数。" >}}

> 💡 **译注**：为什么一定要减 1？因为 `arraySplit` 的语义是「遇到条件为真就开一个新段」，而序列以 0 开头、段与段之间也由 0 分隔，所以每个含 N 个 1 的连续段都会变成一个长度为 N+1 的子数组（前面多带一个 0）。这也解释了为什么当某个作者只有一天提交、`consecutive` 全是 0 时结果是 -1 而不是 0——原文没有对这个边界做处理，若要严格，应在外面套一个 `greatest(..., 0)`。另外 `ORDER BY` 在窗口里不可省略：没有它，`1 PRECEDING` 取到的是任意一行，`dateDiff` 的结果就没有意义。

## 总结

- 窗口函数的两个关键参数是 `PARTITION BY`（分组边界）和 `ORDER BY`（组内顺序），`ROWS` / `RANGE` 决定 frame 大小；去掉 `ORDER BY` 后「前一行」不再是时间上的前一行。
- `any(day) OVER (... ROWS BETWEEN 1 PRECEDING AND CURRENT ROW)` 是最省事的「取上一个值」写法，不需要自连接。
- `groupArray` → `arraySplit` → `arrayMap` → `arrayMax` 这条链是处理「连续段」的标准套路，可复用于连续登录、连续告警、连续在线时长等场景。
- `arraySplit` 会在每段前保留分隔用的 0，因此长度要减 1；对全 0 序列会产生 -1，需要外层用 `greatest` 兜底。
- 性能上这个查询在 6 万行上只需 28 毫秒，说明高阶数组函数在 ClickHouse 里是向量化执行的，不必担心写成函数嵌套就慢。
- ClickHouse 版本要求：窗口函数需要 21.5 或更高版本。
