# 用 Grafana 实时追踪飞机：如何用你自己的 dashboard 可视化头顶的航班

> 原文标题：Tracking planes with Grafana in real time: How to visualize the aircraft overhead with your own dashboard
> 原文链接：https://grafana.com/blog/tracking-planes-with-grafana-in-real-time-how-to-visualize-the-aircraft-overhead-with-your-own-dashboard/
> 发布日期：2025-07-26

---


## 核心要点

- 天线。你需要一根能支持 1090MHz 频率的 SDR 天线来接收 ADS-B 数据。我用的是一根 Nooelec Indoor Aerial，类似这个
- 树莓派（Raspberry Pi）。我用的是 Model 3，但 4 或 5 完全没问题。你也可以用类似的单板计算机
- adsb2loki。这是一个容器/Go 二进制，负责从 Pi 抓取数据并发给 Grafana
- 我已把 adsb2loki 这个 Go 应用与 dashboard 文件放在 GitHub 上，并发布了 Docker 容器，欢迎去看看
- FlightAware 与 Flightradar24 这类网站，几乎完全由像我这样的人采集数据并喂给它们来驱动

## 导读

我从小就着迷于飞机。无论是为了度假登机时的那种兴奋，还是在地面上仰望它们时的那种惊叹，这些了不起的机器总带着某种魔力。（全文分 4 个小节展开。）

---

时间快进几年，现在我们用各种 app 就能在掌心里实时追踪飞机。

我住在英国 Swansea（很快会搬到 Bristol），幸运地处在往返美国乃至更远地区航班的航路下方。所以认识我的人——朋友、家人、我的伴侣——都不意外：只要看到头顶有飞机，我就会掏出航班追踪 app 看它飞去哪儿。

