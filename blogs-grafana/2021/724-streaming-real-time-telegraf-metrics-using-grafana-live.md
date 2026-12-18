# 用 Grafana Live 流式传输 Telegraf 实时指标

> 原文标题：Streaming real-time Telegraf metrics using Grafana Live
> 原文链接：https://grafana.com/blog/streaming-real-time-telegraf-metrics-using-grafana-live/
> 发布日期：2021-08-17

---

## 核心要点

- Grafana 8.0 在 Grafana Live 下新增了 HTTP Push 端点（`/api/live/push/telegraf`），可以按 Influx 行协议接收 Telegraf 推来的指标，并作为 Grafana data frame 流到前端。
- 采集侧用 Telegraf 的 `[[inputs.mqtt_consumer]]` 以约 20ms 的节奏抓取 MQTT 消息并 metric 化，再用 `[[outputs.http]]` 把数据 POST 到上述端点。
- 这条链路的唯一变化点是「数据如何进入 Live 引擎」——IMU、MQTT broker 和 dashboard 都与 MQTT 插件方案完全一致。
- 价值在于协议收敛：AMQP、MODBUS、KNX、OPC UA、RabbitMQ、IPMI、Fibaro 等各种现场协议都能由 Telegraf 的 input 插件接住，最后统一走一个 HTTP Push 端点。
- 输出插件只需要一个 Bearer 令牌做认证，而这个 API key 要在 Grafana 里自行创建。

## 导读

紧接上一篇用 MQTT 插件把传感器数据推给 Grafana Live 的演示，这篇换了一种接入方式：让 Telegraf 承担「协议适配 + 指标化」的工作，Grafana 侧只暴露一个 HTTP Push 端点负责接收。文章给出的答案是：多协议现场设备不必为每种协议写一个 Grafana 插件，只要 Telegraf 认识它就行。读完之后你会拿到两段可直接套用的 Telegraf 配置、清楚这套方案与 MQTT 数据源方案的边界差异，以及为什么「Influx 行协议」这个格式选择是整件事的关键。

---

一个典型的 IoT 应用，只要现场有物理系统或物理过程，就可能布着成百上千个传感器，每秒产生海量数据，而且可能同时在用好几种不同的协议通信。

