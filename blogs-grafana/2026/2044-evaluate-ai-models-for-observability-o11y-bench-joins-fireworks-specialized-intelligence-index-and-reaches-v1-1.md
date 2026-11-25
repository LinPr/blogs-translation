# 为可观测性评测 AI 模型：o11y-bench 加入 Fireworks 的 Specialized Intelligence Index 并达到 v1.1

> 原文标题：Evaluate AI models for observability: o11y-bench joins Fireworks' Specialized Intelligence Index and reaches v1.1
> 原文链接：https://grafana.com/blog/evaluate-ai-models-for-observability-o11y-bench-joins-fireworks-specialized-intelligence-index-and-reaches-v1-1/
> 发布日期：2026-10-28

---


## 核心要点

- o11y-bench 现在还支持 Fireworks 作为其默认 LiteLLM 支撑的 agent 中的推理提供方
- 比较模型：浏览 Fireworks 的 Specialized Intelligence Index 中的 o11y-bench 结果
- 了解基准：在 o11ybench.ai 查看任务、类别与详细结果
- 运行或贡献：访问 GitHub 上的 o11y-bench 仓库
- 这就是我们构建 o11y-bench 的原因——它是 Grafana Labs 的开放基准，用于在可观测性与 SRE 任务上评测 AI 模型

## 导读

在为可观测性评测 AI 模型时，生成一个看似合理的查询或解释是不够的。团队需要知道一个 agent 的结论是否有遥测支撑、它对 dashboard 的改动是否真的有效，以及它能否稳定地交付可靠结果。（全文分 4 个小节展开。）

---

