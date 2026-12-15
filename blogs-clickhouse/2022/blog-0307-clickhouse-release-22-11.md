# ClickHouse 22.11 发布

> 原文标题：ClickHouse 22.11 Release
> 原文链接：https://clickhouse.com/blog/clickhouse-release-22-11
> 发布日期：2022-12-01

---

## 核心要点

- 22.11 共 **15** 项新特性、**5** 项性能优化、**32** 个 bug 修复。
- 新增 `insert_keeper_max_retries`：单个 block 因与 Keeper/ZooKeeper 断连而失败时不再让整条 INSERT 作废，取值 **5** 足以覆盖大多数场景。
- `s3()`、`file()` 等所有接受路径的表函数现在支持 `**` 递归匹配，配合已有的 `{1..10}` 展开与 `{commits,file-changes}` 集合匹配，可以只读需要的那部分文件。
- 新增一批 Spark 兼容函数，并大幅改动 Python 客户端，Go 与 JS 客户端同步更新。
- 通过 Apache Hudi 与 Delta Lake，`SELECT` 查询可以直接读取数据湖。

## 导读

这是 ClickHouse 22.11 的月度发布说明，重点不是罗列 changelog，而是挑出两个真正会改变日常操作习惯的改动：INSERT 重试和 `**` glob。前者解决的是长时间大批量导入（比如数据迁移）中一个 block 失败就全功尽弃的痛点；后者解决的是分层目录下「只想读特定文件，却被迫全量扫描」的浪费。文章用 GitHub commits 数据集把 glob 的组合用法走了一遍：递归、月份区间展开、仓库集合匹配。读完之后你会知道这两项能力各自解决什么问题、参数该填多少。

---

