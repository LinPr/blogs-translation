# Agent Observability 常见问题：理解监控、评测与改进你的 AI agent 的价值

> 原文标题：Agent Observability FAQ: Understand the value of monitoring, evaluating, and improving your AI agents
> 原文链接：https://grafana.com/blog/agent-observability-faq-understand-the-value-of-monitoring-evaluating-and-improving-your-ai-agents/
> 发布日期：2026-10-27

---


## 核心要点

- 随着组织在各项业务中拥抱 AI，agent 已经迅速成为技术版图的一部分
- Agent 还引入了新的挑战
- 监控性能与成本：跟踪延迟、错误、token 用量与成本，并在出问题时下钻到具体的对话
- 评测 agent 质量：使用内建或自定义评测器衡量质量，并检测 PII 或 prompt 注入等问题
- 在上线前测试改动：用离线实验比较模型、prompt 与其它改动，以捕获回归

## 导读

随着组织在各项业务中拥抱 AI，agent 已经迅速成为技术版图的一部分。但拥抱 agent 也意味着拥抱那些长期以来一直属于工程师工作流一部分的监控最佳实践：跟踪性能、捕获错误、响应事故。（全文分 1 个小节展开。）

---

但不止于此。Agent 还引入了新的挑战。它们对同一个问题可以给出不同的答案，可以自信地犯错却不抛任何错误，可以把一次请求变成一条难以调试的、长长的模型与工具调用链。一次小小的 prompt 改动，其行为影响可以与一次代码部署相当。而且因为 agent 会依据它们读到的内容行事，它们打开了诸如 prompt 注入与敏感数据泄漏这类新风险的大门。

要学的东西很多，而这正是我们构建 [Agent Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/?pg=agent-observability-faq-understand-the-value-of-monitoring-evaluating-and-improving-your-ai-agents&plcmt=in-text) 的原因——它现已正式可用，是我们不断增长的 Grafana Cloud AI 能力集合的一部分。它通过帮助你的团队做以下事情来改进你的 agent：

- **监控性能与成本**：跟踪延迟、错误、token 用量与成本，并在出问题时下钻到具体的对话。
- **评测 agent 质量**：使用内建或自定义评测器衡量质量，并检测 PII 或 prompt 注入等问题。
- **在上线前测试改动**：用离线实验比较模型、prompt 与其它改动，以捕获回归。
- **把评测构建进 CI/CD**：把实验用作部署门禁，并在迭代过程中跟踪 agent 版本。

Agent Observability 诞生于我们自己规模化管理 agent 时遇到的挑战，它也是我们今天在内部使用的同一个工具。在本文中，我会回答一些客户常问的问题。

## 关于 Agent Observability 你想知道的一切

### 监控、评测与改进 agent

**问：为什么用 Agent Observability 来监控我的 agent？**

