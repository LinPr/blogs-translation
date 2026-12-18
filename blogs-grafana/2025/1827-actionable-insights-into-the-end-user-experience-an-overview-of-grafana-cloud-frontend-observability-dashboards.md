# 洞察最终用户体验：Grafana Cloud Frontend Observability dashboard 总览

> 原文标题：Actionable insights into the end-user experience: an overview of Grafana Cloud Frontend Observability dashboards
> 原文链接：https://grafana.com/blog/actionable-insights-into-the-end-user-experience-an-overview-of-grafana-cloud-frontend-observability-dashboards/
> 发布日期：2025-09-02

---


## 核心要点

- Grafana Cloud Synthetic Monitoring 从 20 多个全球位置持续测试你的 API、应用与关键用户旅程，让你更快发现并修复问题
- 每个 dashboard 区块相互配合，共同提供前端性能的完整图景
- 用户每一次访问你的应用都会生成一个唯一的 session ID，追踪从进入到退出（或超时）的完整用户旅程
- 无论你需要分析特定的应用环境、比较不同版本，还是聚焦于特定用户群，filters 都能提供目标分析所需的粒度
- 前端开发中最大的挑战之一，是判断用户什么时候、以及为什么会遇到性能问题——不管是页面加载慢、JavaScript 错误，还是失败的 HTTP 请求

## 导读

前端开发中最大的挑战之一，是判断用户什么时候、以及为什么会遇到性能问题——不管是页面加载慢、JavaScript 错误，还是失败的 HTTP 请求。（全文分 2 个小节展开。）

---

有了 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?pg=blog&plcmt=body-txt)——一个托管式的 real user monitoring（RUM）服务——你能立刻获得对 Web 应用最终用户体验的清晰、可执行的洞察。Frontend Observability 利用 [Grafana Faro Web SDK](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/faro-web-sdk/?pg=blog&plcmt=body-txt) 采集的性能数据，通过预置的 dashboard 与分析工具呈现出来，让你快速拿到所需的洞察。

