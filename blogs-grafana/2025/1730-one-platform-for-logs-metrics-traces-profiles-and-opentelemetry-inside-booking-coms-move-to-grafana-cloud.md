# 日志、指标、Trace、Profiling 与 OpenTelemetry 的统一平台：Booking.com 迁移到 Grafana Cloud 的内幕

> 原文标题：One platform for logs, metrics, traces, profiles, and OpenTelemetry: Inside Booking.com's move to Grafana Cloud
> 原文链接：https://grafana.com/blog/one-platform-for-logs-metrics-traces-profiles-and-opentelemetry-inside-booking-coms-move-to-grafana-cloud/
> 发布日期：2025-04-26

---


## 核心要点

- “我们运行着世界上最大的 Graphite 实例之一，”他说，“我可以说我们约有 8 亿活跃 series
- “今天，我们在 Mimir 上存储约 8500 万条指标，”他说，“它们与 OpenTelemetry 原生集成，我们得以摆脱 AppDynamics 以及 Thanos
- 公司超过 50% 的收入来自移动 app，因此在 Web 与移动端观察端到端客户旅程很重要
- 它们跑在 300 多台裸金属机器上，Graphite 基本上靠这些机器做水平扩展
- 公司称其拥有 Elasticsearch 上最大的实例之一——约 800+ 台裸金属服务器——并已弃用若干集群

## 导读

