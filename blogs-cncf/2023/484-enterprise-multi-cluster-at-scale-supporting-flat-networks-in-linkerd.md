# 企业级大规模多集群：Linkerd 如何支持扁平网络

> 原文标题：Enterprise multi-cluster at scale: supporting flat networks in Linkerd
> 原文链接：https://www.cncf.io/blog/2023/08/15/enterprise-multi-cluster-at-scale-supporting-flat-networks-in-linkerd/
> 发布日期：2023-08-15

---

## 核心要点

- Linkerd 2.14（2023 年 9 月发布）新增「扁平网络」多集群模式：跨集群 Pod 直连，不再经过 multi-cluster gateway 中转。
- 直连带来三项收益：少一跳降低跨集群延迟、mTLS 保留源工作负载身份（而非被网关身份覆盖）、经网关（常为云负载均衡器）的流量下降从而省钱。
- 这套模式仍保留两个设计前提：每个集群跑独立控制面（故障域隔离）、所有 Pod 间流量只由 Rust 微代理 sidecar 控制（单一操作面）。
- 网关退出链路后，跨集群连接保留源端工作负载身份，微隔离（micro-segmentation）授权策略因此可以直接基于这些身份编写。
- Linkerd 自 2.8（2020 年）起支持多集群，原设计用 service mirror 做服务发现、用 gateway 承载他集群流量，与底层网络拓扑完全解耦。
- 实现思路参考 Multi-Cluster Services API 提案（KEP-1645），但严格符合该 KEP 并非当前目标。

## 导读

Linkerd 在企业市场的采用率持续上升，Adidas、Microsoft、Plaid、DB Schenker 等公司都在生产环境大规模部署它。这些企业用户的集群往往并不分散在不同云上，而是共处一张共享的扁平网络里——Pod 可以跨集群直接路由。既然如此，网关就成了纯粹的多余一跳。这篇文章解释了 2.14 为什么要为扁平网络增加一种新的多集群模式、它省掉了什么、又刻意保留了什么，以及为什么「去掉网关」并不等于「放弃身份与授权」。读完你能判断自己的集群拓扑该选哪种模式，以及两种模式在安全语义上的实际差异。

---

