# 如何用 Grafana 监控你的 Prusa 3D 打印机

> 原文标题：How to monitor your Prusa 3D printer with Grafana
> 原文链接：https://grafana.com/blog/how-to-monitor-your-prusa-3d-printer-with-grafana/
> 发布日期：2025-05-10

---


## 核心要点

- 想象你往服务器发送某个指标的 500 个值，而你需要处理它们
- 你确实可以暴露任何你想要的数据，这对 Prusa 3D 打印机同样适用
- 在这么小的性能下，这些设备必须被用于基础功能的关键部分，例如处理 g-code 的每一行（g-code 是包含 3D 打印机——以及其它设备——命令的文件）
- 我实在太享受这件事了，以至于这周我把整套设备带到了西雅图，参加 GrafanaCON 2025 Science Fair
- 嗯，任何支持 RFC5424 Syslog 的东西你都可以用来把值发给 Loki

## 导读

*Pavel Štrobl 是 [Prusa Research](https://www.prusa3d.com/) 的 DevOps 工程师。该公司由 Josef Prusa 于 2012 年作为一人创业项目创立。今天，Prusa Research 已成长为 1000+ 人的团队，直接从布拉格与美国向 160 多个国家发货 Original Prusa 打印机。Pavel 负责一个内部平台——从部署 Kubernetes 到一整套 DevOps 工具，当然这些也伴随着 Grafana 技术栈。他最爱的领域是可观测性，而对 3D 打印的热爱让他把 `prusa_exporter` 带给了全世界。*（全文分 10 个小节展开。）

---

监控你的技术栈、你的 Kubernetes 集群、你的应用、你的业务指标、你的花园——甚至[你的飞船](https://grafana.com/events/grafanacon/2025/firefly-blue-ghost-grafana-dashboards-to-the-moon/?pg=blog&plcmt=body-txt)。如今，你确实可以暴露任何你想要的数据，这对 Prusa 3D 打印机同样适用。

这些趁手的机器不仅能做出你可以送给亲戚的惊艳产品；它们还产生大量数据。我是说真的很多。想象一下这类打印机需要多少传感器，以及你能从中暴露多少东西！

在 Prusa Research，我们在内部[用 Grafana](https://grafana.com/blog/2025/01/10/3d-printing-and-observability-how-prusa-research-monitors-its-huge-printer-farm-with-grafana/?pg=how-to-monitor-your-prusa-3d-printer-with-grafana&plcmt=in-text) 做 web 开发与可观测性，但今天我想讲讲你如何用 Grafana 配合 `prusa_exporter` 监控你自己的 Prusa 3D 打印机。

# 动机

想象你在一家公司工作，运行着一个 Prusa 打印机农场。由于网络限制，你大概无法用 [Prusa Connect](https://connect.prusa3d.com/) 远程管理打印机并获取通知。但用 Grafana、Prometheus 与 `prusa_exporter`，你可以可视化打印机数据，并设置由特定条件触发的告警（例如打印完成、出现问题、打印机预热中）。一切都在离线环境中处理——至少是不连互联网——你只需要稍微 DIY 一下，就能拥有所需的一切。

或者也许你家里只有一台打印机，而且像我一样喜欢看、也喜欢自己创建 dashboard。这些 dashboard 可能没什么深层意义，但对你自己来说非常私人。作为一个硬件爱好者，我想在 Grafana 里看到我们打印机的指标。

我实在太享受这件事了，以至于这周我把整套设备带到了西雅图，参加 [GrafanaCON 2025 Science Fair](https://grafana.com/events/grafanacon/science-fair/?pg=blog&plcmt=body-txt)。

## 什么是 exporter？

先说基础。我们要用 Prometheus 与 exporter。如果你还不熟悉 Prometheus，它是一个指标后端，不仅存储数据点，也负责采集它们。这是个相当简单却强大的工具，但如果你需要更高级的能力，就得用 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 之类的扩展。

那 exporter 呢？你得把数据送到 Prometheus，exporter 就是其中一种方式。它把其它格式的数据翻译成 Prometheus 能理解的形式，并暴露带数据的 `/metrics` 端点供抓取。第二种方式是直接推送指标，这个稍后再谈。首先我们得说说手上有什么。

## 有哪些可能性

你的打印机包含大量传感器：称重传感器（load cell）、温度传感器、电压表、电流表、脉宽调制，以及更多。这些值有时会非常有用。

如果你在为 Prusa 打印机开发改装件，你会发现这些值极其有用。例如，你看到过用 [Nextruder](https://blog.prusa3d.com/announcing-original-prusa-mk4_76585/#nextruder) 几乎能在任何表面上打印吗？你甚至能打印到 T 恤上、印进 T 恤里！这是因为挤出机有一个测量打印床的称重传感器。但如果你能把这个传感器用于更多事情呢？比如……用这个传感器做一个模拟控制器？因为我想你是可以这么干的。想象一下用 Prusa Core One 当控制器玩 Doom。

好吧好吧，我们得慢下来理性思考，对吧？有了指标与 Grafana，你想做什么都行。你甚至可以自己做一套 Prusa Link，直接从 Grafana 控制你的 3D 打印机。但那样你需要使用本地 Grafana 实例，或者通过路由器把打印机暴露给世界，因为 Prusa Link 的 REST API 完全离线，只在你的网络中运行。而这个 API 正是 `prusa_exporter` 故事的起点。

## 嵌入式世界的挑战

当然，从电商网站拿业务指标要比从 3D 打印机拿指标容易得多。嵌入式世界没那么简单，主要原因是性能不足。如果你遇到无法为客户请求提供珍贵响应的瓶颈，只要改一下后端 pod 数量、扩上去就行。但对低功耗的 Cortex MCU，你做不到这一点。

就像你的手机或电脑，3D 打印机也需要处理器。它本质上是一个 CPU，外加所需的一切，例如内存与闪存。这些芯片往往性能很弱，但极其节能，而且非常、非常可靠。较新的 Prusa 打印机——XL、MK4 与 Core One——搭载 180 MHz ARM Cortex-M4 核心与 256 kB 内存。

在这么小的性能下，这些设备必须被用于基础功能的关键部分，例如处理 g-code 的每一行（g-code 是包含 3D 打印机——以及其它设备——命令的文件）。不幸的是，这让指标变得不那么重要，你必须谨慎选择要暴露哪些指标，因为太多会拖慢 CPU。

不仅大量数据可能压垮你的网络，它对处理能力也是沉重负担。正如我说的，嵌入式系统里没有多少处理能力，你必须小心自己在做什么。在嵌入式世界里预处理指标并暴露到 `/metrics` 端点，不像云世界那么容易。

当然，这是可行的，但你还得做别的事。

## 把负担转移出去

所以基本上，我们要做的是把这个负担转移到别处。想象你往服务器发送某个指标的 500 个值，而你需要处理它们。我们发现 Prometheus 完全能承受来自多台发出此类数据的打印机的负载。不过，更好的做法是干脆不发这些指标——因为如果你不是开发者，它们并不相关。

例如，对比称重传感器指标禁用时的差别：

以及启用时的样子：

你为什么要处理这些指标？如果你熟悉 InfluxDB 的 [`line_protocol`](https://docs.influxdata.com/influxdb/cloud/reference/syntax/line-protocol/)，就想象一下打印机以[几乎就是这种格式](https://github.com/prusa3d/Prusa-Firmware-Buddy/blob/master/doc/metrics.md#the-format)发送指标。但问题依然是处理能力不足。打印机无法发送所需的完整时间戳；它只发送打印机已在线多久，以及一个纳秒级 delta，可用于算出正确的值。而这非常吃 CPU。

## Prusa Link：简单的路子

这就是为什么有两类解决思路。如果你想省钱省事，直接抓取 Prusa Link API 就行了。你会得到当前任务、进度、打印文件预览图、温度以及许多其它信息。但那些"精华"呢——比如上面提到的称重传感器数据？

## 认识 prusa_metrics_handler

`prusa_metrics_handler` 采取的是另一条路。它类似于你可以在 [Buddy 固件仓库](http://github.com/prusa3d/Prusa-Firmware-Buddy/)里找到的官方 metric handler，但它能并行处理数据。为了减轻 CPU 压力，它**不**计算正确的时间戳——这是特性，不是 bug。

在通用监控场景下，你未必需要正确的时间戳，因为偏差只有毫秒级；而如果你想让 dashboard 漂亮好看，你也不会深究指标是否绝对正确。

是的，这有点作弊，但 `prusa_exporter` 不是给开发者用的；它是给喜欢监控与观测的爱好者用的。所以我省下了一些处理能力，一切都很美好。嗯，这一刻还没那么美好，因为我们需要再加一个组件，把 `line_protocol` 翻译成 Prometheus Remote Write。这件事将来会由应用自身处理，但现在我们先使用 [influx2cortex](https://github.com/grafana/influx2cortex) 代理。

这个代理能接收 `line_protocol` 指标并写入 Cortex——Cortex 是 Prometheus 的长期存储方案。不过我们不用 Cortex 而用 Prometheus，所幸两者使用相同的推送协议。

## 打印机如何发送数据

天，我忘了说打印机实际怎么发送数据。当你在设置中启用指标时，你激活的是 Syslog handler，它被用于数据传输。为节省处理能力，采用 UDP 作为协议，所以有丢一两个包的可能会。不过，这种可能性存在不代表真的会发生；更可能的情况是你从 Prometheus 收到"数据已存在"的异常。

为什么？Prometheus 内部 TSDB 是毫秒精度，而打印机发送的是纳秒。问题在于，当我们降低精度时，不仅会引入轻微偏移，也可能产生重复。想象有两个值落在 1000 纳秒内——于是乎，两个值时间戳相同！Prometheus 会拒绝该值，但严格说你丢了一个数据点。

## 还有一件事

现在我们有 `prusa_exporter` 在跑、`prusa_metrics_handler` 在跑、Grafana 在跑、Prometheus 在跑，一切都很棒，对吧？是的是的，确实很棒。但等等，还有更多。你还可以从打印机摄取日志！你只需要启动 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 与 Promtail。

嗯，任何支持 RFC5424 Syslog 的东西你都可以用来把值发给 Loki。但日志里有什么有趣的？这是日志，你觉得呢？话说回来，翻这些行确实很有趣！例如，如果你有 Prusa XL，你能看到 pressure advance 校准的日志——是不是很酷？

## 怎么装？

虽然 `prusa_exporter` 还没定稿，但你现在就能运行一个**非常早期版本**。会变化的地方（除了优化之外）是 `prusa_metrics_handler` 将被整合进 `prusa_exporter`；目前它还是个需要并行运行的独立应用。这让它们能力变差了吗？没有太多，但这点需要说明。

你可以轻松运行 `prusa_exporter` 仓库里的["终极" docker compose](https://github.com/pstrobl96/prusa_exporter/blob/main/docker-compose.yaml)，它用来跑起你所需的一切。虽然它还有些粗糙之处，但运行得相当不错——尽管没有优化。例如你不能在 Raspberry Pi 上跑它，你需要更强的机器，比如某种 4 核 x86 CPU。

## 结论与免责声明

这些小细节就是使用 Prusa 3D 打印机时的各种古怪之处。显然，你需要把大部分 CPU 时间用于计算运动，那为什么不把指标转移到别处呢？只是要注意，`prusa_exporter` 与 Prusa Research 或其任何子公司没有官方关系，它是一个纯粹为了好玩、仍在开发中的项目。

如果你想进一步了解如何提取与处理指标，看看这些有意思的代码仓库：[`Prusa-Firmware-Buddy`](https://github.com/prusa3d/Prusa-Firmware-Buddy/)（在那里你可以了解指标如何工作，并看到官方 [`metrics_handler`](https://github.com/prusa3d/Prusa-Firmware-Buddy/tree/master/utils/metrics) 的第一个版本）；[`prusa_exporter`](https://github.com/pstrobl96/prusa_exporter)（用于暴露 Prusa Link 指标，其中也包含那个终极 `docker-compose.yaml`）；以及 [`prusa_metrics_handler`](https://github.com/pstrobl96/prusa_metrics_handler)（用于处理 Prusa Link 中拿不到的指标）。玩得开心！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

---

下图示意打印机指标从固件到 Grafana 的完整链路：

```
 Prusa 打印机（180MHz Cortex-M4）       旁路服务器                   查询侧
 ┌────────────────────────┐       ┌───────────────────┐      ┌──────────┐
 │ 传感器                  │       │ prusa_metrics_    │      │ Grafana  │
 │  load cell / 温度 / 电流│       │ handler           │      │          │
 │        │               │       │  接收 UDP Syslog   │      │          │
 │        ▼               │       │  并行解析          │      │          │
 │  Syslog handler        │─UDP──▶│  不算时间戳(省CPU) │      │          │
 │  （纳秒 delta 而非     │       │        │           │      │          │
 │   完整时间戳）         │       │        ▼           │      │          │
 └────────────────────────┘       │  influx2cortex     │      │          │
 ┌────────────────────────┐       │  line_protocol     │      │          │
 │ Prusa Link REST API    │◀─HTTP─│  → Remote Write    │      │          │
 │  任务/进度/温度/预览图 │       │        │           │      │          │
 └────────────────────────┘       │        ▼           │      │          │
                                  │  Prometheus TSDB   │─────▶│ 面板     │
 ┌────────────────────────┐       │   (毫秒精度)       │      └──────────┘
 │ 日志（RFC5424 Syslog） │──────▶│  Loki + Promtail   │─────▶│ 日志面板 │
 └────────────────────────┘       └───────────────────┘      └──────────┘
```

> 💡 **译注**：这篇最值得琢磨的是"**不计算正确时间戳**"这个设计取舍。打印机发的是"开机时长 + 纳秒 delta"，Prometheus 需要的是绝对毫秒时间戳，转换过程要遍历并规范化大量数据点——对 180MHz 的 MCU 是不可接受的负担。作者的判断是：监控 dashboard 只需要毫秒级对齐，"偏差几毫秒"对看趋势毫无影响。把计算从受限设备挪到有富余算力的服务器上，这是嵌入式可观测性的通用套路。

> 💡 **译注**：那个"数据已存在"的异常来自**精度截断造成的撞车**。Prometheus TSDB 存的是毫秒时间戳，打印机发纳秒；两个相差不到 1 毫秒（文中说 1000 纳秒，实为打比方）的数据点降精度后时间戳相同，Prometheus 认为这是同一条序列的重复点而拒绝后者。这类问题的典型表现是"计划内的点数比实际入库的多一点"，排查时容易误以为是网络丢包。

> 💡 **译注**：`exporter` 与 "push" 的差别值得留意。exporter 是**被动**的：它暴露 `/metrics`，由 Prometheus 按 `scrape_interval` 主动来拉。而打印机是 UDP 主动外发数据，方向相反，所以这里必须借助 `influx2cortex` 走 Remote Write 这条**推送**路径。理解这一点才能看懂为什么链路里多了一个代理组件。

---

## 总结

**关键结论**

- 想象你往服务器发送某个指标的 500 个值，而你需要处理它们
- 你确实可以暴露任何你想要的数据，这对 Prusa 3D 打印机同样适用
- 在这么小的性能下，这些设备必须被用于基础功能的关键部分，例如处理 g-code 的每一行（g-code 是包含 3D 打印机——以及其它设备——命令的文件）

**行文脉络**

- 什么是 exporter？
- 有哪些可能性
- 嵌入式世界的挑战
- 把负担转移出去
- Prusa Link：简单的路子
- 认识 prusa_metrics_handler
- 打印机如何发送数据
- 还有一件事

*（本段由正文结构与核心要点自动整理。）*
