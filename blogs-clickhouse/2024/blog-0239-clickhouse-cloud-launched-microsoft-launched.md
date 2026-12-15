# 在 Microsoft Azure 上构建 ClickHouse Cloud

> 原文标题：Building ClickHouse Cloud on Microsoft Azure
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-launched-microsoft-launched
> 发布日期：2024-06-25
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Cloud 在 **2024 年 6 月** 于 Azure 上正式 GA，加上 2022 年 12 月的 AWS 与随后的 GCP，三大云厂商全部覆盖；架构为「shared everything + 存储计算分离」，Control Plane 只有一套（在 AWS 上），只有 Data Plane 因云而异。
- Azure 的四级资源层级（Tenants / Management Groups / Subscriptions / Resource Groups）叠加硬配额——单订阅 **980** 个 resource group、**500** 个 storage account（默认 250）——逼出了「按客户随机分配订阅池」的设计，否则一个区域最多只能放 980 个客户。
- 用「cell」做区域内的分片，每个 cell 有独立网络与 Kubernetes 集群，靠 DNS 把客户端连接导到对应 cell，扩容对终端客户不可见。
- Azure NAT Gateway 是 zonal 资源，为避开单 AZ 故障放大到整区域，改成每 AZ 一个子网 + 一个 NAT Gateway，AKS 节点组从 1 个变成 3 个、子网数量随之膨胀。
- 为支持 Azure SDK v1.8 的 Workload Identity，把 ClickHouse 从 boringssl 迁到 **OpenSSL 3.2**——3.0 不支持加密编解码器所依赖的 AES-GCM-SIV 密码。
- ClickBench 结果：hot run 下 Azure 是三云中最快的；cold run 下快于 GCP、慢于 AWS。

## 导读

这篇文章回答的是「把一套已经跑在 AWS/GCP 上的托管数据库搬到 Azure，究竟哪些地方搬不动」。作者按组件逐个拆：资源层级、资源配额、网络、Kubernetes、对象存储读写、TLS 库，最后用 ClickBench 给出性能结论。读者能拿到的不只是 Azure 的若干冷知识，更是一份「跨云复用架构时，抽象层应该画在哪里」的实践记录——哪些能抽象、哪些必须按云适配，文中都给了具体理由。

---

我们很高兴宣布 [ClickHouse Cloud 在 Azure 上正式 GA](/blog/clickhouse-cloud-is-now-generally-available-on-microsoft-azure)。

本文会详细讨论我们如何构建这项新服务，包括遇到的挑战以及我们如何解决它们。

## ClickHouse Cloud 简史

