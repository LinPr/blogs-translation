# bitdrift 为 ClickStack 带来由 ClickHouse 驱动的移动端可观测性

> 原文标题：bitdrift brings ClickHouse-powered mobile observability to ClickStack
> 原文链接：https://clickhouse.com/blog/bitdrift-clickhouse-mobile-observability-for-clickstack
> 发布日期：2026-08-12
> 原文作者：Steve Lerner, bitdrift

---

## 核心要点

- bitdrift 正式加入 **House Mates** 合作伙伴计划，成为 ClickHouse 的移动端可观测性伙伴，把移动端原生的遥测、链路追踪与调试能力接进 ClickStack。
- 打通的关键是一个共享的 **OpenTelemetry trace context**：设备侧的网络请求带上 W3C trace header，点开 bitdrift 时间线上的 **View Trace** 就能直接跳到 ClickStack UI（由 HyperDX 驱动）里的后端全链路。
- bitdrift 的 **Capture SDK** 用 Rust 实现，覆盖 **iOS、Android、React Native** 三端；遥测先写入设备上的定长环形缓冲区，而不是立刻上送。
- bitdrift Capture 自身也重度使用 ClickHouse 做事件存储，因此能扩展到**数十亿台设备**，与 ClickStack 的集成属于顺理成章。
- 集成不需要改造现有部署：无论 ClickStack 是自建还是在 ClickHouse Cloud 上托管，bitdrift 的遥测都走同一套 OpenTelemetry Collector。
- Android 侧只需两行 OkHttp 集成（`CaptureOkHttpTracingInterceptor`、`CaptureOkHttpEventListenerFactory`），iOS 侧沿用已有的 URLSession 集成。

## 导读

这是一篇合作伙伴公告，宣布 bitdrift 成为 ClickStack 的移动端可观测性集成伙伴。文章要回答的问题是：当用户的问题发生在手机上、而根因落在后端服务里，调试链路怎么才能不靠人工对齐时间戳。答案是让移动端的网络请求携带 OpenTelemetry trace context，设备侧讲「用户做了什么」，ClickStack 讲「请求到了后端之后发生了什么」，同一个 trace ID 把两段拼成一条连续的调查路径。读完你能判断这套组合适不适合自己的场景，也能拿到 Android / iOS 两端的最小接入配置。

---

今天，我们很高兴地宣布 bitdrift 正式加入 House Mates，成为 ClickHouse 的移动端可观测性合作伙伴，为 ClickStack 带来移动端原生的遥测、链路追踪与调试能力。

ClickStack 给工程团队提供一套开箱即用、构建在 ClickHouse 之上的可观测性方案，用于采集、存储和查询横跨后端服务、Web 前端（含会话回放）以及基础设施的可观测性数据。bitdrift 把这块地基延伸到移动设备上——而很多最难的生产问题恰恰是从那里开始的。

两者一起使用，工程团队就能获得一条连续的视野：从用户在手机上做了什么，一直看到处理这次请求的后端服务。

## 什么是 ClickStack？

