# 动态请求路由与熔断

> 原文标题：Dynamic request routing and circuit breaking
> 原文链接：https://www.cncf.io/blog/2023/07/10/dynamic-request-routing-and-circuit-breaking/
> 发布日期：2023-07-10
> 原文作者：Flynn（Linkerd / Buoyant）

---

## 核心要点

- Linkerd 2.13 一次性带来两个长期被点名的功能：**动态请求路由**（按 header、HTTP method 等属性路由）与**熔断**（停止向失败过多的 endpoint 发送请求）。
- 2.13 把 2.12 的「按 header 匹配」与更早的「按权重切分」合并进同一个 `HTTPRoute`，因此可以组合出 per-user canary、任意调用图位置的 A/B 测试，并且不再需要 `linkerd-smi` 扩展。
- 熔断在 2.13 仍然只支持一种模式：**连续失败计数**；「失败」目前仅指 HTTP 5xx，且配置全部通过 Service 上的 `failure-accrual-*` 注解，而非 CRD。
- 重试退避由三个注解控制：`min-penalty`（首次探测间隔，示例 30s）、`max-penalty`（上限，示例 120s）、`max-failures`（触发阈值，示例 4 次）；首次之后的间隔**指数增长**。
- 最大的坑：**ServiceProfile 不与动态请求路由、熔断组合生效**——存在冲突路由时 ServiceProfile 优先，且会连带使其引用的 workload 上的熔断器失效。

## 导读

这是 Linkerd 项目的一篇特性发布文章，基于作者在 Buoyant Service Mesh Academy 上的一次 workshop 整理而成。它要回答的是：为什么服务网格里的「流量治理」需要从服务级下沉到请求级，以及熔断这个在客户端库时代就有的概念，落到 sidecar 代理上之后行为有什么不同。文章先梳理路由能力从 2.11 到 2.13 的演进，用两段 `HTTPRoute` YAML 讲清加权切分和 header 匹配，再讲熔断的四步状态流转与注解写法，最后专门用一节讲 ServiceProfile 带来的兼容性陷阱和调试手法。

---

Linkerd 2.13 为 Linkerd 带来了两个长期被要求的功能：*动态请求路由*（dynamic request routing）和*熔断*（circuit breaking）。

- 动态请求路由允许基于 header、HTTP method 等条件做 HTTP 路由。
- 熔断是一项韧性（resilience）特性，让 Linkerd 能停止向失败过多的 endpoint 发送请求。

Linkerd 2.12 已经能做一部分动态请求路由，2.13 在这个特性上做了相当大的扩展。熔断则是 Linkerd 2.13 里全新的东西。

## 动态请求路由

在 Linkerd 2.11 及更早版本中，唯一的动态路由机制是 TrafficSplit 扩展加上 `linkerd-smi` 扩展，用于支持基于 Service 名称和期望流量比例的粗粒度切分。例如：

- 渐进式交付（progressive delivery）：把发往 `foo` workload 的请求中的 1% 送到新版本（`foo-new`），其余 99% 继续路由到原版本。如果一切正常，随时间推移逐步调整比例，直到所有请求都发往 `foo-new`。
- 多集群 / 故障转移：把发往 `foo` workload 的所有请求，通过镜像的 `foo-west` Service 路由到另一个集群。

Linkerd 2.12 引入了基于 Gateway API 的 HTTPRoute CRD 做基础 header 路由的能力。这允许按 header 的值路由，但同时不支持加权路由。

Linkerd 2.13 的动态请求路由用 HTTPRoute CRD 把这两个世界合到一起，并进一步扩展为支持基于请求 header、verb 或请求其他属性（但不包括请求体）的加权路由。这比 2.12 及更早版本能做的强大得多。例如：

- 完全不用 `linkerd-smi` 扩展也能实现渐进式交付。
- 渐进式交付可以和 header 路由结合，比如 per-user canary：用一个 header 选出特定的一组用户，然后只对这组用户用新版本 workload 做金丝雀。这样就能只为特定用户群提前上线新功能，而大多数用户继续使用稳定版本。
- 在调用图的任意位置做 A/B 测试：由于动态请求路由可以按 header 或 verb 分流，你可以把用户拆成多组，把每组路由到不同版本的 workload。这为实验、为不同实现或特性的对比提供了条件。

下图对比了 2.13 前后路由能力的变化：

{{< figure src="/images/posts/cncf/446-dynamic-request-routing-and-circuit-breaking/02-routing-evolution.svg"
    caption="2.12 能按 header 匹配但不能再叠加权重；2.13 在同一个 HTTPRoute 里同时支持属性匹配与加权，熔断也是从这一版开始才有的。" >}}

### 侧栏：动态请求路由与 Gateway API

