# Kitex Proxyless 实践：用 Istio 与 OpenTelemetry 实现泳道

> 原文标题：Kitex proxyless practice: traffic lane implementation with Istio and OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2023/01/11/kitex-proxyless-practice-traffic-lane-implementation-with-istio-and-opentelemetry/
> 发布日期：2023-01-11
> 原文作者：CoderPoet、Guangming Luo

---

## 核心要点

- Kitex Proxyless 让 Go 微服务直连 istiod 消费 xDS，不再部署 Envoy sidecar：控制面复用 Istio，数据面换成一个内嵌 xDS 客户端的 RPC 框架。
- 路由链路是 `xDS Router MW` 先 watch LDS/RDS 命中规则、把选中的 Cluster 写进 `EndpointInfo.Tag`，再由负载均衡按 Tag 过滤实例。
- 单靠路由能力做不成泳道：真正的关键是把「染色标识」与「业务属性」解耦，用 OpenTelemetry Baggage 让标识沿全链路透传。
- 染色只在网关做一次（按条件或按比例），后续每一跳服务只认 Baggage 里的 `env=dev`，业务属性再怎么变也不用改路由规则。
- 改造后的 Bookinfo demo 把调用链拆成两条泳道：未染色的 Base lane（reviews v1/v3 轮询）与染色的 Branch lane（reviews-v2 → ratings-v2）。
- 这套做法的收益是治理规则 Spec、控制面、下发协议、异构数据面能力在 Proxy 与 Proxyless 两种部署形态下保持统一。

## 导读

全链路灰度最难的一步，往往不是「配一条路由规则」，而是让这条规则在所有服务的每一跳都成立。这篇文章给出一个可落地的答案：把 Istio 的 xDS 规则喂给 Kitex（不走 sidecar），再用 OpenTelemetry Baggage 把「这条流量属于哪条泳道」这个信息带过整条调用链。作者先讲清单跳路由的原理与它的局限，再解释为什么用业务属性（比如 uid）当匹配条件会走进死胡同，最后用改造过的 Bookinfo demo 演示两条泳道如何并行生效。读完你能拿到一套「网关染色 + Baggage 透传 + xDS 路由」的完整思路，以及它落地时的取舍。

---

*本文主要介绍基于 Kitex Proxyless 实现流量路由，以及用 Kitex 与 Hertz 重写的 Bookinfo demo，目的是演示如何用 xDS 在实践中实现泳道。*

前言：Kitex Proxyless 让 Kitex 服务无需 Envoy sidecar 即可与 istiod 直接交互，基于 xDS 协议动态获取控制面下发的服务治理规则，并转换成 Kitex 的规则来实现流量路由等治理功能。基于 Kitex Proxyless，Kitex 可以在没有 sidecar 的情况下被 Service Mesh 管理；同时在多种部署形态下，治理规则 Spec、治理控制面、治理下发协议以及异构数据治理能力都能保持统一。本文通过用 Kitex 和 Hertz 重写 Bookinfo 项目，演示如何用 xDS 协议实现泳道。

## 1. 引言

### Kitex Proxyless

