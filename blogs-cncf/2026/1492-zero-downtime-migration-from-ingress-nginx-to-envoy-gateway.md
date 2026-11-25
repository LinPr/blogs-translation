# 从 ingress NGINX 零停机迁移到 Envoy Gateway

> 原文标题：Zero-Downtime migration from ingress NGINX to Envoy Gateway
> 原文链接：https://www.cncf.io/blog/2026/05/25/zero-downtime-migration-from-ingress-nginx-to-envoy-gateway/
> 发布日期：2026-05-25
> 原文作者：Andrew Katsikas（Pelotech）

---

## 核心要点

- Ingress NGINX 已明确停止安全补丁与功能开发（Kubernetes 项目 2025-11-11 公告），Ingress API 也已冻结，Gateway API 是合乎逻辑的下一步。
- 选型阶段用 5 个 controller 做对比：Envoy Gateway 因 CNCF 项目身份、mTLS + request buffering 能力，以及「CNCF 自己也在用」这三个理由胜出。
- 第一次切换「流量搬过去了」但仍有停机窗口，根因是 DNS 记录的 TTL——旧 Ingress 提前删除后，仍指向旧地址的解析结果全部打空。
- 最终方案是 Route53 加权 DNS：用 ExternalDNS 的 `aws-weight` 注解让 Ingress（100）与 HTTPRoute（0）共用一个主机名同时在线，切换只改权重，验证结果为**零失败请求**，回滚同样只改权重。
- 生产环境额外暴露多 namespace 的 hostname 双写问题，只有 Gateway API 1.5 的 ListenerSet 能解；Envoy Gateway 已实现，文章写作时处于 RC 阶段。

## 导读

大多数 Ingress NGINX 迁移指南写到「流量切过去了」就收尾，但那只是 demo 标准。这篇文章是一个 AWS 客户迁移的完整复盘：怎么用 Kind + ing-switch 做选型、为什么最后选 Envoy Gateway、内部用 Goldilocks 先过的第一遍、以及第一次切换为什么「成功但仍丢请求」。真正有价值的段落是加权 DNS 那一节——它把切换从「删旧建新」变成「改两个数字」，顺带让回滚也变成同一动作。

---

在生产环境跑 Ingress NGINX 的团队，随着 Kubernetes 网络模型向 Gateway API 演进，越来越多地在评估迁移路径。

对很多组织而言，难点不只是挑一个 Gateway API 实现，而是设计一套在切换瞬间把运维风险压到最低的迁移策略。

多数工程团队知道自己必须迁移，但没有余量做一次像样的评估，也不确定哪个 Gateway API controller 才是值得押的长期选择；同时他们清楚，一次草率的切换会在 DNS TTL 与现实不一致的那一刻把生产流量丢掉。

本文是我们最近为一个 AWS 客户做的 Ingress NGINX 迁移案例。文中会讲我们如何选定 Envoy Gateway、如何先在自己的基础设施上验证、为什么第一次成功切换仍不够好，以及最终让我们拿到干净零停机结果的加权 DNS 方案。文末还附了一段 FAQ，收录这次迁移中被反复问到的问题。

如果你正在自己做这次迁移，这里的目标是帮你省掉我们已经踩过的那部分探索工作。

## 为什么要从 ingress NGINX 迁移到 Gateway API

Ingress NGINX controller 是 Kubernetes 生态里部署最广的 controller 之一，现在仍有大量生产集群在跑它。

它[不再有安全补丁](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)、不再有新功能，Ingress API 也已冻结，Gateway API 是合乎逻辑的下一步。它是一门表达力更强的规范，用专门的资源替代注解来表达同一批关注点。

在最近一个 AWS 客户项目中，我们在定下 Envoy Gateway 之前评估了多个 Gateway API 实现和迁移方式。

由于我们自家的 GitOps Kubernetes 平台 Foundation 也用了 Ingress NGINX，这次迁移对我们和对客户同样相关。

我们调研时读到的几乎每一份迁移指南都止步于「流量已经搬过去了」。如果只是做演示，这个结果没问题。在生产环境里，把流量搬过去而不丢掉正在处理的请求是另一个问题，而这正是本文剩下部分要讲的。

