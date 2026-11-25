# 用 Cilium 与 SD-WAN 连接分布式 Kubernetes：构建智能网络织物

> 原文标题：Connecting distributed Kubernetes with Cilium and SD-WAN: Building an intelligent network fabric
> 原文链接：https://www.cncf.io/blog/2025/10/25/connecting-distributed-kubernetes-with-cilium-and-sd-wan-building-an-intelligent-network-fabric/
> 发布日期：2025-10-25
> 原文作者：Gábor Rétvári、Tamás Lévai（布达佩斯技术与经济大学，与 Cisco 合作）


---

## 核心要点

- 分布式 Kubernetes 的痛点是「策略边界与网络边界不重合」：Cilium 管得住集群内的 pod-to-pod 流量，却管不到站点之间的承载网络。
- 解法是一个 **Kubernetes operator**：持续 watch `Service` 对象，把注解里的意图翻译成 SD-WAN 策略，把跨集群流量映射到指定隧道。
- 前提有两个硬条件——站点间 SD-WAN 连通性已经建好，且 **Cilium 运行在 Native Routing 模式**，否则 operator 看不到真实的 pod-to-pod 流量。
- 效果是「一条注解改变路由」：业务关键服务被钉在专属 `bizinternet` 隧道上，best-effort 流量继续共享默认隧道，实现安全与成本的隔离。
- 观测仍是缺口：Hubble 提供 Kubernetes 视角的流，Cisco Catalyst SD-WAN Manager/Analytics 提供网络视角，但两者之间**没有单一玻璃面板**。

## 导读

跨地域部署 Kubernetes 之后，最先暴露的问题往往不是调度，而是网络：同一个集群的节点可能分布在三个城市，Pod 之间的流量要穿过运营商的 WAN，而你手里的策略工具（Cilium、NetworkPolicy）只管得到集群内部。这篇文章由布达佩斯技术与经济大学的研究者与 Cisco 合作撰写，提出用 Kubernetes operator 做「翻译层」——把 Service 上的注解变成 SD-WAN 的隧道选择与流量识别规则。文中的关键不是某个 API 细节，而是一个结构判断：Kubernetes 的原生流量管理必须与底层 SDN 的意图表达对齐，声明式才真正闭环。读完你会知道这套方案的前提条件、它解决了哪三类业务需求，以及为什么「单一玻璃面板」还没有出现。

---

*了解 Kubernetes 原生的流量管理如何与 SD-WAN 集成，以在分布式集群之间提供一致的安全性、可观测性与性能。*

## 分布式 Kubernetes 网络的挑战

现代企业正在快速采用分布式架构，以满足对性能、韧性与全球覆盖不断增长的需求。这一转变由一批要求分布式基础设施的新兴负载驱动：跨 GPU 集群分布的 AI/ML 模型训练、处理 IoT 数据流的实时边缘分析，以及需要在本地工作负载、数据中心、云厂商与边缘位置之间无缝连接的全球企业运营。

如今，企业越来越难以在保持对这套分布式基础设施的可见性的同时，确保安全、可靠且高性能的全球连接。当应用穿越多个网络边界时，如何维持一致的端到端策略？当延迟敏感的关键应用可能运行在任何地方时，如何为它优化性能？又如何在这样复杂的多集群、多云格局中获得对应用通信的清晰可见性？

这正是现代集成式网络方案变得不可或缺的地方——它既要理解 Kubernetes 的细节，也要满足广域连接的要求。让我们探讨一个方案：无论 Kubernetes 集群位于何处，都能无缝桥接，同时智能地管理底层网络路径。这样的集成方案解决了几个关键业务需求：

- **统一的安全姿态**：从广域网一直到单个微服务，策略执行保持一致。
- **优化的性能**：智能流量路由，能根据实时状况与应用需求自适应。
- **全局可见性**：覆盖网络栈所有层的端到端可观测性。

