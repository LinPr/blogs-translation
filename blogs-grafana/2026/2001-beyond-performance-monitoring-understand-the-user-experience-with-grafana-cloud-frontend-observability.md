# 超越性能监控：用 Grafana Cloud Frontend Observability 理解用户体验

> 原文标题：Beyond performance monitoring: Understand the user experience with Grafana Cloud Frontend Observability
> 原文链接：https://grafana.com/blog/beyond-performance-monitoring-understand-the-user-experience-with-grafana-cloud-frontend-observability/
> 发布日期：2026-07-20

---


## 核心要点

- 你的 Time to First Byte 低于 200ms
- 你的支持团队正在接收关于某个表单"就是不工作"的工单——而你完全不知道是哪一个
- 这正是 Grafana Cloud Frontend Observability 被构建来提供的可见性
- 你已经优化了 Largest Contentful Paint
- 你的 Lighthouse 评分是绿的

## 导读

你已经优化了 [Largest Contentful Paint](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/instrument/web-vitals/?pg=beyond-performance-monitoring-understand-the-user-experience-with-grafana-cloud-frontend-observability&plcmt=in-text#largest-contentful-paint-lcp)。你的 [Time to First Byte](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/instrument/web-vitals/?pg=beyond-performance-monitoring-understand-the-user-experience-with-grafana-cloud-frontend-observability&plcmt=in-text#time-to-first-byte-ttfb) 低于 200ms。你的 [Lighthouse](https://developer.chrome.com/docs/lighthouse/overview) 评分是绿的。然而，你的结账转化率正在悄悄下滑。东南亚有一部分用户在流失。你的支持团队正在接收关于某个表单"就是不工作"的工单——而你完全不知道是哪一个。（全文分 2 个小节展开。）

---

传统的前端性能监控告诉你应用是否快。它不告诉你人们在使用它时是否**真的成功**。它无法揭示哪些工作流在失败、哪些用户群受影响，或者某个 JavaScript 错误是否正悄悄阻止客户完成最重要的那些动作。

我们把这件事称为**用户体验**：人们能否成功完成他们来到你应用想要完成的任务。这正是 Grafana Cloud Frontend Observability 被构建来提供的可见性。本文中我们将探索 Frontend Observability 如何通过用户动作追踪、地理位置洞察，以及一个以影响而非数量为优先的重新设计的错误视图，帮助你理解用户的体验。

## 性能监控只解决了问题的一半

性能监控的理由已经非常确立。用户会离开慢页面。加载时间与转化率、跳出率相关。Core Web Vitals 存在，是因为 Google 与整个 web 行业都认识到页面速度是用户体验的**代理指标（proxy）**，也是值得优化的重要事项。

但"代理"是关键。性能监控被构建出来是为了回答一个问题："我的应用交付内容有多高效？"对于真正驱动产品结果的那些问题来说，它是错误的工具："用户是否完成了构建出来的流程？哪些交互正在崩？我的应用对每个地方、每个人都一样能用吗？"

而这些问题其实是关于用户健康度、以及用户是否达成目标、是否碰到摩擦、是否在无声失败。做了多年性能工具的前端工程师都知道这个缺口。一个页面可以很快，但仍然坏着。整体错误率可以很低，但对某个特定群体而言却是灾难性的。一个工作流在 staging 看起来没问题，在生产却失败，而任何性能 dashboard 永远不会暴露原因。

填补这个缺口需要另一种可见性。你需要看到用户在做什么、在哪里做，以及是什么阻止了他们。这就是 Grafana Cloud Frontend Observability 帮助你完成的转变。

## 用户动作：追踪最重要的那些工作流

页面浏览量与会话数告诉你用户访问了你的应用。它们不告诉你用户在那里做了什么、是否完成了什么，或者在哪儿卡住了。

Frontend Observability 中的[用户动作（User actions）](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/instrument/user-actions/?pg=beyond-performance-monitoring-understand-the-user-experience-with-grafana-cloud-frontend-observability&plcmt=in-text)让你为定义产品成功的具体交互加埋点：一次搜索提交、一个结账步骤、一次表单保存、一次文件上传、一次特性触发。一旦加上埋点，每个动作都会出现在 Frontend Observability 的时间线中，并附带完整的信号上下文——错误、网络请求、日志事件与性能数据——于是你看到的不只是"某个动作发生了"，而是它周围发生的一切。

下图示意"性能指标"与"用户体验"两种可见性的观察角度差异：

```
   ┌──────────────────────────────────────────────────────────┐
   │  性能监控看到的（单页、聚合、代理指标）                  │
   │   LCP 2.1s ✔   TTFB 180ms ✔   Lighthouse 95 ✔           │
   │   → 结论：应用很快                                        │
   └──────────────────────────────────────────────────────────┘
                            ✕ 看不到下面这层
   ┌──────────────────────────────────────────────────────────┐
   │  用户体验看到的（按动作、按人群、按失败）                │
   │                                                          │
   │  user action: checkout_step_2                           │
   │    ├─ 成功率：全局 97% ／ 东南亚 62%  ← 聚合掩盖的灾难  │
   │    ├─ 关联错误：JS error "form not submitted"           │
   │    ├─ 网络请求：POST /orders 超时（仅该区域）           │
   │    └─ 地理：SG/MY/TH 集中                               │
   │                                                          │
   │  → 结论：页面很快，但一群人无法完成购买                  │
   └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇讲的是可观测性里一个很经典的陷阱，值得单独点出来：**聚合指标会掩盖局部灾难**。文中举的例子非常具体——整体错误率低、Lighthouse 全绿，但东南亚用户 62% 完不成结账，问题可能只是某个区域到 `POST /orders` 的网络超时，或某个只在特定 locale/设备上触发的 JS 错误。用平均错误率去看，这点量会被稀释成看不见的噪声。所以从"性能"到"体验"的转变，本质上是三个维度的切换：**从页面到动作**（不再问"这页加载多快"，改问"这一步成功了吗"）、**从聚合到分群**（按地区、设备、用户群切开看）、**从代理到结果**（Core Web Vitals 是速度的代理，转化/完成率才是结果本身）。文中"performance monitoring was built to answer one question"这句值得记住——它提示工具的设计初衷决定了它的盲区：性能工具的数据模型天生是"按页面/按请求"聚合的，没有"用户动作"这个第一类实体，所以你再怎么翻性能 dashboard 也问不出"哪个表单坏了"。这也是为什么需要专门为"动作"建埋点，而不是指望从现有性能数据里推导。

---

## 总结

**关键结论**

- 你的 Time to First Byte 低于 200ms
- 你的支持团队正在接收关于某个表单"就是不工作"的工单——而你完全不知道是哪一个
- 这正是 Grafana Cloud Frontend Observability 被构建来提供的可见性

**行文脉络**

- 性能监控只解决了问题的一半
- 用户动作：追踪最重要的那些工作流

*（本段由正文结构与核心要点自动整理。）*
