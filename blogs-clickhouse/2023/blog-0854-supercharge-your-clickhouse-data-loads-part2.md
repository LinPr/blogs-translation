# 为大规模 ClickHouse 数据加载提速（第二篇）：把一次大加载调到最快

> 原文标题：Supercharging your large ClickHouse data loads - Part 2: Tuning a large data load for speed
> 原文链接：https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2
> 发布日期：2023-10-17
> 原文作者：Tom Schreiber

---

## 核心要点

- 在完全相同的硬件上（3 台各 59 核、236 GiB 内存的 ClickHouse Cloud 服务器），把 `max_insert_threads` 与 insert block 大小调到位后，653.3 亿行的加载耗时降到了默认设置的约 **1/3**。
- 这组硬件的甜点是 **32 个并行 insert 线程 + 1000 万行 block**：只产出约 6500 个初始 part，留出的 27 个核足以把 part 合并到 3000 个以下。
- 默认配置（block 约 100 万行、ClickHouse Cloud 默认 4 个 insert 线程）峰值内存只有 7 GiB/台，却要 **4 小时以上**才能把 6.5 万个初始 part 合并到健康水位。
- block 大小和线程数在内存上互相挤占：1000 万行 block 塞不进 59 线程的内存预算；2000 万行以上则线程数上不去，并行度不足。
- 经验公式：`min_insert_block_size_bytes` ≈ 预期峰值内存 /（约 3 × `max_insert_threads`），同时把 `min_insert_block_size_rows` 置 0 关闭按行阈值。
- 借助 SharedMergeTree 与集群横向扩容，吞吐随服务器数量**线性**增长：单台约 400 万行/秒，653.3 亿行约 240 分钟，加机器就能继续缩短。

## 导读

一次几百亿行的 insert 到底该开多少并行线程、每个 block 攒多大？这篇文章用 653.3 亿行、约 14 TiB 原始数据（落盘压缩后约 1.2 TiB）的 PyPi 数据集做了一组系统的实测，把 block 大小从 100 万行一路翻倍到 8000 万行，线程数从 4 翻到 59 内可用内存的上限。结论不是「越大越好」也不是「越多越好」，而是一个受内存约束的平衡点：32 线程配 1000 万行，耗时约为默认设置的 1/3。文章还给出了不用反复试跑就能估算参数的公式，以及在 ClickHouse Cloud 上靠加节点突破单机上限的线性扩展实测。读完你能带走的是两条旋钮的调节逻辑、一条可直接套用的公式，以及「为什么后台 merge 线程必须留够 CPU」这个常被忽略的前提。

---

