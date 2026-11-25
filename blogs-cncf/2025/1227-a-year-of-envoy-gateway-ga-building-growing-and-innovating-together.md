# Envoy Gateway GA 一周年：共建、成长与持续创新

> 原文标题：A Year of Envoy Gateway GA: Building, Growing, and Innovating Together
> 原文链接：https://www.cncf.io/blog/2025/06/11/a-year-of-envoy-gateway-ga-building-growing-and-innovating-together/
> 发布日期：2025-06-11
> 原文作者：Erica Hughberg

---

## 核心要点

- Envoy Gateway 于 2024 年 3 月达到 GA（1.0），一年内连续发布 1.1、1.2、1.3、1.4 四个大版本。
- 项目从第一天起就是开源的：从未闭源、从未被单一商业实体拥有或控制，构建者社区同时向上游 Envoy Proxy 提交代码。
- 构建者社区目前有 **211 名贡献者、来自 54 家公司**；最近的 v1.4 版本有 **65 名构建者**贡献功能、修复与文档。
- 除终端用户外，Knative、KServe、AIBrix、k0rdent、Kuadrant 等项目把 Envoy Gateway 作为自身方案的入口层复用。
- Gateway-Helm Chart 的月度拉取量持续上升，尤其进入 2025 年后更为明显。
- 作者把社区分成三类：构建者、最终用户，以及「沉默的采用者」——直接拉镜像大规模运行、却很少在 Slack 或 GitHub 露面的人。

## 导读

这是一篇由项目 maintainer 写的 GA 周年回顾，但它没有停在功能清单上，而是先花篇幅回答一个更基础的问题：GA 到底承诺了什么。作者的答案是「起跑线而非终点」——1.0 只是证明地基够结实，真正的加速发生在之后的四个版本里。文章最有价值的部分是对社区结构的三分法：构建者、显性用户、沉默采用者，并指出最后一类往往才是项目最关键的支撑。文末附了一份「精选集」，把 1.1 到 1.4 每个版本最重要的五个功能列了出来，可以直接当作版本演进路线图看。

---

## GA 意味着什么？