本文讨论如何把 [Cilium](https://cilium.io/) 与软件定义广域网（SD-WAN）fabric 互联，把 Kubernetes 原生的流量管理与安全策略延伸到下层网络互联中。你会看到这种集成如何简化运维，同时提供现代分布式负载所需的性能与安全。

## 走向智能网络织物

想象一个部署在全球数十个位置的分布式服务。延迟敏感的微服务部署在边缘，关键工作负载跑在本地以保护数据，弹性服务则利用公有云的伸缩能力。这些组件必须不断跨集群边界通信：IoT 数据流汇向集中管理，客户数据跨区域复制以满足数据主权合规，实时分析横跨多个站点。

## 用 Cilium 桥接 Kubernetes 与 SD-WAN

这就是 **Cilium**——一个通用网络层，跨云、数据中心与边缘位置连接 Kubernetes 工作负载、虚拟机与物理服务器。只需把一个服务标记为「global」，Cilium 就会确保它在整个分布式多集群基础设施中可用（图 1）。但即便是单集群的 Kubernetes 部署，也可能受益于智能的 WAN 互联——当同一个集群的不同节点与物理服务器分布在多个地理位置时就是如此（图 2）。无论服务运行在哪个位置，Cilium 都会在整个部署范围内智能地路由并均衡负载。

然而仍有一个关键缺口：如何控制流量穿越底层网络互联的方式。现代广域 SDN——例如**现代 SD-WAN 实现（如 Cisco Catalyst SD-WAN）**——很容易提供这些服务所需的智能互联，通过带流量区分的站点间 SD-WAN 隧道给出性能保障。遗憾的是，目前以 Kubernetes 原生的方式利用这些能力仍然是个挑战。

> *图 1：多集群场景——一条 SD-WAN 连接多个 Kubernetes 集群。*
>
> *图 2：单集群场景——SD-WAN fabric 互联同一个 Kubernetes 集群中地理分散的节点。*

我们建议借助 Kubernetes operator 这一概念来弥合这道鸿沟。operator 持续监视 Kubernetes API，把服务需求翻译成 SD-WAN 策略，根据你声明的意图自动把跨集群流量映射到合适的网络路径。你只需给 Kubernetes 的 service manifest 加注解，剩下的交给 operator。本指南中我们使用一个极简的 [SD-WAN operator](https://github.com/l7mp/sdwan-operator)。其他 SD-WAN operator（例如 Cisco Catalyst SD-WAN Operator）提供的 Kubernetes 集成程度各不相同。

{{< figure src="/images/posts/cncf/1334-connecting-distributed-kubernetes-with-cilium-and-sd-wan-building-an-intelligent-network-fabric/01-topology.svg"
    caption="单集群跨站点场景：Cilium 在节点边界把 pod-to-pod 流量交给 SD-WAN fabric，由后者按隧道承载；业务服务与 best-effort 服务从此走上两条不同的路径。" >}}

> 💡 **译注**：为什么必须强调 Cilium 的 **Native Routing Mode**？在隧道模式（VXLAN/Geneve）下，pod-to-pod 流量被打包进节点间的 overlay 封装里，SD-WAN 设备只能看到 node IP 与封装后的头部，看不到真实的 Pod 五元组。而 Native Routing 让 Pod IP 在底层网络里直接可路由，SD-WAN 才能按「源/目的 Pod IP + 端口」做流量识别与分流——文末提到的「流量识别」能力完全建立在这个前提上。换句话说，这套方案把「可见性」和「可策略化」两件事绑在了同一个部署决策里。

## Kubernetes operator 的角色

需要为业务关键的全球服务保障性能？一条服务注解就能把流量引到专属的 SD-WAN 隧道，绕开拥塞与瓶颈。需要对敏感数据流加密？另一条注解即可确保集群之间走防篡改的路径。总体而言，这样的智能云 SD-WAN 互联会提供以下能力：

- 把服务映射到特定的 SD-WAN 隧道以优化路由（见下文）。
- 跨站点与节点提供端到端的服务等级目标（SLO）。
- 实现全面监控，跟踪整个网络中的服务健康与性能。
- 在互联层启用选择性流量检查或阻断，以增强安全与合规。
- 在分布式多租户负载中隔离租户的跨集群流量。

Kubernetes operator 可以把这些能力以及更多能力带入 Kubernetes 生态，同时保持云原生团队期望的声明式、GitOps 友好的方式。

## 用 Cilium 与 Cisco Catalyst SD-WAN 执行流量策略

在本指南中，我们演示 operator 如何借助 **Cilium** 与 **Cisco Catalyst SD-WAN** 为 Kubernetes 服务执行细粒度流量策略。这套设置确保业务关键服务获得安全、带优先级的路径，同时让 best-effort 流量使用默认路径。

我们假定 **集群/节点之间的 SD-WAN 连通性已经建立**，即 SD-WAN 互联了所有 Kubernetes 部署站点（节点/集群），并在 WAN 上无缝路由 pod-to-pod 流量。我们还假定 **Cilium 配置为 Native Routing 模式**，这样我们才能完整看到在 SD-WAN 中往返于集群/节点之间的流量。

安装完成后，SD-WAN [operator](https://github.com/l7mp/sdwan-operator) 会根据你的 Kubernetes 服务配置自动生成 SD-WAN 策略。这种无缝集成确保网络策略能随 Kubernetes 环境的演进而动态调整。

为便于说明，我们看一个演示环境（见图 3），其中包含：

- 一个 Kubernetes 集群，按「单集群场景」（图 2）部署了两个节点。
- 节点之间通过 Cilium 互联，运行在两条不同的 SD-WAN 隧道之上。

在这套设置中，随着你定义或更新 Kubernetes 服务，operator 会自动编排底层 SD-WAN fabric，为你的工作负载执行相应的连通性与安全策略。

> *图 3：一个简化的演示设置——单集群 Kubernetes，两个节点通过 Cilium 与现代 SD-WAN 实现（如 Cisco Catalyst SD-WAN）互联。注意：这一模式可无缝扩展到多集群部署。*

## 端到端策略执行示例

在集群内，我们将部署两个服务，各自有不同的连通性与安全要求：

- **Best-effort 服务**：面向非敏感工作负载设计，使用标准网络连通性。适用于 best-effort 交付已足够、且没有严格安全或性能要求的应用。
- **业务服务**：负责处理业务关键流量，需要可靠的性能。为维持严格的服务等级，业务服务的所有流量必须**只**经由专属的 **Business WAN**（`bizinternet`）SD-WAN 隧道传输。这种做法确保网络性能优化，并与通用流量强隔离——让关键通信保持安全、不中断。

通过针对每个服务的独特需求定制网络策略，我们既为日常负载取得运维效率，也为敏感业务数据提供稳固保护。

默认情况下，所有跨越集群边界的流量都走默认隧道。要确保业务服务使用 Business WAN，我们只需给对应的 Kubernetes Service 添加一条注解。

它是怎么工作的？SD-WAN operator 监视 Service 对象，从业务服务的 Pod 中提取端点 **IP/端口**，并动态编排 SD-WAN 以执行业务隧道策略（见图 4）。

> *图 4：SD-WAN operator 读取的 Kubernetes 对象，用于为业务服务实例化 SD-WAN 规则。*

{{< figure src="/images/posts/cncf/1334-connecting-distributed-kubernetes-with-cilium-and-sd-wan-building-an-intelligent-network-fabric/02-operator.svg"
    caption="翻译链路：Service 上的注解被 operator 解析为端点三元组，再变成 SD-WAN 侧的隧道选择与流量识别规则；开发者全程不需要懂 SD-WAN。" >}}

## 未来方向：可观测性与 SLO 感知

与此同时，图 5 展示了 SD-WAN operator 生成的 SD-WAN 配置。该配置凸显了两个关键点：

- **业务 WAN 隧道执行**：所有发往业务服务 Pod 的流量都被严格路由到专属的 `bizinternet` SD-WAN 隧道。这确保业务关键流量在穿越网络时获得优化性能。
- **流量识别**：SD-WAN 通过检查服务端点的源与目的 IP 地址及端口，动态识别业务服务流量。这种细粒度检测让策略执行更精确，确保只有预期的流量被路由到安全的业务隧道。

两者结合，为 Kubernetes 集群内部与跨集群的服务级流量提供了稳固的安全性与细粒度控制。

> *图 5：operator 下发的 SD-WAN 配置*

## 结论

通过使用 Kubernetes operator，可以把 Cilium 与现代 SD-WAN 实现（如 Cisco Catalyst SD-WAN）整合到单一的端到端框架中，在可控的安全与性能下智能连接分布式工作负载。关键要点：

- **注解驱动的端到端策略**：Kubernetes 服务注解简化了策略定义，让开发者无需具备 SD-WAN 专业知识即可声明意图。
- **自动化的 SD-WAN 编排**：SD-WAN operator 桥接 Kubernetes 与 SD-WAN，把服务配置实时翻译成网络策略。
- **安全的多租户**：关键服务被隔离在专属隧道中，同时 best-effort 流量共享默认隧道，在安全与成本之间取得平衡。

不过，这个演示 operator 只展示了第一步，提供了最基础的智能连通能力。后续工作包括探索端到端可观测性、监控与追踪工具。目前，[Hubble](https://github.com/cilium/hubble) 为 Cilium 提供可观测性层，可以从 Kubernetes 视角展示流量；[Cisco Catalyst SD-WAN Manager](https://www.cisco.com/site/us/en/products/networking/wan/vmanage/index.html) 与 [Cisco Catalyst SD-WAN Analytics](https://www.cisco.com/site/us/en/solutions/networking/sdwan/analytics/index.html) 提供扩展的网络可观测性与可见性，但缺的那一块是单一玻璃面板。此外，未来工作还可以考虑把 SD-WAN 的 SLO 暴露给 Kubernetes，以实现自动的服务映射，并把该框架扩展到新的用例。

## 了解更多

欢迎通过下面的联系方式与作者交流。访问 [cilium.io](http://cilium.io) 了解更多关于 Cilium 的信息。Cisco Catalyst SD-WAN 的更多细节见：
<https://www.cisco.com/site/us/en/solutions/networking/sdwan/catalyst/index.html>

Cilium 与 Cisco Catalyst SD-WAN 的创建团队也在招人！职位列表见 <https://jobs.cisco.com/jobs/SearchJobs/sdwan> 或 <https://jobs.cisco.com/jobs/SearchJobs/isovalent>。

***作者：***

Gábor Rétvári

- Twitter: @littleredspam
- LinkedIn: <https://www.linkedin.com/in/GaborRetvari/>

Tamás Lévai

- E-mail: [levait@tmit.bme.hu](mailto:levait@tmit.bme.hu)
- LinkedIn: <https://www.linkedin.com/in/tamaslevai/>

---

## 总结

- **这套方案真正的创新点是「位置」而非「能力」。** 隧道选择、性能保障、加密，SD-WAN 本来就能做；operator 的价值是把这些能力的决策点从网络控制台搬进了 `Service` 的 annotation，从而让 Kubernetes 的声明式模型覆盖到集群之外。
- **两个前提不能省：** 站点间 SD-WAN 必须已连通，且 Cilium 必须跑 Native Routing。前者决定 operator 有没有可编排的对象，后者决定 SD-WAN 能不能看见 Pod 级流量——少一个，方案就退化成普通的 WAN 路由。
- **安全与成本通过「隧道分层」同时拿到。** 关键业务独占 `bizinternet`，其余共享 default，既做了隔离又没有为所有流量付专线成本，这对多租户场景尤其划算。
- **可观测性仍是未完成项。** Hubble 懂 Kubernetes 不懂 WAN，SD-WAN Manager/Analytics 懂 WAN 不懂 Kubernetes，两边各自有数据但没有统一视图；这既是缺口，也是下一步的研究方向。
- **适用范围：** 节点跨地域的单集群（图 2）与多集群（图 1）都适用，标注是同一套机制。如果你的集群全在一个机房内，引入 SD-WAN 层只会增加复杂度，收益有限。