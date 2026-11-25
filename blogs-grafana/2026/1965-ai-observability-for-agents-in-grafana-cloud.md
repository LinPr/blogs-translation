# Grafana Cloud 中的 AI Observability：监控 agentic 工作负载的完整方案

> 原文标题：AI Observability in Grafana Cloud: A complete solution for monitoring your agentic workloads
> 原文链接：https://grafana.com/blog/ai-observability-for-agents-in-grafana-cloud/
> 发布日期：2026-04-21

---


## 核心要点

- 把 agent 会话与对话提升为一等的遥测信号，并在观测应用的同一环境中对它们进行关联
- 实时观测 AI agent 行为，包括输入、输出与执行流程
- 持续评估输出，并对低质量响应、策略违规或异常行为等问题告警
- 更早暴露风险，包括潜在的数据暴露或滥用（例如凭据泄漏或异常使用模式）
- 生成（generation）与对话

## 导读

这就是我们在 Grafana Cloud 中构建 AI Observability 的原因，帮助团队：（全文分 2 个小节展开。）

---

- 实时观测 AI agent 行为，包括输入、输出与执行流程
- 持续评估输出，并对低质量响应、策略违规或异常行为等问题告警
- 更早暴露风险，包括潜在的数据暴露或滥用（例如凭据泄漏或异常使用模式）
- 把 agent 会话与对话提升为一等的遥测信号，并在观测应用的同一环境中对它们进行关联

AI Observability 把 agent 直接连接到 traces、tool call、token 用量、成本以及（实时的）评估。而这一切都发生在你观测其余系统的同一个 Grafana Cloud 环境里。

这让你获得真正的端到端信号——无论是 agentic 还是其它。所以下次有哪里不对劲时，你看到的不只是一个延迟尖峰，你还能打开确切的那段对话、检视发生了什么、并理解为什么。

## 插桩一次，用开放标准理解一切

AI Observability 兼容 OpenTelemetry，因此能自然融入现有的可观测性配置。你只需[用一个轻量 SDK](https://github.com/grafana/sigil-sdk)对应用插桩一次，AI Observability 就会自动采集：

- 生成（generation）与对话
- 模型与 provider 元数据
- 工具使用
- 延迟与 token 指标
- 成本信号

从这里开始，一切都变得可查询、可探索，且都在同一处。你还可以按模型或 provider、时间范围、label 或环境过滤。如果你有多个 provider，这尤其有用——同一个模型在不同环境中的表现可能不同。

AI Observability 会为你自动分类并编目 agent 版本。如果你修改了某个 agent 的 system prompt 或其工具集，就会创建一个新的 agent 版本，你可以单独检视它。这有助于你找出表现最好的 agent，并定位 agent 可能存在的具体问题。

## Agent 可能悄悄坏掉；AI Observability 给你弄清原因所需的上下文

在生产中运行 AI 最难的一点是：问题往往很微妙。没有东西崩溃，没有告警触发。但有什么不对劲，而用户在抱怨。响应越来越长、越来越没用，成本在慢慢上升，质量在逐渐退化，用户正在失去信任。

AI Observability 正是为这个问题而设计的。你可以深入任意一段对话，看到完整线索：tool call 与执行 trace、token 用量与成本拆分、评分、打分与 annotation。

下图示意从"信号异常"到"具体那段对话"的调查路径：

```
   传统观测视角                          AI Observability 视角
   ─────────────                         ──────────────────────
   latency ────────▲────                 ① 聚合信号
   cost    ────────▲────                    latency ↑ / cost ↑ / token ↑
   errors  ────────▲────                        │
        （只看到"涨了"）                        ▼
                                          ② 按 agent 版本 / model /
                                             provider / 环境 切片
                                                 │
                                                 ▼
                                          ③ 下钻到具体 conversation
                                             ┌────────────────────────┐
                                             │ 完整 thread：          │
                                             │ · tool call 序列       │
                                             │ · execution trace      │
                                             │ · token / 成本拆分     │
                                             │ · 评分与 annotation    │
                                             └────────────────────────┘
                                                 │
                                                 ▼
                                          ④ 判断：prompt 改坏了？
                                             工具选错了？还是模型变了？
```

> 💡 **译注**：这篇里最关键的设计是**"agent 版本自动编目"**。它解决了一个非常具体、但传统观测方法处理不了的问题：agent 的行为不是由代码版本决定的，而是由 **system prompt + 工具集** 决定的。改一句 prompt、加删一个工具，agent 的表现就可能完全变样，但 Git 里可能只有一个 YAML 的 diff，看不出行为变化。自动生成"新版本"并把指标按版本切片之后，"最近质量下滑"这种模糊抱怨就能变成可对比的实验——原来这个版本用的是旧 prompt。第二点值得记住的是**"安静地坏掉"（break subtly）这个模式**：没有崩溃、没有报错、没有告警，只有成本缓升和质量缓降。这类问题无法靠阈值告警发现，只能靠趋势对比和持续评估，也因此 `(live) evaluations` 这个括号很重要——评估必须和在线流量跑在一起，而不是离线批跑。另外"插桩一次"配合 OTel 兼容，说明这里沿用的是与前面 AI agent 系列文章同一套思路：**用开放标准把锁定风险降到最低，把厂商差异交给后端**。

---

## 总结

**关键结论**

- 把 agent 会话与对话提升为一等的遥测信号，并在观测应用的同一环境中对它们进行关联
- 实时观测 AI agent 行为，包括输入、输出与执行流程
- 持续评估输出，并对低质量响应、策略违规或异常行为等问题告警

**行文脉络**

- 插桩一次，用开放标准理解一切
- Agent 可能悄悄坏掉；AI Observability 给你弄清原因所需的上下文

*（本段由正文结构与核心要点自动整理。）*
