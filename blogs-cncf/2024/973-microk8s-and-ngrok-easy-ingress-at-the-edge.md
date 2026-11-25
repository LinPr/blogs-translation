# MicroK8s 与 ngrok：让边缘入口变简单

> 原文标题：MicroK8s and ngrok: easy ingress at the edge
> 原文链接：https://www.cncf.io/blog/2024/10/16/microk8s-and-ngrok-easy-ingress-at-the-edge/
> 发布日期：2024-10-16

---

## 核心要点

- MicroK8s 是 Canonical 的轻量级 Kubernetes 发行版，**最快 60 秒**可用，最低 **540MB** 内存即可运行，跑真实负载建议 **4GB** 内存。
- 内存占用低不等于功能少：MicroK8s 支持 GPU 直通、自动 HA 配置，以及 **strict confinement** 带来的额外工作负载隔离。
- ngrok 用「轻量 agent + 全球网络」替代了反向代理、API 网关、防火墙、全局负载均衡四类分散设施。
- ngrok 的 **Kubernetes Operator** 同时实现了传统 **Ingress Controller** 与 **Gateway API**，因此能直接接管集群内工作负载的南北向入口。
- 边缘场景的核心痛点不是算力而是**入口与连通性**：设备侧往往没有公网 IP、不能改对端网络配置，ngrok 用出站隧道绕开了这两个约束。
- 两者分工清晰：MicroK8s 承担计算（含 AI 推理、数据分析），ngrok 只负责访问管理，并可提供多 POP、自动故障切换与安全策略。

## 导读

边缘计算的尴尬之处在于：设备侧往往拿不到公网 IP，也没法要求运营商或合作方改防火墙，于是「把服务暴露出去」这件在云上很简单的事变成了项目瓶颈。这篇文章把两个 CNCF 生态里的组件摆在一起看——MicroK8s 负责在低资源设备上跑 Kubernetes，ngrok 负责用一条出站隧道把入口收敛成标准通道。作者 Mike Coleman 既讲了各自的能力边界，也把边缘计算的典型痛点（网络抖动、延迟、硬件碎片化、数据隐私）逐条对到了这两个工具的对应特性上。读完你能判断：什么情况下这套组合够用，什么情况下它只是把问题后移了。

---

MicroK8s 是一个轻量、高效、易用的 Kubernetes 发行版，帮助用户部署和管理容器化应用。而 ngrok 提供一个安全、可扩展的通用网关，无论工作负载托管在哪里，都能安全地访问它们。

MicroK8s 和 ngrok 在边缘计算领域都很出色。本文讨论如何借助 MicroK8s 搭配 ngrok 来简化并加速边缘计算场景。

## MicroK8s 是什么？

