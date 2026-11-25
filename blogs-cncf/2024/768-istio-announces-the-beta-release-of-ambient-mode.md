# Istio 宣布 ambient 模式进入 Beta

> 原文标题：Istio announces the beta release of ambient mode
> 原文链接：https://www.cncf.io/blog/2024/03/19/istio-announces-the-beta-release-of-ambient-mode/
> 发布日期：2024-03-19

---

## 核心要点

- Istio 1.22 把 ambient 模式的 **L4 能力**推进到 Beta：带 mutual TLS 的安全覆盖层、增强指标、L4 授权策略，以及 L4 覆盖层与 L7 waypoint 的对接。
- L7 waypoint 本身的实现仍是 **Alpha**，官方称已在路线图上，不久后升级为 Beta。
- ambient 用「每节点一个 ztunnel」取代「每 Pod 一个 sidecar」，官方称多数场景下内存与 CPU 开销**降低 90% 以上**。
- sidecar 不会被淘汰：自定义策略执行、细粒度服务配置等场景仍以 sidecar 实现最佳，项目承诺长期同时支持两种模式。
- 接入方式是给 namespace 打标签，**不改 Deployment、不重启工作负载**，因此是零停机迁移。
- L4 与 L7 分层解耦，可以只先上 L4 安全覆盖层，再按服务逐个启用 L7 能力。

## 导读

这篇文章要回答的是一个很实际的问题：如果一个团队此前因为 sidecar 的资源开销和运维复杂度而放弃服务网格，现在有没有一条更轻的路可以走。Istio 的答案是 ambient 模式——把 L4 的 mTLS、遥测和授权下沉到节点级的共享代理 ztunnel，把 L7 的路由与策略交给按需部署的 waypoint，两者解耦后可以分批接入。1.22 让 L4 这一层达到 Beta，意味着它被认为可以承载生产负载（附适度谨慎），而 L7 这一层还停在 Alpha。读完你会清楚 ambient 相对 sidecar 省在哪里、sidecar 为什么仍然保留，以及从现有部署迁移过去要做什么。

---

*Istio 维护者发布的项目公告*

*Istio 即将发布的 1.22 版本，让无 sidecar 服务网格架构的 Layer 4 能力达到生产就绪状态*

Istio 是采用最广泛的服务网格，此次宣布 ambient 模式将在 1.22 版本中进入 Beta。

Istio 的 ambient 模式面向「不需要改动、不需要重启应用」的简化运维。它引入轻量级的共享节点代理，以及可选的、按工作负载粒度的 Layer 7（L7）代理，从而把传统 sidecar 从数据面中移除。与 sidecar 相比，ambient 模式在多数场景下把内存开销与 CPU 使用降低 90% 以上。ambient 模式自 2022 年起开发，Beta 状态意味着它的功能与稳定性已可承载生产负载，只是仍应保持适当谨慎。

1.22 中晋升为 Beta 的 ambient 特性包括：带 mutual TLS 的安全覆盖层、增强的指标与 Layer 4（L4）授权策略，以及 L4 安全覆盖层与 L7 waypoint 代理之间的集成。Istio 对 L7 waypoint 的实现目前处于 Alpha 阶段，并计划在不久后升级到 Beta。

## 我为什么会想用 ambient 模式？

过去我们观察到，用户想要给自己的应用加一些网格能力，却因为 sidecar 的复杂度和开销而放弃了服务网格。ambient 模式通过一个轻量级的节点代理——称为零信任隧道（zero-trust tunnel），即 *ztunnel*——极大简化了把应用部署到 Istio 上的运维生命周期。

ztunnel 不再需要为了应对预期负载而在集群里超配内存与 CPU，从而大幅削减运行网格的额外开销。在某些用例中，节省可以超过 90% 甚至更多，同时仍然提供基于密码学身份的 mutual TLS 零信任安全、增强指标和 L4 授权策略。此外，用户可以按需为每个工作负载部署 L7 代理，也就是 *waypoint*，用于流量路由、更丰富的授权策略执行和企业级韧性能力。

{{< figure src="/images/posts/cncf/768-istio-announces-the-beta-release-of-ambient-mode/01-sidecar-vs-ambient.svg"
    caption="两种数据面形态的差异：sidecar 的开销随 Pod 数量线性增长，ambient 把 L4 处理收敛到节点级的 ztunnel，L7 只在实际需要时由 waypoint 提供。" >}}

## 那我现有的那些 sidecar 怎么办？

sidecar 不会消失，它在 Istio 中仍然是一等公民。你可以继续使用 sidecar，它们会得到完整支持。某些场景——比如自定义策略执行，或者需要对目标服务做高度细粒度配置——仍然用 sidecar 模式实现最佳。我们认为大多数用例用 ambient 模式的网格会更好，同时 Istio 项目也承诺会持续支持 sidecar 模式。

