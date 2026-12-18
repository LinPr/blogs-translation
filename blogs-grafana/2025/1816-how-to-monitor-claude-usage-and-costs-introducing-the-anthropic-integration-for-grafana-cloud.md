# 如何监控 Claude 的用量与成本：Grafana Cloud 的 Anthropic 集成正式发布

> 原文标题：How to monitor Claude usage and costs: introducing the Anthropic integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-claude-usage-and-costs-introducing-the-anthropic-integration-for-grafana-cloud/
> 发布日期：2025-08-19

---


## 核心要点

- AnthropicDailyCostSpike：当每日成本相比前一天上涨超过 50% 时触发
- AnthropicTokenRateAnomaly：当 token 处理速率超过 7 天平均值的 3 倍时告警
- AnthropicHighCostThreshold：当每日总成本超过 $1000 时触发
- 1. 进入 Grafana Cloud
- 一旦启用，Grafana Cloud 就开始自动收集 metrics，并提供预构建的 dashboard 与告警以实现即时可见性（详见下文）

## 导读

生成式 AI 正在成为现代应用的核心组成部分，这让监控与管理这些服务的使用方式变得必不可少。（全文分 5 个小节展开。）

---

正因如此，今天我们很高兴推出 [Anthropic integration for Grafana Cloud](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-anthropic/?pg=blog&plcmt=body-txt)，一个让你能在 Grafana Cloud 内直接连接 [Anthropic Usage and Cost API](https://docs.anthropic.com/en/api/usage-cost-api) 的新方案。

通过利用 [Anthropic](https://www.anthropic.com/)——开发 Claude 大语言模型（LLM）的那家 AI 公司——的用量数据，这个集成能在 Grafana Cloud 内提供关于你 Claude LLM 成本与性能的实时洞察。而借助预构建的 dashboard 与告警，你可以立刻开始可视化并基于 Claude 数据采取行动。

本文中，我们将更细致地看看这个集成的关键特性，并走一遍如何开始使用。

## 首先：为什么要在 Grafana Cloud 里监控 Claude 用量？

随着 LLM 用量在你的组织中增长，监控这些用量对于优化性能、减少资源浪费、控住成本变得至关重要。在 Grafana Cloud 内监控你的 Claude 用量，能带来以下这些及其他好处，包括：

- **准确的账单洞察**：直接从 Usage and Cost API 取回供应商实际计算出的成本，获得精确、无偏差的账单可见性。
- **Token 用量分析**：可视化每个模型处理的输入与输出 token 数量，以优化资源分配和管理配额。
- **模型性能分析**：辨识哪些 Claude 模型被用得最多，以优化你的模型选择策略。
- **容量规划**：发现高峰时段或请求增长等用量趋势，辅助未来规划。

## 这个集成如何工作

这个**无需 collector** 的集成（构建在 [Grafana Cloud Metrics Endpoint](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-metrics-endpoint/?pg=blog&plcmt=body-txt) 特性之上）直接从 Usage and Cost API 拉取用量数据，转换成 Prometheus 格式的 metrics，并存到 Grafana Cloud 中。你只需在集成设置里填入你的 Anthropic Admin API key——不需要额外的 agent 或 exporter。

一旦启用，Grafana Cloud 就开始自动收集 metrics，并提供预构建的 dashboard 与告警以实现即时可见性（详见下文）。原始用量数据会被转换成两个核心 Prometheus metrics：

- `gen_ai_cost`：报告每个 workspace 的成本
- `gen_ai_usage_tokens_total`：统计消耗的 token 数

每个 metric 都用 Prometheus 标签来承载上下文：例如，每条 metric series 都带有 **job name**（scrape 配置名）与 `gen_ai_anthropic_workspace_id`（Anthropic workspace）标签。token 那个 metric 还额外带有 `gen_ai_response_model`（所用的 Claude 模型）、`gen_ai_token_type`（输入 vs 输出）与 `gen_ai_anthropic_service_tier`（服务层级）。由于 Anthropic API 直接提供用量数据，它输出的数字本身就已适配 Prometheus 的形式，所以**不需要外部 exporter 或 agent**。这让该集成真正做到"collector-less"：Grafana Cloud 在背后处理 HTTP 抓取与解析。

## 关键特性：dashboard 与告警

### 一个预构建的用量与成本监控 dashboard

Grafana Cloud 的 Anthropic 集成包含一个预构建的 API 用量 dashboard，让你能快速、轻松地跟踪 token 消耗与成本、模型使用情况等。

交互式面板展示：

- 总 token 成本，带阈值指示
- 各 workspace 消耗的 token
- 模型使用分布
- 带时间趋势的性能指标

所有面板都支持[模板变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=how-to-monitor-claude-usage-and-costs-introducing-the-anthropic-integration-for-grafana-cloud&plcmt=in-text)，让你能按 data source、job name、workspace 与模型动态过滤。

### 可自定义的告警规则

这个集成还提供三条开箱即用、可自定义的告警，让你能赶在意外用量与成本尖峰之前行动：

- **AnthropicDailyCostSpike**：当每日成本相比前一天上涨超过 50% 时触发。
- **AnthropicTokenRateAnomaly**：当 token 处理速率超过 7 天平均值的 3 倍时告警。
- **AnthropicHighCostThreshold**：当每日总成本超过 $1000 时触发。

## 配置指南

要开始使用 Grafana Cloud 的 Anthropic 集成，按以下步骤操作：

1. **进入 Grafana Cloud**

   - 登录你的 Grafana Cloud 账号。（如果你还没有，今天就可以[注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) Grafana Cloud 免费套餐。）
   - 在左侧菜单中进入 **Connections**。
2. **配置集成**

   - 找到 **Anthropic** 集成卡片，点击它开始配置。
3. **设置 scrape job**

   - 给你的 scrape job 起一个描述性的名字。
   - 填入你的 [Anthropic Admin API key](https://console.anthropic.com/settings/admin-keys) 用于认证。注意：这与标准的 Message API key 不同，且你需要是组织管理员才能创建它。
4. **保存并安装**

   - 保存 job 配置。
   - Grafana Cloud 会立即开始抓取 metrics。

点击 **Install** 即可自动添加预构建的 dashboard 与告警。

就这样！Grafana Cloud 会开始每分钟收集你的用量指标。

**注意**：如果 metrics 没有出现，请检查你的 Anthropic Admin API key 是否具有正确权限、API endpoint URL 是否可达。检查你的 scrape job 在 Grafana Cloud Connections 界面中是否运行正常，并确认你的 Anthropic workspace ID 与 metrics 中的标签一致。

## 下一步与延伸阅读

配置完成后，除了预构建的 dashboard 与告警，你还有几种方式利用这个集成，来更深入地了解你的 Claude 用量与成本。

### 优化策略

用 dashboard 的洞察，基于你的用量模式找出优化机会。例如，你可以按模型监控 token 效率，判断哪些 Claude 变体最适合特定任务。

你也可以跟踪输入/输出 token 的比例，优化你的 prompt 以获得更好的效率；并利用 workspace 级别的可见性，在不同团队或项目之间实施成本分摊与预算控制。

### 自定义监控

除了预构建的 dashboard，你还可以用 `gen_ai_cost` 与 `gen_ai_usage_tokens_total` 这两个核心 metric 创建自定义面板。按 job name 过滤来构建面向应用的视图，制作用于高管的成本趋势与用量增长摘要报告，或者为对你的运维最重要的特定模型或服务层级设置专门的告警。

想了解更多关于 Grafana Cloud 新 Anthropic 集成的信息，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-anthropic/?pg=blog&plcmt=body-txt)。

---

下图示意这条"collector-less"的数据通路与传统集成方式的区别：

```
   传统方式（需要 exporter / agent）
   ┌──────────┐   ┌──────────┐   ┌───────────┐   ┌──────────────┐
   │Anthropic │──▶│ exporter │──▶│ collector │──▶│Grafana Cloud │
   │   API    │   │ (自建/维护)│   │           │   │              │
   └──────────┘   └──────────┘   └───────────┘   └──────────────┘
                      ▲ 要写、要部署、要升级、要监控

   本集成（collector-less）
   ┌──────────┐                        ┌──────────────────────────┐
   │Anthropic │◀─── HTTPS 主动拉取 ─────│  Grafana Cloud           │
   │Usage &   │                        │  ┌────────────────────┐  │
   │Cost API  │───── 原始 JSON ───────▶│  │Metrics Endpoint    │  │
   └──────────┘                        │  │ 解析 → 转 Prom 格式 │  │
                                       │  └─────────┬──────────┘  │
                                       │            ▼             │
                                       │   gen_ai_cost            │
                                       │   gen_ai_usage_tokens_   │
                                       │            total         │
                                       │            ▼             │
                                       │   Mimir → Dashboard/告警 │
                                       └──────────────────────────┘
```

配置时只需要填一个 Anthropic Admin API key，Grafana Cloud 侧负责 HTTP 抓取、JSON 解析与指标转换。

> 💡 **译注**：**"collector-less" 这个词需要拆开理解，否则容易误判适用范围**。它指的是"你不需要自己部署 OpenTelemetry Collector 或 exporter"，而不是"数据不经过任何转换组件"——转换仍然发生，只不过发生在 Grafana Cloud 的 Metrics Endpoint 里，由供应商托管。这个模式适合的场景有明确特征：**数据源本身有 HTTP API、数据量不大（按 workspace/模型聚合，不是逐请求）、抓取频率低（每分钟一次）**。反过来说，如果你要的是逐次 API 调用的 token 数、延迟、prompt 内容，这套拉取模式就不合适——那种场景仍然需要应用侧的 SDK 或网关来推送。所以别把 `gen_ai_cost` 当成 LLM 可观测性的全部，它只是**账单层的视角**。

> 💡 **译注**：**为什么这里必须用 "Admin API key" 而不是普通 API key，值得特别留意**。文中的说法是"这与标准的 Message API key 不同，且你需要是组织管理员才能创建它"——原因是 **Usage and Cost API 的权限范围是整个组织**：它能读到所有 workspace、所有项目、所有成员的用量与花费。这意味着这个 key 一旦泄露，攻击者虽然不能调用模型，但能拿到**你组织内部的花费结构、业务规模、模型选型**这些商业敏感信息。所以实践中的建议是：**把它当作财务数据凭证来管理**，单独存在 Secrets Management 里（Grafana Cloud 后来提供了这个能力），而不是明文写进配置或 ChatOps 频道。

> 💡 **译注**：**两个 metric 的命名走的是 OpenTelemetry GenAI Semantic Conventions 的思路**，这点很容易被忽略但很重要。`gen_ai_cost`、`gen_ai_usage_tokens_total`、`gen_ai_token_type`（input/output）、`gen_ai_response_model` 这些名字里的 `gen_ai_` 前缀与具体字段，都对应 SemConv 里 GenAI 那一套约定。好处是**将来你换成别的 LLM 供应商、或者换成应用侧 SDK 上报的指标，名字与标签结构可以保持一致**，dashboard 和告警不用重写。这也解释了为什么 token 计数用的是 `_total` 后缀——那是 Prometheus 对 Counter 类型的要求，配合 `rate()`/`increase()` 使用才正确。**如果你自己写查询，记得对 `gen_ai_usage_tokens_total` 用 `increase()` 而不是直接取值。**

> 💡 **译注**：**三条预置告警的阈值选择很能说明"账单类监控"的设计思路**。日成本涨 50%（`AnthropicDailyCostSpike`）、token 速率超 7 日均值 3 倍（`AnthropicTokenRateAnomaly`）、日成本超 $1000（`AnthropicHighCostThreshold`）——前两条是**相对阈值**（异常检测），第三条是**绝对阈值**（兜底）。相对阈值的好处是不用为每个组织调参，坏处是在用量本来就在快速增长的团队里会频繁误报；绝对阈值的好处是语义明确（"一天一千刀"谁都能理解），坏处是对大组织形同虚设。**实际落地时通常需要两条都改：把绝对阈值按 workspace 拆开设置，把相对阈值的比较基线换成"同期上周"而不是"昨天"**——因为 LLM 用量有很强的工作日/周末周期性，用"昨天"做基线会在周一早上必然告警。

> 💡 **译注**："**优化策略**"那一节里的"跟踪输入/输出 token 比例来优化 prompt"值得展开一句。这个比例之所以关键，是因为**输入和输出的计费单价通常不同（输出往往贵数倍）**，而很多低效 prompt 的特征是"输入巨长、输出很短"——比如把整份文档塞进上下文只为回答一个问题。反过来的低效模式是"输入很短、输出很长"，通常是模型在啰嗦或者没有约束格式。**两种模式的优化手段完全不同**：前者要做 context 裁剪、检索增强、prompt 缓存；后者要做 output schema 约束、max_tokens 限制。所以单看总 token 数不足以定位问题，**必须分输入/输出两侧看**——这也正是这个集成提供 `gen_ai_token_type` 标签的实际价值。

---

## 总结

**关键结论**

- AnthropicDailyCostSpike：当每日成本相比前一天上涨超过 50% 时触发
- AnthropicTokenRateAnomaly：当 token 处理速率超过 7 天平均值的 3 倍时告警
- AnthropicHighCostThreshold：当每日总成本超过 $1000 时触发

**行文脉络**

- 首先：为什么要在 Grafana Cloud 里监控 Claude 用量？
- 这个集成如何工作
- 关键特性：dashboard 与告警
- 配置指南
- 下一步与延伸阅读

*（本段由正文结构与核心要点自动整理。）*