[Booking.com](http://Booking.com) 是全球领先的在线旅行平台之一。网站访客可以用它预订航班、租车以及各种住宿。为想要一站式搞定的外部客户提供丰富选择，是这家公司如此成功的原因之一。但同样的策略在 [Booking.com](http://Booking.com) 的可观测性上却行不通。（全文分 5 个小节展开。）

---

在最近一次 [ObservabilityCON On the Road](https://grafana.com/events/observabilitycon-on-the-road/2024/london/bookingcom-agnostic-observability/?pg=blog&plcmt=body-txt) 分享中，两位 [Booking.com](http://Booking.com) 团队成员——解决方案架构师 Murugesan Ramaiah 与 site reliability engineer Ahmadali Shafiee——讲述了公司历时两年、从多套可观测性方案走向单一统一平台 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的历程。

通过这次迁移，[Booking.com](http://Booking.com) 团队得以在同一个地方用 Grafana Cloud 观察全部指标、日志、Trace 与 Profiling 数据。他们还通过 as-code 实践（利于自动化与一致性）以及 OpenTelemetry（以厂商无关的 pipeline 集中遥测）为未来的增长打好了基础。

“我们想搭一条开箱即可互操作的集中式遥测流水线，”他解释道，“它应当能拥抱厂商无关的观测方式，同时能把遥测摄取到任意后端，从而支撑这条集中式遥测流水线。”

在分享中，两人详细讲述了这些变化，并分享了沿途学到的经验。

**\*注：**[Booking.com](http://Booking.com) 在 ObservabilityCON on the Road 的场次现已可按需观看。你可以在下方查看完整场次。\*

## 多反而更少

在迁移到 Grafana Cloud 之前，[Booking.com](http://Booking.com) 各业务单元在使用多套可观测性方案。公司有四套平台，以及各种用于通知、UI 告警、可观测性存储与遥测的方案。

“最主要的问题是，我们的可观测性栈绝大部分是自研的，”Shafiee 说，“而随着我们新的发展，我们还需要投入更多时间和精力去维护并开发新的方案。”他补充说，无论从工作量还是成本看，这种方式都不可持续。

Ramaiah 说，公司有“极其庞大”数量的遥测 agent，因为其服务既跑在本地也跑在云上。它还运行了大量用于指标、日志与 Trace 的可观测性后端系统。可观测性团队决定制定新的愿景与策略：更简化、更现代化、面向未来。

而且他们不想为不同类型的遥测使用不同工具，而是思考能否用一套系统同时扩展满足所有需求。“我们想把指标、日志、Trace 统一到一个既能满足当下、也能满足未来需求的可扩展系统中，”他补充道。

团队还想首次在 Profiling 与真实用户监控上做投入。

“Profiling 能帮我们在软件开发生命周期中实现左移（shift left）——这是我们以前从没做过的，”Ramaiah 说。目标是让工程团队能自行引入 Profiling 方案、为应用插桩并采集数据，从而在软件开发生命周期的预生产阶段就能观察应用性能并做出有依据的决策。

至于真实用户监控，考虑到 [Booking.com](http://Booking.com) 是一家互联网公司，这尤其重要。Ramaiah 说，理解客户的体验与情绪非常有价值，而公司原有的 UI 与告警方案“很无聊”且“不直观”。

总的来说，团队想找一个厂商无关、集中、现代、可扩展且成本高效的平台。

## 走向 OpenTelemetry

公司的应用跑在本地与多个公有云上。它还有机器学习平台、Gen AI 平台与数据平台。

Ramaiah 解释说，作为一家技术驱动的旅行公司，[Booking.com](http://Booking.com) 也有大量遥测 agent，包括 Telegraf 与 VictoriaMetrics。此外还有自研方案、成本高昂的 AppDynamic 系统，以及一些开源系统。

“我们运行着世界上最大的 Graphite 实例之一，”他说，“我可以说我们约有 8 亿活跃 series。这真的非常庞大。它们跑在 300 多台裸金属机器上，Graphite 基本上靠这些机器做水平扩展。”

Ramaiah 说，他们被 OpenTelemetry 吸引，是因为它的策略与公司自身策略一致。“它们可互操作、能按 Booking 的需求扩展、也能采集、处理、丰富遥测，然后把数据放进任意后端，这样我们就不会被厂商锁定。”

借助 OpenTelemetry，他们得以停用 AppDynamics——省下大量成本——以及 Thanos。

## 用 Mimir 集中指标

[Booking.com](http://Booking.com) 与 Grafana Labs 紧密合作，重新定义其可观测性策略。Ramaiah 说这是理想的合作关系，因为公司希望与一家原生支持 OpenTelemetry、且有云端产品的厂商合作。

尽管团队曾依赖 Graphite 作为块存储，但它难以扩展。他们决定替换它，把所有指标集中到单一方案：[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)。他们选 Mimir，是因为它也支持块存储，且能让他们在云上水平扩展。

“今天，我们在 Mimir 上存储约 8500 万条指标，”他说，“它们与 OpenTelemetry 原生集成，我们得以摆脱 AppDynamics 以及 Thanos。现在所有指标都进入 Mimir。”

![](https://grafana.com/media/blog/2025/04/booking-com/booking-com-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 统一日志与 Profiling

[Booking.com](http://Booking.com) 的另一个目标是把所有日志统一到一个集中式系统。公司称其拥有 Elasticsearch 上最大的实例之一——约 800+ 台裸金属服务器——并已弃用若干集群。尽管 Elasticsearch 仍用于全文检索能力，[Booking.com](http://Booking.com) 已把可观测性日志切换到由 Grafana Loki 驱动的 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)。与 Mimir 一样，Ramaiah 说吸引他们的是它能水平扩展，且是"为云而生、在云上运行"。

公司已成功引入由 [Grafana Pyroscope](https://grafana.com/oss/pyroscope/?pg=one-platform-for-logs-metrics-traces-profiles-and-opentelemetry-inside-booking-coms-move-to-grafana-cloud&plcmt=in-text) 驱动的 [Grafana Cloud Profiles](https://grafana.com/products/cloud/profiles-for-continuous-profiling/?pg=blog&plcmt=body-txt)。他说它在“确保并为 Booking 所有客户构建高质量软件方面有巨大收益与巨大价值。我们之前也做 RUM（Real User Monitoring），但在某些地方我们是被蒙住眼睛的。”

公司超过 50% 的收入来自移动 app，因此在 Web 与移动端观察端到端客户旅程很重要。Ramaiah 解释说，由此他们得以“把前端可观测性与后端连接起来，从而提供端到端分布式追踪，也能用 RUM 方案度量客户满意度与客户情绪。”

他补充说，他们正与一家 Grafana 合作伙伴一起做移动可观测性，并期待有成功案例，但在 RUM 与 Synthetic 方面“还太早，无法披露任何内容”。

和其它领域一样，[Booking.com](http://Booking.com) 也曾被众多互相冲突的 UI 与告警方案拖累。Ramaiah 说，今天在 UI 方面他们遵循 [Grafana 的“大帐篷”哲学](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx)，因此公司的代码到用户界面——包括告警可视化——现在都是 Grafana UI。

## 经验教训

Shafiee 说，自 2023 年以来，[Booking.com](http://Booking.com) 在让客户接入公司严重依赖 Grafana Labs 产品的 OpenTelemetry pipeline 方面取得了“巨大成功”。

他说他们一直聚焦于 observability as code，以确保尽可能自动化，同时他们在 Profiling 上看到“极大的兴趣”。他们也在评估不同的机器学习方案，以替代沿用多年的自研异常检测服务。

沿途他们学到了很多经验：

**自下而上地制定策略，而不是自上而下。** “我们与团队对齐、与领导层对齐，确保公司愿景与可观测性愿景共存，”Ramaiah 说。

**技术不是最大的障碍——人才是。** 当团队决定用 OpenTelemetry 替换仍能运行、已用了十年的遗留系统时，这在那些一直使用旧系统、被迫改变的人中间造成了不少混乱。Raimaih 解释说，为帮他们适应，“我们诚实、谦逊，但也透明地说：‘当然，技术会被淘汰，但你不会。’”向他们保证他们是有价值的，这很关键；给他们时间消化正在发生的变化，询问他们工作需要什么工具，然后把他们的想法带入新愿景与策略，从而确保对齐。

**允许团队协作。** “说到转型，这不是某一个团队能包办一切的，”Raimaih 说。虽然他们想构建一个可观测性平台，但也希望让工程团队保有自主权。“我们要的是平台，而不是替他们走完端到端旅程，所以需要协作。”同样地，他们必须透明且主动地沟通，并把工作分散到公司各处。他们的做法之一是按具体兴趣设立可观测性 champions。“我们针对所支持的每个垂直领域各建一个小组，然后像一个社区、像一个团队那样协作，为 OpenTelemetry 等开源产品做贡献——我们就是这样看到大规模采用的。”

**理解一切都有成本。** “这个世界上没有免费的东西，包括你使用的开源产品，”Ramaiah 说。他说重要的是看一个产品的总体拥有成本（TCO），知道钱花在哪儿、花了多少——同时也要知道，在新增一个产品时是否有可能弃用某个遗留产品。

**提供学习与教育的机会。** 他们为此做的一件事是办了一场“doc-athon”。他们邀请可观测性团队与所有可观测性 champions 一起翻新可观测性文档，让面向客户与内部团队的内容全部保持最新，进而提升采用率。

**提供支持。** “无论文档多好，你的客户还是会问问题，”Ramaiah 说。除了建立良好的支持流程，他们还设立了事故管理流程并持续收集反馈。

**沟通。** Shafiee 说，他们过去习惯于在 Grafana 里排查自己看到的问题，但过去两年里，他们改进了就技术挑战与 Grafana Labs 团队沟通的方式。“我们学会了更有说服力，”他说，“我们学会了找到正确的沟通渠道来解决问题。”

Raimaih 以一个重要提醒结束了分享：当事情发生时，如果你的可观测性无法帮助回答四个 W——What？Why？Where？When？——“那该换的是可观测性平台与策略，而不是问题本身。”

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意 Booking.com 迁移前后的架构收敛过程：

```
  迁移前（多套并存、大量自研）                  迁移后（统一平台）
  ┌──────────────┐  ┌──────────────┐      ┌───────────────────────────┐
  │ Graphite     │  │ Elasticsearch│      │  OTel Collector pipeline  │
  │ 8 亿 series  │  │ 800+ 裸金属  │      │  （厂商无关、集中式）     │
  │ 300+ 机器    │  │ 多集群       │      └─────────────┬─────────────┘
  └──────────────┘  └──────────────┘                    │
  ┌──────────────┐  ┌──────────────┐                    ▼
  │ AppDynamics  │  │ Thanos       │      ┌───────────────────────────┐
  │ （昂贵）     │  │              │      │ Mimir    ← 8500 万指标    │
  └──────────────┘  └──────────────┘      │ Loki     ← 可观测性日志   │
  ┌──────────────┐  ┌──────────────┐      │ Pyroscope← Profiling      │
  │ Telegraf     │  │ VictoriaMetrics│    │ Faro/RUM ← 端到端用户旅程 │
  │ 自研告警/UI  │  │ 自研异常检测 │      └───────────────────────────┘
  └──────────────┘  └──────────────┘                    │
        ↓ 四套平台 + 各种方案                          ▼
        └──────────────▶ 收敛为 Grafana Cloud（单一 UI）
```

> 💡 **译注**：这个案例最值得抄的不是"换成 Grafana"，而是它的**收口顺序**：先用 OpenTelemetry 把采集层变成厂商无关（这样后端可以逐个替换而不必重做插桩），再把指标迁到 Mimir、日志迁到 Loki、Profiling 迁到 Pyroscope。如果反过来先定后端再改采集，每换一个后端都要重走一遍迁移。

> 💡 **译注**：文中提到的 `active series`（活跃 series）是 Prometheus/Mimir 计费与容量规划的核心口径——指在过去一段时间（Mimir 通常按 10 分钟窗口）内仍有新样本写入的时间序列数量。8 亿活跃 series 意味着需要 300+ 台裸金属机器，这也是为什么他们必须选一个能水平扩展的块存储，而 Graphite 的扩展方式太重。

> 💡 **译注**：`RUM`（Real User Monitoring）与 `Synthetic`（合成监控）是互补的两类前端观测：RUM 采集真实浏览器的真实体验（Faro 属于此类），Synthetic 从固定地点用脚本主动访问（k6/Synthetic Monitoring）。文中说"RUM 方面还太早披露"，但已同时规划两者，这是大型互联网公司的典型组合。

---

## 总结

**关键结论**

- “我们运行着世界上最大的 Graphite 实例之一，”他说，“我可以说我们约有 8 亿活跃 series
- “今天，我们在 Mimir 上存储约 8500 万条指标，”他说，“它们与 OpenTelemetry 原生集成，我们得以摆脱 AppDynamics 以及 Thanos
- 公司超过 50% 的收入来自移动 app，因此在 Web 与移动端观察端到端客户旅程很重要

**行文脉络**

- 多反而更少
- 走向 OpenTelemetry
- 用 Mimir 集中指标
- 统一日志与 Profiling
- 经验教训

*（本段由正文结构与核心要点自动整理。）*
