# 降低成本、优化日志量并保持完整可观测性：Adaptive Logs 正式推出

> 原文标题：Reduce costs, optimize log volumes, and maintain full observability: Introducing Adaptive Logs
> 原文链接：https://grafana.com/blog/introducing-adaptive-logs/
> 发布日期：2024-09-25

---


## 核心要点

- 正如 Adaptive Metrics——已为 1,500 多个组织平均降低 35% 的指标成本——Adaptive Logs 建议丢弃你实际上没有在用的遥测
- TeleTracking 是 Adaptive Logs 的早期采用者，已经看到日志量减少 50%——这是潜在成本节省的先行指标
- 它先用推荐引擎把符合相似模式的日志行归组，然后分析你 Grafana Cloud Logs 实例中的查询行为，统计过去 15 天里这些日志模式组在查询结果中出现的频率
- 它识别出经常被摄入的日志模式，并根据这些模式被查询的频率，生成一组定制化的优化建议
- 然后你可以一键应用这些建议，帮助你守住预算，并把省下的钱用在更值得的地方

## 导读

当过量遥测淹没你的环境时，找到关键信息就变成一件压力巨大、令人畏难的事。上涨的成本又加重了压力，消耗资源却带不来真正的价值。（全文分 3 个小节展开。）

---

你需要一种方式，在保持对系统完整可见性的同时优化成本。这正是我们构建 Adaptive Telemetry 的原因——[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的一组能力，用来优化哪些信号被存储，确保你只保留最有价值的遥测数据。通过分类与优先级排序，Adaptive Telemetry（包含 [Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-metrics/?pg=blog&plcmt=body-txt) 与 [Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs/?pg=blog&plcmt=body-txt)）帮助你在不牺牲系统平稳运行所需洞察的前提下降低成本。

正如我们在 [ObservabilityCON 2024](https://grafana.com/events/observabilitycon/?pg=blog&plcmt=body-txt) 上演示的那样，Adaptive Logs 现已在 Grafana Cloud 所有档位（包括我们的[永久免费档](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)）正式可用，它通过减少不必要的日志量来帮你降低可观测性成本。而且只需点几下，你就能改善日志管理体验，从而专注在真正有价值的东西上。

Adaptive Logs 利用 AI/ML 技术，以人工流程无法企及的规模分析可观测性数据。它识别出经常被摄入的日志模式，并根据这些模式被查询的频率，生成一组定制化的优化建议。正如 Adaptive Metrics——已为 1,500 多个组织平均[降低 35% 的指标成本](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=blog&plcmt=body-txt)——Adaptive Logs 建议丢弃你实际上没有在用的遥测。这既缓解了成本上涨的压力，又确保你保留完整的洞察。

「Adaptive Logs 帮助减少噪声，让有价值的日志更容易被找到，最终也为我们省了钱，」[TeleTracking](https://www.teletracking.com/) 的 Software Engineer II Andrew Qu 说。TeleTracking 是 Adaptive Logs 的早期采用者，已经看到日志量减少 50%——这是潜在成本节省的先行指标。

## 降低成本、守住预算、削减噪声

Adaptive Logs 实时分析你的摄入与查询行为，每天给出反映最新使用模式的建议。然后你可以一键应用这些建议，帮助你守住预算，并把省下的钱用在更值得的地方。

而且通过穿透这些杂乱信息，你也能更容易地观察系统状态。

「没有 Adaptive Logs 的时候，即便把日志级别调低，我们的开发团队仍在产生大量从来没人看的日志，」TeleTracking 的 Andrew Qu 说。「这使筛日志、找目标变得明显更困难也更耗时，尤其是在回溯几天或几周的时候。」

TeleTracking 的工程团队此前还饱受「无法行动的告警」带来的告警疲劳，难以专注在重要告警上。有了 Adaptive Logs，这些困扰基本得到解决。「工程师们希望他们的日志全部或大部分都是有意义、有用的。Adaptive Logs 有助于确保 error 日志确实重要，从而更容易识别并响应关键问题，」Qu 说。

## 通过建议找出可丢弃的日志比例

Adaptive Logs 通过分析你的 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt) 环境，识别可以丢弃的低价值日志，从而优化日志开支。它先用推荐引擎把符合相似模式的日志行归组，然后分析你 Grafana Cloud Logs 实例中的查询行为，统计过去 15 天里这些日志模式组在查询结果中出现的频率。

基于这一分析，Adaptive Logs 为每个模式组生成建议，给出一个丢弃比例（drop rate）——也就是这些日志里有多大比例可以安全丢弃而不影响你的可观测性。

你可以在 Adaptive Logs 插件的 UI 中查看、编辑并应用这些建议。应用之后，日志会在摄入 Grafana Cloud 时被丢弃，从而降低不必要的日志存储成本，同时确保可观测性完好无损。

下图示意 Adaptive Logs 的推荐与丢弃流程：

```
   ┌───────────────────────────┐
   │  Grafana Cloud Logs       │
   │  ingest 的日志流          │
   └─────────────┬─────────────┘
                 │
                 ▼
   ┌───────────────────────────┐      过去 15 天查询行为
   │  pattern grouping         │◀───────────────────────┐
   │  (把相似日志行归组)       │                        │
   └─────────────┬─────────────┘                        │
                 ▼                                      │
   ┌───────────────────────────┐                        │
   │  recommendation engine    │────────────────────────┘
   │  给出每组 drop rate       │
   └─────────────┬─────────────┘
                 │ 人工 review / edit
                 ▼
   ┌───────────────────────────┐
   │  Apply drop rates         │
   └─────────────┬─────────────┘
                 ▼
   ┌───────────────────────────┐
   │  ingestion 时丢弃         │  ← 存储成本下降，可观测性不变
   └───────────────────────────┘
```

> 💡 **译注**：drop rate 是「按比例丢弃」而非「整类删除」——例如某个模式组被建议 80%，意味着该模式的日志只保留 20%。这样既省了存储，又保留了足够样本用于排障。这与 Loki 自身的 `drop` 处理阶段不同：后者基于固定规则在客户端或 Collector 侧丢弃，而 Adaptive Logs 的规则由查询行为驱动、按天自动刷新。

## 今天就开始使用 Adaptive Logs

上手 Adaptive Logs 很简单：进入 Grafana 的 Cost Management hub，在那里可以访问 Adaptive Logs 插件。在 Adaptive Logs UI 中，你会看到基于使用模式给出的「该丢弃哪些日志」的建议。你可以灵活地查看、编辑这些建议以契合自己的需求。满意之后，只需点击 **Apply drop rates** 应用变更。

如果你想进一步了解如何充分利用这项新能力，请查看 [Adaptive Logs 文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/logs-costs/adaptive-logs/?pg=blog&plcmt=body-txt)。

Adaptive Logs 在所有 Grafana Cloud 档位均不额外收费，所以如果你还没注册，[注册一个 Grafana Cloud 账户](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)来用上这个强大的工具吧。

---

## 总结

**关键结论**

- 正如 Adaptive Metrics——已为 1,500 多个组织平均降低 35% 的指标成本——Adaptive Logs 建议丢弃你实际上没有在用的遥测
- TeleTracking 是 Adaptive Logs 的早期采用者，已经看到日志量减少 50%——这是潜在成本节省的先行指标
- 它先用推荐引擎把符合相似模式的日志行归组，然后分析你 Grafana Cloud Logs 实例中的查询行为，统计过去 15 天里这些日志模式组在查询结果中出现的频率

**行文脉络**

- 降低成本、守住预算、削减噪声
- 通过建议找出可丢弃的日志比例
- 今天就开始使用 Adaptive Logs

*（本段由正文结构与核心要点自动整理。）*