Agent 是生产负载，它们需要与它们所触及的服务同等的可见性。[Agent Observability](https://grafana.com/blog/how-to-build-a-trust-platform-for-your-agent-with-grafana-agent-observability/?pg=agent-observability-faq-understand-the-value-of-monitoring-evaluating-and-improving-your-ai-agents&plcmt=in-text) 在 Grafana Cloud 中与你的 metrics、logs、traces 与 profiles 并列运行，所以你能判断一个糟糕的回答是来自模型、prompt，还是 agent 调用的某个服务。监控、评测、护栏（guard）与实验都住在一个地方，所以你不需要另用一套工具。

**问：我可以监控 coding agent 吗？**

可以。面向 Claude Code、Codex、Cursor、GitHub Copilot、OpenCode、Pi 以及更多的集成会把 session 发送到一个专门的 Coding agents 视图，你可以在那里按用户、仓库或分支跟踪成本、token 与工具使用。想先在 Grafana Cloud 之外试试？开源的[本地应用](https://github.com/grafana/agento11y/blob/main/plugins/agento11y/README.md#local-mode)把 session 留在你的机器上，不需要 Grafana 账号。详见[如何设置并监控 coding agent](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/get-started/instrument-coding-agents/?pg=agent-observability-faq-understand-the-value-of-monitoring-evaluating-and-improving-your-ai-agents&plcmt=in-text)。

**问：我怎么知道一次 prompt 或模型改动让我的 agent 变好还是变坏了？**

Agent Observability 会[自动跟踪 agent 版本](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/observe-and-troubleshoot/agent-catalog/?pg=agent-observability-faq-understand-the-value-of-monitoring-evaluating-and-improving-your-ai-agents&plcmt=in-text)（基于你 system prompt 的变更），所以你能跨版本比较质量、成本与延迟。要在上线前捕获回归，就[跑实验](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/evaluate-and-improve/experiments/?pg=agent-observability-faq-understand-the-value-of-monitoring-evaluating-and-improving-your-ai-agents&plcmt=in-text)与基线对比，并把它们用作 CI 门禁。

下图示意传统服务监控与 agent 监控的差异：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ 传统服务                                                     │
   │   请求 ──▶ 代码 ──▶ 响应                                     │
   │   · 成功/失败由状态码判定                                    │
   │   · 同样的输入 → 同样的输出                                  │
   │   · 出错会抛异常 / 返回错误码                                │
   │   · 一次部署决定行为                                         │
   └──────────────────────────────────────────────────────────────┘
   ┌──────────────────────────────────────────────────────────────┐
   │ Agent                                                        │
   │   请求 ──▶ 模型调用 ──▶ 工具调用 ──▶ 模型调用 ──▶ … ──▶ 响应 │
   │   · ✗ 状态码 200，但答案是错的（"自信地犯错"）               │
   │   · ✗ 同一问题不同答案（不确定性）                           │
   │   · ✗ 一条请求展开成长链，调试困难                           │
   │   · ✗ 改一句 prompt 的效果 ≈ 一次代码部署                    │
   │   · ✗ 依据读到的内容行事 → prompt 注入、敏感数据泄漏         │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ Agent Observability 覆盖的四件事                             │
   │  ① 监控：延迟 / 错误 / token / 成本 → 下钻到具体对话         │
   │  ② 评测：内建或自定义评测器 → 质量、PII、prompt 注入         │
   │  ③ 实验：离线对比模型 / prompt / 其它改动 → 捕获回归         │
   │  ④ 门禁：实验作为 CI/CD 部署门禁，跟踪 agent 版本            │
   │                                                              │
   │  关键：与 metrics / logs / traces / profiles 并列            │
   │  → 可判断"坏答案来自模型、prompt，还是 agent 调用的服务"     │
   └──────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇 FAQ 里的问题清单本身就是对"agent 监控难在哪"的精准归纳，比功能罗列有价值得多。逐条看几个核心难点：① **"可以自信地犯错却不抛任何错误"** 是 agent 与传统服务最根本的区别。一个 HTTP 服务出错会返回 5xx，你的告警会响；一个 agent 给出完全错误的答案，HTTP 状态是 200，延迟正常，token 用量正常，**所有传统监控指标都是绿的**。这意味着 agent 的"错误"必须用**评测（evaluation）**而不是**监控（monitoring）**来发现——监控看的是"有没有坏"，评测看的是"对不对"。这也是为什么 Agent Observability 把两者放在同一个产品里：只有监控的话，你永远不知道 agent 已经在胡说八道了。② **"同一问题不同答案"** 带来的是可复现性问题。传统排查的前提是"能复现"，而 LLM 的非确定性让这个前提失效。文中提到的解法是**版本化 + 实验**：把 system prompt 的每次变更当作一个版本，跨版本比较质量/成本/延迟，这样即使单次结果不可复现，"版本 A 比版本 B 好"这个统计学结论仍然可靠。③ **"改一句 prompt 的效果 ≈ 一次代码部署"** 这句话应该被所有做 AI 产品的人记住。它意味着**prompt 必须被纳入变更管理**：需要版本、需要评审、需要回归测试、需要灰度。很多团队目前还在直接改线上 prompt 然后观察，这相当于在生产环境直接改代码不看 CI。④ **"因为 agent 会依据它们读到的内容行事，它们打开了 prompt 注入与敏感数据泄漏的大门"** —— 这是安全维度的根本变化。传统应用的数据流是"输入 → 处理 → 输出"，输入不会改变程序的执行逻辑；而 agent 读到的网页内容、文件内容、工具返回值**都可以是命令**。这使得"数据"与"指令"的边界消失，也就使得权限设计必须重新考虑。⑤ **"判断一个糟糕的回答是来自模型、prompt，还是 agent 调用的某个服务"** —— 这句话解释了为什么 Agent Observability 要**与 metrics/logs/traces 并列在 Grafana Cloud 里**，而不是做成一个独立 SaaS。因为 agent 的答案质量与它所依赖的后端服务状态强相关：如果某个 RAG 检索服务变慢或返回空结果，agent 的答案就会变差，而这个根因在 trace 里，不在 agent 自己的指标里。把它放在同一个平台，才能做跨信号的归因。⑥ **coding agent 监控**那条有一个值得注意的落地细节：**开源本地应用，session 留在你机器上，不需要 Grafana 账号**。这个选项的意义在于降低试用门槛，同时也回应了把代码相关数据上传到云端的顾虑。⑦ 最后那句"**诞生于我们自己规模化管理 agent 时遇到的挑战，也是我们今天在内部使用的同一个工具**"是 Grafana 这类公司常用的可信度论证——dogfooding 至少能保证这个产品解决的是真实存在的问题，而不是臆想的需求。

---

## 总结

**关键结论**

- 随着组织在各项业务中拥抱 AI，agent 已经迅速成为技术版图的一部分
- Agent 还引入了新的挑战
- 监控性能与成本：跟踪延迟、错误、token 用量与成本，并在出问题时下钻到具体的对话

**行文脉络**

- 关于 Agent Observability 你想知道的一切

*（本段由正文结构与核心要点自动整理。）*
