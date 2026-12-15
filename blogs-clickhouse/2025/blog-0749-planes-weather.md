# 用飞行中的飞机算出全球天气数据

> 原文标题：Global weather data from flying airplanes
> 原文链接：https://clickhouse.com/blog/planes-weather
> 发布日期：2025-11-03
> 原文作者：Alexey Milovidov

---

## 核心要点

- 飞机不广播温度或风速，但把气压高度与几何高度、空速与地速、真航向与航迹角两两相减，就能反推出**气压差、漂移角（crabbing）、风向与风速**。
- 数据源是 [ADS-B Massive Visualizer](https://adsb.exposed/)，它把飞机的位置、高度、速度、航向存进 ClickHouse，对外提供**超过 1500 亿**个数据点的实时自定义报表。
- 角度不能用 `avg()` 直接平均——10° 与 350° 的平均应是 0°；正确做法是把（方向，速度）转成 (x, y) 线性坐标做加权平均，再用 `atan2` 转回角度。
- 可视化靠 ClickHouse 的[色彩空间转换函数](https://presentations.clickhouse.com/2025-release-25.7/#9) `colorOKLCHToSRGB` / `colorSRGBToOKLCH`：把航向映射到**色相（Hue）**、风速映射到**明度（Lightness）**。OKLCH 的 H 通道是圆形的（0–360 度）、L 与 C 是线性的，所以线性渐变看起来均匀、等明度换色相不改变亮度。
- 文中没有真的从数据反演温度：作者认为维基百科的公式太复杂，Niklas Oberhuber 也是自己建模，而他对「好看的图」已经满意。结论是 ADS-B 是一座数据金矿，当它能被 ClickHouse 实时查询时才真正发光。

## 导读

这是一篇「玩数据」的短文，作者是 ClickHouse 的 Alexey Milovidov。缘起是他读了 Niklas Oberhuber 的一篇博客，发现飞机遥测里其实藏着天气：只要把两套互相独立的测量（气压 vs 几何、空气相对 vs 地面相对）放在一起对比，风速风向就能算出来。于是他决定用 ADS-B Massive Visualizer 里那 1500 亿条数据点把这件事重做一遍，并且画出来。文章前半段讲物理与几何——漂移角怎么来、风矢量三角形怎么解；后半段讲怎么把角度画到地图上，包括 OKLCH 色彩空间和「角度不能直接求平均」这个不起眼但很关键的坑。读完你拿到的是一套可复用的方法：如何用两个冗余测量之间的差值，从只记录位置的数据里榨出新的物理量。

---

最近我读了 [Niklas Oberhuber](https://obrhubr.org/adsb-weather-model) 的一篇博客，它说明从飞机遥测数据里推导天气数据是可行的。飞机并不广播温度或风的数据，但这些量可以从其他参数实时算出来。我立刻决定把这些计算复现一遍，只为展示点漂亮的东西！

[ADS-B Massive Visualizer](https://adsb.exposed/) 收集飞机的遥测数据，比如位置、高度、速度和航向。这些数据保存在 ClickHouse 数据库里。该服务在超过 1500 亿个数据点之上提供自定义报表，而且这个数字还在实时增长。

关于这个服务，可以读之前的[这篇博客](https://clickhouse.com/blog/interactive-visualization-analytics-adsb-flight-data-with-clickhouse)。

![标题图](https://clickhouse.com/uploads/title2_f2f62c67b6.png)

## 传感器

飞机上有许多空气压力传感器，叫做「空速管」（pitot tube），用来测量飞机相对空气的运动。静压显示高度，动压显示相对空气的空速。这些压力传感器对飞行力学来说是最重要的。

飞机上还有各种导航系统，可以显示相对于地球的高度、速度和航向。这些测量对飞机怎么飞没那么重要，但对导航更重要。

如果我们把这些测量值互相对比，就能推导出更多数据。例如，把空速与几何速度相比，就能得到顺风（或逆风）的速度。把气压传感器给出的高度与几何高度相比，可以得到一些关于当地气压变化的信息，也许还有温度。最后，把相对于空气的航向与几何航向相比，就能得到风向的信息。

{{< figure src="/images/posts/clickhouse/blog-0749-planes-weather/01-flow.svg" caption="两套独立测量的差值本身就是信息：气压高度与几何高度之差反映当地气压，空速与地速之差给出风矢量三角形，真航向与航迹角之差给出漂移角；三者再经 OKLCH 的色相与明度映射到地图上。" >}}

## 可视化

假设我们想在地图上可视化角度（0 到 360 度）。该怎么做？可以用色环！于是不同角度会显示为不同的色相。为此 ClickHouse 提供了[色彩空间之间的转换](https://presentations.clickhouse.com/2025-release-25.7/#9)函数：`colorOKLCHToSRGB` 与 `colorSRGBToOKLCH`。

大多数显示器和显卡使用的色彩空间叫 sRGB，它包含三个通道（红、绿、蓝），并经过伽马校正（它们是非线性的，以便给较暗的颜色更多分辨率，因为暗色之间的差别比亮色之间更容易被分辨出来）。

还有另一种色彩空间，叫 [OKLCH](https://oklch.com/)。它包含三个通道：明度（Lightness）、色度（Chroma）和色相（Hue）。它是圆柱形的，因为 L 与 C 通道沿直线取值（比如在 0 到 1 之间；不过有些值可能超出显示设备的范围），而 Hue 通道是圆形的（表示 0 到 360 度之间的一个角度）。它的设计目标是线性的（意思是，如果在该色彩空间里做线性渐变，渐变看起来是正常的，名字也由此而来），并且追求感知均匀（意思是，在该空间里对两种颜色取平均，得到的颜色也被感知为两者的平均；如果你固定 L 与 C 只改变 Hue，结果会被感知为具有相同的亮度）。

让我们用这个色彩空间来映射飞机的航向：

[![航向](https://clickhouse.com/uploads/heading_87061b8bfa.png)](https://adsb.exposed/?dataset=Planes&zoom=5&lat=36.0314&lng=-98.4165&query=ed99deb24cc4f2a2026034df3d7dd447)

## 气压

让我们筛选出高度至少 10000 英尺的飞机，把某一天的 `altitude` 与 `geometric_altitude` 之差画到地图上：

[![气压](https://clickhouse.com/uploads/pressure_4c97106659.png)](https://adsb.exposed/?dataset=Planes&zoom=5&lat=37.1785&lng=-95.2295&query=d095cd7b312291b682d3c9f1dafad188)

这看起来出人意料地漂亮！更有意思的是，换一天画面就变了。

[视频：2025 年 4 月 2 日起 25 天内美国上空气压差的动态可视化](https://clickhouse.com/uploads/pressure_cb1ce8d22f.mp4)

*2025 年 4 月 2 日起 25 天内美国上空气压差的可视化。每一帧代表一个 24 小时滑动窗口，帧与帧之间前进 6 小时。*

我并没有从这些数据里反演出真实温度。维基百科上的公式看起来很复杂，我不想套用它。Niklas Oberhuber 也没有用那个公式，而是自建了一个模型。而我对漂亮的图已经满意了。

## 漂移角

当存在强而稳定的侧风时，飞机会顶着风飞。它们甚至可以顶着风着陆，这叫做「蟹形进场」（crabbing）。在 ADS-B 数据里有两个字段：一个是 `track_degrees`，表示飞机指向的角度；另一个是 `aircraft_true_heading`，表示相对于飞机周围流动空气的角度。把一个角减去另一个角，就得到「漂移角」（crabbing angle）。让我们把它可视化出来：

[![漂移角](https://clickhouse.com/uploads/crabbing_319dc835ee.png)](https://adsb.exposed/?dataset=Planes&zoom=5&lat=45.4119&lng=4.8697&query=6b7872ee6c34260ef470f5fd675f7d58)

可惜的是，这些数据在美国大部分取不到，但在欧盟可以。大概是因为当地的某些监管规定。

## 风

现在来算风向和风速。这需要一些三角函数，而且不动笔在纸上画，很难把这些公式想明白。

下面是我们在上一步算出的「漂移角」（也可以叫它「偏流角」）：

```sql
positiveModulo(track_degrees - aircraft_true_heading + 180, 360) - 180 AS drift_angle,
```

风速可以这样计算：画一个三角形，一边是 `ground_speed`，另一边是 `aircraft_tas`（空速），两边之间的夹角是 `drift_angle`。第三边的长度（也就是 `ground_speed` 与 `aircraft_tas` 两个矢量的差）就是风速：

```sql
sqrt(
    pow(ground_speed, 2) + pow(aircraft_tas, 2) -
    2 * ground_speed * aircraft_tas * cos(radians(drift_angle))
) AS wind_speed,
```

用类似的规则可以算出风的绝对方位角：

```sql
positiveModulo(track_degrees +
    if(drift_angle < 0, -1, 1) * degrees(acos(
        greatest(-1, least(1,
            (pow(ground_speed, 2) + pow(wind_speed, 2) - pow(aircraft_tas, 2)) /
            (2 * ground_speed * if(wind_speed > 0.1, wind_speed, 1))
        ))
    )) + 180, 360
) AS wind_direction,
```

我们想把风向显示在地图上。但有时地图上的一个像素会包含多个数据点，需要把它们聚合起来求平均。角度怎么求平均？比如 10 度和 350 度的平均是多少？（答案应该是 0。）其实我们需要的还更多：以风速为权重、对风向角做加权平均，这样风越大贡献越大。

为此，我们把风向和风速看作风矢量的极坐标。而我们需要的结果是平均风矢量。平均是线性坐标空间里的函数，所以不能简单地直接用在极坐标上。我们可以对函数做坐标变换，但更简单地说：应该把 (方向, 速度) 坐标转成线性坐标 (x, y)，在 x 和 y 两个方向上分别求平均，再转回极坐标，把角度取出来作为平均值：

```sql
positiveModulo(degrees(atan2(
    avg(sin(radians(wind_direction)) * wind_speed),
    avg(cos(radians(wind_direction)) * wind_speed)
)), 360) AS avg_wind_direction,
```

现在有了风向角和风速，很自然会把角度映射到色相、把速度映射到明度：

[![风](https://clickhouse.com/uploads/wind_edc9f29b7d.png)](https://adsb.exposed/?dataset=Planes&zoom=5&lat=45.4119&lng=4.8697&query=ec1376e91336d70a77914a6ea2c22acc)

我把生成的图和 https://earth.nullschool.net/ 上的实际天气数据对比了一下，看起来和预期完全一致！

[视频：2025 年 1 月 1 日起 25 天内欧洲上空风的动态可视化](https://clickhouse.com/uploads/wind_f6f91a5794.mp4)

*2025 年 1 月 1 日起 25 天内欧洲上空风的可视化。每一帧代表一个 24 小时滑动窗口，帧与帧之间前进 6 小时。*

> 💡 **译注**：角度求平均这个坑值得说清楚，因为它和「风能不能算对」直接相关。`avg(10, 350)` 得到 180——正好是真实答案 0 的反方向，误差 180 度。原因在于角度是圆形量，而 `avg` 假设数值空间是一条直线，直线上的「中间」在圆周上恰恰是最远的点。作者的做法是先在单位圆上取每行数据的 (sin θ, cos θ) 并按风速加权求和（`sin·speed`、`cos·speed` 就是先缩放再加权），再对两个分量分别平均，最后用 `atan2` 反解角度。用 `atan2(y, x)` 而不是 `atan(y/x)`，是因为前者能区分四个象限、且能自动处理 x 为 0 的情况——这就是为什么这段 SQL 在结构上必须写成两路平均而不是一个 `avg`。另外注意 `if(wind_speed > 0.1, wind_speed, 1)` 这个除法保护：低速时方向是不可靠噪声，用 1 兜底避免除零。

## 结语

ADS-B 是一座数据金矿，而当它能被 ClickHouse 实时查询时，才真正大放异彩。

*附赠：如何做视频可视化。准备一个[像这样的查询](https://pastila.nl/?03f73efc/6e0a10a5586f9a049a6747c36feb7373#oCbctgncESvUFSUc8eteyg==)。把它复制到 adsb.exposed。打开浏览器控制台。复制并运行下面这段代码：`frame = 0; const id = setInterval(() => { query_elem.value = query_elem.value.replace(/(\d+) AS frame/, `${frame} AS frame`); updateMap(); if (frame >= 100) { clearInterval(id) }; ++frame; }, 10000)`。第一次运行是为了把图片预热进缓存。跑完之后，把更新间隔改成一秒，启动 `recordmydesktop` 并再跑一遍。生成的视频可以用 ffmpeg 这样处理：`ffmpeg -y -i out.ogv -ss 4.5 -to 105 -filter:v "crop=2149:1218:893:666,thumbnail=15,setpts=0.1*PTS" -qscale:v 10 -an pressure.ogv`，其中时间偏移是靠看视频手工找出来的，裁剪框是通过截屏再用图形编辑器的选区工具确定的。这条 ffmpeg 命令是 Claude 拼出来的。*

---

## 总结

- **冗余是信息的来源。**气压高度与几何高度、空速与地速、真航向与航迹角——这三对测量各自独立，差值里就藏着气压、风和漂移。这套思路可以直接搬到任何「同一物理量有两套独立传感器」的系统上。
- **角度、周期量不能用线性统计。**`avg` 对 10° 和 350° 会给出 180°，与正确答案差 180 度。要么在单位圆上分别平均 `sin`/`cos` 再 `atan2` 反解，要么明确知道自己在算的是什么。
- **加权平均要在展开后的坐标里做。**以风速为权重求风向平均，正确顺序是「先缩放成向量 → 分方向平均 → 反解角度」，而不是「先平均角度 → 再乘权重」。
- **OKLCH 适合承载「角度 + 强度」这类二维信息。**H 通道圆形对应角度，L 通道线性对应强度，感知均匀保证了等明度换色相不会被误读成亮度变化——这比把角度硬塞进 RGB 三个通道要稳得多。
- **「没做」的部分也值得写清楚。**作者明确说了没有从数据反演温度，因为公式复杂、别人也是自建模型。这种交代比含糊带过更可信，也划清了「验证过的结论」和「只是好看的图」的边界。
- 一句话概括：这篇文章真正的技术点不是地图，而是「两个不完美的测量相减，可以换出一个全新的物理量」——剩下的都是配色。
