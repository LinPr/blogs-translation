# DIY：用 Kubernetes 打造你自己的云（第三部分）

> 原文标题：DIY: Create Your Own Cloud with Kubernetes (Part 3)
> 原文链接：https://kubernetes.io/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-3/
> 发布日期：2024-04-05
> 原文作者：Andrei Kvapil (Ænix)

---

## 核心要点

- 本系列的收官篇把 Kubernetes 装进 Kubernetes：用 Cluster API 描述集群，用 Kamaji 把租户控制面跑成 Pod，用 KubeVirt 把租户 worker 跑成虚拟机。
- 要交付一个租户集群，最少需要六类资源：Cluster、KamajiControlPlane、KubevirtCluster、KubevirtMachineTemplate、KubeadmConfigTemplate，以及至少一个 MachineDeployment。
- Cluster API 有三类 provider：基础设施（提供计算）、控制面（提供 apiserver/scheduler/controller-manager）、引导（生成 cloud-init），每类各装一个就能开工。
- Kamaji 把控制面做成容器带来三笔收益：成本（不必为每个集群留控制面节点）、稳定性（架构层次更少）、安全性（用户完全看不到也碰不到控制面与证书库）。
- 组件摆放有明确原则：凡是能通过 Kubernetes API 完成的事都外置到管理集群——CCM、CSI controller、Cluster Autoscaler 都在租户集群之外，只有 csi-node、CNI、kube-proxy、CoreDNS 必须留在租户集群里。
- 最后还剩 Konnectivity：没有它，租户集群里的 webhook 与 API 聚合层无法回连控制面，而 Kamaji 可以把它当核心组件一样开关。

## 导读

前两篇把地基和「存储 + 网络 + 虚拟化」铺好了，这一篇把这些零件拼成真正的产品：一键创建托管 Kubernetes 集群。作者先介绍 Cluster API 的两个核心概念——管理集群与租户集群，以及三类 provider 各自的职责；然后逐一说明为什么在这个场景里选 KubeVirt 做基础设施、选 Kamaji 做控制面、选 Kubeadm 做引导；接着用一组资源清单把一个租户集群从零描述出来，并讨论它还缺哪些组件（CNI、CCM、CSI driver、Cluster Autoscaler、Konnectivity）。全篇最有价值的不是某个具体工具，而是那条反复出现的判断标准：哪些组件该放在租户集群里，哪些必须放在管理集群里，以及为什么。

---

来到最有意思的阶段，本文深入 Kubernetes in Kubernetes。重点介绍 Kamaji 和 Cluster API 这些技术，以及它们与 KubeVirt 的集成。

