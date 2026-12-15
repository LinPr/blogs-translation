# 发布 adsb.exposed：用 ClickHouse 对 ADS-B 飞行数据做交互式可视化与分析

> 原文标题：Announcing adsb.exposed - Interactive Visualization and Analytics on ADS-B Flight Data with ClickHouse
> 原文链接：https://clickhouse.com/blog/interactive-visualization-analytics-adsb-flight-data-with-clickhouse
> 发布日期：2024-04-24
> 原文作者：Alexey Milovidov

---

## 核心要点

- `adsb.exposed` 是一个单页 HTML 应用，不用任何 JavaScript 框架、源码未压缩，靠 Leaflet 的 `GridLayer` 覆写 `createTile`，把每个地图瓦片画成一块 Canvas。
- 截至 2024 年 3 月 29 日，`planes_mercator` 表有 **444.7 亿行**、占 **1.6 TB** 磁盘，并且持续写入；对 ClickHouse 而言这个量级「很小」。
- 每个瓦片是 **1024×1024** 像素，查询以 `RowBinary` 返回逐像素的 RGBA，即 **1,048,576 行 × 4 字节 = 4 MiB**；HTTP 响应再叠 ZSTD 压缩，压原始位图的效果比 PNG 还好。
- 三级采样表（100% / 10% / 1%）由物化视图用 `rand() % 10`、`rand() % 100` 分流，前端先要 1% 的数据拿到即时反馈，再逐级补齐到全量，形成渐进加载。
- 建表时用 `MATERIALIZED` 列把经纬度换成 Web-Mercator 投影的 `UInt32` 坐标，`ORDER BY (mortonEncode(mercator_x, mercator_y), time)` 配合 `minmax` 跳过索引，让「查一个瓦片」只读真正需要的那部分数据。
- SQL 末尾的 `WITH FILL` 把没有飞机的像素补零，保证返回的位图严格是 1024×1024，前端可以无脑 `putImageData`。

## 导读

这篇文章回答一个看起来像玩具、实则很硬的问题：能不能把几百亿条飞机位置记录当场变成一张可交互的地图，而不用预先渲染任何一层瓦片？作者的答案是让浏览器直接发 SQL 给 ClickHouse，数据库返回的不是聚合数字而是**像素**。文章把实现拆成四块讲：Leaflet 怎么接管瓦片渲染、查询怎么把瓦片坐标变成像素下标、表结构怎么让这种查询便宜、以及 Cloud 侧怎么靠多副本和故障注入保持可用。读完你能带走一套「结构化日志/时序数据 → 即时图像」的完整手法，也能理解为什么列存数据库适合干这种事：它按需读的那一小段数据，恰好就是一张瓦片。

---

你大概听说过 Flight Radar 这个实时航班跟踪地图，也曾经跟着天上的飞机看得很起劲。但在这篇文章里，我们要介绍一个更酷的东西！！

ADS-B（Automatic Dependent Surveillance-Broadcast）是一种用来广播各类飞行数据的无线电协议。我们的联合创始人兼 CTO Alexey Milovidov 基于这些数据做了一个交互式可视化与分析工具。别的不说，他顺手发明了一种全新的艺术形式。

