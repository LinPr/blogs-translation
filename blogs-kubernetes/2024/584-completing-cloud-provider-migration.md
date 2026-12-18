# 完成 Kubernetes 历史上规模最大的一次迁移

> 原文标题：Completing the largest migration in Kubernetes history
> 原文链接：https://kubernetes.io/blog/2024/05/20/completing-cloud-provider-migration/
> 发布日期：2024-05-20
> 原文作者：Andrew Sy Kim (Google), Michelle Au (Google), Walter Fender (Google), Michael McCune (Red Hat)

---

## 核心要点

- 从 v1.7 起立项（[KEP-2395](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cloud-provider/2395-removing-in-tree-cloud-providers/README.md)）的「移除外置云厂商集成」工作**已完成**：所有 in-tree 云厂商代码都迁到了外部插件。
- 净收益是**删除约 150 万行代码**，核心组件**二进制体积减少约 40%**。
- 迁移涉及最初的五家云厂商（Google Cloud、AWS、Azure、OpenStack、vSphere）与多条关键代码路径，为此**从零构建了四个子系统**。
- 四个子系统分别是：**cloud-controller-manager**（KEP-2392）、**API server network proxy**（KEP-1281）、**kubelet 凭证提供者插件**（KEP-2133）、**存储迁移到 CSI**（KEP-625）。
- **从 v1.31 起 in-tree 云厂商会被永久禁用并从核心组件中移除**；还在用 v1.29 之前版本且未迁移的集群必须先切到外部 provider。
- 存储部分靠**API 转换层**把 in-tree 卷 API 翻译成等价的 CSI API，从而做到「删代码但不删 API」。

## 导读

这篇文章是一个长跑项目的收尾报告：Kubernetes 为什么花了六七年时间把云厂商集成从核心代码里挖出去，又是怎么在不破坏现有用户的前提下做到的。答案是把功能拆成四个可独立演进的扩展点——cloud-controller-manager 接管节点与负载均衡、apiserver-network-proxy 替掉 SSH 隧道、kubelet 凭证插件接管镜像仓库认证、CSI 接管存储——并用 API 转换层保住旧卷 API 的兼容性。最终换来的是 150 万行代码和约 40% 的二进制体积。读完你能理解「供应商中立」在 Kubernetes 里具体是用什么机制换来的，以及 v1.31 之前必须完成的那一步迁移。

---

至少从 Kubernetes v1.7 开始，Kubernetes 项目就追求一个雄心勃勃的目标：移除内置的云厂商集成（[KEP-2395](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cloud-provider/2395-removing-in-tree-cloud-providers/README.md)）。这些集成在 Kubernetes 早期的发展和成长中发挥了关键作用，但移除它们由两个核心因素驱动：一是要在数百万行 Go 代码中为每一家云厂商维护原生支持，其复杂度不断攀升；二是希望把 Kubernetes 确立为一个真正厂商中立的平台。

经过多个版本的迭代，我们很高兴地宣布：**所有云厂商集成都已成功从 Kubernetes 核心仓库迁移到外部插件**。除了达成最初的目标，我们还通过移除约 150 万行代码、使核心组件的二进制体积减少约 40%，显著精简了 Kubernetes。

这次迁移是一个复杂且长期的过程，因为涉及的组件众多，而且有五家初始云厂商（Google Cloud、AWS、Azure、OpenStack、vSphere）的关键代码路径依赖这些内置集成。为了成功完成迁移，我们不得不从零构建四个新的子系统：

