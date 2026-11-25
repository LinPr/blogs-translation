# 研讨会回顾：深入 Linkerd 2.14 的扁平网络多集群与 HTTPRoute 超时

> 原文标题：Workshop Recap: A closer look at flat-network multicluster and HTTPRoute timeouts with Linkerd 2.14
> 原文链接：https://www.cncf.io/blog/2023/10/05/workshop-recap-a-closer-look-at-flat-network-multicluster-and-httproute-timeouts-with-linkerd-2-14/
> 发布日期：2023-10-05

---

## 核心要点

- 自上次 edge 版本汇总以来，Linkerd 连发了 5 个 edge 版本：edge-23.6.3、23.7.1、23.7.2、23.7.3、23.8.1。
- 主线是 Gateway API 支持：edge-23.7.1 引入 `gateway.networking.k8s.io` APIGroup，向 Gateway API 的 Mesh profile 一致性迈进。
- edge-23.7.3 支持「消费者路由（consumer routes）」，即路由所在命名空间可以覆盖它所调用工作负载的超时；同时把 `parentRefs` 的端口号改为可选。
- 两个关键修复：edge-23.7.3 修掉 destination controller 在高频 Endpoints/Server 变动下的 panic 竞态；edge-23.8.1 把 HTTP 请求队列默认容量从 2.13 的下调值恢复回 10,000，避免代理过早丢弃连接。
- 社区贡献覆盖 CLI 到 host networking：`linkerd viz tap` 增加 JSONpath 输出，`linkerd-cni` 可在不支持 host networking 的情况下以 DaemonSet 运行。

## 导读

这是 Linkerd 团队对连续五个 edge 版本做的集中回顾，属于典型的「发版说明 + 亮点解读」。文章前半部分讲三条主线：Gateway API 的能力补齐、几个影响生产稳定性的修复、以及社区贡献；后半部分按版本逐条列出，方便对号入座。值得注意的是标题里的「扁平网络多集群」在正文中对应的是 edge-23.7.3 为 multicluster service mirror 增加的高可用模式——原文并未展开机制细节，本文也照实翻译、不做补写。真正值得停下来看的是「修复」那一节，两个 bug 都直接指向线上可用性。

---

Linkerd 的 edge 版本是我们开发流程中很重要的一部分，而且数量很多——自上次 edge 版本汇总以来已经有五个了！计划是把这类汇总做得更频繁一些，以便保持可控；但这一次，我们先讲亮点，最后再按版本逐个列清单。

## 社区贡献