这就是我们[构建 o11y-bench](https://grafana.com/blog/o11y-bench-open-benchmark-for-observability-agents/?pg=evaluate-ai-models-for-observability-o11y-bench-joins-fireworks-specialized-intelligence-index-and-reaches-v1-1&plcmt=in-text) 的原因——它是 Grafana Labs 的开放基准，用于在可观测性与 SRE 任务上评测 AI 模型。今天我们很高兴分享两项更新：o11y-bench 现在成为 AI 训练与推理平台 [Fireworks](https://fireworks.ai/) 的 [Specialized Intelligence Index](https://fireworks.ai/specialized-intelligence-index/) 的一部分，同时我们发布 [o11y-bench 1.1](https://github.com/grafana/o11y-bench/releases/tag/v1.1)，其中更新让评分更有依据、更一致、更可复现。

## 把 o11y-bench 带到 Specialized Intelligence Index

Specialized Intelligence Index 汇集了由一线从业者构建的基准，用于比较开放、闭源与专用 AI 模型在领域特定工作上的表现，领域范围从医疗健康、金融，到网络安全与软件工程。它帮助团队找出最适合自己负载的模型、理解专用化在哪里带来价值、并评估质量、成本与速度之间的取舍。

随着 [o11y-bench 现在成为该索引的一部分](https://fireworks.ai/specialized-intelligence-index/software/site-reliability-engineering/o11y-bench)，SRE、平台工程与可观测性团队可以探索 AI 模型在真实可观测性工作流上的表现——从查询 metrics、logs、traces，到调查事故、管理 Grafana dashboard——并与其它专用领域和用例的基准并列查看。

### 用 Fireworks 推理运行基准

o11y-bench 现在还支持 Fireworks 作为其默认 LiteLLM 支撑的 agent 中的推理提供方。这意味着团队可以评测 serverless 模型，也可以评测部署在自己 Fireworks 账户内的模型，使用与其它提供方相同的可复现工作流。

这项[集成](https://github.com/grafana/o11y-bench/pull/69)处理 Fireworks 凭据、部署名称与推理设置，让基准运行被一致地配置。这使得复现索引中的结果、或按你自己的需求评测 Fireworks 托管的模型都更容易。

## o11y-bench 如何在真实可观测性任务上评测模型

可观测性理应在模型评测中占有一席之地。在事故中，难的部分很少是生成合法的 PromQL、LogQL 或 TraceQL 代码。工程师或 agent 必须识别相关信号、使用正确的时间范围、跨遥测类型连接证据、区分症状与原因，有时还要修改持久状态而不破坏另一位工程师所依赖的东西。

o11y-bench 在一个运行中的 Grafana 技术栈里评测这些能力以及更多。Agent 使用 [Grafana MCP server](https://github.com/grafana/mcp-grafana) 处理合成但真实的遥测，并在六个领域完成 64 项任务：

- Prometheus 与 PromQL
- [Loki](https://grafana.com/oss/loki/?pg=evaluate-ai-models-for-observability-o11y-bench-joins-fireworks-specialized-intelligence-index-and-reaches-v1-1&plcmt=in-text) 与 LogQL
- [Tempo](https://grafana.com/oss/tempo/?pg=evaluate-ai-models-for-observability-o11y-bench-joins-fireworks-specialized-intelligence-index-and-reaches-v1-1&plcmt=in-text) 与 TraceQL
- 多步事故调查
- Grafana API 工作流
- Dashboard 的创建、编辑与修复

这些任务足够聚焦以便评分，但仍反映工程师在日常可观测性工作流中面临的真实挑战。例如，一个查询可以语法正确却选错了 series；一个 dashboard 可以仍能渲染，尽管它的变量、数据源或已保存查询是错的。

出于这个原因，o11y-bench 从结果出发。它把 agent 的声称与从同一环境读出的事实作比较，并检查 agent 留下的状态。换句话说，一个有说服力的答案是不够的；结果必须能支撑它。

下图示意 o11y-bench 的评测逻辑：先看结果、不信说法：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ 运行中的 Grafana 技术栈（合成但真实的遥测）                  │
   │  Prometheus / Loki / Tempo / Grafana API                     │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼  Grafana MCP server
   ┌──────────────────────────────────────────────────────────────┐
   │ 被测 agent（64 项任务，6 个领域）                            │
   │  · PromQL / LogQL / TraceQL                                  │
   │  · 多步事故调查                                              │
   │  · Grafana API 工作流                                        │
   │  · Dashboard 创建 / 编辑 / 修复                              │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼  agent 的"说法"
   ┌──────────────────────────────────────────────────────────────┐
   │ 评分（v1.1 = 从结果出发）                                    │
   │                                                              │
   │  ✗ 不看：用了什么方法、措辞是否漂亮                          │
   │  ✓ 看：                                                      │
   │    1. 声称 vs 事实（报的数字对参考值）                       │
   │    2. 引用的 trace 回读 Tempo 验证是否支撑其结论             │
   │    3. 留下的状态：dashboard 改动用 before/after diff 判定    │
   │    4. 真值查询为空或失败 → 记为评分错误，不计入通过率        │
   │    5. 保存的事实 → 可重新评分而无需重跑 agent                │
   │                                                              │
   │  校准检查：no-tools 对照组 64/64 全部失败                    │
   │  → 证明"光靠说得像"无法通过                                  │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ 每项任务跑 3 次                                              │
   │   Pass^3 = 三次平均分（主指标，衡量稳定性）                  │
   │   Pass@3 = 至少成功一次（辅助指标）                          │
   │   两者对比 → 区分"偶尔灵光"与"可重复表现"                    │
   └──────────────────────────────────────────────────────────────┘
```

### 为什么一致性重要

每项 o11y-bench 任务运行三次。基准不只衡量一个模型能否解决一次任务，还衡量它在多次重复尝试中完成该任务的稳定程度。

这种一致性对可观测性尤为重要。一个这次拿到正确答案的模型，下次可能跟了一条错误线索、或报告了一个没有支撑的数值。在事故中，这种不一致会浪费时间和让团队更难信任结果。

o11y-bench 以 **Pass^3**（三次运行的平均基准分）为优先，同时也报告 **Pass@3**（该模型是否至少成功过一次）。同时看两者有助于把"偶尔的胜利"与"可重复的表现"区分开。

## 强化基准：o11y-bench 1.1 的新内容

伴随着 o11y-bench 被纳入 Specialized Intelligence Index，我们发布 [o11y-bench 1.1](https://github.com/grafana/o11y-bench/releases/tag/v1.1)，它让评分更基于结果、更可复现、并对"听起来对但未扎根于环境"的答案更有抵抗力。

改进分为三个方面：

- **有依据的结果**：o11y-bench 不奖励某种特定方法或措辞，而是检查结果：模型的声称是否与事实一致、它保存的改动是否正确、它的行为是否满足任务要求。报告出来的数字会对照参考值校验，引用的 trace 会从 Tempo 回读以验证它们确实支撑 agent 的结论。
- **确定性评分**：Dashboard 编辑用已保存状态的前后 diff 来评估。如果真值查询为空或失败，结果会被记为评分错误，而不是允许它影响通过率。
- **可复现、已校准的评测**：保存下来的事实让结果可以在不重跑 agent 的情况下重新评分，场景随时间保持稳定。一个无工具的对照组在全部 64 项任务上均失败，说明仅凭看似合理的答案无法通过。

由于 o11y-bench 1.1 使用了更新后的评分与任务校准，它的结果不能与 1.0 直接比较。v1.1 为未来的对比建立了新的基线。

## 开放基准造就更佳的基准

o11y-bench 的任务、环境、评分逻辑与结果全部开源。这意味着任何人都可以检查这个基准如何运作、复现它的结果、并帮助指出可改进之处。

把 o11y-bench 加入 Specialized Intelligence Index 将这项工作扩展到更广泛的模型评测努力中。我们很高兴看到可观测性与其他专用领域并列呈现，并给工程团队更多证据来评测他们在工作流中使用的模型。

我们也预期这个基准会持续演进。新模型、新的 agent harness、新的可观测性工具与新的失败模式都会暴露空白，并创造让评测更强的机会。一如既往，我们欢迎社区在这一过程中的反馈与贡献。

开始使用：

- **比较模型**：浏览 [Fireworks 的 Specialized Intelligence Index 中的 o11y-bench 结果](https://fireworks.ai/specialized-intelligence-index/software/site-reliability-engineering/o11y-bench)。
- **了解基准**：在 [o11ybench.ai](https://o11ybench.ai/) 查看任务、类别与详细结果。
- **运行或贡献**：访问 [GitHub 上的 o11y-bench 仓库](https://github.com/grafana/o11y-bench)。

> 💡 **译注**：这篇文章是评测方法学（evaluation methodology）的一手材料，含金量最高的不是"加入索引"这个新闻，而是 1.1 版本那三项改进背后的设计取舍。逐条拆：① **"从结果出发（starts with outcomes）"** 是与"从过程出发"的对比。后者会检查"agent 有没有先查 metrics 再查 traces""有没有用 rate() 而不是 irate()"——这些是**方法偏好**，会惩罚合理的替代方案。而 o11y-bench 只问：你说的和事实一致吗？你改的 dashboard 对不对？这种转变让基准**更严格但更公平**：严格在"不能靠说得漂亮过关"，公平在"不强制走某条路"。② **"引用的 trace 会从 Tempo 回读"** 是这篇里最硬的技术细节，也是抵抗幻觉的**可验证手段**。它把"agent 声称 trace abc123 显示延迟升高"变成了一个**可自动执行的证伪测试**：去 Tempo 查 abc123，看它是否真的显示那样。这比让另一个 LLM 当裁判（LLM-as-judge）可靠得多——后者只能判断"听起来是否合理"，而前者能断言"这个 ID 是否存在、这个字段是否为该值"。③ **"如果真值查询为空或失败，结果会被记为评分错误，而不是允许它影响通过率"** 这个设计很多人会忽略，但它是**基准工程的关键纪律**。设想你写了一个"标准答案查询"用来比对，但某次运行时这个查询因为环境问题返回空——如果没有这条规则，所有 agent 在这一题上都会被判失败，通过率被污染，而你无从知道是模型差还是基准坏了。把这类情况**显式标记为评分错误并排除**，才能让通过率这个数字有意义。④ **"no-tools 对照组全部 64 项失败"** 是**校准（calibration）**的标准做法，也是很多基准缺失的一环。它的作用是证明"这个基准不是靠瞎猜就能过的"：如果一个模型不给它任何工具、只让它凭语言能力答题，能过 60%，那这个基准测量的就不是"可观测性能力"而是"语言模型对可观测性的常识"。对照组全败，说明任务确实需要真正去查数据。⑤ **Pass^3 优于 Pass@3 这个选择背后的价值观**很明确。Pass@k 源自代码生成领域（"k 次里有一次对就算解决了"），因为编程中你确实可以多试几次挑最好的。但事故调查**没有重试机会**——你不能对生产事故说"再给我两次机会"。所以主指标必须是 Pass^3（三次都要稳），Pass@3 只作为参考。这个指标选择直接体现了对使用场景的理解。⑥ **"结果不能与 1.0 直接比较，v1.1 建立新基线"** 这句话是需要勇气的诚实。很多基准在改进评分后仍然把新旧分数放在一张表里，制造"能力提升了"的假象。明确切断可比性、重建基线，说明他们更在意数字的真实含义而不是好看的曲线。⑦ 最后，"难的部分很少是生成合法的 PromQL" 这个观察对所有做 AI for Observability 的人都是提醒。查询语言是**有语法可学**的，模型在这一点上已经足够好；真正的难在**判断力**：选对信号、用对时间窗、跨信号连证据、区分症状与原因。这也是为什么单纯的"text-to-PromQL"类产品价值有限——它们解决的是已经基本被解决的问题。

---

## 总结

**关键结论**

- o11y-bench 现在还支持 Fireworks 作为其默认 LiteLLM 支撑的 agent 中的推理提供方
- 比较模型：浏览 Fireworks 的 Specialized Intelligence Index 中的 o11y-bench 结果
- 了解基准：在 o11ybench.ai 查看任务、类别与详细结果

**行文脉络**

- 把 o11y-bench 带到 Specialized Intelligence Index
- o11y-bench 如何在真实可观测性任务上评测模型
- 强化基准：o11y-bench 1.1 的新内容
- 开放基准造就更佳的基准

*（本段由正文结构与核心要点自动整理。）*
