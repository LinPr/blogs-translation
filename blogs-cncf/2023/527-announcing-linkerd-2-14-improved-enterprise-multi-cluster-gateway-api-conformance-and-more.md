# Linkerd 2.14 发布：企业级多集群能力增强、全面符合 Gateway API，还有更多

> 原文标题：Announcing Linkerd 2.14: Improved enterprise multi-cluster, Gateway API conformance, and more!
> 原文链接：https://www.cncf.io/blog/2023/09/18/announcing-linkerd-2-14-improved-enterprise-multi-cluster-gateway-api-conformance-and-more/
> 发布日期：2023-09-18
> 原文作者：William Morgan

---

## 核心要点

- Linkerd 2.14 距 2.13 仅四个月，由 25 位以上贡献者参与，重点是企业级多集群支持与 Gateway API 一致性。
- 面向「共享扁平网络」新增无网关（gateway-less）跨集群模式：跨集群调用不再经 multi-cluster gateway 中转，延迟更低、身份透传、云上流量成本更低。
- 新模式下每个集群仍各自运行独立的控制面，单集群故障不会拖垮其他集群的 mesh，还可配合跨集群故障转移。
- Linkerd 现在完全符合 Gateway API 的 mesh profile，重试、超时、渐进式交付都可以直接用 `gateway.networking.k8s.io` 类型配置，不再必须写 ServiceProfile。
- 此外还有一批运维改进：multicluster gateways 命令支持 `-o json`、service-mirror 支持 leader election、HA 模式、新增 `outbound_http_balancer_endpoints` 指标等。

## 导读

这是一份版本发布公告，但里面藏着两个方向性决定：一是多集群通信从「必须过网关」变成「扁平网络下直连」，二是配置面从 Linkerd 自有的 ServiceProfile 收敛到 Gateway API 这一上游标准。前者影响性能和成本，后者影响长期的可移植性。文章给出一串具体改动（CLI 参数、指标、Helm chart 值），也重申了一条设计底线——集群之间依然相互独立，控制面不共享。正在评估或已经运行 Linkerd 的团队，可以据此判断是否要升级、以及哪些旧配置可以开始迁移。

---