[Kitex](https://github.com/cloudwego/kitex) 是字节跳动开源的 Golang RPC 框架，已原生支持 xDS 标准协议，可以以 Proxyless 方式被 Service Mesh 管理。详细设计见：[Proposal: Kitex support xDS Protocol](https://github.com/cloudwego/kitex/issues/461)；官方文档见 [Kitex/Tutorials/Advanced Feature/xDS Support](https://www.cloudwego.io/docs/kitex/tutorials/advanced-feature/xds/)。

Kitex Proxyless 指的是：Kitex 服务可以绕过 Envoy sidecar 直接与 istiod 交互，基于 xDS 协议动态获取控制面下发的服务治理规则，再把这些规则翻译成 Kitex 对应的规则，从而实现流量路由等治理功能（流量路由正是本文的重点）。

基于 Kitex Proxyless，Kitex 应用可以在没有 sidecar 的情况下被 Service Mesh 统一管理，因此治理规则 Spec、治理控制面、治理下发协议、异构数据治理能力都能在多种部署形态下统一。

下图对比两种数据面形态——控制面是同一套 istiod，差别只在于谁来翻译规则：

{{< figure src="/images/posts/cncf/292-kitex-proxyless-practice-traffic-lane-implementation-with-istio-and-opentelemetry/01-proxy-vs-proxyless.svg"
    caption="Proxy 模式把 xDS 规则交给 sidecar 里的 Envoy 执行，业务进程与治理逻辑解耦但多了一跳和一份资源；Proxyless 把这层翻译搬进 RPC 框架内部，控制面不变、数据面变薄。" >}}

### 流量路由

流量路由指的是：根据请求携带的特定元数据标识，把流量路由到指定目的地的能力。

流量路由是服务治理的核心能力之一，也是 Kitex Proxyless 最先支持的业务场景。

[Kitex](https://github.com/cloudwego/kitex) 基于 xDS 实现流量路由的方式如下：

具体流程：

1. 在 Pick Cluster（路由环节）加一个 xDS Router MW，watch 目标服务的 LDS 与 RDS。
2. 感知 LDS 变化，从目标服务的 LDS 中提取 Filter Chain 和内联的 RDS。
3. 感知 RDS 变化，基于 VirtualHost 与 ServiceName 匹配拿到目标服务的路由配置（支持前缀、后缀、精确、通配符匹配）。
4. 遍历并处理命中的 RDS 里的路由规则。路由规则分为两部分（参考路由规范定义）：

- Match：
  - Path（必需）：从 rpcinfo 中提取 Method 进行匹配；
  - HeaderMatcher（可选）：从 metainfo 中提取对应的元数据 KeyValue 进行匹配。
- Route：
  - Cluster：标准 Cluster。
  - WeightedClusters（权重路由）：在 MW 内部按权重选择 cluster。
  - 把选中的 Cluster 写入 `EndpointInfo.Tag`，供后续服务发现使用。

可以看到，流量路由就是一个按某种规则选出对应 SubCluster 的过程：

{{< figure src="/images/posts/cncf/292-kitex-proxyless-practice-traffic-lane-implementation-with-istio-and-opentelemetry/02-xds-router-chain.svg"
    caption="xDS Router MW 只负责「选哪一组实例」，把结果写进 EndpointInfo.Tag；真正挑具体实例仍是负载均衡器的活。两者的分界正是这套设计的可扩展之处。" >}}

## 2. 泳道

基于流量路由能力可以扩展出很多使用场景，比如 A/B 测试、金丝雀发布、蓝绿发布等，以及本文的重点：泳道（Traffic Lane）。

泳道可以理解为：按某种方式（例如部署环境）把一组服务实例切分开，再基于路由能力与全局元数据，让流量按精确的规则在指定的服务实例「泳道」里流动（逻辑上类似游泳池里的分道）。泳道可以用于全链路灰度发布。

在 Istio 中，我们通常用 DestinationRule 的 subset 对实例分组，把一个服务拆成多个 subset（例如基于 version、region 等属性），再配合 VirtualService 定义对应的路由规则，把流量打到相应的 subset。这样就实现了泳道内的单跳路由能力。

但仅有流量路由能力还不足以实现泳道。当一个请求跨越多个服务时，我们需要一套好的机制来准确识别流量，并基于这个特征为每一跳流量配置路由规则。

如下图所示：假设我们要让某个用户请求被准确地路由到 service-b 的 v1 版本，最容易想到的做法是在请求头里放一个 `uid = 100`，再配置相应的 VirtualService 去匹配请求头里的 `uid = 100`。

但这种做法有几个明显缺陷：

1. **不够通用**：如果把某个具体业务属性（例如 uid）当作流量路由的匹配规则，这个业务属性就必须在整条链路上被手工透传。这对业务侵入性很强，需要业务方配合。此外，以后想换用其他业务属性时，全链路所有服务都要改一遍才能适配，所以这是很不常规的做法。
2. **路由规则容易频繁变更，导致规则膨胀**：当路由规则以具体业务属性（例如 uid）作为匹配条件时，想换一个业务属性、或者给另一批用户配规则，就得修改原有规则，或者为不同业务属性反复定义多条规则，很容易造成路由规则堆积、难以维护。

因此，要做到全链路统一的流量路由，还需要更通用的流量染色能力，以及把染色标识沿全链路透传下去的能力。

### 流量染色

流量染色指的是给请求流量打上一个特殊标识，并让这个标识在整个请求路径上被携带。所谓泳道，就是路径上所有服务都基于统一的灰度流量染色标识来设置流量路由规则，从而把流量精确地控制在不同的泳道里。

通常，流量染色在网关层完成，原始请求中的元数据按一定规则（条件与比例）被转换成相应的染色标识：

- **按条件染色**：当请求元数据满足某些条件（例如请求头里 `uid = 100`、cookie 匹配）时，给当前请求打上染色标识。
- **按比例染色**：按比例给请求打上染色标识。

有了统一的流量染色机制，配置路由规则时就不必关心具体的业务属性标识，只需按染色标识配置路由。具体的服务属性被抽象成条件染色规则，通用性更强；即使业务属性变了，路由规则也不用频繁改动。

#### 染色标识透传

染色标识通常通过 Tracing Baggage 透传。Baggage 用于在整个调用链（全链路）上传递业务自定义的 KV 属性，例如流量染色标识，以及 AccountID 这类业务标识。

我们通常用 Tracing Baggage 机制把相应的染色标识透传到全链路。大多数 Tracing 框架都支持 Baggage 概念，比如 OpenTelemetry、Skywalking、Jaeger 等。

有了这样一套通用的全链路透传机制，服务只需要配置一次 tracing，之后业务属性标识再怎么变都不需要重新适配。

下一节用具体工程示例，介绍并演示如何基于 Kitex Proxyless 与 OpenTelemetry Baggage 实现泳道。

> 💡 **译注**：Baggage 之所以能做这件事，是因为它是随 trace context 一起传播的「没有语义的键值袋」。把它和路由规则绑定的关键收益在于**解耦**：路由规则依赖的是一组稳定的键（如 `env`），而不是易变的业务字段（如 `uid`）。这也解释了为什么染色只该在网关做一次——一旦每个服务都自己判断「要不要染色」，一致性就没了，泳道也就散了。

## 3. Demo 介绍：Bookinfo

该 demo 用 [Hertz](https://github.com/cloudwego/hertz) 和 [Kitex](https://github.com/cloudwego/kitex) 重写了 [Istio Bookinfo](https://istio.io/latest/zh/docs/examples/bookinfo/) 项目：

- 用 **istiod** 作为 xDS server，也作为 CRD 配置与下发的入口；
- 用 **wire** 实现依赖注入；
- 用 **opentelemetry** 实现全链路追踪；
- 用 [Kitex-xds](https://github.com/kitex-contrib/xds) 和 **opentelemetry baggage** 以 proxyless 方式实现泳道；
- 用 **arco-design** 和 **react** 实现 [Bookinfo](https://github.com/cloudwego/biz-demo/blob/main/bookinfo/README_CN.md) 的前端界面。

### 业务架构

与原版 Bookinfo 一致，整体业务架构分为四个独立的微服务：

- `productpage`：调用 `details` 和 `reviews`；
- `details`：包含书籍信息；
- `reviews`：包含书籍相关评论，同时调用 `ratings`；
- `ratings`：包含由书籍评论组成的评分信息。

`reviews` 有三个版本：

- v1 版本调用 ratings 服务，用一颗 ⭐️ 展示评分。
- v2 版本调用 ratings 服务，用五颗 ⭐⭐⭐⭐⭐ 展示评分。
- v3 版本不调用 ratings 服务。

### 泳道划分

整条调用链被分成两条泳道：

- Base lane：未染色的流量走 base 泳道。
- Branch lane：染色流量走 reviews-v2 → ratings-v2 这条分支泳道。

下图把两条泳道画在一起，实线是 Base lane、虚线是 Branch lane：

{{< figure src="/images/posts/cncf/292-kitex-proxyless-practice-traffic-lane-implementation-with-istio-and-opentelemetry/03-traffic-lane.svg"
    caption="网关只染一次色（uid=100 → baggage env=dev），productpage 只负责透传；之后 reviews 与 ratings 各自按 Baggage 决定落在哪个 SubCluster，这才构成一条完整的泳道。" >}}

### 流量染色

网关负责流量染色。例如请求头里带 `uid=100` 的请求会被染色，并携带 `env=dev` 的 baggage。

染色方式视网关不同而不同。例如选择 Istio Ingress 作为网关时，可以用 **EnvoyFilter + Lua** 编写网关染色规则。

### 工作负载打标

1. 给工作负载打上对应的版本标识。

以 `reviews` 服务为例，只需给相应的 pod 打上 `version: v1` 即可。

2. 基于 DestinationRule 为服务设置一系列 subset：

- Productpage：v1
- Reviews：v1、v2、v3
- Ratings：v1、v2

### 流量路由规则

网关已经把请求头染上 `uid=100` 并自动加载了 `env=dev` 的 baggage，因此我们只需按请求头匹配路由。原文在此处给出的配置示例以截图形式呈现（无文本版），按正文描述，这份规则要表达的就是 Istio 路由的常规语义：match 里认携带 `env=dev` 的请求，route 里把目标指向对应的 subset。

> 💡 **译注**：这里值得注意的分工是「染色在网关、路由在每一跳」。网关只需要写一次 Lua 就完成了染色，而每个业务服务既不需要解析业务字段、也不需要知道 `uid` 的存在，只按 `env` 这个通用键做判断。这正是泳道方案能同时做到「对业务零侵入」和「规则稳定」的原因——代价是全链路必须保证 Baggage 不丢，任何一跳若把 baggage 丢掉，泳道就断在那一跳。

### 验证效果

1. Base lane

入站流量中不带 `uid=100` 请求头的请求会被自动路由到 base 泳道，也就是 `reviews` 服务的 v1 与 v3 轮询，因此评分会在 0 分和 1 分之间轮转。

2. Branch lane

我们用浏览器的 **mod-header** 插件模拟入站请求头携带 `uid=100` 的场景。

再点一次刷新按钮，可以看到请求命中了分支泳道，泳道成功生效。

## 4. 总结与展望

至此，我们基于 Kitex Proxyless 与 OpenTelemetry 实现了一条完整的全链路泳道，并且可以在没有 Envoy sidecar 的情况下，基于 Istio 标准治理规则 Spec 为 Kitex 设置相应的路由规则。

除流量路由能力之外，Kitex Proxyless 也在持续迭代和优化，以满足数据面治理能力的更多需求。作为 Service Mesh 数据面的一种探索与实践，Proxyless 不仅丰富了数据面的部署形态，也希望能持续打磨 [Kitex](https://github.com/cloudwego/kitex)，提升其在开源生态兼容方面的能力，共建更开放包容的微服务生态。

## 5. 相关项目

以下是 demo 涉及的项目：

- biz-demo：<https://github.com/cloudwego/biz-demo>
- kitex：<https://github.com/cloudwego/kitex>
- hertz：<https://github.com/cloudwego/hertz>
- kitex-xds：<https://github.com/kitex-contrib/xds>
- kitex-opentelemetry：<https://github.com/kitex-contrib/obs-opentelemetry>
- hertz-opentelemetry：<https://github.com/hertz-contrib/obs-opentelemetry>

该 demo 已提交到 biz-demo 仓库，并将持续优化。biz-demo 会收录一些基于 CloudWeGo 技术栈、带具体业务场景的完整 demo，初衷是为企业用户在生产环境使用 CloudWeGo 提供有价值的参考。欢迎贡献者参与 CloudWeGo biz-demo 的建设，一起做点有意思的事。

---

## 总结

- **泳道 = 染色 + 透传 + 逐跳路由**：三者缺一不可。只有路由没有染色，规则会绑死在业务字段上；只有染色没有透传，泳道在第一跳之后就会断掉。
- **Proxyless 换掉的是数据面形态，不是控制面**：istiod 依旧下发同一套 xDS 规则，Kitex 负责把规则翻译成自己的治理动作，因此治理 Spec 与下发协议在多形态下保持统一。
- **路由与负载均衡是两个阶段**：`xDS Router MW` 只把选中的 Cluster 写进 `EndpointInfo.Tag`，具体实例由 LB Picker 在该 Tag 过滤后的集合里挑，这个分层让路由策略与负载均衡策略可以独立演进。
- **规则稳定性来自抽象层次**：路由规则匹配的是 `env` 这类通用键，业务属性被下沉到网关的条件染色规则里，业务字段变更不再引起路由规则膨胀。
- **前提条件容易被忽略**：染色必须在网关单点完成且全链路 baggage 不丢；任何一跳丢弃 baggage 或私自重新染色，都会让泳道语义失效。

一句话概括：Proxyless 让「谁执行治理规则」变得可选，而 Baggage 让「这条流量是谁」变得可传递——两者合起来才撑起全链路泳道。
