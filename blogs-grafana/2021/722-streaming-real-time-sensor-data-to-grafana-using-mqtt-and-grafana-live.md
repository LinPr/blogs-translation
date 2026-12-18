# 用 MQTT 和 Grafana Live 把实时传感器数据推流到 Grafana

> 原文标题：Streaming real-time sensor data to Grafana using MQTT and Grafana Live
> 原文链接：https://grafana.com/blog/streaming-real-time-sensor-data-to-grafana-using-mqtt-and-grafana-live/
> 发布日期：2021-08-13

---

## 核心要点

- Grafana 8.0 随 [Grafana Live](https://grafana.com/docs/grafana/latest/live/) 一起提供了 streaming API，后端数据源插件可以直接往这个通道里推数据，不再需要为每类实时数据自建前端。
- 完整演示链路是：Bosch BMI160 IMU（6DOF）经 I²C 接树莓派，Python 脚本把加速度计与陀螺仪数据发布到本机 Mosquitto broker，再由 Grafana 的 MQTT Datasource 插件订阅后注入 Grafana Live。
- 插件内部同时承担两件事：用内建的 MQTT client 订阅 topic，再调用 Grafana Live 的 streaming API 把消息发布到事件流。
- dashboard 侧用 time series 面板分别展示三轴数值，用 timeline 面板检测三个轴上的「是否发生运动」。
- 这里的「实时」是软实时：受网络延迟、GC 周期、协议限制影响，消息投递延迟可能达到数百毫秒。

## 导读

这篇是 Grafana 8.0 流式能力的一次落地示范：把一块物理 IMU 传感器的姿态数据，经过 MQTT 和 Grafana 数据源插件，实时画到 dashboard 上。答案是「这件事已经从需要大量定制开发变成装个插件配一下连接」——前提是你接受它的软实时语义。读完之后你会拿到三样东西：MQTT 插件在这条链路里的确切职责、time series 与 timeline 两种面板分别解决什么问题，以及什么场景下这套方案值得用、什么场景下不该用。

---

在机器人（robotics）和自动化（automation）领域，一个反复出现的需求是：采集并可视化来自传感器、执行器这类硬件组件的实时数据。这些数据能反映系统整体的运行状态，也有助于诊断随着时间推移可能出现的潜在问题。

以往，要把这类数据实时流到主流分析与可视化工具（包括 Grafana）的 dashboard 上，往往需要相当多的定制开发工作和复杂的工具链。但自 [Grafana 8.0 发布](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/) 起，借助 [Grafana Live](https://grafana.com/docs/grafana/latest/live/) 特性引入的新 streaming API，实时数据的流式传输与可视化变得容易得多。

*（说明：我们所说的「实时」是指「软实时」（soft real-time）。因为存在网络延迟、垃圾回收周期、协议限制等因素，消息投递的延迟可能达到几百毫秒。）*

本文要看的正是 Grafana 全新流式能力在传感器系统中的一个应用：传感器通过 MQTT 消息协议通信，而 Grafana 侧则在后台数据源插件里利用 Grafana Live 的 [streaming API](https://github.com/grafana/grafana-plugin-sdk-go/blob/c0722b0e1babfd61eb18828b9364dfb7d05d0e12/backend/stream.go#L15)。

## 环境搭建

[MQTT](https://en.wikipedia.org/wiki/MQTT) 是一种轻量级的发布-订阅（publish-subscribe）网络协议，通常用于设备之间基于 TCP/IP 的消息传递。它最初由 IBM 开发，如今 [MQTT](https://mqtt.org/) 协议已在带宽受限、对数据传输紧凑性有严格要求的机器间通信场景中被广泛使用。

[Grafana Live](https://grafana.com/docs/grafana/latest/live/) 是内建于 Grafana 的实时消息引擎，随 [v8.0 版本](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/) 一起引入。它基于发布-订阅框架，通过 [WebSocket](https://en.wikipedia.org/wiki/WebSocket) 协议通信，允许任意类型的事件数据在其发生的瞬间推送到前端客户端。

为了演示一个贴近真实的场景，我们使用了一块简单的、基于 [IMU](https://en.wikipedia.org/wiki/Inertial_measurement_unit) 的[姿态传感](https://en.wikipedia.org/wiki/Attitude_control#Sensors)板，把它接到 [Raspberry Pi](https://www.raspberrypi.org/) 上，通过 MQTT 同时推送加速度计和陀螺仪的数据。

这块传感板基于一款非常普及、通用且可以现成买到的 IMU——来自 Bosch Sensortec 的 [BMI160](https://www.bosch-sensortec.com/products/motion-sensors/imus/bmi160/)。它是一颗紧凑、低功耗、低噪声的 [6DOF](https://en.wikipedia.org/wiki/Six_degrees_of_freedom) IMU，常见于智能手机和可穿戴设备。传感板通过 [I²C](https://en.wikipedia.org/wiki/I%C2%B2C) 接口连到 Raspberry Pi，我们用一个 Python 脚本读取传感器数据并周期性地发布到 [Mosquitto MQTT broker](https://mosquitto.org/)——两者都运行在 Pi 本机上。

为了把流式传感器数据取到另一台机器上的 Grafana 实例中，我们在那台机器上安装并使用了 Grafana 的 [MQTT Datasource](https://github.com/grafana/mqtt-datasource) 插件。（MQTT Datasource 插件的安装步骤详见 GitHub 仓库中的 [README](https://github.com/grafana/mqtt-datasource/blob/main/README.md)。）该插件使用内建的 MQTT client 订阅 MQTT topic，并调用 Grafana Live 的 streaming API 把消息发布到 Grafana Live 引擎的事件流中。数据源被配置为连接运行在 Pi 本机上的 Mosquitto MQTT broker。

下图是这条链路的一个简化视图：

![IMU 经 I²C 接 Pi，Python 脚本把数据 publish 到 Mosquitto；Grafana 侧的 MQTT 插件订阅 topic，再经 Live streaming API 广播给浏览器里的 dashboard。](/images/posts/grafana/722-streaming-real-time-sensor-data-to-grafana-using-mqtt-and-grafana-live/01-mqtt-to-grafana.svg)

> 💡 **译注**：这个设计里有一个容易被忽略的分工——**「协议适配」被放在 Grafana 之外**。MQTT broker 负责设备与后端的解耦（设备只要会 publish，不需要知道谁在消费），而 Grafana 只做最后一段「订阅后广播」。好处是接入新协议不需要改 Grafana 本身；代价是 Grafana 无法对上游数据做任何形式的历史回查——Live 通道里流过的东西，不落库。

dashboard 方面，我们使用了 [time-series](https://grafana.com/docs/grafana/latest/panels/visualizations/time-series/) 面板（在 [v7.4 版本](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/#next-generation-graph-panel) 中预览过），把加速度计和陀螺仪各轴的数据分别可视化。同时，我们用新发布的 [timeline](https://grafana.com/docs/grafana/latest/panels/visualizations/state-timeline/) 面板来检测三个轴中任意一个轴上的运动。在异常和不平衡表现为围绕某个轴的过度运动或旋转的系统中，这类可视化非常有用。更进一步，对于配备了复杂[姿态控制](https://en.wikipedia.org/wiki/Attitude_control)机制、需要维持稳定性和功能性的动态系统来说，这类 dashboard 对于保持全局掌控可能至关重要。

## 演示

下面是最终效果的现场演示。注意 time series 曲线如何随传感板姿态变化和绕三个轴的旋转而响应，以及 state timeline 在独立检测任意轴运动方面有多好用。

## 结论

这个简单的应用说明了 Grafana 中新的 streaming API 有多强大，尤其是当它与各种不同的可视化类型配合时——它们都原生支持这一特性。借助 Grafana 灵活的插件化架构，这为各种通信协议和硬件平台的数据流式接入打开了大门。

如果你有兴趣为自己的应用实现流式能力，一定要看看我们关于开发自己的[流式后端数据源](https://grafana.com/tutorials/build-a-streaming-data-source-plugin/)插件的指南。

---

## 总结

- **核心是 streaming API 这个「插座」**：Grafana 8.0 之前，实时数据能否上 dashboard 取决于有没有人为你的协议写了前端；8.0 之后，后端插件只要能调 streaming API 就能推流，协议适配从 Grafana 内部被推到了外部。
- **MQTT 插件的职责只有两条**：订阅 topic、把消息转成事件流。它不做聚合、不做存储，所以别指望它承担 Telegraf 那种「采集 + 加工 + 落库」的角色。
- **面板要按「问题类型」选**：想要「数值随时间怎么变」用 time series，想要「某段时间这个轴到底动没动」用 state timeline——后者是离散状态视图，不是连续曲线。
- **软实时不等于实时**：文中明确限定延迟可能在数百毫秒量级。对需要毫秒级闭环控制（例如底层姿态控制回路）的场景，Grafana 这条链路只能做观测，不能当控制回路的一部分。
- **别拿 Live 当存储**：流过去的点如果没有同时写进时序数据库，刷新页面或断开重连之后就再也找不回来了。
- 一句话：这套方案把「给物理设备做可视化」的成本从「写插件」降到了「配一个数据源」。
