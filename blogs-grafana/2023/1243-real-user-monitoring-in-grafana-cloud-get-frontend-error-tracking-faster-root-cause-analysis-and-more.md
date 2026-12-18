# Grafana Cloud 中的真实用户监控：前端错误追踪、更快的根因分析，以及更多

> 原文标题：Real user monitoring in Grafana Cloud: Get frontend error tracking, faster root cause analysis, and more
> 原文链接：https://grafana.com/blog/real-user-monitoring-in-grafana-cloud-get-frontend-error-tracking-faster-root-cause-analysis-and-more/
> 发布日期：2023-07-20

---


## 核心要点

- 2. 识别、追踪并解决前端错误
- 3. 以端到端可见性调查前端问题
- 4. 在 Grafana 中查询、关联并可视化前端遥测数据
- 1. 只需在 Grafana Cloud 左侧垂直导航中，于 Observability 下找到 Frontend
- 2. 通过 Web 界面注册你的应用 URL

## 导读

Web 应用的前端是用户直接交互的那部分。它是你交付给客户的数字服务的「最后一公里」，与客户满意度和业务目标直接相关。了解 CPU 或内存这类性能指标是有帮助的，但归根到底，你最关心的是**用户体验有没有受影响**。（全文分 6 个小节展开。）

---

为了给你即时、清晰、可行动的洞察，让你真正了解 Web 应用真实终端用户的体验，我们很高兴宣布 Grafana Cloud Frontend Observability 正式可用（GA）——这是我们用于真实用户监控（RUM）的托管服务，扩展了 Grafana LGTM 技术栈的能力。这项服务对所有 Grafana Cloud 用户可用，包括我们慷慨的永久免费额度用户，它让你能够：

1. 监控前端健康状况。
2. 识别、追踪并解决前端错误。
3. 以端到端可见性调查前端问题。
4. 在 Grafana 中查询、关联并可视化前端遥测数据。

> 💡 **译注**：**RUM（Real User Monitoring，真实用户监控）** 与「合成监控（synthetic monitoring）」是两条互补的路子，理解它们的差别能解释本文很多设计：
>
> | 方面 | RUM | 合成监控 |
> |------|-----|---------|
> | 数据来源 | 真实用户在真实设备、网络上的真实访问 | 脚本化的探针在受控环境定时访问 |
> | 能看到什么 | 分布、长尾、地域/设备/版本差异 | 确定的基线，可预测、可对比 |
> | 看不到什么 | 没被访问的路径（无数据） | 用户实际感受（探针网络往往很干净） |
> | 典型指标 | Web Vitals（LCP/FID/CLS/TTFB） | 可用性、响应码、固定路径耗时 |
>
> RUM 的价值恰恰在于「脏数据」：它把慢的 5% 用户暴露出来，而这些用户在任何监控大盘上都是看不见的。代价是它需要把 SDK 埋进用户浏览器，于是有了文中后面的那些问题——错误难以收集、用户不主动上报、需要 session 与 trace 关联才能定位。

## 即时获得真实用户监控洞察

现代前端应用在终端用户设备上运行的代码越来越多，因此也越来越复杂。用户可能从各种设备、浏览器和操作系统访问你的站点，这让「始终保证兼容」几乎不可能。网络带宽与 CPU 不同的用户，体验到的性能也可能不同。前端依赖的第三方集成越来越多，又额外增加了出 bug 的风险。前端发生的事越多，可能出错的地方就越多。

[Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt) 通过在 Grafana Cloud 中开箱即用地测量并报告 [Web Vitals](https://grafana.com/docs/grafana-cloud/frontend-observability/navigate-frontend-observability/?pg=blog&plcmt=body-txt)——例如 Time to First Byte（TTFB）、Largest Contentful Paint（LCP）、First Input Delay（FID）与 Cumulative Layout Shift（CLS）——让你即时理解真实的终端用户体验。你还可以按任何对你的业务有意义的维度（设备类型、应用版本、session ID）对数据做「切片与分块」，并下钻查看某类用户如何与你的站点交互。

## 快速识别并解决前端错误

前端有时会产生错误，但因为它们跑在浏览器里，所以更难追踪、甚至更难被发现。雪上加霜的是，用户并不总会报告他们遇到的错误。即便他们报告了，获取更详细信息的流程也可能繁琐而笨重。

Frontend Observability 会基于相似性自动对错误分组，并按数量与频率排序，从而加快排障。随后你可以快速判断哪些页面 URL 与浏览器错误最多，并用上下文元数据（设备类型、应用版本、session ID、trace ID）调查每个错误事件。Frontend Observability 还通过解析 JavaScript 堆栈跟踪（stack trace）来降低 MTTR，让你能轻松把每个错误的源头收窄到具体的代码行。

## 以端到端可见性排查前端问题

面对一份 bug 报告时，你想知道导致该问题的具体情境与步骤，而这可能很有挑战、有时甚至不可能。

为了调查用户体验中出了什么问题，Frontend Observability 帮你找到具体的**用户会话（user session）**——也就是用户在有限时间内于你的 Web 应用上的行为旅程。例如，单个会话可以包含多次页面浏览、第三方内容请求、服务请求，以及点击这类用户动作。

Frontend Observability 还能按应用名、浏览器类型、时间范围等参数定位用户会话，以重建导致任何问题的具体事件时间线。随后该用户会话会在 Grafana Cloud 中与后端请求关联起来，提供丰富的上下文，帮助加快根因分析。

下图示意「前端会话 → 后端 trace」的关联关系：

```
  浏览器（Grafana Faro Web SDK）
  ┌──────────────────────────────────────┐
  │ session_id = abc-123                 │
  │  · page_view  /products             │
  │  · click      #recommend            │
  │  · fetch      /api/recs   ← error    │
  │      trace_id = 4bf92f...            │
  └────────────────┬─────────────────────┘
                   │ 上报（同一 session_id + trace_id）
                   ▼
  ┌────────────────────────────────────────────────────┐
  │ Grafana Cloud Frontend Observability               │
  │  · 错误详情  · session 时间线  · Web Vitals        │
  └────────────────┬───────────────────────────────────┘
                   │ 按 trace_id 关联
                   ▼
  ┌────────────────────────────────────────────────────┐
  │ 后端 trace（Tempo）                                │
  │  api-gateway → recs-service → cache                │
  │                                └── app.cache_hit=false │
  │  同一 session 前后发生的事，可以放在一条时间轴上   │
  └────────────────────────────────────────────────────┘

  关键：session ID 串「同一个用户的连续动作」，
        trace ID  串「一次请求穿越的所有服务」。
        两者都有，才能从「用户抱怨慢了」走到「哪行代码慢」。
```

## 在 Grafana 中查询并关联前端遥测

不同的受众可能对前端性能数据有不同的视图需求。例如 SRE 可能关注前端应用是否满足 SLA，而产品负责人可能想知道前端性能对转化率或其他业务 KPI 的影响。

Frontend Observability 的数据存储在 Grafana Cloud Logs——一个高度可扩展的日志监控方案，由 Grafana Loki 驱动，使用 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 查询。这让你能灵活地把日志形式的前端性能数据转换成与 Prometheus 兼容的指标，并创建自定义 Grafana 仪表盘，与团队和干系人分享。例如，你可以把前端性能数据与来自多个数据源的应用、业务与基础设施性能数据关联起来，获得「单一窗格」视图，看清软件性能如何影响业务表现。

## Frontend Observability 中的真实用户监控如何工作

设想你是一家电商公司，刚刚对推荐服务做了一个重大更新，希望提供更好的客户服务。发布几小时后，你收到一条告警：你的站点的 Web Vitals——First Contentful Paint（FCP）与 Time to First Byte（TTFB）——超出了推荐范围。

在 Frontend Observability 的概览页上，你很快注意到 FCP 与 TTFB 都是红色的。当你导航到错误区域，你还注意到若干与推荐列表 API 相关的错误。这帮你把问题域收窄到推荐服务。

当你点击查看某个错误时，你会看到对应的元数据，包括用户 session ID。从那里，你可以快速跳转到与该错误对应的用户会话，了解导致问题的用户动作。

要找根因，你想看端到端的 trace，这在 Grafana Cloud 中很容易做到。Frontend Observability 把前端用户会话与请求 trace 关联在同一个视图中，让你能在两者间轻松跳转。通过检查最长的 trace 以及与推荐服务相关的 span，我们看到 `app.cache_hit` 属性被置为 `false`，而 `app.products.count` 的值看起来极高。

接着你再看几个用户会话，发现这似乎是对推荐引擎的缓存命中方面出了某种问题。既然已把问题来源收窄，你可以轻松切换到后端推荐服务的日志和/或指标，弄清到底是什么引入了这么多延迟。在这个场景中，原因是缓存指数级增长导致的内存泄漏。

这个内存泄漏可能无限期地不被发现，因为促成它被发现的因素是用户的加载时长。有了 Frontend Observability，我们不仅能看到前端层面用户体验如何，还能无缝看到后端在发生什么，从而对端到端发生的一切有完整图景。

## 用 Frontend Observability 开始真实用户监控

Frontend Observability 现在对所有 Grafana Cloud 用户正式可用，包括我们慷慨的永久免费额度用户。要启用 Frontend Observability：

1. 只需在 Grafana Cloud 左侧垂直导航中，于 **Observability** 下找到 **Frontend**。
2. 通过 Web 界面注册你的应用 URL。
3. 按说明把 Grafana Faro Web SDK 加到你的应用中。
4. 享受开箱即用的终端用户体验洞察！

完整的实现细节与最佳实践，请参见我们的 [Frontend Observability 文档](https://grafana.com/docs/grafana-cloud/frontend-observability/?pg=blog&plcmt=body-txt)。

*还不是 Grafana Cloud 用户？你可以[注册一个免费账户](https://grafana.com/auth/sign-up/create-user?pg=blog-frontend-observability&plcmt=in-text)，其中包含每月 5 万次前端会话，以及更多。*

---

## 总结

**关键结论**

- 2. 识别、追踪并解决前端错误
- 3. 以端到端可见性调查前端问题
- 4. 在 Grafana 中查询、关联并可视化前端遥测数据

**行文脉络**

- 即时获得真实用户监控洞察
- 快速识别并解决前端错误
- 以端到端可见性排查前端问题
- 在 Grafana 中查询并关联前端遥测
- Frontend Observability 中的真实用户监控如何工作
- 用 Frontend Observability 开始真实用户监控

*（本段由正文结构与核心要点自动整理。）*
