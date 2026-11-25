# Kmesh v1.0 正式发布！

> 原文标题：Kmesh v1.0 officially released!
> 原文链接：https://www.cncf.io/blog/2025/02/19/kmesh-v1-0-officially-released/
> 发布日期：2025-02-19
> 原文作者：Kmesh maintainers

---

## 核心要点

- Kmesh 发布 **v1.0.0**，主打稳定、简单、高性能的 **sidecarless（无边车）服务网格**，重点增强东西向流量管理。
- 新增 **IPsec** 加密节点间通信：用户在 Kubernetes 里设置预共享密钥，由 Kmesh 管理密钥，并用 `KmeshNodeInfo` CRD 借助 API server 同步节点信息。
- 把鉴权执行**下移到 XDP 程序**：按 policy → rule → clause → match 四段用 tail-call 串起来，TCP 建连阶段即完成判定，失败直接丢弃 SYN 包。
- 新增 **Locality 负载均衡**，支持 region、zone、subZone、nodeName、clusterID 五级就近优先。
- **Kernel-Native 模式支持零停机重启**：eBPF map 与程序 pin 在 bpffs 中，与 kmesh-daemon 解耦；该模式同时新增限流与熔断。
- 兼容 **Istio 1.24**，并支持 Headless Service 与 ServiceEntry。

## 导读

v1.0 通常是开源项目的一道分水岭：从「能跑」变成「敢用在生产」。Kmesh 这次跨过这条线，交出的答卷集中在三件事上——安全、性能、可用性。安全上把 IPsec 引入节点间通信；性能上把鉴权彻底推进 XDP，让未授权连接连 TCP 握手都完成不了；可用性上补齐了此前 Kernel-Native 模式欠缺的能力（限流、熔断、无中断重启）。此外还有 Locality 就近负载均衡、Istio 1.24 适配与可观测性口径的修正。本文是维护者视角的发布说明，按特性逐条解释了「改了什么、为什么这么改」。

## 稳定、简单、高性能的 sidecarless 服务网格

