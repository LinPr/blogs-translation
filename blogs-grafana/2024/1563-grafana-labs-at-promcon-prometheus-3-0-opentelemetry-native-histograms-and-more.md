# Grafana Labs 在 PromCon：Prometheus 3.0、OpenTelemetry、原生直方图等更多内容！

> 原文标题：Grafana Labs at PromCon: Prometheus 3.0, OpenTelemetry, native histograms, and more!
> 原文链接：https://grafana.com/blog/grafana-labs-at-promcon-prometheus-3-0-opentelemetry-native-histograms-and-more/
> 发布日期：2024-08-31

---


## 核心要点

- 根据我们最新的可观测性调研，89% 的受访者正在投入 Prometheus，57% 的人表示其使用量逐年上升
- 在这场演讲中，Grafana Labs 资深软件工程师 Owen Williams 概述 Prometheus 中指标名与标签名 UTF-8 支持的设计与实现
- 如果你还没报名，现在正是最好时机，因为会议组织者给了我们一个 5% 折扣：使用优惠码 PROMCON24BMU 注册参会
- 次发布——Prometheus 3.0——做最后的准备，也迫不及待想分享我们与社区一直在努力打造的所有新特性
- PromCon EU 2024 将于 9 月 11 日（周三）与 9 月 12 日（周四）在柏林举行

## 导读

PromCon 就在眼前，我们期待在会上见到你！我们正在为 Prometheus 过去五年来最大的一次发布——Prometheus 3.0——做最后的准备，也迫不及待想分享我们与社区一直在努力打造的所有新特性。（全文分 2 个小节展开。）

---

