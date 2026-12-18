# Grafana Assistant 无处不在：定制并连接这个 AI agent 以贴合你的具体需求

> 原文标题：Grafana Assistant everywhere: Customize and connect to the AI agent to fit your specific needs
> 原文链接：https://grafana.com/blog/grafana-assistant-everywhere/
> 发布日期：2026-04-21

---


## 核心要点

- 与其它 15 个 Grafana Cloud 服务或特性、以及 50 多个第三方数据源的集成
- 想了解本次以及 GrafanaCON 2026 所有其它激动人心的更新，请查看我们的公告博客了解全部消息
- 这次升级让 Assistant 成为你 DevOps 生命周期中的中心，帮你把它连接到任何其它工具、关联任何数据，并以比以往更快的速度修复问题
- 为欧洲客户提供的 EU 推理
- 为一个新服务做插桩、调查一条正在触发的告警、或者基于真实生产数据起草一个修复方案——全都不用离开编辑器

## 导读

如果你偏好 local-first 的方式，gcx 把 [grafanactl](https://github.com/grafana/grafanactl) 与 [Assistant CLI](https://github.com/grafana/assistant-cli) 统一起来，用 agent-first 的新 CLI 工具把你的命令行和 agentic 编码环境打通。它把你的编辑器连接到整个生产环境技术栈，让你的 agent 从第一天起就能写出"懂可观测性"的代码。为一个新服务做插桩、调查一条正在触发的告警、或者基于真实生产数据起草一个修复方案——全都不用离开编辑器。（全文分 1 个小节展开。）

---

### 用 Assistant 连接任何 API

另外别忘了，Assistant 可以使用 Infinity 数据源向任何公有或私有的 API endpoint 发送 GET 或 POST 请求。这次升级让 Assistant 成为你 DevOps 生命周期中的中心，帮你把它连接到任何其它工具、关联任何数据，并以比以往更快的速度修复问题。或者用这个能力去检查[你是不是已经抓齐了所有宝可梦](https://grafana.com/blog/use-ai-to-turn-any-json-api-into-a-dashboard-in-minutes-with-the-infinity-data-source-and-grafana-assistant/?pg=grafana-assistant-everywhere&plcmt=in-text)。

## 更多把 Assistant 体验提升到下一层次的方式

我们很期待你尝试这些扩展 Assistant 触达范围的新特性，但这还不是全部。我们一直在寻找改进 Assistant 的新方法，帮助你改进可观测性实践。以下是我们近期发布的其它一些更新：

- 新的 workspace 视图，把 Assistant 带入全页面模式，让你在一个视图中浏览对话与支撑数据
- Learn 模式，通过针对你技术栈个性化的教程与示例任务，帮你快速上手 Grafana Assistant
- 重构的上下文管理，以及针对你技术栈的基础设施记忆，让 Assistant 从一开始就知道该去哪里找
- 为欧洲客户提供的 EU 推理
- 供 Assistant 处理大量数据的 Python 运行时
- 与其它 15 个 Grafana Cloud 服务或特性、以及 50 多个第三方数据源的集成

想了解本次以及 GrafanaCON 2026 所有其它激动人心的更新，请查看我们的[公告博客](https://grafana.com/blog/grafanacon-2026-announcements?pg=grafana-assistant-everywhere&plcmt=in-text)了解全部消息。想了解更多关于 Grafana Cloud AI 的信息，包括关于 Assistant 与我们其它 AI 能力的常见问题，请见我们的 [AI observability](https://grafana.com/products/cloud/ai-observability?pg=the-year-in-ai-at-grafana-labs&plcmt=in-text) 页面。

下图示意 Assistant 的接入面：

```
   编辑器 / 终端                     Assistant 核心
   ┌──────────────────┐          ┌──────────────────────────┐
   │ gcx（agent-first）│────────▶│  · workspace 全页面视图  │
   │ ├ grafanactl     │          │  · Learn 模式            │
   │ └ Assistant CLI  │          │  · 上下文管理 +          │
   └──────────────────┘          │    基础设施记忆          │
                                 │  · Python 运行时         │
   问答 / 调查界面               │  · EU 推理（数据驻留）   │
   ┌──────────────────┐          └───────┬──────────┬───────┘
   │ Grafana UI 内嵌  │─────────────────▶│          │
   └──────────────────┘                     ▼          ▼
                                  ┌──────────────┐ ┌──────────────┐
                                  │ 15 个 Cloud  │ │ 50+ 第三方   │
                                  │ 服务/特性    │ │ 数据源       │
                                  └──────────────┘ └──────────────┘
                                           │
                                  ┌────────▼─────────┐
                                  │ Infinity 数据源  │
                                  │ → 任意 API GET/POST│
                                  └──────────────────┘
```

> 💡 **译注**：这篇里几个更新放在一起看，能看出 Assistant 的定位正在从"Grafana 里的聊天框"变成"**横跨开发与运维的统一入口**"。最值得注意的是 `gcx`：把 `grafanactl` 和 `Assistant CLI` 合并成 agent-first 工具，意味着 agent 可以直接在编辑器里读生产环境状态、写插桩代码——这是个很强的能力循环，但也要意识到边界：**agent 能看到生产数据，就意味着它的凭据权限需要被认真设计**，不能给个宽权限 token 了事。第二是 "基础设施记忆"（infrastructure memories）：这解决的是每次对话都从零解释"我的栈长什么样"的问题，本质是把环境知识持久化，代价是需要治理（记忆过期、错误记忆会持续误导）。第三是 EU 推理——对欧洲客户这不是"锦上添花"而是**合规前提**，数据不出境才能用。最后那个"抓齐宝可梦"的例子虽然是玩笑，但点出了 Infinity 数据源的实质：**它把 Assistant 的能力边界从"Grafana 内部数据"扩展到"任何 HTTP API"**，而这正是把 AI 变成通用 DevOps 胶水的关键一步。

---

## 总结

**关键结论**

- 与其它 15 个 Grafana Cloud 服务或特性、以及 50 多个第三方数据源的集成
- 想了解本次以及 GrafanaCON 2026 所有其它激动人心的更新，请查看我们的公告博客了解全部消息
- 这次升级让 Assistant 成为你 DevOps 生命周期中的中心，帮你把它连接到任何其它工具、关联任何数据，并以比以往更快的速度修复问题

**行文脉络**

- 更多把 Assistant 体验提升到下一层次的方式

*（本段由正文结构与核心要点自动整理。）*
