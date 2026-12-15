# ClickHouse 23.9 版本发布

> 原文标题：ClickHouse Release 23.9
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-09
> 发布日期：2023-10-24
> 原文作者：ClickHouse

---

## 核心要点

- 23.9 包含 **20 个新功能、19 项性能优化、55 个 bug 修复**，四个精选特性分别是 JSON 类型推断、GCD 编解码器、SSH 密钥认证和 Workload scheduling 的基础框架。
- **JSON 类型推断**：`s3()` 等表函数现在能直接从样本推断出嵌套 `Tuple` schema，不必再手写一长串列定义；推断默认只读前 **25k 行或 32 MB**（取较小者）。
- 推断出的 schema **不是最优 schema**——所有列都是 `Nullable`、`timestamp` 甚至会被推成 `String`，官方仍建议手写 schema 以优化类型与 codec。
- **GCD 编解码器**按块计算所有值的最大公约数，把 `Decimal(76, 38)` 的 `bid`/`ask` 压缩后体积从 23.56 GiB 降到 14.47 GiB（**-38%**），配上合适的精度则进一步降到 9.77 GiB。
- **SSH 密钥认证**：既可在 `users.d/*.yaml` 里配 `ssh_keys`，也可用 `CREATE USER ... IDENTIFIED WITH ssh_key`，客户端用 `--ssh-key-file` 指定私钥。
- **Workload scheduling** 目前只实现远程磁盘 I/O 的调度，但已搭好可扩展的框架，查询用 `SETTINGS workload = '...'` 归入某个负载组。

## 导读

这是 ClickHouse 23.9 的发布说明。四个特性各自解决一类具体摩擦：JSON schema 手写太繁琐（类型推断）、Decimal 高精度存储浪费空间（GCD 编解码器）、多集群登录密码难管（SSH 密钥认证）、长查询会挤占关键业务（Workload scheduling）。文章对每一处限制都讲得比较坦白——JSON 推断有「样本必须覆盖所有列」「同一路径类型必须一致」两条硬约束，GCD 只在精度虚高时才有价值，SSH 认证暂时不支持 Cloud，Workload scheduling 还只是地基。读完你能判断这几项能力现在该不该用、用了会遇到什么边界。

---

## 发布摘要

20 个新功能。

19 项性能优化。

55 个 bug 修复。

下面只是精选特性中的一小部分……但这次发布还涵盖仅在空表时才允许 drop 表、JSON 格式自动探测、长列名支持、数值转 datetime 的改进、非常量时区、备份日志的改进、更多 MySQL 兼容性、生成临时凭据的能力、`INFILE` 子句的并行读取、对 Tableau online 的支持，以及更多更多。

## 新贡献者

和往常一样，特别欢迎所有在 23.9 中首次贡献代码的人！ClickHouse 的流行很大程度上归功于社区的努力。看着社区成长，总是让人心存敬畏。

如果你在这里看到了自己的名字，请联系我们……当然，我们也会在 Twitter 等地方找到你。

*Alexander van Olst, Christian Clauss, CuiShuoGuo, Fern, George Gamezardashvili, Julia Kartseva, LaurieLY, Leonardo Maciel, Max Kainov, Petr Vasilev, Roman G, Tiakon, Tim Windelschmidt, Tomas Barton, Yinzheng-Sun, bakam412, priera, seshWCS, slvrtrn, wangtao.2077, xuzifu666, yur3k, Александр Нам.*

<iframe width="768" height="432" src="https://www.youtube.com/embed/yS8YU-rBpMM?si=lsNWYxzGK0To9z9n" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## JSON 类型推断
#### 由 Pavel Kruglov 贡献

ClickHouse 里的 JSON 什么时候生产可用？

是的，我们经常听到这个问题。没有这个问题，社区电话会议就不完整了！我们会继续推进这个特性，并且在 ClickHouse 内部已经把它列为优先事项，但我们也相信，用户往往并不需要它最终会提供的全部能力与灵活性。本着「先解决大多数需求」的精神，我们很高兴推出 JSON 的类型推断。

这个特性明确面向「JSON 结构良好、可预测」的用户。它允许从结构化数据中推断出嵌套 schema，从而省去用户手动定义的工作。虽然它带来一些约束，但它加快了上手体验。