![22.11 Release.png](https://clickhouse.com/uploads/22_11_Release_6c3186d9b5.png)

又一个月过去了。这当然意味着又一个新的 ClickHouse 版本！

22.11 来了！

和往常一样，我们举办了月度发布网络研讨会，Alexey 在会上分享了版本细节、送出了些周边，我们还留了时间回答社区提问。别忘了报名 22.12 的那场。

如果你想探索这些特性，22.11 已经在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 上线，这是体验新特性最好的方式！让我们替你跑 ClickHouse，你专注在自己的应用上就好。

## 发布摘要

15 项新特性。5 项性能优化。32 个 bug 修复。

如果这还不足以让你想试一试，看看这些头条条目：

* 复合时间间隔（composite time intervals）
* 支持 `**` glob
* 一批 Spark 兼容函数
* INSERT 重试
* 通过 Apache Hudi 与 Delta Lake 为 `SELECT` 查询提供数据湖支持

当然，还有大量性能改进与集成工作，包括 Python 客户端的大量改动，以及 Go 和 JS 客户端的更新。

## 有用链接

* [22.11 发布 changelog](https://clickhouse.com/docs/en/whats-new/changelog/#-clickhouse-release-2211-2022-11-17)
* [ClickHouse Cloud changelog（11 月 29 日，包含 22.11）](https://clickhouse.com/docs/en/whats-new/cloud/#november-29-2022)
* [22.11 发布演示](https://presentations.clickhouse.com/release_22.11/)
* [ClickHouse 22.11 发布网络研讨会](https://www.youtube.com/watch?v=LR-fckOOaFo)

<iframe width="560" height="315" src="https://www.youtube.com/embed/LR-fckOOaFo" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>

## 重试能救你的心情

任何做过大规模数据迁移到 ClickHouse 的人，都应该为 INSERT 重试的加入感到兴奋。在这之前，大批量插入很容易被打断，甚至因为与 ClickHouse Keeper/ZooKeeper 的连接问题（例如资源压力或网络中断）而失败。一条 INSERT 里只要有单个 block 失败，整个请求就失败了。对于长时间运行的插入，例如用 [remoteSecure](https://clickhouse.com/docs/en/sql-reference/table-functions/remote/) 做数据迁移，这可能极其令人沮丧，用户不得不重置自己的状态。现在我们加入了设置 `insert_keeper_max_retries`，让插入能在与 Keeper 重连以及潜在的重启之后存活下来。如果某个 block 在 INSERT 过程中失败，现在会重试；如果重试成功，INSERT 就照常继续。取值 5 应该足够覆盖大多数用例。

> 💡 **译注**：这里的「重试」不是重发整个请求，而是重发失败的那一个 block。ClickHouse 的 INSERT 会按 block 分批向 Keeper 提交，每个 block 有独立的写入意图；Keeper 连接断开时，之前已提交的 block 其实已经在服务端落盘，只是客户端没收到确认。所以重试的安全前提是**块级幂等**——重发的 block 携带相同的去重指纹，服务端据此识别出重复并丢弃。这也是为什么这个设置治的是连接抖动，而不是数据错误：真正写坏的数据重发一百次也不会变对。

## 深入 `**` glob

有时候我们加入一个特性，用户会很惊讶它居然之前没有。这个月带来的就是这种特性：用 glob 模式做递归遍历。现在任何接受路径的表函数都暴露了这项能力。多数用户会发现它在从本地存储或 s3 bucket 读取时特别有价值——无论是为了对文件做临时分析，还是有选择地把数据插入到 ClickHouse 实例。

举个例子说明它有什么用。我们最近[发了一篇博客](https://clickhouse.com/blog/clickhouse-git-community-commits)介绍随 ClickHouse 分发的 `git-import` 工具，它让你为一仓库的提交历史建索引——生成的表结构见[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/github)。我们在一个 s3 bucket 里免费分发 ClickHouse 与 Linux 两个仓库的这份数据，每个仓库一个文件夹，文件按最新的年月命名。我们同时为每张表维护一个单文件版本。后续我们也可能往这里加入更多开源仓库。

```
clickhouse@my-mac ~ % aws s3 ls s3://datasets-documentation/github/commits/
                           PRE clickhouse/
                           PRE linux/



clickhouse@my-mac ~ % aws s3 ls s3://datasets-documentation/github/commits/clickhouse/

2022-11-09 15:16:26          0
2022-11-30 11:53:43    2625584 commits.tsv.xz
2022-11-30 12:06:57       1020 commits_200812.tsv.xz
2022-11-30 12:06:57        268 commits_200901.tsv.xz

…

2022-11-30 11:53:54    4755844 file_changes.tsv.xz
2022-11-30 12:06:59       1304 file_changes_200812.tsv.xz
2022-11-30 12:06:59        300 file_changes_200901.tsv.xz

…

2022-11-30 11:57:40  135037052 line_changes.tsv.xz
2022-11-30 12:07:01      28396 line_changes_200812.tsv.xz
2022-11-30 12:07:01        472 line_changes_200901.tsv.xz

…
```

维护一套分层结构与文件命名策略，好处不只是方便导航。作为 ClickHouse 用户，它让你能用 s3 函数只命中特定的数据子集，从而减少为回答一个查询需要读取的数据量。glob 模式现在把这个能力又放大了一档！

随着 glob 模式的加入，除了此前已支持的能力之外，我们现在还支持用 `**` 模式递归目录：

- 展开模式，例如 `{1..10}`
- 集合匹配，例如 `{commits, file-changes}`

下面用上面的数据演示其中一些能力：

按仓库统计提交数——注意 `**` 用于递归、只匹配提交文件，以及虚拟列 `_path`。

```
SELECT
    splitByChar('/', _path)[-2] AS repository,
    count() AS `number of commits`
FROM s3('https://datasets-documentation.s3.amazonaws.com/github/commits/**/commits.tsv.xz', 'TSV')
GROUP BY _path

┌─repository─┬─number of commits─┐
│ clickhouse │             62785 │
│ linux      │           1046773 │
└────────────┴───────────────────┘

2 rows in set. Elapsed: 6.717 sec. Processed 1.11 million rows, 250.11 MB (165.18 thousand rows/s., 37.23 MB/s.)
```

那如果要按月份统计 2022 年前 6 个月的提交数呢？我们可以加一个 `WHERE` 子句按时间过滤。但那样会读取全部数据，会很慢——这个我们留给读者自己试！而用 glob 模式，我们只读需要的部分……

```
SELECT
    splitByChar('/', _path)[-2] AS repository,
    month,
    count() AS `number of commits`
FROM s3('https://datasets-documentation.s3.amazonaws.com/github/commits/**/commits_2022{01..06}.tsv.xz', 'TSV', 'hash String,author LowCardinality(String), time DateTime, message String, files_added UInt32, files_deleted UInt32, files_renamed UInt32, files_modified UInt32, lines_added UInt32, lines_deleted UInt32, hunks_added UInt32, hunks_removed UInt32, hunks_changed UInt32')
GROUP BY
    _path,
    toStartOfMonth(time) AS month
ORDER BY
    repository ASC,
    month ASC

┌─repository─┬──────month─┬─number of commits─┐
│ clickhouse │ 2022-01-01 │              1085 │
│ clickhouse │ 2022-02-01 │               802 │
│ clickhouse │ 2022-03-01 │              1099 │
│ clickhouse │ 2022-04-01 │              1188 │
│ clickhouse │ 2022-05-01 │              1541 │
│ clickhouse │ 2022-06-01 │              1243 │
│ linux      │ 2022-01-01 │              5374 │
│ linux      │ 2022-02-01 │              6768 │
│ linux      │ 2022-03-01 │              5919 │
│ linux      │ 2022-04-01 │              7232 │
│ linux      │ 2022-05-01 │              7105 │
│ linux      │ 2022-06-01 │              6404 │
└────────────┴────────────┴───────────────────┘

12 rows in set. Elapsed: 3.501 sec. Processed 32.25 thousand rows, 4.95 MB (9.21 thousand rows/s., 1.41 MB/s.)
```

最后，我们用新的集合能力把范围限定在 ClickHouse 与 Linux 的提交上，看看有没有内核提交者也给 ClickHouse 贡献过代码（顺便用了几个数组函数图个乐 :) ——是的，还有更自然的写法）……

```
WITH
    commits AS
    (
        SELECT
            repository,
            author
        FROM s3('https://datasets-documentation.s3.amazonaws.com/github/commits/{linux,clickhouse}/commits_*.tsv.xz', 'TSV', 'hash String,author LowCardinality(String), time DateTime, message String, files_added UInt32, files_deleted UInt32, files_renamed UInt32, files_modified UInt32, lines_added UInt32, lines_deleted UInt32, hunks_added UInt32, hunks_removed UInt32, hunks_changed UInt32')
        GROUP BY
            splitByChar('/', _path)[-2] AS repository,
            author
    ),
    authors AS
    (
        SELECT
            groupArrayIf(author, repository = 'linux') AS linux_authors,
            groupArrayIf(author, repository = 'clickhouse') AS clickhouse_authors
        FROM commits
    )
SELECT arrayJoin(arrayIntersect(linux_authors, clickhouse_authors)) AS common_authors
FROM authors

┌─common_authors──────┐
│ root                │
│ Hui Wang            │
│ Dmitry              │
│ Matwey V. Kornilov  │
│ Salvatore Mesoraca  │
│ Ivan Babrou         │
│ Robert Schulze      │
│ Sergey Kononenko    │
│ Anatoly Pugachev    │
│ Azat Khuzhin        │
│ Ken Chen            │
│ Maxim Nikulin       │
│ Gabriel             │
│ Quanfa Fu           │
│ Rafael David Tinoco │
│ Ben                 │
│ Vladimir            │
│ Jiebin Sun          │
│ George              │
│ Yong Wang           │
│ Dmitry Bilunov      │
│ Ilya                │
└─────────────────────┘
```

这里的结果有点微妙，因为 author 字段（贡献者名字）并不是唯一标识个人的好办法，但我们仍要感谢社区里真正让这份名单变得特别的这些人。

欢迎用 s3 函数和 glob 模式去回答[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/github/)列出的任何问题。

## 总结

- 22.11 的两项改动最值得立刻用起来：`insert_keeper_max_retries` 让长时间大批量导入不再因一次连接抖动全功尽弃，`**` glob 让分层目录下的读取只碰需要的文件。
- `insert_keeper_max_retries = 5` 是官方给出的经验值。它治的是 Keeper 连接抖动，不是数据错误；前提是块级写入幂等。
- glob 的三种能力可以组合：`**` 递归目录、`{01..06}` 展开数值区间、`{linux,clickhouse}` 做集合匹配。组合之后，「按月份只读 6 个文件」这类裁剪是零成本的。
- 用 `s3()` 读对象存储时，虚拟列 `_path` 可以直接参与 `GROUP BY` 和 `splitByChar` 解析，无需额外注册文件来源。
- 同月还有 Spark 兼容函数、Hudi/Delta Lake 数据湖读取、以及 Python 客户端的大幅改动，值得一并看 changelog。
