# 我如何用 Grafana 和 Prometheus 监控我的 3D 打印

> 原文标题：How I’m using Grafana and Prometheus to monitor my 3D printing
> 原文链接：https://grafana.com/blog/how-im-using-grafana-and-prometheus-to-monitor-my-3d-printing/
> 发布日期：2020-09-25

---

## 核心要点

- OctoPrint 的插件可以直接把 3D 打印机的状态导出到 Postgres、InfluxDB 或 Prometheus，这三种都是 Grafana 支持的数据源，采集这一层由插件完成，不需要自己写 exporter。
- 除了「好看」，这类看板能算出**每件打印的真实成本**，并跟踪每种颜色剩余多少耗材。
- 同一套数据可以出两块面板：桌面大屏看整体，7 英寸树莓派触摸屏跑 kiosk 模式看当前任务与历史打印表格。
- 作者把数据库跑通花了大约两个小时，OctoPrint 本体按树莓派官网的指南安装。
- 下一步计划是把 Home Assistant 的自动化任务与 VMware ESXi 的主机指标也接进同一套 Grafana。

## 导读

这是一篇社区投稿，回答的是「Grafana 这种监控工具，用在非 IT 场景里能解决什么具体问题」。作者是 Rapid7 的渗透测试工程师，疫情期间在家玩 3D 打印，想复刻《硅谷》里 Gilfoyle 那套看板。结论是这个想法成立得比预想的容易：OctoPrint 的插件已经把数据导出这一层做好了，Grafana 只是选一个数据源接上。真正的收获不是炫技，而是把「这件东西打出来花了多少料、多少钱、多久」变成可查的数字。读完你会知道需要哪几个组件、成本该怎么算，以及这套思路可以平移到哪些带指标接口的家用设备上。

---

我叫 Jonathan Stines，是 [Rapid7](https://www.rapid7.com/) 的渗透测试工程师，这是一家位于德州奥斯汀的网络安全公司。我在 Rapid7 的几位前同事现在在 Grafana Labs 工作，他们说过这是个相当不错的落脚点。那时我对 Grafana 是什么只有一个模糊的概念，真正勾起我兴趣的，是在 HBO 剧集《硅谷》里看到他们那套漂亮的看板——Gilfoyle 用自己搭的看板监控 Pied Piper 的硬件和活跃用户。

作为一个长期折腾各种小玩意的人，因为新冠疫情被困在家里、无聊得要命，我凑齐了复刻那套配置所需的全部灵感。另外，我最近刚把 3D 打印培养成爱好，立刻就发现了一个 Grafana 的用处：监控我的打印。于是我就一头扎进去了！

{{< figure src="/images/posts/grafana/507-how-im-using-grafana-and-prometheus-to-monitor-my-3d-printing/01-data-path.svg" caption="整条链路：OctoPrint 通过插件把打印机状态导出成指标，Prometheus 按时抓取，Grafana 再用 PromQL 算出耗时、成本与耗材余量。" >}}

我了解到，通过 [OctoPrint](https://octoprint.org/)（3D 打印中间件）的插件，你可以把数据自动导出到 Postgres、InfluxDB 和 [Prometheus](/oss/prometheus/?pg=how-im-using-grafana-and-prometheus-to-monitor-my-3d-printing&plcmt=in-text)——都是 Grafana 支持的数据源格式。花了大约两个小时把数据库配好之后，我发现所有东西都能和 Grafana 说上话了！「那接下来呢……？」我心想……

把数据都看了一遍之后，我意识到自己不只是能做出炫酷、能拿去跟朋友炫耀的监控看板，还能用它来帮忙算**每一件打印的成本**！此外，它还能帮我追踪每种颜色的耗材还剩多少。下面是我为这些用途搭的一个桌面看板示例：

（原文配图：作者自建的 3D 打印桌面 dashboard 全貌。）

我后来买了一块 7 英寸的树莓派触摸屏，放在打印机旁边。我又做了一个看板，用 kiosk 模式快速瞥一眼当前任务的状态，外加一张历史打印记录表，列出每件打印耗时多久、成本多少。下面是打印机这套装备（请忽略那堆线——理线从来不是我的强项）：

（原文配图：打印机旁的 7 英寸触摸屏与线缆。）

下面是我做看板时用到的一些网上资料。向这些文章的作者致敬——没有他们的指引，我大概没法把看板做到现在这个程度！

- [一篇讲某个好用的 OctoPrint 插件、把数据导出到 Prometheus 的文章](https://www.smbaker.com/3d-printer-octoprint-monitoring-with-prometheus-and-grafana)
- [一篇非常深入的文章，讲如何通过 Node Red 走 MQTT 导出数据，再导入 Grafana 的 InfluxDB](https://blog.notexpectedyet.com/octoprint-node-red-influxdb-and-grafana/)。也涉及如何做看板来算每件打印的价格。
- 至于 OctoPrint 本身，我是照着[树莓派官网的指南](https://www.raspberrypi.org/blog/how-to-set-up-octoprint-on-your-raspberry-pi/)把整套跑起来的。

总的来说，我会继续在家居自动化的折腾里用 Grafana。我也在用 Home Assistant 处理自动化任务，那套东西加上 VMware ESXi 的集成，会是我下一步用 Grafana 的目标。在此期间，附上几件我的 3D 打印作品供你观赏。: )

（原文配图：作者的若干 3D 打印成品。）

> 💡 **译注**：为什么这里 Prometheus 是「抓取」而 InfluxDB 是「写入」，值得分清——OctoPrint 的 Prometheus 插件本质上是开了一个 `/metrics` 端点，把当前温度、进度、任务名暴露成 gauge，由 Prometheus 按 scrape interval 定期来拉（默认 15 秒一次）；而 InfluxDB 那条路径（Node-RED 走 MQTT）是打印机事件发生时主动 push。前者天然只保留「采样时刻的快照」，所以「这件打印花了多久」得靠 `increase()`、`max_over_time()` 这类查询反推；后者能带着事件语义落库，写明细更直接。作者两块看板都做出来了，说明这两条路在家庭场景里都能用，区别只在查询写法。

---

## 总结

- **OctoPrint 插件承担了「采集」这一层**：它把打印机的温度、进度、当前任务变成 Postgres / InfluxDB / Prometheus 里的数据，所以 Grafana 侧只需要建查询和面板，这是整件事成本低的关键。
- **成本看板的前提是有一条能算出「用了多少克料」的查询**：单位耗材价格乘以挤出量，再叠加时长（如果要把电费或机时算进去），本质上是 PromQL 里的一次乘加，而不是 Grafana 的功能。
- **kiosk 模式把仪表盘变成设备面板**：7 英寸触摸屏跑 kiosk 模式后，一块常驻看板的效果和专用硬件面板无异，这是家用场景里最实用的一步。
- **选数据源可以按顺手程度来**：Prometheus 适合「抓取 + 时间序列」的用法，InfluxDB 适合从 MQTT/Node-RED 灌数据，Postgres 适合关系型明细；作者把数据库都跑通之后才确认三条路径都能和 Grafana 对接。
- **这套模式不限于 3D 打印**：任何能暴露指标接口的家用设备（Home Assistant 的实体、ESXi 主机）都可以接进同一个 Grafana，作者自己下一步就是这么打算的。
- 一句话：家里那台打印机和机房里的服务器，在「有指标、能画图、能算账」这件事上没有本质区别。
