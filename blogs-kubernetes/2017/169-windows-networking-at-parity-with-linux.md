# 面向 Kubernetes 的 Windows 网络能力追平 Linux

> 原文标题：Windows Networking at Parity with Linux for Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/09/windows-networking-at-parity-with-linux/
> 发布日期：2017-09-08
> 原文作者：Jason Messer（Microsoft）

---

## 核心要点

- 每个 Pod 的容器端点数从两个收敛为一个，NAT 直接在容器端点上完成，内外流量共用同一条路径。
- 节点上的负载均衡从用户态代理改为 Windows 内核态的 VFP 实现，`kube-proxy` 的 iptables 代理模式在 Windows 上真正可用。
- 新增 `l2bridge` 网络驱动：进出容器流量统一重写为宿主 MAC，上游交换机只需学到一条 MAC 记录。
- CNI 与 IPAM 插件补齐，Windows 节点可以按 Linux 的同一套 CNI 模型部署，不再需要自定义资源模板。
- 单个 Pod 内多个 Windows Server 容器（非 Hyper-V 隔离）现在共享网络命名空间，可通过 `localhost` 互通。
- 相关 kubelet / kube-proxy / CNI PR 目标是在 Kubernetes v1.8 中主线化，配套平台能力落在 Windows Server 1709。

## 导读

Windows 容器长期被视为 Kubernetes 里的「二等公民」：每个 Pod 要两个端点、负载均衡只有用户态实现、CNI 插件缺失。这篇文章来自微软 Windows Core Networking 团队，讲的是 2017 年 4 月到 9 月之间这些短板如何被逐项补齐。读懂两条技术主线——**NAT 下沉到容器端点**与**MAC 地址在宿主侧重写**——就能理解为什么 Windows 节点终于可以和 Linux 用同一套网络原语、同一套拓扑，而不需要任何 workaround。

---

