# ClickHouse 23.5 版本发布

> 原文标题：ClickHouse Release 23.5
> 原文链接：https://clickhouse.com/blog/clickhouse-release-23-05
> 发布日期：2023-06-21
> 原文作者：ClickHouse

---

## 核心要点

- 23.5 包含 **29 个新功能、22 项性能优化、85 个 bug 修复**，是这三个版本里修复数量最多的一版，也有一批特性在本版转正或默认开启。
- 新增 `azureBlobStorage` 表函数与 `AzureBlobStorage` 表引擎，可直接查询/写入 Azure Blob Storage 中的各种格式文件；集群版 `azureBlobStorageCluster` 仍在开发中。
- 新增内置工具 **`keeper-client`**，替代 `nc` / `zkCli.sh` 来检视 ClickHouse Keeper，支持 `--query` 参数以便脚本化。
- Parquet 读取默认改为**乱序读**，并移除了并行读路径上的互斥锁；同一查询从 0.367 秒降到 0.240 秒。需要旧行为可设 `input_format_parquet_preserve_order = true`。
- `INTO OUTFILE` 写出 Parquet 时的超大 row group 问题已修复，可以放心用 `INTO OUTFILE` 而不是重定向 `SELECT FORMAT Parquet`。
- 多项能力转正/默认开启：地理数据类型（Point、Ring、Polygon、MultiPolygon）与 geo 函数、磁盘上的压缩 marks 与索引、以及 **Query Results Cache**。

## 导读

这篇文章是 ClickHouse 23.5 的发布说明，先给出功能计数，再挑出四个重点展开：Azure Blob Storage 集成、Keeper 客户端、Parquet 读取性能、以及一批「从实验转生产」的能力。文中每个特性都配了可直接复跑的例子——从英国房价数据集在 Azure 上的查询，到用 docker compose 起三节点 Keeper 再用 `keeper-client` 连进去。读者读完能知道哪些开关现在可以默认打开、哪些参数需要为兼容旧行为而显式设置，以及 Parquet 相关的写入建议已经发生了怎样的反转。

---

发布列车继续向前。

我们非常高兴分享 23.5 中一大波出色的特性。

另外，23.6 的发布日期已经确定，请立即注册，参加 6 月 29 日上午 9:00（PDT）/ 下午 6:00（CEST）的社区电话会议。

## 发布摘要

29 个新功能。
22 项性能优化。
85 个 bug 修复。

下面只是精选特性的一个小子集。但值得一提的是，有若干特性现在已可用于生产，或已默认开启。你可以在本文末尾找到它们。

<iframe width="768" height="432" src="https://www.youtube.com/embed/o8Gj1ClU71M" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>

## Azure 表函数（Alexander Sapin、Smita Kulkarni）

