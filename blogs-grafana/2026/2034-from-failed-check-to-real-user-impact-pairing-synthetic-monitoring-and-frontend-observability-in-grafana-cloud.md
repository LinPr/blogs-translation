# 从失败的 check 到真实用户影响：在 Grafana Cloud 中把 Synthetic Monitoring 与 Frontend Observability 配成一对

> 原文标题：From failed check to real user impact: Pairing Synthetic Monitoring and Frontend Observability in Grafana Cloud
> 原文链接：https://grafana.com/blog/from-failed-check-to-real-user-impact-pairing-synthetic-monitoring-and-frontend-observability-in-grafana-cloud/
> 发布日期：2026-10-19

---


## 核心要点

- "自 09:07 起 checkout 流程对大约 8% 的 EU 用户已经劣化"作为第一条 Slack 消息，与"有个 check 失败了，正在调查"截然不同
- Synthetic Monitoring 告警你 /checkout browser check 于 09:13 从 Frankfurt 失败
- 2. 转向真实 session
- 3. 量化影响并寻找模式
- 5. 用数据行动，而不是凭直觉

## 导读

在本文中，我们会看看为什么只靠 synthetic 的策略会留下盲区、Frontend Observability 补上了什么，并走一遍在 Grafana Cloud 中把它们一起运行的实用工作流。（全文分 3 个小节展开。）

---

在此过程中你会了解到，回报是具体的：更快的分诊、带有爆炸半径上下文的告警，以及一套随真实流量演进而非随时间老化的 check 套件。

## 绿灯的 check 不意味着开心的用户

**Synthetic Monitoring 是一个主动信号。** 你脚本化一段旅程或声明一个目标，从已知的 probe 位置按计划运行它，作为回报得到干净、一致的结果。这种对变量的精确控制就是它的价值：当一个 check 失败或某个 check 的指标偏离时，很容易知道确切的位置、确切的步骤、以及造成它的确切断言。这就是你在用户之前发现问题的方式。

但只靠 synthetic 的策略有根本性的缺口：

**Synthetic 测试只覆盖你能想到要测的东西。** 你的脚本化路径只反映你预判的旅程。真实用户可以走涌现出来的路径、从长尾的浏览器与设备组合抵达、撞上 probe 可能无法复现的区域性边缘情况。进入你升级链的那个错误，可能来自一条没人想过的路径。

**看不到爆炸半径。** 一个失败的 check 告诉你"会有用户失败"。它无法告诉你已经有多少真实用户失败了。这次故障影响的是单个区域的三个用户吗？还是正在悄悄劣化数千人的体验？一个 synthetic check 无法告诉你这些。

**缺少信号增强的告警疲劳。** 当每个 synthetic 告警都携带同样（同样缺失）的用户影响上下文时，每个告警感觉起来都一样紧急。许多用户用合适的标签策略与调整告警灵敏度来对抗这一点；但有时你会陷入这样的窠臼：告警多到它们不再显得紧急，而监控就这样被侵蚀了。

我一直把 Synthetic Monitoring 想成一只金丝雀：它试图尽早、可靠地、在太多用户受影响之前警告你。但金丝雀只能告诉你空气变坏了；它无法告诉你可能有多少人受其影响。

## 你的用户浏览器里实际在发生什么

Frontend Observability 是真实用户监控（RUM），由开源 Grafana Faro SDK 驱动。一旦你的应用用那段轻量 JavaScript 片段插桩，它就会捕捉用户浏览器里实际发生的事情。借助 Frontend Observability，你可以访问这样的指标：

