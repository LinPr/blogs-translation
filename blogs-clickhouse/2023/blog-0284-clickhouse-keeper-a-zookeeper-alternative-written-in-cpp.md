# ClickHouse Keeper：一个用 C++ 写的 ZooKeeper 替代品

> 原文标题：ClickHouse Keeper: A ZooKeeper alternative written in C++
> 原文链接：https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp
> 发布日期：2023-09-26
> 原文作者：Tom Schreiber and Derek Chia

---

## 核心要点

- ClickHouse Keeper 是 ZooKeeper 的**直接替换品（drop-in replacement）**，客户端协议完全兼容、数据模型相同，但它用 C++ 实现，可嵌入 ClickHouse 也可独立部署。
- 同等数据量下内存占用**最多只有 ZooKeeper 的 1/46**，而性能与 ZooKeeper 接近：3 客户端并发、640 万请求的基准跑里，Keeper 的内存是 ZooKeeper 运行 ④ 的约 1/46，运行时间基本对齐。
- 相比 ZooKeeper 的具体优势：快照与日志因压缩更好而**磁盘占用小得多**、没有 **1 MB 的默认 packet 与节点数据大小限制**、没有 **ZXID 溢出**问题（ZooKeeper 每 20 亿个事务就必须重启）。
- 一致性保证与 ZooKeeper 相同——**线性化写入 + 同一 session 内操作严格有序**，另外可选地通过 `quorum_reads` 设置提供线性化读。
- ClickHouse Cloud **从 2022 年 5 月首次私有预览起就在用 Keeper**存全部元数据；Keeper 自 22.3 LTS 起已可用于生产一年半以上，并配 Jepsen 测试每 6 小时跑一次。
- 线性化写入天然难以扩展，因为事务必须**串行**执行；Keeper 的解法是**多组 Raft（multi-group Raft）**，把数据分片，每个 partition 一个独立 Raft 实例，从而让互不相关的事务并行。

## 导读

这篇文章回答的是"为什么 ClickHouse 要把 ZooKeeper 重写一遍"。原因不是 ZooKeeper 性能差，而是它是 Java 生态的产物，塞不进 ClickHouse 这个以 C++ 为主、极度在意资源效率的代码库；规模一大，内存占用和运维复杂度就成了硬约束。作者的讲法很有层次：先列出 Keeper 相对 ZooKeeper 的具体优势（磁盘、包大小限制、ZXID 溢出、恢复速度），再花大篇幅做**可复现的基准对比**——用 WikiStat 数据在 ClickHouse Cloud 上跑一遍真实负载，统计出 Keeper 请求量如何随集群规模、摄入设置、数据量变化，然后据此构造 keeper-bench-suite，把 Keeper 和 ZooKeeper 放在相同的容器规格下对比内存、CPU 与运行时间。最后解释线性化为什么是写入扩展的上限，以及多组 Raft 如何绕过它。读完你能判断自己该不该从 ZooKeeper 迁到 Keeper，以及迁移后能期待什么量级的收益。

## 引言

ClickHouse 是面向实时应用与分析的最快、最省资源的开源数据库。作为它的组件之一，ClickHouse Keeper 是一个快速、更省资源、功能更丰富的 ZooKeeper 替代品。这个开源组件提供一个高度可靠的元数据存储，以及协调与同步机制。它最初是为 ClickHouse 开发的，用于自管理部署或像 ClickHouse Cloud 这样的托管服务中作为分布式系统运行时。不过我们相信更广大的社区也能在这个项目的其他用例中获益。

本文介绍 ClickHouse Keeper 的动机、优势与开发过程，并预告我们接下来计划的改进。此外我们还会介绍一套可复用的基准测试套件，它能让我们轻松模拟并基准测试 ClickHouse Keeper 的典型使用模式。基于这套套件，我们给出基准结果，显示 ClickHouse Keeper 在**同等数据量下使用的内存最多只有 ZooKeeper 的 1/46，同时性能接近 ZooKeeper**。

## 动机

