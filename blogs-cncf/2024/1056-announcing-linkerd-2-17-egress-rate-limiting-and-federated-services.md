# Linkerd 2.17 发布：Egress 可见性、限流与联邦服务

> 原文标题：Announcing Linkerd 2.17: Egress, rate limiting, and federated services
> 原文链接：https://www.cncf.io/blog/2024/12/05/announcing-linkerd-2-17-egress-rate-limiting-and-federated-services/
> 发布日期：2024-12-05
> 原文作者：William Morgan

---

## 核心要点

- Linkerd **2.17** 一次带来三个大特性：**egress 流量的 L7 可见性与控制**、**服务端限流**、以及把多集群副本合并成单一逻辑服务的**联邦服务（federated services）**。
- egress 能力不需要改应用代码，只需一个 `EgressNetwork` 资源即可开启全集群出站指标；策略可按 **DNS 域名**而不是 IP 段 + 端口来 allowlist / blocklist，配置粒度最多到完整 HTTP 路径或 gRPC 方法。
- 限流是**服务端**行为，与客户端侧的 circuit breaking 互补：`HTTPLocalRateLimitPolicy` 可对某个 `Server` 设总速率（示例为 100 req/s），并支持按客户端公平分配配额。
- 联邦服务让客户端只调用“Bar”，Linkerd 自动在所有集群的所有端点间做**延迟感知（latency EWMA）**负载均衡；整个集群宕机、服务返回 5xx、链路变慢三种情况都透明处理。
- 联邦服务对应“**计划性大规模多集群**”的新趋势——现代平台动辄上百甚至上千个集群，而 2.8 时代的多集群只面向临时的点对点连通。
- 该版本同时让 Linkerd 支持用 **OpenTelemetry** 做分布式追踪；对应 edge release 为 **edge-24.11.8**。

## 导读

这是 Linkerd 在 2024 年 10 月公布可持续性方案之后的首个大版本，也是少数一次引入多个重量级特性的版本。三条主线各解决一个真实缺口：出站流量在 Kubernetes 里长期是可见性黑洞；限流是服务端自保而 circuit breaking 保护的是客户端；联邦服务则把多集群从“连得上”推进到“像一个集群那样用”。贯穿三者的仍是 Linkerd 的核心设计原则——能不给配置就不给配置，必须给的时候也做到最小、一致、有章法。读完你能判断这三项能力分别什么时候值得开、配置长什么样、以及它与既有特性的边界在哪。

---

今天我们很高兴地宣布 Linkerd 2.17 发布。这个新版本为项目引入了几个重要的新特性：egress 流量的可见性与控制；限流；以及*联邦服务（federated services）*——一个强大的多集群原语，把运行在多个集群中的服务合并成单一逻辑服务。本次发布同时更新了 Linkerd，使其支持用 OpenTelemetry 做分布式追踪。

