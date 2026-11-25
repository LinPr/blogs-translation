# 你的 Kubernetes 健康检查正在意外唤醒服务，这是修复方案

> 原文标题：Your Kubernetes health checks are accidentally waking your services. Here's the fix.
> 原文链接：https://www.cncf.io/blog/2026/07/29/your-kubernetes-health-checks-are-accidentally-waking-your-services-heres-the-fix/
> 发布日期：2026-07-29
> 原文作者：KubeElasti 维护者

---

## 核心要点

- scale-to-zero 在生产环境失效的最常见原因不是缩容逻辑，而是健康检查：负载均衡器每 30 秒一次的探针会被 resolver 当成真实流量，不断触发扩容。
- KubeElasti 新增 ProbeResponse：在 resolver 上按 method、path（Exact/PathPrefix/RegularExpression）、header、query 参数匹配探针请求并直接应答，不再通知 operator。
- 规则自上而下求值、首个匹配生效；未命中则走原逻辑（入队并扩容），所以它是「闸门」而不是扩容的替代品。
- 该能力只在 proxy 模式（服务缩到 0 副本）下生效；服务有活跃副本时 resolver 完全退出请求路径，因此运行期零延迟惩罚、零额外组件。
- 收益最大的场景是 GPU 负载、按实例计费的商业软件、内部开发/预览环境与东西向健康检查（Istio 等 mesh 的连通性探测）。
- 配置前应先盘点探针来源（云 LB、ingress 注解、uptime 监控、service mesh），并让应答 body 与真实服务的健康响应一致。

## 导读

「缩到零就省钱」是个漂亮的说法，但在云上落地时总会撞上同一个矛盾：负载均衡器要求后端「活着」，自动伸缩器要求服务「可以死」。这两件事在零副本部署里天然对立，结果就是探针把刚睡下的服务叫醒，账单回到原点。KubeElasti 的 ProbeResponse 从 resolver 这一层切入，用一组匹配规则把「合成健康流量」和「真实业务流量」区分开。本文讲清问题为什么必然发生、常规方案为什么失败、ProbeResponse 的配置与匹配语义，以及哪些负载最值得启用它。

---

*当健康检查把你缩容的服务重新拉起时，scale-to-zero 就崩了。本文讲 KubeElasti 的 ProbeResponse 如何让 Kubernetes 服务真正保持闲置，同时让负载均衡器与 uptime 监控继续满意。*

scale-to-zero 在纸面上完美。

服务闲置。没有 Pod。没有账单。

然后你把它部署到生产，发现了一个没人提醒过你的问题：负载均衡器并不知道你的 Pod 是「故意不在的」。它继续发健康检查。每一次健康检查都打到你的 resolver 上。resolver 尽职尽责地把这理解为扩容信号。于是你的 Pod 被唤醒。

你又在为闲置的 Pod 付钱了。

这不是 KubeElasti 的缺陷，而是现代基础设施拼接方式里的一种根本性张力。负载均衡器需要知道服务「活着」，Kubernetes 自动伸缩器需要知道服务「死了」。自打第一个团队尝试在云负载均衡器后面跑零副本部署以来，这两件事就一直相互冲突。

KubeElasti 的新特性 ProbeResponse 直接化解了这个张力。

## 没人愿意谈的那个问题

在多数生产环境里，scale-to-zero 是这样坏掉的：

你把服务配置成闲置 10 分钟后缩容。

你的负载均衡器被设置为每 30 秒做一次健康检查。

最后一个 Pod 终止的那一刻，两件事同时发生：

- 你的 Kubernetes Service 现在指向 KubeElasti 的 resolver。
- 你的负载均衡器发出 `GET /healthz`。

resolver 收到请求。对 KubeElasti 来说，任何入站请求都是一个信号：「有人需要这个服务。」它通知 operator，operator 开始扩容。

你从来没有真正闲置过，你只是加了一个每 30 秒就把工作负载叫醒一次的循环。

这个问题以三种形态出现：

1. **云负载均衡器**
   AWS ALB、GCP Load Balancer、Azure Application Gateway——它们都需要周期性健康检查才能安全地路由流量。这些检查频繁、执着，而且完全不理解「故意闲置」这个概念。
2. **Kubernetes 的 liveness 与 readiness 探针**
   即使是配置在 Pod 上的内部探针，也常常在 ingress 层被复制一份。一个已经缩到零、但仍注册在 uptime 监控里的服务，同样会被探测请求触发。
3. **平台监控**
   内部开发者平台、Istio 这类 service mesh、Prometheus Blackbox Exporter 这类可观测性栈，都会持续探测端点以确认可用性。它们没有一个能区分「服务降级」和「服务被刻意闲置」。

结果是：配置了 scale-to-zero 的团队，实际拿到的节省是 0%，因为他们的监控栈从不允许服务停留在零。

