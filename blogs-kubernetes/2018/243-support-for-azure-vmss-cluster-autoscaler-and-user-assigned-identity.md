# Azure VMSS、Cluster Autoscaler 与 User Assigned Identity 支持

> 原文标题：Support for Azure VMSS, Cluster-Autoscaler and User Assigned Identity
> 原文链接：https://kubernetes.io/blog/2018/10/08/support-for-azure-vmss-cluster-autoscaler-and-user-assigned-identity/
> 发布日期：2018-10-08

---

## 核心要点

- Kubernetes v1.12 中，Azure **VMSS（虚拟机规模集）** 与 **cluster-autoscaler** 双双进入 GA，**User Assigned Identity** 以预览特性提供。
- VMSS 支持落在 Azure cloud provider 的四类接口上：LoadBalancer、Instances、Zones、Routes，卷插件的 attach/detach 也被改成在 VMSS 实例级别操作。
- 集群从 `/etc/kubernetes/azure.json` 里的 `VMType: "vmss"` 判断该实例化哪套实现；`kubectl get nodes` 的节点名与规模集实例名并不相同，要用 `ProviderID` 对齐（末尾的 `/virtualMachines/0` 就是 InstanceId）。
- cluster-autoscaler 自身作为一个 Pod 跑在集群内，主循环按扫描间隔运行，扩缩容动作全部下沉给 cloud provider 组件执行；缩容前会先 drain 节点。
- 当前已支持：VMSS master/worker、VMSS worker + Availability Set master 混合、单 VM 挂盘、Azure Disk 与 Azure File、可用区（Alpha）。
- User Assigned Identity 免去 Service Principal 的凭据轮转负担，同时把「用哪个身份」的控制权交给用户——可以预先建好身份并授予 Key Vault 或存储账户访问权。

## 导读

这是 Kubernetes v1.12 发布周期里关于 Azure 支持的一篇综述，把三件互相咬合的事讲在一起：VMSS 作为节点载体进入 GA、cluster-autoscaler 在这套载体上稳定工作、以及集群组件如何用 User Assigned Identity 向 Azure 认证。文章的价值不在于 API 细节，而在于把「cloud provider 抽象层如何映射到 Azure 的具体资源」摊开——四个接口各自负责什么、`azure.json` 里哪些字段决定行为、缩容时为什么必须先 drain。对在 Azure 上自建（acs-engine）或托管（AKS）运行有状态负载的团队，这篇可以作为理解扩容链路与身份链路的入口。

---

## 引言

在 Kubernetes v1.12 中，Azure 虚拟机规模集（VMSS）与 cluster-autoscaler 都已经达到 General Availability（GA），User Assigned Identity 则可作为预览特性使用。

*Azure VMSS 让你能够创建和管理一批完全一致、带负载均衡的 VM，它们会依据需求或预设的时间表自动增加或减少。这使得管理并扩缩多台 VM 变得容易，从而提供高可用性与应用韧性，非常适合容器工作负载这类大规模应用 [[1]](https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/overview)。*

cluster autoscaler 则允许根据负载情况自动调整 Kubernetes 集群的规模。

