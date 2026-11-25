# 从多行查询到无代码排查：在用户所处的位置上服务他们

> 原文标题：From multi-line queries to no-code investigations: meeting Grafana users where they are
> 原文链接：https://grafana.com/blog/from-multi-line-queries-to-no-code-investigations-meeting-grafana-users-where-they-are/
> 发布日期：2024-10-23

---


## 核心要点

- ery builder，两年多前在 Grafana 9 中发布
- 有些人抬手就能甩出一段 50 行的 PromQL，里面还娴熟地用了 group_left、label_replace 这样的函数
- 虽然 Grafana Cloud 用户自 2023 年 8 月 Grafana Cloud Profiles 首次发布以来就能用上无查询 UI，我们过去几个月仍做了大量改动
- 看最上层最左的面板，我能轻易看出所有报错 span 都指向同一个 product ID（OLJCESPC72）
- 上个月，这段旅程迎来了迄今最大的里程碑：为可观测性的四大支柱——metrics、logs、traces、profiles——全部发布了无查询（queryless）的遥测探索体验

## 导读

ery builder，两年多前在 Grafana 9 中发布；有些人抬手就能甩出一段 50 行的 PromQL，里面还娴熟地用了 group_left、label_replace 这样的函数；虽然 Grafana Cloud 用户自 2023 年 8 月 Grafana Cloud Profiles 首次发布以来就能用上无查询 UI，我们过去几个月仍做了大量改动。全文分 3 个小节展开。

---

> 说明：自 2025 年 2 月 20 日起，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

说到可观测性，不同人的熟练程度差别很大。有些人抬手就能甩出一段 50 行的 PromQL，里面还娴熟地用了 `group_left`、`label_replace` 这样的函数。另一些人则只比「敲个指标名然后点 Run query」多走了没几步。

但无论经验水平如何，他们要的东西都一样：用上自己正在采集的海量遥测数据，让软件保持运行，最终为终端用户交付价值。