## 为什么常规建议不奏效

典型的建议是把健康检查端点的路由与业务路由分开。「把健康检查放到另一个 Service 上」，人们会说。

这行不通，原因有三个：

第一，你并不总能控制健康检查的配置。云负载均衡器检查的是服务注册的那个 IP 和端口，你没法让 AWS ALB 对 `/healthz` 使用另一个后端。

第二，拆分路由会带来团队永远维护不好的运维复杂度。随着时间推移必然漂移，健康检查最终还是打到业务端点上。

第三，也是最重要的一点：健康检查端点本身就是业务端点。`/healthz` 这个路径就是那个路径，把它改道等于放弃了检查的意义。

还有一类工具靠「常驻代理」解决这个问题——即使服务正常运行，代理也始终留在请求路径上。你用延迟换来了随时拦截健康检查的能力。这确实可行，但它是会随时间不断累积的架构妥协。

## ProbeResponse 如何工作

KubeElasti 的 ProbeResponse 特性在 resolver 上直接加了一层匹配逻辑。

当你的服务缩到零副本时，resolver 本来就在拦截所有入站流量。ProbeResponse 让你定义规则，resolver 在决定是否触发扩容之前先对这些规则求值。

如果请求命中某条探针规则，resolver 直接应答——用你定义的状态码和 body——并且绝不通知 operator。工作负载保持在零。健康检查收到 200 OK。皆大欢喜。

配置大概是这样：

```
probeResponse:
  - method: GET
    path:
      type: PathPrefix
      value: /healthz
    response:
      status: 200
      body: '{"ok":true}'
  - method: HEAD
    path:
      type: Exact
      value: /ready
    response:
      status: 204
      body: '{}'
```

匹配规则支持：

- HTTP 方法（GET、HEAD、POST 等）
- 路径匹配：Exact、PathPrefix、RegularExpression
- Header 匹配器（全部按 AND 组合）
- Query 参数匹配器（全部按 AND 组合）

规则自上而下求值，首个匹配生效。如果没有任何规则匹配，就按正常行为处理——请求入队并触发扩容。

这个设计是刻意的。ProbeResponse 是一道闸门，不是扩容的替代品。真实流量依然会唤醒你的服务，合成的健康流量则保持合成。

下图对比 resolver 在两种模式下的位置，以及 ProbeResponse 只在其中一种模式下参与判定：

{{< figure src="/images/posts/cncf/1559-your-kubernetes-health-checks-are-accidentally-waking-your-services-heres-the-fix/01-modes.svg"
    caption="proxy 模式下 resolver 是拦截层，规则命中就直接应答、不扩容；serve 模式下 resolver 退出请求路径，因此运行期没有任何额外开销。" >}}

## 架构层面的洞察

让 ProbeResponse 区别于「把 /healthz 路由到一个常驻 Pod」这类 hack 的，是「智能」放在哪里。

在 KubeElasti 的架构里，proxy 模式下 resolver 本来就是拦截层。在这里加探针匹配在架构上没有额外成本——没有多一跳、没有新增组件、没有常驻代理开销。

当你的服务有活跃 Pod 时，resolver 完全不在请求路径上。KubeElasti 切换到 serve 模式，把流量直接路由到你的 Pod。ProbeResponse 规则只在 resolver 生效时才有意义，而那只发生在服务为零副本的时候。

这意味着：

- 服务运行时没有延迟惩罚
- 没有维护探针处理所需的基础设施开销
- 不需要为健康检查路由单独部署 Service 或工作负载

同一个负责「把真实请求入队并触发扩容」的 resolver，只是在决定如何处理请求之前多查了一次内存里的规则集。当服务处于活跃状态时，它确实是零成本的。

> 💡 **译注**：为什么这一步如此关键？因为 scale-to-zero 的经济性建立在「闲置期真的没有任何 Pod 在烧钱」之上，而健康检查恰恰是唯一无法被关掉的常态流量——它由你不拥有的基础设施（云 LB、监控系统、mesh）发出。把判定放在 resolver 内部、用内存规则表在毫秒级完成，等于把这个矛盾从「架构层」下推到「一次字符串/正则匹配」，既不引入新组件，也不改变正常请求路径。反过来，任何需要常驻代理的方案，都会让「缩到零」这件事本身失去成本优势。

## 真实世界的影响

看几个因为这个能力而改变经济账的场景：

### 内部开发服务

团队常常跑一些内部工具——CI 预览环境、内部看板、测试服务——它们需要存在，但只有零星的真实流量。有了 ProbeResponse，这些服务在两次实际使用之间可以一直保持零副本，即使平台监控每 30 秒检查一次。

### GPU 负载

GPU Pod 很贵。团队不敢把 GPU 服务缩到零的首要原因，是无法忍受健康检查触发的冷启动。ProbeResponse 让真正的 GPU 闲置成为可能——健康检查由 resolver 应答，GPU Pod 保持终止状态，直到真实的推理流量到来。

