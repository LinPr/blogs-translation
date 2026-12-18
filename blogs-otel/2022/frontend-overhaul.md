# OpenTelemetry Demo 前端大改造（从 Go 到 Next.js）

> 原文标题：Front-end Overhaul of the OpenTelemetry Demo (Go to Next.js)
> 原文链接：<https://opentelemetry.io/blog/2022/frontend-overhaul/>
> 发布日期：文中未注明

---

## 核心要点

- 新架构中，Next.js 同时充当前端应用和聚合层：浏览器通过 REST API 与 Next.js 通信，Next.js 通过 gRPC 与后端微服务通信
- 这种设计允许展示浏览器端和 Node.js 服务端的完整 OpenTelemetry 插桩实践
- 减少浏览器直接调用后端的复杂性
- 性能影响：必须轻量，避免影响用户体验
- 服务器生成完整的 HTML 并发送到浏览器
- 每次用户操作都需要重新请求服务器

## 导读

OpenTelemetry 项目的众多特别兴趣小组（SIG）之一，是 [OpenTelemetry Community demo SIG](https://github.com/open-telemetry/opentelemetry-demo)。该 SIG 维护一组已插桩的微服务和前端 web 应用，用于展示如何用 OpenTelemetry 为分布式系统插桩。（全文分 5 个小节展开。）

---

web 应用的主要焦点是演示如何为一个应用插桩——无论它使用何种编程语言、平台或操作系统。该 web 应用还展示不同的插桩技术：自动与手动、metrics 和 baggage，同时遵循 OTel 官方文档规定的标准与约定。关于具体需求的更多内容可[在此查看](https://opentelemetry.io/docs/demo/requirements/)。

> 💡 **译注**：**Baggage** 是 OTel 的一种机制，用于在跨服务调用中传播键值对（如用户 ID、地域），与 trace context 一并传递，从而让下游服务能读取这些上下文属性做业务逻辑或标签。

我所在的公司致力于成为 OpenTelemetry 社区的一员并拥抱它。我们今夏的目标之一是更深入地参与一个核心 OpenTelemetry 项目，做出有意义的贡献。OTel demo 最契合我们的目标，因为贡献不仅能帮助社区，还能为我们测试和展示自家产品提供绝佳示例。

我们首先联系了 OTel Demo SIG 的组织者 [Carter Socha](https://github.com/cartersocha)。Carter 非常热情，帮我们找出贡献能产生最大影响的地方。我们开始研究 [Austin Parker 创建的 issue](https://github.com/open-telemetry/opentelemetry-demo/issues/39)，提到一次完整的前端大改造：将应用从 Go 服务端渲染（SSR）迁移到包含浏览器端客户端（客户端渲染 CSR）的架构，并改进整体风格、主题与用户体验。

这项工作一个有趣的方面是，要求把商店从 "普通" 商店改成天文商店，以契合 OpenTelemetry 项目的整体品牌。

获得 OTel demo SIG 其余成员绿灯后，我们开始推进前端架构大改造涉及的各项改动。

## OpenTelemetry Demo 应用简介与技术栈

该 demo 应用是一个天文商店，具备基础电商功能：购物车、货币选择、支付与结账。它还能根据用户上下文展示促销（广告）和相关商品。

该 demo 的技术栈包括多种语言编写的多个微服务，覆盖以下每种 OTel 支持的语言：

- [C++](https://opentelemetry.io/docs/languages/cpp/)
- [.NET](https://opentelemetry.io/docs/languages/dotnet/)
- [Erlang/Elixir](https://opentelemetry.io/docs/languages/erlang/)
- [Go](https://opentelemetry.io/docs/languages/go/)
- [Node.js](https://opentelemetry.io/docs/languages/js/)
- [PHP](https://opentelemetry.io/docs/languages/php/)
- [Python](https://opentelemetry.io/docs/languages/python/)
- [Ruby](https://opentelemetry.io/docs/languages/ruby/)
- [Rust](https://opentelemetry.io/docs/languages/rust/)

每个微服务都有特定目标，并通过一个全局 gRPC 定义相互通信。持久化信息保存到 PostgreSQL 数据库，还有连接第三方服务以触发事件（如确认邮件）的出站服务。所有微服务（包括前端）都连接到同一个 OpenTelemetry Collector 实例，该实例使用 Jaeger 作为追踪数据的存储之一。

下图示意 demo 的整体数据流：

```
   浏览器 (CSR)              Next.js 聚合层            gRPC 后端微服务群
   ┌──────────┐   REST      ┌──────────────┐   gRPC   ┌─────────────────┐
   │  React   │────────────▶│  Next.js      │────────▶│ adservice        │
   │  前端    │◀────────────│ (SSR + 路由)  │◀────────│ cartservice ...  │
   └────┬─────┘   数据       └──────┬───────┘         └─────────────────┘
        │ OTLP/Web                │ OTLP/gRPC
        ▼                          ▼
              OpenTelemetry Collector  ──▶  Jaeger / Prometheus
```

![OpenTelemetry Demo System Diagram](<https://opentelemetry.io/blog/2022/frontend-overhaul/diagram.png)
![OpenTelemetry Demo Technology List](<https://opentelemetry.io/blog/2022/frontend-overhaul/technologies.png)

在重新架构之前，前端是一个 Golang SSR 应用，向浏览器发送完整 HTML 以供显示。每次请求和调用都重定向到服务器，以展示新信息。

## Web 应用样式改进、主题更新与用户体验重设计

开始开发前，前端应用在颜色、产品和整体用户体验上都与 OpenTelemetry 一直使用的主题不匹配。此外，demo 缺少一个真正的前端（浏览器端）应用，因为当前实现是一个 Go 应用。

![OpenTelemetry Demo Old Front-end](<https://opentelemetry.io/blog/2022/frontend-overhaul/old-design.png)

首要任务是通过更新设计、配色方案和用户体验，把 demo 带入现代。Olly Babiak 加入了进来，帮我们打造了一个现代化版本的应用。它包含改进的商品落地页展示、更新的商品详情页、迷你购物车，以及完全兼容的移动端版本。

![OpenTelemetry Demo New Front-end](<https://opentelemetry.io/blog/2022/frontend-overhaul/new-design.png)

现在我们有了一个与 OpenTelemetry 其余主题和配色一致、更像 OpenTelemetry.io 网站的应用设计。

## 前端应用架构大改造

我们制定了一份初步提案，包含以下内容：

- 框架与工具（脚手架、I/O、样式、UI 库）
- 代码架构与结构（目录、编码模式）
- 插桩
- 部署与分发
- 测试（E2E、单元测试）

该提案在一次每周一的例会上向 OpenTelemetry demo SIG 展示，我们获得绿灯推进。作为改动的一部分，我们决定使用 [Next.js](https://nextjs.org/)，不仅作为主前端应用，还作为前端与 gRPC 后端服务之间的聚合层。

![New Front-end Data Flow](<https://opentelemetry.io/blog/2022/frontend-overhaul/data-flow.png)

如上图所示，应用有两个主要连接点：一个来自浏览器端（REST）连接到 Next.js 聚合层，另一个从聚合层到后端服务（gRPC）。

## OpenTelemetry 插桩

我们接下来的大事是为 Next.js 应用的两端都做插桩。为此，我们不得不将应用两次连接到所有微服务共用的那个 collector。

一个简单的后端方案使用了[官方 gRPC exporter](https://www.npmjs.com/package/@opentelemetry/exporter-trace-otlp-grpc) 配合 [Node.js SDK](https://www.npmjs.com/package/@opentelemetry/sdk-node)。

完整[实现在此](https://github.com/open-telemetry/opentelemetry-demo/blob/298c93016e9cf03a06b9dbe07d6306c5040e52a0/src/frontend/utils/telemetry/Instrumentation.js?from_branch=main)。基础插桩包括对大多数常用 [Node.js 库与工具](https://www.npmjs.com/package/@opentelemetry/auto-instrumentations-node)的自动插桩。为给用户提供更好示例，还添加了路由中间件形式的手动插桩——它捕获入站 HTTP 请求并据此创建 span，包括 context propagation（上下文传播）。[实现在此](https://github.com/open-telemetry/opentelemetry-demo/blob/2596ca097ee4ecda43b2379dd8a2637669d45948/src/frontend/utils/telemetry/InstrumentationMiddleware.ts?from_branch=main)。

> 💡 **译注**：**Context Propagation（上下文传播）** 是分布式追踪的核心——通过 W3C TraceContext 等格式，把 trace ID / span ID 随请求跨进程传递，使各服务产生的 span 能拼成一条完整调用链。自动插桩（auto-instrumentation）指无需改业务代码、由库或 agent 自动埋点。

前端稍棘手，因为[初始渲染是服务端的](https://nextjs.org/docs/app/building-your-application/rendering#fundamentals)。我们必须确保在 JavaScript 代码执行时从浏览器端加载 tracer。

添加了浏览器端的校验后，我们加载了自定义前端追踪模块，其中包括创建 [web tracer provider 和自动 web 插桩](https://github.com/open-telemetry/opentelemetry-demo/blob/6674686ef389791c65f10c9e3dbb4078e0c12b63/src/frontend/utils/telemetry/FrontendTracer.ts?from_branch=main)。

自动前端插桩捕获最常见的用户行为，如点击、fetch 请求和页面加载。为了让浏览器端能与 collector 交互，需要一项配置变更：允许来自 web 应用的入站 CORS 请求。

设置完成后，通过从 Docker 加载应用并与各项功能交互，我们就能看到从前端用户事件一直到后端 gRPC 服务的完整 trace。

![Front-end Trace Jaeger Visualization](<https://opentelemetry.io/blog/2022/frontend-overhaul/jaeger.png)

## 参与 OpenTelemetry 贡献，回报丰厚

作为一个专注于在可观测性领域构建开源工具的团队，能帮助整个 OpenTelemetry 社区对我们很重要。此外，拥有一个使用多种不同语言和技术、基于复杂微服务的应用，对我们团队也直接有用。我们非常享受为 OpenTelemetry 项目做贡献的过程，并正在积极寻找更多贡献机会！

_[Oscar Reyes](https://github.com/xoscar) 和 [Olly Babiak](https://github.com/olha23) 也在开发 Tracetest，一个允许你用 OpenTelemetry 开发和测试分布式系统的开源工具。它与任何 OTel 兼容系统配合，并支持创建基于 trace 的测试。可在 <https://github.com/kubeshop/tracetest> 了解。_

---

## 总结

**关键结论**

- 新架构中，Next.js 同时充当前端应用和聚合层：浏览器通过 REST API 与 Next.js 通信，Next.js 通过 gRPC 与后端微服务通信
- 这种设计允许展示浏览器端和 Node.js 服务端的完整 OpenTelemetry 插桩实践
- 减少浏览器直接调用后端的复杂性

**行文脉络**

- OpenTelemetry Demo 应用简介与技术栈
- Web 应用样式改进、主题更新与用户体验重设计
- 前端应用架构大改造
- OpenTelemetry 插桩
- 参与 OpenTelemetry 贡献，回报丰厚

*（本段由正文结构与核心要点自动整理。）*
