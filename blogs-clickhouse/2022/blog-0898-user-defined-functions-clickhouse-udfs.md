# ClickHouse Cloud 中的用户自定义函数（UDF）

> 原文标题：User-defined functions in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/user-defined-functions-clickhouse-udfs
> 发布日期：2022-12-07

---

## 核心要点

- ClickHouse 的 SQL [用户自定义函数](https://clickhouse.com/docs/en/sql-reference/statements/create/function/)用 `CREATE FUNCTION <name> AS (参数) -> lambda 表达式` 定义，可像内置函数一样在查询里使用；该能力当时刚在 ClickHouse Cloud 开放。
- UDF 内可以内嵌子查询，因此能把「查表」这件事包进函数里——这是本例能用函数追溯文件重命名链的关键。
- ClickHouse UDF **不支持递归**，作者用手工展开 N 层的方式绕过：`file_path_history` 一路调用到 `file_path_history_05`，最深支持 5 次重命名。
- 终止条件有两条：子查询返回 `NULL`（说明再无重命名记录），或到达深度上限（第 5 层函数直接返回 `[n]`，不再继续）。
- 最终结果是一个路径数组，可以直接喂给 `WHERE path IN (...)`，把「某个文件从 2020 年更名至今的完整提交历史」一次查出来。
- 该问题的另一种解法是在写入侧给所有提交补一个稳定的 file id；作者明确承认那才是更干净的做法，本例的目的只是演示 UDF。

## 导读

这篇短文出自 ClickHouse 的「小查询」系列，用 ClickHouse 自己的 git 仓库数据演示 SQL 用户自定义函数（UDF）能做什么。要解决的问题很具体：一个文件改过好几次名，如何查它跨所有历史名字的完整提交记录。ClickHouse 不支持递归 CTE，UDF 又不支持递归调用，于是作者用「把函数手工展开成 6 个」的办法实现了一条有深度上限的递归。读完之后你会拿到 UDF 的定义语法、内嵌子查询的写法、以及「用数组拼装路径链再 `IN` 回去」这个可复用的套路。

---

![paths.jpg](https://clickhouse.com/uploads/large_paths_048c3b3e47.jpg)

本文延续我们的小篇幅系列，专门挑出有意思的查询，分享与 ClickHouse 相关的技巧和窍门。

**想在 ClickHouse Cloud 里试试 UDF？[立即开始](https://clickhouse.cloud/signUp?loc=blog)，享受 30 天 300 美元免费额度。**

## 引言

今天我们聚焦一个查询：它基于 ClickHouse 的 `git-import` 工具从 Git 数据中捕获的 ClickHouse 仓库信息，该数据集已经在[本系列的上一篇文章](https://clickhouse.com/blog/clickhouse-git-community-commits)里介绍过。这个查询用到了 ClickHouse 的一个强大特性：SQL [用户自定义函数](https://clickhouse.com/docs/en/sql-reference/statements/create/function/)，我们最近刚把它在 ClickHouse Cloud 中开放出来！

本文里我们会写一个查询，展示 ClickHouse 仓库中某个文件的完整提交历史。这个查询会用到一个 UDF 来处理文件重命名。我们的最终方案[已收录在文档中](https://clickhouse.com/docs/en/getting-started/example-datasets/github#line-by-line-commit-history-of-a-file)，也欢迎你提出改进。

本文所有示例都可以在 [play.clickhouse.com](https://sql.clickhouse.com?query_id=DCQPNPAIMAQXRLHYURLKVJ) 环境复现（见 `git_clickhouse` 数据库）。另外，如果你想更深入地挖掘这份数据集，[ClickHouse Cloud](https://clickhouse.com/cloud) 是个很好的起点，而且现在已经支持 UDF——用免费试用开一个集群，[把数据加载进去](https://clickhouse.com/docs/en/getting-started/example-datasets/github/#downloading-and-inserting-the-data)，基础设施交给我们，你只管开始查询。

## UDF 复习

用户自定义函数（UDF）让用户能够扩展 ClickHouse 的行为：通过创建可利用 SQL 构造和函数的 lambda 表达式，这些函数随后就能像任何内置函数一样在查询中使用。

要创建 UDF，我们用 `CREATE FUNCTION <name>` 语法，并把方法签名写成 lambda 表达式。最简单的情况下，它可能长这样——根据数字的奇偶性返回字符串 `odd` 或 `even`：

```sql
CREATE FUNCTION parity_str AS (n) -> if(n % 2, 'odd', 'even');

SELECT
    number,
    parity_str(number)
FROM numbers(5)

┌─number─┬─if(modulo(number, 2), 'odd', 'even')─┐
│      0 │ even                                 │
│      1 │ odd                                  │
│      2 │ even                                 │
│      3 │ odd                                  │
│      4 │ even                                 │
└────────┴──────────────────────────────────────┘
```

这是刻意做得很简单的版本。后面我们会演示，这类函数可以复杂得多。

## 问题

我们的 `git-import` 会基于仓库的 git 提交历史，为若干张表生成数据。其中 `file_changes` 表里，一次提交中每个被改动的文件对应一行。因此一次改动了多个文件的提交会产生多行，这让我们能用一条简单的 SELECT 构造出[单个文件的历史](https://clickhouse.com/docs/en/getting-started/example-datasets/github/#history-of-a-single-file)。例如下面我们看 `ReplicatedMergeTree` 的近期提交：

```sql
SELECT
    time,
    substring(commit_hash, 1, 11) AS commit,
    change_type,
    author,
    lines_added AS added,
    lines_deleted AS deleted
FROM git.file_changes
WHERE path = 'src/Storages/StorageReplicatedMergeTree.cpp'
ORDER BY time DESC
LIMIT 5


┌────────────────time─┬─commit──────┬─change_type─┬─author─────────────┬─added─┬─deleted─┐
│ 2022-10-30 16:30:51 │ c68ab231f91 │ Modify      │ Alexander Tokmakov │    13 │      10 │
│ 2022-10-23 16:24:20 │ b40d9200d20 │ Modify      │ Anton Popov        │    28 │      30 │
│ 2022-10-23 01:23:15 │ 56e5daba0c9 │ Modify      │ Anton Popov        │    28 │      44 │
│ 2022-10-21 13:35:37 │ 851f556d65a │ Modify      │ Igor Nikonov       │     3 │       2 │
│ 2022-10-21 13:02:52 │ 13d31eefbc3 │ Modify      │ Igor Nikonov       │     4 │       4 │
└─────────────────────┴─────────────┴─────────────┴────────────────────┴───────┴─────────┘

5 rows in set. Elapsed: 0.011 sec. Processed 3.91 thousand rows, 704.14 KB (350.59 thousand rows/s., 63.19 MB/s.)
```

这种做法在提交发生重命名之前是有效的。重命名由 `change_type` 取值 `Rename` 表示。如下所示，`path` 列保存文件的新名字（后续修改提交也用它），而原名只在重命名那一行的 `old_path` 列里出现。

```sql
SELECT
    time,
    substring(commit_hash, 1, 11) AS commit,
    change_type,
    path,
    old_path
FROM git.file_changes
WHERE path = 'src/Storages/StorageReplicatedMergeTree.cpp'
ORDER BY time ASC
LIMIT 2
FORMAT Vertical

Row 1:
──────
time:        2020-04-03 16:14:31
commit:      06446b4f08a
change_type: Rename
path:        src/Storages/StorageReplicatedMergeTree.cpp
old_path:    dbms/Storages/StorageReplicatedMergeTree.cpp

Row 2:
──────
time:        2020-04-07 16:28:29
commit:      82a87bc0d2d
change_type: Modify
path:        src/Storages/StorageReplicatedMergeTree.cpp
old_path:

2 rows in set. Elapsed: 0.009 sec. Processed 122.88 thousand rows, 7.93 MB (13.46 million rows/s., 867.97 MB/s.)
```

我们当然可以改动查询，让它同时匹配 `old_path` 和 `path`，如下面这样，但这样只支持一次重命名。这类问题通常会用递归 CTE 解决，而 ClickHouse 并不支持递归 CTE。

```
path = 'src/Storages/StorageReplicatedMergeTree.cpp' OR old_path = 'src/Storages/StorageReplicatedMergeTree.cpp`
```

理想情况下，我们想沿着完整的重命名层级递归下去，收集全部文件名。然后只需把限制条件改成 `path IN (文件名集合)`。为此我们会用一个 UDF。

注意：这个问题也可以在数据插入阶段解决。我们可以改原始 `git-import` 工具，给所有提交都加上一个权威的 file id，这样所有提交上这个字段的取值都一致。但请配合我们一下，假设我们做不到 :)

## 创建 UDF

在我们的场景里，需要一种递归行为：函数调用自身——每次传入上一个路径名，并找出下一次重命名事件。

![udf.png](https://clickhouse.com/uploads/udf_d5b6bbf4ac.png)

不幸的是，ClickHouse UDF 目前不支持递归。我们可以通过把函数写 N 遍、每个函数调用另一个来绕过这个限制。这会把重命名深度限制在 N，但对我们的用例够用。下面我们创建第一个函数，展示整体结构：

```sql
CREATE FUNCTION file_path_history AS n -> if(empty(n), [], arrayConcat([n], file_path_history_01((
    SELECT if(empty(old_path), NULL, old_path)
    FROM git.file_changes
    WHERE (path = n) AND ((change_type = 'Rename') OR (change_type = 'Add'))
    LIMIT 1
))))
```

我们的函数 `file_path_history` 接受感兴趣的文件名作为参数 `n`——首次调用时大概就是当前已知路径。这个路径会通过 `arrayConcat` 与当前结果拼接，同时拼上对下一层的 UDF `file_path_history_01` 的调用结果（我们还没定义它）。我们通过下面这条查询把上一个文件名传给这个函数：

```sql
SELECT if(empty(old_path), Null, old_path) FROM git.file_changes WHERE path = n AND (change_type = 'Rename' OR change_type = 'Add') LIMIT 1
```

接下来的函数 `file_path_history_01` 与前一个非常相似，区别是它会收到用户指定的原文件的旧路径。它再去找这个文件的更早路径，并调用 `file_path_history_02`。这种人工递归会一直持续，直到我们达到最大深度（也就是文件被重命名超过五次），或者某个 SELECT 不再返回结果（实质上是 Null）。

![recursive_udf.png](https://clickhouse.com/uploads/recursive_udf_e4ea7d0146.png)

完整的函数定义如下。注意我们最后一个函数不太一样，它提供的是基准情形：

```sql
CREATE FUNCTION file_path_history AS (n) -> if(empty(n),  [], arrayConcat([n], file_path_history_01((SELECT if(empty(old_path), Null, old_path) FROM git.file_changes WHERE path = n AND (change_type = 'Rename' OR change_type = 'Add') LIMIT 1))));

CREATE FUNCTION file_path_history_01 AS (n) -> if(isNull(n), [], arrayConcat([n], file_path_history_02((SELECT if(empty(old_path), Null, old_path) FROM git.file_changes WHERE path = n AND (change_type = 'Rename' OR change_type = 'Add') LIMIT 1))));

CREATE FUNCTION file_path_history_02 AS (n) -> if(isNull(n), [], arrayConcat([n], file_path_history_03((SELECT if(empty(old_path), Null, old_path) FROM git.file_changes WHERE path = n AND (change_type = 'Rename' OR change_type = 'Add') LIMIT 1))));

CREATE FUNCTION file_path_history_03 AS (n) -> if(isNull(n), [], arrayConcat([n], file_path_history_04((SELECT if(empty(old_path), Null, old_path) FROM git.file_changes WHERE path = n AND (change_type = 'Rename' OR change_type = 'Add') LIMIT 1))));

CREATE FUNCTION file_path_history_04 AS (n) -> if(isNull(n), [], arrayConcat([n], file_path_history_05((SELECT if(empty(old_path), Null, old_path) FROM git.file_changes WHERE path = n AND (change_type = 'Rename' OR change_type = 'Add') LIMIT 1))));

CREATE FUNCTION file_path_history_05 AS (n) -> if(isNull(n), [], [n]);
```

{{< figure src="/images/posts/clickhouse/blog-0898-user-defined-functions-clickhouse-udfs/01-flow.svg" caption="人工递归的链路：每层函数先查一次 file_changes 拿到 old_path，用 arrayConcat 累积当前路径，再把 old_path 传给下一层；返回 Null 或走到第 5 层就终止，最终层层回收成一个路径数组。" >}}

> 💡 **译注**：为什么非得手工展开成 6 个函数，而不是「让函数调用自己」？因为 UDF 在定义期就要解析出确定的调用图：`CREATE FUNCTION` 的函数体里引用一个尚不存在的函数会直接报错，而自引用又构成循环依赖，所以 ClickHouse 只能禁止递归。手工展开的本质是**把递归改成有界展开**——每一层都是独立的、可解析的具名函数，深度上限被硬编码进定义里。代价很明显：要支持 6 次重命名就得再写一个 `_06`；但换来的是查询优化器能像对待普通函数一样处理它，不必引入运行时栈。另外注意终止条件写成 `isNull(n)` 而不是 `empty(n)`：`old_path` 为空字符串时经 `if(empty(...), Null, ...)` 变成了真正的 NULL，两个判定不能混用。

## 使用我们的函数

现在我们可以像用任何函数一样使用 `file_path_history`。下面我们拿到 Replicated Merge Tree 的完整路径历史。

```sql
SELECT file_path_history('src/Storages/StorageReplicatedMergeTree.cpp') AS paths
FORMAT Vertical

Row 1:
──────
paths: ['src/Storages/StorageReplicatedMergeTree.cpp',
'dbms/Storages/StorageReplicatedMergeTree.cpp',
'dbms/src/Storages/StorageReplicatedMergeTree.cpp']

1 row in set. Elapsed: 0.041 sec. Processed 286.72 thousand rows, 20.11 MB (6.99 million rows/s., 490.36 MB/s.)
```

现在我们也可以把这个函数用回原来的查询里，拿到一个文件的完整提交历史，从而解决最开始的问题。下面我们把查询稍微改一下，让每个文件名返回两条提交。

```sql
SELECT
    time,
    substring(commit_hash, 1, 11) AS commit,
    path
FROM git.file_changes
WHERE path IN file_path_history('src/Storages/StorageReplicatedMergeTree.cpp')
ORDER BY time DESC
LIMIT 2 BY path

┌────────────────time─┬─commit──────┬─path─────────────────────────────────────────────┐
│ 2022-10-30 16:30:51 │ c68ab231f91 │ src/Storages/StorageReplicatedMergeTree.cpp      │
│ 2022-10-23 16:24:20 │ b40d9200d20 │ src/Storages/StorageReplicatedMergeTree.cpp      │
│ 2020-04-03 15:21:24 │ 38a50f44d34 │ dbms/Storages/StorageReplicatedMergeTree.cpp     │
│ 2020-04-02 17:11:10 │ 5b133dd1ce7 │ dbms/Storages/StorageReplicatedMergeTree.cpp     │
│ 2020-04-01 19:21:27 │ 1d5a77c1132 │ dbms/src/Storages/StorageReplicatedMergeTree.cpp │
│ 2020-04-01 13:43:09 │ 46322370c00 │ dbms/src/Storages/StorageReplicatedMergeTree.cpp │
└─────────────────────┴─────────────┴──────────────────────────────────────────────────┘

6 rows in set. Elapsed: 0.079 sec. Processed 552.77 thousand rows, 47.69 MB (6.96 million rows/s., 600.46 MB/s.)
```

## 结语

本文我们演示了如何用用户自定义函数扩展 ClickHouse 的行为，来解决那些原本棘手的查询。该能力现在已在 ClickHouse Cloud 中可用，我们很想听听你自己是怎么用 UDF 的！

## 总结

- **UDF 的边界要心里有数：** `CREATE FUNCTION` 只支持 lambda 表达式，可以内嵌子查询，但不支持递归；需要递归语义时，只能展开成有限层数的具名函数。
- **「把子查询塞进函数」是这个例子的技巧核心：** 正因为 UDF 能内嵌 `SELECT`，才能把「按路径查 next 名字」封装成一个纯函数式调用，再逐层串起来。
- **终止条件必须显式写出：** 最后一层函数不再调用下一层，而是直接返回 `[n]`，否则展开链没有基准情形；同时用 `isNull` 判断 NULL，不要和 `empty` 混用。
- **产物是数组，天然能回灌到查询里：** `WHERE path IN file_path_history(...)` 的写法比手工拼 `OR old_path = ...` 可扩展得多，支持任意次重命名（在深度上限内）。
- **更好的解法通常在写入侧：** 作者自己指出，给每次提交补一个稳定的 file id 才是根治办法；本例只是把 UDF 当作不改动上游时的分析侧补救手段。
- **适用边界：** 手工展开意味着深度写死，源数据里出现第 6 次重命名就会静默截断——生产上用它之前，最好先确认历史重命名深度不会超过定义层数。
