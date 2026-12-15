# 用 clickhousectl 对比 ClickHouse 版本

> 原文标题：Comparing ClickHouse versions with clickhousectl
> 原文链接：https://clickhouse.com/blog/clickhousectl-compare-versions
> 发布日期：2026-05-05

---

## 核心要点

- clickhousectl 让「装两个版本、各起一个本地服务、跑同一份数据」变成三条命令，不必再靠 Docker 或翻 GitHub Releases 找老二进制。
- 用 `chctl local server start` 起服务时会自动分配端口：先起的 25.12 占 8123/9000，后起的 26.3 自动换到 8124/9001。
- 表结构可以在命令行里用 `SHOW CREATE TABLE` + `--output-format LineAsString` 直接管道传给另一个实例，数据再用 `remote()` 表函数拉过来，3045 万行耗时 15.1 秒。
- 实测 26.1 对低基数 `DISTINCT` 的优化：`SELECT distinct(county)` 从 76ms 降到 14ms，约 5.4 倍。
- 实测 26.3 新增的 Parquet metadata cache：重复查询 S3 上的 Parquet 文件，从 ~9 秒降到 ~1.6–2.2 秒，同样约 5 倍。
- 缓存默认上限是 512MB 或 5000 个条目，两者谁先到算谁；可用 `system.server_settings` 与 `system.metrics` 观察命中与占用。

## 导读

每次写 ClickHouse 版本发布博客时，都要回答「这个优化到底快了多少」，而在 clickhousectl 之前，做这件事要么起 Docker 容器，要么去 GitHub Releases 里翻旧版本的二进制。这篇文章用一个完整的实操流程回答：如何在同机并行运行 25.12 与 26.3 两个版本、如何把同一份 3045 万行的 UK price paid 数据搬进两个实例，然后分别验证 26.1 的低基数列 `DISTINCT` 优化与 26.3 的 Parquet metadata cache。结论是两项优化都在重复查询场景下带来了约 5 倍的提升。读完之后你可以直接照抄这套方法，去验证任何一次版本升级对你的查询是否真的有效。

---

