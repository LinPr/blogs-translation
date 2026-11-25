# 如何入门前端可观测性：一个简短的 Grafana Faro 示例

> 原文标题：How to get started with frontend observability: A quick Grafana Faro example
> 原文链接：https://grafana.com/blog/how-to-get-started-with-frontend-observability-a-quick-grafana-faro-example/
> 发布日期：2025-04-24

---


## 核心要点

- Domains：输入你想监控的端点的 URL 或 IP 地址。QuickPizza 部署在本地 <http://localhost:3333，所以我们选这个 URL
- 这正是前端可观测性（frontend observability）的用武之地——它提供对用户交互与整站性能的可见性
- 我们将进一步了解前端可观测性是什么、它为什么重要，以及如何用 Grafana Faro 落地实现
- 此外，它还能提供关于网站健康度、性能、加载时间与响应性的宝贵数据
- 在 Grafana Labs，我们提供一套完整的前端可观测性方案，包含两个关键组件

## 导读

现代的云原生应用与 Web 浏览器高度复杂，这让你很难看清它们的性能状况。如果没有有效的方式来跟踪和度量前端性能，就会变得难以监控真实用户体验、发现关键问题、评估网站健康状况，以及确保功能处于最佳状态。（全文分 5 个小节展开。）

---

但如果你能实时看清用户正在经历什么，会怎样？这正是前端可观测性（frontend observability）的用武之地——它提供对用户交互与整站性能的可见性。

本文中，我们将进一步了解前端可观测性是什么、它为什么重要，以及如何用 Grafana Faro 落地实现。你也可以通过下方视频了解更多关于 Grafana Faro 的内容，并观看一个 demo。

## 什么是前端可观测性？

前端可观测性让你洞察真实用户如何浏览、如何与你的 Web 应用交互。它有助于发现并解决那些在开发与测试阶段可能不会暴露出来的问题。此外，它还能提供关于网站健康度、性能、加载时间与响应性的宝贵数据。

这些数据让开发者可以跟踪前端错误、更快地解决问题，并为他们的服务与应用确保尽可能好的终端用户体验。

## 认识 Grafana Faro

在 Grafana Labs，我们提供一套完整的前端可观测性方案，包含两个关键组件：

- **[Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt)**：一个用于采集并发送前端性能指标的开源 Web SDK。
- **[Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt)**：Grafana Cloud 中一个完全托管的端到端 RUM（真实用户监控）方案。

下面我们会重点细看 Faro，并演示如何用它从 Web 应用采集真实用户监控数据，再把这些数据传输到 Grafana Cloud。

Grafana Faro Web SDK 是一个轻量、高度可配置的 JavaScript agent，可直接集成进 Web 应用。它采集关键的可观测性数据，包括性能指标（例如 [web vitals](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/instrument/web-vitals/?pg=how-to-get-started-with-frontend-observability-a-quick-grafana-faro-example&plcmt=in-text)）、日志、异常、错误、用户事件与 Trace。

把 Faro 嵌入 Web 应用只需几行代码。它兼容所有基于浏览器的 Web 应用，并支持 React、Next.js 等流行的 JavaScript 框架，是一个适用于前端监控的多面手工具。

想进一步了解如何在你的项目中嵌入 Faro，请查阅我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/quickstart/?pg=blog&plcmt=body-txt)。

## 部署选项

Faro 采集到所需数据后，你有两种方式来管理与可视化这些数据：

- **开源方案**：你可以通过 Faro 采集数据，发送到 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)，与 Grafana 的 LGTM 栈无缝集成，构成全栈开源可观测性方案。
- **基于 Grafana Cloud 的托管方案**：你可以通过 Faro 采集数据，发送到 Grafana Cloud 中的托管端点，使用开箱即用的自动化 dashboard。用这个方案，你还能使用 Faro 中动态切换服务名（dynamically changing service names）等特性。

## 快速开始：用 Faro 给你的应用插桩