v1.12 带来的另一个令人兴奋的特性，是可以在 Kubernetes 集群上使用 User Assigned Identity [[12]](https://learn.microsoft.com/en-us/azure/active-directory/managed-identities-azure-resources/overview)。

本文将对 Azure 上的 VMSS、cluster autoscaler 与 user assigned identity 这三个特性做一个简要概览。

## VMSS

Azure 的虚拟机规模集（VMSS）特性让用户能够从一份集中的配置自动创建 VM、通过 L4 与 L7 负载均衡提供流量分发、借助可用区实现高可用，并提供大规模 VM 实例等能力。

VMSS 由一组虚拟机组成，这些虚拟机彼此完全一致，可以在组这一层级上统一管理与配置。关于 Azure 本身这项特性的更多细节，可见以下链接 [[1]](https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/overview)。

在 Kubernetes v1.12 中，客户可以用 VMSS 实例来创建 k8s 集群，并利用 VMSS 的各项特性。

## Azure 上的集群组件

一般而言，Azure 中一个独立的 Kubernetes 集群由以下几部分组成：

- 计算——VM 本身及其属性。
- 网络——包括 IP 与负载均衡器。
- 存储——与 VM 关联的磁盘。

## 计算

云端 k8s 集群的计算部分由 VM 构成。这些 VM 由 acs-engine 或 AKS（在托管服务的情况下）之类的部署工具创建，最终在上面运行各类系统守护进程，例如 kubelet、kube-api server 等——在某些版本里以进程形式运行，在另一些版本里则以 docker 容器的形式运行。

## 网络

在 Azure 的 Kubernetes 集群中，多种网络组件被组合在一起，以提供用户所需的功能。它们通常包括网络接口、网络安全组、公网 IP 资源、VNET（虚拟网络）、负载均衡器等。

## 存储

Kubernetes 集群构建在 Azure 中创建的磁盘之上。在典型配置里，我们用托管磁盘承载常规的操作系统镜像，另有一块独立磁盘用于 etcd。

## Cloud provider 组件

Kubernetes 的 cloud provider 接口提供了与云交互的能力，用于管理云上特有的资源，例如公网 IP 与路由。关于这些组件的一份很好的概览见 [[2]](/docs/concepts/architecture/cloud-controller/)。在 Azure 的 Kubernetes 集群中，Kubernetes 的交互会经过 Azure cloud provider 这一层，再去调用云中运行的各项服务。

K8s 的 cloud provider 实现大体上可以划分为以下几个需要实现的组件接口：

1. Load Balancer
2. Instances
3. Zones
4. Routes

除上述接口之外，来自 cloud provider 的存储服务是通过卷插件（volume plugin）这一层接入的。

> 💡 **译注**：为什么要强调「cloud provider 是接口」而不是「azure 这个 provider」？因为这四个接口是 Kubernetes 唯一认识的东西——它并不知道 VMSS、可用性集这些 Azure 概念存在。所谓「对 VMSS 的支持」，本质上是在 `Instances` 的背后把「列出 VM」换成「列出规模集实例」、在 `Zones` 的背后把可用区信息挂到每个实例标签上。接口不变，实现可替换，这是 Kubernetes 能在各家云上长成同一个形状的原因。

## Azure cloud provider 的实现与 VMSS

在 Azure cloud provider 中，针对我们实现的每一种集群类型，都有一个需要指定的 VMType 选项。就 VMSS 而言，VM 类型是 `vmss`。部署软件（acs-engine，将来是 AKS 等）会把这些值写入 `/etc/kubernetes/azure.json` 文件。基于这个类型，会实例化不同的实现 [[3]](https://github.com/kubernetes/kubernetes/blob/release-1.17/staging/src/k8s.io/legacy-cloud-providers/azure/azure_vmss.go)。

load balancer 接口提供了访问底层 cloud provider 负载均衡服务的入口。负载均衡器的信息以及针对它们的控制操作，是 Kubernetes 处理托管在集群上的 Service 所必需的。对于 VMSS 支持，相关改动确保 VMSS 实例按需被纳入负载均衡器后端池。

instances 接口帮助 cloud controller 从 cloud provider 层获取节点的各类详情。例如节点的 IP 地址、实例 id 等信息，都是 controller 通过 cloud provider 层注册给它的 instances 接口取得的。在 VMSS 支持的情况下，我们会向 VMSS 服务查询实例相关信息。

zones 接口帮助 cloud controller 获取每个节点的可用区信息。调度器可以据此把 Pod 分散到不同的可用区。它也是支持拓扑感知动态供给特性（例如 AzureDisk）所必需的。每个 VMSS 实例都会被标注上它当前所在的可用区与区域（region）。

routes 接口帮助 cloud controller 为 Pod 网络配置更高级的路由。例如，会为每个节点设置一条路由：前缀是该节点的 podCIDR，下一跳是该节点的内部 IP。在 VMSS 支持的情况下，下一跳就是 VMSS 虚拟机的内部 IP 地址。

Azure 卷插件的接口也为了配合 VMSS 而做了修改。例如，对 AzureDisk 的 attach/detach 已被改为在 VMSS 实例这一级别执行这些操作。

## 在 Azure 上搭建 VMSS 集群

以下链接 [[4]](https://github.com/Azure/acs-engine/blob/master/docs/kubernetes/deploy.md) 给出了一个用 acs-engine 创建 Kubernetes 集群的示例。

```
acs-engine deploy --subscription-id <subscription id> \
    --dns-prefix <dns> --location <location> \
    --api-model examples/kubernetes.json
```

API model 文件提供了 acs-engine 用于创建集群的各种配置。这里的 API model [[5]](https://github.com/Azure/acs-engine/blob/master/examples/kubernetes-vmss/kubernetes.json) 提供了一份很好的起步配置，用于搭建 VMSS 集群。

VMSS 集群创建完成后，可以执行下面这些步骤来进一步了解集群的搭建情况。以下是用上述命令创建的集群上执行 `kubectl get nodes` 的输出：

```
$ kubectl get nodes
NAME                                 STATUS    ROLES     AGE       VERSION
k8s-agentpool1-92998111-vmss000000   Ready     agent     1h        v1.12.0-rc.2
k8s-agentpool1-92998111-vmss000001   Ready     agent     1h        v1.12.0-rc.2
k8s-master-92998111-0                Ready     master    1h        v1.12.0-rc.2
```

这个集群由两个工作节点和一个 master 组成。那么，用 Azure 的术语来看，怎么知道哪个节点对应哪个实例呢？在 VMSS 列表中，我们只能看到一个规模集：

```
$ az vmss list -o table -g k8sblogkk1
Name                          ResourceGroup    Location    Zones      Capacity  Overprovision    UpgradePolicy
----------------------------  ---------------  ----------  -------  ----------  ---------------  ---------------
k8s-agentpool1-92998111-vmss  k8sblogkk1       westus2                       2  False            Manual
```

我们在 `kubectl get nodes` 输出里看到的那些 agent 节点，都是这个规模集的一部分。可以用下面的命令列出该虚拟机规模集中的实例：

```
$ az vmss list-instances -g k8sblogkk1 -n k8s-agentpool1-92998111-vmss -o table
  InstanceId  LatestModelApplied    Location    Name                            ProvisioningState    ResourceGroup    VmId
------------  --------------------  ----------  ------------------------------  -------------------  ---------------  ------------------------------------
           0  True                  westus2     k8s-agentpool1-92998111-vmss_0  Succeeded            K8SBLOGKK1       21c57d6c-9c8f-4a62-970f-63ed0fcba53f
           1  True                  westus2     k8s-agentpool1-92998111-vmss_1  Succeeded            K8SBLOGKK1       840743b9-0076-4a2e-920e-5ba9da296665
```

节点名与规模集里的实例名并不一致，但如果执行下面的命令查看 `providerID`，就能找到与实例名对应的节点：

```
$  kubectl describe nodes k8s-agentpool1-92998111-vmss000000| grep ProviderID
ProviderID:                  azure:///subscriptions/<subscription id>/resourceGroups/k8sblogkk1/providers/Microsoft.Compute/virtualMachineScaleSets/k8s-agentpool1-92998111-vmss/virtualMachines/0
```

## 当前状态与未来

目前支持以下内容：

1. VMSS master 节点与 worker 节点
2. worker 节点用 VMSS、master 节点用可用性集（Availability Set）的组合
3. 按 VM 挂盘（per vm disk attach）
4. Azure Disk 与 Azure File 支持
5. 可用区（Alpha）

未来将支持以下内容：

1. 支持 VMSS 的 AKS
2. 按 VM 实例分配公网 IP

## Cluster Autoscaler

一个 Kubernetes 集群由节点组成。这些节点可以是虚拟机、裸金属服务器，甚至可以是虚拟节点（virtual kubelet）。为了避免在 Kubernetes 生态的各种排列组合里迷路 ;-)，我们这里只考虑一种情况：集群由托管在云上（例如 Azure、Google 或 AWS）的虚拟机组成。这实际上意味着，你可以获得一批运行 Kubernetes agent 的虚拟机，以及一个运行 API server 等 k8s 服务的 master 节点。更详细的 k8s 架构说明见 [[11]](/docs/concepts/architecture/)。

集群需要多少节点取决于集群上的工作负载。负载上升时需要增加节点，负载回落后又需要减少节点并清理不再使用的资源。一种处理方式是手动扩容集群中的节点、在需求下降时手动缩容。但这件事不该自动完成吗？这个问题的答案就是 cluster autoscaler（CA）。

cluster autoscaler 本身以 Pod 的形式运行在 Kubernetes 集群内。下图展示了相对于 k8s 集群的这套设置的总体结构：

{{< figure src="/images/posts/kubernetes/243-support-for-azure-vmss-cluster-autoscaler-and-user-assigned-identity/01-ca-arch.svg"
    caption="cluster-autoscaler 以 Pod 形式运行在集群内，经 API server 观察节点与 Pending Pod，具体扩缩容动作交给 cloud provider 组件落到 Azure 资源上。" >}}

由于 cluster autoscaler 是 k8s 集群内的一个 Pod，它可以使用 in-cluster 配置与 Kubernetes go client [[10]](https://github.com/kubernetes/client-go) 访问 API server。

## 内部机制

API server 是管理 k8s 集群状态的中央服务，它借助一个后端存储（etcd 数据库）工作，运行在管理节点上，或者在托管服务（如 AKS）的情况下运行在云中。集群内任何组件想要了解集群状态——比如集群里注册了哪些节点——都得联系 API server。

为了简化讨论，我们把 CA 的功能拆成三块来看：控制循环本身、下发给 cloud provider 的操作、以及决定扩不扩容的判断逻辑。

CA 的主体是一个控制循环，它在每个扫描间隔（scan interval）都会运行。这个循环负责更新 autoscaler 的指标与健康探针。在进入这个循环之前，autoscaler 会执行多种操作，例如通过 Kubernetes leader election 竞争 leader 状态。主循环会初始化 static autoscaler 组件，该组件则依据传给 CA 的参数初始化底层的 cloud provider。

CA 为管理集群状态而执行的各类操作会下沉到 cloud provider 组件。有些操作——例如增加目标规模、减小目标规模——会使得 cloud provider 组件在内部与云服务通信，执行增加节点或删除节点之类的动作。这些操作作用于集群中的一组节点。static autoscaler 还会通过查询 API server 来跟踪系统状态：用 list pods、list nodes 之类的操作获取这些信息。

扩容决策基于仍未调度的 Pod，以及一系列检查与平衡条件。可以释放的节点会先从集群中删除，再从云上删除。cluster autoscaler 在扩容与缩容前都会施加检查与平衡——例如刚刚加入的节点会被特别对待。删除过程中节点会被 drain，以确保正在运行的 Pod 不受打断。

下图是这个扫描循环的骨架：

{{< figure src="/images/posts/kubernetes/243-support-for-azure-vmss-cluster-autoscaler-and-user-assigned-identity/02-ca-loop.svg"
    caption="CA 主循环每个扫描间隔跑一次：先看有没有 Pending Pod 决定扩容，再看哪些节点可以安全腾空决定缩容，动作最终由 cloud provider 落地。" >}}

## 在 Azure 上部署 CA

cluster-autoscaler 作为 acs-engine 的 add-on 提供。以下链接 [[15]](https://github.com/Azure/acs-engine/tree/master/examples/addons/cluster-autoscaler) 有一个示例配置文件，用于在 acs-engine 中部署 autoscaler。以下链接 [[8]](https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/cloudprovider/azure/README.md) 则给出了手动逐步完成同样部署的细节。

在 acs-engine 的情况下，我们使用常规命令行来部署：

```
acs-engine deploy --subscription-id <subscription id> \
    --dns-prefix <dns> --location <location> \
    --api-model examples/kubernetes.json
```

主要区别在于 [[15]](https://github.com/Azure/acs-engine/tree/master/examples/addons/cluster-autoscaler) 中配置文件里的下面这几行，它们确保 CA 被作为 addon 部署：

```
"addons": [
          {
            "name": "cluster-autoscaler",
            "enabled": true,
            "config": {
              "minNodes": "1",
              "maxNodes": "5"
            }
          }
        ]
```

上面 json 中的 config 段可以用来向 cluster autoscaler 这个 Pod 提供配置，例如像上面那样的最小与最大节点数。

部署完成后，可以看到 cluster-autoscaler Pod 被部署在 system 命名空间中：

```
$kubectl get pods -n kube-system  | grep autoscaler
cluster-autoscaler-7bdc74d54c-qvbjs             1/1       Running             1          6m
```

以下是来自一个样例集群的 CA configmap 与事件输出：

```
$kubectl -n kube-system describe configmap cluster-autoscaler-status
Name:         cluster-autoscaler-status
Namespace:    kube-system
Labels:       <none>
Annotations:  cluster-autoscaler.kubernetes.io/last-updated=2018-10-02 01:21:17.850010508 +0000 UTC

Data
====
status:
----
Cluster-autoscaler status at 2018-10-02 01:21:17.850010508 +0000 UTC:
Cluster-wide:
  Health:      Healthy (ready=3 unready=0 notStarted=0 longNotStarted=0 registered=3 longUnregistered=0)
               LastProbeTime:      2018-10-02 01:21:17.772229859 +0000 UTC m=+3161.412682204
               LastTransitionTime: 2018-10-02 00:28:49.944222739 +0000 UTC m=+13.584675084
  ScaleUp:     NoActivity (ready=3 registered=3)
               LastProbeTime:      2018-10-02 01:21:17.772229859 +0000 UTC m=+3161.412682204
               LastTransitionTime: 2018-10-02 00:28:49.944222739 +0000 UTC m=+13.584675084
  ScaleDown:   NoCandidates (candidates=0)
               LastProbeTime:      2018-10-02 01:21:17.772229859 +0000 UTC m=+3161.412682204
               LastTransitionTime: 2018-10-02 00:39:50.493307405 +0000 UTC m=+674.133759650

NodeGroups:
  Name:        k8s-agentpool1-92998111-vmss
  Health:      Healthy (ready=2 unready=0 notStarted=0 longNotStarted=0 registered=2 longUnregistered=0 cloudProviderTarget=2 (minSize=1, maxSize=5))
               LastProbeTime:      2018-10-02 01:21:17.772229859 +0000 UTC m=+3161.412682204
               LastTransitionTime: 2018-10-02 00:28:49.944222739 +0000 UTC m=+13.584675084
  ScaleUp:     NoActivity (ready=2 cloudProviderTarget=2)
               LastProbeTime:      2018-10-02 01:21:17.772229859 +0000 UTC m=+3161.412682204
               LastTransitionTime: 2018-10-02 00:28:49.944222739 +0000 UTC m=+13.584675084
  ScaleDown:   NoCandidates (candidates=0)
               LastProbeTime:      2018-10-02 01:21:17.772229859 +0000 UTC m=+3161.412682204
               LastTransitionTime: 2018-10-02 00:39:50.493307405 +0000 UTC m=+674.133759650

Events:
  Type    Reason          Age   From                Message
  ----    ------          ----  ----                -------
  Normal  ScaleDownEmpty  42m   cluster-autoscaler  Scale-down: removing empty node k8s-agentpool1-92998111-vmss000002
```

从事件中可以看到，由于这个集群上没有负载，cluster autoscaler 执行了缩容并删除了一个节点。本例中 configmap 的其余内容表明 autoscaler 此刻没有进一步的动作。

## 当前状态与未来

cluster autoscaler 目前支持四种 VM 类型：standard（VMAS）、VMSS、ACS 与 AKS。未来，cluster autoscaler 会被集成进 AKS 产品，让用户一键即可启用。

## User Assigned Identity

为了让 Kubernetes 集群组件能够安全地与云服务通信，它需要向 cloud provider 做认证。在此之前的 Azure Kubernetes 集群里，这件事通过两种方式完成——Service Principal 或 Managed Identity。使用 service principal 时，凭据被存储在集群内部，因此用户需要承担密码轮转等负担来配合这种模型。托管服务身份（managed service identity）则把这部分负担从用户身上拿走，直接管理服务实例 [[12]](https://learn.microsoft.com/en-us/azure/active-directory/managed-identities-azure-resources/overview)。

托管身份有两种：system assigned 与 user assigned。在 system assigned 身份的情况下，Kubernetes 集群中的每台 VM 在创建时都会被分配一个托管身份。这个身份被需要访问 Azure 资源的各个 Kubernetes 组件使用，例如获取/更新负载均衡配置、获取/更新 VM 信息等操作。使用 system assigned 托管身份时，用户对分配给底层 VM 的身份没有任何控制权——由系统自动分配，这降低了用户的灵活性。

在 v1.12 中，我们为 Kubernetes 带来了 user assigned 托管身份支持。有了这项支持，用户既不必管理任何密码，同时又能灵活地管理集群所使用的身份。例如，如果用户需要允许某个集群访问特定的存储账户或 Azure key vault，可以预先创建 user assigned identity 并授予 key vault 访问权限。

## 内部机制

为了理解内部机制，我们聚焦于用 acs-engine 创建的集群。这也可以用其它方式配置，但基本的交互模式是一样的。

acs-engine 用所需的配置搭好集群。`/etc/kubernetes/azure.json` 文件为集群组件（例如 kube-apiserver）提供了一种获取「如何访问云资源」这一配置的途径。在 user managed identity 集群中，有一个键为 `UserAssignedIdentityID` 的值，它填的是 acs-engine 创建、或用户提供的 user assigned identity 的 client id，取决于实际情况。Azure 上为 Kubernetes 做认证的代码可以在这里找到 [[14]](https://github.com/kubernetes/kubernetes/blob/release-1.17/staging/src/k8s.io/legacy-cloud-providers/azure/auth/azure_auth.go)。这段代码使用 Azure 的 adal 包完成认证，以便访问云中的各类资源。在 user assigned identity 的情况下，会发起以下 API 调用来获取新 token：

```
adal.NewServicePrincipalTokenFromMSIWithUserAssignedID(msiEndpoint,
env.ServiceManagementEndpoint,
config.UserAssignedIdentityID)
```

该调用会打到 instance metadata service 或 VM extension [[12]](https://learn.microsoft.com/en-us/azure/active-directory/managed-identities-azure-resources/overview)，以获取随后用于访问各类资源的 token。

这条认证链路如下：

{{< figure src="/images/posts/kubernetes/243-support-for-azure-vmss-cluster-autoscaler-and-user-assigned-identity/03-identity-chain.svg"
    caption="集群组件不再持有长期凭据：azure.json 里只放 UserAssignedIdentityID，token 由 IMDS 或 VM extension 按需签发，再拿去访问 ARM。" >}}

## 用 user assigned identity 搭建集群

随着 v1.12 中的上游支持落地，acs-engine 现在也支持创建使用 user assigned identity 的集群。这里的 json 配置文件 [[13]](https://github.com/Azure/acs-engine/tree/master/examples/kubernetes-msi-userassigned) 可以用来创建一个带 user assigned identity 的集群。创建 VMSS 集群所用的那套步骤，同样可以用来创建带 user assigned identity 的集群。

```
acs-engine deploy --subscription-id <subscription id> \
    --dns-prefix <dns> --location <location> \
    --api-model examples/kubernetes-msi-userassigned/kube-vmss.json
```

这里主要的配置值如下：

```
"useManagedIdentity": true
"userAssignedID": "acsenginetestid"
```

第一个 `useManagedIdentity` 告诉 acs-engine 我们将使用 managed identity 扩展，它会安装并配置托管身份工作所需的包与扩展。第二个 `userAssignedID` 则提供了要与集群一起使用的用户身份信息。

## 当前状态与未来

目前我们支持在通过 acs-engine 部署集群时创建 user assigned identity。未来这将成为 AKS 的一部分。

## 参与进来

关于 Azure 相关的讨论——请查看 [[6]](https://github.com/kubernetes/community/tree/master/sig-azure) 上的 Azure SIG 页面，并加入 [#sig-azure](https://kubernetes.slack.com/messages/sig-azure) Slack 频道。

关于 CA，请查看这里的 Autoscaler 项目 [[7]](http://www.github.com/kubernetes/autoscaler)，并加入 [#sig-autoscaling](https://kubernetes.slack.com/messages/sig-autoscaling) Slack 参与讨论。

关于 acs-engine（非托管的那种）在 Azure 上的文档可见 [[9]](https://github.com/Azure/acs-engine)。关于 Azure Kubernetes Service（AKS）这一托管服务的更多细节见 [[5]](https://learn.microsoft.com/en-us/azure/aks/)。

## 参考资料

1. <https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/overview>
2. /docs/concepts/architecture/cloud-controller/
3. <https://github.com/kubernetes/kubernetes/blob/release-1.17/staging/src/k8s.io/legacy-cloud-providers/azure/azure_vmss.go>
4. <https://github.com/Azure/acs-engine/blob/master/docs/kubernetes/deploy.md>
5. <https://learn.microsoft.com/en-us/azure/aks/>
6. <https://github.com/kubernetes/community/tree/master/sig-azure>
7. <https://github.com/kubernetes/autoscaler>
8. <https://github.com/kubernetes/autoscaler/blob/master/cluster-autoscaler/cloudprovider/azure/README.md>
9. <https://github.com/Azure/acs-engine>
10. <https://github.com/kubernetes/client-go>
11. /docs/concepts/architecture/
12. <https://learn.microsoft.com/en-us/azure/active-directory/managed-identities-azure-resources/overview>
13. <https://github.com/Azure/acs-engine/tree/master/examples/kubernetes-msi-userassigned>
14. <https://github.com/kubernetes/kubernetes/blob/release-1.17/staging/src/k8s.io/legacy-cloud-providers/azure/auth/azure_auth.go>
15. <https://github.com/Azure/acs-engine/tree/master/examples/addons/cluster-autoscaler>

## 总结

- **三件事的边界要分清**：VMSS 解决「节点从哪来、怎么批量管」，cluster-autoscaler 解决「要几个节点」，User Assigned Identity 解决「集群凭什么去调 Azure API」。它们各自独立发布，但在一个自建集群里必须同时配对才跑得通。
- **cloud provider 是抽象层，不是部署工具**：LoadBalancer / Instances / Zones / Routes 四个接口把 Kubernetes 的资源模型翻译成 Azure 资源；VMSS 支持的本质就是给这四层各写一套 VMSS 实现，顺手把卷插件的 attach/detach 降到实例粒度。
- **节点名不等于实例名**：`kubectl get nodes` 里的 `...-vmss000000` 与规模集实例 `...-vmss_0` 是两套命名，跨工具排障请用 `ProviderID` 对齐，末尾的 `virtualMachines/<N>` 就是 InstanceId。
- **缩容是有代价的动作**：CA 先判断节点是否「可释放」，再 drain 才能删；刚加入的节点会被特殊对待。把 `minNodes` 设得太低，或者给节点加了一堆刚性的 affinity / taint，都会让缩容候选始终为空（configmap 里的 `NoCandidates`）。
- **身份模型的取舍**：system assigned 省事但没有控制权，user assigned 多一步「预先建身份 + 授权」，换来的是可以按集群精细授权（例如只给某个 Key Vault）。代价是 `UserAssignedIdentityID` 必须和集群实际使用的身份对得上，配错时表现为认证失败而非配置报错。
- 一句话：v1.12 让 Azure 上的 Kubernetes 有了「能自动扩缩的 VMSS 节点池 + 免密码轮转的集群身份」，但仍处在「acs-engine 手动配置」的阶段，AKS 的一键体验要等到后续版本。