过去 18 个月里，Linkerd 在企业环境中的采用率一路飙升，[Adidas](https://buoyant.io/case-studies/adidas)、[Microsoft](https://buoyant.io/case-studies/xbox)、[Plaid](https://www.cncf.io/blog/2023/07/17/plaid-pain-free-deployments-at-global-scale/)、[DB Schenker](https://buoyant.io/case-studies/schenker) 等公司都把 Linkerd 部署到他们的关键生产基础设施上，以带来安全性、合规性与可靠性。今天，我们高兴地宣布 Linkerd 2.14 发布：它改进了对共享扁平网络上多集群部署的支持，实现了对 Gateway API 的完全符合，还有更多内容。

2.14 距离我们那次数额庞大的 [Linkerd 2.13 发布（引入熔断与动态请求路由）](https://buoyant.io/blog/announcing-linkerd-2-13-circuit-breaking-dynamic-request-routing-fips) 仅四个月，延续了 Linkerd 的一贯方向：把企业级的强大与灵活，与任何服务网格中最好的运维模型简洁性、最低的总体拥有成本（TCO）结合起来。

本次发布包含 25 位以上贡献者的辛勤工作。特别感谢 [Amir Karimi](https://github.com/AMK9978)、[Amit Kumar](https://github.com/amit-62)、[Andre Marcelo-Tanner](https://github.com/kzap)、[Andrew](https://github.com/andrew-gropyus)、[Arnaud Beun](https://github.com/bunnybilou)、[Clement](https://github.com/proxfly)、[Dima](https://github.com/krabradosty)、[Grégoire Bellon-Gervais](https://github.com/albundy83)、[Harsh Soni](https://github.com/harsh020)、[Jean-Charles Legras](https://github.com/jclegras)、[Loong Dai](https://github.com/daixiang0)、[Mark Robinson](https://github.com/MarkSRobinson)、[Miguel Elias dos Santos](https://github.com/migueleliasweb)、[Pranoy Kumar Kundu](https://github.com/pranoyk)、[Ryan Hristovski](https://github.com/ryanhristovski)、[Takumi Sue](https://github.com/mikutas)、[Zakhar Bessarab](https://github.com/zekker6)、[hiteshwani29](https://github.com/hiteshwani29)、[pheianox](https://github.com/pheianox) 和 [pssalman](https://github.com/pssalman) 的付出！

## 共享扁平网络的多集群支持

Linkerd 2.14 针对部署在共享扁平网络上的集群，引入了改进的多集群支持。这种网络架构在企业环境中越来越常见，它允许不同集群中的 Pod 相互建立 TCP 连接。Linkerd 利用这一能力，为跨集群通信新增了一种「无网关」（gateway-less）模式。在该模式下，Linkerd 直接跨集群建立连接，不再经过 multi-cluster gateway 中转。这通过降低跨集群调用的延迟改善了性能；通过在跨集群的 mTLS 调用中保留工作负载身份提升了安全性；并通过减少经由 multi-cluster gateway 路由的流量降低了云上开销。

当然，Linkerd 确保这些跨集群连接享有与集群内连接完全相同的保证：对应用完全透明，具备同样的安全性、可靠性与可观测性能力，包括加密、认证，以及支持零信任的授权策略。这一模式也是纯增量的：在扁平网络不可用的异构网络环境中，Linkerd 既有的基于网关的方案照常工作。

下图对比跨集群通信的两条路径：

{{< figure src="/images/posts/cncf/527-announcing-linkerd-2-14-improved-enterprise-multi-cluster-gateway-api-conformance-and-more/01-multicluster-paths.svg"
    caption="网关中转模式下跨集群流量要先经过 multi-cluster gateway；2.14 的扁平网络模式让 Pod 直连，工作负载身份在 mTLS 中端到端保留。" >}}

重要的是，这项新的多集群支持保留了 Linkerd 设计中的一个关键特性：以集群相互独立的方式来隔离安全域与故障域。每个集群运行自己的 Linkerd 控制面，单个集群的故障不会让其他集群上的服务网格瘫痪。（而且 Linkerd 提供了一组强大的技术手段，包括[跨集群故障转移](https://linkerd.io/2.14/tasks/automatic-failover/)，可用来把流量自动路由到其余集群。）

关于 Linkerd 对扁平网络多集群支持的更多细节，参见[企业级大规模多集群：在 Linkerd 中支持扁平网络](https://linkerd.io/2023/07/20/enterprise-multi-cluster-at-scale-supporting-flat-networks-in-linkerd/)。

## Gateway API 一致性

从 Linkerd 2.12 版本开始，Linkerd 就一直走在采用 Kubernetes 新 [Gateway API](https://gateway-api.sigs.k8s.io/) 的前列，把它作为 Linkerd 的核心配置机制，[零信任授权策略](https://linkerd.io/2.13/features/server-policy/)与[动态请求路由](https://linkerd.io/2.13/features/request-routing/)等功能都基于它。采用 Gateway API 对用户有一系列好处：为「一类 HTTP 请求」这类复杂资源提供标准化的配置机制，为 ingress 与服务网格提供统一的 API；而对 Linkerd 的极简主义哲学来说最重要的一点是，它缩小了额外的配置面——因为这些 Gateway 配置资源本来就存在于集群里。

在 Linkerd 2.14 中，我们很高兴地报告：Linkerd 现在完全符合 Gateway API 的 mesh profile。这意味着 Linkerd 现在使用核心的 `gateway.networking.k8s.io` 类型，重试、超时、渐进式交付等功能都可以直接通过这些类型配置，不再需要使用更早的 ServiceProfile 资源。

Linkerd 团队一直在共同主导 GAMMA 计划，致力于让 Gateway API 适配服务网格的使用场景，我们期待看到这一标准随时间不断演进。

> 💡 **译注**：为什么「符合 Gateway API」比「多一个功能」更重要？因为 ServiceProfile 是 Linkerd 私有的 CRD，一旦你围绕它写了路由与重试规则，这些配置就只能活在 Linkerd 里，换成别的 mesh 或 ingress 就要重写一遍。收敛到 Gateway API 之后，路由、超时、重试这些表达能力变成了**跨实现的公共契约**，配置的迁移成本从「重写」降到「换 controller」。另一个不易察觉的收益是配置面收敛：集群里本来就装着 Gateway 资源，Linkerd 复用它们，就不必再引入一套平行概念。

## 还有一大堆改进！

Linkerd 2.14 还包含一长串其他改进、性能增强与 bug 修复，包括：

- 为 linkerd multicluster gateways 命令新增 `-o json` 参数
- 为 multicluster Link Helm Chart 新增 `logFormat` 取值（感谢 @bunnybilou！）
- service-mirror controller 新增 leader election 能力
- multicluster service-mirror 新增高可用（HA）模式
- 新增 `outbound_http_balancer_endpoints` 指标
- 修复了使用 ServiceProfile 的请求缺少 route\_ 指标的问题
- 修复了使用 `config.linkerd.io/admin-port` 注解时 proxy 启动失败的问题
- `linkerd diagnostics policy` 命令在目标资源是 Service 时，现在会显示 outbound 策略
- 修复了用 Helm 安装 Linkerd 时的 HA 校验问题
- 修复了 `linkerd viz check` 命令，使其会等到 viz 扩展就绪
- linkerd viz tap 新增 `-o jsonpath` 参数，可用于过滤输出字段
- 扩展的 namespace-metadata Job 支持 tolerations 与 nodeSelector
- 多架构构建产物的构建流程改进。感谢 @MarkSRobinson！！

以及更多。详见[完整发布说明](https://github.com/linkerd/linkerd2/releases/tag/stable-2.14.0)。

## 接下来是什么？

去年对 Linkerd 来说是丰收的一年——[2022 年运行 Linkerd 的稳定 Kubernetes 集群数量翻了一倍](https://linkerd.io/2022/12/28/service-mesh-2022-recap-ebpf-gateway-api/)，项目还收获了[多集群故障转移](https://linkerd.io/2022/03/09/announcing-automated-multi-cluster-failover-for-kubernetes/)与[基于 Gateway API 的完整 L7 授权策略](https://buoyant.io/blog/announcing-linkerd-2-12)。2023 年，随着 Linkerd 2.13 和 2.14 相继落地，我们的节奏非常好。我们还有一些令人惊喜的功能与想法，迫不及待想在年内晚些时候揭晓。敬请期待！

## Linkerd 属于每一个人

Linkerd 是[云原生计算基金会](https://cncf.io/)的毕业项目。Linkerd [致力于开放治理](https://linkerd.io/2019/10/03/linkerds-commitment-to-open-governance/)。如果你有功能需求、疑问或意见，我们很乐意你加入我们快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/)，我们在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 和[邮件列表](https://linkerd.io/community/get-involved/)上都有活跃的社区。来一起玩吧！

---

## 总结

- **无网关模式解决的是成本和延迟，不是连通性**：扁平网络下 Pod 本来就能互通，Linkerd 做的事是让这条直连路径也带上 mTLS、身份与可观测性，从而可以取代网关中转。
- **纯增量、可共存**：两种模式并不互斥，异构网络里仍用网关方案，同一套 API 与策略模型不变，这让升级风险大幅降低。
- **集群独立性没有被牺牲**：控制面仍然每集群一份，这是 Linkerd 与「共享一个全局控制面」方案最本质的分歧，也决定了故障域的大小。
- **Gateway API 一致性带来的是可迁移性**：ServiceProfile 可以继续用，但新配置建议直接写成 Gateway API 类型，为将来的实现替换留出空间。
- **升级前值得注意的点**：涉及 Helm 安装的 HA 校验、`linkerd viz check` 的等待逻辑都有修复，说明之前版本在这些路径上存在实际踩坑，升级时值得对照 release notes 逐条确认。
- 一句话概括：**2.14 的关键词是「标准化」**——跨集群通信标准化为直连优先，配置面标准化为 Gateway API。
