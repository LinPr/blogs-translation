# Linkerd 2.13 发布：熔断、动态请求路由、FIPS、健康监控等

> 原文标题：Announcing Linkerd 2.13 with circuit breaking, dynamic request routing, FIPS, health monitoring, and more
> 原文链接：https://www.cncf.io/blog/2023/04/27/announcing-linkerd-2-13-with-circuit-breaking-dynamic-request-routing-fips-health-monitoring-and-more/
> 发布日期：2023-04-27
> 原文作者：William Morgan

---

## 核心要点

- Linkerd 2.13 是 CNCF 唯一毕业级 service mesh 的一个重要里程碑，核心新特性是基于 Gateway API 的**动态请求路由**和针对过载服务的**熔断**。
- 动态请求路由可以按 HTTP header、gRPC method、query 参数等几乎任意请求属性做细粒度路由，支撑粘性会话、A/B 测试、动态 staging 环境、按用户的金丝雀发布等场景。
- 熔断能力允许把「脆弱」服务标记为可熔断，mesh 内的客户端在这些服务开始报错时自动降低流量，直到它们恢复。
- Buoyant Cloud 为所有 Linkerd 集群提供**免费**的自动健康监控、漏洞告警和 proxy 升级协助——这是 service mesh 项目第一次做这样的事。
- 提供符合 FIPS 140-2 / 140-3 的版本，并上架 Azure Marketplace；同时推出全新安装器，简化（含 Helm 用户的）升级流程。

## 导读

这是一篇发布公告，信息密度集中在「2.13 带来了什么」。最值得关心的是两件事：一是动态请求路由，它把 Linkerd 从「只能按权重切流量」推进到「可以按请求内容路由」，而且复用 Kubernetes 的 Gateway API 而不是引入一套私有 CRD；二是熔断，它让 mesh 能在服务端过载时主动收手，而不是继续把请求打过去。其余内容（FIPS、Azure Marketplace、免费健康监控、Linkerd Day）属于生态与商业侧的消息，但「免费健康监控」对自建集群的团队有实际价值。

---

今天我们非常高兴地宣布 Linkerd 2.13 发布，这对 CNCF 唯一一个毕业级的 service mesh 项目来说是一个重要的里程碑。这个版本引入了基于 Gateway API 的**动态请求路由**、面向过载服务的**熔断**，以及若干重要的特性和修复。

