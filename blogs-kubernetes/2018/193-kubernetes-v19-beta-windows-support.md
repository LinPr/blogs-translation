# Kubernetes v1.9 发布对 Windows Server 容器的 beta 支持

> 原文标题：Kubernetes v1.9 releases beta support for Windows Server Containers
> 原文链接：https://kubernetes.io/blog/2018/01/kubernetes-v19-beta-windows-support/
> 发布日期：2018-01-09

---

## 核心要点

- Kubernetes v1.9 把 Windows Server 容器支持从 alpha 推进到 **beta**，SIG-Windows 自 2016 年 3 月开始推动这项工作。
- beta 的关键是网络：Windows Server 1709 的 HNS（Host Networking Service）配合 CNI 插件，让多个 Windows 容器可以在一个 Pod 内共享网络命名空间，实现与 Linux 的 Pod 语义对齐。
- 1.9 支持的 Windows 网络方案有三种：上游 L3 Routing、Host-Gateway、以及 OVS/OVN overlay（支持 STT 与 Geneve 隧道）。
- 功能补齐了 CRI 级别的 Pod/节点统计（可接 HPA）、`kubeadm` 添加 Windows 节点、ConfigMap / Secret / Volume。
- 控制面与 master 组件仍必须跑在 Linux 上，Windows 只能作为 **Node** 加入集群。
- SIG-Windows 估计 2018 年上半年 GA，但明确表示尚未承诺时间表；网络插件、StatefulSet、Hyper-V 隔离仍在开发中。

## 导读

「Kubernetes 支持 Windows」这句话在 2018 年初的实际含义，比字面上要窄得多：它指的是 Windows Server 容器可以作为节点加入集群、跑 Pod，而控制面依然是 Linux。这篇文章是 beta 节点的官方公告，价值不在营销措辞，而在那份「还差什么」的清单——网络插件、StatefulSet、Hyper-V 隔离、CI/CD、规模测试，逐条列清了走向 GA 之前必须补的坑。对企业来说，它回答的是一个很现实的问题：那些跑 .NET 和 IIS 的存量应用，什么时候可以真的搬进 Kubernetes。

---

*本文发表时，Michael Michael 以 SIG-Windows Lead 的身份撰稿。*

随着 Kubernetes v1.9 的发布，我们「确保 Kubernetes 在任何地方对任何人都好用」的使命向前迈出了一大步。我们把对 Windows Server 的支持推进到了 beta，同时在 Kubernetes 与 Windows 两个平台上持续做功能和特性改进。SIG-Windows 自 2016 年 3 月起就在努力为大量 Windows 特有的应用与工作负载打开运行在 Kubernetes 上的大门，显著扩展了 Kubernetes 的实现场景与企业覆盖面。

