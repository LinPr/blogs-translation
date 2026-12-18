# 在网络层优化应用性能：Frontend Observability 推出 HTTP Performance Insights

> 原文标题：Optimize application performance at the network layer: introducing HTTP Performance Insights in Frontend Observability
> 原文链接：https://grafana.com/blog/optimize-application-performance-at-the-network-layer-introducing-http-performance-insights-in-frontend-observability/
> 发布日期：2025-08-27

---


## 核心要点

- 你发现结账流程有 15% 的放弃率
- HTTP Performance Insights 提供对你应用 HTTP 请求的全面视图，让你实时监控请求质量并检测瓶颈
- single endpoint 视图提供请求级的粒度，展示单个请求、它们的性能特征与耗时拆分
- 这种细节层次让精准排障成为可能
- 是图片资源造成了性能瓶颈吗？

## 导读

设想你是一位前端工程师，正在监控一个电商应用的用户体验。你发现结账流程有 15% 的放弃率。你的 API 响应不稳定。用户很沮丧，而你正淹在数据和复杂查询里，试图弄清楚原因。听起来很熟悉？（全文分 3 个小节展开。）

---

你可以用 real user monitoring（RUM）判断*发生了什么*——看页面加载时间、错误数、用户会话等等。但当性能问题来袭时，你还需要知道*为什么*发生、以及*该把优化精力放哪里*。

