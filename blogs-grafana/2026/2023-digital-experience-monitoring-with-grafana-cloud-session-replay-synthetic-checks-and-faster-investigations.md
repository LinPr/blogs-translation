# Grafana Cloud 的数字体验监控：Session Replay、synthetic check 与更快的调查

> 原文标题：Digital Experience Monitoring with Grafana Cloud: Session Replay, synthetic checks, and faster investigations
> 原文链接：https://grafana.com/blog/digital-experience-monitoring-with-grafana-cloud-session-replay-synthetic-checks-and-faster-investigations/
> 发布日期：2026-09-14

---


## 核心要点

- 可调速度：从 0.25x 一直到 16x，让快速扫过较长的 session 变得容易
- 播放控制：播放、暂停，以及向前/向后跳十秒
- 跳过无活动段：越过录像中安静的片段，让你专注于重要内容
- 分享按钮：复制指向回放中某个具体时刻的链接，这样你能把问题发生的精确那一秒发给同事
- 私有信息在客户端被脱敏（masked），这意味着它永远不会被发送到 Grafana Cloud，但你仍然可以清晰地跟随鼠标移动与 DOM 操作

## 导读

我们的 session 已经填充好了，我们可以选一个来回放。私有信息在客户端被脱敏（masked），这意味着它永远不会被发送到 Grafana Cloud，但你仍然可以清晰地跟随鼠标移动与 DOM 操作。查看 session 录像有两种方式：你可以直接从 session 详情页打开一个 session，或点击绿色按钮在新标签页中打开播放器。我们推荐第二种方式，因为它让你把录像与始终与播放器状态同步的完整用户旅程并排观看。（全文分 1 个小节展开。）

---

回放播放器让你完全掌控播放：

- **播放控制**：播放、暂停，以及向前/向后跳十秒
- **可调速度**：从 0.25x 一直到 16x，让快速扫过较长的 session 变得容易
- **跳过无活动段**：越过录像中安静的片段，让你专注于重要内容
- **分享按钮**：复制指向回放中某个具体时刻的链接，这样你能把问题发生的精确那一秒发给同事

在侧边，你能看到带时间戳的用户旅程，显示用户和浏览器各自在经历什么。你也可以从这个视图里看到错误、直接跳到它们，并按错误过滤与排序。

这里正是 Session Replay 真正强大的地方。因为回放与你的既有 Faro 遥测相关联，你可以从 dashboard 上的一个前端错误直接跳到那个 session 的回放，看清用户在错误发生时究竟在做什么，然后进一步深入到相关联的 traces。

