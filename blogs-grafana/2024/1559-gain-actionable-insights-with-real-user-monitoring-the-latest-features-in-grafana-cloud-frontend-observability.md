# 用真实用户监控获得可操作的洞察：Grafana Cloud Frontend Observability 的最新特性

> 原文标题：Gain actionable insights with real user monitoring: the latest features in Grafana Cloud Frontend Observability
> 原文链接：https://grafana.com/blog/gain-actionable-insights-with-real-user-monitoring-the-latest-features-in-grafana-cloud-frontend-observability/
> 发布日期：2024-08-27

---


## 核心要点

- 举个例子：你想采集 Web 应用中 50% 用户会话的遥测以减少支出
- 看看这条告警，我们可以看到「cart」页面正在出现性能问题：它被服务的耗时慢于 2100 ms，而 800 ms 才是「良好」性能的阈值
- 在这里我们能确认这次页面加载耗时超过 2 秒
- 这条 Trace 明确告诉我们时间花在哪、异常点在何处：Discount 服务花了 1 秒钟来计算购物车的折扣
- 1. 在 Grafana Cloud 左侧垂直导航中，只需在 Observability 下找到 Frontend

## 导读

当今可观测性团队面临的最大挑战之一，是获得对云原生应用的端到端可见性，其中包括现代浏览器前端。缺少这种可见性，你就可能为糟糕的终端用户体验打开大门——它们会损害客户满意度、降低搜索引擎可发现性，并干扰整体业务目标。（全文分 4 个小节展开。）

---

