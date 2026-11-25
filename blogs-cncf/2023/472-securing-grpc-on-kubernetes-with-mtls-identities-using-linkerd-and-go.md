# 在 Kubernetes 上用 Linkerd 与 Go 给 gRPC 加 mTLS 身份

> 原文标题：Securing GRPC on Kubernetes with mTLS identities, using Linkerd and Go
> 原文链接：https://www.cncf.io/blog/2023/08/01/securing-grpc-on-kubernetes-with-mtls-identities-using-linkerd-and-go/
> 发布日期：2023-08-01

---

## 核心要点

- Linkerd 默认开启 mTLS：注入 `linkerd-proxy` sidecar 后，Pod 之间的全部流量自动加密并完成双向认证，应用代码里不需要任何证书管理。
- 身份形如 `service_a.namespace_b.serviceaccount.identity.linkerd.cluster.local`，由控制面签发，同时以 `l5d-client-id` 写进 gRPC metadata，业务代码可以直接读出来做授权。
- ZeroFlucs 在所有命名空间的所有服务上启用 deny-by-default，单个环境维持 600+ 条放行规则；连抓一个 metric 都要显式允许，且只允许自家的 Grafana/Prometheus agent。
- 把 `l5d-client-id` 当作安全依据有硬前提：必须开 Linkerd 的 High Availability 模式，并把 proxy injector 的失败行为设为 `Fail`，否则该 header 可以被伪造，整套信任不成立。
- Linkerd 2.13 与 Kubernetes Gateway API（GAMMA 小组）的推进，目标是让更多策略从应用代码里挪到基础设施层。

## 导读

ZeroFlucs 给体育博彩运营商做定价，天然站在信任链的中间环节，被人当靶子是日常预期。他们的技术栈是纯微服务：几百个服务、一支小团队，还要在 SaaS 多租户环境里保证客户数据互不混杂。这篇文章讲的是他们怎么把「加密 + 身份」下沉到 sidecar，让业务代码彻底不碰证书，以及拿到身份之后怎么在应用层做细粒度授权。如果你也在 Kubernetes 上跑 gRPC，想弄清 mTLS 的边界画在哪里、`l5d-client-id` 这个字段到底能不能信，这篇有实操细节。

---

ZeroFlucs 所处的环境相当棘手：我们的应用是体育博彩运营商定价信任链上的一环，因此背上一直贴着靶子。与此同时，我们运行一套现代技术栈——充分利用微服务——希望在把应用构建得可扩展、现代、能灵活应对未来需求时，享受到它带来的全部好处。

信任与身份对我们很重要——它们是「秘密配方」的一部分，环境越复杂越是如此。我们用一支小团队运行着数百个服务，做事不仅要有效，还必须实际可行。在我们这样的多租户环境（也就是 SaaS 产品）里，这一点尤其关键。

