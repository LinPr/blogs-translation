# ClickHouse 23.8 版本发布

> 原文标题：ClickHouse Release 23.8
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-08
> 发布日期：2023-09-15
> 原文作者：ClickHouse

---

## 核心要点

- 23.8 包含 **29 个新功能、19 项性能优化、63 个 bug 修复**，主线是「文件」：读得更快、从 S3 流式消费、直接从压缩包导入。
- 利用 Parquet 元数据跳过 row group 与快速计数：PyPI 数据集（9 亿行、1657 个文件、134.94 GB）上 `count()` 从 26.5 秒降到 11.4 秒。
- 利用 timestamp 列的 min/max 元数据做过滤后，同一份数据的按键计数从 83.6 秒降到 35.0 秒，处理字节量从 134.94 GB 降到 51.17 GB。
- `_file` 虚拟列下推到文件级过滤：`uniq(_file)` 查询从 4.57 秒降到 0.63 秒，**7 倍提升**，且读取量为 0 字节；该优化适用于所有文件格式。
- 新增 **`S3Queue` 表引擎**，把「定时跑 `INSERT SELECT` 从 S3 增量导入」变成引擎内置能力，配合物化视图即可完成，无需额外代码。
- 新增 zip、tar、7zip **压缩包直读**，用 `file('a.zip :: *.csv')` 语法在包内多文件上查询；目前仅 `file` 函数支持。

## 导读

这是 ClickHouse 23.8 的发布说明，三个精选特性都挂在「文件」这个主题上。第一部分讲读取性能：作者用一份 9 亿行、135 GB 的 PyPI Parquet 数据集，分别演示了「只靠元数据计数」「靠 min/max 元数据跳过 row group」「靠 `_file` 虚拟列避免读文件」三种优化，每一种都给出前后对比。第二部分讲 `S3Queue` 表引擎——过去要把 S3 上的新文件持续灌进 MergeTree，得自己写 cron 或搭 Kafka 管道，现在引擎自己轮询 bucket、把状态记在 ClickHouse Keeper 里。第三部分讲压缩包直读，一个 `::` 语法就能在 zip 内的多个 CSV 上做查询。读完你能判断哪些优化对自己现有的 S3/文件查询链路是零成本的增益。

---

## 发布摘要

29 个新功能。

19 项性能优化。

63 个 bug 修复。

下面只是精选特性中的一小部分……但这次发布还涵盖向量算术、元组拼接、`cluster`/`clusterAllReplicas` 的默认参数、从元数据计数（Parquet 上快 5 倍）、文件内的数据跳过（对 Parquet 再次产生巨大影响）、从 S3 流式消费，以及更多更多。

## 新贡献者

特别欢迎所有在 23.6 中首次贡献代码的人！ClickHouse 的流行很大程度上归功于社区的努力。看着社区成长，总是让人心存敬畏。

如果你在这里看到了自己的名字，请联系我们……当然，我们也会在 Twitter 等地方找到你。

*Al Korgun, Zamazan4ik (Alexander Zaitsev), Andy Fiddaman, Artur Malchanau, Ash Vardanian, Austin Kothig, Bhavna Jindal, Bin Xie, Dani Pozo, Daniel Pozo Escalona, Daniël van Eeden, Davit Vardanyan, Filipp Ozinov, Hendrik M, Jai Jhala, Jianfei Hu, Jiang Yuqing, Jiyoung Yoo, Joe Lynch, Kenji Noguchi, Krisztián Szűcs, Lucas Fernando Cardoso Nunes, Maximilian Roos, Nikita Keba, Pengyuan Bian, Ruslan Mardugalliamov, Selfuppen, Serge Klochkov, Sergey Katkovskiy, Tanay Tummalapalli, VanDarkholme7, Yury Bogomolov, cfanbo, copperybean, daviddhc20120601, ekrasikov, gyfis, hendrik-m, irenjj, jiyoungyoooo, jsc0218, justindeguzman, kothiga, nikitakeba, selfuppen, xbthink, xiebin, Илья Коргун, 王智博*

<iframe width="768" height="432" src="https://www.youtube.com/embed/d1_pyoWcydk?si=8fbMnFTPUOFk80Qp" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## 文件，文件，还是文件