距离我上次写关于 [Kubernetes 的 Windows 网络](https://blogs.technet.microsoft.com/networking/2017/04/04/windows-networking-for-kubernetes/)的文章已经四个月了，这期间 Windows Core Networking 团队在平台和开源 Kubernetes 项目上都取得了巨大进展。有了这些更新，Windows 在网络方面已经与 Linux 处于同一水平。客户现在可以在任何环境中部署混合操作系统的 Kubernetes 集群——包括 Azure、本地部署以及第三方云平台——并使用与 Linux 相同的网络原语和拓扑，不需要任何 workaround、「hack」或第三方交换机扩展。

你可能会问：「那又怎样？」这些平台层面的改进，对希望运行 Kubernetes 的开发者和运维团队来说意义重大，理由既有应用层面的，也有基础设施层面的。继续往下读就知道了！

## 紧耦合的容器间通信

这些改进让单个 [Pod](/docs/concepts/workloads/pods/pod/) 内多个 Windows Server 容器（非 Hyper-V 隔离）之间可以实现紧耦合通信。可以把 Pod 理解为 Kubernetes 集群的调度单元，一个 Pod 内部可以并置一个或多个应用容器，它们能够共享存储与网络资源。Pod 内的所有容器共享同一个 IP 地址与端口范围，可以通过 `localhost` 相互通信。这让应用可以轻松借助「辅助」程序完成监控、配置更新、日志管理与代理等任务。换个角度看，Pod 就像一台计算主机，而应用容器则是这台主机上的进程。

## 简化的网络拓扑

我们还简化了 Kubernetes 集群中 Windows 节点的网络拓扑，把每个容器（更一般地说，每个 Pod）所需的端点数减少到一个。此前，运行在 Kubernetes 集群中的 Windows 容器（Pod）需要两个端点：一个用于外部（互联网）通信，另一个用于与其他节点或集群内 Pod 的集群内通信。原因在于，挂接到本地作用域宿主网络（即不可公网路由）的容器，其外部通信需要一次 NAT 操作，而这次 NAT 只能由宿主机上的 Windows NAT（WinNAT）组件提供；集群内通信则要求容器通过第二个端点接入一个具有「全局」（集群级）作用域的网络。

近期的平台改进让 NAT 可以直接在容器端点上完成，它是通过 Microsoft Virtual Filtering Platform（VFP）这个 Hyper-V 交换机扩展实现的。现在，外部流量与集群内流量都可以走同一个端点。

下图对比新旧两代的端点拓扑：

{{< figure src="/images/posts/kubernetes/169-windows-networking-at-parity-with-linux/01-endpoints.svg"
    caption="旧版 Windows 容器需要 WinNAT 端点（出网）加 Transparent 端点（集群内）两个端点；NAT 下沉到容器端点后，内外流量合并到一个端点，同时解锁内核态负载均衡与 CNI 支持。" >}}

## 在 Windows 内核中用 VFP 做负载均衡

Kubernetes 工作节点依赖 `kube-proxy` 把进入 Service IP 的流量在集群内的 Pod 之间做负载均衡。旧版本的 Windows 通过用户态代理来实现 `kube-proxy` 的负载均衡。我们最近新增了对「Proxy mode: iptables」的支持，它基于 Windows 内核中的 VFP 实现，因此任何 IP 流量都可以由 Windows 操作系统内核更高效地完成负载均衡。用户还可以在 Service 定义中指定 `externalIP` 参数来配置外部负载均衡器。除上述改进之外，我们还新增了以下平台支持：

- 支持按容器 / Pod 配置 DNS 搜索后缀（Docker 侧的改进——去掉了此前由 `kube-proxy` 追加 DNS 后缀的额外工作）
- [平台支持] 用于创建 ACL 的 5 元组规则（希望社区协助将其与 K8s Network Policy 的支持集成起来）

既然 Windows Server 已经[加入](https://blogs.technet.microsoft.com/hybridcloud/2017/07/13/new-windows-server-preview-release-available-to-windows-insiders/)了 [Windows Insider Program](https://insider.windows.com/)，客户与合作伙伴现在就可以用上这些新的平台特性，而它们也会为今年晚些时候令人期待的新功能版本、以及六个月后的新构建版本带来价值。最新的 Windows Server insider [构建](https://www.microsoft.com/en-us/software-download/windowsinsiderpreviewserver)已经包含了对上述所有平台改进的支持。

除了 Windows 平台层面的改进，团队还提交了 CNI、`kubelet` 与 `kube-proxy` 的代码（PR），目标是把 Windows 支持主线化进 Kubernetes v1.8 版本。这些 PR 去掉了此前 Windows 上必需的若干 workaround，例如用于内部负载均衡的用户态代理、在每个 Kube-DNS 请求上追加 DNS 后缀，以及为外部（互联网）连通性单独准备一个容器端点。

- <https://github.com/kubernetes/kubernetes/pull/51063>
- <https://github.com/kubernetes/kubernetes/pull/51064>

这些新的平台特性，以及在 `kubelet` 与 `kube-proxy` 上的工作，与 Kubernetes 在 Linux 上使用的 CNI 网络模型保持一致，也简化了 K8s 集群的部署：不再需要额外配置或自定义的（Azure）资源模板。为此，我们完成了 CNI 网络与 IPAM 插件的工作，用于创建 / 删除端点以及管理 IP 地址。CNI 插件通过 `kubelet` 调用 Windows Host Networking Service（HNS）的 API 来创建一个 `l2bridge` 网络（类比 Linux 上的 macvlan），该网络由 VFP 交换机扩展落实。

`l2bridge` 网络驱动会在入向与出向重写容器网络流量的 MAC 地址，改用容器宿主机的 MAC 地址。这样一来，容器宿主机所连接的上游网络交换机端口就不必再「学习」多个 MAC 地址（宿主机上每个容器一个）。这既节省了物理交换机 TCAM 表的内存空间，也依赖 Hyper-V 虚拟交换机在宿主侧完成 MAC 地址转换，从而把流量转发给正确的容器。IP 地址由默认的 Windows IPAM 插件管理，它要求 Pod CIDR 的 IP 取自容器宿主机所在的网络 IP 空间。

下图示意这条 MAC 重写路径：

{{< figure src="/images/posts/kubernetes/169-windows-networking-at-parity-with-linux/02-l2bridge.svg"
    caption="l2bridge 的关键在于「MAC 只学一次」：容器流量在宿主侧被重写为宿主 MAC，上游交换机只需维护一条表项，回程由 Hyper-V 虚拟交换机按地址转换结果投递到正确容器。" >}}

团队已于 8 月 8 日向 SIG-Windows 小组演示（[视频链接](https://files.slack.com/files-pri/T09NY5SBT-F6KTG30E8/download/sigwindows-2017-08-08.mp4)）了这些新平台能力与开源侧更新。我们正在与社区一起推动合并 `kubelet` 与 `kube-proxy` 的 PR，争取在定于今年 9 月发布的 Kubernetes v1.8 中把这些改动主线化。届时这些能力就可以用在当前的 Windows Server insider 构建以及 [Windows Server, version 1709](https://blogs.technet.microsoft.com/windowsserver/2017/08/24/sneak-peek-1-windows-server-version-1709/) 上。

RTM 之后不久，我们还会把这些改进引入 Azure Container Service（ACS），让 Windows 工作节点及其上承载的容器成为 Azure VNet 中一等公民。一个面向 Windows CNI 的 Azure IPAM 插件将让这些端点直接挂接到 Azure VNet，Windows 容器的网络策略将以与虚拟机完全相同的方式执行。

| 特性 | Windows Server 2016（已上市版本） | 下一个 Windows Server 功能版本（半年通道） | Linux |
|------|------|------|------|
| 每个 Pod 多容器共享网络命名空间（Compartment） | 每个 Pod 一个容器 | ✔ | ✔ |
| 每个 Pod 单一（共享）端点 | 两个端点：WinNAT（外部）+ Transparent（集群内） | ✔ | ✔ |
| 用户态负载均衡 | ✔ | ✔ | ✔ |
| 内核态负载均衡 | 不支持 | ✔ | ✔ |
| 按 Pod 支持 DNS 搜索后缀（Docker 更新） | Kube-Proxy 为每个请求追加多个 DNS 后缀 | ✔ | ✔ |
| CNI 插件支持 | 不支持 | ✔ | ✔ |

Kubernetes SIG Windows 小组每两周在周二美国东部时间 12:30 开会。要加入或查看此前会议记录，请看这份[文档](https://docs.google.com/document/d/1Tjxzjjuy4SQsFSUVXZbvqVb64hjNAG5CQX8bK7Yda9w/edit#heading=h.kbz22d1yc431)。

> 💡 **译注**：为什么「减少端点数」是件大事？Kubernetes 的网络模型要求 Pod IP 在集群内可路由、且 Pod 内所有容器共享一个 IP。若每个 Pod 需要两个网卡端点，`kubelet` 就得分别管理两套 IPAM 与路由，CNI 插件也要写两遍逻辑；更麻烦的是，出网流量走 WinNAT 端点意味着源 IP 被改写，审计与网络策略都难以按 Pod 身份匹配。NAT 下沉到单一端点后，一个 Pod 一个端点、一个 IP，才谈得上和 Linux 的 CNI 模型对齐——这才是「追平」的实际含义，而不是单纯少了一个网卡。

## 总结

- **两条技术主线**：NAT 从宿主 WinNAT 组件下沉到容器端点（VFP 实现），MAC 地址在宿主侧重写（`l2bridge`）。前者让拓扑从两端点收敛为一端点，后者让上游网络只看到宿主 MAC。
- **负载均衡从用户态搬到内核**：`kube-proxy` 的 iptables 代理模式在 Windows 上由 VFP 承载，Service 流量不再经过用户态转发，性能与一致性都向 Linux 看齐。
- **CNI 对齐是「可用」的前提**：`l2bridge` 类比 Linux 的 macvlan，加上 CNI / IPAM 插件，Windows 节点才能用与其他平台相同的部署清单起集群，而不必维护 Azure 专属模板。
- **能力有版本前提**：这些特性依赖 Windows Server insider 构建与 Windows Server 1709，Windows Server 2016（已上市版本）仍然受限于「每 Pod 一容器、两端点、无 CNI」。
- **网络策略仍是缺口**：5 元组 ACL 规则已在平台层就位，但与 K8s Network Policy 的集成本文明确写成「希望社区协助」，也就是说 Windows 上的 Network Policy 支持此时尚未闭环。
