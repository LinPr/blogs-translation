# Grafana Alerting：在 Grafana Cloud 中用告警增强更快响应并建立态势感知

> 原文标题：Grafana Alerting: Respond faster and get situational awareness with alert enrichment in Grafana Cloud
> 原文链接：https://grafana.com/blog/grafana-alerting-respond-faster-and-get-situational-awareness-with-alert-enrichment-in-grafana-cloud/
> 发布日期：2026-04-14

---


## 核心要点

- Explain：添加一条带有 AI 生成告警解释的 annotation。它使用 Grafana 的 LLM plugin 生成人类可读的解释，包含可能原因与建议的后续步骤
- External：调用外部 webhook 或 API。这样可以与外部服务集成，获取 Grafana 生态之外的、你自己的额外上下文
- 当你应对真实事故时，这类功能确实重要
- 它不是为了把告警做得"更漂亮"，而是为了加上正确的上下文，让它在运维上真正有效
- 嘈杂告警与有用告警的差别，往往就在于增强（enrichment）

## 导读

当你应对真实事故时，这类功能确实重要。它不是为了把告警做得"更漂亮"，而是为了加上正确的上下文，让它在运维上真正有效。嘈杂告警与有用告警的差别，往往就在于增强（enrichment）。（全文分 2 个小节展开。）

---

## **把增强变成标准实践**

Grafana Alerting 中告警增强的真正威力，来自把它当作基线要求而不是可选附加项。一条增强良好的告警应当能让人一眼回答：

- 发生了什么
- 发生在哪里
- 谁负责
- 接下来该做什么

以下是可用的增强器列表：

- **Assign**：允许添加告警 annotation，甚至修改已有的 annotation。该 enricher 还支持模板化，因此你可以加入由 label 计算出的值，或动态格式化告警描述（例如 `Alert {{ $labels.alertname }} on instance {{ $labels.instance }}`）
- **External**：调用外部 webhook 或 API。这样可以与外部服务集成，获取 Grafana 生态之外的、你自己的额外上下文
- **Datasource**：运行一条 Grafana 数据源查询。它可以从 Loki 拉取相关日志、从 Mimir 获取 metric，或查询任何已配置的 Grafana 数据源来获取额外上下文。
- **Sift**：触发一次 Grafana Sift ML 调查。这会自动启动一次由 ML 驱动的调查，并添加指向 Sift 调查 dashboard 的链接。关于 Sift 的更多信息见[这里](https://grafana.com/docs/grafana-cloud/machine-learning/sift/sift/?pg=grafana-alerting-respond-faster-and-get-situational-awareness-with-alert-enrichment-in-grafana-cloud&plcmt=in-text)。
- **Knowledge Graph**：调用 knowledge graph 进行自动根因分析，并为告警添加 Workbench 链接。关于 Knowledge Graph 的更多信息见[这里](https://grafana.com/products/cloud/asserts/?pg=grafana-alerting-respond-faster-and-get-situational-awareness-with-alert-enrichment-in-grafana-cloud&plcmt=in-text)。
- **Explain**：添加一条带有 AI 生成告警解释的 annotation。它使用 [Grafana 的 LLM plugin](https://grafana.com/grafana/plugins/grafana-llm-app/?pg=grafana-alerting-respond-faster-and-get-situational-awareness-with-alert-enrichment-in-grafana-cloud&plcmt=in-text) 生成人类可读的解释，包含可能原因与建议的后续步骤。
- **Assistant**：触发一次 Assistant 调查，并添加一条带有 Grafana Assistant Investigation 报告链接的 annotation。关于 Assistant Investigations 的更多信息见[这里](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/guides/investigation/?pg=grafana-alerting-respond-faster-and-get-situational-awareness-with-alert-enrichment-in-grafana-cloud&plcmt=in-text)。

## **前后对比：告警增强的影响**

要理解告警增强为何重要，对比响应者在增强前后实际看到的内容会很有帮助。

### **之前：一条未增强的告警**

下图示意告警在增强前如何被"补上下文"：

```
   告警触发
      │
      ▼
   ┌───────────────────────────────────┐
   │ 原始 payload                      │
   │ alertname = HighCPUUsage          │
   │ instance  = 10.0.3.14:9100        │
   │ severity  = warning               │
   └───────────────────────────────────┘
      │  responder：这是谁的机器？现在有什么日志？
      │             最近有变更吗？该看哪个 dashboard？
      ▼
   ┌─────────────── 增强器链 ───────────────────────────────┐
   │ Assign      → 模板化描述、补充 owner 等 annotation     │
   │ Datasource  → 查 Loki 相关日志 / Mimir 邻近指标        │
   │ External    → 调 webhook 取外部系统上下文（变更、工单）│
   │ Sift        → ML 调查 + 调查 dashboard 链接            │
   │ Knowledge   → 自动根因分析 + Workbench 链接            │
   │ Explain     → AI 生成可读解释 + 可能原因 + 下一步      │
   │ Assistant   → 调查执行 + 报告链接                      │
   └───────────────────────────────────────────────────────┘
      │
      ▼
   ┌───────────────────────────────────┐
   │ 增强后的告警                      │
   │ 发生了什么 / 在哪里 / 谁负责      │
   │ / 下一步该做什么 —— 一眼可见      │
   └───────────────────────────────────┘
```

> 💡 **译注**：这七种 enricher 可以按"上下文从哪来"分层看：`Assign` 是**内部重组**（把已有 label 变成可读描述），`Datasource` 是**横向关联**（查其它遥测信号），`External` 是**跨界关联**（取 Grafana 之外的变更记录、工单系统），而 `Sift`/`Knowledge Graph`/`Explain`/`Assistant` 则是**自动化分析**（替你完成第一步调查）。后四个是 Grafana Cloud 的差异化能力，但也要清楚它们的成本特征：**每个 AI 类 enricher 都会在告警触发时消耗推理资源**，如果告警一小时内触发几百次，这笔开销和延迟都不能忽略。实务上的建议是分层使用——高频告警只挂 `Assign` + `Datasource`（本地、确定、便宜），低频高严重度告警才挂 `Explain`/`Assistant`。文中那句"不是为了更漂亮"其实是这篇的核心论点：**增强的验收标准是"接手的人能否不等别人解释就动手"，而不是信息量多少**。

---

## 总结

**关键结论**

- Explain：添加一条带有 AI 生成告警解释的 annotation。它使用 Grafana 的 LLM plugin 生成人类可读的解释，包含可能原因与建议的后续步骤
- External：调用外部 webhook 或 API。这样可以与外部服务集成，获取 Grafana 生态之外的、你自己的额外上下文
- 当你应对真实事故时，这类功能确实重要

**行文脉络**

- **把增强变成标准实践**
- **前后对比：告警增强的影响**

*（本段由正文结构与核心要点自动整理。）*
