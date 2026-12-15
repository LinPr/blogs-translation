# 用 ClickHouse 与 Hex 搭建实时分析应用

> 原文标题：Building Real-time Analytics Apps with ClickHouse and Hex
> 原文链接：https://clickhouse.com/blog/building-real-time-applications-with-clickhouse-and-hex-notebook-keeper-engine
> 发布日期：2023-04-07
> 原文作者：Dale McDiarmid

---

## 核心要点

- 用 ClickHouse 自带的 `clickhouse-git-import`（`git-import`）工具，可以把任意 git 仓库的提交历史导成 `commits`、`file_changes`、`line_changes` 三张 TSV。
- 借助「队列 + worker 池 + 共享磁盘」，在 48 核、16 TB 磁盘的机器上跑 25 个 worker 约 24 小时，采完 GitHub 上 **50,035** 个仓库，克隆数据占 **8.2 TB**。
- 入 ClickHouse 后压缩效果显著：`git` 库压缩后 **890.80 GiB**、未压缩 **12.39 TiB**，压缩比 **14.24**；最大的 `line_changes` 表有 **446.9 亿行**。
- 队列用 `KeeperMap` 表引擎 + `keeper_map_strict_mode` 实现了「同一仓库不被重复入队」和「行级更新/删除必须原子」，从而不需要引入 SQS 之类的额外依赖。
- 三张表按仓库名统一存放，`repo_name` 作为排序键第一列，并加 `updated_at MATERIALIZED now()` 用于轮转更新。
- 应用侧用 Hex 的 Logic view / App builder，全程不写代码就把 notebook 发布成交互式应用；局限是单页、线性执行，不适合需要多页动态体验的场景。

## 导读

这是一篇「用一个周末级别的工程把 10 TB 公开数据变成可交互应用」的实录。作者想做一个叫 ClickHub 的东西：输入任意 GitHub 仓库名，就能看到它的提交趋势、贡献者、issue 处理时长、代码增删，甚至「谁删了谁的代码」。数据源是 GitHub 前 5 万个仓库的完整提交历史，采集靠 ClickHouse 自带的 `git-import` 加一个自制的队列—worker 系统。文章的看点有两个：一是怎么只用一个 `KeeperMap` 表就把分布式工作队列做出来（以及为了做到这件事，他们往 ClickHouse 里合了哪些 PR），二是怎么在 Hex 里不写一行代码把 SQL 结果拼成交互式应用。对想自建「仓库分析」或想找 KeeperMap 真实用例的人都够用。

---

## 引言