想进一步了解 Frontend Observability 中的 Session Replay，请看[这篇博客](https://grafana.com/blog/visual-playback-of-the-user-journey-introducing-session-replay-in-grafana-cloud-frontend-observability/?pg=digital-experience-monitoring-with-grafana-cloud-session-replay-synthetic-checks-and-faster-investigations&plcmt=in-text)与我们的[技术文档](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/session-replay/?pg=digital-experience-monitoring-with-grafana-cloud-session-replay-synthetic-checks-and-faster-investigations&plcmt=in-text)。

## Synthetic Monitoring 与 Frontend Observability：合在一起更好

Grafana Cloud Synthetic Monitoring 对你的关键用户旅程运行自动化 check，让你在真实用户遇到问题之前就捕获它；而 Grafana Cloud Frontend Observability 捕获你的真实用户实际在经历什么，把前端性能变成你可以度量并据此行动的东西。两者合在一起[构成了 Grafana Cloud 中数字体验监控（Digital Experience Monitoring）的基础](https://grafana.com/blog/from-failed-check-to-real-user-impact-pairing-synthetic-monitoring-and-frontend-observability-in-grafana-cloud/?pg=digital-experience-monitoring-with-grafana-cloud-session-replay-synthetic-checks-and-faster-investigations&plcmt=in-text)，既给你主动式的视角，也给你真实世界的视角，来看用户的数字体验。

我们最近让在调查问题时于 Synthetic Monitoring 与 Frontend Observability 之间来回切换变得更容易了，实现了从某个 synthetic check 到前端体验、再到其背后 traces 的端到端关联。

每次 Synthetic Monitoring browser check 运行时，它都会被动地创建一个与之匹配的 Frontend Observability session，而这个 session 是一次对真实用户旅程的完全可控、可重复的运行。现在，你可以从 check 内部直接调出 Frontend Observability 数据作为上下文，并直接跳到那次运行所创建的确切 session。一旦进入那个 session，你就能访问 session replay、用户旅程与 traces。

下图示意 Synthetic Monitoring 与 Frontend Observability 如何通过 session 打通：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ Synthetic Monitoring（主动式）                               │
   │   定时运行 browser check → 走一遍关键用户旅程                │
   │        │                                                     │
   │        │ 每次运行「被动创建」一个匹配的 session              │
   │        ▼                                                     │
   │   Frontend Observability session（可控、可重复的一次运行）   │
   │        ├── session replay（回放，客户端已脱敏）              │
   │        ├── 用户旅程（带时间戳，用户侧 + 浏览器侧）           │
   │        ├── 错误（可跳转、可过滤、可排序）                    │
   │        └── traces（关联到后端调用链）                        │
   └──────────────────────────────────────────────────────────────┘

   ┌──────────────────────────────────────────────────────────────┐
   │ 反向：从真实用户侧进入                                       │
   │   Faro 遥测 → dashboard 上的前端错误                         │
   │        │ 点击                                              │
   │        ▼                                                     │
   │   该 session 的回放 → 看清用户错误时在做什么 → 深入 traces   │
   └──────────────────────────────────────────────────────────────┘

   两条路径汇合于同一份 session 数据：
   主动发现（synthetic）＋ 真实体验（RUM/Faro）＝ 数字体验监控基础
```

> 💡 **译注**：这篇的技术核心是一个不太显眼但很聪明的设计：**synthetic check 每次运行都"顺带"生成一个 Frontend Observability session**。这句话值得多想一会儿。传统上，synthetic check 和 RUM 是两套彼此隔离的数据：check 告诉你"我模拟的这次访问失败了"，RUM 告诉你"真实的用户在经历什么"，但两者对不上号，因为 check 的那次运行在 RUM 侧根本没有记录（它不是真实用户）。而把每次 check 运行变成一条有完整 session 的数据，就等于**让合成流量具备了真实流量的可调查性**——你可以打开那个 session 的 replay、看用户旅程、下钻到 traces，就像对待一个真实用户一样。这解决了 synthetic 监控长期以来的一个痛点：check 失败了，你只知道"失败了"，不知道"失败时页面上是什么样子"。几个操作细节：① **脱敏在客户端完成**，这是硬性要求——如果先发到服务端再脱敏，敏感数据已经离开浏览器了，合规上就说不清了。② **推荐新标签页打开播放器**，因为要"并排"看录像与用户旅程，且旅程始终与播放器状态同步；在同一页面里做这件事空间不够。③ 播放器的最长速度 **16x** 配合"跳过无活动段"这两个功能是为同一个目的服务的：真实 session 里大量时间是在等待和犹豫，不做时间压缩根本看不完。④ 分享按钮复制的是"**指向某个具体时刻**"的链接，这个小设计对协作至关重要——往下传"你看 2 分 13 秒那里"比传"你看这个 session"有效得多。

---

## 总结

**关键结论**

- 可调速度：从 0.25x 一直到 16x，让快速扫过较长的 session 变得容易
- 播放控制：播放、暂停，以及向前/向后跳十秒
- 跳过无活动段：越过录像中安静的片段，让你专注于重要内容

**行文脉络**

- Synthetic Monitoring 与 Frontend Observability：合在一起更好

*（本段由正文结构与核心要点自动整理。）*