作为 Grafana Labs [Professional Services](https://grafana.com/professional-services/?pg=blog&plcmt=body-txt) 团队的高级解决方案架构师，我平时的工作就是帮人们可视化各种有意思的数据。所以某个晚上我决定用这些技能做个人项目：**构建一个能实时显示附近飞机的 Grafana dashboard**，数据来自我的 ADS-B 接收器，并摄入到 Grafana Cloud Logs。下面讲讲我是怎么做的。

## ADS-B 是什么、它做什么

广播式自动相关监视（Automatic Dependent Surveillance–Broadcast，ADS-B）是一项飞机用来广播其位置、速度、高度及其它飞行数据的技术。这些信号通过无线电波传输，任何拥有合适设备的人都能接收到。这里就轮到[软件定义无线电](https://en.wikipedia.org/wiki/Software-defined_radio)（SDR）登场了。SDR 设备让你用软件来处理解码无线电信号，比如飞机广播的那些。

我平时出于好奇掏出来的那些航班追踪 app 呢？[FlightAware](https://www.flightaware.com/) 与 [Flightradar24](https://www.flightradar24.com) 这类网站，几乎完全由像我这样的人采集数据并喂给它们来驱动。任何有一点基础硬件的人都能做这件事。作为向你交付数据的回报，你能访问到数以百万计的航空追踪爱好者共享的数据。

## 你需要什么

要开始你的航班追踪之旅，需要以下这些零碎：

- **树莓派（Raspberry Pi）**。我用的是 Model 3，但 4 或 5 完全没问题。你也可以用类似的单板计算机。
- **SDR USB 棒**。有[很多](https://www.rtl-sdr.com/roundup-software-defined-radios/)可选。我用的是 FlightAware Pro Stick。
- **天线**。你需要一根能支持 1090MHz 频率的 SDR 天线来接收 ADS-B 数据。我用的是一根 Nooelec Indoor Aerial，类似[这个](https://thepihut.com/products/3dbi-ads-b-1090mhz-sma-antenna-w-magnetic-base?variant=20063046926398&country=GB&currency=GBP&utm_medium=product_sync&utm_source=google&utm_content=sag_organic&utm_campaign=sag_organic&gad_source=1&gad_campaignid=11673057096&gbraid=0AAAAADfQ4GEPITx5oNRp1DmazLwaN2PzZ&gclid=Cj0KCQjw-NfDBhDyARIsAD-ILeDsbtQ6KWhg3LhB0NDryYBAtEv_ld07qpgsGoqYEOU5p5szRKBAsEkaAlA5EALw_wcB)。
- **[adsb.im](http://adsb.im) feeder 镜像**。这是你要在树莓派上运行的东西。
- **[adsb2loki](https://github.com/burnettdev/adsb2loki)**。这是一个容器/Go 二进制，负责从 Pi 抓取数据并发给 Grafana。
- **[Grafana Cloud 账号](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**。我们的[免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)就很好用！如果你跑开源版，也可以把数据直接发给 Grafana Loki。

> **注**：外面有很多社区专门研究 ADSB 航班追踪，还有其它可以用来进一步扩展覆盖范围的设备。那远超一篇入门指南的范围，但有很多论坛和 Discord 频道能帮你了解不同设备。这确实只是一篇给刚开始飞机追踪之旅的人看的指南。

我树莓派上的 [adsb.im](http://adsb.im) 镜像提供了很多很酷的特性，比如能把数据"喂"给许多不同的航班追踪提供方。方便的是，它还暴露了一个 JSON 端点，返回所有附近的飞机——这就是整个项目的基础。这给了我一个完美的切入点，去写一个小的 Go 脚本（就叫 [adsb2loki](https://github.com/burnettdev/adsb2loki)），每五秒取一次这个数据并发给 [Grafana Cloud Logs](https://grafana.com/docs/grafana-cloud/send-data/logs/?pg=blog&plcmt=body-txt#get-started-with-grafana-cloud-logs)。

结果呢？每五秒，新鲜的飞机定位数据就被流式推入 Grafana Cloud，随时可查询、可视化与探索。

## 可视化飞行数据

数据已经在流动，真正好玩的部分开始了：在 Grafana 里可视化它。幸运的是，Grafana 内置了强大的 [geomap](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=blog&plcmt=body-txt) 可视化 panel，正适合这类场景。它支持经纬度字段、动态图层与灵活的样式，是把飞机位置画到实时地图上的理想选择。

### 创建 geomap panel

要配置它，新建一个 dashboard panel 并选择 "Geomap" 作为可视化类型。在查询构建器里配置你的数据源以拉取需要的飞机记录——你至少需要提取纬度、经度与时间戳字段。为了增强功能，还可以加上飞机标识、高度、速度，以及任何你想在 tooltip 里展示的其它元数据。

如果你用的是 adsb2loki，你的查询大概是这样的：

```logql
{service="adsb"}
```

不过，如果你用别的方式把数据送进 Grafana Cloud Logs，就需要相应设置 label 过滤器。

### 应用 transformation

我早期必须修正的一件事，是让 Grafana 只显示飞机的最后一个位置（否则可视化看起来会非常乱）。要做到这一点，需要加几个简单的 transformation。

#### 提取字段

应用 "Extract fields" transformation，把来源设为 "Line"。这会提取日志行里的所有不同字段，让它们能在后续 transformation 中使用。

#### 过滤掉你不需要的字段

默认情况下，飞机数据 payload 里有很多字段对我们的可视化来说并不需要。因此第二个 transformation 应该是 "Filter fields by name"，选择你需要的。就本项目而言，我只选了以下这些：

- Squawk
- Nav\_altitude\_mcp
- Flight
- Lat
- Lon
- Nav\_heading
- ownOp

### 设置 "Group by"

最后，我只想在 geomap 上暴露最后一个数据点，这样每架飞机在地图上只有一个位置（最新上传的那个）。

应用 "Group by" transformation，然后把 "flight" 字段设为 "Group by"，其它字段设为 "Calculate" 与 "Last"。这确保只有最后一条日志条目会被纳入可视化。

### 应用地图图层配置

接下来，在 geomap panel 里配置 "Map layer" 设置。把 "Location Mode" 设为 "Coords"，并把你的纬度、经度字段映射到对应的数据列。在 "Style" 下，你可以自定义标记外观、选择标记（自然，你会想用飞机那个）、根据高度调整大小，或用不同颜色代表机型或速度。

要实现实时更新，启用 "dashboard auto-refresh interval" 并设置成与你的数据摄入频率一致（在本例中是每五秒）。这确保当新飞机数据到达时，地图会自动更新，显示头顶最新的位置。

结果就是一张动态的实时地图，展示你的接收器能看到的飞机及其航迹与细节，全部直接渲染在 Grafana 熟悉的界面里。

我得说，看着它刷新、一边工作一边把它开着放在背景里，有种相当疗愈的感觉。如果你想自己试试，可以访问我的实时 dashboard [这里](https://elfordo.grafana.net/public-dashboards/5faf150d58cd4b818e0b3d98c2d35dfd)。

> **额外提示**：如果你想再进一步，Grafana 也能在地图上画出机场。只需在 "Map layers" 里再加一个图层，把图层类型设为 "GeoJSON"，并把 URL 设为 "public/gazetteer/airports.geojson"。

## 最后想法

如果你手边正好有一块闲置的树莓派，我强烈建议买一个 FlightAware 或类似的 SDR 棒，把数据喂进 Grafana。这是做出视觉上很吸引人的 dashboard、让你的数据活起来的好办法。我已把 adsb2loki 这个 Go 应用与 dashboard 文件放在 [GitHub](https://github.com/burnettdev/adsb2loki) 上，并发布了 Docker 容器，欢迎去看看。也欢迎提 PR！

也值得指出，这只是在 Grafana 里用 geomap 可视化追踪事物的一种方式。你可以追踪任何暴露坐标的东西，只要它被存进 Grafana Cloud Logs。

我也对树莓派上用的 [adsb.im](http://adsb.im) feeder 镜像印象很深。（它负责从 SDR 取回并解码数据，但也让给 Flightracker24、FlightAware 等站点喂数据变得简单。）下载镜像、刷到 SD 卡、启动树莓派，简单得不行。几分钟后一切就跑起来了。他们还有一套很棒的[文档](https://adsb.im/howto)讲怎么跑这个 feeder 镜像，以及一些推荐硬件。

那接下来做什么？我现在在探索追踪火车——另一个我很想投入的令人兴奋的项目。敬请期待！（P.S. 感谢我的同事 [Rob Knight](https://www.linkedin.com/in/rknightion/)，是他最初给了我这套硬件，也和我一起完成了这篇博客，而且他也是个航空爱好者！）

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等最简单的方式。我们提供慷慨的永久免费额度，以及适用于各种场景的套餐。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

下图示意从天线到地图的完整数据链路：

```
   1090 MHz 无线电波                    树莓派                         Grafana Cloud
 ┌──────────────────┐          ┌──────────────────────┐       ┌────────────────────────┐
 │  头顶的飞机        │          │  SDR USB 棒           │       │  Grafana Cloud Logs     │
 │  · 位置(经纬度)    │──广播───▶│  （解码 ADS-B）        │       │  {service="adsb"}       │
 │  · 高度 / 速度     │          │        │             │       │         │              │
 │  · 航班号 / 呼号   │          │        ▼             │       │         ▼              │
 │  · 航向 / Squawk  │          │  adsb.im feeder 镜像  │       │   Loki（日志存储）       │
 └──────────────────┘          │  （JSON 端点 /data/）  │       └────────────────────────┘
                               └──────────┬───────────┘                 │
                                          │ 每 5 秒轮询                  │
                                          ▼                            ▼
                               ┌──────────────────────┐       ┌────────────────────────┐
                               │  adsb2loki（Go/容器）  │──推送─▶│  Geomap panel           │
                               └──────────────────────┘       │   ① Extract fields      │
                                                              │   ② Filter fields       │
                                                              │   ③ Group by + Last     │
                                                              │   ④ Location Mode:Coords│
                                                              │   ⑤ auto-refresh 5s     │
                                                              └────────────────────────┘
                                                                        │
                                                                        ▼
                                                              一张实时地图：每架飞机
                                                              只显示最新位置
```

> 💡 **译注**：**"每五秒一条、只显示最新位置"这套设计背后是一个通用的可视化原则**：当数据是"实体的当前位置"而不是"随时间变化的值"时，你必须在地图上做去重。否则同一架飞机在过去一分钟里留下的十几个坐标会同时显示，看起来像一串拖尾——而且越飞越快、越拖越长，最终糊成一团。作者用 `Group by flight` + `Calculate: Last` 解决，本质是**在查询层完成"取每个实体的最新一行"**。同样的模式适用于任何"追踪实体位置"的场景：物流车辆、外卖骑手、移动设备。

> 💡 **译注**：**为什么数据存进 Logs（Loki）而不是 Prometheus 指标**？因为这里的每条记录是"一架飞机在某一刻的完整状态"——十几个字段、航班号是字符串、位置是不断变化的浮点数。这是典型的**高基数、事件型数据**，正适合日志模型（label 少、内容自由）。如果硬塞进 Prometheus，`flight` 会变成高基数 label 直接引爆指标数量。反过来，如果你想做"每小时经过我头顶的航班数"这类聚合趋势，那才应该用指标。**同一个项目里两种数据模型可以并存**，关键看你想问什么问题。

> 💡 **译注**：注意 **`Extract fields` + `Filter fields by name` 这个两步组合**是一对很常用的搭档。第一步把"一行文本里塞着的 JSON"摊平成真正的列，第二步把不需要的列丢掉。第二不是可选的——`adsb.im` 的 payload 有几十个字段，全留在 data frame 里会让后续 `Group by` 变慢，也会让 tooltip 变得没法看。实践建议：**先全量提取看清楚有哪些字段，再逐个删到只剩你要的**，比凭猜写字段名靠谱。

> 💡 **译注**：这个项目的架构用一句话概括就是：**"用日志系统当消息队列 + 用 geomap 当终端"**。`adsb2loki` 这个 Go 程序其实只做了一件事——定时 HTTP GET 一个 JSON 端点，把结果按日志行发出去。没有消息队列、没有 schema 定义、没有数据库建表。这正是"日志模型"作为**最快落地路径**的价值：任何能吐出 JSON 的东西，五分钟就能在 Grafana 里看到图。等需求变复杂了（比如要做长期聚合、要关联其它数据），再考虑迁到指标或专门的时序存储。

> 💡 **译注**：顺带说一句 **ADS-B 本身的含义**：它是"广播式"的，意味着**任何人用一根天线就能收到**——飞机并不知道谁在听，也不做鉴权。所以 FlightAware 这类服务能靠爱好者众包建起全球覆盖。这对可观测性有一个有趣的类比：**"数据生产方开放广播、消费方自由接入"** 正是 OTel 想对遥测数据达成的状态，只不过 ADS-B 是靠无线电的物理广播特性天然实现的。

---

## 总结

**关键结论**

- 天线。你需要一根能支持 1090MHz 频率的 SDR 天线来接收 ADS-B 数据。我用的是一根 Nooelec Indoor Aerial，类似这个
- 树莓派（Raspberry Pi）。我用的是 Model 3，但 4 或 5 完全没问题。你也可以用类似的单板计算机
- adsb2loki。这是一个容器/Go 二进制，负责从 Pi 抓取数据并发给 Grafana

**行文脉络**

- ADS-B 是什么、它做什么
- 你需要什么
- 可视化飞行数据
- 最后想法

*（本段由正文结构与核心要点自动整理。）*
