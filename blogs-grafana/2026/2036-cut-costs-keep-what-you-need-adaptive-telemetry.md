# 用 Adaptive Telemetry 打断数据量与可观测性账单之间的关联

> 原文标题：Break the link between data volume and your observability bill with Adaptive Telemetry
> 原文链接：https://grafana.com/blog/cut-costs-keep-what-you-need-adaptive-telemetry/
> 发布日期：2026-10-20

---


## 核心要点

- 基于模式的建议仍会在 Grafana Cloud 中针对所有保留的内容运行
- 把它们合起来用，你就能显著削减 trace 量，而不必担心自己砍掉了需要的东西
- Volumetric 与 diversity 采样，以及查询被丢弃的 trace 的能力，现在都已正式可用
- Logs 增长得很快，而你存储的内容中有很多从未被看过
- Adaptive Logs 已经在找出没人查询的日志模式，并在写入时把它们修剪掉

## 导读

基于模式的建议仍会在 Grafana Cloud 中针对所有保留的内容运行；把它们合起来用，你就能显著削减 trace 量，而不必担心自己砍掉了需要的东西；Volumetric 与 diversity 采样，以及查询被丢弃的 trace 的能力，现在都已正式可用。全文分 1 个小节展开。

---

### 激进采样，同时仍能取回你需要的那条确切 trace

**查询被 Adaptive Traces 丢弃的 trace** 的能力是你的安全网。Adaptive Traces 让每一条被丢弃的 trace 在摄入后 24 小时内仍可按 trace ID 查询。如果你从一行日志、一个支持工单或一个测试框架里拿到了 trace ID，即使 Adaptive Traces 把它丢掉了，你也能取回那条特定的 trace。被丢弃的 trace 不会出现在搜索或聚合中，所以这是一次查询（lookup），而不是"对你想要搜索的那些 trace 做采样"的替代品。正是这一点让你能带着信心激进采样。

把它们合起来用，你就能显著削减 trace 量，而不必担心自己砍掉了需要的东西。

