# 点亮你的 dashboard：如何在 Grafana Cloud 中可视化 CheerLights IoT 项目

> 原文标题：Lighting up your dashboards: How to visualize the CheerLights IoT project in Grafana Cloud
> 原文链接：https://grafana.com/blog/lighting-up-your-dashboards-how-to-visualize-the-cheerlights-iot-project-in-grafana-cloud/
> 发布日期：2025-09-26

---


## 核心要点

- 它在中心显示当前颜色，外圈显示之前 12 个颜色
- CheerLights 的 JSON feed 正好是理想的数据源，因为它包含最近 100 个颜色的信息
- 为简洁起见我略去了一些数据项，请想象 feeds 这个 key 里有一个包含 100 个对象的数组，每个对象记录一次颜色变更
- 我的做法是：先取每条记录的时间戳并除以 3,600,000（一小时的毫秒数）
- 然后用一个 floor transformation 把它向下取整到最近的整数小时，再乘回 3,600,000，得到的就是「该次颜色变更所在小时的起点」这个时间戳

## 导读

我最近加入了 Grafana Labs 的 Developer Advocacy 团队，一直在摸索如何加速自己的 Grafana 学习之路。（全文分 7 个小节展开。）

---

和社区里很多人一样，我第一次接触这个开源项目，是因为当时需要一个能轻松可视化外部数据库中数据的办法——大多是通过 SQL 查询。而我在工作之外的一项长期个人爱好是折腾物联网（IoT）设备，于是我决定把这份热情带进 Grafana 的学习中，看看两者能怎么连起来。