2025 年伊始，我们非常高兴地宣布 [Kmesh v1.0.0](https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0) 正式发布。我们衷心感谢所有 [Kmesh 社区](https://github.com/kmesh-net/kmesh)贡献者过去三个月不懈的努力与付出。没有大家的共同努力，我们无法完成这次成功的发布。

在 v1.0 中，Kmesh 对东西向流量管理功能做了实质性改进，提升了整体网络流量管理的效率与安全性。这些增强不仅优化了数据传输的稳定性，也为用户提供了更强健的流量治理能力。此外，我们持续打磨 Kmesh 的易用性，让它更友好、更直观，用户可以快速上手。

### Kmesh v1.0 的主要特性

### 加密通信

为保证通信安全，Kmesh 在 v1.0 中引入 IPsec 来加密节点之间的流量，把传输中的明文转为密文，保障数据安全。整体结构如下图所示：

{{< figure src="/images/posts/cncf/1122-kmesh-v1-0-officially-released/01-ipsec.svg"
    caption="预共享密钥由管理员放在 Kubernetes 里，kmesh-daemon 只负责持有与下发；实际加解密发生在节点间 IPsec 层。" >}}

IPsec 是一种成熟、稳定、安全性高的加密协议，广泛用于各类网络环境。它不仅能为节点间通信提供加密，还支持跨不同协议的数据加密。Kmesh 只使用 IPsec 的加密功能。如上图所示，用户在 Kubernetes 中设置好 IPsec 预共享密钥后，由 Kmesh 管理该密钥，确保 IPsec 通信正常工作。

此外，为了精细控制 IPsec 的加密行为，Kmesh 通过 `KmeshNodeInfo` CRD（Custom Resource Definition，自定义资源定义）保存节点信息，借助 Kubernetes API server 完成节点间的信息同步。这保证了集群节点之间通信的安全性。

借助 IPsec，Kmesh 不仅实现了节点间的加密通信，还保证了数据在传输过程中的机密性与完整性，能有效防止数据被窃听、篡改或伪造。结合 Kubernetes 的灵活性与 CRD 的可扩展性，Kmesh 能在复杂集群环境中高效管理加密密钥、动态同步节点信息，进一步提升整个系统的安全性与可靠性。

> 💡 **译注**：为什么节点间加密要交给 IPsec，而不是让每个网格代理各自做 mTLS？因为 Kmesh 是 sidecarless 架构——没有边车进程就意味着没有天然的「应用旁 TLS 终点」。IPsec 工作在 IP 层，对所有 TCP/UDP 流量透明生效，不需要应用或 Pod 做任何改造，也不需要证书轮转体系；代价是粒度更粗（按节点/网段而非按服务身份），所以它解决的是「链路被窃听」，而不是「谁能调谁」。

### 把鉴权执行下移到 XDP 程序

在 [Kmesh v0.5.0](https://github.com/kmesh-net/kmesh/releases/tag/v0.5.0) 中，部分鉴权功能已经被下移到 XDP 程序。在 v1.0 中我们进一步扩展了这些能力，现在支持基于 IP 的鉴权处理。整体处理流程分四步走：

Kmesh 把鉴权处理拆成四步：policy、rule、clause、match，并用 tail-call 机制把它们串起来。整个鉴权过程发生在 TCP 连接建立阶段。如果鉴权成功，流量经协议栈发往对应 IP；如果失败，SYN 包会被丢弃，TCP 连接根本无法建立。

四个阶段在 XDP 里的串联顺序如下：

{{< figure src="/images/posts/cncf/1122-kmesh-v1-0-officially-released/02-xdp-auth.svg"
    caption="policy → rule → clause → match 由 tail-call 串成一条链，全部在 TCP 建连阶段完成；判定失败时 SYN 被丢弃，握手中途终止。" >}}

通过把鉴权下移到 XDP 程序，Kmesh 能在网络包进入内核协议栈的最早阶段完成鉴权。这种做法显著降低了用户态与内核态之间上下文切换的开销，大幅提升包处理效率，实现高速、低延迟的鉴权。该设计确保未授权数据包直接在协议栈内被丢弃，有效减少系统资源消耗，同时提升整体安全性与性能。

在未来的版本中，Kmesh 计划把更多鉴权功能下移到 XDP 程序。欢迎社区提出自己的鉴权需求，帮助我们规划迭代路线。

### Locality 负载均衡

[Kmesh v1.0](https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0) 引入了 Locality（就近）负载均衡能力。在分布式系统中，就近负载均衡是提升性能与可靠性的关键优化：把流量导向最近的服务实例，可以降低延迟、提高可用性。

下图示例中，优先级 1、2、3、4 表示客户端访问服务的顺序。访问某个服务时，会根据 subZone、zone、region 的匹配层级计算优先级，决定先访问哪个服务。存放在用户空间的 locality 优先级信息会更新 service map，BPF 程序则使用 service map 中的优先级信息选择对应 endpoint 建立连接。

匹配层级的排布关系如下：

{{< figure src="/images/posts/cncf/1122-kmesh-v1-0-officially-released/03-locality.svg"
    caption="匹配层级越细（同 subZone 最细），优先级越高；BPF 程序按优先级在 service map 中挑选 endpoint。" >}}

此外，在负载均衡策略更新期间，Kmesh 会更新 endpoint map 中的每个 `endpoint_key`，以保证服务连续性。Kmesh 现在支持五级 locality 负载均衡：region、zone、subZone、nodeName 和 clusterID，用户可以灵活配置自己的负载均衡策略。

有了 locality 负载均衡，Kmesh 能把流量智能地路由到最优节点，降低延迟、改善服务性能。这带来了更快的用户请求响应，显著提升整体用户体验与网络性能——对于跨多个地域的大规模分布式应用尤其如此。

### 可观测性增强

为了提升 Kmesh 的易用性，[Kmesh v1.0](https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0) 在可观测性方面加入了贴合用户需求的优化。

在 Metrics 方面，Kmesh 改进了指标标签：`destination_service` 不再表示原始的目标服务，而是表示请求的真实终点。此前，一个从源经 waypoint 到目的地的请求会被拆成两个指标：`source->waypoint` 与 `waypoint->destination`。现在，目的信息统一呈现为最终目的地，指标更清晰、更准确。

**v1.0 发布之前**

*# destination_service_name 是 `reviews` 而不是 `reviews-svc-waypoint`*

```
kmesh_tcp_connections_closed_total{destination_app="reviews-svc-waypoint",destination_service="reviews-svc-waypoint"…} 14
```

当多个服务共用一个 waypoint 时，指标会让用户困惑。而在 v1.0 中，Kmesh 的指标确保 `destination_service` 始终记录最终目的信息。这一变化意味着单条指标现在同时包含 waypoint 与最终目的信息，指标更易懂、更符合逻辑。

**v1.0 发布**

*# destination_service_name 是 `reviews` 而不是 `reviews-svc-waypoint`*

```
kmesh_tcp_connections_closed_total{destination_app="reviews-svc-waypoint",destination_service_name="reviews"…} 14
```

这一增强提升了 Kmesh 可观测性数据的整体清晰度与可用性。

此外，Kmesh 与 Kiali 集成，为用户提供清晰直观的服务拓扑图。

有了服务拓扑图，用户可以全面理解集群中服务之间的依赖与通信状态，更容易监控和诊断网络状况。用户还能借此识别潜在的性能瓶颈与故障点，从而做优化与排障，提升整体系统的可靠性与性能。

> 💡 **译注**：`destination_service` 这个标签的口径问题值得注意——它决定你在 Grafana 里「按目标服务聚合」时看到的是真实业务服务还是网格基础设施。Ambient 模式下 waypoint 是共享代理，如果标签记录成 waypoint 名称，多个服务的流量会被聚成一条曲线，SLO 和告警都会失真。所以这类「标签语义修正」看着像小改动，实际影响的是所有下游看板。

### 所有模式现在都支持零停机重启

在 [v1.0](https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0) 中，Kmesh 的 Kernel-Native 模式同样支持在重启期间不中断在途连接、持续做流量管理。重启后它会平滑地重新加载 eBPF map 与程序，无需重新注册服务，从而实现所有 Kmesh 模式下的流量不中断。

与 Dual-Engine 模式类似，eBPF 程序与 map 会被 pin 到内核目录，与 kmesh-daemon 解耦。这确保即便 Kmesh 本身挂了，eBPF map 与程序仍在管理流量，在 Kmesh 重启期间维持服务连续性。

如果 Kmesh 重启期间有配置更新，Kmesh 会在重启后从 istiod 拉取最新配置，确保立即同步。

与传统服务网格在重启时中断流量不同，Kmesh 的设计保证了服务不中断，提升系统可靠性与可用性，降低服务中断风险，改善用户体验。此外，Kmesh 计划在未来支持无缝升级，让用户在不影响业务流量的前提下用上新特性。

### 支持限流与熔断

注意：该特性目前仅在 [Kernel-Native 模式] 中可用。

[Kmesh v1.0](https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0) 在 Kernel-Native 模式下引入了熔断与限流。这在保持低延迟、高并发、高负载性能的同时，保证了系统的稳定性与可靠性。Kernel-Native 模式此前虽然以极致性能为目标，但功能相对少一些。我们会在保证性能优异的前提下持续补充更多能力。

### 支持 Headless Service、ServiceEntry，并适配 Istio 1.24

在 [Kmesh v1.0](https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0) 中，我们实现了与 Istio 1.24 的兼容，并通过端到端（e2e）测试验证了 Kmesh 在 Istio 1.24 上的稳定性。Kmesh 社区也已在 Istio 1.22、1.23 和 1.24 上通过 e2e 测试验证了稳定性。[与 Ambient Mesh 相比](https://bbs.huaweicloud.com/blogs/442565)，Kmesh 在延迟与吞吐上表现更优。

除了支持最新的 Istio 版本，Kmesh 现在还支持 Headless Service 与 ServiceEntry 的部分能力。借此，Kmesh 可以管理指向有状态应用与外部服务的流量。

### 致谢

我们衷心感谢 Kmesh 社区的所有贡献者。[Kmesh v1.0.0](https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0) 的成功发布是整个团队共同努力的证明。这其中既有通过 OSPP 参与的学生，也有来自华为、阿里巴巴、Tetrate 等公司的热情开源开发者。正是大家的合力，带来了 Kmesh 社区的蓬勃成长。

我们热烈欢迎新的开发者与用户加入 Kmesh 社区。持续的参与和支持是在创新与进步路上不可或缺的。让我们一起推动 Kmesh 走向更好的未来。通过协作与分享，我们期待取得更多技术突破与落地应用，为所有人提供一个优秀的 sidecarless 服务网格方案。

***参考资料***

[1] Kmesh v1.0.0: [*https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0*](https://github.com/kmesh-net/kmesh/releases/tag/v1.0.0)

[2] Kmesh GitHub: [*https://github.com/kmesh-net/kmesh*](https://github.com/kmesh-net/kmesh)

[3] Kmesh 官网: [*https://kmesh.net/en/*](https://kmesh.net/en/)

[4] 流量管理架构对比：When Kmesh Meets Ambient Mesh：[*https://bbs.huaweicloud.com/blogs/442565*](https://bbs.huaweicloud.com/blogs/442565)

[5] Kmesh v0.5.0: [*https://github.com/kmesh-net/kmesh/releases/tag/v0.5.0*](https://github.com/kmesh-net/kmesh/releases/tag/v0.5.0)

---

## 总结

- **v1.0 的关键词是「补齐生产缺口」**：加密、限流熔断、无中断重启都是上线前必须回答的问题，而不是锦上添花的功能。
- **性能路线没变**：把鉴权进一步推进 XDP，用 tail-call 串联 policy/rule/clause/match，让拒绝发生在 SYN 阶段——这是 sidecarless 架构最实在的收益。
- **与 Istio 生态对齐**：适配 1.24、支持 ServiceEntry 与 Headless Service，说明 Kmesh 的定位仍是「Istio 控制面 + 内核数据面」，而不是另起一套 API。
- **容易被忽略的改进是可观测性口径**：`destination_service` 指向真实终点后，共享 waypoint 场景下的指标才具有聚合意义。
- **注意边界**：限流/熔断目前只在 Kernel-Native 模式可用，选模式时要先确认自己需要的特性在哪个模式里。
