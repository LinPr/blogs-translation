# 在 ClickHouse 中做基于 IP 的地理定位

> 原文标题：IP-based Geolocation in ClickHouse
> 原文链接：https://clickhouse.com/blog/geolocating-ips-in-clickhouse-and-grafana
> 发布日期：2026-09-05
> 原文作者：Zach Naimon

---

## 核心要点

- ClickHouse 的 `ip_trie` 字典把 **CIDR 前缀 → 纬度/经度/国家码** 的映射常驻内存，`dictGet()` 一次调用就能把 IP 换成大致位置，无需外部地理库或网络请求。
- 原始数据是 `ip_range_start` / `ip_range_end` 的起止地址，而 `ip_trie` 要求 **CIDR 表示法**；用 `bitXor()` → `ceil(log2())` → `32 - unmatched` → `bitNot()` + `bitAnd()` 四步就能把任意区间折算成能容纳它的最小 CIDR 块。
- 关键换算：`unmatched = ceil(log2(bitXor(start, end)))`，`cidr_suffix = 32 - unmatched`；`bitXor` 为 0（起止相同）时必须单独返回 0，否则 `log2(0)` 无定义。
- 直接用 `lat/lon` 在地图上打点会**贵到不可行**：用 `geohashEncode(longitude, latitude, 4)` 预聚合 + `log10()` 归一化热度，能把 **2000 万+ 行压到约 6300 个点**，再喂给 Grafana 的 `Geo Map` 面板。
- 字典通过 `lifetime(3600)` 定期从源表刷新，源表 `locip` 更新后最多一小时内生效。
- 数据集用的是 [DB-IP](https://db-ip.com) 的城市级库（CC BY 4.0），示例用 `url()` / `URL` 引擎直接从 GitHub 读取，不落本地磁盘。

## 导读

这篇文章回答「如何在 ClickHouse 内部把 IP 地址变成地理位置，并且把结果画成能看的地图」。它没有停在「建个字典查一下就完了」，而是把最容易被忽略的一步讲透了：公开 IP 库给的是地址区间的起止值，而 `ip_trie` 字典要的是 CIDR 前缀，两者之间需要一串位运算来完成折算。文章从读取原始 CSV、推导 CIDR、建字典、`dictGet()` 查询，一路讲到用 geohash 把两千万行日志预聚合到几千个点供 Grafana 渲染。读完你能拿到一套可复用的 SQL：只要换上自己的日志表和 IP 列，整条链路就能跑起来。

---

## 引言

ClickHouse 是一个开源的列式数据库管理系统，最初是为了支撑 Google Analytics 这类网站分析服务而开发的。ClickHouse 的许多原始特性都是为了帮助用户实时理解自己的网站分析数据。基于 IP 的查询能力就是其中之一。

在这篇博客中，我们将探索如何使用 ClickHouse 的 `ip_trie` 结构化字典来做基于 IP 的地理定位。我们先导入一份开源的 IP 地理定位数据集到 ClickHouse，并用位函数把数据转换成可用的格式。然后从数据集创建 `ip_trie` 字典，用 `dictGet()` 函数确定某个 IP 地址的大致位置。

最后，我们将探索如何用 geohash 聚合地理空间数据，并在 Grafana 这类工具里做出丰富的可视化。有了这些工具，我们就能对用户的地理分布获得有价值的洞察，更好地理解他们如何与我们的网站和应用交互。那我们就开始吧，学学怎么用 ClickHouse 的能力做基于 IP 的地理定位！

示例虽然用的是 ClickHouse Cloud，但在自管理集群上也应当可以复现。另外，你也可以今天就开一个 ClickHouse Cloud 试用，拿到 300 美元免费额度，把基础设施交给我们，直接开始查询！

{{< figure src="/images/posts/clickhouse/blog-0496-geolocating-ips-in-clickhouse-and-grafana/01-flow.svg" caption="完整链路：URL 引擎直读 DB-IP 的 CSV，用一串位运算把起止 IP 折算成 CIDR 并落进 MergeTree，再由 ip_trie 字典常驻内存承接 dictGet 查询，最后经 geohash 预聚合降维后交给 Grafana 渲染。" >}}

## 在 ClickHouse 中导入并转换 IP 地理定位数据

本文使用 [DB-IP.com](https://db-ip.com) 在 [CC BY 4.0 许可](https://creativecommons.org/licenses/by/4.0/)条款下提供的公开 [DB-IP 城市级数据集](https://github.com/sapics/ip-location-db#db-ip-database-update-monthly)。

### 用 url() 预览 IP 地理定位数据

从[项目 readme](https://github.com/sapics/ip-location-db#csv-format) 可以看到，数据的结构如下：

```sql
| ip_range_start | ip_range_end | country_code | state1 | state2 | city | postcode | latitude | longitude | timezone |
```

既然知道结构，我们就先用 [url()](https://clickhouse.com/docs/en/sql-reference/table-functions/url) 表函数，在 ClickHouse Cloud 的 SQL 控制台里瞄一眼数据：

```sql
select
    *
from
    url(
        'https://raw.githubusercontent.com/sapics/ip-location-db/master/dbip-city/dbip-city-ipv4.csv.gz',
        'CSV',
        '
            ip_range_start IPv4,
            ip_range_end IPv4,
            country_code Nullable(String),
            state1 Nullable(String),
            state2 Nullable(String),
            city Nullable(String),
            postcode Nullable(String),
            latitude Float64,
            longitude Float64,
            timezone Nullable(String)
        '
    )
limit
    20;
```

![用 url() 预览 DB-IP 数据](https://clickhouse.com/uploads/db_ip_42ad2cc3ad.png)

为了让后面的操作省事，我们用 [`URL()`](https://clickhouse.com/docs/en/engines/table-engines/special/url) 表引擎建一个带字段名的 ClickHouse 表对象：

```sql
create table locip_url(
    ip_range_start IPv4,
    ip_range_end IPv4,
    country_code Nullable(String),
    state1 Nullable(String),
    state2 Nullable(String),
    city Nullable(String),
    postcode Nullable(String),
    latitude Float64,
    longitude Float64,
    timezone Nullable(String)
) engine=URL('https://raw.githubusercontent.com/sapics/ip-location-db/master/dbip-city/dbip-city-ipv4.csv.gz', 'CSV');
```

![locip_url 的表结构](https://clickhouse.com/uploads/dbip_table_0d61628fe2.png)

顺便看一下数据集里有多少条记录：

```sql
select count() from locip_url;
```

![数据集行数](https://clickhouse.com/uploads/db_ip_counts_b91e94e514.png)

### 用位函数把 IP 区间转换成 CIDR 表示法

因为 `ip_trie` 字典要求 IP 地址区间用 CIDR 表示法表达，我们需要转换 `ip_range_start` 和 `ip_range_end`。作为参考，这里是[维基百科对 CIDR 表示法的简要说明](https://en.wikipedia.org/wiki/Classless_Inter-Domain_Routing)：

> 这些分组通常称为 CIDR 块，它们在 IP 地址的二进制表示中共享一段起始位。IPv4 CIDR 块用类似 IPv4 地址的语法标识：一个点分十进制地址，后跟一个斜杠，再跟一个 0 到 32 的数字，即 `a.b.c.d/n`。点分十进制部分是 IPv4 地址。斜杠后面的数字是前缀长度，即从地址的最高有效位开始数的共享起始位数。只强调网络大小时，表示法中的地址部分通常被省略。因此，`/20` 块就是一个前缀长度未指明的 20 位 CIDR 块。
>
> 一个 IP 地址属于某个 CIDR 块，当且仅当该地址的前 n 位与 CIDR 前缀相同，此时称该地址匹配该 CIDR 前缀。IPv4 地址是 32 位，所以 n 位 CIDR 前缀留下 32 − n 位不匹配，这意味着有 2^(32−n) 个 IPv4 地址匹配给定的 n 位 CIDR 前缀。

要为我们手上的 IP 区间生成 CIDR 表达式，需要逐位比较区间的起止地址，找出不匹配的位，然后求出能覆盖整个区间的最小 CIDR 块。下图演示了这一点：

![CIDR 区间计算示意](https://clickhouse.com/uploads/cidr_range_calculation_398d9ddf49.png)

图中可以看到，示例 IP 区间（`161.123.218.0` → `161.123.220.255`）包含 768 个可能的地址，横跨三个 /24 块、两个 /23 块、两个 /22 块。因此，能包含这个区间的最小 CIDR 块是一个 /21 块（含 2048 个地址）。令人惊讶的是，整套计算只用 ClickHouse 支持的几个位运算和数学函数就能完成。

![位运算推导示意](https://clickhouse.com/uploads/cidr_bitwise_5c078aad31.png)

先来看 `bitXor()` 函数，它对两个数执行按位异或并返回结果。异或逐位比较两个数：不同则输出 1，相同则输出 0。例如表达式 `bitXor(5,3)` 的结果是 `6`，因为 5 的二进制是 `101`、3 是 `011`，逐位比较得到 `110`，也就是十进制的 6。我们把 IP 转成整数后套用 `bitXor()` 看看——注意 ClickHouse 会自动把 `bitXor()` 的输出转成十进制形式，所以我们额外加了一列来展示底层的二进制表达式：

```sql
select
    ip_range_start,
    ip_range_end,
    bitXor(ip_range_start, ip_range_end) as xor,
    bin(xor) as xor_binary
from
    locip_url
limit
    20;
```

![bitXor 的结果](https://clickhouse.com/uploads/bit_Xor_cidr_d388198adf.png)

从这里可以看出，`bitXor()` 会返回我们区间内的地址数量（例如 `1.0.0.0` 到 `1.0.0.255` 之间是 255）。

![未匹配位数示意](https://clickhouse.com/uploads/cidr_unmatched_digits_ca3209c3d7.png)

接下来我们用 `log2()` 和 `ceil()` 来数出「从第一个不匹配位开始有多少个二进制位」。同时还要处理区间起止相同（`xor` 为 0）的情况，因为 `log2(0)` 无定义：

```sql
select
    ip_range_start,
    ip_range_end,
    bitXor(ip_range_start, ip_range_end) as xor,
    bin(xor) as xor_binary,
    if(xor != 0, ceil(log2(xor)), 0) as unmatched,
    32-unmatched as cidr_suffix
from
    locip_url
limit
    20;
```

![计算 cidr_suffix](https://clickhouse.com/uploads/cidr_suffix_query_13217669e9.png)

在上面的结果里，`unmatched` 字段实际上计算的是 `bitXor()` 输出中第一个 `1` 位的位置。用 32 减去这个值，就得到我们的 CIDR 块大小（后缀）。

![bitNot 与 bitAnd](https://clickhouse.com/uploads/cidr_bitwise_not_and_29f829107b.png)

接下来要确定 CIDR 块的起始地址，因为它常常与我们区间的起始地址不同，块越大差异越明显。做法是对 CIDR 块内的地址总数做一次[按位取反](https://docs.oracle.com/cd/E41183_01/DR/Bitnot.html) `bitNot()`，这个总数可以写成 `pow(2, n) - 1`，其中 `n` 就是上面的 `unmatched` 值。然后把结果与我们 IP 区间的起始地址做一次[按位与](https://support.apple.com/guide/functions/bitand-ffae6d40a070/web#:~:text=The%20BITAND%20function%20returns%20the%20bitwise%20AND%20of%20two%20numbers.&text=value%2D1%3A%20The%20first%20number,%2D2%3A%20The%20second%20number.) `bitAnd()`，找出两个表达式中同时为 1 的位。结果先转成 `UInt64`，再套 `toIPv4()`，就还原成了 IPv4 地址：

```sql
select
    ip_range_start,
    ip_range_end,
    bitXor(ip_range_start, ip_range_end) as xor,
    bin(xor) as xor_binary,
    if(xor != 0, ceil(log2(xor)), 0) as unmatched,
    32 - unmatched as cidr_suffix,
    toIPv4(bitAnd(bitNot(pow(2, unmatched) - 1), ip_range_start)::UInt64) as cidr_address
from
    locip_url
limit
    20;
```

![计算 cidr_address](https://clickhouse.com/uploads/cidr_range_query_1c3caa65d1.png)

最后，把 CIDR 地址和后缀拼成一个字符串。为了让语句干净一些，我们把所有中间表达式挪进 `WITH` 子句：

```sql
with
    bitXor(ip_range_start, ip_range_end) as xor,
    if(xor != 0, ceil(log2(xor)), 0) as unmatched,
    32 - unmatched as cidr_suffix,
    toIPv4(bitAnd(bitNot(pow(2, unmatched) - 1), ip_range_start)::UInt64) as cidr_address
select
    ip_range_start,
    ip_range_end,
    concat(toString(cidr_address),'/',toString(cidr_suffix)) as cidr
from
    locip_url
limit
    20;
```

![最终的 CIDR 结果](https://clickhouse.com/uploads/cidr_final_query_f5a8fb03d9.png)

### 导入转换后的 IP 地理定位数据

对我们的用途而言，只需要 IP 区间、国家码和经纬度，所以新建一张表，把 IP 地理定位数据插进去：

```sql
create table locip (
   cidr String,
   latitude Float64,
   longitude Float64,
   country_code String
)
engine = MergeTree()
order by cidr;

insert into
    locip
with
    bitXor(ip_range_start, ip_range_end) as xor,
    if(xor != 0, ceil(log2(xor)), 0) as unmatched,
    32 - unmatched as cidr_suffix,
    toIPv4(bitAnd(bitNot(pow(2, unmatched) - 1), ip_range_start)::UInt64) as cidr_address
select
    concat(toString(cidr_address),'/',toString(cidr_suffix)) as cidr,
    latitude,
    longitude,
    country_code
from
    locip_url
```

## 为 IP 地理定位数据创建 `ip_trie` 字典

要在 ClickHouse 里做低延迟的 IP 查找，我们用字典把 IP 地理定位数据的 `key -> attributes` 映射存在内存里。ClickHouse 提供 `ip_trie` [字典结构](https://clickhouse.com/docs/en/sql-reference/dictionaries#ip_trie)，把网络前缀（CIDR 块）映射到经纬度和国家码：

```sql
create dictionary ip_trie (
   cidr String,
   latitude Float64,
   longitude Float64,
   country_code String
)
primary key cidr
source(clickhouse(table 'locip'))
layout(ip_trie)
lifetime(3600);
```

![创建 ip_trie 字典](https://clickhouse.com/uploads/dictionary_create_query_9b10177087.png)

先确认一下字典里的数据是否都正确加载了，快速看一眼：

```sql
select * from ip_trie limit 20;
```

![ip_trie 中的行](https://clickhouse.com/uploads/ip_trie_rows_f0b43e6749.png)

ClickHouse 中的字典会基于底层表数据和上面用到的 [`lifetime` 子句](https://clickhouse.com/docs/en/sql-reference/dictionaries#dictionary-updates)定期刷新。要让我们这份 IP 地理定位字典反映 DB-IP 数据集的最新变化，只需把带转换的查询重新从远程表 `locip_url` 插入 `locip` 表即可。

> 💡 **译注**：为什么用 `lifetime(3600)` 而不是让它实时？因为字典的本质是「用内存换延迟」——`ip_trie` 把整棵前缀树加载进内存，查一次是内存里的多级比较，比每次去查 `locip` 表快几个数量级。代价是它有一份快照，最长滞后一个 `lifetime`。IP 库每月才更新一次，所以 3600 秒的陈旧度完全可以接受；如果你的风控场景对「新分配的 IP 段」敏感，可以把这个值调小，但要意识到每次重建都会占一次内存分配的峰值。

## 从 `ip_trie` 字典执行 IP 查找

现在 IP 地理定位数据已经加载进 `ip_trie` 字典（字典名恰好也叫 `ip_trie`），可以开始做 IP 地理定位了。用 `dictGet` 函数即可：

```sql
dictGet(
   '<dictionary name>',
   ('field1','field2', .. .'fieldN'),
   <ip address in type IPV4 or UInt>
)
```

先来查单个 IP：

![单次 dictGet](https://clickhouse.com/uploads/dict_Get_3e9d4f1b31.png)

可以看到，`dictGet` 返回一个元组，包含该 IP 在字典里对应记录的所有指定字段。现在把这次查找应用到一张包含大量 IP 地址的表上。这个演示里我们用 SEC [发布的「EDGAR Log File Data Sets」](https://www.sec.gov/about/data/edgar-log-file-data-sets)数据集中摘出的一段：

```sql
select
    datetime,
    ip,
    accession,
    extention,
    dictGet(
        'ip_trie',
        ('country_code', 'latitude', 'longitude'),
        ip
    ) as geo_info
from
    edgar
where
    geo_info.1 != ''
limit
    1000;
```

![带地理信息的查询结果](https://clickhouse.com/uploads/dict_Get_Geo_507fbb6f66.png)

这类数据用聚合来解读总是好得多，所以再写一条查询，看看访问日志事件按国家的分布：

```sql
select
    dictGet(
        'ip_trie',
        ('country_code', 'latitude', 'longitude'),
        ip
    ).1 as country,
    formatReadableQuantity(count()) as num_requests
from edgar
where country != ''
group by country
order by count() desc
```

![按国家的聚合结果](https://clickhouse.com/uploads/dict_Get_Agg_c304ad2a8b.png)

## 为可视化聚合地理空间数据

Grafana、Metabase 这类工具能帮我们从经纬度坐标生成地理可视化，但有个两难：在地图上绘制上千万个点代价高到不可行。所以我们需要在渲染可视化之前先把地理数据结果集预聚合。做法是用 [`geohashEncode()`](https://clickhouse.com/docs/en/sql-reference/functions/geo/geohash#geohashencode) 以较小的 `precision` 参数从坐标生成 geohash，对这个哈希做聚合，再用 `count()` 配合对数归一化 `log10()` 来表达密度，同时保证热度分数缩放到合适的范围：

```sql
with coords as (
    select
        dictGet(
            'ip_trie',
            ('latitude', 'longitude'),
            ip
        ) as coords,
        coords.1 as latitude,
        coords.2 as longitude,
        geohashEncode(longitude,latitude,4) as hash
    from
        edgar
    where
        longitude != 0
        and latitude != 0
)
select
    hash,
    count() as heat,
    round(log10(heat),2) as adj_heat
from
    coords
group by
    hash
```

![geohash 聚合结果](https://clickhouse.com/uploads/dict_Geo_Hash_02a40f61e0.png)

通过 geohash，我们把 **2000 万+ 条记录压缩成了约 6300 个结果**。把这条查询接进 Grafana 驱动一个 `Geo Map` 图表面板，就能得到丰富的可视化：

![Grafana 中的 Geo Map](https://clickhouse.com/uploads/grafana_geo_hash_7d8ef9e91b.png)

注意：我们还可以在 Grafana 的查询里加上 `$__timeFilter()` 宏，把结果限定在特定的时间筛选范围内。想了解如何把 Grafana 和 ClickHouse 结合起来用，可以读[这篇博客](https://clickhouse.com/blog/visualizing-data-with-grafana)。[在 Metabase 里也能做到类似效果](https://clickhouse.com/blog/visualizing-data-with-metabase)。

## 总结

- **`ip_trie` 的价值是「内存里的前缀树」**：把 CIDR → 属性的映射加载进内存，`dictGet()` 单次调用就是一次前缀匹配，不需要外部 GeoIP 服务，也不会产生网络往返。
- **起止地址到 CIDR 是四步固定套路**：`xor = bitXor(start, end)` → `unmatched = ceil(log2(xor))` → `cidr_suffix = 32 - unmatched` → `cidr_address = toIPv4(bitAnd(bitNot(pow(2, unmatched) - 1), start))`。起止相同（`xor = 0`）时必须单独返回 0，否则 `log2(0)` 会报错。
- **CIDR 折算是向上取整**：区间不一定恰好对齐到 CIDR 边界，所以得到的是「能装下这个区间的最小块」，会包含一些不属于原区间的地址。文中 `161.123.218.0`–`161.123.220.255` 折成 `/21`（2048 个地址）就是这个道理。
- **可变数据源用 `lifetime` 而不是实时**：字典最长滞后一个 `lifetime`（本文 3600 秒）。IP 库按月度更新，用大值没问题；对时效敏感的场景才需要调小。
- **可视化前必须降维**：直接画两千万个点不可行，`geohashEncode(lon, lat, 4)` 聚合后只剩约 6300 个点，再用 `log10()` 压一下量级差异，地图才不会变成一片饱和的红。`precision` 越小格子越大，可以按地图缩放级别调。
- **一个易踩的坑**：坐标里存在 `0,0`（大西洋上的「空岛」）这类无效值，查询里要先 `where longitude != 0 and latitude != 0` 过滤掉，否则地图上会多出一团不存在的数据。
