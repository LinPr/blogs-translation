# 为每位 Grafana 用户提供情景化的产品内指引：深入了解 Interactive Learning

> 原文标题：Contextual, in-product guidance for every Grafana user: A closer look at Interactive Learning
> 原文链接：https://grafana.com/blog/contextual-in-product-guidance-for-every-grafana-user-a-closer-look-at-interactive-learning/
> 发布日期：2025-12-02

---


## 核心要点

- 默认情况下，Interactive Learning 完全以离线模式运行，这意味着它依然能提供出色的、基于上下文的帮助，而不会把任何数据发到外部
- 如果你选择启用 recommender 服务，Grafana 就能提供更贴合当前任务的文档与教程，同时尊重你的隐私
- Interactive Learning 由两个组件驱动：一个前端插件，以及一个我们称为 recommender 的服务
- recommender 能感知上下文，会优先呈现与你以及你正在 Grafana 中处理的事情最相关的帮助和交互式学习指南
- 下图示意 Interactive Learning 的两种运行模式

## 导读

默认情况下，Interactive Learning 完全以离线模式运行，这意味着它依然能提供出色的、基于上下文的帮助，而不会把任何数据发到外部；如果你选择启用 recommender 服务，Grafana 就能提供更贴合当前任务的文档与教程，同时尊重你的隐私；Interactive Learning 由两个组件驱动：一个前端插件，以及一个我们称为 recommender 的服务。全文分 1 个小节展开。

---

### 更聪明、懂上下文的帮助

Interactive Learning 由两个组件驱动：一个前端插件，以及一个我们称为 **recommender** 的服务。recommender 能感知上下文，会优先呈现与你以及你正在 Grafana 中处理的事情最相关的帮助和交互式学习指南。

默认情况下，Interactive Learning 完全以**离线模式**运行，这意味着它依然能提供出色的、基于上下文的帮助，而不会把任何数据发到外部。如果你选择启用 recommender 服务，Grafana 就能提供更贴合当前任务的文档与教程，同时尊重你的隐私。

下图示意 Interactive Learning 的两种运行模式：

```
  ┌────────────────────────────┐      ┌─────────────────────────────┐
  │  offline mode（默认）      │      │  recommender enabled        │
  │  ┌──────────────────────┐  │      │  ┌───────────────────────┐  │
  │  │ 前端插件（本地匹配） │  │      │  │ 前端插件 + 远端服务   │  │
  │  └──────────────────────┘  │      │  └───────────────────────┘  │
  │  数据不出 Grafana          │      │  按当前任务返回定制指南     │
  └────────────────────────────┘      └─────────────────────────────┘
```

离线模式靠前端插件内置的规则匹配内容，启用 recommender 后才会有服务端参与排序与推荐。

## Interactive Learning 的下一步

这只是开始。我们已经在探索几个令人兴奋的下一步方向：

- **自定义交互式指南：** 这将让你能在 Grafana 内部创建自己的交互式指南，用于新人入职或演练内部工作流。如果你或你的团队觉得这有价值，欢迎在[社区 Slack](https://slack.grafana.com?pg=contextual-in-product-guidance-for-every-grafana-user-a-closer-look-at-interactive-learning&plcmt=in-text) 或[社区论坛](https://community.grafana.com?pg=contextual-in-product-guidance-for-every-grafana-user-a-closer-look-at-interactive-learning&plcmt=in-text)告诉我们。
- **与 Grafana Assistant 集成：** 我们正在探索把 [Grafana Assistant](https://grafana.com/blog/2025/10/08/grafana-assistant-ga-assistant-investigations-preview/?pg=contextual-in-product-guidance-for-every-grafana-user-a-closer-look-at-interactive-learning&plcmt=in-text)——我们在 Grafana Cloud 中由 AI 驱动的 agent——的能力与引导式学习结合起来，让探索和理解数据变得更加容易。

> 💡 **译注**：Interactive Learning 的"交互式指南"是一条覆盖在真实 UI 之上的步骤化覆盖层（类似产品导览），它会高亮具体控件并引导你完成操作，而不是只给一段静态文档——这也是它与普通 inline help 的核心区别。

---

## 总结

**关键结论**

- 默认情况下，Interactive Learning 完全以离线模式运行，这意味着它依然能提供出色的、基于上下文的帮助，而不会把任何数据发到外部
- 如果你选择启用 recommender 服务，Grafana 就能提供更贴合当前任务的文档与教程，同时尊重你的隐私
- Interactive Learning 由两个组件驱动：一个前端插件，以及一个我们称为 recommender 的服务

**行文脉络**

- Interactive Learning 的下一步

*（本段由正文结构与核心要点自动整理。）*