在这篇文章里，我会展示自己如何搭出一个 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) dashboard，用来展示广受欢迎的 [CheerLights](https://cheerlights.com/) IoT 项目的当前状态与历史状态。继续往下读，你可以在家复现这个项目——或者直接跳过，去看我在 Grafana Play 上公开的[实时 CheerLights dashboard](https://play.grafana.org/d/c1467936-aba3-4550-8694-3fd66198ecc2/cheerlights)。

## CheerLights 简介

CheerLights 由 [Hans Scharler](https://nothans.com/) 于 2011 年创立，是一个**全球性的同步灯光装置网络**，任何人都可以控制它。对学习 IoT 设备的人来说，我认为 CheerLights 是完成[「Hello, World!」LED 闪烁项目](https://projects.raspberrypi.org/en/projects/getting-started-with-the-pico)之后一个不错的下一步。

任何人都可以通过项目 [Discord](https://cheerlights.com/discord) 里的机器人，或通过与项目的 [BlueSky](https://bsky.app/profile/cheerlights.bsky.social) 或 [Mastodon](https://mastodon.social/@cheerlights) 账号互动，来设置当前的 CheerLights 颜色。下面是「从 Discord 设置 CheerLights 颜色」的一个例子，这也是我常用的方式。

![聊天界面截图，展示 CheerLights 命令与 Red、Green、Blue 等颜色选项；其中一条消息把 CheerLights 设为红色。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1870x1114%2F97051ca82e%2Fcheerlights-color-from-discord.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

在上面的例子里，我选择把 CheerLights 颜色设为红色。你可以在机器人的初始回复里看到支持的完整颜色范围。

那么，当有新颜色被设置时会发生什么？世界上每一个 [CheerLights 装置](https://cheerlights.com/build/)——可以是实体的灯光展，也可以是网页、小组件或应用上的虚拟展示——都会通过以下一种或多种方式收到这次更新：

- 订阅项目 **MQTT broker** 上的消息。
- 消费项目 [ThingSpeak Channel](https://thingspeak.mathworks.com/channels/1417) 上的 **JSON feed**。

下面是我用一块多色 LED 矩阵搭出来的 CheerLights 装置。它在中心显示当前颜色，外圈显示之前 12 个颜色。

![一台 CheerLights LED 灯装置的照片，包含红、蓝、绿、黄等色块。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1500%2Ff57a70631f%2Fcheerlights-installation.jpg&w=3840&q=75)

想进一步了解 CheerLights 的架构，请查看[项目官网](https://cheerlights.com/learn/)。

## 为 dashboard 收集数据

我决定用 Grafana Cloud 免费套餐来搭这个 CheerLights dashboard。（如果你还没有免费的 Grafana Cloud 账号，可以今天就[注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个。）

只展示最新一个颜色的 dashboard 似乎有点太简单了，所以我决定往 Grafana Cloud 里加入一些额外的分析。CheerLights 的 JSON feed 正好是理想的数据源，因为它包含**最近 100 个颜色**的信息。

下面是这个 feed（[可在这里的 ThingSpeak 上访问](https://api.thingspeak.com/channels/1417/feed.json)）的样子。

```json
{
  "channel": {
    "id": 1417,
    "name": "CheerLights",
    …
  },
  "feeds": [
    {
      "created_at": "2025-06-24T21:41:13Z",
      "entry_id": 1037549,
      "field1": "blue",
      "field2": "#0000ff"
    },
    {
      "created_at": "2025-06-24T21:41:37Z",
      "entry_id": 1037550,
      "field1": "pink",
      "field2": "#ffc0cb"
    },
    …
  ]
}
```

为简洁起见我略去了一些数据项，请想象 `feeds` 这个 key 里有一个包含 100 个对象的数组，每个对象记录一次颜色变更。数组里的**最后一个对象**代表当前颜色。

这看起来正是我需要的：既能在 dashboard 上展示当前颜色，又能对历史颜色做一些分析，而且**不需要把数据存进数据库**。但我心里有个疑问：我要怎么把数据从一个 JSON API 端点接进 Grafana Cloud dashboard？

### 选择数据源：To Infinity and beyond!

我此前使用 Grafana 数据源的经验仅限于 PostgreSQL 和 MySQL，因为我大部分时间都在跟关系型数据库打交道。但我知道 Grafana Labs 的「大帐篷」哲学让用户能可视化来自各种来源的数据。快速翻了一下 Grafana 文档后，我判断 [Infinity 数据源插件](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/?pg=blog&plcmt=body-txt) 就是我要的东西。

Infinity 数据源是一个通用插件，能借助已有的 REST API 把各种系统的数据拉进 Grafana——无论是 Grafana OSS、Grafana Enterprise，还是本例中的 Grafana Cloud。想了解更多，建议看看[这篇博客](https://grafana.com/blog/2025/09/04/whats-new-in-the-infinity-data-source-for-grafana-support-for-jq-parser-additional-http-methods-and-more/?pg=lighting-up-your-dashboards-how-to-visualize-the-cheerlights-iot-project-in-grafana-cloud&plcmt=in-text)，以及专门讲 Infinity 数据源的[学习之旅](https://grafana.com/docs/learning-journeys/infinity-json/?pg=blog&plcmt=body-txt)。

## 把 CheerLights 数据读进 Grafana Cloud

第一个目标是把 JSON feed 里的数据取进 Grafana Cloud，并且能原样展示出来。用一个 [table panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt) 来做这件事非常合理，于是我就从那儿开始。和其他 panel 类型一样，table 需要一个数据源，所以我选了 Infinity（`grafanacloud-infinity`）。

Infinity 数据源有大量配置选项和不同的数据解析方式。CheerLights 的 feed 是一个相当直接的 JSON 结构，通过一个 API 端点访问、不需要任何认证或自定义 HTTP header，这让事情大大简化。不过要注意，自定义 header、POST 请求以及其他配置选项在这里**同样都是支持的**。

### 配置 Infinity 数据源

我按下图配置了 Infinity 数据源，给它 JSON feed 的 URL 以及指向 `feeds` 数组的路径——那里面才是我要的数据。

![Grafana Infinity 数据源设置页面截图，包含认证、文档与私有数据源连接等选项。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1077%2F02975e43d9%2Fcheerlights-welcome-to-infinity-data-source.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

feed 里的字段名没什么意义，所以我给它们配了替代名称，并确保 Grafana Cloud 把数据里的 `created_at` 时间戳**按时间**而不是按字符串来解释。

![Grafana Cloud UI 截图，展示 Infinity 数据源的各项配置选项。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1306%2Fe8fa1aa319%2Fcheerlights-configuring-infinity.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

在 **Transformations** 标签页里，我配置了一个 transformation，把数据按时间倒序排列，让最新的条目排在最前面。

![Grafana Cloud UI 展示一个进行中的 "Sort by" transformation，"time" 被选为字段，reverse 选项已打开。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x373%2F696ce96c7b%2Fcheerlights-transformation-tab.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

### 加点颜色

最后，我想把 CheerLights 的颜色用作表格每一行的背景色。

![表格展示颜色名、hex 编码与时间戳三列，包含红、粉、黄、绿等颜色。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1212x958%2F13464ef02f%2Fcheerlights-background-color-for-each-row.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

我的做法是配置一组 [value mapping](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-value-mappings/?pg=blog&plcmt=body-txt)，把 CheerLights 的颜色名映射到颜色，然后用这些颜色高亮表格中的行。

![Grafana Cloud 界面展示 value mapping 与颜色选项，颜色选择器打开，显示橙色对应的 RGB (255, 165, 0)。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1748x1312%2F374b45c354%2Fcheerlights-value-mapping.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

为了让背景色出现在表格的每一列上，我把 table 的 cell type 设为 "Colored background"，并确保每一列的 cell type 属性都设为 "Auto"。

## 展示当前颜色

任何 CheerLights 装置最醒目的组件，通常就是当前颜色的展示。[stat panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt) 看起来很适合把颜色和它的名字展示成一个「主角」指标。

这个配置起来非常简单：我只是把数据源设为之前加到 dashboard 上的那个 table panel，然后配一套类似的 value mapping 让彩色背景生效。

为了从数据源取到最新的颜色，我在配置 stat panel 时选了 **Last** reducer 函数（记住——数据里最新的颜色在最后），并选择包含颜色名文本的那个数据字段。

![Grafana Cloud 界面截图，展示可视化选项与 "Stat" 下拉选择。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F572x704%2F3425035db6%2Fcheerlights-stat-visualization.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

![一个 stat panel，背景是明亮的橙色，标签为 "Current Color"，中间是加粗的白字 "orange"。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1298x484%2Fca303527d5%2Fcheerlights-current-color-orange.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 用条形图加上基础分析

展示系统的当前状态很好，但我还想通过引入一些基础分析来给 dashboard 增加价值。基于手上的数据，我打算往 dashboard 里加几个 [bar chart panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/bar-chart/?pg=blog&plcmt=body-txt)，用来回答下面两个问题：

- 哪些 CheerLights 颜色最受欢迎？
- 颜色更新的频率如何？

这两个 panel 都不需要新的数据源——我可以直接在每一个里复用原始 table 已有的数据。

### 按流行度展示 CheerLights 颜色

把已有的 table panel 选为第一个条形图的数据源之后，我需要按颜色聚合数据，并统计每个颜色值的数量。为了让图易读，我想让颜色按频次排序，从高到低。

这是通过在添加数据源时用几个 [transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt) 做到的。第一个 transformation 按颜色字段对数据分组，然后统计每组的记录数，并忽略颜色被选中的时间（这里它不相关）。

第二个 transformation 把得到的计数按降序排序，于是我就得到了下面这样的条形图。

![Grafana Cloud UI 展示 transformation 配置选项，包括按字段分组。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x484%2F2e33230018%2Fcheerlights-transformation-group-by.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

和之前一样，我用 value mapping 给柱子填上正确的 CheerLights 颜色码。

![Grafana Cloud 中标题为 "Last 100 by Color" 的条形图，其中红色最高。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x701%2F9fe4462591%2Fcheerlights-bar-chart.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

### 统计每小时的颜色变更次数

最后一个 panel 上我稍微大胆了一点，需要在这份数据上做一系列 transformation。和其他 panel 一样，我复用了原始 table 已有的数据源。

下面是最终条形图的样子。

![Grafana Cloud 中标题为 "Color Changes per Hour" 的条形图，显示 6 月 30 日出现峰值。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x634%2Fef14ef559a%2Fcheerlights-color-changes-by-hour.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

这一张比前面几个 panel 需要更多数据整形。为了统计每小时的变更次数，我首先得算出每次颜色变更落在哪个小时的「桶」里。

我的做法是：先取每条记录的时间戳并除以 `3,600,000`（一小时的毫秒数）。这样得到的是从 epoch 起算的小时数。然后用一个 [floor transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt/#transformation-f) 把它向下取整到最近的整数小时，再乘回 `3,600,000`，得到的就是「该次颜色变更所在小时的起点」这个时间戳。

接着，我加了一个 transformation 按这些新的「整点起点」时间戳分组，并统计每组里的条目数，这跟上一个条形图类似。

![Grafana Cloud UI 展示用于按整点分组并统计条目数的一系列 transformation。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x869%2F8c6ebb6ecf%2Fcheerlights-transformations-for-per-hour-color-changes.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

## 把所有数据拼到一起

加完所有不同的 panel 并按自己的喜好排好之后，最终 dashboard 长这样。

![一个 Grafana Cloud dashboard 展示颜色数据：一个大的 "orange" stat panel、颜色历史表格与两张条形图。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x993%2Fca0ee4be46%2Fcheerlights-final-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

现在我有了一处集中的地方，可以查看当前 CheerLights 颜色、回顾颜色变更历史、并看到与 CheerLights 项目相关的其他整体趋势。比如在上面的截图里，我们可以看到红色最近是最受欢迎的颜色，而 6 月 30 日上午 9 点出现了一次异常多的颜色变更。

如前所述，我已经[把这个 dashboard 加到了 Grafana Play](https://play.grafana.org/d/c1467936-aba3-4550-8694-3fd66198ecc2/cheerlights)——那是我们的公共沙盒环境，你可以在里面学习 Grafana 的各种东西。一定要去看看！

## 暂时收尾

那么，从这个相对简单的 dashboard 里我学到了什么？

首先，我发现 Grafana Cloud **可以读取、转换、可视化并聚合来自数据库之外其他来源的数据**。我也了解了 Infinity 数据源，以及如何把一个 panel 里的数据复用作另一个 panel 的数据源，从而把重复的 API 请求降到最低。

这不是我与 CheerLights、Grafana Cloud 旅程的终点，所以请期待更多好玩的 IoT 相关项目。

---

下图把这个 dashboard 的数据流画出来——**注意两个关键设计，它们让整个方案在"不建数据库"的前提下仍然高效**：

```
                    ThingSpeak JSON feed（最近 100 个颜色）
                    https://api.thingspeak.com/channels/1417/feed.json
                                    │
                                    │ ① 只请求一次
                                    ▼
              ┌──────────────────────────────────────────────┐
              │  Infinity 数据源（grafanacloud-infinity）      │
              │   URL + JSONPath: feeds                       │
              │   + 字段重命名（field1→color, field2→hex）    │
              │   + created_at 按 time 解释                    │
              │   + 一个 transformation：按时间倒序            │
              └───────────────────────┬──────────────────────┘
                                      │
                                      ▼
              ┌──────────────────────────────────────────────┐
              │  ① table panel  ← 唯一的"原始数据持有者"       │
              │     value mapping: 颜色名 → 颜色码             │
              │     cell type = Colored background / Auto      │
              └───┬───────────────┬───────────────┬──────────┘
                  │               │               │
     ┌────────────┘               │               └──────────────┐
     │ 复用为数据源               │ 复用为数据源                  │ 复用为数据源
     ▼                            ▼                              ▼
┌──────────────┐        ┌──────────────────┐        ┌──────────────────────┐
│ stat panel   │        │ bar chart        │        │ bar chart            │
│ reducer=Last │        │ group by 颜色     │        │ 时间戳 / 3600000     │
│ 显示当前颜色 │        │ + count          │        │ → floor → * 3600000  │
│              │        │ + 降序排序        │        │ → group by 整点       │
└──────────────┘        └──────────────────┘        │ + count              │
                                                     └──────────────────────┘
   显示"现在"              回答"哪个颜色最热门"          回答"多久变一次"
```

**两个要点**：（1）**只有 table panel 真正发起 HTTP 请求**，其余三个 panel 都把 table 当作数据源——所以刷新一次 dashboard 只会打一次 ThingSpeak API。（2）**"按整点分桶"没有用日期函数，而是用"时间戳 ÷ 3600000 → floor → × 3600000"这种纯算术**，这在没有 SQL/时间函数可用时是很实用的技巧。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

> 💡 **译注**：**这篇文章最有教学价值的一点，其实是它无意中展示了 Grafana 一个非常独特的能力：把「外部 API 的响应」当作时序数据来用，而完全不需要数据库**。**传统上，「监控/可观测性」的心智模型是「数据先被采集、写入存储，然后查询」**——**所以你必须有 Prometheus、Loki、Tempo、或者某个 SQL 库**。**而 Infinity 数据源跳过了这一步**：**它在你打开 dashboard 的那一刻才去请求那个 REST API，把 JSON 当场转成 Grafana 的 data frame**。**这个模式的适用条件很值得记住**：**（1）数据量小且有限**（这里是最近 100 条，不是百万条）；**（2）源端已经提供了聚合好的/可直接使用的数据**（ThingSpeak 已经帮你维护了这 100 条历史）；**（3）你不需要"历史回溯"超过源端保留的范围**（ThingSpeak 只留 100 条，所以你不能问"三个月前某天的情况"）。**反过来说，一旦你想保留超过 100 条的长期历史，这个方案立刻失效**——**那时候你就必须真的建存储了**（把数据写进 Prometheus/Mimir，或者定时抓取落库）。**所以这篇文章更适合被理解成一个「低成本探索」的范式**：**在想清楚"我到底要看什么"之前，先不建管道，直接看 API**。**这个顺序很重要，因为很多人反过来做**——**先搭一整套采集管道，跑了两个月才发现"其实我只看当前值"**。

> 💡 **译注**：**「把一个 panel 的输出当作另一个 panel 的数据源」这个技巧，是本文最实用的工程手法，值得说清它省的是什么**。**注意作者重复强调了三次"我复用了原始 table 的数据源"**。**为什么这件事重要**？**因为如果你给每个 panel 都单独配 Infinity 数据源，会发生什么**：**stat panel 请求一次 API、颜色bar chart 请求一次、每小时bar chart 再请求一次**——**一个 dashboard 刷新会产生 4 次对外部 API 的调用**。**后果有三层**：**（1）慢**——**每个 panel 各自等一次网络往返**（虽然并行，但仍受最慢者制约）；**（2）贵/受限**——**很多公共 API 有速率限制**（ThingSpeak 免费额度尤其紧），**一个 dashboard 多刷几次就把额度吃掉了**；**（3）不一致**——**更隐蔽但更严重**：**不同 panel 的请求发生在不同毫秒，如果在两次请求之间恰好有新颜色写入，你会看到 stat panel 显示"红色"、而表格第一行是"蓝色"**。**这种"同一个 dashboard 内部数据不自洽"的问题极难排查，因为它不是每次都能复现**。**而"一个 panel 作为数据源"从根本上解决了这三层问题**：**只有一次请求、只有一份数据、所有派生 panel 都在同一份快照上算**。**这在概念上其实就是「在这个 dashboard 里建了一个临时的物化视图」**——**不过要注意它的一个限制**：**被复用为数据源的 panel 自己也会渲染，而且它的数据会受"panel 可见性"影响**（在 Grafana 里，如果源 panel 因为不在当前时间范围/变量过滤下而没数据，下游 panel 也就空了）。**实践中常见的做法是把源 panel 放在一个折叠行里、或者干脆做得小一点，主要把它当成"数据管道"而不是"展示"**。

> 💡 **译注**：**最后那个「按整点分桶」的算术技巧，看起来只是个小聪明，但它在"没有 SQL、没有日期函数"的环境里是通用解法，值得拆开讲**。**目标**：**把一堆精确到秒的时间戳，归到它们所属的"整点"上**。**在有 SQL 的环境里，一行就够**：`date_trunc('hour', created_at)`。**但在 Grafana 的 transformation 里，你得手工算，而作者的算法是三步**：**① `timestamp / 3600000`** —— **因为时间戳的单位是毫秒，除以"一小时的毫秒数"，就得到了"从 epoch 起算有多少个小时"（一个带小数的小数）**；**② `floor()`** —— **向下取整，把小数部分扔掉，于是"10:37"和"10:59"都变成同一个整数"第 XXX 小时"**；**③ `× 3600000`** —— **再乘回去，把这个整数变回毫秒时间戳，此时它对应的就是"那个小时的 00 分 00 秒"**。**这三步的本质是「按粒度量化」：除以粒度 → 取整 → 乘回粒度**。**这个模式极其通用**：**想按天分桶就把 3600000 换成 86400000；想按 5 分钟分桶就换成 300000；想按 15 秒分桶就换成 15000**。**而它的精妙之处在于**：**取整之后的那个数（"第 XXX 小时"）天然就是一个可 group by 的 key**——**所以你不需要先"变成时间"再 group**，可以直接拿这个整数分组、统计完再转回时间**。**顺带提一个容易踩的坑**：**`floor` 和 `round` 在这里不能混用**——**分桶必须用 floor（向下），因为你要的是"这个时间点归属于哪个桶的下界"**；**用 round 会把 10:40 归到 11:00，出现"未来时间"的桶**。**作者的算式里还隐含一个前提：用 `epoch 起算的 UTC 小时数` 分桶，意味着桶的边界是 UTC 整点，不是本地时区整点**——**这在看"6 月 30 日上午 9 点"这类结论时要注意**（如果你的读者在 +8 时区，那个"9 点"可能是 UTC 9 点）。

---

## 总结

**关键结论**

- 它在中心显示当前颜色，外圈显示之前 12 个颜色
- CheerLights 的 JSON feed 正好是理想的数据源，因为它包含最近 100 个颜色的信息
- 为简洁起见我略去了一些数据项，请想象 feeds 这个 key 里有一个包含 100 个对象的数组，每个对象记录一次颜色变更

**行文脉络**

- CheerLights 简介
- 为 dashboard 收集数据
- 把 CheerLights 数据读进 Grafana Cloud
- 展示当前颜色
- 用条形图加上基础分析
- 把所有数据拼到一起
- 暂时收尾

*（本段由正文结构与核心要点自动整理。）*
