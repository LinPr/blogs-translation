# 快、安全、简单：Istio 的 ambient 模式在 v1.24 正式 GA

> 原文标题：Fast, secure, and simple: Istio’s Ambient Mode reaches General Availability in v1.24
> 原文链接：https://www.cncf.io/blog/2024/11/07/fast-secure-and-simple-istios-ambient-mode-reaches-general-availability-in-v1-24/
> 发布日期：2024-11-07
> 原文作者：Lin Sun（Solo.io），代表 Istio Steering 与 Technical Oversight 委员会

---

## 核心要点

- Istio **1.24** 中 ambient 数据面模式正式 GA：ztunnel、waypoint 与相关 API 均被 Istio TOC 标记为 **Stable**，意味着 ambient 可以用于广泛的生产负载。
- ambient 的核心设计是把 L4 与 L7 处理拆成两层：每个节点一个共享的轻量 L4 代理 **ztunnel**，加上按需部署的 L7 代理 **waypoint**，数据面不再需要 sidecar。
- 资源开销显著下降：官方称部分场景节省可超过 **90%**；用户 Harri 报告从 AWS App Mesh 迁到 ambient 后，仅移除 sidecar 与 SPIRE agent DaemonSet 就减少了约 **45%** 的运行容器。
- 采用方式是「按命名空间打标签」，不需要重启应用 Pod，也不需要改配置；L4 的 mTLS、授权策略与遥测可以先行启用，L7 能力按需再加 waypoint。
- ztunnel 镜像在 Docker Hub 上已超过 **100 万次**下载，仅最近一周就有约 **6.3 万次**拉取。
- 1.24 的 GA 范围覆盖：安装、接入工作负载、配置 waypoint、ingress gateway 对接、waypoint 作为受控出口、以及用 `istioctl` 运维排障。

## 导读

2022 年 9 月 Istio 公布 ambient mesh 时，它还是一个「如果去掉 sidecar 会怎样」的设想；26 个月后，ztunnel、waypoint 和配套 API 一起在 1.24 里转为 Stable。这篇文章解释了这场架构调整到底改了什么——不是把 sidecar 换个名字，而是把 L4 与 L7 拆成两个可以独立采用的层。文中还给出了节省幅度的数字、多位生产用户的实测反馈，以及明确划定的 GA 范围与后续路线图。对正在评估「要不要上网格」或「要不要从 sidecar 迁走」的团队，这是一份边界清晰的现状说明。

---

### *我们最新的版本宣告：ambient 模式——没有 sidecar 的服务网格——已经为所有人准备好了。*