## 把客户从 ingress NGINX 迁移到 Envoy Gateway

### 选对 Gateway API controller

第一步是在低风险环境里动手。我们用 Kind（Kubernetes IN Docker），它让你能在 Docker 容器里起一个本地 Kubernetes 集群。它是做原型和实验又不碰真实基础设施的好办法，整个评估期我们都在用它。

我们先用一个叫 ing-switch 的项目摸底。它是一个迁移工具，会扫描集群里所有主流 controller 的 Ingress 资源，给注解标注影响等级，并生成迁移清单，既有 CLI 也有可视化界面。它给了我们一个有用的起点：搞清楚手上到底有什么、迁移实际会牵动哪些东西。

我们想验证的一点是：单个 controller 能否同时满足 Ingress 和 Gateway API。想法是让双模 controller 充当桥梁，在过渡期把两者并排运行，而不是硬切换。

我们一开始把网撒得很宽，包括 CNCF 生态之外的项目。随着评估推进，CNCF 归属成了一个有实际意义的筛选条件。Cloud Native Computing Foundation 托管着 Kubernetes 生态里最关键的一批项目，包括 [ArgoCD](https://www.pelotech.com/post/argocd-vs-flux)、cert-manager、ExternalDNS，以及许多构成 Foundation 骨架的项目。

在为客户端做长期基础设施决策时，我们会聚焦在那些已经赢得社区共识、并达到 CNCF 生产就绪标准的项目上。

除了 CNCF 身份，我们还在意几件具体的事：

- 与我们已在使用的注解保持对等
- 支持真实生产需求，比如 mTLS 和 request buffering
- controller 是否尊重 Gateway API「专用资源」的模型，而不是退化成注解大杂烩

下面是我们按这些标准对几个 Gateway API controller 做的[对比](https://github.com/howardjohn/gateway-api-bench)：

| **Controller** | **CNCF 状态** | **我们评估时的笔记** |
| --- | --- | --- |
| **Envoy Gateway** | CNCF 项目 | CNCF 在自己的基础设施上跑它。满足我们的 mTLS 与 request buffering 要求。入选。 |
| **Traefik** | 非 CNCF | 与我们的长期方向契合度不够。 |
| **NGINX Gateway Fabric** | 非 CNCF | 落在我们最终采用的 CNCF 筛选条件之外。 |
| **Istio** | CNCF 项目 | 功能集非常全面。 |
| **Higress** | CNCF 项目 | 未出现在官方 Kubernetes Gateway API conformance 结果中。 |

*关于 Envoy Gateway 贡献者数据的说明：更大的 Envoy 项目贡献面很广；Envoy Gateway 自身目前有 4 位贡献者，其中单一组织占比 51% 或以上。*

[Envoy Gateway](https://gateway.envoyproxy.io/) 胜出。它是 CNCF 项目，规范扎实，而且 CNCF 在自己的基础设施上运行它。满足 CNCF 毕业标准能让我们对工具决策有信心；而知道制定这些标准的人内部也做了同样的选择，是更强的信号。

### 先在自己的基础设施上测试 Envoy Gateway

选定 Envoy Gateway 之后，下一个问题是去哪里测。

在把它带给客户之前，我们想先在自己的基础设施上验证。我们搭了一个接到 AWS Network Load Balancer 的 Envoy Gateway 组件，并复用了 Foundation 里另外两个我们已经有信心的组件：ExternalDNS 负责自动管理 DNS 记录，cert-manager 负责 TLS。集成点都是熟悉的，这让我们能把注意力放在迁移本身。

作为试验场，我们选了内部的 Goldilocks 实例。[Goldilocks](https://www.fairwinds.com/blog/introducing-goldilocks-a-tool-for-recommending-resource-requests) 是一个为 Kubernetes 工作负载生成资源 requests/limits 建议的工具。它的 Helm chart 同时支持 Ingress 和 Gateway API，意味着我们可以在不做任何应用层改动的情况下同时运行两者。它本身也比较好部署，适合在没有额外变量的情况下把迁移的机械动作跑通。

为了监控切换，我们写了一个简单的 shell 脚本轮询端点，并用 tee 把输出同时送到终端和日志文件。这样整段过程就有一份清晰、可复查的 HTTP 状态码记录。

### 一次成功的 Gateway API 迁移，但还不够好

第一次切换足够顺利。我们把 Envoy Gateway 的 HTTPRoute 与既有 Ingress 并排立起来，盯着轮询脚本，然后做了切换。有一个手工步骤值得记下来：因为我们用 ArgoCD 管理集群且没有开启 prune 选项，旧的 Ingress 资源不会被自动清理，得通过 Argo 手工删除。这不是大问题，只是真实迁移计划里要考虑到的一步。

迁移生效了。但当我们回看日志文件，切换期间存在一个停机窗口。元凶是 DNS。当你替换一条 A 记录时，你就受制于旧记录上设置的 TTL。在 TTL 过期之前，客户端仍在解析到旧地址。如果旧 Ingress 已经没了，这些请求就无处可去。我们完成了迁移，但没有干净地完成。

这达不到我们的要求。多数迁移指南到这一步就结束了，我们没有，因为把流量搬过去是一回事，一个请求都不丢地搬过去是另一回事。我们回到画板前。

### 用加权 DNS 实现零停机

第一次尝试的问题出在顺序上。我们在 DNS 跟上之前就删掉了旧 Ingress。过渡窗口内，流量需要一个稳定的目的地。

我们落到通过 ExternalDNS 和 AWS Route 53 做[加权 DNS 记录](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy-weighted.html)。不做硬切换，而是让 Ingress 和 HTTPRoute 同时运行，注册同一个主机名但给不同权重。把 Ingress 权重设高、HTTPRoute 权重设为零，HTTPRoute 就是活着但不接收流量，实际上处于惰性状态。等我们确认一切正常，只需交换权重，就能在没有创建或删除任何 DNS 记录的情况下把流量搬过去。

下图是切换前后 Route 53 里权重与目标的变化：

{{< figure src="/images/posts/cncf/1492-zero-downtime-migration-from-ingress-nginx-to-envoy-gateway/01-weighted-dns-cutover.svg"
    caption="加权 DNS 切换：两个后端始终注册在同一个主机名下，切换只改 aws-weight 的数值。因为记录本身不删不建，传播与回滚都走同一条路径，也避开了 TTL 造成的黑洞窗口。" >}}

> 💡 **译注**：为什么「改权重」比「改记录」安全？DNS 是最终一致系统，客户端与本地 resolver 会缓存记录直到 TTL 到期，你无法命令全世界的缓存立刻失效。加权记录把「目标地址」和「流量比例」拆成两层：地址一直在、只是权重变化，所以切换过程中任何时刻都有可用的解析结果，不存在「新旧地址都不对」的中间态。这也是回滚可以秒级完成的原因——它只是在同一组记录上把两个数字换回来。

ExternalDNS 会监听 Ingress 和 HTTPRoute 资源上的注解，自动管理 Route 53 的加权记录。Ingress 上的注解长这样：

```
external-dns.alpha.kubernetes.io/aws-weight: "100"
```

HTTPRoute 则从：

```
external-dns.alpha.kubernetes.io/aws-weight: "0"
```

两个资源指向同一个主机名，都注册在 Route 53 中，全部流量走 Ingress。等准备切换时，交换权重：

```
# Ingress
external-dns.alpha.kubernetes.io/aws-weight: "0" 
#HTTPRoute
external-dns.alpha.kubernetes.io/aws-weight: "100"
```

轮询脚本在整个切换过程中持续运行，结论是：没有一个失败请求。我们还确认了请求此刻正经过新的 AWS 负载均衡器，并按预期路由到 HTTPRoute。

**值得注意：** 这个做法还让回滚变得极简。如果切换后发现问题，把权重换回去就行。没有 DNS 记录要重建，没有资源要重新部署，回滚的传播方式与切换完全一致。加权 DNS 这个模式也与 controller 无关。我们是用在 Envoy Gateway 上，但任何能被 ExternalDNS 管理的 Gateway API 实现都适用。

### 生产环境真正暴露出来的问题

Goldilocks 测试给了我们机械动作上的信心。生产随后提出了内部测试没有浮现的需求。

其中一部分我们已经在 Kind 里处理过。客户需要带证书转发的 mTLS，以及 request buffer 限制。我们在评估阶段就把这两件事干净地解决了，这让进入客户项目时更有底气。因为在 Kind 里已经跑通过，我们不会在迁移中途才发现它们。

我们没有完全预料到的是多 namespace 模型。客户在每个集群里跑多个 namespace 来代表不同环境，这是常见且合理的模式。难点在于：在 Gateway API 1.5 之前，hostname 必须同时定义在 Gateway 层和 HTTPRoute 层。

Gateway 是集群级资源，通常由平台或基础设施团队持有。HTTPRoute 是应用级资源，由开发者持有。

![Gateway API 的角色划分：基础设施提供方定义 GatewayClass，集群运维定义 Gateway，应用开发者定义 HTTPRoute / TLSRoute，最后落到 Service。](https://www.cncf.io/wp-content/uploads/2026/05/image-13.jpg)

*来源：* [*Gateway API*](https://gateway-api.sigs.k8s.io/)

当 hostname 配置住在 Gateway 层时，你就把一个应用关注点拽到了基础设施里。这恰好破坏了 Gateway API 本应带来的关注点分离。

单个 namespace 的规模下还能忍。跨多个代表不同环境的 namespace 时，这就成了真问题。Gateway API 1.5 是稳定版本，正面解决了这个问题。问题在于 controller 还没跟上规范。

## Gateway API 接下来往哪走

Gateway API 1.5 引入了 ListenerSet，一种为实现这种关注点分离而设计的新资源类型。ListenerSet 允许应用团队定义自己的 listener，而不必碰 Gateway 资源本身。基础设施关注点留在基础设施层，应用关注点留在应用层。

Envoy Gateway 已实现 ListenerSet，目前处于 release candidate，稳定版预计在几天内发布。我们已经在这个 RC 上通过 feature flag 做测试，等它落地就快速跟进。我们对 Envoy Gateway 团队有信心，期待稳定版发布后把这件事用起来——它会实质性地改善我们跨 namespace 分离基础设施与应用关注点的方式。

## 复盘：把 Ingress NGINX 迁移做对

迁出 Ingress NGINX 的压力是真实的，团队多留在 EOL controller 上一个月，就离 Kubernetes 的方向更远一个月。紧迫性成立，但它不能成为走捷径或实现一个次优方案的借口。

我们想做的是在扎实的长期基础上、不走捷径地零停机迁移一个客户。加权 DNS 给了我们想要的干净切换，Envoy Gateway 给了我们愿意背书的 controller。更难的教训是：一次「把流量搬过去」的迁移，和一次「零请求丢失」的迁移，差别就在大多数指南跳过的那几步。

如果你的技术栈里还有 Ingress NGINX，现在就该开始规划。你今天做的基础设施决策，决定了你明天接入新东西时能有多干净。

如果你们团队正在做这次迁移，或者在判断现在是不是开始的时机——我们已经完成了评估、测试和验证这些苦活，很乐意把细节讲清楚。[今天就联系我们](https://www.pelotech.com/speak-to-an-expert)。

---

## 总结

1. **迁移本身不难，难的是切割瞬间。** Ingress → HTTPRoute 的模板化改写基本是机械工作，真正决定成败的是切换窗口内 DNS 与后端资源谁先谁后。
2. **加权 DNS 是这个案例的核心技巧。** 两个后端长期并存、共用一个主机名、靠 `external-dns.alpha.kubernetes.io/aws-weight` 调分流比例。切换与回滚是同一个动作，且与 Gateway API 实现无关。
3. **不要用「删旧建新」做切换。** A 记录 TTL 内客户端仍会解析到旧地址，旧 Ingress 一删就是黑洞窗口——第一次切换的丢包正是这么来的。
4. **选型标准要包含生态与治理。** 作者把 CNCF 归属当作筛选器，理由是长期基础设施决策需要社区共识与成熟度背书，而不只是功能列表。
5. **1.5 之前的多 namespace 是已知痛点。** hostname 在 Gateway 与 HTTPRoute 重复定义，会破坏关注点分离；ListenerSet 才是解，但需要 controller 跟上规范。

一句话概括：把切换降级成一次参数变更，零停机才有可能复现。