例如，看下面这份 PyPI 数据。这份数据来自 BigQuery，在那里作为公开数据集托管，每一行代表全世界任意一次 Python 包下载（我们在[之前的文章](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part2)里用过它）。如下所示，这里的 schema 有多个层级：

![pypi_schema.png](https://clickhouse.com/uploads/pypi_schema_0f126e085c.png)

我们已经把这份数据的一个样本导出到了 GCS bucket。在 23.9 之前，ClickHouse 用户必须定义 schema 才能查询这份数据。如下所示，这相当繁琐：

```sql
SELECT
	file.version,
	count() AS c
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/sample/*.json.gz', 'NOSIGN', 'JSONEachRow', 'timestamp DateTime64(9), country_code String, url String, project String, file Tuple(filename String, project String, type String, version String), details\tTuple(cpu String, distro Tuple(id String, libc Tuple(lib String, version String), name String, version String), implementation Tuple(name String, version String), installer Tuple(name String, version String), openssl_version String, python String, rustc_version String, setuptools_version String, system Tuple(name String, release String)), tls_protocol String, tls_cipher String')
WHERE project = 'requests'
GROUP BY file.version
ORDER BY c DESC
LIMIT 5

┌─file.version─┬──────c─┐
│ 2.31.0   	│ 268665 │
│ 2.27.1   	│  29931 │
│ 2.26.0   	│  11244 │
│ 2.25.1   	│  10081 │
│ 2.28.2   	│   8686 │
└──────────────┴────────┘

5 rows in set. Elapsed: 21.876 sec. Processed 26.42 million rows, 295.28 MB (1.21 million rows/s., 13.50 MB/s.)
Peak memory usage: 98.80 MiB.
```

更进一步说，过去也无法从这份数据的样本直接建表并依赖 schema 推断。用户必须先手动定义表 schema，才能导入数据。

对于打算长期保留数据、构建生产服务的用户来说，这个开销是可以接受的。但对新用户，或者只想做即席分析的人，它就是一道使用门槛，带来了不必要的摩擦。从 23.9 起，体验被简化了，ClickHouse 可以推断 schema：

```sql
DESCRIBE TABLE s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/sample/*.json.gz')
FORMAT TSV

timestamp    Nullable(DateTime64(9))
country_code    Nullable(String)
url    Nullable(String)
project    Nullable(String)
file    Tuple(filename Nullable(String), project Nullable(String), type Nullable(String), version Nullable(String))
details    Tuple(cpu Nullable(String), distro Tuple(id Nullable(String), libc Tuple(lib Nullable(String), version Nullable(String)), name Nullable(String), version Nullable(String)), implementation Tuple(name Nullable(String), version Nullable(String)), installer Tuple(name Nullable(String), version Nullable(String)), openssl_version Nullable(String), python Nullable(String), rustc_version Nullable(String), setuptools_version Nullable(String), system Tuple(name Nullable(String), release Nullable(String)))
tls_protocol    Nullable(String)
tls_cipher    Nullable(String)

8 rows in set. Elapsed: 0.220 sec.
```

如果对推断出的 schema 满意，我们就可以直接跑下面这个查询，找出 `requests` 库最受欢迎的版本：

```sql
SELECT
	file.version,
	count() AS c
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/sample/*.json.gz')
WHERE project = 'requests'
GROUP BY file.version
ORDER BY c DESC
LIMIT 5

┌─file.version─┬──────c─┐
│ 2.31.0   	│ 268665 │
│ 2.27.1   	│  29931 │
│ 2.26.0   	│  11244 │
│ 2.25.1   	│  10081 │
│ 2.28.2   	│   8686 │
└──────────────┴────────┘

5 rows in set. Elapsed: 4.306 sec. Processed 26.46 million rows, 295.80 MB (6.14 million rows/s., 68.69 MB/s.)
Peak memory usage: 487.79 MiB.
```

这也可以用来定义表：

```sql
CREATE TABLE pypi
ENGINE = MergeTree
ORDER BY (project, timestamp) EMPTY AS
SELECT *
FROM s3('https://storage.googleapis.com/clickhouse_public_datasets/pypi/sample/*.json.gz') SETTINGS schema_inference_make_columns_nullable = 0

SHOW CREATE TABLE pypi FORMAT Vertical

CREATE TABLE default.pypi
(
	`timestamp` String,
	`country_code` String,
	`url` String,
	`project` String,
	`file` Tuple(filename String, project String, type String, version String),
	`details` Tuple(cpu String, distro Tuple(id String, libc Tuple(lib String, version String), name String, version String), implementation Tuple(name String, version String), installer Tuple(name String, version String), openssl_version String, python String, rustc_version String, setuptools_version String, system Tuple(name String, release String)),
	`tls_protocol` String,
	`tls_cipher` String
)
ENGINE = MergeTree
ORDER BY (project, timestamp)
SETTINGS index_granularity = 8192
```

注意结构被自动推断为嵌套的 `Tuple`。这种 schema 推断并不会产出经过优化的 schema。我们建议用户仍然手动定义 schema 以[优化类型与 codec 以获得最佳性能](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)，把推断出的 schema 当作第一版草稿，或者仅用于即席分析。

**那么，与 JSON 类型相比，这个方案有哪些限制？**

首先，上面这种做法要求用于推断 schema 的数据样本里出现所有列。默认情况下，ClickHouse 会读取数据的前 [25000 行](https://clickhouse.com/docs/en/operations/settings/formats#input_format_max_rows_to_read_for_schema_inference)或 [32MB](https://clickhouse.com/docs/en/operations/settings/formats#input_format_max_bytes_to_read_for_schema_inference)（取较小者）来确定列。在推断阶段，结构不需要一致，行也不必包含所有列。例如，假设我们有下面这些消息：

```json
{"a" : 1, "obj" : {"x" : 1}}
{"b" : 2, "obj" : {"y" : 2}}
```

如果我们让 ClickHouse 描述一个可能的表结构，它会把 `a` 和 `b` 都作为候选列加进去。

```sql
DESCRIBE TABLE format(JSONEachRow, '{"a" : 1, "obj" : {"x" : 1}}, {"b" : 2, "obj" : {"y" : 2}}')
FORMAT TSV
a    Nullable(Int64)
obj    Tuple(x Nullable(Int64), y Nullable(Int64))
b    Nullable(Int64)
```

然而，在这个样本之后才出现的新列，在后续导入时会被忽略，也就是说 schema 不会被更新。查询也无法引用样本中没有出现的列。

其次，列的类型必须一致。换句话说，同一条 JSON 路径上出现不同类型是不被支持的。例如下面这样是无效的：

```json
{"a" : 42}
{"a" : [1,2,3]}
```

我们理解部分用户的数据高度动态，无法绕过这些限制。因此，JSON 类型……

<iframe  width="768" height="432" src="https://www.youtube.com/embed/gCg5ISOujtc?si=zwfjGZnWFVNRrq4_" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## GCD 编解码器——更好的压缩
#### 由 Alexander Nam 贡献

在 23.9 中，我们新增了一个编解码器：GCD。它基于最大公约数（Greatest Common Divisor）算法，对于存放在「配置精度远高于实际需要」的列中的 Decimal 值，能显著提升压缩效果。当一列中的数值很大（例如 1201000000）且按较大步长变化（例如从 1201000000 变成 1203000000）时，这个编解码器同样有帮助。数值大小与分布相近的整数也能从 GCD 中受益，例如纳秒精度的 timestamp（`UInt64`），以及相对「稀疏」的日志消息（例如每 100 毫秒一条）。

这个编解码器的思路很简单。在 block 级别上，我们为列值计算 GCD（GCD 也会被持久化），用它去除这些值。通过缩小数值的量级，我们为其他编解码器（例如 Delta）创造了更多机会。即便是 LZ4 和 ZSTD 这种通用算法，也能从取值范围的收窄中受益。查询时，利用存储的 GCD 值，一次简单的乘法就能还原出原始值。

![gcd_codec.png](https://clickhouse.com/uploads/gcd_codec_6e8dbff70a.png)

例如，取上图中的第一行。初始值是 1,201,000,000，存储为 1,201，GCD 为 1,000,000。查询时把 1,201 乘以 1,000,000，就还原成 1,201,000,000。

缩小数值量级还有一个附带好处：为 Delta 之类的其他编解码器创造更多进一步压缩的机会。即便是 LZ4 和 ZSTD 这类通用算法，也能从取值范围的收窄中受益。

为了展示 GCD 编解码器的潜在收益，我们使用下面这份 [110 亿行以上的外汇数据集](https://clickhouse.com/blog/getting-data-into-clickhouse-part-3-s3)。它包含两个 Decimal 列，`bid` 和 `ask`，我们针对以下几种表配置评估 GCD 编解码器对压缩的影响：

* `forex_v1` - `Decimal(76, 38) CODEC(ZSTD)` - 这里的精度与 scale 远超实际需要，导致 `bid` 和 `ask` 以比所需更大的整数表示存储。应用 ZSTD 压缩。
* `forex_v2` - `Decimal(76, 38) CODEC(GCD, ZSTD)` - 与上面相同，但在 ZSTD 压缩之前应用 GCD 编解码器。
* `forex_v3` - `Decimal(11, 5) CODEC(ZSTD)` - 该数值的最优（最小）精度与 scale。应用 ZSTD 压缩。
* `forex_v4` - `Decimal(11, 5) CODEC(GCD, ZSTD)` - 使用最优精度与 scale，并应用 GCD 编解码器和 ZSTD。

*所有场景均为 ZSTD(1)。*

注意：在内部，Decimal 数字以普通有符号整数存储，[精度决定所需的位数](https://clickhouse.com/docs/en/sql-reference/data-types/decimal#parameters)。

示例表的 schema 与数据加载如下：

```sql
CREATE TABLE forex
(
	`datetime` DateTime64(3),
	`bid` Decimal(11, 5) CODEC(ZSTD(1)),
	`ask` Decimal(11, 5) CODEC(ZSTD(1)),
	`base` LowCardinality(String),
	`quote` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (base, quote, datetime)

INSERT INTO forex
SELECT *
FROM s3Cluster('default', 'https://datasets-documentation.s3.eu-west-3.amazonaws.com/forex/csv/year_month/*.csv.zst', 'CSVWithNames')
SETTINGS min_insert_block_size_rows = 10000000, min_insert_block_size_bytes = 0, parts_to_throw_insert = 50000, max_insert_threads = 30, parallel_distributed_insert_select = 2
```

我们可以用下面的查询检查每种表配置下 `bid` 和 `ask` 列的压缩情况：

```sql
SELECT
	table,
	name,
	any(compression_codec) AS codec,
	any(type) AS type,
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE (table LIKE 'forex%') AND (name IN ['bid', 'ask'])
GROUP BY
	table,
	name
ORDER BY
	table ASC,
	name DESC

┌─table────┬─name─┬─codec───────────────┬─type───────────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ forex_v1 │ bid  │ CODEC(ZSTD(1))  	│ DECIMAL(76, 38)│ 23.56 GiB   	   │ 345.16 GiB    	   │ 14.65 │
│ forex_v1 │ ask  │ CODEC(ZSTD(1))  	│ DECIMAL(76, 38)│ 23.61 GiB   	   │ 345.16 GiB    	   │ 14.62 │
│ forex_v2 │ bid  │ CODEC(GCD, ZSTD(1)) │ DECIMAL(76, 38)│ 14.47 GiB   	   │ 345.16 GiB    	   │ 23.86 │
│ forex_v2 │ ask  │ CODEC(GCD, ZSTD(1)) │ DECIMAL(76, 38)│ 14.47 GiB   	   │ 345.16 GiB    	   │ 23.85 │
│ forex_v3 │ bid  │ CODEC(ZSTD(1))  	│ DECIMAL(11, 5) │ 11.99 GiB   	   │ 86.29 GiB     	   │   7.2 │
│ forex_v3 │ ask  │ CODEC(ZSTD(1))  	│ DECIMAL(11, 5) │ 12.00 GiB   	   │ 86.29 GiB     	   │  7.19 │
│ forex_v4 │ bid  │ CODEC(GCD, ZSTD(1)) │ DECIMAL(11, 5) │ 9.77 GiB    	   │ 86.29 GiB     	   │  8.83 │
│ forex_v4 │ ask  │ CODEC(GCD, ZSTD(1)) │ DECIMAL(11, 5) │ 9.78 GiB    	   │ 86.29 GiB     	   │  8.83 │
└──────────┴──────┴─────────────────────┴────────────────┴─────────────────┴───────────────────┴───────┘
```

很明显，用虚高的精度和 scale 定义列，会对压缩后与压缩前的大小产生显著影响：`forex_v1` 占用 `23.56 GiB`，几乎是其他配置中最近的两倍。GCD 不会影响压缩前大小，但它把压缩后大小降低了 38%，降到 `14.47GiB`。因此，在使用精度高于必要值的场景里，GCD 是有用的。

这些结果同时也说明，指定正确的精度与 scale 能带来戏剧性的改进：`forex_v3` 只占 `12 Gib`。压缩前大小的缩减（只有原来的 `1/4`）更可预测，因为每个值使用的位数从 `256` 降到 `64`。

最后，即使在精度与 scale 已经优化的情况下，GCD 编解码器在这里仍提供了可观的压缩改进——我们把列的压缩后大小又降低了近 20%，降到 9.8GiB。

希望这展示了 GCD 编解码器的潜力。如果你觉得它有用，或者因此省下了空间，欢迎告诉我们！

> 💡 **译注**：为什么 GCD 能起作用？因为 `Decimal(76, 38)` 在内部是 256 位整数，而实际价格 `1.20100000` 全部是 0.00001 的整数倍——除以这个公约数之后就只剩几百、几千这种小整数，高位全是零。ZSTD 处理不了「高位为零但每个值都不同」的模式，它看到的是 32 字节的随机低位；而缩小量级之后，值的种类变少、差值变小，Delta 和 ZSTD 才有东西可抓。这也解释了文章为什么强调「精度虚高」才是 GCD 的主场：精度合适时（`Decimal(11, 5)`）本身已经很小，GCD 的增益就从 38% 掉到不足 20%，但依然为正，因为价格本身的尾数仍高度重复。

{{< figure src="/images/posts/clickhouse/blog-0316-clickhouse-release-23-09/01-flow.svg" caption="GCD 编解码器的写入与读取路径：block 内先求全体值的最大公约数，用它对每个值做整除再交给下游编码器，查询时用持久化的 GCD 一次乘法还原原始值。" >}}

<iframe  width="768" height="432" src="https://www.youtube.com/embed/vaY5LQ7a_Dk?si=f358-wThw-rbrgoQ" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## 用 SSH 密钥做简单认证
#### 由 George Gamezardashvili 贡献

需要登录许多 ClickHouse 集群、每次都要用不同密码的数据工程师和 DBA 应该会喜欢这个特性。ClickHouse 现在支持通过 SSH 密钥进行认证，只需把用户的公钥加到 ClickHouse 配置文件中即可。

```yaml
$ cat users.d/alexey.yaml

users:
  alexey:
	ssh_keys:
  	ssh_key:
    	type: ssh-rsa
    	# cat ~/.ssh/id_rsa.pub
    	base64_key: 'AAAAB3NzaC1yc2EAAAABIwAAAQEAoZiwf7tVzIXGW26cuqnu...'
```

或者通过 DDL：

```sql
CREATE USER alexey IDENTIFIED WITH ssh_key BY KEY 'AAAAB3NzaC1yc2EAAAABIwAAAQEAoZiwf7tVzIXGW26cuqnu...' TYPE 'ssh-rsa'
```

连接 ClickHouse 服务器时，用户不再提供密码，而是指定自己私钥的路径。

```bash
$ clickhouse-client --ssh-key-file ~/.ssh/id_rsa --user alexey
```

每次都要提供 SSH 密钥路径对某些用户来说可能很烦，尤其是需要连接多台服务器的时候。别忘了你还可以通过配置文件来配置客户端设置，该文件位于你的主目录，即 `~/.clickhouse-client/config.xml`。上面的设置可以这样配置：

```xml
<?xml version="1.0" ?>
<config>
    <secure>1</secure>
    <host>default_host</host>
    <openSSL>
   	 <client>
   		 <loadDefaultCAFile>true</loadDefaultCAFile>
   		 <cacheSessions>true</cacheSessions>
   		 <disableProtocols>sslv2,sslv3</disableProtocols>
   		 <preferServerCiphers>true</preferServerCiphers>
   		 <invalidCertificateHandler>
   			 <name>RejectCertificateHandler</name>
   		 </invalidCertificateHandler>
   	 </client>
    </openSSL>
    <prompt_by_server_display_name>
   	 <default>{display_name} :) </default>
    </prompt_by_server_display_name>
	<!--Specify private SSH key-->
	<user>alexey</user>
	<ssh-key-file>~/.ssh/id_rsa</ssh-key-file>
</config>
```

只要你的公钥已经分发到 ClickHouse 实例的配置里，就可以连接而无需指定公钥位置。

```bash
clickhouse-client --host <optional_host_if_not_default>
```

注意：使用 SSH 密钥时会提示输入 passphrase。可以交互式输入，也可以通过参数 `--ssh-key-passphrase` 配置。

对于我们的 Cloud 用户，我们正在尽快让它可用。

<iframe  width="768" height="432" src="https://www.youtube.com/embed/Rhe-kUyrFUE?si=9YN4GlxBViShILUq" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## Workload scheduling——更大图景的地基
#### 由 Sergei Trifonov 贡献

ClickHouse 最受期待的特性之一，是隔离查询工作负载的能力。更具体地说，用户经常需要为一组查询定义资源限制，目的是把它们的冲击降到最小。目标通常是确保这些查询不影响其他关键业务的查询。

例如，一个 ClickHouse 管理员可能需要跑一个大查询，它预计会消耗大量资源，并且要跑上几分钟甚至几小时。在这个查询执行期间，ClickHouse 必须继续为关键业务应用提供快速查询服务。理想情况下，这个长查询的执行方式不应该影响到那些小而关键的快速查询。

虽然用 ClickHouse 的[内存配额](https://clickhouse.com/docs/en/operations/settings/memory-overcommit)和[CPU 限制](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#concurrent_threads_soft_limit_num)可以部分实现，但我们承认目前的实现还不够容易。此外也没有办法限制磁盘 I/O 这类共享资源的使用。

因此我们很高兴地宣布 Workload scheduling 的基础。

这个特性的初始实现聚焦于调度远程磁盘 I/O，但它包含了框架与基础，后续其他资源可以加进来。

负载（workload）创建之后，查询就可以通过 `workload` SETTING 被调度，例如：

```sql
SELECT count() FROM my_table WHERE value = 42 SETTINGS workload = 'long_running_limited'
SELECT count() FROM my_table WHERE value = 42 SETTINGS workload = 'priority'
```

关于如何配置 workload 调度的完整细节，请参阅[文档](https://clickhouse.com/docs/en/operations/workload-scheduling)。


---

## 总结

- **JSON 类型推断降低了即席分析的起步成本，但不该当作生产 schema**：推断结果全是 `Nullable`、`timestamp` 会被推成 `String`，类型与 codec 都没有优化；官方建议用手写 schema。
- **推断只看前 25k 行或 32 MB**：样本里没出现的列在导入时会被忽略、schema 不会更新；同一条 JSON 路径上类型不一致（数字 vs 数组）也无法推断，这正是 JSON 类型仍然必要的场景。
- **GCD 编解码器的收益取决于「精度虚高」的程度**：`Decimal(76, 38)` 上压缩后体积降 38%，精度调优后仍能再降近 20%，但压缩前大小完全不变，所以它是压缩层的优化，不是类型层的替代。
- **正确设置精度与 scale 永远优先于换编解码器**：`forex_v3` 仅靠 `Decimal(11, 5)` 就从 `23.56 GiB` 降到 `11.99 GiB`，比 GCD 的贡献更大。
- **SSH 密钥认证适合人多集群多的团队**：可以写进 `users.d/*.yaml` 或直接用 `CREATE USER ... IDENTIFIED WITH ssh_key`，客户端私钥路径既能命令行传也能写进 `~/.clickhouse-client/config.xml`；Cloud 侧尚未开放。
- **Workload scheduling 目前只是地基**：只调度远程磁盘 I/O，内存与 CPU 仍需靠配额和 `concurrent_threads_soft_limit_num` 这类既有手段。

一句话概括：23.9 的四项特性都在削减「不必要的成本」——不必要的 schema 手写、不必要的存储位数、不必要的密码、不必要的资源争抢。
