# Kubernetes 中云厂商的未来

> 原文标题：The Future of Cloud Providers in Kubernetes
> 原文链接：https://kubernetes.io/blog/2019/04/17/the-future-of-cloud-providers-in-kubernetes/
> 发布日期：2019-04-17

---

## 核心要点

- 大约 9 个月前社区成立了 **Cloud Provider SIG**，目标是让云厂商集成作为 Kubernetes 的**扩展（add-on）**存在，从而同时保住可扩展性与云中立。
- 现状是：除 scheduler 与 kube-proxy 外，**每个核心组件都有 `--cloud-provider` flag**，打开后可获得节点地址/可用区发现、`Type=LoadBalancer` 的云负载均衡、IP 地址管理、基于 VPC 路由表的集群网络。
- in-tree 把云厂商代码嵌进 Kubernetes 主仓库，代价是**依赖膨胀、二进制变大、安全面扩大**，发布说明也被厂商专属改动占据。
- 2017 年末出现的 **out-of-tree** 方案引入了 `cloud-controller-manager`，把原本跑在 kube-controller-manager 里的云专属控制器搬出去，成为新厂商的事实标准。
- SIG 的最终目标是**移除所有 in-tree provider**，让 Kubernetes 真正云中立；v1.15 还在推进 CSI 与镜像凭据提供者（image credential provider）等扩展点。
- 迁移优先级最高：在 in-tree 与 out-of-tree 之间提供**安全、平滑的迁移路径**，因为控制面的这部分迁移极难。

## 导读

这篇文章回答的是「Kubernetes 与云厂商的耦合该往哪里走」。作者先给出 Cloud Provider SIG 的章程式使命——把云集成做成扩展而非核心，再盘点当时的现实：几乎每个核心组件都靠 `--cloud-provider` flag 与底层基础设施对接，而 in-tree 模式让每个厂商的依赖和上下文渗透进主仓库，既推高了二进制体积与安全风险，也让发布说明变成厂商改动清单。随后文章解释 2017 年末的转机：out-of-tree 架构与 `cloud-controller-manager`，以及为什么它成为新厂商的默认选择。最后是路线图：移除全部 in-tree provider，并在 v1.15 继续扩展 CSI 与镜像凭据提供者。读完你能理解为什么你集群里的 `--cloud-provider` 参数终将消失，以及迁移时该关注哪些 KEP。

---

大约 9 个月前，Kubernetes 社区同意成立 Cloud Provider Special Interest Group（SIG）。理由是要有一个统一的治理型 SIG 来拥有并塑造 Kubernetes 与其支持的众多云厂商之间的集成点。自那以后，很多事情都在推进，我们在这里与你分享到目前为止已完成的成果，以及我们对未来的期望。

## 使命

