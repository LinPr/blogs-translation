# 为大规模 ClickHouse 数据加载提速（第三篇）：让大加载具备韧性

> 原文标题：Supercharging your large ClickHouse data loads - Part 3: Making a large data load resilient
> 原文链接：https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3
> 发布日期：2023-11-01
> 原文作者：Tom Schreiber

---

## 核心要点

- 按每秒 1000 万行的吞吐估算，一小时能加载 360 亿行、一天 864 亿行；几万亿行的初次迁移要跑好几天，期间几乎必然会遇到网络抖动这类瞬时故障。
- 没有带状态编排的托管方案时，用户往往只能 truncate 目标表从头再来，或者手工找缺失子集——前者把总耗时越拖越长，后者在没有唯一序列的数据上几乎不可行。
- **ClickPipes** 是 ClickHouse Cloud 内置的全托管摄入方案：失败自动重试，当前提供 **at-least-once** 语义；需要 exactly-once 的用户可以用 Kafka Connect connector。
- **ClickLoad** 脚本把「文件」当作最小重试单元，用 divide-and-conquer 把整个加载拆成可重复执行的任务，靠 KeeperMap 任务表保证一个任务只被一个 worker 领走。
- 每个 worker 先把数据灌进自己**独有的 staging 表**，成功才把 part 从 staging 移到目标表，失败就 truncate 重来——这是保证「每行恰好写入一次」的关键，因为目标表里的 part 会被后台自动合并，事后无法按 part 精确删除。
- 实测中 100 个并行 worker、ClickHouse Cloud 服务器从 3 台加到 6 台，吞吐精确翻倍：400 万行/秒 → 800 万行/秒（6000 亿行数据集）。

## 导读

加载几万亿行数据要跑好几天，而跑得越久，被一次网络抖动打断的概率就越高。这篇系列收尾之作解决的不是「跑多快」而是「断了怎么办」。文章先介绍 ClickHouse Cloud 内置的托管摄入方案 ClickPipes（当时刚 GA，支持 Kafka 及其托管形态），再拆解 ClickHouse 支持团队用来帮客户迁移万亿行数据集的 ClickLoad 脚本：它用 KeeperMap 任务表做队列、用每个 worker 独占的 staging 表做事务边界、用 `MOVE PARTITION` 做提交动作，从而把一次不可靠的长加载变成一堆可重试的小任务。文中还交代了几个动手前必须知道的边界：ClickLoad 依赖 SharedMergeTree 下 `MOVE PARTITION` 的轻量语义，只支持带 `TO target_table` 的物化视图，不支持级联物化视图，且文件要控制在 100–150 MB。读完你能判断自己的场景该用托管服务还是这个脚本，以及踩坑点在哪。

---