![large_data_loads-p2-01.png](https://clickhouse.com/uploads/large_data_loads_p2_01_e9832557ed.png)

本文是 `Supercharging your large ClickHouse data loads` 系列的一部分：

- [性能与资源占用因素](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1)
- [让大规模数据加载具备韧性](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part3)

## 走上赛道

在这个共三篇、主题是为大规模数据加载提速的系列里，第二篇要把[第一篇](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1)里的理论付诸实践：我们演示如何在同一套硬件上，把一个数百亿行的 insert 跑得比默认设置快 3 倍。我们会给出一条公式，用来为你的摄入场景确定最佳的 block 大小 / 并行度配比。最后，我们还会借助 ClickHouse Cloud 新的 SharedMergeTree 表引擎、配合轻松的集群横向扩容，跑出突破限速的成绩。

注意，这里演示的只是「数据由 ClickHouse 服务器自己拉取」的调优场景。如果你关心的是由客户端把数据推给 ClickHouse 的场景，可以读[这篇](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse)。

## 挑战

用 ClickHouse 做[大规模数据加载](https://clickhouse.com/blog/asynchronous-data-inserts-in-clickhouse#data-needs-to-be-batched-for-optimal-performance)就像驾驶一台高性能的 F1 赛车 🏎。原始马力绰绰有余，你完全可以让自己的大加载跑出最高速度。但要拿到极限的摄入性能，你必须同时选好：(1) 足够高的挡位（[insert block 大小](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#insert-block-size)），(2) 合适的油门深度（[insert 并行度](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#insert-parallelism)），而这两者又取决于 (3) 实际可用的马力（[CPU 核数与内存](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#hardware-size)）。

理想情况下，我们想用**最高挡**、**全油门**去开这台赛车：

- 最高挡：我们把 [insert block 大小配得越大](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers)，ClickHouse 需要创建的 part 就越少，随之减少的还有[磁盘文件](https://en.wikipedia.org/wiki/Category:Disk_file_systems) [I/O](https://en.wikipedia.org/wiki/Input/output) 和[后台 merge](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)。
- 全油门：我们把[并行 insert 线程数配得越高](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers-1)，数据处理得就越快。

但这两个性能因素之间存在互相牵制的权衡（另外还要与后台 part merge 之间做权衡）。ClickHouse 服务器可用的主内存是有限的。block 越大，占用的[主内存越多](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#impact-on-performance-and-resource-usage)，这反过来限制了我们可以使用的并行 insert 线程数。反之，并行 insert 线程越多，需要的主内存也[越多](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#impact-on-performance-and-resource-usage-1)，因为 insert 线程数决定了同时在内存中构建的 insert block 数量，这又限制了单个 block 能有多大。此外，insert 线程与[后台 merge 线程](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)之间还会争抢资源。配置大量的 insert 线程会（1）产生更多需要合并的 part，（2）从后台 merge 线程手里抢走 CPU 核和内存。

我们要解决的挑战，是找到一个甜点：block 足够大、并行 insert 线程也足够多，从而拿到尽可能高的插入速度。

## 实验

下面几节里，我们把这些 block 大小 / 并行度配置拿去实测，评估它们对摄入速度的影响。

### 测试数据

实验所用数据来自 [PyPi 数据集](https://clickhouse.com/blog/clickhouse-vs-snowflake-for-real-time-analytics-benchmarks-cost-analysis#pypi-dataset)（托管在 GCS bucket 里）。它包含 **653.3 亿行**，原始未压缩大小约 **14 TiB**；存进 ClickHouse 表之后，磁盘上的压缩大小约 **1.2 TiB**。

### 测试表与 insert 查询

这些测试里，我们尽可能快地把数据摄入一个 ClickHouse Cloud [服务](https://clickhouse.com/pricing)中的[表](https://gist.github.com/tom-clickhouse/50ec22c9cf6a5569c45d1aea958a09d4)。该服务由 3 台 ClickHouse 服务器组成，每台 59 个 CPU 核、236 GiB 内存。我们使用一条 [INSERT INTO SELECT 查询](https://gist.github.com/tom-clickhouse/808dd03d7bc4cf061bf98b7bbb77c3a6)，配合 [s3Cluster](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#parallel-servers) 集成表函数（它与 GCS 兼容）。

![large_data_loads-p2-02.png](https://clickhouse.com/uploads/large_data_loads_p2_02_a34ea2bb28.png)

我们先用 [insert block 大小](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-bytes)和 [insert 线程数](https://clickhouse.com/docs/en/operations/settings/settings#max-insert-threads)的默认值摄入这个大数据集，然后用不同的数值重复这次加载，评估它们对加载耗时的影响。

### 用于内省性能指标的查询

我们使用下面这些针对[系统表](https://clickhouse.com/blog/clickhouse-debugging-issues-with-system-tables)的 SQL 查询，来内省测试[结果](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#top-speed)中可视化的摄入性能指标：

- [摄入结束时的活跃 part 数](https://gist.github.com/tom-clickhouse/5c17431de8716041e10acde1ef379a8a)
- [活跃 part 数降到 3k 以下所需的时间](https://gist.github.com/tom-clickhouse/d4df796c10a318a4c95061362e486ab5)
- [写入存储的初始 part 数](https://gist.github.com/tom-clickhouse/beebf6b9f7876b4c100c4e234771b221)
- [每个集群节点写入存储的初始 part 数](https://gist.github.com/tom-clickhouse/1435eba5e76701bee00a9145f40aec79)

## 换挡

![large_data_loads-p2-03.png](https://clickhouse.com/uploads/large_data_loads_p2_03_dc77564d85.png)

为了说明 insert block 大小如何影响产生的 part 数量（以及需要合并的 part 数量），下图把各种 [insert block 大小](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#insert-block-size)（以行数计）与单个 block 在内存中的（未压缩）平均大小、以及对应单个[数据 part](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree#mergetree-data-storage)在磁盘上的（[压缩](https://clickhouse.com/docs/en/about-us/distinctive-features#data-compression)）平均大小画在一起，并叠加了写入存储的 part 平均总数。之所以给的是平均值，是因为如[第一篇](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers)所述，由于 ClickHouse 是[流式](https://clickhouse.com/company/events/query-performance-introspection)地按行-[block](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size)处理数据，实际创建的 block 和 part 很少恰好等于配置的行数或字节数。也就是说，这些配置项给出的是下限阈值。

_另外请注意，这些数字取自下一节中不同摄入测试跑的[结果](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#top-speed)。_

![large_data_loads-p2-04.png](https://clickhouse.com/uploads/large_data_loads_p2_04_1b4f466d4f.png)

可以看到，[配置](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#configuration-when-data-is-pulled-by-clickhouse-servers)的 insert block 越大，存储这份测试数据（约 1.2 TiB 的压缩表数据）所需要创建（并[合并](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)）的 part 就越少。例如 block 为 100 万行时，磁盘上会创建 6.5 万个初始 part（平均压缩大小 20 MiB）；而 block 为 8000 万行时，只会创建 817 个初始 part（平均压缩大小 1.5 GiB）。

## 标准速度

下图的[结果](https://gist.github.com/tom-clickhouse/6c2bd2b6bd18aca4a1cce665d0c806fe)来自使用默认 insert block 大小（[约 100 万行](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-rows)）、但 insert 线程数不同的几次摄入。图中展示了峰值内存占用，以及 part 数量降到 3000（[建议值](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#parts-to-throw-insert)）所需的耗时：

![large_data_loads-p2-05.png](https://clickhouse.com/uploads/large_data_loads_p2_05_8bcb732865.png)

在 ClickHouse Cloud 默认的 4 个摄入线程下（OSS 版默认不开并行摄入线程），每台服务器峰值内存占用为 7 GiB。从摄入开始，到[最初创建的 6.5 万个 part](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#shifting-gears) 合并到健康水位（少于 3000 个 part，见[此处定义](https://clickhouse.com/docs/en/operations/settings/merge-tree-settings#parts-to-throw-insert)），需要 4 小时以上。默认设置下，ClickHouse 试图在资源占用上取得良好平衡，以支撑并发用户的并发任务；但一套配置并不适合所有场景。我们这里的目标是：为一个只服务于单一用途的专用服务做调优——以最高速度插入我们的数据集。

如果我们把使用的并行 insert 线程数提高到与 59 个可用 CPU 核匹配，那么相比更低的线程配置，达到 3k 活跃 part 的时间反而变长。

耗时最低的是 16 个 insert 线程，它给与数据插入并发运行的后台 part [merge 线程](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1#more-parts--more-background-part-merges)留下了充裕的 CPU 核（总共 59 个）。

注意上图中最上方那条蓝色横线表示每台服务器可用的内存（236 GiB RAM）。可以看到，我们在提高 insert block 大小和内存占用（上图中的蓝色竖条）方面还有很大空间。

目前我们是把油门踩到底（最多 59 个 insert 线程），却挂在很低的挡位（每个初始 part 只有 100 万行），结果整体摄入速度很低。下一节我们来找一个更好的挡位与油门组合。

## 最高速度

![large_data_loads-p2-06.png](https://clickhouse.com/uploads/large_data_loads_p2_06_0ed79d0f98.png)

为了找出 insert block 大小与 insert 线程数的完美组合，我们针对这些插入速度因素跑了多组系统化的组合。下图展示了这些摄入测试的结果，其中 insert block 大小被翻了几次倍（从 [100 万](https://gist.github.com/tom-clickhouse/6c2bd2b6bd18aca4a1cce665d0c806fe)到 [500 万](https://gist.github.com/tom-clickhouse/bfd88290a696144de9b5f6d4d07f0c08)，到 [1000 万](https://gist.github.com/tom-clickhouse/4cff7a19f89faac96f53f2e3963403b3)，到 [2000 万](https://gist.github.com/tom-clickhouse/174b81144169ae02dcec1c4518839f53)，到 [4000 万](https://gist.github.com/tom-clickhouse/8955d5a57ad4babf84690a10f90da97a)，直到 [8000 万](https://gist.github.com/tom-clickhouse/3570f02b38e8b5f11351cd2d446f7d8c)）：

![large_data_loads-p2-07.png](https://clickhouse.com/uploads/large_data_loads_p2_07_357c63e939.png)

对每个 block 大小，我们都把 insert 线程数翻倍（从 4 开始），直到峰值内存占用（蓝色竖条）几乎顶到每台服务器的可用内存（蓝色横线）。黄色圆圈表示从摄入开始、到最初创建的所有 part 全部合并到少于 3000 个的健康水位所耗的时间。

我们达到最高速度的配置是：32 个并行 insert 线程、insert block 大小 1000 万行，把数据集的 653.3 亿行摄入完毕。这就是 59 核 / 236 GiB 这一服务器规格的甜点。它产生的[初始 part 数量适中，约 6500 个](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#shifting-gears)，剩余 27 个 CPU 核（32 个核被用于并行读取和摄入数据）可以在后台把它们快速合并到 3000 个以下。若只有 16 个及更少的 insert 线程，插入并行度太低；而用 59 个 insert 线程时，1000 万行的 block 又装不进内存。

500 万行 block 配 59 个 insert 线程是可以跑通的。但它会产生[约 1.3 万个初始 part](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#shifting-gears)，而且没有留下任何专属 CPU 核给高效的后台合并，结果就是资源争抢，达到 3k 活跃 part 的耗时很长。用 32 和 16 个 insert 线程时数据被处理得更慢，但由于有更多专属 CPU 核可用于后台合并，合并反而更快。500 万行 block 配 4 和 8 个 insert 线程，则无法提供足够的插入并行度。

2000 万行及以上的 insert block 会产生[很少的初始 part](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#shifting-gears)，但高昂的内存开销把插入限制在很少的线程数上，插入并行度不足。

**用我们找到的甜点配置，摄入速度提升了接近 3 倍。** 底层硬件完全相同，只是我们针对数据摄入更有效地利用了它：半油门（32 个 insert 线程）挂最高挡（1000 万行 block），同时没有产生过多的初始 part。

![调优前后的对照：默认的低挡位高线程配置把内存闲置、把 CPU 全给 insert，结果 6.5 万个 part 只能靠抢占式合并；甜点配置用 1000 万行 block 把 part 压到约 6500 个，并留出 27 个核专职后台合并。](/images/posts/clickhouse/blog-0854-supercharge-your-clickhouse-data-loads-part2/01-compare.svg)

## 一级方程式

我们很清楚，靠反复试跑来为数百亿行的插入找出完美配置并不现实。因此我们给你一条便捷公式，用来近似计算你那个大加载场景达到最高速度所需的设置：

```text
• max_insert_threads：取可用 CPU 核数的约一半作为 insert 线程数
  （给后台合并留出足够的专属核）

• peak_memory_usage_in_bytes：设定一个预期的峰值内存占用；
  要么取全部可用 RAM（如果是独占的摄入任务），
  要么取一半或更少（给其他并发任务留空间）

然后：
  min_insert_block_size_bytes = peak_memory_usage_in_bytes / (~3 * max_insert_threads)
```

用这条公式时，你可以把 `min_insert_block_size_rows` 设为 0（关闭按行阈值），同时把 `max_insert_threads` 设为选定的值，并把 `min_insert_block_size_bytes` 设为上面公式算出的结果。

> 💡 **译注**：公式里那个约 3 倍的除数，意义在于提醒你「一个 insert 线程占的内存远不止它攒的那个 block」。`min_insert_block_size_bytes` 只是 block 的字节下限，而在真正写出 part 的过程中，同一批数据会以「正在攒的 block + 待写出的 block + 压缩过程的缓冲」等形态在不同阶段同时驻留；如果同时还有后台 merge 在跑，它们也在吃同一份内存预算。所以按「block 大小 × 线程数 ≈ 峰值内存」来算会系统性低估，除以 3 是在给这些重叠部分留余量。系数具体取多少要按实测调整，但「先定内存、再反推 block 大小、最后用线程数去逼近核数的一半」这个顺序不能颠倒——先定 block 再塞线程，很容易在第一波并发攒块时就把内存打爆。

## 在 ClickHouse Cloud 上突破限速

![large_data_loads-p2-08.png](https://clickhouse.com/uploads/large_data_loads_p2_08_ac7345f2e0.png)

让摄入更快下一步的手段，是给发动机加更多马力：通过增加服务器，提高可用 CPU 核的数量。

配合 [SharedMergeTree 表引擎](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates)，ClickHouse Cloud [允许](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#automatic-cluster-scaling)你自由地（而且[很快](https://clickhouse.com/blog/clickhouse-cloud-boosts-performance-with-sharedmergetree-and-lightweight-updates#seamless-cluster-scaling)！）调整已有服务器的规格（CPU 和 RAM），或者增加额外的服务器。我们对自家的服务做了后者，用不同数量的 ClickHouse 服务器（每台 59 个 CPU 核、236 GB RAM）摄入数据集。下图是[结果](https://gist.github.com/tom-clickhouse/5517b902d3990f7299d747bedbd5fd77)：

![large_data_loads-p2-09.png](https://clickhouse.com/uploads/large_data_loads_p2_09_92bb211121.png)

每次摄入测试我们都使用[上一节](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#top-speed)找出的最优调优配置（32 个并行 insert 线程、1000 万行 block）。

可以看到，摄入吞吐随 CPU 核数与 ClickHouse 服务器数量完美线性扩展。这让我们可以把你那个大插入跑得要多快有多快。

### 想多快就能多快

ClickHouse Cloud 让你可以简单地通过增加 CPU 核或服务器，让摄入耗时线性下降。因此，你可以按需求把大规模摄入跑得足够快。下图展示了这一点：

![large_data_loads-p2-10.png](https://clickhouse.com/uploads/large_data_loads_p2_10_ad4238e5c3.png)

单台 ClickHouse Cloud 服务器（59 个 CPU 核、236 GB RAM）以[约 400 万行/秒](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#breaking-the-speed-limit-with-clickhouse-cloud)的吞吐摄入我们这个 650 亿行的数据集，耗时约 240 分钟。基于[上文](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2#breaking-the-speed-limit-with-clickhouse-cloud)证明线性扩展性的摄入测试，我们推算了增加服务器后吞吐与摄入耗时的改善幅度。

## 小结

在这个三篇系列的第二篇里，我们给出了指导，并演示了如何调优主要的插入性能因素，从而大幅加速数百亿行的大规模插入。在同一套硬件上，最高摄入速度比默认设置快了接近 3 倍。此外，我们利用 ClickHouse Cloud 无缝的集群扩容让摄入更快，并说明了如何通过扩节点让你那个大插入要多快有多快。

希望你能学到一些为大规模 ClickHouse 数据加载提速的新方法。

在本系列的下一篇、也是最后一篇里，我们将演示如何在一个较长的时间跨度内，增量且可靠地加载一个大型数据集。

敬请期待！

---

## 总结

- **两个旋钮、一个约束。** insert block 大小决定 part 数量（进而决定 I/O 与后台合并压力），insert 线程数决定处理速度，但两者都要吃内存；内存上限就是它们不能同时拉满的原因。
- **甜点由硬件形态决定，不由偏好决定。** 59 核 / 236 GiB 上最优点是 32 线程 + 1000 万行 block：约 6500 个初始 part，留 27 个核做后台合并，总耗时约为默认的 1/3。
- **默认配置面向通用场景，不面向极限。** Cloud 默认 4 线程、100 万行 block，峰值内存只用掉 7 GiB/236 GiB，把大量马力闲置了；如果服务是独占的，就该按上面的公式重新算。
- **给后台合并留核不是可选项。** 59 线程 + 500 万行 block 能跑通，却因为没给 merge 留核而产生资源争抢，达到 3000 part 的耗时反而更长。
- **单机到顶之后靠横向扩展。** 在 ClickHouse Cloud 上增加服务器（SharedMergeTree + 轻量 `MOVE`/扩缩容）能线性提升摄入吞吐，实测从 3 台到 6 台吞吐翻倍。
- 一句话：先把 block 大小按「内存 /（3 × 线程数）」定下来，再把线程数定在核数的约一半，剩下的交给加节点。
