# 为大规模 ClickHouse 数据加载提速（第一篇）：性能与资源占用的影响因素

> 原文标题：Supercharging your large ClickHouse data loads - Part 1: Performance and resource usage factors
> 原文链接：https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1
> 发布日期：2023-09-19

---

## 核心要点

- ClickHouse 的数据插入机制由三个因素决定性能与资源占用：**insert block 大小**、**insert 并行度**、**硬件规格**。
- 每次插入会按分区键把数据攒成内存 block，排序、执行引擎优化、压缩后写成一个新的 **part**；block 越大，产生的 part 越少，磁盘 I/O 与后台合并的负担越轻。
- 服务器拉取数据时，block 大小由 `min_insert_block_size_rows`（默认约 104 万行）与 `min_insert_block_size_bytes`（默认 256 MB）控制，任一阈值先到即触发落盘；注意 256 MB 指的是**未压缩**的内存尺寸。
- 客户端推送数据时，block 由谁生成取决于格式与接口：非 native 格式由服务端按 `max_insert_block_size`（默认约 100 万行）切块，native 格式（`clickhouse-client`、Go / Python / C++ 客户端）由客户端切块。
- 并行 insert 线程数由 `max_insert_threads` 控制，默认值为 OSS 1、ClickHouse Cloud 4；配 `s3Cluster`、`hdfsCluster`、`urlCluster` 这类集群表函数可以在多台服务器上再放大并行度。
- part 会被持续合并到压缩大小约 150 GiB，被合并掉的 part 标记为 inactive 并在可配置的分钟数后删除——这就是 MergeTree 名字的由来。

## 导读

一次几百亿行的数据加载，究竟是「让 ClickHouse 把硬件跑满」还是「把资源占用压下来」，取决于你的场景；但无论选哪条路，可调的旋钮只有三个：block 多大、并行度多高、硬件多强。这篇文章是这个三篇系列的第一篇，不讲调优参数的具体取值，而是先把机制讲透——数据从一条 insert 语句变成一个 part 的全过程，以及 block 大小在服务端拉取与客户端推送两种路径下分别由谁决定、由哪个设置控制。读完之后你会有能力判断：为什么调大 block 能减少 merge、为什么并行度不是越高越好、以及为什么后两篇的调优能从这套机制里推出来。

---