首先，我想分享这个 SIG 的使命，因为我们用它来指导当前与未来的工作。直接摘自我们的[章程](https://github.com/kubernetes/community/blob/master/sig-cloud-provider/CHARTER.md)：该 SIG 的使命是简化、开发并维护作为 Kubernetes 集群扩展（或 add-on）的云厂商集成。其背后的动机有两点：确保 Kubernetes 保持可扩展，并保持云中立。

## 云厂商集成的现状

为了获得对工作的前瞻性视角，我认为有必要退一步看看云厂商集成的现状。今天，每个 Kubernetes 核心组件（scheduler 与 kube-proxy 除外）都有一个 `--cloud-provider` flag，你可以配置它来启用一组与底层基础设施提供者（也就是云厂商）集成的功能。启用这种集成会为你的集群解锁大量特性，例如：节点地址与可用区发现、为 `Type=LoadBalancer` 的 Service 提供云负载均衡器、IP 地址管理，以及通过 VPC 路由表实现的集群网络。今天，云厂商集成既可以以 in-tree 方式完成，也可以以 out-of-tree 方式完成。

## In-Tree 与 Out-of-Tree Provider

in-tree 云厂商是指我们在 [Kubernetes 主仓库](https://github.com/kubernetes/kubernetes/tree/master/pkg/cloudprovider/providers)中开发并发布的 provider。这导致每个云厂商的知识与上下文被嵌入到大多数 Kubernetes 组件里。这使更原生的集成成为可能，例如 kubelet 通过云厂商的 metadata 服务查询自身信息。

*（原文配图：In-Tree 云厂商架构，来源 kubernetes.io）*

out-of-tree 云厂商是指可以独立于 Kubernetes 核心进行开发、构建与发布的 provider。这需要部署一个名为 `cloud-controller-manager` 的新组件，它负责运行所有此前在 kube-controller-manager 中运行的云专属控制器。

*（原文配图：Out-of-Tree 云厂商架构，来源 kubernetes.io）*

当云厂商集成最初被开发时，它们是以原生方式（in-tree）开发的。我们把每个 provider 都集成到接近 Kubernetes 核心的位置，放在今天被称为 k8s.io/kubernetes 的那个单体仓库里。随着 Kubernetes 变得越来越普遍、越来越多基础设施提供者希望原生支持 Kubernetes，我们意识到这种模式无法扩展。每个 provider 都带来大量依赖，这增加了我们代码库中的潜在漏洞，并显著增大了每个组件的二进制体积。除此之外，越来越多的 Kubernetes 发布说明开始聚焦于厂商专属改动，而不是影响所有 Kubernetes 用户的核心改动。

2017 年末，我们找到了一种让云厂商在不把集成加入 Kubernetes 主仓库（out-of-tree）的前提下构建集成的方式。这成为生态中新基础设施提供者与 Kubernetes 集成的事实标准。自那以后，我们一直在积极推进把所有云厂商迁移到 out-of-tree 架构——因为今天大多数集群仍在使用 in-tree 云厂商。

{{< figure src="/images/posts/kubernetes/278-the-future-of-cloud-providers-in-kubernetes/01-in-tree-vs-out-of-tree.svg" caption="两种集成形态的差别在于云专属控制器跑在哪里：in-tree 混在 kube-controller-manager 与主仓库里，out-of-tree 则拆成独立的 cloud-controller-manager 组件。" >}}

## 展望未来

展望未来，该 SIG 的目标是移除所有现有的 in-tree 云厂商，改用其 out-of-tree 等价物，同时把对用户的影响降到最低。除上述核心云厂商集成之外，还有更多云集成扩展点，例如 CSI 和镜像凭据提供者（image credential provider），它们正在为 v1.15 积极推进中。走到这一步将意味着 Kubernetes 真正云中立，不再为任何云厂商提供原生集成。通过这项工作，我们让每个云厂商都能按自己的节奏、独立于 Kubernetes 开发和发布新版本。我们已经认识到这是一项艰巨的工程，伴随一系列独特的挑战。迁移工作负载从来都不容易，尤其当它是控制面的关键部分时。在 in-tree 与 out-of-tree 云厂商之间提供安全、简单的迁移路径，是我们 SIG 在未来几个版本中的最高优先级。如果这些内容让你感兴趣，我鼓励你去看看我们的一些 [KEP](https://github.com/kubernetes/enhancements/tree/master/keps/sig-cloud-provider)，并通过加入[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-cloud-provider)或我们的 Slack 频道（Kubernetes Slack 中的 #sig-cloud-provider）与 SIG 取得联系。

> 💡 **译注**：out-of-tree 不只是「把代码挪出去」这么简单，它改变的是**依赖方向**。in-tree 时代，`k8s.io/kubernetes` 必须 import 所有云厂商的 SDK，于是任何一家 SDK 的 CVE 都会变成 Kubernetes 的 CVE，任何一家想发新版都得等 Kubernetes 发版；out-of-tree 之后，厂商依赖自己的 SDK、自己发版，Kubernetes 只保留 `cloud-provider` 这一层接口。代价是部署形态变复杂了——你多了一个必须高可用的 `cloud-controller-manager`，且它的版本要与集群版本对齐。

## 总结

- **主线结论**：云厂商集成从「核心内置」走向「外部扩展」，目标是让 Kubernetes 内核彻底不含任何厂商代码，从而真正云中立。
- **驱动原因**：依赖膨胀与二进制体积、把厂商 SDK 的漏洞变成 Kubernetes 的漏洞、以及发布说明被厂商改动淹没——这三条是 in-tree 无法规模化的根因。
- **适用边界**：out-of-tree 意味着你多运维一个 `cloud-controller-manager`，且它必须与集群版本匹配；对自建物理集群，这套机制本来也用不上。
- **容易踩的坑**：迁移不是无感的。控制面组件对 `--cloud-provider` 的依赖、以及节点上 kubelet 的云信息查询方式都会变，官方把「提供平滑迁移路径」列为最高优先级正说明这一点。
- **一句话**：Kubernetes 想当云的操作系统，就不能把某朵云写进自己的内核。
