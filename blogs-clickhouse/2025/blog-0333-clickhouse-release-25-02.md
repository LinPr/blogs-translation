# ClickHouse 25.2 版本发布

> 原文标题：ClickHouse Release 25.2
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-02
> 发布日期：2025-03-04
> 原文作者：ClickHouse

---

## 核心要点

- 25.2 共包含 **12 项新功能、15 项性能优化、72 个 bug 修复**。
- 并行 hash join 的 **build 阶段**去掉了「每插一块就锁全部哈希表统计行数/字节数」的检查，改由 ③ 先判断是否设了上限：合成 join 查询从 12.275 s 降到 **6.345 s**，`htop` 里 32 核从「都在忙但都没跑满」变成全部跑满。
- Parquet 写出时支持 **Bloom filter**（`output_format_parquet_write_bloom_filter`，默认开）：文件体积 +10%（9.1G → 10G），单用户计数查询从 0.184 s 降到 0.123 s，快 30–40%。
- 支持**传递性条件推导**：`WHERE LocalEventTime > '2013-07-09' AND EventDate > LocalEventTime` 自动推出 `EventDate > '2013-07-09'`，待扫 granule 从 12463 降到 7807。
- 新增 `Backup` 数据库引擎，可以把备份以**只读**方式即时挂成数据库（实测查询用 475.41 KiB 内存命中只读视图）。
- 新增 Delta Lake 的 Delta Rust Kernel 实现（实验性，`allow_experimental_delta_kernel_rs=1`），以及两个 `WithProgress` 输出格式，让 HTTP 事件流可以边产出边消费。

## 导读

25.2 延续了「每个版本挖一层 join 性能」的节奏，但这次改动小得几乎像个 bug fix：哈希表大小检查在没设上限时也会加锁，导致 32 个线程互相等，CPU 只用到约 50%，加一个前置判断就让耗时腰斩。另外三件事面向数据交换与查询优化：Parquet 写出补上 Bloom filter，让单值过滤能跳过 row group；传递性推导把链式比较的结果下推给主键；`Backup` 引擎把备份从「恢复后能查」变成「挂上就能查」。最后是生态与接口：Delta Rust Kernel 集成进入实验阶段，`WithProgress` 系列格式让 HTTP 流式消费有了标准化的事件序列。

---

又过了一个月，又到了新版本发布的时候！

ClickHouse 25.2 带来 **12 项新功能** 🐣、**15 项性能优化** 🥚 和 **72 个 bug 修复** 🌷。

这个版本的改进包括并行 hash join 性能提升、Parquet Bloom filter 写出、查询的传递性条件推导、备份数据库引擎、Delta Rust Kernel 集成，以及更多内容！

## 新贡献者

特别欢迎 25.2 中所有的新贡献者！ClickHouse 社区的增长令人心生敬意，我们始终感谢那些让 ClickHouse 如此受欢迎的贡献。

以下是新贡献者的名字：

*Artem Yurov, Gamezardashvili George, Garrett Thomas, Ivan Nesterov, Jesse Grodman, Jony Mohajan, Juan A. Pedreira, Julian Meyers, Kai Zhu, Manish Gill, Michael Anastasakis, Olli Draese, Pete Hampton, RinChanNOWWW, Sameer Tamsekar, Sante Allegrini, Sergey, Vladimir Zhirov, Yutong Xiao, heymind, jonymohajanGmail, mkalfon, ollidraese*

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

<iframe width="768" height="432" src="https://www.youtube.com/embed/1XnA9_s5YOM?si=pdPlINgzP44JQ_Qc" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 更快的并行 hash join

### 由 Nikita Taranov 贡献