1. **cloud controller manager**（[KEP-2392](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cloud-provider/2392-cloud-controller-manager/README.md)）
2. **API server network proxy**（[KEP-1281](https://github.com/kubernetes/enhancements/tree/master/keps/sig-api-machinery/1281-network-proxy)）
3. **kubelet 凭证提供者插件**（[KEP-2133](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2133-kubelet-credential-providers)）
4. **存储迁移到 [CSI](https://github.com/container-storage-interface/spec?tab=readme-ov-file#container-storage-interface-csi-specification-)**（[KEP-625](https://github.com/kubernetes/enhancements/blob/master/keps/sig-storage/625-csi-migration/README.md)）

每个子系统对于达成与内置能力完全对等的功能都至关重要，并且都需要经过多个版本才能达到 GA 级别的成熟度，并配有一条安全可靠的迁移路径。下面逐一介绍。

下图是四个子系统与它们各自接管的 in-tree 职责：

![in-tree 云厂商代码从核心仓库移除后，节点初始化与负载均衡、控制面到节点的代理、镜像仓库凭证、卷存储四块能力分别由外部子系统接管。](/images/posts/kubernetes/584-completing-cloud-provider-migration/01-subsystems.svg)

### Cloud controller manager

cloud controller manager 是这项工作中引入的第一个外部组件，它取代了 kube-controller-manager 和 kubelet 中直接与云 API 交互的功能。这个关键组件负责节点的初始化：为节点打上标明其所处云区域（region）和可用区（zone）的元数据标签，以及只有云厂商才知道的 IP 地址。此外，它还运行 service controller，负责为 `LoadBalancer` 类型的 Service 创建云负载均衡器。

想了解更多，请阅读 Kubernetes 文档中的 [Cloud Controller Manager](https://kubernetes.io/docs/concepts/architecture/cloud-controller/)。

### API server network proxy

API Server Network Proxy 项目于 2018 年与 SIG API Machinery 合作启动，目标是取代 kube-apiserver 中的 SSH tunneler 功能。这个隧道此前用于在 Kubernetes 控制面与节点之间安全地代理流量，但它严重依赖嵌入在 kube-apiserver 中、针对特定厂商的实现细节来建立这些 SSH 隧道。

现在，API Server Network Proxy 是 kube-apiserver 中 GA 级别的扩展点。它提供通用的代理机制，可以通过安全代理把流量从 API server 路由到节点，从而让 API server 完全不需要知道自己运行在哪家云上。这个项目还催生了 Konnectivity 项目，它在生产环境中的采用率正在增长。

你可以从 [README](https://github.com/kubernetes-sigs/apiserver-network-proxy#readme) 了解 API Server Network Proxy 的更多信息。

### kubelet 的凭证提供者插件

Kubelet 凭证提供者插件的开发目的是取代 kubelet 中为 Google Cloud、AWS 或 Azure 上托管的镜像仓库动态获取凭证的内置功能。这套旧能力很方便，它让 kubelet 能够无缝地为从 GCR、ECR 或 ACR 拉取镜像获取短期 token。然而，和 Kubernetes 的其他领域一样，支持这一点要求 kubelet 具备对不同云环境和 API 的特定知识。

凭证提供者插件机制于 2019 年引入，它为 kubelet 提供了一个通用的扩展点：执行插件二进制文件，由这些插件动态地为托管在各种云上的镜像提供凭证。这种可扩展性把 kubelet 获取短期 token 的能力扩展到了最初那三家云厂商之外。

想了解更多，请阅读[为经过认证的镜像拉取配置 kubelet 凭证提供者](https://kubernetes.io/docs/concepts/containers/images/#kubelet-credential-provider)。

### 存储插件从 in-tree 迁移到 CSI

Container Storage Interface（CSI）是一个用于在 Kubernetes 及其他容器编排系统中管理块存储与文件存储系统的控制面标准，它于 1.13 进入 GA。它被设计用来取代直接内建在 Kubernetes 中的 in-tree 卷插件，改由可以作为 Pod 运行在 Kubernetes 集群内的驱动来实现。这些驱动通过 Kubernetes API 与 kube-controller-manager 的存储控制器通信，并通过本地 gRPC 端点与 kubelet 通信。如今各大云厂商与存储厂商合计提供了 100 多个 CSI 驱动，让 Kubernetes 上有状态工作负载成为现实。

然而，如何处理 in-tree 卷 API 的所有现有用户仍是一个重大挑战。为了保持 API 的向后兼容性，我们在控制器里内建了一层 API 转换：把 in-tree 卷 API 转换成等价的 CSI API。这样一来，所有存储操作都被重定向到 CSI 驱动，为「删掉内置卷插件的代码、但不删掉 API」铺平了道路。

你可以从 [Kubernetes In-Tree to CSI Volume Migration Moves to Beta](https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-csi-migration-beta/) 了解 in-tree 存储迁移的更多信息。

> 💡 **译注**：这里「删代码不删 API」是整次迁移里最关键的设计取舍。用户的 PVC、StorageClass、`PersistentVolume` 这些对象在 etcd 里存了成千上万条，如果直接删掉 in-tree 卷插件，升级后这些对象就没人认识了。转换层的做法是：控制器内部把 in-tree 的字段映射成 CSI 的 `CSIDriver`/`CSIPersistentVolumeSource` 语义再下发，用户视角的 API 一个字节都没变。换句话说，这次迁移是「实现替换」而不是「API 迁移」，这也是它能安全跑完 100 多个驱动的原因。

## 接下来做什么？

这次迁移是过去几年 SIG Cloud Provider 的主要关注点。随着这个重要里程碑的达成，我们会把精力转向探索新的、更有创意的方式，让 Kubernetes 更好地与云厂商集成，并利用这些年构建的外部子系统。这包括让 Kubernetes 在节点同时运行于公有云和私有云上的混合环境中更聪明，以及为外部 provider 的开发者提供更好的工具和框架，简化和精简他们的集成交付。

在规划所有这些新特性、工具和框架的同时，SIG Cloud Provider 并没有忘记天平的另一端：测试。SIG 未来活动的另一个重点是改进云控制器测试以覆盖更多 provider。这项工作的最终目标是建立一个尽可能覆盖更多 provider 的测试框架，从而让 Kubernetes 社区对自己的 Kubernetes 环境有最高程度的信心。

如果你使用的 Kubernetes 版本低于 v1.29 且尚未迁移到外部云厂商，我们建议看看之前那篇博客 [Kubernetes 1.29：云厂商集成现在是独立组件](https://kubernetes.io/blog/2023/12/14/cloud-provider-integration-changes/)。它详细说明了我们做的改动，并给出了迁移到外部 provider 的指引。从 v1.31 开始，in-tree 云厂商将被永久禁用，并从核心 Kubernetes 组件中移除。

如果你有兴趣贡献，欢迎来参加我们的[双周 SIG 会议](https://github.com/kubernetes/community/tree/master/sig-cloud-provider#meetings)！

---

## 总结

- **这是一次「实现替换」而非「API 迁移」**：用户看到的 PVC、Service、Node 对象语义没变，变的是背后谁来执行，靠的是控制器里的 API 转换层。
- **四个子系统对应四块被挖走的能力**：节点与负载均衡（CCM）、控制面到节点的隧道（apiserver-network-proxy / Konnectivity）、镜像仓库凭证（credential provider 插件）、卷存储（CSI）。
- **收益可以量化**：约 150 万行代码被删除，核心组件二进制体积减少约 40%，这也是「厂商中立」一次可度量的兑现。
- **代价是升级路径有硬节点**：v1.31 起 in-tree provider 会被永久禁用，低于 v1.29 且未迁移的集群必须在此之前切到外部 provider。
- **Konnectivity 是这次迁移的意外收获**：为替掉 SSH tunneler 而生的通用代理机制，如今已在生产环境中被广泛采用。
- **下一阶段从「删」转向「建」**：混合云场景的感知能力，以及覆盖更多 provider 的云控制器测试框架，是 SIG Cloud Provider 的新重点。