Linkerd 2.17 是自我们[十月份宣布 Linkerd 可持续性](https://linkerd.io/2024/10/23/making-linkerd-sustainable/)以来的首个大版本。并非巧合的是，它也是 Linkerd 多年来少数一次引入多个重要特性的版本之一。尽管如此，我们仍努力忠于 Linkerd 的核心设计原则——*简单*。举例来说，这些新特性在设计上尽可能不需要配置；在无法避免配置时，则让配置最小化、一致且有原则。毕竟，Linkerd 的简单性——我们拒绝接受“服务网格很复杂，而且必须复杂”这种现状——正是它受欢迎的关键，而在这一次以及之后的每一次发布中守住这份声誉，是我们的责任。

继续往下读吧！

## Egress 的可见性与控制

Linkerd 2.17 为从已接入网格的 Pod 离开 Kubernetes 集群的 egress 流量引入了可见性与控制。Kubernetes 本身没有提供任何理解 egress 流量的机制，限制手段也只有最基本的一种，且仅限于 IP 段和端口。在 2.17 中，Linkerd 为所有 egress 流量提供了完整的 L7（即应用层）可见性与控制：你可以查看离开集群的所有流量的来源、目的地和流量水平，包括主机名，并且在做了配置之后还能看到完整的 HTTP 路径或 gRPC 方法。你还可以部署*egress 安全策略*，以同样的粒度允许或禁止这些流量，从而按 DNS 域名而不是按 IP 段加端口来做 allowlist 或 blocklist。

Linkerd 的 egress 功能不要求应用做任何改动，上手也只需要极少的配置。更进阶的用法中，egress 配置构建在 Gateway API 资源之上，让你能用与 Linkerd 其他几乎所有方面相同的、可扩展且 Kubernetes 原生的配置原语来配置 egress 可见性与策略——这些原语同样用于动态流量路由、零信任授权策略等等。

例如，在整个集群上启用基础 egress 指标，只需加上这段配置：

```
apiVersion: policy.linkerd.io/v1alpha1
kind: EgressNetwork
metadata:
  namespace: linkerd-egress
  name: all-egress-traffic
spec:
  trafficPolicy: Allow
```

详见 [egress 文档](https://linkerd.io/2.17/features/egress/)。

下图示意出站流量在何处被观测、策略在何处生效：

{{< figure src="/images/posts/cncf/1056-announcing-linkerd-2-17-egress-rate-limiting-and-federated-services/01-egress.svg"
    caption="已被网格接管的 Pod 发出的连接经过 linkerd-proxy，sidecar 在此记录 L7 指标并按 EgressNetwork / egress 策略决定放行或拒绝。" >}}

## 限流

限流是一种可靠性机制，用来保护服务不被压垮。与 [Linkerd 的 circuit breaking 特性](https://linkerd.io/2/reference/circuit-breaking/)相反——后者是客户端侧行为，设计目的是保护客户端不受故障服务拖累——限流是服务端行为：由接收流量的服务实施，目的是保护自己不受行为不端的客户端影响。

与 egress 一样，Linkerd 的限流特性在设计上要求最少配置，同时仍保持灵活、可配置以适应各种场景。例如，为一个名为 “web-http” 的 Server 启用每秒 100 个请求的基础限流，只需这段配置：

```
apiVersion: policy.linkerd.io/v1alpha1
kind: HTTPLocalRateLimitPolicy
metadata:
  namespace: emojivoto
  name: web-rlpolicy
spec:
  targetRef:
    group: policy.linkerd.io
    kind: Server
    name: web-http
  total:
    requestsPerSecond: 100
```

Linkerd 的限流特性还提供*按客户端*的限流策略，允许你确保速率限制在多个客户端之间“公平”分配。配合重试、超时、circuit breaking、延迟感知负载均衡和动态流量路由，限流进一步扩充了 Linkerd 本就丰富的集群内分布式系统可靠性武器库。

详见[限流文档](https://linkerd.io/2.17/features/rate-limiting/)。

> 💡 **译注**：这里区分了两种“保护”的受力方向。circuit breaking 装在被调用方的上游（客户端），判断“对方是不是坏了，坏了我就不再打过去”；限流装在被调用方自己身上，判断“我扛不住这么多，先拒掉一部分”。也正因如此，限流的配置必须挂在 `Server` 这样的服务端对象上，而 per-client 策略的意义在于：当超额发生时，止损应该由“打得最凶的那个客户端”承担，而不是让所有客户端一起被均摊掉——否则一个坏客户端就能把整个服务的可用额度吃光。

## 联邦服务

在 Linkerd 2.17 中，我们交付了一个令人兴奋的新多集群特性：*联邦服务*。联邦服务是同一服务在多个集群中的副本的逻辑并集。已接入网格的客户端访问联邦服务时，会自动在全部集群的所有端点之间做负载均衡，充分利用 Linkerd 一流的延迟感知负载均衡能力。

有了联邦服务，不仅应用代码与集群部署决策解耦了——服务 *Foo* 访问服务 *Bar* 时只需要调用 “Bar”，不需要指明它在哪个（些）集群上——故障处理也变成透明且自动的。Linkerd 会透明处理各种各样的情形，包括：

- 整个集群宕机
- 集群健在，但该集群上的服务宕机，或以某种方式故障（包括 L7 层故障，例如返回 5xx 响应码）
- 某个集群很慢，或服务很慢

在所有上述情形中，Linkerd 都会在所有集群的所有服务端点之间自动做负载均衡，使用其默认的延迟感知（latency EWMA）均衡策略，把单个请求发往最佳端点。

{{< figure src="/images/posts/cncf/1056-announcing-linkerd-2-17-egress-rate-limiting-and-federated-services/02-federated.svg"
    caption="联邦服务把各集群中同名服务的副本合并为一个逻辑端点集，客户端的一次调用由 Linkerd 按端点延迟挑选落地集群。" >}}

联邦服务是为了捕捉我们在多集群 Kubernetes 采用上观察到的一个新趋势而设计的：*计划性的大规模多集群* Kubernetes。Linkerd 最早的多集群功能发布于 Linkerd 2.8 那个美好年代，面向的是当时常见的、临时的点对点连通需求。然而现代 Kubernetes 平台在多集群使用上往往有意为之得多，规模有时会扩展到数百甚至数千个集群。联邦服务与[扁平网络 / Pod 到 Pod 多集群](https://linkerd.io/2/tasks/pod-to-pod-multicluster/)（Linkerd 2.14 引入）等特性一起，构成了面向这一类新型 Kubernetes 采用的工具箱。

详见[联邦服务文档](https://linkerd.io/2.17/features/multicluster/#federated-services)。

## KubeCon 伦敦的 Linkerd Day

我们很高兴地报告，[CNCF 将在明年四月的 KubeCon 伦敦期间举办 Linkerd Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/linkerd-day/)！许多 Linkerd 维护者会到场，我们也期待一份精彩的 Linkerd 议题阵容以及大量的 Linkerd 用户。来伦敦见我们吧！

## 如何获取 Linkerd 2.17

[edge-24.11.8](https://github.com/linkerd/linkerd2/releases/tag/edge-24.11.8) 是 Linkerd 2.17 对应的 edge 发行版。更多信息见 [Linkerd releases 页面](https://linkerd.io/releases/)。

Linkerd 的创造者 [Buoyant](https://buoyant.io/) 另外发布了 [Buoyant Enterprise for Linkerd 2.17.0](https://buoyant.io/blog/announcing-linkerd-2-17/)，并发布了一份带额外指导与内容的 [Linkerd 2.17 changelog](https://docs.buoyant.io/release-notes/buoyant-enterprise-linkerd/enterprise-2.17.0/)。

## Linkerd 属于每一个人

Linkerd 是 [Cloud Native Computing Foundation](https://cncf.io/) 的毕业项目。Linkerd [致力于开放治理](https://linkerd.io/2019/10/03/linkerds-commitment-to-open-governance/)。如果你有特性需求、问题或意见，我们很欢迎你加入这个快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/)，我们在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 和[邮件列表](https://linkerd.io/community/get-involved/)上都有活跃的社区。来一起玩吧！

---

## 总结

- **egress 是这次最值得先开的特性。** Kubernetes 对出站流量几乎不设防、也几乎不可观测，Linkerd 把它补成 L7 级：先加一个 `EgressNetwork` 拿到指标，再按 DNS 域名收紧策略。注意 `trafficPolicy: Allow` 是默认放行并开启观测，真正收紧要落到具体的 egress 安全策略上。
- **限流与 circuit breaking 不是二选一，而是两侧各守一端。** 前者在服务端自保、防止被坏客户端压垮，后者在客户端止损、防止被坏服务拖住；per-client 限流的价值在于把超额成本定位到具体客户端。
- **联邦服务改变的是部署决策与调用方之间的耦合。** 调用方只说“Bar”，集群数量的增减、某集群整体故障、某集群变慢，都由 Linkerd 在端点层面吸收，不需要改 DNS、不需要改客户端配置。
- **它面向的是“计划性大规模多集群”，不是所有多集群场景。** 如果你的集群只有两三个、连通关系固定，2.8 时代的多集群甚至扁平网络/Pod 到 Pod 方案可能更直接；只有当集群数量上去、希望把“集群”从应用视野里彻底抹掉时，联邦服务的收益才明显。
- **升级时注意两处与既有环境相关的点：** 分布式追踪新增 OpenTelemetry 支持，链路配置需要相应调整；新策略资源仍处于 `policy.linkerd.io/v1alpha1`，API 后续可能变动。
- 一句话：2.17 把 Linkerd 的“简单”从入站扩展到了出站与多集群，三件事的共同前提都是——应用代码一行不改。