现在我们走一遍简短教程，演示如何[为你的应用插桩](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/instrument/faro/?pg=blog&plcmt=body-txt)。示例应用我们选用 [QuickPizza](https://github.com/grafana/quickpizza)——一个用于生成随机披萨搭配的 demo 应用。

### 1. 创建 Grafana Cloud 账号

要跟着本教程操作，你需要一个 Grafana Cloud 账号。如果还没有，可以今天就注册一个[免费 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。

### 2. 在 Grafana Cloud 中创建 Frontend Observability dashboard

在 Grafana Cloud UI 中，进入左侧面板并选择 **Frontend**。如果你第一次使用 Frontend Observability，会看到一个 **Start Observing** 按钮——点击它。否则你会直接进入一个可以点击 **Create New** 的页面。

### 3. 创建 Frontend Observability 应用

现在我们需要通过填入以下信息来配置 Frontend Observability 应用检查：

- **Application name**：起个名字。本例中我们选择 **QuickPizza:App**。
- **Domains**：输入你想监控的端点的 URL 或 IP 地址。QuickPizza 部署在本地 **<http://localhost:3333>**，所以我们选这个 URL。

### 4. 接入你的 Web 应用

你可以选择包类型：npm、yarn；如果你的项目没有包管理器，也可以用 CDN。我们将用 npm 安装 **faro-web-sdk** 与 **faro-web-tracing**，它们是给 Web 应用插桩的关键。在终端中安装它们。

```
# install globally
npm i @grafana/faro-web-sdk
npm i @grafana/faro-web-tracing
```

设置**采样率（sampling rate）**来决定监控多少比例的会话。可在 normal 与 persistent 会话之间选择。normal 会话在用户关闭标签页时结束；persistent 会话在浏览器关闭后仍继续跟踪。我们将使用默认的 100% 采样率。

### 5. 为 Faro 添加代码片段

现在转到你的代码库，添加一段简单的代码片段以启用自动插桩。出于安全考虑，不建议硬编码 URL，但为了本 demo，我们就这么做了。配置完成后，点击 **Continue**。

### 6. 可选的 source map 上传

上传 source map 能带来更好的错误跟踪——它显示原始源码而不是压缩后的代码。这是可选步骤，所以本例中我们直接点击 **Complete**。

### 7. 在 Grafana Cloud 中查看指标

设置完成后，你就可以在 Grafana Cloud Frontend Observability 的某个开箱即用 dashboard 中开始观察产出的指标了——这些 dashboard 会自动为用户生成。

这些 dashboard 展示了许多关键性能指标，能帮助开发团队定位问题、更快排障并优化整体用户体验。第一行展示页面加载与 web vitals，包括：

- [TTFB](https://web.dev/articles/ttfb)：Time to First Byte（首字节时间）
- [FCP](https://web.dev/articles/fcp)：First Contentful Paint（首次内容绘制）
- [CLS](https://web.dev/articles/cls)：Cumulative Layout Shift（累积布局偏移）
- [LCP](https://web.dev/articles/lcp)：Largest Contentful Paint（最大内容绘制）
- [FID](https://web.dev/articles/fid)：First Input Delay（首次输入延迟）
- [INP](https://web.dev/articles/inp)：Interaction to Next Paint（交互到下次绘制）

后续图表展示页面加载、错误与页面性能。

想了解更多关于 Frontend Observability 开箱即用 dashboard 的内容，请查阅[我们的文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/performance/?pg=how-to-get-started-with-frontend-observability-a-quick-grafana-faro-example&plcmt=in-text)。

## 小结

前端可观测性是监控真实用户行为不可或缺的一环。借助 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt)，你可以毫不费力地采集关键的前端可观测性指标并发送到 Grafana Cloud，确保你对最关键服务的性能拥有所需的可见性。

想了解更多，请访问我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability?pg=how-to-get-started-with-frontend-observability-a-quick-grafana-faro-example&plcmt=in-text)。你也可以浏览 [Grafana Play 上的这个 dashboard](https://play.grafana.org/a/grafana-kowalski-app)，其中包含了示例。

如果你想超越真实用户监控、在问题触达用户之前主动测试服务，可以探索 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=how-to-get-started-with-frontend-observability-a-quick-grafana-faro-example&plcmt=in-text)——一个从 20 多个全球位置持续检查你应用的合成监控服务。想了解更多，请参阅[我们的技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=how-to-get-started-with-frontend-observability-a-quick-grafana-faro-example&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意 Faro 的两条数据落地路径，以及"前端 SDK"与"后端观测"的分界：

```
        浏览器（真实用户）                        后端
  ┌──────────────────────────┐
  │  你的 Web 应用           │
  │  ┌────────────────────┐  │   路径 A（开源）
  │  │ faro-web-sdk       │  │   ┌──────────────┐   LGTM 栈
  │  │ faro-web-tracing   │──┼──▶│ Grafana Alloy│──▶ Loki/Tempo/
  │  │  · web vitals      │  │   └──────────────┘   Mimir/Pyroscope
  │  │  · logs / errors   │  │
  │  │  · exceptions      │  │   路径 B（托管）
  │  │  · user events     │──┼──┐
  │  │  · traces          │  │  │   ┌──────────────────────────┐
  │  └────────────────────┘  │  └──▶│ Grafana Cloud 托管端点   │
  │   session / sampling     │      │ + 开箱即用 dashboard     │
  └──────────────────────────┘      │ + 动态服务名             │
                                    └──────────────────────────┘
```

> 💡 **译注**：Faro 采集的是**浏览器侧**信号，与后端 OTel 采集的服务端信号是互补关系：一次页面加载在前端会看到 TTFB/FCP/LCP/INP，在后端只会看到若干 HTTP span。要把两侧串起来，靠的就是 `faro-web-tracing` 发出的 trace 与后端通过 `traceparent` 传播的上下文对齐——这也是为什么第 4 步除了 `faro-web-sdk` 还要装 `faro-web-tracing`。

> 💡 **译注**：normal 与 persistent 会话的差别会直接影响指标口径：normal 会话在关闭标签页时结束，所以"会话时长"会偏短但更贴近真实访问；persistent 会话跨浏览器重启继续累计，适合观察"同一用户长期的体验退化"。选错会让人误判 CLS 这类累积型指标的严重程度。

---

## 总结

**关键结论**

- Domains：输入你想监控的端点的 URL 或 IP 地址。QuickPizza 部署在本地 <http://localhost:3333，所以我们选这个 URL
- 这正是前端可观测性（frontend observability）的用武之地——它提供对用户交互与整站性能的可见性
- 我们将进一步了解前端可观测性是什么、它为什么重要，以及如何用 Grafana Faro 落地实现

**行文脉络**

- 什么是前端可观测性？
- 认识 Grafana Faro
- 部署选项
- 快速开始：用 Faro 给你的应用插桩
- 小结

*（本段由正文结构与核心要点自动整理。）*
