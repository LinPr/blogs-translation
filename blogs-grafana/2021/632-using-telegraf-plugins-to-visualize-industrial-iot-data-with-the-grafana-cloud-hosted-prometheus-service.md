# 用 Telegraf 插件把工业 IoT 数据送进 Grafana Cloud Hosted Prometheus 并可视化

> 原文标题：Using Telegraf plugins to visualize industrial IoT data with the Grafana Cloud Hosted Prometheus service
> 原文链接：https://grafana.com/blog/using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service/
> 发布日期：2021-04-06

---

## 核心要点

- 用两个 Telegraf 插件就能打通一条工业数据链路：`inputs.modbus` 按固定间隔抓 PLC 寄存器，`outputs.http` 按 Prometheus remote write 协议推到 Grafana Cloud。
- 推送端的配置最小集只有四件事：`url`、Basic Auth 的 `username`/`password`、`data_format = "prometheusremotewrite"`，以及三个 HTTP 头（`Content-Type: application/x-protobuf`、`Content-Encoding: snappy`、`X-Prometheus-Remote-Write-Version: 0.1.0`）。
- 文中演示用的数据源不是真 PLC，而是基于 CODESYS Control SoftPLC、用 IEC 61131-3 写的 Refrigerator 控制器模拟器，通过浏览器界面交互。
- 整条链路上你没有需要自建的 Prometheus/Loki/Tempo 实例，存储与查询都在 Grafana Cloud 侧完成，面板直接用 Prometheus 数据源。
- Grafana Cloud 当时的免费额度是 10K series 的 Prometheus 或 Graphite 指标 + 50GB 日志，够做原型验证。

## 导读

这篇文章回答的是「一个只会讲 Modbus 的工业设备，怎么在不开服务器、不装 Prometheus 的前提下把数据变成 Grafana 面板」。结论很直接：Telegraf 站在协议转换的位置上，左边用 Modbus 插件把寄存器读成指标，右边用 HTTP 插件按 remote write 协议推给 Grafana Cloud 的 Hosted Prometheus，剩下的存储和查询都由云侧承担。读完你能拿到一份可直接照抄的最小 Telegraf 输出配置，弄清那三个 HTTP 头为什么一个都不能少，也能判断这条路子适不适合你手里的 PLC 场景。

---