[ClickStack](https://clickhouse.com/clickstack) 是 ClickHouse 的开源可观测性栈，由三个核心组件构成：

1. **ClickHouse** —— 列式数据库，负责存储与查询可观测性数据。
2. **ClickStack UI（HyperDX）** —— 用于检索、可视化、关联这些数据并配置告警的界面。
3. **OpenTelemetry collector** —— 标准化采集日志、指标与链路，并通过 OpenTelemetry Protocol（OTLP）接收事件。

ClickStack 把各类可观测性信号存成 [ClickHouse](https://clickhouse.com/clickhouse) 里可查询的富事件（rich, queryable events）。列式布局加上并行查询引擎，很适合高基数的工作负载，比如大批量的分布式链路和应用日志。团队可以在一个平台里关联信号、查看单条链路、搭建仪表盘与告警，并在大数据集上做快速检索。

这套可观测性栈既可以自建开源部署，也可以使用 ClickHouse Cloud 上的托管形态。无论哪种，遥测都通过 OpenTelemetry Collector、经 HTTP 或 gRPC 上的 OTLP 进入。

## 什么是 bitdrift？

bitdrift 是专门面向移动应用构建的动态可观测性平台，同样有三个核心组件：

1. **[Capture SDK](https://bitdrift.io/feature/performance-centric?utm_campaign=partner&utm_medium=blog&utm_source=clickhouse)** —— 一个面向 iOS、Android 与 React Native 的轻量库，用 Rust 编写、外面套一层薄薄的平台专用封装。它把遥测写入设备上的定长环形缓冲区，而不是立即流式上送。
2. **控制平面（control plane）** —— 与每个客户端维持一条持久双向连接，实时下发新配置，决定采集什么、上传什么。
3. **bitdrift 平台** —— workflow、会话时间线、图表、issue 与告警在这里把移动遥测数据变成答案，可通过 Web UI、CLI、AI agent 和公开 API 访问。

bitdrift 把移动遥测留在边缘，直到有人来要——这一点让它能按需查询完整的会话数据。所有内容都在设备上采集，且不做采样地存下来，所以工程师可以把导致性能问题或崩溃的整段会话倒回去看、研究用户旅程与行为，或者追问任何其他移动可观测性问题，而不必从采样过的数据集里做推断。bitdrift 在设计上就是为 agent 驱动的控制准备的，移动端所有的埋点、排查与修复都可以交给 AI 来驱动。因此 bitdrift 的客户反馈说，移动端的 MTTR 更低，也能更快地发现和诊断其他工具找不到的性能与稳定性问题。

bitdrift Capture 平台可以按 bitdrift 托管的 SaaS 形态使用，也可以在你自己 AWS 账号里做 bring-your-own-cloud（或 bucket）部署。

![bitdrift_flow.png](https://clickhouse.com/uploads/bitdrift_flow_24e0380f77.png)

*A bitdrift User Journey 仪表盘，展示了通向一次 ANR 的路径*

## bitdrift 与 ClickStack 如何配合

![从用户手机到后端的同一条 trace：移动端只记录、按需上传，trace ID 把两段观测拼成一条调查路径](/images/posts/clickhouse/blog-0117-bitdrift-clickhouse-mobile-observability-for-clickstack/01-flow.svg)


bitdrift 与 ClickStack 的集成，通过一个共享的 trace ID 把同一个生产事件的两种视角连起来：

* **bitdrift 展示设备上发生了什么：** 用户操作、应用状态、网络请求、日志、错误、崩溃、性能信号，以及周围的会话上下文。
* **ClickStack 展示请求到达后端之后发生了什么：** 分布式链路、服务依赖、日志、指标、数据库操作以及基础设施行为。
* **OpenTelemetry trace context 把两者绑定在一起。**

调查往往从 bitdrift 里的某个失败结算、某次缓慢的页面加载、某个鉴权错误或某次崩溃开始。工程师沿着那次网络请求，把 trace ID 带进由 HyperDX 驱动的 ClickStack UI，看着请求在各个后端服务之间流转。

不必再在两个互不相通的工具之间对时间戳；直接从受影响的用户体验走到产生它的后端路径。

> bitdrift Capture 自身也重度使用 ClickHouse 做事件存储，这使它能够扩展到数十亿台设备，也让这次集成显得顺理成章。

> 💡 **译注**：为什么移动端可观测性必须靠 trace ID 而不是靠时间戳对齐？因为设备时钟不可信——NTP 同步可能被关掉、时区会变、系统时间可以被用户改，跨设备与跨后端的时钟偏差常有几百毫秒到几秒。而一次慢请求的关键区间本身就可能只有几百毫秒，靠时间戳"对齐"等于在噪声里找信号。把 trace context 顺着 HTTP header 传下去，得到的是因果关系而不是时间关系，这也是 W3C Trace Context 标准存在的原因。

## 看看移动端到后端的链路追踪跑起来

在我们的演示里，一个移动端购物应用与官方的 OpenTelemetry Demo 后端对话。

演示从 bitdrift 侧的移动体验开始。工程师在会话时间线上挑出相关的那次网络请求及其 trace ID，这份上下文顺着请求进入用 OpenTelemetry 埋点的后端，完整的分布式链路就呈现在 ClickStack UI 里。

结果是一条贯穿移动客户端、API、后端服务与下游依赖的连续调试路径，不需要再从散落的时间戳里手工复原。

> 演示视频：<https://www.youtube.com/watch?v=dXsC5ADRlSA>

## 移动端链路追踪的配置示例

具体配置随平台、以及 ClickStack 是自建还是跑在 ClickHouse Cloud 上而不同，但整体流程很直接。

在 Android 上，启用 bitdrift 的 OkHttp 网络与链路追踪集成：


```java
import io.bitdrift.capture.network.okhttp.CaptureOkHttpEventListenerFactory
import io.bitdrift.capture.network.okhttp.CaptureOkHttpTracingInterceptor
import okhttp3.OkHttpClient

val client = OkHttpClient.Builder()
    .addInterceptor(CaptureOkHttpTracingInterceptor())
    .eventListenerFactory(CaptureOkHttpEventListenerFactory())
    .build()

```

在 iOS 上，链路追踪走 bitdrift 已有的 URLSession 集成。

bitdrift 的时间线事件与 span 上会显示一个 **View Trace** 链接，把捕获到的 trace ID 带进 ClickStack。

![bitdrift_traces.png](https://clickhouse.com/uploads/bitdrift_traces_c9c2ea8588.png)

*bitdrift 的一次移动端请求链到 ClickStack 的链路追踪*

## 用一个连通的视角补上移动端可观测性的缺口

可观测性不该从 API 网关才开始，因为用户体验是从设备上开始的。大多数可观测性平台是围绕服务器、容器和短命的后端请求构建的，而移动端是另一个问题：一次会话可能持续数小时，在多个网络之间切换，掉线离线，撞上设备特有的资源上限，并产生远超任何应用能持续上送量的诊断上下文。传统移动端工具的做法是采集一组固定信号，其余全部采样丢弃。问题在于：你最需要的那次会话，通常恰好是被丢掉的那次。

bitdrift Capture 与 ClickStack 从两个方向补上这个缺口。在设备侧，bitdrift 把丰富的遥测记录在本地，等有意义的时刻发生后再拉取完整会话，于是团队既拿到了完整的移动上下文，又不必把每台设备上的每个事件都上送出去。一旦 trace ID 越过边界进入后端，ClickStack 的列式存储与 OpenTelemetry 原生设计足以撑住分布式链路所要求的高基数、高并发查询。系统的两半都不必靠猜，用户旅程的任何一段也不需要从零散时间戳或不完整数据里重建。

bitdrift 的移动端原生遥测与选择性链路追踪，配合 ClickStack 可扩展的 OpenTelemetry 后端，让团队能把生产问题从用户的设备一路查到分布式系统。合在一起，它为 ClickStack 用户带来了真正的移动端到后端可观测性。

> 想打通移动端与后端的可观测性？[联系我们预约演示](https://bitdrift.io/contact-us?utm_campaign=partner&utm_medium=blog&utm_source=clickhouse)，看看 bitdrift 与 ClickStack 的集成。

**了解更多：**

* 逛逛 [bitdrift sandbox](https://bitdrift.io/sandbox?utm_campaign=partner&utm_medium=blog&utm_source=clickhouse)，体验一下使用 Capture 是什么感觉。
* 开始[免费试用](https://bitdrift.io/signup?utm_campaign=partner&utm_medium=blog&utm_source=clickhouse)，直接上手产品。
* 查阅[新文档](https://clickhouse.com/docs/clickstack/integration-partners/bitdrift)，了解 bitdrift 与 ClickHouse 集成的更多细节。

## 常见问题

### 如何让 ClickHouse 具备移动端可观测性？

bitdrift 是移动端可观测性集成伙伴，把移动端原生的遥测、链路追踪与调试能力带进 ClickStack。团队在 iOS、Android 或 React Native 应用里加入 bitdrift Capture SDK 之后，移动端请求就能通过 OpenTelemetry trace context 与 ClickStack 中的后端链路关联起来，无论 ClickStack 是自建还是运行在 ClickHouse Cloud 上。这就让工程团队获得一条连续的视野，从用户的移动会话一直看到处理该请求的后端服务。

### bitdrift 与 ClickStack 之间的移动端链路追踪是怎么工作的？

bitdrift 会给移动端网络请求加上 W3C 等追踪用的 header，并把得到的 trace ID 展示在移动端用户的会话时间线上。工程师可以从 bitdrift 的会话直接顺着 trace ID 进入 ClickStack UI（由 HyperDX 驱动），在那里查看完整的后端链路。这样就不再需要在彼此独立的移动端与后端工具之间手工对齐时间戳。

### 用了 bitdrift 需要改动 ClickStack 的部署吗？

不需要。无论 ClickStack 是自建还是以托管形态运行在 ClickHouse Cloud 上，集成都能工作。bitdrift 的遥测进入的正是 ClickStack 已经在用的那个 OpenTelemetry Collector。

### bitdrift 的链路追踪支持哪些移动平台？

bitdrift 的 Capture SDK 支持 iOS、Android 与 React Native。在 Android 上，链路追踪通过 bitdrift 的 OkHttp 集成启用（`CaptureOkHttpTracingInterceptor` 与 `CaptureOkHttpEventListenerFactory`）；在 iOS 上，链路追踪走 bitdrift 已有的 URLSession 集成。两条路径都会通过 bitdrift 时间线事件与 span 上的 View Trace 链接，把 trace ID 带进 ClickStack。

## 总结

- **缺口不在后端，而在设备。** 大多数可观测性栈的起点是 API 网关，但会话可能持续数小时、跨网络切换甚至离线，这些上下文只有设备侧才有。
- **打通的机制是 trace context，不是时间戳对齐。** 移动端请求带 W3C trace header，同一个 trace ID 在 bitdrift 会话时间线与 ClickStack 后端链路里都能打开，因果关系因此可追。
- **不采样的本地环形缓冲区是关键取舍。** bitdrift 把遥测先存设备本地、按需拉取，用"延迟上送"换"完整会话"，绕开了移动端带宽与电量对全量上送的硬约束。
- **接入成本很低。** Android 侧两个 OkHttp 集成件，iOS 侧复用 URLSession 集成，且 ClickStack 无论是自建还是 ClickHouse Cloud 托管都无需改动部署。
- **适用边界要清楚。** 这套组合解决的是"移动端体验与后端根因割裂"的问题；如果问题本身不跨端，或者团队还没有用 OpenTelemetry 埋点后端，收益会小很多。
