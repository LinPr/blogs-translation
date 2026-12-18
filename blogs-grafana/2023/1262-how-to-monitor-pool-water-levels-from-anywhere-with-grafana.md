# 如何用 Grafana 随时随地监控泳池水位

> 原文标题：How to monitor pool water levels from anywhere with Grafana
> 原文链接：https://grafana.com/blog/how-to-monitor-pool-water-levels-from-anywhere-with-grafana/
> 发布日期：2023-08-15

---


## 核心要点

- 过去 24 小时里有多少加仑水被自动加进我的泳池？
- 过去 24 小时我家里的温度是多少？
- 过去 24 小时我家累积了多少降雨？
- 这是个很棒的修法，但我不喜欢户外水龙头 24 小时一直开着的想法——万一连着的花园软管或 Pool Sentry 出了什么状况呢
- 但我意识到，必须在几周后全家出门度 10 天假之前想出某种解决方案

## 导读

我在马萨诸塞州的家里从 2016 年就有了一个游泳池。像我这样的泳池主人在度假或离家几天时会遇到的问题之一，就是池水蒸发、水位掉到撇沫器（skimmer）以下。（全文分 3 个小节展开。）

---

这可能是阳光和高温造成的。也可能发生在夜间温度下降而泳池仍在加热的时候——水温高于气温，导致水分蒸发。当水位降得太低，水泵就会开始吸进空气而不是水，从而很快把自己烧坏。替换大多数泳池泵的成本远超 1,000 美元，所以在水泵运行期间保持足够的水量是绝对必要的。

Grafana Labs 是一家[远程优先的公司](https://grafana.com/blog/2023/05/12/inside-grafana-labs-remote-first-is-relationship-first/?pg=how-to-monitor-pool-water-levels-from-anywhere-with-grafana&plcmt=in-text)，所以我在家办公，这让我很容易留意泳池水位。我的日常习惯之一就是走到屋外查看泳池。你可以把它理解成在办公室上班时走去饮水机接水的家庭版。

不过，我最近参加了为期一周的线下入职培训（我的新岗位是高级解决方案工程师）。回到家时，我发现水泵正在运转，但里面没有水流通过。幸运的是，我觉得这应该就是当天才发生的，水泵没有受到任何损伤。但我意识到，必须在几周后全家出门度 10 天假之前想出某种解决方案。

本文中，我将介绍我用一个机械装置、一个 IoT 设备、一个家庭气象站、一台 Raspberry Pi、[Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-monitor-pool-water-levels-from-anywhere-with-grafana&plcmt=in-text) 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-monitor-pool-water-levels-from-anywhere-with-grafana&plcmt=in-text)（含 Grafana Cloud Metrics 与 Grafana Cloud Logs）搭建的方案。跟我一起走一遍，学习如何随时随地监控你的泳池，并把数据在单一视图（single pane of glass）上可视化，以回答这些问题：

- 过去 24 小时里有多少加仑水被自动加进我的泳池？
- 泳池是否被加到了期望的水位？
- 过去 24 小时我家里的温度是多少？
- 过去 24 小时我家累积了多少降雨？
- 我的 Python Listener 在运行吗？
- 结合累积降雨与气温，这次用水量与过去的用量相比如何？

## 先把水位搞定

在还没考虑把 Grafana 与泳池结合之前，我做的第一件事是考察大量能自动给泳池补水或检测漏水的方案。有些选项挺有意思，但改造起来非常昂贵——那会涉及切混凝土、铺水管、拉电线。