在[之前的一篇博客](https://grafana.com/blog/2025/06/02/understand-and-optimize-core-web-vitals-with-frontend-observability/?pg=actionable-insights-into-the-end-user-experience-an-overview-of-grafana-cloud-frontend-observability-dashboards&plcmt=in-text)里，我们讨论了如何在 Frontend Observability dashboard 中分析 Core Web Vitals。本文中，我们会走一遍预置 Frontend Observability dashboard 的其他关键区块，包括 page loads、page performance、sessions、errors 与 HTTP 请求。你也可以观看下方 YouTube 视频，边看边学。

## Grafana Cloud Frontend Observability dashboard 的关键组成

Frontend Observability dashboard 让开发者实时洞察用户如何体验他们的应用。每个 dashboard 区块相互配合，共同提供前端性能的完整图景。

### Page Loads

**Page Loads** 区块通过测量应用中整个页面加载需要多久，来提供用户体验方面的洞察。你会看到所选时间范围内 page load 的总数，以及一个分布图，把成功加载（蓝色）与遇到错误的加载（红色）区分开。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F6b0b2e7e6c%2Fpage-loads.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

你可以用这些信息判断一个页面加载得怎么样、可能有哪些 JavaScript 错误在发生。Page loads 也能帮你理解用户最活跃与最不活跃的时间段。

### Page Performance

**Page Performance** 区块按单个 page ID 拆分性能数据。page ID 由 Grafana Faro Cloud receiver 自动生成——它是 Grafana Cloud 架构中的一个组件，负责接收来自 Grafana Faro Web SDK 的遥测数据。你在给应用插桩时，也可以选择覆盖 page ID。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2Fc3f1a19d47%2Fpage-performance.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

每个页面用自己的 Core Web Vitals 与错误指标来展示，配一套直觉化的颜色系统：红色表示性能差，黄色表示有改进空间，绿色表示性能良好。

点进具体页面可以看到详细信息，包括关联的 session ID 与完整日志。这种细粒度方式帮你识别哪些页面最迫切需要处理，从而为优化工作排优先级。

### Errors

**Errors** 区块提供错误随时间的分布，以及聚合的列表：top errors、按 page ID 划分的 top errors、按浏览器划分的 top errors。当你下钻到具体错误，会看到 stack trace、详细错误消息与元数据，帮助简化调试流程。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F9d2f4a8b31%2Ferrors.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

你也可以从错误详情直接进入 session 数据，从而在「发现的问题」与「用户影响」之间建立一条直接通路，让根因分析更高效、更彻底。

### Sessions

用户每一次访问你的应用都会生成一个唯一的 session ID，追踪从进入到退出（或超时）的完整用户旅程。**Sessions** 区块展示 session 数量随时间的变化，并按 page ID 分段，同时有一张综合表格展示时间戳、错误、浏览器信息与 session 生命周期数据。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F2a7c5d9e84%2Fsessions.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

### HTTP Performance Insights

**HTTP** 区块——也叫 [HTTP Performance Insights](https://grafana.com/blog/2025/08/27/optimize-application-performance-at-the-network-layer-introducing-http-performance-insights-in-frontend-observability/?pg=actionable-insights-into-the-end-user-experience-an-overview-of-grafana-cloud-frontend-observability-dashboards&plcmt=in-text)——聚焦于应用 HTTP 请求的健康与性能。你会看到总请求数、错误率、错误百分比、平均首字节时间（TTFB），以及其他影响整体应用性能的请求相关指标。该功能目前处于公开预览阶段。

### Filters：可定制的数据分析

Filters 在 Frontend Observability dashboard 的所有区块中都可以用，让你既能用 Faro 插桩时创建的自定义标签、也能用预配置选项来切分数据。

![%3Aquality(90)%2F&w=3840&q=75](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F2400x1350%2F5e8b0c7a26%2Ffilters.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

无论你需要分析特定的应用环境、比较不同版本，还是聚焦于特定用户群，filters 都能提供目标分析所需的粒度。

## 了解更多

Frontend Observability 中这些指标与可视化，是为了帮你监控 Web 应用的健康状况、确保最佳最终用户体验而设计的。想了解更多，请参考我们的[文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/performance/?pg=actionable-insights-into-the-end-user-experience-an-overview-of-grafana-cloud-frontend-observability-dashboards&plcmt=in-text)。

想看到一个实时、可交互的 Grafana Cloud Frontend Observability 示例，请试用 [Grafana Play](https://play.grafana.org/a/grafana-kowalski-app)。

最后，Frontend Observability 向你展示真实用户如何体验你的应用，但你要如何主动监控、在问题触及用户之前就发现它呢？[Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=actionable-insights-into-the-end-user-experience-an-overview-of-grafana-cloud-frontend-observability-dashboards&plcmt=in-text) 从 20 多个全球位置持续测试你的 API、应用与关键用户旅程，让你更快发现并修复问题。想了解更多，请参考[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=actionable-insights-into-the-end-user-experience-an-overview-of-grafana-cloud-frontend-observability-dashboards&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意六个区块之间「从现象到根因」的分工关系：

```
                    用户真实访问（浏览器）
                             │
              Faro Web SDK 采集 → Faro Cloud receiver
                             │
        ┌────────────────────┼────────────────────┐
        ▼                    ▼                    ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ ①Page Loads   │   │ ②Page         │   │ ③Errors       │
│ 页面级整体     │   │   Performance │   │ 错误分布       │
│ ─ 加载总数     │   │ 按 page ID 拆 │   │ ─ top errors  │
│ ─ 成功/失败分布 │   │ ─ CWV 红黄绿  │   │ ─ 按页面/浏览器│
└───────┬───────┘   └───────┬───────┘   └───────┬───────┘
        │                   │                   │
        │  「哪个页面慢」     │ 「哪个页面最差」    │ 「错在哪」
        └───────────────────┼───────────────────┘
                            ▼
                  ┌─────────────────────┐
                  │ ④Sessions           │
                  │ 单次访问的完整旅程    │
                  │ ─ session ID 串联    │
                  │ ─ 从进入到退出        │
                  └──────────┬──────────┘
                             │  「哪个用户受影响」
                             ▼
                  ┌─────────────────────┐
                  │ ⑤HTTP 请求层         │
                  │ 网络层健康            │
                  │ ─ 错误率 / TTFB      │
                  └──────────┬──────────┘
                             │  「是不是网络/接口」
                             ▼
                  ┌─────────────────────┐
                  │ ⑥Filters（横切）      │
                  │ 环境 / 版本 / 用户群  │
                  └─────────────────────┘
```

注意 ①②③ 是同一层级的三个视角（页面、页面间对比、错误），④⑤ 是另外两个深度维度，⑥ 则横切所有区块——它不是一个「区块」，而是所有分析的前置条件。

> 💡 **译注**：**这一篇是按区块平铺的功能导览，阅读时最好先抓住它的「一条主线」：所有区块都是围绕同一个单位组织的——page ID 与 session ID**。**page ID** 把数据按「页面」聚合，回答「哪个页面有问题」；**session ID** 把数据按「一次访问」聚合，回答「哪个用户/哪次访问受影响」。**其他所有区块都是这两个维度的组合**：Page Performance 是 page ID 维度的横切、Sessions 是 session ID 维度的横切、Errors 两者都有（top errors by page ID）、HTTP 则是按请求维度切。**理解这一点，你就知道该从哪进**：如果问题是「某个页面普遍慢」，从 Page Performance 进；如果问题是「少数用户报错」，从 Sessions 进。**从错误的维度进是最容易迷路的**，因为错误数量多、类型杂，缺少聚合视角时你不知道先修哪个。

> 💡 **译注**：**「page ID 由 Faro Cloud receiver 自动生成，也可以在插桩时覆盖」这句短话里藏着一个很实用的实践建议**。自动生成的 page ID 通常是基于 URL 模板推导的，对静态路由（`/settings/profile`）很好用，但对**动态路由**（`/orders/12345`、`/users/u8812`）就会出问题——如果它按完整 URL 生成，那你每一笔订单都会变成一个独立的 page ID，**Page Performance 列表会瞬间变成上万行的垃圾**，而且**基数爆炸**（这正是上一篇 OTLP resource attribute 那篇文章讨论的同一个问题）。**所以覆盖 page ID 不是可选优化，而是动态路由应用的必须动作**：把它显式设成路由模板（`/orders/:id`），把真实 ID 放到别的属性里。**这也是所有前端 RUM 工具的通用陷阱**——任何按 URL 聚合的功能，在动态路由面前都需要手动"归一化"。

> 💡 **译注**：**Page Performance 的红黄绿三色系统，关键不在颜色，而在于它用的是「Core Web Vitals 的分级阈值」而不是「你的历史基线」**。这两者的区别很重要：**绝对阈值**（比如 LCP ≤ 2.5s 绿、2.5–4s 黄、> 4s 红）来自 Google 的公开标准，好处是**跨应用可比、有行业共识**，坏处是**不反映你自己的实际水平**——一个 LCP 一直是 3.5s 的应用，整屏全黄，反而看不出"哪个页面最近退化了"。**相对基线**则相反：能看出退化，但看不出绝对值是否已经糟糕。**实践上的做法是两者并用**：用红黄绿判断"这个页面是否达标"（绝对），用时间序列看"这个页面是否在变差"（相对）。**这个思路可以直接套用到任何用红黄绿的 dashboard**——先问自己"阈值是绝对标准还是相对基线"，否则颜色会给你错误的安全感或错误的焦虑。

> 💡 **译注**：**Errors 区块里「按浏览器划分的 top errors」这个维度，是前端排障里最有价值、也最容易被忽略的一刀**。因为**前端错误的很大一部分是浏览器相关而非代码相关**：某个 API 只在 Safari 上不存在、某个 CSS 属性的实现差异、某个 polyfill 没覆盖到、iOS 版本对 `Intl` 的支持差异。**如果你只看 top errors 列表，这类问题会被"淹没"**——因为在 Chrome 上它可能根本不报错，或者报错的比例很小。**而按浏览器切一刀，模式会立刻显形**：一个错误在 Chrome 上 0.1%、在 Safari 上 40%，那基本可以确定是兼容性问题而不是逻辑 bug。**同理，"按 page ID 划分"这一刀的价值在于定位**：同一个错误出现在 15 个页面上，说明它是全局的（公共组件、SDK 初始化、全局错误处理）；只在 1 个页面上，说明是这个页面的特有逻辑。

> 💡 **译注**：**最后那一段把 Synthetic Monitoring 和 Frontend Observability 并列，其实点出了两类监控的本质分工，值得说清**。**Frontend Observability 是 RUM（真实用户监控）**：数据来自真实用户，优点是完全真实——覆盖真实设备、真实网络、真实使用路径；缺点是**只能看到"已经发生的事"**，也就是用户已经遇到了问题，你才知道有问题。**Synthetic Monitoring 是合成监控**：用脚本模拟用户，从 20 多个全球位置主动访问，优点是可以**在用户之前发现问题**（比如凌晨部署后自动验证），缺点是你只能测到你想到要测的路径。**文中那句「在问题触及用户之前就发现它」正是合成监控的价值定位**。**两者的正确用法不是二选一，而是分层**：合成监控做**上线前的守门员与关键路径的持续探针**（可用性、时延、证书过期），RUM 做**真实用户体验的度量与深度排障**。**一个常见的架构错误是用合成监控替代 RUM**——因为合成脚本永远无法覆盖真实用户的设备、网络与路径多样性，它只能告诉你"服务可达"，不能告诉你"用户满意"。

---

## 总结

**关键结论**

- Grafana Cloud Synthetic Monitoring 从 20 多个全球位置持续测试你的 API、应用与关键用户旅程，让你更快发现并修复问题
- 每个 dashboard 区块相互配合，共同提供前端性能的完整图景
- 用户每一次访问你的应用都会生成一个唯一的 session ID，追踪从进入到退出（或超时）的完整用户旅程

**行文脉络**

- Grafana Cloud Frontend Observability dashboard 的关键组成
- 了解更多

*（本段由正文结构与核心要点自动整理。）*
