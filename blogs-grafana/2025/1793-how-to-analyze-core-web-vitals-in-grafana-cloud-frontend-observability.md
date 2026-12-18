# 如何在 Grafana Cloud Frontend Observability 中分析 Core Web Vitals

> 原文标题：How to analyze Core Web Vitals in Grafana Cloud Frontend Observability
> 原文链接：https://grafana.com/blog/how-to-analyze-core-web-vitals-in-grafana-cloud-frontend-observability/
> 发布日期：2025-07-15

---


## 核心要点

- 为保证良好的用户体验，FCP 应低于 1.8 秒
- 为获得最佳体验，LCP 应在页面开始加载后 2.5 秒内发生
- 为保证良好性能，应尽量把 TTFB 控制在 800 毫秒以内
- CLS 分数低于 0.1 视为良好
- 好的 INP 应低于 200 毫秒

## 导读

前端开发最大的挑战之一，是理解用户实际如何使用体验你的应用。加载慢、布局抖动、对用户交互响应迟缓——如果无人察觉，这些问题会悄悄侵蚀用户体验。（全文分 3 个小节展开。）

---

这正是 [Grafana Cloud Frontend Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=blog&plcmt=body-txt) 发挥作用的地方。

Frontend Observability 是一个托管式的真实用户监控（RUM）服务，为 Web 应用的最终用户体验提供即时、清晰、可行动的洞察。Grafana Cloud Frontend Observability 与 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt) Web SDK 帮你采集并可视化 RUM 数据，如性能指标、日志、异常、事件和 Trace。

只需极少配置，开发者就能立即获得对真实前端性能的洞察，包括页面加载行为、Core Web Vitals、日志、会话数据和错误追踪。本文聚焦这些 dashboard 中用于评估 Web 应用用户体验最关键的部分之一：Core Web Vitals 区块。

理解 Core Web Vitals 各项指标，能帮你识别瓶颈、做有针对性的改进，交付更快、更稳定、响应更灵敏的用户体验。

## Core Web Vitals：概览与分析方式

