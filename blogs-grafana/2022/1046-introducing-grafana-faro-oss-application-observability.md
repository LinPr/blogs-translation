# 正式发布 Grafana Faro：一个面向前端应用可观测性的开源项目

> 原文标题：Introducing Grafana Faro, an open source project for frontend application observability
> 原文链接：https://grafana.com/blog/introducing-grafana-faro-oss-application-observability/
> 发布日期：2022-11-03

---

## 核心要点

- Grafana Labs 在 ObservabilityCON 2022 主题演讲上发布 **Grafana Faro**，一个面向前端应用可观测性的开源项目，首批交付物是高度可配置的 **Faro Web SDK**。
- 只需**两行代码**即可接入；SDK 自动采集错误、日志与性能指标（如 web vitals），并补齐 metadata 方便检索。
- SDK 内置**基于 OpenTelemetry 的预配置 tracing 系统**与自动插桩，同时提供手动插桩 API，并提供事件 API 用于还原用户操作路径。
- 数据默认经 **Grafana Agent**（需启用 app agent receiver 集成）转发，最终进入 Prometheus、Grafana Loki 或 Grafana Tempo，与后端、基础设施数据做关联。
- 同时推出了由 Faro 驱动的 **Grafana Cloud Frontend Application Observability** 托管服务，当时处于 private beta；Cloud 侧由一个专用 Collector 处理数据并落成日志与 trace。

## 导读

前端一直是可观测性三件套里最模糊的一段：浏览器里跑着几百 KB 的 SPA，但你不知道用户是否报错、首屏是否卡顿。Faro 的思路是把这个盲区接进已有的 LGTM 链路——SDK 在浏览器里采数据，Grafana Agent 负责接收转发，最后落到 Loki / Tempo / Prometheus，和已有的后端信号放在一起看。文章交代了 Faro 是什么、SDK 的默认能力清单、托管版的数据走向，以及 private beta 的申请方式。如果你在评估「前端 RUM 要不要自己搭」，这篇能给出架构层面和落地成本层面的初步判断。

---

