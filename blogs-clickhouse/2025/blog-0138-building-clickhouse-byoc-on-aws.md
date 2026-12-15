# 在 AWS 上构建 ClickHouse BYOC（自带云）

> 原文标题：Building ClickHouse BYOC (Bring Your Own Cloud) on AWS
> 原文链接：https://clickhouse.com/blog/building-clickhouse-byoc-on-aws
> 发布日期：2025-03-12
> 原文作者：Jianfei Hu and Yiyang Shao

---

## 核心要点

- BYOC 把 ClickHouse 的数据面部署在客户自己的 AWS VPC 里，ClickHouse 只保留管理面；计算与存储在客户账户内，网络、安全、合规边界也归客户。
- 资源开通靠 CloudFormation 加 Crossplane 自动完成，客户只需三步：建 IAM Role、填 region/VPC CIDR/AZ、创建第一个 ClickHouse 服务。
- 管理面默认通过 EKS API server 的公网 IP 访问，并用基于 NAT 网关 IP 白名单做限制；需要时也可改成纯私有端点、只走 Tailscale。
- 人工运维访问全部改成证书认证：EKS 走审批+限时授权的 Tailscale 通道，ClickHouse 实例只用临时证书且仅能读 `query_log` 这类系统表。
- 资源利用上引入 **Custom Profiles**，按实例类型定制资源分配与 SSD cache，修复了 cluster autoscaler 缩容时不迁回小实例造成的浪费。
- 自研 **Kubernetes Upgrader** 把 EKS 控制面升级与节点组升级拆开，整个流程幂等，且严格尊重客户设置的升级时间窗。

## 导读

这是 ClickHouse 官方对 BYOC（Bring Your Own Cloud，自带云）产品构建过程的一手复盘：怎么在客户 AWS 账户里自动开通一整套 EKS 加 VPC 的 ClickHouse 环境，又怎么让 ClickHouse 自己还能运维它。文章的重心不在功能清单，而在几个真正的难点——管理面与数据面怎么切、跨账户的私有连接怎么建、工程师的排障通道怎么做得既可用又不可越权、客户独占的 EKS 集群里资源怎么不浪费。读完能理解「受管服务的便利」与「自有基础设施的控制权」之间到底用什么工程手段做平衡，也能看清 BYOC 相比普通 ClickHouse Cloud 在运维上多了哪些约束。

---

本文详细讨论我们是如何构建这个新产品形态的，包括遇到的挑战以及我们如何逐一化解。

