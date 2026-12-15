# 天空清空的那一天：用 ClickHouse 的 FORMAT PNG 渲染 FAA 停摆

> 原文标题：The day the sky emptied: rendering the FAA outage with ClickHouse FORMAT PNG
> 原文链接：https://clickhouse.com/blog/faa-outage-clickhouse-format-png
> 发布日期：2026-11-18
> 原文作者：Alexey Milovidov

---

## 核心要点

- 2026 年 11 月 13 日（周五）FAA 事故导致全美航班停飞，这整天的 ADS-B 数据被渲染成了「每 5 分钟一帧、共 288 帧」的动画——**全部由 ClickHouse 的一条 SQL 生成**，没有绘图库、没有图像处理脚本。
- 关键机制是内置的 `PNG` 输出格式：列名 `r`/`g`/`b` 决定颜色模式，整数列 `x`/`y` 决定落点，而 **`t` 列会让结果变成动画 PNG**（每个 `t` 值一帧），帧时长由 `output_format_image_time_multiplier_seconds` 与 `output_format_image_time_divisor_seconds` 控制（这里是 2/25 秒，即每帧 80 ms）。
- 数据源 `planes_mercator` 表有 **3800 亿行**，坐标以 Web Mercator 预计算成两个 `UInt32`，全表按 `mortonEncode(mercator_x, mercator_y)` 的 Z-order 曲线排序，因此「地图上任意矩形 = 主键的一段范围」，坐标转像素只需 `mercator_x >> 19`。
- 服务器侧第一次聚合读 **4250 万个位置**、返回 **900 万行**（每帧约 3.1 万个点亮像素，总画布 120 万像素），公开端点限制单次结果约 100 万行，所以按小时参数化跑 **24 次**，用 `clickhouse-local` 的 `url()` 表函数把 `{0..23}` 展开成 24 个 URL 一次性拉回。
- 渲染靠「画家算法」叠四层：**幽灵层（全天总量，每帧重复）→ 飞机 → 时间轴 → 文字**，靠 `ORDER BY layer` 保证覆盖顺序；文字是存在 `map` 字面量里的 **3×5 位图字体**，一个字拆成 15 个 bit、每个亮 bit 展开成 `scale × scale` 个像素，靠四层嵌套 `ARRAY JOIN` 生成笛卡尔积。
- 整条渲染查询产出约 **1.3 亿行像素**（幽灵 1.17 亿 + 飞机 900 万 + 时间轴与文字），单机 **31 秒**写完 288 帧；真彩 APNG 为 **150 MB**，转成 256 色调色板后降到 **25 MB**。

## 导读

这篇文章是一次「边界在哪里」的演示：把数据库的输出格式推到极限，让它直接吐出动画而不是表格。作者用 2026 年 11 月 13 日 FAA 停摆当天的航班数据做了这个实验——读者能看到上午 1.5 万架飞机在空中的正常状态，如何在下午逐步塌陷到不足十分之一。但它真正的价值在于拆解了 `FORMAT PNG` 的接口设计：颜色、坐标、时间三个语义都从列名推断，于是「画一张图」和「写一条 SELECT」成了同一件事。如果你只关心结论，记住三点就够了：Z-order 主键让地理范围查询变便宜、画家算法让分层渲染不需要任何状态、以及 `t` 列的语义决定了动画帧的独立性。

---

