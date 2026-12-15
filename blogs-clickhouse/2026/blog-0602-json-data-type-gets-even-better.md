# 让复杂 JSON 快 58 倍、内存省 3,300 倍：ClickHouse JSON 类型再进化

> 原文标题：Making complex JSON 58x faster, use 3,300x less memory, in ClickHouse
> 原文链接：https://clickhouse.com/blog/json-data-type-gets-even-better
> 发布日期：2026-03-24

---

## 核心要点

- ClickHouse **v25.8** 为 JSON 类型的 *shared data* 引入两种新序列化格式：`map_with_buckets`（分桶）与 `advanced`（进阶），后者把「读单个 JSON key」的耗时从 **3.63 秒降到 0.063 秒（约 58×）**、内存从 **12.53 GiB 降到 3.89 MiB（约 3,300×）**。
- 问题的根源在于 v24.8 的设计：只有前 **1024** 条路径（dynamic paths）有独立子列，其余 K−N 条路径全部塞进一个 `Map(String, String)` 的 *shared data*，查其中任一路径都要把**整列**读出来再在内存里过滤。
- **advanced** 格式给每个 bucket 配 3 个文件（`.structure` / `.data` / `.paths_marks`），按 granule 记录「这一粒里有哪些路径、各自数据在哪」，因此不含目标路径的 granule 可以被整块跳过。
- 嵌套路径再追加 3 个文件（`.substreams` / `.substreams_marks` / `.substreams_metadata`），把一条路径的数组/对象拆成 substream，只读重建目标子列所需的那几段。
- 代价是「整列读」和 merge 变慢，v25.8 用 `.copy.offsets` / `.copy.indexes` / `.copy.values` 额外存一份原始布局，**存储近似翻倍**，换来整文档读取与 merge 不回退。
- 在 20 万行、每行 JSON 含 1 万条唯一路径的宽 part 基准里，advanced 的单 key 读取（0.063 s / 3.89 MiB）已接近「所有路径都是动态子列」的极限（0.027 s / 18.64 MiB），而后者在整文档读取测试中直接 OOM。

## 导读

JSON 的难点从来不是存下来，而是**路径数一多，读取就退化成全列扫描**。ClickHouse 的 JSON 类型在 v24.8 靠「前 1024 条路径做子列」拿到了不错的性能，但真实日志和事件流动辄上万条唯一路径，超出的部分都掉进了 `Map(String, String)` 这个共享结构。这篇文章讲的是 v25.8 怎么把这份 shared data 重新组织成可裁剪的布局，以及为了不让「整列读」和 merge 退步，官方为什么心甘情愿让存储翻倍。读完你能判断自己的 JSON 工作负载该不该打开新序列化，以及 58×／3,300× 这两个数字是在什么前提下测出来的。

---

## v24.8 里的 JSON 类型是怎么工作的

先快速回顾一下 [v24.8 设计的 JSON 数据在 MergeTree part 里如何存储](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)。

下图中的 JSON 数据有 K 条唯一路径，值都是字符串。前 **N 条路径**作为子列存放在 *dynamic paths* 中。剩余的全部 **K − N 条路径**存放在 *shared data* 结构里，表现为一个同时装着路径和值的 `Map(String, String)` 列。