Core Web Vitals 由 [Google 创建](https://developers.google.com/search/docs/appearance/core-web-vitals)，用于衡量 Web 页面在真实世界中的加载性能、交互性和视觉稳定性方面的用户体验。这些指标为"交付出色 Web 体验所必需的质量信号"提供了标准化指引。

Core Web Vitals 是 Grafana Cloud Frontend Observability dashboard 中最早可用的指标之一。它们帮你衡量站点加载多快、加载过程中多稳定，以及对用户交互的响应多灵敏。

Grafana Faro 使用 Google 的 [web-vitals JavaScript 库](https://github.com/GoogleChrome/web-vitals)采集这些指标。这些指标通过从 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的查询，在开箱即用的 Frontend Observability dashboard 中自动可视化。

为便于解读，dashboard 使用了清晰的颜色编码：绿色表示性能良好，黄色表示需要改进，红色表示性能差。它还提供标记和条状指示，以可视化方式展示阈值以及当前值在量程上的位置。

下面我们逐一拆解每项 Core Web Vital 衡量什么，以及如何解读与优化它。

### Time to First Byte（TTFB）

我们看到的第一个 Core Web Vital 指标是 [TTFB](https://web.dev/articles/ttfb)，即 Time to First Byte（首字节时间）。它衡量从发起请求到收到响应第一个字节之间的时间。该指标反映服务器开始响应的快慢。根据 [Google](https://web.dev/articles/ttfb) 的说法，TTFB 受以下阶段影响：重定向时间、service worker 启动时间（若适用）、DNS 查询、连接与 TLS 协商，以及最后的请求阶段直到响应的第一个字节到达。

TTFB 偏高通常表明后端延迟、网络延迟，或服务器配置效率低。为保证良好性能，应尽量把 TTFB 控制在 800 毫秒以内。你可以通过优化后端处理、实施有效缓存策略、使用内容分发网络（CDN）来降低 TTFB。此外，降低连接建立与后端的延迟也能降低 TTFB。

### First Contentful Paint（FCP）

First Contentful Paint，即 [FCP](https://web.dev/articles/fcp)，衡量浏览器渲染出 Document Object Model（DOM）中任何内容（如文本、图片或 SVG 元素）所需的时间。它让你了解用户导航到页面后多快能看到屏幕上出现东西。

快速的 FCP 能让站点感觉更快、更灵敏，在较慢的网络或设备上尤其明显。为保证良好的用户体验，FCP 应低于 1.8 秒。要改善 FCP，应减少阻塞渲染的资源、优先加载可见内容，并移除未使用的 CSS 与 JavaScript。

### Largest Contentful Paint（LCP）

Largest Contentful Paint，即 [LCP](https://web.dev/articles/lcp)，衡量视口内最大的可见元素（如图片或标题）完全渲染所需的时间。它是最清晰地指示"页面内容何时对用户变得有用"的指标之一。

为获得最佳体验，LCP 应在页面开始加载后 2.5 秒内发生。可以通过压缩图片等大体积资源、降低服务器响应时间、消除阻塞渲染的 JavaScript 或 CSS 来改善性能。

### Cumulative Layout Shift（CLS）

Cumulative Layout Shift，即 [CLS](https://web.dev/articles/cls)，衡量页面生命周期内内容发生意外移动的总量。这些布局偏移会让用户很沮丧，尤其是当他们正要点某个突然移动的内容时。

CLS 分数低于 0.1 视为良好。要把布局偏移降到最低，应为图片和视频定义尺寸、预加载字体以避免晚加载导致的跳变，避免在已有元素上方注入内容却不预留空间。另一个保持低 CLS 分数的有效技巧，是确保你的 Web 页面有资格使用前进/后退缓存（bfcache）。

### Interaction to Next Paint（INP）

Interaction to Next Paint，即 [INP](https://web.dev/articles/inp)，衡量从用户交互到下一次视觉更新绘制到屏幕之间的时间。INP 捕捉整个会话期间的所有交互，并反映其中最慢的一次（排除离群值），因此是对响应性的整体度量。

好的 INP 应低于 200 毫秒。你可以通过消除长 JavaScript 任务、延迟非关键工作、优化更新渲染的方式与时机来改善 INP。

***注**：Frontend Observability 用户可能注意到他们的 dashboard 里还有另一项 Core Web Vital：First Input Delay，即 [FID](https://web.dev/articles/fid)，它捕捉用户首次与页面交互到浏览器响应之间的时间。Google 已经[正式用 INP 替代](https://web.dev/blog/inp-cwv-launch)FID，因为 INP 是衡量交互响应性的更好方式。因此，我们将在不久的将来从 Frontend Observability dashboard 中移除对 FID 的支持。*

## 把 Core Web Vitals 融入 DevOps 实践

Google 鼓励把 Core Web Vitals 当作持续性能改进循环的一部分。这个流程包括评估站点健康度、优化关键问题区域，以及持续监控是否出现回归。

Grafana Cloud Frontend Observability 支持上述每个阶段：

- 评估通过用 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt) 采集性能数据来完成
- 调试通过使用 Frontend Observability 的 dashboard、日志、错误和 Trace 调查问题来完成
- 持续监控通过设置自动化检查并把 Grafana Faro 集成进 CI/CD 流水线来完成

## 小结

Frontend Observability 让开发者能实时洞察用户体验其应用的方式。团队可以持续测量 Core Web Vitals 等关键指标、追踪性能趋势，并通过会话级日志与错误数据在问题出现时进行调查。

无论你是在调试布局偏移、改善交互性，还是在各次发布之间验证改进效果，Grafana Cloud 都提供了帮你闭环的工具。

想进一步了解 Grafana Cloud Frontend Observability 与 Grafana Faro，请查看我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=blog&plcmt=body-txt)。你也可以在 [Grafana Play 上探索这个 dashboard](https://play.grafana.org/a/grafana-kowalski-app)。

Frontend Observability 让你看到真实用户如何体验你的应用，但如何在问题触达用户之前主动发现它们？[Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=how-to-analyze-core-web-vitals-in-grafana-cloud-frontend-observability&plcmt=in-text) 从 20 多个全球位置持续测试你的 API、应用和关键用户旅程，让你能更快发现并修复问题。想了解更多，请参考[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=how-to-analyze-core-web-vitals-in-grafana-cloud-frontend-observability&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图把五项 Core Web Vitals 映射到页面加载的各个阶段：

```
 时间轴 →（一次页面加载）

 用户点击/输入
   │
   ├─▶ ① TTFB  首字节时间            ████████░░░░░░░░░░░░░░░░░░░░   良好 < 800 ms
   │      重定向 → DNS → 连接/TLS → 请求 → 首字节
   │
   ├─▶ ② FCP   首次内容绘制            ██████████████░░░░░░░░░░░░░   良好 < 1.8 s
   │      DOM 中任意内容（文字/图片/SVG）首次出现
   │
   ├─▶ ③ LCP   最大内容绘制            █████████████████████░░░░░░   良好 < 2.5 s
   │      视口内最大元素完全渲染
   │
   ├─▶ ④ CLS   累积布局偏移            整个生命周期持续累计         良好 < 0.1
   │      内容意外跳动的总量（无单位分数）
   │
   └─▶ ⑤ INP   交互到下次绘制          （会话内所有交互，取最慢的）   良好 < 200 ms

 数据链路：
 ┌──────────────┐   web-vitals JS   ┌────────────┐  日志    ┌──────────────┐ 查询 ┌─────────┐
 │ 浏览器        │─────────────────▶│ Grafana    │────────▶│ Grafana Loki │────▶│Grafana  │
 │ 真实用户      │   Faro Web SDK    │ Faro       │         │ （存储）      │     │Dashboard│
 └──────────────┘                   └────────────┘         └──────────────┘     └─────────┘
                                                                               绿 / 黄 / 红
```

> 💡 **译注**：这五项指标的分工可以这样记：**TTFB 是"服务器多快开始回应"，FCP 是"用户多快第一次看到东西"，LCP 是"用户多快看到主要内容"，CLS 是"页面会不会乱跳"，INP 是"点了之后多久有反应"**。前三个都是"越早越好"的时间量，CLS 是累计的分数（无量纲），INP 取的是会话内最慢一次。理解这个分类，就能明白为什么它们不能用同一个聚合方式来看。

> 💡 **译注**：**CLS 为什么不是时间**，这一点常被误解。它是"影响分数 × 距离分数"在页面生命周期内的累加，所以它的数值与"偏移了多少像素、偏移的元素占视口多大比例"相关，而不是"偏移花了多久"。这也解释了为什么"给图片和视频定义尺寸"是最有效的优化——它直接从源头消除了"元素加载后撑开布局"这类偏移。

> 💡 **译注**：**INP 取代 FID** 的原因值得理解：FID 只测**第一次**交互的**输入延迟**（从点击到事件处理开始），既不管后续交互，也不管"处理完之后多久才画到屏幕上"。而用户真正感知的是"我点了 → 屏幕上变了"，这中间还包含事件处理与渲染。INP 覆盖了这整条链，并且取整个会话的最差值——更严格，也更接近真实体验。

> 💡 **译注**：**RUM 与合成监测的区别**是本文末尾那句产品推荐要表达的：RUM 告诉你"真实用户遇到了什么"（真实设备、真实网络、真实分布），合成监测告诉你"从固定位置主动探测会怎样"（可控、可回归、上线前就能跑）。两者互补：RUM 发现"哪个地区的用户在抱怨"，合成监测验证"我们的修复是否真的生效"。只有 RUM 会漏掉"低频但致命的路径"，只有合成监测会漏掉"真实长尾设备"。

> 💡 **译注**：注意数据链路——这些前端指标是**以日志形式存进 Loki** 的，而不是存进 Prometheus。这是 Grafana Faro 的典型设计：前端事件种类多、结构灵活、基数天然很高（每个用户、每个页面、每个会话都可能不同），用日志模型存储比用指标模型存储更合适。代价是这类指标需要用 LogQL 查询来做聚合，且不适合做长时间跨度的低基数趋势分析——这也是为什么前端性能通常还会额外导出一份关键指标到 Prometheus。

---

## 总结

**关键结论**

- 为保证良好的用户体验，FCP 应低于 1.8 秒
- 为获得最佳体验，LCP 应在页面开始加载后 2.5 秒内发生
- 为保证良好性能，应尽量把 TTFB 控制在 800 毫秒以内

**行文脉络**

- Core Web Vitals：概览与分析方式
- 把 Core Web Vitals 融入 DevOps 实践
- 小结

*（本段由正文结构与核心要点自动整理。）*