一年里可以发生很多事，而对 [Envoy Gateway](https://gateway.envoyproxy.io) 来说，自从它[一年多前](https://gateway.envoyproxy.io/news/blogs/1.0-release/1.0-release/)达到通用可用（GA）以来，确实发生了很多事。在展开里程碑之前，我们先停下来聊聊「达到 GA」意味着什么。

GA 是一种承诺的等级、一枚信心的印章，也是「项目已可用于生产」的宣告。它意味着可靠性与稳定性。但它并不意味着旅程结束。它不是终点线。GA 是一块跳板，是一个信号：地基已经足够结实，可以在上面搭建并更快前进。

这正是我们在 Envoy Gateway 身上看到的：一年令人惊叹的功能创新、加速与社区成长。

下图是 Envoy Gateway 在架构中的位置——控制面负责把声明式配置翻译成 Envoy 的数据面配置：

{{< figure src="/images/posts/cncf/1227-a-year-of-envoy-gateway-ga-building-growing-and-innovating-together/01-control-data-plane.svg"
    caption="Envoy Gateway 是控制面：watch Gateway API 资源、翻译成 Envoy 配置并通过 xDS 下发给 Envoy Proxy 数据面，实际转发由数据面完成。" >}}

## Envoy Gateway 的 DNA：在开放中构建

[Envoy Gateway](https://gateway.envoyproxy.io) 在很多方面都很特别。Envoy Gateway *诞生*于开源世界。它从未闭源，也从未被单一的商业实体拥有或控制。它由一个构建者与用户组成的社区共同创造，大家一起让它能在大规模场景下轻松发挥 Envoy Proxy 的能力。作为 Envoy 生态的一部分，Envoy Gateway 与 Envoy Proxy 协同工作，构建者社区同时为数据面与控制面做贡献。

这份 DNA 很重要。它定下的不只是代码的基调，还有文化的基调。

## 从 1.0 到 1.4：加速的一年

[Envoy Gateway](https://gateway.envoyproxy.io) 于 2024 年 3 月 GA，作为 Kubernetes Gateway API 的一个高性能、功能完整的实现。即便在当时，它也已经超出了 Gateway API 的范围，用简单易用的方式把 Envoy Proxy 的关键能力暴露了出来。

自 1.0 以来，我们经历了四个大版本，充满了新功能、性能改进与细节打磨。构建者不只是在改进 Envoy Gateway，他们也向上游 Envoy Proxy 贡献，确保控制面与数据面同步演进。

正是构建者与用户组成的社区定义并创造了 Envoy Gateway 的今天与未来。这是一场由实际需求驱动的社区努力，环境健康而乐于协作。

Envoy Gateway 的影响力超出了在自身应用与系统中使用它的最终用户。其他项目，例如 [Knative](https://knative.dev/docs/)、[KServe](https://kserve.github.io/website/latest/)、[AIBrix](https://aibrix.readthedocs.io/latest/)、[k0rdent](https://k0rdent.io/) 与 [Kuadrant](https://kuadrant.io/)，也在各自的方案中利用了 Envoy Gateway。

{{< figure src="/images/posts/cncf/1227-a-year-of-envoy-gateway-ga-building-growing-and-innovating-together/02-ecosystem.svg"
    caption="下游项目把 Envoy Gateway 当作 north-south 流量的基础设施复用：Serverless 运行时、模型推理路由、LLM 网关底座、集群模板与 API 管理层各自内嵌它。" >}}

最后，在 [Envoy](https://envoyproxy.io) 生态内部，[Envoy AI Gateway](https://aigateway.envoyproxy.io) 已经演进为对 Envoy Gateway 功能的扩展，以应对 AI 流量处理快速涌现、不断变化的需求。

## Envoy Gateway 周围的三类社区

回看 [Envoy Gateway](https://gateway.envoyproxy.io) 的第一年，不可能忽视三类彼此不同却相互连接的社区的影响：

### 1. 构建者社区

构建者是谁？他们是来自最终用户组织与厂商的 maintainer、contributor 与指导委员会成员。

今天，构建者社区有 211 名贡献者、代表 54 家不同的公司。在最新的 v1.4 版本中，有 65 名构建者为项目贡献了功能、缺陷修复与文档。

他们是 Envoy Gateway 快速演进的核心。

### 2. 最终用户社区

Envoy Gateway 不只是被构建出来，它也在被使用。采用率在增长：站点上新增了展示最终用户的 logo，也有最终用户成为项目 maintainer。采用者从创新初创公司到《财富》500 强企业，运行在关键规模上，这是一个汇集了多元视角的最终用户社区。

我们看到 Gateway-Helm Chart 的月度拉取量在上升，2025 年尤为明显。
用户不只是在部署它，他们在它*之上*构建。

你可以加入最终用户社区，在 [Slack](https://communityinviter.com/apps/envoyproxy/envoy) 的 #gateway-users 频道以及每周四的最终用户社区会议上交流。这些渠道的存在，是为了在采用与使用 Envoy Gateway 的过程中相互支持。

最终用户以许多不同的方式为社区做贡献：互相帮助、提问、分享对新功能的想法，以及提交 GitHub issue。

### 3. 沉默的采用者社区

然后是「沉默」的社区——我这样称呼那些我们并不总能在 Slack 或 GitHub 上直接听到声音的采用者。这些人拉取镜像、大规模运行 Envoy Gateway，有时我们只是在会议上通过一句轻描淡写的「嘿，我们在用 Envoy Gateway」才知道他们的存在。

他们或许沉默，但他们也是故事的一部分，甚至可以说是最关键的一部分。真实世界的使用至关重要，它以看不见却不可或缺的方式推动项目前进。所以当他们开口，无论声音多低，我们都会听。房间里最响亮的声音，并不总是最有分量的那个。

## 个人反思：从旁观者到贡献者

在我加入社区很久之前，我只是一个关注者。我远远地观察 Envoy Gateway，为它的潜力感到兴奋。我记得看到[那篇在 Medium 上宣布 Envoy Gateway 的博文](https://blog.envoyproxy.io/introducing-envoy-gateway-ad385cc59532)，当时觉得它来得太少、太晚。即便在那时，我也恨不得昨天就能用上。我厌倦了那些沉重、功能臃肿的网关方案——它们做了太多事，反而把我需要的、简单日常的 API 流量处理搞复杂了。我也对 Ingress 方案上过多的 annotation 感到沮丧。

Envoy Gateway 讲得通。它清晰、简单、可扩展，而且强大。Gateway API 也讲得通。我当时很不耐烦，而它那时还没到位。现在，2025 年，情况不一样了。我为我们所处的位置、为我们和整个行业前进的速度感到兴奋。过去这一年比我预想的更快，而我们仍在加速。

当年我绝不会相信今天能写下这篇文章——不是作为旁观者，而是作为 Envoy Gateway 的贡献者、Envoy AI Gateway 的 maintainer，在 Envoy 社区内紧密协作。我常常为沉默的用户发声，把他们的需求传达出去，确保他们被照顾到。我也指导刚开始开源之旅的贡献者。这对我自己同样是一段旅程，我期待更多人加入。

这是一个构建者的社区，一群共同塑造云原生流量处理未来的人，因为连接、让软件组件能够通信、以及管理这种通信，都是至关重要的。

## 展望未来

一年前，Envoy Gateway 达到 GA。那不是终点线，而是起跑线。

开放构建。一起成长，创新更快。这就是到目前为止的故事。而如果过去一年能说明什么，下一年会更令人兴奋。

感谢每一位构建者、使用者、沉默的采用者，以及在旁观席上喝彩的人。
让我们继续构建。让我们继续想象什么是可能的，并把它变成现实。

## 截至目前的 Envoy Gateway 精选集

因为我喜欢精选集，我整理了一份完全带个人偏见的榜单：自 1.0 GA 发布以来，每个版本我心中最重要的五个功能。我迫不及待想看到我们接下来走向哪里。最好的部分是什么？我们一起构建。加入社区，帮助塑造 1.5 及之后的版本。

### [1.1 版本](https://gateway.envoyproxy.io/news/releases/v1.1/)

1. 使用 Backend 资源把流量路由到 Kubernetes 之外 [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/backend/)
2. 通过 UDS 用 Backend 资源连接 ExtProc [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/backend/#restrictions)
3. 利用可选的客户端证书实现 Client 到 Gateway 的渐进式 mTLS 上线 [[链接]](https://gateway.envoyproxy.io/docs/api/extension_types/#clientvalidationcontext)
4. 复用 BackendTrafficPolicy：把策略应用到多个 targetRef [[链接]](https://gateway.envoyproxy.io/docs/api/extension_types/#backendtrafficpolicyspec)
5. 允许用户重新排列 Envoy HTTP filter 的顺序 [[链接]](https://gateway.envoyproxy.io/docs/tasks/operations/customize-envoyproxy/#customize-filter-order)

### [1.2 版本](https://gateway.envoyproxy.io/news/releases/v1.2/)

1. 基于 JWT Claims 的授权实现资源访问控制 [[链接]](https://gateway.envoyproxy.io/docs/tasks/security/jwt-claim-authorization/)
2. 支持 IPv4/IPv6 双栈 [[链接]](https://gateway.envoyproxy.io/docs/tasks/operations/customize-envoyproxy/#customize-envoyproxy-ip-family)
3. 直接响应与 Header 重写 [[直接响应]](https://gateway.envoyproxy.io/docs/tasks/traffic/direct-response/) [[请求 Header]](https://gateway.envoyproxy.io/docs/tasks/traffic/http-request-headers/) [[响应 Header]](https://gateway.envoyproxy.io/docs/tasks/traffic/http-response-headers/)
4. 主备故障转移 [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/failover/)
5. HTTPRoute 中的会话保持 [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/session-persistence/)

### [1.3 版本](https://gateway.envoyproxy.io/news/releases/v1.3/)

1. API Key 认证 [[链接]](https://gateway.envoyproxy.io/docs/tasks/security/apikey-auth/)
2. 动态的基于成本的限流配置 [[链接]](https://gateway.envoyproxy.io/docs/api/extension_types/#ratelimitcost) [[在 Envoy AI Gateway 中的使用]](https://aigateway.envoyproxy.io/docs/capabilities/usage-based-ratelimiting)
3. 自定义响应覆盖，例如自定义 404 页面 [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/response-override/)
4. BackendTrafficPolicy API 支持响应压缩 [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/response-compression/)
5. 基于 CIDR 的客户端 IP 访问控制 [[链接]](https://gateway.envoyproxy.io/docs/api/extension_types/#principal)

### [1.4 版本](https://gateway.envoyproxy.io/news/releases/v1.4/)

1. EnvoyExtensionPolicy 支持 Lua [[链接]](https://gateway.envoyproxy.io/docs/tasks/extensibility/lua/)
2. 动态上游目标选择 [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/backend/#dynamic-forward-proxy)
3. 从 Kubernetes Secret 注入后端凭证 [[链接]](https://gateway.envoyproxy.io/docs/tasks/security/credential-injection/)
4. 区域感知路由，降低延迟并优化成本 [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/zone-aware-routing/)
5. 用请求缓冲保护你的应用 [[链接]](https://gateway.envoyproxy.io/docs/tasks/traffic/request-buffering/)

## 开始使用 Envoy Gateway 与社区

还没试过 Envoy Gateway？用 quickstart 跑起来：<https://gateway.envoyproxy.io/docs/tasks/quickstart/>
我最好的建议是在本地用 Docker Desktop 的 Kubernetes 集群试一下，那会让生活轻松很多。

我期待在社区里、在 Slack 上、在我们的最终用户会议上见到你。

**在 Slack 上加入我们：** <https://communityinviter.com/apps/envoyproxy/envoy>

在 #gateway-users 频道找到我们

**对 Envoy Gateway 有疑问？**

随时在 GitHub Q&A 提问：<https://github.com/envoyproxy/gateway/discussions/new?category=q-a>

> 💡 **译注**：为什么 Envoy Gateway 要把「沉默的采用者」单列成一类社区？因为开源项目的可见度指标（Star、issue、Slack 发言）与真实使用量之间存在系统性偏差——越是把它当基础设施、越是不打算改它的人，越不会出现在任何渠道里。Envoy Gateway 用 Gateway-Helm Chart 的下载量作为替代信号，正是因为 Helm chart 是这类「装完就走」用户的典型入口。对项目方来说，这意味着路线的优先级不能只看最有话语权的人；对用户来说，这也解释了为什么你不提 issue 时，你的场景可能长期不被优化。

---

## 总结

- **GA 是承诺的起点**：1.0（2024 年 3 月）证明的是可靠性与生产可用，之后 1.1–1.4 四个版本才承载了功能加速。
- **开源 DNA 决定协作方式**：项目从未被单一厂商拥有，构建者同时向控制面与上游 Envoy Proxy 提交，避免控制面与数据面脱节。
- **社区三层结构**：211 名贡献者 / 54 家公司构成构建者层；显性用户贡献 issue 与功能想法；沉默采用者用下载量体现真实规模。
- **被当作基础设施复用**：Knative、KServe、AIBrix、k0rdent、Kuadrant 内嵌 Envoy Gateway，Envoy AI Gateway 则把它扩展到 AI 流量场景。
- **版本主线**：1.1 打通 K8s 外后端与 UDS、1.2 补 JWT 授权与双栈、1.3 加 API Key 与成本限流、1.4 引入 Lua 与区域感知路由。
- 一句话概括：Envoy Gateway 的一年说明 GA 之后最该做的不是加功能，而是让控制面与数据面、构建者与使用者同步演进。