对复杂软件系统做数据可视化，最大的难点之一往往不是画图，而是快速拿到底层数据、并把它接到某种云端方案上。传统做法需要不少中间件，还要提前搭好一堆额外工具。但随着 [Grafana Cloud](https://grafana.com/products/cloud?pg=using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service&plcmt=in-text) 这类托管服务的出现，以及 [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/) 这类开源工具基础设施的普及，把数据从高度专业化的复杂系统里抽出来、送进 Prometheus 与 Grafana 这种久经考验的开源指标与可视化工具，已经容易得多。额外的好处是长期存储成本低、方案也灵活。

本文聚焦工业 IoT 领域里的一个具体场景：一套基于 Modbus 的 PLC 系统，用 Telegraf 插件加 Grafana Cloud 把它接起来。

## 开始之前

**[Modbus](https://en.wikipedia.org/wiki/Modbus)** 是 Modicon（现属 Schneider Electric）在 1970 年代末为其 PLC 发布的数据通信协议，如今已是事实标准之一，也是连接工业电子设备最常见的手段。

**[Grafana Cloud](https://grafana.com/products/cloud/?pg=using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service&plcmt=in-text)** 是一个可组合的可观测性平台，把指标、日志、链路与 Grafana 集成在一起。它让用户直接用上最好的开源可观测性软件——包括 [Prometheus](https://grafana.com/oss/prometheus/?pg=using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service&plcmt=in-text)、[Grafana Loki](https://grafana.com/oss/loki/?pg=using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service&plcmt=in-text)、[Grafana Tempo](https://grafana.com/oss/tempo/?pg=using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service&plcmt=in-text)——却不必承担安装、维护和扩容的负担。

为了演示时能有比较真实的数据流，我们做了一个简单的实时 PLC 模拟器，基于 [Codesys Control SoftPLC 系统](https://www.codesys.com/products/codesys-runtime/control.html)。

我们在官方 demo 的 Refrigerator Controller 工程基础上，让它支持一个简单的 Modbus Client Device，并把相关的程序输入输出都映射到协议所支持的对应内存结构上。下面简单看一下它长什么样。

模拟系统是用[工业标准 IEC 61131-3](https://en.wikipedia.org/wiki/IEC_61131-3) 的编程语言与数据类型写的。

模拟出来的 Refrigerator 通过浏览器界面暴露出来，用户可以像下面这样直接操作它。

为了监测 Refrigerator 控制器上的关键参数（即温度与各类状态指示），我们用 Grafana Cloud 的 Hosted Prometheus 服务把数据流推到云端，再在同样托管在云端的 Grafana 里做可视化——两者都属于同一套可观测性栈。

我们用的是[开源的 Modbus Telegraf 输入插件](https://github.com/influxdata/telegraf/blob/release-1.17/plugins/inputs/modbus/README.md)，按设定的间隔从模拟器里抓取所需数据，插件自带的默认设置就够用。要把数据送进 Hosted Prometheus，我们用的是 [HTTP Telegraf 输出插件](https://github.com/influxdata/telegraf/blob/release-1.17/plugins/inputs/modbus/README.md)。输出侧的最小配置如下：

```
# A plugin that can transmit metrics over HTTP
[[outputs.http]]
  ## URL is the address to send metrics to
  url =

  ## HTTP Basic Auth credentials
  username =
  password =

  ## Data format to output.
  data_format = "prometheusremotewrite"

  ## Additional HTTP headers
  [outputs.http.headers]
     Content-Type = "application/x-protobuf"
     Content-Encoding = "snappy"
     X-Prometheus-Remote-Write-Version = "0.1.0"
```

> 💡 **译注**：Prometheus 的默认模型是「拉」，由服务端定时来抓；这里反过来了，是 Telegraf 主动推。原因是工业现场的设备往往在专网里、地址不固定、也不允许 Prometheus 反向穿透进去，推模型能绕开这个方向性问题。三个 HTTP 头不是可选项：`prometheusremotewrite` 的请求体是 snappy 压缩的 protobuf，缺了 `Content-Type` 和 `Content-Encoding` 接收端会直接判格式错误；`X-Prometheus-Remote-Write-Version` 则是协议版本协商，写错版本号同样会被拒。换句话说，这份配置看着只有四行关键值，但每一行都对应接收端的一道校验。

*注：你可以在自己的* *[Grafana.com](https://grafana.com/?pg=using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service&plcmt=in-text)* *账号门户里拿到 Grafana Cloud Hosted Prometheus 实例所需的配置参数。*

下图是这条链路的全貌——整段工作里唯一需要你自己维护的，只有中间那个 Telegraf 进程：

![Modbus 寄存器经 Telegraf 转成 remote write 请求推进 Grafana Cloud，Hosted Prometheus 存储、Grafana 出面板。](/images/posts/grafana/632-using-telegraf-plugins-to-visualize-industrial-iot-data-with-the-grafana-cloud-hosted-prometheus-service/01-data-path.svg)

接下来就是照常用托管的 Grafana 实例做可视化。所有导出的指标都能通过 Prometheus 数据源在 Grafana 里查到。下面是我们做的一个简单 dashboard。Tada! 🎉

## 结论

这个简单演示说明：用 Telegraf 插件把指标送进 Grafana Cloud 有多省事——你完全不必为 Prometheus、Loki、Tempo 自己搭实例。这些工具本来就是 Grafana Cloud 提供给你的完整可观测性栈的一部分，价格也相当可负担。我们还推出了一个很实用的免费额度：Prometheus 或 Graphite 指标 10K series，外加 50GB 日志——拿来在现有应用上做实验正合适。你可以[在这里创建免费账号](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。

---

## 总结

- **Telegraf 是这条链路的适配层，不是必须品**：它的价值在于把 Modbus 这类工业协议翻译成 Prometheus 能吃的格式；如果你的设备本身就能吐 `/metrics`，跳过 Telegraf 直接让 Prometheus 抓也可以。
- **remote write 的三个头是硬约束**：`Content-Type`、`Content-Encoding`、`X-Prometheus-Remote-Write-Version` 任何一个不对，接收端都会拒收，排障时先查这里再查认证。
- **推送模型解决的是网络方向问题**：现场设备在内网、地址会变、不方便被反查时，由边缘侧主动推比让 Prometheus 去抓现实得多。
- **这套方案的边界在采集端**：模拟器是可以随便改的，真实 PLC 的寄存器地址、数据类型（16 位 vs 32 位、有无符号、字节序）要靠手工映射，这部分工作量 Telegraf 帮不了你。
- 一句话：把工业协议交给 Telegraf、把存储和查询交给 Grafana Cloud，是 2021 年做 IoT 可视化最短的一条路。
