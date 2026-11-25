# 用 Grafana 移动应用把可观测性装进口袋

> 原文标题：Get observability in your pocket with the Grafana mobile app
> 原文链接：https://grafana.com/blog/get-observability-in-your-pocket-with-the-grafana-mobile-app/
> 发布日期：2026-10-15

---


## 核心要点

- 当你在路上时，手机往往是你唯一拥有的可观测性工具
- 这个应用（提供 Android 与 iOS 版本）一直擅长通知你正在发生什么——告警、事故与 on-call 排班，此前以 Grafana IRM 这个名字存在
- 理解告警与事故：补上已经发生了什么、探查变化了什么、并检查这个问题过去是否发生过
- 找到相关的 dashboard：问哪些 dashboard 能帮你理解一个问题，并直接从对话里打开它们
- 查看你的 on-call 排班：不必翻遍排班表就能知道你什么时候值班

## 导读

当你在路上时，手机往往是你唯一拥有的可观测性工具。而你在最初几分钟里能用它做什么，至关重要。（全文分 1 个小节展开。）

---

凭借移动端 CPU、GPU 与显示屏上令人惊叹的创新，手机已经是一个强大的设备，你可以立刻看到正在发生什么并开始对它采取行动。而 [Grafana 移动应用](https://grafana.com/docs/grafana-cloud/platform/mobile-app/?pg=get-observability-in-your-pocket-with-the-grafana-mobile-app&plcmt=in-text)现在让你既能看，也能行动。

这个应用（提供 [Android](https://play.google.com/store/apps/details?id=com.grafana.oncall.prod&hl=en_US) 与 [iOS](https://apps.apple.com/us/app/grafana/id1669759048) 版本）一直擅长通知你正在发生什么——告警、事故与 on-call 排班，此前以 Grafana IRM 这个名字存在。现在你还可以用自然语言提问、查看 dashboard、并跨你的技术栈采取行动。它不是一台更小、更局促的电脑，而是一起事故发生最初几分钟的强大起点。

## 手机上的 Grafana Assistant

[Grafana Assistant](https://grafana.com/products/cloud/ai-assistant/?pg=get-observability-in-your-pocket-with-the-grafana-mobile-app&plcmt=in-text) 是一个上下文感知的 agent，可以回答提问并跨你的技术栈采取行动。它早已住在你工作的地方：作为 Grafana Web UI 里的侧边栏聊天、在 [Workspace](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/workspace/?pg=get-observability-in-your-pocket-with-the-grafana-mobile-app&plcmt=in-text) 中（如果你更喜欢以对话为中心的 Grafana 体验）、在 [Slack](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/configure/slack/?pg=get-observability-in-your-pocket-with-the-grafana-mobile-app&plcmt=in-text) 或 [Microsoft Teams](https://grafana.com/whats-new/2026-07-31-grafana-assistant-for-microsoft-teams-is-now-in-private-preview/?pg=get-observability-in-your-pocket-with-the-grafana-mobile-app&plcmt=in-text)，或者通过命令行的 [gcx](https://grafana.com/docs/grafana/latest/as-code/observability-as-code/grafana-cli/gcx/?pg=get-observability-in-your-pocket-with-the-grafana-mobile-app&plcmt=in-text)。现在它也在你的手机上运行，拥有相同的对话与相同的能力。

让 Assistant 有用的地方在于，它从不从零开始。它知道你在哪个 stack 里、你正在看哪个 dashboard 或告警、以及你的数据是什么形状。

有了手机上的 Assistant，你可以：

- **理解告警与事故**：补上已经发生了什么、探查变化了什么、并检查这个问题过去是否发生过。
- **找到相关的 dashboard**：问哪些 dashboard 能帮你理解一个问题，并直接从对话里打开它们。
- **查看你的 on-call 排班**：不必翻遍排班表就能知道你什么时候值班。
- **发起一次调查**：在你够到笔记本电脑之前就让 Assistant 开始处理一个复杂问题。
- **接着上次继续**：在你的电脑上继续同一个对话，上下文完整保留。

开始使用只需要一个问题。例如，当一个告警触发时，你可以直接从该告警打开 Assistant。告警上下文会被自动包含在对话中，于是你可以立刻问：

下图示意手机在事故最初几分钟中的角色，以及 Assistant 上下文在各端之间如何延续：

```
   告警 / 事故触发
        │
        ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ 手机上的 Grafana 移动应用（Android / iOS）                   │
   │                                                              │
   │  通知层（原有能力，前身 Grafana IRM）                        │
   │   · 告警  · 事故  · on-call 排班                             │
   │                  │                                           │
   │                  │ 从告警直接打开 Assistant                   │
   │                  ▼（告警上下文自动带入对话）                  │
   │  行动层（新增）                                              │
   │   · 自然语言提问                                             │
   │   · 查看 dashboard                                           │
   │   · 跨栈采取行动                                             │
   │   · 让它先开始调查复杂问题                                   │
   └───────────────────────────┬──────────────────────────────────┘
                               │ 同一对话、同一上下文
                               ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ Assistant 已存在的其它入口（上下文不丢）                     │
   │   Grafana Web UI 侧边栏 │ Workspace │ Slack │ Teams │ gcx    │
   └──────────────────────────────────────────────────────────────┘

   设计定位：不是"缩小版电脑"，而是事故最初几分钟的起点
```

> 💡 **译注**：这篇文章的关键不是"Grafana 出了手机 App"（App 早就有了，前身是 Grafana IRM，做告警/事故/on-call 通知），而是**定位的转变**——从"通知工具"变成"行动起点"。几个要点：① 那句 "**It is not a smaller, more cramped version of your computer**" 是对移动端产品最容易犯的错误的直接否决。很多监控 App 的做法是把 Web 界面按比例缩小塞进手机，结果是图表看不清、按钮点不准、加载慢到崩溃。这个产品选择了另一条路：**不追求功能完整，只追求"最初几分钟"这一特定场景的效率**。② "**the first few minutes**" 这个提法反复出现，很值得注意。事故响应的经验是：前 5 分钟的处置质量对 MTTR（平均恢复时间）的影响远超之后的所有优化——那时候你只需要三件事：确认"这是真的吗"、搞清"我们改了什么"、找到"谁能帮忙"。这三件事在手机上都能完成，而"深度调试"不必也不应该在手机上完成。③ **"Assistant 从不从零开始"** 是这套设计的核心机制。它知道你在哪个 stack、正在看哪个 dashboard 或告警、数据是什么形状——这些是**隐式上下文**，用户不需要每次都重新描述。这个细节在手机上尤为重要，因为在手机上打字成本极高，任何需要用户重新交代背景的交互都会让人放弃使用。④ **从告警直接打开 Assistant 时自动带入告警上下文**，这是把"上下文捕获"做成了产品的默认路径而不是用户的负担。对比一下传统流程：用户看到告警 → 打开浏览器 → 登录 → 找 dashboard → 手动回忆这是哪个服务 → 才开始排查，光是走到起点就要几分钟。⑤ **"接着上次继续：在你的电脑上继续同一个对话，上下文完整保留"**——这条最容易被低估。它意味着这个 App 的真实定位是**"事故头几分钟的移动端" + "到岗后的无缝交接"**，而不是一个独立的移动端产品。移动端负责发现和初步定位，桌面端负责深入，两者共享同一个对话状态。这比"两端各自有各自的功能"要合理得多。⑥ 从架构角度看，Assistant 的**多入口一致性**（Web UI / Workspace / Slack / Teams / gcx / 手机）说明它是一个**服务端的 agent，而不是客户端的功能**——所有入口只是同一份会话的不同视图，这才是"同一对话、同一能力"能成立的前提。

---

## 总结

**关键结论**

- 当你在路上时，手机往往是你唯一拥有的可观测性工具
- 这个应用（提供 Android 与 iOS 版本）一直擅长通知你正在发生什么——告警、事故与 on-call 排班，此前以 Grafana IRM 这个名字存在
- 理解告警与事故：补上已经发生了什么、探查变化了什么、并检查这个问题过去是否发生过

**行文脉络**

- 手机上的 Grafana Assistant

*（本段由正文结构与核心要点自动整理。）*