[Gateway API](https://gateway-api.sigs.k8s.io/) 是 Kubernetes SIG-Networking 在 2020 年启动的项目，主要目的是解决 Ingress 资源上注解泛滥带来的问题。2022 年，Gateway API 项目启动了 GAMMA（Gateway API for Mesh Management and Administration）计划，探索如何把 Gateway API 用于服务网格。Linkerd 在这两项工作中都是积极参与者：Gateway API 的能力与灵活性，让 Linkerd 可以在保持其一贯出色的运维简洁性的同时更容易扩展自身功能。

不过有一个重要的前提：由于 Gateway API 最初是为管理入口流量（从集群外进来的流量）而设计的，它的一致性测试（conformance test）还不太适合服务网格，因此 Linkerd 目前无法完全符合 Gateway API 规范。为此，Linkerd 使用 `policy.linkerd.io` 这个 APIGroup 下的 HTTPRoute 资源，而不是官方 Gateway API 的 APIGroup。相关工作正在积极推进。

> 💡 **译注**：为什么「用别人的 CRD 但要放在自己的 APIGroup 下」这件事很重要？因为 CRD 的 `group` 是身份的一部分：放在 `policy.linkerd.io` 下意味着这是 Linkerd 私有的方言，语义由 Linkerd 解释，将来官方 conformance 覆盖到网格场景时可以整体迁移过去；如果直接占用 `gateway.networking.k8s.io`，就变成「声称合规但行为不一致」，那才是真正的兼容性债务。

### 动态请求路由示例

先看一个简单的金丝雀示例。这个例子对发往 `color` Service 的请求做 50/50 切分，一半路由到 `color` Service 背后的 endpoint，一半路由到 `color2` Service 背后的 endpoint。

```
apiVersion: policy.linkerd.io/v1beta2
kind: HTTPRoute
metadata:
 name: color-canary
 namespace: faces
spec:
 parentRefs:
   - name: color
     kind: Service
     group: core
     port: 80           # Match port numbers with what's in the Service resource
 rules:
 - backendRefs:
   - name: color
     port: 80
     weight: 50         # Adjust the weights to control balancing
 - backendRefs:
   - name: color2
     port: 80
     weight: 50
```

这里我要小心区分「Service」和「Service 背后的 endpoint」，因为 HTTPRoute 作用于*发往某个特定 Service 的请求*，把它们路由到*某个 Service 背后的 endpoint*。这就是为什么 `color` 同时出现在 `parentRefs` 和其中一个 `backendRefs` 里也能正常工作的原因——它不会造成环路。

下面是一个 A/B 测试的例子。这里，带如下 header 发往 `smiley` Service 的请求

```
X-Faces-User: testuser
```

会被路由到 `smiley2` Service 背后的 endpoint，其他请求继续发往 `smiley` Service 背后的 endpoint。

```
apiVersion: policy.linkerd.io/v1beta2
kind: HTTPRoute
metadata:
 name: smiley-a-b
 namespace: faces
spec:
 parentRefs:
   - name: smiley
     kind: Service
     group: core
     port: 80
 rules:
 - matches:
   - headers:
     - name: "x-faces-user"   # X-Faces-User: testuser goes to smiley2
       value: "testuser"
   backendRefs:
     - name: smiley2
       port: 80
 - backendRefs:
   - name: smiley
     port: 80
```

关于 A/B 测试有一个关键点：Linkerd 可以在任何地方做动态请求路由，但如果你要基于某个 header 路由，就得确保这个 header 在你打算用它路由的位置上确实存在！这可能意味着你需要小心地把 header 沿着应用的各个 workload 一路传播下去。

关于动态请求路由的更多细节，见其文档：<https://linkerd.io/2/tasks/configuring-dynamic-request-routing/>。

## 熔断

熔断是 Linkerd 2.13 的新特性，但用户要求它已经很久了。它是一种避免用额外流量压垮一个正在失败的 workload endpoint 的机制：

- 某个 workload endpoint 开始失败。
- Linkerd 检测到该 endpoint 的失败，临时停止向该 endpoint 路由请求（*打开*熔断器 / opening the breaker）。
- 过一小段时间后，发送一个测试请求。
- 如果测试成功，熔断器再次*闭合*（closed），允许请求恢复投递。

下图是这四个步骤对应的状态流转：

{{< figure src="/images/posts/cncf/446-dynamic-request-routing-and-circuit-breaking/01-breaker-states.svg"
    caption="熔断器在 closed / open 之间切换：连续失败到阈值就打开并暂停转发，之后按退避间隔发探测请求，成功则重新闭合。" >}}

在 Linkerd 2.13 中，熔断能力还有点受限：

- 只有在发生一定数量的连续失败时，熔断器才会打开。
- 「失败」指 HTTP 5xx 响应；Linkerd 目前还不为熔断器支持响应分类（response classification）。
- 熔断器通过 Service 上的注解配置，所有相关注解的名字里都带「failure-accrual」（来自代码中熔断的内部名称）。

Linkerd 的熔断器预计会快速补齐功能，所以要关注新版本（而且注解的方式应该会被 Gateway API CRD 取代）。

## 熔断示例

要在连续四次请求失败后断开电路，给 Service 加上这些注解：

```
balancer.linkerd.io/failure-accrual: consecutive
balancer.linkerd.io/failure-accrual-consecutive-max-failures: 4
```

`failure-accrual: consecutive` 注解开启熔断，并把它设为「连续失败」模式（这是 2.13 里唯一支持的模式）。

「连续失败」模式的所有配置都使用以 `failure-accrual-consecutive-` 开头的注解；`failure-accrual-consecutive-max-failures` 注解设置熔断器在多少次连续失败后打开。

试试在 30 秒后重新放行流量：

```
balancer.linkerd.io/failure-accrual-consecutive-min-penalty: 30s
```

（这是第一次尝试的间隔。之后延迟会指数增长。）

两次重试之间的等待时间永远不要超过 120 秒：

```
balancer.linkerd.io/failure-accrual-consecutive-max-penalty: 120s
```

熔断的更多信息见其文档：<https://linkerd.io/2/tasks/circuit-breakers/>。

## 需要注意的坑

最大的坑是：在 Linkerd 2.13 中，**ServiceProfile 不与动态请求路由、熔断组合生效**。

具体来说，当 ServiceProfile 定义了路由时，它在冲突路由上优先于其他 HTTPRoute，同时也优先于与 ServiceProfile 中引用的 workload 相关联的熔断器。在可预见的未来，这种设计会保持下去，以尽量减少从没有这些新特性的 Linkerd 版本升级时的意外。

当然，这里的难点在于 Linkerd 2.13 中仍有若干功能必须依赖 ServiceProfile（例如重试和超时）。Linkerd 团队正在积极改进，短期重点是把 HTTPRoute 的功能快速补齐到与 ServiceProfile 对等。

### 调试动态请求路由与熔断

使用这些新特性时最典型的故障，是你启用了一个新特性却看起来没有生效。以下是几条简单的调试经验：

- 第一，*检查 ServiceProfile*。记住，冲突的 ServiceProfile 总是会让 HTTPRoute 或熔断器失效。
- 第二，移除冲突的 ServiceProfile 之后，你可能需要重启 Pod。这是因为 Linkerd proxy 需要判断自己运行在 2.12 模式还是 2.13 模式，而在某些情况下它可能无法平滑地在两种模式之间切换。
- 最后，有一个新命令 `linkerd diagnostics policy`，它会导出大量 Linkerd 内部状态，描述控制面在路由上到底做了什么。它*极其*啰嗦，但能给你海量有助于调试问题的信息。

## 动态请求路由与熔断

合在一起看，动态请求路由和熔断是 Linkerd 2.13 的两个重要新增能力。它们在 2.13 里还比较受限，但要持续关注：随着 Linkerd 继续发展，我们对这些特性有更大的计划。

*如果你想深入这个话题，可以看 [Circuit Breaking and Dynamic Request Routing Deep Dive](https://buoyant.io/service-mesh-academy/circuit-breaking-and-dynamic-routing-deep-dive/) 这场 Service Mesh Academy 的 workshop，动手探索我在这里讲的所有内容！另外，一如既往欢迎反馈——你可以在 [Linkerd Slack](https://slack.linkerd.io/) 上找到 `@flynn`。*

---

## 总结

- **路由的演进方向是「更细的判定条件 + 可叠加权重」**。2.11 只能按 Service 名做粗粒度百分比切分，2.12 能按 header 匹配但不能加权，2.13 把两者合并进同一个 HTTPRoute——这才是 per-user canary 和调用图任意位置 A/B 测试能落地的前提。
- **熔断在 2.13 是「能用但功能窄」的状态**。只支持连续失败计数、只认 5xx、只能用注解配置。把它当 MVP 看，别当完整方案；真正的生产价值要等响应分类和 CRD 化补齐。
- **退避要设上限**。`min-penalty` 设的是首次探测间隔，之后指数增长，所以必须同时设 `max-penalty`（文中示例 120s），否则一个持续失败的 endpoint 可能被「雪藏」到几乎不再被探测。
- **ServiceProfile 是最大的兼容性陷阱**。它在冲突路由上优先，并会连带让关联 workload 的熔断失效；而 2.13 里重试、超时仍然依赖 ServiceProfile，这就形成了一个「想要新特性就得先清掉旧配置」的两难。
- **调试顺序固定**：先查 ServiceProfile 是否有冲突 → 删掉后重启 Pod 让 proxy 切模式 → 最后用 `linkerd diagnostics policy` 看控制面实际的路由决策。跳过第一步，后面两步基本是白费。
- **一句话**：2.13 把 Linkerd 的流量治理从「服务级切分」推进到「请求级分流 + 失败隔离」，但代价是要重新审视你现有的 ServiceProfile 资产。
