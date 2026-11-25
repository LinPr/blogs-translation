# 直接内置于 Grafana Cloud 的上下文感知 LLM agent：认识 Grafana Assistant

> 原文标题：A context-aware LLM agent built directly into Grafana Cloud: Introducing Grafana Assistant
> 原文链接：https://grafana.com/blog/llm-grafana-assistant/
> 发布日期：2025-05-08

---


## 核心要点

- 3. Dashboarding
- 4. 在 Grafana 中导航
- 项目早期的进展让我们深受鼓舞，也很高兴邀请愿意塑造 Grafana Assistant 的早期采用者与客户加入 private preview
- agent 还能基于我们的文档、博客与其它网站内容提供上下文相关的最佳实践——全程无需离开 UI
- 为你的故障事件沿合理的思路路径推进，基于真实 SRE 经验提供协助

## 导读

今天，在西雅图举行的 [GrafanaCON 2025 主题演讲](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=llm-grafana-assistant&plcmt=in-text)中，我们预览了 Grafana Assistant——Grafana Cloud 中由 LLM 驱动的新 agent，帮你比以往更轻松地在 Grafana 中学习与解决问题。（全文分 3 个小节展开。）

---

项目早期的进展让我们深受鼓舞，也很高兴邀请愿意塑造 Grafana Assistant 的早期采用者与客户加入 private preview。

本文中，我们将分享这个新 AI agent 如何同时帮到 Grafana 新手与专家，并解释我们如何把一个内部黑客松项目变成应对你在 Grafana 中最大障碍之一的解决方案。

## 一个直接内置于 Grafana Cloud 的上下文感知聊天机器人

