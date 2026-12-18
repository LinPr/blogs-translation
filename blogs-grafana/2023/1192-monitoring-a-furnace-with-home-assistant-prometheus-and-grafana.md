# 用 Home Assistant、Prometheus 与 Grafana 监控壁挂炉

> 原文标题：Monitoring a furnace with Home Assistant, Prometheus, and Grafana
> 原文链接：https://grafana.com/blog/monitoring-a-furnace-with-home-assistant-prometheus-and-grafana/
> 发布日期：2023-05-20

---


## 核心要点

- 1 分钟分辨率决定了统计精度，而点数上限决定了你最多能回看多久
- 由于查询分辨率是 1 分钟，我就可以在所需时间范围内对所有值求和，从而得出壁挂炉运行了多少分钟
- （想看更多项目创意，请报名 GrafanaCON 2023 的场次「用树莓派与 Grafana Cloud 入门家庭自动化」
- 把查询分辨率保持在 1m 很重要，因为我需要保持这一粒度的测量
- 值为 1 表示该时刻温度在上升，为 0 表示没有上升

## 导读

大约三个月前，我开始使用 Home Assistant（HA）这款开源家庭自动化软件。我住在加拿大，想要一种方法来监控自家天然气壁挂炉在寒冷冬季的使用情况。我一直在让家里的电力与能源消耗变得更具可观测性，因为能源价格高、我这个人比较省，而且我乐在其中。（全文分 4 个小节展开。）

---

当发现市面上没有任何现成的简单方案可以监控壁挂炉使用时，我意识到这是一个用 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做项目的好机会。

（想看更多项目创意，请报名 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt) 的场次[「用树莓派与 Grafana Cloud 入门家庭自动化」](https://grafana.com/about/events/grafanacon/2023/session/raspberry-pi-grafana-cloud-to-visualize-monitor-home-smart-devices/?pg=blog&plcmt=body-txt)。）

我的目标是能轻松可视化壁挂炉在一段时间内运行了多久。下面我带你看我是怎么做的。

> 💡 **译注**：这个项目的核心技巧是**用间接信号推断设备状态**：壁挂炉本身没有任何智能接口，但它在运行时必然往风道里吹热风，所以只要在出风口贴一个温度传感器，把「温度持续上升」的时间段累加起来，就得到了「壁挂炉运行时长」。这在可观测性里是很典型的思路——当被观测对象不吐数据时，去找它行为的可测量副作用。

## 我的环境

这是我项目里用到的全部东西：

- 运行在 Virtualbox 里的 Home Assistant OS
- 跑在 Docker 容器里的 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)
- 跑在 Docker 容器里的 [Grafana OSS](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt?pg=blog&plcmt=body-txt)
- Aqara Zigbee 温度传感器
- 连接在家用服务器上的 SONOFF Zigbee dongle

我不打算从头讲这些组件怎么装，因为现成文档已经足够多，覆盖了每个组件的用法。但请记住，本文后续内容假设你的 HA 已在运行、Prometheus 正在抓取它、Grafana 已连上 Prometheus 数据源。

## 开始动手

我的壁挂炉没有任何“智能”能力，我也不想直接改造它，所以我的方案是在家里的一个供暖风道里放一个温度传感器。思路是：如果我能数出风道内温度上升了多少分钟（或者说它感应到高温的时间有多长），那就是壁挂炉运行的分钟数。

