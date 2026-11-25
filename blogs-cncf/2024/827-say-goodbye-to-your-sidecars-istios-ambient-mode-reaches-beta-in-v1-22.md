# 告别 Sidecar：Istio ambient 模式在 v1.22 进入 Beta

> 原文标题：Say goodbye to your sidecars: Istio's ambient mode reaches Beta in v1.22
> 原文链接：https://www.cncf.io/blog/2024/05/23/say-goodbye-to-your-sidecars-istios-ambient-mode-reaches-beta-in-v1-22/
> 发布日期：2024-05-23
> 原文作者：Lin Sun（Solo.io），代表 Istio Steering 与 Technical Oversight Committees

---

## 核心要点

- Istio **1.22** 中 ambient 模式进入 **Beta**，L4 与 L7 两层网格能力同时达到可上生产的成熟度，且**不需要 sidecar**。
- ambient 的核心设计是把数据面**切成两层**：轻量的共享 L4 节点代理 **ztunnel**（零信任隧道）+ 可选的 L7 代理 **waypoint**。
- 采用方式简化为「给 namespace 打一个 label」：该命名空间内所有应用自动入网并启用 mTLS，**无需重启应用**。
- 资源收益显著：官方称部分场景下可**节省 90% 以上**的 CPU / 内存开销，因为它不再需要按 Pod 预留 sidecar 容量。
- waypoint 不再「一 Pod 一个」，而是按命名空间或命名空间内若干服务为单位独立伸缩，因此容量规划粒度更粗、浪费更少。
- Sidecar 模式**不会退场**，仍是 Istio 的一等公民；ambient 未覆盖的能力（如按来源标签做流量切分）继续用 sidecar 实现。

## 导读

Istio 的 ambient 模式从 2022 年 9 月提出到 1.22 进入 Beta，走过了 20 个月、涉及 Solo.io、Google、Microsoft、Intel、Aviatrix、Huawei、IBM、Red Hat 等多家公司的协作。这篇文章要解释的核心问题是：**凭什么去掉 sidecar 还能保住零信任、遥测和流量管理？** 答案是把它拆成两层——节点级的共享 ztunnel 负责 mTLS 与 L4 授权，按需部署的 waypoint 负责 L7 路由与富授权。这种拆分带来两个直接后果：入网变成打 label 而不必重启 Pod，以及资源开销从「每 Pod 一份」变成「每节点一份」。文章同时清楚划出了 Beta 的范围、Alpha 的功能和尚未实现的路线图，读完你应该知道哪些场景现在就能切、哪些还得继续用 sidecar。

---

### *L4 与 L7 能力现在都已准备好用于生产。*

今天，Istio 革命性的新 ambient 数据面模式进入 Beta。ambient 模式面向更简化的运维、更广的应用兼容性和更低的基础设施成本。它给你一个无 sidecar、直接融入基础设施的数据面，同时保留 Istio 的核心能力：零信任安全、遥测与流量管理。

