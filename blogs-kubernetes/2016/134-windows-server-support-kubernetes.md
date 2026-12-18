# Windows Server 支持来到 Kubernetes

> 原文标题：Windows Server Support Comes to Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/12/windows-server-support-kubernetes/
> 发布日期：2016-12-21
> 原文作者：Michael Michael（Apprenda）

---

## 核心要点

- Kubernetes 1.5 首次支持 Windows Server 2016 与 Windows 容器，处于 public preview / alpha 阶段，由 Windows SIG 牵头，Apprenda、Google、Red Hat、Microsoft 共同参与。
- 最大意义是覆盖企业主流工作负载：超过 80% 的企业应用跑在 Linux 上的 Java 或 Windows 上的 .NET 上，此前这类应用无法跨 Linux 与 Windows 统一编排。
- 同时支持两种 Windows 容器：Windows Server Containers（共享内核，类似 Linux 上的 Docker 容器）与 Hyper-V Containers（独立内核、隔离更强、可直接分配内存，比虚机轻量）。
- 已可用：Pod、Service、Label 等多数 Kubernetes 构造；尚不可用：同一 Pod 内 Windows 容器之间不能通过 localhost 通信、DNS 未完全实现、容器内不支持 UDP。
- 差距根源在网络命名空间：Linux 容器可靠共享网络栈，Windows 侧暂时做不到，这也是后续 Networking 方向的重点投入。
- 路线图聚焦三块：Networking（容器模式网络与原生 overlay）、OOBE（部署与诊断，支持 Azure/AWS/GCP）、Runtime Operations（借 CRI 做监控接口）。

## 导读

这篇是 Kubernetes 1.5 引入 Windows Server 支持的公告，但它的价值不在功能清单，而在把「哪些能用、哪些不能」讲清楚了。文章先说明为什么值得做：企业应用绝大多数是 Linux 上的 Java 或 Windows 上的 .NET，只支持一半等于不支持。然后列出四项能力（跨平台应用、两种容器类型、应用生态扩展、异构数据中心），接着用一组问答划出 alpha 阶段的真实边界——localhost 不通、DNS 不全、UDP 不支持，这些都会直接影响应用设计。最后给出 SIG 的路线图与上手方式。读完你能判断：现有 Linux 侧的应用清单里，哪一部分可以在 2016 年底这个版本上试着搬到 Windows 节点。

---