这正是 [HTTP Performance Insights](https://grafana.com/whats-new/2025-07-21-http-performance-insights/?pg=blog&plcmt=body-txt) 的用武之地，它是 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?pg=blog&plcmt=body-txt) 中的一个新功能。用 HTTP Performance Insights，你能超越基础指标，获得暴露可执行信号的聚合视图，从而在网络层快速定位并解决应用性能问题。

下面我们会介绍 HTTP Performance Insights 的关键特性，并让你先看一眼我们正在 Frontend Observability 中构建的、更广泛的性能智能平台。

## HTTP Performance Insights：清晰、可执行的数据，带来结果

HTTP Performance Insights 提供对你应用 HTTP 请求的全面视图，让你实时监控请求质量并检测瓶颈。团队可以用 HTTP Performance Insights 主动识别性能问题、在它们影响用户体验之前就把它们解决掉，而不是被动救火。

### 聚焦网络层的性能 dashboard

HTTP Performance Insights 界面展示的不只是原始数字，还有健康指示、颜色编码与其他趋势分析特性，把注意力引导到最重要的事情上。

开始调查时，导航到 Frontend Observability 中的 **HTTP** 标签页。你可以用 dashboard 顶部的指标——包括 **total requests（总请求数）**、**error totals（错误总数）** 与 **error rate（错误率）**——来评估后端响应能力，并主动识别、解决影响前端性能的问题。你也可以参考 **time to first byte（首字节时间）** 与 **transfer size（传输大小）**，找出更多优化机会。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F7d8f1c53c1%2Fhttp-performance-insights-top.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

这些顶层指标下方的可执行拆分，帮你优先定位最大的问题。可排序的表格能精确指出最慢的 endpoint、最大的请求与最容易出错的调用。有了这些数据，你就能快速回答这类问题：

- 是图片资源造成了性能瓶颈吗？
- 是不是某个特定的 API endpoint 产生了大部分用户错误？
- 哪些域名消耗的带宽最多？

时间序列可视化让你跟踪趋势，并快速把问题与潜在原因关联起来。你也可以寻找错误的聚集，把问题与部署、流量尖峰或外部依赖关联起来。

### 深入剖析有问题的 endpoint

当你定位到一个错误率偏高的 endpoint，可以下钻做细粒度分析。**single endpoint** 视图提供请求级的粒度，展示单个请求、它们的性能特征与耗时拆分。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2Fb52b0c9af7%2Fhttp-performance-insights-drilldown.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

这种细节层次让精准排障成为可能。你能精确看到哪些请求是离群值、理解请求大小的分布规律，并把性能与具体用户会话或地理区域关联。同样丰富的一整套可视化在这个聚焦层级也适用，所以无论你是看全局还是调查某个具体问题，分析能力都是一致的。

## 开始使用 HTTP Performance Insights

HTTP Performance Insights 现已公开预览。你可以在 Grafana Cloud Frontend Observability 中导航到 **HTTP** 标签页来使用它。该功能会自动分析你已有的 HTTP 请求数据，因此无需额外的插桩。

我们建议你先浏览 HTTP 总览来识别性能模式与有问题的 endpoint。然后，你可以用下钻能力调查具体问题，并把它们与用户影响关联起来。

## 接下来

HTTP Performance Insights 是我们在 Grafana Cloud Frontend Observability 中构建更广泛性能智能能力的第一步。我们目前正在加入以下特性，它们同样会提供可执行视图，帮你把性能指标与用户体验关联起来：

- **Page Performance Insights**：对加载、渲染与 Web Vitals 做全面分析，并带资源利用率拆分
- **Resource Loading Intelligence**：深入可见静态资源、它们对性能的影响，以及优化机会
- **Integrated User Experience Views**：基于时间线的分析，展示性能问题如何影响真实用户旅程

我们是带着用户需求来构建的——所以欢迎你的反馈！

想了解更多关于 HTTP Performance Insights 的信息，请访问我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/http-insights/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意从「发现问题」到「定位到单个请求」的下钻路径：

```
 ① 顶层指标（健康总览）
 ┌──────────────────────────────────────────────────────────────┐
 │ total requests   error totals   error rate   TTFB   transfer │
 │   1.2M ▲12%        3,481 ▲40%     0.29% ▲      420ms   1.8MB │
 └───────────────────────────┬──────────────────────────────────┘
                             ▼
 ② 可执行拆分（先解决最大的问题）
 ┌──────────────────────────────────────────────────────────────┐
 │ 最慢 endpoint        │ 最大请求          │ 最易出错调用        │
 │ /api/checkout  2.1s  │ /img/hero.jpg 4MB │ /api/cart 1,203 次 │
 │ /api/search    1.8s  │ /video/promo 9MB  │ /api/auth   890 次 │
 └───────────────────────────┬──────────────────────────────────┘
                             ▼
 ③ 时间序列（关联外部事件）
 ┌──────────────────────────────────────────────────────────────┐
 │ 错误数                                                        │
 │  ▲        ┌─┐                                                 │
 │  │        │ │      ┌─┐        ← 错误聚集与 v2.3.1 部署时间吻合  │
 │  │   ┌─┐  │ │      │ │                                          │
 │  └───┴─┴──┴─┴──────┴─┴────────▶ 时间                         │
 │        ↑ 部署 v2.3.0    ↑ 部署 v2.3.1                        │
 └───────────────────────────┬──────────────────────────────────┘
                             ▼
 ④ single endpoint 视图（请求级）
 ┌──────────────────────────────────────────────────────────────┐
 │ /api/cart 的单个请求                                          │
 │ req#1  200  180ms  ██                                         │
 │ req#2  200  210ms  ██                                         │
 │ req#3  500  3.2s   ████████████████  ← 离群值                 │
 │         └ 可关联：用户会话 / 地理区域 / 请求大小               │
 └──────────────────────────────────────────────────────────────┘
```

每一层回答不同的问题：①「整体健康吗」②「先修哪个」③「什么时候变的」④「具体是哪一次请求」。

> 💡 **译注**：**必须先分清 RUM 与「网络层洞察」的分工，否则会误以为这是两个竞争的功能**。RUM（real user monitoring）回答的是**用户体验层面**的问题：页面加载用了多久、LCP 是多少、用户点了什么、有没有报错。它的视角是**浏览器里的用户**。而 HTTP Performance Insights 聚焦的是**网络层**——每一个 HTTP 请求本身的质量：打了哪个域名、多大、多久、状态码是什么。**这个层级差很重要**，因为一个用户体验问题可以来自完全不同的层：LCP 差可能是因为一张 4MB 的 hero 图（网络层）、也可能是因为 JS 主线程被阻塞（渲染层）、也可能是因为首屏接口慢（后端层）。RUM 告诉你"LCP 是 4.2 秒"，但它不会告诉你"是这张图太大"。**文中"beyond basic metrics"就是这个意思**——不是替代 RUM，而是补上 RUM 看不到的那一层。

> 💡 **译注**：**五个顶层指标里，`TTFB` 与 `transfer size` 的加入是最能体现"网络层"定位的**。`total requests` / `error totals` / `error rate` 这三个是通用的 RED 类指标，任何服务都能采。但 **TTFB（time to first byte）** 测量的核心是**后端开始响应的时间**——它把"网络传输慢"和"服务器算得慢"区分开了：TTFB 高说明是服务端慢（或 TLS 握手/连接建立慢），TTFB 正常但总时长高说明是**传输慢或响应体太大**。**transfer size** 则直接指向"体积"这个维度。**这两个指标配在一起，正好构成一个判断矩阵**：TTFB 高 + size 小 → 服务端问题；TTFB 低 + size 大 → 优化传输（压缩、CDN、换格式）；两个都高 → 先看服务端再谈体积。**这就是"可执行"三个字的实际含义**——它不只告诉你"慢"，而是把"慢"拆成了两个可以分别下手的方向。

> 💡 **译注**：**"无需额外插桩"这句是产品设计上的关键决定，值得说明它为什么能成立**。Frontend Observability 本身就是个 RUM 服务——它在浏览器里跑了一段 JS，采集页面加载、会话、错误等数据。**而任何 RUM agent 都必然会看到页面发出的每一个 HTTP 请求**（`fetch`、`XHR`、资源加载），因为那是它工作的一部分。所以"HTTP 请求数据"本来就在收集，只是之前没有被单独拿出来做分析视图。**这对你的实践含义有两点**：第一，**接入是零成本的**，如果你的应用已经在用 Frontend Observability，这个功能立刻可用；第二，**数据覆盖面受限于浏览器能看到什么**——它看到的是**浏览器发出的请求**，不是服务端的处理细节。所以它不能替代服务端的 tracing，两者视角互补。

> 💡 **译注**：**"按最慢/最大/最易出错三个维度排序"这个设计，其实隐含了一套排障优先级方法论**。注意它不是"按平均耗时排序"——平均值是排障里最容易骗人的统计量。**为什么用"最慢（slowest）+ 最大（largest）+ 最易出错（most error-prone）"这三把不同的尺子**？因为它们对应三种完全不同的根因类型：**最慢**指向"少数请求极慢"（通常是长尾、超时、慢查询）；**最大**指向"体积问题"（图片未压缩、JSON 冗余、缺分页）；**最易出错**指向"功能缺陷"（某个 endpoint 的 bug）。**如果你只用平均值，这三种情况会被混在一起**：1% 的请求慢 10 秒，在平均值里可能只体现为 +100ms，看起来"还行"，但那 1% 正是放弃结账的用户。**这也是为什么表格要"可排序"**——排序就是换尺子的动作。

> 💡 **译注**：**"错误聚集（clusters of errors）与部署时间对齐"这一条，是全文最有操作价值的一句，也是最容易做错的一句**。逻辑很简单：如果错误在某时刻突增，第一反应应该是"那时候有什么变了"。而最常变的**就是部署**。所以把错误曲线和部署标记画在同一个时间轴上，一眼就能看出因果。**但要做对有个前提：你的部署必须被记录成"事件"**，否则时间轴上没有标记，这个方法就退化成"靠记忆猜"。Grafana 里这对应 **annotations**（注释）——CI/CD 在每次部署时打一个 annotation，之后所有图表都能对齐看。**这是一个投入极小、回报极大的实践**，值得优先做。顺便说，文中的措辞是"correlate（关联）"而不是"cause（因果）"——这个用词很准确，因为错误与部署同时发生也可能只是巧合（比如两者都由同一个外部因素触发），**相关性是线索，不是结论**。

---

## 总结

**关键结论**

- 你发现结账流程有 15% 的放弃率
- HTTP Performance Insights 提供对你应用 HTTP 请求的全面视图，让你实时监控请求质量并检测瓶颈
- single endpoint 视图提供请求级的粒度，展示单个请求、它们的性能特征与耗时拆分

**行文脉络**

- HTTP Performance Insights：清晰、可执行的数据，带来结果
- 开始使用 HTTP Performance Insights
- 接下来

*（本段由正文结构与核心要点自动整理。）*