- **来自真实 session 的 Core Web Vitals 与页面性能**：用户在真实设备、网络与地理位置上实际体验到的加载、可交互性与视觉稳定性
- **JavaScript 错误**，带堆栈与周围的用户上下文——包括那些你的 check 从未被脚本化去捕捉的错误
- **[Session Replay](https://grafana.com/blog/visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability/?pg=from-failed-check-to-real-user-impact-pairing-synthetic-monitoring-and-frontend-observability-in-grafana-cloud&plcmt=in-text)**，让你能跟随一位真实用户从进入到退出的旅程，看清在出问题之前他们到底做了什么

这些数据与你的 synthetic 数据并不冗余，即使两者都能产出 Web Vitals。原因正是把它们一起运行背后的全部逻辑。

**一个 synthetic check 是受控实验。** 同样的脚本、同样的目标、同样的 probe 位置、同样的运行时。一次又一次又一次；唯一变化的输入是它运行的时间。所以当一个 check 的结果开始偏离它的基线时，这个偏离是有意义的：是你的系统变了，不是测试变了。正是这种确定性让 synthetic 数据可信到可以据以告警，也可信到足以让 AI agent 据以推理。

真实用户数据恰恰相反。每个 session 实际上都是独一无二的。不同的用户、不同的设备、浏览器、操作系统、网络、地理位置等等。没有任何单个 session 能告诉你一个问题究竟出自你的代码、一次不稳定的连接，还是一个激进的浏览器扩展。但如果你聚合足够多的 session，共性就会浮现：每个受影响的用户都在用 Chrome，或都在同一个区域，或都撞上同一个 JS 错误。信号不在任何单个样本里，而在于它们之上的宽泛模式。

这就是为什么两者都不能替代对方。Synthetic check 给你一批可以逐个信任的样本；RUM 给你数千个需要聚合起来信任的样本。一个检测到"有什么变了"；另一个告诉你"它在影响谁，以及受影响者有什么共同点"。

## 实践中的可靠性闭环

这里是它变得实用的地方。这个闭环双向运行：反应式（synthetic 告警触发 -> 用真实用户数据来界定范围）与主动式（真实用户数据暴露出一个缺口 -> 把它编码成一个 check）。

### 反应式：在 synthetic 告警之后理解爆炸半径

每位 on-call 工程师都熟悉一个失败 check 之后的那阵手忙脚乱：这是真的吗？它真的重要吗？我能自己复现，还是能通过别人的代理复现？真实用户数据把这场挣扎变成一次查询。

场景：你在 `/checkout` 上的 browser check 从 Frankfurt probe 失败了。在 Frontend Observability 之前，下一步是猜测，但在 Grafana Cloud 中同时拥有两个信号时，工作流是这样的：

1. **check 失败。** Synthetic Monitoring 告警你 `/checkout` browser check 于 09:13 从 Frankfurt 失败。
2. **转向真实 session。** 顺着 Synthetic Monitoring 里的直接链接，直接跳到 Frontend Observability 中捕获的 session。我们专门构建了这条连接，以跳过手工匹配时间戳与翻找 URL。从这里，你可以看到可能是哪个页面出了这个问题、来自你浏览器 session 的 session replay，并点击 **Page** 按钮查看访问同一页面的真实用户 session。
3. **量化影响并寻找模式。** 现在你能看到在同一时间窗口内有多少真实用户遇到了错误，同样重要的是，受影响的 session 有什么共同点：同一个浏览器？同一个区域？同一个 JavaScript 错误？这些共性在你打开任何一条 trace 之前就缩小了根因范围。这是任何单个 session、任何 synthetic check 单独都无法告诉你的。
4. **确认根因。** 把真实用户遇到的错误与 check 中失败的断言做对比。如果原因位于前端之后，Grafana Cloud 的 [Knowledge Graph](https://grafana.com/docs/grafana-cloud/platform/knowledge-graph/?pg=from-failed-check-to-real-user-impact-pairing-synthetic-monitoring-and-frontend-observability-in-grafana-cloud&plcmt=in-text) 已经把 check 与前端应用映射到它们连接的服务，所以你能看到从失败旅程到后端服务的路径，而不必去问这是谁负责的。
5. **用数据行动，而不是凭直觉。** 现在你有了：

   - ***范围***：多少用户受影响
   - ***时长***：问题在真实世界中实际何时开始，而不只是你的 check 周期何时抓到它
   - ***严重程度***：用户经历的是什么，硬失败还是缓慢劣化

结果是：事故优先级与客户沟通变成数据驱动的。"自 09:07 起 checkout 流程对大约 8% 的 EU 用户已经劣化"作为第一条 Slack 消息，与"有个 check 失败了，正在调查"截然不同。

下图示意两种信号的分工，以及反应式 / 主动式双向闭环：

```
   ┌───────────────────────────────┐        ┌───────────────────────────────┐
   │ Synthetic Monitoring（主动）  │        │ Frontend Observability（RUM） │
   │ 受控实验                      │        │ 真实 session                  │
   ├───────────────────────────────┤        ├───────────────────────────────┤
   │ 同脚本 / 同目标 / 同 probe    │        │ 每个 session 都独一无二       │
   │ 唯一变量 = 运行时间           │        │ 设备/浏览器/网络/地域各异     │
   │                               │        │                               │
   │ 偏离基线 = 系统变了           │        │ 单条无意义，聚合后才浮现共性  │
   │ → 可信任到能据以告警          │        │ → 能回答"影响了谁、共性是什么"│
   │                               │        │                               │
   │ 能答：有什么变了？            │        │ 能答：谁受影响？共同点？      │
   │ 不能答：影响了多少人          │        │ 不能答：这是代码问题还是网络  │
   └───────────────┬───────────────┘        └───────────────┬───────────────┘
                   │                                        │
                   ▼  反应式（reactive）                    │
   ┌────────────────────────────────────────────────────────┐
   │ check 失败 → 直接链接跳到同一时间窗口的 session        │
   │   1. 告警：/checkout browser check @ Frankfurt 09:13   │
   │   2. 转向真实 session（免手工对时间戳 / 找 URL）       │
   │   3. 量化影响 + 找共性（浏览器 / 区域 / 同一 JS 错误）│
   │   4. 对比失败断言 ←→ 真实错误；Knowledge Graph 给路径  │
   │   5. 拿到 Scope / Duration / Severity 再决定优先级     │
   └────────────────────────────┬───────────────────────────┘
                                │
                                ▼  主动式（proactive）
   ┌────────────────────────────────────────────────────────┐
   │ 真实用户数据暴露缺口 → 把它编码成一个新的 check        │
   │   check 套件随真实流量演进，而不是随时间老化           │
   └────────────────────────────┬───────────────────────────┘
                                └──────▶ 回到 Synthetic Monitoring
```

> 💡 **译注**：这篇文章的价值在于它把"为什么要同时用 synthetic 和 RUM"讲成了一个**方法论问题**，而不是功能清单。核心洞见可以用一句话概括：**一个检测到"有什么变了"，另一个告诉你"它在影响谁、以及受影响者有什么共同点"**。展开几个关键点：① **"受控实验" vs "自然观察"** 这个类比非常准确，对应的是统计学里的实验设计与观察性研究的区别。synthetic check 的可信度来自**变量控制**——同脚本、同目标、同 probe，唯一变化的是时间，所以结果一偏离基线，就能确定"是系统变了"（这也是它能被 AI agent 用于推理的前提，文中特意提了这一点）。RUM 恰恰相反，每条 session 都有无数个混杂变量（设备、浏览器、网络、扩展），**单条 session 永远无法归因**——文中那句"没有任何单个 session 能告诉你一个问题出自你的代码、一次不稳定的连接，还是一个激进的浏览器扩展"就是这个意思。② **"金丝雀"的比喻也有边界**，而作者自己点出了这个边界：金丝雀能告诉你"空气坏了"，但不知道"有多少人受影响"。这个补充很重要，因为它避免了把 synthetic 说成万能。③ 三个缺口的排列很有层次：**覆盖缺口**（只测你想得到的）、**影响缺口**（不知爆炸半径）、**注意力缺口**（告警疲劳）。前两个是技术性缺口，第三个是**人的缺口**——但危害可能最大，因为"告警多到不再显得紧急"会导致真正的故障被忽略，这是一种**监控体系自身的失效**。④ 反应式工作流里有两个工程细节值得单独指出：一是**"直接链接跳过手工对时间戳"**——听起来是个小优化，但它消除了 on-call 最消耗精力的机械劳动；二是**第 5 步的 Severity 三元组**（Scope / Duration / Severity），这三个维度恰好是决定"要不要半夜叫醒人"的全部依据。⑤ 最有说服力的是那个对比：**"自 09:07 起 checkout 流程对大约 8% 的 EU 用户已经劣化"** vs **"有个 check 失败了，正在调查"**。前者可以直接用于客户沟通与优先级判断，后者只是把焦虑传递出去。⑥ 注意 **Duration 那一条的措辞**："问题在真实世界中实际何时开始，而不只是你的 check 周期何时抓到它"——这暗示了 synthetic 的一个固有盲区：check 是按周期跑的，两次运行之间的故障会被延后发现，而 RUM 是连续的。⑦ 最后，**主动式闭环（把 RUM 发现的缺口编码为新 check）** 才是"两者配成一对"真正成立的地方：它让 check 套件**随真实流量演进**，而不是随组织记忆衰减而老化。这也是文中最务实的一句话——"evolves with real traffic instead of aging against it"。

---

## 总结

**关键结论**

- "自 09:07 起 checkout 流程对大约 8% 的 EU 用户已经劣化"作为第一条 Slack 消息，与"有个 check 失败了，正在调查"截然不同
- Synthetic Monitoring 告警你 /checkout browser check 于 09:13 从 Frankfurt 失败
- 2. 转向真实 session

**行文脉络**

- 绿灯的 check 不意味着开心的用户
- 你的用户浏览器里实际在发生什么
- 实践中的可靠性闭环

*（本段由正文结构与核心要点自动整理。）*