各种规模的企业都在 .NET 与 Windows 应用上做了大量投入。如今许多企业的应用组合里都有 .NET 和 Windows，Gartner 称[80%](http://www.gartner.com/document/3446217)的企业应用运行在 Windows 上。根据 StackOverflow Insights，40% 的专业开发者使用 .NET 编程语言（含 .NET Core）。

但为什么这些信息重要？因为它意味着企业同时拥有遗留应用和云原生（微服务）应用，它们使用各种各样的编程框架。业界有一股强劲的推动力，要用类似「lift and shift」的方式把现有/遗留应用现代化到容器里。把现有应用现代化到容器，也为在额外的 Windows 或 Linux 容器中引入新功能提供了灵活性。容器正在成为打包、部署和管理既有应用与微服务应用的事实标准。IT 组织正在寻找一种更简单、更同质的方式来跨 Linux 与 Windows 环境编排和管理容器。Kubernetes v1.9 现在提供了对 Windows Server 容器的 beta 支持，使其成为编排任何类型容器的明确选择。

### 特性

Kubernetes 中对 Windows Server 容器的 alpha 支持对于概念验证项目、以及展望 Windows 在 Kubernetes 中的支持路线图来说是很好的。但 alpha 版本有明显缺陷，缺少许多特性，尤其是在网络方面。SIG-Windows、Microsoft、Cloudbase Solutions、Apprenda 以及其他社区成员联手做出了一个功能全面的 beta 版本，让 Kubernetes 用户能够开始评估并使用 Windows。

Kubernetes 上 Windows Server 容器的一些关键特性改进包括：

- 对 Pod 的支持更好！现在一个 Pod 里的多个 Windows Server 容器可以利用 Windows Server 的 network compartment 共享网络命名空间。这个特性让 Pod 的概念与基于 Linux 的容器达到对等。
- 每个 Pod 使用单一网络端点，降低了网络复杂度。
- 基于内核的负载均衡，使用 Virtual Filtering Platform（VFP）Hyper-v Switch Extension（类似于 Linux 的 iptables）。
- Container Runtime Interface（CRI）的 Pod 级与节点级统计。现在可以用从 Pod 和节点采集的性能指标对 Windows Server 容器做性能剖析，以支持 Horizontal Pod Autoscaling。
- 支持 `kubeadm` 命令把 Windows Server 节点加入 Kubernetes 环境。kubeadm 简化了 Kubernetes 集群的供给，有了对 Windows Server 的支持，你可以用单一工具在基础设施中部署 Kubernetes。
- 支持 ConfigMap、Secret 和 Volume。这些是关键特性，让容器的配置可以与实现分离，并在某些情况下变得更安全。

不过，Kubernetes 1.9 对 Windows 支持的「皇冠明珠」是网络增强。

下图把 Linux 与 Windows 两条网络栈并排放，可以看出「Pod 共享网络」「Service 负载均衡」「CNI 插件」这三层在 Windows 上都需要另一套实现：

{{< figure src="/images/posts/kubernetes/193-kubernetes-v19-beta-windows-support/01-linux-vs-windows.svg"
    caption="Linux 与 Windows 的网络模型对照：netns → network compartment、iptables → VFP、CNI 插件可选范围；控制面始终留在 Linux。" >}}

随着 Windows Server 1709 的发布，Microsoft 在操作系统和 Windows Host Networking Service（HNS）中启用了关键的网络能力，为产出一批能在 Kubernetes 中配合 Windows Server 容器工作的 CNI 插件铺平了道路。Kubernetes 1.9 支持的三层路由与网络 overlay 插件如下：

1. Upstream L3 Routing —— 在上游 ToR 上配置 IP 路由
2. Host-Gateway —— 在每台主机上配置 IP 路由
3. Open vSwitch（OVS）与 Open Virtual Network（OVN）overlay —— 支持 STT 与 Geneve 隧道类型

你可以阅读各自[配置、安装与运行时能力](/docs/getting-started-guides/windows/)的更多内容，为 Kubernetes 中的网络栈做出有依据的选择。

尽管你仍需在 Linux 上运行 Kubernetes 控制面与 master 组件，你现在已经可以把 Windows Server 作为 Kubernetes 中的一个 Node 引入。对整个社区而言，这是一个巨大的里程碑与成就。我们将开始看到 .NET、.NET Core、ASP.NET、IIS、Windows 服务、Windows 可执行文件以及更多基于 Windows 的应用运行在 Kubernetes 中。

### 接下来会有什么

这个 beta 版本投入了大量工作，但社区清楚，在可以把 Windows 支持作为 GA（General Availability）发布用于生产工作负载之前，还有更多领域需要投入。2018 年前两个季度的几个重点方向包括：

1. 在网络领域继续取得进展。更多 CNI 插件正在开发中，接近完成：
   - Overlay —— win-overlay（使用 Flannel 的 vxlan 或 IP-in-IP 封装）
   - Win-l2bridge（host-gateway）
   - 使用云网络的 OVN —— 不带 overlay
   - 在 ovn-kubernetes 中支持 Kubernetes network policy
   - 支持 Hyper-V Isolation
   - 支持有状态应用的 StatefulSet 功能
   - 产出可在任何基础设施上工作、并跨 Microsoft Azure、Google Cloud、Amazon AWS 等多家公有云的安装产物与文档
   - SIG-Windows 的持续集成/持续交付（CI/CD）基础设施
   - 可扩展性与性能测试

尽管我们还没有为 GA 承诺时间表，SIG-Windows 估计 GA 会在 2018 年上半年发布。

### 参与进来

随着我们继续推进该特性在 Kubernetes 中走向 General Availability，我们欢迎你参与进来：贡献代码、提供反馈、把 Windows Server 容器部署到你的 Kubernetes 集群，或者仅仅是加入我们的社区。

- 如果你想开始在 Kubernetes 中部署 Windows Server 容器，请阅读我们的入门指南 </docs/getting-started-guides/windows/>
- 我们每隔一个周二在美国东部时间（EST）12:30 开会，地址 <https://zoom.us/my/sigwindows>。所有会议都录在 YouTube 上，索引见 <https://www.youtube.com/playlist?list=PL69nYSiGNLP2OH9InCcNkWNu2bl-gmIU4>
- 在 Slack 上和我们聊：<https://kubernetes.slack.com/messages/sig-windows>
- 在 GitHub 上找到我们：<https://github.com/kubernetes/community/tree/master/sig-windows>

> 💡 **译注**：Windows 容器进 Kubernetes 最难的不是「跑起来」，而是**网络语义对齐**。Linux 上一个 Pod 靠 pause 容器持有 network namespace，其他容器 join 进去即可共享 IP 与端口空间；Windows 没有 network namespace，只有 1709 之后才提供的 network compartment（以及 HNS 的 endpoint 模型），所以「一个 Pod 一个 IP」在 Windows 上要由 HNS + CNI 插件重新实现一遍。同理，Linux 上 kube-proxy 默认用 iptables 做 Service 的 DNAT，Windows 上则要换成 VFP 的内核级负载均衡。这就是为什么这篇公告把「网络」称为皇冠明珠：它决定了 Windows 节点能不能真的和其他节点平等地参与集群，而不是只能跑 hostNetwork 的孤岛。

---

## 总结

1. **beta 的边界很清楚**：Windows 只能当 Node，控制面仍是 Linux；这是当时的架构事实，不是临时妥协——kube-apiserver、etcd、controller-manager 在 2018 年没有可用的 Windows 构建。
2. **Pod 语义的对等靠 network compartment 实现**。多容器共享网络命名空间这一条，是让 Windows 容器从「能跑」变成「能按 Kubernetes 方式跑」的分水岭；在此之前，一个 Pod 里放 sidecar 的常规模式在 Windows 上不成立。
3. **三种 CNI 方案对应三种部署环境**：上游 ToR 路由适合已有网络团队做好的数据中心；Host-Gateway 适合扁平二层网络；OVS/OVN overlay 适合跨子网、需要封装的场景。选型取决于既有网络而不是 Kubernetes 本身。
4. **HPA 依赖 CRI 统计**。原文特别提到 Windows 容器可以被 profile 以支持 Horizontal Pod Autoscaling，说明指标链路（cAdvisor → metrics-server）在 Windows 上是这次才打通的，此前 Windows 节点上的资源指标不可用。
5. **GA 时间表是「估计」而非承诺**。原文两处措辞都留了余地（"estimates"、"have not committed"），而清单里的 Hyper-V Isolation、StatefulSet、network policy 恰恰是企业落地的硬需求，读这份公告时不应把 beta 当作可上生产的信号。
