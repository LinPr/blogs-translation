# Istio 为所有工作负载提供全局可用性——传统应用、agentic 应用以及更多

> 原文标题：Istio Enables Global Availability for All Workloads — Traditional, Agentic and Beyond
> 原文链接：https://www.cncf.io/blog/2026/11/10/istio-enables-global-availability-for-all-workloads-traditional-agentic-and-beyond/
> 发布日期：2026-11-10

---

## 核心要点

- Istio Ambient Multi-Network 正式 GA：可在横跨不同网络、地域与云的数十个 Kubernetes 集群之间运行 active-active 工作负载。
- 新增 sidecar 到 Ambient 的迁移支持，存量用户可以逐批迁移而不是重建。
- 按项目自报数据，Ambient 模式相比 sidecar 架构可提升 **60% 以上**资源利用率、降低 **75%** 延迟。
- 新的 Traffic Extension API 允许用 Lua 与 WebAssembly（Wasm）改写、重定向、过滤流量，无需深入 Envoy 内部实现。
- 上述更新在 KubeCon + CloudNativeCon North America 2026 上发布，Istio 展位为 P-6B。

## 导读

这篇是 KubeCon NA 2026 上的项目进展通报，篇幅很短，但三条更新各自解决一个具体的落地障碍：多集群的 active-active 以前是"能配但要专家"，现在进了 GA；Ambient 性能数据好看但迁移成本高，于是补了迁移路径；流量定制一直要写 Envoy filter，现在下沉到 Lua/Wasm。60% 和 75% 这两个数字来自项目自报，读的时候要记住口径——它们不是第三方基准测试。真正值得关注的是迁移支持，它决定了这些收益能不能落到已经在用 sidecar 的存量集群上。

---

AI agent 与传统云原生应用并存的部署正在增多，跨各类工作负载保障并管理网络流量也变得更复杂。平台运维者需要一致的安全、可见性与控制能力，同时不想引入额外的运维开销。Istio 正在朝这些需求演进，为运行在跨集群、跨云和跨运行时环境中的工作负载提供统一的网络基础。

在 KubeCon + CloudNativeCon North America 2026 上，Istio 重点展示了四项能力，以强化它作为安全、可扩展服务网格的角色：**Ambient Multi-Network 正式 GA（General Availability）、sidecar 到 Ambient 的迁移支持，以及 Traffic Extension API。**（原文称"四项"，但只列出这三项。）这些进展共同让组织更容易保护工作负载、提升韧性，并大规模采用 Istio Ambient 模式。

## 用 Istio Ambient Multi-Network GA 实现全局可用性

应用正在跨地域和云厂商扩张，因此维持可用性与一致的安全策略变得至关重要。

随着 [**Istio Ambient Multi-Network**](https://istio.io/latest/docs/ambient/install/multicluster/) **现已正式 GA**，平台运维者可以在横跨不同网络、地域和云的数十个 Kubernetes 集群上部署有韧性的 active-active 工作负载。

这一能力让组织能够在地理上分散工作负载，同时保持一致的服务连通性与流量管理。对全球化运营的企业来说，Multi-Network 支持有助于提升应用韧性，并在"工作负载跑在哪里"上提供更大灵活性。

## 简化从 sidecar 到 Ambient 的过渡

对已经在使用 Istio 传统 sidecar 架构的组织来说，采用 Ambient 模式现在更容易了。

新增的 [**sidecar 到 Ambient 迁移支持**](https://istio.io/latest/docs/ambient/migrate/)为存量用户提供了一条不必推倒重来的过渡路径。

Ambient 模式把服务网格功能从单个应用 Pod 中剥离出来，减少了对 sidecar 代理的部署与管理需求。根据项目自报的性能改进，这一架构可以带来 **60% 以上**的资源利用率提升和 **75%** 的延迟降低。

> 💡 **译注**：Ambient 模式为什么能同时省资源又降延迟？关键在"每节点一个"而不是"每 Pod 一个"。sidecar 模式下，一个节点上跑 50 个 Pod 就有 50 个 Envoy，每个都要吃内存、每个都要在内核与用户态之间多走一跳；Ambient 把 L4 能力下沉到节点级的 ztunnel（一个节点一个），只有真正需要 L7 策略的 Pod 才由 waypoint proxy 处理。少掉的既是内存和 CPU，也是数据路径上的跳数——所以延迟下降是架构结出来的果，不是调优参数的结果。要注意 60%/75% 是项目自报，测试口径（网格规模、流量形态、是否启用 waypoint）会影响结论。

对平台团队来说，这些效率提升意味着更低的基础设施开销、更简化的运维，以及把服务网格推广到更多工作负载的机会。

## 在不增加复杂度的前提下扩展流量管理

不同应用的网络需求各不相同，尤其是当组织引入新的 AI 驱动服务与架构时。

Istio 新的 **Traffic Extension API** 为运维者提供了一种简洁的方式来定制流量在其环境中的流转。借助 Lua 和 WebAssembly（Wasm），团队可以修改、重定向和过滤流量，而无需深入了解 Envoy 的内部实现。

{{< figure src="/images/posts/cncf/1658-istio-enables-global-availability-for-all-workloads-traditional-agentic-and-beyond/01-ambient-dataplane.svg"
    caption="Ambient 与 sidecar 两种数据面的请求路径差异：sidecar 模式下每个 Pod 各带一个 Envoy，请求要逐跳经过；Ambient 模式下 L4 由节点级 ztunnel 处理，只有需要 L7 策略的流量才绕经 waypoint proxy。" >}}

这让高级流量定制更易获得，同时让组织能够应对应用特有的网络需求。

了解更多关于 [Traffic Extension API](https://istio.io/latest/blog/2026/traffic-extension-api/) 的信息。

## 为下一步构建安全的网络基础

从全球分布的应用到沙箱化的 AI agent，Istio 持续拓展服务网格技术的可能性边界。这些最新能力表明，Ambient 模式既能简化运维，又能交付生产环境所需的安全性、效率与灵活性。

在 KubeCon + CloudNativeCon North America 2026 期间，欢迎到 **Booth P-6B** 找 Istio 社区打个招呼。你可以访问 [istio.io](http://istio.io) 了解更多项目信息。

---

## 总结

- **Multi-Network GA 是"多集群 active-active 可以当产品用"的信号。** 此前多集群配置属于专家向操作，GA 意味着 API 与行为趋于稳定，跨网络、地域、云的数十个集群可以按同一套策略运行。
- **迁移支持比性能数字更重要。** 存量 sidecar 集群才是主体，能否逐批迁移决定了 Ambient 的收益能不能真正兑现；这条路径让"部分工作负载先迁"成为可行策略。
- **60%/75% 的收益来自架构而非调优。** 省掉的是每 Pod 一个 Envoy 的内存与一跳延迟；但因为取自项目自报数据，评估时仍应结合自己的网格规模与是否启用 waypoint 做验证。
- **Traffic Extension API 降低了定制门槛。** 用 Lua/Wasm 表达改写、重定向、过滤逻辑，不必读 Envoy 源码；代价是引入了新的可编程层，需要纳入版本管理与测试。
- **共同指向同一个目标：** 让传统应用与 agentic 工作负载共用一套网络安全与流量模型，而不是为 AI 服务另起一套栈。
