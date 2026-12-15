# ClickHouse 历年性能变迁：一次跑遍所有版本的基准测试

> 原文标题：ClickHouse Over the Years with Benchmarks
> 原文链接：https://clickhouse.com/blog/clickhouse-over-the-years-with-benchmarks
> 发布日期：2022-07-11

---

## 核心要点

- 作者在 x86_64 的 AWS m5.8xlarge（Ubuntu 20.04）上，从 2018 年的 `1.1.54378` 到当时的最新版逐版本安装，用同一套 Star Schema Benchmark、Brown University Benchmark 和 ClickHouse 官方 hits 基准数据集对比性能。
- 结论：**ClickHouse 整体比 2018 版快 28%**，而其中 18.16 是 Ubuntu 官方源里那个「化石版本」，早已过时，官方不建议使用。
- 老版本的兼容性缺口是逐层暴露的：`index_granularity_bytes`（自适应粒度，19.6 引入）不认识、`LowCardinality` 不支持、`IPv4` 类型不支持、`DateTime64` 不支持、`FROM INFILE` 和 `file()` 表函数不支持、单条查询不支持多次 JOIN。
- 变通办法是把老引擎能吃的格式喂进去：用 `clickhouse-local` 读新版数据、导出成 CSV/TSV，再把 `LowCardinality(String)` 降级成 `String`、日期用 `MATERIALIZED` 列 + `parseDateTimeBestEffort` 在线解析。
- 当时官方还没有「每个 release 自动跑基准并发布」的基础设施，只有 CI 对每个 commit 做性能回归检测；因此报告数字很容易过期，拿旧报告下结论有风险。

## 导读

这篇文章回答的是一个很朴素的问题：ClickHouse 这些年到底变快了多少？作者的思路是把考古做到极致——不回放别人的数字，而是从 2018 年的 deb 源里把每一个历史版本真的装起来，用同一份数据和同一批查询逐版本重跑。文章价值不只在最终的 28%，更在于它记录了一条「老版本到底缺什么」的清单：自适应粒度、LowCardinality、IPv4、DateTime64、多 JOIN 支持，每一项都对应一次真实的工程取舍。读完之后你会知道为什么官方反复强调「别拿两年前的基准报告做决策」，也会知道跨越版本做对比测试时要处理哪些格式与语义落差。

---

> **Note**：Star Schema Benchmark 虽然提供了可比的数值，但它生成的随机值分布并不真实，我们后来发现它与真实数据集相去甚远。尽管如此，用来观察当前软件的适用性仍有一定价值。