对于需要在政府环境中运行 Linkerd 的用户，我们还发布了兼容 FIPS 的 Linkerd 2.13 版本。[联系我们了解详情](https://buoyant.io/contact)。

最后，这个版本我们做了一件相当大胆的事：为任何接入 [Buoyant Cloud](https://buoyant.io/cloud)（我们的 Linkerd 自动化平台）的 Linkerd 集群，提供**免费的自动化健康监控、漏洞告警和 proxy 升级协助**。这意味着世界上任何用户都能确保自己的 Linkerd 部署是健康、安全且保持更新的。毕竟，Linkerd 本质上是一个为系统增加安全性与可靠性的工具——但如果 Linkerd 自己都不健康、不更新，它就**无法**完成这个使命。

这是第一次有 service mesh 项目做这样的事，我们非常兴奋。

你可以通过 [Linkerd 快速入门指南](https://buoyant.io/linkerd/getting-started) 开始使用 Linkerd 2.13。

## 动态请求路由

Linkerd 2.13 通过新的动态请求路由特性，对单个 HTTP 与 gRPC 请求的路由提供了细粒度控制。在 2.13 中，Linkerd 用户可以基于 HTTP header、gRPC method、query 参数或请求的几乎任何其他方面来路由请求。这可以为你的平台带来一系列令人期待的能力，例如粘性会话、A/B 测试、动态 staging 环境（甚至可以深入到调用栈内部）、基于用户的金丝雀发布等等。

这个新特性构建在 Kubernetes 新的 **Gateway API** 之上。在 2.12 版本中，Linkerd 成为第一个完全拥抱 Gateway API 作为核心配置机制的 service mesh，2.13 延续了这一路线。利用 Gateway API 对用户来说是巨大的胜利，因为它减少了引入集群的新配置机制的数量——这正是其他 service mesh 复杂度的主要来源——同时仍然提供了丰富且表达能力强的特性集。

> 💡 **译注**：为什么「复用 Gateway API」值得单独强调？service mesh 通常会自带一套 CRD（VirtualService、DestinationRule 之类），用户等于要在 Kubernetes 之上再学一门配置语言，而且和 Ingress/Gateway 的流量规则语义容易冲突。Linkerd 把路由规则直接建在 Gateway API 的资源上，意味着同一套 HTTPRoute 既可以被入口网关使用，也可以被 mesh 内部使用，减少了「两套流量规则打架」的问题。

## 熔断

Linkerd 2.13 还引入了自动切断发往故障 endpoint 流量的能力，给这些 endpoint 一个恢复的机会。有了 Linkerd 2.13，Kubernetes 用户可以把「脆弱」服务标记为可熔断，mesh 内的客户端会在这些服务开始返回错误时自动降低流量，直到它们优雅恢复。

## 自动化健康监控与漏洞报告

随着 Linkerd 2.13 发布，Buoyant 现在通过其 [Buoyant Cloud](https://buoyant.io/cloud) Linkerd 自动化平台，为每个 Linkerd 集群提供免费、全自动的健康监控、漏洞报告和升级协助。世界上任何 Kubernetes 用户现在都能用上这些能力，只需[把自己的 Linkerd 部署接入 Buoyant Cloud](https://buoyant.cloud/settings?cli=1)，就能确保 service mesh 部署的可靠性与安全性。

## FIPS 支持、Azure Marketplace，以及更多

2.13 版本也提供兼容 FIPS 的形式，供需要符合 FIPS-140-2 与 FIPS-140-3 标准的用户使用——[联系我们了解详情](https://buoyant.io/contact)。我们也很高兴地宣布，启用 Buoyant Cloud 的 Linkerd 现已[上架 Azure Marketplace](https://azuremarketplace.microsoft.com/en-us/marketplace/apps/buoyantinc1658330371653.buoyant?tab=PlansAndPrice)，Azure 客户可以无缝地把 Linkerd 加入现有环境。

## KubeCon EU 的 Linkerd Day

下个月是[首届 Linkerd Day，议程阵容非常精彩](https://colocatedeventseu2023.sched.com/overview/type/Linkerd+Day)。Linkerd Day 邀请了欧洲地区众多出色的 Linkerd 采用者分享，包括 Adidas、Pento、挪威劳动与福利局、一家总部位于德国的全球物流公司等。Linkerd Day 目前已经**售罄**——期待在阿姆斯特丹见到大家！

## 今天就试试 Linkerd 2.13！

我们推出了全新的 Linkerd 安装器，目的是简化现有用户的升级流程，即使你在用 Helm 也没问题。要升级到 Linkerd 2.13 或全新安装，[从这里开始](https://buoyant.io/linkerd/getting-started)：

```
  # Install or upgrade Linkerd!
curl -sSL https://linkerd.buoyant.io/install | sh
```

## 接下来是什么？

去年对 Linkerd 来说是辉煌的一年——[2022 年运行 Linkerd 的稳定 Kubernetes 集群数量翻了一番](https://linkerd.io/2022/12/28/service-mesh-2022-recap-ebpf-gateway-api/)。对一个成熟项目来说相当了不起！我们还交付了[多集群故障转移](https://linkerd.io/2022/03/09/announcing-automated-multi-cluster-failover-for-kubernetes/)和[基于 Gateway API 的完整 L7 授权策略](https://buoyant.io/blog/announcing-linkerd-2-12)这样的重要特性。

凭借 Linkerd 2.13，我们的 2023 年已经有了一个极好的开局，而我们还藏着一些令人惊叹的特性和想法，迫不及待想在年内晚些时候揭晓。敬请期待！

---

## 总结

- **动态请求路由是 2.13 的主角**：路由粒度从「服务权重」细化到单个请求的 header、gRPC method、query 参数，能支撑粘性会话、A/B 测试、按用户金丝雀等场景。
- **熔断解决的是级联失败**：标记为脆弱的服务出错时，客户端自动降流给对方恢复窗口，而不是继续加压。
- **Gateway API 是战略选择**：不引入私有路由 CRD，减少集群里「第二套流量规则」，这是 Linkerd 与其他 mesh 的主要差异点之一。
- **免费健康监控是该项目首次**：所有 Linkerd 集群都可以通过 Buoyant Cloud 获得自动健康检查、漏洞告警与升级协助，商业侧同时提供 FIPS 版本与 Azure Marketplace 分发。
- **升级路径**：新安装器兼容既有部署（含 Helm），一条 `curl ... | sh` 即可完成安装或升级。