大多数时候，把这些传感器的数据以短期、高分辨率的形式流到一个像 [Grafana](https://grafana.com/grafana/) 这样的可视化工具里非常有用；但与此同时，实时抓取并聚合这些数据、并把它们存入像 [InfluxDB](https://en.wikipedia.org/wiki/InfluxDB) 这样的时序数据库，同样是必需的。

这类场景下，大多数应用会借助 [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/) agent，通过它丰富的 [input 插件](https://github.com/influxdata/telegraf/tree/master/plugins/inputs)生态来完成传感器数据的抓取与指标化。然而，在最近的 [v8.0 版本](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/)之前，一直没有简单的方式把这些 Telegraf 指标流到 Grafana——v8.0 在 [Grafana Live](https://grafana.com/docs/grafana/latest/live/) 特性下引入了 HTTP Push 端点。

在之前的一篇博客中，我们用一个[基于 IMU、通过 MQTT 协议通信的传感器系统](https://grafana.com/blog/2021/08/12/streaming-real-time-sensor-data-to-grafana-using-mqtt-and-grafana-live/)把实时传感器数据流到了 Grafana Live。这里，我们会沿用同一套环境，来演示 [HTTP Push 端点](https://grafana.com/docs/grafana/latest/live/#data-streaming-from-telegraf)有多好用——用它经 [Grafana Live](https://grafana.com/docs/grafana/latest/live/) 流式传输 Telegraf 指标。

## 配置细节

[Telegraf](https://www.influxdata.com/time-series-platform/telegraf/) 是一个开源的服务端 agent，采用插件驱动架构，用于向各种技术栈、传感器和系统采集、处理、聚合指标并写出。它有大量[插件](https://docs.influxdata.com/telegraf/v1.19/plugins/)，可以把多协议的传感器系统接到数据库、云服务、可视化工具等下游。

[Grafana Live](https://grafana.com/docs/grafana/latest/live/) 是内建于 Grafana、基于发布-订阅框架的实时消息引擎，随 [v8.0 版本](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/)引入。它包含一个新的 HTTP Push API 端点，可以接收来自 Telegraf 的 Influx 格式指标，并把这些指标作为 Grafana data frame 流到 UI。

IMU 传感板与用于发布的 MQTT broker 的搭建方式，在[这里演示的方案](https://grafana.com/blog/2021/08/12/streaming-real-time-sensor-data-to-grafana-using-mqtt-and-grafana-live/)中已有说明。唯一的区别在于 IMU 数据是如何被摄入 Grafana Live 引擎的。

下图对比了两种接入路径的差异所在：

![IMU 与 Mosquitto 部分与 MQTT 插件方案完全相同；差别只在 Grafana 入口——数据先经 Telegraf 的 mqtt_consumer 抓取并 metric 化，再由 http 输出插件推到 Grafana Live 的 HTTP Push 端点。](/images/posts/grafana/724-streaming-real-time-telegraf-metrics-using-grafana-live/01-telegraf-push.svg)

> 💡 **译注**：这里的关键不是「多了一个组件」，而是**变化点的位置**。MQTT 插件方案里，Grafana 直接讲 MQTT，插件就是数据源；Telegraf 方案里，Grafana 只讲 HTTP + Influx 行协议，协议适配全部下沉到 Telegraf。这解释了为什么文章强调 Telegraf 的 input 插件生态——接一种新协议不需要碰 Grafana，只加一段 Telegraf 配置。代价是链路多了一跳，也意味着 Telegraf 上能做预聚合、改名、打 tag 这类 Grafana 侧做不到的事。

我们用 [MQTT Consumer Telegraf input 插件](https://www.influxdata.com/integration/mqtt-monitoring/)连接运行在 Pi 本机的 broker。这样我们就能以约 20ms 的节奏，抓取并指标化 IMU 传感器在对应 topic 上发布的消息。下面是一份可用于此目的的示例配置：

```
[[inputs.mqtt_consumer]]
 ## Broker URLs for the MQTT server or cluster.  To connect to multiple
 ## clusters or standalone servers, use a seperate plugin instance.
 ##   example: servers = ["tcp://localhost:1883"]
 ##            servers = ["ssl://localhost:1883"]
 ##            servers = ["ws://localhost:1883"]
 servers = ["tcp://192.168.1.100:1883"]

 ## Topics that will be subscribed to.
 topics = [
   "imu/data",
 ]

 data_format = "json"
```

一旦数据进入了 Telegraf agent，通过 [HTTP Telegraf 输出插件](https://github.com/influxdata/telegraf/blob/release-1.9/plugins/outputs/http/README.md)经 Grafana Live HTTP Push API 端点把这些数据摄入 Grafana 就变得极其简单。下面是一份可用于此目的的示例配置：

```
[[outputs.http]]
 url = "http://localhost:3000/api/live/push/telegraf"
 data_format = "influx"
 [outputs.http.headers]
   Authorization = "Bearer "
```

*注意：你可以按[这里的说明](https://grafana.com/tutorials/stream-metrics-from-telegraf-to-grafana/)在 Grafana 中获得所需的 API key。*

我们创建了和之前一样的 dashboard，使用 [time series](https://grafana.com/docs/grafana/latest/panels/visualizations/time-series/) 和 [timeline](https://grafana.com/docs/grafana/latest/panels/visualizations/state-timeline/) 面板来可视化加速度计和陀螺仪的三轴数据。

关于如何为面板设置各个查询的细节，请参考我们关于[把指标从 Telegraf 流到 Grafana](https://grafana.com/tutorials/stream-metrics-from-telegraf-to-grafana/)的教程。

## 结论

这个简单的演示展示了用 Telegraf 从各种多协议传感器系统抓取数据、再用单个 HTTP Push API 端点把所有数据摄入 Grafana Live 引擎进行流式传输的通用性和灵活性。这适用于多种硬件系统的通信协议，例如 [AMQP](https://en.wikipedia.org/wiki/Advanced_Message_Queuing_Protocol)、[MODBUS](https://en.wikipedia.org/wiki/Modbus)、[Fibaro](https://www.fibaro.com/en/)、[IPMI](https://en.wikipedia.org/wiki/Intelligent_Platform_Management_Interface)、[RabbitMQ](https://en.wikipedia.org/wiki/RabbitMQ)、[KNX](https://en.wikipedia.org/wiki/KNX_(standard))、[OPC UA](https://en.wikipedia.org/wiki/OPC_Unified_Architecture) 等。如果你有兴趣为自己的应用把 Telegraf 指标流到 Grafana，请务必按照[这份指南](https://grafana.com/tutorials/stream-metrics-from-telegraf-to-grafana/)完成配置。

---

## 总结

- **一个端点收敛所有协议**：不管现场是 Modbus、OPC UA 还是 KNX，最后都变成同一个 `POST /api/live/push/telegraf`，Grafana 侧只需维护一条入口。
- **格式选择决定了生态边界**：因为是 Influx 行协议（`data_format = "influx"`），Telegraf 的 `outputs.http` 可以零改造直接对接，等于复用了整个 Telegraf 生态。
- **20ms 抓取频率是配置值，不是保证**：Telegraf 的采集间隔决定了数据粒度，但它建立在 MQTT 消息本身不丢、且网络往返稳定的前提上，实际端到端延迟仍受 Grafana Live 与浏览器渲染影响。
- **容易踩的坑**：`Authorization = "Bearer "` 后面要填真实 API key，而 key 必须在 Grafana 内创建；另外 `servers` 里的地址是 PI 的局域网 IP，换网络环境后需要同步改。
- **适用边界**：这套方案适合「短期高分辨率观测 + 同时落库」的双写场景——Telegraf 可以同时配置多个 output，一份数据既推给 Grafana Live 也写进 InfluxDB，而只靠 Grafana Live 则没有历史数据。
- 一句话：Telegraf 负责认识世界，Grafana Live 负责让世界实时可见。