我们很自豪地宣布，Istio 的 ambient 数据面模式已经达到 General Availability，ztunnel、waypoint 以及相关 API 均被 Istio TOC 标记为 Stable。这标志着 Istio [特性阶段演进](https://preliminary.istio.io/latest/docs/releases/feature-stages/)的最后一个阶段完成，也意味着 ambient 模式已经完全准备好用于广泛的生产环境。

Ambient mesh——以及它基于 Istio ambient 模式的参考实现——[于 2022 年 9 月发布](https://preliminary.istio.io/latest/blog/2022/introducing-ambient-mesh/)。自那以后，社区投入了 26 个月的艰苦协作，贡献者来自 Solo.io、Google、Microsoft、Intel、Aviatrix、Huawei、IBM、Red Hat 以及许多其他组织。1.24 中的 Stable 状态表明，ambient 模式的功能已经完全准备好承载广泛的生产负载。这对 Istio 是一个巨大的里程碑：它让 Istio 在没有 sidecar 的情况下也达到了生产就绪，并[为用户提供了选择](https://preliminary.istio.io/latest/docs/overview/dataplane-modes/)。

## 为什么需要 ambient mesh？

自 2017 年 Istio 发布以来，我们观察到应用对网格能力的需求清晰且持续增长——但同时也听到许多用户表示，sidecar 的资源开销与运维复杂度难以承受。Istio 用户与我们分享的挑战包括：sidecar 加入后会破坏应用、每个工作负载都要配一个代理带来的大量 CPU 与内存需求、以及每次 Istio 新版本发布都要重启应用 Pod 的不便。

作为社区，我们从零开始设计 ambient mesh 来解决这些问题，消除用户实施服务网格时面临的复杂度门槛。这个新概念被命名为「ambient mesh」，因为它的设计目标是对应用透明：没有与用户工作负载并置的代理基础设施，接入不需要对配置做微妙改动，也不需要重启应用。在 ambient 模式下，把应用加入或移出网格是件轻而易举的事。你只需要[给命名空间打上标签](https://preliminary.istio.io/latest/docs/ambient/usage/add-workloads/)，该命名空间内的所有应用就会立即加入网格。这会立刻用业界标准的双向 TLS 加密保护该命名空间内的所有流量——不需要其他配置，也不需要重启！关于我们为什么构建 Istio ambient 模式的更多信息，请参阅 [Introducing Ambient Mesh 博客](https://preliminary.istio.io/latest/blog/2022/introducing-ambient-mesh/)。

## ambient 模式如何让采用变得更容易？

ambient mesh 的核心创新在于把四层（L4）与七层（L7）处理切分成两个不同的层。Istio 的 ambient 模式由轻量的共享 L4 节点代理和可选的 L7 代理驱动，数据面不再需要传统的 sidecar 代理。这种分层方式让你可以增量地采用 Istio，从「无网格」平滑过渡到「安全覆盖层（L4）」，再到可选的完整 L7 处理——按命名空间、按需，在整个集群范围内逐步推进。

通过使用 ambient mesh，用户可以绕开 sidecar 模型此前的一些限制性因素：server-send-first 协议现在可以工作，大多数保留端口现在可用，容器绕过 sidecar 的可能性（无论是恶意还是无意）也被消除。

轻量的共享 L4 节点代理叫 *[ztunnel](https://preliminary.istio.io/latest/docs/ambient/overview/#ztunnel)*（zero-trust tunnel）。ztunnel 大幅降低了运行网格的开销，不再需要为了应对预期负载而在集群里过度预留内存和 CPU。在某些用例中，节省可以超过 90%，同时仍然通过带加密身份的双向 TLS、简单的 L4 授权策略与遥测提供零信任安全。

L7 代理叫 *[waypoint](https://preliminary.istio.io/latest/docs/ambient/overview/#waypoint-proxies)*。Waypoint 处理 L7 功能，例如流量路由、丰富的授权策略执行，以及企业级韧性能力。Waypoint 运行在你的应用部署之外，可以按需独立伸缩——它的作用范围可以是整个命名空间，也可以是命名空间内的多个服务。与 sidecar 相比，你不需要为每个应用 Pod 配一个 waypoint，而是可以按其作用范围高效伸缩，因此在多数场景下能省下可观的 CPU 与内存。

L4 安全覆盖层与 L7 处理层的分离，允许增量采用 ambient 模式的数据面，这与早期「全量注入」sidecar 的非此即彼形成对比。用户可以先从安全的 L4 覆盖层开始，它已经提供了人们部署 Istio 所追求的大部分能力（mTLS、授权策略、遥测）。重试、流量切分、负载均衡、可观测性采集这类复杂的 L7 处理，可以之后按场景逐个启用。

{{< figure src="/images/posts/cncf/1014-fast-secure-and-simple-istios-ambient-mode-reaches-general-availability-in-v1-24/01-sidecar-vs-ambient.svg"
    caption="sidecar 与 ambient 的数据面结构对比：sidecar 把 L4 与 L7 能力都塞进每个 Pod 旁的独立代理，副本数随 Pod 数线性增长；ambient 用每节点一份的 ztunnel 承担 L4，L7 交给按作用范围部署的 waypoint。" >}}

> 💡 **译注**：为什么拆成两层能省钱？关键在于「共享」二字。sidecar 模式下，代理的副本数等于 Pod 副本数，每个代理都是独立的进程与独立的内存堆，即使空闲也要占住基础内存；而 ztunnel 是 DaemonSet，每个节点只有一份，其内存占用与节点上的 Pod 数量近乎线性而非倍乘。真正需要 L7 解析的流量通常只占少数，把这部分单独抽成 waypoint 后，绝大多数 Pod 到 Pod 的流量只经过一次轻量的 L4 转发。

## ambient 模式的快速探索与采用

ztunnel 镜像在 Docker Hub 上已达到[超过 100 万次下载](https://hub.docker.com/search?q=istio)，仅最近一周就有约 63,000 次拉取。

我们邀请了几位用户谈谈他们对 ambient 模式 GA 的看法：

> Istio 用 ambient mesh 设计实现的服务网格，对我们的 Kubernetes 集群是极好的补充，简化了团队职责与网格的整体网络架构。配合 Gateway API 项目，它给了我一个好办法：既能让开发者满足自己的网络需求，又只下放刚好够用的控制权。虽然这是个快速演进的项目，但它在生产环境中一直稳定可靠，今后将成为我们在 Kubernetes 部署中实现网络控制的默认选项。 —— [Daniel Loader](https://uk.linkedin.com/in/danielloader)，Quotech 首席平台工程师

> 用 Helm chart 封装安装 ambient mesh 简单得难以置信。迁移就像这样：搭一个 waypoint gateway、更新命名空间上的标签、重启。我很期待摆脱 sidecar、把资源收回来。而且升级更容易了，不用再重启 deployment！ —— [Raymond Wong](https://www.linkedin.com/in/raymond-wong-43baa8a2/)，Forbes 高级架构师

> 自 Beta 阶段起，Istio 的 ambient 模式就一直在服务我们的生产系统。我们对其稳定性与简洁性很满意，也期待 GA 状态带来的更多收益与功能。感谢 Istio 团队的巨大努力！ —— **Saarko Eilers**，EISST International Ltd 基础设施运维经理

> 通过从 AWS App Mesh 切换到 ambient 模式的 Istio，我们仅仅通过移除 sidecar 和 SPIRE agent DaemonSet 就把运行中的容器数量削减了约 45%。我们收获了很多好处，比如降低了与 sidecar 相关的计算成本和可观测性成本，消除了许多与 sidecar 启动、关闭相关的竞态条件，还有迁移即得的开箱收益，例如 mTLS、可用区感知与工作负载负载均衡。 —— [Ahmad Al-Masry](https://www.linkedin.com/in/ahmad-al-masry-9ab90858/)，Harri DevSecOps 工程经理

> 我们选择 Istio，是因为我们对 ambient mesh 感到兴奋。与其他方案不同，在 Istio 上从 sidecar 过渡到无 sidecar 不是一次信仰之跃。我们可以在 Istio 上逐步搭建服务网格基础设施，因为我们知道通往无 sidecar 的路是一扇双向门。 —— [Troy Dai](https://www.linkedin.com/in/troydai/)，Coinbase 高级主任软件工程师

> 非常自豪看到 ambient 模式快速而稳定地走向 GA，也感谢过去几个月里为达成这一目标所发生的所有出色协作！我们很期待看到新架构将如何变革电信行业。 —— [Faseela K](https://www.linkedin.com/in/faseela-k-42178528/)，Ericsson 云原生开发者

> 我们很高兴看到 Istio 数据面随 ambient 模式的 GA 而演进，并正在积极评估将其用于我们的下一代基础设施平台。Istio 社区充满活力且友好，ambient mesh 正是社区拥抱新想法、并以务实方式改善大规模运维 Istio 开发者体验的明证。 —— [Tyler Schade](https://www.linkedin.com/in/tylerschade/)，GEICO Tech 杰出工程师

> 随着 Istio 的 ambient 模式达到 GA，我们终于有了一个不与 Pod 生命周期绑定的服务网格方案，解决了基于 sidecar 模型的一大局限。ambient mesh 提供了更轻量、更可扩展的架构，简化了运维，并通过消除 sidecar 的资源开销降低了我们的基础设施成本。 —— [Bartosz Sobieraj](https://www.linkedin.com/in/bartoszsobieraj/)，Spond 平台工程师

> 我们团队选择 Istio，是看中它的服务网格特性以及与 Gateway API 的高度契合，用来构建健壮的基于 Kubernetes 的托管方案。当我们把应用接入网格时，遇到了 sidecar 代理的资源挑战，这促使我们在 Beta 阶段就转向 ambient 模式，以获得更好的可扩展性与安全性。我们从 ztunnel 提供的 L4 安全与可观测性起步，获得了集群内流量的自动加密以及透明的流量监控。通过有选择地启用 L7 功能并把代理与应用解耦，我们实现了无缝伸缩，并降低了资源占用与时延。这种方式让开发者可以专注于应用开发，最终得到一个由 ambient 模式驱动、更有韧性、更安全、更可扩展的平台。 —— [Jose Marques](https://www.linkedin.com/in/jdcmarques/)，Blip.pt 高级 DevOps

> 我们用 Istio 来确保网格内严格的 mTLS L4 流量，并且对 ambient 模式感到兴奋。与 sidecar 模式相比，它大幅节省了资源，同时让配置变得更简单、更透明。 —— [Andrea Dolfi](https://www.linkedin.com/in/andrea-dolfi-58b427128/)，DevOps 工程师

## GA 的范围包括什么？

ambient 模式的 General Availability 意味着以下内容现在被视为稳定：

- [安装支持 ambient 模式的 Istio](https://preliminary.istio.io/latest/docs/ambient/install/)，可用 Helm 或 `istioctl`。
- [把工作负载加入网格](https://preliminary.istio.io/latest/docs/ambient/usage/add-workloads/)，从而获得带加密身份的双向 TLS、[L4 授权策略](https://preliminary.istio.io/latest/docs/ambient/usage/l4-policy/)与遥测。
- [配置 waypoint](https://preliminary.istio.io/latest/docs/ambient/usage/waypoint/) 以[使用 L7 功能](https://preliminary.istio.io/latest/docs/ambient/usage/l7-features/)，例如流量切分、请求路由与丰富的授权策略执行。
- 把 Istio ingress gateway 连接到 ambient 模式下的工作负载，支持 Kubernetes Gateway API 以及所有既有 Istio API。
- 使用 waypoint 实现受控的网格出口。
- 使用 `istioctl` 操作 waypoint，并对 ztunnel 与 waypoint 进行排障。

更多信息请参阅[特性状态页面](https://preliminary.istio.io/latest/docs/releases/feature-stages/#ambient-mode)。

### 路线图

我们并没有停下脚步！未来版本中还有若干特性在持续开发，其中包括一些目前处于 Alpha/Beta 阶段的特性。

在接下来的版本中，我们预计会快速推进以下 ambient 模式扩展：

- 完整支持 sidecar 与 ambient 模式的互操作
- 多集群安装
- 多网络支持
- VM 支持

## sidecar 怎么办？

Sidecar 不会消失，它们仍然是 Istio 的一等公民。你可以继续使用 sidecar，它们会保持完全支持。虽然我们认为多数用例用 ambient 模式的网格效果最好，但 Istio 项目仍承诺持续支持 sidecar 模式。

## 今天就试试 ambient 模式

随着 Istio 1.24 的发布与 ambient 模式的 GA，现在在自己的工作负载上试用 Istio 比以往更容易。

- 跟随[入门指南](https://preliminary.istio.io/latest/docs/ambient/getting-started/)探索 ambient 模式。
- 阅读我们的[用户指南](https://preliminary.istio.io/latest/docs/ambient/usage/)，了解如何增量采用 ambient，实现双向 TLS 与 L4 授权策略、流量管理、丰富的 L7 授权策略等等。
- 探索[全新的 Kiali 2.0 面板](https://medium.com/kialiproject/kiali-2-0-for-istio-2087810f337e)，把你的网格可视化。

你可以在 [Istio Slack](https://slack.istio.io/) 的 #ambient 频道与开发者交流，或使用 [GitHub](https://github.com/istio/istio/discussions) 上的讨论区提出任何问题。

---

## 总结

- **GA 的实质是「可以放心上生产」，不是「功能做完了」。** ztunnel、waypoint 与相关 API 都转 Stable，安装、接入、L7 配置、ingress 对接、出口、排障六条路径都被纳入稳定范围；sidecar 与 ambient 互操作、多集群、多网络、VM 支持仍在路线图上。
- **省资源来自共享，不来自魔法。** ztunnel 是每节点一份的 DaemonSet，副本数不再随 Pod 数增长；waypoint 按作用范围（整个命名空间或若干服务）部署而非每 Pod 一个。官方给的 90% 与用户报告的 45% 容器削减，都是这种共享结构的直接结果。
- **迁移路径被设计成可逆的。** 「去掉 sidecar」不是一次性切换：先只开 L4 覆盖层拿到 mTLS 与 L4 授权，再按命名空间逐步加 waypoint 上 L7。Coinbase 那句「双向门」说的就是这件事——回退不需要重做架构。
- **打标签接入解决了 sidecar 时代的两个老问题。** 不需要改应用配置、不需要重启 Pod，也就没有「加网格把应用搞挂」和「升级 Istio 要重启所有 Pod」这两类故障。
- **sidecar 仍然是一等公民。** 官方明确不会放弃 sidecar 模式；已经跑通 sidecar 的团队没必要为了赶潮流迁移，ambient 更适合新接入或对资源敏感的场景。
- 一句话：ambient 用「L4 共享 + L7 按需」把服务网格的成本结构改了，GA 意味着这个新的成本结构已经被验证可用于生产。