我们长期服务于专家与早期采用者群体，但随着越来越多组织拥抱可观测性，我们感到有必要演进我们的 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标），以服务更广泛的用户。我们最早的一次尝试是做出 Prometheus query builder，[两年多前在 Grafana 9 中发布](https://grafana.com/blog/2022/07/18/new-in-grafana-9-the-prometheus-query-builder-makes-writing-promql-queries-easier/?pg=from-multi-line-queries-to-no-code-investigations-meeting-grafana-users-where-they-are&plcmt=in-text)。

此后我们做了无数改进，让可观测性栈对经验有限的人更友好。上个月，这段旅程迎来了迄今最大的里程碑：为可观测性的四大支柱——metrics、logs、traces、profiles——全部发布了无查询（queryless）的遥测探索体验。

我们把这些称作 Explore apps。本文会展示它们如何帮我们在用户所处的位置上服务他们，让每个人——从新手到专家——都能从遥测数据中获得价值，充分释放可观测性的潜力。

## 遥测排查的完整光谱

随着四大支柱的 Explore apps 全部发布，用户现在可以在 Grafana 中从三种不同方式里选择，从存放在 Prometheus（或 Mimir）、Loki、Tempo、Pyroscope 中的遥测数据里获得洞察。

**写代码。** PromQL、LogQL、TraceQL 这类查询语言极其强大。熟练的用户能写出查询，回答关于系统状态极其具体、极其复杂的问题。但上手可能很难，因为初始体验就是一个空文本框加一个闪烁的光标。

**低代码。**[Builder 模式](https://grafana.com/docs/grafana/latest/datasources/prometheus/query-editor/?pg=blog&plcmt=body-txt#builder-mode)更接近可视化编程体验。对经验有限但又好奇想学的人来说，这是学习查询语言的好方式。它让你通过点选把各种操作串起来，并提供护栏来避免常见错误（它不会让你在 `rate()` 之前套 `sum()`！）。

**无代码。** 这正是 Explore apps 发光的地方。打开这些 UI，你完全看不到任何查询语言。取而代之，你会直接进入已经画好图表的界面。从这里，你可以一路点下去，添加更多过滤条件、按感兴趣的属性 group by。

选哪一种完全由你决定！我们发现 Explore apps 那种「拿起来就能用」的无代码体验对新用户特别有吸引力。但就连我们内部一些更资深的开发者也在转向 Explore apps，因为他们发现对于需要频繁询问的许多问题，这是一种更快的回答方式。

## 细看 Explore apps

让开发者去学可观测性查询语言，是采用可观测性最大的障碍之一。开发者想要可观测性带来的好处，但不想为了得到这些好处去学一门全新语言。他们很忙，还有很多别的事要做（比如写新功能！）。

这同样也是切换可观测性工具的巨大障碍。可观测性团队可能对某个新数据库的功能组合很兴奋，但一想到要让整个研发组织学一门新查询语言才能用上它，就头皮发麻。

有了 Explore apps，我们消除了对查询语言知识的任何要求，任何人立刻就能一头扎进去，开始理解自己软件系统与基础设施的健康状况。

### Explore Metrics 与 Explore Logs

我们在今年早些时候发布了 [Explore Metrics](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/metrics/?pg=blog&plcmt=body-txt) 与 [Explore Logs](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/logs/?pg=blog&plcmt=body-txt)。它们让你无需写任何 PromQL 或 LogQL，就能浏览存放在 Prometheus 或任何 Prometheus 兼容后端（例如 Grafana Mimir，通过 Explore Metrics）以及 Grafana Loki（通过 Explore Logs）中的数据。

此后我们看到了大量热情与采用，[上个月我们把它们提升为](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=blog&plcmt=body-txt) Generally Available 状态，覆盖我们所有部署形态：Grafana Cloud、Grafana Enterprise 与 Grafana 开源版。

转向 GA 伴随了一些值得注意的更新。例如我们改进了 Explore Metrics 里的「Related metrics」区块，让按常见指标名前缀过滤更容易。

在 Explore Logs 中，我们增加了能力，可以在「Fields」标签页里自动可视化存放在 Loki [structured metadata](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt) 中的属性。这对使用 OpenTelemetry 日志的人尤其有用，因为某些 OTel 属性[更适合存在 structured metadata 里而不是放进索引](https://grafana.com/docs/loki/latest/send-data/otel/?pg=blog&plcmt=body-txt#format-considerations)。

我们还调整了 Explore Logs 的模式检测功能，能快速浮出你日志行中最常见的模式，并让你看到哪些模式在出现频率上变化最显著。

未来几个月我们还会做更多升级。在 Explore Metrics 中，我们会支持更高分辨率的原生直方图（native histogram），并升级处理 OTel 格式指标的体验。在 Explore Logs 中，我们正在为日志量随时间的图表和日志行面板都加上流式支持，让你少等结果。

### Explore Traces 与 Explore Profiles

继 Explore Metrics 与 Explore Logs 成功之后，我们把同样的体验延伸到可观测性的所有支柱。[Explore Traces](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/traces/?pg=blog&plcmt=body-txt) 与 [Explore Profiles](https://grafana.com/docs/grafana-cloud/visualizations/simplified-exploration/profiles/?pg=blog&plcmt=body-txt) 现已在 Grafana Cloud、Grafana Enterprise 与 Grafana OSS 中进入 Public Preview。

Explore apps 套件的这两个新成员，把同样的无查询导航带到了 trace 与 profile，让用户能快速判断哪里出了问题。对这两种信号来说这尤其有价值，因为据我们的经验，普通工程师对它们的使用远不如日志与指标熟悉。因此，他们从直观的点选式 UI 中获益会格外明显。

例如 Explore Traces 的落地页会把直接你带进一个熟悉的 RED 方法视图，展示所有收到的 trace 的请求率、错误率与延迟。在「Breakdown」标签页里，它把同样的量按服务分组，于是你能看到各服务之间的差异。

Explore Traces 最令人兴奋的部分之一是「Comparison」标签页。它让你把一组关注的 span 与一组基准 span，按属性逐项对比。你可以快速扫一眼页面，挑出在基准集与选定集之间差异最大的属性。这是个宝贵的调试工具，因为你常常要回答的是「慢 span 和/或报错 span 与正常 span 之间有什么不同？」

以下面这张截图为例。在这个例子里，「selection」span 是过去五分钟内 `productcatalogservice` 所有报错的 span，而「baseline」span 是同一服务在同一时间段内所有未报错的 span。

一眼就能看到「selection」与「baseline」在这些 span 所有属性上的对比，例如「[product.id](http://product.id)」、「instrumentation.version」、「deployment.environment」。更妙的是，差异最大的属性会排在最前面。看最上层最左的面板，我能轻易看出所有报错 span 都指向同一个 product ID（`OLJCESPC72`）。这在调试过程中是极有价值的信息——它让我知道错误局限在某个特定 product ID 上，而其他所有 product ID 看起来都表现正常。

Explore Profiles 把同样的无查询 UI 带到了 Grafana Pyroscope 中存放的 profile 上。Pyroscope 是我们开源、高可扩展的分布式 profiling 数据库。虽然 Grafana Cloud 用户自 2023 年 8 月 Grafana Cloud Profiles 首次发布以来就能用上无查询 UI，我们过去几个月仍做了大量改动。首先，我们重构了落地页，提供以服务为中心的视图，与 Explore Logs、Explore Traces 的设计保持一致。

在此基础上，我们让你能轻松钻取到某个服务可用的 profile 类型（例如 CPU、内存）与标签（例如 region、service_version、namespace）。你也可以直接跳到火焰图（flame graph），借助我们的 [Flame graph AI](https://grafana.com/docs/grafana-cloud/monitor-applications/profiles/flamegraph-ai/?pg=blog&plcmt=body-txt) 快速读懂它。

最后，我们把它也提供给了开源 Pyroscope 社区，因此所有 Explore apps 现在都同时覆盖我们的 Cloud、Enterprise 与开源版本。

下图示意「同一份数据、三种使用姿势」的关系：

```
                 ┌───────────────────────────────┐
                 │ 同一份后端数据                  │
                 │  Mimir / Loki / Tempo /        │
                 │  Pyroscope                     │
                 └───────────────┬───────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        ▼                        ▼                        ▼
  ┌───────────┐           ┌────────────┐          ┌──────────────┐
  │ 写代码     │           │ 低代码      │          │ 无代码        │
  │ PromQL    │           │ Builder    │          │ Explore apps │
  │ LogQL     │           │ 模式        │          │              │
  │ TraceQL   │           │            │          │              │
  ├───────────┤           ├────────────┤          ├──────────────┤
  │ 空文本框   │           │ 点选拼操作  │          │ 落地页已填好  │
  │ 完全自由   │           │ 有护栏      │          │ 过滤+groupby  │
  │ 精度最高   │           │ 适合学习    │          │ 适合入门      │
  └───────────┘           └────────────┘          └──────────────┘
        │                        │                        │
        └────────────────────────┴────────────────────────┘
                                 ▼
                     同一批用户，不同经验层次
```

## 下一步

未来几个月我们会努力测试并吸收你们的反馈，把 Explore Traces 与 Explore Profiles 推进到可以提升为 General Availability 的程度。到那时，四个 app 就都处于 GA 状态了。

但对我们来说，GA 只是旅程的起点！我们知道还有很多可以做的事，来改进浏览遥测数据的体验，帮你更快地从噪声里捞出信号。

有反馈或想法想帮我们走到那一步？来我们的 community Slack 说说，或者在 GitHub 上开 issue（[Explore Metrics](https://github.com/grafana/grafana)、[Explore Logs](https://github.com/grafana/explore-logs)、[Explore Traces](https://github.com/grafana/explore-traces)、[Explore Profiles](https://github.com/grafana/explore-profiles)）。

> 💡 **译注**：文中「fall to / drops you into」这类说法体现的是产品设计取向的转变：从「给专家一把更快的刀」变成「让非专家不必拿刀」。值得留意的是三者并非替代关系——PromQL 依然是最精确的表达方式，Explore apps 的价值在于把「我要先理解数据模型才能提问」这道门槛拆掉了。文中提到的 `group_left` 是 PromQL 的向量匹配修饰符，用于「多对一」关联两张表的标签；`label_replace` 则用来在查询期动态改写标签值。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手持续 profiling、指标、日志、trace 与仪表盘的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- ery builder，两年多前在 Grafana 9 中发布
- 有些人抬手就能甩出一段 50 行的 PromQL，里面还娴熟地用了 group_left、label_replace 这样的函数
- 虽然 Grafana Cloud 用户自 2023 年 8 月 Grafana Cloud Profiles 首次发布以来就能用上无查询 UI，我们过去几个月仍做了大量改动

**行文脉络**

- 遥测排查的完整光谱
- 细看 Explore apps
- 下一步

*（本段由正文结构与核心要点自动整理。）*
