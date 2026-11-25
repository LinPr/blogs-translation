# 连接 Alloy 与 OpenTelemetry：OTel engine 现已进入公开预览

> 原文标题：Bridging Alloy and OpenTelemetry: the OTel engine is now in Public Preview
> 原文链接：https://grafana.com/blog/bridging-alloy-and-opentelemetry-the-otel-engine-is-now-in-public-preview/
> 发布日期：2026-11-03

---


## 核心要点

- 可扩展的吞吐。 慢 stage 不再阻塞整条 pipeline，所以给 Alloy 更多 CPU 真的能换来更多吞吐
- 默认 engine 也没有停滞
- 更小的足迹。 尽可能压缩内存中与磁盘上的数据量，以应对高规模环境并让重启延迟最小化
- 从断点继续。 Alloy 重启时正在传输中的数据仍应被发送出去
- 没有静默的空洞。 一个文件的位置只有在它的行被投递之后才推进，并且 Alloy 在关闭时会排空正在处理中的日志，而不是丢弃它们

## 导读

把目光放到 Cloud Provider Observability 之外，[OpenTelemetry Collector Prometheus Distro](https://github.com/open-telemetry/opentelemetry-collector-releases/tree/main/distributions/otelcol-prometheus) 是一个官方的实验性 collector 发行版，它以 OpenTelemetry receiver 的形式打包了可嵌入的 Prometheus exporter，包括 blackbox、Postgres、带 stackdriver exporter 的 Google Cloud Monitoring，以及通过 yet-another-cloudwatch exporter 的 CloudWatch。这些 receiver 位于 [prometheus-opentelemetry-collector](https://github.com/prometheus/prometheus-opentelemetry-collector) 中——如果你更愿意用 OpenTelemetry Collector Builder（OCB）自己构建的话。随着它们在 OpenTelemetry 稳定性模型中推进，我们会考虑把它们加入 OTel engine。（全文分 1 个小节展开。）

---

## 展望未来

### OTel engine

既然 OTel engine 已进入公开预览，接下来要做的是什么？确保你能正确地调试你的 collector 排在列表前列。在默认 engine 中，support bundle 是这方面的一个关键功能——向 `/-/support` 发一个请求，就能把你的配置、日志、内部指标、运行时 flag 与 pprof profile 打包成一个文件，你可以在分享它之前先自己检查。OTel engine 今天还没有对等的能力，所以我们正在构建一个 OTel 原生的 extension 来对齐它。这方面的更多更新敬请期待！

我们也想听听是什么把你拉回默认 engine——通过 Alloy engine extension。这个 extension 是作为逃生舱口存在的，但我们计划把这些部分拆出来变成原生的 collector 组件，就像我们已经在 Prometheus exporter 上开始做的那样。如果你用过这个 extension，或者因为缺了某个东西而暂时不用 OTel engine，[告诉我们那是什么](https://github.com/grafana/alloy/issues/new?template=feature_request.yam)。

### 默认 engine

默认 engine 也没有停滞。前方的大部分工作都围绕一件事：**确保你的数据总能送达，即使下游某处正过着糟糕的一天**。

**Prometheus：更好的 Remote Write**

今天 `prometheus.remote_write` 正是当你的后端挂掉时让指标不至于消失的那个东西，而为改进它有很多工作在进行：

- **更小的足迹。** 尽可能压缩内存中与磁盘上的数据量，以应对高规模环境并让重启延迟最小化。
- **从断点继续。** Alloy 重启时正在传输中的数据仍应被发送出去。
- **Remote Write 2.0。** 当我们把自己的内部 Prometheus 负载迁到它上面时，那部分遥测的出口成本[下降了一半以上](https://grafana.com/blog/how-prometheus-remote-write-v2-can-help-cut-network-egress-costs-by-as-much-as-50-/?pg=bridging-alloy-and-opentelemetry-the-otel-engine-is-now-in-public-preview&plcmt=in-text)。你今天就可以在 `prometheus.remote_write` 中把它作为实验性功能试用，我们也在帮助推动它在上游走向稳定。

因为 `prometheus.remote_write` 构建在上游 Prometheus 之上，这项工作很多发生在上游，所以它惠及整个 Prometheus 生态，而不只是 Alloy。

**Loki：能感知失败的 pipeline**

Alloy 的日志 pipeline 仍在使用一套继承自 Promtail 的设计，组件之间传递日志，却没有任何方式回报投递是否成功。这正是你可能遇到过的大多数粗糙边缘背后的原因：Alloy 关闭时日志丢失、某个慢 stage 阻塞了它后面的一切、文件位置在一行真正被发送之前就已推进。我们正在重建这条 pipeline，让成功与失败能够回流到源头：

- **没有静默的空洞。** 一个文件的位置只有在它的行被投递之后才推进，并且 Alloy 在关闭时会排空正在处理中的日志，而不是丢弃它们。
- **可扩展的吞吐。** 慢 stage 不再阻塞整条 pipeline，所以给 Alloy 更多 CPU 真的能换来更多吞吐。
- **可信赖的 WAL。** 我们正在处理已知问题，把 `loki.write` 的 WAL 推向正式可用，让日志能在故障或重启后从磁盘幸存。

两个 engine 都由运行它们的人的反馈塑造，所以告诉我们你希望我们接下来聚焦什么。在 Alloy 的 [repo](https://github.com/grafana/alloy/issues) 开一个 issue，或者来 Grafana Community Slack 的 [#alloy](https://grafana.slack.com/archives/C01050C3D8F) 找我们。

下图示意 Alloy 的两套 engine 与它们在本文中的重点：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ Alloy（Grafana 的 collector 发行版）                         │
   │                                                              │
   │  ┌────────────────────────┐   ┌────────────────────────────┐ │
   │  │ OTel engine            │   │ 默认 engine                │ │
   │  │ 公开预览中             │   │ （原生组件）               │ │
   │  ├────────────────────────┤   ├────────────────────────────┤ │
   │  │ 用 OTel Collector 的   │   │ · support bundle 已有      │ │
   │  │ 配置/组件模型          │   │   GET /-/support → 一包    │ │
   │  │                        │   │   配置+日志+内部指标+flag  │ │
   │  │ 缺：support bundle     │   │   +pprof profile           │ │
   │  │ → 正在建 OTel 原生    │   │ · Alloy engine extension   │ │
   │  │   extension 来补齐     │   │   是逃生舱口，后续把其中   │ │
   │  │                        │   │   能力拆成原生组件         │ │
   │  │ 可望加入：Prometheus   │   │                            │ │
   │  │ Distro 的 receiver     │   │ 重点：数据总能送达         │ │
   │  │ （blackbox / Postgres  │   │  · prometheus.remote_write │ │
   │  │  / GCM / CloudWatch）  │   │  · Loki 日志 pipeline 重建 │ │
   │  └────────────────────────┘   └────────────────────────────┘ │
   └──────────────────────────────────────────────────────────────┘

   Loki pipeline 重建（继承 Promtail 的缺陷 → 修复方向）
   ┌──────────────────────────────────────────────────────────────┐
   │ 旧：组件传日志，无法回报投递结果                             │
   │   ✗ 关闭时日志丢失                                           │
   │   ✗ 慢 stage 阻塞后面全部                                    │
   │   ✗ 文件位置在发送前就推进                                   │
   ├──────────────────────────────────────────────────────────────┤
   │ 新：成功/失败回流到源头                                      │
   │   ✓ 位置仅在该行投递后推进；关闭时排空在途日志               │
   │   ✓ 慢 stage 不再阻塞整条 pipeline（加 CPU → 加吞吐）        │
   │   ✓ loki.write WAL 走向 GA（重启/故障后从磁盘幸存）          │
   └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇文章信息量集中在两处，都值得细看。① **两套 engine 的关系是这篇的隐含主线**。Alloy 有"默认 engine"（Alloy 自己的组件化配置模型）和"OTel engine"（采用 OTel Collector 的组件模型）。后者的价值在于**通用性**：如果你已经在用 OTel Collector 的配置与生态（各种 receiver/exporter、OTTL、标准 SemConv），用 OTel engine 能直接复用，不必改写。但 OTel engine 缺一些 Alloy 默认 engine 的运维便利，其中 **support bundle** 是最重要的一个。② **support bundle 为什么这么关键**？在 collector 出问题时（数据不流动、内存暴涨、吞吐下降），排查需要的信息往往是分散的：配置是什么样、日志里有什么、内部指标显示队列是否积压、运行时的 GC 参数、goroutine 是否泄漏。手工收集这些需要登录主机、知道去哪里找、并且清楚哪些信息敏感不能外发。`GET /-/support` 把这五类信息**一次打包成一个文件**，而且明确说"**你可以在分享它之前先自己检查**"——这句是对敏感信息的尊重，也是企业能放心把支持包发给厂商的前提。一个 collector 没有这个能力，等于出事时缺少最基本的取证手段。所以 OTel engine 优先补它是对的。③ **"Alloy engine extension 是逃生舱口（escape hatch）"** 这个说法很诚实，也说明了产品策略。逃生舱口意味着：OTel engine 有缺口时，你可以临时回到默认 engine 用某个能力。但长期目标是**把那些能力拆成原生组件**，让用户不必在两种 engine 之间来回跳。这是典型的"先提供过渡方案，再逐步消除差异"路径。他们主动征集"你因为缺了什么而不用 OTel engine"，说明在按真实需求排优先级。④ **Remote Write 2.0 的成本数字值得留意**：迁到 RW2 后"出口成本下降一半以上"。原因在协议层面：RW2 支持 **symbol table**（重复的 label 名/值只发一次，后续用索引引用），并减少了冗余编码，所以同样的数据量网络字节数大幅下降。对云上用户来说，跨可用区/跨区域的流量是按字节计费的，所以这直接是账单的节省。⑤ **Loki pipeline 的三个缺陷描述得非常具体**，几乎可以当作"如何评估日志采集器可靠性"的检查清单：**（a）关闭时丢日志**——意味着滚动发布/K8s 驱逐时会丢数据，因为 Pod 收到 SIGTERM 后采集器直接退出，缓冲区里没发完的日志就没了；**（b）慢 stage 阻塞全链路**——说明 pipeline 是同步串行的，没有背压隔离，一个正则写得很糟的 stage 会拖垮所有日志流；**（c）文件位置在投递前推进**——这是最阴险的一个，因为它在崩溃后会**永久丢失**那些行（位置已经记录了"读到这里"，重启后从这里继续，中间没发出的就再也不会读）。修复方向正好对应：位置随投递推进 + 关闭时排空（解决 a、c）、stage 解耦（解决 b）。⑥ **"因为 prometheus.remote_write 构建在上游 Prometheus 之上，这项工作很多发生在上游"** —— 这是一条判断开源项目健康度的好信号。当一个厂商的改进**回馈到上游**而不是只在自己的 fork 里做，说明它的利益与生态一致；反过来说，如果所有优化都只在自己发行版里，那就是在制造锁定。文中还提到在"帮助推动 Remote Write 2.0 在上游走向 stable"，同样是回馈姿态。

---

## 总结

**关键结论**

- 可扩展的吞吐。 慢 stage 不再阻塞整条 pipeline，所以给 Alloy 更多 CPU 真的能换来更多吞吐
- 默认 engine 也没有停滞
- 更小的足迹。 尽可能压缩内存中与磁盘上的数据量，以应对高规模环境并让重启延迟最小化

**行文脉络**

- 展望未来

*（本段由正文结构与核心要点自动整理。）*