ambient 模式[于 2022 年 9 月发布](https://istio.io/latest/blog/2022/introducing-ambient-mesh/)。自那以后，我们的社区投入了 20 个月的艰苦协作，贡献者来自 Solo.io、Google、Microsoft、Intel、Aviatrix、Huawei、IBM、Red Hat 以及许多其它公司。在 1.22 中进入 Beta，意味着 ambient 模式的功能现在已经可以承载生产工作负载——在采取适当预防措施的前提下。这对 Istio 是一个巨大的里程碑：在没有 sidecar 的情况下，把 L4 和 L7 两层网格能力都推进到了生产就绪。

## 为什么需要 ambient 模式？

在倾听 Istio 用户的反馈时，我们观察到对应用网格能力的需求在增长——但同时也听到，很多人觉得 sidecar 的资源开销和运维复杂度难以承受。sidecar 用户反馈的挑战包括：加入 sidecar 之后 Istio 可能弄坏应用、sidecar 消耗大量 CPU 和内存，以及每次升级 proxy 版本都得重启应用 Pod 这件麻烦事。

作为一个社区，我们设计 ambient 模式正是为了解决这些问题，消除用户实施服务网格时曾经面临的复杂度门槛。这套新能力被命名为「ambient mode」（环境模式），是因为它被设计成对应用透明——采用它不需要额外的配置，也不需要用户重启应用。

在 ambient 模式下，把应用加入或移出网格变得轻而易举。你现在只需要[给命名空间打一个 label](https://istio.io/latest/docs/ambient/usage/add-workloads/)，该命名空间内的所有应用就都加入了网格。这会立即用 mTLS 保护所有流量，全程没有 sidecar，也不需要重启应用。

关于我们为什么构建 ambient 模式的更多信息，请参阅 [Introducing Ambient Mesh 博客](https://istio.io/latest/blog/2022/introducing-ambient-mesh/)。

## ambient 模式如何让采用更容易？

Istio 的 ambient 模式引入了轻量的、共享的 L4 节点代理，以及可选的 L7 代理，从而把传统 sidecar 代理从数据面中移除。ambient 模式背后的核心创新，是把 L4 与 L7 处理切成两个独立的层。这种分层方式让你可以增量式地采用 Istio——从无网格，到安全覆盖层（L4），再到可选的完整 L7 处理——按命名空间、按需推进，横跨整个集群舰队。

ambient 模式无需对你的现有 Kubernetes Deployment 做任何修改。你可以给命名空间打 label 把其中所有工作负载加入网格，也可以按需对特定 Deployment 选择性启用。借助 ambient 模式，用户绕过了 sidecar 模型中一些过去很受限的环节：server-send-first 类协议现在能正常工作了，大多数保留端口现在可用了，容器绕过 sidecar（无论恶意与否）的可能性也被消除了。

这个轻量的共享 L4 节点代理叫做 *[ztunnel](https://istio.io/latest/docs/ambient/overview/#ztunnel)*（zero-trust tunnel，零信任隧道）。ztunnel 大幅降低了运行网格的开销，因为它不再需要在集群里为应对预期负载而超额预留内存和 CPU。在某些用例中，节省可以超过 **90%** 甚至更多，同时仍通过基于密码学身份的 mutual TLS、简单的 L4 授权策略和遥测，提供零信任安全。

L7 代理叫做 *[waypoints](https://istio.io/latest/docs/ambient/overview/#waypoint-proxies)*。waypoint 处理 L7 功能，比如流量路由、富授权策略执行，以及企业级韧性能力。waypoint 运行在你的应用 Deployment 之外，可以按需独立伸缩——粒度可以是整个命名空间，也可以是命名空间内的多个服务。与 sidecar 相比，你不需要为每个应用 Pod 配一个 waypoint，而可以按其作用范围有效伸缩，因此在大多数场景下能省下大量 CPU 和内存。

> 💡 **译注**：为什么「分层」这件事值得单独强调？因为 sidecar 的问题是**粒度绑定**——你不可能只为某个命名空间开 L4、却对另一个命名空间关掉 L7，一旦注入，每个 Pod 都背上一份完整的 Envoy。ambient 把这份绑定解开了：ztunnel 是节点级 DaemonSet，必然存在但极轻；waypoint 是可选的、按范围部署的 Deployment。于是「我只想要 mTLS，不需要七层路由」这种过去无法表达的诉求，现在可以直接用「只装 ztunnel」来落地——这既是资源账，也是心智账。

下图示意 ambient 模式的两层数据面结构：

{{< figure src="/images/posts/cncf/827-say-goodbye-to-your-sidecars-istios-ambient-mode-reaches-beta-in-v1-22/01-layers.svg" caption="ambient 模式把数据面拆成两层：节点级共享的 ztunnel 承担 L4 安全覆盖，可选的 waypoint 承担 L7 处理。入网只需给命名空间打 label，应用本身完全不用改。" >}}

L4 安全覆盖层与 L7 处理层之间的分离，让 ambient 模式数据面可以增量采用——这与早期 sidecar「全有或全无」的注入方式形成对照。用户可以先从安全的 L4 覆盖层开始，它已经提供了人们部署 Istio 的绝大部分理由（mTLS、授权策略和遥测）。而重试、流量切分、负载均衡、可观测性采集这类复杂的 L7 处理，则可以按场景逐个启用。

## Beta 的范围包括什么？

我们建议你先在测试环境中验证，然后在采取适当预防措施的前提下，把 ambient 模式的以下 Beta 功能用于生产：

- [安装支持 ambient 模式的 Istio](https://istio.io/latest/docs/ambient/install/)。
- [把工作负载加入网格](https://istio.io/latest/docs/ambient/usage/add-workloads/)，获得带密码学身份的 mutual TLS、[L4 授权策略](https://istio.io/latest/docs/ambient/usage/l4-policy/)和遥测。
- [配置 waypoint](https://istio.io/latest/docs/ambient/usage/waypoint/) 以[使用 L7 功能](https://istio.io/latest/docs/ambient/usage/l7-features/)，比如流量迁移、请求路由和富授权策略执行。
- 把 Istio ingress gateway 连接到 ambient 模式下的工作负载，支持所有已有的 Istio API。
- 使用 `istioctl` 操作 waypoint，并排查 ztunnel 与 waypoint 的问题。

### Alpha 功能

我们希望在 ambient 模式中纳入的许多其它功能已经实现，但在本次发布中仍处于 Alpha 状态。请帮忙测试它们，以便在 1.23 或更晚版本中提升为 Beta：

- 多集群安装
- DNS 代理
- 与 sidecar 的互操作
- IPv6 / 双栈
- SOCKS5 支持（用于出站）
- Istio 的经典 API（`VirtualService` 和 `DestinationRule`）

### 路线图

还有一批功能尚未在 ambient 模式中实现，但已列入后续版本的规划：

- 受控的出站流量
- 多网络支持
- 改进资源上的 `status` 信息，帮助排查问题、理解网格状态
- 虚拟机（VM）支持

## 那 sidecar 呢？

Sidecar **不会消失**，它仍是 Istio 中的一等公民。你可以继续使用 sidecar，它们会被完整支持。对于 ambient 模式 Alpha 或 Beta 范围之外的任何能力，你都应该考虑先用 sidecar 模式，直到该能力被加入 ambient 模式。某些用例——比如基于来源标签做流量切分——仍将更适合用 sidecar 模式实现。虽然我们相信大多数用例用 ambient 模式的网格会得到最好的服务，但 Istio 项目仍承诺持续支持 sidecar 模式。

## 今天就试试 ambient 模式

随着 Istio 1.22 发布和 ambient 模式进入 Beta，在自己的工作负载上尝试 Istio 比以往任何时候都容易。跟随[入门指南](https://istio.io/latest/docs/ambient/getting-started/)探索 ambient 模式，或阅读我们新的[用户指南](https://istio.io/latest/docs/ambient/usage/)，了解如何增量引入 ambient 来实现 mutual TLS 与 L4 授权策略、流量管理、富 L7 授权策略等等。你可以在 [Istio Slack](https://slack.istio.io/) 的 #ambient 频道与开发者交流，也可以到 [GitHub](https://github.com/istio/istio/discussions) 的讨论区提出任何问题。

---

## 总结

1. **ambient 的实质是「解耦粒度」**，不是简单地把 sidecar 换成 DaemonSet。过去 sidecar 把「是否入网」「要不要 L7」「每个 Pod 一份资源」三件事捆在一起；ambient 用 ztunnel 承担必然存在的 L4 部分、用 waypoint 承担按需的 L7 部分，三件事因此可以分别决策。
2. **90% 的资源节省来自容量模型的变化**。sidecar 要为每个 Pod 预留请求峰值所需的 CPU/内存（否则会被限流或 OOM），而 ztunnel 是节点级共享的、waypoint 按范围伸缩，容量可以按节点或按命名空间规划，边际浪费显著下降。
3. **「打 label 即入网、不用重启 Pod」是运维体验上最大的一步**。它把 sidecar 模式最难缠的两个问题一起解决了：注入后应用被弄坏（无法快速回退），以及每次升级 proxy 都要滚动重启全部业务 Pod。
4. **Beta 不等于全部可用**。多集群、DNS 代理、与 sidecar 互操作、IPv6/双栈、经典 `VirtualService`/`DestinationRule` API 都还在 Alpha；受控出站、多网络、VM 支持连 Alpha 都还没到。决定切换前，先对着这两张清单核一遍自己的依赖。
5. **Sidecar 仍是长期选项**。基于来源标签的流量切分这类场景，官方明确说继续用 sidecar 更合适——把 ambient 当成「默认路径」而不是「唯一路径」，是更稳妥的姿势。