有经验的 ClickHouse 用户对 [s3](https://clickhouse.com/docs/en/sql-reference/table-functions/s3) 和 [gcs](https://clickhouse.com/docs/en/sql-reference/table-functions/gcs) 函数应该不陌生。从实现角度看这两个函数几乎一样，后者是最近才加入的，目的只是让想查询 Google GCS 的用户更直觉一些。两者都允许用户查询托管在基于 s3 的 blob 存储上的文件，既可以[就地查询，也可以作为数据源](https://clickhouse.com/blog/getting-data-into-clickhouse-part-3-s3)插入到 ClickHouse 的 MergeTree 表。

GCS 与 S3 几乎[完全可互操作](https://cloud.google.com/storage/docs/interoperability)，而 Azure 对应的 blob 存储服务则与 S3 规范有些差异，[需要显著更多的工作](https://github.com/ClickHouse/ClickHouse/pull/50604)。

在 23.5 中，我们很高兴宣布 [azureBlobStorage](https://clickhouse.com/docs/en/sql-reference/table-functions/azureBlobStorage) 表函数可用，用于查询 Azure Blob Storage。用户现在可以查询 Azure Blob Storage 中任意[受支持的格式](https://clickhouse.com/docs/en/sql-reference/formats)的文件。这个函数的参数与 S3、GCS 函数略有不同，但提供相似的能力。注意下面我们需要指定连接字符串、容器和 blob 路径，以对齐 [Azure Blob 存储的概念](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blobs-introduction#blob-storage-resources)。在下面的示例中，我们查询[英国成交价数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)。

```sql
SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM azureBlobStorage('https://clickhousepublicdatasets.blob.core.windows.net/', 'ukpricepaid', 'uk_price_paid_*.parquet', 'clickhousepublicdatasets', '<key>')
GROUP BY year
ORDER BY year ASC

┌─year─┬──price─┬─bar(round(avg(price)), 0, 1000000, 80)─┐
│ 1995 │  67938 │ █████▍                             	│
│ 1996 │  71513 │ █████▋                             	│
│ 1997 │  78543 │ ██████▎                            	│
│ 1998 │  85443 │ ██████▊                            	│
│ 1999 │  96041 │ ███████▋                           	│
│ 2000 │ 107493 │ ████████▌                          	│
│ 2001 │ 118893 │ █████████▌                         	│
│ 2002 │ 137958 │ ███████████                        	│
│ 2003 │ 155894 │ ████████████▍                      	│
│ 2004 │ 178891 │ ██████████████▎                    	│
│ 2005 │ 189362 │ ███████████████▏                   	│
│ 2006 │ 203535 │ ████████████████▎                  	│
│ 2007 │ 219376 │ █████████████████▌                 	│
│ 2008 │ 217044 │ █████████████████▎                 	│
│ 2009 │ 213424 │ █████████████████                  	│
│ 2010 │ 236115 │ ██████████████████▉                	│
│ 2011 │ 232807 │ ██████████████████▌                	│
│ 2012 │ 238384 │ ███████████████████                	│
│ 2013 │ 256926 │ ████████████████████▌              	│
│ 2014 │ 280027 │ ██████████████████████▍            	│
│ 2015 │ 297287 │ ███████████████████████▊           	│
│ 2016 │ 313551 │ █████████████████████████          	│
│ 2017 │ 346516 │ ███████████████████████████▋       	│
│ 2018 │ 351101 │ ████████████████████████████       	│
│ 2019 │ 352923 │ ████████████████████████████▏      	│
│ 2020 │ 377673 │ ██████████████████████████████▏    	│
│ 2021 │ 383795 │ ██████████████████████████████▋    	│
│ 2022 │ 397233 │ ███████████████████████████████▊   	│
│ 2023 │ 358654 │ ████████████████████████████▋      	│
└──────┴────────┴────────────────────────────────────────┘

29 rows in set. Elapsed: 9.710 sec. Processed 28.28 million rows, 226.21 MB (2.91 million rows/s., 23.30 MB/s.)
```

对任何表函数来说，往往都有必要再暴露一个等价的表引擎，用于「像普通表一样查询某个数据源」的场景。如下所示，这能简化后续查询：

```sql
CREATE TABLE uk_price_paid_azure
ENGINE = AzureBlobStorage('https://clickhousepublicdatasets.blob.core.windows.net/', 'ukpricepaid', 'uk_price_paid_*.parquet', 'clickhousepublicdatasets', '<key>')

SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM uk_price_paid_azure
GROUP BY year
ORDER BY year ASC

┌─year─┬──price─┬─bar(round(avg(price)), 0, 1000000, 80)─┐
│ 1995 │  67938 │ █████▍                             	│
│ 1996 │  71513 │ █████▋                             	│
│ 1997 │  78543 │ ██████▎                            	│

29 rows in set. Elapsed: 4.007 sec. Processed 28.28 million rows, 226.21 MB (7.06 million rows/s., 56.46 MB/s.)
```

与 S3、GCS 函数类似，我们也可以用这些函数把 ClickHouse 数据写入 Azure Blob 存储容器，从而支持导出和反向 ETL 场景。

```sql
INSERT INTO FUNCTION azureBlobStorage('https://clickhousepublicdatasets.blob.core.windows.net/', 'ukpricepaid', 'uk_price_paid_{_partition_id}.parquet', 'clickhousepublicdatasets', '<key>') PARTITION BY toYear(date) SELECT * FROM uk_price_paid;
```

在上面的示例中，我们用 `PARTITION BY` 子句和 `toYear` 函数，为每个年份创建一个 Parquet 文件。

希望这个函数能帮用户启动新的项目。上述函数有一个限制：它只在接收节点上执行，因此能分配给查询的算力有限。为解决这一点，我们正在积极开发 [azureBlobStorageCluster](https://github.com/ClickHouse/ClickHouse/pull/50795) 函数。它在概念上等价于 [s3Cluster](https://clickhouse.com/docs/en/sql-reference/table-functions/s3Cluster)（后者通过利用 glob 模式，把 S3 桶中文件的处理分布到整个集群）。请期待更新（并参加版本网络研讨会）！

我们要感谢 Jakub Kuklis，他在 2021 年贡献了与 Azure 的 VFS 层集成，Kseniia Sumarokova 提供了评审与支持。

> 💡 **译注**：为什么表函数和表引擎要成对提供、而不能只给一个？表函数适合一次性的 `SELECT`/`INSERT ... SELECT`，但每次调用都要重新解析连接串；表引擎则把连接信息固化在 `CREATE TABLE` 里，可以参与权限、`SHOW CREATE TABLE`、以及和本地 MergeTree 表做 join。另外这里「只在接收节点执行」的限制很关键——单机吞吐受一条网络链路约束，所以才需要 `azureBlobStorageCluster` 这类按文件粒度分发到多节点的变体。

## ClickHouse Keeper 客户端（Artem Brustovetskii）

去年我们发布了 [ClickHouse Keeper](https://clickhouse.com/docs/en/guides/sre/keeper/clickhouse-keeper)，为与 ClickHouse 集群协调系统相关的数据提供强一致存储，它是 ClickHouse 能作为分布式系统运行的基础。它支撑数据复制、分布式 DDL 查询执行、领导者选举和服务发现等能力。ClickHouse Keeper 与 ZooKeeper（ClickHouse 中用于该功能的传统组件）兼容。

**ClickHouse Keeper 已可用于生产。ClickHouse Cloud 正在大规模运行 clickhouse-keeper，以在多租户环境中支撑数千个 ClickHouse 部署。**

到目前为止，用户与 ClickHouse Keeper 通信的方式是使用 `nc` 或 `zkCli.sh` 这类工具直接通过 TCP 发送命令。虽然对基本调试够用，但这让管理任务的使用体验远不理想、也远称不上方便。为解决这个问题，23.5 中我们引入了 `keeper-client`——一个内置于 ClickHouse、用于检视 ClickHouse Keeper 的简单工具。

为了试用这个客户端，我们可以使用最近[发布](https://clickhouse.com/blog/clickhouse-architectures-with-docker-compose)的 docker compose 文件（由我们的支持团队提供），快速启动一个多节点 ClickHouse 集群。在下面的示例中，我们启动一个双节点部署，包含一个复制分片和三个 keeper 实例：

```bash
git@github.com:ClickHouse/examples.git
export CHKVER=23.5
export CHVER=23.5
cd examples/docker-compose-recipes/recipes/cluster_1S_2R/
docker-compose up
```

上面会把 keeper 实例暴露在 9181、9182 和 9183 端口上。连接客户端非常简单：

```bash
./clickhouse keeper-client -h 127.0.0.1 -p 9181
/ :) ruok
imok
/ :) ls
clickhouse keeper
/ :)
```

用户还可以像 ClickHouse Client 那样使用 `--query` 参数，用于 bash 脚本编写。

```bash
./clickhouse keeper-client -h 127.0.0.1 -p 9181 --query "ls/"
clickhouse keeper
```

更多可用选项可以在[这里](https://clickhouse.com/docs/en/operations/utilities/clickhouse-keeper-client)找到。

## Parquet 读取更快了（Michael Kolupaev）

最近我们[写过一篇博客](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups)，介绍我们在查询 Parquet 文件方面所做的改进。那只是我们让 ClickHouse 成为全球查询 Parquet 文件最快工具的旅程起点——无论是通过 [ClickHouse Local](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local) 还是 ClickHouse Server。由于不满足于近期通过利用 row group 来并行读取 Parquet 的努力，23.5 又带来了进一步的改进。

这些改进大多属于底层工作，通过[避免互斥锁](https://github.com/ClickHouse/ClickHouse/pull/49539)让并行读取更高效。正如我们在博客中所说，我们过去还是按顺序读取 Parquet 行，这本身就限制了读取速度。这个限制现在被移除了，乱序读成为默认行为。虽然这不应对多数用户造成影响（除了让查询更快！）——因为分析型查询通常不依赖读取顺序——但用户如有需要，可以通过设置 `input_format_parquet_preserve_order = true` 回到旧行为。

作为改进的例子，考虑下面这个场景：对包含前面英国成交价数据集全部行的单个 Parquet 文件执行之前的查询——该文件可以从[这里](https://datasets-documentation.s3.eu-west-3.amazonaws.com/uk-house-prices/parquet/house_prices.parquet)下载。

```sql
--23.4

SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM file('house_prices.parquet')
GROUP BY year
ORDER BY year ASC

29 rows in set. Elapsed: 0.367 sec.

--23.5

SELECT
	toYear(toDate(date)) AS year,
	round(avg(price)) AS price,
	bar(price, 0, 1000000, 80)
FROM file('house_prices.parquet')
GROUP BY year
ORDER BY year ASC

29 rows in set. Elapsed: 0.240 sec.
```

对于基于 ClickHouse 数据写 Parquet 文件的用户，有[三种主要方式](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing#writing-local-files)——使用 `INTO OUTFILE`、`INSERT INTO FUNCTION`，或者把 ` SELECT FORMAT Parquet` 重定向到文件。过去我们[建议用户](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups)采用后两种方式，主要原因在于 `INTO OUTFILE` 由于一些[不太理想的内部行为](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups#importance-of-row-groups)，可能[写出非常大的 row group](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups#importance-of-row-groups)。这会[影响后续的读取性能](https://clickhouse.com/blog/apache-parquet-clickhouse-local-querying-writing-internals-row-groups#importance-of-row-groups)。这可能是一个难以调试的问题，需要对 Parquet 有深入理解。幸运的是，这个问题[现在已解决](https://github.com/ClickHouse/ClickHouse/pull/49325)——请随意像使用其他格式那样使用 `INTO OUTFILE`！

虽然上述都是显著的改进，但这段旅程还没有结束。还有一些查询需要我们继续改进——特别是对单个大型 Parquet 文件的查询。有兴趣的读者可以关注我们在 [ClickBench 上公开的 Parquet 基准测试](https://benchmark.clickhouse.com/)。

![clickbench_parquet.png](https://clickhouse.com/uploads/clickbench_parquet_241e6e3bd1.png)

## 收尾

正如引言中提到的，有若干特性现在已默认开启或被视为可用于生产（不再是实验性）。特别是地理数据类型（[Point](https://clickhouse.com/docs/en/sql-reference/data-types/geo#point)、[Ring](https://clickhouse.com/docs/en/sql-reference/data-types/geo#ring)、[Polygon](https://clickhouse.com/docs/en/sql-reference/data-types/geo#polygon)、[MultiPolygon](https://clickhouse.com/docs/en/sql-reference/data-types/geo#multipolygon)）以及[相关函数](https://clickhouse.com/docs/en/sql-reference/functions/geo)（距离、面积、周长、并集、交集、凸包等）在 23.5 中已可用于生产！

此外，磁盘上的压缩 marks 与索引（最早在 22.9 提供）现在默认可用。服务器启动后的第一个查询从未如此之快。

最后但同样重要，Query Results Cache 现在被视为「可用于生产」。我们曾在一篇题为《[Introducing the ClickHouse Query Cache](https://clickhouse.com/blog/introduction-to-the-clickhouse-query-cache-and-design)》的文章里详细讨论过这个特性。查询缓存基于这样一个想法：有时候把昂贵的 `SELECT` 查询结果缓存起来是可以接受的，这样同一查询的后续执行就可以直接从缓存得到结果。

## 新贡献者

特别欢迎 23.5 的所有新贡献者！ClickHouse 的流行在很大程度上归功于社区的努力。看到社区成长总是令人谦卑。

如果你在这里看到自己的名字，请联系我们……不过我们也会在 Twitter 等地方找到你。

>Alexey Gerasimchuck, Alexey Gerasimchuk, AnneClickHouse, Duyet Le, Eridanus, Feng Kaiyu, Ivan Takarlikov, Jordi, János Benjamin Antal, Kuba Kaflik, Li Shuai, Lucas Chang, M1eyu2018, Mal Curtis, Manas Alekar, Misz606, Mohammad Arab Anvari, Raqbit, Roman Vlasenko, Sergey Kazmin, Sergey Kislov, Shane Andrade, Sorck, Stanislav Dobrovolschii, Val Doroshchuk, Valentin Alexeev, Victor Krasnov, Vincent, Yusuke Tanaka, Ziy1-Tan, alekar, auxten, cangyin, darkkeks, frinkr, ismailakpolat, johanngan, laimuxi, libin, lihaibo42, mauidude, merlllle, ongkong, sslouis, vitac, wangxiaobo, xmy, zy-kkk, 你不要过来啊

## 总结

- 23.5 的功能密度在当年属于高峰（29 个新功能 / 85 个修复），但落地时最值得优先评估的是三项「默认行为变化」：Parquet 乱序读、压缩 marks 默认开启、Query Results Cache 转正。
- `azureBlobStorage` 解决了 Azure 用户「只能靠 S3 兼容层凑合」的问题，但当前只在接收节点执行，跨集群算力要等 `azureBlobStorageCluster`；写入侧则已支持 `PARTITION BY` 按年切文件。
- `keeper-client` 的意义不在于多了一个命令行工具，而在于把「检视 Keeper 状态」从运维技巧变成了 ClickHouse 内置能力，`--query` 让它能进自动化脚本。
- Parquet 这边有一个建议的反转：过去因为 row group 过大会建议避开 `INTO OUTFILE`，这个问题修复后，`INTO OUTFILE` 可以像其他格式一样正常使用。
- 地理类型和 geo 函数转正意味着不用再改 `allow_experimental_*` 开关；但升级前仍建议检查旧表里是否有依赖实验性行为的 schema。