这篇文章会讲我们保护应用的几种方式，以及我们如何利用 [Buoyant](https://buoyant.io/) 出品的服务网格 Linkerd。它吉祥物 Linky 的那对钳子，简直浑身写着「安全」。

*Mesh with the Best, or Fry like the Rest*（要么和最会织网的一起织，要么像其余人一样被烤）——原文的宣传语。

## Linkerd 与数据面

ZeroFlucs 是 CNCF 服务网格 Linkerd 的坚定支持者。事实上，你经常能看到我们的创始人 [Steve Gray](https://medium.com/u/c977cf9aab8c?source=post_page-----e17696c4d4c--------------------------------) 参与 Linkerd 社区——常常帮其他敢上手的 Linkerd 用户起步。

> 其他服务网格产品要么把半成品特性一股脑堆进来，要么把拓扑选择做得过度复杂；Linkerd 则遵循 Unix 的模型：把一件事做好，并且以可组合的方式做好。

这是一张高性能的服务网格，靠以 sidecar 容器形式与服务并排运行的代理支撑——这些代理集合起来，构成应用的**数据面（data-plane）**。

把 Linkerd 放在底层，还会给现代应用带来许多额外价值。我们依赖的其中一项，是它非常有效的 gRPC 负载均衡与可观测埋点。在创业早期，这让我们对平台健康状况有了很好的洞察，也通过自动重试请求提升了可靠性；而它最大的价值之一、也是今天这篇文章的主题，是通过 mTLS 带来的安全。

mTLS 是一种在服务之间提供端到端加密与双向认证的安全机制。Linkerd 默认就启用 mTLS，这意味着服务之间的所有通信都被加密，并且能保证通信双方的真实身份。它还能防御各类恶意攻击，比如在途攻击（on-path attack）、身份欺骗等等。

如果你想进一步了解 Linkerd 和服务网格，我强烈推荐 William Morgan（Linkerd 的创造者之一）的文章 [The Service Mesh](https://buoyant.io/service-mesh-manifesto)。

## 无处不在的网格，身份的承载体

我们的应用在部署时把 Linkerd 当作强制组件，没有它或者它不工作，应用就起不来。这是以「High Availability」配置运行 Linkerd 时的默认行为，它保证所有 Pod 都拿到一个 `linkerd-proxy` sidecar 容器。

这个容器负责进出 Pod 的所有通信，并与控制面协作取得身份，用于签名与校验，从而把应用的明文通信换成 mTLS。

*Pod 之间的所有通信都是加密的*

{{< figure src="/images/posts/cncf/472-securing-grpc-on-kubernetes-with-mtls-identities-using-linkerd-and-go/01-mtls-path.svg"
    caption="链路：应用仍往 localhost 发普通 gRPC，iptables 把流量重定向进 sidecar；两侧 proxy 之间是一次 mTLS 加密与双向认证，再在目的 Pod 内重定向回应用进程。" >}}

> 💡 **译注**：把加密和身份放进 sidecar，而不是放进每个服务进程，是这套方案最关键的取舍。证书轮换、信任根分发、mTLS 握手这些既容易写错、又需要频繁变更的逻辑，从 N 个业务进程收敛成一份由 Linkerd 控制面统一下发的实现；代价是每跳多一次进程内转发（应用 → localhost → proxy → 网络）。正因为业务代码完全不感知证书生命周期，这种做法才能在 Go、Java、Python 混编的栈里同时落地。

这给我们带来两样有价值的东西：

- **安全**——我们知道 Pod 之间的流量不会被其他 Pod、也不会在网络层或物理层被截获。
- **认证**——用来加密这些流量的 mTLS 证书就充当**身份**，可以被用来限制通信。

额外的好处是，我们可以把这些概念从代码里去掉——为了实现端到端加密，不需要在应用层做任何证书管理。

## 除了 Bob，谁也别想过

现在我们有 mTLS 身份了，开始用它。第一个、也最直接的做法，是限制「谁能做什么」：

- 服务 A **不能**和服务 B 说话。
- 服务 B **只能**和服务 C 说话。

在 ZeroFlucs，我们利用 Linkerd 的配置，在所有命名空间的所有服务上实行**默认拒绝（deny-by-default）**：不在名单里的流量一律过不去。

在我们这样的多租户环境里，多个租户或客户共享同一套基础设施，同时要保持数据隔离。确保请求只来自被允许的来源，对于防止客户数据混杂、防止恶意行为至关重要。

今天，我们每个环境有超过 600 条规则，用来放行组件之间的通信路径。没有显式放行，你连从一个 Pod 里抓一个 metric 都做不到；即便放行了，也只允许来自我们自己的 Grafana/Prometheus agent。

*我们实际生效的安全策略示例*

## 在应用层利用 mTLS 身份

凡是和 Go、gRPC 打过交道的人都熟悉 **context** 包。它提供的类型用于在服务和进程之间传递各种数据，比如 context 的截止时间、gRPC metadata 之类的值。

Linkerd 会自动把客户端身份以 `l5d-client-id` 注入 gRPC metadata，它就在每个请求的 context 里。

下面是一个从 context 中取出这些数据的简单函数示例：

```go
func GetLinkerdIdentities(ctx context.Context) ([]string, error) {
	meta, metaFound := metadata.FromIncomingContext(ctx)
	if !metaFound || meta == nil {
		return nil, fmt.Errorf("failed to extract context metadata")
	}

	ids := meta.Get("l5d-client-id")
	return ids, nil
}
```

它会返回归到这次入向请求上的那组身份。通用形式是这样的：

*service\_a.namespace\_b.serviceaccount.identity.linkerd.cluster.local*

这意味着你看到的这个请求，来自本地集群里命名空间 B 中的服务 A。手上有了这条信息，我们就可以在应用层做策略决策：

- 这个服务是否被允许操作特定的消息队列、租户或其他资源？
- 进来的 payload 是否带有我们期待的、按来源校验的元数据？

围绕这条身份你能做的事情很多，但有一个重要前提：**只有当你打开了 High Availability 模式，并把 proxy injector 设置为在出错时「Fail」Pod 的准入，你才能信任这个身份**。否则，这个 header 是有可能被伪造的。

{{< figure src="/images/posts/cncf/472-securing-grpc-on-kubernetes-with-mtls-identities-using-linkerd-and-go/02-identity-uses.svg"
    caption="同一张证书身份有两个消费方：控制面用它决定 L4 层谁能连谁，应用层用它决定这次调用能碰哪些租户与队列——后者靠 metadata 里的 l5d-client-id 传递。" >}}

这已经成为我们的一个强大工具，让我们能拥有高度安全的基线权限——甚至在单个应用内部，一次具体 gRPC 调用中生效的权限，也可以随调用者的身份而不同。随着我们扩展多租户架构，我们会越来越频繁地用到它。

## 未来与 Gateway API

随着 Linkerd 2.13 的进步，以及 Kubernetes [GAMMA 小组](https://gateway-api.sigs.k8s.io/contributing/gamma/)推动的标准演进，我们预期 Kubernetes Gateway API 的发展最终能让我们把这些概念进一步从代码里移出去；不过在那之前，我们的处境已经相当不错了。

## 感谢阅读

我们今天对自己的配置很满意——用 Linkerd 保护运行环境的主干，它的核心特性位置恰当，也容易在我们基于 Go 与 gRPC 的应用栈里用起来。对我们来说，在技术栈里获得稳健的安全与校验，已经变得几乎不费力气。

如果有问题，我们乐意分享经验——可以在文章下评论、在 LinkedIn 上找我们，或者到 [Linkerd Slack](https://slack.linkerd.io/) 找我们。

---

## 总结

1. **mTLS 的收益不止加密，更是「有了名字」**：链路加密防的是在途攻击，而证书身份把「谁在调我」变成一段可解析的字符串，这才让后续的授权成为可能。
2. **策略要分两层写，不要混为一谈**：网络层用 deny-by-default 加 600+ 条放行规则回答「谁能连谁」，应用层读 `l5d-client-id` 回答「这个调用者能碰哪些租户和队列」。前者交给 Linkerd，后者留在业务代码里。
3. **`l5d-client-id` 是整套信任的脆弱点**：没开 HA、或 proxy injector 不是 `Fail` 策略时，这个 header 可被伪造，等于把授权建立在别人能改的字段上。上线前先确认这两项，否则前面所有工作都是纸糊的。
4. **代价是每跳一次 sidecar**：每 Pod 一个代理容器、每跳一次 localhost 转发，换来业务进程零证书代码。服务数量多、团队小、多租户隔离要求高的场景最划算；单服务或延迟极端敏感的场景要另算。
5. **演进方向是 Gateway API**：Linkerd 2.13 与 GAMMA 意味着更多授权策略会从代码挪到基础设施声明里，这是这类「把安全能力下沉」的路线必然的下一步。