这正是我们用 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=gain-actionable-insights-with-real-user-monitoring-the-latest-features-in-grafana-cloud-frontend-observability&plcmt=in-text) 要解决的挑战。它由 [Grafana Faro](https://github.com/grafana/faro-web-sdk) 驱动——一个用于对基于 JavaScript 的浏览器应用进行插桩的开源 Web SDK——是一个托管的真实用户监控（RUM）方案，能对你的 Web 应用的终端用户体验提供即时、可操作的洞察。

借助 Frontend Observability，你可以度量并报告 Web vitals，例如页面加载时间、可交互性与视觉稳定性，以确保为用户提供尽可能好的体验。你还可以获得真实用户与应用前端交互的端到端视图，并对前端错误进行聚合、分诊与优先级排序，以更快排障。

本篇博文中，我们将探讨 Grafana Cloud Frontend Observability 的一些最新更新，包括：

- 通过与 [Grafana Cloud Application Observability](https://grafana.com/products/cloud/application-observability/?pg=gain-actionable-insights-with-real-user-monitoring-the-latest-features-in-grafana-cloud-frontend-observability&plcmt=in-text)（一个开箱即用的 APM 方案，用于降低 MTTR、提升应用可靠性）的原生集成，实现前后端信号更紧密的关联
- 上传私有 source map 的新能力
- 对可观测性成本更好的控制

> #### *什么是 Grafana Faro？*
>
> *在深入细节与 Frontend Observability 最新更新之前，先理解 Grafana Faro Web SDK 会有帮助——它是一个高度可配置的开源 JavaScript agent。你可以轻松把这个 agent 嵌入 Web 应用，收集 RUM 数据，例如性能指标、日志、异常、事件与追踪。Faro 于 2022 年推出，是监控 Web 应用性能、发现前端错误、追踪用户行为以更快定位与解决问题的强大工具。*

## 关联前后端信号

从在 Grafana Cloud 中推出 [Frontend Observability](https://grafana.com/blog/2023/05/02/gain-real-user-monitoring-insights-with-grafana-cloud-frontend-observability/?pg=gain-actionable-insights-with-real-user-monitoring-the-latest-features-in-grafana-cloud-frontend-observability&plcmt=in-text) 与 [Application Observability](https://grafana.com/blog/2023/11/14/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/?pg=gain-actionable-insights-with-real-user-monitoring-the-latest-features-in-grafana-cloud-frontend-observability&plcmt=in-text) 的第一天起，我们就为这两个方案准备了一个关键工作流：在后端（APM）信号与前端（RUM）信号之间做关联、补上下文并相互跳转。这是任何可观测性策略的重要组成部分，因为它让你能更快定位性能问题的根因。而为了在 Grafana Cloud 中促成这种无缝集成，你只需在 Application Observability 配置中[勾选一个框](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/configure/?pg=gain-actionable-insights-with-real-user-monitoring-the-latest-features-in-grafana-cloud-frontend-observability&plcmt=in-text#include-web-applications-and-mobile-devices)，把 Web 应用纳入你的体验。

Frontend Observability 与 [Grafana Faro Web SDK](https://github.com/grafana/faro-web-sdk) 自诞生起就一直在用 OpenTelemetry JavaScript 库做分布式追踪。得益于近期的进展，用户现在可以利用用户会话与 trace 标识符，更顺畅地从前端事务跳转到后端事务。

我们来走一个例子。想象你收到一个关于首字节时间（[TTFB](https://web.dev/ttfb/)）过大的告警，这意味着后端生成响应文档耗时过长。

众所周知，在线购物时速度很重要；它是一个功能性需求。没有速度，用户可能干脆去别处下单，这意味着你的转化率——衡量应用把用户转化为采取期望行动的指标——会成比例下降。

看看这条告警，我们可以看到「cart」页面正在出现性能问题：它被服务的耗时慢于 2100 ms，而 800 ms 才是「良好」性能的阈值。

接下来，我们可以从 Frontend Observability 的顶层菜单进入用户会话（user sessions）来调查 TTFB 问题。让我们更细致地看其中一个用户会话。

在用户会话中，我们会看到用户操作应用期间记录的事件时间线。我们可以用过滤器把范围缩小到只保留与 cart 页面的交互。想了解更多页面加载指标，可以展开 `/cart` 页面的「Page Load」行。

在这里我们能确认这次页面加载耗时超过 2 秒。现在，我们可以点击 Trace ID 旁的 **Services** 按钮，直接跳到 Grafana Cloud Application Observability 中查看后端 Trace。

### 在后端服务中定位根因

点击那个 **Services** 按钮后，我们进入 Application Observability，作用域已经定位到该后端服务以及产生那条页面加载指标时记录的 Trace。

这条 Trace 明确告诉我们时间花在哪、异常点在何处：Discount 服务花了 1 秒钟来计算购物车的折扣。根因就在这里。而且，得益于 Trace 上的领域特定属性，我们有足够的上下文，用一个测试用例复现问题。

### 获得所有已发现服务的统一视图

我们再看另一个场景，说明如何结合使用 Application Observability 与 Frontend Observability 来更快定位与解决问题。

你现在可以在 Application Observability 中查看并排查网站与移动应用，并看到一个集中列表，列出所有向 Grafana Cloud 发送分布式追踪的服务。想了解如何把网站与移动应用纳入 Application Observability 配置，请参阅我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/manual/configure/?pg=gain-actionable-insights-with-real-user-monitoring-the-latest-features-in-grafana-cloud-frontend-observability&plcmt=in-text#include-web-applications-and-mobile-devices)。

你前端服务的 RED 指标现在会在 Application Observability 中呈现。注意到上面截图里升高的错误率了吗？我们点击图表或顶部的操作按钮，开始调查这些错误。

在这条 Trace 中，我们可以看到来自前端的调用进来并执行了 `ads_for_product` 端点。然后，一个到数据库的内部事务失败了。我们来看看附带的事件。

在这里，我们可以看到异常的确切原因与堆栈跟踪——这是可以用来修复问题的信息。另外，为了理解用户如何与应用交互，我们可以查看根 Span。如果 Application Observability 检测到一条源自前端的 Trace，它会生成一个 **Session for this span** 按钮，让你快速跳转到通过真实用户监控记录的用户会话。

通过建立这些双向工作流，Grafana Cloud Application Observability 与 Frontend Observability 让你得以关联前后端信号。

## 在保持可见性的同时控制成本

我们理解采集*所有东西*可能并不划算——所以你现在可以全局设置采样因子来控制采集多少遥测数据。在使用 [`parentbased_always_on`](https://opentelemetry.io/docs/languages/sdk-configuration/general/#otel_traces_sampler) 采样器时，这同样适用于你的后端服务。

举个例子：你想采集 Web 应用中 50% 用户会话的遥测以减少支出。初始化 Web SDK 时，你只需设置一个参数即可做到。

## 上传私有 source map

当你打包 JavaScript 代码时，通常会尝试混淆代码、对第三方隐藏原始代码，以把安全风险降到最低并保护知识产权。但一旦发生错误，你仍然希望获得关于问题的最大上下文，包括 Frontend Observability 捕获错误的详细堆栈跟踪。

传统上，Frontend Observability 靠抓取 source map 来动态地把栈帧还原成原始表示——但这要求这些 source map 在互联网上公开可访问。

现在情况变了：**你可以通过接入你喜欢的打包器，在构建过程中把私有 source map 上传到 Grafana Cloud**。这意味着你的代码保持私密*并且*你仍能获得所需的可见性。

想进一步了解私有 source map 上传，请参阅我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/sourcemap-upload-plugins/?pg=gain-actionable-insights-with-real-user-monitoring-the-latest-features-in-grafana-cloud-frontend-observability&plcmt=in-text)。

## 开始使用 Frontend Observability

如果你还没开始，在 Grafana Cloud 中上手 Frontend Observability 快速而简单。要启用 Frontend Observability：

1. 在 Grafana Cloud 左侧垂直导航中，只需在 **Observability** 下找到 **Frontend**。
2. 通过 Web 界面创建一个应用。
3. 按说明把 Grafana Faro Web SDK 加入你的应用。
4. 享受开箱即用的终端用户体验洞察！

完整的实施细节与最佳实践，请参阅我们的 [Frontend Observability 文档](https://grafana.com/docs/grafana-cloud/frontend-observability/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手前端可观测性最简单的方式。我们提供慷慨的永久免费额度，每月含 50,000 个用户会话等。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=frontend-observability&plcmt=hero-btn-1)**！*

下图示意前后端信号的双向关联路径（RUM ↔ APM）：

```
  浏览器（真实用户）
  ┌──────────────────────────────────────────────────────────────┐
  │  Grafana Faro Web SDK（基于 OTel JS 库）                     │
  │    · Web vitals（TTFB / LCP / INP / CLS）                    │
  │    · 用户会话（session）+ trace id                           │
  │    · 日志 / 异常 / 事件                                      │
  └───────────────────────────┬──────────────────────────────────┘
                              │ 发送 RUM 数据
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  Grafana Cloud Frontend Observability                        │
  │    · 用户会话列表 → 事件时间线 → 过滤到 /cart 页面           │
  │    · Page Load 行展开 → 查看 TTFB = 2100ms（阈值 800ms）     │
  │    · [ Services ] 按钮 ← Trace ID                            │
  └───────────────────────────┬──────────────────────────────────┘
                              │ ① 前端 → 后端（点 Services）
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  Grafana Cloud Application Observability（APM）              │
  │    · 按服务 + trace 定位                                     │
  │    · 火焰图/Trace 视图：Discount 服务耗时 1s ← 根因          │
  │    · 前端服务的 RED 指标也在其中呈现                         │
  │    · 事件里的 exception + stack trace                        │
  │    · [ Session for this span ] 按钮                          │
  └───────────────────────────┬──────────────────────────────────┘
                              │ ② 后端 → 前端（点 Session）
                              └──────────▶ 回到用户会话（RUM）

  成本控制：采样因子（全局）
  ┌──────────────────────────────────────────────────────────────┐
  │  Web SDK 初始化时设置一个参数 → 例如只采集 50% 用户会话      │
  │  后端配合 parentbased_always_on，保证追踪链路不被采样打断    │
  └──────────────────────────────────────────────────────────────┘

  Source map 两种模式对比
  ┌────────────────────────────┬─────────────────────────────────┐
  │ 旧：公开抓取 source map    │ 新：构建时上传私有 source map   │
  ├────────────────────────────┼─────────────────────────────────┤
  │ source map 必须公网可访问  │ 接入打包器，构建时上传          │
  │ → 原始码等同暴露           │ → 代码保持私密                  │
  │ → 有知识产权与安全风险     │ → 仍可获得原始栈帧              │
  └────────────────────────────┴─────────────────────────────────┘
```

> 💡 **译注**：这条「前端 → 后端 → 前端」的双向跳转之所以能成立，靠的是两个标识符贯穿全链路：**session id**（Faro 记录的用户会话）与 **trace id**（OTel 分布式追踪）。前端页面加载会带上 trace context 发往后端，后端服务用同一个 trace id 记录 Span，于是两边可以互相定位。也正因如此，文中提到采样因子时特意点出后端要用 `parentbased_always_on`——如果后端自行采样，就可能丢掉前端那条 trace 对应的后端 Span，双向跳转直接断链。另外私有 source map 上传解决的是个很实际的矛盾：既要混淆代码保护知识产权，又要在出错时看到原始栈帧，而把 source map 放公网等于把混淆的意义抵消掉。

---

## 总结

**关键结论**

- 举个例子：你想采集 Web 应用中 50% 用户会话的遥测以减少支出
- 看看这条告警，我们可以看到「cart」页面正在出现性能问题：它被服务的耗时慢于 2100 ms，而 800 ms 才是「良好」性能的阈值
- 在这里我们能确认这次页面加载耗时超过 2 秒

**行文脉络**

- 关联前后端信号
- 在保持可见性的同时控制成本
- 上传私有 source map
- 开始使用 Frontend Observability

*（本段由正文结构与核心要点自动整理。）*
