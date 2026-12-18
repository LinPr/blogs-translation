# 用 Grafana、Arduino、Prometheus 和 Loki 轻松做 DIY IoT 项目的资源汇总

> 原文标题：Resources for easy DIY IoT projects with Grafana, Arduino, Prometheus, and Loki
> 原文链接：https://grafana.com/blog/resources-for-easy-diy-iot-projects-with-grafana-arduino-prometheus-and-loki/
> 发布日期：2021-06-16

---

## 核心要点

- 配套仓库 `grafana/diy-iot` 把「装 Arduino 环境 + 配 Grafana Cloud + 用 Prometheus 发指标、用 Loki 发日志」的步骤全部写成文档，照做即可复现演讲里的项目。
- 演讲结束后放出了四个 Arduino 库：`prometheus-arduino`、`loki-arduino`、`arduino-prom-loki-transport`、`arduino-snappy-proto`，都已提交进 Arduino IDE 的 Library Manager，装库不用手动拷文件。
- 三个示例项目分别是宠物活动追踪（Sully tracker）、酸面团发酵监控（sourdough monitoring）和时间消磨装置（time fidget），覆盖 metric 与 log 两类信号。
- 所有演示都跑在 Grafana Cloud 上，免费额度为 10K Prometheus 或 Graphite series、50GB 日志、50GB trace，且永久免费。
- 这套方案的定位是「能拼乐高、会复制粘贴代码就能上手」，硬件成本和时间成本都刻意压到最低。

## 导读

这是一篇 GrafanaCONline 2021 演讲后的资源帖，回答的是「看完演示想做，从哪儿下手」。它本身没有技术论证，价值全在给出的入口：一个包含完整搭建步骤的 GitHub 仓库、四个已发布到 Arduino Library Manager 的官方库，以及三个可以直接抄的成品项目。读完你会知道该 clone 哪个仓库、该装哪几个库、以及为什么作者特意强调「多订点零件，做好弄坏几个的准备」——这句话背后是 DIY IoT 最真实的时间成本。

---

今天我和 Ed Welch 一起讲了 GrafanaCONline 的这场分享：[「用 Grafana 轻松做 DIY IoT 项目」](https://grafana.com/go/grafanaconline/2021/diy-iot/?pg=resources-for-easy-diy-iot-projects-with-grafana-arduino-prometheus-and-loki&plcmt=in-text)。希望我们成功说服了你：入门 IoT 可以既简单又好玩！

如果你错过了直播（或者想再看一遍），大会结束后录像会[在这里提供点播](https://grafana.com/go/grafanaconline/2021/diy-iot/?pg=resources-for-easy-diy-iot-projects-with-grafana-arduino-prometheus-and-loki&plcmt=in-text)。

如果你想动手试试我们分享的任意一个项目，[去看看这个 GitHub 仓库](https://github.com/grafana/diy-iot)，里面有如何搭建 Arduino 和 Grafana Cloud、以及如何用 Prometheus 和 Loki 发送指标与日志的完整说明。

仓库里也包含我和 Ed 在演讲中提到的每个项目的链接，你可以看到我们具体做了什么，然后自己复现一遍。

[Sully tracker](https://github.com/slim-bean/sully-tracker)：

[Sourdough monitoring](https://github.com/ivanahuckova/sourdough_monitoring_grafana)：

[Time fidget](https://github.com/slim-bean/timefidget)：

最后，按承诺兑现：我们已经把这几个 Arduino 库提交上去了，所以你现在可以直接通过 Arduino IDE 的 Library manager 下载并使用它们。这让「从嵌入式设备往 Prometheus 和 Loki 发指标与日志」变得极其简单。

<https://github.com/grafana/prometheus-arduino>

<https://github.com/grafana/loki-arduino>

<https://github.com/grafana/arduino-prom-loki-transport>

<https://github.com/grafana/arduino-snappy-proto>

> 💡 **译注**：这四个库是分层而不是并列的。`prometheus-arduino` 和 `loki-arduino` 是面向用户的 API 层，负责把一次采样或一行日志编码成各自后端的请求格式；`arduino-prom-loki-transport` 是两者共用的传输层，处理 WiFi 连接、TLS 和 HTTP 发送；`arduino-snappy-proto` 则是更底下的编解码细节——Prometheus remote write 与 Loki push 的请求体都是 snappy 压缩的 protobuf，而 MCU 上没有现成的 snappy 实现，只能自己写一个。之所以要拆成四层，是因为一块 ESP32 的 flash 通常只有几 MB，用户不该为了发一条日志把整个协议栈都编进去，分层之后按需引入即可。

我们所有演示项目都用了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=resources-for-easy-diy-iot-projects-with-grafana-arduino-prometheus-and-loki&plcmt=in-text)，这是开始观测 metrics、logs、traces 并制作 dashboard 最省事的方式。[注册一个 Grafana Cloud 账号](https://grafana.com/signup/cloud/connect-account?pg=resources-for-easy-diy-iot-projects-with-grafana-arduino-prometheus-and-loki&plcmt=in-text)，你可以永久免费获得：10K series 的 Prometheus 或 Graphite 指标、50GB 日志，以及 50GB trace。

把你的 IoT 项目分享给我们吧！我们等不及想看看你会做出什么。

---

## 总结

- **这是一份入口清单，不是教程**：真正的步骤在 `grafana/diy-iot` 仓库里，文章只负责把仓库、库和项目三样东西指给你。
- **库的价值在于抹掉协议细节**：snappy + protobuf 的编码在 MCU 上并不好写，官方把它封装成 Library Manager 里的一个条目，这是「简单」的真正来源。
- **免费额度决定了方案边界**：10K series 对单个房间的传感器绰绰有余，但设备数量上到几十台、采样频率再提高，就要开始算 series 基数了。
- **DIY 的隐性成本是硬件损耗**：原文那句「多订零件、做好弄坏几个的准备」不是玩笑，接错电压、烧掉一块开发板是这类项目的日常。
- 一句话：想快速体验「传感器 → Prometheus/Loki → Grafana 面板」的完整闭环，这几年里最省事的起点就是这套库。