作为全球最快的分析数据库，我们一直在寻找能帮用户快速、轻松实现在 ClickHouse 之上构建应用的梦想的工具。所以当 [Hex.tech](https://hex.tech/) 宣布支持把 ClickHouse 作为数据源时，我们很兴奋地看到了构建[实时分析应用](https://clickhouse.com/engineering-resources/what-is-real-time-analytics)的潜力。

在[之前的文章](https://clickhouse.com/blog/clickhouse-git-community-commits)里，我们探索过 ClickHouse 的原生工具 `git-import`。这个随 ClickHouse 一起分发的工具能产出任意 git 仓库的完整提交历史——包括文件与行的变更。过去我们用这个工具分析过若干精选仓库，包括 [ClickHouse](https://clickhouse.com/blog/clickhouse-git-community-commits) 与 [Grafana](https://clickhouse.com/blog/introduction-to-clickhouse-and-grafana-webinar)，但我们的野心更大。只要加一点调度代码、一个 worker 池，再加上大量磁盘空间，我们想采集 GitHub 上前 5 万个最受欢迎（按 star 数）仓库的完整提交历史——大约 10 TB 数据。用这个数据集，我们希望构建一个简单的应用，让用户能实时获得任意所选仓库的洞察。

本文探讨我们如何采集数据，以及如何用 Hex.tech 为应用「ClickHub」构建一个简单的概念验证。在这个过程中，我们用到了最近新增的 [KeeperMap 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/keeper-map)，并对它做了一些改进来简化方案。

考虑到可能写入的数据量，我们的应用使用了 ClickHouse Cloud 的生产实例，因为生产实例会按需伸缩资源。这个 demo 用到的代码已经[公开](http://github.com/clickHouse/clickhub)，可以很容易地改成只采集少量仓库，从而在较小的自管实例或 Cloud 开发实例上复现。Hex notebook 也[公开可访问](https://app.hex.tech/5a3f3595-170b-475d-a007-5bddc554ddaa/app/9ade66d3-3b48-4b3b-8320-cf2cf847a503/latest)，读者可以看到其中的 ClickHouse 查询与可视化配置。

如果你确实想深入这个数据集并复现这个应用，ClickHouse Cloud 是个不错的起点——启动一个集群、拿 $300 免费额度、把数据装进去，基础设施交给我们，你就可以开始查询了！如果你愿意[复制这个应用](https://app.hex.tech/5a3f3595-170b-475d-a007-5bddc554ddaa/app/9ade66d3-3b48-4b3b-8320-cf2cf847a503/latest)，Hex 也提供 14 天试用。

## Hex 是什么？

Hex 是一个现代的数据工作台（Data Workspace）。它让连接数据、在协作式的 SQL 与 Python notebook 中分析数据、以及把成果以交互式数据应用的形式分享出去都变得很容易。除了提供数据科学家喜爱的经典 Python notebook 能力，用户还能连接 ClickHouse 这类外部数据源，并把 notebook 发布成轻量应用。

通过把用户输入（例如下拉框）的结果暴露为变量，或者把 Python 代码与其他 SQL 的结果暴露为变量，用户可以构造动态查询并在 ClickHouse 上执行。ClickHouse 的结果集以 data frame 形式返回，可以轻松渲染成可视化，无需写任何代码。

![hex-logic-view.png](https://clickhouse.com/uploads/hex_logic_view_15bfade0e1.png)

我们看到越来越多的用户利用 Hex 的 notebook 能力对 ClickHouse 中的数据进行临时分析。用户可以把聚合这类计算密集的查询下推到 ClickHouse，从而快速分析 TB 甚至 PB 级数据。ClickHouse 承担重活并在毫秒级返回紧凑的结果集作为 data frame，Hex 用户则能把精力集中在基于 Python 的分析与数据科学任务上。

想构建实时应用的 ClickHouse 用户可能会特别感兴趣：Hex 还支持把 notebook 中的元素编排成交互式应用，并发布供外部使用。这个能力正是我们的「Github analytics」应用所需要的。

从我们的测试来看，我们建议主要把 Hex 用于概念验证、notebook 以及面向内部的分析应用。随着 Hex 持续增强功能，我们预计它会演进成一个成熟完备的交互式应用构建器。

## 数据采集

安装了 ClickHouse 的用户会立即获得 `git-import` 工具。这个命令行工具在任意已克隆仓库的根目录下运行时，会生成三个文件：`commits.tsv`、`file_changes.tsv` 与 `line_changes.tsv`。这些文件的内容，工具内置的帮助说明解释得很清楚：

```plaintext
ClickHouse % clickhouse-git-import -h

A tool to extract information from Git repository for analytics.

It dumps the data for the following tables:
- commits - commits with statistics;
- file_changes - files changed in every commit with the info about the change and statistics;
- line_changes - every changed line in every changed file in every commit with full info about the line and the information about previous change of this line.

The largest and the most important table is "line_changes".

Run this tool inside your git repository. It will create .tsv files that can be loaded into ClickHouse (or into other DBMS if you dare).
```

生成的 TSV 文件提供了仓库的详细历史，只要表已建好，就能直接用客户端导入 ClickHouse 建索引（注意 `clickhouse-git-import` 会通过帮助信息给出所需的 schema）：

```sql
clickhouse-client --query 'INSERT INTO git.commits FORMAT TSV' < commits.tsv
```

你可以为 GitHub 上任意仓库生成这些数据，并用[这里的](https://clickhouse.com/docs/en/getting-started/example-datasets/github)问题作为灵感来分析自己的项目。如果你没时间自己生成数据，我们已经把 ClickHouse 自己的数据加载到了 [sql.clickhouse.com](https://sql.clickhouse.com?query_id=DCQPNPAIMAQXRLHYURLKVJ)（注意数据库名是 `git_clickhouse`），社区可以拿[示例查询](https://clickhouse.com/docs/en/getting-started/example-datasets/github#queries)来玩。

而我们要采集 GitHub 前 10 万个仓库的雄心需要多做一点工作。为此我们采用队列—worker 模型：每个 job 代表一个仓库。worker 从队列中领取 job/仓库，克隆对应仓库（如果磁盘上还没有），调用 `git-import`，再把数据索引进 ClickHouse。在我们这个简单方案里，worker 共享同一块磁盘。如果某个仓库之前已被索引、因而已经克隆过，我们只跑一次 `git pull`，并且只插入主分支上的差异。这种磁盘与已克隆仓库的共享避免了不必要的重复克隆以及网络/磁盘 I/O。上述流程如下图所示：

![worker_model.png](https://clickhouse.com/uploads/worker_model_7de62c48e3.png)

只要算力与磁盘资源足够，我们只需增加 worker 进程数就能扩展这个方案。

## 使用 KeeperMap 表引擎

在这套方案下，任意时刻一个仓库只应被一个 worker 处理。两个 worker 在同一磁盘位置克隆同一个仓库、或同时运行 `git-import`，很可能导致错误与不一致。此外，我们可能希望某些 job/仓库比其他更优先，并确保它们被 worker 先处理。

为实现上述目标，我们希望队列能够：

* 禁止重复的 job（以仓库名为键）被调度
* 确保一个 job 只被一个 worker 领取

有许多队列技术可以配置来满足这些需求——例如 [Amazon SQS](https://aws.amazon.com/sqs/)。但我们希望把依赖降到最低，同时也想试探 ClickHouse 的边界，于是决定尝试用一张由 [KeeperMap](https://clickhouse.com/docs/en/engines/table-engines/special/keeper-map) 引擎支撑的表来建模队列。这个引擎底层使用一个 [ClickHouse Keeper](https://clickhouse.com/docs/en/guides/sre/keeper/clickhouse-keeper#implementation-details) 实例，提供具备线性一致写与顺序一致读的键值存储。该引擎类型在 Cloud 中也可用，因此我们的应用除了 ClickHouse 之外不需要任何依赖。

虽然 KeeperMap 给了我们线性一致的写与顺序一致的读，但没有办法实现原子更新——而这正是 worker 独占领取一个 job 所需要的。举例来说，考虑我们队列的表结构。

```sql
CREATE TABLE git.work_queue
(
    `repo_name` String,
    `scheduled` DateTime,
    `priority` Int32,
    `worker_id` String,
    `started_time` DateTime
)
ENGINE = KeeperMap('git_queue')
PRIMARY KEY repo_name
```

注意 `repo_name` 是唯一主键。假设 job 入队时 `worker_id` 为空，那么 worker 需要在一行上设置 `worker_id` 列来领取该 job 及其对应仓库。这可以通过 `ALTER TABLE git.work_queue UPDATE worker_id=<worker_id>, started_time=<started_time> WHERE worker_id=''` 命令实现。在最初的开发阶段，KeeperMap 并不保证对某一行的更新是原子的，这可能让两个 worker 都领到同一个 job。此外，我们还需要确保同一个仓库不会被重复插入队列——即任意单个仓库只存在一行。一个 job 完成、仓库数据在 ClickHouse 中更新之后，该行就可以删除。

与我们的开发团队交流之后（感谢 [Antonio Andelic](https://github.com/antonio2368)），再经过[几个](https://github.com/ClickHouse/ClickHouse/pull/48293) [PR](https://github.com/ClickHouse/ClickHouse/pull/48354)，ClickHouse 现在有了 `keeper_map_strict_mode`。把它设为 true 时，它会：

* 阻止由主键（`repo_name`）标识的行被重复插入。尝试插入会抛异常。
* 只有原子执行时，通过 `ALTER` 进行的行读取与更新才会成功，即版本在两次操作之间没有变化。
* 删除行需要先读再删。同样，只有能原子完成时才会成功。

有了这些性质，我们就能实现队列了。完整的调度与 worker 代码可以在[这里](https://github.com/ClickHouse/clickhub)找到。我们在下面把整个流程可视化：

![keeper_map_updates.png](https://clickhouse.com/uploads/keeper_map_updates_578d816540.png)

{{< figure src="/images/posts/clickhouse/blog-0144-building-real-time-applications-with-clickhouse-and-hex-notebook-keeper-engine/01-flow.svg" caption="worker 的领取—完成循环：`ALTER` 原子地把 `worker_id` 写上就算领到 job，处理完删行；失败就换下一个 job，重试 N 次后退避。" >}}

几点重要说明：

* 如果某个 worker 对一行的 `ALTER` 因为另一个 worker 已经成功而失败，它会去尝试另一个 job。worker 会尝试领取 N 次，之后退避并休眠，稍后重试。
* 一旦某个 job 完成，它的行会被删除。
* `ALTER` 的条件是对 `repo_name` 与 `worker_id` 做匹配，后者必须为空。这条语句在没有行匹配时也会「成功」。当 job 已被领取、`worker_id` 已被设置时就会发生这种情况。因此在 `ALTER` 成功执行之后，我们还会用一个[简单的 SELECT](https://github.com/clickhouse/clickhub/blob/main/repo/importer.py#L150) 确认 `worker_id` 被设成了当前 worker 的值。这在上图中就是「Confirm Job」这一步。
* 在 worker 通过 `git pull` 更新某个仓库之前，它会先检查已经插入 ClickHouse 的最后一个提交。这是通过查询 `commits` 表、找出提交数据的最新时间来实现的。随后用这个时间过滤行，即只把时间大于该值的 `commits`、`file_changes` 与 `line_changes` 发给 ClickHouse。

至于插入 `git-import` 生成的数据，我们只用 `clickhouse-client` 与 [`clickhouse-local`](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local) 工具——见下文。

> 💡 **译注**：为什么这里要用 `KeeperMap` 而不是直接把队列做成普通表？普通 `MergeTree` 表没有行级事务，两个 worker 同时执行 `ALTER ... UPDATE` 无法互斥，只能靠「先查再改」的两步操作，中间的空隙就是经典的竞态窗口。`KeeperMap` 把数据放在 Keeper（ZooKeeper 协议）里，写是线性的、读是顺序一致的，加上 `keeper_map_strict_mode` 之后「读—比对版本—写」被合并成一个原子的 compare-and-swap，于是「领活」这件事只需要一条 `ALTER` 就完成了。代价是队列里的行数不能太大——Keeper 是内存态的一致性协调服务，不是用来存海量数据的。

## 几处 schema 调整

`commits`、`file_changes` 与 `line_changes` 三张表的 schema 差异很大。我们没有选择「每个仓库一个数据库」或「用仓库标识做前后缀的多张表」，而是决定把所有仓库的所有数据都存在同样的这三张表里。这意味着未来有可能扩展到数百万个仓库。然而 `commits`、`line_changes`、`file_changes` 的默认 schema 里没有能标识仓库名的列。于是我们在插入时把它加到行上。由于仓库名将成为应用中的主要过滤条件，我们还把它设为所有表主键的第一项——这符合 [ClickHouse 最佳实践](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#using-multiple-primary-indexes)，也贴合我们的访问模式。最后，我们加了一个 `updated_at` 物化列，在行插入时总是被设为 `now()` 的值。这让我们能轻松识别仓库最后一次更新的时间（我们在保持数据最新时会用到它）。下面展示 `commits` 表的 schema。其他表的完整 schema 可以在[这里](https://github.com/ClickHouse/clickhub/)找到。

```sql
CREATE TABLE git.commits
(
    `hash` String,
    `author` LowCardinality(String),
    `time` DateTime,
    `message` String,
    `files_added` UInt32,
    `files_deleted` UInt32,
    `files_renamed` UInt32,
    `files_modified` UInt32,
    `lines_added` UInt32,
    `lines_deleted` UInt32,
    `hunks_added` UInt32,
    `hunks_removed` UInt32,
    `hunks_changed` UInt32,
    `repo_name` LowCardinality(String),
    `updated_at` DateTime MATERIALIZED now()
)
ENGINE = ReplacingMergeTree
ORDER BY (repo_name, time, hash)
```

注意我们用的是 [ReplacingMergeTree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replacingmergetree)。这个表引擎会在后台合并过程中异步删除重复行（主键相同的行）。这确保任何重复最终都会被移除——例如我们前面那套「用 ClickHouse 中提交数据的最长时间来过滤已插入行」的做法在仓库更新时失效的情况。这属于最终去重，对我们的分析需求已经足够。其他表因此也都有能提供所需唯一行标识的 `ORDER BY` 键。

最后，我们用 `updated_at` 周期性找出时间最旧的仓库，也就是需要更新的那些，然后把它们调度到队列里处理。

## 数据集

在一台 48 核、16 TB 磁盘的机器上以 25 个 worker 跑了大约 24 小时之后，我们克隆并插入了 5 万个仓库的完整提交历史。

```sql
SELECT uniqExact(repo_name)
FROM git.commits

┌─uniqExact(repo_name)─┐
│               50035  │
└──────────────────────┘
```

这大约占用了 8TB 磁盘空间（克隆下来的仓库）。

```bash
/dev/nvme1n1    16T  8.2T  7.9T  51% /data
```

在 ClickHouse 里，可以看到生成的数据压缩效果很好：

```sql
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE database = 'git'

┌─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ 890.80 GiB      │ 12.39 TiB         │ 14.24 │
└─────────────────┴───────────────────┴───────┘

1 row in set. Elapsed: 0.004 sec.
```

如所示，我们最大的表 `line_changes` 有 400 多亿行。

```sql
SELECT formatReadableQuantity(count())
FROM git.line_changes

┌─formatReadableQuantity(count())─┐
│ 44.69 billion                   │
└─────────────────────────────────┘

1 row in set. Elapsed: 0.003 sec.
```

### 加入 GitHub Events

为了补充上述数据集，我们还插入了 GitHub Events 数据集。它包含 GitHub 上自 2011 年以来的所有事件，在撰写本文时约有 58 亿条记录。它涵盖所有 issue、评论、PR、review、watch（star）、fork 与 release 事件，补充了我们更底层的提交历史。这个数据集的完整描述（同样附有建议查询）可以在[这里](https://ghe.clickhouse.tech/)找到。保持这份数据最新的简单脚本也可以在[这里](https://ghe.clickhouse.tech/#how-to-update-the-database-continuously)找到。

```sql
SELECT count()
FROM github_events

┌────count()─┐
│ 5847150938 │
└────────────┘

1 row in set. Elapsed: 0.002 sec.
```

```sql
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'github_events'

┌─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ 258.22 GiB      │ 2.63 TiB          │ 10.43 │
└─────────────────┴───────────────────┴───────┘
```

## 用 Hex 构建应用

数据集准备好并持续保持最新之后，我们就开始构建概念验证应用。对想了解完整 SQL 查询与 notebook 配置的读者，我们已经把它放在[这里](https://app.hex.tech/5a3f3595-170b-475d-a007-5bddc554ddaa/app/9ade66d3-3b48-4b3b-8320-cf2cf847a503/latest)。下面我们逐步走过应用的创建过程，重点看几个可视化与查询。注意我们全程都不需要写任何代码。虽然未来可以用 Python 提供更强的交互性（见「未来工作」），我们这次刻意避开它，以保持应用简单。

### 起步：连接 ClickHouse

Hex 有两个主要视图：

* Logic view——基于 notebook 的界面，你在这里开发分析。用户可以在我们共享的 notebook 里查看 SQL 与可视化配置。
* App builder——集成式的界面构建器，你可以把 Logic view 中的元素编排成交互式应用。

我们的大部分开发工作都在 Logic view 里完成，创建项目时会默认进入这个视图。

![logic_view_hex.png](https://clickhouse.com/uploads/logic_view_hex_8e9b75f7c7.png)

用户可以在这个页面上创建多种组件，包括 Python、SQL、Visualization、Text 与 Input，以及更复杂的概念（如 [transformation](https://learn.hex.tech/docs/logic-cell-types/transform-cells/filter-cells) 与 [writeback](https://learn.hex.tech/tutorials/connect-to-data/use-writeback-cells)，超出我们应用所需）。这些组件都能把其他组件的输出作为变量消费，也能自己产出输出。不过在添加任何组件之前，我们需要先连上 ClickHouse。做法是创建一个简单的数据连接，如下所示：

![在 Hex 中创建到 ClickHouse 的数据连接](https://clickhouse.com/uploads/hex_clickhouse_connect_06fe315620.gif)

### 添加输入组件

作为初步尝试，我们决定把交互性控制得相当克制。应用加载时，用户需要选择一个仓库，以便从中获取洞察。这会设置一个 `repo_name` 变量，用于过滤后续所有查询。为此我们需要一个简单的输入控件——一个由 SQL 查询驱动的仓库名下拉框，该查询用于找出可能的取值。

在撰写本文时，Hex 还不提供自动补全的输入组件。为了不用 10 万个仓库名填满下拉框而拖慢页面性能，我们要求用户输入搜索词（项目名或组织名过滤）。这把下拉框限制在数量适中的示例范围内。创建这些组件的过程如下所示：

![创建仓库名下拉输入组件，取值由 SQL 查询提供](https://clickhouse.com/uploads/hex_inputs_ddd9eb1219.gif)

### 添加可视化

我们的每个可视化都需要一个 SQL 组件。它返回一个 data frame，之后可以被可视化组件消费——可以是图表、表格、单值甚至地图。我们把分析拆成了「Commits」「Contributors」「Issues」「Code Analysis」几个小节。下面从每节各取了一些可视化示例。对我们选中的仓库，我们用了 ClickHouse。用户可以自由地与 notebook 交互，通过改变输入值来分析自己的仓库。对任何 SQL 查询，变量 `{{repo_name}}` 都用于确保仓库被限定在用户的选择内。

#### 提交

下面我们创建两个可视化，一个展示所选仓库（我们的例子是 ClickHouse）的 star 数，另一个展示提交随时间的分布。它们分别使用 `github_events` 与 `commits` 表。

![用 ClickHouse 的 `github_events` 与 `commits` 生成 star 数与提交趋势图](https://clickhouse.com/uploads/hex_simple_chart_4a996fa4a0.gif)

用 `github_events` 数据算出的 ClickHouse star 数略偏低，原因是仓库改过名。

#### 贡献者

展示头部贡献者及其随时间的活跃度需要用 `commits` 表。我们也可以用同一张表找出哪些贡献者拥有最长的连续提交天数。

![头部贡献者及其随时间的活跃度](https://clickhouse.com/uploads/contributors_6197c48880.gif)

#### Issues

分析一个仓库的 issue 需要 `github_events` 数据集。下面展示两个可视化，一个刻画 issue 被关闭所需的平均时间，另一个展示上报 issue 最多的社区成员。

![issue 平均关闭时长与上报者排行](https://clickhouse.com/uploads/issue_visuals_ed47af426b.gif)

#### 代码分析

任何形式的代码分析都需要我们最大的 `line_changes` 数据集。幸运的是，尽管这张表有 500 多亿行，由于我们把仓库名放在排序键的第一列，对它的查询依然很快。我们用代码行数作为仓库规模的一个简单度量，计算每天的累计和，以及新增、删除的行数。ClickHouse 在这里的数值偏高——这是把子模块里的代码也统计进来的结果。更聚焦的分析大概会排除特定目录，这属于后续迭代的事。

![代码行数累计曲线与每日增删量](https://clickhouse.com/uploads/code_analysis_32beb462dc.gif)

为了给项目开发者之间制造一点话题，我们决定看看能不能找出「头部贡献者写的代码是被谁删的」。我们把范围限定在前 20 位提交者。

![前 20 位提交者之间「谁删了谁的代码」](https://clickhouse.com/uploads/who_deletes_whose_code_c29ce237d0.gif)

#### 额外洞察

作为最后一项洞察，我们想找出「亲和仓库」（Affinity repositories），即所选仓库的贡献者们还向哪些其他仓库提交过代码。

![亲和仓库：本仓库贡献者还向哪些仓库提交代码](https://clickhouse.com/uploads/repos_with_affinity_c4ec530d49.gif)

对 ClickHouse 来说，用户显然也在向更广的 ClickHouse 生态以及分析领域的其他项目贡献代码。

这里只提供了我们可视化的一个样本，欢迎[探索并克隆](https://app.hex.tech/5a3f3595-170b-475d-a007-5bddc554ddaa/app/9ade66d3-3b48-4b3b-8320-cf2cf847a503/latest)完整的 notebook，其中的可视化都做了完整样式与分组。

![ClickHub 完整应用概览](https://clickhouse.com/uploads/full_clickhub_app_bc4718df28.gif)

## 结论与未来工作

当前应用的交互性有限，用户只能按仓库名过滤。Hex 支持用[过滤后的结果](https://hex.tech/blog/new-chart-cells/)生成新的 data frame。这些过滤后的 data frame 又可以用来渲染新的可视化，或者传给 Python 代码，进而生成新的变量供 SQL 过滤使用。这让可视化之间能动态串联、彼此依赖，可以实现很高程度的复杂度。虽然我们试验过这些特性来提升交互性，但它们会显著增加 notebook 的复杂度，而且如果处理不小心还会影响渲染时间。用 Python 代码操作 data frame、做数据科学与建模的能力，则为丰富应用打开了更多可能，例如我们可以用回归来预测某个仓库的 star 数。应用的后续版本还可能提供按可视化粒度的过滤，例如代码行数可以按目录名过滤。

虽然这些都可行，但对我们最初的概念验证来说，它们不是必要的投入。不过我们可能会在未来的博客或网络研讨会上探索它……敬请关注。用户应当知道，目前这些应用都是单页的，执行流程非常线性——很像一个 notebook。这对需要「讲一个故事」的应用很有用，但对需要更动态的多页体验的更多用户来说并不适用。

我们还希望 Hex 计划能提供更丰富的可视化类型——热力图、漏斗图与极坐标图都会是受欢迎的补充。

在数据方面，我们还需要做进一步的工作。例如 `github_events` 与 `commits` 两个数据集使用的作者标识不同——前者用 GitHub handle，后者用完整的贡献者姓名。为改过名的仓库（如 ClickHouse 的情况）做数据归一也是一项优先事项。

总体而言，对于需要快速构建体验、且可以（可选地）不写代码的人，Hex 的体验非常正面，是个出色的工具。我们鼓励用户探索自己的数据集，并告诉我们你构建了什么！

最后，关于 ClickHub 的演进，请继续关注我们走出最初的概念验证……

---

## 总结

1. **`git-import` 是这套方案省力的关键**。它把「解析 git 历史」这件脏活变成了三张规整的 TSV，schema 由工具自己给出，剩下的只是导入与查询。任何仓库分析的起点都可以是它。
2. **队列不一定需要外部依赖**。`KeeperMap` + `keeper_map_strict_mode` 提供了「唯一键不可重复插入」与「原子读改写」，这正好覆盖了「同一个仓库只能被一个 worker 处理」的需求。但 Keeper 是内存态协调服务，队列规模要控制在合理范围内。
3. **`ORDER BY` 的第一列决定性能上限**。把 `repo_name` 放在排序键首位，让 446 亿行的 `line_changes` 仍然能按仓库快速过滤；如果按时间在前排序，按仓库查询就会退化成全表扫。
4. **去重要接受「最终」而非「立即」**。`ReplacingMergeTree` 在后台合并时才删重复行，所以不能假设查询时重复已经消失；文中依靠「只插入时间大于已存最大时间的行」做前置过滤，再把去重当作兜底，这个组合在分析场景下够用。
5. **Hex 适合做概念验证，不适合做产品**。单页、线性执行、交互全靠输入变量——这套模型做「讲一个故事」的仪表盘很顺手，但做多页动态应用就力不从心。作者自己也把「Python 驱动的链式过滤」留给了未来工作。
6. **数据层的坑往往在语义而非性能**：`github_events` 用 handle、`commits` 用全名，仓库改名会让 star 数算少。这类问题不会被查询速度掩盖，需要单独的数据归一步骤。
