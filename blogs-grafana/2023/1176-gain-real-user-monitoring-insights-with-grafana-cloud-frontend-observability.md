# 用 Grafana Cloud Frontend Observability 获得真实用户监控洞察

> 原文标题：Gain real user monitoring insights with Grafana Cloud Frontend Observability
> 原文链接：https://grafana.com/blog/gain-real-user-monitoring-insights-with-grafana-cloud-frontend-observability/
> 发布日期：2023-05-03

---


## 核心要点

- 点击其中某个错误，比如 Request failed with status code 500，就能看到该错误事件的更多细节，包括它发生在哪个页面、哪种浏览器里
- 1. 在 Grafana Cloud 左侧垂直导航的 Apps 下找到 Frontend
- 2. 通过 Web 界面注册你的应用 URL
- 3. 按照说明把 Grafana Faro Web SDK 加入你的应用
- 4. 享受对前端应用行为与性能的开箱即用洞察！

## 导读

在 ObservabilityCON 2022 上，我们[宣布](https://grafana.com/blog/2022/11/02/introducing-grafana-faro-oss-application-observability/?pg=gain-real-user-monitoring-insights-with-grafana-cloud-frontend-observability&plcmt=in-text)了 Grafana Cloud Frontend Observability 的限量私密预览计划——这是我们用于真实用户监控（RUM）的托管服务。今天，我们很高兴推出公开预览计划，让所有 Grafana Cloud 用户都能使用 Frontend Observability，包括我们慷慨的永久免费方案用户。只需在 Grafana Cloud UI 左侧导航的 **Apps** 下找到 **Frontend**，点击进入即可完成配置。（还不是 Grafana Cloud 用户？你可以现在就注册一个[免费账户](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=frontend-monitoring-public-preview)。）（全文分 5 个小节展开。）

---

[Grafana Cloud Frontend Observability](https://grafana.com/docs/grafana-cloud/frontend-observability/?pg=blog&plcmt=body-txt) 由我们用于遥测采集的开源 Web SDK [Grafana Faro](https://github.com/grafana/faro-web-sdk) 驱动，为研发、运维与 SRE 团队开箱即用地提供其 Web 应用真实终端用户体验的洞察，并让他们能快速理解与解决未捕获的错误。

## 什么是前端可观测性，为什么重要？

简单来说，前端可观测性就是把核心可观测性概念应用到客户端应用的性能问题排查上，揭示以其他任何方式都无法观测或诊断的用户问题。出色的用户体验需要高性能的前端应用，但前端正变得越来越复杂、越来越脆弱：它们运行在不同的设备、浏览器与操作系统上，还依赖各种第三方集成。而且由于部分代码运行在客户端，调试起来可能非常困难。

一段时间以来，使用 Grafana Cloud 监控其后端服务的客户一直希望有一个工具，能发现并理解前端应用中的问题。借助 Grafana Cloud Frontend Observability，我们很高兴能为客户提供他们一直想要的东西：一套无缝、精心设计的工作流，用于理解错误及其相关性、监控事务性能，并用 [Web Vitals](https://web.dev/vitals/) 量化网站质量——Web Vitals 是 Google 制定的一组标准，用来定义何为良好的用户体验。

> 💡 **译注**：真实用户监控（RUM，Real User Monitoring）采集的是真实用户在真实设备与网络环境下的体验数据，与合成监控（Synthetic Monitoring，如 k6 脚本）相对。前者反映实际分布，后者便于稳定复现。Frontend Observability 正是 RUM 在 Grafana Cloud 中的产品化形态。

## 用 Error Awareness 更快地给前端错误定优先级并修复

无论测试覆盖率（被持续测试的应用代码占总代码的比例）多高，错误总会发生。但当存在大量独立的错误事件时，很难厘清所有错误并安排排查优先级。Frontend Observability 中的 Error Awareness 会智能地把相似错误归为一组，并允许你一路下钻到具体代码行进行调查，最终缩短平均修复时间（MTTR）。（我们目前从前端错误起步，计划把这一能力扩展到通过 tracing 捕获的异常。）

在下面的示例中，我们用 Error Awareness 功能定位并解决「grafana-oncall-dev」应用中的一个错误。

在过滤器中选中应用名「grafana-oncall-dev」后，你立刻会得到该应用中发生的所有未处理 Javascript 错误列表。错误会被自动聚合到一个视图中，先去重，再按出现次数加权。

点击其中某个错误，比如 *Request failed with status code 500*，就能看到该错误事件的更多细节，包括它发生在哪个页面、哪种浏览器里。

继续向下滚动就能看到堆栈信息，从而知道该从代码的什么地方开始排查。Frontend Observability 会访问源站、利用 sourcemap 把压缩过的堆栈重建为原始堆栈，从而把一份难以阅读的堆栈变成可读的堆栈。结果呢？你能快速定位错误根因，更快地解决它。

## 分析前端错误

进入排查流程、获得类似洞察的另一条路径是 Errors 页面，它提供「grafana-oncall-dev」应用中所有错误的高层数据，例如错误随时间的变化、Top 错误、Top URL 与 Top 浏览器。这有助于你轻松识别重要错误、降低噪声。

## 用前端数据构建自定义 Grafana 仪表盘

Frontend Observability 的数据存储在 Grafana Cloud Logs 中——这是一个高度可扩展的日志方案，由 Grafana Loki 驱动，使用 [LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=gain-real-user-monitoring-insights-with-grafana-cloud-frontend-observability&plcmt=in-text) 查询。因此，你可以用自己的前端数据构建自定义 Grafana 仪表盘，实现更灵活、更全面的报表与分析。

下面是一个基于原始数据构建的 Grafana 仪表盘示例，它总结了网站上某次具体用户会话的信息。

下图示意前端遥测数据的采集与落库链路：

```
  浏览器                     Grafana Faro SDK            Grafana Cloud
  ┌──────────────┐          ┌──────────────────┐       ┌──────────────────┐
  │ 页面加载     │          │ 采集 Web Vitals  │       │ Frontend         │
  │ JS 错误      │─────────▶│ 采集错误+堆栈    │──HTTP─▶│ Observability    │
  │ 用户交互     │          │ 采集会话/页面    │       │   ↓              │
  │ fetch/XHR    │          │ 关联 session id  │       │ Grafana Cloud    │
  └──────────────┘          └──────────────────┘       │ Logs (Loki)      │
                                                       └────────┬─────────┘
                                                                │ LogQL
                                                       ┌────────▼─────────┐
                                                       │ 预置视图 +       │
                                                       │ 自定义 Dashboard │
                                                       └──────────────────┘
```

SDK 端负责采集，Cloud 端负责聚合与展示，原始数据同时可用于 LogQL 自定义分析。

## 立即试用 Grafana Cloud Frontend Observability

Frontend Observability 现已面向所有 Grafana Cloud 客户开放，包括永久免费方案用户，处于[公开预览](https://grafana.com/docs/release-life-cycle/?pg=blog&plcmt=body-txt)阶段。上手很简单：

1. 在 Grafana Cloud 左侧垂直导航的 **Apps** 下找到 **Frontend**。
2. 通过 Web 界面注册你的应用 URL。
3. 按照说明把 Grafana Faro Web SDK 加入你的应用。
4. 享受对前端应用行为与性能的开箱即用洞察！

完整的实施细节与最佳实践见 [Frontend Observability 文档](https://grafana.com/docs/grafana-cloud/frontend-observability/?pg=blog&plcmt=body-txt)。

在准备向所有 Grafana Cloud 用户正式提供该功能的过程中，我们很期待为 Frontend Observability 增加更多特性。在此之前，我们很想听听你对 Frontend Observability 的看法，以及你希望接下来看到哪些功能。欢迎来 [Grafana Labs Community Slack](https://grafana.slack.com/archives/C048UH68BM5) 的 #Faro 频道直接与我们交流。

*还不是 Grafana Cloud 用户？你可以* *[注册免费账户](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=frontend-monitoring-public-preview)* *，其中包含 10k metrics、50GB logs、50GB traces 等额度。*

---

## 总结

**关键结论**

- 点击其中某个错误，比如 Request failed with status code 500，就能看到该错误事件的更多细节，包括它发生在哪个页面、哪种浏览器里
- 1. 在 Grafana Cloud 左侧垂直导航的 Apps 下找到 Frontend
- 2. 通过 Web 界面注册你的应用 URL

**行文脉络**

- 什么是前端可观测性，为什么重要？
- 用 Error Awareness 更快地给前端错误定优先级并修复
- 分析前端错误
- 用前端数据构建自定义 Grafana 仪表盘
- 立即试用 Grafana Cloud Frontend Observability

*（本段由正文结构与核心要点自动整理。）*
