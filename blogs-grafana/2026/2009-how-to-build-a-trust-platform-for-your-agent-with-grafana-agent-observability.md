# 如何用 Grafana Agent Observability 为你的 agent 构建信任平台

> 原文标题：How to build a trust platform for your agent with Grafana Agent Observability
> 原文链接：https://grafana.com/blog/how-to-build-a-trust-platform-for-your-agent-with-grafana-agent-observability/
> 发布日期：2026-07-30

---


## 核心要点

- Grafana Assistant 从一个内部黑客松项目走到正式发布只用了六个多月
- 看到用户如此热切地采用它固然很棒，但这份兴趣也带来了大量成长的烦恼——我们在幕后应对扩展性与复杂性
- 观测快速增长的 agentic 工作负载绝非易事，尤其是当你试图自建监控 stack，或者只依赖那些为 LLM 出现之前时代打造的工具时
- 在 Grafana Labs，我们对这一点再清楚不过
- 随着多个团队的改动不断堆积，审阅对 prompt、tool set 与 agent harness 的贡献变成了一场噩梦

## 导读

观测快速增长的 agentic 工作负载绝非易事，尤其是当你试图自建监控 stack，或者只依赖那些为 LLM 出现之前时代打造的工具时。（全文分 2 个小节展开。）

---

在 Grafana Labs，我们对这一点再清楚不过。

Grafana Assistant 从一个内部[黑客松项目](https://grafana.com/blog/llm-grafana-assistant/?pg=how-to-build-a-trust-platform-for-your-agent-with-grafana-agent-observability&plcmt=in-text)走到[正式发布](https://grafana.com/blog/grafana-assistant-ga-assistant-investigations-preview/?pg=how-to-build-a-trust-platform-for-your-agent-with-grafana-agent-observability&plcmt=in-text)只用了六个多月。看到用户如此热切地采用它固然很棒，但这份兴趣也带来了大量成长的烦恼——我们在幕后应对扩展性与复杂性。随着多个团队的改动不断堆积，审阅对 prompt、tool set 与 agent harness 的贡献变成了一场噩梦。定制的 dashboard 已经不够用了。（你可以在我们新的工程博客 [Unprompted 上的这篇文章](https://medium.com/grafana-labs/building-an-evaluation-loop-for-grafana-assistant-9a8690d8662d)里读到更多我们的经验。）

如果你一直在构建 agent，你大概也遇到过类似的挫败。好消息是？你不必盲目地重走我们走过的那些成长烦恼。我们把 [Agent Observability](https://grafana.com/products/cloud/ai-observability/?pg=explore-what-s-next-in-agentic-operations-introducing-ai-week&plcmt=in-text#agent-observability) 作为内部工具构建出来以应对这些挑战，今天我们把它正式开放给 Grafana Cloud 用户，帮你观察自己的 agent、测试它们的行为，并在出问题时介入。

但拥有对的工具只是第一步。本文将基于我们构建 Assistant 所经历的各个阶段，记录关于构建稳健的信任与监控设置的指导与最佳实践，用来监控你自己的 agent。

## 阶段 0：早期原型与初次部署

从一个新想法开始、挑一个 agent 框架、对新 agent 说出第一句 "Hello, world!"，这确实令人兴奋。事实上，往 system prompt 里加工具和单次示例，然后做一些简单的问答测试，就能让你走得比想象中更远。

在你把 agent 做到"总体上感觉稳固且有帮助"的程度后，你可以用一组最基本的、agent 需要应对的用例来跑一个初始基准或测试套件。但一旦它第一次部署到生产、第一个问题出现，裂缝就开始显现。可能有客户来反馈一段奇怪的对话，或者某个内部用户在 Slack 里发来一张对话跑偏的截图。你怎么开始排查这个？

开发的下一步，是确保这些对话能够被高效地找到与分诊。就像传统软件监控一样，这通过给 agent 代码加埋点来完成。

## 阶段 1：监控线上流量

观测一个 agent 时，有两个主要方面值得监控。第一是传统的工程指标，例如延迟、成本、token 数量和错误。这些指标能让开发者对 agent 的总体可维护性有感觉、识别成本异常，并对 agent 做第一轮改进，例如重新组织 prompt 以引入 prompt caching、节省 token。当财务部门找上工程团队问维护一个 agent 的成本时，这一步就能给出答案。

下图示意 Agent Observability 的信任建设阶段演进：

```
   阶段 0：原型与首部署
   ┌──────────────────────────────────────────────────────────┐
   │ 新想法 → 选框架 → "Hello, world!"                        │
   │ → system prompt 加工具 + 单次示例 → 简单问答测试         │
   │ → 初始基准 / 最小用例套件 → 首次上线                     │
   │                                                          │
   │ 上线后第一个问题：客户反馈怪对话 / Slack 甩截图          │
   │ 问题：怎么排查？→ 需要埋点                                │
   └──────────────────────────┬───────────────────────────────┘
                              ▼
   阶段 1：监控线上流量（两个主要方面）
   ┌──────────────────────────────────────────────────────────┐
   │ ① 传统工程指标                                           │
   │    延迟 / 成本 / token 数 / 错误                         │
   │    → 可维护性感觉、成本异常、第一轮优化                  │
   │      （如 prompt 重排以启用 prompt caching）             │
   │    → 回答"维护成本是多少"                                │
   │                                                          │
   │ ② （阶段 1 之后）对话层面的可检索与分诊                  │
   └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇文章的独特价值在于它是**实践者复盘**而非产品介绍——Grafana 自己经历了 Assistant 从黑客松到 GA 的过程，踩过的坑包括"多个团队同时改 prompt、tool set、agent harness 导致审阅失控"和"定制 dashboard 撑不住"。这对正在自建 agent 观测的人是一个重要提醒：**agent 的变更面比传统服务更宽**（prompt 文本、工具集、编排逻辑都可独立变更，而且改一个字就可能影响全部输出），所以基于 diff 的传统代码审阅不够用，需要"评估回路"（evaluation loop）。阶段划分也值得注意：阶段 0 的重点是**先让它能用**（加工具 + 单次示例 + 简单问答），阶段 1 才开始加埋点做指标——顺序不能反，很多团队一上来就搭大而全的监控，结果原型还没定型，指标口径一直在变。另外文中"第一阶段给财务回答维护成本"这个说法很实在：agent 的 token 成本结构跟传统服务完全不同（它随对话长度、工具调用次数、上下文大小变化，而非随 QPS 变化），所以延迟/成本/token 这三项必须作为第一类指标来采集，否则成本失控时无从归因。

---

## 总结

**关键结论**

- Grafana Assistant 从一个内部黑客松项目走到正式发布只用了六个多月
- 看到用户如此热切地采用它固然很棒，但这份兴趣也带来了大量成长的烦恼——我们在幕后应对扩展性与复杂性
- 观测快速增长的 agentic 工作负载绝非易事，尤其是当你试图自建监控 stack，或者只依赖那些为 LLM 出现之前时代打造的工具时

**行文脉络**

- 阶段 0：早期原型与初次部署
- 阶段 1：监控线上流量

*（本段由正文结构与核心要点自动整理。）*