![large_data_loads-p3-01.png](https://clickhouse.com/uploads/large_data_loads_p3_01_86b204dbaa.png)

本文是 `Supercharging your large ClickHouse data loads` 系列的一部分：

- [性能与资源占用因素](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1)
- [为大规模数据加载调优速度](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)

## 引言

通常，尤其是在[从其他系统迁移](https://clickhouse.com/blog/escape-rising-costs-of-snowflake-speed-and-cost-savings-clickhouse-cloud)到 ClickHouse Cloud 时，必须先把大量数据初始加载进来。从零开始加载数十亿甚至数万亿行是件有挑战的事，因为这类加载本身要花不少时间。耗时越长，网络抖动这类瞬时问题打断并终止加载的概率就越高。我们下面要讲的就是如何应对这些挑战、避免你的数据加载被打断。

在这个共三篇、主题是为大规模 ClickHouse 数据加载提速的系列里，第三篇、也是最后一篇，我们把大规模数据加载的韧性（resilience）与效率方面的最佳实践交给你。

为此，我们先简要介绍一个全新的托管方案：它把外部系统中的大批量数据加载进 ClickHouse，并内置了韧性能力。然后我们深入拆解一个[脚本](https://github.com/ClickHouse/ClickLoad)的内部机制——它出自我们出色的[支持](https://clickhouse.com/support/program)团队之手，帮助过一些 [ClickHouse Cloud](https://clickhouse.com/cloud) 客户成功迁移了数万亿行的数据集。如果你的外部数据源暂时还不被内置托管方案支持，那么在此期间你可以用这个脚本来增量、可靠地在长时间跨度内加载大型数据集。

## 有韧性的数据加载

从零开始把一个外部系统里的数十亿甚至数万亿行数据加载进 ClickHouse 表是要花时间的。举例来说，假定一个（任意的）基础传输吞吐为每秒 1000 万行，那么每小时可加载 360 亿行、每天 864 亿行；加载几万亿行需要好几天。

这段时间足够长，足以发生一些临时性故障——比如一次瞬时的网络连接问题，导致数据加载被中断并失败。在没有「带状态编排、内置韧性与自动重试」的托管方案时，用户常常只能把 ClickHouse 目标表 truncate 掉、把整个加载从头再来一遍。这会进一步拉长加载数据的总耗时，而且最关键的是：它可能再次失败，让你很不开心。另一种做法是尝试找出哪些数据已经成功摄入到 ClickHouse 目标表里，然后只加载缺失的子集。如果你的数据没有唯一序列，这做起来很棘手，并且需要人工介入和额外时间。

## ClickPipes

[ClickPipes](https://clickhouse.com/cloud/clickpipes) 是 [ClickHouse Cloud](https://clickhouse.com/cloud) 里的全托管集成方案，内置支持从外部系统进行持续、快速、有韧性且可扩展的数据摄入：


![clickpipes.gif](https://clickhouse.com/uploads/clickpipes_552fe0630e.gif)


ClickPipes 今年九月才[正式 GA](https://clickhouse.com/blog/clickpipes-is-generally-available)，目前支持多种形态的 Apache Kafka：开源版 [Apache Kafka](https://kafka.apache.org/)、[Confluent Cloud](https://www.confluent.io/lp/confluent-cloud/) 和 [AWS MSK](https://aws.amazon.com/msk/)。更多事件管道与对象存储（S3、GCS 等）的支持[即将到来](https://clickhouse.com/blog/clickhouse-cloud-clickpipes-for-kafka-managed-ingestion-service#besides-confluent-cloud-and-apache-kafka-whats-coming-next)，长期来看还会有与其他数据库系统的直接集成。

注意，ClickPipes 在失败时会[自动重试](https://clickhouse.com/docs/en/integrations/clickpipes#faq)数据传输，当前[提供](https://clickhouse.com/docs/en/integrations/clickpipes#faq)的是 at-least-once 语义。对于从 Kafka 加载数据、又需要 exactly-once 语义的用户，我们也提供了一个 [Kafka Connect connector](https://github.com/ClickHouse/clickhouse-kafka-connect)。

## ClickLoad

如果你的外部数据源暂时还不被 [ClickPipes](https://clickhouse.com/cloud/clickpipes) 支持，或者你用的不是 ClickHouse Cloud，我们推荐下图所示的思路：

![large_data_loads-p3-02.png](https://clickhouse.com/uploads/large_data_loads_p3_02_50006d3e52.png)

① 先把数据导出到一个[对象存储](https://en.wikipedia.org/wiki/Object_storage) bucket（例如 Amazon AWS [S3](https://aws.amazon.com/s3/)、Google GCP [Cloud Storage](https://cloud.google.com/storage) 或 Microsoft Azure [Blob Storage](https://azure.microsoft.com/en-us/products/storage/blobs/)），理想情况下导出为[大小适中](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3#clickload-works-best-with-moderate-file-sizes)的 [Parquet](https://blog.twitter.com/engineering/en_us/a/2013/announcing-parquet-10-columnar-storage-for-hadoop) 文件，每个 50 到 150MB，但其他[格式](https://clickhouse.com/docs/en/interfaces/formats)也可以。给出这条建议有几个原因：

1. 当前大多数数据库系统和外部数据源都支持把极大规模的数据高效、可靠地导出到（相对便宜的）对象存储。
2. [Parquet](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing) 几乎已成为通用的文件交换格式，它提供高效的[存储](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups#compression)与[读取](https://clickhouse.com/blog/clickhouse-release-23-05#parquet-reading-even-faster-michael-kolupaev)。ClickHouse 对 Parquet 有极[快](https://clickhouse.com/blog/clickhouse-release-23-08#reading-files-faster-michael-kolupaevpavel-kruglov)的内建支持。
3. ClickHouse 服务器能以[高度并行](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers-1)的方式处理并插入对象存储中文件里的数据，用满所有可用 CPU 核。

② 然后你可以使用我们的 [ClickLoad 脚本](https://github.com/ClickHouse/ClickLoad#clickload)（下文会详细描述），它借助我们的某个对象存储集成表函数（例如 [s3](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3#wildcards-in-path)、[GCS](https://github.com/ClickHouse/ClickHouse/blob/9200b121acee094ec89fb350910eddfa4e1b98f4/src/TableFunctions/TableFunctionS3.cpp#L365) 或 [AzureBlobStorage](https://github.com/ClickHouse/ClickHouse/blob/9200b121acee094ec89fb350910eddfa4e1b98f4/src/TableFunctions/TableFunctionAzureBlobStorage.h#L18C20-L18C36)），编排一次可靠且有韧性的数据传输，把数据写入你的 ClickHouse 目标表。

我们[这里](https://github.com/ClickHouse/ClickLoad/blob/main/examples/pypi/README.md#example-for-resiliently-loading-a-large-data-set)给出了使用 ClickLoad 的分步示例。

### 核心思路

ClickLoad 的基本想法源自我们的[支持](https://clickhouse.com/support/program)团队在帮助一些 ClickHouse Cloud 客户成功迁移数万亿行数据时的实践。

以经典的[分治法](https://en.wikipedia.org/wiki/Divide-and-conquer_algorithm)方式，ClickLoad 把待加载的整体文件数据切分成可重复、可重试的任务。这些任务用于把对象存储中的数据增量地加载进 ClickHouse 表，失败时自动重试。

为了实现**易于扩展**，我们沿用了另一篇博客中[介绍](https://clickhouse.com/blog/building-real-time-applications-with-clickhouse-and-hex-notebook-keeper-engine)的队列-工作者（queue-worker）模式。无状态的 ClickLoad [worker](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py) 通过从一张由 [KeeperMap 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/keeper-map)支撑的[任务表](https://github.com/ClickHouse/ClickLoad#table-schemas-for-job-task-table)里可靠地认领文件加载任务，来编排数据加载。每个任务可能包含多个待处理的文件，而 KeeperMap 表[保证](https://clickhouse.com/blog/building-real-time-applications-with-clickhouse-and-hex-notebook-keeper-engine#using-the-keepermap-table-engine)每个任务（因而每个文件）只能被分配给一个 worker。这让我们可以靠[启动](https://github.com/ClickHouse/ClickLoad/blob/main/examples/pypi/README.md#step--spinning-up-100-workers)更多 worker 来并行化文件加载过程，[提高](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3#insert-throughput-can-be-easily-scaled)整体摄入吞吐。

前提条件是，任务表里要预先填好供 ClickLoad worker 消费的文件加载任务：


![large_data_loads-p3-03.png](https://clickhouse.com/uploads/large_data_loads_p3_03_e36d9f3100.png)


① 用户可以用对应的对象存储命令行工具（例如 Amazon 的 [aws-cli](https://aws.amazon.com/cli/)、Microsoft 的 [azure-cli](https://learn.microsoft.com/en-us/cli/azure/) 或 Google 的 [gsutil](https://cloud.google.com/storage/docs/gsutil)）来[生成](https://github.com/ClickHouse/ClickLoad/blob/main/examples/pypi/README.md#step--create-a-file-containing-the-bucket-urls-for-all-to-be-loaded-files)一个本地文件，里面包含所有待加载文件的对象存储 URL。

② 我们提供了[说明](https://github.com/ClickHouse/ClickLoad#scheduling-files-for-clickhouse-import)以及一个单独的脚本 [queue_files.py](https://github.com/ClickHouse/ClickLoad/blob/main/src/queue_files.py)，它把步骤 ① 那个文件里的条目[切分](https://github.com/ClickHouse/ClickLoad/blob/main/src/queue_files.py#L123)成若干[块](https://github.com/ClickHouse/ClickLoad/blob/main/src/queue_files.py#L128)（每块里是一组文件 URL），再把这些块作为文件加载任务[写入](https://github.com/ClickHouse/ClickLoad/blob/main/src/queue_files.py#L105)任务表。

下图展示了一个 ClickLoad worker 如何消费任务表里的这些文件加载任务来编排数据加载：


![large_data_loads-p3-04.png](https://clickhouse.com/uploads/large_data_loads_p3_04_db22d9a507.png)


为了在[出问题时](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3#resilient-data-loading)实现**易于重试的文件加载**，每个 ClickLoad worker 会先把所有文件数据加载进一张（每个 worker [各自](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L617)的）`staging table`：在 ① [认领](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L209)到自己的下一个任务后，worker 会[遍历](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L279)任务里的文件 URL 列表，并 ②（串行地）指示 ClickHouse 服务器通过 [INSERT INTO SELECT FROM 查询](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L297)把任务里的每个文件加载进 `staging table`（这里是由 ClickHouse 服务器自己从对象存储[拉取](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers-1)文件数据）。这会以[高度并行](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers-1)的方式插入文件数据，并在 staging 表里创建[数据 part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)。

假设当前任务的某条 insert 查询中断失败，而 staging 表里已经以 part 形式存在了一部分数据。这种情况下 worker 会先 ③ 指示 ClickHouse 服务器 [truncate](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L263C17-L263C17) staging 表（丢弃所有 part），然后 ② 从头[重试](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L256)当前的文件加载任务。任务成功完成后，worker 会 ③ 使用特定的[查询](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L591)和[命令](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L606)，让 ClickHouse 服务器把 staging 表里（所有分区的）所有 part [移动](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L269)到目标表。随后 worker 再去 ① 认领并处理任务表里的下一个任务。

在 [ClickHouse Cloud](https://clickhouse.com/cloud) 里，所有数据都[独立](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#clickhouse-cloud-enters-the-stage)于 ClickHouse 服务器，存放在[共享对象存储](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#shared-object-storage-for-data-availability)中。因此移动 part 是一个轻量操作：它只改动 part 的[元数据](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#sharedmergetree-for-cloud-native-data-processing)，并不会在物理上搬运 part。

注意每个 worker 在启动时会[创建](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L173)自己的一套 [staging 表](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L406)，之后进入一个[死循环](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L191)反复检查是否有未处理的任务，如果没找到新任务就[休眠片刻](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L203C16-L203C16)。我们使用一个为 `SIGINT`（`Ctrl+C`）和 `SIGTERM`（Unix 进程 `kill` 信号）[注册](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L143)的[信号处理器](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L124)，在 worker 被关闭时清理（删除）它的 staging 表。

> 💡 **译注**：为什么这里非要用 staging 表，而不能直接写目标表？因为 ClickHouse 的「删除」不是行级的——`ALTER TABLE DELETE` 是 mutation，删一行也要重写整个 part；而目标表里的 part 又会被后台 merge 合并，一旦合并就再也分不清「哪些 part 是这次失败任务写的」。staging 表把「重试的代价」从「按表大小增长」压成了「按这批文件的 part 数计，且只是 drop 元数据」。在 SharedMergeTree 下 `MOVE PARTITION` 同样只改元数据，所以「失败就 truncate、成功就 move」这套朴素做法才能真的便宜。

另外注意，一个 worker 处理的是原子的[文件块（chunks of files）](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L194)而不是单个文件，以减少在使用复制表时对 [Keeper 的争用](https://clickhouse.com/blog/clickhouse-keeper-a-zookeeper-alternative-written-in-cpp#linearizability-vs-multi-core-processing)。按单文件处理会产生（多得多的）[MOVE PARTITION](https://clickhouse.com/docs/en/sql-reference/statements/alter/partition#move-partition-to-table) 调用，而在复制集群里这些调用都要经 Keeper 协调。此外我们还[随机化](https://github.com/ClickHouse/ClickLoad/blob/main/src/queue_files.py#L127)了文件块的大小，以避免多个并行 worker 同时运行时对 Keeper 造成争用。

![ClickLoad 的分治法与重试边界：staging 表就是事务边界，成功才 MOVE PARTITION 到目标表，失败只需 TRUNCATE 这一张表，从而让整条链路可以无副作用地重试。](/images/posts/clickhouse/blog-0855-supercharge-your-clickhouse-data-loads-part3/01-flow.svg)

### staging 表保证已加载的数据只被存储一次

ClickLoad worker 使用的 `INSERT INTO SELECT FROM` 查询本可以直接把文件数据插入目标表。但 insert 查询一旦失败，为了在重试任务时不造成数据重复，我们就必须把上次失败任务写入的所有数据删掉。当数据是写进 staging 表时，这个删除只需简单 truncate；直接对目标表做则困难得多。

例如，在目标表里直接 drop part 是不可能的，因为最初插入的 part 会在后台被自动[合并](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)（可能还会和之前成功插入的 part 合并在一起）。

依赖[自动插入去重](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#5-deduplication-at-insert-time)通常也不可行，因为：(1) [insert 线程](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers-1)极不可能重建出完全相同的 insert block；(2) 在大量 worker 并发运行时，ClickHouse 每张表[默认](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#replicated-deduplication-window)的去重窗口可能不够用。

最后，用 [OPTIMIZE DEDUPLICATE](https://clickhouse.com/docs/en/sql-reference/statements/optimize) 语句显式去重所有行，(1) 目标表越大这个操作就越重、越慢；(2) 还可能误删源数据文件里本来就故意相同的行。

在重试 insert 之前，想可靠地从目标表里删掉一次失败 insert 写入的数据，唯一办法是使用 [ALTER TABLE DELETE](https://clickhouse.com/docs/en/sql-reference/statements/alter/delete)、[轻量级删除](https://clickhouse.com/docs/en/guides/developer/lightweight-delete)或[轻量级更新](https://clickhouse.com/docs/en/guides/developer/lightweight-update)语句。这些操作最终都会以代价高昂的 [mutation](https://clickhouse.com/docs/en/sql-reference/statements/alter#mutations) 落地，而表越大越贵。

相比之下，绕道 staging 表让我们的 worker 可以按任务是失败还是成功，高效地 drop 或 move part，从而保证加载文件中的每一行在目标表里只被存储一次。

### worker 是轻量的

ClickLoad 的 worker [脚本](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py)只负责编排数据加载，它自己并不真正加载任何数据。真正干活的是 ClickHouse 服务器及其硬件资源：[拉取](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers-1)对象存储中的数据，并写入 ClickHouse 表。

注意运行 ClickLoad 需要一台独立的机器，它要能同时访问源对象存储 bucket 和目标 ClickHouse 实例。由于 worker 的工作方式非常轻量，一台中等规格的机器就[可以](https://github.com/ClickHouse/ClickLoad/blob/main/examples/pypi/README.md#example-for-resiliently-loading-a-large-data-set)跑几百个并行 worker 实例。

### 插入吞吐可以轻松扩展

多个 worker 配合[多台 ClickHouse 服务器](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#clickhouse-cloud)（在 ClickHouse Cloud 中前面还有一个[负载均衡器](https://clickhouse.com/docs/en/cloud/reference/architecture)）可以[扩展](https://github.com/ClickHouse/ClickLoad/blob/main/examples/pypi/README.md#result)摄入吞吐：


![large_data_loads-p3-05.png](https://clickhouse.com/uploads/large_data_loads_p3_05_adf15d96ff.png)


来自所有 worker 的 `INSERT INTO SELECT FROM` 查询会被均匀分发到可用的 ClickHouse 服务器上并行执行。注意每个 worker 都有[自己的](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L617) staging 表。

只要执行 insert 查询的 ClickHouse 服务器资源足够，把 worker 数量翻倍就能让摄入吞吐翻倍。

同样，把 ClickHouse 服务器数量翻倍也能让摄入吞吐翻倍。在我们的测试中，加载一个 6000 亿行以上的[数据集](https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-benchmarks-cost-analysis#pypi-dataset)（配 100 个并行 worker），把一个 ClickHouse Cloud 服务的服务器数从 3 台加到 6 台，摄入吞吐精确翻倍（从每秒 400 万行提升到每秒 800 万行）。

### 可以实现持续摄入

如上所述，每个 worker 都执行一个[死循环](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L191)，检查任务表里是否有未处理的任务，没有新任务时就[休眠片刻](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L203C16-L203C16)。这样一来，只要在对象存储 bucket 里发现新文件就往任务表里追加新的文件加载任务，就能轻松实现持续的数据摄入流程。运行中的 worker 会自动认领这些新排入的任务。我们[这里](https://github.com/ClickHouse/ClickLoad/blob/main/examples/pypi/README.md#setting-up-a-continuous-data-load)描述了一个具体示例，但把具体实现留给读者。

### 支持任意分区键

ClickLoad worker 的文件加载机制与目标表的任何[分区](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key)方案都无关。worker 自己不会创建任何分区。我们也不要求每个被加载的文件属于某个特定分区。相反，目标表可以有任意（或没有）[自定义分区键](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key)，我们在 staging 表（它是目标表的 DDL 级[克隆](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L399)）里照抄这套分区键。

每次[文件块传输](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L261)成功之后，我们只是把「在处理当前这批文件的数据摄入过程中、staging 表上自然产生的那些分区（所对应的 part）」全部[搬](https://github.com/ClickHouse/ClickLoad/tree/main/blog-examples/large-data_loads/src/worker.py#L269)过去。这意味着整体而言，目标表上产生的分区数量，与把所有数据（不使用我们的 ClickLoad 脚本）直接插入目标表时完全一致。

更详细的解释见[这里](https://github.com/ClickHouse/ClickLoad/blob/main/internals#support-for-arbitrary-partitioning-keys)。

### 完全支持 projection 与物化视图

把数万亿行可靠地加载进目标表是很好的第一步。但 [projection](https://clickhouse.com/docs/en/sql-reference/statements/alter/projection) 和[物化视图](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)可以让表拥有[自动的增量聚合](https://www.youtube.com/watch?v=QDAJTKZT8y4&t=414s)和[额外的稀疏主索引](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#using-multiple-primary-indexes)下的多种行序，从而[极大加速你的查询](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes)。

如果在数万亿行数据**已经**初始加载完之后才在目标表上创建 projection 或物化视图，那就需要昂贵的 projection [物化（materialization）](https://clickhouse.com/docs/en/sql-reference/statements/alter/projection#materialize-projection)，或者由 ClickHouse 侧做一次表到表的数据重载来[触发](https://www.youtube.com/watch?v=QDAJTKZT8y4)物化视图。这两者都要再花很长时间，还带着出问题的风险。因此最省事的做法是：在初始数据加载**之前**就创建好 projection 和物化视图。ClickLoad 完全（且透明地）支持这一点。

#### 对 projection 的支持

我们 ClickLoad worker 脚本[创建](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L165)的 staging 表是目标表的完整 DDL 级克隆，包含所有已定义的 projection。由于 projection 的数据 part [是](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#option-3-projections)以子目录形式存放在其宿主表的 [part 目录](https://github.com/ClickHouse/ClickLoad/blob/main/internals#support-for-arbitrary-partitioning-keys)里的，所以每个文件加载任务完成之后，它们会自动从 staging 表被搬到目标表。

#### 对物化视图的支持

下图展示了 ClickLoad 支持物化视图的基本逻辑：


![large_data_loads-p3-06.png](https://clickhouse.com/uploads/large_data_loads_p3_06_55dc349ce4.png)


上图中，目标表挂了两张有关联的物化视图（`MV-1` 和 `MV-2`），它们会在有新的直接插入落到目标表时被触发，并把（[转换后](https://youtu.be/QDAJTKZT8y4?si=a6isJuHsYCG-dTDA)的）数据存进各自的目标表。

我们的 ClickLoad worker 脚本通过自动创建 staging 表来复刻这一行为——不只为主目标表[创建](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L399) staging 表，也[为所有物化视图的目标表](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L419)创建。连同这些额外的 staging 表，我们还会自动[创建](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L422)物化视图触发器的克隆，但把它们配置成响应 staging 表上的插入，并把结果指向对应的目标 staging 表。

当 ① 数据被插入目标表的 staging 表（② 以 part 形式存储）时，这次插入会 ③ 自动触发那些物化视图副本，④ 从而向 staging 物化视图的目标表写入对应数据。如果整个插入成功，我们就 ⑤ 把所有 part（分区）从 staging 表[搬](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L269)到各自对应的表里。如果出问题——比如某张物化视图处理当前数据时报错——我们就把所有 staging 表里的所有 part [drop](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L263) 掉，并[重试](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L256)这次插入。如果超过[最大重试次数](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L23)，我们就跳过（并记录日志）当前文件，继续处理下一个。靠这套机制，我们确保插入是原子的，主目标表与所有关联物化视图之间的数据始终一致。

注意，步骤 ⑤ 把 part 搬进目标表并不会触发任何关联的原始物化视图。

关于失败的物化视图的详细错误信息，可以在 [query_views_log](https://clickhouse.com/docs/en/operations/system-tables/query_views_log) 系统表里查到。

另外，如[上文](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3#any-partitioning-key-is-supported)所述，物化视图的目标表可以有任意（或没有）[自定义分区键](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/custom-partitioning-key)。我们的编排逻辑与此无关。

我们的 ClickLoad worker 脚本目前只支持用 `TO target_table` [子句](https://clickhouse.com/docs/en/sql-reference/statements/create/view#materialized-view)创建的物化视图，不支持[链式](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views#yearly-aggregated-table-and-materialized-view)（`cascaded`）物化视图。

### ClickLoad 在文件大小适中时效果最好

worker 的处理单元是一整个文件。加载某个文件时若出了问题，我们就重载整个文件。因此我们建议使用大小适中的文件——每个文件数百万行而不是数万亿行，压缩后约 100 到 150 MB。这样才能保证重试机制高效。

### 欢迎提交 PR

如上所述，我们 ClickLoad 脚本的起源是在支持交互中帮助一些 ClickHouse Cloud 客户迁移大批量数据。因此这个脚本目前依赖一些云上特有的能力，例如在 [SharedMergeTree](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates) 引擎下 `MOVE PARTITION` [是](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3#the-core-approach)一个轻量操作。该引擎还[便于](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#seamless-cluster-scaling)扩展 ClickHouse 服务器数量以[提高](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3#insert-throughput-can-be-easily-scaled)摄入吞吐。我们还没来得及在其他部署形态上测试这个脚本，但我们[欢迎贡献](https://github.com/ClickHouse/ClickLoad/blob/main)。原则上，只需极小的改动它就应该能在其他部署形态上工作：在分片集群里，[MOVE PARTITION 操作](https://github.com/ClickHouse/ClickLoad/blob/main/src/worker.py#L592)必须在所有分片上执行，例如借助 [ON CLUSTER](https://clickhouse.com/docs/en/sql-reference/distributed-ddl) 子句。另外注意，在使用[零拷贝复制](https://clickhouse.com/docs/en/operations/storing-data#zero-copy)时，MOVE PARTITION 目前不能并发执行。希望这个脚本能作为一个有用的起点，我们也欢迎它在更多用例与场景中被使用，并欢迎一起改进它！

未来，我们预期在构建 [ClickPipes](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3#clickpipes) 对对象存储文件摄入的支持时，会把这些脚本的机制纳入考量。敬请关注后续更新！

## 小结

加载数万亿行的大型数据集可能很有挑战。为解决这个问题，ClickHouse Cloud 提供了 [ClickPipes](https://clickhouse.com/cloud/clickpipes)——一个内置的托管集成方案，支持有韧性地加载大批量数据，能抵御中断并自动重试。如果你的外部数据源暂时还不被支持，我们剖析了 [ClickLoad](https://github.com/ClickHouse/ClickLoad/blob/main/README.md) 的机制——一个用于在长时间跨度内增量、可靠地加载大型数据集的脚本。

关于为大规模数据加载提速的三篇系列到此结束。

---

## 总结

- **长加载的敌人是时间。** 按 1000 万行/秒估算，一天只能加载 864 亿行，几万亿行的迁移必然跨天，而跨天就必然遇到瞬时故障；因此在设计阶段就要把「失败后如何只重试一小块」当作一等需求。
- **两类可重试边界，两种代价。** 直接写目标表时，事后无法按 part 精确删除（part 会被后台合并），只能靠 mutation，而 mutation 随表变大越来越贵；写 staging 表时，失败只需 `TRUNCATE`，代价恒定。
- **KeeperMap 承担了队列的角色。** 任务表放在 KeeperMap 引擎上，利用 Keeper 的线性一致性保证「一个任务只被一个 worker 领走」，因此 worker 可以无状态、可以随时增减、可以跑几百个实例。
- **按文件块而不是按文件调度，是为了保护 Keeper。** 复制集群里每次 `MOVE PARTITION` 都要经 Keeper 协调，块太小会放大协调开销，块大小还要随机化以避免多 worker 同步撞车。
- **物化视图与 projection 要在加载前建好。** 加载完再补，要么付 projection materialization 的代价，要么做一次表到表重载；ClickLoad 用「目标表 + 所有物化视图目标表各建一套 staging 表、再建触发器克隆」的方式在加载期就完成转换，并保证主表与视图数据一致。
- **边界条件要提前确认。** 当前只支持 `TO target_table` 形式的物化视图，不支持级联物化视图；文件建议 100–150 MB；跨分片部署需要自己加 `ON CLUSTER`；零拷贝复制下不能并发执行 `MOVE PARTITION`。