### 更快地读文件（Michael Kolupaev / Pavel Kruglov）

我们在最近几个版本中多次强调过对 Parquet 性能的改进 [[1][2]](https://clickhouse.com/blog/clickhouse-release-23-05#parquet-reading-even-faster-michael-kolupaev)。性能优化是一条没有尽头的路，但 23.8 的改动意义特殊：它们把我们带到了一个对 Parquet 当前读取性能比较满意的位置。更好的是，其中一些改进也适用于其他文件类型，例如 JSON 和 CSV。

概括来说，ClickHouse 现在可以：

* **利用 Parquet 文件中的元数据跳过 row group**，这些元数据记录了列的数值范围。这个期盼已久的特性带来了戏剧性的加速，下面会演示。
* **利用元数据做快速计数**，覆盖包括 Parquet 在内的多数文件格式，方法是避免不必要的读取。
* **在 filter 子句中利用文件名元数据来避免读取文件**。当用在 S3 这类对象存储上的大文件列表时，这可以避免大量 I/O，把查询从秒级降到毫秒级。这项改进适用于所有文件类型。

为了说明这些新增能力的收益，我们使用 PyPI（Python Package Index）的数据集。这份数据集的每一行代表某个 Python 包通过 pip 之类工具的一次下载。我们提供了包含所有包单日下载记录的 Parquet 文件——1657 个文件、约 125.69 GiB，共 9 亿行。

*以下所有测试都在 GCE `e2-highmem-8` 实例上执行，64 GiB 内存、16 核，与 GCS bucket 同在 us-central-1。*

在 23.8 之前，对这些文件做一次计数可能很昂贵：每份文件里任意一列都会被完整下载、读取，再求总和。在本地 Macbook 上运行的结果是：

```sql
--23.7
SELECT count()
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/2023-07-31/*.parquet')

┌───count()─┐
│ 900786589 │
└───────────┘

1 row in set. Elapsed: 26.488 sec. Processed 900.79 million rows, 134.94 GB (34.01 million rows/s., 5.09 GB/s.)

--23.8

SELECT count()
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/2023-07-31/*.parquet')

1 row in set. Elapsed: 11.431 sec. Processed 900.79 million rows, 56.22 KB (78.80 million rows/s., 4.92 KB/s.)
Peak memory usage: 44.43 MiB.
```

**不错，性能提升了一倍以上！** 这项优化对其他文件类型同样有效，所以收益不应该只限于你的 Parquet 文件。

这些文件里有一个 timestamp 列，记录每次下载发生的时间。使用 `ParquetMetadata` 格式，可以看到这一列带有描述最小值与最大值的元数据。

```sql
SELECT tupleElement(row_groups[1], 'columns')[1] AS timestamp
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/2023-07-31/000000000000.parquet', ParquetMetadata)
FORMAT PrettyJSONEachRow
```
```json
{
	"timestamp": {
    	"name": "timestamp",
    	"path": "timestamp",
    	"total_compressed_size": "681",
    	"total_uncompressed_size": "681",
    	"have_statistics": 1,
    	"statistics": {
        	"num_values": "406198",
        	"null_count": "0",
        	"distinct_count": null,
        	"min": "1690761600000000",
        	"max": "1690761650000000"
    	}
	}
}
```

从 23.8 起，我们可以在查询时利用这份元数据来加速。假设我们想统计选定那一天里某 30 分钟区间内的下载次数。

```sql
--23.7
SELECT
	project,
	count() AS c
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/2023-07-31/*.parquet')
WHERE (timestamp >= '2023-07-31 15:30:00') AND (timestamp <= '2023-08-31 16:00:00')
GROUP BY project
ORDER BY c DESC
LIMIT 5

┌─project────────────┬───────c─┐
│ boto3          	│ 9378319 │
│ urllib3        	│ 5343716 │
│ requests       	│ 4749436 │
│ botocore       	│ 4618614 │
│ setuptools     	│ 4128870 │
└────────────────────┴─────────┘

5 rows in set. Elapsed: 83.644 sec. Processed 900.79 million rows, 134.94 GB (10.77 million rows/s., 1.61 GB/s.)

--23.8

SELECT
	project,
	count() AS c
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/2023-07-31/*.parquet')
WHERE (timestamp >= '2023-07-31 15:30:00') AND (timestamp <= '2023-08-31 16:00:00')
GROUP BY project
ORDER BY c DESC
LIMIT 5

5 rows in set. Elapsed: 34.993 sec. Processed 338.86 million rows, 51.17 GB (9.68 million rows/s., 1.46 GB/s.)
Peak memory usage: 95.61 MiB.
```

**又是一倍的性能提升！**

> 💡 **译注**：这三种优化的共同点是「把决策提前到读数据之前」。Parquet 的 row group 在文件尾部带一份 footer，里面记了每列每组的 min/max；既然 `timestamp` 的元数据已经告诉你这个组里所有值都落在区间外，就没有必要把这个组的数据块下载回来再过滤。同理，`count()` 本身不需要任何列的内容，只要能确定行数即可，于是 9 亿行的计数只读了 56 KB。真正省下的不是 CPU 而是 I/O——在对象存储上，字节数就是时间和钱。这也是为什么文章要特意强调「读取量从 134.94 GB 降到 51.17 GB」而不只是耗时。

这一具体改进还[立即影响了我们的 ClickBench 成绩](https://benchmark.clickhouse.com/)。

![clickbench_parquet.png](https://clickhouse.com/uploads/clickbench_parquet_084bf425c9.png)

最后，ClickHouse 长期以来支持在文件路径中使用 glob 模式。这对于定位文件的子集非常合适，但它把用户限制在 glob 的表达能力之内。为此 ClickHouse 暴露了一个 `_file` 虚拟列，这个隐藏的元数据列包含一行数据来自的文件名，并且对用户可见。它可以用在 SQL 查询的任何位置，例如统计不同文件名的数量，或把读取限制在某个子集。不过在 23.7 及更早版本中，如果这个列出现在查询的 SELECT 部分，就必须把整个文件读进来。如果用户只是想确定一个子集，这就意味着要读取所有文件。

这里的性能提升潜力可能非常巨大，具体取决于子集大小相对于文件总数的比例。看下面的例子：我们计算 10% 抽样下的唯一文件数。

```sql
--23.7

SELECT uniq(_file)
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/2023-07-31/*.parquet')
WHERE (toUInt32(splitByChar('.', _file)[1]) % 10) = 0

┌─uniq(_file)─┐
│     	166 │
└─────────────┘

1 row in set. Elapsed: 4.572 sec. Processed 89.46 million rows, 13.41 GB (19.57 million rows/s., 2.93 GB/s.)

--23.8
SELECT uniq(_file)
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/2023-07-31/*.parquet')
WHERE (toUInt32(splitByChar('.', _file)[1]) % 10) = 0

┌─uniq(_file)─┐
│     	166 │
└─────────────┘

1 row in set. Elapsed: 0.632 sec. Processed 89.46 million rows, 0.00 B (141.65 million rows/s., 0.00 B/s.)
Peak memory usage: 1.71 MiB.
```

**速度提升 7 倍！** 记住这项具体优化适用于所有文件类型，不只是 Parquet。

*如果需要完整路径，ClickHouse 还暴露了一个 `_path` 虚拟列。*

### 从 S3 流式消费（Sergei Katkovskiy、Kseniia Sumarokova）

从 S3 读取数据是 ClickHouse 的一项重要能力，既用于即席数据分析，也是把数据迁移进 MergeTree 表最流行的方式。历史上，后者的编排工作要靠用户自己完成。初始数据加载可以用带 `s3` 函数的 `INSERT INTO SELECT`，但后续的增量加载通常得靠用户自建额外流程——可以是基于 Kafka 之类技术的数据管道，也可以更简单，直接定时跑一个 `INSERT SELECT`，比如用 cron job。后者出人意料地常见，而且要做到健壮，其实有微妙的难度。

在 23.8 中，我们通过 [`S3Queue`](https://clickhouse.com/docs/en/engines/table-engines/integrations/s3queue) 表引擎开始大幅简化从 S3 的增量加载。这个新表引擎允许从 S3 流式消费数据：文件被添加到 bucket 后，ClickHouse 会自动处理这些文件并插入到指定的表中。有了这个能力，用户无需额外代码就能搭出简单的增量管道。

看一个简单的例子。下面有一个 GCS bucket，里面是 PyPI 数据集的 Parquet 文件，每小时对应一个文件。

```sql
CREATE TABLE pypi_queue
ENGINE = S3Queue('https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/2023/*.parquet')
SETTINGS mode = 'unordered'

CREATE TABLE pypi
ENGINE = MergeTree
ORDER BY (project, timestamp)
SETTINGS allow_nullable_key = 1 EMPTY AS
SELECT *
FROM pypi_queue

CREATE MATERIALIZED VIEW pypi_mv TO pypi AS
SELECT *
FROM pypi_queue

SELECT count()
FROM pypi

┌──count()─┐
│ 39082124 │
└──────────┘

1 row in set. Elapsed: 0.003 sec.
```

熟悉 Kafka 表引擎的用户会认出上面这些构造。我们在这里用物化视图订阅 `S3Queue`，并把转换后的结果插入目标表 `pypi`。

如果我们往 bucket 里加一个新文件，表就会被更新：

![S3Queue.gif](https://clickhouse.com/uploads/S3_Queue_a8247ffd24.gif)

*下面我们用的是 GCS bucket，它是兼容 S3 的服务。该特性在所有兼容 S3 的服务上都可用。*

上面的 `S3Queue` 引擎通过周期性轮询 bucket 并跟踪其中存在的文件来工作，状态保存在 ClickHouse Keeper 节点上。默认情况下，每次轮询拿到的文件列表会与已存储的列表比较，从而识别新文件。下图展示了新文件如何被处理（并写入 Keeper）、如何插入队列表。它本身不存储数据，物化视图可以订阅它、转换行之后插入到用于查询的表中。

![s3_queue_image.png](https://clickhouse.com/uploads/s3_queue_image_21adbde24e.png)

{{< figure src="/images/posts/clickhouse/blog-0315-clickhouse-release-23-08/01-flow.svg" caption="S3Queue 的增量加载链路：引擎周期轮询 bucket，把已见文件名记入 ClickHouse Keeper，新文件读取后经物化视图转换写入目标 MergeTree 表。" >}}

上面描述的是默认 `unordered` 行为的简化版，它可以被调优。例如，用户可以配置引擎在文件导入后删除文件。这样做的好处是可以把状态从 ClickHouse Keeper 中移除，有助于确保被跟踪的状态不会无界增长。为了防止状态无界存储，该引擎默认也只跟踪有限数量的文件，并施加 TTL。文件的 TTL 过期，或者文件数量超过当前上限之后，文件会被重新导入。用户可以调整这些限制，但更推荐的做法是使用删除特性，或者用 S3 自带的功能手动让 bucket 中的文件过期。

另一种选择是把引擎配置成 `ordered` 模式，利用文件命名。在这种模式下，Keeper 里只保存成功消费的文件中最大的名字；每次轮询只导入名字更大的文件。这要求你的文件名里包含一种顺序，但可以避开上面提到的许多复杂性。

我们期待在未来几个月继续改进这个特性，也希望我们至少把你的架构简化了一点点。

### 直接从压缩包导入（Nikita Keba、Antonio Andelic、Pavel Kruglov）

作为最后一个精选特性，我们继续停留在文件的主题上，很高兴宣布对压缩包的支持。ClickHouse 此前已经支持 `zstd`、`lz4`、`snappy`、`gz`、`xz`、`bz2` 等压缩格式的文件。到 23.8 之前，这些压缩文件只能包含单个文件。在 23.8 中，我们增加了对 zip、tar 和 7zip 的支持——它们都可能在内部包含多个文件。

为演示方便，我们[提供了一份 1.5 GB 的 zip 归档](https://storage.googleapis.com/clickhouse_public_datasets/pypi/file_downloads/csv/2023-08-01.zip)，其中包含 24 个 CSV 文件（解压后 45 GB），代表 PyPI 一天的 9 亿行数据。每个文件包含 PyPI 数据集的部分列：project、version 和 timestamp，各自代表一小时的数据。下面的查询用虚拟列 `_file` 统计 zip 中每个文件的行数。注意我们用 `:: *` 语法查询归档内的所有文件。

*目前归档只通过 `file` 函数支持。因此下面用 clickhouse-local 执行。对 S3 等函数的支持，敬请关注！*

```sql
SELECT count(), _file
FROM file('2023-08-01.zip :: *.csv')
GROUP BY _file

┌──count()─┬─_file────────────────┐
│ 47251829 │ file_download_15.csv │
│ 43946206 │ file_download_17.csv │
│ 39082124 │ file_download_0.csv  │
│ 38928391 │ file_download_21.csv │
│ 34467371 │ file_download_1.csv  │
│ 44163805 │ file_download_12.csv │
│ 43229010 │ file_download_18.csv │
│ 41974421 │ file_download_10.csv │
│ 33003822 │ file_download_4.csv  │
│ 33331289 │ file_download_23.csv │
│ 34430684 │ file_download_5.csv  │
│ 40843622 │ file_download_11.csv │
│ 41122874 │ file_download_19.csv │
│ 37279028 │ file_download_6.csv  │
│ 36118825 │ file_download_22.csv │
│ 40800076 │ file_download_7.csv  │
│ 31962590 │ file_download_2.csv  │
│ 42055283 │ file_download_20.csv │
│ 30887864 │ file_download_3.csv  │
│ 45910953 │ file_download_13.csv │
│ 43467095 │ file_download_9.csv  │
│ 46705311 │ file_download_16.csv │
│ 42704388 │ file_download_8.csv  │
│ 48248862 │ file_download_14.csv │
└──────────┴──────────────────────┘

24 rows in set. Elapsed: 97.703 sec. Processed 961.10 million rows, 48.57 GB (9.84 million rows/s., 497.11 MB/s.)
Peak memory usage: 4.04 MiB.
```

我们也可以用同样的 `::` 记法定位到某个具体文件。

```sql
SELECT toStartOfMinute(timestamp) AS minute, count() AS c
FROM file('2023-08-01.zip :: file_download_9.csv')
WHERE project = 'requests'
GROUP BY project, minute
ORDER BY minute ASC

┌──────────────minute─┬─────c─┐
│ 2023-08-01 09:00:00 │ 10944 │
│ 2023-08-01 09:01:00 │ 11076 │
│ 2023-08-01 09:02:00 │ 13705 │
│ 2023-08-01 09:03:00 │ 12460 │
│ 2023-08-01 09:04:00 │ 11379 │
│ 2023-08-01 09:05:00 │ 13363 │
│ 2023-08-01 09:06:00 │ 11438 │
…
│ 2023-08-01 09:54:00 │  7972 │
│ 2023-08-01 09:55:00 │  8641 │
│ 2023-08-01 09:56:00 │  9696 │
│ 2023-08-01 09:57:00 │  8710 │
│ 2023-08-01 09:58:00 │  7495 │
│ 2023-08-01 09:59:00 │  7692 │
└─────────────────────┴───────┘

60 rows in set. Elapsed: 7.374 sec. Processed 42.97 million rows, 2.20 GB (5.83 million rows/s., 298.59 MB/s.)
Peak memory usage: 66.99 MiB.
```

---

## 总结

- **23.8 的核心是「少读字节」**：跳过 row group、只读元数据计数、用 `_file` 避免读文件，三种优化的收益分别是一倍、一倍和 7 倍，共同点都是在 I/O 发生之前就做出裁剪决策。
- **这些优化不是 Parquet 专属**：文章反复强调计数与 `_file` 过滤适用于所有文件格式，CSV、JSON 同样受益；而 min/max 元数据的收益取决于文件是否真的写了 statistics。
- **`S3Queue` 让增量导入变成引擎职责**：过去要自己写 cron 或搭 Kafka 管道，现在引擎自己轮询并把状态记在 Keeper 里，配一条物化视图就完成写入链路。
- **`unordered` 模式要关心状态膨胀**：默认只跟踪有限文件数并带 TTL，超过后文件会被重新导入，所以要么开启「导入后删除文件」，要么用 S3 生命周期策略处理过期文件，否则可能重复导入。
- **`ordered` 模式更简单但要求文件名有序**：它只记住已消费的最大文件名，代价是文件名必须自带顺序语义。
- **压缩包直读目前只在 `file` 函数上可用**：`file('a.zip :: *.csv')` 这类语法可用于本地包内查询，S3 等函数尚未支持。

一句话概括：23.8 的改进几乎都在回答同一个问题——「这个字节到底有必要读吗」。
