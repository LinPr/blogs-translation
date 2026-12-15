# ClickHouse 26.2 发布：文本索引与 QBit 转正式版、按时间批量刷盘、RIGHT/FULL JOIN 提速

> 原文标题：ClickHouse Release 26.2
> 原文链接：https://clickhouse.com/blog/clickhouse-release-26-02
> 发布日期：2026-03-16
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 26.2（冬季发布）包含 **25** 个新功能 🧤、**43** 项性能优化 🛷、**183** 个 bug 修复 ⛄。
- 新增设置 **`input_format_max_block_wait_ms`**，让「无限流」插入按**时间**而非数据量刷盘：配合 `input_format_connection_handling = 1`，每秒 10 行的 Wikimedia 实时流也能每 3 秒稳定落盘一次。
- **文本索引与 QBit 数据类型同时转正式版（production-ready）**：文本索引自 2022 年起开发，25.9 实验、25.12 beta；QBit 25.10 引入、26.1 beta。
- **RIGHT / FULL OUTER JOIN 的未匹配行生成改为并行**（`parallel_non_joined_rows_processing`，默认开启）：FULL OUTER 自连接查询从约 **35.4 秒**降到约 **11.1 秒**，约 **3.2 倍**提速。
- **ClickStack UI 直接嵌进 ClickHouse 二进制**：升级后打开 `localhost:8123` 选 “ClickStack” 即可用，不必再起 Docker 容器或用托管版。
- 新增 **`primes` 表函数**（前 10 亿个素数 min/max/sum 约 **36 秒**）、**`add_minmax_index_for_temporal_columns`** 自动为时间列建 minmax 索引，以及 **TOTP 双因素认证**（Google Authenticator、1Password、Okta）。

## 导读

26.2 把两条走了很久的路走到了终点：文本索引和 QBit 从实验、beta 转为正式可用，意味着可以放进生产 schema 而不必再挂「实验特性」的心理负担。工程侧最有普适价值的是 `input_format_max_block_wait_ms`，它解决了流式摄取里「攒不够行数就永远不落盘」的经典矛盾，让延迟从「等 100 万行」变成「等 3 秒」。性能方面，RIGHT/FULL JOIN 的未匹配行生成从单线程改为每桶一线程，在 FULL OUTER 自连接上给出 3.2 倍实测收益。此外 ClickStack 嵌入二进制、时间列 minmax 索引自动化、TOTP 认证，都在降低开箱即用的门槛。

这些改动里既有立刻可用的，也有需要改配置或重建表结构才能生效的。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 冬季发布包含 **25** 个新功能 🧤、**43** 项性能优化 🛷、**183** 个 bug 修复 ⛄。

本次发布让文本索引和 QBit 数据类型进入生产可用状态。现在还支持按时间批量写入「无限」流式插入，并且在连接、JSON 解析和带 min-max 索引的插入上都有性能改进。

## 新贡献者 {#new-contributors}

特别欢迎 26.2 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*4ertus2,Aaron Knudtson,AlyHKafoury,Andre Hora,Andrey Tarasov,Ashwath,Ben Wu,Christoph Viebig,Dan McCombs,Dmitry Kovalev,Dmitry Plotnikov,Federico Ginosa,Gerald Latkovic,Hasyimi Bahrudin,Ivan Gorin,Kien Nguyen Tuan,Mostafa Mohamed Salah,MyeongjunKim,Padraic Slattery,Rahul,Raquel Barbadillo,Visakh Unnikrishnan,daun-gatal,dimbo4ka,dk-github,jayvenn21,murphy-4o,phulv94,sunyeongchoi,vanchaklar,Álvaro Niño*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/embed/7qHba08vNfo)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2026-release-26.2/)。

## 按时间批量处理「无限」插入 {#batching-of-infinite-inserts-by-time}

### 由 Mostafa Mohamed Salah 贡献 {#contributed-by-mostafa-mohamed-salah}

我最喜欢的实时数据集之一是 Wikimedia 最近更改流，它流式推送 Wikimedia 各站点上的变更。