MicroK8s 是 Canonical 出品的轻量 Kubernetes 发行版。MicroK8s 的[安装极其简单](https://microk8s.io/docs/getting-started)，按文档说法最快只要 60 秒就能跑起来。此外它针对低资源环境做了优化，最低只需 540MB 内存；不过要跑真实工作负载，建议 4GB 内存。由于额外开销小，MicroK8s 特别适合运行在边缘计算设备上，包括 POS 系统、控制器和轻量硬件。

尽管能在低资源环境中运行，MicroK8s 依然是一个功能完整的 Kubernetes 发行版。它提供了多项高级特性，例如 GPU 支持、自动化的 HA 配置，以及通过严格限制（strict confinement）在工作负载与其底层资源之间提供额外的隔离。

> 💡 **译注**：这里说的「strict confinement」来自 MicroK8s 默认使用的 snap 打包方式。相比普通二进制安装，snap 的 strict 模式把进程限制在受限的沙箱里（受 AppArmor/seccomp 约束、只能读写自己的目录），代价是某些需要访问宿主机路径或设备的插件必须显式申请 `classic` 权限或额外接口。理解这一点很重要：边缘设备通常是「一台机器跑多个职责」，隔离强度往往比云上更关键，但一旦需要挂载 GPU 驱动或宿主网络，就得先确认 snap 接口是否放行。

## ngrok 是什么？

ngrok 是一个统一的入口平台，可以为运行在各类基础设施上的工作负载提供访问能力。通过把轻量 agent 与强大的全球网络结合起来，ngrok 让把工作负载上线变得非常简单，无论是 API、服务、设备还是应用。用 ngrok，你得到的单一平台可以替代多个彼此割裂的服务，包括反向代理、API 网关、防火墙和全局负载均衡器。

通过把网络访问自动化、标准化，ngrok 简化了为边缘计算工作负载提供边缘访问的过程。针对 MicroK8s，ngrok 提供了一个 [Kubernetes operator](https://ngrok.com/use-cases/kubernetes-operator)，可以为集群内的工作负载提供访问能力。ngrok Kubernetes operator 同时提供传统的 [ingress controller](https://ngrok.com/docs/using-ngrok-with/k8s/) 和一个 [Gateway API](https://ngrok.com/blog-post/introducing-support-for-kubernetes-gateway-api-in-ngrok-kubernetes-operator) 实现。

MicroK8s 与 ngrok 是托管和访问边缘工作负载的强大组合，但究竟是什么让这些工作负载难以管理？

下图是这套组合的入口链路——关键在于**方向是反的**：不是让外部连进设备，而是设备主动向全球网络建立隧道。

{{< figure src="/images/posts/cncf/973-microk8s-and-ngrok-easy-ingress-at-the-edge/01-edge-ingress.svg"
    caption="客户端只和 ngrok 全球网络握手；集群内的 ngrok agent 主动向全球网络建立出站隧道，再由 operator 把 Ingress / Gateway API 资源翻译成路由规则。" >}}

## MicroK8s 与 ngrok 如何帮助边缘计算？

边缘计算带来若干挑战，包括管理和编排分布式基础设施、确保安全与数据隐私，以及应对网络连通性和延迟的波动。此外，边缘计算环境往往需要专用硬件和软件，成本高且难以维护。进一步说，边缘应用要求低延迟处理和实时决策，因此优化性能、最小化停机至关重要。同时，边缘生态高度碎片化，技术与标准各异，互操作性成为显著难题。最后，边缘计算还带来数据管理方面的顾虑，包括数据处理、存储与分析，这些都必须解决才能释放边缘计算的全部潜力。

如前面提到的，MicroK8s 是一个功能完整、轻量的 Kubernetes 发行版。这一组合让 MicroK8s 既能跑在边缘设备上，又能承载 AI 推理、数据分析这类密集负载。把 MicroK8s 部署在边缘，可以大幅降低延迟。另一个好处是减少不必要的数据流动，这本身又贡献了额外的安全层次。

由 MicroK8s 承担处理职责之后，ngrok 就可以专注于管理对运行中工作负载的访问。在传统环境中，是一堆杂乱拼凑的硬件和软件在提供对工作负载的访问，这给部署、访问管理与安全带来了大量摩擦。

ngrok 提供一个标准化平台，消除了为边缘工作负载提供访问的复杂度。ngrok 把连接到承载 IoT 设备的外部网络这件事标准化，无需合作方配合，也无需改动他们的网络配置。ngrok 在做到这些的同时还能适配任意操作系统或平台。此外 ngrok 支持安全策略，以满足必要的安全合规要求。最后，ngrok 的全球网络通过多个接入点（point of presence）加自动故障切换，帮助抵御网络故障。

## 用 MicroK8s 和 ngrok 还能做什么？

除边缘计算之外，MicroK8s、ngrok 以及 ngrok Kubernetes Operator 还可以组合起来支撑其他场景，包括：

- 为远程团队提供对开发服务的安全访问
- 为云原生应用提供可扩展且安全的 API 网关
- 出于测试和调试目的安全地暴露服务

归根结底，部署和管理边缘计算工作负载可能很困难。但借助 ngrok、我们的 Kubernetes Operator 以及 MicroK8s，这些问题可以被大幅减轻。上手很简单：ngrok 有相当宽松的免费额度（[在此注册](https://dashboard.ngrok.com/signup)！），你也可以按照我们的 [ngrok 与 MicroK8s 集成指南](https://ngrok.com/docs/integrations/microk8s/k8s/)今天就动手。

---

## 总结

- **MicroK8s 的卖点是「低开销 + 完整功能」**：540MB 起步、60 秒可跑，同时保留 GPU、HA、严格隔离这些通常只在大集群上谈的能力。
- **ngrok 的定位是收敛入口**，把反向代理、API 网关、防火墙、全局 LB 四件事合到一个平台；operator 让它以 Kubernetes 原生方式工作，Ingress 与 Gateway API 双支持。
- **边缘入口的真问题是「没有入向通道」**：设备藏在 NAT 后面、对端网络不可改，所以出站隧道是唯一可行路径，这也是为什么方案里 agent 主动外连而不是等外部连接。
- **分工边界要划清**：MicroK8s 管计算与调度，ngrok 管访问与策略；把入口职责塞回集群自己（比如手搓反向代理）等于把运维负担留在资源最紧张的地方。
- **适用边界**：这套组合适合「设备可出网、但不能被入向访问」的场景；如果监管要求数据不出场、或者网络完全隔离，出站隧道同样用不了。
- 一句话概括：边缘计算难的不是跑起来，而是被安全地访问到——MicroK8s 解决前者，ngrok 解决后者。