[Volumetric](https://grafana.com/docs/grafana-cloud/adaptive-telemetry/adaptive-traces/manage-recommendations/volumetric-policy/?pg=cut-costs-keep-what-you-need-adaptive-telemetry&plcmt=in-text) 与 [diversity](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-traces/manage-recommendations/diversity-policy/?pg=cut-costs-keep-what-you-need-adaptive-telemetry&plcmt=in-text) 采样，以及[查询被丢弃的 trace](https://grafana.com/docs/grafana-cloud/observe-and-act/adaptive-telemetry/adaptive-traces/query-dropped-traces/?pg=cut-costs-keep-what-you-need-adaptive-telemetry&plcmt=in-text) 的能力，现在都已正式可用。

## 改善你 logs 的经济性，同时不放弃你可能需要的那些数据

Logs 增长得很快，而你存储的内容中有很多从未被看过。Adaptive Logs 已经在找出没人查询的日志模式，并在写入时把它们修剪掉。现在，两项新能力帮你更早、也更有信心地做裁剪。

### 在源头丢弃不需要的 logs，削减出口流量与网络开销

**Fleet 管理的 Adaptive Logs** 使用你已经在用的同一套丢弃规则与豁免（exemption），并通过 [Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/introduction/?pg=cut-costs-keep-what-you-need-adaptive-telemetry&plcmt=in-text) 把它们直接应用到你已经运行的 collector 上。匹配的 logs 在离开你的环境之前就被过滤掉，所以在存储节省之外，你还能省下出口流量与网络开销。

Adaptive Logs 会为你创建并保持 collector pipeline 同步，所以没有多余的东西要写或维护。基于模式的建议仍会在 Grafana Cloud 中针对所有保留的内容运行。

下图示意"在源头丢弃"与"在云端丢弃"的成本差异：

```
   应用 / 节点                        你的环境边界          Grafana Cloud
   ┌──────────────┐                  ┊                ┌──────────────────┐
   │ 产生全部日志 │                  ┊                │ Adaptive Logs    │
   └──────┬───────┘                  ┊                │ · 找出没人查询   │
          │                          ┊                │   的日志模式     │
          ▼                          ┊                │ · 写入时修剪     │
 ┌─────────────────────────┐         ┊                └──────────────────┘
 │ 方案 A：仅云端修剪      │         ┊                        ▲
 │  collector 原样转发     │─────────┊────────────────────────┘
 │  ✗ 出口流量 + 网络开销  │  全部日志都要过网
 │  ✗ 云端接收并处理       │
 └─────────────────────────┘
 ┌─────────────────────────┐         ┊                ┌──────────────────┐
 │ 方案 B：Fleet 管理      │         ┊                │ 云端仍保留：     │
 │  在同一批 collector 上  │═════════┊═══════════════▶│ 未被丢弃的日志   │
 │  应用 drop 规则+豁免    │  仅剩需要的日志          │ ＋模式建议继续跑 │
 │  ✓ 出环境前已过滤       │         ┊                └──────────────────┘
 │  ✓ 省出口 + 省网络      │         ┊
 │  ✓ pipeline 由产品同步  │         ┊
 └─────────────────────────┘         ┊
```

> 💡 **译注**：这篇的核心机制是"**把成本控制的执行点前移**"，而这在不同 signal 上的实现方式完全不同，值得对照看：① **Adaptive Traces 的"被丢弃仍可查询"** 是一个精巧的设计折中。纯采样一旦丢弃就永久失去，所以你不敢激进；而"24 小时内可按 trace ID 检索"给了你一条退路——**只要你还握着那个 ID**。原文对这个边界的描述非常严谨："被丢弃的 trace 不会出现在搜索或聚合中，所以这是一次查询，而不是'对你想要搜索的那些 trace 做采样'的替代品"。这句话很重要，因为它明确划定了这个安全网的适用面：它能救"已知 ID 的具体案例"（客户工单、测试失败、日志里带 ID 的错误），但不能救"我想看看有没有奇怪的东西"这类探索式搜索。前者是**验证**，后者是**发现**，两者不能互相替代。② **Fleet 管理的 Adaptive Logs** 的价值在成本结构上：传统的云端修剪只能省**存储**，但日志从你的机器传到 Grafana Cloud 这段**出口流量（egress）与网络开销**照付不误。把丢规则下推到 collector，匹配的日志"在离开你的环境之前就被过滤掉"，于是省下的是**存储 + 出口 + 网络**三项。对于日志量大、又跨云或跨区域传输的组织，出口流量成本往往和存储成本处于同一量级，甚至更高——这是很多人在算日志成本时忽略的一项。③ **"使用你已经在用的同一套丢弃规则与豁免"** 这个细节决定了这个功能是否真的可用。如果 Fleet 管理需要另一套独立的规则定义，那运维就要维护两份会漂移的配置，长期必然不一致。复用同一套规则意味着**规则是单一事实来源，执行位置是可选的**——这是一个正确的抽象。④ "pipeline 由产品创建并保持同步，没有多余的东西要写或维护"进一步降低了采用门槛。如果它要求用户自己写 OTel Collector 的 filter processor 配置，那就把成本从"付钱"转移到了"付人力"，对小团队来说未必划算。⑤ 最后注意"基于模式的建议仍会在 Grafana Cloud 中针对所有保留的内容运行"——这说明**源头丢弃用的是确定性规则（drop rules + exemptions），而不是自适应学习**。自适应部分仍在云端，因为它需要全量数据才能判断"哪些模式没人查询"。这是职责的正确划分：**确定性的、可预先知道要丢的，下推；需要全局视角统计的，留在云端**。

---

## 总结

**关键结论**

- 基于模式的建议仍会在 Grafana Cloud 中针对所有保留的内容运行
- 把它们合起来用，你就能显著削减 trace 量，而不必担心自己砍掉了需要的东西
- Volumetric 与 diversity 采样，以及查询被丢弃的 trace 的能力，现在都已正式可用

**行文脉络**

- 改善你 logs 的经济性，同时不放弃你可能需要的那些数据

*（本段由正文结构与核心要点自动整理。）*