![newyork.png](https://clickhouse.com/uploads/newyork_4b4291b34f.png)
[曼哈顿上空的直升机](https://adsb.exposed/?zoom=12&lat=40.7168&lng=285.9893&query=e18e8c8d6a1db73c63953798ad8919a9)

这个网站聚合并可视化了海量的空中交通数据。数据存放在一个 [ClickHouse](https://github.com/ClickHouse/ClickHouse/) 数据库里，查询是即时发出的。你可以用自定义 SQL 调整可视化效果，从 500 亿条记录一路下钻到单条记录。结果就是一些相当壮观的图像！

本文主要讲这个 demo 是怎么做出来的，但如果你想直接看，可以[跳到文末](/blog/interactive-visualization-analytics-adsb-flight-data-with-clickhouse#awesome-visualizations)欣赏那些让人掉下巴的画面。

另一个选择是访问 [https://adsb.exposed](https://adsb.exposed)，找到你所在城市的可视化图，然后分享到社交媒体上！我们会给最美的一张图送一件 ClickHouse T 恤，获奖者将在 4 月 30 日的[下一次社区电话会议](https://clickhouse.com/company/events/v24-4-community-release-call)上公布。

这个 demo 的完整源码在[这里](https://github.com/ClickHouse/adsb.exposed?tab=readme-ov-file)。

## 怎样获取 ADS-B 数据？

ADS-B 由安装在飞机上（也不只是飞机上）的「应答机」广播。这个协议不加密，对收集、使用或再分发这些数据没有任何限制。大多数客机有义务广播这些数据，某些国家的滑翔机、无人机甚至机场地面车辆也在广播。军用飞机和私人轻型飞机可能广播，也可能不广播。

你也可以用自己的无线电接收机（例如 SDR 形态的设备）从空气中直接收集这些数据，不过你的接收机只能看到所在位置特定范围内的数据。市面上有共享和交换这类数据的平台。有些平台邀请参与者贡献数据，但用商业授权的方式限制数据的再分发。飞机广播出来的原始数据本质上属于公有领域，但公司可以基于这些数据生产衍生作品并对其授权。

我们用了两个数据源：[ADSB.lol](https://www.adsb.lol/)（提供不受限制的完整历史数据：每天 3000 万到 5000 万条记录，自 2023 年起以 [Open Database License](https://github.com/adsblol/globe_history_2024/blob/main/LICENSE-ODbL.txt) 提供）和 [ADSB-Exchange](https://www.adsbexchange.com/products/historical-data/)（只提供每月第一天的数据样本：每天约 12 亿条记录，覆盖更全）。

> 另一个很有前景的数据源 [airplanes.live](https://airplanes.live/) 已经被我们注意到。作者提出可以为非商业用途提供历史数据和实时数据。它的覆盖范围和数据质量都很好，我们将在接下来几天内接入。

## 实现细节

这个网站就是一个 HTML 页面。它没有用 JavaScript 框架，源码也没有压缩，所以读起来很容易。

### 渲染地图

地图用 [Leaflet](https://github.com/Leaflet/Leaflet/) 库分两层显示。背景层用 OpenStreetMap 的瓦片生成一张常规的地理底图。主图层则把可视化叠加在背景图之上。

可视化图层使用一个 `GridLayer`，配上自定义的回调函数 `createTile`，在需要时即时生成 Canvas 元素：

```javascript
L.GridLayer.ClickHouse = L.GridLayer.extend({
	createTile: function(coords, done) {
    	let tile = L.DomUtil.create('canvas', 'leaflet-tile');
    	tile.width = 1024;
    	tile.height = 1024;
    	render(this.options.table, this.options.priority, coords, tile).then(err => done(err, tile));
    	return tile;
	}
});

const layer_options = {
	tileSize: 1024,
	minZoom: 2,
	maxZoom: 19,
	minNativeZoom: 2,
	maxNativeZoom: 16,
	attribution: '(c) Alexey Milovidov, ClickHouse, Inc. (data: adsb.lol, adsbexchange.com)'
};
```

每个瓦片的分辨率都是 1024×1024，这样可以把对数据库的请求数压下来。

渲染函数用 JavaScript 的 `fetch` 调用 ClickHouse 的 HTTP API 发起查询：

```javascript
const query_id = `${uuid}-${query_sequence_num}-${table}-${coords.z - 2}-${coords.x}-${coords.y}`;
const hosts = getHosts(key);
const url = host => `${host}/?user=website&default_format=RowBinary` +
	`&query_id=${query_id}&replace_running_query=1` +
	`&param_table=${table}&param_sampling=${[0, 100, 10, 1][priority]}` +
	`&param_z=${coords.z - 2}&param_x=${coords.x}&param_y=${coords.y}`;

progress_update_period = 1;
const response = await Promise.race(hosts.map(host => fetch(url(host), { method: 'POST', body: sql })));
```

用户可以在页面上用表单当场编辑 SQL 查询来调整可视化。这个参数化查询接受瓦片坐标（x、y）和缩放级别作为参数。

查询以 `RowBinary` 格式返回图像每个像素的 RGBA 值（1024×1024 像素，即 1,048,576 行，每行 4 字节，单个瓦片总计 4 MiB）。只要浏览器支持，HTTP 响应会使用 ZSTD 压缩。我们注意到一个很有意思的现象：对原始像素位图做 ZSTD 压缩，效果比 PNG 还好！（不过想想也不意外。）

虽然图像数据通常能被压到几分之一，但仍然有几百 MB 要过网络。这就是为什么网络差的时候这个服务会显得慢。

```javascript
let ctx = tile.getContext('2d');
let image = ctx.createImageData(1024, 1024, {colorSpace: 'display-p3'});
let arr = new Uint8ClampedArray(buf);

for (let i = 0; i < 1024 * 1024 * 4; ++i) { image.data[i] = arr[i]; }

ctx.putImageData(image, 0, 0, 0, 0, 1024, 1024);
```

数据以「Display P3」色彩空间画到 canvas 上，这样在支持的浏览器里能获得更宽的色域。

我们用了三张不同细节层次的表：`planes_mercator` 含 100% 的数据，`planes_mercator_sample10` 含 10%，`planes_mercator_sample100` 含 1%。加载从 1% 采样开始，这样即使是在渲染整个世界，也能立刻给出响应。第一层细节加载完成后，它继续请求 10% 那一层，然后才推进到 100% 的全量数据。这就产生了很漂亮的渐进加载效果。

{{< figure src="/images/posts/clickhouse/blog-0566-interactive-visualization-analytics-adsb-flight-data-with-clickhouse/01-flow.svg" caption="adsb.exposed 的数据链路：两个公开数据源写入 planes_mercator，物化视图按 rand() 采样出 10% 与 1% 两张派生表，浏览器以 SQL 带上 z/x/y 参数请求瓦片，拿回 RowBinary 像素后画进 Canvas，先渲染 1% 再逐级补到全量。" >}}

图像的像素数据也会在客户端缓存，用的就是一个简单的 JavaScript 对象：

```javascript
if (!cached_tiles[key]) cached_tiles[key] = [];
/// If there is a higer-detail tile, skip rendering of this level of detal.
if (cached_tiles[key][priority + 1]) return;
buf = cached_tiles[key][priority];
```

唯一的缺点是：浏览一段时间之后，页面会吃掉太多内存——这是后续版本要解决的问题。

### 数据库与查询

按 ClickHouse 的标准，这个数据库很小。截至 2024 年 3 月 29 日，`planes_mercator` 表有 444.7 亿行，并且在持续写入新记录。它占用 1.6 TB 磁盘空间。

表结构如下（可以在 [setup.sql](https://github.com/ClickHouse/adsb.exposed/blob/main/setup.sql) 源码里读到）：

```sql
CREATE TABLE planes_mercator
(
    `mercator_x` UInt32 MATERIALIZED 4294967295 * ((lon + 180) / 360),
    `mercator_y` UInt32 MATERIALIZED 4294967295 * ((1 / 2) - ((log(tan(((lat + 90) / 360) * pi())) / 2) / pi())),
    `time` DateTime64(3),
    `date` Date,
    `icao` String,
    `r` String,
    `t` LowCardinality(String),
    `dbFlags` Int32,
    `noRegData` Bool,
    `ownOp` LowCardinality(String),
    `year` UInt16,
    `desc` LowCardinality(String),
    `lat` Float64,
    `lon` Float64,
    `altitude` Int32,
    `ground_speed` Float32,
    `track_degrees` Float32,
    `flags` UInt32,
    `vertical_rate` Int32,
    `aircraft_alert` Int64,
    `aircraft_alt_geom` Int64,
    `aircraft_gva` Int64,
    `aircraft_nac_p` Int64,
    `aircraft_nac_v` Int64,
    `aircraft_nic` Int64,
    `aircraft_nic_baro` Int64,
    `aircraft_rc` Int64,
    `aircraft_sda` Int64,
    `aircraft_sil` Int64,
    `aircraft_sil_type` LowCardinality(String),
    `aircraft_spi` Int64,
    `aircraft_track` Float64,
    `aircraft_type` LowCardinality(String),
    `aircraft_version` Int64,
    `aircraft_category` Enum8('A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'B0', 'B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'C0', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', ''),
    `aircraft_emergency` Enum8('', 'none', 'general', 'downed', 'lifeguard', 'minfuel', 'nordo', 'unlawful', 'reserved'),
    `aircraft_flight` LowCardinality(String),
    `aircraft_squawk` String,
    `aircraft_baro_rate` Int64,
    `aircraft_nav_altitude_fms` Int64,
    `aircraft_nav_altitude_mcp` Int64,
    `aircraft_nav_modes` Array(Enum8('althold', 'approach', 'autopilot', 'lnav', 'tcas', 'vnav')),
    `aircraft_nav_qnh` Float64,
    `aircraft_geom_rate` Int64,
    `aircraft_ias` Int64,
    `aircraft_mach` Float64,
    `aircraft_mag_heading` Float64,
    `aircraft_oat` Int64,
    `aircraft_roll` Float64,
    `aircraft_tas` Int64,
    `aircraft_tat` Int64,
    `aircraft_true_heading` Float64,
    `aircraft_wd` Int64,
    `aircraft_ws` Int64,
    `aircraft_track_rate` Float64,
    `aircraft_nav_heading` Float64,
    `source` LowCardinality(String),
    `geometric_altitude` Int32,
    `geometric_vertical_rate` Int32,
    `indicated_airspeed` Int32,
    `roll_angle` Float32,
    INDEX idx_x mercator_x TYPE minmax GRANULARITY 1,
    INDEX idx_y mercator_y TYPE minmax GRANULARITY 1
)
ENGINE = MergeTree
ORDER BY (mortonEncode(mercator_x, mercator_y), time)
```

这个 schema 里的 `lat` 和 `lon` 通过 [MATERIALIZED 列](https://clickhouse.com/docs/en/sql-reference/statements/alter/column#materialize-column)自动转换成 Web-Mercator 投影下的坐标。这是 Leaflet 软件以及互联网上大多数地图使用的投影。Mercator 坐标以 `UInt32` 存储，因此在 SQL 查询里做瓦片坐标和缩放级别的算术运算是件轻松的事。

Web Mercator 的 Morton 曲线让表按坐标排序，再配合 [minmax 索引](https://clickhouse.com/docs/en/optimize/skipping-indexes)，查询某个瓦片时就只需要读它需要的那部分数据。

> 💡 **译注**：为什么要绕一圈用 Morton 曲线，而不是直接 `ORDER BY (mercator_y, mercator_x)`？因为瓦片是二维的方块，而排序键只能按一维顺序排。按 y 再按 x 排序时，同一个瓦片内所有行的数据在磁盘上不是一个连续区间，而是被「同 y 但不属于这个瓦片」的行切成很多小段，`minmax` 索引只能以 granule 为单位裁剪，切得越碎命中率越低。Morton 曲线（Z-order）把二维坐标交错编码成一个整数，二维上相邻的点在一维上也基本相邻，一个瓦片的数据就落成少数几段连续区间。这就是为什么 `ORDER BY` 里写的是 `mortonEncode(mercator_x, mercator_y)` 而不是两个坐标列。

不同细节层次的表用[物化视图](https://clickhouse.com/docs/en/guides/developer/cascading-materialized-views)来产出：

```sql
CREATE TABLE planes_mercator_sample10 AS planes_mercator;

CREATE TABLE planes_mercator_sample100 AS planes_mercator;

CREATE MATERIALIZED VIEW view_sample10 TO planes_mercator_sample10
AS SELECT *
FROM planes_mercator
WHERE (rand() % 10) = 0;

CREATE MATERIALIZED VIEW view_sample100 TO planes_mercator_sample100
AS SELECT *
FROM planes_mercator
WHERE (rand() % 100) = 0;
```

### 使用 ClickHouse Cloud

我们用的是 [ClickHouse Cloud](https://clickhouse.com/cloud) 上 staging 环境里的一个服务。staging 环境用来测试新的 ClickHouse 版本，以及我们实现的新类型的基础设施。

例如，我们可以试不同规格的机器、不同规模的集群，也可以测试正在开发中的新特性，比如分布式缓存。

staging 环境还会做故障注入：我们按一定概率中断网络连接，确认服务仍能正常工作。更进一步，它还实践混沌工程：随机杀掉 `clickhouse-server` 和 `clickhouse-keeper` 的各种机器，也随机把服务扩缩到不同的机器数。这个项目就是这样帮助我们服务的开发与测试的。

最后，请求会被同时负载均衡到一个备份服务上，哪个服务先返回就用哪个。这样我们就能一边用 staging 环境，一边避免停机。

### 示例查询：波音 vs. 空客

看看下面这个还挺应景的可视化：[「Boeing vs. Airbus」](https://adsb.exposed/?zoom=3&lat=14.4347&lng=26.0156&query=ecd939dcdb623a87a0965dd7985c7646)。

[![ADS-B 可视化](https://clickhouse.com/uploads/boeing_vs_airbus_04895d9640.png)](https://adsb.exposed/?zoom=3&lat=14.4347&lng=26.0156&query=ecd939dcdb623a87a0965dd7985c7646)

我们来看看这个可视化背后的 SQL 查询：

```sql
WITH
	bitShiftLeft(1::UInt64, {z:UInt8}) AS zoom_factor,
	bitShiftLeft(1::UInt64, 32 - {z:UInt8}) AS tile_size,

	tile_size * {x:UInt16} AS tile_x_begin,
	tile_size * ({x:UInt16} + 1) AS tile_x_end,

	tile_size * {y:UInt16} AS tile_y_begin,
	tile_size * ({y:UInt16} + 1) AS tile_y_end,

	mercator_x >= tile_x_begin AND mercator_x < tile_x_end
	AND mercator_y >= tile_y_begin AND mercator_y < tile_y_end AS in_tile,

	bitShiftRight(mercator_x - tile_x_begin, 32 - 10 - {z:UInt8}) AS x,
	bitShiftRight(mercator_y - tile_y_begin, 32 - 10 - {z:UInt8}) AS y,

	y * 1024 + x AS pos,

	count() AS total,
	sum(desc LIKE 'BOEING%') AS boeing,
	sum(desc LIKE 'AIRBUS%') AS airbus,
	sum(NOT (desc LIKE 'BOEING%' OR desc LIKE 'AIRBUS%')) AS other,

	greatest(1000000 DIV {sampling:UInt32} DIV zoom_factor, total) AS max_total,
	greatest(1000000 DIV {sampling:UInt32} DIV zoom_factor, boeing) AS max_boeing,
	greatest(1000000 DIV {sampling:UInt32} DIV zoom_factor, airbus) AS max_airbus,
	greatest(1000000 DIV {sampling:UInt32} DIV zoom_factor, other) AS max_other,

	pow(total / max_total, 1/5) AS transparency,

	255 * (1 + transparency) / 2 AS alpha,
	pow(boeing, 1/5) * 256 DIV (1 + pow(max_boeing, 1/5)) AS red,
	pow(airbus, 1/5) * 256 DIV (1 + pow(max_airbus, 1/5)) AS green,
	pow(other, 1/5) * 256 DIV (1 + pow(max_other, 1/5)) AS blue

SELECT round(red)::UInt8, round(green)::UInt8, round(blue)::UInt8, round(alpha)::UInt8
FROM {table:Identifier}
WHERE in_tile
GROUP BY pos ORDER BY pos WITH FILL FROM 0 TO 1024*1024
```

查询的第一部分计算 `in_tile` 条件，用于在 `WHERE` 段里筛选出落在所请求瓦片内的数据。接着计算颜色：alpha、red、green、blue。它们用 [`pow`](https://clickhouse.com/docs/en/sql-reference/functions/math-functions#pow) 函数调整以获得更好的均匀性，钳制到 `0..255` 区间，再转成 `UInt8`。采样参数参与调整，使细节层次更低的查询返回的画面在相对颜色上基本一致。我们按像素坐标 `pos` 分组，并在 `ORDER BY` 里用上 [WITH FILL 修饰符](https://clickhouse.com/docs/en/sql-reference/statements/select/order-by#order-by-expr-with-fill-modifier)，把没有数据的像素位置补零。最终就得到一张尺寸严格为 1024×1024 的 RGBA 位图。

### 报表

如果你用右键或选择工具圈出一块区域，它就会针对这块区域从数据库生成一份报表。做法非常直接。比如下面是查飞机型号 Top 榜的查询：

```javascript
const sql_types = `
	WITH mercator_x >= {left:UInt32} AND mercator_x < {right:UInt32}
    	AND mercator_y >= {top:UInt32} AND mercator_y < {bottom:UInt32} AS in_tile
	SELECT t, anyIf(desc, desc != '') AS desc, count() AS c
	FROM {table:Identifier}
	WHERE t != '' AND ${condition}
	GROUP BY t
	ORDER BY c DESC
	LIMIT 100`;
```

报表按航班号、机型、注册号（机身编号）和机主分别计算。你可以点击任意一项，它会给主 SQL 查询加上一个过滤条件。比如点 `A388`，画面就只显示 Airbus 380-800。

另外还有个彩蛋：把鼠标移到某个机型上，它会去调 Wikipedia API，试着找一张这种飞机的照片。不过 Wikipedia 上经常找到的是别的东西。

### 保存查询

你可以编辑查询然后分享链接。查询会被转换成一个 128 位哈希，存进同一个 ClickHouse 数据库：

```javascript
async function saveQuery(text) {
	const sql = `INSERT INTO saved_queries (text) FORMAT RawBLOB`;
	const hosts = getHosts(null);
	const url = host => `${host}/?user=website_saved_queries&query=${encodeURIComponent(sql)}`;
	const response = await Promise.all(hosts.map(host => fetch(url(host), { method: 'POST', body: text })));
}

async function loadQuery(hash) {
	const sql = `SELECT text FROM saved_queries WHERE hash = unhex({hash:String}) LIMIT 1`;
	const hosts = getHosts(null);
	const url = host => `${host}/?user=website_saved_queries&default_format=JSON&param_hash=${hash}`;
	const response = await Promise.race(hosts.map(host => fetch(url(host), { method: 'POST', body: sql })));
	const data = await response.json();
	return data.data[0].text;
}
```

这些查询我们用了另一个用户 `website_saved_queries`，配了不同的访问控制和配额。

### 进度条

显示一根进度条、告诉用户已经处理了多少行、多少字节，体验很好。

```javascript
const sql = `SELECT
        	sum(read_rows) AS r,
        	sum(total_rows_approx) AS t,
        	sum(read_bytes) AS b,
        	r / max(elapsed) AS rps,
        	b / max(elapsed) AS bps,
        	formatReadableQuantity(r) AS formatted_rows,
        	formatReadableSize(b) AS formatted_bytes,
        	formatReadableQuantity(rps) AS formatted_rps,
        	formatReadableSize(bps) AS formatted_bps
    	FROM clusterAllReplicas(default, system.processes)
    	WHERE user = 'website' AND startsWith(query_id, {uuid:String})`;

	const hosts = getHosts(uuid);
	const url = host => `${host}/?user=website_progress&default_format=JSON&param_uuid=${uuid}`;

	let responses = await Promise.all(hosts.map(host => fetch(url(host), { method: 'POST', body: sql })));
	let datas = await Promise.all(responses.map(response => response.json()));
```

我们跨集群所有服务器查询 `system.processes` 表。它显示的进度并不精确，因为并行请求了很多瓦片、很多查询，有些已经结束、有些还在跑。这条查询只能看到正在执行的查询，所以统计出的已处理记录数会低于实际值。

我们还会根据当前处于第一层细节、第二层细节还是更后面的层次，给进度条上不同的颜色。

### 缓存局部性

ClickHouse Cloud 里的服务可以使用多个副本，默认情况下请求会被路由到任意一个健康的副本。处理大量数据的查询会并行分发到多个副本上，而简单的查询只会用单个副本。数据存在 AWS S3 上，每个副本 pod 还挂了一块本地 SSD 用作缓存，因此内存中的页缓存也会影响最终的查询耗时。

## 惊艳的可视化

下面展示 Alexey 挑出的一些早期作品。这只是冰山一角，这个网站简直就是一座免费壁纸的宝库！

### [丹佛机场](https://adsb.exposed/?zoom=11&lat=39.8665&lng=255.3566&query=dd3c1af70baafa35055b06fa3556d96e)

[![ADS-B 可视化](https://clickhouse.com/uploads/denver_a93317a793.png)](https://adsb.exposed/?zoom=11&lat=39.8665&lng=255.3566&query=dd3c1af70baafa35055b06fa3556d96e)

如果[放大到机场内部](https://adsb.exposed/?zoom=15&lat=39.8592&lng=255.3276&query=b4659aba93f0e495ef2aa837ee793874)，就能看到飞机停在哪里，甚至按制造商或航空公司给它们上色：

[![ADS-B 可视化](https://clickhouse.com/uploads/denver_airlines_47d20cce6b.png)](https://adsb.exposed/?zoom=15&lat=39.8592&lng=255.3276&query=b4659aba93f0e495ef2aa837ee793874)

### [德克萨斯州的军事训练](https://adsb.exposed/?zoom=7&lat=32.1944&lng=261.9682&query=64acf6eb47ad04237460ef46873f3bc3)

[![ADS-B 可视化](https://clickhouse.com/uploads/texas_military_1daff87bbf.png)](https://adsb.exposed/?zoom=7&lat=32.1944&lng=261.9682&query=64acf6eb47ad04237460ef46873f3bc3)

### [在伦敦，直升机沿河飞行](https://adsb.exposed/?zoom=12&lat=51.5079&lng=359.8960&query=e18e8c8d6a1db73c63953798ad8919a9)

[![ADS-B 可视化](https://clickhouse.com/uploads/London_helicopters_2229e7507c.png)](https://adsb.exposed/?zoom=12&lat=51.5079&lng=359.8960&query=e18e8c8d6a1db73c63953798ad8919a9)

### [拉斯维加斯没有河](https://adsb.exposed/?zoom=10&lat=36.1374&lng=244.8811&query=e18e8c8d6a1db73c63953798ad8919a9)

[![ADS-B 可视化](https://clickhouse.com/uploads/Vegas_46ae535118.png)](https://adsb.exposed/?zoom=10&lat=36.1374&lng=244.8811&query=e18e8c8d6a1db73c63953798ad8919a9)

### [湾区的小机场](https://adsb.exposed/?zoom=9&lat=37.8100&lng=238.0987&query=045cd07e7640e0b6b0d10cf0fd80282c)

[![ADS-B 可视化](https://clickhouse.com/uploads/Adsb_Exposed_Issue_432_ecf338ecc1.png)](https://adsb.exposed/?zoom=9&lat=37.8100&lng=238.0987&query=045cd07e7640e0b6b0d10cf0fd80282c)

### [美国的 F-16 空军基地](https://adsb.exposed/?zoom=5&lat=37.0900&lng=267.1385&query=b8af6c7320f23c451d629cea6ae21826)

[![ADS-B 可视化](https://clickhouse.com/uploads/f16s_2ded0c9d97.png)](https://adsb.exposed/?zoom=5&lat=37.0900&lng=267.1385&query=b8af6c7320f23c451d629cea6ae21826)

### [墨西哥城附近一个奇怪的洞](https://adsb.exposed/?zoom=9&lat=19.1139&lng=261.3813&query=dd3c1af70baafa35055b06fa3556d96e)

[![ADS-B 可视化](https://clickhouse.com/uploads/mexico_hole_4f405ccd56.png)](https://adsb.exposed/?zoom=9&lat=19.1139&lng=261.3813&query=dd3c1af70baafa35055b06fa3556d96e)

### [一座火山](https://adsb.exposed/?zoom=8&lat=28.2122&lng=343.5701&query=dd3c1af70baafa35055b06fa3556d96e)

[![ADS-B 可视化](https://clickhouse.com/uploads/volcano_c91c697de0.png)](https://adsb.exposed/?zoom=8&lat=28.2122&lng=343.5701&query=dd3c1af70baafa35055b06fa3556d96e)

### [51 区](https://adsb.exposed/?zoom=8&lat=37.2784&lng=243.9184&query=dd3c1af70baafa35055b06fa3556d96e)

[![ADS-B 可视化](https://clickhouse.com/uploads/area51_047000a0a2.png)](https://adsb.exposed/?zoom=8&lat=37.2784&lng=243.9184&query=dd3c1af70baafa35055b06fa3556d96e)

### [阿联酋航空工程公司](https://adsb.exposed/?zoom=15&lat=25.2518&lng=55.3630&query=b4659aba93f0e495ef2aa837ee793874)

在迪拜机场，那团绿色的毛球是阿联酋航空工程公司的一座机库，空客飞机在那里做维护。

[![ADS-B 可视化](https://clickhouse.com/uploads/emirates_engineering_35e196151d.png)](https://adsb.exposed/?zoom=15&lat=25.2518&lng=55.3630&query=b4659aba93f0e495ef2aa837ee793874)

### [遍及欧洲的航空公司](https://adsb.exposed/?zoom=5&lat=51.0966&lng=10.3271&query=e9f7cdd454ff0473b47d750316976179)

[![ADS-B 可视化](https://clickhouse.com/uploads/european_airlines_6c6f234a56.png)](https://adsb.exposed/?zoom=5&lat=51.0966&lng=10.3271&query=e9f7cdd454ff0473b47d750316976179)

### [达拉斯的小机场](https://adsb.exposed/?zoom=9&lat=32.9119&lng=262.9988&query=045cd07e7640e0b6b0d10cf0fd80282c)

[![ADS-B 可视化](https://clickhouse.com/uploads/dallas_80a8e1593c.png)](https://adsb.exposed/?zoom=9&lat=32.9119&lng=262.9988&query=045cd07e7640e0b6b0d10cf0fd80282c)

---

## 总结

- **把渲染推给数据库，是这篇文章最反直觉的一步。** 浏览器不发「请给我纽约附近的飞机」这种语义请求，而是发「请给我 z/x/y 这个瓦片的 1024×1024 个像素」。语义留在页面上的 SQL 里，可编辑、可分享，服务端只管算术。
- **瓦片坐标 → 像素下标的换算全靠整数位运算。** `mercator_x` 存成 `UInt32`，`bitShiftRight(mercator_x - tile_x_begin, 32 - 10 - z)` 直接得到 `0..1023` 内的列号，`y * 1024 + x` 就是位图的线性下标——不需要浮点，也不必在应用层做裁剪。
- **`WITH FILL` 是「返回像素」这个约定能成立的前提。** 没有飞机的像素在 `GROUP BY` 后根本不存在，`WITH FILL FROM 0 TO 1024*1024` 把它们补成零，前端才能用固定长度的 `RowBinary` 一次性填满 canvas；少一行，整张图就会错位。
- **渐进加载靠的是三张表而不是一次查询。** 1% 采样先让用户看到世界轮廓（`planes_mercator_sample100` 是命名上的坑：它指的是 1% 采样），再切 10%，最后才 100%；客户端还会跳过更粗层次的渲染，因为细的那层已经在路上了。
- **ZSTD 压原始位图比 PNG 更强**，并不是压缩算法更聪明，而是少了 PNG 的预测滤波和分块开销，位图本身的规律性（大片连续同色背景）已经足够被 LZ 类算法吃掉。
- **这套做法的边界很清楚**：像素请求是 4 MiB 量级、瓦片要从 1% 逐个补到 100%，所以在慢网络上体感会差；客户端缓存又是裸 JS 对象、无上限，长时间浏览会吃内存。它适合「用列存做交互式图像」的实验，不适合当通用地图瓦片服务。