我买的 Aqara 传感器自带背胶支架，贴在风道内侧还挺牢。你需要在 HA 中安装 [Zigbee 集成](https://www.home-assistant.io/integrations/zha/)。连传感器非常简单，我只需要让 Zigbee 集成搜索设备，然后按住传感器上的复位按钮五秒。

## 创建我的 Grafana 仪表盘

一切都连好之后，就该构建我的[仪表盘](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)了。我唯一需要采集的指标就是温度。

第一步是创建一个展示原始温度数据的面板。除非你把 Prometheus 的抓取间隔设得非常大，否则接入温度传感器后这些数据几乎立刻就会出现。一开始，我用记事本记录下听到壁挂炉启停的时间，发现它与温度开始上升、随后迅速下降的时刻几乎完全吻合。

看到这张图时，让我惊讶的一点是壁挂炉吹出的空气有多热。显然，壁挂炉会把空气加热到大约目标温度的两倍。

面板建好、能可视化每条时序之后，我想求出时序处于上升状态的总分钟数。如果对它求导，就能得到变化率。幸运的是，Prometheus 已经有 `deriv()` 函数可用。由于这里我只关心上升的变化，所以只有正值才有意义。

我可以用下面这条 Prometheus 查询来看出温度处于上升状态的时间：

```promql
deriv(hass_sensor_temperature_celsius{friendly_name="vent_temp Temperature"}[1m]) > bool 0
```

把查询分辨率保持在 1m 很重要，因为我需要保持这一粒度的测量。

运行查询后，它生成了一条看起来是二值的时间序列。值为 1 表示该时刻温度在上升，为 0 表示没有上升。由于查询分辨率是 1 分钟，我就可以在所需时间范围内对所有值求和，从而得出壁挂炉运行了多少分钟。

我需要做些转换，才能求出上面这条时序中所有值为 1 的点的总和。为了以表格形式访问我的所有指标标签，我打开面板查询、展开选项区，并在 **Format** 下拉框中选择 **Table**。

从表格形式看数据，每分钟都有一列 **Value**（下图最右侧）。同样，值为 1 表示这一分钟温度在上升，值为 0 表示没有上升。

为了得到壁挂炉运行的分钟数，我需要把 **Value** 列中所有值求和、把结果列重命名为 **minutes_running**，并把表格里其他所有列从结果中排除，因为我只关心壁挂炉运行了多久。

我的做法是打开 **Transform** 窗口，先添加一个 **Reduce** 转换，再添加一个 **Organize fields** 转换。

最后一步是建立一个 stat 面板来展示这些数据——也就是在当前仪表盘时间范围内壁挂炉总共运行的分钟数。

这是我家里能源仪表盘供暖部分的最终视图。

由于查询分辨率为 1 分钟，当我回溯到大约一周以前时，就触到了 Prometheus 单条序列的点数上限（11,000），因此我最终又加了一个叫 Historical Furnace Usage 的面板。

如果你能用[记录查询（recorded queries）](https://grafana.com/docs/grafana/latest/administration/recorded-queries/?pg=monitoring-a-furnace-with-home-assistant-prometheus-and-grafana&plcmt=in-text)特性，这会是它的绝佳用例。我因为在家用服务器上跑的是 Grafana OSS，用不了它，只好另外拼了一个自己版本的「记录查询」。

下图示意从传感器到最终数字的完整链路：

```
   出风口                      Prometheus                  Grafana
   ┌──────────────┐   scrape   ┌────────────────────┐  query  ┌─────────────────────┐
   │ Aqara 温度   │───────────▶│ hass_sensor_       │────────▶│ ① 原始温度曲线面板  │
   │ 传感器       │   /metrics │ temperature_celsius│         └─────────────────────┘
   └──────────────┘            └────────────────────┘
                                          │
                                          │ deriv(...[1m]) > bool 0
                                          ▼
                                ┌────────────────────┐
                                │ 二值时序：1=升温    │
                                │           0=未升温  │
                                └─────────┬──────────┘
                                          │ Format=Table
                                          ▼
                                ┌────────────────────┐
                                │ Transform:          │
                                │  · Reduce（求和）   │
                                │  · Organize fields  │
                                └─────────┬──────────┘
                                          ▼
                                ┌────────────────────┐
                                │ stat 面板：         │
                                │ minutes_running     │
                                └────────────────────┘
```

1 分钟分辨率决定了统计精度，而点数上限决定了你最多能回看多久。

## 收获

总的来说，这是个有趣的项目，也是我家可观测性建设的一次不错补充。冬天我经常用它来看调整恒温器温度会如何影响壁挂炉的运行时长。

我能看出把温度调低一度、两度或三度能省多少，于是我尝试把恒温器更长久地调低一点，但我太太否决了。最终我们并没有因此少用壁挂炉，但我有了数据来支撑「调低温度」的主张，这让我觉得也算一种胜利。

至于我家可观测性的下一步，随着天气开始变暖，我需要开始追踪空调运行时间（做法应该一样），并用 Emporia Vue 把用电监控搭起来。

*想和社区分享你的 Grafana 故事与仪表盘？给我们写封信：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- 1 分钟分辨率决定了统计精度，而点数上限决定了你最多能回看多久
- 由于查询分辨率是 1 分钟，我就可以在所需时间范围内对所有值求和，从而得出壁挂炉运行了多少分钟
- （想看更多项目创意，请报名 GrafanaCON 2023 的场次「用树莓派与 Grafana Cloud 入门家庭自动化」

**行文脉络**

- 我的环境
- 开始动手
- 创建我的 Grafana 仪表盘
- 收获

*（本段由正文结构与核心要点自动整理。）*