我发现最具成本效益的做法是一种叫 [Pool Sentry](https://www.rola-chem.com/m-3000-pool-sentry/) 的机械装置，它本质上就是一个带浮子的设备，工作原理跟马桶一模一样。水位下降，浮子下落，水阀打开，让软管里的水注入泳池。随着水位上升，浮子被抬升，直到达到期望高度，阀门关闭、停止进水。

这是个很棒的修法，但我不喜欢户外水龙头 24 小时一直开着的想法——万一连着的花园软管或 Pool Sentry 出了什么状况呢。而且我也拿不到 Pool Sentry 的任何数据，因为它不是智能设备——无法知道往泳池里加了多少水，也不知道是否已经加满。

为了解决这个问题，我找到了 [LinkTap G2S](https://www.link-tap.com)，一个可接在花园软管上的 IoT 智能水控制器。它甚至内置了流量计，可以监控用了多少水。把 LinkTap 与 Pool Sentry 结合，我就能定义一个计划：每天开两小时软管，从而监控 Pool Sentry 往泳池里加了多少水。

从我手机上的 iOS 应用截图可以看到，LinkTap G2S 采集了各种各样有趣的数据，包括每日浇水历史。

## 一头扎进 Grafana

看到 LinkTap 产出这么多数据后，我心想：把这些数据接进 Grafana 该有多酷。LinkTap 提供了一个 REST API 可以访问数据，他们还有一个 API 允许你接入自己的 listener，以接收来自 LinkTap 设备的所有事件。我决定写一个简短的 Python 脚本充当 HTTP listener，把事件写入日志文件。下面是日志输出的样例。我把自己的身份信息做了脱敏，如果你打算用这段代码，把它们换成你自己的信息即可：

```json
{"message": "", "msg": "wateringOn", "gatewayId": "[gatewayId]", "deviceId": "[deviceId]", "totalMin": 120, "totalSec": 0, "onMin": 120, "onSec": 0, "vel": 0, "vol": 0, "battery": "100%", "signal": 54}
{"message": "", "username": "[username]", "event": "watering start", "title": "Watering started on 7/19/2023", "content": "TapLinker started watering at 12:32 for 120 min", "gatewayId": "[gatewayId]", "deviceId": "[deviceId]", "workMode": "M"}
{"message": "", "msg": "flowMeterValue", "gatewayId": "[gatewayId]", "deviceId": "[deviceId]", "vel": 8517}
{"message": "", "msg": "flowMeterValue", "gatewayId": "[gatewayId]", "deviceId": "[deviceId]", "vel": 14621}
{"message": "", "msg": "wateringOn", "gatewayId": "[gatewayId]", "deviceId": "[deviceId]", "totalMin": 120, "totalSec": 0, "onMin": 119, "onSec": 0, "vel": 14295, "vol": 14295}
{"message": "", "msg": "wateringOff", "gatewayId": "[gatewayId]", "deviceId": "[deviceId]", "end": {"Y": "20230719", "H": 14, "M": 12, "ss": 31, "D": 0, "S": 0}, "vel": 0, "vol": 0, "ecoFlag": 0, "battery": "100%", "signal": 54}

LinkTap API -> Python Listener -> Grafana Cloud Logs <- Grafana
```

我翻出一台积灰已久的旧 Raspberry Pi，[在上面部署了 Raspberry Pi OS](https://www.raspberrypi.com/documentation/)。我用 [Docker](https://docs.docker.com/engine/install/raspbian/) [安装了 Promtail](https://grafana.com/docs/loki/latest/clients/promtail/installation/?pg=how-to-monitor-pool-water-levels-from-anywhere-with-grafana&plcmt=in-text) 与 [Prometheus](https://prometheus.io/docs/prometheus/latest/installation/)，并写了一个简短的 [Python 脚本](https://github.com/uvmskier/pythonListener/blob/main/webhook.py)充当接收事件的 listener。我还希望服务在意外重启后能自动起来，所以用 [systemd](https://linuxhandbook.com/create-systemd-services/) 给它创建了一个 [service](https://github.com/uvmskier/pythonListener/blob/main/python-listener.service)。

接下来，我把 Promtail 与 Prometheus 连接到 Grafana Cloud，这样日志数据与指标就都进到 Grafana 里了。不过原始日志数据可没有时序图那么有意思。把数据弄进 Grafana 的整个意义，就在于能有一个可视化呈现！我不得不向 Grafana Labs 的同事们请教，弄清楚如何使用 unwrap 函数把指标从日志里分离出来，从而展示成时间序列：

```logql
sum(sum_over_time({filename="/home/brian/python-scripts/logs/linktapEvents.log"} | json | msg="wateringOn" | __error__="" | unwrap vol [1m]) / 3794)
```

结果是一张漂亮的图！

如你所见，我做了这样的设置：Grafana 会根据 `wateringOn` 与 `wateringOff` 事件自动创建 annotation，于是时间序列图上就有了那些垂直的绿线与红线，标示出开始与停止时间。

例如，在上图中，我可以把 06:00 之后不久的曲线走平解读为：Pool Sentry 停止了进水、泳池已加到期望水位。我还加了一个 gauge 可视化，展示给定时间段内的总用水量。

我还用 Prometheus 的 [BlackBox exporter](https://www.opsramp.com/guides/prometheus-monitoring/prometheus-blackbox-exporter/)创建了一个探针，用来监控我的 Python Listener 状态，并把它加到了仪表盘上。这样我就能知道 Python Listener 是不是出了问题。

这些就位之后，又引出了其他问题：如果某天没往泳池里加水，是因为下雨了吗？以及，我怎么知道气温是否变冷，从而能解释低温造成的水分流失？为了解决这些问题，在同事们的推荐下，我安装了一个 [Tempest 气象站](https://weatherflow.com/tempest-home-weather-system/)。我用 Docker 跑起了在 GitHub 上找到的一个 [exporter](https://github.com/nalbury/tempest-exporter)，把数据导出到 Prometheus，随后由 Prometheus 将指标数据远程写入 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=how-to-monitor-pool-water-levels-from-anywhere-with-grafana&plcmt=in-text)——它由 Grafana Mimir 驱动。

```
`Tempest -> Tempest Cloud <- Tempest Exporter <- Prometheus -> Grafana Cloud Metrics`
```

Tempest exporter 从 Tempest Cloud 拉取数据。我本地这个 Prometheus 实例再抓取这些数据并发布到 Grafana Cloud Metrics，这样我就能在 Grafana Cloud 里做可视化。

有了这些补充，我就能把来自两个 IoT 设备的数据汇聚到单一视图上，用来评估用水量、降雨量与环境温度。从上图截图可以看到，在一个没下雨的日子，共加入了 270 加仑水，而在水位达到期望高度后停止进水。

在下面这个示例中，两个不同的日子——一个干燥、一个下雨——被放在一起可视化，你能看到系统在两种情况下都做出了恰当响应。

> 💡 **译注**：这篇文章真正的技术核心是一条 LogQL 查询，值得逐段拆开看：
>
> ```
>  sum( sum_over_time(
>        {filename="..."}          ← ① 流选择器：按标签定位到"哪个文件"
>        | json                    ← ② 解析：把 JSON 日志的每个字段变成标签
>        | msg="wateringOn"        ← ③ 行过滤：只要"开始浇水"这个事件
>        | __error__=""            ← ④ 排除解析失败的行
>        | unwrap vol [1m]         ← ⑤ 取值：把 vol 字段当数值序列
>      ) / 3794 )                  ← ⑥ 单位换算：原始计数 → 加仑
> ```
>
> 第 ⑤ 步的 `unwrap` 是这条链路的关键。默认情况下，Loki 处理的是**日志行**，`sum_over_time` 只能数「有多少行」。`unwrap vol` 则告诉 Loki：不要数行，去读每行里的 `vol` 字段，把它当作一个**数值样本序列**（unwrap range aggregation）。这样 `sum_over_time(... [1m])` 就从「一分钟内有多少条日志」变成了「一分钟内 vol 的累计值」——日志就这样被用成了指标。
>
> 第 ④ 步的 `__error__=""` 也值得留意：`| json` 解析遇到不合法的 JSON 时会打上 `__error__` 标签，而按标签过滤阶段若不过滤掉这些行，后续 `unwrap` 就会因为「没有可用数值」而静默出错。这是 Loki 里一个很常见的坑——**解析和取值之间那道过滤不能省**。
>
> 整个方案的数据流是这样的：
>
> ```
>   ┌─ 测量侧（水流量）───────────────────────────────────────────┐
>   │                                                             │
>   │   Pool Sentry（纯机械，无电无网）                            │
>   │        │ 浮子控制阀门，水位低就进水、水位到就关              │
>   │        │                                                    │
>   │   LinkTap G2S（IoT 智能水阀 + 流量计）                       │
>   │        │ ① 按计划每天开 2 小时                              │
>   │        │ ② 把 wateringOn/Off、flowMeterValue 事件推给 API   │
>   │        ▼                                                    │
>   │   Raspberry Pi                                              │
>   │   ┌────────────────┐   ┌──────────────┐                     │
>   │   │ Python Listener│──▶│ 日志文件      │                     │
>   │   │ (systemd 托管) │   └──────┬───────┘                     │
>   │   └────────────────┘          │ Promtail 采集               │
>   └───────────────────────────────┼─────────────────────────────┘
>                                   ▼
>   ┌─ 存储与展示侧 ─────────────────────────────────────────────┐
>   │   Grafana Cloud Logs ◀── Promtail 推送                      │
>   │        │                                                    │
>   │        │  LogQL: | json | msg="wateringOn" | unwrap vol     │
>   │        ▼                                                    │
>   │   时间序列：每分钟加水量（/3794 → 加仑）                     │
>   │        │                                                    │
>   │        ├── annotation：wateringOn / wateringOff 竖线        │
>   │        └── gauge：区间总用水量                               │
>   └─────────────────────────────────────────────────────────────┘
>
>   ┌─ 解释侧（为什么今天没加水）────────────────────────────────┐
>   │   Tempest 气象站 → Tempest Cloud → exporter → Prometheus    │
>   │        → remote_write → Grafana Cloud Metrics（Mimir）       │
>   │        → 降雨量 / 气温，与上面的用水曲线放到同一张图上       │
>   └─────────────────────────────────────────────────────────────┘
> ```
>
> 值得注意的是这个方案的**分层防御**思路：机械的 Pool Sentry 负责「不管软件是否正常，水位都不会掉下去」，IoT + Grafana 负责「我能不能知道发生了什么」。软件挂了，泳池依然是安全的；而软件的价值在于把「回家发现泵在空转」变成「在意大利每天看一眼仪表盘」。做家庭自动化（乃至生产监控）时，这个「安全底线与可观测性分离」的原则都适用。

## 泳池监控的反思

这个项目对我来说非常有趣。作为一名新加入的 Grafanista，它给了我一些真实的使用场景，让我在学自家产品时有了切身的投入感。在我与家人度假期间，它也运行得毫无瑕疵。有位朋友顺路来家里看了看，但他不需要做任何调整。我甚至在意大利每天查看仪表盘、看着加了多少水，从而知道没有出问题。

鉴于它如此成功，我正在寻找更多用 Grafana 监控泳池的方式。例如，我希望在未来的迭代里加上一些告警，这样一旦出问题就能收到主动通知。

如果你也想监控自家泳池的水量，希望这个方案对你也管用！

---

## 总结

**关键结论**

- 过去 24 小时里有多少加仑水被自动加进我的泳池？
- 过去 24 小时我家里的温度是多少？
- 过去 24 小时我家累积了多少降雨？

**行文脉络**

- 先把水位搞定
- 一头扎进 Grafana
- 泳池监控的反思

*（本段由正文结构与核心要点自动整理。）*