Linkerd 在企业市场的采用率一直在稳步上升，[Adidas](https://buoyant.io/case-studies/adidas)、[Microsoft](https://buoyant.io/case-studies/xbox)、[Plaid](https://www.cncf.io/blog/2023/07/17/plaid-pain-free-deployments-at-global-scale/)、[DB Schenker](https://buoyant.io/case-studies/schenker) 等公司都在大规模部署 Linkerd，为关键业务的生产基础设施带来安全性、合规性与可靠性。基于这批企业用户的反馈，即将发布的 Linkerd 2.14 将引入一组新特性，专门处理企业部署中常见的多集群 Kubernetes 配置形态。

下个版本最重要的新特性之一，是更好地支持在集群之间共享扁平网络的环境里做多集群通信。这篇文章就来讲讲这意味着什么，以及它为什么重要。

## 今天 Linkerd 是怎么处理多集群的？

如果你在用多个 Kubernetes 集群、并希望它们互相通信，Linkerd 能让你把流量送过集群边界，而且是：

1. **完全安全的**。也就是说，跨集群流量是加密、认证、授权的，用的是 mutual TLS、工作负载身份（而非网络身份）以及 Linkerd 细粒度的[零信任授权策略](https://linkerd.io/2/features/server-policy/)。
2. **对应用透明的**。也就是说，应用与集群拓扑彻底解耦，运维可以因此用上一些强力的网络能力，比如[把流量动态切到其他集群](https://linkerd.io/2/tasks/automatic-failover/)。
3. **可观测、可靠的**。Linkerd 强大的 L7 内省与可靠性机制——黄金指标、重试、超时、分布式追踪、熔断等等——对跨集群流量一样可用，跟集群内流量没有区别。

Linkerd 从 2020 年发布 2.8 起就支持多集群 Kubernetes 部署。那个版本引入了[一套简洁优雅的设计](https://linkerd.io/2.13/features/multicluster/)：增加一个 service mirror 组件负责服务发现，再增加一个 multi-cluster gateway 组件负责承载来自其他集群的流量。

这种网关设计让 Linkerd 的多集群支持完全独立于底层网络拓扑。无论你的集群是放在同一个数据中心；分散在不同的云厂商；还是本地与云上混合部署，Linkerd 的工作方式都一样。

这套设计一直很好用！不过，随着 Kubernetes 在企业环境中被越来越多地采用，我们见到越来越多的场景是把集群部署在一张共享的*扁平网络*里。这种情况下，我们可以去掉网关，从而做一些相当可观的优化。

## 面向扁平网络的多集群

在共享扁平网络的情况下，不同 Kubernetes 集群里的 Pod 可以直接把流量路由到对方。换句话说，集群 1 里的 Pod 只靠底层网络就能和集群 2 里的 Pod 建立 TCP 连接。

既然 Pod 之间已经可路由，为什么还要用 Linkerd？理由和你在集群内用它的理由完全一致：提供超越一条裸 TCP 连接的安全、可靠与可观测保障。

在 Linkerd 2.14 中，我们会引入一种新的多集群通信模式，专为共享扁平网络设计：跨集群 Pod 直连，不经过网关中介。

在这种方式下，正如你可能想到的，Linkerd 会把源集群某个 Pod 的通信直接路由到另一个集群里的目标 Pod，不途经网关。这带来几个好处：

- **延迟更低**：去掉了客户端与服务器之间额外的那一跳。
- **更安全**：跨集群的 mTLS 调用保留工作负载身份，而不是被网关身份覆盖掉。
- **云账单更低**：经由 multi-cluster gateway（它通常实现为云负载均衡器）的流量变少。

这种方式仍然保留 Linkerd 多集群设计的两个关键点：

1. **故障域隔离**。每个 Kubernetes 集群运行自己的 Linkerd 控制面，独立于其他集群；单个集群出故障不会拖垮其他集群上的服务网格。
2. **标准化、统一的架构**。与那些把 L7 逻辑拆散在不同层级、不同作用域的复杂代理上的方案不同，Linkerd 基于 Rust 的「micro-proxy」sidecar 是控制 Pod 之间、集群之间流量的唯一机制，从而只给你一个可监控、可管理的操作面，并且失败域与安全域都有清晰隔离。

最后，这种方式还提升了 Linkerd 在整个环境中提供统一认证层、并强制执行细粒度授权策略（即「微隔离」）的能力。因为网关不再是中介，跨集群连接会保留源端的工作负载身份，授权策略可以直接利用这些身份来编写。

下图对比两种路径在中间那一跳上的差异：

{{< figure src="/images/posts/cncf/484-enterprise-multi-cluster-at-scale-supporting-flat-networks-in-linkerd/01-gateway-vs-flat.svg"
    caption="同一套 Linkerd 多集群语义，网关模式把跨集群流量收束到网关再转发，扁平网络模式让源 Pod 直连目标 Pod，身份与延迟的差别都来自这一跳。" >}}

（给 Kubernetes 专家的备注：这个实现受 [Multi-Cluster Services API 提案（KEP-1645）](https://github.com/kubernetes/enhancements/tree/master/keps/sig-multicluster/1645-multi-cluster-services-api)启发，并与之大致对齐。严格符合该 KEP 目前不是我们的目标，但我们很期待看到这个提案如何演进。）

> 💡 **译注**：为什么「网关身份覆盖」是个真问题？在网关模式下，目标集群看到的 TLS 对端是*网关*的证书，源工作负载的身份只能靠附加头部传递（Linkerd 的做法是随请求带上身份信息，再由目标侧代理校验）。这层信任链由网关兜底，所以策略表达的是「允许某集群的网关代表某工作负载发起调用」。一旦网关消失，目标侧只能靠对端证书判断来者是谁——这既是更直接、更细的授权粒度（能直接写「允许 ns/foo 的 Pod 访问」），也意味着身份信任不再有任何中间环节可以兜底，trust anchor 的配置正确性因此变得更要紧。

## 那么这个厉害的新特性什么时候能用上？

Linkerd 2.14 将于下个月发布。加上 Pod 直连之后，我们确信 Linkerd 会继续是把多个 Kubernetes 集群连起来的最简方案，如今也包括那些能用上扁平网络的部署。

## Linkerd 属于所有人

Linkerd 是[云原生计算基金会](https://cncf.io/)的[毕业项目](https://linkerd.io/2021/07/28/announcing-cncf-graduation/)。Linkerd [致力于开放治理](https://linkerd.io/2019/10/03/linkerds-commitment-to-open-governance/)。如果你有功能需求、问题或意见，欢迎加入我们这个快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/)，我们在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 和[邮件列表](https://linkerd.io/2/get-involved/)上都有活跃的社区。来一起玩吧！

---

## 总结

- **改的是路径，不是语义**：扁平网络模式省掉的是「客户端 → 本集群网关 → 目标集群网关 → 服务端」里的两次中转；mTLS、黄金指标、重试、超时、熔断这些 L7 能力对跨集群流量的效果不变，只是身份从网关身份变回工作负载身份。
- **收益可量化**：少一跳直接体现在跨集群调用的 p50/p99 延迟上；网关常实现为云负载均衡器，绕过它省下的是按流量计费的实打实开销。
- **适用边界是网络本身**：只有 Pod 跨集群可直接路由时才成立。集群散在不同云厂商、或本地与云混合、网络层面互不可达的场景，仍然该用网关模式——两种模式是按拓扑选，不是新旧替代。
- **两个不该妥协的点**：控制面按集群独立部署（故障域隔离），以及只由 Rust micro-proxy sidecar 控制 Pod 间流量（单一操作面）。去掉网关不等于把这两条也一起去掉。
- **安全上要重新核对 trust anchor**：身份不再被网关覆盖之后，微隔离策略可以直接按工作负载身份来写，但这也意味着跨集群的信任根配置一旦不一致，故障会直接暴露在业务调用上，而不再有网关这一层缓冲。
- 一句话：2.14 让 Linkerd 在多集群上从「拓扑无关但总要过一跳」变成「拓扑相关、但能在扁平网络里贴着地面飞」。