没有 Linkerd 社区，我们做不到今天这些，这一批版本也绝不例外。衷心感谢 [@hiteshwani29](https://github.com/hiteshwani29)、[Abhijeet Gaurav](https://github.com/abhijeetgauravm)、[Grégoire Bellon-Gervais](https://github.com/albundy83)、[Harsh Soni](https://github.com/harsh020)、[Jean-Charles Legras](https://github.com/jclegras) 和 [Miguel Elias dos Santos](https://github.com/migueleliasweb)，他们的贡献横跨从 Linkerd CLI 到 host networking 的广泛领域！关于这些贡献的更多信息，可以在下面按版本列出的细节中找到。

## Gateway API

从功能角度看，过去几个 edge 版本我们的主要精力是改进 Gateway API 支持，让 [HTTPRoutes](https://gateway-api.sigs.k8s.io/api-types/httproute/) 与 [ServiceProfiles](https://linkerd.io/2.13/features/service-profiles/) 之间的功能趋于对等：

- 我们在 7 月 7 日的 edge-23.7.1 中为 Linkerd 增加了对 Gateway API 的 `gateway.networking.k8s.io` APIGroup 的支持。这是向符合 Gateway API [Mesh profile](https://gateway-api.sigs.k8s.io/geps/gep-1686/) 迈出的重要一步。（不过我们并不会关掉对 `policy.linkerd.io` 的支持，那还早得很。）
- 我们在 7 月 28 日的 edge-23.7.3 中增加了对「在调用方所在命名空间中定义的 HTTPRoute」的支持。Gateway API 把这叫作[*消费者路由（consumer route）*](https://gateway-api.sigs.k8s.io/concepts/glossary/#consumer-route)，因为这类路由的典型用法是覆盖你所调用工作负载的超时这类设置。想了解更多，可参阅 [Gateway API Mesh routing 文档](https://gateway-api.sigs.k8s.io/concepts/gamma/#how-the-gateway-api-works-for-service-mesh)。
- 同样在 edge-23.7.3 中，按照 [HTTPRoute 标准](https://gateway-api.sigs.k8s.io/references/spec/#gateway.networking.k8s.io/v1alpha2.HTTPRoute)，我们把 HTTPRoute `parentRefs` 的端口号改成了可选。
- 最后，我们开始增加对 [HTTPRoute 过滤器（filters）](https://gateway-api.sigs.k8s.io/references/spec/#gateway.networking.k8s.io/v1beta1.HTTPRouteFilter)的支持：`RequestHeaderModifier` 与 `RequestRedirect` 在 edge-23.7.2 中得到支持，`ResponseHeaderModifier` 在 edge-23.7.3 中得到支持（也就是说，edge-23.7.2 加的是*请求*头的修改，edge-23.7.3 加的是*响应*头的修改）。

> 💡 **译注**：为什么「消费者路由」这件事值得单独说明？在 ServiceProfile 时代，超时、重试这类策略只能写在**被调用方**的命名空间里，也就是服务所有者说了算。但实际运维中，最清楚「调用这个依赖该等多久」的往往是**调用方**：A 服务调用 B，A 比 B 更知道自己能容忍 B 多慢。消费者路由把这个决定权移到了调用方的命名空间，让调用方定义一条指向 B 的 HTTPRoute 来收紧超时，而不必去改 B 的配置。这也正是 Linkerd 逐步把 ServiceProfile 迁移到 Gateway API 的动因之一——ServiceProfile 是 Linkerd 私有 CRD，HTTPRoute 是跨实现的标准。

## 修复

这五个版本里有许多修复，其中两个尤其突出：

1. 在 edge-23.7.3 中，我们修复了一个竞态条件：在 Endpoints 或 Servers 高频变动的环境中，Linkerd 的 destination controller 可能 panic。最常见的表现是 destination controller 的 Pod 反复重启，但也可能导致流量被发送到错误的目标端点。详见 Linkerd issue [#11163](https://github.com/linkerd/linkerd2/issues/11163)。
2. 在 edge-23.8.1 中，我们把 HTTP 请求队列（入站与出站）的默认容量恢复回 10,000——此前为了 Linkerd 2.13 曾把它下调过。这个改动的影响是：当单个目标工作负载需要接受大量并发流量时，Linkerd 代理会判定自身负载过高，开始通过丢弃连接来卸压。这种情况在 Linkerd 2.13 中比在 2.12 中激进得多；edge-23.8.1 修复了它。详见 Linkerd issue [#11055](https://github.com/linkerd/linkerd2/issues/11055) 与 PR [#11198](https://github.com/linkerd/linkerd2/pull/11198)。

> 💡 **译注**：第二个问题很典型，值得记住它的形状。队列容量本身就是一种「隐式限流」：容量设小，代理在突发流量下会认为下游顶不住，于是丢连接；而丢连接对上游来说表现为错误率上升，看起来像是下游挂了，实际是 sidecar 自己把请求扔掉了。这类故障的排查难点在于它不在应用日志里，只能从代理指标（比如连接被丢弃的计数）里看出来。所以「把默认值调回 10,000」听起来只是改了个常量，实际是把限流行为还原到了 2.12 的水平。

## 安装最新的 edge 版本

```
curl --proto '=https' --tlsv1.2 -sSfL https://run.linkerd.io/install-edge | sh
```

## 如何反馈

我们非常乐意听到这些版本在你那里的表现！完整变更日志见 <https://github.com/linkerd/linkerd2/releases/tag/edge-23.6.3>、<https://github.com/linkerd/linkerd2/releases/tag/edge-23.7.1>、<https://github.com/linkerd/linkerd2/releases/tag/edge-23.7.2>、<https://github.com/linkerd/linkerd2/releases/tag/edge-23.7.3> 与 <https://github.com/linkerd/linkerd2/releases/tag/edge-23.8.1>。欢迎在 [Slack](https://slack.linkerd.io/) 或新的 [Buoyant Linkerd 论坛](https://linkerd.buoyant.io/) 上给我们反馈。期待你的消息——happy meshing！！

## 版本细节

{{< figure src="/images/posts/cncf/554-workshop-recap-a-closer-look-at-flat-network-multicluster-and-httproute-timeouts-with-linkerd-2-14/01-edge-timeline.svg"
    caption="五个 edge 版本按时间排列，标注各自的主导项：Gateway API 能力在 23.7.x 逐步叠加，两个关键修复分别落在 23.7.3 与 23.8.1。" >}}

- edge-23.6.3，6 月 30 日，主要是几项社区贡献：
  - [@hiteshwani29](https://github.com/hiteshwani29) 给 `linkerd viz tap` 增加了 JSONpath 输出。
  - [Jean-Charles Legras](https://github.com/jclegras) 修复了在使用 `config.linkerd.io/admin-port` 注解时可能出现的代理启动失败。
- edge-23.7.1，7 月 7 日，开启了我们 Gateway API 的主题，同时做了几项修复：
  - 我们为 Linkerd 增加了对 Gateway API 的 `gateway.networking.k8s.io` APIGroup 的支持（向符合 Gateway API [Mesh profile](https://gateway-api.sigs.k8s.io/geps/gep-1686/) 迈出的重要一步）。
  - 我们修复了 ingress 模式代理在没有 HTTPRoutes 的目标上无法总是正确使用 ServiceProfiles 的问题。
  - 我们给代理的日志与指标增加了可区分的版本信息。
- edge-23.7.2，7 月 13 日，延续 Gateway API 主题，并合入了一项社区修复：
  - 我们增加了对 HTTPRoute 的 `RequestHeaderModifier` 与 `RequestRedirect` [过滤器]的支持。
  - [Miguel Elias dos Santos](https://github.com/migueleliasweb) 修复了 `linkerd-cni` chart 的一个问题：当 injector 出故障时，它可能阻塞 CNI Pod 的启动。
- edge-23.7.3，7 月 28 日，是我们最大的一个 edge 版本：包含大量 Gateway API 工作与若干修复。
  - 按照 [HTTPRoute 标准](https://gateway-api.sigs.k8s.io/references/spec/#gateway.networking.k8s.io/v1alpha2.HTTPRoute)，我们把 HTTPRoute `parentRefs` 的端口号改成可选。
  - 我们增加了对 Gateway API [*消费者路由*](https://gateway-api.sigs.k8s.io/concepts/glossary/#consumer-route)的支持。
  - 我们增加了对 HTTPRoute 的 `ResponseHeaderModifier` [过滤器](https://gateway-api.sigs.k8s.io/references/spec/#gateway.networking.k8s.io/v1beta1.HTTPRouteFilter)的支持。
  - [Grégoire Bellon-Gervais](https://github.com/albundy83) 修复了由错误数据源引起的 Grafana 报错。
  - [Harsh Soni](https://github.com/harsh020) 修复了 linkerd 扩展的 CLI 命令，使其优先使用 `--register` 标志而不是 `LINKERD_DOCKER_REGISTRY` 环境变量，以保持一致。
  - 我们修复了一个可能导致 destination controller panic 的竞态条件。
  - 我们为 multicluster service mirror 增加了高可用模式，并进一步改进了控制面日志。
  - 我们增加了对「关闭 network validator 的安全上下文」的支持，适用于那些自行定义安全上下文的环境。
- 最后同样重要的是：edge-23.8.1，8 月 3 日，带来两个非常重要的 bug 修复：
  - [Abhijeet Gaurav](https://github.com/abhijeetgauravm) 让 `linkerd-cni` DaemonSet 可以在不需要 host networking 支持的情况下使用。
  - 我们把 HTTP 请求队列的默认容量恢复回 10,000。

*Linkerd 通常每周发布一个新的 edge 版本；关注这里以保持更新。欢迎对本文系列提出反馈！在 [Linkerd Slack](https://slack.linkerd.io/) 上 ping `@flynn` 即可。*

---

## 总结

- **这五个版本的共同主线是从 ServiceProfile 迁移到 Gateway API**，而 `policy.linkerd.io` 会长期并存，不是一刀切替换。规划升级时按「两者共存」来设计，而不是等某个版本彻底切换。
- **功能对齐的落点是超时与重试的归属权**。消费者路由让调用方定义超时，这改变了策略该写在谁家命名空间里的习惯，团队需要相应调整配置的所有权划分。
- **队列默认容量是个容易被忽略的隐性风险点**。2.13 下调容量后表现为连接被丢弃、错误率上升，升级到 2.13 的集群应把这一项列入回归检查清单。
- **destination controller 的 panic 竞态与集群的变动频率正相关**：Endpoints/Server 频繁变动的环境（大量滚动发布、频繁扩缩容）更容易触发，这类环境应优先升到 edge-23.7.3 及以上。
- **edge 版本按周发布，稳定性需要自己评估**。生产环境仍应跟随稳定版发布节奏，edge 的用途是提前验证这些能力与修复。

一句话概括：这批 edge 版本的两条腿——Gateway API 能力补齐与两个可用性修复——一个决定未来怎么配策略，一个决定现在会不会掉流量。
