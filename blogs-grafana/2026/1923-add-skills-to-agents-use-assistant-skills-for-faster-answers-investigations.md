# 为 Grafana Assistant 添加 skills，让回答与调查更快

> 原文标题：Add skills to Grafana Assistant for faster answers and investigations
> 原文链接：https://grafana.com/blog/add-skills-to-agents-use-assistant-skills-for-faster-answers-investigations/
> 发布日期：2026-02-05

---


## 核心要点

- Rules 和 skills 可以交织使用：rules 里可以放高层概述（例如"用 skills 处理这类或那类情况"），而 skills 提供详尽的信息
- 和大多数事情一样，我们建议你用真实数据试几个真实例子——这是把 agent 调教成按你意图行事的最佳方式
- 这些指令对解读它们的 agent 来说必须清楚
- 这种方式让人类始终掌握"何时修改指导"的决定权，同时让你能依靠 Assistant 去发现缺口、含混的措辞，以及缺失的告警和仪表盘
- 对于永远不变的关键事项，用 rules

## 导读

Rules 和 skills 可以交织使用：rules 里可以放高层概述（例如"用 skills 处理这类或那类情况"），而 skills 提供详尽的信息；和大多数事情一样，我们建议你用真实数据试几个真实例子——这是把 agent 调教成按你意图行事的最佳方式；这些指令对解读它们的 agent 来说必须清楚。全文分 2 个小节展开。

---

## Skills 与 rules 的区别

看到这里，你可能会想：Assistant skills 与 [Assistant rules](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/configure/rules/?pg=blog&plcmt=body-txt) 有什么不同？下面简单说明二者的区别。

Rules 总是生效。Skills 则是在运行时根据用户提示词以及 agent 在调查过程中发现的内容被"发现"并加载的。

- 对于永远不变的关键事项，用 rules
- 用 skills 来管理 agent 的知识与指导准则
- Skills 也可以作为命令按需运行

Rules 和 skills 可以交织使用：rules 里可以放高层概述（例如"用 skills 处理这类或那类情况"），而 skills 提供详尽的信息。

和大多数事情一样，我们建议你用真实数据试几个真实例子——这是把 agent 调教成按你意图行事的最佳方式。

## Skills 最佳实践

最后，为了最大化 skills 的价值，我们整理了一份最佳实践与技巧清单，帮你今天就能上手。

### 保持简单清晰

用简单、无歧义的语言写 skills。这些指令对解读它们的 agent 来说必须清楚。合适的地方用 "@" 提及上下文。

你还应该让 skills 小而聚焦。不过 Markdown 文件会按标题切分成段，所以一个 skill 里包含多个章节是可以接受的——比如为每个告警设一个子标题。

### 用真实调查持续改进 skills

Skills 是活文档，不是静态检查清单。让它们保持最新的最有效方式，是在重大事故或棘手调查之后回顾并更新它们。事故之后，你可以把事故时间线或聊天记录连同当前 skill 一起贴给 Assistant，然后问："哪些步骤是我们临时发挥的，应该纳入这个 skill？"

这种方式让人类始终掌握"何时修改指导"的决定权，同时让你能依靠 Assistant 去发现缺口、含混的措辞，以及缺失的告警和仪表盘。

### 做实验

[Skills](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/guides/skills/?pg=blog&plcmt=body-txt) 应该被仔细编写并在广泛分享前先试用，以确保它们能有效引导和加速工作流。作者可以先让 playbook 只对自己和自己的 agent 可见，等准备好后再向所有人推出。

下图对比 rules 与 skills 的加载方式：

```
  用户提示词 / 调查过程
        │
        ▼
  ┌───────────────────────────────────────────┐
  │  Rules（常驻）                            │
  │  · 每次都注入上下文                       │
  │  · 放不可变的关键约束                     │
  ├───────────────────────────────────────────┤
  │  Skills（按需发现）                       │
  │  · 依据提示词语义 + 调查中发现匹配        │
  │  · 命中后按标题分段加载，避免塞满上下文   │
  │  · 也可显式作为命令调用                   │
  └───────────────────────────────────────────┘
```

> 💡 **译注**：rules 与 skills 的核心差别是**加载时机**：rules 是常驻上下文，代价是每次对话都占 token；skills 是检索式的，只有语义匹配时才被拉进来。因此判断标准很实用——"永远不会变、忘了就出事"的约束放 rules；"内容多、只在特定场景用得上"的流程放 skills。文中提到 Markdown 会按标题分块，这意味着把一个大 skill 拆成多个 `##` 小节不会导致全量加载，只有相关小节被取出，这也是推荐"一个 skill 多个章节"的原因。

---

## 总结

**关键结论**

- Rules 和 skills 可以交织使用：rules 里可以放高层概述（例如"用 skills 处理这类或那类情况"），而 skills 提供详尽的信息
- 和大多数事情一样，我们建议你用真实数据试几个真实例子——这是把 agent 调教成按你意图行事的最佳方式
- 这些指令对解读它们的 agent 来说必须清楚

**行文脉络**

- Skills 与 rules 的区别
- Skills 最佳实践

*（本段由正文结构与核心要点自动整理。）*