今天，在 [ObservabilityCON 2022 主题演讲](https://grafana.com/blog/2022/11/02/observabilitycon-2022-announcements)期间，我们宣布了一个面向前端应用可观测性的新开源项目 [Grafana Faro](https://github.com/grafana/faro-web-sdk)。这个项目以一个高度可配置的 Web SDK 起步，它给 Web 应用插桩、抓取可观测性信号。这些前端遥测数据随后可以和后端、基础设施数据关联起来，构成无缝的全栈可观测性。

为什么需要 Faro，为什么是现在？

现代浏览器前端非常复杂。我们从简单的内联脚本走到了复杂的单页应用，里面包含大量组件与优化——然后把它们部署到用户的浏览器里。而我们并没有可见性：不知道有没有报错，也不知道应用性能是否良好。**你没法修复你没有在跟踪的东西。**

这正是 Faro 的用武之地。

## 什么是 Grafana Faro？

当我们开始探索前端应用可观测性时，起步方式和我们的很多项目一样：从开源开始。[Grafana Faro](https://grafana.com/oss/faro/) 是一个开源项目，让你能收集 Web 应用前端健康状况的数据。

设想这样一个场景：你运营一家网店，希望顾客在黑色星期五这类大型活动期间能正常访问——那时流量可能暴涨 100 倍。

你已经在用 Grafana 监控基础设施，用 [OpenTelemetry](https://grafana.com/oss/opentelemetry/) 监控 API。但前端呢？也就是顾客真正在用的那部分系统？

Grafana Faro 提供了一个开源 JavaScript 库——Grafana Faro Web SDK，你可以把它加进前端应用。它会自动开始收集日志、错误与性能指标（例如 web vitals），补上 metadata 让有用条目更容易被找到，然后转发给 Grafana Agent（需启用 app agent receiver 集成），再由 Agent 把数据送入 Prometheus、Grafana Loki 或 Grafana Tempo。

![Faro 的采集链路：浏览器里的 SDK 自动采集日志、错误与性能数据，经 Grafana Agent 的 app agent receiver 接收，再分流写入 Loki、Tempo、Prometheus，与后端信号并入同一套查询。](/images/posts/grafana/1046-introducing-grafana-faro-oss-application-observability/01-faro-flow.svg)

Faro 还提供事件 API，可用于捕获用户事件、还原顾客在你的应用里的操作路径。当你想理解用户如何与应用交互、如何使用它时，这非常有用。

但不止于此。Grafana Faro Web SDK 自带大量开箱可用的特性：

- 两行代码即可完成接入
- 轻量
- 自动插桩，可捕获错误、日志与性能指标
- 基于 OpenTelemetry 的预配置 tracing 系统，带自动插桩
- 易于使用的手动插桩 API
- 完全可定制、可扩展

更多信息请查阅 Grafana Faro Web SDK 的[配置文档](https://grafana.com/docs/agent/latest/configuration/integrations/integrations-next/app-agent-receiver-config/)与[快速上手](https://github.com/grafana/faro-web-sdk/blob/main/docs/sources/tutorials/quick-start-browser.md)。

## Grafana Cloud 中由 Faro 驱动的前端应用可观测性

接下来，我们希望让真实用户监控（RUM）变得前所未有地简单。因此在我们的全托管可观测性产品 Grafana Cloud 上，我们正在逐步推出由 Grafana Faro 驱动的 Frontend Application Observability 服务。

机制很简单：完成配置后，Grafana Faro Web SDK 把数据发送到 Grafana Cloud 中的 Frontend Application Observability Collector，在那里被处理并保存为日志与 trace，随后即可在你的 Grafana Cloud 实例中分析。

这项新的 Frontend Application Observability 服务当时处于 private beta，将向所有 Grafana Cloud 用户开放，这样你无需操心基础设施与安全问题，可以专注于开发应用和决定要采集哪些数据。

## 加入 Grafana Cloud 前端应用可观测性 private beta

现在就想试用我们的托管 RUM 服务？[报名 Frontend Application Observability private beta 计划](https://forms.gle/G3GiBpgnuxwKoKAs8)。

我们会通知你是否入选。如果没有入选也不必担心，等集成进入 public beta 时我们一定会通知你。

获得 private beta 访问权限后，配置 Grafana Faro 非常简单：

- 在 Grafana Cloud stack 中登记你的应用 URL
- 把 [Grafana Faro Web SDK](https://github.com/grafana/faro-web-sdk/blob/main/docs/sources/tutorials/quick-start-browser.md) 加入你的应用
- 享受 Grafana Cloud 中 Grafana Faro 带来的好处

## 进一步了解 Grafana Faro

我们致力于为开源社区做贡献，把自己的工程与运维经验投入到打造一个易用的前端监控方案上。

现在就试试 [Grafana Faro](https://github.com/grafana/faro-web-sdk)；想了解更多，请看我们的 [Grafana Faro 文档](https://grafana.com/docs/grafana-cloud/faro-web-sdk/)。

> 💡 **译注**：为什么 Faro 要绕一层 Grafana Agent，而不是让浏览器直接把数据发到 Loki 或 Tempo？原因有三：一是**凭据不能下发到浏览器**——把后端写入凭证塞进前端 JS 等于公开；二是浏览器侧需要**批量、重试、限流与 CORS 终结**，这些正是 Agent 的职责；三是 Agent 已经以 DaemonSet 或 sidecar 形式存在，复用它意味着前端信号与后端信号**共享同一套 collector 配置与标签体系**，关联才做得起来。托管版把这一层换成 Cloud 里的专用 Collector，逻辑是一样的，只是运维责任转移给了 Grafana。

---

## 总结

- **Faro 解决的是「浏览器里没有可见性」这个具体缺口**：从「出了问题只能等用户投诉」变成「SDK 自动上报错误、日志、web vitals」。
- **架构上是接进现有 LGTM 链路，而不是另建一套**：SDK → Grafana Agent → Loki / Tempo / Prometheus，复用已有的存储与查询，前端的 trace 才能和后端的 trace 关联起来。
- **接入成本是它最重要的卖点**：两行代码，OpenTelemetry 的 tracing 默认就绪，自动插桩覆盖错误、日志、性能，需要更细的埋点再用手动 API 或事件 API 补。
- **两种落地形态**：自托管（Faro 开源 + 自己的 Agent）与 Grafana Cloud 托管服务（专用 Collector，当时是 private beta），后者把基础设施与安全责任交给平台。
- 一句话：Faro 把 RUM 从「单独买一个前端监控工具」变成「LGTM 栈上多接一个数据源」。