[PromCon EU 2024](https://promcon.io/2024-berlin/) 将于 9 月 11 日（周三）与 9 月 12 日（周四）在柏林举行。这是这届由维护者主导的会议的第九届，它汇聚了来自世界各地的 Prometheus 用户与开发者。

多年来，Grafana Labs 以多种方式支持 Prometheus 项目，我们一直雇有最多的 Prometheus 维护者、赞助了最多的特性开发工作，例如推动 OpenTelemetry 兼容性、原生直方图（native histograms）、remote write 2.0 以及其他重要的 3.0 特性。我们也是今年 PromCon 的钻石赞助商。

Prometheus 在我们的社区中依然是一个关键话题。根据我们最新的[可观测性调研](https://grafana.com/observability-survey/?pg=grafana-labs-at-promcon-prometheus-3-0-opentelemetry-native-histograms-and-more&plcmt=in-text)，89% 的受访者正在投入 Prometheus，57% 的人表示其使用量逐年上升。

Grafana Labs 今年在 PromCon 的存在感相当强，Grafanista 们将参与八场演讲（详见下文）。我们还将在展区设一个展位，你可以与我们的专家交流，解答你关于 Prometheus 或 Grafana 的任何问题，欢迎在这两天活动期间随时过来。我们还带来了一台由 Prometheus、Grafana Loki 与 Grafana 监控的 3D 打印机，为你打印各种各样的小玩意儿（指尖硬币、钥匙扣、购物车代币与耳环）带回家！

## 值得参加的演讲

以下是 Grafanista 主讲的 PromCon 演讲列表。

### [Prometheus 3.0 的 OpenTelemetry 实战](https://promcon.io/2024-berlin/talks/practical-opentelemetry-with-prometheus-30/)

*周三 9:45（均为当地时间）*

Grafana Labs 资深软件工程师、Prometheus 维护者 Arve Knudsen 与 Jesús Vázquez 主讲本场，内容涵盖为让 Prometheus 3.0 成为优秀的 OpenTelemetry（OTel）指标存储所做的工作。他们会谈到新特性以及上手所需的条件。

### [解锁成本节省与新可能性：Prometheus remote write 2.0 指南](https://promcon.io/2024-berlin/talks/unlocking-cost-savings--new-possibilities-your-guide-to-prometheus-remote-write-20/)

*周三 10:15*

来了解下一代 Prometheus remote write——这个流行的协议用于把 Prometheus 指标从 Prometheus 或任何其他指标来源发送到兼容的远程存储端点。RW 2.0 的共同作者、Grafana Labs 资深软件工程师 Alex Greenbank 与 Google 资深软件工程师 Bartek Płotka 将谈到这次发布如何增加更多功能、把出网（egress）成本最多降低 60%，同时保持易于实现的无状态设计。

### [为什么不只用点？Prometheus 3.0 的 UTF-8 支持](https://promcon.io/2024-berlin/talks/why-not-just-dots-utf8-support-in-prometheus-30/)

*周三 11:15*

在这场演讲中，Grafana Labs 资深软件工程师 Owen Williams 概述 Prometheus 中指标名与标签名 UTF-8 支持的设计与实现。他会讨论设计背后的思路，并演示 Prometheus 如何保持与旧系统的兼容性，以及将如何支持指标名迁移。

### [深入一条 PromQL 查询：理解其运行机制](https://promcon.io/2024-berlin/talks/inside-a-promql-query-understanding-the-mechanics/)

*周四 9:15*

和 Grafana Labs 杰出工程师（Distinguished Engineer）Bryan Boreham 一起深入 Prometheus 内部。追踪数据从源头到最终抵达 API 的流动过程，让你更好地理解查询效率。Bryan 也会介绍近期显著提升 Prometheus 查询性能的优化。

### [Prometheus 中元数据的未来：改善存储与可用性](https://promcon.io/2024-berlin/talks/the-future-of-metadata-in-prometheus-enhancing-storage-and-usability/)

*周四 11:15*

Arve 第二次登上 PromCon，不过这次他与 Grafana Labs 资深软件工程师 Ganesh Vernekar 搭档。两人将讨论 Prometheus 中元数据不断演进的面貌，以及那些需要更健壮管理系统的用例。他们会分享对持久化元数据存储的初步设计考虑，以应对这些需求。他们还会谈到预期收益，并邀请社区参与塑造 Prometheus 元数据的未来。

### [用 PromQL 做大规模实用异常检测](https://promcon.io/2024-berlin/talks/practical-anomaly-detection-at-scale-with-promql/)

*周四 13:15*

我们在 Grafana Labs 构建了一套可扩展的异常检测系统来辅助调试，它帮我们避免在日常或每周规律性尖峰期间产生吵闹的告警。在这场演讲中，Grafana Labs 首席工程师 Jorge Creixell 与 Grafana Labs 工程副总裁、Asserts 创始人 Manoj Acharya 将讨论我们为什么选择采用这套系统，并且我们将开源这个只用 PromQL 检测异常的框架。

### [在 Prometheus 中实现乱序原生直方图](https://promcon.io/2024-berlin/talks/implementing-outoforder-native-histograms-in-prometheus/)

*周四 14:15*

和 Grafana Labs 资深软件工程师 Carrie Edwards 与 Fiona Liao 一起，聊聊她们对 Prometheus 的第一项实质性贡献——支持原生直方图的乱序摄入（out-of-order ingestion）。她们会谈到实现这一点所需的 TSDB 变更与挑战。她们还会分享自己是如何熟悉 TSDB 的，并希望能鼓励更多人参与贡献 Prometheus。

### [你见过最怪的 PromQL：用于报表、分析与商业智能的 PromQL](https://promcon.io/2024-berlin/talks/the-weirdest-promql-youll-ever-see-promql-for-reporting-analytics-and-business-intelligence/)

*周四 15:45*

和 Grafana Labs 资深软件工程师 Sam Jewell 一起踏上旅程，讨论在用 PromQL 查询时可以控制时间维度的所有方式。你将学会如何直接从 Prometheus 查询按日、按周或按月的数据，从而发现更长期的趋势或增长率，并与来自其他数据源的数据做对比，用于关联分析或审计。

## PromCon 见！

我们迫不及待想在今年的会议上见到大家。再次提醒，如果你赶不上这些演讲，也欢迎随时来我们的展位。如果你还没报名，现在正是最好时机，因为会议组织者给了我们一个 5% 折扣：使用优惠码 PROMCON24BMU [注册](https://promcon.io/2024-berlin/register/)参会。

如果你无法亲临现场，也可以观看会议[第一](https://www.youtube.com/watch?v=drSSR8RE2jM)天与[第二](https://www.youtube.com/watch?v=7lKvlGqOkL4)天的直播。

*想找更多与 Grafana Labs 互动的方式？查看我们的* *[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)* *，了解即将举行的线下与线上活动。*

下图示意 PromCon EU 2024 的日程与 Grafana Labs 的参与点：

```
  PromCon EU 2024 · 柏林 · 9/11(周三) - 9/12(周四)

  ┌───────────────────────────────────────────────────────────────┐
  │  周三 9/11                                                    │
  ├───────────────────────────────────────────────────────────────┤
  │  09:45  Practical OpenTelemetry with Prometheus 3.0           │
  │         Arve Knudsen + Jesús Vázquez                          │
  │         → 让 Prometheus 3.0 成为优秀的 OTel 指标存储          │
  │  10:15  Prometheus remote write 2.0 指南                      │
  │         Alex Greenbank + Bartek Płotka                        │
  │         → 功能更多 / 出网成本 ↓60% / 无状态设计               │
  │  11:15  Why not just dots? UTF-8 支持                         │
  │         Owen Williams                                         │
  │         → 指标名与标签名 UTF-8 + 向后兼容 + 迁移              │
  └───────────────────────────────────────────────────────────────┘
  ┌───────────────────────────────────────────────────────────────┐
  │  周四 9/12                                                    │
  ├───────────────────────────────────────────────────────────────┤
  │  09:15  Inside a PromQL query                                 │
  │         Bryan Boreham                                         │
  │         → 数据流：源头 → TSDB → API，查询效率优化             │
  │  11:15  The future of metadata in Prometheus                  │
  │         Arve Knudsen + Ganesh Vernekar                        │
  │         → 持久化元数据存储的初步设计                          │
  │  13:15  Practical anomaly detection at scale with PromQL      │
  │         Jorge Creixell + Manoj Acharya                        │
  │         → 抑制日常/每周规律尖峰的噪音告警，框架将开源         │
  │  14:15  Out-of-order native histograms                        │
  │         Carrie Edwards + Fiona Liao                           │
  │         → TSDB 改动点与挑战                                   │
  │  15:45  The weirdest PromQL you'll ever see                   │
  │         Sam Jewell                                            │
  │         → 按日/周/月查询，看长期趋势与增长率                  │
  └───────────────────────────────────────────────────────────────┘
                              │
                              ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  展区（Expo Hall）                                            │
  │    · Grafana Labs 展位：Prometheus / Grafana 问题答疑         │
  │    · 3D 打印机 ← 由 Prometheus + Loki + Grafana 监控          │
  │    · 钻石赞助商（Diamond Sponsor）                            │
  └───────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：文中几处技术点值得展开。**native histograms（原生直方图）** 是 Prometheus 里把直方图作为一等类型存储的机制，桶边界由采集端确定且可动态扩展，比传统 `_bucket` 序列更省空间、也便于跨实例合并；「乱序（out-of-order）」指的是时间戳早于已写入最新样本的数据，长期不被 TSDB 接受，支持它需要改动 TSDB 的内存与磁盘结构，所以被 Fiona 和 Carrie 称为「第一项实质性贡献」。**remote write 2.0** 的关键改进是支持原生直方图、metadata、symbol 表等，同时把字符串用符号表去重，从而显著压缩体积——文中说的「出网成本最多降 60%」正是来自这里。另外 **UTF-8 支持** 解决的是长期痛点：指标名原本只允许 `[a-zA-Z0-9_:]`，导致从 OTel 或其它系统带入的带点号、带连字符的名字必须改写，这就是演讲标题「为什么不只用点？」的由来。

---

## 总结

**关键结论**

- 根据我们最新的可观测性调研，89% 的受访者正在投入 Prometheus，57% 的人表示其使用量逐年上升
- 在这场演讲中，Grafana Labs 资深软件工程师 Owen Williams 概述 Prometheus 中指标名与标签名 UTF-8 支持的设计与实现
- 如果你还没报名，现在正是最好时机，因为会议组织者给了我们一个 5% 折扣：使用优惠码 PROMCON24BMU 注册参会

**行文脉络**

- 值得参加的演讲
- PromCon 见！

*（本段由正文结构与核心要点自动整理。）*