### 按许可计费的软件

按运行实例收费的企业软件，需要在不被真正需要时保持关闭。健康检查流量不属于「需要」。ProbeResponse 把这条界线落实下来。

### 东西向流量

内部微服务常常在发送真实流量之前先调用健康检查路径。Istio 这类 service mesh 可能会周期性做连通性检查。ProbeResponse 可以处理这些请求，而不触发过早扩容。

## 实践建议

在配置 ProbeResponse 之前，先盘点你的健康检查来源：

1. 检查云负载均衡器的健康检查配置——确认路径、方法与频率。
2. 审查 Kubernetes ingress 注解——NGINX、Traefik、Istio 都有可配置的健康检查行为。
3. 检查 uptime 监控——如果你在用 Prometheus Blackbox Exporter、Datadog synthetic monitor 或任何外部 uptime 工具，记录它们探测的端点。
4. 检查 service mesh 配置——Istio、Linkerd 等工具经常把健康检查作为 sidecar 行为的一部分。

为每一个健康检查来源创建对应的 ProbeResponse 规则。用 PathPrefix 覆盖较大范围（例如 `/health/` 下的所有路径），用 Exact 精确匹配特定端点。

应答 body 要保守。返回真实服务在健康状态下会返回的内容。如果你的监控栈会校验响应体，ProbeResponse 必须完全一致。

当健康检查与真实流量共享同一路径时，用 header 与 query 参数匹配器把它们区分开。有些监控工具会设置可用于识别的请求头。

## KubeElasti 的视角

scale-to-zero 一直是个两段式问题。

第一段——缩到零、把请求排队、再扩回来——是显性的问题，也是会出现在演讲、博客和功能对比里的那部分。

第二段——在周围基础设施的噪声中保持零副本——才是真正决定 scale-to-zero 能否兑现其理论价值的部分。

ProbeResponse 是 KubeElasti 对第二段的回答。

部署 KubeElasti 却没启用 ProbeResponse 的团队，往往只看到部分节省：服务缩到零，随即被健康检查拉起，在冷却期内一直活着，然后循环重演。日志里能看到扩容事件，却没有对应用户流量。

ProbeResponse 闭合了这个回路。

配合正确配置的 `cooldownPeriod`，ProbeResponse 能实现我们所说的「真正的闲置」——服务真正关闭的时间段，而不只是两次健康检查之间的间隙。

对拥有 GPU 负载、商业授权软件或高频内部服务的团队来说，这就是概念验证与生产级成本优化之间的差别。

## 结语

健康检查不是可选项。云负载均衡器需要它，service mesh 依赖它，平台监控靠它工作。

scale-to-zero 也不是可选项——如果你真的在意基础设施效率的话。

多年来，这两项要求的张力迫使团队做妥协：常驻代理、独立的健康检查服务，或者干脆在最在乎的服务上放弃 scale-to-zero。

ProbeResponse 消除了这个妥协。

你的健康检查拿到它的 200 OK。你的工作负载保持在零。你的基础设施成本反映真实用量，而不是监控开销。

这才是真正意义上的 scale-to-zero。

## 关键收获

- 健康检查是 scale-to-zero 在生产环境无法带来节省的最常见原因
- ProbeResponse 让 KubeElasti 的 resolver 直接应答配置好的探针请求，而不触发扩容
- 规则可匹配 method、path（Exact/PathPrefix/Regex）、header 与 query 参数
- ProbeResponse 只在 proxy 模式下生效——服务运行时零开销
- GPU 负载、商业授权软件与内部服务从中获益最多
- 配置前先盘点健康检查来源：云 LB、service mesh、uptime 监控与 ingress controller 都会各自独立探测

---

## 总结

- **本质是「流量分类」而非「流量拦截」**：ProbeResponse 不改变请求路径，只在 resolver 已经在路径上的那段时间里判断「这条请求是不是合成探针」。这决定了它不可能拖慢正常服务。
- **闸门语义意味着可预测性**：首个匹配生效、未命中回落到队列扩容，行为是确定的；把规则写在前面、让真实业务路径不被误匹配，是配置时的第一优先级。
- **不要用它掩盖真实故障**：直接返回固定 200 会让「服务其实挂了」和「服务被刻意闲置」看起来一样，因此应答体应与真实健康输出一致，并配合外部告警覆盖「扩容失败」这类情况。
- **衡量收益要看扩容事件而不是账单曲线**：如果日志里持续出现「无用户流量的扩容」，说明还有探针来源没被盘点干净，此时节省必然达不到理论值。
- **与 `cooldownPeriod` 是一体两面**：只有探针闭嘴且冷却期设置合理，「闲置」才是真正的零副本窗口，否则只是把唤醒周期拉长而已。