> **注意：**想试用 Grafana Assistant？今天就[报名参加 private preview](https://docs.google.com/forms/d/e/1FAIpQLSfnuw6efbLjQIS-fkt0jt8E4tismS_Ruzr6wPXfK8PaQ0-mlw/viewform)！

如今 LLM 集成被用在（也被滥用）在很多地方。以我们的经验，真正提升用户体验或生产力的那些——Anysphere 的 [Cursor](https://www.cursor.com/) 和 [Warp 终端](https://www.warp.dev/)会浮现在脑海里——都直接集成进你的环境，并具备深度 situational awareness（情境感知）。正因如此，我们把 Grafana Assistant 构建为一个上下文感知的 agent，以侧边栏形式出现，并在你浏览 UI 时保持打开。

你可以用自然语言提问可观测性问题、被带到某些数据前、甚至在你的技术栈中做出修改。我们对这个 agent 可能应对的所有用例都很兴奋，但目前我们聚焦于这几个核心领域：

1. **学习、发现与支持。**询问关于你的可观测性数据与配置的问题。agent 还能基于我们的文档、博客与其它网站内容提供上下文相关的最佳实践——全程无需离开 UI。
2. **调研与调查。**为你的故障事件沿合理的思路路径推进，基于真实 SRE 经验提供协助。你甚至可以同时进行多个多步调查。
3. **Dashboarding。**用自然语言创建 dashboard、编辑面板。
4. **在 Grafana 中导航。**agent 理解 Grafana 的 URL 与各类应用，能把你带到需要去的地方——从查看指标、日志、Trace、profile，到声明故障事件、创建 SLO、设置告警。

你的提问常常会返回一个展示你数据的 Grafana 可视化，其查询由 LLM 在背后生成。这是我们版本的"良好集成的 IDE"，通过极其灵活的界面把你连接到可观测性数据。

### 提问、调查、做修改

当你打开 Grafana Assistant 时，它会接收当前页面的上下文，你会看到一条欢迎消息以及一个建议尝试的提问。

Agent 在装载了极其具体的上下文时似乎表现最好，因为这些信息会引导其回答并影响它使用什么工具。当你打开侧边栏或新建对话时，当前视图的上下文会通过更新后的 system prompt 注入 agent。所以当你问"我在这个页面上能做什么？"时，它知道你在指什么，并能给出恰当的回答。

当我们提供其它上下文——例如数据源、标签与 dashboard——我们看到的结果更有希望。聊天框让这件事变得简单：按下 "@" 键，或点击输入框上方的 "Add Context" 按钮即可。

从这里，你可以问通用可观测性问题，也可以对你的数据做具体询问（例如"Do we run MySQL?"）。assistant 可以深链跳转到 Grafana UI，因此你可以跳到某个指标视图或去读日志，它甚至能解释你当前正在看的页面该怎么用。

而且，由于这个 agent 不受"请求/应答"模式约束，它可以执行多步调查。你可以就潜在问题提问（例如"Find any pods that are running slow."），它会沿一条工作流深入你基础设施中的问题。它可以分析指标、在日志中找到错误，甚至把两者关联起来。

### 创建与编辑 dashboard

是的，这里是 Grafana，所以我们当然确保你可以让它帮你创建 dashboard。你可以用自然语言描述你想看到什么、想用哪些数据表示，并在此基础上迭代。你通常会在一次对话的末尾这么做——那时你已有所发现，而所有这些上下文都会被带进你创建的 dashboard 中。

你可以要求批量修改，无论外观还是其它方面（例如"Could you change all the colors in this dashboard to purple?"或"Hide missing data in these graphs."），甚至可以对 dashboard 做语义搜索——当你想不起它叫什么的时候。

## 我们是如何把 LLM 集成进 Grafana 的

今年早些时候，我们在季度[黑客松](https://grafana.com/blog/2024/03/01/grafana-labs-hackathon-projects-where-are-they-now/?pg=llm-grafana-assistant&plcmt=in-text)中与 Staff 软件工程师 Sven Großmann、Matias Wenceslao Chomicki 与 Bogdan Matei 合作，原型化了一个可直接构建进 Grafana 前端的 LLM 集成。该项目获得了第一名，我们很快就开始研究如何把它变成面向用户的产品。

本着透明的精神，我们愿意分享其中一些过程，并告诉你项目将走向何方。

### 演进的架构，以及开源根基的影响

得益于我们的开源历史，Grafana 特别适合这类集成。外面有这么多内容，使 LLM 默认就对 Grafana 相当了解。它们知道工具、dashboard、应用、开源项目、API，甚至可观测性最佳实践。

早期版本的 ChatGPT 就擅长给出这类建议，但我们清楚真正的价值只能来自深度、手写的集成。然而，当你把 Grafana Labs 的全线产品都摆在一起看，会发现对 LLM 来说要处理的工具远不止"一把"那么简单。

为应对如此纷繁的可能性，我们正在试验一系列策略。例如，我们在研究单 agent 架构与多 agent 架构（由根协调 agent 监督一组专用 agent）之间的取舍；也在评估哪些能力外包给专用 agent、哪些保留在根 agent 上的平衡点。

我们计划持续迭代这个工具，并且会很大程度上受聊天体验中收集到的反馈影响。所以如果你看到点赞或点踩图标并想说什么，使用它们会非常有帮助。我们的挑战是管理所有可能工具的规模，配合恰当的 prompt，交付真正有用的体验。

### Agent 可以迭代并纠正错误

最后，我们想谈谈关于准确性的顾虑，以及在环内保留人类的重要性。LLM 技术常因有时出错而被否定，进而被认为不可靠。当工作要求极度精确时，这个论点是有道理的，但通常留给灵活性与迭代的空间要大得多。

随着时间推移，我们逐步改进了使用工具的方式以取得最好结果。通常这是通过细致的上下文选择、在 prompt 中提供足够细节，以及有时选择歧义更小的措辞来实现的。

我们预期 LLM 会犯错。这正是你为什么必须在场、引导方向如此重要的部分原因。

不过，在持续迭代 Grafana Assistant 的过程中，我们深度聚焦于提升 agent 的准确性。事实上，我们已经实施了几项策略并取得相当进展。例如，错误会自动回灌到对话中，给 LLM 一个机会在真实工具提供的更多上下文与指引下纠正错误或尝试不同方法。

这也是"紧耦合带来更好体验"的又一个例子。面对错误消息时，agent 意识到自己弄错了，会带着修正再试。我们正在研究更多持久化这类洞察的方式，让 agent 未来能避免犯同样的错误。

## 加入 private preview

再次说明，Grafana Assistant 的早期进展让我们非常受鼓舞。如果你想帮助塑造这个令人兴奋的项目，请今天就[报名参与我们的 private preview](https://docs.google.com/forms/d/e/1FAIpQLSfnuw6efbLjQIS-fkt0jt8E4tismS_Ruzr6wPXfK8PaQ0-mlw/viewform)！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

---

下图示意 Grafana Assistant 的上下文注入与执行闭环：

```
                     ┌──────────────────────────────────────┐
 用户在侧边栏提问 ──▶│ system prompt + 当前页面上下文       │
                     │  + @ 引用的数据源 / 标签 / dashboard │
                     └──────────────────┬───────────────────┘
                                        ▼
                              ┌──────────────────┐
                              │  LLM（生成查询） │
                              └────────┬─────────┘
                                       ▼
                        ┌──────────────────────────────┐
                        │ Grafana 后端 / 数据源执行     │
                        └──────────┬───────────────────┘
                         成功      │        失败
                    ┌──────────────┴──────────┐
                    ▼                         ▼
          ┌──────────────────┐      ┌──────────────────────┐
          │ 返回可视化结果   │      │ 错误回灌进对话        │
          │ / 深链跳转 / 改  │      │ → agent 修正后重试    │
          │ dashboard        │      └──────────┬───────────┘
          └──────────────────┘                 │
                    ▲                          │
                    └──────────────────────────┘
```

> 💡 **译注**：文中反复强调 "context-aware"，落点在最后一段的机制上——**错误回灌（feed errors back）**。传统 chatbot 拿到的是"用户问题 + 静态上下文"，出错了只能靠人重新描述；而这里 agent 拿到的是"用户问题 + 页面上下文 + 工具真实返回的错误"，于是它能在同一个循环里自我修正。这也是作者说"紧耦合带来更好体验"的实际所指：能力不来自模型本身，而来自模型能看到的反馈回路。

> 💡 **译注**：`situational awareness`（情境感知）在这里不是玄学。具体表现为：agent 知道用户当前在哪个页面、这个页面上有哪些 panel、用的是哪个数据源、时间范围是什么。少了这层信息，"帮我看看这个服务"这类指代不明的提问就无法落地；有了它，代词与省略才不需要用户补齐。

> 💡 **译注**：作者特意区分"单 agent vs. 多 agent（root coordinator + 专用 agent）"两种架构，本质是**工具规模**问题。Grafana Labs 全线产品的工具数量远超单个 agent 在 prompt 里能稳妥处理的量；分而治之能降低每个 agent 的工具集，但代价是上下文在 agent 间传递时的损耗与协调开销。文中说"在评估平衡点"，说明这一取舍尚未定论。

---

## 总结

**关键结论**

- 3. Dashboarding
- 4. 在 Grafana 中导航
- 项目早期的进展让我们深受鼓舞，也很高兴邀请愿意塑造 Grafana Assistant 的早期采用者与客户加入 private preview

**行文脉络**

- 一个直接内置于 Grafana Cloud 的上下文感知聊天机器人
- 我们是如何把 LLM 集成进 Grafana 的
- 加入 private preview

*（本段由正文结构与核心要点自动整理。）*