前面的讨论已经覆盖了[在裸金属上准备 Kubernetes](https://kubernetes.io/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-1/)以及[如何把 Kubernetes 变成虚拟机管理系统](https://kubernetes.io/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-2)。本文作为系列的收尾，会解释如何综合以上所有内容，构建一套名副其实的托管 Kubernetes，并做到一键运行虚拟 Kubernetes 集群。

先来深入 Cluster API。

## Cluster API

Cluster API 是 Kubernetes 的一个扩展，让你可以在一个 Kubernetes 集群里，把其他 Kubernetes 集群当作自定义资源来管理。

Cluster API 的主要目标是提供统一接口，用来描述 Kubernetes 集群的基本实体并管理它们的生命周期。这样就能把集群的创建、更新、删除自动化，简化扩缩容与基础设施管理。

在 Cluster API 的语境里有两个术语：**管理集群（management cluster）** 和 **租户集群（tenant clusters）**。

- **管理集群**是用来部署和管理其他集群的 Kubernetes 集群。它包含所有必要的 Cluster API 组件，负责描述、创建和更新租户集群，通常就专门用于这个目的。
- **租户集群**是用户集群，也就是用 Cluster API 部署出来的集群。它们在管理集群里通过描述相应的资源来创建，然后供最终用户部署应用和服务。

有一点很重要：物理上，租户集群并不一定和管理集群跑在同一套基础设施上；更常见的情况是它们跑在别处。

Cluster API 的运行依赖 *provider* 这个概念：它们是独立的控制器，各自负责被创建集群的特定组件。Cluster API 里有几类 provider，其中主要的几类是：

- **Infrastructure Provider**，负责提供计算基础设施，比如虚拟机或物理服务器。
- **Control Plane Provider**，负责提供 Kubernetes 控制面，即 kube-apiserver、kube-scheduler 和 kube-controller-manager 这些组件。
- **Bootstrap Provider**，用来为正在创建的虚拟机和服务器生成 cloud-init 配置。

要上手，你需要安装 Cluster API 本身，以及每类各一个 provider。完整的受支持 provider 列表可以在项目的[文档](https://cluster-api.sigs.k8s.io/reference/providers.html)里找到。

安装时你可以用 `clusterctl` 工具，或者用 [Cluster API Operator](https://github.com/kubernetes-sigs/cluster-api-operator)，后者是更声明式的方式。

## 选择 provider

### Infrastructure provider

要用 KubeVirt 运行 Kubernetes 集群，必须安装 [KubeVirt Infrastructure Provider](https://github.com/kubernetes-sigs/cluster-api-provider-kubevirt)。它让你能在 Cluster API 所在的那个管理集群里，为 worker 节点部署虚拟机。

### Control plane provider

[Kamaji](https://github.com/clastix/kamaji) 项目提供了一套现成方案：把租户集群的 Kubernetes 控制面作为容器跑在管理集群里。这个做法有几个明显优势：

- **成本**：把控制面跑在容器里，就不必为每个集群单独准备控制面节点，从而大幅降低基础设施成本。
- **稳定性**：通过消除复杂的多层部署方案来简化架构。不必先启动一台虚拟机、再在里面安装 etcd 和 Kubernetes 组件，取而代之的是一个简单的控制面，它作为普通应用部署并运行在 Kubernetes 里，由一个 operator 管理。
- **安全**：集群的控制面对最终用户隐藏，降低了组件被攻破的可能性，同时也断掉了用户访问集群证书库的途径。这种「对用户不可见」的控制面组织方式，云厂商经常采用。

> 💡 **译注**：把控制面做成 Pod，改变的不只是成本，还有故障的影响范围。传统方式里，租户集群的控制面跑在自己的虚拟机上，一个集群的 etcd 出问题只影响这一个集群；而在 Kamaji 模式下，所有租户的控制面共享同一个管理集群的调度与网络，一旦管理集群不可用，所有租户集群的 API 同时不可用（尽管已经跑起来的业务 Pod 仍会继续运行）。这就是托管控制面必须接受的取舍：用「租户集群之间的隔离性」换「管理侧的运维效率」。

### Bootstrap provider

用 [Kubeadm](https://github.com/kubernetes-sigs/cluster-api/tree/main/bootstrap) 作为 Bootstrap Provider——这是 Cluster API 里准备集群的标准方式。这个 provider 作为 Cluster API 的一部分开发，只需要一个装好 kubelet 和 kubeadm 的系统镜像，就能生成 cloud-init 和 ignition 两种格式的配置。

值得一提的是，Talos Linux 也支持通过 Cluster API 进行供应，并为此提供了[相应 provider](https://github.com/siderolabs/cluster-api-bootstrap-provider-talos)。尽管[前面的文章](https://kubernetes.io/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-1/)讨论过用 Talos Linux 在裸金属节点上搭建管理集群，但要供应租户集群，Kamaji + Kubeadm 的组合更有优势：它让 Kubernetes 控制面以容器方式部署，从而不需要为控制面实例单独准备虚拟机，管理和成本都更省。

## 它是怎么工作的

Cluster API 里的主要对象是 Cluster 资源，它充当其他所有资源的父对象。通常，这个资源会引用另外两个资源：一个描述**控制面**，一个描述**基础设施**，各自由一个独立的 provider 管理。

与 Cluster 不同，这两个资源并不是标准化的，它们的 kind 取决于你用哪个 provider。

在 Cluster API 里还有一个叫 MachineDeployment 的资源，用来描述一组节点，无论是物理服务器还是虚拟机。这个资源的行为类似 Kubernetes 的标准资源 Deployment、ReplicaSet 和 Pod，提供了声明式描述一组节点并自动扩缩容的机制。

换句话说，MachineDeployment 资源让你可以声明式地描述集群的节点，按照指定的参数和请求的副本数，自动完成它们的创建、删除与更新。

要创建机器，MachineDeployment 会引用两个模板：一个用来生成机器本身，另一个用来生成它的 cloud-init 配置。

这三个对象的关系如下图：

![Cluster API 的对象关系：Cluster 是唯一的父对象，通过 controlPlaneRef 与 infrastructureRef 指向具体 provider 的资源；MachineDeployment 负责描述一组 worker 节点及其副本数。](/images/posts/kubernetes/573-diy-create-your-own-cloud-with-kubernetes-part-3/01-capi-hierarchy.svg)

要用 Cluster API 部署一个新的 Kubernetes 集群，你需要准备下面这组资源：

- 一个通用的 Cluster 资源
- 一个 KamajiControlPlane 资源，负责由 Kamaji 操作的控制面
- 一个 KubevirtCluster 资源，描述集群在 KubeVirt 里的配置
- 一个 KubevirtMachineTemplate 资源，负责虚拟机模板
- 一个 KubeadmConfigTemplate 资源，负责生成 token 与 cloud-init
- 至少一个 MachineDeployment，用来创建一些 worker

把这组资源创建出来之后，你得到的物理布局是这样的——租户集群嵌套在管理集群内部：

![管理集群里套着租户集群：租户的控制面是 Kamaji 管理的 Pod，租户的 worker 是 KubeVirt 虚拟机；存储、负载均衡、GitOps 投递和 CSI 映射都由管理集群侧的组件承担。](/images/posts/kubernetes/573-diy-create-your-own-cloud-with-kubernetes-part-3/02-nested-clusters.svg)

## 打磨集群

多数情况下这就够了，但取决于所用的 provider，你可能还需要其他资源。各类 provider 下需要创建的资源示例可以在 [Kamaji 项目文档](https://github.com/clastix/cluster-api-control-plane-provider-kamaji?tab=readme-ov-file#-supported-capi-infrastructure-providers)里找到。

到这一步，你已经有一个可用的租户 Kubernetes 集群了，但它至今只包含 API worker 和少数几个任何 Kubernetes 集群安装时都自带的核心插件：**kube-proxy** 和 **CoreDNS**。要做到完整集成，你还需要安装几个组件。

要安装额外组件，你可以用单独的 [Cluster API Add-on Provider for Helm](https://github.com/kubernetes-sigs/cluster-api-addon-provider-helm)，或者沿用[前面文章](https://kubernetes.io/blog/2024/04/05/diy-create-your-own-cloud-with-kubernetes-part-1/)里讨论过的 [FluxCD](https://fluxcd.io/)。

在 FluxCD 里创建资源时，可以通过引用 Cluster API 生成的 kubeconfig 来指定目标集群，这样安装就会直接在那个集群里执行。于是 FluxCD 成了一个通用工具：既能管理管理集群里的资源，也能管理用户租户集群里的资源。

下文讨论的是哪些组件？一般来说，这套清单包括以下几项：

### CNI 插件

为了保证租户 Kubernetes 集群里 Pod 之间的通信，必须部署一个 CNI 插件。这个插件创建虚拟网络，让 Pod 能互相访问，传统上以 Daemonset 的形式部署在集群的 worker 节点上。你可以挑任何你觉得合适的 CNI 插件来安装。

### Cloud Controller Manager

Cloud Controller Manager（CCM）的主要任务是把 Kubernetes 与云基础设施提供方的环境集成起来（在你的场景里，就是那个供应了所有租户 Kubernetes worker 的管理 Kubernetes 集群）。它承担的部分任务包括：

1. 当创建了 LoadBalancer 类型的 Service 时，CCM 发起云负载均衡器的创建流程，由它把流量导向你的 Kubernetes 集群。
2. 如果某个节点从云基础设施里被移除，CCM 确保它同样从你的集群里被移除，从而维持集群的当前状态。
3. 使用 CCM 时，节点加入集群会带一个特殊的污点 `node.cloudprovider.kubernetes.io/uninitialized`，这样在需要时可以处理额外的业务逻辑；初始化成功后，这个污点会从节点上移除。

取决于云厂商，CCM 既可以在租户集群内部运行，也可以在外部运行。

[The KubeVirt Cloud Provider](https://github.com/kubevirt/cloud-provider-kubevirt) 被设计成安装在外部父管理集群里。因此在租户集群里创建 LoadBalancer 类型的 Service，会触发在父集群里创建 LoadBalancer Service，再由它把流量导入租户集群。

### CSI Driver

Container Storage Interface（CSI）在与 Kubernetes 里的存储交互时分为两个主要部分：

- **csi-controller**：这个组件负责与云厂商的 API 交互，用来创建、删除、挂载、卸载和扩容卷。
- **csi-node**：这个组件跑在每个节点上，按 kubelet 的请求把卷挂载到 Pod 里。

在使用 [KubeVirt CSI Driver](https://github.com/kubevirt/csi-driver) 的场景里，一个独特的机会出现了：既然 KubeVirt 的虚拟机运行在管理 Kubernetes 集群里，而那里有完整的 Kubernetes API 可用，这就为把 csi-controller 放到用户租户集群之外运行开辟了道路。这个做法在 KubeVirt 社区很流行，有几个关键优势：

- **安全**：这种方式对最终用户隐藏了内部的云 API，只通过 Kubernetes 接口提供资源访问，从而降低了从用户集群直接访问管理集群的风险。
- **简单方便**：用户不必在自己集群里管理额外的控制器，架构更简单，管理负担更小。

不过 csi-node 必须跑在租户集群内部，因为它直接与每个节点上的 kubelet 交互。这个组件负责把卷挂载和卸载到 Pod 里，需要与集群节点上发生的过程紧密集成。

KubeVirt CSI Driver 扮演的是卷订购的代理：当租户集群里创建了一个 PVC，管理集群里就会创建一个 PVC，然后创建出来的 PV 被连接到虚拟机上。

### Cluster Autoscaler

[Cluster Autoscaler](https://github.com/kubernetes/autoscaler) 是个通用组件，可以与各种云 API 配合，与 Cluster API 的集成只是它可用功能之一。要正确配置，它需要访问两个集群：租户集群，用来跟踪 Pod 并判断是否需要新增节点；以及管理 Kubernetes 集群，在那里与 MachineDeployment 资源交互并调整副本数。

虽然 Cluster Autoscaler 通常运行在租户 Kubernetes 集群内部，但在这种场景下，出于前面同样的理由，建议把它装在外部。这个做法更易维护，也更安全，因为它阻止了租户集群的用户访问管理集群的管理 API。

### Konnectivity

还有一个我想提的额外组件：[Konnectivity](https://kubernetes.io/docs/tasks/extend-kubernetes/setup-konnectivity/)。你之后很可能需要它，才能让 webhook 和 API 聚合层在你的租户 Kubernetes 集群里正常工作。这个话题在我之前的[一篇文章](https://kubernetes.io/blog/2021/12/22/kubernetes-in-kubernetes-and-pxe-bootable-server-farm/#webhooks-and-api-aggregation-layer)里有详细讨论。

与上面这些组件不同，Kamaji 让你可以轻松启用 Konnectivity，并把它当作租户集群的核心组件之一来管理，和 kube-proxy、CoreDNS 并列。

下图把「哪些组件放租户集群、哪些放外面」这一判断摆在一起：

![组件摆放的分界线：kube-proxy、CoreDNS、CNI 与 csi-node 必须在租户集群里；凡是能通过 Kubernetes API 完成的事——CCM、CSI controller、Cluster Autoscaler——都外置到管理集群。](/images/posts/kubernetes/573-diy-create-your-own-cloud-with-kubernetes-part-3/03-component-placement.svg)

> 💡 **译注**：为什么 csi-node 必须留在租户集群，而 csi-controller 可以搬走？因为这两者的「工作对象」不同：csi-controller 只跟云 API 打交道，它创建、挂载、扩容的卷都在管理集群侧，用户完全不需要知道它的存在；而 csi-node 要对**节点本地**的 kubelet 负责，把卷真正 mount 进容器的命名空间，这个动作只能发生在节点上。理解了这条分界，你就会发现 CCM、Cluster Autoscaler 的外置也是同一个逻辑：只要组件不碰节点本地资源，把它挪到用户看不见的地方就是纯粹的收益。

## 结语

现在你有了一个功能完整的 Kubernetes 集群，具备动态扩缩容、自动供应卷和负载均衡的能力。

接下来你可能会想从租户集群采集指标和日志，但那超出了本文的范围。

当然，部署一个 Kubernetes 集群所需的全部组件可以打包成一个 Helm chart，作为统一应用部署。我们正是这样在开放 PaaS 平台 [Cozystack](https://cozystack.io/) 上实现一键部署托管 Kubernetes 集群的，你可以在那里免费试用本文描述的所有技术。

---

## 总结

- **Cluster API 的价值在接口而非实现**：Cluster 只规定「有一个控制面、有一套基础设施」，具体是什么由 provider 决定；于是同一套描述可以落在 KubeVirt、AWS 或裸金属上。
- **Kamaji 把控制面从「节点」降级为「Pod」**：这带来成本、稳定性、安全三方面收益，代价是控制面必须依赖管理集群存活——租户集群的可用性与管理集群绑定，这是要接受的边界。
- **六类资源描述一个集群**：Cluster、KamajiControlPlane、KubevirtCluster、KubevirtMachineTemplate、KubeadmConfigTemplate、MachineDeployment，缺一不可。
- **组件摆放的标准只有一条**：不碰节点本地资源就外置。CCM、csi-controller、Cluster Autoscaler 都在管理集群；csi-node、CNI、kube-proxy、CoreDNS 必须在租户集群。
- **Konnectivity 容易被漏掉**：控制面与 worker 分居两地时，webhook 和 API 聚合层需要一条反向隧道回连；Kamaji 把它做成了核心组件，省掉不少手工配置。
- 一句话概括：所谓托管 Kubernetes，就是把控制面搬到用户看不见的地方，同时让用户在自己的 worker 上保留完整的 Kubernetes 体验。