上个月我们[发布了 clickhousectl](https://clickhouse.com/blog/introducing-clickhousectl-official-cli-for-clickhouse-local-and-cloud)，这是 ClickHouse 的官方 CLI，能管理本地安装、运行本地服务，也能操作 ClickHouse Cloud。

这对我个人来说是件值得兴奋的事：我和同事 Tom Schreiber 每个月都要写 ClickHouse 版本发布博客，而其中经常需要对比不同版本之间的查询性能。在 clickhousectl 之前，我们只能要么用 Docker，要么去 GitHub Releases 里翻旧版本的二进制文件来做这件事。

现在只要用 clickhousectl 就行了。这篇文章我们就来看看，如何用它对比不同版本之间的查询性能，验证最近几个版本做出来的改进。

> 如果你只想看查询对比，可以直接跳到[低基数列上的 DISTINCT](#distinct-low-cardinality) 或 [Parquet metadata cache](#parquet-metadata-cache)。

[视频：用 clickhousectl 对比 ClickHouse 版本](https://www.youtube.com/embed/chxxBswIuYw)

## 安装 clickhousectl {#installing-clickhousectl}

但先做最基础的事：得先把 clickhousectl 装到机器上。
用下面这条命令：

```bash
curl https://clickhouse.com/cli | sh
```

你会看到类似下面的输出：

```shell
Detected platform: aarch64-apple-darwin
Fetching latest release...
Latest release: v0.1.18
Downloading https://github.com/ClickHouse/clickhousectl/releases/download/v0.1.18/clickhousectl-aarch64-apple-darwin...
Installed clickhousectl to /Users/markhneedham/.local/bin/clickhousectl
Created alias: chctl -> clickhousectl
```

现在我们有了 `clickhousectl` 和 `chctl` 两个命令。运行它，会看到下面的输出（为了简洁做了裁剪）：

```shell
The official CLI for ClickHouse: local and cloud

Usage: chctl <COMMAND>

Commands:
  local   Work with local ClickHouse installations
  cloud   Work with serverless ClickHouse in ClickHouse Cloud
  skills  Install ClickHouse agent skills into supported coding agents
  update  Update clickhousectl to the latest version
  help    Print this message or the help of the given subcommand(s)

Options:
  -h, --help     Print help
  -V, --version  Print version
```

## 安装本地服务端 {#installing-local-servers}

我们要在这台机器上装两个 ClickHouse 版本：25.12 和 26.3。
要在本地操作，用 `local` 子命令。

可以用下面这条命令下载某个版本的 ClickHouse：

```bash
chctl local install 26.3
```

我这个版本其实已经装过了，所以看到的是下面这样的输出：

```shell
Resolving 26.3...
ClickHouse 26.3 is already installed as 26.3.10.16
Use --force to re-download the latest build
Installed version 26.3.10.16
```
如果按输出提示加上 `--force`，它会下载 26.3 的最新 build：

```shell
Resolving 26.3...
Downloading ClickHouse 26.3...
  [00:00:16] [###################################] 143.05 MiB/143.05 MiB (0s)
Detecting version...
Installed ClickHouse 26.3.10.30
Installed version 26.3.10.30
```

## 启动本地服务端 {#starting-local-servers}

接下来看看怎么启动本地服务端。
先起一个跑 ClickHouse 25.12 的服务：

```bash
chctl local server start --version 25.12 --name old
```

这个版本我们其实还没装，但没关系——CLI 会自动帮我们下载：

```shell
Resolving 25.12...
Downloading ClickHouse 25.12...
  [00:00:13] [#####################################] 111.51 MiB/111.51 MiB (0s)
Detecting version...
Installed ClickHouse 25.12.10.7
Server 'old' started in background (PID: 58145)
  HTTP port: 8123
  TCP port:  9000
  Version:   25.12.10.7
```

这个服务用的是默认的 HTTP 与 TCP 端口。

我们也可以再起一个跑 ClickHouse 26.3 的服务：

```bash
chctl local server start --version 26.3 --name new
```

```shell
Resolving 26.3...
Note: 1 server already running (use `clickhousectl local server list` to see them)
Note: default ports in use, auto-assigned HTTP:8124 TCP:9001
Server 'new' started in background (PID: 58406)
  HTTP port: 8124
  TCP port:  9001
  Version:   26.3.10.30
```

这次它意识到已经有一个服务在跑，于是换了端口。

可以用下面这条命令查看当前有哪些服务在跑：

```bash
chctl local server list
```

```shell
╭──────┬─────────┬───────┬────────────┬───────────┬──────────╮
│ Name │ Status  │ PID   │ Version    │ HTTP Port │ TCP Port │
├──────┼─────────┼───────┼────────────┼───────────┼──────────┤
│ new  │ running │ 58406 │ 26.3.10.30 │ 8124      │ 9001     │
│ old  │ running │ 58145 │ 25.12.10.7 │ 8123      │ 9000     │
╰──────┴─────────┴───────┴────────────┴───────────┴──────────╯
```

它展示的是**当前项目**下运行的服务，这意味着如果换个目录执行，会看到：

```shell
No servers
```

可以用 `--global` 参数展示整台机器上运行的所有服务：

```bash
chctl local server list --global
```

```shell
╭──────┬─────────┬───────┬────────────┬───────────┬──────────┬──────────────╮
│ Name │ Status  │ PID   │ Version    │ HTTP Port │ TCP Port │ Project      │
├──────┼─────────┼───────┼────────────┼───────────┼──────────┼──────────────┤
│ old  │ running │ 58145 │ 25.12.10.7 │ 8123      │ 9000     │ .../ch-test  │
│ new  │ running │ 58406 │ 26.3.10.30 │ 8124      │ 9001     │ .../ch-test  │
╰──────┴─────────┴───────┴────────────┴───────────┴──────────┴──────────────╯
```

## 往 ClickHouse 里加载数据 {#loading-data}

服务都跑起来了，该灌点了数据了。
先连到 25.12 的服务：

```bash
chctl local client --name old -mn
```

然后执行下面的查询，创建 [UK price paid](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid) 表：

```sql
CREATE OR REPLACE TABLE uk_price_paid
(
    price UInt32,
    date Date,
    postcode1 LowCardinality(String),
    postcode2 LowCardinality(String),
    type Enum8('terraced' = 1, 'semi-detached' = 2, 'detached' = 3,
               'flat' = 4, 'other' = 0),
    is_new UInt8,
    duration Enum8('freehold' = 1, 'leasehold' = 2, 'unknown' = 0),
    addr1 String,
    addr2 String,
    street LowCardinality(String),
    locality LowCardinality(String),
    town LowCardinality(String),
    district LowCardinality(String),
    county LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (date, postcode1, postcode2, addr1, addr2)
SETTINGS add_minmax_index_for_numeric_columns=1,
         add_minmax_index_for_string_columns;
```

为了方便，我把这份数据存成了 Parquet 格式，并通过本地 HTTP 服务提供。
可以这样导入：

```sql
INSERT INTO uk_price_paid
SELECT * FROM url('http://127.0.0.1:8000/uk_all.parquet');
```

```shell
30452463 rows in set. Elapsed: 8.990 sec. Processed 30.45 million rows, 170.44 MB (3.39 million rows/s., 18.96 MB/s.)
Peak memory usage: 2.00 GiB.
```

3045 万行导入完成！现在要把同一份数据弄进 26.3 的服务。

`clickhousectl` 有个很方便的地方：可以完全在 CLI 里把一个本地服务端的表结构复制到另一个本地服务端，不用碰任何文件。先从老服务上取建表语句：

```bash
chctl local client --name old \
  --query "SHOW CREATE TABLE uk_price_paid" \
  --output-format LineAsString
```

```shell
CREATE TABLE default.uk_price_paid
(
    `price` UInt32,
    `date` Date,
    `postcode1` LowCardinality(String),
    `postcode2` LowCardinality(String),
    `type` Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
    `is_new` UInt8,
    `duration` Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
    `addr1` String,
    `addr2` String,
    `street` LowCardinality(String),
    `locality` LowCardinality(String),
    `town` LowCardinality(String),
    `district` LowCardinality(String),
    `county` LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (date, postcode1, postcode2, addr1, addr2)
SETTINGS index_granularity = 8192
```

默认情况下，`SHOW CREATE TABLE` 的输出会套在一张带表头与边框的表格里。`LineAsString` 会把结果集的每一行当作普通字符串原样打印，不带任何装饰——只有裸 SQL。于是我们可以把它一条命令直接管道送给 26.3 的服务：

```bash
chctl local client --name old \
  --query "SHOW CREATE TABLE uk_price_paid" \
  --output-format LineAsString |
chctl local client --name new
```

表在新服务上已经存在了。要搬数据，我们连到 26.3 的服务，用 [`remote`](https://clickhouse.com/docs/sql-reference/table-functions/remote) 表函数直接从 25.12 的服务读取：

```bash
chctl local client --name new -mn
```

```sql
INSERT INTO uk_price_paid
SELECT *
FROM remote('localhost:9000', 'default', 'uk_price_paid');
```

```shell
30452463 rows in set. Elapsed: 15.169 sec. Processed 30.45 million rows, 1.33 GB (2.01 million rows/s., 87.96 MB/s.)
Peak memory usage: 339.23 MiB.
```

任何时候想把数据从一个本地服务端复制到另一个，这都是个有用的套路。

{{< figure src="/images/posts/clickhouse/blog-0382-clickhousectl-compare-versions/01-flow.svg" caption="两个版本并排跑的做法：同一份 Parquet 数据各导入一份，起源实例用 url() 拉本地文件，目标实例用 remote() 通过 TCP 9000 从老实例读取。" >}}

## 低基数列上的 DISTINCT（26.1 引入） {#distinct-low-cardinality}

现在来测 ClickHouse 26.1 针对低基数列 `DISTINCT` 做的一项性能改进。
下面是 Alexey 在 26.1 发布电话会上用的幻灯片：

[![slide-26.1-16.png](https://clickhouse.com/uploads/slide_26_1_16_2669b51bf6.png)](https://presentations.clickhouse.com/2026-release-26.1/?full#16)

我们先对 25.12 把这条查询跑 5 遍：

```bash
for i in {1..5}; do
  chctl local client \
    --name old \
    --query 'SELECT distinct(county) FROM uk_price_paid' \
    --time \
    -- --output-format Null;
done
```

```shell
0.076
0.082
0.075
0.074
0.073
```

`--time` 参数输出的时间单位是秒，所以这里最快是 0.076 秒（76ms）。

现在对 26.3 做同样的事：

```bash
for i in {1..5}; do
  chctl local client \
    --name new \
    --query 'SELECT distinct(county) FROM uk_price_paid' \
    --time \
    -- --output-format Null;
done
```

```shell
0.015
0.016
0.014
0.017
0.014
```

这里最快是 0.014 秒（14ms），比 ClickHouse 25.12 快了 5 倍多一点。
成了！

> 💡 **译注**：为什么低基数列上的 `DISTINCT` 值得单独优化？`county` 这种列在 UK price paid 数据集里只有几百个不同值，而 `LowCardinality(String)` 存的是字典编码后的整数 ID。旧实现仍然会把字典解码成完整字符串再建哈希表去重，而 26.1 改成直接在字典 ID 上做聚合，去重的工作量从「3045 万行 × 字符串哈希」退化成「几万个字典项」。所以收益与列基数成反比：列越「低基数」，省下的越多；如果是高基数列，这个优化几乎不起作用。

## Parquet metadata cache（26.3 引入） {#parquet-metadata-cache}

在上个月的 26.3 版本里，我们引入了一个 metadata cache，用来缓存 Parquet 文件的 footer 元数据（结构、row group 布局、列统计信息），并以 ETag 作为键来保证一致性。

[![slide-31.png](https://clickhouse.com/uploads/slide_31_711f184015.png)](https://presentations.clickhouse.com/2026-release-26.3/?full#31)

在 S3 上对 Parquet 文件做重复查询时，这会特别有用。

我让 Claude Code 推荐一个包含 Parquet 文件的数据集，它建议了 [AWS public blockchain 数据集](https://registry.opendata.aws/aws-public-blockchain/)。

下面这条查询我们存到 `parquet.sql`，它返回区块号在 19500000 到 19501000 之间的行数与平均 gas price。

```sql
SELECT count(), avg(gas_price)
FROM s3(
  's3://aws-public-blockchain/v1.0/eth/transactions/date=2024-*/*.parquet',
  NOSIGN,
  Parquet
)
WHERE block_number BETWEEN 19500000 AND 19501000
SETTINGS use_query_condition_cache=0;
```

我们先对 25.12 跑 5 遍，用 `--queries-file` 参数把文件名传进去：

```bash
for i in {1..5}; do
  chctl local client --name old --queries-file parquet.sql --time;
done
```

```shell
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
11.480
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
9.473
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
9.102
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
9.604
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
8.957
```

现在换 26.3 跑同一条查询：

```bash
for i in {1..5}; do
  chctl local client --name new --queries-file parquet.sql --time;
done
```

```shell
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
12.463
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
2.224
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
1.696
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
1.639
   ┌─count()─┬────avg(gas_price)─┐
1. │  168399 │ 20033038997.74929 │
   └─────────┴───────────────────┘
1.687
```

首次运行在两个版本上都要 11–12 秒左右。后续运行在 ClickHouse 25.12 上约 8–9 秒，这可能得益于文件系统缓存。

在 26.3 上，后续运行的查询时间大幅下降到了 1–2 秒左右，比首次运行快了约 5 倍。

> 💡 **译注**：为什么缓存的只是「元数据」也能提速 5 倍？Parquet 是列式自描述格式，每次查询必须先读文件尾部的 footer，才能知道有哪些 row group、每个 row group 的列在文件的哪个偏移量、以及列的 min/max 统计信息。对于 S3 上的文件，这些 footer 读取本身就是几十上百次小 IO，而且 `date=2024-*/*.parquet` 这种通配路径会展开成大量文件，所以首次运行的成本主要花在「探测文件结构」而不是「算数据」上。把 footer 按 ETag 缓存下来后，重复查询可以直接跳到需要的 row group，省掉的正是那一串网络往返。ETag 作键保证对象一旦被改写就自动失效，不会读到过期的结构。

## 检查 Parquet metadata cache {#inspecting-parquet-metadata-cache}

有几个 system 表可以查，用来进一步了解 Parquet metadata cache。

首先是可以通过 `system.server_settings` 查询的一些设置：

```sql
SELECT name, value
FROM system.server_settings
WHERE name ILIKE '%parquet_metadata_cache%';
```

```shell
   ┌─name───────────────────────────────┬─value─────┐
1. │ parquet_metadata_cache_policy      │ SLRU      │
2. │ parquet_metadata_cache_size        │ 536870912 │
3. │ parquet_metadata_cache_max_entries │ 5000      │
4. │ parquet_metadata_cache_size_ratio  │ 0.5       │
   └────────────────────────────────────┴───────────┘
```

缓存大小是 512MB 或 5000 个条目，哪个先到达上限就按哪个算！

我们还可以查 `system.metrics` 看缓存里已经填了多少数据：

```sql
SELECT name, value
FROM system.metrics
WHERE name ILIKE '%parquet%metadata%';
```

```shell
   ┌─name──────────────────────┬────value─┐
1. │ ParquetMetadataCacheBytes │ 46067740 │
2. │ ParquetMetadataCacheFiles │      366 │
   └───────────────────────────┴──────────┘
```

我们缓存了 366 个文件的元数据，占用了 46MB 空间。

## 结论 {#conclusion}

这篇文章里我们看到了 `clickhousectl` 如何让「并排起多个 ClickHouse 版本、对比它们之间的查询性能」变得容易。

我们验证了最近几个版本交付的两项改进：

* 低基数列上的 `DISTINCT` 查询快了 5 倍（26.1 引入）
* Parquet metadata cache（26.3 引入）把 S3 上的重复查询时间从约 9 秒降到约 1–2 秒。

如果你想自己试试，用下面的命令安装 `clickhousectl`：

```bash
curl https://clickhouse.com/cli | sh
```

更多能做的事，看 [clickhousectl 文档](https://clickhouse.com/docs/interfaces/cli)。

## 总结

- 做版本性能对比不再需要 Docker 或翻旧二进制：`chctl local install` / `local server start` 会把版本和端口都管好，冲突端口自动顺延。
- 表结构复制靠 `SHOW CREATE TABLE` + `--output-format LineAsString` 管道，数据复制靠 `remote()` 表函数，两者都不落本地文件。
- 26.1 的 `DISTINCT` 优化收益与列基数成反比：`county` 这种低基数列从 76ms 降到 14ms，高基数列别指望同样的倍数。
- 26.3 的 Parquet metadata cache 只对**重复读同一批文件**有收益，首次查询仍要付 11–12 秒的全量探测成本；它用 ETag 作键保证对象变更后缓存自动失效。
- 调优和观测入口在 system 表里：`system.server_settings` 看上限（512MB / 5000 条），`system.metrics` 看实际占用（本次 366 个文件、46MB）。
- 这类对比实验要注意一个坑：25.12 上后续运行变快（9.6s → 8.9s）可能来自操作系统文件缓存，不是 ClickHouse 自身行为，解读数据时别把它算到引擎头上。