![ClickHouseBenchmarks-s.webp](https://clickhouse.com/uploads/Click_House_Benchmarks_s_2e69fc665a.webp)

## 找到最古老的可用版本

要开始这场考古，先得确定从哪儿往下挖。我们最近换过仓库，新仓库里已经没有远古版本了。所以可以去 GitHub 上翻一个老分支，看看当年我们是怎么建议安装 ClickHouse 的。我随手挑了 18.16，你可以在[这里看到安装说明](https://github.com/ClickHouse/ClickHouse/blob/v18.16/docs/en/getting_started/index.md)。

首先别忘了加一个单独的软件源。你可以试着 `apt-get install clickhouse-server`，但 Ubuntu 默认源只提供 `18.16.1+ds-7`。这个版本相当老，你会立刻质疑它为什么缺少 s3 支持这种不算新的能力。我们没更新这个版本有几个原因：我们相信静态链接，而 Debian 官方仓库不允许静态链接；而 ClickHouse 每月发稳定版的节奏，迭代速度远高于 Ubuntu 的更新节奏。

于是我们给 apt 添加软件源。注意对较新的版本，需要额外加上 `packages.clickhouse.com` 这个源：

```
echo "deb http://repo.yandex.ru/clickhouse/deb/stable/ main/" | sudo tee /etc/apt/sources.list.d/clickhouse_old.list
echo "deb https://packages.clickhouse.com/deb stable main" | sudo tee     /etc/apt/sources.list.d/clickhouse.list
```

导入用于校验包签名的密钥，然后更新缓存：

```
sudo apt-key adv --keyserver keyserver.ubuntu.com --recv E0C56BD4    # optional
sudo apt-key adv --keyserver hkp://keyserver.ubuntu.com:80 --recv 8919F6BD2B48D754
sudo apt-get update
```

现在还别急着装 ClickHouse，因为直接装会装上最新的稳定版。要把所有版本列出来，跑：

```
apt list -a clickhouse-server
```

可以看到这个源里有 328 个 ClickHouse 版本。考虑到仓库里最老的 release 是 2018-04-16 的，这个数字相当可观——它意味着我们一年发了 80 多个 release，其中还包含对已支持版本的补丁版本。

```
apt show clickhouse-server=1.1.54378
Package: clickhouse-server
Version: 1.1.54378
Priority: optional
Section: database
Source: clickhouse
Maintainer: Alexey Milovidov <milovidov@yandex-team.ru>
Installed-Size: 71.7 kB
Provides: clickhouse-server-common
Depends: clickhouse-common-static (= 1.1.54378), adduser, tzdata
Replaces: clickhouse-server-base, clickhouse-server-common
Download-Size: 14.2 kB
APT-Sources: http://repo.yandex.ru/clickhouse/deb/stable main/ Packages
Description: Server binary for clickhouse
 Yandex ClickHouse is a column-oriented database management system
 that allows generating analytical data reports in real time.
 .
 This package provides clickhouse common configuration files
```

我是怎么知道它是 2018 年的？我们其实维护了一份会自动更新的版本清单：[https://github.com/ClickHouse/ClickHouse/blob/master/utils/list-versions/version_date.tsv](https://github.com/ClickHouse/ClickHouse/blob/master/utils/list-versions/version_date.tsv)

这份清单的用途是：新版本的 client 二进制可以据此提示用户「该升级 server 了」。

我们找到了一个相当老的版本，但它仍比第一个开源的 ClickHouse 版本晚 1.5 年。你当然可以尝试自己编译最初那个 release，但更早的版本在源里没有 deb 包。接下来，安装这个版本：

```
sudo apt-get install clickhouse-client=1.1.54378 clickhouse-server=1.1.54378 clickhouse-common-static=1.1.54378
sudo service clickhouse-server start
clickhouse-client

ClickHouse client version 1.1.54378.
Connecting to localhost:9000.
Connected to ClickHouse server version 1.1.54378.

ip-172-31-19-143.us-east-2.compute.internal :) SELECT version()

SELECT version()

┌─version()─┐
│ 1.1.54378 │
└───────────┘

1 rows in set. Elapsed: 0.020 sec.
```

于是我们手里就有了一个笑得很开心的 client。

## 结果

要跑基准，得有数据和查询。先准备好 [Star Schema Benchmark](https://clickhouse.com/docs/en/getting-started/example-datasets/star-schema/)、[Brown University Benchmark](https://clickhouse.com/docs/en/getting-started/example-datasets/brown-benchmark/) 和 [ClickHouse performance benchmark](https://clickhouse.com/docs/en/operations/performance-test/)。

对 Star Schema Benchmark，我们 clone 官方数据生成工具、编译、生成 scale 100 的数据集，接近 100 GB 原始数据。

```
git clone git@github.com:lemire/StarSchemaBenchmark.git
sudo apt-get install make clang-12
cd StarSchemaBenchmark
make CC=clang-12
./dbgen -s 100 -T a
```

Brown University Benchmark 的数据更容易拿：

```
wget https://datasets.clickhouse.com/mgbench{1..3}.csv.xz
xz -v -d mgbench{1..3}.csv.xz
```

ClickHouse performance benchmark 的数据是二进制 part，直接拷进 ClickHouse 数据目录就能用。它最近被故意升级成了支持自适应粒度的新格式，所以我们得把它转换成老版本能消费的数据。

```
wget https://raw.githubusercontent.com/ClickHouse/ClickHouse/master/benchmark/clickhouse/benchmark-new.sh
wget https://raw.githubusercontent.com/ClickHouse/ClickHouse/master/benchmark/clickhouse/queries.sql
chmod a+x benchmark-new.sh
wget https://datasets.clickhouse.com/hits/partitions/hits_100m_obfuscated_v1.tar.xz
tar xvf hits_100m_obfuscated_v1.tar.xz -C .
```

拿到的 `hits_100m_obfuscated_v1` 目录是内部格式，但我们不需要为此装一个新版 ClickHouse 来读它。可以用 `clickhouse-local` 模式，它对任意数据做即席查询而不落盘。所以我用最省事的方式从 master 下载了最新构建：

```
curl https://clickhouse.com/ | sh
```

现在只要把数据目录路径交给 `clickhouse-local`，就能进交互模式。

```
./clickhouse local --path hits_100m_obfuscated_v1
ip-172-31-16-30.us-east-2.compute.internal :) SHOW TABLES FROM default

SHOW TABLES FROM default

Query id: 7f43c001-22eb-4f33-9e67-f8ee0772a943

┌─name─────────────────┐
│ hits_100m_obfuscated │
└──────────────────────┘

1 rows in set. Elapsed: 0.001 sec.
```

导入导出得选一种格式。我先问 ClickHouse 支持哪些格式，为了缩短列表，把带 `WithNames` / `WithNamesAndTypes` 的过滤掉。然后试个最朴素的、老版本肯定支持的：CSV。

```
ip-172-31-16-30.us-east-2.compute.internal :) select * from system.formats where is_output and is_input and name not like '%With%'
SELECT *
FROM system.formats
WHERE is_output AND is_input AND (name NOT LIKE '%With%')

Query id: bf3979fd-2ec6-44e1-b136-fa2b153f0165

┌─name──────────────────────┬─is_input─┬─is_output─┐
│ CapnProto                 │        1 │         1 │
│ ArrowStream               │        1 │         1 │
│ Avro                      │        1 │         1 │
│ ORC                       │        1 │         1 │
│ JSONCompactEachRow        │        1 │         1 │
│ CustomSeparated           │        1 │         1 │
│ RawBLOB                   │        1 │         1 │
│ Template                  │        1 │         1 │
│ MsgPack                   │        1 │         1 │
│ ProtobufList              │        1 │         1 │
│ ProtobufSingle            │        1 │         1 │
│ Native                    │        1 │         1 │
│ LineAsString              │        1 │         1 │
│ Protobuf                  │        1 │         1 │
│ RowBinary                 │        1 │         1 │
│ Arrow                     │        1 │         1 │
│ Parquet                   │        1 │         1 │
│ JSONCompactStringsEachRow │        1 │         1 │
│ TabSeparated              │        1 │         1 │
│ TSKV                      │        1 │         1 │
│ TSV                       │        1 │         1 │
│ CSV                       │        1 │         1 │
│ TSVRaw                    │        1 │         1 │
│ Values                    │        1 │         1 │
│ JSONStringsEachRow        │        1 │         1 │
│ TabSeparatedRaw           │        1 │         1 │
│ JSONEachRow               │        1 │         1 │
└───────────────────────────┴──────────┴───────────┘

27 rows in set. Elapsed: 0.001 sec.
```

只要在文件名里给 ClickHouse 一点关于格式和压缩的暗示就够了。很神奇。

```
ip-172-31-16-30.us-east-2.compute.internal :) SELECT * FROM default.hits_100m_obfuscated INTO OUTFILE 'hits_100m_obfuscated.csv.gz'

SELECT *
FROM default.hits_100m_obfuscated
INTO OUTFILE 'hits_100m_obfuscated.csv.gz'

Query id: 19a15f08-2e9e-4237-9a54-b1c27de0a9e2

100000000 rows in set. Elapsed: 537.464 sec. Processed 100.00 million rows, 74.69 GB (186.06 thousand rows/s., 138.96 MB/s.)
```

再把表结构取出来，以便后面重建。

```
ip-172-31-16-30.us-east-2.compute.internal :) SHOW CREATE TABLE default.hits_100m_obfuscated FORMAT LineAsString

SHOW CREATE TABLE default.hits_100m_obfuscated
FORMAT LineAsString

Query id: b515671e-01b0-4ca7-9e79-03ec9bc5aa86

CREATE TABLE default.hits_100m_obfuscated
(
    `WatchID` UInt64,
    `JavaEnable` UInt8,
    `Title` String,
    `GoodEvent` Int16,
    `EventTime` DateTime,
    `EventDate` Date,
    `CounterID` UInt32,
    `ClientIP` UInt32,
    `RegionID` UInt32,
    `UserID` UInt64,
    `CounterClass` Int8,
    `OS` UInt8,
    `UserAgent` UInt8,
    `URL` String,
    `Referer` String,
    `Refresh` UInt8,
    `RefererCategoryID` UInt16,
    `RefererRegionID` UInt32,
    `URLCategoryID` UInt16,
    `URLRegionID` UInt32,
    `ResolutionWidth` UInt16,
    `ResolutionHeight` UInt16,
    `ResolutionDepth` UInt8,
    `FlashMajor` UInt8,
    `FlashMinor` UInt8,
    `FlashMinor2` String,
    `NetMajor` UInt8,
    `NetMinor` UInt8,
    `UserAgentMajor` UInt16,
    `UserAgentMinor` FixedString(2),
    `CookieEnable` UInt8,
    `JavascriptEnable` UInt8,
    `IsMobile` UInt8,
    `MobilePhone` UInt8,
    `MobilePhoneModel` String,
    `Params` String,
    `IPNetworkID` UInt32,
    `TraficSourceID` Int8,
    `SearchEngineID` UInt16,
    `SearchPhrase` String,
    `AdvEngineID` UInt8,
    `IsArtifical` UInt8,
    `WindowClientWidth` UInt16,
    `WindowClientHeight` UInt16,
    `ClientTimeZone` Int16,
    `ClientEventTime` DateTime,
    `SilverlightVersion1` UInt8,
    `SilverlightVersion2` UInt8,
    `SilverlightVersion3` UInt32,
    `SilverlightVersion4` UInt16,
    `PageCharset` String,
    `CodeVersion` UInt32,
    `IsLink` UInt8,
    `IsDownload` UInt8,
    `IsNotBounce` UInt8,
    `FUniqID` UInt64,
    `OriginalURL` String,
    `HID` UInt32,
    `IsOldCounter` UInt8,
    `IsEvent` UInt8,
    `IsParameter` UInt8,
    `DontCountHits` UInt8,
    `WithHash` UInt8,
    `HitColor` FixedString(1),
    `LocalEventTime` DateTime,
    `Age` UInt8,
    `Sex` UInt8,
    `Income` UInt8,
    `Interests` UInt16,
    `Robotness` UInt8,
    `RemoteIP` UInt32,
    `WindowName` Int32,
    `OpenerName` Int32,
    `HistoryLength` Int16,
    `BrowserLanguage` FixedString(2),
    `BrowserCountry` FixedString(2),
    `SocialNetwork` String,
    `SocialAction` String,
    `HTTPError` UInt16,
    `SendTiming` UInt32,
    `DNSTiming` UInt32,
    `ConnectTiming` UInt32,
    `ResponseStartTiming` UInt32,
    `ResponseEndTiming` UInt32,
    `FetchTiming` UInt32,
    `SocialSourceNetworkID` UInt8,
    `SocialSourcePage` String,
    `ParamPrice` Int64,
    `ParamOrderID` String,
    `ParamCurrency` FixedString(3),
    `ParamCurrencyID` UInt16,
    `OpenstatServiceName` String,
    `OpenstatCampaignID` String,
    `OpenstatAdID` String,
    `OpenstatSourceID` String,
    `UTMSource` String,
    `UTMMedium` String,
    `UTMCampaign` String,
    `UTMContent` String,
    `UTMTerm` String,
    `FromTag` String,
    `HasGCLID` UInt8,
    `RefererHash` UInt64,
    `URLHash` UInt64,
    `CLID` UInt32
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(EventDate)
ORDER BY (CounterID, EventDate, intHash32(UserID), EventTime)
SAMPLE BY intHash32(UserID)
SETTINGS index_granularity_bytes = 1048576, index_granularity = 8192

1 rows in set. Elapsed: 0.001 sec.
```

## 把数据集导入最老的版本

我们仍然可以用最新的 client 往 2018 年的 ClickHouse 里导数据。从 local 模式切到 client 模式即可。注意命令里没有横线（`-`），因为我们只下载了一个二进制，带好看名字的符号链接并没有被创建。

```
./clickhouse client
```

对 ClickHouse 官方数据集，可以先试上面的建表语句，但它会抱怨 `index_granularity_bytes` 这个参数还不认识。于是我把这个设置删掉，查询就成功了。

接下来导数据，我们不能用 `FROM INFILE` 或 `file()` 表函数，因为服务端还不支持。但可以直接把 CSV 数据管道给 client：

```
zcat hits_100m_obfuscated.csv.gz | ./clickhouse client -q 'INSERT INTO default.hits_100m_obfuscated FORMAT CSV'
```

然后确认行数正确，或者干脆盯着进度。最终应该返回 1 亿。

```
watch -n 10 -x ./clickhouse client -q 'SELECT COUNT(*) from default.hits_100m_obfuscated'
Every 10.0s: ./clickhouse client -q SELECT COUNT(*) from default.hits_100m_obfuscated
ip-172-31-16-30: Thu Apr  7 13:33:17 2022
100000000
```

接下来是基准测试的几张表。可以看到说明文档里已经提到了 `LowCardinality` 数据类型，但它当时还不被支持。所以我把 `LowCardinality(String)` 改成普通 `String`。同理，`client_ip` 也从 `IPv4` 改成 `String`。要按 `DateTime` 而不是 `DateTime64` 存 `log_time`，需要额外加一个毫秒列，并在插入时把数据拆开，以免丢数据。更简单的做法是建 `MATERIALIZED` 列，插入方式保持不变。

```
CREATE DATABASE mgbench;

CREATE TABLE mgbench.logs1 (
  log_time      DateTime,
  machine_name  String,
  machine_group String,
  cpu_idle      Nullable(Float32),
  cpu_nice      Nullable(Float32),
  cpu_system    Nullable(Float32),
  cpu_user      Nullable(Float32),
  cpu_wio       Nullable(Float32),
  disk_free     Nullable(Float32),
  disk_total    Nullable(Float32),
  part_max_used Nullable(Float32),
  load_fifteen  Nullable(Float32),
  load_five     Nullable(Float32),
  load_one      Nullable(Float32),
  mem_buffers   Nullable(Float32),
  mem_cached    Nullable(Float32),
  mem_free      Nullable(Float32),
  mem_shared    Nullable(Float32),
  swap_free     Nullable(Float32),
  bytes_in      Nullable(Float32),
  bytes_out     Nullable(Float32)
)
ENGINE = MergeTree()
ORDER BY (machine_group, machine_name, log_time);

CREATE TABLE mgbench.logs2 (
  log_time    DateTime,
  client_ip   String,
  request     String,
  status_code UInt16,
  object_size UInt64
)
ENGINE = MergeTree()
ORDER BY log_time;

CREATE TABLE mgbench.logs3 (
  log_time_raw String,
  device_id    FixedString(15),
  device_name  String,
  device_type  String,
  device_floor UInt8,
  event_type   String,
  event_unit   FixedString(1),
  event_value  Nullable(Float32),
  log_time     DateTime MATERIALIZED splitByChar('.', log_time_raw)[1],
  log_time_millis UInt16 MATERIALIZED splitByChar('.', log_time_raw)[2]
)
ENGINE = MergeTree()
ORDER BY (event_type, log_time, log_time_millis);
```

然后直接插数据。注意如果你想读到物化列，得显式写出来——星号不会带出它们。

```
clickhouse-client --query "INSERT INTO mgbench.logs1 FORMAT CSVWithNames" < mgbench1.csv
clickhouse-client --query "INSERT INTO mgbench.logs2 FORMAT CSVWithNames" < mgbench2.csv
clickhouse-client --query "INSERT INTO mgbench.logs3 FORMAT CSVWithNames" < mgbench3.csv

ubuntu@ip-172-31-16-30:~/Brown$ clickhouse-client -q 'SELECT *, log_time, log_time_millis FROM mgbench.logs3 limit 1 FORMAT Vertical'
Row 1:
──────
log_time_raw:    2017-09-07 00:00:27.156
device_id:       157EAB3E2B0C9B4
device_name:     front_center_1
device_type:     door
device_floor:    1
event_type:      door_close
event_unit:      \0
event_value:     0
log_time:        2017-09-07 00:00:27
log_time_millis: 156
```

要导 Star Schema Benchmark 的数据，改动要多一些。我们得建一份不含 `LowCardinality` 列的 schema；还得加 `MATERIALIZED` 日期列，因为我们已经支持尽力而为（best effort）的日期时间解析，但当时还没有 `--date_time_input_format=best_effort` 这个设置。

```
CREATE TABLE customer
(
        C_CUSTKEY       UInt32,
        C_NAME          String,
        C_ADDRESS       String,
        C_CITY          String,
        C_NATION        String,
        C_REGION        String,
        C_PHONE         String,
        C_MKTSEGMENT    String
)
ENGINE = MergeTree ORDER BY (C_CUSTKEY);

CREATE TABLE lineorder
(
    LO_ORDERKEY             UInt32,
    LO_LINENUMBER           UInt8,
    LO_CUSTKEY              UInt32,
    LO_PARTKEY              UInt32,
    LO_SUPPKEY              UInt32,
    LO_ORDERDATE_RAW        String,
    LO_ORDERPRIORITY        String,
    LO_SHIPPRIORITY         UInt8,
    LO_QUANTITY             UInt8,
    LO_EXTENDEDPRICE        UInt32,
    LO_ORDTOTALPRICE        UInt32,
    LO_DISCOUNT             UInt8,
    LO_REVENUE              UInt32,
    LO_SUPPLYCOST           UInt32,
    LO_TAX                  UInt8,
    LO_COMMITDATE_RAW       String,
    LO_SHIPMODE             String,
    LO_ORDERDATE            Date MATERIALIZED parseDateTimeBestEffort(LO_ORDERDATE_RAW),
    LO_COMMITDATE           Date MATERIALIZED parseDateTimeBestEffort(LO_COMMITDATE_RAW)
)
ENGINE = MergeTree PARTITION BY toYear(LO_ORDERDATE) ORDER BY (LO_ORDERDATE, LO_ORDERKEY);

CREATE TABLE part
(
        P_PARTKEY       UInt32,
        P_NAME          String,
        P_MFGR          String,
        P_CATEGORY      String,
        P_BRAND         String,
        P_COLOR         String,
        P_TYPE          String,
        P_SIZE          UInt8,
        P_CONTAINER     String
)
ENGINE = MergeTree ORDER BY P_PARTKEY;

CREATE TABLE supplier
(
        S_SUPPKEY       UInt32,
        S_NAME          String,
        S_ADDRESS       String,
        S_CITY         String,
        S_NATION        String,
        S_REGION        String,
        S_PHONE         String
)
ENGINE = MergeTree ORDER BY S_SUPPKEY;
```

`.tbl` 文件的格式类似 CSV，但分隔符是 `|`，而且行尾还多一个分隔符需要去掉。值里可能有逗号，但没有制表符，所以我们可以改写数据文件再按 TSV 导入。在现在的 ClickHouse 里，直接就用 CSV 或 `Template` 格式导入、根本不用转换；但在 2018 年得自己想办法。

```
# check
grep -P '\t' *.tbl
# import
cat customer.tbl | sed 's/|$//; s/|/\t/g' | clickhouse-client --query "INSERT INTO customer FORMAT TSV"
cat part.tbl | sed 's/|$//; s/|/\t/g' | clickhouse-client --query "INSERT INTO part FORMAT TSV"
cat supplier.tbl | sed 's/|$//; s/|/\t/g' | clickhouse-client --query "INSERT INTO supplier FORMAT TSV"
cat lineorder.tbl | sed 's/|$//; s/|/\t/g' | clickhouse-client --query "INSERT INTO lineorder FORMAT TSV"
# check import
wc -l StarSchemaBenchmark/*.tbl
    3000000 StarSchemaBenchmark/customer.tbl
       2556 StarSchemaBenchmark/date.tbl
  600038145 StarSchemaBenchmark/lineorder.tbl
ubuntu@ip-172-31-16-30:~/StarSchemaBenchmark$ clickhouse-client -q 'select count(*) from lineorder'
600038145
```

下一步是生成一张打平（flatten）后的表。这个版本不支持一条查询里写多个 JOIN，所以只能适应并绕过去。硬要一个个 JOIN 串起来也许能行，但那大概不是我们的目标。我们可以用新版本来做 JOIN。

```
# original tables are owned by user clickhouse
sudo -u clickhouse ./clickhouse local --path /var/lib/clickhouse --no-system-tables --history_file /tmp/client-history
# switch from _local for easier queries
USE default
```

我们有点懒，不想在打平表的 schema 上出错。遗憾的是当时还不支持 `SHOW CREATE TABLE AS SELECT …`，但你可以在同样的 AS SELECT 上建一个 view，再通过 `SHOW CREATE TABLE view` 拿到它的 schema。

```
CREATE VIEW _local.lineorder_flat_view
AS SELECT
    toYear(LO_ORDERDATE) AS F_YEAR,
    toMonth(LO_ORDERDATE) AS F_MONTHNUM,
    l.LO_ORDERKEY AS LO_ORDERKEY,
    l.LO_LINENUMBER AS LO_LINENUMBER,
    l.LO_CUSTKEY AS LO_CUSTKEY,
    l.LO_PARTKEY AS LO_PARTKEY,
    l.LO_SUPPKEY AS LO_SUPPKEY,
    l.LO_ORDERDATE AS LO_ORDERDATE,
    l.LO_ORDERPRIORITY AS LO_ORDERPRIORITY,
    l.LO_SHIPPRIORITY AS LO_SHIPPRIORITY,
    l.LO_QUANTITY AS LO_QUANTITY,
    l.LO_EXTENDEDPRICE AS LO_EXTENDEDPRICE,
    l.LO_ORDTOTALPRICE AS LO_ORDTOTALPRICE,
    l.LO_DISCOUNT AS LO_DISCOUNT,
    l.LO_REVENUE AS LO_REVENUE,
    l.LO_SUPPLYCOST AS LO_SUPPLYCOST,
    l.LO_TAX AS LO_TAX,
    l.LO_COMMITDATE AS LO_COMMITDATE,
    l.LO_SHIPMODE AS LO_SHIPMODE,
    c.C_NAME AS C_NAME,
    c.C_ADDRESS AS C_ADDRESS,
    c.C_CITY AS C_CITY,
    c.C_NATION AS C_NATION,
    c.C_REGION AS C_REGION,
    c.C_PHONE AS C_PHONE,
    c.C_MKTSEGMENT AS C_MKTSEGMENT,
    s.S_NAME AS S_NAME,
    s.S_ADDRESS AS S_ADDRESS,
    s.S_CITY AS S_CITY,
    s.S_NATION AS S_NATION,
    s.S_REGION AS S_REGION,
    s.S_PHONE AS S_PHONE,
    p.P_NAME AS P_NAME,
    p.P_MFGR AS P_MFGR,
    p.P_CATEGORY AS P_CATEGORY,
    p.P_BRAND AS P_BRAND,
    p.P_COLOR AS P_COLOR,
    p.P_TYPE AS P_TYPE,
    p.P_SIZE AS P_SIZE,
    p.P_CONTAINER AS P_CONTAINER
FROM lineorder AS l
INNER JOIN customer AS c ON c.C_CUSTKEY = l.LO_CUSTKEY
INNER JOIN supplier AS s ON s.S_SUPPKEY = l.LO_SUPPKEY
INNER JOIN part AS p ON p.P_PARTKEY = l.LO_PARTKEY;

SHOW CREATE VIEW _local.lineorder_flat_view
FORMAT Vertical

Query id: f41acb3b-7a10-4729-afaa-349b04f8aeb6

Row 1:
──────
statement: CREATE VIEW _local.lineorder_flat_view
(
    `F_YEAR` UInt16,
    `F_MONTHNUM` UInt8,
    `LO_ORDERKEY` UInt32,
    `LO_LINENUMBER` UInt8,
    `LO_CUSTKEY` UInt32,
    `LO_PARTKEY` UInt32,
    `LO_SUPPKEY` UInt32,
    `LO_ORDERDATE` Date,
    `LO_ORDERPRIORITY` String,
    `LO_SHIPPRIORITY` UInt8,
    `LO_QUANTITY` UInt8,
    `LO_EXTENDEDPRICE` UInt32,
    `LO_ORDTOTALPRICE` UInt32,
    `LO_DISCOUNT` UInt8,
    `LO_REVENUE` UInt32,
    `LO_SUPPLYCOST` UInt32,
    `LO_TAX` UInt8,
    `LO_COMMITDATE` Date,
    `LO_SHIPMODE` String,
    `C_NAME` String,
    `C_ADDRESS` String,
    `C_CITY` String,
    `C_NATION` String,
    `C_REGION` String,
    `C_PHONE` String,
    `C_MKTSEGMENT` String,
    `S_NAME` String,
    `S_ADDRESS` String,
    `S_CITY` String,
    `S_NATION` String,
    `S_REGION` String,
    `S_PHONE` String,
    `P_NAME` String,
    `P_MFGR` String,
    `P_CATEGORY` String,
    `P_BRAND` String,
    `P_COLOR` String,
    `P_TYPE` String,
    `P_SIZE` UInt8,
    `P_CONTAINER` String
) AS
SELECT
    toYear(LO_ORDERDATE) AS F_YEAR,
    toMonth(LO_ORDERDATE) AS F_MONTHNUM,
    l.LO_ORDERKEY AS LO_ORDERKEY,
    l.LO_LINENUMBER AS LO_LINENUMBER,
    l.LO_CUSTKEY AS LO_CUSTKEY,
    l.LO_PARTKEY AS LO_PARTKEY,
    l.LO_SUPPKEY AS LO_SUPPKEY,
    l.LO_ORDERDATE AS LO_ORDERDATE,
    l.LO_ORDERPRIORITY AS LO_ORDERPRIORITY,
    l.LO_SHIPPRIORITY AS LO_SHIPPRIORITY,
    l.LO_QUANTITY AS LO_QUANTITY,
    l.LO_EXTENDEDPRICE AS LO_EXTENDEDPRICE,
    l.LO_ORDTOTALPRICE AS LO_ORDTOTALPRICE,
    l.LO_DISCOUNT AS LO_DISCOUNT,
    l.LO_REVENUE AS LO_REVENUE,
    l.LO_SUPPLYCOST AS LO_SUPPLYCOST,
    l.LO_TAX AS LO_TAX,
    l.LO_COMMITDATE AS LO_COMMITDATE,
    l.LO_SHIPMODE AS LO_SHIPMODE,
    c.C_NAME AS C_NAME,
    c.C_ADDRESS AS C_ADDRESS,
    c.C_CITY AS C_CITY,
    c.C_NATION AS C_NATION,
    c.C_REGION AS C_REGION,
    c.C_PHONE AS C_PHONE,
    c.C_MKTSEGMENT AS C_MKTSEGMENT,
    s.S_NAME AS S_NAME,
    s.S_ADDRESS AS S_ADDRESS,
    s.S_CITY AS S_CITY,
    s.S_NATION AS S_NATION,
    s.S_REGION AS S_REGION,
    s.S_PHONE AS S_PHONE,
    p.P_NAME AS P_NAME,
    p.P_MFGR AS P_MFGR,
    p.P_CATEGORY AS P_CATEGORY,
    p.P_BRAND AS P_BRAND,
    p.P_COLOR AS P_COLOR,
    p.P_TYPE AS P_TYPE,
    p.P_SIZE AS P_SIZE,
    p.P_CONTAINER AS P_CONTAINER
FROM default.lineorder AS l
INNER JOIN default.customer AS c ON c.C_CUSTKEY = l.LO_CUSTKEY
INNER JOIN default.supplier AS s ON s.S_SUPPKEY = l.LO_SUPPKEY
INNER JOIN default.part AS p ON p.P_PARTKEY = l.LO_PARTKEY

1 rows in set. Elapsed: 0.000 sec.
```

然后导出成 gzip 压缩的 CSV 文件。注意我把输出写到了 tmp 目录，因为我没给 `clickhouse` 用户写我 home 目录的权限。

```
SELECT * FROM _local.lineorder_flat_view INTO OUTFILE '/tmp/lineorder_flat.csv.gz'

sudo chown ubuntu:ubuntu lineorder_flat.csv.gz
mv /tmp/lineorder_flat.csv.gz .
```

现在用从 view 抄来的 schema 建表并插入数据。

```
CREATE TABLE lineorder_flat
(
    `F_YEAR` UInt16,
    `F_MONTHNUM` UInt8,
    `LO_ORDERKEY` UInt32,
    `LO_LINENUMBER` UInt8,
    `LO_CUSTKEY` UInt32,
    `LO_PARTKEY` UInt32,
    `LO_SUPPKEY` UInt32,
    `LO_ORDERDATE` Date,
    `LO_ORDERPRIORITY` String,
    `LO_SHIPPRIORITY` UInt8,
    `LO_QUANTITY` UInt8,
    `LO_EXTENDEDPRICE` UInt32,
    `LO_ORDTOTALPRICE` UInt32,
    `LO_DISCOUNT` UInt8,
    `LO_REVENUE` UInt32,
    `LO_SUPPLYCOST` UInt32,
    `LO_TAX` UInt8,
    `LO_COMMITDATE` Date,
    `LO_SHIPMODE` String,
    `C_NAME` String,
    `C_ADDRESS` String,
    `C_CITY` String,
    `C_NATION` String,
    `C_REGION` String,
    `C_PHONE` String,
    `C_MKTSEGMENT` String,
    `S_NAME` String,
    `S_ADDRESS` String,
    `S_CITY` String,
    `S_NATION` String,
    `S_REGION` String,
    `S_PHONE` String,
    `P_NAME` String,
    `P_MFGR` String,
    `P_CATEGORY` String,
    `P_BRAND` String,
    `P_COLOR` String,
    `P_TYPE` String,
    `P_SIZE` UInt8,
    `P_CONTAINER` String
)
ENGINE = MergeTree
PARTITION BY F_YEAR
ORDER BY (S_REGION, C_REGION, P_CATEGORY, F_MONTHNUM, LO_ORDERDATE, LO_ORDERKEY)

zcat lineorder_flat.csv.gz | clickhouse-client -q 'INSERT INTO lineorder_flat FORMAT CSV'
```

## 自适应粒度

自适应粒度这个特性加上去已经有一段时间了，但我们的版本集合里有版本还不支持（< 19.6）。我们用这个特性开一张新表（同样的 CREATE 语句，但带上 `index_granularity_bytes = 1048576`），再从 `hits_100m_obfuscated` 表把数据灌进去。`lineorder_flat` 同理。

```
INSERT INTO default.hits_100m_obfuscated_adaptive SELECT * FROM default.hits_100m_obfuscated
INSERT INTO default.lineorder_flat_adaptive SELECT * FROM default.lineorder_flat
```

> 💡 **译注**：为什么要专门再建一套 `_adaptive` 表？因为 `index_granularity_bytes` 决定的是「每个 granule 允许多少字节」，老版本只认固定的 8192 行，新版本按字节数自适应。同一份数据在两种粒度下索引结构不同，混在一张表里没法公平对比；而如果直接用新格式的 part，老版本根本读不了。所以必须按版本能力分成两套表，让「能不能用自适应粒度」这个变量被单独隔离出来。

## 跑基准

我们有一个现成脚本，可以在不同硬件上跑常见的 ClickHouse 基准：每条查询跑三次，结果存成 JSON。往列表里加查询很容易，于是我们把 Star Schema Benchmark 和 Brown University Benchmark 的查询也加了进去。

只要再加一点 bash 代码，就能以最直白的方式跑不同版本、收集结果，然后开始采数。下面是支持自适应粒度表的版本——它只是多了一个字段，并查询对应的表。

```
#!/bin/bash
VERSION_ARR=(${1//[-v]/ })
VERSION=${VERSION_ARR[0]}
FILE_NAME=${VERSION}_adaptive.json
DATE=$2

echo "$VERSION $DATE"
sudo DEBIAN_FRONTEND=noninteractive apt-get install --allow-downgrades --yes clickhouse-client=$VERSION clickhouse-server=$VERSION clickhouse-common-static=$VERSION
sudo service clickhouse-server restart
echo '
[
    {
        "system":       "'$DATE' '$VERSION'",
        "system_full":  "ClickHouse '$VERSION $DATE'(adaptive)",
        "version":      "'$VERSION",
        "type":         "adaptive",
        "comments":     "",
        "result":
        [
' | tee $FILE_NAME

./benchmark-new-adaptive.sh >> $FILE_NAME

sed -i '$ s/,$//' $FILE_NAME

echo '          ]
    }
]' >> $FILE_NAME
```

## 结果

我们早就有自己的报告网页，可以对比不同硬件或不同版本的结果。我只需要把所有结果放进[另一个目录](https://github.com/ClickHouse/ClickHouse/pull/36628)并发布报告。总体上可以看到 ClickHouse 比 2018 年的版本快 28%。18.16 这个版本比较特殊，因为它在 Ubuntu 的软件源里有，但它已经过时，我们现在不推荐使用。

完整结果在 [https://clickhouse.com/benchmark/versions/](https://clickhouse.com/benchmark/versions/)。你可以自己选择要对比的版本。查询耗时越小越好。颜色让同一行内的对比一目了然——绿色更好。也能看到有些版本比更新的版本还快。我们正在排查原因：有些老版本可能返回了错误的结果，也可能确实存在值得我们改进的点。

## 总结

- **28% 的十年提速是净结果，不是单调上升**。个别版本出现「比新版本还快」的异常值，其中一部分是旧版本返回了错误结果，另一部分是真实的优化机会——所以看到反常数据要先怀疑正确性，再怀疑性能。
- **跨版本跑基准，难点在兼容性而不在硬件**。`index_granularity_bytes`、`LowCardinality`、`IPv4`、`DateTime64`、`FROM INFILE`、多 JOIN 支持，每一项缺失都要单独设计降级方案；这次是用 `MATERIALIZED` 列、类型降级和 `clickhouse-local` 导出 CSV/TSV 绕过去的。
- **`clickhouse-local` 是跨版本搬数据的杠杆**。它不需要起服务、不落盘，靠文件名里的格式/压缩提示就能读写，用它把新格式 part 转成老版本能吃的 CSV 是最省事的路径。
- **18.16 是个陷阱版本**。它是 Ubuntu 官方源里能直接 `apt install` 到的那个，因此流传最广，但它落后主线太多（无 s3、无自适应粒度），任何基于它的结论都不代表今天的 ClickHouse。
- **基准报告会过期**，官方当时也没有「每个 release 自动跑并发布」的基础设施，只有 CI 对每个 commit 做性能回归；要看实时数字，应直接去 [clickhouse.com/benchmark/versions](https://clickhouse.com/benchmark/versions/) 自己选版本对比。
- 最后提醒一句：Star Schema Benchmark 的随机值分布并不真实，任何基准都替代不了拿你自己的数据、自己的查询跑一遍。
