# Grafana 8.0 新特性：把实时事件和数据流式推送到 dashboard

> 原文标题：New in Grafana 8.0: Streaming real-time events and data to dashboards
> 原文链接：https://grafana.com/blog/new-in-grafana-8-0-streaming-real-time-events-and-data-to-dashboards/
> 发布日期：2021-06-29

---

## 核心要点

- Grafana 8.0 的头号 IoT 特性是 **Grafana Live**：一个把实时事件与数据广播到 dashboard 的核心平台，从 Grafana 7 的「拉」变成 Grafana 8 的「推」。
- Grafana 7 虽然也支持 streaming，但必须自己写插件和前端数据源才能用；8.0 做到开箱即用，一次事件可同时推给所有正在看的客户端。
- 往 Grafana 里推数据有两条路：用数据源插件（例如新的 MQTT 插件），或者通过暴露的原始 HTTP / WebSocket 端点直接 POST 给服务器。
- HTTP/WebSocket 端点让 Grafana Live 可以被当成一台 InfluxDB 服务器，从而直接接上 Telegraf——演讲中演示了 accelerometer ⇒ MQTT ⇒ Telegraf ⇒ dashboard 的完整链路。
- 8.0 还顺带支持了 Boolean 值；演讲末尾预告了 8.1+ 会把流式能力延伸到 Grafana Cloud。

## 导读

这篇讲的是 Grafana 8.0 里一个容易被忽略但影响深远的改动：dashboard 不再只能定时刷新、向服务器轮询，而是可以接收服务器主动推过来的事件。演讲者 Ryan McKinley 用三个演示说明了这件事意味着什么——连图上换个颜色都能实时同步给所有正在看的人，加速度计的数据可以经 MQTT 一路推到面板上。读完你会清楚 Grafana Live 的两条接入路径（插件 vs HTTP/WebSocket）、为什么「能被当成 InfluxDB」是个关键设计，以及这套机制在 2021 年时还存在哪些边界。

---

Grafana 原本是为大型 IT 基础设施项目而生的，但越来越多用户把它用在工业/IoT 项目上，比如监控物理设备。这完全说得通。Grafana Labs 应用副总裁 Ryan McKinley 的说法是：「由软件工程师构建、用来了解自己软件运行状况的工具，往往比工业界的替代品更好用。」

[Grafana 8.0](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=blog&plcmt=in-text) 的部分更新正是为工业/IoT 用户设计的。在 GrafanaCONline 的演讲[《IoT in Grafana: Real-time streaming, new visualizations, and more, oh my!》](https://grafana.com/go/grafanaconline/2021/grafana-iot/?pg=blog&plcmt=in-text)中，McKinley 重点介绍了几项特性，包括新的可视化类型和基础平台改进，他说这些「让 Grafana 对于非 IT 运维场景更有吸引力」。

Grafana 8.0 在 IoT 方面最受关注的功能是 **Grafana Live**，这是一个用于把实时事件和数据广播到 dashboard 的核心平台。流式传输在 Grafana 7 中已经是主要功能之一，但除非你自己写插件和前端数据源，否则很难用起来。现在，开箱即可把数据流出去。「我们真的可以拿到后端基础设施里的一个事件，然后一次性广播给所有在听的人，」McKinley 解释。「在 Grafana 7 里，一切都必须从服务器拉取；到了 Grafana 8，我们可以推送给所有客户端。」他称这是一次「基础性的变化」，未来会催生许多新类型的应用。

下图对比了这两代的工作方式：

![Grafana 7 依赖客户端轮询、streaming 需自写插件；Grafana 8.0 由 Grafana Live 承担广播，一次事件推给所有在线客户端。](/images/posts/grafana/689-new-in-grafana-8-0-streaming-real-time-events-and-data-to-dashboards/01-pull-vs-push.svg)

McKinley 概述了 Grafana Live 如何支撑 dashboard 事件：他演示了这样一个例子——你把图里某个颜色改掉，这个改动会被广播给所有正在看这张图的人。他还展示了在插件面板里拖动 Trello 看板上的卡片，其他人也能实时看到。

接着他解释了如何把传感器数据流进来。

在 Grafana 8.0 中，把数据从传感器推进 Grafana 有两种新方式：使用 Grafana 数据源插件，或者通过 HTTP 直接把更新 POST 给服务器。McKinley 介绍了新的 [MQTT](https://github.com/grafana/mqtt-datasource) 插件——MQTT 是 IoT 系统里广泛用于广播事件的协议——随后软件工程师 Atif Ali 现场演示了实时流式传输：数据从加速度计 ⇒ MQTT ⇒ 一块 Grafana dashboard。

McKinley 说，如果你正好有能读自己数据的插件，这套系统很棒。但大多数情况下并非如此。

> 💡 **译注**：MQTT 插件这条路能走通的前提，是「已有一个会讲 MQTT 的数据源插件」。而 IoT 现场的协议极其碎片化——Modbus、OPC UA、私有二进制、厂商云 API——为每一种都写插件显然不现实。这正是 Grafana 同时暴露原始 HTTP 和 WebSocket 端点的原因：把「协议适配」这件事推给 Grafana 之外（你自己的服务、Telegraf、边缘网关），Grafana 只负责接收并广播，于是接入新协议不再需要改 Grafana 本身。

「为了让发布数据尽可能简单，我们还暴露了原始 HTTP 和 WebSocket 端点，」他解释。「这让你的应用可以直接把数据推到 dashboard 上。」这样一来，Grafana Live 本质上可以被当成一台 InfluxDB 服务器，从而直接挂到 Telegraf 上。Ali 再次上台演示，这次链路是加速度计 ⇒ MQTT ⇒ Telegraf ⇒ Grafana dashboard。

McKinley 最后预告了 Grafana 8.1+ 将带来的东西，其中包括把流式能力延伸到 Grafana Cloud 的选项。*想进一步了解 Grafana Live 以及 Grafana 8.0 里更多对 IoT 友好的特性（包括它现在支持 Boolean 值），请[在这里](https://grafana.com/go/grafanaconline/2021/grafana-iot/?pg=blog&plcmt=in-text)观看完整演讲。*

---

## 总结

- **「推」改变的是应用类型，不只是刷新频率**：轮询只能表达「当前值是多少」，推送才能表达「刚刚发生了什么」，后者才撑得起事件面板、协作式 dashboard 这类用法。
- **两条接入路径面向不同人群**：有现成插件就用插件，没有就走 HTTP/WebSocket——后者是给「协议太杂、不可能都写插件」的现实留的出口。
- **「能被当成 InfluxDB」是这套设计的胜负手**：Telegraf 生态里已有的几百个 input 插件因此可以零成本接入，不必为每个数据源重写一遍采集逻辑。
- **注意当时的能力边界**：8.0 的 Live 主要面向自建 Grafana，推到 Grafana Cloud 还是 8.1+ 的预告；另外 Live 通道适合高频小事件，不适合拿它替代长期存储与历史回查。
- 一句话：Grafana Live 把 dashboard 从「定时拍一张快照」变成了「订阅一条事件流」。