打开 [https://stream.wikimedia.org/v2/stream/recentchange](https://stream.wikimedia.org/v2/stream/recentchange) 就能看到它是怎么工作的。下面是一个事件示例：

```bash
event: message
id: [{"topic":"eqiad.mediawiki.recentchange","partition":0,"offset":-1},{"topic":"codfw.mediawiki.recentchange","partition":0,"timestamp":1772536525049}]
data: {"$schema":"/mediawiki/recentchange/1.0.0","meta":{"uri":"https://commons.wikimedia.org/wiki/Category:Taken_with_Nikon_D3100","request_id":"55711a7f-6053-4592-97c4-45d54e6319f7","id":"9106b913-64f9-4dff-a325-ac43492cc81d","domain":"commons.wikimedia.org","stream":"mediawiki.recentchange","dt":"2026-03-03T11:15:25.048Z","topic":"codfw.mediawiki.recentchange","partition":0,"offset":2029032842},"id":3219900521,"type":"categorize","namespace":14,"title":"Category:Taken with Nikon D3100","title_url":"https://commons.wikimedia.org/wiki/Category:Taken_with_Nikon_D3100","comment":"[[:File:Ferrari 550 Maranello - Flickr - Alexandre Prévot (3).jpg]] added to category","timestamp":1772536523,"user":"Rkieferbot","bot":true,"notify_url":"https://commons.wikimedia.org/w/index.php?diff=1175166536&oldid=1019467923&rcid=3219900521","server_url":"https://commons.wikimedia.org","server_name":"commons.wikimedia.org","server_script_path":"/w","wiki":"commonswiki","parsedcomment":"<a href=\"/wiki/File:Ferrari_550_Maranello_-_Flickr_-_Alexandre_Pr%C3%A9vot_(3).jpg\" title=\"File:Ferrari 550 Maranello - Flickr - Alexandre Prévot (3).jpg\">File:Ferrari 550 Maranello - Flickr - Alexandre Prévot (3).jpg</a> added to category"}
```

每个事件有三个属性：

* `event`——事件类型，几乎总是 `message`。
* `id`——事件的标识符。
* `data`——表示这次变更本身的 JSON 对象。

我们可以在终端用 cURL 只流式读取每个事件的 `data` 部分：

```bash
curl -sS --globoff \
  -H 'Accept: application/json' \
  --no-buffer \
  "https://stream.wikimedia.org/v2/stream/recentchange"
```

要把这些数据装入 ClickHouse，先得建表。我们可以把数据拆成一个个独立列，但这是个使用 `JSON` 数据类型的好机会：

```sql
CREATE table wiki (
  json JSON
);
```

然后更新 cURL 命令，把数据流式送进去：

```bash
curl -sS --globoff \
  -H 'Accept: application/json' \
  --no-buffer \
  "https://stream.wikimedia.org/v2/stream/recentchange" |
./clickhouse client --query="INSERT INTO wiki FORMAT JSONAsObject"
```

如果另开一个标签页连上 ClickHouse Server，我们会看到**没有任何数据被摄取**。这是因为 [`min_insert_block_size_rows`](https://clickhouse.com/docs/operations/settings/settings#min_insert_block_size_rows) 和 [`min_insert_block_size_bytes`](https://clickhouse.com/docs/operations/settings/settings#max_insert_block_size_bytes) 的默认值分别是 1,000,000 和 268 MB。Wikimedia 变更数据集每秒只产生 10 行，所以我们要等很久！

我们可以把这些参数设小来绕过这个问题，下面的视频演示了做法：

> 演示视频：[YouTube 回放](https://www.youtube.com/embed/ZC-25cFadYU?si=fMFbJcy2RL8b127o)

这样虽然可行，但我们不知道数据多久会被刷进表一次。ClickHouse 26.2 引入了一个新设置 [`input_format_max_block_wait_ms`](https://clickhouse.com/docs/operations/settings/formats#input_format_max_block_wait_ms)，让你用**时间**而不是**大小**来定义 block 的刷盘间隔。这个设置只在配合 [`input_format_connection_handling`](https://clickhouse.com/docs/operations/settings/formats#input_format_connection_handling) 时生效——后者确保连接意外关闭时，缓冲区里剩下的数据会被解析处理，而不是当作错误。

因此，如果我们想每 3 秒摄取一次数据，摄取代码可以改成这样：

```bash
curl -sS --globoff \
  -H 'Accept: application/json' \
  --no-buffer \
  "https://stream.wikimedia.org/v2/stream/recentchange" |
./clickhouse client --query="INSERT INTO wiki FORMAT JSONAsObject" --min_insert_block_size_rows=0 \
--min_insert_block_size_bytes=0 \
--input_format_max_block_wait_ms 3000 \
--input_format_connection_handling 1
```

在另一个标签页里，我们可以查看已摄取多少记录，每次执行查询后睡一秒：

```bash
while true; do
    ./clickhouse client "SELECT now(), count() FROM wiki FORMAT TabSeparated"
    sleep 1
done
```

我们会看到如下输出，其中计数大约每三行更新一次：

```bash
2026-03-03 11:47:11	13898
2026-03-03 11:47:12	13898
2026-03-03 11:47:13	14008
2026-03-03 11:47:14	14008
2026-03-03 11:47:15	14008
2026-03-03 11:47:17	14128
2026-03-03 11:47:18	14128
2026-03-03 11:47:19	14128
2026-03-03 11:47:20	14213
```

下面的动画展示了 `input_format_max_block_wait_ms` 设置是怎么工作的。该设置为服务端处理传入数据时构建的内存 block 定义了一个基于时间的刷盘间隔。超时到期时，当前 block 会被写成新的 data part，使已插入的行对查询可见。

> 演示动画：[原视频](https://clickhouse.com/uploads/Untitled_9ac4d7046c.mp4)

> 💡 **译注**：`input_format_max_block_wait_ms` 解决的是「阈值只会被数据量触发」这个结构性缺陷：`min_insert_block_size_rows` 和 `min_insert_block_size_bytes` 都是下限，流量稀疏时永远达不到，数据就一直卡在服务端内存里而查询看不到。两个 `min_*` 都置 0、只留时间条件，才让「攒批」从「攒够量」变成「攒够时间」。注意 `input_format_connection_handling = 1` 是必需的——否则连接一断，缓冲区里那部分数据会被直接报错丢弃，3 秒的窗口恰好是丢数据的窗口。

## 内置 ClickStack {#embedded-clickstack}

ClickStack 是我们的可观测性平台，把日志、链路、指标和会话统一到一个高性能方案里。它由 ClickHouse、OpenTelemetry 和 ClickStack UI（此前叫 HyperDX）组成。

在 ClickHouse 26.2 之前，想用 ClickStack 有两个选择：起 [Docker 容器](https://clickhouse.com/docs/use-cases/observability/clickstack/getting-started/oss)，或者用 [Managed ClickStack](https://clickhouse.com/cloud/clickstack)。

自 ClickHouse 26.2 起，我们引入一种新的分发方式：**ClickStack UI 内嵌在 ClickHouse 中**。ClickStack UI 现在被打包并直接嵌入 ClickHouse 二进制，让用 ClickHouse 探索可观测数据比以往更容易。只要打开 [https://localhost:8123](https://localhost:8123)，选 “ClickStack”，就可以开始探索。

更多内容见 [Introducing ClickStack embedded in ClickHouse](https://clickhouse.com/blog/clickstack-embedded-clickhouse)。

## 正式可用：文本索引与 QBit 数据类型 {#production-ready-text-index-and-qbit-data-type}

[文本索引](https://clickhouse.com/docs/engines/table-engines/mergetree-family/textindexes)自 2022 年起就在开发，在 ClickHouse 25.9 进入实验状态、25.12 进入 beta。自 ClickHouse 26.2 起，文本索引**生产可用**，试试看并告诉我们你的体验。

与文本索引一同进入生产可用状态的，是用于向量嵌入、支持运行时调整搜索精度的 [QBit 数据类型](https://clickhouse.com/blog/qbit-vector-search)。它在 ClickHouse 25.10 引入、26.1 晋升为 beta，自 26.2 起完全生产可用。

## 表函数 primes {#table-function-primes}

### 由 Nihal Miaji 贡献 {#contributed-by-nihal-miaji}

ClickHouse 26.2 还引入了一个新的 `system.primes` 表。顾名思义，这张表返回素数。

下面这个查询返回前十个素数、这些素数的和，以及第十个素数：

```sql
SELECT groupArray(prime), max(prime), sum(prime)
FROM primes(10);
```

```shell
Row 1:
──────
groupArray(prime): [2,3,5,7,11,13,17,19,23,29]
max(prime):        29
sum(prime):        129
```

这个函数极快。下面这个查询计算前 10 亿个素数的最小值、最大值和总和：

```sql
SELECT min(prime), max(prime), sum(prime)
FROM primes(1000000000);
```

```shell
┌─min(prime)─┬──max(prime)─┬───────────sum(prime)─┐
│          2 │ 22801763489 │ 11138479445180240497 │
└────────────┴─────────────┴──────────────────────┘

1 row in set. Elapsed: 36.444 sec. Processed 1.00 billion rows, 8.00 GB (27.44 million rows/s., 219.51 MB/s.)
Peak memory usage: 348.15 KiB.
```

只花了 36 秒多一点！🤯

圆周率日刚过去几天，但你知道欧拉对巴塞尔问题的解法把素数与 π 联系了起来吗？欧拉证明了 ∑ 1/n² = π²/6，它也可以写成对所有素数的无穷乘积。我们可以用 ClickHouse 的 primes 表函数来近似它：

```sql
SELECT sqrt(6 * exp(sum(log(pow(prime, 2) / (pow(prime, 2) - 1)))))
FROM primes(10000000)
```

```shell
┌─sqrt(multipl⋯), 1)))))))─┐
│        3.141592653079655 │
└──────────────────────────┘

1 row in set. Elapsed: 0.415 sec. Processed 10.00 million rows, 80.00 MB (24.10 million rows/s., 192.78 MB/s.)
Peak memory usage: 141.38 KiB.
```

## 更快的 RIGHT 与 FULL JOIN {#faster-right-and-full-join}

### 由 Yarik Briukhovetskyi 贡献 {#contributed-by-yarik-briukhovetskyi}

本次发布改进了 **RIGHT OUTER** 和 **FULL OUTER JOIN** 的性能，它们是 ClickHouse 支持的[众多连接类型](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1#join-types-supported-in-clickhouse)之一。

提醒一下，当左表和右表连接时：

```sql
SELECT...
FROM left_table JOIN right_table ON ...
```

**RIGHT OUTER JOIN** 还会返回右表中在左侧没有匹配的行，左表列用默认值填充。

**FULL OUTER JOIN** 返回两张表中所有未匹配的行，各自缺失的列用默认值填充。

相比 inner join 或 left join，这些连接类型需要额外的工作，所以要理解本次发布的优化，先得看看 ClickHouse 内部是怎么执行连接的。

### ClickHouse 中的连接 pipeline {#join-pipeline-in-clickhouse}

ClickHouse 默认使用[并行哈希连接算法](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#parallel-hash-join)执行连接，其物理查询计划（「query pipeline」）大致如下。

![并行哈希连接管线](https://clickhouse.com/uploads/Screenshot_2026_03_16_at_11_36_59_e99ac8e95c.png)

① 右表被划分成 N 个桶，由 N 个线程并行处理（N = `max_threads`，默认为 CPU 核数，示例中为 2），每个桶构建一份内存哈希表。

② 左表按同样方式划分并行处理，因此匹配的行会到达对应的哈希表。

③ 通过探测对应的哈希表完成连接，产出最终结果。

理解了这个执行模型，不同 OUTER JOIN 类型的行为就更容易看懂了。

### 为什么 LEFT OUTER JOIN 便宜 {#why-left-outer-join-is-cheap}

在 **LEFT OUTER JOIN** 中，未匹配的行在 pipeline 里天然可得。

左表的所有行被流式送出（②）并对哈希表做探测（③）。如果没有找到匹配，该行可以立刻带着右表列的默认值被输出。

### 为什么 RIGHT / FULL OUTER JOIN 更难 {#why-right-full-outer-join-is-harder}

对 **RIGHT OUTER JOIN** 和 **FULL OUTER JOIN**，情况不同。

这些连接还必须返回右表中从未匹配上任何左侧行的行。

但右表在构建哈希表时（①）就已经被消费掉了，因此这些行在主 pipeline 流里不再可见。

为了产出最终结果，ClickHouse 必须遍历右表数据，生成那些从未被匹配的行。

### 未匹配行的并行生成（26.2） {#parallel-generation-of-unmatched-rows-262}

此前，这个后处理步骤是单线程运行的。

自 26.2 起，右表中的未匹配行被并行生成，每个右表桶一个线程。

这由一个新增的 [parallel_non_joined_rows_processing](https://clickhouse.com/docs/operations/settings/settings#parallel_non_joined_rows_processing) 设置控制（默认启用）。

### 性能改进 {#performance-improvement}

为了说明影响，我们使用[匿名化 Web 分析数据集](https://clickhouse.com/docs/getting-started/example-datasets/metrica)，它[导入](https://pastila.nl/?00239aa4/4acd8d1e7c548d73fb3681859739d0f4#Ho1IpeLvb21ELTi9hfr8rw==GCM)在一台 AWS m6i.8xlarge 实例（32 核、128 GB 内存）上，配 gp3 EBS 卷。

下面这个查询做一次 FULL OUTER 自连接，统计用户导航步数，包括页面到页面的跳转以及进入和离开访问。

```sql
SELECT count()
FROM hits AS t1
FULL JOIN hits AS t2
    ON t1.URL = t2.Referer
   AND t1.UserID = t2.UserID
   AND t1.URL != ''
   AND t2.Referer != '';
```

首先，我们用 `parallel_non_joined_rows_processing = 0` 把同一个查询跑三次，复现之前版本的行为。

下面是 clickhouse-client 打印的执行统计：

```bash
1 row in set. Elapsed: 35.367 sec. Processed 199.99 million rows, 17.91 GB (5.65 million rows/s., 506.30 MB/s.)
Peak memory usage: 19.53 GiB.

1 row in set. Elapsed: 35.128 sec. Processed 199.99 million rows, 17.91 GB (5.69 million rows/s., 509.74 MB/s.)
Peak memory usage: 19.53 GiB.

1 row in set. Elapsed: 35.538 sec. Processed 199.99 million rows, 17.91 GB (5.63 million rows/s., 503.86 MB/s.)
Peak memory usage: 19.53 GiB.
```

接着，我们用 `parallel_non_joined_rows_processing = 1`（默认设置）把同一个查询跑三次：

```bash
1 row in set. Elapsed: 11.226 sec. Processed 299.98 million rows, 18.11 GB (26.72 million rows/s., 1.61 GB/s.)
Peak memory usage: 19.66 GiB.

1 row in set. Elapsed: 11.133 sec. Processed 299.98 million rows, 18.11 GB (26.94 million rows/s., 1.63 GB/s.)
Peak memory usage: 19.64 GiB.

1 row in set. Elapsed: 11.210 sec. Processed 299.98 million rows, 18.11 GB (26.76 million rows/s., 1.62 GB/s.)
Peak memory usage: 19.67 GiB.
```

这是 **3.2 倍**的提速，运行时间从约 35 秒降到约 11 秒。

## 更多性能改进 {#more-performance-improvements}

### 由 Pavel Kruglov 和 Raúl Marín 贡献 {#contributed-by-pavel-kruglov-and-raul-marin}

OUTER JOIN 不是唯一变快的东西。

本次发布还包含 JSON 解析、`uniq` 计算和 minmax 索引创建的优化。

### 更快的 JSON 解析 {#faster-json-parsing}

JSON 数据类型的解析被优化了。

[PR](https://github.com/ClickHouse/ClickHouse/pull/93614#issuecomment-3751234129) 测试截图里的每一根柱子都比较了新旧性能，显示出大约 **1.2–2.8 倍**的提速。

![JSON 解析性能对比](https://clickhouse.com/uploads/release_262_mar2026_image1_13cfd43e49.png)

### 更快的 uniq 计算 {#faster-uniq-calculation}

对于不带 `GROUP BY` 的查询，数值类型上的 `uniq` 现在会在可能时批量插入，从而降低 CPU 开销、提升性能。

[PR](https://github.com/ClickHouse/ClickHouse/pull/95904#issuecomment-3843235930) 的性能测试显示改进稳定，提速约 **1.15 倍**。

![uniq 计算性能对比](https://clickhouse.com/uploads/release_262_mar2026_image6_17ecdacd1c.png)

### 带 minmax 索引时更快的 INSERT {#faster-insert-with-minmax-indexes}

INSERT 期间的 minmax 索引计算现在更高效：去掉了一次不必要的数据拷贝，并对数值列使用向量化的 min/max 计算。当表上有很多带索引的列时，这降低了插入延迟。

[PR](https://github.com/ClickHouse/ClickHouse/pull/97392#issuecomment-3932970004) 的性能测试显示，向带 minmax 索引的表插入约快 **1.2 倍**。

![带 minmax 索引的插入性能对比](https://clickhouse.com/uploads/release_262_mar2026_image2_dcb3e802f0.png)

说到 minmax 索引，本次发布还让它们更易用。

## 自动启用 minmax 索引 {#automatic-enabling-of-minmax-indices}

### 由 Michael Jarrett 贡献 {#contributed-by-michael-jarrett}

本次发布引入了一种更简单的方式，在表级别为**时间类型列**自动启用 minmax 索引。

minmax 索引是 ClickHouse 用来对带索引列过滤的查询提前裁剪数据的关键机制之一，与稀疏主索引和轻量投影并列。

在讲语法之前，我们先简要回顾一下 ClickHouse 里裁剪是怎么工作的、minmax 索引位于哪个位置。

### 快速回顾：ClickHouse 中的裁剪 {#a-quick-reminder-pruning-in-clickhouse}

最快的分析查询就是读数据最少的查询。

分析型负载通常先过滤连续的行区间，再对结果做聚合，所以性能取决于能跳过多少数据。

ClickHouse 的做法是：数据按主键排序存储（下图中的 `C1`），并把行组织成 **granule**（g1–g4）——ClickHouse 中最小的处理单元，默认每个 granule 覆盖 8,192 行（为清晰起见，图中每个 granule 只画了 3 行）。

![主键、投影与 minmax 三种裁剪机制](https://clickhouse.com/uploads/Screenshot_2026_03_16_at_11_36_46_a8f2bcc539.png)

基于这种 granule 组织方式，ClickHouse 可以对带索引列过滤的查询应用不同的裁剪技术，跳过整个 granule：

#### ① 主索引 {#primary-index}

[主索引](https://clickhouse.com/docs/primary-indexes)（①）存储每个 granule 中主键列的第一个值，使得在读取之前就能根据主键上的过滤条件跳过整个 granule。

例如对 `WHERE C1 > 60`，g1 和 g2 会被索引裁掉，因此只读取剩下的数据。

#### ② 轻量投影 {#lightweight-projections}

对于不在主键中的列上的过滤，例如 `WHERE C2 > 900`，ClickHouse 可以使用[轻量投影](https://clickhouse.com/blog/projections-secondary-indices)——它存储排好序的投影键（C2）值加上 `_part_offset` 值，并提供自己的主索引（②），从而对投影键上的过滤条件跳过 granule。

#### ③ minmax 索引 {#minmax-indexes}

然而即便是轻量投影，仍然会在磁盘上复制一份投影键列的值。

如果被过滤的列（比如 C3）与主键顺序**相关**，ClickHouse 可以改用 minmax 索引而不是投影来裁剪 granule。

在上图中，minmax 索引（③）记录了每个 granule 中 C3 的最小值和最大值。

对 `WHERE C3 > 600` 这样的过滤，g1–g3 可以跳过，因为它们的最大值低于 600，因此只需读取 g4。

同一份 minmax 元数据也能[加速 Top-N 查询](https://clickhouse.com/blog/clickhouse-top-n-queries-granule-level-data-skipping)，比如
`SELECT * FROM T ORDER BY C3 DESC LIMIT 3`，让 ClickHouse 跳过不可能影响结果的 granule。

> 💡 **译注**：三种机制的选取顺序本质上是「代价从低到高」：主索引零额外存储、必然存在；minmax 索引只多一行元数据、但只在被过滤列与排序键**相关**时才有选择性；轻量投影要复制排序键列，但适用面最广。反过来说，如果被过滤列与主键完全无关（比如随机分布的 UUID），minmax 记录的区间几乎是满量程，跳不掉任何 granule——这时建 minmax 只有写入开销、没有查询收益，得换投影。

### 自动启用 minmax 索引 {#automatically-enabling-minmax-indexes}

正因为 minmax 索引这么有用，ClickHouse 提供了简单的方式为**整类列**自动启用它们，而不必逐列定义。

25.1 版本[引入](https://clickhouse.com/blog/clickhouse-release-25-01#minmax-indices-at-the-table-level)了 MergeTree 表设置：

• `add_minmax_index_for_numeric_columns`
• `add_minmax_index_for_string_columns`

26.2 版本把它扩展到时间类型列（`Date` / `DateTime` / `Time` 类型），新增设置：

• `add_minmax_index_for_temporal_columns`

举例：

```sql
CREATE TABLE pageviews (
  event_time DateTime,
  ...
)
SETTINGS add_minmax_index_for_temporal_columns = 1;
```

由于 `event_time` 是时间类型列，启用该设置后 ClickHouse 会自动为它创建 minmax 索引，不需要显式的索引定义。

这种方法有几个好处：

* 不必思考哪些列应该有 minmax 索引
* 不必逐列手动定义索引
* minmax 索引很紧凑，且只在查询过滤对应列时才加载，因此开销很小，需要时却能显著加速查询

## 基于时间的一次性密码（TOTP） {#time-based-one-time-passwords}

### 由 Denis Kamenskii、Vladimir Cherkasov 贡献

现在你可以在 clickhouse-client 里用 Google Authenticator、1Password、Okta 等工具做安全的交互式认证了。

首先需要生成一个 TOTP 兼容的密钥：

```bash
base32 -w32 < /dev/urandom | head -1
```

```shell
5RN2JMUDXJARFMPUYKXGH3N35DPGRCSU
```

然后可以用它生成二维码，供认证器 App 扫描：

```bash
qrencode -t ansiutf8 'otpauth://totp/ClickHouse?issuer=ClickHouse&secret=5RN2JMUDXJARFMPUYKXGH3N35DPGRCSU'
```

这会生成一个可以用认证器 App 扫描的二维码。

接下来在 ClickHouse 中配置用户：

*config.d/users.yaml*

```yaml
users:
    totp_user:
        password_sha256_hex: 1464acd6765f91fccd3f5bf4f14ebb7ca69f53af91b0a5790c2bba9d8819417b
        time_based_one_time_password:
            secret: 5RN2JMUDXJARFMPUYKXGH3N35DPGRCSU
            period: 30
            digits: 6
            algorithm: SHA1
        networks:
            ip: '::/0'
        profile: default
        quota: default
```

然后就可以用刚创建的用户连接 ClickHouse：

```shell
./clickhouse client --user totp_user
```

系统会先提示输入密码，然后要求输入认证器 App 里的 TOTP 验证码。

## 总结

- **`input_format_max_block_wait_ms` 是流式摄取的转折点**：它把「刷盘触发条件」从纯数据量扩展出时间维度。必须把 `min_insert_block_size_rows` 和 `min_insert_block_size_bytes` 一起置 0，否则行数/字节下限仍会优先拦住；同时 `input_format_connection_handling = 1` 不能漏，它决定连接中断时缓冲区数据是被处理还是被丢掉。
- **RIGHT/FULL OUTER JOIN 的 3.2 倍来自「补未匹配行」这一步并行化**：右表在建哈希表时就被消费掉了，未匹配行必须事后回扫，此前是单线程，现在每桶一线程。注意 `Processed rows` 从 2 亿变成 3 亿——这是并行补出阶段被计入统计，不是退步，但别拿它对比旧版本的读放大。
- **文本索引和 QBit 转正式版是关键信号**：文本索引自 2022 年起开发、走了 25.9 实验和 25.12 beta 两个阶段；两者现在都可以进生产 schema，不必再顾忌实验特性开关。
- **ClickStack 嵌入二进制改变了上手路径**：不用 Docker、不用托管版，打开 `localhost:8123` 就能用。但嵌入式 UI 与完整的 ClickStack 采集链路（OpenTelemetry Collector、schema）仍是两件事，数据得先有。
- **minmax 索引自动化的适用边界**：`add_minmax_index_for_temporal_columns` 只对时间类型列生效，收益前提是被过滤列与排序键相关。对与主键无关的高基数列，minmax 只会增加写入成本。
- **`primes` 是函数也是教学工具**：前 10 亿个素数约 36 秒、峰值内存仅 348 KiB，说明它是流式生成而非物化；用它验证数值计算和近似公式（如 π 的欧拉乘积）比造测试数据方便。