![header.png](https://clickhouse.com/uploads/header_d0211623d1.png)

本文是 `Supercharging your large ClickHouse data loads` 系列的一部分：

- [为大规模数据加载调优速度](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)
- [让大规模数据加载具备韧性](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3)

## 引言

ClickHouse [在设计上](https://clickhouse.com/docs/en/faq/general/why-clickhouse-is-so-fast)就追求快速与资源高效。只要你允许，ClickHouse 就能把所在硬件的性能压到理论极限，以惊人的[速度](https://twitter.com/clickhousedb/status/1702719310945255559?s=46&t=EzUAGZ5p_COplqQSe0ADbg)加载数据。或者反过来，你也可以降低大数据加载的资源占用。这取决于你想达成什么。在这个共三篇的系列里，我们会提供必要的知识、指导与最佳实践，帮你的大数据加载同时拿到韧性和速度。这第一篇打地基：描述 ClickHouse 中数据插入的基本机制，以及控制资源占用与性能的三个主要因素。在[第二篇](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)里，我们会走上赛道，把一次大数据加载的速度调到最大。在系列的最后一篇，我们会讨论一些措施，让你的大数据加载能扛住网络中断之类的瞬时故障。

先从探索 ClickHouse 基本的数据插入机制开始。

## 数据插入机制

下图勾勒了向 [MergeTree 引擎族](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family)表插入数据的一般机制：

![large_data_loads-p1-01.png](https://clickhouse.com/uploads/large_data_loads_p1_01_c741aed514.png)

服务器收到一段数据（例如来自一条 [insert 查询](https://clickhouse.com/docs/en/sql-reference/statements/insert-into)），然后 ① 按分区键把收到的数据（[至少](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#when-the-server-forms-the-blocks)）形成一个内存中的插入 [block](https://clickhouse.com/docs/en/development/architecture#block)（[每个](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)分区键一个）。block 里的数据会被[排序](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#data-is-stored-on-disk-ordered-by-primary-key-columns)，并执行表引擎相关的[优化](https://clickhouse.com/docs/en/operations/settings/settings#optimize-on-insert)。接着数据被[压缩](https://clickhouse.com/docs/en/about-us/distinctive-features#data-compression)，② 以一个新的数据 [part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)的形式写入数据库存储。

注意也有一些[情况](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#when-the-client-forms-the-blocks)是由客户端而非服务器来形成插入 block 的。

有三个主要因素会影响 ClickHouse 数据插入机制的性能与资源占用：**insert block 大小**、**insert 并行度**和**硬件规格**。本文余下部分就来讨论这些因素以及配置它们的方式。

![插入的闭环：数据先在内存里按分区键攒成 block，排序与压缩后落成一个 part；part 攒多了触发后台 merge，而 merge 与 insert 争抢同一批 CPU 和内存——这正是后文三个旋钮互相牵制的原因。](/images/posts/clickhouse/blog-0853-supercharge-your-clickhouse-data-loads-part1/01-flow.svg)

## insert block 大小

### 对性能与资源占用的影响

![large_data_loads-p1-02.png](https://clickhouse.com/uploads/large_data_loads_p1_02_b803b7ca13.png)

insert block 大小同时影响 ClickHouse 服务器的[磁盘文件](https://en.wikipedia.org/wiki/Category:Disk_file_systems) [I/O](https://en.wikipedia.org/wiki/Input/output) 用量与内存用量。更大的 block 占用更多内存，但会生成更大、数量更少的初始 part。ClickHouse 为加载大量数据而需要创建的 part 越少，所需的磁盘文件 I/O 与自动[后台合并](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)也就越[少](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)。

如何配置 insert block 大小，取决于数据是怎么摄入的：是 ClickHouse 服务器自己去拉，还是外部客户端推过来？

### 数据由 ClickHouse 服务器拉取时的配置

当把 [INSERT INTO SELECT](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-the-results-of-select) 查询与[集成表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations)或[表函数](https://clickhouse.com/docs/en/sql-reference/table-functions)结合使用时，数据由 ClickHouse 服务器自己拉取：

![large_data_loads-p1-03.png](https://clickhouse.com/uploads/large_data_loads_p1_03_955143fa6a.png)

在数据完全加载之前，服务器会执行一个循环：

① 拉取并解析下一段数据，从中形成内存中的数据 block（[每个](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)分区键一个）。

② 把 block 写入存储上新的 part。

回到 ①

在 ① 中，这段数据的大小取决于 insert block 大小，可以通过两个设置控制：

* [min_insert_block_size_rows](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-rows)（默认：1048545 行）
* [min_insert_block_size_bytes](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-bytes)（默认：256 MB）

当 insert block 中攒够指定的行数、或者达到配置的数据量（先到者为准），就会触发把这个 block 写入新的 part。插入循环继续回到 ① 步。

注意 `min_insert_block_size_bytes` 的值指**未压缩**的内存 block 大小（而非压缩后的磁盘 part 大小）。另外注意，创建出来的 block 和 part 很少精确包含配置的行数或字节数，因为 ClickHouse 是流式地、按行 [block](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size) 处理数据的。因此这些设置给出的是最小阈值。

### 数据由客户端推送时的配置

取决于客户端或客户端库使用的数据传输[格式](https://clickhouse.com/docs/en/interfaces/formats)与[接口](https://clickhouse.com/docs/en/interfaces/overview)，内存中的数据 block 可能由 ClickHouse 服务器形成，也可能由客户端自己形成。这决定了 block 大小在哪里、以何种方式被控制。这还进一步取决于使用的是同步插入还是异步插入。

#### 同步插入

##### 服务器形成 block 时

当客户端取到一批数据，用[同步](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#synchronous-data-inserts-primer)插入查询以非 native 格式发出去时（例如 [JDBC driver](https://github.com/ClickHouse/clickhouse-java) 插入时[使用](https://github.com/ClickHouse/clickhouse-java#features) [RowBinary](https://clickhouse.com/docs/en/interfaces/formats#rowbinary)），服务器会解析 insert 查询的数据，从中形成（至少）一个内存 block（[每个](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)分区键一个），并以 part 的形式写入存储：

![large_data_loads-p1-04.png](https://clickhouse.com/uploads/large_data_loads_p1_04_00ae369460.png)

insert 查询的行值数量自动决定了 block 大小。不过一个 block（[每个](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)分区键）的最大尺寸可以用 [max_insert_block_size](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_insert_block_size) 行设置来配置。如果由 insert 查询数据形成的单个 block 包含超过 `max_insert_block_size` 行（默认值[约为](https://clickhouse.com/docs/en/operations/settings/settings#settings-max_insert_block_size) 100 万行），那么服务器会相应创建额外的 block 与 part。

为了最小化创建的（以及[待合并](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)的）part 数量，我们通常[建议](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)在客户端缓冲数据、按批次插入，也就是「少而大」的插入，而不是「多而小」的插入。

##### 客户端形成 block 时

ClickHouse 命令行客户端（[clickhouse-client](https://clickhouse.com/docs/en/interfaces/cli)），以及一些特定编程语言的库，比如 [Go](https://clickhouse.com/docs/en/integrations/go)、[Python](https://clickhouse.com/docs/en/integrations/python) 和 [C++](https://clickhouse.com/docs/en/interfaces/cpp) 客户端，会在客户端侧形成插入 block，并通过 [native 接口](https://clickhouse.com/docs/en/interfaces/tcp)以 [native 格式](https://clickhouse.com/docs/en/interfaces/formats#native)发送给 ClickHouse 服务器，服务器直接把这些 block 写入存储。

例如，如果用 ClickHouse 命令行客户端插入一些数据：

```bash
./clickhouse client --host ...  --password …  \
 --input_format_parallel_parsing 0 \
 --max_insert_block_size 2000000 \
 --query "INSERT INTO t FORMAT CSV" < data.csv
```

那么客户端自己会解析数据、从中形成内存 block（[每个](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)分区键一个），以 native 格式通过 ClickHouse native 协议发给服务器，服务器再把 block 作为 part 写入存储：

![large_data_loads-p1-05.png](https://clickhouse.com/uploads/large_data_loads_p1_05_210c345b0d.png)

客户端侧的内存 block 大小（以行数计）可以通过 `max_insert_block_size`（默认：1048545 行）命令行选项控制。

注意我们在上面的示例命令行调用里关掉了[并行解析](https://github.com/ClickHouse/ClickHouse/blob/d1d2f2c1a4979d17b7d58f591f56346bc79278f8/src/Processors/Formats/Impl/ParallelParsingInputFormat.h#L27)。否则 clickhouse-client 会忽略 `max_insert_block_size` 设置，转而把并行解析产生的多个 block 压成一个 insert block。

另外注意客户端侧的 `max_insert_block_size` 设置是 clickhouse-client 特有的。你需要查阅自己所用客户端库的文档与设置，寻找类似的配置。

#### 异步数据插入

除了客户端侧批处理之外，或者作为它的补充，你还可以使用[异步插入](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#asynchronous-inserts)。使用异步数据插入时，无论用的是哪个客户端、哪种格式和协议，block 总是由服务器形成：

![large_data_loads-p1-06.png](https://clickhouse.com/uploads/large_data_loads_p1_06_6f3e4ad9c9.png)

使用异步插入时，收到的 insert 查询里的数据首先被放进一个内存缓冲区（见上图 ①、②、③），然后 ④ 当缓冲区按[配置项](https://clickhouse.com/docs/en/optimize/asynchronous-inserts)被刷出时（例如攒够了一定量的数据），服务器解析缓冲区里的数据并从中形成内存 block（[每个](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse#poorly-chosen-partitioning-key)分区键一个），⑤ 以 part 的形式写入存储。如果单个 block 会包含超过 `max_insert_block_size` 行，那么服务器会相应创建额外的 block 与 part。

### part 越多 = 后台 part 合并越多

配置的 insert block 越小，一次大数据加载产生的初始 part 就越多，与数据摄入并发执行的后台 part 合并也越多。这会造成资源争抢（CPU 与内存），并且在摄入结束后还需要额外时间才能达到[健康](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#parts-to-throw-insert)的 part 数量。

ClickHouse 会持续把 part [合并](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)成更大的 part，直到它们[达到](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#max-bytes-to-merge-at-max-space-in-pool)约 150 GiB 的压缩大小。下图展示了 ClickHouse 服务器如何合并 part：

![large_data_loads-p1-07.png](https://clickhouse.com/uploads/large_data_loads_p1_07_9943fa1787.png)

单台 ClickHouse 服务器会利用多个[后台合并线程](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#background_pool_size)执行并发的 [part 合并](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)。每个线程执行一个循环：

① 决定接下来合并哪些 part，并把这些 part 作为 block 加载进内存。

② 在内存中把加载的 block 合并成一个更大的 block。

③ 把合并后的 block 作为新的 part 写入磁盘。

回到 ①

注意 ClickHouse 不一定一次性把整个待合并 part 加载进内存。基于若干[因素](https://clickhouse.com/codebrowser/ClickHouse/src/Storages/MergeTree/MergeTreeSettings.h.html#DB::MergeTreeSettingsTraits::Data::vertical_merge_algorithm_min_rows_to_activate)，为了降低内存消耗（代价是合并速度），所谓的[垂直合并](https://clickhouse.com/codebrowser/ClickHouse/src/Storages/MergeTree/MergeTreeSettings.h.html#DB::MergeTreeSettingsTraits::Data::enable_vertical_merge_algorithm)会按 block 分块加载并合并 part，而不是一口气做完。此外注意，[增加](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#hardware-size) CPU 核数与 RAM 大小会提高后台合并的吞吐。

被合并进更大 part 的 part 会被标记为 [inactive](https://clickhouse.com/docs/en/operations/system-tables/parts)，并在[可配置](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#old-parts-lifetime)的若干分钟之后最终被删除。随着时间推移，这会形成一棵由合并后的 part 组成的树。Merge [Tree] 表（[合并树](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family)）的名字就来源于此：

![large_data_loads-p1-08.png](https://clickhouse.com/uploads/large_data_loads_p1_08_5686d39d92.png)

每个 part 属于某个特定的 level，表示导致该 part 的合并次数。

## insert 并行度

### 对性能与资源占用的影响

![large_data_loads-p1-09.png](https://clickhouse.com/uploads/large_data_loads_p1_09_107cc90b91.png)

一台 ClickHouse 服务器可以并行地处理和插入数据。insert 并行度的高低影响 ClickHouse 服务器的摄入吞吐与内存占用。并行地加载和处理数据需要更多主内存，但数据处理得更快，从而提升摄入吞吐。

insert 并行度如何配置，同样取决于数据是怎么摄入的。

### 数据由 ClickHouse 服务器拉取时的配置

有些集成表函数，比如 [s3](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3#wildcards-in-path)、[url](https://clickhouse.com/docs/en/sql-reference/table-functions/url#globs-in-url) 和 [hdfs](https://clickhouse.com/docs/en/sql-reference/table-functions/hdfs#globs_in_path)，允许通过 [glob 模式](https://en.wikipedia.org/wiki/Glob_(programming))指定一组待加载文件名。当 glob 模式匹配到多个已存在的文件时，ClickHouse 可以利用并行运行的 insert 线程（每台服务器），跨文件以及文件内部并行读取，并把数据并行插入表中：

![large_data_loads-p1-10.png](https://clickhouse.com/uploads/large_data_loads_p1_10_ae85480503.png)

在所有文件的所有数据都被处理完之前，每个 insert 线程执行一个循环：

① 取下一段未处理的文件数据（段大小基于配置的 block 大小），从中创建内存数据 block。

② 把 block 写入存储上新的 part。

回到 ①。

这类并行 insert 线程的数量可以用 [max_insert_threads](https://clickhouse.com/docs/en/operations/settings/settings#settings-max-insert-threads) 设置配置。默认值在 OSS 上是 1，在 [ClickHouse Cloud](https://clickhouse.com/cloud) 上是 4。

文件数量很大时，多 insert 线程的并行处理工作得很好。它可以同时把可用的 CPU 核与网络带宽（用于并行下载文件）吃满。而在只有少数几个大文件要加载进表的场景下，ClickHouse 会自动建立较高的数据处理并行度，并通过为每个 insert 线程额外派生 reader 线程来并行读取（下载）大文件内部更多不同的区间，从而优化网络带宽使用。对进阶读者，[max_download_threads](https://clickhouse.com/codebrowser/ClickHouse/src/Core/Settings.h.html#DB::SettingsTraits::Data::max_download_threads) 与 [max_download_buffer_size](https://clickhouse.com/codebrowser/ClickHouse/src/Core/Settings.h.html#DB::SettingsTraits::Data::max_download_buffer_size) 这两个设置可能值得关注。这个机制目前[已实现](https://clickhouse.com/docs/en/whats-new/changelog/2022#performance-improvement-8)于 [s3](https://github.com/ClickHouse/ClickHouse/pull/35571) 和 [url](https://github.com/ClickHouse/ClickHouse/pull/35150) 表函数。此外，对于[太小](https://github.com/ClickHouse/ClickHouse/blob/f5e8028bb12e0e01438e6aeccee426fcd95805c7/src/Storages/StorageS3.cpp#L603)、不值得并行读取的文件，ClickHouse 会通过异步预读这类文件来自动[预取](https://github.com/ClickHouse/ClickHouse/blob/f5e8028bb12e0e01438e6aeccee426fcd95805c7/src/Storages/StorageS3.cpp#L608)数据以提高吞吐。

#### 并行服务器

一些支持 glob 模式、可并行加载多个文件的集成表函数还有集群版本，例如 [s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster)、[hdfsCluster](https://clickhouse.com/docs/en/sql-reference/table-functions/hdfsCluster) 和 [urlCluster](https://clickhouse.com/docs/en/sql-reference/table-functions/urlCluster)。这些表函数通过在多台服务器上并行利用前述的多个并行 insert 线程，进一步提高 insert 并行度：

![large_data_loads-p1-11.png](https://clickhouse.com/uploads/large_data_loads_p1_11_4a860c1a87.png)

最初收到 insert 查询的服务器先解析 glob 模式，然后动态地把每个匹配文件的处理分派给其他服务器（以及它自己）。

### 数据由客户端推送时的配置

ClickHouse 服务器可以[并发地](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#max_thread_pool_size)接收并执行 insert 查询。客户端可以通过运行并行的客户端侧线程来利用这一点：

![large_data_loads-p1-12.png](https://clickhouse.com/uploads/large_data_loads_p1_12_36165c2b97.png)

每个线程执行一个循环：

① 取下一段数据，用它创建一条 insert。

② 把 insert 发给 ClickHouse（并等待插入成功的确认）。

回到 ①

或者作为补充，也可以由[多个客户端](https://clickhouse.com/blog/real-world-data-noaa-climate-data#load-the-data)并行向 ClickHouse 发送数据：

![large_data_loads-p1-13.png](https://clickhouse.com/uploads/large_data_loads_p1_13_6ac850dbf2.png)

#### 并行服务器

在 [ClickHouse Cloud](https://clickhouse.com/cloud) 中，insert 会通过[负载均衡器](https://clickhouse.com/docs/en/cloud/reference/architecture)均匀分布到多台 ClickHouse 服务器上。传统的 [shared-nothing](https://en.wikipedia.org/wiki/Shared-nothing_architecture) ClickHouse [集群](https://clickhouse.com/company/events/scaling-clickhouse)则可以用[分片](https://clickhouse.com/docs/en/architecture/horizontal-scaling)加[分布式表](https://clickhouse.com/docs/en/engines/table-engines/special/distributed)的组合，把 insert 负载均衡到多台服务器上：

![large_data_loads-p1-14.png](https://clickhouse.com/uploads/large_data_loads_p1_14_94303ae6e6.png)

## 硬件规格

### 对性能的影响

![large_data_loads-p1-15.png](https://clickhouse.com/uploads/large_data_loads_p1_15_4d13a2d2a5.png)

可用的 CPU 核数与 RAM 大小会影响：

* 所支持的 [part 初始大小](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#insert-block-size)
* 可能的 [insert 并行度](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#insert-parallelism)
* [后台 part 合并](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)的吞吐

并因此影响整体的摄入吞吐。

CPU 核数与 RAM 大小改起来有多容易，取决于摄入发生在 ClickHouse Cloud 还是传统的 shared-nothing ClickHouse 集群。

### ClickHouse Cloud

因为在 [ClickHouse Cloud](https://clickhouse.com/cloud) 中存储与 ClickHouse 服务器完全[分离](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#clickhouse-cloud-enters-the-stage)，你[可以](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#automatic-cluster-scaling)自由地[要么](https://clickhouse.com/docs/en/manage/scaling#vertical-and-horizontal-scaling)改变现有服务器的规格（CPU 与 RAM），要么快速增加额外的服务器（[不需要](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#example)对数据做任何物理重分片或再平衡）：

![large_data_loads-p1-16.png](https://clickhouse.com/uploads/large_data_loads_p1_16_57f6d9e7b9.png)

额外的服务器随后会自动[参与](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#example)[并行数据摄入](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#insert-parallelism)和[后台 part 合并](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)，从而大幅缩短整体摄入时间。

### 传统 shared-nothing ClickHouse 集群

在传统的 [shared-nothing](https://en.wikipedia.org/wiki/Shared-nothing_architecture) ClickHouse [集群](https://clickhouse.com/company/events/scaling-clickhouse)里，数据存储在每台服务器本地：

![large_data_loads-p1-17.png](https://clickhouse.com/uploads/large_data_loads_p1_17_b4ff9ef0e7.png)

增加额外服务器[需要](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#example)手工修改配置[变更](https://clickhouse.com/company/events/scaling-clickhouse)，并且比在 ClickHouse Cloud 上花更多时间。

> 💡 **译注**：为什么「硬件规格」被列成一个性能因素，而不是背景条件？因为它是另外两个旋钮的**上限**。block 大小受主内存约束（block 在内存里构建，压缩前后的副本同时存在），并行度受核数约束（每个 insert 线程要独占一份 block 内存，还要给后台 merge 留核）。所以同样的调优参数换到一半规格的机器上就会失效甚至 OOM——这也是第二篇里那条「block 字节数 ≈ 峰值内存 /（3 × 线程数）」公式的由来：它把内存这个硬约束直接写进了参数计算。顺带一提，ClickHouse Cloud 与 shared-nothing 集群的差别不在参数上，而在「改硬件要多久」：前者分钟级、无需重分片，后者要手工改配置并搬数据。

## 小结

你可以让 ClickHouse 全速加载数据，办法是让它的数据插入机制充分利用所在硬件。或者反过来，你也可以降低大数据加载的资源占用。这取决于你的数据加载场景。为此，我们探索了 ClickHouse 的数据插入机制如何工作，以及在 ClickHouse 中如何控制、配置大数据加载的三个主要性能与资源占用因素：**insert block 大小**、**insert 并行度**和**硬件规格**。

有了这些，我们为后面两篇文章铺好了路——把它们变成快速且具备韧性的数据加载最佳实践。在本系列的[下一篇](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)中，我们会走上赛道，在同一套硬件上把一个大规模数据插入做到比默认设置快 3 倍。

敬请期待！

---

## 总结

- **三个旋钮，一条内存约束。** block 大小决定 part 数量与 I/O、后台合并压力；并行度决定处理速度；硬件规格决定前两者能开到多大。三者不是独立变量，内存就是那条把它们绑在一起的绳。
- **「谁形成 block」决定「哪个设置生效」。** 服务端拉取（`INSERT INTO SELECT` + 集成表引擎 / 表函数）看 `min_insert_block_size_rows|bytes`；客户端推送时，非 native 格式由服务端按 `max_insert_block_size` 切块，native 格式（clickhouse-client、Go/Python/C++）由客户端切块，配置项也换到客户端侧。
- **两个容易被忽略的细节**：`min_insert_block_size_bytes` 是未压缩的内存尺寸，不是磁盘 part 大小；`clickhouse-client` 若开着并行解析，`max_insert_block_size` 会被忽略。
- **part 越多不等于越慢，但合并压力真的会更重。** part 会被逐层合并到约 150 GiB，期间与 insert 抢 CPU 和内存；摄入结束后还要等 part 数降到健康水位，这部分时间常被漏算进「加载耗时」。
- **并行度有两个维度**：单机的 `max_insert_threads`（OSS 默认 1，Cloud 默认 4），以及集群版表函数（`s3Cluster` / `hdfsCluster` / `urlCluster`）带来的跨服务器并行。
- 一句话：先把「block 怎么来、part 怎么合」搞清楚，第二篇的调优参数才有推导依据，而不是靠试。