作为我们[持续推进](https://clickhouse.com/blog/clickhouse-release-24-05#cross-join-improvements) join 性能的一部分，每个版本都会带来[一丝不苟的](https://clickhouse.com/docs/en/concepts/why-clickhouse-is-so-fast#meticulous-attention-to-detail)底层优化。上一个版本我们优化了并行 hash join 的 **probe 阶段**。这个版本我们[再次](https://clickhouse.com/blog/clickhouse-release-24-12#automatic-join-reordering)回到 **build 阶段**，消除了不必要的 CPU 线程争抢，以实现完全不受限的性能。

在上一个发布文章中，我们[详细解释过](https://clickhouse.com/blog/clickhouse-release-25-01#faster-parallel-hash-join)并行 hash join 算法的 build 和 probe 阶段如何工作。提醒一下：在 **build 阶段**，`N` 个线程并发地把 join 右侧表的数据逐块插入 `N` 张哈希表。该阶段完成后，**probe 阶段**开始，`N` 个并发线程处理左表的行，在 build 阶段填充好的哈希表中执行查找。

`N` 的取值由 [max_threads](https://clickhouse.com/docs/operations/settings/settings#max_threads) 设置决定，默认等于执行 join 的 ClickHouse 服务器上可用的 CPU 核数。

此外，ClickHouse 还提供两个设置来控制基于哈希的 join 中哈希表的大小：[max_rows_in_join](https://clickhouse.com/docs/operations/settings/query-complexity#settings-max_rows_in_join) 和 [max_bytes_in_join](https://clickhouse.com/docs/operations/settings/query-complexity#settings-max_bytes_in_join)。默认情况下两者都是 `0`，即哈希表大小不受限制。这两个上限有助于管理 join 期间的内存占用，防止过度分配。一旦触及上限，用户可以[配置](https://clickhouse.com/docs/operations/settings/query-complexity#settings-join_overflow_mode) ClickHouse 抛异常中止（默认行为），或基于已处理的数据返回部分结果。

下图取自[上一篇](https://clickhouse.com/blog/clickhouse-release-25-01#faster-parallel-hash-join)文章中的[完整图示](https://clickhouse.com/uploads/25_01_02_cb04311596.png)，展示了并行 hash join 的 **build 阶段**（`max_threads` 设为 `4`），并标出了这些大小限制是在哪里生效以控制内存占用的：

![Blog-release-25.02.001.png](https://cms.clickhouse-dev.com:1337/uploads/Blog_release_25_02_001_e9b5fd2515.png)

每个处理线程运行一个循环：

① 从输入表加载下一个块，② 按[前面解释过的方式](https://clickhouse.com/blog/clickhouse-release-25-01#faster-parallel-hash-join)把它的行插入哈希表。

如果 ③ 设置了 `max_rows_in_join` 或 `max_bytes_in_join`，处理线程就 ④ 从所有哈希表实例取回总行数和总字节数。为了防止并发修改，当前处理线程会依次[加锁](https://en.wikipedia.org/wiki/Lock_(computer_science))每张哈希表的互斥量，让其他线程一直等到统计完成。如果行数或字节数超过阈值，join 就被中止。

在这个版本之前，第 ④ 步的哈希表大小检查**总是**会执行，即使没有设任何上限，于是线程互相等待，CPU 时间只被利用约 50%。

有了第 ③ 步的这次新检查，争抢被消除，并行 hash join 得以充分利用所有 CPU 核心，更快完成。

为了更好地说明这项改进，我们用一个合成 join 查询——它更容易模拟非常大的右侧表，从而把重点放在 build 阶段而不是 probe 阶段。此外，我们把 `query_plan_join_swap_table` 设为 `0`，避免 ClickHouse 自动挑选较小的表做 build 阶段：

```sql
SELECT *
FROM
  numbers_mt(100_000) AS left_table
    INNER JOIN
  numbers_mt(1_000_000_000) AS right_table
    USING number
FORMAT Null
SETTINGS query_plan_join_swap_table = 0;
```

在我们的测试机（32 个 CPU 核、128 GB 内存）上用 ClickHouse 25.1 运行这个 join 查询，通过 `htop` 可以观察到 32 个核都在活动，但没有一个核被跑满：

![25.1.gif](https://cms.clickhouse-dev.com:1337/uploads/25_1_cb2e947002.gif)

查询在 12.275 秒后结束：

```shell
0 rows in set. Elapsed: 12.275 sec. Processed 1.00 billion rows, 8.00 GB (81.48 million rows/s., 651.80 MB/s.)
Peak memory usage: 64.25 GiB.
```

在同一台机器上用 ClickHouse 25.2 运行同一个 join 查询，可以看到并行 hash join 的处理线程在全部 32 个核上把可用的 CPU 时间跑满了：

![25.2.gif](https://cms.clickhouse-dev.com:1337/uploads/25_2_853937183e.gif)

因此查询在 6.345 秒内就跑完了，更快：

```shell
0 rows in set. Elapsed: 6.345 sec. Processed 1.00 billion rows, 8.00 GB (157.61 million rows/s., 1.26 GB/s.)
Peak memory usage: 64.07 GiB.
```

敬请期待下一个版本以及再下一个版本中更多的 join 性能改进！

> 💡 **译注**：这次的性能问题不在算法，而在**检查本身的代价**。`max_rows_in_join` / `max_bytes_in_join` 默认都是 0（无限制），但旧代码在每一块插入后仍然去「统计所有哈希表实例的总行数」——而统计必须依次锁住每张表以阻止并发修改，于是 N 个线程互相排队，谁都得等别人放锁。这也解释了为什么 `htop` 里 32 个核都亮着却都没跑满：它们不是在算，是在等。修复方式很朴素——先判断「有没有设上限」，没有就整段跳过。这类「默认关闭的功能却对所有人收税」的 bug 很典型，光看代码逻辑很难发现，得靠 `htop` 看 CPU 利用率这类侧面信号。

## 为 Parquet 写出 Bloom filter

### 由 Michael Kolupaev 贡献

这个版本在[写出 Parquet 文件时引入了 Bloom filter](https://parquet.apache.org/docs/file-format/bloomfilter/)。Parquet 文档中是这样说的：

> Bloom filter 是一种紧凑的数据结构，它会「超集近似」一个集合。它可以对成员查询回答「肯定不在」或「可能在」，其中误报率在初始化过滤器时配置。Bloom filter 不存在漏报。

当 Bloom filter 能帮忙过滤掉 Parquet 文件里那些 row group 元数据无法排除的 row group 时，它效果很好。

我们用 ClickBench 基准测试工具里的 `hits` 数据集看看它是怎么工作的。先[用 ClickBench 仓库里的命令](https://github.com/ClickHouse/ClickBench/blob/main/clickhouse-cloud/create.sql)建一张表。

接下来下载下面的文件：

```bash
wget --continue 'https://datasets.clickhouse.com/hits_compatible/hits.tsv.gz'
gzip -d hits.tsv.gz
```

然后把它灌进 ClickHouse：

```sql
INSERT INTO hits
SELECT *
FROM file('hits.tsv');
```

接下来，我们把数据导出成一个包含 Bloom filter 的 Parquet 文件：

```sql
SELECT *
FROM hits
INTO OUTFILE 'hits.parquet'
```

再导出一个不包含 Bloom filter 的：

```sql
SELECT *
FROM hits
INTO OUTFILE 'hits_old.parquet'
SETTINGS output_format_parquet_write_bloom_filter = 0;
```

看一下我们创建出的文件大小：

```bash
du -h *.parquet
```

```
 10G	hits.parquet
9.1G	hits_old.parquet
```

Bloom filter 让文件体积增大了大约 10%。

我们用一个简单查询试试——统计某个用户的行数：

```sql
SELECT count()
FROM file('hits_old.parquet')
WHERE UserID = 8511964386843448775;
```

```shell
   ┌─count()─┐
1. │      89 │
   └─────────┘

1 row in set. Elapsed: 0.184 sec. Processed 60.28 million rows, 5.51 GB (327.86 million rows/s., 29.97 GB/s.)
Peak memory usage: 90.01 MiB.
```

```sql
SELECT count()
FROM file('hits.parquet')
WHERE UserID = 8511964386843448775;
```

```shell
   ┌─count()─┐
1. │      89 │
   └─────────┘

1 row in set. Elapsed: 0.123 sec. Processed 85.22 million rows, 8.30 GB (692.02 million rows/s., 67.40 GB/s.)
Peak memory usage: 87.37 MiB.
```

这条查询快了 30–40%。当 `UserID` 匹配的行更少时提升更明显——可能是因为这些行分散在更少的 row group 里，于是查询引擎在查询时能忽略 Parquet 文件的大部分内容。

> 💡 **译注**：这里有个容易看反的细节——加了 Bloom filter 的那一版**处理的行数和字节数反而更多**（8522 万行 / 8.30 GB vs 6028 万行 / 5.51 GB），但耗时更短。原因是「Processed」统计的是扫描器读到的量，Bloom filter 让扫描器得以**整段跳过** row group 而无需解压列数据，于是单位时间处理的吞吐从 327.86 million rows/s 涨到 692.02 million rows/s。换句话说，收益不在「读得更少」而在「解压和解码得更少」——Parquet 是列式压缩格式，跳过一个 row group 省掉的是解压成本，这才是那 30–40% 的来源。也正因如此，选择性越高（匹配行越集中）收益越大；如果谓词几乎命中所有 row group，Bloom filter 只是让文件变大 10%。

## 传递性条件推导

### 由 ShiChao Jin 贡献

从 25.2 版本开始，ClickHouse 支持对比较链做传递性推导，也就是说对于 `WHERE a < b AND b < c AND c < 5` 这样的查询，它会自动推导出并利用额外的条件（`a < 5` 和 `b < 5`）来提升过滤效率。

这意味着下面这条针对 hits 表（按 `(CounterID, EventDate, UserID, EventTime, WatchID)` 排序）的查询会用到 `EventDate` 字段上的主键。

```sql
select uniq(UserID)
FROM hits
WHERE LocalEventTime > '2013-07-09'
AND EventDate > LocalEventTime;
```

```shell
┌─uniq(UserID)─┐
│      2690891 │ -- 2.69 million
└──────────────┘
```

我们先在 25.1 里给这条查询加上 `EXPLAIN indexes=1` 前缀：

```shell
┌─explain───────────────────────────────────┐
│ Expression ((Project names + Projection)) │
│   Aggregating                             │
│     Expression (Before GROUP BY)          │
│       Expression                          │
│         ReadFromMergeTree (default.hits)  │
│         Indexes:                          │
│           PrimaryKey                      │
│             Condition: true               │
│             Parts: 24/24                  │
│             Granules: 12463/12463         │
└───────────────────────────────────────────┘
```

可以看到查询引擎为了算出结果扫描了所有 granule。

那 25.2 呢？

```shell
┌─explain─────────────────────────────────────────────┐
│ Expression ((Project names + Projection))           │
│   Aggregating                                       │
│     Expression (Before GROUP BY)                    │
│       Expression                                    │
│         ReadFromMergeTree (default.hits)            │
│         Indexes:                                    │
│           PrimaryKey                                │
│             Keys:                                   │
│               EventDate                             │
│             Condition: (EventDate in [15896, +Inf)) │
│             Parts: 3/3                              │
│             Granules: 7807/12377                    │
└─────────────────────────────────────────────────────┘
```

这次主键索引被用来减少扫描的 granule 数量。

这个特性已经被 backport 了，所以你只要下载最近几个版本的最新补丁版本，就能用上这个功能。

> 💡 **译注**：`EventDate > LocalEventTime AND LocalEventTime > '2013-07-09'` 里，主键列 `EventDate` 并没有被直接和常量比较，所以旧版本的优化器看不出它可用索引——`Condition: true` 那一行就是「没有可用条件」的意思。传递性推导补上了这一步：既然 `EventDate > LocalEventTime` 且 `LocalEventTime > 常量`，那么 `EventDate > 常量` 必然成立，于是主键范围裁剪就活了，12463 个 granule 降到 7807。之所以这类推导必须自动做而不能要求用户手写，是因为它常常出现在「时间列既在过滤条件里、又在排序键里」的写法中——用户按业务语义写查询，索引能不能用上不该由他来操心。

## Backup 数据库引擎

### 由 Maksim Kita 贡献

ClickHouse 现在支持 [Backup 数据库引擎](https://clickhouse.com/docs/engines/database-engines/backup)。它让我们可以把备份中的表/数据库以只读模式即时挂载。

要在 ClickHouse 里启用备份，我们要加入下面这个配置文件：

```yaml
storage_configuration:
  disks:
    backups:
      type: local
      path: /tmp/
backups:
  allowed_disk: backups
  allowed_path: /tmp/
```

_config.d/backup_disk.yaml_

然后我们备份一个包含 `hits` 表的数据库：

```sql
BACKUP DATABASE default
TO File('backup1')
```

```shell
   ┌─id───────────────────────────────────┬─status─────────┐
1. │ 087a18a7-9155-4f72-850d-9eaa2034ca07 │ BACKUP_CREATED │
   └──────────────────────────────────────┴────────────────┘
```

现在我们可以创建一个 Backup 表引擎，指向那个备份位置：

```sql
CREATE DATABASE backup
ENGINE = Backup('default', File('backup1'));
```

可以这样列出表：

```sql
SHOW TABLES FROM backup;
```

也可以这样查询：

```sql
SELECT count()
FROM backup.hits
WHERE UserID = 8511964386843448775;
```

```shell
   ┌─count()─┐
1. │      89 │
   └─────────┘

1 row in set. Elapsed: 0.034 sec. Processed 16.63 million rows, 133.00 MB (488.05 million rows/s., 3.90 GB/s.)
Peak memory usage: 475.41 KiB.
```

> 💡 **译注**：这个功能改变的其实是**「备份可用性验证的成本」**。传统流程里，想确认一份备份能不能用，得先 RESTORE 到某个实例，等数据落盘、建好表、再跑几条查询——耗时从几分钟到几小时，还可能因为目标库没空间而失败。`Backup` 引擎把备份目录直接当只读库挂载，查询时按需读备份里的 part，于是「打开备份看一眼」变成一条 `CREATE DATABASE` 语句的事。注意它只读，且 `allowed_disk` / `allowed_path` 把你限制在受控目录里——它不是一个能绕过权限的旁路。

## 与 Delta Rust Kernel 集成

### 由 Kseniia Sumarokova 贡献

这个版本还带来了 ClickHouse 中 [Delta Lake](https://delta.io/) 支持的一个新实现，借助了 Databricks 提供的一个库。

目前它处于实验模式。

```sql
CREATE TABLE t
ENGINE = DeltaLake(
  s3,
  filename = 'xyz/',
  url = 'http://minio1:9001/test/'
)
SETTINGS allow_experimental_delta_kernel_rs = 1;
```

## 用于 HTTP 事件流的 WithProgress 格式

### 由 Alexey Milovidov 贡献

在 25.1 中，我们引入了 [JSONEachRowWithProgress](https://clickhouse.com/docs/interfaces/formats/JSONEachRowWithProgress) 和 [JSONStringsEachRowWithProgress](https://clickhouse.com/docs/interfaces/formats/JSONStringsEachRowWithProgress) 两种输出格式，以改善通过 HTTP 流式传输事件的支持。

在 25.2 中，我们又加了两种格式：[JSONCompactEachRowWithProgress](https://clickhouse.com/docs/interfaces/formats#jsoncompacteachrowwithprogress) 和 [JSONCompactStringsEachRowWithProgress](https://clickhouse.com/docs/interfaces/formats#jsoncompactstringseachrowwithnamesandtypes)。

这些格式会**在事件一产生就**以换行分隔的 JSON 流式输出，每个事件是下列之一：

- progress
- meta
- row
- totals
- extremes
- exception

> 这完全支持 [chunked transfer encoding](https://en.wikipedia.org/wiki/Chunked_transfer_encoding) 与 [HTTP 压缩](https://en.wikipedia.org/wiki/HTTP_compression)（gzip、deflate、brotli、zstd）。

我们通过 ClickHouse 的 [HTTP 接口](https://clickhouse.com/docs/interfaces/http)查询 `hits` 表来看看这些事件：

```bash
curl http://localhost:8123/ -d "SELECT CounterID, count() FROM hits GROUP BY ALL WITH TOTALS ORDER BY count() DESC LIMIT 10 FORMAT JSONCompactEachRowWithProgress"
```

```shell
{"progress":{"read_rows":"99997497","read_bytes":"399989988","total_rows_to_read":"99997497","elapsed_ns":"30403000"}}
{"meta":[{"name":"CounterID","type":"Int32"},{"name":"count()","type":"UInt64"}]}
{"row":[3922, "8527070"]}
{"row":[199550, "7115413"]}
{"row":[105857, "5783214"]}
{"row":[46429, "4556155"]}
{"row":[225510, "4226610"]}
{"row":[122612, "3574170"]}
{"row":[244045, "3369562"]}
{"row":[233773, "2941425"]}
{"row":[178321, "2712905"]}
{"row":[245438, "2510103"]}
{"totals":[0, "99997497"]}
{"rows_before_limit_at_least":6506}
```

这类事件让结果可以在到达时被实时消费。

一个很好的例子是 ClickHouse 的[内嵌 Web UI](https://clickhouse.com/docs/interfaces/http)（`/play` 端点），它现在增强了：

- 一个**实时进度条**，像 `clickhouse-client` 里那样随数据到达而更新。
- 一个**动态结果表**，以流式方式即时显示结果。

![progress (1).gif](https://cms.clickhouse-dev.com:1337/uploads/progress_1_39de555426.gif)

在底层，这个 Web UI 用的是 ClickHouse HTTP 接口，指示服务器通过 `JSONStringsEachRowWithProgress` 格式流式返回结果——用浏览器的 Web 检查器观察上面那条查询就能看到：

![2025-03-04_10-19-38.png](https://cms.clickhouse-dev.com:1337/uploads/2025_03_04_10_19_38_69a08390e1.png)

我们推荐观看[ Alexey 的演示](https://www.youtube.com/live/4w7zWG7NoSY?si=5WVxmQyqpcxS8vPi&t=2823)——在上一场版本发布网络研讨会上有详细讲解！

---

## 总结

- **build 阶段的锁是这次性能翻倍的唯一原因**：`max_rows_in_join` / `max_bytes_in_join` 默认无限制，但旧代码仍逐块统计并加锁；加个前置判断，12.275 s → 6.345 s，内存不变。
- **Parquet Bloom filter 的收益来自「跳过解压」而不是「少读」**：文件涨 10%，选择性高的单值过滤快 30–40%；选择性低时只是把文件变大。
- **传递性推导把主键裁剪救回来了**：`WHERE EventDate > LocalEventTime AND LocalEventTime > 常量` 原本 `Condition: true`，现在能推出 `EventDate > 常量`，granule 从 12463 降到 7807；该特性已 backport 到多个补丁版本。
- **`Backup` 数据库引擎把「验证备份」降级成一条 DDL**：只读挂载、受 `allowed_disk` / `allowed_path` 约束，适合做备份可用性巡检和事故时的快速取证。
- **Delta Rust Kernel 与 `WithProgress` 都还在早期**：前者需 `allow_experimental_delta_kernel_rs=1`，后者虽是正式格式但事件序列（progress/meta/row/totals/extremes/exception）需要消费端自己按类型分发，不要假设行事件一定在 meta 之后连续到来——`exception` 可能在任何位置出现。
- 25.2 同样是常规月度版本而非 LTS；升级前建议先在影子环境验证 join 密集查询的 CPU 与内存读数，因为 build 阶段的行为变化会直接影响并发度。
