# Git 提交与我们的社区

> 原文标题：Git commits and our community
> 原文链接：https://clickhouse.com/blog/clickhouse-git-community-commits
> 发布日期：2022-11-14
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 自带 `git-import` 工具，能把任意 Git 仓库导出成 `commits`、`file_changes`、`line_changes` 三张 TSV 表；截至 2022-11-08，ClickHouse 仓库解出 **266,051** 次提交与 **7,535,157** 条行级变更。
- 三张表里体量最大、也最关键的是 `line_changes`（2.7G / 753 万行）：它记录每一行的每一次插入（`sign=1`）和删除（`sign=-1`），并带上这一行上一次变更的信息。
- GitHub archive 数据集只覆盖 issue、star、PR、event 这一层，不追踪代码级细节；要分析提交历史只能自己跑 `git-import`。
- 工具给出的最难题是重建 `git blame`：ClickHouse 当时还没有 `arrayFold`、`arrayReduce` 这类带状态迭代的函数，官方文档只给了一个"可用于高层分析"的近似解。
- 官方公开征集更好的解法：第一个给出答案的人得一件 T 恤，2022-12-14 截止，届时若仍无精确解则取最接近且已被接受的方案。
- ClickHouse 仓库的这份数据已经灌进 [play.clickhouse.com](https://sql.clickhouse.com?query_id=DCQPNPAIMAQXRLHYURLKVJ) 的 `git_clickhouse` 库，社区可以直接跑示例查询。

## 导读

这是一篇面向社区的工具介绍兼征解贴：作者先说明为什么官方的 GitHub archive 数据集不够用（它不落到代码行这一层），再介绍 ClickHouse 发行版自带的 `git-import` 工具如何把任意仓库导成三张可分折的 TSV 表。文章列出了 ClickHouse 仓库在 2022 年 11 月的真实数据规模，并把工具自带的问题清单里最难的一道——用 SQL 重建 `git blame`——单拎出来，配上一份悬赏和几条踩坑提示。读完你会知道这套数据能回答什么问题、`line_changes` 表为什么是核心，以及这道题难在哪里。

---

![community-is-strength.jpg](https://clickhouse.com/uploads/community_is_strength_65569fbe5b.jpg)

这是我们新系列的第一篇，之后会陆续挑出一些有意思的查询，分享与 ClickHouse 相关的技巧和窍门。前几篇我们先聚焦于用 ClickHouse 发行版里附带的 `git-import` 工具分析 ClickHouse 仓库本身。

## 引言

在这篇文章里，我们想回馈社区一些洞察。[GitHub archive](https://ghe.clickhouse.tech/) 数据集作为示例和演示的基础已经有一段时间了。它是个很好的资源，但它并不追踪仓库在代码层面的细节——比如提交、以及代码行的变更——而是聚焦于 issue、star、PR 和 event。与此同时，Git 自带的洞察（通过 pulse）虽然有意思，但并不完整……而用 ClickHouse 去探索这件事本身，要有趣得多。

幸运的是，ClickHouse 发行版里就附带了一个专治这个问题的工具：`git-import`。

```text
ClickHouse % clickhouse-git-import -h

A tool to extract information from Git repository for analytics.

It dumps the data for the following tables:
- commits - commits with statistics;
- file_changes - files changed in every commit with the info about the change and statistics;
- line_changes - every changed line in every changed file in every commit with full info about the line and the information about previous change of this line.

The largest and the most important table is "line_changes".

Run this tool inside your git repository. It will create .tsv files that can be loaded into ClickHouse (or into other DBMS if you dare).
```

对 ClickHouse 仓库而言，截至 2022 年 11 月 8 日，这个工具在几分钟内生成了以下大小的文件：

* `commits.tsv` - 7.8M - 266,051 行
* `file_changes.tsv` - 53M - 266,051 行
* `line_changes.tsv` - 2.7G - 7,535,157 行

你可以为 GitHub 上的任意仓库生成这份数据（Linux 仓库的做法见[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/github#downloading-and-inserting-the-data)），并用下面这些问题作灵感来分析你自己的项目。如果你没时间自己生成数据，我们已经把自家数据灌进了 [play.clickhouse.com](https://sql.clickhouse.com?query_id=DCQPNPAIMAQXRLHYURLKVJ)（注意库名是 `git_clickhouse`），社区可以直接拿示例查询来玩。

> 💡 **译注**：之所以强调 `line_changes` 是"最大也最重要"的一张表，是因为只有它保留了**行级的时间序列**——每一行代码的每次改动都是一条独立记录，带 `sign`（+1 插入 / -1 删除）和指向上一次改动的位置。`commits` 和 `file_changes` 只能回答"谁在什么时候改了什么文件"，而要重建 `git blame` 这种"当前每一行由谁引入"的问题，必须沿着行级变更做一次次有状态的折叠（fold），这也是为什么官方指出缺少 `arrayFold` 这类迭代函数会让精确解法变得困难。

## 已回答的问题

这个工具贴心地为你准备了一些可以回答的问题。我们针对 ClickHouse 仓库回答了这些问题，另外还补充了一些我们自己感兴趣的问题。完整的问题清单和当前答案见[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/github)。欢迎你分享对 ClickHouse 以及其他仓库的洞察，也欢迎提交查询和改进！

注意，有些问题相当宽泛、存在多种解释空间，所以我们欢迎替代答案。这份数据本身也是为高层分析目的准备的，它可能因为若干原因而不够精确（例如脏的、断裂的提交流水），这使得某些要求更精确的查询格外困难。不过这不应该影响任何高层面的分析。

在后续文章中，我们会深入一些具体的查询，并展示 ClickHouse 的一系列功能。现在，我们想邀请大家来解一道工具建议的问题——它当前的答案还有改进空间……

## 一道挑战题

工具抛出的最具挑战性的查询，大概是重建 `git blame` 命令。回顾一下：`git blame` 显示当前文件，并为给定文件的每一行标注最后一次修改该行的版本信息。例如：

```text
ClickHouse % git blame src/Storages/StorageReplicatedMergeTree.cpp | head

Blaming lines: 100% (8630/8630), done.
cdeda4ab915 src/Storages/StorageReplicatedMergeTree.cpp      (Alexey Milovidov     2020-04-15 23:28:05 +0300    1) #include <Core/Defines.h>
cdeda4ab915 src/Storages/StorageReplicatedMergeTree.cpp      (Alexey Milovidov     2020-04-15 23:28:05 +0300    2)
b40d9200d20 src/Storages/StorageReplicatedMergeTree.cpp      (Anton Popov          2022-10-23 03:29:26 +0000    3) #include <cstddef>
210882b9c4d src/Storages/StorageReplicatedMergeTree.cpp      (alesapin             2022-10-03 23:30:50 +0200    4) #include <ranges>
4c391f8e994 src/Storages/StorageReplicatedMergeTree.cpp      (Mike Kot             2021-06-20 11:24:43 +0300    5) #include "Common/hex.h"
a6ca9f266f1 dbms/src/Storages/StorageReplicatedMergeTree.cpp (Alexey Milovidov     2019-05-03 05:00:57 +0300    6) #include <Common/Macros.h>
a6ca9f266f1 dbms/src/Storages/StorageReplicatedMergeTree.cpp (Alexey Milovidov     2019-05-03 05:00:57 +0300    7) #include <Common/StringUtils/StringUtils.h>
3e5ef56644b dbms/src/Storages/StorageReplicatedMergeTree.cpp (Alexander Burmak     2019-11-27 12:39:44 +0300    8) #include <Common/ZooKeeper/KeeperException.h>
3e5ef56644b dbms/src/Storages/StorageReplicatedMergeTree.cpp (Alexander Burmak     2019-11-27 12:39:44 +0300    9) #include <Common/ZooKeeper/Types.h>
3e5ef56644b dbms/src/Storages/StorageReplicatedMergeTree.cpp (Alexander Burmak     2019-11-27 12:39:44 +0300   10) #include <Common/escapeForFileName.h>
```

从一串提交历史里重建它格外困难——尤其因为 ClickHouse 当时还没有 `arrayFold` 或 `arrayReduce` 这类能带着当前状态迭代的函数。我们的文档里有一个[近似解](https://clickhouse.com/docs/en/getting-started/example-datasets/github/#git-blame)，适用于高层分析，但我们希望你能把它改进。

我们把这道题留给读者——第一个给出答案的人可得一件 T 恤——在 Twitter 上 @ClickHouse，或发邮件到 [community@clickhouse.com](mailto:community@clickhouse.com)，标题写 "git blame solution"，也可以直接在[文档页](https://github.com/ClickHouse/ClickHouse/blob/master/docs/en/getting-started/example-datasets/github.md)上提 PR。

几点提示：

* 拿你的查询结果与 `git-blame` 对比时，确保检出的是这份数据生成时所对应的那个提交——如果用 play，最新提交见[这里](https://sql.clickhouse.com?query_id=7ARCDLHQCESYBP3INDPTVO)。这与[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/github#downloading-and-inserting-the-data)提供的分布式数据集是同一个版本。
* 另外要考虑文件可能被重命名，因此变更会记录在不同的路径下。这个问题我们已经用一个 UDF 帮你解决了，它可以给出完整的变更历史。见[这里](https://clickhouse.com/docs/en/getting-started/example-datasets/github#line-by-line-commit-history-of-a-file)。
* `line_changes` 表为每一次行变更保存一行——见 `line` 字段，以及时间和提交信息。`sign` 字段表示这些行是插入（1）还是删除（-1）。
* 一行的插入或删除，会让当时所有后续行的位置分别偏移 +1 或 -1。

由于提交流水本身的问题，对所有文件都给出完全精确的答案是不太可能的。因此，一个接近正确、并把差异归因于数据本身的答案也会被接受。如果到 12 月 14 日仍无人提交精确解，则最接近的、当前已被接受的方案获胜。

想参与的同学，ClickHouse Cloud 是个很好的起点——起一个集群，[加载数据](https://clickhouse.com/docs/en/getting-started/example-datasets/github/#downloading-and-inserting-the-data)，基础设施交给我们，你只管写查询！

## 结论

本篇我们介绍了 `git-import` 工具，并抛出了一道面向社区的查询题，奖品是一件 T 恤！我们鼓励读者去看看完整的问题清单和当前答案，也希望社区能从这份数据里获得价值。后续文章我们会深入一些具体查询。

---

## 总结

- **`git-import` 是 ClickHouse 发行版自带的工具**，在仓库根目录跑一次就产出三张 TSV：`commits`、`file_changes`、`line_changes`，可直接 `INSERT` 进 ClickHouse。
- **`line_changes` 是分析的核心**：行级粒度、带 `sign`、带"上一次变更"的指针，间接地保留了整段代码演进史；代价是体量最大（ClickHouse 仓库 2.7G / 753 万行）。
- **GitHub archive 与这份数据互补**：前者适合 issue/PR/star 这类协作层面分析，后者才落到代码行；两者都需要自己动手准备，官方已把 ClickHouse 的版本托管在 play.clickhouse.com 的 `git_clickhouse` 库。
- **重建 `git blame` 的难点是有状态折叠**：行号会随插入/删除持续漂移，加上文件重命名、断裂的提交历史，纯 SQL 精确重建在 2022 年还缺 `arrayFold` 这类迭代函数，官方只给了近似解。
- **数据精度要主动声明**：脏历史会让精确查询失真，用于高层分析没问题，用于逐行归属则必须说明偏差来源。
