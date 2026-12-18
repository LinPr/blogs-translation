# Gateway API v1.0：正式发布（GA）

> 原文标题：Gateway API v1.0: GA Release
> 原文链接：https://kubernetes.io/blog/2023/10/31/gateway-api-ga/
> 发布日期：2023-10-31
> 原文作者：Shane Utt (Kong), Nick Young (Isovalent), Rob Scott (Google)

---

## 核心要点

- [Gateway API](https://gateway-api.sigs.k8s.io/) 发布 v1.0，`Gateway`、`GatewayClass`、`HTTPRoute` 三个核心 API 晋级到 `v1`，即正式可用（GA），并对向后兼容做出承诺。
- 从 v1.0 起校验 webhook 变为可选，只建议在 Kubernetes 1.24 上安装；1.25+ 改用 CRD 内置的 CEL 校验规则，不再需要额外组件。
- 项目起源于 4 年前 KubeCon San Diego 上「下一代 Ingress API」的提议，目前已有 170 多人贡献、20 多位社区成员承担正式角色。
- 只要集群跑在最近 5 个 Kubernetes 小版本（1.24+）中的任意一个上，就能直接用最新版 Gateway API，无需先升级 Kubernetes。
- 本版新增的大部分特性留在 Experimental 通道：HTTPRoute 超时、Gateway 到后端的 TLS 配置、WebSocket 支持、Gateway 基础设施标签等。
- 下一阶段目标是让服务网格支持（GAMMA）、`GRPCRoute`/`TCPRoute`/`TLSRoute`/`UDPRoute` 等实验特性走向稳定，并把 `ReferenceGrant` 提升为可跨 SIG 复用的内置 API。

## 导读

Gateway API 从 2019 年 KubeCon 上的一个提议走到 GA，用了四年。v1.0 到底把什么标成了稳定、稳定性承诺的边界在哪里、为什么「GA 不等于功能完整」，是读懂这次发布的三条线索。对准备从 Ingress 迁移的人来说，最值得关注的是 CEL 校验取代 webhook 带来的部署简化——它直接改变了安装 Gateway API 的前置条件。文末还列出了下一批要毕业的实验特性，以及参与社区的入口。

---

代表 Kubernetes SIG Network，我们很高兴地宣布 [Gateway API](https://gateway-api.sigs.k8s.io/) v1.0 正式发布！这次发布是这个项目的一个重大里程碑。若干关键 API 晋级为 GA（generally available，正式可用），同时另有一批重要的新特性被加入 Experimental 通道。

## 新增内容

### 晋级到 v1

本次发布包含 [Gateway](https://gateway-api.sigs.k8s.io/api-types/gateway/)、[GatewayClass](https://gateway-api.sigs.k8s.io/api-types/gatewayclass/) 和 [HTTPRoute](https://gateway-api.sigs.k8s.io/api-types/httproute/) 晋级到 `v1`，也就是说它们现在正式可用（GA）。这个 API 版本号代表对 API 表面的高度信心，并提供向后兼容的保证。需要注意的是：虽然 Standard 通道中包含的这些 API 版本现在被视为稳定，但这并不意味着它们已经完整。随着这些 API 满足毕业标准，它们仍会通过 Experimental 通道持续获得新特性。关于这套机制如何运作，请参考 [Gateway API 版本策略](https://gateway-api.sigs.k8s.io/concepts/versioning/)。

> 💡 **译注**：为什么「GA 但不完整」不算打脸？Kubernetes 生态里的 `v1` 承诺的是**接口不会以破坏性方式变化**，而不是功能冻结。Ingress 的历史教训是：一旦 `v1` 定了形，后来想加 header 匹配、流量切分这类能力就只能塞进 provider 私有 annotation，从此失去可移植性。Gateway API 因此把新能力先放进 Experimental 通道验证，验证成熟后再通过版本策略的提升机制进入 Standard——用「通道」换「演进空间」，这是它敢承诺兼容性的前提。

### Logo

Gateway API 现在有 logo 了！这个 logo 是经过协作流程设计出来的，意在表达「这是一套同时处理南北向与东西向流量路由的 Kubernetes API」：

*（原文此处附 logo 图片）*

### CEL 校验

过去，Gateway API 在安装时会捆绑一个校验 webhook。从 v1.0 起，webhook 安装变为可选，并且只建议在 Kubernetes 1.24 上安装。Gateway API 现在把 [CEL](https://kubernetes.io/docs/reference/using-api/cel/) 校验规则作为 [CRD](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) 的一部分打包进来。这种新的校验形式在 Kubernetes 1.25+ 上受支持，因此在大多数安装场景中不再需要校验 webhook。

> 💡 **译注**：这里的「为什么」在于可用性与升级顺序。校验 webhook 的语义是「API Server 在写入 CRD 对象前必须回调你的服务」，于是 webhook 自身成了控制平面的强依赖：它挂掉时，创建 `Gateway`/`HTTPRoute` 会被阻塞甚至失败；它也存在证书轮换、启动顺序、与 API Server 版本错配等运维负担。CEL 规则编译在 CRD 内部、由 API Server 本地求值，没有外部调用，也就没有这层故障域。这也是为什么 webhook 在 1.25+ 上可以彻底不装——注意 1.24 仍需 webhook 兜底，因为它对 CEL 校验规则的支持不完整。

### Standard 通道

这次发布的主要精力放在确保既有 beta API 定义良好、足够稳定，能够晋级到 GA。这带来了一系列 spec 澄清，以及对 status 的一些改进，以提升与 Gateway API 交互时的整体用户体验。

### Experimental 通道

本次发布包含的大部分变更都限于 experimental 通道，其中包括 HTTPRoute 超时、从 Gateway 到后端的 TLS 配置、WebSocket 支持、Gateway 基础设施标签等等。请留意后续的博客文章，我们会逐一详细介绍这些新特性。

### 其他

本次发布包含的完整变更列表，请参考 [v1.0.0 发布说明](https://github.com/kubernetes-sigs/gateway-api/releases/tag/v1.0.0)。

## 我们如何走到这里

Gateway API 的想法最初是 4 年前在 KubeCon San Diego 上 [提出](https://youtu.be/Ne9UJL6irXY?si=wgtC9w8PMB5ZHil2)的，定位是下一代 Ingress API。从那时起，一个了不起的社区围绕它形成，共同开发出很可能是 Kubernetes 历史上协作程度最高的一个 API。到目前为止已有 170 多人为此 API 做出贡献，而这个数字还在增长。

特别感谢那 20 多位[同意在项目中承担正式角色的社区成员](https://github.com/kubernetes-sigs/gateway-api/blob/main/OWNERS_ALIASES)，他们贡献时间做评审、分担项目维护的负荷！

我们尤其想感谢在项目早期开发中起到关键作用的荣誉维护者（emeritus maintainers）：

- [Bowei Du](https://github.com/bowei)
- [Daneyon Hansen](https://github.com/danehans)
- [Harry Bagdi](https://github.com/hbagdi)

## 上手试用

与其他 Kubernetes API 不同，你不需要把 Kubernetes 升级到最新版本才能用上最新版本的 Gateway API。只要你运行的是最近 5 个 Kubernetes 小版本之一（1.24+），就能把最新版本的 Gateway API 跑起来。

要试用这个 API，请跟随我们的[入门指南](https://gateway-api.sigs.k8s.io/guides/)。

## 接下来

这次发布只是 Gateway API 一段更长旅程的起点，未来版本中还有大量新特性和新想法正在推进。

我们接下来的关键目标之一，是推动其他实验性特性走向稳定并完成毕业。这些包括[服务网格支持](https://gateway-api.sigs.k8s.io/concepts/gamma/)、更多路由类型（[GRPCRoute](https://gateway-api.sigs.k8s.io/references/spec/#gateway.networking.k8s.io/v1alpha2.GRPCRoute)、[TCPRoute](https://gateway-api.sigs.k8s.io/references/spec/#gateway.networking.k8s.io/v1alpha2.TCPRoute)、[TLSRoute](https://gateway-api.sigs.k8s.io/references/spec/#gateway.networking.k8s.io/v1alpha2.TLSRoute)、[UDPRoute](https://gateway-api.sigs.k8s.io/references/spec/#gateway.networking.k8s.io/v1alpha2.UDPRoute)），以及各种实验性特性。

我们也一直在推动把 [ReferenceGrant](https://gateway-api.sigs.k8s.io/api-types/referencegrant/) 变成一个可以用于 Gateway API 之外场景的内置 Kubernetes API。在 Gateway API 内部，我们用这个资源安全地启用跨 namespace 引用，而这个概念现在正被其他 SIG 采纳。这个 API 的新版本将由 SIG Auth 拥有，在迁移为内置 Kubernetes API 的过程中，很可能至少会包含一些修改。

### KubeCon + CloudNativeCon 上的 Gateway API

在 [KubeCon 北美站（芝加哥）](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/)以及相邻的 [Contributor Summit](https://www.kubernetes.dev/events/2023/kcsna/)上，有多场与 Gateway API 相关的演讲，会更详细地讨论这些话题。如果你今年参加这两个活动中的任何一个，不妨把它们加进日程。

**Contributor Summit：**

- [Lessons Learned Building a GA API with CRDs](https://sched.co/1Sp9u)（用 CRD 构建 GA API 的经验教训）
- [Conformance Profiles: Building a generic conformance test reporting framework](https://sched.co/1Sp9l)（Conformance Profiles：构建通用的合规性测试报告框架）
- [Gateway API: Beyond GA](https://sched.co/1SpA9)（Gateway API：GA 之后）

**KubeCon 主会场：**

- [Gateway API: The Most Collaborative API in Kubernetes History Is GA](https://sched.co/1R2qM)（Gateway API：Kubernetes 历史上协作程度最高的 API 正式 GA）

**KubeCon Office Hours：**

如果你想讨论或头脑风暴任何相关话题，Gateway API 维护者会在 KubeCon 上举办 office hours。要获取这些场次的最新信息，请加入 [Kubernetes Slack](https://slack.kubernetes.io/) 的 `#sig-network-gateway-api` 频道。

## 参与进来

Gateway API 正在推进的东西，我们才只触到表面。这里有大量机会可以参与，共同定义 Kubernetes 面向 Ingress 与 Mesh 的路由 API 的未来。

如果你对此感兴趣，请[加入我们的社区](https://gateway-api.sigs.k8s.io/contributing/)，与我们一起构建 Gateway API 的未来！

---

## 总结

- **GA 的范围要看清**：只有 `Gateway`、`GatewayClass`、`HTTPRoute` 三个类型进了 `v1`。`GRPCRoute`、`TCPRoute`、`TLSRoute`、`UDPRoute` 以及服务网格相关能力仍在实验阶段，生产选型时不能把它们当成稳定特性来承诺。
- **部署成本确实下降了，但要分版本**：Kubernetes 1.25+ 可以不装校验 webhook，1.24 上仍建议安装。少一个 webhook 意味着少一份证书轮换与回调失败的运维负担。
- **不跟 Kubernetes 版本绑定是它的结构性优势**：Gateway API 是独立安装的 CRD，只要 Kubernetes 在支持的 5 个小版本窗口内即可，这让网络能力的升级节奏和集群升级解耦。
- **`ReferenceGrant` 的走向值得关注**：它从 Gateway API 的私有资源变成计划由 SIG Auth 拥有的内置 API，说明「跨 namespace 引用需显式授权」这个模型正在成为 Kubernetes 的通用约定。
- **迁移窗口就在当下**：v1.0 的兼容性承诺意味着现在写下的 `v1` 资源不会因后续版本被破坏，这是从 Ingress 迁出的最安全时点。