现代[分布式系统](https://en.wikipedia.org/wiki/Distributed_computing)需要一个共享且可靠的[信息存储库](https://en.wikipedia.org/wiki/Information_repository)和[共识](https://en.wikipedia.org/wiki/Consensus_(computer_science))系统，用来协调与同步分布式操作。对 ClickHouse 来说，最初选的是 [ZooKeeper](https://zookeeper.apache.org/)。它因被广泛使用而足够可靠，提供简单而强大的 API，性能也合理。

不过对 ClickHouse 而言，不光性能，资源效率与可扩展性一直是最高[优先级](https://clickhouse.com/docs/en/faq/general/why-clickhouse-is-so-fast)。ZooKeeper 作为 Java 生态的项目，并不优雅地契合我们以 C++ 为主的代码库；而当我们以越来越高的规模使用它时，开始遇到资源占用与运维上的挑战。为了克服 ZooKeeper 的这些缺点，我们从零构建了 ClickHouse Keeper，把项目需要满足的额外需求与目标都考虑进去。

ClickHouse Keeper 是 ZooKeeper 的直接替换品，客户端协议完全兼容，数据模型相同。除此之外，它还带来这些好处：

* 更简单的搭建与运维：ClickHouse Keeper 用 C++ 而不是 Java 实现，因此既可以[嵌入](https://clickhouse.com/company/events/scaling-clickhouse?utm_source=google.com&utm_medium=paid_search&utm_campaign=19979782024_153259814612&utm_content=655879611258&utm_term=clickhouse_g_c&gclid=Cj0KCQjwuZGnBhD1ARIsACxbAVgLga7td3T2ccBaJ9zCxt4t_A2RQT_5MdK-qqnLVvp0ufgElNk5JSoaAsMtEALw_wcB)在 ClickHouse 里运行，也可以独立运行
* 由于压缩更好，快照与日志占用的磁盘空间小得多
* 没有默认 packet 与节点数据大小的限制（ZooKeeper 里[是](https://zookeeper.apache.org/doc/r3.4.11/zookeeperAdmin.html#Unsafe+Options) 1 MB）
* 没有 [ZXID 溢出](https://issues.apache.org/jira/browse/ZOOKEEPER-1277)问题（在 ZooKeeper 里每 20 亿个事务就强制重启一次）
* 由于使用了更好的分布式共识协议，网络分区后恢复更快
* 额外的[一致性](https://en.wikipedia.org/wiki/Consistency_model)保证：ClickHouse Keeper 提供与 ZooKeeper 相同的一致性保证——[线性化](https://en.wikipedia.org/wiki/Linearizability)写入，加上同一 [session](https://zookeeper.apache.org/doc/r3.5.10/zookeeperProgrammers.html#ch_zkSessions) 内操作的严格有序。此外，可选地（通过 [quorum_reads](https://clickhouse.com/docs/en/guides/sre/keeper/clickhouse-keeper#configuration) 设置），ClickHouse Keeper 还提供线性化读
* ClickHouse Keeper 资源效率更高，同等数据量下内存占用更少（本文后面会演示）

ClickHouse Keeper 的开发[始于](https://github.com/ClickHouse/ClickHouse/pull/19580) 2021 年 2 月，最初是 ClickHouse server 中的一个嵌入服务。同年[引入](https://github.com/ClickHouse/ClickHouse/pull/24059)了独立模式，并[加入](https://github.com/ClickHouse/ClickHouse/pull/21677)了 [Jepsen](https://jepsen.io/) 测试——每 6 小时我们会跑一次自动化[测试](https://github.com/ClickHouse/ClickHouse/tree/master/tests/jepsen.clickhouse)，覆盖若干不同的工作流与故障场景，以验证共识机制的正确性。

在写这篇博文的时候，ClickHouse Keeper 已经可用于生产[一年半以上](https://clickhouse.com/blog/clickhouse-22-3-lts-released#clickhouse-keeper)，并且自 2022 年 5 月首次私有预览发布以来，就在我们自己的 [ClickHouse Cloud](https://clickhouse.com/cloud) 中大规模部署。

本文余下部分有时会把 ClickHouse Keeper 简称为 "Keeper"，这也是我们内部常用的叫法。

## 在 ClickHouse 中的使用

总体来说，任何需要在多台 ClickHouse server 之间保持一致的东西都依赖 Keeper：

* 在自管理的 [shared-nothing](https://en.wikipedia.org/wiki/Shared-nothing_architecture) ClickHouse [集群](https://clickhouse.com/company/events/scaling-clickhouse)中，Keeper 为数据[复制](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/replication)提供协调系统
* [mergetree](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family) 引擎家族中复制表的自动[插入去重](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#5-deduplication-at-insert-time)，建立在[存储](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#replicated-deduplication-window)在 Keeper 里的 block 哈希和之上
* Keeper 为 [part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage) 命名（基于顺序的 [block](https://clickhouse.com/docs/en/development/architecture#block) 号）提供共识，也为把 part [合并](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)与 [mutation](https://clickhouse.com/docs/en/sql-reference/statements/alter#mutations)分配给特定集群节点提供共识
* [KeeperMap 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/keeper-map)底层使用 Keeper，让你把 Keeper 当作一个具备线性化写入与顺序一致读的一致性键值存储
    * [阅读](https://clickhouse.com/blog/building-real-time-applications-with-clickhouse-and-hex-notebook-keeper-engine)一篇利用这个能力在 ClickHouse 之上实现任务调度队列的应用文章
    * [Kafka Connect Sink](https://github.com/ClickHouse/clickhouse-kafka-connect) 使用这个表引擎作为可靠的[状态存储](https://github.com/ClickHouse/clickhouse-kafka-connect/blob/main/docs/DESIGN.md#storing-state)，用来[实现](https://github.com/ClickHouse/clickhouse-kafka-connect/blob/main/docs/DESIGN.md#state-machine) exactly-once 投递[保证](https://github.com/ClickHouse/clickhouse-kafka-connect/blob/main/docs/DESIGN.md#addressing-exactly-once)
* 在 [S3Queue 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue)中，Keeper [记录](https://clickhouse.com/blog/clickhouse-release-23-08#streaming-consumption-from-s3-sergei-katkovskiy-kseniia-sumarokova)已消费的文件
* [Replicated Database 引擎](https://clickhouse.com/docs/en/engines/database-engines/replicated)把所有元数据存在 Keeper 里
* Keeper 用于配合 [ON CLUSTER](https://clickhouse.com/docs/en/sql-reference/distributed-ddl) 子句协调[备份](https://clickhouse.com/docs/en/operations/backup)
* [用户定义函数](https://clickhouse.com/docs/en/sql-reference/functions/udf)可以[存储](https://github.com/ClickHouse/ClickHouse/pull/46085)在 Keeper 里
* [访问控制](https://clickhouse.com/docs/en/operations/access-rights)信息可以[存储](https://github.com/ClickHouse/ClickHouse/pull/27426)在 Keeper 里
* 在 [ClickHouse Cloud](https://clickhouse.com/cloud) 中，Keeper [被用作](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates)所有元数据的共享中央存储

{{< figure src="/images/posts/clickhouse/blog-0284-clickhouse-keeper-a-zookeeper-alternative-written-in-cpp/02-fanout.svg" caption="ClickHouse 里依赖 Keeper 的组件：凡是需要多台 server 达成一致的状态——复制协调、去重日志、part 合并分配、库表元数据、ACL 与 UDF——都落在 Keeper 上。" >}}

## 观察 Keeper

在接下来的几节里，为了观察（并在之后于基准测试中建模）ClickHouse Cloud 与 Keeper 之间的一些交互，我们把 [WikiStat](https://clickhouse.com/docs/en/getting-started/example-datasets/wikistat) 数据集一个月的数据加载进一个 [ClickHouse Cloud 服务](https://clickhouse.com/docs/en/cloud-quick-start)里的[表](https://gist.github.com/tom-clickhouse/7c88c3a231c602b44382f2ffdf98148c)，该服务有 3 个节点。每个节点有 30 个 CPU 核和 120 GB RAM。每个服务使用自己专用的 ClickHouse Keeper 服务，由 3 台 server 组成，每台 Keeper server 有 3 个 CPU 核和 2 GB RAM。

下面这张图展示了这个数据加载场景：
![Keeper-01.png](https://clickhouse.com/uploads/Keeper_01_a59945bd61.png)

### ① 数据加载
通过一条数据加载[查询](https://gist.github.com/tom-clickhouse/0c1b4d70c4fbebd7a14eb756d1ebc914)，我们把约 740 个压缩文件（一个文件代表某一天中某个特定小时）里的约 46.4 亿行数据，用三个 ClickHouse server 全部[并行](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster)加载进来，耗时约 100 秒。单台 ClickHouse server 的峰值主存占用约 107 GB：
```shell
0 rows in set. Elapsed: 101.208 sec. Processed 4.64 billion rows, 40.58 GB (45.86 million rows/s., 400.93 MB/s.)
Peak memory usage: 107.75 GiB.
```

### ② part 创建

为存储这些数据，3 台 ClickHouse server 一起在[对象存储](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#clickhouse-cloud-enters-the-stage)里[创建](https://gist.github.com/tom-clickhouse/6a5ee7bff4ee7e724d0e2c326ab30354)了 240 个初始 [part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)。每个初始 part 平均约 1,900 万行，平均大小约 100 MiB，插入总行数 46.4 亿：
```
┌─parts──┬─rows_avg──────┬─size_avg───┬─rows_total───┐
│ 240.00 │ 19.34 million │ 108.89 MiB │ 4.64 billion │
└────────┴───────────────┴────────────┴──────────────┘
```

由于我们的数据加载查询使用了 [s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster) 表函数，初始 part 的创建[是](https://gist.github.com/tom-clickhouse/f9c683945ea805062f7f5f63bf8b1389)均匀分布在 ClickHouse Cloud 服务的 3 台 ClickHouse server 上的：
```
┌─n─┬─parts─┬─rows_total───┐
│ 1 │ 86.00 │ 1.61 billion │
│ 2 │ 76.00 │ 1.52 billion │
│ 3 │ 78.00 │ 1.51 billion │
└───┴───────┴──────────────┘
```

### ③ part 合并
在数据加载期间，ClickHouse 在后台[执行](https://gist.github.com/tom-clickhouse/05f40f98dbcc6b28be6de3f96668f37b)了 1706 次 part [合并](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)：
```
┌─merges─┐
│   1706 │
└────────┘
```

### ④ Keeper 交互

ClickHouse Cloud 把数据存储与元数据存储同 server 完全[分离](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#clickhouse-cloud-enters-the-stage)。所有数据 part [都](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#shared-object-storage-for-data-availability)存放在共享对象存储里，所有元数据[都](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#sharedmergetree-for-cloud-native-data-processing)存在 Keeper 里。当一台 ClickHouse server 向对象存储写入一个新 part（见上文 ②）或把若干 part 合并成一个更大的新 part（见上文 ③）之后，这台 ClickHouse server 会用一个[多](https://zookeeper.apache.org/doc/r3.4.3/api/org/apache/zookeeper/ZooKeeper.html#multi(java.lang.Iterable))写事务请求，在 Keeper 里更新关于这个新 part 的元数据。这些信息包括 part 的名字、该 part 包含哪些文件，以及这些文件对应的 blob 在对象存储中的位置。每台 server 都有一个本地缓存，缓存元数据的一个子集，并且会通过基于 [watch](https://zookeeper.apache.org/doc/current/zookeeperProgrammers.html#ch_zkWatches) 的订阅机制，由 Keeper 实例自动[通知](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#sharedmergetree-for-cloud-native-data-processing)数据变更。

对于前面所述的初始 part 创建与后台 part 合并，总共[执行](https://gist.github.com/tom-clickhouse/da9c0faee5f509fb0fae9c4ee5c4d667)了约 1.8 万个 Keeper 请求。其中包括约 1.2 万个多写事务请求（只含写子请求）。其余请求是读请求与写请求的混合。此外，ClickHouse server 从 Keeper 收到约 800 条 watch 通知：

```
total_requests:      17705
multi_requests:      11642
watch_notifications: 822
```

我们可以[看到](https://gist.github.com/tom-clickhouse/36b7e154f47411c5a37c764ae62a3fd8)这些请求如何发出、watch 通知如何相当均匀地从三个 ClickHouse 节点收到：

```
┌─n─┬─total_requests─┬─multi_requests─┬─watch_notifications─┐
│ 1 │           5741 │           3671 │                 278 │
│ 2 │           5593 │           3685 │                 269 │
│ 3 │           6371 │           4286 │                 275 │
└───┴────────────────┴────────────────┴─────────────────────┘
```

下面两张图可视化数据加载[期间](https://gist.github.com/tom-clickhouse/3e3cafe83ed468b6d312ef5461dc3d03)的这些 Keeper 请求：
![Keeper-02.png](https://clickhouse.com/uploads/Keeper_02_0e4fabf14d.png)
可以看到约 70% 的 Keeper 请求是多写事务。

注意 Keeper 请求的数量会随 ClickHouse 集群规模、摄入设置与数据量而变化。我们简要演示这三个因素如何影响生成的 Keeper 请求数。

#### ClickHouse 集群规模

如果我们用 10 台而不是 3 台 server 并行加载数据，摄入数据会快 3 倍以上（使用 [SharedMergeTree](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates)）：
```shell
0 rows in set. Elapsed: 33.634 sec. Processed 4.64 billion rows, 40.58 GB (138.01 million rows/s., 1.21 GB/s.)
Peak memory usage: 57.09 GiB.
```

更多 server 带来的 Keeper 请求量也是 3 倍以上：
```
total_requests:      60925
multi_requests:      41767
watch_notifications: 3468
```

#### 摄入设置

在我们[最初](https://gist.github.com/tom-clickhouse/0c1b4d70c4fbebd7a14eb756d1ebc914)用 3 台 ClickHouse server 跑的数据加载中，我们把每个初始 part 的最大行数配置为约 2,500 万行，以牺牲更高内存占用换取更快的摄入速度。如果我们改用每个初始 part 约 100 万行的[默认](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_insert_block_size)值来[跑](https://gist.github.com/tom-clickhouse/d67403a4e1663fcbc7f8d8c97ad8df08)同样的数据加载，那么数据加载会更慢，但每台 ClickHouse server 的主存占用少约 9 倍：
```shell
0 rows in set. Elapsed: 121.421 sec. Processed 4.64 billion rows, 40.58 GB (38.23 million rows/s., 334.19 MB/s.)
Peak memory usage: 12.02 GiB.
```

而且创建的初始 part 从 240 个变成约 4 千个：
```
┌─parts─────────┬─rows_avg─────┬─size_avg─┬─rows_total───┐
│ 4.24 thousand │ 1.09 million │ 9.20 MiB │ 4.64 billion │
└───────────────┴──────────────┴──────────┴──────────────┘
```

这会[导致](https://gist.github.com/tom-clickhouse/05f40f98dbcc6b28be6de3f96668f37b)更多 part 合并：
```
┌─merges─┐
│   9094 │
└────────┘
```

于是我们[得到](https://gist.github.com/tom-clickhouse/da9c0faee5f509fb0fae9c4ee5c4d667)更多的 Keeper 请求（约 14.7 万而不是约 1.7 万）：
```
total_requests:      147540
multi_requests:      105951
watch_notifications: 7439
```

#### 数据量

同样地，如果我们（用每个初始 part 约 100 万行的默认值）[加载](https://gist.github.com/tom-clickhouse/4431d998f24304917976e118c2e95b88)更多数据，例如 WikiStat 数据集的六个月，那么我们这个服务会得到约 2.4 万个初始 part：
```
┌─parts──────────┬─rows_avg─────┬─size_avg─┬─rows_total────┐
│ 23.75 thousand │ 1.10 million │ 9.24 MiB │ 26.23 billion │
└────────────────┴──────────────┴──────────┴───────────────┘
```

这会[导致](https://gist.github.com/tom-clickhouse/05f40f98dbcc6b28be6de3f96668f37b)更多合并：
```
┌─merges─┐
│  28959 │
└────────┘
```

[最终](https://gist.github.com/tom-clickhouse/da9c0faee5f509fb0fae9c4ee5c4d667)产生约 68 万个 Keeper 请求：
```
total_requests:      680996
multi_requests:      474093
watch_notifications: 32779
```

## 基准测试 Keeper

我们开发了一套名为 [keeper-bench-suite](https://github.com/ClickHouse/keeper-bench-suite) 的基准测试套件，用来基准测试上面探讨的 ClickHouse 与 Keeper 的典型交互。为此，keeper-bench-suite 允许模拟一个由 `N`（例如 3）台 server 组成的 ClickHouse 集群所产生的并行 Keeper 负载：
![Keeper-03.png](https://clickhouse.com/uploads/Keeper_03_53c9cae6a1.png)
我们可以模拟并基准测试来自 `N` 台 ClickHouse server 的典型并行 Keeper 流量。下面这张图展示了 Keeper Bench Suite 的完整架构，它让我们能轻松搭建并基准测试任意的 Keeper 负载场景：
![Keeper-04.png](https://clickhouse.com/uploads/Keeper_04_3b57f3a2c4.png)
我们使用一台 AWS [EC2](https://aws.amazon.com/pm/ec2/) 实例作为基准测试 server，在上面执行一个 [Python 脚本](https://github.com/ClickHouse/keeper-bench-suite/blob/main/benchmark.py)，该脚本会：

1. 通过拉起 3 台规格合适的（例如 [m6a.4xlarge](https://aws.amazon.com/ec2/instance-types/m6a/)）EC2 实例来搭建并启动一个 3 节点 Keeper [集群](https://zookeeper.apache.org/doc/current/zookeeperStarted.html#sc_RunningReplicatedZooKeeper)，每台实例运行一个 Keeper [docker](https://en.wikipedia.org/wiki/Docker_(software)) 容器，外加两个分别带 [cAdvisor](https://github.com/google/cadvisor) 与 [Redis](https://redis.io/)（cAdvisor 需要）的容器，用于监控本地 Keeper 容器的资源占用
2. 用预先配置好的负载配置启动 keeper-bench
3. 每 1 秒抓取每个 cAdvisor 与 Keeper 的 [Prometheus](https://prometheus.io/) 端点
4. 把抓到的指标连同时间戳写入一个 ClickHouse Cloud 服务里的两张[表](https://github.com/ClickHouse/keeper-bench-suite?tab=readme-ov-file#getting-started)，作为用 SQL 查询以及 [Grafana](https://grafana.com/) 面板方便地分析指标的基础

注意 [ClickHouse Keeper](https://github.com/ClickHouse/ClickHouse/pull/43087) 与 [ZooKeeper](https://zookeeper.apache.org/doc/r3.8.2/zookeeperMonitor.html) 都直接提供 Prometheus 端点。目前这两个端点的重合度很低，给出的指标总体上差异很大，这使得比较它们很难，尤其是在内存与 CPU 占用方面。因此我们选择了额外的、基于 cAdvisor 的基础容器指标。此外，把 Keeper 跑在 docker 容器里让我们可以轻松改变分配给 Keeper 的 CPU 核数与 RAM 大小。

### 配置参数

#### Keeper 的规格

我们对 ClickHouse Keeper 与 ZooKeeper 都用不同的 docker 容器规格跑基准测试。例如 1 CPU 核 + 1 GB RAM、3 CPU 核 + 1 GB RAM、6 CPU 核 + 6 GB RAM。

#### 客户端与请求数量

对每一种 Keeper 规格，我们（用 keeper-bench 的 [concurrency](https://github.com/ClickHouse/ClickHouse/tree/master/programs/keeper-bench#general-settings) 设置）模拟不同数量的客户端（例如 ClickHouse server）并行向 Keeper 发请求：3、10、100、500、1000。

对每个模拟客户端，为了同时模拟短时与长时 Keeper session，我们（用 keeper-bench 的 [iterations](https://github.com/ClickHouse/ClickHouse/tree/master/programs/keeper-bench#general-settings) 设置）向 Keeper 发送总数在 1 万到约 1,000 万之间的请求。这样做的目的是测试两个组件的内存占用是否会随时间变化。

#### 负载

我们模拟了典型的 ClickHouse 负载，包含约 1/3 的写与删除操作、约 2/3 的读操作。这反映的是数据被摄入、合并、然后被查询的场景。定义并基准测试其他负载也很容易。

### 测量的指标

#### Prometheus 端点

我们用 cAdvisor 的 Prometheus 端点测量
* 主存占用（[container_memory_working_set_bytes](https://github.com/google/cadvisor/blob/release-v0.47/docs/storage/prometheus.md?plain=1#L67)）
* CPU 占用（[container_cpu_usage_seconds_total](https://github.com/google/cadvisor/blob/release-v0.47/docs/storage/prometheus.md?plain=1#L30)）

我们用 [ClickHouse Keeper](https://github.com/ClickHouse/ClickHouse/pull/43087) 与 [ZooKeeper](https://zookeeper.apache.org/doc/r3.8.2/zookeeperMonitor.html) 的 Prometheus 端点测量其他（全部可用的）Keeper Prometheus 端点指标值。例如对 ZooKeeper，是许多 JVM 特有的指标（堆大小与使用量、垃圾回收等等）。

#### 运行时间

我们还根据每次运行的最小与最大时间戳，测量 Keeper 处理所有请求的运行时间。

### 结果

我们用 keeper-bench-suite 对比 ClickHouse Keeper 与 ZooKeeper 在我们这套负载下的资源消耗与运行时间。每种基准配置我们跑了 10 次，结果存进一个 ClickHouse Cloud 服务里的[两张表](https://github.com/ClickHouse/examples/tree/main/keeper-bench-suite#getting-started)。我们用一条 [SQL 查询](https://gist.github.com/tom-clickhouse/d156a83202b1b31ab34adc09c9167192)生成三张表格形式的结果表：

* [均值](https://gist.github.com/tom-clickhouse/e6edb87becb2b03939db06a0c1b0ff13)
* [95 分位](https://gist.github.com/tom-clickhouse/e3d9cfae1903f2e457131fa5820a08ea)
* [99 分位](https://gist.github.com/tom-clickhouse/a4c2ffbc85463ac9fac64571599365ae)

这些结果表的各列在[这里](https://gist.github.com/tom-clickhouse/2d3f292ee0aac762251626c7c3156966)有说明。

所有运行我们用的是 `ClickHouse Keeper 23.5` 与 `ZooKeeper 3.8`（捆绑 `OpenJDK 11`）。注意我们这里不打印这三张表格结果，因为每张表有 216 行。你可以通过上面的链接查看结果。

### 结果示例

这里我们给出两张图，其中我们[筛选](https://gist.github.com/tom-clickhouse/0cb1d340efeeea123f592de2e9d6bc3c)了 99 分位结果里"两个 Keeper 版本都运行在 3 CPU 核与 2 GB RAM、处理来自 3 个模拟客户端（ClickHouse server）并行发送的相同请求规模"的那些行。这些可视化对应的表格结果在[这里](https://gist.github.com/tom-clickhouse/f7f165ad612ba81088817226e33a431d)。

#### 内存占用
![Keeper-05.png](https://clickhouse.com/uploads/Keeper_05_ef049cc5e4.png)
可以看到，在我们模拟的负载下，处理相同数量的请求时，ClickHouse Keeper 的主存占用始终远低于 ZooKeeper。例如在基准运行 ③ 中——处理由 3 个模拟 ClickHouse server 并行发送的 640 万个请求——ClickHouse Keeper 的主存占用约是运行 ④ 中 ZooKeeper 的 1/46。

对 ZooKeeper，我们在所有主要运行（①、②、③）中都使用了 1GiB JVM 堆的配置（`JVMFLAGS: -Xmx1024m -Xms1024m`），意味着这些运行的已提交 JVM 内存（保留的堆与非堆内存，保证可供 Java 虚拟机使用）约为 1GiB（上图中半透明灰色柱显示用了多少）。除了 docker 容器内存占用（蓝色柱），我们还测量了已提交 JVM 内存中实际使用的（堆与非堆）JVM 内存量（粉色柱）。运行 JVM 本身会有一些轻微的容器内存[开销](https://stackoverflow.com/a/53624438)（蓝色柱与粉色柱之差）。但实际使用的 JVM 内存仍然始终显著大于 ClickHouse Keeper 的整体容器内存占用。

此外，我们可以看到 ZooKeeper 在运行 ③ 中把 1 GiB 的 JVM 堆用满了。我们为 ZooKeeper 增加 JVM 堆到 2 GiB 额外跑了一次运行 ④，结果 ZooKeeper 用了其 2 GiB JVM 堆中的 1.56 GiB，运行时间改善到与 ClickHouse Keeper 运行 ③ 相当。所有运行的运行时间我们在下一张图中给出。

在表格结果中我们可以看到，ZooKeeper 的几次运行期间发生了几次（major）垃圾回收。

#### 运行时间与 CPU 占用

下面这张图可视化了上一张图讨论的几次运行的运行时间与 CPU 占用（两张图里的圆圈数字是对齐的）：
![Keeper-06.png](https://clickhouse.com/uploads/Keeper_06_04cf699a40.png)
ClickHouse Keeper 的运行时间与 ZooKeeper 很接近，尽管用的主存（见上一张图）与 CPU 显著更少。

## 扩展 Keeper

我们[观察到](/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp#observing-keeper)，ClickHouse Cloud 与 Keeper 的交互中经常使用多写事务。我们再深入看看 ClickHouse Cloud 与 Keeper 的交互，勾勒出 ClickHouse server 使用的这类 Keeper 事务的两个主要场景。

### 自动插入去重
![Keeper-08.png](https://clickhouse.com/uploads/Keeper_08_3b3e4bbd75.png)
在上面勾勒的场景中，server-2 ① 按[块](https://clickhouse.com/docs/en/development/architecture#block)[为](https://clickhouse.com/docs/en/operations/settings/settings#max_insert_block_size)单位处理插入表中的数据。对当前块，server-2 ② 把数据写进对象存储里一个新的数据 part，然后 ③ [使用](https://github.com/ClickHouse/ClickHouse/blob/776f232ec0b1b19b91d741f8fb76a437548b86c2/src/Storages/MergeTree/EphemeralLockInZooKeeper.cpp#L56)一个 Keeper 多写[事务](https://zookeeper.apache.org/doc/r3.4.3/api/org/apache/zookeeper/ZooKeeper.html#multi(java.lang.Iterable))在 Keeper 里存储关于这个新 part 的元数据，例如 part 文件对应的 blob 在对象存储中位于何处。在存储这些元数据之前，事务会先尝试把步骤 ① 中处理的块的哈希和，存到 Keeper 里一个 `deduplication log` znode 中。如果同样的哈希和值[已经](https://github.com/ClickHouse/ClickHouse/blob/776f232ec0b1b19b91d741f8fb76a437548b86c2/src/Storages/MergeTree/EphemeralLockInZooKeeper.cpp#L49)存在于去重日志里，那么整个事务就[失败](https://github.com/ClickHouse/ClickHouse/blob/776f232ec0b1b19b91d741f8fb76a437548b86c2/src/Storages/MergeTree/EphemeralLockInZooKeeper.cpp#L61)（被回滚）。此外，步骤 ② 得到的数据 part 会被删除，因为该 part 里的数据在过去已经被插入过。这种自动插入[去重](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#5-deduplication-at-insert-time)让 ClickHouse 的插入变得[幂等](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#inserts-are-idempotent)，因而能容忍故障，让客户端可以重试插入而不冒数据重复的风险。成功后，该事务会触发子 [watch](https://zookeeper.apache.org/doc/current/zookeeperProgrammers.html#ch_zkWatches)，然后 ④ 所有[订阅](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#sharedmergetree-for-cloud-native-data-processing)了 part 元数据 znode 事件的 ClickHouse server 都会自动被 Keeper 通知有新条目。这使它们从 Keeper 把元数据更新拉取到本地元数据缓存中。

{{< figure src="/images/posts/clickhouse/blog-0284-clickhouse-keeper-a-zookeeper-alternative-written-in-cpp/01-dedup.svg" caption="插入去重走的一次 Keeper 事务：block 哈希先写进去重日志，重复则整个多写事务回滚、新 part 被删掉，因此客户端重试插入不会造成数据重复。" >}}

> 💡 **译注**：为什么这里必须是一个"多写事务"而不是两次独立写入？因为"记录哈希"和"登记 part 元数据"这两步要么都生效、要么都不生效。如果哈希写进去了但元数据写失败，后续同一个 block 重试时就会被误判为重复而直接丢弃数据——那才是真正的丢数据。Keeper 的 all-or-nothing 多写事务加线性化写入，正是为了封死这个窗口。

### 给 part 合并分配 server
![Keeper-09.png](https://clickhouse.com/uploads/Keeper_09_bef5e28102.png)
当 server-2 决定把若干 part 合并成一个更大的 part 时，server ① 用一个 Keeper 事务把这些待合并的 part 标记为已锁定（防止其他 server 合并它们）。接着 server-2 ② 把这些 part 合并成一个更大的新 part，③ 再用另一个 Keeper 事务存储关于新 part 的元数据，这会触发 watch ④，把所有其他 server 通知到新的元数据条目。

注意上述场景只有在这些 Keeper 事务被 Keeper 原子且顺序地执行时才能正确工作。否则，两台 ClickHouse server 同时并行发送相同数据时，可能都发现不了该数据的哈希和在去重日志里，导致对象存储中数据重复。或者多台 server 会去合并同一批 part。为防止这种情况，ClickHouse server 依赖 Keeper 的全有或全无多写事务，以及它的线性化写入保证。

### 线性化与多核处理

ZooKeeper 与 ClickHouse Keeper 中的[共识算法](https://betterprogramming.pub/demystifying-consensus-algorithms-and-their-implementations-c52f8aca3020)分别是 [ZAB](https://zookeeper.apache.org/doc/r3.4.13/zookeeperInternals.html#sc_atomicBroadcast) 与 [Raft](https://raft.github.io/)，两者都确保多台分布式 server 能可靠地就同一份信息达成一致，例如上例中哪些 part 允许被合并。

ZAB 是为 ZooKeeper 专门设计的共识机制，至少[从](https://dl.acm.org/doi/10.1145/1529974.1529978) 2008 年起就在开发。

我们选择 Raft 作为共识机制，因为它的算法简单且[易于理解](https://raft.github.io/raft.pdf)，而且在我们 2021 年启动 Keeper 项目时有可用的轻量、易集成的 [C++ 库](https://tech.ebayinc.com/engineering/nuraft-a-lightweight-c-raft-core/)。

不过，所有共识算法彼此都是同构的。对[线性化](https://en.wikipedia.org/wiki/Linearizability)写入而言，无论用哪种共识算法，（有依赖的）状态转移与事务内部的写操作都必须严格按序、一次处理一个。假设 ClickHouse server 并行向 Keeper 发送事务，而这些事务因为写同一批 znode（例如本节开头示例场景中的 `deduplication log`）而互相依赖。那么 Keeper 只有严格串行地执行这些事务及其操作，才能保证并实现线性化：
![Keeper-10.png](https://clickhouse.com/uploads/Keeper_10_aa840f2251.png)
为此，ZooKeeper 用单线程[请求处理器](https://github.com/apache/zookeeper/blob/master/zookeeper-server/src/main/java/org/apache/zookeeper/server/SyncRequestProcessor.java)实现写请求处理，而 Keeper 的 NuRaft 实现使用单线程[全局队列](https://github.com/eBay/NuRaft/blob/v2.0/src/global_mgr.cxx#L252)。

总体来说，线性化使写处理速度很难纵向扩展（更多 CPU 核）或横向扩展（更多 server）。分析并识别出互相独立的事务、让它们并行是有可能的，但目前 ZooKeeper 与 ClickHouse Keeper 都没有实现这一点。下面这张图（我们筛选了 99 分位结果）突出了这一点：
![Keeper-07.png](https://clickhouse.com/uploads/Keeper_07_2f3bf2e688.png)
ZooKeeper 与 ClickHouse Keeper 都分别以 1、3、6 个 CPU 核运行，处理来自 500 个客户端并行发送的共 128 万个请求。

（非线性的）读请求与辅助任务（管理网络请求、批量处理数据等）的性能在 ZAB 与 Raft 中理论上都能随 CPU 核数扩展。我们的基准结果总体显示 ZooKeeper 目前在这件事上做得比 ClickHouse Keeper 好，不过我们一直在持续改进自己的性能（[三个](https://github.com/ClickHouse/ClickHouse/pull/43686)[近期](https://github.com/ClickHouse/ClickHouse/pull/47978)[例子](https://github.com/ClickHouse/ClickHouse/pull/53049)）。

{{< figure src="/images/posts/clickhouse/blog-0284-clickhouse-keeper-a-zookeeper-alternative-written-in-cpp/03-multiraft.svg" caption="线性化写入为什么难以扩展：所有事务必须进同一个串行队列，加核数没用；多组 Raft 把数据分片、每片一个 Raft 实例，让互不相关的事务天然并行。" >}}

### Keeper 的下一步：多组 Raft，以及更多

展望未来，我们觉得有必要扩展 Keeper 以更好地支持前面描述的场景。所以我们要在这个项目上迈出一大步——为 Keeper 引入多组 Raft 协议。

因为如上所述，扩展非分区（非分片）的线性化是不可能的，我们会专注于 [Multi-group Raft](https://github.com/ClickHouse/ClickHouse/issues/54172)，即把 Keeper 中存储的数据[分区](https://tikv.org/deep-dive/scalability/multi-raft/)。这让更多事务彼此独立（作用于不同分区）。通过在同一台 server 内为每个分区使用独立的 Raft 实例，Keeper 会自动并行执行独立的事务：
![Keeper-11.png](https://clickhouse.com/uploads/Keeper_11_72b63a9e55.png)
有了 multi-Raft，Keeper 将能够支撑并行读写要求高得多的工作负载，例如拥有数百个节点的超大 ClickHouse 集群。

## 加入 Keeper 社区！

听起来很激动人心？那我们邀请你加入 Keeper 社区。

* [这里](https://clickhouse.com/docs/en/guides/sre/keeper/clickhouse-keeper)是如何在 ClickHouse 中使用 Keeper
* 要在 ClickHouse 之外成为 Keeper 的用户——看[这个](/clickhouse/keeper)页面了解什么时候该用、什么时候不该用
* [这里](https://clickhouse.com/slack)是你提问的地方；你可以在 [X](https://twitter.com/ClickHouseDB) 上关注我们，并[参加](https://github.com/ClickHouse/ClickHouse#upcoming-events)我们的 meetup 与活动。

我们欢迎对 Keeper 代码库的贡献。路线图在[这里](https://github.com/ClickHouse/ClickHouse/labels/comp-keeper)，贡献者指南在[这里](https://github.com/ClickHouse/ClickHouse/blob/master/CONTRIBUTING.md)。

## 小结

本文介绍了 ClickHouse Keeper 的特性与优势——一个资源高效的、ZooKeeper 的开源直接替换品。我们探讨了自己在 ClickHouse Cloud 中对它的使用，并基于此给出了一套基准测试套件与结果，显示 ClickHouse Keeper 在性能相当的情况下始终使用显著更少的硬件资源。我们还分享了路线图以及参与方式。我们邀请你来协作！

---

## 总结

- **替换的驱动力是资源效率，不是功能缺失**：ZooKeeper 的 API 与一致性模型都没有问题，问题在于它是 JVM 项目，内存占用与 ClickHouse 的定位不匹配。1/46 的内存差距是这篇文章最有说服力的数字，而运行时间基本持平——这是"更省资源"而不是"更快"。
- **几个"没有限制"比性能更有实际价值**：默认 packet 与节点数据 1 MB 上限、每 20 亿事务一次的 ZXID 溢出重启——这些在中小规模碰不到，但只要集群跑到一定量级就必然踩到。它们是 ZooKeeper 设计上的硬约束，重写才能去掉。
- **Keeper 请求量不是固定值**，而是随三个因素放大：集群规模（3 → 10 台 server，请求量从 1.7 万 → 6 万）、摄入设置（每个 part 从 2,500 万行降到 100 万行，part 数从 240 → 4,240，请求量从 1.7 万 → 14.7 万）、数据量（一个月 → 六个月，请求量从 1.7 万 → 68 万）。调大 `max_insert_block_size` 是在拿内存换 Keeper 压力。
- **线性化写入的扩展上限是物理性的，不是工程性的**：事务必须串行，加 CPU 核也好、加 server 也好，都不会让串行队列变快。这是所有基于 Raft/ZAB 的协调系统的共同约束，不是 Keeper 的实现缺陷。
- **多组 Raft 是绕过而非打破这个约束**：它不试图让线性化变并行，而是把数据分区，让不同分区的事务本来就不相关。代价是跨分区事务会重新退化为串行，所以分区键的选择会直接影响能扩展到什么程度。
- **迁移时最该关心的不是内存，而是一致性语义**：Keeper 默认的读是顺序一致的，要线性化读必须显式打开 `quorum_reads`。如果你的应用依赖"写完立刻读到"，不打开这个设置会出现读不到刚写的数据。