2026 年 11 月 13 日星期五，FAA 的一次事故让全美空中交通停摆。这篇文章展示了本土 48 州这一整天的数据，每五分钟一帧，数据来自 [adsb.exposed](https://adsb.exposed/) 的 ADS-B 数据。

[观看动画（MP4）](https://clickhouse.com/uploads/faa_outage_2026_11_13_57ddad198a.mp4)

这段动画由 ClickHouse 自己渲染。没有绘图库，也没有图像处理脚本。一条 SQL 查询返回每像素一行的结果，内置的 `PNG` 输出格式把这些行变成动画 PNG。地图、标题、时钟和底部的时间轴，都是同一个结果集里的行。连字母都是 SQL：一个存在 `map` 字面量里的 3×5 位图字体。

同一段动画也提供了[动画 PNG](https://raw.githubusercontent.com/ClickHouse/adsb.exposed/faa-outage-2026-11-13/faa-outage-2026-11-13/faa-outage-2026-11-13.png)、[GIF](https://raw.githubusercontent.com/ClickHouse/adsb.exposed/faa-outage-2026-11-13/faa-outage-2026-11-13/faa-outage-2026-11-13.gif) 和 [MP4](/uploads/faa_outage_2026_11_13_57ddad198a.mp4) 三种形式。

## 数据展示了什么 {#what_the_data_shows}

在动画里，每架飞机表现为一小段拖影：它在五分钟内飞过的距离。颜色沿用 adsb.exposed 的默认调色板：

- 红色随高度上升而淡出。
- 绿色在前 5000 英尺内增长，所以机场周边的爬升和下降看起来偏黄、偏橙。
- 蓝色表示地速，因此高空巡航的流量是蓝色。

上午看起来和任何一个周五没什么区别。航班网络从东海岸向西铺开，到东部时间 13:00–14:00，任意一个小时内画面中都有接近 15,000 架飞机在空中。大约 15:40（ET）开始，位置数量开始下降，并在整个下午持续下跌。高空拖影最先变稀，机场一个接一个暗下去。到 20:00（ET），只剩零星的低空飞行和画面边缘的少量越境航班。

画面范围内的逐小时统计（按 ICAO 地址去重的飞机数，以及其中出现在 18,000 英尺以上的）：

| 小时（ET） | 位置数 | 飞机数 | 高于 FL180 |
|-----------:|-------:|-------:|-----------:|
| 12:00      | 4,038,963 | 14,787 | 5,850  |
| 13:00      | 4,151,849 | 14,885 | 6,046  |
| 14:00      | 4,217,014 | 14,957 | 5,995  |
| 15:00      | 3,991,427 | 13,958 | 5,376  |
| 16:00      | 2,556,066 | 10,080 | 3,196  |
| 17:00      | 1,465,549 | 6,304  | 1,658  |
| 18:00      | 949,405   | 4,084  | 907    |
| 19:00      | 543,053   | 2,592  | 632    |
| 20:00      | 418,486   | 2,131  | 559    |
| 21:00      | 566,155   | 2,641  | 1,059  |
| 22:00      | 819,072   | 3,132  | 1,731  |
| 23:00      | 796,677   | 3,128  | 1,929  |

20:00（ET）时的巡航高度飞机数量，不到下午早些时候的十分之一。作为对照，前一天夜里最安静的一小时（03:00 ET）还有 818 架。21:00（ET）之后，高空流量开始回来。

下面是两个 10 分钟窗口的静帧，14:00（ET）在上、20:00（ET）在下。它由 adsb.exposed 公共服务端上的一条查询渲染而成（见下文）：

![14:00 ET 与 20:00 ET 对比](https://clickhouse.com/uploads/before_after_da78752d8d.png)

你可以交互式地探索这几天：[adsb.exposed，11 月 11–16 日](https://adsb.exposed/?dataset=Planes&zoom=5&lat=39.9091&lng=-100.9484&query=f3fa6f78cbef2ffb60baafae766e333a&tfrom=2026-11-11&tto=2026-11-16)。

## 数据 {#the_data}

adsb.exposed 把来自 adsb.lol、airplanes.live 和 ADSB Exchange 的每一条位置上报都存进 ClickHouse 的 `planes_mercator` 表。这张表有 3800 亿行，每行包含时间、坐标、高度、速度和飞机标识。坐标还额外以 Web Mercator 投影存储，预计算成两个 `UInt32` 列：

```sql
mercator_x UInt32 MATERIALIZED 4294967295 * ((lon + 180) / 360),
mercator_y UInt32 MATERIALIZED 4294967295 * ((1 / 2) - ((log(tan(((lat + 90) / 360) * pi())) / 2) / pi())),
```

整个世界就是一个 2³² × 2³² 的正方形。表按 `mortonEncode(mercator_x, mercator_y)` 排序，即 Z-order 曲线。一张地图瓦片，或者地图上的任意矩形，都是 `mercator_x` 与 `mercator_y` 的一段范围，而主键让这种范围读取变得很便宜。把坐标变成像素只需要一次位移：`mercator_x >> 19` 把世界切成 2¹³ = 8192 个像素，对应网站上的缩放级别 5。在这个尺度上，西经 128° 到 64°、北纬 22° 到 51° 的矩形是 1456 × 840 像素。

> 💡 **译注**：这里之所以能把「地图矩形」当成「主键范围」，是因为 Z-order（Morton）编码把二维坐标交错进一维整数，保留了「空间相邻 → 数值相邻」的局部性。代价是这种局部性在跨象限时并不完美，换来的是「范围扫描 + granule 裁剪」这套 ClickHouse 本来就擅长的机制可以直接复用——不需要为地理查询另建空间索引。位移 19 位则是同一个思路的另一面：把 32 位坐标直接截断成 13 位像素，取整的代价被摊到了渲染阶段，而不是查询阶段。

## 第 1 步：在服务端聚合 {#step_1_aggregate_on_the_server}

对每一帧、每一个像素，服务端统计位置数量，并对高度和速度取平均（[`pixels.sql`](https://github.com/ClickHouse/adsb.exposed/blob/faa-outage-2026-11-13/faa-outage-2026-11-13/pixels.sql)）：

```sql
WITH
    toUInt32(4294967295 * ((-128 + 180) / 360)) AS x0,
    toUInt32(4294967295 * ((-64 + 180) / 360)) AS x1,
    toUInt32(4294967295 * (1 / 2 - log(tan((51 + 90) / 360 * pi())) / 2 / pi())) AS y0,
    toUInt32(4294967295 * (1 / 2 - log(tan((22 + 90) / 360 * pi())) / 2 / pi())) AS y1,
    toDateTime('2026-11-13 05:00:00', 'UTC') AS t0,
    t0 + {h:UInt32} * 3600 AS hour_begin
SELECT
    toUInt16(intDiv(toUnixTimestamp(time) - toUnixTimestamp(t0), 300)) AS frame,
    toUInt16(bitShiftRight(mercator_x - x0, 19)) AS px,
    toUInt16(bitShiftRight(mercator_y - y0, 19)) AS py,
    toUInt32(count()) AS c,
    toFloat32(avg(altitude)) AS alt,
    toFloat32(avg(ground_speed)) AS speed
FROM planes_mercator
WHERE time >= hour_begin AND time < hour_begin + 3600
    AND mercator_x >= x0 AND mercator_x < x1
    AND mercator_y >= y0 AND mercator_y < y1
GROUP BY frame, px, py;
```

这一天是东部时间的一天：ET 午夜就是 05:00 UTC。这条查询读取 4250 万个位置，返回 900 万行——每个在 288 帧中至少有一架飞机经过的像素对应一行。平均每帧约 31,000 个点亮像素，而画布是 120 万像素。

adsb.exposed 的公开端点把单次结果限制在约 100 万行。所以查询把小时做成参数 `{h:UInt32}`，跑 24 次。`clickhouse-local` 用一条语句就能做到：`url` 表函数会把 URL 里的 `{0..23}` 展开成 24 个 URL，而这里的 glob 是直接写在查询参数里的：

```bash
URL="https://kvzqttvc2n.eu-west-1.aws.clickhouse-staging.com/?user=website&default_format=RowBinary&param_h={0..23}&query=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.stdin.read(), safe=""))' < pixels.sql)"

clickhouse local --query "
    SELECT * FROM url('$URL', RowBinary, 'frame UInt16, px UInt16, py UInt16, c UInt32, alt Float32, speed Float32')
    INTO OUTFILE 'pixels.native' TRUNCATE FORMAT Native
    SETTINGS max_threads = 6"
```

注意那个 `default_format=RowBinary`。`url` 函数只是告诉客户端用什么格式解析，并没有告诉服务端用什么格式发送。`website` 用户默认是 `TSV`，而把 TSV 当 `RowBinary` 解析会失败，报一个让人莫名其妙的「Cannot read all data」错误。

结果是一个 160 MB 的预聚合像素文件，之后每一步都在本地执行。

{{< figure src="/images/posts/clickhouse/blog-0473-faa-outage-clickhouse-format-png/01-flow.svg" caption="渲染链路：3800 亿行的位置表在服务端按「帧 × 像素」聚合成 900 万行，按小时分 24 次拉回本地落成 160 MB 的 Native 文件，再由一条渲染查询叠成四层、交给 FORMAT PNG 写成 288 帧动画。" >}}

## 第 2 步：用 `FORMAT PNG` 渲染 {#step_2_render_with_format_png}

ClickHouse 有一个输出格式，可以把查询结果渲染成图像。颜色模式由列名决定：`r`、`g`、`b` 表示 RGB，`r`、`g`、`b`、`a` 表示 RGBA，`v` 表示灰度。如果有整数列 `x` 和 `y`，它们会把每一行放到画布的对应位置；否则这些行按扫描线顺序填充像素。而如果存在 `t` 列，结果就变成动画 PNG，每个 `t` 值一帧。一帧持续到下一个 `t` 值出现为止，而设置项 `output_format_image_time_multiplier_seconds` 和 `output_format_image_time_divisor_seconds` 决定 `t` 的单位。这里是 2/25 秒，所以每个五分钟帧播放 80 ms，一整天用 23 秒放完。

当两行落在同一个像素上时，后到的赢（画家算法）。所以画面按层构建，并用 `ORDER BY layer` 排序：

0. **幽灵层。** 一整天的全部流量按像素取对数刻度求和，用深灰色画在每一帧里。它在天空清空时仍保住了国家轮廓。这是 405,000 个像素，通过 `ARRAY JOIN range(frames)` 复制进 288 帧。
1. **飞机。** 当前帧的飞机，按高度和速度着色。
2. **时间轴。** 每帧的位置数量做成地图下方的柱状图，当前帧高亮，过去的部分比未来更浅的灰色。
3. **文字。** 每个字符串拆成字符，每个字符拆成它字形的 15 个 bit，每个亮 bit 拆成 `scale × scale` 个像素方块。四个 `ARRAY JOIN` 一个接一个，生成 cross product。时钟就是普通的 `formatDateTime`，分别输出 `America/New_York` 和 `UTC` 两个时区。

完整查询（[`render.sql`](https://github.com/ClickHouse/adsb.exposed/blob/faa-outage-2026-11-13/faa-outage-2026-11-13/render.sql)）：

```sql
-- Renders the animation from the per-frame, per-pixel aggregates in `pixels.native`.
-- Every row of the result is one pixel of one frame: (t, x, y, r, g, b).
-- Rows are painted in the order they arrive, so the layers are sorted: background first, text last.

WITH
    1456 AS width,          -- map width in pixels
    840 AS map_height,      -- the timeline goes below the map
    288 AS frames,          -- one frame per 5 minutes

    pixels AS
    (
        SELECT * FROM file('pixels.native')
        WHERE px < width AND py < map_height AND frame < frames
    ),

    -- The faint trace of the whole day, repeated in every frame, so that the outline of the US
    -- is still there when the sky is empty.
    ghost AS
    (
        SELECT px, py, toUInt8(pow(log1p(total) / log1p(max(total) OVER ()), 1.5) * 55) AS v
        FROM (SELECT px, py, sum(c) AS total FROM pixels GROUP BY px, py)
        QUALIFY v >= 4
    ),

    -- The number of positions in every frame, for the timeline.
    activity AS
    (
        SELECT frame, sum(c) / max(sum(c)) OVER () AS share
        FROM pixels
        GROUP BY frame
    ),

    -- A 3x5 bitmap font: five rows of three bits each.
    map(
        '0', '111101101101111', '1', '010110010010111', '2', '111001111100111', '3', '111001111001111',
        '4', '101101111001001', '5', '111100111001111', '6', '111100111101111', '7', '111001001001001',
        '8', '111101111101111', '9', '111101111001111', ':', '000010000010000', '.', '000000000000010',
        '-', '000000111000000', ' ', '000000000000000',
        'A', '010101111101101', 'B', '110101110101110', 'C', '111100100100111', 'D', '110101101101110',
        'E', '111100110100111', 'F', '111100110100100', 'G', '111100101101111', 'I', '111010010010111',
        'N', '110101101101101', 'O', '010101101101010', 'P', '111101111100100', 'R', '110101110101101',
        'S', '111100111001111', 'T', '111010010010010', 'U', '101101101101111', 'V', '101101101101010',
        'X', '101101010101101', 'Y', '101101010010010') AS font,

    -- All the text, one row per string: the frame, the position of the top-left corner, the scale, the color.
    texts AS
    (
        SELECT number AS frame, 20 AS x0, 16 AS y0, 4 AS scale,
            'FAA OUTAGE - FRIDAY NOV 13 2026' AS text, 255 AS r, 255 AS g, 255 AS b
        FROM numbers(frames)
        UNION ALL
        SELECT number, 20, 44, 4,
            formatDateTime(toDateTime('2026-11-13 05:00:00', 'UTC') + number * 300, '%H:%i ET', 'America/New_York')
            || '   ' || formatDateTime(toDateTime('2026-11-13 05:00:00', 'UTC') + number * 300, '%H:%i UTC', 'UTC'),
            255, 210, 110
        FROM numbers(frames)
        UNION ALL
        SELECT number, width - 20 - 12 * 8, map_height - 22, 2, 'ADSB.EXPOSED', 150, 150, 150
        FROM numbers(frames)
        UNION ALL
        -- The hour labels under the timeline: 00:00, 03:00, ..., 24:00.
        SELECT frame, toInt32(30 + (width - 60) * hour / 24 - 2.5 * 8), map_height + 72, 2,
            leftPad(toString(hour), 2, '0') || ':00', 150, 150, 150
        FROM (SELECT number * 3 AS hour FROM numbers(9)) ARRAY JOIN range(frames) AS frame
    ),

    text_pixels AS
    (
        SELECT frame,
            x0 + ((char_num - 1) * 4 + bit % 3) * scale + dx AS x,  -- glyphs are 3 pixels wide, plus 1 of spacing
            y0 + intDiv(bit, 3) * scale + dy AS y,
            r, g, b
        FROM texts
        ARRAY JOIN arrayEnumerate(splitByString('', text)) AS char_num
        ARRAY JOIN range(15) AS bit
        ARRAY JOIN range(scale) AS dx
        ARRAY JOIN range(scale) AS dy
        WHERE substring(font[substring(text, char_num, 1)], bit + 1, 1) = '1'
    ),

    -- The timeline: a bar for every frame, highlighted for the current one.
    timeline AS
    (
        SELECT
            current AS frame,
            toInt32(floor(30 + (width - 60) * bar / frames)) AS xa,
            toInt32(floor(30 + (width - 60) * (bar + 1) / frames)) - 1 AS xb,
            toInt32(48 * share) AS h,
            multiIf(bar = current, (255, 200, 80), bar < current, (110, 110, 110), (55, 55, 55)) AS color
        FROM (SELECT frame AS bar, share FROM activity) ARRAY JOIN range(frames) AS current
    )

SELECT t, toInt32(x) AS x, toInt32(y) AS y, toUInt8(round(r)) AS r, toUInt8(round(g)) AS g, toUInt8(round(b)) AS b
FROM
(
    -- Layer 0: the ghost of the whole day.
    SELECT 0 AS layer, frame AS t, px AS x, py AS y, v AS r, v AS g, v AS b
    FROM ghost ARRAY JOIN range(frames) AS frame

    UNION ALL

    -- Layer 1: the aircraft, colored with the same formula as on adsb.exposed: red fades with the altitude,
    -- green grows over the first 5000 feet (so the climbs and descents near airports are yellow), blue is the speed.
    SELECT 1, frame, px, py,
        (1 + transparency) / 2 * (1 - least(alt, 50000) / 50000) * 255,
        transparency * greatest(0, least(alt, 5000)) / 5000 * 255,
        greatest(0, least(speed, 700)) / 700 * 255
    FROM (SELECT *, pow(least(c / 30, 1), 1 / 5) AS transparency FROM pixels)

    UNION ALL

    -- Layer 2: the timeline.
    SELECT 2, frame, xa + dx, map_height + 66 - dy, color.1, color.2, color.3
    FROM timeline
    ARRAY JOIN range(xb - xa + 1) AS dx
    ARRAY JOIN range(h + 1) AS dy

    UNION ALL

    -- Layer 3: the text.
    SELECT 3, frame, x, y, r, g, b
    FROM text_pixels
)
ORDER BY layer

INTO OUTFILE 'faa-outage-2026-11-13.png' TRUNCATE
FORMAT PNG
SETTINGS
    output_format_image_width = 1456,
    output_format_image_height = 930,
    -- One unit of `t` is 2/25 of a second: 80 ms per frame, the whole day in 23 seconds.
    output_format_image_time_multiplier_seconds = 2,
    output_format_image_time_divisor_seconds = 25;
```

这条查询产出约 1.3 亿行像素：幽灵层 1.17 亿、飞机 900 万，剩下的给时间轴和文字。它在单台机器上 31 秒内写完所有 288 帧。

有几点值得注意：

- **像素值会被截断，浮点数会被缩放。** 整数通道被截断到 `[0, 255]`，而 `Float` 通道先截断到 `[0, 1]` 再乘 255。这里的颜色运算产出的是 `[0, 255]` 区间的浮点数，所以外层 `SELECT` 用 `toUInt8(round(...))` 转换。否则每个点亮的像素都会变成纯白。
- **帧之间是独立的。** 每一帧都从黑色画布开始，所以幽灵层必须在每一帧里重复，而不能只画一次。作为回报，`t` 可以以任意顺序到达。一帧的行只需要在帧内部按层排好序。
- **内存与流式。** 默认情况下，这个格式会把每一帧都保留在内存里直到查询结束：288 × 1456 × 930 × 3 字节，这里约 1.2 GB。设置 `output_format_image_streaming_animation = 1` 后，它会在 `t` 前进时立刻写出每一帧，内存里只保留一帧。这要求 `ORDER BY t, layer`。另外此时文件头里的帧数只是一个上界：浏览器能播这种文件，但有些解码器会报错。

`FORMAT PNG` 写出的是真彩色帧，288 帧合计 150 MB。画面大部分是黑的，所以用几帧采样构建的单一 256 色调色板损失很小。转到这个调色板后，APNG 降到 25 MB。GIF 和 MP4 用 `ffmpeg` 从同一个文件生成：

```bash
PALETTE="split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=none"
ffmpeg -i faa-outage-2026-11-13.png -vf "$PALETTE" -loop 0 faa-outage-2026-11-13.gif
ffmpeg -i faa-outage-2026-11-13.png -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p \
    -profile:v high -level 4.1 -movflags +faststart faa-outage-2026-11-13.mp4
```

MP4 使用 H.264 High profile、`yuv420p`，因此能在 QuickTime、Windows 播放器、VLC、浏览器和各类即时通讯软件里播放。它是三种格式里最大的，因为成千上万条细到一像素的拖影对视频压缩来说很难处理。

## 直接从服务端拿到一张图 {#a_picture_straight_from_the_server}

adsb.exposed 的公开 `website` 用户是只读的，所以它不能改图像尺寸。但默认画布是 1024 × 1024，对一张静帧来说足够了。下面这条查询并排放下两个面板（上下排布），保持地图的宽高比。它在服务端执行，并把 PNG 直接放在 HTTP 响应里返回（[`before-after.sql`](https://github.com/ClickHouse/adsb.exposed/blob/faa-outage-2026-11-13/faa-outage-2026-11-13/before-after.sql)）：

```sql
WITH
    toUInt32(4294967295 * ((-128 + 180) / 360)) AS x0,
    toUInt32(4294967295 * ((-64 + 180) / 360)) AS x1,
    toUInt32(4294967295 * (1 / 2 - log(tan((51 + 90) / 360 * pi())) / 2 / pi())) AS y0,
    toUInt32(4294967295 * (1 / 2 - log(tan((22 + 90) / 360 * pi())) / 2 / pi())) AS y1,
    -- Two panels of 1024 x 512, one above the other; keep the aspect ratio of the map.
    512 / (y1 - y0) AS scale,
    (1024 - (x1 - x0) * scale) / 2 AS left_margin,
    time >= '2026-11-13 21:00:00' AS after,  -- 14:00 ET goes to the top panel, 20:00 ET to the bottom one
    toInt32(left_margin + (mercator_x - x0) * scale) AS x,
    toInt32((mercator_y - y0) * scale) + after * 512 AS y,
    pow(least(count() / 20, 1), 1 / 5) AS transparency
SELECT x, y,
    toUInt8((1 + transparency) / 2 * (1 - least(avg(altitude), 50000) / 50000) * 255) AS r,
    toUInt8(transparency * greatest(0, least(avg(altitude), 5000)) / 5000 * 255) AS g,
    toUInt8(greatest(0, least(avg(ground_speed), 700)) / 700 * 255) AS b
FROM planes_mercator
WHERE ((time >= '2026-11-13 19:00:00' AND time < '2026-11-13 19:10:00')
    OR (time >= '2026-11-14 01:00:00' AND time < '2026-11-14 01:10:00'))
    AND mercator_x >= x0 AND mercator_x < x1
    AND mercator_y >= y0 AND mercator_y < y1
GROUP BY x, y
FORMAT PNG;
```

```bash
curl 'https://kvzqttvc2n.eu-west-1.aws.clickhouse-staging.com/?user=website' --data-binary @before-after.sql > before-after.png
```

耗时 10 秒，并且没有一行代码跑在 ClickHouse 之外。

## 复现它 {#reproduce_it}

所有东西都在这个目录里：[`make.sh`](https://github.com/ClickHouse/adsb.exposed/blob/faa-outage-2026-11-13/faa-outage-2026-11-13/make.sh) 会依次跑完三步。你需要 `clickhouse`（任何支持 `FORMAT PNG` 的较新版本，这里是 26.10 制作的）、`ffmpeg`，以及带 Pillow 的 Python 用于最后的调色板转换。

数据版权：© adsb.lol（ODbL v1.0）、© airplanes.live、© adsbexchange.com。

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟就能在 ClickHouse Cloud 里开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3068-get-started-today-sign-up&utm_blogctaid=3068)

---

## 总结

- **`FORMAT PNG` 的接口设计是「列名即语义」**：`r/g/b`、`x/y`、`t` 三个约定把「画图」降维成「拼结果集」，不需要任何绘图库，也不需要渲染服务。这让「用 SQL 直接产出图片」成为一条普通的 HTTP 查询。
- **Z-order 主键是地理范围查询便宜的根本原因**：`mortonEncode(mercator_x, mercator_y)` 把二维局部性编码进一维键，于是「地图上的矩形」直接落成主键区间，granule 裁剪白白拿到。
- **画家算法把「分层」变成了 `ORDER BY`**：幽灵层、飞机、时间轴、文字四层各自是独立的结果集分支，靠 `layer` 排序保证覆盖顺序，不需要任何绘制状态机。
- **帧独立是一把双刃剑**：好处是 `t` 可以乱序到达、可以并行；代价是幽灵层必须在每帧重复，1.17 亿行里有 1.17 亿行是重复的。想要省内存就开 `streaming_animation`，但要接受 `ORDER BY t, layer` 和帧数只是上界的限制。
- **坑集中在类型与格式两处**：通道值必须显式 `toUInt8(round(...))`，否则会被截断成纯白；`url()` 拉数据时别忘了 `default_format=RowBinary`，否则服务端按 `TSV` 发送、客户端按 `RowBinary` 解析，报的是误导性的「Cannot read all data」。
- **数据本身讲了一个很直白的故事**：高空巡航飞机从下午的近 6000 架掉到 559 架，不到十分之一，而恢复比下跌慢得多——21:00 之后才开始回升。