***编者按：**本文是关于 Kubernetes 1.5 新特性的[系列深度文章](https://kubernetes.io/blog/2016/12/five-days-of-kubernetes-1-5/)之一。*

延续「给用户选择」这一主题，[Kubernetes 1.5 发布](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/)包含了对 Windows Server 的支持。鉴于超过 [80%](http://www.gartner.com/document/3446217) 的企业应用运行在 Linux 上的 Java 或 Windows 上的 .NET 上，Kubernetes 正在预览一些能把触达范围扩展到绝大多数企业工作负载的能力。

新的 Kubernetes Windows Server 2016 与 Windows Container 支持以 public preview 形式包含以下特性：

- **容器化的跨平台应用** —— 用 Go、.NET Core 这类操作系统中立语言开发的应用，以前无法在 Linux 与 Windows 之间被统一编排。现在，随着 Kubernetes 对 Windows Server 2016 的支持，这类应用可以同时部署在 Windows Server 和 Linux 上，把操作系统运行时的选择权交给开发者。客户对这项能力已经期待了将近二十年。
- **同时支持 Windows Server Containers 与 Hyper-V Containers** —— Windows Server 2016 中有两种容器。Windows Containers 类似 Linux 上的 Docker 容器，使用内核共享。另一种叫 Hyper-V Containers，比虚拟机更轻量，同时提供更强的隔离、自己的一份内核副本以及直接的内存分配。Kubernetes 可以编排这两种容器。
- **扩展应用生态** —— 在 Kubernetes 中引入 Windows Server 支持的关键驱动之一，是扩展 Kubernetes 所支持的应用生态：IIS、.NET、Windows Services、ASP.NET、.NET Core 等应用类型现在都可以被 Kubernetes 编排，运行在 Windows Server 上的容器里。
- **覆盖异构数据中心** —— 组织已经在用 Kubernetes 在 Global 2000 与 Fortune 500 企业中托管数以万计的应用实例。这将让他们能把 Kubernetes 扩展到 Windows Server 的庞大存量上。

把 Windows Server 带入 Kubernetes 的过程是一次真正的多厂商协作，由 [Windows 特别兴趣小组（SIG）](https://github.com/kubernetes/community/blob/master/sig-windows/README.md)推动——Apprenda、Google、Red Hat 和 Microsoft 都参与其中。谈到社区把 Kubernetes 带到 Windows Server 的努力，Microsoft 首席项目经理 Taylor Brown 表示：「这项新的 Kubernetes 社区工作进一步拓展了主流编排器对 Windows Server 容器的支持选项，强化了 Microsoft 对 Windows 与 Linux 两个生态提供选择与灵活性的承诺。」

**当前使用指引**

**Windows Server 支持应该用在哪里？**
目前组织应该开始测试 Kubernetes on Windows Server 并给出反馈。多数组织需要数月时间来搭建经过加固的生产环境，而 GA 应该在 Kubernetes 接下来的几个版本中到来。

**什么能用？**
多数 Kubernetes 构造，例如 Pod、Service、Label 等，都能配合 Windows Containers 工作。

**什么还不能用？**

- Pod 抽象不一样，原因在网络命名空间。净结果是：同一个 Pod 里的 Windows 容器无法通过 localhost 互相通信。Linux 容器可以通过把它们放进同一个网络命名空间来共享网络栈。
- DNS 能力没有完整实现
- 容器内不支持 UDP

**什么时候能用于所有生产工作负载（GA）？**
目标是完善网络以及其他需要改进的领域，在接下来几个版本中为 Kubernetes 用户提供可用于生产的 Windows Server 2016 支持——包括 Windows Nano Server 与 Windows Server Core 两种安装选项。

**技术演示**

**路线图**

对基于 Windows Server 的容器的支持在 Kubernetes 1.5 中处于 alpha 发布状态，但社区并没有止步于此。客户希望对整个技术组合都能获得企业级加固的容器调度与管理，这就必须包含 Linux 与 Windows Server 在生产环境中功能完全对等。[Windows Server SIG](https://github.com/kubernetes/community/blob/master/sig-windows/README.md) 将在 Kubernetes 接下来的一到两个版本内，通过几个关键投入领域交付这种对等性：

- **Networking** —— SIG 将继续与 Microsoft 并肩工作，增强 Windows Server Containers 的网络骨干，特别是点亮容器模式网络（container mode networking）以及对容器端点（container endpoint）的原生网络 overlay 支持。
- **OOBE** —— 改进 Windows Server 节点的安装、部署与诊断，包括支持部署到任意云（Azure、AWS、GCP）。
- **Runtime Operations** —— SIG 将在定义 Container Runtime Interface（CRI）的监控接口方面发挥关键作用，并利用它为基于 Windows Server 的容器提供深入洞察与监控。

**开始使用**

要在 Windows Server 2016 上开始使用 Kubernetes，请参阅 [GitHub 指南](https://kubernetes.io/docs/getting-started-guides/windows/) 了解详情。
如果你想帮助推进 Windows Server 支持，请联系 [Windows Server SIG](https://github.com/kubernetes/community/blob/master/sig-windows/README.md)，或者直接在 [GitHub](https://github.com/michmike) 上联系 SIG 负责人 Michael Michael。

> 💡 **译注**：为什么「同一 Pod 内不能走 localhost」是 alpha 阶段最要命的一条限制？Linux 上的常见模式是主容器加 sidecar，二者通过 `127.0.0.1` 交换数据，例如日志转发或 envoy 代理。这个模式依赖「同 Pod 共享 network namespace」，而 Windows 的容器网络栈当时还做不到这一点，于是所有依赖 localhost 的 sidecar 模式在 Windows 节点上都得改写。这也解释了为什么 SIG 把 Networking 列在路线图第一位：不是锦上添花，而是把 Linux 侧已有的一大批部署形态解锁出来。

---

## 总结

- 这次发布的意义在覆盖面而非成熟度：它把 Kubernetes 的可寻址范围从「Linux 工作负载」扩展到「企业现有应用的大多数」。
- alpha 的边界很具体，其中 UDP 与 localhost 两项会直接排除掉相当一部分现有架构（尤其 sidecar 模式），选型时必须先自查。
- Hyper-V Containers 提供的内核隔离是企业场景的关键卖点——共享内核的容器在很多合规要求下过不了。
- 多厂商协作（Apprenda、Google、Red Hat、Microsoft）说明这不是单个云厂商的适配，而是跨平台可移植性的战略选择。
- 后续要看三件事：容器网络模式落地、CRI 监控接口对 Windows 的支持程度、以及安装部署体验是否能拉平到 Linux 的水平。
- 一句话：这是跨操作系统编排的开端，可用但不宜生产，先拿非关键工作负载验证。