![json_type_update_image1.png](https://clickhouse.com/uploads/json_type_update_image1_min_e5ac49a759.png)

例如查询路径 `key1` 的数据时，ClickHouse 先查元数据，判断 `key1` 属于 *dynamic paths* 还是 *shared data*。在这个例子里 `key1` 在 *dynamic paths* 中，值存放在专用数据文件里，可以直接、高效地读取。

![json_type_update_image2.png](https://clickhouse.com/uploads/json_type_update_image2_min_5b0c0617cb.png)

而如果查的是 `key_n+1`，元数据表明它**不属于** *dynamic paths*，而是落在 *shared data* 中。要取出它的值，ClickHouse 必须先读完**整个** `Map(String, String)` 列，再在内存里过滤。这要低效得多。

![json_type_update_image3.png](https://clickhouse.com/uploads/json_type_update_image3_min_820f9daa60.png)

默认情况下，dynamic paths 的上限是 **1024** 条。把上限调高去容纳更多路径通常不是好主意，尤其是在使用 S3 这类远程存储时——每个 part 里创建成千上万个文件，会抬高 merge 期间的内存占用，也让读取路径更复杂。

结果是：带有数千乃至数万条唯一 JSON 路径的工作负载，性能会很差。

这正是我们要解决的问题。

> 💡 **译注**：JSON 类型走的是「列式化」路线，前提是路径集合必须**有限且稳定**，才能给每条路径建独立子列。一旦唯一路径数不设上限，子列数量、part 内的文件数、merge 时需要同时打开的文件句柄都会失控，所以才有 1024 这个上限。换句话说，这份 shared data 本质上是一个「兜底的 JSON 桶」，它的存在是为了让写入永不失败，代价则全部压在了读取侧——这就是为什么优化必须从 shared data 的**存储布局**下手，而不是简单地把上限调大。

## v25.8 为 shared data 引入的新序列化

**ClickHouse v25.8** 为 *shared data* 引入了[两种新的序列化格式](https://github.com/ClickHouse/ClickHouse/pull/83777)，显著提升了读取特定路径的效率。

### 1. 分桶式 shared data

第一种新序列化把 *shared data* 拆成 **N 个 bucket**。每个 bucket 各有一个 `Map(String, String)` 列，路径到 bucket 的分配是确定性的。

![json_type_update_image4.png](https://clickhouse.com/uploads/json_type_update_image4_min_7b81db8ed5.png)

查询 `key_m1` 这样的路径时，ClickHouse 能立刻算出它落在哪个 bucket，于是只读那个 bucket，其余的全部跳过。

![json_type_update_image5.png](https://clickhouse.com/uploads/json_type_update_image5_min_ce58cd599c.png)

相比读完整份 *shared data*，这**减少了扫描量、提升了性能**。不过 bucket 数量加得太多同样会造出过多文件，文件系统开销又会回来。

### 2. 进阶式 shared data

第二种、也是更强的一种方案是 **advanced 序列化格式**。

在这里，每个 bucket 包含 3 个文件：

* **`.structure`** —— 每个 granule 的元数据：行数、该 granule 内的路径列表，以及 `.paths_marks` 文件中的偏移。
* **`.data`** —— 实际的路径数据，按 granule 以列式格式存放。
* **`.paths_marks`** —— 指向每条路径数据在 `.data` 文件中起始位置的偏移。

![json_type_update_image6.png](https://clickhouse.com/uploads/json_type_update_image6_min_aba69b1ac7.png)

查询 `key_m1` 时，ClickHouse 先查 `.structure` 文件，看这个 granule 里有没有 `key_m1`。没有就整块跳过；有的话，再到 `.paths_marks` 里查偏移，直接跳到 `.data` 中 `key_m1` 的数据处读出来。

![json_type_update_image7.png](https://clickhouse.com/uploads/json_type_update_image7_min_9ec2b127d6.png)

这**避免了把无关路径的数据读进内存，大幅提升查询性能**。

{{< figure src="/images/posts/clickhouse/blog-0602-json-data-type-gets-even-better/01-flow.svg" caption="advanced 格式的读取链路：先用 .structure 判断该 granule 是否含目标路径，命中才去 .paths_marks 取偏移，最后只从 .data 里读这一段——两层裁剪把「读整列丢内存过滤」变成「按粒定位、按偏移取数」。" >}}

### 支持嵌套路径

很多 JSON 文档含有嵌套结构，比如对象数组。用上面的办法从这类结构里取嵌套路径，仍然要把整个数组读完，对大的 payload 很不划算。

为此，**进阶格式又扩出了一批处理子列的文件**。

这时每个 bucket 有 6 个文件：

* **`.structure`** —— 每个 granule 的元数据：行数、该 granule 内的路径列表，以及在 `.paths_marks`、`.substreams_metadata` 两个文件中的偏移。
* **`.data`** —— 实际的路径数据，按 granule 列式存放，但被拆成了 substream。一条路径可以有多个 substream。这样的结构让 ClickHouse 只读重建目标子列所需的 substream，而不必扫完整条路径的值。
* **`.paths_marks`** —— 指向每条路径数据在 `.data` 文件中起始位置的偏移。
* **`.substreams_marks`** —— 指向每条路径的 substream 在 `.data` 文件中起始位置的偏移。
* **`.substreams`** —— 一个 granule 内每条路径实际存在哪些 substream。不同 granule 可能不同（例如某些数组里的对象带有不同的嵌套字段）。
* **`.substreams_metadata`** —— 为每条路径保存它在 `.substreams` 与 `.substreams_marks` 文件中的偏移，从而把一条路径和它的各个子列及其数据位置关联起来。

![json_type_update_image8.png](https://clickhouse.com/uploads/json_type_update_image8_min_bad57854bf.png)

查询路径 `key_m1` 的子列时，ClickHouse 先从 `.structure` 文件读数据，检查这个 granule 里有没有目标路径 `key_m1`。没有就整块跳过。有的话，ClickHouse 用 `.structure` 中记录的偏移去读 `.substreams_metadata` 里对应的条目，拿到 `key_m1` 的两个偏移。

用第一个偏移，ClickHouse 读出该路径在这个 granule 内的 substream 列表。如果这个列表里不含重建目标子列所需的 substream，这个 granule 就被跳过。如果所需的 substream 都在，ClickHouse 用第二个偏移从 `.substreams_marks` 读出它们的位置，然后只从 `.data` 文件里读这些 substream 的数据。

重建出目标子列后，ClickHouse 继续处理下一个 granule。

![json_type_update_image9.png](https://clickhouse.com/uploads/json_type_update_image9_min_11de95296c.png)

这既避免了把无关路径的数据读进内存，也避免了把目标路径内无关 substream 的数据读进内存。它**显著提升了嵌套子列读取的性能**。

> 💡 **译注**：为什么非要拆 substream？因为 ClickHouse 的列是「一条路径一列」，而一条路径的值在不同文档里可能是 `[{a:1}]`、也可能是 `[{a:1,b:2}]`。若把整条路径当一个原子块存，读 `key_m1.a` 时仍要把每个元素里无关的 `b` 一起解出来；拆成 substream 后，「这条 granule 里到底有没有 `a`」变成一个可以先行判断的元数据问题，判断不成立就整粒跳过——这才是嵌套场景能省下 I/O 的真正原因。

## 在效率与兼容性之间取平衡

**advanced 格式在选择性读取上非常出色**，但它并非免费：**整列读取或执行 merge 会变慢**，因为 shared data 的内存表示（`Map(String, String)`）与它的存储布局差别很大，导致整列读时要做昂贵的转换。

为此，ClickHouse v25.8 做了一个取舍：**在进阶格式之外，再按原始格式存一份数据副本**。这实际上让存储需求翻倍，但你能拿到新格式的全部好处，又不必承担上面提到的代价。

在下图里，这份副本存放在另外三个文件中：

* **`.copy.offsets`** —— 原始 `Map(String, String)` 列的偏移。
* **`.copy.indexes`** —— 指向「跨 bucket 合并后的路径列表」的索引（避免把路径再存一遍）。
* **`.copy.values`** —— 原始 `Map(String, String)` 列的值。

![json_type_update_image10.png](https://clickhouse.com/uploads/json_type_update_image10_min_67dddd93b4.png)

这让**整列读取 JSON 与执行 merge 的速度和以前一样快**，同时**保留了进阶格式在选择性读取上的优势**。

## 性能

[我们用含 **10、100、1000、10000 条唯一路径**的 JSON 数据对新序列化格式做了基准测试](https://github.com/ClickHouse/ClickHouse/pull/83777#issuecomment-3073272839)。

新的进阶式 shared data 序列化，在查询速度和内存占用上都**接近「把所有路径都存成动态子列」的水平**，**同时能扩展到数万条唯一路径**。

下面摘出 1 万条路径测试中的部分结果，用来展示 v25.8 新序列化格式带来的改善。

### 性能测试 1（选择性读取）

这个测试比较的是：在 20 万行、每行一个含 1 万条路径的 JSON 文档、使用宽 part 的表里，读取单个 JSON key。

相比最初的 JSON 序列化，使用 **advanced 序列化**格式在时间（约 58×）和内存（约 3,300×）上都有巨大改善。

| Data type | Time (seconds) | Memory usage (MiB) |
| :---- | ----- | ----- |
| JSON no shared data                 | 0.027    | 18.64 MiB    |
| JSON shared data "advanced"         | 0.063    | 3.89 MiB     |
| JSON shared data "map_with_buckets" | 0.087    | 403.55 MiB   |
| String                              | 3.216    | 582.70 MiB   |
| Map                                 | 3.594    | 538.37 MiB   |
| JSON shared data "map"              | 3.63     | 12.53 GiB    |

### 性能测试 2（读取整个 JSON 对象）

这个测试比较的是：在 20 万行、每行一个含 1 万条路径的 JSON 文档、使用宽 part 的表里，读取完整的 JSON 文档。

使用 **advanced 序列化**的表现实际上与最初的 JSON 序列化相当。这说明进阶序列化为选择性读取带来了巨大收益，却没有在读取整个文档时牺牲性能。

| table_type | time_sec | memory_usage |
| :---- | ----- | ----- |
| String                              | 2.734    | 581.15 MiB   |
| Map                                 | 3.869    | 550.14 MiB   |
| JSON shared data "map"              | 4.182    | 618.78 MiB   |
| JSON shared data "advanced"         | 4.774    | 683.27 MiB   |
| JSON shared data "map_with_buckets" | 15.271   | 1.45 GiB     |
| JSON no shared data                 | -        | OOM          |

> 💡 **译注**：两张表要连起来读才有意义。测试 1 里 `JSON no shared data` 最快（0.027 s），代价是它把 1 万条路径全做成子列——测试 2 里它连整文档都读不出来，直接 OOM，说明子列数量本身是有物理上限的。advanced 的价值就在于：用「存储翻倍」这个小代价，换到了接近全子列的读性能，同时还能安全地扩展到数万条路径。而 `map_with_buckets` 的表现说明分桶只解决了「少扫一点」，没解决「扫进去的还是要解码」，所以它的内存仍在数百 MiB 量级。

## 结论

新的 *shared data* 序列化把 ClickHouse 的 JSON 支持推上了一个新台阶。现在你可以高效地查询带有数万条唯一路径的 JSON 文档，同时保持选择性读取上的出色性能。

这一增强让 ClickHouse 在规模化处理半结构化 JSON 数据的工作负载上，成为更强的选择。

---

## 总结

- **瓶颈定位**：v24.8 的 JSON 类型把 1024 条之后的所有路径压进一个 `Map(String, String)`，查任一冷门路径都要读整列——路径越离散，性能越差，这是结构性问题，不是参数问题。
- **两种新格式，选一个**：`map_with_buckets` 改动小、只按 bucket 裁剪扫描，适合路径数中等且不想付双份存储的场景；`advanced` 增加 granule 级与 substream 级裁剪，才是选择性读取的主力。
- **58×／3,300× 的成立条件**：10,000 条唯一路径、20 万行宽 part、只读单个 key。如果你的查询本来就扫全文档，advanced 只与旧格式打平（4.774 s vs 4.182 s），收益为零。
- **存储换性能是显式选择**：`.copy.*` 三个文件让 shared data 近似存两份。路径多、读多写少、存储便宜（对象存储）时划算；存储紧张的信息流写入场景要重新算账。
- **别去调大 1024**：无论换哪种格式，把 dynamic paths 上限堆到上万都会在 merge 与远程存储上付出代价，新格式才是正确的解法。
- 一句话：ClickHouse 不再要求你为了「路径可枚举」而清洗 JSON，shared data 现在也能被按需裁剪地读。
