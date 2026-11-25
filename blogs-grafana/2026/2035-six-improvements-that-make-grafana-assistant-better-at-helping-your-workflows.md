# 让 Grafana Assistant 更好地协助你工作流的 6 项改进

> 原文标题：6 improvements that make Grafana Assistant better at helping your workflows
> 原文链接：https://grafana.com/blog/six-improvements-that-make-grafana-assistant-better-at-helping-your-workflows/
> 发布日期：2026-10-19

---


## 核心要点

- 这是在该特定上下文开销上 99.1% 的减少；实际的 session 节省取决于可用且被使用的能力
- 到 2026 年中，dashboarding 模式占 Assistant 对话的 27%
- 大约 10 周时间里，报告的 dashboarding 错误率从 2.47% 降到 0.65%
- 单个操作的 95 百分位延迟从 63 秒降到 28.8 秒，而每请求成本下降了 18%
- dashboarding 的测试目录从 78 个场景增长到接近 200 个

## 导读

当你让 [Grafana Assistant](https://grafana.com/products/cloud/ai-assistant/?pg=six-improvements-that-make-grafana-assistant-better-at-helping-your-workflows&plcmt=in-text) 构建一个 dashboard 或调查一个告警时，你这样做是因为有活要干。要有效地干这活，你需要正确的数据、你可以检视的变更、以及有证据支撑的结论。你还希望 Assistant 避开错误并快速行动。（全文分 7 个小节展开。）

---

在过去六个月里，我们团队一直在努力改进让这些结果成为可能的东西。我们改变了 agent 查找上下文、发现能力、编辑 dashboard 以及从错误中恢复的方式。同时，我们也构建了更好的方式来判断一项改进是否真的有用。

这些项目紧密相连。更好的评测揭示出 agent 在哪里挣扎。那些发现指导我们对其工具与上下文的改动。生产遥测告诉我们那些改动是否奏效、以及下一步该看哪里。

我们一直在我们的工程博客 [Unprompted](https://medium.com/grafana-labs) 上记录这些工作，深入探讨那些努力背后的决策与实现。今天，我想分享这些改动如何转化为用户更好的结果。

## Dashboarding：更快、更漂亮、更少错误

到 2026 年中，dashboarding 模式占 Assistant 对话的 27%。用户也在明确告诉我们它需要在哪里做得更好：某些操作很慢、消耗太多 token，或者改动了本该保持原样的东西。

团队先是用 [Agent Observability](https://grafana.com/products/cloud/agent-observability/?pg=six-improvements-that-make-grafana-assistant-better-at-helping-your-workflows&plcmt=in-text) 建立基线并构建可复现的测试。大约 10 周时间里，报告的 **dashboarding 错误率从 2.47% 降到 0.65%。单个操作的 95 百分位延迟从 63 秒降到 28.8 秒，而每请求成本下降了 18%**。

正如 Dominik Broj 在他的 dashboarding 文章中所描述的，这些结果来自反复的、具体的改进。工程师在生产中发现失败、把它们复现为评测场景、修掉底层问题、并在发布后检查结果。dashboarding 的测试目录从 78 个场景增长到接近 200 个。

**了解更多：** 读 Dominik 的博文《[我们改进 Grafana Assistant dashboarding 模式的历程](https://medium.com/grafana-labs/our-journey-to-improve-grafana-assistant-dashboarding-mode-66571dde23a1)》。

## 别人构建 agent 循环，我们构建评测循环，为你拿到最好的结果

这个过程的意义不止于 dashboarding。它给了我们一种方式，把单个报告转化为改进，并且在系统变化时随时可以重新测试。

一个 AI agent 即使底层工作做错了，也能给出令人信服的回答。一个 panel 可能成功渲染，却在展示错误的聚合。一次调查可能识别出一个看似合理的原因，却没有足够证据。只评测最终答案，会漏掉"决定任务是否成功"的很大一部分。

在他关于为 Assistant 构建评测循环的文章里，Yasir Ekinci 解释了我们如何把"我们想要的行为"与"实现它的 prompt 和代码"分离开来。场景定义现实的任务与成功标准。评分者检查查询、工具调用、保存的状态与结论。重复运行暴露不一致的行为，比较则在质量之外同时跟踪成本与延迟。

这种分离给我们留出了实验空间。我们可以改 prompt、改工具、改模型，同时对着同一套预期做检查。编码 agent 也帮助检视失败并提出改动，这些改动会重新走一遍评测循环以做验证与人工审查。

**了解更多：** 读 Yasir 的博文《[为 Grafana Assistant 构建评测循环](https://medium.com/grafana-labs/building-an-evaluation-loop-for-grafana-assistant-9a8690d8662d)》。

## gcx：教会你的本地 agent——设计一个为 agent 而生的 CLI

同一个原则出现在 Ward Bekker 关于设计 gcx 的叙述里。观察 agent 使用我们的 CLI，暴露了反复出现的失败：猜参数、重试不成功的命令、以及请求远超它们需要的输出。

随 [gcx](https://grafana.com/docs/grafana/latest/as-code/observability-as-code/grafana-cli/gcx/?pg=six-improvements-that-make-grafana-assistant-better-at-helping-your-workflows&plcmt=in-text)（我们专为 agent 设计的 CLI）而来的修复，让接口更有信息量。命令描述自己的能力。错误解释如何恢复。agent 可以在把结果带入上下文之前，先检查可用字段并做过滤。过去需要单独一份 playbook 的知识，越来越多地住进工具本身，在那里它能与实现保持同步。

gcx 在本质上只问一个实际问题：接口应该告诉 agent 什么，才能让它正确地走出下一步？

### 降低上下文负担

随着能力数量增长，这个问题变得更加重要。在他关于渐进式工具发现（progressive tool discovery）的文章中，Cyril Tovena 描述了 Assistant 如何在需要时才去发现详细的工具说明。它不是预先加载每一个 schema，而是从紧凑的入口点开始，再检索相关的手册。

在文章中所测量的完整已注册工具面上，初始工具定义从大约 54,500 个估算 token 缩减到 504。这是在该特定上下文开销上 **99.1% 的减少**；实际的 session 节省取决于可用且被使用的能力。

更广泛的好处是，Assistant 可以增加能力，而不必让每次对话都携带它们的全部说明，同时你的使用也变便宜了：system prompt 里 token 更少，前期收取的税更少。我们仍然测量完整工作流：更小的 prompt 只有在"发现"不会引入过多步骤或延迟时才有帮助。

**了解更多：** 读 Ward 的博文《[agent 时代的 CLI：我们如何设计 gcx](https://medium.com/grafana-labs/clis-in-the-age-of-agents-how-we-designed-gcx-cdfca8954b30)》以及 Cyril 的博文《[渐进式工具发现：对抗 AI agent 中的工具过载](https://medium.com/grafana-labs/progressive-tool-discovery-battling-tool-overload-in-ai-agents-418fb0b4cd76)》。

## 找东西不必那么难

你的 dashboard、告警与事故历史，包含着关于你的系统如何运作的知识。让这些知识可访问，远不止把文档放进一个搜索索引。

Ioanna Armouti 关于改进 Assistant 搜索能力的故事，讲述了其检索系统背后的决策。对 dashboard 而言，嵌入原始 panel JSON 会把注意力引向渲染细节。用一个 panel 的文件夹、dashboard、row、描述与查询来表述它，能让它的用途更清晰。事故摘要需要与嘈杂的活动流区别对待。权限需要在检索结果时检查，因为访问权在索引之后可能发生变化。

这里与工具发现和 dashboard 编辑有联系：三者都让相关信息更容易被触达，同时控制有多少内容进入 agent 的上下文。更多可用信息，只有在 agent 能找到并使用正确的那一部分时才有帮助。

调查团队在对真实事故做测试时直接看到了这一点。

**了解更多：** 读 Ioanna 的博文《[搜索，但更深：Grafana Assistant 如何找到正确的上下文](https://medium.com/grafana-labs/search-but-deeper-how-grafana-assistant-finds-the-right-context-c3a1e27beea5)》。

## 用 Investigations 更快、更好地找到根因

今年早些时候我们意识到，在合成遥测上成功的测试是不够的。真实事故带来不完整的数据、相互竞争的解释与分散注意力的信号。

在他文章中，William Dumont 描述了如何从竞赛编程的世界借来一个概念，在已解决的事故上比较 agent 变体，以及这如何暴露了具体问题。

一个 agent 从告警名称推断过多；取来实际的告警定义给了它更好的起点。另一个 agent 因为某工具的说明写了错误的查询语言而回避了一个有用的工具；过滤检索到的背景信息减少了不相关上下文。

在内部困难事故套件上的分数在一周迭代中从 52% 升到 69%。该分数衡量的是那些基准案例上的表现。持久的价值在于能识别"为什么一次调查成功、而另一次挣扎"——以及持续测试那个困难的行为：承认证据不足。最终，这项工作（仍在进行中）转化为更可靠的建议，从而建立更好的信任并带来更好的结果。

**了解更多：** 读 William 的博文《[进入竞技场：对照真实事故评测并改进 Grafana Assistant Investigations](https://medium.com/grafana-labs/enter-the-arena-evaluating-and-improving-grafana-assistant-investigations-against-real-incidents-d0a813404ad2)》。

## 规模化评测不必昂贵

随着 agent 开始执行更长的任务序列，我们最初的生产评测器越来越漏掉失败，因为它过于专注回答文本。Yasir Ekinci 与 Sven Großmann 描述了重建工作：向评测器展示 agent 更多的工作过程、让它能识别部分完成、并对照一个更强的参考评审者来测试它的判断。

随后他们测试了 Jev，一个为结构化决策设计的模型。它明显更快更便宜，但与参考评审者的一致程度远不如最强的生成式评审者。我们保留了更强的评审者来给主要质量分，同时把 Jev 作为一个可选的 provider 引入，并配了一个 trace 分诊（trace-triage）模板。它对那项不同任务的适用性仍需有代表性的验证。

这是实验的重要一部分：理解一种新方法适合哪里，包括证据表明应当保留已有做法的地方。

这些项目也解释了 Grafana Assistant 与 Agent Observability 之间的关系。构建并运营 Assistant，给我们带来了关于 agent 行为的困难而实际的问题。Agent Observability 帮我们通过 trace、评测与比较来回答它们——并把这些能力提供给正在构建自己 agent 的客户。

**了解更多：** 读 Sven 和 Yasir 的博文《[Judge Jev：一个类型化决策模型能给 agent 打分吗？](https://medium.com/grafana-labs/judge-jev-can-a-typed-decision-model-grade-your-agent-7582942e94d5)》。

## 重新定义我们的工作方式，以便更快交付更好的产品

在我关于我们如何在 Grafana Labs 构建 AI 的文章中，我把我们的方法描述为：小的、有意义的迭代，扎根于客户问题。我们拿过客户问题并试着解决它们。在这个过程中，有些东西奏效（就是你能读到的那篇博文！），有些东西不奏效——这没关系。我们想快速移动，这意味着我们赋能每个人在任何方向上快速实验。

**了解更多：** 读我的博文《[我们如何在 Grafana Labs 构建 AI：小步累积成真正有用的 AI](https://medium.com/grafana-labs/how-we-build-ai-at-grafana-labs-small-steps-that-add-up-to-actually-useful-ai-2dcd7b2b3184)》。

本周在 ObservabilityCon 2026，我们会把这一切再推进一步，重点展示我们持续交付 AI 能力、帮你工作得更聪明更快速的努力。记得[注册现场活动](https://grafana.com/events/observabilitycon/?pg=six-improvements-that-make-grafana-assistant-better-at-helping-your-workflows&plcmt=in-text#register)或[观看我们的主题演讲直播](https://grafana.com/events/observabilitycon/2026/agenda/opening-keynote/?pg=six-improvements-that-make-grafana-assistant-better-at-helping-your-workflows&plcmt=in-text)。

下图示意这六项改进如何串成一个闭环：

```
   ┌──────────────────────────────────────────────────────────────┐
   │  ① 生产遥测 / Agent Observability                            │
   │     · dashboarding 模式占对话 27%                            │
   │     · 用户反馈：慢、费 token、改了不该改的                    │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   ┌──────────────────────────────────────────────────────────────┐
   │  ② 评测循环（evaluation loop）                               │
   │     场景（78 → 接近 200 个）定义任务与成功标准               │
   │     评分者查：查询 / 工具调用 / 保存状态 / 结论              │
   │     ⚠ 只看最终答案会漏掉"任务是否成功"的关键部分             │
   └───────────────┬──────────────────────────────┬───────────────┘
                   ▼                              ▼
   ┌──────────────────────────────┐  ┌──────────────────────────────┐
   │ ③ dashboarding 改进          │  │ ⑤ Investigations 改进        │
   │   错误率 2.47% → 0.65%       │  │   困难事故套件 52% → 69%     │
   │   P95 63s → 28.8s            │  │   · 别从告警名称推断         │
   │   每请求成本 −18%            │  │   · 修掉工具说明里的错语言   │
   └──────────────────────────────┘  └──────────────────────────────┘
                   │                              │
                   ▼                              ▼
   ┌──────────────────────────────┐  ┌──────────────────────────────┐
   │ ④ gcx：为 agent 设计的 CLI   │  │ ⑥ 检索（search）改进         │
   │   命令自述能力               │  │   panel 用 文件夹/dashboard/ │
   │   错误说明如何恢复           │  │   row/描述/查询 表述，       │
   │   先查字段、先过滤再入上下文 │  │   而非原始 JSON              │
   │                              │  │   检索时检查权限             │
   │   渐进式工具发现：           │  │                              │
   │   初始工具定义               │  │ ⑥' 规模化评测降低成本        │
   │   54,500 token → 504 token   │  │   Jev（类型化决策模型）：    │
   │   （该开销 −99.1%）          │  │   更快更便宜，但一致性不足， │
   │                              │  │   仅作可选 provider          │
   └──────────────┬───────────────┘  └──────────────┬───────────────┘
                  └──────────────┬──────────────────┘
                                 ▼
                    回到 ① 生产遥测验证，进入下一轮
```

> 💡 **译注**：这篇文章信息密度很高，几乎每一项都藏着一个值得学的工程判断。挑几个最关键的展开：① **"别人构建 agent 循环，我们构建评测循环"** 这个标题本身就是核心观点。当前业界大量精力花在改进 agent 的推理循环（更多工具、更长上下文、更复杂的 planner），但作者认为真正的杠杆在**评测**——因为"一个 AI agent 即使底层工作做错了，也能给出令人信服的回答"。文中举的两个例子精准得可怕：**panel 渲染成功但聚合错了**（界面上看不出问题）、**调查给出了看似合理的原因但证据不足**（结论正确也可能只是运气）。这两种失败在"只看最终答案"的评测下**全部会通过**，这正是它必须被重建的原因。② **54,500 → 504 token（−99.1%）** 是全文最惊人的数字，但它附带了两个必要的限定，很多人会忽略：第一，这是"**初始工具定义**"的缩减，不是整体 session 上下文；第二，作者主动说"**我们仍然测量完整工作流：更小的 prompt 只有在发现不会引入过多步骤或延迟时才有帮助**"。这句话体现了一种成熟的度量纪律——**不因为一个指标变好就宣布胜利**。渐进式工具发现（progressive tool discovery）的代价是"发现"这个动作本身要多花几步，如果省下的 token 抵不过多走的步骤，那就是负优化。③ **Jev 那段是全文最难得的部分**——他们试了一个更快更便宜的模型，发现一致性不如强评审者，于是**保留强模型做主评分，只把 Jev 作为可选 provider 用于另一类任务**。而作者特意加了一句："它对那项不同任务的适用性仍需有代表性的验证。"在一个充满"我们的新模型超越 SOTA"式宣传的环境里，这种**如实报告负面结果并明确标注未验证部分**的写法非常少见，也正因如此更可信。④ **检索那段的技术含量常被低估**："对 dashboard 而言，嵌入原始 panel JSON 会把注意力引向渲染细节"——这是对**嵌入表示选择**的深刻理解。panel JSON 里绝大部分是坐标、颜色、gridPos 这类与"这个 panel 是干什么的"毫无关系的字段，它们会稀释 embedding 的语义信号。改用"文件夹 + dashboard + row + 描述 + 查询"来表述，等于**用人类理解这个 panel 的方式来描述它**。同理，"事故摘要需要与嘈杂的活动流区别对待"——同一套检索策略不适用于内容形态差异巨大的数据。而"**权限需要在检索结果时检查，因为访问权在索引之后可能发生变化**"这一条是安全红线：只在索引时过滤会造成**权限撤销后仍能通过搜索结果看到旧数据**的漏洞。⑤ 把六项改进放在一起看，它们其实在回答同一个问题，作者也点明了：**"三者都让相关信息更容易被触达，同时控制有多少内容进入 agent 的上下文"**。工具发现（少加载）、CLI 设计（少输出）、检索（少噪声）——都是**上下文预算管理**的不同侧面。⑥ 最后那句"我们想快速移动，这意味着我们赋能每个人在任何方向上快速实验"配合"有些东西不奏效——这没关系"，说明了这种迭代速度的组织前提：**允许失败的文化 + 能快速验证的评测设施**，二者缺一不可。没有评测设施的"快速实验"只是快速积累技术债。

---

## 总结

**关键结论**

- 这是在该特定上下文开销上 99.1% 的减少；实际的 session 节省取决于可用且被使用的能力
- 到 2026 年中，dashboarding 模式占 Assistant 对话的 27%
- 大约 10 周时间里，报告的 dashboarding 错误率从 2.47% 降到 0.65%

**行文脉络**

- Dashboarding：更快、更漂亮、更少错误
- 别人构建 agent 循环，我们构建评测循环，为你拿到最好的结果
- gcx：教会你的本地 agent——设计一个为 agent 而生的 CLI
- 找东西不必那么难
- 用 Investigations 更快、更好地找到根因
- 规模化评测不必昂贵
- 重新定义我们的工作方式，以便更快交付更好的产品

*（本段由正文结构与核心要点自动整理。）*