![Blog_BYOC_202502_V1.0-02.png](https://clickhouse.com/uploads/Blog_BYOC_202502_V1_0_02_6b231bf877.png)

## BYOC 简介

随着组织希望在云环境上拥有更强的控制力，同时又不想放弃云平台提供的弹性与可扩展性，Bring Your Own Cloud（BYOC）这一概念正变得越来越流行。在 ClickHouse，我们注意到了这个趋势，也看到了一个机会：给客户提供一种方式，把 ClickHouse 部署到他们自己的云基础设施上——具体来说，是 AWS 上。

BYOC 允许客户把 ClickHouse Cloud 部署在自己的 Virtual Private Cloud（VPC）里，从而由客户掌控网络、安全和合规，同时仍然享受全托管产品带来的好处。这种部署形态在「自管基础设施的自主权」与「全托管数据库服务的便利」之间取得了一个平衡。

在设计这个产品的过程中，我们解决了几个有意思的难题，以确保 ClickHouse 能与客户的云环境无缝集成。这些难题包括 VPC 的搭建与管理、网络连通性、云资源的自动开通机制，以及如何提供恰当的抽象层级，让方案既好用又灵活。

## 关键挑战

实现 BYOC 模式会引入若干必须解决的挑战，才能给客户带来无缝且安全的体验。

* **基础设施自动化**：在客户管理的云环境中自动部署 ClickHouse 实例，同时保证可靠性与安全性。
* **数据驻留与合规**：确保客户数据完全留在他们自己的环境里，并满足合规要求。
* **网络安全与隔离**：在管理面与数据面之间建立安全通信，同时阻止对 ClickHouse 集群的未授权访问。
* **资源管理**：让客户对资源分配拥有细粒度控制，同时支持自动扩缩与监控。
* **降低运维复杂度**：为那些未必精通云原生技术的客户简化 Kubernetes 与基础设施管理。

## 云资源的自动开通

### 便捷上手

BYOC 的一个核心能力，是把所有必需的云资源（如 VPC、EKS 集群、IAM Role、安全组等）自动开通到客户的云账户里。这会带来资源管理方面的若干挑战，也要确保这些资源被正确配置和保护。

为此，我们用 AWS CloudFormation 与 Crossplane 来自动化这些资源的创建和管理，让客户能够快速在自己的云环境中搭好并部署 ClickHouse，而不必逐个手动配置资源。这套自动化还保证了所有资源都以一致的、正确的配置部署，降低配置错误发生的可能性。

客户通过几个简单步骤即可创建 BYOC 环境。

1. **创建 IAM Role**：客户使用 ClickHouse 提供的 CloudFormation 模板创建一个 IAM Role，授予 ClickHouse 访问其云账户的权限。
2. **配置与开通**：客户指定 region、VPC CIDR 网段和可用区。随后 ClickHouse 自动开通云组件并安装所需的云服务。
3. **创建 ClickHouse 服务**：云组件就绪后，客户即可创建第一个 ClickHouse 服务，体验与 ClickHouse 托管云一致。

### 云基础设施的分离

ClickHouse BYOC 的一个核心设计目标，是让 ClickHouse 管理服务与数据面 EKS 集群之间有清晰的分界。这种分离确保客户对自己的云基础设施保持完全控制，同时让 ClickHouse 承担开通、监控、扩缩这类运维工作。

![Blog_BYOC_architecture_202502_V1.0-02.png](https://clickhouse.com/uploads/Blog_BYOC_architecture_202502_V1_0_02_c92ad04457.png)

{{< figure src="/images/posts/clickhouse/blog-0138-building-clickhouse-byoc-on-aws/01-flow.svg" caption="BYOC 的管理面与数据面分离：管理面留在 ClickHouse VPC 负责编排，ClickHouse 实例与数据全部落在客户 VPC 内。" >}}

* **管理服务**负责任务编排、配置管理、监控、备份等。管理服务位于 ClickHouse 的 VPC 中，不直接访问客户数据，而是通过安全的私有端点与客户资源交互。
* **数据面**是 ClickHouse 运行的地方。它位于客户 VPC 内，保证所有数据存储、处理和查询都发生在客户掌控的基础设施上。数据面可定制，客户可以按需配置 EC2 实例、VPC 设置和安全组。

通过把管理面与数据面解耦，我们让客户对自己的云环境拥有完全控制，同时把管理 ClickHouse 的大量运维复杂度屏蔽掉。

## 数据隔离与合规

### 数据存储

保证你的数据安全稳妥是我们的首要任务！在 BYOC 模式下，你的所有数据——包括 metrics 和 logs——都留在你自己的 VPC 里。

* 日志存储在本地 EBS 上。
* 指标同样本地存储，使用 Prometheus/Thanos 栈。

我们同时也力求维持 ClickHouse 服务的稳定与可靠。数据传输仅限于必要的遥测，用于服务状态可见性与计费。若服务发生故障，告警会发送到 ClickHouse 的 PagerDuty，我们的工程师会立即收到通知以解决问题、把服务中断降到最低。

### 排障访问

BYOC 与我们的托管云之间的一个关键差异在于：在 BYOC 模式下，由于 ClickHouse 服务位于客户 VPC 内，我们工程师的访问权限是受限的。

排查 EBS 挂载失败、节点级网络问题等故障需要 Kubernetes 访问权限。当客户账户中的 ClickHouse 服务出现问题时，ClickHouse 的值班工程师可能需要访问客户的 EKS 来排障。

我们从一开始就带着以下目标来设计：

* 访问必须经过批准并留下审计记录。
* 每个 BYOC 环境的访问权限必须相互隔离。
* 权限必须受限且受控。例如，不允许读取 secrets，不允许 exec 进入 pod。

我们的方案遵循一套受控的升级流程：

  1.	工程师通过内部审批系统申请访问。
  2.	指定的审批人小组审核，必要时授予访问。
  3.	系统临时为获批工程师开启访问，并在设定时间后自动过期。

ClickHouse 与客户双方都可以审计访问活动。ClickHouse 监控访问申请与日志，客户则可以在自己的系统中追踪 ClickHouse 工程师的活动。

上述流程让支持工程师可以访问 EKS 集群，但并不能访问 ClickHouse 实例。要访问实例，需要另一套基于证书的机制。

#### 访问系统表的证书认证

当值班工程师需要连到 ClickHouse 服务做调试、改善查询性能时，他们会通过 Tailscale 建立私有连接，并使用临时证书完成认证。该连接只授予系统表访问权限，专用于诊断目的。

流程如下：

1. 属于指定 Okta 组的值班工程师发起请求，申请访问客户 ClickHouse 实例的系统表。此操作同时生成一张有时间限制的证书。
2. ClickHouse operator 配置 ClickHouse 接受该证书。
3. 值班工程师通过 Tailscale 使用该证书访问实例。

在 BYOC 环境中，ClickHouse 的所有支持访问都基于证书。我们已经关闭了任何人工作业的密码认证方式。这套设置只能访问 [`query_log`](https://clickhouse.com/docs/operations/system-tables/query_log) 这类系统表，访问不到客户数据。该限制通过一个 ClickHouse 用户 profile 强制执行，它只授予系统表访问权。客户也能在同一份 `query_log` 中识别出这类访问。

#### Tailscale 连接

![Blog_BYOC_architecture_202502_V1.0-03.png](https://clickhouse.com/uploads/Blog_BYOC_architecture_202502_V1_0_03_dce981ef4e.png)

我们用 Tailscale 为 ClickHouse 工程师提供对客户 EKS 集群中端点的访问。对于每一个希望通过 Tailscale 访问的端点/服务，我们都有：

1. 一个注册的 tailnet 地址。例如 k8s API server 的 `k8s.xxxx.us-east-1.aws.byoc.clickhouse-prd.com`。
2. 一个负责协调网络配置的 tailscale agent 容器。agent 会把请求发往对应的 Nginx pod。
3. 该 Nginx pod 终止 TLS 流量，再把流量路由到 EKS 集群内相应的 IP。

安全网络通信的搭建分几步：

1. ClickHouse 工程师工作环境中的 Tailscale agent 与 BYOC EKS 集群中的 agent 都连接 Tailscale 的[协调服务器](https://tailscale.com/kb/1155/terminology-and-concepts#coordination-server)。<br/>
    a. EKS 集群中的 Tailscale agent 注册该 K8s service，使其可被发现。<p/>
    b. 员工的 tailscale agent 可能没有该服务的访问权限，需要在内部走升级流程才能获得可见性。
    <br/>
2. 当 K8s service 信息对工程师的机器可见后，两端的 agent 尝试通过 NAT 穿透隧道建立 Direct Mode。
3. 若失败，Tailscale 回退到中继模式：通信经由 Tailscale 的 [DERP server](https://tailscale.com/kb/1232/derp-servers)。

无论直连还是中继，通信都是端到端加密的——[每个 Tailscale agent](https://tailscale.com/blog/how-tailscale-works#the-control-plane-key-exchange-and-coordination) 都会像 PKI 那样生成自己的公私钥对。

EKS 集群中的 Tailscale agent 主动向中继服务器/协调服务器发起连接。没有任何 SecurityGroup 允许入站连接到 tailscale agent。

总之，我们保证所有远程访问活动都经过权限控制、留有审计，并且通过私有连接建立。最重要的是，我们的工程师没有任何途径访问存放在 ClickHouse 服务中的客户数据。

#### 管理服务对 Kubernetes 的访问

![Blog_BYOC_architecture_202502_V2.0.png](https://clickhouse.com/uploads/Blog_BYOC_architecture_202502_V2_0_0ca4cc99bb.png)

默认情况下，我们的管理服务通过 EKS [API server](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/) 的公网 IP 访问 BYOC Kubernetes 集群。我们会配置 EKS 集群，确保 API server 只允许来自我们 NAT 网关 IP 列表的地址。

如有需要，我们也能把 EKS API server 配置成只有私有端点。这种情况下，管理服务通过 [Tailscale](https://tailscale.com/) 零信任网络访问 API server，方式与上面的人工访问类似。我们保留公网访问通道仅作为备用机制，以防 Tailscale 出问题时仍能做紧急排查与支持。

### VPC Peering 与 PrivateLink

为增强安全性与隔离性，我们建议把 ClickHouse BYOC 服务托管在专用的 VPC 中，与其他运行不同应用的 VPC 分开。这种做法能降低风险并带来更好的流量管理。

默认情况下，ClickHouse BYOC 提供一个公网端点，并配有可配置的 IP 白名单来限制访问。但为了更好的安全性与性能，我们强烈建议使用私有连接方案，例如 [VPC Peering](https://docs.aws.amazon.com/vpc/latest/peering/what-is-vpc-peering.html) 或 [AWS PrivateLink](https://aws.amazon.com/privatelink/)。

* **VPC Peering**：客户可以[建立 VPC Peering 连接](https://clickhouse.com/docs/en/cloud/reference/byoc#optional-setup-vpc-peering)，让应用 VPC 与 ClickHouse BYOC VPC 之间以低延迟、私有方式通信。
* **AWS PrivateLink**：PrivateLink 是另一种安全连接的替代方案，让客户无需把流量暴露到公网即可访问 ClickHouse BYOC 服务。PrivateLink 可以在 **ClickHouse Cloud Console** 中轻松开启，简化了搭建流程。

![vpc_cloud_byoc.png](https://clickhouse.com/uploads/vpc_cloud_byoc_e1781e8cd6.png)

> 💡 **译注**：BYOC 这个模式的关键不在「部署到客户 VPC」这句话本身，而在于必须回答一个问题——数据面跑到客户账户里之后，厂商还能不能运维它？这篇的答案是把运维能力拆成两条互不重叠的通道：控制面走客户自建的 IAM Role 加私有端点/消息队列，只做编排与遥测收集；人工排障走 Tailscale 加限时证书，且配置文件层面就把权限锁死在系统表上。这样即使有人在 Tailscale 上截获了通道，也读不到 `MergeTree` 里的业务数据。理解这一点，才能明白为什么文中的「Custom Profiles」和「Kubernetes Upgrader」不是可选优化，而是 BYOC 必备——客户独占集群意味着厂商没法再靠共享集群的冗余来掩盖资源浪费和升级风险。

## 资源管理

在 ClickHouse Cloud 中，我们投入了大量精力去解决 Kubernetes 集群内的资源争用与「吵闹邻居」问题，以提升资源利用率和整体效率。但 BYOC 模式带来了一个独特挑战：EKS 集群由客户拥有和管理，而且这些集群只服务该客户自己的 ClickHouse 服务。这让我们把注意力转向单个节点上的资源利用率，确保不浪费任何资源。具体来说，就是要保证副本被分配到合适的节点上，不会出现「小副本独占大节点」这类浪费。

首先，我们降低了非 ClickHouse 服务（proxy、operator、监控栈）的开销。由于这些服务不再在多个客户之间共享，我们可以同时减少副本数量和整体资源分配。

其次，我们处理了 ClickHouse server pod 的调度问题。最初，我们创建的节点池全部采用 m7gd 系列实例类型，每个池的最小规模为 0，并依赖 Kubernetes 默认调度器和 AWS cluster autoscaler 来管理。但这一做法遇到了几个问题：

* 由于 DaemonSet（如 Cilium 和可观测性组件）会占用一定资源，确定 ClickHouse server 的资源分配变得困难。这有时导致我们预定义的资源请求无法在对应节点组上完成调度。而与托管云共用的那套预定义资源分配并不容易修改。
* 在缩容操作中，由于 cluster autoscaler 的行为，ClickHouse server 不会被重新分配到使用更小实例类型的节点组，造成资源浪费。

为解决这些问题，我们引入了 **Custom Profiles**，可以针对不同实例类型定制资源分配与配置（例如 SSD cache）。这种做法通过确保工作负载被调度到最合适的硬件上，优化了性能，也减少了资源错配带来的低效。每个节点组都会打上对应标签，ClickHouse server pod 在创建或扩缩时用 node selector 选择。

此外，Web console 会动态展示某个 BYOC 环境中所有可用的 custom profile 和节点组，让用户可以：

* 自定义可用实例规格。
* 根据工作负载需要选择不同的 CPU/内存比（例如 1:2 或 1:8）。
* 在成本效率与性能之间优化 ClickHouse 部署。

这一做法确保客户从 AWS 资源中获得最大价值，同时对实例类型与配置保持完全灵活。

## 轻松维护

为了简化 Day 2 运维和持续维护，我们力求为 BYOC 客户提供最大的灵活性与控制力。其中一个关键方面是高效管理升级，在保证安全与性能改进的同时尽量少造成干扰。

### 计划升级

我们让 BYOC 客户完全掌控升级节奏：允许他们定义[计划升级时间窗](https://clickhouse.com/docs/en/manage/updates#scheduled-upgrades)。客户可以指定偏好的维护窗口，确保更新发生在对其工作负载影响最小的时间。

### 托管 Kubernetes 升级

其次，EKS 作为核心云组件需要长期维护，例如升级版本、更新节点组。定期更新 Amazon Elastic Kubernetes Service（EKS）集群对于保持安全性、获取新功能以及与更广泛的 Kubernetes 生态保持兼容至关重要。此外，运行在延长支持期内的版本还会产生额外费用。

使用云厂商 console 升级 K8s 是选项之一。但为了更好地掌控升级过程、减少服务中断，并保证跨多云的可扩展性，ClickHouse 自研了一套方案，名为 **Kubernetes Upgrader**。这套工程化做法对升级工作流提供了细粒度控制，带来更好的协调性、更短停机时间，并能跨不同云环境无缝运行。

升级流程的设计把 **EKS 控制面升级与节点组升级分开**，确保干扰最小、稳定性不受影响。此外，用户设定的**计划升级窗口**在整个流程中都被严格遵守。

* 升级过程的第一步是升级 **Kubernetes 控制面**。这确保 API server、controller manager 和 scheduler 等组件先于 worker 节点完成升级。
* 控制面升级完成后，**节点组升级**流程开始。该工作流包含：

    * **节点组复制**：用升级后的配置创建一组新节点。
    * **给旧节点打 taint**：阻止新工作负载被调度到过时的节点上。
    * **Cordon & drain 流程**：把旧节点上的工作负载安全迁移到已升级的节点。
    * **跳过处于升级窗口内的 ClickHouse pod**：确保这些 pod 继续遵守维护计划，不被打断。
    * **移除旧节点**：迁移完成后，删除过时节点。

* 如果还有额外的 **Kubernetes Addons** 需要升级（例如监控、网络或日志组件），它们会在最后一步完成。

整个工作流遵循**幂等流程**，也就是说它可以被重复执行而不会造成重复或意外的副作用。

这套结构化的做法让 Kubernetes 升级变得安全、可控、可扩展，在把服务中断降到最低的同时提供了完整的灵活性与控制力。

## 未来改进

虽然我们的 BYOC 实现已经足够健壮，仍有几处我们希望在后续增强：

* **多云支持**——当前的 BYOC 实现针对 AWS 优化，但我们正在考虑扩展到 GCP 与 Azure，让客户在基础设施选择上有更多灵活性。
* **ClickPipes 支持**——我们希望为 BYOC 提供同样的 ClickPipe 摄取能力，同时让数据留在客户自己的 VPC 内。
* **自助服务能力**——我们正在增强 ClickHouse Cloud Console，让客户对 BYOC 环境有更多控制，包括更好的基础设施定制以及部署的实时洞察。
* **更先进的安全模型**——安全是 BYOC 的首要考量，而不同客户的要求各不相同。我们会持续打磨安全姿态，包括强化身份与访问管理（IAM）、改进审计日志、改善网络隔离策略。
* **更多灵活性**——我们计划支持更广泛的部署配置，包括在客户已有的、由客户管理的 VPC 内运行 BYOC。

随着我们不断迭代 BYOC 产品，我们会致力于让它更安全、更高性能、更好用，确保客户既能享受 ClickHouse 的最佳能力，又对自己的云环境保持完全控制。

## 结论

在 AWS 上构建 ClickHouse BYOC 是一段激动人心的旅程，它让客户可以把自己的 ClickHouse 部署在自己的云环境中，同时享受我们的全托管服务。我们解决了基础设施自动化、网络安全、数据隔离、资源管理等关键挑战，以确保部署体验既无缝又安全。

借助自动开通机制，客户可以在自己的 VPC 中快速高效地搭好 ClickHouse 实例。管理面与数据面的分离保证了安全与合规，而基于 Tailscale 的网络访问方案和基于 IAM Role 的权限，则在排障场景下同时提供了安全性与灵活性。

此外，我们专注于优化客户自有 EKS 集群内的资源管理，在保持性能的同时保证资源高效利用。配合计划升级支持与用于托管 EKS 维护的 Kubernetes Upgrader，我们让客户在掌控自己基础设施的同时最小化运维开销。

BYOC 为客户带来灵活性、安全性与可扩展性，让他们完全掌控自己的云基础设施，同时把运维复杂度交给 ClickHouse。

## 立即开始

如果 AWS 上的 ClickHouse BYOC 符合你的需求，请[联系我们](/cloud/bring-your-own-cloud)开始使用。

---

## 总结

- **BYOC 用产品边界换控制权**：管理面留在 ClickHouse VPC，数据面（EKS + ClickHouse + 数据）全部落在客户 VPC，客户因此掌握网络、安全与合规边界，ClickHouse 仍能提供托管式运维。
- **开通是三步 IAM 授权**：CloudFormation 模板建 IAM Role → 指定 region/VPC CIDR/AZ 让 Crossplane 自动开通 → 创建第一个 ClickHouse 服务；客户不需要理解 EKS 细节。
- **排障通道设计是重点**：EKS 访问走内部审批 + 指定审批组 + 自动过期的限时授权；ClickHouse 实例访问走 Tailscale 私有连接加临时证书，且 profile 只授予系统表权限，密码认证已对人工访问全面关闭。
- **网络默认公网 + IP 白名单，生产建议私有**：管理面默认经 EKS API server 公网 IP（限 NAT 网关 IP），可切换为纯私有端点走 Tailscale；业务侧建议 VPC Peering 或 PrivateLink，避免公网暴露。
- **独占集群要防「小副本占大节点」**：Custom Profiles 按实例类型定制资源与 SSD cache，节点组打标签 + node selector 调度，解决了 cluster autoscaler 缩容不迁回小实例导致的浪费。
- **升级必须幂等且尊重时间窗**：Kubernetes Upgrader 把控制面升级与节点组升级拆开，节点组升级用 taint + cordon/drain + 跳过处于维护窗口的 ClickHouse pod，整体可重复执行。
- **当前只支持 AWS**：多云（GCP/Azure）、BYOC 上的 ClickPipes、更自助的 Console、更严格的 IAM/审计、以及跑进客户已有 VPC，都还在路线图上。