我们于 2022 年 12 月在 AWS 上[发布了 ClickHouse Cloud](https://clickhouse.com/blog/clickhouse-cloud-generally-available)。仅几个月后，我们就扩展到支持 [GCP](https://clickhouse.com/blog/clickhouse-cloud-on-google-cloud-platform-gcp-is-generally-available) 上的 ClickHouse Cloud。Azure 的发布对我们是一个有意义的里程碑，因为 ClickHouse Cloud 现在已在三大主流云厂商上可用。

## ClickHouse Cloud 的架构

接下来几节，我们先描述 ClickHouse Cloud 的架构与组件，再讨论 Azure 特有的差异。

在 ClickHouse Cloud 中，我们采用「shared everything」架构，并做到「存储与计算分离」。这意味着存储与计算解耦，可以分别扩容。我们用对象存储（例如 Azure Blob storage）作为分析数据的主存储，本地盘只用于缓存、元数据和临时存储。

这套架构在设计上尽可能对云服务提供商（**CSP**）中立，以便在 AWS、GCP、Azure 等不同 CSP 之间复用。

下图描述了这一点：

![00_azure.png](https://clickhouse.com/uploads/00_azure_d529ca9f37.png)

## ClickHouse Cloud 的组件

ClickHouse Cloud 的组件最好描述为两个不同且相互独立的逻辑单元：

1. **Control Plane（控制面）**——「面向用户」的一层：这是 UI 与 API 层，让用户在云上执行运维操作、获取对其 ClickHouse 服务的访问权，并与数据交互。
2. **Data Plane（数据面）**——「面向基础设施」的部分：负责管理和编排物理 ClickHouse 集群的功能，包括资源分配、开通、更新、扩缩容、负载均衡、不同租户之间的服务隔离、备份恢复，以及可观测性与计量（采集用量数据）。

下图展示了这些 ClickHouse Cloud 组件及其交互关系。

![01_azure.png](https://clickhouse.com/uploads/01_azure_a166bdca5c.png)

我们的 Control Plane 构建在 AWS 上，与位于 AWS、GCP、Azure 的 Data Plane 交互。我们并没有为每个 CSP 各建一套 Control Plane。正因如此，本文余下部分将聚焦 Data Plane 的架构。

## 多云——Azure

我们把 ClickHouse Cloud 设计成对 CSP 中立。总体而言，这一点对三大 CSP（**AWS/GCP/Azure**）都成立。然而每个 CSP 也都有自己的古怪之处和差异。因此，我们的架构中有些地方必须适配底层 CSP。本节讨论我们在把架构适配到 Azure 时遇到的一些挑战。

### ClickHouse Cloud 中的 CSP 组件

如上图所示，我们的 Data Plane 由几个关键组件构成：

1. **计算**：我们用托管 Kubernetes，如 [AWS EKS](https://aws.amazon.com/eks/)/[GCP GKE](https://cloud.google.com/kubernetes-engine?hl=en)/[Azure AKS](https://azure.microsoft.com/en-us/products/kubernetes-service)，作为 ClickHouse 集群的计算层。我们用 Kubernetes namespace 加 Cilium 来为客户做租户隔离。
2. **存储**：我们用对象存储，如 [AWS S3](https://aws.amazon.com/s3/?nc2=h_ql_prod_st_s3)/[GCP Cloud Storage](https://cloud.google.com/storage?hl=en)/[Azure Blob Storage](https://azure.microsoft.com/en-us/products/storage/blobs)，存放 ClickHouse 集群中的数据。每个 ClickHouse 集群都有自己专用的存储，以实现租户隔离。
3. **网络**：每个区域的 ClickHouse Cloud 基础设施都运行在一个私有的、逻辑隔离的虚拟网络内，该区域内所有计算都通过这个网络连接。这里我们同样使用各 CSP 专属方案，如 [AWS VPC](https://docs.aws.amazon.com/vpc/latest/userguide/what-is-amazon-vpc.html)/[GCP VPC](https://cloud.google.com/vpc/docs/overview)/[Azure VNET](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-overview)
4. **身份与访问管理（IAM）**：最后，为了让 ClickHouse Cloud 集群的计算能够访问对应的对象存储，我们使用各 CSP 的 IAM 来授予访问权限并确保授权正确。每个 ClickHouse Cloud 集群都有自己的身份，且只有该身份能访问其数据。在身份与访问管理上，我们借助 CSP 提供的 [AWS IAM](https://aws.amazon.com/iam/)/[GCP IAM](https://cloud.google.com/security/products/iam)/[Microsoft Entra](https://learn.microsoft.com/en-us/entra/)（原 Azure Active Directory）。

尽管每个 CSP 都有自己的专属方案，理想情况下我们应该能设计出通用接口，把大部分复杂度抽象掉。然而现实中，虽然计算（Kubernetes）这类组件在跨 CSP 时是无缝的，但并非所有组件都这么容易。

对象存储就是一个例子。Azure blob storage 在 API 和实现上都与 AWS S3 相当不同。Blob storage 在 bucket 上的权限访问方式也不一样。这导致我们为每个集群组织存储的方式存在差异。这算是比较容易绕开的差异之一。而像网络配置这类更复杂的组件，下面会详细讨论。

有一个我们没预料到的问题，是 Azure 中云资源（例如 VM、身份和存储桶）的组织方式。下面说说为什么会这样。

### 云资源的组织方式

在 AWS 中，资源按账号组织，账号是所有资源的主要容器。在更高一层，AWS Organizations 允许你集中管理多个账号，提供合并账单和集中式访问控制。这就形成了两级层级：单个账号与组织。

类似地，GCP 采用三级层级，最顶层是 Organizations，其下是 Projects，还可选 Folders 做进一步组织。Projects 是资源的主要容器，也是计费实体，而 Folders 允许对 Projects 做层级分组。

Azure 则有一套更复杂的资源层级。最顶层是 tenants，代表一个专属的 Microsoft Entra ID（原 [Azure AD](https://www.microsoft.com/en-us/security/business/identity-access/microsoft-entra-id)）实例，在多个订阅之间提供身份管理。tenants 之下，Management Groups 负责跨多个订阅管理访问、策略与合规。Subscriptions 是计费与资源管理的容器，位于 Management Groups 之下。此外，每个订阅内的资源又按 Resource Groups 组织，Resource Groups 是相关资源的逻辑容器。这就形成了四级层级：**Tenants**、**Management Groups**、**Subscriptions** 和 **Resource Groups**。

![Azure Hierarchy last.png](https://cms.clickhouse-dev.com:1337/uploads/Azure_Hierarchy_last_d40f7a28fb.png)

敏锐的读者可能会想，我们是不是把事情搞复杂了。既然 Azure 中的 Resource Group 通常用于一起创建/一起删除的资源，那么为每个客户 ClickHouse 集群创建一个独立的 Resource Group、并在 Azure 上为每个 ClickHouse Cloud 区域创建一个订阅（所有 Resource Group 都在其下），逻辑上似乎说得通。但事情没那么简单，因为我们必须把资源限额放在心上。虽然 AWS/GCP 也有资源限额，但 Azure 的资源限额覆盖面广得多，适用的资源类型也更多。

例如，Azure 中每个订阅有 [980 个 resource group](https://github.com/MicrosoftDocs/azure-docs/blob/main/includes/azure-subscription-limits-azure-resource-manager.md) 的限制。假设我们一个区域一个订阅，那么在该区域我们就无法创建超过 980 个集群，或者说无法服务超过 980 个客户。以我们的规模，很可能很快就触到这个上限。

类似地，Azure 中每个订阅有 [500 个 storage account](https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview#scalability-targets-for-standard-storage-accounts) 的限制（这是按需申请后的值，默认是 250）。如果我们在 Azure 上为每个 ClickHouse 实例创建一个独立 storage account，那么一个区域最多只能支持 500 个客户。同样，这个设计不可持续。因此，一个区域一个订阅行不通。

在设计过程中，我们联系了 Microsoft Azure 和 AKS 团队的架构师与工程师，他们在梳理这些差异上帮了大忙。我们与他们讨论设计思路，以确保扩容时不会撞上这类限制。我们与 Azure 团队最早讨论的问题之一是：要不要为每个客户创建一个订阅，以避开上述资源限额？但这个设计并不理想，因为订阅的定位是承载资源的逻辑容器，以及便于计费、用量统计的分组。在 Azure 中，在同一个 tenant 下创建成千上万个订阅是不可取的。

与 Azure 团队协作后，我们设计出一套方案：**为客户 ClickHouse 集群建立一个 Azure 订阅池**。每当客户创建新实例，就随机从池中挑一个订阅分配给它，并在该订阅中创建一个新的 resource group。随后，该客户实例的 storage account、IAM 等资源都创建在这个 Resource Group 里。

这个设计绕开了前面提到的资源限额问题。既然我们现在有 **#X** 个订阅，上述所有限额都被放大 **#X** 倍，而 **X** 由我们控制，因此这个设计非常有扩展性。Resource group 和 storage account 依然有资源限额，但由于它们是按客户划分的，基本都落在我们的需求范围内，不太可能撞到上限。

![02_azure.png](https://clickhouse.com/uploads/02_azure_4b8664ad84.png)

即便采用这个设计，仍有一些资源硬限制，比如 Kubernetes 集群规模（节点数）、IP 限额等，在规模化时会造成问题。

下一节会解释我们如何用 cellular architecture 解决这些问题。

### ClickHouse Cloud 的扩展

每个公有云厂商都会施加各种限制，构建服务时必须考虑。此外，依赖单个大型 Kubernetes 集群通常也不可取。

为确保我们的云能有效扩容，可以采用多种方式：

1. 在单个 VNET 内部署多个 AKS 集群。
2. 为不同 AKS 集群部署多个 VNET。

除了公有云层面的限制与配额，Kubernetes 本身也有[约束](https://kubernetes.io/docs/setup/best-practices/cluster-large/)。

_截至 Kubernetes v1.30，适用以下限制：_

* _集群最多 5,000 个节点。_
* _每个节点最多 110 个 pod。_
* _总计最多 150,000 个 pod。_
* _总计最多 300,000 个容器。_

我们必须为按需扩展云基础设施做好准备，这一点至关重要。

为应对这一挑战，我们在每个区域内使用一个叫「cell」的概念。这种做法对我们并不新鲜，我们早先就靠它绕开了 AWS 账号限额。

**什么是 cell？**

在 ClickHouse Cloud 中，cell 是一个独立环境，拥有自己的网络和 Kubernetes 集群。各 cell 自主运行、互不依赖。可以把它们想成一种分片机制。客户端连接通过 DNS 记录被导向合适的 cell，这让路由变得简单。

![03_azure.png](https://clickhouse.com/uploads/03_azure_2473783582.png)

如有必要，我们随时可以在一个区域内再部署一个新 cell，并在该 cell 中创建新的 ClickHouse Cloud 服务。这个过程对终端客户是不可见的。

{{< figure src="/images/posts/clickhouse/blog-0239-clickhouse-cloud-launched-microsoft-launched/01-layers.svg" caption="租户落位的四层结构：tenant 管身份、订阅池把配额上限乘以 X、cell 把区域切成互不依赖的故障域、客户集群独占一个 Resource Group 完成隔离——每一层都是被上一层的硬约束逼出来的。" >}}

> 💡 **译注**：为什么绕了一圈最后落到「cell + DNS 路由」而不是别的方案？因为公有云的配额是硬上限，而配额几乎都挂在「账号/订阅/VNET/集群」这几个维度上，单靠软件层的调度无法突破。cell 的做法是把配额单位从「一个区域一个大集群」改成「一个区域 N 个独立小环境」，每加一个 cell 就线性地把可服务的集群数、IP 数、节点数抬高一档；同时把「客户连到哪个 cell」这件事下沉到 DNS 解析，应用侧不需要知道分片逻辑。这也解释了为什么文中反复强调「对终端客户不可见」——分片必须对客户透明，否则每加一个 cell 都要改一次客户配置。

### 网络

任何云基础设施的基础都是其网络栈。在 Azure 中，这叫 [VNET](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-overview)。与 AWS 不同——AWS 中一个子网属于某个特定的可用区——Azure 的子网并不绑定可用区。这与 Google Cloud Platform（GCP）的做法类似。

这个设计带来一些好处。例如，它简化了 Azure Kubernetes Service（AKS）节点组的配置。我们可以创建一个 AKS 节点组，将其固定到多个可用区（我们使用三个可用区运行 ClickHouse Cloud 服务）。随后由 Kubernetes 管理 pod 在这些可用区之间的分布。

然而尽管有这些优势，仍有一些限制让我们无法充分利用这一好处，下面会解释。

#### AKS 网络

自 2022 年在 AWS 上发布服务以来，我们一直用 Cilium 作为网络 CNI。我们选择 Cilium 是因为它利用 eBPF，能确保高吞吐、低延迟和更低的资源消耗，在管理大量服务时尤其如此。关于这一选择的更多细节，可见我们的博客文章《[一年之内从零构建 ClickHouse Cloud](https://clickhouse.com/blog/building-clickhouse-cloud-from-scratch-in-a-year#network-isolation)》。从 Azure 项目一开始，用 Cilium 就是显而易见的选择。我们唯一需要决定的是：用自管理版本（BYOCNI），还是 AKS 支持的托管版本。

Azure Kubernetes Service（AKS）支持托管 Cilium，也可以用 [Bring Your Own Container Network Interface (BYOCNI) 插件](https://learn.microsoft.com/en-us/azure/aks/use-byo-cni?tabs=azure-cli)安装自管理版本的 Cilium。

在 GCP 的实现中，我们决定用托管 Cilium，这帮助我们减轻了维护负担。在 GCP 上跑了 Cilium 一年后，我们在 Azure 上选择了同样的方案。关于 Azure 中托管 Cilium 的细节见[这里](https://learn.microsoft.com/en-us/azure/aks/azure-cni-powered-by-cilium)。

关于 Azure 中托管 Cilium 配置的另一条重要说明：我们不用 overlay 网络。部署在 AKS 中的 pod 直接使用 VNET 的 IP 地址，这是支撑跨集群通信所必需的。

#### NAT Gateway 的故事

如前所述，Azure 中的子网并不固定到特定可用区，这简化了网络基础设施。我们开始实现 NAT gateway 时，后来才意识到 Azure 提供的简单模型对我们不适用。由于 Azure 的 NAT gateway 实现方式，我们需要采用类似 AWS 的子网策略——每个 AZ 一个子网。

Azure NAT Gateway 处理从 VNET 发出的出站连接。对 ClickHouse Cloud 来说这是关键组件，因为我们的客户端会从多种来源摄取数据，例如：

* Azure Blob Storage
* S3 bucket
* GCS bucket
* HTTP 服务器
* MySQL/Postgres 数据库
* Kafka 集群
* 以及更多！

如果某个连接不属于「本地」Azure storage account，就会被路由经过 NAT Gateway。高效且容错的数据摄取对 ClickHouse Cloud 至关重要。

Azure NAT Gateway 是 zonal 资源。如果我们只用一个子网、把 NAT Gateway 放在 AZ 1，那么 AZ 1 的一次故障就会影响 ClickHouse Cloud 的整个区域。

![04_azure.png](https://clickhouse.com/uploads/04_azure_6f7ac19995.png)

因此，我们决定部署 zonal NAT Gateway，以确保 ClickHouse Cloud 的可靠性：

![Zones-subnet 2 (1).png](https://cms.clickhouse-dev.com:1337/uploads/Zones_subnet_2_1_2aad6e19c8.png)

_注：关于 Azure NAT Gateway 部署模型的更多细节见[这里](https://learn.microsoft.com/en-us/azure/nat-gateway/nat-availability-zones#zonal-nat-gateway-resource-for-each-zone-in-a-region-to-create-zone-resiliency)。_

这个配置让 AKS 节点组的配置变复杂了：原本一个节点组，我们不得不在 AKS 中创建三个节点组。每个节点组固定到特定的可用区和子网。

#### 还要更多子网

在 ClickHouse Cloud 中，我们在一个区域内运行多个 Kubernetes 集群：

* **Data Plane Cluster(s)**：承载 ClickHouse/ClickHouse Keeper 实例。
* **Data Plane Management Cluster**：承载管理 ClickHouse Cloud 的软件，并为 Control Plane 团队暴露 API 端点。
* **Proxy Cluster**：承载 Istio proxy。所有入站的客户连接都在这个集群终止，然后转发给 Data Plane Cluster。

在 AWS 和 GCP 中，用安全组控制集群之间的网络隔离很容易。遗憾的是，在设计 ClickHouse Cloud 时 Azure 并非如此。

虽然[应用安全组](https://learn.microsoft.com/en-us/azure/virtual-network/application-security-groups)（application security groups）可能帮得上忙，但它们对 AKS 不适用。为实现集群之间的网络隔离，我们为每个 AKS 集群创建三个子网（由于 NAT Gateway 的限制，每个 AZ 一个子网）。这种做法增加了网络基础设施的复杂度，但让我们能用 [Network Security Groups](https://learn.microsoft.com/en-us/azure/virtual-network/network-security-groups-overview) 做网络过滤。

![06_azure.png](https://clickhouse.com/uploads/06_azure_08667dce0a.png)

总结一下：

* AKS 集群之间的所有流量由 VNET Firewall 规则过滤。
* 每个集群内部的流量由 Kubernetes 网络策略过滤。

#### 托管 Kubernetes 入口

除 proxy 集群之外，我们还为内部需求暴露了其他端点，例如 Data Plane API 服务。

在 AWS 和 GCP 中，我们用托管 ingress 来终止 TLS 并过滤流量（WAF）。Azure 中最接近的对应物是 [Azure Application Gateway v2](https://learn.microsoft.com/en-us/azure/application-gateway/overview-v2)，但它需要基础设施改动，例如一个专用子网，超出了我们的需要。因此我们最初在 Azure 上选择了 NGINX ingress controller。这在开始实现高级流量过滤配置之前一直运作良好。用 NGINX 管理这些配置很困难，而用 Istio 完成这项任务要容易得多，尤其是在 ClickHouse 我们本就有 Istio 经验。

我们把 API server 的入口从 NGINX 迁移到了 Istio ingress，运行无缝。我们还计划在 AWS 和 GCP 上也从托管 ingress 方案迁移到 Istio。[Istio](https://istio.io/) 结合 [cert manager](https://github.com/cert-manager/cert-manager) 和 [external DNS](https://github.com/kubernetes-sigs/external-dns) 工作得非常好。

## ClickHouse 对 Azure 的支持

我们在 ClickHouse 中使用 Azure C++ SDK 访问 Azure Blob Storage，认证则使用 [Workload Identity](https://azure.github.io/azure-workload-identity/docs/)。Workload Identity 是 Azure AD Pod Identity 的下一迭代，让 Kubernetes 应用能安全访问 Azure 云资源。

从 Azure Blob Storage 读取文件时，我们采用「下载并以流方式读取」的做法。这对大文件很高效，因为我们不必下载整个文件，可以继续按需分块读取、读多少算多少。在可行的情况下，我们也会[并行](https://github.com/ClickHouse/ClickHouse/pull/61503/)读取文件。

写入 Azure Blob Storage 时，对大文件我们用 multipart upload，并尽可能利用 single-part upload 以提升速度。结合我们的异步与并行写入，这意味着我们能高效地写入文件。在[复制](https://github.com/ClickHouse/ClickHouse/pull/56988)文件时，我们可以配置 ClickHouse 使用原生复制——直接复制文件，无需读写。当以「读 + 写」方式复制大文件时，我们按块读取文件并按序写入 Azure blob storage，以便高效处理内存。

性能提升最大的改动之一出现在我们调整重试策略时。Azure SDK 有很长的退避延迟，缩短它们提升了我们的性能。现在我们也加入了[配置](https://github.com/ClickHouse/ClickHouse/pull/62608/)这些参数的选项。

### OpenSSL

Workload identity 凭据从 Azure C++ SDK 1.8 版本起才被支持。由于 ClickHouse 当时用的是更旧的 SDK（1.3 版），我们开始升级 SDK。升到 [1.7 版](https://github.com/ClickHouse/ClickHouse/pull/58075)一切正常。

然而，[升级到 1.8 版](https://github.com/ClickHouse/ClickHouse/pull/62702)时出了问题。

原因是 Azure SDK v1.8 引入了对 [OpenSSL](https://www.openssl.org/) 作为加密库的依赖，而我们无法轻易把它 patch 掉。我们也不愿意改动第三方代码，尤其是在安全相关领域。在此之前，ClickHouse（以及 Azure）是针对 boringssl 编译的——那是 Google 在多年前 [Heartbleed 漏洞](https://heartbleed.com/)之后创建的 OpenSSL 分支。

于是我们着手把 ClickHouse 从 boringssl 迁移到 OpenSSL。作为如此重要且基础的库，这次迁移相当复杂。我们强调其中两个比较突出的问题：

我们最初的迁移尝试使用 OpenSSL 3.0 版本。在让 OpenSSL 能在 ClickHouse 的各平台（例如 x86、ARM、PPC、RISC-V 等）上构建之后，所有功能测试都通过了，唯独 ClickHouse [加密编解码器](https://clickhouse.com/docs/en/sql-reference/statements/create/table#encryption-codecs)（encrypting codec）的那一个测试失败。结果[发现](https://github.com/ClickHouse/ClickHouse/pull/56398#issuecomment-1937766144)，这些编解码器基于现代的、抗误用的 [AES-GCM-SIV 密码](https://en.wikipedia.org/wiki/AES-GCM-SIV)，而 OpenSSL 从 [3.2 版](https://github.com/openssl/openssl/issues/16721)才支持这些密码。为了与用加密编解码器编码的既有用户数据保持兼容，我们不得不从 OpenSSL 3.2 从头开始。

另一类问题与「代码 sanitization」有关——这是一项用特殊插桩执行代码以发现隐蔽且罕见 bug 的技术。ClickHouse 以大量使用 sanitization 跑测试、并经常在其使用的第三方库里发现 bug 而闻名。这次也不例外——测试在历史悠久的 OpenSSL 代码库里发现了 bug！我们向上游报告了这些问题，并很快得到了修复，例如[这里](https://github.com/openssl/openssl/issues/24629)和[这里](https://github.com/openssl/openssl/pull/24295)。这就是开源的力量！

## 性能基准测试

ClickHouse 是世界上最快的数据库之一。性能对我们而言神圣不可侵犯。因此，在 Azure 上构建好 ClickHouse Cloud 之后，我们自然迫不及待地想拿它与我们在 AWS/GCP 上的产品做基准对比。你可能听说过我们那个便捷的开源工具 ClickBench，它被广泛用于性能基准测试。借助这个工具，我们经过多轮改进为 Azure Blob Storage 调优 ClickHouse。其中一些优化已在上文提到。看最终结果，Azure 在 ClickBench 上表现非常好。公开的 ClickBench 结果见 [https://benchmark.clickhouse.com/](https://benchmark.clickhouse.com/)。

在 hot run 下，Azure 是三大云中 ClickBench 最快的。

![07_azure.png](https://clickhouse.com/uploads/07_azure_6c0f9e77dc.png)

在 cold run 下，Azure 比 GCP 快、比 AWS 慢，但总体表现非常好。

![08_azure.png](https://clickhouse.com/uploads/08_azure_285424b668.png)

这些结果让我们有信心：我们的 Azure 产品在性能上与其他云持平。

## Azure Marketplace

最后同样重要的一点是计费。你可以直接注册 [ClickHouse Cloud](https://auth.clickhouse.cloud/u/signup)，也可以通过 [Azure Marketplace](https://azuremarketplace.microsoft.com/en-us/marketplace/apps/clickhouse.clickhouse_cloud?tab=Overview) 注册。通过 Marketplace，你将与其他 Azure 资源一起享受合并账单——你的 ClickHouse Cloud 组织及其资源与你的 Azure 订阅绑定。我们与 Azure Marketplace 的集成让你可以按 PAYG（pay-as-you-go，按量付费）方式为 Azure 用量付费，或签订指定期限的承诺合同。

如果你的组织与 Azure 有预承诺支出协议，你或许可以将其中一部分承诺支出用于在 Azure 上消费 ClickHouse Cloud。

## 要点与结论

当我们着手在 Azure 上构建 ClickHouse Cloud 时，我们预期：既然服务已经在 AWS/GCP 上建成，我们可以把大量经验与架构迁移过来，让 Azure 变简单。这些经验虽有许多确实适用，但也有相当多没预料到的复杂情况和配置差异。本文讨论其中一些重要部分，如资源组织、资源限额、网络配置等。Microsoft Azure 团队也给了我们很大帮助，确保我们既能面向规模做设计，又能遵循 Azure 最佳实践。

我们也期待 Azure 平台自身的一些改进。为了可靠性，每个 ClickHouse Cloud 集群都在 3 个 AZ 中部署 pod。然而 Azure 并非所有区域都支持 3 个 AZ。未来这会是 Azure 的一项能力，有助于提升可靠性。

本文由 ClickHouse Cloud 团队的 Vinay Suryadevara、Timur Solodovnikov、Smita Kulkarni 与 Robert Schulze 撰写。

## 总结

- **跨云的抽象边界应该画在 Control Plane**：控制面只建一套（在 AWS 上），Data Plane 按云实现，这样每接一朵新云只需重做基础设施层，而不是重做产品。
- **资源层级与配额是最容易被低估的移植成本**：「一个区域一个订阅」在逻辑上很自然，但 980 个 resource group、500 个 storage account 的硬限制让它在规模面前直接失效，最终解法是按客户随机分配订阅池。
- **cell 是绕开云厂商配额限制的通用手段**：区域内独立环境 + DNS 路由，扩容时新增 cell 对客户不可见；同一套思路此前已用于绕过 AWS 账号限额。
- **zonal 资源必须按 AZ 复制**：NAT Gateway 是 zonal 的，单 AZ 部署会把一次 AZ 故障放大成整区域故障，代价是 AKS 节点组从 1 个变 3 个、子网数量随之膨胀。
- **第三方库升级常被依赖链倒逼**：Azure SDK 1.8 强制 OpenSSL，而加密编解码器需要的 AES-GCM-SIV 又要 OpenSSL 3.2，最终变成一次涉及全部平台的 TLS 库迁移。
- **性能结论要看 run 类型**：hot run 下 Azure 最快，cold run 下介于 AWS 与 GCP 之间——报基准结果时区分二者，比只给一个名次更有意义。