## ambient 模式如何让部署与采纳更容易？

我们把它称为 ambient，是因为它被设计成对应用透明：采纳它不需要额外配置，不需要重启，也就是零停机。ambient 模式无需修改你现有的 Kubernetes Deployment 即可工作。只要给一个 namespace 打上标签，它的所有工作负载就进入 ambient；也可以按需让某些 Deployment 选择退出。启用 ambient 模式后，sidecar 模型里许多恼人的限制被消除：服务端先发的协议可以正常工作了，预留端口被取消了，容器绕过 sidecar（无论恶意与否）也不再可能。

下图是流量在 ambient 数据面中的走向：

{{< figure src="/images/posts/cncf/768-istio-announces-the-beta-release-of-ambient-mode/02-traffic-path.svg"
    caption="ambient 的流量路径：ztunnel 承担必然发生的 L4 处理，waypoint 只在需要 L7 语义时被引入，不需要时流量可以直接按 L4 通路抵达目标服务。" >}}

L4 安全覆盖层与 L7 处理层相互分离，使得 ambient 模式的数据面可以增量采纳——这与早先 sidecar「全量注入」的二元做法形成对比。用户可以先从安全覆盖层开始，它提供基于密码学身份的 mTLS、简单的 L4 授权策略和遥测。即便完全不启用任何 L7 处理，仅安全覆盖层就能显著缩小攻击面。之后，重试、流量切分、复杂的负载均衡和可观测数据采集这类 L7 处理，可以按用例逐个开启。

> 💡 **译注**：90% 这个数字之所以能成立，关键在于「谁承担什么」被重新划分了。sidecar 里真正高频的其实是 L4 那部分——每条连接都要做 mTLS 握手、记录 TCP 级指标、判定 L4 授权；而 L7 解析只在需要读 HTTP header 做路由或策略时才真正消耗 CPU。sidecar 模式把这两层绑死在每个 Pod 里，于是 L4 的固定成本被乘以 Pod 数量。ambient 把 L4 收进每节点一个 ztunnel（共享、常驻、只做 L4），L7 才按需付钱。因此这个数字不是「代理写得更快」，而是「不再为每个 Pod 付一份重复的 L4 账」。

## 还有别的理由选 ambient 模式吗？

除了上面列出的运行时收益，ambient 模式还让数据面具备了真正的生命周期管理能力，并消除了竞态条件与孤儿容器的可能。ztunnel 节点代理始终可用，因此不会出现「工作负载已经就绪、sidecar 代理还没就绪」的情况。此外，那些会注入 sidecar 的 Kubernetes Job 也不会再留下孤儿 Pod，从而缓解了这类场景带来的资源消耗与安全风险。

## ambient 模式还能做什么？

ambient 模式被设计成对 Kubernetes 或 VM 上的应用透明，用于 mTLS、简单授权策略和遥测这类 L4 功能。L4 与 L7 代理彼此分离，使得网格更容易扩展到那些传统上难以接入的目标，例如 serverless 函数、额外的 VM 节点，甚至直接进入许多应用生态可用的核心库。Istio 的 ambient 模式兑现了这一愿景，也回答了各地现代服务网格的需求。

## 今天就试试 Istio！

随着 Istio 1.22 即将发布、ambient 模式进入 Beta，在自己的工作负载上试用 Istio 会比以往更容易。关于如何安装 Istio、如何在 1.21 或 1.22 的 nightly 构建上以 ambient 模式搭建网格，更多信息见 <https://istio.io/latest/docs/ops/ambient/>。稳定版本的二进制发行包现在、将来也始终免费提供，地址是 [https://istio.io](https://istio.io/)。

---

## 总结

- **Beta 的范围要看清**：1.22 里到 Beta 的是 L4 那一层（mTLS、指标、L4 授权、与 waypoint 的集成），L7 waypoint 仍是 Alpha。评估能否上生产，应当按这个边界来划。
- **省的是「每 Pod 一份 L4 成本」**，不是让代理本身变快。Pod 密度越高、L4 需求越普遍，收益越明显；单副本、低密度的部署未必能复现 90%。
- **sidecar 不是被替代，而是被降级为特例**。需要自定义策略执行或对目标服务做高度细粒度配置时，仍然应该用 sidecar——这两种模式在同一个网格里可以共存。
- **迁移动作很小**：打 namespace 标签即可，不改 Deployment、不重启，因此没有停机窗口；反过来，这也意味着回滚同样只是去掉标签。
- **分层带来的真正价值是可增量**：先只上 L4 安全覆盖层，攻击面就已经缩小一大块；L7 的重试、流量切分、复杂负载均衡再逐个服务打开，风险可以被切成小份。
